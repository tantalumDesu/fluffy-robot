"""Actors exiting encounters: submit, flee, die, fall unconscious."""
import unittest

from tools.core_cache import load_core
from tools.campaign_ledger import advance_encounter_turn, close_encounter, new_campaign_ledger, open_encounter
from tools.encounter_exits import (carried_root_instance_ids, exited_actor_ids,
                                   remove_encounter_actor)
from tools.encounter_membership import custody_blockers
from tools.game_time import end_turn, new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory

CORE = load_core()


def acting_encounter(*roster):
    encounter, _ = start_next_turn(new_encounter(list(roster or ('hero', 'rival', 'goblin'))))
    return encounter


def inventory_with(*, hero_equipped=False):
    inventory = new_inventory()
    state, sword = add_item(CORE, inventory, 'weapon:longsword', dict(kind='carrier', actorId='hero'),
                            owner_id='hero')
    if hero_equipped:
        state = equip_item(CORE, state, 'hero', sword, hand='primary')
    state, potion = add_item(CORE, state, 'magic:potions-oils:mage-armor-potion',
                             dict(kind='carrier', actorId='hero'), owner_id='hero')
    state, dagger = add_item(CORE, state, 'weapon:dagger', dict(kind='carrier', actorId='goblin'),
                             owner_id='goblin')
    return state, dict(sword=sword, potion=potion, dagger=dagger)


class ExitRemovalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_a_fleeing_actor_leaves_the_order_and_the_turn_skips_them(self):
        encounter = acting_encounter('hero', 'rival', 'goblin')  # hero is acting
        encounter, _, receipt = remove_encounter_actor(
            self.core, encounter, new_inventory(), 'goblin', outcome='flees',
            reason="sees the fighter's blade and bolts", location_id='room:north-door')
        self.assertEqual(encounter['order'], ['hero', 'rival'])
        self.assertEqual(encounter['index'], 0)  # hero is still the acting actor
        encounter, _ = end_turn(encounter)
        encounter, _ = start_next_turn(encounter)
        self.assertEqual(encounter['order'][encounter['index']], 'rival')  # goblin's slot is gone
        self.assertEqual(exited_actor_ids(encounter), ['goblin'])
        self.assertEqual(receipt['outcome'], 'flees')
        self.assertIn('bolts', receipt['ruling']['text'])
        self.assertEqual(receipt['ruling']['context']['kind'], 'encounter-exit')

    def test_removing_the_previous_actor_keeps_the_next_turn_landing_right(self):
        encounter = acting_encounter('hero', 'rival', 'goblin')
        encounter, _ = end_turn(encounter)  # hero acted; index still points at hero
        encounter, _, _ = remove_encounter_actor(self.core, encounter, new_inventory(),
                                                 'hero', outcome='dies',
                                                 reason='the duel was lost', location_id='room:center')
        encounter, _ = start_next_turn(encounter)
        self.assertEqual(encounter['order'][encounter['index']], 'rival')

    def test_the_exit_records_the_reason_round_and_clock(self):
        encounter = acting_encounter('hero', 'goblin')
        encounter, _, receipt = remove_encounter_actor(
            self.core, encounter, new_inventory(), 'goblin', outcome='submits',
            reason='drops the blade and kneels', location_id='room:center')
        record = encounter['exits'][-1]
        self.assertEqual(record['reason'], 'drops the blade and kneels')
        self.assertEqual(record['outcome'], 'submits')
        self.assertEqual(record['round'], 1)
        self.assertGreaterEqual(record['atSeconds'], encounter['startSeconds'])


class GearDropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_a_dying_actor_gear_drops_at_their_location(self):
        encounter = acting_encounter('hero', 'goblin')
        inventory, keys = inventory_with()
        encounter, inventory, receipt = remove_encounter_actor(
            self.core, encounter, inventory, 'goblin', outcome='dies',
            reason='the second arrow finds the throat', location_id='room:center')
        self.assertEqual(receipt['droppedInstanceIds'], [keys['dagger']])
        dropped = inventory['itemsByInstanceId'][keys['dagger']]['location']
        self.assertEqual(dropped['kind'], 'world')
        self.assertEqual(dropped['locationId'], 'room:center')
        self.assertTrue(dropped['dropped'])
        self.assertEqual(dropped['droppedByActorId'], 'goblin')
        self.assertEqual(inventory['itemsByInstanceId'][keys['dagger']]['currentOwnerId'],
                         'goblin')  # looting assigns ownership — an ordinary transfer

    def test_an_equipped_weapon_unequips_as_it_drops(self):
        encounter = acting_encounter('rival', 'hero')  # rival acts; hero may flee mid-others'-turn
        inventory, keys = inventory_with(hero_equipped=True)
        encounter, inventory, _ = remove_encounter_actor(
            self.core, encounter, inventory, 'hero', outcome='flees',
            reason='breaks off the lost duel', location_id='room:west-door')
        dropped = inventory['itemsByInstanceId'][keys['sword']]['location']
        self.assertEqual(dropped['kind'], 'world')
        self.assertNotIn(keys['sword'], inventory['equipmentByActorId'].get('hero', {}))
        self.assertEqual(carried_root_instance_ids(inventory, 'hero'), [])

    def test_an_unconscious_actor_keeps_their_gear(self):
        encounter = acting_encounter('hero', 'goblin')
        inventory, keys = inventory_with()
        encounter, inventory, receipt = remove_encounter_actor(
            self.core, encounter, inventory, 'goblin', outcome='unconscious',
            reason='the sleep spell takes hold')
        self.assertEqual(receipt['droppedInstanceIds'], [])
        carried = inventory['itemsByInstanceId'][keys['dagger']]['location']
        self.assertEqual(carried, dict(kind='carrier', actorId='goblin'))

    def test_the_drop_outcomes_demand_a_location_and_unconscious_takes_none(self):
        encounter = acting_encounter('hero', 'goblin')
        with self.assertRaisesRegex(ValueError, 'Name the location'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'goblin',
                                   outcome='submits', reason='kneels')
        with self.assertRaisesRegex(ValueError, 'Name the location'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'goblin',
                                   outcome='flees', reason='bolts', location_id='')
        remove_encounter_actor(self.core, encounter, new_inventory(), 'goblin',
                               outcome='unconscious', reason='out cold')


