"""The Necromancy soul-utility slice that closes the school — 8 spells
against SPELLBOOK.txt prose.

Astral projection's silver-cord geography, the clone's flesh-sample
laboratory, deathwatch's five-way dying census, magic jar's
possession economy, mark of justice's undispellable curse, soul bind's
resurrection blockade, speak with dead's imprinted-memory interview,
and undeath to death — circle of death pointed at the undead. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AstralProjectionTest(unittest.TestCase):
    """The plane-walking projection."""

    def test_astral_projection(self):
        row = EFFECTS['astral-projection'][0]
        self.assertEqual(row['operation'], 'astral-projection')
        self.assertTrue(row['frees']['yourSpirit']['outOf']
                        ['yourPhysicalBody']['projecting']
                        ['anAstralBody']['onto']['anotherPlane']
                        ['altogether'])
        fellow = row['fellowTravelers']
        self.assertTrue(fellow['provided']['linkedIn']['aCircle']
                        ['withYou']['atTheTimeOf']['theCasting'])
        self.assertTrue(fellow['ifSomethingHappensTo']['you']
                        ['yourCompanions']['areStranded']
                        ['whereverYouLeftThem'])
        self.assertTrue(row['physicalBody']['leftBehind']
                        ['onTheMaterialPlane']['inAStateOf']
                        ['suspendedAnimation'])
        cord = row['silveryCord']
        self.assertTrue(cord['broken']['youAre']['killed']['astrally']
                        ['andPhysically'])
        self.assertTrue(cord['slain']['secondBodyOrAstralForm']
                        ['theCord']['returns']['toYourBody']
                        ['reviving']['it']['fromSuspendedAnimation'])
        self.assertIn('dispel magic cast upon either the physical body '
                      'or the astral form',
                      row['spellEnds']['terminatedBy']['outsideMeans'])
        self.assertIn('jacinth worth at least 1,000 gp', row['material'])
        self.assertIn('silver bar worth 5 gp', row['material'])
        self.assertIsNone(row['duration'])


class CloneTest(unittest.TestCase):
    """The flesh-sample duplicator."""

    def test_clone(self):
        row = EFFECTS['clone'][0]
        self.assertEqual(row['operation'], 'clone')
        soul = row['originalSlain']['soul']['immediately']['transfers']
        self.assertTrue(soul['to']['theClone']['creating']
                        ['aReplacement']['provided']['theSoul']
                        ['free']['andWilling']['toReturn'])
        self.assertTrue(row['originalSlain']['remains']['become']
                        ['inert']['cannotThereafter']['beRestored']
                        ['toLife'])
        self.assertTrue(row['naturalDeath']['anyCloningAttempt']
                        ['fails'])
        flesh = row['requirements']['pieceOfFlesh']
        self.assertEqual(flesh['volume'], 'at least 1 cubic inch')
        self.assertTrue(flesh['takenFrom']['theOriginalCreatures']
                        ['livingBody'])
        self.assertEqual(row['requirements']['growth']
                         ['inALaboratory']['duration'], '2d4 months')
        loss = (row['raisedFromDead']['treatAs']['theOriginal']
                ['including']['lossOf']['oneLevel'])
        self.assertEqual(loss['orConstitutionPoints'], 2)
        self.assertTrue(row['levelLoss']['whenTheOriginal']
                        ['diedAtALowerLevel']['theClone']['endsUp']
                        ['oneLevelBelow']['theLevel']['atWhich']
                        ['theOriginal']['died'])
        self.assertTrue(row['duplicates']['notEquipment'])
        self.assertIn('cost 1,000 gp', row['material'])
        self.assertIn('cost 500 gp', row['focus'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class DeathwatchTest(unittest.TestCase):
    """The dying census."""

    def test_deathwatch(self):
        row = EFFECTS['deathwatch'][0]
        self.assertEqual(row['operation'], 'deathwatch')
        known = (row['instantlyKnow']['eachCreatureWithin']['theArea']
                 ['isOneOf'])
        self.assertEqual(known,
                         ['dead',
                          'fragile (alive and wounded, with 3 or fewer '
                          'hit points left)',
                          'fighting off death (alive with 4 or more '
                          'hit points)',
                          'undead',
                          'neither alive nor dead (such as a '
                          'construct)'])
        self.assertTrue(row['seesThrough']['anySpellOrAbility']
                        ['thatAllows']['creatures']['toFeign']['death'])
        self.assertEqual(row['targetRange'], 'cone-shaped emanation')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))


class MagicJarTest(unittest.TestCase):
    """The possession economy."""

    def test_magic_jar(self):
        row = EFFECTS['magic-jar'][0]
        self.assertEqual(row['operation'], 'soul-transfer')
        self.assertTrue(row['casting']['youPlace']['yourSoul']['into']
                        ['aGemOrLargeCrystal']['knownAs']
                        ['theMagicJar'])
        self.assertTrue(row['casting']['youPlace']['leaving']
                        ['yourBody']['lifeless'])
        poss = row['possession']
        self.assertTrue(poss['fullRoundAction'])
        self.assertEqual(poss['blockedBy'],
                         ['protection from evil', 'a similar ward'])
        self.assertTrue(poss['failure']['target']['automatically']
                        ['succeeds']['on']['furtherSavingThrows']
                        ['ifYouAttempt']['toPossess']['itsBody']
                        ['again'])
        sense = row['whileInTheJar']['senseAndAttack']['anyLifeForce']
        self.assertEqual(sense['withinFtPerCasterLevel'], 10)
        self.assertEqual(row['whileInTheJar']['group']['sense']
                         ['aDifferenceOf']['hitDiceOrMore'], 4)
        self.assertIn('base attack bonus', row['successful']['youKeep'])
        self.assertIn('hit points', row['successful']['bodyRetains'])
        slain = row['hostSlain']
        self.assertTrue(slain['beyondRange']['both']['youAndTheHost']
                        ['die'])
        self.assertTrue(slain['nowhereToGo']['treatedAs']['slain'])
        self.assertEqual(row['dispellable']['at'],
                         ['the magic jar', "the host's location"])
        self.assertIn('100 gp', row['focus'])
        self.assertEqual(row['saveType'], 'will')
        self.assertIsNone(row['duration'])


class MarkOfJusticeTest(unittest.TestCase):
    """The undispellable trigger-curse."""

    def test_mark_of_justice(self):
        row = EFFECTS['mark-of-justice'][0]
        self.assertEqual(row['operation'], 'justice-mark')
        self.assertTrue(row['draws']['anIndelibleMark']['on']
                        ['theSubject'])
        self.assertTrue(row['whenActivated']['theMark']['curses']
                        ['theSubject'])
        self.assertTrue(row['effect']['identicalWith']['theEffectOf']
                        ['theBestowCurseSpell'])
        self.assertTrue(row['casting']['onlyOn']['aCreature']
                        ['willing']['orRestrained'])
        self.assertTrue(row['notDispellable'])
        self.assertEqual(row['removableBy']['via'],
                         ['break enchantment', 'limited wish', 'miracle',
                          'remove curse', 'wish'])
        self.assertTrue(row['removableBy']['removeCurse']['worksOnly']
                        ['when']['itsCasterLevel']['equalOrHigher']
                        ['yourMarkOfJustice']['casterLevel'])
        self.assertTrue(row['restrictionsApply']['regardless']
                        ['ofWhether']['theMark']['hasActivated'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class SoulBindTest(unittest.TestCase):
    """The resurrection blockade."""

    def test_soul_bind(self):
        row = EFFECTS['soul-bind'][0]
        self.assertEqual(row['operation'], 'soul-bind')
        self.assertTrue(row['draws']['theSoul']['outOf']
                        ['aNewlyDeadBody']['imprisoning']['it']
                        ['inside']['aBlackSapphireGem'])
        self.assertEqual(row['subject']['dead']['noMoreThan'],
                         '1 round per caster level')
        trapped = row['trappedSoul']
        self.assertEqual(trapped['cannotBeReturned']['through'],
                         ['clone', 'raise dead', 'reincarnation',
                          'resurrection', 'true resurrection', 'miracle',
                          'wish'])
        self.assertTrue(trapped['freedOnlyBy']['destroysTheGem'])
        self.assertTrue(trapped['freedOnlyBy']['dispelsTheSpell'])
        self.assertTrue(trapped['which']['then']['stillDead'])
        self.assertIn('1,000 gp value for every Hit Die', row['focus'])
        self.assertEqual(row['targetRange'], 'corpse')
        self.assertEqual(row['duration'], dict(kind='permanent'))


class SpeakWithDeadTest(unittest.TestCase):
    """The imprinted-memory interview."""

    def test_speak_with_dead(self):
        row = EFFECTS['speak-with-dead'][0]
        self.assertEqual(row['operation'], 'corpse-interview')
        self.assertTrue(row['grants']['theSemblanceOf']
                        ['lifeAndIntellect']['to']['aCorpse']
                        ['allowing']['it']['toAnswer']
                        ['severalQuestions']['youPut']['toIt'])
        self.assertTrue(row['questions']['onePer']['twoCasterLevels'])
        self.assertTrue(row['knowledge']['limitedTo']
                        ['whatTheCreature']['knew']['duringLife'])
        self.assertEqual(row['answers']['usually'],
                         ['brief', 'cryptic', 'repetitive'])
        self.assertTrue(row['alignment']['ifDifferent']['fromYours']
                        ['theCorpse']['gets']['aWill']['save']
                        ['toResist']['theSpell']['asIf']['itWere']
                        ['alive'])
        self.assertTrue(row['recentCasting']['withinThePastWeek']
                        ['theNewSpell']['fails'])
        self.assertTrue(row['corpse']['mustBe']['mostlyIntact']
                        ['toRespond'])
        self.assertTrue(row['corpse']['damaged']['mustHave']['aMouth']
                        ['toSpeak']['atAll'])
        person = row['notThePerson']
        self.assertTrue(person['theSoul']['hasDeparted'])
        self.assertTrue(person['cannotEven']['remember']
                        ['beingQuestioned'])
        self.assertTrue(row['undeadCorpse']['notAffected'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))


class UndeathToDeathTest(unittest.TestCase):
    """Circle of death, pointed at the undead."""

    def test_undeath_to_death(self):
        row = EFFECTS['undeath-to-death'][0]
        self.assertEqual(row['operation'], 'circle-of-death')
        self.assertEqual(EFFECTS['circle-of-death'][0]['operation'],
                         'circle-of-death')
        self.assertTrue(row['destroys']['undeadCreatures']['asNoted']
                        ['above'])
        slays = row['slays']
        self.assertEqual(slays['hdWorth'], '1d4 per caster level')
        self.assertEqual(slays['maximumDice'], '20d4')
        self.assertEqual(slays['of'], 'undead creatures')
        self.assertTrue(row['affectedFirst']['fewestHD'])
        self.assertEqual(row['noCreatureOf']['hdOrMore'], 9)
        self.assertTrue(row['insufficientHD']['areWasted'])
        self.assertIn('crushed diamond worth at least 500 gp',
                      row['material'])
        self.assertEqual(row['saveType'], 'will')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class NecromancyClosureTest(unittest.TestCase):
    """The school seals: 34/34 typed; the others stay sealed."""

    def test_the_soul_utilities_are_typed(self):
        for sid in ('astral-projection', 'clone', 'deathwatch',
                    'magic-jar', 'mark-of-justice', 'soul-bind',
                    'speak-with-dead', 'undeath-to-death'):
            self.assertIn(sid, EFFECTS, sid)

    def test_necromancy_school_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in sorted(spells.items())
                   if s.get('schoolId', '').startswith('necromancy')
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [])

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination', 'abjuration',
                       'evocation'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')
        # Conjuration keeps its known planned remainder: the summoning
        # trio (drawmijs instant summons, Leomund's secret chest, trap
        # the soul) — nothing else may reopen.
        untyped = sorted(sid for sid, s in spells.items()
                         if s.get('schoolId', '').startswith('conjuration')
                         and sid not in EFFECTS)
        self.assertEqual(untyped,
                         ['drawmijs-instant-summons',
                          'leomunds-secret-chest',
                          'trap-the-soul'])


if __name__ == '__main__':
    unittest.main()
