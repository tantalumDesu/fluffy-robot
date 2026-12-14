"""Pin the typed experience-award and encounter-level rules.

The tables are the DMG's own printed grids (EXPERIENCE AWARDS.txt /
ENCOUNTER LEVELS.txt, task-authorized intake 2026-12-14, transcribed from
two printings and flagged for DM verification). Every printed cell is pinned:
Table 2-6 with its printed exception rows and unsupported markers, and Table
3-1 with both EL 1 '1/8' cells. Vectors come from the DMG's own worked
examples (p. 37, p. 38) and the campaign's recorded cross-checks.
"""
import unittest
from fractions import Fraction

try:
    from . import experience
    from .experience_rules import parse_cr
except ImportError:
    import experience
    from experience_rules import parse_cr

# Table 2-6: Experience Point Awards (Single Monster), exactly as printed.
# '*' = eight CRs lower than the character's level (use ad hoc awards);
# '**' = eight or more CRs higher (use ad hoc awards).
TABLE_2_6 = {
    '1st\u20133rd': (300, 600, 900, 1350, 1800, 2700, 3600, 5400, 7200, 10800,
             '**', '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    '4th': (300, 600, 800, 1200, 1600, 2400, 3200, 4800, 6400, 9600, 12800,
            '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    '5th': (300, 500, 750, 1000, 1500, 2250, 3000, 4500, 6000, 9000, 12000, 18000,
            '**', '**', '**', '**', '**', '**', '**', '**'),
    '6th': (300, 450, 600, 900, 1200, 1800, 2700, 3600, 5400, 7200, 10800, 14400,
            21600, '**', '**', '**', '**', '**', '**', '**'),
    '7th': (263, 350, 525, 700, 1050, 1400, 2100, 3150, 4200, 6300, 8400, 12600,
            16800, 25200, '**', '**', '**', '**', '**', '**'),
    '8th': (200, 300, 400, 600, 800, 1200, 1600, 2400, 3600, 4800, 7200, 9600,
            14400, 19200, 28800, '**', '**', '**', '**', '**'),
    '9th': ('*', 225, 338, 450, 675, 900, 1350, 1800, 2700, 4050, 5400, 8100,
            10800, 16200, 21600, 32400, '**', '**', '**', '**'),
    '10th': ('*', '*', 250, 375, 500, 750, 1000, 1500, 2000, 3000, 4500, 6000,
             9000, 12000, 18000, 24000, 36000, '**', '**', '**'),
    '11th': ('*', '*', '*', 275, 413, 550, 825, 1100, 1650, 2200, 3300, 4950,
             6600, 9900, 13200, 19800, 26400, 39600, '**', '**'),
    '12th': ('*', '*', '*', '*', 300, 450, 600, 900, 1200, 1800, 2400, 3600,
             5400, 7200, 10800, 14400, 21600, 28800, 43200, '**'),
    '13th': ('*', '*', '*', '*', '*', 325, 488, 650, 975, 1300, 1950, 2600,
             3900, 5850, 7800, 11700, 15600, 23400, 31200, 46800),
    '14th': ('*', '*', '*', '*', '*', '*', 350, 525, 700, 1050, 1400, 2100,
             2800, 4200, 6300, 8400, 12600, 16800, 25200, 33600),
    '15th': ('*', '*', '*', '*', '*', '*', '*', 375, 563, 750, 1125, 1500,
             2250, 3000, 4500, 6750, 9000, 13500, 18000, 27000),
    '16th': ('*', '*', '*', '*', '*', '*', '*', '*', 400, 600, 800, 1200,
             1600, 2400, 3200, 4800, 7200, 9600, 14400, 19200),
    '17th': ('*', '*', '*', '*', '*', '*', '*', '*', '*', 425, 638, 850,
             1275, 1700, 2550, 3400, 5100, 7650, 10200, 15300),
    '18th': ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 450, 675,
             900, 1350, 1800, 2700, 3600, 5400, 8100, 10800),
    '19th': ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 475,
             713, 950, 1425, 1900, 2850, 3800, 5700, 8550),
    '20th': ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*',
             500, 750, 1000, 1500, 2000, 3000, 4000, 6000),
}

