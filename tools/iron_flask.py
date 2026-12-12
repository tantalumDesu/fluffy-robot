"""The iron flask: the planar capture and its commanded service.

Canon (WONDROUS ITEMS.txt): speaking the command word forces any creature
from another plane into the container if it fails a DC 19 Will save, at 60
feet; only one creature at a time is contained; loosing the stopper frees
the captured creature; the command word can be given only once per day.
If the one freeing the captive speaks the command word, the creature is
forced to serve for 1 hour; freed without it, the creature acts on its
natural inclinations (usually attacking the user). Forcing the same
creature in a second time grants it a +2 saving-throw bonus and makes it
hostile. A newly discovered bottle rolls the verbatim d% contents table.
The machine types the capture transaction (the save outcome confirmed
caller-side, the once-per-day gate on the campaign day, the one-captive
state, the second-attempt bonus and hostility recorded) and the freeing
transaction (the commanded service recorded; the creature's behavior and
service stay caller-side).
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action


def _flask(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('flaskProfile')
    if not profile:
        raise ValueError('A supported capture flask is required')
    return item, definition, profile


def _captive(item):
    return (item.get('state') or {}).get('captive')


def capture_creature(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                     target_id, save_failed, day_id, second_attempt=False,
                     confirmed_action='standard'):
    """Force a planar creature in; the save outcome is confirmed caller-side."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the commanding user\'s turn')
    item, definition, profile = _flask(core, inventory, instance_id)
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The flask must be carried by the commanding user')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent giving the command word')
    if save_failed is not True:
        raise ValueError('Record the DC 19 Will save outcome — the capture forces '
                         'the creature in only when it fails')
    if _captive(item) is not None:
        raise ValueError('Only one creature at a time can be so contained')
    prior = (item.get('state') or {}).get('priorCaptives') or []
    if second_attempt and target_id not in prior:
        raise ValueError('The +2 second-attempt bonus applies only to a creature '
                         'the flask held before')
    if not second_attempt and target_id in prior:
        raise ValueError('Forcing the same creature in a second time needs '
                         'second_attempt=True (it gains +2 and is hostile)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    state['captive'] = dict(
        targetId=target_id,
        secondAttempt=dict(bonus=2, hostile=True) if second_attempt else None,
        capturedAtText=profile['rangeText'])
    state.setdefault('priorCaptives', list(prior))
    if target_id not in state['priorCaptives']:
        state['priorCaptives'].append(target_id)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   targetId=target_id, save=dict(kind='Will', dc=19, mode='failed'),
                   rangeText=profile['rangeText'], dayId=day_id,
                   secondAttemptBonus=2 if second_attempt else None,
                   hostile=second_attempt, status='captured')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def free_creature(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  by_command_word):
    """Loose the stopper; the command word forces 1 hour of service."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the freeing user\'s turn')
    item, definition, profile = _flask(core, inventory, instance_id)
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The flask must be carried by the freeing user')
    captive = _captive(item)
    if captive is None:
        raise ValueError('The flask holds no captured creature')
    if by_command_word not in (True, False):
        raise ValueError('Confirm whether the freeing speaks the command word')
    spent = spend_action(encounter, 'free')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['captive'] = None
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   targetId=captive['targetId'],
                   byCommandWord=by_command_word,
                   service=dict(hours=1,
                                text='If the individual freeing the captured creature '
                                     'speaks the command word, the creature can be '
                                     'forced to serve for 1 hour')
                   if by_command_word else dict(
                       text='If freed without the command word, the creature acts '
                            'according to its natural inclinations (usually attacks '
                            'the user, unless it perceives a good reason not to)'),
                   serviceResolution='caller-side',
                   status='freed')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
