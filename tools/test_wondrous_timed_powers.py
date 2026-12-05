import json
import unittest

from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, move_item, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.magic_item_use import (active_wondrous_effects, use_wondrous_timed_power)
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class TimedSpellEquivalentPowerTest(unittest.TestCase):
    """Boots of speed (typed haste) and winged boots (typed fly) activate."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=14, dex=12, con=12, int=10, wis=10, cha=10)

    def boots(self, item_id, slot='feet'):
        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:' + item_id,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(self.core, state, 'hero', key, slotId=slot), key

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_boots_of_speed_pool_rounds_per_day(self):
        state, key = self.boots('boots-of-speed')
        enc = self.turn()
        inventory, spent, effect, receipt = use_wondrous_timed_power(
            self.core, state, enc, 'hero', key, attempt_id='b1', duration=6, day_id=1,
            confirmed_action='free')
        self.assertEqual((receipt['spellId'], receipt['unit'], receipt['duration']),
                         ('haste', 'round', 6))
        self.assertEqual(receipt['usage'], dict(dayId=1, consumed=6, uses=1))
        # The activation is a free action (transcribed prose): the encounter
        # ledger still holds both standard and move actions.
        self.assertEqual((spent['actions']['standard'], spent['actions']['move']), (1, 1))
        # The compared spell's full typed effect set rides the sheet input.
        pairs = active_wondrous_effects(self.core, [effect], 'hero', dict(gameSeconds=0))
        self.assertEqual([(e['operation'], e.get('statId')) for e, _ in pairs],
                         [('modifier', 'attack'), ('modifier', 'ac'), ('modifier', 'save:ref'),
                          ('extra-full-attack-attack', None), ('movement-enhancement', None)])
        # Non-consecutive uses draw the same pool.
        inventory, _, _, receipt = use_wondrous_timed_power(
            self.core, inventory, enc, 'hero', key, attempt_id='b2', duration=4, day_id=1,
            confirmed_action='free')
        self.assertEqual(receipt['usage'], dict(dayId=1, consumed=10, uses=2))
        with self.assertRaisesRegex(ValueError, 'daily budget'):
            use_wondrous_timed_power(self.core, inventory, enc, 'hero', key, attempt_id='b3',
                                     duration=1, day_id=1, confirmed_action='free')
        # Next day the pool resets.
        inventory, _, _, receipt = use_wondrous_timed_power(
            self.core, inventory, enc, 'hero', key, attempt_id='b4', duration=10, day_id=2,
            confirmed_action='free')
        self.assertEqual(receipt['usage'], dict(dayId=2, consumed=10, uses=1))
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            use_wondrous_timed_power(self.core, inventory, enc, 'hero', key, attempt_id='b5',
                                     duration=1, day_id=1, confirmed_action='free')

    def test_winged_boots_flights_capped_per_use(self):
        state, key = self.boots('boots-winged')
        enc = self.turn()
        with self.assertRaisesRegex(ValueError, 'at most 5'):
            use_wondrous_timed_power(self.core, state, enc, 'hero', key, attempt_id='w0',
                                     duration=6, day_id=1, confirmed_action='standard')
        inventory, spent, effect, receipt = use_wondrous_timed_power(
            self.core, state, enc, 'hero', key, attempt_id='w1', duration=5, day_id=1,
            confirmed_action='standard')
        self.assertEqual(receipt['spellId'], 'fly')
        self.assertTrue(receipt['noConcentrationRequired'])
        pairs = active_wondrous_effects(self.core, [effect], 'hero', dict(gameSeconds=0))
        fly = pairs[0][0]
        self.assertEqual((fly['operation'], fly['modeId'], fly['maneuverability']),
                         ('aerial-movement-mode', 'fly', 'good'))
        self.assertEqual(fly['normalSpeedFt'], 60)
        for expected_uses in (2, 3):
            inventory, _, _, receipt = use_wondrous_timed_power(
                self.core, inventory, enc, 'hero', key, attempt_id=f'w{expected_uses}',
                duration=1, day_id=1, confirmed_action='standard')
            self.assertEqual(receipt['usage']['uses'], expected_uses)
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            use_wondrous_timed_power(self.core, inventory, enc, 'hero', key, attempt_id='w4',
                                     duration=1, day_id=1, confirmed_action='standard')
        inventory, _, _, receipt = use_wondrous_timed_power(
            self.core, inventory, enc, 'hero', key, attempt_id='w5', duration=5, day_id=2,
            confirmed_action='standard')
        self.assertEqual(receipt['usage'], dict(dayId=2, consumed=5, uses=1))

    def test_activation_conditions(self):
        state, key = self.boots('boots-winged')
        enc = self.turn()
        # Not worn: refused.
        carried, carried_key = add_item(self.core, new_inventory(), 'magic:wondrous:boots-winged',
                                        dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'must be worn'):
            use_wondrous_timed_power(self.core, carried, enc, 'hero', carried_key, attempt_id='c1',
                                     duration=1, day_id=1, confirmed_action='standard')
        # Removed: the daily usage persists on the instance, and it can't
        # activate off the body.
        inventory, _, _, _ = use_wondrous_timed_power(self.core, state, enc, 'hero', key,
                                                      attempt_id='c2', duration=1, day_id=1,
                                                      confirmed_action='standard')
        dropped = move_item(self.core, inventory, key, dict(kind='world', locationId='floor'),
                            access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'must be worn'):
            use_wondrous_timed_power(self.core, dropped, enc, 'hero', key, attempt_id='c3',
                                     duration=1, day_id=1, confirmed_action='standard')
        # Boots of speed's prose action is a free action; anything else refuses.
        state2, key2 = self.boots('boots-of-speed')
        with self.assertRaisesRegex(ValueError, 'free action'):
            use_wondrous_timed_power(self.core, state2, enc, 'hero', key2, attempt_id='c4',
                                     duration=1, day_id=1, confirmed_action='standard')
        # Rage blocks command-word activations: the caller passes the rage
        # state-change record (or None).
        state3, key3 = self.boots('boots-winged')
        with self.assertRaisesRegex(ValueError, 'blocked while raging'):
            use_wondrous_timed_power(self.core, state3, enc, 'hero', key3, attempt_id='c5',
                                     duration=1, day_id=1, confirmed_action='standard',
                                     rage_state=dict(id='raging'))

    def test_sheet_projection_ends_at_expiry(self):
        state, key = self.boots('boots-of-speed')
        enc = self.turn()
        inventory, _, effect, receipt = use_wondrous_timed_power(
            self.core, state, enc, 'hero', key, attempt_id='e1', duration=6, day_id=1,
            confirmed_action='free')
        before = derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=new_inventory(),
                              actor_id='hero')
        active = active_wondrous_effects(self.core, [effect], 'hero', dict(gameSeconds=0))
        sheet = derive_sheet(self.core, self.history, 'human', self.scores,
                             inventory_state=new_inventory(), actor_id='hero',
                             active_effects=active)
        # Haste: +1 attack on every manufactured attack line.
        for line in sheet['attacks']:
            bare = next(l for l in before['attacks'] if l['itemId'] == line['itemId'])
            self.assertEqual(line['attackBonus'], bare['attackBonus'] + 1, line['itemId'])
        # After expiry the effect no longer applies.
        self.assertEqual(active_wondrous_effects(self.core, [effect], 'hero',
                                                dict(gameSeconds=receipt['expiry']['gameSeconds'] + 1)), [])


if __name__ == '__main__':
    unittest.main()
