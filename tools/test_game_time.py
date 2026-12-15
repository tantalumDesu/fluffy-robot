import json
import unittest

from tools.effect_state import active_spells, apply_spell
from tools.game_time import (claim_round_use, delay_action, duration_timing, encounter_clock, end_turn,
                             interrupt_cast, new_encounter, opportunity_spends, pending_delay,
                             pending_ready, ready_action, record_opportunity_spend, resume_delayed_action,
                             round_use_claimed, schedule_cast, schedule_downtime_cast, seconds, spend_action,
                             start_next_turn, trigger_ready, use_immediate_action)
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.spellbooks import learn_wizard_spells, new_spellbook
from tools.spellcasting import (begin_encounter_cast, new_slots, plan_cast, prepare_spell, recover_slots,
                                slot_budget, spend_slot)


class TimingTest(unittest.TestCase):
    """2026-12-04 item-timing audit pins for the TIMING.txt turn contract."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_regular_turn_contract_matches_the_prose(self):
        timing = self.core['mechanics']['timing']
        self.assertEqual(timing['secondsByUnit']['round'], 6)
        self.assertEqual(timing['regularTurn'],
                         {'standard': 1, 'move': 1, 'fullRoundReplacesBoth': True,
                          'standardExchangesForMove': True,
                          'source': {'file': 'TIMING.txt', 'line': 5}})
        self.assertEqual(timing['surpriseTurn'],
                         {'standardOrMove': 1, 'source': {'file': 'TIMING.txt', 'line': 5}})
        self.assertEqual(timing['freeActions'], 'dm-limited')

    def test_round_cast_completes_on_same_initiative_next_round(self):
        plan = plan_cast(self.core, 'wizard', 'summon-monster-i', 14)
        slots = new_slots('wizard', slot_budget(self.core, 'wizard', 1, 14))
        slot = 'regular:1:0'
        slots = prepare_spell(slots, slot, plan, accessible_spell_ids={'summon-monster-i'},
                                 accessible_spellbooks=[learn_wizard_spells(self.core, new_spellbook(self.core, 'book'), ['summon-monster-i'])])
        encounter, _ = start_next_turn(new_encounter(['fast', 'caster', 'slow']))
        encounter, _ = start_next_turn(end_turn(encounter)[0])
        encounter, spent, completed = begin_encounter_cast(encounter, 'caster', slots, slot, plan)
        self.assertEqual(completed, [])
        self.assertTrue(spent['slots'][slot]['expended'])
        self.assertFalse(slots['slots'][slot]['expended'])
        for _ in range(2):
            encounter, completed = start_next_turn(end_turn(encounter)[0])
            self.assertEqual(completed, [])
        interrupted = interrupt_cast(encounter, 'caster')
        self.assertEqual(start_next_turn(end_turn(interrupted)[0])[1], [])
        encounter, completed = start_next_turn(end_turn(encounter)[0])
        self.assertEqual(completed, [plan])
        self.assertEqual(encounter['actions']['standard'], 1)

    def test_full_round_action_and_quicken(self):
        plan = plan_cast(self.core, 'sorcerer', 'mage-armor', 14,
                         owned_feats=['extend-spell'], metamagic=['extend-spell'])
        encounter, _ = start_next_turn(new_encounter(['caster']))
        spent, completed = schedule_cast(encounter, 'caster', plan)
        self.assertEqual(completed, [plan])
        with self.assertRaises(ValueError):
            spend_action(spent, 'move')
        quicken = plan_cast(self.core, 'wizard', 'mage-armor', 16,
                            owned_feats=['quicken-spell'], metamagic=['quicken-spell'])
        state, _ = schedule_cast(encounter, 'caster', quicken)
        self.assertEqual(state['actions']['standard'], 1)
        with self.assertRaises(ValueError):
            schedule_cast(state, 'caster', quicken)

    def test_surprise_expiry_and_downtime(self):
        encounter, _ = start_next_turn(new_encounter(['fast', 'caster'], surprise_actors=['caster']))
        self.assertEqual((encounter['round'], encounter['index']), (0, 1))
        with self.assertRaises(ValueError):
            spend_action(encounter, 'full-round')
        self.assertEqual(spend_action(encounter, 'move')['actions']['standard'], 0)
        effects = self.core['effects']['spellEffectsBySpellId']
        active = apply_spell([], effects, 'haste', 1, encounter_clock(encounter), lambda sides: 1)
        encounter, _ = start_next_turn(end_turn(encounter)[0])
        self.assertTrue(active_spells(active, encounter_clock(encounter)))
        encounter, _ = start_next_turn(end_turn(encounter)[0])
        self.assertFalse(active_spells(active, encounter_clock(encounter)))
        self.assertFalse(active_spells(active, {'gameSeconds': 6}))
        long_cast = {'timing': {'completion': 'elapsed', 'elapsed': {'unit': 'hour', 'amount': 1}}}
        self.assertEqual(schedule_downtime_cast(long_cast, 10)['completion']['gameSeconds'], 3610)
        self.assertEqual(seconds('day', 2), 172800)

    def test_recovery_distinguishes_rest_prep_and_recent_casting(self):
        plan = plan_cast(self.core, 'wizard', 'mage-armor', 14)
        slots = new_slots('wizard', slot_budget(self.core, 'wizard', 1, 14))
        for slot, cast_at in [('regular:1:0', 0), ('regular:1:1', 3599)]:
            slots = prepare_spell(slots, slot, plan, accessible_spell_ids={'mage-armor'},
                                 accessible_spellbooks=[learn_wizard_spells(self.core, new_spellbook(self.core, 'book'), ['mage-armor'])])
            slots = spend_slot(slots, slot, plan, game_seconds=cast_at)
        kwargs = dict(start_seconds=28800, end_seconds=32400, verified_rest_seconds=28800)
        with self.assertRaises(ValueError):
            recover_slots(self.core, slots, **dict(kwargs, end_seconds=30000))
        recovered = recover_slots(self.core, slots, **kwargs)
        self.assertFalse(recovered['slots']['regular:1:0']['expended'])
        self.assertTrue(recovered['slots']['regular:1:1']['expended'])
        divine = new_slots('cleric', slot_budget(self.core, 'cleric', 1, 14))
        self.assertEqual(recover_slots(self.core, divine, start_seconds=100, end_seconds=3700)['lastRecovery']['day'], 0)
        self.assertEqual(recover_slots(self.core, divine, start_seconds=0, end_seconds=3600,
                                      scheduled_second_of_day=0)['lastRecovery']['day'], 0)


    def test_concentration_prefix_is_maintenance_not_duration(self):
        # "Concentration + 1 round/level" is a 1 round/level duration that needs
        # concentration to maintain; it is not a concentration-only (no duration) kind.
        self.assertEqual(duration_timing('Concentration + 1 round/level (D)'),
                         dict(kind='initiative', unit='round', perCasterLevel=1,
                              maintenance='concentration', raw='Concentration + 1 round/level (D)'))
        comma = duration_timing('Concentration, up to 10 min./ level (D)')
        self.assertEqual((comma['unit'], comma['perCasterLevel'], comma['maintenance']), ('minute', 10, 'concentration'))
        # Pure concentration (no trailing duration) stays concentration-only.
        self.assertEqual(duration_timing('Concentration')['kind'], 'concentration')
        # A "maximum N rounds" phrasing the simple regex cannot parse stays concentration-only.
        self.assertEqual(duration_timing('Concentration (maximum 10 rounds) (D)')['kind'], 'concentration')


class CampaignClockTest(unittest.TestCase):
    def test_large_chunks_pause_at_all_tied_deadlines_and_resume_exactly(self):
        from tools.game_time import (advance_time, advance_to, expiry_at, new_campaign_clock,
                                     queue_deadline, remove_deadline)

        clock = new_campaign_clock(game_seconds=86390)
        for key, minutes in (('b', 1), ('a', 1), ('later', 2)):
            clock = queue_deadline(clock, key, expiry_at(clock, 'minute', minutes), subject_id=key, kind='item-use')
        advanced, report = advance_time(clock, 'hour', 1)
        self.assertEqual(clock['gameSeconds'], 86390)
        self.assertEqual((report['dayId'], report['secondsIntoDay'], report['remainingSeconds']), (1, 50, 3540))
        self.assertEqual([r['deadlineId'] for r in report['dueDeadlines']], ['a', 'b'])
        advanced = remove_deadline(json.loads(json.dumps(advanced)), 'b')
        self.assertEqual(advance_to(advanced, report['requestedGameSeconds'])[1]['elapsedSeconds'], 0)
        advanced = remove_deadline(advanced, 'a')
        _, resumed = advance_to(advanced, report['requestedGameSeconds'])
        self.assertEqual([r['deadlineId'] for r in resumed['dueDeadlines']], ['later'])
        self.assertEqual(resumed['elapsedSeconds'], 60)

    def test_initiative_and_unfinished_tasks_do_not_leak_into_elapsed_time(self):
        from tools.game_time import advance_time, expiry_at, new_campaign_clock, queue_deadline, remove_deadline

        clock = new_campaign_clock()
        fight, _ = start_next_turn(new_encounter(['actor']))
        with self.assertRaisesRegex(ValueError, 'Initiative'):
            queue_deadline(clock, 'turn', expiry_at(encounter_clock(fight), 'round', 1),
                           subject_id='actor', kind='spell')
        clock = queue_deadline(clock, 'rest', expiry_at(clock, 'hour', 8), subject_id='actor', kind='rest')
        with self.assertRaisesRegex(ValueError, 'due'):
            remove_deadline(clock, 'rest')
        clock = remove_deadline(clock, 'rest', cancelled=True)
        self.assertFalse(advance_time(clock, 'day', 1)[1]['dueDeadlines'])

    def test_encounters_started_at_the_same_time_have_independent_initiative(self):
        from tools.game_time import expired, expiry_at

        one, _ = start_next_turn(new_encounter(['actor']))
        two, _ = start_next_turn(new_encounter(['actor']))
        expiry = expiry_at(encounter_clock(one), 'round', 1)
        other_clock = dict(encounter_clock(two), round=2)
        self.assertFalse(expired(expiry, other_clock))
        self.assertTrue(expired(expiry, dict(other_clock, gameSeconds=6)))

    def test_temporary_hp_value_does_not_set_spell_duration(self):
        core = load_core()
        result = apply_spell([], core['effects']['spellEffectsBySpellId'], 'false-life', 3,
                             {'gameSeconds': 60}, lambda _: 7)[0]
        self.assertEqual(list(result['temporaryHp'].values()), [10])
        self.assertEqual(result['expiry']['gameSeconds'], 60 + 3 * 3600)

    def test_natural_healing_does_not_reuse_overlapping_rest(self):
        from tools.injury import natural_recovery

        core = load_core()
        result = natural_recovery(core, {'hp': 3, 'maxHp': 20}, 5,
                                  start_seconds=0, end_seconds=28800, mode='nightlyRest')
        self.assertEqual((result['state']['hp'], result['abilityDamageRecoveryPerScore']), (8, 1))
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            natural_recovery(core, result['state'], 5, start_seconds=0, end_seconds=86400,
                             mode='completeBedRest')

    def test_campaign_encounter_pauses_before_crossing_deadline_and_keeps_round_boundary(self):
        from tools.game_time import (advance_time, campaign_next_turn, close_campaign_encounter,
                                     expiry_at, new_campaign_clock, open_campaign_encounter,
                                     queue_deadline, remove_deadline)

        clock = new_campaign_clock(game_seconds=100)
        clock = queue_deadline(clock, 'due', {'kind': 'elapsed', 'gameSeconds': 104},
                               subject_id='actor', kind='effect')
        clock, fight = open_campaign_encounter(clock, ['actor', 'other'])
        with self.assertRaisesRegex(ValueError, 'active encounter'):
            advance_time(clock, 'minute', 1)
        for _ in range(2):
            clock, fight, _, report = campaign_next_turn(clock, fight)
            self.assertTrue(report['turnStarted'])
            self.assertEqual(clock['gameSeconds'], 100)
            fight, _ = end_turn(fight)
        stopped, unchanged, completed, report = campaign_next_turn(clock, fight)
        self.assertEqual((stopped['gameSeconds'], unchanged, completed), (104, fight, []))
        self.assertFalse(report['turnStarted'])
        self.assertEqual(report['dueDeadlines'][0]['deadlineId'], 'due')
        stopped = remove_deadline(stopped, 'due')
        clock, fight, _, report = campaign_next_turn(stopped, fight)
        self.assertEqual((clock['gameSeconds'], encounter_clock(fight)['gameSeconds']), (106, 106))
        self.assertEqual(report['endedRound'], {'encounterId': fight['encounterId'], 'round': 1})
        fight, _ = end_turn(fight)
        clock, report = close_campaign_encounter(clock, fight, end_seconds=107)
        self.assertTrue(report['encounterClosed'])
        self.assertEqual(advance_time(clock, 'minute', 1)[0]['gameSeconds'], 167)

    def test_campaign_encounter_does_not_silently_discard_pending_cast(self):
        from tools.game_time import (campaign_next_turn, close_campaign_encounter, new_campaign_clock,
                                     open_campaign_encounter)

        clock, fight = open_campaign_encounter(new_campaign_clock(), ['actor'])
        clock, fight, _, _ = campaign_next_turn(clock, fight)
        core = load_core()
        plan = plan_cast(core, 'wizard', 'summon-monster-i', 14)
        fight, _ = schedule_cast(fight, 'actor', plan)
        fight, _ = end_turn(fight)
        with self.assertRaisesRegex(ValueError, 'pending casts'):
            close_campaign_encounter(clock, fight, end_seconds=6)
        clock, fight, completed, _ = campaign_next_turn(clock, fight)
        self.assertEqual(completed, [plan])
        self.assertEqual(clock['gameSeconds'], 6)


class CompositionTest(unittest.TestCase):
    """2026-12-07 F7 slice: the encounter polices the transcribed action economy.

    Swift once per turn (quickened casts included), one five-foot step per
    round with no other movement, immediate actions on and off the turn, and
    once-per-round claims on the encounter's round ledger.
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

    def test_swift_is_one_per_turn_and_resets_next_turn(self):
        spent = spend_action(self.encounter, 'swift')
        self.assertEqual(spent['actions']['swift'], 0)
        with self.assertRaisesRegex(ValueError, 'swift'):
            spend_action(spent, 'swift')
        # swift does not touch the standard/move budget
        self.assertEqual((spent['actions']['standard'], spent['actions']['move']), (1, 1))
        again = self._next_hero_turn(spent)
        self.assertEqual(again['actions']['swift'], 1)

    def test_a_quickened_cast_spends_the_swift(self):
        plan = plan_cast(self.core, 'wizard', 'mage-armor', 16,
                         owned_feats=['quicken-spell'], metamagic=['quicken-spell'])
        state, _ = schedule_cast(self.encounter, 'hero', plan)
        self.assertEqual(state['actions']['swift'], 0)
        with self.assertRaisesRegex(ValueError, 'swift'):
            spend_action(state, 'swift')
        with self.assertRaisesRegex(ValueError, 'Already quickened'):
            schedule_cast(state, 'hero', plan)

    def test_five_foot_step_is_once_per_round_and_round_scoped(self):
        stepped = spend_action(self.encounter, 'five-foot-step')
        entry = stepped['roundLedgerByActorId']['hero']['1']
        self.assertTrue(entry['fiveFootStep'])
        with self.assertRaisesRegex(ValueError, 'Only one five-foot step'):
            spend_action(stepped, 'five-foot-step')
        # the step costs no action and does not touch the budget
        self.assertEqual((stepped['actions']['standard'], stepped['actions']['move']), (1, 1))
        again = self._next_hero_turn(stepped)
        stepped2 = spend_action(again, 'five-foot-step')
        self.assertTrue(stepped2['roundLedgerByActorId']['hero']['2']['fiveFootStep'])

    def test_declared_movement_closes_the_step_until_the_round_turns(self):
        moved = spend_action(self.encounter, 'move', movement_ft=30)
        with self.assertRaisesRegex(ValueError, 'no other movement'):
            spend_action(moved, 'five-foot-step')
        again = self._next_hero_turn(moved)
        stepped = spend_action(again, 'five-foot-step')
        self.assertTrue(stepped['roundLedgerByActorId']['hero']['2']['fiveFootStep'])

    def test_a_move_action_that_moves_no_distance_keeps_the_step(self):
        # "If you move no actual distance in a round (commonly because you
        # have swapped your move for one or more equivalent actions), you can
        # take one 5-foot step" (ACTIONS IN COMBAT.txt, Move Action).
        swapped = spend_action(self.encounter, 'move', movement_ft=0)
        stepped = spend_action(swapped, 'five-foot-step')
        entry = stepped['roundLedgerByActorId']['hero']['1']
        self.assertTrue(entry['fiveFootStep'])
        self.assertEqual(entry['movementFt'], 0)

    def test_a_withdraw_round_closes_the_step(self):
        # Withdraw is a full-round action for up to double speed and "You
        # can't take a 5-foot step during the same round in which you
        # withdraw" — the declared movement closes the gate.
        withdrawn = spend_action(self.encounter, 'full-round', movement_ft=60)
        with self.assertRaisesRegex(ValueError, 'no other movement'):
            spend_action(withdrawn, 'five-foot-step')

    def test_movement_declaration_refuses_nonsense(self):
        with self.assertRaisesRegex(ValueError, 'nonnegative whole number'):
            spend_action(self.encounter, 'move', movement_ft=-5)
        with self.assertRaisesRegex(ValueError, 'nonnegative whole number'):
            spend_action(self.encounter, 'move', movement_ft=2.5)

    def test_immediate_on_the_turn_spends_that_turns_swift(self):
        spent = use_immediate_action(self.encounter, 'hero', flat_footed=False)
        self.assertEqual(spent['actions']['swift'], 0)
        with self.assertRaisesRegex(ValueError, 'swift'):
            spend_action(spent, 'swift')
        self.assertEqual((spent['actions']['standard'], spent['actions']['move']), (1, 1))

    def test_immediate_off_turn_spends_the_coming_turns_swift(self):
        flagged = use_immediate_action(self.encounter, 'rival', flat_footed=False)
        with self.assertRaisesRegex(ValueError, 'No immediate or swift action'):
            use_immediate_action(flagged, 'rival', flat_footed=False)
        ended, _ = end_turn(flagged)
        rival_turn, _ = start_next_turn(ended)
        self.assertEqual((rival_turn['round'], rival_turn['order'][rival_turn['index']]), (1, 'rival'))
        self.assertEqual(rival_turn['actions']['swift'], 0)
        # the lockout is spent with the turn: the flag is consumed
        self.assertNotIn('rival', rival_turn.get('pendingSwiftLossByActorId', {}))

    def test_flat_footed_blocks_immediate_actions(self):
        with self.assertRaisesRegex(ValueError, 'flat-footed'):
            use_immediate_action(self.encounter, 'hero', flat_footed=True)
        with self.assertRaisesRegex(ValueError, 'flat-footed'):
            use_immediate_action(self.encounter, 'rival', flat_footed=True)

    def test_round_claims_hold_once_per_round_per_actor(self):
        claimed = claim_round_use(self.encounter, 'hero', 'deflect-arrows')
        self.assertTrue(round_use_claimed(claimed, 'hero', 'deflect-arrows'))
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            claim_round_use(claimed, 'hero', 'deflect-arrows')
        # snatch-arrows rides the deflect-arrows feat's single use: the same
        # claim id, so the catch cannot follow a deflection in one round.
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            claim_round_use(claimed, 'hero', 'deflect-arrows')
        other = claim_round_use(claimed, 'rival', 'deflect-arrows')
        self.assertTrue(round_use_claimed(other, 'rival', 'deflect-arrows'))

    def test_round_claims_reset_with_the_round(self):
        claimed = claim_round_use(self.encounter, 'hero', 'deflect-arrows')
        again = self._next_hero_turn(claimed)
        self.assertFalse(round_use_claimed(again, 'hero', 'deflect-arrows'))
        reclaimed = claim_round_use(again, 'hero', 'deflect-arrows')
        self.assertTrue(reclaimed['roundLedgerByActorId']['hero']['2']['roundUses']['deflect-arrows'])

    def test_deflect_composes_with_the_ledger(self):
        from tools.ranged_attacks import deflect_ranged_attack
        facts = dict(feat_ids=['deflect-arrows'], aware=True, flat_footed=False, hand_free=True)
        self.assertTrue(deflect_ranged_attack(self.core, **facts)['deflected'])
        claimed = claim_round_use(self.encounter, 'hero', 'deflect-arrows')
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            claim_round_use(claimed, 'hero', 'deflect-arrows')
        # the ledger verdict feeds the machine's own once gate
        with self.assertRaisesRegex(ValueError, 'already been used this round'):
            deflect_ranged_attack(self.core, used_this_round=True, **facts)

    def test_the_step_survives_restricted_activity_but_the_swift_does_not(self):
        encounter = new_encounter(['hero', 'rival'])
        turn, _ = start_next_turn(encounter, condition_flags_by_actor={'hero': ('single-move-only',)})
        restricted = spend_action(turn, 'move', movement_ft=0)
        stepped = spend_action(restricted, 'five-foot-step')
        self.assertTrue(stepped['roundLedgerByActorId']['hero']['1']['fiveFootStep'])
        fresh, _ = start_next_turn(new_encounter(['hero', 'rival']),
                                   condition_flags_by_actor={'hero': ('single-move-only',)})
        with self.assertRaisesRegex(ValueError, 'prohibited by condition'):
            spend_action(fresh, 'swift')


