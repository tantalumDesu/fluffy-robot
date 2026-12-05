import json
import unittest

from tools.condition_cures import apply_condition_cure, cure_actor
from tools.condition_spells import attempt_condition_escape, condition_spell_actor
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


class CorpusRowTest(unittest.TestCase):
    def test_cause_fear_row_matches_its_prose(self):
        row = CATALOG['cause-fear'][0]
        self.assertEqual((row['operation'], row['saveType'], row['saveMode'], row['hitDiceMaximum']),
                         ('condition-delivery', 'will', 'partial', 5))
        self.assertEqual((row['outcomes']['failed']['conditionId'], row['outcomes']['failed']['durationRoundsDice']),
                         ('frightened', '1d4'))
        self.assertEqual((row['outcomes']['saved']['conditionId'], row['outcomes']['saved']['durationRounds']),
                         ('shaken', 1))
        self.assertEqual((row['effectFamily'], row['countersAndDispels']), ('fear', ['remove-fear']))

    def test_doom_blindness_and_fear_rows_match_their_prose(self):
        doom = CATALOG['doom'][0]
        self.assertEqual((doom['saveType'], doom['saveMode'], doom['effectFamily']),
                         ('will', 'negates', 'fear'))
        self.assertEqual(doom['outcomes']['failed'],
                         dict(conditionId='shaken', durationMinutesPerCasterLevel=1))
        blindness = CATALOG['blindness-deafness'][0]
        self.assertEqual((blindness['saveType'], blindness['saveMode'], blindness['dismissible']),
                         ('fortitude', 'negates', True))
        self.assertEqual(blindness['choiceValues']['conditionId'], ['blinded', 'deafened'])
        self.assertEqual(blindness['outcomes']['failed'], dict(conditionId='$conditionId', permanent=True))
        fear = CATALOG['fear'][0]
        self.assertEqual((fear['saveType'], fear['saveMode'], fear['effectFamily']),
                         ('will', 'partial', 'fear'))
        self.assertEqual(fear['outcomes']['failed'],
                         dict(conditionId='panicked', durationRoundsPerCasterLevel=1))
        self.assertEqual(fear['outcomes']['saved'], dict(conditionId='shaken', durationRounds=1))


class CauseFearTest(unittest.TestCase):
    def test_failed_save_frightens_for_the_rolled_duration(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'cause-fear', now=100, save_total=10,
                                       save_dc=15, rolled=3, target_hit_dice=4)
        self.assertEqual(len(result['conditionOverrides']), 1)
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['sourceSpellId'], instance['effectFamily']),
                         ('frightened', 'cause-fear', 'fear'))
        self.assertEqual((instance['expiresAtSeconds'], instance['temporary'], instance['saveDc']),
                         (118, True, 15))

    def test_partial_save_success_leaves_the_target_shaken_for_one_round(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'cause-fear', now=100, save_total=15,
                                       save_dc=15, rolled=3, target_hit_dice=2)
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'shaken')
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 106)

    def test_creatures_above_five_hit_dice_are_refused(self):
        actor = dict(conditionOverrides=[])
        with self.assertRaises(ValueError):
            condition_spell_actor(CORE, actor, 'cause-fear', now=0, save_total=1, save_dc=15,
                                  rolled=1, target_hit_dice=6)
        with self.assertRaises(ValueError):
            condition_spell_actor(CORE, actor, 'cause-fear', now=0, save_total=1, save_dc=15, rolled=1)


class DoomAndFearTest(unittest.TestCase):
    def test_doom_shakes_for_one_minute_per_caster_level(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'doom', now=50, save_total=8, save_dc=14,
                                       caster_level=4)
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'shaken')
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 290)
        self.assertEqual(result['conditionOverrides'][0]['effectFamily'], 'fear')

    def test_doom_negates_on_success(self):
        actor = dict(conditionOverrides=[], other='kept')
        result = condition_spell_actor(CORE, actor, 'doom', now=50, save_total=14, save_dc=14,
                                       caster_level=4)
        self.assertEqual((result['conditionOverrides'], result['other']), ([], 'kept'))

    def test_fear_panics_for_one_round_per_caster_level(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'fear', now=10, save_total=9, save_dc=17,
                                       caster_level=6)
        self.assertEqual((result['conditionOverrides'][0]['conditionId'],
                          result['conditionOverrides'][0]['expiresAtSeconds']), ('panicked', 46))
        saved = condition_spell_actor(CORE, actor, 'fear', now=10, save_total=17, save_dc=17,
                                      caster_level=6)
        self.assertEqual((saved['conditionOverrides'][0]['conditionId'],
                          saved['conditionOverrides'][0]['expiresAtSeconds']), ('shaken', 16))


class BlindnessTest(unittest.TestCase):
    def test_failed_save_inflicts_the_chosen_permanent_condition(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'blindness-deafness', now=20, save_total=8,
                                       save_dc=15, choice='blinded')
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['dismissible'], instance['saveDc']),
                         ('blinded', True, 15))
        self.assertNotIn('expiresAtSeconds', instance)
        deafened = condition_spell_actor(CORE, actor, 'blindness-deafness', now=20, save_total=8,
                                         save_dc=15, choice='deafened')
        self.assertEqual(deafened['conditionOverrides'][0]['conditionId'], 'deafened')

    def test_the_condition_choice_is_mandatory_and_typed(self):
        actor = dict(conditionOverrides=[])
        with self.assertRaises(ValueError):
            condition_spell_actor(CORE, actor, 'blindness-deafness', now=20, save_total=8, save_dc=15)
        with self.assertRaises(ValueError):
            condition_spell_actor(CORE, actor, 'blindness-deafness', now=20, save_total=8,
                                  save_dc=15, choice='dazzled')

    def test_remove_blindness_deafness_cures_the_instance(self):
        actor = dict(conditionOverrides=[])
        blinded = condition_spell_actor(CORE, actor, 'blindness-deafness', now=20, save_total=8,
                                        save_dc=15, choice='blinded')
        cured = cure_actor(CORE, blinded, 'remove-blindness-deafness', 30, resolved=True,
                           condition_id='blinded')
        self.assertEqual(cured['conditionOverrides'], [])
        wrong_eye = cure_actor(CORE, blinded, 'remove-blindness-deafness', 30, resolved=True,
                               condition_id='deafened')
        self.assertEqual(len(wrong_eye['conditionOverrides']), 1)


