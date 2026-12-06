"""The Illusion Glamer closer — 9 spells against SPELLBOOK.txt prose.

False vision's scry falsifier, hallucinatory terrain and mirage arcana
on the shared terrain-glamer shape, Leomund's trap, magic mouth's
trigger grammar, screen, the seeming/veil group-appearance pair, and
zone of silence. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class FalseVisionTest(unittest.TestCase):
    """The scry falsifier."""

    def test_false_vision(self):
        row = EFFECTS['false-vision'][0]
        self.assertEqual(row['operation'], 'scry-falsifier')
        image = (row['anyDivinationScryingSpell']['usedToViewAnythingWithinTheArea']
                 ['insteadReceives']['aFalseImage'])
        self.assertTrue(image['asTheMajorImageSpell'])
        self.assertTrue(image['definedByYou']['atTheTimeOfCasting'])
        self.assertTrue(row['whileYouArentConcentrating']
                        ['theImageRemains']['static'])
        self.assertIn('jade worth at least 250 gp', row['arcaneMaterial'])
        self.assertEqual(row['duration']['unit'], 'hour')


class TerrainGlamerTest(unittest.TestCase):
    """Hallucinatory terrain and mirage arcana."""

    def test_the_shared_shape(self):
        for sid in ('hallucinatory-terrain', 'mirage-arcana'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'terrain-glamer', sid)
            self.assertTrue(row['makesNaturalTerrain']
                            ['lookSoundAndSmellLike']
                            ['someOtherSortOfNaturalTerrain'])
            self.assertTrue(row['structuresEquipmentAndCreatures']
                            ['withinTheArea']['areNot']['hidden'])
            self.assertIn('stone, a twig', row['material'])
            self.assertEqual(row['saveMode'], 'disbelief')

    def test_mirage_arcana_delta(self):
        row = EFFECTS['mirage-arcana'][0]
        self.assertTrue(row['enablesYouToMake']['anyArea']['appearToBe']
                        ['somethingOtherThanItIs'])
        self.assertEqual(row['theIllusion']['includes'],
                         ['audible', 'visual', 'tactile', 'olfactory'])
        self.assertTrue(row['unlikeHallucinatoryTerrain']['theSpell']
                        ['canAlter']['theAppearanceOfStructures'])
        self.assertTrue(row['still']['cantDisguiseConcealOrAddCreatures'])
        self.assertIn('20-ft. cube', row['targetRange'])

    def test_hallucinatory_terrain_area(self):
        row = EFFECTS['hallucinatory-terrain'][0]
        self.assertEqual(row['duration']['perCasterLevel'], 2)


class LeomundsTrapTest(unittest.TestCase):
    """The false trap."""

    def test_leomunds_trap(self):
        row = EFFECTS['leomunds-trap'][0]
        self.assertEqual(row['operation'], 'false-trap')
        self.assertTrue(row['makesALockOrOtherSmallMechanism']
                        ['seemToBeTrapped']['toAnyoneWhoCanDetectTraps'])
        self.assertEqual(row['anyCharacterAbleToDetectTraps']
                         ['isCertainARealTrapExists']['percentage'], 100)
        self.assertTrue(row['theEffectIsIllusory']['nothingHappensIf']
                        ['theTrap']['isSprung'])
        self.assertIn('frighten away thieves', row['primaryPurpose'][0])
        self.assertEqual(row['castingFailsIf']
                         ['anotherLeomundsTrapIsActiveWithinFt'], 50)
        self.assertIn('iron pyrite', row['material'])
        self.assertEqual(row['duration']['kind'], 'permanent')


class MagicMouthTest(unittest.TestCase):
    """The trigger grammar."""

    def test_magic_mouth(self):
        row = EFFECTS['magic-mouth'][0]
        self.assertEqual(row['operation'], 'triggered-mouth')
        message = row['theMessage']
        self.assertTrue(message['twentyFiveWordsOrFewer'])
        self.assertEqual(message['deliverableOver'],
                         'a period of 10 minutes')
        self.assertEqual(row['theMouthCannot'],
                         ['utter verbal components', 'use command words',
                          'activate magical effects'])
        self.assertTrue(row['itDoes']['moveAccordingTo']
                        ['theWordsArticulated'])
        trigger = row['triggerRules']
        self.assertTrue(trigger['onlyVisualAndAudibleTriggers'])
        self.assertTrue(trigger['reactTo']['whatAppearsToBeTheCase'])
        self.assertTrue(trigger['disguisesAndIllusions']['canFoolThem'])
        self.assertTrue(trigger['normalDarkness']['doesNotDefeat']
                        ['aVisualTrigger'])
        self.assertTrue(trigger['magicalDarknessOrInvisibility']
                        ['defeats']['aVisualTrigger'])
        self.assertTrue(trigger['silentMovementOrMagicalSilence']
                        ['defeats']['anAudibleTrigger'])
        self.assertTrue(trigger['cannotDistinguish']['alignment'])
        self.assertEqual(trigger['cannotDistinguish']['exceptBy'],
                         {'externalGarb': True})
        self.assertEqual(row['triggerRangeLimit']['ftPerCasterLevel'], 15)
        self.assertEqual(row['triggerRangeLimit']['example']
                         ['a6thLevelCaster']['canCommand']
                         ['triggersAsFarAs'], 90)
        self.assertEqual(row['saveQualifier'], 'object')
        self.assertIn('honeycomb', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class ScreenTest(unittest.TestCase):
    """The scry screen."""

    def test_screen(self):
        row = EFFECTS['screen'][0]
        self.assertEqual(row['operation'], 'scry-screen')
        self.assertTrue(row['combinesSeveralElements']['toCreate']
                        ['aPowerfulProtection']['from'] ==
                        ['scrying', 'direct observation'])
        self.assertTrue(row['whenCasting']['youDictate']
                        ['whatWillAndWillNotBeObserved'])
        self.assertTrue(row['onceTheConditionsAreSet']
                        ['theyCannotBeChanged'])
        scry = row['attemptsToScryTheArea']
        self.assertTrue(scry['automaticallyDetect']['theImage']
                        ['statedByYou'])
        self.assertTrue(scry['noSaveAllowed'])
        self.assertTrue(row['directObservation']['mayAllowASave']
                        ['asPerANormalIllusion'])
        self.assertTrue(row['evenEnteringTheArea']
                        ['doesNotCancelTheIllusion'])
        self.assertEqual(row['duration'], dict(unit='hour', amount=24))


class SeemingVeilPairTest(unittest.TestCase):
    """The group-appearance pair."""

    def test_the_shared_base(self):
        for sid in ('seeming', 'veil'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'group-appearance-glamer',
                             sid)
            self.assertEqual(row['saveType'], 'will')
            self.assertTrue(row['spellResistance'])

    def test_seeming(self):
        row = EFFECTS['seeming'][0]
        self.assertTrue(row['makesYourself']
                        ['includingClothingArmorWeaponsAndEquipment']
                        ['lookDifferent'])
        self.assertEqual(row['disguiseBonus']['disguiseCheckBonus'], 10)
        self.assertTrue(row['exceptThatYouCanChangeTheAppearanceOf']
                        ['otherPeople'])
        self.assertTrue(row['affectedCreatures']
                        ['resumeTheirNormalAppearances']['ifSlain'])
        self.assertEqual(row['unwillingTargets']['canNegate']
                         ['theSpellsEffectOnThem']['by'],
                         ['making Will saves', 'with spell resistance'])
        self.assertIn('one creature per two levels', row['targetRange'])
        self.assertEqual(row['duration'], dict(unit='hour', amount=12,
                                               dismissible=True))

    def test_veil(self):
        row = EFFECTS['veil'][0]
        self.assertTrue(row['instantlyChanges']
                        ['theAppearanceOfTheSubjects']['thenMaintains']
                        ['thatAppearance']['forTheSpellsDuration'])
        self.assertTrue(row['youCanMakeTheSubjects']
                        ['appearToBeAnythingYouWish'])
        self.assertTrue(row['theSubjects']['lookFeelAndSmellJustLike']
                        ['theCreaturesTheSpellMakesThemResemble'])
        self.assertEqual(row['givesYouABonusOnTheCheck'], 10)
        interactors = row['thoseWhoInteract']
        self.assertTrue(interactors['canAttempt']['willDisbeliefSaves']
                        ['toSeeThrough']['theGlamer'])
        self.assertTrue(interactors['butSpellResistance']['doesntHelp'])
        self.assertEqual(row['duration']['unit'], 'hour')


class ZoneOfSilenceTest(unittest.TestCase):
    """The private conversation zone."""

    def test_zone_of_silence(self):
        row = EFFECTS['zone-of-silence'][0]
        self.assertEqual(row['operation'], 'sound-manipulation-zone')
        self.assertTrue(row['manipulates']['soundWaves']
                        ['inYourImmediateVicinity'])
        self.assertTrue(row['youAndThoseWithinTheArea']
                        ['canConverseNormally'])
        outside = row['noOneOutside']
        self.assertEqual(outside['canHear'],
                         ['your voices', 'any other noises from within'])
        self.assertEqual(outside['including'],
                         ['language-dependent spell effects',
                          'sonic spell effects'])
        self.assertTrue(row['theEffect']['centeredOnYou'])
        self.assertTrue(row['theEffect']['movesWithYou'])
        self.assertTrue(row['anyoneWhoEnters']['immediatelyBecomes']
                        ['subjectToItsEffects'])
        self.assertTrue(row['note']['aSuccessfulSpotCheck']['toReadLips']
                        ['canStillReveal']['whatsSaidInside']
                        ['aZoneOfSilence'])
        self.assertIn('review', row['fieldNote'])


class IllusionSliceAccountingTest(unittest.TestCase):
    """28 Illusion typed, 14 remain (Shadow 8, Phantasm 5, mislead's
    kin in Figment are done); the schools stay shut."""

    def test_the_glamer_closer_is_typed(self):
        for sid in ('false-vision', 'hallucinatory-terrain',
                    'leomunds-trap', 'magic-mouth', 'mirage-arcana',
                    'screen', 'seeming', 'veil', 'zone-of-silence'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('conjuration', 'necromancy', 'transmutation',
                       'divination', 'abjuration', 'evocation',
                       'enchantment'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
