"""Parser for the transcribed Monster Manual volumes (MONSTER MANUAL A/B.txt).

The bestiary files' transcription convention differs from the creature files
statblock_file.py serves: stat blocks are **inline prose** — the size/type
descriptor runs into `Hit Dice:` on one wrapped paragraph and the twenty stat
fields follow as ` Label: value` sentences rather than tab-separated lines —
and grouped variants (the Animated Object sizes, the Arrowhawk age steps, the
Barghest and Basilisk pairs) are **multi-column tables**: `Label:\tvalue` rows
carrying one column per variant, with the variant names and type lines in
header rows above them. Prose-only entries — the trait families (ANGEL,
ARCHON), the companion prose of a table variant (GREATER BARGHEST, ABYSSAL
GREATER BASILISK), the society and template sections (BEHOLDER SOCIETY,
CREATING A CELESTIAL CREATURE) — record as family-kind records so nothing in
the transcription is dropped; their non-stat tables stay verbatim prose.

Field parsing reuses statblock_fields where the shapes match (size_type,
abilities, hit_dice, saves, speeds, space_reach); the armor-class and
base-attack parsers here extend the corpus ones to read the negative figures
the bestiary prints with en dashes (the Colossal animated object's
'touch –1', the cockatrice's '+5/–1'). Everything fails closed: a block
missing a required label raises, and a field whose typed parse the
transcription defeats (the animated objects' doubled Space/Reach notes) stays
verbatim on the record, flagged in `anomalies` — recorded, never silently
rewritten. Volume B's transcription quirks are typed where they yield, never
rewritten: a stat label run into the previous word (the choker's
'StealthyEnvironment:') is adopted when it occurs exactly once; an Armor
Class missing the comma before 'touch' ('…+9 natural) touch 8') and the
beholder's 'touch11' still type; a Level Adjustment of '—' or a plain '-'
records None, and a cohort note ('+2 (cohort)') types from its leading
figure; the barghest's type row arrives without its leading tab and still
types its columns.
"""
import re

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

FILE_NAME = 'MONSTER MANUAL A.txt'

# The bestiary block's twenty stat fields — statblock_fields' twenty-two
# minus Size/Type, which runs into the descriptor ahead of `Hit Dice:`.
FIELD_LABELS = tuple(label for label in statblock_fields.REQUIRED_LABELS
                     if label != 'Size/Type')
_LABEL_LINE = re.compile(r'^(%s):\s*\t' % '|'.join(FIELD_LABELS))
_LABEL_SCAN = re.compile(r'(?<![A-Za-z])(%s):' % '|'.join(FIELD_LABELS))
_CAPS_TITLE = re.compile(r"^[A-Z][A-Z '()0-9,-]*$")
_HEADER_EXCLUDED = re.compile(r'^(COMBAT|FEATURES|TRAITS)$')
_TYPE_ROW = re.compile(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal) ')
_COMBAT_LINE = ('COMBAT', 'Combat')
# A mindless entry (Int —) prints no Skills or Feats lines; the transcription
# preserves the omission (the assassin vine).
_OPTIONAL_LABELS = ('Skills', 'Feats')
# A Level Adjustment of no value prints as an em dash, an en dash, or a plain
# hyphen depending on the entry (the gauth's 'Level Adjustment: -').
_DASH_NONE = ('—', '–', '-')
_AC = re.compile(r'^([-–]?\d+) \((.+)\),? ?touch ?([-–]?\d+), flat-footed ?([-–]?\d+)$')
_BAB = re.compile(r'^([+–-]?\d+|[—–])(?:/([+–-]?\d+|[—–]))?$')


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', re.sub(r'\s+', ' ', text).strip().lower()).strip('-')


def _signed(text):
    """'+1' / '2' / '–1' — the corpus prints minus signs as dashes."""
    value = text.strip().replace('–', '-').replace('—', '-')
    if value == '-':
        return None
    return int(value)


def _title_case(heading):
    return ' '.join(part.capitalize() for part in heading.split(' '))


def _split_prose_combat(prose_lines):
    """The entry's prose split at its COMBAT heading (either casing)."""
    for index, line in enumerate(prose_lines):
        if line in _COMBAT_LINE:
            return ('\n'.join(prose_lines[:index]).strip(),
                    '\n'.join(prose_lines[index + 1:]).strip())
    return '\n'.join(prose_lines).strip(), ''


