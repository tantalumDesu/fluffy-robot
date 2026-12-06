"""The artifact stamps, part one — the six that ride existing machinery.

The book of infinite spells materializes its rolled 1d8+22 pages and the
page it opens to, casts the opened spell on the daily budget (one cast,
four when the spell is on the owner's class list), and turns pages one
way after each cast at the condition's chance, vanishing on the last. The
deck of many things announces its allotment, draws within the one-hour
window, replaces every card except the discarded jester and fool, elects
two extra draws on the jester, and forces the fool's draw. The orbs key
to one of ten varieties, spend the three daily breaths, dominate on the
recorded DC 25 Will failure, and invoke the individual power once per
round. The stamps: the mace's weapon record and at-will searing light,
the Shadowstaff's four pooled powers, and the shield's paladin casting
with its yearly quest and misaligned-wielder negative levels.
Canon: INTELLIGENT & ARTIFACTS.txt.
"""
import unittest

from tools.book_of_infinite_spells import cast_open_page, materialize_book, turn_page
from tools.core_cache import load_core
from tools.deck_of_many_things import announce_draw, draw_card
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.orbs_of_dragonkind import dominate_dragon, invoke_orb_power, key_orb, \
    use_breath_weapon

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def hold(slug):
    inventory, key = add_item(CORE, new_inventory(), 'artifact:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
    return inventory, key


class BookOfInfiniteSpellsTest(unittest.TestCase):
    """The page ledger and the daily castings."""

    def materialize(self, class_usable=False):
        inventory, key = hold('book-of-infinite-spells')
        inventory, receipt = materialize_book(CORE, inventory, key, page_count=25,
                                              first_page=dict(spellId='magic-missile',
                                                              tradition='arcane',
                                                              classUsable=class_usable))
        return inventory, key, receipt

    def test_the_profile(self):
        profile = ITEMS['artifact:book-of-infinite-spells']['bookProfile']
        self.assertEqual((profile['castsPerDay'], profile['onClassListCastsPerDay']),
                         (1, 4))
        self.assertEqual(profile['pagesText'], '1d8+22')
        self.assertTrue(profile['vanishesWhenLastPageTurned'])
        self.assertEqual([row['percent'] for row in
                          profile['pageTurnChanceByCondition']], [10, 20, 25, 30])
        self.assertTrue(profile['cannotBeCopiedIntoASpellbook'])
        self.assertTrue(profile['ownerNeedNotCarry'])

    def test_the_cast_budget_keys_on_the_class_list(self):
        inventory, key, _ = self.materialize()
        inventory, spent, receipt = cast_open_page(CORE, inventory, clock(), 'hero',
                                                   key, attempt_id='cast-1',
                                                   day_id=0, is_spellcaster=False)
        self.assertEqual((receipt['castsToday'], receipt['castsPerDay']), (1, 1))
        self.assertEqual(receipt['pageTurnChancePct'], 30)  # nonspellcaster arcane
        with self.assertRaisesRegex(ValueError, 'budget is spent'):
            cast_open_page(CORE, inventory, clock(9006), 'hero', key,
                           attempt_id='cast-2', day_id=0, is_spellcaster=False)

    def test_the_on_class_list_budget(self):
        inventory, key, _ = self.materialize(class_usable=True)
        for i, attempt in enumerate(('c1', 'c2', 'c3', 'c4')):
            inventory, spent, receipt = cast_open_page(
                CORE, inventory, clock(9000 + i * 6), 'hero', key,
                attempt_id=attempt, day_id=0, is_spellcaster=True)
            self.assertEqual(receipt['castsPerDay'], 4)
        self.assertEqual(receipt['castsToday'], 4)
        self.assertEqual(receipt['pageTurnChancePct'], 10)
        with self.assertRaisesRegex(ValueError, 'budget is spent'):
            cast_open_page(CORE, inventory, clock(9024), 'hero', key,
                           attempt_id='c5', day_id=0, is_spellcaster=True)

    def test_pages_turn_one_way_and_the_last_vanishes(self):
        inventory, key, _ = self.materialize()
        inventory, receipt = turn_page(CORE, inventory, key, spell_id='cure-light-wounds',
                                       tradition='divine', class_usable=True,
                                       caused_by_cast=True)
        self.assertEqual(receipt['pagesTurned'], 2)
        with self.assertRaisesRegex(ValueError, 'only after a cast'):
            turn_page(CORE, inventory, key, spell_id='fireball', tradition='arcane',
                      class_usable=False, caused_by_cast=False)
        for i in range(23):
            inventory, receipt = turn_page(CORE, inventory, key,
                                           spell_id=f'spell-{i}', tradition='arcane',
                                           class_usable=False, caused_by_cast=True)
        self.assertTrue(receipt['vanished'])
        self.assertEqual(receipt['status'], 'book-vanished')
        with self.assertRaisesRegex(ValueError, 'vanished'):
            cast_open_page(CORE, inventory, clock(), 'hero', key,
                           attempt_id='cast-x', day_id=5, is_spellcaster=True)

    def test_materialize_gates(self):
        inventory, key = hold('book-of-infinite-spells')
        with self.assertRaisesRegex(ValueError, '1d8\\+22'):
            materialize_book(CORE, inventory, key, page_count=22,
                             first_page=dict(spellId='x', tradition='arcane',
                                             classUsable=False))
        inventory, receipt = materialize_book(CORE, inventory, key, page_count=30,
                                              first_page=dict(spellId='magic-missile',
                                                              tradition='arcane',
                                                              classUsable=False))
        with self.assertRaisesRegex(ValueError, 'already materialized'):
            materialize_book(CORE, inventory, key, page_count=24,
                             first_page=dict(spellId='y', tradition='divine',
                                             classUsable=True))


class DeckOfManyThingsTest(unittest.TestCase):
    """The announced draws and the twenty-two plaques."""

    def test_the_profile(self):
        profile = ITEMS['artifact:deck-of-many-things']['deckProfile']
        self.assertEqual(profile['deckSize'], 22)
        self.assertEqual(len(profile['cardsById']), 22)
        self.assertTrue(profile['draw']['announceCountBeforeDrawing'])
        self.assertEqual(profile['draw']['drawsWithinHours'], 1)
        self.assertTrue(profile['cardsById']['Fool']['discardedWhenDrawn'])
        self.assertTrue(profile['cardsById']['Jester']['discardedWhenDrawn'])
        self.assertFalse(profile['cardsById']['Balance']['discardedWhenDrawn'])

    def draw(self, plaque_id='Balance', attempt_id='d-1', seconds=9000, **overrides):
        inventory, key = hold('deck-of-many-things')
        inventory, receipt = announce_draw(CORE, inventory, key, count=2)
        encounter = clock(seconds)
        facts = dict(plaque_id=plaque_id, now_seconds=seconds)
        facts.update(overrides)
        inventory, spent, receipt = draw_card(CORE, inventory, encounter, 'hero', key,
                                              attempt_id=attempt_id, **facts)
        return inventory, key, receipt

    def test_the_announced_allotment(self):
        inventory, key, receipt = self.draw()
        self.assertEqual(receipt['drawsRemaining'], 1)
        self.assertEqual(receipt['plaqueId'], 'Balance')
        self.assertTrue(receipt['replaced'])
        self.assertEqual(receipt['effect'], profile_effect(CORE, 'Balance'))
        with self.assertRaisesRegex(ValueError, 'already announced'):
            announce_draw(CORE, inventory, key, count=1)

    def test_the_gates(self):
        inventory, key = hold('deck-of-many-things')
        with self.assertRaisesRegex(ValueError, 'Announce the number of cards'):
            draw_card(CORE, inventory, clock(), 'hero', key, attempt_id='d-0',
                      plaque_id='Moon', now_seconds=9000)
        inventory, _ = announce_draw(CORE, inventory, key, count=1)
        with self.assertRaisesRegex(ValueError, 'Choose one of the deck'):
            draw_card(CORE, inventory, clock(), 'hero', key, attempt_id='d-0',
                      plaque_id='The Ace', now_seconds=9000)

    def test_the_one_hour_window(self):
        inventory, key, receipt = self.draw()
        with self.assertRaisesRegex(ValueError, 'within 1 hour'):
            draw_card(CORE, inventory, clock(20000), 'hero', key, attempt_id='d-2',
                      plaque_id='Comet', now_seconds=20000)
        inventory, spent, receipt = draw_card(CORE, inventory, clock(12000), 'hero',
                                              key, attempt_id='d-2', plaque_id='Comet',
                                              now_seconds=12000)
        self.assertEqual(receipt['drawsRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'allotment is spent'):
            draw_card(CORE, inventory, clock(12006), 'hero', key, attempt_id='d-3',
                      plaque_id='Gem', now_seconds=12006)

    def test_the_jester_and_the_fool(self):
        inventory, key, receipt = self.draw('Jester')
        self.assertFalse(receipt['replaced'])
        self.assertTrue(receipt['discardedFromPack'])
        self.assertEqual(receipt['drawsRemaining'], 1)
        self.assertIn('two additional cards', receipt['jesterElection'])
        with self.assertRaisesRegex(ValueError, 'That card was discarded'):
            draw_card(CORE, inventory, clock(9006), 'hero', key, attempt_id='d-2',
                      plaque_id='Jester', now_seconds=9006)
        inventory, spent, receipt = draw_card(CORE, inventory, clock(9006), 'hero',
                                              key, attempt_id='d-2', plaque_id='Gem',
                                              now_seconds=9006,
                                              elect_jester_extras=True)
        self.assertEqual(receipt['drawsRemaining'], 2)  # 1 - 1 + 2 elected
        inventory, key, receipt = self.draw('Fool', attempt_id='f-1')
        self.assertTrue(receipt['forcedAnotherDraw'])
        self.assertEqual(receipt['drawsRemaining'], 2)  # 2 - 1 + 1 forced
        with self.assertRaisesRegex(ValueError, 'elects two additional'):
            draw_card(CORE, inventory, clock(9006), 'hero', key, attempt_id='f-2',
                      plaque_id='Gem', now_seconds=9006, elect_jester_extras=True)


class OrbsOfDragonkindTest(unittest.TestCase):
    """The keyed varieties and their dragon powers."""

    def key(self):
        inventory, key = hold('orbs-of-dragonkind')
        inventory, receipt = key_orb(CORE, inventory, key, variety_id='red')
        return inventory, key, receipt

    def test_the_profile(self):
        profile = ITEMS['artifact:orbs-of-dragonkind']['orbProfile']
        self.assertEqual(profile['orbCount'], 10)
        self.assertEqual(profile['breathUsesPerDay'], 3)
        self.assertEqual(len(profile['keyedVarieties']), 10)
        self.assertEqual(profile['dominate']['save']['dc'], 25)
        self.assertTrue(profile['dominate']['keyedVarietyOnly'])
        self.assertEqual(profile['individualPowers']['byOrb']['black']['text'],
                         'Fly (Will DC 17 negates).')

    def test_keying_and_the_breath_ledger(self):
        inventory, key, receipt = self.key()
        self.assertEqual(receipt['keyedVariety'], 'red')
        for i, attempt in enumerate(('b1', 'b2', 'b3')):
            inventory, spent, receipt = use_breath_weapon(
                CORE, inventory, clock(9000 + i * 6), 'hero', key,
                attempt_id=attempt, day_id=0)
            self.assertEqual(receipt['usesToday'], i + 1)
        with self.assertRaisesRegex(ValueError, 'spent today'):
            use_breath_weapon(CORE, inventory, clock(9018), 'hero', key,
                              attempt_id='b4', day_id=0)
        inventory, spent, receipt = use_breath_weapon(CORE, inventory, clock(90000),
                                                      'hero', key, attempt_id='b4',
                                                      day_id=1)
        self.assertEqual(receipt['usesToday'], 1)

    def test_the_unkeyed_gates_and_domination(self):
        inventory, key = hold('orbs-of-dragonkind')
        with self.assertRaisesRegex(ValueError, 'Key the orb'):
            use_breath_weapon(CORE, inventory, clock(), 'hero', key,
                              attempt_id='b1', day_id=0)
        inventory, key, _ = self.key()
        with self.assertRaisesRegex(ValueError, 'Record the DC 25 Will save outcome'):
            dominate_dragon(CORE, inventory, clock(), 'hero', key, attempt_id='dm-1',
                            save_failed=False)
        inventory, spent, receipt = dominate_dragon(CORE, inventory, clock(), 'hero',
                                                    key, attempt_id='dm-1',
                                                    save_failed=True)
        self.assertEqual(receipt['asSpell'], 'dominate monster')
        self.assertEqual(receipt['rangeFt'], 500)
        with self.assertRaisesRegex(ValueError, 'already keyed'):
            key_orb(CORE, inventory, key, variety_id='gold')

    def test_the_once_per_round_power(self):
        inventory, key, _ = self.key()
        inventory, spent, receipt = invoke_orb_power(CORE, inventory, clock(9000),
                                                     'hero', key, attempt_id='p1')
        self.assertTrue(receipt['oncePerRound'])
        self.assertEqual(receipt['powerText'],
                         ITEMS['artifact:orbs-of-dragonkind']['orbProfile'][
                             'individualPowers']['byOrb']['red']['text'])
        with self.assertRaisesRegex(ValueError, 'once per round'):
            invoke_orb_power(CORE, inventory, clock(9003), 'hero', key,
                             attempt_id='p2')
        inventory, spent, receipt = invoke_orb_power(CORE, inventory, clock(9006),
                                                     'hero', key, attempt_id='p3')
        self.assertEqual(receipt['casterLevel'], 10)


class ArtifactStampsTest(unittest.TestCase):
    """The mace, the Shadowstaff, and the shield ride the pooled machinery."""

    def test_the_saints_mace(self):
        rows = ITEMS['artifact:saints-mace']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows], ['searing-light'])
        self.assertTrue(rows[0]['payload']['atWill'])
        self.assertEqual(rows[0]['payload']['casterLevel'], 20)
        record = ITEMS['artifact:saints-mace']['passiveEffects'][0]
        self.assertEqual(record['weapon']['enhancementBonus'], 5)
        self.assertEqual(record['weapon']['specialAbilities'],
                         ['holy', 'axiomatic', 'disruption'])

    def test_the_shadowstaff(self):
        rows = ITEMS['artifact:shadowstaff']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows],
                         ['summon-shadows', 'summon-nightshade', 'shadow-form',
                          'shadow-bolt'])
        self.assertEqual(rows[0]['payload']['callerDice'], '2d4')
        self.assertEqual(rows[1]['payload']['window']['days'], 30)
        self.assertEqual(rows[3]['payload']['damage'], '10d6')
        record = ITEMS['artifact:shadowstaff']['passiveEffects'][0]
        self.assertEqual(record['shadowyWielder']['acBonus'], 4)
        self.assertEqual(record['lightPenalty']['amount'], -2)

    def test_the_shield_of_the_sun(self):
        records = ITEMS['artifact:shield-of-the-sun']['passiveEffects']
        spellcasting, = [row['spellcasting'] for row in records
                         if 'spellcasting' in row]
        self.assertEqual(spellcasting['asIf'], 'a 20th-level paladin with a Wisdom '
                         'score of 20')
        resistances, = [row['resistances'] for row in records
                        if 'resistances' in row]
        self.assertEqual(resistances['spellResistance'], 15)
        self.assertEqual(resistances['energyAbsorption']['firstPoints'], 10)
        misaligned, = [row['misalignedWielder'] for row in records
                       if 'misalignedWielder' in row]
        self.assertTrue(misaligned['gainsFourNegativeLevels'])
        self.assertTrue(misaligned['neverActualLevelLoss'])
        quest, = [row['yearlyQuest'] for row in records if 'yearlyQuest' in row]
        self.assertTrue(quest['noSavingThrow'])


def profile_effect(core, plaque_id):
    return core['inventory']['itemsById']['artifact:deck-of-many-things'][
        'deckProfile']['effectsByCardId'][plaque_id]


if __name__ == '__main__':
    unittest.main()
