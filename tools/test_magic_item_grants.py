import json
import unittest

from tools.item_custody import buy_items, equip_item, new_inventory
from tools.magic_item_grants import register_magic_item
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()

CARRIER = dict(kind='carrier', actorId='dm-owner')


class ComposedSelectionGrantTest(unittest.TestCase):
    def test_composed_selection_routes_to_validated_loot_registration(self):
        state = new_inventory(balances_cp={'smith': 1000})
        state, key = register_magic_item(CORE, state, CARRIER, owner_id='dm-owner',
                                         base_item_id='weapon:longsword',
                                         effect_ids=['weapon-enhancement-1'],
                                         base_facts={'masterwork': True, 'steelWeapon': True})
        instance = state['itemsByInstanceId'][key]
        definition_id = instance['itemId']
        self.assertTrue(definition_id.startswith('custom:'))
        self.assertIn(definition_id, state['composedItemsById'])
        self.assertEqual(state['composedItemsById'][definition_id]['baseItemId'], 'weapon:longsword')
        self.assertEqual(state['composedItemsById'][definition_id]['marketPriceCp'], 231500)
        self.assertEqual(state['balancesCp'], {'smith': 1000})

    def test_ineligible_selections_are_refused(self):
        state = new_inventory()
        with self.assertRaises(ValueError):
            register_magic_item(CORE, state, CARRIER, base_item_id='weapon:longsword',
                                effect_ids=['weapon-dancing'],
                                base_facts={'masterwork': True, 'steelWeapon': True})


class CatalogGrantTest(unittest.TestCase):
    def test_named_rings_and_wondrous_items_grant_at_any_location(self):
        state = new_inventory()
        state, ring = register_magic_item(CORE, state, CARRIER, item_id='magic:ring-climbing',
                                          owner_id='dm-owner')
        self.assertEqual(state['itemsByInstanceId'][ring]['currentOwnerId'], 'dm-owner')
        state, rug = register_magic_item(CORE, state, dict(kind='world', locationId='dungeon'),
                                         item_id='magic:wondrous:carpet-of-flying-5-ft-by-5-ft')
        self.assertIsNone(state['itemsByInstanceId'][rug]['currentOwnerId'])
        self.assertEqual(state['balancesCp'], {})

    def test_mundane_and_unknown_items_are_refused(self):
        state = new_inventory()
        with self.assertRaisesRegex(ValueError, 'not a magic item'):
            register_magic_item(CORE, state, CARRIER, item_id='weapon:longsword')
        with self.assertRaisesRegex(ValueError, 'Unknown catalogue item'):
            register_magic_item(CORE, state, CARRIER, item_id='magic:no-such-thing')

    def test_cursed_loot_keeps_its_concealment_registrar(self):
        state = new_inventory()
        with self.assertRaisesRegex(ValueError, 'grant_cursed_loot'):
            register_magic_item(CORE, state, CARRIER, item_id='magic:cursed:ring-of-clumsiness')

    def test_wands_require_explicit_charges(self):
        state = new_inventory()
        with self.assertRaisesRegex(ValueError, 'found charges are never assumed'):
            register_magic_item(CORE, state, CARRIER, item_id='magic:wand-light')
        state, wand = register_magic_item(CORE, state, CARRIER, item_id='magic:wand-light',
                                          owner_id='dm-owner', charges=17)
        self.assertEqual(state['itemsByInstanceId'][wand]['state']['remainingCharges'], 17)
        self.assertEqual(state['itemsByInstanceId'][wand]['state']['spellLevel'], 0)
        with self.assertRaisesRegex(ValueError, 'Invalid remaining charge count'):
            register_magic_item(CORE, state, CARRIER, item_id='magic:wand-light', charges=51)

    def test_staffs_accept_whole_definitions_and_reject_per_power_values(self):
        state = new_inventory()
        state, staff = register_magic_item(CORE, state, dict(kind='world', locationId='trove'),
                                           item_id='magic:staff-charming', charges=10)
        self.assertEqual(state['itemsByInstanceId'][staff]['state']['remainingCharges'], 10)
        self.assertIsNone(state['itemsByInstanceId'][staff]['currentOwnerId'])

    def test_doses_and_inscriptions_require_a_caster_level(self):
        state = new_inventory()
        with self.assertRaisesRegex(ValueError, 'caster level'):
            register_magic_item(CORE, state, CARRIER, item_id='magic:potions-oils:cure-light-wounds-potion')
        state, potion = register_magic_item(CORE, state, CARRIER, item_id='magic:potions-oils:cure-light-wounds-potion',
                                            caster_level=1, spell_level=1)
        self.assertEqual(state['itemsByInstanceId'][potion]['state']['casterLevel'], 1)
        state, scroll = register_magic_item(CORE, state, CARRIER, item_id='magic:arcane-scrolls:1:obscuring-mist',
                                            caster_level=3, spell_level=1)
        self.assertEqual(state['itemsByInstanceId'][scroll]['state']['spellLevel'], 1)

    def test_metamagic_rods_grant_with_no_instance_facts(self):
        state = new_inventory()
        state, rod = register_magic_item(CORE, state, CARRIER, item_id='magic:rod-metamagic-enlarge-lesser',
                                         owner_id='dm-owner')
        self.assertEqual(state['itemsByInstanceId'][rod]['itemId'], 'magic:rod-metamagic-enlarge-lesser')


class ReferenceOnlyItemsCarryNoAutomaticAbilitiesTest(unittest.TestCase):
    def test_reference_ring_grants_nothing_to_the_sheet(self):
        from tools.derived_stats import derive_sheet
        from tools.level_history import replay_level_history
        state = new_inventory()
        state, ring = register_magic_item(CORE, state, dict(kind='carrier', actorId='hero'),
                                          item_id='magic:rings:ram', owner_id='hero')
        state = equip_item(CORE, state, 'hero', ring, slotId='ring-left')
        history = replay_level_history(CORE, ['fighter'])
        scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)
        sheet = derive_sheet(CORE, history, 'human', scores, inventory_state=state, actor_id='hero')
        self.assertEqual(sheet['ac']['normal']['total'], 10)


if __name__ == '__main__':
    unittest.main()
