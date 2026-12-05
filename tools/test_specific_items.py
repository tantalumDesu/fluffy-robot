import json
import unittest

from tools.composed_items import effective_item_core
from tools.item_custody import equip_item, new_inventory, quote_sale
from tools.magic_item_creation import preview_creation
from tools.magic_item_grants import register_magic_item, register_specific_item
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
CARRIER = dict(kind='carrier', actorId='dm-owner')


class CompositionCoverageTest(unittest.TestCase):
    """Every named market row carries a prose-anchored, composable selection."""

    @classmethod
    def setUpClass(cls):
        cls.pricing = CORE['inventory']['magicItemCreation']
        cls.specific = cls.pricing['pricing']['specificItemsById']
        cls.effects = cls.pricing['effectsById']
        cls.materials = cls.pricing['materialsById']
        cls.items = CORE['inventory']['itemsById']

    def test_all_54_rows_have_anchored_compositions(self):
        self.assertEqual(len(self.specific), 54)
        files = {'MAGICAL WEAPONS.txt', 'MAGICAL ARMOR.txt'}
        for row_id, row in self.specific.items():
            composition = row['composition']
            self.assertIn(composition['source']['file'], files, row_id)
            self.assertGreater(composition['source']['line'], 0, row_id)
            self.assertTrue(composition['unwiredAbilityText'] or composition['effectIds']
                            or composition['materialId'], row_id)
            self.assertEqual(composition['baseFacts'].get('masterwork') is True,
                             row_id in ('cold-iron-longsword-masterwork', 'silver-dagger-masterwork'),
                             row_id)

    def test_every_selection_names_real_catalog_records(self):
        for row_id, row in self.specific.items():
            composition = row['composition']
            if composition['baseItemId']:
                self.assertIn(composition['baseItemId'], self.items, row_id)
            for effect_id in composition['effectIds']:
                self.assertIn(effect_id, self.effects, row_id)
                self.assertIn(self.effects[effect_id].get('status'), ('typed', None), row_id)
            if composition['materialId']:
                self.assertIn(composition['materialId'], self.materials, row_id)

    def test_typed_compositions_are_eligible_for_loot_registration(self):
        for row_id, row in self.specific.items():
            composition = row['composition']
            if composition['manualOnly'] or not composition['baseItemId']:
                continue
            preview = preview_creation(CORE, base_item_id=composition['baseItemId'],
                                       material_id=composition['materialId'],
                                       effect_ids=composition['effectIds'], acquisition='loot',
                                       base_facts=composition['baseFacts'])
            self.assertTrue(preview['canRegisterLoot'],
                            f'{row_id}: {preview["blockerIds"] + preview["missingFactIds"]}')

    def test_manual_only_rows_are_exactly_the_unbase_ones_plus_javelin(self):
        manual = sorted(row_id for row_id, row in self.specific.items() if row['composition']['manualOnly'])
        self.assertEqual(manual, ['javelin-of-lightning', 'screaming-bolt', 'slaying-arrow',
                                  'slaying-arrow-greater', 'sleep-arrow'])
        self.assertIn('specific-item-abilities-not-wired',
                      self.specific['javelin-of-lightning']['composition']['reviewIds'])
        ammunition = [row_id for row_id in manual if not self.specific[row_id]['composition']['baseItemId']]
        self.assertEqual(sorted(ammunition), ['screaming-bolt', 'slaying-arrow', 'slaying-arrow-greater',
                                              'sleep-arrow'])
        for row_id in ammunition:
            self.assertIn('single-instance-ammunition-base-not-wired',
                          self.specific[row_id]['composition']['reviewIds'], row_id)

    def test_typed_selections_carry_the_prose_enhancement_tier(self):
        expected = {'flame-tongue': 1, 'frost-brand': 3, 'holy-avenger': 2, 'mace-of-smiting': 3,
                    'sun-blade': 2, 'sylvan-scimitar': 3, 'winged-shield': 3, 'celestial-armor': 3,
                    'demon-armor': 4, 'luck-blade-0-wishes': 2, 'oathbow': 2}
        for row_id, tier in expected.items():
            effect_ids = self.specific[row_id]['composition']['effectIds']
            enhancement = [self.effects[key]['enhancementBonus'] for key in effect_ids
                           if 'enhancementBonus' in self.effects[key]]
            self.assertEqual(enhancement, [tier], row_id)


class DivergenceLedgerTest(unittest.TestCase):
    """Composed quotes are recorded next to the canon row price, never forced."""

    @classmethod
    def setUpClass(cls):
        cls.specific = CORE['inventory']['magicItemCreation']['pricing']['specificItemsById']

    def test_flame_tongue_divergence_is_pinned(self):
        row = self.specific['flame-tongue']
        self.assertEqual((row['marketPriceCp'], row['composition']['composedMarketPriceCp']),
                         (2071500, 1831500))
        self.assertEqual(row['composition']['pricingReviewIds'], ['named-item-price-divergence'])

    def test_sunblade_and_frost_brand_divergences_are_pinned(self):
        self.assertEqual(self.specific['sun-blade']['composition']['composedMarketPriceCp'], 833500)
        self.assertEqual(self.specific['frost-brand']['composition']['composedMarketPriceCp'], 3235000)

    def test_material_rows_record_why_no_quote_exists(self):
        for row_id in ('adamantine-battleaxe', 'mithral-shirt', 'dwarven-plate'):
            self.assertEqual(self.specific[row_id]['composition']['pricingReviewIds'],
                             ['material-pricing-not-wired'], row_id)
        for row_id in ('holy-avenger', 'mace-of-smiting'):
            self.assertEqual(self.specific[row_id]['composition']['pricingReviewIds'],
                             ['material-pricing-not-wired'], row_id)