# Table 3-1: Encounter Numbers, exactly as printed (including both EL 1
# '1/8' cells and the '19+' cell at EL 20).
TABLE_3_1 = {
    1: ('1, 2', '1/2', '1/3', '1/4', '1/6', '1/8', '1/8', '1/2+1/3'),
    2: ('2, 3', '1', '1/2, 1', '1/2', '1/3', '1/4', '1/6', '1+1/2'),
    3: ('3, 4', '1, 2', '1', '1/2, 1', '1/2', '1/3', '1/4', '2+1'),
    4: ('3, 4, 5', '2', '1, 2', '1', '1/2, 1', '1/2', '1/3', '3+1'),
    5: ('4, 5, 6', '3', '2', '1, 2', '1', '1/2', '1/2', '4+2'),
    6: ('5, 6, 7', '4', '3', '2', '1, 2', '1', '1/2', '5+3'),
    7: ('6, 7, 8', '5', '4', '3', '2', '1', '1/2', '6+4'),
    8: ('7, 8, 9', '6', '5', '4', '3', '2', '1', '7+5'),
    9: ('8, 9, 10', '7', '6', '5', '4', '3', '2', '8+6'),
    10: ('9, 10, 11', '8', '7', '6', '5', '4', '3', '9+7'),
    11: ('10, 11, 12', '9', '8', '7', '6', '5', '4', '10+8'),
    12: ('11, 12, 13', '10', '9', '8', '7', '6', '5', '11+9'),
    13: ('12, 13, 14', '11', '10', '9', '8', '7', '6', '12+10'),
    14: ('13, 14, 15', '12', '11', '10', '9', '8', '7', '13+11'),
    15: ('14, 15, 16', '13', '12', '11', '10', '9', '8', '14+12'),
    16: ('15, 16, 17', '14', '13', '12', '11', '10', '9', '15+13'),
    17: ('16, 17, 18', '15', '14', '13', '12', '11', '10', '16+14'),
    18: ('17, 18, 19', '16', '15', '14', '13', '12', '11', '17+15'),
    19: ('18, 19, 20', '17', '16', '15', '14', '13', '12', '18+16'),
    20: ('19+', '18', '17', '16', '15', '14', '13', '19+17'),
}

COLUMNS = ('1', '2', '3', '4', '5\u20136', '7\u20139', '10\u201312', 'mixedPair')