class RemoveFearInteractionTest(unittest.TestCase):
    def test_remove_fear_suppresses_and_dispels_the_fear_instances(self):
        doomed = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'doom', now=10,
                                       save_total=1, save_dc=15, caster_level=5)
        feared = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'cause-fear', now=10,
                                       save_total=1, save_dc=15, rolled=4, target_hit_dice=3)
        instances = doomed['conditionOverrides'] + feared['conditionOverrides']
        from tools.condition_cures import active_condition_ids
        # Without the cure the doomed target is still shaken at second 300.
        self.assertEqual(active_condition_ids(instances, 300), ['shaken'])
        result = apply_condition_cure(CORE, 'remove-fear', instances, 20, resolved=True)
        # The cause fear instance is dispelled outright; doom's fear is only
        # suppressed, for the cure's ten-minute window.
        self.assertEqual([i['conditionId'] for i in result], ['shaken'])
        self.assertEqual(active_condition_ids(result, 300), [])
        self.assertEqual(result[0]['suppressedUntilSeconds'], 620)


if __name__ == '__main__':
    unittest.main()


class ConditionBatchTest(unittest.TestCase):
    """The 2026-12-04 condition-delivery batch: gates fail closed, outcomes
    carry the prose durations, and multi-row spells apply every row."""

    def row(self, spell_id, index=0):
        return CATALOG[spell_id][index]

    def test_daze_gates_type_and_hit_dice_fail_closed(self):
        row = self.row('daze')
        self.assertEqual((row['saveType'], row['saveMode'], row['hitDiceMaximum'],
                          row['affectsCreatureTypes']), ('will', 'negates', 4, ['humanoid']))
        actor = dict(conditionOverrides=[])
        with self.assertRaisesRegex(ValueError, 'creature types'):
            condition_spell_actor(CORE, actor, 'daze', now=0, save_total=5, save_dc=15)
        with self.assertRaisesRegex(ValueError, 'Hit Dice are immune'):
            condition_spell_actor(CORE, actor, 'daze', now=0, save_total=5, save_dc=15,
                                  target_creature_types=['humanoid'], target_hit_dice=5)
        with self.assertRaisesRegex(ValueError, 'only affects'):
            condition_spell_actor(CORE, actor, 'daze', now=0, save_total=5, save_dc=15,
                                  target_creature_types=['undead'], target_hit_dice=3)
        result = condition_spell_actor(CORE, actor, 'daze', now=0, save_total=5, save_dc=15,
                                       target_creature_types=['humanoid'], target_hit_dice=3)
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'dazed')
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 6)
        self.assertEqual(condition_spell_actor(CORE, actor, 'daze', now=0, save_total=15, save_dc=15,
                                               target_creature_types=['humanoid'], target_hit_dice=3)
                         ['conditionOverrides'], [])

    def test_daze_monster_caps_at_six_and_refuses_undead(self):
        row = self.row('daze-monster')
        self.assertEqual((row['hitDiceMaximum'], row['excludesCreatureTypes']), (6, ['undead', 'construct']))
        actor = dict(conditionOverrides=[])
        with self.assertRaisesRegex(ValueError, 'unaffected'):
            condition_spell_actor(CORE, actor, 'daze-monster', now=0, save_total=5, save_dc=15,
                                  target_creature_types=['undead'], target_hit_dice=3)
        result = condition_spell_actor(CORE, actor, 'daze-monster', now=0, save_total=5, save_dc=15,
                                       target_creature_types=['magical-beast'], target_hit_dice=6)
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'dazed')

    def test_stinking_cloud_rolls_the_post_leaving_duration(self):
        row = self.row('stinking-cloud')
        self.assertEqual(row['outcomes']['failed'],
                         dict(conditionId='nauseated', durationRoundsDice='1d4+1'))
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'stinking-cloud',
                                       now=0, save_total=5, save_dc=15, rolled=4)
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 24)
        with self.assertRaisesRegex(ValueError, 'duration die roll'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'stinking-cloud',
                                  now=0, save_total=5, save_dc=15)

    def test_confusion_runs_one_round_per_level_and_lesser_one_round(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'confusion',
                                       now=0, save_total=5, save_dc=15, caster_level=6)
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 36)
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'confusion-lesser',
                                       now=0, save_total=5, save_dc=15)
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 6)

    def test_fatigue_spells_refuse_targets_that_already_carry_the_condition(self):
        touched = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'touch-of-fatigue',
                                        now=0, save_total=5, save_dc=15, caster_level=2)
        self.assertEqual(touched['conditionOverrides'][0]['conditionId'], 'fatigued')
        with self.assertRaisesRegex(ValueError, 'already fatigued'):
            condition_spell_actor(CORE, touched, 'touch-of-fatigue', now=60, save_total=5,
                                  save_dc=15, caster_level=2)
        with self.assertRaisesRegex(ValueError, 'already fatigued'):
            condition_spell_actor(CORE, dict(conditionOverrides=[], conditionIds=['fatigued']),
                                  'waves-of-fatigue', now=0, save_total=10, save_dc=15)
        waves = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'waves-of-fatigue',
                                      now=0, save_total=10, save_dc=15,
                                      target_creature_types=['humanoid'])
        self.assertEqual(waves['conditionOverrides'][0]['conditionId'], 'fatigued')
        self.assertNotIn('expiresAtSeconds', waves['conditionOverrides'][0])

    def test_flare_dazzles_for_one_minute_and_gates_sight(self):
        row = self.row('flare')
        self.assertEqual(row['requiresAnySense'], ['sight'])
        with self.assertRaisesRegex(ValueError, 'senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'flare', now=0,
                                  save_total=5, save_dc=15)
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'flare', now=0,
                                       save_total=5, save_dc=15, target_senses=['sight'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 60)

    def test_sound_burst_requires_hearing_and_stuns_one_round(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'sound-burst',
                                       now=0, save_total=5, save_dc=15, target_senses=['hearing'])
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'stunned')
        with self.assertRaisesRegex(ValueError, 'required senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'sound-burst',
                                  now=0, save_total=15, save_dc=15, target_senses=[])

    def test_greater_shout_applies_both_rows_and_halves_the_saved_deafness(self):
        actor = dict(conditionOverrides=[])
        failed = condition_spell_actor(CORE, actor, 'shout-greater', now=0, save_total=5,
                                       save_dc=15, rolled={1: 6})
        self.assertEqual([i['conditionId'] for i in failed['conditionOverrides']],
                         ['stunned', 'deafened'])
        self.assertEqual([i['expiresAtSeconds'] for i in failed['conditionOverrides']], [6, 36])
        saved = condition_spell_actor(CORE, actor, 'shout-greater', now=0, save_total=15,
                                      save_dc=15, rolled={1: 6})
        self.assertEqual([i['conditionId'] for i in saved['conditionOverrides']], ['deafened'])
        # The save halves the rolled 4d6 duration (36 seconds -> 18).
        self.assertEqual(saved['conditionOverrides'][0]['expiresAtSeconds'], 18)
        plain = condition_spell_actor(CORE, actor, 'shout', now=0, save_total=5, save_dc=15, rolled=3)
        self.assertEqual(plain['conditionOverrides'][0]['expiresAtSeconds'], 18)

    def test_sleep_attaches_permanent_helplessness_with_wake_rules(self):
        row = self.row('sleep')
        self.assertEqual((row['hitDicePool'], row['poolAllocation'], row['excludesCreatureTypes']),
                         (4, 'fewest-first-closest-first-wasted-remainder', ['construct', 'undead']))
        self.assertEqual(row['outcomes']['failed'],
                         dict(conditionId='helpless', permanent=True))
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'sleep', now=100,
                                       save_total=5, save_dc=15, target_creature_types=['humanoid'])
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['dismissible'],
                          'expiresAtSeconds' in instance), ('helpless', False, False))
        with self.assertRaisesRegex(ValueError, 'already unconscious'):
            condition_spell_actor(CORE, dict(conditionOverrides=[], conditionIds=['unconscious']),
                                  'sleep', now=100, save_total=5, save_dc=15,
                                  target_creature_types=['humanoid'])

    def test_fascinate_rows_record_their_pools_senses_and_save_contexts(self):
        hyp = self.row('hypnotism')
        self.assertEqual((hyp['hitDicePoolDice'], hyp['poolAllocation'], hyp['requiresAnySense'],
                          hyp['dismissible']), ('2d4', 'fewest-first', ['sight', 'hearing'], True))
        self.assertEqual(hyp['saveModifierContexts'], dict(inCombat=2, singleTargetOutOfCombat=-2))
        pattern = self.row('hypnotic-pattern')
        self.assertEqual(pattern['hitDicePoolDice'], '2d4+caster level (maximum 10)')
        self.assertEqual(self.row('animal-trance')['hitDicePoolDice'], '2d6')
        self.assertEqual(self.row('rainbow-pattern')['hitDicePool'], 24)
        for spell_id, sense in (('hypnotic-pattern', ['sight']), ('rainbow-pattern', ['sight'])):
            with self.assertRaisesRegex(ValueError, 'senses'):
                condition_spell_actor(CORE, dict(conditionOverrides=[]), spell_id, now=0,
                                      save_total=5, save_dc=15)
            result = condition_spell_actor(CORE, dict(conditionOverrides=[]), spell_id, now=0,
                                           save_total=5, save_dc=15, target_senses=sense)
            self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'fascinated')

    def test_scare_is_the_six_hd_fear_partial(self):
        row = self.row('scare')
        self.assertEqual((row['saveType'], row['saveMode'], row['hitDiceMaximum'],
                          row['effectFamily']), ('will', 'partial', 5, 'fear'))
        failed = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scare', now=0,
                                       save_total=5, save_dc=15, caster_level=4,
                                       target_hit_dice=5)
        self.assertEqual((failed['conditionOverrides'][0]['conditionId'],
                          failed['conditionOverrides'][0]['expiresAtSeconds']),
                         ('frightened', 24))
        saved = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scare', now=0,
                                      save_total=15, save_dc=15, caster_level=4, target_hit_dice=5)
        self.assertEqual((saved['conditionOverrides'][0]['conditionId'],
                          saved['conditionOverrides'][0]['expiresAtSeconds']), ('shaken', 6))

    def test_tashas_laughter_prone_and_dazed_share_the_save(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'tashas-hideous-laughter',
                                       now=0, save_total=5, save_dc=15, caster_level=3,
                                       target_intelligence=8)
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['prone', 'dazed'])
        self.assertEqual([i['expiresAtSeconds'] for i in result['conditionOverrides']], [18, 18])
        with self.assertRaisesRegex(ValueError, 'Intelligence'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'tashas-hideous-laughter',
                                  now=0, save_total=5, save_dc=15, target_intelligence=2)
        with self.assertRaisesRegex(ValueError, 'Intelligence'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'tashas-hideous-laughter',
                                  now=0, save_total=5, save_dc=15)


