"""Shadow and Phantasm — the Illusion school's closer — vs SPELLBOOK.txt.

The shadow-conjuration/shadow-evocation families with their reality
fractions, shadow walk's shunting ladder, project image's borrowed
senses, simulacrum's partial duplicate, the phantasmal killer pair,
and the dream/nightmare/illusory-script trio. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class ShadowConjurationFamilyTest(unittest.TestCase):
    """One-fifth real, scaling to four-fifths for shades."""

    def test_the_shared_base(self):
        for sid in ('shadow-conjuration', 'shadow-conjuration-greater',
                    'shades'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'shadow-illusion', sid)
            self.assertTrue(row['believers']['affectedAtFullStrength'])
            self.assertEqual(row['disbelievingCreatures']
                             ['takeOnlyFractionDamage']['fraction'], 0.2,
                             sid)
            self.assertTrue(row['simulatedSave']
                            ['anAffectedCreatureIsAlsoAllowed']
                            ['anySaveTheSimulatedSpellAllows'])
            self.assertEqual(row['simulatedSave']['butTheSaveDcIsSetAccordingTo']
                             ['thisSpellsLevel'], 5)
            self.assertTrue(row['objectsAutomaticallySucceed']
                            ['onTheirWillSaves']['againstThisSpell'])
            self.assertEqual(row['shadowCreature']['acBonuses'],
                             {'oneFifthAsLarge': True})
            self.assertEqual(row['duration'], None)

    def test_the_conjuration_ladder(self):
        self.assertEqual(EFFECTS['shadow-conjuration'][0]['mimics']
                         ['anySorcererOrWizard']
                         ['conjurationSummoningOrCreation']
                         ['spellOfLevelOrLower'], 3)
        greater = EFFECTS['shadow-conjuration-greater'][0]
        self.assertEqual(greater['mimics']['anySorcererOrWizard']
                         ['conjurationSummoningOrCreation']
                         ['spellOfLevelOrLower'], 6)
        self.assertEqual(greater['againstNonbelievers']['damageFraction'],
                         0.6)
        shades = EFFECTS['shades'][0]
        self.assertEqual(shades['mimics']['sorcererAndWizard']
                         ['conjuration']['spellsOfLevelOrLower'], 8)
        self.assertEqual(shades['againstNonbelievers']['damageFraction'],
                         0.8)
        self.assertEqual(shades['againstNonbelievers']
                         ['nondamagingEffectsPercentLikely'], 80)

    def test_the_evocation_ladder(self):
        base = EFFECTS['shadow-evocation'][0]
        self.assertEqual(base['taps']['energyFromThePlaneOfShadow']
                         ['toCast']['aQuasiRealIllusoryVersion']['of']
                         ['aSorcererOrWizardEvocationSpell']
                         ['ofLevelOrLower'], 4)
        self.assertTrue(base['againstDisbelievers']['theyHave']
                        ['noEffect'])
        greater = EFFECTS['shadow-evocation-greater'][0]
        self.assertEqual(greater['enablesYouToCreate']
                         ['partiallyRealIllusoryVersions']
                         ['ofSorcererOrWizardEvocationSpellsOfLevelOrLower'],
                         7)
        self.assertEqual(greater['ifRecognizedAsGreaterShadowEvocation']
                         ['aDamagingSpellDealsOnlyFractionDamage']
                         ['fraction'], 0.6)


class ShadowWalkTest(unittest.TestCase):
    """The Plane of Shadow shortcut."""

    def test_shadow_walk(self):
        row = EFFECTS['shadow-walk'][0]
        self.assertEqual(row['operation'], 'shadow-travel')
        self.assertEqual(row['inTheRegionOfShadow']['moveAt'],
                         '50 miles per hour')
        shunt = row['whenTheSpellEffectEnds']['youAreShunted']
        self.assertEqual(shunt['feet'], '1d10x100')
        self.assertEqual(shunt['ifWithinASolidObject']['shunted'],
                         '1d10x1,000 feet in the same direction')
        self.assertTrue(shunt['ifStillWithinASolidObject']
                        ['theStrainRendersEachCreature']['fatigued']
                        ['noSave'])
        self.assertEqual(row['planeBorderTransit']['requires']
                         ['theTransitOfThePlaneOfShadow']['duration'],
                         '1d4 hours')
        self.assertTrue(row['unwillingCreatures']['receive']
                        ['aWillSavingThrow']['negatingTheEffect']
                        ['ifSuccessful'])
        self.assertIn('scouting', row['blurringOfReality']
                      ['impossibleToJudgeDistances']
                      ['makingTheSpellVirtuallyUselessFor'])


class ProjectImageTest(unittest.TestCase):
    """The quasi-real double."""

    def test_project_image(self):
        row = EFFECTS['project-image'][0]
        self.assertEqual(row['operation'], 'projected-image')
        self.assertTrue(row['theProjectedImage']
                        ['looksSoundsAndSmellsLikeYou'])
        self.assertTrue(row['theProjectedImage']['isIntangible'])
        redirect = row['theProjectedImage']['mimicsYourActions']
        self.assertTrue(redirect['includingSpeech'])
        self.assertEqual(redirect['unlessYouDirectIt']['toActDifferently']
                         ['actionCost'], 'move action')
        self.assertTrue(row['senses']['canSeeThroughItsEyes']
                        ['andHearThroughItsEars']['asIfYouWere']
                        ['standingWhereItIs'])
        self.assertEqual(row['whileUsingItsSenses']['yourBody']
                         ['isConsidered'], ['blinded', 'deafened'])
        self.assertTrue(row['spellOrigin']['anySpellYouCast']
                        ['whoseRangeIsTouchOrGreater']
                        ['canOriginateFrom']['theProjectedImage'])
        self.assertEqual(row['lineOfEffect']['brokenBy'],
                         ['dimension door', 'teleport', 'plane shift',
                          'a similar spell that breaks your line of '
                          'effect'])
        self.assertTrue(row['objects']['affectedByTheProjectedImage']
                        ['asIfTheyHadSucceededOn']['theirWillSave'])
        self.assertIn('doll', row['material'])


class SimulacrumTest(unittest.TestCase):
    """The partial duplicate."""

    def test_simulacrum(self):
        row = EFFECTS['simulacrum'][0]
        self.assertEqual(row['operation'], 'partial-duplicate')
        self.assertEqual(row['theDuplicate']['hasOnly']
                         ['fractionOfLevelsOrHitDice']['fraction'], 0.5)
        self.assertTrue(row['cantCreate']['aSimulacrumOf']
                        ['aCreatureWhoseHitDiceOrLevels']
                        ['exceedTwiceYourCasterLevel'])
        detect = row['detection']['aCreatureFamiliarWithTheOriginal']
        self.assertEqual(detect['mightDetect']['theRuse']
                         ['withASuccessfulSpotCheck']['opposedBy'],
                         {'theCastersDisguiseCheck': True})
        self.assertTrue(detect['mightDetect']['theRuse']
                        ['orADc20SenseMotiveCheck'])
        self.assertTrue(row['underYourAbsoluteCommand']['atAllTimes'])
        self.assertTrue(row['noAbilityToBecomeMorePowerful']
                        ['cannotIncrease']['itsLevelOrAbilities'])
        self.assertTrue(row['reducedToZeroHitPointsOrDestroyed']
                        ['revertsTo']['snowAndMelts']
                        ['instantlyIntoNothingness'])
        self.assertIn('100 gp per hit point', row['repair']['requires'])
        self.assertIn('100 XP per HD', row['xpCost'])
        self.assertEqual(row['duration'], {'kind': 'instantaneous'})


class PhantasmalKillerPairTest(unittest.TestCase):
    """Fear made lethal."""

    def test_phantasmal_killer(self):
        row = EFFECTS['phantasmal-killer'][0]
        self.assertEqual(row['operation'], 'phantasmal-killer')
        self.assertTrue(row['onlyTheSpellsSubject']['canSee']
                        ['thePhantasmalKiller'])
        self.assertTrue(row['theTargetFirstGets']['aWillSave']
                        ['toRecognize']['theImage']['asUnreal'])
        self.assertTrue(row['ifThatSaveFails']['theSubjectMustSucceedOn']
                        ['aFortitudeSave']['orDieFrom']['fear'])
        self.assertEqual(row['evenIfTheFortitudeSaveIsSuccessful']
                         ['theSubjectTakes']['pointsOfDamage']['dice'],
                         '3d6')
        self.assertTrue(row['helmOfTelepathy']['ifTheSubjectSucceedsInDisbelieving']
                        ['theBeast']['canBeTurnedUponYou'])
        self.assertEqual(row['saveType'], 'will')
        self.assertEqual(row['duration'], {'kind': 'instantaneous'})

    def test_weird(self):
        row = EFFECTS['weird'][0]
        self.assertEqual(row['operation'], 'phantasmal-killer')
        self.assertTrue(row['canAffect']['moreThanOneCreature'])
        self.assertTrue(row['onlyTheAffectedCreaturesSee']
                        ['thePhantasmalCreatures']['attackingThem'])
        fort = row['ifASubjectsFortitudeSaveSucceeds']['itStillTakes']
        self.assertEqual(fort['pointsOfDamage']['dice'], '3d6')
        self.assertEqual(fort['andIsStunned']['rounds'], 1)
        self.assertEqual(row['ifASubjectsFortitudeSaveSucceeds']
                         ['theSubjectAlsoTakes']
                         ['temporaryStrengthDamage']['dice'], '1d4')
        self.assertIn('30 ft. apart', row['targetRange'])


class DreamNightmareScriptTest(unittest.TestCase):
    """Phantasms that reach across sleep and parchment."""

    def test_dream(self):
        row = EFFECTS['dream'][0]
        self.assertEqual(row['operation'], 'dream-message')
        self.assertTrue(row['oneWay']['theRecipientCannot'])
        self.assertTrue(row['theMessage']['rememberedPerfectlyUponWaking'])
        self.assertTrue(row['whileInTheTrance']['defenseless']
                        ['alwaysFails']['anySavingThrow'])
        self.assertEqual(row['nonSleepersOrNonDreamers']
                         ['cannotBeContacted']['suchAs'],
                         {'elves': True, 'butNot': {'halfElves': True}})
        self.assertEqual(row['duration'], None)

    def test_nightmare(self):
        row = EFFECTS['nightmare'][0]
        self.assertEqual(row['operation'], 'nightmare-vision')
        self.assertEqual(row['theNightmare']['causes']['damage']['dice'],
                         '1d10')
        self.assertTrue(row['theNightmare']['leavesTheSubject']
                        ['fatigued'])
        self.assertEqual(row['theNightmare']['leavesTheSubject']
                         ['unableToRegainArcaneSpellsFor'],
                         'the next 24 hours')
        mods = row['saveDifficulty']
        self.assertEqual(mods['knowledge']['familiar'], -5)
        self.assertEqual(mods['knowledge']['none'], 10)
        self.assertEqual(mods['connection']['bodyPartLockOfHairBitOfNail'],
                         -10)
        self.assertEqual(row['dispelEvil']['castOnTheSubjectWhileYouAreCasting']
                         ['causesYouToBeStunned']
                         ['minutesPerCasterLevelOfTheDispelEvil'], 10)
        self.assertTrue(row['immuneCreatures']['whoDontSleepOrDream']
                        ['suchAs']['elves'])

    def test_illusory_script(self):
        row = EFFECTS['illusory-script'][0]
        self.assertEqual(row['operation'], 'illusory-writing')
        self.assertTrue(row['onlyDesignatedReaders']
                        ['designatedAtTheTimeOfCasting']
                        ['canReadTheWriting'])
        self.assertTrue(row['unauthorizedReader']['attemptingToReadTriggers']
                        ['aPotentIllusoryEffect']['andMustMakeASavingThrow'])
        self.assertEqual(row['onFailure']['subjectTo']
                         ['aSuggestionImplantedInTheScript']['lastsOnly'],
                         '30 minutes')
        self.assertEqual(row['theHiddenMessageReadableBy']
                         ['theCombinationOf'],
                         ['true seeing', 'read magic or comprehend '
                          'languages'])
        self.assertEqual(row['castingTime']['dependsOnMessageLength']
                         ['alwaysAtLeast'], '1 minute')
        self.assertIn('lead-based ink', row['material'])


class IllusionSchoolCompleteTest(unittest.TestCase):
    """Every Illusion spell is typed; only Universal remains."""

    def test_the_school_is_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in spells.items()
                   if 'Illusion' in (s.get('schoolFull') or '')
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [], f'Illusion reopened: {untyped}')

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('conjuration', 'necromancy', 'transmutation',
                       'divination', 'abjuration', 'evocation',
                       'enchantment'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')

    def test_universal_typed_in_the_finale(self):
        for sid in ('arcane-mark', 'limited-wish', 'permanency',
                    'prestidigitation', 'wish'):
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
