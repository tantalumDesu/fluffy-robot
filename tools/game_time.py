"""Typed elapsed time, spell timing, and initiative-ordered encounter transitions."""
import re
from copy import deepcopy
from uuid import uuid4

SECONDS = {'round': 6, 'minute': 60, 'hour': 3600, 'day': 86400, 'week': 604800}
_ACTIONS = {'standard', 'move', 'full-round', 'free'}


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
                phase='between-turns', actions={}, pending={}, mountedByRiderId={}, actedActorIdsThisRound=[])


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


def start_next_turn(encounter, *, condition_flags_by_actor=None, condition_flags_at_turn=None):
    """Advance in initiative order and return (state, completed cast plans)."""
    state, actor = _next_turn_position(encounter)
    state.setdefault('actedActorIdsThisRound', []).append(actor)
    state['phase'] = 'start'
    state['actions'] = dict(standard=1, move=int(state['round'] != 0), quickened=False)
    state['spentActions'] = []
    state['castingConsumedTurn'] = False
    state['turnBlockedByMountControl'] = False
    flags = (condition_flags_at_turn(state, actor) if condition_flags_at_turn is not None
             else (condition_flags_by_actor or {}).get(actor, ()))
    apply_turn_conditions(state, flags)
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


def apply_turn_conditions(state, flags):
    """Recompute budgets from actions actually spent; never refund a spent action."""
    budget = dict(standard=1, move=int(state['round'] != 0), quickened=state['actions'].get('quickened', False))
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


def spend_action(encounter, action):
    if encounter['phase'] not in ('start', 'acting') or action not in _ACTIONS:
        raise ValueError('Not an available action phase or action type')
    state = deepcopy(encounter)
    actor = state['order'][state['index']]
    if state['actions'].get('blocked'):
        raise ValueError('Actor cannot take actions')
    if actor in state['pending']:
        raise ValueError('Caster is occupied by a continuous cast')
    budget = state['actions']
    if 'allowed' in budget and action not in budget['allowed']:
        raise ValueError('Action prohibited by condition')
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
    state['phase'] = 'acting'
    return state


def schedule_cast(encounter, actor, plan):
    """Commit the action; delayed spells return only when their timing resolves."""
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor:
        raise ValueError('Not the caster’s turn')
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
    return state, [state['pending'].pop(actor)['plan']] if pending and pending.get('completeAtEnd') else []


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


def timing_catalog(source):
    """Publish the clock contract and the existing unit conversion table."""
    return dict(secondsByUnit=SECONDS, source=source('TIMING.txt', line=3),
                regularTurn={'standard': 1, 'move': 1, 'fullRoundReplacesBoth': True,
                             'standardExchangesForMove': True,
                             'source': source('TIMING.txt', line=5)},
                surpriseTurn={'standardOrMove': 1, 'source': source('TIMING.txt', line=5)},
                freeActions='dm-limited',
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
