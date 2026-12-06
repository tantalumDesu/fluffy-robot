"""The Illusion Figment slice that opens the final school — 11 spells
against SPELLBOOK.txt prose.

The image family on a shared figment base (silent/minor/major/
programmed/persistent/permanent, each with its sensory delta), ghost
sound's volume economy, ventriloquism's thrown voice, illusory wall's
false surface, mirror image's decoy cluster, and mislead's invisibility
plus double. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class ImageFamilyTest(unittest.TestCase):
    """The shared figment base with per-spell sensory deltas."""

    def test_the_shared_base(self):
        for sid in ('silent-image', 'minor-image', 'major-image',
                    'programmed-image', 'persistent-image',
                    'permanent-image'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'figment', sid)
            self.assertTrue(row['creates']['theVisualIllusion']['of']
                            ['anObjectCreatureOrForce']['asVisualizedBy']
                            ['you'])
            self.assertEqual(row['theIllusion']['doesNotCreate'],
                             ['sound', 'smell', 'texture', 'temperature'])
            self.assertTrue(row['youCanMove']['theImage']['within']
                            ['theLimitsOf']['theSizeOfTheEffect'])
            self.assertEqual(row['focus'], 'a bit of fleece')
            self.assertEqual(row['saveMode'], 'disbelief')
            self.assertFalse(row['spellResistance'])

    def test_silent_image(self):
        row = EFFECTS['silent-image'][0]
        self.assertEqual(row['duration'], dict(kind='concentration'))

    def test_minor_image(self):
        row = EFFECTS['minor-image'][0]
        self.assertTrue(row['includes']['someMinorSounds'])
        self.assertTrue(row['butNot']['understandableSpeech'])
        self.assertEqual(row['duration']['amount'], 2)

    def test_major_image(self):
        row = EFFECTS['major-image'][0]
        self.assertTrue(row['includes']['sound'])
        self.assertTrue(row['includes']['smell'])
        self.assertTrue(row['includes']['thermalIllusions'])
        self.assertTrue(row['theImageDisappears']['whenStruck']
                        ['byAnOpponent'])
        self.assertTrue(row['unless']['youCause']['theIllusion']
                        ['toReact']['appropriately'])
        self.assertEqual(row['duration']['amount'], 3)

    def test_programmed_image(self):
        row = EFFECTS['programmed-image'][0]
        self.assertTrue(row['activates']['when']['aSpecificCondition']
                        ['occurs'])
        self.assertTrue(row['includes']['intelligibleSpeech'])
        trig = row['trigger']
        self.assertTrue(trig['youSet']['whenCasting']['theSpell'])
        self.assertEqual(trig['theEvent']['mustBeBasedOn'],
                         ['an audible trigger', 'a tactile trigger',
                          'an olfactory trigger', 'a visual trigger'])
        self.assertTrue(trig['theEvent']['cannotBeBasedOn']
                        ['someQualityNotNormallyObviousToTheSenses']
                        ['suchAs']['alignment'])
        self.assertIn('jade dust worth 25 gp', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))

    def test_persistent_image(self):
        row = EFFECTS['persistent-image'][0]
        self.assertTrue(row['followsAScript']['determinedBy']['you'])
        self.assertTrue(row['followsAScript']
                        ['withoutYourHavingToConcentrate'])
        self.assertTrue(row['canInclude']['intelligibleSpeech']
                        ['ifYouWish'])
        self.assertIn('grains of sand', row['material'])
        self.assertEqual(row['duration']['unit'], 'minute')

    def test_permanent_image(self):
        row = EFFECTS['permanent-image'][0]
        self.assertTrue(row['theSpellIs']['permanent'])
        self.assertTrue(row['but']['itIsStatic']
                        ['whileYouAreNotConcentrating'])
        self.assertIn('powdered jade worth 100 gp', row['material'])
        self.assertEqual(row['duration']['kind'], 'permanent')


class GhostSoundTest(unittest.TestCase):
    """The volume economy."""

    def test_ghost_sound(self):
        row = EFFECTS['ghost-sound'][0]
        self.assertEqual(row['operation'], 'sound-figment')
        can = row['creates']['aVolumeOfSound']['thatCan']
        self.assertTrue(can['rise'])
        self.assertTrue(can['recede'])
        self.assertTrue(can['approach'])
        self.assertTrue(can['remainAtAFixedPlace'])
        self.assertTrue(row['soundType']['chosenWhenCasting'])
        volume = row['volume']
        self.assertEqual(volume['asMuchNoiseAs']['normalHumans'], 4)
        self.assertTrue(volume['asMuchNoiseAs']['perCasterLevel'])
        self.assertEqual(volume['maximumHumans'], 20)
        self.assertEqual(row['volumeExamples']['aRoaringLion']
                         ['equalTo'], 'the noise from sixteen humans')
        self.assertTrue(row['canEnhance']['theEffectiveness']['of']
                        ['aSilentImageSpell'])
        self.assertIn('bit of wool', row['material'])
        self.assertEqual(row['duration']['dismissible'], True)


class VentriloquismTest(unittest.TestCase):
    """The thrown voice."""

    def test_ventriloquism(self):
        row = EFFECTS['ventriloquism'][0]
        self.assertEqual(row['operation'], 'voice-throw')
        self.assertTrue(row['makesYourVoice']['orAnySoundYouCanNormallyMakeVocally']
                        ['seemTo']['issueFrom']['someplaceElse'])
        self.assertTrue(row['youCanSpeak']['inAnyLanguageYouKnow'])
        hearers = row['hearers']['anyoneWhoHearsAndRollsASuccessfulSave']
        self.assertTrue(hearers['recognizesItAsIllusory'])
        self.assertTrue(hearers['butStillHears']['it'])
        self.assertEqual(row['focus'],
                         'a parchment rolled up into a small cone')
        self.assertEqual(row['duration']['unit'], 'minute')


class IllusoryWallTest(unittest.TestCase):
    """The false surface."""

    def test_illusory_wall(self):
        row = EFFECTS['illusory-wall'][0]
        self.assertEqual(row['operation'], 'false-surface')
        self.assertEqual(row['creates']['theIllusion']['of'],
                         ['a wall', 'a floor', 'a ceiling',
                          'a similar surface'])
        self.assertTrue(row['appearsAbsolutelyReal']['whenViewed'])
        self.assertTrue(row['butPhysicalObjects']['canPassThrough']
                        ['withoutDifficulty'])
        self.assertTrue(row['whenUsedToHide']['pitsTrapsOrNormalDoors']
                        ['detectionAbilities']['thatDoNotRequireSight']
                        ['workNormally'])
        self.assertTrue(row['touchOrAProbingSearch']['suchMeasures']
                        ['doNotCause']['theIllusion']['toDisappear'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class MirrorImageTest(unittest.TestCase):
    """The decoy cluster."""

    def test_mirror_image(self):
        row = EFFECTS['mirror-image'][0]
        self.assertEqual(row['operation'], 'decoy-duplicates')
        count = row['count']
        self.assertEqual(count['dice'], '1d4')
        self.assertTrue(count['plusOnePerThreeCasterLevels'])
        self.assertEqual(count['maximumTotal'], 8)
        figments = row['theFigments']
        self.assertTrue(figments['stayNearYou'])
        self.assertTrue(figments['disappearWhenStruck'])
        self.assertEqual(figments['separateFromYou']['andRemainInACluster']
                         ['eachWithinFtOf'], 5)
        self.assertTrue(figments['mayMoveThroughEachOther'])
        self.assertEqual(row['attackResolution']['anImagesAc']
                         ['equals'],
                         '10 + your size modifier + your Dex modifier')
        self.assertTrue(row['attackResolution']
                        ['anySuccessfulAttackAgainstAnImage']
                        ['destroysIt'])
        self.assertIn('byAFireball', row['attackResolution']
                      ['areaSpells']['figmentsSeemToReactNormally']
                      ['suchAs']['lookingLikeTheyreBurnedOrDead']
                      ['afterBeingHit'])
        self.assertTrue(row['attackerMustBeAbleToSee']['theImages']
                        ['toBeFooled'])
        self.assertTrue(row['noEffect']['ifYouAreInvisible'])
        self.assertEqual(row['duration']['unit'], 'minute')


class MisleadTest(unittest.TestCase):
    """Invisibility plus illusory double."""

    def test_mislead(self):
        row = EFFECTS['mislead'][0]
        self.assertEqual(row['operation'], 'invisibility-plus-double')
        self.assertTrue(row['youBecome']['invisible']['as']
                        .startswith('improved invisibility'))
        dbl = row['anIllusoryDouble']['ofYou']
        self.assertEqual(dbl['as'], 'major image (a figment)')
        self.assertTrue(dbl['appearsWithinRange'])
        self.assertTrue(dbl['movesAsYouDirect']['requires']
                        ['concentration']['beginningOn']
                        ['theFirstRound']['afterTheCasting'])
        superimposed = row['anIllusoryDouble']['canAppearSuperimposed']
        self.assertTrue(superimposed['overYourOwnBody'])
        moves = row['anIllusoryDouble']['movesAt']
        self.assertTrue(moves['yourSpeed'])
        gesture = row['anIllusoryDouble']['canTalkAndGesture']
        self.assertTrue(gesture['asIfItWereReal'])
        self.assertEqual(row['anIllusoryDouble']['cannot'],
                         ['attack', 'cast spells'])
        self.assertTrue(row['anIllusoryDouble']['thoughItCan']
                        ['pretend'])
        the_double = row['theDouble']
        self.assertEqual(the_double['plusAdditionalRounds'], 3)
        self.assertTrue(the_double['afterConcentrationCeases']
                        ['continuesToCarryOut']['theSameActivity'])
        self.assertEqual(row['theInvisibility']['lasts']
                         ['roundsPerLevel'], 1)
        self.assertTrue(row['theInvisibility']
                        ['regardlessOfConcentration'])
        self.assertTrue(row['somaticOnly'])
        self.assertIsNone(row['duration'])


class IllusionSliceAccountingTest(unittest.TestCase):
    """11 Figment spells typed; Illusion 29 remain; schools stay shut."""

    def test_the_figment_spells_are_typed(self):
        for sid in ('ghost-sound', 'illusory-wall', 'major-image',
                    'minor-image', 'mirror-image', 'mislead',
                    'permanent-image', 'persistent-image',
                    'programmed-image', 'silent-image', 'ventriloquism'):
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
