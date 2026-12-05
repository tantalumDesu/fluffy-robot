import json
import unittest

from tools.actor_state import apply_cast, new_state, project_sheet
from tools.effect_state import active_spells, apply_spell
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import defensive_concealment

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


CLOCK = dict(gameSeconds=0)


def pairs(instances):
    return [(effect, {'casterLevel': instance['casterLevel'], **instance.get('choices', {})})
            for instance in instances for effect in CATALOG[instance['spellId']]]


def cast(spell_id, caster_level=6, choices=None):
    return apply_spell([], CATALOG, spell_id, caster_level, CLOCK, die, choices=choices)[0]


class CorpusRowTest(unittest.TestCase):
    def test_blur_row_matches_its_prose(self):
        row = CATALOG['blur'][0]
        self.assertEqual((row['operation'], row['missChancePercent'], row['applicationMode']),
                         ('defensive-concealment', 20, 'adjudicate'))
        self.assertTrue(row['suppressedByTrueSeeing'])
        self.assertTrue(row['ignoredWhenAttackerCannotSee'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 1, 'dismissible': True})
        self.assertEqual(row['source']['heading'], 'Blur')

    def test_displacement_entropic_shield_and_mist_rows_match_their_prose(self):
        displacement = CATALOG['displacement'][0]
        self.assertEqual((displacement['missChancePercent'], displacement['totalConcealmentLike'],
                          displacement['targetableNormally'], displacement['suppressedByTrueSeeing']),
                         (50, True, True, True))
        self.assertEqual(displacement['duration'], {'unit': 'round', 'perCasterLevel': 1,
                                                    'dismissible': True})
        entropic = CATALOG['entropic-shield'][0]
        self.assertEqual((entropic['missChancePercent'], entropic['attackKinds'],
                          entropic['requiresAttackRoll']), (20, ['ranged'], True))
        mist = CATALOG['obscuring-mist'][0]
        self.assertEqual(mist['distanceBands'],
                         [dict(withinFt=5, missChancePercent=20),
                          dict(beyondFt=5, missChancePercent=50, totalConcealment=True)])
        self.assertEqual((mist['obscuresSightBeyondFt'], mist['functionsUnderwater']), (5, False))
        self.assertEqual(mist['windDispersalRounds'], {'moderate': 4, 'strong': 1})
        self.assertEqual(mist['burnedAwayBySpellIds'], ['fireball', 'flame-strike', 'wall-of-fire'])
        self.assertNotIn('dismissible', mist['duration'])

    def test_no_grant_is_a_standing_sheet_number(self):
        from tools.effect_policy import application_mode
        for spell_id in ('blur', 'displacement', 'entropic-shield', 'obscuring-mist'):
            self.assertEqual(application_mode(CATALOG[spell_id][0]), 'adjudicate')


class BlurAndDisplacementTest(unittest.TestCase):
    def test_blur_grants_twenty_percent_against_seen_attackers(self):
        self.assertEqual(defensive_concealment(pairs([cast('blur')])), 20)

    def test_blur_is_suppressed_by_true_seeing_only(self):
        self.assertEqual(defensive_concealment(pairs([cast('blur')]), true_seeing=True), 0)
        # See invisibility does not counteract blur: there is no suppression
        # channel for it, so the grant stands.
        self.assertEqual(defensive_concealment(pairs([cast('blur')]), attacker_sees=False), 0)

    def test_displacement_grants_fifty_percent_and_stays_targetable(self):
        row = CATALOG['displacement'][0]
        self.assertEqual(defensive_concealment(pairs([cast('displacement')])), 50)
        self.assertTrue(row['targetableNormally'])
        self.assertEqual(defensive_concealment(pairs([cast('displacement')]), true_seeing=True), 0)

    def test_miss_chances_never_stack(self):
        both = [cast('blur'), cast('displacement')]
        self.assertEqual(defensive_concealment(pairs(both)), 50)


