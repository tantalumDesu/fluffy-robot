"""The artifact machines: deck, staff, hammer, book, talismans, orbs."""
import unittest

from tools.artifact_machines import (CARD_FACTS, absorb_spell_levels, activate_staff_power,
                                     announce_deck_draws, attune_orb_of_dragonkind,
                                     borrow_orb_power, cast_from_book_of_infinite_spells,
                                     discard_failed_talisman_of_reluctant_wishes,
                                     dominate_dragon_with_orb, dominate_orb_possessor,
                                     draw_from_deck_of_many_things, expire_talisman_of_reluctant_wishes,
                                     force_remaining_cards, hurl_hammer_of_thunderbolts,
                                     invoke_orb_power, open_flaming_crack, prepare_book_of_infinite_spells,
                                     retributive_strike, strike_giant_with_hammer,
                                     touch_talisman, touch_talisman_of_reluctant_wishes,
                                     use_orb_breath_weapon, wield_hammer_of_thunderbolts,
                                     wish_upon_talisman_of_reluctant_wishes)
from tools.core_cache import load_core
from tools.intelligent_items import dominance_consequences
from tools.item_custody import add_item, equip_item, new_inventory
from tools.game_time import new_encounter, start_next_turn

CORE = load_core()
ARTIFACTS = CORE['inventory']['artifactsById']


def battle():
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = 1000
    encounter['round'] = 1
    return encounter


def held(item_id, **state):
    ledger, key = add_item(CORE, new_inventory(), item_id,
                           dict(kind='carrier', actorId='hero'), owner_id='hero',
                           item_state=state or None)
    return ledger, key


class DeckTest(unittest.TestCase):
    """The announced-draw economy, the window, replacement, and forced flips."""

    def setUp(self):
        self.ledger, self.key = held('artifact:deck-of-many-things')

    def test_the_draw_economy(self):
        with self.assertRaisesRegex(ValueError, 'Announce how many cards'):
            draw_from_deck_of_many_things(CORE, self.ledger, self.key, attempt_id='d0',
                                          card_id='Moon', now_seconds=0)
        announce_deck_draws(CORE, self.ledger, self.key, count=2)
        with self.assertRaisesRegex(ValueError, 'already announced'):
            announce_deck_draws(CORE, self.ledger, self.key, count=3)
        self.ledger, receipt = draw_from_deck_of_many_things(
            CORE, self.ledger, self.key, attempt_id='d1', card_id='Moon', now_seconds=0)
        self.assertEqual((receipt['facts']['wishesDice'], receipt['drawnOfAnnounced']),
                         ('1d4', 1))
        self.assertIn('must be used within a number of minutes equal to the number received',
                      receipt['effect']['text'])
        with self.assertRaisesRegex(ValueError, 'within 1 hour'):
            draw_from_deck_of_many_things(CORE, self.ledger, self.key, attempt_id='d2',
                                          card_id='Gem', now_seconds=3601)
        self.ledger, receipt = draw_from_deck_of_many_things(
            CORE, self.ledger, self.key, attempt_id='d3', card_id='Gem', now_seconds=3600)
        with self.assertRaisesRegex(ValueError, 'No announced draws remain'):
            draw_from_deck_of_many_things(CORE, self.ledger, self.key, attempt_id='d4',
                                          card_id='Star', now_seconds=4000)

    def test_the_fool_jester_and_forced_flips(self):
        announce_deck_draws(CORE, self.ledger, self.key, count=2)
        self.ledger, receipt = draw_from_deck_of_many_things(
            CORE, self.ledger, self.key, attempt_id='f1', card_id='Fool', now_seconds=0)
        self.assertTrue(receipt['facts']['redrawMandatory'])
        self.assertEqual(receipt['facts']['xpLoss'], 10000)
        self.assertIn('Fool', receipt['deck']['discardedCardIds'])
        with self.assertRaisesRegex(ValueError, 'was discarded from this pack'):
            draw_from_deck_of_many_things(CORE, self.ledger, self.key, attempt_id='f2',
                                          card_id='Fool', now_seconds=10)
        self.ledger, receipt = draw_from_deck_of_many_things(
            CORE, self.ledger, self.key, attempt_id='f3', card_id='Jester',
            now_seconds=10, jester_election=True)
        self.assertEqual(receipt['deck']['announced'], 4)  # the elected two extra draws
        self.assertIn('Jester', receipt['deck']['discardedCardIds'])
        # Refusing the rest flips the remaining cards out on their own.
        self.ledger, receipt = force_remaining_cards(
            CORE, self.ledger, self.key, attempt_id='f4', card_ids=('Sun', 'Vizier'))
        self.assertEqual(receipt['cardsFlippedOut'], ['Sun', 'Vizier'])
        self.assertEqual(receipt['receipts'][0]['facts']['xpGain'], 50000)

    def test_the_guarded_card_facts(self):
        self.assertEqual(len(CARD_FACTS), 22)
        for card_id, facts in CARD_FACTS.items():
            self.assertIn('text', ARTIFACTS['deck-of-many-things']['profile']
                          ['effectsByCardId'][card_id], card_id)


