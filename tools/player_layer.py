"""The player layer: propose, and the DM adjudicates.

The engine's players are deliberately thin — builds live caller-side, and the
ledger carries what the campaign shares — so player autonomy runs through one
mediation envelope: a party member proposes an action the engine can execute
(item activations and purchases), the proposal surfaces the same plan the
commit machinery would consume (no mutation, no DM-private state), and the
DM approves or refuses with a recorded reason. Approval executes the existing
machinery and logs the ruling; refusal logs the ruling and changes nothing.
The engine never lets a proposal mutate anything by itself — the DM's
adjudication is the only door from a proposal to the ledger.

The player's own view stays as thin as the ledger is: day, party, their own
allowlisted inventory rows, their own XP. Character facts (conditions, sheet
totals, traits) live on the caller-owned build, so they never crossed the
seam; this module adds no second channel.
"""
from copy import deepcopy

from . import operations
from .campaign_ledger import purchase_for, record_ruling
from .item_purchase import purchase_items

# What a party member may propose. Item-use families plan and commit through
# the operations facade; the purchase runs the ordinary purchase flow. Every
# proposal is the player's own — the actor is the proposer, always.
_PLAYER_ITEM_ACTIONS = ('single-use', 'scroll-inscription', 'spell-trigger',
                        'command-word', 'wondrous-dose')
_PLAYER_ACTIONS = _PLAYER_ITEM_ACTIONS + ('purchase',)


def _require_party_member(ledger, actor_id):
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    return actor_id


def _require_action(action):
    if action not in _PLAYER_ACTIONS:
        raise ValueError(f'Players may not propose {action!r} — proposable actions are '
                         f'{sorted(_PLAYER_ACTIONS)}')
    return action


def _arguments(arguments):
    arguments = dict(arguments or {})
    if not isinstance(arguments, dict):
        raise ValueError('Proposal arguments are a mapping')
    return arguments


def describe_player_actions():
    """Every player-proposable action and its phases, from the registries."""
    described = operations.describe_operations()
    return {action: described[action] for action in sorted(_PLAYER_ACTIONS)}


def propose_player_action(core, ledger, actor_id, action, *, instance_id=None,
                          encounter=None, arguments=None):
    """Surface a proposal's plan without mutating anything.

    The plan is the same surface the commit machinery consumes, so the player
    sees exactly what an approval would execute (custody blockers, DCs, the
    receipt's shape). Families without a plan phase say so rather than fake
    one; the purchase previews its lines against the actor's own purse.
    """
    _require_party_member(ledger, actor_id)
    _require_action(action)
    arguments = _arguments(arguments)
    inventory = ledger['inventory']
    if action == 'purchase':
        quantities = arguments.get('quantities_by_item_id')
        if not isinstance(quantities, dict) or not quantities:
            raise ValueError('A purchase proposal needs quantities_by_item_id')
        funds = inventory['balancesCp'].get(actor_id, 0)
        try:
            plan = purchase_items(core, quantities, funds_cp=funds,
                                  character_level=arguments.get('character_level'))
        except ValueError as exc:
            # The planner refuses fail-closed (insufficient funds); the player
            # may see their own purse is short.
            return dict(actorId=actor_id, action=action, status='proposed',
                        plan=dict(operation='purchase', family='ledger', plan=None,
                                  note=str(exc)))
        return dict(actorId=actor_id, action=action, status='proposed',
                    plan=dict(operation='purchase', family='ledger', plan=plan))
    if instance_id is None:
        raise ValueError(f'A {action} proposal names the item instance')
    if instance_id not in inventory['itemsByInstanceId']:
        raise ValueError(f'No such item instance: {instance_id}')
    try:
        plan = operations.plan_item_use(core, inventory, encounter, action, actor_id,
                                        instance_id, facts=arguments)
    except ValueError as exc:
        if 'has no plan phase' in str(exc):
            return dict(actorId=actor_id, action=action, status='proposed',
                        plan=dict(operation=action, family='item-use', plan=None,
                                  note='plans fail-closed at commit'), arguments=arguments)
        raise
    return dict(actorId=actor_id, action=action, status='proposed',
                plan=plan, arguments=arguments)


def adjudicate_player_action(core, ledger, actor_id, action, *, approved, reason,
                             instance_id=None, encounter=None, arguments=None,
                             attempt_id=None):
    """The DM's door from a proposal to the ledger.

    Either way the reason is recorded in the ruling log — the campaign's
    memory of what was asked and why it went the way it did. Refusal changes
    nothing else. Approval runs the existing machinery: item families commit
    through the facade (the caller threads the returned encounter back, as
    everywhere else), and a purchase runs the ordinary purchase flow with the
    actor as the buyer. The returned encounter is None outside encounters.
    """
    _require_party_member(ledger, actor_id)
    _require_action(action)
    arguments = _arguments(arguments)
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the proposal is approved or refused')
    text = f"Player action {action} for {actor_id}: {'approved' if approved else 'refused'} — {reason.strip()}"
    if not approved:
        context = dict(kind='player-action-refused', actorId=actor_id, action=action)
        if instance_id is not None:
            context['instanceId'] = instance_id
        updated = record_ruling(ledger, text, context=context)
        return updated, None, dict(operation=action, actorId=actor_id, status='refused',
                                   reason=reason.strip())
    if action == 'purchase':
        quantities = arguments.get('quantities_by_item_id')
        if not isinstance(quantities, dict) or not quantities:
            raise ValueError('A purchase proposal needs quantities_by_item_id')
        purchase_arguments = dict(actor_id=actor_id, quantities_by_item_id=quantities,
                                  character_level=arguments.get('character_level'))
        updated, facade_receipt = operations.perform_ledger_operation(
            core, ledger, 'purchase', arguments=purchase_arguments)
        updated = record_ruling(updated, text, context=dict(
            kind='player-action-approved', actorId=actor_id, action=action))
        return updated, None, dict(operation=action, actorId=actor_id, status='applied',
                                   purchase=facade_receipt)
    if instance_id is None:
        raise ValueError(f'A {action} adjudication names the item instance')
    if instance_id not in ledger['inventory']['itemsByInstanceId']:
        raise ValueError(f'No such item instance: {instance_id}')
    updated = deepcopy(ledger)
    inventory, encounter, receipt = operations.commit_item_use(
        core, updated['inventory'], encounter, action, actor_id, instance_id,
        attempt_id=attempt_id, facts=arguments)
    updated['inventory'] = inventory
    updated = record_ruling(updated, text, context=dict(
        kind='player-action-approved', actorId=actor_id, action=action, instanceId=instance_id))
    return updated, encounter, dict(receipt, actorId=actor_id, status='applied')
