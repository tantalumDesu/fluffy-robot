"""Typed elapsed time, spell timing, and initiative-ordered encounter transitions."""
import re
from copy import deepcopy
from uuid import uuid4

SECONDS = {'round': 6, 'minute': 60, 'hour': 3600, 'day': 86400, 'week': 604800}
_ACTIONS = {'standard', 'move', 'full-round', 'free', 'swift', 'five-foot-step'}


def seconds(unit, amount):
    if type(amount) is not int or amount < 0:
        raise ValueError('Elapsed amount must be a nonnegative integer')
    return SECONDS[unit] * amount


def casting_timing(raw):
    text = raw.strip().lower().replace('one ', '1 ')
    if m := re.fullmatch(r'1 (standard|move|full-round|free) action', text):
        return dict(action=m[1], completion='current-turn', raw=raw)
    if m := re.fullmatch(r'(\d+) (?:full )?(round|minute|hour|day)s?', text):
        count, unit = int(m[1]), m[2]
        return dict(action='full-round', completion='initiative' if unit == 'round' else 'elapsed',
                    elapsed={'unit': unit, 'amount': count}, continuous=True, raw=raw)
    return dict(action=None, completion='manual', raw=raw)


def _parse_simple_duration(text):
    if m := re.fullmatch(r'(\d+)\s*(round|min(?:ute)?|hr|hour|day|week)s?\.?(?:(?:/| per )level)?(?: \(d\))?( or until discharged(?:; see text)?)?', text):
        unit = {'min': 'minute', 'hr': 'hour'}.get(m[2], m[2])
        scaling = '/level' in text or ' per level' in text
        return dict(kind='initiative' if unit == 'round' else 'elapsed', unit=unit,
                    **{'perCasterLevel' if scaling else 'amount': int(m[1])},
                    **({'earlyEndIds': ['discharged']} if m[3] else {}), raw=text)
    return None


def duration_timing(raw):
    text = raw.strip().lower()
    # The corpus spells "One day/level" where the SRD means 1 day/level;
    # normalize the leading spelled-out numeral so the simple parser sees it.
    text = re.sub(r'^one\b', '1', text)
    for key in ('instantaneous', 'permanent'):
        if text.startswith(key):
            return {'kind': key, 'raw': raw}
    if parsed := _parse_simple_duration(text):
        return parsed
    # "Concentration" is a maintenance requirement, not the duration itself.
    # "Concentration + 1 round/level" lasts 1 round/level and needs concentration to maintain.
    if text.startswith('concentration'):
        rest = text[len('concentration'):].strip().lstrip('+,-( ')
        rest = re.sub(r'^up to\s*', '', rest, flags=re.I)
        rest = rest.replace('(d)', '').replace('(D)', '')
        rest = rest.replace(' / ', '/').replace('/ ', '/').rstrip(')').strip()
        if rest and not rest.startswith('or '):
            if parsed := _parse_simple_duration(rest):
                return dict(parsed, maintenance='concentration', raw=raw)
        return {'kind': 'concentration', 'raw': raw}
    return {'kind': 'manual', 'raw': raw}


def new_encounter(actor_order, *, start_seconds=0, surprise_actors=None, encounter_id=None):
    actors = list(actor_order)
    aware = None if surprise_actors is None else list(surprise_actors)
    if not actors or len(set(actors)) != len(actors) or (aware is not None and not set(aware) <= set(actors)):
        raise ValueError('Invalid initiative roster')
    if aware is not None and (not aware or set(aware) == set(actors)):
        aware = None
    return dict(order=actors, surpriseActors=aware, round=0 if aware is not None else 1,
                index=-1, startSeconds=start_seconds, encounterId=uuid4().hex if encounter_id is None else encounter_id,
                phase='between-turns', actions={}, pending={}, mountedByRiderId={}, actedActorIdsThisRound=[],
                roundLedgerByActorId={}, pendingSwiftLossByActorId={},
                pendingDelayByActorId={}, pendingReadyByActorId={}, interruptedTurns=[])


def encounter_clock(encounter):
    return dict(gameSeconds=encounter['startSeconds'] + (encounter['round'] -
                (0 if encounter['surpriseActors'] is not None else 1)) * SECONDS['round'],
                round=encounter['round'], initiativeIndex=encounter['index'], phase=encounter['phase'],
                encounterId=encounter['encounterId'])


