"""The reputation machines: the class-level score, the reputation feats, the
caller-rolled check composition, and the recognizer-scoped skill effects."""
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.reputation import (reputation_plan, recognition_skill_adjustments,
                              reputation_check, selected_reputation)
from tools.sheet_effects import modifier_total

CORE = load_core()


def plan(**overrides):
    levels = overrides.pop('class_levels', {'barbarian': 8, 'cleric': 6})
    return reputation_plan(CORE, class_levels=levels, **overrides)


class ScoreTableTest(unittest.TestCase):
    def test_the_canon_example_scores_3(self):
        self.assertEqual(plan()['bonus'], 3)
        self.assertEqual(plan()['blockers'], [])

    def test_a_seventh_cleric_level_reaches_4(self):
        self.assertEqual(plan(class_levels={'barbarian': 8, 'cleric': 7})['bonus'], 4)

    def test_a_ninth_barbarian_level_does_not(self):
        self.assertEqual(plan(class_levels={'barbarian': 9, 'cleric': 6})['bonus'], 3)

    def test_a_first_bard_starts_famous_a_commoner_does_not(self):
        self.assertEqual(plan(class_levels={'bard': 1})['bonus'], 1)
        self.assertEqual(plan(class_levels={'commoner': 1})['bonus'], 0)

    def test_the_score_sums_per_class_not_character_level(self):
        self.assertEqual(plan(class_levels={'barbarian': 4, 'cleric': 4})['bonus'], 2)
        self.assertEqual(plan(class_levels={'fighter': 8})['bonus'], 2)

    def test_an_off_table_class_blocks_until_the_caller_assigns_a_column(self):
        self.assertEqual(plan(class_levels={'assassin': 4})['blockers'],
                         ['assassin-needs-a-reputation-column'])
        assigned = plan(class_levels={'assassin': 4}, columns_by_class_id={'assassin': 'B'})
        self.assertEqual(assigned['blockers'], [])
        self.assertEqual(assigned['bonus'], 1)

    def test_a_caller_column_must_be_a_table_column(self):
        self.assertEqual(plan(class_levels={'assassin': 4}, columns_by_class_id={'assassin': 'E'})['blockers'],
                         ['assassin-reputation-column-is-not-a-table-column'])

    def test_levels_outside_the_table_block(self):
        self.assertEqual(plan(class_levels={'barbarian': 0})['blockers'],
                         ['barbarian-reputation-level-is-outside-the-reputation-table'])
        self.assertEqual(plan(class_levels={'barbarian': 21})['blockers'],
                         ['barbarian-reputation-level-is-outside-the-reputation-table'])
        self.assertEqual(plan(class_levels={'barbarian': 'eight'})['blockers'],
                         ['barbarian-reputation-level-must-be-a-whole-number'])


class FeatAndIdentityTest(unittest.TestCase):
    def test_the_reputation_feats_shift_the_bonus_by_3(self):
        self.assertEqual(plan(feat_ids=['dodge', 'renown'])['bonus'], 6)
        self.assertEqual(plan(feat_ids=['low-profile'])['bonus'], 0)

    def test_low_profile_and_renown_refuse_to_coexist(self):
        self.assertEqual(plan(feat_ids=['low-profile', 'renown'])['blockers'],
                         ['low-profile-and-renown-are-mutually-exclusive'])

    def test_additional_reputation_is_the_callers_deeds_ledger(self):
        self.assertEqual(plan(additional_reputation=2)['bonus'], 5)
        self.assertEqual(plan(additional_reputation=-1)['bonus'], 2)
        self.assertEqual(plan(additional_reputation='fame')['blockers'],
                         ['additional-reputation-must-be-a-whole-number'])

    def test_identities_track_separate_scores(self):
        result = plan(identity_adjustments={'the-crimson-cavalier': 2})
        self.assertEqual(result['byIdentity'], {'true identity': 3, 'the-crimson-cavalier': 5})
        self.assertEqual(plan(identity_adjustments={'tallin': -1})['byIdentity']['tallin'], 2)
        self.assertEqual(plan(identity_adjustments={'': 1})['blockers'],
                         ['identity-names-must-be-non-empty'])
        self.assertEqual(plan(identity_adjustments={'tallin': 'many'})['blockers'],
                         ['identity-adjustments-must-be-whole-numbers'])

    def test_the_commit_refuses_standing_blockers(self):
        with self.assertRaises(ValueError):
            selected_reputation(CORE, class_levels={'assassin': 4})
        self.assertEqual(selected_reputation(CORE, class_levels={'barbarian': 8, 'cleric': 6})['bonus'], 3)


