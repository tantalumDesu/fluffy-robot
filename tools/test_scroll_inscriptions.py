import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import equip_item, new_inventory
from tools.scroll_inscriptions import (register_scroll, scroll_entry_plan, scroll_mishaps,
                                       use_scroll_inscription)
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.organize_core import canon_path

CORE = load_core()
SCROLL_SOURCE = canon_path('SCROLLS STAVES AND WANDS.txt')


def turn(actor='hero'):
    encounter, _ = start_next_turn(new_encounter([actor]))
    return encounter


class MultiInscriptionScrollTest(unittest.TestCase):
    """One physical scroll, independently spendable inscriptions."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def scroll(self, entries=None):
        entries = entries or [dict(scrollItemId='magic:divine-scrolls:1:bless', casterLevel=3),
                              dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5),
                              dict(scrollItemId='magic:divine-scrolls:1:cure-light-wounds', casterLevel=3)]
        state, key = register_scroll(self.core, new_inventory(), 'hero',
                                     'magic:divine-scrolls:1:bless', entries)
        return equip_item(self.core, state, 'hero', key, hand='primary', held=True), key

    FACTS = dict(deciphered=True, canRead=True, tradition='divine', spellListId='cleric',
                 abilityScore=14, casterLevel=3)

    def test_each_inscription_plans_and_spends_separately(self):
        state, key = self.scroll()
        enc = turn()
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, caller_provokes=True, scroll_access=self.FACTS, game_seconds=0)
        self.assertEqual((plan['spellId'], plan['casterLevel'], plan['entriesRemaining']), ('bless', 3, 3))
        self.assertIsNone(plan['casterLevelCheckDc'])
        inventory, spent, effects, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='s1', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=self.FACTS, target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'applied')
        self.assertTrue(receipt['consumed'])
        self.assertEqual(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'], True)
        self.assertFalse(inventory['itemsByInstanceId'][key]['state']['entries'][1]['consumed'])
        self.assertFalse(inventory['itemsByInstanceId'][key]['state'].get('consumed', False))
        # The consumed inscription refuses; the other entries keep working.
        with self.assertRaisesRegex(ValueError, 'entry-already-consumed'):
            use_scroll_inscription(self.core, inventory, enc, 'hero', key, attempt_id='s2',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=self.FACTS, target_confirmed=True, caller_provokes=True)
        inventory2, _, _, receipt2 = use_scroll_inscription(
            self.core, inventory, enc, 'hero', key, attempt_id='s3', entry_index=2, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=self.FACTS, target_confirmed=True, caller_provokes=True,
            table_outcome='resolved-by-table')
        self.assertEqual(receipt2['entriesRemaining'], 1)

    def test_caster_level_check_and_natural_one(self):
        state, key = self.scroll()
        enc = turn()
        low = dict(self.FACTS, casterLevel=1)
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, caller_provokes=True, scroll_access=low, game_seconds=0)
        self.assertEqual(plan['casterLevelCheckDc'], 4)  # scroll CL 3 + 1
        # A natural 1 fails whatever the total.
        with self.assertRaisesRegex(ValueError, 'DC 5 Wisdom check'):
            use_scroll_inscription(self.core, state, enc, 'hero', key, attempt_id='c1',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=low, cl_check=(1, 20), target_confirmed=True, caller_provokes=True)
        # A high roll succeeds without a Wisdom check.
        inventory, _, effects, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='c2', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=low, cl_check=(15, 16), target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['clCheck']['dc'], 4)
        self.assertTrue(receipt['clCheck']['naturalOneFails'])
        self.assertIsNone(receipt['wisCheck'])
        # Success consumes the writing even through the check.
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])

    def test_failed_check_mishap_flow_and_confirmed_consumption(self):
        state, key = self.scroll()
        enc = turn()
        low = dict(self.FACTS, casterLevel=1)
        # A failed check that passes the Wisdom check wastes the attempt without a mishap.
        inventory, _, effects, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='m1', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=low, cl_check=(2, 2), wis_check=(9, 9),
            consume_on_failure=False, target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'caster-level-check-failed')
        self.assertEqual(receipt['wisCheck']['dc'], 5)  # SCROLLS STAVES AND WANDS.txt: DC 5 Wisdom.
        self.assertFalse(receipt['consumed'])
        self.assertIsNone(receipt['mishap'])
        # Failing the Wisdom check requires a confirmed table outcome.
        with self.assertRaisesRegex(ValueError, 'Confirm the mishap outcome'):
            use_scroll_inscription(self.core, inventory, enc, 'hero', key, attempt_id='m2',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=low, cl_check=(2, 2), wis_check=(1, 1),
                                   target_confirmed=True, caller_provokes=True)
        # Whether the writing is consumed is not settled by the source.
        with self.assertRaisesRegex(ValueError, 'consumes the writing'):
            use_scroll_inscription(self.core, inventory, enc, 'hero', key, attempt_id='m3',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=low, cl_check=(2, 2), wis_check=(1, 1),
                                   mishap=dict(mishapId='uncontrolled-magical-energy'),
                                   target_confirmed=True, caller_provokes=True)
        inventory, _, effects, receipt = use_scroll_inscription(
            self.core, inventory, enc, 'hero', key, attempt_id='m4', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=low, cl_check=(2, 2), wis_check=(1, 1),
            mishap=dict(mishapId='uncontrolled-magical-energy'), consume_on_failure=True,
            target_confirmed=True, caller_provokes=True)
        self.assertEqual((receipt['status'], receipt['mishap'], receipt['consumed']),
                         ('mishap', 'uncontrolled-magical-energy', True))
        # The delayed-effect mishap needs the rolled hours (next entry: cure light wounds).
        with self.assertRaisesRegex(ValueError, '1d12'):
            use_scroll_inscription(self.core, inventory, enc, 'hero', key, attempt_id='m5',
                                   entry_index=2, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=low, cl_check=(2, 2), wis_check=(1, 1),
                                   mishap=dict(mishapId='spell-has-delayed-effect'),
                                   consume_on_failure=False, target_confirmed=True, caller_provokes=True)

    def test_mishap_table_is_the_transcribed_seven(self):
        mishaps = scroll_mishaps(CORE)
        self.assertEqual({m['mishapId'] for m in mishaps}, {
            'uncontrolled-magical-energy', 'spell-strikes-user-or-ally',
            'random-location-within-range', 'contrary-effect-on-target',
            'minor-bizarre-effect', 'innocuous-items-appear', 'spell-has-delayed-effect'})
        canon = SCROLL_SOURCE.read_text(encoding='utf-8').splitlines()
        heading = next(i for i, line in enumerate(canon) if line.startswith('Scroll Mishaps:'))
        paragraphs = []
        for line in canon[heading + 1:]:
            if not line.strip():
                continue
            if not line.startswith('    '):
                break
            paragraphs.append(line.strip())
        self.assertEqual([m['text'] for m in mishaps], paragraphs)
        for mishap in mishaps:
            self.assertTrue(mishap['text'])

    def test_umd_emulation_rolls_and_the_24_hour_lock(self):
        state, key = self.scroll()
        enc = turn()
        # An arcane reader needs the "Use a scroll" check: DC 20 + scroll CL 3 = 23.
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, caller_provokes=True,
                                 scroll_access=dict(deciphered=True, canRead=True, tradition='arcane',
                                                    spellListId='sorcerer', abilityScore=14, casterLevel=3),
                                 game_seconds=0)
        self.assertTrue(plan['umdRequired'])
        self.assertEqual(plan['umdListDc'], 23)  # SKILLS.txt: Use a scroll DC 20 + caster level.
        self.assertFalse(plan['abilityEmulationRequired'])
        with self.assertRaisesRegex(ValueError, 'Use Magic Device list emulation'):
            use_scroll_inscription(self.core, state, enc, 'hero', key, attempt_id='u0',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=dict(deciphered=True, canRead=True, tradition='arcane',
                                                      spellListId='sorcerer', abilityScore=14, casterLevel=3),
                                   target_confirmed=True, caller_provokes=True)
        # A plain failure wastes the attempt; nothing is consumed.
        inventory, _, _, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='u1', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=dict(deciphered=True, canRead=True, tradition='arcane',
                                                         spellListId='sorcerer', abilityScore=14, casterLevel=3),
            umd=dict(listDie=10, listTotal=20), target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'umd-failed')
        self.assertFalse(receipt['consumed'])
        self.assertNotIn('umdLockoutUntilByActorId', inventory['itemsByInstanceId'][key]['state'])
        # A natural 1 with failure locks the same actor out of the same item for 24 hours.
        inventory, _, _, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='u2', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=dict(deciphered=True, canRead=True, tradition='arcane',
                                                         spellListId='sorcerer', abilityScore=14, casterLevel=3),
            umd=dict(listDie=1, listTotal=10), target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'umd-failed-natural-one')
        lock = inventory['itemsByInstanceId'][key]['state']['umdLockoutUntilByActorId']['hero']
        self.assertEqual(lock, 24 * 3600)
        locked = scroll_entry_plan(self.core, inventory, 'hero', key, entry_index=0, target_id='hero',
                                   target_confirmed=True, caller_provokes=True, scroll_access=self.FACTS, game_seconds=60)
        self.assertEqual(locked['blockerIds'], ['umd-lockout'])
        # The lock expires after 24 hours.
        later = scroll_entry_plan(self.core, inventory, 'hero', key, entry_index=0, target_id='hero',
                                  target_confirmed=True, caller_provokes=True, scroll_access=self.FACTS, game_seconds=86401)
        self.assertEqual(later['blockerIds'], [])

    def test_umd_ability_emulation_is_result_minus_fifteen(self):
        state, key = self.scroll([dict(scrollItemId='magic:divine-scrolls:1:bless', casterLevel=3)])
        state = equip_item(self.core, state, 'hero', key, hand='primary', held=True)
        enc = turn()
        # A low-Wisdom cleric (ability 10 < 10 + spell level 1 + ... i.e. 11) needs the emulation.
        facts = dict(self.FACTS, abilityScore=10)
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, caller_provokes=True, scroll_access=facts, game_seconds=0)
        self.assertFalse(plan['umdRequired'])
        self.assertTrue(plan['abilityEmulationRequired'])
        self.assertEqual(plan['abilityEmulationOffset'], 15)
        with self.assertRaisesRegex(ValueError, 'ability emulation'):
            use_scroll_inscription(self.core, state, enc, 'hero', key, attempt_id='e1',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=facts, target_confirmed=True, caller_provokes=True)
        # Result 26 emulates Wisdom 11 — enough for a 1st-level divine spell.
        inventory, _, effects, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='e2', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=facts,
            umd=dict(abilityDie=12, abilityTotal=26), target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'applied')
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])
        # Result 24 emulates Wisdom 9 — insufficient, no consumption.
        state, key = self.scroll([dict(scrollItemId='magic:divine-scrolls:1:bless', casterLevel=3)])
        state = equip_item(self.core, state, 'hero', key, hand='primary', held=True)
        inventory, _, _, receipt = use_scroll_inscription(
            self.core, state, enc, 'hero', key, attempt_id='e3', entry_index=0, target_id='hero',
            roll_die=lambda sides: 3, scroll_access=dict(self.FACTS, abilityScore=10),
            umd=dict(abilityDie=6, abilityTotal=24), target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'umd-ability-emulation-failed')
        self.assertFalse(receipt['consumed'])

    def test_long_inscriptions_route_to_the_delayed_workflow(self):
        state, key = self.scroll()
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=1, target_id='hero',
                                 target_confirmed=True, caller_provokes=True, scroll_access=self.FACTS, game_seconds=0)
        self.assertEqual(plan['blockerIds'], ['long-or-manual-activation-not-implemented'])


if __name__ == '__main__':
    unittest.main()


class ScrollProvocationGuardTest(unittest.TestCase):
    """2026-12-04 item-timing audit pins.

    A scroll's action follows the activated spell's own typed casting time
    ('works exactly like a spell prepared and cast the normal way') and the
    corpus never states a scroll's provocation, so the plan stays None until
    the caller confirms.
    """

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_reading_provokes_per_the_transcribed_table_with_a_typed_defensive_option(self):
        state, key = register_scroll(self.core, new_inventory(), 'hero',
                                     'magic:arcane-scrolls:1:mage-armor',
                                     [dict(scrollItemId='magic:arcane-scrolls:1:mage-armor', casterLevel=1)])
        held = equip_item(self.core, state, 'hero', key, hand='primary', held=True)
        facts = dict(deciphered=True, canRead=True, tradition='arcane',
                     spellListId='sorcerer-wizard', abilityScore=12, casterLevel=1)
        plan = scroll_entry_plan(self.core, held, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, scroll_access=facts, game_seconds=0)
        self.assertEqual(plan['action'], 'standard')  # the spell's own casting time
        # 2026-12-07 corpus ruling: reading a scroll provokes (Table: Actions
        # in Combat), and activating on the defensive is Concentration DC
        # 15 + spell level (Spell Completion Items prose).
        self.assertIs(plan['provokes'], True)
        self.assertNotIn('confirm-provocation-from-the-item-prose', plan['blockerIds'])
        self.assertEqual(plan['defensiveActivationDc'], 16)
        # A scroll whose own prose states an exception stays caller-confirmed.
        excepted = scroll_entry_plan(self.core, held, 'hero', key, entry_index=0, target_id='hero',
                                     target_confirmed=True, scroll_access=facts, game_seconds=0,
                                     caller_provokes=False)
        self.assertEqual(excepted['provokes'], False)
        self.assertEqual(excepted['blockerIds'], plan['blockerIds'])
