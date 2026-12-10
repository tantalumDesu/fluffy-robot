"""Field parsers shared by the transcribed creature-statblock files
(ELEMENTALS.txt, OUTSIDERS.txt, and their successors).

Every parser fails closed: a line it cannot read raises rather than guess,
and the callers keep the verbatim text on the record so nothing is silently
rewritten. Anomalies in the transcription (doubled commas, unusual spacing,
grouped-entry tab titles) are recorded on the records, never normalized away
here.
"""
import re

# The twenty-two stat lines every transcribed block carries.
REQUIRED_LABELS = ('Size/Type', 'Hit Dice', 'Initiative', 'Speed', 'Armor Class',
                   'Base Attack/Grapple', 'Attack', 'Full Attack', 'Space/Reach',
                   'Special Attacks', 'Special Qualities', 'Saves', 'Abilities', 'Skills',
                   'Feats', 'Environment', 'Organization', 'Challenge Rating', 'Treasure',
                   'Alignment', 'Advancement', 'Level Adjustment')

_SIZE_TYPE = re.compile(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) '
                        r'([A-Za-z][A-Za-z ]*?)\s*\((.+)\)$')


def number(text):
    text = text.strip().replace(',', '')
    try:
        return int(text)
    except ValueError:
        return None


def field_value(line):
    """Read one `Label: \tvalue` stat line."""
    parts = line.split('\t', 1)
    if len(parts) != 2 or not parts[0].rstrip().endswith(':'):
        raise ValueError(f'Unrecognized stat line: {line!r}')
    return parts[0].strip()[:-1], parts[1].strip()


def fields(block_lines, owner):
    """Collect the stat lines of one block; fail closed on missing labels."""
    collected = {}
    for line in block_lines:
        if line.startswith('\t'):
            continue
        if ':' in line and '\t' in line:
            label, value = field_value(line)
            collected[label] = value
    missing = [label for label in REQUIRED_LABELS if label not in collected]
    if missing:
        raise ValueError(f'{owner} block missing {missing}: {block_lines[0]!r}')
    return collected


def size_type(text):
    """Split a Size/Type value into (size, type word, subtypes).

    'Large Outsider (Devil, Extraplanar, Evil, Lawful)' → ('large', 'outsider',
    ['devil', 'extraplanar', 'evil', 'lawful']); the subtype list is kept
    verbatim, whatever it holds (the retriever is 'Huge Construct
    (Extraplanar)'). The type word may span two words ('Magical Beast').
    Parentheses are optional — the plain animals and fey
    ('Medium Animal', 'Tiny Fey') carry no subtype list.
    """
    match = _SIZE_TYPE.match(text.strip())
    if match:
        size, type_word, subtype_text = match.groups()
        subtypes = [part.strip().lower() for part in subtype_text.split(',')]
        if not all(subtypes) or len(set(subtypes)) != len(subtypes):
            raise ValueError(f'Unreadable subtype list: {text!r}')
        return size.lower(), ' '.join(type_word.split()).lower(), subtypes
    match = re.match(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) '
                     r'([A-Za-z][A-Za-z ]*?)\s*$', text.strip())
    if not match:
        raise ValueError(f'Unreadable Size/Type: {text!r}')
    return match.group(1).lower(), ' '.join(match.group(2).split()).lower(), []


def abilities(text):
    # The dash standing for 'no score' is an em dash in most files and an en
    # dash in VERMIN.txt ('Int –, ...').
    scores = {}
    # A plain hyphen ('Con -') is the same dash typed on a keyboard.
    for match in re.finditer(r'(Str|Dex|Con|Int|Wis|Cha) (\d+|[—–]|-(?=,|$))', text):
        scores[match.group(1).lower()] = number(match.group(2))
    if len(scores) != 6:
        raise ValueError(f'Incomplete ability scores: {text!r}')
    return scores


