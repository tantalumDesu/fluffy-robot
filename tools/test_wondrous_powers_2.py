"""Wondrous powers slice two — the single-entry tail — vs WONDROUS ITEMS.txt.

Eleven items type through the timed-power transaction (at-will levitation,
a pooled spider-climb budget), command-word payloads (teleportation
triples, plane shift's mishap table, the purge lantern, the alarm stone,
the wind fan's tear risk), and immunity grants (the two periapts). Items
without a transcribed cadence or cap, and mount footwear without a hooves
slot, stay reference-only with recorded reasons. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.magic_item_use import active_wondrous_effects, use_wondrous_timed_power

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('boots-of-levitation', 'slippers-of-spider-climbing',
         'cape-of-the-mountebank', 'boots-of-teleportation',
         'helm-of-teleportation', 'amulet-of-the-planes',
         'lantern-of-revealing', 'stone-of-alarm', 'wind-fan',
         'periapt-of-health', 'periapt-of-proof-against-poison')
STAYS = ('hat-of-disguise', 'wings-of-flying', 'horseshoes-of-speed',
         'horseshoes-of-a-zephyr')


class WondrousTypingTest(unittest.TestCase):
    """Eleven type; the four no-cadence/no-slot items record stays."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)

    def test_the_recorded_stays(self):
        for slug in STAYS:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'reference-only', slug)
            self.assertIn('stayReason', item, slug)


