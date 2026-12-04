import json
import unittest

from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.organize_core import PATH

CORE = json.loads(PATH.read_bytes())
SPELLS = CORE['effects']['spellEffectsBySpellId']


class CallerAdjudicatedSpellRecordTest(unittest.TestCase):
    """Nondetection, dimensional anchor, scrying, grease, and teleport carry
    outcome facts for the caller; they are never sheet numbers."""

    @classmethod
    def setUpClass(cls):
        cls.spells = SPELLS

    def row(self, key):
        row = self.spells[key][0]
        self.assertEqual(row['applicationMode'], 'adjudicate')
        return row

    def test_nondetection_defends_against_divination(self):
        row = self.row('nondetection')
        self.assertEqual(row['casterLevelCheckDcFormula'], '11 + ward caster level')
        self.assertEqual(row['selfOrPossessedItemDcFormula'], '15 + own caster level')
        self.assertIn('crystal-balls', row['blocksDetectionBy'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'perCasterLevel': 1})

    def test_dimensional_anchor_bars_extradimensional_travel(self):
        row = self.row('dimensional-anchor')
        self.assertEqual(row['appliedBy'], 'ranged-touch')
        self.assertEqual(row['savingThrow'], 'none')
        self.assertTrue(row['spellResistance'])
        for form in ('astral-projection', 'blink', 'dimension-door', 'ethereal-jaunt', 'gate',
                     'maze', 'plane-shift', 'shadow-walk', 'teleport'):
            self.assertIn(form, row['barredForms'])
        self.assertEqual(row['preventsUseOf'], ['gate', 'teleportation-circle'])

    def test_scrying_carries_the_save_tables_and_counter_tasks(self):
        row = self.row('scrying')
        self.assertEqual(row['knowledgeSaveModifiers'],
                         dict(none=10, secondhand=5, firsthand=0, familiar=-5))
        self.assertEqual(row['connectionSaveModifiers'],
                         dict(likenessOrPicture=-2, possessionOrGarment=-4, bodyPartEtc=-10))
        self.assertEqual(row['otherPlaneSaveBonus'], 5)
        self.assertEqual((row['sensorSurroundingsFt'], row['sensorFollowSpeedFt']), (10, 150))
        self.assertEqual(row['successfulSaveLockoutHours'], 24)
        self.assertEqual(row['counterTasks'], dict(learnScryerDc=30, returnScryingDc=50,
                                                   breakScrying='opposed-caster-level',
                                                   breakScryingMinimumLevel=21))

    def test_grease_records_surface_and_item_modes(self):
        row = self.row('grease')
        self.assertEqual(row['surface']['halfSpeedBalanceDc'], 10)
        self.assertTrue(row['surface']['saveRepeatedEachRoundInArea'])
        self.assertTrue(row['surface']['balanceFailByFiveOrMoreFalls'])
        self.assertTrue(row['item']['unattendedAlwaysAffected'])
        self.assertEqual(row['item']['wearingGreasedArmorEscapeArtistBonus'], 10)

    def test_teleport_carries_its_arrival_table(self):
        row = self.row('teleport')
        self.assertEqual(row['distanceMilesPerCasterLevel'], 100)
        self.assertFalse(row['interplanarTravel'])
        self.assertEqual(row['willingCreaturesPerThreeCasterLevels'], 1)
        table = row['familiarityTable']
        self.assertEqual(table['veryFamiliar'], dict(onTarget='01-97', offTarget='98-99',
                                                     similarArea='100', mishap='—'))
        self.assertEqual(table['viewedOnce']['mishap'], '97-100')
        self.assertEqual(table['falseDestination'], dict(onTarget='—', offTarget='—',
                                                         similarArea='81-92', mishap='93-100'))
        self.assertEqual((row['falseDestinationRoll'], row['mishapDamageDice'],
                          row['mishapReroll']), ('1d20+80', '1d10', '1d20+80'))

    def test_adjudicated_rows_are_never_sheet_numbers(self):
        from tools.sheet_effects import typed_effects
        for key in ('nondetection', 'dimensional-anchor', 'scrying', 'grease', 'teleport'):
            pairs = [(effect, {}) for effect in self.spells[key]]
            self.assertEqual(list(typed_effects(pairs, self.spells[key][0]['operation'])), [],
                             key)


