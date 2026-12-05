"""The container family — bags of holding, haversack, portable hole, quiver.

The container machine types the placement and retrieval transactions: the
stated weight limits (per compartment when the container splits one), the
quiver's per-compartment count limits, the bag's overload-gated full-round
retrieval against the ordinary backpack's stated limit, the haversack's
never-provoking move retrieval, the inside-out spill with its put-right
gate, and the bag/hole rupture pair. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_containers import (place_in_container, put_bag_right,
                                   retrieve_from_container, turn_inside_out)
from tools.item_custody import add_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('bag-of-holding-type-i', 'bag-of-holding-type-ii', 'bag-of-holding-type-iii',
         'bag-of-holding-type-iv', 'handy-haversack', 'portable-hole', 'efficient-quiver')


def clock(seconds=1000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(inventory, item_id, actor_id='hero'):
    inventory, key = add_item(CORE, inventory, item_id,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


class ContainerTypingTest(unittest.TestCase):
    """Seven containers type with their stated limits and retrieval facts."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertIn('containerProfile', item, slug)

    def test_the_bags_stated_limits(self):
        expected = {'type-i': (15, 250, 30), 'type-ii': (25, 500, 70),
                    'type-iii': (35, 1000, 150), 'type-iv': (60, 1500, 250)}
        for suffix, (weight, limit, volume) in expected.items():
            item = ITEMS['magic:wondrous:bag-of-holding-' + suffix]
            profile = item['containerProfile']
            self.assertEqual((item['weightLb'], profile['contentsWeightLimitLb'],
                              profile['contentsVolumeLimitCuFt']), (weight, limit, volume))
            self.assertEqual(profile['retrieval']['ordinaryBackpackComparable'],
                             'gear:backpack-empty')
            self.assertEqual(profile['livingCreatures'], dict(surviveMinutes=10,
                                                              then='suffocate'))
            self.assertTrue(profile['turnInsideOut']['unusableUntilPutRight'])

    def test_the_haversack_and_quiver_retrievals(self):
        haversack = ITEMS['magic:wondrous:handy-haversack']['containerProfile']
        self.assertEqual(haversack['retrieval']['action'], 'move')
        self.assertTrue(haversack['retrieval']['alwaysOnTop'])
        self.assertFalse(haversack['retrieval']['provokesAttackOfOpportunity'])
        quiver = ITEMS['magic:wondrous:efficient-quiver']['containerProfile']
        self.assertEqual(quiver['retrieval'],
                         dict(comparableTo='a regular quiver or scabbard'))

    def test_the_hole_stamps_space_and_rupture(self):
        item = ITEMS['magic:wondrous:portable-hole']
        profile = item['containerProfile']
        self.assertEqual(item['weightLb'], 0)
        self.assertEqual(profile['space'], dict(diameterFt=6, depthFt=10,
                                                foldsTo='as small as a pocket handkerchief'))
        self.assertEqual(profile['air'], dict(oneMediumOrTwoSmallCreaturesForMinutes=10))
        self.assertEqual(profile['rupture']['pairedItemId'],
                         'magic:wondrous:bag-of-holding')


class BagPlacementTest(unittest.TestCase):
    """Weight limits, the overload-gated retrieval, the inside-out spill."""

    def bag(self, slug='bag-of-holding-type-i'):
        state, key = carry(new_inventory(), 'magic:wondrous:' + slug)
        return state, key

    def test_weight_limits_refuse_overload(self):
        state, key = self.bag()
        for i in range(6):
            state, mail = carry(state, 'armor:chainmail')
            state, receipt = place_in_container(CORE, state, mail, key)
        self.assertEqual(receipt['contentWeightLb'], 240.0)
        state, extra = carry(state, 'armor:chainmail')
        with self.assertRaisesRegex(ValueError, 'against a stated 250 lb limit'):
            place_in_container(CORE, state, extra, key)

    def test_retrieval_costs_move_until_the_backpack_comparable(self):
        state, key = self.bag()
        state, mail = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, mail, key)
        encounter = clock()
        state, spent, receipt = retrieve_from_container(CORE, state, mail,
                                                        encounter=encounter,
                                                        retriever_id='hero')
        self.assertEqual(receipt['action'], 'move')
        self.assertIsNone(receipt['provokesAttackOfOpportunity'])
        # Two chainmails (80 lb) exceed the ordinary backpack's stated 60 lb:
        # the retrieval becomes a full-round action.
        state, _ = place_in_container(CORE, state, mail, key)
        state, mail2 = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, mail2, key)
        encounter = clock()
        state, spent, receipt = retrieve_from_container(CORE, state, mail,
                                                        encounter=encounter,
                                                        retriever_id='hero')
        self.assertEqual(receipt['action'], 'full-round')

    def test_inside_out_spills_and_gates_reuse(self):
        state, key = self.bag()
        state, mail = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, mail, key)
        state, receipt = turn_inside_out(CORE, state, key, location_id='room-1')
        self.assertEqual(receipt['spilledInstanceIds'], [mail])
        self.assertEqual(state['itemsByInstanceId'][mail]['location'],
                         dict(kind='world', locationId='room-1'))
        self.assertTrue(state['itemsByInstanceId'][key]['state']['insideOut'])
        state, more = carry(state, 'weapon:greatsword')
        with self.assertRaisesRegex(ValueError, 'put it right'):
            place_in_container(CORE, state, more, key)
        state, receipt = put_bag_right(state, key)
        state, _ = place_in_container(CORE, state, more, key)
        self.assertEqual(state['itemsByInstanceId'][more]['location']['containerInstanceId'],
                         key)


