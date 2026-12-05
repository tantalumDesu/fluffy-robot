"""The Divination divination-chain, language, sensor, and speech
families — the 21 spells that close the school, against SPELLBOOK.txt
prose.

The augury→divination chain (the 70%+1%/CL chance with the shared-dice
repeat rule), commune's deity Q&A with the short-phrase escape hatch,
contact other plane's full plane-contact table, the legend pair (vision
printed with legend lore's body verbatim plus an override — the borrowed
body noted), the item-analysis pair, the sight enhancements (arcane sight
and its greater override), the language utilities, the floating eyes
(whose greater version shares the prying-eyes operation), the beast-speech
trio, and the telepathic bond. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class DivinationChainTest(unittest.TestCase):
    """Augury, divination, commune, commune with nature, contact other
    plane, legend lore, vision."""

    def test_augury(self):
        row = EFFECTS['augury'][0]
        self.assertEqual(row['operation'], 'divination-chain')
        chance = row['baseChance']
        self.assertEqual((chance['formula'], chance['maximum'],
                          chance['rollMadeSecretly']),
                         ('70% + 1% per caster level', '90%', True))
        self.assertEqual(len(row['results']), 4)
        self.assertIn('Weal', row['results'][0])
        self.assertIn('nothing', row['ifTheSpellFails']['youGet'])
        self.assertIn('half an hour', row['foresight']['seesIntoTheFuture']
                      ['onlyAbout'])
        self.assertTrue(row['repeatedCastings']['allByTheSamePersonAboutTheSameTopic']
                        ['useTheSameDiceResult']['asTheFirstCasting'])
        self.assertIn('incense', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_divination(self):
        row = EFFECTS['divination'][0]
        self.assertIn('augury', row['like'])
        self.assertIn('one week', str(row['provides']['aUsefulPieceOfAdvice']))
        self.assertEqual((row['baseChance']['formula'],
                          row['baseChance']['maximum']),
                         ('70% + 1% per caster level', '90%'))
        self.assertTrue(row['ifTheDiceRollFails']['youKnow']
                        ['theSpellFailed'])
        self.assertTrue(row['repeatedCastings']['asWithAugury']
                        ['multipleAboutTheSameTopicByTheSameCaster']
                        ['yielding']['theSameAnswer']['eachTime'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_commune(self):
        row = EFFECTS['commune'][0]
        self.assertTrue(row['questions']['onePerCasterLevel'])
        answers = row['answers']
        self.assertTrue(answers['unclear']['isALegitimateAnswer']
                        ['because']['powerfulBeingsOfTheOuterPlanes']
                        ['notNecessarilyOmniscient'])
        phrase = answers['shortPhrase']['fiveWordsOrLess']['given']
        self.assertTrue(phrase['inCasesWhere']['aOneWordAnswer']
                        ['wouldBeMisleading']['orContraryTo']
                        ['theDeitysInterests'])
        self.assertTrue(row['spellEndsIf']['youDiscussTheAnswers'])
        self.assertEqual(row['xpCost'], 100)
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))

    def test_commune_with_nature(self):
        row = EFFECTS['commune-with-nature'][0]
        self.assertEqual(row['facts']['asManyAs'], 3)
        self.assertIn('the ground or terrain', row['facts']['subjects'])
        self.assertEqual(len(row['facts']['subjects']), 9)
        self.assertIn('1 mile per caster level', row['radius']
                      ['outdoorSettings'])
        self.assertIn('100 feet per caster level',
                      str(row['radius']['naturalUndergroundSettings']))
        self.assertTrue(row['doesNotFunctionWhere']['natureReplacedBy']
                        ['construction'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_contact_other_plane(self):
        row = EFFECTS['contact-other-plane'][0]
        self.assertEqual(len(row['planeTable']), 7)
        elemental = row['planeTable'][0]
        self.assertEqual(elemental['trueAnswer'], '01–34')
        self.assertEqual(elemental['parenthetical']['trueAnswer'], '01–68')
        greater = row['planeTable'][-1]
        self.assertEqual((greater['plane'], greater['trueAnswer']),
                         ('Outer Plane, greater deity', '01–88'))
        self.assertEqual(row['questions']['onePer'],
                         'every two caster levels')
        self.assertEqual(row['avoidDecrease']['onFail']['intAndCha']
                         ['eachFallTo'], 8)
        self.assertTrue(row['avoidDecrease']['onFail']
                        ['unableToCastArcaneSpells'])
        results = row['results']
        self.assertTrue(results['randomAnswer']['theEntity']['triesToLie']
                        ['doesntKnowTheAnswer']['makesOneUp'])
        self.assertEqual(row['duration'], dict(kind='concentration'))

    def test_legend_lore(self):
        row = EFFECTS['legend-lore'][0]
        by_knowledge = row['castingTimeByKnowledge']
        self.assertEqual(by_knowledge['personOrThingAtHand']
                         ['orYouAreInThePlace']['casting'], '1d4x10 minutes')
        self.assertEqual(by_knowledge['onlyDetailedInformation']['casting'],
                         '1d10 days')
        self.assertEqual(by_knowledge['onlyRumors']['casting'], '2d6 weeks')
        self.assertEqual(row['ruleOfThumb']['charactersWhoAre']
                         ['levelAndHigher'], 11)
        self.assertIn('250 gp', row['material'])
        self.assertIn('ivory', row['focus'])
        self.assertIsNone(row['duration'])

    def test_vision_override(self):
        row = EFFECTS['vision'][0]
        self.assertEqual(row['operation'], 'legend-lore')
        self.assertIn('legend lore', row['overrideNote'])
        self.assertIn('override paragraph', row['overrideNote'])
        self.assertIn('someStrain', str(row['works']))
        check = row['atHand']['personOrObject']['orYouAreInThePlace']
        self.assertIn('1d20 +1 per caster level',
                      str(check['receive']['aVision']))
        self.assertEqual(row['onlyDetailedInformation']['dc'], 25)
        self.assertEqual(row['onlyRumors']['dc'], 30)
        self.assertEqual(row['xpCost'], 100)
        self.assertIsNone(row['duration'])


class ItemAnalysisTest(unittest.TestCase):
    """Analyze dweomer and identify."""

    def test_analyze_dweomer(self):
        row = EFFECTS['analyze-dweomer'][0]
        item = row['magicItem']['learn']
        self.assertTrue(item['howToActivate']['ifAppropriate'])
        self.assertTrue(item['howManyChargesLeft']['ifItUsesCharges'])
        active = row['activeSpells']['onObjectOrCreature']['learn']
        self.assertTrue(active['itsCasterLevel'])
        attended = row['attendedObject']
        self.assertEqual((attended['will']['save']['type'],
                          attended['will']['save']['mode']),
                         ('will', 'negates'))
        self.assertTrue(attended['will']['ifItsHolderSoDesires'])
        self.assertTrue(attended['onSuccess']['youLearnNothing']
                        ['exceptWhatYouCanDiscern']['byLookingAtIt'])
        self.assertEqual(attended['cannotBeAffected']
                         ['byAnyOtherAnalyzeDweomerSpells']['forHours'],
                         '24 hours')
        self.assertTrue(row['artifactsNotAffected'])
        self.assertIn('1,500 gp', row['focus'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_identify(self):
        row = EFFECTS['identify'][0]
        self.assertTrue(row['determines']['allMagicPropertiesOf']
                        ['aSingleMagicItem'])
        self.assertTrue(row['determines']['including']['howManyChargesLeft']
                        ['ifAny'])
        self.assertTrue(row['doesNotFunction']['onAnArtifact'])
        self.assertIn('100 gp', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class SightEnhancementsTest(unittest.TestCase):
    """Arcane sight and its greater override."""

    def test_arcane_sight(self):
        row = EFFECTS['arcane-sight'][0]
        self.assertEqual(row['seeMagicalAuras']['withinFt'], 120)
        self.assertTrue(row['doesntRequireConcentration'])
        sc = row['spellcraft']['inLineOfSight']
        self.assertEqual(sc['dc']['formula'], '15 + spell level')
        concentrate = row['concentrate']['onASpecificCreature']
        self.assertEqual((concentrate['withinFt'], concentrate['action']),
                         (120, 'a standard action'))
        self.assertTrue(concentrate['determine']['arcaneOrDivine']
                        ['spellLikeRegisterAsArcane'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_arcane_sight_greater_override(self):
        row = EFFECTS['arcane-sight-greater'][0]
        self.assertEqual(row['operation'], 'arcane-sight')
        self.assertIn('arcane sight', row['overrideNote'])
        self.assertTrue(row['automaticallyKnow']['whichSpellsOrMagicalEffects']
                        ['areActiveUpon']['anyIndividualOrObjectYouSee'])
        self.assertTrue(row['doesntLetYou']['identifyMagicItems'])
        self.assertFalse(row['permanency'])
        self.assertIn('cannot be made permanent', row['permanencyNote'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))


class LanguageTest(unittest.TestCase):
    """Comprehend languages, read magic, tongues."""

    def test_comprehend_languages(self):
        row = EFFECTS['comprehend-languages'][0]
        self.assertEqual(row['operation'], 'language-comprehension')
        self.assertTrue(row['mustTouch']['theCreatureOrTheWriting'])
        self.assertTrue(row['literalMeaning']['doesNotImpart']
                        ['insightIntoTheMaterial'])
        self.assertEqual(row['readingRate']['onePage']['words'], 250)
        self.assertTrue(row['magicalWriting']['cannotBeRead']
                        ['thoughTheSpellReveals']['thatItIsMagical'])
        self.assertEqual(row['foiledBy']['certainWardingMagic']['suchAs'],
                         ['the secret page', 'illusory script spells'])
        self.assertTrue(row['alsoDoesNot']['decipherCodes'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))

    def test_read_magic(self):
        row = EFFECTS['read-magic'][0]
        self.assertTrue(row['deciphering']['mayDoSo']['inTheCaseOf']
                        ['aCursedScroll'])
        self.assertTrue(row['thereafter']['readThatParticularWriting']
                        ['withoutRecourseTo']['theUseOfReadMagic'])
        self.assertEqual(row['identify']['aGlyphOfWarding']['spellcraftDc'], 13)
        self.assertEqual(row['identify']['aGreaterGlyphOfWarding']
                         ['spellcraftDc'], 16)
        self.assertEqual(row['identify']['anySymbolSpell']['spellcraftDc'],
                         '10 + spell level')
        self.assertTrue(row['permanency'])
        self.assertIn('prism', row['focus'])

    def test_tongues(self):
        row = EFFECTS['tongues'][0]
        self.assertEqual(row['operation'], 'language-comprehension')
        self.assertTrue(row['grants']['theCreatureTouched']['theAbility']
                        ['toSpeakAndUnderstand']['theLanguageOf']
                        ['anyIntelligentCreature']['whether']
                        ['aRacialTongue']['orARegionalDialect'])
        self.assertTrue(row['speak']['onlyOneLanguage']['atATime'])
        self.assertTrue(row['may']['understandSeveralLanguages'])
        self.assertTrue(row['doesNot']['predispose']['anyCreatureAddressed']
                        ['towardTheSubject']['inAnyWay'])
        self.assertTrue(row['permanency'])
        self.assertIn('ziggurat', row['material'])
        self.assertEqual((row['saveType'], row['saveMode'], row['harmless']),
                         ('will', 'negates', True))


class EyesAndBondTest(unittest.TestCase):
    """Prying eyes pair, beast-speech trio, telepathic bond."""

    def test_prying_eyes(self):
        row = EFFECTS['prying-eyes'][0]
        self.assertEqual(row['eyes']['count'], '1d4 + your caster level')
        stats = row['stats']
        self.assertEqual((stats['type'], stats['hitPoints'],
                          stats['armorClass'], stats['hideModifier']),
                         ('Fine construct', 1, 18, 16))
        self.assertEqual((stats['fly']['speedFt'],
                          stats['fly']['maneuverability']),
                         (30, 'perfect'))
        self.assertEqual(stats['spotModifier']['maximum'], 15)
        self.assertEqual(stats['darkness']['mustFindItsWay']['byTouch'],
                         True)
        self.assertIn('twenty-five words', row['command']['noMoreThan'])
        self.assertIn('1 round to replay 1 hour', row['reporting']
                      ['replayRate'])
        self.assertEqual(row['range']['ifEverMoreThan']['miles'], 1)
        self.assertTrue(row['dispel']['rollSeparately']['forEachEye']
                        ['caughtIn']['anAreaDispel'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               orUntil='they return to you',
                                               dismissible=True))

    def test_prying_eyes_greater_override(self):
        row = EFFECTS['prying-eyes-greater'][0]
        self.assertEqual(row['operation'], 'prying-eyes')
        self.assertIn('prying eyes', row['overrideNote'])
        see = row['eyes']['canSee']
        self.assertTrue(see['allThings']['asTheyActuallyAre'])
        self.assertEqual(see['justAsIf']['theyHad']['trueSeeing']['rangeFt'],
                         120)
        self.assertTrue(row['darkenedAreas']['navigate']
                        ['atFullNormalSpeed'])
        self.assertEqual(row['spotModifierMaximum'], 25)
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               orUntil='they return to you',
                                               dismissible=True))

    def test_the_beast_speech_trio(self):
        animals = EFFECTS['speak-with-animals'][0]
        plants = EFFECTS['speak-with-plants'][0]
        stone = EFFECTS['stone-tell'][0]
        for row in (animals, plants, stone):
            self.assertEqual(row['operation'], 'beast-speech')
        self.assertTrue(animals['doesntMakeThem']['anyMoreFriendly']
                        ['orCooperative']['thanNormal'])
        self.assertTrue(animals['friendly']['anAnimal']['mayDo']
                        ['someFavorOrService']['forYou'])
        self.assertTrue(plants['comprehendAndCommunicate']['withPlants']
                        ['including']['both']['plantCreatures'])
        self.assertTrue(plants['regularPlant']['senseOfSurroundings']
                        ['limited']['wontGive']['orRecognize']
                        ['detailedDescriptions']['ofCreatures'])
        self.assertTrue(stone['speakWith']['natural']['orWorked']['stone'])
        self.assertTrue(stone['stonesRelate']['revealing']['whatIs']
                        ['coveredOrConcealed']['behindOrUnderThem'])
        self.assertTrue(stone['stonesRelate']['completeDescriptions']
                        ['ifAsked'])

    def test_rarys_telepathic_bond(self):
        row = EFFECTS['rarys-telepathic-bond'][0]
        bond = row['forges']['aTelepathicBond']
        self.assertTrue(bond['among']['yourself'])
        self.assertEqual(bond['among']['aNumberOfWillingCreatures']
                         ['eachMustHave']['intelligenceScore']['atLeast'], 3)
        self.assertTrue(bond['eachCreature']['isLinkedTo']['allTheOthers'])
        self.assertTrue(row['communication']['telepathically']
                        ['regardlessOfLanguage'])
        self.assertTrue(row['works']['overAnyDistance'])
        self.assertTrue(row['works']['butNot']['fromOnePlaneToAnother'])
        self.assertTrue(row['permanency']['but']['onlyBonds']
                        ['twoCreatures']['perCastingOf']['permanency'])
        self.assertIn('eggshell', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))


class DivinationSchoolAccountingTest(unittest.TestCase):
    """The school closes: all 42 Divination spells typed."""

    def test_the_tail_is_typed(self):
        for sid in ('analyze-dweomer', 'arcane-sight', 'arcane-sight-greater',
                    'augury', 'commune', 'commune-with-nature',
                    'comprehend-languages', 'contact-other-plane',
                    'discern-lies', 'divination', 'identify', 'legend-lore',
                    'prying-eyes', 'prying-eyes-greater',
                    'rarys-telepathic-bond', 'read-magic',
                    'speak-with-animals', 'speak-with-plants', 'stone-tell',
                    'tongues', 'vision'):
            self.assertIn(sid, EFFECTS, sid)

    def test_no_untyped_divination_spells_remain(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in spells.items()
                   if s.get('schoolId', '').startswith('divination')
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [],
                         f'untyped Divination remains: {untyped}')

    def test_transmutation_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in spells.items()
                   if s.get('schoolId') == 'transmutation'
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [])


if __name__ == '__main__':
    unittest.main()
