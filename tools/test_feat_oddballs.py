"""The class-support and oddball feat machines: the final transcription slice.

Nineteen feats: three pointers onto machinery that already consumed them
(eschew-materials' component-pouch waiver, improved-familiar's option gate,
improved-natural-attack's source-confirmed die step-up) and the new machines
in tools/feat_oddballs.py — Track's surface table parsed from the feat's own
prose, Leadership's score/cohort/followers tables likewise, the terrifying
rage aura, great smiting's repeated doublings, the turning pair, the
stacking +1 feats, the counterspell plan, lasting inspiration, natural
spell, and the creature oddballs — plus the two in-place extensions
(stunning fist's epic DC takes, the elemental wild shape expansion).
Canon: FEATS.txt, SKILLS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.feat_oddballs import (flyby_attack_plan, great_smiting_damage, improved_counterspell_plan,
                                 improved_favored_enemy_bonus, improved_sneak_attack_dice,
                                 improved_turning_level, lasting_inspiration_durations,
                                 leadership_plan, multiattack_adjustments, natural_spell_gate,
                                 planar_turning_facts, terrifying_rage_context, track_gate,
                                 track_plan, wingover_plan)
from tools.class_abilities import stunning_fist_profile
from tools.wild_shape import elemental_wild_shape_plan

CORE = load_core()
FEATS = CORE['feats']['byId']

ODDBALLS = ('track', 'leadership', 'terrifying-rage', 'great-smiting', 'improved-turning',
            'planar-turning', 'improved-favored-enemy', 'improved-sneak-attack',
            'improved-stunning-fist', 'improved-elemental-wild-shape', 'natural-spell',
            'lasting-inspiration', 'improved-counterspell', 'multiattack', 'flyby-attack',
            'wingover')
POINTERED = ('eschew-materials', 'improved-familiar', 'improved-natural-attack')


class OddballFlipTest(unittest.TestCase):
    """All 19 flip; the pointered three name their existing consumers."""

    def test_the_nineteen_flip(self):
        flipped = {key: FEATS[key]['automation'] for key in (*ODDBALLS, *POINTERED)}
        self.assertEqual(sorted(key for key, automation in flipped.items()
                                if automation != 'partial'), [])
        self.assertIn('spell_components.py', FEATS['eschew-materials']['machine'])
        self.assertIn('check_improved_familiar', FEATS['improved-familiar']['machine'])
        self.assertIn('natural_weapons.py', FEATS['improved-natural-attack']['machine'])
        self.assertIn('feat_oddballs.py', FEATS['track']['machine'])

    def test_the_pointer_machine_covers_exactly_the_tail(self):
        self.assertEqual([key for key, feat in FEATS.items()
                          if feat['automation'] == 'reference'], [])


class TrackPlanTest(unittest.TestCase):
    """The surface table parses from the feat's own prose; the gate holds."""

    def test_the_surface_and_modifier_tables(self):
        plan = track_plan(CORE)
        self.assertEqual(plan['survivalDcBySurface'],
                         {'Very soft ground': 5, 'Soft ground': 10,
                          'Firm ground': 15, 'Hard ground': 20})
        self.assertEqual(plan['paceModifiers'], {'halfSpeed': 0, 'normalSpeed': -5,
                                                 'doubleSpeed': -20})
        self.assertEqual(plan['sizeModifierByLargestCreature']['colossal'], -8)
        self.assertEqual(plan['sizeModifierByLargestCreature']['huge'], -2)
        self.assertEqual(plan['sizeModifierByLargestCreature']['fine'], 8)
        self.assertEqual(plan['groupModifierPerThreeCreatures'], -1)
        self.assertEqual(plan['visibilityModifiers']['moonlight'], 3)
        self.assertEqual(plan['freshSnowCoverSinceMade'], 10)
        self.assertTrue(plan['passWithoutTraceBlocks'])

    def test_the_gate(self):
        with self.assertRaisesRegex(ValueError, 'requires the Track feat'):
            track_gate(CORE, ())
        track_gate(CORE, ['track'])


