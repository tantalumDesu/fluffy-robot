"""The four elemental-command rings' activation machine.

The rings ride their `elementalCommandProfile` (stamped with verbatim prose
guards): a masquerade ("appears to be a ring of feather falling / meld into
stone / major ring of energy resistance (fire) / water walking") until
"fully activated (by meeting a special condition, such as single-handedly
slaying an elemental of the appropriate type or exposure to a sacred
material of the appropriate element)" — caller-adjudicated per ring, and
"it must be reactivated each time a new wearer acquires it" (the air
ring's verbatim rule; the machine applies it to all four). The common
properties (the 5-ft exclusion with the charm trade-off, the planar
attacker penalties, the DR bypass, the conversation attitudes, the −2
opposite-element save penalty) and the fire ring's activation-gated
energy-resistance grant are profile payload the caller applies — elementals
are world state, and no sheet row consumes the conditional bonuses. The
per-element powers are typed spell equivalences (every one of the 24 is
typed): the machine casts them at the rings' CL 15th through the shared
`apply_spell` path, so wearer-targeted powers (stoneskin, feather fall,
resist energy, air walk, meld into stone) land on the sheet as consumable
active effects. Cadences run on the resolved conventions: unlimited, daily
(`day_id`), and the rolling seven-day week window (shared
`prune_window_uses`). The activation action follows the ring family
baseline (a standard-action command word that does not provoke) unless the
caller confirms otherwise. Canon: POTIONS RINGS AND RODS.txt.
"""
from copy import deepcopy

try:
    from .effect_state import active_spells, apply_spell
    from .game_time import encounter_clock, spend_action
    from .item_command_word import prune_window_uses
    from .item_custody import equipment_for
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from effect_state import active_spells, apply_spell
    from game_time import encounter_clock, spend_action
    from item_command_word import prune_window_uses
    from item_custody import equipment_for

_ACTIONS = ('free', 'swift', 'move', 'standard', 'full-round')


def _profile(definition):
    profile = definition.get('elementalCommandProfile')
    if not profile:
        raise ValueError('An item with an elementalCommandProfile is required')
    return profile


def _activated_state(item, profile, actor_id):
    """The activation record; the air ring's per-wearer rule applies to all
    four (each ring 'must be reactivated each time a new wearer acquires
    it')."""
    state = item.get('state') or {}
    activated = state.get('elementalCommand') or {}
    if not activated.get('activated'):
        raise ValueError('The ring is not fully activated — it appears to be a '
                         f'{profile["masqueradeAs"]} until a special condition is met')
    if activated.get('activatedForActorId') != actor_id:
        raise ValueError('The ring must be reactivated each time a new wearer acquires '
                         'it')
    return state


def _worn(inventory, actor_id, instance_id):
    return any(e['instanceId'] == instance_id
               for e in equipment_for(inventory, actor_id))


def _day_usage(state, power_id, day_id, amount):
    usage = (state.setdefault('powerUsageById', {})
             .setdefault(power_id, {}))
    if usage.get('dayId') != day_id:
        usage = dict(dayId=day_id, uses=0)
        state['powerUsageById'][power_id] = usage
    if usage['uses'] >= amount:
        raise ValueError(f'The power of {power_id} has no daily uses remaining '
                         f'({amount} per day)')
    usage['uses'] += 1
    return usage


def _week_usage(state, power_id, now_seconds, amount):
    usage = (state.setdefault('powerUsageById', {})
             .setdefault(power_id, {}))
    week_uses = prune_window_uses(usage.get('weekUses') or [], now_seconds)
    if len(week_uses) >= amount:
        raise ValueError(f'The power of {power_id} has no weekly uses remaining '
                         f'({amount} per rolling seven-day window)')
    week_uses.append(dict(gameSeconds=now_seconds))
    usage['weekUses'] = week_uses
    return usage


