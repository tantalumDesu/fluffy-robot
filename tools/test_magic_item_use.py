import json
import unittest

from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.magic_item_use import preview_trigger, register_trigger_loot, use_trigger
from tools.core_cache import load_core
from tools.organize_core import PATH


class MagicItemUseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_protection_only_when_worn_and_highest_deflection(self):
        ledger = new_inventory()
        for bonus in (1, 3):
            ledger, _ = add_item(self.core, ledger, f'magic:ring-protection-{bonus}',
                                 dict(kind='carrier', actorId='hero'), instance_id=str(bonus))
        history = replay_level_history(self.core, ['fighter'])

        def ac(state):
            sheet = derive_sheet(self.core, history, 'human', dict.fromkeys(('str','dex','con','int','wis','cha'), 10),
                                 actor_id='hero', inventory_state=state)
            return sheet['ac']['touch']['total']

        self.assertEqual(ac(ledger), 10)
        left = equip_item(self.core, ledger, 'hero', '1', slotId='ring-left')
        with self.assertRaises(ValueError):
            equip_item(self.core, left, 'hero', '3', slotId='ring-left')
        both = equip_item(self.core, left, 'hero', '3', slotId='ring-right')
        self.assertEqual(ac(both), 13)
        self.assertEqual(ac(unequip_item(both, 'hero', '3')), 11)

    def test_wand_reuses_timing_and_effects_and_debits_once(self):
        ledger, key = register_trigger_loot(self.core, new_inventory(), 'hero', 'magic:wand-light', remaining_charges=1)
        cast = dict(attempt_id='one', target_id='lantern', target_confirmed=True, roll_die=lambda sides: self.fail(f'Unexpected d{sides} roll'),
                    spell_list_ids=['sorcerer-wizard'])
        battle, _ = start_next_turn(new_encounter(['hero']))
        with self.assertRaisesRegex(ValueError, 'item-not-in-hand'):
            use_trigger(self.core, ledger, battle, 'hero', key, **cast)
        held = equip_item(self.core, ledger, 'hero', key, hand='primary')
        plan = preview_trigger(self.core, held, 'hero', key, game_seconds=0,
                               spell_list_ids=['sorcerer-wizard'], target_confirmed=True)
        self.assertIsNone(plan['activationCheck'])
        updated, spent, effects, receipt = use_trigger(self.core, held, battle, 'hero', key, **cast)
        self.assertEqual(spent['actions']['standard'], 0)
        self.assertEqual(effects[0]['expiry']['gameSeconds'], 600)
        self.assertEqual(effects[0]['itemInstanceId'], key)
        self.assertEqual(receipt['chargeSpent'], 1)
        self.assertEqual(held['itemsByInstanceId'][key]['state']['remainingCharges'], 1)
        self.assertEqual(updated['itemsByInstanceId'][key]['state']['remainingCharges'], 0)
        with self.assertRaisesRegex(ValueError, 'already resolved'):
            use_trigger(self.core, json.loads(json.dumps(updated)), battle, 'hero', key, **cast)

    def test_failed_umd_spends_action_not_charge_and_locks_only_that_route(self):
        ledger, key = register_trigger_loot(self.core, new_inventory(), 'hero', 'magic:wand-light', remaining_charges=2)
        held = equip_item(self.core, ledger, 'hero', key, hand='offhand')
        battle, _ = start_next_turn(new_encounter(['hero']))
        updated, spent, effects, receipt = use_trigger(self.core, held, battle, 'hero', key,
                        attempt_id='fail', target_id='lantern', target_confirmed=True, roll_die=lambda sides: self.fail(f'Unexpected d{sides} roll'), umd_roll=(1, 10))
        self.assertEqual((spent['actions']['standard'], receipt['chargeSpent'], effects), (0, 0, []))
        self.assertIn('umd-lockout', preview_trigger(self.core, updated, 'hero', key,
                      game_seconds=86399, target_confirmed=True)['blockerIds'])
        self.assertFalse(preview_trigger(self.core, updated, 'hero', key,
                         game_seconds=86400, target_confirmed=True)['blockerIds'])

    def test_reference_rows_preserve_tradition_and_wand_caster_level_variants(self):
        tables = self.core['inventory']['magicAccessoryTables']['tablesById']
        for tradition in ('arcane', 'divine'):
            row = tables[f'{tradition}-scrolls']['rowsById']['1:cure-light-wounds']
            self.assertEqual(row['spellId'], 'cure-light-wounds')
        row = tables['wands']['rowsById']['fireball-10th']
        self.assertEqual((row['spellId'], row['casterLevel'], row['priceCp']), ('fireball', 10, 2250000))
        self.assertEqual(row['itemId'], 'magic:wands:fireball-10th')

    def test_staff_shared_pool_and_wielder_scaling(self):
        ledger, key = register_trigger_loot(self.core, new_inventory(), 'hero', 'magic:staff-fire', remaining_charges=2)
        held = equip_item(self.core, ledger, 'hero', key, hand='primary')
        context = dict(power_id='wall-of-fire', spell_list_ids=['sorcerer-wizard'], target_confirmed=True,
                       manual_outcome='resolved-by-table', staff_track={'spellListId': 'sorcerer-wizard',
                                                                        'abilityScore': 20, 'casterLevel': 11})
        plan = preview_trigger(self.core, held, 'hero', key, game_seconds=0, **context)
        self.assertEqual((plan['chargeCost'], plan['casterLevel'], plan['saveDc']), (2, 11, 19))
        self.assertFalse(plan['blockerIds'])
        battle, _ = start_next_turn(new_encounter(['hero']))
        after, _, effects, receipt = use_trigger(self.core, held, battle, 'hero', key, **context,
            attempt_id='staff', target_id='wall', roll_die=self.fail)
        self.assertEqual((effects, receipt['chargeSpent']), ([], 2))
        context['power_id'] = 'burning-hands'
        self.assertIn('insufficient-charges', preview_trigger(self.core, after, 'hero', key, game_seconds=0,
                                                               **context)['blockerIds'])

    def test_potion_interruption_and_scroll_share_spell_effect(self):
        from tools.magic_item_use import register_single_use_loot, single_use_plan, use_single

        for key, profile, facts in (
            ('magic:potions-oils:mage-armor-potion', {'spell_level': 1}, {'can_use_dose': True}),
            ('magic:arcane-scrolls:1:mage-armor', {}, {'scroll_access': dict(deciphered=True, canRead=True,
               tradition='arcane', spellListId='sorcerer-wizard', abilityScore=12, casterLevel=1)}),
        ):
            with self.subTest(key=key):
                ledger, instance = register_single_use_loot(self.core, new_inventory(), 'hero', key,
                                                           caster_level=1, **profile)
                held = equip_item(self.core, ledger, 'hero', instance, hand='primary')
                battle, _ = start_next_turn(new_encounter(['hero']))
                facts.update(target_id='recipient', target_confirmed=True, caller_provokes=True)
                plan = single_use_plan(self.core, held, 'hero', instance, **facts)
                self.assertTrue(plan['provokes'])
                if 'scroll_access' in facts:
                    # 2026-12-07 ruling: reading provokes; the defensive
                    # option is Concentration DC 15 + spell level.
                    self.assertEqual(plan['defensiveActivationDc'], 16)
                else:
                    self.assertNotIn('defensiveActivationDc', plan)
                with self.assertRaisesRegex(ValueError, 'consumes'):
                    use_single(self.core, held, battle, 'hero', instance, attempt_id='try',
                               outcome='interrupted', roll_die=self.fail, **facts)
                after, _, effects, receipt = use_single(self.core, held, battle, 'hero', instance,
                               attempt_id='used', outcome='applied', roll_die=self.fail, **facts)
                self.assertTrue(receipt['consumed'])
                self.assertEqual(effects[0]['expiry']['gameSeconds'], 3600)
                self.assertIn('already-consumed', single_use_plan(self.core, after, 'hero', instance, **facts)['blockerIds'])

    def test_rod_uses_real_slot_without_surcharge(self):
        from tools.magic_item_use import begin_rod_cast, metamagic_rod_for
        from tools.spellcasting import new_slots, plan_cast, slot_budget

        ledger, key = add_item(self.core, new_inventory(), 'magic:rod-metamagic-extend-lesser',
                               dict(kind='carrier', actorId='hero'))
        held = equip_item(self.core, ledger, 'hero', key, hand='primary')
        rod = metamagic_rod_for(self.core, held, 'hero', key, day_id=1)
        plan = plan_cast(self.core, 'sorcerer', 'mage-armor', 14, metamagic_rod=rod)
        self.assertEqual((plan['requiredSlotLevel'], plan['transforms']['durationMultiplier'], plan['timing']['action']),
                         (1, 2, 'full-round'))
        slots = new_slots('sorcerer', slot_budget(self.core, 'sorcerer', 1, 14))
        battle, _ = start_next_turn(new_encounter(['hero']))
        after, _, used, _ = begin_rod_cast(self.core, held, battle, 'hero', slots, 'regular:1:0',
                                         plan, day_id=1, known_spell_ids={'mage-armor'})
        self.assertTrue(used['slots']['regular:1:0']['expended'])
        self.assertEqual(metamagic_rod_for(self.core, after, 'hero', key, day_id=1)['used'], 1)
        self.assertEqual(metamagic_rod_for(self.core, after, 'hero', key, day_id=2)['used'], 0)
        with self.assertRaisesRegex(ValueError, 'stale'):
            begin_rod_cast(self.core, after, battle, 'hero', slots, 'regular:1:0', plan, day_id=1)

    def test_every_market_row_links_to_inventory_and_powers_link_to_spells(self):
        inv = self.core['inventory']
        spell_ids = {spell['id'] for spell in self.core['magic']['spells']}
        for table in inv['magicAccessoryTables']['tablesById'].values():
            for row in table['rowsById'].values():
                if 'priceCp' in row:
                    ids = row.get('itemIds') or [row['itemId']]
                    for key in ids:
                        item = inv['itemsById'][key]
                        power = item.get('itemUse', {})
                        powers = power.get('powersById', {}) or ({'single': power} if power else {})
                        for entry in powers.values():
                            self.assertIn(entry['spellId'], spell_ids, key)
        grouped = inv['magicAccessoryTables']['tablesById']['divine-scrolls']['rowsById']['1:protection-from-chaos-evil-good-law']
        self.assertEqual(len(grouped['itemIds']), 4)

    def test_wondrous_market_tables_remain_reference_only(self):
        table = self.core['inventory']['wondrousItemTables']
        self.assertEqual(table['resolution'], 'reference-only')
        # Market coverage includes the talisman of the sphere, which has no
        # percentile slot. Shrouds come from the treasure table and prose.
        self.assertEqual(len(table['rowsById']), 301)
        self.assertIn('shrouds-of-disintegration', table['tiersById']['minor']['rowIds'])
        self.assertIn('talisman-of-the-sphere', table['tiersById']['medium']['rowIds'])
        self.assertEqual(table['priceConflicts'], [])
        for name, tier in table['tiersById'].items():
            self.assertEqual(len(tier['rowIds']), 101 if name == 'medium' else 100)
            self.assertTrue(set(tier['rowIds']) <= table['rowsById'].keys())
        self.assertEqual(table['rowsById']['feather-token-anchor']['priceCp'], 5000)

    def test_wondrous_prices_link_to_definitions_and_prose(self):
        inv = self.core['inventory']
        table = inv['wondrousItemTables']
        self.assertEqual(table['unlinkedRowIds'], [])
        for key, row in table['rowsById'].items():
            item = inv['itemsById'][row['itemId']]
            if key not in table['unlinkedRowIds']:
                self.assertIn(item['descriptionFamilyId'], table['descriptionFamiliesById'])
                self.assertEqual(item['source']['file'], 'WONDROUS ITEMS.txt')
            self.assertNotIn('priceCp', item)

    def test_wondrous_possession_wear_and_configured_modes(self):
        from tools.item_custody import drop_item

        ledger = new_inventory()
        for row in ('amulet-of-health-2', 'cloak-of-charisma-2', 'cloak-of-elvenkind',
                    'ioun-stone-dusty-rose-prism', 'bracers-of-armor-2'):
            ledger, _ = add_item(self.core, ledger, 'magic:wondrous:' + row,
                         dict(kind='carrier', actorId='hero'), instance_id=row, owner_id='hero')
        history = replay_level_history(self.core, ['fighter'])

        def sheet(state):
            return derive_sheet(self.core, history, 'human', dict.fromkeys(('str','dex','con','int','wis','cha'), 10),
                                actor_id='hero', inventory_state=state, skill_ranks={'hide': 1})

        self.assertEqual(sheet(ledger)['abilityScores']['con'], 10)
        self.assertEqual(sheet(ledger)['abilityScores']['cha'], 12)
        worn = equip_item(self.core, ledger, 'hero', 'amulet-of-health-2', slotId='throat')
        worn = equip_item(self.core, worn, 'hero', 'cloak-of-elvenkind', slotId='shoulders')
        self.assertEqual(sheet(worn)['skillTotals']['hide'], 1)
        worn = equip_item(self.core, worn, 'hero', 'cloak-of-elvenkind', slotId='shoulders', itemHoodRaised=True)
        worn = equip_item(self.core, worn, 'hero', 'ioun-stone-dusty-rose-prism', iounOrbitConfirmed=True)
        worn = equip_item(self.core, worn, 'hero', 'bracers-of-armor-2', slotId='arms')
        result = sheet(worn)
        self.assertEqual(result['skillTotals']['hide'], 6)
        self.assertEqual(result['abilityScores']['con'], 12)
        self.assertEqual((result['ac']['normal']['total'], result['ac']['touch']['total']), (13, 11))
        dropped = drop_item(self.core, worn, 'cloak-of-charisma-2', 'floor', access_confirmed=True)
        self.assertEqual(sheet(dropped)['abilityScores']['cha'], 10)

    def test_elixir_uses_shared_expiry_and_is_consumed_once(self):
        from tools.magic_item_use import active_wondrous_effects, use_wondrous_dose

        ledger, key = add_item(self.core, new_inventory(), 'magic:wondrous:elixir-of-hiding',
                               dict(kind='carrier', actorId='hero'))
        held = equip_item(self.core, ledger, 'hero', key, hand='primary')
        battle, _ = start_next_turn(new_encounter(['hero']))
        used, spent, effect = use_wondrous_dose(self.core, held, battle, 'hero', key,
                                               attempt_id='drink', confirmed_action='standard')
        self.assertEqual(spent['actions']['standard'], 0)
        self.assertEqual(effect['expiry']['gameSeconds'], 3600)
        self.assertEqual(active_wondrous_effects(self.core, [effect], 'hero', {'gameSeconds': 3599})[0][0]['amount'], 10)
        self.assertEqual(active_wondrous_effects(self.core, [effect], 'hero', {'gameSeconds': 3600}), [])
        with self.assertRaisesRegex(ValueError, 'unconsumed'):
            use_wondrous_dose(self.core, used, battle, 'hero', key, attempt_id='again', confirmed_action='standard')

    def test_wondrous_book_requires_work_and_calendar_span(self):
        from tools.magic_item_use import study_wondrous_book

        ledger, key = add_item(self.core, new_inventory(), 'magic:wondrous:tome-of-clear-thought-2',
                               dict(kind='carrier', actorId='hero'))
        day = 86400
        state, benefit = study_wondrous_book(self.core, ledger, 'hero', key,
                                           start_seconds=0, end_seconds=2 * day)
        self.assertIsNone(benefit)
        with self.assertRaisesRegex(ValueError, 'overlap'):
            study_wondrous_book(self.core, state, 'hero', key, start_seconds=1, end_seconds=6 * day)
        state, benefit = study_wondrous_book(self.core, state, 'hero', key,
                                           start_seconds=6 * day - 3600, end_seconds=6 * day)
        self.assertTrue(state['itemsByInstanceId'][key]['state']['consumed'])
        self.assertEqual((benefit['modifier']['statId'], benefit['modifier']['amount'],
                          benefit['modifier']['bonusType']), ('ability:int', 2, 'inherent'))

    def test_talisman_links_control_timing_without_applying_a_sheet_bonus(self):
        inventory = self.core['inventory']
        row = inventory['wondrousItemTables']['rowsById']['talisman-of-the-sphere']
        item = inventory['itemsById'][row['itemId']]
        self.assertEqual((row['priceCp'], item['weightLb'], item['aura']['casterLevel']), (900000, 1, 16))
        control = item['sphereControlProfile']
        self.assertEqual(control['nonArcanePickupDamage']['dice'], '5d6')
        self.assertEqual(control['maintenanceAfterControl'], {'unit': 'round', 'amount': 2})
        self.assertNotIn('itemGrants', item)
        self.assertEqual(item['resolution'], 'supported-workflow')

    def test_eyes_of_the_eagle_pair_and_tooltip(self):
        from tools.item_custody import inventory_for
        from tools.tooltip_catalog import tooltip

        ledger, key = add_item(self.core, new_inventory(), 'magic:wondrous:eyes-of-the-eagle',
                               dict(kind='carrier', actorId='hero'))
        equipped = equip_item(self.core, ledger, 'hero', key, slotId='face')
        history = replay_level_history(self.core, ['fighter'])
        for state, worn in ((ledger, False), (equipped, True), (unequip_item(equipped, 'hero', key), False)):
            sheet = derive_sheet(self.core, history, 'human', dict.fromkeys(('str','dex','con','int','wis','cha'), 10),
                                 actor_id='hero', inventory_state=state, skill_ranks={'spot': 1})
            self.assertEqual(sheet['skillTotals']['spot'], 6 if worn else 1)
            view = inventory_for(self.core, state, 'hero')['magicItemsByInstanceId'][key]
            tip = tooltip(self.core, 'eyes-of-the-eagle-pair', view)
            self.assertEqual(tip['rows'][0]['value'], worn)
            self.assertEqual(len(tip['rows']), 3 if worn else 2)
            self.assertIn('not one bonus per lens', tip['text'])