class TablePins(unittest.TestCase):

    def test_table_2_6_matches_the_printed_grid(self):
        rows = experience.experience_catalog()['table']['rows']
        self.assertEqual([row['characterLevel'] for row in rows], list(TABLE_2_6))
        for row in rows:
            printed = TABLE_2_6[row['characterLevel']]
            for cr, cell in enumerate(printed, 1):
                if cell in ('*', '**'):
                    self.assertIn(str(cr), row['unsupportedCrs'],
                                  f"{row['characterLevel']} CR {cr} should be {cell}")
                else:
                    self.assertEqual(row['awardsByCr'].get(str(cr)), cell,
                                     f"{row['characterLevel']} CR {cr}")

    def test_table_2_6_keeps_the_printed_exception_rows(self):
        # 1st-3rd = chain x 3 with the CR 1 clamp at 300; 4th = the chain-B
        # quirk at CR 3 (800, not 1200); 5th = chain x 5. Never smoothed.
        self.assertEqual(experience.award_for(3, 1), 300)
        self.assertEqual(experience.award_for(3, 2), 600)
        self.assertEqual(experience.award_for(3, 3), 900)
        self.assertEqual(experience.award_for(3, 10), 10800)
        self.assertEqual(experience.award_for(4, 3), 800)
        self.assertEqual(experience.award_for(5, 2), 500)

    def test_table_2_6_general_rows_follow_the_printed_chain(self):
        for level, expected in ((6, (300, 450, 900, 1200, 14400)),):
            for cr, value in zip((1, 2, 4, 5, 12), expected):
                self.assertEqual(experience.award_for(level, cr), value)
        self.assertEqual(experience.award_for(7, 1), 263)  # 37.5 x 7 rounded
        self.assertEqual(experience.award_for(13, 20), 46800)
        self.assertEqual(experience.award_for(20, 13), 500)

    def test_table_3_1_matches_the_printed_grid(self):
        rows = experience.encounter_levels_catalog()['table']['rows']
        self.assertEqual([row['encounterLevel'] for row in rows], list(range(1, 21)))
        for row in rows:
            printed = TABLE_3_1[row['encounterLevel']]
            for column, cell in zip(COLUMNS, printed):
                self.assertEqual(row['creaturesByCount'][column], cell,
                                 f"EL {row['encounterLevel']} column {column}")

    def test_printed_worked_example_party_of_five(self):
        # DMG 37: two CR 2 monsters and a CR 3 monster against a party of
        # 3rd/4th/4th/4th/5th: 420, 400, 400, 400, 350.
        awards = experience.experience_awards([(2, 2), (1, 3)], [3, 4, 4, 4, 5])
        self.assertEqual([entry['xp'] for entry in awards['perCharacter']],
                         [420, 400, 400, 400, 350])

    def test_session_cross_check_story_encounter(self):
        # One CR 10 and two CR 6 monsters against four 7th-level characters:
        # (6300 + 1400 + 1400) / 4 = 2,275 each (9,100 total).
        awards = experience.experience_awards([(1, 10), (2, 6)], [7, 7, 7, 7])
        self.assertEqual([entry['xp'] for entry in awards['perCharacter']], [2275] * 4)

    def test_fractional_cr_rule(self):
        # "Calculate XP as if the creature were CR 1, then divide the result
        # by 2" - and by the denominator generally (three CR 1/3 monsters at
        # 1st-3rd each earn 300 / 3 = 100).
        self.assertEqual(experience.award_for(3, '1/2'), 150)
        self.assertEqual(experience.award_for(3, '1/3'), 100)
        self.assertEqual(experience.award_for(3, Fraction(2, 3)), 200)
        self.assertEqual(experience.award_for(7, '1/2'), 132)  # 263 / 2 = 131.5

    def test_cr_above_20_doubles_per_two_levels(self):
        # Printed note (below the table): CR 21 doubles the CR 19 reward, and
        # so on per two CRs. Where the two-down cell is itself '*' or '**'
        # (e.g. level 7 vs CR 21), the whole chain is ad hoc and raises.
        self.assertEqual(experience.award_for(15, 21), 2 * experience.award_for(15, 19))
        self.assertEqual(experience.award_for(15, 22), 2 * experience.award_for(15, 20))
        self.assertEqual(experience.award_for(15, 23), 4 * experience.award_for(15, 19))
        self.assertRaises(ValueError, experience.award_for, 7, 21)

    def test_unsupported_cells_go_to_ad_hoc(self):
        with self.assertRaises(ValueError):
            experience.award_for(9, 1)   # '*' at 9th level
        with self.assertRaises(ValueError):
            experience.award_for(1, 11)  # '**' past 1st-3rd

    def test_row_bounds_are_the_printed_min_max(self):
        self.assertEqual(experience.row_bounds(3), (300, 10800))
        self.assertEqual(experience.row_bounds(7), (263, 25200))
        self.assertEqual(experience.row_bounds(20), (500, 6000))

    def test_six_step_division_shares(self):
        awards = experience.experience_awards([(2, 1)], [1, 1, 1])
        self.assertEqual([entry['xp'] for entry in awards['perCharacter']], [200, 200, 200])
        self.assertEqual(awards['partySize'], 3)


