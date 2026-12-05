import json
import unittest

from tools.item_purchase import first_level_equipment, purchase_items, quote_purchase
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.tooltip_catalog import tooltip


class PurchaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_purchase_uses_listed_unit_prices(self):
        receipt = purchase_items(self.core, {'gear:bedroll': 1, 'weapon:arrows-20': 2}, funds_cp=250)
        self.assertEqual(receipt['totalCp'], 210)
        self.assertEqual(receipt['remainingCp'], 40)
        self.assertEqual(receipt['lines'][1]['quantity'], 2)
        self.assertTrue(tooltip(self.core, 'item-purchase', receipt)['rows'])

    def test_character_generation_shortlist_is_context_specific(self):
        options = first_level_equipment(self.core, character_level=1, initial_generation=True)
        self.assertIn('gear:bedroll', options['travel'])
        for level, generation in ((1, False), (2, True)):
            with self.assertRaisesRegex(ValueError, 'initial level-one'):
                first_level_equipment(self.core, character_level=level, initial_generation=generation)
        cart = {'gear:rope-silk-50-ft': 1}
        with self.assertRaisesRegex(ValueError, 'shortlist'):
            purchase_items(self.core, cart, funds_cp=1000, character_level=1, initial_generation=True)
        self.assertEqual(purchase_items(self.core, cart, funds_cp=1000, character_level=1)['remainingCp'], 0)

    def test_unpriced_and_unaffordable_carts_cannot_be_purchased(self):
        with self.assertRaisesRegex(ValueError, 'no listed purchase price'):
            purchase_items(self.core, {'weapon:shield-light': 1}, funds_cp=1000)
        cart = {'gear:bedroll': 1}
        self.assertEqual(quote_purchase(self.core, cart, funds_cp=9)['shortfallCp'], 1)
        with self.assertRaisesRegex(ValueError, 'Insufficient funds'):
            purchase_items(self.core, cart, funds_cp=9)
