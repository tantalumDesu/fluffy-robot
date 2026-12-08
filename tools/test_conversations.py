"""The conversation envelope: propose the scene, the DM adjudicates the shift."""
import unittest

from tools.campaign_ledger import new_campaign_ledger
from tools.conversations import adjudicate_conversation, propose_conversation
from tools.core_cache import load_core

CORE = load_core()


class ProposeConversationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_proposal_composes_and_commits_nothing(self):
        ledger = new_campaign_ledger(day_id=1)
        proposal = propose_conversation(self.core, current_attitude='Hostile',
                                        desired_attitude='Unfriendly',
                                        recognized=True, opinion='positive',
                                        reputation_bonus=4)
        self.assertEqual(proposal['status'], 'proposed')
        self.assertEqual(proposal['attitudeShift']['dc'], 20)  # the matrix's own cell
        self.assertEqual(proposal['reputation']['skillModifiers']['diplomacy'], 4)
        self.assertEqual(proposal['reputation']['recognitionCheck']['standardDc'], 25)
        self.assertEqual(ledger['rulings'], [])  # proposing rules nothing

    def test_the_sections_are_independent(self):
        attitude_only = propose_conversation(self.core, current_attitude='Indifferent',
                                             desired_attitude='Friendly')
        self.assertNotIn('reputation', attitude_only)
        reputation_only = propose_conversation(self.core, current_attitude='Indifferent',
                                               recognized=True, opinion='negative',
                                               reputation_bonus=2)
        self.assertNotIn('attitudeShift', reputation_only)
        self.assertEqual(reputation_only['reputation']['skillModifiers'],
                         {'bluff': -2, 'intimidate': -2})

    def test_the_matrix_and_recognition_gates_read_through(self):
        dead_end = propose_conversation(self.core, current_attitude='Helpful',
                                        desired_attitude='Hostile')
        self.assertIsNone(dead_end['attitudeShift']['dc'])  # the canon's "—"
        low_int = propose_conversation(self.core, current_attitude='Indifferent',
                                       recognized=True, opinion='positive',
                                       reputation_bonus=6, recognizer_int=4)
        self.assertEqual(low_int['reputation']['skillModifiers'], {})
        with self.assertRaises(ValueError):  # an attitude the ladder does not know
            propose_conversation(self.core, current_attitude='Adoring',
                                 desired_attitude='Friendly')


class AdjudicateConversationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_success_shifts_one_step_and_records_the_ruling(self):
        ledger = new_campaign_ledger(day_id=2)
        attitudes = {'guard': 'unfriendly'}
        ledger, receipt = adjudicate_conversation(
            self.core, ledger, 'guard', current_attitude='unfriendly', check_result=15,
            reason='the paladin vouches for the stranger', npc_attitudes=attitudes,
            conversation_id='conv-7')
        self.assertEqual((receipt['fromAttitude'], receipt['toAttitude'], receipt['success']),
                         ('unfriendly', 'indifferent', True))
        self.assertEqual(attitudes['guard'], 'indifferent')  # the caller's storage, one mutation
        ruling = ledger['rulings'][-1]
        self.assertEqual(ruling['context']['kind'], 'conversation-adjudicated')
        self.assertEqual(ruling['context']['conversationId'], 'conv-7')
        self.assertIn('vouches', ruling['text'])
        self.assertEqual(receipt['ruling']['context']['npcId'], 'guard')
        self.assertIn('possibleActions', receipt['behavior'])  # what the attitude means

    def test_failure_leaves_the_attitude_and_the_reason_still_records(self):
        ledger = new_campaign_ledger(day_id=2)
        attitudes = {'mayor': 'indifferent'}
        ledger, receipt = adjudicate_conversation(
            self.core, ledger, 'mayor', current_attitude='indifferent', check_result=14,
            reason='a clumsy bribe, quietly refused', npc_attitudes=attitudes)
        self.assertEqual(receipt['toAttitude'], 'friendly')  # the attempted step
        self.assertFalse(receipt['success'])
        self.assertEqual(attitudes['mayor'], 'indifferent')  # failure changes nothing
        self.assertEqual(ledger['rulings'][-1]['context']['success'], False)
        self.assertIn('clumsy bribe', ledger['rulings'][-1]['text'])

    def test_the_rushed_penalty_is_named_on_the_receipt(self):
        ledger = new_campaign_ledger(day_id=2)
        _, receipt = adjudicate_conversation(
            self.core, ledger, 'guard', current_attitude='friendly', check_result=19,
            rushed=True, reason='no time for pleasantries')
        self.assertEqual(receipt['dc'], 20)  # the matrix's friendly-to-helpful cell
        self.assertEqual(receipt['rushedPenalty'], -10)  # the baked penalty, named
        self.assertFalse(receipt['success'])  # the caller supplied the penalized 19

    def test_the_ladder_tops_out_and_the_reason_is_mandatory(self):
        ledger = new_campaign_ledger(day_id=2)
        with self.assertRaisesRegex(ValueError, 'tops out'):
            adjudicate_conversation(self.core, ledger, 'ally', current_attitude='helpful',
                                    check_result=50, reason='already devoted')
        with self.assertRaisesRegex(ValueError, 'Record why'):
            adjudicate_conversation(self.core, ledger, 'guard', current_attitude='unfriendly',
                                    check_result=15, reason='   ')
        with self.assertRaisesRegex(ValueError, 'Unknown attitude'):
            adjudicate_conversation(self.core, ledger, 'guard', current_attitude='adoring',
                                    check_result=15, reason='a word that is not an attitude')
        # The ladder only ever steps up one rung, so the matrix's "Less than N"
        # diagonals and dead ends never face the adjudicator — Hostile's one
        # reachable shift is to Unfriendly, and a good check takes it.
        ledger2 = new_campaign_ledger(day_id=2)
        _, receipt = adjudicate_conversation(self.core, ledger2, 'marauder',
                                             current_attitude='hostile', check_result=40,
                                             reason='the ransom is paid and generous')
        self.assertEqual((receipt['fromAttitude'], receipt['toAttitude'], receipt['success']),
                         ('hostile', 'unfriendly', True))


if __name__ == '__main__':
    unittest.main()
