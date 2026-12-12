import unittest

from tools.combat_composition import (compose_action_plan, compose_cleave, compose_deflect_ranged_attack,
                                      compose_manyshot, compose_rapid_shot, compose_snatch_ranged_attack,
                                      compose_whirlwind)
from tools.core_cache import load_core
from tools.game_time import (end_turn, new_encounter, round_use_claimed, spend_action, start_next_turn)
from tools.ranged_attacks import manyshot_plan, shot_on_the_run_plan


class CompositionRoutingTest(unittest.TestCase):
    """2026-12-07 F7 slice 2: the plan machines bind to the encounter clock.

    The pure machines keep their declared-trade fallback; through
    tools.combat_composition the declared action is spent on the acting
    actor's turn, plain Cleave's once-per-round and Deflect Arrows' pool live
    on the round ledger, and the machines' gates fire before any claim is
    consumed.
    """

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def setUp(self):
        self.encounter, _ = start_next_turn(new_encounter(['hero', 'rival']))

    def _next_hero_turn(self, encounter):
        ended, _ = end_turn(encounter)
        state, _ = start_next_turn(ended)
        ended, _ = end_turn(state)
        state, _ = start_next_turn(ended)
        self.assertEqual((state['round'], state['order'][state['index']]), (2, 'hero'))
        return state

    def test_manyshot_spends_the_standard_action(self):
        plan, state = compose_manyshot(self.core, self.encounter, 'hero', 6, 10,
                                       feat_ids=('manyshot',))
        self.assertEqual((plan['action'], plan['arrows']), ('standard', 2))
        self.assertEqual(state['actions']['standard'], 0)
        with self.assertRaisesRegex(ValueError, 'already spent'):
            compose_manyshot(self.core, state, 'hero', 6, 10, feat_ids=('manyshot',))

    def test_manyshot_refuses_off_the_actor_turn(self):
        with self.assertRaisesRegex(ValueError, 'Not the actor\'s turn'):
            compose_manyshot(self.core, self.encounter, 'rival', 6, 10, feat_ids=('manyshot',))

    def test_whirlwind_spends_the_full_round(self):
        plan, state = compose_whirlwind(self.core, self.encounter, 'hero',
                                        opponents_in_reach=3, feat_ids=('whirlwind-attack',))
        self.assertEqual((plan['action'], plan['attacksMade']), ('full-round', 3))
        self.assertEqual((state['actions']['standard'], state['actions']['move']), (0, 0))

    def test_rapid_shot_spends_the_full_round(self):
        plan, state = compose_rapid_shot(self.core, self.encounter, 'hero', 6,
                                         feat_ids=('rapid-shot',))
        self.assertEqual(plan['action'], 'full-round')
        self.assertEqual((state['actions']['standard'], state['actions']['move']), (0, 0))

    def test_the_generic_composer_refuses_unscheduled_actions(self):
        plan = shot_on_the_run_plan(self.core, speed_ft=30, moved_before_ft=10,
                                    moved_after_ft=10, feat_ids=('shot-on-the-run',))
        with self.assertRaisesRegex(ValueError, 'not a schedulable'):
            compose_action_plan(self.core, self.encounter, 'hero', plan)

    def test_cleave_claims_once_per_round(self):
        plan, state = compose_cleave(self.core, self.encounter, 'hero', ('cleave',))
        self.assertEqual(plan['usesRemaining'], 1)
        self.assertTrue(round_use_claimed(state, 'hero', 'cleave'))
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            compose_cleave(self.core, state, 'hero', ('cleave',))

    def test_cleave_refuses_after_a_five_foot_step(self):
        stepped = spend_action(self.encounter, 'five-foot-step')
        with self.assertRaisesRegex(ValueError, 'may not be preceded by a five-foot step'):
            compose_cleave(self.core, stepped, 'hero', ('cleave',))

    def test_great_cleave_repeats_but_the_step_still_binds(self):
        _, state = compose_cleave(self.core, self.encounter, 'hero', ('great-cleave',))
        _, again = compose_cleave(self.core, state, 'hero', ('great-cleave',))
        self.assertFalse(round_use_claimed(again, 'hero', 'cleave'))
        stepped = spend_action(again, 'five-foot-step')
        with self.assertRaisesRegex(ValueError, 'may not be preceded by a five-foot step'):
            compose_cleave(self.core, stepped, 'hero', ('great-cleave',))

    def test_the_whirlwind_then_cleave_chain_composes(self):
        _, spent = compose_whirlwind(self.core, self.encounter, 'hero',
                                     opponents_in_reach=3, feat_ids=('whirlwind-attack', 'cleave'))
        plan, state = compose_cleave(self.core, spent, 'hero',
                                     ('whirlwind-attack', 'cleave'))
        self.assertEqual(plan['usesRemaining'], 1)
        self.assertTrue(round_use_claimed(state, 'hero', 'cleave'))

    def test_deflection_claims_once_per_round(self):
        facts = dict(feat_ids=('deflect-arrows',), aware=True, flat_footed=False, hand_free=True)
        receipt, state = compose_deflect_ranged_attack(self.core, self.encounter, 'rival', **facts)
        self.assertTrue(receipt['deflected'])
        self.assertTrue(round_use_claimed(state, 'rival', 'deflect-arrows'))
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            compose_deflect_ranged_attack(self.core, state, 'rival', **facts)
        # a different actor's pool is its own
        receipt, state = compose_deflect_ranged_attack(self.core, state, 'hero', **facts)
        self.assertTrue(receipt['deflected'])

    def test_snatch_shares_the_deflect_pool(self):
        facts = dict(feat_ids=('deflect-arrows', 'snatch-arrows'), aware=True,
                     flat_footed=False, hand_free=True)
        _, state = compose_deflect_ranged_attack(self.core, self.encounter, 'hero', **facts)
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            compose_snatch_ranged_attack(self.core, state, 'hero', thrown_weapon=True,
                                         feat_ids=facts['feat_ids'], aware=True,
                                         flat_footed=False, hand_free=True)

    def test_deflection_gates_fire_before_the_claim(self):
        facts = dict(feat_ids=('deflect-arrows',), aware=True, flat_footed=True, hand_free=True)
        with self.assertRaisesRegex(ValueError, 'flat-footed'):
            compose_deflect_ranged_attack(self.core, self.encounter, 'rival', **facts)
        self.assertFalse(round_use_claimed(self.encounter, 'rival', 'deflect-arrows'))

    def test_deflection_claims_reset_with_the_round(self):
        facts = dict(feat_ids=('deflect-arrows',), aware=True, flat_footed=False, hand_free=True)
        _, state = compose_deflect_ranged_attack(self.core, self.encounter, 'hero', **facts)
        again = self._next_hero_turn(state)
        receipt, claimed = compose_deflect_ranged_attack(self.core, again, 'hero', **facts)
        self.assertTrue(receipt['deflected'])
        self.assertTrue(claimed['roundLedgerByActorId']['hero']['2']['roundUses']['deflect-arrows'])

    def test_the_pure_machines_remain_the_declared_trade_fallback(self):
        plan = manyshot_plan(self.core, 6, 10, feat_ids=('manyshot',))
        self.assertEqual(plan['action'], 'standard')
        self.assertEqual(self.encounter['actions']['standard'], 1)


if __name__ == '__main__':
    unittest.main()
