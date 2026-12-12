"""Persistent Paladin mount service; not a general inventory engine."""
from copy import deepcopy

from .game_time import encounter_clock, seconds, spend_action


def mount_service(core, history, state, *, game_seconds, day_id, fallen=False):
    rules = core['companions']['paladinMountService']
    level = history['classLevels'].get('paladin', 0)
    death = state.get('death')
    in_mourning = bool(death and game_seconds < death['untilSeconds'])
    locked = in_mourning and level <= death['paladinLevel']
    expiry = state.get('expiresAtSeconds')
    active = bool(not fallen and level >= rules['minimumPaladinLevel'] and not locked
                  and state.get('mountLink') and expiry is not None and game_seconds < expiry)
    used = state.get('callsUsed', 0) if state.get('callDayId') == day_id else 0
    blockers = [key for key, blocked in (
        ('fallen-paladin', fallen), ('paladin-level-too-low', level < rules['minimumPaladinLevel']),
        ('mount-death-lockout', locked), ('mount-already-present', active),
        ('daily-use-spent', used >= rules['callsPerDay'])) if blocked]
    return dict(active=active, gearAccessible=active, remainingSeconds=expiry-game_seconds if active else 0,
                callBlockerIds=blockers, callAction=rules['callAction'], dismissAction=rules['dismissAction'],
                durationHours=level * rules['hoursPerPaladinLevel'],
                deathPenalty=rules['deathAttackDamagePenalty'] if in_mourning else 0)


def transition_mount(core, history, state, event, *, game_seconds, day_id, fallen=False,
                     encounter=None, actor_id=None, mount_link=None, adjacent_confirmed=False):
    """Resolve a call, dismissal, clock sync, or confirmed death without mutating inputs."""
    if encounter is not None and game_seconds != encounter_clock(encounter)['gameSeconds']:
        raise ValueError('Mount service time must match the encounter clock')
    status = mount_service(core, history, state, game_seconds=game_seconds, day_id=day_id, fallen=fallen)
    rules = core['companions']['paladinMountService']
    result, battle = deepcopy(state), deepcopy(encounter)
    outcome = dict(event=event, detachedRiderIds=[], draftReleaseRequired=False, droppedGear=[],
                   mountInstanceId=None)
    link = result.get('mountLink')
    if event in ('call', 'dismiss') and battle is not None:
        if actor_id is None or battle['phase'] not in ('start', 'acting') or battle['order'][battle['index']] != actor_id:
            raise ValueError('It is not the Paladin\'s action phase')
        battle = spend_action(battle, rules['callAction' if event == 'call' else 'dismissAction'])
    if event == 'call':
        if state.get('expiresAtSeconds') is not None and not status['active']:
            raise ValueError('Synchronize the expired mount before calling it again')
        if status['callBlockerIds'] or not adjacent_confirmed:
            raise ValueError(f"Cannot call mount: {status['callBlockerIds'] or ['adjacent-space-required']}")
        if link is not None and mount_link is not None and mount_link != link:
            raise ValueError('Call the currently bonded mount')
        link = link or mount_link
        if not link or link.get('acquiredByClassId') != 'paladin':
            raise ValueError('A Paladin special mount link is required')
        from .companion_sheet import project_creature
        project_creature(core, history, link)
        used = result.get('callsUsed', 0) if result.get('callDayId') == day_id else 0
        result.update(mountLink=deepcopy(link), expiresAtSeconds=game_seconds + seconds('hour', status['durationHours']),
                      callDayId=day_id, callsUsed=used+1, hpDamage=0, conditionIds=[])
        if result.get('death') and game_seconds >= result['death']['untilSeconds']:
            result.pop('death')
    elif event in ('dismiss', 'sync', 'death'):
        if event != 'sync' and not status['active']:
            raise ValueError('The special mount is not present')
        if result.get('expiresAtSeconds') is not None and (event != 'sync' or not status['active']):
            instance = link['instanceId']
            outcome['mountInstanceId'] = instance
            result.pop('expiresAtSeconds')
            outcome['draftReleaseRequired'] = True
            if battle is not None:
                riders = battle.get('mountedByRiderId', {})
                outcome['detachedRiderIds'] = [rider for rider, mount in riders.items() if mount == instance]
                for rider in outcome['detachedRiderIds']:
                    del riders[rider]
                battle.get('mountMovementByInstanceId', {}).pop(instance, None)
            if event == 'death':
                result['death'] = dict(untilSeconds=game_seconds + seconds('day', rules['deathLockoutDays']),
                                       paladinLevel=history['classLevels'].get('paladin', 0))
                outcome['droppedGear'] = result.pop('gear', [])
                result.pop('mountLink')
            else:
                result.update(hpDamage=0, conditionIds=[])
    else:
        raise ValueError('Unknown special mount event')
    return result, battle, outcome


def update_mount_gear(core, history, state, gear, **clock):
    """Record the complete mount gear list while present; no ownership transfer implied."""
    if not mount_service(core, history, state, **clock)['gearAccessible']:
        raise ValueError('The special mount\'s gear is not accessible')
    gear = list(gear)
    ids = [entry['instanceId'] for entry in gear]
    if len(ids) != len(set(ids)) or any(entry['itemId'] not in core['inventory']['itemsById'] for entry in gear):
        raise ValueError('Mount gear requires unique instances and known definitions')
    return dict(deepcopy(state), gear=deepcopy(gear))
