"""ELH Creating Epic Magic Items — typed generation tables and ability catalogs.

Built slice by slice; each block is anchored to CREATING EPIC MAGIC ITEMS.txt
and the transcription anomalies of that text stay held and ledgered in
EPIC-MAGIC-ITEMS-AUDIT.md (garbles are never silently fixed here).
"""
import re


def catalog(lines, source):
    file = 'CREATING EPIC MAGIC ITEMS.txt'

    def anchor(pattern):
        (row, match), = ((i, match) for i, text in enumerate(lines(file), 1)
                         if (match := re.search(pattern, text)))
        return source(file, line=row), match

    def rows_between(start_pattern, stop_pattern):
        text = lines(file)
        start, = (i for i, row in enumerate(text) if re.match(start_pattern, row))
        stop = next(i for i in range(start + 1, len(text)) if re.match(stop_pattern, text[i]))
        rows = []
        for i in range(start + 1, stop):
            m = re.match(r'(\d+)(?:\u2013(\d+))?\t(.+)', text[i])
            if m:
                rows.append(dict(low=int(m[1]), high=int(m[2] or m[1]), text=m[3].strip()))
        return [source(file, line=start + 2)], rows

    def dpercent(low, high, text):
        return dict(low=low, high=high, text=text)

    procedure_source, _ = anchor(r'^By the time your campaign reaches the point of including epic magic items')
    step1_source, step1 = anchor(r'^1\. Use Table 4\u20131: Random Epic Magic Item Generation')
    step2_source, _ = anchor(r'^2\. Refer to the table that corresponds to the type of item')
    step3_source, _ = anchor(r'^3\. Once the item has been determined, roll d% for its special qualities')
    step4_source, _ = anchor(r'^4\. If the item has charges or uses, roll randomly to determine how many charges')
    quality_source, _ = anchor(r'^Armor, Shields\. Rings, Rods, Staffs, Wondrous Items:$')
    ranged_source, _ = anchor(r'^Ranged Weapons:$')
    melee_source, _ = anchor(r'^Melee Weapons:$')
    table41_source, table41_head = anchor(r'^TABLE 4\u20131: (RANDOM EPIC MAGIC ITEM GENERATION)$')

    table41_rows = []
    text = lines(file)
    head_row, = (i for i, row in enumerate(text) if row == 'TABLE 4\u20131: RANDOM EPIC MAGIC ITEM GENERATION')
    for i in range(head_row + 2, len(text)):
        if not text[i].strip():
            break
        m = re.match(r'(\d+)\u2013(\d+)\t([^(]+)\(Table ([\d\u2013 ]+)\)', text[i])
        if not m:
            raise ValueError(f'table 4-1 row not typed: {text[i]!r}')
        table41_rows.append(dict(low=int(m[1]), high=int(m[2]), item=m[3].strip(),
                                 referencedTable=f'Table {m[4].strip()}'))

    quality_groups = {}
    for key, pattern in (('armor-shields-rings-rods-staffs-wondrous', r'^Armor, Shields\. '),
                         ('ranged-weapons', r'^Ranged Weapons:$'),
                         ('melee-weapons', r'^Melee Weapons:$')):
        source_row, rows = rows_between(pattern, r'^(Ranged Weapons:|Melee Weapons:|4\. )')
        quality_groups[key] = dict(rows=rows, sources=source_row)

    def table_block(number, heading):
        head_pattern = f'^TABLE {number}: {heading}$'
        head_row, match = None, None
        for i, row in enumerate(text):
            if re.match(head_pattern, row):
                head_row, match = i, row
                break
        if head_row is None:
            raise ValueError(f'table {number} not found')
        header = text[head_row + 1].split('\t')
        rows, footnotes = [], []
        for i in range(head_row + 2, len(text)):
            if re.match(r'^\t+\d', text[i]):
                m = re.match(r'^\t+(\d+)(?:\u2013(\d+))?\t(.+)', text[i])
                if not m or not rows:
                    raise ValueError(f'table {number} sub-row not typed: {text[i]!r}')
                cells = [cell.strip() for cell in m[3].split('\t')]
                sub = dict(low=int(m[1]), high=int(m[2] or m[1]), cells=cells)
                gp = re.fullmatch(r'\+?([\d,]+) gp', cells[-1])
                if gp:
                    sub['value'] = dict(gp=int(gp[1].replace(',', '')))
                rows[-1].setdefault('subRows', []).append(sub)
                continue
            if not re.match(r'^\d', text[i]):
                break
            m = re.match(r'(\d+)(?:\u2013(\d+))?\t(.+)', text[i])
            if not m:
                held = re.match(r'(\d+)(?:\u2013(\d+)) (.+)', text[i])
                if held:
                    rows.append(dict(low=int(held[1]), high=int(held[2] or held[1]),
                                     cells=[held[3].strip()],
                                     heldTranscription='space-separated row'))
                    continue
                note = re.match(r'^(\d+) (.+)', text[i])
                if note:
                    footnotes.append(text[i])
                    continue
                raise ValueError(f'table {number} row not typed: {text[i]!r}')
            cells = [cell.strip() for cell in m[3].split('\t')]
            row = dict(low=int(m[1]), high=int(m[2] or m[1]), cells=cells)
            value = cells[-1]
            gp = re.fullmatch(r'\+?([\d,]+) gp', value)
            bonus = re.fullmatch(r'\+(\d+) bonus', value)
            if gp:
                row['value'] = dict(gp=int(gp[1].replace(',', '')))
            elif bonus:
                row['value'] = dict(bonus=int(bonus[1]))
            rows.append(row)
        return dict(name=match.split(': ', 1)[1], header=header, rows=rows,
                    footnotes=footnotes, sources=[source(file, line=head_row + 1)])

    def subtable_series(number, heading):
        head_pattern = f'^TABLE {number}: {heading}$'
        for head_row, row in enumerate(text):
            if re.match(head_pattern, row):
                table_name = row.split(': ', 1)[1]
                break
        else:
            raise ValueError(f'table {number} not found')
        sections = []
        i = head_row + 1
        while i < len(text):
            if not text[i].strip():
                i += 1
                continue
            if re.match(r'^TABLE ', text[i]):
                break
            if re.match(r'^\d+(?:\u2013\d+)?\t', text[i]):
                raise ValueError(f'table {number} stray row: {text[i]!r}')
            title = text[i]
            if i + 1 >= len(text) or not text[i + 1].startswith('d%'):
                break
            i += 1
            header = text[i].split('\t')
            i += 1
            rows, footnotes = [], []
            while i < len(text) and re.match(r'^\d', text[i]):
                m = re.match(r'(\d+)(?:\u2013(\d+))?\t(.+)', text[i])
                if m:
                    cells = [cell.strip() for cell in m[3].split('\t')]
                    rows.append(dict(low=int(m[1]), high=int(m[2] or m[1]), cells=cells))
                else:
                    footnotes.append(text[i])
                i += 1
            sections.append(dict(title=title, header=header, rows=rows, footnotes=footnotes))
        return dict(name=table_name, sections=sections,
                    sources=[source(file, line=head_row + 1)])


    armor_table_headings = (('4–2', 'ARMOR AND SHIELDS'),
                            ('4–3', 'EPIC ARMOR AND SHIELDS'),
                            ('4–4', 'RANDOM ARMOR TYPE'),
                            ('4–5', 'RANDOM SHIELD TYPE'),
                            ('4–6', 'ARMOR SPECIAL ABILITIES'),
                            ('4–7', 'SHIELD SPECIAL ABILITIES'),
                            ('4–8', 'SPECIFIC EPIC MAGIC ARMOR AND SHIELDS'))
    armor_tables = {number: table_block(number, heading)
                    for number, heading in armor_table_headings}
    intro_source, intro = anchor(r'^Most magic armor and shields only have enhancement bonuses')
    armor_abilities = parse_entries(text, source, r'^Acid Warding:', r'^TABLE 4\u20138:', 'armor-ability-')
    specific_intro_source, specific_intro = anchor(r'^The following specific suits of armor and shields')
    armor_specific = parse_entries(text, source, r'Antimagic Armor:', r'^WEAPONS$', 'specific-armor-')
    weapon_table_headings = (('4\u20139', 'WEAPONS'),
                             ('4\u201310', 'EPIC WEAPONS'),
                             ('4\u201311', 'WEAPON TYPE DETERMINATION'),
                             ('4\u201312', 'COMMON MELEE WEAPONS'),
                             ('4\u201313', 'UNCOMMON MELEE WEAPONS'),
                             ('4\u201314', 'RANGED WEAPONS'),
                             ('4\u201315', 'MELEE WEAPON SPECIAL ABILITIES'),
                             ('4\u201316', 'RANGED WEAPONS SPECIAL ABILITIES'),
                             ('4\u201317', 'SPECIFIC WEAPONS'))
    weapon_tables = {number: table_block(number, heading)
                     for number, heading in weapon_table_headings}
    weapon_intro_source, weapon_intro = anchor(r'^Most magic weapons only have enhancement bonuses')
    weapon_abilities = parse_entries(text, source, r'^Acidic Blast:', r'^Specific Weapons$', 'weapon-ability-')
    weapon_specific_intro_source, weapon_specific_intro = anchor(r'^The following specific weapons usually')
    weapon_specific = parse_entries(text, source, r'^Backstabber:', r'^RINGS$', 'specific-weapon-')
    slot_table_headings = (('4\u201318', 'EPIC RINGS'),
                           ('4\u201319', 'EPIC RODS'),
                           ('4\u201320', 'SCROLL TYPES'),
                           ('4\u201321', 'EPIC SCROLL SPELL LEVELS'),
                           ('4\u201324', 'EPIC STAFFS'),
                           ('4\u201325', 'EPIC WONDROUS ITEMS'))
    slot_tables = {number: table_block(number, heading)
                   for number, heading in slot_table_headings}
    slot_tables['4\u201322'] = subtable_series('4\u201322', 'ACTUAL SPELL LEVEL')
    slot_tables['4\u201323'] = subtable_series('4\u201323', 'METAMAGIC LEVEL ADJUSTMENT TO SPELLS')
    epic_rings = parse_entries(text, source, r'^Adamant Law:', r'^RODS$', 'epic-ring-')
    epic_rods = parse_entries(text, source, r'^Epic Absorption:', r'^SCROLLS$', 'epic-rod-')
    epic_staffs = parse_entries(text, source, r'^Cosmos:', r'^WONDROUS ITEMS$', 'epic-staff-')
    epic_wondrous = parse_entries(text, source, r'^Amulet of Epic Natural Armor:', r'^INTELLIGENT ITEMS$', 'epic-wondrous-')

    return dict(
        status='partial-canon',
        source=source(file, line=1),
        randomGeneration=dict(
            status='typed',
            steps=dict(
                generateType=dict(text=step1[0][2:].strip(), excludesEpicPotionsAndWands=True,
                                  reason="potions can't duplicate the effects of spells higher "
                                         'than 3rd level, and the limit for spells carried in '
                                         'wands is 4th level', sources=[step1_source]),
                referToTypeTable=dict(sources=[step2_source]),
                rollSpecialQualities=dict(sources=[step3_source]),
                rollCharges=dict(sources=[step4_source], crossReference='Charges, Doses, and '
                              'Multiple Charges and Uses in Chapter 8 of the DUNGEON MASTER\'s Guide'),
            ),
            specialQualityTables=quality_groups,
            table41=dict(name=table41_head[1], rows=table41_rows, sources=[table41_source]),
            sources=[procedure_source, quality_source, ranged_source, melee_source],
        ),
        armor=dict(
            status='typed',
            intro=intro[0], introSource=intro_source,
            tablesById=armor_tables,
            abilitiesById={entry['id']: entry for entry in armor_abilities},
            specificItemsIntro=specific_intro[0], specificItemsIntroSource=specific_intro_source,
            specificItemsById={entry['id']: entry for entry in armor_specific},
        ),
        weapon=dict(
            status='typed',
            intro=weapon_intro[0], introSource=weapon_intro_source,
            tablesById=weapon_tables,
            abilitiesById={entry['id']: entry for entry in weapon_abilities},
            specificItemsIntro=weapon_specific_intro[0],
            specificItemsIntroSource=weapon_specific_intro_source,
            specificItemsById={entry['id']: entry for entry in weapon_specific},
        ),
        slotItems=dict(
            status='typed',
            tablesById=slot_tables,
            ringsById={entry['id']: entry for entry in epic_rings},
            rodsById={entry['id']: entry for entry in epic_rods},
            staffsById={entry['id']: entry for entry in epic_staffs},
            wondrousItemsById={entry['id']: entry for entry in epic_wondrous},
        ),
    )


