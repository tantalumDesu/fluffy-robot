import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import (command_word_plan, item_family, speak_command_word,
                                     use_activated_guard)
from tools.item_custody import add_item, buy_items, equip_item, new_inventory
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


def battle():
    encounter, _ = start_next_turn(new_encounter(['hero']))
    return encounter


def carried(item_id, instance_id, *, actor='hero'):
    state, _ = add_item(CORE, new_inventory(), item_id, dict(kind='carrier', actorId=actor),
                        owner_id=actor, instance_id=instance_id)
    return state


def worn_ring():
    state = carried('magic:rings:ram', 'ring-1')
    return equip_item(CORE, state, 'hero', 'ring-1', slotId='ring-left')


def held_weapon():
    state = carried('weapon:longsword', 'sword-1')
    return equip_item(CORE, state, 'hero', 'sword-1', hand='primary', held=True)


class FamilyPolicyTest(unittest.TestCase):
    def test_transcribed_family_policies_are_anchored(self):
        table = CORE['inventory']['magicAccessoryTables']['activationTimingByMethodId']
        policies = table['command-word']['familyPoliciesById']
        self.assertEqual((policies['ring']['defaultAction'], policies['ring']['provokes']),
                         ('standard', False))
        for family in ('armor', 'shield', 'weapon'):
            # 2026-12-07 corpus ruling: the prose states the standard action;
            # provocation is the transcribed table's (command word never
            # provokes).
            self.assertEqual((policies[family]['defaultAction'], policies[family]['provokes']),
                             ('standard', False), family)
            self.assertEqual(policies[family]['provocationSource']['file'], 'ACTIONS IN COMBAT.txt', family)
        for family in ('wondrous', 'rod'):
            # The action varies from item to item; provocation is the table's.
            self.assertIsNone(policies[family]['defaultAction'], family)
            self.assertIs(policies[family]['provokes'], False, family)
            self.assertIs(policies[family]['requiresItemProse'], True, family)
            self.assertEqual(policies[family]['provocationSource']['file'], 'ACTIONS IN COMBAT.txt', family)
        sources = {row['source']['file'] for row in policies.values()}
        self.assertEqual(sources, {'POTIONS RINGS AND RODS.txt', 'MAGICAL ARMOR.txt', 'MAGICAL WEAPONS.txt',
                                   'WONDROUS ITEMS.txt'})

    def test_family_resolution(self):
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['magic:rings:ram']), 'ring')
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['magic:ring-protection-2']), 'ring')
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['weapon:longsword']), 'weapon')
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['armor:shield-heavy-steel']), 'shield')
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['armor:chainmail']), 'armor')
        self.assertEqual(item_family(CORE, CORE['inventory']['itemsById']['magic:wondrous:decanter-of-endless-water']),
                         'wondrous')
        composed = dict(id='custom:abc', baseItemId='weapon:longsword')
        self.assertEqual(item_family(CORE, composed), 'weapon')
        with self.assertRaises(ValueError):
            item_family(CORE, dict(id='custom:def'))


class RingCommandWordTest(unittest.TestCase):
    def test_worn_ring_activates_without_provoke(self):
        worn = worn_ring()
        plan = command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds'], plan['active']),
                         ('standard', False, [], False))
        encounter = battle()
        updated, spent, receipt = speak_command_word(CORE, worn, encounter, 'hero', 'ring-1',
                                                     attempt_id='a1', power_id='ram-attack', toggle=True)
        self.assertEqual(spent['actions']['standard'], 0)
        self.assertTrue(updated['itemsByInstanceId']['ring-1']['state']['commandWordPowersById']['ram-attack']['active'])
        self.assertEqual(receipt['attemptId'], 'a1')
        self.assertFalse(worn['itemsByInstanceId']['ring-1']['state'].get('commandWordPowersById') or {})

    def test_carried_ring_is_not_in_use_position(self):
        state = carried('magic:rings:ram', 'ring-1')
        plan = command_word_plan(CORE, state, 'hero', 'ring-1', power_id='ram-attack')
        self.assertEqual(plan['blockerIds'], ['item-not-in-use-position'])

    def test_toggle_off_and_duplicate_attempt(self):
        worn = worn_ring()
        encounter = battle()
        updated, _, _ = speak_command_word(CORE, worn, encounter, 'hero', 'ring-1',
                                           attempt_id='a1', power_id='ram-attack', toggle=True)
        off, _, receipt = speak_command_word(CORE, updated, encounter, 'hero', 'ring-1',
                                             attempt_id='a2', power_id='ram-attack', toggle=False)
        self.assertFalse(off['itemsByInstanceId']['ring-1']['state']['commandWordPowersById']['ram-attack']['active'])
        self.assertFalse(receipt['active'])
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            speak_command_word(CORE, updated, encounter, 'hero', 'ring-1',
                               attempt_id='a1', power_id='ram-attack', toggle=True)

    def test_rings_with_exceptional_prose_activation_confirm_their_facts(self):
        worn = worn_ring()
        plan = command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack',
                                 caller_action='free', caller_provokes=False)
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']), ('free', False, []))
        with self.assertRaisesRegex(ValueError, 'Prose-confirmed activation facts'):
            command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack',
                              caller_action='whenever', caller_provokes=False)


