"""The Conjuration (Creation) school closes: the fog family, the area
hazards, the acid pair, the object creations, the wall trio, the refuges
and guards, and the two-version fire seeds.

Twenty-four spells typed against SPELLBOOK.txt prose. The fog family shares
the `fog-area` operation (a 20-foot-radius, 20-foot-high bank; solid fog
thickens it into a movement barrier, acid fog adds round-by-round acid);
cloudkill and incendiary cloud stage their rounds; sleet storm, web, and
Evard's black tentacles attack movement and grapple; acid splash and Melf's
acid arrow are the engine's first `damage-delivery` rows (ranged touch);
the object creations ride `create-object` (major creation carries the
per-material duration table); the wall trio carries hit points, hardness,
and break DCs; secure shelter, the faithful hound, the mansion, phase door,
sepia snake sigil, and fire seeds are their own operations. With this
slice, every Conjuration (Creation) spell is typed; the school's remaining
untyped conjurations are the Healing family, the Teleportation family, and
the three deliberately-untyped Summoning spells with recorded reasons.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
SPELLS = {s['id']: s for s in CORE['magic']['spells']}


class FogFamilyTest(unittest.TestCase):
    """The five fog/cloud spells and their shared and diverging rules."""

    def test_the_shared_bank_geometry(self):
        for sid in ('fog-cloud', 'solid-fog', 'acid-fog', 'cloudkill',
                    'incendiary-cloud'):
            row = EFFECTS[sid][0]
            self.assertEqual((row['radiusFt'], row['heightFt']), (20, 20), sid)

    def test_fog_cloud(self):
        row = EFFECTS['fog-cloud'][0]
        self.assertEqual(row['operation'], 'fog-area')
        self.assertEqual(row['obscuresAllSightIncludingDarkvisionBeyondFt'], 5)
        self.assertEqual(row['concealmentAt5Ft'], '20% miss chance')
        self.assertIn('50% miss chance', row['concealmentBeyond5Ft'])
        self.assertEqual(row['windDispersal']['moderateDispersesInRounds'], 4)
        self.assertEqual(row['windDispersal']['strongDispersesInRounds'], 1)
        self.assertTrue(row['doesNotFunctionUnderwater'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10))

    def test_solid_fog_thickens_the_bank_into_a_barrier(self):
        row = EFFECTS['solid-fog'][0]
        self.assertEqual(row['movement'],
                         dict(speedFt=5, regardlessOfNormalSpeed=True,
                              noFiveFootStep=True))
        self.assertEqual(row['meleeAttackAndDamagePenalty'], -2)
        self.assertEqual(row['preventsRangedWeaponAttacksExcept'],
                         'magic rays and the like')
        self.assertTrue(row['falling']['slowed'])
        self.assertEqual(row['falling']['each10FtOfVaporReducesFallingDamageBy'], '1d6')
        self.assertEqual(row['windDispersal']['severeDispersesInRounds'], 1)
        self.assertEqual(row['permanency']['permanentDispersedByWindReformsInMinutes'], 10)
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1))

    def test_acid_fog_adds_round_damage_to_the_solid_fog_barrier(self):
        row = EFFECTS['acid-fog'][0]
        self.assertEqual(row['damagePerRound'],
                         dict(dice='2d6', energy='acid', onYourTurnEachRound=True,
                              toEachCreatureAndObjectWithin=True))
        self.assertEqual(row['movement']['speedFt'], 5)
        self.assertEqual(row['meleeAttackAndDamagePenalty'], -2)
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_cloudkill_stages_its_poison_by_hit_dice(self):
        row = EFFECTS['cloudkill'][0]
        self.assertEqual(row['operation'], 'cloudkill')
        bands = row['hitDiceBands']
        self.assertEqual(bands[0]['maxHitDice'], 3)
        self.assertIn('automatically killed (no save)', bands[0]['outcome'])
        self.assertEqual((bands[1]['minHitDice'], bands[1]['maxHitDice']), (4, 6))
        self.assertIn('slain unless', bands[1]['outcome'])
        self.assertEqual(bands[2]['minHitDice'], 6)
        self.assertIn('halves this damage', bands[2]['outcome'])
        self.assertTrue(row['holdingBreathDoesntHelp'])
        self.assertTrue(row['creaturesImmuneToPoisonAreUnaffected'])
        self.assertEqual(row['movesAwayFromYouFtPerRound'], 10)
        self.assertTrue(row['rollsAlongTheGroundSurface'])
        self.assertTrue(row['cannotPenetrateLiquids'])
        self.assertTrue(row['cannotBeCastUnderwater'])

    def test_incendiary_cloud(self):
        row = EFFECTS['incendiary-cloud'][0]
        self.assertEqual(row['operation'], 'incendiary-cloud')
        self.assertEqual(row['damagePerRound'],
                         dict(dice='4d6', energy='fire', onYourTurnEachRound=True,
                              reflexHalfEachRound=True))
        self.assertEqual(row['movesAwayFromYouFtPerRound'], 10)
        self.assertEqual(row['concentratingMovesTheCloudFtPerRound'], 60)
        self.assertTrue(row['beyondMaximumRangeDissipatesHarmlesslyReducingTheSpread'])
        self.assertTrue(row['cannotBeCastUnderwater'])


class AreaHazardTest(unittest.TestCase):
    """Sleet storm, web, and Evard's black tentacles."""

    def test_sleet_storm(self):
        row = EFFECTS['sleet-storm'][0]
        self.assertEqual(row['operation'], 'sleet-storm')
        self.assertEqual((row['cylinderRadiusFt'], row['cylinderHeightFt']),
                         (40, 20))
        self.assertTrue(row['blocksAllSightEvenDarkvision'])
        self.assertEqual(row['icyGround']['walkAtHalfSpeedWithBalanceDc'], 10)
        self.assertEqual(row['icyGround']['failure'], 'can\u2019t move that round')
        self.assertIn('falls', row['icyGround']['failureBy5OrMore'])
        self.assertTrue(row['extinguishesTorchesAndSmallFires'])

    def test_web(self):
        row = EFFECTS['web'][0]
        self.assertEqual(row['operation'], 'web-area')
        self.assertTrue(row['anchoredToTwoSolidDiametricallyOpposedPointsOrCollapses'])
        self.assertTrue(row['attackingACreatureInAWebDoesntEntangleYou'])
        save = row['initialSave']
        self.assertEqual(save['type'], 'reflex')
        self.assertIn('not prevented from moving', save['success'])
        self.assertEqual(save['failure']['breakLoose']['strengthDc'], 20)
        self.assertEqual(save['failure']['breakLoose']['escapeArtistDc'], 25)
        self.assertEqual(row['movementThrough']['moves5FtPer5PointsByWhichTheCheckExceeds'], 10)
        self.assertEqual(row['cover']['atLeast20FtBetweenYou'], 'total cover')
        self.assertEqual(row['flammable']['burnAwaySquareFeetPerRound'], 5)
        self.assertEqual(row['flammable']['fireDamageToCreaturesWithin'], '2d4')
        self.assertEqual(row['permanency']['damagedPermanentRegrowsInMinutes'], 10)

    def test_evards_black_tentacles(self):
        row = EFFECTS['evards-black-tentacles'][0]
        self.assertEqual(row['operation'], 'black-tentacles')
        self.assertEqual((row['radiusSpreadFt'], row['tentacleLengthFt']), (20, 10))
        tentacles = row['tentacles']
        self.assertEqual(tentacles['grappleCheckModifier'], 'caster level + 8')
        self.assertEqual(tentacles['treatAs'],
                         dict(size='Large', baseAttackBonus='caster level',
                              strength=19))
        self.assertIn('1d6+4', tentacles['damageOnceGrappled'])
        self.assertTrue(tentacles['immuneToAllTypesOfDamage'])
        self.assertTrue(row['enteringTheAreaIsImmediatelyAttacked'])
        self.assertTrue(row['nonGrappledCreaturesMoveAtHalfSpeed'])