class ReputationCheckTest(unittest.TestCase):
    def test_the_composition_is_bonus_plus_recognizer_int_against_dc_25(self):
        check = reputation_check(CORE, reputation_bonus=3, recognizer_int_modifier=1)
        self.assertEqual(check['die'], '1d20')
        self.assertEqual(check['standardDc'], 25)
        self.assertEqual(check['totalModifier'], 4)

    def test_a_knowledge_bonus_substitutes_for_the_int_modifier(self):
        check = reputation_check(CORE, reputation_bonus=3, recognizer_knowledge_bonus=6)
        self.assertEqual(check['totalModifier'], 9)
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus=3, recognizer_int_modifier=1,
                             recognizer_knowledge_bonus=6)
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus=3)

    def test_the_situational_modifiers_ride_the_check(self):
        check = reputation_check(CORE, reputation_bonus=1, recognizer_int_modifier=0,
                                 situational_modifier_ids=['famous', 'profession-or-social-circle'])
        self.assertEqual(check['situationalModifiers'], {'famous': 10, 'profession-or-social-circle': 5})
        self.assertEqual(check['totalModifier'], 16)
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus=1, recognizer_int_modifier=0,
                             situational_modifier_ids=['notorious'])

    def test_check_adjustments_carry_caller_totalled_stat_rows(self):
        check = reputation_check(CORE, reputation_bonus=3, recognizer_int_modifier=0,
                                 check_adjustments=(1,))
        self.assertEqual(check['totalModifier'], 4)
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus=3, recognizer_int_modifier=0,
                             check_adjustments=('distinctive',))

    def test_the_distinctive_trait_row_rides_the_reputation_check_stat(self):
        rows = CORE['effects']['traitEffectsByTraitId']['distinctive']
        self.assertEqual(modifier_total('reputation-check', [(row, {}) for row in rows]), 1)

    def test_non_whole_inputs_refuse(self):
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus='famous', recognizer_int_modifier=0)
        with self.assertRaises(ValueError):
            reputation_check(CORE, reputation_bonus=3, recognizer_int_modifier=1.5)


class RecognitionTest(unittest.TestCase):
    def test_a_positive_opinion_grants_the_bonus_on_the_four_skills(self):
        self.assertEqual(recognition_skill_adjustments(CORE, reputation_bonus=2,
                                                       recognizer_int=6, opinion='positive'),
                         {'bluff': 2, 'diplomacy': 2, 'gather-information': 2, 'perform': 2})

    def test_a_negative_opinion_imposes_it_on_bluff_and_intimidate(self):
        self.assertEqual(recognition_skill_adjustments(CORE, reputation_bonus=2,
                                                       recognizer_int=6, opinion='negative'),
                         {'bluff': -2, 'intimidate': -2})

    def test_a_recognizer_below_intelligence_5_has_no_opinion_effect(self):
        with self.assertRaises(ValueError):
            recognition_skill_adjustments(CORE, reputation_bonus=2, recognizer_int=4,
                                          opinion='positive')

    def test_the_opinion_and_the_numbers_refuse_nonsense(self):
        with self.assertRaises(ValueError):
            recognition_skill_adjustments(CORE, reputation_bonus=2, recognizer_int=6,
                                          opinion='jealous')
        with self.assertRaises(ValueError):
            recognition_skill_adjustments(CORE, reputation_bonus='high', recognizer_int=6,
                                          opinion='positive')
        with self.assertRaises(ValueError):
            recognition_skill_adjustments(CORE, reputation_bonus=2, recognizer_int='five',
                                          opinion='positive')


