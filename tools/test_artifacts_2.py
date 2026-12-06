"""The new artifact machines: the philosopher's stone and the Moaning Diamond.

The philosopher's stone machine owns the opened state and the 24-hour
potency window (break DC 20 confirmed caller-side), the two transmutations
(iron to silver up to 5,000 pounds, lead to gold up to 1,000 pounds,
arcane spellcaster only, within the window), and the oil of life (the
quicksilver mixed with a cure potion, acting as true resurrection for any
dead body it is sprinkled upon). The Moaning Diamond machine owns the
three-per-day stone-shape pool (5,000 cubic feet, caller-side), the
single summon slot for the elder earth elemental with maximum hit points,
and the 24-hour refractory window after it is slain. The dice and the
world effects stay caller-side; nothing is invented. Canon: INTELLIGENT &
ARTIFACTS.txt.
"""
import unittest

from tools.artifact_machines import project_searing_light, use_shadowstaff_power
from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.moaning_diamond import record_elemental_slain, reshape_stone, \
    summon_elemental
from tools.philosophers_stone import break_open, harvest_oil_of_life, transmute

CORE = load_core()


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def held(item_id, **state):
    ledger, key = add_item(CORE, new_inventory(), item_id,
                           dict(kind='carrier', actorId='hero'), owner_id='hero',
                           item_state=state or None)
    return ledger, key


class PhilosophersStoneTest(unittest.TestCase):
    """The cavity, the transmutations, and the oil of life."""

    def test_the_profile(self):
        profile = CORE['inventory']['artifactsById']['philosophers-stone']['profile']
        self.assertEqual(profile['open']['breakDc'], 20)
        self.assertEqual(profile['open']['ironToSilverPounds'], 5000)
        self.assertEqual(profile['open']['leadToGoldPounds'], 1000)
        self.assertIn('true resurrection', profile['oilOfLife']['actsAs'])

    def open_stone(self, seconds=9000):
        ledger, key = held('artifact:philosophers-stone')
        ledger, receipt = break_open(CORE, ledger, key, attempt_id='open-1',
                                     break_succeeded=True, now_seconds=seconds)
        return ledger, key, receipt

    def test_break_open_and_the_potency_window(self):
        ledger, key, receipt = self.open_stone()
        self.assertEqual(receipt['breakDc'], 20)
        self.assertEqual(receipt['potency']['hours'], 24)
        self.assertEqual(receipt['potencyEndsSeconds'], 9000 + 24 * 3600)
        with self.assertRaisesRegex(ValueError, 'already broken open'):
            break_open(CORE, ledger, key, attempt_id='open-2',
                       break_succeeded=True, now_seconds=9006)
        ledger2, key2 = held('artifact:philosophers-stone')
        with self.assertRaisesRegex(ValueError, 'only a success'):
            break_open(CORE, ledger2, key2, attempt_id='open-1',
                       break_succeeded=False, now_seconds=9000)

    def test_the_transmutations(self):
        ledger, key, _ = self.open_stone()
        ledger, receipt = transmute(CORE, ledger, key, attempt_id='t-1',
                                    kind='ironToSilver', pounds=5000,
                                    caster_is_arcane=True, now_seconds=9100)
        self.assertEqual((receipt['transmutation'], receipt['limitPounds']),
                         ('ironToSilver', 5000))
        ledger, receipt = transmute(CORE, ledger, key, attempt_id='t-2',
                                    kind='leadToGold', pounds=1000,
                                    caster_is_arcane=True, now_seconds=9200)
        self.assertEqual(receipt['pounds'], 1000)
        with self.assertRaisesRegex(ValueError, 'arcane spellcaster'):
            transmute(CORE, ledger, key, attempt_id='t-3', kind='leadToGold',
                      pounds=10, caster_is_arcane=False, now_seconds=9300)
        with self.assertRaisesRegex(ValueError, 'up to 5000 pounds'):
            transmute(CORE, ledger, key, attempt_id='t-3', kind='ironToSilver',
                      pounds=5001, caster_is_arcane=True, now_seconds=9300)
        with self.assertRaisesRegex(ValueError, 'lost its potency'):
            transmute(CORE, ledger, key, attempt_id='t-4', kind='leadToGold',
                      pounds=5, caster_is_arcane=True,
                      now_seconds=9000 + 24 * 3600 + 1)

    def test_the_oil_of_life(self):
        ledger, key, _ = self.open_stone()
        ledger, receipt = harvest_oil_of_life(CORE, ledger, key, attempt_id='o-1',
                                              now_seconds=9100)
        self.assertIn('true resurrection', receipt['actsAs'])
        self.assertEqual(receipt['status'], 'oil-of-life')
        with self.assertRaisesRegex(ValueError, 'Break the stone open first'):
            ledger2, key2 = held('artifact:philosophers-stone')
            harvest_oil_of_life(CORE, ledger2, key2, attempt_id='o-1',
                                now_seconds=9100)


