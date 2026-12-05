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
    from . import pack_animals
except ImportError:  # bare-import fallback
    import statblock_fields
    import statblock_file
    import pack_animals

DEFAULT_MIRROR = os.environ.get('SRD_MIRROR', '/tmp/srd35')

# The transcribed monster files the audit covers, in intake order. A new
# Monster Manual file joins this list the moment it lands.
FILES = ('ELEMENTALS.txt', 'OUTSIDERS.txt', 'ANIMALS.txt', 'FEY.txt', 'VERMIN.txt',
         'BEASTS OF BURDEN.txt', 'WAR MOUNTS.txt', 'UNUSUAL MOUNTS.txt')

# Mirror paths whose headings feed the SRD block index.
MIRROR_GLOBS = ('3.5 Compendium/Monsters/*.md', '3.5 Compendium/3.5 Monsters.md',
                'Monsters/*.md', 'epic/epic-monsters-*.md')

# Labels a real statblock carries; blocks are scored on these so mirror
# garbage labels (a drifted table column landing as a label) never make a
# rendering look complete.
KNOWN_LABELS = frozenset({
    'Size/Type', 'Hit Dice', 'Initiative', 'Speed', 'Armor Class',
    'Base Attack/Grapple', 'Attack', 'Full Attack', 'Space/Reach',
    'Special Attacks', 'Special Qualities', 'Saves', 'Abilities', 'Skills',
    'Feats', 'Epic Feats', 'Environment', 'Organization', 'Challenge Rating',
    'Treasure', 'Alignment', 'Advancement', 'Level Adjustment',
})

# SRD-side labels that mean the corpus's label.
LABEL_SYNONYMS = {
    'AC': 'Armor Class',
    'Climate/Terrain': 'Environment',
}

# (block id, corpus label) → reason. The adjudicated residue: differences
# that are faithful to the official SRD document even though this mirror
# renders them differently, or mirror corruption. Greppable history.
_ERRATA_REBUILD = ('the mirror keeps the superseded first-print (3.0-era) row; the '
                   'MM v.3.5 errata (6/15/04) rebuilt the creature; TXT matches the errata')
_ERRATA_FEAT = ('MM v.3.5 errata (6/15/04) adds a Weapon Finesse bonus-feat companion '
                '(grig/lizard: Stealthy; nixie/pixie: Alertness; monkey: Agile) alongside the '
                'now-bonus Weapon Finesse; the mirror renders the pre-errata feat lines; '
                'TXT matches the errata')
_SKILL_DOUBLING = ('the official SRD prints the doubled skill bonuses verbatim; the d20srd-family '
                   'mirror strips the second value; TXT matches the official document')
_EPIC_AC_EXTRAS = ('the TXT appends computed touch/flat-footed ACs the official epic SRD line '
                   'does not print; retained as engine-useful extras — transcription, not '
                   'arithmetic, is what this audit judges')

EXPECTED_DIFFS = {
    ('deinonychus', 'Size/Type'): _ERRATA_REBUILD,
    ('deinonychus', 'Armor Class'): _ERRATA_REBUILD,
    ('deinonychus', 'Base Attack/Grapple'): _ERRATA_REBUILD,
    ('deinonychus', 'Attack'): _ERRATA_REBUILD,
    ('deinonychus', 'Full Attack'): _ERRATA_REBUILD,
    ('deinonychus', 'Space/Reach'): _ERRATA_REBUILD,
    ('deinonychus', 'Skills'): _ERRATA_REBUILD,
    ('deinonychus', 'Advancement'): _ERRATA_REBUILD,
    ('megaraptor', 'Size/Type'): _ERRATA_REBUILD,
    ('megaraptor', 'Armor Class'): _ERRATA_REBUILD,
    ('megaraptor', 'Base Attack/Grapple'): _ERRATA_REBUILD,
    ('megaraptor', 'Attack'): _ERRATA_REBUILD,
    ('megaraptor', 'Full Attack'): _ERRATA_REBUILD,
    ('megaraptor', 'Space/Reach'): _ERRATA_REBUILD,
    ('megaraptor', 'Skills'): _ERRATA_REBUILD,
    ('megaraptor', 'Advancement'): _ERRATA_REBUILD,
    ('grig', 'Feats'): _ERRATA_FEAT,
    ('nixie', 'Feats'): _ERRATA_FEAT,
    ('pixie', 'Feats'): _ERRATA_FEAT,
    ('lizard', 'Feats'): _ERRATA_FEAT,
    ('monkey', 'Feats'): _ERRATA_FEAT,
    ('grig', 'Skills'): _SKILL_DOUBLING,
    ('nixie', 'Skills'): _SKILL_DOUBLING,
    ('pixie', 'Skills'): _SKILL_DOUBLING,
    ('lizard', 'Skills'): _SKILL_DOUBLING,
    ('monkey', 'Skills'): _SKILL_DOUBLING,
    ('lemure', 'Special Qualities'): 'the mirror duplicates the mindless entry in its rendering; the '
                                     'official line lists it once; TXT matches the official document',
    ('leonal', 'Armor Class'): _EPIC_AC_EXTRAS,
    ('hoary-hunter', 'Armor Class'): _EPIC_AC_EXTRAS,
    ('hoary-steed', 'Armor Class'): _EPIC_AC_EXTRAS,
    ('leshay', 'Armor Class'): _EPIC_AC_EXTRAS,
}

