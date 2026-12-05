import json
import unittest

from tools.character_advancement import apply_multiclass_xp_penalty, minimum_xp, multiclass_xp_penalty
from tools.level_history import advance_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class MulticlassXpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.track = next(r for r in cls.core['mechanics']['rules']
                         if r['id'] == 'character-advancement')['mechanic']

    def penalty(self, class_levels, race, **kw):
        return multiclass_xp_penalty(self.core, class_levels, race_id=race, **kw)

    def test_canon_examples(self):
        # Bergwin the gnome: favored bard removed; one nonfavored class is never penalized.
        self.assertEqual(self.penalty({'rogue': 9, 'bard': 2}, 'gnome')['percent'], 0)
        # Adding a far-behind fighter: -20%. A fourth class: -40%.
        self.assertEqual(self.penalty({'rogue': 9, 'bard': 2, 'fighter': 1}, 'gnome')['percent'], 20)
        self.assertEqual(self.penalty({'rogue': 9, 'bard': 2, 'fighter': 1, 'cleric': 1}, 'gnome')['percent'], 40)
        # Dwarf fighter is favored; cleric counts as the highest class, so an
        # added 1st-level rogue stays within one level and takes no penalty.
        self.assertEqual(self.penalty({'fighter': 7, 'cleric': 2, 'rogue': 1}, 'dwarf')['percent'], 0)
        # Nearly even classes take no penalty; a two-level gap penalizes the lower.
        self.assertEqual(self.penalty({'wizard': 4, 'rogue': 3}, 'dwarf')['percent'], 0)
        self.assertEqual(self.penalty({'wizard': 5, 'rogue': 3}, 'dwarf')['percent'], 20)

    def test_highest_class_favored_races_exempt_the_leading_level(self):
        # A human's highest-level class is always favored and does not count:
        # exactly one class tied at the top is exempted, the survivor sets the bar.
        self.assertEqual(self.penalty({'wizard': 5, 'rogue': 3}, 'human')['percent'], 0)
        self.assertEqual(self.penalty({'fighter': 6, 'wizard': 4, 'rogue': 1}, 'human')['percent'], 20)
        result = self.penalty({'fighter': 6, 'wizard': 6, 'cleric': 1}, 'human')
        self.assertEqual((result['percent'], result['penalizedClassIds']), (20, ['cleric']))
        # A prestige class already exempt never absorbs the human's one slot.
        self.assertEqual(self.penalty({'fighter': 6, 'assassin': 6, 'rogue': 1}, 'human')['percent'], 0)
        # Three-way tie: one tied class drops, the other two still set the bar.
        result = self.penalty({'fighter': 6, 'wizard': 6, 'sorcerer': 6, 'cleric': 1}, 'human')
        self.assertEqual((result['percent'], result['penalizedClassIds']), (20, ['cleric']))
        self.assertEqual(self.penalty({'wizard': 5, 'rogue': 3}, 'half-elf')['percent'], 0)
        self.assertTrue(self.penalty({'wizard': 5, 'rogue': 3}, 'human')['highestExempt'])
        self.assertFalse(self.penalty({'wizard': 5, 'rogue': 3}, 'dwarf')['highestExempt'])

    def test_prestige_classes_are_exempt_from_comparison(self):
        # Excluded before comparing, but remaining counted classes still compare.
        self.assertEqual(self.penalty({'fighter': 7, 'cleric': 2, 'assassin': 5}, 'dwarf')['percent'], 0)
        result = self.penalty({'rogue': 9, 'bard': 2, 'fighter': 1, 'assassin': 5}, 'gnome')
        self.assertEqual((result['percent'], result['penalizedClassIds']), (20, ['fighter']))
        self.assertIn('assassin', result['exemptedClassIds'])
        self.assertIn('bard', result['exemptedClassIds'])

    def test_conditioned_favored_classes_need_the_character_sex(self):
        # The favored class is removed before comparing, so a drow wizard with a
        # rogue splash takes no penalty, but a far-behind third class does.
        self.assertEqual(self.penalty({'wizard': 9}, 'drow', sex='male')['percent'], 0)
        self.assertEqual(self.penalty({'wizard': 9, 'rogue': 2, 'fighter': 1}, 'drow', sex='male')['percent'], 0)
        self.assertEqual(self.penalty({'rogue': 9, 'fighter': 2, 'monk': 1, 'wizard': 9}, 'drow',
                                      sex='male')['percent'], 40)
        self.assertEqual(self.penalty({'rogue': 9, 'fighter': 2, 'monk': 1, 'cleric': 9}, 'drow',
                                      sex='female')['percent'], 40)
        with self.assertRaisesRegex(ValueError, 'sex'):
            self.penalty({'wizard': 9, 'rogue': 2}, 'drow')

    def test_option_resolution_fails_closed(self):
        # Default is on after the campaign-default change; explicit values win.
        self.assertTrue(self.penalty({'rogue': 9, 'bard': 2, 'fighter': 1}, 'gnome')['enabled'])
        self.assertEqual(self.penalty({'rogue': 9, 'bard': 2, 'fighter': 1}, 'gnome', enabled=False)['percent'], 0)
        with self.assertRaisesRegex(ValueError, 'Unknown race'):
            self.penalty({'rogue': 9}, 'kender')
        with self.assertRaisesRegex(ValueError, 'Unknown class'):
            self.penalty({'warlord': 9}, 'human')
        with self.assertRaisesRegex(ValueError, 'positive integers'):
            self.penalty({'rogue': 0}, 'human')

    def test_favored_class_data_is_consistent_in_both_directions(self):
        classes = {record['id']: record for record in self.core['progression']['classes']}
        races = {record['id']: record for record in self.core['progression']['races']}
        declared = {}
        for class_id, record in classes.items():
            for entry in record.get('favoredByRaces') or ():
                declared.setdefault(entry['raceId'], set()).add((class_id, entry['condition']))
        for race_id, pairs in declared.items():
            own = races[race_id]['effective']['favoredClass']
            self.assertFalse(own['any'], race_id)
            self.assertEqual(pairs, {(entry['classId'], entry['condition'])
                                     for entry in own['classes']}, race_id)

    def test_award_reduction_and_engine_wiring(self):
        # Canon arithmetic: a 1200 XP award at -20% records 960 XP.
        penalty, adjusted = apply_multiclass_xp_penalty(self.core, {'rogue': 9, 'bard': 2, 'fighter': 1},
                                                        1200, race_id='gnome')
        self.assertEqual((penalty['percent'], adjusted), (20, 960))
        choices = ['rogue'] * 9 + ['bard'] * 2 + ['fighter']
        xp = minimum_xp(12, self.track)
        result = advance_level_history(self.core, choices, xp, 1200, multiclass_xp={'race_id': 'gnome'})
        self.assertEqual(result['xpPenalty']['awardAdjusted'], 960)
        self.assertEqual(result['xp'], xp + 960)
        # Legacy path: the caller pre-adjusted; no penalty report appears.
        legacy = advance_level_history(self.core, choices, xp, 1200)
        self.assertEqual((legacy['xp'], 'xpPenalty' in legacy), (xp + 1200, False))
        off = advance_level_history(self.core, choices, xp, 1200,
                                    multiclass_xp={'race_id': 'gnome', 'enabled': False})
        self.assertEqual((off['xpPenalty']['percent'], off['xp']), (0, xp + 1200))
        with self.assertRaisesRegex(ValueError, 'race_id'):
            advance_level_history(self.core, choices, xp, 1200, multiclass_xp={})

    def test_pathological_stack_never_yields_negative_xp(self):
        levels = {'fighter': 7, 'wizard': 6, 'rogue': 1, 'bard': 1,
                  'cleric': 1, 'monk': 1, 'barbarian': 1, 'sorcerer': 1}
        penalty, adjusted = apply_multiclass_xp_penalty(self.core, levels, 1200, race_id='human')
        self.assertEqual(penalty['percent'], 120)
        self.assertEqual(adjusted, 0)
