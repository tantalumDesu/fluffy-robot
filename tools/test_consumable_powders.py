"""The powders and salves — the item-as-unit consumable slice.

The owner's item-as-unit ruling (2026-12-06): one purchased item is one
dose, superseding the earlier unstated-count stays. Each use confirms its
mode from the item's prose, spends the item whole, and records the mode's
facts (the timed modes carry their expiry like the doses; the instantaneous
ones record only). The world resolutions — the coated area, the pellet, the
greased floor — stay caller-side. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.consumable_powders import apply_powder
from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, move_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
POWDERS = ('dust-of-appearance', 'dust-of-disappearance', 'dust-of-dryness',
           'dust-of-illusion', 'dust-of-tracelessness', 'salve-of-slipperiness',
           'stone-salve')
EXPECTED_MODES = {
    'dust-of-appearance': ('fling',),
    'dust-of-disappearance': ('apply',),
    'dust-of-dryness': ('dehydrate-water', 'attack-water-elemental'),
    'dust-of-illusion': ('apply',),
    'dust-of-tracelessness': ('dust-chamber', 'obliterate-trail'),
    'salve-of-slipperiness': ('anoint-self', 'smear-area'),
    'stone-salve': ('restore-petrified', 'protect'),
}


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(inventory, slug, actor_id='hero'):
    inventory, key = add_item(CORE, inventory, 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


def apply(slug, mode_id, attempt_id='try-1', actor_id='hero', **overrides):
    inventory, key = carry(new_inventory(), slug, actor_id)
    facts = dict(confirmed_action='standard')
    facts.update(overrides)
    return apply_powder(CORE, inventory, clock(), actor_id, key,
                        attempt_id=attempt_id, mode_id=mode_id, **facts), key


class PowderTypingTest(unittest.TestCase):
    """Seven powders and salves type on the item-as-unit ruling."""

    def test_the_typed_set(self):
        for slug in POWDERS:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            profile = item['powderProfile']
            self.assertTrue(profile['consumes'], slug)
            self.assertEqual(profile['delivery'], 'apply', slug)
            self.assertIn('item-as-unit', profile['countRuling'], slug)
            self.assertIn('supersedes the earlier unstated-count stay',
                          profile['countRuling'], slug)
            self.assertEqual(tuple(profile['modesById']), EXPECTED_MODES[slug], slug)
        self.assertEqual(ITEMS['magic:wondrous:universal-solvent']['resolution'],
                         'reference-only')
        self.assertIn('per-item dose counts are unstated',
                      ITEMS['magic:wondrous:universal-solvent']['stayReason'])

    def test_the_prose_facts_ride_the_modes(self):
        fling = ITEMS['magic:wondrous:dust-of-appearance']['powderProfile']['modesById']['fling']
        self.assertEqual((fling['radiusFt'], fling['duration']), (10, dict(unit='minute', amount=5)))
        self.assertEqual(fling['facts']['hidePenalty'], -30)
        self.assertEqual(fling['facts']['asSpell'], 'faerie-fire')
        vanish = ITEMS['magic:wondrous:dust-of-disappearance']['powderProfile']['modesById']['apply']
        self.assertEqual(vanish['duration'], dict(unit='round', dice='2d6'))
        self.assertEqual(vanish['facts']['undetectableByMagic'],
                         ['see invisibility', 'invisibility purge'])
        dry = ITEMS['magic:wondrous:dust-of-dryness']['powderProfile']['modesById']
        self.assertEqual(dry['dehydrate-water']['gallonsUpTo'], 100)
        self.assertEqual(dry['attack-water-elemental']['save'],
                         dict(kind='Fortitude', dc=18, mode='destroyed'))
        self.assertTrue(dry['attack-water-elemental']['damageEvenOnSaveSuccess'])
        illusion = ITEMS['magic:wondrous:dust-of-illusion']['powderProfile']['modesById']['apply']
        self.assertEqual(illusion['facts']['unwillingSave'],
                         dict(kind='Reflex', dc=11, mode='negates'))
        trail = ITEMS['magic:wondrous:dust-of-tracelessness']['powderProfile']['modesById']
        self.assertEqual(trail['obliterate-trail']['trackingDCIncrease'], 20)
        self.assertTrue(trail['obliterate-trail']['noLingeringAura'])
        slip = ITEMS['magic:wondrous:salve-of-slipperiness']['powderProfile']['modesById']
        self.assertEqual(slip['anoint-self']['facts']['escapeArtistBonus'],
                         dict(total=20, kind='competence'))
        self.assertEqual(slip['smear-area']['asSpell'], 'grease')
        stone = ITEMS['magic:wondrous:stone-salve']['powderProfile']['modesById']
        self.assertEqual(stone['restore-petrified']['asSpell'], 'stone-to-flesh')
        self.assertEqual(stone['protect']['asSpell'], 'stoneskin')


class PowderApplicationTest(unittest.TestCase):
    """The application transaction: mode confirmed, item spent whole."""

    def test_the_appearance_fling_is_timed_with_its_facts(self):
        (inventory, spent, receipt), key = apply('dust-of-appearance', 'fling')
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['targetId'], 'hero')
        self.assertEqual(receipt['expiry']['gameSeconds'], 9000 + 5 * 60)
        self.assertEqual(receipt['facts']['reveals'],
                         ['figments', 'mirror images', 'projected images'])
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['consumed'])
        self.assertIn('try-1', inventory['resolvedItemUses'])
        self.assertEqual(receipt['consumed']['kind'], 'item-as-unit')

    def test_a_spent_powder_cannot_be_used_again(self):
        (inventory, spent, receipt), key = apply('dust-of-appearance', 'fling')
        with self.assertRaisesRegex(ValueError, 'unconsumed supported powder'):
            apply_powder(CORE, inventory, clock(), 'hero', key,
                         attempt_id='try-2', mode_id='fling',
                         confirmed_action='standard')

    def test_the_disappearance_roll_is_confirmed(self):
        with self.assertRaisesRegex(ValueError, 'Roll 2d6'):
            apply('dust-of-disappearance', 'apply')
        (inventory, spent, receipt), key = apply('dust-of-disappearance', 'apply',
                                                 duration_amount=4)
        self.assertEqual(receipt['durationAmount'], 4)
        self.assertEqual(receipt['durationDice'], '2d6')
        self.assertEqual(receipt['expiry']['gameSeconds'], 9000 + 4 * 6)
        self.assertEqual(receipt['facts']['asSpell'], 'greater-invisibility')

    def test_the_target_is_recorded(self):
        (inventory, spent, receipt), key = apply('dust-of-disappearance', 'apply',
                                                 target_id='ally-rogue',
                                                 duration_amount=3)
        self.assertEqual(receipt['targetId'], 'ally-rogue')

    def test_the_dryness_modes_record_their_two_uses(self):
        (inventory, spent, receipt), key = apply('dust-of-dryness', 'dehydrate-water')
        self.assertIsNone(receipt.get('expiry'))
        self.assertIn('100 gallons', receipt['modeText'])
        self.assertNotIn('facts', receipt)
        (inventory, spent, receipt), key = apply('dust-of-dryness',
                                                 'attack-water-elemental',
                                                 attempt_id='try-atk')
        self.assertNotIn('facts', receipt)
        self.assertIn('DC 18 Fortitude', receipt['modeText'])

    def test_the_tracelessness_modes_are_instantaneous(self):
        (inventory, spent, receipt), key = apply('dust-of-tracelessness', 'dust-chamber')
        self.assertIsNone(receipt.get('expiry'))
        self.assertIn('100 square feet', receipt['modeText'])
        (inventory, spent, receipt), key = apply('dust-of-tracelessness',
                                                 'obliterate-trail',
                                                 attempt_id='try-trail')
        self.assertIsNone(receipt.get('expiry'))

    def test_the_salve_modes_split_anointment_and_area(self):
        (inventory, spent, receipt), key = apply('salve-of-slipperiness', 'anoint-self')
        self.assertEqual(receipt['expiry']['gameSeconds'], 9000 + 8 * 3600)
        self.assertEqual(receipt['facts']['escapeArtistBonus'],
                         dict(total=20, kind='competence'))
        (inventory, spent, receipt), key = apply('salve-of-slipperiness', 'smear-area',
                                                 attempt_id='try-floor')
        self.assertIsNone(receipt.get('expiry'))
        self.assertEqual(receipt['asSpell'] if 'asSpell' in receipt else
                         'grease' in receipt['modeText'], True)

    def test_the_stone_salve_modes_split_restoration_and_protection(self):
        (inventory, spent, receipt), key = apply('stone-salve', 'restore-petrified',
                                                 target_id='ally-statue')
        self.assertEqual(receipt['targetId'], 'ally-statue')
        self.assertIn('stone to flesh', receipt['modeText'])
        (inventory, spent, receipt), key = apply('stone-salve', 'protect',
                                                 attempt_id='try-skin')
        self.assertIn('stoneskin', receipt['modeText'])

    def test_the_gates(self):
        with self.assertRaisesRegex(ValueError, 'known modes are'):
            apply('dust-of-dryness', 'fling')
        with self.assertRaisesRegex(ValueError, 'Confirm the action spent'):
            apply('dust-of-appearance', 'fling', confirmed_action=None)
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            apply('dust-of-appearance', 'fling', attempt_id='')
        inventory, key = carry(new_inventory(), 'dust-of-illusion')
        inventory = move_item(CORE, inventory, key, dict(kind='world', locationId='camp'),
                              access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'carried by the applying actor'):
            apply_powder(CORE, inventory, clock(), 'hero', key,
                         attempt_id='try-1', mode_id='apply',
                         confirmed_action='standard')
        inventory, key = carry(new_inventory(), 'dust-of-illusion')
        not_my_turn, _ = start_next_turn(new_encounter(['ally', 'hero']))
        with self.assertRaisesRegex(ValueError, 'Not the applying actor'):
            apply_powder(CORE, inventory, not_my_turn, 'hero', key,
                         attempt_id='try-1', mode_id='apply',
                         confirmed_action='standard')


if __name__ == '__main__':
    unittest.main()
