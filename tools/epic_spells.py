"""Epic spell descriptions: printed entries, development arithmetic, gates.

EPIC SPELL DESCRIPTIONS.txt presents each epic spell in the Player's Handbook
spell format plus two entries: Spellcraft DC (the check required to cast) and
To Develop (the gold, time, and XP spent to develop the spell, then the seeds
and factors used). This module types each entry verbatim and implements only
what the printed prose states: the casting check with its school adjustments,
the development gate ("you develop the spell if you have access to all the
seeds"), and the life/heal seed Knowledge gate. The seeds-and-factors
breakdown is recorded item by item, markers included, so its arithmetic can be
audited against the printed Spellcraft DC; nothing beyond the printed text is
invented.

Composition semantics, verified against the printed examples: each additive
marker adds its signed value to the running total in printed order and each
"xN DC" marker multiplies the running total at that point; mitigating factors
are negative markers and follow the same rule.
"""
import math
import re

FILE = 'EPIC SPELL DESCRIPTIONS.txt'
SEED_FILE = 'SEED DESCRIPTIONS.txt'

SCHOOLS = ('Evocation', 'Abjuration', 'Conjuration', 'Necromancy',
           'Enchantment', 'Divination', 'Illusion', 'Transmutation')
_SCHOOL_NAME = '|'.join(SCHOOLS)
_GROUP = r'(?: \([A-Za-z, ]+\)| \[[^]]+\])*'
SCHOOL = (r'(?:' + _SCHOOL_NAME + r')' + _GROUP +
          r'(?:, (?:' + _SCHOOL_NAME + r')' + _GROUP + r')*')
SCHOOL_RE = re.compile('^' + SCHOOL + '$')

FIELD_RE = re.compile(r'^(Spellcraft DC|Components|Casting Time|Range|Area|Target|Effect|'
                      r'Duration|Saving Throw|Spell Resistance|To Develop|XP Cost): (.*)$')
RESOURCES_RE = re.compile(r'^([\d,]+) gp; ([\d,]+) days?; ([\d,]+) XP\.')
GROUP_RE = re.compile(r'^(Mitigating factors?|Factors?|Seeds?): ')
SEED_MARKER_RE = re.compile(r'\(DC ([+\-\u2013]?\d[\d,]*)\)')
# Printed marker forms: "(+20 DC)", "(–12 DC)", "(x5 DC)", "(ad hoc +21 DC)",
# and the inverted "(DC +38)" (Summon Behemoth).
DC_MARKER_RE = re.compile(
    r'\((ad hoc )?(?:(x)(\d+) DC|([+\-\u2013])(\d[\d,]*) DC|DC ([+\-\u2013]?)(\d[\d,]*))\)')
ANY_MARKER_RE = re.compile(
    r'\((?:ad hoc )?(?:x\d+|[+\-\u2013]\d[\d,]* DC|DC [+\-\u2013]?\d[\d,]*)\)')
XP_COST_RE = re.compile(r'^([\d,]+) XP(?: \(per caster\))?\.$')
INTRO_SPELLCRAFT = ('When casting an epic spell, you gain a +5 bonus on your '
                    'Spellcraft check of the base seed of the epic spell is from your arcane '
                    'school speciality or primary psionic discipline. Your take a \u201315 penalty '
                    'if the epic spell seed is from your prohibited arcane school.')
INTRO_DEVELOP = ('If you expend the resources, you develop the spell if you have access to '
                 'all the seeds. Spells containing the life or heal seed only available to '
                 'those with 24 or more ranks in Knowledge (religion) or Knowledge (nature).')
SEED_INTRO = ('An additional line, Spellcraft DC, indicates the base DC of the Spellcraft '
              'check required to cast an epic spell with this seed.')
LIFE_HEAL_SEEDS = ('life', 'heal')


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def _number(text):
    return int(text.replace(',', ''))


def _school_records(raw):
    """Parse a school line into per-school records; the raw stays verbatim."""
    if not SCHOOL_RE.match(raw):
        raise ValueError(f'Unparsed school line: {raw!r}')
    # Split "Necromancy (Death, Evil), Illusion (Figment)" at depth-0 commas.
    chunks, depth, current = [], 0, []
    for char in raw:
        if char in '([':
            depth += 1
        elif char in ')]':
            depth -= 1
        if depth == 0 and char == ',':
            chunks.append(''.join(current))
            current = []
            continue
        current.append(char)
    chunks.append(''.join(current))
    records = []
    for chunk in chunks:
        chunk = chunk.strip()
        name = re.match(r'[A-Z][a-z]+', chunk).group(0)
        subs = []
        descriptors = []
        for group in re.findall(r'\(([^)]+)\)|\[([^]]+)\]', chunk):
            inner, bracket = group
            if bracket:
                descriptors.extend(part.strip() for part in bracket.split(','))
            elif inner and name:
                subs.extend(part.strip() for part in inner.split(','))
        record = {'name': name}
        if subs:
            record['subschools'] = subs
        if descriptors:
            record['descriptors'] = descriptors
        records.append(record)
    return records