def _next_turn_position(encounter):
    """Find the next eligible initiative position without resolving the turn."""
    if encounter['phase'] not in ('between-turns', 'end'):
        raise ValueError('End the current turn first')
    state = deepcopy(encounter)
    if set(state['order']) <= set(state.get('mountedByRiderId', {}).values()):
        raise ValueError('No independent actor can take a turn')
    while True:
        state['index'] += 1
        if state['index'] == len(state['order']):
            state['index'] = 0
            state['round'] += 1
            state['actedActorIdsThisRound'] = []
        actor = state['order'][state['index']]
        active_mount = actor in state.get('mountedByRiderId', {}).values()
        mount_used = state.get('mountMovementByInstanceId', {}).get(actor, {}).get('round') == state['round']
        if not (active_mount or mount_used) and (state['round'] != 0 or actor in state['surpriseActors']):
            break
    return state, actor


def _begin_turn(state, actor, *, base_budget=None, flags=(), mark_readied=None):
    """Start ``actor``'s turn in place: budget, flags, and pending-cast pickup.

    Shared by the initiative walk (`start_next_turn`) and the reorder flows
    (`resume_delayed_action`, `trigger_ready`). A pending delay or untriggered
    ready drops at "your next action" (SPECIAL INITIATIVE ACTIONS.txt,
    Initiative Consequences of Delaying/Readying).
    """
    acted = state.setdefault('actedActorIdsThisRound', [])
    if actor not in acted:
        acted.append(actor)
    state['phase'] = 'start'
    state['actions'] = (dict(base_budget) if base_budget is not None
                        else dict(standard=1, move=int(state['round'] != 0),
                                  quickened=False, swift=1))
    state['spentActions'] = []
    state['castingConsumedTurn'] = False
    state['turnBlockedByMountControl'] = False
    state.get('pendingDelayByActorId', {}).pop(actor, None)
    state.get('pendingReadyByActorId', {}).pop(actor, None)
    if mark_readied is not None:
        state['turnKind'] = 'readied'
        state['readiedActionType'] = mark_readied
    else:
        state.pop('turnKind', None)
        state.pop('readiedActionType', None)
    # An immediate action used off-turn spends this turn's swift (ACTIONS IN
    # COMBAT.txt, Immediate Action: "using an immediate action before your
    # turn is equivalent to using your swift action for the coming turn").
    if state.get('pendingSwiftLossByActorId', {}).pop(actor, None):
        state['spentActions'].append(['swift'])
    apply_turn_conditions(state, flags, base_budget=state['actions'])
    if state['actions'].get('blocked') or 'allowed' in state['actions']:
        return state, []
    completed = []
    pending = state['pending'].get(actor)
    if pending:
        clock = encounter_clock(state)
        ready = (clock['round'] >= pending['readyRound'] if 'readyRound' in pending
                 else clock['gameSeconds'] >= pending['readySeconds'])
        if ready and not pending['plan']['timing'].get('extraFullRoundActions'):
            completed.append(state['pending'].pop(actor)['plan'])
        else:
            # Continuing a cast consumes the turn; the extra metamagic
            # full-round action, if due, completes at the end of this turn.
            if ready:
                pending['completeAtEnd'] = True
            state['actions'].update(standard=0, move=0)
            state['castingConsumedTurn'] = True
    return state, completed


def start_next_turn(encounter, *, condition_flags_by_actor=None, condition_flags_at_turn=None):
    """Advance in initiative order and return (state, completed cast plans)."""
    state, actor = _next_turn_position(encounter)
    flags = (condition_flags_at_turn(state, actor) if condition_flags_at_turn is not None
             else (condition_flags_by_actor or {}).get(actor, ()))
    return _begin_turn(state, actor, flags=flags)


def apply_turn_conditions(state, flags, *, base_budget=None):
    """Recompute budgets from actions actually spent; never refund a spent action."""
    budget = (dict(base_budget) if base_budget is not None
              else dict(standard=1, move=int(state['round'] != 0),
                        quickened=state['actions'].get('quickened', False), swift=1))
    spent = state.get('spentActions', ())
    flags = set(flags)
    for payment in spent:
        for kind in payment:
            budget[kind] = 0
    if state.get('castingConsumedTurn'):
        budget.update(standard=0, move=0)
    if state.get('turnBlockedByMountControl') or flags & {'no-actions', 'attention-only', 'mental-actions-only'}:
        budget.update(standard=0, move=0, blocked=True)
    elif 'single-move-only' in flags:
        budget.update(standard=0, move=int(not spent and not state.get('castingConsumedTurn')), allowed=['move'])
    elif 'single-move-or-standard' in flags:
        budget['singleAction'] = True
        if spent:
            budget.update(standard=0, move=0)
    if budget.get('blocked') or 'allowed' in budget:
        state['pending'].pop(state['order'][state['index']], None)
    state['actions'] = budget


