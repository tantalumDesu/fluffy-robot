import copy
import json
import unittest

from tools.derived_stats import derive_sheet, wearer_gate_matches
from tools.item_custody import add_item, equip_item, new_inventory, unequip_item
from tools.item_command_word import speak_command_word
from tools.game_time import new_encounter, start_next_turn
from tools.level_history import replay_level_history
from tools.vocab_items import link_vocab_items
from tools.core_cache import load_core
from tools.organize_core import canon_path

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']

STONE_IDS = ('magic:wondrous:ioun-stone-clear-spindle',
             'magic:wondrous:ioun-stone-iridescent-spindle',
             'magic:wondrous:ioun-stone-pearly-white-spindle',
             'magic:wondrous:ioun-stone-dark-blue-rhomboid',
             'magic:wondrous:ioun-stone-orange',
             'magic:wondrous:ioun-stone-pale-lavender-ellipsoid',
             'magic:wondrous:ioun-stone-lavender-and-green-ellipsoid')
VOCAB_IDS = STONE_IDS + (
    'magic:wondrous:ioun-stone-vibrant-purple-prism',
    'magic:wondrous:cloak-of-arachnida',
    'magic:wondrous:belt-of-dwarvenkind',
    'magic:wondrous:robe-of-the-archmagi',
    'magic:wondrous:golem-manual-clay',
    'magic:wondrous:golem-manual-flesh',
    'magic:wondrous:golem-manual-iron',
    'magic:wondrous:golem-manual-stone',
    'magic:wondrous:golem-manual-greater-stone')


def unlinked_definitions():
    """Pristine (pre-linker) shapes for the guarded re-link tests."""
    definitions = {}
    for item_id in VOCAB_IDS:
        definition = copy.deepcopy(ITEMS[item_id])
        for key in ('itemGrants', 'orbitProfile', 'stayReason', 'allowedSlotIds',
                    'commandWordPowers', 'timedPower', 'absorptionProfile',
                    'charismaInteractionProfile', 'varietyTable', 'misalignedWearerProfile',
                    'craftingContext', 'containedSpells'):
            definition.pop(key, None)
        definition['resolution'] = 'reference-only'
        definitions[item_id] = definition
    return definitions


def relink(definitions, text_override=None):
    if text_override is not None:
        text = text_override
    else:
        with open(canon_path('WONDROUS ITEMS.txt'), encoding='utf-8') as handle:
            text = handle.read().splitlines()
    link_vocab_items(definitions, lambda file: text, lambda file, **anchor: {'file': file, **anchor})


