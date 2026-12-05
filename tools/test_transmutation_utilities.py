"""The Transmutation object/cantrip utilities — 15 spells against
SPELLBOOK.txt prose.

The conjurer's pocket toolkit (mage hand's concentration-bounded telekinesis,
open/close), the mending/make-whole repair pair (the latter's printed block
repeating the mending prose before its override paragraph — the override is
the operative text), the writing utilities (erase's activate-instead failure
clause, secret page's word-controlled reveal), the rope pair (animate rope's
burstable statistics, rope trick's extradimensional pocket outside the
multiverse of extradimensional spaces), the mass movers and makers (animate
objects, fabricate, shrink item), and the messaging pair (message's barrier
list, whispering wind's no-more-than duration). Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class ToolkitTest(unittest.TestCase):
    """Mage hand, open/close, and the repair pair."""

    def test_mage_hand(self):
        row = EFFECTS['mage-hand'][0]
        self.assertEqual(row['operation'], 'mage-hand')
        self.assertIn('up to 5 lb.', row['targetRange'])
        self.assertTrue(row['pointYourFingerAndLift'])
        self.assertTrue(row['moveItAtWillFromADistance'])
        self.assertEqual((row['propel']['action'], row['propel']['upToFt'],
                          row['propel']['anyDirection']),
                         ('move action', 15, True))
        self.assertTrue(row['spellEndsIfTheDistanceEverExceedsTheSpellsRange'])
        self.assertEqual(row['duration'], dict(kind='concentration'))

    def test_open_close(self):
        row = EFFECTS['open-close'][0]
        self.assertTrue(row['opensOrCloses']['yourChoice'])
        self.assertIn('a door', row['opensOrCloses']['things'])
        self.assertTrue(row['failsIfAnythingResists'])
        self.assertEqual(row['weightLimitPounds'], 30)
        self.assertTrue(row['enormousCreatureSizedObjectsMayBeBeyondItsAbility'])
        self.assertEqual(row['focus'], 'a brass key')
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_mending(self):
        row = EFFECTS['mending'][0]
        self.assertTrue(row['repairsSmallBreaksOrTears'])
        self.assertTrue(row['doesNotRepairWarps']
                        ['suchAsMightBeCausedByAWarpWoodSpell'])
        self.assertEqual(row['weldsBrokenMetallicObjects']['examples'],
                         ['a ring', 'a chain link', 'a medallion',
                          'a slender dagger'])
        self.assertTrue(row['weldsBrokenMetallicObjects']
                        ['providingButOneBreakExists'])
        self.assertTrue(row['ceramicOrWoodenObjectsWithMultipleBreaks']
                        ['asStrongAsNew'])
        self.assertTrue(row['canRepairAMagicItem']
                        ['butTheItemsMagicalAbilitiesAreNotRestored'])
        self.assertTrue(row['cannot']['mendBrokenMagicRodsStaffsOrWands'])
        self.assertTrue(row['cannot']['affectCreaturesIncludingConstructs'])
        self.assertIn('up to 1 lb.', row['targetRange'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_make_whole_override_is_operative(self):
        row = EFFECTS['make-whole'][0]
        self.assertTrue(row['completelyRepairs']['anySubstance'])
        self.assertTrue(row['completelyRepairs']['multipleBreaks'])
        self.assertTrue(row['completelyRepairs']['asStrongAsNew'])
        self.assertIn('override', row['sharedMendingIntroNote'])
        self.assertTrue(row['doesNotRestoreTheMagicalAbilitiesOfABrokenMagicItem'])
        self.assertTrue(row['cannotMendBrokenMagicRodsStaffsOrWands'])
        self.assertTrue(row['doesNotRepairItems']['warped'])
        self.assertTrue(row['doesNotRepairItems']['groundToPowder'])
        self.assertTrue(row['doesNotAffectCreaturesIncludingConstructs'])
        self.assertIn('up to 10 cu. ft./level', row['targetRange'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class WritingUtilitiesTest(unittest.TestCase):
    """Erase and secret page."""

    def test_erase(self):
        row = EFFECTS['erase'][0]
        self.assertIn('magical or mundane', row['removes'])
        self.assertEqual(row['canRemove'],
                         ['explosive runes', 'glyph of warding',
                          'sepia snake sigil', 'arcane mark'])
        self.assertEqual(row['cannotRemove'],
                         ['illusory script', 'symbol spells'])
        self.assertTrue(row['nonmagicalWriting']['automaticallyErased']
                        ['ifYouTouchIt'])
        self.assertEqual(row['nonmagicalWriting']['otherwise']
                         ['chanceOfErasing'], '90%')
        check = row['magicalWriting']['casterLevelCheck']
        self.assertEqual((check['formula'], check['dc'],
                          check['natural1Or2AlwaysFails']),
                         ('1d20 + caster level', 15, True))
        self.assertTrue(row['magicalWriting']['failureActivatesThatWritingInstead'])
        self.assertTrue(row['savingThrowSeeText'])
        self.assertTrue(row['proseDefinesNoSavingThrow'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_secret_page(self):
        row = EFFECTS['secret-page'][0]
        self.assertTrue(row['altersAPage']
                        ['spellTextCanBeChangedToShowEvenAnotherSpell'])
        self.assertTrue(row['explosiveRunesOrSepiaSnakeSigilCanBeCastUponIt'])
        self.assertTrue(row['comprehendLanguagesAloneCannotRevealTheContents'])
        reveal = row['reveal']
        self.assertTrue(reveal['bySpeakingASpecialWord'])
        self.assertTrue(reveal['returnItToSecretPageFormAtWill'])
        self.assertTrue(reveal['doubleRepetitionOfTheWordRemovesTheSpell'])
        self.assertTrue(row['detectMagic']['revealsDimMagicOnly'])
        self.assertTrue(row['trueSeeing']['notTheContentsUnlessCombinedWithComprehendLanguages'])
        self.assertTrue(row['canBeDispelled'])
        self.assertTrue(row['hiddenWritingsDestroyedByAnEraseSpell'])
        self.assertIn('herring scales', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class RopePairTest(unittest.TestCase):
    """Animate rope and rope trick."""

    def test_animate_rope(self):
        row = EFFECTS['animate-rope'][0]
        self.assertEqual(row['animates'], 'a nonliving ropelike object')
        self.assertIn('50 ft. + 5 ft./level', row['lengthLimit'])
        self.assertTrue(row['lengthAdjustment']
                        ['reduceBy50PercentForEachAdditionalInchOfThickness'])
        self.assertTrue(row['lengthAdjustment']
                        ['increaseBy50PercentForEachDiameterHalving'])
        self.assertEqual(len(row['commands']), 6)
        self.assertEqual(row['oneCommandEachRound']['action'], 'move action')
        enwrap = row['enwrap']
        self.assertTrue(enwrap['doesNotSnakeOutward'])
        self.assertEqual(enwrap['viaRangedTouchAttack']['rangeIncrementFt'], 10)
        rope = row['typicalOneInchHempenRope']
        self.assertEqual((rope['hitPoints'], rope['armorClass'],
                          rope['strengthCheckToBurstDc']), (2, 10, 23))
        self.assertTrue(row['ropeDoesNotDealDamage'])
        self.assertTrue(row['uses']['entangle']['onFailedReflexSave'])
        self.assertEqual(row['boundSpellcaster']['castRequiresConcentrationCheckDc'],
                         15)
        self.assertEqual(row['entangledCreatureSlipsFree']['escapeArtistCheckDc'],
                         20)
        self.assertTrue(row['ropeAndKnotsAreNotMagical'])
        self.assertEqual(row['useRopeBonus'], 2)
        self.assertTrue(row['cannotAnimateObjectsCarriedOrWornByACreature'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_rope_trick(self):
        row = EFFECTS['rope-trick'][0]
        self.assertIn('5 ft. to 30 ft.', row['rope'])
        space = row['upperEndFastenedTo']
        self.assertTrue(space['anExtradimensionalSpace'])
        self.assertTrue(space['outsideTheMultiverseOfExtradimensionalSpaces'])
        self.assertTrue(row['creaturesHidden'])
        self.assertTrue(row['beyondTheReachOfSpellsIncludingDivinations']
                        ['unlessThoseSpellsWorkAcrossPlanes'])
        holds = row['spaceHolds']
        self.assertTrue(holds['upToEightCreaturesOfAnySize'])
        self.assertTrue(holds['aPulledUpRopeCountsAsOneOfTheEight'])
        self.assertEqual(row['ropeSupports']['pounds'], 16000)
        self.assertTrue(row['ropeSupports']['greaterWeightCanPullTheRopeFree'])
        self.assertTrue(row['spellsCannotBeCastAcrossTheExtradimensionalInterface'])
        self.assertTrue(row['areaEffectsCannotCrossIt'])
        window = row['seeOut']
        self.assertIn('3-ft.-by-5-ft. window', window['through'])
        self.assertTrue(window['evenCreaturesThatCanSeeTheWindowCantSeeThroughIt'])
        self.assertTrue(row['everythingInsideDropsOutWhenTheSpellEnds'])
        self.assertTrue(row['onePersonClimbsAtATime'])
        self.assertIn('hazardous', row['hazardNote'])
        self.assertIn('corn extract', row['material'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))


class MoversAndMakersTest(unittest.TestCase):
    """Animate objects, fabricate, shrink item, and the messaging pair."""

    def test_animate_objects(self):
        row = EFFECTS['animate-objects'][0]
        self.assertTrue(row['animatedObjects']
                        ['immediatelyAttackYourInitialDesignation'])
        self.assertTrue(row['animatedObjects']['anyNonmagicalMaterial'])
        capacity = row['capacity']
        self.assertEqual([capacity['mediumCountsAsTwo'],
                          capacity['largeCountsAsFour'],
                          capacity['hugeCountsAsEight'],
                          capacity['gargantuanCountsAsSixteen'],
                          capacity['colossalCountsAsThirtyTwo']],
                         [True, True, True, True, True])
        self.assertEqual(row['retarget']['action'], 'move action')
        self.assertTrue(row['cannotAnimateObjectsCarriedOrWornByACreature'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_fabricate(self):
        row = EFFECTS['fabricate'][0]
        self.assertIn('same material', row['converts'])
        self.assertTrue(row['cannot']['createCreaturesOrMagicItems'])
        self.assertTrue(row['cannot']['transmuteCreaturesOrMagicItems'])
        self.assertTrue(row['qualityCommensurateWithTheMaterialUsed'])
        self.assertEqual((row['minerals']['cubicFtPerLevel'],
                          row['minerals']['insteadOfCubicFtPerLevel']),
                         (1, 10))
        self.assertTrue(row['craftsmanship']
                        ['highDegreeRequiresAnAppropriateCraftCheck'])
        self.assertIn('1 round per 10 cu. ft.', row['castingTime'])
        self.assertIn('costing the same', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_shrink_item(self):
        row = EFFECTS['shrink-item'][0]
        self.assertTrue(row['shrinks']['toOneSixteenthNormalSizeInEachDimension'])
        self.assertTrue(row['shrinks']['aboutOneFourThousandthOriginalVolumeAndMass'])
        self.assertTrue(row['shrinks']['reducesSizeByFourCategories'])
        self.assertTrue(row['optionalClothlikeComposition'])
        restore = row['restore']
        self.assertTrue(restore['tossingOntoAnySolidSurface'])
        self.assertTrue(restore['wordOfCommandFromTheOriginalCaster'])
        self.assertTrue(restore['endsTheSpell'])
        self.assertTrue(row['evenABurningFireAndItsFuelCanBeShrunk'])
        self.assertTrue(row['permanency']['onlyByTheOriginalCaster'])
        self.assertIn('restore-ends-spell', row['durationSeeTextNote'])
        self.assertIn('up to 2 cu. ft./level', row['targetRange'])
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(unit='day', perCasterLevel=1))

    def test_message(self):
        row = EFFECTS['message'][0]
        self.assertTrue(row['whisperMessagesAndReceiveWhisperedReplies'])
        self.assertEqual(row['blockedBy'],
                         ['magical silence', '1 foot of stone',
                          '1 inch of common metal (or a thin sheet of lead)',
                          '3 feet of wood or dirt'])
        self.assertTrue(row['needNotTravelInAStraightLine']
                        ['circumventsABarrierIfThereIsAnOpenPath'])
        self.assertTrue(row['recipientsCanWhisperAReply'])
        self.assertTrue(row['transmitsSoundNotMeaning'])
        self.assertTrue(row['doesntTranscendLanguageBarriers'])
        self.assertTrue(row['mustMouthTheWordsAndWhisper']
                        ['observersMayReadYourLips'])
        self.assertEqual(row['focus'], 'a short piece of copper wire')
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10))

    def test_whispering_wind(self):
        row = EFFECTS['whispering-wind'][0]
        self.assertIn('familiar to you', row['sends'])
        self.assertTrue(row['deliveredRegardlessOfWhetherAnyoneIsPresent'])
        self.assertTrue(row['theWindThenDissipates'])
        self.assertEqual((row['payload']['upToTwentyFiveWords'],
                          row['payload']['otherSoundsFor']['rounds'],
                          row['payload']['orAMereFaintStirringOfTheAir']),
                         (True, 1, True))
        self.assertEqual(row['speed'],
                         dict(asSlowAs='1 mile per hour',
                              asQuicklyAs='1 mile per 10 minutes'))
        self.assertTrue(row['atTheObjective']
                        ['swirlsAndRemainsUntilTheMessageIsDelivered'])
        self.assertTrue(row['cannot']['speakVerbalComponents'])
        self.assertEqual(row['area'], 'a 10-ft.-radius spread')
        self.assertEqual(row['duration'],
                         dict(unit='hour', perCasterLevel=1, noMoreThan=True,
                              untilDischarged='the destination is reached'))

    def test_sculpt_sound(self):
        row = EFFECTS['sculpt-sound'][0]
        self.assertTrue(row['changes']['createSoundsWhereNoneExist'])
        self.assertTrue(row['changes']['deadenSounds'])
        self.assertTrue(row['allAffectedCreaturesOrObjectsTransmutedInTheSameWay'])
        self.assertTrue(row['onceTheTransmutationIsMadeYouCannotChangeIt'])
        self.assertTrue(row['canChangeQualitiesBut']
                        ['cannotCreateWordsYouAreUnfamiliarWith'])
        self.assertTrue(row['dramaticallyChangedVoice']
                        ['spellcasterCannotCastVerbalComponentSpells'])
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))


class TransmutationSliceAccountingTest(unittest.TestCase):
    """15 more Transmutation spells typed; earlier slices untouched."""

    def test_the_utilities_are_typed(self):
        for sid in ('animate-objects', 'animate-rope', 'erase', 'fabricate',
                    'knock', 'mage-hand', 'make-whole', 'mending', 'message',
                    'open-close', 'rope-trick', 'sculpt-sound', 'secret-page',
                    'shrink-item', 'whispering-wind'):
            self.assertIn(sid, EFFECTS, sid)

    def test_no_earlier_slice_rows_broke(self):
        for sid in ('polymorph', 'shapechange', 'animal-shapes',
                    'polymorph-any-object', 'reduce-animal', 'blink',
                    'darkvision', 'feather-fall', 'gaseous-form', 'glibness',
                    'pass-without-trace', 'water-walk', 'wind-walk',
                    'ethereal-jaunt', 'etherealness', 'time-stop',
                    'meld-into-stone', 'statue', 'tree-shape', 'entangle',
                    'goodberry', 'spike-growth', 'spike-stones',
                    'command-plants', 'control-plants', 'animate-plants',
                    'diminish-plants', 'liveoak', 'changestaff', 'spellstaff',
                    'ironwood', 'plant-growth', 'quench', 'giant-vermin',
                    'warp-wood', 'wood-shape'):
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