class WeaponAndArmorTest(unittest.TestCase):
    def test_weapon_must_be_wielded(self):
        state = carried('weapon:longsword', 'sword-1')
        plan = command_word_plan(CORE, state, 'hero', 'sword-1', power_id='keen-edge-call')
        self.assertEqual(plan['blockerIds'], ['item-not-in-use-position'])
        held = held_weapon()
        plan = command_word_plan(CORE, held, 'hero', 'sword-1', power_id='keen-edge-call')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         ('standard', False, []))
        # An item's own prose may confirm an exception to the table's rule.
        confirmed = command_word_plan(CORE, held, 'hero', 'sword-1', power_id='keen-edge-call',
                                      caller_provokes=True)
        self.assertEqual((confirmed['action'], confirmed['provokes'], confirmed['blockerIds']),
                         ('standard', True, []))

    def test_armor_and_shield_must_be_worn(self):
        state = carried('armor:chainmail', 'mail-1')
        plan = command_word_plan(CORE, state, 'hero', 'mail-1', power_id='glamour')
        self.assertEqual(plan['blockerIds'], ['item-not-in-use-position'])
        worn = equip_item(CORE, state, 'hero', 'mail-1')
        plan = command_word_plan(CORE, worn, 'hero', 'mail-1', power_id='glamour')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         ('standard', False, []))
        shield_state = carried('armor:shield-heavy-steel', 'shield-1')
        plan = command_word_plan(CORE, shield_state, 'hero', 'shield-1', power_id='arrow-catching')
        self.assertEqual(plan['blockerIds'], ['item-not-in-use-position'])
        equipped_shield = equip_item(CORE, shield_state, 'hero', 'shield-1', hand='offhand')
        plan = command_word_plan(CORE, equipped_shield, 'hero', 'shield-1', power_id='arrow-catching',
                                 caller_provokes=False)
        self.assertEqual(plan['blockerIds'], [])

    def test_toggle_and_count_are_caller_confirmed_facts(self):
        worn = equip_item(CORE, carried('armor:chainmail', 'mail-1'), 'hero', 'mail-1')
        encounter = battle()
        updated, _, receipt = speak_command_word(CORE, worn, encounter, 'hero', 'mail-1', caller_provokes=True,
                                                 attempt_id='m1', power_id='glamour', toggle=True)
        self.assertTrue(updated['itemsByInstanceId']['mail-1']['state']['commandWordPowersById']['glamour']['active'])
        self.assertEqual(receipt['active'], True)