class RegistrationTest(unittest.TestCase):
    def test_flame_tongue_registers_composes_and_sells_at_the_row_price(self):
        state = new_inventory()
        state, key = register_magic_item(CORE, state, CARRIER, specific_id='flame-tongue', owner_id='dm-owner')
        definition_id = state['itemsByInstanceId'][key]['itemId']
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][definition_id]
        self.assertEqual((definition['name'], definition['enhancementBonus'], definition['marketPriceCp']),
                         ('Flame tongue', 1, 2071500))
        self.assertEqual([p['propertyId'] for p in definition['combatProfiles']], ['weapon-flaming-burst'])
        self.assertEqual(definition['specificItemId'], 'flame-tongue')
        self.assertIn('fiery ray', definition['unwiredAbilityText'])
        quote = quote_sale(CORE, state, 'dm-owner', [key])
        self.assertEqual((quote['lines'][0]['listedPriceCp'], quote['lines'][0]['offerCp']),
                         (2071500, 2071500 // 2))
        self.assertEqual(state['balancesCp'], {})

    def test_holy_avenger_keeps_cold_iron_bypass_and_row_price(self):
        state = new_inventory()
        state, key = register_specific_item(CORE, state, CARRIER, specific_id='holy-avenger', owner_id='dm-owner')
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][state['itemsByInstanceId'][key]['itemId']]
        self.assertEqual(definition['materialBypassTags'], ['cold-iron'])
        self.assertEqual((definition['enhancementBonus'], definition['marketPriceCp']), (2, 12063000))
        self.assertIn('paladin', definition['unwiredAbilityText'])

    def test_mithral_shirt_applies_the_typed_material_rules(self):
        state = new_inventory()
        state, key = register_specific_item(CORE, state, CARRIER, specific_id='mithral-shirt', owner_id='dm-owner')
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][state['itemsByInstanceId'][key]['itemId']]
        self.assertEqual((definition['effectiveArmorBand'], definition['maxDexBonus'],
                          definition['arcaneSpellFailurePercent']), ('light', 6, 10))
        self.assertIn('specific-item-physical-divergence', definition['reviewIds'])

    def test_dwarven_plate_keeps_the_adamantine_damage_reduction(self):
        state = new_inventory()
        state, key = register_specific_item(CORE, state, CARRIER, specific_id='dwarven-plate', owner_id='dm-owner')
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][state['itemsByInstanceId'][key]['itemId']]
        self.assertEqual(definition['combatProfiles'][0]['damageReduction'], dict(amount=3, bypassAnyOf=[]))

    def test_nonmagical_masterwork_material_piece_grants_the_attack_bonus(self):
        state = new_inventory()
        state, key = register_specific_item(CORE, state, CARRIER,
                                            specific_id='cold-iron-longsword-masterwork', owner_id='dm-owner')
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][state['itemsByInstanceId'][key]['itemId']]
        self.assertTrue(definition['masterwork'])
        self.assertEqual([g['modifier']['id'] for g in definition['itemGrants']], ['masterwork-weapon'])
        self.assertEqual(definition['materialBypassTags'], ['cold-iron'])

    def test_manual_only_javelin_registers_without_auto_abilities(self):
        state = new_inventory()
        state, key = register_specific_item(CORE, state, CARRIER, specific_id='javelin-of-lightning',
                                            owner_id='dm-owner')
        eff = effective_item_core(CORE, state)
        definition = eff['inventory']['itemsById'][state['itemsByInstanceId'][key]['itemId']]
        self.assertEqual((definition['combatProfiles'], definition['itemGrants']), ([], []))
        self.assertEqual(definition['enhancementBonus'], 0)
        self.assertIn('5d6 lightning bolt', definition['unwiredAbilityText'])
        self.assertIn('specific-item-abilities-not-wired', definition['reviewIds'])

    def test_single_ammunition_rows_refuse_until_wired(self):
        state = new_inventory()
        for specific_id in ('sleep-arrow', 'slaying-arrow', 'slaying-arrow-greater', 'screaming-bolt'):
            with self.assertRaisesRegex(ValueError, 'no single-instance catalog base'):
                register_specific_item(CORE, state, CARRIER, specific_id=specific_id)
        self.assertEqual(state['itemsByInstanceId'], {})

    def test_unknown_named_item_refuses(self):
        with self.assertRaisesRegex(ValueError, 'Unknown named'):
            register_specific_item(CORE, new_inventory(), CARRIER, specific_id='holy-avenger-ii')


class EndToEndTest(unittest.TestCase):
    def test_granted_flame_tongue_equips_and_projects(self):
        from tools.derived_stats import derive_sheet
        from tools.level_history import replay_level_history
        state = new_inventory()
        state, key = register_specific_item(CORE, state, dict(kind='carrier', actorId='hero'),
                                            specific_id='flame-tongue', owner_id='hero')
        state = equip_item(CORE, state, 'hero', key, hand='primary', held=True)
        history = replay_level_history(CORE, ['fighter'] * 6)
        scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)
        sheet = derive_sheet(CORE, history, 'human', scores, inventory_state=state, actor_id='hero')
        attack = next(line for line in sheet['attacks'] if line['instanceId'] == key)
        # Fighter BAB 6 + masterwork/enhancement +1; the weapon is the composed one.
        self.assertEqual(attack['itemId'], state['itemsByInstanceId'][key]['itemId'])
        self.assertEqual(attack['breakdown']['effects'], 1)
        self.assertIn('fire', (trait.get('damageTypeId') for dice in attack.get('extraDamageDice', ())
                               for trait in [dice]))
        self.assertEqual(sheet['ac']['normal']['total'], 10)


if __name__ == '__main__':
    unittest.main()
