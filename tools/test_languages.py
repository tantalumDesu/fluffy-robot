"""Language knowledge: race, Intelligence bonus, class grants, purchases, illiteracy."""
import json
import unittest

from tools.organize_core import PATH
from tools.languages import (check_bonus_language_selection, class_languages, character_languages,
                             known_languages, language_catalog, literacy_status,
                             race_languages, starting_bonus_languages)
from tools.level_choices import record_level_choices
from tools.derived_stats import derive_sheet, sheet_inputs
from tools.level_history import replay_level_history


class LanguageCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_catalog_flags_secret_languages(self):
        catalog = language_catalog(self.core)
        self.assertEqual(catalog['Druidic']['secret'], True)
        self.assertEqual(catalog['Draconic']['alphabet'], 'Draconic')
        self.assertFalse(any(row['secret'] for name, row in catalog.items() if name != 'Druidic'))

    def test_race_language_data(self):
        elf = race_languages(self.core, 'elf')
        self.assertEqual(elf['automatic'], ['Common', 'Elven'])
        self.assertIn('Draconic', elf['bonus'])
        self.assertFalse(elf['anyBonus'])
        human = race_languages(self.core, 'human')
        self.assertEqual(human['automatic'], ['Common'])
        self.assertEqual(human['bonus'], [])
        self.assertTrue(human['anyBonus'])

    def test_class_language_grants(self):
        granted = class_languages(self.core, {'druid': 1, 'barbarian': 2})
        self.assertEqual(list(granted), ['Druidic'])
        self.assertEqual(granted['Druidic']['file'], 'DRUID.txt')
        self.assertEqual(class_languages(self.core, {'barbarian': 5}), {})
        granted = class_languages(self.core, {'epic-druid': 3})
        self.assertEqual(list(granted), ['Druidic'])

    def test_starting_bonus_language_count(self):
        self.assertEqual(starting_bonus_languages(8), 0)
        self.assertEqual(starting_bonus_languages(10), 0)
        self.assertEqual(starting_bonus_languages(12), 1)
        self.assertEqual(starting_bonus_languages(18), 4)

    def test_bonus_language_selection_validation(self):
        checked = check_bonus_language_selection(self.core, 'elf', 12, ['draconic'])
        self.assertEqual(checked, ['Draconic'])
        with self.assertRaisesRegex(ValueError, 'exactly 1'):
            check_bonus_language_selection(self.core, 'elf', 12, [])
        with self.assertRaisesRegex(ValueError, 'exactly 2'):
            check_bonus_language_selection(self.core, 'elf', 14, ['Draconic', 'Gnoll', 'Gnome'])
        with self.assertRaisesRegex(ValueError, 'not on the elf bonus language list'):
            check_bonus_language_selection(self.core, 'elf', 12, ['Abyssal'])
        # An automatic language is not a bonus option.
        with self.assertRaisesRegex(ValueError, 'not on the elf bonus language list'):
            check_bonus_language_selection(self.core, 'elf', 12, ['Elven'])
        with self.assertRaisesRegex(ValueError, 'distinct'):
            check_bonus_language_selection(self.core, 'elf', 14, ['Draconic', 'draconic'])
        self.assertEqual(check_bonus_language_selection(self.core, 'elf', 14, ['Draconic', 'Gnoll']),
                         ['Draconic', 'Gnoll'])
        # "Any" races take any catalog language except secret ones.
        self.assertEqual(check_bonus_language_selection(self.core, 'human', 12, ['Abyssal']), ['Abyssal'])
        with self.assertRaisesRegex(ValueError, 'Secret languages'):
            check_bonus_language_selection(self.core, 'human', 12, ['Druidic'])
        with self.assertRaisesRegex(ValueError, 'Unknown bonus language'):
            check_bonus_language_selection(self.core, 'human', 12, ['Drow Sign Language'])
        # List-restricted races may pick languages beyond the Common table.
        self.assertEqual(check_bonus_language_selection(self.core, 'drow', 12, ['Drow Sign Language']),
                         ['Drow Sign Language'])
        # A zero bonus allows only the empty choice.
        self.assertEqual(check_bonus_language_selection(self.core, 'elf', 10, []), [])
        with self.assertRaisesRegex(ValueError, 'exactly 0'):
            check_bonus_language_selection(self.core, 'elf', 10, ['Draconic'])


class KnownLanguagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_categorized_spoken_union(self):
        state = known_languages(self.core, 'elf', {'wizard': 1, 'druid': 1},
                                {'speak-language:gnoll': 1}, bonus_languages=['Draconic'])
        self.assertEqual(state['race'], ['Common', 'Elven'])
        self.assertEqual(state['intBonus'], ['Draconic'])
        self.assertEqual(state['class'], ['Druidic'])
        self.assertEqual(state['purchased'], ['Gnoll'])
        self.assertEqual(state['spoken'], ['Common', 'Elven', 'Draconic', 'Druidic', 'Gnoll'])
        self.assertEqual(state['literacy'], 'literate')

    def test_purchased_display_names(self):
        state = known_languages(self.core, 'human', {'bard': 1}, {'speak-language:celestial': 1})
        self.assertEqual(state['purchased'], ['Celestial'])
        state = known_languages(self.core, 'human', {'bard': 1},
                                {'speak-language:drow-sign-language': 1})
        self.assertEqual(state['purchased'], ['Drow Sign Language'])

    def test_literacy_states(self):
        self.assertEqual(literacy_status(self.core, {'barbarian': 3}), 'illiterate')
        self.assertEqual(literacy_status(self.core, {'barbarian': 3}, True), 'literate')
        self.assertEqual(literacy_status(self.core, {'barbarian': 3, 'fighter': 1}), 'literate')
        self.assertEqual(literacy_status(self.core, {'fighter': 2}), 'literate')
        self.assertEqual(literacy_status(self.core, {}), 'literate')

    def test_character_wrapper(self):
        character = dict(classChoices=['barbarian', 'barbarian'],
                         skillRanks={'speak-language:draconic': 1},
                         bonusLanguages=['Gnoll'], literacyPurchased=True)
        state = character_languages(self.core, character, 'half-orc')
        self.assertEqual(state['intBonus'], ['Gnoll'])
        self.assertEqual(state['purchased'], ['Draconic'])
        self.assertEqual(state['literacy'], 'literate')
        legacy = dict(classChoices=['barbarian'], skillRanks={})
        state = character_languages(self.core, legacy, 'half-orc')
        self.assertEqual(state['intBonus'], [])
        self.assertEqual(state['literacy'], 'illiterate')


