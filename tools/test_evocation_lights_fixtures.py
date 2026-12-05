"""The Evocation light family and the odd fixtures close — the school is
fully typed.

Fourteen spells against SPELLBOOK.txt prose. The light/darkness aura spells
share the `light-and-darkness` operation (darkness 20 ft, deeper darkness
60 ft, daylight 60 bright + 60 dim, each with the counters/dispels ladder
and the lightproof-covering / negation rules). The fixtures are their own
operations: dancing lights, continual flame, faerie fire, invisibility
purge, contingency, earthquake's terrain table, the helping hand's locate
table, imbue with spell ability's HD table, Leomund's tiny hut, miracle's
two request tiers, and sending. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
IDS = ['contingency', 'continual-flame', 'dancing-lights', 'darkness', 'daylight',
       'deeper-darkness', 'earthquake', 'faerie-fire', 'helping-hand',
       'imbue-with-spell-ability', 'invisibility-purge', 'leomunds-tiny-hut',
       'miracle', 'sending']


class LightFamilyTest(unittest.TestCase):
    """The aura spells and the glow outlines."""

    def test_darkness_and_deeper_darkness_share_the_machinery(self):
        darkness = EFFECTS['darkness'][0]
        deeper = EFFECTS['deeper-darkness'][0]
        for row in (darkness, deeper):
            self.assertEqual(row['operation'], 'light-and-darkness')
            self.assertEqual(row['allCreaturesGain']['concealment'],
                             '20% miss chance')
            self.assertTrue(row['allCreaturesGain']['evenDarkvisionAndLowLight'])
            self.assertTrue(row['normalLightsCannotBrightenTheArea'])
            self.assertTrue(row['lightproofCoveringBlocksTheEffect'])
        self.assertEqual((darkness['radiusFt'], deeper['radiusFt']), (20, 60))
        self.assertTrue(deeper['counters']['including'])
        self.assertIn('daylight', deeper['counters']['including'])

    def test_daylight(self):
        row = EFFECTS['daylight'][0]
        self.assertEqual((row['brightLightRadiusFt'], row['dimLightBeyondFt']),
                         (60, 60))
        self.assertTrue(row['brightLightPenaltiesApply'])
        self.assertIn('not affected by this spell', row['notTrueDaylight'])
        self.assertEqual(row['counters']['suchAs'], ['darkness'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10,
                                               dismissible=True))

    def test_dancing_lights(self):
        row = EFFECTS['dancing-lights'][0]
        self.assertEqual(len(row['versions']), 3)
        self.assertEqual(row['mustStayWithinFtRadiusAreaOfEachOther'], 10)
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='minute', amount=1,
                                               dismissible=True))

    def test_continual_flame(self):
        row = EFFECTS['continual-flame'][0]
        self.assertIn('no heat', row['flame'])
        self.assertTrue(row['canBeCoveredAndHiddenButNotSmotheredOrQuenched'])
        self.assertIn('50 gp', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))

    def test_faerie_fire(self):
        row = EFFECTS['faerie-fire'][0]
        self.assertIn('darkness', row['negates']['concealment'][0])
        self.assertIn('blur', row['negates']['concealment'])
        self.assertIn('invisibility', row['negates']['concealment'])
        self.assertEqual(row['color']['choices'], ['blue', 'green', 'violet'])
        self.assertTrue(row['causesNoHarm'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1,
                                               dismissible=True))

    def test_invisibility_purge(self):
        row = EFFECTS['invisibility-purge'][0]
        self.assertEqual(row['sphere']['radiusFtPerCasterLevel'], 5)
        self.assertTrue(row['negatesAllFormsOfInvisibility'])
        self.assertIn('unstated in the source', row['sourceNote'])


class FixtureTest(unittest.TestCase):
    """Contingency, earthquake, the hand, the imbue, the hut, miracle,
    sending."""

    def test_contingency(self):
        row = EFFECTS['contingency'][0]
        self.assertEqual(row['operation'], 'contingency')
        self.assertIn('maximum 6th', row['companionSpell']['maximumLevel'])
        self.assertTrue(row['companionSpell']['mustAffectYourPerson'])
        self.assertIn('10 minutes', row['castingTime'])
        self.assertTrue(row['trigger']['occursRegardlessOfWhetherYouWantItTo'])
        self.assertIn('dispels the first', row['oneAtATime'])
        self.assertIn('1,500 gp', row['focus'])

    def test_earthquakes_terrain_table(self):
        row = EFFECTS['earthquake'][0]
        self.assertEqual(row['lastsForRounds'], 1)
        self.assertEqual(row['creaturesOnTheGround']['spellcasters']
                         ['concentrationDc'], '20 + spell level')
        terrain = row['byTerrain']
        self.assertIn('8d6', terrain['caveCavernOrTunnel']['roofCollapses'])
        self.assertEqual(terrain['structure']['damage'], 100)
        self.assertTrue(terrain['structure']['hardnessDoesNotReduce'])
        self.assertEqual(terrain['openGround']['fissures']
                         ['groundCreatures25PercentToFallIn'], True)
        self.assertEqual(terrain['openGround']['fissures']['grindShutAtTheEnd'],
                         'killing any creatures still trapped within')
        self.assertTrue(terrain['riverLakeOrMarsh']['marshBecomesQuicksand'])
        pinned = row['pinnedBeneathRubble']
        self.assertIn('1d6', pinned['nonlethalPerMinute'])
        self.assertIn('until freed or dead', pinned['unconscious'])
        self.assertEqual(row['duration'], dict(unit='round', amount=1))

    def test_helping_hand(self):
        row = EFFECTS['helping-hand'][0]
        self.assertEqual(len(row['locate']['timeTable']), 7)
        self.assertEqual(row['locate']['timeTable'][0],
                         dict(distance='100 ft. or less', time='1 round'))
        self.assertEqual(row['locate']['timeTable'][-1]['time'], '4 hours')
        self.assertTrue(row['locate']['findsTheClosestMatchingCreature'])
        self.assertIn('outstretched palm', row['locate']
                      ['noSubjectWithinFiveMilesAfterFourHours'])
        self.assertEqual(row['cannotTravelMoreThanMilesFromWhereItAppeared'], 5)

    def test_imbue_with_spell_ability(self):
        row = EFFECTS['imbue-with-spell-ability'][0]
        self.assertEqual(row['recipient'], dict(intelligenceAtLeast=5,
                                                wisdomAtLeast=9))
        self.assertEqual([(tier['hitDice'], tier['spells'])
                          for tier in row['hdTable']],
                         [('2 or lower', 'one 1st-level spell'),
                          ('3-4', 'one or two 1st-level spells'),
                          ('5 or higher', 'one or two 1st-level spells and '
                                          'one 2nd-level spell')])
        self.assertIn('your level', row['variableCharacteristicsUse'])
        self.assertTrue(row['lastsUntilDischarged'])
        self.assertEqual(row['duration'], dict(kind='permanent', dismissible=True))

    def test_leomunds_tiny_hut(self):
        row = EFFECTS['leomunds-tiny-hut'][0]
        self.assertTrue(row['occupants']['youPlusAsManyAsNineOtherMediumCreatures'])
        self.assertTrue(row['ifYouLeaveTheHutTheSpellEnds'])
        self.assertEqual(row['temperature']['interiorDegreesF'], 70)
        self.assertIn('75+ mph', row['wind']['hurricaneOrGreater'])
        self.assertIn('total concealment',
                      str(row['occupants']['cannotBeSeenFromOutside']))
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=2,
                                               dismissible=True))

    def test_miracle(self):
        row = EFFECTS['miracle'][0]
        self.assertEqual(row['operation'], 'miracle')
        standard = row['standardRequests']
        self.assertEqual(len(standard['effects']), 4)
        self.assertTrue(standard['noXpCost'])
        self.assertEqual(row['powerfulRequests']['xpCost'], 5000)
        self.assertEqual(len(row['powerfulRequests']['examples']), 3)
        self.assertIn('a 9th-level spell', row['duplicated']['saveDcsAsFor'])
        self.assertIn('more than 100 gp', row['duplicated']
                      ['componentsOverGp'])
        self.assertIsNone(row['duration'])

    def test_sending(self):
        row = EFFECTS['sending'][0]
        self.assertIn('twenty-five words or less', row['message'])
        self.assertEqual(row['intelligenceScoreAsLowAs'], 1)
        self.assertTrue(row['notObligatedToAct'])
        self.assertIn('5% chance', row['crossPlane']['notSamePlane'])
        self.assertEqual(row['duration'], dict(unit='round', amount=1))


class EvocationSchoolClosedTest(unittest.TestCase):
    """The school is fully typed — every Evocation spell carries effects."""

    def test_the_evocation_school_is_closed(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Evocation' in s['schoolFull'])
        self.assertEqual(untyped, [])

    def test_all_14_final_spells_are_typed(self):
        for sid in IDS:
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