class CustodyReevaluatedTest(unittest.TestCase):
    """The membership gate re-evaluates by itself once the actor leaves."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_gear_on_the_ground_has_no_carrier_and_blocks_nothing(self):
        encounter = acting_encounter('hero', 'rival', 'goblin')
        inventory, keys = inventory_with()
        encounter, inventory, _ = remove_encounter_actor(
            self.core, encounter, inventory, 'goblin', outcome='flees',
            reason='bolts for the treeline', location_id='room:north-door')
        self.assertEqual(custody_blockers(inventory, encounter, 'rival', keys['dagger']), [])

    def test_gear_on_an_unconscious_body_blocks_until_the_looter_takes_it(self):
        encounter = acting_encounter('hero', 'rival', 'goblin')
        inventory, keys = inventory_with()
        encounter, inventory, _ = remove_encounter_actor(
            self.core, encounter, inventory, 'goblin', outcome='unconscious',
            reason='out cold')
        self.assertEqual(custody_blockers(inventory, encounter, 'rival', keys['dagger']),
                         ['carrier-not-in-the-encounter'])
        self.assertEqual(custody_blockers(inventory, encounter, 'goblin', keys['dagger']),
                         ['actor-not-in-the-encounter'])  # the exited actor cannot act


class ExitGuardsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_exiting_actor_cannot_be_mid_turn(self):
        encounter = acting_encounter('hero', 'goblin')  # hero acting; goblin is fine to remove
        with self.assertRaisesRegex(ValueError, "End the exiting actor's turn first"):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'hero',
                                   outcome='flees', reason='mid-turn flight', location_id='x')

    def test_a_mounted_actor_refuses_and_the_rider_removal_clears_the_mount(self):
        encounter = acting_encounter('hero', 'rival', 'pony')
        encounter['mountedByRiderId'] = {'rival': 'pony'}
        with self.assertRaisesRegex(ValueError, 'The mount leaves with its rider'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'pony',
                                   outcome='flees', reason='pony bolts', location_id='x')
        encounter, _, _ = remove_encounter_actor(self.core, encounter, new_inventory(),
                                                 'rival', outcome='dies',
                                                 reason='falls from the saddle', location_id='x')
        self.assertNotIn('rival', encounter.get('mountedByRiderId', {}))

    def test_the_outcome_the_actor_and_the_reason_are_all_mandatory(self):
        encounter = acting_encounter('hero', 'goblin')
        with self.assertRaisesRegex(ValueError, 'Outcome must be one of'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'goblin',
                                   outcome='vanishes', reason='poof', location_id='x')
        with self.assertRaisesRegex(ValueError, 'not in this encounter'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'stranger',
                                   outcome='flees', reason='was never here', location_id='x')
        with self.assertRaisesRegex(ValueError, 'Record why'):
            remove_encounter_actor(self.core, encounter, new_inventory(), 'goblin',
                                   outcome='flees', reason='   ', location_id='x')


class EndStateTest(unittest.TestCase):
    """A shrunken encounter still reaches its end-state and closes."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_an_encounter_where_one_actor_submits_still_closes(self):
        ledger = new_campaign_ledger(day_id=1)
        ledger, encounter = open_encounter(ledger, ['hero', 'goblin'])
        ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
        self.assertTrue(report['turnStarted'])
        encounter, _, _ = remove_encounter_actor(CORE, encounter, ledger['inventory'],
                                                 'goblin', outcome='submits',
                                                 reason='the shield wall broke', location_id='room:center')
        encounter, _ = end_turn(encounter)
        ledger, encounter, _, _ = advance_encounter_turn(ledger, encounter)  # the fight goes on
        encounter, _ = end_turn(encounter)
        ledger, report = close_encounter(ledger, encounter,
                                         end_seconds=ledger['clock']['gameSeconds'] + 60)
        self.assertTrue(report['encounterClosed'])
        self.assertEqual(encounter['order'], ['hero'])
        self.assertEqual(exited_actor_ids(encounter), ['goblin'])


if __name__ == '__main__':
    unittest.main()
