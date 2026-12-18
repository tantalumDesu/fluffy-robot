"""Stat-block corpus audit: every transcribed monster file parses, structurally.

The transcription gate for the monster corpus. Each file in FILES is parsed
through the shared fail-closed parsers (statblock_file/statblock_fields for
the tab-label layout, the mount-sheet reader for the DM's sheet format); any
line the parsers cannot read raises, and that failure is the finding.
`python -m tools.srd_audit --check` must exit 0 before a monster file's
intake batch is considered closed; a fresh Monster Manual file joins FILES
the moment it lands, and its `--check` failure is the intake work list.

The former SRD-mirror cross-audit (a cloned OGL markdown mirror diffed field
by field against the corpus) was retired at the owner's direction: the
repository's own corpus is the canonical SRD transcription, and the external
clone is no longer a dependency of any tool or test. The retirement is
recorded in CANON-AUDIT.md and HISTORY.md.
"""
import json
import re
import sys
from pathlib import Path

if __package__:
    from .organize_core import canon_paths
else:
    from organize_core import canon_paths


def canon_lines(file_name):
    """A canon file's lines: a real path as given, else the book folders."""
    path = Path(file_name)
    if path.exists():
        return path.read_text(encoding='utf-8').splitlines()
    return canon_paths()[file_name].read_text(encoding='utf-8').splitlines()

try:
    from . import statblock_fields
    from . import statblock_file
    from . import pack_animals
except ImportError:  # bare-import fallback
    import statblock_fields
    import statblock_file
    import pack_animals


# The transcribed monster files the audit covers, in intake order. A new
# Monster Manual file joins this list the moment it lands.
FILES = ('ELEMENTALS.txt', 'OUTSIDERS.txt', 'ANIMALS.txt', 'FEY.txt', 'VERMIN.txt',
         'BEASTS OF BURDEN.txt', 'WAR MOUNTS.txt', 'UNUSUAL MOUNTS.txt')



# The DM's mount-sheet files: label + indented-value sheet format, not the
# tab-label statblock layout. The name lists are the complete ordered sheet
# sets (shared with the block slicer in pack_animals), so a sheet runs to the
# next sheet's heading. Some sheets carry an alias (the SRD calls the
# warpony 'Pony, War').
MOUNT_SHEET_FILES = ('BEASTS OF BURDEN.txt', 'WAR MOUNTS.txt', 'UNUSUAL MOUNTS.txt')

MOUNT_SHEET_NAMES = {
    'BEASTS OF BURDEN.txt': pack_animals.BEAST_NAMES,
    'WAR MOUNTS.txt': pack_animals.WAR_MOUNT_NAMES,
    'UNUSUAL MOUNTS.txt': pack_animals.UNUSUAL_MOUNT_NAMES,
}

MOUNT_SHEET_ALIASES = {'Warpony': 'Pony, War'}

# Display names the printed headings may nest under inverted forms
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
    lines = canon_lines(file_name)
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
    """{block id: {'name': ..., 'alternateName': ..., 'fields': {label: value}}}
    straight from a transcribed file, through the shared parser."""
    shared, sections, creatures = statblock_file.catalog(file_name, canon_lines)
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


# Rank words the transcription may hoist to the front of a name
# ('Greater Earth Elemental'), where the printed heading may carry
# them after a comma.
_RANK_WORDS = {'fine', 'diminutive', 'tiny', 'small', 'medium', 'large', 'huge',
               'gargantuan', 'colossal', 'greater', 'elder', 'juvenile', 'adult',
               'young', 'minor', 'average', 'noble'}


def run_audit(files=FILES):
    """{'files': {file: {'blocks': n}}} with {'error': ...} for any file whose
    stat blocks fail to parse — the intake work list."""
    report = {}
    for file_name in files:
        try:
            blocks = (mount_sheet_blocks(file_name) if file_name in MOUNT_SHEET_FILES
                      else corpus_blocks(file_name))
            if not blocks:
                report[file_name] = {'error': 'the file yielded no stat blocks'}
            else:
                report[file_name] = {'blocks': len(blocks)}
        except Exception as exc:  # the parsers fail closed; the raise is the finding
            report[file_name] = {'error': f'{type(exc).__name__}: {exc}'}
    return report


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    check = '--check' in argv
    report = run_audit()
    print(json.dumps(report, indent=1))
    if check and any('error' in entry for entry in report.values()):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