class LeadershipPlanTest(unittest.TestCase):
    """The score, cohort level, and follower counts from the feat's table."""

    def test_the_base_score_and_the_cohort_cap(self):
        plan = leadership_plan(CORE, 6, 3)
        self.assertEqual(plan['leadershipScore'], 9)
        self.assertEqual(plan['cohortLevel'], 6)
        self.assertEqual(plan['maximumCohortLevel'], 4)
        self.assertEqual(plan['followersByLevel'], {})
        low = leadership_plan(CORE, 6, -4)
        self.assertEqual(low['leadershipScore'], 2)
        self.assertEqual(low['cohortLevel'], 1)
        dead = leadership_plan(CORE, 6, -6)
        self.assertEqual(dead['cohortLevel'], None)

    def test_the_modifiers_and_the_followers(self):
        plan = leadership_plan(CORE, 15, 4, modifiers=('great-renown',),
                               has_stronghold=True)
        self.assertEqual(plan['leadershipScore'], 23)
        self.assertEqual(plan['cohortLevel'], 16)
        self.assertEqual(plan['followersByLevel'][1], 90)
        self.assertEqual(plan['followersByLevel'][2], 9)
        self.assertEqual(dict(plan['appliedModifiers']).get('great-renown'), 2)
        killed = leadership_plan(CORE, 10, 2, cohort_kills=1, has_companion=True)
        self.assertEqual(killed['leadershipScore'], 8)
        with self.assertRaisesRegex(ValueError, 'Unknown leadership modifier'):
            leadership_plan(CORE, 10, 2, modifiers=('bribery',))
        top = leadership_plan(CORE, 20, 5)
        self.assertEqual(top['cohortLevel'], 17)
        self.assertEqual(top['followersByLevel'][1], 135)

    def test_the_table_guard(self):
        weak = dict(CORE, feats=dict(CORE['feats'], byId=dict(
            CORE['feats']['byId'], leadership=dict(FEATS['leadership'], text='Benefit: none'))))
        with self.assertRaisesRegex(ValueError, 'unreadable'):
            leadership_plan(weak, 10, 2)


class RageAndSmitingTest(unittest.TestCase):
    """The aura's opposed shape and the smite multiplier ladder."""

    def test_the_terrifying_rage_context(self):
        context = terrifying_rage_context(CORE, character_level=20, intimidate_total=30)
        self.assertEqual(context['durationDice'], '4d6')
        self.assertEqual(context['opposingCheck'], dict(kind='will-save',
                                                        opposedBy='intimidate'))
        self.assertEqual(context['outcomeByHitDice']['panicked']['threshold'], 20)
        self.assertEqual(context['outcomeByHitDice']['shaken']['threshold'], 40)

    def test_the_great_smiting_ladder(self):
        self.assertEqual(great_smiting_damage(CORE, ['great-smiting'])['levelMultiplier'], 2)
        twice = great_smiting_damage(CORE, ['great-smiting', 'great-smiting'])
        self.assertEqual(twice['levelMultiplier'], 3)
        self.assertTrue(twice['stacksByRepeatedDoublings'])
        with self.assertRaisesRegex(ValueError, 'requires the great-smiting feat'):
            great_smiting_damage(CORE, ())