if __name__ == '__main__':
    unittest.main()


class HoldFamilyTest(unittest.TestCase):
    """The hold family: paralysis with the prose's escape save, and every
    target restriction the prose states."""

    def row(self, spell_id):
        return CATALOG[spell_id][0]

    def test_rows_record_the_escape_save_and_their_target_scopes(self):
        self.assertEqual(self.row('hold-person')['affectsCreatureTypes'], ['humanoid'])
        self.assertEqual(self.row('hold-monster')['excludesCreatureTypes'], ['undead', 'construct'])
        self.assertIsNone(self.row('hold-monster-mass').get('affectsCreatureTypes'))
        for spell_id in ('hold-person', 'hold-person-mass', 'hold-monster', 'hold-monster-mass'):
            row = self.row(spell_id)
            self.assertEqual(row['escapeSave'], dict(onOwnTurn='each-round', actionCost='full-round',
                                                     doesNotProvoke=True))
            self.assertEqual(row['outcomes']['failed'],
                             dict(conditionId='paralyzed', durationRoundsPerCasterLevel=1))
            self.assertTrue(row['dismissible'])

    def test_hold_person_attaches_paralysis_and_the_gates_fail_closed(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'hold-person', now=0, save_total=5,
                                       save_dc=15, caster_level=4,
                                       target_creature_types=['humanoid'])
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['sourceSpellId'], instance['saveDc']),
                         ('paralyzed', 'hold-person', 15))
        self.assertEqual(instance['expiresAtSeconds'], 24)
        with self.assertRaisesRegex(ValueError, 'only affects'):
            condition_spell_actor(CORE, actor, 'hold-person', now=0, save_total=5, save_dc=15,
                                  target_creature_types=['monstrous-humanoid'])
        with self.assertRaisesRegex(ValueError, 'unaffected'):
            condition_spell_actor(CORE, actor, 'hold-monster', now=0, save_total=5, save_dc=15,
                                  target_creature_types=['undead'])
        result = condition_spell_actor(CORE, actor, 'hold-monster-mass', now=0, save_total=5,
                                       save_dc=15, caster_level=4, target_creature_types=['aberration'])
        self.assertEqual(result['conditionOverrides'][0]['conditionId'], 'paralyzed')

    def test_the_escape_save_uses_the_stored_dc_and_ends_every_instance(self):
        held = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'hold-person', now=0,
                                     save_total=5, save_dc=15, caster_level=6,
                                     target_creature_types=['humanoid'])
        with self.assertRaisesRegex(ValueError, 'escape save'):
            attempt_condition_escape(CORE, held, 'blindness-deafness', now=6, save_total=18)
        still = attempt_condition_escape(CORE, held, 'hold-person', now=6, save_total=14)
        self.assertEqual(len(still['conditionOverrides']), 1)
        freed = attempt_condition_escape(CORE, held, 'hold-person', now=6, save_total=15)
        self.assertEqual(freed['conditionOverrides'], [])


