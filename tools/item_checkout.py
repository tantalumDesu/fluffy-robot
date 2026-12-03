"""Magic-item checkout: loans from a keeper to a borrower, on the clock.

Checkout is its own transaction, separate from found loot, purchases, and
crafting jobs: the item physically transfers to the borrower while a loan
record in the inventory tracks who holds it, from whom, and when it is due.
An optional campaign-clock deadline carries the due time; the clock never
applies effects, and returning the item resolves its own deadline. Loans are
history: a returned loan stays in the record with its return timestamp.
"""
from copy import deepcopy

from .game_time import queue_deadline, remove_deadline
from .item_custody import transfer_item


def check_out_item(core, inventory, clock, instance_id, *, loan_id, borrower_id, keeper_id,
                   due_game_seconds=None, handoff_confirmed=False):
    """Hand an item to a borrower and record the open loan."""
    if not isinstance(loan_id, str) or not loan_id:
        raise ValueError('A loan ID is required')
    loans = inventory.setdefault('loansById', {})
    if loan_id in loans:
        raise ValueError('This loan ID already exists')
    if instance_id in {loan['itemInstanceId'] for loan in loans.values() if not loan.get('returned')}:
        raise ValueError('That item is already checked out')
    if not handoff_confirmed:
        raise ValueError('Confirm the physical handoff to the borrower')
    if due_game_seconds is not None and (type(due_game_seconds) is not int or due_game_seconds <= clock['gameSeconds']):
        raise ValueError('A due time must be a future clock timestamp')
    item = inventory['itemsByInstanceId'][instance_id]
    if item['currentOwnerId'] != keeper_id:
        raise ValueError('The named keeper does not currently own that item')
    updated = transfer_item(core, inventory, instance_id, borrower_id,
                            dict(kind='carrier', actorId=borrower_id), access_confirmed=True)
    loan = dict(loanId=loan_id, itemInstanceId=instance_id, borrowerId=borrower_id,
                keeperId=keeper_id, checkedOutAtGameSeconds=clock['gameSeconds'],
                dueGameSeconds=due_game_seconds, returned=False,
                returnedAtGameSeconds=None)
    updated.setdefault('loansById', {})[loan_id] = loan
    if due_game_seconds is not None:
        clock = queue_deadline(clock, f'item-checkout:{loan_id}',
                               {'kind': 'elapsed', 'gameSeconds': due_game_seconds},
                               subject_id=loan_id, kind='item-checkout-due')
    return updated, clock, dict(loan)


def check_in_item(core, inventory, clock, loan_id, *, return_confirmed=False):
    """Return a checked-out item to its keeper; the loan record stays."""
    loan = inventory.setdefault('loansById', {}).get(loan_id)
    if not loan:
        raise ValueError('No such loan')
    if loan.get('returned'):
        raise ValueError('That loan was already returned')
    if not return_confirmed:
        raise ValueError('Confirm the physical return to the keeper')
    updated = transfer_item(core, inventory, loan['itemInstanceId'], loan['keeperId'],
                            dict(kind='carrier', actorId=loan['keeperId']), access_confirmed=True)
    updated['loansById'][loan_id]['returned'] = True
    updated['loansById'][loan_id]['returnedAtGameSeconds'] = clock['gameSeconds']
    clock = remove_deadline(clock, f'item-checkout:{loan_id}', cancelled=True)
    return updated, clock, dict(updated['loansById'][loan_id])


def overdue_loans(inventory, clock):
    """Open loans whose due time has passed; the clock never enforces them."""
    now = clock['gameSeconds']
    return [dict(loan) for loan in inventory.get('loansById', {}).values()
            if not loan.get('returned') and loan.get('dueGameSeconds') is not None
            and loan['dueGameSeconds'] <= now]
