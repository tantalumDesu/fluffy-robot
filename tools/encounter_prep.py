"""Encounter prep: compose a printed-table encounter plan before play.

The planner reads the typed encounter tables through tools/experience.py and
never invents scaling: uniform groups resolve through the printed count
bands, a lone mixed pair through the printed Mixed Pair rule, and anything
the printed tables mark unsupported (groups of thirteen or more, distinct
CRs eight or more apart, groups beyond the pair rule) comes back as
``adHoc`` with a reason — the DM decides those, exactly as the source says.

The XP preview runs the printed six-step award procedure for a sample party;
the live award at play time uses the real party levels. Recording a plan on
the ledger is a DM-side transaction; the plan is prep, not a result, and no
roll is made until the DM runs the encounter.
"""
from copy import deepcopy

from .content_provenance import _sources
from .experience import (encounter_difficulty, encounter_level_by_doubling,
                         encounter_levels_for_group, experience_awards)
from .experience_rules import parse_cr


def _cr(entry):
    """The roster entry's CR as the experience rules want it (int or Fraction)."""
    cr = parse_cr(entry['challengeRatingText'])
    return cr.numerator if cr.denominator == 1 else cr


def _resolved_roster(core, roster):
    monsters = core['companions']['monstersById']
    resolved = []
    for entry in roster:
        if not isinstance(entry, dict):
            raise ValueError('Each roster entry needs monsterId and count')
        monster_id, count = entry.get('monsterId'), entry.get('count')
        if monster_id not in monsters:
            raise ValueError(f'Unknown monster id: {monster_id!r}')
        if type(count) is not int or count < 1:
            raise ValueError(f'Monster counts must be positive integers, got {count!r}')
        record = monsters[monster_id]
        resolved.append(dict(
            monsterId=monster_id, name=record['name'], count=count,
            challengeRating=record['challengeRating'],
            challengeRatingText=record['challengeRatingText'],
            sources=_sources(record)))
    if not resolved:
        raise ValueError('An encounter needs at least one monster')
    return resolved


def _difficulty_by_el(el_options, party_level):
    out = {}
    for el in el_options:
        out[str(el)] = encounter_difficulty(el, party_level)
    return out


def prep_encounter(core, *, partyLevel, roster, partyLevels=None, notes=None):
    """Build one encounter plan from a roster of ``{monsterId, count}`` entries.

    ``partyLevel`` sets the Table 3-2 difficulty lookups; ``partyLevels``
    (defaults to ``[partyLevel]``) previews the printed XP award split.
    """
    if type(partyLevel) is not int or partyLevel < 1:
        raise ValueError('Use an explicit party level')
    if partyLevels is None:
        partyLevels = [partyLevel]
    party_levels = list(partyLevels)
    if not party_levels or any(type(level) is not int or level < 1 for level in party_levels):
        raise ValueError('Party levels must be positive integers')
    resolved = _resolved_roster(core, roster)
    plan = dict(
        partyLevel=partyLevel, partyLevels=party_levels,
        roster=resolved, elOptions=[], difficultyByEl={},
        adHoc=False, adHocReason=None,
        xpPreview=experience_awards(
            [(entry['count'], _cr(entry)) for entry in resolved],
            party_levels),
        notes=notes.strip() if isinstance(notes, str) and notes.strip() else None)

    def ad_hoc(reason):
        plan['adHoc'] = True
        plan['adHocReason'] = reason

    distinct = sorted({_cr(entry) for entry in resolved})
    try:
        if len(resolved) == 1:
            entry = resolved[0]
            plan['elOptions'] = encounter_levels_for_group(entry['count'], _cr(entry))
            if not plan['elOptions']:
                doubling = encounter_level_by_doubling(entry['count'], _cr(entry))
                plan['elOptions'] = [doubling] if doubling is not None else []
        elif len(distinct) == 2 and all(entry['count'] == 1 for entry in resolved):
            low, high = distinct
            if high - low == 2:
                from .experience import el_for_mixed_pair
                plan['elOptions'] = [el_for_mixed_pair(high, low)]
            else:
                ad_hoc('The printed Mixed Pair rule covers a leader with a companion '
                       'two CRs below; this pair is ad hoc by DM decision')
        else:
            ad_hoc('Groups beyond the printed uniform and mixed-pair rules are '
                   'ad hoc by DM decision')
    except ValueError as error:
        ad_hoc(f'The printed tables do not support this roster: {error}')
    if plan['elOptions']:
        plan['difficultyByEl'] = _difficulty_by_el(plan['elOptions'], partyLevel)
    elif not plan['adHoc']:
        ad_hoc('No printed encounter-level cell supports this roster')
    return plan


def record_encounter_prep(ledger, plan, *, reason=None):
    """Store a prep plan DM-side on the ledger; returns the next ledger state.

    The plan's roster carries each monster's provenance (resolved at prep
    time), so recording a prep also logs where the encounter's content came
    from in the campaign content log.
    """
    from .campaign_ledger import _entry, _require_ledger
    from .content_provenance import record_content

    _require_ledger(ledger)
    if not isinstance(plan, dict) or 'roster' not in plan or 'adHoc' not in plan:
        raise ValueError('Record an encounter plan built by prep_encounter')
    updated = deepcopy(ledger)
    payload = dict(plan)
    payload['reason'] = reason.strip() if isinstance(reason, str) and reason.strip() else None
    updated['encounterPreps'].append(_entry(updated, payload))
    subjects = [dict(kind='monster', id=entry['monsterId'], name=entry['name'],
                     origin='canon', sources=entry.get('sources') or ())
                for entry in plan['roster']]
    return record_content(updated, subjects=subjects, how='encounter-prep')