def _round_entry(encounter, actor_id):
    """This round's per-actor composition ledger entry (JSON-safe round keys)."""
    ledger = encounter.setdefault('roundLedgerByActorId', {})
    entry = ledger.setdefault(actor_id, {})
    return entry.setdefault(str(encounter['round']),
                            dict(movementFt=0, fiveFootStep=False, roundUses={},
                                 opportunityAttacks=[]))


def spend_action(encounter, action, *, movement_ft=None):
    """Spend one action on the acting actor's turn, enforcing the transcribed
    action economy (ACTIONS IN COMBAT.txt).

    `movement_ft` declares distance the actor actually moved this round
    (caller-measured; a move action need not move at all). It feeds the
    five-foot-step gate: "You can move 5 feet in any round when you don't
    perform any other kind of movement."
    """
    if encounter['phase'] not in ('start', 'acting') or action not in _ACTIONS:
        raise ValueError('Not an available action phase or action type')
    state = deepcopy(encounter)
    actor = state['order'][state['index']]
    if state['actions'].get('blocked'):
        raise ValueError('Actor cannot take actions')
    if actor in state['pending']:
        raise ValueError('Caster is occupied by a continuous cast')
    budget = state['actions']
    if action != 'five-foot-step' and 'allowed' in budget and action not in budget['allowed']:
        raise ValueError('Action prohibited by condition')
    if movement_ft is not None:
        if type(movement_ft) is not int or movement_ft < 0:
            raise ValueError('Declared movement is a nonnegative whole number of feet')
        entry = _round_entry(state, actor)
        entry['movementFt'] += movement_ft
    if action == 'full-round':
        if budget.get('singleAction'):
            raise ValueError('Full-round action prohibited by condition')
        if not (budget['standard'] and budget['move']):
            raise ValueError('A full-round action requires both actions')
        budget.update(standard=0, move=0)
        state.setdefault('spentActions', []).append(['standard', 'move'])
    elif action in ('move', 'standard'):
        pay = 'standard' if action == 'move' and not budget['move'] else action
        if not budget[pay]:
            raise ValueError('Action already spent')
        budget[pay] = 0
        state.setdefault('spentActions', []).append([pay])
        if budget.get('singleAction'):
            budget.update(standard=0, move=0)
    elif action == 'swift':
        if not budget.get('swift'):
            raise ValueError('The swift action is already spent this turn')
        budget['swift'] = 0
        state.setdefault('spentActions', []).append(['swift'])
    elif action == 'five-foot-step':
        # "You can move 5 feet in any round when you don't perform any other
        # kind of movement... You can't take more than one 5-foot step in a
        # round" (Take 5-Foot Step). It costs no action and is round-scoped,
        # so it lives on the round ledger, not the turn budget.
        entry = _round_entry(state, actor)
        if entry['fiveFootStep']:
            raise ValueError('Only one five-foot step in a round')
        if entry['movementFt']:
            raise ValueError('A five-foot step needs a round with no other movement')
        entry['fiveFootStep'] = True
    state['phase'] = 'acting'
    return state


def delay_action(encounter):
    """Take no action now and delay (SPECIAL INITIATIVE ACTIONS.txt, DELAY).

    The turn ends with nothing spent and the actor leaves the round's order of
    battle until they take the delayed action (`resume_delayed_action`). The
    delay expires if their next regular action comes first ("you don't get to
    take a delayed action, though you can delay again"). Delaying never
    interrupts anyone else's action.
    """
    if encounter['phase'] not in ('start', 'acting'):
        raise ValueError('Not an available action phase or action type')
    state = deepcopy(encounter)
    actor = state['order'][state['index']]
    if state.get('spentActions') or state.get('castingConsumedTurn'):
        raise ValueError('Delaying means taking no action this turn')
    if actor in state['pending']:
        raise ValueError('Caster is occupied by a continuous cast')
    state.setdefault('pendingDelayByActorId', {})[actor] = state['round']
    if actor in state.get('actedActorIdsThisRound', []):
        state['actedActorIdsThisRound'].remove(actor)
    state['phase'] = 'end'
    return state


def pending_delay(encounter, actor_id):
    """The round the actor's open delay was taken (falsy 0 counts), or None."""
    return dict(encounter.get('pendingDelayByActorId', {})).get(actor_id)


