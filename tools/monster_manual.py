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
import re

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

# The bestiary block's twenty stat fields — statblock_fields' twenty-two
# minus Size/Type, which runs into the descriptor ahead of `Hit Dice:`.
FIELD_LABELS = tuple(label for label in statblock_fields.REQUIRED_LABELS
                     if label != 'Size/Type')
_LABEL_LINE = re.compile(r'^(%s):\s*\t' % '|'.join(FIELD_LABELS))
_LABEL_SCAN = re.compile(r'(?<![A-Za-z])(%s):' % '|'.join(FIELD_LABELS))
_CAPS_TITLE = re.compile(r"^[A-Z][A-Z '()0-9,-]*$")
_HEADER_EXCLUDED = re.compile(r'^(COMBAT|FEATURES|TRAITS|TACTICS ROUND-BY-ROUND)$')
# A section header maps to its text field on the record; the volume CD
# entries add the round-by-round tactics sections.
_SECTION_HEADERS = {'COMBAT': 'combatText', 'Combat': 'combatText',
                    'FEATURES': 'featuresText', 'TRAITS': 'traitsText',
                    'TACTICS ROUND-BY-ROUND': 'tacticsText'}
_TYPE_ROW = re.compile(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) ')
_RACE_SECTION = re.compile(r'^(.+)S AS CHARACTERS$')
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
_AC = re.compile(r'^([-–]?\d+) \((.+?)\),? ?touch ?([-–]?\d+), flat-footed ?([-–]?\d+)$')
_BAB = re.compile(r'^([+–-]?\d+|[—–])(?:/([+–-]?\d+|[—–]))?$')
_ABILITY_ABBRS = {'Strength': 'Str', 'Dexterity': 'Dex', 'Constitution': 'Con',
                  'Intelligence': 'Int', 'Wisdom': 'Wis', 'Charisma': 'Cha'}
_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
          'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}


