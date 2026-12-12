"""The Moaning Diamond: the stone-shape pool and the elder earth elemental.

Canon (INTELLIGENT & ARTIFACTS.txt): the Moaning Diamond appears to be an
uncut diamond the size of a human fist and gives forth a baleful moaning
sound at all times; it is not evil. The wielder can, three times per day,
call upon it to reshape earth and stone as if by the spell stone shape,
affecting 5,000 cubic feet of material. It can also summon an elder earth
elemental with maximum hit points that serves the caster until it is
slain; only one such elemental can be summoned at a time, and if it is
slain a new creature cannot be summoned for 24 hours. The machine owns
the daily reshape ledger, the summon slot, and the slain-elemental
refractory window; the stone shape's reshaping and the elemental's
statistics stay caller-side.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action

REFRACTORY_SECONDS = 24 * 3600


def _diamond(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'].get(item['itemId'], {})
    if definition.get('artifactId') != 'moaning-diamond':
        raise ValueError('A moaning-diamond instance is required')
    profile = core['inventory']['artifactsById']['moaning-diamond']['profile']
    return item, profile


def _on_turn(encounter, actor_id):
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wielder\'s turn')


def _new_attempt(inventory, attempt_id):
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')


def reshape_stone(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  day_id, confirmed_action='standard', caller_provokes=True):
    """Reshape earth and stone as stone shape — three times per day."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    item, profile = _diamond(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'full-round'):
        raise ValueError('Confirm the action spent reshaping')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    uses = (state.get('reshapeUsesByDay') or {}).get(str(day_id), 0)
    times = profile['stoneShape']['timesPerDay']
    if uses >= times:
        raise ValueError(f'The reshaping is spent today ({times} times per day)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'reshapeUsesByDay'] = dict(state.get('reshapeUsesByDay') or {},
                                   **{str(day_id): uses + 1})
    receipt = dict(attemptId=attempt_id, usesToday=uses + 1, timesPerDay=times,
                   asSpell='stone shape',
                   affects=profile['stoneShape']['affects'],
                   shapeResolution='caller-side stone shape',
                   status='reshaped')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def summon_elemental(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                     now_seconds, confirmed_action='standard', caller_provokes=True):
    """Summon the elder earth elemental — one at a time, 24 hours after slain."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    item, profile = _diamond(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'full-round'):
        raise ValueError('Confirm the action spent summoning')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    if state.get('summonAlive'):
        raise ValueError('Only one such elemental can be summoned at a time')
    slain_at = state.get('elementalSlainSeconds')
    if slain_at is not None and now_seconds - slain_at < REFRACTORY_SECONDS:
        raise ValueError('A new creature cannot be summoned for 24 hours after '
                         'the elemental is slain')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'summonAlive'] = True
    receipt = dict(attemptId=attempt_id,
                   creature=profile['summon']['creature'],
                   maximumHitPoints=True,
                   servesUntil=profile['summon']['servesUntil'],
                   creatureResolution='caller-side elder earth elemental '
                                      'statistics',
                   status='summoned')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def record_elemental_slain(core, inventory, instance_id, *, attempt_id, now_seconds):
    """Record the elemental's death; the 24-hour refractory window opens."""
    _new_attempt(inventory, attempt_id)
    item, profile = _diamond(core, inventory, instance_id)
    state = item.get('state') or {}
    if not state.get('summonAlive'):
        raise ValueError('No elemental is summoned')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {}).update(
        summonAlive=False, elementalSlainSeconds=now_seconds)
    receipt = dict(attemptId=attempt_id, refractoryHours=24,
                   nextSummonEarliestSeconds=now_seconds + REFRACTORY_SECONDS,
                   status='elemental-slain')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt
