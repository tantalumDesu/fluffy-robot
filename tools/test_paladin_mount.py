import json
import unittest

from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.paladin_mount import mount_service, transition_mount, update_mount_gear


class PaladinMountTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.history = replay_level_history(cls.core, ['paladin'] * 5)
        cls.link = dict(instanceId='steed', definitionId='warhorse-heavy', acquiredByClassId='paladin', bonusHitDieRolls=[4, 4])
        cls.scores = dict(str=14, dex=12, con=12, int=10, wis=14, cha=14)

    def change(self, state, event, time=0, day=1, **kwargs):
        return transition_mount(self.core, self.history, state, event, game_seconds=time, day_id=day, **kwargs)

    def test_call_dismiss_and_recall_preserve_gear_but_not_damage(self):
        encounter, _ = start_next_turn(new_encounter(['paladin']))
        state, spent, _ = self.change({}, 'call', mount_link=self.link, adjacent_confirmed=True,
                                      encounter=encounter, actor_id='paladin')
        self.assertEqual((spent['actions']['move'], spent['actions']['standard']), (0, 0))
        self.assertEqual(state['expiresAtSeconds'], 36000)
        gear = [dict(instanceId='saddle', itemId='gear:saddle-pack')]
        state = update_mount_gear(self.core, self.history, state, gear, game_seconds=0, day_id=1)
        state.update(hpDamage=3, conditionIds=['sickened'])
        spent['mountedByRiderId']['paladin'] = 'steed'
        absent, battle, outcome = self.change(state, 'dismiss', encounter=spent, actor_id='paladin')
        self.assertEqual(outcome['detachedRiderIds'], ['paladin'])
        self.assertEqual(battle['mountedByRiderId'], {})
        self.assertEqual((absent['hpDamage'], absent['conditionIds']), (0, []))
        with self.assertRaisesRegex(ValueError, 'not accessible'):
            update_mount_gear(self.core, self.history, absent, [], game_seconds=0, day_id=1)
        with self.assertRaisesRegex(ValueError, 'daily-use-spent'):
            self.change(absent, 'call', adjacent_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'special mount is absent'):
            derive_sheet(self.core, self.history, 'human', self.scores, paladin_mount_state=absent,
                         day_id=1, mount_link=dict(instanceId='steed', rider_weight_lb=120))
        recalled, _, _ = self.change(absent, 'call', time=86400, day=2, adjacent_confirmed=True)
        sheet = derive_sheet(self.core, self.history, 'human', self.scores, paladin_mount_state=recalled,
                             game_seconds=86400, day_id=2)
        self.assertEqual(sheet['companions'][0]['instanceId'], 'steed')
        self.assertEqual(sheet['companions'][0]['gear'], gear)
        self.assertIsNotNone(sheet['companions'][0]['maxHp'])
        self.assertEqual(sheet['companions'][0]['currentHp'], sheet['companions'][0]['maxHp'])

    def test_expiry_conduct_and_death_have_distinct_outcomes(self):
        state, _, _ = self.change({}, 'call', mount_link=self.link, adjacent_confirmed=True)
        state['gear'] = [dict(instanceId='saddle', itemId='gear:saddle-pack')]
        expired, _, expiry = self.change(state, 'sync', time=36000)
        self.assertTrue(expiry['draftReleaseRequired'])
        self.assertEqual(expired['gear'], state['gear'])
        fallen, _, _ = self.change(state, 'sync', fallen=True)
        with self.assertRaisesRegex(ValueError, 'fallen-paladin'):
            self.change(fallen, 'call', day=2, fallen=True, adjacent_confirmed=True)
        dead, _, death = self.change(state, 'death')
        self.assertEqual(death['droppedGear'], state['gear'])
        self.assertNotIn('mountLink', dead)
        with self.assertRaisesRegex(ValueError, 'mount-death-lockout'):
            self.change(dead, 'call', day=2, mount_link=self.link, adjacent_confirmed=True)
        sheet = derive_sheet(self.core, self.history, 'human', self.scores, paladin_mount_state=dead)
        self.assertEqual(sheet['paladinMountService']['deathPenalty'], -1)
        next_level = replay_level_history(self.core, ['paladin'] * 6)
        self.assertNotIn('mount-death-lockout', mount_service(self.core, next_level, dead,
                         game_seconds=86400, day_id=2)['callBlockerIds'])
