"""Monk perfect self and druid elemental wild shape — the form remainder.

Perfect self: the level-20 type shift scoped to "spells and magical
effects" with DR 10/magic and the revival caveat, emitted into the class
sheet-effect stream. Elemental wild shape: the recorded audit scope — the
16/18/20 ladder, the size gates, the campaign-day budget, and the
elemental blocks resolved from the summon registry. Canon: MONK.txt and
DRUID.txt (carried in the core class records).
"""
import unittest

from tools.class_abilities import class_sheet_modifiers
from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.wild_shape import (assume_elemental_form, elemental_wild_shape_plan,
                              revert_elemental_form)

CORE = load_core()


class PerfectSelfTest(unittest.TestCase):
    """The monk-20 type shift and DR ride the sheet-effect stream."""

    def test_below_twentieth_level_emits_nothing(self):
        effects, _ = class_sheet_modifiers(CORE, {'monk': 19})
        self.assertFalse([e for e in effects if 'perfect-self' in str(e.get('id'))])

    def test_perfect_self_types_the_shift_and_dr(self):
        effects, _ = class_sheet_modifiers(CORE, {'monk': 20})
        shift = next(e for e in effects if e['id'] == 'class-ability:perfect-self')
        self.assertEqual((shift['operation'], shift['typeId']),
                         ('creature-type-override', 'outsider'))
        self.assertEqual(shift['appliesTo'], 'spells and magical effects')
        self.assertIn('previous creature type', shift['revival'])
        dr = next(e for e in effects if e['id'] == 'class-ability:perfect-self-dr')
        self.assertEqual((dr['operation'], dr['amount'], dr['bypassAnyOf']),
                         ('damage-reduction', 10, [['magic']]))

    def test_the_shift_survives_a_multiclass_history(self):
        effects, _ = class_sheet_modifiers(CORE, {'monk': 20, 'fighter': 2})
        self.assertTrue(any(e['id'] == 'class-ability:perfect-self' for e in effects))


class ElementalWildShapePlanTest(unittest.TestCase):
    """The ladder and gates read off the guarded prose."""

    def test_below_sixteenth_refuses(self):
        with self.assertRaisesRegex(ValueError, '16th level'):
            elemental_wild_shape_plan(CORE, {'druid': 15})

    def test_the_ladder_and_sizes(self):
        plan16 = elemental_wild_shape_plan(CORE, {'druid': 16})
        self.assertEqual((plan16['usesPerDay'], plan16['availableSizes']),
                         (1, ['small', 'medium', 'large']))
        plan18 = elemental_wild_shape_plan(CORE, {'druid': 18})
        self.assertEqual(plan18['usesPerDay'], 2)
        plan20 = elemental_wild_shape_plan(CORE, {'druid': 20})
        self.assertEqual((plan20['usesPerDay'], plan20['availableSizes']),
                         (3, ['small', 'medium', 'large', 'huge']))
        for plan in (plan16, plan18, plan20):
            self.assertEqual(plan['duration'], dict(unit='hour',
                                                    amount=plan['druidLevel']))
            self.assertEqual(plan['gainedFromTheForm'],
                             dict(extraordinarySupernaturalSpellLikeAbilities=True,
                                  feats=True, keepsOwnCreatureType=True))


class AssumeElementalFormTest(unittest.TestCase):
    """The transaction: gates, budget, expiry, and the resolved block."""

    def battle(self, seconds=1000):
        encounter, _ = start_next_turn(new_encounter(['druid']))
        encounter['startSeconds'] = seconds
        encounter['round'] = 1
        return encounter

    def test_assume_spends_a_use_and_expires_by_level(self):
        state = {}
        battle = self.battle()
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 16}, element='air', size='medium',
            attempt_id='w1', day_id=1)
        self.assertEqual(receipt['elementalBlockId'], 'air-elemental-medium')
        self.assertEqual(receipt['expiry']['gameSeconds'], 1000 + 16 * 3600)
        self.assertEqual(receipt['usesRemaining'], 0)
        self.assertEqual(state['elementalWildShapeByActorId']['druid']['uses'], 1)

    def test_the_budget_refuses_and_resets_by_day(self):
        state = {}
        battle = self.battle()
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 20}, element='fire', size='large',
            attempt_id='w2', day_id=1)
        with self.assertRaisesRegex(ValueError, 'already active'):
            assume_elemental_form(CORE, state, battle, 'druid', {'druid': 20},
                                  element='water', size='small',
                                  attempt_id='w3', day_id=1)
        state, spent, receipt = revert_elemental_form(
            CORE, state, battle, 'druid', attempt_id='w4')
        self.assertEqual(receipt['usesRemaining'], 2)
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 20}, element='water', size='small',
            attempt_id='w5', day_id=1)
        state, spent, receipt = revert_elemental_form(
            CORE, state, battle, 'druid', attempt_id='w5b')
        # The third use at 20th level goes through; a fourth refuses.
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 20}, element='earth', size='medium',
            attempt_id='w6', day_id=1)
        self.assertEqual(receipt['usesRemaining'], 0)
        state, spent, receipt = revert_elemental_form(
            CORE, state, battle, 'druid', attempt_id='w6b')
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            assume_elemental_form(CORE, state, battle, 'druid', {'druid': 20},
                                  element='air', size='small',
                                  attempt_id='w6c', day_id=1)
        # A new campaign day resets the budget; a backwards day refuses.
        battle = self.battle()
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            assume_elemental_form(CORE, state, battle, 'druid', {'druid': 20},
                                  element='earth', size='medium',
                                  attempt_id='w7', day_id=0)
        battle = self.battle()
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 20}, element='earth', size='medium',
            attempt_id='w8', day_id=2)
        self.assertEqual(receipt['usesRemaining'], 2)

    def test_the_size_gate_holds_until_twentieth(self):
        state = {}
        with self.assertRaisesRegex(ValueError, 'must be one of'):
            assume_elemental_form(CORE, state, self.battle(), 'druid', {'druid': 18},
                                  element='air', size='huge', attempt_id='w9',
                                  day_id=1)
        with self.assertRaisesRegex(ValueError, 'Element must be one of'):
            assume_elemental_form(CORE, state, self.battle(), 'druid', {'druid': 16},
                                  element='wood', size='small', attempt_id='w10',
                                  day_id=1)

    def test_the_receipt_resolves_the_transcribed_block(self):
        state = {}
        battle = self.battle()
        state, spent, receipt = assume_elemental_form(
            CORE, state, battle, 'druid', {'druid': 20}, element='water', size='huge',
            attempt_id='w11', day_id=1)
        block = CORE['companions']['summonCreaturesById'][receipt['elementalBlockId']]
        self.assertEqual(block['element'], 'water')
        self.assertIn('huge', block['classification'].lower())
        self.assertEqual(receipt['gainedFromTheForm']['keepsOwnCreatureType'], True)
        self.assertTrue(receipt['callerFacts']['eachUseRegainsHitPointsAsRestedNight'])


if __name__ == '__main__':
    unittest.main()