def hit_dice(text):
    """(count, sides, bonus, average hit points, fractional).

    The fractional die the corpus writes two ways — the grig's ascii
    '1/2 d6+1 (2 hp)' and the raven's '¼d8 (1 hp)' — counts as one die for
    arithmetic, flagged `fractional` so callers scale averages by the
    fraction instead of the die count.
    """
    # High-HD entries carry thousands separators ('128d8+2,304 (2,880 hp)')
    # and VERMIN.txt writes minus signs as en dashes ('9d8–9 (31 hp)').
    normalized = text.strip().replace(',', '').replace('–', '-')
    match = re.match(r'(\d+|1/2|1/4|3/4|[¼½¾])\s*d(\d+)([+-]\d+)? \((\d+) hp\)$',
                     normalized)
    if not match:
        raise ValueError(f'Unreadable Hit Dice: {text!r}')
    count, sides, bonus, hp = match.groups()
    fraction = {'1/2': 0.5, '1/4': 0.25, '3/4': 0.75, '¼': 0.25, '½': 0.5,
                '¾': 0.75}.get(count, None)
    return (1 if fraction else int(count)), int(sides), bonus or '', int(hp), \
        (fraction if fraction else None)


def armor_class(text):
    """(total, components, touch, flat-footed, alternate).

    The doubled comma of the earth and water elementals (',, touch') parses
    through this single pattern, keeping the verbatim text on the record.
    The night hag — here the ghaele — carries a second armor class after
    ', or' (with and without the heartstone amulet / guest form); it parses
    into `alternate` as dict(total, components, touchAc, flatFootedAc), None
    when absent. A dict so the JSON round-trip stays idempotent.
    """
    text = text.strip()
    # The two-AC night hag form is tried first: the greedy components group
    # of the single-AC pattern would otherwise swallow the ', or' clause.
    match = re.match(r'(\d+) \((.*)\),+? touch (\d+), flat-footed (\d+), or '
                     r'(\d+) \((.*)\), touch (\d+), flat-footed (\d+)$', text)
    if match:
        total, components, touch, flat = match.group(1), match.group(2), match.group(3), \
            match.group(4)
        alternate = dict(total=int(match.group(5)),
                         components=match.group(6).strip(),
                         touchAc=int(match.group(7)), flatFootedAc=int(match.group(8)))
        return int(total), components.strip(), int(touch), int(flat), alternate
    match = re.match(r'(\d+) \((.*)\),+? touch (\d+), flat-footed (\d+)$', text)
    if match:
        total, components, touch, flat = match.groups()
        return int(total), components.strip(), int(touch), int(flat), None
    # The epic devastation-vermin section prints the AC without the touch /
    # flat-footed suffix; None marks the unprinted figures.
    match = re.match(r'(\d+) \((.*)\)$', text)
    if not match:
        raise ValueError(f'Unreadable Armor Class: {text!r}')
    total, components = match.groups()
    return int(total), components.strip(), None, None, None


def saves(text):
    # A trailing asterisk is a transcription footnote marker (the retriever's
    # 'Fort +12*, Ref +9*, Will +10*') and a parenthetical note rides on the
    # pit fiend's 'Fort +10 (+14 against poison)'; the verbatim line stays on
    # the record's statBlockText.
    match = re.match(r'Fort ([+-\u2013-]\d+|\u2014)(?: \([^()]*\))?\*?, '
                     r'Ref ([+-\u2013-]\d+|\u2014)(?: \([^()]*\))?\*?, '
                     r'Will ([+-\u2013-]\d+|\u2014)(?: \([^()]*\))?\*?$', text.strip())
    if not match:
        raise ValueError(f'Unreadable saves: {text!r}')
    return {key: None if value == '\u2014'
            else int(value.replace('\u2013', '-'))
            for key, value in zip(('fort', 'ref', 'will'), match.groups())}