class ColorSprayTest(unittest.TestCase):
    """Color spray's Hit-Dice bands attach ordered stages over cumulative windows."""

    def row(self):
        return CATALOG['color-spray'][0]

    def test_bands_match_the_prose(self):
        bands = self.row()['hitDiceBands']
        self.assertEqual([(b.get('maxHitDice'), b.get('minHitDice'), len(b['stages'])) for b in bands],
                         [(2, None, 3), (4, 3, 2), (None, 5, 1)])
        self.assertEqual(bands[0]['stages'][0]['livingConditionIds'], ['unconscious'])
        self.assertEqual(self.row()['requiresAnySense'], ['sight'])

    def test_low_hd_living_target_rides_the_full_sequence(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'color-spray', now=0,
                                       save_total=5, save_dc=15, rolled=[4, 2],
                                       target_hit_dice=2, target_creature_types=['humanoid'],
                                       target_senses=['sight'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['blinded', 'stunned', 'unconscious', 'blinded', 'stunned', 'stunned'])
        windows = {(i['conditionId'], i['expiresAtSeconds']) for i in result['conditionOverrides']}
        self.assertEqual(windows, {('blinded', 24), ('stunned', 24), ('unconscious', 24),
                                   ('blinded', 36), ('stunned', 36), ('stunned', 42)})

    def test_undead_low_hd_targets_skip_the_unconscious_stage(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'color-spray', now=0,
                                       save_total=5, save_dc=15, rolled=[4, 2],
                                       target_hit_dice=2, target_creature_types=['undead'],
                                       target_senses=['sight'])
        self.assertNotIn('unconscious', [i['conditionId'] for i in result['conditionOverrides']])

    def test_mid_band_and_high_band_collapse(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'color-spray', now=0,
                                       save_total=5, save_dc=15, rolled=[3],
                                       target_hit_dice=3, target_creature_types=['humanoid'],
                                       target_senses=['sight'])
        self.assertEqual(sorted({i['expiresAtSeconds'] for i in result['conditionOverrides']}),
                         [18, 24])
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'color-spray', now=0,
                                       save_total=5, save_dc=15, target_hit_dice=6,
                                       target_creature_types=['humanoid'], target_senses=['sight'])
        self.assertEqual([(i['conditionId'], i['expiresAtSeconds']) for i in result['conditionOverrides']],
                         [('stunned', 6)])

    def test_sightless_creatures_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'color-spray', now=0,
                                  save_total=5, save_dc=15, target_hit_dice=2)


