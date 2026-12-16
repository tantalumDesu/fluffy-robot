"""Parser for the transcribed Monster Manual volumes (MONSTER MANUAL A/B.txt).

The bestiary files' transcription convention differs from the creature files
statblock_file.py serves: stat blocks are **inline prose** — the size/type
descriptor runs into `Hit Dice:` on one wrapped paragraph and the twenty stat
fields follow as ` Label: value` sentences rather than tab-separated lines —
and grouped variants (the Animated Object sizes, the Arrowhawk age steps, the
Barghest and Basilisk pairs) are **multi-column tables**: `Label:\tvalue` rows
carrying one column per variant, with the variant names and type lines in
header rows above them.

By owner direction the bestiary is NOT held to canon-verbatim: typos and poor
formatting in the transcription are corrected at intake (so far: run-together
words, word-break artifacts, missing commas and periods, flattened
superscript-B bonus-feat markers), and future volumes are corrected the same
way. What remains verbatim is the *mechanical content* — figures, lists, and
wording are never rewritten beyond such corrections. Tolerances for
transcription damage (a label run into the previous word, an AC missing the
comma before 'touch', a missing tab on a type row) stay as safety nets for
future volumes; everything still fails closed.

Prose-only sections are processed, not dropped: a table variant's companion
prose (GREATER BARGHEST, ABYSSAL GREATER BASILISK) attaches to that creature's
record as `companionDescriptionText`/`companionCombatText`; the society and
template sections record as family-kind records; COMBAT/FEATURES/TRAITS
sections split into their own text fields; and the '[monster]S AS CHARACTERS'
sections parse into **player race options** — full progression.races records
in the corpus's race-record shape (traits with typed mechanics, own/effective
blocks) that join the existing catalog.
"""
import math
import re

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

try:
    from . import statblock_fields
    from . import natural_weapons
except ImportError:  # bare-import fallback
    import statblock_fields
    import natural_weapons

# The bestiary block's twenty stat fields — statblock_fields' twenty-two
# minus Size/Type, which runs into the descriptor ahead of `Hit Dice:`.
FIELD_LABELS = tuple(label for label in statblock_fields.REQUIRED_LABELS
                     if label != 'Size/Type')
_LABEL_LINE = re.compile(r'^(%s):\s*\t' % '|'.join(FIELD_LABELS))
_LABEL_SCAN = re.compile(r'(?<![A-Za-z])(%s):' % '|'.join(FIELD_LABELS))
_CAPS_TITLE = re.compile(r"^[A-Z][A-Z ''()0-9,-]*$")
_HEADER_EXCLUDED = re.compile(r'^(COMBAT|FEATURES|TRAITS|TACTICS ROUND-BY-ROUND|CONSTRUCTION|AMULET)$')
# A section header maps to its text field on the record; the volume CD
# entries add the round-by-round tactics sections.
_SECTION_HEADERS = {'COMBAT': 'combatText', 'Combat': 'combatText',
                    'FEATURES': 'featuresText', 'TRAITS': 'traitsText',
                    'TACTICS ROUND-BY-ROUND': 'tacticsText',
                    # The volume G golems close on a 'Construction' section
                    # (body materials, Craft DC, and the magic-item summary).
                    'Construction': 'constructionText',
                    # The volume HI homunculus prints it in capitals.
                    'CONSTRUCTION': 'constructionText',
                    # The volume S shield guardian follows it with its keyed
                    # amulet's section.
                    'AMULET': 'amuletText'}
_TYPE_ROW = re.compile(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) ')
_RACE_SECTION = re.compile(r'^(.+?) AS CHARACTERS$')
# 'KOBOLD CHARACTERS' (volume JKL) and 'HOBGOBLIN CHARACTERS' (volume HI)
# drop the AS; they join the race catalog only when they carry the racial-
# trait bullets (the half-celestial's CHARACTERS section is prose).
_BARE_RACE_SECTION = re.compile(r'^(.+?) CHARACTERS$')
# The volume of true dragons: each variety section carries a one-line header
# of shared stat fields, then the two by-age tables whose ROWS are the
# creatures — one record per age category (twelve per variety).
_DRAGON_HEADER = re.compile(r'^Dragon \((Water|Earth|Air|Fire|Cold)\) Environment: ')
_AGE_NAMES = ('Wyrmling', 'Very young', 'Young', 'Juvenile', 'Young adult', 'Adult',
              'Mature adult', 'Old', 'Very old', 'Ancient', 'Wyrm', 'Great wyrm')
_DRAGON_SIZE = {'T': 'tiny', 'S': 'small', 'M': 'medium', 'L': 'large', 'H': 'huge',
                'G': 'gargantuan', 'C': 'colossal'}
_DRAGON_FIELDS = ('Environment', 'Organization', 'Challenge Rating', 'Challenge Ratings',
                  'Treasure', 'Alignment', 'Advancement', 'Level Adjustment')
_BY_AGE_COLUMNS = ['Age', 'Size', 'Hit Dice (hp)', 'Str', 'Dex', 'Con', 'Int', 'Wis',
                   'Cha', 'Base Attack/Grapple', 'Attack', 'Fort Save', 'Ref Save',
                   'Will Save', 'Breath Weapon DC', 'Frightful Presence DC']
_ABILITIES_COLUMNS = ['Age', 'Speed', 'Initiative', 'Armor Class', 'Special Abilities',
                      'Caster Level', 'SR']
_AGE_GATE = re.compile(r' \(([^()]+)\)$')
_CLERIC_DOMAINS = re.compile(
    r'^\* Can also cast cleric spells and those from the (.+?) domains as arcane spells\.$')
_CASTER_LEVEL = re.compile(r'^(\d+)(?:st|nd|rd|th)$')
_COMBAT_LINE = ('COMBAT', 'Combat')
# A mindless entry (Int —) prints no Skills or Feats lines; the transcription
# preserves the omission (the assassin vine).
_OPTIONAL_LABELS = ('Skills', 'Feats')
# A Level Adjustment of no value prints as an em dash, an en dash, or a plain
# hyphen depending on the entry (the gauth's 'Level Adjustment: -').
_DASH_NONE = ('—', '–', '-')
# The families whose shared rules (their COMBAT prose, or the 'X Traits:'
# block of their description) govern every named variety, with those
# varieties read off the canon headings. A string names a subtype: the
# owner's demon and devil lists are exactly the creatures with it.
_ELEMENTAL_SIZES = ('small', 'medium', 'large', 'huge', 'greater', 'elder')
_LYCANTHROPE_FORMS = {'werebear': ('human', 'bear', 'hybrid'), 'wereboar': ('human', 'boar', 'hybrid'),
                      'wererat': ('human', 'dire-rat', 'hybrid'),
                      'weretiger': ('human', 'tiger', 'hybrid'), 'werewolf': ('human', 'wolf', 'hybrid'),
                      'werewolf-lord': ('human', 'dire-wolf', 'hybrid')}

# Explicit sample-to-template links from the volume headings and descriptions.
# These are references to the template text, not automatic template application.
_TEMPLATE_RULE_IDS = {
    'creating-a-celestial-creature': 'celestial-creature',
    'creating-a-fiendish-creature': 'fiendish-creature',
    'creating-a-ghost': 'ghost',
    'creating-a-half-celestial': 'half-celestial',
    'creating-a-half-dragon': 'half-dragon',
    'creating-a-half-fiend': 'half-fiend',
    'creating-a-lich': 'lich',
    'creating-a-lycanthrope': 'lycanthrope-common',
    'creating-a-skeleton': 'skeleton',
    'creating-a-vampire': 'vampire',
    'creating-a-zombie': 'zombie',
}
def dm_template_catalog(families, template_entries):
    """Expose sourced Monster Manual templates without claiming a generic applier.

    The canonical creation text stays on its Monster Manual family record;
    this catalog supplies stable links and distinguishes the two existing
    summon-template paths from templates intended for manual DM application.
    """
    entries = {entry['id']: entry for entry in template_entries}
    result = {}
    for family_id, template_id in _TEMPLATE_RULE_IDS.items():
        family = families.get(family_id)
        entry = entries.get(template_id)
        if family is None or entry is None:
            continue
        if not family.get('descriptionText'):
            raise ValueError(f'{family_id} has no source creation rules')
        if entry.get('overrideLayer') != 'persistentTemplate':
            continue
        summon_supported = template_id in ('celestial-creature', 'fiendish-creature')
        result[template_id] = dict(
            id=template_id, name=entry['name'], familyId=family_id,
            ruleSourcePath=f'/companions/monsterFamiliesById/{family_id}/descriptionText',
            ruleSourceField='descriptionText',
            eligibilityText=entry.get('applies_to'),
            acquisitionModes=entry.get('acquisitionModes'),
            applicationSupport='summon' if summon_supported else 'manual-dm',
            genericApplicationImplemented=False,
            eligibilityMustBeCheckedFromRules=True,
            referenceOnly=False)
    return result


_TEMPLATE_SAMPLES = {
    'creating-a-ghost': ('sample-ghost',),
    'creating-a-half-celestial': ('sample-half-celestial',),
    'creating-a-half-dragon': ('sample-half-dragon',),
    'creating-a-half-fiend': ('sample-half-fiend',),
    'creating-a-lich': ('sample-lich',),
    'creating-a-skeleton': (
        'human-warrior-skeleton', 'wolf-skeleton', 'owlbear-skeleton', 'troll-skeleton',
        'chimera-skeleton', 'ettin-skeleton', 'advanced-megaraptor-skeleton',
        'cloud-giant-skeleton', 'young-adult-red-dragon-skeleton'),
    'creating-a-vampire': (
        'vampire-human-5th-level-fighter',
        'elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer'),
    'creating-a-zombie': (
        'kobold-zombie', 'human-commoner-zombie', 'troglodyte-zombie', 'bugbear-zombie',
        'ogre-zombie', 'minotaur-zombie', 'wyvern-zombie', 'gray-render-zombie'),
}
_FAMILY_MEMBERS = {
    'angel': ('angel-astral-deva', 'angel-planetar', 'angel-solar'),
    'archon': ('lantern-archon', 'hound-archon', 'trumpet-archon'),
    'demon': 'demon',
    'devil': 'devil',
    'eladrin': ('bralani', 'ghaele'),
    'elemental': tuple(f'{element}-elemental-{size}' for element in ('air', 'earth', 'fire', 'water')
                       for size in _ELEMENTAL_SIZES),
    'genie': ('djinni', 'efreeti', 'janni'),
    'giant': ('cloud-giant', 'fire-giant', 'frost-giant', 'frost-giant-jarl-8th-level-blackguard',
              'hill-giant', 'stone-giant', 'storm-giant'),
    'golem': ('clay-golem', 'flesh-golem', 'iron-golem', 'stone-golem', 'greater-stone-golem'),
    'guardinal': ('avoral', 'leonal'),
    'hag': ('annis', 'green-hag', 'sea-hag'),
    'inevitable': ('kolyarut', 'marut', 'zelekhut'),
    'lycanthrope': (*(f'{base}-{form}-form' for base, forms in _LYCANTHROPE_FORMS.items()
                      for form in forms),
                    'hill-giant-dire-wereboar-giant-form', 'hill-giant-dire-wereboar-dire-boar-form',
                    'hill-giant-dire-wereboar-hybrid-boar-form'),
    'mephit': tuple(f'{kind}-mephit' for kind in ('air', 'dust', 'earth', 'fire', 'ice', 'magma',
                                                   'ooze', 'salt', 'steam', 'water')),
    'naga': ('dark-naga', 'guardian-naga', 'spirit-naga', 'water-naga'),
    'nightshade': ('nightcrawler', 'nightwalker', 'nightwing'),
    'ooze': ('black-pudding', 'elder-black-pudding', 'gelatinous-cube', 'gray-ooze', 'ochre-jelly'),
    'slaad': ('red-slaad', 'blue-slaad', 'green-slaad', 'gray-slaad', 'death-slaad'),
    'sphinx': ('androsphinx', 'criosphinx', 'gynosphinx', 'hieracosphinx'),
    'sprite': ('grig', 'nixie', 'pixie'),
    'swarm': ('bat-swarm', 'centipede-swarm', 'hellwasp-swarm', 'locust-swarm', 'rat-swarm',
              'spider-swarm'),
    'yuan-ti': ('yuan-ti-pureblood', 'yuan-ti-halfblood', 'yuan-ti-abomination'),
}
_TRAITS_HEADING = re.compile(r"^[A-Z][\w' ]+ Traits: ", re.MULTILINE)
_AC = re.compile(r'^([-–]?\d+) \((.+?)\),? ?touch ?([-–]?\d+), flat-footed ?([-–]?\d+)$')
_AC_NO_FLAT = re.compile(r'^(-?\d+) \((.+?)\), touch (-?\d+), flat-footed (— \(see text\))$')
_AC_SHIELD_PAIR = re.compile(r'^(-?\d+) \(([^()]+)\) or (-?\d+) \(([^()]+)\), touch (-?\d+), '
                             r'flat-footed (-?\d+) or (-?\d+)$')
# The volume S stirge notes its attached grapple: '+1/–11 (+1 when attached)'.
_BAB = re.compile(r'^([+–-]?\d+|[—–])(?:/([+–-]?\d+|[—–]))?(?: \(([^()]+)\))?$')
_ABILITY_ABBRS = {'Strength': 'Str', 'Dexterity': 'Dex', 'Constitution': 'Con',
                  'Intelligence': 'Int', 'Wisdom': 'Wis', 'Charisma': 'Cha'}
_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
          'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11,
          'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
          'sixteen': 16}
# The golems' magic-item summary: 'CL 11th; Craft Construct, animate objects,
# ..., caster must be at least 11th level; Price 40,000 gp; Cost 21,500 gp +
# 1,540 XP.'
# The homunculus prints no caster level and is never sold: 'Craft Construct,
# arcane eye, ..., caster must be at least 4th level; Price — (never sold);
# Cost 1,050 gp + 78 XP.'
_CONSTRUCTION = re.compile(r'(?:CL (\d+)(?:st|nd|rd|th); )?((?:Craft Construct|[^.;\n]*?Craft)[^;\n]*?); '
                           r'Price (?:([\d,]+) gp|— \(never sold\)); '
                           r'Cost ([\d,]+) gp \+ ([\d,]+) XP\.')
# A Challenge Rating or Level Adjustment may carry a variant note:
# '5 (noble 8)', '8 (elder 9)', '+4 (elder +6)', '+5 (cohort)'.
_VARIANT_NOTE = re.compile(r'^(.+?) \(([^()]+)\)$')
_FRACTIONAL_CR = {'1/2': 0.5, '1/3': 1 / 3, '1/4': 0.25, '1/6': 1 / 6, '1/8': 0.125}
# The volume G two-HD-pool stat block (the frost giant jarl's racial plus
# class dice): '14d8+84 plus 8d10+48 (231 hp)'.
_HD_POOL = re.compile(r'(\d+)d(\d+)([+-]\d+)?')
# The volume HI harpy archer prints its pools summed with one shared bonus:
# '7d8 + 7d10 + 28 (103 hp)'.
_HD_SUMMED = re.compile(r'^(\d+d\d+(?: \+ \d+d\d+)+)(?: ([+–-]) (\d+))? \(([\d,]+) hp\)$')


def _slug(text):
    # An apostrophe drops out ('THE LICH'S PHYLACTERY' → the-lichs-phylactery).
    text = re.sub(r"(?<=\w)['\'](?=\w)", '', text)
    return re.sub(r'[^a-z0-9]+', '-', re.sub(r'\s+', ' ', text).strip().lower()).strip('-')


def _signed(text):
    """'+1' / '2' / '–1' — the corpus prints minus signs as dashes."""
    value = text.strip().replace('–', '-').replace('—', '-')
    if value == '-':
        return None
    return int(value)


def _title_case(heading):
    name = ' '.join(part.capitalize() for part in heading.split(' '))
    # An alias heading keeps its parenthetical capitalized too
    # ('BARBED DEVIL (HAMATULA)' names 'Barbed Devil (Hamatula)').
    return re.sub(r'\(([^)]+)\)', lambda match: '(' + match.group(1).capitalize() + ')', name)


def _paragraphs(text):
    """The paragraph list: blank-line delimited, wrapped lines reflowed."""
    return [' '.join(part.split('\n')) for part in text.split('\n\n') if part.strip()]