def intelligent_items_epic(lines, source):
    """ELH intelligent-item rules (Tables 4-26..4-35) for intelligentItemRules.epic."""
    file = 'CREATING EPIC MAGIC ITEMS.txt'
    text = lines(file)

    def anchor(pattern):
        (row, match), = ((i, match) for i, line in enumerate(text, 1)
                         if (match := re.search(pattern, line)))
        return source(file, line=row), match

    def dpercent_table(number, heading):
        head_pattern = f'^TABLE {number}: {heading}$'
        for head_row, row in enumerate(text):
            if re.match(head_pattern, row):
                table_name = row.split(': ', 1)[1]
                break
        else:
            raise ValueError(f'table {number} not found')
        header = text[head_row + 1].split('\t')
        rows, footnotes = [], []
        for i in range(head_row + 2, len(text)):
            if not re.match(r'^\d', text[i]):
                break
            m = re.match(r'(\d+)(?:\u2013(\d+))?\t(.+)', text[i])
            if not m:
                footnotes.append(text[i])
                continue
            rows.append(dict(low=int(m[1]), high=int(m[2] or m[1]),
                             cells=[cell.strip() for cell in m[3].split('\t')]))
        return dict(name=table_name, header=header, rows=rows, footnotes=footnotes,
                    sources=[source(file, line=head_row + 1)])

    WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
             'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}

    def capability_counts(cell):
        counts = {}
        for word, key in (('primary abilit(?:ies|y)', 'primaryAbilities'),
                          ('extraordinary powers?', 'extraordinaryPowers'),
                          ('awesome powers?', 'awesomePowers')):
            m = re.search(r'(\w+) ' + word, cell)
            if m and m[1].lower() in WORDS:
                counts[key] = WORDS[m[1].lower()]
        return counts

    scores_table = dpercent_table('4\u201326', 'MENTAL ABILITY SCORES FOR INTELLIGENT ITEMS')
    for row in scores_table['rows']:
        row['highScore'], row['mediumScore'], row['lowScore'] = row['cells']
    capabilities = dpercent_table('4\u201327', 'EPIC ITEM INTELLIGENCE, WISDOM, CHARISMA, AND CAPABILITIES')
    for row in capabilities['rows']:
        if len(row['cells']) < 2:
            row['instruction'] = row['cells'][0]
            continue
        row['abilityScores'] = row['cells'][0]
        row.update(capability_counts(row['cells'][1]))
    alignment = dpercent_table('4\u201328', 'ITEM ALIGNMENT')
    communication = dpercent_table('4\u201329', 'EPIC ITEM COMMUNICATION')
    primary = dpercent_table('4\u201330', 'INTELLIGENT ITEM PRIMARY ABILITIES')
    extraordinary = dpercent_table('4\u201331', 'INTELLIGENT ITEM EXTRAORDINARY POWERS')
    awesome = dpercent_table('4\u201332', 'INTELLIGENT ITEM AWESOME POWERS')
    purpose = dpercent_table('4\u201333', 'INTELLIGENT ITEM PURPOSE')
    purpose_powers = dpercent_table('4\u201334', 'INTELLIGENT ITEM SPECIAL PURPOSE POWERS')

    ego_head, = (i for i, row in enumerate(text) if row == 'TABLE 4\u201335: ITEM EGO')
    ego_rows = []
    for i in range(ego_head + 2, len(text)):
        if not text[i].strip() or not '\t' in text[i]:
            break
        attribute, points = text[i].split('\t', 1)
        ego_rows.append(dict(attribute=attribute.strip(), points=int(points.strip())))
    ego_table = dict(name='ITEM EGO', header=text[ego_head + 1].split('\t'), rows=ego_rows,
                     sources=[source(file, line=ego_head + 1)])

    price_source, _ = anchor(r'^Each intelligent item is a unique combination of sentience')
    alignment_source, _ = anchor(r'^Any item with Intelligence has an alignment')
    communication_source, _ = anchor(r'^Like a character, an intelligent item speaks Common')
    purpose_source, _ = anchor(r"^Items with special purposes are a challenge for the DM")
    purpose_rule_source, _ = anchor(r"^An item's purpose must suit the type and alignment")
    ego_rule_source, _ = anchor(r'^Ego is a measure of the total power and force of personality')

    return dict(
        status='typed',
        source=source(file, line=1223),
        mentalAbilityScoresRoll=scores_table,
        capabilitiesRoll=capabilities,
        marketPriceModifierSource=price_source,
        alignmentRoll=alignment,
        alignmentSource=alignment_source,
        communicationRoll=communication,
        communicationSource=communication_source,
        primaryAbilitiesRoll=primary,
        extraordinaryPowersRoll=extraordinary,
        awesomePowersRoll=awesome,
        purposeRoll=purpose,
        purposeSource=purpose_source,
        purposeRuleSource=purpose_rule_source,
        specialPurposePowersRoll=purpose_powers,
        egoTable=ego_table,
        egoRuleSource=ego_rule_source,
    )



