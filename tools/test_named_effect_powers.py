import json
from copy import deepcopy
import unittest

from tools.item_command_word import speak_command_word
from tools.composed_items import register_magic_loot
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.magic_item_creation import preview_creation
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


def battle():
    encounter, _ = start_next_turn(new_encounter(['hero']))
    return encounter


def base_sheet(history, state, actor='hero'):
    scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)
    return derive_sheet(CORE, history, 'human', scores, inventory_state=state, actor_id=actor)


class TranscriptionTest(unittest.TestCase):
    """The 18 previously reference-only named abilities are typed payloads."""

    @classmethod
    def setUpClass(cls):
        # A private copy of the catalog: bind_traits writes derived records
        # into the dict it is given, and the shared parsed core must stay
        # clean for the rest of the process.
        cls.effects = deepcopy(CORE['inventory']['magicItemCreation']['effectsById'])
        cls.spell_ids = {spell['id'] for spell in CORE['magic']['spells']}

    NAMED = ('armor-animated', 'armor-arrow-catching', 'armor-arrow-deflection', 'armor-bashing',
             'armor-blinding', 'armor-etherealness', 'armor-glamered', 'armor-reflecting',
             'armor-undead-controlling', 'armor-wild', 'weapon-brilliant-energy', 'weapon-dancing',
             'weapon-defending', 'weapon-ki-focus', 'weapon-returning', 'weapon-spell-storing')

    def test_every_named_ability_is_now_typed(self):
        reference = [key for key, row in self.effects.items() if row.get('status') == 'reference']
        self.assertEqual(reference, ['armor-fortification', 'armor-spell-resistance'],
                         'only the tier-selector prose rows stay reference')
        for key, row in self.effects.items():
            if row.get('tierVariantsById'):
                self.assertTrue(set(row['tierVariantsById'].values()) <= set(self.effects), key)
        for key in self.NAMED:
            self.assertEqual(self.effects[key]['status'], 'typed', key)
            self.assertIn('combatProfile', self.effects[key], key)

    def test_prerequisite_spells_exist_and_construction_lines_match(self):
        for key, row in self.effects.items():
            for spell_id in list(row.get('requiredSpellIds', ())) + list(row.get('requiredAnySpellIds', ())):
                self.assertIn(spell_id, self.spell_ids, f'{key}: {spell_id}')
        self.assertEqual(self.effects['armor-animated']['requiredSpellIds'], ['animate-objects'])
        self.assertEqual(self.effects['armor-arrow-catching']['requiredSpellIds'], ['entropic-shield'])
        self.assertEqual(self.effects['armor-arrow-deflection']['requiredSpellIds'], ['shield'])
        self.assertEqual(self.effects['armor-bashing']['requiredSpellIds'], ['bulls-strength'])
        self.assertEqual(self.effects['armor-blinding']['requiredSpellIds'], ['searing-light'])
        self.assertEqual(self.effects['armor-etherealness']['requiredSpellIds'], ['ethereal-jaunt'])
        self.assertEqual(self.effects['armor-glamered']['requiredSpellIds'], ['disguise-self'])
        self.assertEqual(self.effects['armor-reflecting']['requiredSpellIds'], ['spell-turning'])
        self.assertEqual(self.effects['armor-undead-controlling']['requiredSpellIds'], ['control-undead'])
        self.assertEqual(self.effects['armor-wild']['requiredSpellIds'], ['baleful-polymorph'])
        self.assertEqual(self.effects['weapon-brilliant-energy']['requiredSpellIds'],
                         ['gaseous-form', 'continual-flame'])
        self.assertEqual(self.effects['weapon-dancing']['requiredSpellIds'], ['animate-objects'])
        self.assertEqual(self.effects['weapon-defending']['requiredAnySpellIds'], ['shield', 'shield-of-faith'])
        self.assertEqual(self.effects['weapon-returning']['requiredSpellIds'], ['telekinesis'])

    def test_creator_requirements_from_prose(self):
        self.assertEqual(self.effects['weapon-ki-focus']['requiredCreatorClassId'], 'monk')
        self.assertEqual(self.effects['weapon-spell-storing']['requiredCreatorCasterLevel'], 12)
        self.assertEqual(self.effects['armor-blinding']['combatProfile']['dailyUsesPerDay'], 2)
        self.assertEqual(self.effects['armor-undead-controlling']['combatProfile']['controlledUndeadHdPerDay'], 26)
        self.assertEqual(self.effects['weapon-brilliant-energy']['combatProfile']['emitsLightRadiusFt'], 20)
        self.assertEqual(self.effects['weapon-dancing']['combatProfile']['dance']['durationRounds'], 4)
        self.assertEqual(self.effects['weapon-spell-storing']['combatProfile']['storedSpell']['maximumLevel'], 3)

    def test_prose_numbers_are_guards_not_inventions(self):
        with self.assertRaisesRegex(ValueError, 'armor-blinding'):
            self.effects['armor-blinding']['description'] = 'flashes'
            from tools.magic_item_traits import bind_traits
            bind_traits(self.effects, lambda text: text)
            del self.effects['armor-blinding']['description']

    def test_named_abilities_compose_and_price_like_typed_families(self):
        preview = preview_creation(CORE, base_item_id='weapon:longsword', recipe_id='magic-weapon',
                                   effect_ids=('weapon-defending', 'weapon-enhancement-1'),
                                   creator=dict(casterLevel=8, featIds=['craft-magic-arms-and-armor'],
                                                classIds=['wizard'], availableSpellIds=['shield']),
                                   acquisition='craft', base_facts={'masterwork': True, 'steelWeapon': True})
        self.assertEqual(preview['status'], 'composition-eligible')
        quote = preview['priceQuote']
        # Defending (+1) on a +1 weapon: effective bonus 2 → 8,000 gp magic base.
        self.assertEqual((quote['marketPriceCp'], quote['workDays'], quote['xp']), (831500, 8, 320))

    def test_ki_focus_requires_a_monk_creator(self):
        monk = dict(casterLevel=8, featIds=['craft-magic-arms-and-armor'], classIds=['monk'],
                    availableSpellIds=['shield'])
        not_monk = dict(monk, classIds=['wizard'])
        common = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
                      effect_ids=('weapon-ki-focus',), acquisition='craft',
                      base_facts={'masterwork': True, 'steelWeapon': True})
        common = dict(common, effect_ids=('weapon-ki-focus', 'weapon-enhancement-1'))
        preview = preview_creation(CORE, creator=monk, **common)
        self.assertEqual(preview['status'], 'composition-eligible')
        preview = preview_creation(CORE, creator=not_monk, **common)
        self.assertIn('creator-class-required', preview['blockerIds'])

    def test_spell_storing_requires_a_twelfth_level_creator(self):
        common = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
                      effect_ids=('weapon-spell-storing', 'weapon-enhancement-1'), acquisition='craft',
                      base_facts={'masterwork': True, 'steelWeapon': True})
        preview = preview_creation(CORE, creator=dict(casterLevel=16, featIds=['craft-magic-arms-and-armor'],
                                                      classIds=['wizard'], availableSpellIds=[]), **common)
        self.assertEqual(preview['status'], 'composition-eligible')
        preview = preview_creation(CORE, creator=dict(casterLevel=10, featIds=['craft-magic-arms-and-armor'],
                                                      classIds=['wizard'], availableSpellIds=[]), **common)
        self.assertIn('creator-caster-level-too-low', preview['blockerIds'])


class DefendingConsumerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        state = new_inventory()
        cls.base_instance = None
        state, cls.base_instance = register_magic_loot(
            CORE, state, dict(kind='carrier', actorId='hero'), owner_id='hero',
            base_item_id='weapon:longsword', effect_ids=['weapon-enhancement-2', 'weapon-defending'],
            base_facts={'masterwork': True, 'steelWeapon': True})
        cls.state = equip_item(CORE, state, 'hero', cls.base_instance, hand='primary', held=True)
        cls.history = replay_level_history(CORE, ['fighter'] * 6)
        cls.definition_id = cls.state['itemsByInstanceId'][cls.base_instance]['itemId']

    def project(self, state):
        sheet = base_sheet(self.history, state)
        return next(line for line in sheet['attacks'] if line['instanceId'] == self.base_instance)

    def test_full_bonus_without_allocation(self):
        line = self.project(self.state)
        self.assertEqual(line['breakdown']['effects'], 2)  # the +2 enhancement, nothing else

    def test_allocation_moves_enhancement_to_ac(self):
        state = json.loads(json.dumps(self.state))
        state['itemsByInstanceId'][self.base_instance]['state']['defendingAcAllocation'] = 1
        line = self.project(state)
        sheet = base_sheet(self.history, state)
        normal = sheet['ac']['normal']['total']
        plain = self.project(self.state)
        self.assertEqual(plain['breakdown']['effects'] - line['breakdown']['effects'], 1)
        self.assertEqual(normal - base_sheet(self.history, self.state)['ac']['normal']['total'], 1)

    def test_allocation_is_bounded_by_the_enhancement_bonus(self):
        state = json.loads(json.dumps(self.state))
        state['itemsByInstanceId'][self.base_instance]['state']['defendingAcAllocation'] = 3
        with self.assertRaisesRegex(ValueError, 'from 0 to 2'):
            self.project(state)


