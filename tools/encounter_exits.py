"""Actors leaving an encounter: they submit, flee, die, or fall unconscious.

The owner's 2026-12-08 ruling governs the gear: a submitting, fleeing, or
dying actor's carried gear **drops at their location** — looting afterwards
is ordinary custody (a transfer to the looter). An unconscious actor's gear
stays on them; the ruling names the other three outcomes. The encounter
continues for everyone else: the initiative order loses the actor, the
clock skips them, the pending cast bookkeeping clears, and the membership
gate re-evaluates by itself — the exited actor is
`actor-not-in-the-encounter` the moment they leave, gear on the ground has
no carrier and is there for a present actor, and gear still on an
unconscious body carries `carrier-not-in-the-encounter` until the looter
takes it (custody, not a special rule). The roster's immutability ruling —
no additions mid-encounter — stands; exits are the owner-approved
exception, and each one records its reason on the encounter.
"""
from copy import deepcopy

from .game_time import encounter_clock
from .item_custody import _root, drop_item

#: Every supported exit outcome; the gear-drop set is the owner's ruling.
OUTCOMES = ('flees', 'submits', 'dies', 'unconscious')
_GEAR_DROPS = frozenset({'flees', 'submits', 'dies'})


def carried_root_instance_ids(inventory, actor_id):
    """Root items the actor carries — bags move with their contents."""
    items = inventory['itemsByInstanceId']
    roots = []
    for instance_id, item in items.items():
        root = _root(items, instance_id)
        if root.get('kind') == 'carrier' and root.get('actorId') == actor_id:
            roots.append(instance_id)
    return sorted(roots)


def remove_encounter_actor(core, encounter, inventory, actor_id, *, outcome, reason,
                           location_id=None):
    """Remove one actor from the encounter, recording why they left.

    The four outcomes are the canon's own ends for a combatant: `flees`,
    `submits`, `dies`, `unconscious`. Submitting, fleeing, and dying actors
    drop their carried gear at their location (`location_id` — the spot
    where they stand); an unconscious actor keeps theirs. Returns
    (encounter, inventory, receipt); the receipt's `ruling` block carries
    the reason and the context for `record_ruling`.

    Guards: the actor must be on the roster, must not be mid-turn (end the
    turn first), and a mount with a rider cannot leave on its own — remove
    the rider, and the mount bookkeeping follows the rider's exit.
    """
    if outcome not in OUTCOMES:
        raise ValueError(f'Outcome must be one of {", ".join(OUTCOMES)}')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the actor leaves the encounter')
    order = encounter.get('order')
    if not isinstance(order, list) or actor_id not in order:
        raise ValueError(f'{actor_id} is not in this encounter')
    if outcome in _GEAR_DROPS and not (isinstance(location_id, str) and location_id):
        raise ValueError('Name the location where the exiting actor stands')
    if encounter['phase'] in ('start', 'acting') and order[encounter['index']] == actor_id:
        raise ValueError("End the exiting actor's turn first")
    riders = encounter.get('mountedByRiderId', {})
    if actor_id in riders.values():
        raise ValueError('The mount leaves with its rider — remove the rider first')

    dropped = []
    out_inventory = inventory
    if outcome in _GEAR_DROPS:
        for instance_id in carried_root_instance_ids(inventory, actor_id):
            out_inventory = drop_item(core, out_inventory, instance_id, location_id,
                                      access_confirmed=True)
            dropped.append(instance_id)

    out_encounter = deepcopy(encounter)
    position = out_encounter['order'].index(actor_id)
    out_encounter['order'].remove(actor_id)
    if out_encounter['index'] >= position:
        out_encounter['index'] -= 1
    for ledger_key in ('actions', 'pending', 'roundLedgerByActorId', 'pendingSwiftLossByActorId'):
        book = out_encounter.get(ledger_key)
        if isinstance(book, dict):
            book.pop(actor_id, None)
    if actor_id in out_encounter.get('actedActorIdsThisRound', []):
        out_encounter['actedActorIdsThisRound'].remove(actor_id)
    if actor_id in out_encounter.get('mountedByRiderId', {}):
        out_encounter['mountedByRiderId'].pop(actor_id)  # the riderless mount stays
    clock = encounter_clock(out_encounter)
    exit_record = dict(actorId=actor_id, outcome=outcome, reason=reason.strip(),
                       round=clock['round'], atSeconds=clock['gameSeconds'],
                       droppedInstanceIds=dropped,
                       locationId=location_id if outcome in _GEAR_DROPS else None)
    out_encounter.setdefault('exits', []).append(exit_record)
    receipt = dict(exit_record, ruling=dict(
        text=f"{actor_id} {outcome} at round {clock['round']}: {reason.strip()}",
        context=dict(kind='encounter-exit', actorId=actor_id, outcome=outcome,
                     round=clock['round'], droppedInstanceIds=dropped, locationId=exit_record['locationId'])))
    return out_encounter, out_inventory, receipt


def exited_actor_ids(encounter):
    """Every actor who has left, in the order they left."""
    return [exit_record['actorId'] for exit_record in encounter.get('exits', ())]