class EncounterSelectionPins(unittest.TestCase):

    def test_selection_forward_lookup(self):
        # Printed cells overlap in the low range (the table is fuzzy there):
        # every band whose cell lists the CR is a printed option.
        self.assertEqual(experience.creature_count_options(2, 1), [(2, 2), (3, 3)])
        self.assertEqual(experience.creature_count_options(11, 5), [(7, 9)])
        self.assertEqual(experience.creature_count_options(11, 7), [(4, 4)])
        self.assertEqual(experience.creature_count_options(12, 5), [(10, 12)])
        self.assertEqual(experience.creature_count_options(11, 4), [(10, 12)])
        self.assertEqual(experience.creature_count_options(10, 4), [(7, 9)])
        self.assertEqual(experience.creature_count_options(6, 2), [(4, 4), (5, 6)])

    def test_group_reverse_lookup(self):
        self.assertEqual(experience.encounter_levels_for_group(2, '1/2'), [1])
        self.assertEqual(experience.encounter_levels_for_group(4, '1/2'), [2, 3])
        self.assertEqual(experience.encounter_levels_for_group(2, 1), [2, 3])
        self.assertEqual(experience.encounter_levels_for_group(2, 2), [3, 4])
        self.assertEqual(experience.encounter_levels_for_group(6, 3), [8])
        self.assertEqual(experience.encounter_levels_for_group(6, 5), [10])
        self.assertEqual(experience.encounter_levels_for_group(8, 4), [10])
        self.assertEqual(experience.encounter_levels_for_group(8, 5), [11])
        self.assertEqual(experience.encounter_levels_for_group(12, 5), [12])
        self.assertEqual(experience.encounter_levels_for_group(2, 7), [9])
        self.assertEqual(experience.encounter_levels_for_group(4, 7), [11])
        self.assertEqual(experience.encounter_levels_for_group(8, 7), [13])

    def test_overlapping_printed_cells_return_every_match(self):
        # Three CR 1 monsters are listed at EL 2, EL 3, and EL 4; the printed
        # table overlaps there and the lookup does not smooth it away. The
        # DMG's own ad hoc text picks the top of each overlap (four orcs "EL 3",
        # eight orcs "EL 5") without explaining why.
        self.assertEqual(experience.encounter_levels_for_group(3, 1), [2, 3, 4])
        self.assertEqual(experience.encounter_levels_for_group(1, 5), [5])

    def test_doubling_rule(self):
        self.assertEqual(experience.encounter_level_by_doubling(2, 9), 11)  # frost giants
        self.assertEqual(experience.encounter_level_by_doubling(4, 9), 13)
        self.assertEqual(experience.encounter_level_by_doubling(8, 9), 15)
        self.assertIsNone(experience.encounter_level_by_doubling(2, 1))  # CR 1 caveat
        self.assertIsNone(experience.encounter_level_by_doubling(3, 5))  # not a doubling

    def test_mixed_pair_rule(self):
        self.assertEqual(experience.mixed_pair_for_el(8), (7, 5))   # aboleth + mind flayer
        self.assertEqual(experience.mixed_pair_for_el(1), (Fraction(1, 2), Fraction(1, 3)))
        self.assertEqual(experience.el_for_mixed_pair(7, 5), 8)
        self.assertEqual(experience.el_for_mixed_pair('7', '5'), 8)
        self.assertIsNone(experience.el_for_mixed_pair(7, 6))


