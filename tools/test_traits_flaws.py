"""The traits-and-flaws variant: selection gates, helpers, sheet integration.

Every gate below is the canon Special line verbatim in effect; the sheet
integration proves the baked rows apply through derive_sheet exactly like
feat rows do, and that the context-gated rows ride along as adjudicate-only.
"""
from unittest import TestCase

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.sheet_effects import modifier_total
from tools.traits_flaws import (adjusted_speeds, cautious_defensive_ac_bonus,
                                flaw_bonus_feats, hp_per_level_adjustment,
                                murky_eyed_miss_chance, pathetic_ability_scores,
                                selected_traits_and_flaws, spellgifted_casting_level,
                                traits_and_flaws_plan)

SCORES = {'str': 10, 'dex': 10, 'con': 10, 'int': 10, 'wis': 10, 'cha': 10}


def history():
    return replay_level_history(load_core(), ['fighter'])


class SelectionGateTest(TestCase):
    """The Special-line gates and the two-and-two limits, as plan blockers."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def plan(self, **kwargs):
        return traits_and_flaws_plan(self.core, **kwargs)

    def test_unknown_campaign_variant_tokens_block(self):
        self.assertEqual(
            self.plan(campaign_variants=['reputaion'])['blockers'],
            ['unknown-campaign-variant:reputaion'])
        self.assertEqual(self.plan(campaign_variants=['reputation'])['blockers'], [])
        self.assertEqual(self.plan(campaign_variants=['complex-skill-checks'])['blockers'], [])

    def test_up_to_two_traits_and_two_flaws(self):
        self.assertEqual(self.plan(trait_ids=['hardy', 'plucky'])['blockers'], [])
        self.assertIn('too-many-traits', self.plan(
            trait_ids=['hardy', 'plucky', 'polite'])['blockers'])
        self.assertIn('too-many-flaws', self.plan(
            flaw_ids=['frail', 'weak-will', 'shaky'])['blockers'])

    def test_an_unknown_id_refuses_the_commit(self):
        with self.assertRaisesRegex(ValueError, 'Unknown trait'):
            selected_traits_and_flaws(self.core, trait_ids=['not-a-trait'])

    def test_quick_and_frail_require_constitution_4(self):
        self.assertIn('quick-requires-constitution-4',
                      self.plan(trait_ids=['quick'], ability_scores={**SCORES, 'con': 3})['blockers'])
        self.assertIn('frail-requires-constitution-4',
                      self.plan(flaw_ids=['frail'], ability_scores={**SCORES, 'con': 3})['blockers'])
        self.assertEqual(self.plan(trait_ids=['quick'], flaw_ids=['frail'],
                                   ability_scores={**SCORES, 'con': 4})['blockers'], [])

    def test_both_slows_require_land_speed_20_feet(self):
        self.assertIn('slow-trait-requires-land-speed-20-feet',
                      self.plan(trait_ids=['slow'], base_land_speed_ft=15)['blockers'])
        self.assertIn('slow-flaw-requires-land-speed-20-feet',
                      self.plan(flaw_ids=['slow'], base_land_speed_ft=15)['blockers'])

    def test_nightsighted_requires_darkvision(self):
        self.assertIn('nightsighted-requires-darkvision',
                      self.plan(trait_ids=['nightsighted'])['blockers'])
        self.assertEqual(self.plan(trait_ids=['nightsighted'], has_darkvision=True)['blockers'], [])

    def test_brawler_refuses_improved_unarmed_strike(self):
        self.assertIn('brawler-refuses-improved-unarmed-strike',
                      self.plan(trait_ids=['brawler'], owns_improved_unarmed_strike=True)['blockers'])

    def test_cautious_refuses_fear_immunity(self):
        self.assertIn('cautious-refuses-fear-immunity',
                      self.plan(trait_ids=['cautious'], has_fear_immunity=True)['blockers'])

    def test_illiterate_refuses_existing_illiteracy(self):
        self.assertIn('illiterate-refuses-existing-illiteracy',
                      self.plan(trait_ids=['illiterate'], already_illiterate=True)['blockers'])

    def test_the_variant_gated_traits_need_their_variants(self):
        self.assertIn('distinctive-requires-the-reputation-variant',
                      self.plan(trait_ids=['distinctive'])['blockers'])
        self.assertEqual(self.plan(trait_ids=['distinctive'],
                                   campaign_variants=['reputation'])['blockers'], [])
        self.assertIn('inattentive-trait-requires-the-complex-skill-checks-variant',
                      self.plan(trait_ids=['inattentive'])['blockers'])

    def test_pathetic_refuses_a_modifier_total_of_8_or_higher(self):
        strong = {**SCORES, 'str': 18, 'dex': 18}
        self.assertIn('pathetic-refuses-ability-modifier-total-8-or-higher',
                      self.plan(flaw_ids=['pathetic'], ability_scores=strong)['blockers'])
        self.assertEqual(self.plan(flaw_ids=['pathetic'], ability_scores=SCORES)['blockers'], [])

    def test_inattentive_may_repeat_but_others_may_not(self):
        self.assertEqual(self.plan(trait_ids=['inattentive', 'inattentive'],
                                   campaign_variants=['complex-skill-checks'])['blockers'], [])
        self.assertIn('duplicate-trait',
                      self.plan(trait_ids=['hardy', 'hardy'])['blockers'])

    def test_the_commit_raises_on_blockers_and_returns_the_selection(self):
        with self.assertRaisesRegex(ValueError, 'too-many-traits'):
            selected_traits_and_flaws(self.core, trait_ids=['hardy', 'plucky', 'polite'])
        plan = selected_traits_and_flaws(self.core, trait_ids=['hardy'], flaw_ids=['frail'],
                                         ability_scores={**SCORES, 'con': 4})
        self.assertEqual(plan['bonusFeats'], 1)
        self.assertEqual([record['id'] for record in plan['traits']], ['hardy'])
        self.assertEqual([record['id'] for record in plan['flaws']], ['frail'])


class FlawBonusFeatTest(TestCase):
    """Each flaw entitles one bonus feat beyond normal entitlements."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_each_flaw_is_one_bonus_feat(self):
        self.assertEqual(flaw_bonus_feats(self.core, ()), 0)
        self.assertEqual(flaw_bonus_feats(self.core, ('weak-will',)), 1)
        self.assertEqual(flaw_bonus_feats(self.core, ('weak-will', 'shaky')), 2)
        with self.assertRaisesRegex(ValueError, 'Unknown flaw'):
            flaw_bonus_feats(self.core, ('not-a-flaw',))


