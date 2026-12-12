"""The bracelet of friends: keyed charms call willing travelers.

Canon (WONDROUS ITEMS.txt): the silver charm bracelet carries four charms
when created; the owner designates one person known to him per charm (a
standard action, lasting forever or until changed); when a charm is
grasped and the keyed individual's name is spoken, that person is called
to the spot along with his or her gear (a standard action), as long as
owner and called person are on the same plane; the keyed individual knows
who is calling; the bracelet functions only on willing travelers; once a
charm is activated it disappears; charms separated from the bracelet are
worthless. The machine types the keying and calling transactions — the
prose pins both at the standard action; the willingness and same-plane
facts are confirmed; the transport itself stays caller-side, and the
consumed charm leaves the bracelet's state.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action


def _bracelet(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('charmProfile')
    if not profile:
        raise ValueError('A supported charm bracelet is required')
    return item, profile


def _turn(encounter, actor_id):
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the owner\'s turn')


def _carried(item, actor_id):
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The bracelet must be carried by the owner')


def _charms(item):
    state = item.get('state') or {}
    charms = state.get('charms')
    if charms is None:
        return None
    return charms


def _updated_charms(updated, instance_id, charms):
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['charms'] = charms


def key_charm(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
              charm_index, keyed_person_id, keyed_name):
    """Designate one known person for one charm; re-keying replaces."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    _turn(encounter, actor_id)
    item, profile = _bracelet(core, inventory, instance_id)
    _carried(item, actor_id)
    charms = _charms(item)
    if charms is None:
        charms = [dict(charmId=i, keyedPersonId=None, keyedName=None)
                  for i in range(profile['charmsCount'])]
    if not 0 <= charm_index < len(charms):
        raise ValueError(f'Choose a charm index 0–{len(charms) - 1}')
    if not isinstance(keyed_person_id, str) or not keyed_person_id or \
            not isinstance(keyed_name, str) or not keyed_name:
        raise ValueError('Name the keyed person (the person known to the owner)')
    charms[charm_index] = dict(charmId=charm_index, keyedPersonId=keyed_person_id,
                               keyedName=keyed_name)
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(inventory)
    _updated_charms(updated, instance_id, charms)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   transaction='key', charmId=charm_index,
                   keyedPersonId=keyed_person_id, keyedName=keyed_name,
                   lastsText=profile['keying']['lastsText'], status='keyed')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def call_charm(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
               charm_index, willing_confirmed, same_plane_confirmed):
    """Grasp a keyed charm and speak the name; the charm disappears."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    _turn(encounter, actor_id)
    item, profile = _bracelet(core, inventory, instance_id)
    _carried(item, actor_id)
    charms = _charms(item)
    if charms is None:
        charms = [dict(charmId=i, keyedPersonId=None, keyedName=None)
                  for i in range(profile['charmsCount'])]
    if not 0 <= charm_index < len(charms):
        raise ValueError('Choose a charm the bracelet still carries')
    charm = charms[charm_index]
    if charm.get('keyedPersonId') is None:
        raise ValueError('Key the charm to a person before calling')
    if willing_confirmed is not True:
        raise ValueError('Confirm the keyed traveler is willing — the bracelet '
                         'functions only on willing travelers')
    if same_plane_confirmed is not True:
        raise ValueError('Confirm the owner and the called person are on the '
                         'same plane')
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(inventory)
    remaining = [c for c in charms if c['charmId'] != charm_index]
    _updated_charms(updated, instance_id, remaining)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   transaction='call', charmId=charm_index,
                   keyedPersonId=charm['keyedPersonId'], keyedName=charm['keyedName'],
                   arrivesWithGear=True, knowsCallerText=profile['knowsCallerText'],
                   charmConsumed=True, charmsRemaining=len(remaining),
                   worldResolution='caller-side — the keyed traveler and her gear '
                                   'are brought to the owner\'s spot',
                   status='called')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
