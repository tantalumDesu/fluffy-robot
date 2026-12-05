import json
import re
import unittest
from copy import deepcopy

from tools.companion_sheet import apply_active_conditions, project_creature, stat_block
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class CreatureOverlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    @staticmethod
    def mod(key, stat, amount, typ=None, **extra):
        return (dict(id=key, operation='modifier', statId=stat, amount=amount, bonusType=typ,
                     stacking='highest-same-type' if typ else 'once-per-effect', **extra), {})

    @staticmethod
    def sheet():
        return dict(abilityScores=dict(str=14, dex=12, con=10, int=10, wis=10, cha=10),
                    armorClass=dict(normal=15, touch=13, flatFooted=14),
                    saves=dict(fort=3, ref=4, will=5), initiative=2, grappleBonus=5,
                    naturalWeapons=[dict(naturalAttackId='bite', attackMode='melee', attackBonus=6)],
                    attackRoutines={'Full Attack': 'Bite +6 melee (1d6+2)'},
                    baseFields={'Feats': 'Track'}, landSpeedFt=30)

    def test_pinned_creature_context_and_dexterity(self):
        def project(**ctx):
            return apply_active_conditions(self.sheet(), self.core, condition_ids=['pinned'], attack_context=ctx)
        pinner = project(attackerIsPinner=True, incomingAttackKind='melee')
        outsider = project(attackerIsPinner=False, incomingAttackKind='melee')
        ranged = project(attackerIsPinner=False, incomingAttackKind='ranged')
        self.assertEqual(pinner['abilityScores']['dex'], 0)
        self.assertEqual(pinner['armorClass']['normal'], 9)
        self.assertEqual(outsider['armorClass']['normal'], 5)
        self.assertEqual(ranged['armorClass']['normal'], 9)
        self.assertEqual(pinner['disarmDefenseModifier'], 4)
        self.assertEqual(outsider['disarmDefenseModifier'], 0)
        self.assertTrue(any('Pinned defense requires' in note for note in project()['needsReview']))

    def test_unknown_bonuses_not_added_or_silently_assumed_zero(self):
        base = self.sheet()
        effects = [self.mod('spell', 'ac', 4, 'deflection'), self.mod('str', 'ability:str', 4, 'enhancement')]
        original = deepcopy(base)
        out = apply_active_conditions(base, self.core, active_effects=effects)
        self.assertEqual(out['armorClass'], base['armorClass'])
        self.assertEqual(out['abilityScores'], base['abilityScores'])
        self.assertEqual({r['effectId'] for r in out['pendingCreatureEffects']}, {'spell', 'str'})
        self.assertTrue(all(r['reason'] == 'source-bonus-unknown' for r in out['pendingCreatureEffects']))
        self.assertEqual(base, original)

    def test_source_baselines_and_stacking_positive_negative(self):
        source = {'ac': {'deflection': {'bonus': 3, 'penalty': -1}},
                  'save:fort': {'resistance': {'bonus': 2, 'penalty': 0}},
                  'save:ref': {'resistance': {'bonus': 1, 'penalty': 0}},
                  'save:will': {'resistance': {'bonus': 4, 'penalty': 0}}}
        effects = [self.mod('first', 'ac', 2, 'deflection'), self.mod('second', 'ac', 5, 'deflection'),
                   self.mod('penalty', 'ac', -3, 'deflection'), self.mod('save', 'save', 3, 'resistance')]
        out = apply_active_conditions(self.sheet(), self.core, active_effects=effects, source_bonuses_by_stat=source)
        # Existing +3 and -1 become +5 and -3: their net change is zero.
        self.assertEqual(out['armorClass'], self.sheet()['armorClass'])
        self.assertEqual(out['saves'], dict(fort=4, ref=6, will=5))
        self.assertNotIn('pendingCreatureEffects', out)

    def test_grapple_has_its_own_source_breakdown_and_targeted_effects(self):
        from tools.weapon_focus import GRAPPLE
        effect = self.mod('attack', 'attack', 3, 'luck')
        source = {'attack': {'luck': {'bonus': 1, 'penalty': 0}},
                  'grapple': {'luck': {'bonus': 2, 'penalty': 0}}}
        out = apply_active_conditions(self.sheet(), self.core, active_effects=[effect], source_bonuses_by_stat=source)
        self.assertEqual((out['naturalWeapons'][0]['attackBonus'], out['grappleBonus']), (8, 6))
        missing = apply_active_conditions(self.sheet(), self.core, active_effects=[effect],
                                           source_bonuses_by_stat={'attack': source['attack']})
        self.assertEqual(missing['grappleBonus'], 5)
        self.assertEqual(missing['pendingCreatureEffects'][0]['statId'], 'grapple')
        targeted = self.mod('grapple-only', 'attack', 2, requires={'weaponId': GRAPPLE})
        out = apply_active_conditions(self.sheet(), self.core, active_effects=[targeted])
        self.assertEqual((out['naturalWeapons'][0]['attackBonus'], out['grappleBonus']), (6, 7))

    def test_natural_armor_enhancement_does_not_change_touch(self):
        bark = self.core['effects']['spellEffectsBySpellId']['barkskin'][0]
        source = {'natural-armor': {'enhancement': {'bonus': 1, 'penalty': 0}}}
        out = apply_active_conditions(self.sheet(), self.core, active_effects=[(bark, {'casterLevel': 6})],
                                      source_bonuses_by_stat=source)
        self.assertEqual(out['armorClass'], dict(normal=17, touch=13, flatFooted=16))
        missing_level = apply_active_conditions(self.sheet(), self.core, active_effects=[(bark, {})],
                                                source_bonuses_by_stat=source)
        self.assertEqual(missing_level['armorClass'], self.sheet()['armorClass'])
        self.assertEqual(missing_level['pendingCreatureEffects'][0]['reason'], 'unresolved-amount')

    def test_armor_touch_dodge_stack_and_flatfooted(self):
        source = {'ac': {'armor': {'bonus': 2, 'penalty': 0}}}
        effects = [self.mod('armor', 'ac', 4, 'armor'),
                   self.mod('dodge1', 'ac', 1, 'dodge'),
                   self.mod('dodge2', 'ac', 2, 'dodge')]
        out = apply_active_conditions(self.sheet(), self.core, active_effects=effects, source_bonuses_by_stat=source)
        self.assertEqual(out['armorClass'], dict(normal=20, touch=16, flatFooted=16))

    def test_creature_circumstance_stack_by_source(self):
        def circumstance(key, amount, source):
            effect, _ = self.mod(key, 'ac', amount, 'circumstance')
            return effect, {'sourceId': source}
        effects = [circumstance('rain-a', 2, 'rain'), circumstance('rain-b', 4, 'rain'),
                   circumstance('fog', 3, 'fog')]
        sheet = apply_active_conditions(self.sheet(), self.core, active_effects=effects)
        self.assertEqual(sheet['armorClass']['normal'], 22)
        self.assertEqual(sheet['armorClass']['touch'], 20)

    def test_partial_source_breakdown_and_bad_confirmation(self):
        source = {'save:fort': {'resistance': {'bonus': 0, 'penalty': 0}}}
        out = apply_active_conditions(self.sheet(), self.core, active_effects=[self.mod('save', 'save', 3, 'resistance')],
                                      source_bonuses_by_stat=source)
        self.assertEqual(out['saves'], dict(fort=6, ref=4, will=5))
        self.assertEqual({r['statId'] for r in out['pendingCreatureEffects']}, {'save:ref', 'save:will'})
        for bad in ({'ac': {'deflection': 0}}, {'ac': {'deflection': {'bonus': 1}}},
                    {'ac': {'deflection': {'bonus': -1, 'penalty': 0}}},
                    {'bogus': {'deflection': {'bonus': 0, 'penalty': 0}}},
                    {'ac': {'dodge': {'bonus': 0, 'penalty': 0}}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                apply_active_conditions(self.sheet(), self.core, source_bonuses_by_stat=bad)

    def test_ability_changes_initiative_attacks_and_routine(self):
        effects = [self.mod('str', 'ability:str', 2), self.mod('dex', 'ability:dex', -2)]
        out = apply_active_conditions(self.sheet(), self.core, active_effects=effects)
        self.assertEqual(out['initiative'], 1)
        self.assertEqual(out['grappleBonus'], 6)
        self.assertEqual(out['naturalWeapons'][0]['attackBonus'], 7)
        self.assertEqual(out['attackRoutines']['Full Attack'], 'Bite +7 melee (1d6+2)')
        self.assertTrue(any('damage' in note for note in out['needsReview']))
        finesse = self.sheet()
        finesse['baseFields']['Feats'] = 'Weapon Finesse'
        uncertain = apply_active_conditions(finesse, self.core, active_effects=effects)
        self.assertEqual(uncertain['naturalWeapons'][0]['attackBonus'], 6)
        self.assertTrue(any('source attack ability' in n for n in uncertain['needsReview']))
        dex = apply_active_conditions(finesse, self.core, active_effects=effects,
                                      source_attack_abilities={'bite': 'dex'})
        self.assertEqual(dex['naturalWeapons'][0]['attackBonus'], 5)
        self.assertEqual(dex['attackRoutines']['Full Attack'], 'Bite +5 melee (1d6+2)')

    def test_half_speed_and_immobility_reach_all_modes(self):
        sheet = dict(self.sheet(), climbSpeedFt=20, swimSpeedFt=10, flight={'speedFt': 35, 'maneuverability': 'good'})
        half = apply_active_conditions(sheet, self.core, condition_ids=['entangled'])
        self.assertEqual((half['landSpeedFt'], half['climbSpeedFt'], half['swimSpeedFt'], half['flight']['speedFt']),
                         (15, 10, 5, 17.5))
        frozen = apply_active_conditions(sheet, self.core, condition_ids=['paralyzed'])
        self.assertEqual((frozen['landSpeedFt'], frozen['climbSpeedFt'], frozen['swimSpeedFt'], frozen['flight']['speedFt']),
                         (0, 0, 0, 0))
        self.assertEqual((frozen['abilityScores']['str'], frozen['abilityScores']['dex']), (0, 0))

    def test_confirmed_source_skill_checks_and_fractional_ranks(self):
        history = replay_level_history(self.core, ['druid'] * 3)
        link = dict(instanceId='wolf', definitionId='wolf', bonusHitDieRolls=[4, 4],
                    sourceSkillChecksById={'listen': {'total': 3, 'ranks': 0.5},
                                           'hide': {'total': 2, 'ranks': 1}},
                    bonusHdChoices=[dict(bonusHdIndex=1, skills=[dict(skillId='listen', points=1, ranks=0.5)]),
                                    dict(bonusHdIndex=2, skills=[dict(skillId='spot', points=1, ranks=1)])])
        result = project_creature(self.core, history, link)['skillAdvancement']
        self.assertEqual(result['bySkillId']['listen']['rankCheckDelta'], 1)
        self.assertEqual(result['bySkillId']['listen']['total'], 4)
        self.assertEqual(result['bySkillId']['hide']['total'], 3)  # +2 Dexterity from companion advancement
        self.assertEqual(result['pendingSkillIds'], ['spot'])
        for bad in ({'listen': {'total': 3}}, {'listen': {'total': 3, 'ranks': -1}},
                    {'listen': {'total': True, 'ranks': 1}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                project_creature(self.core, history, dict(link, sourceSkillChecksById=bad))

    def test_familiar_source_attack_ability_not_guessed(self):
        wizard = replay_level_history(self.core, ['wizard'])
        link = dict(instanceId='hawk', definitionId='hawk', acquisitionOptionId='hawk-familiar')
        unknown = project_creature(self.core, wizard, link)
        self.assertTrue(any('source attack ability' in note for note in unknown['needsReview']))
        dex = project_creature(self.core, wizard, dict(link, sourceAttackAbilitiesById={'talon': 'dex'}))
        strength = project_creature(self.core, wizard, dict(link, sourceAttackAbilitiesById={'talon': 'str'}))
        self.assertEqual((dex['naturalWeapons'][0]['attackBonus'], strength['naturalWeapons'][0]['attackBonus']), (5, 10))
        self.assertFalse(any('source attack ability' in note for note in dex['needsReview']))

    def test_animal_companion_finesse_advancement_requires_source_choice(self):
        history = replay_level_history(self.core, ['druid'] * 6)
        link = dict(instanceId='leopard', definitionId='leopard')
        unknown = project_creature(self.core, history, link)
        self.assertTrue(any('source attack ability' in note for note in unknown['needsReview']))
        strength = project_creature(self.core, history, dict(link, sourceAttackAbilitiesById={'claw': 'str', 'bite': 'str'}))
        dex = project_creature(self.core, history, dict(link, sourceAttackAbilitiesById={'claw': 'dex', 'bite': 'dex'}))
        self.assertEqual(dex['naturalWeapons'][0]['attackBonus'], strength['naturalWeapons'][0]['attackBonus'] + 1)
        self.assertFalse(any('source attack ability' in note for note in dex['needsReview']))

    def test_condition_speed_view_on_already_projected_sheet(self):
        base = dict(self.sheet(), speedsById={'land': 30})
        half = apply_active_conditions(base, self.core, condition_ids=['entangled'])
        self.assertEqual((half['landSpeedFt'], half['speedsById']['land']), (15, 15))
        self.assertEqual(base['speedsById']['land'], 30)

    def test_source_modes_and_no_inferred_land_speed(self):
        wizard = replay_level_history(self.core, ['wizard'] * 7)
        flying = project_creature(self.core, wizard, dict(instanceId='v', definitionId='vargouille-without-kiss'))
        self.assertEqual(flying['speedsById']['fly'], dict(speedFt=30, maneuverability='good'))
        self.assertNotIn('land', flying['speedsById'])
        druid = replay_level_history(self.core, ['druid'] * 8)
        shark = project_creature(self.core, druid, dict(instanceId='s', definitionId='shark-large', aquaticCampaign=True))
        self.assertEqual(shark['speedsById']['swim'], 60)
        self.assertNotIn('land', shark['speedsById'])

    def test_missing_target_is_not_silently_marked_applied(self):
        sheet = dict(abilityScores={'str': 10})
        out = apply_active_conditions(sheet, self.core, active_effects=[self.mod('ac', 'ac', 2, 'deflection')])
        self.assertEqual(out['pendingCreatureEffects'][0]['reason'], 'stat-not-projected')

    def test_all_companion_and_improved_familiar_source_speed_modes(self):
        histories = {'familiar': replay_level_history(self.core, ['wizard'] * 20),
                     'animal-companion': replay_level_history(self.core, ['druid'] * 20)}
        checked = 0
        for collection in ('creaturesById', 'improvedFamiliarOptionsById'):
            for key, base in self.core['companions'][collection].items():
                role = 'familiar' if collection == 'improvedFamiliarOptionsById' else base.get('role')
                if role not in histories or not base.get('statBlockText'):
                    continue
                speed = stat_block(base['statBlockText']).get('Speed', '')
                matches = re.findall(r'\b(Land|Swim|Climb|Fly)\s*(?:\(([^)]+)\)\s*)?(\d+)\s*ft\.?(?:\s*\(([^)]+)\))?', speed, re.I)
                if not matches:
                    continue
                with self.subTest(creature=key):
                    out = project_creature(self.core, histories[role],
                        dict(instanceId=key, definitionId=key, aquaticCampaign=True), master_max_hp=50)
                    for mode, before, amount, after in matches:
                        value = out['speedsById'][mode.lower()]
                        if mode.lower() == 'fly':
                            self.assertEqual(value['speedFt'], int(amount))
                            self.assertEqual(value['maneuverability'], (before or after).strip().lower() or None)
                        else:
                            self.assertEqual(value, int(amount))
                    checked += 1
        self.assertGreaterEqual(checked, 90)

    def test_movement_view_uses_overlay_values(self):
        history = replay_level_history(self.core, ['druid'] * 3)
        wolf = project_creature(self.core, history, dict(instanceId='w', definitionId='wolf'), condition_ids=['entangled'])
        self.assertEqual(wolf['speedsById']['land'], wolf['landSpeedFt'])
