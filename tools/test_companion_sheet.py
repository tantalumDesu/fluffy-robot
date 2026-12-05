import json
import unittest

from tools.companion_sheet import apply_active_conditions, project_companion, project_creature
from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects, apply_spell
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class CompanionSheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_wizard_familiar_on_sheet_and_master_hp(self):
        history = replay_level_history(self.core, ['wizard'] * 7 + ['fighter'])
        result = derive_sheet(self.core, history, 'human', dict(str=10, dex=10, con=10, int=16, wis=10, cha=10),
                              companion_links=[dict(instanceId='bat', definitionId='bat')], master_max_hp=31)
        bat = result['companions'][0]
        self.assertEqual((bat['effectiveMasterLevel'], bat['maxHp'], bat['effectiveHitDice']), (7, 15, '8'))
        self.assertEqual(bat['baseAttackBonus'], history['classBaseCombat']['bab'])
        self.assertEqual(bat['abilityScores']['int'], 9)
        self.assertEqual(bat['armorClass']['normal'], 20)
        self.assertIn('Blindsense', bat['statBlockText'])
        self.assertIn('Speak with animals of its kind', bat['specialAbilities'])

    def test_druid_advances_companion_and_preserves_base(self):
        link = dict(instanceId='wolf', definitionId='wolf', bonusHitDieRolls=[4, 5])
        one = project_companion(self.core, replay_level_history(self.core, ['druid']), link)
        three = project_companion(self.core, replay_level_history(self.core, ['druid'] * 3), link)
        self.assertEqual(three['bonusHitDice'], 2)
        self.assertEqual(three['baseAttackBonus'], 3)
        self.assertEqual(three['abilityScores']['str'], one['abilityScores']['str'] + 1)
        self.assertGreater(three['maxHp'], one['maxHp'])
        self.assertEqual(three['statBlockText'], one['statBlockText'])
        self.assertIn('Evasion', three['specialAbilities'])

    def test_improved_familiar_does_not_gain_speak_with_kind(self):
        history = replay_level_history(self.core, ['wizard'] * 7)
        v = project_companion(self.core, history, dict(instanceId='v', definitionId='vargouille-without-kiss'))
        self.assertEqual(v['excludedAbilityIds'], ['kiss'])
        self.assertNotIn('Speak with animals of its kind', v['specialAbilities'])

    def test_familiar_dismissal_xp_and_replacement_wait(self):
        from tools.companion_sheet import resolve_familiar_loss
        facts = dict(class_id='wizard', class_level=5, current_xp=1500, event='dismissal')
        failed = resolve_familiar_loss(self.core, fortitude_save_total=14, **facts)
        passed = resolve_familiar_loss(self.core, fortitude_save_total=15, **facts)
        self.assertEqual((failed['xpLost'], failed['xpAfter']), (1000, 500))
        self.assertEqual((passed['xpLost'], passed['xpAfter']), (500, 1000))
        self.assertEqual(passed['replacementWait'], {'years': 1, 'days': 1})
        self.assertEqual(resolve_familiar_loss(self.core, class_id='wizard', class_level=5,
                         current_xp=100, fortitude_save_total=14, event='death')['xpAfter'], 0)

    def test_spell_and_condition_effects_overlay_creature_sheets(self):
        history = replay_level_history(self.core, ['druid'] * 3)
        link = dict(instanceId='wolf', definitionId='wolf', bonusHitDieRolls=[4, 5],
                    sourceBonusesByStat={'ability:str': {'enhancement': {'bonus': 0, 'penalty': 0}}})
        base = project_creature(self.core, history, link)
        clock = {'gameSeconds': 0}
        catalog = self.core['effects']['spellEffectsBySpellId']
        instances = apply_spell([], catalog, 'bulls-strength', 8, clock, lambda sides: sides)
        buffs = active_effects(instances, catalog, clock)
        buffed = project_creature(self.core, history, link, active_effects=buffs,
                                  condition_ids=['fatigued', 'deafened'])
        # Bull's strength (+4) minus fatigued (-2) rides every Strength-dependent number.
        self.assertEqual((base['abilityScores']['str'], buffed['abilityScores']['str']), (14, 16))
        self.assertEqual(buffed['abilityScores']['dex'], base['abilityScores']['dex'] - 2)
        self.assertEqual(buffed['saves']['ref'], base['saves']['ref'] - 1)
        self.assertEqual((buffed['naturalWeapons'][0]['attackBonus'], buffed['grappleBonus']),
                         (base['naturalWeapons'][0]['attackBonus'] + 1, base['grappleBonus'] + 1))
        # Dexterity loss lowers normal and touch AC, never flat-footed.
        self.assertEqual(buffed['armorClass']['normal'], base['armorClass']['normal'] - 1)
        self.assertEqual(buffed['armorClass']['touch'], base['armorClass']['touch'] - 1)
        self.assertEqual(buffed['armorClass']['flatFooted'], base['armorClass']['flatFooted'])
        self.assertEqual(buffed['initiative'], base['initiative'] - 5)
        self.assertEqual(buffed['conditionFlags'], ['no-charge', 'no-hearing', 'no-run'])
        self.assertIn('Ability effect +2 str, -2 dex applied to the displayed scores.',
                      buffed['needsReview'])
        # The projection never mutates the catalog or the input sheet.
        fresh = project_creature(self.core, history, link)
        self.assertEqual((fresh['abilityScores'], fresh['armorClass']),
                         (base['abilityScores'], base['armorClass']))

    def test_overlay_without_effects_is_a_noop_copy(self):
        sheet = dict(instanceId='x', abilityScores=dict(str=14), saves=dict(fort=2, ref=2, will=0),
                     armorClass=dict(normal=15, touch=12, flatFooted=13))
        out = apply_active_conditions(sheet, self.core, condition_ids=['fatigued'])
        self.assertEqual(out['conditionFlags'], ['no-charge', 'no-run'])
        self.assertEqual((out['abilityScores']['str'], out['saves']['fort']), (12, 2))
        self.assertNotIn('no-run', sheet.get('conditionFlags', []))
        self.assertEqual(sheet['abilityScores']['str'], 14)

    def test_creature_sheets_expose_speeds_by_id(self):
        from tools.companion_sheet import project_creature
        history = replay_level_history(self.core, ['druid'] * 3)
        griffon = project_creature(self.core, history,
                                   dict(instanceId='g', definitionId='griffon'))
        self.assertEqual(griffon['speedsById']['fly'], dict(speedFt=80, maneuverability='average'))
        self.assertEqual(griffon['speedsById']['land'], griffon['landSpeedFt'])
        wolf = project_creature(self.core, history,
                                dict(instanceId='w', definitionId='wolf', bonusHitDieRolls=[4, 5]))
        self.assertNotIn('fly', wolf.get('speedsById', {}))
