import json
import unittest
from copy import deepcopy

from tools.core_cache import load_core
from tools.organize_core import PATH, ROOT
from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.level_choices import record_level_choices
from tools.drain_history import derive_level_loss_sheet, apply_permanent_level_loss, projected_level_grants, restore_character_drain
from tools.companion_sheet import project_companion
from tools.negative_levels import create_drain_levels
from tools.organize_core import canon_path


class DomainFamiliarSkillsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def wizard_sheet(self, creature, context=None, **kwargs):
        link = dict(instanceId='fam', definitionId=creature, masterContext=context or {})
        if creature in ('hawk', 'owl'):
            link['acquisitionOptionId'] = creature + '-familiar'
        return derive_sheet(self.core, replay_level_history(self.core, ['wizard']), 'elf', self.scores,
                            companion_links=[link], skill_ranks={}, master_max_hp=20, **kwargs)

    def cleric(self, domains, feats=None, core=None):
        actor = dict(classChoices=[], xp=0, maxHp=0, abilityScores=dict(self.scores))
        choices = dict(hitDieRoll=8, abilityIncreases={}, skillRanks={},
                       featChoices=feats if feats is not None else [{'featId': 'toughness'}], domains=domains)
        return record_level_choices(core or self.core, actor, 'elf', class_id='cleric', choices=choices,
                                    current_alignment={'alignmentId': 'N', 'deityKnown': True})

    def test_source_anchors_and_domain_class_skills(self):
        domains = {r['id']: r for r in self.core['magic']['domains']}
        rules = {k: v['skillRules'] for k, v in domains.items() if v.get('skillRules')}
        self.assertEqual(set(rules), {'animal', 'plant', 'knowledge', 'travel', 'trickery', 'community', 'wealth', 'planning', 'undeath'})
        for rule in rules.values():
            lines = canon_path(rule['source']['file']).read_text().splitlines()
            self.assertEqual(lines[rule['source']['line']-1].strip(), rule['excerpt'])
        for record in self.core['companions']['familiarMasterBonusesById'].values():
            lines = canon_path(record['source']['file']).read_text().splitlines()
            self.assertIn(record['excerpt'], lines[record['source']['line'] - 1])
        for key in ('familiarMasterRange', 'familiarAlertness'):
            src = self.core['companions'][key]['source']
            self.assertTrue(canon_path(src['file']).read_text().splitlines()[src['line'] - 1])

    def test_domain_feats_own_same_level_no_slots_and_no_duplicates(self):
        actor = self.cleric(['wealth', 'planning'])
        feats = actor['featChoices']
        self.assertEqual([p['featId'] for p in feats], ['skill-focus', 'extend-spell', 'toughness'])
        self.assertEqual(actor['levelGrantsByLevel']['1']['featChoices'], feats)
        for feat, choice in [('skill-focus', {'skillId': 'appraise'}), ('extend-spell', None)]:
            verdict = __import__('tools.feat_selection', fromlist=['check_feat_selection']).check_feat_selection(
                self.core['feats']['byId'], feat, {'feats': feats}, choices=choice)
            self.assertEqual(verdict['status'], 'ineligible')
        with self.assertRaisesRegex(ValueError, 'already possessed'):
            self.cleric(['wealth', 'planning'], [{'featId': 'extend-spell'}])
        sheet = derive_level_loss_sheet(self.core, actor, 'elf')
        self.assertEqual(sheet['skillTotals']['appraise'], 3)
        fallen = derive_level_loss_sheet(self.core, dict(actor, fallenClassIds=['cleric']), 'elf')
        self.assertEqual(fallen['skillTotals']['appraise'], 0)
        self.assertFalse(any(row.get('source', '').startswith('domain:') for row in fallen['featPrerequisiteAudit']))
        regained = derive_level_loss_sheet(self.core, actor, 'elf')
        self.assertEqual(regained['skillTotals']['appraise'], 3)

    def test_domain_feat_prerequisite_available_and_lost(self):
        core = deepcopy(self.core)
        core['feats']['byId']['toughness']['prerequisites']['allOf'] = [
            dict(kind='feat', featId='skill-focus', choiceKey='skillId', choiceValue='appraise')]
        actor = self.cleric(['wealth', 'planning'], core=core)
        self.assertEqual(next(r for r in derive_level_loss_sheet(core, actor, 'elf')['featPrerequisiteAudit']
                              if r['featId'] == 'toughness')['status'], 'eligible')
        fallen = derive_level_loss_sheet(core, dict(actor, fallenClassIds=['cleric']), 'elf')
        self.assertEqual(next(r for r in fallen['featPrerequisiteAudit'] if r['featId'] == 'toughness')['status'], 'ineligible')
        with self.assertRaisesRegex(ValueError, 'Feat selection not confirmed'):
            self.cleric(['travel', 'planning'], core=core)

    def test_domain_feat_loss_restoration(self):
        # First cleric level can be suppressed when it is the newest class level.
        base = dict(classChoices=[], xp=0, maxHp=0, abilityScores=dict(self.scores))
        base = record_level_choices(self.core, base, 'elf', class_id='fighter',
            choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={}, featChoices=[{'featId': 'toughness'}]))
        base = record_level_choices(self.core, base, 'elf', class_id='cleric', xp_award=1000,
            choices=dict(hitDieRoll=5, abilityIncreases={}, skillRanks={}, featChoices=[], domains=['wealth', 'planning']),
            current_alignment={'alignmentId': 'N', 'deityKnown': True})
        from tools.test_level_drain_lifecycle import fail_drain
        lost = fail_drain(self.core, base, 'lost')
        self.assertFalse(projected_level_grants(self.core, lost)['domains'])
        self.assertFalse(any(p.get('source', '').startswith('domain:') for p in projected_level_grants(self.core, lost)['featChoices']))
        restored = restore_character_drain(self.core, lost, 'restoration', 86401, 10)
        self.assertEqual(set(projected_level_grants(self.core, restored)['domains']), {'wealth', 'planning'})
        self.assertEqual(derive_level_loss_sheet(self.core, restored, 'elf')['skillTotals']['appraise'], 3)

    def test_undeath_extra_turning_stacks_and_fallen_removes(self):
        actor = self.cleric(['undeath', 'planning'])
        sheet = derive_level_loss_sheet(self.core, actor, 'elf', turning_pool_ids=['turn-undead'])
        self.assertEqual(sheet['extraTurningUsesByPool']['turn-undead'], 4)
        actor['featChoices'].append({'featId': 'extra-turning'})
        sheet = derive_level_loss_sheet(self.core, actor, 'elf', turning_pool_ids=['turn-undead'])
        self.assertEqual(sheet['extraTurningUsesByPool']['turn-undead'], 8)
        fallen = derive_level_loss_sheet(self.core, dict(actor, fallenClassIds=['cleric']), 'elf', turning_pool_ids=['turn-undead'])
        self.assertEqual(fallen['extraTurningUsesByPool']['turn-undead'], 4)

    def test_all_familiar_grants_and_distance(self):
        base = derive_sheet(self.core, replay_level_history(self.core, ['wizard']), 'elf', self.scores,
                            skill_ranks={}, master_max_hp=20)
        for creature, rule in self.core['companions']['familiarMasterBonusesById'].items():
            with self.subTest(creature=creature):
                context = {'withinOneMile': True, 'illumination': 'shadows' if creature == 'owl' else 'bright'}
                sheet = self.wizard_sheet(creature, context)
                stat = rule['statId']
                if stat.startswith('skill:'):
                    key = stat.split(':')[1]
                    self.assertEqual(sheet['skillTotals'][key] - base['skillTotals'][key], rule['amount'])
                elif stat.startswith('save:'):
                    key = stat.split(':')[1]
                    self.assertEqual(sheet['saves'][key] - base['saves'][key], rule['amount'])
                else:
                    self.assertEqual(sheet['familiarMaxHpBonus'], 3)
                    self.assertEqual(sheet['companions'][0]['maxHp'], 11)
                outside = self.wizard_sheet(creature, {'withinOneMile': False, 'illumination': 'bright'})
                self.assertFalse(outside['familiarMasterBenefits'][-1]['active'])
        unknown = self.wizard_sheet('toad')
        self.assertIsNone(unknown['familiarMasterBenefits'][-1]['active'])
        self.assertEqual(unknown['familiarMaxHpBonus'], 0)
        self.assertTrue(any(row['sourceId'] == 'familiar:toad' for row in unknown['situationalBonuses']))

    def test_light_alertness_and_shared_options(self):
        history = replay_level_history(self.core, ['wizard'])
        def get(light, reach=None, near=True, feat_ids=()):
            return derive_sheet(self.core, history, 'elf', self.scores, skill_ranks={}, feat_ids=feat_ids,
                companion_links=[dict(instanceId='hawk', definitionId='hawk', acquisitionOptionId='hawk-familiar',
                                      masterContext=dict(withinOneMile=near, withinArmReach=reach, illumination=light))])
        bright, shadow = get('bright', True), get('shadows', False)
        self.assertEqual((bright['skillTotals']['spot'], bright['skillTotals']['listen']), (7, 4))
        self.assertEqual((shadow['skillTotals']['spot'], shadow['skillTotals']['listen']), (2, 2))
        self.assertEqual(get('bright', True, feat_ids=['alertness'])['skillTotals']['spot'], 7)
        unknown = get(None)
        self.assertIsNone(unknown['familiarMasterBenefits'][-1]['active'])
        with self.assertRaises(ValueError):
            get('bright', True, False)
        with self.assertRaisesRegex(ValueError, 'withinArmReach'):
            get('bright', 1, False)
        with self.assertRaisesRegex(ValueError, 'Only one familiar'):
            derive_sheet(self.core, history, 'elf', self.scores, companion_links=[
                {'instanceId': 'a', 'definitionId': 'bat'}, {'instanceId': 'b', 'definitionId': 'cat'}])

    def test_hp_negative_levels_and_class_loss(self):
        actor = dict(classChoices=['wizard', 'fighter'], xp=1000, maxHp=20, abilityScores=self.scores, skillRanks={})
        level = create_drain_levels(self.core['mechanics']['negativeLevels'], 'x', 1, 0, kind='creature', save_dc=15, attacker_hd=2)['levels'][0]
        link = dict(instanceId='fam', definitionId='toad', masterContext={'withinOneMile': True})
        sheet = derive_level_loss_sheet(self.core, actor, 'elf', negative_levels=[level], companion_links=[link])
        self.assertEqual((sheet['maxHp'], sheet['effectiveMaxHp'], sheet['companions'][0]['maxHp']), (23, 18, 9))
        inactive = derive_sheet(self.core, replay_level_history(self.core, ['fighter']), 'elf', self.scores,
                                after_level_loss=True, skill_ranks={}, companion_links=[link], master_max_hp=20)
        self.assertTrue(inactive['companions'][0]['advancementInactive'])
        self.assertEqual(inactive['familiarMaxHpBonus'], 0)

    def test_familiar_rank_comparison_is_confirmed_not_inferred(self):
        history = replay_level_history(self.core, ['wizard', 'sorcerer'])
        link = dict(instanceId='bat', definitionId='bat', familiarSkillRanks={'listen': 1, 'hide': 4},
                    familiarSkillMiscBonuses={'listen': 2})
        familiar = project_companion(self.core, history, link, master_skill_ranks={'listen': 3, 'hide': 2})
        self.assertEqual(familiar['effectiveMasterLevel'], 2)
        self.assertEqual(familiar['skillRankProjection']['listen']['effectiveRanks'], 3)
        self.assertEqual(familiar['skillRankProjection']['hide']['effectiveRanks'], 4)
        self.assertEqual(familiar['skillTotals']['listen'], 7)  # 3 ranks, bat Wis 14, +2 confirmed
        self.assertNotIn('hide', familiar['skillTotals'])
        absent = project_companion(self.core, history, {'instanceId': 'bat', 'definitionId': 'bat'}, master_skill_ranks={'listen': 4})
        self.assertNotIn('skillRankProjection', absent)
        self.assertTrue(any('rank allocations' in row for row in absent['needsReview']))
        with self.assertRaises(ValueError):
            project_companion(self.core, history, dict(link, familiarSkillRanks={'listen': -1}), master_skill_ranks={})
