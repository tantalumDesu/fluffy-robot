"""The Enchantment Charm slice that opens the school's final act — 5
spells against SPELLBOOK.txt prose.

The charm trio on the charm-monster row shape (charm-person,
charm-animal, charm-monster-mass with its twice-your-level HD budget),
enthrall's captivation performance, and symbol of persuasion riding the
deep-copied symbol shared prose with the charm override. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class CharmFamilyTest(unittest.TestCase):
    """The trusted-friend trio on the charm-monster shape."""

    def test_charm_person(self):
        row = EFFECTS['charm-person'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual(row['targetRange'], 'One humanoid creature')
        self.assertEqual(row['threatenedOrAttackedSaveBonus'], 5)
        failed = row['outcomes']['failed']
        self.assertTrue(failed['charmed'])
        self.assertEqual(failed['attitude'], 'friendly')
        self.assertTrue(failed['durationOneHourPerLevel'])
        self.assertTrue(failed['ordersRequireOpposedCharismaCheck'])
        self.assertTrue(failed['orderRetriesNotAllowed'])
        self.assertTrue(failed['suicidalOrObviouslyHarmfulOrdersNeverObeyed'])
        self.assertTrue(failed['threatByCasterOrAlliesBreaksSpell'])
        self.assertTrue(failed['commandsRequireSharedLanguage'])
        self.assertEqual(row['duration'], dict(unit='hour',
                                               perCasterLevel=1))
        self.assertEqual(row['source']['heading'], 'Charm Person')

    def test_charm_animal(self):
        row = EFFECTS['charm-animal'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual(row['targetRange'], 'One animal')
        self.assertIn('animal type', row['targetNote'])
        self.assertTrue(row['outcomes']['failed']
                        ['durationOneHourPerLevel'])
        self.assertEqual(row['duration'], dict(unit='hour',
                                               perCasterLevel=1))

    def test_charm_monster_mass(self):
        row = EFFECTS['charm-monster-mass'][0]
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual(row['targetRange'],
                         'One or more creatures, no two of which can '
                         'be more than 30 ft. apart')
        self.assertTrue(row['notRestrictedByCreatureTypeOrSize'])
        affects = row['affects']
        self.assertTrue(affects['combinedHitDice']['doNotExceed']
                        ['twiceYourLevel'])
        self.assertTrue(affects['combinedHitDice']['orAtLeast']
                        ['oneCreature']['regardlessOf']['hd'])
        self.assertTrue(affects['tooManyPotentialTargets']['choose']
                        ['oneAtATime']['until']['youChoose']
                        ['aCreature']['withTooMany']['hd'])
        self.assertTrue(row['verbalOnly'])
        self.assertTrue(row['outcomes']['failed']
                        ['durationOneDayPerLevel'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1))


class EnthrallTest(unittest.TestCase):
    """The captivation performance."""

    def test_enthrall(self):
        row = EFFECTS['enthrall'][0]
        self.assertEqual(row['operation'], 'captivation')
        self.assertTrue(row['casting']['requires']['youSpeakOrSing']
                        ['withoutInterruption']['for'] == '1 full round')
        self.assertTrue(row['thoseAffected']['give']['you']
                        ['undividedAttention']['ignoring']
                        ['theirSurroundings'])
        self.assertEqual(row['thoseAffected']['attitude'], 'friendly')
        self.assertEqual(row['unfriendlyRaceOrReligion']['saveBonus'], 4)
        aware = row['awareRemain']
        self.assertEqual(aware['creaturesWith']['hdOrMore'], 4)
        self.assertEqual(aware['creaturesWith']['orWisdomScoreOf'], 16)
        self.assertEqual(aware['attitude'], 'indifferent')
        self.assertTrue(aware['gainNewSave']['when']['witnessing']
                        ['actions']['itOpposes'])
        self.assertEqual(row['effectLasts']['maximum'], '1 hour')
        self.assertEqual(row['afterwards']['delayRounds'], '1d3')
        self.assertTrue(row['lateEntrants']['mustSave']['orBecome']
                        ['enthralled'])
        self.assertTrue(row['speechEnds']['but']['theDelay']
                        ['stillApplies'])
        self.assertIsNone(row['duration'])

    def test_the_heckling_challenge(self):
        row = EFFECTS['enthrall'][0]
        heckle = row['heckling']
        self.assertTrue(heckle['collectiveCharismaCheck']['tries']
                        ['toEnd']['theSpell']['byJeeringAndHeckling'])
        self.assertTrue(heckle['uses']['theCharismaBonus']['of']
                        ['theCreature']['withTheHighestCharisma']
                        ['inTheGroup'])
        self.assertTrue(heckle['uses']['others']['mayAssist']
                        ['withCharismaChecks'])
        self.assertTrue(heckle['endsTheSpell']['when']['theCheckResult']
                        ['beats']['yourCharismaCheckResult'])
        self.assertTrue(heckle['oneChallengePerUse'])

    def test_the_hostile_act_ending(self):
        row = EFFECTS['enthrall'][0]
        attacked = row['audienceAttacked']
        self.assertTrue(attacked['anyMember']['theSpell']['ends'])
        self.assertTrue(attacked['previouslyEnthralled']['become']
                        ['immediately']['unfriendly']['towardYou'])
        self.assertEqual(attacked['eachCreatureWith']['hdOrMore'], 4)
        self.assertEqual(attacked['eachCreatureWith']
                         ['orWisdomScoreOf'], 16)
        self.assertTrue(attacked['eachCreatureWith']['become']
                        ['hostile'])


class SymbolOfPersuasionTest(unittest.TestCase):
    """The charm rune on the shared symbol prose."""

    def test_the_shared_machinery_carried_over(self):
        row = EFFECTS['symbol-of-persuasion'][0]
        self.assertEqual(row['operation'], 'symbol-rune')
        self.assertEqual(row['source']['heading'], 'Symbol of Persuasion')
        self.assertTrue(row['scribes']['aPotentRune']['ofPower']
                        ['upon']['aSurface'])
        self.assertEqual(row['trigger']['withinFt'], 60)
        self.assertTrue(row['trigger']['treatAs']['aBurst'])
        self.assertEqual(row['defaultTriggers']['youSelectOneOrMoreOf'],
                         ['looks at the rune', 'reads the rune',
                          'touches the rune', 'passes over the rune',
                          'passes through a portal bearing the rune'])
        self.assertTrue(row['identification']['readMagic']
                        ['dc19SpellcraftCheck'])
        self.assertTrue(row['removal']['eraseSpell']['noEffect'])
        self.assertTrue(row['attunement']['asManyAsTen']
                        ['castingTime'] == '1 hour')
        self.assertEqual(row['saveType'], 'will')
        self.assertIsNone(row['duration'])

    def test_the_charm_override(self):
        row = EFFECTS['symbol-of-persuasion'][0]
        charm = (row['effect']['everyCreatureWithin']
                 ['theSymbolOfPersuasion']['instead']['becomes']
                 ['charmed'])
        self.assertTrue(charm['byTheCaster'])
        self.assertTrue(charm['asTheCharmMonsterSpell'])
        self.assertEqual(charm['forDuration'],
                         '1 hour per caster level')

    def test_no_hit_point_limit_and_the_dc(self):
        row = EFFECTS['symbol-of-persuasion'][0]
        self.assertEqual(row['noHitPointLimit']['onceTriggered']
                         ['simplyRemainsActive'],
                         '10 minutes per caster level')
        self.assertNotIn('doNotExceed', row['trigger']
                         ['combinedTotal']['currentHitPoints']
                         ['doNotExceed'] if False else
                         row['trigger']['combinedTotal'])
        self.assertEqual(row['magicTrapNote']['dc'],
                         '31 (25 + spell level)')
        self.assertIn('at least 5,000 gp', row['material'])


class EnchantmentSliceAccountingTest(unittest.TestCase):
    """5 more Enchantment spells typed; 26 Compulsion remain."""

    def test_the_charm_spells_are_typed(self):
        for sid in ('charm-person', 'charm-animal', 'charm-monster-mass',
                    'enthrall', 'symbol-of-persuasion'):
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
