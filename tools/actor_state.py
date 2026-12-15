"""One confirmed actor state: spell instances plus conditions, projected to a sheet.

The facade owns the apply/sweep/project cycle so callers keep one state record
instead of re-implementing the effect-state to derived-stats glue. Inventory
stays in its own ledger; pass it through on projection. Conditions live in the
state, not in per-call options, so the caller cannot project a sheet that
silently disagrees with the confirmed conditions. The ability-damage ledger
(poison and disease machines write it here) lives in the state too and reduces
the projected scores; the same agreement rule holds for it.
"""

from .derived_stats import derive_sheet, sheet_inputs
from .effect_state import active_spells, apply_spell

_CLOCK_EXP_KINDS = ('initiative', 'elapsed')


def new_state():
    """Empty confirmed state for one actor."""
    return dict(spellInstances=[], conditionIds=[], abilityDamage={})


def copy_state(state):
    return dict(state, spellInstances=list(state['spellInstances']),
                conditionIds=list(state['conditionIds']),
                abilityDamage=dict(state.get('abilityDamage', {})))


def _check_time_mode(instances, now):
    """Spell instances and `now` must use the same time mode."""
    for instance in instances:
        expiry = instance.get('expiry', {})
        clock_mode = expiry.get('kind') in _CLOCK_EXP_KINDS
        if isinstance(now, dict) != clock_mode:
            raise ValueError('Spell instances and now must use the same time mode (clock or rounds)')


def apply_cast(state, core, spell_id, caster_level, now, roll_die, **confirmation):
    """Apply one confirmed cast; duplicate active castings still fail closed."""
    out = copy_state(state)
    out['spellInstances'] = apply_spell(state['spellInstances'],
                                        core['effects']['spellEffectsBySpellId'],
                                        spell_id, caster_level, now, roll_die, **confirmation)
    return out


def set_conditions(state, core, condition_ids):
    """Replace the confirmed condition list; unknown condition ids fail closed."""
    known = {record['id'] for record in core['effects']['conditions']}
    unknown = sorted(set(condition_ids) - known)
    if unknown:
        raise ValueError(f'Unknown conditions: {unknown}')
    out = copy_state(state)
    out['conditionIds'] = list(dict.fromkeys(condition_ids))
    return out


def sweep_expired(state, now=None):
    """Drop expired spell instances; return (swept state, expired spell ids)."""
    instances = state['spellInstances']
    if now is None:
        if instances:
            raise ValueError('Supply now (a clock dict or encounter round) to resolve active spells')
        return copy_state(state), []
    _check_time_mode(instances, now)
    kept = active_spells(instances, now)
    expired_ids = [instance['spellId'] for instance in instances if instance not in kept]
    return dict(state, spellInstances=kept), expired_ids


def _state_effects(core, swept, now):
    catalog = core['effects']['spellEffectsBySpellId']
    if now is None:
        return []
    pairs = []
    for instance in swept['spellInstances']:
        rolled = instance.get('rolled', {})
        for effect in catalog[instance['spellId']]:
            params = {'casterLevel': instance['casterLevel'],
                      'itemInstanceId': instance.get('itemInstanceId'),
                      **instance.get('choices', {})}
            key = effect.get('rollGroup') or effect['id']
            if key in rolled:
                params['rolled'] = rolled[key]
            pairs.append((effect, params))
    return pairs


def project_sheet(core, history, race_id, scores, state, *, now=None, inputs=None, **options):
    """Sweep expired casts, then derive the sheet carrying this state's effects.

    Returns (sheet, swept state, expired spell ids). Conditions and active
    effects come from the state; passing them again per call fails closed.
    """
    for taken in ('condition_ids', 'active_effects', 'ability_damage'):
        if taken in options or taken in (inputs or {}):
            raise ValueError(f'{taken} live in the actor state, not in per-call options')
    swept, expired_ids = sweep_expired(state, now)
    effects = _state_effects(core, swept, now)
    sheet = derive_sheet(core, history, race_id, scores,
                         inputs=sheet_inputs(active_effects=effects,
                                             condition_ids=swept['conditionIds'],
                                             ability_damage=swept.get('abilityDamage') or {},
                                             **(inputs or {}), **options))
    return sheet, swept, expired_ids
