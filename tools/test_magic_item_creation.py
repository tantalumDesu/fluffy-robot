import json
from copy import deepcopy
import unittest

from tools.magic_item_creation import preview_creation
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.tooltip_catalog import tooltip


class MagicItemCreationTest(unittest.TestCase):
    def setUp(self):
        self.core = load_core()

    def test_production_catalog_exposes_sourced_choices(self):
        draft = preview_creation(self.core, base_item_id='weapon:longsword')
        self.assertEqual(draft['missingFactIds'], ['recipeId'])
        self.assertIn('weapon-enhancement-1', draft['effectChoicesById'])
        # Weapon-defending is typed now; the tier-selector prose rows stay reference.
        self.assertIn('effect-or-material-not-wired', draft['effectChoicesById']['armor-fortification']['blockerIds'])
        self.assertNotIn('effect-or-material-not-wired', draft['effectChoicesById']['weapon-defending']['blockerIds'])
        self.assertFalse(draft['canCraft'])
        self.assertEqual(tooltip(self.core, 'magic-item-creation', draft)['kind'], 'projection')

    def test_fixture_composition_explains_choices_and_does_not_commit(self):
        # A non-mutating fixture overlay: the shared parsed core stays clean
        # and the name's promise ("does not commit") holds.
        fixtures = dict(
            recipesById={'test-recipe': dict(baseKinds=['weapon'], requiredFeatIds=['test-feat'])},
            materialsById={'test-metal': dict(baseKinds=['weapon'])},
            effectsById={
                'test-effect': dict(recipeIds=['test-recipe'], requiredMaterialIds=['test-metal'],
                                    incompatibleEffectIds=['test-other'], minimumCasterLevel=3),
                'test-other': {},
            },
        )
        catalog = self.core['inventory']['magicItemCreation']
        fixture_core = dict(self.core, inventory=dict(self.core['inventory'],
                                                      magicItemCreation=dict(catalog, **fixtures)))
        selection = dict(base_item_id='weapon:longsword', recipe_id='test-recipe',
                         material_id='test-metal', effect_ids=['test-effect'])
        missing = preview_creation(fixture_core, **selection)
        self.assertEqual(missing['status'], 'needs-input')
        self.assertEqual(missing['missingFactIds'], ['featIds', 'casterLevel'])
        creator = dict(featIds=['test-feat'], casterLevel=3)
        eligible = preview_creation(fixture_core, **selection, creator=creator)
        self.assertEqual(eligible['status'], 'composition-eligible')
        self.assertFalse(eligible['canCraft'])
        self.assertIn('incompatible-effects', eligible['effectChoicesById']['test-other']['blockerIds'])
        conflicting = preview_creation(fixture_core, **dict(selection, effect_ids=['test-effect', 'test-other']),
                                       creator=creator)
        self.assertEqual(conflicting['status'], 'blocked')
        self.assertEqual(conflicting['blockerIds'], ['incompatible-effects'])
        wrong_base = preview_creation(fixture_core, **dict(selection, base_item_id='gear:bedroll'), creator=creator)
        self.assertIn('base-kind-not-allowed', wrong_base['blockerIds'])

    def test_found_loot_uses_typed_grants_without_crafting_or_name_parsing(self):
        from tools.composed_items import register_magic_loot
        from tools.derived_stats import derive_sheet
        from tools.item_custody import equip_item, new_inventory, transfer_item, unequip_item
        from tools.level_history import replay_level_history

        core = deepcopy(self.core)
        options = core['inventory']['magicItemCreation']
        def grant(scope, stat, amount, bonus):
            return dict(scope=scope, modifier=dict(id='fixture-' + stat, operation='modifier',
                        statId=stat, amount=amount, bonusType=bonus, stacking='highest-same-type'))
        options['materialsById']['test-metal'] = dict(baseKinds=['weapon'], weightLb=2,
                                                     damageBypassTags=['fixture-metal'])
        options['effectsById'].update(
            blade=dict(requiredFeatIds=['craft-only'], minimumCasterLevel=12,
                       grants=[grant('wielded-weapon', 'attack', 2, 'enhancement'),
                               grant('wielded-weapon', 'weapon-damage', -1, 'enhancement')]),
            band=dict(baseItemIds=['gear:signet-ring'], allowedSlotIds=['ring-left', 'ring-right'],
                      grants=[grant('worn', 'ac', 1, 'deflection')]),
        )
        ledger = new_inventory(balances_cp={'hero': 100})
        location = dict(kind='carrier', actorId='hero')
        ledger, weapon = register_magic_loot(core, ledger, location, owner_id='hero',
                                             name='Plain label', base_item_id='weapon:longsword',
                                             material_id='test-metal', effect_ids=['blade'])
        ledger, ring = register_magic_loot(core, ledger, location, owner_id='hero',
                                           name='Another label', base_item_id='gear:signet-ring', effect_ids=['band'])
        history = replay_level_history(core, ['fighter'])
        scores = dict(str=14, dex=12, con=12, int=10, wis=10, cha=10)
        def sheet(state, actor='hero'):
            return derive_sheet(core, history, 'human', scores, inventory_state=state, actor_id=actor,
                                weapon_proficiencies=['weapon:longsword'])
        carried = sheet(ledger)
        self.assertEqual(carried['inventory']['purse']['balanceCp'], 100)
        self.assertEqual(carried['attacks'][0]['itemId'], 'weapon:unarmed-strike')
        with self.assertRaisesRegex(ValueError, 'eligible equipment slot'):
            equip_item(core, ledger, 'hero', ring, slotId='head')
        ledger = equip_item(core, ledger, 'hero', ring, slotId='ring-left')
        ledger = equip_item(core, ledger, 'hero', weapon, hand='primary', held=True)
        active = sheet(ledger)
        self.assertEqual(active['attacks'][0]['breakdown']['effects'], 2)
        self.assertEqual(active['attacks'][0]['weaponDamageModifier'], -1)
        self.assertIn('fixture-metal', active['attacks'][0]['damageBypassTags'])
        self.assertEqual(active['ac']['normal']['total'], carried['ac']['normal']['total'] + 1)
        self.assertEqual(sheet(unequip_item(ledger, 'hero', ring))['ac'], carried['ac'])
        transferred = transfer_item(core, ledger, weapon, 'new', dict(kind='carrier', actorId='new'),
                                    access_confirmed=True)
        self.assertEqual(sheet(transferred)['attacks'][0]['itemId'], 'weapon:unarmed-strike')
        self.assertEqual(transferred['itemsByInstanceId'][weapon]['currentOwnerId'], 'new')
        self.assertNotIn(transferred['itemsByInstanceId'][weapon]['itemId'], core['inventory']['itemsById'])

    def test_sourced_arms_and_armor_loot(self):
        from tools.composed_items import register_magic_loot
        from tools.derived_stats import derive_sheet
        from tools.item_custody import equip_item, new_inventory
        from tools.level_history import replay_level_history

        core = self.core
        location = dict(kind='carrier', actorId='hero')
        state = new_inventory()
        for base, options, assignment in (
            ('armor:chain-shirt', ['armor-enhancement-2'], {}),
            ('armor:shield-light-wooden', ['armor-enhancement-1'], {'hand': 'offhand'}),
            ('weapon:longsword', ['weapon-enhancement-2', 'weapon-keen'], {'hand': 'primary', 'held': True}),
        ):
            state, key = register_magic_loot(core, state, location, base_item_id=base,
                                              effect_ids=options, owner_id='hero')
            state = equip_item(core, state, 'hero', key, **assignment)
        history = replay_level_history(core, ['fighter'])
        sheet = derive_sheet(core, history, 'human', dict(str=14, dex=12, con=12, int=10, wis=10, cha=10),
                             inventory_state=state, actor_id='hero', weapon_proficiencies=['weapon:longsword'])
        self.assertEqual(sheet['attacks'][0]['weaponDamageModifier'], 2)
        self.assertEqual(sheet['attacks'][0]['breakdown']['effects'], 2)
        self.assertIn('magic', sheet['attacks'][0]['damageBypassTags'])
        self.assertEqual(sheet['ac']['normal']['total'], 19)
        self.assertEqual(sheet['armorCheckPenalty'], -1)

    def test_real_recipe_prerequisites_and_material_facts(self):
        select = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
                      effect_ids=['weapon-enhancement-2', 'weapon-keen'])
        creator = dict(featIds=['craft-magic-arms-and-armor'], availableSpellIds=['keen-edge'], casterLevel=6)
        result = preview_creation(self.core, **select, creator=creator, base_facts={'masterwork': True})
        self.assertIn('creator-caster-level-too-low', result['blockerIds'])
        result = preview_creation(self.core, **select, creator=dict(creator, casterLevel=10),
                                  base_facts={'masterwork': True})
        self.assertEqual(result['effectiveBonus'], 3)
        self.assertEqual(result['status'], 'composition-eligible')
        self.assertFalse(result['canCraft'])
        result = preview_creation(self.core, base_item_id='weapon:longsword', acquisition='loot',
                                  material_id='alchemical-silver')
        self.assertEqual(result['missingFactIds'], ['steelWeapon'])
        self.assertTrue(preview_creation(self.core, base_item_id='weapon:longsword', acquisition='loot',
                                       material_id='alchemical-silver', base_facts={'steelWeapon': True})['canRegisterLoot'])
        self.assertIn('enhancement-required', preview_creation(self.core, base_item_id='weapon:longsword',
                      acquisition='loot', effect_ids=['weapon-keen'])['blockerIds'])

    def test_transcribed_table_pricing_separates_magic_value_from_base_item(self):
        def quote(base, *effects):
            return preview_creation(self.core, base_item_id=base, acquisition='loot', effect_ids=effects)['priceQuote']

        keen = quote('weapon:longsword', 'weapon-enhancement-1', 'weapon-keen')
        self.assertEqual(keen['status'], 'quoted')
        self.assertEqual((keen['masterworkItemPriceCp'], keen['magicBasePriceCp'], keen['marketPriceCp']),
                         (31500, 800000, 831500))
        self.assertEqual((keen['suppliesCp'], keen['xp'], keen['workDays']), (400000, 320, 8))
        armor = quote('armor:chain-shirt', 'armor-enhancement-1')
        self.assertEqual((armor['marketPriceCp'], armor['suppliesCp'], armor['xp'], armor['workDays']),
                         (125000, 50000, 40, 1))
        dart = quote('weapon:dart', 'weapon-enhancement-1')
        self.assertEqual(dart['masterworkItemPriceCp'], 30050)
        pricing = self.core['inventory']['magicItemCreation']['pricing']
        self.assertEqual(pricing['specificItemsById']['mithral-shirt']['marketPriceCp'], 110000)
        self.assertEqual(pricing['propertyTablesById']['armor-shield']['armor-fortification-light']['bonusEquivalent'], 1)
        self.assertEqual(pricing['propertyPriceConflicts'], [])

    def test_unwired_material_and_split_item_prices_are_not_guessed(self):
        material = preview_creation(self.core, base_item_id='weapon:longsword', acquisition='loot',
                                    effect_ids=['weapon-enhancement-1'], material_id='cold-iron',
                                    base_facts={'hasMetalParts': True})
        self.assertTrue(material['canRegisterLoot'])
        self.assertEqual(material['priceQuote']['reasonIds'], ['material-pricing-not-wired'])
        for base, blocker in (('weapon:quarterstaff', 'double-weapon-head-selection-not-wired'),
                              ('weapon:arrows-20', 'ammunition-batch-not-wired')):
            result = preview_creation(self.core, base_item_id=base, acquisition='loot',
                                      effect_ids=['weapon-enhancement-1'])
            self.assertFalse(result['canRegisterLoot'])
            self.assertIn(blocker, result['blockerIds'])


