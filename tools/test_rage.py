import json
import unittest
from pathlib import Path

from tools.class_abilities import (class_sheet_modifiers, rage_blocked_feat_ids,
                                   rage_blocked_skill_ids, rage_profile, rage_sheet_effects,
                                   rage_uses_per_day)
from tools.derived_stats import derive_sheet
from tools.state_changes import end_rage, transition

CORE = json.loads((Path(__file__).resolve().parents[1] / 'dnd-core.json').read_text())


def _barbarian(core, class_levels, *, ability_mod=None, alignment_id=None, fallen_class_ids=()):
    return rage_profile(core, class_levels, ability_mod=ability_mod, alignment_id=alignment_id,
                        fallen_class_ids=fallen_class_ids)


class RageCorpusTest(unittest.TestCase):
    def test_rage_restrictions_match_skill_and_feat_corpora(self):
        rage = next(a for a in next(c for c in CORE['progression']['classes']
                                    if c['id'] == 'barbarian')['abilities'] if a['id'] == 'rage')
        restrictions, feat_rules = rage['restrictions'], rage['featRestrictions']
        skills = {skill['id']: (skill.get('keyAbility') or '').casefold() for skill in CORE['skills']['skills']}
        self.assertTrue(set(restrictions['allowedSkillIds']) <= skills.keys())
        self.assertTrue(set(restrictions['blockedSkillIds']) <= skills.keys())
        self.assertTrue(set(restrictions['blockedSkillAbilityKeys']) <= {'str', 'dex', 'con', 'int', 'wis', 'cha'})
        self.assertEqual(restrictions['blockedActivationMethodIds'][-2:],
                         ['spell-trigger', 'spell-completion'])
        feats = CORE['feats']['byId']
        self.assertTrue(set(feat_rules['blockedFeatIds']) <= feats.keys())
        self.assertTrue(set(feat_rules['blockedFeatCategoryIds']) <= CORE['feats']['categoriesById'].keys())
        self.assertIn('metamagic', feats['empower-spell']['categoryIds'])
        self.assertIn('item-creation', feats['craft-wondrous-item']['categoryIds'])

    def test_post_rage_rows_are_not_tagged_raging(self):
        rage = next(a for a in next(c for c in CORE['progression']['classes']
                                    if c['id'] == 'barbarian')['abilities'] if a['id'] == 'rage')
        states = [row['state'] for row in rage['effects']
                  if (row.get('excerpt') or '').startswith('At the end of the rage')]
        self.assertEqual(states, ['Post-rage fatigue', 'Post-rage fatigue'])

    def test_rage_machine_ends_into_a_per_encounter_spent_state(self):
        machine = CORE['effects']['stateChangesById']['rage']
        endings = {rule['to'] for rule in machine['transitions'] if rule['event'] == 'rage-ended'}
        resets = [rule for rule in machine['transitions'] if rule['event'] == 'encounter-ended']
        self.assertEqual(endings, {'spent'})
        self.assertEqual([(rule['from'], rule['to']) for rule in resets], [(['spent'], 'inactive')])


