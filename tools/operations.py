"""The operations facade: one registry over the engine's operation families.

Future development plugs in here. Every operation the engine performs falls
into one of two state shapes — an item activation threading the custody
inventory and the encounter, or a campaign operation on the ledger — and this
module registers each family's plan and commit handlers behind one name.
Calling code dispatches by name instead of importing twenty-nine modules; a
new machine becomes a registration instead of a rewrite.

The facade adds no rules. Confirmations (`target_confirmed`,
`remote_custody_confirmed`, `scroll_access`, sale confirmations, die rolls,
caller facts) pass through to the family handlers untouched — the engine's
guards stay the single authority, and the facade never sets a confirmation on
the caller's behalf or swallows a refusal. What the facade does add:

- one name per operation, with `describe_operations()` deriving each handler's
  argument names from the signatures themselves (the executable form of the
  integration guide — no second source of truth to drift);
- uniform envelopes: item-use plans carry the operation and family next to the
  engine's plan; commit receipts carry the operation and attempt id next to
  the engine's receipt, which passes through verbatim;
- dispatch-level refusals for the seam itself: an unknown operation refuses,
  and an item-use commit demands an attempt id (the engine refuses one that is
  empty or replayed; the facade refuses one that was never supplied).
"""
from copy import deepcopy
import inspect

from .campaign_ledger import (adjust_purses, award_xp, bind_intelligence, grant_item,
                              identify_item, purchase_for, sell_to)
from .item_command_word import command_word_plan, speak_command_word
from .magic_item_use import (preview_trigger, single_use_plan, use_single, use_trigger,
                             use_wondrous_dose)
from .scroll_inscriptions import scroll_entry_plan, use_scroll_inscription


class _ItemUse:
    """A registered item activation: an optional plan phase and a commit.

    `plan_kwarg`/`commit_kwarg` name the routing slot for per-item arguments
    that sit outside the free `facts` mapping (the command word's `power_id`,
    the scroll's `entry_index`).
    """

    def __init__(self, commit, plan=None, plan_kwarg=None, commit_kwarg=None):
        self.plan = plan
        self.commit = commit
        self.plan_kwarg = plan_kwarg
        self.commit_kwarg = commit_kwarg


class _LedgerOperation:
    """A registered campaign operation on the ledger.

    `takes_core` marks the handlers whose signature leads with the typed core
    (`purchase_for`, `grant_item`, ...); `award_xp` takes only the ledger.
    `unpacks_instance` marks the one handler that returns the new instance id
    alongside the ledger, so the facade receipt can carry it.
    """

    def __init__(self, handler, *, takes_core=True, unpacks_instance=False):
        self.handler = handler
        self.takes_core = takes_core
        self.unpacks_instance = unpacks_instance


ITEM_USES = {
    'single-use': _ItemUse(plan=single_use_plan, commit=use_single),
    'scroll-inscription': _ItemUse(plan=scroll_entry_plan, commit=use_scroll_inscription,
                                   plan_kwarg='entry_index', commit_kwarg='entry_index'),
    'spell-trigger': _ItemUse(plan=preview_trigger, commit=use_trigger),
    'command-word': _ItemUse(plan=command_word_plan, commit=speak_command_word,
                             plan_kwarg='power_id', commit_kwarg='power_id'),
    'wondrous-dose': _ItemUse(commit=use_wondrous_dose),
}

LEDGER_OPERATIONS = {
    'purchase': _LedgerOperation(purchase_for),
    'sale': _LedgerOperation(sell_to),
    'xp-award': _LedgerOperation(award_xp, takes_core=False),
    'purse-adjustment': _LedgerOperation(adjust_purses),
    'grant-item': _LedgerOperation(grant_item, unpacks_instance=True),
    'identify-item': _LedgerOperation(identify_item),
    'bind-intelligence': _LedgerOperation(bind_intelligence),
}


