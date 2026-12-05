"""The Enchantment Compulsion opener — 10 spells against
SPELLBOOK.txt prose.

Animal messenger's compelled Tiny courier, the calming pair (calm
animals' 2d4+CL HD pool, calm emotions' suppression machinery), the
verbal-command pair with the five command words, deep slumber on
sleep's row shape at 10 HD, dominate animal's mental link, hold animal
on hold-person's shape, lullaby's drowsiness penalties, and the zone of
truth emanation. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AnimalMessengerTest(unittest.TestCase):
    """The compelled Tiny courier."""

    def test_animal_messenger(self):
        row = EFFECTS['animal-messenger'][0]
        self.assertEqual(row['operation'], 'animal-errand')
        compelled = row['compels']['aTinyAnimal']
        self.assertTrue(compelled['toGoTo']['aSpotYouDesignate'])
        self.assertTrue(compelled['cannotBe']['tamedOrTrainedBySomeoneElse']
                        ['including'] == ['familiars', 'animal companions'])
        self.assertTrue(row['directions']['mustBeSimple']['because']
                        ['theAnimalDependsOn']['yourKnowledge'])
        self.assertTrue(row['carrying']['itWaits']
                        ['atTheDesignatedLocation']['until']
                        ['theDuration']['expires'])
        self.assertTrue(row['carrying']['recipientGains']
                        ['noSpecialAbility']['toCommunicate']
                        ['withTheAnimal'])
        self.assertIn('morsel of food', row['material'])
        self.assertEqual(row['targetRange'], 'One Tiny animal')
        self.assertTrue(row['spellResistance'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1))


class CalmingPairTest(unittest.TestCase):
    """Calm animals and calm emotions."""

    def test_calm_animals(self):
        row = EFFECTS['calm-animals'][0]
        self.assertEqual(row['operation'], 'calming')
        pool = row['maxHitDiceAffected']
        self.assertEqual(pool['dice'], '2d4')
        self.assertTrue(pool['plusCasterLevel'])
        self.assertEqual(row['onlyOrdinaryAnimals']['intelligenceScoresOf'],
                         [1, 2])
        self.assertTrue(row['subjects']['allSameKind'])
        self.assertEqual(row['subjects']['withinFtOfEachOther'], 30)
        self.assertEqual(row['saveAllowedOnlyFor'],
                         ['dire animals', 'animals trained to attack '
                          'or guard'])
        affected = row['affectedCreatures']
        self.assertTrue(affected['remainWhereTheyAre'])
        self.assertTrue(affected['notHelpless'])
        self.assertTrue(row['anyThreat']['breaksTheSpell']
                        ['onTheThreatenedCreatures'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))

    def test_calm_emotions(self):
        row = EFFECTS['calm-emotions'][0]
        self.assertEqual(row['operation'], 'calming')
        self.assertTrue(row['youHave']['noControl']
                        ['overTheAffectedCreatures'])
        affected = row['affectedCreatures']
        self.assertTrue(affected['cannotTake']['violentActions']
                        ['althoughThey']['canDefendThemselves'])
        suppresses = row['automaticallySuppresses']
        self.assertTrue(suppresses['butDoesNotDispel'])
        self.assertEqual(suppresses['moraleBonusesGrantedBy'],
                         ['bless', 'good hope', 'rage'])
        self.assertEqual(suppresses['negating'],
                         ["a bard's ability to inspire courage",
                          "a barbarian's rage ability"])
        self.assertTrue(suppresses['fearEffects'])
        self.assertTrue(suppresses['removes']['theConfusedCondition']
                        ['fromAllTargets'])
        self.assertTrue(row['whenTheSpellEnds']['theOriginalSpellOrEffect']
                        ['takesHoldAgain'])
        self.assertTrue(row['aggressiveActionAgainstOrDamageDealtTo']
                        ['aCalmedCreature']['immediatelyBreaksTheSpell']
                        ['onAllCalmedCreatures'])
        self.assertEqual(row['duration']['dismissible'], True)


class VerbalCommandPairTest(unittest.TestCase):
    """Command and command, greater — the five words."""

    def test_the_five_commands(self):
        for sid in ('command', 'command-greater'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'verbal-command')
            self.assertTrue(row['verbalOnly'])
            self.assertEqual(len(row['youMaySelectFrom']), 5)
            self.assertTrue(row['ifTheSubjectCantCarryOut']['yourCommand']
                            ['onItsNextTurn']['theSpellAutomaticallyFails'])
            self.assertEqual(row['saveType'], 'will')

    def test_command(self):
        row = EFFECTS['command'][0]
        self.assertEqual(row['targetRange'], 'One living creature')
        self.assertEqual(row['duration'], dict(unit='round', amount=1))

    def test_command_greater(self):
        row = EFFECTS['command-greater'][0]
        self.assertEqual(row['affectsUpTo']['creaturesPerLevel'], 1)
        self.assertTrue(row['theActivities']['continue']['beyond1Round'])
        self.assertTrue(row['repeatedSaves']['atTheStartOf']
                        ['eachCommandedCreaturesAction']['afterTheFirst'])
        self.assertTrue(row['repeatedSaves']['anotherWillSave']
                        ['toAttemptToBreakFree']['fromTheSpell'])
        self.assertTrue(row['eachCreature']['mustReceive']
                        ['theSameCommand'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))


class DeepSlumberTest(unittest.TestCase):
    """Sleep's row shape at 10 HD."""

    def test_deep_slumber(self):
        row = EFFECTS['deep-slumber'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual(row['hitDicePool'], 10)
        self.assertEqual(row['poolAllocation'],
                         'fewest-first-closest-first-wasted-remainder')
        self.assertEqual(row['unlikeSleep']['affectsHd'], 10)
        self.assertEqual(row['excludesCreatureTypes'],
                         ['construct', 'undead'])
        self.assertTrue(row['wakeOnDamage'])
        self.assertTrue(row['wakeByStandardAction'])
        self.assertIn('helpless', row['targetNote'])
        self.assertIn('fine sand', row['material'])
        self.assertEqual(row['outcomes']['failed']['conditionId'],
                         'helpless')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))


