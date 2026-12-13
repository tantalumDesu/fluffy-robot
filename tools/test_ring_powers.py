"""Ring powers — the audit gap 5 rings slice — vs POTIONS RINGS AND RODS.txt.

The family baseline ("a command word ... or it works continually") types two
ways: at-will command rings ride the timed-power transaction with no daily
cap, and continual powers ride itemGrants. All thirty-six rings type (the
2026-12-05 slice of twelve, the remainder batch, the three spell-storing
rings on the shared store/expend machine, and the four elemental-command
rings on the activation machine, and the standalone Meld into Stone ring). Canon: POTIONS RINGS AND RODS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.tooltip_catalog import tooltip
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.magic_item_use import active_wondrous_effects, use_wondrous_timed_power

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('chameleon-power', 'water-walking', 'energy-resistance-minor',
         'energy-resistance-major', 'energy-resistance-greater',
         'freedom-of-movement', 'mind-shielding', 'animal-friendship',
         'blinking', 'invisibility', 'telekinesis', 'spell-turning', 'meld-into-stone')


class RingTypingTest(unittest.TestCase):
    """Check the named ring families and their activation profiles."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:rings:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertEqual(item['allowedSlotIds'], ['ring-left', 'ring-right'],
                             slug)
            self.assertTrue(item.get('itemGrants') or item.get('timedPower'), slug)

    def test_the_reference_only_set(self):
        # The 2026-12-06 elemental-command slice emptied the family's stays;
        # the guard keeps the pin honest if new rings appear.
        stays = [iid for iid in ITEMS
                 if iid.startswith('magic:rings:')
                 and ITEMS[iid]['resolution'] == 'reference-only']
        self.assertEqual(stays, [])

    def test_counts(self):
        rings = [iid for iid in ITEMS if iid.startswith('magic:rings:')]
        self.assertEqual(len(rings), 36)
        self.assertEqual(sum(1 for iid in rings
                             if ITEMS[iid]['resolution'] == 'supported-workflow'), 36)


