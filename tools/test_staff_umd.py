import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.magic_item_use import preview_trigger, use_trigger
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class StaffUmdTest(unittest.TestCase):
    """A staff works under Use Magic Device without a confirmed casting track."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.staff = 'magic:staff-abjuration'
        cls.spell_list_ids = ['wizard', 'cleric']

    def staff_in_hand(self):
        state, key = add_item(self.core, new_inventory(), self.staff,
                              dict(kind='carrier', actorId='hero'), owner_id='hero',
                              item_state=dict(remainingCharges=50))
        return equip_item(self.core, state, 'hero', key, hand='primary', held=True), key

    def test_umd_without_any_casting_track(self):
        state, key = self.staff_in_hand()
        enc, _ = start_next_turn(new_encounter(['hero']))
        plan = preview_trigger(self.core, state, 'hero', key, spell_list_ids=(),
                               game_seconds=0, target_confirmed=True, power_id='shield',
                               staff_track=None)
        self.assertEqual(plan['blockerIds'], [])
        self.assertEqual(plan['activationCheck']['skillId'], 'use-magic-device')
        self.assertEqual(plan['activationCheck']['dc'], 20)
        self.assertIsNone(plan['saveDc'])  # the engine never conjures DC inputs
        self.assertEqual(plan['casterLevel'], 13)  # the staff's own caster level floor
        inventory, spent, effects, receipt = use_trigger(
            self.core, state, enc, 'hero', key, attempt_id='a1', target_id='hero',
            roll_die=lambda sides: 3, target_confirmed=True, power_id='shield',
            umd_roll=(13, 21))
        self.assertEqual(receipt['status'], 'applied')
        self.assertIsNone(receipt['saveDc'])
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['remainingCharges'], 49)
        self.assertTrue(any(e.get('spellId') == 'shield' for e in effects))

    def test_umulated_wielder_stats_are_welcome_but_never_conjured(self):
        state, key = self.staff_in_hand()
        enc, _ = start_next_turn(new_encounter(['hero']))
        # The wielder's own caster level raises the effective CL when supplied.
        plan = preview_trigger(self.core, state, 'hero', key, spell_list_ids=(),
                               game_seconds=0, target_confirmed=True, power_id='shield',
                               staff_track=dict(casterLevel=15))
        self.assertEqual(plan['blockerIds'], [])
        self.assertEqual(plan['casterLevel'], 15)
        self.assertIsNone(plan['saveDc'])
        # A claimed list that does not carry the spell fails closed.
        plan_bad = preview_trigger(self.core, state, 'hero', key, spell_list_ids=['sorcerer'],
                                   game_seconds=0, target_confirmed=True, power_id='shield',
                                   staff_track=dict(spellListId='sorcerer'))
        self.assertEqual(plan_bad['blockerIds'], ['confirmed-staff-casting-track-required'])
        # A valid list track keeps the full save DC path.
        plan_track = preview_trigger(self.core, state, 'hero', key, spell_list_ids=['sorcerer-wizard'],
                                     game_seconds=0, target_confirmed=True, power_id='shield',
                                     staff_track=dict(spellListId='sorcerer-wizard', abilityScore=14,
                                                      casterLevel=8))
        self.assertEqual(plan_track['blockerIds'], [])
        self.assertEqual(plan_track['saveDc'], 10 + 1 + 2)  # shield is wizard 1; Wis-style mod from the track

    def test_umd_natural_one_locks_the_actor_out(self):
        state, key = self.staff_in_hand()
        enc, _ = start_next_turn(new_encounter(['hero']))
        inventory, spent, effects, receipt = use_trigger(
            self.core, state, enc, 'hero', key, attempt_id='a1', target_id='hero',
            roll_die=lambda sides: 3, target_confirmed=True, power_id='shield',
            umd_roll=(1, 5))
        self.assertEqual(receipt['status'], 'activation-check-failed')
        self.assertEqual(effects, [])
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['remainingCharges'], 50)
        lock = inventory['itemsByInstanceId'][key]['state']['triggerLockUntilByActorId']['hero']
        self.assertEqual(lock, 24 * 3600)
        locked = preview_trigger(self.core, inventory, 'hero', key, spell_list_ids=(),
                                 game_seconds=60, target_confirmed=True, power_id='shield')
        self.assertEqual(locked['blockerIds'], ['umd-lockout'])


if __name__ == '__main__':
    unittest.main()
