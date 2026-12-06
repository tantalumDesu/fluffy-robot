"""The opposed maneuver machines: bull rush, disarm, feint, grapple, overrun,
sunder, trip, and the unarmed-strike profile.

The 2026-12-06 maneuver slice types the eight Improved feats onto
tools/combat_maneuvers.py: each record stamp is the feat's verbatim benefit
and the resolver consumes it against the SPECIAL ATTACKS.txt skeleton — the
shared ±4-per-size-category Strength check, the stability bonus, the
disarm/sunder grip and size-difference attack rolls, the grapple special
size column, and every feat's no-attack-of-opportunity, +4, no-counter,
move-action, target-may-not-avoid, and follow-up-attack clauses. Illegal
attempts raise; table-facing facts return needs-review receipts. Canon:
SPECIAL ATTACKS.txt, FEATS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.combat_maneuvers import (grapple_size_modifier, resolve_bull_rush, resolve_disarm,
                                    resolve_feint, resolve_overrun, resolve_sunder,
                                    resolve_trip, size_check_modifier, start_grapple,
                                    unarmed_strike_profile)

CORE = load_core()
FEATS = CORE['feats']['byId']

MANEUVERS = ('bull-rush', 'disarm', 'feint', 'grapple', 'overrun', 'sunder', 'trip')

ATTACKER = dict(sizeId='medium', strengthModifier=4, dexterityModifier=2, bab=5,
                featIds=(), weaponGrip='one-handed', armed=True, bluffModifier=0,
                weaponDamageTypes=('piercing',))
DEFENDER = dict(sizeId='medium', strengthModifier=3, dexterityModifier=2, bab=3,
                featIds=(), weaponGrip='one-handed', armed=True, senseMotiveModifier=5,
                weaponDamageTypes=('slashing',))


def side(**overrides):
    base = dict(ATTACKER)
    base.update(overrides)
    return base


class ManeuverFeatsTest(unittest.TestCase):
    """The eight stamps carry each feat's verbatim benefit."""

    def test_the_maneuver_grants(self):
        grants = {key: FEATS[key]['maneuverGrant'] for key in
                  ('improved-bull-rush', 'improved-disarm', 'improved-feint',
                   'improved-grapple', 'improved-overrun', 'improved-sunder',
                   'improved-trip')}
        self.assertEqual(grants['improved-bull-rush'],
                         dict(maneuver='bull-rush', noAoOFromDefender=True, checkBonus=4))
        self.assertEqual(grants['improved-disarm'],
                         dict(maneuver='disarm', noAoO=True, noCounterDisarm=True,
                              attackRollBonus=4))
        self.assertEqual(grants['improved-feint'], dict(maneuver='feint', action='move'))
        self.assertEqual(grants['improved-grapple'],
                         dict(maneuver='grapple', noAoO=True, grappleCheckBonus=4))
        self.assertEqual(grants['improved-overrun'],
                         dict(maneuver='overrun', targetMayNotAvoid=True, checkBonus=4))
        self.assertEqual(grants['improved-sunder'],
                         dict(maneuver='sunder', noAoO=True, attackRollBonus=4))
        self.assertEqual(grants['improved-trip'],
                         dict(maneuver='trip', noAoO=True, checkBonus=4,
                              followUpAttackOnWin=True))
        self.assertEqual(FEATS['improved-unarmed-strike']['unarmedStrikeGrant'],
                         {'armedWhileUnarmed': True, 'lethalAtOption': True,
                          'keepsAoOAgainstUnarmedAttackers': True})

    def test_the_nine_feats_flip_onto_the_attempt_machines(self):
        # The eight Improved maneuvers plus trample, whose mounted overrun
        # bridges into resolve_overrun.
        self.assertEqual(sorted(key for key in FEATS if 'combat_maneuvers' in
                                (FEATS[key].get('machine') or '')),
                         sorted((*('improved-' + name for name in MANEUVERS),
                                 'improved-unarmed-strike', 'trample')))
        for key in (*('improved-' + name for name in MANEUVERS),
                    'improved-unarmed-strike', 'trample'):
            self.assertEqual(FEATS[key]['automation'], 'partial', key)
            self.assertIn('tools/combat_maneuvers.py', FEATS[key]['machine'], key)

    def test_the_prose(self):
        self.assertIn('You also gain a +4 bonus on the opposed Strength check you make '
                      'to push back the defender', FEATS['improved-bull-rush']['text'])
        self.assertIn('nor does the opponent have a chance to disarm you',
                      FEATS['improved-disarm']['text'])
        self.assertIn('You can make a Bluff check to feint in combat as a move action.',
                      FEATS['improved-feint']['text'])
        self.assertIn('regardless of whether you started the grapple',
                      FEATS['improved-grapple']['text'])
        self.assertIn('the target may not choose to avoid you',
                      FEATS['improved-overrun']['text'])
        self.assertIn('You also gain a +4 bonus on any attack roll made to attack an '
                      'object held or carried by another character',
                      FEATS['improved-sunder']['text'])
        self.assertIn('you immediately get a melee attack against that opponent',
                      FEATS['improved-trip']['text'])
        self.assertIn('You are considered to be armed even when unarmed',
                      FEATS['improved-unarmed-strike']['text'])

    def test_the_size_and_grapple_columns(self):
        self.assertEqual(size_check_modifier(CORE, 'medium'), 0)
        self.assertEqual(size_check_modifier(CORE, 'large'), 4)
        self.assertEqual(size_check_modifier(CORE, 'small'), -4)
        self.assertEqual(size_check_modifier(CORE, 'colossal'), 16)
        self.assertEqual(grapple_size_modifier(CORE, 'fine'), -16)
        self.assertEqual(grapple_size_modifier(CORE, 'small'), -4)
        self.assertEqual(grapple_size_modifier(CORE, 'large'), 4)
        self.assertEqual(grapple_size_modifier(CORE, 'colossal'), 16)


