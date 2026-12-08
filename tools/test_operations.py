"""The operations facade: one registry over the families, no rules added.

The registry is the plug-in seam for future machines; these tests pin its
three contracts — the registry describes the handlers truthfully, the dispatch
refuses at the seam (unknown names, missing attempt ids, missing routing
arguments), and the facade never loosens a family guard or sets a
confirmation the caller did not supply.
"""
from unittest import TestCase

from tools.campaign_ledger import (add_party_member, adjust_purses, new_campaign_ledger,
                                   player_campaign_view)
from tools.core_cache import load_core
from tools.game_time import end_turn, new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.magic_item_use import register_single_use_loot
from tools.operations import (commit_item_use, describe_operations, plan_item_use,
                              perform_ledger_operation)


def acting_encounter():
    encounter, _ = start_next_turn(new_encounter(['hero', 'rival']))
    return encounter


class RegistryDescriptionTest(TestCase):
    """describe_operations derives every operation's arguments from the
    handlers themselves — the executable integration guide."""

    @classmethod
    def setUpClass(cls):
        cls.described = describe_operations()

    def test_every_registered_operation_is_described(self):
        self.assertEqual(set(self.described),
                         {'single-use', 'scroll-inscription', 'spell-trigger',
                          'command-word', 'wondrous-dose',
                          'purchase', 'sale', 'xp-award', 'purse-adjustment',
                          'grant-item', 'identify-item', 'bind-intelligence'})

    def test_item_use_families_declare_both_phases_where_they_exist(self):
        self.assertEqual(self.described['single-use']['phases'], ['plan', 'commit'])
        self.assertEqual(self.described['wondrous-dose']['phases'], ['commit'])
        self.assertIn('outcome', self.described['single-use']['arguments']['commit'])
        self.assertIn('confirmed_action',
                      self.described['wondrous-dose']['arguments']['commit'])

    def test_ledger_operations_declare_their_arguments(self):
        self.assertIn('quantities_by_item_id', self.described['purchase']['arguments'])
        self.assertIn('reason', self.described['purse-adjustment']['arguments'])
        self.assertEqual(self.described['purchase']['family'], 'ledger')