class VocabLinkingTest(unittest.TestCase):
    """The vocabulary batch: fifteen items type, the vibrant purple stays reference."""

    def test_fifteen_items_type_and_one_stays_reference(self):
        # The vibrant purple prism joined the typed set on the shared
        # store/expend machine (tools/spell_storing.py).
        for item_id in VOCAB_IDS:
            self.assertEqual(ITEMS[item_id]['resolution'], 'supported-workflow', item_id)

    def test_the_orbiting_stones_carry_the_confirmed_orbit_gate(self):
        for item_id in STONE_IDS:
            definition = ITEMS[item_id]
            self.assertEqual(definition['orbitProfile'],
                             dict(maxDistanceFt=3, requiresActiveOrbit=True), item_id)
            for grant in definition['itemGrants']:
                self.assertEqual(grant['requiresAssignment'], {'iounOrbitConfirmed': True}, item_id)
                self.assertEqual(grant['scope'], 'possessed', item_id)

    def test_the_source_guards_fire_on_changed_prose(self):
        cases = (
            # A changed ioun-stones intro sentence.
            'takes up a circling orbit 1d3 feet from her head',
            # A changed footnote paragraph.
            'ring of regeneration',
            # A changed cloak sentence.
            'placed upon her',
            # A changed belt sentence.
            'dealing with dwarves',
            # A changed robe sentence.
            'good alignment',
            # A changed manual sentence.
            'craft the golem\'s body',
        )
        for needle in cases:
            with self.assertRaises(ValueError, msg=needle):
                with open(canon_path('WONDROUS ITEMS.txt'), encoding='utf-8') as handle:
                    text = handle.read().splitlines()
                text = [row.replace(needle, 'the wording changed entirely') for row in text]
                relink(unlinked_definitions(), text)

    def test_a_changed_variant_row_refuses_the_stone(self):
        definitions = unlinked_definitions()
        definitions['magic:wondrous:ioun-stone-clear-spindle']['variantText'] = 'Sustains food'
        with self.assertRaisesRegex(ValueError, 'ioun-stone-clear-spindle'):
            relink(definitions)

    def test_the_relink_is_idempotent_on_pristine_copies(self):
        definitions = unlinked_definitions()
        relink(definitions)
        for item_id in STONE_IDS:
            self.assertEqual(len(definitions[item_id]['itemGrants']), 1, item_id)
        self.assertEqual(len(definitions['magic:wondrous:cloak-of-arachnida']['itemGrants']), 3)
        self.assertEqual(len(definitions['magic:wondrous:belt-of-dwarvenkind']['itemGrants']), 7)
        self.assertEqual(len(definitions['magic:wondrous:robe-of-the-archmagi']['itemGrants']), 6)

    def test_the_golem_manuals_carry_their_crafting_context(self):
        expectations = {
            'magic:wondrous:golem-manual-clay': dict(golem='clay', bonus=2, xp=1540, spells=4,
                                                     creatorLevel=11, price='12,000 gp'),
            'magic:wondrous:golem-manual-flesh': dict(golem='flesh', bonus=1, xp=780, spells=4,
                                                      creatorLevel=8, price='8,000 gp'),
            'magic:wondrous:golem-manual-iron': dict(golem='iron', bonus=4, xp=5600, spells=4,
                                                     creatorLevel=16, price='35,000 gp'),
            'magic:wondrous:golem-manual-stone': dict(golem='stone', bonus=3, xp=3400, spells=4,
                                                      creatorLevel=14, price='22,000 gp'),
            'magic:wondrous:golem-manual-greater-stone': dict(golem='greater stone', bonus=3,
                                                              xp=7640, spells=4, creatorLevel=16,
                                                              price='44,000 gp'),
        }
        for item_id, want in expectations.items():
            context = ITEMS[item_id]['craftingContext']
            self.assertEqual(context['golem'], want['golem'], item_id)
            self.assertEqual(context['craftCheckBonus']['amount'], 5, item_id)
            self.assertEqual(context['craftCheckBonus']['bonusType'], 'competence', item_id)
            self.assertEqual(context['casterLevelBonus']['amount'], want['bonus'], item_id)
            self.assertEqual(context['suppliesXp']['amount'], want['xp'], item_id)
            self.assertEqual(len(context['containedSpells'] if 'containedSpells' in context
                                 else ITEMS[item_id]['containedSpells']), want['spells'], item_id)
            self.assertEqual(context['creatorCasterLevel'], want['creatorLevel'], item_id)
            self.assertIn(want['price'], context['priceText'], item_id)
            self.assertTrue(context['grantsCraftConstructFeat'], item_id)
            self.assertTrue(context['completion']['consumed'], item_id)
            self.assertIn('ashes', context['completion']['ashes'], item_id)
            self.assertIn('spell trigger', context['spellTriggerOnly'], item_id)

    def test_the_robe_misalignment_profile_matches_its_prose(self):
        profile = ITEMS['magic:wondrous:robe-of-the-archmagi']['misalignedWearerProfile']
        levels = {(row['robeVariety'], row['wearerAlignment']): row['levels']
                  for row in profile['negativeLevelsByCase']}
        self.assertEqual(levels, {('white', 'evil'): 3, ('black', 'good'): 3,
                                  ('gray', 'evil'): 2, ('gray', 'good'): 2,
                                  ('white', 'neutral'): 2, ('black', 'neutral'): 2})
        self.assertTrue(profile['neverResultsInLostLevels'])
        self.assertTrue(profile['remainWhileWorn'])
        self.assertIn('restoration', profile['cannotBeOvercome'])

    def test_the_belt_charisma_table_is_a_fact_not_a_modifier(self):
        profile = ITEMS['magic:wondrous:belt-of-dwarvenkind']['charismaInteractionProfile']
        self.assertEqual([(row['dealWith'], row['amount']) for row in profile['table']],
                         [('dwarves', 4), ('gnomes', 2), ('halflings', 2),
                          ('anyone else', -2)])
        self.assertEqual(profile['bonusType'], 'competence')


