"""The Transmutation plant/wood family — 17 spells against SPELLBOOK.txt
prose.

The ground effects (entangle and the spike pair — the latter two typed as
magic traps with their rogue-only Search DCs), the growth pair whose
versions counter each other, the plant-creature control pair (command
sways with an opposed-Charisma escape hatch; control commands outright and
lets spell resistance go — transcribed as printed), the treant-makers, the
spell-storage and substance utilities, and the vermin/fire oddballs.
Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class GroundEffectsTest(unittest.TestCase):
    """Entangle and the spike-growth/spike-stones trap pair."""

    def test_entangle(self):
        row = EFFECTS['entangle'][0]
        self.assertEqual(row['operation'], 'entangle')
        self.assertEqual(row['area'], 'plants in a 40-ft.-radius spread')
        wrap = row['grassesWeedsBushesAndEvenTrees']
        self.assertTrue(wrap['holdingThemFast'])
        self.assertTrue(wrap['causingThemToBecomeEntangled'])
        self.assertEqual((row['breakFree']['action'], row['breakFree']
                          ['strengthCheckDc'], row['breakFree']
                          ['escapeArtistCheckDc']),
                         ('full-round', 20, 20))
        self.assertTrue(row['breakFree']['thenMoveHalfNormalSpeed'])
        self.assertEqual((row['savingThrow']['type'],
                          row['savingThrow']['mode']), ('reflex', 'partial'))
        self.assertTrue(row['savingThrow']['onSuccess']['notEntangled'])
        self.assertTrue(row['savingThrow']['onSuccess']
                        ['canStillMoveOnlyHalfSpeed'])
        self.assertTrue(row['eachRoundOnYourTurn']
                        ['thePlantsAttemptToEntangleAllCreaturesThatHaveAvoidedOrEscaped'])
        self.assertIn('altered somewhat', row['note'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1,
                                               dismissible=True))

    def _shared_trap_tail(self, row):
        self.assertTrue(row['saveOnDamage']['onFailure']
                        ['injuriesToItsFeetAndLegs']['anotherCharacter']
                        ['healCheckVsTheSpellsSaveDc'])
        self.assertEqual(row['area'], 'one 20-ft. square/level')
        self.assertTrue(row['spellResistance'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_spike_growth_trap(self):
        row = EFFECTS['spike-growth'][0]
        self.assertEqual(row['operation'], 'spike-growth')
        self.assertIn('without changing its appearance',
                      row['groundCoveringVegetation'])
        self.assertTrue(row['inAreasOfBareEarth']
                        ['rootsAndRootletsActInTheSameWay'])
        self.assertEqual(row['castInAnyOutdoorSettingExcept'],
                         ['open water', 'ice', 'heavy snow', 'sandy desert',
                          'bare stone'])
        self.assertEqual(row['damagePer5FtOfMovementOnFoot'], '1d4 piercing')
        failure = row['saveOnDamage']['onFailure']['injuriesToItsFeetAndLegs']
        self.assertTrue(failure['slowLandSpeedByOneHalf'])
        self.assertIn('24 hours or until', failure['lastsFor'])
        self.assertIn('cure spell', failure['lastsFor'])
        self._shared_trap_tail(row)
        search = row['magicTrapSearch']
        self.assertTrue(search['rogueOnly'])
        self.assertEqual(search['thisSpell'], dict(druid=28, ranger=27))
        self.assertTrue(row['cantBeDisabledWithTheDisableDeviceSkill'])

    def test_spike_stones_trap(self):
        row = EFFECTS['spike-stones'][0]
        self.assertEqual(row['operation'], 'spike-stones')
        self.assertTrue(row['impedesProgressThroughAnArea'])
        self.assertTrue(row['movesAtHalfSpeedThroughTheArea'])
        self.assertEqual(row['damagePer5FtOfMovementThroughTheArea'],
                         '1d8 piercing')
        failure = row['saveOnDamage']['onFailure']['injuriesToItsFeetAndLegs']
        self.assertIn('speedReducedToHalfNormalFor', failure)
        self.assertIn('24 hours or until', failure['speedReducedToHalfNormalFor'])
        self.assertIn('cure spell', failure['speedReducedToHalfNormalFor'])
        self._shared_trap_tail(row)
        search = row['magicTrapSearch']
        self.assertEqual(search['thisSpell'], 29)
        self.assertTrue(row['aMagicTrapThatCantBeDisabledWithTheDisableDeviceSkill'])


class PlantControlTest(unittest.TestCase):
    """The sway/control pair and the vermin transmutation."""

    def test_command_plants_sways(self):
        row = EFFECTS['command-plants'][0]
        self.assertEqual((row['saveType'], row['saveMode'], row
                          ['spellResistance']), ('will', 'negates', True))
        self.assertTrue(row['capacity']
                        ['combinedLevelOrHdDoNotExceedTwiceYourLevel'])
        affected = row['affected']
        self.assertTrue(affected['perceiveYourWordsAndActionsInTheMostFavorableWay'])
        self.assertEqual(affected['attitude'], 'friendly')
        self.assertTrue(affected['willNotAttackYouWhileTheSpellLasts'])
        orders = row['orders']
        self.assertTrue(orders['anythingItWouldntOrdinarilyDo']
                        ['requiresWinningAnOpposedCharismaCheck'])
        self.assertTrue(orders['anythingItWouldntOrdinarilyDo']
                        ['retriesAreNotAllowed'])
        self.assertTrue(orders['neverObeysSuicidalOrObviouslyHarmfulOrders'])
        self.assertIn('30 ft. apart', row['targetRange'])

    def test_control_plants_commands(self):
        row = EFFECTS['control-plants'][0]
        self.assertEqual((row['saveType'], row['saveMode']), ('will', 'negates'))
        # Transcribed as printed: command-plants carries SR Yes, control-plants No.
        self.assertFalse(row['spellResistance'])
        self.assertTrue(row['youCommandTheCreaturesByVoice'])
        self.assertTrue(row['theyUnderstandYouNoMatterWhatLanguageYouSpeak'])
        self.assertTrue(row['evenIfVocalCommunicationIsImpossible']
                        ['theControlledPlantsDoNotAttackYou'])
        self.assertTrue(row['atTheEndOfTheSpellTheSubjectsRevertToTheirNormalBehavior'])
        self.assertTrue(row['suicidalOrSelfDestructiveCommandsAreSimplyIgnored'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1))

    def test_animate_plants(self):
        row = EFFECTS['animate-plants'][0]
        animated = row['animatedPlants']
        self.assertTrue(animated['fightAsAnAnimatedObjectOfTheAppropriateSizeCategory'])
        self.assertTrue(animated['plantsSmallerThanLargeUsuallyDontHaveHardness'])
        capacity = row['capacity']
        self.assertTrue(capacity['oneLargeOrSmallerPlantPerThreeCasterLevels'])
        self.assertEqual([capacity['hugePlantCountsAsTwo'],
                          capacity['gargantuanPlantCountsAsFour'],
                          capacity['colossalPlantCountsAsEight']],
                         [True, True, True])
        self.assertEqual(row['retarget']['action'], 'move action')
        self.assertTrue(row['cannot']['affectPlantCreatures'])
        self.assertTrue(row['cannot']['affectNonlivingVegetableMaterial'])
        usage = row['entangleUsage']
        self.assertEqual(usage['duplicates'], 'entangle')
        self.assertTrue(usage['spellResistanceDoesNotPreventEntanglement'])
        self.assertEqual(usage['duration'], dict(unit='hour', perCasterLevel=1))
        # The two-usage registry duration ("1 round/level or 1 hour/level; see
        # text") rides the row as the animated-usage duration plus the
        # entangle usage's own hour/level.
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_giant_vermin(self):
        row = EFFECTS['giant-vermin'][0]
        self.assertEqual((row['transmutes']['threeNormalCentipedes'],
                          row['transmutes']['twoNormalSpiders'],
                          row['transmutes']['aSingleNormalScorpion']),
                         (True, True, True))
        self.assertTrue(row['onlyOneTypeOfVerminCanBeTransmuted'])
        self.assertTrue(row['allMustBeGrownToTheSameSize'])
        self.assertEqual([(tier['casterLevel'], tier['size']) for tier in
                          row['sizeByCasterLevel']],
                         [('9th or lower', 'Medium'),
                          ('10th–13th', 'Large'),
                          ('14th–17th', 'Huge'),
                          ('18th–19th', 'Gargantuan'),
                          ('20th or higher', 'Colossal')])
        control = row['control']
        self.assertEqual(control['limitedToSimpleCommands'],
                         ['Attack', 'Defend', 'Stop'])
        self.assertTrue(control['unlessCommandedOtherwiseAttackWhoeverOrWhateverIsNear'])
        self.assertTrue(row['spellResistance'])


class GrowthPairTest(unittest.TestCase):
    """Plant growth and diminish plants — the mutual-counter pair."""

    def test_plant_growth_overgrowth_and_enrichment(self):
        row = EFFECTS['plant-growth'][0]
        over = row['versions']['overgrowth']
        self.assertTrue(over['plantsEntwineToFormAThicketOrJungle'])
        self.assertEqual((over['speedDropsToFt'],
                          over['speedFtForLargeOrLargerCreatures']), (5, 10))
        self.assertTrue(over['areaMustHaveBrushAndTrees'])
        self.assertTrue(over['mayDesignatePlacesWithinTheAreaNotAffected'])
        rich = row['versions']['enrichment']
        self.assertEqual(rich['targetsPlantsWithin'], 'a range of one-half mile')
        self.assertTrue(rich['productivityOverTheCourseOfTheNextYear']
                        ['raisedToOneThirdAboveNormal'])
        self.assertEqual(row['counters'], 'diminish-plants')
        self.assertTrue(row['noEffectOnPlantCreatures'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_diminish_plants_prune_and_stunt(self):
        row = EFFECTS['diminish-plants'][0]
        prune = row['versions']['pruneGrowth']
        self.assertTrue(prune['normalVegetationShrinksToAboutOneThirdNormalSize'])
        self.assertTrue(prune['appearsToHaveBeenCarefullyPrunedAndTrimmed'])
        self.assertTrue(prune['mayDesignatePortionsOfTheAreaNotAffected'])
        stunt = row['versions']['stuntGrowth']
        self.assertEqual(stunt['targetsNormalPlantsWithin'],
                         'a range of one-half mile')
        self.assertTrue(stunt['productivityOverTheFollowingYear']
                        ['reducedToOneThirdBelowNormal'])
        self.assertEqual(row['counters'], 'plant-growth')
        self.assertTrue(row['noEffectOnPlantCreatures'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class TreantMakersTest(unittest.TestCase):
    """Liveoak and changestaff, plus the storage/substance utilities."""

    def test_liveoak(self):
        row = EFFECTS['liveoak'][0]
        self.assertTrue(row['castOnOnlyASingleTreeAtATime'])
        self.assertTrue(row['cantCastItAgainOnAnotherTreeWhileLiveoakIsInEffect'])
        tree = row['treeMustBe']
        self.assertTrue(tree['healthy'] and tree['huge'] and tree['oak'])
        self.assertTrue(tree['within10FtOfYourDwellingPlace'])
        self.assertTrue(tree['orWithin300FtOfSomethingYouWishToGuardOrProtect'])
        self.assertTrue(row['triggeringPhrase']['upToOneWordPerCasterLevel'])
        self.assertTrue(row['triggersTheTreeIntoAnimatingAsATreant'])
        self.assertTrue(row['ifDispelled']
                        ['treeTakesRootImmediatelyWhereverItHappensToBe'])
        self.assertTrue(row['ifReleasedByYou']
                        ['triesToReturnToItsOriginalLocationBeforeTakingRoot'])
        self.assertEqual(row['duration'], dict(unit='day', perCasterLevel=1,
                                               dismissible=True))

    def test_changestaff(self):
        row = EFFECTS['changestaff'][0]
        self.assertIn('Huge treantlike creature', row['staffBecomes']['form'])
        self.assertTrue(row['staffBecomes']['looksAndFightsJustLikeATreant'])
        self.assertTrue(row['notATrueTreant']['cannotConverseWithActualTreants'])
        self.assertTrue(row['notATrueTreant']['cannotControlTrees'])
        self.assertTrue(row['ifReducedToZeroOrFewerHitPoints']['crumblesToPowder'])
        self.assertTrue(row['ifReducedToZeroOrFewerHitPoints']['staffIsDestroyed'])
        self.assertTrue(row['otherwise']['canBeUsedAsTheFocusForAnotherCasting'])
        self.assertTrue(row['otherwise']['alwaysAtFullStrengthWhenCreatedDespitePastWounds'])
        focus = row['focus']
        self.assertEqual(focus['staffMustBeASoundLimbCutFrom'],
                         ['ash', 'oak', 'yew'])
        self.assertIn('twenty-eight days', focus['preparation'])
        self.assertTrue(focus['noAdventuringOrStrenuousActivityDuringShaping'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_spellstaff(self):
        row = EFFECTS['spellstaff'][0]
        self.assertTrue(row['storesOneSpellYouCanNormallyCast'])
        self.assertTrue(row['onlyOneSuchSpellCanBeStoredInAStaffAtAGivenTime'])
        self.assertTrue(row['youCannotHaveMoreThanOneSpellstaffAtAnyGivenTime'])
        self.assertTrue(row['castAStoredSpell']['justAsThoughItWereAmongThoseYouHadPrepared'])
        self.assertTrue(row['castAStoredSpell']['doesNotCountAgainstYourNormalAllotment'])
        self.assertTrue(row['youUseUpApplicableMaterialComponentsWhenYouStoreTheSpell'])
        self.assertEqual(row['duration'], dict(kind='permanent',
                                               dismissible=True))

    def test_ironwood(self):
        row = EFFECTS['ironwood'][0]
        self.assertTrue(row['asStrongHeavyAndResistantToFireAsSteel'])
        self.assertTrue(row['spellsThatAffectMetalOrIronDoNotFunctionOnIronwood'])
        self.assertTrue(row['spellsThatAffectWoodDoAffectIronwood'])
        self.assertTrue(row['ironwoodDoesNotBurn'])
        fashion = row['withWoodShapeOrAWoodRelatedCraftCheck']
        self.assertTrue(fashion['freelyUsableByDruids'])
        self.assertEqual(fashion['examples'],
                         ['wooden plate armor', 'wooden swords'])
        self.assertTrue(row['makingOnlyHalfAsMuchIronwood']
                        ['weaponShieldOrArmorTreatedAsAMagicItemWithA1EnhancementBonus'])
        self.assertEqual(row['effect'],
                         'an ironwood object weighing up to 5 lb./level')
        self.assertEqual(row['duration'], dict(unit='day', perCasterLevel=1,
                                               dismissible=True))


class OddballsTest(unittest.TestCase):
    """Quench and the wood-object pair."""

    def test_quench(self):
        row = EFFECTS['quench'][0]
        self.assertTrue(row['extinguishesAllNonmagicalFiresInItsArea'])
        dispel = row['dispelsFireSpellsInItsArea']
        self.assertEqual(dispel['dispelCheck'],
                         '1d20 +1 per caster level, maximum +15')
        self.assertEqual(dispel['dc'],
                         '11 + the caster level of the fire spell')
        fire = row['fireElementalCreaturesInTheArea']
        self.assertEqual((fire['damagePerCasterLevel'], fire['maximum'],
                          fire['noSaveAllowed']), ('1d6', '15d6', True))
        alt = row['alternativeTarget']
        self.assertTrue(alt['oneMagicItemThatCreatesOrControlsFlame'])
        self.assertEqual(alt['losesAllFireBasedMagicalAbilitiesFor'], '1d4 hours')
        self.assertTrue(alt['artifactsAreImmune'])
        self.assertEqual(row['savingThrow'], 'None or Will negates (object)')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_warp_wood(self):
        row = EFFECTS['warp-wood'][0]
        self.assertTrue(row['woodBendsAndWarps']['permanentlyDestroysItsStraightness'])
        self.assertTrue(row['aWarpedDoor']['springsOpenOrBecomesStuckAtYourOption'])
        self.assertTrue(row['aBoatOrShip']['springsALeak'])
        self.assertTrue(row['warpedRangedWeaponsAreUseless'])
        self.assertEqual(row['warpedMeleeWeapon']['attackRollPenalty'], -4)
        capacity = row['capacity']
        self.assertEqual([capacity['mediumCountsAsTwo'],
                          capacity['largeCountsAsFour'],
                          capacity['hugeCountsAsEight'],
                          capacity['gargantuanCountsAsSixteen'],
                          capacity['colossalCountsAsThirtyTwo']],
                         [True, True, True, True, True])
        self.assertTrue(row['unwarp']['straightenWoodWarpedByThisSpellOrOtherMeans'])
        self.assertTrue(row['makeWholeDoesNoGoodInRepairingAWarpedItem'])
        self.assertTrue(row['canCombineMultipleConsecutiveCastings'])
        self.assertTrue(row['untilTheObjectIsCompletelyWarpedItSuffersNoIllEffects'])
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_wood_shape(self):
        row = EFFECTS['wood-shape'][0]
        self.assertTrue(row
                        ['formOneExistingPieceOfWoodIntoAnyShapeThatSuitsYourPurpose'])
        self.assertTrue(row['crudeCoffersDoorsAndSoForthPossible']
                        ['fineDetailIsntPossible'])
        self.assertEqual(row['chanceAnyShapeIncludingMovingPartsSimplyDoesntWork'],
                         '30%')
        self.assertIn('10 cu. ft. +', row['targetRange'])
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class TransmutationSliceAccountingTest(unittest.TestCase):
    """17 more Transmutation spells typed; slice 1's rows untouched."""

    def test_the_plant_family_is_typed(self):
        for sid in ('entangle', 'goodberry', 'spike-growth', 'spike-stones',
                    'command-plants', 'control-plants', 'animate-plants',
                    'diminish-plants', 'liveoak', 'changestaff', 'spellstaff',
                    'ironwood', 'plant-growth', 'quench', 'giant-vermin',
                    'warp-wood', 'wood-shape'):
            self.assertIn(sid, EFFECTS, sid)

    def test_no_earlier_slice_rows_broke(self):
        for sid in ('polymorph', 'shapechange', 'animal-shapes',
                    'polymorph-any-object', 'reduce-animal', 'blink',
                    'darkvision', 'feather-fall', 'gaseous-form', 'glibness',
                    'pass-without-trace', 'water-walk', 'wind-walk',
                    'ethereal-jaunt', 'etherealness', 'time-stop',
                    'meld-into-stone', 'statue', 'tree-shape'):
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