def resume_delayed_action(encounter, actor_id, *, condition_flags=()):
    """Take the delayed action now, fixing the initiative result at this point.

    The actor is inserted immediately after the count the encounter has
    reached ("act then, thus fixing your new initiative count at that point")
    and takes a normal turn. Requires the between-turns moment — delay cannot
    interrupt anyone else's action (SPECIAL INITIATIVE ACTIONS.txt, DELAY).
    """
    if encounter['phase'] not in ('between-turns', 'end'):
        raise ValueError("Delaying cannot interrupt anyone else's action")
    if encounter.get('pendingDelayByActorId', {}).get(actor_id) is None:
        raise ValueError('No delayed action is pending for this actor')
    _require_member(encounter, actor_id)
    state = deepcopy(encounter)
    order = state['order']
    old_idx = order.index(actor_id)
    order.pop(old_idx)
    if old_idx <= state['index']:
        state['index'] -= 1
    insert_at = state['index'] + 1
    order.insert(insert_at, actor_id)
    state['index'] = insert_at
    return _begin_turn(state, actor_id, flags=tuple(condition_flags))


def ready_action(encounter, action_type, *, trigger):
    """Ready a standard, move, or free action (SPECIAL INITIATIVE ACTIONS.txt).

    Readying is a standard action and does not provoke. `trigger` records the
    caller's "conditions under which you will take it"; the prepared action
    fires with `trigger_ready` before the actor's next action, or expires at
    that turn ("you don't get to take a readied action, though you can ready
    the same action again").
    """
    if action_type not in ('standard', 'move', 'free'):
        raise ValueError('You can ready a standard action, a move action, or a free action')
    if not isinstance(trigger, str) or not trigger.strip():
        raise ValueError('Specify the conditions under which you will take the action')
    state = spend_action(encounter, 'standard')
    actor = state['order'][state['index']]
    state.setdefault('pendingReadyByActorId', {})[actor] = dict(
        actionType=action_type, trigger=trigger, readyRound=state['round'],
        readyGameSeconds=encounter_clock(state)['gameSeconds'])
    return state


def pending_ready(encounter, actor_id):
    """The actor's untriggered readied action record, or None."""
    return dict(encounter.get('pendingReadyByActorId', {})).get(actor_id)


def trigger_ready(encounter, actor_id, *, interrupt_actor_id, condition_flags=()):
    """Take the readied action just before the action that triggers it.

    The actor is reordered immediately ahead of `interrupt_actor_id` for the
    rest of the encounter ("you act immediately ahead of the character whose
    action triggered your readied action") and takes only the prepared action
    (plus free actions and the usual five-foot step, which still refuses after
    any other movement this round). Called during the interrupter's turn, the
    interrupted turn is stashed and resumes at `end_turn` ("he continues his
    actions once you complete your readied action"); called between turns, the
    interrupter's turn proceeds next. The window is any time before the
    readying actor's own next action (SPECIAL INITIATIVE ACTIONS.txt, READY).
    """
    if actor_id == interrupt_actor_id:
        raise ValueError("The trigger must come from another character's activities")
    _require_member(encounter, actor_id)
    _require_member(encounter, interrupt_actor_id)
    ready = encounter.get('pendingReadyByActorId', {}).get(actor_id)
    if ready is None:
        raise ValueError('No readied action is pending for this actor')
    state = deepcopy(encounter)
    interrupted = None
    if state['phase'] in ('start', 'acting'):
        current = state['order'][state['index']]
        if current != interrupt_actor_id:
            raise ValueError('The readied action fires just before the triggering action')
        interrupted = dict(turnActorId=current, phase=state['phase'],
                           actions=state['actions'],
                           spentActions=list(state.get('spentActions', [])),
                           castingConsumedTurn=state.get('castingConsumedTurn'),
                           turnBlockedByMountControl=state.get('turnBlockedByMountControl'),
                           turnKind=state.get('turnKind'),
                           readiedActionType=state.get('readiedActionType'))
    elif state['phase'] in ('between-turns', 'end'):
        _, next_actor = _next_turn_position(state)
        if next_actor != interrupt_actor_id:
            raise ValueError('The readied action fires just before the triggering action')
    else:
        raise ValueError('Not an available action phase or action type')
    order = state['order']
    order.pop(order.index(actor_id))
    order.insert(order.index(interrupt_actor_id), actor_id)
    state['index'] = order.index(actor_id)
    if interrupted is not None:
        state.setdefault('interruptedTurns', []).append(interrupted)
    base = dict(standard=1 if ready['actionType'] == 'standard' else 0,
                move=1 if ready['actionType'] == 'move' else 0,
                quickened=False, swift=0)
    return _begin_turn(state, actor_id, base_budget=base, flags=tuple(condition_flags),
                       mark_readied=ready['actionType'])


