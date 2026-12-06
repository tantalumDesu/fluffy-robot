"""Generate UNTYPED-ENTRIES.md: every reference-only entry with its canon text.

The engine types what the prose supports and deliberately leaves the rest
reference-only; this document is the caller's adjudication list — each entry's
definition pointer and the canon text it must be adjudicated from. Re-run
after typing slices (`python tools/untyped_entries.py --check` pins it).
"""
import json
import re
import sys
import textwrap
from collections import defaultdict
try:
    from tools.core_cache import load_core
except ImportError:  # direct run: python tools/<script>.py
    from core_cache import load_core
from pathlib import Path

if __package__:
    from .organize_core import PATH
else:
    from organize_core import PATH

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / 'UNTYPED-ENTRIES.md'
# Same heading heuristic the item linkers use: a short capitalised lead before
# a colon, with no sentence punctuation in between.
HEADING = re.compile(r'^[A-Z][^:.]{2,95}:')
KIND_SECTIONS = [
    ('magic:wondrous:', 'Wondrous items', 'family'),
    ('magic:rings:', 'Rings', None),
    ('magic:rods:', 'Rods', None),
    ('magic:cursed:', 'Specific cursed items', None),
    ('artifact:', 'Artifacts', None),
]
# Per-section stay reasons, summarised from ITEM-SYSTEM-AUDIT.md (section 5).
SECTION_NOTES = {
    'Artifacts': 'artifacts enter campaigns only by deliberate choice — the source explicitly '
                 'omits a generation table; the profiles carry the prose facts and machines land '
                 'per item (audit)',
}
# Recorded stay reasons / design needs, summarised from ITEM-SYSTEM-AUDIT.md
# (section 5) and CANON-AUDIT.md; the audits carry the full reasoning.
FAMILY_NOTES = {
    'figurines-of-wondrous-power': 'needs a summoned-creature state machine and a week-window convention the source never defines (audit)',
    'stone-horse': 'needs the same summoned-creature state machine as the figurines (audit)',
    'bag-of-tricks': 'needs the same summoned-creature state machine as the figurines (audit)',
    'strand-of-prayer-beads': 'needs a bead inventory; bless and remove blindness/deafness are typed, karma/summons/wind walk are not (audit)',
    'crystal-ball': 'scrying is untyped (audit)',
    'carpet-of-flying': 'compared spell (overland flight) is typed; awaiting its item slice (audit)',
    'ioun-stones': 'orbit-confirmed grants stay recorded with the remaining stones kept reference (audit)',
    'golem-manual': 'crafting-context bonus (audit)',
    'salve-of-slipperiness': 'per-flask consumption is unstated in prose — not invented (audit)',
    'cloak-of-arachnida': 'web immunity has no typed vocabulary; the at-will spider climb can now ride the typed spell (audit)',
    'bracers-of-archery-lesser': 'competence bonus gated on pre-existing bow proficiency (audit)',
    'bracers-of-archery-greater': 'competence bonus gated on pre-existing bow proficiency (audit)',
    'belt-of-dwarvenkind': 'wearer-race-conditional bonuses (audit)',
}
FLIGHT_NOTES = {
    'Broom of flying': 'compared spell (overland flight) is typed; awaiting its item slice (audit)',
    'Boots of levitation': 'compared spell (levitate) is typed; awaiting its item slice (audit)',
    'Horseshoes of a zephyr': 'compared spell (air walk) is typed; awaiting its item slice (audit)',
    'Wings of flying': 'compared spell (fly) is typed; awaiting its item slice (audit)',
    'Slippers of spider climbing': 'compared spell (spider climb) is typed; awaiting its item slice (audit)',
    'Universal solvent': 'consumption count unstated in prose — not invented (audit)',
    'Stone salve': 'consumption count unstated in prose — not invented (audit)',
}


def canon_paragraphs(source):
    """The canon text for one entry: prose paragraphs or table rows."""
    lines = Path(source['file']).read_text(encoding='utf-8').splitlines()
    start = source['line'] - 1
    line = lines[start]
    if '\t' in line:
        rows = []
        header = start - 1
        while header >= 0 and not lines[header].startswith('Table: ') and '\t' in lines[header]:
            header -= 1
        if header >= 0 and lines[header].startswith('Table: '):
            rows.append(lines[header])
            rows.append(lines[header + 1])
        rows.append(line)
        return [row.replace('\t', ' — ') for row in rows]
    paragraphs, current = [], []
    i = start
    while i < len(lines):
        text = lines[i]
        if i > start and (not text.strip() or HEADING.match(text)):
            break
        stripped = text.strip()
        if not stripped:
            if current:
                paragraphs.append(' '.join(current))
                current = []
        elif '\t' in stripped:
            if current:
                paragraphs.append(' '.join(current))
                current = []
            paragraphs.append(stripped.replace('\t', ' — '))
        elif not current and paragraphs and ' — ' in paragraphs[-1]:
            paragraphs[-1] += ' ' + stripped
        else:
            current.append(stripped)
        i += 1
    if current:
        paragraphs.append(' '.join(current))
    return paragraphs


