"""The Enchantment mind-majors slice — 8 spells against SPELLBOOK.txt
prose.

The suggestion pair (one course of activity, save penalties for very
reasonable wording), dominate person's full telepathic-control economy,
demand (a sending that carries a suggestion), geas/quest's no-save
3d6-per-day compulsion, feeblemind's Int/Cha collapse, insanity as
continuous confusion, and mind fog's -10 competence penalty bank of
mist. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class SuggestionPairTest(unittest.TestCase):
    """One reasonable course of activity, at range."""

    def test_suggestion(self):
        row = EFFECTS['suggestion'][0]
        self.assertEqual(row['operation'], 'suggestion-compulsion')
        self.assertEqual(row['targetRange'], 'One living creature')
        course = row['theSuggestedCourse']
        self.assertTrue(course['canContinue']['forTheEntireDuration'])
        self.assertTrue(course['ifCompletableInShorterTime']
                        ['theSpellEnds']['when']['theSubject']
                        ['finishes']['whatItWasAskedToDo'])
        self.assertTrue(row['askingFor']['anObviouslyHarmfulAct']
                        ['automaticallyNegates']['theEffect']
                        ['ofTheSpell'])
        self.assertEqual(row['aVeryReasonableSuggestion']['causes']
                         ['theSave']['toBeMadeWithAPenalty']['suchAs'],
                         [-1, -2])
        self.assertTrue(row['conditionalTriggers']
                        ['ifNotMetBefore']['theSpellDuration']
                        ['expires']['theActivityIsNotPerformed'])
        self.assertIn('snake', row['material'])
        self.assertIsNone(row['duration'])

    def test_suggestion_mass(self):
        row = EFFECTS['suggestion-mass'][0]
        self.assertEqual(row['operation'], 'suggestion-compulsion')
        self.assertTrue(row['affectsMoreCreatures'])
        self.assertTrue(row['theSameSuggestion']['appliesTo']
                        ['allTheseCreatures'])
        self.assertEqual(row['targetRange'],
                         'One creature/level, no two of which can be '
                         'more than 30 ft. apart')
        self.assertIsNone(row['duration'])


class DominatePersonTest(unittest.TestCase):
    """The full telepathic-control economy."""

    def test_dominate_person(self):
        row = EFFECTS['dominate-person'][0]
        self.assertEqual(row['operation'], 'mental-domination')
        self.assertEqual(row['affectsCreatureTypes'], ['humanoid'])
        self.assertTrue(row['controls']['theActions']['of']
                        ['anyHumanoidCreature']['through']
                        ['aTelepathicLink']['thatYouEstablish']
                        ['with']['theSubjectsMind'])
        self.assertEqual(row['noCommonLanguage']['basicCommandsOnly'],
                         ['Come here', 'Go there', 'Fight',
                          'Stand still'])
        self.assertEqual(row['senseMotive']['againstDc'], 15)
        self.assertEqual(row['senseMotive']['ratherThan'], 25)
        self.assertEqual(row['changingInstructions']['equivalentTo'],
                         'redirecting a spell')
        self.assertEqual(row['changingInstructions']['actionCost'],
                         'move action')
        self.assertEqual(row['subjectsResist']['forcedToActAgainstItsNature']
                         ['receivesANewSavingThrow']['withABonus'], 2)
        self.assertTrue(row['controlRange']['unlimited']['asLongAs']
                        ['youAndTheSubject']['areOn']['theSamePlane'])
        self.assertEqual(row['dailyConcentration']['ifYouDontSpend']
                         ['atLeast'], '1 round')
        self.assertTrue(row['dailyConcentration']['theSubject']
                        ['receives']['aNewSavingThrow']['toThrowOff']
                        ['theDomination'])
        pe = row['protectionFromEvil']
        self.assertTrue(pe['canPrevent']['youFrom']['exercising']
                        ['control'])
        self.assertTrue(pe['butNeither']['preventsTheEstablishment'])
        self.assertTrue(pe['butNeither']['dispelsIt'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1))


class DemandTest(unittest.TestCase):
    """A sending that carries a suggestion."""

    def test_demand(self):
        row = EFFECTS['demand'][0]
        self.assertEqual(row['operation'], 'sending-suggestion')
        self.assertEqual(row['saveType'], 'will')
        self.assertEqual(row['saveMode'], 'partial')
        self.assertTrue(row['contacts']['aParticularCreature']
                        ['withWhich']['youAre']['familiar'])
        self.assertTrue(row['message']['twentyFiveWordsOrLess'])
        self.assertTrue(row['message']['including']['theSuggestion'])
        self.assertEqual(row['understanding']['evenIf']
                         ['theSubjectsIntelligenceScore']['asLowAs'], 1)
        self.assertEqual(row['crossPlanar']['percentageChance'], 5)
        self.assertTrue(row['theSuggestion']['which']['theSubject']
                        ['doesItsBest']['toCarryOut'])
        self.assertTrue(row['aSuccessfulWillSave']['negates']
                        ['theSuggestionEffect']['butNot']
                        ['theContactItself'])
        self.assertTrue(row['impossibleOrMeaningless']
                        ['messageUnderstood']['but']['theSuggestion']
                        ['isIneffective'])
        self.assertIn('copper wire', row['material'])
        self.assertIn('small part of the subject', row['material'])
        self.assertIsNone(row['duration'])


class GeasQuestTest(unittest.TestCase):
    """The no-save 3d6-per-day compulsion."""

    def test_geas_quest(self):
        row = EFFECTS['geas-quest'][0]
        self.assertEqual(row['operation'], 'quest-geas')
        self.assertTrue(row['functionsSimilarlyTo']['lesserGeas']
                        ['except']['itAffects']['aCreatureOfAnyHd'])
        self.assertTrue(row['functionsSimilarlyTo']['lesserGeas']
                        ['except']['allows']['noSavingThrow'])
        self.assertTrue(row['noSavingThrow'])
        damage = (row['insteadOfAbilityPenalties']['theSubjectTakes']
                  ['damageEachDayItDoesNotAttemptToFollow'])
        self.assertEqual(damage['dice'], '3d6')
        self.assertTrue(row['eachDay']['mustMake']['aFortitudeSavingThrow']
                        ['orBecome']['sickened'])
        self.assertTrue(row['theseEffectsEnd']['twentyFourHoursAfter']
                        ['theCreature']['attempts']['toResume']
                        ['theGeasQuest'])
        self.assertTrue(row['removeCurse']['ends']['it']['onlyIf']
                        ['itsCasterLevel']['atLeastTwoHigher']['than']
                        ['yourCasterLevel'])
        self.assertTrue(row['breakEnchantment']['doesNotEnd']['it'])
        self.assertEqual(row['endedBy'],
                         ['limited wish', 'miracle', 'wish'])
        self.assertEqual(row['naming']['clerics']['callTheSameSpell'],
                         'quest')
        self.assertTrue(row['verbalOnly'])
        self.assertIsNone(row['duration'])


class FeeblemindTest(unittest.TestCase):
    """The Int/Cha collapse."""

    def test_feeblemind(self):
        row = EFFECTS['feeblemind'][0]
        self.assertEqual(row['operation'], 'feeblemind')
        self.assertEqual(row['onFailedSave']['intelligence']
                         ['dropsTo'], 1)
        self.assertEqual(row['onFailedSave']['charisma']['dropsTo'], 1)
        affected = row['theAffectedCreature']
        self.assertTrue(affected['isUnableTo']['castSpells'])
        self.assertTrue(affected['isUnableTo']['communicateCoherently'])
        self.assertTrue(affected['still']['knowsWhoItsFriendsAre'])
        self.assertEqual(row['remainsUntil']['cancelledBy'],
                         ['heal', 'limited wish', 'miracle', 'wish'])
        self.assertEqual(row['anArcaneSpellcaster']['savePenalty'], -4)
        self.assertIn('mineral spheres', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class InsanityTest(unittest.TestCase):
    """Continuous confusion, permanent until greater magic."""

    def test_insanity(self):
        row = EFFECTS['insanity'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertTrue(row['suffers']['aContinuousConfusionEffect']
                        ['asTheSpell'])
        self.assertTrue(row['behaviorRidesCondition'])
        self.assertEqual(row['outcomes']['failed']['conditionId'],
                         'confused')
        self.assertTrue(row['outcomes']['failed']['continuous'])
        self.assertTrue(row['removeCurse']['doesNotRemove']['it'])
        self.assertEqual(row['restoredBy'],
                         ['greater restoration', 'heal',
                          'limited wish', 'miracle', 'wish'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class MindFogTest(unittest.TestCase):
    """The -10 competence penalty bank of mist."""

    def test_mind_fog(self):
        row = EFFECTS['mind-fog'][0]
        self.assertEqual(row['operation'], 'mind-fog')
        penalty = row['creaturesIn']['take']['aCompetencePenalty']['on']
        self.assertEqual(penalty['wisdomChecks'], -10)
        self.assertEqual(penalty['willSaves'], -10)
        self.assertTrue(row['aCreatureThatSuccessfullySaves']
                        ['isNotAffected'])
        self.assertTrue(row['aCreatureThatSuccessfullySaves']
                        ['needNotMake']['furtherSaves']['evenIf']
                        ['itRemains']['inTheFog'])
        lasts = row['affectedCreatures']['takeThePenalty']
        self.assertTrue(lasts['asLongAsTheyRemain']['inTheFog'])
        self.assertEqual(lasts['andFor']['rounds'], '2d6')
        self.assertTrue(lasts['andFor']['thereafter'])
        fog = row['theFog']
        self.assertEqual(fog['lastsFor'], '30 minutes')
        self.assertTrue(fog['isThin']['doesNotSignificantly']['hamper']
                        ['vision'])
        self.assertEqual(row['windDispersal']['moderate']['rounds'], 4)
        self.assertEqual(row['windDispersal']['strong']['rounds'], 1)
        self.assertIsNone(row['duration'])


class EnchantmentSliceAccountingTest(unittest.TestCase):
    """23 typed, 8 remain for the closing slice; closed schools stay shut."""

    def test_the_mind_majors_are_typed(self):
        for sid in ('suggestion', 'suggestion-mass', 'dominate-person',
                    'demand', 'geas-quest', 'feeblemind', 'insanity',
                    'mind-fog'):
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