class StaffTest(unittest.TestCase):
    """The charge economy, absorption, and the retributive strike."""

    def setUp(self):
        self.ledger, self.key = held('artifact:staff-of-the-magi', charges=20)

    def test_activation_costs(self):
        self.ledger, receipt = activate_staff_power(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='s1',
            power='Mage hand')
        self.assertEqual((receipt['chargeCost'], receipt['chargesRemaining']), (0, 20))
        self.ledger, receipt = activate_staff_power(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='s2',
            power='Fireball (10d6 damage, Reflex DC 17 half )')
        self.assertEqual((receipt['chargeCost'], receipt['chargesRemaining']), (1, 19))
        self.ledger, receipt = activate_staff_power(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='s3',
            power='Plane shift (Will DC 21 negates)')
        self.assertEqual((receipt['chargeCost'], receipt['chargesRemaining']), (2, 17))
        with self.assertRaisesRegex(ValueError, 'Not a listed staff power'):
            activate_staff_power(CORE, self.ledger, battle(), 'hero', self.key,
                                 attempt_id='s4', power='Wish')
        ledger2, key2 = held('artifact:staff-of-the-magi', charges=1)
        with self.assertRaisesRegex(ValueError, 'drains 2'):
            activate_staff_power(CORE, ledger2, battle(), 'hero', key2, attempt_id='s5',
                                 power='Telekinesis (400 lb. maximum weight; Will DC 19 negates)')

    def test_absorption_and_the_overflow_explosion(self):
        self.ledger, receipt = absorb_spell_levels(CORE, self.ledger, self.key,
                                                   attempt_id='a1', spell_levels=30,
                                                   breaker_roll_percent=10)
        self.assertEqual((receipt['chargesRecorded'],
                          receipt['wielderNotToldSpellLevelsAbsorbed']), (50, True))
        self.ledger, receipt = absorb_spell_levels(CORE, self.ledger, self.key,
                                                   attempt_id='a2', spell_levels=1,
                                                   breaker_roll_percent=40)
        self.assertEqual(receipt['status'], 'exploded')
        self.assertEqual(receipt['explosion']['breaker']['outcome'], 'travels to another plane')
        self.assertNotIn(self.key, self.ledger['itemsByInstanceId'])

    def test_the_retributive_strike(self):
        self.ledger, receipt = retributive_strike(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='r1',
            roll_percent=60, reflex_save_succeeded=False)
        bands = receipt['explosion']['damageByDistance']
        self.assertEqual([(band['band']['withinFt'], band['hitPointsDamage'])
                          for band in bands], [(10, 160), (20, 120), (30, 80)])
        self.assertEqual(receipt['explosion']['save'], dict(kind='Reflex', dc=17, reduces='half'))
        self.assertEqual(receipt['explosion']['breaker']['outcome'],
                         'destroyed by the explosive release')
        self.assertTrue(self.ledger['itemsByInstanceId'][self.key]['state']['broken'])
        ledger2, key2 = held('artifact:staff-of-the-magi', charges=10)
        with self.assertRaisesRegex(ValueError, 'Reflex save'):
            retributive_strike(CORE, ledger2, battle(), 'hero', key2, attempt_id='r2',
                               roll_percent=10, reflex_save_succeeded=None)


