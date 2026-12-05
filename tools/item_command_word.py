"""Generic command-word and use-activated activation (item-system audit gap 3).

Canon: MAGICAL ARMOR.txt and MAGICAL WEAPONS.txt — an armor, shield or weapon
ability the user needs to activate usually requires the command word, a
standard action. POTIONS RINGS AND RODS.txt — a ring's ability is usually
activated by a command word (a standard action that does not provoke attacks
of opportunity) or it works continually, and some rings have exceptional
activation methods according to their descriptions. WONDROUS ITEMS.txt —
wondrous items are usually use activated or command word, but details vary
from item to item, so a wondrous activation's action and provocation are
caller-confirmed prose facts, never engine defaults. Rod use varies from item
to item and keeps its own workflows. BARBARIAN.txt — while raging, a barbarian
cannot activate items that require a command word, a spell trigger, or spell
completion.

The engine owns the activation transaction: item position, timing policy,
rage blocking, idempotent attempt receipts, encounter action spend, and
toggle or daily-use counters on the instance. It does not model each power's
world effect — that stays with the typed effect consumers or the DM. Potions,
oils, scrolls and spell-trigger devices keep their dedicated workflows.
"""
from copy import deepcopy

from .game_time import spend_action
from .item_custody import _root, equipment_for

_TOGGLE_ACTIONS = ('free', 'swift', 'move', 'standard', 'full-round')


def _definition(core, inventory, item):
    """Catalog definitions for canon items; composed definitions live in the ledger."""
    items = core['inventory']['itemsById']
    item_id = item['itemId']
    if item_id in items:
        return items[item_id]
    composed = inventory.get('composedItemsById') or {}
    if item_id in composed:
        return dict(composed[item_id], id=item_id)
    raise ValueError('Unknown catalogue item')


def item_family(core, definition):
    """The activation family an item definition activates under."""
    item_id = definition['id']
    if item_id.startswith('magic:ring'):
        return 'ring'
    if definition.get('kind') in ('weapon', 'armor', 'shield'):
        return definition['kind']
    if definition.get('family'):
        return definition['family']
    method = (definition.get('itemUse') or {}).get('method')
    if method:
        return method
    base_id = definition.get('baseItemId')
    if base_id:
        return item_family(core, core['inventory']['itemsById'][base_id])
    raise ValueError(f'Cannot determine the activation family of {item_id}')


def _policy(core, family):
    table = core['inventory']['magicAccessoryTables']['activationTimingByMethodId']
    policy = table['command-word']['familyPoliciesById'].get(family)
    if policy is None:
        raise ValueError(f'Command-word activation has no transcribed policy for {family} items; '
                         'use that family\'s own workflow')
    return policy


def _in_use_position(inventory, actor_id, instance_id, family):
    entry = next((e for e in equipment_for(inventory, actor_id) if e['instanceId'] == instance_id), None)
    if family == 'ring':
        return entry is not None and entry.get('slotId') in ('ring-left', 'ring-right')
    if family in ('armor', 'shield'):
        return entry is not None
    if family == 'weapon':
        return entry is not None and entry.get('hand') and entry.get('held', True)
    if entry is not None:
        return True
    root = _root(inventory['itemsByInstanceId'], instance_id)
    return root.get('kind') == 'carrier' and root.get('actorId') == actor_id


def _rage_blocks_activation(core, rage_state):
    """BARBARIAN.txt: while raging the barbarian cannot activate command-word items.

    `rage_state` is the caller-owned rage state-change record (or None); a rage
    that has ended (spent) or never started does not block activation — the
    post-rage fatigue carries no such restriction.
    """
    if rage_state is None:
        return False
    if not isinstance(rage_state, dict) or not isinstance(rage_state.get('id'), str):
        raise ValueError('rage_state must be the rage state-change record or None')
    machine = core['effects']['stateChangesById']['rage']
    if rage_state['id'] != 'raging':
        if rage_state['id'] not in (machine['initial'], 'spent'):
            raise ValueError(f'Unknown rage state: {rage_state["id"]}')
        return False
    barbarian = next(c for c in core['progression']['classes'] if c['id'] == 'barbarian')
    rage_ability = next(a for a in barbarian['abilities'] if a['id'] == 'rage')
    return 'command-word' in rage_ability['restrictions']['blockedActivationMethodIds']


def _power_state(item, power_id):
    powers = item['state'].get('commandWordPowersById') or {}
    state = powers.get(power_id) or {}
    return dict(active=bool(state.get('active')), usage=dict(state.get('usage') or {}))


def command_word_plan(core, inventory, actor_id, instance_id, *, power_id, rage_state=None,
                      caller_action=None, caller_provokes=None, daily_limit=None, day_id=None,
                      proximity_exception_confirmed=False):
    """Describe a command-word activation without spending or writing anything.

    The timing policy comes from the transcribed family rules; the caller's
    `caller_action`/`caller_provokes` are prose-confirmed exceptions and are
    mandatory for wondrous items and rods, whose details vary from item to
    item. Such an item activates in the actor's presence (carried, worn, or
    equipped) — voice-range devices named in their own prose require
    `proximity_exception_confirmed`. `daily_limit` is a caller-confirmed
    prose fact for once-per-day style powers.
    """
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('The item instance does not exist')
    if not isinstance(power_id, str) or not power_id:
        raise ValueError('Name the prose power being activated')
    family = item_family(core, _definition(core, inventory, item))
    policy = _policy(core, family)
    blockers = []
    action, provokes = policy['defaultAction'], policy['provokes']
    if caller_action is not None or caller_provokes is not None:
        if caller_action is not None and caller_action not in _TOGGLE_ACTIONS:
            raise ValueError('Prose-confirmed activation facts need a listed action '
                             '(free, swift, move, standard or full-round)')
        if caller_provokes is not None and not isinstance(caller_provokes, bool):
            raise ValueError('A prose-confirmed provocation is a boolean')
        if caller_action is not None:
            action = caller_action
        if isinstance(caller_provokes, bool):
            provokes = caller_provokes
    if family in ('wondrous', 'rod') and (action is None or not isinstance(provokes, bool)):
        blockers.append('confirm-action-and-provocation-from-the-item-prose')
    if daily_limit is not None and (type(daily_limit) is not int or daily_limit < 1):
        raise ValueError('A daily use limit must be a positive whole number from the item prose')
    in_position = True
    if not _in_use_position(inventory, actor_id, instance_id, family):
        in_position = False
        if family in ('wondrous', 'rod') and proximity_exception_confirmed:
            root = _root(inventory['itemsByInstanceId'], instance_id)
            if not (root.get('kind') == 'carrier'
                    or any(e['instanceId'] == instance_id for e in equipment_for(inventory, actor_id))):
                blockers.append('item-not-accessible-to-the-activating-actor')
        else:
            blockers.append('item-not-in-use-position')
    if _rage_blocks_activation(core, rage_state):
        blockers.append('activation-blocked-while-raging')
    if in_position and provokes is None and family not in ('wondrous', 'rod'):
        # The family prose states the action but never provocation (armor,
        # shield, weapon); wondrous already carries its combined blocker and
        # the corpus's AoO rules point at an Actions-in-Combat table it never
        # transcribed, so the fact stays caller-confirmed.
        blockers.append('confirm-provocation-from-the-item-prose')
    state = _power_state(item, power_id)
    if daily_limit is not None and type(day_id) is int and day_id >= 0 \
            and state['usage'].get('dayId') == day_id \
            and state['usage'].get('uses', 0) >= daily_limit:
        blockers.append('no-daily-uses-remaining')
    return dict(itemInstanceId=instance_id, actorId=actor_id, family=family, powerId=power_id,
                action=action, provokes=provokes, active=state['active'],
                usage=dict(state['usage']), blockerIds=blockers,
                source=policy['source'])


def speak_command_word(core, inventory, encounter, actor_id, instance_id, *, attempt_id, power_id,
                       rage_state=None, caller_action=None, caller_provokes=None, daily_limit=None,
                       day_id=None, toggle=None, proximity_exception_confirmed=False):
    """Commit a command-word activation: action, counters, and an idempotent receipt.

    `toggle` sets an on/off power to the caller-confirmed target state from the
    item's prose (activate or deactivate); leave it None for powers that only
    count uses. A daily-use power needs the campaign `day_id` and refuses a
    backwards clock. The power's world effect is not applied here — the caller
    attaches typed effects or adjudicates from the prose.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    plan = command_word_plan(core, inventory, actor_id, instance_id, power_id=power_id, rage_state=rage_state,
                             caller_action=caller_action, caller_provokes=caller_provokes,
                             daily_limit=daily_limit, day_id=day_id,
                             proximity_exception_confirmed=proximity_exception_confirmed)
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    usage = dict(plan['usage'])
    if daily_limit is not None:
        if type(day_id) is not int or day_id < 0:
            raise ValueError('A daily-use power needs the campaign day number')
        if usage and day_id < usage.get('dayId', 0):
            raise ValueError('The usage day cannot move backwards')
        if usage.get('dayId') != day_id:
            usage = dict(dayId=day_id, uses=0, usesRemaining=daily_limit)
        usage['uses'] += 1
        usage['usesRemaining'] = daily_limit - usage['uses']
    active = bool(plan['active']) if toggle is None else bool(toggle)
    updated = deepcopy(inventory)
    spent = spend_action(encounter, plan['action'])
    powers = updated['itemsByInstanceId'][instance_id]['state'].setdefault('commandWordPowersById', {})
    powers[power_id] = dict(active=active, usage=usage)
    receipt = dict(plan, status='activated', attemptId=attempt_id, active=active, usage=usage,
                   proximityException=proximity_exception_confirmed)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def use_activated_guard(core, inventory, actor_id, instance_id):
    """Confirm a use-activated item is in its use position before its power rides projection.

    Use-activated items need no activation transaction in canon: the power
    works while the item is used in its intended manner (rings work
    continually), so typed effects already flow through equipment projection.
    This guard exists so a caller wiring a passive power can refuse a pack-stored
    item instead of granting it from storage. Wondrous slot specifics stay
    caller-confirmed facts from the item's prose.
    """
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('The item instance does not exist')
    family = item_family(core, _definition(core, inventory, item))
    if family not in ('ring', 'armor', 'shield', 'weapon', 'wondrous'):
        raise ValueError(f'{family} items are not use-activated under a generic policy')
    in_position = _in_use_position(inventory, actor_id, instance_id, family)
    if not in_position:
        raise ValueError('The use-activated item is not in its use position')
    policy = core['inventory']['magicAccessoryTables']['activationTimingByMethodId']['use-activated']
    return dict(itemInstanceId=instance_id, actorId=actor_id, family=family,
                activation=policy['activation'], source=policy['source'])