class LanguageChoicesTest(unittest.TestCase):
    """record_level_choices records bonus languages and literacy purchases."""

    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_bonus_languages_recorded_at_first_level(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=12))
        choices = dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                       featChoices=[{'featId': 'toughness'}], bonusLanguages=['Gnoll'])
        result = record_level_choices(core, actor, 'half-orc', class_id='fighter', choices=choices)
        self.assertEqual(result['bonusLanguages'], ['Gnoll'])
        self.assertEqual(result['levelGrantsByLevel']['1']['bonusLanguages'], ['Gnoll'])
        state = character_languages(core, result, 'half-orc')
        self.assertEqual(state['spoken'], ['Common', 'Orc', 'Gnoll'])

    def test_bonus_language_count_and_later_levels_enforced(self):
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=12))
        choices = dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                       featChoices=[{'featId': 'toughness'}])
        with self.assertRaisesRegex(ValueError, 'exactly 1'):
            record_level_choices(self.core, actor, 'half-orc', class_id='fighter', choices=choices)
        with self.assertRaisesRegex(ValueError, 'not on the half-orc bonus'):
            record_level_choices(self.core, actor, 'half-orc', class_id='fighter',
                                 choices=dict(choices, bonusLanguages=['Elven']))
        with self.assertRaisesRegex(ValueError, 'exactly 0'):
            record_level_choices(self.core, dict(actor, abilityScores=dict(con=12, int=10)),
                                 'human', class_id='fighter', choices=dict(choices, bonusLanguages=['Abyssal']))
        recorded = record_level_choices(self.core, actor, 'half-orc', class_id='fighter',
                                        choices=dict(choices, bonusLanguages=['Gnoll']))
        with self.assertRaisesRegex(ValueError, 'first character level'):
            record_level_choices(self.core, recorded, 'half-orc', class_id='fighter', xp_award=1000,
                                 choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                                              featChoices=[], bonusLanguages=['Draconic']))

    def test_illiterate_barbarian_cannot_learn_forgery(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=12))
        choices = dict(hitDieRoll=12, abilityIncreases={}, skillRanks={'forgery': 1},
                       featChoices=[{'featId': 'toughness'}, {'featId': 'skill-focus',
                                    'choices': {'skillId': 'survival'}, 'source': 'racial',
                                    'dmConfirmation': True}],
                       bonusLanguages=['Abyssal'])
        with self.assertRaisesRegex(ValueError, 'Forgery requires the ability to read and write'):
            record_level_choices(core, actor, 'human', class_id='barbarian', choices=choices)
        # Buying literacy with this level's skill points makes the purchase legal.
        choices = dict(choices, skillRanks={'forgery': 1}, literacyPurchased=True)
        result = record_level_choices(core, actor, 'human', class_id='barbarian', choices=choices)
        self.assertTrue(result['literacyPurchased'])
        self.assertEqual(result['skillRanks']['forgery'], 1)

    def test_literacy_purchase_costs_two_skill_points(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=8))
        # Int 8 barbarian budget: (4 - 1) * 4 = 12; twelve class-skill ranks plus the 2-point spend exceeds it.
        choices = dict(hitDieRoll=12, abilityIncreases={}, skillRanks={'climb': 4, 'swim': 4, 'listen': 4},
                       featChoices=[{'featId': 'toughness'}], bonusLanguages=[], literacyPurchased=True)
        with self.assertRaisesRegex(ValueError, 'exceed the level budget'):
            record_level_choices(core, actor, 'half-orc', class_id='barbarian', choices=choices)
        choices = dict(choices, skillRanks={'climb': 2})
        result = record_level_choices(core, actor, 'half-orc', class_id='barbarian', choices=choices)
        self.assertEqual(result['skillRanks']['climb'], 2)
        self.assertTrue(result['levelGrantsByLevel']['1']['literacyPurchased'])

    def test_literacy_rules_are_barbarian_only(self):
        choices = dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                       featChoices=[{'featId': 'toughness'}], bonusLanguages=[],
                       literacyPurchased=True)
        with self.assertRaisesRegex(ValueError, 'Only a barbarian'):
            record_level_choices(self.core, dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=10)),
                                 'half-orc', class_id='fighter', choices=choices)
        literate = record_level_choices(
            self.core, dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=10)),
            'half-orc', class_id='fighter', choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                                                         featChoices=[{'featId': 'toughness'}],
                                                         bonusLanguages=[]))
        with self.assertRaisesRegex(ValueError, 'already literate'):
            record_level_choices(self.core, literate, 'human', class_id='barbarian', xp_award=1000,
                                 choices=dict(hitDieRoll=12, abilityIncreases={}, skillRanks={},
                                              featChoices=[], literacyPurchased=True))

    def test_multiclass_grants_literacy_retroactively(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=10))
        actor = record_level_choices(core, actor, 'human', class_id='barbarian',
                                     choices=dict(hitDieRoll=12, abilityIncreases={}, skillRanks={},
                                                  featChoices=[{'featId': 'toughness'},
                                                               {'featId': 'skill-focus',
                                                                'choices': {'skillId': 'survival'},
                                                                'source': 'racial',
                                                                'dmConfirmation': True}],
                                                  bonusLanguages=[]))
        self.assertEqual(character_languages(core, actor, 'human')['literacy'], 'illiterate')
        actor = record_level_choices(core, actor, 'human', class_id='rogue', xp_award=1000,
                                     choices=dict(hitDieRoll=6, abilityIncreases={}, skillRanks={},
                                                  featChoices=[]))
        self.assertEqual(character_languages(core, actor, 'human')['literacy'], 'literate')
        actor = record_level_choices(core, actor, 'human', class_id='barbarian', xp_award=2000,
                                     choices=dict(hitDieRoll=12, abilityIncreases={}, skillRanks={},
                                                  featChoices=[{'featId': 'toughness'}]))
        self.assertEqual(character_languages(core, actor, 'human')['literacy'], 'literate')

    def test_sheet_projects_language_state(self):
        history = replay_level_history(self.core, ['barbarian', 'barbarian', 'fighter'], xp=3000)
        sheet = derive_sheet(self.core, history, 'half-orc', dict(str=16, dex=12, con=14, int=12, wis=10, cha=8),
                             inputs=sheet_inputs(skill_ranks={'speak-language:gnoll': 1},
                                                 bonus_languages=['Draconic']))
        languages = sheet['languages']
        self.assertEqual(languages['race'], ['Common', 'Orc'])
        self.assertEqual(languages['intBonus'], ['Draconic'])
        self.assertEqual(languages['purchased'], ['Gnoll'])
        self.assertEqual(languages['spoken'], ['Common', 'Orc', 'Draconic', 'Gnoll'])
        self.assertEqual(languages['literacy'], 'literate')
        sheet = derive_sheet(self.core, replay_level_history(self.core, ['barbarian'] * 3, xp=3000),
                             'half-orc', dict(str=16, dex=12, con=14, int=12, wis=10, cha=8),
                             inputs=sheet_inputs(skill_ranks={}))
        self.assertEqual(sheet['languages']['literacy'], 'illiterate')

    def test_language_tooltip_binding(self):
        from tools.tooltip_catalog import tooltip
        state = known_languages(self.core, 'elf', {'druid': 1}, {}, bonus_languages=['Draconic'])
        rendered = tooltip(self.core, 'language-sheet', state)
        self.assertEqual(rendered['corePath'], '/skills/skills')
        values = {row['label']: row['value'] for row in rendered['rows']}
        self.assertEqual(values['Race'], ['Common', 'Elven'])
        self.assertEqual(values['Int bonus'], ['Draconic'])
        self.assertEqual(values['Class'], ['Druidic'])
        self.assertEqual(values['Purchased'], [])
        self.assertEqual(values['Spoken'], ['Common', 'Elven', 'Draconic', 'Druidic'])
        self.assertEqual(values['Literacy'], 'literate')

    def test_dragon_disciple_language_is_typed_when_tracked(self):
        from tools.prestige_admission import check_prestige_admission
        base = dict(raceId='human', skillRanks={'knowledge:arcana': 8},
                    spellcastingLevels={'sorcerer': 7}, abilityScores={})
        state = known_languages(self.core, 'human', {'sorcerer': 7}, {},
                               bonus_languages=['Infernal'])
        checked = check_prestige_admission(self.core, 'dragon-disciple', dict(base, languages=state))
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Draconic.', checked['failed'])
        state = known_languages(self.core, 'human', {'sorcerer': 7},
                                {'speak-language:draconic': 1})
        checked = check_prestige_admission(self.core, 'dragon-disciple', dict(base, languages=state))
        self.assertEqual(checked['status'], 'needs-review')
        self.assertNotIn('Draconic.', checked['needsReview'])
        self.assertIn('The player chooses a dragon variety', ' '.join(checked['needsReview']))


if __name__ == '__main__':
    unittest.main()
