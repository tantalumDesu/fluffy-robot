"""The sphere of annihilation: control checks, contests, and interactions.

Canon: SPECIFIC CURSED ITEMS.txt — a 2-foot globe of absolute blackness, a
hole in the continuity of the multiverse; matter that touches it is utterly
destroyed, restorable only by a deity. It is static until controlled by
mental effort: a control check (1d20 + character level + Int modifier)
against DC 30 as a move action establishes control from up to 40 feet, must
be maintained with a check each round, and a successful check lets the
character move the sphere as a free action — 40 + 10 feet per character
level away, at a speed of 10 feet + 5 per 5 points the check exceeded 30.
A failed check slides the sphere 10 feet toward the character attempting to
move it. Contested control is opposed; a gate spell gambles 50/35/15; a rod
of cancellation negates both in a 2d6x10, 60-foot explosion; dispel magic
and mage's disjunction have no effect. The talisman of the sphere (its
sphereControlProfile is already typed) doubles the check's modifiers and
relaxes maintenance to every other round — the caller supplies the doubled
totals and the cadence; this machine owns the control state, the ranges,
the speeds, and the interaction outcomes.
"""
from copy import deepcopy

from .game_time import encounter_clock, spend_action
from .item_custody import _clear_equipment, _subtree

DC = 30
ESTABLISH_RANGE_FT = 40
ROUND_SPEED_BASE_FT = 10
ROUND_SPEED_STEP_FT = 5
SLIDE_ON_FAILURE_FT = 10


def _state(state, sphere_id):
    spheres = state.setdefault('spheresById', {})
    return spheres.setdefault(sphere_id, dict(controllerId=None, controlRangeFt=None,
                                              maintainedRounds=0, lastCheckRound=None))


def _new_attempt(inventory_or_state, attempt_id):
    uses = (inventory_or_state.get('resolvedItemUses')
            or inventory_or_state.get('resolvedSphereUses') or {})
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in uses:
        raise ValueError('A new attempt ID is required')


