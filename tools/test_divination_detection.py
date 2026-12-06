"""The Divination detect and scry/locate families — 21 spells against
SPELLBOOK.txt prose.

The alignment quartet rides the shared _alignment_detect helper (the
three-round study ladder, the overwhelming-aura stun, the five-row aura
power table, the lingering-aura table) — with detect good and detect law
printed in the TXT with detect evil's body verbatim plus override
paragraphs, transcribed as the overrides state them. The kind/hazard/
thought/undead surveyors carry their own ladders and tables, the scrying
sensor family spans arcane eye through greater scrying's anti-scrier task
list, and the direction-sensing pair split locate object's printed body
from locate creature's override. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AlignmentQuartetTest(unittest.TestCase):
    """The shared _alignment_detect machinery with per-alignment overrides."""

    def _shared(self, row, aligned):
        self.assertEqual(row['operation'], 'alignment-detection')
        self.assertIn({'chaos': 'chaotic creatures', 'evil': 'evil creatures',
                       'good': 'good creatures',
                       'law': 'lawful creatures'}[aligned], row['detects'])
        ladder = row['studyLadder']
        self.assertEqual([step['round'] for step in ladder], [1, 2, 3])
        self.assertTrue(ladder[2]['outOfLineOfSight']['directionOnly'])
        stun = row['overwhelmingAuraStun']
        self.assertIn(stun['ifYouAreOf'],
                      {'chaos': 'lawful', 'evil': 'good',
                       'good': 'evil', 'law': 'chaotic'}[aligned])
        self.assertEqual(len(row['auraPowerTable']), 5)
        self.assertEqual(len(row['lingeringAura']['originalStrengthDuration']),
                         4)
        self.assertTrue(row['lingeringAura']['originalStrengthDuration'][-1]
                        ['duration'] == '1d6 days')
        self.assertTrue(row['notDetected']['animals'])
        self.assertTrue(row['penetratesBarriers']['blockedBy'] ==
                        ['1 foot of stone', '1 inch of common metal',
                         'a thin sheet of lead', '3 feet of wood or dirt'])
        self.assertIn('detect evil body verbatim', row['borrowedBodyNote'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_detect_evil_is_the_base(self):
        row = EFFECTS['detect-evil'][0]
        self._shared(row, 'evil')
        self.assertNotIn('overrideNote', row)
        self.assertNotIn('beneficialItemsNote', row)

    def test_detect_good_override(self):
        row = EFFECTS['detect-good'][0]
        self._shared(row, 'good')
        self.assertIn('paladins of good deities', row['detects'])
        self.assertIn('healing potions', row['beneficialItemsNote'])

    def test_detect_law_override(self):
        row = EFFECTS['detect-law'][0]
        self._shared(row, 'law')
        self.assertIn('lawful creatures', row['detects'])

    def test_detect_chaos_override(self):
        row = EFFECTS['detect-chaos'][0]
        self._shared(row, 'chaos')
        self.assertIn('override paragraph', row['overrideNote'])

    def test_helper_aura_power_table_rows(self):
        row = EFFECTS['detect-evil'][0]
        self.assertEqual([entry['creatureOrObject'] for entry in
                          row['auraPowerTable']],
                         ['evil creature¹ (HD)', 'undead (HD)',
                          'evil outsider (HD)',
                          'cleric of an evil deity² (class levels)',
                          'evil magic item or spell (caster level)'])
        self.assertEqual(row['auraPowerTable'][0]['overwhelming'],
                         '51 or higher')


class DetectSurveyorsTest(unittest.TestCase):
    """The round-ladder surveyors with their own tables."""

    def test_detect_magic(self):
        row = EFFECTS['detect-magic'][0]
        self.assertEqual(row['operation'], 'magic-detection')
        spellcraft = row['studyLadder'][2]['inLineOfSight']['spellcraftChecks']
        self.assertEqual(spellcraft['dc']['formula'], '15 + spell level')
        self.assertEqual(spellcraft['dc']['nonspellEffect'],
                         '15 + half caster level')
        self.assertEqual([entry['spellOrObject'] for entry in
                          row['auraPowerTable']],
                         ['functioning spell (spell level)',
                          'magic item (caster level)'])
        self.assertTrue(row['outsidersAndElementals']
                        ['ifSummonedTheConjurationSpellRegisters'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_detect_animals_or_plants(self):
        row = EFFECTS['detect-animals-or-plants'][0]
        self.assertEqual(row['operation'], 'kind-detection')
        self.assertTrue(row['mustThinkOfAKind']['canChangeTheKindEachRound'])
        conditions = row['conditionCategories']
        self.assertIn('at least 90%', conditions['normal'])
        self.assertIn('30% to 90%', conditions['fair'])
        self.assertIn('terminal stage', conditions['weak'])
        self.assertTrue(row['multipleCategories']
                        ['theSpellIndicatesTheWeakerOfTheTwo'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_detect_poison(self):
        row = EFFECTS['detect-poison'][0]
        self.assertEqual(row['operation'], 'detect-poison')
        self.assertEqual(row['exactType']['wisdomCheck']['dc'], 20)
        alch = row['exactType']['craftAlchemy']
        self.assertEqual((alch['dc'], alch['ifTheWisdomCheckFails'],
                          alch['orPriorToTheWisdomCheck']),
                         (20, True, True))
        self.assertEqual(row['area'],
                         'one creature, one object, or a 5-ft. cube')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_detect_scrying(self):
        row = EFFECTS['detect-scrying'][0]
        self.assertTrue(row['immediatelyAwareOf']['anyAttemptToObserveYou']
                        ['byMeansOf'] == 'a divination (scrying) spell or '
                                         'effect')
        self.assertTrue(row['areaRadiatesFromYou']['movesAsYouMove'])
        outside = row['scryingOriginates']['outside']
        check = outside['opposedCasterLevelChecks']
        self.assertEqual(check['formula'], '1d20 + caster level')
        self.assertTrue(check['ifYouAtLeastMatch']['youGet']
                        ['aVisualImageOfTheScrier'])
        self.assertIn('brass hearing trumpet', row['material'])
        self.assertEqual(row['duration'], dict(unit='hour', amount=24))

    def test_detect_secret_doors(self):
        row = EFFECTS['detect-secret-doors'][0]
        self.assertEqual(row['operation'], 'portal-detection')
        self.assertEqual(row['detects'],
                         ['secret doors', 'compartments', 'caches'])
        self.assertTrue(row['only']['passagesDoorsOrOpenings']
                        ['specificallyConstructedToEscapeDetection'])
        ladder = row['studyLadder']
        self.assertEqual(ladder[2]['round'], 'each additional')
        self.assertIn('mechanism or trigger', ladder[2]['reveals'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_detect_snares_and_pits(self):
        row = EFFECTS['detect-snares-and-pits'][0]
        self.assertEqual(row['operation'], 'hazard-detection')
        self.assertTrue(row['detects']['simplePits'])
        does_not = row['doesNotDetect']
        self.assertIn('trapdoor traps', str(does_not['complexTraps']))
        self.assertIn('pit, deadfall, or snaring', str(does_not['magicTraps']))
        self.assertEqual(row['naturalHazardsDetected'],
                         dict(quicksand='a snare', sinkhole='a pit',
                              unsafeWallsOfNaturalRock='a deadfall'))
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_detect_thoughts(self):
        row = EFFECTS['detect-thoughts'][0]
        self.assertEqual(row['operation'], 'thought-detection')
        round2 = row['studyLadder'][1]
        overwhelm = round2['overwhelmingMind']
        self.assertEqual((overwhelm['ifTheHighestIntelligence']['atLeast'],
                          overwhelm['youAreStunnedFor']),
                         (26, '1 round'))
        self.assertTrue(round2['locationLimit']['cannotDetermineLocation']
                        ['ifYouCantSeeTheCreatures'])
        round3 = row['studyLadder'][2]
        self.assertEqual((round3['will']['save']['type'],
                          round3['will']['save']['mode']),
                         ('will', 'negates'))
        self.assertTrue(round3['will']['preventsYouFromReadingItsThoughts'])
        self.assertEqual((round3['animalIntelligence']['int'],
                          round3['animalIntelligence']
                          ['simpleInstinctualThoughts']['youCanPickUp']),
                         ('1 or 2', True))
        self.assertEqual(row['arcaneFocus'], 'a copper piece')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_detect_undead(self):
        row = EFFECTS['detect-undead'][0]
        self.assertEqual(row['operation'], 'undead-detection')
        self.assertEqual([(entry['hd'], entry['strength']) for entry in
                          row['auraStrengthTable']],
                         [('1 or lower', 'Faint'), ('2–4', 'Moderate'),
                          ('5–10', 'Strong'),
                          ('11 or higher', 'Overwhelming')])
        stun = row['studyLadder'][1]['overwhelmingAuraStun']
        self.assertEqual((stun['ifYouAreOf'], stun['youAreStunnedFor']),
                         ('good', '1 round'))
        self.assertIn('bit of earth from a grave', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))


class DirectionSensingTest(unittest.TestCase):
    """Locate object's body vs locate creature's override."""

    def test_locate_object(self):
        row = EFFECTS['locate-object'][0]
        self.assertEqual(row['operation'], 'direction-sensing')
        self.assertIn('clearly visualized object', row['senses'])
        self.assertTrue(row['generalItems']['locateTheNearestOfItsKind']
                        ['ifMoreThanOneIsWithinRange'])
        self.assertTrue(row['specificItem']['requires']
                        ['aSpecificAndAccurateMentalImage'])
        self.assertTrue(row['uniqueItems']['cannotBeSpecified']
                        ['unlessYouHaveObserved']['notThroughDivination'])
        self.assertIn('thin sheet of lead', row['blockedBy'])
        self.assertTrue(row['creaturesCannotBeFound'])
        self.assertIn('polymorph any object', row['fooledBy'])
        self.assertEqual(row['arcaneFocus'], 'a forked twig')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))

    def test_locate_creature_override(self):
        row = EFFECTS['locate-creature'][0]
        self.assertEqual(row['operation'], 'direction-sensing')
        self.assertIn('locate object', row['overrideNote'])
        self.assertIn('override paragraph', row['overrideNote'])
        self.assertEqual(row['locates'], 'a known or familiar creature')
        self.assertTrue(row['youSlowlyTurn']['senseWhenFacing']
                        ['theDirectionOfTheCreature'])
        self.assertTrue(row['youAlsoKnow']['whichDirectionTheCreatureIsMoving']
                        ['ifAny'])
        kind = row['cannot']['findACreatureOfACertainType']
        self.assertEqual(kind['toFindAKind']['mustHaveSeenUpClose']
                         ['within30Ft'], True)
        self.assertEqual(row['blockedBy'], 'running water')
        self.assertEqual(row['fooledBy'],
                         ['mislead', 'nondetection', 'polymorph spells'])
        self.assertIn('bloodhound', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))


class SensorFamilyTest(unittest.TestCase):
    """Arcane eye, clairaudience/clairvoyance, greater scrying."""

    def test_arcane_eye(self):
        row = EFFECTS['arcane-eye'][0]
        self.assertEqual(row['operation'], 'scrying-sensor')
        self.assertEqual((row['speed']['viewingAhead']['ftPerRound'],
                          row['speed']['examiningCeilingAndWalls']
                          ['ftPerRound']), (30, 10))
        self.assertTrue(row['seesExactlyAsYouWould']['ifYouWereThere'])
        self.assertIn('1 inch in diameter', row['travel']['canPassThrough']
                      ['holeAsSmallAs'])
        self.assertTrue(row['cantEnterAnotherPlaneOfExistence']
                        ['evenThrough']['aGateOrSimilarMagicalPortal'])
        self.assertTrue(row['concentration']['ifYouDoNot']['theEyeIsInert'])
        self.assertIn('bat fur', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_clairaudience_clairvoyance(self):
        row = EFFECTS['clairaudience-clairvoyance'][0]
        sensor = row['creates']['anInvisibleMagicalSensor']
        self.assertEqual(sensor['enablesYouTo']['hearOrSee'], 'your choice')
        self.assertTrue(row['locale']['noLineOfSightOrLineOfEffectNeeded'])
        self.assertTrue(row['sensor']['doesntMove'])
        self.assertTrue(row['enhancedSenses']['unlikeOtherScryingSpells']
                        ['doesNotAllow']['magicallyOrSupernaturallyEnhancedSenses']
                        ['toWorkThroughIt'])
        self.assertTrue(row['lighting']['magicallyDark']['youSeeNothing'])
        self.assertEqual(row['lighting']['naturallyPitchBlack']['youCanSee']
                         ['radiusFt'], 10)
        self.assertIn('small horn', row['arcaneFocus'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_scrying_greater(self):
        row = EFFECTS['scrying-greater'][0]
        self.assertEqual(row['subject']['will']['save']['type'], 'will')
        self.assertTrue(row['subject']['will']['onSuccess']
                        ['theScryingAttemptSimplyFails'])
        self.assertEqual(row['subject']['otherPlane']['saveBonus'], 5)
        knowledge = row['saveModifiers']['knowledge']
        self.assertEqual([(knowledge['none']['modifier'],
                           knowledge['secondhand']['modifier'],
                           knowledge['firsthand']['modifier'],
                           knowledge['familiar']['modifier'])],
                         [(10, 5, 0, -5)])
        connection = row['saveModifiers']['connection']
        self.assertEqual((connection['likenessOrPicture'],
                          connection['possessionOrGarment'],
                          connection['bodyPartLockOfHairBitOfNailEtc']),
                         (-2, -4, -10))
        follow = row['onFailedSave']['subjectMoves']
        self.assertEqual(follow['sensorFollows']['speedUpToFt'], 150)
        self.assertIn('message', row['spellsThroughSensor']['chance']
                      ['spells'])
        self.assertIn('24 hours', row['onSuccessfulSave']['cannotAttempt']
                      ['toScryOnThatSubject']['againForAtLeast'])
        tasks = row['antiScrierActions']['tasks']
        self.assertEqual((tasks['learnScryer']['dc'],
                          tasks['returnScrying']['dc']), (30, 50))
        self.assertEqual(tasks['breakScrying']['dc'],
                         'opposed caster level check')
        self.assertIn('21st', tasks['breakScrying']
                      ['yourCasterLevelMustBe']['atLeast'])
        self.assertIn('1,000 gp', row['foci']['wizardSorcererOrBard'])
        self.assertEqual(row['duration'], dict(unit='hour',
                                               perCasterLevel=1))


class LocatorsTest(unittest.TestCase):
    """Discern location, find the path, find traps, know direction."""

    def test_discern_location(self):
        row = EFFECTS['discern-location'][0]
        self.assertEqual(row['operation'], 'absolute-location')
        self.assertEqual(row['nothingShortOf'],
                         ['a mind blank spell',
                          'the direct intervention of a deity'])
        self.assertTrue(row['circumvents']
                        ['normalMeansOfProtectionFromScryingOrLocation'])
        reveals = row['reveals']['theNameOfTheCreaturesOrObjectsLocation']
        self.assertIn('continent', reveals['including'])
        self.assertIn('the plane of existence where the target lies',
                      reveals['including'])
        reqs = row['requirements']
        self.assertIn('someItemThatOnceBelongedToIt', str(reqs['toFindACreature']))
        self.assertIn('mustHaveTouchedIt', str(reqs['toFindAnObject']))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_find_the_path(self):
        row = EFFECTS['find-the-path'][0]
        self.assertEqual(row['operation'], 'pathfinding')
        route = row['recipient']['canFind']['theShortestMostDirectPhysicalRoute']
        self.assertTrue(route['toASpecifiedDestination'])
        self.assertTrue(row['locale']['mustBeOn']['theSamePlane']
                        ['asYouAreAtTheTimeOfCasting'])
        self.assertEqual(row['locale']['canBe'],
                         ['outdoors', 'underground', 'inside a maze spell'])
        self.assertTrue(row['enables']['example'])
        maze = row['maze']['canRemove']['theSubjectAndItsCompanions']
        self.assertEqual(maze['fromTheEffectOfAMazeSpell']['inASingleRound'],
                         True)
        keyed = row['keyedTo']['theRecipient']
        self.assertTrue(keyed['doesNot']['predictOrAllowFor']
                        ['theActionsOfCreatures']['includingGuardians'])
        self.assertIn('divination counters', row['focus'])
        self.assertEqual(row['savingThrow'],
                         'None or Will negates (harmless)')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))

    def test_find_traps(self):
        row = EFFECTS['find-traps'][0]
        self.assertTrue(row['canUse']['theSearchSkill']['toDetectTraps']
                        ['justAsARogueCan'])
        bonus = row['insightBonus']
        self.assertEqual(bonus['equal']['oneHalfYourCasterLevel']['maximum'],
                         10)
        self.assertTrue(bonus['whileTheSpellIsInEffect'])
        self.assertTrue(row['grants']['noAbilityTo']
                        ['disableTheTrapsYouMayFind'])
        self.assertIn('unstated in the source', row['sourceNote'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))

    def test_know_direction(self):
        row = EFFECTS['know-direction'][0]
        self.assertTrue(row['instantlyKnow']['theDirectionOfNorth']
                        ['fromYourCurrentPosition'])
        self.assertTrue(row['effective']['mayNotWork']
                        ['inExtraplanarSettings'])
        self.assertTrue(row['youCanGetLostAgain']['withinMoments']
                        ['ifYouDontFind']['someExternalReferencePoint']
                        ['toHelpYouKeepTrackOfDirection'])
        self.assertIn('unstated in the source', row['sourceNote'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class DivinationSliceAccountingTest(unittest.TestCase):
    """21 more Divination spells typed; all other schools' rows untouched."""

    def test_the_detect_and_scry_families_are_typed(self):
        for sid in ('detect-magic', 'detect-chaos', 'detect-evil',
                    'detect-good', 'detect-law', 'detect-animals-or-plants',
                    'detect-poison', 'detect-scrying', 'detect-secret-doors',
                    'detect-snares-and-pits', 'detect-thoughts',
                    'detect-undead', 'locate-object', 'locate-creature',
                    'arcane-eye', 'clairaudience-clairvoyance',
                    'scrying-greater', 'discern-location', 'find-the-path',
                    'find-traps', 'know-direction'):
            self.assertIn(sid, EFFECTS, sid)

    def test_transmutation_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in spells.items()
                   if s.get('schoolId') == 'transmutation'
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [])


if __name__ == '__main__':
    unittest.main()