def _entry_description_paragraphs(prose_lines):
    """The entry's lore paragraphs for a race-option description: the prose
    before the COMBAT header, blank-line delimited, reflowed, with the
    flavor-quote paragraph (the four-space indented one) excluded."""
    paragraphs, current, flavor = [], [], False
    for line in prose_lines:
        if line.strip() in _SECTION_HEADERS:
            break
        if not line.strip():
            if current:
                paragraphs.append((current, flavor))
            current, flavor = [], False
            continue
        current.append(line.strip())
        if line.startswith('    '):
            flavor = True
    if current:
        paragraphs.append((current, flavor))
    return [' '.join(lines) for lines, is_flavor in paragraphs if not is_flavor]


def _split_sections(prose_lines):
    """Split the entry's prose at its COMBAT/FEATURES/TRAITS headers. Blank
    lines survive so the paragraph structure stays recoverable; the
    description side is always present, the others only when their header is."""
    order = ['descriptionText', 'combatText', 'featuresText', 'traitsText',
             'tacticsText', 'constructionText', 'amuletText']
    current, buffers = 'descriptionText', {key: [] for key in order}
    for line in prose_lines:
        stripped = line.strip()
        if stripped in _SECTION_HEADERS:
            current = _SECTION_HEADERS[stripped]
        else:
            buffers[current].append(line)
    result = {}
    for key in order:
        text = '\n'.join(buffers[key]).strip()
        if key == 'descriptionText' or text:
            result[key] = text
    return result


def _entries(text):
    """Split the file into (heading, heading_line, body_lines) entries.

    Entry headings are the all-caps lines that are not the file title and not
    the COMBAT/FEATURES/TRAITS headers. The character-rules sidebars ('AZERS
    AS CHARACTERS') are entries of their own kind — the race-option sections.
    """
    title = text[0].strip()
    headings = []
    for index, line in enumerate(text, 1):
        if not _CAPS_TITLE.fullmatch(line) or _HEADER_EXCLUDED.fullmatch(line):
            continue
        if line.strip() == title:
            continue
        headings.append((index, line))
    entries = []
    for position, (index, heading) in enumerate(headings):
        end = headings[position + 1][0] - 1 if position + 1 < len(headings) else len(text)
        entries.append((heading, index, text[index:end]))
    return entries


def _field_rows(body):
    """The table field rows: [(offset, label, values)]."""
    rows = []
    for offset, line in enumerate(body):
        match = _LABEL_LINE.match(line)
        if match:
            values = line[match.end():].split('\t')
            rows.append((offset, match.group(1), [value.strip() for value in values]))
    return rows


def _is_prose_block_start(line):
    """A real stat block's Hit Dice value opens with a dice count — a folded
    racial-trait sidebar's 'Racial Hit Dice: A bugbear begins...' does not."""
    return (re.search(r' Hit Dice: ?\d', line) is not None
            and not line.startswith('\t'))


def _prose_block(body):
    """The inline prose stat block: (start, end_after, joined) or None."""
    start = next((offset for offset, line in enumerate(body)
                  if _is_prose_block_start(line)), None)
    if start is None:
        return None
    end = next((offset for offset in range(start + 1, len(body))
                if not body[offset].strip()), len(body))
    return start, end, ' '.join(part.strip() for part in body[start:end])


def _split_fields(block, owner):
    """Cut the joined prose block at its labels; fail closed on missing ones.

    Skills and Feats are optional: a mindless entry (Int —) prints neither
    line and the transcription preserves the omission — the assassin vine
    carries no Skills or Feats at all. Absent optional fields record None.
    A required label run into the previous word defeats the word-boundary
    scan; it is adopted when it occurs exactly once, and refused as ambiguous
    otherwise.
    """
    positions = {match.group(1): match.start() for match in _LABEL_SCAN.finditer(block)}
    for label in [label for label in FIELD_LABELS if label not in positions]:
        occurrences = [match.start() for match in re.finditer(re.escape(label) + ':', block)]
        if len(occurrences) > 1:
            raise ValueError(f'{owner}: ambiguous {label} ({len(occurrences)} occurrences)')
        if occurrences:
            positions[label] = occurrences[0]
    missing = [label for label in FIELD_LABELS
               if label not in positions and label not in _OPTIONAL_LABELS]
    if missing:
        raise ValueError(f'{owner} block missing {missing}')
    ordered = sorted(positions.items(), key=lambda item: item[1])
    values = {}
    for index, (label, position) in enumerate(ordered):
        end = ordered[index + 1][1] if index + 1 < len(ordered) else len(block)
        values[label] = block[position + len(label) + 1:end].strip()
    for label in _OPTIONAL_LABELS:
        values.setdefault(label, None)
    return values, ordered[0][1]


def _split_top_level(text, separator=', '):
    """Split on a separator that is not inside parentheses."""
    parts, depth, start = [], 0, 0
    for index, char in enumerate(text):
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
        elif depth == 0 and text.startswith(separator, index):
            parts.append(text[start:index])
            start = index + len(separator)
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def _skills(skills_text):
    """The Skills line typed into rows: name, parenthesized subname or note,
    modifier, and the footnote star (its prose lives in the combat text)."""
    if skills_text is None:
        return None
    if skills_text.strip() in _DASH_NONE:
        return []
    rows = []
    for part in _split_top_level(skills_text):
        match = re.match(r'^(.+?) ([+–-]?\d+)(\*)?( \(([^)]+)\))?(\*)?$', part)
        if match is None:
            raise ValueError(f'Unparseable skill entry: {part!r}')
        name, note_or_subname = match.group(1).strip(), match.group(5)
        footnote = bool(match.group(3) or match.group(6))
        subname, note = None, None
        if note_or_subname is not None:
            if re.match(r'^[+–-]', note_or_subname):
                note = note_or_subname
            else:
                subname, note = note_or_subname, None
        rows.append(dict(name=name, subname=subname, modifier=_signed(match.group(2)),
                         note=note, footnote=bool(footnote)))
    return rows


def _canon_minus(text):
    """The AC parse reads a hyphen-minus; the record keeps the canon's en dash
    minus sign ('\u20131 size, +2 Dex')."""
    return re.sub(r'(?<![\w\-\u2013\u2014.])-(?=\d)', '\u2013', text)


def _feats(feats_text):
    """The Feats line typed into rows; the superscript-B bonus-feat marker
    (corrected to a spaced ' B' at intake) flags bonusFeat."""
    if feats_text is None:
        return None
    if feats_text.strip() in _DASH_NONE:
        return []
    rows = []
    for part in _split_top_level(feats_text):
        bonus = part.endswith(' B')
        rows.append(dict(name=part[:-2].strip() if bonus else part, bonusFeat=bonus))
    return rows


def _dragon_header_offset(body):
    return next((offset for offset, line in enumerate(body)
                 if _DRAGON_HEADER.match(line)), None)


def _split_dragon_header(line, owner):
    """Cut the variety's one-line header at its stat labels; fail closed."""
    positions = {}
    for label in _DRAGON_FIELDS:
        occurrences = [match.start()
                       for match in re.finditer(re.escape(label) + ':', line)]
        if label in ('Challenge Rating', 'Challenge Ratings') and not occurrences:
            continue  # the header carries exactly one of the two forms
        if len(occurrences) != 1:
            raise ValueError(f'{owner}: expected one {label}: label '
                             f'(found {len(occurrences)})')
        positions[label] = occurrences[0]
    if 'Challenge Rating' not in positions and 'Challenge Ratings' not in positions:
        raise ValueError(f'{owner}: header without a Challenge Rating label')
    ordered = sorted(positions.items(), key=lambda item: item[1])
    values = {}
    for index, (label, position) in enumerate(ordered):
        end = ordered[index + 1][1] if index + 1 < len(ordered) else len(line)
        values[label] = line[position + len(label) + 1:end].strip()
    return line[:ordered[0][1]].strip(), values


def _per_age_values(text, owner):
    """'Wyrmling 3; very young 4; ...' (and the Level Adjustment form with an
    'others —' fallback) → {age-key: value}, fallback."""
    values, fallback = {}, None
    for segment in text.split(';'):
        segment = segment.strip()
        match = re.match(r'^(.+?) ([+–-]?\d+|—)$', segment)
        if match is None:
            raise ValueError(f'{owner}: unreadable per-age value {segment!r}')
        value = None if match.group(2) in _DASH_NONE else _signed(match.group(2))
        if match.group(1).strip().lower() == 'others':
            fallback = value
        else:
            values[match.group(1).strip().lower()] = value
    return values, fallback


def _dragon_tables(body, owner):
    """The by-age tables: one per '\tAge\t'-led header row, each data row
    one age category. A wrapped or short row fails closed."""
    tables, scan_from = [], 0
    while True:
        header_offset = next((offset for offset in range(scan_from, len(body))
                              if body[offset].startswith('\tAge\t')), None)
        if header_offset is None:
            break
        title_offset = next((offset for offset in range(header_offset - 1, -1, -1)
                             if body[offset].strip()), None)
        if title_offset is None:
            raise ValueError(f'{owner}: age table without a title line')
        columns = [cell.strip() for cell in body[header_offset].lstrip('\t').split('\t')]
        rows, scan = [], header_offset + 1
        while (scan < len(body) and body[scan].strip()
               and not body[scan].startswith('\t') and '\t' in body[scan]):
            cells = [cell.strip() for cell in body[scan].split('\t')]
            if len(cells) != len(columns):
                raise ValueError(f'{owner}: {cells[0]!r} row carries {len(cells)} cells '
                                 f'for {len(columns)} columns')
            rows.append(cells)
            scan += 1
        if not rows:
            raise ValueError(f'{owner}: age table without data rows')
        tables.append(dict(title=body[title_offset].strip(), columns=columns, rows=rows,
                           start=title_offset, end=scan))
        scan_from = scan
    return tables


_DRAGON_WEAPONS = {
    # The DRAGON, TRUE combat prose: each weapon's Strength multiplier, and
    # whether it is a secondary attack (–5) or a no-roll special attack.
    '1 Bite': dict(name='bite', count=1, strength=1.0, kind='primary'),
    '2 Claws': dict(name='claw', count=2, strength=0.5, kind='secondary'),
    '2 Wings': dict(name='wing', count=2, strength=0.5, kind='secondary'),
    '1 Tail Slap': dict(name='tail slap', count=1, strength=1.5, kind='secondary'),
    '1 Crush': dict(name='crush', count=1, strength=1.5, kind='special'),
    '1 Tail Sweep': dict(name='tail sweep', count=1, strength=1.5, kind='special'),
}


def _apply_dragon_size_table(text, creatures):
    """The 'Dragon Space/Reach, Attacks, and Damage' table onto every
    age record: space/reach and the natural weapons its size can employ,
    bonuses derived from the table's rules (bite plus Str, secondary
    attacks at –5 with half Str, tail slap/crush/sweep at 1-1/2 Str)."""
    dragons = [record for record in creatures.values() if record.get('ageCategory')]
    if not dragons:
        return
    title = text.index('Dragon Space/Reach, Attacks, and Damage')
    columns = text[title + 1].split('\t')
    if columns[:2] != ['Size', 'Space/Reach*'] or set(columns[2:]) != set(_DRAGON_WEAPONS):
        raise ValueError(f'dragon size table header {columns}')
    by_size = {}
    for line in text[title + 2:]:
        cells = line.split('\t')
        if len(cells) != len(columns):
            break
        by_size[cells[0].lower()] = cells
    if len(by_size) != 7:
        raise ValueError(f'dragon size table rows {sorted(by_size)}')
    for record in dragons:
        cells = by_size[record['sizeId']]
        space, reach, note = statblock_fields.space_reach(cells[1])
        record['spaceReachText'] = cells[1]
        record['spaceReach'] = dict(spaceFeet=space, reachFeet=reach, note=note,
                                    derived='dragon-size-table')
        strength_bonus = ability_modifier(record['abilityScores']['str'])
        attacks = []
        for column, dice in zip(columns[2:], cells[2:]):
            if dice in _DASH_NONE:
                continue
            weapon = _DRAGON_WEAPONS[column]
            attack = dict(name=weapon['name'], count=weapon['count'], damageDice=dice,
                          damageBonus=math.floor(strength_bonus * weapon['strength']),
                          attackKind=weapon['kind'])
            if weapon['kind'] == 'primary':
                attack['attackBonus'] = record['attackBonus']
            elif weapon['kind'] == 'secondary':
                attack['attackBonus'] = record['attackBonus'] - 5
            else:
                attack['saveDc'] = record['breathWeapon']['dc']
            attacks.append(attack)
        record['dragonAttacks'] = attacks


