import json
import unittest

from tools.animal_companions import (acquire_animal_companion, animal_companion_choices,
                                     release_animal_companion)
from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class AnimalCompanionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.scores = dict(str=12, dex=12, con=12, int=10, wis=14, cha=10)

    def history(self, druid=0, ranger=0):
        return replay_level_history(self.core, ['druid'] * druid + ['ranger'] * ranger)

    def test_combines_qualifying_classes_for_selection_and_progression(self):
        history = self.history(druid=3, ranger=5)
        choices = animal_companion_choices(self.core, history)
        self.assertEqual(choices['classContributions'], {'druid': 3, 'ranger': 2})
        self.assertEqual(choices['effectiveDruidLevel'], 5)
        before = animal_companion_choices(self.core, self.history(druid=3, ranger=3))
        key = 'ape'
        self.assertEqual(before['classContributions'], {'druid': 3, 'ranger': 1})
        self.assertEqual(before['choicesById'][key]['status'], 'available')
        with self.assertRaisesRegex(ValueError, 'eligible animal companion class'):
            acquire_animal_companion(self.core, self.history(druid=3, ranger=3), {},
                definition_id=key, instance_id='ape', acquired_by_class_id='ranger')
        state = acquire_animal_companion(self.core, history, {}, definition_id=key, instance_id='ape',
                                         acquired_by_class_id='ranger')
        projected = derive_sheet(self.core, history, 'human', self.scores, animal_companion_state=state)
        ape = projected['companions'][0]
        self.assertEqual((ape['effectiveDruidLevel'], ape['effectiveMasterLevel'], ape['bonusHitDice']), (5, 2, 0))
        advanced = derive_sheet(self.core, self.history(druid=4, ranger=5), 'human', self.scores,
                                animal_companion_state=state)
        self.assertEqual(advanced['companions'][0]['bonusHitDice'], 2)

    def test_single_slot_and_replacement_ceremony(self):
        history = self.history(druid=3, ranger=4)
        wolf = dict(definition_id='wolf', instance_id='wolf')
        dog = dict(definition_id='dog', instance_id='dog')
        acquire = lambda state, **kwargs: acquire_animal_companion(self.core, history, state, **kwargs)
        initial = acquire({}, **wolf)
        with self.assertRaisesRegex(ValueError, 'current animal companion'):
            acquire(initial, **dog)
        with self.assertRaisesRegex(ValueError, 'Only one'):
            derive_sheet(self.core, history, 'human', self.scores, animal_companion_state=initial,
                         companion_links=[dict(definitionId=dog['definition_id'], instanceId=dog['instance_id'])])
        for reason in ('dismissed', 'died'):
            departed = release_animal_companion(initial, reason=reason)
            self.assertIsNone(departed['activeLink'])
            self.assertEqual(departed['retiredCompanions'][0]['reason'], reason)
            with self.assertRaisesRegex(ValueError, '24 uninterrupted'):
                acquire(departed, **dog, uninterrupted_prayer_hours=23)
            replacement = acquire(departed, **dog, uninterrupted_prayer_hours=24)
            self.assertEqual(replacement['activeLink']['instanceId'], 'dog')
            self.assertEqual(initial['activeLink']['instanceId'], 'wolf')

    def test_aquatic_options_and_class_unlock(self):
        key = 'porpoise'
        unqualified = animal_companion_choices(self.core, self.history(ranger=3), aquatic_campaign=True)
        self.assertEqual(unqualified['choicesById'][key]['reasonIds'], ['no-qualifying-class'])
        history = self.history(ranger=4)
        self.assertEqual(animal_companion_choices(self.core, history)['choicesById'][key]['reasonIds'],
                         ['aquatic-campaign-required'])
        state = acquire_animal_companion(self.core, history, {}, definition_id=key, instance_id='porpoise',
                                         aquatic_campaign=True)
        self.assertEqual(state['activeLink']['acquiredByClassId'], 'ranger')

    def test_feature_flag_and_levels_survive_dismissal_or_death(self):
        core = self.core
        history = self.history(druid=4, ranger=2)
        initial = acquire_animal_companion(core, history, {},
            definition_id='wolf', instance_id='first')
        original = derive_sheet(core, history, 'human', self.scores, animal_companion_state=initial)
        self.assertTrue(original['featureFlags']['animal-companion'])
        for reason in ('dismissed', 'died'):
            vacant = release_animal_companion(initial, reason=reason)
            sheet = derive_sheet(core, history, 'human', self.scores, animal_companion_state=vacant)
            self.assertTrue(sheet['featureFlags']['animal-companion'])
            self.assertEqual(sheet['animalCompanionFeature']['effectiveDruidLevel'], 5)
            self.assertEqual(sheet['companions'], [])
            replacement = acquire_animal_companion(core, history, vacant,
                definition_id='wolf', instance_id='second', uninterrupted_prayer_hours=24)
            projected = derive_sheet(core, history, 'human', self.scores, animal_companion_state=replacement)
            self.assertEqual(projected['companions'][0]['bonusHitDice'], original['companions'][0]['bonusHitDice'])
            self.assertEqual(projected['companions'][0]['effectiveMasterLevel'], 5)
        self.assertFalse(derive_sheet(core, self.history(ranger=3), 'human', self.scores)
                         ['featureFlags']['animal-companion'])

    def test_bonus_tricks_and_features_follow_active_progression(self):
        from tools.animal_companions import (assign_bonus_trick, companion_devotion_bonus, companion_handling,
                                             companion_reflex_damage, companion_share_spell)
        from tools.companion_sheet import project_creature

        core = self.core
        link = dict(instanceId='wolf', definitionId='wolf', bonusHitDieRolls=[4] * 12)
        base = project_creature(core, self.history(druid=1), link)
        state = assign_bonus_trick(core, base, base['training'], 'stay')
        with self.assertRaisesRegex(ValueError, 'capacity'):
            assign_bonus_trick(core, base, state, 'come')
        early = project_creature(core, self.history(druid=1), dict(link, training=state))
        self.assertEqual(early['training']['bonusTrickIds'], ['stay'])
        self.assertEqual(early['training']['learnedTrickIds'], [])
        self.assertEqual(companion_handling(early, 'stay', training_rules=core['skills']['animalTraining'])['action'], 'free')
        self.assertTrue(companion_share_spell(early, mode='share', distance_ft=5, target_is_self=True))
        self.assertFalse(companion_share_spell(early, mode='maintain', distance_ft=5, target_is_self=True, share_already_ended=True))
        mature = project_creature(core, self.history(druid=15), dict(link, training=state))
        self.assertEqual(companion_devotion_bonus(mature, save_id='will', effect_school_id='enchantment')['amount'], 4)
        self.assertEqual(companion_reflex_damage(mature, 11, reflex_for_half=True, save_succeeded=False), 5)
        self.assertEqual(companion_reflex_damage(mature, 11, reflex_for_half=True, save_succeeded=True), 0)
        self.assertEqual(mature['naturalWeapons'][-1]['attackLabel'], 'Companion extra primary attack')
        self.assertEqual(mature['naturalWeapons'][-1]['attackBonus'], mature['naturalWeapons'][0]['attackBonus'] - 5)

    def test_bonus_hd_records_survive_temporary_loss_and_mount_options_are_shared(self):
        from tools.companion_sheet import project_creature

        core = self.core
        link = dict(instanceId='wolf', definitionId='wolf', bonusHitDieRolls=[4, 4],
                    bonusHdChoices=[dict(bonusHdIndex=1, skills=[dict(skillId='listen', points=1, ranks=1)],
                                         featChoice=dict(featId='alertness'))])
        advanced = project_creature(core, self.history(druid=3), link)
        self.assertEqual((advanced['bonusHitDiceKind'], advanced['racialHitDice']), ('racial', '4'))
        active = advanced['bonusHdAdvancement']
        suppressed = project_creature(core, self.history(druid=2), link)['bonusHdAdvancement']
        self.assertEqual(active['addedSkillRanks'], {'listen': 1})
        self.assertEqual(active['activeFeatChoices'], [{'featId': 'alertness'}])
        self.assertEqual(suppressed['addedSkillRanks'], {})
        self.assertEqual(suppressed['activeFeatChoices'], [])
        choices = animal_companion_choices(core, self.history(druid=4))['choicesById']
        self.assertTrue(all(choice['mountCandidate'] and 'suitability' in choice['mountProfile'] for choice in choices.values()))

    def test_racial_progression_table_and_companion_bab_override(self):
        from tools.companion_sheet import project_creature

        table = self.core['mechanics']['creatureImprovement']
        self.assertEqual(len(table['byTypeId']), 15)
        self.assertEqual(table['byTypeId']['magical-beast']['hitDieSides'], 10)
        self.assertEqual(table['byTypeId']['elemental']['goodSaveIdsBySubtype']['water'], ['fort'])
        self.assertFalse(table['mindlessGainsSkillsOrFeats'])
        wolf = project_creature(self.core, self.history(druid=3),
                               dict(instanceId='wolf', definitionId='wolf'))
        self.assertEqual((wolf['effectiveMasterLevel'], wolf['racialHitDice'], wolf['baseAttackBonus']), (3, '4', 3))

    def test_shared_crocodile_has_separate_acquisition_options(self):
        core = self.core
        base = 'crocodile'
        alternative = 'crocodile-alternative'
        history = self.history(druid=4)
        choices = animal_companion_choices(core, history)['choicesById']
        self.assertEqual(choices[base]['status'], 'blocked')
        self.assertEqual((choices[alternative]['status'], choices[alternative]['creatureId']), ('available', base))
        state = acquire_animal_companion(core, history, {}, definition_id=alternative, instance_id='croco')
        sheet = derive_sheet(core, history, 'human', self.scores, animal_companion_state=state)['companions'][0]
        self.assertEqual((sheet['definitionId'], sheet['acquisitionOptionId'], sheet['effectiveMasterLevel']),
                         (base, alternative, 1))
