import json
import unittest

from tools.game_time import advance_time, new_campaign_clock
from tools.item_checkout import check_in_item, check_out_item, overdue_loans
from tools.item_custody import add_item, inventory_for, new_inventory
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class CheckoutTest(unittest.TestCase):
    """Loans are their own transaction; records are history, not deletions."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def sword(self):
        state, key = add_item(self.core, new_inventory(), 'weapon:longsword',
                              dict(kind='carrier', actorId='keeper'), owner_id='keeper')
        return state, key

    def test_checkout_transfers_and_records_the_loan(self):
        state, key = self.sword()
        clock = new_campaign_clock()
        inventory, clock, loan = check_out_item(self.core, state, clock, key, loan_id='L1',
                                                borrower_id='borrower', keeper_id='keeper',
                                                due_game_seconds=3600, handoff_confirmed=True)
        self.assertEqual((loan['loanId'], loan['borrowerId'], loan['keeperId'], loan['returned']),
                         ('L1', 'borrower', 'keeper', False))
        self.assertEqual(inventory['itemsByInstanceId'][key]['currentOwnerId'], 'borrower')
        self.assertIn('item-checkout:L1', clock['deadlinesById'])
        self.assertIn(key, inventory_for(self.core, inventory, 'borrower')['carriedInstanceIds'])

    def test_checkout_gates(self):
        state, key = self.sword()
        clock = new_campaign_clock()
        with self.assertRaisesRegex(ValueError, 'Confirm the physical handoff'):
            check_out_item(self.core, state, clock, key, loan_id='L1', borrower_id='borrower',
                           keeper_id='keeper', handoff_confirmed=False)
        with self.assertRaisesRegex(ValueError, 'future clock timestamp'):
            check_out_item(self.core, state, clock, key, loan_id='L1', borrower_id='borrower',
                           keeper_id='keeper', due_game_seconds=0, handoff_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'keeper does not currently own'):
            check_out_item(self.core, state, clock, key, loan_id='L1', borrower_id='borrower',
                           keeper_id='someone-else', handoff_confirmed=True)
        inventory, clock, _ = check_out_item(self.core, state, clock, key, loan_id='L1',
                                             borrower_id='borrower', keeper_id='keeper',
                                             handoff_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            check_out_item(self.core, inventory, clock, key, loan_id='L1', borrower_id='other',
                           keeper_id='keeper', handoff_confirmed=True)
        # A second loan of the same already-out instance is refused.
        with self.assertRaisesRegex(ValueError, 'already checked out'):
            check_out_item(self.core, inventory, clock, key, loan_id='L3', borrower_id='other',
                           keeper_id='borrower', handoff_confirmed=True)

    def test_checkin_returns_and_keeps_history(self):
        state, key = self.sword()
        clock = new_campaign_clock()
        inventory, clock, _ = check_out_item(self.core, state, clock, key, loan_id='L1',
                                             borrower_id='borrower', keeper_id='keeper',
                                             due_game_seconds=3600, handoff_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'Confirm the physical return'):
            check_in_item(self.core, inventory, clock, 'L1', return_confirmed=False)
        clock, _ = advance_time(clock, 'minute', 30)
        inventory, clock, loan = check_in_item(self.core, inventory, clock, 'L1',
                                               return_confirmed=True)
        self.assertTrue(loan['returned'])
        self.assertEqual(loan['returnedAtGameSeconds'], 1800)
        self.assertEqual(inventory['itemsByInstanceId'][key]['currentOwnerId'], 'keeper')
        self.assertEqual(list(clock['deadlinesById']), [])  # early return resolves the due deadline
        with self.assertRaisesRegex(ValueError, 'already returned'):
            check_in_item(self.core, inventory, clock, 'L1', return_confirmed=True)
        # The record survives as history.
        self.assertEqual(inventory['loansById']['L1']['itemInstanceId'], key)

    def test_overdue_loans_never_enforce_themselves(self):
        state, key = self.sword()
        clock = new_campaign_clock()
        inventory, clock, _ = check_out_item(self.core, state, clock, key, loan_id='L1',
                                             borrower_id='borrower', keeper_id='keeper',
                                             due_game_seconds=3600, handoff_confirmed=True)
        self.assertEqual(overdue_loans(inventory, clock), [])
        clock, _ = advance_time(clock, 'hour', 2)
        overdue = overdue_loans(inventory, clock)
        self.assertEqual([loan['loanId'] for loan in overdue], ['L1'])
        # Without a due time a loan never goes overdue.
        state2, key2 = self.sword()
        inventory2, clock2, _ = check_out_item(self.core, state2, clock, key2,
                                               loan_id='L2', borrower_id='borrower', keeper_id='keeper',
                                               handoff_confirmed=True)
        self.assertEqual(overdue_loans(inventory2, clock2), [])


if __name__ == '__main__':
    unittest.main()