def _dragon_records(heading, entry_line, body, file_name):
    """One record per age-category row: the by-age table's figures typed over
    the variety's shared header fields, prose, and combat section."""
    header_offset = _dragon_header_offset(body)
    classification, values = _split_dragon_header(body[header_offset], heading)
    subtype = re.match(r'^Dragon \((\w+)\)', classification).group(1).lower()
    cr_values, _ = _per_age_values(values.get('Challenge Ratings')
                                   or values['Challenge Rating'], heading)
    if sorted(cr_values) != sorted(age.lower() for age in _AGE_NAMES):
        raise ValueError(f'{heading}: Challenge Rating map does not cover twelve ages')
    la_values, la_fallback = _per_age_values(values['Level Adjustment'], heading)
    tables = _dragon_tables(body, heading)
    if len(tables) != 2 or tables[0]['columns'] != _BY_AGE_COLUMNS \
            or tables[1]['columns'] != _ABILITIES_COLUMNS:
        raise ValueError(f'{heading}: expected the two by-age tables')
    for table in tables:
        if [row[0] for row in table['rows']] != list(_AGE_NAMES):
            raise ValueError(f'{heading}: {table["title"]!r} rows are not the twelve ages')
    ability_rows = {row[0]: row[1:] for row in tables[1]['rows']}
    # 'It gains the abilities indicated for its age plus all previous ones'
    # (DRAGON, TRUE): each age carries every earlier age's cell too.
    cumulative_cells, gained = {}, []
    for row in tables[1]['rows']:
        if row[4] not in _DASH_NONE and row[4].strip():
            gained.append(row[4].strip())
        cumulative_cells[row[0]] = list(gained)
    # Each age's own stat block: the variety header line plus, for both
    # by-age tables, the title, the header row, and that age's row.
    own_rows = {age: [body[header_offset]] for age in _AGE_NAMES}
    for table in tables:
        span = body[table['start']:table['end']]
        header_row = next(line for line in span if line.startswith('\tAge\t'))
        for line in span:
            age_cell = line.split('\t')[0]
            if age_cell in own_rows:
                own_rows[age_cell].extend([table['title'], header_row, line])
    skip = set()
    for table in tables:
        skip.update(range(table['start'], table['end']))
    prose, footnote = [], None
    for offset, line in enumerate(body):
        if offset == header_offset or offset in skip:
            continue
        if line.startswith('* '):
            domains = _CLERIC_DOMAINS.match(line.strip())
            if domains is None:
                raise ValueError(f'{heading}: unexpected table footnote {line.strip()!r}')
            footnote = line.strip()
            continue
        prose.append(line)
    sections = _split_sections(prose)
    records = []
    for row in tables[0]['rows']:
        age = row[0]
        (size_letter, hd_text, str_text, dex_text, con_text, int_text, wis_text,
         cha_text, bab_text, attack_text, fort_text, ref_text, will_text,
         breath_text, frightful_text) = row[1:]
        (speed, initiative_text, ac_text, abilities_cell,
         caster_text, sr_text) = ability_rows[age]
        size = _DRAGON_SIZE[size_letter]
        count, sides, bonus, hit_points, fractional = statblock_fields.hit_dice(
            re.sub(r'\((\d+)\)$', r'(\1 hp)', hd_text))
        bab_match = _BAB.match(bab_text)
        if bab_match is None or bab_match.group(2) is None:
            raise ValueError(f'{heading} ({age}): unreadable Base Attack/Grapple {bab_text!r}')
        ac_match = _AC.match(ac_text.replace('–', '-'))
        breath_match = re.match(r'^(\d+d\d+) \((\d+)\)$', breath_text)
        if ac_match is None or breath_match is None:
            raise ValueError(f'{heading} ({age}): unreadable AC or breath weapon')
        caster_match = _CASTER_LEVEL.match(caster_text)
        if caster_text not in _DASH_NONE and caster_match is None:
            raise ValueError(f'{heading} ({age}): unreadable caster level {caster_text!r}')
        la_value = la_values.get(age.lower(), la_fallback)
        # Latest cell first, so the age's highest damage reduction wins.
        defenses = statblock_fields.defenses(', '.join(reversed(cumulative_cells[age])))
        defenses['spellResistance'] = None if sr_text in _DASH_NONE else int(sr_text)
        record = dict(
            id=_slug(f'{heading} ({age})'),
            name=f'{_title_case(heading)} ({_title_case(age)})', kind='creature',
            classification=classification,
            sizeId=size, typeId='dragon', subtypes=[subtype],
            statBlockText='\n'.join(own_rows[age]),
            ageCategory=age.lower(), ageCategoryIndex=_AGE_NAMES.index(age) + 1,
            hitDice=dict(count=count, sides=sides, bonus=bonus,
                         hitPoints=hit_points, fractional=fractional),
            hitPoints=hit_points, hitDiceText=hd_text,
            initiativeText=initiative_text, initiative=_signed(initiative_text),
            speedText=speed, speeds=statblock_fields.speeds(speed),
            armorClassText=ac_text,
            armorClass=dict(total=int(ac_match.group(1)),
                            components=_canon_minus(ac_match.group(2).strip()),
                            touchAc=int(ac_match.group(3)),
                            flatFootedAc=int(ac_match.group(4))),
            baseAttackGrappleText=bab_text,
            baseAttackBonus=_signed(bab_match.group(1)),
            grappleBonus=_signed(bab_match.group(2)),
            attackText=attack_text, fullAttackText=None,
            attackBonus=_signed(attack_text),
            meleeAttack=None, fullAttack=None,
            attackAlternatives=False, fullAttackMultiweapon=False,
            spaceReach=None,
            savesText=f'Fort {fort_text}, Ref {ref_text}, Will {will_text}',
            saves=dict(fort=_signed(fort_text), ref=_signed(ref_text),
                       will=_signed(will_text)),
            abilityScores=dict(str=int(str_text), dex=int(dex_text), con=int(con_text),
                               int=int(int_text), wis=int(wis_text), cha=int(cha_text)),
            abilityScoresText=(f'Str {str_text}, Dex {dex_text}, Con {con_text}, '
                               f'Int {int_text}, Wis {wis_text}, Cha {cha_text}'),
            breathWeapon=dict(damageText=breath_match.group(1),
                              dc=int(breath_match.group(2))),
            frightfulPresenceDC=None if frightful_text in _DASH_NONE
            else int(frightful_text),
            specialAbilitiesByAgeText=abilities_cell,
            specialAbilitiesCumulativeText=', '.join(cumulative_cells[age]),
            casterLevelText=caster_text,
            casterLevel=int(caster_match.group(1)) if caster_match else None,
            specialAttackNames=[], specialQualityNames=[], skills=None, feats=None,
            **defenses,
            environmentText=values['Environment'],
            organizationText=values['Organization'],
            treasureText=values['Treasure'], alignmentText=values['Alignment'],
            challengeRatingText=str(cr_values[age.lower()]),
            challengeRating=cr_values[age.lower()],
            advancementText=values['Advancement'],
            levelAdjustmentText='—' if la_value is None else f'+{la_value}',
            levelAdjustment=la_value,
            source={'file': file_name, 'line': entry_line + header_offset},
            descriptionText=sections.get('descriptionText', ''),
            combatText=sections.get('combatText', ''))
        if footnote is not None:
            record['clericSpellDomainsText'] = footnote
            record['clericSpellDomains'] = [
                part.removeprefix('and ').strip()
                for part in _split_top_level(
                    _CLERIC_DOMAINS.match(footnote).group(1), ', ')]
        records.append(record)
    return records


_SLA_ENTRY = re.compile(r'^(?:and )?(.+?)(?: \((?:DC (\d+))?(?:, )?(?:caster level (\d+)(?:st|nd|rd|th))?\))?'
                        r'(?: (as the spell cast by .+))?$')
_SLA_PROSE_SPELL = re.compile(r'(?:can use|effect of|functions like)\s+(?:an?\s+)?'
                              r"([a-z][a-z '/]+?)(?: spell)?\s*\(([^)]*)\)")


def _sla_entry(entry):
    """One spell-like entry: the name with its save DC, and the per-entry
    caster level and casting note the mephits print ('magic missile (caster
    level 3rd)', 'chill metal (DC 14, caster level 6th)', 'scorching ray
    (DC 14) as the spell cast by a 3rd-level sorcerer'). The nightwalker's
    list closes on 'and unholy blight'; the conjunction drops."""
    match = _SLA_ENTRY.match(entry)
    row = dict(name=match.group(1).strip(), dc=int(match.group(2)) if match.group(2) else None)
    if match.group(3):
        row['casterLevel'] = int(match.group(3))
    if match.group(4):
        row['note'] = match.group(4)
    return row


def _sla_prose(text):
    """The mephits' prose cadences: 'Once per hour an air mephit can ...
    duplicating the effect of a blur spell (caster level 3rd). Once per day
    it can use gust of wind (DC 14, caster level 6th).' Each sentence run
    types its spell with the DC and caster level from its parenthetical; a
    run naming no spell (the salt mephit's moisture draw, the steam mephit's
    boiling rainstorm) is an untyped use, kept with its cadence."""
    lists, untyped = dict(hour=[], day=[], week=[]), []
    for run in re.finditer(r'Once per (hour|day|week),?\s+(.*?)(?=Once per (?:hour|day|week)|\Z)',
                           text, re.DOTALL):
        cadence, body = run.groups()
        spell = _SLA_PROSE_SPELL.search(body)
        if spell is None:
            dc = re.search(r'DC (\d+)', body)
            level = re.search(r'caster level (\d+)(?:st|nd|rd|th)', body)
            untyped.append(dict(cadence=f'1/{cadence}', count=1,
                                text=f'Once per {cadence} {body.strip()}',
                                dc=int(dc.group(1)) if dc else None,
                                casterLevel=int(level.group(1)) if level else None))
            continue
        row = _sla_entry(f'{spell.group(1).strip()} ({spell.group(2)})')
        if not re.fullmatch(r'(?:DC \d+)?(?:, )?(?:caster level \d+(?:st|nd|rd|th))?',
                            spell.group(2)):
            row = dict(name=spell.group(1).strip(), dc=None)
        lists[cadence].append(dict(row, count=1))
    return lists, untyped


def _sla_counted_prose(text):
    """The unicorn's prose list: 'Unicorns can use detect evil at will ...
    Once per day a unicorn can use greater teleport to move ... A unicorn can
    use cure light wounds three times per day and cure moderate wounds once
    per day (caster level 5th) ... Once per day it can use neutralize poison
    (DC 21, caster level 8th)'. None when the body has no counted run."""
    counted = re.search(r'can use ([a-z ]+?) (\w+) times per day and ([a-z ]+?) once per day'
                        r' \(caster level (\d+)(?:st|nd|rd|th)\)', text)
    if counted is None or counted.group(2) not in _WORDS:
        return None
    at_will = [dict(name=name, dc=None)
               for name in re.findall(r'can use ([a-z ]+?) at will', text)]
    per_day = [dict(name=name, dc=None, count=1)
               for name in re.findall(r'Once per day [^.]*?can use ([a-z ]+?) to ', text)]
    level = int(counted.group(4))
    per_day += [dict(name=counted.group(1), dc=None, casterLevel=level,
                     count=_WORDS[counted.group(2)]),
                dict(name=counted.group(3), dc=None, casterLevel=level, count=1)]
    for name, dc, caster in re.findall(r'Once per day it can use ([a-z ]+?) \((?:DC (\d+), )?'
                                       r'caster level (\d+)(?:st|nd|rd|th)\)', text):
        per_day.append(dict(name=name, dc=int(dc) if dc else None, casterLevel=int(caster),
                            count=1))
    return at_will, per_day


def _sla_body(text):
    """A spell-like-ability body typed out: 'At will—blink, levitate
    (DC 14); 1/day—charm monster (DC 16). Caster level ...'. The cadence
    segments and the caster-level clause may come in either order (the
    aboleth states the caster level first, the barghest last)."""
    at_will, per_day, per_week, per_hour = [], [], [], []
    caster_level, caster_level_text = None, None
    caster_match = re.search(r'Caster level (?:equals ([^.]+?)\.|(\d+)(?:st|nd|rd|th))', text)
    if caster_match:
        if caster_match.group(1):
            caster_level_text = caster_match.group(1).strip()
        else:
            caster_level = int(caster_match.group(2))
    cadence_text = None
    # A body may restate the caster level partway (the storm giant's '2/day
    # - control weather, levitate. Caster level 15th. ... 1/day - call
    # lightning ...'); the entries after a restated clause carry it.
    clause_positions = [(match.start(), int(match.group(1)))
                        for match in re.finditer(r'Caster level (\d+)(?:st|nd|rd|th)', text)]
    restated = [(position, level) for position, level in clause_positions[1:]
                if level != caster_level]
    offset = 0
    # The titan's lists close on alignment-gated extras: 'In addition,
    # titans of good or neutral alignment can use the following additional
    # spell-like abilities' — the entries after that paragraph carry the
    # gate as `alignmentCondition`.
    condition = None
    # The cadence lists scan per paragraph: a list may end without its
    # semicolon (the horned devil's at-will run), so a blank line must end
    # the segment instead of being swallowed into it.
    for paragraph in text.split('\n\n'):
        paragraph_start = text.index(paragraph, offset)
        offset = paragraph_start + len(paragraph)
        gate_match = re.match(r'^(?:In addition, )?\w+ of (.+?) alignment can use the following '
                              r'additional spell-like abilities', paragraph)
        if gate_match:
            condition = gate_match.group(1)
            continue
        # The segment pattern carries balanced flat paren groups so an age
        # gate's internal ';'/'.' (the black dragon's 'radius 10 feet per age
        # category') does not truncate the list.
        for segment_match in re.finditer(
                r'(At will|\d+/day|\d+/week|\d+/round|\d+/minute|\d+/hour)\s*[—–-]\s*'
                r'((?:[^;.()]|\([^)]*\))+)', paragraph):
            cadence, segment = segment_match.groups()
            position = paragraph_start + segment_match.start()
            entry_level = next((level for clause, level in reversed(restated)
                                if clause < position), None)
            entries = []
            for entry in _split_top_level(segment):
                # The pegasus's 'detect good and detect evil within a 60-foot
                # radius': two spells sharing one area note.
                paired = re.fullmatch(r'(.+?) and (.+?) (within an? \d+-foot radius)', entry.strip())
                entries += ([(paired.group(1), paired.group(3)), (paired.group(2), paired.group(3))]
                            if paired else [(entry, None)])
            for entry, area in entries:
                row = _sla_entry(entry)
                if area is not None:
                    row['note'] = area
                gate = _AGE_GATE.search(row['name'])
                if gate is not None and ('older' in gate.group(1)
                                         or gate.group(1).strip() == 'great wyrm'):
                    # The dragons' age-gated lists print the gate after the
                    # name ('darkness (juvenile or older; radius ...)').
                    row['ageGate'] = gate.group(1)
                    row['name'] = row['name'][:gate.start()].strip()
                if entry_level is not None:
                    row['casterLevel'] = entry_level
                if condition is not None:
                    row['alignmentCondition'] = condition
                if cadence == 'At will':
                    at_will.append(row)
                elif cadence.endswith('/week'):
                    # The inevitables' '1/week - geas/quest' list.
                    per_week.append(dict(row, count=int(cadence.split('/', 1)[0])))
                elif cadence.endswith('/hour'):
                    # The fire and ice mephits' '1/hour - ...' lists.
                    per_hour.append(dict(row, count=int(cadence.split('/', 1)[0])))
                else:
                    per_day.append(dict(row, count=int(cadence.split('/', 1)[0])))
    untyped = []
    counted = None
    if not at_will and not per_day and not per_week and not per_hour:
        counted = _sla_counted_prose(text)
    if counted is not None:
        at_will, per_day = counted
    elif not at_will and not per_day and not per_week and not per_hour \
            and re.search(r'Once per (?:hour|day|week),?\s+(?!.*following abilit)', text):
        prose, untyped = _sla_prose(text)
        per_hour, per_day, per_week = prose['hour'], prose['day'], prose['week']
    if not at_will and not per_day and not per_week and not per_hour and not untyped:
        # The devourer's trapped-essence list prints as a once-per-round
        # pool: 'Once per round, a devourer can use one of the following
        # abilities: confusion (DC 17), ...'. The entries are usable each
        # round while the essence fuels them.
        match = re.search(r'Once per (round|day|week),? [^.]*?following abilities?: ([^;.]+)', text)
        if match is None:
            raise ValueError(f'Unparseable spell-like-ability body: {text[:80]!r}')
        cadence_text = f'Once per {match.group(1)}'
        for entry in _split_top_level(match.group(2)):
            parsed = re.match(r'^(.+?)(?: \(DC (\d+)\))?$', entry)
            at_will.append(dict(name=parsed.group(1).strip(),
                                dc=int(parsed.group(2)) if parsed.group(2) else None))
    body = dict(atWill=at_will, perDay=per_day, casterLevel=caster_level,
                casterLevelText=caster_level_text, cadenceText=cadence_text)
    if per_week:
        body['perWeek'] = per_week
    if per_hour:
        body['perHour'] = per_hour
    if untyped:
        body['untypedUses'] = untyped
    return body


# The sample lich prints 'Wizard Spells Prepared' with no 'Typical'.
# The volume TUVWXYZ troll hunter prints 'Typical Ranger Spells Prepared'.
_SPELLS_KNOWN = re.compile(r'(?:Typical )?(?:Sorcerer|Cleric|Blackguard|Paladin|Bard|Wizard|Ranger)? ?Spells (?:Known|Prepared) '
                           r'\(([^;)]+?)(?:;|,)\s*(?:base )?save DC ([^)]+)\):')


def _known_spells(text):
    """The Spells block: slots and save DC, one list per spell level —
    the couatl's inline list, the drider's sorcerer list on the colon's own
    line, and the ghaele's/queen's per-level paragraphs ('0 - cure minor
    wounds, ...'). A trailing star marks a domain spell."""
    match = _SPELLS_KNOWN.search(text)
    slots, dc = match.groups()
    levels = {}
    for level, names in re.findall(r'(\d+)(?:st|nd|rd|th)?\s*[—–-]\s*([^;]+)',
                                   text[match.end():]):
        key = re.sub(r'(st|nd|rd|th)$', '', level)
        rows = []
        for name in _split_top_level(names.strip().rstrip('.')):
            # The celestial charger's 'aid* (2)' stars the name ahead of
            # its count.
            counted = re.fullmatch(r'(.+?)\* (\(\d+\))', name.strip())
            if counted:
                name = f'{counted.group(1)} {counted.group(2)}*'
            domain_spell = name.endswith('*')
            rows.append(dict(name=name.rstrip('*').strip(),
                             domainSpell=domain_spell or None))
        levels[key] = rows
    if not levels:
        raise ValueError(f'Unparseable spells-known block: {text[:80]!r}')
    return dict(slotsText=slots.strip(), saveDcText=dc.strip(), levels=levels)


_BREATH_HEAD = re.compile(r'^Breath Weapon \(Su\): (\d+)-foot (cone|line|cube)(?: of ([^,]+?))?, ')
_BREATH_FREQUENCY = re.compile(r'\b(once every \d*d?\d+(?:\+\d+)? rounds|once per (?:hour|day)|\d+/day)')
_BREATH_SAVE = re.compile(r'\b(Reflex|Fortitude|Will) (half )?DC (\d+)(?: (half|negates))?')
_BREATH_RIDER = re.compile(r'imposes an? \u2013(\d+) penalty to AC and an? \u2013(\d+) penalty on '
                           r'attack rolls for (\d+) rounds')


