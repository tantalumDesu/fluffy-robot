"""Player-to-player interaction: aid another, ally buffs, and item swaps."""
import unittest

from tools.actor_state import new_state
from tools.core_cache import load_core
from tools.game_time import new_campaign_clock
from tools.item_custody import add_item
from tools.player_interactions import (aid_another, aid_skill_check, cast_on_ally,
                                       stacked_aid_bonus, swap_items)

CORE = load_core()


class AidAnotherTest(unittest.TestCase):
    def test_the_printed_combat_rule(self):
        receipt = aid_another(helperId='ben', recipientId='aria', opponentId='ogre-1',
                              attackRoll=12, choice='attack')
        self.assertEqual(receipt['effectId'], 'aid-another')
        self.assertEqual(receipt['source'], dict(file='SPECIAL ATTACKS.txt', line=19))
        self.assertEqual(receipt['bonus'], 2)
        self.assertTrue(receipt['succeeded'])
        self.assertEqual(receipt['choice'], 'attack')
        self.assertEqual(receipt['window'],
                         "until the beginning of the helper's next turn")

    def test_a_missed_aid_grants_nothing(self):
        receipt = aid_another(helperId='ben', recipientId='aria', opponentId='ogre-1',
                              attackRoll=7, choice='ac')
        self.assertFalse(receipt['succeeded'])
        self.assertEqual(receipt['bonus'], 0)
        self.assertEqual(stacked_aid_bonus([receipt]), 0)

    def test_similar_bonuses_stack(self):
        receipts = [
            aid_another(helperId='ben', recipientId='aria', opponentId='ogre-1',
                        attackRoll=12, choice='attack'),
            aid_another(helperId='cid', recipientId='aria', opponentId='ogre-1',
                        attackRoll=15, choice='attack'),
            aid_another(helperId='dee', recipientId='aria', opponentId='ogre-1',
                        attackRoll=11, choice='ac'),
            aid_another(helperId='eve', recipientId='aria', opponentId='ogre-2',
                        attackRoll=14, choice='attack')]
        self.assertEqual(stacked_aid_bonus(receipts, opponentId='ogre-1',
                                           choice='attack'), 4)
        self.assertEqual(stacked_aid_bonus(receipts, opponentId='ogre-1', choice='ac'), 2)

    def test_the_helper_only_names_the_printed_choices(self):
        with self.assertRaisesRegex(ValueError, "chooses 'attack' or 'ac'"):
            aid_another(helperId='ben', recipientId='aria', opponentId='ogre-1',
                        attackRoll=12, choice='initiative')
        with self.assertRaisesRegex(ValueError, 'attack total'):
            aid_another(helperId='ben', recipientId='aria', opponentId='ogre-1',
                        attackRoll='12', choice='attack')

    def test_skill_assists_record_the_action_and_leave_the_bonus_to_the_dm(self):
        receipt = aid_skill_check(helperId='ben', recipientId='aria', skillId='climb')
        self.assertEqual(receipt['effectId'], 'aid-skill-check')
        self.assertIsNone(receipt['bonus'])
        self.assertIn('the DM sets it', receipt['note'])
        self.assertEqual(aid_skill_check(helperId='ben', recipientId='aria',
                                         skillId='climb', bonus=2)['bonus'], 2)


class AllyBuffTest(unittest.TestCase):
    def test_a_buff_lands_on_the_allies_sheet(self):
        clock = new_campaign_clock(game_seconds=0)
        caster, ally = cast_on_ally(
            CORE, new_state(), new_state(), 'bulls-strength', 8, clock,
            lambda sides: sides)
        self.assertEqual(len(ally['spellInstances']), 1)
        self.assertEqual(ally['spellInstances'][0]['spellId'], 'bulls-strength')
        self.assertEqual(caster['spellInstances'], [])


class ItemSwapTest(unittest.TestCase):
    def test_two_carriers_exchange_without_duplicating(self):
        state, sword = add_item(CORE, new_campaign_ledger_inventory(), 'weapon:longsword',
                                dict(kind='carrier', actorId='aria'))
        state, cloak = add_item(CORE, state, 'magic:wondrous:cloak-of-resistance-1',
                                dict(kind='carrier', actorId='ben'))
        swapped = swap_items(
            CORE, state,
            dict(instanceId=sword, newOwnerId='ben',
                 destination=dict(kind='carrier', actorId='ben'),
                 access=dict(access_confirmed=True)),
            dict(instanceId=cloak, newOwnerId='aria',
                 destination=dict(kind='carrier', actorId='aria'),
                 access=dict(access_confirmed=True)))
        items = swapped['itemsByInstanceId']
        self.assertEqual(items[sword]['currentOwnerId'], 'ben')
        self.assertEqual(items[cloak]['currentOwnerId'], 'aria')
        self.assertEqual(len(items), 2)

    def test_a_refused_swap_changes_nothing(self):
        from copy import deepcopy

        state, sword = add_item(CORE, new_campaign_ledger_inventory(), 'weapon:longsword',
                                dict(kind='carrier', actorId='aria'))
        before = deepcopy(state)
        with self.assertRaisesRegex(ValueError, 'Swap refused'):
            swap_items(
                CORE, state,
                dict(instanceId='ghost-instance', newOwnerId='ben',
                     destination=dict(kind='carrier', actorId='ben'),
                     access=dict(access_confirmed=True)),
                dict(instanceId=sword, newOwnerId='aria',
                     destination=dict(kind='carrier', actorId='aria'),
                     access=dict(access_confirmed=True)))
        self.assertEqual(state, before)


def new_campaign_ledger_inventory():
    from tools.item_custody import new_inventory

    return new_inventory()


if __name__ == '__main__':
    unittest.main()
