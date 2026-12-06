"""The command-word uniques and continual defenses, vs prose.

The carpets, broom, decanter, rope, fortress, boat, scabbard, efreeti
bottle, and bottle of air ride the command-word transaction (the caller
confirms each activation's action and provocation from the item prose);
the displacement cloaks ride the grant and pooled timed-power vocabulary;
the amulet rides the fixed-DC divination defense; the brooch rides the
absorption pool and melts when spent. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, equip_item, new_inventory
from tools.magic_item_use import (absorb_magic_missile_damage, use_wondrous_timed_power)

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('carpet-of-flying-5-ft-by-5-ft', 'carpet-of-flying-5-ft-by-10-ft',
         'carpet-of-flying-10-ft-by-10-ft', 'broom-of-flying', 'decanter-of-endless-water',
         'rope-of-climbing', 'instant-fortress', 'boat-folding', 'scabbard-of-keen-edges',
         'cloak-of-displacement-major', 'cloak-of-displacement-minor',
         'amulet-of-proof-against-detection-and-location', 'brooch-of-shielding',
         'efreeti-bottle', 'bottle-of-air')


def battle(seconds=1000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(item_id, actor_id='hero'):
    ledger, key = add_item(CORE, new_inventory(), item_id,
                           dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return ledger, key


class UniquesTypingTest(unittest.TestCase):
    """Fifteen uniques type; the 6x9 carpet is flagged broken (a known edition
    mistake per the owner's ruling)."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)

    def test_the_six_by_nine_carpet_stays(self):
        item = ITEMS['magic:wondrous:carpet-of-flying-6-ft-by-9-ft']
        self.assertEqual(item['resolution'], 'reference-only')
        self.assertIn('no capacity/speed row', item['stayReason'])
        self.assertTrue(item['knownEditionMistake'])

    def test_the_carpet_table_transcribes(self):
        expected = {'5-ft-by-5-ft': 200, '5-ft-by-10-ft': 400, '10-ft-by-10-ft': 800}
        for slug, capacity in expected.items():
            payload = ITEMS['magic:wondrous:carpet-of-flying-' + slug]['commandWordPowers'][0]['payload']
            self.assertEqual(payload['capacityLb'], capacity)
            self.assertEqual(payload['speedFt'], 40)
            self.assertEqual(payload['doubleCapacitySpeedFt'], 30)


class CommandWordUniquesTest(unittest.TestCase):
    """The activations ride the command-word transaction with confirmed timing."""

    def activate(self, ledger, key, power_id, attempt_id, action='standard',
                 daily_limit=None, toggle=None):
        battle_enc = battle()
        return speak_command_word(CORE, ledger, battle_enc, 'hero', key,
                                  attempt_id=attempt_id, power_id=power_id,
                                  caller_action=action, caller_provokes=False,
                                  daily_limit=daily_limit, day_id=1,
                                  toggle=toggle)

    def test_the_decanter_geyser_records_back_pressure(self):
        ledger, key = carry('magic:wondrous:decanter-of-endless-water')
        ledger, spent, receipt = self.activate(ledger, key, 'geyser', 'd1')
        payload = next(p for p in ITEMS['magic:wondrous:decanter-of-endless-water']['commandWordPowers']
                       if p['id'] == 'geyser')['payload']
        self.assertEqual(payload['backPressure']['save']['dc'], 12)
        self.assertEqual(payload['damage']['dice'], '1d4')
        self.assertEqual(receipt['powerId'], 'geyser')

    def test_the_rope_knots_and_unknots_by_toggle(self):
        ledger, key = carry('magic:wondrous:rope-of-climbing')
        ledger, spent, receipt = self.activate(ledger, key, 'knot-or-unknot', 'r1',
                                               toggle=True)
        self.assertTrue(receipt['active'])
        ledger, spent, receipt = self.activate(ledger, key, 'knot-or-unknot', 'r2',
                                               action='standard', toggle=False)
        self.assertFalse(receipt['active'])

    def test_the_scabbard_gates_three_keen_edges_per_day(self):
        ledger, key = carry('magic:wondrous:scabbard-of-keen-edges')
        power = ITEMS['magic:wondrous:scabbard-of-keen-edges']['commandWordPowers'][0]
        self.assertEqual((power['dailyLimit'], power['comparableTo']), (3, 'keen-edge'))
        ledger, spent, receipt = self.activate(ledger, key, 'keen-edge', 's1',
                                               daily_limit=3)
        self.assertEqual(receipt['usage']['usesRemaining'], 2)
        ledger, spent, receipt = self.activate(ledger, key, 'keen-edge', 's2',
                                               daily_limit=3)
        ledger, spent, receipt = self.activate(ledger, key, 'keen-edge', 's3',
                                               daily_limit=3)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            self.activate(ledger, key, 'keen-edge', 's4', daily_limit=3)

    def test_the_boat_folds_through_three_forms(self):
        ledger, key = carry('magic:wondrous:boat-folding')
        ids = [p['id'] for p in ITEMS['magic:wondrous:boat-folding']['commandWordPowers']]
        self.assertEqual(ids, ['unfold-boat', 'unfold-ship', 'fold-to-box'])

    def test_the_efreeti_bottle_opens_once_per_day(self):
        ledger, key = carry('magic:wondrous:efreeti-bottle')
        ledger, spent, receipt = self.activate(ledger, key, 'open-bottle', 'e1',
                                               daily_limit=1)
        self.assertEqual(receipt['usage']['usesRemaining'], 0)
        table = ITEMS['magic:wondrous:efreeti-bottle']['commandWordPowers'][0]['payload']['d100']
        self.assertEqual([t['min'] for t in table], [1, 11, 91])
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            self.activate(ledger, key, 'open-bottle', 'e2', daily_limit=1)


class DisplacementTest(unittest.TestCase):
    """The minor cloak grants continual concealment; the major pools 15 rounds."""

    def test_the_minor_cloak_grants_twenty_percent(self):
        grant = ITEMS['magic:wondrous:cloak-of-displacement-minor']['itemGrants'][0]
        self.assertEqual((grant['modifier']['operation'],
                          grant['modifier']['missChancePercent']), ('defensive-concealment', 20))
        self.assertEqual(grant['scope'], 'worn')

    def test_the_major_cloak_pools_fifteen_rounds(self):
        ledger, key = carry('magic:wondrous:cloak-of-displacement-major')
        ledger = equip_item(CORE, ledger, 'hero', key, slotId='shoulders')
        encounter = battle()
        ledger, spent, effect, receipt = use_wondrous_timed_power(
            CORE, ledger, encounter, 'hero', key, attempt_id='c1', duration=10,
            day_id=1, confirmed_action='standard')
        self.assertEqual(effect['spellId'], 'displacement')
        with self.assertRaisesRegex(ValueError, 'Only 5 round remain'):
            use_wondrous_timed_power(CORE, ledger, encounter, 'hero', key,
                                     attempt_id='c2', duration=6, day_id=1,
                                     confirmed_action='standard')


class BroochTest(unittest.TestCase):
    """The absorption pool drains and the brooch melts at 101 points."""

    def brooch(self):
        return carry('magic:wondrous:brooch-of-shielding')

    def test_the_pool_drains_and_melts(self):
        ledger, key = self.brooch()
        ledger, receipt = absorb_magic_missile_damage(CORE, ledger, key,
                                                      attempt_id='b1', points=60)
        self.assertEqual((receipt['absorbedPoints'], receipt['capacityPoints'],
                          receipt['melted']), (60, 101, False))
        ledger, receipt = absorb_magic_missile_damage(CORE, ledger, key,
                                                      attempt_id='b2', points=41)
        self.assertTrue(receipt['melted'])
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['melted'])
        with self.assertRaisesRegex(ValueError, 'melted'):
            absorb_magic_missile_damage(CORE, ledger, key, attempt_id='b3', points=5)

    def test_the_amulet_defends_divination_at_dc_19(self):
        grant = ITEMS['magic:wondrous:amulet-of-proof-against-detection-and-location']['itemGrants'][0]
        self.assertEqual(grant['modifier']['casterLevelCheckDcFixed'], 19)
        self.assertEqual(grant['modifier']['spellComparable'], 'nondetection')


if __name__ == '__main__':
    unittest.main()
