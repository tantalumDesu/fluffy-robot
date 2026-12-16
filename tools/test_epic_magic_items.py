import unittest

from tools.core_cache import load_core


class EpicRandomGenerationTest(unittest.TestCase):
    """ELH slice 2: random epic magic item generation (Tables and procedure)."""

    def setUp(self):
        self.rg = load_core()['inventory']['epicMagicItems']['randomGeneration']

    def test_table_4_1_covers_the_d_percent_range(self):
        rows = self.rg['table41']['rows']
        self.assertEqual(self.rg['table41']['name'], 'RANDOM EPIC MAGIC ITEM GENERATION')
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[0], {'low': 1, 'high': 15, 'item': 'Armor and Shields',
                                   'referencedTable': 'Table 4–2'})
        self.assertEqual(rows[-1], {'low': 88, 'high': 100, 'item': 'Wondrous Items',
                                    'referencedTable': 'Table 4–25'})
        covered = [n for row in rows for n in range(row['low'], row['high'] + 1)]
        self.assertEqual(covered, list(range(1, 101)))
        # The Rods row's garbled reference (printed "Table 4-1 9") is fixed
        # to Table 4-19 per user ruling 2026-12-15; EPIC-MAGIC-ITEMS-AUDIT.md
        # records the adjudication.
        self.assertEqual(rows[3]['referencedTable'], 'Table 4–19')

    def test_no_epic_potions_or_wands(self):
        step = self.rg['steps']['generateType']
        self.assertTrue(step['excludesEpicPotionsAndWands'])
        self.assertIn('higher than 3rd level', step['reason'])
        self.assertIn('wands is 4th level', step['reason'])

    def test_special_quality_tables_by_weapon_class(self):
        tables = self.rg['specialQualityTables']
        heavy = tables['armor-shields-rings-rods-staffs-wondrous']['rows']
        self.assertEqual(heavy[0], {'low': 1, 'high': 1, 'text': 'The object is intelligent'})
        self.assertEqual(heavy[-1]['high'], 100)
        ranged = tables['ranged-weapons']['rows']
        self.assertEqual(ranged[0]['high'], 5)
        melee = tables['melee-weapons']['rows']
        self.assertEqual(len(melee), 5)
        self.assertIn('sheds light', melee[0]['text'])
        for group in tables.values():
            covered = [n for row in group['rows'] for n in range(row['low'], row['high'] + 1)]
            self.assertEqual(covered, list(range(1, 101)))

    def test_step_four_cross_references_the_dmg_charges_rules(self):
        self.assertIn('Charges, Doses, and Multiple Charges and Uses',
                      self.rg['steps']['rollCharges']['crossReference'])
