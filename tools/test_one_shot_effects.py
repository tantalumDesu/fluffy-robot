import json
import unittest
from pathlib import Path

from tools.effect_state import (active_spells, apply_spell, consume_one_shot, one_shot_available)
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import typed_effects

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


class TrueStrikeTest(unittest.TestCase):
    def setUp(self):
        self.instances = apply_spell([], CATALOG, 'true-strike', 5, 0, die)

    def test_armed_grant_is_available_and_consumed_once(self):
        grants = one_shot_available(self.instances, 0)
        self.assertEqual(len(grants), 1)
        self.assertEqual((grants[0]['scope'], grants[0]['bonus'], grants[0]['bonusType']),
                         ('attack-roll', 20, 'insight'))
        self.assertEqual(grants[0]['scopeChoices'], [])
        updated, consumed = consume_one_shot(self.instances, 0, 'true-strike')
        self.assertEqual((consumed['bonus'], consumed['bonusType'], consumed['scope']),
                         (20, 'insight', 'attack-roll'))
        self.assertEqual(one_shot_available(updated, 0), [])
        with self.assertRaises(ValueError):
            consume_one_shot(updated, 0, 'true-strike')

    def test_window_is_the_next_round(self):
        # "Before the end of the next round": armed through round 1, gone in 2.
        self.assertEqual(len(one_shot_available(self.instances, 1)), 1)
        self.assertEqual(one_shot_available(self.instances, 2), [])
        with self.assertRaises(ValueError):
            consume_one_shot(self.instances, 2, 'true-strike')

    def test_never_a_standing_sheet_modifier(self):
        effects = [(effect, {}) for effect in CATALOG['true-strike']]
        self.assertEqual(list(typed_effects(effects, 'modifier')), [])


class GuidanceTest(unittest.TestCase):
    def setUp(self):
        self.instances = apply_spell([], CATALOG, 'guidance', 3, 0, die)

    def test_choice_is_required_and_validated(self):
        with self.assertRaises(ValueError):
            consume_one_shot(self.instances, 0, 'guidance')
        with self.assertRaises(ValueError):
            consume_one_shot(self.instances, 0, 'guidance', choice='initiative')
        updated, consumed = consume_one_shot(self.instances, 0, 'guidance', choice='save')
        self.assertEqual((consumed['bonus'], consumed['bonusType'], consumed['choice']),
                         (1, 'competence', 'save'))
        self.assertEqual(one_shot_available(updated, 0), [])

    def test_discharge_ends_the_spell(self):
        # "1 minute or until discharged": using the bonus ends the cast early.
        updated, _ = consume_one_shot(self.instances, 0, 'guidance', choice='attack-roll')
        self.assertEqual(active_spells(updated, 0), [])

    def test_minute_window_without_use(self):
        # A round clock: 1 minute is 10 rounds, so armed through round 9.
        self.assertEqual(len(one_shot_available(self.instances, 9)), 1)
        self.assertEqual(one_shot_available(self.instances, 10), [])


class CorpusShapeTest(unittest.TestCase):
    def test_true_strike_row_matches_its_prose(self):
        rows = CATALOG['true-strike']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['operation'], 'one-shot')
        self.assertEqual((row['scope'], row['bonus'], row['bonusType']),
                         ('attack-roll', 20, 'insight'))
        self.assertTrue(row['ignoreMissChance'])
        self.assertEqual(row['duration'], {'unit': 'round', 'amount': 2})
        self.assertEqual(row['applicationMode'], 'adjudicate')

    def test_guidance_row_matches_its_prose(self):
        rows = CATALOG['guidance']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['scope'], 'any-single-roll')
        self.assertEqual(row['scopeChoices'], ['attack-roll', 'save', 'skill-check'])
        self.assertTrue(row['endsSpellWhenUsed'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'amount': 1})


if __name__ == '__main__':
    unittest.main()
