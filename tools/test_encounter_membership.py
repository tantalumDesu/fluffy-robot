import unittest

from tools.core_cache import load_core
from tools.encounter_membership import custody_blockers, membership_roster
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import command_word_plan, speak_command_word
from tools.item_custody import add_item, equip_item, new_inventory
from tools.magic_item_use import (preview_trigger, register_single_use_loot, register_trigger_loot,
                                  single_use_plan, use_single, use_trigger)
from tools.scroll_inscriptions import register_scroll, scroll_entry_plan, use_scroll_inscription


def turn(*roster):
    encounter, _ = start_next_turn(new_encounter(list(roster or ('hero',))))
    return encounter


def carried(core, item_id, actor):
    state, key = add_item(core, new_inventory(), item_id, dict(kind='carrier', actorId=actor),
                          owner_id=actor)
    return state, key


class MembershipRosterTest(unittest.TestCase):
    """2026-12-07 owner ruling: the initiative roster is the membership, and
    it is immutable for the encounter's life — no additions mid-encounter,
    followers and hirelings included."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_the_roster_is_the_membership_and_reads_back_immutably(self):
        encounter = new_encounter(['hero', 'rival'])
        roster = membership_roster(encounter)
        self.assertEqual(roster, ['hero', 'rival'])
        roster.append('latecomer')
        self.assertEqual(membership_roster(encounter), ['hero', 'rival'])

    def test_a_rosterless_encounter_refuses(self):
        with self.assertRaisesRegex(ValueError, 'no initiative roster'):
            membership_roster({'order': []})
        with self.assertRaisesRegex(ValueError, 'no initiative roster'):
            membership_roster({})


class CommandWordMembershipTest(unittest.TestCase):
    """Command-word activation fails closed when the carrier sits outside the
    roster; the caller's remote-custody confirmation is the only exception."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def worn_by(self, actor):
        state, key = carried(self.core, 'magic:rings:ram', actor)
        return equip_item(self.core, state, actor, key, slotId='ring-left'), key

    def test_a_carrier_outside_the_roster_blocks_the_plan_and_the_commit(self):
        worn, key = self.worn_by('ally')
        encounter = turn('hero', 'rival')
        plan = command_word_plan(self.core, worn, 'hero', key, power_id='ram-attack',
                                 encounter=encounter)
        self.assertIn('carrier-not-in-the-encounter', plan['blockerIds'])
        with self.assertRaisesRegex(ValueError, 'carrier-not-in-the-encounter'):
            speak_command_word(self.core, worn, encounter, 'hero', key,
                               attempt_id='try-1', power_id='ram-attack', toggle=True)

    def test_the_caller_confirmed_remote_custody_activates(self):
        # The corpus's voice-range path composes with the membership
        # exception: the decanter's prose names a command word that works
        # within voice range, so proximity_exception_confirmed (the wondrous
        # family's prose exception) composes with remote_custody_confirmed
        # (the carrier outside the roster by the caller's ruling).
        state, key = carried(self.core, 'magic:wondrous:decanter-of-endless-water', 'ally')
        encounter = turn('hero', 'rival')
        updated, _, receipt = speak_command_word(self.core, state, encounter, 'hero', key,
                                                 attempt_id='voice-1', power_id='geyser',
                                                 caller_action='standard', remote_custody_confirmed=True,
                                                 proximity_exception_confirmed=True)
        self.assertIs(receipt['provokes'], False)

    def test_an_actor_outside_the_roster_is_not_confirmable(self):
        worn, key = self.worn_by('outsider')
        encounter = turn('hero', 'rival')
        plan = command_word_plan(self.core, worn, 'outsider', key, power_id='ram-attack',
                                 encounter=encounter, remote_custody_confirmed=True)
        self.assertEqual(plan['blockerIds'], ['actor-not-in-the-encounter'])

    def test_a_present_carrier_needs_nothing_new(self):
        worn, key = self.worn_by('hero')
        encounter = turn('hero', 'rival')
        plan = command_word_plan(self.core, worn, 'hero', key, power_id='ram-attack',
                                 encounter=encounter)
        self.assertEqual(plan['blockerIds'], [])

    def test_a_world_dropped_item_has_no_carrier_to_block(self):
        state, key = add_item(self.core, new_inventory(), 'magic:rings:ram',
                              dict(kind='world', locationId='scene'), owner_id='hero')
        encounter = turn('hero', 'rival')
        self.assertEqual(custody_blockers(state, encounter, 'hero', key), [])