class EntropicShieldTest(unittest.TestCase):
    def test_only_ranged_attack_rolls_are_deflected(self):
        shield = pairs([cast('entropic-shield')])
        self.assertEqual(defensive_concealment(shield, attack_kind='ranged'), 20)
        self.assertEqual(defensive_concealment(shield, attack_kind='melee'), 0)

    def test_a_missing_attack_kind_fails_closed(self):
        with self.assertRaises(ValueError):
            defensive_concealment(pairs([cast('entropic-shield')]))


class ObscuringMistTest(unittest.TestCase):
    def test_miss_chance_bands_by_distance(self):
        mist = pairs([cast('obscuring-mist')])
        self.assertEqual(defensive_concealment(mist, distance_ft=5), 20)
        self.assertEqual(defensive_concealment(mist, distance_ft=6), 50)
        self.assertEqual(defensive_concealment(mist, distance_ft=60), 50)

    def test_missing_or_negative_distance_fails_closed(self):
        mist = pairs([cast('obscuring-mist')])
        with self.assertRaises(ValueError):
            defensive_concealment(mist)
        with self.assertRaises(ValueError):
            defensive_concealment(mist, distance_ft=-1)

    def test_the_mist_does_not_function_underwater(self):
        mist = pairs([cast('obscuring-mist')])
        self.assertEqual(defensive_concealment(mist, distance_ft=30, underwater=True), 0)

    def test_wind_and_fire_dispersal_ride_the_row_for_the_caller(self):
        row = CATALOG['obscuring-mist'][0]
        self.assertEqual((row['windDispersalRounds']['strong'],
                          row['windDispersalRounds']['moderate']), (1, 4))
        self.assertIn('fireball', row['burnedAwayBySpellIds'])


class MixedAndIntegrationTest(unittest.TestCase):
    def test_the_best_grant_wins_across_mixed_sources(self):
        effects = pairs([cast('entropic-shield'), cast('obscuring-mist'), cast('blur')])
        self.assertEqual(defensive_concealment(effects, attack_kind='ranged', distance_ft=30), 50)
        self.assertEqual(defensive_concealment(effects, attack_kind='melee', distance_ft=3), 20)
        # True seeing suppresses blur and displacement but not the physical
        # fog: at 30 feet the mist's total-concealment band still stands.
        self.assertEqual(defensive_concealment(effects, attack_kind='melee', distance_ft=30,
                                               true_seeing=True), 50)

    def test_instances_expire_on_their_canon_durations(self):
        displacement = cast('displacement', 6)
        self.assertEqual(active_spells([displacement], dict(gameSeconds=35)), [displacement])
        self.assertEqual(active_spells([displacement], dict(gameSeconds=37)), [])
        blur = cast('blur', 6)
        self.assertEqual(active_spells([blur], dict(gameSeconds=359)), [blur])
        self.assertEqual(active_spells([blur], dict(gameSeconds=360)), [])

    def test_concealment_leaves_no_standing_sheet_numbers(self):
        state = new_state()
        history = dict(characterLevel=6, classLevels={'wizard': 6},
                       classBaseCombat=dict(bab=3, fort=2, ref=2, will=4))
        scores = dict(str=10, dex=14, con=10, int=18, wis=10, cha=10)
        state = apply_cast(state, CORE, 'blur', 6, CLOCK, die)
        state = apply_cast(state, CORE, 'displacement', 6, CLOCK, die)
        sheet, swept, expired = project_sheet(CORE, history, 'human', scores, state, now=CLOCK)
        self.assertEqual((expired, swept['spellInstances']), ([], swept['spellInstances']))
        self.assertEqual(sheet['abilityScores']['dex'], 14)
        self.assertEqual(sheet['ac']['normal']['modifiers'], 0)
        # The grants stay consumable through the same swept state.
        self.assertEqual(defensive_concealment([(effect, {'casterLevel': 6})
                                                for instance in swept['spellInstances']
                                                for effect in CATALOG[instance['spellId']]]), 50)


if __name__ == '__main__':
    unittest.main()
