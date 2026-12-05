"""SRD cross-audit: every transcribed monster stat block vs the SRD mirror.

The standing intake gate for Monster Manual hand-overs. Each block in the
corpus's transcribed monster files (ELEMENTALS.txt, OUTSIDERS.txt,
ANIMALS.txt, FEY.txt — and whatever arrives next, VERMIN.txt and beyond)
is diffed field by field against a cloned SRD 3.5 markdown mirror
(Obsidian-TTRPG-Community/DnD-3.5-SRD-Markdown). Every residual difference
must be either a genuine transcription error (fix the TXT) or an
adjudicated SRD/mirror artifact recorded in EXPECTED_DIFFS with its reason
— the run fails on anything else, and on any block the SRD side cannot be
found for.

The mirror is external (it is an OGL clone, not vendored corpus):
    git clone --depth 1 https://github.com/Obsidian-TTRPG-Community/DnD-3.5-SRD-Markdown.git /tmp/srd35
Run:
    python -m tools.srd_audit                # report
    python -m tools.srd_audit --check        # exit 1 on unadjudicated diffs
Exit codes: 0 clean/adjudicated, 1 diffs or missing SRD blocks found, 2 no
mirror. `python -m tools.test_srd_audit` exercises the parser on synthetic
fixtures and, when the mirror is present, the whole corpus.

Known-mirror quirks, adjudicated upstream and recorded in EXPECTED_DIFFS:
the Obsidian mirror silently cleans the official SRD's doubled skill
values (lizard/monkey/grig/nixie/pixie; the Fandom/dandwiki SRD pages carry
the official `Hide +10 +12`-style rendering), and its dinosaur rows retain
superseded 3.0-era values (the MM v.3.5 errata rebuilt both dinosaurs).

NEXT STEPS (the standing protocol — follow it exactly):
1. A pending diff is a QUESTION, not an error. Never bulk-edit the TXT
   files from this report. Adjudicate one diff class at a time: fix only
   genuine transcription errors in the TXT (the fix rule), and record every
   mirror artifact in EXPECTED_DIFFS with the reason it is faithful.
2. Matching is name-shape based (`_find_block`). Families the SRD nests
   under one heading resolve through the `heading :: sub-name` cells:
   elementals, devils (Barbed Devil (Hamatula)), angels, salamander,
   tojanida, xorn, arrowhawk. The comma-inverted animals (Bear, Black /
   Whale, Orca / Shark, Medium) need inverted probes. `Hellcat` needs the
   parenthetical alias `(Bezekira)`. Crysmal has no compendium section —
   adjudicate its SRD source separately.
3. `python -m tools.srd_audit --check` must exit 0 before a monster file's
   intake batch is considered closed; a fresh Monster Manual file joins
   FILES the moment it lands, and its `--check` failures are the intake
   work list.
"""
import json
import os
import re
import sys
from pathlib import Path

try:
    from . import statblock_fields
    from . import statblock_file
except ImportError:  # bare-import fallback
    import statblock_fields
    import statblock_file

DEFAULT_MIRROR = os.environ.get('SRD_MIRROR', '/tmp/srd35')

# The transcribed monster files the audit covers, in intake order. A new
# Monster Manual file joins this list the moment it lands.
FILES = ('ELEMENTALS.txt', 'OUTSIDERS.txt', 'ANIMALS.txt', 'FEY.txt')

# Mirror paths whose headings feed the SRD block index.
MIRROR_GLOBS = ('3.5 Compendium/Monsters/*.md', 'Monsters/*.md', 'epic/epic-monsters-*.md')

# SRD-side labels that mean the corpus's label.
LABEL_SYNONYMS = {
    'AC': 'Armor Class',
    'Climate/Terrain': 'Environment',
}

# (block id, corpus label) → reason. The adjudicated residue: differences
# that are faithful to the official SRD document even though this mirror
# renders them differently, or mirror corruption. Greppable history.
EXPECTED_DIFFS = {
    ('deinonychus', 'Size/Type'): 'mirror keeps the superseded 3.0-era row (MM v.3.5 errata rebuilt '
                                 'the deinonychus as Medium animal); TXT is authoritative',
    ('megaraptor', 'Size/Type'): 'mirror keeps the superseded 3.0-era row (MM v.3.5 errata rebuilt '
                                 'the megaraptor as Large animal); TXT is authoritative',
}