class PowerWordTest(unittest.TestCase):
    """The power words band on current hit points with no save."""

    def test_power_word_blind_bands(self):
        row = CATALOG['power-word-blind'][0]
        self.assertIsNone(row['saveType'])
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'power-word-blind', now=0,
                                       target_current_hp=40)
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['dismissible'],
                          'expiresAtSeconds' in instance), ('blinded', False, False))
        result = condition_spell_actor(CORE, actor, 'power-word-blind', now=0,
                                       target_current_hp=80, rolled=[4])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 240)
        result = condition_spell_actor(CORE, actor, 'power-word-blind', now=0,
                                       target_current_hp=150, rolled=[3])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 18)
        with self.assertRaisesRegex(ValueError, 'hit points'):
            condition_spell_actor(CORE, actor, 'power-word-blind', now=0)
        untouched = condition_spell_actor(CORE, actor, 'power-word-blind', now=0,
                                          target_current_hp=201)
        self.assertEqual(untouched['conditionOverrides'], [])

    def test_power_word_stun_bands(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'power-word-stun', now=0,
                                       target_current_hp=30, rolled=[16])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 96)
        result = condition_spell_actor(CORE, actor, 'power-word-stun', now=0,
                                       target_current_hp=120, rolled=[2])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 12)
        self.assertEqual(condition_spell_actor(CORE, actor, 'power-word-stun', now=0,
                                               target_current_hp=151)['conditionOverrides'], [])

    def test_power_word_kill_records_the_death_boundary(self):
        row = CATALOG['power-word-kill'][0]
        self.assertEqual((row['operation'], row['hitPointMaximum'], row['unaffectedAtHitPoints']),
                         ('death-effect', 100, 101))
        self.assertEqual(row['applicationMode'], 'adjudicate')


class PrismaticBlindnessTest(unittest.TestCase):
    """Prismatic blindness: 8 HD or less from the spray, under 8 HD and looking
    at the wall or sphere; larger creatures skip the row rather than refuse it."""

    def test_spray_blinds_8_hd_or_less_with_no_save(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-spray', now=0,
                                       rolled=[3], target_hit_dice=2,
                                       target_creature_types=['humanoid'])
        instance = result['conditionOverrides'][0]
        self.assertEqual((instance['conditionId'], instance['saveDc']), ('blinded', None))
        self.assertEqual(instance['expiresAtSeconds'], 18)
        untouched = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-spray',
                                          now=0, rolled=[3], target_hit_dice=9)
        self.assertEqual(untouched['conditionOverrides'], [])
        with self.assertRaisesRegex(ValueError, 'Supply the target Hit Dice'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-spray', now=0,
                                  rolled=[3])

    def test_wall_blinds_only_under_8_hd_looking_at_it(self):
        row = CATALOG['prismatic-wall'][0]
        self.assertEqual((row['appliesBelowHitDice'], row['requiresAnySense'], row['rangeFt']),
                         (8, ['sight'], 20))
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-wall', now=0,
                                       rolled=[2], target_hit_dice=7, target_senses=['sight'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 12)
        untouched = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-wall',
                                          now=0, rolled=[2], target_hit_dice=8,
                                          target_senses=['sight'])
        self.assertEqual(untouched['conditionOverrides'], [])
        with self.assertRaisesRegex(ValueError, 'senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-wall', now=0,
                                  rolled=[2], target_hit_dice=7)

    def test_sphere_blindness_runs_in_ten_minute_steps(self):
        row = CATALOG['prismatic-sphere'][0]
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'prismatic-sphere', now=0,
                                       rolled=[3], target_hit_dice=7, target_senses=['sight'])
        instance = result['conditionOverrides'][0]
        self.assertEqual(instance['expiresAtSeconds'], 1800)  # 2d4 x 10 minutes
        self.assertEqual(row['outcomes']['failed']['durationMultiplier'], 10)
        self.assertEqual(CATALOG['prismatic-sphere'][1]['entries'],
                         CATALOG['prismatic-wall'][1]['entries'])


