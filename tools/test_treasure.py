import random
import re
import unittest
from pathlib import Path
from fractions import Fraction
from itertools import product
from unittest.mock import patch

from tools.tooltip_catalog import pointer, tooltip
from tools.canon_tables import block_tables, heading_rows
from tools.treasure import (_appraise_art, _appraise_good, _core, _goods_catalogue, _magic_item, _mundane_item,
                            _pick, _scroll_item, _spell_table, _stock_lookup, _table, _tables,
                            generate_treasure, treasure_value)
from tools.magic_item_prices import price_to_cp
from tools.treasure_tables import average_results, read_above_twentieth, read_spell_tables
from tools.treasure_resolution import (core_queries, match_core_item,
                                       match_stock, normalize_name, stock_queries)
from tools.treasure_materials import (CATEGORY_LABELS, EXOTIC_MATERIALS, MATERIALS,
                                      expected_material_percent, material_categories,
                                      material_options, material_value_percent, weighted_material)
from tools.treasure_weights import estimate_good_weight
from tools.organize_core import canon_path

SOURCE = canon_path('TREASURE TABLES.txt')


def _half_up_cp(base_gp, *percent_factors):
    """Exact expected price in copper: multiply the percent factors, divide once, round half up."""
    value = Fraction(base_gp)
    for percent in percent_factors:
        value *= Fraction(percent)
    value /= Fraction(100) ** (len(percent_factors) - 1)
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


class SequenceRng:
    def __init__(self, values):
        self.values = iter(values)

    def randint(self, low, high):
        value = next(self.values)
        if not low <= value <= high:
            raise AssertionError(f'{value} is outside requested range {low}..{high}')
        return value


class TreasureGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = _tables()

    def test_generated_treasure_exposes_canonical_weights_and_marks_unknown_loads(self):
        result = generate_treasure(9, rng=random.Random(147))
        catalogue = _core()['inventory']['itemsById']
        for entry in result['items']['items']:
            candidate_ids = (entry.get('coreItemId'), entry.get('baseItemId'), entry.get('itemId'))
            source_id = next((item_id for item_id in candidate_ids if item_id in catalogue), None)
            if source_id is None and entry.get('details'):
                source_id = next((entry['details'].get(key) for key in ('baseItemId', 'itemId')
                                  if entry['details'].get(key) in catalogue), None)
            self.assertIn('weightLb', entry)
            if source_id:
                self.assertEqual(entry['weightLb'], catalogue[source_id].get('weightLb'))
                self.assertEqual(entry['weightSourceItemId'], source_id)
            else:
                self.assertIsNone(entry['weightLb'])
        for entry in result['goods']['items']:
            self.assertIn('weightLb', entry)
            self.assertIsNotNone(entry['weightLb'])
            self.assertGreater(entry['weightLb'], 0)
            self.assertIsNone(entry['weightSourceItemId'])
            self.assertIn(entry['weightBasis']['status'], {'estimated', 'source-listed'})

    def test_good_weight_model_scales_with_gem_size_and_material(self):
        weights = [estimate_good_weight(dict(kind='gem', size=size, baseName='Blue diamond'))[0]
                   for size in ('Small', 'Medium', 'Large')]
        self.assertLess(weights[0], weights[1])
        self.assertLess(weights[1], weights[2])
        diamond = estimate_good_weight(dict(kind='gem', size='Medium', baseName='Blue diamond'))[0]
        amber = estimate_good_weight(dict(kind='gem', size='Medium', baseName='Amber'))[0]
        self.assertGreater(diamond, amber)

        light_material = estimate_good_weight(dict(kind='art', material='pine',
                                                   baseName='Carved pine statuette'))[0]
        dense_material = estimate_good_weight(dict(kind='art', material='solid gold',
                                                   baseName='Carved solid gold statuette'))[0]
        self.assertGreater(dense_material, light_material)

    def test_dagger_rolls_primary_category_material_and_decoration_separately(self):
        entry = _goods_catalogue()['artDesignsByBand']['61–70'][2]
        self.assertEqual(set(entry['primaryMaterialsByCategory']), {'metal', 'glass', 'stone'})
        # Weighted rolls select within cumulative weight ranges: electrum 1-4, silver 5-8 and
        # gold 9-11 in metal; glass 1-6 in glass; jade 1-3 in stone. Effective factors are the
        # raw registry percents calibrated by the design's pinned expected raw percent.
        expected = expected_material_percent(entry['primaryMaterialsByCategory'])
        self.assertEqual(expected, Fraction(961895, 7956))
        cases = [
            (1, 1, 'electrum', 'garnet', 1.1, 130),
            (1, 5, 'silver', 'star ruby', 0.758, 125),
            (1, 9, 'gold', 'diamond', 1.396, 150),
            (2, 1, 'glass', 'garnet', 0.18, 85),
            (3, 1, 'jade', 'diamond', 0.232, 140),
        ]
        for category_roll, material_roll, material, decoration, pounds, raw_percent in cases:
            with self.subTest(material=material):
                dagger = _appraise_good(dict(kind='art', bracket='61–70', baseValueGp=700),
                                        SequenceRng([3, category_roll, material_roll,
                                                     ('garnet', 'star ruby', 'diamond').index(decoration) + 1,
                                                     50, 50, 50]))
                self.assertEqual(dagger['material'], material)
                self.assertEqual(dagger['decorativeMaterial'], decoration)
                self.assertIn(material, dagger['baseName'])
                self.assertIn(decoration, dagger['baseName'])
                self.assertEqual(dagger['materialPercent'], raw_percent)
                self.assertEqual(dagger['materialCalibrationPercent'], float(expected))
                self.assertAlmostEqual(dagger['materialMultiplier'], raw_percent / float(expected),
                                       places=12)
                self.assertEqual(dagger['valueCp'],
                                 _half_up_cp(700, Fraction(raw_percent * 100, 1) / expected,
                                             100, 100, 100))
                weight, basis = estimate_good_weight(dagger)
                self.assertEqual(weight, pounds)
                self.assertEqual(basis['material'], material)
                self.assertEqual(basis['materialCategoryId'], dagger['materialCategoryId'])
                self.assertEqual(basis['decorativeMaterial'], decoration)

        dagger = _appraise_good(dict(kind='art', bracket='61–70', baseValueGp=700),
                                SequenceRng([3, 3, 1, 3, 50, 50, 50]))
        weight, basis = estimate_good_weight(dagger)
        dagger.update(weightLb=weight, weightBasis=basis, weightSourceItemId=None)
        rows = tooltip(_core(), 'treasure-good', dagger)['rows']
        self.assertIn({'label': 'Weight lb', 'value': weight}, rows)
        self.assertIn({'label': 'Material category', 'value': 'stone'}, rows)
        self.assertIn({'label': 'Decorative material', 'value': 'diamond'}, rows)

    def test_good_weight_model_preserves_explicit_gold_idol_and_fails_closed(self):
        idol = _appraise_good(dict(kind='art', bracket='51–60', baseValueGp=700),
                              SequenceRng([2, 1, 1, 50, 50, 50]))
        weight, basis = estimate_good_weight(idol)
        self.assertEqual(weight, 10)
        self.assertEqual(basis['status'], 'source-listed')
        self.assertEqual(basis['source'], {'file': 'TREASURE TABLES.txt', 'line': 176})

        unknown_gem = estimate_good_weight(dict(kind='gem', size='Huge', baseName='unlisted stone'))
        self.assertIsNone(unknown_gem[0])
        self.assertEqual(unknown_gem[1]['status'], 'unknown')
        unknown_art = estimate_good_weight(dict(kind='art', material='unlisted alloy',
                                                baseName='unclassifiable relic'))
        self.assertIsNone(unknown_art[0])
        self.assertEqual(unknown_art[1]['status'], 'unknown')

    def test_all_treasure_level_ranges_cover_one_to_one_hundred(self):
        table = next(t for t in self.tables if t['name'] == 'Treasure Level')
        for level in range(1, 21):
            ordinal = f'{level}{("th" if 10 <= level % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(level % 10, "th"))}'
            active = None
            for column in (1, 3, 5):
                covered = []
                for row in table['rows']:
                    if row['cells'][0]:
                        active = row['cells'][0]
                    if active != ordinal:
                        continue
                    offset = 0 if row['cells'][0] else 1
                    bounds = row['cells'][column + offset]
                    if not bounds or bounds == '—':
                        continue
                    bounds = bounds.replace('-', '–')
                    if '–' in bounds:
                        first, last = map(int, bounds.split('–'))
                    else:
                        first = last = int(bounds)
                    covered.extend(range(first, last + 1))
                self.assertEqual(covered, list(range(1, 101)), (level, column))

    def test_seeded_generation_is_reproducible_and_has_three_independent_rolls(self):
        first = generate_treasure(9, rng=random.Random(147))
        second = generate_treasure(9, rng=random.Random(147))
        self.assertEqual(first, second)
        self.assertEqual(set(first['rolls']), {'coins', 'goods', 'items'})
        self.assertEqual(first['treasureValue']['valueGp'], 4_500)

    def test_coin_goods_and_a_magic_item_are_resolved_from_source_rows(self):
        # Coins: 2d8 x 10 gp; goods: one art object; items: one minor wondrous item.
        # The art row at 100 is 2d6 x 1,000 gp. Minor-item category 92+ is wondrous; row 10 is an elixir.
        rng = SequenceRng([60, 100, 96, 2, 3, 100, 2, 3, 92, 10, 1, 1, 1, 1, 50, 50, 50])
        result = generate_treasure(1, rng=rng)
        self.assertEqual(result['coins']['amount'], 50)
        self.assertEqual(result['coins']['denomination'], 'gp')
        self.assertEqual(result['coins']['valueCp'], 5_000)
        good = result['goods']['items'][0]
        self.assertEqual(good['baseValueGp'], 5_000)
        self.assertEqual(good['valueGp'], round(5_000 * good['multiplier'], 2))
        self.assertEqual(result['items']['items'][0]['category'], 'Wondrous items')
        self.assertEqual(result['items']['items'][0]['item'], 'Elixir of vision')
        self.assertEqual(result['items']['items'][0]['coreItemId'], 'magic:wondrous:elixir-of-vision')
        self.assertFalse(result['items']['items'][0]['followUpRequired'])

    def test_every_goods_entry_and_material_choice_in_its_source_bracket(self):
        gem_rolls = list(product([1, 11, 31, 76, 96], [1, 26, 76]))
        goods_catalogue = _goods_catalogue()
        for key, table, kind, details in (('gemNamesByBand', 'Gems', 'gem', gem_rolls),):
            groups = goods_catalogue[key]
            self.assertEqual(set(groups), {r['cells'][0] for r in _table(table, self.tables)['rows']})
            for bracket, entries in groups.items():
                self.assertEqual(len(entries), 20)
                for index, entry in enumerate(entries, 1):
                    for rolls in details:
                        item = _appraise_good(dict(kind=kind, bracket=bracket, baseValueGp=5),
                                              SequenceRng([index, *rolls]))
                        weight, basis = estimate_good_weight(item)
                        self.assertIsNotNone(weight)
                        self.assertGreater(weight, 0)
                        self.assertEqual(basis['status'], 'estimated')

        art_groups = goods_catalogue['artDesignsByBand']
        self.assertEqual(set(art_groups), {r['cells'][0] for r in _table('Art Objects', self.tables)['rows']})
        seen = set()
        for bracket, entries in art_groups.items():
            self.assertEqual(len(entries), 20)
            for index, entry in enumerate(entries, 1):
                by_category = entry['primaryMaterialsByCategory']
                self.assertTrue(by_category, (bracket, index))
                self.assertTrue(set(by_category) <= set(CATEGORY_LABELS))
                self.assertEqual(entry['template'].count('{}'), 2 if entry.get('decorativeMaterials') else 1)
                for category_index, (category, choices) in enumerate(by_category.items(), 1):
                    options = material_options(choices)
                    self.assertTrue(options, (bracket, index, category))
                    for material, weight in options:
                        self.assertIn(category, material_categories(material),
                                      (bracket, index, category, material))
                        self.assertGreaterEqual(weight, 1)
                    running = 0
                    for material, weight in options:
                        material_roll = running + 1  # First roll inside this option's weight range.
                        running += weight
                        rolls = [index, category_index, material_roll]
                        if entry.get('decorativeMaterials'):
                            rolls.append(1)
                        rolls.append(1)  # First embellishment outcome.
                        if 'craftsmanship' not in entry:
                            rolls.append(50)
                        if 'condition' not in entry:
                            rolls.append(50)
                        item = _appraise_good(dict(kind='art', bracket=bracket, baseValueGp=5),
                                              SequenceRng(rolls))
                        self.assertEqual(item['materialCategoryId'], category)
                        self.assertEqual(item['material'], material)
                        if entry.get('decorativeMaterials'):
                            self.assertEqual(item['decorativeMaterial'], entry['decorativeMaterials'][0])
                        weight, basis = estimate_good_weight(item)
                        if weight is None:
                            self.assertEqual(basis['status'], 'unknown')
                            self.assertRegex(item['baseName'].lower(),
                                             'purpose cannot be determined|purpose is entirely unknown')
                        else:
                            self.assertGreater(weight, 0)
                        self.assertIn(material, item['baseName'])
                        self.assertNotIn('×', item['description'])
                        self.assertNotIn(';', item['description'])
                        self.assertNotIn(item['description'], seen)
                        seen.add(item['description'])
                        profile = goods_catalogue['embellishmentsById'][entry['decoration']]
                        self.assertEqual(item['embellishment'], profile['options'][0]['name'])
                        for field in ('craftsmanship', 'condition'):
                            if field in entry:
                                self.assertNotIn(field + 'Roll', item)
                                self.assertEqual(item[field], entry[field])
                                self.assertEqual(item[field + 'Multiplier'], 1)

    def test_every_percentile_and_exact_expected_value(self):
        gem = dict(kind='gem', bracket='01–25', baseValueGp=5)
        qualities = [50] * 10 + [75] * 20 + [100] * 45 + [125] * 20 + [200] * 5
        sizes = [60] * 25 + [100] * 50 + [140] * 25
        total = 0
        for q, quality in enumerate(qualities, 1):
            for s, size in enumerate(sizes, 1):
                item = _appraise_good(gem, SequenceRng([1, q, s]))
                self.assertEqual(item['valueCp'] * 100, 5 * quality * size)
                total += item['valueCp']
        self.assertEqual(total, 10000 * 500)

        art = dict(kind='art', baseValueGp=100)
        entry = dict(template='{} textile', decoration='cloth',
                     primaryMaterialsByCategory={'fabric': ['linen']})
        for axis, expected in enumerate((
                [80] * 25 + [100] * 50 + [120] * 25,
                [50] * 5 + [75] * 20 + [100] * 50 + [125] * 20 + [150] * 5,
                [50] * 5 + [75] * 15 + [100] * 55 + [125] * 25)):
            for roll, percent in enumerate(expected, 1):
                rolls = [1, 1, 50, 50, 50]
                rolls[2 + axis] = roll
                item = _appraise_art(art, entry, SequenceRng(rolls))
                # A single fixed material is intrinsic to the design and charges nothing, so the
                # material multiplier is exactly 1 and the axis factor drives the price alone.
                self.assertEqual(item['materialMultiplier'], 1)
                self.assertEqual(item['valueGp'], 100 * percent / 100)
            self.assertEqual(sum(expected), 10000)

    def test_same_gem_independent_grades_and_fractional_prices(self):
        rng = SequenceRng([1, 82, 1, 3] + [1, 1, 1, 1, 2] * 3 + [1, 10, 76, 1, 11, 26, 1, 96, 25])
        goods = generate_treasure(2, rng=rng)['goods']
        items = goods['items']
        self.assertEqual([r['baseName'] for r in items], ['Banded agate'] * 3)
        self.assertEqual(items[2]['name'], 'Small, flawless banded agate')
        self.assertEqual([r['quality'] for r in items], ['Rough', 'Included', 'Flawless'])
        self.assertEqual([r['size'] for r in items], ['Large', 'Medium', 'Small'])
        self.assertEqual([r['valueGp'] for r in items], [3.5, 3.75, 6])
        self.assertEqual((goods['totalValueCp'], goods['totalValueGp']), (1325, 13.25))
        rows = tooltip(_core(), 'treasure-good', items[2])['rows']
        self.assertIn('no visible flaw', items[2]['description'])
        self.assertEqual([row['label'] for row in rows[:3]], ['Name', 'Description', 'Value gp'])
        self.assertIn({'label': 'Weight lb', 'value': items[2]['weightLb']}, rows)
        self.assertIn({'label': 'Status', 'value': 'estimated'}, rows)
        self.assertEqual(rows[2]['value'], 6)

    def test_art_material_prices_use_the_selected_concrete_material(self):
        # Weighted rolls: linen 1-6, wool 7-12, silk 13-17, phase spider silk 18. The effective
        # multiplier is the raw percent over the design's expected raw percent, so prices stay
        # paced to the bracket while silk still appraises above linen.
        entry = _goods_catalogue()['artDesignsByBand']['26–40'][0]
        expected = expected_material_percent(entry['primaryMaterialsByCategory'])
        self.assertEqual(expected, Fraction(1805, 18))
        materials = [('linen', 1, 90), ('wool', 7, 90), ('silk', 13, 115),
                     ('phase spider silk', 18, 150)]
        for material, roll, percent in materials:
            with self.subTest(material=material):
                item = _appraise_good(dict(kind='art', bracket='26–40', baseValueGp=100),
                                      SequenceRng([1, 1, roll, 50, 50, 50]))
                self.assertEqual(item['baseName'], f'Large {material} tapestry of the midsummer hunt')
                self.assertEqual(item['materialCategory'], 'fabric')
                self.assertEqual(item['materialPercent'], percent)
                self.assertAlmostEqual(item['materialMultiplier'], percent / float(expected),
                                       places=12)
                self.assertEqual(item['valueCp'],
                                 _half_up_cp(100, Fraction(percent * 100, 1) / expected,
                                             100, 100, 100))
                weight, basis = estimate_good_weight(item)
                item.update(weightLb=weight, weightBasis=basis, weightSourceItemId=None)
                rows = tooltip(_core(), 'treasure-good', item)['rows']
                self.assertIn(material, item['description'])
                self.assertIn({'label': 'Value gp', 'value': item['valueGp']}, rows)
                self.assertIn({'label': 'Material category', 'value': 'fabric'}, rows)
                self.assertNotIn('Quality', [row['label'] for row in rows])

    def test_art_axes_independent_percentiles_and_expected_prices(self):
        art = dict(kind='art', baseValueGp=100)
        entry = dict(template='{} textile', decoration='cloth',
                     primaryMaterialsByCategory={'fabric': ['linen']})
        axes = (
            ([80] * 25 + [100] * 50 + [120] * 25, 'embellishment'),
            ([50] * 5 + [75] * 20 + [100] * 50 + [125] * 20 + [150] * 5,
             'craftsmanship'),
            ([50] * 5 + [75] * 15 + [100] * 55 + [125] * 25, 'condition'),
        )
        for expected, field in axes:
            for roll, percent in enumerate(expected, 1):
                rolls = [1, 1, 50, 50, 50]
                axis = {'embellishment': 2, 'craftsmanship': 3, 'condition': 4}[field]
                rolls[axis] = roll
                result = _appraise_art(art, entry, SequenceRng(rolls))
                self.assertEqual(result['valueGp'], 100 * percent / 100)
            self.assertEqual(sum(expected), 10000)

        # Material value is tied to the selected concrete material, not a generic d100 tier. A
        # design with one material choice prices at exactly its base: the trait is intrinsic.
        self.assertEqual(material_value_percent('black', 'gemstone'), 155)
        for material, raw in (('linen', 90), ('silk', 115), ('gold', 150)):
            category = 'fabric' if material != 'gold' else 'metal'
            selected = dict(template='{} item', decoration='metal',
                            primaryMaterialsByCategory={category: [material]})
            item = _appraise_art(art, selected, SequenceRng([1, 1, 50, 50, 50]))
            self.assertEqual(item['materialPercent'], raw)
            self.assertEqual(item['materialCalibrationPercent'], raw)
            self.assertEqual(item['materialMultiplier'], 1)
            self.assertEqual(item['valueGp'], 100)

    def test_art_rounds_only_after_all_factors_and_projects_the_result(self):
        item = _appraise_good(dict(kind='art', bracket='01–10', baseValueGp=1),
                              SequenceRng([9, 1, 1, 9, 9, 6]))
        self.assertEqual(item['name'], 'Halfling carved birch pipe with silver fittings — '
                         'simply made and worn, with scored lines')
        self.assertEqual(item['embellishment'], 'Scored lines')
        self.assertEqual(item['craftsmanship'], 'Ordinary')
        self.assertEqual(item['condition'], 'Worn')
        # 1 gp × (birch 90 / expected 106.5625) × .80 × .75 × .75 = 38.01 cp; round once, half up.
        self.assertEqual(item['valueCp'], 38)
        weight, basis = estimate_good_weight(item)
        item.update(weightLb=weight, weightBasis=basis, weightSourceItemId=None)
        rows = tooltip(_core(), 'treasure-good', item)['rows']
        self.assertIn({'label': 'Name', 'value': item['name']}, rows)
        self.assertIn({'label': 'Description', 'value': item['description']}, rows)
        self.assertIn('rubbed the high points smooth', item['description'])
        self.assertNotIn('×', str(rows))

    def test_art_price_rounds_half_up_on_an_exact_half_cent(self):
        # Weights 2:1:2 make linen/wool/silk expect exactly 100 raw percent, so linen's effective
        # factor is exactly .90: 1 gp × .90 × .80 × .75 × .75 = 40.5 cp; round once, half up.
        art = dict(kind='art', baseValueGp=1)
        entry = dict(template='{} textile', decoration='cloth',
                     primaryMaterialsByCategory={'fabric': [
                         {'name': 'linen', 'weight': 2}, {'name': 'wool', 'weight': 1},
                         {'name': 'silk', 'weight': 2}]})
        item = _appraise_art(art, entry, SequenceRng([1, 1, 9, 9, 6]))
        self.assertEqual(item['material'], 'linen')
        self.assertEqual(item['materialMultiplier'], .90)
        self.assertEqual(item['valueCp'], 41)
        self.assertEqual(item['valueGp'], .41)

    def test_material_options_validate_weights_and_selection_range(self):
        options = material_options([{'name': 'linen', 'weight': 2}, {'name': 'silk', 'weight': 1}])
        self.assertEqual(options, [('linen', 2), ('silk', 1)])
        self.assertEqual(material_options(['linen', 'silk']), [('linen', 1), ('silk', 1)])
        self.assertEqual(weighted_material(options, SequenceRng([2])), ('linen', 2, 3))
        self.assertEqual(weighted_material(options, SequenceRng([3])), ('silk', 3, 3))
        for bad in ([], [{'name': 'linen', 'weight': 0}], [{'name': 'linen', 'weight': 1.5}],
                    [{'name': 'linen', 'weight': 1}, {'name': 'Linen', 'weight': 2}],
                    ['linen', 'linen'], [{'name': '', 'weight': 1}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                material_options(bad)

    def test_material_registry_covers_every_catalogue_material(self):
        for designs in _goods_catalogue()['artDesignsByBand'].values():
            for entry in designs:
                for category, choices in entry['primaryMaterialsByCategory'].items():
                    for name, weight in material_options(choices):
                        self.assertIn(category, material_categories(name), (name, category))
                        self.assertEqual(material_value_percent(name, category),
                                         material_value_percent(name))
                        self.assertGreaterEqual(weight, 1)
        for name, (category, percent) in MATERIALS.items():
            self.assertIn(category, CATEGORY_LABELS, name)
            self.assertIs(type(percent), int, name)
            self.assertGreater(percent, 0, name)
        self.assertEqual(EXOTIC_MATERIALS & set(MATERIALS), set(EXOTIC_MATERIALS))

    def test_design_material_distributions_are_mean_preserving(self):
        for designs in _goods_catalogue()['artDesignsByBand'].values():
            for entry in designs:
                by_category = entry['primaryMaterialsByCategory']
                expected = expected_material_percent(by_category)
                self.assertGreater(expected, 0, entry['template'])
                mean = Fraction(0)
                for category, choices in by_category.items():
                    options = material_options(choices)
                    weight_sum = sum(weight for _, weight in options)
                    subtotal = sum(Fraction(weight * material_value_percent(name, category))
                                   / expected for name, weight in options)
                    mean += subtotal / weight_sum
                mean /= len(by_category)
                self.assertEqual(mean, 1, entry['template'])

    def test_exotic_materials_are_rare_rulebook_options(self):
        seen = set()
        for designs in _goods_catalogue()['artDesignsByBand'].values():
            for entry in designs:
                by_category = entry['primaryMaterialsByCategory']
                wants = []
                if 'metal' in by_category:
                    wants += ['mithral', 'adamantine']
                if 'wood' in by_category:
                    wants += ['darkwood']
                if 'bone-horn' in by_category:
                    wants += ['dragonbone', 'dragon ivory']
                if 'leather' in by_category:
                    wants += ['dragonhide']
                if 'fabric' in by_category:
                    wants += ['phase spider silk']
                options = [option for choices in by_category.values()
                           for option in material_options(choices)]
                for want in wants:
                    self.assertIn(want, [name.casefold() for name, _ in options], entry['template'])
                for name, weight in options:
                    if name.casefold() in {e.casefold() for e in EXOTIC_MATERIALS}:
                        self.assertEqual(weight, 1, (entry['template'], name))
                        seen.add(name.casefold())
        self.assertEqual(seen, {e.casefold() for e in EXOTIC_MATERIALS})

    def test_treasure_materials_stay_campaign_agnostic(self):
        banned = re.compile(
            r'\b(eberron|faer[nû]n|greyhawk|dragonlance|krynn|mystara|athas|ravenloft|barovia'
            r'|spelljammer|planescape|birthright|dragonshard[s]?|siberys|drow|forgotten realms'
            r'|dark sun)\b', re.I)
        texts = list(MATERIALS) + list(EXOTIC_MATERIALS)
        for designs in _goods_catalogue()['artDesignsByBand'].values():
            for entry in designs:
                texts += [str(value) for value in entry.values() if isinstance(value, str)]
                texts += [name for choices in entry['primaryMaterialsByCategory'].values()
                          for name, _ in material_options(choices)]
        for text in texts:
            self.assertIsNone(banned.search(text), text)

    def test_design_traits_are_not_rerolled_or_charged_twice(self):
        art = dict(kind='art', bracket='100', baseValueGp=7000)
        item = _appraise_good(art, SequenceRng([9, 1, 1, 50, 1]))
        self.assertIn('Ancient elven masterpiece', item['name'])
        self.assertEqual(item['craftsmanship'], 'Masterpiece')
        self.assertEqual(item['condition'], 'Damaged')
        self.assertNotIn('craftsmanshipRoll', item)
        vessel = _appraise_good(dict(art, bracket='51–60'), SequenceRng([18, 1, 1, 50, 1]))
        self.assertEqual(vessel['condition'], 'Pristine')
        self.assertEqual(vessel['craftsmanship'], 'Crude')
        self.assertNotIn('conditionRoll', vessel)

    def test_scroll_spells_resolve_to_canonical_core_item_ids(self):
        # Minor scroll, arcane, one spell, cantrip-level roll, first arcane cantrip.
        result = _magic_item('minor', SequenceRng([47, 1, 1, 1, 1]), self.tables)
        self.assertEqual(result['category'], 'Scrolls')
        self.assertEqual(result['spells'][0]['name'], 'acid splash')
        self.assertEqual(result['spells'][0]['itemId'], 'magic:arcane-scrolls:0:acid-splash')
        self.assertFalse(result['followUpRequired'])

    def test_standard_scroll_prices_include_only_applicable_components(self):
        for tradition, level, spell, base, component in (
                ('arcane', 3, 'daylight', 375, 0),
                ('divine', 3, 'daylight', 375, 0),
                ('divine', 4, 'reincarnate', 700, 1000),
                ('arcane', 7, 'forcecage', 2275, 1500)):
            with self.subTest(tradition=tradition, spell=spell):
                key = f'{tradition}-scrolls/rowsById/{level}:{spell}'
                tip = tooltip(_core(), 'inventory.magicAccessoryTables/tablesById/' + key)
                catalogue = pointer(_core(), tip['corePath'])
                rolled, = (r for r in _spell_table(tradition, level)['rows']
                           if r['cells'][1] == spell)
                self.assertEqual(rolled['itemId'], catalogue['itemId'])
                self.assertEqual(catalogue['priceCp'], (base + component) * 100)
                self.assertEqual(catalogue['priceText'], rolled['cells'][2])

    def test_mundane_treasure_uses_catalogue_market_prices(self):
        for dice, key, gp in (([1, 63], 'everburning-torch', 110),
                              ([84, 96], 'thieves-tools-masterwork', 100)):
            with self.subTest(key=key):
                tip = tooltip(_core(), 'inventory.itemsById/gear:' + key)
                self.assertEqual(pointer(_core(), tip['corePath'])['priceCp'], gp * 100)
                item = _mundane_item(SequenceRng(dice), self.tables)
                self.assertEqual(item['marketPriceEachGp'], gp)
                self.assertEqual(item['totalMarketPriceGp'], gp)

    def test_spears_use_the_same_masterwork_base_in_both_tables(self):
        prices = _core()['inventory']['magicItemCreation']['pricing']['masterworkByNameId']
        for key, group, magic_group, roll in (('shortspear', 1, 1, 67), ('spear', 51, 71, 49)):
            with self.subTest(key=key):
                tip = tooltip(_core(), 'inventory.itemsById/weapon:' + key)
                base = pointer(_core(), tip['corePath'])
                gp = base['priceCp'] // 100 + 300
                self.assertEqual(prices[key]['baseItemId'], base['id'])
                self.assertEqual(prices[key]['priceCp'], gp * 100)
                item = _mundane_item(SequenceRng([51, group, roll]), self.tables)
                self.assertEqual(item['item'], base['name'] + ', masterwork')
                self.assertEqual(item['marketPrice'], f'{gp} gp')
                self.assertEqual(item['sourcePriceText'], f'+{gp} gp')
                self.assertEqual(item['priceCp'], gp * 100)
                self.assertEqual(item['baseItemId'], base['id'])
                self.assertFalse(item['followUpRequired'])
                magic = _magic_item('minor', SequenceRng([5, 1, magic_group, roll]), self.tables)
                self.assertEqual(magic['marketPrice'], f'{2000 + gp:,} gp')

    # Cross-check: TREASURE TABLES.txt cost cells and the typed
    # magicItemCreation.pricing rows price the same gear from two canon files.
    # Both paths are source-backed; these tests pin their agreement. Rows whose
    # two sources disagree are recorded stays, pinned below by value with both
    # citations in TREASURE-AUDIT.md, never silently reconciled.
    _MASTERWORK_NAME_ALIASES = {'flail': 'flail, light', 'shuriken (50)': 'shuriken'}
    _MASTERWORK_PRICE_CONFLICTS = {
        # TREASURE TABLES.txt Weapon Cost1 bundles price masterwork at +300 plus
        # the 50-piece base cost; MAGICAL WEAPON TABLES.txt lists a flat 350 gp.
        'arrows (50)': (30250, 35000),
        'bolts, crossbow (50)': (30500, 35000),
        'bullets, sling (50)': (30050, 35000),
        # TREASURE TABLES.txt 'Shuriken (50)' +310 gp vs MAGICAL WEAPON TABLES.txt
        # 'Shuriken' +301 gp.
        'shuriken': (31000, 30100),
    }

    @staticmethod
    def _footnote_free(name):
        return re.sub(r'(?<=\D)\d+$', '', name).strip()

    def test_weapon_cost_cells_agree_with_the_typed_masterwork_prices(self):
        prices = _core()['inventory']['magicItemCreation']['pricing']['masterworkByNameId']
        by_name = {self._footnote_free(entry['name']).casefold(): entry
                   for entry in prices.values()}
        checked = 0
        for group in ('Common Melee Weapons', 'Uncommon Weapons', 'Common Ranged Weapons'):
            rows = _table(group, self.tables)['rows']
            index = 0
            while index < len(rows):
                cells = rows[index]['cells']
                index += 1
                if len(cells) < 3 or not re.match(r'^\d', cells[0] or ''):
                    continue
                name, cost = cells[1], cells[2]
                if name.startswith('Ammunition'):
                    while index < len(rows) and len(rows[index]['cells']) >= 4 \
                            and not rows[index]['cells'][0]:
                        name, cost = rows[index]['cells'][2], rows[index]['cells'][3]
                        index += 1
                        self._check_masterwork_price(name, cost, by_name)
                        checked += 1
                    continue
                self._check_masterwork_price(name, cost, by_name)
                checked += 1
        self.assertEqual(checked, 74)

    def _check_masterwork_price(self, name, cost, by_name):
        key = self._footnote_free(name).casefold()
        key = self._MASTERWORK_NAME_ALIASES.get(key, key)
        cell_cp = price_to_cp(cost)
        if key in self._MASTERWORK_PRICE_CONFLICTS:
            entry = by_name[key]
            self.assertEqual((cell_cp, entry['priceCp']),
                             self._MASTERWORK_PRICE_CONFLICTS[key], name)
            return
        if key == 'bolts, repeating crossbow (50)':
            self.assertNotIn(key, by_name)  # No typed repeating-crossbow bolt row.
            return
        self.assertIn(key, by_name, name)
        self.assertEqual(by_name[key]['priceCp'], cell_cp, name)

    def test_specific_item_market_cells_agree_with_the_typed_prices(self):
        prices = _core()['inventory']['magicItemCreation']['pricing']['specificItemsById']
        by_name = {self._footnote_free(entry['name']).casefold(): entry
                   for entry in prices.values()}
        checked = 0
        for group in ('Specific Weapons', 'Specific Armors', 'Specific Shields'):
            for row in _table(group, self.tables)['rows']:
                cells = row['cells']
                if len(cells) < 3:
                    continue
                name, price_cell = cells[-2], cells[-1]
                entry = by_name[self._footnote_free(name).casefold()]
                self.assertEqual(entry['marketPriceCp'], price_to_cp(price_cell),
                                 f'{group}: {name}')
                checked += 1
        self.assertEqual(checked, 54)

    def test_canon_table_readers_agree_on_shared_tables(self):
        lines = SOURCE.read_text(encoding='utf-8').splitlines()
        blocks = {table['name']: table for table in block_tables(lines)}
        for tier in ('Minor', 'Medium', 'Major'):
            name = f'{tier} Wondrous Items'
            generic = list(heading_rows(lines, f'Table: {name}'))
            block = [(row['line'], row['cells']) for row in blocks[name]['rows']]
            self.assertEqual(generic, block, name)
            self.assertTrue(block, name)

    def test_seeded_mundane_items_resolve_nested_weapon_and_gear_tables(self):
        result = generate_treasure(3, rng=random.Random(0))
        items = result['items']['items']
        self.assertEqual(items[0]['item'], 'Masterwork studded leather')
        self.assertEqual(items[0]['size'], 'Medium')
        self.assertEqual(items[0]['baseItemId'], 'armor:studded-leather')
        self.assertEqual(items[0]['priceCp'], 17500)
        self.assertEqual(items[1]['item'], 'Lock, simple')
        self.assertEqual(items[1]['totalMarketPriceGp'], 20)
        self.assertEqual(items[1]['coreItemId'], 'gear:lock-very-simple')
        self.assertEqual(items[1]['priceCp'], 2000)
        self.assertEqual(items[2]['item'], 'Shortspear, masterwork')
        self.assertEqual(items[2]['baseItemId'], 'weapon:shortspear')
        self.assertEqual(items[2]['priceCp'], 30100)
        self.assertEqual(items[2]['marketPrice'], '301 gp')
        self.assertFalse(any(item['followUpRequired'] for item in items))

    def test_every_magic_category_roll_resolves_to_a_source_table(self):
        for tier in ('minor', 'medium', 'major'):
            for roll in range(1, 101):
                with self.subTest(tier=tier, roll=roll):
                    result = _magic_item(tier, SequenceRng([roll] + [1] * 20), self.tables)
                    self.assertTrue(result['category'])
                    self.assertTrue(result['item'])
                    self.assertIn('source', result)
                    self.assertFalse(result.get('followUpRequired', False), result)

    def test_major_scroll_boundary_and_coverage(self):
        for roll in range(1, 101):
            _pick('Scroll Spell Levels', roll, 'Major', self.tables)
        for roll, expected in [(85, 7), (86, 8), (94, 8), (95, 8), (96, 9), (100, 9)]:
            with self.subTest(roll=roll):
                item = _magic_item('major', SequenceRng([50, 10, 1, roll, 1]), self.tables)
                self.assertEqual(item['spells'][0]['level'], expected)
                self.assertFalse(item['followUpRequired'])

    def test_value_table_and_above_twentieth_level_additions(self):
        self.assertEqual(treasure_value(20)['valueGp'], 80_000)
        self.assertEqual(treasure_value(21)['additionalMajorItems'], 1)
        self.assertEqual(treasure_value(30)['additionalMajorItems'], 42)

    def test_padded_epic_cells_are_accepted(self):
        self.assertEqual(read_above_twentieth(['21st \t +1 \n']), {'21st': 1})

    def test_typed_treasure_section_matches_the_canon_corpus(self):
        typed = _core()['treasure']
        self.assertEqual(typed['source']['file'], 'TREASURE TABLES.txt')
        lines = SOURCE.read_text(encoding='utf-8').splitlines()
        self.assertEqual(typed['tables'], block_tables(lines))
        self.assertEqual(typed['aboveTwentiethLevelByLevel'], read_above_twentieth(lines))
        canon_spells = read_spell_tables(lines)
        self.assertEqual(set(typed['spellTablesByKey']), set(canon_spells))
        for key, canon in canon_spells.items():
            typed_rows = typed['spellTablesByKey'][key]
            self.assertEqual(typed_rows['name'], canon['name'])
            self.assertEqual(typed_rows['headers'], canon['headers'])
            self.assertEqual([(r['cells'], r['line']) for r in typed_rows['rows']],
                             [(r['cells'], r['line']) for r in canon['rows']])

    def test_baked_average_results_match_the_canon_rows(self):
        typed = _core()['treasure']
        block = next(t for t in typed['tables'] if t['name'] == 'Average Treasure Results')
        self.assertEqual(typed['averageResultsByLabelId'],
                         average_results(block))
        major = typed['averageResultsByLabelId'][normalize_name('Major magic item')]
        self.assertEqual(major['averageGp'], 40000)

    def test_baked_catalogue_matches_equal_the_reference_matcher(self):
        core = _core()
        typed = core['treasure']
        inventory = core['inventory']
        items = inventory['itemsById']
        wondrous = inventory['wondrousItemTables']['rowsById']
        accessory = inventory['magicAccessoryTables']['tablesById']
        queries = core_queries(typed['tables'])
        self.assertEqual(set(typed['coreItemMatchesByQueryId']), set(queries))
        for query_id, hint in queries.items():
            found = match_core_item(hint['name'], category=hint['category'], tier=hint['tier'],
                                    items=items, wondrous_rows=wondrous,
                                    accessory_tables=accessory)
            expected = ({'outcome': 'match', 'rowId': found[0]} if found
                        else {'outcome': 'no-match'})
            self.assertEqual(typed['coreItemMatchesByQueryId'][query_id], expected, query_id)

    def test_baked_stock_matches_equal_the_reference_matcher(self):
        core = _core()
        typed = core['treasure']
        items = core['inventory']['itemsById']
        queries = stock_queries(typed['tables'])
        self.assertEqual(set(typed['stockMatchesByQueryId']), set(queries))
        for query_id, hint in queries.items():
            field, item_id, detail = match_stock(hint['name'], set(hint['kinds']),
                                                 hint['priceGp'], items=items)
            if field == 'itemChoices':
                expected = {'outcome': 'choices', 'choices': detail}
            elif field:
                expected = {'outcome': 'match', 'field': field, 'itemId': item_id}
            else:
                expected = {'outcome': 'no-match'}
            self.assertEqual(typed['stockMatchesByQueryId'][query_id], expected, query_id)

    def test_typed_goods_catalogue_matches_the_intake_sidecar(self):
        from tools.treasure_tables import goods_catalogue
        typed = _core()['treasure']['goodsCatalogue']
        intake = goods_catalogue()
        self.assertEqual(typed['source']['file'], 'tools/treasure_goods.json')
        self.assertEqual(set(typed['gemNamesByBand']), set(intake['Gems']))
        for band, names in intake['Gems'].items():
            self.assertEqual(typed['gemNamesByBand'][band], names)
        self.assertEqual(set(typed['embellishmentsById']), set(intake['Embellishments']))
        for key, profile in intake['Embellishments'].items():
            self.assertEqual(typed['embellishmentsById'][key], profile)
        self.assertEqual(set(typed['artDesignsByBand']), set(intake['Art Objects']))
        calibrated = 0
        for band, entries in intake['Art Objects'].items():
            typed_entries = typed['artDesignsByBand'][band]
            self.assertEqual(len(typed_entries), len(entries))
            for typed_entry, entry in zip(typed_entries, entries):
                if 'primaryMaterialsByCategory' in entry:
                    value = expected_material_percent(entry['primaryMaterialsByCategory'])
                    self.assertEqual(typed_entry.get('materialCalibration'),
                                     {'numerator': value.numerator, 'denominator': value.denominator})
                    stripped = {k: v for k, v in typed_entry.items()
                                if k != 'materialCalibration'}
                    self.assertEqual(stripped, entry)
                    calibrated += 1
                else:
                    self.assertEqual(typed_entry, entry)
        self.assertGreater(calibrated, 200)

    def test_baked_spell_rows_carry_item_ids_and_prices(self):
        core = _core()
        typed = core['treasure']['spellTablesByKey']
        stock = core['inventory']['magicAccessoryTables']['tablesById']
        priced_rows = 0
        for key, table in typed.items():
            spell_type, level = key.split('-')
            canonical = {(row.get('spellLevel'), normalize_name(row['name'])): row
                         for row in stock[f'{spell_type}-scrolls']['rowsById'].values()}
            for row in table['rows']:
                entry = canonical.get((int(level), normalize_name(row['cells'][1])))
                if entry is not None and entry.get('priceCp') is not None:
                    self.assertEqual(row.get('priceCp'), entry['priceCp'], row['line'])
                    priced_rows += 1
                else:
                    self.assertNotIn('priceCp', row, row['line'])
        self.assertGreater(priced_rows, 500)

    def test_treasure_value_reports_base_and_expected_major_item_value(self):
        value = treasure_value(30, self.tables)
        self.assertEqual(value['baseValueGp'], 80000)
        self.assertEqual(value['majorItemAverageGp'], 40000)
        self.assertEqual(value['additionalMajorItems'], 42)
        self.assertEqual(value['additionalMajorItemsValueGp'], 42 * 40000)
        self.assertEqual(value['valueGp'], 80000 + 42 * 40000)
        self.assertEqual(treasure_value(21, self.tables)['valueGp'], 120000)
        self.assertEqual(treasure_value(5, self.tables)['valueGp'], 1600)

    def test_epic_results_label_the_item_block_and_report_extra_count(self):
        result = generate_treasure(21, rng=SequenceRng([1, 1, 1, 76, 100]))
        self.assertEqual(result['items']['kind'], 'magic')
        self.assertEqual(result['items']['tier'], 'major')
        self.assertEqual(result['items']['extraMajorItems'], 1)
        self.assertEqual(result['treasureValue']['baseValueGp'], 80000)
        self.assertEqual(result['treasureValue']['valueGp'], 120000)
        self.assertFalse(result['followUpRequired'])

    def test_goods_report_total_base_value(self):
        seen = False
        for seed in range(20):
            goods = generate_treasure(3, rng=random.Random(seed))['goods']
            if goods.get('items'):
                seen = True
                self.assertEqual(goods['totalBaseValueGp'],
                                 sum(item['baseValueGp'] for item in goods['items']))
                self.assertEqual(goods['totalValueCp'],
                                 sum(item['valueCp'] for item in goods['items']))
        self.assertTrue(seen)

    def test_scrolls_expose_catalogue_prices_and_single_spell_core_item(self):
        scroll = _scroll_item('minor', SequenceRng([1, 1, 1, 1]), self.tables)
        self.assertEqual(scroll['spellCount'], 1)
        self.assertEqual(scroll['priceCp'], scroll['spells'][0]['priceCp'])
        self.assertTrue(scroll['priceCp'] > 0)
        gp, sp = divmod(scroll['priceCp'], 100)
        expected = f'{gp:,} gp' + (f' {sp} sp' if sp else '')
        self.assertEqual(scroll['marketPrice'], expected)
        self.assertEqual(scroll['coreItemId'], scroll['spells'][0]['itemId'])
        self.assertFalse(scroll['followUpRequired'])

    def test_table_duplicate_definitions_reject_conflicting_content(self):
        first = {'name': 'Bogus', 'headers': ['d%'], 'rows': [{'cells': ['01–100'], 'line': 1}]}
        same = {'name': 'Bogus', 'headers': ['d%'], 'rows': [{'cells': ['01–100'], 'line': 9}]}
        conflict = {'name': 'Bogus', 'headers': ['d%'], 'rows': [{'cells': ['01–90'], 'line': 9}]}
        self.assertEqual(_table('Bogus', [first, same]), first)
        with self.assertRaises(ValueError):
            _table('Bogus', [first, conflict])

    def test_every_mundane_source_name_resolves_or_is_flagged(self):
        rows = _table('Mundane Items', self.tables)['rows']
        unresolved = []
        choices = {}
        category = None
        for row in rows:
            cells = row['cells']
            text = cells[-1]
            if text == 'Alchemical item':
                category = 'alch'
                continue
            if text.startswith('Armor (roll'):
                category = 'armor'
                continue
            if text in ('Weapons', 'Tools and gear'):
                category = 'weapons' if text == 'Weapons' else 'gear'
                continue
            if text in ('Darkwood', 'Masterwork shield'):
                category = 'darkwood' if text == 'Darkwood' else 'mwshield'
                continue
            price = (re.search(r', ([\d,]+) gp each\)', text)
                     or re.search(r'\(([\d,]+) gp\)', text))
            price_gp = int(price[1].replace(',', '')) if price else None
            if category in ('darkwood', 'mwshield'):
                prefix = 'Darkwood' if category == 'darkwood' else 'Masterwork'
                name = f'{prefix} {text}'.partition(' (')[0]
                kinds = {'armor', 'shield'}
            elif category in ('alch', 'gear'):
                name = text.partition(' (')[0]
                kinds = {'gear'}
            elif category == 'armor':
                name = text.partition(' (')[0]
                kinds = {'armor', 'shield'}
            else:
                continue
            field, item_id, detail = _stock_lookup(name, kinds, price_gp)
            if field is None:
                unresolved.append(name)
            elif field == 'itemChoices':
                choices[name] = [choice['itemId'] for choice in detail]
        self.assertEqual(sorted(unresolved), [])
        self.assertEqual(choices, {})

    def test_every_weapon_source_name_resolves_or_is_flagged(self):
        unresolved = []
        choices = {}
        for group in ('Common Melee Weapons', 'Uncommon Weapons', 'Common Ranged Weapons'):
            rows = _table(group, self.tables)['rows']
            index = 0
            while index < len(rows):
                cells = rows[index]['cells']
                index += 1
                if len(cells) < 3:
                    continue
                name = cells[1]
                if name.startswith('Ammunition'):
                    while index < len(rows) and len(rows[index]['cells']) >= 4 \
                            and not rows[index]['cells'][0]:
                        name = rows[index]['cells'][2]
                        index += 1
                        self._lookup_weapon(name, unresolved, choices)
                    continue
                if not re.match(r'^\d', cells[0] or ''):
                    continue
                self._lookup_weapon(name, unresolved, choices)
        self.assertEqual(sorted(unresolved), [])
        self.assertEqual(choices,
                         {'Crossbow, repeating': ['weapon:crossbow-repeating-heavy',
                                                  'weapon:crossbow-repeating-light']})

    def _lookup_weapon(self, name, unresolved, choices):
        name = re.sub(r'(?<=\D)\d+$', '', name).strip()  # Source footnote digits.
        field, item_id, detail = _stock_lookup(f'{name}, masterwork',
                                               {'weapon', 'ammunition'}, None)
        if field is None:
            unresolved.append(name)
        elif field == 'itemChoices':
            choices[name] = [choice['itemId'] for choice in detail]
        else:
            self.assertIsNotNone(item_id)

    def test_epic_levels_add_major_items_even_without_base_items(self):
        for level, count in enumerate((1, 2, 4, 6, 9, 12, 17, 23, 31, 42), 21):
            with self.subTest(level=level):
                result = generate_treasure(level, rng=SequenceRng([1, 1, 1] + [76, 100] * count))
                self.assertEqual(result['items']['extraMajorItems'], count)
                self.assertEqual([i['tier'] for i in result['items']['items']], ['major'] * count)
                self.assertFalse(result['followUpRequired'])
        result = generate_treasure(21, rng=SequenceRng([1, 1, 26, 1, 69, 1, 76, 100]))
        self.assertNotIn('tier', result['items'])
        self.assertEqual([i['tier'] for i in result['items']['items']], ['medium', 'major'])

    def test_wands_never_borrow_another_catalogues_id_or_price(self):
        table = _core()['inventory']['magicAccessoryTables']['tablesById']['wands']
        wand_ids = {row['itemId'] for row in table['rowsById'].values()}
        for tier, category in [('minor', 82), ('medium', 69), ('major', 76)]:
            for roll in range(1, 101):
                with self.subTest(tier=tier, roll=roll):
                    item = _magic_item(tier, SequenceRng([category, roll]), self.tables)
                    self.assertIn(item['coreItemId'], wand_ids)
                    self.assertEqual(item['marketPrice'], item['priceText'])
                    self.assertFalse(item['followUpRequired'])
        daze = _magic_item('minor', SequenceRng([82, 52]), self.tables)
        stock = _core()['inventory']['itemsById'][daze['coreItemId']]
        self.assertEqual(stock['family'], 'wand')
        self.assertEqual(stock['itemUse']['spellId'], 'daze-monster')
        wand = _magic_item('minor', SequenceRng([82, 1]), self.tables)
        self.assertEqual(wand['coreItemId'], 'magic:wands:detect-magic')
        self.assertEqual(wand['priceCp'], 37500)

    def test_treasure_catalogue_and_prose_prices_agree(self):
        for tier, dice, price in [('medium', [66, 16], 28500), ('major', [56, 4], 28500),
                                  ('medium', [84, 22], 9600), ('medium', [84, 88], 25800),
                                  ('major', [81, 72], 95800), ('medium', [84, 29], 10000),
                                  ('minor', [92, 94], 6600)]:
            with self.subTest(dice=dice):
                item = _magic_item(tier, SequenceRng(dice), self.tables)
                self.assertEqual(item['marketPrice'], f'{price:,} gp')
                self.assertEqual(item['priceCp'], price * 100)
                self.assertFalse(item['followUpRequired'])
                self.assertIn('inventory.itemsById/' + item['coreItemId'], _core()['ruleTooltips']['byId'])

    def test_conflicting_price_is_not_silently_imported(self):
        with patch('tools.treasure._core_item', return_value={'itemId': 'example', 'priceText': '1 gp'}):
            staff = _magic_item('medium', SequenceRng([66, 16]), self.tables)
        self.assertEqual(staff['marketPrice'], '28,500 gp')
        self.assertEqual(staff['followUpReason'], 'conflicting-catalogue-price')
        self.assertNotIn('priceCp', staff)

    def test_wondrous_rolls_have_300_distinct_matches_not_the_talisman(self):
        ids = set()
        for tier, category in [('minor', 92), ('medium', 84), ('major', 81)]:
            for roll in range(1, 101):
                item = _magic_item(tier, SequenceRng([category, roll]), self.tables)
                self.assertFalse(item['followUpRequired'], item)
                ids.add(item['coreItemId'])
        self.assertEqual(len(ids), 300)
        catalogue = _core()['inventory']['wondrousItemTables']['rowsById']
        self.assertEqual({r['itemId'] for r in catalogue.values()} - ids,
                         {catalogue['talisman-of-the-sphere']['itemId']})

    def test_quickness_manual_preserves_each_bonus(self):
        for bonus, roll in enumerate([97, 42, 65, 81, 90], 1):
            tier, category = ('medium', 84) if bonus == 1 else ('major', 81)
            item = _magic_item(tier, SequenceRng([category, roll]), self.tables)
            self.assertEqual(item['coreItemId'], f'magic:wondrous:manual-of-quickness-in-action-{bonus}')

    def test_alternatives_use_distinct_stock_ids_without_guessing(self):
        potion = _magic_item('minor', SequenceRng([10, 79]), self.tables)
        self.assertEqual([c['form'] for c in potion['itemChoices']], ['potion', 'oil'])
        self.assertTrue(potion['followUpRequired'])
        self.assertNotIn('coreItemId', potion)
        scroll = _magic_item('minor', SequenceRng([47, 1, 1, 10, 67]), self.tables)
        choices = scroll['spells'][0]['itemChoices']
        self.assertEqual(len({c['itemId'] for c in choices}), 4)
        self.assertEqual({c['spellId'] for c in choices},
                         {'protection-from-' + a for a in ('chaos', 'evil', 'good', 'law')})

    def test_meld_ring_is_not_an_elemental_command_ring(self):
        for tier, category, rolls in [('medium', 31, range(96, 99)), ('major', 26, range(33, 37))]:
            for roll in rolls:
                ring = _magic_item(tier, SequenceRng([category, roll]), self.tables)
                self.assertEqual(ring['coreItemId'], 'magic:rings:meld-into-stone')
                self.assertEqual(ring['priceCp'], 2700000)
                self.assertFalse(ring['followUpRequired'])

    def test_equipment_totals_include_base_and_specific_prices(self):
        for dice, price in [([5, 1, 1, 1], '2,302 gp'), ([5, 86, 1], '132 gp'),
                            ([1, 1, 1], '1,165 gp'), ([5, 1, 81, 1, 1], '2,302 gp 5 sp')]:
            item = _magic_item('minor', SequenceRng(dice), self.tables)
            self.assertEqual(item['marketPrice'], price)
            self.assertEqual(item['details']['marketPrice'], price)

    def test_mundane_shield_keeps_parent_modifier_and_leaf_source(self):
        item = _mundane_item(SequenceRng([18, 1, 91, 1]), self.tables)
        self.assertEqual(item['item'], 'Masterwork Buckler')
        self.assertEqual((item['source']['parentLine'], item['source']['line']), (206, 207))

    def test_ability_table_follows_final_type_and_directives_expand(self):
        for dice, abilities in [([1, 92, 1, 1, 1], ['Arrow catching']),
                                ([1, 92, 61, 1, 1], ['Glamered']),
                                ([5, 91, 71, 13, 1, 13], ['Distance']),
                                ([5, 91, 1, 1, 91, 1, 1, 1, 11], ['Bane', 'Defending']),
                                ([5, 91, 1, 1, 1, 100, 100, 1, 11, 18], ['Bane', 'Defending', 'Flaming']),
                                ([5, 91, 1, 42, 1, 57, 11], ['Defending'])]:
            with self.subTest(dice=dice):
                item = _magic_item('minor', SequenceRng(dice), self.tables)
                self.assertEqual(item['details']['specialAbilities'], abilities)
                self.assertTrue(item['followUpRequired'])
                self.assertIsNone(item['marketPrice'])

    def test_weapon_bonus_limit_rerolls_overflow(self):
        # +5, Speed (+3), then Brilliant energy (+4) must reroll before Holy (+2).
        dice = [11, 64, 1, 1, 39, 91, 79, 84, 60]
        result = _magic_item('major', SequenceRng(dice), self.tables)
        self.assertEqual(result['details']['specialAbilities'], ['Speed', 'Holy'])

    def test_nested_ability_rolls_are_bounded(self):
        item = _magic_item('minor', SequenceRng([1, 92, 1, 1] + [100] * 64), self.tables)
        self.assertEqual(item['followUpReason'], 'ability-roll-limit')
        self.assertEqual(item['details']['specialAbilities'], [])

    def test_scroll_choice_reaches_dm_preview_tooltip(self):
        result = generate_treasure(1, rng=SequenceRng([1, 1, 96, 47, 1, 1, 10, 67]))
        self.assertTrue(result['followUpRequired'])
        self.assertEqual(result['items']['items'][0]['followUpReason'], 'unresolved-scroll-spell')
        rows = tooltip(_core(), 'treasure-preview', result)['rows']
        self.assertIn({'label': 'Follow up required', 'value': True}, rows)
        self.assertEqual(tooltip(_core(), 'treasure-preview')['rows'], [])

    def test_level_validation_and_table_roll_validation(self):
        for invalid in (0, 31, True, 2.5):
            with self.subTest(level=invalid), self.assertRaises(ValueError):
                generate_treasure(invalid)
        with self.assertRaises(ValueError):
            _pick('Gems', 101, 'd%', self.tables)
        overlap = [{'name': 'Example', 'headers': ['d%'], 'rows': [
            {'cells': ['01–95'], 'line': 1}, {'cells': ['94–100'], 'line': 2}]}]
        with self.assertRaisesRegex(ValueError, 'Ambiguous roll 95'):
            _pick('Example', 95, 'd%', overlap)


if __name__ == '__main__':
    unittest.main()
