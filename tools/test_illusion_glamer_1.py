"""The Illusion Glamer opener — 8 spells against SPELLBOOK.txt prose.

The invisibility family on invisibility's shared base (sphere, greater,
mass each with its delta), disguise self's appearance glamer,
misdirection's aura redirect, Nystul's magic aura falsification, and
silence's soundless emanation. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class InvisibilityFamilyTest(unittest.TestCase):
    """The shared invisibility base with per-spell deltas."""

    def test_the_shared_base(self):
        for sid in ('invisibility', 'invisibility-sphere',
                    'invisibility-greater', 'invisibility-mass'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'invisibility-glamer', sid)
            self.assertTrue(row['becomes']['invisible']['vanishing']
                            ['fromSight']['evenFromDarkvision'])
            self.assertTrue(row['gear']['vanishesToo'])
            self.assertTrue(row['light']['neverBecomesInvisible'])
            self.assertEqual(row['itemsExtendingMoreThanFtBecomeVisible'],
                             10)
            self.assertTrue(row['spellEndsIfSubjectAttacks']
                            ['anyCreature'] or
                            'unlikeInvisibility' in row,
                            f'{sid} lost its attack rule')
            self.assertIn('eyelash', row['arcaneMaterial'])
            self.assertIn('permanency', row['canBeMadePermanentWith'])
            self.assertEqual(row['saveQualifier'], 'harmless')

    def test_invisibility(self):
        row = EFFECTS['invisibility'][0]
        self.assertIn('100 lb./level', row['targetRange'])
        attack = row['attackDefinition']
        self.assertTrue(attack['doesNotInclude']
                        ['actionsDirectedAtUnattendedObjects'])
        self.assertTrue(attack['doesNotInclude']
                        ['causingHarmIndirectly'])
        self.assertTrue(attack['allyOnlySpellsNotAttacks']['suchAs']
                        ['bless']['specificallyAffectAlliesButNotFoes'])
        self.assertEqual(row['duration']['unit'], 'minute')

    def test_invisibility_sphere(self):
        row = EFFECTS['invisibility-sphere'][0]
        self.assertEqual(row['confersInvisibilityOn']
                         ['allCreaturesWithinFtOf'], 10)
        self.assertTrue(row['theCenter']['isMobile']['withTheRecipient'])
        self.assertTrue(row['thoseAffected']['canSeeEachOtherAndThemselves']
                        ['asIf']['unaffectedByTheSpell'])
        self.assertTrue(row['thoseAffected']['movingOutOfTheArea']
                        ['becomesVisible'])
        self.assertTrue(row['creaturesMovingIn']['doNotBecome']
                        ['invisible'])
        self.assertTrue(row['affectedCreaturesOtherThanRecipient']
                        ['attackingNegates']['theInvisibility']
                        ['onlyForThemselves'])
        self.assertTrue(row['ifTheRecipientAttacks']
                        ['theInvisibilitySphere']['ends'])
        self.assertIn('emanation', row['targetRange'])

    def test_invisibility_greater(self):
        row = EFFECTS['invisibility-greater'][0]
        self.assertTrue(row['unlikeInvisibility']['theEffect']
                        ['doesNotEndIf']['theSubject']['attacks'])
        self.assertEqual(row['duration']['unit'], 'round')

    def test_invisibility_mass(self):
        row = EFFECTS['invisibility-mass'][0]
        self.assertTrue(row['unlikeInvisibility']['affectsMultipleCreatures']
                        ['upToOnePerCasterLevel'])
        self.assertIn('180 ft. apart', row['targetRange'])
        self.assertEqual(row['duration']['unit'], 'minute')


class DisguiseSelfTest(unittest.TestCase):
    """The appearance glamer."""

    def test_disguise_self(self):
        row = EFFECTS['disguise-self'][0]
        self.assertEqual(row['operation'], 'appearance-glamer')
        apparent = row['apparentChange']
        self.assertTrue(apparent['canSeem']['oneFootShorterOrTaller'])
        self.assertTrue(apparent['cannotChange']['yourBodyType'])
        self.assertTrue(row['doesNotProvide']['theAbilitiesOrMannerisms']
                        ['of']['theChosenForm'])
        self.assertTrue(row['doesNotAlter']
                        ['thePerceivedTactileOrAudibleProperties'])
        self.assertEqual(row['disguiseBonus']['disguiseCheckBonus'], 10)
        self.assertTrue(row['aCreatureThatInteracts']['getsAWillSave']
                        ['toRecognize']['itAsAnIllusion'])
        self.assertIn('review', row['fieldNote'])
        self.assertEqual(row['duration']['perCasterLevel'], 10)


class MisdirectionTest(unittest.TestCase):
    """The aura redirect."""

    def test_misdirection(self):
        row = EFFECTS['misdirection'][0]
        self.assertEqual(row['operation'], 'aura-redirect')
        self.assertEqual(row['misdirects']['theInformation']['from']
                         ['divinationSpellsThatRevealAuras'],
                         ['detect evil', 'detect magic', 'discern lies',
                          'and the like'])
        self.assertTrue(row['forTheDuration']['theSubject']
                        ['isDetectedAsIfItWere']['theOtherObject'])
        self.assertTrue(row['noSaveForTheSubjects']['neitherTheSubject'])
        self.assertTrue(row['detectionSpells']['unless']
                        ['theCasterOfTheDetection']['succeedsOn']
                        ['aWillSave'])
        self.assertEqual(row['doesNotAffect']['otherTypesOfDivinationMagic']
                         [:3],
                         ['augury', 'detect thoughts',
                          'clairaudience/clairvoyance'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration']['unit'], 'hour')


class NystulsMagicAuraTest(unittest.TestCase):
    """The aura falsification."""

    def test_nystuls_magic_aura(self):
        row = EFFECTS['nystuls-magic-aura'][0]
        self.assertEqual(row['operation'], 'aura-falsification')
        registers = (row['alters']['anItemsAura']['soItRegistersTo']
                     ['detectSpellsAndSimilarCapabilities']['asOneOf'])
        self.assertEqual(len(registers), 3)
        exam = row['identifyExamination']
        self.assertTrue(exam['theExaminer']['recognizesTheAuraIsFalse']
                        ['andDetectsTheObjectsActualQualities']
                        ['ifHeSucceedsOn']['aWillSave'])
        self.assertTrue(exam['otherwise']['noAmountOfTesting']
                        ['reveals']['theTrueMagic'])
        self.assertTrue(row['exceptionalAuras']['magicAura']
                        ['doesntWork'])
        self.assertTrue(row['masterworkNote']['aSwordOfAverageMake']
                        ['looksSuspicious']['ifItHas']['aMagicalAura'])
        self.assertIn('square of silk', row['focus'])
        self.assertEqual(row['duration']['unit'], 'day')


class SilenceTest(unittest.TestCase):
    """The soundless emanation."""

    def test_silence(self):
        row = EFFECTS['silence'][0]
        self.assertEqual(row['operation'], 'silence-zone')
        stopped = row['allSoundIsStopped']
        self.assertTrue(stopped['conversationImpossible'])
        self.assertTrue(stopped['verbalComponentSpellsCannotBeCast'])
        self.assertTrue(stopped['noNoiseWhatsoever']['passesThrough']
                        ['theArea'])
        placement = row['placement']
        self.assertEqual(placement['canBeCastOn'],
                         ['a point in space', 'a mobile object',
                          'a creature'])
        self.assertTrue(placement['pointInSpace']['theEffectIsStationary'])
        self.assertTrue(row['unwillingCreature']['canAttempt']
                        ['aWillSave']['toNegateTheSpell'])
        self.assertTrue(row['itemsInPossessionOrSoundEmittingMagicItems']
                        ['receive']['theBenefitsOfSavesAndSpellResistance'])
        self.assertTrue(row['unattendedObjectsAndPointsInSpace']['doNot']
                        ['receiveSavesOrSr'])
        self.assertEqual(row['providesADefenseAgainst'],
                         ['sonic attacks', 'language-based attacks'])
        self.assertEqual(row['duration']['unit'], 'minute')


class IllusionSliceAccountingTest(unittest.TestCase):
    """19 Illusion typed, 23 remain; the schools stay shut."""

    def test_the_glamer_opener_is_typed(self):
        for sid in ('invisibility', 'invisibility-sphere',
                    'invisibility-greater', 'invisibility-mass',
                    'disguise-self', 'misdirection', 'nystuls-magic-aura',
                    'silence'):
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