def _entries(text):
    """Split the file into (heading, heading_line, body_lines) entries.

    Entry headings are the all-caps lines that are not the file title, not
    the COMBAT/FEATURES/TRAITS headers, and not the character-rules sidebars
    ('AZERS AS CHARACTERS') — those stay verbatim inside their entry's prose.
    """
    title = text[0].strip()
    headings = []
    for index, line in enumerate(text, 1):
        if not _CAPS_TITLE.fullmatch(line) or _HEADER_EXCLUDED.fullmatch(line):
            continue
        if line.strip() == title or line.endswith('AS CHARACTERS'):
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
    A required label run into the previous word (the choker's
    'StealthyEnvironment:') defeats the word-boundary scan; it is adopted
    when it occurs exactly once, and refused as ambiguous otherwise.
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


def _typed(record, values, anomalies):
    """The typed fields over one entry's verbatim stat values."""
    count, sides, bonus, hit_points, fractional = statblock_fields.hit_dice(values['Hit Dice'])
    record.update(hitDice=dict(count=count, sides=sides, bonus=bonus,
                               hitPoints=hit_points, fractional=fractional),
                  hitPoints=hit_points,
                  initiative=_signed(values['Initiative']),
                  speeds=statblock_fields.speeds(values['Speed']),
                  saves=statblock_fields.saves(values['Saves']),
                  abilityScores=statblock_fields.abilities(values['Abilities']))
    ac_match = _AC.match(values['Armor Class'].replace('–', '-'))
    if ac_match:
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
    record['challengeRating'] = 0.5 if rating == '1/2' else int(rating)
    adjustment = values['Level Adjustment'].strip()
    leading = re.match(r'^[+–-]?\d+', adjustment)
    if leading is not None:
        record['levelAdjustment'] = _signed(leading.group(0))
    else:
        if adjustment not in _DASH_NONE:
            anomalies.append('levelAdjustment')
        record['levelAdjustment'] = None
    if anomalies:
        record['anomalies'] = anomalies


def _prose_record(heading, entry_line, body, file_name):
    start, end, block = _prose_block(body)
    values, descriptor_end = _split_fields(block, heading)
    size, type_word, subtypes = statblock_fields.size_type(block[:descriptor_end].strip())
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
    _typed(record, values, [])
    description, combat = _split_prose_combat(
        [line for line in body[end:] if line.strip()])
    record['descriptionText'] = description
    record['combatText'] = combat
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
            # The barghest's type row arrives without its leading tab.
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
            record.update(sizeId=size, typeId=type_word, subtypes=subtypes)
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
    """The prose around the tables: skip tab-led rows, field rows, untabbed
    type rows, and the mixed-case table title directly above a header row."""
    prose = []
    for offset, line in enumerate(body):
        if not line.strip() or line.startswith('\t') or _LABEL_LINE.match(line):
            continue
        if '\t' in line and all(_TYPE_ROW.match(cell) for cell in line.split('\t')):
            continue  # the barghest's untabbed type row
        next_content = next((candidate for candidate in body[offset + 1:]
                             if candidate.strip()), '')
        if next_content.startswith('\t'):
            continue  # the single-column variant's title line
        prose.append(line)
    return _split_prose_combat(prose)


def catalog(lines, file_name):
    """Parse one bestiary volume into (families, creatures) by id."""
    text = [line.rstrip(' \r\n') for line in lines(file_name)]
    creatures, families = {}, {}
    for heading, entry_line, body in _entries(text):
        if _field_rows(body):
            records = _table_records(heading, entry_line, body, file_name)
            description, combat = _table_prose(body)
            for record in records:
                if record['id'] in creatures:
                    raise ValueError(f'Duplicate bestiary record: {record["id"]}')
                record['descriptionText'] = description
                record['combatText'] = combat
                creatures[record['id']] = record
        elif _prose_block(body) is not None:
            record = _prose_record(heading, entry_line, body, file_name)
            if record['id'] in creatures:
                raise ValueError(f'Duplicate bestiary record: {record["id"]}')
            creatures[record['id']] = record
        else:
            description, combat = _split_prose_combat(
                [line for line in body if line.strip()])
            families[_slug(heading)] = dict(
                id=_slug(heading), name=_title_case(heading), kind='family',
                descriptionText=description, combatText=combat,
                source={'file': file_name, 'line': entry_line})
    return families, creatures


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
    """Every bestiary record, in name order."""
    catalogues = core['companions']['monstersById']
    return [dict(catalogues[monster_id]) for monster_id in sorted(catalogues)]
