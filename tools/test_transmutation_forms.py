"""The Transmutation polymorph family and the personal-transmutation
buffs — 19 spells against SPELLBOOK.txt prose.

The form tiers ride the `form-assumption` operation the alter-self row
established: polymorph keeps its own supernatural and spell-like abilities
(the tier's defining difference from alter self), shapechange grants all
extraordinary and supernatural abilities of the form and takes its type
(the source's alter-self-derived body text contradicts its own override —
the conflict transcribed with a note), animal shapes is the mass tier
riding the alternate-form special ability, and polymorph any object is its
own operation with the duration-factor tables. The buffs type movement
modes (blink's two-plane defense ladder, gaseous form, wind walk, water
walk), sensory grants (darkvision), and the planar-shifted states (the
ethereal pair, time stop, meld into stone, statue, tree shape).
Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class PolymorphFamilyTest(unittest.TestCase):
    """The form-assumption tiers and the object-tier operation."""

    def test_polymorph_keeps_its_own_supernatural_abilities(self):
        row = EFFECTS['polymorph'][0]
        self.assertEqual(row['operation'], 'form-assumption')
        self.assertTrue(row['sameCreatureTypeRequired'])
        self.assertEqual(row['maximumSizeSteps'], 1)
        self.assertEqual(row['hitDiceCap'], 5)
        self.assertEqual(row['movementCaps'], {'flying': 120, 'nonflying': 60})
        # The defining difference from alter self: your own Su/Sp stay.
        self.assertTrue(row['retainsSupernaturalAndSpellLikeOfNormalForm']
                        ['exceptThoseRequiringABodyPartTheNewFormLacks'])
        self.assertTrue(row['noSupernaturalOrSpellLikeFromForm'])
        self.assertTrue(row['typeAndSubtypeRemainTheSame'])
        self.assertTrue(row['templateFormsBarred'])
        self.assertEqual(row['disguiseBonus'], 10)
        self.assertTrue(row['extraLimbsDontGrantMoreAttacks'])
        self.assertTrue(row['speech']['verbalRequiresIntelligibleSpeech'])
        self.assertTrue(row['speech']['somaticOrMaterialRequiresLimbsCapableOfFineManipulation'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1,
                                               dismissible=True))

    def test_shapechange(self):
        row = EFFECTS['shapechange'][0]
        self.assertTrue(row['anyNonuniqueCreatureOfAnyType'])
        self.assertEqual(row['sizeRange'], 'Fine to Colossal')
        self.assertEqual(row['hitDiceCap'], 25)
        self.assertTrue(row['incorporealOrGaseousFormsAllowed'])
        self.assertEqual(row['gains'], ['all-extraordinary-attacks-and-qualities',
                                        'all-supernatural-attacks-and-qualities'])
        self.assertTrue(row['losesYourOwnSupernaturalAbilities'])
        self.assertTrue(row['typeAndSubtypeChangeToMatchTheNewForm'])
        self.assertTrue(row['gainsStrDexCon']['retainsIntWisCha'])
        # The recorded source self-contradiction.
        self.assertIn('self-contradicts', row['anomalyNote'])
        self.assertIn('override paragraph is operative', row['anomalyNote'])
        self.assertTrue(row['regainsLostHpAsIfRestedOnEachChange']
                        ['changingBackDoesNotHealFurther'])
        self.assertTrue(row['ifSlainRevertsToOriginalFormButRemainsDead'])
        self.assertTrue(row['changeOncePerRoundAsAFreeAction']
                        ['beforeOrAfterYourRegularActionButNotDuringIt'])
        self.assertIn('standard action',
                      row['shapechangerSubtypeRevertsToNaturalForm'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10,
                                               dismissible=True))

    def test_animal_shapes(self):
        row = EFFECTS['animal-shapes'][0]
        mass = row['mass']
        self.assertTrue(mass['oneWillingCreaturePerCasterLevel'])
        self.assertEqual(mass['allWithinFt'], 30)
        self.assertTrue(mass['allTakeTheSameKindOfAnimalForm'])
        self.assertTrue(row['usesTheAlternateFormSpecialAbility'])
        self.assertEqual(row['hitDiceCap'], 20)
        self.assertTrue(row['typeAndSubtypeRemainTheSame'])
        self.assertEqual(row['dismissal']['individualResume']['action'],
                         'full-round')
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_polymorph_any_object(self):
        row = EFFECTS['polymorph-any-object'][0]
        self.assertEqual(row['operation'], 'polymorph-any-object')
        self.assertIn('100 cu. ft./level', row['targetLimit'])
        factor = row['durationFactor']
        self.assertEqual([(inc['when'], inc['increase']) for inc in
                          factor['increases']],
                         [('same kingdom (animal, vegetable, mineral)', 5),
                          ('same class (mammals, fungi, metals, etc.)', 2),
                          ('same size', 2),
                          ('related (twig is to tree, wolf fur is to wolf, '
                           'etc.)', 2),
                          ('same or lower Intelligence', 2)])
        self.assertEqual(factor['durationTable'][0]['example'], 'pebble to human')
        self.assertEqual(factor['durationTable'][-1]['duration'], 'permanent')
        self.assertTrue(row['grantsTheIntelligenceScoreOfTheNewForm'])
        self.assertEqual(len(row['cannot']['createGreatIntrinsicValue']), 8)
        self.assertIn('baleful-polymorph', row['duplicates'])
        self.assertIn('transmute-rock-to-mud', row['duplicates'])
        self.assertIsNone(row['duration'])

    def test_reduce_animal(self):
        row = EFFECTS['reduce-animal'][0]
        self.assertEqual(row['operation'], 'size-change')
        self.assertEqual((row['steps'], row['requiresCreatureType']),
                         (-1, 'animal'))
        self.assertEqual(row['sizeAbilityAdjustments'], {'str': -2, 'dex': 2})
        self.assertEqual(row['bodyWeightMultiplier'], '1/8')
        self.assertEqual(row['attackAndAcBonusFromReducedSize'], 1)
        self.assertTrue(row['naturalAttackDamageReducesWithTheNewSize'])
        self.assertTrue(row['reducedItemsRevertWhenTheyLeaveTheCreaturesPossession'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))


class MovementBuffTest(unittest.TestCase):
    """Blink, feather fall, gaseous form, water walk, wind walk."""

    def test_blink_ladder(self):
        row = EFFECTS['blink'][0]
        self.assertEqual(row['operation'], 'blink')
        defense = row['defense']
        self.assertEqual(defense['physicalAttacks']['missChance'], '50%')
        self.assertTrue(defense['physicalAttacks']['blindFightDoesntHelp'])
        self.assertEqual(defense['attacksStrikingEthereal']['missChance'], '20%')
        self.assertIsNone(defense['attackerSeesAndStrikesEthereal']['missChance'])
        self.assertEqual(defense['targetedSpells']['failChance'], '50%')
        self.assertEqual(defense['areaAttacks']['damage'], 'half')
        offense = row['offense']
        self.assertEqual(offense['yourAttacks']['missChance'], '20%')
        self.assertEqual(offense['yourAttacks']['strikeAsInvisible']['attackBonus'], 2)
        self.assertEqual(offense['yourSpells']['failChance'], '20%')
        self.assertEqual(row['falling']['damage'], 'half')
        self.assertIn('1d6 damage per 5 feet',
                      row['steppingThrough']['each5FtOfSolidMaterial'])
        self.assertEqual(row['speedMultiplier'], 'three-quarters')
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_feather_fall(self):
        row = EFFECTS['feather-fall'][0]
        self.assertEqual(row['fallRateFtPerRound'], 60)
        self.assertTrue(row['noDamageOnLandingWhileTheSpellIsInEffect'])
        self.assertTrue(row['normalFallingResumesWhenTheDurationExpires'])
        self.assertTrue(row['capacity']['oneMediumOrSmallerCreatureOrObjectPerLevel'])
        self.assertTrue(row['casting']['evenWhenItIsntYourTurn'])
        self.assertTrue(row['casting']['countsTowardTheOneQuickenedPerRoundLimit'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_gaseous_form(self):
        row = EFFECTS['gaseous-form'][0]
        self.assertEqual(row['damageReduction'], '10/magic')
        self.assertEqual(row['immuneTo'], ['poison', 'critical hits'])
        self.assertTrue(row['armor']['materialArmorIncludingNaturalIsWorthless'])
        self.assertIn('armor bonuses from force effects', row['armor']['stillApplies'])
        self.assertTrue(row['cannot']['manipulateObjectsOrActivateItems'])
        self.assertTrue(row['silentStillAndEschewedSpellsStillUsable'])
        self.assertEqual(row['flight'], dict(speedFt=10, maneuverability='perfect'))
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=2,
                                               dismissible=True))

    def test_water_walk(self):
        row = EFFECTS['water-walk'][0]
        self.assertTrue(row['treadsOnAnyLiquidAsIfFirmGround'])
        self.assertIn('even lava', row['surfaces'])
        self.assertTrue(row['moltenLavaStillDamagesFromTheHeat'])
        self.assertIn('60 feet per round',
                      row['castUnderwaterOrSubmerged'])

    def test_wind_walk(self):
        row = EFFECTS['wind-walk'][0]
        self.assertEqual(row['companions']['oneTouchedCreaturePerThreeLevels'], True)
        self.assertEqual(row['flight']['normal']['speedFt'], 10)
        self.assertEqual(row['flight']['withTheMagicalWind']['upToFtPerRound'], 600)
        self.assertEqual(row['formChanges']['eachChangeTakesRounds'], 5)
        self.assertTrue(row['dismissal']['forIndividualWindWalkers'])
        self.assertEqual(row['lastMinute']['totalFt'], 600)
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))


class StateBuffTest(unittest.TestCase):
    """Sensory grants and the planar-shifted states."""

    def test_darkvision(self):
        row = EFFECTS['darkvision'][0]
        self.assertEqual(row['operation'], 'senses')
        self.assertEqual(row['darkvision']['rangeFt'], 60)
        self.assertTrue(row['darkvision']['blackAndWhiteOnly'])
        self.assertTrue(row['darkvision']['doesNotSeeInMagicalDarkness'])
        self.assertTrue(row['permanency'])

    def test_glibness(self):
        row = EFFECTS['glibness'][0]
        self.assertEqual(row['operation'], 'conditional-bonus')
        self.assertEqual((row['skill'], row['bonus']), ('bluff', 30))
        self.assertIn('not feinting', row['appliesOnlyTo'])
        check = row['magicalLieDetection']['vsEffectsThatDetectLiesOrForceTruth']
        self.assertEqual(check['casterLevelCheck']['dc'], '15 + your caster level')
        self.assertIn('unstated in the source', row['sourceNote'])

    def test_pass_without_trace(self):
        row = EFFECTS['pass-without-trace'][0]
        self.assertTrue(row['leavesNeitherFootprintsNorScent'])
        self.assertIn('nonmagical means', row['trackingImpossible'])

    def test_the_ethereal_pair_share_the_base_state(self):
        jaunt = EFFECTS['ethereal-jaunt'][0]
        ness = EFFECTS['etherealness'][0]
        for row in (jaunt, ness):
            self.assertEqual(row['operation'], 'ethereal-shift')
            self.assertTrue(row['ethereal']['invisible'])
            self.assertEqual(row['ethereal']['moveInAnyDirection']
                             ['speedMultiplier'], 'half')
            self.assertEqual(row['ethereal']['materialSightAndHearingLimitedToFt'],
                             60)
            self.assertIn('1d6 per 5 feet', row['endingInsideAMaterialObject']
                          ['damage'])
        self.assertTrue(ness['companions']['besidesYourselfOnePerThreeCasterLevels'])
        self.assertIn('return to material existence', ness['whenTheSpellExpires'])
        self.assertEqual(jaunt['duration'], dict(unit='round', perCasterLevel=1,
                                                 dismissible=True))

    def test_time_stop(self):
        row = EFFECTS['time-stop'][0]
        self.assertEqual(row['operation'], 'time-stop')
        self.assertEqual(row['apparentRounds'], '1d4+1')
        self.assertTrue(row['otherCreaturesSeemFrozen']
                        ['invulnerableToYourAttacksAndSpells'])
        self.assertTrue(row['cannotMoveOrHarmItemsHeldCarriedOrWornByCreaturesStuckInNormalTime'])
        self.assertTrue(row['canAffectAnyItemNotInAnotherCreaturesPossession'])
        self.assertTrue(row['undetectableWhileItLasts'])
        self.assertTrue(row['cannotEnterAnAntimagicField']['whileUnderTheEffect'])
        self.assertIsNone(row['duration'])

    def test_meld_into_stone(self):
        row = EFFECTS['meld-into-stone'][0]
        self.assertIn('100 pounds of nonliving gear', row['melds'])
        damage = row['damage']
        self.assertEqual(damage['partialDestructionThatYouNoLongerFit']['damage'],
                         '5d6')
        self.assertEqual(damage['completeDestruction']['slainInstantlyUnless']
                         ['save']['dc'], 18)
        self.assertEqual(row['expiryOrDispel']['damage'], '5d6')
        spells = row['spellsCastOnYourStone']
        self.assertEqual(spells['stoneShape']['damage'], '3d6')
        self.assertTrue(spells['stoneShape']['doesNotExpel'])
        self.assertTrue(spells['passwall']['expelledWithoutDamage'])

    def test_statue_and_tree_shape(self):
        statue = EFFECTS['statue'][0]
        self.assertEqual(statue['hardness'], 8)
        self.assertTrue(statue['retainsItsOwnHitPoints'])
        self.assertEqual(statue['can']['returnActAndReturnInstantly']['action'],
                         'free action')
        tree = EFFECTS['tree-shape'][0]
        self.assertEqual(tree['gains']['naturalArmorBonus'], 10)
        self.assertEqual((tree['effectiveDexterityScore'], tree['speedFt']),
                         (0, 0))
        self.assertTrue(tree['immuneToCriticalHits'])
        self.assertEqual(tree['dismissal']['freeActionInsteadOfStandard'], True)
        self.assertIn('unstated in the source', tree['sourceNote'])


class TransmutationSliceAccountingTest(unittest.TestCase):
    """19 more Transmutation spells typed; the school continues."""

    def test_the_polymorph_family_is_typed(self):
        for sid in ('polymorph', 'shapechange', 'animal-shapes',
                    'polymorph-any-object', 'reduce-animal'):
            self.assertIn(sid, EFFECTS, sid)

    def test_the_personal_buffs_are_typed(self):
        for sid in ('blink', 'darkvision', 'feather-fall', 'gaseous-form',
                    'glibness', 'pass-without-trace', 'water-walk', 'wind-walk',
                    'ethereal-jaunt', 'etherealness', 'time-stop',
                    'meld-into-stone', 'statue', 'tree-shape'):
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
