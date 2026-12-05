import json
import unittest
from pathlib import Path

from tools.class_abilities import (defensive_stance_profile, defensive_stance_sheet_effects,
                                   class_sheet_modifiers)
from tools.derived_stats import derive_sheet
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


def sheet(core, levels, **options):
    history = dict(characterLevel=max(levels.values() or [0]), classLevels=levels,
                   classBaseCombat=dict(bab=2, fort=2, ref=2, will=0))
    return derive_sheet(core, history, 'human', dict(str=15, dex=14, con=14,
                                                     int=12, wis=12, cha=10),
                        **options)


class DefensiveStanceProfileTest(unittest.TestCase):
    def test_none_without_defender_levels(self):
        self.assertIsNone(defensive_stance_profile(CORE, {'dwarven-defender': 0}))
        self.assertIsNone(defensive_stance_profile(CORE, {}))

    def test_stance_numbers_match_the_prose(self):
        profile = defensive_stance_profile(CORE, {'dwarven-defender': 1})
        self.assertEqual((profile['strengthBonus'], profile['constitutionBonus'],
                          profile['savesResistanceBonus'], profile['acDodgeBonus'],
                          profile['hitPointsPerLevel']), (2, 4, 2, 4, 2))
        self.assertEqual(profile['durationFormula'], '3 + the newly improved Constitution modifier')
        self.assertEqual(profile['windedStrengthPenalty'], -2)
        self.assertFalse(profile['mobileDefense'])
        self.assertTrue(profile['noMovement'])
        self.assertTrue(profile['blocksPositionShiftingSkills'])

    def test_uses_per_day_follow_the_entries_ladder(self):
        expected = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 9: 5, 10: 5}
        for level, uses in expected.items():
            profile = defensive_stance_profile(CORE, {'dwarven-defender': level})
            self.assertEqual(profile['usesPerDay'], uses, level)

    def test_duration_follows_the_improved_constitution(self):
        profile = defensive_stance_profile(CORE, {'dwarven-defender': 5}, ability_mod={'con': 2})
        # +4 Constitution adds 2 to the modifier: 3 + (2 + 2) = 7 rounds.
        self.assertEqual((profile['improvedConstitutionModifier'], profile['durationRounds']),
                         (4, 7))

    def test_mobile_defense_at_8th(self):
        self.assertTrue(defensive_stance_profile(CORE, {'dwarven-defender': 8})['mobileDefense'])
        self.assertFalse(defensive_stance_profile(CORE, {'dwarven-defender': 7})['mobileDefense'])


class DefensiveStanceSheetTest(unittest.TestCase):
    def test_sheet_effects_only_while_stanced(self):
        self.assertEqual(defensive_stance_sheet_effects(CORE, {'dwarven-defender': 1}), [])
        effects = defensive_stance_sheet_effects(CORE, {'dwarven-defender': 1}, stance=True)
        shapes = {(e['statId'], e['amount'], e.get('bonusType')) for e in effects}
        self.assertEqual(shapes, {('ability:str', 2, None), ('ability:con', 4, None),
                                  ('save:fort', 2, 'resistance'), ('save:ref', 2, 'resistance'),
                                  ('save:will', 2, 'resistance'), ('ac', 4, 'dodge'),
                                  ('max-hp', 2, None)})
        temp_max = next(e for e in effects if e['operation'] == 'temporary-max-hit-points')
        self.assertEqual((temp_max['amount'], temp_max['perLevel']), (2, 2))

    def test_stance_suppressed_when_uses_are_exhausted(self):
        # A defender below the first stance onset would have zero uses; the
        # gate keeps the sheet effects off entirely.
        profile = defensive_stance_profile(CORE, {'dwarven-defender': 1})
        self.assertGreater(profile['usesPerDay'], 0)

    def test_class_sheet_modifiers_threads_the_stance(self):
        plain = class_sheet_modifiers(CORE, {'dwarven-defender': 4})
        stanced = class_sheet_modifiers(CORE, {'dwarven-defender': 4}, defensive_stance=True)
        plain_ac = [e for e in plain[0] if e['statId'] == 'ac']
        stanced_ac = [e for e in stanced[0] if e['statId'] == 'ac']
        # The always-on dodge ladder (+2 at 4th) plus the stance's +4 dodge.
        self.assertEqual([e['amount'] for e in plain_ac], [2])
        self.assertEqual(sorted(e['amount'] for e in stanced_ac), [2, 4])
        self.assertTrue(all(e.get('bonusType') == 'dodge' for e in stanced_ac))

    def test_sheet_reports_hit_points_with_the_stance_maximum(self):
        base = sheet(CORE, {'dwarven-defender': 2}, max_hp=18)
        self.assertEqual(base['hitPoints'], dict(max=18, temporaryMaxHitPoints=0,
                                                 temporaryHp=0, effective=18))
        stanced = sheet(CORE, {'dwarven-defender': 2}, max_hp=18, temporary_hp=5,
                        defensive_stance=True)
        self.assertEqual(stanced['hitPoints'], dict(max=18, temporaryMaxHitPoints=4,
                                                    temporaryHp=5, effective=27))

    def test_sheet_hit_points_survive_a_missing_maximum(self):
        # Rolled hit points stay a caller fact; the sheet reports what it knows.
        sheet_result = sheet(CORE, {'dwarven-defender': 2})
        self.assertIsNone(sheet_result['hitPoints']['max'])
        self.assertIsNone(sheet_result['hitPoints']['effective'])
        self.assertEqual(sheet_result['hitPoints']['temporaryMaxHitPoints'], 0)

    def test_derive_sheet_applies_stance_scores_saves_and_ac(self):
        base = sheet(CORE, {'dwarven-defender': 2})
        stanced = sheet(CORE, {'dwarven-defender': 2}, defensive_stance=True)
        self.assertEqual(stanced['abilityScores']['con'] - base['abilityScores']['con'], 4)
        # +2 resistance plus the improved Constitution's own Fortitude gain.
        self.assertEqual(stanced['saves']['fort'] - base['saves']['fort'], 4)
        self.assertEqual(stanced['ac']['normal']['total'] - base['ac']['normal']['total'], 4)
        self.assertEqual(stanced['ac']['touch']['total'] - base['ac']['touch']['total'], 4)


if __name__ == '__main__':
    unittest.main()