class BullRushTest(unittest.TestCase):
    """The opposed Strength check with charge, feat, and stability modifiers."""

    def test_the_push_and_the_move_along(self):
        result = resolve_bull_rush(CORE, attacker=side(featIds=('improved-bull-rush',),
                                                       charging=True), defender=DEFENDER,
                                   attacker_roll=18, defender_roll=6,
                                   moved_with_defender=True)
        self.assertEqual(result['attackerModifiers'],
                         [['size', 0], ['improved-bull-rush', 4], ['charge', 2],
                          ['strength', 4]])
        self.assertEqual(result['attackerTotal'], 28)
        self.assertEqual(result['outcome'], 'pushed')
        self.assertEqual(result['pushedFt'], 5)
        self.assertEqual(result['movedWithDefenderFt'], 20)
        self.assertTrue(any('cannot exceed the attacker\'s normal movement limit' in note
                            for note in result['notes']))
        # A margin of exactly 5 moves the defender one extra 5-foot square.
        result = resolve_bull_rush(CORE, attacker=side(featIds=('improved-bull-rush',)),
                                   defender=DEFENDER, attacker_roll=8, defender_roll=8,
                                   moved_with_defender=True)
        self.assertEqual(result['movedWithDefenderFt'], 10)

    def test_the_failure_and_the_retreat(self):
        result = resolve_bull_rush(CORE, attacker=side(), defender=DEFENDER,
                                   attacker_roll=5, defender_roll=15,
                                   retreat_space_occupied=False)
        self.assertEqual(result['outcome'], 'failed')
        self.assertEqual(result['attackerPushedBackFt'], 5)
        self.assertFalse(result['attackerFallsProne'])
        occupied = resolve_bull_rush(CORE, attacker=side(), defender=DEFENDER,
                                     attacker_roll=5, defender_roll=15,
                                     retreat_space_occupied=True)
        self.assertTrue(occupied['attackerFallsProne'])
        undetermined = resolve_bull_rush(CORE, attacker=side(), defender=DEFENDER,
                                         attacker_roll=5, defender_roll=15)
        self.assertEqual(undetermined['status'], 'needs-review')
        self.assertEqual(undetermined['reasonIds'],
                         ['attacker-retreat-occupancy-undetermined'])

    def test_the_stability_bonus_and_the_aoO_notes(self):
        result = resolve_bull_rush(CORE, attacker=side(), defender=dict(DEFENDER, legs=4),
                                   attacker_roll=10, defender_roll=0)
        self.assertEqual(result['defenderModifiers'], [['size', 0], ['stability', 4]])
        self.assertTrue(any('provokes an attack of opportunity' in note
                            for note in result['notes']))
        gated = resolve_bull_rush(CORE, attacker=side(featIds=('improved-bull-rush',)),
                                  defender=DEFENDER, attacker_roll=10, defender_roll=0)
        self.assertFalse(any('from the defender' in note for note in gated['notes']))

    def test_the_size_limit_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'at most one size category larger'):
            resolve_bull_rush(CORE, attacker=side(), defender=dict(DEFENDER, sizeId='huge'),
                              attacker_roll=20, defender_roll=0)


