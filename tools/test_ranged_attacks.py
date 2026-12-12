"""The ranged plan machines: range increments, cover and melee modifiers,
rapid shot, manyshot, shot on the run, deflect and snatch arrows, quick draw.

The 2026-12-06 ranged slice types the nine ranged feats onto
tools/ranged_attacks.py: WEAPONS.txt's Thrown Weapons and Projectile Weapons
prose lists classify each weapon's delivery, the −2 per-increment penalty and
the five/ten increment maxima set the range rules, and each feat's record
stamp carries its verbatim benefit into the plan machine. Illegal attempts
raise; the reaction's once-per-round economy is caller-tracked. Canon:
WEAPONS.txt, FEATS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.ranged_attacks import (delivery_kind, deflect_ranged_attack, draw_plan,
                                  manyshot_plan, rapid_shot_plan, range_increment_ft,
                                  ranged_attack_modifiers, shot_on_the_run_plan,
                                  snatch_ranged_attack)

CORE = load_core()
FEATS = CORE['feats']['byId']


class DeliveryAndRangeTest(unittest.TestCase):
    """WEAPONS.txt's prose lists classify delivery; Far Shot multiplies it."""

    def test_the_delivery_classification(self):
        self.assertEqual(delivery_kind(CORE, 'weapon:longbow'), 'projectile')
        self.assertEqual(delivery_kind(CORE, 'weapon:crossbow-heavy'), 'projectile')
        self.assertEqual(delivery_kind(CORE, 'weapon:sling'), 'projectile')
        self.assertEqual(delivery_kind(CORE, 'weapon:javelin'), 'thrown')
        self.assertEqual(delivery_kind(CORE, 'weapon:dart'), 'thrown')
        self.assertEqual(delivery_kind(CORE, 'weapon:dagger'), 'thrown')
        self.assertIsNone(delivery_kind(CORE, 'weapon:dagger-punching'))
        self.assertIsNone(delivery_kind(CORE, 'weapon:longspear'))

    def test_the_far_shot_multipliers(self):
        plain = range_increment_ft(CORE, 'weapon:longbow')
        self.assertEqual(plain['incrementFt'], 100)
        self.assertEqual(plain['maximumRangeFt'], 1000)
        far = range_increment_ft(CORE, 'weapon:longbow', feat_ids=('far-shot',), far_shot=True)
        self.assertEqual(far['incrementFt'], 150)
        self.assertEqual(far['farShotMultiplier'], 1.5)
        thrown = range_increment_ft(CORE, 'weapon:javelin', feat_ids=('far-shot',),
                                    far_shot=True)
        self.assertEqual(thrown['incrementFt'], 60)
        self.assertEqual(thrown['maximumRangeFt'], 150)
        self.assertEqual(thrown['farShotMultiplier'], 2)

    def test_the_improvised_throw(self):
        result = range_increment_ft(CORE, 'weapon:greatsword', improvised_throw=True)
        self.assertEqual(result['delivery'], 'improvised-throw')
        self.assertEqual(result['incrementFt'], 10)
        self.assertEqual(result['attackPenalty'], -4)
        self.assertEqual(result['maximumRangeFt'], 50)
        with self.assertRaisesRegex(ValueError, 'improvised throw'):
            range_increment_ft(CORE, 'weapon:greatsword')


class RangedModifiersTest(unittest.TestCase):
    """Precise Shot removes the into-melee penalty; Improved Precise Shot
    ignores cover and concealment below total."""

    def test_the_shooting_into_melee_penalty(self):
        plain = ranged_attack_modifiers(CORE, feat_ids=(), target_engaged_in_melee=True)
        self.assertEqual(plain['modifiers'], [['shooting-into-melee', -4]])
        self.assertEqual(plain['shootingIntoMeleePenalty'], -4)
        precise = ranged_attack_modifiers(CORE, feat_ids=('precise-shot',),
                                          target_engaged_in_melee=True)
        self.assertEqual(precise['modifiers'], [])
        self.assertEqual(precise['shootingIntoMeleePenalty'], 0)

    def test_the_cover_and_concealment_ignoring(self):
        partial = ranged_attack_modifiers(CORE, feat_ids=(), target_cover_ac_bonus=4,
                                          target_concealment_miss_percent=20)
        self.assertEqual(partial['effectiveCoverAcBonus'], 4)
        self.assertEqual(partial['effectiveConcealmentMissPercent'], 20)
        improved = ranged_attack_modifiers(CORE, feat_ids=('improved-precise-shot',),
                                           target_cover_ac_bonus=4,
                                           target_concealment_miss_percent=20,
                                           target_grappled_by_opponent=True)
        self.assertEqual(improved['effectiveCoverAcBonus'], 0)
        self.assertEqual(improved['effectiveConcealmentMissPercent'], 0)
        self.assertEqual(improved['ignoredFacts'], ['cover-ac-4', 'concealment-miss-20'])
        self.assertTrue(any('chosen' in note for note in improved['notes']))
        total = ranged_attack_modifiers(CORE, feat_ids=('improved-precise-shot',),
                                        target_cover_ac_bonus=8, target_total_cover=True,
                                        target_concealment_miss_percent=50,
                                        target_total_concealment=True)
        self.assertEqual(total['effectiveCoverAcBonus'], 8)
        self.assertEqual(total['effectiveConcealmentMissPercent'], 50)