def attempt_control(core, state, encounter, actor_id, sphere_id, *, attempt_id,
                    check_total, character_level, round_number,
                    talisman_held=False):
    """One control check against DC 30 (a move action).

    `check_total` is the caller's roll plus character level plus the Int
    modifier (doubled when the talisman of the sphere is held). On success
    the actor becomes the controller: the control range starts at 40 feet
    and extends to 40 + 10 per character level while control is maintained,
    and the free-action move for this round is allowed at a speed of 10
    feet + 5 per 5 points the check exceeded 30. On a failure the sphere
    slides 10 feet toward the actor and control (if any) is lost.
    """
    _new_attempt(state, attempt_id)
    if type(character_level) is not int or character_level < 1:
        raise ValueError('The control check needs the character level')
    if type(check_total) is not int or check_total < 1:
        raise ValueError('Roll the control check and supply the total')
    spent = spend_action(encounter, 'move')
    updated = deepcopy(state)
    sphere = _state(updated, sphere_id)
    sphere['lastCheckRound'] = round_number
    receipt = dict(attemptId=attempt_id, actorId=actor_id, sphereId=sphere_id,
                   check=dict(total=check_total, dc=DC, talismanHeld=talisman_held),
                   round=round_number)
    if check_total >= DC:
        sphere['controllerId'] = actor_id
        sphere['controlRangeFt'] = ESTABLISH_RANGE_FT
        sphere['maintainedRounds'] += 1
        sphere['extendedRangeFt'] = ESTABLISH_RANGE_FT + 10 * character_level
        sphere['speedThisRoundFt'] = ROUND_SPEED_BASE_FT \
            + ROUND_SPEED_STEP_FT * ((check_total - DC) // 5)
        receipt.update(status='controlled', controllerId=actor_id,
                       freeActionMove=dict(allowed=True,
                                           speedFt=sphere['speedThisRoundFt'],
                                           rangeFt=sphere['extendedRangeFt']))
    else:
        sphere['controllerId'] = None
        sphere['controlRangeFt'] = None
        sphere['maintainedRounds'] = 0
        sphere['slidTowardActorFt'] = SLIDE_ON_FAILURE_FT
        receipt.update(status='control-failed',
                       slid=dict(feet=SLIDE_ON_FAILURE_FT,
                                 direction='toward the character attempting to move it'))
    updated.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def maintain_control(core, state, encounter, actor_id, sphere_id, *, attempt_id,
                     check_total, round_number, talisman_held=False):
    """One round of control maintenance; a failure releases the sphere.

    While control is maintained in subsequent rounds the controller can
    work from 40 + 10 feet per character level (the caller supplies the
    level through the attempt's round facts). The talisman relaxes the
    cadence to every other round — the caller skips the off rounds.
    """
    _new_attempt(state, attempt_id)
    sphere = _state(deepcopy(state), sphere_id)
    if sphere.get('controllerId') != actor_id:
        raise ValueError('Only the current controller maintains control')
    spent = spend_action(encounter, 'free')
    updated = deepcopy(state)
    sphere = _state(updated, sphere_id)
    sphere['lastCheckRound'] = round_number
    receipt = dict(attemptId=attempt_id, actorId=actor_id, sphereId=sphere_id,
                   check=dict(total=check_total, dc=DC, talismanHeld=talisman_held),
                   round=round_number)
    if check_total >= DC:
        sphere['maintainedRounds'] += 1
        receipt.update(status='maintained',
                       maintainedRounds=sphere['maintainedRounds'])
    else:
        sphere.update(controllerId=None, controlRangeFt=None, maintainedRounds=0,
                      slidTowardActorFt=SLIDE_ON_FAILURE_FT)
        receipt.update(status='control-failed',
                       slid=dict(feet=SLIDE_ON_FAILURE_FT,
                                 direction='toward the character attempting to move it'))
    updated.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def contest_control(core, state, encounter, contenders, sphere_id, *, attempt_id,
                    roll_totals_by_actor):
    """Two or more creatures vie for control: the rolls are opposed.

    The highest successful roll wins; if none are successful, the sphere
    slips toward the one who rolled lowest. The caller supplies each
    contender's total (level and Int modifier already applied, talismans
    doubled).
    """
    _new_attempt(state, attempt_id)
    if len(roll_totals_by_actor) < 2:
        raise ValueError('A contest needs at least two contenders')
    for actor in roll_totals_by_actor:
        if actor not in contenders:
            raise ValueError(f'{actor} is not a recorded contender')
    spent = spend_action(encounter, 'move')
    updated = deepcopy(state)
    sphere = _state(updated, sphere_id)
    ranked = sorted(roll_totals_by_actor.items(), key=lambda kv: kv[1], reverse=True)
    winners = [(actor, total) for actor, total in ranked if total >= DC]
    receipt = dict(attemptId=attempt_id, sphereId=sphere_id,
                   rolls=deepcopy(dict(ranked)), dc=DC)
    if winners:
        actor, total = winners[0]
        sphere['controllerId'] = actor
        sphere['controlRangeFt'] = ESTABLISH_RANGE_FT
        sphere['maintainedRounds'] += 1
        receipt.update(status='controlled', controllerId=actor, winningTotal=total)
    else:
        lowest_actor, lowest_total = ranked[-1]
        sphere['controllerId'] = None
        sphere['slidTowardActorFt'] = SLIDE_ON_FAILURE_FT
        receipt.update(status='uncontrolled',
                       slipped=dict(toward=lowest_actor, feet=SLIDE_ON_FAILURE_FT))
    updated.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def cast_gate_at_sphere(core, state, encounter, actor_id, sphere_id, *, attempt_id,
                        roll_percent):
    """A gate spell gambles: 01–50 destroys it, 51–85 nothing, 86–100 a gap.

    The 15% failure tears a gap in the spatial fabric, catapulting
    everything within a 180-foot radius into another plane — the caller
    adjudicates the catapulted creatures and destinations.
    """
    _new_attempt(state, attempt_id)
    if type(roll_percent) is not int or not 1 <= roll_percent <= 100:
        raise ValueError('Roll the d% for the gate gamble')
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(state)
    _state(updated, sphere_id)
    if roll_percent <= 50:
        del updated['spheresById'][sphere_id]
        outcome = 'destroyed'
    elif roll_percent <= 85:
        outcome = 'nothing happens'
    else:
        outcome = dict(gap=dict(radiusFt=180, effect='everything is catapulted into '
                                'another plane', adjudicatedBy='caller'))
    receipt = dict(attemptId=attempt_id, actorId=actor_id, sphereId=sphere_id,
                   rollPercent=roll_percent, outcome=outcome,
                   status='gate-cast')
    updated.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def touch_with_rod_of_cancellation(core, state, encounter, actor_id, sphere_id, *,
                                   attempt_id):
    """A rod of cancellation and the sphere negate each other.

    A tremendous explosion: everything within a 60-foot radius takes
    2d6x10 points of damage; both the rod and the sphere are gone. The
    caller rolls the damage and adjudicates the area.
    """
    _new_attempt(state, attempt_id)
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(state)
    _state(updated, sphere_id)
    del updated['spheresById'][sphere_id]
    receipt = dict(attemptId=attempt_id, actorId=actor_id, sphereId=sphere_id,
                   explosion=dict(radiusFt=60, damage='2d6x10',
                                  adjudicatedBy='caller'),
                   bothNegated=True, status='mutual-destruction')
    updated.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def annihilate_item(core, state, inventory, sphere_id, instance_id, *, attempt_id):
    """Matter touches the sphere: the item is gone, utterly destroyed.

    Only the direct intervention of a deity can restore an annihilated
    thing — the instance is removed from the ledger inventory, and the
    receipt marks it unrestorable by mortal magic. A container's contents
    are destroyed with it (the container machine's rupture precedent: the
    family destroys the whole subtree, never leaves dangling custody
    references behind). The transcribed sphere prose names no container
    interaction, so no planar-rift consequence is composed here — the
    caller adjudicates any larger consequence; nothing is invented.
    """
    _new_attempt(state, attempt_id)
    if instance_id not in inventory['itemsByInstanceId']:
        raise ValueError('Unknown item instance')
    destroyed = sorted(_subtree(inventory['itemsByInstanceId'], instance_id))
    updated_state = deepcopy(state)
    updated_inventory = deepcopy(inventory)
    _clear_equipment(updated_inventory, destroyed)
    for key in destroyed:
        del updated_inventory['itemsByInstanceId'][key]
    receipt = dict(attemptId=attempt_id, sphereId=sphere_id,
                   destroyedInstanceIds=destroyed,
                   restoration='only the direct intervention of a deity',
                   status='annihilated')
    updated_state.setdefault('resolvedSphereUses', {})[attempt_id] = deepcopy(receipt)
    return updated_state, updated_inventory, receipt