class DisarmTest(unittest.TestCase):
    """The opposed attack rolls with grip, size difference, and gauntlets."""

    def test_the_grip_and_feat_bonuses_and_the_win(self):
        result = resolve_disarm(CORE, attacker=side(weaponGrip='two-handed',
                                                    featIds=('improved-disarm',)),
                                defender=DEFENDER, attacker_roll=11, defender_roll=9,
                                attack_of_opportunity_damage=0)
        self.assertEqual(result['attackerModifiers'],
                         [['size-difference', 0], ['grip', 4], ['improved-disarm', 4]])
        self.assertEqual(result['outcome'], 'disarmed')
        self.assertEqual(result['consequences'],
                         ['The defender\'s weapon falls to the ground in the '
                          'defender\'s square'])
        unarmed = resolve_disarm(CORE, attacker=side(weaponGrip='unarmed',
                                                     featIds=('improved-disarm',)),
                                 defender=DEFENDER, attacker_roll=20, defender_roll=0)
        self.assertEqual(unarmed['attackerModifiers'][1], ['grip', -4])
        self.assertEqual(unarmed['consequences'], ['The attacker ends up with the '
                                                   'weapon in hand'])

    def test_the_attack_of_opportunity_interrupts(self):
        with self.assertRaisesRegex(ValueError, 'spiked gauntlets'):
            resolve_disarm(CORE, attacker=side(), defender=DEFENDER, attacker_roll=20,
                           defender_roll=0, defender_gauntlet='spiked')
        gated = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                               attacker_roll=20, defender_roll=0)
        self.assertEqual(gated['status'], 'needs-review')
        self.assertEqual(gated['reasonIds'], ['attack-of-opportunity-undetermined'])
        hurt = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                              attacker_roll=20, defender_roll=0,
                              attack_of_opportunity_damage=3)
        self.assertEqual(hurt['outcome'], 'failed')
        self.assertTrue(any('deals any damage' in text or 'dealt' in text
                            for text in hurt['consequences']))
        spared = resolve_disarm(CORE, attacker=side(featIds=('improved-disarm',)),
                                defender=DEFENDER, attacker_roll=20, defender_roll=0,
                                attack_of_opportunity_damage=None)
        self.assertEqual(spared['outcome'], 'disarmed')

    def test_the_defender_side_modifiers_and_the_counter(self):
        result = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                                attacker_roll=8, defender_roll=12,
                                attack_of_opportunity_damage=0,
                                defender_weapon_grip='two-handed',
                                defender_gauntlet='locked')
        self.assertEqual(result['defenderModifiers'],
                         [['size-difference', 0], ['grip', 4], ['locked-gauntlet', 10]])
        self.assertEqual(result['outcome'], 'defender-holds')
        self.assertEqual(result['status'], 'needs-review')
        self.assertEqual(result['reasonIds'], ['defender-counter-disarm-undetermined'])
        self.assertEqual(result['defenderModifiers'],
                         [['size-difference', 0], ['grip', 4], ['locked-gauntlet', 10]])
        # Without the feat the defender may counter with the same opposed roll.
        countered = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                                   attacker_roll=8, defender_roll=12,
                                   attack_of_opportunity_damage=0,
                                   defender_counter_roll=14,
                                   attacker_counter_defense_roll=10)
        denied = resolve_disarm(CORE, attacker=side(featIds=('improved-disarm',)),
                                defender=DEFENDER, attacker_roll=8, defender_roll=12)
        self.assertEqual(denied['outcome'], 'defender-holds')
        self.assertTrue(any('no counter-disarm attempt' in text
                            for text in denied['consequences']))
        self.assertEqual(countered['outcome'], 'defender-holds')
        self.assertEqual(countered['counterModifiers'], [['size-difference', 0],
                                                         ['grip', 0]])
        self.assertEqual(countered['counterOutcome'], 'attacker-disarmed')
        self.assertTrue(any('no free disarm attempt' in text
                            for text in countered['consequences']))
        blocked = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                                 attacker_roll=8, defender_roll=12,
                                 attack_of_opportunity_damage=0)
        self.assertEqual(blocked['status'], 'needs-review')
        self.assertEqual(blocked['reasonIds'], ['defender-counter-disarm-undetermined'])

    def test_the_non_melee_weapon_and_the_size_difference(self):
        result = resolve_disarm(CORE, attacker=side(), defender=DEFENDER,
                                attacker_roll=20, defender_roll=10,
                                attack_of_opportunity_damage=0, target_item='orb')
        self.assertEqual(result['defenderModifiers'],
                         [['size-difference', 0], ['grip', 0], ['not-a-melee-weapon', -4]])
        self.assertEqual(result['outcome'], 'disarmed')
        larger = resolve_disarm(CORE, attacker=dict(side(), sizeId='large'),
                                defender=dict(DEFENDER, sizeId='small'),
                                attacker_roll=20, defender_roll=10,
                                attack_of_opportunity_damage=0)
        self.assertEqual(larger['attackerModifiers'][0], ['size-difference', 8])
        self.assertEqual(larger['defenderModifiers'][0], ['size-difference', 0])

    def test_the_grabbing_items_variant(self):
        with self.assertRaisesRegex(ValueError, 'unarmed'):
            resolve_disarm(CORE, attacker=side(weaponGrip='one-handed'), defender=DEFENDER,
                           attacker_roll=20, defender_roll=0,
                           attack_of_opportunity_damage=0, grabbing_worn_item=True,
                           poorly_secured=True)
        with self.assertRaisesRegex(ValueError, 'pinning'):
            resolve_disarm(CORE, attacker=side(weaponGrip='unarmed'), defender=DEFENDER,
                           attacker_roll=20, defender_roll=0, grabbing_worn_item=True)
        pinned = resolve_disarm(CORE, attacker=side(weaponGrip='unarmed',
                                                    featIds=('improved-disarm',)),
                                defender=dict(DEFENDER, pinned=True), attacker_roll=20,
                                defender_roll=10, grabbing_worn_item=True)
        self.assertEqual(pinned['outcome'], 'disarmed')
        self.assertEqual(pinned['consequences'], ['The snatched item is in the '
                                                  'attacker\'s hand'])
        loose = resolve_disarm(CORE, attacker=side(weaponGrip='unarmed'), defender=DEFENDER,
                               attacker_roll=10, defender_roll=12,
                               attack_of_opportunity_damage=0, grabbing_worn_item=True,
                               poorly_secured=True)
        self.assertEqual(loose['attackerModifiers'][-1], ['poorly-secured', 4])
        self.assertEqual(loose['outcome'], 'defender-holds')
        self.assertTrue(any('no counter-disarm attempt' in text
                            for text in loose['consequences']))