class DifficultyPins(unittest.TestCase):

    def test_difficulty_bands(self):
        self.assertEqual(experience.encounter_difficulty(9, 10), 'easy')
        self.assertEqual(experience.encounter_difficulty(5, 5), 'challenging')
        self.assertEqual(experience.encounter_difficulty(6, 5), 'very-difficult')
        self.assertEqual(experience.encounter_difficulty(9, 5), 'very-difficult')
        self.assertEqual(experience.encounter_difficulty(10, 5), 'overpowering')

    def test_trick_encounters_are_not_derivable(self):
        # 'easy-if-handled-properly' shares the easy band but is a DM
        # judgment call; arithmetic only ever returns the plain band.
        for el, level in ((9, 10), (3, 10)):
            self.assertNotEqual(experience.encounter_difficulty(el, level),
                                'easy-if-handled-properly')

    def test_difficulty_mix_is_the_printed_table(self):
        mix = experience.difficulty_mix()
        self.assertEqual([(row['encounterDifficulty'], row['percentOfTotal'],
                           row['elRelativeToPartyLevel'])
                          for row in mix['rows']],
                         [('Easy', 10, 'EL lower than party level'),
                          ('Easy if handled properly', 20, 'Special (see below)'),
                          ('Challenging', 50, 'EL equals that of party'),
                          ('Very difficult', 15, 'EL 1\u20134 higher than party level'),
                          ('Overpowering', 5, 'EL 5+ higher than party level')])
        self.assertEqual([description['id'] for description in mix['descriptions']],
                         ['easy', 'easy-if-handled-properly', 'challenging',
                          'very-difficult', 'overpowering'])
        self.assertEqual(sorted(mix['elBandsRelativeToPartyLevel']),
                         ['challenging', 'easy', 'overpowering', 'very-difficult'])


class RuleDataPins(unittest.TestCase):

    def test_procedure_and_rules_are_typed_with_sources(self):
        catalog = experience.experience_catalog()
        self.assertEqual([step['step'] for step in catalog['procedure']], list(range(1, 7)))
        self.assertEqual(catalog['workedExample']['xpPerCharacterByLevel'],
                         {'3': 420, '4': 400, '5': 350})
        self.assertEqual(catalog['designNote']['encountersPerLevel'], 13.33)
        self.assertEqual(catalog['storyAwards']['roleplaying']
                         ['capPerCharacterLevelPerAdventure'], 50)
        self.assertEqual(catalog['modifyingAwards']['rows'][0]['elAdjustmentValue'], -2)
        self.assertEqual(catalog['modifyingAwards']['rows'][3]['xpAwardAdjustment'], 'XP x 2')
        for step in catalog['procedure']:
            self.assertEqual(step['source']['file'], 'EXPERIENCE AWARDS.txt')

    def test_combination_rules_are_typed(self):
        rules = experience.encounter_levels_catalog()['combinationRules']
        self.assertEqual(rules['doublingProgression']['crDropPerDoubling'], 2)
        self.assertTrue(rules['doublingProgression']['notForCrOneOrLower'])
        self.assertEqual(rules['mixedPair']['crOffsetsFromEl'], [1, 3])
        self.assertEqual(rules['dozenLimit']['maxCount'], 12)
        self.assertEqual(experience.encounter_levels_catalog()['whatsChallenging']
                         ['encountersPerRestAtPartyLevel'], 4)

    def test_trap_rules_are_typed(self):
        traps = experience.experience_catalog()['trapChallengeRatings']
        self.assertEqual(traps['damagePerCrStep'], '2d6')
        self.assertEqual(traps['magicTrapBaseCr'], 1)
        self.assertEqual(traps['maxCr'], 10)
        self.assertEqual(traps['neverEncounteredXp'], 0)

    def test_parse_cr_labels(self):
        self.assertEqual(parse_cr('1/2'), Fraction(1, 2))
        self.assertEqual(parse_cr('7'), 7)
        self.assertEqual(parse_cr('19+'), (19, True))


if __name__ == '__main__':
    unittest.main()


# --- Epic Level Handbook Tables 3-8 and 3-9 (EPIC ENCOUNTERS.txt / EPIC
# EXPERIENCE AWARDS.txt; hand-copied pins pending DM verification 2026-12-14).

