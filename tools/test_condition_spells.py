import json
import unittest

from tools.condition_cures import apply_condition_cure, cure_actor
from tools.condition_spells import condition_spell_actor
from tools.organize_core import PATH

CORE = json.loads(PATH.read_bytes())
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