class VocabSheetTest(unittest.TestCase):
    """Sheet-level behavior of the vocabulary grants and their gates."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.fighter = replay_level_history(CORE, ['fighter'])
        cls.wizard = replay_level_history(CORE, ['wizard'])
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def sheet(self, state, history, *, ranks=None, race='human'):
        return derive_sheet(self.core, history, race, self.scores, inventory_state=state,
                            actor_id='hero', skill_ranks=ranks or {})

    def carried(self, item_id, instance_id=None):
        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:' + item_id
                              if ':' not in item_id else item_id,
                              dict(kind='carrier', actorId='hero'),
                              instance_id=instance_id, owner_id='hero')
        return state, key

    def orbit(self, slug):
        state, key = self.carried(slug)
        return equip_item(self.core, state, 'hero', key, iounOrbitConfirmed=True)

    def test_the_sustaining_stones_feed_the_sustenance_fact(self):
        plain = self.sheet(new_inventory(), self.wizard)['itemGrantFacts']
        self.assertEqual(plain, {})
        sheet = self.sheet(self.orbit('ioun-stone-clear-spindle'), self.wizard)
        self.assertEqual(sheet['itemGrantFacts']['sustenance'], {'noFoodOrWater': True})
        sheet = self.sheet(self.orbit('ioun-stone-iridescent-spindle'), self.wizard)
        self.assertEqual(sheet['itemGrantFacts']['sustenance'], {'noAir': True})

    def test_the_pearly_white_regenerates_only_damage_taken_while_used(self):
        sheet = self.sheet(self.orbit('ioun-stone-pearly-white-spindle'), self.wizard)
        regen = sheet['itemGrantFacts']['hitPointRegeneration']
        self.assertEqual((regen['hitPointsPerHour'], regen['onlyDamageTakenWhileUsed']), (1, True))
        self.assertEqual(regen['sources'],
                         ['magic:wondrous:ioun-stone-pearly-white-spindle:regeneration'])
        # Carried but not orbiting: nothing applies.
        state, _ = self.carried('ioun-stone-pearly-white-spindle')
        self.assertEqual(self.sheet(state, self.wizard)['itemGrantFacts'], {})

    def test_the_dark_blue_rhomboid_grants_alertness(self):
        ranks = {'listen': 1, 'spot': 1}
        plain = self.sheet(new_inventory(), self.fighter, ranks=ranks)
        sheet = self.sheet(self.orbit('ioun-stone-dark-blue-rhomboid'), self.fighter, ranks=ranks)
        self.assertEqual(sheet['itemGrantFacts']['grantedFeatIds'], ['alertness'])
        self.assertEqual(sheet['skillTotals']['listen'] - plain['skillTotals']['listen'], 2)
        self.assertEqual(sheet['skillTotals']['spot'] - plain['skillTotals']['spot'], 2)

    def test_the_orange_prism_records_a_caster_level_bonus(self):
        sheet = self.sheet(self.orbit('ioun-stone-orange'), self.wizard)
        self.assertEqual(sheet['itemGrantFacts']['casterLevelBonus'], 1)

    def test_the_lavender_stones_absorb_with_their_burnout_clocks(self):
        sheet = self.sheet(self.orbit('ioun-stone-pale-lavender-ellipsoid'), self.wizard)
        row, = sheet['itemGrantFacts']['spellAbsorption']
        self.assertEqual((row['maxSpellLevel'], row['burnOutAfterSpellLevels'],
                          row['requiresReadiedAction'], row['cannotEmpower']), (4, 20, True, True))
        self.assertEqual(row['like'], 'magic:rods:absorption')
        sheet = self.sheet(self.orbit('ioun-stone-lavender-and-green-ellipsoid'), self.wizard)
        row, = sheet['itemGrantFacts']['spellAbsorption']
        self.assertEqual((row['maxSpellLevel'], row['burnOutAfterSpellLevels']), (8, 50))

    def test_the_cloak_climbs_and_moves_through_webs(self):
        plain = self.sheet(new_inventory(), self.wizard)
        state, key = self.carried('cloak-of-arachnida')
        worn = equip_item(self.core, state, 'hero', key, slotId='shoulders')
        sheet = self.sheet(worn, self.wizard)
        self.assertEqual(sheet['speedsById']['climb'], 20)
        self.assertEqual(plain['speedsById'].get('climb'), None)
        facts = sheet['itemGrantFacts']
        self.assertEqual(facts['immunities'], ['web-entrapment'])
        self.assertEqual(facts['webMovement'], {'speedMultiple': 0.5})
        # Off the shoulders: the climb and the immunity stop.
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key), self.wizard)['itemGrantFacts'],
                         {})

    def test_the_cloak_casts_web_once_per_day(self):
        state, key = self.carried('cloak-of-arachnida')
        worn = equip_item(self.core, state, 'hero', key, slotId='shoulders')
        encounter, _ = start_next_turn(new_encounter(['hero']))
        _, _, receipt = speak_command_word(CORE, worn, encounter, 'hero', key, attempt_id='web1',
                                           power_id='web', caller_action='standard',
                                           caller_provokes=False, daily_limit=1, day_id=1)
        self.assertEqual(receipt['usage']['usesRemaining'], 0)
        payload = ITEMS['magic:wondrous:cloak-of-arachnida']['commandWordPowers'][0]['payload']
        self.assertEqual((payload['spellId'], payload['casterLevel']), ('web', 6))

    def test_the_cloak_poison_bonus_only_bites_on_spider_venom(self):
        state, key = self.carried('cloak-of-arachnida')
        worn = equip_item(self.core, state, 'hero', key, slotId='shoulders')
        sheet = self.sheet(worn, self.wizard)
        # The +2 luck bonus is conditional (spider poison), so the flat save
        # totals never move and the row carries its requires key.
        self.assertEqual(sheet['itemGrantFacts'].get('grantedFeatIds'), None)
        row = next(g for g in ITEMS['magic:wondrous:cloak-of-arachnida']['itemGrants']
                   if g['modifier'].get('statId') == 'save:fort')
        self.assertEqual(row['modifier']['requires'], {'saveAgainst': 'poison'})
        self.assertEqual(row['modifier']['poisonSource'], 'spiders')

    def test_the_belt_teaches_dwarven_to_any_wearer(self):
        state, key = self.carried('belt-of-dwarvenkind')
        worn = equip_item(self.core, state, 'hero', key, slotId='waist')
        sheet = self.sheet(worn, self.fighter)
        self.assertEqual(sheet['itemGrantFacts']['grantedLanguages'],
                         [{'languageId': 'dwarven', 'literacy': True}])
        # A dwarf keeps the language but gains none of the dwarf-shaped boons.
        dwarf = self.sheet(worn, self.fighter, race='dwarf')
        self.assertEqual(dwarf['itemGrantFacts']['grantedLanguages'],
                         [{'languageId': 'dwarven', 'literacy': True}])
        self.assertNotIn('grantedTraits', dwarf['itemGrantFacts'])

    def test_the_belt_boons_belong_to_non_dwarves(self):
        plain = self.sheet(new_inventory(), self.fighter)
        state, key = self.carried('belt-of-dwarvenkind')
        worn = equip_item(self.core, state, 'hero', key, slotId='waist')
        sheet = self.sheet(worn, self.fighter)
        self.assertEqual(sheet['senses'].get('darkvisionFt'), 60)
        self.assertEqual(sheet['abilityScores']['con'], plain['abilityScores']['con'] + 2)
        self.assertEqual(sheet['itemGrantFacts']['grantedTraits'][0]['traitId'], 'stonecunning')
        dwarf = self.sheet(worn, self.fighter, race='dwarf')
        # The dwarf's own senses stand; the belt adds nothing dwarven.
        self.assertEqual(dwarf['abilityScores']['con'], 10)
        dwarf_bare = self.sheet(new_inventory(), self.fighter, race='dwarf')
        self.assertEqual(dwarf['senses'], dwarf_bare['senses'])

    def test_the_belt_resistance_rows_follow_the_conditional_save_convention(self):
        plain = self.sheet(new_inventory(), self.fighter)
        state, key = self.carried('belt-of-dwarvenkind')
        worn = equip_item(self.core, state, 'hero', key, slotId='waist')
        sheet = self.sheet(worn, self.fighter)
        # The flat saves move only by the Constitution grant (+1 fort); the
        # conditional rows (poison / spells / spell-like) never add to flat
        # totals — the same convention as the dwarf's racial rows.
        self.assertEqual((sheet['saves']['fort'] - plain['saves']['fort'],
                          sheet['saves']['ref'] - plain['saves']['ref'],
                          sheet['saves']['will'] - plain['saves']['will']), (1, 0, 0))
        rows = [g['modifier'] for g in ITEMS['magic:wondrous:belt-of-dwarvenkind']['itemGrants']
                if g['modifier'].get('statId') == 'save']
        self.assertEqual(sorted(row['requires']['saveAgainst'] for row in rows),
                         ['poison', 'spell', 'spell-like-ability'])
        self.assertTrue(all(row['bonusType'] == 'resistance' for row in rows))

    def test_the_robe_powers_need_an_arcane_tradition(self):
        plain_wizard = self.sheet(new_inventory(), self.wizard)
        plain_fighter = self.sheet(new_inventory(), self.fighter)
        state, key = self.carried('robe-of-the-archmagi')
        worn = equip_item(self.core, state, 'hero', key, slotId='body')
        wizard = self.sheet(worn, self.wizard)
        self.assertEqual(wizard['ac']['normal']['total'], plain_wizard['ac']['normal']['total'] + 5)
        self.assertEqual(wizard['itemDefenses']['spellResistance'], 18)
        self.assertEqual(wizard['saves']['fort'] - plain_wizard['saves']['fort'], 4)
        self.assertEqual(wizard['saves']['will'] - plain_wizard['saves']['will'], 4)
        self.assertEqual(wizard['saves']['ref'] - plain_wizard['saves']['ref'], 4)
        fighter = self.sheet(worn, self.fighter)
        self.assertEqual(fighter['ac']['normal']['total'], plain_fighter['ac']['normal']['total'])
        self.assertEqual(fighter['itemDefenses']['spellResistance'], 0)
        self.assertEqual(fighter['itemGrantFacts'], {})
        # The enhancement bonus on caster level checks to overcome SR is a row.
        rows = [g['modifier'] for g in ITEMS['magic:wondrous:robe-of-the-archmagi']['itemGrants']
                if g['modifier'].get('statId') == 'caster-level-check-vs-sr']
        self.assertEqual(rows[0]['amount'], 2)
        self.assertEqual(rows[0]['bonusType'], 'enhancement')

    def test_the_wearer_gate_refuses_and_admits(self):
        self.assertTrue(wearer_gate_matches(CORE, {}, None, 'human'))
        self.assertFalse(wearer_gate_matches(CORE, {}, {'notRaceId': 'dwarf'}, 'dwarf'))
        self.assertTrue(wearer_gate_matches(CORE, {}, {'notRaceId': 'dwarf'}, 'human'))
        self.assertTrue(wearer_gate_matches(CORE, dict(classLevels={'wizard': 3}),
                                            {'casterTradition': 'arcane'}, 'human'))
        self.assertFalse(wearer_gate_matches(CORE, dict(classLevels={'cleric': 3}),
                                             {'casterTradition': 'arcane'}, 'human'))
        self.assertFalse(wearer_gate_matches(CORE, dict(classLevels={}),
                                             {'casterTradition': 'arcane'}, 'human'))


if __name__ == '__main__':
    unittest.main()