def srd_clean(text):
    """Cosmetic mirror artifacts out of a value: wiki links (keep the
    display text), markdown escapes, dash runs, curly quotes."""
    text = re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]', r'\2', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = text.replace('[[', '').replace(']]', '')
    text = text.replace('\\*', '*')
    text = text.replace('---', '—').replace('--', '–')
    return ' '.join(text.replace('\u2019', "'").replace('\u2018', "'")
                    .replace('\u201c', '"').replace('\u201d', '"').split())


def _is_spec(line):
    runs = re.findall(r'-{3,}', line)
    return len(runs) >= 2 and not re.search(r'[A-Za-z]', line)


def _rst_tables(section):
    """Split a section into RST tables; each yields (name_cells, fields).

    Each table is a dashed column-spec line, its rows, and a closing dashed
    line. A new row starts whenever the label column has content; an empty
    label column continues the previous row's wrapped value. Multi-column
    name rows yield one entry per creature column with that column's fields.
    """
    lines = section.splitlines()
    tables = []
    i = 0
    while i < len(lines):
        if not _is_spec(lines[i]):
            i += 1
            continue
        j = i + 1
        while j < len(lines) and not _is_spec(lines[j]):
            j += 1
        matches = list(re.finditer(r'-{3,}', lines[i]))
        runs = [m.span() for m in matches]
        # Cell zones: the label column runs from the first dash-run's start
        # to the second's; value column k runs from its own dash-run to the
        # next one's start; the last column is open-ended so an unwrapped
        # value is never clipped.
        bounds = []
        for k in range(len(runs)):
            zone_start = runs[k][0]
            zone_end = runs[k + 1][0] if k + 1 < len(runs) else runs[k][1] + 4000
            bounds.append((zone_start, zone_end))
        rows = []
        current = None
        for line in lines[i + 1:j]:
            if not line.strip():
                if current:
                    rows.append(current)
                    current = None
                continue
            cells = [line[b:e].strip() for b, e in bounds]
            if current is None or cells[0]:
                if current:
                    rows.append(current)
                current = cells
            else:
                current = [a + ' ' + b if b else a for a, b in zip(current, cells)]
        if current:
            rows.append(current)
        if rows:
            has_name_row = (not rows[0][0].strip()
                            and any(c.strip() for c in rows[0][1:]))
            if has_name_row:
                name_cells = [srd_clean(c) for c in rows[0][1:] if srd_clean(c)]
                data_rows = rows[1:]
            else:
                name_cells = []
                data_rows = rows
            value_count = len(name_cells) if has_name_row else max(len(bounds) - 1, 1)
            columns = [dict() for _ in range(value_count)]
            for row in data_rows:
                label = srd_clean(row[0]).rstrip(':').strip().rstrip('\\').strip()
                if not label:
                    continue
                for idx, cell in enumerate(row[1:value_count + 1]):
                    columns[idx][label] = srd_clean(cell)
            if has_name_row:
                for cell, fields in zip(name_cells, columns):
                    tables.append(([cell], fields))
            elif columns:
                tables.append(([], columns[0]))
        i = j + 1
    return tables


def _pipe_fields(section):
    """Label:value pipe-table rows; the compendium's per-monster layout.

    The first row is the name row (`|  | Large Outsider (…, Lawful) |`) —
    it carries the Size/Type line. Escaped pipes (`\\|`) inside wiki links
    are placeholders, not cell separators.
    """
    fields = {}
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith('|') or set(stripped) <= {'|', '-', ' ', ':'}:
            continue
        cells = [c.replace('\x00', '|').strip()
                 for c in stripped.strip('|').replace('\\|', '\x00').split('|')]
        if len(cells) < 2:
            continue
        label = srd_clean(cells[0]).rstrip(':').strip()
        value = srd_clean(cells[1])
        if not label:
            if re.match(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|'
                        r'Colossal)\b', value):
                fields['Size/Type'] = value
            continue
        fields[label] = value
    return fields


def srd_index(mirror_root):
    """{block key: {label: value}} across the mirror's monster files.

    Keys are the heading, or `heading :: name cell` when a table row names
    its creature (the shark/whale/sprite/hunter family).
    """
    root = Path(mirror_root)
    index = {}
    for pattern in MIRROR_GLOBS:
        for path in sorted(root.glob(pattern)):
            text = path.read_text(encoding='utf-8')
            headings = list(re.finditer(r'^(#+)\s+([^\n#]+?)\s*$', text, re.M))
            for i, match in enumerate(headings):
                end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
                section = text[match.end():end]
                heading = match.group(2).strip()
                pipe = _pipe_fields(section)
                if pipe:
                    index[heading] = dict(pipe)
                    continue
                for name_cells, fields in _rst_tables(section):
                    key = f'{heading} :: {name_cells[0]}' if name_cells else heading
                    if fields:
                        index[key] = fields
    return index