class FeintTest(unittest.TestCase):
    """Bluff against Sense Motive plus base attack, with the action economy."""

    def test_the_action_type_follows_the_feat(self):
        plain = resolve_feint(CORE, attacker=side(), defender=dict(DEFENDER,
                                                                   senseMotiveModifier=5),
                              attacker_roll=2)
        self.assertEqual(plain['action'], 'standard')
        self.assertEqual(plain['defenderModifiers'],
                         [['sense-motive', 5], ['base-attack', 3]])
        improved = resolve_feint(CORE, attacker=side(featIds=('improved-feint',)),
                                 defender=dict(DEFENDER, senseMotiveModifier=5),
                                 attacker_roll=2)
        self.assertEqual(improved['action'], 'move')

    def test_the_deception_and_the_penalties(self):
        result = resolve_feint(CORE, attacker=side(bluffModifier=6), defender=DEFENDER,
                               attacker_roll=14)
        self.assertEqual(result['outcome'], 'deceived')
        self.assertEqual(result['attackerModifiers'], [['bluff', 6]])
        self.assertTrue(any('loses his Dexterity bonus to AC' in text
                            for text in result['consequences']))
        nonhumanoid = resolve_feint(CORE, attacker=side(bluffModifier=6),
                                    defender=dict(DEFENDER, humanoid=False,
                                                  addsBabToSenseMotive=False,
                                                  senseMotiveModifier=5),
                                    attacker_roll=10)
        self.assertEqual(nonhumanoid['attackerModifiers'],
                         [['bluff', 6], ['nonhumanoid', -4]])
        self.assertEqual(nonhumanoid['defenderModifiers'], [['sense-motive', 5]])
        animal = resolve_feint(CORE, attacker=side(bluffModifier=6),
                               defender=dict(DEFENDER, intelligence='animal',
                                             addsBabToSenseMotive=False,
                                             senseMotiveModifier=2),
                               attacker_roll=10)
        self.assertEqual(animal['attackerModifiers'], [['bluff', 6],
                                                       ['animal-intelligence', -8]])
        with self.assertRaisesRegex(ValueError, 'nonintelligent'):
            resolve_feint(CORE, attacker=side(),
                          defender=dict(DEFENDER, intelligence='nonintelligent'),
                          attacker_roll=20)


