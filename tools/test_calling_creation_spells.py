"""The Conjuration (Calling) family and the Creation neighbors typed after
the Summoning school.

The calling family works extraplanar arrivals that are NOT registry summons:
gate opens a two-mode portal (planar travel or a 1,000-XP calling), the
binding trio traps a named being for a compelled service, and the ally trio
buys the deity's own vassals at the prose's per-HD payment schedule. The
rows are adjudicate-only (`duration=False`: their durations ride the mode
data — gate's concentration, the binding's daring, the ally's bargained
task). The Creation neighbors — phantom steed, shambler, unseen servant —
close the remaining creature-and-force conjurations the summon system
reaches for: shambler rides the summon-creature operation against the
freshly transcribed `animalsById['shambling-mound']` with the spell's own
11-Hit-Dice override, phantom steed and unseen servant keep their derived
1-hour-per-level durations. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
    from . import organize_core
except ImportError:
    from core_cache import load_core
    import organize_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
COMPANIONS = CORE['companions']


class GateTest(unittest.TestCase):
    """The two-mode portal spell."""

    def setUp(self):
        self.row = EFFECTS['gate'][0]

    def test_the_operation_is_adjudicate_only(self):
        self.assertEqual(self.row['operation'], 'gate')
        self.assertIsNone(self.row['duration'])

    def test_the_planar_travel_mode(self):
        mode = next(m for m in self.row['modes'] if m['mode'] == 'planar-travel')
        self.assertTrue(mode['isCreationEffect'])
        self.assertEqual(mode['openingDiameterFt'],
                         dict(minimum=5, maximum=20, casterChooses=True))
        self.assertTrue(mode['travelInEitherDirection'])
        self.assertTrue(mode['twoDimensionalWindowWithFrontAndBack'])
        self.assertTrue(mode['opensPreciselyWhereDesired'])
        self.assertTrue(mode['cannotOpenToTheSamePlane'])
        self.assertTrue(mode['planarRulersCanPreventOpeningInTheirPresenceOrDemesne'])
        self.assertTrue(mode['heldOpenOnlyWhileConcentrating'])

    def test_the_calling_mode(self):
        mode = next(m for m in self.row['modes'] if m['mode'] == 'calling')
        self.assertTrue(mode['isCallingEffect'])
        self.assertEqual(mode['xpCost'], 1000)
        self.assertTrue(mode['pullsNamedBeingOrKindThroughWillingOrUnwilling'])
        self.assertTrue(mode['deitiesAndUniqueBeingsNotCompelled'])
        self.assertTrue(mode['severalCreaturesControlledWhileHdTotalAtMostCasterLevel'])
        self.assertTrue(mode['singleCreatureControlledWhileHdAtMostTwiceCasterLevel'])
        self.assertTrue(mode['deitiesAndUniqueBeingsNeverControlled'])
        self.assertTrue(mode['uncontrolledBeingActsAsItPleasesAndMayReturnHomeAnytime'])
        self.assertTrue(mode['immediateTasksWithinOneRoundPerCasterLevelCostNothing'])
        self.assertTrue(mode['longerServicesRequireAFairTrade']
                        ['seeLesserPlanarAllyForAppropriateRewards'])
        self.assertTrue(mode['longerServicesRequireAFairTrade']
                        ['failureToFulfillThePromiseSubjectsYouToTheCreatureOrItsLiege'])

    def test_the_alignment_descriptor_note(self):
        self.assertTrue(self.row['spellTakesTheCalledCreaturesAlignmentType'])


class PlanarBindingTest(unittest.TestCase):
    """The binding trio: one machinery, three Hit Dice tiers."""

    def test_the_three_tiers_differ_only_in_hit_dice(self):
        rows = [EFFECTS[sid][0] for sid in
                ('planar-binding-lesser', 'planar-binding', 'planar-binding-greater')]
        self.assertEqual([row['hitDiceMaximum'] for row in rows], [6, 12, 18])
        machines = [{k: v for k, v in row.items()
                     if k not in ('id', 'hitDiceMaximum', 'source')} for row in rows]
        self.assertEqual(len({str(m) for m in machines}), 1)
        for row in rows:
            self.assertEqual(row['operation'], 'planar-binding')
            self.assertIsNone(row['duration'])

    def test_the_trap_requirements(self):
        trap = EFFECTS['planar-binding-lesser'][0]['trap']
        self.assertTrue(trap['requiresAMagicCircleSpellFocusedInwardWithinRange'])
        self.assertTrue(trap['creatureKindMustBeKnownAndStated'])
        self.assertTrue(trap['specificIndividualRequiresItsProperName'])

    def test_the_call_and_its_resistance_quirk(self):
        call = EFFECTS['planar-binding-lesser'][0]['call']
        self.assertEqual(call['save'], dict(type='will', negates=True,
                                            onSaved='the creature resists the spell'))
        self.assertTrue(call['spellResistanceDoesNotPreventTheCall'])
        self.assertTrue(call['drawnToTheTrapOnFailedSave'])

    def test_the_three_escape_methods_once_per_day(self):
        escape = EFFECTS['planar-binding'][0]['escape']
        self.assertTrue(escape['eachMethodOncePerDay'])
        self.assertTrue(escape['spellResistancePittedAgainstCasterLevelCheck'])
        self.assertTrue(escape['dimensionalTravel'])
        self.assertEqual(escape['charismaCheckDc'],
                         '15 + 1/2 caster level + Cha modifier')
        self.assertTrue(escape['dimensionalAnchorPreventsDimensionalTravelEscape'])
        self.assertTrue(escape['aCallingDiagramMakesTheTrapMoreSecure'])

    def test_the_service_bargain(self):
        service = EFFECTS['planar-binding-greater'][0]['service']
        self.assertTrue(service['compelByDescribingServiceAndOfferingReward'])
        self.assertTrue(service['opposedCharismaChecks'])
        self.assertEqual(service['casterCheckBonus']['minimum'], 0)
        self.assertEqual(service['casterCheckBonus']['maximum'], 6)
        self.assertEqual(service['newOffersAndBribesCanBeMadeOrReofferedEveryHours'], 24)
        self.assertTrue(service['impossibleDemandsAreNeverAgreedTo'])
        self.assertTrue(service['natural1OnTheCharismaCheckBreaksFree'])
        self.assertTrue(service['completedServiceSendsTheCreatureBackInstantly'])
        self.assertEqual(service['openEndedTask']['maximumDurationDaysPerCasterLevel'], 1)
        self.assertTrue(service['openEndedTask']['creatureGainsAnImmediateChanceToBreakFree'])


class PlanarAllyTest(unittest.TestCase):
    """The ally trio: the deity's vassals at the prose's payment schedule."""

    def test_the_tiers_cap_hd_count_creatures_and_xp(self):
        lesser = EFFECTS['planar-ally-lesser'][0]
        ally = EFFECTS['planar-ally'][0]
        greater = EFFECTS['planar-ally-greater'][0]
        self.assertEqual([row['hitDiceMaximum'] for row in (lesser, ally, greater)],
                         [6, 12, 18])
        self.assertEqual([row['xpCost'] for row in (lesser, ally, greater)],
                         [100, 250, 500])
        self.assertTrue(lesser['calledCreatures']['singleCreatureOnly'])
        self.assertTrue(ally['calledCreatures']
                        ['upToTwoCreaturesOfTheSameKindWhileHdTotalAtMostHitDiceMaximum'])
        self.assertTrue(greater['calledCreatures']
                        ['upToThreeCreaturesOfTheSameKindWhileHdTotalAtMostHitDiceMaximum'])

    def test_the_payment_schedule(self):
        for sid in ('planar-ally-lesser', 'planar-ally', 'planar-ally-greater'):
            schedule = EFFECTS[sid][0]['paymentSchedule']
            self.assertEqual([(tier['taskUpTo'], tier['paymentPerHitDiceGp'])
                              for tier in schedule],
                             [('1 minute per caster level', 100),
                              ('1 hour per caster level', 500),
                              ('one day per caster level', 1000)])

    def test_the_bargain_machinery(self):
        row = EFFECTS['planar-ally'][0]
        self.assertTrue(row['deitySendsAnElementalOrOutsiderOfTheDeitysChoice'])
        self.assertTrue(row['mustBeAbleToCommunicateToBargain'])
        self.assertTrue(row['bargainingTakesAtLeastOneRoundActionsBeginTheRoundAfterArrival'])
        self.assertTrue(row['calledCreatureActuallyDiesWhenKilledUnlikeASummonedCreature'])
        payment = row['payment']
        self.assertTrue(payment['mustBeMadeBeforeTheCreatureAgreesToServe'])
        self.assertTrue(payment['nonhazardousTaskRequiresHalf'])
        self.assertTrue(payment['ethosAlignedTasksMayHalveOrWaivePayment'])
        self.assertTrue(row['atTaskEndTheCreatureReturnsHomeAfterReportingBack'])
        self.assertTrue(row['spellTakesTheCalledCreaturesAlignmentType'])

    def test_the_ally_rows_are_adjudicate_only(self):
        for sid in ('planar-ally-lesser', 'planar-ally', 'planar-ally-greater'):
            self.assertIsNone(EFFECTS[sid][0]['duration'], sid)


class CreationNeighborsTest(unittest.TestCase):
    """The quasi-real mount, the 11-HD plant summons, the mindless force."""

    def test_phantom_steed(self):
        row = EFFECTS['phantom-steed'][0]
        self.assertEqual(row['operation'], 'phantom-steed')
        self.assertEqual(row['armorClass'], 18)
        self.assertEqual(row['hitPoints'], dict(base=7, perCasterLevel=1,
                                                disappearsAtZero=True))
        self.assertEqual((row['speedFtPerCasterLevel'], row['maximumSpeedFt']),
                         (20, 240))
        self.assertEqual(row['carriesRidersWeightPlus']['perCasterLevelPounds'], 10)
        self.assertEqual([power['atCasterLevel'] for power in row['powersByCasterLevel']],
                         [8, 10, 12, 14])
        self.assertIn('air walk', row['powersByCasterLevel'][2]['power'])
        self.assertIn('average maneuverability', row['powersByCasterLevel'][3]['power'])
        self.assertTrue(row['powersIncludeLowerCasterLevelsAbilities'])
        self.assertTrue(row['doesNotFight'])
        self.assertTrue(row['animalsShunItAndRefuseToAttackIt'])
        # The one Creation neighbor whose prose duration derives cleanly.
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_shambler_summons_the_transcribed_mound_at_eleven_hd(self):
        row = EFFECTS['shambler'][0]
        self.assertEqual(row['operation'], 'summon-creature')
        self.assertEqual(row['creatureChoices'],
                         [dict(registry='animalsById', creatureId='shambling-mound')])
        self.assertEqual(row['countDice'], '1d4+2')
        self.assertEqual(row['hitDiceOverride'],
                         dict(hitDice=11, hitPointsFormula='11d8+33',
                              derivation='the spell summons 11-HD mounds; the block advances '
                                         '9-12 HD (Large) with Constitution +3 per HD'))
        self.assertEqual(row['placement'], dict(noTwoMoreThanFtApart=30))
        self.assertTrue(row['willinglyAidInCombatMissionOrAsBodyguards'])
        self.assertTrue(row['dismissible'])
        self.assertEqual(row['durations']['combatMissionOrBodyguardDays'], 7)
        self.assertEqual(row['durations']['guardDutyOnlyMonths'], 7)
        self.assertIn('cannot move outside the spell\u2019s range',
                      row['durations']['guardDutyRestriction'])
        self.assertTrue(row['fireResistanceOnlyIfTerrainIsRainyMarshyOrDamp'])
        self.assertIsNone(row['duration'])

    def test_the_mound_record_the_spell_points_at(self):
        mound = COMPANIONS['animalsById']['shambling-mound']
        self.assertEqual(mound['classification'], 'Large Plant')
        self.assertEqual((mound['hitDice'], mound['challengeRating'],
                          mound['levelAdjustment']), (8, 6, '+6'))
        self.assertEqual(mound['immunities'], ['electricity'])
        self.assertEqual(mound['energyResistance'], {'fire': 10})

    def test_unseen_servant(self):
        row = EFFECTS['unseen-servant'][0]
        self.assertEqual(row['operation'], 'unseen-servant')
        self.assertEqual(row['effectiveStrength'], 2)
        self.assertEqual((row['canLiftPounds'], row['canDragPounds']), (20, 100))
        self.assertEqual(row['noTaskRequiringSkillCheckDcAbove'], 10)
        self.assertTrue(row['noTaskRequiringChecksOnSkillsUnusableUntrained'])
        self.assertEqual(row['speedFt'], 15)
        self.assertTrue(row['cannotAttackInAnyWayNeverAllowedAnAttackRoll'])
        self.assertEqual(row['dissipatesIfItTakesDamage'],
                         dict(pointsFromAreaAttacks=6, getsNoSaves=True))
        self.assertTrue(row['ceasesToExistIfSentBeyondRangeMeasuredFromCurrentPosition'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1))


class CallingFamilyAccountingTest(unittest.TestCase):
    """Every Conjuration (Calling) spell is now typed — the family is closed.
    The Creation school keeps its own remaining slice (the fog walls, the
    object-creation pair, the faithful hound, and friends stay untyped)."""

    def test_the_calling_family_is_fully_typed(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Calling' in s['schoolFull'])
        self.assertEqual(untyped, [])

    def test_this_slices_creation_neighbors_are_typed(self):
        for spell_id in ('phantom-steed', 'shambler', 'unseen-servant'):
            self.assertIn(spell_id, EFFECTS, spell_id)

    def test_the_fail_closed_validator_still_guards_shambler(self):
        rows = {'shambler': [dict(
            operation='summon-creature', applicationMode='adjudicate',
            creatureChoices=[dict(registry='animalsById', creatureId='shambling-mound')])]}
        organize_core.validate_summon_creature_rows(
            rows, animalsById=COMPANIONS['animalsById'])
        rows['shambler'][0]['creatureChoices'][0]['creatureId'] = 'shambling-mound-huge'
        with self.assertRaisesRegex(ValueError, 'unresolvable creature choice'):
            organize_core.validate_summon_creature_rows(
                rows, animalsById=COMPANIONS['animalsById'])


if __name__ == '__main__':
    unittest.main()
