import json
import unittest
from copy import deepcopy
from fractions import Fraction

from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects, apply_spell
from tools.mounted import project_mount
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.tactical_speed import reduced_speed


class TacticalSpeedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.policy = cls.core['mechanics']['tacticalGroundMovement']['speedAdjustment']

    def test_campaign_table_and_unbounded_formula(self):
        expected = [5, 10, 10, 15, 20, 20, 25, 30, 30, 35,
                    40, 40, 45, 50, 50, 55, 60, 60, 65, 70]
        for base, result in zip(range(5, 101, 5), expected):
            with self.subTest(base=base):
                self.assertEqual(self.policy['fallbackReduction']['speedByBaseFt'][str(base)], result)
                self.assertEqual(reduced_speed(base, {}, self.policy), result)
        self.assertEqual(reduced_speed(105, {}, self.policy), 70)
        self.assertEqual(reduced_speed(110, {}, self.policy), 75)
        self.assertEqual(reduced_speed(0, {}, self.policy), 0)
        self.assertEqual(reduced_speed(2.5, {}, self.policy), 2.5)
        self.assertEqual(reduced_speed(Fraction(35, 2), {}, self.policy), 15)
        for bad in (-1, float('inf'), float('nan'), True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reduced_speed(bad, {}, self.policy)

    def test_specific_table_precedes_fallback_and_core_is_consumed(self):
        policy = deepcopy(self.policy)
        policy['fallbackReduction']['speedByBaseFt']['40'] = 27
        self.assertEqual(reduced_speed(40, {'40': 23}, policy), 23)
        self.assertEqual(reduced_speed(40.0, {}, policy), 27)
        policy['fallbackReduction']['numerator'] = 1
        self.assertEqual(reduced_speed(105, {}, policy), 35)

    def test_character_load_armor_and_conditions(self):
        core = self.core
        catalog = core['effects']['spellEffectsBySpellId']
        haste = active_effects(apply_spell([], catalog, 'haste', 5, 0, lambda _: 1), catalog, 0)
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        armor = dict(instanceId='armor', itemId='armor:chainmail')
        def sheet(**kw):
            return derive_sheet(core, history, 'human', scores, active_effects=haste, **kw)
        self.assertEqual(sheet(carried_weight_lb=100)['landSpeedFt'], 40)
        self.assertEqual(sheet(carried_weight_lb=100, equipment=[armor])['landSpeedFt'], 40)
        self.assertEqual(sheet(carried_weight_lb=100, equipment=[armor], condition_ids=['blinded'])['landSpeedFt'], 20)
        dwarf = derive_sheet(core, history, 'dwarf', scores, active_effects=haste, carried_weight_lb=150)
        self.assertEqual(dwarf['landSpeedFt'], 40)

    def test_mount_load_barding_and_specific_table(self):
        core = deepcopy(self.core)
        horse = core['companions']['creaturesById']['horse-light']
        args = dict(rider_size_id='medium', rider_weight_lb=200, training={'purposeId': 'riding'})
        # Confirmed enhanced base 70, including when both barding and load apply.
        for barding in (None, 'barding:large:chainmail'):
            result = project_mount(core, horse, creature_sheet={'landSpeedFt': 70}, barding_id=barding, **args)
            self.assertEqual(result['landSpeedFt'], 50)
            self.assertFalse(any('speed' in note.lower() for note in result['needsReview']))
        core['mechanics']['tacticalGroundMovement']['speedAdjustment']['fallbackReduction']['speedByBaseFt']['70'] = 45
        self.assertEqual(project_mount(core, horse, creature_sheet={'landSpeedFt': 70}, **args)['landSpeedFt'], 45)
        # Barding's specific published entry must take precedence over fallback.
        core['mechanics']['mountedCombat']['bardingSpeedByCategory']['medium']['40'] = 22
        result = project_mount(core, horse, creature_sheet={'landSpeedFt': 40},
                               barding_id='barding:large:chainmail', **args)
        self.assertEqual(result['landSpeedFt'], 22)