class GrappleTest(unittest.TestCase):
    """Grapple checks are BAB + Strength + the special size modifier."""

    def test_the_check_and_the_feat_bonus(self):
        result = start_grapple(CORE, attacker=side(featIds=('improved-grapple',)),
                               defender=DEFENDER, touch_attack_total=15,
                               defender_touch_ac=12, attacker_grapple_roll=13,
                               defender_grapple_roll=11)
        self.assertEqual(result['attackerModifiers'],
                         [['base-attack', 5], ['strength', 4], ['size', 0],
                          ['improved-grapple', 4]])
        self.assertEqual(result['outcome'], 'attacker-grapples')
        self.assertTrue(any('both are grappling' in text
                            for text in result['consequences']))
        # The feat works on defense too, whoever started the grapple.
        defense = start_grapple(CORE, attacker=side(), defender=dict(DEFENDER,
                                                                     featIds=('improved-grapple',)),
                                touch_attack_total=15, defender_touch_ac=12,
                                attacker_grapple_roll=13, defender_grapple_roll=13)
        self.assertEqual(defense['defenderModifiers'][-1], ['improved-grapple', 4])
        self.assertEqual(defense['outcome'], 'defender-grapples')

    def test_the_touch_attack_and_the_aoO(self):
        result = start_grapple(CORE, attacker=side(), defender=DEFENDER,
                               attacker_grapple_roll=13, defender_grapple_roll=11)
        self.assertEqual(result['status'], 'needs-review')
        self.assertEqual(result['reasonIds'], ['touch-attack-undetermined'])
        missed = start_grapple(CORE, attacker=side(), defender=DEFENDER,
                               touch_attack_total=8, defender_touch_ac=12,
                               attacker_grapple_roll=13, defender_grapple_roll=11)
        self.assertEqual(missed['outcome'], 'grab-failed')
        self.assertTrue(any('provokes an attack of opportunity' in note
                            for note in missed['notes']))
        improved = start_grapple(CORE, attacker=side(featIds=('improved-grapple',)),
                                 defender=DEFENDER, touch_attack_total=8,
                                 defender_touch_ac=12, attacker_grapple_roll=13,
                                 defender_grapple_roll=11)
        self.assertFalse(any('provokes an attack of opportunity' in note
                             for note in improved['notes']))
        joined = start_grapple(CORE, attacker=side(), defender=DEFENDER,
                               target_already_grappling=True, attacker_grapple_roll=13,
                               defender_grapple_roll=11)
        self.assertTrue(joined['grabSucceeds'])
        self.assertEqual(joined['outcome'], 'attacker-grapples')
        self.assertTrue(any('automatically succeeds' in note for note in joined['notes']))

    def test_the_special_size_column_applies(self):
        result = start_grapple(CORE, attacker=dict(side(), sizeId='large'),
                               defender=dict(DEFENDER, sizeId='small'),
                               touch_attack_total=15, defender_touch_ac=12,
                               attacker_grapple_roll=10, defender_grapple_roll=10)
        self.assertEqual(result['attackerModifiers'][2], ['size', 4])
        self.assertEqual(result['defenderModifiers'][2], ['size', -4])
        self.assertEqual(result['outcome'], 'attacker-grapples')