class MovementSensesAdaptationSpellTest(unittest.TestCase):
    """Spider climb, levitate, true seeing, see invisibility, water breathing,
    and endure elements are typed from SPELLBOOK.txt and reach the sheet."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=14, dex=12, con=12, int=10, wis=10, cha=10)
        cls.skill_ranks = {'climb': 2, 'jump': 2}

    def sheet(self, key):
        rows = [(effect, {}) for effect in SPELLS[key]]
        bare = derive_sheet(self.core, self.history, 'human', self.scores,
                            skill_ranks=self.skill_ranks)
        return bare, derive_sheet(self.core, self.history, 'human', self.scores,
                                  skill_ranks=self.skill_ranks, active_effects=rows)

    def test_spider_climb_grants_climb_speed_and_racial_bonus(self):
        bare, sheet = self.sheet('spider-climb')
        # The climb speed joins the speed block like a natural mode and earns
        # the same +8 racial Climb bonus a natural climb speed grants.
        self.assertEqual(sheet['speedsById'].get('climb'), 20)
        self.assertEqual(sheet['skillTotals']['climb'], bare['skillTotals']['climb'] + 8)
        row = SPELLS['spider-climb'][0]
        self.assertTrue(row['noClimbChecksOnTraversedSurfaces'])
        self.assertTrue(row['upsideDownOk'])
        self.assertTrue(row['handsFreeRequired'])
        self.assertTrue(row['retainsDexBonusToAcWhileClimbing'])
        self.assertTrue(row['noOpponentAttackBonusWhileClimbing'])
        self.assertTrue(row['cannotRunWhileClimbing'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10})

    def test_levitate_records_vertical_rate_and_instability(self):
        _, sheet = self.sheet('levitate')
        self.assertEqual(sheet['speedsById'].get('levitate'), 20)
        row = SPELLS['levitate'][0]
        self.assertTrue(row['verticalOnly'])
        self.assertTrue(row['moveActionPerChange'])
        self.assertTrue(row['horizontalPushAtHalfBaseLandSpeed'])
        self.assertTrue(row['willingTargetOnly'])
        self.assertEqual(row['objectWeightPerCasterLevel'], 100)
        self.assertEqual((row['attackPenaltyFirstAttack'], row['attackPenaltyPerAdditionalAttack'],
                          row['attackPenaltyMax'], row['fullRoundStabilizingResets']),
                         (1, 1, 5, True))
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 1, 'dismissible': True})

    def test_true_seeing_reaches_the_senses_record(self):
        _, sheet = self.sheet('true-seeing')
        self.assertEqual(sheet['senses'].get('trueSeeingFt'), 120)
        row = SPELLS['true-seeing'][0]
        self.assertTrue(row['seesThroughNormalAndMagicalDarkness'])
        self.assertTrue(row['seesInvisibleCreaturesOrObjects'])
        self.assertTrue(row['seesThroughIllusions'])
        self.assertTrue(row['seesIntoEtherealPlane'])
        self.assertFalse(row['seesIntoExtradimensionalSpaces'])

    def test_see_invisibility_reaches_the_senses_record(self):
        _, sheet = self.sheet('see-invisibility')
        self.assertTrue(sheet['senses'].get('seeInvisible'))
        row = SPELLS['see-invisibility'][0]
        self.assertTrue(row['etherealAsTranslucent'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10, 'dismissible': True})

    def test_water_breathing_flows_through_the_adaptation_fold(self):
        _, sheet = self.sheet('water-breathing')
        self.assertTrue(sheet['senses'].get('waterBreathing'))
        row = SPELLS['water-breathing'][0]
        self.assertTrue(row['durationSharedAmongTouched'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'perCasterLevel': 2})

    def test_endure_elements_records_the_comfort_band(self):
        _, sheet = self.sheet('endure-elements')
        row = SPELLS['endure-elements'][0]
        self.assertEqual((row['coldComfortDegreesF'], row['hotComfortDegreesF']), (-50, 140))
        self.assertTrue(row['equipmentProtectedToo'])
        self.assertTrue(row['noFortitudeSavesForEnvironment'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'amount': 24})


if __name__ == '__main__':
    unittest.main()
