"""The summon machines — figurines, stone horses, bags of tricks — vs prose.

The transform machine owns the statue/creature state, rolling-window
budgets on the resolved ruling, per-use caps, the traveling goat's
cooldown, the lions' death lock, the owl's destruction counter, and the
bag's ten-draw weekly budget. Monthly windows run on the resolved month
convention (2026-12-06): fixed 30-day months, uses counted within the
current month, every use aging out at the boundary. The creature is world
state: receipts name it and the caller resolves it from
companions.creaturesById. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.item_summons import (animate_summon_item, bag_animal_gone, draw_from_bag,
                                revert_summon_item)

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
WEEK = 604800
MONTH = 2592000
TYPED = ('figurine-of-wondrous-power-bronze-griffon', 'figurine-of-wondrous-power-ebony-fly',
         'figurine-of-wondrous-power-golden-lions', 'figurine-of-wondrous-power-ivory-goats',
         'figurine-of-wondrous-power-obsidian-steed', 'figurine-of-wondrous-power-onyx-dog',
         'figurine-of-wondrous-power-serpentine-owl', 'figurine-of-wondrous-power-silver-raven',
         'stone-horse-courser', 'stone-horse-destrier', 'bag-of-tricks-gray',
         'bag-of-tricks-rust', 'bag-of-tricks-tan',
         'figurine-of-wondrous-power-marble-elephant')


def clock(seconds):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


class SummonTypingTest(unittest.TestCase):
    """Fourteen summon items type; every monthly window runs on the ruling."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertTrue(item.get('figurineProfile') or item.get('bagProfile'), slug)

    def test_creatures_resolve_in_the_registry(self):
        for slug in TYPED:
            profile = ITEMS['magic:wondrous:' + slug].get('figurineProfile') \
                or ITEMS['magic:wondrous:' + slug]['bagProfile']
            ids = [profile.get('creatureId')]
            for function in (profile.get('functionsById') or {}).values():
                ids.append(function.get('creatureId'))
            for row in profile.get('table') or []:
                ids.append(row['creatureId'])
            for cid in filter(None, ids):
                self.assertIn(cid, CORE['companions']['creaturesById'], f'{slug}: {cid}')

    def test_the_marble_elephant_types_with_a_monthly_window(self):
        item = ITEMS['magic:wondrous:figurine-of-wondrous-power-marble-elephant']
        self.assertEqual(item['resolution'], 'supported-workflow')
        self.assertEqual(item['figurineProfile'],
                         dict(kind='figurine', creatureId='elephant',
                              window=dict(uses=4, unit='month'), maxDurationHours=24))


