import json
import unittest

from tools.game_time import end_turn, new_encounter, start_next_turn
from tools.mounted import project_mount
from tools.mounted_encounter import (control_mount, mount_or_dismount, mounted_attack_context,
                                     move_mounted, resolve_mount_fall, spend_mounted_attack)
from tools.core_cache import load_core
from tools.organize_core import PATH


class MountedEncounterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def projection(self, definition, **kwargs):
        base = self.core['companions']['creaturesById'][definition]
        return dict(instanceId='mount', **project_mount(self.core, base, rider_size_id='medium',
                                                         rider_weight_lb=100, **kwargs))

    def mount(self, projection, **kwargs):
        encounter, _ = start_next_turn(new_encounter(['rider', 'mount', 'enemy']))
        return mount_or_dismount(self.core, encounter, 'rider', projection, position_confirmed=True, **kwargs)

    def test_fast_mount_charge_and_lance_require_active_pair(self):
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        self.assertEqual(state['mountedByRiderId'], {'rider': 'mount'})
        self.assertEqual(state['actions']['move'], 1)
        self.assertEqual(self.mount(mount, fast=True, ride_total=19)['actions']['move'], 0)
        state = move_mounted(state, 'rider', mount, distance_ft=65, pace='charge', path_confirmed=True)
        self.assertEqual(state['actions']['move'], 1)
        with self.assertRaisesRegex(ValueError, 'budget'):
            move_mounted(state, 'rider', mount, distance_ft=5, path_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'full attack'):
            spend_mounted_attack(self.core, state, 'rider', mount, full_attack=True)
        attacked, context = spend_mounted_attack(self.core, state, 'rider', mount,
                                                   weapon_id='weapon:lance', charge_endpoint_confirmed=True)
        self.assertEqual((context['lanceDamageMultiplier'], context['meleeAttackBonus'],
                          context['armorClassAdjustment']), (2, 2, -2))
        self.assertEqual(attacked['actions']['standard'], 0)
        next_turn, _ = start_next_turn(end_turn(attacked)[0])
        self.assertEqual(next_turn['order'][next_turn['index']], 'enemy')
        released, fall = resolve_mount_fall(self.core, state, 'rider', mount, ride_total=14)
        self.assertEqual(fall['fallDamageDice'], '1d6')
        with self.assertRaisesRegex(ValueError, 'active mount'):
            mounted_attack_context(self.core, released, 'rider', mount)

    def test_combat_control_and_normal_dismount(self):
        mount = self.projection('horse-light', training={'purposeId': 'riding'})
        state = self.mount(mount, fast=True, ride_total=20)
        with self.assertRaisesRegex(ValueError, 'control'):
            move_mounted(state, 'rider', mount, distance_ft=5, path_confirmed=True)
        failed = control_mount(state, 'rider', mount, ride_total=19)
        self.assertTrue(failed['actions']['blocked'])
        self.assertEqual((failed['actions']['move'], failed['actions']['standard']), (0, 0))
        from tools.encounter_conditions import change_conditions
        failed = change_conditions(self.core, failed, 'rider', add=['dazzled'])
        self.assertTrue(failed['actions']['blocked'])
        with self.assertRaisesRegex(ValueError, 'cannot take actions'):
            from tools.game_time import spend_action
            spend_action(failed, 'standard')
        controlled = control_mount(state, 'rider', mount, ride_total=20)
        moved = move_mounted(controlled, 'rider', mount, distance_ft=60, pace='double-move', path_confirmed=True)
        context = mounted_attack_context(self.core, moved, 'rider', mount, ranged=True)
        self.assertEqual(context['rangedAttackPenalty'], -4)
        self.assertTrue(context['rangedAttackAtHalfMovement'])
        released = mount_or_dismount(self.core, state, 'rider', mount, dismount=True, position_confirmed=True)
        self.assertEqual(released['mountedByRiderId'], {})
        self.assertEqual(released['actions']['move'], 0)

    def test_confirmed_mount_conditions_limit_its_movement(self):
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        for condition in ('no-run', 'no-charge'):
            restricted = dict(mount, conditionFlags=[condition])
            pace = 'run' if condition == 'no-run' else 'charge'
            with self.assertRaisesRegex(ValueError, 'condition prohibits'):
                move_mounted(state, 'rider', restricted, distance_ft=20, pace=pace, path_confirmed=True)
        for condition in ('no-actions', 'immobile', 'mental-actions-only'):
            with self.assertRaisesRegex(ValueError, 'mount cannot'):
                move_mounted(state, 'rider', dict(mount, conditionFlags=[condition]), distance_ft=5, path_confirmed=True)
        limited = dict(mount, conditionFlags=['single-move-only'])
        with self.assertRaisesRegex(ValueError, 'budget'):
            move_mounted(state, 'rider', limited, distance_ft=10, pace='double-move', path_confirmed=True)
        moved = move_mounted(state, 'rider', limited, distance_ft=5, path_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'budget'):
            move_mounted(moved, 'rider', limited, distance_ft=5, path_confirmed=True)
        base = self.core['companions']['creaturesById']['warhorse-heavy']
        from tools.companion_sheet import apply_active_conditions
        sheet = apply_active_conditions(dict(abilityScores=base['abilityScores'], landSpeedFt=base['landSpeedFt']),
                                        self.core, condition_ids=['fatigued'])
        projection = project_mount(self.core, base, creature_sheet=sheet, rider_size_id='medium', rider_weight_lb=100)
        self.assertIn('no-run', projection['conditionFlags'])
        self.assertIn('no-charge', projection['conditionFlags'])

    def test_climb_failed_ride_removes_rider_but_does_not_invent_damage(self):
        mount = self.projection('monstrous-spider-large', suitability='suitable',
                                saddle=dict(itemId='gear:saddle-exotic-riding', sizeId='large'),
                                training=dict(purposeId='riding'), locomotion='quadruped')
        state = self.mount(mount)
        moved = move_mounted(state, 'rider', mount, mode='climb', distance_ft=20, in_combat=False,
                             ride_total=5, path_confirmed=True)
        self.assertEqual(moved['mountedByRiderId'], {'rider': 'mount'})
        fallen = move_mounted(state, 'rider', mount, mode='climb', distance_ft=20, in_combat=False,
                              ride_total=4, path_confirmed=True)
        self.assertEqual(fallen['mountedByRiderId'], {})
        self.assertTrue(fallen['mountMovementByInstanceId']['mount']['lostSeat'])
        self.assertIsNone(fallen['mountMovementByInstanceId']['mount']['distanceFt'])