def _require_member(encounter, actor_id):
    """The round ledger is per-member: the initiative roster is the
    membership (2026-12-07 ruling), so an outside actor banks, claims, or
    spends nothing."""
    if actor_id not in encounter['order']:
        raise ValueError('actor-not-in-the-encounter')


def use_immediate_action(encounter, actor_id, *, flat_footed):
    """Use an immediate action: on the actor's own turn it spends that turn's
    swift; off-turn it spends the coming turn's swift ("using an immediate
    action before your turn is equivalent to using your swift action for the
    coming turn"). Flat-footed actors cannot use immediate actions, and no
    second immediate or swift action may follow an off-turn use until after
    the actor's next turn (ACTIONS IN COMBAT.txt, Immediate Action). Only a
    roster member may take one — the roster is the membership.
    """
    _require_member(encounter, actor_id)
    if flat_footed:
        raise ValueError('A flat-footed character cannot use an immediate action')
    state = deepcopy(encounter)
    current = state['order'][state['index']] if state['index'] >= 0 else None
    if actor_id == current and state['phase'] in ('start', 'acting'):
        return spend_action(state, 'swift')
    if state.get('pendingSwiftLossByActorId', {}).get(actor_id):
        raise ValueError('No immediate or swift action until after the actor\'s next turn')
    state.setdefault('pendingSwiftLossByActorId', {})[actor_id] = True
    return state


def claim_round_use(encounter, actor_id, use_id):
    """Claim a once-per-round use (Deflect Arrows and kin) on the encounter's
    round ledger; a second claim by the same actor in the same round refuses,
    and only a roster member may claim — the roster is the membership."""
    _require_member(encounter, actor_id)
    state = deepcopy(encounter)
    entry = _round_entry(state, actor_id)
    if use_id in entry['roundUses']:
        raise ValueError(f'The {use_id} use is already claimed this round')
    entry['roundUses'][use_id] = True
    return state


def round_use_claimed(encounter, actor_id, use_id):
    """Whether the actor already claimed this once-per-round use."""
    entry = (encounter.get('roundLedgerByActorId', {}).get(actor_id, {})
             .get(str(encounter['round']), {}))
    return use_id in entry.get('roundUses', {})


def record_opportunity_spend(encounter, actor_id, provoker_id, *, allowance, movement=False,
                             flat_footed=False, allowed_while_flat_footed=False):
    """Spend one of the actor's attacks of opportunity against a provoking
    opponent, on the round ledger.

    The caller supplies the facts the engine cannot see: `allowance`, the
    actor's per-round limit computed from `opportunity_attack_limit` with the
    actor's real effects, and `flat_footed`, the actor's state at the reaction
    moment. A flat-footed actor cannot make the attack (COMBAT INITIATIVE &
    SURPRISE.txt, Flat-Footed) — except with Combat Reflexes, the printed
    exception ("With this feat, you may also make attacks of opportunity
    while flat-footed", FEATS.txt; DM ruling 2026-12-15), which the caller
    confirms with `allowed_while_flat_footed`. Only a roster member may spend — the roster is
    the membership. Moving out of more than one square threatened
    by the same opponent counts as one opportunity for that opponent (same
    file, Combat Reflexes and Additional Attacks of Opportunity): the second
    movement provocation from the same opponent refuses without consuming the
    allowance, while two distracting acts from the same opponent each cost
    one — "if the same opponent provokes two attacks of opportunity from you,
    you could make two separate attacks of opportunity".
    """
    _require_member(encounter, actor_id)
    if type(allowance) is not int or allowance < 0:
        raise ValueError('The allowance is the actor\'s computed per-round limit')
    state = deepcopy(encounter)
    entry = _round_entry(state, actor_id)
    spends = entry.setdefault('opportunityAttacks', [])
    if flat_footed and not allowed_while_flat_footed:
        raise ValueError('A flat-footed character can\'t make attacks of opportunity')
    if movement and any(s['provokerId'] == provoker_id and s['movement'] for s in spends):
        raise ValueError('Moving out of more than one square threatened by the same opponent '
                         'counts as one opportunity for that opponent')
    if len(spends) >= allowance:
        raise ValueError(f'The attack-of-opportunity allowance ({allowance}) is spent this round')
    spends.append(dict(provokerId=provoker_id, movement=bool(movement)))
    return state