class TimedPowerTest(unittest.TestCase):
    """At-will levitation and the pooled spider-climb budget."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])

    def boots(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId='feet'), key

    def turn(self):
        encounter, _ = start_next_turn(new_encounter(['hero']))
        return encounter

    def test_levitation_boots_activate_at_will(self):
        state, key = self.boots('boots-of-levitation')
        enc = self.turn()
        inventory, spent, effect, receipt = use_wondrous_timed_power(
            CORE, state, enc, 'hero', key, attempt_id='l1', duration=3, day_id=1,
            confirmed_action='standard')
        self.assertEqual((receipt['spellId'], receipt['duration']),
                         ('levitate', 3))
        # At will: a second activation on the same day passes untouched.
        use_wondrous_timed_power(CORE, inventory, enc, 'hero', key,
                                 attempt_id='l2', duration=1, day_id=1,
                                 confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'at most'):
            use_wondrous_timed_power(CORE, inventory, enc, 'hero', key,
                                     attempt_id='l3', duration=4, day_id=1,
                                     confirmed_action='standard')

    def test_slippers_pool_ten_minutes_per_day(self):
        state, key = self.boots('slippers-of-spider-climbing')
        enc = self.turn()
        inventory, _, effect, receipt = use_wondrous_timed_power(
            CORE, state, enc, 'hero', key, attempt_id='s1', duration=6, day_id=1,
            confirmed_action='free')
        self.assertEqual((receipt['spellId'], receipt['usage']),
                         ('spider-climb', dict(dayId=1, consumed=6, uses=1)))
        pairs = active_wondrous_effects(CORE, [effect], 'hero', dict(gameSeconds=0))
        climb = [e for e, _ in pairs if e['operation'] == 'climb-movement']
        self.assertTrue(climb and climb[0]['climbSpeedFt'] == 20)
        # The remaining four minutes are still pooled.
        inventory, _, _, receipt = use_wondrous_timed_power(
            CORE, inventory, enc, 'hero', key, attempt_id='s2', duration=4,
            day_id=1, confirmed_action='free')
        self.assertEqual(receipt['usage']['consumed'], 10)
        with self.assertRaisesRegex(ValueError, 'daily budget'):
            use_wondrous_timed_power(CORE, inventory, enc, 'hero', key,
                                     attempt_id='s3', duration=1, day_id=1,
                                     confirmed_action='free')


class PayloadPowerTest(unittest.TestCase):
    """Command-word payloads activate; world effects resolve caller-side."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])

    def carried(self, slug, slot=None):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        if slot:
            state = equip_item(CORE, state, 'hero', key, slotId=slot)
        return state, key

    def turn(self):
        encounter, _ = start_next_turn(new_encounter(['hero']))
        return encounter

    def test_cape_of_the_mountebank_once_per_day(self):
        state, key = self.carried('cape-of-the-mountebank', slot='shoulders')
        inventory, spent, receipt = speak_command_word(
            CORE, state, self.turn(), 'hero', key, attempt_id='dd1',
            power_id='dimension-door', caller_action='standard',
            caller_provokes=False, daily_limit=1, day_id=1)
        self.assertEqual(receipt['usage']['usesRemaining'], 0)
        cape = ITEMS['magic:wondrous:cape-of-the-mountebank']
        payload = cape['commandWordPowers'][0]['payload']
        self.assertEqual((payload['comparableTo'], payload['smokeCloud']),
                         ('dimension-door', True))

    def test_boots_and_helm_each_teleport_three_times(self):
        for slug, slot in (('boots-of-teleportation', 'feet'),
                           ('helm-of-teleportation', 'head')):
            state, key = self.carried(slug, slot=slot)
            inventory, _, receipt = speak_command_word(
                CORE, state, self.turn(), 'hero', key, attempt_id='tp1-' + slug,
                power_id='teleport', caller_action='standard',
                caller_provokes=False, daily_limit=3, day_id=1)
            self.assertEqual(receipt['usage']['usesRemaining'], 2, slug)

    def test_amulet_of_the_planes_records_the_mishap(self):
        state, key = self.carried('amulet-of-the-planes', slot='throat')
        inventory, _, receipt = speak_command_word(
            CORE, state, self.turn(), 'hero', key, attempt_id='ps1',
            power_id='plane-shift', caller_action='standard',
            caller_provokes=False)
        amulet = ITEMS['magic:wondrous:amulet-of-the-planes']
        payload = amulet['commandWordPowers'][0]['payload']
        self.assertEqual(payload['activationCheck'], dict(ability='int', dc=15))
        self.assertEqual(payload['onFailure']['randomLocationOnIntendedPlane'],
                         '01–60')

    def test_lantern_and_wind_fan_activate_carried(self):
        state, key = self.carried('lantern-of-revealing')
        on, _, receipt = speak_command_word(
            CORE, state, self.turn(), 'hero', key, attempt_id='lit1',
            power_id='lit', caller_action='standard', caller_provokes=False,
            toggle=True)
        self.assertTrue(on['itemsByInstanceId'][key]['state']
                        ['commandWordPowersById']['lit']['active'])
        state, key = self.carried('wind-fan')
        inventory, _, receipt = speak_command_word(
            CORE, state, self.turn(), 'hero', key, attempt_id='g1',
            power_id='gust', caller_action='standard', caller_provokes=False,
            daily_limit=1, day_id=1)
        payload = ITEMS['magic:wondrous:wind-fan']['commandWordPowers'][0]['payload']
        self.assertEqual(payload['riskProfile']
                         ['extraUseTearChancePercentPerUse'], 20)


class PeriaptGrantTest(unittest.TestCase):
    """The immunity pair applies while worn on the throat."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)

    def worn(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId='throat'), key

    def test_the_grants_carry_the_transcribed_tags(self):
        health = ITEMS['magic:wondrous:periapt-of-health']['itemGrants'][0]['modifier']
        self.assertEqual((health['operation'], health['effectTag'],
                          health['includesSupernatural']),
                         ('immunity', 'disease', True))
        poison = ITEMS['magic:wondrous:periapt-of-proof-against-poison']
        grant = poison['itemGrants'][0]['modifier']
        self.assertEqual((grant['effectTag']), 'poison')
        self.assertIn('run their course', grant['note'])

    def test_wearing_the_periapt_derives_a_sheet(self):
        state, key = self.worn('periapt-of-health')
        sheet = derive_sheet(CORE, self.history, 'human', self.scores,
                             inventory_state=state, actor_id='hero')
        self.assertTrue(sheet['saves'])


if __name__ == '__main__':
    unittest.main()