class WordSpellTest(unittest.TestCase):
    """The four word spells: caster-level-relative Hit-Dice bands with
    cumulative concurrent effect sets, alignment gates, and the home-plane
    banishment rider."""

    def band_rows(self, spell_id):
        return [r for r in CATALOG[spell_id] if 'relativeHitDiceBands' in r][0]

    def test_rows_carry_the_four_bands_and_their_gates(self):
        expectations = {
            'blasphemy': (['evil'], False),
            'dictum': (['lawful'], False),
            'holy-word': (['good'], True),
            'word-of-chaos': (['chaotic'], True),
        }
        for spell_id, (tag, hearing) in expectations.items():
            row = self.band_rows(spell_id)
            self.assertEqual(row['excludesAlignmentTags'], tag, spell_id)
            self.assertEqual(row.get('requiresAnySense'), ['hearing'] if hearing else None, spell_id)
            self.assertEqual(row['saveType'], None, spell_id)
            offsets = [b['hdAtCasterLevelOffset'] for b in row['relativeHitDiceBands']]
            self.assertEqual(offsets, [-10, -5, -1, 0], spell_id)
            # Cumulative bands: the strongest band lists four effects.
            self.assertEqual(len(row['relativeHitDiceBands'][0]['effects']), 4, spell_id)
            self.assertEqual(len(row['relativeHitDiceBands'][3]['effects']), 1, spell_id)
            banish = [r for r in CATALOG[spell_id] if r['operation'] == 'banish-extraplanar'][0]
            self.assertEqual((banish['whenCasterOnHomePlane'], banish['saveType'],
                              banish['saveModifier'], banish['cannotReturnHours'],
                              banish['regardlessOfHearing']),
                             (True, 'will', -4, 24, True), spell_id)

    def test_band_selection_is_relative_to_caster_level(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                       target_hit_dice=10, target_alignment_tags=['neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['dazed'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 6)
        result = condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                       target_hit_dice=9, target_alignment_tags=['neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['dazed'])

    def test_strong_bands_stack_the_conditions(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                       rolled={0: 5}, target_hit_dice=5,
                                       target_alignment_tags=['neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['paralyzed', 'dazed'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 300)  # 1d10 minutes
        # hd 2 against caster level 10 lands in the caster-level-minus-5 band.
        result = condition_spell_actor(CORE, actor, 'holy-word', now=0, caster_level=10,
                                       rolled={0: 5, 1: 2, 2: 1}, target_hit_dice=2,
                                       target_alignment_tags=['neutral'], target_senses=['hearing'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['paralyzed', 'blinded', 'deafened'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 300)  # 1d10 minutes
        self.assertEqual(result['conditionOverrides'][1]['expiresAtSeconds'], 12)  # 2d4 rounds
        self.assertEqual(result['conditionOverrides'][2]['expiresAtSeconds'], 6)   # 1d4 rounds
        # hd 1 against a 12th-level caster reaches the strongest band: the
        # kill and the other bands' effects all apply; the kill stays
        # caller-side.
        result = condition_spell_actor(CORE, actor, 'holy-word', now=0, caster_level=12,
                                       rolled={1: 3, 2: 2, 3: 1}, target_hit_dice=1,
                                       target_alignment_tags=['neutral'], target_senses=['hearing'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['paralyzed', 'blinded', 'deafened'])

    def test_caller_side_effects_never_become_instances(self):
        # hd 3 against caster level 10: the caster-level-minus-5 band.
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'dictum', now=0,
                                       caster_level=10, rolled={0: 9, 2: 2}, target_hit_dice=3,
                                       target_alignment_tags=['neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['paralyzed', 'deafened'])  # slow stays caller-side
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 540)  # 1d10 minutes
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'word-of-chaos', now=0,
                                       caster_level=10, rolled={0: 4, 2: 2}, target_hit_dice=1,
                                       target_alignment_tags=['neutral'], target_senses=['hearing'])
        confused = next(i for i in result['conditionOverrides'] if i['conditionId'] == 'confused')
        self.assertEqual((confused['expiresAtSeconds'], confused['mindAffectingEnchantment']),
                         (240, True))

    def test_above_caster_level_and_excluded_alignments_are_skipped(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                       target_hit_dice=11, target_alignment_tags=['neutral'])
        self.assertEqual(result['conditionOverrides'], [])
        with self.assertRaisesRegex(ValueError, 'alignment tags'):
            condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                  target_hit_dice=5)
        result = condition_spell_actor(CORE, actor, 'blasphemy', now=0, caster_level=10,
                                       target_hit_dice=5, target_alignment_tags=['evil'])
        self.assertEqual(result['conditionOverrides'], [])
        result = condition_spell_actor(CORE, actor, 'word-of-chaos', now=0, caster_level=10,
                                       rolled={0: 4, 2: 1}, target_hit_dice=5,
                                       target_alignment_tags=['lawful', 'neutral'],
                                       target_senses=['hearing'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']],
                         ['confused', 'stunned', 'deafened'])
        # Equal to the caster's level: only the weakest effect.
        result = condition_spell_actor(CORE, actor, 'word-of-chaos', now=0, caster_level=10,
                                       rolled={0: 1}, target_hit_dice=10,
                                       target_alignment_tags=['neutral'], target_senses=['hearing'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['deafened'])

    def test_holy_word_requires_hearing(self):
        with self.assertRaisesRegex(ValueError, 'senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'holy-word', now=0,
                                  caster_level=10, target_hit_dice=5,
                                  target_alignment_tags=['neutral'])


class EyebiteTest(unittest.TestCase):
    def test_bands_and_their_riders(self):
        row = CATALOG['eyebite'][0]
        self.assertEqual((row['saveType'], row['saveMode'], row['excludesCreatureTypes']),
                         ('fortitude', 'negates', ['undead', 'construct']))
        self.assertEqual([b.get('minHitDice') for b in row['hitDiceBands']], [10, 5, None])
        self.assertEqual([b.get('maxHitDice') for b in row['hitDiceBands']], [None, 9, 4])

    def test_sickened_runs_ten_minutes_per_caster_level(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'eyebite', now=0,
                                       save_total=5, save_dc=15, caster_level=8,
                                       target_hit_dice=12, target_creature_types=['humanoid'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['sickened'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 4800)
        self.assertEqual(result['conditionOverrides'][0]['cureExclusions'],
                         ['remove-disease', 'heal'])
        self.assertEqual(result['conditionOverrides'][0]['curedBySpellIds'], ['remove-curse'])

    def test_mid_band_panic_then_shaken_then_sickened(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'eyebite', now=0,
                                       save_total=5, save_dc=15, caster_level=8,
                                       rolled={0: 3}, target_hit_dice=7,
                                       target_creature_types=['humanoid'])
        by_id = {i['conditionId']: i for i in result['conditionOverrides']}
        self.assertEqual(by_id['panicked']['expiresAtSeconds'], 18)
        self.assertEqual(by_id['shaken']['expiresAtSeconds'], 18 + 4800)
        self.assertEqual(by_id['sickened']['expiresAtSeconds'], 4800)
        self.assertEqual((by_id['shaken']['rePanicsOnSightOfCaster'], by_id['panicked']['fearEffect']),
                         (True, True))

    def test_low_band_coma_is_flagged_unconscious(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'eyebite', now=0,
                                       save_total=5, save_dc=15, caster_level=8,
                                       rolled={1: 2}, target_hit_dice=4,
                                       target_creature_types=['humanoid'])
        comatose = result['conditionOverrides'][0]
        self.assertEqual(comatose['conditionId'], 'unconscious')
        self.assertEqual((comatose['awakeningBlockedShortOfDispelling'], comatose['notASleepEffect'],
                          comatose['elvesNotImmune']), (True, True, True))

    def test_saved_target_is_untouched_and_undead_is_refused(self):
        actor = dict(conditionOverrides=[])
        result = condition_spell_actor(CORE, actor, 'eyebite', now=0, save_total=18, save_dc=15,
                                       caster_level=8, target_hit_dice=12,
                                       target_creature_types=['humanoid'])
        self.assertEqual(result['conditionOverrides'], [])
        with self.assertRaisesRegex(ValueError, 'creature types'):
            condition_spell_actor(CORE, actor, 'eyebite', now=0, save_total=5, save_dc=15,
                                  caster_level=8, target_hit_dice=12)


class RayOfExhaustionTest(unittest.TestCase):
    def test_failed_save_exhausts_for_the_spell_duration(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'ray-of-exhaustion', now=0,
                                       save_total=5, save_dc=15, caster_level=5,
                                       target_creature_types=['humanoid'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['exhausted'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 300)

    def test_partial_save_leaves_fatigued(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'ray-of-exhaustion', now=0,
                                       save_total=17, save_dc=15, caster_level=5,
                                       target_creature_types=['humanoid'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['fatigued'])

    def test_an_already_fatigued_target_is_exhausted_regardless_of_save(self):
        result = condition_spell_actor(CORE, dict(conditionIds=['fatigued'], conditionOverrides=[]),
                                       'ray-of-exhaustion', now=0, save_total=19, save_dc=15,
                                       caster_level=5, target_creature_types=['humanoid'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['exhausted'])

    def test_an_already_exhausted_target_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'already exhausted'):
            condition_spell_actor(CORE, dict(conditionIds=['exhausted'], conditionOverrides=[]),
                                  'ray-of-exhaustion', now=0, save_total=5, save_dc=15,
                                  caster_level=5, target_creature_types=['humanoid'])


class ScintillatingPatternTest(unittest.TestCase):
    def test_pool_and_bands(self):
        row = CATALOG['scintillating-pattern'][0]
        self.assertEqual((row['hitDicePool'], row['poolAllocation'], row['requiresAnySense']),
                         (dict(perCasterLevel=1, maximum=20),
                          'fewest-first-closest-first-wasted-remainder', ['sight']))
        self.assertEqual([(b.get('maxHitDice'), b.get('minHitDice'), len(b['stages']))
                          for b in row['hitDiceBands']], [(6, None, 3), (12, 7, 2), (None, 13, 1)])
        self.assertEqual(row['hitDiceBands'][0]['stages'][0]['nonlivingSubstituteConditionId'],
                         'stunned')

    def test_living_low_hd_target_rides_the_staged_windows(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scintillating-pattern',
                                       now=0, rolled={0: 2, 1: 1, 2: 3}, target_hit_dice=6,
                                       target_creature_types=['humanoid'], target_senses=['sight'])
        self.assertEqual([(i['conditionId'], i['expiresAtSeconds']) for i in result['conditionOverrides']],
                         [('unconscious', 12), ('stunned', 18), ('confused', 36)])

    def test_nonliving_targets_substitute_stunned_for_the_coma(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scintillating-pattern',
                                       now=0, rolled={0: 2, 1: 1, 2: 3}, target_hit_dice=6,
                                       target_creature_types=['construct'], target_senses=['sight'])
        self.assertEqual([(i['conditionId'], i['expiresAtSeconds']) for i in result['conditionOverrides']],
                         [('stunned', 12), ('stunned', 18), ('confused', 36)])

    def test_high_hd_targets_only_confused_and_sightless_are_refused(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scintillating-pattern',
                                       now=0, rolled={0: 1}, target_hit_dice=13,
                                       target_creature_types=['humanoid'], target_senses=['sight'])
        self.assertEqual([(i['conditionId'], i['expiresAtSeconds']) for i in result['conditionOverrides']],
                         [('confused', 6)])
        with self.assertRaisesRegex(ValueError, 'senses'):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'scintillating-pattern', now=0,
                                  rolled={0: 1}, target_hit_dice=6)


class AlignedSmiteTest(unittest.TestCase):
    """The aligned smites: alignment gates, partial saves negating the rider,
    and the prose cure rules."""

    def rows(self, spell_id):
        return [r for r in CATALOG[spell_id] if r['operation'] == 'condition-delivery'][0]

    def test_gates_and_riders_match_the_prose(self):
        expectations = {
            'unholy-blight': ('evil', 'sickened'),
            'holy-smite': ('good', 'blinded'),
            'orders-wrath': ('lawful', 'dazed'),
        }
        for spell_id, (tag, condition_id) in expectations.items():
            row = self.rows(spell_id)
            self.assertEqual((row['saveType'], row['saveMode'], row['excludesAlignmentTags']),
                             ('will', 'partial', [tag]), spell_id)
            outcome = row['outcomes']['failed']
            self.assertEqual(outcome['conditionId'], condition_id, spell_id)
            self.assertEqual(outcome['cureExclusions'], ['remove-disease', 'heal'], spell_id)
            self.assertEqual(outcome['curedBySpellIds'], ['remove-curse'], spell_id)

    def test_unholy_blight_sickens_1d4_rounds_only_on_a_failed_save(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'unholy-blight', now=0,
                                       save_total=5, save_dc=15, rolled=3,
                                       target_alignment_tags=['neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['sickened'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 18)
        clean = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'unholy-blight', now=0,
                                      save_total=17, save_dc=15, rolled=3,
                                      target_alignment_tags=['good'])
        self.assertEqual(clean['conditionOverrides'], [])

    def test_smite_riders_run_one_round(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'holy-smite', now=0,
                                       save_total=5, save_dc=15,
                                       target_alignment_tags=['neutral'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 6)
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'orders-wrath', now=0,
                                       save_total=5, save_dc=15,
                                       target_alignment_tags=['chaotic', 'neutral'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['dazed'])

    def test_excluded_alignments_are_skipped(self):
        for spell_id, tag in (('unholy-blight', 'evil'), ('holy-smite', 'good'),
                              ('orders-wrath', 'lawful')):
            with self.assertRaisesRegex(ValueError, 'alignment tags'):
                condition_spell_actor(CORE, dict(conditionOverrides=[]), spell_id, now=0,
                                      save_total=5, save_dc=15)
            result = condition_spell_actor(CORE, dict(conditionOverrides=[]), spell_id, now=0,
                                           save_total=5, save_dc=15, target_alignment_tags=[tag])
            self.assertEqual(result['conditionOverrides'], [], spell_id)


class GhoulTouchTest(unittest.TestCase):
    def test_paralysis_runs_one_d6_plus_two_rounds(self):
        result = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'ghoul-touch', now=0,
                                       save_total=5, save_dc=15, rolled=4,
                                       target_creature_types=['humanoid'])
        self.assertEqual([i['conditionId'] for i in result['conditionOverrides']], ['paralyzed'])
        self.assertEqual(result['conditionOverrides'][0]['expiresAtSeconds'], 36)  # 1d6+2 rounds

    def test_gates(self):
        with self.assertRaisesRegex(ValueError, "affects \['humanoid'\]"):
            condition_spell_actor(CORE, dict(conditionOverrides=[]), 'ghoul-touch', now=0,
                                  save_total=5, save_dc=15, rolled=4,
                                  target_creature_types=['monstrous-humanoid'])
        clean = condition_spell_actor(CORE, dict(conditionOverrides=[]), 'ghoul-touch', now=0,
                                      save_total=18, save_dc=15, rolled=4,
                                      target_creature_types=['humanoid'])
        self.assertEqual(clean['conditionOverrides'], [])
        row = CATALOG['ghoul-touch'][0]
        self.assertEqual((row['requiresMeleeTouchAttack'], row['saveType'], row['saveMode']),
                         (True, 'fortitude', 'negates'))
        self.assertIn('carrion stench', row['targetNote'])
        self.assertIn('neutralize poison', row['targetNote'])


class OttoAndMonitorTest(unittest.TestCase):
    def test_ottos_rows_carry_the_exact_penalties(self):
        row = CATALOG['ottos-irresistible-dance'][0]
        self.assertEqual((row['operation'], row['saveType'], row['acPenalty'],
                          row['reflexSavePenalty'], row['negatesHeldShieldAcBonus'],
                          row['provokesAttacksOfOpportunityEachRound']),
                         ('compelled-dance', None, -4, -10, True, True))
        self.assertEqual((row['durationRoundsDice'], row['durationRoundsFlatAdd']), ('1d4', 1))
        self.assertEqual(row['applicationMode'], 'adjudicate')

    def test_status_records_the_monitored_conditions(self):
        row = CATALOG['status'][0]
        self.assertEqual(row['operation'], 'status-monitor')
        self.assertEqual(row['monitoredConditionIds'],
                         ['disabled', 'staggered', 'unconscious', 'dying', 'nauseated',
                          'panicked', 'stunned', 'confused'])
        self.assertEqual(row['monitoredStates'], ['poisoned', 'diseased'])
        self.assertEqual((row['distanceUnaffected'], row['samePlaneOnly'],
                          row['endsWhenSubjectDiesOrLeavesPlane']), (True, True, True))

    def test_status_keeps_its_hour_per_level_instance_duration(self):
        for row in CATALOG['status']:
            self.assertEqual(row['duration'], {'unit': 'hour', 'perCasterLevel': 1})


class GeasLesserTest(unittest.TestCase):
    def test_row_carries_the_command_rules(self):
        row = CATALOG['geas-lesser'][0]
        self.assertEqual((row['operation'], row['saveType'], row['saveMode'],
                          row['hitDiceMaximum'], row['requiresUnderstandingTheCaster'],
                          row['cannotCompelSuicideOrCertainDeath'],
                          row['openEndedTaskMaximumDaysPerCasterLevel']),
                         ('geas-command', 'will', 'negates', 7, True, True, 1))
        self.assertEqual(row['disobediencePenalty'],
                         dict(abilityPenaltyPerDayBlocked=-2, maximumPenalty=-8,
                              minimumAbilityScore=1, removedAfterResuming24Hours=True))
        self.assertEqual(row['notDispelledBy'], ['dispel-magic'])
        self.assertEqual(row['endedBy'],
                         ['break-enchantment', 'limited-wish', 'remove-curse', 'miracle', 'wish'])

    def test_instance_duration_is_dismissible_days_per_level(self):
        for row in CATALOG['geas-lesser']:
            self.assertEqual(row['duration'], {'unit': 'day', 'perCasterLevel': 1,
                                               'dismissible': True})