class EpicCraftingRulesTest(unittest.TestCase):
    """ELH Creating Epic Magic Items — the process rules pinned from the canon."""

    def setUp(self):
        self.epic = load_core()['inventory']['magicItemCreation']['epicCrafting']

    def test_epic_weapon_definition(self):
        weapon = self.epic['epicWeapon']
        self.assertEqual(weapon['definition'],
                         'Epic weapons are any weapon with >+10 effective enhancement bonus.')
        self.assertEqual(weapon['rule'], {'effectiveEnhancementBonusMoreThan': 10})
        self.assertIn('user adjudication 2026-12-16', weapon['provenance'])

    def test_minimum_caster_level_for_epic_spells(self):
        caster = self.epic['minimumCasterLevel']
        self.assertEqual(caster['appliesToSpellLevelAtLeast'], 10)
        self.assertEqual(caster['formula'], '11 + spell level')
        self.assertEqual(caster['examples'], [{'spellLevel': 10, 'minimumCasterLevel': 21},
                                              {'spellLevel': 17, 'minimumCasterLevel': 28}])

    def test_prerequisites_require_both_feat_versions(self):
        prereq = self.epic['prerequisites']
        self.assertIn('epic and nonepic version', prereq['rule'])
        self.assertEqual(prereq['exampleFeatIds'], ['craft-staff', 'craft-epic-staff'])

    def test_beyond_limit_multiplier_applies_to_the_epic_portion_only(self):
        market = self.epic['marketPrice']
        self.assertEqual(market['beyondLimitMultiplier'], 10)
        base, strength_only, combo = market['examples']
        self.assertEqual(base['priceGp'], 36000)  # 6^2 x 1,000, nonepic
        self.assertEqual(strength_only['priceGp'], 640000)  # 8^2 x 1,000 x 10
        self.assertEqual(combo['strengthPriceGp'], 640000)
        self.assertEqual(combo['constitutionPriceGp'], 72000)  # doubled, not multiplied
        self.assertEqual(combo['constitutionBasisGp'], 36000)
        self.assertEqual(combo['priceGp'], 712000)

    def test_xp_cost_formulas_and_worked_examples(self):
        xp = self.epic['xpCost']
        self.assertEqual(xp['item'], {'marketPriceDivisor': 100, 'flatXp': 10000})
        self.assertEqual(xp['scroll'], {'marketPriceDivisor': 25, 'flatXp': 1000})
        ring, scroll = xp['examples']
        self.assertEqual(ring['xpCost'], 30000)  # 2,000,000 / 100 + 10,000
        self.assertEqual(scroll['xpCost'], 1210)  # 5,250 / 25 + 1,000
        for example in (ring, scroll):
            self.assertEqual(example['xpCost'],
                             example['marketPriceGp'] // example['divisor'] + example['flatXp'])