EPIC_TABLE_3_9 = {
    21: (525, 788, 1050, 1575, 2100, 3150, 4200, 6300, 8400, 12600, 16800, 25200, 33600, 50400, 67200, '**', '**', '**', '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    22: ('*', 550, 825, 1100, 1650, 2200, 3300, 4400, 6600, 8800, 13200, 17600, 26400, 35200, 52800, 70400, '**', '**', '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    23: ('*', '*', 575, 863, 1150, 1725, 2300, 3450, 4600, 6900, 9200, 13800, 18400, 27600, 36800, 55200, 73600, '**', '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    24: ('*', '*', '*', 600, 900, 1200, 1800, 2400, 3600, 4800, 7200, 9600, 14400, 19200, 28800, 38400, 57600, 76800, '**', '**', '**', '**', '**', '**', '**', '**', '**'),
    25: ('*', '*', '*', '*', 625, 938, 1250, 1875, 2500, 3750, 5000, 7500, 10000, 15000, 20000, 30000, 40000, 60000, 80000, '**', '**', '**', '**', '**', '**', '**', '**'),
    26: ('*', '*', '*', '*', '*', 650, 975, 1300, 1950, 2600, 3900, 5200, 7800, 10400, 15600, 20800, 31200, 41600, 62400, 83200, '**', '**', '**', '**', '**', '**', '**'),
    27: ('*', '*', '*', '*', '*', '*', 675, 1013, 1350, 2025, 2700, 4050, 5400, 8100, 10800, 16200, 21600, 32400, 43200, 64800, 86400, '**', '**', '**', '**', '**', '**'),
    28: ('*', '*', '*', '*', '*', '*', '*', 700, 1050, 1400, 2100, 2800, 4200, 5600, 8400, 11200, 16800, 22400, 33600, 44800, 67200, 89600, '**', '**', '**', '**', '**'),
    29: ('*', '*', '*', '*', '*', '*', '*', '*', 725, 1088, 1450, 2175, 2900, 4350, 5800, 8700, 11600, 17400, 23200, 34800, 46400, 69600, 92800, '**', '**', '**', '**'),
    30: ('*', '*', '*', '*', '*', '*', '*', '*', '*', 750, 1125, 1500, 2250, 3000, 4500, 6000, 9000, 12000, 18000, 24000, 36000, 48000, 72000, 96000, '**', '**', '**'),
    31: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 775, 1163, 1550, 2325, 3100, 4650, 6200, 9300, 12400, 18600, 24800, 37200, 49600, 74400, 99200, '**', '**'),
    32: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 800, 1200, 1600, 2400, 3200, 4800, 6400, 9600, 12800, 19200, 25600, 38400, 51200, 76800, 102400, '**'),
    33: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 825, 1238, 1650, 2475, 3300, 4950, 6600, 9900, 13200, 19800, 26400, 39600, 52800, 79200, 105600),
    34: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 850, 1275, 1700, 2550, 3400, 5100, 6800, 10200, 13600, 20400, 27200, 40800, 54400, 81600),
    35: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 875, 1313, 1750, 2625, 3500, 5250, 7000, 10500, 14000, 21000, 28000, 42000, 56000),
    36: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 900, 1350, 1800, 2700, 3600, 5400, 7200, 10800, 14400, 21600, 28800, 43200),
    37: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 925, 1388, 1850, 2775, 3700, 5500, 7400, 11100, 14800, 22200, 29600),
    38: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 950, 1425, 1900, 2850, 3800, 5700, 7600, 11400, 15200, 22800),
    39: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 975, 1463, 1950, 2925, 3900, 5850, 7800, 11700, 15600),
    40: ('*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', '*', 1000, 1500, 2000, 3000, 4000, 6000, 8000, 12000),
}

