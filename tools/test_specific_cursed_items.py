import json
import unittest

from tools.specific_cursed_items import sphere_control_check
from tools.core_cache import load_core
from tools.organize_core import PATH


class SpecificCursedItemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_control_uses_talisman_terms_but_not_talisman_range_scaling(self):
        core = self.core
        args = dict(die=14, character_level=10, intelligence_modifier=2, distance_ft=40)
        failed = sphere_control_check(core, **args)
        self.assertEqual((failed['total'], failed['failedCheckSlideFt']), (26, 10))
        controlled = sphere_control_check(core, **args, confirmed_talisman=True)
        self.assertEqual((controlled['total'], controlled['speedFt']), (38, 15))
        self.assertEqual(controlled['maintenance'], {'unit': 'round', 'amount': 2})
        args['distance_ft'] = 141
        with self.assertRaisesRegex(ValueError, 'outside'):
            sphere_control_check(core, **args, maintaining=True, confirmed_talisman=True)

    def test_cursed_item_cross_references_resolve(self):
        core = self.core
        inventory = core['inventory']
        sphere = inventory['specificCursedItemsById']['sphere-of-annihilation']
        self.assertIn(sphere['interactions']['cancellation']['itemId'], inventory['itemsById'])
        item = inventory['itemsById'][sphere['talismanItemId']]
        self.assertEqual(item['sphereControlProfile']['specificCursedItemId'], sphere['id'])
        spell_ids = {spell['id'] for spell in core['magic']['spells']}
        self.assertTrue(set(sphere['interactions']['unaffectedSpellIds']) <= spell_ids)
        self.assertIn(sphere['interactions']['gate']['spellId'], spell_ids)

    def test_table_rows_preserve_source_and_unknown_prices(self):
        items = self.core['inventory']['specificCursedItemsById']
        self.assertEqual(sum('market' in item for item in items.values()), 29)
        self.assertEqual(items['incense-of-obsession']['market']['listedName'], 'Insence of obsession')
        self.assertEqual(items['incense-of-obsession']['market']['priceCp'], 20000)
        for key in ('bag-of-devouring', 'crystal-hypnosis-ball'):
            self.assertNotIn('priceCp', items[key]['market'])
            self.assertFalse(items[key]['creationKnown'])
        self.assertNotIn('market', items['sphere-of-annihilation'])
