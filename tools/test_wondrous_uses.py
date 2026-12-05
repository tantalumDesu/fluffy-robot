import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, inventory_for, new_inventory
from tools.magic_item_use import detach_patch, strike_chime
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class ChimeOfOpeningTest(unittest.TestCase):
    """Ten soundings per brand-new chime; one locking form each."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def chime(self):
        return add_item(self.core, new_inventory(), 'magic:wondrous:chime-of-opening',
                        dict(kind='carrier', actorId='hero'), owner_id='hero')

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_ten_uses_spend_down(self):
        state, key = self.chime()
        enc = self.turn()
        for expected in (9, 8, 7, 6, 5, 4, 3, 2, 1, 0):
            inventory, spent, receipt = strike_chime(self.core, state, enc, 'hero', key,
                                                     attempt_id=f's{expected}',
                                                     confirmed_action='standard')
            self.assertEqual(receipt['usesRemaining'], expected)
            state = inventory
        with self.assertRaisesRegex(ValueError, 'cracked'):
            strike_chime(self.core, state, enc, 'hero', key, attempt_id='s99',
                         confirmed_action='standard')

    def test_receipt_carries_the_transcribed_facts(self):
        state, key = self.chime()
        enc = self.turn()
        inventory, _, receipt = strike_chime(self.core, state, enc, 'hero', key, attempt_id='f1',
                                             confirmed_action='standard')
        facts = receipt['facts']
        self.assertTrue(facts['oneLockFormPerSounding'])
        self.assertEqual(facts['effectLandsIn'], dict(unit='round', amount=1))
        self.assertTrue(facts['targetMustBeVisible'])
        self.assertTrue(facts['silenceNegates'])
        self.assertEqual(facts['dispels'], ['hold-portal', 'arcane-lock-caster-below-15th'])
        self.assertEqual(facts['openingResolution'], 'caller-adjudicated')

    def test_must_be_carried_and_idempotent(self):
        state, key = self.chime()
        enc = self.turn('ally')
        with self.assertRaisesRegex(ValueError, 'must be carried'):
            strike_chime(self.core, state, enc, 'ally', key, attempt_id='c1',
                         confirmed_action='standard')
        enc = self.turn()
        inventory, _, _ = strike_chime(self.core, state, enc, 'hero', key, attempt_id='c2',
                                       confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            strike_chime(self.core, inventory, enc, 'hero', key, attempt_id='c2',
                         confirmed_action='standard')


class RobeOfUsefulItemsTest(unittest.TestCase):
    """Standard patches detach into real catalog items; one per round."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def robe(self):
        return add_item(self.core, new_inventory(), 'magic:wondrous:robe-of-useful-items',
                        dict(kind='carrier', actorId='hero'), owner_id='hero')

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_twelve_standard_patches_in_profile(self):
        profile = self.core['inventory']['itemsById']['magic:wondrous:robe-of-useful-items']['patchProfile']
        counts = {p['patchId']: p['count'] for p in profile['standardPatches']}
        self.assertEqual(counts, dict(dagger=2, **{'bullseye-lantern': 2, 'mirror': 2, 'pole': 2,
                                                   'hempen-rope': 2, 'sack': 2}))
        mirror = next(p for p in profile['standardPatches'] if p['patchId'] == 'mirror')
        self.assertEqual(mirror['resolution'], 'caller-adjudicated')
        self.assertIsNone(mirror['itemId'])

    def test_detaching_spawns_the_item(self):
        state, key = self.robe()
        enc = self.turn()
        inventory, spent, receipt = detach_patch(self.core, state, enc, 'hero', key, attempt_id='p1',
                                                 patch_index=0)
        self.assertEqual(receipt['patchId'], 'dagger')
        self.assertEqual(receipt['patchesRemaining'], 11)
        spawned = inventory['itemsByInstanceId'][receipt['spawnedItemInstanceId']]
        self.assertEqual(spawned['itemId'], 'weapon:dagger')
        self.assertEqual(spawned['currentOwnerId'], 'hero')
        self.assertIn(receipt['spawnedItemInstanceId'],
                      inventory_for(self.core, inventory, 'hero')['carriedInstanceIds'])
        # The detached patch is gone from the robe's remaining patches.
        remaining = [p['patchId'] for p in inventory['itemsByInstanceId'][key]['state']['patches']]
        self.assertEqual(remaining.count('dagger'), 1)

    def test_caller_adjudicated_patch_refuses(self):
        state, key = self.robe()
        enc = self.turn()
        # Index 4 is the mirror (dagger x2, lantern x2, then mirror).
        with self.assertRaisesRegex(ValueError, 'caller-side'):
            detach_patch(self.core, state, enc, 'hero', key, attempt_id='p2', patch_index=4)

    def test_only_the_wearer_detaches(self):
        state, key = self.robe()
        enc = self.turn('ally')
        with self.assertRaisesRegex(ValueError, 'Only the wearer carrying'):
            detach_patch(self.core, state, enc, 'ally', key, attempt_id='p3', patch_index=0)

    def test_patch_index_bounds(self):
        state, key = self.robe()
        enc = self.turn()
        with self.assertRaisesRegex(ValueError, 'valid patch index'):
            detach_patch(self.core, state, enc, 'hero', key, attempt_id='p4', patch_index=12)
        inventory, _, receipt = detach_patch(self.core, state, enc, 'hero', key, attempt_id='p5',
                                             patch_index=11)
        self.assertEqual(receipt['patchesRemaining'], 11)


if __name__ == '__main__':
    unittest.main()