def attacks(text):
    """Parse one single-weapon melee attack line: '2 slams +23 melee (2d8+5)'
    or 'Slam +5 melee (1d4)'.

    Lines the sheet cannot reduce to one melee weapon — `or` alternatives
    ('or slam +4 melee'), `and`-joined multi-weapon routines, ranged touch
    attacks, and touch-attack variants — return None and stay verbatim in
    the record's text fields, flagged by the caller.
    """
    text = text.strip()
    if ' or ' in text or ' and ' in text:
        return None
    if '; ' in text:
        # The gray render's and grick's routines join their weapons with a
        # semicolon ('Bite +15 melee (2d6+6); 2 claws +10 melee (1d6+3)') —
        # a multi-weapon routine like the 'and' form.
        return None
    match = re.match(r'(.+?) ([+-]\d+) melee \(([^()]+)\)$', text)
    if not match:
        return None
    name_part, bonus, damage = match.groups()
    count_match = re.match(r'(\d+) (.+)$', name_part)
    return dict(count=int(count_match.group(1)) if count_match else 1,
                name=(count_match.group(2) if count_match else name_part).strip().lower(),
                attackBonus=int(bonus), damageText=damage.strip())


def speeds(text):
    parsed = {}
    for mode in ('burrow', 'climb', 'fly', 'swim'):
        match = re.search(rf'\b{mode} (\d+) ft', text, re.I)
        if match:
            parsed[f'{mode}SpeedFt'] = int(match.group(1))
    match = re.match(r'(\d+) ft', text.strip())
    parsed['landSpeedFt'] = int(match.group(1)) if match else 0
    return parsed


def _feet(token):
    """'10' → 10, '2-1/2' → 2.5 — the Tiny creatures' mixed-fraction space."""
    match = re.fullmatch(r'(\d+)(?:-(\d)/(\d))?', token)
    if not match:
        raise ValueError(f'Unreadable measurement: {token!r}')
    whole, num, den = match.groups()
    return int(whole) + (int(num) / int(den) if num else 0)


def space_reach(text):
    """(space, reach, note) — the note carries a trailing parenthetical such
    as the barbed devil's '(20 ft. with +1 flaming whip)', None when absent."""
    # The locust swarm annotates inside the space ('10 ft (4 squares)./5 ft.');
    # a parenthetical attached to the space figure is a squares annotation, not
    # a trailing note.
    cleaned = re.sub(r'(\d+ ft) \(\d+ squares\)', r'\1', text.strip())
    match = re.match(r'(\d+(?:-\d/\d)?) ft\.?/(\d+(?:-\d/\d)?) ft\.?'
                     r'(?: \(([^()]+)\))?$', cleaned)
    if not match:
        raise ValueError(f'Unreadable Space/Reach: {text!r}')
    space = _feet(match.group(1))
    reach = _feet(match.group(2))
    return int(space) if space == int(space) else space, \
        int(reach) if reach == int(reach) else reach, match.group(3)


def names_list(text):
    """A comma-separated ability-name list; an em-dash is the empty list."""
    if text.strip() == '—':
        return []
    names = [part.strip() for part in text.split(',') if part.strip()]
    if not names:
        raise ValueError(f'Empty list: {text!r}')
    return names

ENERGY_TAGS = ('acid', 'cold', 'electricity', 'fire', 'sonic')
# The immunity vocabulary the transcribed corpus uses inside an "immunity to"
# clause; the clause stops at the first word outside it (the next ability).
IMMUNITY_TAGS = ENERGY_TAGS + ('poison', 'petrification', 'critical hits',
                               'transformation', 'disease', 'death effects',
                               'energy drain', 'mind-affecting effects', 'paralysis',
                               'sleep effects', 'sleep', 'stunning', 'charm', 'fear',
                               'weapon damage',
                               # The golems' 'immunity to magic' (their
                               # Immunity to Magic (Ex) ability, volume G).
                               'magic',
                               # The lich's 'immunity to cold, electricity,
                               # polymorph, and mind-affecting effects'.
                               'polymorph')


