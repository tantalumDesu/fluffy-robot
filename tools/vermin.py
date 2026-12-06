"""VERMIN.txt: the transcribed vermin stat blocks.

Thirty-seven blocks — the giant ant group (worker, soldier, queen with the
group's prose and Combat sections), the giant bees and beetles (bombardier,
fire, stag, devastation), the four swarms (centipede, locust, ruin, spider),
the monstrous centipede/scorpion/spider size ladders (tiny through colossal,
plus the devastation variant of each), and the giant praying mantis. The
parsing is the shared transcribed-statblock machinery in `statblock_file`
(the file's traits heading is the labeled 'Vermin Traits:' prose form); the
records land in `companions.verminById`, the giant-ant group intro with its
verbatim prose in `verminSectionsById`, and the type's Features/Traits header
in `verminSharedTraits`. These are the blocks the summon-nature's-ally lists
resolve against (see `summon_creatures`).

Vermin are mindless: Int carries no score (the file writes the dash as an en
dash), feats and skills are mostly absent, the swarms carry no grapple (an
em dash on the sheet, None on the record), and the swarm blocks' Special
Qualities include 'immune to weapon damage' (the Fine-swarm trait, typed as
an immunity tag with the conditional prose staying verbatim in the block
text).
"""

try:
    from . import statblock_file
except ImportError:  # bare-import fallback
    import statblock_file

FILE = 'VERMIN.txt'


def catalog(lines):
    """Parse VERMIN.txt into (shared, sections, creatures)."""
    return statblock_file.catalog(FILE, lines)
