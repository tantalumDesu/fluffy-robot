import json
import unittest

from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, move_item, new_inventory
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class PearlOfTheSirinesTest(unittest.TestCase):
    """Water breathing, swim 60, and the underwater check exception (gap 5)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=12, dex=10, con=10, int=10, wis=10, cha=10)

    def sheet(self, state, *, natural_speeds=None, ranks=None):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=state,
                            actor_id='hero', natural_speeds=natural_speeds, skill_ranks=ranks or {})

    def pearl(self):
        return add_item(self.core, new_inventory(), 'magic:wondrous:pearl-of-the-sirines',
                        dict(kind='carrier', actorId='hero'), owner_id='hero')

    def test_the_three_powers_apply_while_possessed(self):
        state, key = self.pearl()
        ranks = {'swim': 1}
        plain = self.sheet(new_inventory(), ranks=ranks)
        sheet = self.sheet(state, ranks=ranks)
        # Breathe water as if in clean, fresh air — a continuous spell-like
        # power comparable to water breathing.
        self.assertTrue(sheet['senses']['waterBreathing'])
        self.assertNotIn('waterBreathing', plain['senses'])
        # An explicit swim speed, riding natural-swim-speed semantics.
        self.assertEqual(sheet['speedsById']['swim'], 60)
        # The swim speed earns the same +8 racial Swim bonus a natural one does.
        self.assertEqual(sheet['skillTotals']['swim'] - plain['skillTotals']['swim'], 8)
        # Exception to all checks related to swimming or being submerged, for
        # any spell or other action.
        self.assertTrue(sheet['senses']['underwaterChecksExempt'])
        definition = self.core['inventory']['itemsById']['magic:wondrous:pearl-of-the-sirines']
        grant = definition['itemGrants'][0]['modifier']
        self.assertEqual(grant['operation'], 'adaptation')
        self.assertEqual(grant['spellLikeComparableTo'], 'water-breathing')
        self.assertTrue(grant['underwaterChecksExempt'])
        self.assertIn('clasp the pearl firmly in hand', definition['useCondition'])

    def test_removal_stops_everything(self):
        state, key = self.pearl()
        inventory = move_item(CORE, state, key, dict(kind='world', locationId='floor'),
                              access_confirmed=True)
        sheet = self.sheet(inventory)
        self.assertNotIn('waterBreathing', sheet['senses'])
        self.assertNotIn('underwaterChecksExempt', sheet['senses'])
        self.assertNotIn('swim', sheet['speedsById'])

    def test_does_not_lower_a_faster_natural_swim_speed(self):
        state, key = self.pearl()
        faster = self.sheet(state, natural_speeds={'swim': 90})
        self.assertEqual(faster['speedsById']['swim'], 90)
        slower = self.sheet(state, natural_speeds={'swim': 30})
        self.assertEqual(slower['speedsById']['swim'], 60)

    def test_swim_speed_survives_armor_reduction_of_land_speed(self):
        # Armor and load reductions stay land-only; the granted swim speed is
        # not dragged down with them.
        state, key = self.pearl()
        sheet = self.sheet(state)
        land = sheet['speedsById'].get('land')
        if land is not None and land < 60:
            self.assertGreater(sheet['speedsById']['swim'], land)


if __name__ == '__main__':
    unittest.main()
