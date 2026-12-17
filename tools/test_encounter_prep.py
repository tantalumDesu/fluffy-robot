"""Encounter prep: printed-table plans, ad hoc boundaries, and ledger storage."""
import unittest

from tools.campaign_ledger import (add_party_member, new_campaign_ledger,
                                   player_campaign_view)
from tools.core_cache import load_core
from tools.encounter_prep import prep_encounter, record_encounter_prep

CORE = load_core()


class UniformGroupTest(unittest.TestCase):
    def test_four_orcs_sit_at_the_printed_cells(self):
        plan = prep_encounter(CORE, partyLevel=6,
                              roster=[dict(monsterId='orc', count=4)])
        self.assertEqual(plan['elOptions'], [2, 3])
        self.assertEqual(plan['difficultyByEl'], {'2': 'easy', '3': 'easy'})
        self.assertFalse(plan['adHoc'])
        self.assertEqual(plan['roster'][0]['challengeRatingText'], '1/2')
        self.assertEqual(plan['roster'][0]['name'], 'Orc')
        self.assertEqual(plan['xpPreview']['perCharacter'][0]['xp'], 600)

    def test_one_ogre_is_its_own_cr(self):
        plan = prep_encounter(CORE, partyLevel=3,
                              roster=[dict(monsterId='ogre', count=1)])
        self.assertEqual(plan['elOptions'], [3])
        self.assertEqual(plan['difficultyByEl'], {'3': 'challenging'})
        self.assertFalse(plan['adHoc'])


class MixedPairTest(unittest.TestCase):
    def test_the_printed_mixed_pair_rule(self):
        plan = prep_encounter(CORE, partyLevel=4,
                              roster=[dict(monsterId='gnoll', count=1),
                                      dict(monsterId='ogre', count=1)])
        self.assertEqual(plan['elOptions'], [4])
        self.assertEqual(plan['difficultyByEl'], {'4': 'challenging'})
        self.assertFalse(plan['adHoc'])


class AdHocBoundariesTest(unittest.TestCase):
    def test_groups_of_thirteen_or_more_are_ad_hoc(self):
        plan = prep_encounter(CORE, partyLevel=6,
                              roster=[dict(monsterId='orc', count=13)])
        self.assertTrue(plan['adHoc'])
        self.assertTrue(plan['adHocReason'])
        self.assertEqual(plan['elOptions'], [])

    def test_a_single_fractional_cr_is_below_the_table(self):
        plan = prep_encounter(CORE, partyLevel=1,
                              roster=[dict(monsterId='orc', count=1)])
        self.assertTrue(plan['adHoc'])
        self.assertIn('below the table', plan['adHocReason'])

    def test_pairs_more_than_two_crs_apart_are_ad_hoc(self):
        plan = prep_encounter(CORE, partyLevel=6,
                              roster=[dict(monsterId='orc', count=1),
                                      dict(monsterId='ogre', count=1)])
        self.assertTrue(plan['adHoc'])
        self.assertIn('two CRs below', plan['adHocReason'])

    def test_groups_beyond_the_pair_rule_are_ad_hoc_with_the_xp_preview(self):
        plan = prep_encounter(CORE, partyLevel=6,
                              roster=[dict(monsterId='orc', count=2),
                                      dict(monsterId='ogre', count=2)])
        self.assertTrue(plan['adHoc'])
        self.assertIn('ad hoc by DM decision', plan['adHocReason'])
        self.assertEqual(plan['xpPreview']['partySize'], 1)
        self.assertTrue(plan['xpPreview']['perCharacter'][0]['xp'] > 0)

    def test_unknown_monsters_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'Unknown monster id'):
            prep_encounter(CORE, partyLevel=6,
                           roster=[dict(monsterId='dragon-turtle-king', count=1)])
        with self.assertRaisesRegex(ValueError, 'positive integers'):
            prep_encounter(CORE, partyLevel=6, roster=[dict(monsterId='orc', count=0)])


class LedgerStorageTest(unittest.TestCase):
    def test_a_plan_records_dm_side_only(self):
        plan = prep_encounter(CORE, partyLevel=3,
                              roster=[dict(monsterId='ogre', count=1)])
        ledger = new_campaign_ledger(day_id=5)
        ledger = add_party_member(ledger, 'hero')
        ledger = record_encounter_prep(ledger, plan, reason='The road ambush')
        entry = ledger['encounterPreps'][0]
        self.assertEqual(entry['reason'], 'The road ambush')
        self.assertEqual(entry['elOptions'], [3])
        self.assertEqual(entry['dayId'], 5)
        self.assertNotIn('encounterPreps', player_campaign_view(CORE, ledger, 'hero'))
        with self.assertRaisesRegex(ValueError, 'encounter plan'):
            record_encounter_prep(new_campaign_ledger(), dict(partyLevel=3))


if __name__ == '__main__':
    unittest.main()