def _breath_weapon(text):
    """A 'Breath Weapon (Su): 10-foot cone of magma, damage 1d4 fire, Reflex
    DC 12 half. Living creatures that fail ...' paragraph typed: the shape,
    size and substance, the damage dice and energy, the save, any printed
    frequency, and a failed-save rider (the mephits' AC and attack penalty).
    `damageText` and `dc` keep the true dragons' field names. A paragraph in
    another form (the chimera's table, the iron golem's gas) types None."""
    head = _BREATH_HEAD.match(text)
    cloud = _BREATH_CLOUD.match(text)
    if head is None and cloud is None:
        return None
    first = text.split('\n\n')[0]
    damage = re.search(r'(?<!initial )\bdamage (\d+d\d+(?:\+\d+)?)(?! (?:Str|Dex|Con|Int|Wis|Cha)\b)'
                       r'(?: (acid|cold|electricity|fire|sonic))?', first)
    save = _BREATH_SAVE.search(first)
    frequency = _BREATH_FREQUENCY.search(first)
    rider = _BREATH_RIDER.search(first)
    basis = re.search(r'The save DC is [^.]+\.', first)
    sentences = first[save.end():].strip() if save else ''
    rider_text = sentences[:basis.start() - save.end()].strip() if basis and save else sentences
    rider_text = rider_text.lstrip('. ').strip()
    if cloud is not None:
        # The dragon turtle's 'Cloud of superheated steam 20 feet high, 25
        # feet wide, and 50 feet long'.
        shape = dict(shape='cloud', sizeFt=int(cloud.group(4)), widthFt=int(cloud.group(3)),
                     heightFt=int(cloud.group(2)), substanceText=cloud.group(1))
    else:
        shape = dict(shape=head.group(2), sizeFt=int(head.group(1)), substanceText=head.group(3))
    return dict(**shape,
                damageText=damage.group(1) if damage else None,
                energyType=damage.group(2) if damage else None,
                saveType=save.group(1).lower() if save else None,
                dc=int(save.group(3)) if save else None,
                saveEffect=((save.group(2) or '').strip() or save.group(4)) if save else None,
                frequencyText=frequency.group(1) if frequency else None,
                failedSaveRider=dict(acPenalty=-int(rider.group(1)),
                                     attackPenalty=-int(rider.group(2)),
                                     durationRounds=int(rider.group(3)),
                                     text=rider_text) if rider else None,
                saveDcBasisText=basis.group(0) if basis else None)


_BREATH_CLOUD = re.compile(r'^Breath Weapon \(Su\): Cloud of ([^,]+?) (\d+) feet high, (\d+) feet wide, '
                           r'and (\d+) feet long, ')
_DRAGON_BREATH_ENERGY = {'acid': 'acid', 'lightning': 'electricity', 'corrosive (acid) gas': 'acid',
                         'fire': 'fire', 'cold': 'cold'}
_DRAGON_BREATH_KINDS = re.compile(r'(?:has|have) (?:one|two) types? of breath weapon, '
                                  r'an? (line|cone) of ([^,.]+?)(?: and an? (line|cone) of ([^,.]+?))?\.')


def _dragon_breath_sizes(family_combat_text):
    """The DRAGON, TRUE 'Dragon Breath Weapons' table: size -> (line, cone)
    lengths in feet. A line is 5 feet high and wide; a cone is as high and
    wide as it is long (the table's footnotes)."""
    return {size.lower(): (int(line), int(cone)) for size, line, cone in re.findall(
        r'^(Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal)\t(\d+) ft\.\t(\d+) ft\.$',
        family_combat_text, re.MULTILINE)}


def _dragon_breath_weapons(record, sizes, family_combat_text):
    """A true dragon age's breath weapons typed in full: each type the
    variety names ('a line of fire and a cone of sleep') with its shape and
    area from the size table, the age row's damage and DC, the save (Reflex
    half for damage; the variety's Will/Fortitude for a gas), the gas's
    effect with its age-scaled duration or Strength damage, and the shared
    'once every 1d4 rounds' standard-action cadence."""
    ability = next((entry for entry in record.get('specialAbilities') or ()
                    if entry['name'] == 'Breath Weapon'), None)
    kinds = _DRAGON_BREATH_KINDS.search(ability['text']) if ability else None
    if kinds is None or record['sizeId'] not in sizes:
        return None
    age = record['ageCategoryIndex']
    line_ft, cone_ft = sizes[record['sizeId']]
    basis = re.search(r'The save DC against a breath weapon is ([^.]+?)\.(?:\s|$)', family_combat_text)
    underwater = None
    for entry in record.get('specialAbilities') or ():
        found = re.search(r'\(the (line|cone) of (\w+) becomes an? (?:line|cone) of ([^)]+?) underwater\)',
                          entry['text'])
        if found:
            underwater = found.groups()
    weapons = []
    pairs = [(kinds.group(1), kinds.group(2))]
    if kinds.group(3):
        pairs.append((kinds.group(3), kinds.group(4)))
    for shape, substance in pairs:
        length = line_ft if shape == 'line' else cone_ft
        weapon = dict(shape=shape, sizeFt=length, widthFt=5 if shape == 'line' else length,
                      heightFt=5 if shape == 'line' else length, substanceText=substance,
                      energyType=_DRAGON_BREATH_ENERGY.get(substance), damageText=None,
                      saveType=None, dc=record['breathWeapon']['dc'], saveEffect=None,
                      effectText=None, durationText=None, abilityDamage=None,
                      descriptorText=None, underwaterSubstanceText=None,
                      frequencyText='once every 1d4 rounds', actionText='standard action',
                      saveDcBasisText=basis.group(1) if basis else None)
        if weapon['energyType'] is not None:
            weapon.update(damageText=record['breathWeapon']['damageText'], saveType='reflex',
                          saveEffect='half')
            if underwater and underwater[:2] == (shape, substance):
                weapon['underwaterSubstanceText'] = underwater[2]
        else:
            effect = re.search(r'Creatures within (?:the|a) (?:line|cone)(?: of [^,]+?)? must succeed on '
                               r'a (Will|Fortitude) save or ([^.]+?)\.(?: (This is [^.]+\.))?',
                               ability['text'])
            if effect:
                weapon.update(saveType=effect.group(1).lower(), saveEffect='negates',
                              effectText=effect.group(2), descriptorText=effect.group(3))
                duration = re.search(r'for (\d+d\d+) rounds plus 1 round per age category',
                                     effect.group(2))
                if duration:
                    weapon['durationText'] = f'{duration.group(1)}+{age} rounds'
                damage = re.search(r'take 1 point of (Strength|Dexterity|Constitution) damage per age '
                                   r'category', effect.group(2))
                if damage:
                    weapon['abilityDamage'] = dict(ability=damage.group(1)[:3].lower(), amount=age)
        weapons.append(weapon)
    if len(weapons) > 1:
        for weapon in weapons:
            weapon['sharesCooldown'] = True  # 'still can breathe only once every 1d4 rounds'
    return weapons


def _chimera_breath_options(combat_text):
    """The chimera's head-colour table ('1–2\tBlack\t40-foot line of acid'):
    each roll's head and breath weapon typed."""
    options = []
    for roll, head, length, shape, substance in re.findall(
            r'^(\d+\u2013\d+)\t(\w+)\t(\d+)-foot (line|cone) of (.+)$', combat_text, re.MULTILINE):
        energy = re.search(r'\b(acid|lightning|fire|cold)\b', substance).group(1)
        options.append(dict(rollText=roll, headColor=head, shape=shape, sizeFt=int(length),
                            substanceText=substance,
                            energyType=_DRAGON_BREATH_ENERGY.get(energy, energy)))
    return options


def _fast_healing(text, quality_names):
    """A 'Fast Healing (Ex)' paragraph typed: the amount from the Special
    Qualities entry ('fast healing 2') and the condition the creature's own
    prose sets ('heals only if in a wet or muddy environment')."""
    amount = next((int(found.group(1)) for name in quality_names
                   if (found := re.fullmatch(r'fast healing (\d+)', name.strip().lower()))),
                  None)
    # Only the one-sentence 'An X mephit heals only if ...' form types; a
    # longer paragraph (the hydra's, the vampire spawn's) keeps its text.
    condition = re.fullmatch(r'Fast Healing \(Ex\): An? [\w -]+? heals (?:\d+ points of damage each '
                             r'round )?only if (.+?)\.', text.strip(), re.DOTALL)
    return dict(amount=amount, conditionText=condition.group(1).strip() if condition else None)


def _family_shared_text(family):
    """A family's shared rules: its COMBAT prose, or (the demon, devil and
    guardinal intros) its description from the 'X Traits:' block on."""
    if family.get('combatText'):
        return family['combatText']
    description = family.get('descriptionText') or ''
    heading = _TRAITS_HEADING.search(description)
    return description[heading.start():] if heading else ''


def _split_traits(text):
    """Split an 'X Traits: ... possesses the following traits' block off the
    shared prose: its items (indented, or led by an em dash, one per line or
    paragraph) type as `{name, kind, text}` — `name`/`kind` only for a
    'Summon (Sp):'-style item. Returns (traits or None, the remaining prose)."""
    paragraphs = [part for part in text.split('\n\n') if part.strip()]
    traits, rest, index = None, [], 0
    while index < len(paragraphs):
        paragraph = paragraphs[index]
        if traits is None and _TRAITS_HEADING.match(paragraph):
            items, index = [], index + 1
            while index < len(paragraphs) and re.match(r'^(?:\s|\u2014)', paragraphs[index]):
                for line in paragraphs[index].split('\n'):
                    line = line.strip().lstrip('\u2014').strip()
                    if line:
                        header = re.match(r'^(.+?) \((Ex|Su|Sp)\): ', line)
                        items.append(dict(name=header.group(1) if header else None,
                                          kind=header.group(2) if header else None, text=line))
                index += 1
            traits = dict(headingText=paragraph.strip(), items=items)
            continue
        rest.append(paragraph)
        index += 1
    return traits, '\n\n'.join(rest)


def _special_abilities(combat_text, named=(), strict=True):
    """The combat prose's ability paragraphs typed out: 'Name (Ex): text' —
    a paragraph without the header folds into the previous ability (the
    couatl's Psionics list continues across paragraphs). Spell-like bodies
    and the spells-known block type into their structures; everything stays
    in `text` verbatim as well."""
    abilities, current = [], None
    for paragraph in [part for part in combat_text.split('\n\n') if part.strip()]:
        # The krenshar's 'Scare (Ex or Su)' keeps both markers as its kind.
        header = re.match(r'^(.+?) \(((?:Ex|Su|Sp)(?: or (?:Ex|Su|Sp))?)\): (.*)$', paragraph,
                          re.DOTALL)
        bare_header = re.match(r'^(Other Spell-Like Abilities|Spell-Like Abilities|Spells): (.*)$',
                               paragraph, re.DOTALL)
        named_header = re.match(r"^([A-Z][\w' -]+?): ", paragraph)
        if header is not None:
            current = dict(name=header.group(1).strip(), kind=header.group(2),
                           text=paragraph.strip())
            abilities.append(current)
            continue
        if (named_header is not None and bare_header is None
                and named_header.group(1).lower() in named):
            # An ability printed without its kind marker but named on the
            # stat block (the kuo-toa's 'Pincer Staff:', the lizardfolk's
            # 'Hold Breath:') opens its own ability instead of folding into
            # the previous one.
            current = dict(name=named_header.group(1), kind=None, text=paragraph.strip())
            abilities.append(current)
            continue
        if _SPELLS_KNOWN.match(paragraph) and (current is None or current['name'] != 'Spells'):
            # The jarl's 'Typical Blackguard Spells Prepared (3/1; ...):' list
            # prints with no 'Spells:' header of its own (elsewhere the list
            # folds into the open Spells ability).
            current = dict(name='Spells', kind=None, text=paragraph.strip())
            abilities.append(current)
            continue
        if paragraph.startswith('Possessions: '):
            current = None  # the gear line closes the ability run
            continue
        if bare_header is not None:
            # The SLA lists print without the (Sp) kind marker in the vol A
            # entries and the vol B barghests.
            current = dict(name=bare_header.group(1), kind=None,
                           text=paragraph.strip())
            abilities.append(current)
            continue
        if current is None:
            continue  # the section's lead prose — stays in combatText
        if paragraph.startswith('*') and current['name'] == 'Spells' \
                and not paragraph.startswith('*Domain spell'):
            # The sample lich's star marks its Spell Focus (evocation) DC,
            # not a domain spell; the note rides the list it qualifies.
            current['starNote'] = paragraph.strip()
            continue
        if re.match(r'^(Skills|Feats|Carrying Capacity): ', paragraph) \
                or paragraph.startswith('*') or '\t' in paragraph:
            # The trailing class-skill notes and footnote lines stay in
            # combatText — they are not part of the last ability.
            continue
        current['text'] = current['text'] + '\n\n' + paragraph.strip()
    for ability in abilities:
        if ability['name'] in ('Spell-Like Abilities', 'Other Spell-Like Abilities',
                               'Psionics'):
            if ability['text'].endswith('See the individual descriptions for details.'):
                continue  # a family's pointer (the mephits'): the varieties type their own
            try:
                ability['spellLikeAbilities'] = _sla_body(ability['text'])
            except ValueError:
                if strict:
                    raise
                # Family prose (strict=False) may describe its spell-like
                # abilities generally; the text stays, untyped.
        elif ability['name'] == 'Spells' and _SPELLS_KNOWN.search(ability['text']):
            # The vol A Spells sections are prose-only; the couatl's carries
            # the typical-spells-known list.
            ability['spellsKnown'] = _known_spells(ability['text'])
            star_note = ability.pop('starNote', None)
            if star_note is not None:
                ability['spellsKnown']['starNoteText'] = star_note
                for rows in ability['spellsKnown']['levels'].values():
                    for row in rows:
                        if row['domainSpell']:
                            row['domainSpell'] = None
                            row['starred'] = True
        ability.pop('starNote', None)
    return abilities


def _hit_dice_pools(text):
    """'14d8+84 plus 8d10+48 (231 hp)' — the racial and class dice pools of
    an advanced stat block (the frost giant jarl), summed for count and
    bonus; `sides` is None when the pools differ."""
    summed = _HD_SUMMED.match(text.strip())
    if summed:
        # One bonus for the whole stat block: the pools carry no share of it.
        dice, sign, amount, hit_points = summed.groups()
        pools = [dict(count=int(count), sides=int(sides), bonus=None)
                 for count, sides in re.findall(r'(\d+)d(\d+)', dice)]
        bonus = (-1 if sign in ('–', '-') else 1) * int(amount) if amount else 0
        sides = {pool['sides'] for pool in pools}
        return dict(count=sum(pool['count'] for pool in pools),
                    sides=sides.pop() if len(sides) == 1 else None,
                    bonus=f'{bonus:+d}' if bonus else '',
                    hitPoints=int(hit_points.replace(',', '')), fractional=None,
                    pools=pools)
    hp_match = re.search(r'\(([\d,]+) hp\)$', text.strip())
    if hp_match is None:
        raise ValueError(f'Unreadable Hit Dice: {text!r}')
    pools = []
    for part in text[:hp_match.start()].split(' plus '):
        match = _HD_POOL.fullmatch(part.strip().replace('–', '-'))
        if match is None:
            raise ValueError(f'Unreadable Hit Dice pool: {part!r} in {text!r}')
        pools.append(dict(count=int(match.group(1)), sides=int(match.group(2)),
                          bonus=int(match.group(3) or 0)))
    sides = {pool['sides'] for pool in pools}
    bonus = sum(pool['bonus'] for pool in pools)
    return dict(count=sum(pool['count'] for pool in pools),
                sides=sides.pop() if len(sides) == 1 else None,
                bonus=f'{bonus:+d}' if bonus else '',
                hitPoints=int(hp_match.group(1).replace(',', '')), fractional=None,
                pools=pools)


def _derived_armor_class(text):
    """An AC printed without its touch and flat-footed figures: both derived
    from the components, or None when the text is not that shape."""
    match = re.match(r'^([-–]?\d+) \(([^()]+)\)$', text.strip())
    if match is None:
        return None
    total = int(match.group(1).replace('–', '-'))
    components = []
    for part in match.group(2).split(', '):
        part_match = re.match(r'^([+-]\d+) (.+)$', part.strip().replace('–', '-'))
        if part_match is None:
            return None
        components.append((int(part_match.group(1)), part_match.group(2)))
    if total != 10 + sum(amount for amount, _ in components):
        return None
    not_touch = sum(amount for amount, kind in components
                    if kind in ('natural', 'armor', 'shield') or 'armor' in kind
                    or 'shield' in kind or kind in ('buckler',))
    not_flat = sum(amount for amount, kind in components if kind in ('Dex', 'dodge')
                   and amount > 0)
    return dict(total=total, components=_canon_minus(match.group(2).strip()),
                touchAc=total - not_touch, flatFootedAc=total - not_flat,
                touchFlatFootedDerived=True)


