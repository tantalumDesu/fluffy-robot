"""The consumable machines — doses, tokens, gem, bead, candles, incense, glue.

The dose machine pours drinks whose durations may be rolled (the elixir of
love's 1d3 hours) and whose facts ride the receipt; use_consumable fires the
one-use tokens, the attuned elemental gem, and the bead of force; the candle
machine tracks the invocation candle's 4-hour burn pool across sessions with
its gate consumption and the truth candle's snuff-ruin rule; the incense
machine owns the 8-hour meditation and its 24-hour effect; glue pours by the
ounce recorded at the find; silversheen and the pigments pot consume on one
use. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.magic_item_use import (apply_silversheen, cast_gate_from_candle,
                                  complete_incense_meditation, light_candle,
                                  light_incense_of_meditation, paint_with_pigments,
                                  pour_sovereign_glue, snuff_candle, use_consumable,
                                  use_wondrous_dose)

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('elixir-of-fire-breath', 'elixir-of-love', 'elixir-of-truth',
         'feather-token-anchor', 'feather-token-bird', 'feather-token-fan',
         'feather-token-swan-boat', 'feather-token-tree', 'feather-token-whip',
         'elemental-gem', 'bead-of-force', 'candle-of-invocation', 'candle-of-truth',
         'incense-of-meditation', 'sovereign-glue', 'silversheen', 'marvelous-pigments')
STAYED = ('universal-solvent',)
POWDERS = ('dust-of-appearance', 'dust-of-disappearance', 'dust-of-dryness',
           'dust-of-illusion', 'dust-of-tracelessness', 'stone-salve')


def clock(seconds=1000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def held(item_id, actor_id='hero'):
    ledger, key = add_item(CORE, new_inventory(), item_id,
                           dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return ledger, key


def in_hand(item_id, actor_id='hero'):
    ledger, key = held(item_id, actor_id)
    ledger = equip_item(CORE, ledger, actor_id, key, hand='primary')
    return ledger, key


class ConsumableTypingTest(unittest.TestCase):
    """Seventeen consumables type plus the item-as-unit powders; universal
    solvent stays on its unstated dose count."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertTrue('timedDose' in item or 'consumableProfile' in item, slug)

    def test_the_unstated_count_stays(self):
        for slug in STAYED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'reference-only', slug)
            self.assertIn('salve-of-slipperiness', item['stayReason'], slug)

    def test_the_powders_type_on_the_item_as_unit_ruling(self):
        for slug in POWDERS:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertIn('item-as-unit', item['powderProfile']['countRuling'], slug)


class DoseTest(unittest.TestCase):
    """Elixir durations may be fixed or rolled; facts ride the receipt."""

    def test_fire_breath_receipt_carries_facts(self):
        ledger, key = in_hand('magic:wondrous:elixir-of-fire-breath')
        battle = clock()
        ledger, spent, effect = use_wondrous_dose(CORE, ledger, battle, 'hero', key,
                                                  attempt_id='d1',
                                                  confirmed_action='standard')
        self.assertEqual(effect['expiry']['gameSeconds'], 4600)
        self.assertEqual(effect['facts']['blasts'], 3)
        self.assertEqual(effect['facts']['damage'], '4d6')

    def test_rolled_duration_requires_the_amount(self):
        ledger, key = in_hand('magic:wondrous:elixir-of-love')
        battle = clock()
        with self.assertRaisesRegex(ValueError, 'Roll 1d3'):
            use_wondrous_dose(CORE, ledger, battle, 'hero', key, attempt_id='d2',
                              confirmed_action='standard')
        ledger, spent, effect = use_wondrous_dose(CORE, ledger, battle, 'hero', key,
                                                  attempt_id='d3',
                                                  confirmed_action='standard',
                                                  duration_amount=2)
        self.assertEqual(effect['expiry']['gameSeconds'], 8200)
        self.assertEqual(effect['facts']['spellEquivalent'], 'charm-person')
        with self.assertRaisesRegex(ValueError, 'unconsumed'):
            use_wondrous_dose(CORE, ledger, battle, 'hero', key, attempt_id='d4',
                              confirmed_action='standard', duration_amount=2)

    def test_truth_dose_records_the_question_economy(self):
        ledger, key = in_hand('magic:wondrous:elixir-of-truth')
        battle = clock()
        ledger, spent, effect = use_wondrous_dose(CORE, ledger, battle, 'hero', key,
                                                  attempt_id='d5',
                                                  confirmed_action='standard')
        self.assertEqual((effect['expiry']['gameSeconds'], effect['facts']['maxQuestionsPerRound']),
                         (1600, 1))


