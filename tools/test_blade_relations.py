"""The scabbard of keen edges' cross-item blade relation — vs WONDROUS
ITEMS.txt.

The scabbard holds one bladed weapon and, three times per day on command,
"casts keen edge on any blade placed within it" — the typed keen-edge spell
at the scabbard's CL 5th (10 min./level = 50 minutes), with the blade's item
instance pinned as the effect's itemInstanceId. The corpus entry carries no
after-draw clause, so the spell's own duration governs; the sheet resolver
doubles that weapon's threat range while the instance is live — never past
doubled, only piercing or slashing. Canon: WONDROUS ITEMS.txt (the scabbard
entry) and the typed keen-edge spell machinery.
"""
import unittest

from tools.blade_relations import command_keen_edge, draw_blade, place_blade
from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.level_history import replay_level_history

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
CATALOG = CORE['effects']['spellEffectsBySpellId']
HISTORY = replay_level_history(CORE, ['fighter'])
SCORES = dict(str=16, dex=12, con=12, int=10, wis=10, cha=10)


def encounter(start=0):
    enc, _ = start_next_turn(new_encounter(['hero'], start_seconds=start))
    return enc


def loadout(wielded=False):
    ledger = new_inventory()
    ledger, scab = add_item(CORE, ledger, 'magic:wondrous:scabbard-of-keen-edges',
                            dict(kind='carrier', actorId='hero'), owner_id='hero')
    ledger, sword = add_item(CORE, ledger, 'weapon:longsword',
                             dict(kind='carrier', actorId='hero'), owner_id='hero')
    if wielded:
        ledger = equip_item(CORE, ledger, 'hero', sword, hand='primary', held=True)
    return ledger, scab, sword


class BladeProfileTest(unittest.TestCase):
    """The scabbard's definition carries the cross-item relation facts."""

    def test_the_blade_profile_stamps(self):
        profile = ITEMS['magic:wondrous:scabbard-of-keen-edges']['bladeProfile']
        self.assertEqual((profile['spellId'], profile['rowId'], profile['casterLevel'],
                          profile['usesPerDay']), ('keen-edge', 'keen-edge', 5, 3))
        self.assertIn('up to and including a greatsword', profile['fits'])
        self.assertEqual(profile['bladeDamageTypes'], ['Piercing', 'Slashing'])
        self.assertIn('caller-adjudicated', profile['similarShapes'])
        self.assertTrue(profile['oneBladeAtATime'])
        # The commandWordPowers row and the machine share the usage slot.
        row, = ITEMS['magic:wondrous:scabbard-of-keen-edges']['commandWordPowers']
        self.assertEqual((row['id'], row['dailyLimit']), ('keen-edge', 3))

    def test_the_keen_edge_spell_is_typed_and_equipment_targeted(self):
        effect, = CATALOG['keen-edge']
        self.assertEqual(effect['operation'], 'equipment-threat-range')
        self.assertIn('weapon', effect['equipmentKinds'])
        self.assertEqual(effect['duration'], dict(unit='minute', perCasterLevel=10))


