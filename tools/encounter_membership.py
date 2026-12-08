"""Encounter membership: the immutable initiative roster gates custody.

Membership is the encounter's own initiative roster, fixed when the
encounter opens — the owner's 2026-12-07 ruling: no additions mid-encounter,
followers and hirelings included ("I would not allow adding
followers/hirelings during a combat encounter anyway"). Exits are the
owner-approved 2026-12-08 exception: an actor who flees, submits, dies, or
falls unconscious leaves the roster (tools/encounter_exits.py), and this
gate reads who remains. Using an item whose
root carrier is outside the roster fails closed with
`carrier-not-in-the-encounter`; the caller's `remote_custody_confirmed` is
the only exception. The acting actor's own absence is
`actor-not-in-the-encounter` and is not confirmable — an outside actor
cannot act inside this encounter. Items lying in the world at the scene
have no carrier and are usable by a present actor. Outside encounters
(downtime) no membership gate applies; custody rules already govern.
"""
from .item_custody import _root


def membership_roster(encounter):
    """The encounter's actor roster — the membership, fixed at opening;
    exits (the owner-approved exception) remove actors and this reads who remains."""
    order = encounter.get('order') if isinstance(encounter, dict) else None
    if not isinstance(order, list) or not order:
        raise ValueError('The encounter has no initiative roster')
    return list(order)


def custody_blockers(inventory, encounter, actor_id, instance_id):
    """Availability blockers for using an item during an encounter.

    Returns `actor-not-in-the-encounter` when the acting actor is outside the
    roster (never confirmable), and `carrier-not-in-the-encounter` when the
    item's root carrier is outside the roster (confirmable by the caller's
    `remote_custody_confirmed`). A world-located root has no carrier and
    blocks nothing.
    """
    roster = set(membership_roster(encounter))
    if actor_id not in roster:
        return ['actor-not-in-the-encounter']
    root = _root(inventory['itemsByInstanceId'], instance_id)
    if root.get('kind') == 'carrier':
        carrier = root.get('actorId')
        if isinstance(carrier, str) and carrier and carrier not in roster:
            return ['carrier-not-in-the-encounter']
    return []


def require_encounter_custody(inventory, encounter, actor_id, instance_id, *,
                              remote_custody_confirmed=False):
    """Raise the custody blockers for machines without blocker lists.

    The artifact machines commit directly instead of collecting blockers, so
    they call this after their turn check: `actor-not-in-the-encounter` never
    confirms, `carrier-not-in-the-encounter` yields to the caller's
    `remote_custody_confirmed`.
    """
    blockers = custody_blockers(inventory, encounter, actor_id, instance_id)
    blockers = [b for b in blockers
                if not (b == 'carrier-not-in-the-encounter' and remote_custody_confirmed)]
    if blockers:
        raise ValueError(', '.join(blockers))