EPIC_TABLE_3_8 = (
    ('21st', '20, 21, 22', '19', '18', '17', '16', '15', '14', '19', '20 + 18'),
    ('22nd', '21, 22, 23', '20', '19', '18', '17', '16', '15', '20', '21 + 19'),
    ('23rd', '22, 23, 24', '21', '20', '19', '18', '17', '16', '21', '22 + 20'),
    ('24th', '23, 24, 25', '22', '21', '20', '19', '18', '17', '22', '23 + 21'),
    ('25th', '24, 25, 26', '23', '22', '21', '20', '19', '18', '23', '24 + 22'),
    ('26th', '25, 26, 27', '24', '23', '22', '21', '20', '19', '24', '25 + 23'),
    ('27th', '26, 27, 28', '25', '24', '23', '22', '21', '20', '25', '26 + 24'),
    ('28th', '27, 28, 29', '26', '25', '24', '23', '22', '21', '26', '27 + 25'),
    ('29th', '28, 29, 30', '27', '26', '25', '24', '23', '22', '27', '28 + 26'),
    ('30th', '29, 30, 31', '28', '27', '26', '25', '24', '23', '28', '29 + 27'),
    ('40th', '39, 40, 41', '38', '37', '36', '35', '34', '33', '38', '39 + 37'),
    ('Any', 'EL\u20131, EL, EL+1', 'EL\u20132', 'EL\u20133', 'EL\u20134', 'EL\u20135',
           'EL\u20136', 'EL\u20137', 'EL\u20132', 'EL\u20131 + EL\u20133'),
)


class EpicAwardTablePins(unittest.TestCase):
    """ELH Table 3-9 (party levels 21st-40th x CR 14-40) and its formulas."""

    def test_epic_table_3_9_matches_the_printed_grid(self):
        for level, cells in EPIC_TABLE_3_9.items():
            for cr, cell in zip(range(14, 41), cells):
                if cell in ('*', '**'):
                    with self.assertRaises(ValueError):
                        experience.award_for(level, cr)
                else:
                    self.assertEqual(experience.award_for(level, cr), cell)

    def test_half_up_rounding_cells_are_as_printed(self):
        # The x37.5 column rounds half up exactly as the DMG grid does.
        for level, cr, expected in ((23, 17, 863), (25, 19, 938), (27, 21, 1013),
                                    (29, 23, 1088), (31, 25, 1163), (33, 27, 1238),
                                    (37, 31, 1388), (39, 33, 1463)):
            self.assertEqual(experience.award_for(level, cr), expected)

    def test_printed_formula_examples(self):
        # The four worked values printed with the formulas (ELH 121).
        self.assertEqual(experience.award_for(42, 42), 12600)   # 42 x 300
        self.assertEqual(experience.award_for(41, 42), 16400)   # 41 x 400
        self.assertEqual(experience.award_for(43, 42), 8600)    # 43 x 200
        self.assertEqual(experience.award_for(40, 42), 24000)   # 40 x 300 x 2
        self.assertEqual(experience.award_for(44, 42), 6600)    # 44 x 300 x 1/2

    def test_formula_reproduces_the_printed_grid(self):
        # Printed consistency: the formulas and the grid agree everywhere
        # both cover (the grid is the formula precomputed, half up) except at
        # one printed cell: 37th x CR 35 reads 5,500 where the formula gives
        # 5,550 (both scans agree on the print; flagged in pending-rules.md
        # for the DM to adjudicate, typed as printed until then).
        formula = experience.epic_experience_catalog()['formula']
        printed_deviations = {(37, 35): 5500}
        for level, cells in EPIC_TABLE_3_9.items():
            for cr, cell in zip(range(14, 41), cells):
                if cell in ('*', '**'):
                    continue
                calculated = experience.rules.epic_award_formula(formula, level, cr)
                if (level, cr) in printed_deviations:
                    self.assertEqual(cell, printed_deviations[(level, cr)])
                    self.assertNotEqual(calculated, cell)
                else:
                    self.assertEqual(calculated, cell)

    def test_eight_cr_spread_is_ad_hoc_everywhere(self):
        # '*' and '**' policy carries past the grid: the notes send eight or
        # more CRs below/above the party level to ad hoc awards.
        self.assertRaises(ValueError, experience.award_for, 22, 14)
        self.assertRaises(ValueError, experience.award_for, 21, 29)
        self.assertRaises(ValueError, experience.award_for, 45, 53)
        self.assertRaises(ValueError, experience.award_for, 50, 42)

    def test_epic_party_division_six_step(self):
        result = experience.experience_awards([(2, 30)], [30, 30])
        self.assertEqual(result['partySize'], 2)
        self.assertEqual([entry['xp'] for entry in result['perCharacter']], [9000, 9000])


