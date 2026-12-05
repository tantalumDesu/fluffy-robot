import json
import unittest

from tools.aerial_modes import resolve_aerial_end
from tools.companion_sheet import apply_active_conditions
from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects, apply_spell
from tools.core_cache import load_core
from tools.organize_core import PATH


class AerialModesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.catalog = cls.core['effects']['spellEffectsBySpellId']
        cls.history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        cls.scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)

    def effects(self, *spells, now=0):
        instances = []
        for spell in spells:
            instances = apply_spell(instances, self.catalog, spell, 5, now, lambda sides: 1)
        return active_effects(instances, self.catalog, now)

    def sheet(self, *spells, **kwargs):
        return derive_sheet(self.core, self.history, 'human', self.scores,
                            active_effects=self.effects(*spells), **kwargs)

    def test_concurrent_modes_haste_and_normal_cap(self):
        sheet = self.sheet('fly', 'overland-flight', 'air-walk', 'haste', carried_weight_lb=0,
                           natural_speeds={'fly': 20}, fly_maneuverability='poor',
                           aerial_context={'naturalFlightUsable': True})
        self.assertEqual(sheet['speedsById']['fly'], dict(speedFt=40, maneuverability='poor'))
        modes = sheet['aerialModesById']
        self.assertEqual(set(modes), {'natural-fly', 'fly', 'overland-flight', 'air-walk'})
        self.assertEqual((modes['natural-fly']['speedFt'], modes['fly']['speedFt'],
                          modes['overland-flight']['speedFt'], modes['air-walk']['speedFt']), (40, 90, 70, 60))
        self.assertEqual((modes['fly']['maneuverability'], modes['overland-flight']['maneuverability']),
                         ('good', 'average'))
        self.assertEqual(modes['air-walk']['ascentSpeedMultiplier'], 0.5)
        self.assertEqual(modes['air-walk']['mountTraining'], {'weeks': 1, 'dc': 25})
        self.assertTrue(all(mode['usable'] is True for mode in modes.values()))

    def test_armor_load_unknown_and_enhanced_reduction(self):
        armor = dict(instanceId='armor', itemId='armor:chainmail')
        sheet = self.sheet('fly', 'overland-flight', carried_weight_lb=0, equipment=[armor])
        self.assertEqual(sheet['aerialModesById']['fly']['speedFt'], 40)
        self.assertEqual(sheet['aerialModesById']['overland-flight']['speedFt'], 30)
        boosted = self.sheet('fly', 'overland-flight', 'air-walk', 'haste', carried_weight_lb=0, equipment=[armor])
        fly = boosted['aerialModesById']['fly']
        self.assertEqual(fly['enhancedBeforeReductionFt'], 90)
        self.assertEqual(fly['speedFt'], 60)
        self.assertTrue(fly['usable'])
        self.assertNotIn('needsReview', fly)
        self.assertEqual(boosted['aerialModesById']['overland-flight']['speedFt'], 50)
        self.assertEqual(boosted['aerialModesById']['air-walk']['speedFt'], 40)
        self.assertTrue(boosted['aerialModesById']['air-walk']['usable'])
        unknown = self.sheet('fly')['aerialModesById']['fly']
        self.assertIsNone(unknown['speedFt'])
        self.assertIsNone(unknown['usable'])
        heavy = self.sheet('fly', carried_weight_lb=150)['aerialModesById']['fly']
        self.assertEqual(heavy['speedFt'], 40)
        self.assertTrue(heavy['usable'])
        overload = self.sheet('fly', carried_weight_lb=200)['aerialModesById']['fly']
        self.assertIsNone(overload['usable'])  # Fly permits max load plus armor.

    def test_flight_reduction_uses_spell_rate_and_core_fallback(self):
        from copy import deepcopy
        core = deepcopy(self.core)
        core['effects']['spellEffectsBySpellId']['fly'][0]['reducedSpeedFt'] = 37
        core['mechanics']['tacticalGroundMovement']['speedAdjustment']['fallbackReduction']['speedByBaseFt']['90'] = 58
        catalog = core['effects']['spellEffectsBySpellId']
        def sheet(spells):
            instances = []
            for spell in spells:
                instances = apply_spell(instances, catalog, spell, 5, 0, lambda _: 1)
            return derive_sheet(core, self.history, 'human', self.scores,
                active_effects=active_effects(instances, catalog, 0), carried_weight_lb=0,
                equipment=[dict(instanceId='armor', itemId='armor:chainmail')])
        self.assertEqual(sheet(['fly'])['aerialModesById']['fly']['speedFt'], 37)
        self.assertEqual(sheet(['fly', 'haste'])['aerialModesById']['fly']['speedFt'], 58)
        # Conditions are applied after the enhanced rate's reduction.
        heavy = self.sheet('fly', 'haste', carried_weight_lb=150, condition_ids=['blinded'])
        self.assertEqual(heavy['aerialModesById']['fly']['speedFt'], 30)

    def test_condition_and_creature_projection(self):
        sheet = self.sheet('fly', 'air-walk', 'haste', carried_weight_lb=0, condition_ids=['blinded'])
        self.assertEqual(sheet['aerialModesById']['fly']['speedFt'], 45)
        self.assertEqual(sheet['aerialModesById']['air-walk']['speedFt'], 30)
        held = self.sheet('fly', carried_weight_lb=0, condition_ids=['pinned'])
        self.assertFalse(held['aerialModesById']['fly']['usable'])
        creature = dict(landSpeedFt=30, flight={'speedFt': 50, 'maneuverability': 'average'})
        context = dict(armorBand='none', loadBand='light', naturalFlightUsable=True, airWalkLandSpeedFt=60, naturalFlightSpeedFt=80)
        result = apply_active_conditions(creature, self.core, active_effects=self.effects('fly', 'air-walk', 'haste'),
                                         aerial_context=context)
        self.assertEqual(result['aerialModesById']['fly']['speedFt'], 90)
        self.assertEqual(result['aerialModesById']['air-walk']['speedFt'], 60)
        self.assertTrue(result['aerialModesById']['natural-fly']['usable'])
        self.assertEqual(result['aerialModesById']['natural-fly']['speedFt'], 80)
        unconfirmed = apply_active_conditions(creature, self.core,
                         active_effects=self.effects('air-walk', 'haste'), aerial_context={'loadBand': 'light'})
        self.assertIsNone(unconfirmed['aerialModesById']['air-walk']['speedFt'])
        with self.assertRaises(ValueError):
            apply_active_conditions(creature, self.core, active_effects=self.effects('air-walk'),
                                    aerial_context={'airWalkLandSpeedFt': -1})

    def test_expiry_dispel_antimagic_and_usable_survivor(self):
        remaining = {'natural-fly': dict(usable=True, magical=False, speedFt=50),
                     'overland-flight': dict(usable=True, magical=True, speedFt=40)}
        for reason in ('expiration', 'dispel'):
            choice = resolve_aerial_end('fly', reason, remaining, core=self.core, altitude_ft=300)
            self.assertEqual(choice['outcome'], 'choose-alternate-or-descent')
            self.assertEqual(choice['availableModeIds'], ['natural-fly', 'overland-flight'])
            self.assertEqual(resolve_aerial_end('fly', reason, remaining, core=self.core, altitude_ft=300,
                                                use_mode_id='overland-flight')['outcome'], 'alternate-mode')
        anti = resolve_aerial_end('fly', 'antimagic', remaining, core=self.core, altitude_ft=300)
        self.assertEqual(anti['availableModeIds'], ['natural-fly'])
        with self.assertRaises(ValueError):
            resolve_aerial_end('fly', 'antimagic', remaining, core=self.core, altitude_ft=300, use_mode_id='overland-flight')
        self.assertEqual(resolve_aerial_end('fly', 'antimagic', {}, core=self.core, altitude_ft=300)['outcome'], 'fall')
        self.assertEqual(resolve_aerial_end('fly', 'dispel', remaining, core=self.core, altitude_ft=300,
                                            decline_alternates=True, descent_rounds=5)['outcome'], 'land-safely')
        self.assertEqual(resolve_aerial_end('fly', 'dispel', {}, core=self.core, altitude_ft=300)['outcome'], 'roll-slow-descent')
        self.assertEqual(resolve_aerial_end('fly', 'dispel', {}, core=self.core, altitude_ft=300, descent_rounds=5)['outcome'], 'land-safely')
        fall = resolve_aerial_end('air-walk', 'expiration', {}, core=self.core, altitude_ft=300, descent_rounds=2)
        self.assertEqual((fall['outcome'], fall['fallDistanceFt']), ('fall-after-slow-descent', 180))
        uncertain = {'natural-fly': dict(usable=None, magical=False)}
        self.assertEqual(resolve_aerial_end('fly', 'dispel', uncertain, core=self.core, altitude_ft=300)['outcome'], 'needs-review')
        with self.assertRaises(ValueError):
            resolve_aerial_end('fly', 'expiration', {'fly': dict(usable=True, magical=True)}, core=self.core, altitude_ft=10)

    def test_spell_instances_expire_independently(self):
        instances = apply_spell([], self.catalog, 'fly', 1, 0, lambda _: 1)
        instances = apply_spell(instances, self.catalog, 'overland-flight', 1, 0, lambda _: 1)
        projected = derive_sheet(self.core, self.history, 'human', self.scores, carried_weight_lb=0,
                                 active_effects=active_effects(instances, self.catalog, 10))
        self.assertNotIn('fly', projected['aerialModesById'])
        self.assertIn('overland-flight', projected['aerialModesById'])
        end = resolve_aerial_end('fly', 'expiration', projected['aerialModesById'], core=self.core, altitude_ft=200,
                                 use_mode_id='overland-flight')
        self.assertEqual(end['outcome'], 'alternate-mode')


if __name__ == '__main__':
    unittest.main()