def _construction(text):
    """The golem's magic-item summary typed: caster level, the prerequisite
    list (feats, spells, and the caster-level floor verbatim), market price,
    and cost to create (gold plus XP). None when the text carries none."""
    match = _CONSTRUCTION.search(text or '')
    if match is None:
        return None
    level, requirements, price, cost_gp, cost_xp = match.groups()
    return dict(casterLevel=int(level) if level else None,
                requirements=[part.strip() for part in requirements.split(', ')],
                priceGp=int(price.replace(',', '')) if price else None,
                neverSold=price is None,
                costGp=int(cost_gp.replace(',', '')),
                costXp=int(cost_xp.replace(',', '')),
                text=match.group(0))


def _typed(record, values, anomalies, classification=None):
    """The typed fields over one entry's verbatim stat values."""
    if ' plus ' in values['Hit Dice'] or _HD_SUMMED.match(values['Hit Dice']):
        hit_dice = _hit_dice_pools(values['Hit Dice'])
        hit_points = hit_dice['hitPoints']
    else:
        count, sides, bonus, hit_points, fractional = statblock_fields.hit_dice(values['Hit Dice'])
        hit_dice = dict(count=count, sides=sides, bonus=bonus,
                        hitPoints=hit_points, fractional=fractional)
    record.update(hitDice=hit_dice,
                  hitPoints=hit_points,
                  initiative=_signed(values['Initiative']),
                  speeds=statblock_fields.speeds(values['Speed']),
                  saves=statblock_fields.saves(values['Saves']),
                  abilityScores=statblock_fields.abilities(values['Abilities']))
    armor_class_text = values['Armor Class'].replace('–', '-')
    ac_match = None
    alternate_match = None
    if ', or ' in armor_class_text:
        first, second = armor_class_text.split(', or ', 1)
        ac_match = _AC.match(first.strip())
        alternate_match = _AC.match(second.strip())
        if ac_match is None or alternate_match is None:
            ac_match, alternate_match = None, None
    shared = _AC_SHIELD_PAIR.match(armor_class_text)
    if ac_match is None and shared is not None:
        # The kuo-toa's and lizardfolk's shield pair shares one touch figure:
        # '16 (+6 natural) or 18 (+6 natural, +2 heavy wooden shield), touch
        # 10, flat-footed 16 or 18'. The unshielded form is the base AC.
        total, components, alt_total, alt_components, touch, flat, alt_flat = shared.groups()
        ac_match = _AC.match(f'{total} ({components}), touch {touch}, flat-footed {flat}')
        alternate_match = _AC.match(f'{alt_total} ({alt_components}), touch {touch}, '
                                    f'flat-footed {alt_flat}')
    if ac_match is None:
        ac_match = _AC.match(armor_class_text)
    derived_ac = None
    no_flat = _AC_NO_FLAT.match(armor_class_text) if ac_match is None else None
    if ac_match is None and alternate_match is None and no_flat is None:
        derived_ac = _derived_armor_class(armor_class_text)
    if no_flat is not None:
        # The minotaur is never caught flat-footed: 'flat-footed — (see
        # text)'. The figure types None with the printed cell kept.
        total, components, touch, flat_text = no_flat.groups()
        record['armorClass'] = dict(total=int(total), components=_canon_minus(components.strip()),
                                    touchAc=int(touch), flatFootedAc=None,
                                    flatFootedText=flat_text)
    elif derived_ac is not None:
        # The leonal prints 'Armor Class: 27 (+3 Dex, +14 natural)' with no
        # touch or flat-footed figures; both follow from the components
        # (touch drops armor, shield, and natural; flat-footed drops Dex and
        # dodge) and are flagged as derived.
        record['armorClass'] = derived_ac
    elif ac_match is not None and alternate_match is not None:
        total, components, touch, flat = ac_match.groups()
        record['armorClass'] = dict(total=int(total), components=_canon_minus(components.strip()),
                                    touchAc=int(touch), flatFootedAc=int(flat))
        total, components, touch, flat = alternate_match.groups()
        record['armorClassAlternate'] = dict(total=int(total),
                                            components=_canon_minus(components.strip()),
                                            touchAc=int(touch),
                                            flatFootedAc=int(flat))
    elif ac_match is not None:
        total, components, touch, flat = ac_match.groups()
        record['armorClass'] = dict(total=int(total), components=_canon_minus(components.strip()),
                                    touchAc=int(touch), flatFootedAc=int(flat))
    else:
        anomalies.append('armorClass')
    bab_match = _BAB.match(values['Base Attack/Grapple'])
    if bab_match:
        attack, grapple, grapple_note = bab_match.groups()
        record['baseAttackBonus'] = _signed(attack)
        record['grappleBonus'] = _signed(grapple) if grapple is not None else None
        if grapple_note is not None:
            record['grappleNote'] = grapple_note
    else:
        anomalies.append('baseAttackGrapple')
    try:
        space, reach, note = statblock_fields.space_reach(values['Space/Reach'])
        record['spaceReach'] = dict(spaceFt=space, reachFt=reach, note=note)
    except ValueError:
        anomalies.append('spaceReach')
    rating = re.sub(r' \(see text\)$', '', values['Challenge Rating'].strip())
    variants = re.fullmatch(r'(\d+) \(([^()]+)\)(?:;| or) (\d+) \(([^()]+)\)', rating)
    if variants is not None:
        # The hydras print a rating per kind: '4 (normal); 6 (pyro- or
        # cryo-)'; the satyr per gear: '2 (without pipes) or 4 (with pipes)'.
        # The first is the creature's own; the variant's rides on
        # challengeRatingNote and typed on challengeRatingVariants.
        base, base_kind, variant, variant_kind = variants.groups()
        record['challengeRatingNote'] = f'{variant} ({variant_kind})'
        record['challengeRatingVariants'] = [
            dict(variant=base_kind, challengeRating=int(base)),
            dict(variant=variant_kind, challengeRating=int(variant))]
        rating = base
    rating_note = _VARIANT_NOTE.match(rating)
    if rating_note is not None:
        # The variant CR ('5 (noble 8)', '8 (elder 9)') rides beside the
        # base figure.
        rating = rating_note.group(1)
        record['challengeRatingNote'] = rating_note.group(2)
    record['challengeRating'] = (_FRACTIONAL_CR[rating] if rating in _FRACTIONAL_CR
                                 else int(rating))
    adjustment = values['Level Adjustment'].strip()
    leading = re.match(r'^[+–-]?\d+', adjustment)
    if leading is not None:
        record['levelAdjustment'] = _signed(leading.group(0))
        adjustment_note = _VARIANT_NOTE.match(adjustment)
        if adjustment_note is not None and adjustment_note.group(2) != 'cohort':
            record['levelAdjustmentNote'] = adjustment_note.group(2)
    else:
        if adjustment not in _DASH_NONE:
            anomalies.append('levelAdjustment')
        record['levelAdjustment'] = None
    # Keep the compact single-weapon projection for existing consumers and
    # add lossless attack profiles for alternatives, routines, ranged attacks,
    # and touch attacks. The source strings remain authoritative.
    attack_text, full_attack_text = values['Attack'], values['Full Attack']
    special_attacks = statblock_fields.names_list(values['Special Attacks'])
    special_qualities = statblock_fields.names_list(values['Special Qualities'])
    defenses = statblock_fields.defenses(values['Special Qualities'])
    record.update(
        meleeAttack=statblock_fields.attacks(attack_text),
        fullAttack=statblock_fields.attacks(full_attack_text),
        attackAlternatives=' or ' in attack_text,
        fullAttackMultiweapon=(' and ' in full_attack_text
                               or re.search(r'; (?!or )', full_attack_text) is not None),
        specialAttackNames=special_attacks,
        specialQualityNames=special_qualities,
        specialAttackMechanics=statblock_fields.special_attack_mechanics(special_attacks),
        specialQualityCoverage=statblock_fields.special_quality_coverage(special_qualities, defenses),
        skills=_skills(values['Skills']), feats=_feats(values['Feats']), **defenses)
    if not re.fullmatch(r'[+\-–−]?\d+', attack_text.strip()):
        record['attackProfiles'] = dict(
            attack=statblock_fields.attack_profiles(attack_text),
            fullAttack=statblock_fields.attack_profiles(full_attack_text))
    if classification is not None:
        record['classification'] = classification
    if anomalies:
        record['anomalies'] = anomalies


def _prose_record(heading, entry_line, body, file_name):
    start, end, block = _prose_block(body)
    values, descriptor_end = _split_fields(block, heading)
    classification = block[:descriptor_end].strip()
    size, type_word, subtypes = statblock_fields.size_type(classification)
    record = dict(
        id=_slug(heading), name=_title_case(heading), kind='creature',
        sizeId=size, typeId=type_word, subtypes=subtypes,
        hitDiceText=values['Hit Dice'], initiativeText=values['Initiative'],
        speedText=values['Speed'], armorClassText=values['Armor Class'],
        baseAttackGrappleText=values['Base Attack/Grapple'],
        attackText=values['Attack'], fullAttackText=values['Full Attack'],
        spaceReachText=values['Space/Reach'],
        specialAttacksText=values['Special Attacks'],
        specialQualitiesText=values['Special Qualities'],
        savesText=values['Saves'], abilityScoresText=values['Abilities'],
        skillsText=values['Skills'], featsText=values['Feats'],
        environmentText=values['Environment'], organizationText=values['Organization'],
        challengeRatingText=values['Challenge Rating'], treasureText=values['Treasure'],
        alignmentText=values['Alignment'], advancementText=values['Advancement'],
        levelAdjustmentText=values['Level Adjustment'], statBlockText=block,
        source={'file': file_name, 'line': entry_line + start})
    title = body[start - 1] if start > 0 else ''
    if title.strip() and not title.startswith(' ') and (
            ',' in title or (start == 1 and not title.rstrip().endswith('.'))):
        title = title.strip()
        # A variant name row above the descriptor ('Goblin, 1st-Level
        # Warrior'; 'Ghost, Human 5th-Level Fighter'; the golden
        # protector's 'Celestial Half-Gold Dragon Lammasu' directly under
        # its heading).
        record['statBlockTitle'] = title
    _typed(record, values, [], classification)
    for key, text in _split_sections(body[end:]).items():
        record[key] = text
    return record


def _table_records(heading, entry_line, body, file_name):
    """The multi-column variant tables: one record per column.

    An entry holds one table per header — the Animated Object entry carries
    the six-size pair plus the single-column Colossal block, so a new
    tab-led header row starts a new table whose field rows follow it.
    """
    records = []
    current, pending_title = None, None

    def flush():
        nonlocal current
        if current is not None:
            if not current['rows']:
                raise ValueError(f'{heading}: a header without field rows')
            records.extend(_one_table(heading, entry_line + current['header_line'],
                                      current['pending_title'], current['header_rows'],
                                      current['rows'], file_name))
            current = None

    for offset, line in enumerate(body):
        if line.startswith('\t'):
            cells = [cell.strip() for cell in line.split('\t')[1:]]
            if not any(cells):
                continue  # a whitespace-only separator row
            if current is not None and current['rows']:
                flush()
            if current is None:
                current = dict(header_rows=[], pending_title=pending_title,
                               rows=[], header_line=offset)
                pending_title = None
            current['header_rows'].append(cells)
        elif '\t' in line and current is not None and not current['rows'] and all(
                _TYPE_ROW.match(cell) for cell in line.split('\t')):
            # A type row that lost its leading tab.
            current['header_rows'].append([cell.strip() for cell in line.split('\t')])
        elif _LABEL_LINE.match(line):
            if current is None:
                raise ValueError(f'{heading}: field row {line!r} without a header row')
            match = _LABEL_LINE.match(line)
            values = [value.strip() for value in line[match.end():].split('\t')]
            current['rows'].append((match.group(1), values))
        elif line.strip():
            next_content = next((candidate for candidate in body[offset + 1:]
                                 if candidate.strip()), '')
            if not next_content.startswith('\t') or _is_sentence(line):
                continue  # prose — the caller's shared tail
            if current is not None and current['rows']:
                flush()
            pending_title = line.strip()  # the single-column variant's title
    flush()
    return records


def _one_table(heading, source_line, pending_title, header_rows, rows, file_name):
    """One variant table: header → one record per column, typed."""
    names_row, types_row = None, None
    for cells in header_rows:
        if all(_TYPE_ROW.match(cell) for cell in cells):
            types_row = cells
        elif names_row is None:
            names_row = cells
    if names_row is None:
        if pending_title is None or types_row is None:
            raise ValueError(f'{heading}: a variant table without a names row')
        names_row = [pending_title]
    if types_row is not None and len(names_row) != len(types_row):
        raise ValueError(f'{heading}: unequal header rows {names_row} / {types_row}')
    column_count = len(names_row)
    records = []
    for column in range(column_count):
        name = names_row[column]
        title = None
        form = re.match(r'^(.+), ([\w ]+ Form)$', name)
        if form is not None and not _slug(name).startswith(_slug(heading)) \
                and re.search(r'\d+(?:st|nd|rd|th)-Level', form.group(1)):
            # The werewolf lord's columns print the classed sample's full
            # title ('Human Dire Werewolf, 10th-Level Fighter, Human Form');
            # the record takes the heading's name and keeps the title.
            title = name
            name = f'{_title_case(heading)}, {form.group(2)}'
        record = dict(id=_slug(name), name=name, kind='creature', statBlockText=None,
                      source={'file': file_name, 'line': source_line})
        if title is not None:
            record['statBlockTitle'] = title
        if types_row is not None:
            size, type_word, subtypes = statblock_fields.size_type(types_row[column])
            record.update(sizeId=size, typeId=type_word, subtypes=subtypes,
                          classification=types_row[column])
        records.append(record)
    values_by_column = {record['id']: {} for record in records}
    # Each column's own stat block: its header cells and its value on every
    # field row, as printed (before the '(same as ...)' substitution).
    own_lines = [[names_row[column]] + ([types_row[column]] if types_row is not None else [])
                 for column in range(column_count)]
    for label, values in rows:
        if len(values) == column_count:
            for column in range(column_count):
                own_lines[column].append(f'{label}:\t{values[column]}')
    for column, record in enumerate(records):
        record['statBlockText'] = '\n'.join(own_lines[column])
    for label, values in rows:
        if len(values) != column_count:
            raise ValueError(f'{heading}: {label!r} carries {len(values)} values for '
                             f'{column_count} columns')
        for column, record in enumerate(records):
            value = values[column]
            if column and re.fullmatch(r'\(same as [\w ]+ form\)', value):
                # The lycanthrope tables print '(same as human form)' for the
                # Feats and Organization of the animal and hybrid columns;
                # the record carries the first column's value, and the cross-
                # reference stays on sameAsFirstColumn.
                record.setdefault('sameAsFirstColumn', []).append(label)
                value = values[0]
            values_by_column[record['id']][label] = value
    for record in records:
        values = values_by_column[record['id']]
        record.update(
            hitDiceText=values['Hit Dice'], initiativeText=values['Initiative'],
            speedText=values['Speed'], armorClassText=values['Armor Class'],
            baseAttackGrappleText=values['Base Attack/Grapple'],
            attackText=values['Attack'], fullAttackText=values['Full Attack'],
            spaceReachText=values['Space/Reach'],
            specialAttacksText=values['Special Attacks'],
            specialQualitiesText=values['Special Qualities'],
            savesText=values['Saves'], abilityScoresText=values['Abilities'],
            skillsText=values['Skills'], featsText=values['Feats'],
            environmentText=values['Environment'],
            organizationText=values['Organization'],
            challengeRatingText=values['Challenge Rating'],
            treasureText=values['Treasure'], alignmentText=values['Alignment'],
            advancementText=values['Advancement'],
            levelAdjustmentText=values['Level Adjustment'])
        _typed(record, values, [])
    return records


