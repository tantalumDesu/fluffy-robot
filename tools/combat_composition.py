"""Composition routing: the combat plans bind to the encounter clock.

The plan machines (ranged_attacks, attack_trades) stay pure plan-builders —
they gate their own facts and declare their action cost. This layer spends
that declared action on the acting actor's turn through the encounter's
enforced economy (tools/game_time.py) and moves the once-per-round state
onto the round ledger, so the composition F7 recorded as caller-trust is
policed by construction. Without an encounter the machines keep their
declared-trade fallback: the caller composes by hand.
"""
from copy import deepcopy

from .game_time import _ACTIONS, claim_round_use, round_use_claimed, spend_action
from .attack_trades import cleave_plan, whirlwind_plan
from .ranged_attacks import (deflect_ranged_attack, manyshot_plan, rapid_shot_plan,
                             snatch_ranged_attack)

# The shared once-per-round pool: Snatch Arrows is used with the Deflect
# Arrows feat and the feat allows one deflection per round (FEATS.txt's
# Deflect Arrows text; the machines already gate the feat pairing).
_DEFLECT_CLAIM_ID = 'deflect-arrows'


def _require_turn(encounter, actor_id):
    if encounter['phase'] not in ('start', 'acting') or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the actor\'s turn')


def _round_entry(encounter, actor_id):
    return (encounter.get('roundLedgerByActorId', {}).get(actor_id, {})
            .get(str(encounter['round']), {}))


def compose_action_plan(core, encounter, actor_id, plan, *, movement_ft=None):
    """Spend the plan's declared action on the acting actor's turn.

    The plan machine already validated its own facts; this spends the action
    it declares — 'standard', 'move', 'full-round', 'swift', or 'free' — so
    the turn budget and the plan can never disagree. Plans whose action the
    caller must still declare ('attack' and other unscheduled labels) refuse
    here rather than guessing.
    """
    _require_turn(encounter, actor_id)
    action = plan.get('action')
    if action not in _ACTIONS:
        raise ValueError(f"The plan's action ({action!r}) is not a schedulable "
                         'action type; declare the underlying action yourself')
    state = spend_action(encounter, action, movement_ft=movement_ft)
    return deepcopy(plan), state


def compose_manyshot(core, encounter, actor_id, bab, distance_ft, *, feat_ids):
    """Manyshot on the clock: the standard-action volley spends the standard."""
    plan = manyshot_plan(core, bab, distance_ft, feat_ids=feat_ids)
    return compose_action_plan(core, encounter, actor_id, plan)


def compose_rapid_shot(core, encounter, actor_id, bab, *, feat_ids):
    """Rapid Shot on the clock: the feat requires the full attack action."""
    plan = rapid_shot_plan(core, bab, feat_ids=feat_ids)
    return compose_action_plan(core, encounter, actor_id, plan)


def compose_whirlwind(core, encounter, actor_id, *, opponents_in_reach, feat_ids):
    """Whirlwind Attack on the clock: the full-round action spends the turn."""
    plan = whirlwind_plan(core, opponents_in_reach=opponents_in_reach, feat_ids=feat_ids)
    return compose_action_plan(core, encounter, actor_id, plan)


def compose_cleave(core, encounter, actor_id, feat_ids):
    """Cleave on the clock: no extra action, but the round ledger polices it.

    The extra attack "can be taken whenever they apply... an exception to the
    normal limit" (ACTIONS IN COMBAT.txt, Cleave) — it costs no action, yet
    the machine's own rules bind to the ledger: the attack may not be
    preceded by a 5-foot step (the round ledger knows), and plain Cleave's
    one use per round is the ledger claim (Great Cleave is unlimited).
    Whirlwind-into-Cleave chains compose by construction: the whirlwind
    spends the full-round, the cleave rides the ledger.
    """
    _require_turn(encounter, actor_id)
    if _round_entry(encounter, actor_id).get('fiveFootStep'):
        raise ValueError('The cleave attack may not be preceded by a five-foot step')
    great = 'great-cleave' in set(feat_ids or ())
    claimed = round_use_claimed(encounter, actor_id, 'cleave')
    plan = cleave_plan(core, feat_ids, used_this_round=1 if claimed else 0)
    if not great:
        state = claim_round_use(encounter, actor_id, 'cleave')
    else:
        state = deepcopy(encounter)
    return plan, state


def _compose_deflection(core, encounter, actor_id, machine, *, feat_ids, **facts):
    """Run the machine's gates first (pure — a refusal consumes nothing), then
    hold the once-per-round use on the round ledger: the state the machines
    used to trust the caller with. Snatch Arrows shares the Deflect Arrows
    claim."""
    if actor_id not in encounter['order']:
        raise ValueError('The actor is not in the encounter')
    receipt = machine(core, feat_ids=feat_ids, used_this_round=False, **facts)
    state = claim_round_use(encounter, actor_id, _DEFLECT_CLAIM_ID)
    return receipt, state


def compose_deflect_ranged_attack(core, encounter, actor_id, *, feat_ids, **facts):
    """Deflect Arrows on the clock: the once-per-round use rides the ledger."""
    return _compose_deflection(core, encounter, actor_id, deflect_ranged_attack,
                               feat_ids=feat_ids, **facts)


def compose_snatch_ranged_attack(core, encounter, actor_id, *, feat_ids, **facts):
    """Snatch Arrows on the clock: same gates, same once-per-round pool."""
    return _compose_deflection(core, encounter, actor_id, snatch_ranged_attack,
                               feat_ids=feat_ids, **facts)