class CompartmentTest(unittest.TestCase):
    """The haversack splits its limits; the quiver counts its objects."""

    def haversack(self):
        state, key = carry(new_inventory(), 'magic:wondrous:handy-haversack')
        return state, key

    def test_a_compartment_is_required_and_weight_scoped(self):
        state, key = self.haversack()
        state, mail = carry(state, 'armor:chainmail')
        with self.assertRaisesRegex(ValueError, 'Choose a compartment'):
            place_in_container(CORE, state, mail, key)
        state, sword = carry(state, 'weapon:greatsword')
        state, _ = place_in_container(CORE, state, sword, key, compartment_id='pouch-left')
        self.assertEqual(state['itemsByInstanceId'][sword]['state']['compartmentId'],
                         'pouch-left')
        # Pouch weight stays scoped to its compartment: the main compartment
        # still takes its full 80 lb, and an 81-lb load refuses.
        state, heavy = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, heavy, key, compartment_id='main')
        state, more = carry(state, 'armor:chainmail')
        state, receipt = place_in_container(CORE, state, more, key, compartment_id='main')
        self.assertEqual(receipt['contentWeightLb'], 80.0)
        state, third = carry(state, 'armor:chainmail')
        with self.assertRaisesRegex(ValueError, 'against a stated 80 lb limit'):
            place_in_container(CORE, state, third, key, compartment_id='main')

    def test_retrieval_always_on_top_and_never_provoking(self):
        state, key = self.haversack()
        state, mail = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, mail, key, compartment_id='main')
        encounter = clock()
        state, spent, receipt = retrieve_from_container(CORE, state, mail,
                                                        encounter=encounter,
                                                        retriever_id='hero')
        self.assertEqual((receipt['action'], receipt['provokesAttackOfOpportunity'],
                          receipt['fromCompartmentId']), ('move', False, 'main'))

    def test_the_quiver_counts_its_objects(self):
        state, key = carry(new_inventory(), 'magic:wondrous:efficient-quiver')
        keys = []
        for i in range(60):
            state, arrow = carry(state, 'weapon:arrows-20')
            state, receipt = place_in_container(CORE, state, arrow, key,
                                                compartment_id='arrow')
            keys.append(arrow)
        with self.assertRaisesRegex(ValueError, 'already holds its stated 60 items'):
            state, arrow = carry(state, 'weapon:arrows-20')
            place_in_container(CORE, state, arrow, key, compartment_id='arrow')
        encounter = clock()
        state, spent, receipt = retrieve_from_container(CORE, state, keys[0],
                                                        encounter=encounter,
                                                        retriever_id='hero')
        self.assertEqual((receipt['action'], receipt['retrievalComparableTo']),
                         (None, 'a regular quiver or scabbard'))


class RuptureTest(unittest.TestCase):
    """The bag/hole pair: a rift into the void, or a gate that draws creatures."""

    def pair(self):
        state, bag = carry(new_inventory(), 'magic:wondrous:bag-of-holding-type-i')
        state, hole = carry(state, 'magic:wondrous:portable-hole')
        state, mail = carry(state, 'armor:chainmail')
        state, _ = place_in_container(CORE, state, mail, bag)
        return state, bag, hole, mail

    def test_hole_within_bag_opens_a_gate(self):
        state, bag, hole, mail = self.pair()
        state, receipt = place_in_container(CORE, state, hole, bag)
        self.assertEqual(receipt['rupture']['effect'], 'gate')
        self.assertEqual(receipt['rupture']['creaturesDrawn'],
                         dict(radiusFt=10, to='the Astral Plane', adjudicatedBy='caller'))
        for gone in (bag, hole, mail):
            self.assertNotIn(gone, state['itemsByInstanceId'])
        self.assertIn('destroying the portable hole and bag of holding',
                      receipt['rupture']['text'])

    def test_bag_within_hole_tears_a_rift(self):
        state, bag, hole, mail = self.pair()
        state, receipt = place_in_container(CORE, state, bag, hole)
        self.assertEqual(receipt['rupture']['effect'], 'rift')
        self.assertEqual(sorted(receipt['rupture']['destroyedInstanceIds']),
                         sorted([bag, hole, mail]))
        self.assertNotIn('creaturesDrawn', receipt['rupture'])
        self.assertEqual(len(state['itemsByInstanceId']), 0)

    def test_ordinary_containers_do_not_rupture(self):
        state, bag = carry(new_inventory(), 'magic:wondrous:bag-of-holding-type-i')
        state, haversack = carry(state, 'magic:wondrous:handy-haversack')
        state, _ = place_in_container(CORE, state, bag, haversack,
                                      compartment_id='main')
        self.assertEqual(state['itemsByInstanceId'][bag]['location']['containerInstanceId'],
                         haversack)


if __name__ == '__main__':
    unittest.main()