class EpicEncounterTablePins(unittest.TestCase):
    """ELH Table 3-8 (printed rows 21st-30th and 40th, plus the 'Any' row)."""

    def test_epic_table_3_8_is_typed_as_printed(self):
        rows = experience.epic_encounter_numbers_catalog()['table']['rows']
        self.assertEqual(len(rows), 12)
        columns = ('1', '2', '3', '4', '5\u20136', '7\u20139', '10\u201312',
                   'pair', 'mixedPair')
        for row, printed in zip(rows, EPIC_TABLE_3_8):
            self.assertEqual(row['creaturesByCount'],
                             dict(zip(columns, printed[1:])))

    def test_epic_selection_forward_lookup(self):
        self.assertEqual(experience.creature_count_options(21, 20), [(1, 1)])
        self.assertEqual(experience.creature_count_options(21, 22), [(1, 1)])
        self.assertEqual(experience.creature_count_options(21, 19), [(2, 2)])
        self.assertEqual(experience.creature_count_options(21, 18), [(3, 3)])
        self.assertEqual(experience.creature_count_options(21, 14), [(10, 12)])
        self.assertEqual(experience.creature_count_options(30, 25), [(5, 6)])
        self.assertEqual(experience.creature_count_options(31, 25), [(7, 9)])
        self.assertEqual(experience.creature_count_options(40, 33), [(10, 12)])
        # Level 35 has no printed row: the printed 'Any' row decides.
        self.assertEqual(experience.creature_count_options(35, 32), [(3, 3)])
        self.assertEqual(experience.creature_count_options(45, 40), [(5, 6)])

    def test_epic_group_reverse_lookup(self):
        self.assertEqual(experience.encounter_levels_for_group(1, 25), [25])
        self.assertEqual(experience.encounter_levels_for_group(2, 25), [27])
        self.assertEqual(experience.encounter_levels_for_group(3, 25), [28])
        self.assertEqual(experience.encounter_levels_for_group(4, 25), [29])
        self.assertEqual(experience.encounter_levels_for_group(5, 25), [30])
        self.assertEqual(experience.encounter_levels_for_group(6, 25), [30])
        self.assertEqual(experience.encounter_levels_for_group(8, 25), [31])
        self.assertEqual(experience.encounter_levels_for_group(12, 25), [32])
        # Beyond the printed rows the 'Any' row still decides.
        self.assertEqual(experience.encounter_levels_for_group(2, 45), [47])

    def test_epic_mixed_pairs(self):
        self.assertEqual(experience.mixed_pair_for_el(21), (20, 18))
        self.assertEqual(experience.mixed_pair_for_el(40), (39, 37))
        self.assertEqual(experience.mixed_pair_for_el(35), (34, 32))
        self.assertEqual(experience.el_for_mixed_pair(20, 18), 21)
        self.assertEqual(experience.el_for_mixed_pair(34, 32), 35)

    def test_any_row_instantiation_is_the_printed_rule(self):
        any_row = experience.epic_encounter_numbers_catalog()['table']['rows'][-1]
        row = experience.rules.instantiate_epic_row(any_row, 35)
        self.assertEqual(row['creaturesByCount']['1'], '34, 35, 36')
        self.assertEqual(row['creaturesByCount']['7\u20139'], '29')
        self.assertEqual(row['creaturesByCount']['mixedPair'], '34 + 32')

    def test_dozen_cap_and_doubling_still_apply(self):
        self.assertEqual(experience.encounter_levels_for_group(13, 30), [])
        self.assertEqual(experience.encounter_level_by_doubling(2, 29), 31)
        self.assertIsNone(experience.encounter_level_by_doubling(3, 29))

