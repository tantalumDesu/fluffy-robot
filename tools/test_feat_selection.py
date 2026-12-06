import json
import unittest

from tools.feat_selection import check_feat_selection
from tools.core_cache import load_core
from tools.organize_core import PATH


class FeatSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feats = load_core()['feats']['byId']

    def status(self, feat, facts, **kwargs):
        return check_feat_selection(self.feats, feat, facts, **kwargs)['status']

    def test_all_feats_have_metadata(self):
        for feat in self.feats.values():
            self.assertTrue(feat['benefitText'])
            self.assertEqual(bool(feat['prerequisites']['text']) or feat['epic'], bool(feat['prerequisites']['allOf']))
            if feat['epic']:
                self.assertTrue(any(r['kind'] == 'level' and r['key'] == 'character' and r['minimum'] == 21
                                    for r in feat['prerequisites']['allOf']))
            for requirement in feat['prerequisites']['allOf']:
                if requirement['kind'] == 'feat':
                    self.assertIn(requirement['featId'], self.feats)

    def test_prerequisites_and_unknowns(self):
        self.assertEqual(self.status('power-attack', {'feats': [], 'abilityScores': {'str': 13}}), 'eligible')
        self.assertEqual(self.status('power-attack', {'feats': [], 'abilityScores': {'str': 12}}), 'ineligible')
        self.assertEqual(self.status('power-attack', {'feats': []}), 'needs-review')
        self.assertEqual(self.status('improved-familiar', {'feats': []}), 'needs-review')

    def test_baseline_score_takes_precedence_over_effective(self):
        self.assertEqual(self.status('power-attack', {'feats': [], 'baselineAbilityScores': {'str': 12},
                                                      'abilityScores': {'str': 16}}), 'ineligible')
        self.assertEqual(self.status('power-attack', {'feats': [], 'baselineAbilityScores': {'str': 13},
                                                      'abilityScores': {'str': 10}}), 'eligible')

    def test_targeted_prerequisites_and_repeatability(self):
        snapshot = {'feats': [{'featId': 'spell-focus', 'choices': {'schoolId': 'evocation'}}],
                    'validChoiceIdsByKey': {'schoolId': ['evocation', 'illusion']}}
        self.assertEqual(self.status('greater-spell-focus', snapshot, choices={'schoolId': 'illusion'}), 'ineligible')
        self.assertEqual(self.status('greater-spell-focus', snapshot, choices={'schoolId': 'evocation'}), 'eligible')
        self.assertEqual(self.status('spell-focus', snapshot, choices={'schoolId': 'evocation'}), 'ineligible')
        self.assertEqual(self.status('spell-focus', snapshot, choices={'schoolId': 'illusion'}), 'eligible')
        self.assertEqual(self.status('toughness', {'feats': [{'featId': 'toughness'}]}), 'eligible')
        self.assertEqual(self.status('alertness', {'feats': [{'featId': 'alertness', 'granted': True}]}), 'ineligible')

    def test_monk_bonus_slot_and_epic_gate(self):
        snapshot = {'feats': [], 'classLevels': {'monk': 1}, 'baseAttackBonus': 0}
        self.assertEqual(self.status('stunning-fist', snapshot), 'ineligible')
        self.assertEqual(self.status('stunning-fist', snapshot, monk_bonus_slot=1), 'eligible')
        self.assertEqual(self.status('stunning-fist', snapshot, monk_bonus_slot=2), 'ineligible')
        facts = {'feats': [], 'characterLevel': 20, 'sneakAttackDice': 8}
        self.assertEqual(self.status('improved-sneak-attack', facts), 'ineligible')
        self.assertEqual(self.status('improved-sneak-attack', dict(facts, characterLevel=21)), 'eligible')

    def test_exotic_strength_gate_uses_catalog_ids(self):
        snapshot = {'feats': [], 'baseAttackBonus': 1, 'abilityScores': {'str': 12}}
        self.assertEqual(self.status('exotic-weapon-proficiency', snapshot,
                                     choices={'weaponId': 'weapon:sword-bastard'}), 'ineligible')

    def test_maximum_normal_casting_thresholds_and_tradition(self):
        def qualifies(feat, levels, scores, **kwargs):
            facts = {'feats': [], 'characterLevel': 21, 'spellcastingLevels': levels, 'abilityScores': scores}
            return self.status(feat, facts, **kwargs)

        capacity, knowledge = 'improved-spell-capacity', 'spell-knowledge'
        for class_id, ability, level, score in (
                ('wizard', 'int', 17, 19), ('sorcerer', 'cha', 18, 19),
                ('cleric', 'wis', 17, 19), ('druid', 'wis', 17, 19),
                ('ranger', 'wis', 14, 20), ('ranger', 'wis', 15, 14),
                ('paladin', 'wis', 14, 20), ('paladin', 'wis', 15, 14),
                ('bard', 'cha', 16, 24), ('bard', 'cha', 17, 16),
                ('assassin', 'int', 7, 20), ('assassin', 'int', 8, 14),
                ('blackguard', 'wis', 7, 20), ('blackguard', 'wis', 8, 14)):
            with self.subTest(class_id=class_id, level=level):
                self.assertEqual(qualifies(capacity, {class_id: level}, {ability: score}), 'eligible')
                self.assertEqual(qualifies(capacity, {class_id: level}, {ability: score - 1}), 'ineligible')
                arcane = class_id in ('wizard', 'sorcerer', 'bard', 'assassin')
                self.assertEqual(qualifies(knowledge, {class_id: level}, {ability: score}, choices={'castingClassId': class_id}),
                                 'eligible' if arcane else 'ineligible')

        self.assertEqual(qualifies(capacity, {'wizard': 17, 'druid': 16}, {'int': 18, 'wis': 30}), 'ineligible')
        self.assertEqual(qualifies(capacity, {'wizard': 17, 'ranger': 14}, {'int': 19, 'wis': 14},
                                   choices={'castingClassId': 'ranger'}), 'ineligible')
        self.assertEqual(qualifies(knowledge, {'wizard': 17}, {}), 'needs-review')
        self.assertEqual(self.status(knowledge, {'feats': [], 'characterLevel': 21, 'casterLevel': 30,
                                                'abilityScores': {'int': 19}}), 'needs-review')

    def test_familiar_spell_requires_intelligence_and_confirmed_familiar(self):
        facts = dict(characterLevel=21, feats=[], abilityScores={'int': 25}, hasFamiliar=True,
                     eligibleChoiceIdsByFeat={'familiar-spell': ['chain-lightning']})
        def status(**updates):
            return self.status('familiar-spell', dict(facts, **updates), choices={'spellId': 'chain-lightning'})
        self.assertEqual(status(), 'eligible')
        self.assertEqual(status(hasFamiliar=False), 'ineligible')
        self.assertEqual(status(hasFamiliar=None), 'needs-review')
        self.assertEqual(status(abilityScores={'int': 24, 'cha': 30}), 'ineligible')

    def test_spell_mastery_can_be_taken_again_for_known_spells(self):
        facts = dict(feats=[{'featId': 'spell-mastery', 'choices': {'spellIds': ['read-magic']}}],
                     classLevels={'wizard': 2}, abilityScores={'int': 14}, knownWizardSpellIds=['grease', 'shield'])
        self.assertEqual(self.status('spell-mastery', facts, choices={'spellIds': ['grease', 'shield']}), 'eligible')
        self.assertEqual(self.status('spell-mastery', facts, choices={'spellIds': ['grease', 'fireball']}), 'ineligible')

    def test_monster_feat_prerequisites(self):
        for feat in ('flyby-attack', 'wingover'):
            self.assertEqual(self.status(feat, {'flySpeedFt': 40, 'feats': []}), 'eligible')
            self.assertEqual(self.status(feat, {'flySpeedFt': 0, 'feats': []}), 'ineligible')
            self.assertEqual(self.status(feat, {}), 'needs-review')
        self.assertEqual(self.status('multiattack', {'naturalAttackCount': 3, 'feats': []}), 'eligible')
        self.assertEqual(self.status('multiattack', {'naturalAttackCount': 2, 'feats': []}), 'ineligible')

    def test_audit_owned_feats_revalidates_with_current_state(self):
        from tools.feat_selection import audit_owned_feats
        owned = [dict(featId='dodge'), dict(featId='power-attack'),
                 dict(featId='weapon-specialization', choices={'weaponId': 'weapon:longsword'}),
                 dict(featId='weapon-focus', choices={'weaponId': 'weapon:longsword'})]
        current = dict(feats=owned, abilityScores={'dex': 13, 'str': 13}, classLevels={'fighter': 4},
                       baseAttackBonus=4, weaponProficiencies=['weapon:longsword'])
        records = {record['featId']: record for record in audit_owned_feats(self.feats, owned, current)}
        self.assertEqual({record['status'] for record in records.values()}, {'eligible'})
        # Dexterity falls below Dodge's prerequisite: flagged, not deleted.
        weak = dict(current, abilityScores={'dex': 12, 'str': 13})
        records = {record['featId']: record for record in audit_owned_feats(self.feats, owned, weak)}
        self.assertEqual(records['dodge']['status'], 'ineligible')
        self.assertIn('dex ≥ 13', records['dodge']['failed'])
        self.assertEqual(records['power-attack']['status'], 'eligible')
        # Weapon-bound feats are judged with the pick's own stored choice.
        mismatched = dict(current, feats=[*owned, dict(featId='weapon-focus', choices={'weaponId': 'weapon:longbow'})])
        reowned = [dict(featId='weapon-specialization', choices={'weaponId': 'weapon:longsword'}),
                   dict(featId='weapon-focus', choices={'weaponId': 'weapon:longbow'})]
        records = {record['featId']: record for record in audit_owned_feats(
            self.feats, reowned, dict(mismatched, feats=reowned))}
        self.assertEqual(records['weapon-specialization']['status'], 'ineligible')
        self.assertEqual(records['weapon-specialization']['failed'], ['weapon-focus'])
        # An absent current fact stays a review, never a silent pass.
        records = audit_owned_feats(self.feats, [dict(featId='dodge')], dict(feats=[dict(featId='dodge')]))
        self.assertEqual(records[0]['status'], 'needs-review')
        # A monk bonus feat fails when the slot no longer matches the current level.
        records = audit_owned_feats(self.feats, [dict(featId='stunning-fist', monkBonusSlot=1)],
                                    dict(feats=[], classLevels={'monk': 2}, abilityScores={'dex': 13, 'wis': 13},
                                         baseAttackBonus=2))
        self.assertEqual(records[0]['status'], 'ineligible')

    def test_proficiency_feats_fail_when_already_proficient(self):
        """The 2026-12-06 ruling: a proficiency feat is ineligible when the
        character already holds what it grants, so a drow cannot spend a feat
        on the rapier proficiency the race already gave."""
        from tools.class_abilities import feature_snapshot
        from tools.level_history import replay_level_history
        core = load_core()
        drow = dict(feature_snapshot(core, replay_level_history(core, ['wizard']), race_id='drow'), feats=[])
        fighter = dict(feature_snapshot(core, replay_level_history(core, ['fighter']), race_id='human'), feats=[])
        result = check_feat_selection(self.feats, 'martial-weapon-proficiency', drow,
                                      choices={'weaponId': 'weapon:rapier'})
        self.assertEqual(result['status'], 'ineligible')
        self.assertIn('You are already proficient with rapier', result['failed'])
        # A martial weapon the drow lacks is not redundant: no proficiency label.
        result = check_feat_selection(self.feats, 'martial-weapon-proficiency', drow,
                                      choices={'weaponId': 'weapon:longsword'})
        self.assertEqual(result['status'], 'needs-review')
        self.assertFalse([label for label in result['failed'] if 'already proficient' in label])
        # The fighter holds the whole martial category through the class grant.
        result = check_feat_selection(self.feats, 'martial-weapon-proficiency', fighter,
                                      choices={'weaponId': 'weapon:longsword'})
        self.assertEqual(result['status'], 'ineligible')
        self.assertIn('You are already proficient with longsword', result['failed'])
        # The simple feat is redundant only when the whole category is held:
        # the fighter's class grant covers every simple weapon.
        result = check_feat_selection(self.feats, 'simple-weapon-proficiency', fighter)
        self.assertEqual(result['status'], 'ineligible')
        self.assertIn('You are already proficient with all simple weapons', result['failed'])
        # The drow lacks the simple category, so the feat still buys something.
        self.assertEqual(check_feat_selection(self.feats, 'simple-weapon-proficiency', drow)['status'],
                         'eligible')
        # An owned whole-category grant makes the same feat redundant outright.
        owned = dict(drow, feats=[dict(featId='simple-weapon-proficiency', choices={})])
        self.assertEqual(check_feat_selection(self.feats, 'simple-weapon-proficiency', owned),
                         dict(status='ineligible',
                              failed=['Feat already possessed for this selection',
                                      'You are already proficient with all simple weapons'],
                              needsReview=[]))
        # Unknown proficiency facts stay review, never silently pass.
        result = check_feat_selection(self.feats, 'exotic-weapon-proficiency',
                                      {'feats': [], 'baseAttackBonus': 1, 'abilityScores': {'str': 13}},
                                      choices={'weaponId': 'weapon:sword-bastard'})
        self.assertEqual(result['status'], 'needs-review')
        self.assertIn('You are already proficient with sword-bastard', result['needsReview'])