class SingleUseTest(unittest.TestCase):
    """Tokens, the attuned gem, and the bead fire once and are consumed."""

    def test_token_fires_and_consumes(self):
        ledger, key = held('magic:wondrous:feather-token-tree')
        battle = clock()
        ledger, spent, receipt = use_consumable(CORE, ledger, battle, 'hero', key,
                                                attempt_id='t1',
                                                confirmed_action='standard')
        self.assertEqual(receipt['payload']['duration'], 'instantaneous')
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])
        self.assertIn(receipt['attemptId'], ledger['resolvedItemUses'])

    def test_gem_requires_attunement_and_spends_the_stated_standard(self):
        ledger, key = held('magic:wondrous:elemental-gem')
        battle = clock()
        with self.assertRaisesRegex(ValueError, 'attunement'):
            use_consumable(CORE, ledger, battle, 'hero', key, attempt_id='g1')
        with self.assertRaisesRegex(ValueError, 'states its activation'):
            use_consumable(CORE, ledger, battle, 'hero', key, attempt_id='g2',
                           confirmed_action='standard', attunement_id='fire')
        ledger, spent, receipt = use_consumable(CORE, ledger, battle, 'hero', key,
                                                attempt_id='g3', attunement_id='fire')
        self.assertEqual(receipt['action'], 'standard')
        self.assertEqual(receipt['payload']['attunement']['coloration'], 'reddish orange')
        self.assertEqual(receipt['payload']['comparableTo'], 'summon-natures-ally-v')

    def test_bead_carries_the_sphere_payload(self):
        ledger, key = held('magic:wondrous:bead-of-force')
        battle = clock()
        ledger, spent, receipt = use_consumable(CORE, ledger, battle, 'hero', key,
                                                attempt_id='b1',
                                                confirmed_action='standard')
        sphere = receipt['payload']['sphere']
        self.assertEqual((receipt['payload']['range']['feet'],
                          receipt['payload']['forceDamage']), (60, '5d6'))
        self.assertEqual(sphere['save'], dict(kind='Reflex', dc=16, mode='negates'))
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])


class CandleTest(unittest.TestCase):
    """The invocation pool survives snuffing; the truth candle ruins itself."""

    def test_invocation_pool_survives_sessions(self):
        ledger, key = held('magic:wondrous:candle-of-invocation')
        with self.assertRaisesRegex(ValueError, 'alignment'):
            light_candle(CORE, ledger, 1000, 'hero', key, attempt_id='c1')
        ledger, receipt = light_candle(CORE, ledger, 1000, 'hero', key, attempt_id='c2',
                                       alignment_id='lawful-good')
        self.assertEqual(receipt['alignmentAura']['moraleBonus'], 2)
        ledger, receipt = snuff_candle(CORE, ledger, 4600, 'hero', key, attempt_id='c3')
        self.assertEqual(receipt['burnPoolSecondsRemaining'], 14400 - 3600)
        ledger, receipt = light_candle(CORE, ledger, 8600, 'hero', key, attempt_id='c4')
        self.assertEqual(ledger['itemsByInstanceId'][key]['state']['alignmentId'],
                         'lawful-good')
        ledger, receipt = snuff_candle(CORE, ledger, 8700, 'hero', key, attempt_id='c5')
        with self.assertRaisesRegex(ValueError, 'does not change'):
            light_candle(CORE, ledger, 8800, 'hero', key, attempt_id='c6',
                         alignment_id='chaotic-evil')
        # The gate must ride a still-burning candle and consumes the taper.
        with self.assertRaisesRegex(ValueError, 'Light the candle'):
            cast_gate_from_candle(CORE, ledger, clock(9000), 'hero', key,
                                  attempt_id='c7', confirmed_action='standard')
        ledger, receipt = light_candle(CORE, ledger, 9000, 'hero', key, attempt_id='c8')
        battle = clock(9100)
        ledger, spent, receipt = cast_gate_from_candle(CORE, ledger, battle, 'hero', key,
                                                       attempt_id='c9',
                                                       confirmed_action='standard')
        self.assertEqual(receipt['gate']['alignmentId'], 'lawful-good')
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])

    def test_invocation_burns_out_after_four_hours(self):
        ledger, key = held('magic:wondrous:candle-of-invocation')
        ledger, receipt = light_candle(CORE, ledger, 1000, 'hero', key, attempt_id='i1',
                                       alignment_id='neutral-good')
        battle = clock(1000 + 4 * 3600)
        with self.assertRaisesRegex(ValueError, 'burned out'):
            cast_gate_from_candle(CORE, ledger, battle, 'hero', key, attempt_id='i2',
                                  confirmed_action='standard')
        ledger, receipt = snuff_candle(CORE, ledger, 1000 + 4 * 3600, 'hero', key,
                                       attempt_id='i3')
        self.assertTrue(receipt['burnedOut'])
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])

    def test_truth_candle_zones_then_ruins_on_early_snuff(self):
        ledger, key = held('magic:wondrous:candle-of-truth')
        ledger, receipt = light_candle(CORE, ledger, 1000, 'hero', key, attempt_id='t1')
        self.assertEqual(receipt['zone']['spellEquivalent'], 'zone-of-truth')
        self.assertEqual(receipt['zone']['lastsSeconds'], 3600)
        ledger, receipt = snuff_candle(CORE, ledger, 2000, 'hero', key, attempt_id='t2')
        self.assertIn('ruined', receipt['zone'])
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['ruined'])
        with self.assertRaisesRegex(ValueError, 'spent'):
            light_candle(CORE, ledger, 3000, 'hero', key, attempt_id='t3')


