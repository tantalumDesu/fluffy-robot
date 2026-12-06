"""The Enchantment Compulsion closer that seals the school — 8 spells
against SPELLBOOK.txt prose.

Antipathy and sympathy's mirrored projections, binding's six-version
imprisonment array, modify memory's five-minute rewrite, song of
discord's friendly-fire engine, and the three symbol runes (insanity,
sleep, stunning) deep-copied from the baked shared prose. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AntipathySympathyTest(unittest.TestCase):
    """The mirrored repel/attract projections."""

    def test_antipathy(self):
        row = EFFECTS['antipathy'][0]
        self.assertEqual(row['operation'], 'antipathy-projection')
        self.assertEqual(row['saveMode'], 'partial')
        repelling = row['emanates']['magicalVibrations']['repelling']
        self.assertTrue(repelling['either']['aSpecificKindOfIntelligentCreature']
                        ['namedSpecifically'])
        self.assertTrue(row['tooBroad']['aCreatureSubtype']
                        ['isNotSpecificEnough'])
        self.assertTrue(row['theCompulsion']['forces']['shunning'])
        self.assertTrue(row['theCompulsion']['forces']
                        ['neverWillinglyReturning']['while']
                        ['theSpellIsInEffect'])
        discomfort = (row['aSuccessfulSave']['theDistractingDiscomfort']
                      ['reduces']['theCreaturesDexterityScoreBy'])
        self.assertEqual(discomfort, 4)
        self.assertEqual(row['countersAndDispels'], ['sympathy'])
        self.assertIn('alum soaked in vinegar', row['arcaneMaterial'])
        self.assertEqual(row['duration']['dismissible'], True)

    def test_sympathy(self):
        row = EFFECTS['sympathy'][0]
        self.assertEqual(row['operation'], 'sympathy-projection')
        self.assertEqual(row['saveMode'], 'negates')
        self.assertTrue(row['theCompulsion']['toStayInTheAreaOrTouchTheObject']
                        ['isOverpowering'])
        self.assertTrue(row['ifTheSaveIsSuccessful']['theCreature']
                        ['isReleased']['fromTheEnchantment'])
        self.assertEqual(row['ifTheSaveIsSuccessful']['aSubsequentSave']
                         ['mustBeMade']['minutesLater'], '1d6x10')
        self.assertTrue(row['ifTheSaveIsSuccessful']['ifThisSaveFails']
                        ['theAffectedCreature']['attemptsToReturn']
                        ['toTheAreaOrObject'])
        self.assertEqual(row['countersAndDispels'], ['antipathy'])
        self.assertIn('crushed pearls', row['material'])
        self.assertIn('drop of honey', row['material'])
        self.assertEqual(row['duration']['dismissible'], True)


class BindingTest(unittest.TestCase):
    """The six-version imprisonment array."""

    def test_the_gate_and_assistants(self):
        row = EFFECTS['binding'][0]
        self.assertEqual(row['operation'], 'binding')
        self.assertTrue(row['initialSave']['onlyIf']['theTargetsHitDice']
                        ['equalAtLeast']['oneHalfOfYourCasterLevel'])
        self.assertEqual(row['assistants']['eachCastingSuggestion']
                         ['increasesYourCasterLevelBy'], 1)
        self.assertEqual(row['assistants']['againstTheAssistantsSpells']
                         ['savingThrowsAndSpellResistance']['irrelevant'],
                         True)
        self.assertTrue(row['yourCasterLevel']['determines']
                        ['initialWillSave'])
        self.assertTrue(row['allBindings']['areDismissible'])

    def test_the_release_triggers(self):
        row = EFFECTS['binding'][0]
        rt = row['releaseTriggers']
        self.assertEqual(rt['intangiblesDontQualify'],
                         ['level', 'class', 'Hit Dice', 'hit points'])
        self.assertTrue(rt['unchangeableAfterCasting'])
        self.assertEqual(rt['settingOne']['increasesTheSaveDcBy'], 2)
        self.assertTrue(row['prolongation']['onSuccess']
                        ['allTheBindingSpellsItHasReceived']
                        ['areBroken'])

    def test_the_six_versions(self):
        versions = EFFECTS['binding'][0]['versions']
        self.assertEqual(versions['chaining']['saveDcAdjustment'], 0)
        self.assertEqual(versions['slumber']['saveDcAdjustment'], -1)
        self.assertEqual(versions['boundSlumber']['saveDcAdjustment'], -2)
        self.assertEqual(versions['hedgedPrison']['saveDcAdjustment'], -3)
        self.assertEqual(versions['metamorphosis']['saveDcAdjustment'],
                         -4)
        self.assertEqual(versions['minimusContainment']
                         ['saveDcAdjustment'], -4)
        self.assertEqual(versions['chaining']['duration'],
                         'one year per caster level')
        self.assertEqual(versions['boundSlumber']['lastsForAsLongAs'],
                         'one month per caster level')
        self.assertTrue(versions['hedgedPrison']['transportedTo']
                        ['orOtherwiseBroughtWithin']['aConfinedArea']
                        ['fromWhich']['itCannotWander']['byAnyMeans'])
        self.assertTrue(versions['metamorphosis']['assumes']
                        ['gaseousForm']['exceptFor']['itsHeadOrFace'])
        self.assertEqual(versions['minimusContainment']['shrunkTo']
                         ['aHeightOf'], '1 inch or even less')

    def test_the_dispel_immunity_and_cost(self):
        row = EFFECTS['binding'][0]
        self.assertTrue(row['notDispellable']['dispelMagic'])
        self.assertEqual(row['affectedNormallyBy'],
                         ['an antimagic field', "Mage's disjunction"])
        self.assertEqual(row['boundExtraplanar']
                         ['cannotBeSentBackToItsHomePlane']['by'],
                         ['dismissal', 'banishment', 'a similar effect'])
        self.assertIn('500 gp for each HD', row['material'])
        self.assertIn('vellum depiction or carved statuette',
                      row['material'])
        self.assertIsNone(row['duration'])


class ModifyMemoryTest(unittest.TestCase):
    """The five-minute rewrite."""

    def test_modify_memory(self):
        row = EFFECTS['modify-memory'][0]
        self.assertEqual(row['operation'], 'memory-modification')
        self.assertEqual(row['modifies']['asManyAs'], '5 minutes')
        ways = row['modifies']['ofItsMemories']['inOneOfTheFollowingWays']
        self.assertEqual(len(ways), 4)
        self.assertIn('cannot negate charm, geas/quest, suggestion',
                      ways[0])
        self.assertIn('implant a memory of an event the subject never '
                      'experienced', ways[3])
        self.assertEqual(row['casting']['rounds'], 1)
        self.assertEqual(row['onFailedSave']['youProceed']
                         ['bySpendingAsMuchAs'], '5 minutes')
        self.assertTrue(row['theSpellIsLost']['ifConcentrationIsDisturbed']
                        ['beforeTheVisualization']['isComplete'])
        self.assertEqual(row['anIllogicalModifiedMemory']
                         ['isDismissedByTheCreatureAs'],
                         ['a bad dream', 'a memory muddied by too much '
                          'wine'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class SongOfDiscordTest(unittest.TestCase):
    """The friendly-fire engine."""

    def test_song_of_discord(self):
        row = EFFECTS['song-of-discord'][0]
        self.assertEqual(row['operation'], 'discord-song')
        self.assertTrue(row['causes']['thoseWithinTheArea']
                        ['toTurnOnEachOther']['ratherThan']['attack']
                        ['theirFoes'])
        self.assertEqual(row['eachAffectedCreature']
                         ['chanceToAttackTheNearestTargetEachRound'], 50)
        self.assertTrue(row['eachAffectedCreature']['behaviorRolled']
                        ['everyRound']['atTheBeginning']['ofItsTurn'])
        self.assertTrue(row['aCreatureThatDoesNotAttackItsNearestNeighbor']
                        ['isFreeToAct']['normally']['forThatRound'])
        self.assertTrue(row['forcedAttackers']['employ']
                        ['choosing']['theirDeadliestSpells'])
        self.assertTrue(row['forcedAttackers']['doNotHarm']
                        ['targetsThatHaveFallen']['unconscious'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))


class SymbolTrioTest(unittest.TestCase):
    """Insanity, sleep, and stunning on the shared prose."""

    def test_symbol_of_insanity(self):
        row = EFFECTS['symbol-of-insanity'][0]
        self.assertEqual(row['operation'], 'symbol-rune')
        self.assertEqual(row['source']['heading'], 'Symbol of Insanity')
        insane = (row['effect']['everyCreatureWithin']
                  ['theSymbolOfInsanity']['instead']['becomes']
                  ['permanentlyInsane'])
        self.assertTrue(insane['asTheInsanitySpell'])
        self.assertEqual(row['noHitPointLimit']['onceTriggered']
                         ['simplyRemainsActive'],
                         '10 minutes per caster level')
        self.assertEqual(row['magicTrapNote']['dc'],
                         '33 (25 + spell level)')
        self.assertEqual(row['saveType'], 'will')
        self.assertIsNone(row['duration'])

    def test_symbol_of_sleep(self):
        row = EFFECTS['symbol-of-sleep'][0]
        self.assertEqual(row['source']['heading'], 'Symbol of Sleep')
        slumber = (row['effect']['allCreatures']['theSymbolOfSleep']
                   ['instead']['fall']['into']['aCatatonicSlumber'])
        self.assertEqual(slumber['forDuration'], '3d6x10 minutes')
        self.assertEqual(row['effect']['allCreatures']['ofHdOrLess'], 10)
        self.assertTrue(slumber['unlikeTheSleepSpell']
                        ['sleepingCreatures']['cannotBeAwakened']
                        ['byNonmagicalMeans']['beforeThisTimeExpires'])
        self.assertEqual(row['magicTrapNote']['dc'],
                         '30 (25 + spell level)')
        self.assertIn('noHitPointLimit', row)

    def test_symbol_of_stunning_keeps_the_budget(self):
        row = EFFECTS['symbol-of-stunning'][0]
        self.assertEqual(row['source']['heading'], 'Symbol of Stunning')
        stunned = (row['effect']['allCreatures']['theSymbolOfStunning']
                   ['instead']['become']['stunned'])
        self.assertEqual(stunned['forRounds'], '1d6')
        self.assertEqual(row['trigger']['combinedTotal']
                         ['currentHitPoints']['doNotExceed'], 150)
        self.assertNotIn('noHitPointLimit', row)
        self.assertIn('150 hit points', row['onceTriggered']['lastsFor'])
        self.assertEqual(row['magicTrapNote']['dc'],
                         '32 (25 + spell level)')

    def test_the_symbol_dcs_and_costs_escalate(self):
        self.assertEqual(EFFECTS['symbol-of-insanity'][0]
                         ['magicTrapNote']['dc'],
                         '33 (25 + spell level)')
        self.assertEqual(EFFECTS['symbol-of-sleep'][0]
                         ['magicTrapNote']['dc'],
                         '30 (25 + spell level)')
        self.assertIn('at least 1,000 gp',
                      EFFECTS['symbol-of-sleep'][0]['material'])
        self.assertIn('at least 5,000 gp',
                      EFFECTS['symbol-of-insanity'][0]['material'])
        self.assertIn('at least 5,000 gp',
                      EFFECTS['symbol-of-stunning'][0]['material'])


class EnchantmentClosureTest(unittest.TestCase):
    """The school seals: 31/31 typed; the others stay sealed."""

    def test_the_compulsion_closer_is_typed(self):
        for sid in ('antipathy', 'binding', 'modify-memory',
                    'song-of-discord', 'symbol-of-insanity',
                    'symbol-of-sleep', 'symbol-of-stunning', 'sympathy'):
            self.assertIn(sid, EFFECTS, sid)

    def test_enchantment_school_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in sorted(spells.items())
                   if s.get('schoolId', '').startswith('enchantment')
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [])

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('conjuration', 'necromancy', 'transmutation',
                       'divination', 'abjuration', 'evocation'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