def describe_operations():
    """Every registered operation with the handler's own argument names.

    Derived from the signatures by inspection — the registry cannot claim an
    argument the handler does not accept.
    """
    described = {}
    for name, family in ITEM_USES.items():
        for phase in ('plan', 'commit'):
            handler = getattr(family, phase)
            if handler is None:
                continue
            parameters = [parameter for parameter in inspect.signature(handler).parameters
                          if parameter not in ('core', 'inventory', 'encounter', 'actor_id',
                                               'instance_id')]
            entry = described.setdefault(name, {'family': 'item-use',
                                                'arguments': {}, 'phases': []})
            entry['phases'].append(phase)
            entry['arguments'][phase] = parameters
    for name, operation in LEDGER_OPERATIONS.items():
        parameters = [parameter for parameter in inspect.signature(operation.handler).parameters
                      if parameter not in ('core', 'ledger')]
        described[name] = {'family': 'ledger', 'arguments': parameters,
                           'phases': ['perform']}
    return described


def plan_item_use(core, inventory, encounter, operation, actor_id, instance_id, *, facts=None):
    """Run a registered item-use family's plan phase (the blocker surface).

    Families without a separate plan phase refuse — their commit refuses
    fail-closed on the same facts.
    """
    family = ITEM_USES.get(operation)
    if family is None:
        raise ValueError(f'Unknown item-use operation: {operation}')
    if family.plan is None:
        raise ValueError(f'{operation} has no plan phase; the commit refuses fail-closed')
    routed = dict(facts or {})
    if family.plan_kwarg is not None and family.plan_kwarg not in routed:
        raise ValueError(f'{operation} plans need {family.plan_kwarg} in facts')
    plan = family.plan(core, inventory, actor_id, instance_id,
                       encounter=encounter, **routed)
    return dict(operation=operation, family='item-use', plan=plan)


def commit_item_use(core, inventory, encounter, operation, actor_id, instance_id, *,
                    attempt_id, facts=None):
    """Commit a registered item activation; returns (inventory, encounter, receipt).

    `facts` are the family handler's own keyword arguments — confirmations,
    caller facts, die rolls, the caller's stated outcome for a single-use
    commit. The engine's receipt passes through verbatim with the operation
    and attempt id added; replayed or empty attempt ids refuse (here at the
    seam, and in the engine's idempotency ledger).
    """
    if not isinstance(attempt_id, str) or not attempt_id:
        raise ValueError('An item-use commit requires an attempt ID')
    family = ITEM_USES.get(operation)
    if family is None:
        raise ValueError(f'Unknown item-use operation: {operation}')
    routed = dict(facts or {})
    if family.commit_kwarg is not None and family.commit_kwarg not in routed:
        raise ValueError(f'{operation} commits need {family.commit_kwarg} in facts')
    inventory, encounter, effects, receipt = family.commit(
        core, inventory, encounter, actor_id, instance_id,
        attempt_id=attempt_id, **routed)
    return inventory, encounter, dict(receipt, operation=operation, attemptId=attempt_id,
                                      effects=tuple(effects))


def perform_ledger_operation(core, ledger, operation, *, arguments=None):
    """Perform a registered campaign operation; returns (ledger, receipt).

    `arguments` are the handler's own keyword arguments (the purchase's
    quantities and level, the XP award's mapping, the purse adjustment's
    deltas and reason). The ledger ops record their receipts in the ledger
    itself (purchases, sales, the XP ledger, identifications, treasure);
    the facade receipt names the operation and carries the new instance id
    where the handler returns one.
    """
    registered = LEDGER_OPERATIONS.get(operation)
    if registered is None:
        raise ValueError(f'Unknown ledger operation: {operation}')
    arguments = dict(arguments or {})
    if registered.takes_core:
        result = registered.handler(core, ledger, **arguments)
    else:
        result = registered.handler(ledger, **arguments)
    if registered.unpacks_instance:
        ledger, instance_id = result
        return ledger, dict(operation=operation, status='applied', instanceId=instance_id)
    return result, dict(operation=operation, status='applied')