def _wrap(width, prefix=''):
    """Wrap prose the way the repo's prettier run does (100 columns, greedy)."""
    def render(text):
        lines = textwrap.wrap(text, width=width - len(prefix), break_long_words=False,
                              break_on_hyphens=False) or ['']
        return [prefix + line for line in lines]
    return render


def build_document(core):
    items = core['inventory']['itemsById']
    reference = {item_id: item for item_id, item in items.items()
                 if item.get('resolution') == 'reference-only'}
    out = ['# Untyped entries — caller adjudication list', '']
    out += _wrap(100)('Every definition with `resolution: reference-only` in `dnd-core.json`, with its canon text, '
                      'for adjudication outside the engine. The engine types what the prose supports '
                      '(`supported-workflow`) and deliberately leaves the rest untyped; recorded stay reasons and '
                      'per-family design needs live in `ITEM-SYSTEM-AUDIT.md` (section 5) and `CANON-AUDIT.md`. '
                      'Generated by `tools/untyped_entries.py` — re-run it after typing slices; `--check` pins the '
                      'committed document.')
    out += ['']
    for prefix, title, group_by in KIND_SECTIONS:
        group = {item_id: item for item_id, item in reference.items() if item_id.startswith(prefix)}
        if not group:
            continue
        out += [f'## {title} ({len(group)})', '']
        if title in SECTION_NOTES:
            out += _wrap(100)(f'_Note: {SECTION_NOTES[title]}._') + ['']
        families = defaultdict(list)
        for item_id, item in group.items():
            families[item.get('descriptionFamilyId') or 'other'].append((item_id, item))
        if group_by != 'family':
            for item_id, item in sorted(group.items(), key=lambda kv: kv[1]['name'].lower()):
                out += entry_block(item_id, item, level=3)
            continue
        for family in sorted(k for k in families if len(families[k]) > 1):
            members = sorted(families[family], key=lambda kv: kv[1]['name'].lower())
            out += [f'### {family.replace("-", " ")} ({len(members)})', '']
            if family in FAMILY_NOTES:
                out += _wrap(100)(f'_Note: {FAMILY_NOTES[family]}._') + ['']
            for item_id, item in members:
                out += entry_block(item_id, item, level=4)
        singles = sorted((kv for k, vals in families.items() if len(vals) == 1 for kv in vals),
                         key=lambda kv: kv[1]['name'].lower())
        if singles:
            out += [f'### Single entries ({len(singles)})', '']
            for item_id, item in singles:
                note = FAMILY_NOTES.get(item.get('descriptionFamilyId')) or FLIGHT_NOTES.get(item['name'])
                if note:
                    out += _wrap(100)(f'_Note: {note}._') + ['']
                out += entry_block(item_id, item, level=4)
    out += ['---', '']
    out += _wrap(100)('Beyond items, `python tools/audit_core.py` reports how many spells and feats carry no '
                      'typed effects; those are handled by their own callers and are not enumerated here.')
    out += ['']
    return '\n'.join(out), reference


def entry_block(item_id, item, level):
    src = item['source']
    out = [f'{"#" * level} {item["name"]}', '',
           f'`{item_id}` — {src["file"]} line {src["line"]}.', '']
    if item.get('variantText'):
        out += [f'Variant: {item["variantText"]}.', '']
    quote = _wrap(100, '> ')
    for paragraph in canon_paragraphs(src):
        out += quote(paragraph)
        out += ['']
    return out


def main():
    core = load_core()
    document, _ = build_document(core)
    if '--check' in sys.argv:
        current = DOC.read_text(encoding='utf-8')
        if current != document:
            raise SystemExit('UNTYPED-ENTRIES.md is stale — run: python tools/untyped_entries.py')
        print('UNTYPED-ENTRIES.md is current')
        return
    DOC.write_text(document, encoding='utf-8')
    print(f'wrote {DOC.name}')


if __name__ == '__main__':
    main()