class DominateAnimalTest(unittest.TestCase):
    """The mental-link dominator."""

    def test_dominate_animal(self):
        row = EFFECTS['dominate-animal'][0]
        self.assertEqual(row['operation'], 'mental-domination')
        self.assertEqual(row['directsWith']['simpleCommands'],
                         ['Attack', 'Run', 'Fetch'])
        ignored = row['ignoredCommands']
        self.assertTrue(ignored['areSimply']['ignored'])
        self.assertTrue(ignored['suicidalOrSelfDestructive']['including']
                        ['anOrderToAttack']['aCreatureTwoOrMoreSizeCategoriesLarger']
                        ['thanTheDominatedAnimal'])
        self.assertTrue(row['establishes']['aMentalLink']
                        ['betweenYouAndTheSubject'])
        self.assertTrue(row['theAnimal']['canBeDirected']
                        ['bySilentMentalCommand']['asLongAs']
                        ['itRemainsInRange'])
        self.assertFalse(row['theAnimal']['youDoNotReceive']
                         ['directSensoryInput'] is False)
        self.assertEqual(row['changingInstructionsOrNewCommand']
                         ['equivalentTo'], 'redirecting a spell')
        self.assertEqual(row['changingInstructionsOrNewCommand']
                         ['actionCost'], 'move action')
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))


class HoldAnimalTest(unittest.TestCase):
    """Hold-person's shape pointed at animals."""

    def test_hold_animal(self):
        row = EFFECTS['hold-animal'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual(row['affectsCreatureTypes'], ['animal'])
        self.assertEqual(row['unlikeHoldPerson']['affects'],
                         'an animal instead of a humanoid')
        self.assertEqual(row['escapeSave']['onOwnTurn'], 'each-round')
        self.assertEqual(row['escapeSave']['actionCost'], 'full-round')
        self.assertTrue(row['escapeSave']['doesNotProvoke'])
        self.assertIn('piece of iron', row['arcaneMaterial'])
        self.assertEqual(row['outcomes']['failed']['conditionId'],
                         'paralyzed')
        self.assertEqual(row['outcomes']['failed']
                         ['durationRoundsPerCasterLevel'], 1)
        self.assertIsNone(row['duration'])


class LullabyTest(unittest.TestCase):
    """The drowsiness penalties."""

    def test_lullaby(self):
        row = EFFECTS['lullaby'][0]
        self.assertEqual(row['operation'], 'drowsiness')
        penalty = (row['anyCreatureWithinTheArea']['thatFails']
                   ['aWillSave']['becomes']['takingAPenalty']['on'])
        self.assertEqual(penalty['listenAndSpotChecks'], -5)
        self.assertEqual(penalty['willSavesAgainstSleepEffects'], -2)
        self.assertTrue(row['lastsFor']['asLongAs']
                        ['theCasterConcentrates'])
        self.assertEqual(row['lastsFor']['plusUpTo']
                         ['roundsPerCasterLevel'], 1)
        self.assertEqual(row['duration']['dismissible'], True)


class ZoneOfTruthTest(unittest.TestCase):
    """The truth emanation."""

    def test_zone_of_truth(self):
        row = EFFECTS['zone-of-truth'][0]
        self.assertEqual(row['operation'], 'truth-zone')
        self.assertTrue(row['creaturesWithin']['theEmanationArea']
                        ['orThoseWhoEnter']['cantSpeak']
                        ['anyDeliberateAndIntentionalLies'])
        save_when = (row['eachPotentiallyAffectedCreature']
                     ['allowedASave']['when'])
        self.assertTrue(save_when['theSpellIsCast'])
        self.assertTrue(save_when['orWhenFirstEntering']
                        ['theEmanationArea'])
        self.assertTrue(row['affectedCreatures']['areAware']
                        ['ofThisEnchantment'])
        self.assertTrue(row['affectedCreatures']['orBeEvasive']
                        ['asLongAs']['theyRemainWithin']
                        ['theBoundariesOfTheTruth'])
        self.assertTrue(row['creaturesWhoLeave']['theArea']
                        ['freeToSpeak']['asTheyChoose'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1))


class EnchantmentSliceAccountingTest(unittest.TestCase):
    """15 typed, 16 Compulsion remain; the six closed schools stay shut."""

    def test_the_compulsion_opener_is_typed(self):
        for sid in ('animal-messenger', 'calm-animals', 'calm-emotions',
                    'command', 'command-greater', 'deep-slumber',
                    'dominate-animal', 'hold-animal', 'lullaby',
                    'zone-of-truth'):
            self.assertIn(sid, EFFECTS, sid)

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