def defenses(special_qualities_text):
    """The mechanically-actionable defenses typed out of a Special Qualities
    line: spell resistance, damage reduction, energy resistance, immunities,
    and vulnerabilities.

    The verbatim text stays on the record; these typed values are read from
    it, failing closed on anything the patterns cannot read. Absent
    defenses are None (DR, SR), an empty dict (energy resistance), or an
    empty list (immunities, vulnerabilities).
    """
    text = special_qualities_text.lower()
    parsed = dict(spellResistance=None, damageReduction=None, energyResistance={},
                  immunities=[], vulnerabilities=[])
    # The spelled-out form and the Monster Manual abbreviation both appear
    # in the corpus (the outsiders say 'spell resistance 17', the fey say
    # 'SR 36'); the text is lowered first, so the abbreviations are matched
    # in lowercase.
    match = re.search(r'\b(?:spell resistance|sr) (\d+)', text)
    if match:
        parsed['spellResistance'] = int(match.group(1))
    match = re.search(r'\b(?:damage reduction|dr) (\d+)/\s*([^,;]+?)(?=(?:,\s*\w)|(?:\s*;)|$)', text)
    if match:
        parsed['damageReduction'] = dict(amount=int(match.group(1)),
                                         damageType=match.group(2).strip())
    # Split into segments so one clause's words cannot bleed into the next;
    # the corpus separates abilities with commas or semicolons.
    segments = [segment.strip() for segment in text.split(';') if segment.strip()]
    for segment in segments:
        parsed['immunities'] += _immunities(segment)
        parsed['energyResistance'].update(_energy_resistances(segment))
        # The inverted noun-first form ('Cold immunity, fire vulnerability')
        # the fey file uses; every clause is checked against the closed
        # vocabulary so an ability name ('magic circle against good') can
        # never be read as a defense.
        for clause in re.split(r',', segment):
            clause = clause.strip()
            noun = re.fullmatch(r'([a-z ]+?) (?:immunity|immunities)', clause)
            if noun and noun.group(1).strip() in IMMUNITY_TAGS:
                parsed['immunities'].append(noun.group(1).strip())
                continue
            noun = re.fullmatch(r'([a-z ]+?) vulnerabilit(?:y|ies)', clause)
            if noun and noun.group(1).strip() in ENERGY_TAGS:
                if noun.group(1).strip() not in parsed['vulnerabilities']:
                    parsed['vulnerabilities'].append(noun.group(1).strip())
                continue
            immune = re.fullmatch(r'immune to (.+)', clause)
            if immune:
                found = [item for item in _split_list(immune.group(1))
                         if item in IMMUNITY_TAGS]
                if not found:
                    raise ValueError(f'Cannot read the immunity list in {clause!r}')
                parsed['immunities'] += found
    match = re.search(r'\bvulnerability to (\w+)', text)
    if match:
        if match.group(1) not in parsed['vulnerabilities']:
            parsed['vulnerabilities'].append(match.group(1))
    return parsed


def _split_list(text):
    return [item.strip() for item in re.split(r'\s*(?:,|\band\b)\s*', text) if item.strip()]


def _immunities(segment):
    match = re.search(r'\bimmunity to (.+)$', segment)
    if not match:
        return []
    rest = match.group(1)
    items = [item.strip() for item in re.split(r'\s*(?:,|\band\b)\s*', rest) if item.strip()]
    found = []
    for item in items:
        if item in IMMUNITY_TAGS:
            found.append(item)
        else:
            break  # the next ability name, not part of the list
    if not found:
        raise ValueError(f'Cannot read the immunity list in {segment!r}')
    return found


def _energy_resistances(segment):
    # The closed energy set keeps the pairing scan from touching other
    # abilities' numbers, so no clause surgery is needed first.
    pairs = {}
    scan = segment
    for match in re.finditer(r'\b(\w+) (\d+)(\s+(?:and|,)\s+(\w+) (\d+))*', scan):
        chunks = re.finditer(r'\b(\w+) (\d+)', match.group(0))
        for chunk in chunks:
            tag, value = chunk.group(1), int(chunk.group(2))
            if tag in ENERGY_TAGS:
                if tag in pairs and pairs[tag] != value:
                    raise ValueError(f'Conflicting resistance values for {tag}: {pairs}')
                pairs[tag] = value
    return pairs