class OpportunityLedgerTest(unittest.TestCase):
    """2026-12-07 F7 continuation: attacks of opportunity spend on the round
    ledger against the caller-computed allowance (opportunity_attack_limit
    with the actor's real effects); the ledger polices the count, the
    flat-footed refusal, and the per-opponent movement deduplication.
    """

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def setUp(self):
        self.encounter, _ = start_next_turn(new_encounter(['hero', 'rival']))

    def test_baseline_allowance_is_one(self):
        spent = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=1)
        self.assertEqual(len(opportunity_spends(spent, 'hero')), 1)
        self.assertEqual(opportunity_spends(spent, 'hero')[0]['provokerId'], 'rival')
        with self.assertRaisesRegex(ValueError, r'allowance \(1\) is spent'):
            record_opportunity_spend(spent, 'hero', 'rival', allowance=1)
        # an unspent allowance of 0 refuses outright
        with self.assertRaisesRegex(ValueError, r'allowance \(0\) is spent'):
            record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=0)

    def test_the_combat_reflexes_allowance_comes_from_the_caller(self):
        state = self.encounter
        for _ in range(4):
            state = record_opportunity_spend(state, 'hero', 'rival', allowance=4)
        self.assertEqual(len(opportunity_spends(state, 'hero')), 4)
        with self.assertRaisesRegex(ValueError, r'allowance \(4\) is spent'):
            record_opportunity_spend(state, 'hero', 'rival', allowance=4)

    def test_the_allowance_composes_from_the_sheet_effects(self):
        from tools.effect_state import opportunity_attack_limit
        reflexes = [(e, {}) for e in self.core['effects']['featEffectsByFeatId']['combat-reflexes']]
        allowance = opportunity_attack_limit(3, False, reflexes)
        self.assertEqual(allowance, 4)
        state = self.encounter
        for _ in range(allowance):
            state = record_opportunity_spend(state, 'hero', 'rival', allowance=allowance)
        with self.assertRaisesRegex(ValueError, 'allowance'):
            record_opportunity_spend(state, 'hero', 'rival', allowance=allowance)

    def test_flat_footed_refuses_without_consuming(self):
        with self.assertRaisesRegex(ValueError, 'flat-footed'):
            record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=1, flat_footed=True)
        self.assertEqual(opportunity_spends(self.encounter, 'hero'), [])
        spent = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=1)
        self.assertEqual(len(opportunity_spends(spent, 'hero')), 1)

    def test_combat_reflexes_is_the_printed_flat_footed_exception(self):
        from tools.effect_state import opportunity_attack_limit
        reflexes = [(e, {}) for e in self.core['effects']['featEffectsByFeatId']['combat-reflexes']]
        # DM ruling 2026-12-15 (live-copy intake, FEATS.txt): "With this feat,
        # you may also make attacks of opportunity while flat-footed" — and the
        # printed example (Dexterity 15) totals three attacks: the one any
        # character is entitled to plus the +2 Dexterity bonus.
        self.assertEqual(opportunity_attack_limit(2, True, reflexes), 3)
        self.assertEqual(opportunity_attack_limit(2, True, []), 0)
        spent = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=3,
                                         flat_footed=True, allowed_while_flat_footed=True)
        self.assertEqual(len(opportunity_spends(spent, 'hero')), 1)
        # without the confirmed exception the flat-footed refusal still holds
        with self.assertRaisesRegex(ValueError, 'flat-footed'):
            record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=3,
                                     flat_footed=True)

    def test_movement_from_one_opponent_counts_once(self):
        moved = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=2, movement=True)
        with self.assertRaisesRegex(ValueError, 'counts as one opportunity'):
            record_opportunity_spend(moved, 'hero', 'rival', allowance=2, movement=True)
        self.assertEqual(len(opportunity_spends(moved, 'hero')), 1)
        # a different opponent's movement provocation is its own opportunity
        both = record_opportunity_spend(moved, 'hero', 'orc', allowance=2, movement=True)
        self.assertEqual(len(opportunity_spends(both, 'hero')), 2)

    def test_two_distracting_acts_from_one_opponent_each_cost_one(self):
        first = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=2)
        second = record_opportunity_spend(first, 'hero', 'rival', allowance=2)
        self.assertEqual(len(opportunity_spends(second, 'hero')), 2)

    def test_spends_reset_with_the_round(self):
        spent = record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=1)
        ended, _ = end_turn(spent)
        state, _ = start_next_turn(ended)
        ended, _ = end_turn(state)
        state, _ = start_next_turn(ended)
        self.assertEqual((state['round'], state['order'][state['index']]), (2, 'hero'))
        self.assertEqual(opportunity_spends(state, 'hero'), [])
        again = record_opportunity_spend(state, 'hero', 'rival', allowance=1)
        self.assertEqual(again['roundLedgerByActorId']['hero']['2']['opportunityAttacks'][0]['provokerId'],
                         'rival')

    def test_the_allowance_must_be_a_computed_limit(self):
        for bad in (-1, 'four', 1.5):
            with self.assertRaisesRegex(ValueError, 'computed per-round limit'):
                record_opportunity_spend(self.encounter, 'hero', 'rival', allowance=bad)
        self.assertEqual(opportunity_spends(self.encounter, 'hero'), [])


