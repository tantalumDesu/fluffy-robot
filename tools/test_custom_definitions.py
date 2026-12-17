"""Campaign definitions: DM-authored items, spells, and effects."""
import unittest

from tools.campaign_ledger import (add_party_member, new_campaign_ledger,
                                   player_campaign_view)
from tools.composed_items import effective_item_core
from tools.core_cache import load_core
from tools.custom_definitions import (define_custom_item, define_custom_spell,
                                      record_custom_effect)

CORE = load_core()


class CustomItemTest(unittest.TestCase):
    def test_a_custom_item_resolves_as_text_only(self):
        inventory, key = define_custom_item(
            CORE, new_campaign_ledger()['inventory'],
            name='Lantern of the Long Night',
            description='A brass lantern that never gutters.',
            properties=['Sheds light as a torch, even in magical darkness.'],
            marketPriceCp=20000, weightLb=2)
        self.assertTrue(key.startswith('custom:'))
        self.assertEqual(inventory['customItemsById'][key]['name'],
                         'Lantern of the Long Night')
        view = effective_item_core(CORE, inventory)
        record = view['inventory']['itemsById'][key]
        self.assertEqual(record['kind'], 'custom')
        self.assertEqual(record['properties'],
                         ['Sheds light as a torch, even in magical darkness.'])
        self.assertEqual(record['marketPriceCp'], 20000)
        self.assertNotIn('grants', record)

    def test_custom_items_fail_closed(self):
        state = new_campaign_ledger()['inventory']
        with self.assertRaisesRegex(ValueError, 'name'):
            define_custom_item(CORE, state, name='', description='x')
        with self.assertRaisesRegex(ValueError, 'description'):
            define_custom_item(CORE, state, name='Lantern', description=None)
        with self.assertRaisesRegex(ValueError, 'marketPriceCp'):
            define_custom_item(CORE, state, name='Lantern', description='x',
                               marketPriceCp=-5)
        with self.assertRaisesRegex(ValueError, 'Unknown equipment slot'):
            define_custom_item(CORE, state, name='Lantern', description='x',
                               allowedSlotIds=['headband'])

    def test_a_custom_item_can_be_granted_like_any_instance(self):
        from tools.campaign_ledger import grant_item

        ledger = new_campaign_ledger(day_id=1)
        ledger['inventory'], key = define_custom_item(
            CORE, ledger['inventory'], name='Map of the Cold Road',
            description='A hand-drawn map north.')
        ledger, instance_id = grant_item(CORE, ledger, key,
                                         dict(kind='carrier', actorId='hero'))
        instance = ledger['inventory']['itemsByInstanceId'][instance_id]
        self.assertEqual(instance['itemId'], key)


class CustomSpellTest(unittest.TestCase):
    def test_a_custom_spell_records_the_dms_definition(self):
        ledger, key = define_custom_spell(
            new_campaign_ledger(), name='Frostward',
            description='Wards one creature against cold.',
            school='abjuration', spellLevel=2, rangeText='touch')
        record = ledger['customSpellsById'][key]
        self.assertTrue(key.startswith('custom:'))
        self.assertEqual(record['spellLevel'], 2)
        self.assertEqual(record['school'], 'abjuration')
        self.assertEqual(record['rangeText'], 'touch')
        self.assertIsNone(record['savingThrowText'])

    def test_custom_spells_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'name'):
            define_custom_spell(new_campaign_ledger(), name=' ', description='x')
        with self.assertRaisesRegex(ValueError, 'spellLevel'):
            define_custom_spell(new_campaign_ledger(), name='Frostward',
                                description='x', spellLevel=12)
        with self.assertRaisesRegex(ValueError, 'Unknown custom spell fields'):
            define_custom_spell(new_campaign_ledger(), name='Frostward',
                                description='x', damageText='2d6')


class CustomEffectTest(unittest.TestCase):
    def test_recording_confirms_the_numbers(self):
        ledger, entry_id = record_custom_effect(
            new_campaign_ledger(day_id=3), text='Grumnir is shaken by the aurora.',
            targetActorIds=['grumnir'], durationSeconds=60,
            adjustmentsByActorId={'grumnir': [
                dict(statId='attack', amount=-2, stacking='sum', id='shaken')]})
        self.assertEqual(entry_id, 1)
        entry = ledger['customEffects'][0]
        self.assertEqual(entry['dayId'], 3)
        self.assertEqual(entry['adjustmentsByActorId']['grumnir'][0]['amount'], -2)

    def test_adjustments_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'text'):
            record_custom_effect(new_campaign_ledger(), text=' ')
        with self.assertRaisesRegex(ValueError, 'integer amount'):
            record_custom_effect(new_campaign_ledger(), text='shaken',
                                 adjustmentsByActorId={'hero': [dict(statId='attack')]})
        with self.assertRaisesRegex(ValueError, 'Unknown stacking'):
            record_custom_effect(new_campaign_ledger(), text='shaken',
                                 adjustmentsByActorId={'hero': [
                                     dict(statId='attack', amount=-2, stacking='wobbly')]})
        with self.assertRaisesRegex(ValueError, 'bonusType'):
            record_custom_effect(new_campaign_ledger(), text='shaken',
                                 adjustmentsByActorId={'hero': [
                                     dict(statId='ac', amount=1,
                                          stacking='highest-same-type')]})


class PlayerBoundaryTest(unittest.TestCase):
    def test_no_dm_prep_record_crosses_the_player_view(self):
        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger, _ = define_custom_spell(ledger, name='Frostward', description='x')
        ledger, _ = record_custom_effect(ledger, text='shaken')
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(set(view), {'dayId', 'party', 'inventory', 'xp'})


if __name__ == '__main__':
    unittest.main()