class OverrunTest(unittest.TestCase):
    """The avoid-or-block choice, the knockdown check, and the counter."""

    def test_the_avoid_choice_gates(self):
        with self.assertRaisesRegex(ValueError, 'at most one size category larger'):
            resolve_overrun(CORE, attacker=side(),
                            defender=dict(DEFENDER, sizeId='huge'))
        unknown = resolve_overrun(CORE, attacker=side(), defender=DEFENDER)
        self.assertEqual(unknown['status'], 'needs-review')
        self.assertEqual(unknown['reasonIds'], ['defender-avoid-or-block-undetermined'])
        avoided = resolve_overrun(CORE, attacker=side(), defender=DEFENDER,
                                  defender_avoided=True)
        self.assertEqual(avoided['outcome'], 'avoided')
        forced = resolve_overrun(CORE, attacker=side(featIds=('improved-overrun',)),
                                 defender=DEFENDER)
        self.assertEqual(forced['status'], 'needs-review')
        self.assertEqual(forced['reasonIds'], ['block-check-rolls-undetermined'])
        self.assertEqual(forced['notes'], ['Improved Overrun: the target may not choose '
                                           'to avoid the overrun'])

    def test_the_block_check_and_the_knockdown(self):
        result = resolve_overrun(CORE, attacker=side(featIds=('improved-overrun',),
                                                     strengthModifier=4),
                                 defender=dict(DEFENDER, strengthModifier=3,
                                               dexterityModifier=2, legs=4),
                                 attacker_roll=12, defender_roll=8)
        self.assertEqual(result['attackerModifiers'],
                         [['size', 0], ['improved-overrun', 4], ['strength', 4]])
        # The defender's check uses the higher of Dexterity or Strength, plus stability.
        self.assertEqual(result['defenderTotal'], 8 + 3 + 4)
        self.assertEqual(result['outcome'], 'knocked-prone')
        self.assertTrue(any('knocked prone and the attacker continues' in text
                            for text in result['consequences']))

    def test_the_counter_knockdown(self):
        result = resolve_overrun(CORE, attacker=side(), defender=DEFENDER,
                                 defender_avoided=False, attacker_roll=6,
                                 defender_roll=12, defender_counter_roll=14,
                                 attacker_counter_response_roll=9,
                                 retreat_space_occupied=False)
        self.assertEqual(result['outcome'], 'held')
        self.assertEqual(result['counterModifiers'], [['size', 0]])
        self.assertEqual(result['counterResponseModifiers'], [['size', 0]])
        self.assertEqual(result['counterOutcome'], 'attacker-knocked-prone')
        self.assertFalse(result['attackerFallsProne'])
        self.assertEqual(result['attackerPushedBackFt'], 5)
        undetermined = resolve_overrun(CORE, attacker=side(), defender=DEFENDER,
                                       defender_avoided=False, attacker_roll=6,
                                       defender_roll=12, defender_counter_roll=14,
                                       attacker_counter_response_roll=9)
        self.assertEqual(undetermined['status'], 'needs-review')
        self.assertEqual(undetermined['reasonIds'],
                         ['attacker-retreat-occupancy-undetermined'])