class RageProfileTest(unittest.TestCase):
    def test_tier_ladder_follows_rage_greater_and_mighty(self):
        expected = {1: (4, 2), 10: (4, 2), 11: (6, 3), 19: (6, 3), 20: (8, 4)}
        for level, (score_bonus, will_bonus) in expected.items():
            profile = _barbarian(CORE, {'barbarian': level})
            self.assertEqual((profile['strengthBonus'], profile['constitutionBonus'],
                              profile['willMoraleBonus'], profile['acPenalty'],
                              profile['hitPointsPerLevel']),
                             (score_bonus, score_bonus, will_bonus, -2, score_bonus // 2), level)

    def test_indomitable_will_adds_untyped_enchantment_save(self):
        self.assertEqual(_barbarian(CORE, {'barbarian': 13})['willVsEnchantmentBonus'], 0)
        for level in (14, 20):
            self.assertEqual(_barbarian(CORE, {'barbarian': level})['willVsEnchantmentBonus'], 4)

    def test_duration_and_improved_constitution(self):
        profile = _barbarian(CORE, {'barbarian': 5}, ability_mod={'con': 1})
        self.assertEqual((profile['improvedConstitutionModifier'], profile['durationRounds']), (3, 6))
        self.assertEqual(profile['durationFormula'], '3 + improved Con modifier rounds')
        mighty = _barbarian(CORE, {'barbarian': 20}, ability_mod={'con': 2})
        self.assertEqual((mighty['improvedConstitutionModifier'], mighty['durationRounds']), (6, 9))
        without = _barbarian(CORE, {'barbarian': 5})
        self.assertIsNone(without['durationRounds'])

    def test_tireless_rage_boundary_and_fatigue_machine(self):
        self.assertTrue(_barbarian(CORE, {'barbarian': 16})['fatiguesAfterRage'])
        self.assertFalse(_barbarian(CORE, {'barbarian': 17})['fatiguesAfterRage'])

    def test_uses_per_day_and_alignment_gate(self):
        self.assertEqual(_barbarian(CORE, {'barbarian': 4})['usesPerDay'], 2)
        self.assertEqual(_barbarian(CORE, {'barbarian': 20})['usesPerDay'], 6)
        lawful = _barbarian(CORE, {'barbarian': 4}, alignment_id='LG')
        self.assertEqual(lawful['usesPerDay'], 0)
        self.assertEqual(rage_uses_per_day(CORE, {'barbarian': 4}, alignment_id='CN'), 2)

    def test_no_profile_without_barbarian_or_fallen_class(self):
        self.assertIsNone(_barbarian(CORE, {'rogue': 3}))
        self.assertIsNone(_barbarian(CORE, {'barbarian': 6}, fallen_class_ids=('barbarian',)))

    def test_entry_and_restrictions_are_exposed(self):
        profile = _barbarian(CORE, {'barbarian': 1})
        self.assertEqual((profile['entry']['actionCost'], profile['entry']['oncePerEncounter'],
                          profile['entry']['onlyDuringOwnAction']), ('none', True, True))
        self.assertEqual(profile['restrictions']['allowedSkillIds'],
                         ['balance', 'escape-artist', 'intimidate', 'ride'])
        self.assertTrue(profile['featRestrictions']['blockedFeatIds'] == ['combat-expertise'])


class RageSheetEffectsTest(unittest.TestCase):
    def test_sheet_effects_while_raging(self):
        effects = rage_sheet_effects(CORE, {'barbarian': 10}, raging=True)
        by_stat = {}
        for effect in effects:
            by_stat.setdefault(effect['statId'], []).append(effect)
        self.assertEqual(by_stat['ability:str'][0]['amount'], 4)
        self.assertEqual(by_stat['ability:con'][0]['amount'], 4)
        will = by_stat['save:will']
        self.assertEqual(len(will), 1)
        self.assertEqual((will[0]['amount'], will[0]['bonusType']), (2, 'morale'))
        self.assertEqual(by_stat['ac'][0]['amount'], -2)
        temp_max = [e for e in effects if e['operation'] == 'temporary-max-hit-points']
        self.assertEqual(len(temp_max), 1)
        # The improved Constitution raises hit points 2 per level while raging.
        self.assertEqual((temp_max[0]['amount'], temp_max[0]['perLevel']), (20, 2))
        self.assertEqual({effect['stacking'] for effect in effects
                          if effect.get('bonusType') is None and 'stacking' in effect}, {'sum'})
        self.assertEqual(next(effect['stacking'] for effect in effects if effect['bonusType']),
                         'highest-same-type')

    def test_indomitable_will_rides_save_against_context(self):
        effects = rage_sheet_effects(CORE, {'barbarian': 14}, raging=True)
        enchanted = [effect for effect in effects if effect.get('requires')]
        self.assertEqual(len(enchanted), 1)
        self.assertEqual(enchanted[0]['requires'], {'saveAgainst': 'school:enchantment'})
        self.assertEqual((enchanted[0]['statId'], enchanted[0]['amount'], enchanted[0]['bonusType']),
                         ('save:will', 4, None))

    def test_tier_and_gates_flow_into_sheet_effects(self):
        self.assertEqual([e['amount'] for e in rage_sheet_effects(CORE, {'barbarian': 20}, raging=True)
                          if e['statId'] == 'ability:str'], [8])
        self.assertEqual(rage_sheet_effects(CORE, {'barbarian': 5}, raging=True, alignment_id='LE'), [])
        self.assertEqual(rage_sheet_effects(CORE, {'barbarian': 5}), [])
        self.assertEqual(rage_sheet_effects(CORE, {'barbarian': 6}, raging=True,
                                            fallen_class_ids=('barbarian',)), [])

    def test_class_sheet_modifiers_raging_flag(self):
        calm = class_sheet_modifiers(CORE, {'barbarian': 5})[0]
        raging = class_sheet_modifiers(CORE, {'barbarian': 5}, raging=True)[0]
        rage_stats = {'ability:str', 'ability:con', 'save:will', 'ac'}
        self.assertFalse(any(effect['statId'] in rage_stats for effect in calm))
        self.assertTrue(rage_stats <= {effect['statId'] for effect in raging})


class RageRestrictionConsumersTest(unittest.TestCase):
    def test_blocked_skills_match_the_prose(self):
        blocked = rage_blocked_skill_ids(CORE)
        for skill_id in ('bluff', 'tumble', 'spellcraft', 'diplomacy', 'move-silently',
                         'concentration'):
            self.assertIn(skill_id, blocked, skill_id)
        for skill_id in ('balance', 'escape-artist', 'intimidate', 'ride'):
            self.assertNotIn(skill_id, blocked, skill_id)
        for skill_id in ('survival', 'spot', 'listen', 'jump', 'craft-armorsmithing'):
            self.assertNotIn(skill_id, blocked, skill_id)

    def test_blocked_feats_match_the_prose(self):
        blocked = rage_blocked_feat_ids(CORE, {'combat-expertise', 'empower-spell',
                                               'craft-wondrous-item', 'power-attack', 'dodge'})
        self.assertEqual(blocked, ['combat-expertise', 'craft-wondrous-item', 'empower-spell'])
        self.assertEqual(rage_blocked_feat_ids(CORE, set()), [])


class RageStateAndSheetIntegrationTest(unittest.TestCase):
    def test_rage_is_once_per_encounter_and_resets_after(self):
        raging, _ = transition(CORE, 'rage', None, 'rage-started')
        ended, fatigue = end_rage(CORE, raging, None, 5)
        self.assertEqual(ended['id'], 'spent')
        self.assertEqual(fatigue['id'], 'fatigued')
        spent, events = transition(CORE, 'rage', ended, 'rage-started')
        self.assertEqual((spent['id'], events), ('spent', []))
        reset, _ = transition(CORE, 'rage', spent, 'encounter-ended')
        self.assertEqual(reset['id'], 'inactive')
        reentered, _ = transition(CORE, 'rage', reset, 'rage-started')
        self.assertEqual(reentered['id'], 'raging')

    def test_sheet_applies_rage_to_scores_saves_and_ac(self):
        history = dict(characterLevel=3, classLevels={'barbarian': 3},
                       classBaseCombat=dict(bab=3, fort=3, ref=3, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        calm = derive_sheet(CORE, history, 'human', scores)
        raging = derive_sheet(CORE, history, 'human', scores, raging=True)
        self.assertEqual(raging['saves']['fort'], calm['saves']['fort'] + 2)
        self.assertEqual(raging['saves']['will'], calm['saves']['will'] + 2)
        self.assertEqual(raging['saves']['ref'], calm['saves']['ref'])
        self.assertEqual(raging['ac']['normal']['total'], calm['ac']['normal']['total'] - 2)
        self.assertEqual(raging['attacks'][0]['attackBonus'], calm['attacks'][0]['attackBonus'] + 2)

    def test_sheet_omits_blocked_skills_while_raging(self):
        history = dict(characterLevel=3, classLevels={'barbarian': 3},
                       classBaseCombat=dict(bab=3, fort=3, ref=3, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        ranks = {'ride': 4, 'tumble': 4, 'survival': 4, 'concentration': 4, 'intimidate': 4}
        calm = derive_sheet(CORE, history, 'human', scores, skill_ranks=ranks)
        raging = derive_sheet(CORE, history, 'human', scores, skill_ranks=ranks, raging=True)
        for skill_id in ('bluff', 'tumble', 'spellcraft', 'concentration'):
            self.assertIn(skill_id, raging['skillsBlockedWhileRaging'])
            self.assertNotIn(skill_id, raging['skillTotals'])
        for skill_id in ('bluff', 'tumble', 'concentration'):
            self.assertIn(skill_id, calm['skillTotals'])
        for skill_id in ('ride', 'intimidate', 'survival'):
            self.assertNotIn(skill_id, raging['skillsBlockedWhileRaging'])
            self.assertEqual(raging['skillTotals'][skill_id], calm['skillTotals'][skill_id])
