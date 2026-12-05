"""The Summoning-school spells typed after the creature frontier closed.

Every pin is verified against SPELLBOOK.txt's prose (fail closed): the swarm
summons resolve their creatures against `companions.verminById` and
`summonCreaturesById` through registry-qualified `creatureChoices`, the bat
and rat swarms summon swarm offers stay recorded as
`awaitingTranscription`, and the bake fails closed in both directions — an
unresolvable choice is a bake error, and a transcribed block left awaiting
promotion is a bake error too. The three Summoning-school spells whose
machinery the engine deliberately lacks (Drawmij's instant summons,
Leomund's secret chest, trap the soul) stay untyped with recorded reasons.
"""
import unittest

try:
    from .core_cache import load_core
    from . import organize_core
except ImportError:
    from core_cache import load_core
    import organize_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
COMPANIONS = CORE['companions']


class SwarmSummonsTest(unittest.TestCase):
    """The three swarm spells and their verbatim behavior rows."""

    def test_summon_swarm_resolves_the_spider_swarm_and_records_the_rest(self):
        row = EFFECTS['summon-swarm'][0]
        self.assertEqual(row['creatureChoices'],
                         [dict(registry='verminById', creatureId='spider-swarm')])
        self.assertEqual(row['awaitingTranscription'], ['Swarm of bats', 'Swarm of rats'])
        self.assertTrue(row['attacksAllOtherCreaturesInItsArea'])
        self.assertTrue(row['mayShareAreaOfOtherCreatures'])
        self.assertTrue(row['attacksOrPursuesNearestIfAreaEmpty'])
        self.assertTrue(row['casterHasNoControlOfTargetOrDirection'])

    def test_insect_plague_schedules_the_locust_swarms(self):
        row = EFFECTS['insect-plague'][0]
        self.assertEqual(row['creatureChoices'],
                         [dict(registry='verminById', creatureId='locust-swarm')])
        self.assertEqual(row['swarmCount'], dict(perThreeCasterLevels=1, maximum=6))
        self.assertTrue(row['mustFillOneContiguousArea'])
        self.assertTrue(row['mayShareAreaOfOtherCreatures'])
        self.assertTrue(row['stationaryAfterSummoned'])
        self.assertTrue(row['willNotPursueCreaturesThatFlee'])

    def test_creeping_doom_schedules_the_centipede_swarms(self):
        row = EFFECTS['creeping-doom'][0]
        self.assertEqual(row['creatureChoices'],
                         [dict(registry='verminById', creatureId='centipede-swarm')])
        self.assertEqual(row['swarmCount'], dict(perTwoCasterLevels=1, maximum=10))
        self.assertTrue(row['placementNeedNotBeAdjacent'])
        self.assertTrue(row['mayShareAreaOfOtherCreatures'])
        command = row['stationaryUnlessCommanded']
        self.assertEqual((command['commandAction'], command['commandRangeFt']),
                         ('standard', 100))
        self.assertIn('100 feet of it again', command['note'])

    def test_the_resolved_swarms_carry_their_sheet_numbers(self):
        # The rows point at real blocks: the locust swarm (CR 3) and the
        # centipede swarm (CR 4) the summons field.
        self.assertEqual(COMPANIONS['verminById']['locust-swarm']['challengeRating'], 3)
        self.assertEqual(COMPANIONS['verminById']['centipede-swarm']['challengeRating'], 4)
        self.assertEqual(COMPANIONS['verminById']['spider-swarm']['challengeRating'], 1)


class ElementalSwarmTest(unittest.TestCase):
    """The three-wave elemental summon and its explicit-obedience rules."""

    def test_the_three_waves_cover_twelve_resolvable_elementals(self):
        row = EFFECTS['elemental-swarm'][0]
        self.assertEqual(len(row['creatureChoices']), 12)
        registry = COMPANIONS['summonCreaturesById']
        for choice in row['creatureChoices']:
            self.assertEqual(choice['registry'], 'summonCreaturesById')
            self.assertIn(choice['creatureId'], registry, choice)
        sizes = {choice['creatureId'].rsplit('-', 1)[1]
                 for choice in row['creatureChoices']}
        self.assertEqual(sizes, {'large', 'huge', 'greater'})

    def test_the_waves_and_the_plane_choice(self):
        row = EFFECTS['elemental-swarm'][0]
        self.assertEqual(row['waves'], [
            dict(countDice='2d4', size='large', arrival='when the spell completes'),
            dict(countDice='1d4', size='huge', minutesAfterPreviousWave=10),
            dict(count=1, size='greater', minutesAfterPreviousWave=10)])
        self.assertEqual(row['planeChoice']['druid'], ['air', 'earth', 'fire', 'water'])
        self.assertIn('domain', row['planeChoice']['cleric'])

    def test_the_elemental_obedience_rules(self):
        row = EFFECTS['elemental-swarm'][0]
        self.assertTrue(row['maximumHitPointsPerHitDice'])
        self.assertTrue(row['elementalsObeyExplicitly'])
        self.assertTrue(row['neverAttackTheSummonerEvenIfSomeoneElseGainsControl'])
        self.assertTrue(row['noConcentrationNeededToMaintainControl'])
        self.assertTrue(row['dismissibleSinglyOrInGroupsAtAnyTime'])
        self.assertTrue(row['spellTakesTheSummonedElementsType'])