class TurningPairTest(unittest.TestCase):
    """Improved Turning's effective level and Planar Turning's outsider split."""

    def test_the_effective_level(self):
        result = improved_turning_level(CORE, ['improved-turning'], {'paladin': 4})
        self.assertEqual((result['turningLevel'], result['improvedTurningLevel']), (1, 2))
        with self.assertRaisesRegex(ValueError, 'requires the ability to turn'):
            improved_turning_level(CORE, ['improved-turning'], {'fighter': 6})
        with self.assertRaisesRegex(ValueError, 'requires the improved-turning feat'):
            improved_turning_level(CORE, (), {'cleric': 3})

    def test_the_outsider_channel(self):
        turning = planar_turning_facts(CORE, ['planar-turning'], turning_undead=True)
        self.assertEqual(turning['turnResistanceFromSpellResistance'], 'half-round-down')
        self.assertTrue(turning['channel']['turnsEvilOutsiders'])
        self.assertTrue(turning['channel']['rebukesNonevilOutsiders'])
        rebuking = planar_turning_facts(CORE, ['planar-turning'], turning_undead=False)
        self.assertTrue(rebuking['channel']['rebukesEvilOutsiders'])
        self.assertTrue(rebuking['channel']['turnsNonevilOutsiders'])
        with self.assertRaisesRegex(ValueError, 'requires the planar-turning feat'):
            planar_turning_facts(CORE, ())


class StackingBonusTest(unittest.TestCase):
    """The +1-per-take feats and the counterspell plan."""

    def test_the_favored_enemy_and_sneak_bonuses(self):
        self.assertEqual(improved_favored_enemy_bonus(CORE, ["improved-favored-enemy"] * 3, character_level=30)
                         ['totalBonus'], 3)
        self.assertIn('damage', improved_favored_enemy_bonus(
            CORE, ['improved-favored-enemy'], character_level=21)['appliesTo'])
        dice = improved_sneak_attack_dice(CORE, ["improved-sneak-attack"] * 2, 8, character_level=24)
        self.assertEqual(dice['totalDice'], 10)
        for caller in (improved_favored_enemy_bonus, improved_sneak_attack_dice):
            with self.assertRaisesRegex(ValueError, 'requires the improved-'):
                caller(CORE, (), *(()) if caller is improved_favored_enemy_bonus else (0,),
                       character_level=21)

    def test_the_counterspell_plan(self):
        improved = improved_counterspell_plan(CORE, ['improved-counterspell'])
        self.assertTrue(improved['mayCounterWithHigherLevel'])
        self.assertTrue(improved['sameSchoolRequired'])
        self.assertFalse(improved['sameOrDesignatedSpellOnly'])
        normal = improved_counterspell_plan(CORE, ())
        self.assertTrue(normal['sameOrDesignatedSpellOnly'])
        self.assertFalse(normal['mayCounterWithHigherLevel'])


class BardicAndWildShapeTest(unittest.TestCase):
    """Lasting Inspiration's ×10 and Natural Spell's wild-shape casting."""

    def test_the_lasting_durations(self):
        result = lasting_inspiration_durations(CORE, ['lasting-inspiration'],
                                               {'inspire-courage': 2, 'inspire-greatness': 2})
        self.assertEqual(result['durationsBySong'], {'inspire-courage': 20,
                                                     'inspire-greatness': 20})
        self.assertTrue(result['noPostSongDurationUnchanged'])
        with self.assertRaisesRegex(ValueError, 'requires the lasting-inspiration feat'):
            lasting_inspiration_durations(CORE, (), {'inspire-courage': 2})

    def test_the_natural_spell_gate(self):
        self.assertTrue(natural_spell_gate(CORE, ['natural-spell'])['meldedComponentsUsable'])
        with self.assertRaisesRegex(ValueError, 'requires the natural-spell feat'):
            natural_spell_gate(CORE, ())

    def test_the_improved_elemental_wild_shape(self):
        plan = elemental_wild_shape_plan(CORE, {'druid': 16})
        self.assertFalse(plan['improvedElementalWildShape'])
        self.assertEqual(plan['elements'], ['air', 'earth', 'fire', 'water'])
        improved = elemental_wild_shape_plan(CORE, {'druid': 16}, improved=True)
        self.assertTrue(improved['allElementalCreatures'])
        self.assertTrue(improved['improvedElementalWildShape'])
        self.assertEqual(improved['availableSizes'], plan['availableSizes'])


