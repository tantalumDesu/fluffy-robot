"""The crystal ball's scrying sensor machine (all five variants).

The scrying spell is typed in full — its `scrying-sensor` operation carries
the knowledge/connection save modifiers, the sensor's surroundings and
follow speed, the through-sensor spell list, the 24-hour successful-save
lockout, and the counter tasks. The crystal ball is the runtime that rides
it: "a character can use the device to see over virtually any distance or
into other planes of existence, as with the spell scrying (Will DC 16
negates)". The scrying cast is the spell's 1-hour ritual (caller-timed —
it sits outside the round machinery); the target's Will save against DC 16
carries the typed knowledge/connection modifiers, and the caller resolves
it (targets are world state, no sheet consumes numbers). On a failed save
the sensor is live for the typed duration at the ball's CL 10th (10
minutes); on a success the scryer is locked out of that target for 24
hours. The variant powers — see invisibility, detect thoughts (Will DC 13
negates), telepathy with its once-per-day suggestion (Will DC 14
negates), and true seeing — work "through the crystal ball on the target
viewed", so they require a live sensor and resolve caller-side as
recorded payloads. Canon: WONDROUS ITEMS.txt (the crystal ball entry).
"""
from copy import deepcopy

try:
    from .game_time import encounter_clock, expiry_at
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from game_time import encounter_clock, expiry_at

_KNOWLEDGE_MODIFIERS = {'none': 10, 'secondhand': 5, 'firsthand': 0, 'familiar': -5}
_CONNECTION_MODIFIERS = {'likeness-or-picture': -2, 'possession-or-garment': -4,
                         'body-part-etc': -10}
_OTHER_PLANE_MODIFIER = 5


def _profile(definition):
    profile = definition.get('scryingProfile')
    if not profile:
        raise ValueError('An item with a scryingProfile is required')
    return profile


def _prune(state, now):
    """Drop expired windows: lockouts store the expiry directly, sensors
    wrap it in a record."""
    for key in ('sensorsByTargetId', 'scryingLockoutsByTargetId'):
        windows = state.get(key) or {}
        for target_id, window in list(windows.items()):
            expiry = window.get('expiry', window) if isinstance(window, dict) else window
            if now >= expiry['gameSeconds']:
                del windows[target_id]


def save_modifier(knowledge_level, connection=None, other_plane=False):
    """The typed scrying save modifier for the target's Will save."""
    if knowledge_level not in _KNOWLEDGE_MODIFIERS:
        raise ValueError(f'Knowledge level is one of: {sorted(_KNOWLEDGE_MODIFIERS)}')
    if knowledge_level == 'none' and connection is None:
        raise ValueError('The scrying attempt fails with no knowledge unless a '
                         'connection is present')
    if connection is not None and connection not in _CONNECTION_MODIFIERS:
        raise ValueError(f'A connection is one of: {sorted(_CONNECTION_MODIFIERS)}')
    total = _KNOWLEDGE_MODIFIERS[knowledge_level]
    if connection:
        total += _CONNECTION_MODIFIERS[connection]
    if other_plane:
        total += _OTHER_PLANE_MODIFIER
    return total


