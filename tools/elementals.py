"""ELEMENTALS.txt: the four elemental kinds across six sizes, typed for the
summon lists.

The DM transcribed the stat blocks; this module parses them into
`companions.summonCreaturesById` (24 records, ids matching the corpus's
existing `air-elemental-small` convention) and
`companions.summonElementSectionsById` (the shared Features/Traits prose and
each element's verbatim combat prose with its parsed size table). Fields the
sheet needs are parsed from the `Label:\tvalue` lines; `statBlockText` keeps
every block verbatim. Anomalies in the transcription are recorded, never
silently rewritten — the doubled commas in the earth and water armor-class
lines and the all-caps `ELDER` title of the elder water block parse as-is.
"""
import re

FILE = 'ELEMENTALS.txt'
SIZES = ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')
ELEMENTS = ('Air', 'Earth', 'Fire', 'Water')

_TITLE = re.compile(r'^(Small|Medium|Large|Huge|Greater|Elder) (Air|Earth|Fire|Water) '
                    r'Elemental$|^(SMALL|MEDIUM|LARGE|HUGE|GREATER|ELDER)$', re.M)
_SIZE_TABLE_ROW = re.compile(r'^(Small|Medium|Large|Huge|Greater|Elder)\s*\t')


def _number(text):
    text = text.strip().replace(',', '')
    try:
        return int(text)
    except ValueError:
        return None


def _field_value(line):
    """Read one `Label: \tvalue` stat line."""
    parts = line.split('\t', 1)
    if len(parts) != 2 or not parts[0].rstrip().endswith(':'):
        raise ValueError(f'Unrecognized stat line: {line!r}')
    return parts[0].strip()[:-1], parts[1].strip()


def _abilities(text):
    scores = {}
    for match in re.finditer(r'(Str|Dex|Con|Int|Wis|Cha) (\d+|—)', text):
        scores[match.group(1).lower()] = _number(match.group(2))
    if len(scores) != 6:
        raise ValueError(f'Incomplete ability scores: {text!r}')
    return scores


def _hit_dice(text):
    match = re.match(r'(\d+)d(\d+)([+-]\d+)? \((\d+) hp\)$', text.strip())
    if not match:
        raise ValueError(f'Unreadable Hit Dice: {text!r}')
    count, sides, bonus, hp = match.groups()
    return int(count), int(sides), bonus or '', int(hp)


def _armor_class(text):
    text = text.strip()
    match = re.match(r'(\d+) \((.*)\),+? touch (\d+), flat-footed (\d+)$', text)
    if not match:
        raise ValueError(f'Unreadable Armor Class: {text!r}')
    total, components, touch, flat = match.groups()
    return int(total), components.strip(), int(touch), int(flat)


def _saves(text):
    match = re.match(r'Fort ([+-\u2013-]\d+), Ref ([+-\u2013-]\d+), Will ([+-\u2013-]\d+)$',
                     text.strip())
    if not match:
        raise ValueError(f'Unreadable saves: {text!r}')
    return {key: int(value.replace('\u2013', '-')) for key, value in
            zip(('fort', 'ref', 'will'), match.groups())}


def _attacks(text):
    """Parse one attack line: '2 slams +23 melee (2d8+5)' or 'Slam +5 melee (1d4)'.
    Multi-weapon routines (an 'and' between attacks) stay in the verbatim
    text; only single-weapon lines parse."""
    match = re.match(r'(.+?) ([+-]\d+) melee \(([^()]+)\)$', text.strip())
    if not match:
        return None
    name_part, bonus, damage = match.groups()
    count_match = re.match(r'(\d+) (.+)$', name_part)
    return dict(count=int(count_match.group(1)) if count_match else 1,
                name=(count_match.group(2) if count_match else name_part).strip().lower(),
                attackBonus=int(bonus), damageText=damage.strip())


def _speeds(text):
    speeds = {}
    for mode in ('burrow', 'climb', 'fly', 'swim'):
        match = re.search(rf'\b{mode} (\d+) ft', text, re.I)
        if match:
            speeds[f'{mode}SpeedFt'] = int(match.group(1))
    match = re.match(r'(\d+) ft', text.strip())
    speeds['landSpeedFt'] = int(match.group(1)) if match else 0
    return speeds


