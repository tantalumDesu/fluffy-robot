import json
import unittest

from tools.effect_state import active_spells, apply_spell
from tools.game_time import (duration_timing, encounter_clock, end_turn, interrupt_cast, new_encounter,
                             schedule_cast, schedule_downtime_cast, seconds, spend_action, start_next_turn)
from tools.organize_core import PATH
from tools.spellbooks import learn_wizard_spells, new_spellbook
from tools.spellcasting import (begin_encounter_cast, new_slots, plan_cast, prepare_spell, recover_slots,
                                slot_budget, spend_slot)


class TimingTest(unittest.TestCase):
    """2026-12-04 item-timing audit pins for the TIMING.txt turn contract."""

    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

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
        core = json.loads(PATH.read_bytes())
        result = apply_spell([], core['effects']['spellEffectsBySpellId'], 'false-life', 3,
                             {'gameSeconds': 60}, lambda _: 7)[0]
        self.assertEqual(list(result['temporaryHp'].values()), [10])
        self.assertEqual(result['expiry']['gameSeconds'], 60 + 3 * 3600)

    def test_natural_healing_does_not_reuse_overlapping_rest(self):
        from tools.injury import natural_recovery

        core = json.loads(PATH.read_bytes())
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
        core = json.loads(PATH.read_bytes())
        plan = plan_cast(core, 'wizard', 'summon-monster-i', 14)
        fight, _ = schedule_cast(fight, 'actor', plan)
        fight, _ = end_turn(fight)
        with self.assertRaisesRegex(ValueError, 'pending casts'):
            close_campaign_encounter(clock, fight, end_seconds=6)
        clock, fight, completed, _ = campaign_next_turn(clock, fight)
        self.assertEqual(completed, [plan])
        self.assertEqual(clock['gameSeconds'], 6)