class SeamRefusalTest(TestCase):
    """The dispatch refuses at the seam; the handlers never see a malformed
    call."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.encounter = acting_encounter()

    def test_an_unknown_operation_refuses_everywhere(self):
        for call in (lambda: plan_item_use(self.core, new_inventory(), self.encounter,
                                           'teleport', 'hero', 'no-instance'),
                     lambda: commit_item_use(self.core, new_inventory(), self.encounter,
                                             'teleport', 'hero', 'no-instance',
                                             attempt_id='a'),
                     lambda: perform_ledger_operation(self.core, new_campaign_ledger(),
                                                      'transmute')):
            with self.assertRaisesRegex(ValueError, 'Unknown'):
                call()

    def test_an_item_use_commit_without_an_attempt_id_refuses(self):
        with self.assertRaisesRegex(ValueError, 'requires an attempt ID'):
            commit_item_use(self.core, new_inventory(), self.encounter, 'single-use',
                            'hero', 'no-instance', attempt_id='',
                            facts={'target_id': 'hero'})

    def test_a_plan_without_its_routing_argument_refuses(self):
        with self.assertRaisesRegex(ValueError, 'need power_id in facts'):
            plan_item_use(self.core, new_inventory(), self.encounter, 'command-word',
                          'hero', 'no-instance')

    def test_a_family_without_a_plan_phase_refuses_at_plan(self):
        with self.assertRaisesRegex(ValueError, 'no plan phase'):
            plan_item_use(self.core, new_inventory(), self.encounter, 'wondrous-dose',
                          'hero', 'no-instance')


class ItemUseThroughTheFacadeTest(TestCase):
    """A potion flows through the facade end to end: plan blockers surface,
    the commit consumes, and a replayed attempt id refuses — the engine's
    idempotency ledger holds behind the facade."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def setUp(self):
        self.encounter = acting_encounter()
        state, key = register_single_use_loot(self.core, new_inventory(), 'hero',
                                              'magic:potions-oils:mage-armor-potion',
                                              caster_level=1, spell_level=1)
        self.instance = key
        self.inventory = equip_item(self.core, state, 'hero', key, hand='primary')

    def test_the_plan_surfaces_the_engine_blockers(self):
        plan = plan_item_use(self.core, self.inventory, self.encounter, 'single-use',
                             'hero', self.instance,
                             facts={'target_id': 'hero', 'can_use_dose': True})
        self.assertIn('target-confirmation-required', plan['plan']['blockerIds'])

    def test_the_commit_consumes_and_the_replay_refuses(self):
        facts = dict(target_id='hero', target_confirmed=True, can_use_dose=True,
                     outcome='applied', roll_die=lambda faces: 1)
        inventory, encounter, receipt = commit_item_use(
            self.core, self.inventory, self.encounter, 'single-use', 'hero',
            self.instance, attempt_id='dose-1', facts=facts)
        self.assertTrue(receipt['consumed'])
        self.assertEqual(receipt['operation'], 'single-use')
        self.assertEqual(receipt['attemptId'], 'dose-1')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            commit_item_use(self.core, inventory, encounter, 'single-use', 'hero',
                            self.instance, attempt_id='dose-1', facts=facts)

    def test_the_facade_sets_no_confirmation_the_caller_did_not_supply(self):
        with self.assertRaisesRegex(ValueError, 'target-confirmation-required'):
            commit_item_use(self.core, self.inventory, self.encounter, 'single-use',
                            'hero', self.instance, attempt_id='dose-2',
                            facts=dict(target_id='hero', can_use_dose=True,
                                       outcome='applied', roll_die=lambda faces: 1))


class LedgerOperationsThroughTheFacadeTest(TestCase):
    """The campaign operations flow through one dispatch; engine refusals
    pass through untouched."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def setUp(self):
        ledger = add_party_member(new_campaign_ledger(day_id=1), 'hero')
        self.ledger = adjust_purses(self.core, ledger, {'hero': 60000}, reason='seed')

    def test_a_purchase_debits_and_records(self):
        ledger, receipt = perform_ledger_operation(
            self.core, self.ledger, 'purchase',
            arguments=dict(actor_id='hero',
                           quantities_by_item_id={'gear:backpack-empty': 1},
                           character_level=1))
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(len(ledger['purchases']), 1)
        self.assertLess(ledger['inventory']['balancesCp']['hero'], 60000)

    def test_an_xp_award_records(self):
        ledger, receipt = perform_ledger_operation(
            self.core, self.ledger, 'xp-award', arguments=dict(awards={'hero': 135}))
        self.assertEqual(len(ledger['xpLedger']), 1)
        self.assertEqual(receipt['operation'], 'xp-award')

    def test_a_grant_item_receipt_carries_the_instance(self):
        ledger, receipt = perform_ledger_operation(
            self.core, self.ledger, 'grant-item',
            arguments=dict(item_id='gear:backpack-empty',
                           location=dict(kind='carrier', actorId='hero'), owner_id='hero'))
        self.assertTrue(receipt['instanceId'])
        self.assertIn(receipt['instanceId'], ledger['inventory']['itemsByInstanceId'])

    def test_engine_refusals_pass_through_untouched(self):
        with self.assertRaisesRegex(ValueError, 'nonzero whole copper'):
            perform_ledger_operation(self.core, self.ledger, 'purse-adjustment',
                                     arguments=dict(adjustments_cp={'hero': 0},
                                                    reason='no-op'))
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            perform_ledger_operation(self.core, self.ledger, 'xp-award',
                                     arguments=dict(awards={'stranger': 10}))
