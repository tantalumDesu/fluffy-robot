"""The TotM scene kit: one composition receipt — light, sound, tongues, dispositions."""
import unittest

from tools.core_cache import load_core
from tools.scene_kit import (attitude_shift, compose_scene, listen_dc,
                             reputation_interaction, shared_languages)

CORE = load_core()


class ListenDcTest(unittest.TestCase):
    """2026-12-08 bake correction: the Move Silently modifiers re-derived
    from the canon's own raw text ("Move Silently check result –4" / "–20")."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_baked_table_carries_the_move_silently_modifiers(self):
        rows = {row['id']: row for row in self.core['mechanics']['listenCheckDCs']['rows']}
        self.assertEqual(rows['moving-at-full-speed']['dc']['modifier'], -4)
        self.assertEqual(rows['running-or-charging']['dc']['modifier'], -20)
        self.assertEqual(rows['moving-at-half-speed']['dc']['modifier'], 0)
        self.assertEqual(rows['behind-an-obstacle-door']['dc']['modifier'], 5)

    def test_the_activity_row_sets_the_base(self):
        speaking = listen_dc(self.core, activity_id='in-combat-or-speaking', distance_ft=0)
        self.assertEqual(speaking['dc'], 0)
        sneaky = listen_dc(self.core, activity_id='moving-at-full-speed',
                           move_silently_result=12, distance_ft=0)
        self.assertEqual(sneaky['dc'], 8)  # the MS result minus the canon's 4
        self.assertIn('Move Silently 12 -4', sneaky['parts'][0]['baseText'])

    def test_distance_composes_per_whole_ten_feet(self):
        at_twenty = listen_dc(self.core, activity_id='in-combat-or-speaking', distance_ft=20)
        at_twentyfive = listen_dc(self.core, activity_id='in-combat-or-speaking', distance_ft=25)
        self.assertEqual(at_twenty['dc'], 2)
        self.assertEqual(at_twentyfive['dc'], 2)  # whole 10-foot steps: 25 ft is two

    def test_obstacles_stack_once_and_refuse_unknowns(self):
        door = listen_dc(self.core, activity_id='in-combat-or-speaking',
                         distance_ft=30, obstacle_id='behind-an-obstacle-door')
        self.assertEqual(door['dc'], 8)  # 0 + 3 + 5
        with self.assertRaisesRegex(ValueError, 'obstacle row'):
            listen_dc(self.core, activity_id='in-combat-or-speaking',
                      obstacle_id='some-distance-away')
        with self.assertRaisesRegex(ValueError, 'Move Silently'):
            listen_dc(self.core, activity_id='running-or-charging', distance_ft=0)
        with self.assertRaisesRegex(ValueError, 'fixed activity row'):
            listen_dc(self.core, activity_id='in-combat-or-speaking',
                      move_silently_result=10)


class AttitudeShiftTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_matrix_cells_read_as_canon(self):
        shift = attitude_shift(self.core, 'Indifferent', 'Friendly')
        self.assertEqual(shift['dc'], 15)
        hostile = attitude_shift(self.core, 'Hostile', 'Hostile')
        self.assertIsNone(hostile['dc'])
        self.assertTrue(hostile['unreachable'])  # the canon's "Less than 20"
        dead_end = attitude_shift(self.core, 'Helpful', 'Hostile')
        self.assertIsNone(dead_end['dc'])
        self.assertFalse(dead_end['unreachable'])  # the canon's "—"

    def test_unknown_attitudes_refuse(self):
        with self.assertRaisesRegex(ValueError, 'Unknown attitude'):
            attitude_shift(self.core, 'Adoring', 'Friendly')


class SharedLanguagesTest(unittest.TestCase):
    def test_the_intersection_and_the_refusal(self):
        self.assertEqual(shared_languages(['Common', 'Elven', 'Draconic'], ['Elven', 'Draconic']),
                         ['Elven', 'Draconic'])
        self.assertEqual(shared_languages(['Common'], ['Goblin']), [])
        with self.assertRaises(ValueError):
            shared_languages(['Common', ''], ['Common'])


class ReputationInteractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_a_positive_opinion_bonuses_the_canon_skill_list(self):
        receipt = reputation_interaction(self.core, recognized=True, opinion='positive',
                                         reputation_bonus=4)
        self.assertEqual(receipt['skillModifiers'],
                         {'bluff': 4, 'diplomacy': 4, 'gather-information': 4, 'perform': 4})
        self.assertEqual(receipt['recognitionCheck']['standardDc'], 25)

    def test_a_negative_opinion_penalizes_bluff_and_intimidate_only(self):
        receipt = reputation_interaction(self.core, recognized=True, opinion='negative',
                                         reputation_bonus=4)
        self.assertEqual(receipt['skillModifiers'], {'bluff': -4, 'intimidate': -4})

    def test_recognition_is_the_gate(self):
        receipt = reputation_interaction(self.core, recognized=False, opinion='positive',
                                         reputation_bonus=6)
        self.assertEqual(receipt['skillModifiers'], {})
        low_int = reputation_interaction(self.core, recognized=True, opinion='positive',
                                         reputation_bonus=6, recognizer_int=4)
        self.assertEqual(low_int['skillModifiers'], {})
        self.assertIn('below 5', low_int['note'])

    def test_the_bonus_and_the_opinion_are_validated(self):
        with self.assertRaises(ValueError):
            reputation_interaction(self.core, recognized=True, opinion='positive',
                                   reputation_bonus=-1)
        with self.assertRaisesRegex(ValueError, "'positive' or 'negative'"):
            reputation_interaction(self.core, recognized=True, opinion='hostile',
                                   reputation_bonus=2)


class ComposeSceneTest(unittest.TestCase):
    """One receipt for the whole scene: light × darkvision, sounds, pairs."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_one_receipt_carries_every_section(self):
        scene = compose_scene(
            self.core,
            viewers=[
                dict(viewerId='drow', darkvisionFt=120,
                     sources=[dict(sourceId='lantern-bullseye', distanceFt=5)]),
                dict(viewerId='human', darkvisionFt=0,
                     sources=[dict(sourceId='lantern-bullseye', distanceFt=5)]),
            ],
            listeners=[
                dict(listenerId='human', activityId='moving-at-full-speed',
                     distanceFt=25, obstacleId='behind-an-obstacle-door',
                     moveSilentlyResult=12),
            ],
            pairs=[
                dict(actorIds=['drow', 'human'], aLanguages=['Common', 'Elven', 'Undercommon'],
                     bLanguages=['Common', 'Draconic'],
                     attitude=dict(current='Indifferent', desired='Friendly'),
                     reputation=dict(recognized=True, opinion='positive', reputation_bonus=4)),
            ])
        drow = next(view for view in scene['illumination'] if view['viewerId'] == 'drow')
        human = next(view for view in scene['illumination'] if view['viewerId'] == 'human')
        self.assertEqual(drow['band'], 'bright')
        self.assertEqual(human['band'], 'bright')
        sound = scene['listening'][0]
        self.assertEqual(sound['dc'], 15)  # 12 − 4 + 2 + 5
        self.assertEqual(sound['listenerId'], 'human')
        pair = scene['pairings'][0]
        self.assertEqual(pair['sharedLanguages'], ['Common'])
        self.assertEqual(pair['attitudeShift']['dc'], 15)
        self.assertEqual(pair['reputation']['skillModifiers']['bluff'], 4)

    def test_darkness_and_darkvision_compose_per_viewer(self):
        scene = compose_scene(self.core, viewers=[
            dict(viewerId='dwarf', darkvisionFt=60, sources=[]),
            dict(viewerId='human', darkvisionFt=0, sources=[])])
        dwarf, human = scene['illumination']
        self.assertEqual(dwarf['band'], 'none')
        self.assertTrue(dwarf['darkvisionApplies'])  # 60 ft of reach covers her own square
        self.assertEqual(human['band'], 'none')
        self.assertEqual(human['darkvisionFt'], 0)  # the receipt carries the reach;
        # darkness beyond it is the caller's composition against target distances.

    def test_an_ill_formed_pair_refuses(self):
        with self.assertRaisesRegex(ValueError, 'two distinct actors'):
            compose_scene(self.core, pairs=[dict(actorIds=['hero', 'hero'])])
        with self.assertRaisesRegex(ValueError, 'Unknown light source'):
            compose_scene(self.core, viewers=[dict(viewerId='x', sources=[
                dict(sourceId='not-a-lantern', distanceFt=5)])])


if __name__ == '__main__':
    unittest.main()