class HammerTest(unittest.TestCase):
    """Belt, gauntlets, and identity gate the full effect."""

    def setUp(self):
        self.ledger, self.key = held('artifact:hammer-of-thunderbolts')

    def _wear(self, ledger):
        ledger, belt = add_item(CORE, ledger, 'magic:wondrous:belt-of-giant-strength-4',
                                dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger = equip_item(CORE, ledger, 'hero', belt, slotId='waist')
        ledger, gauntlets = add_item(CORE, ledger, 'magic:wondrous:gauntlets-of-ogre-power',
                                     dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger = equip_item(CORE, ledger, 'hero', gauntlets, slotId='hands')
        return ledger

    def test_the_full_effect_gates(self):
        self.ledger, receipt = wield_hammer_of_thunderbolts(
            CORE, self.ledger, 'hero', self.key, attempt_id='h1', knows_identity=False)
        self.assertFalse(receipt['fullEffectActive'])
        self.assertEqual(len(receipt['missingForFullEffect']), 3)
        self.ledger = self._wear(self.ledger)
        self.ledger, receipt = wield_hammer_of_thunderbolts(
            CORE, self.ledger, 'hero', self.key, attempt_id='h2', knows_identity=True)
        self.assertTrue(receipt['fullEffectActive'])
        self.assertEqual(receipt['beltItemId'], 'magic:wondrous:belt-of-giant-strength-4')

    def test_the_giant_death_effect_and_thunderclap(self):
        with self.assertRaisesRegex(ValueError, 'full effect'):
            strike_giant_with_hammer(CORE, self.ledger, battle(), 'hero', self.key,
                                     attempt_id='h3', full_effect_active=False,
                                     fortitude_save_succeeded=False)
        self.ledger, receipt = strike_giant_with_hammer(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='h4',
            full_effect_active=True, fortitude_save_succeeded=False)
        self.assertEqual((receipt['giantHit']['save'], receipt['giantHit']['dc'],
                          receipt['giantHit']['outcome']), ('Fortitude', 20, 'dead'))
        self.ledger, receipt = strike_giant_with_hammer(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='h5',
            full_effect_active=True, fortitude_save_succeeded=True)
        self.assertIn('damage still applies', receipt['giantHit']['outcome'])
        with self.assertRaisesRegex(ValueError, 'successful attack'):
            hurl_hammer_of_thunderbolts(CORE, self.ledger, battle(), 'hero', self.key,
                                        attempt_id='h6', attack_succeeded=False,
                                        fortitude_save_succeeded=True)
        self.ledger, receipt = hurl_hammer_of_thunderbolts(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='h7',
            attack_succeeded=True, fortitude_save_succeeded=False)
        self.assertEqual((receipt['thunderclap']['radiusFt'],
                          receipt['thunderclap']['outcome']), (90, 'stunned for 1 round'))


class BookTest(unittest.TestCase):
    """The one-way paging, daily caps, and the vanishing last page."""

    def setUp(self):
        self.ledger, self.key = held('artifact:book-of-infinite-spells')
        prepare_book_of_infinite_spells(CORE, self.ledger, self.key,
                                        page_natures=['arcane', 'divine', 'arcane'])

    def test_the_daily_caps(self):
        self.ledger, receipt = cast_from_book_of_infinite_spells(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b1',
            day_id='day-1', spell_on_class_list=True, caster_condition='own-class',
            page_turn_roll_percent=100)
        self.assertEqual((receipt['castsPerDayCap'], receipt['pageTurn']['turned']),
                         (4, False))
        self.assertEqual((receipt['castsPerDayCap'], receipt['pageTurn']['turned']),
                         (4, False))
        for attempt in ('b2', 'b3', 'b4'):
            self.ledger, _ = cast_from_book_of_infinite_spells(
                CORE, self.ledger, battle(), 'hero', self.key, attempt_id=attempt,
                day_id='day-1', spell_on_class_list=True, caster_condition='own-class',
                page_turn_roll_percent=100)
        with self.assertRaisesRegex(ValueError, 'No casts remaining'):
            cast_from_book_of_infinite_spells(
                CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b5',
                day_id='day-1', spell_on_class_list=True, caster_condition='own-class',
                page_turn_roll_percent=100)
        with self.assertRaisesRegex(ValueError, 'must match'):
            cast_from_book_of_infinite_spells(
                CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b6',
                day_id='day-2', spell_on_class_list=False, caster_condition='own-class',
                page_turn_roll_percent=100)

    def test_the_page_turn_table_and_the_vanish(self):
        self.ledger, receipt = cast_from_book_of_infinite_spells(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b7',
            day_id='day-2', spell_on_class_list=False, caster_condition='nonspellcaster-arcane',
            page_turn_roll_percent=30)
        self.assertEqual((receipt['pageTurn']['chancePercent'],
                          receipt['pageTurn']['turned'], receipt['currentPageNature']),
                         (30, True, 'arcane'))
        self.assertEqual(receipt['nextPageNature'], 'divine')
        self.ledger, receipt = cast_from_book_of_infinite_spells(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b8',
            day_id='day-3', spell_on_class_list=False, caster_condition='nonspellcaster-divine',
            page_turn_roll_percent=25)
        self.ledger, receipt = cast_from_book_of_infinite_spells(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='b9',
            day_id='day-4', spell_on_class_list=False, caster_condition='nonspellcaster-divine',
            page_turn_roll_percent=1)
        self.assertTrue(receipt['bookVanished'])
        self.assertNotIn(self.key, self.ledger['itemsByInstanceId'])


class TalismanTest(unittest.TestCase):
    """The crack pair, the touch damage, and the reluctant wishes' outcomes."""

    def test_the_flaming_crack(self):
        ledger, key = held('artifact:talisman-of-pure-good', charges=6)
        with self.assertRaisesRegex(ValueError, 'solid ground'):
            open_flaming_crack(CORE, ledger, battle(), 'hero', key, attempt_id='t1',
                               wielder_pure=True, target_on_solid_ground=False)
        with self.assertRaisesRegex(ValueError, 'no saving throw'):
            open_flaming_crack(CORE, ledger, battle(), 'hero', key, attempt_id='t2',
                               wielder_pure=True, target_on_solid_ground=True,
                               target_save_succeeded=True)
        ledger, receipt = open_flaming_crack(CORE, ledger, battle(), 'hero', key,
                                             attempt_id='t3', wielder_pure=True,
                                             target_on_solid_ground=True)
        self.assertEqual((receipt['wielderKind'], receipt['targetKind'],
                          receipt['chargesRemaining']), ('good divine spellcaster',
                                                         'evil divine spellcaster', 5))
        ledger, receipt = open_flaming_crack(CORE, ledger, battle(), 'hero', key,
                                             attempt_id='t4', wielder_pure=False,
                                             target_on_solid_ground=True,
                                             target_save_succeeded=True)
        self.assertEqual((receipt['victimsSave']['dc'], receipt['victimsSave']['granted']),
                         (19, True))
        ledger, receipt = touch_talisman(CORE, ledger, 'hero', key, attempt_id='t5',
                                         toucher_kind='evil')
        self.assertEqual(receipt['damage'], '8d6 points of damage')
        ledger, receipt = touch_talisman(CORE, ledger, 'hero', key, attempt_id='t6',
                                         toucher_kind='good')
        self.assertFalse(receipt['affected'])
        ledger2, key2 = held('artifact:talisman-of-ultimate-evil', charges=6)
        ledger2, receipt = touch_talisman(CORE, ledger2, 'hero', key2, attempt_id='t7',
                                          toucher_kind='good')
        self.assertEqual(receipt['damage'], '8d6 points of damage')

    def test_the_reluctant_wishes_outcomes(self):
        ledger, key = held('artifact:talisman-of-reluctant-wishes')
        ledger, receipt = touch_talisman_of_reluctant_wishes(
            CORE, ledger, 'hero', key, attempt_id='w1', check_die=10, charisma_modifier=2,
            charisma_score=16)
        self.assertEqual((receipt['status'], receipt['check']['total']),
                         ('acts-as-stone-of-weight', 12))
        ledger, receipt = discard_failed_talisman_of_reluctant_wishes(
            CORE, ledger, key, attempt_id='w2')
        self.assertEqual(receipt['damage'], '5d6')
        self.assertNotIn(key, ledger['itemsByInstanceId'])
        ledger, key = held('artifact:talisman-of-reluctant-wishes')
        ledger, receipt = touch_talisman_of_reluctant_wishes(
            CORE, ledger, 'hero', key, attempt_id='w3', check_die=18, charisma_modifier=2,
            charisma_score=16)
        self.assertEqual(receipt['status'], 'stays-with-wielder')
        ledger, receipt = wish_upon_talisman_of_reluctant_wishes(
            CORE, ledger, key, attempt_id='w4')
        self.assertEqual(receipt['leavesBehind'], 'a 10,000 gp diamond')
        self.assertNotIn(key, ledger['itemsByInstanceId'])
        ledger, key = held('artifact:talisman-of-reluctant-wishes')
        ledger, receipt = touch_talisman_of_reluctant_wishes(
            CORE, ledger, 'hero', key, attempt_id='w5', check_die=20, charisma_modifier=2,
            charisma_score=16)
        self.assertEqual((receipt['stuckMonths'], receipt['wishesOwed']), (16, 2))
        self.assertTrue(receipt['natural20']['trapWarning']['withinFt'] == 20)
        ledger, receipt = wish_upon_talisman_of_reluctant_wishes(
            CORE, ledger, key, attempt_id='w6')
        self.assertEqual(receipt['wishesOwedRemaining'], 1)
        self.assertIn(key, ledger['itemsByInstanceId'])
        ledger, receipt = expire_talisman_of_reluctant_wishes(
            CORE, ledger, key, attempt_id='w7')
        self.assertEqual(receipt['leavesBehind'], 'a 10,000 gp diamond')


class OrbTest(unittest.TestCase):
    """The keyed powers: dominate, breath, individual powers, the gold Orb."""

    def setUp(self):
        self.ledger, self.key = held('artifact:orbs-of-dragonkind')
        attune_orb_of_dragonkind(CORE, self.ledger, self.key, variety='red')

    def test_the_keyed_gates(self):
        with self.assertRaisesRegex(ValueError, 'red dragons only'):
            dominate_dragon_with_orb(CORE, self.ledger, battle(), 'hero', self.key,
                                     attempt_id='o1', dragon_variety='blue',
                                     dragon_save_succeeded=False)
        self.ledger, receipt = dominate_dragon_with_orb(
            CORE, self.ledger, battle(), 'hero', self.key, attempt_id='o2',
            dragon_variety='red', dragon_save_succeeded=False)
        self.assertEqual((receipt['withinFt'], receipt['save']['dc'],
                          receipt['spellResistanceNotUseful']), (500, 25, True))

    def test_breath_and_individual_powers(self):
        for attempt in ('o3', 'o4', 'o5'):
            self.ledger, receipt = use_orb_breath_weapon(
                CORE, self.ledger, battle(), 'hero', self.key, attempt_id=attempt,
                day_id='day-1')
        self.assertEqual(receipt['usesUsedToday'], 3)
        with self.assertRaisesRegex(ValueError, '3/day'):
            use_orb_breath_weapon(CORE, self.ledger, battle(), 'hero', self.key,
                                  attempt_id='o6', day_id='day-1')
        self.ledger, receipt = invoke_orb_power(CORE, self.ledger, battle(), 'hero',
                                                self.key, attempt_id='o7')
        self.assertEqual((receipt['power'], receipt['casterLevel'], receipt['oncePerRound']),
                         ('Wall of fire.', 10, True))

    def test_the_gold_orbs_borrowing(self):
        ledger, key = held('artifact:orbs-of-dragonkind')
        attune_orb_of_dragonkind(CORE, ledger, key, variety='gold')
        # The keyed dominate stays keyed to the gold Orb's own variety.
        with self.assertRaisesRegex(ValueError, 'gold dragons only'):
            dominate_dragon_with_orb(CORE, ledger, battle(), 'hero', key, attempt_id='o8',
                                     dragon_variety='red', dragon_save_succeeded=False)
        ledger, receipt = borrow_orb_power(CORE, ledger, battle(), 'hero', key,
                                           attempt_id='o9', borrowed_variety='black',
                                           day_id='day-1')
        self.assertEqual(receipt['borrowedPower'], 'Fly (Will DC 17 negates).')
        with self.assertRaisesRegex(ValueError, 'once per day'):
            borrow_orb_power(CORE, ledger, battle(), 'hero', key, attempt_id='o10',
                             borrowed_variety='blue', day_id='day-1')
        ledger, receipt = dominate_orb_possessor(CORE, ledger, battle(), 'hero', key,
                                                 attempt_id='o11',
                                                 possessor_save_succeeded=False)
        self.assertEqual(receipt['save']['dc'], 23)


class DominanceConsequencesTest(unittest.TestCase):
    """The dominant item's demands and harsher measures, parsed from prose."""

    def test_the_lists(self):
        receipt = dominance_consequences(CORE, item_ego=25, will_save_total=20)
        self.assertTrue(receipt['itemDominant'])
        self.assertEqual(len(receipt['demandsIfItemDominant']), 7)
        self.assertEqual(len(receipt['harsherMeasuresIfItemDominant']), 5)
        self.assertIn('The character divesting herself of all other magic items',
                      receipt['demandsIfItemDominant'][1])
        self.assertIn('Refuse to strike opponents', receipt['harsherMeasuresIfItemDominant'][1])
        self.assertTrue(receipt['dedicatedPowerRefusalEvenWhenOwnerDominant'])
        self.assertEqual(receipt['rivalry']['awareOfOtherIntelligentItemsWithinFt'], 60)
        receipt = dominance_consequences(CORE, item_ego=10, will_save_total=25)
        self.assertFalse(receipt['itemDominant'])


if __name__ == '__main__':
    unittest.main()