class ArrowCatchingConsumerTest(unittest.TestCase):
    def test_deflection_versus_ranged_and_command_word_deactivation(self):
        state = new_inventory()
        state, shield_instance = register_magic_loot(
            CORE, state, dict(kind='carrier', actorId='hero'), owner_id='hero',
            base_item_id='armor:shield-heavy-steel', effect_ids=['armor-enhancement-1', 'armor-arrow-catching'],
            base_facts={'masterwork': True})
        state = equip_item(CORE, state, 'hero', shield_instance, hand='offhand')
        history = replay_level_history(CORE, ['fighter'])
        sheet = base_sheet(history, state)
        self.assertEqual(sheet['itemDefenses']['deflectionVsRangedAc'], 1)
        encounter = battle()
        state, _, _ = speak_command_word(CORE, state, encounter, 'hero', shield_instance,
                                         attempt_id='off', power_id='armor-arrow-catching', toggle=False,
                                         caller_provokes=True)
        sheet = base_sheet(history, state)
        self.assertEqual(sheet['itemDefenses']['deflectionVsRangedAc'], 0)
        state, _, _ = speak_command_word(CORE, state, encounter, 'hero', shield_instance,
                                         attempt_id='on', power_id='armor-arrow-catching', toggle=True,
                                         caller_provokes=True)
        self.assertEqual(base_sheet(history, state)['itemDefenses']['deflectionVsRangedAc'], 1)


class BlindingActivationTest(unittest.TestCase):
    def test_twice_per_day_flash_through_the_generic_engine(self):
        state = new_inventory()
        state, armor_instance = register_magic_loot(
            CORE, state, dict(kind='carrier', actorId='hero'), owner_id='hero',
            base_item_id='armor:chainmail', effect_ids=['armor-enhancement-1', 'armor-blinding'],
            base_facts={'masterwork': True})
        state = equip_item(CORE, state, 'hero', armor_instance)
        facts = dict(caller_action='standard', caller_provokes=True, daily_limit=2, day_id=1)
        state, _, _ = speak_command_word(CORE, state, battle(), 'hero', armor_instance,
                                         attempt_id='flash-1', power_id='armor-blinding', **facts)
        state, _, _ = speak_command_word(CORE, state, battle(), 'hero', armor_instance,
                                         attempt_id='flash-2', power_id='armor-blinding', **facts)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, state, battle(), 'hero', armor_instance,
                               attempt_id='flash-3', power_id='armor-blinding', **facts)


if __name__ == '__main__':
    unittest.main()