def _items(segment):
    """Split a factor group into printed items on ', ' and '; ' separators.

    A separator splits items only when the piece before it already carries a
    DC marker: printed items can contain internal separators ("change area to
    10-ft. radius, 30-ft. high cylinder (+2 DC)") and parenthetical commas
    ("deals 10d6 each of acid, cold, electricity, and fire"), while each item
    ends at its marker.
    """
    items, current = [], []
    index = 0
    while index < len(segment):
        if segment.startswith(', ', index) or segment.startswith('; ', index):
            piece = ''.join(current)
            if ANY_MARKER_RE.search(piece):
                items.append(piece)
                current = []
                index += 2
                continue
        current.append(segment[index])
        if segment[index] == '(':
            depth = 1
            index += 1
            while index < len(segment) and depth:
                current.append(segment[index])
                if segment[index] == '(':
                    depth += 1
                elif segment[index] == ')':
                    depth -= 1
                index += 1
            continue
        index += 1
    if current:
        items.append(''.join(current))
    return [item for item in items if item]


def _seed_items(segment):
    seeds = []
    for item in _items(segment):
        markers = SEED_MARKER_RE.findall(item)
        if not markers:
            raise ValueError(f'Seed without DC marker: {item!r}')
        name = SEED_MARKER_RE.split(item, 1)[0].split('(', 1)[0].strip()
        values = [int(value.replace(',', '').replace('\u2013', '-')) for value in markers]
        seeds.append(dict(name=name, text=item, dc=values[0], extraMarkers=values[1:]))
    return seeds


def _factor_items(segment):
    factors = []
    for item in _items(segment):
        adjustments = []
        for match in DC_MARKER_RE.finditer(item):
            ad_hoc, multiply, multiplier, sign, digits, inv_sign, inv_digits = match.groups()
            if multiply:
                adjustments.append({'operation': 'multiply', 'value': int(multiplier),
                                    'adHoc': False})
            else:
                signed = (sign + digits) if digits else ((inv_sign or '+') + inv_digits)
                value = int(signed.replace(',', '').replace('\u2013', '-'))
                adjustments.append({'operation': 'add', 'value': value,
                                    'adHoc': bool(ad_hoc)})
        if not adjustments:
            raise ValueError(f'Factor without DC marker: {item!r}')
        factors.append(dict(text=item, adjustments=adjustments))
    return factors


def _to_develop(line_no, line):
    """Parse the one printed To Develop line: resources then seeds and factors."""
    body = line[len('To Develop: '):]
    resources = RESOURCES_RE.match(body)
    if not resources:
        raise ValueError(f'Unparsed To Develop resources: {line!r}')
    rest = body[resources.end():]
    groups = {'seeds': [], 'factors': [], 'mitigatingFactors': []}
    while rest:
        rest = rest[1:] if rest.startswith(' ') else rest
        label = GROUP_RE.match(rest)
        if not label:
            if rest == '.':
                break
            raise ValueError(f'To Develop residue: {rest!r}')
        label_text = label.group(1)
        key = ('mitigatingFactors' if label_text.startswith('Mitigating')
               else 'seeds' if label_text.startswith('Seed') else 'factors')
        segment = rest[label.end():]
        stop = len(segment)
        for marker in ANY_MARKER_RE.finditer(segment):
            dot = segment.find('. ', marker.end())
            while dot != -1:
                after = segment[dot + 2:]
                if not after.strip() or GROUP_RE.match(after):
                    stop = dot
                    break
                dot = segment.find('. ', dot + 1)
            if stop != len(segment):
                break
        chunk = segment[:stop].rstrip()
        chunk = chunk[:-1] if chunk.endswith('.') else chunk
        if key == 'seeds':
            groups[key].extend(_seed_items(chunk))
        else:
            groups[key].extend(_factor_items(chunk))
        rest = segment[stop:]
        rest = rest[1:] if rest.startswith('.') else rest
    return dict(raw=line, gold=_number(resources.group(1)), days=_number(resources.group(2)),
                xp=_number(resources.group(3)), **groups)


