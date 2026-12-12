"""Statue-and-creature summon items (item-system audit gap 5, summon family).

Canon: WONDROUS ITEMS.txt — a figurine of wondrous power is a statuette that
becomes a living creature when tossed down and its command word is spoken;
the creature obeys and serves its owner, and the statuette reverts when the
use's duration passes or the command word is spoken again. If slain in animal
form the figurine reverts and can be used again (golden lions: not for one
full week); if broken in statuette form it is forever ruined. Campaign
rulings: week limits run on the resolved rolling seven-day window
(pending-rules.md, 2026-12-05), and the ivory goats' traveling goat carries
the transcribed one-day statuette cooldown after each return.

The engine owns the transform machine: possession, the active/statuette
state, rolling-window budgets (uses per window or pooled hours per window),
per-use duration caps, cooldowns, death locks, and the serpentine owl's
three-giant-form destruction counter. The creature itself is world state:
the receipt names the creature (resolved by the caller from
`companions.creaturesById` or the item's recorded stats source) and the
expiry, and combat, mounts, and burden stay caller-side. Monthly windows
(marble elephant, goat of travail) run on the resolved month convention
(pending-rules.md, 2026-12-06): a campaign month is a fixed 30-day span
(the month containing a game-second is `gameSeconds // 2,592,000` —
deterministic, no DM input), and a monthly budget counts the uses recorded
in the current month; every use ages out entirely at the next month
boundary.
"""
from copy import deepcopy

from .game_time import encounter_clock, spend_action
from .item_command_word import prune_window_uses
from .item_custody import _root

_HOUR = 3600
_DAY = 86400
_WEEK = 604800
_MONTH = 30 * _DAY