class EpicLevelFloorTest(unittest.TestCase):
    """Every epic-flagged feat is hard-ineligible below character level 21
    (the baked 'character >= 21' prerequisite row), whatever else qualifies."""

    @classmethod
    def setUpClass(cls):
        cls.feats = load_core()['feats']['byId']

    def test_epic_feats_are_ineligible_below_21(self):
        facts = dict(characterLevel=10, classLevels={'barbarian': 10},
                     abilityScores=dict(str=16, dex=14, con=14, wis=14, cha=14),
                     skillRanks={'intimidate': 25}, feats=[dict(featId='rage')],
                     rageUsesPerDay=5)
        report = check_feat_selection(self.feats, 'terrifying-rage', facts)
        self.assertEqual(report['status'], 'ineligible')
        self.assertIn('character ≥ 21', report['failed'])
        monk = dict(characterLevel=19, classLevels={'monk': 19},
                    abilityScores=dict(str=14, dex=19, con=14, wis=19, cha=10),
                    feats=[dict(featId='improved-unarmed-strike'),
                           dict(featId='stunning-fist')])
        report = check_feat_selection(self.feats, 'improved-stunning-fist', monk)
        self.assertEqual(report['status'], 'ineligible')
        self.assertIn('character ≥ 21', report['failed'])

    def test_an_epic_feat_is_not_failed_on_level_at_24(self):
        facts = dict(characterLevel=24, classLevels={'barbarian': 20, 'fighter': 4},
                     abilityScores=dict(str=16, dex=14, con=14, wis=14, cha=14),
                     skillRanks={'intimidate': 25}, feats=[dict(featId='rage')],
                     rageUsesPerDay=5)
        report = check_feat_selection(self.feats, 'terrifying-rage', facts)
        self.assertNotEqual(report['status'], 'ineligible')
        self.assertNotIn('character ≥ 21', report['failed'] + report['needsReview'])
