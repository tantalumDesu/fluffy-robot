import json
import unittest

from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.magic_item_use import use_salve
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class GogglesOfNightTest(unittest.TestCase):
    """Darkvision rides a senses grant (audit gap 5)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)

    def sheet(self, state):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=state,
                            actor_id='hero')

    def test_darkvision_applies_when_worn(self):
        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:goggles-of-night',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        plain = self.sheet(new_inventory())
        self.assertNotIn('darkvisionFt', plain['senses'])
        self.assertNotIn('darkvisionFt', self.sheet(state)['senses'])
        worn = equip_item(self.core, state, 'hero', key, slotId='face')
        self.assertEqual(self.sheet(worn)['senses']['darkvisionFt'], 60)
        self.assertNotIn('darkvisionFt', self.sheet(unequip_item(worn, 'hero', key))['senses'])
        definition = self.core['inventory']['itemsById']['magic:wondrous:goggles-of-night']
        self.assertEqual(definition['pairedWear']['pieceCount'], 2)
        self.assertEqual(definition['itemGrants'][0]['modifier']['operation'], 'senses')

    def test_does_not_lower_a_higher_natural_rating(self):
        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:goggles-of-night',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        worn = equip_item(self.core, state, 'hero', key, slotId='face')
        sheet = derive_sheet(self.core, self.history, 'dwarf', self.scores, inventory_state=worn,
                             actor_id='hero')
        dwarf = derive_sheet(self.core, self.history, 'dwarf', self.scores, inventory_state=new_inventory(),
                             actor_id='hero')
        self.assertEqual(sheet['senses']['darkvisionFt'],
                         max(60, dwarf['senses'].get('darkvisionFt', 0)))


class RestorativeOintmentTest(unittest.TestCase):
    """Five applications, three prose modes, effects resolve caller-side."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def jar(self):
        return add_item(self.core, new_inventory(), 'magic:wondrous:restorative-ointment',
                        dict(kind='carrier', actorId='hero'), owner_id='hero')

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_five_applications_spend_down(self):
        state, key = self.jar()
        enc = self.turn()
        for expected in (4, 3, 2, 1, 0):
            inventory, spent, receipt = use_salve(self.core, state, enc, 'hero', key,
                                                  attempt_id=f'u{expected}', mode_id='cure-wounds',
                                                  delivery='apply', confirmed_action='standard')
            self.assertEqual(receipt['applicationsRemaining'], expected)
            self.assertEqual(receipt['spellEquivalent'], 'cure-light-wounds')
            self.assertEqual(receipt['cures'], '1d8+5')
            state = inventory
        with self.assertRaisesRegex(ValueError, 'no applications remaining'):
            use_salve(self.core, state, enc, 'hero', key, attempt_id='u9', mode_id='cure-wounds',
                      delivery='apply', confirmed_action='standard')

    def test_mode_and_delivery_must_match_the_prose(self):
        state, key = self.jar()
        enc = self.turn()
        with self.assertRaisesRegex(ValueError, 'Confirm a mode'):
            use_salve(self.core, state, enc, 'hero', key, attempt_id='m0', mode_id='bless',
                      delivery='apply', confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'Confirm a delivery'):
            use_salve(self.core, state, enc, 'hero', key, attempt_id='m1', mode_id='remove-disease',
                      delivery='drink', confirmed_action='standard')
        inventory, spent, receipt = use_salve(self.core, state, enc, 'hero', key, attempt_id='m2',
                                              mode_id='neutralize-poison', delivery='swallow',
                                              confirmed_action='standard')
        self.assertEqual((receipt['modeId'], receipt['delivery'], receipt['spellEquivalent']),
                         ('neutralize-poison', 'swallow', 'neutralize-poison'))
        self.assertEqual(receipt['appliedTo'], 'a poisoned wound, or swallowed')
        self.assertEqual(receipt['effectResolution'], 'caller-adjudicated')
        inventory, spent, receipt = use_salve(self.core, inventory, enc, 'hero', key, attempt_id='m3',
                                              mode_id='remove-disease', delivery='apply',
                                              confirmed_action='standard')
        self.assertEqual(receipt['spellEquivalent'], 'remove-disease')

    def test_receipts_are_idempotent_and_carry_the_action(self):
        state, key = self.jar()
        enc = self.turn()
        inventory, spent, receipt = use_salve(self.core, state, enc, 'hero', key, attempt_id='r1',
                                              mode_id='cure-wounds', delivery='apply',
                                              confirmed_action='move')
        self.assertEqual(receipt['action'], 'move')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            use_salve(self.core, inventory, enc, 'hero', key, attempt_id='r1', mode_id='cure-wounds',
                      delivery='apply', confirmed_action='standard')

    def test_must_be_carried_by_the_applying_actor(self):
        state, key = self.jar()
        enc = self.turn('ally')
        with self.assertRaisesRegex(ValueError, 'must be carried'):
            use_salve(self.core, state, enc, 'ally', key, attempt_id='c1', mode_id='cure-wounds',
                      delivery='apply', confirmed_action='standard')


if __name__ == '__main__':
    unittest.main()
