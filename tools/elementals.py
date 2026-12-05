"""ELEMENTALS.txt: the four elemental kinds across six sizes, typed for the
summon lists.

The DM transcribed the stat blocks; this module parses them into
`companions.summonCreaturesById` (the 24 classic size-rank blocks with ids
matching the corpus's existing `air-elemental-small` convention, plus the
appendix creatures the DM added afterwards — belker, crysmal, invisible
stalker, magmin, thoqqua — whose ids slug their title lines) and
`companions.summonElementSectionsById` (the shared Features/Traits prose and
each element's verbatim combat prose with its parsed size table). Fields the
sheet needs are parsed from the `Label:\tvalue` lines; `statBlockText` keeps
every block verbatim. Anomalies in the transcription are recorded, never
silently rewritten — the doubled commas in the earth and water armor-class
lines and the all-caps `ELDER` title of the elder water block parse as-is.

The appendix blocks are the named elemental creatures that follow the six
size-rank sections: all-caps title lines with no tab-indented alt name, a
generalized subtype list on the Size/Type line (the crysmal is `(Earth,
Psionic)`; the thoqqua is `(Earth, Extraplanar, Fire)`), an em-dash meaning an
empty Special Attacks list, and attack routines with `or` alternatives or
`and`-joined multi-weapon sequences (kept verbatim, flagged, not parsed into
weapon records).
"""
import re

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

FILE = 'ELEMENTALS.txt'
SIZES = ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')
ELEMENTS = ('Air', 'Earth', 'Fire', 'Water')
_ELEMENTS_LOWER = {element.lower() for element in ELEMENTS}
_RANK_CAPS = {size.upper() for size in SIZES}

_TITLE = re.compile(r'^(Small|Medium|Large|Huge|Greater|Elder) (Air|Earth|Fire|Water) '
                    r'Elemental$|^(SMALL|MEDIUM|LARGE|HUGE|GREATER|ELDER)$', re.M)
_SIZE_TABLE_ROW = re.compile(r'^(Small|Medium|Large|Huge|Greater|Elder)\s*\t')
_APPENDIX_TITLE = re.compile(r"^[A-Z][A-Z ']*$")
_APPENDIX_EXCLUDED = re.compile(r'^(COMBAT|(AIR|EARTH|FIRE|WATER) ELEMENTAL)$')


def _number(text):
    return statblock_fields.number(text)


def _fields(block_lines, owner):
    return statblock_fields.fields(block_lines, owner)


def _abilities(text):
    return statblock_fields.abilities(text)


def _hit_dice(text):
    return statblock_fields.hit_dice(text)


def _armor_class(text):
    return statblock_fields.armor_class(text)


def _saves(text):
    return statblock_fields.saves(text)


def _attacks(text):
    return statblock_fields.attacks(text)


def _speeds(text):
    return statblock_fields.speeds(text)


def _space_reach(text):
    return statblock_fields.space_reach(text)


def _names_list(text):
    return statblock_fields.names_list(text)


def catalog(lines):
    """Parse ELEMENTALS.txt into the summon creature registry."""
    text = [line.rstrip() for line in lines(FILE)]
    element_lines = {element: next(i for i, line in enumerate(text, 1)
                                   if line == f'{element.upper()} ELEMENTAL')
                     for element in ELEMENTS}
    features_line = next(i for i, line in enumerate(text, 1) if line == 'Features')
    traits_line = next(i for i, line in enumerate(text, 1) if line == 'Traits')
    appendix_lines = _appendix_titles(text)
    appendix_start = appendix_lines[0] if appendix_lines else len(text) + 1
    shared = dict(
        featuresText='\n'.join(text[features_line - 1:traits_line - 2]).strip(),
        traitsText='\n'.join(text[traits_line - 1:element_lines[ELEMENTS[0]] - 1]).strip(),
        source={'file': FILE, 'line': features_line},
    )
    creatures, sections = {}, {}
    for index, element in enumerate(ELEMENTS):
        start = element_lines[element]
        natural_end = element_lines[ELEMENTS[index + 1]] - 1 if index + 1 < len(ELEMENTS) \
            else len(text)
        end = min(natural_end, appendix_start - 1)
        section_lines = text[start - 1:end]
        sections[element.lower()] = _section(element, section_lines, start)
        for record in _blocks(element, section_lines, start, appendix_lines):
            creatures[record['id']] = record
    for index, title_line in enumerate(appendix_lines):
        block_start = title_line
        block_end = appendix_lines[index + 1] - 1 if index + 1 < len(appendix_lines) \
            else len(text)
        record = _appendix_block(text[block_start - 1:block_end], title_line)
        creatures[record['id']] = record
    classic = [record for record in creatures.values() if record['sizeRank']]
    if len(classic) != 24:
        raise ValueError(f'Expected 24 classic elemental blocks, parsed {len(classic)}')
    return shared, sections, creatures


def _appendix_titles(text):
    """The named elemental creatures appended after the size-rank sections:
    all-caps title lines (not COMBAT, not the section headers, not the
    all-caps rank titles of the water blocks) immediately followed by their
    Size/Type line."""
    titles = []
    for i, line in enumerate(text, 1):
        if not _APPENDIX_TITLE.fullmatch(line) or _APPENDIX_EXCLUDED.fullmatch(line):
            continue
        if line in _RANK_CAPS:
            continue
        rest = [candidate for candidate in text[i:] if candidate]
        if rest and rest[0].startswith('Size/Type:'):
            titles.append(i)
    return titles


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