class HelperTest(TestCase):
    """The numbers no sheet stat carries, exactly as the corpus states them."""

    def test_per_level_hit_points(self):
        self.assertEqual(hp_per_level_adjustment(trait_ids=('slow',)), 1)
        self.assertEqual(hp_per_level_adjustment(trait_ids=('quick',)), -1)
        self.assertEqual(hp_per_level_adjustment(flaw_ids=('frail',)), -1)
        self.assertEqual(hp_per_level_adjustment(trait_ids=('quick', 'slow')), 0)

    def test_speeds(self):
        self.assertEqual(adjusted_speeds({'land': 30}, trait_ids=('quick',))['land'], 40)
        self.assertEqual(adjusted_speeds({'land': 30}, flaw_ids=('slow',))['land'], 15)
        self.assertEqual(adjusted_speeds({'land': 25}, flaw_ids=('slow',))['land'], 10)
        # Quick applies to the highest speed when there is no land speed.
        adjusted = adjusted_speeds({'swim': 40, 'fly': 60}, trait_ids=('quick',))
        self.assertEqual(adjusted['fly'], 70)
        self.assertEqual(adjusted['swim'], 40)

    def test_murky_eyed_doubles_the_roll_not_the_percent(self):
        self.assertEqual(murky_eyed_miss_chance(20),
                         dict(missChancePercent=20, rollCount=2))
        with self.assertRaisesRegex(ValueError, 'whole percent'):
            murky_eyed_miss_chance(12.5)

    def test_cautious_applies_only_on_defensive_fighting_or_total_defense(self):
        self.assertEqual(cautious_defensive_ac_bonus(), 0)
        self.assertEqual(cautious_defensive_ac_bonus(fighting_defensively=True), 1)
        self.assertEqual(cautious_defensive_ac_bonus(total_defense=True), 1)

    def test_spellgifted_shifts_by_school(self):
        self.assertEqual(spellgifted_casting_level(5, school_id='evocation',
                                                  chosen_school_id='evocation'), 6)
        self.assertEqual(spellgifted_casting_level(5, school_id='illusion',
                                                  chosen_school_id='evocation'), 4)
        with self.assertRaisesRegex(ValueError, 'positive whole number'):
            spellgifted_casting_level(0, school_id='evocation', chosen_school_id='evocation')

    def test_pathetic_reduces_one_score_by_two(self):
        reduced = pathetic_ability_scores(SCORES, 'str')
        self.assertEqual(reduced['str'], 8)
        self.assertEqual(reduced['dex'], 10)
        with self.assertRaisesRegex(ValueError, 'is not one'):
            pathetic_ability_scores(SCORES, 'luck')


class SheetIntegrationTest(TestCase):
    """The baked rows apply through derive_sheet like feat rows do."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def sheet(self, *, trait_picks=(), flaw_ids=(), skill_ranks=None):
        return derive_sheet(self.core, history(), 'human',
                            {'str': 10, 'dex': 10, 'con': 10, 'int': 10, 'wis': 10, 'cha': 10},
                            trait_picks=trait_picks, flaw_ids=flaw_ids,
                            skill_ranks=skill_ranks)

    def test_a_trait_saves_rows_apply(self):
        base = self.sheet()
        hardy = self.sheet(trait_picks=[dict(traitId='hardy', choices={})])
        self.assertEqual(hardy['saves']['fort'], base['saves']['fort'] + 1)

    def test_a_flaw_initiative_row_applies(self):
        base = self.sheet()
        unreactive = self.sheet(flaw_ids=['unreactive'])
        self.assertEqual(unreactive['initiativeModifier'], base['initiativeModifier'] - 6)

    def test_choice_gated_trait_rows_take_the_choices(self):
        ranks = {'concentration': 2}
        base = self.sheet(skill_ranks=ranks)
        focused = self.sheet(skill_ranks=ranks,
                             trait_picks=[dict(traitId='specialized',
                                               choices={'skillId': 'concentration'})])
        self.assertEqual(focused['skillTotals']['concentration'],
                         base['skillTotals']['concentration'] + 1)
        # the drawback's −2 rides the adjudicate-only conditional row, never
        # silently applied to the sibling skills of the same kind
        self.assertNotIn('whenOtherSkillOfSameKindAsChoice',
                         str(focused['skillTotals']))

    def test_modifier_total_reads_the_flaw_rows_directly(self):
        core = self.core
        rows = core['effects']['flawEffectsByFlawId']['weak-will']
        self.assertEqual(modifier_total('save:will', [(row, {}) for row in rows]), -3)
