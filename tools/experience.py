"""Runtime access to the typed experience-award and encounter-level rules.

This module reads only ``dnd-core.json`` (the core-first boundary; see
core-first-design.md and tools/test_core_first_boundary.py). The arithmetic
lives in the pure experience_rules module; everything here either loads the
core or binds the typed ``mechanics.experienceAwards`` /
``mechanics.encounterLevels`` catalogs to it. Nothing re-derives canon.

Workflow entry points: `experience_awards` (the six-step procedure over a
defeated group and a party), `award_for` (one printed award cell - the DMG
Table 2-6 at levels 1-20 with fractional CRs and the CR-above-20 extension,
the epic ELH Table 3-9 at levels 21st-40th, and the printed epic formulas
above the printed ranges), `creature_count_options` (encounter selection:
how many of a given CR make an EL - Table 3-1 at EL 20 and below, the epic
Table 3-8 above), and `encounter_levels_for_group` / `mixed_pair_for_el` /
`encounter_level_by_doubling` (group ELs). `encounter_difficulty` maps EL vs
party level to a Table 3-2 id.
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


def _epic_experience_rows():
    return _core()['mechanics']['epicExperienceAwards']['table']['rows']


def _epic_formula():
    return _core()['mechanics']['epicExperienceAwards']['formula']


def _award_rows():
    """Table 2-6 rows plus the epic Table 3-9 rows (one row per level)."""
    return _experience_rows() + _epic_experience_rows()


def _encounter_rows():
    return _core()['mechanics']['encounterLevels']['table']['rows']


def _epic_encounter_rows():
    return _core()['mechanics']['epicEncounterNumbers']['table']['rows']


def _epic_any_row():
    return next(r for r in _epic_encounter_rows() if r['partyLevel'] == 'Any')


def _encounter_rows_for(el):
    """Encounter rows covering ``el``: the printed rows, or the printed 'Any' row.

    Table 3-8 prints rows 21st-30th and 40th; other epic levels instantiate
    its 'Any' row (printed EL-relative cells), so nothing is invented.
    """
    rows = _encounter_rows() + _epic_encounter_rows()
    if el >= 21 and not any(r.get('encounterLevel') == el for r in rows):
        rows = rows + [rules.instantiate_epic_row(_epic_any_row(), el)]
    return rows


def _difficulty_bands():
    return _core()['mechanics']['encounterLevels']['difficulty']['elBandsRelativeToPartyLevel']


def experience_catalog():
    """The typed mechanics.experienceAwards catalog."""
    return _core()['mechanics']['experienceAwards']


def encounter_levels_catalog():
    """The typed mechanics.encounterLevels catalog."""
    return _core()['mechanics']['encounterLevels']


def epic_experience_catalog():
    """The typed mechanics.epicExperienceAwards catalog (ELH Table 3-9)."""
    return _core()['mechanics']['epicExperienceAwards']


def epic_encounter_numbers_catalog():
    """The typed mechanics.epicEncounterNumbers catalog (ELH Table 3-8)."""
    return _core()['mechanics']['epicEncounterNumbers']


def award_for(level, cr):
    """Base XP for one character of ``level`` for one monster of ``cr``.

    Reads the printed cell (DMG Table 2-6 at levels 1-20, epic ELH Table 3-9
    at 21st-40th) or the printed epic formulas above the printed ranges.
    """
    return rules.base_award(_award_rows(), level, cr, formula=_epic_formula())


def row_bounds(level):
    """Printed minimum and maximum base awards for a character level row."""
    return rules.award_bounds(_award_rows(), level)


def experience_awards(monsters, party_levels):
    """Per-character XP awards for a defeated group (the printed six-step procedure)."""
    return rules.character_awards(_award_rows(), monsters, party_levels,
                                  formula=_epic_formula())


def creature_count_options(el, cr):
    """Encounter selection: count bands of ``cr`` monsters that make ``el``.

    Table 3-1 at EL 20 and below; the epic Table 3-8 (printed rows, or its
    'Any' row) above.
    """
    return rules.count_bands_for_el(_encounter_rows_for(el), el, cr)


def encounter_levels_for_group(count, cr):
    """ELs at which a uniform group of ``count`` monsters of ``cr`` sits.

    Table 3-1 cells at EL 20 and below and the epic Table 3-8 above (its
    'Any' row covers epic levels without a printed row).
    """
    rows = _encounter_rows() + _epic_encounter_rows()
    els = rules.el_options_for_group(rows, count, cr)
    for el in rules.el_options_from_any_row(_epic_any_row(), count, cr):
        if el >= 21 and el not in els and not any(
                r.get('encounterLevel') == el for r in rows):
            els.append(el)
    return sorted(els)


def encounter_level_by_doubling(count, cr):
    """The printed doubling rule for same-CR groups (not for CR 1 or lower)."""
    return rules.el_by_doubling(count, cr)


def mixed_pair_for_el(el):
    """The Mixed Pair column (Table 3-1 below 21, epic Table 3-8 above)."""
    return rules.mixed_pair_for_el(_encounter_rows_for(el), el)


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