class StunningFistTakesTest(unittest.TestCase):
    """The epic DC takes ride the existing profile."""

    def test_the_dc_takes(self):
        plain = stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4})
        self.assertNotIn('improvedTakes', plain)
        self.assertEqual(plain['saveDc'], 19)
        taken = stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4},
                                      improved_takes=2, character_level=24)
        self.assertEqual(taken['improvedDcBonus'], 4)
        self.assertEqual(taken['saveDc'], 30)
        baseline = stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4},
                                         character_level=24)
        self.assertEqual(baseline['saveDc'], 26)


class EpicTakeCapTest(unittest.TestCase):
    """The epic feat rate bounds every per-take stack: one take at 21st and
    one more every three levels; DC 118 compositions cannot be built."""

    def test_the_cap_rate(self):
        from tools.class_abilities import epic_take_cap
        self.assertEqual([epic_take_cap(level) for level in (1, 20, 21, 23, 24, 27, 30, 168)],
                         [0, 0, 1, 1, 2, 3, 4, 50])

    def test_stunning_fist_takes_cannot_exceed_the_rate(self):
        ok = stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4},
                                   improved_takes=1, character_level=21)
        self.assertEqual(ok['saveDc'], 26)
        with self.assertRaisesRegex(ValueError, 'exceed the epic feat rate'):
            stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4},
                                  improved_takes=1, character_level=20)
        with self.assertRaisesRegex(ValueError, 'exceed the epic feat rate'):
            stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 4},
                                  improved_takes=50, character_level=100)

    def test_favored_enemy_and_sneak_takes_cannot_exceed_the_rate(self):
        self.assertEqual(improved_favored_enemy_bonus(
            CORE, ['improved-favored-enemy'] * 4, character_level=30)['totalBonus'], 4)
        with self.assertRaisesRegex(ValueError, 'exceed the epic feat rate'):
            improved_favored_enemy_bonus(CORE, ['improved-favored-enemy'] * 5,
                                         character_level=30)
        self.assertEqual(improved_sneak_attack_dice(
            CORE, ['improved-sneak-attack'] * 50, 10, character_level=168)['totalDice'], 60)
        with self.assertRaisesRegex(ValueError, 'exceed the epic feat rate'):
            improved_sneak_attack_dice(CORE, ['improved-sneak-attack'] * 51, 10,
                                       character_level=168)


class CreatureOddballsTest(unittest.TestCase):
    """Multiattack's secondary penalty, the aerial patterns, and the gates."""

    def test_the_multiattack_adjustments(self):
        result = multiattack_adjustments(CORE, ['multiattack'],
                                         secondary_attack_ids=('claw-a', 'claw-b'))
        self.assertEqual(result['claw-a'], dict(normalPenalty=-5, withFeat=-2,
                                                improvement=-3))
        with self.assertRaisesRegex(ValueError, 'requires the multiattack feat'):
            multiattack_adjustments(CORE, (), secondary_attack_ids=('claw-a',))

    def test_the_aerial_plans(self):
        flyby = flyby_attack_plan(CORE, ['flyby-attack'], has_fly_speed=True)
        self.assertFalse(flyby['secondMoveActionThisRound'])
        self.assertTrue(flyby['standardDuringMove'])
        wingover = wingover_plan(CORE, ['wingover'], has_fly_speed=True)
        self.assertEqual(wingover['maximumTurnDegrees'], 180)
        self.assertFalse(wingover['altitudeGainThisRound'])
        with self.assertRaisesRegex(ValueError, 'already been used this round'):
            wingover_plan(CORE, ['wingover'], has_fly_speed=True, used_this_round=True)
        for caller, kwargs in ((flyby_attack_plan, {}),
                               (wingover_plan, {})):
            with self.assertRaisesRegex(ValueError, 'requires a fly speed'):
                caller(CORE, [caller.__name__.removesuffix('_plan').replace('_', '-')],
                       has_fly_speed=False, **kwargs)
        with self.assertRaisesRegex(ValueError, 'requires the wingover feat'):
            wingover_plan(CORE, (), has_fly_speed=True)


if __name__ == '__main__':
    unittest.main()
