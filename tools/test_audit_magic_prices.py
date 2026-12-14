import unittest
from decimal import Decimal

from tools.audit_magic_prices import audit, reconcile
from tools.core_cache import load_core


class MagicPriceAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        records = list(audit(load_core()))
        cls.rows = {r['Item']: r for r in records}
        if len(cls.rows) != len(records):
            raise AssertionError('Duplicate audit item names')

    def test_source_check_is_independent_of_quote(self):
        self.assertEqual(len(self.rows), 80)
        for name in ('Three Wishes', 'Manual of Quickness in Action +5', 'Clay Golem Manual'):
            row = self.rows[name]
            self.assertEqual(row['Source arithmetic'], 'balanced')
            self.assertEqual(row['Market minus model gp'], 0)
        self.assertEqual(self.rows['Rulership']['Source arithmetic'], 'conditional')

    def test_separate_catalogue_check(self):
        row = self.rows["Assassin's Dagger"]
        self.assertEqual(row['Source arithmetic'], 'balanced')
        # Owner ruling 2026-12-14: the table cells were wrong (10,302) against
        # the prose's balanced 18,302; both tables now read 18,302.
        self.assertEqual(row['Catalogue vs prose'], 'matches')
        self.assertEqual(row['Engine vs cost'], 'not compared')

    def test_fractions_and_uncertain_component_costs(self):
        self.assertEqual(self.rows['Frost Brand']['Prose cost gp'], Decimal('27375.5'))
        self.assertEqual(self.rows['Demon Armor']['Source arithmetic'], 'sub-XP')
        self.assertEqual(self.rows['Luck Blade (1 wish)']['Source arithmetic'], 'review')
        self.assertEqual(self.rows['Maul of the Titans']['Market minus model gp'], 7000)

    def test_ordinary_negative_physical_cost_is_not_a_rounding_pass(self):
        status, _, _ = reconcile('Example', '', Decimal(100), Decimal(49), Decimal(4))
        self.assertEqual(status, 'mismatch')