class FigurineMachineTest(unittest.TestCase):
    """Animate, cap, window, revert, cooldown, death lock."""

    @classmethod
    def setUpClass(cls):
        cls.history = None

    def statuette(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def test_griffon_uses_two_per_rolling_week(self):
        state, key = self.statuette('figurine-of-wondrous-power-bronze-griffon')
        enc = clock(1000)
        inventory, spent, receipt = animate_summon_item(
            CORE, state, enc, 'hero', key, attempt_id='g1', confirmed_action='standard')
        self.assertEqual((receipt['creatureId'], receipt['durationSeconds'],
                          receipt['windowUsesRemaining']), ('griffon', 6 * 3600, 1))
        # Already active refuses.
        with self.assertRaisesRegex(ValueError, 'already active'):
            animate_summon_item(CORE, inventory, clock(2000), 'hero', key,
                                attempt_id='g3', confirmed_action='standard')
        # Revert, then over-cap refuses; the second weekly use passes.
        inventory, receipt = revert_summon_item(CORE, inventory, 'hero', key,
                                                attempt_id='g4', now_seconds=2000)
        with self.assertRaisesRegex(ValueError, 'at most 6 hours'):
            animate_summon_item(CORE, inventory, clock(2100), 'hero', key,
                                attempt_id='g2', duration_hours=7,
                                confirmed_action='standard')
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(2100), 'hero', key, attempt_id='g5',
            confirmed_action='standard')
        self.assertEqual(receipt['windowUsesRemaining'], 0)
        # Third use this week refuses; the window frees after seven days.
        inventory, receipt = revert_summon_item(CORE, inventory, 'hero', key,
                                                attempt_id='g6', now_seconds=3100)
        with self.assertRaisesRegex(ValueError, 'No uses remain'):
            animate_summon_item(CORE, inventory, clock(3000), 'hero', key,
                                attempt_id='g7', confirmed_action='standard')
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(1000 + WEEK), 'hero', key, attempt_id='g8',
            confirmed_action='standard')
        # Use 1 aged out of the window; use 2 (recorded at 2100) is still
        # inside it, so the refreshed budget is full again.
        self.assertEqual(receipt['windowUsesRemaining'], 0)

    def test_stale_active_summons_revert_at_expiry(self):
        state, key = self.statuette('figurine-of-wondrous-power-bronze-griffon')
        inventory, _, _ = animate_summon_item(
            CORE, state, clock(1000), 'hero', key, attempt_id='s1',
            confirmed_action='standard')
        # Six hours later the use has elapsed; the next animate sees the
        # stale state, reverts it, and spends the second weekly use.
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(1000 + 6 * 3600), 'hero', key, attempt_id='s2',
            confirmed_action='standard')
        self.assertEqual(receipt['windowUsesRemaining'], 0)

    def test_lion_death_locks_for_a_week(self):
        state, key = self.statuette('figurine-of-wondrous-power-golden-lions')
        inventory, _, receipt = animate_summon_item(
            CORE, state, clock(1000), 'hero', key, attempt_id='l1',
            confirmed_action='standard')
        self.assertEqual(receipt['creatureId'], 'lion')
        inventory, receipt = revert_summon_item(CORE, inventory, 'hero', key,
                                                attempt_id='l2', now_seconds=2000,
                                                slain=True)
        self.assertEqual(receipt['deathLockedUntil'], 2000 + WEEK)
        with self.assertRaisesRegex(ValueError, 'death lock'):
            animate_summon_item(CORE, inventory, clock(3000), 'hero', key,
                                attempt_id='l3', confirmed_action='standard')
        # A non-slain revert carries no lock; the daily use still gates.
        inventory2, _, _ = animate_summon_item(
            CORE, state, clock(1000), 'hero', key, attempt_id='l4',
            confirmed_action='standard')
        inventory2, receipt = revert_summon_item(CORE, inventory2, 'hero', key,
                                                 attempt_id='l5', now_seconds=1500)
        self.assertIsNone(receipt['deathLockedUntil'])
        # The daily window spent, the next use waits a day.
        with self.assertRaisesRegex(ValueError, 'No uses remain'):
            animate_summon_item(CORE, inventory2, clock(1600), 'hero', key,
                                attempt_id='l6', confirmed_action='standard')
        animate_summon_item(CORE, inventory2, clock(1000 + 86400), 'hero', key,
                            attempt_id='l7', confirmed_action='standard')

    def test_traveling_goat_pools_24_hours_and_cooldowns_a_day(self):
        state, key = self.statuette('figurine-of-wondrous-power-ivory-goats')
        inventory, _, receipt = animate_summon_item(
            CORE, state, clock(1000), 'hero', key, attempt_id='t1',
            confirmed_action='standard', function_id='goat-of-traveling',
            duration_hours=10)
        self.assertEqual(receipt['pooledSecondsRemaining'], 14 * 3600)
        # The pooled budget is 24 hours, not a week of seconds.
        # Revert: the transcribed one-day cooldown runs before reuse.
        inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                          attempt_id='t3', now_seconds=1100)
        with self.assertRaisesRegex(ValueError, 'cooldown'):
            animate_summon_item(CORE, inventory, clock(1200), 'hero', key,
                                attempt_id='t4', confirmed_action='standard',
                                function_id='goat-of-traveling')
        # After the cooldown, over the remaining pool refuses...
        with self.assertRaisesRegex(ValueError, 'Only 14 hours remain'):
            animate_summon_item(CORE, inventory, clock(1100 + 86400), 'hero', key,
                                attempt_id='t2', confirmed_action='standard',
                                function_id='goat-of-traveling', duration_hours=15)
        # ...and a 14-hour ride drains the pool exactly.
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(1100 + 86400), 'hero', key, attempt_id='t5',
            confirmed_action='standard', function_id='goat-of-traveling',
            duration_hours=14)
        self.assertEqual(receipt['pooledSecondsRemaining'], 0)

    def test_travail_animates_once_per_fixed_month(self):
        state, key = self.statuette('figurine-of-wondrous-power-ivory-goats')
        inventory, _, receipt = animate_summon_item(
            CORE, state, clock(1000), 'hero', key, attempt_id='m1',
            confirmed_action='standard', function_id='goat-of-travail')
        self.assertIsNone(receipt['creatureId'])
        self.assertIn('caller-side statistics', receipt['worldResolution'])
        self.assertEqual((receipt['windowUnit'], receipt['monthIndex'],
                          receipt['windowUsesRemaining']), ('month', 0, 0))
        inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                          attempt_id='m1r', now_seconds=2000)
        with self.assertRaisesRegex(ValueError, 'No uses remain'):
            animate_summon_item(CORE, inventory, clock(5000), 'hero', key,
                                attempt_id='m2', confirmed_action='standard',
                                function_id='goat-of-travail')
        # The next month boundary frees the single use; the 12-hour cap holds.
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(MONTH + 1000), 'hero', key, attempt_id='m3',
            confirmed_action='standard', function_id='goat-of-travail')
        self.assertEqual((receipt['monthIndex'], receipt['windowUsesRemaining']), (1, 0))
        inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                          attempt_id='m3r', now_seconds=MONTH + 2000)
        # A fresh month frees the window; the 12-hour cap still binds there.
        with self.assertRaisesRegex(ValueError, 'at most 12 hours'):
            animate_summon_item(CORE, inventory, clock(2 * MONTH + 3000), 'hero', key,
                                attempt_id='m4', confirmed_action='standard',
                                function_id='goat-of-travail', duration_hours=13)

    def test_the_marble_elephant_runs_four_per_month(self):
        state, key = self.statuette('figurine-of-wondrous-power-marble-elephant')
        inventory = state
        for i in range(4):
            inventory, _, receipt = animate_summon_item(
                CORE, inventory, clock(1000 + i * 100), 'hero', key,
                attempt_id=f'e{i}', confirmed_action='standard', duration_hours=1)
            self.assertEqual((receipt['creatureId'], receipt['monthIndex'],
                              receipt['windowUsesRemaining']), ('elephant', 0, 3 - i))
            inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                              attempt_id=f'er{i}',
                                              now_seconds=1000 + i * 100 + 60)
        with self.assertRaisesRegex(ValueError, 'No uses remain'):
            animate_summon_item(CORE, inventory, clock(5000), 'hero', key,
                                attempt_id='e5', confirmed_action='standard',
                                duration_hours=1)
        # The boundary frees all four uses: month = gameSeconds // 2,592,000.
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(MONTH + 10), 'hero', key, attempt_id='e6',
            confirmed_action='standard', duration_hours=1)
        self.assertEqual((receipt['monthIndex'], receipt['windowUsesRemaining']), (1, 3))

    def test_a_use_at_a_month_end_does_not_carry_across(self):
        state, key = self.statuette('figurine-of-wondrous-power-marble-elephant')
        inventory, _, receipt = animate_summon_item(
            CORE, state, clock(MONTH - 60), 'hero', key, attempt_id='b1',
            confirmed_action='standard', duration_hours=1)
        self.assertEqual(receipt['monthIndex'], 0)
        inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                          attempt_id='b1r', now_seconds=MONTH - 50)
        # One second past the boundary the old month's use is spent history.
        inventory, _, receipt = animate_summon_item(
            CORE, inventory, clock(MONTH), 'hero', key, attempt_id='b2',
            confirmed_action='standard', duration_hours=1)
        self.assertEqual((receipt['monthIndex'], receipt['windowUsesRemaining']), (1, 3))

    def test_monthly_uses_refuse_a_backwards_clock(self):
        state, key = self.statuette('figurine-of-wondrous-power-marble-elephant')
        inventory, _, _ = animate_summon_item(
            CORE, state, clock(MONTH * 2 + 500), 'hero', key, attempt_id='k1',
            confirmed_action='standard', duration_hours=1)
        inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                          attempt_id='k1r', now_seconds=MONTH * 2 + 600)
        with self.assertRaisesRegex(ValueError, 'clock cannot move backwards'):
            animate_summon_item(CORE, inventory, clock(MONTH + 500), 'hero', key,
                                attempt_id='k2', confirmed_action='standard',
                                duration_hours=1)

    def test_owl_loses_magic_after_three_giant_forms(self):
        state, key = self.statuette('figurine-of-wondrous-power-serpentine-owl')
        inventory = state
        for i in range(3):
            inventory, _, receipt = animate_summon_item(
                CORE, inventory, clock(1000 + i * 86400), 'hero', key,
                attempt_id=f'o{i}', confirmed_action='standard', form='giant-owl',
                duration_hours=1)
            inventory, _ = revert_summon_item(CORE, inventory, 'hero', key,
                                              attempt_id=f'o{i}r',
                                              now_seconds=1001 + i * 86400)
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['nonmagical'])
        with self.assertRaisesRegex(ValueError, 'lost all its magical properties'):
            animate_summon_item(CORE, inventory, clock(5000), 'hero', key,
                                attempt_id='o9', confirmed_action='standard')

    def test_possession_is_required(self):
        from copy import deepcopy
        state, key = self.statuette('figurine-of-wondrous-power-bronze-griffon')
        state = deepcopy(state)
        state['itemsByInstanceId'][key]['location'] = dict(kind='world')
        with self.assertRaisesRegex(ValueError, 'possession'):
            animate_summon_item(CORE, state, clock(1000), 'hero', key,
                                attempt_id='p1', confirmed_action='standard')

    def test_obsidian_steed_and_the_onyx_dog_carry_prose_payloads(self):
        steed = ITEMS['magic:wondrous:figurine-of-wondrous-power-obsidian-steed']
        profile = steed['figurineProfile']
        self.assertEqual(profile['atWillPowers'],
                         ['overland flight', 'plane shift', 'ethereal jaunt'])
        self.assertEqual(profile['goodRiderMishap']['chancePercentPerUse'], 10)
        dog = ITEMS['magic:wondrous:figurine-of-wondrous-power-onyx-dog']['figurineProfile']
        self.assertEqual(dog['creatureFacts']['intelligence'], 8)
        self.assertTrue(dog['creatureFacts']['seesInvisibility'])