def _definition(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    return item, definition


def _profile(definition):
    profile = definition.get('figurineProfile') or definition.get('bagProfile')
    if not profile:
        raise ValueError('A summon profile is required')
    return profile


def _window_uses(state):
    return list((state.get('summonState') or {}).get('windowUses') or [])


def _auto_revert(item, now_seconds):
    """A stale active summon reverts at its expiry before any new check."""
    state = item['state'].get('summonState') or {}
    if state.get('active') and now_seconds >= state.get('expires', now_seconds + 1):
        item['state']['summonState'] = dict(state, active=False,
                                            lastRevert=state['expires'])
        return True
    return False


def _live_month_uses(uses, now_seconds):
    """Uses recorded within the current fixed 30-day month (resolved ruling).

    A campaign month is the span `[m x 2,592,000, (m+1) x 2,592,000)` for
    `m = now_seconds // 2,592,000`; only uses inside that span count
    against a monthly budget — each ages out entirely at the boundary, so
    "four times per month" never carries uses across months. The record
    validation matches the rolling window: a use carries its gameSeconds
    and the clock cannot move backwards through a recorded use.
    """
    month = now_seconds // _MONTH
    live = []
    for recorded in uses:
        if not isinstance(recorded, dict) or type(recorded.get('gameSeconds')) is not int:
            raise ValueError('A window use record carries its gameSeconds')
        if recorded['gameSeconds'] > now_seconds:
            raise ValueError('The campaign clock cannot move backwards through a '
                             'window use')
        if recorded['gameSeconds'] // _MONTH == month:
            live.append(recorded)
    return live


def animate_summon_item(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                        confirmed_action, duration_hours=None, function_id=None, form=None):
    """Transform a statuette into its creature (or draw a bag animal).

    The caller confirms the activation action (command word); the profile
    supplies the creature, the window budget, the duration cap, and any
    cooldown, death lock, or destruction counter. Bag profiles draw a
    random animal for the fixed prose duration with only one active at a
    time — the caller rolls d% on the recorded table.
    """
    from .item_custody import equipment_for
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, definition = _definition(core, inventory, instance_id)
    profile = _profile(definition)
    functions = profile.get('functionsById')
    if functions:
        if function_id not in functions:
            raise ValueError('Name one of the trio\'s functions: '
                             f'{sorted(functions)}')
        spec = functions[function_id]
    else:
        spec = profile
    root = _root(inventory['itemsByInstanceId'], instance_id)
    if root.get('kind') != 'carrier' or root.get('actorId') != actor_id:
        if not any(e['instanceId'] == instance_id
                   for e in equipment_for(inventory, actor_id)):
            raise ValueError('The statuette must be in the caller\'s possession to animate')
    if item['state'].get('nonmagical'):
        raise ValueError('The statuette has lost all its magical properties')
    now = encounter_clock(encounter)['gameSeconds']
    if _auto_revert(item, now):
        inventory = inventory  # mutated copy below; state healed in place
    state = item['state'].get('summonState') or {}
    if state.get('active'):
        raise ValueError('The creature is already active — revert it first')
    if now < state.get('deathLockedUntil', 0):
        raise ValueError('The figurine cannot return while its death lock runs')
    if now < state.get('cooldownUntil', 0):
        raise ValueError('The statuette must rest for its transcribed cooldown before '
                         'it can again be used')
    window = spec.get('window')
    pooled = spec.get('pooled')
    monthly = bool(window and window.get('unit') == 'month')
    if monthly:
        live = _live_month_uses(_window_uses(item['state']), now)
    else:
        live = prune_window_uses(_window_uses(item['state']), now,
                                 (window or {}).get('seconds')
                                 or (pooled or {}).get('windowSeconds') or _WEEK)
    if window:
        if len(live) >= window['uses']:
            raise ValueError('No uses remain in the rolling window')
    pool_seconds = pooled['hours'] * _HOUR if pooled else None
    if pooled:
        spent = sum(int(u.get('durationSeconds', 0)) for u in live)
        remaining = pool_seconds - spent
        if remaining <= 0:
            raise ValueError('The pooled window budget is spent')
    max_hours = spec.get('maxDurationHours')
    if spec.get('fixedDurationSeconds'):
        duration_seconds = spec['fixedDurationSeconds']
    else:
        if duration_hours is None:
            duration_hours = max_hours
        if type(duration_hours) is not int or duration_hours < 1:
            raise ValueError('Confirm a positive duration in hours')
        if max_hours is not None and duration_hours > max_hours:
            raise ValueError(f'A single use lasts at most {max_hours} hours')
        if pooled and duration_hours * _HOUR > remaining:
            raise ValueError(f'Only {remaining // _HOUR} hours remain in the pooled '
                             'window budget')
        duration_seconds = duration_hours * _HOUR
    updated = deepcopy(inventory)
    state = dict(updated['itemsByInstanceId'][instance_id]['state'].get('summonState') or {})
    uses = [dict(recorded) for recorded in live]
    uses.append(dict(gameSeconds=now, durationSeconds=duration_seconds))
    state.update(active=True, started=now, expires=now + duration_seconds,
                 durationSeconds=duration_seconds, windowUses=uses)
    if function_id:
        state['functionId'] = function_id
    if form is not None:
        state['form'] = form
    creature_id = spec.get('creatureId')
    if creature_id and creature_id not in core['companions']['creaturesById']:
        raise ValueError(f'Unknown creature: {creature_id}')
    state['creatureId'] = creature_id
    if form is not None and spec.get('destruction') and \
            form == spec['destruction']['form']:
        count = state.get(f"{form}Transformations", 0) + 1
        state[f"{form}Transformations"] = count
        if count >= spec['destruction']['limit']:
            state['pendingLossOfMagic'] = True
    updated['itemsByInstanceId'][instance_id]['state']['summonState'] = state
    spent_actions = spend_action(encounter, confirmed_action)
    remaining = None
    if pooled:
        remaining = pool_seconds - sum(int(u['durationSeconds']) for u in uses)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], creatureId=creature_id,
                   statsFrom=spec.get('statsFrom'), form=form, functionId=function_id,
                   durationSeconds=duration_seconds, expires=now + duration_seconds,
                   windowUsesRemaining=(window['uses'] - len(uses) if window else None),
                   windowUnit=(window or {}).get('unit'),
                   monthIndex=(now // _MONTH if monthly else None),
                   pooledSecondsRemaining=remaining,
                   worldResolution='caller-side creature from companions.creaturesById'
                                   if creature_id else 'caller-side statistics from '
                                   'the item\'s recorded stats source',
                   status='animated')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent_actions, receipt


