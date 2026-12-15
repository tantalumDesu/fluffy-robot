import json
import unittest

from tools.derived_stats import derive_sheet
from tools.item_custody import (preview_leave_behind, request_leave_behind, leave_behind_requests, store_item, adjust_purse, purse_for, quote_sale, sell_items, add_item, buy_items, drop_item, equip_item, inventory_for, leave_behind,
                                move_item, new_inventory, replace_item_definition, transfer_item,
                                transition_mount_inventory, vehicle_cargo_weight_lb)
from tools.vehicle_load import evaluate_vehicle_load
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class CustodyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_instance_weight_override_contributes_to_encumbrance(self):
        inventory, instance_id = add_item(
            self.core, new_inventory(), 'weapon:dagger',
            dict(kind='carrier', actorId='hero'), owner_id='hero', weight_lb=3.5)
        self.assertEqual(inventory_for(self.core, inventory, 'hero')['carriedWeightLb'], 3.5)
        self.assertEqual(inventory['itemsByInstanceId'][instance_id]['weightLbOverride'], 3.5)
        with self.assertRaisesRegex(ValueError, 'Weight override'):
            add_item(self.core, inventory, 'weapon:dagger',
                     dict(kind='carrier', actorId='hero'), weight_lb=-1)

    def test_purchase_equip_drop_recover_transfer_and_leave(self):
        core = self.core
        original = new_inventory(balances_cp={'A7': 500})
        state, receipt = buy_items(core, original, 'A7', {'weapon:dagger': 1},
                                   initial_generation=True, character_level=1)
        sword, = receipt['instanceIds']
        self.assertTrue(sword.startswith('A7-'))
        self.assertEqual(state['balancesCp']['A7'], 300)
        self.assertEqual(original['balancesCp']['A7'], 500)
        state = equip_item(core, state, 'A7', sword, hand='primary', held=True)
        state = drop_item(core, state, sword, 'road', access_confirmed=True)
        view = inventory_for(core, state, 'A7')
        self.assertEqual(view['droppedInstanceIds'], [sword])
        self.assertEqual(view['carriedWeightLb'], 0)
        self.assertEqual(view['equipment'], [])
        state = transfer_item(core, state, sword, 'B3', dict(kind='carrier', actorId='B3'), access_confirmed=True)
        state = replace_item_definition(core, state, sword, 'weapon:club', access_confirmed=True)
        self.assertEqual(state['itemsByInstanceId'][sword]['originalOwnerId'], 'A7')
        self.assertEqual(state['itemsByInstanceId'][sword]['currentOwnerId'], 'B3')
        self.assertEqual(state['itemsByInstanceId'][sword]['itemId'], 'weapon:club')
        dropped = drop_item(core, state, sword, 'road', access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'confirms'):
            leave_behind(dropped, sword)
        proposed = request_leave_behind(dropped, sword)
        self.assertIn(sword, proposed['itemsByInstanceId'])
        self.assertEqual(leave_behind_requests(proposed), [sword])
        self.assertNotIn(sword, leave_behind(proposed, sword)['itemsByInstanceId'])
        moved = move_item(core, proposed, sword, dict(kind='carrier', actorId='B3'),
                          access_confirmed=True)
        self.assertEqual(leave_behind_requests(moved), [])
        self.assertIn('weapon:club', core['inventory']['itemsById'])

    def test_unknown_instances_and_attribution_shapes_fail_closed(self):
        core = self.core
        state = new_inventory()
        for operation in (lambda s: move_item(core, s, 'ghost', dict(kind='world'),
                                              access_confirmed=True),
                          lambda s: leave_behind(s, 'ghost'),
                          lambda s: request_leave_behind(s, 'ghost'),
                          lambda s: preview_leave_behind(core, s, 'ghost'),
                          lambda s: replace_item_definition(core, s, 'ghost', 'weapon:club',
                                                            access_confirmed=True),
                          lambda s: equip_item(core, s, 'hero', 'ghost', hand='primary'),
                          lambda s: quote_sale(core, s, 'hero', ['ghost'])):
            with self.assertRaisesRegex(ValueError, 'Unknown item instance'):
                operation(state)
        inventory, key = add_item(core, state, 'weapon:dagger',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        for destination in (dict(kind='world', droppedByActorId='hero'),
                            dict(kind='world', dropped=True, droppedByActorId=''),
                            dict(kind='world', stored=True, droppedByActorId='hero')):
            with self.assertRaisesRegex(ValueError, 'attribution'):
                move_item(core, inventory, key, destination, access_confirmed=True)
        # dropping a stored item keeps who set it aside
        stored = store_item(core, inventory, key, 'camp', access_confirmed=True)
        self.assertEqual(stored['itemsByInstanceId'][key]['location'],
                         dict(kind='world', stored=True, locationId='camp',
                              storedByActorId='hero'))
        dropped = drop_item(core, stored, key, 'camp', access_confirmed=True)
        self.assertEqual(dropped['itemsByInstanceId'][key]['location'],
                         dict(kind='world', dropped=True, locationId='camp',
                              droppedByActorId='hero'))

    def test_leave_behind_refuses_contents_added_after_the_request(self):
        core = self.core
        inventory, bag = add_item(core, new_inventory(), 'gear:chest-empty',
                                  dict(kind='world', locationId='camp', dropped=True),
                                  owner_id='hero')
        inventory, dagger = add_item(core, inventory, 'weapon:dagger',
                                     dict(kind='container', containerInstanceId=bag),
                                     owner_id='hero')
        proposed = request_leave_behind(inventory, bag, confirm_contents=True)
        inventory, club = add_item(core, proposed, 'weapon:club',
                                   dict(kind='container', containerInstanceId=bag),
                                   owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'Contents changed since the request'):
            leave_behind(inventory, bag, confirm_contents=True)
        # re-proposing over the grown contents restores the path
        reissued = request_leave_behind(inventory, bag, confirm_contents=True)
        self.assertEqual(leave_behind(reissued, bag, confirm_contents=True)['itemsByInstanceId'], {})
        # contents taken out shrink the set below the proposal: nothing extra is lost
        inventory, bag = add_item(core, new_inventory(), 'gear:chest-empty',
                                  dict(kind='world', locationId='camp', dropped=True),
                                  owner_id='hero')
        inventory, dagger = add_item(core, inventory, 'weapon:dagger',
                                     dict(kind='container', containerInstanceId=bag),
                                     owner_id='hero')
        proposed = request_leave_behind(inventory, bag, confirm_contents=True)
        shrunk = move_item(core, proposed, dagger, dict(kind='carrier', actorId='hero'),
                           access_confirmed=True)
        self.assertEqual(set(leave_behind(shrunk, bag, confirm_contents=True)['itemsByInstanceId']),
                         {dagger})

    def test_nested_load_mount_dismissal_recall_and_death(self):
        core = self.core
        history = replay_level_history(core, ['paladin'] * 5)
        scores = dict(str=14, dex=12, con=12, int=10, wis=14, cha=14)
        inventory, bag = add_item(core, new_inventory(), 'gear:chest-empty',
                                  dict(kind='carrier', actorId='paladin'), owner_id='paladin')
        inventory, contents = add_item(core, inventory, 'gear:backpack-empty',
                                       dict(kind='container', containerInstanceId=bag), owner_id='paladin')
        with self.assertRaisesRegex(ValueError, 'cycle'):
            move_item(core, inventory, bag, dict(kind='container', containerInstanceId=contents), access_confirmed=True)
        load = inventory_for(core, inventory, 'paladin')['carriedWeightLb']
        self.assertGreater(load, 0)
        inventory = move_item(core, inventory, bag, dict(kind='carrier', actorId='mule'), access_confirmed=True)
        self.assertEqual(inventory_for(core, inventory, 'mule')['carriedWeightLb'], load)
        link = dict(instanceId='steed', definitionId='warhorse-heavy', acquiredByClassId='paladin')
        change = lambda m, i, e, **kw: transition_mount_inventory(core, history, m, i, e, **kw)
        mount, inventory, _, _ = change({}, inventory, 'call', mount_link=link, adjacent_confirmed=True,
                                        game_seconds=0, day_id=1)
        inventory = move_item(core, inventory, bag, dict(kind='carrier', actorId='steed'), access_confirmed=True)
        mount, inventory, _, _ = change(mount, inventory, 'dismiss', game_seconds=0, day_id=1)
        self.assertFalse(inventory_for(core, inventory, 'steed')['carrierAvailable'])
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            drop_item(core, inventory, contents, 'road', access_confirmed=True)
        mount, inventory, _, _ = change(mount, inventory, 'call', adjacent_confirmed=True, game_seconds=86400, day_id=2)
        sheet = derive_sheet(core, history, 'human', scores, inventory_state=inventory, actor_id='paladin',
                             paladin_mount_state=mount, game_seconds=86400, day_id=2)
        self.assertEqual(sheet['companions'][0]['inventory']['carriedWeightLb'], load)
        _, dropped, _, outcome = change(mount, inventory, 'death', game_seconds=86400, day_id=2)
        self.assertNotIn('locationId', dropped['itemsByInstanceId'][bag]['location'])
        self.assertEqual(outcome['droppedInstanceIds'], [bag])
        self.assertEqual(inventory_for(core, dropped, 'paladin')['droppedInstanceIds'], [bag, contents])
        with self.assertRaisesRegex(ValueError, 'contents'):
            request_leave_behind(dropped, bag)
        proposed = request_leave_behind(dropped, bag, confirm_contents=True)
        with self.assertRaisesRegex(ValueError, 'contents'):
            leave_behind(proposed, bag)
        self.assertEqual(leave_behind(proposed, bag, confirm_contents=True)['itemsByInstanceId'], {})

    def test_sale_credits_the_same_purse_purchases_use_and_preserves_the_item(self):
        core = self.core
        original = adjust_purse(core, new_inventory(), 'seller', 1234)
        bought, receipt = buy_items(core, original, 'seller', {'weapon:dagger': 1})
        item, = receipt['instanceIds']
        equipped = equip_item(core, bought, 'seller', item, hand='primary', held=True)
        self.assertEqual(quote_sale(core, equipped, 'seller', [item])['totalCp'], 100)
        sold, _ = sell_items(core, equipped, 'seller', 'merchant', [item], sale_confirmed=True)
        self.assertEqual(purse_for(core, sold, 'seller'),
                         dict(balanceCp=1134, denominations=dict(pp=1, gp=1, sp=3, cp=4)))
        self.assertEqual(inventory_for(core, sold, 'seller')['equipment'], [])
        self.assertEqual(sold['itemsByInstanceId'][item]['currentOwnerId'], 'merchant')
        self.assertEqual(sold['itemsByInstanceId'][item]['originalOwnerId'], 'seller')
        self.assertEqual(purse_for(core, equipped, 'seller')['balanceCp'], 1034)
        with self.assertRaisesRegex(ValueError, 'current owner'):
            sell_items(core, sold, 'seller', 'merchant', [item], sale_confirmed=True)

    def test_every_pulled_vehicle_can_be_bought_and_sold_at_its_world_location(self):
        core = self.core
        vehicles = {item_id: 1 for item_id, item in core['inventory']['itemsById'].items()
                    if 'pulledVehicle' in item}
        self.assertEqual(len(vehicles), 14)
        for item_id in vehicles:
            with self.subTest(item_id=item_id):
                original = new_inventory(balances_cp={'buyer': 2_000_000})
                bought, receipt = buy_items(core, original, 'buyer', {item_id: 1})
                instance_id, = receipt['instanceIds']
                item = bought['itemsByInstanceId'][instance_id]
                self.assertEqual(item['location']['kind'], 'world')
                self.assertNotIn('locationId', item['location'])
                self.assertEqual(item['location']['kind'], 'world')
                self.assertEqual(quote_sale(core, bought, 'buyer', [instance_id])['totalCp'],
                                 receipt['totalCp'] // 2)
                sold, sale = sell_items(core, bought, 'buyer', 'merchant', [instance_id],
                                        sale_confirmed=True)
                self.assertEqual(sale['totalCp'], receipt['totalCp'] // 2)
                self.assertEqual(sold['itemsByInstanceId'][instance_id]['currentOwnerId'], 'merchant')
                self.assertEqual(sold['itemsByInstanceId'][instance_id]['location'], item['location'])
                self.assertEqual(original['balancesCp']['buyer'], 2_000_000)

    def test_dropped_gear_has_to_be_recovered_before_sale(self):
        core = self.core
        inventory, key = add_item(core, new_inventory(), 'weapon:dagger',
                                  dict(kind='carrier', actorId='seller'), owner_id='seller')
        dropped = drop_item(core, inventory, key, 'road', access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'Retrieve'):
            quote_sale(core, dropped, 'seller', [key])

    def test_tracked_world_containers_can_receive_and_release_gear(self):
        core = self.core
        carrier = dict(kind='carrier', actorId='hero')
        start = new_inventory(balances_cp={'hero': 1234})
        for place, sheet_key in ((store_item, 'storedInstanceIds'), (drop_item, 'droppedInstanceIds')):
            with self.subTest(place=place.__name__):
                ledger, pack = add_item(core, start, 'gear:backpack-empty', carrier, owner_id='hero')
                ledger, chest = add_item(core, ledger, 'gear:chest-empty', carrier, owner_id='hero')
                ledger, dagger = add_item(core, ledger, 'weapon:dagger',
                                         dict(kind='container', containerInstanceId=pack), owner_id='hero')
                ledger = place(core, ledger, chest, 'camp', access_confirmed=True)
                target = dict(kind='container', containerInstanceId=chest)
                with self.assertRaisesRegex(ValueError, 'Confirm access'):
                    move_item(core, ledger, dagger, target)
                cached = move_item(core, ledger, dagger, target, access_confirmed=True)
                view = inventory_for(core, cached, 'hero')
                self.assertEqual(view['carriedInstanceIds'], [pack])
                self.assertEqual(view[sheet_key], [chest, dagger])
                self.assertEqual(view['purse']['balanceCp'], 1234)
                self.assertEqual(cached['itemsByInstanceId'][dagger]['currentOwnerId'], 'hero')
                recovered = move_item(core, cached, dagger, carrier, access_confirmed=True)
                self.assertIn(dagger, inventory_for(core, recovered, 'hero')['carriedInstanceIds'])
                preview = preview_leave_behind(core, cached, chest)
                self.assertTrue(preview['requiresContentsConfirmation'])
                self.assertEqual([item['instanceId'] for item in preview['items']], [chest, dagger])
                with self.assertRaisesRegex(ValueError, 'Confirm leaving'):
                    request_leave_behind(cached, chest)
                proposed = request_leave_behind(cached, chest, confirm_contents=True)
                abandoned = leave_behind(proposed, chest, confirm_contents=True)
                self.assertEqual(set(abandoned['itemsByInstanceId']), {pack})
                with self.assertRaisesRegex(ValueError, 'not a recognized container'):
                    move_item(core, abandoned, pack, target, access_confirmed=True)

    def test_stated_container_content_limits_are_enforced(self):
        core = self.core
        inventory, chest = add_item(core, new_inventory(), 'gear:chest-empty',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, lab = add_item(core, inventory, 'gear:alchemist-s-lab',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, mail = add_item(core, inventory, 'armor:chainmail',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        # 40 lb of contents against the chest's stated 100 lb limit
        inventory = move_item(core, inventory, lab, dict(kind='container', containerInstanceId=chest),
                              access_confirmed=True)
        inventory = move_item(core, inventory, mail, dict(kind='container', containerInstanceId=chest),
                              access_confirmed=True)
        # nested containers count with their own weight: the 2 lb pack rides along
        inventory, pack = add_item(core, inventory, 'gear:backpack-empty',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory = move_item(core, inventory, pack, dict(kind='container', containerInstanceId=chest),
                              access_confirmed=True)
        inventory, overload = add_item(core, inventory, 'gear:alchemist-s-lab',
                                       dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'content limit'):
            move_item(core, inventory, overload, dict(kind='container', containerInstanceId=chest),
                      access_confirmed=True)
        self.assertEqual(inventory_for(core, inventory, 'hero')['carriedWeightLb'],
                         25 + 40 + 40 + 2 + 40)

    def test_saddlebags_hold_only_a_recorded_mount_light_load(self):
        core = self.core
        inventory, bags = add_item(core, new_inventory(), 'gear:saddlebags',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, lab = add_item(core, inventory, 'gear:alchemist-s-lab',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'mount'):
            move_item(core, inventory, lab, dict(kind='container', containerInstanceId=bags),
                      access_confirmed=True)
        inventory, steed = add_item(core, inventory, 'gear:warhorse-heavy',
                                    dict(kind='world', locationId='yard'), owner_id='hero')
        inventory['mountCreatureIdByInstanceId'][steed] = 'warhorse-heavy'
        inventory = move_item(core, inventory, bags, dict(kind='carrier', actorId=steed),
                              access_confirmed=True)
        inventory = move_item(core, inventory, lab, dict(kind='container', containerInstanceId=bags),
                              access_confirmed=True)
        self.assertEqual(inventory_for(core, inventory, steed)['carriedWeightLb'], 8 + 40)
        # the heavy warhorse's light load is 300 lb: six 40 lb items fit (280), the seventh exceeds it
        for _ in range(6):
            inventory, mail = add_item(core, inventory, 'armor:chainmail',
                                       dict(kind='carrier', actorId=steed), owner_id='hero')
            inventory = move_item(core, inventory, mail, dict(kind='container', containerInstanceId=bags),
                                  access_confirmed=True)
        self.assertEqual(inventory_for(core, inventory, steed)['carriedWeightLb'], 8 + 280)
        inventory, mail = add_item(core, inventory, 'armor:chainmail',
                                   dict(kind='carrier', actorId=steed), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'content limit'):
            move_item(core, inventory, mail, dict(kind='container', containerInstanceId=bags),
                      access_confirmed=True)

    def test_container_wear_slots_are_distinct_from_body_slots(self):
        core = self.core
        inventory, pack = add_item(core, new_inventory(), 'gear:backpack-empty',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, pouch = add_item(core, inventory, 'gear:pouch-belt-empty',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, chest = add_item(core, inventory, 'gear:chest-empty',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory = equip_item(core, inventory, 'hero', pack, slotId='back')
        inventory = equip_item(core, inventory, 'hero', pouch, slotId='belt')
        with self.assertRaisesRegex(ValueError, 'no wear slot'):
            equip_item(core, inventory, 'hero', chest, slotId='back')
        with self.assertRaisesRegex(ValueError, 'no wear slot'):
            equip_item(core, inventory, 'hero', chest, slotId='hands')
        inventory, spare_pack = add_item(core, inventory, 'gear:backpack-empty',
                                         dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'already occupied'):
            equip_item(core, inventory, 'hero', spare_pack, slotId='back')
        with self.assertRaisesRegex(ValueError, 'eligible'):
            equip_item(core, inventory, 'hero', spare_pack, slotId='belt')
        # containers stay usable while worn
        inventory, lab = add_item(core, inventory, 'gear:alchemist-s-lab',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory = move_item(core, inventory, lab, dict(kind='container', containerInstanceId=pack),
                              access_confirmed=True)
        # pack 2 + pouch 0.5 + chest 25 + spare pack 2 + lab 40, the lab counted once inside the pack
        self.assertEqual(inventory_for(core, inventory, 'hero')['carriedWeightLb'], 69.5)

    def test_saddlebags_wear_only_on_a_recorded_mount_saddle(self):
        core = self.core
        inventory, bags = add_item(core, new_inventory(), 'gear:saddlebags',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'mount'):
            equip_item(core, inventory, 'hero', bags, slotId='saddle')
        inventory, steed = add_item(core, inventory, 'gear:warhorse-heavy',
                                    dict(kind='world', locationId='yard'), owner_id='hero')
        inventory['mountCreatureIdByInstanceId'][steed] = 'warhorse-heavy'
        inventory = move_item(core, inventory, bags, dict(kind='carrier', actorId=steed),
                              access_confirmed=True)
        inventory = equip_item(core, inventory, steed, bags, slotId='saddle')
        self.assertEqual(inventory_for(core, inventory, steed)['equipment'][0]['slotId'], 'saddle')

    def test_vehicles_are_world_containers_with_cargo_for_the_pull(self):
        core = self.core
        inventory, wagon = add_item(core, new_inventory(), 'gear:wagon',
                                    dict(kind='world', locationId='yard'), owner_id='hero')
        inventory, chest = add_item(core, inventory, 'gear:chest-empty',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, lab = add_item(core, inventory, 'gear:alchemist-s-lab',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory = move_item(core, inventory, chest, dict(kind='container', containerInstanceId=wagon),
                              access_confirmed=True)
        inventory = move_item(core, inventory, lab, dict(kind='container', containerInstanceId=chest),
                              access_confirmed=True)
        # the chest rides in the wagon with its contents, and the wagon carries it all
        self.assertEqual(vehicle_cargo_weight_lb(core, inventory, wagon), 25 + 40)
        with self.assertRaisesRegex(ValueError, 'world location'):
            move_item(core, inventory, wagon, dict(kind='container', containerInstanceId=chest),
                      access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'world location'):
            move_item(core, inventory, wagon, dict(kind='carrier', actorId='hero'), access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'world location'):
            add_item(core, inventory, 'gear:cart', dict(kind='container', containerInstanceId=wagon),
                     owner_id='hero')
        pull = evaluate_vehicle_load(core, 'gear:wagon', {'mule': 'mule'},
                                     cargo_weight_lb=vehicle_cargo_weight_lb(core, inventory, wagon))
        self.assertTrue(pull['canPull'])
        self.assertEqual(pull['totalWeightLb'], 400 + 65)
        # the nested chest's own stated limit still governs what it can hold
        inventory, mail = add_item(core, inventory, 'armor:chainmail',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory = move_item(core, inventory, mail, dict(kind='container', containerInstanceId=chest),
                              access_confirmed=True)
        inventory, mail = add_item(core, inventory, 'armor:chainmail',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'content limit'):
            move_item(core, inventory, mail, dict(kind='container', containerInstanceId=chest),
                      access_confirmed=True)
