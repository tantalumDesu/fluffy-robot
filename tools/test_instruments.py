"""The chime of interruption — the strike transaction and its windows.

Canon (WONDROUS ITEMS.txt): the chime can be struck once every 10 minutes,
its resonant tone lasts for 3 full minutes, and while resonating no spell
requiring a verbal component can be cast within 30 feet unless the caster
makes a Concentration check (DC 15 + the spell's level). The machine gates
the cooldown against the game clock (the last strike recorded on the
item's state) and records the resonance window and its field facts; the
silencing stays caller-side. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.instruments import strike_chime
from tools.item_custody import add_item, move_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(slug='chime-of-interruption', actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


class ChimeTypingTest(unittest.TestCase):
    """The chime types with its stated windows; unsupported chimes do not."""

    def test_the_profile(self):
        item = ITEMS['magic:wondrous:chime-of-interruption']
        self.assertEqual(item['resolution'], 'supported-workflow')
        profile = item['chimeInterruptionProfile']
        self.assertEqual((profile['cooldownMinutes'], profile['resonanceMinutes']),
                         (10, 3))
        self.assertEqual(profile['radiusFt'], 30)
        self.assertEqual(profile['concentrationDCBase'], 15)
        self.assertTrue(profile['concentrationDCPlusSpellLevel'])
        self.assertIn('no spell requiring a verbal component', profile['gateText'])
        self.assertIn('DC 15 + the spell’s level', profile['gateText'])

    def test_the_chime_of_opening_has_no_strike_machine(self):
        self.assertEqual(ITEMS['magic:wondrous:chime-of-opening']['resolution'],
                         'supported-workflow')
        self.assertNotIn('chimeInterruptionProfile', ITEMS['magic:wondrous:chime-of-opening'])


class ChimeStrikeTest(unittest.TestCase):
    """The strike transaction: cooldown gated, resonance window recorded."""

    def strike(self, seconds=9000, attempt_id='strike-1', slug='chime-of-interruption',
               **overrides):
        inventory, key = carry(slug)
        facts = dict(confirmed_action='standard')
        facts.update(overrides)
        return strike_chime(CORE, inventory, clock(seconds), 'hero', key,
                            attempt_id=attempt_id, **facts), key

    def test_the_first_strike_resonates(self):
        (inventory, spent, receipt), key = self.strike()
        self.assertEqual(receipt['status'], 'resonating')
        self.assertEqual(receipt['struckAtSeconds'], 9000)
        self.assertEqual(receipt['resonatesUntilSeconds'], 9000 + 180)
        self.assertEqual(receipt['cooldownUntilSeconds'], 9000 + 600)
        self.assertEqual(receipt['radiusFt'], 30)
        self.assertEqual(receipt['gate']['concentrationDCBase'], 15)
        self.assertTrue(receipt['gate']['concentrationDCPlusSpellLevel'])
        state = inventory['itemsByInstanceId'][key]['state']['chimeState']
        self.assertEqual(state['lastStruckSeconds'], 9000)
        self.assertEqual(state['lastResonatedUntilSeconds'], 9180)
        self.assertIn('strike-1', inventory['resolvedItemUses'])

    def test_the_ten_minute_cooldown_gates(self):
        (inventory, spent, receipt), key = self.strike()
        with self.assertRaisesRegex(ValueError, 'struck 100 seconds ago'):
            strike_chime(CORE, inventory, clock(9100), 'hero', key,
                         attempt_id='strike-2', confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'once every 10 minutes'):
            strike_chime(CORE, inventory, clock(9599), 'hero', key,
                         attempt_id='strike-2', confirmed_action='standard')
        inventory, spent, receipt = strike_chime(CORE, inventory, clock(9600), 'hero',
                                                 key, attempt_id='strike-2',
                                                 confirmed_action='standard')
        self.assertEqual(receipt['struckAtSeconds'], 9600)
        self.assertEqual(receipt['resonatesUntilSeconds'], 9780)

    def test_the_gates(self):
        with self.assertRaisesRegex(ValueError, 'A supported chime is required'):
            self.strike(slug='chime-of-opening')
        with self.assertRaisesRegex(ValueError, 'Confirm the action spent striking'):
            self.strike(confirmed_action=None)
        inventory, key = carry()
        inventory = move_item(CORE, inventory, key, dict(kind='world', locationId='camp'),
                              access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'carried by the striking actor'):
            strike_chime(CORE, inventory, clock(), 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')
        inventory, key = carry()
        not_my_turn, _ = start_next_turn(new_encounter(['ally', 'hero']))
        with self.assertRaisesRegex(ValueError, 'Not the striking actor'):
            strike_chime(CORE, inventory, not_my_turn, 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')
        inventory, spent, receipt = strike_chime(CORE, inventory, clock(), 'hero', key,
                                                 attempt_id='strike-1',
                                                 confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            strike_chime(CORE, inventory, clock(9600), 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')


if __name__ == '__main__':
    unittest.main()
