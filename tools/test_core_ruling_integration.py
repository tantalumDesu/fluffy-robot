"""Regress source-backed rulings and ensure projections consume core values."""
import json
import unittest
from copy import deepcopy

from tools.aerial_modes import resolve_aerial_end
from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects, apply_spell
from tools.feat_selection import check_feat_selection
from tools.core_cache import load_core
from tools.organize_core import PATH, lines
from tools.sheet_effects import modifier_total
from tools.spellcasting import plan_cast
from tools.tooltip_catalog import tooltip


class CoreRulingIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_typed_policies_and_sources(self):
        core = self.core
        feat = core['feats']['prerequisitePolicy']
        self.assertEqual(feat['abilityScoreBasis'], 'baseline')
        self.assertFalse(feat['temporaryEnhancementsQualify'])
        self.assertIn(feat['source']['heading'], lines(feat['source']['file']))
        ground = core['mechanics']['tacticalGroundMovement']['speedAdjustment']
        self.assertTrue(ground['modifiersBeforeArmorAndLoad'])
        self.assertEqual(ground['unsupportedRate'], 'campaign-reduction')
        self.assertEqual(ground['fallbackReduction']['speedByBaseFt']['40'], 30)
        self.assertIn('CAMPAIGN SPEED REDUCTION TABLE', lines(ground['fallbackReduction']['source']['file']))
        flight = core['mechanics']['aerialMovement']['spellModeInteraction']
        self.assertTrue(flight['modesRemainSeparate'])
        self.assertFalse(flight['addSpeeds'])
        self.assertTrue(flight['allowUsableAlternateOnEnd'])
        self.assertEqual(lines(flight['source']['file'])[flight['source']['line'] - 1],
                         'FLIGHT SPELL INTERACTIONS (CAMPAIGN RULING)')
        barding = core['mechanics']['mountedCombat']['bardingFitPolicy']
        self.assertTrue(barding['unusualMustBeBespokeForIndividual'])
        self.assertFalse(barding['sizeMatchSufficient'])
        self.assertTrue(core['companions']['paladinMountService']['alternateCandidates']['requiresDmApproval'])
        for grade, percent in (('light', 25), ('moderate', 75), ('heavy', 100)):
            profile = core['inventory']['magicItemCreation']['effectsById']['armor-fortification-' + grade]['combatProfile']
            self.assertEqual(profile['fortificationPercent'], percent)
            self.assertEqual(profile['fortificationAppliesTo'], ['critical-hit', 'sneak-attack'])
            self.assertEqual(profile['fortificationOutcome'], 'normal-damage')

    def test_speed_reduction_comes_from_equipped_armor_table(self):
        core = deepcopy(self.core)
        core['inventory']['itemsById']['armor:chainmail']['speedByBaseFt']['30'] = 18
        catalog = core['effects']['spellEffectsBySpellId']
        active = active_effects(apply_spell([], catalog, 'longstrider', 5, 0, lambda _: 1), catalog, 0)
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        result = derive_sheet(core, history, 'gnome', scores, active_effects=active,
                              equipment=[dict(instanceId='armor', itemId='armor:chainmail', sizeId='small')])
        self.assertEqual(result['landSpeedFt'], 18)
        self.assertNotIn('enhanced-speed-with-armor-or-load-needs-review', result['needsReview'])

    def test_flight_uses_effective_armor_band(self):
        core = deepcopy(self.core)
        core['inventory']['itemsById']['armor:chainmail']['effectiveArmorBand'] = 'light'
        catalog = core['effects']['spellEffectsBySpellId']
        active = active_effects(apply_spell([], catalog, 'fly', 5, 0, lambda _: 1), catalog, 0)
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        sheet = derive_sheet(core, history, 'human', scores, active_effects=active, carried_weight_lb=0,
                             equipment=[dict(instanceId='armor', itemId='armor:chainmail')])
        self.assertEqual(sheet['aerialModesById']['fly']['speedFt'], 60)

    def test_spell_end_reads_descent_from_the_ended_core_effect(self):
        core = deepcopy(self.core)
        slow = core['effects']['spellEffectsBySpellId']['fly'][0]['slowDescent']
        slow.update(feetPerRound=45, durationDice='1d4', fallDamageDice='1d8', fallDamagePerFeet=20)
        request = resolve_aerial_end('fly', 'dispel', {}, core=core, altitude_ft=200)
        self.assertEqual((request['dice'], request['feetPerRound']), ('1d4', 45))
        result = resolve_aerial_end('fly', 'dispel', {}, core=core, altitude_ft=200, descent_rounds=4)
        self.assertEqual(result['fallDistanceFt'], 20)
        self.assertEqual(result['damageRule'], '1d8 per 20 feet')
        with self.assertRaises(ValueError):
            resolve_aerial_end('fly', 'dispel', {}, core=core, altitude_ft=200, descent_rounds=5)
        slow['antimagic'] = True
        self.assertEqual(resolve_aerial_end('fly', 'antimagic', {}, core=core, altitude_ft=200)['outcome'],
                         'roll-slow-descent')

    def test_spell_plan_uses_typed_rod_policy(self):
        core = deepcopy(self.core)
        rod = {'featId': 'quicken-spell', 'maximumSpellLevel': 3}
        plan = plan_cast(core, 'sorcerer', 'mage-armor', 16, metamagic_rod=rod)
        policy = core['magic']['metamagicByFeatId']['quicken-spell']['spontaneousRod']
        self.assertFalse(plan['transforms']['provokes'])
        self.assertEqual(plan['transforms']['quickenRodSpontaneousNote'], policy['description'])
        policy['provokes'] = True
        self.assertTrue(plan_cast(core, 'sorcerer', 'mage-armor', 16, metamagic_rod=rod)['transforms']['provokes'])
        policy['allowed'] = False
        with self.assertRaises(ValueError):
            plan_cast(core, 'sorcerer', 'mage-armor', 16, metamagic_rod=rod)

    def test_baseline_fields_and_stacking_consume_policy(self):
        policy = dict(self.core['feats']['prerequisitePolicy'], explicitBaselineField='myBaseline')
        result = check_feat_selection(self.core['feats']['byId'], 'power-attack',
                    {'feats': [], 'myBaseline': {'str': 12}, 'abilityScores': {'str': 16}}, policy=policy)
        self.assertEqual(result['status'], 'ineligible')
        effects = [(dict(id=str(i), operation='modifier', statId='ac', amount=value,
                         bonusType='dodge', stacking='sum'), {}) for i, value in enumerate((1, 2))]
        types = deepcopy(self.core['mechanics']['bonusTypesById'])
        self.assertEqual(modifier_total('ac', effects, bonus_types=types), 3)
        types['dodge']['stacking'] = 'highest-same-type'
        self.assertEqual(modifier_total('ac', effects, bonus_types=types), 2)

    def test_new_tooltip_bindings_use_projection_and_owned_policy(self):
        result = tooltip(self.core, 'aerial-end', dict(outcome='fall', fallDistanceFt=20))
        self.assertEqual(result['corePath'], '/mechanics/aerialMovement/spellModeInteraction')
        self.assertEqual([row['value'] for row in result['rows']], ['fall', 20])
        feat = tooltip(self.core, 'feat-ability-prerequisite', dict(status='ineligible'))
        self.assertEqual(feat['corePath'], '/feats/prerequisitePolicy')


if __name__ == '__main__':
    unittest.main()
