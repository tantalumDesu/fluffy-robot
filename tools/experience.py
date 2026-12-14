"""Runtime access to the typed experience-award and encounter-level rules.

This module reads only ``dnd-core.json`` (the core-first boundary; see
core-first-design.md and tools/test_core_first_boundary.py). The arithmetic
lives in the pure experience_rules module; everything here either loads the
core or binds the typed ``mechanics.experienceAwards`` /
``mechanics.encounterLevels`` catalogs to it. Nothing re-derives canon.

Workflow entry points: `experience_awards` (the six-step procedure over a
defeated group and a party), `award_for` (one cell of Table 2-6, including
fractional CRs and the CR-above-20 extension), `creature_count_options`
(encounter selection: how many of a given CR make an EL), and
`encounter_levels_for_group` / `mixed_pair_for_el` / `encounter_level_by_doubling`
(group ELs). `encounter_difficulty` maps EL vs party level to a Table 3-2 id.
"""
import json
from functools import lru_cache
from pathlib import Path

try:
    from . import experience_rules as rules
except ImportError:  # bare-import fallback
    import experience_rules as rules

ROOT = Path(__file__).resolve().parent.parent
CORE_FILE = ROOT / 'dnd-core.json'


@lru_cache(maxsize=1)
def _core():
    """Load the typed experience catalogs from the generated core."""
    return json.loads(CORE_FILE.read_text(encoding='utf-8'))


def _experience_rows():
    return _core()['mechanics']['experienceAwards']['table']['rows']


def _encounter_rows():
    return _core()['mechanics']['encounterLevels']['table']['rows']


def _difficulty_bands():
    return _core()['mechanics']['encounterLevels']['difficulty']['elBandsRelativeToPartyLevel']


def experience_catalog():
    """The typed mechanics.experienceAwards catalog."""
    return _core()['mechanics']['experienceAwards']


def encounter_levels_catalog():
    """The typed mechanics.encounterLevels catalog."""
    return _core()['mechanics']['encounterLevels']


def award_for(level, cr):
    """Base XP for one character of ``level`` for one monster of ``cr`` (Table 2-6)."""
    return rules.base_award(_experience_rows(), level, cr)


def row_bounds(level):
    """Printed minimum and maximum base awards for a character level row."""
    return rules.award_bounds(_experience_rows(), level)


def experience_awards(monsters, party_levels):
    """Per-character XP awards for a defeated group (the printed six-step procedure)."""
    return rules.character_awards(_experience_rows(), monsters, party_levels)


def creature_count_options(el, cr):
    """Encounter selection: count bands of ``cr`` monsters that make ``el`` (Table 3-1)."""
    return rules.count_bands_for_el(_encounter_rows(), el, cr)


def encounter_levels_for_group(count, cr):
    """ELs at which a uniform group of ``count`` monsters of ``cr`` sits (Table 3-1)."""
    return rules.el_options_for_group(_encounter_rows(), count, cr)


def encounter_level_by_doubling(count, cr):
    """The printed doubling rule for same-CR groups (not for CR 1 or lower)."""
    return rules.el_by_doubling(count, cr)


def mixed_pair_for_el(el):
    """The Mixed Pair column of Table 3-1: (leader CR, companion CR)."""
    return rules.mixed_pair_for_el(_encounter_rows(), el)


def el_for_mixed_pair(cr_a, cr_b):
    """Mixed-pair rule: leader CR + 1 when the companion is two CRs below."""
    return rules.el_for_mixed_pair(cr_a, cr_b)


def encounter_difficulty(el, party_level):
    """Table 3-2 difficulty id ('easy', 'challenging', 'very-difficult', 'overpowering')."""
    return rules.difficulty_for(_difficulty_bands(), el, party_level)


def difficulty_mix():
    """Table 3-2 rows plus the printed difficulty descriptions (including 'Special')."""
    difficulty = encounter_levels_catalog()['difficulty']
    return {'rows': difficulty['rows'],
            'elBandsRelativeToPartyLevel': difficulty['elBandsRelativeToPartyLevel'],
            'descriptions': difficulty['descriptions']}
