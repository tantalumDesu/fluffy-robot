"""Magic item pricing and creation arithmetic (MAGIC-ITEM-AUDIT.md).

The creation mechanic's typed policy and prices re-derive against the canon:
weapon enhancement ladders are n² x 2,000 gp and armor/shield ladders n² x
1,000 gp over every effective bonus; the crafting policy pins the ratios the
MAGIC ITEM CREATION.txt rules state (supplies half the base price, XP 1/25 of
it, one day per 1,000 gp, XP components at 5 gp each); every property's bonus
equivalent or flat price must appear in the canon table cell its
`pricingSourcesByTable` citation names. Two recorded conflict classes are
pinned exactly: six named items whose printed price and cost pairs do not
balance against the corpus's own creation formula and no single obvious typo
repairs (owner review pending), and the assassin's dagger, whose price the
corpus printed two ways until the owner ruled the prose's 18,302 gp governs and
the table cell was corrected at source (2026-12-14). The pin tables are exact
dicts, so a changed figure or a new transcription fails until the pins move
deliberately.
"""
import unittest

from tools.core_cache import load_core
from tools.organize_core import canon_path

CORE = load_core()
CREATION = CORE['inventory']['magicItemCreation']

# The creation policy as MAGIC ITEM CREATION.txt states it.
CRAFTING_POLICY_PINS = {
    'suppliesPriceRatio': [1, 2],
    'xpBasePriceGpRatio': [1, 25],
    'basePriceGpPerDay': 1000,
    'minimumDays': 1,
    'workHoursPerDay': 8,
    'doubleWeaponAccounting': 'per-head',
    'xpComponentMarketGpPerXp': 5,
    'potionBrewingDays': 1,
    'spendTiming': 'at-start',
    'oneItemAtATime': True,
    'switchWastesMaterials': True,
}

# Printed price/cost pairs whose own arithmetic does not balance and no single
# obvious typo repairs (checked: digit substitution, transposition, insertion,
# deletion); the source figures are held verbatim (owner ruling 2026-12-14:
# hold both verbatim - printed price governs market, the printed pair stands
# as printed, the mismatch stays flagged; MAGIC-ITEM-AUDIT.md, pending-rules).
SOURCE_ARITHMETIC_PINS = {
    'Breastplate of Command': (25400, 10975.0, 850),
    'Celestial Armor': (22400, 12550.0, 1004),
    'Frost Brand': (54475, 27375.5, 2179),
    'Maul of the Titans': (25305, 12305.0, 480),
    'Screaming Bolt': (267, 128.5, 10),
    'Spined Shield': (5580, 2740.0, 223),
}

ROOT = __import__('pathlib').Path(__file__).resolve().parent.parent


class MagicItemArithmeticTest(unittest.TestCase):
    """Re-derive the price ladders; bridge properties; pin the conflict classes."""

    def test_weapon_bonus_ladder_is_n_squared_times_two_thousand(self):
        for bonus, row in CREATION['pricing']['weaponByEffectiveBonus'].items():
            self.assertEqual(row['priceCp'], int(bonus) ** 2 * 2000 * 100, bonus)

    def test_armor_shield_bonus_ladder_is_n_squared_times_one_thousand(self):
        for bonus, row in CREATION['pricing']['armorShieldByEffectiveBonus'].items():
            self.assertEqual(row['priceCp'], int(bonus) ** 2 * 1000 * 100, bonus)

    def test_crafting_policy_matches_the_canon_rules(self):
        for key, value in CRAFTING_POLICY_PINS.items():
            self.assertEqual(CREATION['crafting'][key], value, key)

    def test_effect_prices_appear_in_their_cited_table_cells(self):
        for effect_id, effect in CREATION['effectsById'].items():
            for table, citation in (effect.get('pricingSourcesByTable') or {}).items():
                line = canon_path(citation['file']).read_text(encoding='utf-8').splitlines()[
                    citation['line'] - 1]
                if 'bonusEquivalent' in effect:
                    bonus = effect['bonusEquivalent']
                    self.assertTrue(f'+{bonus} bonus' in line or f'+{bonus}' in line,
                                    f'{effect_id}:{table}')
                if 'flatPriceCp' in effect:
                    gold = effect['flatPriceCp'] // 100
                    self.assertIn(f'{gold:,}', line, f'{effect_id}:{table}')

    def test_source_arithmetic_mismatch_figures_are_pinned(self):
        from tools.audit_magic_prices import reconcile, source_rows
        found = {}
        for _file, _line, name, heading, market, gold, xp in source_rows():
            status, _implied, _method = reconcile(name, heading, market, gold, xp)
            if status == 'mismatch':
                found[name] = (int(market), float(gold), int(xp))
        self.assertEqual(found, SOURCE_ARITHMETIC_PINS)

    def test_assassin_s_dagger_price_follows_the_governing_prose(self):
        record = CREATION['pricing']['specificItemsById']['assassin-s-dagger']
        # Owner ruling 2026-12-14: the table's 10,302 gp was wrong; the prose's
        # 18,302 gp (MAGICAL WEAPONS.txt:211, cost pair balanced) governs. The
        # table cell is corrected at source and the catalogue follows it. The
        # composed quote (8,302 gp of wired parts) still excludes the unwired
        # death-attack-DC ability, so the divergence marker stays honest.
        self.assertEqual(record['marketPriceCp'], 1830200)
        self.assertIn('named-item-price-divergence',
                      record['composition']['pricingReviewIds'])


if __name__ == '__main__':
    unittest.main()