def artifacts_epic(lines, source):
    """ELH artifacts section entries, for merge into inventory.artifactsById."""
    file = 'CREATING EPIC MAGIC ITEMS.txt'
    text = lines(file)
    minor = parse_entries(text, source, r'^Everfull Purse:', r'^MAJOR ARTIFACTS$', '')
    major = parse_entries(text, source, r'^Axe of the Dwarvish Lords:', r'^__never__$', '')
    for entry in minor + major:
        entry['tier'] = 'minor' if entry in minor else 'major'
        entry['resolution'] = 'reference-only'
        entry['itemId'] = 'artifact:' + entry['id']
    return {entry['id']: entry for entry in minor + major}



def parse_entries(text, source, first_heading_pattern, stop_pattern, kind_prefix):
    file = 'CREATING EPIC MAGIC ITEMS.txt'
    entries = []
    for i, row in enumerate(text):
        first = re.search(first_heading_pattern, row)
        if first:
            start = i
            break
    else:
        raise ValueError(f'entry block not found: {first_heading_pattern}')
    if first.start():
        work = text[:start] + [text[start][first.start():]] + text[start + 1:]
    else:
        work = list(text)
    for i in range(start, len(work)):
        if i > start and re.match(stop_pattern, work[i]):
            stop = i
            break
    else:
        stop = len(work)
    i = start
    while i < stop:
        m = re.match(r'^([A-Z][\w\'\u2019,\- ]+?)(?:: |:\s*$)', work[i])
        if not m or work[i].startswith('Caster ') or len(m[1]) > 50:
            i += 1
            continue
        name = m[1].strip()
        body = []
        j = i
        trailer = {}
        while j < stop and not (j > i and re.match(r'^([A-Z][\w\'\u2019,\- ]+?)(?:: |:\s*$)', work[j])
                                and not work[j].startswith('Caster ')):
            line = work[j]
            t = re.match(r'^Caster [Ll]evel: (.+?)[:;] Prerequisites: (.+?); Market Price: (.+?)(?:; Cost to Create: (.+?))?\.?$', line)
            if t:
                trailer = dict(casterLevel=t[1].rstrip('.'), prerequisites=t[2],
                               marketPrice=t[3])
                if t[4]:
                    trailer['costToCreate'] = t[4]
            else:
                t = re.match(r'^Caster [Ll]evel: (.+?); Weight: (.+?)' + chr(92) + '.?$', line)
                if t:
                    trailer = dict(casterLevel=t[1].rstrip(':'), weight=t[2].rstrip(':'))
                else:
                    body.append(line)
            j += 1
        head_line = body[0] if body else ''
        rest = head_line[len(name) + 1:].strip() if head_line.startswith(name + ':') else head_line
        description = '\n'.join(([rest] if rest else []) + body[1:])
        bare = name.lower().replace(chr(39), '').replace('\u2019', '')
        entry_id = kind_prefix + re.sub(r'[^a-z0-9]+', '-', bare).strip('-')
        entries.append(dict(id=entry_id, name=name, description=description.strip(),
                            **trailer, source=source(file, line=i + 1)))
        i = j
    return entries