def _table_prose(body):
    """The prose around the tables, blank lines preserved for paragraphs:
    skip tab-led rows, field rows, untabbed type rows, and the mixed-case
    table title directly above a header row."""
    prose = []
    for offset, line in enumerate(body):
        if line.startswith('\t') or _LABEL_LINE.match(line):
            continue
        if line.strip() and '\t' in line and all(_TYPE_ROW.match(cell) for cell in line.split('\t')):
            continue  # a type row that lost its leading tab
        if not line.strip():
            prose.append(line)
            continue
        next_content = next((candidate for candidate in body[offset + 1:]
                             if candidate.strip()), '')
        if next_content.startswith('\t') and not _is_sentence(line):
            continue  # the single-column variant's title line
        prose.append(line)
    return prose


def _is_sentence(line):
    """A prose sentence, not a variant title: the vampire's 'Vampires speak
    any languages they knew in life.' sits directly above its table's header
    row, where a single-column title ('Animated Object, Colossal') prints."""
    return bool(re.search(r'[.!?]$', line.strip()))


def _bullet_ability_adjustments(text):
    """The '+4 Strength, –2 Charisma' ability bullet."""
    adjustments = []
    for amount, ability in re.findall(
            r'([+–-]?\d+) (Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma)', text):
        adjustments.append(dict(type='abilityAdjustment', ability=ability,
                                abbr=_ABILITY_ABBRS[ability], amount=_signed(amount)))
    if not adjustments and re.match(
            r'^(Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) [+–-]\d+', text):
        # The gnoll prints the name-first form: 'Strength +4, Constitution +2, ...'.
        for ability, amount in re.findall(
                r'(Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) ([+–-]\d+)', text):
            adjustments.append(dict(type='abilityAdjustment', ability=ability,
                                    abbr=_ABILITY_ABBRS[ability], amount=_signed(amount)))
    return adjustments


def _bullet_size_penalties(text):
    """The Large-size bullet's AC, attack, and skill adjustments."""
    bonuses = []
    for pattern, kind, target in (
            (r'([+–-]?\d+) (?:penalty|bonus) to Armor Class', 'ac', 'Armor Class'),
            (r'([+–-]?\d+) (?:penalty|bonus) on attack rolls', 'attack', 'attack rolls')):
        match = re.search(pattern, text)
        if match:
            bonuses.append(dict(type='bonus', kind=kind, amount=_signed(match.group(1)),
                                bonusType='size', target=target, raw=match.group(0),
                                sizeModifier=True))
    for match in re.finditer(r'([+–-]?\d+) (penalty|bonus) on ([^,.]+?) checks', text):
        amount = _signed(match.group(1))  # the sign already encodes penalty vs bonus
        skill = {'Hide': 'Hide', 'grapple': 'grapple'}.get(match.group(3), match.group(3))
        bonuses.append(dict(type='bonus', kind='skill', amount=amount, bonusType='size',
                            target=f'{match.group(3)} checks', raw=match.group(0),
                            skills=[skill], qualifier=None, sizeModifier=True))
    return bonuses


class _RaceState:
    """Accumulates a race option's typed facts as the bullets parse."""

    def __init__(self):
        self.adjustments = []
        self.size_id = None
        self.land_speed = None
        self.darkvision_feet = None
        self.racial_hit_dice = None
        self.creature_type = None
        self.racial_skill_points = None
        self.class_skills = []
        self.racial_feats = None
        self.natural_armor = None
        self.reach = None
        self.immunities = []
        self.spell_resistance = None
        self.languages = {}
        self.favored_class = None
        self.level_adjustment = None
        self.skill_bonuses = []
        self.ac_bonuses = []
        self.attack_bonuses = []
        self.low_light_vision = False
        self.fly = None
        self.bonus_feats = []
        self.spell_like_abilities = []
        self.weapon_proficiency = []
        self.armor_proficiency = []
        self.energy_resistance = []
        self.carrying_capacity = None
        self.natural_weapons = []


# 'A troglodyte receives Multiattack as a bonus feat.'; the volume TUVWXYZ
# yuan-ti pureblood's 'Yuan-ti purebloods receive Alertness and Blind-Fight
# as bonus feats.' names two.
_RACE_BONUS_FEATS = r'receives? ([A-Z][A-Za-z -]+?) as (?:a )?bonus feats?'


def _class_level_spell_resistance(formula):
    """'class levels +5', 'class levels + 5' and '11 + class levels' → the
    trait mechanic {'formula': 'N + class levels', 'perClassLevel': 1,
    'bonus': N}; the formula is the canonical string the drow and azer
    sheets carry as own.spellResistance."""
    formula = formula.strip()
    match = (re.fullmatch(r'(?:its )?class levels \+ ?(\d+)', formula)
             or re.fullmatch(r'(\d+) \+ (?:its )?class levels', formula))
    if not match:
        raise ValueError(f'Unreadable racial spell resistance: {formula!r}')
    bonus = int(match.group(1))
    return dict(formula=f'{bonus} + class levels', perClassLevel=1, bonus=bonus)


def _parse_race_bullet(text, state):
    """One racial-trait bullet → its trait mechanics (the bugbear record's
    shapes); fail closed on a bullet nothing can type."""
    mechanics, label = [], None
    label_match = re.match(r'^([A-Z][A-Za-z/ ()]+?): ', text)
    if label_match:
        label = label_match.group(1).split(' (')[0]
    adjustments = _bullet_ability_adjustments(text)
    if adjustments and label is None:
        state.adjustments = adjustments
        mechanics = adjustments
    elif text.startswith('Medium size') or text.startswith('Size Medium'):
        state.size_id = 'medium'
        mechanics = [dict(type='size', size='Medium')]
    elif text.startswith('Large size') or text.startswith('Small size'):
        size = 'Large' if text.startswith('Large') else 'Small'
        state.size_id = size.lower()
        mechanics = [dict(type='size', size=size)]
        if size == 'Small' and '3/4' in text:
            # The corpus goblin's Small-size row carries the carrying multiplier.
            state.carrying_capacity = 0.75
            mechanics.append(dict(type='carryingCapacity', multiplier=0.75))
        bonuses = _bullet_size_penalties(text)
        for bonus in bonuses:
            if bonus['kind'] == 'ac':
                state.ac_bonuses.append(dict(against=None, amount=bonus['amount'],
                                             bonusType='size', target=bonus['target'],
                                             sizeModifier=True))
            elif bonus['kind'] == 'attack':
                state.attack_bonuses.append(dict(against=None, amount=bonus['amount'],
                                                 bonusType='size', target=bonus['target'],
                                                 sizeModifier=True))
            else:
                state.skill_bonuses.append(dict(skills=bonus['skills'], amount=bonus['amount'],
                                                bonusType='size', qualifier=None,
                                                sizeModifier=True, raw=bonus['raw']))
        mechanics = mechanics + bonuses
    elif label == 'Darkvision' or text.startswith('Darkvision'):
        feet = int(re.search(r'(\d+) feet', text).group(1))
        state.darkvision_feet = feet
        mechanics = [dict(type='darkvision', feet=feet)]
        if 'low-light vision' in text:
            # 'Darkvision out to 60 feet and low-light vision.' (stone giant)
            state.low_light_vision = True
            mechanics.append(dict(type='lowLightVision'))
    elif text.rstrip('.') == 'Low-light vision':
        state.low_light_vision = True
        mechanics = [dict(type='lowLightVision')]
    elif re.search(r'base land speed is (\d+) feet', text):
        state.land_speed = int(re.search(r'base land speed is (\d+) feet', text).group(1))
        mechanics = [dict(type='speed', landFeet=state.land_speed)]
        fly = re.search(r'fly speed of (\d+) feet \((\w+)\)', text)
        if fly:
            # The gargoyle's and janni's winged races add a fly speed.
            state.fly = dict(feet=int(fly.group(1)), maneuverability=fly.group(2))
            mechanics[0].update(flyFeet=state.fly['feet'],
                                flyManeuverability=state.fly['maneuverability'])
    elif label == 'Space/Reach':
        space, reach = (int(value) for value in
                        re.search(r'(\d+) feet/(\d+) feet', text).groups())
        state.reach = dict(space=space, reach=reach)
        mechanics = [dict(type='reach', space=space, reach=reach)]
    elif label == 'Racial Hit Dice':
        levels_word, creature_type, dice = re.search(
            r'begins with (\w+) levels of ([a-z ]+?), which provide (\d+d\d+) Hit Dice',
            text).groups()
        levels = _WORDS.get(levels_word)
        bab = _signed(re.search(r'base attack bonus of ([+–-]?\d+)', text).group(1))
        fort, ref, will = (_signed(value) for value in re.search(
            r'Fort ([+–-]?\d+), Ref ([+–-]?\d+), and Will ([+–-]?\d+)', text).groups())
        state.creature_type = creature_type.strip()
        state.racial_hit_dice = dict(levels=levels, creatureType=state.creature_type,
                                     hitDice=dice, babBonus=bab,
                                     saves=dict(fortitude=fort, reflex=ref, will=will))
        mechanics = [dict(type='racialHitDice', **state.racial_hit_dice)]
    elif label in ('Racial Skills', 'Skills'):
        # The pixie (no racial levels) labels its bonus-only bullet 'Skills'.
        points = re.search(
            r'skill points equal to (\d+) x \((\d+) \+ Int modifier(?:, minimum (\d+)| \[minimum (\d+)\])?\)',
            text)
        # The ogre mage's '8 x (2 + Int modifier [minimum 1])' brackets the
        # minimum the others set off with a comma.
        # 'has a +8 racial bonus on Hide checks in rocky terrain' keeps its
        # condition as the qualifier (the dwarf's RACES.txt shape); the
        # gargoyle's ', and an additional +8 bonus on Hide checks when ...'
        # is a second, conditional racial bonus.
        bonuses = re.findall(r'(?:(?:has|have) an?|and an additional) ([+–-]\d+) (?:racial )?bonus '
                             r'on ([^.]+?) checks(?: ((?:in|when|that|to|against|while) [^.,]+))?',
                             text)
        if points is None and not bonuses:
            raise ValueError(f'Unparseable racial-trait bullet: {text}')
        if points is not None:
            multiplier, int_score, minimum, bracketed = points.groups()
            minimum = minimum or bracketed
            multiplier, int_score = int(multiplier), int(int_score)
            skills = re.search(r'class skills are ([^.]+)\.', text).group(1)
            names = [name.strip() for name in re.sub(r',? and ', ', ', skills).split(', ')]
            state.racial_skill_points = dict(formula=f'{multiplier} x ({int_score} + Int modifier)',
                                             multiplier=multiplier, ability='Int',
                                             minimum=int(minimum) if minimum else None)
            state.class_skills = names
            mechanics = [dict(type='racialSkillPoints', **state.racial_skill_points),
                         dict(type='racialClassSkills', skills=names)]
        # The kobold's 'A kobold character has a +2 racial bonus on Craft
        # (trapmaking), Profession (miner), and Search checks.' and the
        # lizardfolk's trailing Balance/Jump/Swim sentence.
        for amount, target, qualifier in bonuses:
            amount = _signed(amount)
            skills = [name.strip() for name in re.split(r',? and |, ', target)]
            qualifier = qualifier or None
            raw = f'{amount:+d} racial bonus on {target} checks' + (f' {qualifier}' if qualifier else '')
            state.skill_bonuses.append(dict(skills=skills, amount=amount, bonusType='racial',
                                            qualifier=qualifier, sizeModifier=False, raw=raw))
            mechanics.append(dict(type='bonus', kind='skill', amount=amount, bonusType='racial',
                                  target=f'{target} checks', raw=raw, skills=skills,
                                  qualifier=qualifier, sizeModifier=False))
    elif label == 'Racial Feats':
        count_match = re.search(r'give it (\w+) feats?', text)
        if count_match is None:
            # 'A githyanki character gains feats according to its character
            # class.' — no racial levels, so no racial feats.
            # The pixie (its 1 HD traded for a class level) lists only its
            # bonus feat.
            if ('according to its character class' not in text
                    and not re.search(_RACE_BONUS_FEATS, text)):
                raise ValueError(f'Unparseable racial-trait bullet: {text}')
        else:
            count_word = count_match.group(1)
            count = int(count_word) if count_word.isdigit() else _WORDS[count_word]
            state.racial_feats = dict(count=count)
            mechanics = [dict(type='racialFeats', count=count)]
        for feats in re.findall(_RACE_BONUS_FEATS, text):
            for feat in re.split(r',? and |, ', feats):
                state.bonus_feats.append(dict(name=feat, condition=None))
                mechanics.append(dict(type='bonusFeat', name=feat))
    elif re.match(r'^[+–-]?\d+ natural armor bonus', text):
        state.natural_armor = dict(bonus=_signed(text.split(' ', 1)[0]))
        mechanics = [dict(type='naturalArmor', **state.natural_armor)]
    elif re.match(r'^[+–-]?\d+ racial bonus on', text):
        match = re.match(r'^([+–-]?\d+) racial bonus on ([^.]+?) checks', text)
        amount, target = _signed(match.group(1)), match.group(2)
        # '+4 racial bonus on Move Silently and Ride checks' names two skills.
        skills = [name.strip() for name in re.split(r',? and |, ', target)]
        state.skill_bonuses.append(dict(skills=skills, amount=amount, bonusType='racial',
                                        qualifier=None, sizeModifier=False, raw=text.rstrip('.')))
        mechanics = [dict(type='bonus', kind='skill', amount=amount, bonusType='racial',
                          target=f'{target} checks', raw=text.rstrip('.'), skills=skills,
                          qualifier=None, sizeModifier=False)]
    elif label == 'Psionics':
        # The gith psionics: the cadence list types like a spell-like body;
        # the level-gated additions stay in the trait text.
        body = _sla_body(text)
        caster = re.search(r"Effective caster level equals the \w+'s ([^.]+)\.", text)
        for row in body['atWill'] + body['perDay']:
            state.spell_like_abilities.append(dict(
                name=row['name'], frequency=f"{row['count']}/day" if 'count' in row else 'at will',
                requires=None, spellId=None, qualifier=None,
                casterLevel=caster.group(1) if caster else None, source='(Sp)',
                saveDC=row['dc']))
        mechanics = [dict(type='spellLikeAbility', **row) for row in
                     state.spell_like_abilities]
    elif text.startswith('Spell resistance equal to'):
        resistance = _class_level_spell_resistance(
            re.match(r'Spell resistance equal to ([^.]+)\.', text).group(1))
        state.spell_resistance = resistance['formula']
        mechanics = [dict(type='spellResistance', **resistance)]
    elif label == 'Inertial Armor':
        amount = int(re.search(r'\+(\d+) armor bonus to AC', text).group(1))
        state.ac_bonuses.append(dict(against=None, amount=amount, bonusType='armor',
                                     target='Armor Class', sizeModifier=False))
        mechanics = [dict(type='bonus', kind='ac', amount=amount, bonusType='armor',
                          target='Armor Class', raw=f'+{amount} armor bonus to AC',
                          sizeModifier=False)]
    elif label in ('Weapon Proficiency', 'Weapon and Armor Proficiency'):
        listed = re.search(r'proficient with (?:the )?([^.]+)\.', text).group(1)
        names = []
        for part in [part.strip() for part in re.split(r',\s*(?:and\s+)?', listed)]:
            # 'light and medium armor' names two armor categories.
            shared = re.fullmatch(r'(\w+) and (\w+) (armor|weapons)', part)
            names += ([f'{shared.group(1)} {shared.group(3)}', f'{shared.group(2)} {shared.group(3)}']
                      if shared else [part])
        for name in names:
            if 'armor' in name or name == 'shields':
                state.armor_proficiency.append(name)
            else:
                state.weapon_proficiency.append(name)
        mechanics = [dict(type='weaponProficiency', weapons=list(state.weapon_proficiency))]
        if state.armor_proficiency:
            mechanics.append(dict(type='armorProficiency', armor=list(state.armor_proficiency)))
    elif label == 'Special Qualities':
        for name in re.findall(r'Immunity to ([^,.]+?)(?:,|$)', text):
            state.immunities.append(name.strip())
            mechanics.append(dict(type='immunity', immunity=name.strip()))
        for energy, amount in re.findall(r'resistance to (\w+) (\d+)', text):
            state.energy_resistance.append(dict(damageType=energy, amount=int(amount)))
            mechanics.append(dict(type='energyResistance', damageType=energy,
                                  amount=int(amount)))
        # 'Spell resistance equal to 25 + class levels, telepathy 100 ft.'
        # (mind flayer) opens the list capitalized; the rakshasa's closes it
        # with the full stop.
        resistance = re.search(r'[Ss]pell resistance equal to ([^,.]+?)(?:[,.]|$)', text)
        if resistance:
            resistance = _class_level_spell_resistance(resistance.group(1))
            state.spell_resistance = resistance['formula']
            mechanics.append(dict(type='spellResistance', **resistance))
        flat = re.search(r'[Ss]pell resistance (\d+)(?:[,.]|$)', text)
        if flat:
            # The ogre mage's 'Regeneration 5, spell resistance 19.' prints a
            # flat value that does not climb with class levels. Regeneration
            # and damage reduction stay trait text (the gargoyle's damage
            # reduction never typed either).
            bonus = int(flat.group(1))
            state.spell_resistance = str(bonus)
            mechanics.append(dict(type='spellResistance', formula=str(bonus),
                                  perClassLevel=0, bonus=bonus))
    elif label == 'Automatic Languages':
        automatic, bonus = (part.strip() for part in
                            re.search(r'Automatic Languages: ([^.]+)\. Bonus Languages: ([^.]+)\.',
                                      text).groups())
        state.languages = dict(
            automatic=[name.strip() for name in automatic.split(', ')],
            bonus=[name.strip() for name in bonus.split(', ')])
        mechanics = [dict(type='languages', kind='automatic',
                          languages=state.languages['automatic'], any=False, exclusions=[]),
                     dict(type='languages', kind='bonus',
                          languages=state.languages['bonus'], any=False, exclusions=[])]
    elif label == 'Favored Class':
        name = re.search(r'Favored Class: ([^.]+)\.', text).group(1).strip()
        state.favored_class = dict(any=False,
                                   classes=[dict(classId=_slug(name), condition=None)])
        mechanics = [dict(type='favoredClass', entries=state.favored_class['classes'],
                          raw=name)]
    elif text.startswith('Level adjustment'):
        state.level_adjustment = _signed(re.match(r'Level adjustment ([+–-]?\d+)', text).group(1))
        mechanics = [dict(type='levelAdjustment', amount=state.level_adjustment)]
    elif label == 'Natural Weapons':
        # The lizardfolk's 'Natural Weapons: 2 claws (1d4) and bite (1d4).'
        listed = re.match(r'Natural Weapons: (.+?)\.?$', text).group(1)
        for part in re.split(r',\s*(?:and\s+)?|\s+and\s+', listed):
            # The minotaur's 'Gore (1d8)' opens the list capitalized; the
            # satyr's 'Head butt (1d6)' is two words.
            match = re.fullmatch(r'(?:(\d+) )?([A-Za-z]+(?: [a-z]+)?) \((\d+d\d+)\)', part.strip())
            if match is None:
                raise ValueError(f'Unparseable natural weapon: {part!r} in {text}')
            count, name, damage = match.groups()
            name = name.lower()
            name = natural_weapons.ALIASES.get(name, name)
            state.natural_weapons.append(natural_weapons.weapon(name, damage,
                                                                count=int(count or 1)))
            mechanics.append(dict(type='naturalWeapon', name=name, damage=damage,
                                  count=int(count or 1)))
    elif label in ('Special Attacks', 'Detect Thoughts', 'Spells', 'Light Sensitivity'):
        # The text-only special-attack traits carry no further mechanics; the
        # rakshasa's 'Detect Thoughts (Su)' DC line and its 'Spells' bullet
        # (casts as a 7th-level sorcerer, stacking with sorcerer levels) are
        # rules text the race record has no typed field for. The orc's
        # 'Light Sensitivity' bullet likewise (its option, like the
        # bugbear's, gives way at bake to the RACES.txt orc).
        pass
    else:
        raise ValueError(f'Unparseable racial-trait bullet: {text}')
    return dict(label=label, mechanics=mechanics)


