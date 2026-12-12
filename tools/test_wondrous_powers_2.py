"""Wondrous powers slice two — the single-entry tail — vs WONDROUS ITEMS.txt.

Eleven items type through the timed-power transaction (at-will levitation,
a pooled spider-climb budget), command-word payloads (teleportation
triples, plane shift's mishap table, the purge lantern, the alarm stone,
the wind fan's tear risk), and immunity grants (the two periapts). Items
without a transcribed cadence or cap, and mount footwear without a hooves
slot, stay reference-only with recorded reasons. Canon: WONDROUS ITEMS.txt.
"""
import json
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.derived_stats import sheet_inputs
from tools.magic_item_use import active_wondrous_effects, use_wondrous_timed_power

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('boots-of-levitation', 'slippers-of-spider-climbing',
         'cape-of-the-mountebank', 'boots-of-teleportation',
         'helm-of-teleportation', 'amulet-of-the-planes',
         'lantern-of-revealing', 'stone-of-alarm', 'wind-fan',
         'periapt-of-health', 'periapt-of-proof-against-poison',
         'wings-of-flying', 'hat-of-disguise')
STAYS = ()


class WondrousTypingTest(unittest.TestCase):
    """Thirteen type; the two mount-footwear items record stays."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)

    def test_the_recorded_stays(self):
        # The no-cadence stays typed once the month/mount answers landed;
        # the family's only wondrous-powers stay is the 6x9 carpet's row.
        carpet = ITEMS['magic:wondrous:carpet-of-flying-6-ft-by-9-ft']
        self.assertEqual(carpet['resolution'], 'reference-only')
        self.assertIn('a known mistake for this edition', carpet['stayReason'])
        self.assertTrue(carpet['knownEditionMistake'])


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


class FlightAndGlamerTest(unittest.TestCase):
    """Wings of flying and the hat of disguise: at-will on the item's own CL cap."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def worn(self, slug, slot):
        state, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId=slot), key

    def activate(self, inventory, key, attempt_id, *, duration):
        encounter, _ = start_next_turn(new_encounter(['hero']))
        return use_wondrous_timed_power(CORE, inventory, encounter, 'hero', key,
                                        attempt_id=attempt_id, duration=duration, day_id=1,
                                        confirmed_action='standard')

    def test_wings_of_flying_grant_fly_at_the_cl_10_cap(self):
        state, key = self.worn('wings-of-flying', 'shoulders')
        inventory, _, effect, receipt = self.activate(state, key, 'w1', duration=10)
        self.assertEqual((receipt['spellId'], receipt['duration']), ('fly', 10))
        self.assertEqual(receipt['expiry']['gameSeconds'], 600)
        with self.assertRaisesRegex(ValueError, 'at most 10'):
            self.activate(state, key, 'w2', duration=11)
        active = active_wondrous_effects(CORE, [effect], 'hero', {'gameSeconds': 599})
        sheet = derive_sheet(CORE, self.history, 'human', self.scores, inventory_state=inventory,
                             actor_id='hero', inputs=sheet_inputs(active_effects=active))
        mode = sheet['aerialModesById']['fly']
        self.assertEqual((mode['kind'], mode['magical']), ('flight', True))

    def test_the_hat_of_disguise_glams_at_the_cl_1_cap(self):
        state, key = self.worn('hat-of-disguise', 'head')
        inventory, _, effect, receipt = self.activate(state, key, 'h1', duration=10)
        self.assertEqual((receipt['spellId'], receipt['duration']), ('disguise-self', 10))
        self.assertEqual(receipt['expiry']['gameSeconds'], 600)
        with self.assertRaisesRegex(ValueError, 'at most 10'):
            self.activate(state, key, 'h2', duration=11)
        active = active_wondrous_effects(CORE, [effect], 'hero', {'gameSeconds': 599})
        self.assertEqual([e[0]['operation'] for e in active], ['appearance-glamer'])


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


class MountFootwearTest(unittest.TestCase):
    """The mount-slot relation: hooves wear on a recorded mount, refused elsewhere."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def mount_ledger(self):
        ledger = new_inventory()
        ledger['mountCreatureIdByInstanceId'] = {'horse-1': 'horse-heavy'}
        return ledger

    def test_the_horseshoes_type_on_the_mount_slot_relation(self):
        for slug, speed in (('horseshoes-of-speed', 30), ('horseshoes-of-a-zephyr', None)):
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertEqual(item['allowedSlotIds'], ['hooves'], slug)
            profile = item['mountWearerProfile']
            self.assertEqual((profile['slot'], profile['shoeCount']), ('hooves', 4), slug)
            self.assertIn('mount\'s world statistics', profile['resolution'], slug)
        self.assertEqual(ITEMS['magic:wondrous:horseshoes-of-speed']['mountWearerProfile']
                         ['speedEnhancementBonus'], 30)
        self.assertEqual(ITEMS['magic:wondrous:horseshoes-of-speed']['mountWearerProfile']
                         ['bonusType'], 'enhancement')
        flight = ITEMS['magic:wondrous:horseshoes-of-a-zephyr']['mountWearerProfile']['noTouchFlight']
        self.assertEqual((flight['inchesAboveSurface'], flight['leavesNoTracks']), (4, True))

    def test_hooves_wear_needs_a_recorded_mount(self):
        state, key = add_item(CORE, self.mount_ledger(), 'magic:wondrous:horseshoes-of-speed',
                              dict(kind='carrier', actorId='horse-1'), owner_id='horse-1')
        mounted = equip_item(CORE, state, 'horse-1', key, slotId='hooves')
        self.assertIn(key, mounted['equipmentByActorId']['horse-1'])
        humanoid, key2 = add_item(CORE, new_inventory(), 'magic:wondrous:horseshoes-of-speed',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'recorded as a mount'):
            equip_item(CORE, humanoid, 'hero', key2, slotId='hooves')

    def test_the_tack_and_transport_occupy_the_mount_slots(self):
        expectations = {'gear:saddle-military': 'saddle', 'gear:saddlebags': 'saddle',
                        'gear:bit-bridle': 'bridle', 'gear:yoke-and-accessories': 'yoke',
                        'gear:wagon': 'vehicle', 'gear:cart': 'vehicle'}
        for item_id, slot in expectations.items():
            self.assertEqual(CORE['inventory']['itemsById'][item_id]['allowedSlotIds'],
                             [slot], item_id)
        self.assertEqual(CORE['inventory']['equipmentSlots']['mountSlotIds'],
                         ['hooves', 'barding', 'saddle', 'bridle', 'harness', 'yoke',
                          'vehicle'])
        # The bridle and the yoke wear on the recorded mount like the saddle.
        ledger = self.mount_ledger()
        for item_id, slot in (('gear:bit-bridle', 'bridle'), ('gear:yoke-and-accessories', 'yoke')):
            state, key = add_item(CORE, ledger, item_id,
                                  dict(kind='carrier', actorId='horse-1'), owner_id='horse-1')
            state = equip_item(CORE, state, 'horse-1', key, slotId=slot)
            ledger = state
        self.assertIn('bridle', json.dumps(ledger['equipmentByActorId']['horse-1']))