class SunderTest(unittest.TestCase):
    """The opposed attack roll, then damage after the hardness and hp table."""

    def test_the_opposed_roll_and_the_hardness(self):
        result = resolve_sunder(CORE, attacker=side(weaponGrip='one-handed',
                                                    weaponDamageTypes=('bludgeoning',),
                                                    featIds=('improved-sunder',)),
                                defender=DEFENDER, attacker_roll=14, defender_roll=8,
                                damage=8, item_class='light-wooden-shield')
        self.assertEqual(result['attackerModifiers'],
                         [['size-difference', 0], ['grip', 0], ['improved-sunder', 4]])
        self.assertEqual(result['outcome'], 'struck')
        self.assertEqual(result['objectHardness'], 5)
        self.assertEqual(result['damageToObject'], 3)
        self.assertEqual(result['objectHitPoints'], 7)
        self.assertFalse(result['objectDestroyed'])
        gated = resolve_sunder(CORE, attacker=side(weaponGrip='one-handed',
                                                   weaponDamageTypes=('bludgeoning',)),
                               defender=DEFENDER, attacker_roll=14, defender_roll=8,
                               damage=8, item_class='light-wooden-shield')
        self.assertTrue(any('provokes an attack of opportunity from the target' in note
                            for note in gated['notes']))
        spared = resolve_sunder(CORE, attacker=side(weaponGrip='one-handed',
                                                    weaponDamageTypes=('bludgeoning',),
                                                    featIds=('improved-sunder',)),
                                defender=DEFENDER, attacker_roll=14, defender_roll=8,
                                damage=8, item_class='light-wooden-shield')
        self.assertFalse(any('provokes an attack of opportunity from the target' in note
                             for note in spared['notes']))
        destroyed = resolve_sunder(CORE, attacker=side(weaponGrip='one-handed',
                                                       weaponDamageTypes=('slashing',),
                                                       featIds=('improved-sunder',)),
                                   defender=DEFENDER, attacker_roll=20, defender_roll=0,
                                   damage=12, item_class='light-wooden-shield',
                                   prior_damage=2)
        self.assertTrue(destroyed['objectDestroyed'])
        missed = resolve_sunder(CORE, attacker=side(weaponGrip='one-handed',
                                                    weaponDamageTypes=('slashing',)),
                                defender=DEFENDER, attacker_roll=4, defender_roll=18)
        self.assertEqual(missed['outcome'], 'missed')
        self.assertTrue(any('deals no damage' in text for text in missed['consequences']))

    def test_the_requirements_and_the_size_scaling(self):
        with self.assertRaisesRegex(ValueError, 'slashing or bludgeoning'):
            resolve_sunder(CORE, attacker=side(), defender=DEFENDER, attacker_roll=20,
                           defender_roll=0, damage=8, item_class='light-blade')
        with self.assertRaisesRegex(ValueError, 'armor worn by another'):
            resolve_sunder(CORE, attacker=side(weaponDamageTypes=('slashing',)),
                           defender=DEFENDER, attacker_roll=20, defender_roll=0,
                           damage=8, item_class='armor')
        large = resolve_sunder(CORE, attacker=side(weaponDamageTypes=('slashing',)),
                               defender=DEFENDER, attacker_roll=20, defender_roll=0,
                               damage=11, item_class='two-handed-blade',
                               item_size_id='large')
        self.assertEqual(large['objectHitPoints'], 20)
        self.assertEqual(large['damageToObject'], 1)
        small = resolve_sunder(CORE, attacker=side(weaponDamageTypes=('slashing',)),
                               defender=DEFENDER, attacker_roll=20, defender_roll=0,
                               damage=16, item_class='two-handed-blade',
                               item_size_id='small')
        self.assertEqual(small['objectHitPoints'], 5)
        self.assertEqual(small['damageToObject'], 6)
        self.assertTrue(small['objectDestroyed'])

    def test_the_carried_object_path(self):
        carried = resolve_sunder(CORE, attacker=side(weaponDamageTypes=('slashing',)),
                                 defender=DEFENDER, item_class='light-blade',
                                 attacking_carried_object=True, carried_object_ac=11,
                                 carried_object_attack_total=15,
                                 carried_object_damage=6)
        self.assertEqual(carried['outcome'], 'hit')
        self.assertEqual(carried['objectHardness'], 10)
        self.assertEqual(carried['damageToObject'], 0)
        self.assertFalse(carried['objectDestroyed'])
        self.assertTrue(any('provokes an attack of opportunity' in note
                            for note in carried['notes']))
        undetermined = resolve_sunder(CORE,
                                      attacker=side(weaponDamageTypes=('slashing',)),
                                      defender=DEFENDER, item_class='light-blade',
                                      attacking_carried_object=True)
        self.assertEqual(undetermined['status'], 'needs-review')
        self.assertEqual(undetermined['reasonIds'],
                         ['carried-object-attack-undetermined'])