def compose_dc(record):
    """Compose the printed Spellcraft DC from its markers, in printed order.

    Returns (total, steps) where each step records the running total after the
    marker is applied, so mismatches can be shown item by item.
    """
    total = sum(seed['dc'] for seed in record['toDevelop']['seeds'])
    extra = sum(value for seed in record['toDevelop']['seeds'] for value in seed['extraMarkers'])
    total += extra
    steps = [{'item': 'seeds', 'operation': 'add', 'value': total, 'running': total}]
    for group in ('factors', 'mitigatingFactors'):
        for factor in record['toDevelop'][group]:
            for adjustment in factor['adjustments']:
                if adjustment['operation'] == 'multiply':
                    total *= adjustment['value']
                else:
                    total += adjustment['value']
                steps.append({'item': factor['text'], 'operation': adjustment['operation'],
                              'value': adjustment['value'], 'running': total})
    return total, steps


def effective_dc(record, *, base_seed_specialty=False, base_seed_prohibited=False):
    """The Spellcraft check to cast: the printed DC plus the printed school rules."""
    if base_seed_specialty and base_seed_prohibited:
        raise ValueError('One base seed cannot be both specialty and prohibited')
    dc = record['spellcraftDc']
    if base_seed_specialty:
        dc += 5
    if base_seed_prohibited:
        dc -= 15
    return dc


def development_gate(record, *, knowledge_religion_ranks=0, knowledge_nature_ranks=0):
    """Enforce the printed development gates; returns the printed resources."""
    names = [seed['name'] for seed in record['toDevelop']['seeds']]
    if any(name in LIFE_HEAL_SEEDS for name in names):
        if max(knowledge_religion_ranks, knowledge_nature_ranks) < 24:
            raise ValueError('Life or heal seed requires 24 or more ranks in '
                             'Knowledge (religion) or Knowledge (nature)')
    return {key: record['toDevelop'][key] for key in ('gold', 'days', 'xp')}


def catalog(lines, source):
    """Type every printed epic spell; returns (epicSpells, rules)."""
    text = lines(FILE)
    entries = []
    for index, line in enumerate(text):
        if not line.startswith('Spellcraft DC: '):
            continue
        if index >= 2 and SCHOOL_RE.match(text[index - 1] or ''):
            entries.append(index - 2)
    intro_dc = next(i for i, line in enumerate(text, 1) if line.startswith('Spellcraft DC: '))
    intro_dev = next(i for i, line in enumerate(text, 1) if line.startswith('To Develop: '))

    spells = []
    for position, start in enumerate(entries):
        end = entries[position + 1] if position + 1 < len(entries) else len(text)
        name_line = text[start]
        record = {
            'id': _slug(name_line.removesuffix(' (Ritual)')),
            'name': name_line,
            'ritual': name_line.endswith(' (Ritual)'),
            'schoolFull': text[start + 1],
            'schools': _school_records(text[start + 1]),
            'file': FILE,
            'source': source(FILE, line=start + 1),
        }
        paragraphs = []
        paragraph = []
        field_lines = []
        for line in text[start + 2:end]:
            field = FIELD_RE.match(line)
            if field:
                label, value = field.groups()
                if label == 'Spellcraft DC':
                    record['spellcraftDc'] = _number(value)
                elif label == 'Components':
                    codes = [] if value == 'None' else value.replace(',', ' ').split()
                    record['components'] = {'raw': value, 'codes': codes,
                                            'ritual': 'Ritual' in codes, 'xp': 'XP' in codes}
                elif label == 'To Develop':
                    record['toDevelop'] = _to_develop(start + 1, line)
                elif label == 'XP Cost':
                    cost = XP_COST_RE.match(value)
                    if not cost:
                        raise ValueError(f'Unparsed XP Cost: {line!r}')
                    record['xpCost'] = {'raw': value, 'xp': _number(cost.group(1)),
                                        'perCaster': 'per caster' in value}
                else:
                    key = {'Casting Time': 'castingTime', 'Range': 'range', 'Area': 'area',
                           'Target': 'target', 'Effect': 'effect', 'Duration': 'duration',
                           'Saving Throw': 'savingThrow', 'Spell Resistance': 'spellResistance'}[label]
                    record[key] = {'raw': value}
                field_lines.append(line)
                continue
            if not line.strip():
                if paragraph:
                    paragraphs.append(' '.join(paragraph))
                    paragraph = []
                continue
            paragraph.append(line)
        if paragraph:
            paragraphs.append(' '.join(paragraph))
        record['longDescription'] = '\n'.join(paragraphs)
        if 'spellcraftDc' not in record or 'toDevelop' not in record:
            raise ValueError(f'Entry missing Spellcraft DC or To Develop: {name_line!r}')
        composed, _ = compose_dc(record)
        record['developmentDc'] = composed
        spells.append(record)

    rules = [
        dict(id='epic-spellcraft-casting-check', name='Epic Spellcraft Casting Check',
             category='epic-magic', status='structured',
             source=source(FILE, line=intro_dc),
             mechanic=dict(kind='epic-spellcraft-check', baseDc='printed Spellcraft DC per spell',
                           adjustments=[dict(when='base seed is from the caster\'s arcane school '
                                                  'specialty or primary psionic discipline', delta=5),
                                        dict(when='base seed is from the caster\'s prohibited arcane '
                                                  'school', delta=-15)],
                           prose=INTRO_SPELLCRAFT)),
        dict(id='epic-spell-development-gate', name='Epic Spell Development',
             category='epic-magic', status='structured',
             source=source(FILE, line=intro_dev),
             mechanic=dict(kind='epic-spell-development',
                           requirements=['expend the printed gold, time, and experience points',
                                         'access to all the seeds'],
                           lifeHealKnowledge=dict(seeds=list(LIFE_HEAL_SEEDS), minimumRanks=24,
                                                  anyOf=['Knowledge (religion)', 'Knowledge (nature)']),
                           prose=INTRO_DEVELOP)),
    ]
    return spells, rules


