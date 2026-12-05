"""ANIMALS.txt: the transcribed animal stat blocks.

Thirty-three blocks — the general animals (including the aquatic and the
bear/crocodile/octopus/squid size pairs), the DINOSAUR, WHALE, and SHARK
families with their group-intro prose, and the grouped members written
twice (an all-caps display line over the tab-prefixed block title). The
parsing is the shared transcribed-statblock machinery in `statblock_file`;
the records land in `companions.animalsById`, the three group intros with
their verbatim prose in `animalSectionsById`, and the general animal
Features/Traits header in `animalSharedTraits`. These are the blocks the
summon-nature's-ally lists and the summon monster whale/octopus entries
resolve against (see `summon_creatures`).
"""

try:
    from . import statblock_file
except ImportError:  # bare-import fallback
    import statblock_file

FILE = 'ANIMALS.txt'


def catalog(lines):
    """Parse ANIMALS.txt into (shared, sections, creatures)."""
    return statblock_file.catalog(FILE, lines)