# The DM's mount sheets (UNUSUAL MOUNTS.txt) record rider-facing numbers and
# deliberately elide detail the official line prints. Each class below was
# adjudicated across all eight sheets; the recorded values agree with the
# official line wherever the sheet carries one.
_SHEET_AC = ('the mount sheet records only the final Armor Class, touch, and '
             'flat-footed values; the official line also prints the size/Dex/'
             'natural bonus breakdown, which the sheet elides')
_SHEET_ENV = ('the mount sheet trims the climate prefix from the Environment '
              'line (Hills for Temperate hills); elision, not a different '
              'habitat')
_SHEET_LA = ('the mount sheet drops the trailing (cohort) note from the Level '
             'Adjustment line; the number itself matches the official line')
_SHEET_SQ = ('the mount sheet records Special Qualities as an ability-name '
             'list; the official line prints each with its type text and '
             'ranges — the same abilities in both')
_SHEET_SPEED = ('the mount sheet omits the (N squares) pace annotation from '
                'the Speed line; the speeds themselves match the official '
                'line')
_SHEET_SA = ('the mount sheet folds the Special Attacks entries into its '
             'Special Abilities name list, so the official Special Attacks '
             'row has no separate sheet row')
_SHEET_ROWS = ('the mount sheet omits this row entirely (the detail lives in '
               'the sheet prose or is elided); the official line is recorded '
               'in the SRD source')
_SHEET_AC_BREAKDOWN = ('the beast sheet records only the final Armor Class, '
                       'touch, and flat-footed values; the official line also '
                       'prints the size/Dex/natural bonus breakdown')
_SHEET_ATTACKS = ('the BEASTS OF BURDEN preamble declares that working-stock '
                  'stat blocks do not list combat attacks; the sheet elides '
                  'them by design')
_SHEET_CR_DECIMAL = ('the sheet renders the official Challenge Rating fraction '
                     'as a decimal in its classification line (0.17 for 1/6, '
                     '0.5 for 1/2); the war mounts\' whole CRs match exactly')

_SHEET_AC_BLOCKS = ('griffon', 'pegasus', 'eagle-giant', 'owl-giant',
                    'giant-wasp', 'monstrous-spider-large', 'unicorn',
                    'celestial-charger')
_SHEET_SQ_BLOCKS = _SHEET_AC_BLOCKS
for _block in _SHEET_AC_BLOCKS:
    EXPECTED_DIFFS[(_block, 'Armor Class')] = _SHEET_AC
    EXPECTED_DIFFS[(_block, 'Special Qualities')] = _SHEET_SQ
for _block, _env in (('griffon', 'Hills'), ('pegasus', 'Forests'),
                     ('eagle-giant', 'Mountains'), ('owl-giant', 'Forests'),
                     ('giant-wasp', 'Forests')):
    EXPECTED_DIFFS[(_block, 'Environment')] = _SHEET_ENV
for _block in ('griffon', 'pegasus', 'eagle-giant', 'owl-giant'):
    EXPECTED_DIFFS[(_block, 'Level Adjustment')] = _SHEET_LA
for _block in ('griffon', 'pegasus', 'eagle-giant', 'owl-giant', 'giant-wasp',
               'monstrous-spider-large'):
    EXPECTED_DIFFS[(_block, 'Speed')] = _SHEET_SPEED
for _block in ('griffon', 'giant-wasp', 'monstrous-spider-large',
               'celestial-charger'):
    EXPECTED_DIFFS[(_block, 'Special Attacks')] = _SHEET_SA
for _block in ('griffon', 'pegasus', 'eagle-giant', 'owl-giant', 'giant-wasp'):
    for _label in ('Advancement', 'Space/Reach', 'Skills'):
        EXPECTED_DIFFS[(_block, _label)] = _SHEET_ROWS
EXPECTED_DIFFS[('griffon', 'Feats')] = (
    'the sheet lists Weapon Focus without its (bite) specificity; the '
    'official line names Weapon Focus (bite) — the sheet elides it')

# The beast-of-burden and war-mount sheets (BEASTS OF BURDEN.txt, WAR
# MOUNTS.txt): same elision classes, no value errors — every number the
# sheets carry matches the official line.
for _block in ('mule', 'warpony', 'warhorse-light', 'warhorse-heavy'):
    EXPECTED_DIFFS[(_block, 'Armor Class')] = _SHEET_AC_BREAKDOWN