def revert_summon_item(core, inventory, actor_id, instance_id, *, attempt_id, now_seconds,
                       slain=False, slain_by_assailant=None):
    """Return the creature to its statuette (command word, expiry, or death).

    `slain` records the transcribed death lock (golden lions: one full
    week before recall); the serpentine owl's pending magic loss lands
    here — the third giant-owl transformation leaves the statuette
    nonmagical when it reverts.
    """
    item, definition = _definition(core, inventory, instance_id)
    profile = _profile(definition)
    functions = profile.get('functionsById') or {}
    spec = functions.get((item['state'].get('summonState') or {}).get('functionId'),
                         profile)
    state = item['state'].get('summonState') or {}
    if not state.get('active') and not slain:
        raise ValueError('The creature is not active')
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    updated = deepcopy(inventory)
    state = dict(updated['itemsByInstanceId'][instance_id]['state'].get('summonState') or {})
    state['active'] = False
    state['lastRevert'] = now_seconds
    death_lock = spec.get('deathLockSeconds') if slain else None
    if slain and death_lock:
        state['deathLockedUntil'] = now_seconds + death_lock
    cooldown = spec.get('cooldownSeconds')
    if cooldown:
        state['cooldownUntil'] = now_seconds + cooldown
    if state.pop('pendingLossOfMagic', None):
        updated['itemsByInstanceId'][instance_id]['state']['nonmagical'] = True
    updated['itemsByInstanceId'][instance_id]['state']['summonState'] = state
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   slain=slain, slainByAssailant=slain_by_assailant,
                   deathLockedUntil=state.get('deathLockedUntil'),
                   status='reverted')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def draw_from_bag(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  confirmed_action):
    """Draw a fuzzy ball and toss it: one random animal, 10 minutes, one at a time.

    The window budget is the transcribed ten animals per rolling week; the
    caller rolls d% against the recorded per-bag table and resolves the
    creature caller-side.
    """
    item, definition = _definition(core, inventory, instance_id)
    profile = definition.get('bagProfile')
    if not profile:
        raise ValueError('A bag of tricks is required')
    root = _root(inventory['itemsByInstanceId'], instance_id)
    if root.get('kind') != 'carrier' or root.get('actorId') != actor_id:
        raise ValueError('The bag must be carried to draw from it')
    now = encounter_clock(encounter)['gameSeconds']
    state = item['state'].get('summonState') or {}
    if state.get('active'):
        raise ValueError('Only one drawn animal may exist at a time — wait for it to '
                         'disappear')
    live = prune_window_uses(_window_uses(item['state']), now, _WEEK)
    if len(live) >= profile['window']['uses']:
        raise ValueError('The bag\'s weekly ten-animal budget is spent')
    updated = deepcopy(inventory)
    uses = [dict(recorded) for recorded in live]
    uses.append(dict(gameSeconds=now, durationSeconds=profile['fixedDurationSeconds']))
    updated['itemsByInstanceId'][instance_id]['state']['summonState'] = dict(
        active=True, started=now, expires=now + profile['fixedDurationSeconds'],
        windowUses=uses)
    spent_actions = spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   durationSeconds=profile['fixedDurationSeconds'],
                   expires=now + profile['fixedDurationSeconds'],
                   table=profile['table'], drawResolution='caller rolls d% and resolves '
                   'the creature caller-side from companions.creaturesById',
                   drawsRemaining=profile['window']['uses'] - len(uses),
                   status='drawn')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent_actions, receipt


def bag_animal_gone(core, inventory, instance_id, *, now_seconds, slain=False):
    """The drawn animal was slain or ordered back — it disappears."""
    item, definition = _definition(core, inventory, instance_id)
    if not definition.get('bagProfile'):
        raise ValueError('A bag of tricks is required')
    state = item['state'].get('summonState') or {}
    if not state.get('active'):
        raise ValueError('No drawn animal is active')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['summonState'] = dict(
        state, active=False, lastRevert=now_seconds)
    return updated, dict(status='animal-gone', slain=slain)