def scry(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
         target_creature_id, knowledge_level, connection=None, other_plane=False,
         target_save_succeeded, ritual_completed=False):
    """Attempt the ball's scrying on one target; the caller persists the
    returned state.

    The cast is the scrying spell's 1-hour ritual — confirm it with
    `ritual_completed` (the caller times it; it sits outside the round
    machinery). The machine computes the target's typed save modifier
    (knowledge + connection + other plane) against the ball's DC 16; the
    caller rolls the target's Will save and confirms the outcome with
    `target_save_succeeded`. A successful save locks the scryer out of that
    target for 24 hours (typed); a failed save puts a sensor on the target
    for the typed duration at the ball's CL (10 minutes) — one sensor per
    target at a time. The receipt carries the typed sensor facts (10-foot
    surroundings, 150-foot follow speed, full visual acuity, the
    through-sensor spell list at 5% per caster level) and the counter tasks
    for the target's caller-side adjudication.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('No such crystal ball instance')
    profile = _profile(core['inventory']['itemsById'][item['itemId']])
    if not ritual_completed:
        raise ValueError('The scrying cast is the spell\'s 1-hour ritual — confirm it '
                         'when completed')
    modifier = save_modifier(knowledge_level, connection, other_plane)
    clock = encounter_clock(encounter)
    now = clock['gameSeconds']
    state = deepcopy(inventory)['itemsByInstanceId'][instance_id].setdefault('state', {})
    _prune(state, now)
    lockouts = state.setdefault('scryingLockoutsByTargetId', {})
    if target_creature_id in lockouts:
        raise ValueError(f'The scryer cannot attempt to scry {target_creature_id} again '
                         'for 24 hours after a successful save')
    sensors = state.setdefault('sensorsByTargetId', {})
    if target_creature_id in sensors:
        raise ValueError('One sensor per target — let the current one expire or end it '
                         'caller-side before scrieing again')
    if target_save_succeeded:
        window = expiry_at(clock, 'hour', profile['successfulSaveLockoutHours'])
        state['scryingLockoutsByTargetId'][target_creature_id] = window
        receipt = dict(attemptId=attempt_id, actorId=actor_id,
                       itemInstanceId=instance_id, itemId=item['itemId'],
                       targetCreatureId=target_creature_id, saveModifier=modifier,
                       save=dict(dc=profile['willDc'], modifier=modifier,
                                 mode='negates'), status='saved',
                       lockout=window,
                       lockoutNote=f'no further scrying attempts against '
                                   f'{target_creature_id} for 24 hours')
    else:
        window = expiry_at(clock, 'minute',
                           profile['durationMinutesPerLevel'] * profile['casterLevel'])
        state['sensorsByTargetId'][target_creature_id] = dict(
            startedAt=now, expiry=window)
        receipt = dict(attemptId=attempt_id, actorId=actor_id,
                       itemInstanceId=instance_id, itemId=item['itemId'],
                       targetCreatureId=target_creature_id, saveModifier=modifier,
                       save=dict(dc=profile['willDc'], modifier=modifier,
                                 mode='negates'), status='sensor-live',
                       sensor=dict(targetCreatureId=target_creature_id,
                                   startedAt=now, expiry=window,
                                   effect=core['effects']['spellEffectsBySpellId']
                                   [profile['sensorEffectId']][0]))
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state'] = state
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def use_ball_power(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                   power_id, target_creature_id=None, day_id=None):
    """Use a variant power through the ball on the target viewed; the caller
    persists the returned state.

    A power works only while a sensor on the target is live ("powers that
    can be used through the crystal ball on the target viewed"). The receipt
    records the typed spell reference and the variant's save where the prose
    states one (detect thoughts DC 13; the telepathy ball's once-per-day
    suggestion DC 14) — the remote outcome is caller-adjudicated (targets
    are world state, no sheet consumes numbers). The telepathy channel
    itself carries no save and no stated cap.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('No such crystal ball instance')
    profile = _profile(core['inventory']['itemsById'][item['itemId']])
    power = profile['variantPowersById'].get(power_id)
    if not power:
        raise ValueError(f'This ball\'s powers are: {sorted(profile["variantPowersById"])}')
    clock = encounter_clock(encounter)
    now = clock['gameSeconds']
    state = deepcopy(inventory)['itemsByInstanceId'][instance_id].setdefault('state', {})
    _prune(state, now)
    sensors = state.get('sensorsByTargetId') or {}
    if target_creature_id is None:
        live = sorted(sensors)
        raise ValueError(f'Name the target viewed — live sensors: {live}')
    if target_creature_id not in sensors:
        raise ValueError(f'No live sensor on {target_creature_id} — scry first')
    usage = state.setdefault('powerUsageById', {}).setdefault(power_id, {'uses': {}})
    if power.get('oncePerDay'):
        if type(day_id) is not int or day_id < 0:
            raise ValueError('A once-per-day power needs the campaign day number')
        if usage['uses'].get('dayId') == day_id:
            raise ValueError(f'The power of {power_id} has no daily uses remaining')
        usage['uses'] = dict(dayId=day_id, used=True)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state'] = state
    receipt = dict(attemptId=attempt_id, actorId=actor_id,
                   itemInstanceId=instance_id, itemId=item['itemId'],
                   powerId=power_id, targetCreatureId=target_creature_id,
                   sensorExpiry=sensors[target_creature_id]['expiry'],
                   spellId=power.get('spellId'), casterLevel=profile['casterLevel'],
                   save=power.get('will'), channel=power.get('channel'),
                   status='caller-adjudicated')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt
