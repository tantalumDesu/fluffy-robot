import random
import unittest

from tools.treasure import (_magic_item, _pick, _tables, generate_treasure, treasure_value)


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
        rng = SequenceRng([60, 100, 96, 2, 3, 100, 2, 3, 92, 10])
        result = generate_treasure(1, rng=rng)
        self.assertEqual(result['coins']['amount'], 50)
        self.assertEqual(result['coins']['denomination'], 'gp')
        self.assertEqual(result['coins']['valueCp'], 5_000)
        self.assertEqual(result['goods']['items'][0]['valueGp'], 5_000)
        self.assertEqual(result['items']['items'][0]['category'], 'Wondrous items')
        self.assertEqual(result['items']['items'][0]['item'], 'Elixir of vision')
        self.assertEqual(result['items']['items'][0]['coreItemId'], 'magic:wondrous:elixir-of-vision')
        self.assertFalse(result['items']['items'][0]['followUpRequired'])

    def test_scroll_spells_resolve_to_canonical_core_item_ids(self):
        # Minor scroll, arcane, one spell, cantrip-level roll, first arcane cantrip.
        result = _magic_item('minor', SequenceRng([47, 1, 1, 1, 1]), self.tables)
        self.assertEqual(result['category'], 'Scrolls')
        self.assertEqual(result['spells'][0]['name'], 'acid splash')
        self.assertEqual(result['spells'][0]['itemId'], 'magic:arcane-scrolls:0:acid-splash')
        self.assertFalse(result['followUpRequired'])

    def test_seeded_mundane_items_resolve_nested_weapon_and_gear_tables(self):
        result = generate_treasure(3, rng=random.Random(0))
        self.assertEqual(result['items']['kind'], 'mundane')
        items = result['items']['items']
        self.assertEqual(items[0]['item'], 'Masterwork studded leather')
        self.assertEqual(items[0]['size'], 'Medium')
        self.assertEqual(items[1]['item'], 'Lock, simple')
        self.assertEqual(items[1]['totalMarketPriceGp'], 20)
        self.assertEqual(items[2]['item'], 'Shortspear, masterwork')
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

    def test_ambiguous_source_range_is_returned_for_manual_follow_up(self):
        result = _magic_item('major', SequenceRng([50, 10, 1, 95]), self.tables)
        self.assertEqual(result['category'], 'Scrolls')
        self.assertTrue(result['followUpRequired'])
        self.assertEqual(result['followUpReason'], 'overlapping-source-roll-ranges')

    def test_value_table_and_above_twentieth_level_additions(self):
        self.assertEqual(treasure_value(20)['valueGp'], 80_000)
        self.assertEqual(treasure_value(21)['additionalMajorItems'], 1)
        self.assertEqual(treasure_value(30)['additionalMajorItems'], 42)

    def test_level_validation_and_table_roll_validation(self):
        for invalid in (0, 31, True, 2.5):
            with self.subTest(level=invalid), self.assertRaises(ValueError):
                generate_treasure(invalid)
        with self.assertRaises(ValueError):
            _pick('Gems', 101, 'd%', self.tables)
        for roll in (94, 95):
            with self.subTest(roll=roll), self.assertRaisesRegex(ValueError, f'Ambiguous roll {roll}'):
                _pick('Scroll Spell Levels', roll, 'Major', self.tables)


if __name__ == '__main__':
    unittest.main()