class VolleyPlansTest(unittest.TestCase):
    """Rapid Shot's extra attack and Manyshot's standard-action volley."""

    def test_the_rapid_shot_plan(self):
        plan = rapid_shot_plan(CORE, 11, feat_ids=('rapid-shot',))
        self.assertEqual(plan['action'], 'full-round')
        self.assertEqual(plan['normalAttacks'], 3)
        self.assertEqual(plan['totalAttacks'], 4)
        self.assertEqual(plan['attackPenaltyPerRoll'], -2)
        with self.assertRaisesRegex(ValueError, 'requires the rapid-shot feat'):
            rapid_shot_plan(CORE, 11, feat_ids=())

    def test_the_manyshot_arrow_count_and_penalties(self):
        self.assertEqual(manyshot_plan(CORE, 6, 10, feat_ids=('manyshot',))['arrows'], 2)
        three = manyshot_plan(CORE, 11, 25, feat_ids=('manyshot',))
        self.assertEqual(three['arrows'], 3)
        self.assertEqual(three['attackPenalty'], -6)
        four = manyshot_plan(CORE, 16, 30, feat_ids=('manyshot',))
        self.assertEqual(four['arrows'], 4)
        self.assertEqual(four['attackPenalty'], -8)
        capped = manyshot_plan(CORE, 20, 30, feat_ids=('manyshot',))
        self.assertEqual(capped['arrows'], 4)
        self.assertTrue(four['singleAttackRoll'])
        self.assertTrue(four['resistancesApplyPerArrow'])
        self.assertTrue(four['precisionDamageAppliesOnce'])

    def test_the_manyshot_range_limit(self):
        with self.assertRaisesRegex(ValueError, 'within 30 feet'):
            manyshot_plan(CORE, 11, 35, feat_ids=('manyshot',))
        with self.assertRaisesRegex(ValueError, 'requires the manyshot feat'):
            manyshot_plan(CORE, 11, 10, feat_ids=())


class ShotOnTheRunTest(unittest.TestCase):
    """Move before and after the attack action, within speed."""

    def test_the_movement_pattern(self):
        plan = shot_on_the_run_plan(CORE, speed_ft=30, moved_before_ft=15,
                                    moved_after_ft=15, feat_ids=('shot-on-the-run',))
        self.assertEqual(plan['totalMovedFt'], 30)
        self.assertEqual(plan['speedLimitFt'], 30)
        with self.assertRaisesRegex(ValueError, 'cannot move farther than your speed'):
            shot_on_the_run_plan(CORE, speed_ft=20, moved_before_ft=15, moved_after_ft=15,
                                 feat_ids=('shot-on-the-run',))
        with self.assertRaisesRegex(ValueError, 'requires the shot-on-the-run feat'):
            shot_on_the_run_plan(CORE, speed_ft=30, moved_before_ft=5, moved_after_ft=5,
                                 feat_ids=())


class DeflectionTest(unittest.TestCase):
    """The once-per-round reaction gates, massive and spell-effect refusals."""

    def test_the_deflection_gates(self):
        result = deflect_ranged_attack(CORE, feat_ids=('deflect-arrows',), aware=True,
                                       flat_footed=False, hand_free=True)
        self.assertTrue(result['deflected'])
        self.assertFalse(result['countsAsAction'])
        for kwargs in (dict(aware=False, flat_footed=False, hand_free=True),
                       dict(aware=True, flat_footed=True, hand_free=True),
                       dict(aware=True, flat_footed=False, hand_free=False),
                       dict(aware=True, flat_footed=False, hand_free=True, massive=True),
                       dict(aware=True, flat_footed=False, hand_free=True,
                            from_spell_effect=True),
                       dict(aware=True, flat_footed=False, hand_free=True,
                            used_this_round=True)):
            with self.assertRaises(ValueError):
                deflect_ranged_attack(CORE, feat_ids=('deflect-arrows',), **kwargs)
        with self.assertRaisesRegex(ValueError, 'requires the deflect-arrows feat'):
            deflect_ranged_attack(CORE, feat_ids=(), aware=True, flat_footed=False,
                                  hand_free=True)

    def test_the_snatch_catch_and_return(self):
        result = snatch_ranged_attack(CORE, feat_ids=('snatch-arrows', 'deflect-arrows'),
                                      aware=True, flat_footed=False, hand_free=True,
                                      thrown_weapon=True, catch_choice='throw-back')
        self.assertTrue(result['catched'])
        self.assertTrue(result['thrownBackAtOriginalAttacker'])
        self.assertTrue(any('even though it is not your turn' in note
                            for note in result['notes']))
        kept = snatch_ranged_attack(CORE, feat_ids=('snatch-arrows', 'deflect-arrows'),
                                    aware=True, flat_footed=False, hand_free=True,
                                    thrown_weapon=True, catch_choice='keep')
        self.assertTrue(any('Kept for later use' in note for note in kept['notes']))
        plain = snatch_ranged_attack(CORE, feat_ids=('snatch-arrows', 'deflect-arrows'),
                                     aware=True, flat_footed=False, hand_free=True)
        self.assertNotIn('catchChoice', plain)
        with self.assertRaisesRegex(ValueError, 'thrown back or kept'):
            snatch_ranged_attack(CORE, feat_ids=('snatch-arrows', 'deflect-arrows'),
                                 aware=True, flat_footed=False, hand_free=True,
                                 thrown_weapon=True, catch_choice='eat')
        with self.assertRaisesRegex(ValueError, 'Deflect Arrows feat'):
            snatch_ranged_attack(CORE, feat_ids=('snatch-arrows',), aware=True,
                                 flat_footed=False, hand_free=True)


