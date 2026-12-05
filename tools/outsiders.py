"""OUTSIDERS.txt: the transcribed outsider stat blocks, typed for the summon
lists.

The DM transcribed fifty-six outsider blocks; the parsing itself is the
shared transcribed-statblock machinery in `statblock_file` (the same
grouped-entry convention as ANIMALS.txt and FEY.txt: all-caps title lines,
sometimes with the true name in parentheses — `BARBED DEVIL (HAMATULA)` —
tab-prefixed mixed-case titles for grouped variants, and all-caps group
intros carrying the shared prose and COMBAT text of their group). The
records land in `companions.outsidersById`; the group intros carry their
verbatim prose in `outsiderSectionsById` and the general outsider
Features/Traits header rides along as `outsiderSharedTraits`. The
parenthetical true names are kept as `alternateName` and stripped from the
display name so resolver lookups hit.
"""

try:
    from . import statblock_file
except ImportError:  # bare-import fallback
    import statblock_file

FILE = 'OUTSIDERS.txt'


def catalog(lines):
    """Parse OUTSIDERS.txt into (shared, sections, creatures)."""
    return statblock_file.catalog(FILE, lines)