class ScrollMembershipTest(unittest.TestCase):
    """Scroll reading through the membership gate: the carrier outside the
    roster blocks plan and commit; confirmation overrides."""

    FACTS = dict(deciphered=True, canRead=True, tradition='arcane',
                 spellListId='sorcerer-wizard', abilityScore=12, casterLevel=1)

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def allied_scroll(self):
        return register_scroll(self.core, new_inventory(), 'ally',
                               'magic:arcane-scrolls:1:mage-armor',
                               [dict(scrollItemId='magic:arcane-scrolls:1:mage-armor', casterLevel=1)])

    def test_the_plan_blocks_a_carrier_outside_the_roster(self):
        state, key = self.allied_scroll()
        encounter = turn('hero', 'rival')
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, scroll_access=self.FACTS, game_seconds=0,
                                 encounter=encounter)
        self.assertIn('carrier-not-in-the-encounter', plan['blockerIds'])

    def test_the_commit_refuses_and_confirmation_clears_only_the_membership_blocker(self):
        state, key = self.allied_scroll()
        encounter = turn('hero', 'rival')
        with self.assertRaisesRegex(ValueError, 'carrier-not-in-the-encounter'):
            use_scroll_inscription(self.core, state, encounter, 'hero', key, attempt_id='s1',
                                   entry_index=0, target_id='hero', roll_die=lambda sides: 3,
                                   scroll_access=self.FACTS, target_confirmed=True, caller_provokes=True)
        # Confirmation clears the membership blocker, and only it: the
        # machine's own in-hand gate still governs (a scroll at camp cannot
        # be read until custody moves it into a hand).
        plan = scroll_entry_plan(self.core, state, 'hero', key, entry_index=0, target_id='hero',
                                 target_confirmed=True, scroll_access=self.FACTS, game_seconds=0,
                                 encounter=encounter, remote_custody_confirmed=True)
        self.assertEqual(plan['blockerIds'], ['item-not-in-hand'])


class SingleUseMembershipTest(unittest.TestCase):
    """Potion drinking through the membership gate."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def allied_potion(self):
        return register_single_use_loot(self.core, new_inventory(), 'ally',
                                        'magic:potions-oils:mage-armor-potion',
                                        caster_level=1, spell_level=1)

    def test_the_plan_and_commit_block_a_carrier_outside_the_roster(self):
        ledger, instance = self.allied_potion()
        encounter = turn('hero', 'rival')
        facts = dict(can_use_dose=True, caller_provokes=True)
        plan = single_use_plan(self.core, ledger, 'hero', instance, target_id='hero',
                               target_confirmed=True, encounter=encounter, **facts)
        self.assertIn('carrier-not-in-the-encounter', plan['blockerIds'])
        with self.assertRaisesRegex(ValueError, 'carrier-not-in-the-encounter'):
            use_single(self.core, ledger, encounter, 'hero', instance, attempt_id='p1',
                       target_id='hero', outcome='applied', roll_die=lambda sides: 3, **facts)

    def test_confirmation_clears_only_the_membership_blocker(self):
        ledger, instance = self.allied_potion()
        encounter = turn('hero', 'rival')
        plan = single_use_plan(self.core, ledger, 'hero', instance, target_id='hero',
                               target_confirmed=True, encounter=encounter, can_use_dose=True,
                               caller_provokes=True, remote_custody_confirmed=True)
        self.assertEqual(plan['blockerIds'], ['item-not-in-hand'])


class ArtifactMembershipTest(unittest.TestCase):
    """The artifact machines commit directly, so their shared turn check
    carries the custody gate: a carrier outside the roster refuses at the
    commit, the caller's confirmation overrides, and an outside actor's
    absence never confirms."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def held_staff(self, actor='hero'):
        from tools.item_custody import equip_item as eq
        state, key = add_item(self.core, new_inventory(), 'artifact:staff-of-the-magi',
                              dict(kind='carrier', actorId=actor), owner_id=actor,
                              item_state=dict(charges=20))
        return eq(self.core, state, actor, key, hand='primary'), key

    def test_a_carrier_outside_the_roster_refuses_the_commit(self):
        held, key = self.held_staff('absent-wielder')
        encounter = turn('hero', 'rival')
        with self.assertRaisesRegex(ValueError, 'carrier-not-in-the-encounter'):
            from tools.artifact_machines import activate_staff_power
            activate_staff_power(self.core, held, encounter, 'hero', key,
                                 attempt_id='a1', power='Mage hand')

    def test_the_caller_confirmed_remote_custody_activates(self):
        held, key = self.held_staff('absent-wielder')
        encounter = turn('hero', 'rival')
        from tools.artifact_machines import activate_staff_power
        ledger, receipt = activate_staff_power(self.core, held, encounter, 'hero', key,
                                               attempt_id='a2', power='Mage hand',
                                               remote_custody_confirmed=True)
        self.assertEqual(receipt['chargesRemaining'], 20)

    def test_an_actor_outside_the_roster_is_not_confirmable(self):
        # The machine's turn gate fires first for an outside actor; the
        # membership verdict itself is the helper's, and it never confirms.
        held, key = self.held_staff('outsider')
        encounter = turn('hero', 'rival')
        from tools.artifact_machines import activate_staff_power
        from tools.encounter_membership import require_encounter_custody
        with self.assertRaisesRegex(ValueError, 'Not the actor\'s turn'):
            activate_staff_power(self.core, held, encounter, 'outsider', key,
                                 attempt_id='a3', power='Mage hand',
                                 remote_custody_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'actor-not-in-the-encounter'):
            require_encounter_custody(held, encounter, 'outsider', key,
                                      remote_custody_confirmed=True)

    def test_a_present_carrier_needs_nothing_new(self):
        held, key = self.held_staff('hero')
        encounter = turn('hero', 'rival')
        from tools.artifact_machines import activate_staff_power
        ledger, receipt = activate_staff_power(self.core, held, encounter, 'hero', key,
                                               attempt_id='a4', power='Mage hand')
        self.assertEqual(receipt['chargesRemaining'], 20)