class QuickDrawTest(unittest.TestCase):
    """The draw action economy and the full-rate throwing."""

    def test_the_draw_actions(self):
        self.assertEqual(draw_plan(CORE, feat_ids=('quick-draw',))['drawAction'], 'free')
        hidden = draw_plan(CORE, feat_ids=('quick-draw',), hidden=True)
        self.assertEqual(hidden['drawAction'], 'move')
        self.assertTrue(draw_plan(CORE, feat_ids=('quick-draw',))['fullRateThrowing'])
        with self.assertRaisesRegex(ValueError, 'requires the quick-draw feat'):
            draw_plan(CORE, feat_ids=())


class RangedFeatStampsTest(unittest.TestCase):
    """The nine stamps carry each feat's verbatim benefit."""

    def test_the_stamps(self):
        self.assertEqual(FEATS['far-shot']['farShotGrant'],
                         {'projectileMultiplier': 1.5, 'thrownMultiplier': 2})
        self.assertEqual(FEATS['precise-shot']['preciseShotGrant'],
                         {'ignoresShootingIntoMeleePenalty': True})
        self.assertEqual(FEATS['improved-precise-shot']['improvedPreciseShotGrant'],
                         {'ignoresCoverLessThanTotal': True,
                          'ignoresConcealmentLessThanTotal': True,
                          'strikesChosenGrappledOpponent': True})
        self.assertEqual(FEATS['manyshot']['manyshotGrant']['maximumArrows'], 4)
        self.assertEqual(FEATS['rapid-shot']['rapidShotGrant'],
                         {'extraAttacks': 1, 'attackPenaltyPerRoll': -2,
                          'action': 'full-round'})
        self.assertTrue(FEATS['shot-on-the-run']['shotOnTheRunGrant']['moveBeforeAndAfter'])
        self.assertEqual(FEATS['deflect-arrows']['deflectArrowsGrant']['deflectsPerRound'], 1)
        self.assertTrue(FEATS['snatch-arrows']['snatchArrowsGrant']['catchesInsteadOfDeflecting'])
        self.assertEqual(FEATS['quick-draw']['quickDrawGrant']['drawAction'], 'free')

    def test_the_prose(self):
        self.assertIn('its range increment increases by one-half (multiply by 1-1/2). '
                      'When you use a thrown weapon, its range increment is doubled.',
                      FEATS['far-shot']['text'])
        self.assertIn('without taking the standard –4 penalty',
                      FEATS['precise-shot']['text'])
        self.assertIn('anything less than total cover',
                      FEATS['improved-precise-shot']['text'])
        self.assertIn('you may fire two arrows at a single opponent within 30 feet',
                      FEATS['manyshot']['text'])
        self.assertIn('You must use the full attack action to use this feat.',
                      FEATS['rapid-shot']['text'])
        self.assertIn('you can move both before and after the attack',
                      FEATS['shot-on-the-run']['text'])
        self.assertIn('Unusually massive ranged weapons and ranged attacks generated by '
                      'spell effects can\'t be deflected.',
                      FEATS['deflect-arrows']['text'])
        self.assertIn('Thrown weapons can immediately be thrown back at the original '
                      'attacker', FEATS['snatch-arrows']['text'])
        self.assertIn('You can draw a weapon as a free action instead of as a move action.',
                      FEATS['quick-draw']['text'])

    def test_the_nine_feats_flip_onto_the_ranged_machines(self):
        flipped = sorted(key for key in FEATS if 'ranged_attacks' in
                         (FEATS[key].get('machine') or ''))
        self.assertEqual(flipped, sorted(('far-shot', 'precise-shot',
                                          'improved-precise-shot', 'manyshot',
                                          'rapid-shot', 'shot-on-the-run',
                                          'deflect-arrows', 'snatch-arrows',
                                          'quick-draw')))


if __name__ == '__main__':
    unittest.main()
