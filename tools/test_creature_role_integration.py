"""End-to-end coverage of overlapping roles and independent creature instances."""
import json
import unittest

from tools.animal_companions import acquire_animal_companion
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.level_history import replay_level_history
from tools.mounted_encounter import mount_or_dismount, move_mounted
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.rule_dialogues import resolve_driven_work


class CreatureRoleIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.scores = dict(str=14, dex=12, con=12, int=14, wis=14, cha=14)

    def test_ranger_companion_paladin_mount_familiar_and_draft_horse_coexist(self):
        core = self.core
        history = replay_level_history(core, ['ranger'] * 6 + ['wizard'] * 3 + ['paladin'] * 5)
        companion = acquire_animal_companion(core, history, {}, definition_id='horse-light', instance_id='companion')
        companion['activeLink']['bonusHitDieRolls'] = [4, 4]
        links = [dict(instanceId='steed', definitionId='horse-light', acquiredByClassId='paladin',
                      dmConfirmedSpecialMount=True, bonusHitDieRolls=[4, 4]),
                 dict(instanceId='puller', definitionId='horse-light', purchaseItemId='gear:horse-light'),
                 dict(instanceId='familiar', definitionId='hawk', acquisitionOptionId='hawk-familiar')]
        sheet = derive_sheet(core, history, 'human', self.scores, alignment_id='lg', master_max_hp=40,
                             companion_links=links, animal_companion_state=companion,
                             mount_link=dict(instanceId='steed', rider_weight_lb=140),
                             draft_links=[dict(instanceId='wagon', vehicleItemId='gear:wagon',
                                               pullerInstanceIds=['puller'], driverInstanceId='driver')])
        by_id = {entry['instanceId']: entry for entry in sheet['companions']}
        self.assertEqual(set(by_id), {'steed', 'companion', 'puller', 'familiar'})
        for instance in ('steed', 'companion', 'puller'):
            self.assertEqual(by_id[instance]['definitionId'], 'horse-light')
        self.assertEqual(by_id['steed']['role'], 'special-mount')
        self.assertEqual(by_id['steed']['training']['purposeId'], 'combat-riding')
        self.assertEqual(by_id['companion']['effectiveMasterLevel'], 3)
        self.assertIsNone(by_id['companion']['training']['purposeId'])
        for instance in ('steed', 'companion', 'puller'):
            self.assertIn('work', by_id[instance]['training']['learnedTrickIds'])
        self.assertNotIn('work', by_id['familiar']['training']['learnedTrickIds'])
        self.assertEqual(sheet['draftByInstanceId']['wagon']['workCommandsByInstanceId']['puller'],
                         dict(action='move', dc=10))
        self.assertEqual((by_id['puller']['maxHp'], by_id['puller']['training']['purposeId']), (19, 'riding'))
        self.assertEqual((by_id['familiar']['role'], by_id['familiar']['maxHp']), ('familiar', 20))
        self.assertEqual(sheet['mounted']['instanceId'], 'steed')
        self.assertEqual(set(sheet['draftByInstanceId']['wagon']['pullerCapacityLb']), {'puller'})
        self.assertEqual(sheet['draftByInstanceId']['wagon']['driverInstanceId'], 'driver')
        self.assertEqual(sheet['draftByInstanceId']['wagon']['drivenPullerInstanceIds'], ['puller'])
        wagon = sheet['draftByInstanceId']['wagon']
        self.assertEqual(wagon['workDialoguesByInstanceId']['puller']['check']['dc'], 10)
        driver_turn, _ = start_next_turn(new_encounter(['driver', 'puller']))
        for total, success in ((9, False), (10, True)):
            resolved, outcome = resolve_driven_work(driver_turn, wagon, 'puller', check_total=total)
            self.assertEqual(outcome['success'], success)
            self.assertEqual(resolved['actions']['move'], 0)
            self.assertEqual(driver_turn['actions']['move'], 1)

        encounter, _ = start_next_turn(new_encounter(['rider', 'steed', 'enemy']))
        encounter = mount_or_dismount(core, encounter, 'rider', sheet['mounted'], position_confirmed=True)
        encounter = move_mounted(encounter, 'rider', sheet['mounted'], distance_ft=30, path_confirmed=True)
        self.assertEqual(encounter['mountedByRiderId'], {'rider': 'steed'})
        self.assertEqual(set(encounter['mountMovementByInstanceId']), {'steed'})

    def test_purchased_horse_switches_between_riding_and_draft_without_second_sheet(self):
        core = self.core
        history = replay_level_history(core, ['fighter'])
        links = [dict(instanceId='horse', definitionId='horse-heavy', purchaseItemId='gear:horse-heavy')]
        riding = dict(instanceId='horse', rider_weight_lb=120)
        draft = [dict(instanceId='wagon', vehicleItemId='gear:wagon', pullerInstanceIds=['horse'])]
        args = (core, history, 'human', self.scores)
        ridden = derive_sheet(*args, companion_links=links, mount_link=riding)
        pulling = derive_sheet(*args, companion_links=links, draft_links=draft)
        self.assertEqual(ridden['companions'], pulling['companions'])
        self.assertEqual(ridden['mounted']['instanceId'], 'horse')
        self.assertIsNone(pulling['mounted'])
        self.assertTrue(pulling['draftByInstanceId']['wagon']['canPull'])
        self.assertEqual(pulling['draftByInstanceId']['wagon']['drivenPullerInstanceIds'], [])
        with self.assertRaisesRegex(ValueError, 'puller cannot also be a driver'):
            derive_sheet(*args, companion_links=links,
                         draft_links=[dict(draft[0], driverInstanceId='horse')])
        combined = derive_sheet(*args, companion_links=links, mount_link=riding, draft_links=draft)
        self.assertEqual(combined['draftByInstanceId']['wagon']['pullerCapacityLb']['horse'], 2880)
        self.assertEqual(combined['mounted']['status'], 'ready')
        encounter, _ = start_next_turn(new_encounter(['rider', 'horse']))
        encounter = mount_or_dismount(core, encounter, 'rider', combined['mounted'], position_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'combat ridden while pulling'):
            move_mounted(encounter, 'rider', combined['mounted'], distance_ft=5, path_confirmed=True)
        moved = move_mounted(encounter, 'rider', combined['mounted'], distance_ft=5,
                            in_combat=False, path_confirmed=True)
        self.assertEqual(moved['mountedByRiderId']['rider'], 'horse')

        packed = [dict(draft[0], carried_weight_lb_by_instance={'horse': 100},
                       pack_saddle_by_instance={'horse': 'gear:saddle-pack'})]
        sheet = derive_sheet(*args, companion_links=links, mount_link=riding, draft_links=packed)
        self.assertEqual(sheet['mounted']['status'], 'blocked')
        pack_weight = core['inventory']['itemsById']['gear:saddle-pack']['weightLb']
        self.assertEqual(sheet['draftByInstanceId']['wagon']['pullerCapacityLb']['horse'], 3000 - 100 - pack_weight)
        self.assertTrue(sheet['draftByInstanceId']['wagon']['canPull'])
        direct = derive_sheet(*args, companion_links=links,
                              mount_link=dict(riding, saddle=dict(itemId='gear:saddle-pack', sizeId='large')))
        self.assertEqual(direct['mounted']['status'], 'blocked')

    def test_shared_familiar_option_does_not_make_a_second_companion_or_mount_permission(self):
        core = self.core
        history = replay_level_history(core, ['ranger'] * 4 + ['wizard'] * 3)
        state = acquire_animal_companion(core, history, {}, definition_id='hawk', instance_id='companion')
        links = [dict(instanceId='familiar', definitionId='hawk', acquisitionOptionId='hawk-familiar')]
        sheet = derive_sheet(core, history, 'human', self.scores, master_max_hp=30, companion_links=links,
                             animal_companion_state=state,
                             mount_link=dict(instanceId='familiar', rider_weight_lb=120, suitability='suitable'))
        self.assertEqual({entry['role'] for entry in sheet['companions']}, {'familiar', 'animal-companion'})
        self.assertTrue(all(entry['definitionId'] == 'hawk' for entry in sheet['companions']))
        self.assertEqual(sheet['mounted']['status'], 'blocked')
        self.assertIn('Mount must be larger than its rider', sheet['mounted']['blockedReasons'])
