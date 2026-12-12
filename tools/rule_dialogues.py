"""Machine-readable rule prompts backed by existing projections and resolvers."""

from .game_time import spend_action


def driven_work_dialogue(vehicle, puller_id):
    """Describe a single Work attempt without rolling or changing state."""
    command = vehicle['workCommandsByInstanceId'][puller_id]
    driver = vehicle['driverInstanceId']
    blockers = []
    if driver is None or puller_id not in vehicle['drivenPullerInstanceIds']:
        blockers.append('driver-required')
    if not vehicle['canPull']:
        blockers.append('load-exceeds-capacity')
    return dict(ruleId='driven-work', status='blocked' if blockers else 'requires-check',
                blockerIds=blockers, actorId=driver, targetId=puller_id,
                action=command['action'], check=dict(skillId='handle-animal', dc=command['dc'],
                                                     inputId='checkTotal'))


def resolve_driven_work(encounter, vehicle, puller_id, *, check_total):
    """Spend the driver's action even on failure; do not infer movement or team orders."""
    dialogue = driven_work_dialogue(vehicle, puller_id)
    if dialogue['blockerIds']:
        raise ValueError(', '.join(dialogue['blockerIds']))
    if (encounter['phase'] not in ('start', 'acting') or
            encounter['order'][encounter['index']] != dialogue['actorId']):
        raise ValueError('It is not the driver\'s action phase')
    if type(check_total) is not int:
        raise ValueError('Supply an integer Handle Animal check total')
    state = spend_action(encounter, dialogue['action'])
    outcome = dict(ruleId=dialogue['ruleId'], actorId=dialogue['actorId'], targetId=puller_id,
                   checkTotal=check_total, success=check_total >= dialogue['check']['dc'])
    state.setdefault('drivenWorkAttempts', []).append(outcome)
    return state, outcome