def _space_reach(text):
    match = re.match(r'(\d+) ft\.?/(\d+) ft\.?$', text.strip())
    if not match:
        raise ValueError(f'Unreadable Space/Reach: {text!r}')
    return int(match.group(1)), int(match.group(2))


def _names_list(text):
    names = [part.strip() for part in text.split(',') if part.strip()]
    if not names:
        raise ValueError(f'Empty list: {text!r}')
    return names


def catalog(lines):
    """Parse ELEMENTALS.txt into the summon creature registry."""
    text = [line.rstrip() for line in lines(FILE)]
    element_lines = {element: next(i for i, line in enumerate(text, 1)
                                   if line == f'{element.upper()} ELEMENTAL')
                     for element in ELEMENTS}
    features_line = next(i for i, line in enumerate(text, 1) if line == 'Features')
    traits_line = next(i for i, line in enumerate(text, 1) if line == 'Traits')
    shared = dict(
        featuresText='\n'.join(text[features_line - 1:traits_line - 2]).strip(),
        traitsText='\n'.join(text[traits_line - 1:element_lines[ELEMENTS[0]] - 1]).strip(),
        source={'file': FILE, 'line': features_line},
    )
    creatures, sections = {}, {}
    for index, element in enumerate(ELEMENTS):
        start = element_lines[element]
        end = element_lines[ELEMENTS[index + 1]] - 1 if index + 1 < len(ELEMENTS) else len(text)
        section_lines = text[start - 1:end]
        sections[element.lower()] = _section(element, section_lines, start)
        for record in _blocks(element, section_lines, start):
            creatures[record['id']] = record
    if len(creatures) != 24:
        raise ValueError(f'Expected 24 elemental blocks, parsed {len(creatures)}')
    return shared, sections, creatures


def _section(element, section_lines, start):
    section = dict(id=element.lower(), name=f'{element} Elemental',
                   sizeTableBySize={}, source={'file': FILE, 'line': start})
    section_text = '\n'.join(section_lines)
    language = re.search(r'speak (\w+)', section_text)
    if language:
        section['language'] = language.group(1)
    combat_start = next(i for i, line in enumerate(section_lines, start)
                        if line == 'COMBAT') + 1
    first_block_line = next(i for i, line in enumerate(section_lines, start) if _TITLE.match(line))
    section['combatText'] = '\n'.join(section_lines[combat_start - start:first_block_line - start]).strip()
    for row_line in section_lines:
        match = _SIZE_TABLE_ROW.match(row_line)
        if not match:
            continue
        cells = [cell.strip() for cell in row_line.split('\t')]
        size = match.group(1)
        existing = section['sizeTableBySize'].get(size, {})
        parsed = _table_row(cells[1:])
        # Later rows for the same size (the per-block tables) win, but never
        # overwrite a parsed value with emptiness.
        section['sizeTableBySize'][size] = {**existing,
                                            **{key: value for key, value in parsed.items()
                                               if value is not None}}
    return section


def _table_row(cells):
    """Parse one size-table row by its column shape.

    Air and water: height, weight, save DC, damage, whirlwind/vortex height.
    Fire: height, weight, burn save DC. Earth: height, weight (the section
    table lays two sizes side by side; per-block tables carry one).
    """
    parsed = {}
    if not cells:
        return parsed
    height = cells[0] if 'ft' in cells[0] else None
    if height is not None:
        parsed['heightText'] = height
    if len(cells) >= 2 and 'lb' in cells[1]:
        parsed['weightText'] = cells[1]
    if len(cells) >= 3 and 'ft' not in cells[2] and cells[2].isdigit():
        parsed['saveDc'] = int(cells[2])
    if len(cells) >= 4 and re.fullmatch(r'\d+d\d+', cells[3]):
        parsed['damage'] = cells[3]
    if len(cells) >= 5 and 'ft' in cells[4]:
        parsed['formHeightText'] = cells[4]
    return parsed


