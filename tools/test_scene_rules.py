"""The DM scene rules: attitudes, knowledge identification, overland travel,
illumination, and vital statistics — every number source-true from the bake."""
import unittest

from tools.attitudes import attitude_actions, improve_attitude
from tools.core_cache import load_core
from tools.illumination import illumination_at, light_profile, visibility
from tools.knowledge import identify_monster
from tools.overland import travel_day, travel_hour
from tools.vital_statistics import (aging_effect, height_and_weight, maximum_age,
                                    starting_age_plan)

CORE = load_core()
ATTITUDES = CORE['skills']['influencingAttitudes']
OVERLAND = CORE['mechanics']['overlandMovement']
ILLUMINATION = CORE['mechanics']['illumination']
VITALS = CORE['progression']['vitalStatisticsByRaceId']


class AttitudeTest(unittest.TestCase):
    def test_the_matrix_lands_from_the_canon(self):
        self.assertEqual(ATTITUDES['matrix']['Hostile']['Unfriendly']['dc'], 20)
        self.assertEqual(ATTITUDES['matrix']['Hostile']['Helpful']['dc'], 50)
        self.assertEqual(ATTITUDES['matrix']['Unfriendly']['Indifferent']['dc'], 15)
        self.assertEqual(ATTITUDES['matrix']['Indifferent']['Friendly']['dc'], 15)
        self.assertTrue(ATTITUDES['matrix']['Indifferent']['Unfriendly']['unreachable'])
        self.assertIsNone(ATTITUDES['matrix']['Helpful']['Hostile']['dc'])
        self.assertEqual(ATTITUDES['rushedPenalty'], -10)

    def test_one_step_at_a_time_with_the_canon_dcs(self):
        result = improve_attitude(CORE, current='hostile', check_result=15)
        self.assertEqual((result['fromAttitude'], result['toAttitude'], result['dc']),
                         ('hostile', 'unfriendly', 20))
        self.assertFalse(result['success'])
        moved_up = improve_attitude(CORE, current='hostile', check_result=25)
        self.assertTrue(moved_up['success'])
        moved = improve_attitude(CORE, current='unfriendly', check_result=25)
        self.assertEqual((moved['toAttitude'], moved['dc'], moved['success']),
                         ('indifferent', 15, True))
        self.assertEqual(moved['behavior']['means'], 'Doesn\'t much care')

    def test_the_ladder_tops_out_and_unknown_attitudes_refuse(self):
        with self.assertRaises(ValueError):
            improve_attitude(CORE, current='helpful', check_result=50)
        with self.assertRaises(ValueError):
            improve_attitude(CORE, current='bemused', check_result=20)

    def test_behaviors_carry_means_and_possible_actions(self):
        hostile = attitude_actions(CORE, 'hostile')
        self.assertEqual(hostile['means'], 'Will take risks to hurt you')
        self.assertIn('Attack', hostile['possibleActions'])
        with self.assertRaises(ValueError):
            attitude_actions(CORE, 'curious')


class KnowledgeTest(unittest.TestCase):
    def test_the_dc_is_ten_plus_hit_dice(self):
        result = identify_monster(CORE, hit_dice=4, check_result=14)
        self.assertEqual(result['dc'], 14)
        self.assertTrue(result['success'])
        self.assertEqual(result['pieces'], 1)

    def test_one_more_piece_per_five_over(self):
        self.assertEqual(identify_monster(CORE, hit_dice=4, check_result=24)['pieces'], 3)
        self.assertEqual(identify_monster(CORE, hit_dice=4, check_result=19)['pieces'], 2)
        self.assertEqual(identify_monster(CORE, hit_dice=4, check_result=18)['pieces'], 1)
        self.assertEqual(identify_monster(CORE, hit_dice=4, check_result=13)['pieces'], 0)
        with self.assertRaises(ValueError):
            identify_monster(CORE, hit_dice=0, check_result=20)