class AcidPairTest(unittest.TestCase):
    """The engine's first damage-delivery rows (ranged touch)."""

    def test_acid_splash(self):
        row = EFFECTS['acid-splash'][0]
        self.assertEqual(row['operation'], 'damage-delivery')
        self.assertEqual(row['attack'], 'ranged touch')
        self.assertEqual(row['damage'], dict(energy='acid', dice='1d3'))
        self.assertTrue(row['noSplashDamage'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_melfs_acid_arrow(self):
        row = EFFECTS['melfs-acid-arrow'][0]
        self.assertEqual(row['operation'], 'damage-delivery')
        self.assertEqual(row['attack'], 'ranged touch')
        self.assertEqual(row['initialDamage'], dict(energy='acid', dice='2d4'))
        self.assertEqual(row['additionalDamage']['dice'], '2d4')
        self.assertIn('one round per three caster levels',
                      row['additionalDamage']['rounds'])
        self.assertIn('maximum 18th', row['additionalDamage']['rounds'])
        self.assertTrue(row['additionalDamage']['unlessSomehowNeutralized'])
        self.assertIsNone(row['duration'])


class ObjectCreationTest(unittest.TestCase):
    """The create-object family."""

    def test_create_water(self):
        row = EFFECTS['create-water'][0]
        self.assertEqual(row['operation'], 'create-object')
        self.assertEqual(row['gallonsPerCasterLevel'], 2)
        self.assertEqual(row['waterWeights'],
                         dict(poundsPerGallon=8, gallonsPerCubicFoot=8,
                              poundsPerCubicFoot=60))
        self.assertIn('within a creature', row['conjurationNote'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_create_food_and_water(self):
        row = EFFECTS['create-food-and-water'][0]
        self.assertEqual(row['operation'], 'create-object')
        self.assertEqual(row['sustainsPerCasterLevel'],
                         dict(humans=3, orOneHorse=True, forHours=24))
        self.assertEqual(row['foodDecaysInedibleWithinHours'], 24)
        self.assertEqual(row['purifyFoodAndWaterKeepsItFreshAnotherHours'], 24)
        self.assertTrue(row['waterDoesntGoBad'])
        self.assertIsNone(row['duration'])

    def test_minor_creation(self):
        row = EFFECTS['minor-creation'][0]
        self.assertEqual(row['operation'], 'create-object')
        self.assertEqual(row['volumeCubicFeetPerCasterLevel'], 1)
        self.assertTrue(row['complexItemRequiresAnAppropriateSkillCheck'])
        self.assertTrue(row['usingACreatedObjectAsAMaterialComponentFailsTheSpell'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_major_creation_carries_the_per_material_duration_table(self):
        row = EFFECTS['major-creation'][0]
        self.assertEqual(row['volumeCubicFeetPerCasterLevel'], 1)
        self.assertEqual([(tier['matter'], tier['unit'], tier['perCasterLevel'])
                          for tier in row['durationByMaterial']],
                         [('vegetable matter', 'hour', 2),
                          ('stone, crystal, base metals', 'hour', 1),
                          ('precious metals', 'minute', 20),
                          ('gems', 'minute', 10),
                          ('rare metals (adamantine, alchemical silver, mithral)',
                           'round', 1)])
        self.assertTrue(row['cannotCreateAColdIronItem'])
        self.assertIsNone(row['duration'])


class WallTrioTest(unittest.TestCase):
    """Iron, stone, and thorns: hit points, hardness, and break DCs."""

    def test_the_shared_wall_skeleton(self):
        iron = EFFECTS['wall-of-iron'][0]
        stone = EFFECTS['wall-of-stone'][0]
        thorns = EFFECTS['wall-of-thorns'][0]
        for row in (iron, stone, thorns):
            self.assertEqual(row['operation'], 'wall', row)
        for row in (iron, stone):
            self.assertEqual(row['thicknessInchesPerFourCasterLevels'], 1)
            self.assertEqual(row['fiveFootSquaresPerCasterLevel'], 1)
            self.assertTrue(row['doubleAreaByHalvingThickness'])
            self.assertTrue(row['cannotConjureIntoTheSameSpaceAsACreatureOrObject'])

    def test_wall_of_iron(self):
        row = EFFECTS['wall-of-iron'][0]
        self.assertEqual(row['material'], 'iron')
        self.assertEqual(row['perFiveFootSquare']['hitPointsPerInchOfThickness'], 30)
        self.assertEqual(row['perFiveFootSquare']['hardness'], 10)
        self.assertEqual(row['breakThroughStrengthDc'], '25 + 2 per inch of thickness')
        topple = row['topple']
        self.assertTrue(topple['unpushedTipEitherDirection50Percent'])
        self.assertEqual(topple['pushOverStrengthDc'], 40)
        self.assertEqual(topple['failedSaveDamage'], '10d6')
        self.assertEqual(topple['maximumCrushedSize'], 'Large or smaller')
        self.assertTrue(topple['cannotCrushHugeOrLarger'])

    def test_wall_of_stone(self):
        row = EFFECTS['wall-of-stone'][0]
        self.assertEqual(row['perFiveFootSquare']['hitPointsPerInchOfThickness'], 15)
        self.assertEqual(row['perFiveFootSquare']['hardness'], 8)
        self.assertEqual(row['breakThroughStrengthDc'], '20 + 2 per inch of thickness')
        self.assertTrue(row['mustMergeWithAndBeSolidlySupportedByExistingStone'])
        self.assertEqual(row['bridge']['spanBeyondFt'], 20)
        self.assertTrue(row['bridge']['mustBeArchedAndButtressed'])
        self.assertTrue(row['disintegrateDestroysIt'])
        self.assertTrue(row['trappingOpponents']['creaturesAvoidWithSuccessfulReflexSaves'])

    def test_wall_of_thorns(self):
        row = EFFECTS['wall-of-thorns'][0]
        self.assertIn('25 minus', row['damagePerRoundOfMovement'])
        self.assertIn('Dexterity and dodge bonuses do not count', row['damagePerRoundOfMovement'])
        self.assertTrue(row['noDamageAtAc25OrHigherWithoutDexOrDodge'])
        self.assertEqual(row['thinAs5Ft']['blocks10By10By5FtPerCasterLevel'], 2)
        self.assertEqual(row['forcingThrough']['moves5FtPer5PointsByWhichTheCheckExceeds'], 20)
        self.assertEqual(row['edgedWeaponBreach']['footOfDepthPer10MinutesOfWork'], 1)
        self.assertEqual(row['fire']['magicalFireBurnsItAwayInMinutes'], 10)
        self.assertTrue(row['normalFireCannotHarm' if 'normalFireCannotHarm' in row
                            else 'fire']['normalFireCannotHarm'])
        self.assertTrue(row['notActuallyALivingPlantUnaffectedByPlantSpells'])


class RefugeAndGuardTest(unittest.TestCase):
    """The shelters, the watchdog, the mansion, the passage, the sigil."""

    def test_leomunds_secure_shelter(self):
        row = EFFECTS['leomunds-secure-shelter'][0]
        self.assertEqual(row['operation'], 'secure-shelter')
        self.assertTrue(row['asStrongAsANormalStoneBuildingRegardlessOfItsMaterial'])
        self.assertTrue(row['imperviousToNormalMissilesNotSiegeEnginesOrGiants'])
        self.assertTrue(row['doorAndShuttersArcaneLocked'])
        self.assertTrue(row['doorShuttersAndChimneyProtectedByAnAlarmSpell'])
        self.assertTrue(row['unseenServantConjuredForTheDuration'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=2,
                                               dismissible=True))

    def test_mordenkainens_faithful_hound(self):
        row = EFFECTS['mordenkainens-faithful-hound'][0]
        self.assertEqual(row['operation'], 'faithful-hound')
        self.assertTrue(row['guardsWhereConjuredAndDoesNotMove'])
        self.assertEqual(row['barking']['whenSmallOrLargerCreatureApproachesWithinFt'], 30)
        self.assertEqual(row['bite']['attackBonus'], 10)
        self.assertEqual(row['bite']['damage'], '2d6+3 piercing')
        self.assertTrue(row['bite']['firstBiteOnTheIntrudersTurn'])
        self.assertTrue(row['cannotBeAttackedButCanBeDispelled'])
        self.assertEqual(row['durations'],
                         dict(quietHoursPerCasterLevel=1,
                              onceBarkingBeginsRoundsPerCasterLevel=1,
                              endsIfYouAreMoreThanFtAway=100))
        self.assertIsNone(row['duration'])

    def test_mordenkainens_magnificent_mansion(self):
        row = EFFECTS['mordenkainens-magnificent-mansion'][0]
        self.assertEqual(row['operation'], 'magnificent-mansion')
        self.assertTrue(row['onlyThoseYouDesignateMayEnter'])
        self.assertTrue(row['portalShutAndInvisibleBehindYouOnEntering'])
        self.assertTrue(row['reopenableFromYourSideAtWill'])
        self.assertIn('three 10-ft. cubes per caster level', row['floorPlan'])
        self.assertTrue(row['servants']['functionAsUnseenServantSpells'])
        self.assertTrue(row['servants']['visible'])
        self.assertIn('nor do conditions inside it pass to the plane beyond',
                      row['sealedBothWays'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=2,
                                               dismissible=True))

    def test_phase_door(self):
        row = EFFECTS['phase-door'][0]
        self.assertEqual(row['operation'], 'phase-door')
        self.assertIn('wood, plaster, or stone', row['passageThrough'])
        self.assertEqual(row['opening']['widthFt'], 5)
        self.assertEqual(row['opening']['heightFt'], 8)
        self.assertEqual(row['opening']['depthFtMorePerThreeCasterLevels'], 5)
        self.assertTrue(row['oneMediumOrSmallerCreatureThroughCostsTwoUses'])
        self.assertTrue(row['phaseSpidersCanFollow'])
        self.assertEqual(row['triggerConditions']['intangiblesDontQualify'],
                         ['level', 'class', 'Hit Dice', 'hit points'])
        self.assertEqual(row['usagesPerTwoCasterLevels'], 1)
        self.assertIsNone(row['duration'])

    def test_sepia_snake_sigil(self):
        row = EFFECTS['sepia-snake-sigil'][0]
        self.assertEqual(row['operation'], 'sepia-snake-sigil')
        self.assertEqual(row['sigil']['textMustBeAtLeastWordsLong'], 25)
        self.assertIn('deliberately reads', row['triggers']['when'])
        self.assertEqual(row['save']['type'], 'reflex')
        self.assertEqual(row['onFailed']['immobilizedUntilReleased']['orAfter'],
                         '1d4 days + one day per caster level')
        suspended = row['onFailed']['suspendedAnimation']
        self.assertTrue(suspended['noAgingBreathingHungerSleepOrSpellRegain'])
        self.assertTrue(suspended['noProtectionAgainstPhysicalInjury'])
        self.assertTrue(suspended
                        ['aDyingSubjectDoesNotLoseHitPointsOrBecomeStableUntilTheSpellEnds'])
        self.assertTrue(row['removal']['dispelMagicRemovesTheSigil'])
        self.assertTrue(row['removal']['eraseDestroysTheEntirePage'])

    def test_fire_seeds_two_versions(self):
        row = EFFECTS['fire-seeds'][0]
        self.assertEqual(row['operation'], 'fire-seeds')
        acorns = row['acornGrenades']
        self.assertEqual((acorns['maximumAcorns'], acorns['rangeFt']), (4, 100))
        self.assertEqual(acorns['attack'], 'ranged touch')
        self.assertEqual(acorns['damagePool'],
                         dict(dicePerCasterLevel='1d6', energy='fire',
                              maximumDice='20d6',
                              dividedAmongTheAcornsAsYouWish=True))
        self.assertEqual(acorns['splashDamagePerDie'], 1)
        self.assertTrue(acorns['creatureStruckDirectlyGetsNoSave'])
        berries = row['hollyBerryBombs']
        self.assertEqual(berries['maximumBerries'], 8)
        self.assertEqual(berries['detonate']['ifYouAreWithinFt'], 200)
        self.assertEqual(berries['detonate']['burst']['radiusFt'], 5)
        self.assertIn('1d8 fire +1 per caster level', berries['detonate']['burst']['damage'])
        self.assertIsNone(row['duration'])


class CreationSchoolAccountingTest(unittest.TestCase):
    """With this slice every Conjuration (Creation) spell is typed; what
    remains untyped in Conjuration is exactly the Healing family, the
    Teleportation family, and the three deliberate Summoning stays."""

    def test_the_creation_school_is_fully_typed(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Creation' in s['schoolFull'] and 'Calling' not in s['schoolFull'])
        self.assertEqual(untyped, [])

    def test_the_remaining_conjuration_frontier_is_exactly_accounted(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Conjuration' in s['schoolFull'])
        self.assertEqual(untyped, [
            'delay-poison', 'dimension-door', 'drawmijs-instant-summons',
            'heal-mount', 'leomunds-secret-chest', 'maze', 'neutralize-poison',
            'plane-shift', 'raise-dead', 'refuge', 'regenerate',
            'remove-blindness-deafness', 'remove-disease', 'remove-paralysis',
            'restoration', 'restoration-greater', 'restoration-lesser',
            'resurrection', 'teleport-greater', 'teleport-object',
            'teleportation-circle', 'transport-via-plants', 'trap-the-soul',
            'tree-stride', 'true-resurrection', 'word-of-recall'])

    def test_the_remaining_frontier_by_family(self):
        untyped = [s for s in CORE['magic']['spells']
                   if s['id'] not in EFFECTS and s.get('schoolFull')
                   and 'Conjuration' in s['schoolFull']]
        healing = [s for s in untyped if 'Healing' in s['schoolFull']]
        teleport = [s for s in untyped if 'Teleportation' in s['schoolFull']]
        summoning = [s for s in untyped if 'Summoning' in s['schoolFull']]
        self.assertEqual((len(healing), len(teleport), len(summoning)),
                         (13, 10, 3))
        self.assertEqual(sorted(s['id'] for s in summoning),
                         ['drawmijs-instant-summons', 'leomunds-secret-chest',
                          'trap-the-soul'])


if __name__ == '__main__':
    unittest.main()
