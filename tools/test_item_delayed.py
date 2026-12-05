import json
import unittest

from tools.game_time import new_campaign_clock, advance_time
from tools.item_custody import add_item, equip_item, new_inventory
from tools.item_delayed import (begin_delayed_trigger_use, begin_delayed_use, complete_delayed_use,
                                interrupt_delayed_use)
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()

SCROLL_FACTS = dict(deciphered=True, canRead=True, tradition='divine', spellListId='cleric',
                    abilityScore=14, casterLevel=5)


class DelayedActivationTest(unittest.TestCase):
    """Long-activation uses reserve on the clock and debit at completion."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def entry_scroll(self):
        from tools.scroll_inscriptions import register_scroll
        state, key = register_scroll(self.core, new_inventory(), 'hero', 'magic:divine-scrolls:1:bless',
                                     [dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5)])
        return equip_item(self.core, state, 'hero', key, hand='primary', held=True), key

    def single_scroll(self, item_id='magic:divine-scrolls:2:augury'):
        from tools.magic_item_use import register_single_use_loot
        state, key = register_single_use_loot(self.core, new_inventory(), 'hero', item_id,
                                              caster_level=5)
        return equip_item(self.core, state, 'hero', key, hand='primary', held=True), key

    def test_begin_reserves_and_queues_the_clock_deadline(self):
        state, key = self.entry_scroll()
        clock = new_campaign_clock()
        inventory, clock, receipt = begin_delayed_use(self.core, state, clock, 'hero', key,
                                                      attempt_id='d1', target_id='hero',
                                                      target_confirmed=True, caller_provokes=True,
                                                      scroll_access=SCROLL_FACTS, entry_index=0)
        self.assertEqual(receipt['status'], 'reserved')
        self.assertEqual(receipt['completesAtGameSeconds'], clock['gameSeconds'] + 60)  # augury: 1 minute
        self.assertEqual(list(clock['deadlinesById']), ['item-activation:d1'])
        pending = inventory['pendingItemActivationsById']['d1']
        self.assertEqual((pending['kind'], pending['entryIndex']), ('scroll-entry', 0))
        self.assertFalse(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])

    def test_complete_debits_at_the_source_defined_phase(self):
        state, key = self.entry_scroll()
        clock = new_campaign_clock()
        inventory, clock, _ = begin_delayed_use(self.core, state, clock, 'hero', key,
                                                attempt_id='d1', target_id='hero',
                                                target_confirmed=True, caller_provokes=True,
                                                scroll_access=SCROLL_FACTS, entry_index=0)
        # Not yet due.
        with self.assertRaisesRegex(ValueError, 'not yet due'):
            complete_delayed_use(self.core, inventory, clock, attempt_id='d1', roll_die=lambda s: 3)
        # A duplicate begin is refused while reserved.
        with self.assertRaisesRegex(ValueError, 'already exists'):
            begin_delayed_use(self.core, inventory, clock, 'hero', key, attempt_id='d1',
                              target_id='hero', target_confirmed=True, caller_provokes=True,
                              scroll_access=SCROLL_FACTS, entry_index=0)
        clock, _ = advance_time(clock, 'minute', 10)
        inventory, clock, effects, receipt = complete_delayed_use(
            self.core, inventory, clock, attempt_id='d1', roll_die=lambda s: 3,
            outcome='resolved-by-table')  # augury has no typed effects
        self.assertEqual(receipt['status'], 'resolved-by-table')
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])
        self.assertNotIn('d1', inventory.get('pendingItemActivationsById', {}))
        self.assertEqual(list(clock['deadlinesById']), [])
        # Resolving twice is refused.
        with self.assertRaisesRegex(ValueError, 'No reserved activation'):
            complete_delayed_use(self.core, inventory, clock, attempt_id='d1', roll_die=lambda s: 3)

    def test_interrupt_is_a_confirmed_ruling(self):
        state, key = self.entry_scroll()
        clock = new_campaign_clock()
        inventory, clock, _ = begin_delayed_use(self.core, state, clock, 'hero', key,
                                                attempt_id='d2', target_id='hero',
                                                target_confirmed=True, caller_provokes=True,
                                                scroll_access=SCROLL_FACTS, entry_index=0)
        with self.assertRaisesRegex(ValueError, 'Confirm whether the interruption'):
            interrupt_delayed_use(self.core, inventory, clock, attempt_id='d2', consume_on_failure=None)
        inventory, clock, receipt = interrupt_delayed_use(self.core, inventory, clock,
                                                          attempt_id='d2', consume_on_failure=False)
        self.assertEqual((receipt['status'], receipt['consumed']), ('interrupted', False))
        self.assertNotIn('d2', inventory.get('pendingItemActivationsById', {}))
        self.assertEqual(list(clock['deadlinesById']), [])
        self.assertFalse(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])
        # And the slot is free to begin again.
        inventory, clock, _ = begin_delayed_use(self.core, inventory, clock, 'hero', key,
                                                attempt_id='d3', target_id='hero',
                                                target_confirmed=True, caller_provokes=True,
                                                scroll_access=SCROLL_FACTS, entry_index=0)
        self.assertIn('item-activation:d3', clock['deadlinesById'])

    def test_plain_single_use_scrolls_take_the_whole_item(self):
        state, key = self.single_scroll()
        clock = new_campaign_clock()
        inventory, clock, receipt = begin_delayed_use(self.core, state, clock, 'hero', key,
                                                      attempt_id='d4', target_id='hero',
                                                      target_confirmed=True, caller_provokes=True,
                                                      scroll_access=SCROLL_FACTS)
        self.assertEqual(receipt['kind'], 'single-use')
        clock, _ = advance_time(clock, 'minute', 10)
        inventory, clock, effects, receipt = complete_delayed_use(
            self.core, inventory, clock, attempt_id='d4', roll_die=lambda s: 3,
            outcome='resolved-by-table')
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['consumed'])

    def test_wand_charges_reserve_then_debit_at_completion(self):
        # restoration reads for 3 rounds; a wand of restoration reserves and
        # debits its charge only when the activation completes.
        wand = 'magic:wands:restoration'
        state, key = add_item(self.core, new_inventory(), wand, dict(kind='carrier', actorId='hero'),
                              owner_id='hero', item_state=dict(remainingCharges=50, spellLevel=4,
                                                               casterLevel=7))
        state = equip_item(self.core, state, 'hero', key, hand='primary', held=True)
        clock = new_campaign_clock()
        inventory, clock, receipt = begin_delayed_trigger_use(
            self.core, state, clock, 'hero', key, attempt_id='t1', target_id='hero',
            target_confirmed=True, spell_list_ids=['cleric'], manual_outcome='resolved-by-table')
        self.assertEqual(receipt['status'], 'reserved')
        self.assertEqual(receipt['completesAtGameSeconds'], 18)  # 3 rounds
        charges_before = inventory['itemsByInstanceId'][key]['state']['remainingCharges']
        clock, _ = advance_time(clock, 'round', 3)
        inventory, clock, effects, receipt = complete_delayed_use(
            self.core, inventory, clock, attempt_id='t1', roll_die=lambda s: 3,
            outcome='resolved-by-table')
        self.assertEqual(receipt['status'], 'resolved-by-table')
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['remainingCharges'],
                         charges_before - receipt['chargeCost'])
        self.assertEqual(list(clock['deadlinesById']), [])

    def test_immediate_spells_refuse_the_delayed_workflow(self):
        from tools.magic_item_use import register_single_use_loot
        state, key = register_single_use_loot(self.core, new_inventory(), 'hero',
                                              'magic:divine-scrolls:1:bless', caster_level=3)
        clock = new_campaign_clock()
        with self.assertRaisesRegex(ValueError, 'current turn'):
            begin_delayed_use(self.core, state, clock, 'hero', key, attempt_id='x1',
                              target_id='hero', target_confirmed=True, caller_provokes=True,
                              scroll_access=dict(SCROLL_FACTS, casterLevel=3))


if __name__ == '__main__':
    unittest.main()