def _blocks(element, section_lines, start):
    title_lines = [i for i, line in enumerate(section_lines, start) if _TITLE.match(line)]
    for index, block_start in enumerate(title_lines):
        block_end = title_lines[index + 1] - 1 if index + 1 < len(title_lines) else \
            start - 1 + len(section_lines)
        yield _block(element, section_lines[block_start - start:block_end - start + 1],
                     block_start)


def _block(element, block_lines, offset):
    lines = list(block_lines)
    fields = {}
    for line in lines:
        if line.startswith('\t'):
            continue
        if ':' in line and '\t' in line:
            label, value = _field_value(line)
            fields[label] = value
    required = ('Size/Type', 'Hit Dice', 'Initiative', 'Speed', 'Armor Class',
                'Base Attack/Grapple', 'Attack', 'Full Attack', 'Space/Reach',
                'Special Attacks', 'Special Qualities', 'Saves', 'Abilities', 'Skills',
                'Feats', 'Environment', 'Organization', 'Challenge Rating', 'Treasure',
                'Alignment', 'Advancement', 'Level Adjustment')
    missing = [label for label in required if label not in fields]
    if missing:
        raise ValueError(f'{element} block missing {missing}: {lines[0]!r}')
    size_type = fields['Size/Type']
    size_match = re.match(r'(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) '
                          r'Elemental \((\w+), Extraplanar\)$', size_type)
    if not size_match or size_match.group(2).lower() != element.lower():
        raise ValueError(f'Unreadable Size/Type for {element}: {size_type!r}')
    count, sides, bonus, hp = _hit_dice(fields['Hit Dice'])
    total, components, touch, flat = _armor_class(fields['Armor Class'])
    space, reach = _space_reach(fields['Space/Reach'])
    bab, grapple = (int(value) for value in fields['Base Attack/Grapple'].replace('–', '-').split('/'))
    alt_name = lines[1].strip()
    inverted = re.match(r'\w+ Elemental, (\w+)$', alt_name)
    direct = re.match(r'(\w+) \w+ Elemental$', alt_name)
    if inverted and inverted.group(1) in SIZES:
        size_rank = inverted.group(1)
    elif direct and direct.group(1) in SIZES:
        size_rank = direct.group(1)
    else:
        raise ValueError(f'Unreadable elemental size: {alt_name!r}')
    attack = _attacks(fields['Attack'])
    full_attack = _attacks(fields['Full Attack'])
    record = dict(
        id=f'{element.lower()}-elemental-{size_rank.lower()}',
        name=alt_name, element=element.lower(), sizeId=size_match.group(1).lower(),
        sizeRank=size_rank.lower(),
        typeAfterTemplate='elemental', subtypes=[element.lower(), 'extraplanar'],
        hitDiceText=fields['Hit Dice'], hitDice=count, hitDieSize=sides,
        hitDiceBonus=bonus if bonus else None, averageHitPoints=hp,
        initiative=int(fields['Initiative'].replace('\u2013', '-')),
        **_speeds(fields['Speed']),
        armorClass=total, armorClassComponents=components, touchAc=touch, flatFootedAc=flat,
        armorClassText=fields['Armor Class'],
        baseAttackBonus=bab, grappleBonus=grapple,
        attackText=fields['Attack'], fullAttackText=fields['Full Attack'],
        meleeAttack=attack, fullAttack=full_attack,
        spaceFt=space, reachFt=reach,
        specialAttackNames=_names_list(fields['Special Attacks']),
        specialQualityNames=_names_list(fields['Special Qualities']),
        **_saves(fields['Saves']),
        abilityScores=_abilities(fields['Abilities']),
        skillsText=fields['Skills'], featsText=fields['Feats'],
        environment=fields['Environment'], organization=fields['Organization'],
        challengeRating=int(fields['Challenge Rating']),
        treasure=fields['Treasure'], alignmentText=fields['Alignment'],
        advancementText=fields['Advancement'],
        levelAdjustment=None if fields['Level Adjustment'].strip() == '—'
        else fields['Level Adjustment'].strip(),
        statBlockText='\n'.join(lines).rstrip(),
        source={'file': FILE, 'line': offset + 1},
    )
    if element.lower() in ('air', 'fire', 'water') and size_rank == 'Small':
        record['improvedFamiliarOptionId'] = f'{element.lower()}-elemental-small'
    return record