def _race_option(race_id, body, creature, file_name, entry_tail):
    """The '[monster]S AS CHARACTERS' section → a progression.races record in
    the corpus's race-record shape (the RACES.txt bugbear record's contract)."""
    state = _RaceState()
    traits = []
    description = _entry_description_paragraphs(entry_tail)
    # The section's own prose (the class advice, the 'possess the following
    # racial traits' lead-in, the sample's pre-adjustment ability scores).
    character_text = '\n\n'.join(raw.strip() for raw in body
                                   if raw.strip() and not raw.startswith('    '))
    for raw in body:
        if not raw.strip():
            continue
        text = raw.strip()
        if raw.startswith('    '):
            parsed = _parse_race_bullet(text, state)
            traits.append(dict(id=f'{race_id}-trait-{len(traits) + 1:02d}',
                               index=len(traits) + 1, label=parsed['label'], text=text,
                               mechanics=parsed['mechanics'], conditions=[]))
    review_flags = []
    if not traits:
        # A characters section the transcription carries as class advice only
        # (KUO-TOA, LOCATHAH, SAHUAGIN, XILL, and the cloud/fire/frost/storm
        # giant sections): the MM's racial-trait bullets are absent from the
        # file. The available facts type; the missing list stays flagged.
        review_flags.append('racialTraitsAbsentFromTranscription')
        favored = re.search(r'[Ff]avored class is ([A-Za-z]+)', '\n'.join(body))
        if favored:
            name = favored.group(1)
            state.favored_class = dict(any=False,
                                       classes=[dict(classId=_slug(name), condition=None)])
        # Baseline for the canon gap: no stats exist anywhere in canon for
        # these races, so the stat block plus the transcribed Savage Species
        # framework (MONSTER CHARACTERS.txt) derive one. Flagged as derived;
        # an explicit printed example would win over it (adjudication pending).
        try:
            from tools.ss_character_rules import (derive_character_block,
                                                  race_facts_from_block)
        except ImportError:
            from ss_character_rules import derive_character_block, race_facts_from_block
        facts = race_facts_from_block(derive_character_block(creature))
        state.adjustments = facts['abilityAdjustments']
        state.creature_type = facts['creatureType']
        state.racial_hit_dice = facts['racialHitDice']
        state.racial_skill_points = facts['racialSkillPoints']
        state.racial_feats = facts['racialFeats']
        state.natural_armor = facts['naturalArmor']
        review_flags.append('racialTraitsDerivedFromSavageSpecies')
    if state.level_adjustment is None:
        # The githyanki and goblin sections print no level-adjustment bullet;
        # the stat block's Level Adjustment line stands in, flagged. A dash in
        # the stat block (cloud giant, storm giant, xill) types as +0 with its
        # own flag - the value as printed, pending the section's missing
        # trait bullets.
        if creature.get('levelAdjustment') is None:
            if (creature.get('levelAdjustmentText') or '') not in _DASH_NONE:
                raise ValueError(f'{race_id}: race option missing a level adjustment')
            state.level_adjustment = 0
            review_flags.append('levelAdjustmentFromStatBlock')
            review_flags.append('statBlockLevelAdjustmentIsDash')
        else:
            state.level_adjustment = creature['levelAdjustment']
            review_flags.append('levelAdjustmentFromStatBlock')
    if state.racial_hit_dice is None and state.creature_type is None:
        # A race with no racial Hit Dice (the 1st-level-warrior humanoids)
        # takes its creature type from the stat block.
        state.creature_type = creature['typeId']
    if state.size_id is None:
        # The mind flayer's bullets print no size line; the stat block's
        # size stands in, flagged (the level-adjustment fallback's shape).
        state.size_id = creature['sizeId']
        review_flags.append('sizeFromStatBlock')
    if creature['sizeId'] != state.size_id:
        raise ValueError(f'{race_id}: race-option size {state.size_id} disagrees with the '
                         f'stat block size {creature["sizeId"]}')
    darkvision_trait = next((trait for trait in traits
                             if any(m['type'] == 'darkvision' for m in trait['mechanics'])), None)
    if darkvision_trait is not None:
        darkvision_trait['specialAbilityRefs'] = [dict(specialAbilityId='darkvision',
                                                       relation='mentions', source='text')]
    levels = state.racial_hit_dice['levels'] if state.racial_hit_dice else 0
    if state.land_speed is None:
        speed_match = re.search(r'(\d+) ft\.', creature.get('speedText') or '')
        if speed_match:
            state.land_speed = int(speed_match.group(1))
            review_flags.append('speedFromStatBlock')
    speed = dict(landFeet=state.land_speed, exceptions=[])
    if state.fly is not None:
        speed.update(flyFeet=state.fly['feet'], flyManeuverability=state.fly['maneuverability'])
    own = dict(
        creatureType=dict(type=state.creature_type, subtype=None, derived=False),
        abilityAdjustments=state.adjustments, abilityFloors=[],
        speed=speed,
        reach=state.reach,
        darkvisionFeet=state.darkvision_feet, lowLightVision=state.low_light_vision,
        carryingCapacity=state.carrying_capacity, racialHitDice=state.racial_hit_dice,
        effectiveCharacterLevel=levels + state.level_adjustment,
        levelAdjustment=state.level_adjustment,
        racialSkillPoints=state.racial_skill_points, classSkills=state.class_skills,
        racialFeats=state.racial_feats, bonusFeats=state.bonus_feats, bonusSkillPoints=[],
        naturalArmor=state.natural_armor, naturalWeapons=state.natural_weapons,
        skillBonuses=state.skill_bonuses, saveBonuses=[],
        attackBonuses=state.attack_bonuses, acBonuses=state.ac_bonuses,
        abilityCheckBonuses=[], dcBonuses=[], immunities=state.immunities,
        energyResistance=state.energy_resistance, spellResistance=state.spell_resistance,
        spellLikeAbilities=state.spell_like_abilities,
        weaponProficiency=state.weapon_proficiency, weaponFamiliarity=[],
        favoredClass=state.favored_class, multiclassXpExemption=[],
        languages=dict(automatic=state.languages.get('automatic', []),
                       bonus=state.languages.get('bonus', []), anyBonus=False,
                       exclusions=[]), dodgeBonusLoss=False)
    if state.armor_proficiency:
        own['armorProficiency'] = state.armor_proficiency
    return dict(id=race_id, name=creature['name'], source=file_name,
                description=description, characterText=character_text,
                levelAdjustment=state.level_adjustment, inherits=None,
                traits=traits, own=own, effective=dict(own), reviewFlags=review_flags,
                sizeId=state.size_id)


def _joined_section(body):
    """A section body as one text: blank lines at either end dropped,
    runs of blank lines collapsed to one paragraph break."""
    text = '\n'.join(line.rstrip() for line in body).strip('\n')
    return re.sub(r'\n{3,}', '\n\n', text)


def _percentile_table(body):
    """A family section's d% table ('d%\tItem' header, '01–02\tBerries or
    fruit' rows) typed into roll ranges; None when the section has none.
    The ranges must tile 1–100 without gaps."""
    header = next((offset for offset, line in enumerate(body)
                   if re.match(r'^d%\t', line)), None)
    if header is None:
        return None
    rows = []
    for line in body[header + 1:]:
        match = re.match(r'^(\d+)(?:[–-](\d+))?\t(.+)$', line)
        if match is None:
            break
        low = int(match.group(1))
        high = int(match.group(2)) if match.group(2) else low
        rows.append(dict(low=low, high=high, result=match.group(3).strip()))
    expected = 1
    for row in rows:
        if row['low'] != expected or row['high'] < row['low']:
            raise ValueError(f'd% table gap at {row}')
        expected = row['high'] + 1
    if expected != 101:
        raise ValueError(f'd% table ends at {expected - 1}, not 100')
    return dict(column=body[header].split('\t', 1)[1].strip(), rows=rows)