class MoaningDiamondTest(unittest.TestCase):
    """The stone-shape pool, the summon slot, and the refractory window."""

    def test_the_profile(self):
        profile = CORE['inventory']['artifactsById']['moaning-diamond']['profile']
        self.assertEqual(profile['stoneShape']['timesPerDay'], 3)
        self.assertEqual(profile['stoneShape']['affects'],
                         '5,000 cubic feet of earth and stone')
        self.assertEqual(profile['summon']['creature'], 'elder earth elemental')
        self.assertTrue(profile['summon']['maximumHitPoints'])
        self.assertEqual(profile['summon']['refractoryHoursAfterSlain'], 24)

    def test_the_daily_reshape_pool(self):
        ledger, key = held('artifact:moaning-diamond')
        for i, attempt in enumerate(('r1', 'r2', 'r3')):
            ledger, spent, receipt = reshape_stone(CORE, ledger, clock(9000 + i * 6),
                                                   'hero', key, attempt_id=attempt,
                                                   day_id=0)
            self.assertEqual(receipt['usesToday'], i + 1)
        with self.assertRaisesRegex(ValueError, 'spent today'):
            reshape_stone(CORE, ledger, clock(9018), 'hero', key, attempt_id='r4',
                          day_id=0)
        ledger, spent, receipt = reshape_stone(CORE, ledger, clock(90000), 'hero',
                                               key, attempt_id='r4', day_id=1)
        self.assertEqual(receipt['usesToday'], 1)
        self.assertEqual(receipt['asSpell'], 'stone shape')

    def test_the_single_summon_slot_and_refractory(self):
        ledger, key = held('artifact:moaning-diamond')
        ledger, spent, receipt = summon_elemental(CORE, ledger, clock(), 'hero', key,
                                                  attempt_id='s-1', now_seconds=9000)
        self.assertEqual(receipt['creature'], 'elder earth elemental')
        self.assertTrue(receipt['maximumHitPoints'])
        with self.assertRaisesRegex(ValueError, 'Only one such elemental'):
            summon_elemental(CORE, ledger, clock(9006), 'hero', key,
                             attempt_id='s-2', now_seconds=9006)
        ledger, receipt = record_elemental_slain(CORE, ledger, key,
                                                 attempt_id='slain-1',
                                                 now_seconds=9100)
        self.assertEqual(receipt['refractoryHours'], 24)
        with self.assertRaisesRegex(ValueError, '24 hours'):
            summon_elemental(CORE, ledger, clock(9200), 'hero', key,
                             attempt_id='s-3', now_seconds=9200)
        ledger, spent, receipt = summon_elemental(CORE, ledger,
                                                  clock(9100 + 24 * 3600), 'hero',
                                                  key, attempt_id='s-4',
                                                  now_seconds=9100 + 24 * 3600)
        self.assertEqual(receipt['status'], 'summoned')
        ledger2, key2 = held('artifact:moaning-diamond')
        with self.assertRaisesRegex(ValueError, 'No elemental is summoned'):
            record_elemental_slain(CORE, ledger2, key2, attempt_id='slain-2',
                                   now_seconds=9100 + 24 * 3600 + 6)


class MaceAndShadowstaffMachineTest(unittest.TestCase):
    """The at-will searing light and the Shadowstaff's pooled powers."""

    def test_the_searing_light_at_will(self):
        ledger, key = held('artifact:saints-mace')
        ledger, receipt = project_searing_light(CORE, ledger, clock(), 'hero', key,
                                                attempt_id='sl-1')
        self.assertTrue(receipt['atWill'])
        self.assertEqual(receipt['casterLevel'], 20)
        ledger, receipt = project_searing_light(CORE, ledger, clock(9006), 'hero',
                                                key, attempt_id='sl-2')
        self.assertEqual(receipt['status'], 'projected')

    def test_the_shadow_daily_pools(self):
        ledger, key = held('artifact:shadowstaff')
        for i, attempt in enumerate(('f1', 'f2', 'f3')):
            ledger, receipt = use_shadowstaff_power(CORE, ledger, clock(9000 + i * 6),
                                                    'hero', key, attempt_id=attempt,
                                                    power_id='Shadow Form', day_id=0)
            self.assertEqual(receipt['status'], 'invoked')
        with self.assertRaisesRegex(ValueError, 'spent today'):
            use_shadowstaff_power(CORE, ledger, clock(9018), 'hero', key,
                                  attempt_id='f4', power_id='Shadow Form', day_id=0)
        ledger, receipt = use_shadowstaff_power(CORE, ledger, clock(90000), 'hero',
                                                key, attempt_id='f4',
                                                power_id='Shadow Form', day_id=1)
        self.assertEqual(receipt['powerText'],
                         CORE['inventory']['artifactsById']['shadowstaff'][
                             'profile']['powers']['Shadow Form']['text'])

    def test_the_nightshade_monthly_window(self):
        ledger, key = held('artifact:shadowstaff')
        ledger, receipt = use_shadowstaff_power(CORE, ledger, clock(9000), 'hero',
                                                key, attempt_id='n-1',
                                                power_id='Summon Nightshade',
                                                day_id=0, now_seconds=9000)
        self.assertTrue(receipt['oncePerMonth'])
        self.assertIn('nightcrawler', receipt['powerText'])
        with self.assertRaisesRegex(ValueError, 'once per month'):
            use_shadowstaff_power(CORE, ledger, clock(9006), 'hero', key,
                                  attempt_id='n-2', power_id='Summon Nightshade',
                                  day_id=1, now_seconds=9006)
        month = 30 * 24 * 3600
        ledger, receipt = use_shadowstaff_power(CORE, ledger,
                                                clock(month + 9000), 'hero', key,
                                                attempt_id='n-3',
                                                power_id='Summon Nightshade',
                                                day_id=2, now_seconds=month + 9000)
        self.assertEqual(receipt['status'], 'invoked')
        with self.assertRaisesRegex(ValueError, 'four powers'):
            use_shadowstaff_power(CORE, ledger, clock(month + 9006), 'hero', key,
                                  attempt_id='n-4', power_id='Shadow Cloud',
                                  day_id=2, now_seconds=month + 9006)

    def test_the_shadow_bolt_pool(self):
        ledger, key = held('artifact:shadowstaff')
        ledger, receipt = use_shadowstaff_power(CORE, ledger, clock(), 'hero', key,
                                                attempt_id='b-1',
                                                power_id='Shadow Bolt', day_id=0)
        self.assertEqual((receipt['damage'], receipt['rangeFt']), ('10d6', 100))


if __name__ == '__main__':
    unittest.main()
