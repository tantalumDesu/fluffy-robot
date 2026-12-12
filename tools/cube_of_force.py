"""The cube of force: the face screens and their charge accounting.

Canon (WONDROUS ITEMS.txt): the cube has 36 charges renewed each day; the
possessor presses one face to activate a screen or deactivate the device;
each effect costs its stated charges per minute (or portion) of operation;
the possessor's speed is limited to the face's maximum; attacks dealing
more than 30 points of damage drain 1 charge per 10 points beyond 30;
the listed spells drain extra charges and cannot be cast into or out of
the cube. The machine owns the charge pool (renewed on the campaign day),
the face transaction (one screen at a time, the initial minute's cost
drained, the speed cap recorded), and the drain record — the caller drains
further minutes and reports the damage and spell drains.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action

_FACE_COSTS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 6, 6: 0}


def _cube(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('cubeOfForceProfile')
    if not profile:
        raise ValueError('A supported force cube is required')
    return item, definition, profile


def _charges(item, day_id):
    state = item.get('state') or {}
    pool = state.get('chargePool') or {}
    if pool.get('dayId') != day_id:
        return None  # renew
    return pool.get('charges')


def press_face(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
               face_id, day_id, confirmed_action='standard'):
    """Activate a face's screen (or deactivate on face 6 / the active face)."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the possessor\'s turn')
    item, definition, profile = _cube(core, inventory, instance_id)
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The cube must be carried by the possessor')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent pressing the face')
    if face_id not in _FACE_COSTS:
        raise ValueError('Choose a face 1–6 from the cube\'s table')
    faces = {f['face']: f for f in profile['facesById']}
    charges = _charges(item, day_id)
    if charges is None:
        charges = profile['chargesPerDay']
    state = item.get('state') or {}
    pool = state.get('chargePool') or {}
    active = pool.get('activeFace')
    cost = _FACE_COSTS[face_id]
    deactivating = face_id == 6 or face_id == active
    if not deactivating and charges < cost:
        raise ValueError(f'Face {face_id} costs {cost} charges — '
                         f'{charges} remain today')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    item_state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    remaining = charges - (0 if deactivating else cost)
    new_active = None if deactivating else face_id
    item_state['chargePool'] = dict(dayId=day_id, charges=remaining,
                                    activeFace=new_active)
    face = faces[face_id]
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   faceId=face_id, effect=face['effect'],
                   chargeCost=cost, chargesRemaining=remaining,
                   activeFace=new_active,
                   deactivated=deactivating,
                   maxSpeed=face['maxSpeed'] if not deactivating else None,
                   minutesBilled=1,
                   maintenanceNote='each further minute (or portion) of operation '
                                   'drains the face\'s cost again — the caller '
                                   'drains it',
                   status='deactivated' if deactivating else 'screen-up')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def drain_charges(core, inventory, instance_id, *, charges, reason, day_id):
    """Record damage or spell drains against the day's pool."""
    item, definition, profile = _cube(core, inventory, instance_id)
    if type(charges) is not int or charges < 1:
        raise ValueError('A drain is a positive whole number of charges')
    if not isinstance(reason, str) or not reason:
        raise ValueError('Record what drained the charges')
    state = item.get('state') or {}
    pool = state.get('chargePool') or {}
    if pool.get('dayId') != day_id:
        charges_now = profile['chargesPerDay']
    else:
        charges_now = pool.get('charges')
    if charges_now is None:
        charges_now = profile['chargesPerDay']
    if charges > charges_now:
        raise ValueError(f'The drain exceeds today\'s pool ({charges_now} charges '
                         f'remain)')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'chargePool'] = dict(dayId=day_id, charges=charges_now - charges,
                             activeFace=pool.get('activeFace'))
    report = dict(drained=charges, reason=reason,
                  chargesRemaining=charges_now - charges, dayId=day_id)
    if charges_now - charges <= 0:
        updated['itemsByInstanceId'][instance_id]['state']['chargePool'][
            'activeFace'] = None
        report['poolEmpty'] = True
    return updated, report
