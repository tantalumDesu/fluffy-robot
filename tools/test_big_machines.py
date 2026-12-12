"""The big-machine slice — iron flask, cube of force, mirror of life
trapping, and their stamped companions.

The flask's capture transaction confirms the DC 19 Will outcome, gates the
once-per-day command word on the campaign day, holds one captive, records
the second attempt's +2 and hostility, and frees with or without the
command word (the 1-hour service or natural inclinations recorded). The
cube's pool renews to 36 each campaign day; pressing a face drains its
per-minute cost and caps speed; drains record damage and spell losses.
The mirror's cell ledger traps on a confirmed save (constructs, undead,
and nonliving matter refused), calls powerless prisoners, and frees. The
stamps: the robe of stars' shuriken pool and astral travel, the helm of
brilliance's four gem pools and its overload, the opposition mirror's
daily toggles, the cubic gate's three presses, the frost cube's
thresholds, and the well's profile. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.cube_of_force import drain_charges, press_face
from tools.game_time import new_encounter, start_next_turn
from tools.iron_flask import capture_creature, free_creature
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, new_inventory
from tools.mirror_life_trapping import call_prisoner, free_prisoner, trap_creature

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def hold(slug):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
    return inventory, key


def sound(slug, power_id, attempt_id='try-1', seconds=9000, **overrides):
    inventory, key = hold(slug)
    encounter = clock(seconds)
    facts = dict(caller_action='standard', caller_provokes=False)
    facts.update(overrides)
    return speak_command_word(CORE, inventory, encounter, 'hero', key,
                              attempt_id=attempt_id, power_id=power_id, **facts), key


class IronFlaskTest(unittest.TestCase):
    """The capture and freeing transactions type on the flask machine."""

    def capture(self, attempt_id='cap-1', day_id=0, seconds=9000, **overrides):
        inventory, key = hold('iron-flask')
        encounter = clock(seconds)
        facts = dict(target_id='outsider-baal', save_failed=True, day_id=day_id)
        facts.update(overrides)
        return capture_creature(CORE, inventory, encounter, 'hero', key,
                                attempt_id=attempt_id, **facts), key

    def test_the_profile_carries_the_table(self):
        profile = ITEMS['magic:wondrous:iron-flask']['flaskProfile']
        self.assertEqual(profile['save'], dict(kind='Will', dc=19,
                                               mode='forces the creature in on a '
                                                    'failure'))
        self.assertEqual(len(profile['contentsTable']), 25)
        self.assertEqual(profile['contentsTable'][0]['contents'], 'Empty')
        self.assertEqual(profile['contentsTable'][-1]['contents'],
                         'Demon (balor) or devil (pit fiend)—equal chance for either')
        self.assertEqual(profile['secondAttempt'], dict(saveBonus=2, hostile=True))

    def test_the_capture_transaction(self):
        (inventory, spent, receipt), key = self.capture()
        self.assertEqual(receipt['status'], 'captured')
        self.assertEqual(receipt['save']['dc'], 19)
        state = inventory['itemsByInstanceId'][key]['state']
        self.assertEqual(state['captive']['targetId'], 'outsider-baal')
        self.assertIn('outsider-baal', state['priorCaptives'])

    def test_the_gates(self):
        with self.assertRaisesRegex(ValueError, 'Record the DC 19 Will save outcome'):
            self.capture(save_failed=False)
        (inventory, spent, receipt), key = self.capture()
        with self.assertRaisesRegex(ValueError, 'Only one creature at a time'):
            capture_creature(CORE, inventory, clock(9006), 'hero', key,
                             attempt_id='cap-2', target_id='other',
                             save_failed=True, day_id=0)
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            capture_creature(CORE, inventory, clock(9006), 'hero', key,
                             attempt_id='cap-1', target_id='other',
                             save_failed=True, day_id=1)

    def test_the_second_attempt_needs_the_prior_captive(self):
        with self.assertRaisesRegex(ValueError, 'applies only to a creature'):
            self.capture(second_attempt=True)
        (inventory, spent, receipt), key = self.capture()
        inventory, spent, receipt = free_creature(CORE, inventory, clock(9006),
                                                  'hero', key, attempt_id='free-1',
                                                  by_command_word=False)
        self.assertEqual(receipt['status'], 'freed')
        self.assertIn('natural inclinations', receipt['service']['text'])
        inventory, spent, receipt = capture_creature(
            CORE, inventory, clock(9012), 'hero', key, attempt_id='cap-2',
            target_id='outsider-baal', save_failed=True, day_id=1,
            second_attempt=True)
        self.assertEqual(receipt['secondAttemptBonus'], 2)
        self.assertTrue(receipt['hostile'])

    def test_the_commanded_service(self):
        (inventory, spent, receipt), key = self.capture()
        inventory, spent, receipt = free_creature(CORE, inventory, clock(9006),
                                                  'hero', key, attempt_id='free-1',
                                                  by_command_word=True)
        self.assertEqual(receipt['service']['hours'], 1)
        self.assertIsNone(inventory['itemsByInstanceId'][key]['state']['captive'])
        with self.assertRaisesRegex(ValueError, 'holds no captured creature'):
            free_creature(CORE, inventory, clock(9012), 'hero', key,
                          attempt_id='free-2', by_command_word=True)


class CubeOfForceTest(unittest.TestCase):
    """The face screens and the renewed charge pool."""

    def press(self, face_id, attempt_id='f-1', day_id=0, seconds=9000, **overrides):
        inventory, key = hold('cube-of-force')
        encounter = clock(seconds)
        facts = dict(face_id=face_id, day_id=day_id)
        facts.update(overrides)
        return press_face(CORE, inventory, encounter, 'hero', key,
                          attempt_id=attempt_id, **facts), key

    def test_the_profile_table(self):
        profile = ITEMS['magic:wondrous:cube-of-force']['cubeOfForceProfile']
        self.assertEqual(profile['chargesPerDay'], 36)
        self.assertEqual(profile['damageDrain'], dict(threshold=30,
                                                      chargesPer='10 points beyond 30'))
        self.assertEqual(profile['spellDrainsById']['disintegrate'], 6)
        self.assertEqual(len(profile['facesById']), 6)
        self.assertEqual(profile['facesById'][4],
                         dict(face=5, chargeCost=6, maxSpeed='10 ft.',
                              effect='Keeps out all things'))
        self.assertEqual(profile['facesById'][5]['effect'], 'Deactivates')

    def test_pressing_a_face_drains_and_caps_speed(self):
        (inventory, spent, receipt), key = self.press(1)
        self.assertEqual((receipt['chargeCost'], receipt['chargesRemaining']), (1, 35))
        self.assertEqual(receipt['activeFace'], 1)
        self.assertEqual(receipt['maxSpeed'], '30 ft.')
        state = inventory['itemsByInstanceId'][key]['state']['chargePool']
        self.assertEqual(state, dict(dayId=0, charges=35, activeFace=1))

    def test_faces_switch_and_deactivate(self):
        (inventory, spent, receipt), key = self.press(2)
        inventory, spent, receipt = press_face(CORE, inventory, clock(9006), 'hero',
                                               key, attempt_id='f-2', face_id=4,
                                               day_id=0)
        self.assertEqual((receipt['activeFace'], receipt['chargesRemaining']),
                         (4, 30))
        inventory, spent, receipt = press_face(CORE, inventory, clock(9012), 'hero',
                                               key, attempt_id='f-3', face_id=6,
                                               day_id=0)
        self.assertTrue(receipt['deactivated'])
        self.assertIsNone(receipt['activeFace'])
        self.assertEqual(receipt['chargesRemaining'], 30)

    def test_the_pool_renews_each_campaign_day(self):
        (inventory, spent, receipt), key = self.press(5)
        self.assertEqual(receipt['chargesRemaining'], 30)
        # The face-5 screen persists across the boundary, so pressing a
        # different face on the new day shows the renewed pool (36 − 4).
        inventory, spent, receipt = press_face(CORE, inventory, clock(90000), 'hero',
                                               key, attempt_id='f-2', face_id=4,
                                               day_id=1)
        self.assertEqual(receipt['chargesRemaining'], 32)
        # Pressing the currently active face 4 again deactivates for free.
        inventory, spent, receipt = press_face(CORE, inventory, clock(90006), 'hero',
                                               key, attempt_id='f-3', face_id=4,
                                               day_id=1)
        self.assertTrue(receipt['deactivated'])
        self.assertEqual(receipt['chargesRemaining'], 32)
        self.assertIsNone(receipt['activeFace'])

    def test_the_drain_record(self):
        (inventory, spent, receipt), key = self.press(1)
        inventory, report = drain_charges(CORE, inventory, key, charges=5,
                                          reason='a 80-point blow (5 charges beyond '
                                                 'the 30-point threshold)', day_id=0)
        self.assertEqual(report['chargesRemaining'], 30)
        with self.assertRaisesRegex(ValueError, 'exceeds today\'s pool'):
            drain_charges(CORE, inventory, key, charges=36,
                          reason='overdrain', day_id=0)


class MirrorOfLifeTrappingTest(unittest.TestCase):
    """The cell ledger traps, calls, and frees."""

    def test_the_profile(self):
        profile = ITEMS['magic:wondrous:mirror-of-life-trapping']['mirrorProfile']
        self.assertEqual(profile['cellsCount'], 15)
        self.assertEqual(profile['trap']['save'], dict(kind='Will', dc=23,
                                                       mode='trapped'))
        self.assertEqual(profile['reflectionChance'], dict(unaware=100, aware=50))
        self.assertIn('constructs', profile['trap']['immune'])

    def test_trap_then_call_then_free(self):
        inventory, key = hold('mirror-of-life-trapping')
        inventory, report = trap_creature(CORE, inventory, key,
                                          target_id='ogre-warlord',
                                          target_kind_id='giantoid',
                                          save_failed=True, aware_of_mirror=False)
        self.assertEqual(report['cellIndex'], 0)
        self.assertEqual(report['reflectionChance'], 100)
        inventory, spent, receipt = call_prisoner(CORE, inventory, clock(), 'hero',
                                                  key, attempt_id='call-1',
                                                  cell_index=0)
        self.assertTrue(receipt['powerlessConversation'])
        inventory, spent, receipt = free_prisoner(CORE, inventory, clock(9006),
                                                  'hero', key, attempt_id='free-1',
                                                  cell_index=0)
        self.assertEqual(receipt['status'], 'freed')
        self.assertEqual(receipt['cellsRemaining'], 0)

    def test_the_trapping_gates(self):
        inventory, key = hold('mirror-of-life-trapping')
        with self.assertRaisesRegex(ValueError, 'only a failure traps'):
            trap_creature(CORE, inventory, key, target_id='ogre',
                          target_kind_id='giantoid', save_failed=False,
                          aware_of_mirror=False)
        with self.assertRaisesRegex(ValueError, 'are not trapped'):
            trap_creature(CORE, inventory, key, target_id='bone-naga',
                          target_kind_id='undead', save_failed=True,
                          aware_of_mirror=False)
        inventory, report = trap_creature(CORE, inventory, key,
                                          target_id='ogre-warlord',
                                          target_kind_id='giantoid',
                                          save_failed=True, aware_of_mirror=True)
        self.assertEqual(report['reflectionChance'], 50)
        with self.assertRaisesRegex(ValueError, 'already holds a prisoner'):
            trap_creature(CORE, inventory, key, target_id='ogre',
                          target_kind_id='giantoid', save_failed=True,
                          aware_of_mirror=False, confirmed_cell_index=0)

    def test_call_and_free_need_an_occupied_cell(self):
        inventory, key = hold('mirror-of-life-trapping')
        with self.assertRaisesRegex(ValueError, 'holds a prisoner'):
            call_prisoner(CORE, inventory, clock(), 'hero', key,
                          attempt_id='call-1', cell_index=3)


class BigMachineStampsTest(unittest.TestCase):
    """The stamped big items ride the pooled machines."""

    def test_the_robe_of_stars(self):
        rows = ITEMS['magic:wondrous:robe-of-stars']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows],
                         ['astral-travel', 'star-shuriken'])
        self.assertEqual(rows[1]['usesEver'], 6)
        self.assertTrue(rows[1]['payload']['proficiencyGranted'])
        effect, = ITEMS['magic:wondrous:robe-of-stars']['passiveEffects']
        self.assertEqual(effect['luckBonus'],
                         dict(statId='saves', amount=1, kind='luck'))

    def test_the_shuriken_pool_depletes_to_nonmagical_stars_only(self):
        (inventory, spent, receipt), key = sound('robe-of-stars', 'star-shuriken',
                                                 uses_ever=6)
        self.assertEqual(receipt['usesRemaining'], 5)

    def test_the_helm_of_brilliance(self):
        rows = ITEMS['magic:wondrous:helm-of-brilliance']['commandWordPowers']
        self.assertEqual([row['usesEver'] for row in rows], [10, 20, 30, 40])
        self.assertEqual(rows[2]['payload']['damage'], '10d6')
        record = ITEMS['magic:wondrous:helm-of-brilliance']['passiveEffects'][0]
        self.assertEqual(record['undeadLight']['damage'], '1d6')
        self.assertEqual(record['fireResistance'], dict(amount=30, doesNotStack=True))
        self.assertTrue(record['overload']['diamonds'].startswith('prismatic sprays'))
        self.assertIn('caller-side detonation', record['overload']['resolution'])

    def test_the_opposition_mirror_toggles_four_times_a_day(self):
        row = ITEMS['magic:wondrous:mirror-of-opposition']['commandWordPowers'][0]
        self.assertEqual((row['dailyLimit'], row['togglePower']), (4, True))
        (inventory, spent, receipt), key = sound('mirror-of-opposition', 'oppose',
                                                 toggle=True, daily_limit=4, day_id=0)
        self.assertTrue(receipt['active'])
        self.assertIn('caller-side duplicate',
                      row['payload']['duplicate']['worldResolution'])

    def test_the_cubic_gate_presses(self):
        rows = ITEMS['magic:wondrous:cubic-gate']['commandWordPowers']
        self.assertEqual([row['id'] for row in rows],
                         ['press-open', 'press-close', 'press-twice-transport'])
        self.assertEqual(rows[0]['payload']['outsiderChance'],
                         dict(chancePct=10, per='minute', determine='randomly'))
        self.assertEqual(rows[2]['payload']['escape'],
                         dict(kind='Will', dc=23, mode='avoids this fate'))

    def test_the_frost_cube_and_the_well(self):
        row = ITEMS['magic:wondrous:cube-of-frost-resistance']['commandWordPowers'][0]
        self.assertEqual(row['payload']['collapse']['lockout'],
                         dict(unit='hour', amount=1))
        self.assertEqual(row['payload']['destroyed']['when'],
                         'more than 100 points of cold damage in a 10-round period')
        profile = ITEMS['magic:wondrous:well-of-many-worlds']['wellProfile']
        self.assertTrue(profile['twoWay'])
        self.assertIn('chosen randomly', profile['destination'])

    def test_the_apparatus_records_its_vehicle_frame(self):
        profile = ITEMS['magic:wondrous:apparatus-of-the-crab']['apparatusProfile']
        self.assertEqual(profile['vehicle']['armorClass'], 20)
        self.assertEqual(profile['vehicle']['hitPoints'], 200)
        self.assertEqual(profile['levers'], 10)
        self.assertIn('caller-side', profile['leverEffects'])


if __name__ == '__main__':
    unittest.main()