class SurfaceNotesTest(unittest.TestCase):
    """The two surfaces the membership check does not gate, by design."""

    def test_delayed_activations_are_downtime_only_and_unclocked(self):
        # begin_delayed_use takes the campaign clock, not an encounter: there
        # is no roster to gate against, and the module docstring routes
        # in-encounter long activations to the encounter's own machines.
        import inspect
        from tools.item_delayed import begin_delayed_use
        parameters = inspect.signature(begin_delayed_use).parameters
        self.assertIn('clock', parameters)
        self.assertNotIn('encounter', parameters)

    def test_the_use_activated_guard_binds_the_item_to_the_actor(self):
        core = load_core()
        state, key = carried(core, 'magic:rings:ram', 'hero')
        worn = equip_item(core, state, 'hero', key, slotId='ring-left')
        from tools.item_command_word import use_activated_guard
        receipt = use_activated_guard(core, worn, 'hero', key)
        self.assertEqual(receipt['actorId'], 'hero')
        # a pack-stored ring refuses before any projection rides
        stored, stored_key = carried(core, 'magic:rings:ram', 'hero')
        with self.assertRaisesRegex(ValueError, 'not in its use position'):
            use_activated_guard(core, stored, 'hero', stored_key)


class NonMemberLedgerTest(unittest.TestCase):
    """Hardening pass (2026-12-07): the round ledger is per-member. An actor
    outside the roster banks no immediate flag, claims no round use, and
    spends no attack of opportunity — the roster is the membership."""

    def test_a_non_member_banks_no_immediate_flag(self):
        encounter = turn('hero', 'rival')
        from tools.game_time import use_immediate_action
        with self.assertRaisesRegex(ValueError, 'actor-not-in-the-encounter'):
            use_immediate_action(encounter, 'STRANGER', flat_footed=False)
        self.assertEqual(encounter.get('pendingSwiftLossByActorId', {}), {})

    def test_a_non_member_claims_no_round_use(self):
        encounter = turn('hero', 'rival')
        from tools.game_time import claim_round_use, round_use_claimed
        with self.assertRaisesRegex(ValueError, 'actor-not-in-the-encounter'):
            claim_round_use(encounter, 'STRANGER', 'deflect-arrows')
        self.assertFalse(round_use_claimed(encounter, 'STRANGER', 'deflect-arrows'))

    def test_a_non_member_spends_no_attack_of_opportunity(self):
        encounter = turn('hero', 'rival')
        from tools.game_time import opportunity_spends, record_opportunity_spend
        with self.assertRaisesRegex(ValueError, 'actor-not-in-the-encounter'):
            record_opportunity_spend(encounter, 'STRANGER', 'hero', allowance=1)
        self.assertEqual(opportunity_spends(encounter, 'STRANGER'), [])

    def test_roster_members_keep_their_ledger_rights(self):
        encounter = turn('hero', 'rival')
        from tools.game_time import claim_round_use, use_immediate_action
        # an off-turn member banks; the current member claims
        flagged = use_immediate_action(encounter, 'rival', flat_footed=False)
        self.assertTrue(flagged['pendingSwiftLossByActorId']['rival'])
        claimed = claim_round_use(flagged, 'hero', 'deflect-arrows')
        self.assertTrue(claimed['roundLedgerByActorId']['hero']['1']['roundUses']['deflect-arrows'])


class TriggerMembershipTest(unittest.TestCase):
    """Wand activation through the membership gate."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_the_wand_blocks_a_carrier_outside_the_roster_and_confirmation_clears_only_it(self):
        ledger, key = register_trigger_loot(self.core, new_inventory(), 'ally', 'magic:wand-light',
                                            remaining_charges=1)
        encounter = turn('hero', 'rival')
        plan = preview_trigger(self.core, ledger, 'hero', key, game_seconds=0,
                               encounter=encounter, target_confirmed=True)
        self.assertIn('carrier-not-in-the-encounter', plan['blockerIds'])
        with self.assertRaisesRegex(ValueError, 'carrier-not-in-the-encounter'):
            use_trigger(self.core, ledger, encounter, 'hero', key, attempt_id='w1',
                        target_id='lantern', target_confirmed=True,
                        spell_list_ids=['sorcerer-wizard'], roll_die=lambda sides: 5)
        confirmed = preview_trigger(self.core, ledger, 'hero', key, game_seconds=0,
                                    encounter=encounter, target_confirmed=True,
                                    remote_custody_confirmed=True)
        self.assertEqual(confirmed['blockerIds'], ['item-not-in-hand'])


if __name__ == '__main__':
    unittest.main()
