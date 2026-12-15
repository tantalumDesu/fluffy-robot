import json
import unittest

from tools.level_history import advance_level_history, replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class LevelHistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_alternating_classes_select_only_their_next_row(self):
        history = replay_level_history(self.core, ['fighter', 'barbarian', 'fighter', 'barbarian'], xp=6000)
        self.assertEqual(history['classLevels'], {'fighter': 2, 'barbarian': 2})
        self.assertEqual([(e['characterLevel'], e['classLevel'], e['progressionRow']['level']) for e in history['entries']],
                         [(1, 1, 1), (2, 1, 1), (3, 2, 2), (4, 2, 2)])
        self.assertEqual([e['firstCharacterLevel'] for e in history['entries']], [True, False, False, False])
        self.assertEqual([e['generalFeatChoices'] for e in history['entries']], [1, 0, 1, 0])
        self.assertEqual(history['entries'][-1]['abilityScoreIncrease'], 1)

    def test_xp_and_choice_commit_together(self):
        choices = ['fighter', 'barbarian', 'fighter']
        result = advance_level_history(self.core, choices, 5000, 6000, class_id='barbarian')
        self.assertEqual((result['xp'], result['characterLevel'], result['discardedXp']), (9999, 4, 1001))
        self.assertEqual(result['classChoices'], choices + ['barbarian'])
        for xp, award, choice in [(5000, 1000, None), (5000, 1, 'barbarian'), (999, 1, 'fighter')]:
            with self.assertRaises(ValueError):
                advance_level_history(self.core, choices, xp, award, class_id=choice)
        self.assertEqual(advance_level_history(self.core, choices, 5000, 1)['classChoices'], choices)

    def test_racial_hit_dice_and_level_adjustment_are_distinct(self):
        result = advance_level_history(self.core, ['fighter'], 6000, 4000, class_id='barbarian',
                                       racial_hit_dice=2, level_adjustment=1)
        self.assertEqual((result['characterLevel'], result['effectiveCharacterLevel']), (4, 5))
        self.assertEqual(result['entries'][-1]['abilityScoreIncrease'], 1)
        self.assertEqual(result['entries'][-1]['classLevel'], 1)

    def test_epic_continuation_and_invalid_choices(self):
        history = replay_level_history(self.core, ['fighter'] * 21, xp=210000)
        self.assertEqual(history['classLevels'], {'fighter': 21})
        self.assertEqual(history['entries'][-1]['progressionClassId'], 'epic-fighter')
        for choices in [['epic-fighter'], ['archmage'] * 6, ['unknown'], [['fighter', 'barbarian']]]:
            with self.assertRaises(ValueError):
                replay_level_history(self.core, choices)

    def test_only_paladin_cannot_return_after_multiclassing(self):
        valid = replay_level_history(self.core, ['fighter', 'paladin', 'paladin', 'fighter'])
        self.assertEqual(valid['classLevels']['paladin'], 2)
        with self.assertRaisesRegex(ValueError, 'Cannot return'):
            replay_level_history(self.core, ['fighter', 'paladin', 'fighter', 'paladin'])
        monk = replay_level_history(self.core, ['monk', 'fighter', 'monk'])
        self.assertEqual(monk['classLevels']['monk'], 2)

    def test_multiclass_base_combat_and_epic_bonus_track(self):
        result = replay_level_history(self.core, ['fighter', 'barbarian'])
        self.assertEqual(result['classBaseCombat']['fort'], 4)
        self.assertEqual(result['classBaseCombat']['bab'], 2)
        result = replay_level_history(self.core, ['fighter'] * 20 + ['barbarian', 'fighter'])
        self.assertEqual(result['classLevels'], {'fighter': 21, 'barbarian': 1})
        self.assertEqual(result['classBaseCombat']['bab'], 20)
        self.assertEqual(result['epicCharacterBonuses'], {'level': 22, 'saveBonus': 1, 'attackBonus': 1})


class EpicProgressionTest(unittest.TestCase):
    """EPIC SAVE AND ATTACK BONUSES.txt composition and the epic grants cadence."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_epic_bonuses_stack_on_the_final_twentieth_level_base(self):
        h20 = replay_level_history(self.core, ['fighter'] * 20)
        self.assertIsNone(h20['epicCharacterBonuses'])           # no epic track below 21st
        self.assertEqual(h20['classBaseCombat']['bab'], 20)
        h25 = replay_level_history(self.core, ['fighter'] * 25)
        self.assertEqual(h25['epicCharacterBonuses'],
                         {'level': 25, 'saveBonus': 2, 'attackBonus': 3})
        self.assertEqual(h25['classBaseCombat']['bab'], 20)      # frozen at the 20th-level row
        self.assertEqual(h25['classBaseCombat']['bab'] + h25['epicCharacterBonuses']['attackBonus'], 23)
        h30 = replay_level_history(self.core, ['fighter'] * 30)
        self.assertEqual((h30['classBaseCombat']['bab'] + h30['epicCharacterBonuses']['attackBonus'],
                          h30['epicCharacterBonuses']['saveBonus']), (25, 5))

    def test_the_printed_epic_tables_end_at_thirtieth_level(self):
        with self.assertRaisesRegex(ValueError, 'progression row'):
            replay_level_history(self.core, ['fighter'] * 31)

    def test_epic_grants_follow_the_printed_cadence(self):
        history = replay_level_history(self.core, ['fighter'] * 30)
        feats = [e['characterLevel'] for e in history['entries'] if e['generalFeatChoices']]
        abilities = [e['characterLevel'] for e in history['entries'] if e['abilityScoreIncrease']]
        self.assertEqual(feats, [1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30])
        self.assertEqual(abilities, [4, 8, 12, 16, 20, 24, 28])

    def test_multiclass_base_rows_freeze_at_the_twentieth_character_level(self):
        # EPIC SAVE AND ATTACK BONUSES.txt: the epic bonuses sit "on top of
        # their final 20th-level base bonuses" - the class-table rows recorded
        # through character level 20. Fighter 20 then wizard 5 (character
        # level 25) keeps the fighter-20 row plus the level-25 epic track.
        history = replay_level_history(self.core, ['fighter'] * 20 + ['wizard'] * 5)
        self.assertEqual(history['classLevels'], {'fighter': 20, 'wizard': 5})
        self.assertEqual(history['classBaseCombat']['bab'], 20)
        self.assertEqual(history['epicCharacterBonuses'],
                         {'level': 25, 'saveBonus': 2, 'attackBonus': 3})
