"""The spell-storing store/expend machine — the three spell-storing rings
and the vibrant purple ioun prism — vs POTIONS RINGS AND RODS.txt and
WONDROUS ITEMS.txt.

Storing records a spell at the minimum caster level needed to cast it,
within the item's level capacity (3/5/10 for the rings; the prism stores
three levels "as a ring of spell storing"); the storing cast (or scroll)
is expended caller-side. Casting out applies the typed spell effects at
that stored caster level with no components, no XP, and no arcane spell
failure, expends the stored spell, and rides the stored spell's casting
time with a minimum of 1 standard action. Canon: POTIONS RINGS AND
RODS.txt; WONDROUS ITEMS.txt (the vibrant purple prism row and the shared
ioun-stone paragraph).
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.spell_storing import cast_stored_spell, store_spell

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def encounter():
    enc, _ = start_next_turn(new_encounter(['hero']))
    return enc


def carried(item_id, worn=True, slot='ring-right'):
    ledger = new_inventory()
    ledger, key = add_item(CORE, ledger, item_id,
                           dict(kind='carrier', actorId='hero'), owner_id='hero')
    if worn:
        ledger = equip_item(CORE, ledger, 'hero', key, slotId=slot)
    return ledger, key


def profile_of(item_id):
    return ITEMS[item_id]['spellStoringProfile']


class StoringProfileTest(unittest.TestCase):
    """The four spell-storing items type on the shared profile."""

    def test_the_rings_type_with_their_capacities(self):
        for item_id, capacity in (('magic:rings:spell-storing-minor', 3),
                                  ('magic:rings:spell-storing', 5),
                                  ('magic:rings:spell-storing-major', 10)):
            item = ITEMS[item_id]
            self.assertEqual(item['resolution'], 'supported-workflow', item_id)
            profile = profile_of(item_id)
            self.assertEqual(profile['capacityLevels'], capacity, item_id)
            self.assertEqual((profile['componentless'], profile['noXpCost'],
                              profile['noArcaneSpellFailure']), (True, True, True),
                             item_id)
            self.assertIn('minimum of 1 standard action', profile['activation'],
                          item_id)
            self.assertTrue(profile['impartsStoredNames'], item_id)

    def test_the_normal_and_major_rings_inherit_the_minor(self):
        for item_id in ('magic:rings:spell-storing', 'magic:rings:spell-storing-major'):
            self.assertEqual(profile_of(item_id)['inherits'],
                             'magic:rings:spell-storing-minor', item_id)

    def test_the_vibrant_prism_types_on_the_machine(self):
        item = ITEMS['magic:wondrous:ioun-stone-vibrant-purple-prism']
        self.assertEqual(item['resolution'], 'supported-workflow')
        profile = profile_of('magic:wondrous:ioun-stone-vibrant-purple-prism')
        self.assertEqual((profile['capacityLevels'], profile['placedBySpellcaster'],
                          profile['usedByAnyone']), (3, True, True))
        self.assertEqual(item['orbitProfile'],
                         dict(maxDistanceFt=3, requiresActiveOrbit=True))
        self.assertIn('ring of spell storing', profile['asItem'])


class StoreSpellTest(unittest.TestCase):
    """Storing records spells within the capacity; the cast is caller-side."""

    def test_storing_records_at_the_minimum_level(self):
        state, key = carried('magic:rings:spell-storing-minor')
        state, receipt = store_spell(CORE, state, 'hero', key, attempt_id='s1',
                                     spell_id='bless', storing_cast_confirmed=True)
        stored = receipt['stored']
        self.assertEqual((stored['spellId'], stored['spellLevels'],
                          stored['casterLevel']), ('bless', 1, 1))
        self.assertIn('Bless', receipt['storedSpellNames'])
        self.assertIn('caller-side', receipt['storingExpenditure'])
        self.assertIn('slot', receipt['storingExpenditure'])

    def test_the_storing_cast_or_a_scroll_is_required(self):
        state, key = carried('magic:rings:spell-storing-minor')
        with self.assertRaisesRegex(ValueError, 'storing cast confirmed'):
            store_spell(CORE, state, 'hero', key, attempt_id='s2', spell_id='bless')
        state, receipt = store_spell(CORE, state, 'hero', key, attempt_id='s3',
                                     spell_id='bless', via_scroll=True)
        self.assertTrue(receipt['stored']['viaScroll'])

    def test_capacity_is_enforced_in_spell_levels(self):
        state, key = carried('magic:rings:spell-storing-minor')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='c1',
                               spell_id='cure-light-wounds', via_scroll=True)
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='c2',
                               spell_id='cure-light-wounds', via_scroll=True)
        with self.assertRaisesRegex(ValueError, 'stores 3 spell levels; 2 are already'):
            store_spell(CORE, state, 'hero', key, attempt_id='c3',
                        spell_id='cure-moderate-wounds', storing_cast_confirmed=True)
        # The major ring holds ten.
        state, key = carried('magic:rings:spell-storing-major')
        state, receipt = store_spell(CORE, state, 'hero', key, attempt_id='c4',
                                     spell_id='scrying', storing_cast_confirmed=True)
        self.assertEqual(receipt['capacityLevels'], 10)

    def test_metamagic_versions_store_at_the_modified_level(self):
        state, key = carried('magic:rings:spell-storing-minor')
        with self.assertRaisesRegex(ValueError, 'exceed the spell'):
            store_spell(CORE, state, 'hero', key, attempt_id='m0', spell_id='bless',
                        storing_cast_confirmed=True, metamagic_levels=1)
        state, receipt = store_spell(CORE, state, 'hero', key, attempt_id='m1',
                                     spell_id='bless', storing_cast_confirmed=True,
                                     metamagic_levels=3,
                                     metamagic_feats=('empower-spell',))
        stored = receipt['stored']
        self.assertEqual((stored['spellLevels'], stored['casterLevel'],
                          stored['metamagicFeats']), (3, 3, ['empower-spell']))


class CastStoredSpellTest(unittest.TestCase):
    """Casting out expends the stored spell at its stored caster level."""

    def test_the_wearer_casts_the_stored_spells(self):
        state, key = carried('magic:rings:spell-storing-minor', worn=False)
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='w1',
                               spell_id='bless', storing_cast_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'wear the item first'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='w2',
                              spell_id='bless', confirmed_action='standard',
                              caller_provokes=True)
        state, key = carried('magic:rings:spell-storing-minor')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='w3',
                               spell_id='bless', storing_cast_confirmed=True)
        state, spent, effects, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='w4', spell_id='bless',
            confirmed_action='standard', caller_provokes=True)
        self.assertEqual(receipt['status'], 'applied')
        self.assertGreater(len(effects), 0)

    def test_the_activation_is_the_casting_time_with_a_standard_minimum(self):
        state, key = carried('magic:rings:spell-storing-minor')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='a1',
                               spell_id='bless', storing_cast_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'minimum of 1 standard action'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='a2',
                              spell_id='bless', confirmed_action='move',
                              caller_provokes=True)
        state, _, _, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='a3', spell_id='bless',
            confirmed_action='full-round', caller_provokes=True)
        self.assertEqual(receipt['action'], 'full-round')

    def test_a_longer_casting_time_needs_confirmation(self):
        state, key = carried('magic:rings:spell-storing-major')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='l1',
                               spell_id='scrying', storing_cast_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'longer than the standard minimum'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='l2',
                              spell_id='scrying', confirmed_action='standard',
                              caller_provokes=True)
        state, spent, effects, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='l3', spell_id='scrying',
            caller_provokes=True, longer_cast_confirmed=True)
        self.assertIsNone(receipt['action'])
        self.assertEqual(receipt['castingTime']['raw'], '1 hour')

    def test_the_cast_is_componentless_and_expend_the_stored_spell(self):
        state, key = carried('magic:rings:spell-storing-minor')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='e1',
                               spell_id='cure-light-wounds', via_scroll=True)
        state, _, effects, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='e2',
            spell_id='cure-light-wounds', confirmed_action='standard',
            caller_provokes=True, roll_die=lambda faces: faces)
        self.assertEqual((receipt['componentless'], receipt['noXpCost'],
                          receipt['noArcaneSpellFailure']), (True, True, True))
        self.assertEqual(receipt['casterLevel'], 1)
        self.assertEqual(state['itemsByInstanceId'][key]['state']['storedSpells'], [])
        with self.assertRaisesRegex(ValueError, 'No stored cure-light-wounds'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='e3',
                              spell_id='cure-light-wounds', confirmed_action='standard',
                              caller_provokes=True)

    def test_stored_index_disambiguates_duplicates(self):
        state, key = carried('magic:rings:spell-storing-minor')
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='d1',
                               spell_id='cure-light-wounds', via_scroll=True)
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='d2',
                               spell_id='bless', storing_cast_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'does not match'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='d3',
                              spell_id='cure-light-wounds', stored_index=1,
                              confirmed_action='standard', caller_provokes=True)
        state, _, _, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='d4',
            spell_id='cure-light-wounds', stored_index=0, confirmed_action='standard',
            caller_provokes=True, roll_die=lambda faces: faces)
        self.assertEqual(receipt['spellId'], 'cure-light-wounds')
        self.assertEqual([e['spellId'] for e in
                          state['itemsByInstanceId'][key]['state']['storedSpells']],
                         ['bless'])

    def test_the_prism_is_used_by_anyone_while_it_orbits(self):
        state, key = carried('magic:wondrous:ioun-stone-vibrant-purple-prism', worn=False)
        with self.assertRaisesRegex(ValueError, 'orbits its owner'):
            cast_stored_spell(CORE, state, encounter(), 'hero', key, attempt_id='p1',
                              spell_id='bless', confirmed_action='standard',
                              caller_provokes=True)
        state, _ = store_spell(CORE, state, 'hero', key, attempt_id='p2',
                               spell_id='bless', storing_cast_confirmed=True)
        state, _, effects, receipt = cast_stored_spell(
            CORE, state, encounter(), 'hero', key, attempt_id='p3', spell_id='bless',
            confirmed_action='standard', caller_provokes=True, confirmed_orbit=True)
        self.assertEqual(receipt['status'], 'applied')
        self.assertGreater(len(effects), 0)


if __name__ == '__main__':
    unittest.main()
