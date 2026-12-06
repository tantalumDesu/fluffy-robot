"""The elemental commanding vessels — bowl, brazier, censer, stone.

The vessel machine types the commanding vessels' summoning transactions:
the consumed medium confirmed caller-side, the summoning words' full-round
action, the fixed elemental resolved from the summon machinery's registry,
the summon-monster equivalence landing on the shared effects pipeline at
the vessel's caster level, the one-at-a-time gate with its new-medium rule
(the first elemental must be recorded gone first), and the stone's 1d4-round
appearance delay. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.elemental_vessels import summon_elemental, vessel_elemental_gone
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, move_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
CREATURES = CORE['companions']['summonCreaturesById']
CATALOG = CORE['effects']['spellEffectsBySpellId']
VESSELS = ('bowl-of-commanding-water-elementals', 'brazier-of-commanding-fire-elementals',
           'censer-of-controlling-air-elementals', 'stone-of-controlling-earth-elementals')


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(inventory, slug, actor_id='hero'):
    inventory, key = add_item(CORE, inventory, 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


class VesselTypingTest(unittest.TestCase):
    """Four vessels type on the vessel machine; every medium resolves."""

    def test_the_typed_set(self):
        expected = {'bowl-of-commanding-water-elementals': ('water', 13, 'fresh-water'),
                    'brazier-of-commanding-fire-elementals': ('fire', 13, 'fire'),
                    'censer-of-controlling-air-elementals': ('air', 17, 'incense'),
                    'stone-of-controlling-earth-elementals': ('earth', 13, 'earth-or-stone')}
        for slug, (element, caster_level, base) in expected.items():
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            profile = item['elementalVesselProfile']
            self.assertEqual((profile['element'], profile['casterLevel'],
                              profile['baseMediumId']), (element, caster_level, base), slug)
            self.assertTrue(profile['oneAtATime'], slug)
            self.assertEqual(profile['newMediumGate']['reasons'],
                             ['dispelled', 'dismissed', 'slain'], slug)
            self.assertEqual(profile['worldResolution'],
                             'caller-side creature from companions.summonCreaturesById', slug)

    def test_every_medium_resolves_to_a_registered_creature_and_typed_equivalence(self):
        for slug in VESSELS:
            profile = ITEMS['magic:wondrous:' + slug]['elementalVesselProfile']
            for medium_id, medium in profile['mediumsById'].items():
                self.assertIn(medium['creatureId'], CREATURES, (slug, medium_id))
                self.assertIn(medium['summonSpellId'], CATALOG, (slug, medium_id))
                self.assertEqual(CATALOG[medium['summonSpellId']][0]['operation'],
                                 'summon-list', (slug, medium_id))
            self.assertIn(profile['baseMediumId'], profile['mediumsById'], slug)

    def test_the_stone_carries_the_appearance_delay_and_the_censer_cross_reference(self):
        stone = ITEMS['magic:wondrous:stone-of-controlling-earth-elementals']
        self.assertEqual(stone['elementalVesselProfile']['appearDelayDice'],
                         dict(dice='1d4', unit='round',
                              text='The elemental appears in 1d4 rounds'))
        censer = ITEMS['magic:wondrous:censer-of-controlling-air-elementals']
        upgrade = censer['elementalVesselProfile']['mediumsById']['incense-of-meditation']
        self.assertEqual(upgrade['crossReferenceItemId'],
                         'magic:wondrous:incense-of-meditation')
        self.assertEqual(ITEMS[upgrade['crossReferenceItemId']]['resolution'],
                         'supported-workflow')


class VesselSummoningTest(unittest.TestCase):
    """The summoning transaction and its gates, per the prose."""

    def summon(self, slug, medium_id, attempt_id='try-1', **overrides):
        inventory, key = carry(new_inventory(), slug)
        facts = dict(medium_id=medium_id, medium_confirmed=True,
                     confirmed_action='full-round', caller_provokes=False)
        facts.update(overrides)
        return summon_elemental(CORE, inventory, clock(), 'hero', key,
                                attempt_id=attempt_id, **facts), key

    def test_the_bowl_summons_its_large_water_elemental(self):
        (inventory, spent, effects, receipt), key = self.summon(
            'bowl-of-commanding-water-elementals', 'fresh-water')
        self.assertEqual(receipt['creatureId'], 'water-elemental-large')
        self.assertEqual(receipt['summonSpellId'], 'summon-monster-vi')
        self.assertEqual(receipt['casterLevel'], 13)
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(effects[-1]['expiry']['gameSeconds'], 9000 + 13 * 6)
        state = inventory['itemsByInstanceId'][key]['state']['vesselState']
        self.assertEqual(state['active']['creatureId'], 'water-elemental-large')
        self.assertIn('try-1', inventory['resolvedItemUses'])

    def test_the_upgrade_mediums_change_the_equivalence(self):
        cases = (('bowl-of-commanding-water-elementals', 'salt-water',
                  'water-elemental-huge', 'summon-monster-vii', 13),
                 ('brazier-of-commanding-fire-elementals', 'brimstone',
                  'fire-elemental-huge', 'summon-monster-vii', 13),
                 ('censer-of-controlling-air-elementals', 'incense-of-meditation',
                  'air-elemental-elder', 'summon-monster-ix', 17))
        for slug, medium_id, creature, spell, cl in cases:
            (inventory, spent, effects, receipt), key = self.summon(slug, medium_id)
            self.assertEqual((receipt['creatureId'], receipt['summonSpellId'],
                              receipt['casterLevel']), (creature, spell, cl), slug)

    def test_the_base_mediums_and_their_equivalences(self):
        cases = (('brazier-of-commanding-fire-elementals', 'fire',
                  'fire-elemental-large', 'summon-monster-vi', None),
                 ('censer-of-controlling-air-elementals', 'incense',
                  'air-elemental-large', 'summon-monster-vi', None),
                 ('stone-of-controlling-earth-elementals', 'earth-or-stone',
                  'earth-elemental-huge', 'summon-monster-vii', 2))
        for slug, medium_id, creature, spell, delay in cases:
            (inventory, spent, effects, receipt), key = self.summon(slug, medium_id,
                                                                    appear_delay_rounds=delay)
            self.assertEqual((receipt['creatureId'], receipt['summonSpellId']),
                             (creature, spell), slug)

    def test_the_stone_appears_in_1d4_rounds(self):
        with self.assertRaisesRegex(ValueError, 'Roll 1d4'):
            self.summon('stone-of-controlling-earth-elementals', 'earth-or-stone')
        with self.assertRaisesRegex(ValueError, 'Roll 1d4'):
            self.summon('stone-of-controlling-earth-elementals', 'earth-or-stone',
                        appear_delay_rounds=5)
        (inventory, spent, effects, receipt), key = self.summon(
            'stone-of-controlling-earth-elementals', 'earth-or-stone',
            appear_delay_rounds=3)
        self.assertEqual(receipt['appearDelayRounds'], 3)
        self.assertEqual(receipt['creatureId'], 'earth-elemental-huge')
        (inventory, spent, effects, receipt), key = self.summon(
            'stone-of-controlling-earth-elementals', 'sand-or-unhewn-stone',
            attempt_id='try-sand', appear_delay_rounds=1)
        self.assertEqual((receipt['creatureId'], receipt['summonSpellId']),
                         ('earth-elemental-large', 'summon-monster-vi'))

    def test_only_the_stone_takes_an_appearance_delay(self):
        with self.assertRaisesRegex(ValueError, 'no appearance delay applies'):
            self.summon('bowl-of-commanding-water-elementals', 'fresh-water',
                        appear_delay_rounds=2)

    def test_only_one_elemental_at_a_time(self):
        (inventory, spent, effects, receipt), key = self.summon(
            'bowl-of-commanding-water-elementals', 'fresh-water')
        with self.assertRaisesRegex(ValueError, 'Only one elemental at a time'):
            summon_elemental(CORE, inventory, clock(9010), 'hero', key,
                             attempt_id='try-2', medium_id='salt-water',
                             medium_confirmed=True, confirmed_action='full-round',
                             caller_provokes=False)
        # The gate is the prose's new-medium rule: nothing new until the
        # first elemental is recorded gone.
        inventory, gone = vessel_elemental_gone(CORE, inventory, key, now_seconds=9010,
                                                gone_by='slain')
        self.assertEqual(gone['status'], 'elemental-gone')
        self.assertEqual(gone['creatureId'], 'water-elemental-large')
        inventory, spent, effects, receipt = summon_elemental(
            CORE, inventory, clock(9010), 'hero', key, attempt_id='try-2',
            medium_id='salt-water', medium_confirmed=True, confirmed_action='full-round',
            caller_provokes=False)
        self.assertEqual(receipt['creatureId'], 'water-elemental-huge')
        state = inventory['itemsByInstanceId'][key]['state']['vesselState']
        self.assertEqual(state['active']['creatureId'], 'water-elemental-huge')
        self.assertEqual(state['lastGone'], dict(by='slain', atSeconds=9010,
                                                 creatureId='water-elemental-large'))

    def test_gone_needs_an_active_summon_and_a_confirmed_cause(self):
        inventory, key = carry(new_inventory(), 'bowl-of-commanding-water-elementals')
        with self.assertRaisesRegex(ValueError, 'No elemental is summoned'):
            vessel_elemental_gone(CORE, inventory, key, now_seconds=9000, gone_by='slain')
        inventory, spent, effects, receipt = summon_elemental(
            CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
            medium_id='fresh-water', medium_confirmed=True, confirmed_action='full-round',
            caller_provokes=False)
        with self.assertRaisesRegex(ValueError, 'Confirm how the elemental disappeared'):
            vessel_elemental_gone(CORE, inventory, key, now_seconds=9010, gone_by='  ')
        inventory, gone = vessel_elemental_gone(CORE, inventory, key, now_seconds=9010,
                                                gone_by='its duration ended')
        self.assertEqual(gone['goneBy'], 'its duration ended')

    def test_the_words_take_a_full_round(self):
        with self.assertRaisesRegex(ValueError, '1 full round'):
            self.summon('bowl-of-commanding-water-elementals', 'fresh-water',
                        confirmed_action='standard')

    def test_provocation_is_confirmed(self):
        with self.assertRaisesRegex(ValueError, 'Confirm whether the summoning provokes'):
            self.summon('bowl-of-commanding-water-elementals', 'fresh-water',
                        caller_provokes=None)

    def test_the_medium_is_consumed_caller_side(self):
        with self.assertRaisesRegex(ValueError, 'Confirm the consumed medium'):
            self.summon('bowl-of-commanding-water-elementals', 'fresh-water',
                        medium_confirmed=False)

    def test_unknown_mediums_are_refused_with_the_known_list(self):
        with self.assertRaisesRegex(ValueError, 'mediums are: .*fresh-water.*salt-water'):
            self.summon('bowl-of-commanding-water-elementals', 'brimstone')

    def test_possession_is_required(self):
        inventory, key = carry(new_inventory(), 'bowl-of-commanding-water-elementals')
        inventory = move_item(CORE, inventory, key, dict(kind='world', locationId='camp'),
                              access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'possession'):
            summon_elemental(CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
                             medium_id='fresh-water', medium_confirmed=True,
                             confirmed_action='full-round', caller_provokes=False)

    def test_attempt_ids_stay_unique(self):
        inventory, key = carry(new_inventory(), 'bowl-of-commanding-water-elementals')
        inventory, spent, effects, receipt = summon_elemental(
            CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
            medium_id='fresh-water', medium_confirmed=True,
            confirmed_action='full-round', caller_provokes=False)
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            summon_elemental(CORE, inventory, clock(9010), 'hero', key, attempt_id='try-1',
                             medium_id='fresh-water', medium_confirmed=True,
                             confirmed_action='full-round', caller_provokes=False)


if __name__ == '__main__':
    unittest.main()