def _blocks(element, section_lines, start, appendix_lines):
    title_lines = [i for i, line in enumerate(section_lines, start) if _TITLE.match(line)]
    for index, block_start in enumerate(title_lines):
        bounds = [start - 1 + len(section_lines)]
        if index + 1 < len(title_lines):
            bounds.append(title_lines[index + 1] - 1)
        following_appendix = [line for line in appendix_lines if line > block_start]
        if following_appendix:
            bounds.append(following_appendix[0] - 1)
        block_end = min(bounds)
        yield _block(element, section_lines[block_start - start:block_end - start + 1],
                     block_start)


def _record(*, name, element, size_rank, block_id, fields, block_lines, offset):
    size_id, _, subtypes = statblock_fields.size_type(fields['Size/Type'])
    count, sides, bonus, hp, hit_dice_fraction = _hit_dice(fields['Hit Dice'])
    total, components, touch, flat, alternate_ac = _armor_class(fields['Armor Class'])
    space, reach, space_reach_note = _space_reach(fields['Space/Reach'])
    bab, grapple = (int(value) for value in fields['Base Attack/Grapple'].replace('–', '-').split('/'))
    attack = _attacks(fields['Attack'])
    full_attack = _attacks(fields['Full Attack'])
    record = dict(
        id=block_id,
        name=name, element=element, sizeId=size_id,
        sizeRank=size_rank.lower() if size_rank else None,
        classification=fields['Size/Type'],
        typeAfterTemplate='elemental', subtypes=subtypes,
        hitDiceText=fields['Hit Dice'], hitDice=count, hitDieSize=sides,
        hitDiceBonus=bonus if bonus else None, averageHitPoints=hp,
        hitDiceFraction=hit_dice_fraction,
        initiative=int(fields['Initiative'].replace('\u2013', '-')),
        **_speeds(fields['Speed']),
        armorClass=total, armorClassComponents=components, touchAc=touch, flatFootedAc=flat,
        armorClassText=fields['Armor Class'], alternateArmorClass=alternate_ac,
        baseAttackBonus=bab, grappleBonus=grapple,
        attackText=fields['Attack'], fullAttackText=fields['Full Attack'],
        meleeAttack=attack, fullAttack=full_attack,
        attackAlternatives=' or ' in fields['Attack'],
        fullAttackMultiweapon=' and ' in fields['Full Attack'],
        spaceFt=space, reachFt=reach, spaceReachNote=space_reach_note,
        specialAttackNames=_names_list(fields['Special Attacks']),
        specialQualityNames=_names_list(fields['Special Qualities']),
        **statblock_fields.defenses(fields['Special Qualities']),
        **_saves(fields['Saves']),
        abilityScores=_abilities(fields['Abilities']),
        skillsText=fields['Skills'], featsText=fields['Feats'],
        environment=fields['Environment'], organization=fields['Organization'],
        challengeRating=int(fields['Challenge Rating']),
        treasure=fields['Treasure'], alignmentText=fields['Alignment'],
        advancementText=fields['Advancement'],
        levelAdjustment=None if fields['Level Adjustment'].strip() == '—'
        else fields['Level Adjustment'].strip(),
        statBlockText='\n'.join(block_lines).rstrip(),
        source={'file': FILE, 'line': offset + 1},
    )
    if size_rank == 'Small' and element in ('air', 'fire', 'water'):
        record['improvedFamiliarOptionId'] = f'{element}-elemental-small'
    return record


def _block(element, block_lines, offset):
    lines = list(block_lines)
    fields = _fields(lines, element)
    _, _, subtypes = statblock_fields.size_type(fields['Size/Type'])
    if subtypes != [element.lower(), 'extraplanar']:
        raise ValueError(f'Unreadable Size/Type for {element}: {fields["Size/Type"]!r}')
    alt_name = lines[1].strip()
    inverted = re.match(r'\w+ Elemental, (\w+)$', alt_name)
    direct = re.match(r'(\w+) \w+ Elemental$', alt_name)
    if inverted and inverted.group(1) in SIZES:
        size_rank = inverted.group(1)
    elif direct and direct.group(1) in SIZES:
        size_rank = direct.group(1)
    else:
        raise ValueError(f'Unreadable elemental size: {alt_name!r}')
    return _record(name=alt_name, element=element.lower(), size_rank=size_rank,
                   block_id=f'{element.lower()}-elemental-{size_rank.lower()}',
                   fields=fields, block_lines=lines, offset=offset)


def _appendix_block(block_lines, title_line):
    lines = list(block_lines)
    fields = _fields(lines, lines[0])
    title = lines[0].strip()
    _, _, subtypes = statblock_fields.size_type(fields['Size/Type'])
    element = next((subtype for subtype in subtypes if subtype in _ELEMENTS_LOWER), None)
    return _record(name=' '.join(word.capitalize() for word in title.split()),
                   element=element, size_rank=None,
                   block_id=re.sub(r'\s+', '-', title.lower()),
                   fields=fields, block_lines=lines, offset=title_line)
