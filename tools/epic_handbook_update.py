"""ELH Update document - typed into progression/skills/feats/companions homes.

The uploaded update document (normalized and adjudicated per the ledger in
EPIC-HANDBOOK-UPDATE-AUDIT.md) is typed section by section. The Epic Magic
Items dispositions record what was applied to CREATING EPIC MAGIC ITEMS.txt.
"""
import re


def catalog(lines, source):
    file = 'EPIC LEVEL HANDBOOK UPDATE.txt'
    text = lines(file)

    def anchor(pattern):
        (row, match), = ((i, match) for i, line in enumerate(text, 1)
                         if (match := re.search(pattern, line)))
        return source(file, line=row), match

    def section(start_pattern, stop_pattern):
        start, = (i for i, row in enumerate(text) if re.match(start_pattern, row))
        stop = next((i for i in range(start + 1, len(text))
                     if re.match(stop_pattern, text[i])), len(text))
        return start, stop

    def table_rows(head_pattern):
        head, = (i for i, row in enumerate(text) if re.match(head_pattern, row))
        header = text[head + 1].split('\t')
        rows = []
        keys = [re.sub(r'[^a-z0-9]+', '', h.lower()) for h in header]
        i = head + 2
        while i < len(text) and text[i].strip() and '\t' in text[i]:
            cells = text[i].split('\t')
            rows.append(dict(zip(keys, cells)))
            i += 1
        return dict(name=text[head].split(': ', 1)[1], header=header, rows=rows,
                    sources=[source(file, line=head + 1)])

    # ---------- epic prestige class progressions ----------
    def parse_class(name, start, stop):
        block = text[start:stop]
        record = dict(name=name, source=source(file, line=start + 1), rules=[])
        for line in block:
            if not line.strip():
                continue
            m = re.match(r'^(Hit Die|Skill Points at Each Additional Level): (.+?)\.?$', line)
            if m:
                key = 'hitDie' if m[1] == 'Hit Die' else 'skillPointsAtEachAdditionalLevel'
                record[key] = m[2]
                continue
            m = re.match(r'^Epic [\w ]+ Bonus Feat List: (.+)$', line)
            if m:
                record['bonusFeatList'] = [feat.strip() for feat in m[1].rstrip('.').split(',')]
                continue
            if line.startswith('TABLE:'):
                break
            m = re.match(r'^([A-Za-z][\w ]+): (.+)$', line)
            if m:
                record['rules'].append(dict(rule=m[1], text=m[2]))
            else:
                record.setdefault('notes', []).append(line)
        for i, row in enumerate(text):
            if row == f'TABLE: {name.upper()}':
                record['table'] = table_rows(f'^TABLE: {re.escape(name.upper())}$')
                break
        return record

    class_names = ['Epic Arcane Trickster', 'Epic Assassin', 'Epic Blackguard',
                   'Epic Dragon Disciple', 'Epic Duelist', 'Epic Dwarven Defender',
                   'Epic Eldritch Knight', 'Epic Loremaster', 'Epic Mystic Theurge',
                   'Epic Red Wizard', 'Epic Shadowdancer']
    progressions = {}
    for name in class_names:
        start = next(i for i, row in enumerate(text) if row == name)
        ends = [i for i in range(start + 1, len(text))
                if text[i] in class_names or text[i] == 'Epic Skills']
        progressions[slug_name(name)] = parse_class(name, start, min(ends))

    # ---------- epic skills ----------
    _, skill_stop = section(r'^Epic Skills$', r'^Epic Feats$')
    skill_start, = (i for i, row in enumerate(text) if row == 'Epic Skills')
    skill_block = text[skill_start:skill_stop]
    reassignments = []
    scry_tasks = []
    scry_intro = None
    current = None
    for line in skill_block:
        if not line.strip():
            continue
        if line in ('Alchemy', 'Intuit Direction', 'Read Lips', 'Scry'):
            current = line
            if current == 'Scry':
                scry_intro = ''
            continue
        if line.startswith('Epic Skills') or line.startswith('Some epic usages'):
            continue
        if current in ('Alchemy', 'Intuit Direction', 'Read Lips'):
            reassignments.append(dict(skill=current, change=line))
        elif current == 'Scry':
            m = re.match(r'^(Learn Scryer|Return Scrying|Break Scrying): (.+)$', line)
            if m:
                task = dict(name=m[1], text=m[2])
                dc = re.search(r'DC (\d+) caster level check', m[2])
                if dc:
                    task['dc'] = int(dc[1])
                opposed = 'opposed caster level check' in m[2]
                if opposed:
                    task['check'] = 'opposed caster level check'
                minimum = re.search(r'caster level must be at least (\d+)', m[2])
                if minimum:
                    task['minimumCasterLevel'] = int(minimum[1])
                scry_tasks.append(task)
            else:
                scry_intro = (scry_intro + ' ' + line).strip() if scry_intro else line
    epic_skills = dict(
        source=source(file, line=skill_start + 1),
        reassignments=reassignments,
        scry=dict(intro=scry_intro, tasks=scry_tasks))

    # ---------- epic feats ----------
    feats_start, feats_stop = section(r'^Epic Feats$', r'^Non-Epic Feats$')
    feats_block = text[feats_start:feats_stop]
    feats_table = table_rows(r'^TABLE: NEW OR REVISED EPIC FEATS$')
    for row in feats_table['rows']:
        row['changes'] = [c.strip() for c in row['changes'].split(';')]
    renames = []
    for m in re.finditer(r'(\w[\w ]+) is now called (\w[\w ]+)', '\n'.join(feats_block)):
        renames.append(dict(fromName=m[1].strip().removeprefix('and ').strip(),
                             toName=m[2].strip()))
    eliminated, = [m[1] for m in re.finditer(r'A single epic feat, ([\w ]+), has been eliminated', '\n'.join(feats_block))]
    intro_source, _ = anchor(r'^Many epic feats from the Epic Level Handbook have undergone revision')

    def parse_feat_block(start, stop):
        block = text[start:stop]
        heading = block[0]
        m = re.match(r'^([^\[]+) \[([^\]]+)\](?: \[([^\]]+)\])?$', heading)
        record = dict(name=m[1].strip(), tags=[t for t in (m[2], m[3]) if t],
                      source=source(file, line=start + 1))
        for line in block[1:]:
            if not line.strip():
                continue
            label = re.match(r'^(Prerequisites?|Benefits?|Special|Normal): (.+)$', line)
            if label:
                key = {'Prerequisite': 'prerequisites', 'Prerequisites': 'prerequisites',
                       'Benefit': 'benefit', 'Benefits': 'benefit',
                       'Special': 'special', 'Normal': 'normal'}[label[1]]
                record[key] = label[2]
            elif re.match(r'^\d+(?:st|nd|rd|th) Level', line):
                record.setdefault('companionLists', []).append({'levelLabel': line.rstrip(':')})
            elif line.startswith('\t'):
                entry = {'name': line.strip().rstrip('*')}
                if line.strip().endswith('*'):
                    entry['aquaticOnly'] = True
                record['companionLists'][-1].setdefault('creatures', []).append(entry)
            else:
                record.setdefault('description', [])
                record['description'].append(line)
        if 'description' in record:
            record['description'] = '\n'.join(record['description'])
        return record

    feat_headings = [(i, text[i]) for i in range(feats_start, feats_stop)
                     if re.match(r'^[^\[]+ \[[^\]]+\]( \[[^\]]+\])?$', text[i])]
    feat_blocks = {}
    for j, (i, heading) in enumerate(feat_headings):
        stop = feat_headings[j + 1][0] if j + 1 < len(feat_headings) else feats_stop
        record = parse_feat_block(i, stop)
        if slug_name(record['name']) == 'improved-ki-strike':
            record['epicWeaponCrossReference'] = (
                'inventory.magicItemCreation.epicCrafting.epicWeapon')
        feat_blocks[slug_name(record['name'])] = record

    nonepic_start, nonepic_stop = section(r'^Non-Epic Feats$', r'^Epic Magic Items$')
    nonepic_block = text[nonepic_start:nonepic_stop]
    flyby_start, = (i for i in range(nonepic_start, nonepic_stop)
                    if text[i] == 'Improved Flyby Attack [General]')
    feat_blocks['improved-flyby-attack'] = parse_feat_block(flyby_start, nonepic_stop)
    nonepic_intro, = [line for line in nonepic_block
                      if line.startswith('All non-epic feats that appeared')]
    # The Epic Leadership block carries the printed cohort example table; type
    # it as a structured table beside the feat and keep the feat text to prose
    # (the same split the family percentile tables use).
    cohort_head, = (i for i, row in enumerate(text)
                    if row == 'TABLE: EXAMPLE SPECIAL EPIC COHORTS')
    leadership = feat_blocks['epic-leadership']
    desc_lines = (leadership.get('description') or '').split('\n')
    cut = desc_lines.index('TABLE: EXAMPLE SPECIAL EPIC COHORTS')
    cohort_columns = desc_lines[cut + 1].split('\t')
    cohort_rows = []
    for line in desc_lines[cut + 2:]:
        if not line.strip():
            continue
        cells = line.split('\t')
        if len(cells) != 3:
            raise ValueError(f'unparseable cohort row: {line!r}')
        cohort_rows.append(dict(zip(('creature', 'alignment', 'levelEquivalent'), cells)))
    leadership['description'] = '\n'.join(desc_lines[:cut]).rstrip()
    example_cohorts = dict(
        source=source(file, line=cohort_head + 1),
        columns=cohort_columns, rows=cohort_rows)
    epic_feats = dict(
        source=source(file, line=feats_start + 1),
        table=feats_table, renames=renames, eliminatedFeat=eliminated,
        intro=feats_block[1], nonepicIntro=nonepic_intro,
        exampleSpecialEpicCohorts=example_cohorts,
        revisedById=feat_blocks)

    # ---------- epic magic items dispositions ----------
    items_start, items_stop = section(r'^Epic Magic Items$', r'^Epic Monsters$')
    items_block = '\n'.join(text[items_start:items_stop])
    item_names = re.findall(r'^([A-Z][\w ,\+]+?): (?:Change|Add|New|This|The)', items_block, re.M)
    labels = {'Add to Description', 'Add to description', 'New Description',
              'Change Market Price', 'Change Cost to Create', 'Change name'}
    item_names = [name for name in item_names if name not in labels]
    dispositions = [dict(item=name, disposition='applied') for name in item_names]
    for entry in dispositions:
        if entry['item'] == 'Universal Elemental Resistance, Minor':
            entry['disposition'] = 'active-pending'
            entry['reason'] = ('the chapter carries no such entry or table row yet; the '
                               'rename and price rule stays active per owner ruling '
                               '2026-12-16, to be applied when the entry arrives with the '
                               'epic level monsters content')
    magic_items = dict(source=source(file, line=items_start + 1),
                       appliedTo='CREATING EPIC MAGIC ITEMS.txt', dispositions=dispositions)

    # ---------- epic monsters ----------
    monsters_start, monsters_stop = section(r'^Epic Monsters$', r'^3\.0 to 3\.5 Conversion$')
    monsters_block = text[monsters_start:monsters_stop]

    def subtype_block(label, first_line):
        text_joined, = [line for line in monsters_block if line.startswith(first_line)]
        creatures = text_joined.split('This includes ')[1].rstrip('.').split(', ')
        creatures = [c.removeprefix('and ').removeprefix('the ') for c in creatures]
        return dict(rule=label, text=text_joined, includes=creatures)

    cold = subtype_block('cold',
                         'Creatures with the cold subtype now have cold immunity')
    fire = subtype_block('fire',
                         'Creatures with the fire subtype now have fire immunity')
    dr_head, = (i for i, row in enumerate(text) if row == 'TABLE: OVERCOMING DAMAGE REDUCTION')
    dr_rows = []
    for i in range(dr_head + 2, len(text)):
        if not text[i].strip():
            break
        creature, alignments = text[i].split('\t')
        dr_rows.append(dict(creature=creature, alignments=alignments))
    epic_line, = [line for line in monsters_block if line.startswith('Creatures with damage reduction overcome')]
    epic_list = epic_line.split('damage reduction: ')[1].rstrip('.').split(', ')
    epic_list[-1] = epic_list[-1].replace(' and ', '')  # final "and winterwight"
    epic_list = [c.strip() for c in epic_list]
    magic_line, = [line for line in monsters_block if line.startswith('The hoary steed')]

    ruin_start, = (i for i, row in enumerate(text) if row == 'Ruin Swarm')
    ruin_block = text[ruin_start:monsters_stop]
    stat = dict(name='Ruin Swarm', sizeType=ruin_block[1],
                source=source(file, line=ruin_start + 1), combat=[])
    for line in ruin_block[2:]:
        if not line.strip():
            continue
        m = re.match(r'^([A-Za-z][\w /]+): (.+)$', line)
        if line == 'Combat':
            stat['combatHeading'] = True
        elif m and not line.startswith(('Blinding', 'Blindsense', 'Distraction',
                                        'Swarm Traits', 'Vermin Traits',
                                        'A ruin swarm has only one tactic')):
            stat[m[1]] = m[2]
        elif line.startswith('A ruin swarm has only one tactic'):
            stat['combat'].append(dict(name='tactic', text=line))
        else:
            m = re.match(r'^(\w[\w ]+) \((\w{2})\): (.+)$', line)
            if m:
                stat['combat'].append(dict(name=m[1], type=m[2], text=m[3]))
            else:
                stat['combat'].append(dict(text=line))
    epic_monsters = dict(
        source=source(file, line=monsters_start + 1),
        coldSubtype=cold, fireSubtype=fire,
        overcomingDamageReduction=dict(
            table=dict(name='OVERCOMING DAMAGE REDUCTION', rows=dr_rows,
                       sources=[source(file, line=dr_head + 1)]),
            naturalWeaponsRule=epic_line,
            epicTreated=epic_list,
            magicTreated=[dict(creature='hoary steed', text=magic_line)]),
        ruinSwarm=stat)

    # ---------- 3.0 to 3.5 conversions ----------
    conv_start, = (i for i, row in enumerate(text) if row == 'TABLE: 3.0 TO 3.5 SKILL CONVERSIONS')
    def conv_rows(head):
        h, = (i for i, row in enumerate(text) if row == head)
        rows = []
        for i in range(h + 2, len(text)):
            if not text[i].strip() or text[i].startswith('TABLE:'):
                break
            cells = text[i].split('\t')
            cells += [''] * (4 - len(cells))
            rows.append(dict(zip(('oldName', 'newName', 'foldedInto', 'notes'), cells[:4])))
        return rows
    conversions = dict(
        source=source(file, line=conv_start + 1),
        skills=conv_rows('TABLE: 3.0 TO 3.5 SKILL CONVERSIONS'),
        feats=conv_rows('TABLE: 3.0 TO 3.5 FEAT CONVERSIONS'))

    return dict(prestigeProgressionsById=progressions, epicSkills=epic_skills,
                epicFeats=epic_feats, magicItems=magic_items,
                epicMonsters=epic_monsters, conversion30to35=conversions)


def slug_name(text):
    import re as _re
    return _re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