class MountedFeatMachinesTest(unittest.TestCase):
    """The 2026-12-06 mounted slice: the five mounted feats consume their
    stamps through the encounter machinery — the Mounted Combat hit-negation
    reaction, Mounted Archery's halved ranged penalty, Ride-By Attack's
    continued charge, Spirited Charge's damage multiplier, and Trample's
    mounted overrun bridge into the maneuver engine."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def projection(self, definition, **kwargs):
        base = self.core['companions']['creaturesById'][definition]
        return dict(instanceId='mount', **project_mount(self.core, base, rider_size_id='medium',
                                                        rider_weight_lb=100, **kwargs))

    def mount(self, projection, **kwargs):
        encounter, _ = start_next_turn(new_encounter(['rider', 'mount', 'enemy']))
        return mount_or_dismount(self.core, encounter, 'rider', projection, position_confirmed=True, **kwargs)

    def test_the_mounted_combat_reaction_negates_once_per_round(self):
        from tools.mounted_encounter import negate_mount_hit
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        result, outcome = negate_mount_hit(self.core, state, 'rider', mount,
                                           attack_total=14, ride_total=17)
        self.assertTrue(outcome['negated'])
        self.assertEqual(outcome['effectiveMountAc'], 17)
        self.assertEqual(result['mountHitNegationByRiderId']['rider']['round'], result['round'])
        with self.assertRaisesRegex(ValueError, 'already been used this round'):
            negate_mount_hit(self.core, result, 'rider', mount, attack_total=14, ride_total=18)
        next_round, _ = start_next_turn(end_turn(result)[0])
        next_round, _ = start_next_turn(end_turn(next_round)[0])
        _, again = negate_mount_hit(self.core, next_round, 'rider', mount,
                                    attack_total=12, ride_total=11)
        self.assertFalse(again['negated'])

    def test_mounted_archery_halves_the_ranged_penalty(self):
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        state = move_mounted(state, 'rider', mount, distance_ft=60, pace='double-move',
                             path_confirmed=True)
        plain = mounted_attack_context(self.core, state, 'rider', mount, ranged=True)
        self.assertEqual(plain['rangedAttackPenalty'], -4)
        self.assertFalse(plain['rangedPenaltyHalvedByArchery'])
        halved = mounted_attack_context(self.core, state, 'rider', mount, ranged=True,
                                        rider_feat_ids=('mounted-archery',))
        self.assertEqual(halved['rangedAttackPenalty'], -2)
        self.assertTrue(halved['rangedPenaltyHalvedByArchery'])

    def test_the_spirited_charge_multiplier(self):
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        state = move_mounted(state, 'rider', mount, distance_ft=65, pace='charge',
                             path_confirmed=True)
        plain = mounted_attack_context(self.core, state, 'rider', mount,
                                       charge_endpoint_confirmed=True)
        self.assertIsNone(plain['spiritedChargeDamageMultiplier'])
        weapon = mounted_attack_context(self.core, state, 'rider', mount,
                                        charge_endpoint_confirmed=True,
                                        rider_feat_ids=('spirited-charge',))
        self.assertEqual(weapon['spiritedChargeDamageMultiplier'], 2)
        lance = mounted_attack_context(self.core, state, 'rider', mount, weapon_id='weapon:lance',
                                       charge_endpoint_confirmed=True,
                                       rider_feat_ids=('spirited-charge',))
        self.assertEqual(lance['spiritedChargeDamageMultiplier'], 3)
        self.assertEqual(lance['lanceDamageMultiplier'], 2)

    def test_the_ride_by_charge_legs_and_gates(self):
        from tools.mounted_encounter import ride_by_charge
        mount = self.projection('warhorse-heavy')
        state = self.mount(mount, fast=True, ride_total=20)
        speed = mount['landSpeedFt']
        result, context = ride_by_charge(self.core, state, 'rider', mount, leg_one_ft=speed,
                                         leg_two_ft=speed - 10, straight_line_confirmed=True,
                                         rider_feat_ids=('ride-by-attack',))
        self.assertEqual(context['totalMovedFt'], speed * 2 - 10)
        self.assertEqual(context['speedLimitFt'], speed * 2)
        self.assertEqual(context['meleeAttackBonus'], 2)
        self.assertTrue(context['noAoOFromAttackedOpponent'])
        movement = result['mountMovementByInstanceId']['mount']
        self.assertEqual((movement['pace'], movement['actions'], movement['distanceFt']),
                         ('charge', 2, speed * 2 - 10))
        with self.assertRaisesRegex(ValueError, 'exceed double the mounted speed'):
            ride_by_charge(self.core, state, 'rider', mount, leg_one_ft=speed,
                           leg_two_ft=speed + 10, straight_line_confirmed=True,
                           rider_feat_ids=('ride-by-attack',))
        with self.assertRaisesRegex(ValueError, 'requires the ride-by-attack feat'):
            ride_by_charge(self.core, state, 'rider', mount, leg_one_ft=30, leg_two_ft=30,
                           straight_line_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'straight-line'):
            ride_by_charge(self.core, state, 'rider', mount, leg_one_ft=30, leg_two_ft=30,
                           rider_feat_ids=('ride-by-attack',))

    def test_the_trample_mounted_overrun(self):
        attacker = dict(sizeId='medium', strengthModifier=4, dexterityModifier=2, bab=5,
                        featIds=('trample',), weaponGrip='one-handed', armed=True,
                        mounted=True, weaponDamageTypes=('piercing',))
        defender = dict(sizeId='medium', strengthModifier=3, dexterityModifier=2, bab=3,
                        featIds=(), legs=2, weaponGrip='one-handed', armed=True)
        from tools.combat_maneuvers import resolve_overrun
        result = resolve_overrun(self.core, attacker=attacker, defender=defender,
                                 attacker_roll=15, defender_roll=9)
        self.assertEqual(result['outcome'], 'knocked-prone')
        self.assertEqual(result['notes'],
                         ['Trample: the target may not choose to avoid the overrun'])
        self.assertTrue(any('hoof attack' in text and '+4' in text
                            for text in result['consequences']))
        # On foot the avoid-or-block choice is back in the defender's hands.
        on_foot = dict(attacker, mounted=False)
        gated = resolve_overrun(self.core, attacker=on_foot, defender=defender)
        self.assertEqual(gated['status'], 'needs-review')
        self.assertEqual(gated['reasonIds'], ['defender-avoid-or-block-undetermined'])

    def test_movement_paces_track_the_projected_speed(self):
        # The encounter pace budget is the projected mount speed, not the base
        # one: a heavy-loaded warhorse runs at 35 ft. and x3.
        base = self.core['companions']['creaturesById']['warhorse-heavy']
        mount = dict(instanceId='mount', **project_mount(self.core, base, rider_size_id='medium',
                                                        rider_weight_lb=400, rider_inventory_lb=500))
        self.assertEqual((mount['loadBand'], mount['landSpeedFt'], mount['runMultiplier']),
                         ('heavy', 35, 3))
        moved = move_mounted(self.mount(mount, ride_total=25), 'rider', mount,
                             distance_ft=70, pace='double-move', path_confirmed=True)
        self.assertEqual(moved['mountMovementByInstanceId']['mount']['distanceFt'], 70)
        ran = move_mounted(self.mount(mount, ride_total=25), 'rider', mount,
                           distance_ft=105, pace='run', path_confirmed=True)
        self.assertEqual(ran['mountMovementByInstanceId']['mount']['pace'], 'run')
        with self.assertRaisesRegex(ValueError, 'allowance'):
            move_mounted(self.mount(mount, ride_total=25), 'rider', mount,
                         distance_ft=106, pace='run', path_confirmed=True)

    def test_the_five_mounted_feats_flip_onto_the_machines(self):
        feats = self.core['feats']['byId']
        self.assertIn('mounted_encounter.py negate_mount_hit',
                      feats['mounted-combat']['machine'])
        self.assertIn('mounted_encounter.py mounted_attack_context',
                      feats['mounted-archery']['machine'])
        self.assertIn('mounted_encounter.py ride_by_charge',
                      feats['ride-by-attack']['machine'])
        self.assertIn('mounted_encounter.py mounted_attack_context',
                      feats['spirited-charge']['machine'])
        self.assertIn('combat_maneuvers.py resolve_overrun', feats['trample']['machine'])
        for key in ('mounted-combat', 'mounted-archery', 'ride-by-attack',
                    'spirited-charge', 'trample'):
            self.assertEqual(feats[key]['automation'], 'partial', key)
