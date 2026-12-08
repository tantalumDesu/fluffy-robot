"""The player layer: proposals, DM adjudication, and the ruling trail."""
import unittest

from tools.core_cache import load_core
from tools.campaign_ledger import new_campaign_ledger
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import equip_item
from tools.magic_item_use import register_single_use_loot
from tools.player_layer import (adjudicate_player_action, describe_player_actions,
                                propose_player_action)

CORE = load_core()


def acting_encounter():
    encounter, _ = start_next_turn(new_encounter(['hero', 'rival']))
    return encounter


def ledger_with_potion(*, day_id=2):
    ledger = new_campaign_ledger(day_id=day_id)
    ledger['party'].append('hero')
    state, key = register_single_use_loot(CORE, ledger['inventory'], 'hero',
                                          'magic:potions-oils:mage-armor-potion',
                                          caster_level=1, spell_level=1)
    ledger['inventory'] = equip_item(CORE, state, 'hero', key, hand='primary')
    return ledger, key


class ProposalTest(unittest.TestCase):
    def test_only_party_members_propose_and_only_listed_actions(self):
        ledger, key = ledger_with_potion()
        outsider = new_campaign_ledger()
        with self.assertRaises(ValueError):
            propose_player_action(CORE, outsider, 'nobody', 'single-use',
                                  instance_id=key)
        with self.assertRaises(ValueError):
            propose_player_action(CORE, ledger, 'hero', 'xp-award')
        with self.assertRaises(ValueError):
            propose_player_action(CORE, ledger, 'hero', 'identify-item', instance_id=key)

    def test_a_potion_proposal_plans_without_mutating(self):
        ledger, key = ledger_with_potion()
        proposal = propose_player_action(CORE, ledger, 'hero', 'single-use', instance_id=key,
                                         arguments=dict(target_id='hero', target_confirmed=True))
        self.assertEqual(proposal['status'], 'proposed')
        self.assertEqual(proposal['plan']['family'], 'item-use')
        self.assertIn('plan', proposal['plan'])
        self.assertEqual(ledger['rulings'], [])  # proposing rules nothing
        self.assertEqual(len(ledger['inventory']['itemsByInstanceId']), 1)

    def test_families_without_a_plan_phase_say_so(self):
        ledger, key = ledger_with_potion()
        proposal = propose_player_action(CORE, ledger, 'hero', 'wondrous-dose',
                                         instance_id=key)
        self.assertIsNone(proposal['plan']['plan'])
        self.assertIn('fail-closed', proposal['plan']['note'])

    def test_an_unknown_instance_refuses_the_plan(self):
        ledger, _key = ledger_with_potion()
        with self.assertRaises(ValueError):
            propose_player_action(CORE, ledger, 'hero', 'single-use', instance_id='hero-ghost')

    def test_a_purchase_proposal_previews_against_the_purse(self):
        ledger = new_campaign_ledger(day_id=1)
        ledger['party'].append('hero')
        ledger['inventory']['balancesCp']['hero'] = 250
        proposal = propose_player_action(CORE, ledger, 'hero', 'purchase',
                                         arguments=dict(quantities_by_item_id={'weapon:dagger': 1}))
        plan = proposal['plan']['plan']
        self.assertEqual(plan['totalCp'], 200)
        self.assertEqual(plan['remainingCp'], 50)
        poor = propose_player_action(CORE, ledger, 'hero', 'purchase',
                                     arguments=dict(quantities_by_item_id={'weapon:dagger': 2}))
        self.assertIsNone(poor['plan']['plan'])
        self.assertIn('Insufficient funds', poor['plan']['note'])
        self.assertEqual(len(ledger['inventory']['itemsByInstanceId']), 0)  # still nothing bought

    def test_the_registry_describes_itself(self):
        described = describe_player_actions()
        self.assertIn('single-use', described)
        self.assertIn('purchase', described)
        self.assertNotIn('xp-award', described)
        self.assertEqual(described['single-use']['phases'], ['plan', 'commit'])