class MainPipeTest(unittest.TestCase):
    def test_the_reputation_feats_are_standard_variant_gated_records(self):
        by_id = CORE['feats']['byId']
        for feat_id, amount in (('low-profile', -3), ('renown', 3)):
            record = by_id[feat_id]
            self.assertEqual(record['variantId'], 'reputation')
            self.assertEqual(record['benefitAmount'], amount)
            self.assertEqual(record['source']['file'], 'REPUTATION.txt')
            self.assertIn('Benefit: ', record['text'])
            self.assertIn('Special: ', record['text'])

    def test_the_rows_agree_with_the_canon_parsed_amounts(self):
        rows = CORE['effects']['featEffectsByFeatId']
        self.assertEqual(modifier_total('reputation-bonus',
                                        [(row, {}) for row in rows['low-profile']]), -3)
        self.assertEqual(modifier_total('reputation-bonus',
                                        [(row, {}) for row in rows['renown']]), 3)

    def test_the_plan_totals_the_feats_through_the_baked_rows(self):
        self.assertEqual(plan(feat_ids=['renown', 'dodge'])['featIds'], ['renown'])
        self.assertEqual(plan(feat_ids=['renown', 'dodge'])['bonus'], 6)


class SheetReputationTest(unittest.TestCase):
    def sheet(self, **options):
        history = replay_level_history(CORE, ['bard'])
        scores = {'str': 10, 'dex': 10, 'con': 10, 'int': 10, 'wis': 10, 'cha': 10}
        return derive_sheet(CORE, history, 'human', scores, **options)

    def test_off_the_variant_the_sheet_carries_no_reputation_surface(self):
        self.assertIsNone(self.sheet()['reputation'])

    def test_on_the_variant_the_sheet_reports_the_bonus_per_identity(self):
        sheet = self.sheet(campaign_variants=['reputation'])
        self.assertEqual(sheet['reputation'], {'bonus': 1, 'byIdentity': {'true identity': 1}})

    def test_owned_reputation_feats_and_deeds_ride_the_block(self):
        sheet = self.sheet(campaign_variants=['reputation'], feat_ids=['renown'],
                           reputation_deeds=2)
        self.assertEqual(sheet['reputation']['bonus'], 6)
        self.assertEqual(sheet['reputation']['byIdentity'], {'true identity': 6})

    def test_an_unknown_sheet_feat_id_fails_closed(self):
        with self.assertRaises(ValueError):
            self.sheet(feat_ids=['low-profil'])

    def test_a_variant_gated_feat_requires_its_variant(self):
        with self.assertRaises(ValueError):
            self.sheet(feat_ids=['renown'])
        self.sheet(feat_ids=['renown'], campaign_variants=['reputation'])

    def test_unknown_variant_tokens_fail_closed(self):
        with self.assertRaises(ValueError):
            self.sheet(campaign_variants=['reputaion'])

    def test_an_off_table_class_refuses_until_a_column_is_assigned(self):
        history = replay_level_history(CORE, ['assassin'])
        scores = {'str': 10, 'dex': 10, 'con': 10, 'int': 10, 'wis': 10, 'cha': 10}
        with self.assertRaises(ValueError):
            derive_sheet(CORE, history, 'human', scores, campaign_variants=['reputation'])
        sheet = derive_sheet(CORE, history, 'human', scores, campaign_variants=['reputation'],
                             reputation_columns={'assassin': 'B'})
        self.assertEqual(sheet['reputation']['bonus'], 0)  # column B starts at +0


if __name__ == '__main__':
    unittest.main()