if __name__ == '__main__':
    unittest.main()


class DelayAndReadyTest(unittest.TestCase):
    """SPECIAL INITIATIVE ACTIONS.txt: Delay and Ready (DM intake 2026-12-15)."""

    def test_delay_reorders_the_initiative_and_fixes_the_new_count(self):
        enc = new_encounter(['a', 'b', 'c'])
        state, _ = start_next_turn(enc)
        state = delay_action(state)
        self.assertEqual((pending_delay(state, 'a'), state['phase']), (1, 'end'))
        self.assertEqual(state['actedActorIdsThisRound'], [])
        state, _ = start_next_turn(state)          # b acts
        state, _ = end_turn(state)
        state, _ = resume_delayed_action(state, 'a')
        self.assertEqual(state['order'], ['b', 'a', 'c'])
        self.assertEqual(state['order'][state['index']], 'a')
        self.assertEqual((state['actions']['standard'], state['actions']['move']), (1, 1))
        state, _ = end_turn(state)
        state, _ = start_next_turn(state)          # c
        state, _ = end_turn(state)
        state, _ = start_next_turn(state)          # round two: the new order holds
        self.assertEqual((state['round'], state['order'][state['index']]), (2, 'b'))

    def test_delay_expires_at_the_next_regular_action(self):
        enc = new_encounter(['a', 'b', 'c'])
        state, _ = start_next_turn(enc)
        state = delay_action(state)
        for _ in range(2):
            state, _ = start_next_turn(state)
            state, _ = end_turn(state)
        state, _ = start_next_turn(state)          # a's old slot comes up
        self.assertIsNone(pending_delay(state, 'a'))
        self.assertEqual(state['actions']['move'], 1)  # a normal turn; "you can delay again"
        again = delay_action(state)
        self.assertEqual(pending_delay(again, 'a'), 2)

    def test_delay_never_interrupts_and_needs_an_untouched_turn(self):
        enc = new_encounter(['a', 'b', 'c'])
        state, _ = start_next_turn(enc)
        state = delay_action(state)
        state, _ = start_next_turn(state)          # b's turn is live
        with self.assertRaisesRegex(ValueError, 'interrupt'):
            resume_delayed_action(state, 'a')
        spent, _ = start_next_turn(new_encounter(['a', 'b']))
        spent = spend_action(spent, 'move')
        with self.assertRaisesRegex(ValueError, 'taking no action'):
            delay_action(spent)

    def test_ready_costs_the_standard_and_keeps_the_move(self):
        enc = new_encounter(['a', 'b'])
        state, _ = start_next_turn(enc)
        state = ready_action(state, 'standard', trigger='if b closes')
        self.assertEqual(state['actions'],
                         {'standard': 0, 'move': 1, 'quickened': False, 'swift': 1})
        self.assertEqual(pending_ready(state, 'a')['actionType'], 'standard')
        with self.assertRaisesRegex(ValueError, 'standard action, a move action, or a free action'):
            ready_action(state, 'attack', trigger='if b closes')
        with self.assertRaisesRegex(ValueError, 'conditions under which'):
            ready_action(state, 'standard', trigger='  ')
        state = spend_action(state, 'move')        # the move action is still the actor's

    def test_the_readied_action_fires_just_before_the_trigger_on_the_prepared_action_only(self):
        enc = new_encounter(['a', 'b', 'c'])
        state, _ = start_next_turn(enc)
        state = ready_action(state, 'standard', trigger='if b closes')
        state, _ = end_turn(state)
        with self.assertRaisesRegex(ValueError, 'another character'):
            trigger_ready(state, 'a', interrupt_actor_id='a')
        with self.assertRaisesRegex(ValueError, 'No readied action'):
            trigger_ready(state, 'b', interrupt_actor_id='a')
        with self.assertRaisesRegex(ValueError, 'just before the triggering action'):
            trigger_ready(state, 'a', interrupt_actor_id='c')
        fired, _ = trigger_ready(state, 'a', interrupt_actor_id='b')
        self.assertEqual(fired['order'], ['a', 'b', 'c'])
        self.assertEqual(fired['order'][fired['index']], 'a')
        self.assertEqual((fired['actions']['standard'], fired['actions']['move'],
                          fired['actions']['swift']), (1, 0, 0))
        with self.assertRaisesRegex(ValueError, 'full-round action requires both'):
            spend_action(fired, 'full-round')
        with self.assertRaisesRegex(ValueError, 'already spent'):
            spend_action(fired, 'swift')
        fired = spend_action(fired, 'standard')
        with self.assertRaisesRegex(ValueError, 'already spent'):
            spend_action(fired, 'standard')
        fired, _ = end_turn(fired)
        nxt, _ = start_next_turn(fired)
        self.assertEqual(nxt['order'][nxt['index']], 'b')

    def test_the_readied_action_interrupts_and_the_interrupted_turn_resumes(self):
        enc = new_encounter(['a', 'b', 'c'])
        ready_state, _ = start_next_turn(enc)
        ready_state = ready_action(ready_state, 'move', trigger='if b attacks')
        ready_state, _ = end_turn(ready_state)
        b_turn, _ = start_next_turn(ready_state)
        b_turn = spend_action(b_turn, 'move', movement_ft=30)
        fired, _ = trigger_ready(b_turn, 'a', interrupt_actor_id='b')
        self.assertEqual(fired['interruptedTurns'][0]['turnActorId'], 'b')
        self.assertEqual(fired['order'], ['a', 'b', 'c'])
        fired = spend_action(fired, 'move')
        resumed, _ = end_turn(fired)
        self.assertEqual(resumed['order'][resumed['index']], 'b')
        self.assertEqual((resumed['phase'], resumed['actions']['standard'], resumed['spentActions']),
                         ('acting', 1, [['move']]))
        resumed = spend_action(resumed, 'standard')
        resumed, _ = end_turn(resumed)
        nxt, _ = start_next_turn(resumed)
        self.assertEqual(nxt['order'][nxt['index']], 'c')

    def test_the_readied_five_foot_step_follows_the_readying_actors_own_movement(self):
        # SPECIAL INITIATIVE ACTIONS.txt: "if you move up to an open door and
        # then ready an action to swing your sword at whatever comes near, you
        # can't take a 5-foot step along with the readied action (since you've
        # already moved in this round)."
        enc = new_encounter(['a', 'b'])
        state, _ = start_next_turn(enc)
        state = spend_action(state, 'move', movement_ft=30)
        state = ready_action(state, 'standard', trigger='if b comes near')
        state, _ = end_turn(state)
        fired, _ = trigger_ready(state, 'a', interrupt_actor_id='b')
        with self.assertRaisesRegex(ValueError, 'five-foot step needs a round with no other movement'):
            spend_action(fired, 'five-foot-step')
        enc = new_encounter(['a', 'b'])
        state, _ = start_next_turn(enc)
        state = ready_action(state, 'standard', trigger='if b comes near')
        state, _ = end_turn(state)
        fired, _ = trigger_ready(state, 'a', interrupt_actor_id='b')
        fired = spend_action(fired, 'five-foot-step')
        fired = spend_action(fired, 'standard')

    def test_pending_ready_expires_at_the_next_action(self):
        enc = new_encounter(['a', 'b'])
        state, _ = start_next_turn(enc)
        state = ready_action(state, 'free', trigger='never')
        state, _ = end_turn(state)
        state, _ = start_next_turn(state)
        state, _ = end_turn(state)
        state, _ = start_next_turn(state)          # a's next action
        self.assertIsNone(pending_ready(state, 'a'))

    def test_the_next_round_readied_action_costs_the_regular_action(self):
        enc = new_encounter(['b', 'c', 'a'])
        state, _ = start_next_turn(enc)
        state, _ = end_turn(state)                 # b
        state, _ = start_next_turn(state)
        state, _ = end_turn(state)                 # c
        state, _ = start_next_turn(state)          # a readies at the last slot
        state = ready_action(state, 'standard', trigger='if b acts')
        state, _ = end_turn(state)
        b_turn, _ = start_next_turn(state)         # round two: b first
        self.assertEqual((b_turn['round'], b_turn['order'][b_turn['index']]), (2, 'b'))
        fired, _ = trigger_ready(b_turn, 'a', interrupt_actor_id='b')
        self.assertEqual(fired['order'], ['a', 'b', 'c'])
        fired = spend_action(fired, 'standard')
        b_turn, _ = end_turn(fired)
        b_turn = spend_action(b_turn, 'move')
        b_turn, _ = end_turn(b_turn)
        nxt, _ = start_next_turn(b_turn)
        self.assertEqual((nxt['round'], nxt['order'][nxt['index']]), (2, 'c'))
        nxt, _ = end_turn(nxt)
        last, _ = start_next_turn(nxt)
        self.assertEqual((last['round'], last['order'][last['index']]), (3, 'a'))