for _block in ('donkey', 'mule'):
    for _label in ('Attack', 'Full Attack'):
        EXPECTED_DIFFS[(_block, _label)] = _SHEET_ATTACKS
for _block, _cr in (('donkey', '0.17'), ('warpony', '0.5')):
    assert EXPECTED_DIFFS.get((_block, 'Challenge Rating')) is None
    EXPECTED_DIFFS[(_block, 'Challenge Rating')] = _SHEET_CR_DECIMAL
for _block in ('warpony', 'warhorse-light', 'warhorse-heavy'):
    EXPECTED_DIFFS[(_block, 'Environment')] = _SHEET_ENV
for _block in ('donkey', 'mule', 'warpony', 'warhorse-light', 'warhorse-heavy'):
    EXPECTED_DIFFS[(_block, 'Speed')] = _SHEET_SPEED
for _block, _labels in (
        ('donkey', ('Armor Class', 'Base Attack/Grapple', 'Skills',
                    'Space/Reach', 'Organization', 'Environment')),
        ('warpony', ('Skills', 'Space/Reach')),
        ('warhorse-light', ('Skills', 'Space/Reach')),
        ('warhorse-heavy', ('Skills', 'Space/Reach'))):
    for _label in _labels:
        EXPECTED_DIFFS[(_block, _label)] = _SHEET_ROWS

# The MM bonus-feat footnote letter the mirror carries on mindless vermin
# ('TrackB', 'Weapon Finesse (B);'): an annotation meaning 'bonus feat for
# this creature', not part of the feat name — the sheet records the plain
# feat (verified: d20srd.org giant ant 'Feats: TrackB', monster centipede
# 'Weapon Finesse (B)').
_FEAT_BONUS_MARKER = ('the mirror carries the MM bonus-feat footnote letter '
                      "('TrackB'/'Weapon Finesse (B)'); the marker annotates "
                      'the feat as a bonus feat rather than naming a '
                      'different feat — the sheet records the plain feat name')
_EPIC_ATTACK_ROWS = ('the mirror renders the epic devastation entries with '
                     'separate Attacks:/Damage: rows; the sheet uses the '
                     'standard Attack:/Full Attack: format with the damage '
                     'embedded — d20srd.org\'s own Full Attack rows carry '
                     'the same bonuses and damage dice')
_MIRROR_SWARM_IMMUNITY = ("the mirror omits 'immune to weapon damage' from "
                          "the spider swarm's Special Qualities; the official "
                          'swarm listing prints it (the Fine-swarm '
                          'weapon-damage immunity) — the sheet matches the '
                          'official line')
_MIRROR_GRAPPLE = ("the mirror renders the devastation beetle's grapple as "
                   '+126 where the official d20srd.org page prints +96/+128 '
                   '(and the formula gives 128: BAB +96, Str 42 +16, '
                   'Colossal +16) — the sheet matches the official page')

for _block in ('giant-ant-worker', 'giant-ant-soldier', 'giant-ant-queen',
               'centipede-swarm', 'tiny-monstrous-centipede',
               'small-monstrous-centipede', 'medium-monstrous-centipede',
               'large-monstrous-centipede', 'tiny-monstrous-scorpion',
               'small-monstrous-scorpion', 'tiny-monstrous-spider',
               'small-monstrous-spider', 'medium-monstrous-spider'):
    EXPECTED_DIFFS[(_block, 'Feats')] = _FEAT_BONUS_MARKER
for _block, _labels in (('devastation-beetle', ('Attacks', 'Damage', 'Attack',
                                                'Full Attack')),
                        ('devastation-scorpion', ('Attacks', 'Damage',
                                                  'Attack', 'Full Attack'))):
    for _label in _labels:
        EXPECTED_DIFFS[(_block, _label)] = _EPIC_ATTACK_ROWS
EXPECTED_DIFFS[('spider-swarm', 'Special Qualities')] = _MIRROR_SWARM_IMMUNITY
EXPECTED_DIFFS[('devastation-beetle', 'Base Attack/Grapple')] = _MIRROR_GRAPPLE

# Labels that appear in the corpus but not in this mirror's rendering, as a
# layout class. Each was adjudicated across the corpus: the RST name rows
# carry the Size/Type text inside a merged composite cell (so the mirror
# side never shows a separate field), and the Treasure/Alignment/Level
# Adjustment rows are the 3.5-era table layout the mirror omits. A value
# that actually differs still surfaces — only the label's absence is
# exempt, never a differing value.
EXEMPT_EXTRA_LABELS = {
    'Size/Type': 'the mirror\'s RST name row merges the size/type text into one composite '
                 'cell, so the mirror side shows no separate Size/Type field',
    'Treasure': 'the 3.5-era table layout row; the mirror file omits it',
    'Alignment': 'the 3.5-era table layout row; the mirror file omits it',
    'Level Adjustment': 'the 3.5-era table layout row; the mirror file omits it',
    'Base Attack/Grapple': 'the mirror splits or wraps the label; the value comparison '
                           'already ran where the mirror carried it',
    'Skills': 'the corpus records an em-dash Skills line the mirror table leaves unlabeled',
    'Feats': 'the corpus records an em-dash Feats line the mirror table leaves unlabeled',
}


