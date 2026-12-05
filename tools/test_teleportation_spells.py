"""The Conjuration (Teleportation) family closes — and with it the school.

Ten spells typed against SPELLBOOK.txt prose. The teleport row's d%
familiarity table and party rules were extracted into shared helpers the
tiers now reuse: greater teleport drops the range limit and the off-target
chance (an unseen destination needs a reliable description; insufficient or
misleading information deposits you back where you started), teleport object
moves an attended-or-unattended object with the Ethereal-Plane retrieval
option, and dimension door trades the table for an exact arrival with a
three-step shunt ladder when the spot is occupied. The fixtures and
banishments are their own operations: teleportation circle (the trap rules
and permanency), plane shift (8 willing hand-linkers, 5d%-mile arrival
scatter), refuge (the broken-item escape token), transport via plants and
tree stride (the druids' plant network), word of recall (the prepared
sanctuary), and maze (the DC 20 Intelligence escape). With this slice every
Conjuration spell is typed except the three Summoning stays whose reasons
CANON-AUDIT.md records — the school is closed. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class SharedMachineryTest(unittest.TestCase):
    """The d% table and the party rules live in helpers the family shares."""

    def test_the_teleport_row_uses_the_shared_table_and_rules(self):
        row = EFFECTS['teleport'][0]
        self.assertEqual(row['operation'], 'teleport-travel')
        table = row['familiarityTable']
        self.assertEqual(len(table), 5)
        self.assertEqual(table['veryFamiliar'],
                         dict(onTarget='01-97', offTarget='98-99', similarArea='100',
                              mishap='\u2014'))
        self.assertEqual(table['viewedOnce']['mishap'], '97-100')
        self.assertEqual(table['falseDestination']['similarArea'], '81-92')
        for field in ('carriedObjectsLimit', 'willingCreaturesPerThreeCasterLevels',
                      'largeCountsAsTwoMedium', 'hugeCountsAsTwoLarge',
                      'contactRequired'):
            self.assertIn(field, row, field)

    def test_the_party_rules_are_identical_across_the_family(self):
        fields = ('carriedObjectsLimit', 'willingCreaturesPerThreeCasterLevels',
                  'largeCountsAsTwoMedium', 'hugeCountsAsTwoLarge',
                  'contactRequired')
        rows = [EFFECTS[sid][0] for sid in
                ('teleport', 'teleport-greater', 'dimension-door',
                 'transport-via-plants', 'word-of-recall')]
        extracted = [{field: row[field] for field in fields} for row in rows]
        self.assertEqual(len(set(str(r) for r in extracted)), 1)


class TeleportTiersTest(unittest.TestCase):
    """Greater teleport and teleport object override the base machinery."""

    def test_teleport_greater(self):
        row = EFFECTS['teleport-greater'][0]
        self.assertTrue(row['noRangeLimit'])
        self.assertTrue(row['noOffTargetArrival'])
        self.assertFalse(row['interplanarTravel'])
        self.assertIn('reliable description', row['unseenDestination'])
        self.assertIn('reappear in your original location',
                      row['insufficientOrMisleadingInformation'])
        self.assertEqual(len(row['familiarityTable']), 5)
        self.assertIsNone(row['duration'])

    def test_teleport_object(self):
        row = EFFECTS['teleport-object'][0]
        self.assertTrue(row['teleportsAnObjectNotYou']
                        ['creaturesAndMagicalForcesCannotBeTeleported'])
        self.assertEqual(row['distanceMilesPerCasterLevel'], 100)
        self.assertEqual(len(row['familiarityTable']), 5)
        self.assertEqual(row['falseDestinationRoll'], '1d20+80')
        ethereal = row['etherealOption']
        self.assertTrue(ethereal['originStaysFaintlyMagicalUntilRetrieved'])
        self.assertTrue(ethereal['targetedDispelMagicBringsTheItemBack'])
        self.assertIsNone(row['duration'])

    def test_dimension_door(self):
        row = EFFECTS['dimension-door'][0]
        self.assertTrue(row['anySpotWithinRange'])
        self.assertTrue(row['alwaysArrivesExactlyWhereDesired'])
        self.assertTrue(row['arrivalByVisualizationOrStatedDirection'])
        self.assertTrue(row['noOtherActionsUntilYourNextTurn'])
        ladder = row['occupiedArrivalLadder']
        self.assertEqual(len(ladder), 3)
        self.assertIn('1d6', ladder[0]['damage'])
        self.assertIn('within 100 feet', ladder[0]['shunt'])
        self.assertIn('2d6', ladder[1]['damage'])
        self.assertIn('within 1,000 feet', ladder[1]['shunt'])
        self.assertIn('4d6', ladder[2]['damage'])
        self.assertIn('simply fails', ladder[2]['shunt'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class FixturesAndBanishmentsTest(unittest.TestCase):
    """The circle, the plane door, the escape token, the maze."""

    def test_teleportation_circle(self):
        row = EFFECTS['teleportation-circle'][0]
        self.assertEqual(row['operation'], 'teleportation-circle')
        self.assertEqual((row['radiusFt'], row['teleportsAs']), (5, 'greater teleport'))
        self.assertTrue(row['anyCreatureStandingOnItIsTeleported'])
        self.assertTrue(row['destinationFixedOnceDesignated'])
        self.assertTrue(row['fails']['intoASolidObject'])
        self.assertTrue(row['fails']['toAnotherPlane'])
        self.assertIn('34 for teleportation circle', row['trap']['dc'])
        self.assertTrue(row['trap']['rogueOnlySearchAndDisableDevice'])
        self.assertEqual(row['permanency']['disabledPermanentInactiveForMinutes'], 10)
        self.assertIn('1,000 gp', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10,
                                               dismissible=True))

    def test_plane_shift(self):
        row = EFFECTS['plane-shift'][0]
        self.assertEqual(row['operation'], 'plane-shift')
        self.assertTrue(row['upToEightWillingCreaturesJoiningHands'])
        self.assertIn('5d%', row['arrivalPrecision'])
        self.assertIn('5 to 500 miles', row['arrivalPrecision'])
        self.assertIn('other means if they are to travel back',
                      row['instantaneousThenEnds'])
        self.assertIn('forked metal rod', row['focus'])
        self.assertEqual((row['saveType'], row['saveMode'], row['spellResistance']),
                         ('will', 'negates', True))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_refuge(self):
        row = EFFECTS['refuge'][0]
        self.assertEqual(row['operation'], 'refuge')
        self.assertIn('1,500 gp', row['item'])
        self.assertTrue(row['givenWillinglyWithACommandWord'])
        discharge = row['discharge']
        self.assertIn('rending or breaking the item', discharge['action'])
        self.assertIn('maximum heavy load', discharge['effect'])
        self.assertIn('familiar', discharge['noOtherCreaturesAffected'])
        altered = row['alteredCasting']
        self.assertEqual(altered['youAreTransportedToWithinFtOfThePossessor'], 10)
        self.assertTrue(altered['onceAlteredYouHaveNoChoiceWhetherToBeTransported'])
        self.assertEqual(row['duration'], dict(kind='permanent'))

    def test_maze(self):
        row = EFFECTS['maze'][0]
        self.assertEqual(row['operation'], 'maze')
        self.assertIn('labyrinth of force planes', row['banishesTheSubjectInto'])
        self.assertEqual(row['escape'],
                         dict(checkDc=20, ability='intelligence',
                              eachRoundOnItsTurn=True, action='full-round'))
        self.assertEqual(row['mazeDisappearsAfterMinutes'], 10)
        reappears = row['reappearsWhereItHadBeen']
        self.assertTrue(reappears['nearestOpenSpaceIfFilled'])
        self.assertTrue(reappears['teleportAndDimensionDoorDoNotHelp'])
        self.assertTrue(reappears['planeShiftAllowsExitToTheDesignatedPlane'])
        self.assertTrue(row['minotaursAreNotAffected'])
        self.assertTrue(row['spellResistance'])
        self.assertIsNone(row['duration'])


class PlantNetworkTest(unittest.TestCase):
    """The druids' plant travel pair."""

    def test_transport_via_plants(self):
        row = EFFECTS['transport-via-plants'][0]
        self.assertEqual(row['operation'], 'transport-via-plants')
        self.assertTrue(row['entryPlant']['mustBeAlive'])
        destination = row['destinationPlant']
        self.assertTrue(destination['sameKind'])
        self.assertTrue(destination['needNotBeFamiliar'])
        self.assertIn('as close as possible',
                      destination['ifUncertainDesignateDirectionAndDistance'])
        self.assertIn('ejected from the entry plant', destination['notLiving'])
        self.assertTrue(row['passesAnyDistanceInASingleRound'])
        self.assertTrue(row['cannotTravelThroughPlantCreatures'])
        self.assertIn('slays you and any creatures you brought along',
                      row['destructionOfAnOccupiedPlant'])
        self.assertEqual(row['duration'], dict(unit='round', amount=1))

    def test_tree_stride(self):
        row = EFFECTS['tree-stride'][0]
        self.assertEqual(row['operation'], 'tree-stride')
        trees = row['trees']
        self.assertTrue(trees['sameKind'])
        self.assertTrue(trees['mustBeLiving'])
        self.assertTrue(trees['girthAtLeastEqualYours'])
        self.assertEqual([(step['kind'], step['rangeFt'])
                          for step in row['transportRangeTable']],
                         [('oak, ash, yew', 3000), ('elm, linden', 2000),
                          ('other deciduous', 1500), ('any coniferous', 1000),
                          ('all other trees', 500)])
        self.assertIn('one per caster level', row['maxEntries'])
        self.assertTrue(row['eachTransportIsAFullRoundAction'])
        self.assertIn('slain if you do not exit',
                      row['treeChoppedDownOrBurned'])
        self.assertIn('unstated in the source', row['sourceNote'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1))

    def test_word_of_recall(self):
        row = EFFECTS['word-of-recall'][0]
        self.assertEqual(row['operation'], 'teleport-travel')
        sanctuary = row['sanctuary']
        self.assertTrue(sanctuary['designatedWhenTheSpellIsPrepared'])
        self.assertTrue(sanctuary['mustBeAVeryFamiliarPlace'])
        self.assertEqual(sanctuary['arrivalAreaNoLargerThanFt'], '10 by 10')
        self.assertTrue(row['anyDistanceWithinAPlaneButNotBetweenPlanes'])
        self.assertTrue(row['exceedingTheLimitsCausesTheSpellToFail'])
        self.assertTrue(row['unwillingCreaturesCantBeTeleported'])
        self.assertTrue(row['aCreaturesWillSaveOrSpellResistancePreventsItsPossessionsBeingTeleported'])
        self.assertTrue(row['unattendedNonmagicalObjectsReceiveNoSavingThrow'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class ConjurationSchoolClosedTest(unittest.TestCase):
    """The whole school is typed except the three deliberate stays."""

    def test_only_the_three_summoning_stays_remain(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Conjuration' in s['schoolFull'])
        self.assertEqual(untyped,
                         ['drawmijs-instant-summons', 'leomunds-secret-chest',
                          'trap-the-soul'])

    def test_the_teleportation_family_is_fully_typed(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Teleportation' in s['schoolFull'])
        self.assertEqual(untyped, [])


if __name__ == '__main__':
    unittest.main()
