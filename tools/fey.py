"""FEY.txt: the transcribed fey stat blocks.

Nine creatures — dryad, grig, hoary hunter (with its Hoary Steed mount
sub-block), leshay, nixie, nymph, pixie, and satyr (with the SATYRS AS
CHARACTERS racial-traits prose kept verbatim inside the satyr block). The
SPRITE group restates grig, nixie, and pixie with the family's shared
prose; those restatement blocks are stat-identical duplicates and are
collapsed into `shared.duplicates` rather than typed twice. The parsing is
the shared transcribed-statblock machinery in `statblock_file`; the records
land in `companions.feyById`, the sprite group prose in `feySectionsById`,
and the general fey Features/Traits header in `feySharedTraits`. These are
the blocks the summon monster fey entries (grig, nixie, pixie, satyr)
resolve against (see `summon_creatures`).
"""

try:
    from . import statblock_file
except ImportError:  # bare-import fallback
    import statblock_file

FILE = 'FEY.txt'


def catalog(lines):
    """Parse FEY.txt into (shared, sections, creatures)."""
    return statblock_file.catalog(FILE, lines)