class PlaceBladeTest(unittest.TestCase):
    """The scabbard holds one bladed weapon; placement is the relation."""

    def test_bladed_weapons_fit_and_bludgeons_do_not(self):
        state, scab, sword = loadout()
        state, receipt = place_blade(CORE, state, scab, sword, attempt_id='p1')
        self.assertEqual(receipt['bladeInstanceId'], sword)
        self.assertIsNone(receipt['replacedBladeInstanceId'])
        ledger, scab2, _ = loadout()
        ledger, club = add_item(CORE, ledger, 'weapon:club',
                                dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'bladed weapons'):
            place_blade(CORE, ledger, scab2, club, attempt_id='p2')
        # An exotic "similar" shape is caller-confirmed per placement.
        ledger, receipt = place_blade(CORE, ledger, scab2, club, attempt_id='p3',
                                      similar_blade_confirmed=True)
        self.assertIsNone(receipt['replacedBladeInstanceId'])

    def test_placing_replaces_the_previous_blade(self):
        ledger, scab, sword = loadout()
        ledger, dagger = add_item(CORE, ledger, 'weapon:dagger',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, _ = place_blade(CORE, ledger, scab, sword, attempt_id='p1')
        ledger, receipt = place_blade(CORE, ledger, scab, dagger, attempt_id='p2')
        self.assertEqual(receipt['replacedBladeInstanceId'], sword)
        self.assertEqual(receipt['oneBladeAtATime'], True)


class DrawBladeTest(unittest.TestCase):
    """Drawing clears the relation; a live effect persists to its expiry."""

    def test_draw_clears_and_an_empty_draw_refuses(self):
        state, scab, sword = loadout()
        with self.assertRaisesRegex(ValueError, 'No blade is placed'):
            draw_blade(CORE, state, scab, attempt_id='d0')
        state, _ = place_blade(CORE, state, scab, sword, attempt_id='p1')
        state, receipt = draw_blade(CORE, state, scab, attempt_id='d1')
        self.assertTrue(receipt['cleared'])
        self.assertIn('no after-draw clause', receipt['liveEffectPersists'])
        self.assertNotIn('bladeInstanceId',
                         state['itemsByInstanceId'][scab]['state'])

    def test_the_command_cast_needs_a_placed_blade(self):
        state, scab, sword = loadout()
        with self.assertRaisesRegex(ValueError, 'must be placed'):
            command_keen_edge(CORE, state, encounter(), 'hero', scab, attempt_id='c0',
                              day_id=1, confirmed_action='standard', caller_provokes=True)


class CommandKeenEdgeTest(unittest.TestCase):
    """The 3/day cast applies the typed spell to the placed blade."""

    def setUp(self):
        self.state, self.scab, self.sword = loadout(wielded=True)
        self.state, _ = place_blade(CORE, self.state, self.scab, self.sword,
                                    attempt_id='p1')

    def cast(self, attempt_id, *, start=0, day_id=1, active=()):
        self.state, spent, effects, receipt = command_keen_edge(
            CORE, self.state, encounter(start), 'hero', self.scab,
            attempt_id=attempt_id, day_id=day_id, confirmed_action='standard',
            caller_provokes=True, active_effects=active)
        return spent, effects, receipt

    def test_the_activation_confirmations_are_required(self):
        with self.assertRaisesRegex(ValueError, 'Confirm the activation action'):
            command_keen_edge(CORE, self.state, encounter(), 'hero', self.scab,
                              attempt_id='a1', day_id=1, confirmed_action=None,
                              caller_provokes=True)
        with self.assertRaisesRegex(ValueError, 'provokes'):
            command_keen_edge(CORE, self.state, encounter(), 'hero', self.scab,
                              attempt_id='a2', day_id=1, confirmed_action='standard',
                              caller_provokes=None)

    def test_the_cast_pins_the_blade_instance_for_fifty_minutes(self):
        spent, effects, receipt = self.cast('c1', start=120)
        instance, = [i for i in effects if i.get('itemInstanceId') == self.sword]
        self.assertEqual((instance['spellId'], instance['casterLevel']),
                         ('keen-edge', 5))
        self.assertEqual(receipt['expiry'], dict(kind='elapsed', gameSeconds=3120))
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['usesUsed'], 1)

    def test_a_second_active_cast_refuses_and_spends_nothing(self):
        _, effects, _ = self.cast('c1', start=120)
        with self.assertRaisesRegex(ValueError, 'Choose which casting to keep'):
            self.cast('c2', start=130, active=effects)

    def test_three_per_day_then_refused_then_fresh_tomorrow(self):
        _, effects, receipt = self.cast('c1', start=120)
        _, effects, receipt = self.cast('c2', start=3200, active=effects)
        _, effects, receipt = self.cast('c3', start=6300, active=effects)
        self.assertEqual(receipt['usesUsed'], 3)
        with self.assertRaisesRegex(ValueError, 'no daily casts remaining'):
            self.cast('c4', start=9400, active=effects)
        _, effects, receipt = self.cast('c5', start=9400, day_id=2, active=effects)
        self.assertEqual(receipt['usesUsed'], 1)

    def test_the_sheet_doubles_the_held_blade_and_reverts_at_expiry(self):
        _, effects, _ = self.cast('c1', start=120)
        pairs = active_effects(effects, CATALOG, dict(gameSeconds=150))
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, inventory_state=self.state,
                             actor_id='hero', skill_ranks={}, active_effects=pairs)
        attack = next(a for a in sheet['attacks'] if a.get('itemId') == 'weapon:longsword')
        self.assertEqual(attack['criticalProfile'],
                         dict(threatMinimum=17, multiplier=2))
        pairs = active_effects(effects, CATALOG, dict(gameSeconds=3200))
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, inventory_state=self.state,
                             actor_id='hero', skill_ranks={}, active_effects=pairs)
        attack = next(a for a in sheet['attacks'] if a.get('itemId') == 'weapon:longsword')
        self.assertEqual(attack['criticalProfile'],
                         dict(threatMinimum=19, multiplier=2))


if __name__ == '__main__':
    unittest.main()
