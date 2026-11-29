import json
import unittest

from tools.item_custody import equip_item, new_inventory, transfer_item
from tools.item_purchase import quote_purchase
from tools.loot_visibility import grant_cursed_loot, player_inventory, reveal_loot
from tools.organize_core import PATH


class LootVisibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_all_specific_curses_can_be_looted_not_bought(self):
        core = self.core
        seed = new_inventory(balances_cp={'hero': 10000})
        for key, definition in core['inventory']['specificCursedItemsById'].items():
            with self.subTest(cursed_id=key):
                state, instance = grant_cursed_loot(core, seed, key, {'kind': 'carrier', 'actorId': 'hero'}, owner_id='hero')
                self.assertEqual(state['itemsByInstanceId'][instance]['itemId'], definition['itemId'])
                with self.assertRaisesRegex(ValueError, 'no listed purchase price'):
                    quote_purchase(core, {definition['itemId']: 1}, funds_cp=10000)
                self.assertEqual(state['balancesCp']['hero'], 10000)
                self.assertEqual(player_inventory(core, state, 'hero'), [dict(instanceId=instance,
                                 name='Unidentified item', custody='carried', equipped=False)])

    def test_mask_survives_equip_transfer_and_reload_until_confirmed(self):
        core = self.core
        state, key = grant_cursed_loot(core, new_inventory(), 'cloak-of-poisonousness',
                                       {'kind': 'carrier', 'actorId': 'hero'}, owner_id='hero', apparent_name='Wool cloak')
        state = equip_item(core, state, 'hero', key, slotId='shoulders')
        self.assertEqual(player_inventory(core, state, 'hero'), [dict(instanceId=key, name='Wool cloak', custody='carried', equipped=True)])
        state = transfer_item(core, state, key, 'ally', {'kind': 'carrier', 'actorId': 'ally'}, access_confirmed=True)
        state = json.loads(json.dumps(state))
        self.assertEqual(player_inventory(core, state, 'ally')[0]['name'], 'Wool cloak')
        self.assertNotIn('itemId', player_inventory(core, state, 'ally')[0])
        with self.assertRaises(ValueError):
            reveal_loot(state, key)
        view = player_inventory(core, reveal_loot(state, key, confirmed=True), 'ally')[0]
        self.assertEqual(view['itemId'], 'magic:cursed:cloak-of-poisonousness')
