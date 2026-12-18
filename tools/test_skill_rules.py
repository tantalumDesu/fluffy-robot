import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.level_history import replay_level_history
from tools.derived_stats import derive_sheet
from tools.feat_selection import check_feat_selection
from tools.skill_rules import class_skill, skill_definition, synergies
from tools.organize_core import canon_path


class SkillRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def sheet(self, classes=('fighter',), race='human', **kwargs):
        return derive_sheet(self.core, replay_level_history(self.core, list(classes)), race, self.scores, **kwargs)

    def test_skill_flags_are_corpus_stamped(self):
        """Specialization and literacy flags come from the skill records."""
        skills = {row['id']: row for row in self.core['skills']['skills']}
        for skill_id in ('knowledge', 'craft', 'perform', 'profession', 'speak-language'):
            row = skills[skill_id]
            self.assertTrue(row['specialized'], skill_id)
            self.assertEqual(row['specializedSource']['file'], 'SKILLS.txt')
        for skill_id in ('climb', 'spellcraft', 'appraise'):
            self.assertNotIn('specialized', skills[skill_id])
        self.assertTrue(skills['forgery']['requiresLiteracy'])
        self.assertEqual(skills['forgery']['requiresLiteracySource']['file'], 'SKILLS.txt')

    def test_specialties_and_class_skills(self):
        c = self.core
        for key in ('knowledge:nature', 'craft:weaponsmithing', 'perform:dance', 'profession:sailor', 'speak-language:elven'):
            skill_definition(c, key)
        for key in ('knowledge', 'perform:banana', 'jump:long', 'craft:', 'craft:Bad'):
            with self.assertRaises(ValueError):
                skill_definition(c, key)
        self.assertTrue(class_skill(c, 'epic-wizard', 'knowledge:nature'))
        self.assertFalse(class_skill(c, 'cleric', 'knowledge:nature'))
        self.assertTrue(class_skill(c, 'cleric', 'knowledge:nature', ['animal']))
        self.assertTrue(class_skill(c, 'cleric', 'hide', ['trickery']))
        self.assertFalse(class_skill(c, 'cleric', 'hide', ['travel']))
        self.assertTrue(class_skill(c, 'expert', 'perform:dance', expert_skills=['perform:dance']))

    def test_half_ranks_trained_and_untrained(self):
        sheet = self.sheet(skill_ranks={'jump': 0.5, 'open-lock': 0.5, 'knowledge:nature': 0.5})
        self.assertEqual(sheet['skillTotals']['jump'], 0)
        self.assertNotIn('open-lock', sheet['skillTotals'])
        self.assertEqual(sheet['skillTotals']['knowledge:nature'], 0)
        self.assertIn('listen', sheet['skillTotals'])
        self.assertEqual(self.sheet()['skillTotals'], {})

    def test_feat_and_nature_sense(self):
        sheet = self.sheet(('druid',), skill_ranks={'knowledge:nature': 1, 'survival': 1, 'jump': 1},
                           feat_ids=['acrobatic'])
        self.assertEqual(sheet['skillTotals']['knowledge:nature'], 3)
        self.assertEqual(sheet['skillTotals']['survival'], 3)
        self.assertEqual(sheet['skillTotals']['jump'], 3)
        fallen = self.sheet(('druid',), skill_ranks={'knowledge:nature': 1}, fallen_class_ids=['druid'])
        self.assertEqual(fallen['skillTotals']['knowledge:nature'], 1)

    def test_feat_missing_rank_and_specialty(self):
        feats = self.core['feats']['byId']
        result = check_feat_selection(feats, 'mounted-combat', {'feats': [], 'skillRanks': {}})
        self.assertEqual(result['status'], 'ineligible')
        result = check_feat_selection(feats, 'lasting-inspiration', {'feats': [], 'characterLevel': 21,
                                      'skillRanks': {'perform:dance': 25}})
        self.assertNotIn('perform ≥ 25', result['failed'])

    def test_synergies_unconditional_and_conditional(self):
        effects, rows = synergies(self.core, {'bluff': 5, 'knowledge:arcana': 5, 'craft:weaving': 5})
        self.assertTrue(any(x[0]['statId'] == 'skill:spellcraft' for x in effects))
        self.assertTrue(any(x['sourceId'] == 'synergy:craft-to-appraise' for x in rows))
        self.assertFalse(synergies(self.core, {'bluff': 4.5})[0])
        sheet = self.sheet(skill_ranks={'bluff': 5, 'diplomacy': 1})
        self.assertEqual(sheet['skillTotals']['diplomacy'], 3)
        self.assertTrue(any(r['sourceId'] == 'synergy:bluff-to-disguise' for r in sheet['situationalBonuses']))

    def test_minotaur_size_once(self):
        race = next(x for x in self.core['progression']['races'] if x['id'] == 'minotaur')
        for block in ('own', 'effective'):
            self.assertEqual(race[block]['skillBonuses'][0]['bonusType'], 'size')
        history = replay_level_history(self.core, ['fighter'], racial_hit_dice=6, level_adjustment=2)
        sheet = derive_sheet(self.core, history, 'minotaur', self.scores, skill_ranks={'hide': 0})
        self.assertEqual(sheet['skillTotals']['hide'], -4)
        self.assertNotIn('conditional-racial-skill-bonus', sheet['needsReview'])

    def test_movement_and_nonproficiency(self):
        sheet = self.sheet(('barbarian',), skill_ranks={'jump': 1, 'climb': 1}, natural_speeds={'climb': 20})
        self.assertEqual(sheet['skillTotals']['jump'], 5)
        self.assertEqual(sheet['skillTotals']['climb'], 9)
        plate = dict(instanceId='plate', itemId='armor:full-plate', fitted=True)
        untrained = self.sheet(('wizard',), equipment=[plate], skill_ranks={'ride': 1, 'jump': 1})
        trained = self.sheet(('fighter',), equipment=[plate], skill_ranks={'ride': 1, 'jump': 1})
        self.assertEqual(untrained['abilityChecks']['str'], -6)
        self.assertEqual(untrained['skillTotals']['ride'], -5)
        self.assertEqual(trained['abilityChecks']['str'], 0)
        self.assertEqual(untrained['skillTotals']['jump'], trained['skillTotals']['jump'])
        self.assertEqual(untrained['attacks'][0]['attackBonus'], trained['attacks'][0]['attackBonus'] - 7)

    def test_record_domain_skills_and_language_purchase(self):
        from tools.level_choices import record_level_choices
        actor = dict(classChoices=[], xp=0, abilityScores=dict(self.scores), maxHp=0)
        choices = dict(hitDieRoll=8, abilityIncreases={},
                       skillRanks={'appraise': 4, 'speak-language:elven': 1},
                       featChoices=[{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}],
                       domains=['wealth', 'travel'])
        leveled = record_level_choices(self.core, actor, 'human', class_id='cleric', choices=choices,
                                       current_alignment={'alignmentId': 'NG', 'deityKnown': True})
        self.assertEqual(leveled['skillRanks']['appraise'], 4)
        sheet = self.sheet(('cleric',), skill_ranks=leveled['skillRanks'], domains=leveled['domains'])
        self.assertEqual(sheet['skillTotals']['appraise'], 7)
        self.assertEqual(sheet['purchasedLanguages'], ['elven'])
        self.assertNotIn('speak-language:elven', sheet['skillTotals'])
        choices['skillRanks'] = {'speak-language:druidic': 1}
        with self.assertRaisesRegex(ValueError, 'secret language'):
            record_level_choices(self.core, actor, 'human', class_id='cleric', choices=choices,
                                 current_alignment={'alignmentId': 'NG', 'deityKnown': True})

    def test_domain_community_competence_stacking(self):
        sheet = self.sheet(('cleric',), skill_ranks={'diplomacy': 1}, domains=['community'])
        self.assertEqual(sheet['skillTotals']['diplomacy'], 3)
        effect = dict(id='other', operation='modifier', statId='skill:diplomacy', amount=3,
                      bonusType='competence', stacking='highest-same-type')
        sheet = self.sheet(('cleric',), skill_ranks={'diplomacy': 1}, domains=['community'],
                           active_effects=[(effect, {})])
        self.assertEqual(sheet['skillTotals']['diplomacy'], 4)
        fallen = self.sheet(('cleric',), skill_ranks={'diplomacy': 1}, domains=['community'],
                            fallen_class_ids=['cleric'])
        self.assertEqual(fallen['skillTotals']['diplomacy'], 1)

    def test_all_skill_feats_apply_once(self):
        feats = self.core['effects']['featEffectsByFeatId']
        for feat in ('acrobatic', 'agile', 'alertness', 'animal-affinity', 'athletic', 'deceitful',
                     'deft-hands', 'diligent', 'investigator', 'magical-aptitude', 'negotiator',
                     'nimble-fingers', 'persuasive', 'self-sufficient', 'stealthy'):
            for effect in feats[feat]:
                skill = effect['statId'].removeprefix('skill:')
                with self.subTest(feat=feat, skill=skill):
                    baseline = self.sheet(skill_ranks={skill: 1})['skillTotals'][skill]
                    modified = self.sheet(skill_ranks={skill: 1}, feat_ids=[feat],
                                          feat_choices=[{'featId': feat}])['skillTotals'][skill]
                    self.assertEqual(modified - baseline, 2)

    def test_every_synergy_threshold_and_target(self):
        from tools.skill_rules import slug
        rules = self.core['skills']['synergies']
        self.assertEqual(len(rules), 29)
        for rule in rules:
            source = rule['from']
            base = source['skillId']
            specialty = source.get('specialty')
            key = base + (':' + slug(specialty) if specialty else
                          ':dance' if base == 'perform' else ':weaving' if base == 'craft' else '')
            with self.subTest(rule=rule['id']):
                self.assertEqual(synergies(self.core, {key: rule['minRanks'] - 0.5}), ([], []))
                effects, rows = synergies(self.core, {key: rule['minRanks']})
                if rule.get('condition') or rule.get('toCheck') or not rule.get('to'):
                    self.assertTrue(any(row['sourceId'] == 'synergy:' + rule['id'] for row in rows))
                else:
                    self.assertTrue(any(row[0]['id'].startswith('synergy:' + rule['id'] + ':') for row in effects))

    def test_source_anchors_for_specific_grants(self):
        from tools.organize_core import ROOT
        text = canon_path('RACES.txt').read_text(encoding='utf-8')
        race = next(row for row in self.core['progression']['races'] if row['id'] == 'minotaur')
        trait = next(row for row in race['traits'] if row['id'] == 'minotaur-trait-02')
        self.assertIn(trait['text'], text)
        self.assertIn('Large size', trait['text'])
        druid = next(row for row in self.core['progression']['classes'] if row['id'] == 'druid')
        sense = next(row for row in druid['abilities'] if row['id'] == 'nature-sense')
        self.assertIn(sense['description'], canon_path('DRUID.txt').read_text(encoding='utf-8'))
        from tools.skill_rules import UNVERIFIED_SYNERGIES, UNVERIFIED_SYNERGY_TEXTS
        canon = canon_path('SKILLS.txt').read_text(encoding='utf-8').replace('\'', "'").replace('–', '-')
        missing = {rule['id'] for rule in self.core['skills']['synergies']
                   if rule['text'].replace('\'', "'").replace('–', '-') not in canon}
        self.assertEqual(missing, set())
        self.assertFalse({rule['id'] for rule in self.core['skills']['synergies']} & UNVERIFIED_SYNERGIES)
        for skill in self.core['skills']['skills']:
            for part in skill['parts']:
                self.assertFalse({block.get('text') for block in part['blocks']} & UNVERIFIED_SYNERGY_TEXTS)