class WondrousCommandWordTest(unittest.TestCase):
    def test_the_action_comes_from_the_item_prose_and_provocation_from_the_table(self):
        state = carried('magic:wondrous:decanter-of-endless-water', 'decanter-1')
        plan = command_word_plan(CORE, state, 'hero', 'decanter-1', power_id='geyser')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         (None, False, ['confirm-action-from-the-item-prose']))
        # The item's prose may still confirm an exceptional provocation.
        plan = command_word_plan(CORE, state, 'hero', 'decanter-1', power_id='geyser',
                                 caller_action='standard', caller_provokes=True)
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']), ('standard', True, []))
        plan = command_word_plan(CORE, state, 'hero', 'decanter-1', power_id='geyser',
                                 caller_action='standard')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']), ('standard', False, []))

    def test_daily_use_counters_reset_per_day_and_refuse_backwards_clocks(self):
        state = carried('magic:wondrous:decanter-of-endless-water', 'decanter-1')
        encounter = battle()
        facts = dict(caller_action='standard', caller_provokes=True)
        updated, _, receipt = speak_command_word(CORE, state, encounter, 'hero', 'decanter-1',
                                                 attempt_id='d1', power_id='fountain', daily_limit=2, day_id=3, **facts)
        self.assertEqual(receipt['usage'], dict(dayId=3, uses=1, usesRemaining=1))
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, updated, encounter, 'hero', 'decanter-1',
                               attempt_id='d2', power_id='fountain', daily_limit=1, day_id=3, **facts)
        exhausted, _, _ = speak_command_word(CORE, updated, encounter, 'hero', 'decanter-1',
                                             attempt_id='d3', power_id='fountain', daily_limit=2, day_id=3, **facts)
        plan = command_word_plan(CORE, exhausted, 'hero', 'decanter-1', power_id='fountain',
                                 daily_limit=2, day_id=3, **facts)
        self.assertEqual(plan['blockerIds'], ['no-daily-uses-remaining'])
        next_day, _, receipt = speak_command_word(CORE, exhausted, encounter, 'hero', 'decanter-1',
                                                  attempt_id='d4', power_id='fountain', daily_limit=2, day_id=4, **facts)
        self.assertEqual(receipt['usage'], dict(dayId=4, uses=1, usesRemaining=1))
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            speak_command_word(CORE, next_day, encounter, 'hero', 'decanter-1',
                               attempt_id='d5', power_id='fountain', daily_limit=2, day_id=3, **facts)
        with self.assertRaisesRegex(ValueError, 'campaign day number'):
            speak_command_word(CORE, state, encounter, 'hero', 'decanter-1',
                               attempt_id='d6', power_id='fountain', daily_limit=2, **facts)

    def test_proximity_exceptions_are_explicit_and_only_wondrous(self):
        ally_state = carried('magic:wondrous:decanter-of-endless-water', 'decanter-1', actor='ally')
        plan = command_word_plan(CORE, ally_state, 'hero', 'decanter-1', power_id='geyser',
                                 caller_action='standard', caller_provokes=True)
        self.assertEqual(plan['blockerIds'], ['item-not-in-use-position'])
        plan = command_word_plan(CORE, ally_state, 'hero', 'decanter-1', power_id='geyser',
                                 caller_action='standard', caller_provokes=True,
                                 proximity_exception_confirmed=True)
        self.assertEqual(plan['blockerIds'], [])
        dropped, _ = add_item(CORE, new_inventory(), 'magic:wondrous:decanter-of-endless-water',
                              dict(kind='world', locationId='dungeon-floor'), instance_id='decanter-1')
        plan = command_word_plan(CORE, dropped, 'hero', 'decanter-1', power_id='geyser',
                                 caller_action='standard', caller_provokes=True,
                                 proximity_exception_confirmed=True)
        self.assertEqual(plan['blockerIds'], ['item-not-accessible-to-the-activating-actor'])


class RageBlockingTest(unittest.TestCase):
    def test_raging_barbarians_cannot_speak_command_words(self):
        worn = worn_ring()
        plan = command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack',
                                 rage_state=dict(id='raging'))
        self.assertEqual(plan['blockerIds'], ['activation-blocked-while-raging'])
        for state_id in ('inactive', 'spent'):
            plan = command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack',
                                     rage_state=dict(id=state_id))
            self.assertEqual(plan['blockerIds'], [], state_id)
        with self.assertRaisesRegex(ValueError, 'activation-blocked-while-raging'):
            speak_command_word(CORE, worn, battle(), 'hero', 'ring-1', attempt_id='r1',
                               power_id='ram-attack', toggle=True, rage_state=dict(id='raging'))

    def test_unknown_rage_states_fail_closed(self):
        worn = worn_ring()
        with self.assertRaises(ValueError):
            command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack', rage_state=dict(id='furious'))
        with self.assertRaises(ValueError):
            command_word_plan(CORE, worn, 'hero', 'ring-1', power_id='ram-attack', rage_state='raging')