def opportunity_spends(encounter, actor_id):
    """The actor's recorded opportunity-attack spends this round."""
    entry = (encounter.get('roundLedgerByActorId', {}).get(actor_id, {})
             .get(str(encounter['round']), {}))
    return list(entry.get('opportunityAttacks', ()))


def schedule_cast(encounter, actor, plan):
    """Commit the action; delayed spells return only when their timing resolves."""
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor:
        raise ValueError('Not the caster\'s turn')
    if plan.get('componentCheck', {}).get('status') == 'blocked':
        raise ValueError('Casting components unavailable: ' + ', '.join(plan['componentCheck']['blockedReasons']))
    if actor in encounter['pending']:
        raise ValueError('Finish or interrupt the pending cast before starting another')
    timing = plan['timing']
    if timing['completion'] == 'manual':
        raise ValueError('This casting time needs an explicit ruling')
    if 'quicken-spell' in plan['metamagic'] and encounter['actions'].get('quickened'):
        raise ValueError('Already quickened a spell this turn')
    state = spend_action(encounter, timing['action'])
    if 'quicken-spell' in plan['metamagic']:
        state['actions']['quickened'] = True
        # Casting a quickened spell is a swift action (ACTIONS IN COMBAT.txt,
        # Cast a Quickened Spell): it spends the turn's swift on top of the
        # spell's own timing action.
        if timing['action'] != 'swift':
            state['actions']['swift'] = 0
            state.setdefault('spentActions', []).append(['swift'])
    if timing['completion'] == 'current-turn':
        return state, [deepcopy(plan)]
    elapsed = timing['elapsed']
    pending = {'plan': deepcopy(plan)}
    if timing['completion'] == 'initiative':
        pending['readyRound'] = state['round'] + elapsed['amount']
    else:
        pending['readySeconds'] = encounter_clock(state)['gameSeconds'] + seconds(elapsed['unit'], elapsed['amount'])
    state['pending'][actor] = pending
    return state, []


def end_turn(encounter):
    if encounter['phase'] not in ('start', 'acting'):
        raise ValueError('No active turn')
    state = deepcopy(encounter)
    state['phase'] = 'end'
    actor = state['order'][state['index']]
    pending = state['pending'].get(actor)
    completed = ([state['pending'].pop(actor)['plan']]
                 if pending and pending.get('completeAtEnd') else [])
    # A readied action that interrupted a turn hands the turn back at its end
    # ("he continues his actions once you complete your readied action").
    if state.get('turnKind') == 'readied' and state.get('interruptedTurns'):
        saved = state['interruptedTurns'].pop()
        state['index'] = state['order'].index(saved['turnActorId'])
        state['phase'] = saved['phase']
        state['actions'] = saved['actions']
        state['spentActions'] = saved['spentActions']
        state['castingConsumedTurn'] = saved['castingConsumedTurn']
        state['turnBlockedByMountControl'] = saved['turnBlockedByMountControl']
        if saved.get('turnKind') is None:
            state.pop('turnKind', None)
            state.pop('readiedActionType', None)
        else:
            state['turnKind'] = saved['turnKind']
            state['readiedActionType'] = saved.get('readiedActionType')
    return state, completed


def interrupt_cast(encounter, actor):
    state = deepcopy(encounter)
    if actor not in state['pending']:
        raise ValueError('No pending cast')
    del state['pending'][actor]
    return state


def expiry_at(clock, unit, amount):
    if unit == 'round' and 'initiativeIndex' in clock and clock.get('encounterId') is not None:
        return {'kind': 'initiative', 'round': clock['round'] + amount,
                'initiativeIndex': clock['initiativeIndex'], 'encounterId': clock.get('encounterId'),
                'gameSeconds': clock['gameSeconds'] + seconds(unit, amount)}
    return {'kind': 'elapsed', 'gameSeconds': clock['gameSeconds'] + seconds(unit, amount)}


def expired(expiry, clock):
    if expiry.get('kind') == 'permanent':
        return False
    if (expiry['kind'] == 'initiative' and 'initiativeIndex' in clock
            and expiry.get('encounterId') is not None
            and expiry['encounterId'] == clock.get('encounterId')):
        return (clock['round'], clock['initiativeIndex']) >= (expiry['round'], expiry['initiativeIndex'])
    return clock['gameSeconds'] >= expiry['gameSeconds']


