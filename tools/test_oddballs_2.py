"""The slice-6 oddballs — wearables, lenses, and small instruments.

The monk's belt, archery bracers, darkskull, hand of glory, ring gates,
and druid's vestment carry passive/profile records applied by the caller;
the cloak of etherealness toggles on a 10-minutes-per-day pool; the eyes
gaze (doom's extra fear rides the rolling seven-day window); the lyre's
two songs and the mask's fly-out strike ride the pools with their gates.
Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def hold(slug):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
    return inventory, key


def sound(slug, power_id, attempt_id='try-1', seconds=9000, **overrides):
    inventory, key = hold(slug)
    encounter = clock(seconds)
    facts = dict(caller_action='standard', caller_provokes=False)
    facts.update(overrides)
    return speak_command_word(CORE, inventory, encounter, 'hero', key,
                              attempt_id=attempt_id, power_id=power_id, **facts), key


class PassiveWearablesTest(unittest.TestCase):
    """The six wearables carry caller-applied passive records."""

    def test_the_typed_set(self):
        for slug in ('belt-monk-s', 'bracers-of-archery-greater',
                     'bracers-of-archery-lesser', 'darkskull', 'vestment-druid-s'):
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            effect, = item['passiveEffects']

    def test_the_monk_belt_equivalence(self):
        effect, = ITEMS['magic:wondrous:belt-monk-s']['passiveEffects']
        self.assertEqual(effect['monkLevelEquivalence'], 5)
        self.assertIn('5th-level monk', effect['nonMonkText'])
        self.assertEqual(effect['stunningFist'], dict(extraPerDay=1,
                                                      requiresFeat='Stunning Fist'))
        self.assertIn('monk AC/unarmed-damage tables', effect['appliedBy'])

    def test_the_archery_bracers_split_proficiency_and_competence(self):
        greater, = ITEMS['magic:wondrous:bracers-of-archery-greater']['passiveEffects']
        self.assertEqual(greater['bowProficiency']['ifAlreadyProficient'],
                         dict(attackBonus=2, damageBonus=1, kind='competence'))
        self.assertIn('not including crossbows', greater['bowProficiency']['grant'])
        lesser, = ITEMS['magic:wondrous:bracers-of-archery-lesser']['passiveEffects']
        self.assertEqual(lesser['bowProficiency']['ifAlreadyProficient'],
                         dict(attackBonus=1, damageBonus=0, kind='competence'))
        self.assertTrue(lesser['requiresBothBracers'])

    def test_the_darkskull_unhallow_emanation(self):
        effect, = ITEMS['magic:wondrous:darkskull']['passiveEffects']
        self.assertEqual((effect['asSpell'], effect['noFixedSpellEffect']),
                         ('unhallow', True))
        self.assertIn('caller-side', effect['worldResolution'])

    def test_the_vestment_adds_a_wild_shape_use(self):
        effect, = ITEMS['magic:wondrous:vestment-druid-s']['passiveEffects']
        self.assertEqual(effect['extraWildShapeUsesPerDay'], 1)
        self.assertIn('wild shape engine', effect['appliedBy'])


class ProfileOddballsTest(unittest.TestCase):
    """The hand of glory and the ring gates carry their profiles."""

    def test_the_hand_of_glory_ring_extension(self):
        profile = ITEMS['magic:wondrous:hand-of-glory']['handOfGloryProfile']
        self.assertEqual(profile['ringSlots'], 1)
        self.assertIn('does not count against her two-ring limit',
                      profile['ringLimitText'])
        self.assertIn('necklace space', profile['occupiedSlot'])

    def test_the_ring_gates_pair(self):
        profile = ITEMS['magic:wondrous:ring-gates']['ringGateProfile']
        self.assertTrue(profile['pair'])
        self.assertEqual(profile['requires'],
                         dict(samePlane=True, withinMiles=100))
        self.assertEqual(profile['transfer']['poundsPerDay'], 100)
        self.assertEqual(profile['passage']['small'],
                         dict(skill='Escape Artist', dc=13))
        self.assertEqual(profile['passage']['passFreely'],
                         ['Tiny', 'Diminutive', 'Fine'])
        self.assertIn('cast a spell through', profile['allows'])


class LensesAndInstrumentsTest(unittest.TestCase):
    """The eyes, cloak, lyre, and mask ride the pooled activations."""

    def test_the_charming_gaze_and_its_single_lens_dc(self):
        row = ITEMS['magic:wondrous:eyes-of-charming']['commandWordPowers'][0]
        self.assertEqual((row['payload']['asSpell'], row['payload']['targetsPerRound']),
                         ('charm-person', 1))
        self.assertEqual(row['payload']['save'], dict(kind='Will', dc=16,
                                                      mode='negates'))
        self.assertEqual(row['payload']['singleLens'], dict(dc=10))

    def test_the_doom_gaze_fear_window_and_deathwatch(self):
        rows = ITEMS['magic:wondrous:eyes-of-doom']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows], ['doom-gaze', 'fear-gaze'])
        self.assertEqual(rows[0]['action'], 'standard')
        self.assertIn('those merely looking at the wearer are not affected',
                      rows[0]['payload']['gazeExcept'])
        self.assertEqual(rows[1]['payload']['save'],
                         dict(kind='Will', dc=16, mode='partial'))
        self.assertEqual(rows[1]['payload']['window']['days'], 7)
        effect, = ITEMS['magic:wondrous:eyes-of-doom']['passiveEffects']
        self.assertEqual((effect['asSpell'], effect['continual']),
                         ('deathwatch', True))
        self.assertEqual(effect['requires'], 'both lenses')

    def test_the_petrification_pool_is_ten_rounds(self):
        row = ITEMS['magic:wondrous:eyes-of-petrification']['commandWordPowers'][0]
        self.assertEqual(row['dailyLimit'], 10)
        self.assertEqual(row['payload']['save'], dict(kind='Fortitude', dc=19,
                                                      mode='negates'))
        (inventory, spent, receipt), key = sound('eyes-of-petrification',
                                                 'petrification-gaze',
                                                 daily_limit=10, day_id=0)
        self.assertEqual(receipt['usage']['usesRemaining'], 9)

    def test_the_cloak_toggles_on_the_ten_minute_pool(self):
        (inventory, spent, receipt), key = sound('cloak-of-etherealness',
                                                 'go-ethereal', toggle=True,
                                                 daily_limit=10, day_id=0)
        self.assertTrue(receipt['active'])
        row = ITEMS['magic:wondrous:cloak-of-etherealness']['commandWordPowers'][0]
        self.assertEqual((row['payload']['asSpell'], row['dailyLimit'], row['togglePower']),
                         ('ethereal-jaunt', 10, True))
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9006), 'hero', key,
            attempt_id='try-2', power_id='go-ethereal',
            caller_action='standard', caller_provokes=False, toggle=False,
            daily_limit=10, day_id=0)
        self.assertFalse(receipt['active'])

    def test_the_lyre_songs_split_protection_and_construction(self):
        rows = ITEMS['magic:wondrous:lyre-of-building']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows],
                         ['protection-song', 'construction-strum'])
        self.assertEqual(rows[0]['dailyLimit'], 1)
        self.assertEqual(rows[0]['payload']['radiusFt'], 300)
        self.assertIn('disintegrate', rows[0]['payload']['includes'][1])
        check = rows[1]['payload']['performCheck']
        self.assertEqual((check['skill'], check['dc']),
                         ('Perform (string instruments)', 18))
        self.assertIn('until a week has passed', rows[1]['payload']['failure'])
        (inventory, spent, receipt), key = sound('lyre-of-building',
                                                 'protection-song', daily_limit=1,
                                                 day_id=0)
        self.assertEqual(receipt['usage']['uses'], 1)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9006), 'hero', key,
                               attempt_id='lyre-2', power_id='protection-song',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=1, day_id=0)

    def test_the_mask_ride_the_daily_pool_with_its_gates(self):
        row = ITEMS['magic:wondrous:mask-of-the-skull']['commandWordPowers'][0]
        self.assertEqual(row['dailyLimit'], 1)
        payload = row['payload']
        self.assertIn('at least 1 hour', payload['requires'])
        self.assertEqual(payload['save'], dict(kind='Fortitude', dc=20,
                                               mode='be struck dead, as if affected '
                                                    'by a finger of death spell'))
        self.assertEqual(payload['savedEffect']['damage'], '3d6+13')
        self.assertEqual(payload['maskBody'], dict(armorClass=16, hitPoints=10,
                                                   hardness=6))
        (inventory, spent, receipt), key = sound('mask-of-the-skull',
                                                 'fly-out-attack', daily_limit=1,
                                                 day_id=0)
        self.assertEqual(receipt['usage']['uses'], 1)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9006), 'hero', key,
                               attempt_id='mask-2', power_id='fly-out-attack',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=1, day_id=0)

    def test_the_wondrous_family_still_confirms_the_item_prose_action(self):
        inventory, key = hold('cloak-of-etherealness')
        with self.assertRaisesRegex(ValueError, 'confirm-action-from-the-item-prose'):
            speak_command_word(CORE, inventory, clock(), 'hero', key,
                               attempt_id='try-1', power_id='go-ethereal')


if __name__ == '__main__':
    unittest.main()
