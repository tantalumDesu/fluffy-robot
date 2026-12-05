import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.magic_item_use import detonate_remaining_beads, hurl_bead
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class NecklaceOfFireballsTest(unittest.TestCase):
    """Bead necklaces: typed strengths, caller-side damage, the chain hazard."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def necklace(self, tier='iii'):
        return add_item(self.core, new_inventory(), 'magic:wondrous:necklace-of-fireballs-type-' + tier,
                        dict(kind='carrier', actorId='hero'), owner_id='hero')

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_profiles_match_the_traditional_combinations(self):
        expected = {
            'i': {'5d6': 1, '3d6': 2}, 'ii': {'6d6': 1, '4d6': 2, '2d6': 2},
            'iii': {'7d6': 1, '5d6': 2, '3d6': 4}, 'iv': {'8d6': 1, '6d6': 2, '4d6': 2, '2d6': 4},
            'v': {'9d6': 1, '7d6': 2, '5d6': 2, '3d6': 2},
            'vi': {'10d6': 1, '8d6': 2, '6d6': 2, '4d6': 4},
            'vii': {'10d6': 1, '9d6': 2, '7d6': 2, '5d6': 2, '3d6': 2}}
        items = self.core['inventory']['itemsById']
        for tier, beads in expected.items():
            profile = items['magic:wondrous:necklace-of-fireballs-type-' + tier]['beadProfile']
            self.assertEqual({b['dice']: b['count'] for b in profile['beads']}, beads, tier)
            self.assertEqual(profile['fireball']['reflexDc'], 14)
            self.assertTrue(profile['fireball']['halfOnSuccessfulSave'])
            self.assertEqual(profile['fireball']['rangeFt'], 70)
            self.assertTrue(profile['wearerOnlyDetach'])
            self.assertEqual(profile['chainSaveBonus'], 7)

    def test_hurling_spends_one_bead(self):
        state, key = self.necklace('i')
        enc = self.turn()
        inventory, spent, receipt = hurl_bead(self.core, state, enc, 'hero', key, attempt_id='b1',
                                              dice='3d6', confirmed_action='standard')
        self.assertEqual(receipt['beadDice'], '3d6')
        self.assertEqual(receipt['beadsRemaining'], 2)
        self.assertEqual(receipt['fireball']['reflexDc'], 14)
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['beadsByDice'],
                         {'5d6': 1, '3d6': 1})
        inventory, spent, receipt = hurl_bead(self.core, inventory, enc, 'hero', key, attempt_id='b2',
                                              dice='3d6', confirmed_action='standard')
        self.assertEqual(receipt['beadsRemaining'], 1)
        with self.assertRaisesRegex(ValueError, 'No bead of that strength remains'):
            hurl_bead(self.core, inventory, enc, 'hero', key, attempt_id='b3', dice='3d6',
                      confirmed_action='standard')
        inventory, _, receipt = hurl_bead(self.core, inventory, enc, 'hero', key, attempt_id='b4',
                                          dice='5d6', confirmed_action='standard')
        self.assertEqual(receipt['beadsRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'No bead of that strength remains'):
            hurl_bead(self.core, inventory, enc, 'hero', key, attempt_id='b5', dice='5d6',
                      confirmed_action='standard')

    def test_only_the_wearer_detaches(self):
        state, key = self.necklace('i')
        enc = self.turn('ally')
        with self.assertRaisesRegex(ValueError, 'Only the wearer carrying'):
            hurl_bead(self.core, state, enc, 'ally', key, attempt_id='w1', dice='3d6',
                      confirmed_action='standard')
        # An unconfirmed action is refused.
        enc = self.turn()
        with self.assertRaisesRegex(ValueError, 'Confirm the action'):
            hurl_bead(self.core, state, enc, 'hero', key, attempt_id='w2', dice='3d6',
                      confirmed_action='whenever')

    def test_chain_hazard_detonates_all_remaining(self):
        state, key = self.necklace('iii')
        enc = self.turn()
        inventory, _, _ = hurl_bead(self.core, state, enc, 'hero', key, attempt_id='h1',
                                    dice='3d6', confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'Confirm the necklace failed'):
            detonate_remaining_beads(self.core, inventory, enc, 'hero', key, attempt_id='h2',
                                     chain_save_failed=False)
        inventory, _, receipt = detonate_remaining_beads(self.core, inventory, enc, 'hero', key,
                                                         attempt_id='h2', chain_save_failed=True)
        self.assertEqual(receipt['status'], 'detonated-simultaneously')
        self.assertEqual(receipt['detonated'], {'7d6': 1, '5d6': 2, '3d6': 3})
        self.assertEqual(receipt['chainSave'], dict(bonus=7, failed=True))
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['beadsByDice'],
                         {'7d6': 0, '5d6': 0, '3d6': 0})
        with self.assertRaisesRegex(ValueError, 'No beads remain'):
            detonate_remaining_beads(self.core, inventory, enc, 'hero', key, attempt_id='h3',
                                     chain_save_failed=True)

    def test_attempt_ids_are_idempotent(self):
        state, key = self.necklace('i')
        enc = self.turn()
        inventory, _, _ = hurl_bead(self.core, state, enc, 'hero', key, attempt_id='x1',
                                    dice='3d6', confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            hurl_bead(self.core, inventory, enc, 'hero', key, attempt_id='x1', dice='3d6',
                      confirmed_action='standard')


if __name__ == '__main__':
    unittest.main()