def schedule_downtime_cast(plan, game_seconds):
    """Return a completion timestamp for a cast outside initiative, without spending slots."""
    if plan.get('componentCheck', {}).get('status') == 'blocked':
        raise ValueError('Casting components unavailable: ' + ', '.join(plan['componentCheck']['blockedReasons']))
    timing = plan['timing']
    if timing['completion'] == 'manual':
        raise ValueError('This casting time needs an explicit ruling')
    interval = timing.get('elapsed')
    delay = seconds(interval['unit'], interval['amount']) if interval else 0
    delay += seconds('round', timing.get('extraFullRoundActions', 0))
    return {'completion': {'kind': 'elapsed', 'gameSeconds': game_seconds + delay},
            'plan': deepcopy(plan)}


def new_campaign_clock(*, game_seconds=0):
    """Serializable elapsed clock; initiative still belongs to the encounter."""
    return {'gameSeconds': _timestamp(game_seconds), 'deadlinesById': {}}


def _timestamp(value):
    if type(value) is not int or value < 0:
        raise ValueError('Game time must be a nonnegative integer timestamp')
    return value


def campaign_clock_view(state):
    """Day zero starts at epoch; a day boundary is not a rest or recovery."""
    now = _timestamp(state['gameSeconds'])
    day, offset = divmod(now, SECONDS['day'])
    return dict(gameSeconds=now, dayId=day, secondsIntoDay=offset)


def queue_deadline(state, deadline_id, expiry, *, subject_id, kind):
    """Register a link to a rule-owned elapsed deadline, not a second job ledger."""
    if any(not isinstance(key, str) or not key for key in (deadline_id, subject_id, kind)):
        raise ValueError('Deadline, kind and subject IDs are required')
    if expiry['kind'] != 'elapsed':
        raise ValueError('Initiative deadlines stay with the encounter')
    due = _timestamp(expiry['gameSeconds'])
    if due < state['gameSeconds'] or deadline_id in state['deadlinesById']:
        raise ValueError('Deadline is in the past or already queued')
    result = deepcopy(state)
    result['deadlinesById'][deadline_id] = dict(deadlineId=deadline_id, gameSeconds=due,
                                               subjectId=subject_id, kind=kind)
    return result


def _advance_to(state, target_seconds):
    """Advance no further than the first unresolved deadline; never apply effects."""
    target = _timestamp(target_seconds)
    now = _timestamp(state['gameSeconds'])
    if target < now:
        raise ValueError('Campaign time cannot run backwards')
    result = deepcopy(state)
    due = [entry for entry in result['deadlinesById'].values() if entry['gameSeconds'] <= target]
    stop = min((entry['gameSeconds'] for entry in due), default=target)
    if stop < now:
        raise ValueError('Campaign clock contains an overdue deadline')
    result['gameSeconds'] = stop
    at_stop = sorted((entry for entry in due if entry['gameSeconds'] == stop), key=lambda e: e['deadlineId'])
    return result, dict(**campaign_clock_view(result), elapsedSeconds=stop - now,
                        remainingSeconds=target - stop, requestedGameSeconds=target,
                        dueDeadlines=deepcopy(at_stop))


def advance_to(state, target_seconds):
    """Advance toward an absolute downtime endpoint."""
    if state.get('activeEncounterId') is not None:
        raise ValueError('Advance the active encounter instead of taking a downtime chunk')
    return _advance_to(state, target_seconds)


def advance_time(state, unit, amount):
    """Request a chunk in rounds, minutes, hours, days or weeks."""
    return advance_to(state, state['gameSeconds'] + seconds(unit, amount))


def remove_deadline(state, deadline_id, *, cancelled=False):
    """Acknowledge a due deadline after resolution, or cancel an interrupted job."""
    entry = state['deadlinesById'][deadline_id]
    if not cancelled and entry['gameSeconds'] != state['gameSeconds']:
        raise ValueError('Only a due deadline can be acknowledged')
    result = deepcopy(state)
    del result['deadlinesById'][deadline_id]
    return result