class OverlandTest(unittest.TestCase):
    def test_the_canon_day_rates_land_from_the_table(self):
        receipt = travel_day(CORE, speed_ft=30, terrain='plains', path='road-or-trail')
        self.assertEqual(receipt['milesPerDay'], 24.0)  # 30-ft walk day, x1 plains road
        self.assertEqual(receipt['baseMilesPerHour'], 3.0)

    def test_terrain_multiplies(self):
        hills_trackless = travel_day(CORE, speed_ft=20, terrain='hills', path='trackless')
        self.assertEqual(hills_trackless['milesPerDay'], 8.0)  # 16 x 1/2
        jungle_road = travel_day(CORE, speed_ft=40, terrain='jungle', path='road-or-trail')
        self.assertEqual(jungle_road['milesPerDay'], 24.0)  # the 40-ft day is 32 miles, x 3/4

    def test_hampered_movement_multiplies_and_impassable_refuses(self):
        slow = travel_day(CORE, speed_ft=30, terrain='plains', path='road-or-trail',
                          hampered=('difficult terrain', 'poor visibility'))
        self.assertEqual(slow['milesPerDay'], 6.0)  # 24 x 2 x 2
        self.assertEqual(slow['hampered'], ['Difficult terrain', 'Poor visibility'])
        with self.assertRaises(ValueError):
            travel_day(CORE, speed_ft=30, terrain='plains', path='road-or-trail',
                       hampered=('impassable',))

    def test_mounts_carry_their_own_rates(self):
        horse = travel_day(CORE, mount='Light horse or light warhorse', terrain='plains',
                           path='road-or-trail')
        self.assertEqual(horse['milesPerDay'], 48.0)
        loaded = travel_day(CORE, mount='Light horse (151\u2013450 lb.)', terrain='plains',
                            path='road-or-trail')
        self.assertEqual(loaded['milesPerDay'], 32.0)
        cart = travel_day(CORE, mount='Cart or wagon', terrain='plains', path='road-or-trail')
        self.assertEqual(cart['milesPerDay'], 16.0)
        with self.assertRaises(ValueError):
            travel_day(CORE, mount='A purple whale', terrain='plains')

    def test_the_downstream_current_belongs_to_the_rowed_boats(self):
        keelboat = travel_day(CORE, mount='Keelboat (rowed)', terrain='plains',
                              path='road-or-trail', downstream_current=True)
        self.assertEqual(keelboat['milesPerDay'], 52.0)  # 10 + the canon's additional 42
        self.assertEqual(keelboat['downstreamCurrent']['additionalMilesPerDay'], 42.0)
        with self.assertRaises(ValueError):
            travel_day(CORE, mount='Sailing ship (sailed)', terrain='plains',
                       path='road-or-trail', downstream_current=True)
        with self.assertRaises(ValueError):
            travel_day(CORE, mount='Light horse or light warhorse', terrain='plains',
                       path='road-or-trail', downstream_current=True)

    def test_off_table_speeds_refuse_rather_than_interpolate(self):
        with self.assertRaises(ValueError):
            travel_day(CORE, speed_ft=25, terrain='plains')
        with self.assertRaises(ValueError):
            travel_hour(CORE, speed_ft=50, terrain='plains')
        with self.assertRaises(ValueError):
            travel_day(CORE, speed_ft=30, terrain='the moon')
        hourly = travel_hour(CORE, speed_ft=30, terrain='plains', path='trackless')
        self.assertEqual(hourly['milesPerHour'], 2.25)  # 3 x 3/4


class IlluminationTest(unittest.TestCase):
    def test_the_canon_rows_land(self):
        torch = ILLUMINATION['sourcesById']['torch']
        self.assertEqual((torch['brightRadiusFt'], torch['shadowyRadiusFt']), (20.0, 40.0))
        bullseye = ILLUMINATION['sourcesById']['lantern-bullseye']
        self.assertEqual((bullseye['brightRadiusFt'], bullseye['shadowyRadiusFt'], bullseye['cone']),
                         (60.0, 120.0, True))
        self.assertEqual(bullseye['footnote'], '2')
        candle = ILLUMINATION['sourcesById']['candle']
        self.assertIsNone(candle['brightRadiusFt'])
        self.assertEqual(candle['shadowyRadiusFt'], 5.0)
        self.assertTrue(candle['special'].startswith('A candle does not provide bright'))
        self.assertEqual(ILLUMINATION['sourcesById']['daylight']['kind'], 'spell')

    def test_the_band_depends_on_the_scene_the_caller_describes(self):
        # each source carries its distance from the point being queried
        bright = illumination_at(CORE, sources=[dict(sourceId='torch', distanceFt=15)],
                                 distance_ft=0)
        self.assertEqual(bright['band'], 'bright')
        edge = illumination_at(CORE, sources=[dict(sourceId='torch', distanceFt=30)],
                               distance_ft=0)
        self.assertEqual(edge['band'], 'shadowy')
        dark = illumination_at(CORE, sources=[dict(sourceId='torch', distanceFt=41)],
                               distance_ft=0)
        self.assertEqual(dark['band'], 'none')

    def test_cone_sources_only_cover_their_cone(self):
        behind = illumination_at(CORE, sources=[dict(sourceId='lantern-bullseye', distanceFt=30,
                                                     withinCone=False)], distance_ft=30)
        self.assertEqual(behind['band'], 'none')
        self.assertFalse(behind['considered'][0]['applies'])
        ahead = illumination_at(CORE, sources=[dict(sourceId='lantern-bullseye', distanceFt=30)],
                                distance_ft=30)
        self.assertEqual(ahead['band'], 'bright')

    def test_the_best_band_wins_and_candles_stay_shadowy(self):
        scene = [dict(sourceId='candle', distanceFt=3), dict(sourceId='sunrod', distanceFt=10)]
        lit = illumination_at(CORE, sources=scene, distance_ft=0)
        self.assertEqual(lit['band'], 'bright')
        candle_only = illumination_at(CORE, sources=[dict(sourceId='candle', distanceFt=3)],
                                      distance_ft=3)
        self.assertEqual(candle_only['band'], 'shadowy')

    def test_visibility_composes_darkvision(self):
        dark = visibility(CORE, sources=[dict(sourceId='torch', distanceFt=50)], distance_ft=50,
                          darkvision_ft=60)
        self.assertEqual((dark['band'], dark['darkvisionApplies']), ('none', True))
        human = visibility(CORE, sources=[dict(sourceId='torch', distanceFt=50)], distance_ft=50)
        self.assertFalse(human['darkvisionApplies'])
        lit = visibility(CORE, sources=[dict(sourceId='everburning-torch', distanceFt=10)],
                         distance_ft=10, darkvision_ft=0)
        self.assertEqual(lit['band'], 'bright')
        with self.assertRaises(ValueError):
            light_profile(CORE, 'a-bonfire-of-unusual-size')