class TripTest(unittest.TestCase):
    """The touch attack, the opposed check, the counter, and the follow-up."""

    def test_the_win_and_the_follow_up_attack(self):
        result = resolve_trip(CORE, attacker=side(featIds=('improved-trip',)),
                              defender=DEFENDER, touch_attack_total=18,
                              defender_touch_ac=12, attacker_roll=11, defender_roll=7)
        self.assertEqual(result['attackerModifiers'],
                         [['size', 0], ['improved-trip', 4], ['strength', 4]])
        self.assertEqual(result['outcome'], 'tripped')
        self.assertTrue(any('Improved Trip: an immediate melee attack' in text
                            for text in result['consequences']))
        plain = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                             touch_attack_total=18, defender_touch_ac=12,
                             attacker_roll=11, defender_roll=7)
        self.assertEqual(plain['attackerModifiers'], [['size', 0], ['strength', 4]])
        self.assertFalse(any('Improved Trip' in text for text in plain['consequences']))

    def test_the_touch_attack_and_the_provocation(self):
        missed = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                              touch_attack_total=8, defender_touch_ac=12,
                              attacker_roll=20, defender_roll=0)
        self.assertEqual(missed['outcome'], 'grab-failed')
        self.assertTrue(any('provokes an attack of opportunity from the armed defender'
                            in note for note in missed['notes']))
        improved = resolve_trip(CORE, attacker=side(featIds=('improved-trip',)),
                                defender=DEFENDER, touch_attack_total=8,
                                defender_touch_ac=12, attacker_roll=20, defender_roll=0)
        self.assertFalse(any('provokes' in note for note in improved['notes']))
        # Improved Unarmed Strike alone disarms the provocation against armed foes.
        armed_strike = resolve_trip(CORE,
                                    attacker=side(featIds=('improved-unarmed-strike',)),
                                    defender=DEFENDER, touch_attack_total=8,
                                    defender_touch_ac=12, attacker_roll=20,
                                    defender_roll=0)
        self.assertFalse(any('provokes' in note for note in armed_strike['notes']))
        # But an unarmed defender never provokes on its own unarmed exposure.
        unarmed_defender = resolve_trip(CORE, attacker=side(),
                                        defender=dict(DEFENDER, armed=False),
                                        touch_attack_total=8, defender_touch_ac=12,
                                        attacker_roll=20, defender_roll=0)
        self.assertFalse(any('provokes' in note for note in unarmed_defender['notes']))
        # A weapon trip never provokes and notes the drop option.
        weapon = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                              tripping_with_weapon=True, touch_attack_total=18,
                              defender_touch_ac=12, attacker_roll=20, defender_roll=0)
        self.assertEqual(weapon['outcome'], 'tripped')
        self.assertTrue(any('no attack of opportunity' in note
                            for note in weapon['notes']))

    def test_the_counter_trip_and_the_weapon_drop(self):
        result = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                              touch_attack_total=18, defender_touch_ac=12,
                              attacker_roll=6, defender_roll=12,
                              defender_counter_roll=15, attacker_counter_response_roll=9)
        self.assertEqual(result['outcome'], 'held')
        self.assertEqual(result['counterOutcome'], 'attacker-tripped')
        self.assertTrue(result['attackerTripped'])
        self.assertTrue(any('falls prone' in text for text in result['consequences']))
        undetermined = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                                    touch_attack_total=18, defender_touch_ac=12,
                                    attacker_roll=6, defender_roll=12,
                                    defender_counter_roll=15,
                                    attacker_counter_response_roll=9,
                                    tripping_with_weapon=True)
        self.assertEqual(undetermined['status'], 'needs-review')
        self.assertEqual(undetermined['reasonIds'], ['weapon-drop-undetermined'])
        dropped = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                               touch_attack_total=18, defender_touch_ac=12,
                               attacker_roll=6, defender_roll=12,
                               defender_counter_roll=15,
                               attacker_counter_response_roll=9,
                               tripping_with_weapon=True, attacker_drops_weapon=True)
        self.assertFalse(dropped['attackerTripped'])
        self.assertTrue(any('drops the weapon and is not tripped' in text
                            for text in dropped['consequences']))

    def test_the_better_defense_score_and_the_mounted_ride(self):
        result = resolve_trip(CORE, attacker=side(),
                              defender=dict(DEFENDER, dexterityModifier=4,
                                            strengthModifier=1),
                              touch_attack_total=18, defender_touch_ac=12,
                              attacker_roll=20, defender_roll=10)
        self.assertEqual(result['defenderTotal'], 10 + 4)
        self.assertEqual(result['outcome'], 'tripped')
        mounted = resolve_trip(CORE, attacker=side(), defender=DEFENDER,
                               defender_mounted=True, defender_ride_in_place=True,
                               defender_ride_check=13, touch_attack_total=18,
                               defender_touch_ac=12, attacker_roll=8, defender_roll=10)
        self.assertEqual(mounted['defenderTotal'], 13)
        self.assertTrue(any('Ride check' in note for note in mounted['notes']))
        with self.assertRaisesRegex(ValueError, 'at most one size category larger'):
            resolve_trip(CORE, attacker=side(),
                         defender=dict(DEFENDER, sizeId='huge'), touch_attack_total=18,
                         defender_touch_ac=12, attacker_roll=20, defender_roll=0)


class UnarmedStrikeProfileTest(unittest.TestCase):
    """The unarmed-strike profile reads the stamp and fails closed without it."""

    def test_the_profile(self):
        profile = unarmed_strike_profile(CORE, side(featIds=('improved-unarmed-strike',)))
        self.assertEqual(profile, {'armedWhileUnarmed': True, 'lethalDamageAtOption': True,
                                   'provokesAoOFromArmedOpponents': False,
                                   'getsAoOAgainstUnarmedAttackers': True,
                                   'featId': 'improved-unarmed-strike'})
        with self.assertRaisesRegex(ValueError, 'requires improved-unarmed-strike'):
            unarmed_strike_profile(CORE, side())


if __name__ == '__main__':
    unittest.main()