def timing_catalog(source, lines):
    """Publish the clock contract and the existing unit conversion table."""
    actions = lines('ACTIONS IN COMBAT.txt')
    return dict(secondsByUnit=SECONDS, source=source('TIMING.txt', line=3),
                regularTurn={'standard': 1, 'move': 1, 'fullRoundReplacesBoth': True,
                             'standardExchangesForMove': True,
                             'source': source('TIMING.txt', line=5)},
                surpriseTurn={'standardOrMove': 1, 'source': source('TIMING.txt', line=5)},
                freeActions='dm-limited',
                swiftActions=dict(perTurn=1, doesNotSpendStandardOrMove=True,
                                  source=source('ACTIONS IN COMBAT.txt',
                                                line=next(i for i, text in enumerate(actions, 1)
                                                          if text.startswith('Swift Action:')))),
                immediateActions=dict(onTurnEqualsSwift=True, offTurnSpendsNextTurnSwift=True,
                                      noSecondSwiftOrImmediateUntilAfterNextTurn=True,
                                      flatFootedBlocks=True,
                                      ruleSource=source('ACTIONS IN COMBAT.txt',
                                                        line=next(i for i, text in enumerate(actions, 1)
                                                                  if text.startswith('Using an immediate action on your turn'))),
                                      definitionSource=source('ACTIONS IN COMBAT.txt',
                                                              line=next(i for i, text in enumerate(actions, 1)
                                                                        if text.startswith('Immediate Action:')))),
                fiveFootStep=dict(perRound=1, distanceFt=5, requiresNoOtherMovement=True,
                                  provokes=False,
                                  source=source('ACTIONS IN COMBAT.txt',
                                                line=next(i for i, text in enumerate(actions, 1)
                                                          if text.startswith('Take 5-Foot Step')))),
                clocksById={
                    'elapsed': dict(timestampField='gameSeconds', epochDayId=0, dayUnitId='day',
                                    dayBoundaryGrantsRest=False, dayBoundaryGrantsSpellRecovery=False,
                                    source=source('TIMING.txt', line=13)),
                    'initiative': dict(orderFields=['round', 'initiativeIndex'], scopeField='encounterId',
                                       roundUnitId='round', elapsedFallbackField='gameSeconds',
                                       source=source('TIMING.txt', line=9)),
                },
                campaignAdvance=dict(clockId='elapsed', chunkUnitIds=list(SECONDS),
                                     stopAt='first-unresolved-deadline', reportAllTiedDeadlines=True,
                                     requiresAcknowledgement=True, appliesDueEffects=False),
                encounterHandoff=dict(clockId='elapsed', blocksDowntimeWhileActive=True,
                                      dueDeadlinesBeforeTurn=True, endTimePolicy='confirmed-timestamp',
                                      unresolvedCastsBlockClosure=True),
                castingCompletionClockIds={'current-turn': 'initiative', 'initiative': 'initiative',
                                           'elapsed': 'elapsed'})


def open_campaign_encounter(state, actor_order, **options):
    """Start initiative on the campaign clock; settle due events first."""
    if state.get('activeEncounterId') is not None:
        raise ValueError('A campaign encounter is already active')
    now = state['gameSeconds']
    if advance_to(state, now)[1]['dueDeadlines']:
        raise ValueError('Resolve due campaign deadlines before opening initiative')
    encounter = new_encounter(actor_order, start_seconds=now, **options)
    return dict(deepcopy(state), activeEncounterId=encounter['encounterId']), encounter


def _require_campaign_encounter(state, encounter):
    if state.get('activeEncounterId') != encounter['encounterId'] or state.get('activeEncounterId') is None:
        raise ValueError('Encounter does not own this campaign clock')


def campaign_next_turn(state, encounter, **turn_context):
    """Reach the next turn only after elapsed deadlines at or before it resolve."""
    _require_campaign_encounter(state, encounter)
    candidate, _ = _next_turn_position(encounter)
    target = encounter_clock(candidate)['gameSeconds']
    updated, report = _advance_to(state, target)
    if report['dueDeadlines']:
        return updated, deepcopy(encounter), [], dict(report, turnStarted=False, endedRound=None)
    resumed, completed = start_next_turn(encounter, **turn_context)
    ended_round = (dict(encounterId=encounter['encounterId'], round=encounter['round'])
                   if resumed['round'] != encounter['round'] else None)
    return updated, resumed, completed, dict(report, turnStarted=True, endedRound=ended_round)


def close_campaign_encounter(state, encounter, *, end_seconds):
    """Return to downtime at a confirmed elapsed time, without dropping casts."""
    _require_campaign_encounter(state, encounter)
    if encounter['phase'] not in ('between-turns', 'end') or encounter['pending']:
        raise ValueError('End the turn and resolve or interrupt pending casts first')
    if _timestamp(end_seconds) < encounter_clock(encounter)['gameSeconds']:
        raise ValueError('End time predates the encounter clock')
    updated, report = _advance_to(state, end_seconds)
    if report['dueDeadlines']:
        return updated, dict(report, encounterClosed=False)
    updated.pop('activeEncounterId')
    return updated, dict(report, encounterClosed=True)