class AdjudicationTest(unittest.TestCase):
    def test_a_refusal_records_the_reason_and_changes_nothing_else(self):
        ledger, key = ledger_with_potion()
        updated, encounter, receipt = adjudicate_player_action(
            CORE, ledger, 'hero', 'single-use', approved=False, instance_id=key,
            reason='the potion is a decoy, in-fiction suspicion holds')
        self.assertEqual(receipt['status'], 'refused')
        self.assertIsNone(encounter)
        ruling = updated['rulings'][-1]
        self.assertEqual(ruling['context']['kind'], 'player-action-refused')
        self.assertEqual(ruling['context']['action'], 'single-use')
        self.assertIn('decoy', ruling['text'])
        self.assertEqual(ruling['dayId'], 2)
        self.assertEqual(updated['inventory'], ledger['inventory'])

    def test_a_reason_is_never_optional(self):
        ledger, key = ledger_with_potion()
        with self.assertRaises(ValueError):
            adjudicate_player_action(CORE, ledger, 'hero', 'single-use', approved=False,
                                     instance_id=key, reason='  ')
        with self.assertRaises(ValueError):
            adjudicate_player_action(CORE, ledger, 'hero', 'purchase', approved=True, reason='')

    def test_an_approval_drinks_the_potion_and_logs_the_ruling(self):
        ledger, key = ledger_with_potion()
        encounter = acting_encounter()
        updated, encounter, receipt = adjudicate_player_action(
            CORE, ledger, 'hero', 'single-use', approved=True, reason='the healer nods',
            instance_id=key, encounter=encounter, attempt_id='attempt-1',
            arguments=dict(target_id='hero', target_confirmed=True, can_use_dose=True,
                           roll_die=lambda faces: 1, outcome='applied'))
        self.assertEqual(receipt['status'], 'applied')
        self.assertTrue(receipt['consumed'])
        ruling = updated['rulings'][-1]
        self.assertEqual(ruling['context']['kind'], 'player-action-approved')
        self.assertEqual(ruling['context']['instanceId'], key)
        self.assertIsNotNone(encounter)  # the caller threads it back, as everywhere
        self.assertTrue(updated['inventory']['itemsByInstanceId'][key]['state']['consumed'])

    def test_an_approval_outside_an_encounter_needs_the_attempt_id(self):
        ledger, key = ledger_with_potion()
        with self.assertRaises(ValueError):
            adjudicate_player_action(CORE, ledger, 'hero', 'single-use', approved=True,
                                     reason='nod or not, the seam demands an attempt id',
                                     instance_id=key,
                                     arguments=dict(target_id='hero', target_confirmed=True))

    def test_a_purchase_approval_mints_instances_and_debits_the_purse(self):
        ledger = new_campaign_ledger(day_id=1)
        ledger['party'].append('hero')
        ledger['inventory']['balancesCp']['hero'] = 250
        updated, encounter, receipt = adjudicate_player_action(
            CORE, ledger, 'hero', 'purchase', approved=True,
            reason='the general store has daggers',
            arguments=dict(quantities_by_item_id={'weapon:dagger': 1}))
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(updated['inventory']['balancesCp']['hero'], 50)
        owned = [item for item in updated['inventory']['itemsByInstanceId'].values()
                 if item['currentOwnerId'] == 'hero']
        self.assertEqual(len(owned), 1)
        self.assertEqual(updated['purchases'][-1]['actorId'], 'hero')
        self.assertEqual(updated['rulings'][-1]['context']['kind'], 'player-action-approved')
        self.assertIsNone(encounter)

    def test_a_proposal_never_becomes_an_action_without_adjudication(self):
        ledger, key = ledger_with_potion()
        propose_player_action(CORE, ledger, 'hero', 'single-use', instance_id=key,
                              arguments=dict(target_id='hero', target_confirmed=True))
        self.assertEqual(ledger['rulings'], [])
        self.assertEqual(len(ledger['inventory']['itemsByInstanceId']), 1)


if __name__ == '__main__':
    unittest.main()