class BagOfTricksTest(unittest.TestCase):
    """One animal at a time, ten draws per rolling week."""

    def bag(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def test_draw_drains_the_weekly_ten(self):
        state, key = self.bag('bag-of-tricks-tan')
        inventory = state
        for i in range(10):
            inventory, spent, receipt = draw_from_bag(
                CORE, inventory, clock(1000 + i * 3600), 'hero', key,
                attempt_id=f'd{i}', confirmed_action='standard')
            self.assertEqual(receipt['durationSeconds'], 600)
            self.assertEqual(receipt['drawsRemaining'], 9 - i)
            # Only one animal at a time.
            with self.assertRaisesRegex(ValueError, 'Only one drawn animal'):
                draw_from_bag(CORE, inventory, clock(1001 + i * 3600), 'hero', key,
                              attempt_id=f'd{i}b', confirmed_action='standard')
            inventory, _ = bag_animal_gone(CORE, inventory, key,
                                           now_seconds=1002 + i * 3600)
        with self.assertRaisesRegex(ValueError, 'ten-animal budget'):
            draw_from_bag(CORE, inventory, clock(1000 + 9 * 3600 + 60), 'hero', key,
                          attempt_id='d11', confirmed_action='standard')
        # The rolling window frees the first draw exactly seven days on;
        # nine live uses remain, so the budget is full again immediately.
        inventory, _, receipt = draw_from_bag(
            CORE, inventory, clock(1000 + WEEK), 'hero', key, attempt_id='d12',
            confirmed_action='standard')
        self.assertEqual(receipt['drawsRemaining'], 0)

    def test_the_tables_transcribe(self):
        tan = ITEMS['magic:wondrous:bag-of-tricks-tan']['bagProfile']['table']
        self.assertEqual(tan[0], dict(min=1, max=30, creatureId='bear-brown'))
        self.assertEqual(tan[-1], dict(min=91, max=100, creatureId='rhinoceros'))
        gray = ITEMS['magic:wondrous:bag-of-tricks-gray']['bagProfile']['table']
        self.assertEqual([r['creatureId'] for r in gray],
                         ['bat', 'rat', 'cat', 'weasel', 'badger'])

    def test_stone_horses_have_no_revert_cycle(self):
        for slug, creature in (('stone-horse-courser', 'horse-heavy'),
                               ('stone-horse-destrier', 'warhorse-heavy')):
            profile = ITEMS['magic:wondrous:' + slug]['figurineProfile']
            self.assertTrue(profile['noRevertCycle'])
            self.assertEqual(profile['creatureId'], creature)
            self.assertEqual(profile['repair']['gemFeeding']['gpPerPoint'], 50)


if __name__ == '__main__':
    unittest.main()
