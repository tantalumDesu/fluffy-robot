"""The Necromancy undead-command slice — 8 spells against SPELLBOOK.txt
prose.

The animate-dead HD economy (twice-caster-level creation, the 4-HD-per-
level control cap with the excess-release rule and the cleric exemption),
chill touch's two-sided touch (1d6 + Str damage against the living,
panicked flight against the undead), the command/control pair with their
Charisma-check and voice-only command rules, disrupt undead's positive-
energy ray, halt undead's attack-breaks-it clause, spectral hand's 1d4
life-force stake with its AC and evasion machinery, and vampiric touch's
temporary-hit-point drain capped at the subject's current hp +10. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AnimateDeadTest(unittest.TestCase):
    """The skeleton/zombie creator."""

    def test_animate_dead(self):
        row = EFFECTS['animate-dead'][0]
        self.assertEqual(row['operation'], 'undead-animation')
        self.assertEqual(row['creates'], ['undead skeletons', 'zombies'])
        self.assertTrue(row['undead']['followYour']['spokenCommands'])
        self.assertTrue(row['undead']['remainAnimated']['until']
                        ['destroyed'])
        self.assertTrue(row['destroyed']['skeletonOrZombie']
                        ['cantBeAnimatedAgain'])
        self.assertEqual(row['hdCreated']['perCasting']['notMoreThan'],
                         'twice your caster level of undead HD')
        self.assertTrue(row['hdCreated']['desecrate']['doubles']
                        ['thisLimit'])
        self.assertEqual(row['control']['perCasterLevel'],
                         '4 HD worth of undead creatures')
        self.assertTrue(row['control']['excess']['newlyCreated']
                        ['fallUnderYourControl'])
        self.assertTrue(row['control']['excess']['fromPreviousCastings']
                        ['becomeUncontrolled'])
        self.assertTrue(row['clericalCommandOrRebuke']['doesNotCount']
                        ['towardTheLimit'])
        self.assertTrue(row['skeletons']['createdOnlyFrom']
                        ['aMostlyIntact']['corpseOrSkeleton']['theCorpse']
                        ['mustHave']['bones'])
        self.assertTrue(row['zombies']['createdOnlyFrom']
                        ['aMostlyIntactCorpse']['mustBe']
                        ['aCreatureWith']['trueAnatomy'])
        self.assertIn('black onyx', row['material'])
        self.assertIn('25 gp', row['material'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class ChillTouchTest(unittest.TestCase):
    """The two-sided touch."""

    def test_chill_touch(self):
        row = EFFECTS['chill-touch'][0]
        self.assertEqual(row['operation'], 'damage-delivery')
        self.assertEqual((row['damage']['energy'], row['damage']['dice']),
                         ('negative energy', '1d6'))
        self.assertEqual(row['touchedCreatureAlsoTakes']
                         ['strengthDamage']['points'], 1)
        self.assertTrue(row['touchedCreatureAlsoTakes']['unless']
                        ['aSuccessful']['fortitude']['savingThrow'])
        self.assertTrue(row['touches']['upTo']['onePerLevel']
                        ['meleeTouchAttack']['each'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class UndeadCommandTest(unittest.TestCase):
    """The command/control pair."""

    def test_command_undead(self):
        row = EFFECTS['command-undead'][0]
        self.assertEqual(row['operation'], 'undead-command')
        self.assertTrue(row['grantsSomeDegreeOf']['controlOver']
                        ['anUndeadCreature'])
        intel = row['intelligentSubject']
        self.assertTrue(intel['perceivesYourWordsAndActions']
                        ['inTheMostFavorableWay']['attitudeTreatedAs']
                        ['friendly'])
        self.assertTrue(intel['orders']['require']
                        ['anOpposedCharismaCheck']['toConvince']
                        ['itToDo']['anythingItWouldntOrdinarilyDo'])
        self.assertEqual(intel['orders']['neverObeys'],
                         ['suicidal orders', 'obviously harmful orders'])
        nonint = row['nonintelligent']
        self.assertTrue(nonint['gets']['noSavingThrow'])
        self.assertEqual(nonint['basicCommandsOnly'],
                         ['come here', 'go there', 'fight', 'stand still'])
        self.assertTrue(row['spellBrokenBy']['anyAct']
                        ['byYouOrYourApparentAllies']['thatThreatens']
                        ['theCommandedUndead'])
        self.assertTrue(row['commands']['notTelepathic']['theUndeadMust']
                        ['beAbleToHear']['you'])
        self.assertIn('raw meat', row['material'])
        self.assertIn('splinter of bone', row['material'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1))

    def test_control_undead(self):
        row = EFFECTS['control-undead'][0]
        self.assertEqual(row['operation'], 'undead-control')
        self.assertTrue(row['commandBy']['voice'])
        self.assertTrue(row['understandYou']['noMatterWhatLanguage']
                        ['youSpeak'])
        self.assertTrue(row['withoutVocalCommunication']
                        ['theControlledUndead']['doNotAttack']['you'])
        self.assertTrue(row['atTheSpellsEnd']['theSubjects']['revertTo']
                        ['theirNormalBehavior'])
        self.assertTrue(row['intelligentUndead']['remember']
                        ['thatYouControlled']['them'])
        self.assertIn('2 HD/level', row['targetRange'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))


class HaltAndDisruptTest(unittest.TestCase):
    """The halt and the positive-energy ray."""

    def test_disrupt_undead(self):
        row = EFFECTS['disrupt-undead'][0]
        self.assertEqual(row['operation'], 'damage-delivery')
        self.assertEqual((row['damage']['energy'], row['damage']['dice']),
                         ('positive energy', '1d6'))
        self.assertEqual(row['attack'], 'ranged touch')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_halt_undead(self):
        row = EFFECTS['halt-undead'][0]
        self.assertEqual(row['operation'], 'undead-hold')
        self.assertTrue(row['renders']['upToThreeUndeadCreatures']
                        ['immobile'])
        self.assertTrue(row['nonintelligentUndead']['gets']
                        ['noSavingThrow'])
        self.assertTrue(row['intelligentUndead']['gets']['aSavingThrow'])
        self.assertTrue(row['immobile']['forTheDuration']['similarTo']
                        ['theEffectOf']['theHoldPersonSpell']
                        ['onALivingCreature'])
        self.assertTrue(row['effectBroken']['when']['theHaltedCreatures']
                        ['areAttacked'])
        self.assertTrue(row['effectBroken']['when']['theHaltedCreatures']
                        ['orTakeDamage'])
        self.assertIn('sulfur', row['material'])
        self.assertIn('garlic', row['material'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))


class SpectralHandTest(unittest.TestCase):
    """The touch-delivery hand."""

    def test_spectral_hand(self):
        row = EFFECTS['spectral-hand'][0]
        self.assertEqual(row['operation'], 'spectral-hand')
        self.assertTrue(row['ghostlyGlowingHand']['shapedFrom']
                        ['yourLifeForce'])
        self.assertEqual(row['castingCost']['youLose']['hp'], '1d4')
        self.assertTrue(row['hitPointsReturn']['when']['theSpellEnds']
                        ['evenIfItIsDispelMagic']['dispelled'])
        self.assertTrue(row['butNot']['ifTheHandIs']['destroyed'])
        self.assertEqual(row['deliverable']['anyTouchRangeSpell']
                         ['youCast']['ofLevelOrLower'], 4)
        self.assertEqual(row['meleeTouchAttackRoll']['bonus'], 2)
        self.assertTrue(row['strikesFrom']['yourDirection'])
        self.assertTrue(row['cannot']['flankTargets'])
        self.assertTrue(row['incorporeal']['cannotBeHarmed']['by']
                        ['normalWeapons'])
        self.assertEqual(row['armorClass']['atLeast'], 22)
        self.assertTrue(row['armorClass']['intelligenceModifier']
                        ['applies']['asIf']['itWere']['theHands']
                        ['dexterityModifier'])
        self.assertTrue(row['saveBonuses']['yours'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))


class VampiricTouchTest(unittest.TestCase):
    """The temporary-hit-point drain."""

    def test_vampiric_touch(self):
        row = EFFECTS['vampiric-touch'][0]
        self.assertEqual(row['operation'], 'vampiric-touch')
        self.assertTrue(row['requires']['aSuccessful']['melee']
                        ['touchAttack'])
        self.assertEqual((row['touchDeals']['dicePerTwoCasterLevels'],
                          row['touchDeals']['maximumDice']),
                         ('1d6', '10d6'))
        self.assertTrue(row['youGain']['temporaryHitPoints']['equal']
                        ['toTheDamage']['youDeal'])
        self.assertEqual(row['cantGainMoreThan']['theSubjects']
                         ['currentHitPoints']['plus'], 10)
        self.assertTrue(row['cantGainMoreThan']['theSubjects']
                        ['currentHitPoints']['whichIs']['enoughToKill']
                        ['theSubject'])
        self.assertTrue(row['temporaryHitPoints']['disappear']
                        ['oneHourLater'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class NecromancySliceAccountingTest(unittest.TestCase):
    """8 more Necromancy spells typed; closed schools stay closed."""

    def test_the_undead_command_spells_are_typed(self):
        for sid in ('animate-dead', 'chill-touch', 'command-undead',
                    'control-undead', 'disrupt-undead', 'halt-undead',
                    'spectral-hand', 'vampiric-touch'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination', 'abjuration'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