# --- SEED DESCRIPTIONS.txt -------------------------------------------------

SEED_FIELD_RE = re.compile(r'^(Spellcraft DC|Components|Casting Time|Range|Area|Target or Effect|'
                           r'Target|Effect|Duration|Saving Throw|Spell Resistance): (.*)$')
SEED_KEY = {'Casting Time': 'castingTime', 'Range': 'range', 'Area': 'area', 'Target': 'target',
            'Target or Effect': 'targetOrEffect', 'Effect': 'effect', 'Duration': 'duration',
            'Saving Throw': 'savingThrow', 'Spell Resistance': 'spellResistance'}


def seed_catalog(lines, source):
    """Type every printed seed; returns (epicSeeds, rules)."""
    text = lines(SEED_FILE)
    entries = [index for index, line in enumerate(text) if line.startswith('SEED: ')]
    intro_line = next(i for i, line in enumerate(text, 1) if SEED_INTRO in line)
    seeds = []
    for position, start in enumerate(entries):
        end = entries[position + 1] if position + 1 < len(entries) else len(text)
        title = text[start]
        name = title[len('SEED: '):]
        record = {
            'id': _slug(name),
            'name': name,
            'title': title,
            'schoolFull': text[start + 1],
            'schools': _school_records(text[start + 1]),
            'file': SEED_FILE,
            'source': source(SEED_FILE, line=start + 1),
        }
        paragraphs, paragraph = [], []
        for line in text[start + 2:end]:
            field = SEED_FIELD_RE.match(line)
            if field:
                label, value = field.groups()
                if label == 'Spellcraft DC':
                    qualified = re.match(r'([\d,]+)( .+)?$', value)
                    if not qualified:
                        raise ValueError(f'Unparsed Spellcraft DC: {line!r}')
                    record['spellcraftDc'] = _number(qualified.group(1))
                    if qualified.group(2):
                        record['spellcraftDcRaw'] = value
                elif label == 'Components':
                    codes = [] if value == 'None' else value.replace(',', ' ').split()
                    record['components'] = {'raw': value, 'codes': codes,
                                            'ritual': 'Ritual' in codes, 'xp': 'XP' in codes}
                else:
                    record[SEED_KEY[label]] = {'raw': value}
                continue
            if not line.strip():
                if paragraph:
                    paragraphs.append(' '.join(paragraph))
                    paragraph = []
                continue
            paragraph.append(line)
        if paragraph:
            paragraphs.append(' '.join(paragraph))
        record['longDescription'] = '\n'.join(paragraphs)
        if 'spellcraftDc' not in record:
            raise ValueError(f'Seed missing Spellcraft DC: {title!r}')
        seeds.append(record)
    rules = [dict(id='epic-seed-base-dc', name='Epic Seed Base DC', category='epic-magic',
                  status='structured', source=source(SEED_FILE, line=intro_line),
                  mechanic=dict(kind='epic-seed-base-dc',
                                prose=SEED_INTRO,
                                note='Each seed record carries its printed base DC; epic spell '
                                     'To Develop markers cite it as "Seed: name (DC n)".'))]
    return seeds, rules


def seed_marker_deltas(spell_records, seed_records):
    """Compare every printed seed marker against the seed's printed base DC.

    Returns {spell_id: [(seed_name, marker_dc, base_dc, line_text), ...]} for
    markers whose DC differs from the cited seed's base DC (empty entry dropped).
    """
    by_id = {seed['id']: seed for seed in seed_records}
    deltas = {}
    for spell in spell_records:
        findings = []
        for seed in spell['toDevelop']['seeds']:
            record = by_id.get(_slug(seed['name']))
            if record is None:
                findings.append((seed['name'], seed['dc'], None, seed['text']))
                continue
            values = [seed['dc']]
            for value in values:
                if value != record['spellcraftDc']:
                    findings.append((seed['name'], value, record['spellcraftDc'], seed['text']))
        if findings:
            deltas[spell['id']] = findings
    return deltas