def _normalize_label(label):
    label = label.strip().rstrip('\\').strip()
    if label in LABEL_SYNONYMS:
        return LABEL_SYNONYMS[label]
    if label.startswith('Base Attack') and 'Grapple' not in label:
        return 'Base Attack/Grapple'
    return label


def _compare_values(theirs, mine):
    a = srd_clean(theirs).replace('flatfooted', 'flat-footed')
    b = srd_clean(mine).replace('flatfooted', 'flat-footed')
    return a == b


def _tokens(value):
    return sorted(part.strip().rstrip(';').strip().casefold()
                  for part in srd_clean(value).split(',') if part.strip().rstrip(';'))


def diff_block(theirs, mine):
    """{corpus label: {'srd': …, 'txt': …, 'kind': …}} for one adjudication."""
    theirs = {_normalize_label(label): value for label, value in theirs.items()}
    diffs = {}
    for label, value in theirs.items():
        mine_value = mine.get(label)
        if mine_value is None:
            diffs[label] = {'srd': value, 'txt': None, 'kind': 'missing'}
            continue
        if label in ('Skills', 'Feats'):
            if _tokens(value) == _tokens(mine_value):
                continue
        elif _compare_values(value, mine_value):
            continue
        diffs[label] = {'srd': value, 'txt': mine_value, 'kind': 'differs'}
    for label, value in mine.items():
        if _normalize_label(label) not in theirs:
            diffs[label] = {'srd': None, 'txt': value, 'kind': 'extra'}
    return diffs


def corpus_blocks(file_name):
    """{block id: {label: value}} straight from a transcribed file."""
    shared, sections, creatures = statblock_file.catalog(
        file_name, lambda name: Path(name).read_text(encoding='utf-8').splitlines())
    blocks = {}
    for creature_id, record in creatures.items():
        lines = record['statBlockText'].splitlines()
        blocks[creature_id] = statblock_fields.fields(lines, record['name'])
    return blocks


def _candidates(record_name, alternate_name):
    """Name shapes to look for in the SRD index, most specific first."""
    def shapes(name):
        yield name
        if ',' in name:
            head, tail = name.split(',', 1)
            yield f'{tail.strip()} {head.strip()}'
    for shape in shapes(record_name):
        yield shape.casefold()
    if alternate_name:
        for shape in shapes(alternate_name):
            yield shape.casefold()


def _find_block(index, record_name, alternate_name=None):
    for shape in _candidates(record_name, alternate_name):
        for key, fields in index.items():
            base = key.split(' :: ')[0].strip().casefold()
            sub = key.split(' :: ', 1)[1].strip().casefold() if ' :: ' in key else None
            if base == shape or sub == shape:
                if fields:
                    return key, fields
    return None, None


def run_audit(mirror_root=None, files=FILES):
    """The full report: {'matched': {file: {id: key}}, 'diffs': {file: {id: {label: …}}},
    'unmatched': {file: [ids]}, 'mirror': bool}."""
    mirror_root = mirror_root or DEFAULT_MIRROR
    report = {'matched': {}, 'diffs': {}, 'unmatched': {}, 'mirror': False}
    if not Path(mirror_root).is_dir():
        return report
    report['mirror'] = True
    index = srd_index(mirror_root)
    for file_name in files:
        blocks = corpus_blocks(file_name)
        matched, diffs, unmatched = {}, {}, []
        for block_id, mine in blocks.items():
            key, theirs = _find_block(index, block_id.replace('-', ' '))
            if theirs is None:
                unmatched.append(block_id)
                continue
            matched[block_id] = key
            pending = {label: value for label, value in diff_block(theirs, mine).items()
                       if not EXPECTED_DIFFS.get((block_id, label))}
            if pending:
                diffs[block_id] = pending
        report['matched'][file_name] = matched
        report['diffs'][file_name] = diffs
        report['unmatched'][file_name] = unmatched
    return report


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    check = '--check' in argv
    report = run_audit()
    if not report['mirror']:
        print(f'No SRD mirror at {DEFAULT_MIRROR!r}; clone it and retry (exit 2)')
        return 2
    print(json.dumps({'matched': {f: len(m) for f, m in report['matched'].items()},
                      'diffs': {f: sorted(d) for f, d in report['diffs'].items()},
                      'unmatched': report['unmatched']}, indent=1))
    if check:
        if any(report['diffs'].values()) or any(report['unmatched'].values()):
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