class RefusedFamiliesTest(unittest.TestCase):
    def test_other_families_keep_their_own_workflows(self):
        for item_id, instance_id in (('magic:potions-oils:cure-light-wounds-potion', 'potion-1'),
                                     ('magic:wand-light', 'wand-1'),
                                     ('magic:arcane-scrolls:1:obscuring-mist', 'scroll-1'),
                                     ('magic:cursed:ring-of-clumsiness', 'cursed-1')):
            state = carried(item_id, instance_id)
            with self.assertRaisesRegex(ValueError, 'no transcribed policy'):
                command_word_plan(CORE, state, 'hero', instance_id, power_id='power')

    def test_everyday_rings_are_not_magic(self):
        state = carried('gear:signet-ring', 'ring-1')
        with self.assertRaisesRegex(ValueError, 'Cannot determine the activation family'):
            command_word_plan(CORE, state, 'hero', 'ring-1', power_id='engraving')


class UseActivatedGuardTest(unittest.TestCase):
    def test_worn_and_held_items_pass(self):
        guard = use_activated_guard(CORE, worn_ring(), 'hero', 'ring-1')
        self.assertEqual((guard['family'], guard['activation']), ('ring', 'works-while-used-in-its-intended-manner'))
        guard = use_activated_guard(CORE, held_weapon(), 'hero', 'sword-1')
        self.assertEqual(guard['family'], 'weapon')
        worn = equip_item(CORE, carried('armor:chainmail', 'mail-1'), 'hero', 'mail-1')
        self.assertEqual(use_activated_guard(CORE, worn, 'hero', 'mail-1')['family'], 'armor')
        carried_wondrous = carried('magic:wondrous:decanter-of-endless-water', 'decanter-1')
        self.assertEqual(use_activated_guard(CORE, carried_wondrous, 'hero', 'decanter-1')['family'], 'wondrous')

    def test_pack_storage_grants_nothing(self):
        for state, instance_id in ((carried('magic:rings:ram', 'ring-1'), 'ring-1'),
                                   (carried('weapon:longsword', 'sword-1'), 'sword-1'),
                                   (carried('armor:chainmail', 'mail-1'), 'mail-1')):
            with self.assertRaisesRegex(ValueError, 'not in its use position'):
                use_activated_guard(CORE, state, 'hero', instance_id)
        with self.assertRaisesRegex(ValueError, 'no transcribed policy|use-activated under a generic policy'):
            use_activated_guard(CORE, carried('magic:potions-oils:cure-light-wounds-potion', 'potion-1'),
                                'hero', 'potion-1')


if __name__ == '__main__':
    unittest.main()


class ProvocationRulingTest(unittest.TestCase):
    """2026-12-07 corpus ruling: Table: Actions in Combat is transcribed.

    Command-word activation never provokes ("Spell Trigger, Command Word, or
    Use-Activated Items: ... does not provoke attacks of opportunity", backed by
    the table row "Activate a magic item other than a potion or oil — No");
    the item prose's standard action stands and `caller_provokes` keeps
    confirming prose exceptions only.
    """

    def test_command_word_provocation_follows_the_transcribed_table(self):
        state = carried('armor:chainmail', 'mail-1')
        worn = equip_item(CORE, state, 'hero', 'mail-1')
        plan = command_word_plan(CORE, worn, 'hero', 'mail-1', power_id='glamour')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         ('standard', False, []))
        # An item's own prose may confirm an exception to the table's rule.
        confirmed = command_word_plan(CORE, worn, 'hero', 'mail-1', power_id='glamour',
                                      caller_provokes=True)
        self.assertEqual((confirmed['action'], confirmed['provokes'], confirmed['blockerIds']),
                         ('standard', True, []))
        # A ring needs no confirmation: its prose states no provocation.
        plan = command_word_plan(CORE, worn_ring(), 'hero', 'ring-1', power_id='ram')
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         ('standard', False, []))