class ObjectSummonAndStormTest(unittest.TestCase):
    """The instrument summon and the staged storm."""

    def test_summon_instrument(self):
        row = EFFECTS['summon-instrument'][0]
        self.assertEqual(row['operation'], 'summon-object')
        self.assertIn('handheld musical instrument', row['object'])
        self.assertTrue(row['appearsInHandsOrAtFeet'])
        self.assertTrue(row['typicalForItsType'])
        self.assertTrue(row['onlyTheSummonerCanPlayIt'])
        self.assertTrue(row['mustBeHoldableInTwoHands'])
        self.assertTrue(row['oneInstrumentPerCasting'])

    def test_storm_of_vengeance_round_schedule(self):
        row = EFFECTS['storm-of-vengeance'][0]
        self.assertEqual(row['operation'], 'storm-of-vengeance')
        self.assertEqual(row['radiusFt'], 360)
        self.assertEqual(row['concentratedRoundsMaximum'], 10)
        rounds = row['rounds']
        self.assertEqual([r['rounds'] for r in rounds],
                         [[1], [2], [3], [4], [5, 6, 7, 8, 9, 10]])
        self.assertEqual(rounds[0]['onFailedSaveConditionId'], 'deafened')
        self.assertEqual((rounds[1]['damageType'], rounds[1]['dice']), ('acid', '1d6'))
        self.assertEqual((rounds[2]['bolts'], rounds[2]['dice']), (6, '10d6'))
        self.assertEqual(rounds[2]['save'], dict(type='reflex', mode='half'))
        self.assertEqual((rounds[3]['damageType'], rounds[3]['dice']),
                         ('bludgeoning', '5d6'))
        rules = rounds[4]['areaRules']
        self.assertEqual(rules['sightObscuredBeyondFt'], 5)
        self.assertTrue(rules['includesDarkvision'])
        self.assertTrue(rules['rangedAttacksImpossible'])
        self.assertIn('save DC + the level', rules['spellDisruptionDc'])

    def test_the_storm_rows_are_adjudicate_only(self):
        # duration=False marks the row as never applied as a spell instance
        # (its duration rides the round schedule instead).
        self.assertIsNone(EFFECTS['storm-of-vengeance'][0]['duration'])


class FailClosedValidationTest(unittest.TestCase):
    """The bake validates every summon-creature row in both directions."""

    def _rows(self):
        return {'elemental-swarm': [dict(
            operation='summon-creature', applicationMode='adjudicate',
            creatureChoices=[dict(registry='summonCreaturesById',
                                  creatureId='air-elemental-large')])]}

    def test_resolving_choices_pass(self):
        organize_core.validate_summon_creature_rows(
            self._rows(), summonCreaturesById=COMPANIONS['summonCreaturesById'])

    def test_an_unresolvable_choice_is_an_error(self):
        rows = self._rows()
        rows['elemental-swarm'][0]['creatureChoices'][0]['creatureId'] = 'air-elemental-colossal'
        with self.assertRaisesRegex(ValueError, 'unresolvable creature choice'):
            organize_core.validate_summon_creature_rows(
                rows, summonCreaturesById=COMPANIONS['summonCreaturesById'])

    def test_an_unknown_registry_is_an_error(self):
        rows = self._rows()
        rows['elemental-swarm'][0]['creatureChoices'][0]['registry'] = 'monstersById'
        with self.assertRaisesRegex(ValueError, 'unresolvable creature choice'):
            organize_core.validate_summon_creature_rows(
                rows, summonCreaturesById=COMPANIONS['summonCreaturesById'])

    def test_a_transcribed_awaiting_block_must_be_promoted(self):
        rows = {'summon-swarm': [dict(
            operation='summon-creature', applicationMode='adjudicate',
            creatureChoices=[dict(registry='verminById', creatureId='spider-swarm')],
            awaitingTranscription=['Spider swarm'])]}
        # 'Spider swarm' is the verminById block's display name: awaiting it
        # while it resolves is exactly the staleness the bake refuses.
        with self.assertRaisesRegex(ValueError, 'promote'):
            organize_core.validate_summon_creature_rows(
                rows, verminById=COMPANIONS['verminById'])


class StayUntypedTest(unittest.TestCase):
    """The Summoning-school spells whose machinery the engine deliberately
    lacks stay untyped, with their reasons recorded in CANON-AUDIT.md."""

    def test_the_item_and_soul_spells_stay_untyped(self):
        for spell_id in ('drawmijs-instant-summons', 'leomunds-secret-chest',
                         'trap-the-soul'):
            self.assertNotIn(spell_id, EFFECTS, spell_id)

    def test_the_whole_school_is_accounted_for(self):
        # Every Conjuration (Summoning) spell is either typed here or carries
        # a recorded stay reason — nothing silently untyped remains.
        untyped_summoning = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS
            and s.get('schoolFull') and 'Summoning' in s['schoolFull'])
        self.assertEqual(untyped_summoning,
                         ['drawmijs-instant-summons', 'leomunds-secret-chest',
                          'trap-the-soul'])


if __name__ == '__main__':
    unittest.main()