class VitalStatisticsTest(unittest.TestCase):
    def test_starting_ages_read_the_transcribed_columns(self):
        sorcerer = starting_age_plan(CORE, race_id='human', class_id='sorcerer')
        self.assertEqual((sorcerer['adulthoodYears'], sorcerer['dice']), (15, '1d4'))
        fighter = starting_age_plan(CORE, race_id='dwarf', class_id='fighter')
        self.assertEqual((fighter['adulthoodYears'], fighter['dice']), (40, '5d6'))
        self.assertEqual(fighter['minimumStartingAge'], 45)  # adulthood + the dice count
        # The owner plugged the wizard into the third column (2026-12-07);
        # the bake parses the columns from the table's own header.
        wizard = starting_age_plan(CORE, race_id='human', class_id='wizard')
        self.assertEqual((wizard['columnIndex'], wizard['dice']), (2, '2d6'))
        self.assertEqual(wizard['minimumStartingAge'], 17)
        self.assertIn('wizard', wizard['columnClasses'])
        elf_wizard = starting_age_plan(CORE, race_id='elf', class_id='wizard')
        self.assertEqual(elf_wizard['dice'], '10d6')
        with self.assertRaises(ValueError):
            starting_age_plan(CORE, race_id='human', class_id='commoner')  # no column for NPC classes
        with self.assertRaises(ValueError):
            starting_age_plan(CORE, race_id='warforged', class_id='fighter')

    def test_aging_steps_are_cumulative(self):
        prime = aging_effect(CORE, race_id='human', age_years=34)
        self.assertEqual((prime['stage'], prime['physicalPenalty'], prime['mentalBonus']),
                         (None, 0, 0))
        middle = aging_effect(CORE, race_id='human', age_years=35)
        self.assertEqual((middle['stage'], middle['physicalPenalty']), ('middle age', 1))
        old = aging_effect(CORE, race_id='human', age_years=53)
        self.assertEqual((old['stage'], old['physicalPenalty'], old['mentalBonus']), ('old age', 3, 2))
        venerable = aging_effect(CORE, race_id='elf', age_years=350)
        self.assertEqual((venerable['stage'], venerable['physicalPenalty'], venerable['mentalBonus']),
                         ('venerable age', 6, 3))
        self.assertTrue(venerable['neverBelowOne'])

    def test_the_maximum_age_is_the_dms_secret_roll(self):
        self.assertEqual(maximum_age(CORE, race_id='human', roll_total=22)['maximumAgeYears'], 92)
        with self.assertRaises(ValueError):
            maximum_age(CORE, race_id='human', roll_total=1)  # 2d20 rolls at least 2
        with self.assertRaises(ValueError):
            maximum_age(CORE, race_id='human', roll_total=41)  # 2d20 tops at 40
        self.assertEqual(maximum_age(CORE, race_id='dwarf', roll_total=100)['maximumAgeYears'], 350)

    def test_height_and_weight_follow_the_multiplication_rule(self):
        # Human male: base 58 in, +2d10 height; extra weight = height roll x 2d4.
        result = height_and_weight(CORE, race_id='human', gender='male',
                                   height_roll=12, weight_multiplier_roll=5)
        self.assertEqual(result['heightInches'], 70)
        self.assertEqual(result['weightLb'], 120 + 12 * 5)
        gnome = height_and_weight(CORE, race_id='gnome', gender='female',
                                  height_roll=5, overrides=None)
        self.assertEqual(gnome['weightMultiplier'], '0')
        self.assertEqual(gnome['weightLb'], 35 + 5)  # 'x 1 lb.': the height roll alone

    def test_the_player_overrides_win(self):
        chosen = height_and_weight(CORE, race_id='human', gender='female',
                                   overrides=dict(heightInches=66, weightLb=150))
        self.assertEqual((chosen['heightInches'], chosen['weightLb']), (66, 150))
        self.assertTrue(all(chosen['chosen'].values()))
        half_choice = height_and_weight(CORE, race_id='human', gender='male',
                                        height_roll=7, overrides=dict(weightLb=200))
        self.assertEqual(half_choice['heightInches'], 65)  # rolled
        self.assertEqual(half_choice['weightLb'], 200)  # chosen
        self.assertTrue(half_choice['chosen']['weightLb'])
        with self.assertRaises(ValueError):
            height_and_weight(CORE, race_id='human', gender='female')
        with self.assertRaises(ValueError):
            height_and_weight(CORE, race_id='human', gender='male',
                              height_roll=25, weight_multiplier_roll=4)  # 2d10 tops at 20


if __name__ == '__main__':
    unittest.main()
