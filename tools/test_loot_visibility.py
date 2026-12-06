import json
import unittest

from tools.item_custody import equip_item, new_inventory, transfer_item
from tools.item_purchase import quote_purchase
from tools.loot_visibility import grant_cursed_loot, player_inventory, reveal_loot
from tools.core_cache import load_core
from tools.organize_core import PATH


class LootVisibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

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
                # A masquerade the prose names presents as that item; the rest stay concealed.
                masquerade = core['inventory']['itemsById'][definition['itemId']].get('curseProfile', {}).get('masqueradeAs')
                apparent = masquerade if isinstance(masquerade, str) else 'Unidentified item'
                self.assertEqual(player_inventory(core, state, 'hero'), [dict(instanceId=instance,
                                 name=apparent, custody='carried', equipped=False)])

    def test_reveal_to_one_observer_leaves_others_concealed(self):
        core = self.core
        state, key = grant_cursed_loot(core, new_inventory(), 'cloak-of-poisonousness',
                                       {'kind': 'carrier', 'actorId': 'hero'}, owner_id='hero')
        state = equip_item(core, state, 'hero', key, slotId='shoulders')
        revealed = reveal_loot(state, key, confirmed=True, observers=['hero'])
        self.assertEqual(player_inventory(core, revealed, 'hero')[0]['itemId'],
                         'magic:cursed:cloak-of-poisonousness')
        # Another observer who receives the item still sees the apparent name.
        handed = transfer_item(core, revealed, key, 'ally',
                               {'kind': 'carrier', 'actorId': 'ally'}, access_confirmed=True)
        row = player_inventory(core, handed, 'ally')[0]
        self.assertEqual(row['name'], 'Unidentified item')
        self.assertNotIn('itemId', row)
        # Observers accumulate: knowledge is not unlearned.
        wider = reveal_loot(revealed, key, confirmed=True, observers=['ally'])
        presentation = wider['itemsByInstanceId'][key]['lootPresentation']
        self.assertEqual(presentation['revealedTo'], ['ally', 'hero'])
        self.assertFalse(presentation['revealed'])
        # A public reveal supersedes the observer list.
        public = reveal_loot(wider, key, confirmed=True)
        self.assertTrue(public['itemsByInstanceId'][key]['lootPresentation']['revealed'])
        self.assertEqual(public['itemsByInstanceId'][key]['lootPresentation']['revealedTo'], [])
        with self.assertRaisesRegex(ValueError, 'non-empty list of observers'):
            reveal_loot(state, key, confirmed=True, observers=[])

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
