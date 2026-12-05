"""The Evocation force-object family closes: the five Bigby's hands, the
two floating weapons, Tenser's floating disk, the three Otiluke's spheres,
forcecage, wall of force, and wall of ice.

The Bigby's hands share `_bigby_hand` (the interposing-hand base: Large
hand, hit points equal to the caster's undamaged total, AC 20, saves as the
caster, the 2,000-pound push-past slowdown, move-action retargeting) and
differ only in their offense — interpose cover, the forceful bull rush
(+14 with its charging bonus), the grasping grapple (contact +10 / grapple
+4-for-Large, holds without harming), the clenched fist's 1d8+11 strike
with the stun save, and the crushing hand's 2d6+12 lethal constrict. The
floating weapons (spiritual weapon, Mordenkainen's sword) share the
first-strike spell-resistance check and the return-and-hover rules; the
Otiluke's spheres share the damage-immune force trap; the force walls
carry their immunity and bypass lists. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
IDS = ['bigbys-clenched-fist', 'bigbys-crushing-hand', 'bigbys-forceful-hand',
       'bigbys-grasping-hand', 'bigbys-interposing-hand', 'forcecage',
       'mordenkainens-sword', 'otilukes-freezing-sphere', 'otilukes-resilient-sphere',
       'otilukes-telekinetic-sphere', 'spiritual-weapon', 'tensers-floating-disk',
       'wall-of-force', 'wall-of-ice']


class BigbyHandTest(unittest.TestCase):
    """One machinery, five offenses."""

    def test_the_shared_hand_machinery(self):
        for sid in IDS[:5]:
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'bigby-hand', sid)
            self.assertEqual(row['armorClass'], 20, sid)
            self.assertEqual(row['armorClassComponents'], '-1 size, +11 natural')
            self.assertIn('your undamaged hit points', row['hitPointsEqual'])
            self.assertTrue(row['neverProvokesAttacksOfOpportunity'])
            self.assertTrue(row['cannotPushThroughAWallOfForceOrEnterAnAntimagicField'])
            self.assertTrue(row['savingThrowsAsItsCaster'])
            self.assertTrue(row['disintegrateOrASuccessfulDispelMagicDestroysIt'])
            self.assertEqual(row['directingToANewTarget'], 'a move action')
            self.assertEqual(row['pushPast']['creaturesWeighingAtMostPounds'], 2000)
            self.assertEqual(row['pushPast']['slowedTo'], 'half normal speed')

    def test_the_tiers(self):
        self.assertEqual([EFFECTS[s][0]['tier'] for s in IDS[:5]],
                         ['clenched-fist', 'crushing', 'forceful', 'grasping',
                          'interposing'])

    def test_interposing(self):
        row = EFFECTS['bigbys-interposing-hand'][0]
        self.assertEqual(row['providesCoverForYouAgainstThatOpponent']['acBonus'], 4)
        self.assertTrue(row['doesNotPursueAnOpponent'])

    def test_forceful(self):
        push = EFFECTS['bigbys-forceful-hand'][0][
            'pursuesAndPushesAwayTheDesignatedOpponent']
        self.assertEqual(push['bullRushStrengthCheckBonus'], 14)
        self.assertIn('+2 for charging', push['breakdown'])
        self.assertTrue(push['noSpeedLimit'])

    def test_grasping(self):
        grapple = EFFECTS['bigbys-grasping-hand'][0]['grapplesOneOpponent']
        self.assertIn('+10 (Strength 31)', grapple['attackBonusToMakeContact'])
        self.assertIn('+4 for Large instead of -1', grapple['grappleBonus'])
        self.assertTrue(grapple['holdsButDoesNotHarm'])
        bull = EFFECTS['bigbys-grasping-hand'][0]['canAlsoBullRush']
        self.assertEqual(bull['strengthCheckBonus'], 16)

    def test_clenched_fist(self):
        row = EFFECTS['bigbys-clenched-fist'][0]
        self.assertEqual(row['movesAsFarAsFt'], 60)
        self.assertEqual(row['attack']['damage'], '1d8+11')
        self.assertIn('stunned for 1 round', row['attack']['onHit'])
        self.assertIn('+11 (Strength 33)', row['attack']['attackBonus'])
        self.assertEqual(row['canAlsoBullRush']['strengthCheckBonus'], 15)

    def test_crushing(self):
        grapple = EFFECTS['bigbys-crushing-hand'][0]['grapplesLikeBigbysGraspingHand']
        self.assertIn('+12 for Strength 35', grapple['grappleBonus'])
        self.assertEqual(grapple['damageOnEachSuccessfulGrapple'],
                         '2d6+12 (lethal, not nonlethal)')
        self.assertEqual(EFFECTS['bigbys-crushing-hand'][0]
                         ['canAlsoBullRush']['strengthCheckBonus'], 18)

    def test_the_hand_durations_derive(self):
        for sid in IDS[:5]:
            self.assertEqual(EFFECTS[sid][0]['duration'],
                             dict(unit='round', perCasterLevel=1, dismissible=True),
                             sid)


class FloatingWeaponTest(unittest.TestCase):
    """Spiritual weapon and Mordenkainen's sword strike on their own."""

    def test_spiritual_weapon(self):
        row = EFFECTS['spiritual-weapon'][0]
        self.assertEqual(row['operation'], 'spiritual-weapon')
        damage = row['damage']
        self.assertEqual((damage['dice'], damage['pointsPerThreeCasterLevels'],
                          damage['maximumPoints']), ('1d8', 1, 5))
        self.assertTrue(damage['sameThreatRangeAndCriticalMultiplierAsARealWeaponOfItsForm'])
        attack = row['attack']
        self.assertIn('your base attack bonus', attack['bonus'])
        self.assertIn('Wisdom modifier', attack['bonus'])
        self.assertIn('damage reduction', attack['strikesAsASpell'])
        self.assertIn('without the normal miss chance', attack['asAForceEffect'])
        self.assertEqual(row['armorClassAgainstTouchAttacks'], 12)
        self.assertEqual(len(row['affectedBy']), 4)
        self.assertTrue(row['spellResistance']['checkedTheFirstTimeItStrikes'])
        self.assertTrue(row['spellResistance']['ifResistedTheSpellIsDispelled'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_mordenkainens_sword(self):
        row = EFFECTS['mordenkainens-sword'][0]
        self.assertEqual(row['operation'], 'mordenkainens-sword')
        self.assertIn('+3 enhancement', row['attack']['bonus'])
        self.assertEqual((row['damage']['dice'], row['damage']['fixedBonus']),
                         ('4d6', 3))
        self.assertEqual((row['damage']['threatRange'],
                          row['damage']['criticalMultiplier']), ('19-20', 'x2'))
        self.assertEqual(row['armorClass'], 13)
        self.assertIn('+3 deflection', row['armorClassComponents'])
        self.assertTrue(row['attack']['strikesEtherealAndIncorporeal'])
        self.assertIn('a standard action', row['redirection']['eachRoundAfterTheFirst'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_the_redirection_action_differs(self):
        self.assertIn('a move action',
                      EFFECTS['spiritual-weapon'][0]['redirection']
                      ['eachRoundAfterTheFirst'])
        self.assertIn('a standard action',
                      EFFECTS['mordenkainens-sword'][0]['redirection']
                      ['eachRoundAfterTheFirst'])


class OtilukeSphereTest(unittest.TestCase):
    """The force globes: trap, damage immunity, and (telekinetic) motion."""

    def test_resilient_sphere(self):
        row = EFFECTS['otilukes-resilient-sphere'][0]
        self.assertEqual(row['operation'], 'resilient-sphere')
        self.assertEqual(row['sphere']['diameterFtPerCasterLevel'], 1)
        destroy = row['notSubjectToDamageOfAnySortExcept']
        self.assertEqual(len(destroy['destroyers']), 4)
        self.assertTrue(destroy['destroyTheSphereWithoutHarmToTheSubject'])
        self.assertTrue(row['nothingPassesThroughInsideOrOut'])
        self.assertTrue(row['theSubjectCanBreatheNormally'])
        self.assertTrue(row['cannotBePhysicallyMoved']['byPeopleOutside'])
        self.assertEqual(row['save'], dict(type='reflex', negates=True))
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1,
                                               dismissible=True))

    def test_telekinetic_sphere(self):
        row = EFFECTS['otilukes-telekinetic-sphere'][0]
        tk = row['telekinesis']
        self.assertTrue(tk['contentsWeighOneSixteenthOfNormal'])
        self.assertEqual(tk['canLiftAnythingInTheSphereWeighingAtMostPounds'], 5000)
        self.assertEqual(tk['moveByConcentrating']['ftPerRound'], 30)
        self.assertEqual(tk['fallRateFtPerRound'], 60)
        self.assertTrue(tk['tooSlowToDamageContents'])
        self.assertTrue(tk['youCanMoveItEvenIfYouAreInIt'])
        self.assertTrue(row['save']['object'])

    def test_freezing_sphere(self):
        row = EFFECTS['otilukes-freezing-sphere'][0]
        self.assertEqual(row['damage'], dict(energy='cold',
                                             dicePerCasterLevel='1d6',
                                             maximumDice='15d6'))
        self.assertEqual(row['waterElementalCreatures'],
                         dict(dicePerCasterLevel='1d8', maximumDice='15d8'))
        freeze = row['freezesWater']
        self.assertEqual(freeze['depthInches'], 6)
        self.assertIn('maximum 1,500 square feet', freeze['area'])
        self.assertEqual(freeze['breakFree'].count('DC 25'), 2)
        hold = row['holdTheCharge']
        self.assertIn('bursts centered on you', hold['atExpiry'])
        self.assertIsNone(row['duration'])


class ForceWallsTest(unittest.TestCase):
    """Forcecage, wall of force, wall of ice."""

    def test_forcecage(self):
        row = EFFECTS['forcecage'][0]
        self.assertEqual(row['operation'], 'forcecage')
        versions = row['versions']
        self.assertEqual(versions['barredCage']['cubeFt'], 20)
        self.assertEqual(versions['windowlessCell']['cubeFt'], 10)
        self.assertTrue(versions['windowlessCell']['noWayInAndNoWayOut'])
        self.assertTrue(versions['barredCage']['spellsAndBreathWeaponsPassThroughTheGaps'])
        self.assertTrue(row['escape']['teleportationAndAstralTravelWork'])
        self.assertTrue(row['escape']
                        ['theWallsExtendIntoTheEtherealPlaneBlockingEtherealTravel'])
        self.assertTrue(row['resistsDispelMagic'])
        self.assertEqual(len(row['vulnerableTo']), 3)
        self.assertIn('1,500 gp', row['material'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=2,
                                               dismissible=True))

    def test_wall_of_force(self):
        row = EFFECTS['wall-of-force'][0]
        self.assertEqual(row['operation'], 'wall-of-force')
        self.assertTrue(row['immuneToDamageOfAllKinds'])
        self.assertTrue(row['unaffectedByMostSpellsIncludingDispelMagic'])
        self.assertEqual(len(row['destroyedImmediatelyBy']), 4)
        self.assertTrue(row['breathWeaponsAndSpellsCannotPassInEitherDirection'])
        self.assertTrue(row['blocksEtherealCreaturesAsWellAsMaterialOnes'])
        self.assertTrue(row['gazeAttacksCanOperateThroughIt'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_wall_of_ice(self):
        row = EFFECTS['wall-of-ice'][0]
        self.assertEqual(row['operation'], 'wall-of-ice')
        plane = row['versions']['icePlane']
        self.assertEqual(plane['thicknessInchesPerCasterLevel'], 1)
        self.assertEqual(plane['perTenFootSquare']['hitPointsPerInchOfThickness'], 3)
        self.assertEqual(plane['breakThroughStrengthDc'], '15 + caster level')
        self.assertIn('no save', plane['frigidAirAfterBreach'])
        hemisphere = row['versions']['hemisphere']
        self.assertEqual(hemisphere['maximumRadius'], '3 feet + 1 foot per caster level')
        self.assertTrue(hemisphere['doesNotDealDamageToThoseWhoGoThroughABreach'])
        self.assertTrue(row['adjacentCreatures']['aSuccessfulSaveDisruptsTheWallAndTheSpellFails'])
        self.assertIn('full damage to the wall', row['fire'])
        self.assertIn('10 minutes', row['suddenMelting'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1))


class ForceObjectAccountingTest(unittest.TestCase):
    """The force-object family is closed; the Evocation remainder is the
    light family and the odd fixtures."""

    def test_all_14_force_objects_are_typed(self):
        for sid in IDS:
            self.assertIn(sid, EFFECTS, sid)

    def test_the_evocation_remainder(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Evocation' in s['schoolFull'])
        self.assertEqual(untyped, [
            'contingency', 'continual-flame', 'dancing-lights', 'darkness',
            'daylight', 'deeper-darkness', 'earthquake', 'faerie-fire',
            'helping-hand', 'imbue-with-spell-ability', 'invisibility-purge',
            'leomunds-tiny-hut', 'miracle', 'sending'])


if __name__ == '__main__':
    unittest.main()