def activate_ring(core, inventory, actor_id, instance_id, *, attempt_id,
                  condition_confirmed):
    """Fully activate the ring for this wearer; the caller persists the
    returned state.

    The special condition ("single-handedly slaying an elemental of the
    appropriate type or exposure to a sacred material of the appropriate
    element") is caller-adjudicated — confirm it with `condition_confirmed`.
    The masquerade ends: the ring's full powers (and its saving-throw
    penalty) apply from here on, and the activation binds to this wearer.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('No such ring instance')
    profile = _profile(core['inventory']['itemsById'][item['itemId']])
    if not condition_confirmed:
        raise ValueError('Confirm the special activation condition (slaying an '
                         'elemental of the attuned type single-handedly, or exposure '
                         'to a sacred material of that element)')
    state = item.get('state') or {}
    activated = state.get('elementalCommand') or {}
    if activated.get('activated') and activated.get('activatedForActorId') == actor_id:
        raise ValueError('The ring is already fully activated for this wearer')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'elementalCommand'] = dict(activated=True, activatedForActorId=actor_id)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], element=profile['element'],
                   status='fully-activated', masqueradeEnded=profile['masqueradeAs'],
                   savePenaltyNowApplies=profile['savePenalty'],
                   reactivationPerNewWearer=profile['reactivationPerNewWearer'])
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def attempt_charm(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  target_elemental_id, target_save_succeeded, confirmed_action,
                  caller_provokes):
    """Forego the absolute protection and attempt to charm one elemental of
    the attuned plane (as charm monster, Will DC 17 negates); the caller
    persists the returned state and adjudicates the charmed elemental.

    The target is world state — the caller rolls its Will save and confirms
    the outcome. On a failed save the absolute protection is lost
    permanently and no further charm attempt can be made; on a success the
    elemental is charmed (caller-adjudicated) and the protection against
    the plane's other elementals stands.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('No such ring instance')
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    _activated_state(item, profile, actor_id)
    if not _worn(inventory, actor_id, instance_id):
        raise ValueError('Wear the ring to trade its protection for a charm attempt')
    state = item.get('state') or {}
    if (state.get('elementalCommand') or {}).get('absoluteProtectionLost'):
        raise ValueError('The absolute protection is already lost — no further '
                         'attempt at charming can be made')
    if confirmed_action not in _ACTIONS:
        raise ValueError('Confirm the charm attempt\'s action (the family baseline is a '
                         'standard action)')
    if not isinstance(caller_provokes, bool):
        raise ValueError('Confirm whether the charm attempt provokes (the corpus\'s AoO '
                         'table is untranscribed)')
    updated = deepcopy(inventory)
    ring_state = (updated['itemsByInstanceId'][instance_id]
                  .setdefault('state', {}).setdefault('elementalCommand', {}))
    if target_save_succeeded:
        ring_state['absoluteProtectionLost'] = True
        status = 'protection-lost'
    else:
        status = 'charmed'
    receipt = dict(attemptId=attempt_id, actorId=actor_id,
                   itemInstanceId=instance_id, itemId=item['itemId'],
                   targetElementalId=target_elemental_id,
                   spellId=profile['charm']['spellId'],
                   save=dict(profile['charm']['will'], modifier=0, appliedTo='the '
                              'charmed elemental'), status=status,
                   action=confirmed_action, provokes=caller_provokes,
                   absoluteProtection=ring_state.get('absoluteProtectionLost',
                                                     'foregone for the attempt — intact '
                                                     'on success'),
                   resolution='caller-adjudicated — elementals are world state')
    if status == 'protection-lost':
        receipt['permanentLoss'] = 'no further attempt at charming can be made'
    spent = spend_action(encounter, confirmed_action)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def cast_power(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
               power_id, confirmed_action='standard', caller_provokes=False,
               day_id=None, now_seconds=None, active_effects=(), choices=None,
               roll_die=None):
    """Cast one of the ring's per-element powers; the caller persists the
    returned state and the returned active-effect list.

    The power is the typed spell at the ring's CL 15th through the shared
    `apply_spell` path — wearer-targeted powers land on the sheet as
    consumable active effects. Cadences follow the prose rows: unlimited,
    daily (`day_id`), and the rolling seven-day week window
    (`now_seconds`). Powers with a fixed energy type (the air ring's
    resist energy, electricity) pin that choice. The activation action
    follows the ring family baseline unless the caller confirms otherwise.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('No such ring instance')
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    state = _activated_state(item, profile, actor_id)
    if not _worn(inventory, actor_id, instance_id):
        raise ValueError('Wear the ring to use its powers')
    power = profile['variantPowersById'].get(power_id)
    if not power:
        raise ValueError(f'The {profile["element"]} ring\'s powers are: '
                         f'{sorted(profile["variantPowersById"])}')
    if confirmed_action not in _ACTIONS:
        raise ValueError('Confirm the activation action (the ring family baseline is a '
                         'standard action that does not provoke)')
    if not isinstance(caller_provokes, bool):
        raise ValueError('Confirm whether the cast provokes (the corpus\'s AoO table is '
                         'untranscribed)')
    catalog = core['effects']['spellEffectsBySpellId']
    spell_id = power['spellId']
    if spell_id not in catalog:
        raise ValueError(f'The power\'s spell has no typed effects: {spell_id}')
    cadence = power['cadence']
    working_state = deepcopy(state)
    if cadence['kind'] == 'per-day':
        if type(day_id) is not int or day_id < 0:
            raise ValueError('A daily power needs the campaign day number')
        _day_usage(working_state, power_id, day_id, cadence['amount'])
    elif cadence['kind'] == 'per-week':
        if type(now_seconds) is not int or now_seconds < 0:
            raise ValueError('A weekly power needs the current campaign clock position '
                             'in game seconds')
        _week_usage(working_state, power_id, now_seconds, cadence['amount'])
    power_choices = dict(choices or {})
    if power.get('fixedEnergyType'):
        if power_choices.get('energyType') not in (None, power['fixedEnergyType']):
            raise ValueError(f'This ring\'s resist energy is fixed to '
                             f'{power["fixedEnergyType"]}')
        power_choices['energyType'] = power['fixedEnergyType']
    clock = encounter_clock(encounter)
    effects = apply_spell(list(active_effects), catalog, spell_id, profile['casterLevel'],
                          clock, roll_die, choices=power_choices or None)
    new_instance = len(effects) > len(active_spells(list(active_effects), clock))
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'powerUsageById'] = working_state.get('powerUsageById', {})
    receipt = dict(attemptId=attempt_id, actorId=actor_id,
                   itemInstanceId=instance_id, itemId=item['itemId'],
                   powerId=power_id, spellId=spell_id,
                   casterLevel=profile['casterLevel'], action=confirmed_action,
                   provokes=caller_provokes, cadence=cadence,
                   wearerOnly=power['wearerOnly'],
                   status='applied' if new_instance else 'instantaneous-caller-side',
                   element=profile['element'])
    spent = spend_action(encounter, confirmed_action)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt
