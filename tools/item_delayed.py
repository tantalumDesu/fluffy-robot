"""Delayed item activation on the campaign clock (downtime).

Canon: a scroll's "writing for an activated spell disappears" when the spell
is activated, and spell-trigger charges are spent when the item is used — so
for an activation whose spell casting time is longer than a current-turn
completion, the resource is reserved at the start and debited at completion.
The campaign-clock deadline queue carries the completion time; the clock
itself never applies effects, the transactions below do. Initiative-bound
long activation stays with the encounter's own adjudication — these
transactions are downtime only, so there is no action debit here either.
Membership therefore never gates them: there is no encounter roster in
downtime, and the in-encounter machines (the generic activations and the
artifact machines) carry the 2026-12-07 custody check themselves.
"""
from copy import deepcopy

from .effect_state import apply_spell
from .game_time import queue_deadline, remove_deadline, seconds
from .magic_item_use import preview_trigger, single_use_plan
from .scroll_inscriptions import scroll_entry_plan

LONG_ACTIVATIONS = ('elapsed', 'initiative')


def _pending(inventory):
    return inventory.setdefault('pendingItemActivationsById', {})


def _long_delay(spell):
    timing = spell['timing']['casting']
    if timing['completion'] not in LONG_ACTIVATIONS:
        return None
    interval = timing.get('elapsed')
    delay = seconds(**interval) if interval else 0
    delay += seconds('round', timing.get('extraFullRoundActions', 0))
    return delay or None


def begin_delayed_use(core, inventory, clock, actor_id, instance_id, *, attempt_id, target_id,
                      target_confirmed=False, can_use_dose=False, unconscious_recipient=False,
                      scroll_access=None, entry_index=None, caller_provokes=None):
    """Reserve a long-activation scroll or oil use and queue its deadline.

    A scroll registered with inscriptions plans one entry (entry_index); a
    plain single-use item plans the whole item. `caller_provokes` is the
    prose-confirmed provocation a scroll plan needs (downtime activation has
    no AoO context, but the fact is still confirmed, never defaulted).
    """
    if not isinstance(attempt_id, str) or not attempt_id:
        raise ValueError('An attempt ID is required')
    if attempt_id in _pending(inventory) or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('This activation attempt already exists')
    item = inventory['itemsByInstanceId'][instance_id]
    if item['state'].get('entries'):
        if entry_index is None:
            raise ValueError('Choose an inscription index on this scroll')
        plan = scroll_entry_plan(core, inventory, actor_id, instance_id, entry_index=entry_index,
                                 target_id=target_id, target_confirmed=target_confirmed,
                                 scroll_access=scroll_access, game_seconds=clock['gameSeconds'],
                                 caller_provokes=caller_provokes)
    else:
        plan = single_use_plan(core, inventory, actor_id, instance_id, target_id=target_id,
                               target_confirmed=target_confirmed, can_use_dose=can_use_dose,
                               unconscious_recipient=unconscious_recipient, scroll_access=scroll_access,
                               caller_provokes=caller_provokes)
    spell = next(s for s in core['magic']['spells'] if s['id'] == plan['spellId'])
    delay = _long_delay(spell)
    if delay is None:
        raise ValueError('This spell completes on the current turn; use the immediate workflow')
    if 'long-or-manual-activation-not-implemented' in plan['blockerIds']:
        plan['blockerIds'].remove('long-or-manual-activation-not-implemented')
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    completes_at = clock['gameSeconds'] + delay
    updated = deepcopy(inventory)
    pending = dict(attemptId=attempt_id, kind='single-use' if entry_index is None else 'scroll-entry',
                   entryIndex=entry_index, itemInstanceId=instance_id,
                   actorId=actor_id, targetId=target_id, spellId=plan['spellId'],
                   casterLevel=plan['casterLevel'], method=plan['method'],
                   startedAtGameSeconds=clock['gameSeconds'], completesAtGameSeconds=completes_at,
                   sharedEffect=plan['sharedEffect'], source=plan['source'])
    _pending(updated)[attempt_id] = pending
    clock = queue_deadline(clock, f'item-activation:{attempt_id}',
                           {'kind': 'elapsed', 'gameSeconds': completes_at},
                           subject_id=attempt_id, kind='item-activation')
    receipt = dict(**pending, status='reserved', action=plan['action'], provokes=plan['provokes'])
    return updated, clock, receipt


def begin_delayed_trigger_use(core, inventory, clock, actor_id, instance_id, *, attempt_id,
                              target_id, target_confirmed=False, power_id=None, staff_track=None,
                              feat_choices=(), spell_list_ids=(), manual_outcome=None):
    """Reserve a long-activation wand or staff use and queue its deadline."""
    if not isinstance(attempt_id, str) or not attempt_id:
        raise ValueError('An attempt ID is required')
    if attempt_id in _pending(inventory) or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('This activation attempt already exists')
    plan = preview_trigger(core, inventory, actor_id, instance_id,
                           spell_list_ids=spell_list_ids, game_seconds=clock['gameSeconds'],
                           target_confirmed=target_confirmed, power_id=power_id,
                           staff_track=staff_track, feat_choices=feat_choices,
                           manual_outcome=manual_outcome)
    spell = next(s for s in core['magic']['spells'] if s['id'] == plan['spellId'])
    delay = _long_delay(spell)
    if delay is None:
        raise ValueError('This spell completes on the current turn; use the immediate workflow')
    if 'long-or-manual-activation-not-implemented' in plan['blockerIds']:
        plan['blockerIds'].remove('long-or-manual-activation-not-implemented')
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    completes_at = clock['gameSeconds'] + delay
    updated = deepcopy(inventory)
    pending = dict(attemptId=attempt_id, kind='spell-trigger', itemInstanceId=instance_id,
                   actorId=actor_id, targetId=target_id, spellId=plan['spellId'],
                   powerId=power_id, casterLevel=plan['casterLevel'], saveDc=plan['saveDc'],
                   chargeCost=plan['chargeCost'], startedAtGameSeconds=clock['gameSeconds'],
                   completesAtGameSeconds=completes_at, sharedEffect=plan['sharedEffect'],
                   manualOutcome=manual_outcome, source=plan['source'])
    _pending(updated)[attempt_id] = pending
    clock = queue_deadline(clock, f'item-activation:{attempt_id}',
                           {'kind': 'elapsed', 'gameSeconds': completes_at},
                           subject_id=attempt_id, kind='item-activation')
    receipt = dict(**pending, status='reserved')
    return updated, clock, receipt


def _take_pending(core, inventory, attempt_id):
    pending = _pending(inventory).get(attempt_id)
    if not pending:
        raise ValueError('No reserved activation under this attempt ID')
    if attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('This activation attempt was already resolved')
    return pending


def complete_delayed_use(core, inventory, clock, *, attempt_id, target_effects=(), roll_die,
                         outcome='applied'):
    """Debit the reserved resource and apply the effect at or after the deadline.

    The caller advances the campaign clock to the deadline first; the clock
    stops there, and this transaction resolves it. Successes consume the
    source-defined resource (the inscription's writing or the charges) only
    now — that is the activation phase the canon names.
    """
    pending = _take_pending(core, inventory, attempt_id)
    if clock['gameSeconds'] < pending['completesAtGameSeconds']:
        raise ValueError('The activation is not yet due')
    deadline_id = f'item-activation:{attempt_id}'
    if deadline_id not in clock.get('deadlinesById', {}):
        raise ValueError('The activation deadline was already resolved')
    if outcome not in ('applied', 'resolved-by-table', 'negated-by-table'):
        raise ValueError('Complete with the confirmed success outcome; use interrupt for failures')
    if pending.get('manualOutcome') and outcome != pending['manualOutcome']:
        raise ValueError('Complete with the confirmed table outcome')
    updated = deepcopy(inventory)
    effects = deepcopy(list(target_effects))
    if outcome == 'applied':
        if not pending['sharedEffect']:
            raise ValueError('Confirm a table-resolved effect for a spell without typed effects')
        effects = apply_spell(effects, core['effects']['spellEffectsBySpellId'], pending['spellId'],
                              pending['casterLevel'],
                              dict(gameSeconds=clock['gameSeconds']), roll_die)
        effects[-1].update(itemInstanceId=pending['itemInstanceId'], activationId=attempt_id)
    item_state = updated['itemsByInstanceId'][pending['itemInstanceId']]['state']
    if pending['kind'] == 'spell-trigger':
        item_state['remainingCharges'] -= pending['chargeCost']
    elif pending['kind'] == 'scroll-entry':
        entry = item_state['entries'][pending['entryIndex']]
        entry['consumed'] = True
        if all(e['consumed'] for e in item_state['entries']):
            item_state['consumed'] = True
    else:
        item_state['consumed'] = True
    _pending(updated).pop(attempt_id)
    clock = remove_deadline(clock, deadline_id)
    receipt = dict(pending, status=outcome)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, clock, effects, receipt


def interrupt_delayed_use(core, inventory, clock, *, attempt_id, consume_on_failure):
    """Break a reserved activation; failure consumption is a confirmed ruling."""
    pending = _take_pending(core, inventory, attempt_id)
    if type(consume_on_failure) is not bool:
        raise ValueError('Confirm whether the interruption consumes the inscription or charge')
    updated = deepcopy(inventory)
    if consume_on_failure:
        item_state = updated['itemsByInstanceId'][pending['itemInstanceId']]['state']
        if pending['kind'] == 'spell-trigger':
            item_state['remainingCharges'] -= pending['chargeCost']
        elif pending['kind'] == 'scroll-entry':
            item_state['entries'][pending['entryIndex']]['consumed'] = True
        else:
            item_state['consumed'] = True
    _pending(updated).pop(attempt_id)
    clock = remove_deadline(clock, f'item-activation:{attempt_id}', cancelled=True)
    receipt = dict(pending, status='interrupted', consumed=consume_on_failure)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, clock, receipt