def _slug(text):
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
             'tacticsText']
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
    racial-trait sidebar's 'Racial Hit Dice: A bugbear begins…' does not."""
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
    """'Wyrmling 3; very young 4; …' (and the Level Adjustment form with an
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
        defenses = statblock_fields.defenses(abilities_cell)
        defenses['spellResistance'] = None if sr_text in _DASH_NONE else int(sr_text)
        record = dict(
            id=_slug(f'{heading} ({age})'),
            name=f'{_title_case(heading)} ({_title_case(age)})', kind='creature',
            classification=classification,
            sizeId=size, typeId='dragon', subtypes=[subtype],
            statBlockText=body[header_offset],
            hitDice=dict(count=count, sides=sides, bonus=bonus,
                         hitPoints=hit_points, fractional=fractional),
            hitPoints=hit_points, hitDiceText=hd_text,
            initiativeText=initiative_text, initiative=_signed(initiative_text),
            speedText=speed, speeds=statblock_fields.speeds(speed),
            armorClassText=ac_text,
            armorClass=dict(total=int(ac_match.group(1)),
                            components=ac_match.group(2).strip(),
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


def _sla_body(text):
    """A spell-like-ability body typed out: 'At will—blink, levitate
    (DC 14); 1/day—charm monster (DC 16). Caster level …'. The cadence
    segments and the caster-level clause may come in either order (the
    aboleth states the caster level first, the barghest last)."""
    at_will, per_day = [], []
    caster_level, caster_level_text = None, None
    caster_match = re.search(r'Caster level (?:equals ([^.]+?)\.|(\d+)(?:st|nd|rd|th))', text)
    if caster_match:
        if caster_match.group(1):
            caster_level_text = caster_match.group(1).strip()
        else:
            caster_level = int(caster_match.group(2))
    cadence_text = None
    # The cadence lists scan per paragraph: a list may end without its
    # semicolon (the horned devil's at-will run), so a blank line must end
    # the segment instead of being swallowed into it.
    for paragraph in text.split('\n\n'):
        # The segment pattern carries balanced flat paren groups so an age
        # gate's internal ';'/'.' (the black dragon's 'radius 10 feet per age
        # category') does not truncate the list.
        for cadence, segment in re.findall(
                r'(At will|\d+/day|\d+/round|\d+/minute|\d+/hour)\s*[—–-]\s*'
                r'((?:[^;.()]|\([^)]*\))+)', paragraph):
            for entry in _split_top_level(segment):
                match = re.match(r'^(.+?)(?: \(DC (\d+)\))?$', entry)
                row = dict(name=match.group(1).strip(),
                           dc=int(match.group(2)) if match.group(2) else None)
                gate = _AGE_GATE.search(row['name'])
                if gate is not None and ('older' in gate.group(1)
                                         or gate.group(1).strip() == 'great wyrm'):
                    # The dragons' age-gated lists print the gate after the
                    # name ('darkness (juvenile or older; radius …)').
                    row['ageGate'] = gate.group(1)
                    row['name'] = row['name'][:gate.start()].strip()
                if cadence == 'At will':
                    at_will.append(row)
                else:
                    per_day.append(dict(row, count=int(cadence.split('/', 1)[0])))
    if not at_will and not per_day:
        # The devourer's trapped-essence list prints as a once-per-round
        # pool: 'Once per round, a devourer can use one of the following
        # abilities: confusion (DC 17), …'. The entries are usable each
        # round while the essence fuels them.
        match = re.search(r'Once per (round|day|week),? [^.]*?following abilities?: ([^;.]+)', text)
        if match is None:
            raise ValueError(f'Unparseable spell-like-ability body: {text[:80]!r}')
        cadence_text = f'Once per {match.group(1)}'
        for entry in _split_top_level(match.group(2)):
            parsed = re.match(r'^(.+?)(?: \(DC (\d+)\))?$', entry)
            at_will.append(dict(name=parsed.group(1).strip(),
                                dc=int(parsed.group(2)) if parsed.group(2) else None))
    return dict(atWill=at_will, perDay=per_day, casterLevel=caster_level,
                casterLevelText=caster_level_text, cadenceText=cadence_text)


_SPELLS_KNOWN = re.compile(r'Typical (?:Sorcerer|Cleric)? ?Spells (?:Known|Prepared) '
                           r'\(([^;)]+?)(?:;|,)\s*(?:base )?save DC ([^)]+)\):')


def _known_spells(text):
    """The Spells block: slots and save DC, one list per spell level —
    the couatl's inline list, the drider's sorcerer list on the colon's own
    line, and the ghaele's/queen's per-level paragraphs ('0 - cure minor
    wounds, …'). A trailing star marks a domain spell."""
    match = _SPELLS_KNOWN.search(text)
    slots, dc = match.groups()
    levels = {}
    for level, names in re.findall(r'(\d+)(?:st|nd|rd|th)?\s*[—–-]\s*([^;]+)',
                                   text[match.end():]):
        key = re.sub(r'(st|nd|rd|th)$', '', level)
        rows = []
        for name in _split_top_level(names.strip().rstrip('.')):
            domain_spell = name.endswith('*')
            rows.append(dict(name=name.rstrip('*').strip(),
                             domainSpell=domain_spell or None))
        levels[key] = rows
    if not levels:
        raise ValueError(f'Unparseable spells-known block: {text[:80]!r}')
    return dict(slotsText=slots.strip(), saveDcText=dc.strip(), levels=levels)


def _special_abilities(combat_text):
    """The combat prose's ability paragraphs typed out: 'Name (Ex): text' —
    a paragraph without the header folds into the previous ability (the
    couatl's Psionics list continues across paragraphs). Spell-like bodies
    and the spells-known block type into their structures; everything stays
    in `text` verbatim as well."""
    abilities, current = [], None
    for paragraph in [part for part in combat_text.split('\n\n') if part.strip()]:
        header = re.match(r'^(.+?) \((Ex|Su|Sp)\): (.*)$', paragraph, re.DOTALL)
        bare_header = re.match(r'^(Other Spell-Like Abilities|Spell-Like Abilities|Spells): (.*)$',
                               paragraph, re.DOTALL)
        if header is not None:
            current = dict(name=header.group(1).strip(), kind=header.group(2),
                           text=paragraph.strip())
            abilities.append(current)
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
        if re.match(r'^(Skills|Feats|Carrying Capacity): ', paragraph) \
                or paragraph.startswith('*') or '\t' in paragraph:
            # The trailing class-skill notes and footnote lines stay in
            # combatText — they are not part of the last ability.
            continue
        current['text'] = current['text'] + '\n\n' + paragraph.strip()
    for ability in abilities:
        if ability['name'] in ('Spell-Like Abilities', 'Other Spell-Like Abilities',
                               'Psionics'):
            ability['spellLikeAbilities'] = _sla_body(ability['text'])
        elif ability['name'] == 'Spells' and _SPELLS_KNOWN.search(ability['text']):
            # The vol A Spells sections are prose-only; the couatl's carries
            # the typical-spells-known list.
            ability['spellsKnown'] = _known_spells(ability['text'])
    return abilities


def _typed(record, values, anomalies, classification=None):
    """The typed fields over one entry's verbatim stat values."""
    count, sides, bonus, hit_points, fractional = statblock_fields.hit_dice(values['Hit Dice'])
    record.update(hitDice=dict(count=count, sides=sides, bonus=bonus,
                               hitPoints=hit_points, fractional=fractional),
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
    if ac_match is None:
        ac_match = _AC.match(armor_class_text)
    if ac_match is not None and alternate_match is not None:
        total, components, touch, flat = ac_match.groups()
        record['armorClass'] = dict(total=int(total), components=components.strip(),
                                    touchAc=int(touch), flatFootedAc=int(flat))
        total, components, touch, flat = alternate_match.groups()
        record['armorClassAlternate'] = dict(total=int(total),
                                            components=components.strip(),
                                            touchAc=int(touch),
                                            flatFootedAc=int(flat))
    elif ac_match is not None:
        total, components, touch, flat = ac_match.groups()
        record['armorClass'] = dict(total=int(total), components=components.strip(),
                                    touchAc=int(touch), flatFootedAc=int(flat))
    else:
        anomalies.append('armorClass')
    bab_match = _BAB.match(values['Base Attack/Grapple'])
    if bab_match:
        attack, grapple = bab_match.groups()
        record['baseAttackBonus'] = _signed(attack)
        record['grappleBonus'] = _signed(grapple) if grapple is not None else None
    else:
        anomalies.append('baseAttackGrapple')
    try:
        space, reach, note = statblock_fields.space_reach(values['Space/Reach'])
        record['spaceReach'] = dict(spaceFt=space, reachFt=reach, note=note)
    except ValueError:
        anomalies.append('spaceReach')
    rating = values['Challenge Rating']
    record['challengeRating'] = (0.5 if rating == '1/2'
                                 else int(re.sub(r' \(see text\)$', '', rating)))
    adjustment = values['Level Adjustment'].strip()
    leading = re.match(r'^[+–-]?\d+', adjustment)
    if leading is not None:
        record['levelAdjustment'] = _signed(leading.group(0))
    else:
        if adjustment not in _DASH_NONE:
            anomalies.append('levelAdjustment')
        record['levelAdjustment'] = None
    # The functional companion-record fields (the elementals/undead records'
    # contract): typed attack rows, the or/and flags that explain why a
    # single-weapon row is absent, the ability-name lists, and the typed
    # defenses read out of the Special Qualities line.
    attack_text, full_attack_text = values['Attack'], values['Full Attack']
    record.update(
        meleeAttack=statblock_fields.attacks(attack_text),
        fullAttack=statblock_fields.attacks(full_attack_text),
        attackAlternatives=' or ' in attack_text,
        fullAttackMultiweapon=' and ' in full_attack_text,
        specialAttackNames=statblock_fields.names_list(values['Special Attacks']),
        specialQualityNames=statblock_fields.names_list(values['Special Qualities']),
        skills=_skills(values['Skills']), feats=_feats(values['Feats']),
        **statblock_fields.defenses(values['Special Qualities']))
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
            if not next_content.startswith('\t'):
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
        record = dict(id=_slug(name), name=name, kind='creature', statBlockText=None,
                      source={'file': file_name, 'line': source_line})
        if types_row is not None:
            size, type_word, subtypes = statblock_fields.size_type(types_row[column])
            record.update(sizeId=size, typeId=type_word, subtypes=subtypes,
                          classification=types_row[column])
        records.append(record)
    values_by_column = {record['id']: {} for record in records}
    for label, values in rows:
        if len(values) != column_count:
            raise ValueError(f'{heading}: {label!r} carries {len(values)} values for '
                             f'{column_count} columns')
        for column, record in enumerate(records):
            values_by_column[record['id']][label] = values[column]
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
        if next_content.startswith('\t'):
            continue  # the single-column variant's title line
        prose.append(line)
    return prose


def _bullet_ability_adjustments(text):
    """The '+4 Strength, –2 Charisma' ability bullet."""
    adjustments = []
    for amount, ability in re.findall(
            r'([+–-]?\d+) (Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma)', text):
        adjustments.append(dict(type='abilityAdjustment', ability=ability,
                                abbr=_ABILITY_ABBRS[ability], amount=_signed(amount)))
    return adjustments


def _bullet_size_penalties(text):
    """The Large-size bullet's AC, attack, and skill adjustments."""
    bonuses = []
    for pattern, kind, target in (
            (r'([+–-]?\d+) penalty to Armor Class', 'ac', 'Armor Class'),
            (r'([+–-]?\d+) penalty on attack rolls', 'attack', 'attack rolls')):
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
    elif text.startswith('Medium size'):
        state.size_id = 'medium'
        mechanics = [dict(type='size', size='Medium')]
    elif text.startswith('Large size'):
        state.size_id = 'large'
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
        mechanics = [dict(type='size', size='Large')] + bonuses
    elif label == 'Darkvision' or text.startswith('Darkvision'):
        feet = int(re.search(r'(\d+) feet', text).group(1))
        state.darkvision_feet = feet
        mechanics = [dict(type='darkvision', feet=feet)]
    elif re.search(r'base land speed is (\d+) feet', text):
        state.land_speed = int(re.search(r'base land speed is (\d+) feet', text).group(1))
        mechanics = [dict(type='speed', landFeet=state.land_speed)]
    elif label == 'Space/Reach':
        space, reach = (int(value) for value in
                        re.search(r'(\d+) feet/(\d+) feet', text).groups())
        state.reach = dict(space=space, reach=reach)
        mechanics = [dict(type='reach', space=space, reach=reach)]
    elif label == 'Racial Hit Dice':
        levels_word, creature_type, dice = re.search(
            r'begins with (\w+) levels of ([a-z ]+?), which provide (\d+d\d+) Hit Dice',
            text).groups()
        levels = {'two': 2, 'three': 3, 'four': 4}.get(levels_word)
        bab = _signed(re.search(r'base attack bonus of ([+–-]?\d+)', text).group(1))
        fort, ref, will = (_signed(value) for value in re.search(
            r'Fort ([+–-]?\d+), Ref ([+–-]?\d+), and Will ([+–-]?\d+)', text).groups())
        state.creature_type = creature_type.strip()
        state.racial_hit_dice = dict(levels=levels, creatureType=state.creature_type,
                                     hitDice=dice, babBonus=bab,
                                     saves=dict(fortitude=fort, reflex=ref, will=will))
        mechanics = [dict(type='racialHitDice', **state.racial_hit_dice)]
    elif label == 'Racial Skills':
        multiplier, int_score = (int(value) for value in re.search(
            r'skill points equal to (\d+) x \((\d+) \+ Int modifier\)', text).groups())
        skills = re.search(r'class skills are ([^.]+)\.', text).group(1)
        names = [name.strip() for name in skills.replace(', and ', ', ').split(', ')]
        state.racial_skill_points = dict(formula=f'{multiplier} x ({int_score} + Int modifier)',
                                         multiplier=multiplier, ability='Int', minimum=None)
        state.class_skills = names
        mechanics = [dict(type='racialSkillPoints', **state.racial_skill_points),
                     dict(type='racialClassSkills', skills=names)]
    elif label == 'Racial Feats':
        count_word = re.search(r'give it (\w+) feats?', text).group(1)
        count = int(count_word) if count_word.isdigit() else _WORDS[count_word]
        state.racial_feats = dict(count=count)
        mechanics = [dict(type='racialFeats', count=count)]
    elif re.match(r'^[+–-]?\d+ natural armor bonus', text):
        state.natural_armor = dict(bonus=_signed(text.split(' ', 1)[0]))
        mechanics = [dict(type='naturalArmor', **state.natural_armor)]
    elif re.match(r'^[+–-]?\d+ racial bonus on', text):
        match = re.match(r'^([+–-]?\d+) racial bonus on ([^.]+?) checks', text)
        amount, target = _signed(match.group(1)), match.group(2)
        state.skill_bonuses.append(dict(skills=[target], amount=amount, bonusType='racial',
                                        qualifier=None, sizeModifier=False, raw=text.rstrip('.')))
        mechanics = [dict(type='bonus', kind='skill', amount=amount, bonusType='racial',
                          target=f'{target} checks', raw=text.rstrip('.'), skills=[target],
                          qualifier=None, sizeModifier=False)]
    elif label == 'Special Qualities':
        for name in re.findall(r'Immunity to ([^,.]+?)(?:,|$)', text):
            state.immunities.append(name.strip())
            mechanics.append(dict(type='immunity', immunity=name.strip()))
        resistance = re.search(r'spell resistance equal to ([^,.]+?)(?:,|$)', text)
        if resistance:
            state.spell_resistance = resistance.group(1).strip()
            mechanics.append(dict(type='spellResistance', formula=state.spell_resistance))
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
    elif label in ('Special Attacks',):
        pass  # the text-only special-attack traits carry no further mechanics
    else:
        raise ValueError(f'Unparseable racial-trait bullet: {text}')
    return dict(label=label, mechanics=mechanics)


def _race_option(race_id, body, creature, file_name, entry_tail):
    """The '[monster]S AS CHARACTERS' section → a progression.races record in
    the corpus's race-record shape (the RACES.txt bugbear record's contract)."""
    state = _RaceState()
    traits = []
    description = _entry_description_paragraphs(entry_tail)
    for raw in body:
        if not raw.strip():
            continue
        text = raw.strip()
        if raw.startswith('    '):
            parsed = _parse_race_bullet(text, state)
            traits.append(dict(id=f'{race_id}-trait-{len(traits) + 1:02d}',
                               index=len(traits) + 1, label=parsed['label'], text=text,
                               mechanics=parsed['mechanics'], conditions=[]))
    if state.racial_hit_dice is None or state.level_adjustment is None:
        raise ValueError(f'{race_id}: race option missing Hit Dice or level adjustment')
    if creature['sizeId'] != state.size_id:
        raise ValueError(f'{race_id}: race-option size {state.size_id} disagrees with the '
                         f'stat block size {creature["sizeId"]}')
    darkvision_trait = next((trait for trait in traits
                             if any(m['type'] == 'darkvision' for m in trait['mechanics'])), None)
    if darkvision_trait is not None:
        darkvision_trait['specialAbilityRefs'] = [dict(specialAbilityId='darkvision',
                                                       relation='mentions', source='text')]
    levels = state.racial_hit_dice['levels']
    own = dict(
        creatureType=dict(type=state.creature_type, subtype=None, derived=False),
        abilityAdjustments=state.adjustments, abilityFloors=[],
        speed=dict(landFeet=state.land_speed, exceptions=[]),
        reach=state.reach,
        darkvisionFeet=state.darkvision_feet, lowLightVision=False,
        carryingCapacity=None, racialHitDice=state.racial_hit_dice,
        effectiveCharacterLevel=levels + state.level_adjustment,
        levelAdjustment=state.level_adjustment,
        racialSkillPoints=state.racial_skill_points, classSkills=state.class_skills,
        racialFeats=state.racial_feats, bonusFeats=[], bonusSkillPoints=[],
        naturalArmor=state.natural_armor, naturalWeapons=[],
        skillBonuses=state.skill_bonuses, saveBonuses=[],
        attackBonuses=state.attack_bonuses, acBonuses=state.ac_bonuses,
        abilityCheckBonuses=[], dcBonuses=[], immunities=state.immunities,
        energyResistance=[], spellResistance=state.spell_resistance,
        spellLikeAbilities=[], weaponProficiency=[], weaponFamiliarity=[],
        favoredClass=state.favored_class, multiclassXpExemption=[],
        languages=dict(automatic=state.languages.get('automatic', []),
                       bonus=state.languages.get('bonus', []), anyBonus=False,
                       exclusions=[]), dodgeBonusLoss=False)
    return dict(id=race_id, name=creature['name'], source=file_name,
                description=description,
                levelAdjustment=state.level_adjustment, inherits=None,
                traits=traits, own=own, effective=dict(own), reviewFlags=[],
                sizeId=state.size_id)


def catalog(lines, file_name):
    """Parse one bestiary volume into (families, creatures, race_options)."""
    text = [line.rstrip(' \r\n') for line in lines(file_name)]
    creatures, families, race_options = {}, {}, []
    prose_tails = {}
    for heading, entry_line, body in _entries(text):
        race_match = _RACE_SECTION.match(heading)
        if race_match:
            race_id = _slug(race_match.group(1))
            if race_id not in creatures:
                raise ValueError(f'{heading}: race option without a creature entry')
            race_options.append(_race_option(race_id, body, creatures[race_id], file_name,
                                             prose_tails.get(race_id, [])))
        elif _dragon_header_offset(body) is not None:
            for record in _dragon_records(heading, entry_line, body, file_name):
                if record['id'] in creatures:
                    raise ValueError(f'Duplicate bestiary record: {record["id"]}')
                creatures[record['id']] = record
        elif _field_rows(body):
            records = _table_records(heading, entry_line, body, file_name)
            sections = _split_sections(_table_prose(body))
            for record in records:
                if record['id'] in creatures:
                    raise ValueError(f'Duplicate bestiary record: {record["id"]}')
                record.update(sections)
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
            families[family['id']] = family
    # A prose section whose slug matches a creature record (the greater
    # barghest, the abyssal greater basilisk, the beholder's shared entry)
    # attaches to that creature — its combat prose rides the creature record,
    # not a side entry.
    for family_id in [family_id for family_id in families if family_id in creatures]:
        family = families.pop(family_id)
        for key in ('descriptionText', 'combatText', 'featuresText', 'traitsText'):
            if key in family:
                creatures[family_id]['section' + key[0].upper() + key[1:]] = family[key]
    # The combat prose's ability paragraphs type out on every record.
    for record in creatures.values():
        if record.get('combatText'):
            record['specialAbilities'] = _special_abilities(record['combatText'])
        if record.get('sectionCombatText'):
            record['sectionSpecialAbilities'] = _special_abilities(record['sectionCombatText'])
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
        grappleBonus=record['grappleBonus'], spaceReach=record['spaceReach'],
        saves=record['saves'],
        abilityScores=scores,
        abilityMods={ability: ability_mod(scores[ability]) for ability in scores},
        meleeAttack=record['meleeAttack'], fullAttack=record['fullAttack'],
        attackAlternatives=record['attackAlternatives'],
        fullAttackMultiweapon=record['fullAttackMultiweapon'],
        attackText=record['attackText'], fullAttackText=record['fullAttackText'],
        skills=record['skills'], feats=record['feats'],
        specialAttackNames=record['specialAttackNames'],
        specialQualityNames=record['specialQualityNames'],
        defenses=dict(spellResistance=record['spellResistance'],
                      damageReduction=record['damageReduction'],
                      energyResistance=record['energyResistance'],
                      immunities=record['immunities'],
                      vulnerabilities=record['vulnerabilities']),
        abilities=[*record.get('specialAbilities', ()),
                   *record.get('sectionSpecialAbilities', ())],
        source=record['source'],
        descriptionText=record.get('descriptionText', ''),
        combatText=record.get('combatText', ''))
    if record.get('sectionCombatText'):
        sheet['sectionCombatText'] = record['sectionCombatText']
    if record.get('anomalies'):
        sheet['anomalies'] = record['anomalies']
    return sheet
