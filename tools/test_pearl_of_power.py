import json
import unittest

from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.magic_item_use import recall_with_pearl
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.spellcasting import new_slots, plan_cast, prepare_spell, slot_budget, spend_slot

CORE = load_core()


def battle(actor='hero'):
    encounter, _ = start_next_turn(new_encounter([actor]))
    return encounter


class PearlOfPowerTest(unittest.TestCase):
    """Pearls of power recall prepared-and-cast spells (audit gap 5)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def pearl(self, tier='1st-level-spell'):
        item_id = 'magic:wondrous:pearl-of-power-' + tier
        state, key = add_item(self.core, new_inventory(), item_id,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def cleric_slots(self, level=5, ability=14):
        budget = slot_budget(self.core, 'cleric', level, ability)
        return new_slots('cleric', budget), budget

    def cast_bless(self, slots):
        plan = plan_cast(self.core, 'cleric', 'bless', 14)
        state = prepare_spell(slots, 'regular:1:0', plan, accessible_spell_ids=['bless'])
        return spend_slot(state, 'regular:1:0', plan, game_seconds=100), plan

    def test_recall_restores_the_prepared_slot_as_if_not_cast(self):
        pearl_state, pearl = self.pearl()
        slots, _ = self.cleric_slots()
        spent, plan = self.cast_bless(slots)
        encounter = battle()
        inventory, slots_out, action, receipt = recall_with_pearl(
            self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
            slot_id='regular:1:0', spell_slots=spent, day_id=1, confirmed_action='standard')
        slot = slots_out['slots']['regular:1:0']
        self.assertFalse(slot['expended'])
        self.assertEqual(slot['preparation'], ['bless', 1, []])
        self.assertNotIn('spentAtSeconds', slot)
        self.assertEqual(action['actions']['standard'], 0)
        self.assertEqual(receipt['status'], 'recalled')
        self.assertEqual(inventory['itemsByInstanceId'][pearl]['state']['pearlUsage'],
                         dict(dayId=1, used=1, recalledLevels=[1]))

    def test_one_recall_per_day_per_pearl_and_rollover(self):
        pearl_state, pearl = self.pearl()
        slots, _ = self.cleric_slots()
        spent, _ = self.cast_bless(slots)
        encounter = battle()
        inventory, slots_out, _, _ = recall_with_pearl(
            self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
            slot_id='regular:1:0', spell_slots=spent, day_id=1, confirmed_action='free')
        # Recast and try to recall again the same day: the pearl is spent.
        recast = spend_slot(slots_out, 'regular:1:0', plan_cast(self.core, 'cleric', 'bless', 14),
                            game_seconds=200)
        with self.assertRaisesRegex(ValueError, 'no daily recalls remaining'):
            recall_with_pearl(self.core, inventory, encounter, 'hero', pearl, attempt_id='r2',
                              slot_id='regular:1:0', spell_slots=recast, day_id=1, confirmed_action='free')
        # The next day the pearl works again.
        next_day, slots_day2, _, receipt = recall_with_pearl(
            self.core, inventory, encounter, 'hero', pearl, attempt_id='r3',
            slot_id='regular:1:0', spell_slots=recast, day_id=2, confirmed_action='free')
        self.assertEqual(receipt['pearl']['dayId'], 2)
        self.assertEqual(next_day['itemsByInstanceId'][pearl]['state']['pearlUsage']['used'], 1)
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            recall_with_pearl(self.core, next_day, encounter, 'hero', pearl, attempt_id='r4',
                              slot_id='regular:1:0', spell_slots=slots_day2, day_id=1, confirmed_action='free')

    def test_tier_and_slot_state_fail_closed(self):
        pearl_state, pearl = self.pearl('3rd-level-spell')
        slots, _ = self.cleric_slots(level=7)
        high_plan = plan_cast(self.core, 'cleric', 'death-ward', 14)
        # A fourth-level spell needs a fourth-level or higher slot.
        prepared = prepare_spell(slots, 'regular:4:0', high_plan, accessible_spell_ids=['death-ward'])
        spent = spend_slot(prepared, 'regular:4:0', high_plan, game_seconds=100)
        encounter = battle()
        with self.assertRaisesRegex(ValueError, 'up to level 3'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:4:0', spell_slots=spent, day_id=1, confirmed_action='free')
        # An unexpended slot cannot be recalled.
        with self.assertRaisesRegex(ValueError, 'Only an expended slot'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r2',
                              slot_id='regular:1:0', spell_slots=slots, day_id=1, confirmed_action='free')
        # A slot with no preparation signature (spontaneous casting) is not a
        # spell that was "prepared and then cast".
        sorcerer_slots = new_slots('sorcerer', slot_budget(self.core, 'sorcerer', 5, 14))
        sorcery_plan = plan_cast(self.core, 'sorcerer', 'magic-missile', 14)
        spent_spontaneous = spend_slot(sorcerer_slots, 'regular:1:0', sorcery_plan,
                                       known_spell_ids=['magic-missile'], game_seconds=100)
        with self.assertRaisesRegex(ValueError, 'prepare spells'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r3',
                              slot_id='regular:1:0', spell_slots=spent_spontaneous, day_id=1,
                              confirmed_action='free')

    def test_two_spell_pearl_recalls_two_different_levels_sixth_or_lower(self):
        pearl_state, pearl = self.pearl('two-spells')
        budget = slot_budget(self.core, 'cleric', 13, 18)
        slots = new_slots('cleric', budget)
        blessing = plan_cast(self.core, 'cleric', 'bless', 18)
        fire = plan_cast(self.core, 'cleric', 'flame-strike', 18)
        spent = spend_slot(prepare_spell(slots, 'regular:1:0', blessing, accessible_spell_ids=['bless']),
                           'regular:1:0', blessing, game_seconds=100)
        spent = spend_slot(prepare_spell(spent, 'regular:5:0', fire, accessible_spell_ids=['flame-strike']),
                           'regular:5:0', fire, game_seconds=100)
        encounter = battle()
        inventory, slots_out, _, _ = recall_with_pearl(
            self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
            slot_id='regular:5:0', spell_slots=spent, day_id=1, confirmed_action='free')
        inventory, slots_out, _, _ = recall_with_pearl(
            self.core, inventory, encounter, 'hero', pearl, attempt_id='r2',
            slot_id='regular:1:0', spell_slots=slots_out, day_id=1, confirmed_action='free')
        self.assertFalse(slots_out['slots']['regular:5:0']['expended'])
        self.assertFalse(slots_out['slots']['regular:1:0']['expended'])
        self.assertEqual(inventory['itemsByInstanceId'][pearl]['state']['pearlUsage']['used'], 2)
        # A seventh-level slot is beyond the two-spell pearl, and the same level
        # twice in one day is refused.
        mass = plan_cast(self.core, 'cleric', 'cure-serious-wounds-mass', 18)
        seventh = spend_slot(prepare_spell(slots, 'regular:7:0', mass,
                                           accessible_spell_ids=['cure-serious-wounds-mass']),
                             'regular:7:0', mass, game_seconds=100)
        with self.assertRaisesRegex(ValueError, 'no daily recalls remaining'):
            recall_with_pearl(self.core, inventory, encounter, 'hero', pearl, attempt_id='r3',
                              slot_id='regular:7:0', spell_slots=seventh, day_id=1, confirmed_action='free')
        # Same level twice in one day: inject the day's usage state and retry.
        same_day = json.loads(json.dumps(pearl_state))
        same_day['itemsByInstanceId'][pearl]['state']['pearlUsage'] = dict(dayId=1, used=1, recalledLevels=[1])
        recast_one = spend_slot(slots_out, 'regular:1:0', blessing, game_seconds=200)
        with self.assertRaisesRegex(ValueError, 'different levels'):
            recall_with_pearl(self.core, same_day, encounter, 'hero', pearl, attempt_id='r4',
                              slot_id='regular:1:0', spell_slots=recast_one, day_id=1, confirmed_action='free')
        # A fresh day: the tier ceiling applies again (the seventh-level slot
        # is still the expended one from before).
        with self.assertRaisesRegex(ValueError, 'up to level 6'):
            recall_with_pearl(self.core, inventory, encounter, 'hero', pearl, attempt_id='r5',
                              slot_id='regular:7:0', spell_slots=seventh, day_id=2,
                              confirmed_action='free')

    def test_possession_and_misc_failures(self):
        pearl_state, pearl = self.pearl()
        slots, _ = self.cleric_slots()
        spent, _ = self.cast_bless(slots)
        encounter = battle()
        with self.assertRaisesRegex(ValueError, 'possessor'):
            recall_with_pearl(self.core, pearl_state, battle('ally'), 'ally', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=spent, day_id=1, confirmed_action='free')
        with self.assertRaisesRegex(ValueError, 'Confirm the action spent'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=spent, day_id=1, confirmed_action='whenever')
        dropped, _ = add_item(self.core, new_inventory(), 'magic:wondrous:pearl-of-power-1st-level-spell',
                              dict(kind='world', locationId='floor'))
        with self.assertRaisesRegex(ValueError, 'possessor'):
            recall_with_pearl(self.core, dropped, encounter, 'hero', next(iter(dropped['itemsByInstanceId'])),
                              attempt_id='r1', slot_id='regular:1:0', spell_slots=spent, day_id=1,
                              confirmed_action='free')
        with self.assertRaisesRegex(ValueError, 'campaign day number'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=spent, day_id=None, confirmed_action='free')
        recorded, _, _, _ = recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl,
                                              attempt_id='r1', slot_id='regular:1:0', spell_slots=spent,
                                              day_id=1, confirmed_action='free')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            recall_with_pearl(self.core, recorded, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=spent, day_id=1, confirmed_action='free')

    def test_outside_budget_and_all_tiers_type_check(self):
        items = self.core['inventory']['itemsById']
        profiles = [v['pearlProfile'] for k, v in items.items() if 'pearl-of-power' in k]
        self.assertEqual(len(profiles), 10)
        self.assertEqual({p['dailyRecalls'] for p in profiles}, {1, 2})
        self.assertEqual(max(p['maximumRecalledSpellLevel'] for p in profiles), 9)
        pearl_state, pearl = self.pearl()
        slots, budget = self.cleric_slots()
        slots = new_slots('cleric', budget)
        slots['slots']['regular:1:0']['outsideBudget'] = True
        slots['slots']['regular:1:0']['expended'] = True
        encounter = battle()
        with self.assertRaisesRegex(ValueError, 'outside the budget'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=slots, day_id=1, confirmed_action='free')
        slots['slots']['regular:1:0'].pop('outsideBudget')
        slots['slots']['regular:1:0']['negativeLevelLoss'] = True
        with self.assertRaisesRegex(ValueError, 'negative level'):
            recall_with_pearl(self.core, pearl_state, encounter, 'hero', pearl, attempt_id='r1',
                              slot_id='regular:1:0', spell_slots=slots, day_id=1, confirmed_action='free')


if __name__ == '__main__':
    unittest.main()