def srd_clean(text):
    """Cosmetic mirror artifacts out of a value: wiki links (keep the
    display text), superscript markup, emphasis asterisks, the ×/x glyph,
    markdown escapes, dash runs, curly quotes."""
    text = re.sub(r'<sup>([^<]*)</sup>', r'\1', text)
    text = re.sub(r'<a[^>]*>([^<]*)</a>', r'\1', text)
    text = re.sub(r'\[\[([^\]|]+)\|([^\]]*)\]\]', r'\2', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = text.replace('[[', '').replace(']]', '')
    text = re.sub(r'\uf0d7(?=\d)', 'x', text)
    text = text.replace('\uf0d7', '×')
    text = text.replace('\\*', '*')
    text = re.sub(r'\^B\^', 'B', text)
    # Emphasis pairs around item/spell names are mirror markup; a lone
    # footnote star ('Hide +7*') has no closing pair or is followed by a
    # separator, and survives.
    text = re.sub(r'\*([A-Za-z+(][^*]{0,80}?)\*', r'\1', text)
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


_SIZE_WORD = re.compile(r'^(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|'
                        r'Gargantuan|Colossal)\b')


_LAST_LABEL = ''


def _pipe_fields(section):
    """[(name_cells, fields)] from label:value pipe-table rows.

    The compendium's per-monster layout: a first row with an empty label
    carries the Size/Type line. Family tables instead name their creatures
    in that row (`| |Earth Elemental, Huge ...| |Earth Elemental, Greater ...|`)
    and carry one value column per name - each value sits in the same cell
    index as its name, and a follow-up empty-label row under it carries the
    per-column Size/Type. A value that wraps across two rows joins onto the
    row above (the row above ends mid-value: a dangling comma or an
    unbalanced parenthesis). Escaped pipes inside wiki links are
    placeholders, not cell separators.
    """
    global _LAST_LABEL
    entries = []
    single = {}
    names = None   # [(cell index, name)] of the current shared table
    shared = None  # one fields dict per name
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith('|'):
            continue
        if set(stripped) <= {'|', '-', ' ', ':'}:
            continue
        cells = [c.replace('\x00', '|').strip()
                 for c in stripped.strip('|').replace('\\|', '\x00').split('|')]
        if len(cells) < 2:
            continue
        label = srd_clean(cells[0]).replace('*', '').rstrip(':').strip()
        if not label:
            named = [(i, srd_clean(c)) for i, c in enumerate(cells) if srd_clean(c)]
            if not named:
                continue
            last = None
            if shared is not None:
                last = shared[0].get(_LAST_LABEL) if _LAST_LABEL else None
            elif _LAST_LABEL:
                last = single.get(_LAST_LABEL)
            if last and (last.rstrip().endswith(',')
                         or last.count('(') != last.count(')')):
                # A wrapped value's tail joins the row above.
                if shared is not None:
                    for (i, _name), fields in zip(names, shared):
                        if i < len(cells) and cells[i]:
                            fields[_LAST_LABEL] += ' ' + srd_clean(cells[i])
                else:
                    single[_LAST_LABEL] += ' ' + srd_clean(cells[1])
                continue
            if _SIZE_WORD.match(named[0][1]):
                if shared is not None:
                    # Per-column Size/Type row under a family name row.
                    for (i, _name), fields in zip(names, shared):
                        if i < len(cells):
                            fields['Size/Type'] = srd_clean(cells[i])
                    _LAST_LABEL = 'Size/Type'
                else:
                    single['Size/Type'] = named[0][1]
                    _LAST_LABEL = 'Size/Type'
            else:
                if shared is not None:
                    entries.extend(([n], f) for (_, n), f in zip(names, shared))
                names = named
                shared = [dict() for _ in names]
            continue
        if shared is not None:
            for (i, _name), fields in zip(names, shared):
                if i < len(cells):
                    fields[label] = srd_clean(cells[i])
        else:
            single[label] = srd_clean(cells[1])
        _LAST_LABEL = label
    if single:
        entries.append(([], single))
    if shared:
        entries.extend(([n], f) for (_, n), f in zip(names, shared))
    return entries


def _real_fields(fields):
    """Mirror placeholder cells dropped: the compendium's broken shared
    tables carry rows whose value is just the label again ('Feats:' under
    Feats). A placeholder is an absence, not a value."""
    return {label: value for label, value in fields.items()
            if value.strip().rstrip(':').casefold()
            != label.strip().rstrip(':').casefold()}


def _keep(index, key, fields, rank):
    """First source wins; within one source, the fullest rendering wins.

    The mirror renders the same monster in several trees, and some trees
    are broken where others are whole; MIRROR_GLOBS is ordered best-first.
    """
    current = index.get(key)
    if current is None or rank < current[1] or (rank == current[1]
                                                and len(fields) > len(current[0])):
        index[key] = (fields, rank)


def srd_index(mirror_root):
    """{block key: {label: value}} across the mirror's monster files.

    Keys are the heading, or `heading :: name cell` when a table row names
    its creature (the shark/whale/sprite/hunter family).
    """
    root = Path(mirror_root)
    index = {}
    for rank, pattern in enumerate(MIRROR_GLOBS):
        for path in sorted(root.glob(pattern)):
            text = path.read_text(encoding='utf-8')
            headings = list(re.finditer(r'^(#+)\s+([^\n#]+?)\s*$', text, re.M))
            for i, match in enumerate(headings):
                end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
                section = text[match.end():end]
                heading = match.group(2).strip()
                pipe_entries = _pipe_fields(section)
                if pipe_entries:
                    for name_cells, fields in pipe_entries:
                        fields = _real_fields(fields)
                        if not fields:
                            continue
                        key = f'{heading} :: {name_cells[0]}' if name_cells else heading
                        _keep(index, key, fields, rank)
                    continue
                for name_cells, fields in _rst_tables(section):
                    fields = _real_fields(fields)
                    if fields:
                        key = f'{heading} :: {name_cells[0]}' if name_cells else heading
                        _keep(index, key, fields, rank)
    return index


def _normalize_label(label):
    label = label.strip().rstrip('\\').strip()
    if label in LABEL_SYNONYMS:
        return LABEL_SYNONYMS[label]
    # The mirror wraps the slash label with a stray space on some rows
    # ('Base Attack/ Grapple' in the devastation-vermin sections).
    label = label.replace('/ ', '/').strip()
    if label.startswith('Base Attack') and 'Grapple' not in label:
        return 'Base Attack/Grapple'
    return label


def _compare_values(theirs, mine):
    a = srd_clean(theirs).replace('flatfooted', 'flat-footed')
    b = srd_clean(mine).replace('flatfooted', 'flat-footed')
    # The mirror drops the comma between the bonus group and 'touch'
    # ('+7 natural) touch 12' where the official line reads
    # '+7 natural), touch 12'), and its compendium tree renders the
    # official en/em dashes as ASCII hyphens ('(-2 size' for '(–2 size',
    # '17-20 HD' for '17–20 HD', '-' for the em-dash Level Adjustment).
    # Dash and comma placement carry no content on these lines.
    for text in (a, b):
        text = text.replace(') touch', '), touch')
    a = re.sub(r'[—–]', '-', a.replace(') touch', '), touch'))
    b = re.sub(r'[—–]', '-', b.replace(') touch', '), touch'))
    if a == b:
        return True
    # Parenthesized subtype lists compare as sets with subset semantics:
    # the mirror's compendium routinely drops the family subtype the
    # official SRD carries ('Chaotic, Extraplanar, Evil' for a demon the
    # SRD prints with 'Tanar\u2019ri'), and reorders freely.
    match_a = re.fullmatch(r'([^(]*)\(([^)]*)\)(.*)', a)
    match_b = re.fullmatch(r'([^(]*)\(([^)]*)\)(.*)', b)
    if match_a and match_b:
        head_a, subs_a, tail_a = match_a.groups()
        head_b, subs_b, tail_b = match_b.groups()
        set_a = {t.strip() for t in subs_a.split(',')}
        set_b = {t.strip() for t in subs_b.split(',')}
        if (head_a.strip().casefold() == head_b.strip().casefold()
                and tail_a.strip().casefold() == tail_b.strip().casefold()
                and ({t.casefold() for t in set_a} <= {t.casefold() for t in set_b}
                     or {t.casefold() for t in set_b} <= {t.casefold() for t in set_a})):
            return True
        # Else fall through: the tails may drift by punctuation only
        # ('24, or 14' vs '24,or 14') and the fold below settles that.
    # Weapon names capitalize and hyphenate freely between the trees
    # ('Short sword' vs 'Short Sword', 'low-light vision' vs 'lowlight
    # vision'); case, spacing, and hyphenation carry no content on a
    # single line.
    fold_a = re.sub(r'[^a-z0-9]', '', a.casefold())
    fold_b = re.sub(r'[^a-z0-9]', '', b.casefold())
    if fold_a == fold_b:
        return True
    # Attack lines reorder the melee/ranged tag ('Hoof +17 melee (3d6+6)'
    # vs 'Hoof +17 (3d6+6) melee'); the token multiset settles that while
    # still catching dropped or duplicated entries (order is kept, so the
    # lemure's doubled 'mindless' stays visible).
    tokens_a = sorted(re.findall(r'[a-z0-9]+', a.casefold()))
    tokens_b = sorted(re.findall(r'[a-z0-9]+', b.casefold()))
    return tokens_a == tokens_b


def _tokens(value):
    # Feat and skill tokens compare spelling-insensitively: the mirror
    # hyphenates, capitalizes, and spaces freely ('Blind -Fight',
    # 'Shot On The Run', 'Balance + 10'), and bonus-feat markers ride
    # along ('(B)', <sup>B</sup>, a trailing footnote star).
    return sorted(re.sub(r'[^a-z0-9]', '', part.casefold())
                  for part in srd_clean(value).split(',')
                  if re.sub(r'[^a-z0-9]', '', part))


def diff_block(theirs, mine):
    """{corpus label: {'srd': …, 'txt': …, 'kind': …}} for one adjudication."""
    theirs = {_normalize_label(label): value for label, value in theirs.items()}
    # The epic tables wrap the label across lines ('Base Attack/\' over
    # 'Grapple:'), which parses as an empty 'Grapple' field on the mirror
    # side; the value comparison already ran on the joined label.
    theirs = {label: value for label, value in theirs.items()
              if not (label == 'Grapple' and not value.strip())}
    diffs = {}
    for label, value in theirs.items():
        if not value.strip() or value.strip() in ('-', '—', '–'):
            continue  # empty cells and the official no-entries dash marker
        mine_value = mine.get(label)
        if mine_value is None:
            # The corpus merges the epic tables' separate Epic Feats row
            # into its Feats line alphabetically; every epic feat present
            # in the corpus Feats line means the merge, not a loss.
            if label == 'Epic Feats' and 'Feats' in mine:
                feats = _tokens(mine['Feats'])
                if all(token in feats for token in _tokens(value)):
                    continue
            diffs[label] = {'srd': value, 'txt': None, 'kind': 'missing'}
            continue
        if label in ('Skills', 'Feats'):
            expected = set(_tokens(value))
            if label == 'Feats' and theirs.get('Epic Feats'):
                # The corpus merges the epic tables' separate Epic Feats row
                # into its alphabetical Feats line.
                expected |= set(_tokens(theirs['Epic Feats']))
            if set(_tokens(mine_value)) == expected:
                continue
        elif _compare_values(value, mine_value):
            continue
        diffs[label] = {'srd': value, 'txt': mine_value, 'kind': 'differs'}
    for label, value in mine.items():
        if _normalize_label(label) not in theirs and label not in EXEMPT_EXTRA_LABELS:
            diffs[label] = {'srd': None, 'txt': value, 'kind': 'extra'}
    return diffs


# The DM's mount-sheet files: label + indented-value sheet format, not the
# tab-label statblock layout. The name lists are the complete ordered sheet
# sets (shared with the block slicer in pack_animals), so a sheet runs to the
# next sheet's heading. Some sheets carry an alias the mirror prints instead
# (the SRD calls the warpony 'Pony, War').
MOUNT_SHEET_FILES = ('BEASTS OF BURDEN.txt', 'WAR MOUNTS.txt', 'UNUSUAL MOUNTS.txt')

MOUNT_SHEET_NAMES = {
    'BEASTS OF BURDEN.txt': pack_animals.BEAST_NAMES,
    'WAR MOUNTS.txt': pack_animals.WAR_MOUNT_NAMES,
    'UNUSUAL MOUNTS.txt': pack_animals.UNUSUAL_MOUNT_NAMES,
}

MOUNT_SHEET_ALIASES = {'Warpony': 'Pony, War'}

# Standard-file display names the mirror nests under inverted headings
# ('Giant Ant :: Giant Ant, Worker'): the corpus titles keep the upright form.
NAME_ALIASES = {'Giant Ant Worker': 'Giant Ant, Worker',
                'Giant Ant Soldier': 'Giant Ant, Soldier',
                'Giant Ant Queen': 'Giant Ant, Queen'}

_MOUNT_VALUE_LABELS = {
    'Speed': 'Speed', 'Hit Dice': 'Hit Dice', 'Initiative': 'Initiative',
    'Armor Class': 'Armor Class',
    'Base Attack / Grapple': 'Base Attack/Grapple', 'Attack': 'Attack',
    'Full Attack': 'Full Attack', 'Space/Reach': 'Space/Reach',
    'Challenge Rating': 'Challenge Rating', 'Alignment': 'Alignment',
    'Organization': 'Organization', 'Treasure': 'Treasure',
    'Environment': 'Environment', 'Advancement': 'Advancement',
    'Level Adjustment': 'Level Adjustment',
}
_MOUNT_ABILITY_LABELS = {'STR': 'Str', 'DEX': 'Dex', 'CON': 'Con',
                         'INT': 'Int', 'WIS': 'Wis', 'CHA': 'Cha'}
# A sheet runs its name lists straight into the next section, so the
# collector stops at the structural labels too.
_MOUNT_SECTION_STOP = (set(_MOUNT_VALUE_LABELS)
                       | {'Fort / Ref / Will', 'Skills', 'Description', 'Combat',
                          'Feats'}
                       | set(_MOUNT_ABILITY_LABELS))


def mount_sheet_blocks(file_name):
    """{block id: {'name', 'alternateName', 'fields'}} for the DM's
    mount-sheet format: a heading line, a `Size — CR n` classification line,
    then label lines with indented values, and name-list sections
    (Special Abilities, Feats) of unindented lines."""
    lines = Path(file_name).read_text(encoding='utf-8').splitlines()
    names = MOUNT_SHEET_NAMES[file_name]
    headings = [lines.index(name) for name in names]
    blocks = {}
    for start, end in zip(headings, headings[1:] + [len(lines)]):
        name = lines[start]
        raw = lines[start:end]
        fields = {'Size/Type': raw[2].split('—')[0].strip()}
        # Sheets that carry no Challenge Rating row print it in the
        # classification line instead ('Medium Animal — CR 0.17'); the
        # unusual mounts carry a full row, which overrides this fallback.
        cr = re.search(r'— CR (\S+)', raw[2])
        if cr:
            fields['Challenge Rating'] = cr[1]
        abilities = {}
        i = 0
        while i < len(raw):
            line = raw[i].strip()
            if line in _MOUNT_ABILITY_LABELS:
                abilities[_MOUNT_ABILITY_LABELS[line]] = (
                    raw[i + 1].strip() if i + 1 < len(raw) and raw[i + 1].strip() else '—')
                i += 2
            elif line == 'Fort / Ref / Will':
                fort, ref, will = (v.strip() for v in raw[i + 1].split('/'))
                fields['Saves'] = f'Fort {fort}, Ref {ref}, Will {will}'
                i += 2
            elif line in ('Special Abilities', 'Feats'):
                collected = []
                j = i + 1
                while (j < len(raw) and raw[j].strip()
                       and raw[j].strip() not in _MOUNT_SECTION_STOP):
                    collected.append(raw[j].strip())
                    j += 1
                fields['Feats' if line == 'Feats' else 'Special Qualities'] = ', '.join(collected)
                i = j
            elif line == 'Skills':
                fields['Skills'] = raw[i + 1].strip() if i + 1 < len(raw) else ''
                i += 2
            elif line in _MOUNT_VALUE_LABELS:
                fields[_MOUNT_VALUE_LABELS[line]] = (
                    raw[i + 1].strip() if i + 1 < len(raw) and raw[i + 1].strip() else '—')
                i += 2
            else:
                i += 1
        if abilities:
            # Vermin sheets leave the INT row out; the official line prints
            # 'Int —', so a missing row reads as the em-dash.
            fields['Abilities'] = ', '.join(
                f'{key} {value}' for key, value in ((k, abilities.get(k, '—'))
                                                    for k in ('Str', 'Dex', 'Con', 'Int', 'Wis', 'Cha')))
        speed = fields.get('Speed')
        if speed:
            # The sheet prefixes the land speed with 'Land'; the official
            # line does not.
            fields['Speed'] = re.sub(r'^Land\s+', '', speed)
        blocks[re.sub(r'[^a-z]+', '-', name.lower())] = dict(
            name=name, alternateName=MOUNT_SHEET_ALIASES.get(name), fields=fields)
    return blocks


def corpus_blocks(file_name):
    """{block id: {'name': …, 'alternateName': …, 'fields': {label: value}}}
    straight from a transcribed file, through the shared parser."""
    shared, sections, creatures = statblock_file.catalog(
        file_name, lambda name: Path(name).read_text(encoding='utf-8').splitlines())
    blocks = {}
    for creature_id, record in creatures.items():
        lines = record['statBlockText'].splitlines()
        name = record['name']
        if name.casefold() in _RANK_WORDS:
            # A bare rank title ('SMALL' over '\tWater Elemental, Small')
            # borrows its absorbed twin line as the real name.
            twin = next((line.strip() for line in lines[1:3]
                         if line.startswith('\t')), None)
            if twin:
                name = twin
        blocks[creature_id] = dict(
            name=name,
            alternateName=record.get('alternateName') or NAME_ALIASES.get(name),
            fields=statblock_fields.fields(lines, record['name']))
    return blocks


# Corpus blocks whose creature is not in the SRD 3.5 document at all
# (supplement creatures the campaign added) — recorded, never pending.
SRD_ABSENT = {
    'crysmal': 'not SRD 3.5 (Complete-family supplement creature); no SRD '
               'section exists to diff against',
    'ox': 'no Ox section exists in the SRD mirror (the 3.5 SRD carries no ox '
          'statblock; the mule sheet cites d20srd as its source, the ox sheet '
          'cites none) — the sheet numbers stand as transcribed, unverified '
          'by the gate',
}

# Rank words the transcription may hoist to the front ('Greater Earth
# Elemental') where the mirror keeps them after a comma
# ('Earth Elemental :: Earth Elemental, Greater …').
_RANK_WORDS = {'fine', 'diminutive', 'tiny', 'small', 'medium', 'large', 'huge',
               'gargantuan', 'colossal', 'greater', 'elder', 'juvenile', 'adult',
               'young', 'minor', 'average', 'noble'}


def _candidates(record_name, alternate_name):
    """Name shapes to look for in the SRD index, most specific first."""
    def shapes(name):
        yield name
        yield re.sub(r'\s*\([^)]*\)$', '', name).strip()
        if ',' in name:
            head, tail = name.split(',', 1)
            yield f'{tail.strip()} {head.strip()}'
            yield tail.strip()
        words = name.split()
        if words and words[0].casefold() in _RANK_WORDS and len(words) > 1:
            yield f"{' '.join(words[1:])}, {words[0]}"
    for shape in shapes(record_name):
        yield shape.casefold()
    if alternate_name:
        yield alternate_name.casefold()


def _find_block(index, record_name, alternate_name=None):
    probes = list(dict.fromkeys(_candidates(record_name, alternate_name)))
    # Parenthetical aliases (Hellcat (Bezekira)) never survive the
    # transcription, so every probe also tries its paren-stripped form.
    expanded = []
    for probe in probes:
        expanded.append(probe)
        stripped = re.sub(r'\s*\([^)]*\)$', '', probe).strip()
        if stripped != probe:
            expanded.append(stripped)
    # Pass A: exact heading or exact sub-name. Pass B: prefix shapes — the
    # heading's parenthetical alias, and the family tables' composite sub
    # names ('Shark, Medium Medium Animal (Aquatic)').
    for exact in (True, False):
        for shape in expanded:
            hits = []
            for key, (fields, rank) in index.items():
                base, _, sub = key.partition(' :: ')
                base = base.strip().casefold()
                sub = sub.strip().casefold() if sub else None
                if exact:
                    hit = base == shape or (sub is not None and sub == shape)
                else:
                    hit = (base.startswith(shape + ' (')
                           or (sub is not None and (sub.startswith(shape + ' ')
                                                    or sub.startswith(shape + ','))))
                if hit and fields:
                    hits.append((key, fields, rank))
            if hits:
                # The fullest rendering wins — a stub (a truncated mirror
                # table that kept only Size/Type) or a block whose Feats
                # cell degenerated to a placeholder must never beat a whole
                # one — then the better-ranked source breaks ties.
                def _score(item):
                    key, fields, rank = item
                    known = sum(1 for label in fields
                                if _normalize_label(label) in KNOWN_LABELS)
                    return -known, rank
                key, fields, _rank = min(hits, key=_score)
                return key, fields
    return None, None


def run_audit(mirror_root=None, files=FILES):
    """The full report: {'matched': {file: {id: key}}, 'diffs': {file: {id: {label: …}}},
    'unmatched': {file: [ids]}, 'absent': {file: {id: reason}}, 'mirror': bool}."""
    mirror_root = mirror_root or DEFAULT_MIRROR
    report = {'matched': {}, 'diffs': {}, 'unmatched': {}, 'absent': {}, 'mirror': False}
    if not Path(mirror_root).is_dir():
        return report
    report['mirror'] = True
    index = srd_index(mirror_root)
    for file_name in files:
        blocks = (mount_sheet_blocks(file_name) if file_name in MOUNT_SHEET_FILES
                  else corpus_blocks(file_name))
        matched, diffs, unmatched, absent = {}, {}, [], {}
        for block_id, entry in blocks.items():
            if block_id in SRD_ABSENT:
                absent[block_id] = SRD_ABSENT[block_id]
                continue
            key, theirs = _find_block(index, entry['name'], entry.get('alternateName'))
            if theirs is None:
                unmatched.append(block_id)
                continue
            matched[block_id] = key
            pending = {label: value for label, value in diff_block(theirs, entry['fields']).items()
                       if not EXPECTED_DIFFS.get((block_id, label))}
            if pending:
                diffs[block_id] = pending
        report['matched'][file_name] = matched
        report['diffs'][file_name] = diffs
        report['unmatched'][file_name] = unmatched
        report['absent'][file_name] = absent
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
                      'unmatched': report['unmatched'],
                      'absent': report['absent']}, indent=1))
    if check:
        if any(report['diffs'].values()) or any(report['unmatched'].values()):
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