def catalog(lines, file_name):
    """Parse one bestiary volume into (families, creatures, race_options)."""
    text = [line.rstrip(' \r\n') for line in lines(file_name)]
    creatures, families, race_options = {}, {}, []
    prose_tails = {}
    # The races RACES.txt already defines (hobgoblin, goblin): their bare
    # 'X CHARACTERS' sections stay prose, never a second race option.
    core_races = {_slug(line) for line in lines('RACES.txt')
                  if line.strip() and line.strip().isupper()}
    entries = list(_entries(text))
    # Stems whose race section carries the racial-trait bullets; a prose-only
    # sibling (GNOLL CHARACTERS beside GNOLLS AS CHARACTERS) never overrides
    # them, and prose-only sections never override each other.
    bulleted_stems = set()
    for heading, _, body in entries:
        match = _RACE_SECTION.match(heading) or _BARE_RACE_SECTION.match(heading)
        if match and any('possess the following racial traits' in line for line in body):
            stem = match.group(1)
            bulleted_stems.add(_slug(stem))
            if stem.endswith('S'):
                bulleted_stems.add(_slug(stem[:-1]))
    for heading, entry_line, body in entries:
        race_match = _RACE_SECTION.match(heading)
        bare_match = _BARE_RACE_SECTION.match(heading)
        has_bullets = any('possess the following racial traits' in line for line in body)
        if (race_match is None and bare_match is not None
                and _slug(bare_match.group(1)) in creatures
                and _slug(bare_match.group(1)) not in core_races
                and (has_bullets
                     or _slug(bare_match.group(1)) not in bulleted_stems)):
            race_match = bare_match
        if race_match:
            stem = race_match.group(1)
            stems = [_slug(stem)] + ([_slug(stem[:-1])] if stem.endswith('S') else [])
        if race_match and not any(candidate in creatures for candidate in stems) \
                and any(candidate in families for candidate in stems):
            # LYCANTHROPES AS CHARACTERS: a template's character section has
            # no creature record to type against; it stays a prose family
            # beside the template's own (LYCANTHROPE).
            race_match = None
        if race_match:
            # 'GNOLLS AS CHARACTERS' names the plural; 'GITHYANKI AS
            # CHARACTERS' and 'JANNI AS CHARACTERS' the invariant form.
            candidates = [_slug(race_match.group(1))]
            if race_match.group(1).endswith('S'):
                candidates.insert(0, _slug(race_match.group(1)[:-1]))
            race_id = next((candidate for candidate in candidates
                            if candidate in creatures), None)
            if race_id is None:
                raise ValueError(f'{heading}: race option without a creature entry')
            race_options.append(_race_option(race_id, body, creatures[race_id], file_name,
                                             prose_tails.get(race_id, [])))
            # The section rides its creature verbatim too: a race RACES.txt
            # already defines (goblin, orc, bugbear, minotaur) is not merged
            # from here, and its section would otherwise be lost.
            creatures[race_id]['characterSectionText'] = _joined_section(body)
        elif _dragon_header_offset(body) is not None:
            for record in _dragon_records(heading, entry_line, body, file_name):
                if record['id'] in creatures:
                    raise ValueError(f'Duplicate bestiary record: {record["id"]}')
                creatures[record['id']] = record
        elif _field_rows(body):
            template_id = None
            if heading.startswith('CREATING A '):
                # The volume S skeleton prints its sample tables straight
                # under CREATING A SKELETON (the earlier volumes give them a
                # SAMPLE heading): the rules ahead of the first table are the
                # template's family, and the samples link to it.
                first = next(offset for offset, line in enumerate(body)
                             if line.startswith('\t') or _LABEL_LINE.match(line))
                template = _split_sections(body[:first])
                template_id = _slug(heading)
                families[template_id] = dict(
                    id=template_id, name=_title_case(heading), kind='family',
                    descriptionText=template.get('descriptionText', ''),
                    combatText=template.get('combatText', ''),
                    source={'file': file_name, 'line': entry_line})
                body = body[first:]
            records = _table_records(heading, entry_line, body, file_name)
            sections = _split_sections(_table_prose(body))
            for record in records:
                if record['id'] in creatures:
                    raise ValueError(f'Duplicate bestiary record: {record["id"]}')
                record.update(sections)
                if template_id is not None:
                    record['templateFamilyId'] = template_id
                creatures[record['id']] = record
        elif _prose_block(body) is not None:
            record = _prose_record(heading, entry_line, body, file_name)
            if record['id'] in creatures:
                raise ValueError(f'Duplicate bestiary record: {record["id"]}')
            creatures[record['id']] = record
            prose_tails[record['id']] = body[_prose_block(body)[1]:]
        else:
            sections = _split_sections(body)
            family = dict(id=_slug(heading), name=_title_case(heading), kind='family',
                          descriptionText=sections.get('descriptionText', ''),
                          combatText=sections.get('combatText', ''),
                          source={'file': file_name, 'line': entry_line})
            for key in ('featuresText', 'traitsText'):
                if key in sections:
                    family[key] = sections[key]
            table = _percentile_table(body)
            if table is not None:
                family['percentileTable'] = table
            families[family['id']] = family
    # A prose section whose slug matches a creature record (the greater
    # barghest, the abyssal greater basilisk, the beholder's shared entry)
    # attaches to that creature — its combat prose rides the creature record,
    # not a side entry.
    attached_sections = set()
    for family_id in [family_id for family_id in families if family_id in creatures]:
        family = families.pop(family_id)
        for key in ('descriptionText', 'combatText', 'featuresText', 'traitsText'):
            if key in family:
                creatures[family_id]['section' + key[0].upper() + key[1:]] = family[key]
        if not family.get('combatText'):
            attached_sections.add(family_id)
    # A section headed by a variant's short name attaches to the one variant
    # whose full column name extends it ('FROST GIANT JARL' → 'Frost Giant
    # Jarl, 8th-Level Blackguard'). Its ability paragraphs print without a
    # Combat header, so they type out of the section's description.
    described_sections = set(attached_sections)
    for family_id in list(families):
        # The nightmare table's 'Nightmare, Cauchemar' column takes the
        # CAUCHEMAR section the same way, by the name after its comma.
        # The ogre table's 'Ogre, 4th-Level Barbarian' column takes the OGRE
        # BARBARIAN section: base name and class, the level dropped.
        # The volume TUVWXYZ vampire table's 'Vampire, Human 5th-Level
        # Fighter' column takes the SAMPLE VAMPIRE section after it, by the
        # name ahead of its comma.
        family_name = families[family_id]['name'].casefold()
        sample_name = family_name[len('sample '):] if family_name.startswith('sample ') else None
        extended = [creature_id for creature_id in creatures
                    if (creature_id.startswith(family_id + '-')
                        or (sample_name is not None and creatures[creature_id]['name']
                            .casefold().startswith(sample_name + ', '))
                        or creatures[creature_id]['name'].casefold().endswith(', ' + family_name)
                        or re.sub(r'^(.+?), \d+(?:st|nd|rd|th)-level (.+)$', r'\1 \2',
                                  creatures[creature_id]['name'].casefold()) == family_name)
                    and creatures[creature_id]['source']['file'] == file_name]
        if len(extended) != 1 or not families[family_id]['descriptionText']:
            continue
        family = families.pop(family_id)
        record = creatures[extended[0]]
        for key in ('descriptionText', 'combatText', 'featuresText', 'traitsText'):
            if family.get(key):
                record['section' + key[0].upper() + key[1:]] = family[key]
        record['sectionHeading'] = family['name']
        if not family.get('combatText'):
            described_sections.add(extended[0])
    # A template's example may precede the template entry in its volume (the
    # ghost, lich, half-creature and vampire examples). Keep the explicit
    # source relationship even when the samples were parsed earlier.
    for family_id, sample_ids in _TEMPLATE_SAMPLES.items():
        family = families.get(family_id)
        if family is None or family['source']['file'] != file_name:
            continue
        missing = [sample_id for sample_id in sample_ids if sample_id not in creatures]
        if missing:
            raise ValueError(f'{family_id} samples not in {file_name}: {missing}')
        for sample_id in sample_ids:
            existing = creatures[sample_id].get('templateFamilyId')
            if existing not in (None, family_id):
                raise ValueError(f'{sample_id} links to conflicting templates: {existing}, {family_id}')
            creatures[sample_id]['templateFamilyId'] = family_id
            creatures[sample_id]['templateFamilyReferenceOnly'] = True
    # The DWARF and ELF tables' COMBAT header (the racial traits) prints
    # after their SOCIETY section and lands on it; the table's columns that
    # print no combat prose of their own share it, the family kept.
    for family_id, family in families.items():
        if not family_id.endswith('-society') or not family.get('combatText'):
            continue
        same_file = [record for record in creatures.values()
                     if record['source']['file'] == family['source']['file']
                     and record['source']['line'] < family['source']['line']]
        if not same_file:
            continue
        table_line = max(record['source']['line'] for record in same_file)
        for record in same_file:
            if record['source']['line'] == table_line and not record.get('combatText') \
                    and not record.get('sectionCombatText'):
                record['sectionHeading'] = family['name']
                record['sectionCombatText'] = family['combatText']
    # A family's shared rules ride each of its named varieties (the family
    # kept): `familyId`, `familyCombatText`, the typed `familyTraits` block and
    # `familySpecialAbilities`.
    for family_id, members in _FAMILY_MEMBERS.items():
        family = families.get(family_id)
        if family is None or family['source']['file'] != file_name:
            continue
        shared = _family_shared_text(family)
        if isinstance(members, str):
            member_ids = [key for key, record in creatures.items()
                          if members in (record.get('subtypes') or ())]
        else:
            missing = [key for key in members if key not in creatures]
            if missing:
                raise ValueError(f'{family_id} family members not in {file_name}: {missing}')
            member_ids = list(members)
        for key in member_ids:
            creatures[key].update(familyId=family_id, familyHeading=family['name'],
                                  familyCombatText=shared)
    # The true dragons' breath-weapon areas come from their family's table.
    dragon_text = (families.get('dragon-true') or {}).get('combatText') or ''
    dragon_sizes = _dragon_breath_sizes(dragon_text)
    # The combat prose's ability paragraphs type out on every record.
    for record_id, record in creatures.items():
        named = {name.lower() for name in [*(record.get('specialAttackNames') or ()),
                                           *(record.get('specialQualityNames') or ())]}
        if record.get('combatText'):
            record['specialAbilities'] = _special_abilities(record['combatText'], named)
        if record.get('sectionCombatText'):
            record['sectionSpecialAbilities'] = _special_abilities(record['sectionCombatText'],
                                                                   named)
        elif record_id in described_sections:
            record['sectionSpecialAbilities'] = _special_abilities(
                record['sectionDescriptionText'])
        if record.get('familyCombatText'):
            traits, rest = _split_traits(record['familyCombatText'])
            if traits is not None:
                record['familyTraits'] = traits
            record['familySpecialAbilities'] = _special_abilities(rest, named, strict=False)
        # Breath weapons and fast healing type out of their paragraphs; a
        # variety's breath weapon that prints no cadence takes its section's
        # or family's (the mephits' 'once every 1d4 rounds'), flagged.
        qualities = record.get('specialQualityNames') or ()
        for key in ('specialAbilities', 'sectionSpecialAbilities', 'familySpecialAbilities'):
            for ability in record.get(key) or ():
                if ability['name'] == 'Breath Weapon' and _breath_weapon(ability['text']):
                    ability['breathWeapon'] = _breath_weapon(ability['text'])
                elif ability['name'] == 'Fast Healing':
                    ability['fastHealing'] = _fast_healing(ability['text'], qualities)
        section_breath = next((ability for key in ('sectionSpecialAbilities',
                                                   'familySpecialAbilities')
                               for ability in record.get(key) or ()
                               if ability['name'] == 'Breath Weapon'), None)
        if section_breath is not None:
            cadence = _BREATH_FREQUENCY.search(section_breath['text'])
            for ability in record.get('specialAbilities') or ():
                typed = ability.get('breathWeapon')
                if typed and typed['frequencyText'] is None and cadence:
                    typed['frequencyText'] = cadence.group(1)
                    typed['frequencyFromSection'] = True
            section_breath.pop('breathWeapon', None)  # the section's names no figures
        if record.get('ageCategoryIndex') and record.get('breathWeapon') and dragon_sizes:
            weapons = _dragon_breath_weapons(record, dragon_sizes, dragon_text)
            if weapons:
                record['breathWeapons'] = weapons
                record['breathWeapon'] = next(weapon for weapon in weapons
                                              if weapon['damageText'] is not None)
        for ability in record.get('specialAbilities') or ():
            options = _chimera_breath_options(record.get('combatText') or '') \
                if ability['name'] == 'Breath Weapon' and 'breathWeapon' not in ability else None
            if options:
                # 'Regardless of its type, a chimera's breath weapon is usable
                # once every 1d4 rounds, deals 3d8 points of damage, and allows
                # a DC 17 Reflex save for half damage.'
                damage = re.search(r'deals (\d+d\d+) points of damage', ability['text'])
                save = re.search(r'allows a DC (\d+) (Reflex|Fortitude|Will) save for half damage',
                                 ability['text'])
                frequency = _BREATH_FREQUENCY.search(ability['text'])
                basis = re.search(r'The save DC is [^.]+\.', ability['text'])
                ability['breathWeapon'] = dict(
                    shape=None, sizeFt=None, substanceText=None,
                    damageText=damage.group(1) if damage else None, energyType=None,
                    saveType=save.group(2).lower() if save else None,
                    dc=int(save.group(1)) if save else None, saveEffect='half' if save else None,
                    frequencyText=frequency.group(1) if frequency else None,
                    failedSaveRider=None, saveDcBasisText=basis.group(0) if basis else None,
                    options=options)
        for scope_key in ('specialAbilities', 'sectionSpecialAbilities', 'familySpecialAbilities'):
            for ability in record.get(scope_key) or ():
                typed_fields = [field for field in ('spellLikeAbilities', 'spellsKnown',
                                                      'breathWeapon', 'fastHealing')
                                if field in ability]
                ability['mechanicsCoverage'] = dict(
                    status='typed-with-source-prose' if typed_fields else 'source-prose-only',
                    typedFields=typed_fields,
                    sourceTextField='text',
                    completeMechanicsClaim=False)
        ability_rows = [ability for key in ('specialAbilities', 'sectionSpecialAbilities',
                                              'familySpecialAbilities')
                        for ability in record.get(key) or ()]

        def ability_key(name):
            return re.sub(r'[^a-z0-9]', '', name.lower())

        typed_by_name = {ability_key(ability['name']): ability['mechanicsCoverage']['typedFields']
                         for ability in ability_rows}
        by_attack_name = {entry['sourceName']: entry
                          for entry in record.get('specialAttackMechanics') or ()}
        record['specialAttackCoverage'] = []
        for source_name in record.get('specialAttackNames') or ():
            typed_fields = []
            typed = by_attack_name.get(source_name)
            if typed:
                typed_fields = [field for field in typed
                                if field not in ('sourceName', 'name', 'mechanicsKind')]
            else:
                typed_fields = typed_by_name.get(ability_key(source_name), [])
            record['specialAttackCoverage'].append(dict(
                sourceName=source_name,
                status='typed-with-source-prose' if typed_fields else 'source-prose-only',
                typedFields=typed_fields,
                completeMechanicsClaim=False))
        for coverage in record.get('specialQualityCoverage') or ():
            key = ability_key(coverage['sourceName'])
            related = [fields for name, fields in typed_by_name.items()
                       if name and (name == key or key.startswith(name))]
            for fields in related:
                for field in fields:
                    if field not in coverage['typedFields']:
                        coverage['typedFields'].append(field)
            if coverage['typedFields']:
                coverage['status'] = 'typed-with-source-prose'
            coverage['completeMechanicsClaim'] = False
        # The jarl's line sits in its section's description; the harpy
        # archer's after its section's Combat header, and the half-X samples'
        # at the foot of their own combat prose.
        possessions = None
        for key in ('sectionDescriptionText', 'sectionCombatText', 'combatText'):
            possessions = possessions or re.search(
                r'^Possessions: (.+?)\.(?: \(|$)', record.get(key) or '', re.MULTILINE)
        if possessions:
            record['possessions'] = _split_top_level(possessions.group(1))
        # A table variant's own section summary (the greater stone golem's)
        # outranks the Construction prose the table's columns share.
        construction = _construction(record.get('sectionDescriptionText')) \
            or _construction(record.get('constructionText'))
        if construction is not None:
            record['construction'] = construction
    _apply_dragon_size_table(text, creatures)
    return families, creatures, race_options


def monster_record(core, monster_id):
    """One bestiary record, validated and copied."""
    catalogues = core['companions']['monstersById']
    record = catalogues.get(monster_id)
    if record is None:
        raise ValueError(f'Unknown monster: {monster_id}')
    if record['kind'] == 'creature' and record.get('challengeRating') is None:
        raise ValueError(f'{monster_id}: a monster record without a Challenge Rating')
    return dict(record)


def monster_records(core):
    """Every bestiary record, in name order (the dragon age rows group under
    their variety name)."""
    catalogues = core['companions']['monstersById']
    return [dict(catalogues[monster_id])
            for monster_id in sorted(catalogues, key=lambda key: catalogues[key]['name'])]


def monster_sheet(core, monster_id):
    """The monster as a miniature character sheet: the record's typed figures
    composed the way a creature sheet reads — ability mods beside the scores,
    the attack rows with the or/multi-weapon flags that explain a missing
    row, the merged ability list (own combat prose plus the section prose
    that rides the record), the spell-like entries with their baked spell ids,
    and the defenses typed out of the Special Qualities line. A read-only
    projection over the bake — nothing here rolls or commits."""
    record = monster_record(core, monster_id)
    from .companion_sheet import ability_mod

    scores = record['abilityScores']
    sheet = dict(
        id=record['id'], name=record['name'],
        sizeId=record['sizeId'], typeId=record['typeId'], subtypes=record['subtypes'],
        classification=record.get('classification'),
        challengeRating=record['challengeRating'], levelAdjustment=record['levelAdjustment'],
        hitDice=record['hitDice'], hitPoints=record['hitPoints'],
        initiative=record['initiative'], speeds=record['speeds'],
        armorClass=record['armorClass'], baseAttackBonus=record['baseAttackBonus'],
        # The long/tall animated objects carry two space/reach pairs; their
        # record keeps the text only (flagged 'spaceReach' in anomalies).
        grappleBonus=record['grappleBonus'], spaceReach=record.get('spaceReach'),
        spaceReachText=record.get('spaceReachText'),
        saves=record['saves'],
        abilityScores=scores,
        abilityMods={ability: ability_mod(scores[ability]) for ability in scores},
        meleeAttack=record['meleeAttack'], fullAttack=record['fullAttack'],
        attackProfiles=record.get('attackProfiles'),
        attackAlternatives=record['attackAlternatives'],
        fullAttackMultiweapon=record['fullAttackMultiweapon'],
        attackText=record['attackText'], fullAttackText=record['fullAttackText'],
        skills=record['skills'], feats=record['feats'],
        specialAttackNames=record['specialAttackNames'],
        specialQualityNames=record['specialQualityNames'],
        specialAttackMechanics=record.get('specialAttackMechanics', []),
        specialAttackCoverage=record.get('specialAttackCoverage', []),
        specialQualityCoverage=record.get('specialQualityCoverage', []),
        defenses=dict(spellResistance=record['spellResistance'],
                      damageReduction=record['damageReduction'],
                      energyResistance=record['energyResistance'],
                      immunities=record['immunities'],
                      vulnerabilities=record['vulnerabilities']),
        abilities=[*record.get('specialAbilities', ()),
                   *record.get('sectionSpecialAbilities', ()),
                   *record.get('familySpecialAbilities', ())],
        source=record['source'],
        descriptionText=record.get('descriptionText', ''),
        combatText=record.get('combatText', ''))
    if record.get('sectionCombatText'):
        sheet['sectionCombatText'] = record['sectionCombatText']
    # The true dragons' age, cumulative age abilities, and size-table
    # weapons; every record's companion/summon/race roles.
    for key in ('ageCategory', 'specialAbilitiesCumulativeText', 'dragonAttacks', 'roles',
                'characterSectionText', 'familyId', 'templateFamilyId',
                'templateFamilyReferenceOnly', 'familyHeading', 'familyTraits',
                'familyCombatText', 'breathWeapon', 'breathWeapons',
                'crossReferences'):
        if record.get(key) is not None:
            sheet[key] = record[key]
    if record.get('anomalies'):
        sheet['anomalies'] = record['anomalies']
    return sheet