class IncenseTest(unittest.TestCase):
    """The block burns for 8 hours; the maximize effect persists 24."""

    def test_meditation_window(self):
        ledger, key = held('magic:wondrous:incense-of-meditation')
        with self.assertRaisesRegex(ValueError, 'divine spellcaster'):
            light_incense_of_meditation(CORE, ledger, 1000, 'hero', key,
                                        attempt_id='m1',
                                        divine_spellcaster_confirmed=False)
        ledger, receipt = light_incense_of_meditation(CORE, ledger, 1000, 'hero', key,
                                                      attempt_id='m2',
                                                      divine_spellcaster_confirmed=True)
        self.assertEqual(receipt['meditate'], dict(unit='hour', amount=8))
        with self.assertRaisesRegex(ValueError, 'short of 8 hours'):
            complete_incense_meditation(CORE, ledger, 1000 + 7 * 3600, 'hero', key,
                                        attempt_id='m3')
        ledger, receipt = complete_incense_meditation(CORE, ledger, 1000 + 8 * 3600,
                                                      'hero', key, attempt_id='m4')
        self.assertTrue(receipt['effect']['maximizeSpellAtNormalLevel'])
        self.assertEqual(receipt['effectExpirySeconds'], 1000 + 8 * 3600 + 24 * 3600)
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])


class GlueAndCoatingTest(unittest.TestCase):
    """Glue pours by the recorded ounce; the vial and the pot consume once."""

    def test_glue_requires_the_rolled_ounces(self):
        ledger, key = held('magic:wondrous:sovereign-glue')
        battle = clock()
        with self.assertRaisesRegex(ValueError, 'rolled ounces'):
            pour_sovereign_glue(CORE, ledger, battle, 'hero', key, attempt_id='p1',
                                confirmed_action='standard')
        ledger['itemsByInstanceId'][key]['state']['ounces'] = 2
        ledger, spent, receipt = pour_sovereign_glue(CORE, ledger, battle, 'hero', key,
                                                     attempt_id='p2',
                                                     confirmed_action='standard')
        self.assertEqual((receipt['ouncesRemaining'],
                          receipt['application']['setsInRounds']), (1, 1))
        self.assertIn('salve of slipperiness', receipt['flaskCoating'])
        ledger, spent, receipt = pour_sovereign_glue(CORE, ledger, battle, 'hero', key,
                                                     attempt_id='p3',
                                                     confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'holds no glue'):
            pour_sovereign_glue(CORE, ledger, battle, 'hero', key, attempt_id='p4',
                                confirmed_action='standard')

    def test_silversheen_coats_one_weapon(self):
        ledger, key = held('magic:wondrous:silversheen')
        battle = clock()
        with self.assertRaisesRegex(ValueError, 'Unknown target'):
            apply_silversheen(CORE, ledger, battle, 'hero', key, attempt_id='s1',
                              target_instance_id='nope')
        ledger, sword = add_item(CORE, ledger, 'weapon:greatsword',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        battle = clock()
        ledger, spent, receipt = apply_silversheen(CORE, ledger, battle, 'hero', key,
                                                   attempt_id='s2',
                                                   target_instance_id=sword)
        self.assertEqual((receipt['action'],
                          receipt['coating']['specialMaterial']), ('standard', 'alchemical silver'))
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])

    def test_pigments_consume_on_one_creation(self):
        ledger, key = held('magic:wondrous:marvelous-pigments')
        with self.assertRaisesRegex(ValueError, 'DC 15 Craft'):
            paint_with_pigments(CORE, ledger, 1000, 'hero', key, attempt_id='v1',
                                craft_check_passed=False)
        ledger, receipt = paint_with_pigments(CORE, ledger, 1000, 'hero', key,
                                              attempt_id='v2', craft_check_passed=True)
        self.assertEqual((receipt['creation']['volumeCuFt'],
                          receipt['limits']['valueGpLimit']), (1000, 2000))
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])


if __name__ == '__main__':
    unittest.main()