class ContinualGrantTest(unittest.TestCase):
    """Continual powers ride worn itemGrants."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)

    def sheet(self, state, *, ranks=None):
        return derive_sheet(CORE, self.history, 'human', self.scores,
                            inventory_state=state, actor_id='hero',
                            skill_ranks=ranks or {})

    def worn(self, slug, slot='ring-left'):
        state, key = add_item(CORE, new_inventory(), 'magic:rings:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId=slot), key

    def test_chameleon_power_hides_while_worn(self):
        plain = self.sheet(new_inventory(), ranks={'hide': 1})
        state, key = self.worn('chameleon-power')
        worn = self.sheet(state, ranks={'hide': 1})
        self.assertEqual(worn['skillTotals']['hide'] - plain['skillTotals']['hide'], 10)

    def test_the_payload_grants_carry_prose_shapes(self):
        er = ITEMS['magic:rings:energy-resistance-minor']['itemGrants'][0]['modifier']
        self.assertEqual((er['operation'], er['amount'], er['energyTypeChosenByCreator']),
                         ('energy-resistance', 10, True))
        self.assertEqual(ITEMS['magic:rings:energy-resistance-greater']
                         ['itemGrants'][0]['modifier']['amount'], 30)
        fom = ITEMS['magic:rings:freedom-of-movement']['itemGrants'][0]['modifier']
        self.assertEqual((fom['operation'], fom['continuous'], fom['spellLikeComparableTo']),
                         ('movement-freedom', True, 'freedom-of-movement'))
        ww = ITEMS['magic:rings:water-walking']['itemGrants'][0]['modifier']
        self.assertEqual((ww['operation'], ww['waterSurfaceTravel']),
                         ('adaptation', True))
        tags = [g['modifier']['effectTag']
                for g in ITEMS['magic:rings:mind-shielding']['itemGrants']]
        self.assertEqual(tags, ['thought-detection', 'lie-detection',
                                'alignment-detection'])


class AtWillCommandRingTest(unittest.TestCase):
    """On-command rings with no daily cap activate at will."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])

    def ring(self, slug, slot='ring-left'):
        state, key = add_item(CORE, new_inventory(), 'magic:rings:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId=slot), key

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def test_meld_ring_shares_the_spell_effect_and_wearer_timer(self):
        state, key = self.ring('meld-into-stone')
        _, _, effect, receipt = use_wondrous_timed_power(
            CORE, state, self.turn(), 'hero', key, attempt_id='meld', duration=50,
            day_id=1, confirmed_action='standard')
        self.assertEqual((receipt['spellId'], receipt['unit']), ('meld-into-stone', 'minute'))
        self.assertEqual(effect['recipientId'], 'hero')
        rows = active_wondrous_effects(CORE, [effect], 'hero', {'gameSeconds': 0})
        self.assertEqual(rows[0][0], CORE['effects']['spellEffectsBySpellId']['meld-into-stone'][0])
        self.assertFalse(active_wondrous_effects(CORE, [effect], 'hero', {'gameSeconds': 3000}))
        tip = tooltip(CORE, 'inventory.itemsById/magic:rings:meld-into-stone')
        self.assertEqual(tip['source']['file'], 'SPELLBOOK.txt')
        for phrase in ('command word', '50 minutes', '100 pounds', 'DC 18', 'passwall'):
            self.assertIn(phrase, tip['text'])
        self.assertIn({'label': 'Spell id', 'value': 'meld-into-stone'},
                      tooltip(CORE, 'wondrous-item-use', effect)['rows'])

    def test_blinking_activates_at_will(self):
        state, key = self.ring('blinking')
        enc = self.turn()
        inventory, spent, effect, receipt = use_wondrous_timed_power(
            CORE, state, enc, 'hero', key, attempt_id='b1', duration=7, day_id=1,
            confirmed_action='standard')
        self.assertEqual((receipt['spellId'], receipt['unit'], receipt['duration']),
                         ('blink', 'round', 7))
        # A standard action is spent; the command word does not provoke, so
        # the action ledger is the only cost.
        self.assertEqual(spent['actions']['standard'], 0)
        # At will: a second activation on the same day passes untouched.
        use_wondrous_timed_power(CORE, inventory, enc, 'hero', key,
                                 attempt_id='b2', duration=2, day_id=1,
                                 confirmed_action='standard')

    def test_the_duration_cap_is_the_spell_cap_at_the_ring_cl(self):
        for slug, over in (('blinking', 8), ('invisibility', 4),
                           ('telekinesis', 10), ('animal-friendship', 4),
                           ('chameleon-power', 31), ('meld-into-stone', 51)):
            state, key = self.ring(slug)
            with self.assertRaisesRegex(ValueError, 'at most'):
                use_wondrous_timed_power(CORE, state, self.turn(), 'hero', key,
                                         attempt_id='cap-' + slug, duration=over,
                                         day_id=1, confirmed_action='standard')

    def test_activating_requires_wearing(self):
        state, key = add_item(CORE, new_inventory(), 'magic:rings:blinking',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'must be worn'):
            use_wondrous_timed_power(CORE, state, self.turn(), 'hero', key,
                                     attempt_id='unworn', duration=1, day_id=1,
                                     confirmed_action='standard')

    def test_the_compared_spell_effects_ride_the_sheet_input(self):
        state, key = self.ring('invisibility')
        _, _, effect, _ = use_wondrous_timed_power(
            CORE, state, self.turn(), 'hero', key, attempt_id='inv', duration=3,
            day_id=1, confirmed_action='standard')
        pairs = active_wondrous_effects(CORE, [effect], 'hero', dict(gameSeconds=0))
        self.assertIn(('invisibility-glamer', None),
                      [(e['operation'], e.get('statId')) for e, _ in pairs])


class SpellTurningRingTest(unittest.TestCase):
    """Three per day on command, fixed nine levels, 10 min/level at CL 13th."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])

    def ring(self):
        state, key = add_item(CORE, new_inventory(), 'magic:rings:spell-turning',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(CORE, state, 'hero', key, slotId='ring-right'), key

    def turn(self):
        encounter, _ = start_next_turn(new_encounter(['hero']))
        return encounter

    def test_three_per_day_then_spent(self):
        state, key = self.ring()
        enc = self.turn()
        inventory = state
        for i in range(3):
            inventory, _, _, receipt = use_wondrous_timed_power(
                CORE, inventory, enc, 'hero', key, attempt_id=f't{i}', duration=130,
                day_id=1, confirmed_action='standard')
            self.assertEqual(receipt['spellLevelOverride'], 9)
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            use_wondrous_timed_power(CORE, inventory, enc, 'hero', key,
                                     attempt_id='t4', duration=130, day_id=1,
                                     confirmed_action='standard')

    def test_the_nine_level_override_rides_the_effect(self):
        state, key = self.ring()
        _, _, effect, _ = use_wondrous_timed_power(
            CORE, state, self.turn(), 'hero', key, attempt_id='ovr', duration=1,
            day_id=1, confirmed_action='standard')
        self.assertEqual(effect['spellLevelOverride'], 9)


if __name__ == '__main__':
    unittest.main()
