"""The orbs of dragonkind: keyed varieties and their dragon powers.

Canon (INTELLIGENT & ARTIFACTS.txt): each of the ten orbs holds the
essence of an ancient dragon of a different variety; the bearer can
dominate dragons of the keyed variety within 500 feet (as dominate
monster, DC 25 Will, spell resistance useless); the orb bestows the
dragon's AC and saving throw bonuses, replacing whatever values the
character otherwise has, unmodifiable while she keeps the orb; she is
immune to the keyed dragon's breath weapon but can herself use that
breath weapon three times per day; orbs communicate with one another's
possessors; the owner senses dragons within 10 miles (100 miles for the
keyed variety, exact location and age within 1 mile); dragonkind's enmity
is forever; and each orb has an individual power, invoked once per round
at 10th caster level. The machine owns the keyed variety, the daily
breath ledger, the domination record, and the per-round power gate; the
breath weapon's damage, the domination's duration, and the power's effect
resolve caller-side from the dragon and the verbatim power text.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action


def _orb(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('orbProfile')
    if not profile:
        raise ValueError('A supported orb of dragonkind is required')
    return item, definition, profile


def _variety(item):
    keyed = (item.get('state') or {}).get('keyedVariety')
    if not keyed:
        raise ValueError('Key the orb to one of its ten dragon varieties first')
    return keyed


def key_orb(core, inventory, instance_id, *, variety_id):
    """Bind this orb instance to one of the ten keyed dragon varieties."""
    item, definition, profile = _orb(core, inventory, instance_id)
    if variety_id not in profile['keyedVarieties']:
        raise ValueError('Choose one of the orb’s ten keyed varieties')
    if (item.get('state') or {}).get('keyedVariety'):
        raise ValueError('This orb is already keyed to a variety')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'keyedVariety'] = variety_id
    return updated, dict(keyedVariety=variety_id,
                         enmity='dragonkind’s enmity is forever, even if she '
                                'later loses the item')


def use_breath_weapon(core, inventory, encounter, actor_id, instance_id, *,
                      attempt_id, day_id, confirmed_action='standard',
                      caller_provokes=True):
    """Use the keyed dragon's breath weapon — three times per day."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the possessor’s turn')
    item, definition, profile = _orb(core, inventory, instance_id)
    variety = _variety(item)
    if confirmed_action not in ('standard', 'full-round', 'move'):
        raise ValueError('Confirm the action spent using the breath weapon')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    uses = (state.get('breathUsesByDay') or {}).get(str(day_id), 0)
    if uses >= profile['breathUsesPerDay']:
        raise ValueError(f'The breath weapon is spent today '
                         f'({profile["breathUsesPerDay"]} uses per day)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'breathUsesByDay'] = dict(state.get('breathUsesByDay') or {},
                                  **{str(day_id): uses + 1})
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   keyedVariety=variety, usesToday=uses + 1,
                   breathUsesPerDay=profile['breathUsesPerDay'],
                   breathResolution='the breath weapon of the keyed dragon — the '
                                    'caller adjudicates its damage and shape',
                   breathImmunity='the possessor is immune to the keyed dragon’s '
                                  'breath weapon (only the breath weapon)',
                   status='breath-used')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def dominate_dragon(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                    save_failed, confirmed_action='standard', caller_provokes=True):
    """Dominate a keyed-variety dragon (DC 25 Will; spell resistance useless)."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the possessor’s turn')
    item, definition, profile = _orb(core, inventory, instance_id)
    variety = _variety(item)
    if save_failed is not True:
        raise ValueError('Record the DC 25 Will save outcome — spell resistance '
                         'is no help')
    spent = spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   keyedVariety=variety, save=dict(kind='Will', dc=25,
                                                   spellResistanceUseless=True),
                   asSpell='dominate monster', rangeFt=500,
                   dominationResolution='caller-side dominate monster adjudication '
                                        'of the keyed dragon',
                   status='dominated')
    updated = deepcopy(inventory)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def invoke_orb_power(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                     confirmed_action='standard', caller_provokes=True):
    """Invoke the orb's individual power — once per round, 10th caster level."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the possessor’s turn')
    item, definition, profile = _orb(core, inventory, instance_id)
    variety = _variety(item)
    powers = profile['individualPowers']
    if variety not in powers['byOrb']:
        raise ValueError(f'The keyed variety {variety!r} has no individual power '
                         f'row')
    if confirmed_action not in ('standard', 'full-round', 'move'):
        raise ValueError('Confirm the action spent invoking the power')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    now_seconds = encounter['startSeconds']
    last_seconds = state.get('powerTurnSeconds')
    if last_seconds is not None and now_seconds - last_seconds < 6:
        raise ValueError('The individual power can be invoked only once per '
                         'round (a round is 6 seconds)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'powerTurnSeconds'] = now_seconds
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   keyedVariety=variety, powerText=powers['byOrb'][variety]['text'],
                   casterLevel=10, oncePerRound=True,
                   powerResolution='caller-side adjudication of the verbatim '
                                   'power text',
                   status='invoked')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
