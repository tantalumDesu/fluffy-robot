import json
import unittest

from tools.composed_items import register_magic_loot
from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, drop_item, equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.spellcasting import armor_spell_failure


class ItemSheetRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.history = replay_level_history(cls.core, ['fighter'])
        cls.scores = dict(str=18, dex=16, con=12, int=10, wis=10, cha=10)
        cls.location = dict(kind='carrier', actorId='hero')

    def sheet(self, ledger, **kwargs):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=ledger,
                            actor_id='hero', **kwargs)

    def test_tool_use_is_contextual_and_appraisal_tools_stack(self):
        ledger, lens = add_item(self.core, new_inventory(), 'gear:magnifying-glass', self.location)
        ledger, scale = add_item(self.core, ledger, 'gear:scale-merchant-s', self.location)
        ledger, generic = add_item(self.core, ledger, 'gear:tool-masterwork', self.location)
        ranks = dict(appraise=1, heal=1)
        normal = self.sheet(ledger, skill_ranks=ranks)
        selected = dict(appraise=dict(instanceIds=[lens, scale], facts=dict(smallOrDetailedItem=True, valuedByWeight=True)),
                        heal=dict(instanceIds=[generic]))
        sheet = self.sheet(ledger, skill_ranks=ranks, skill_tool_uses=selected)
        self.assertEqual(sheet['skillTotals']['appraise'], normal['skillTotals']['appraise'] + 4)
        self.assertEqual(sheet['skillTotals']['heal'], normal['skillTotals']['heal'])
        self.assertEqual(sheet['toolCheckModifiersBySkillId']['heal']['missingFactIds'], ['appropriateMasterworkTool'])
        selected['heal']['facts'] = dict(appropriateMasterworkTool=True)
        self.assertEqual(self.sheet(ledger, skill_ranks=ranks, skill_tool_uses=selected)['skillTotals']['heal'], 3)
        dropped = drop_item(self.core, ledger, lens, 'ground', access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'not accessible'):
            self.sheet(dropped, skill_ranks=ranks, skill_tool_uses=selected)

    def test_improvised_tools_penalty_and_masterwork_replacement(self):
        ledger, tools = add_item(self.core, new_inventory(), 'gear:thieves-tools-masterwork', self.location)
        ranks = {'open-lock': 1}
        for use, delta in ((dict(improvisedTools=True), -2), (dict(instanceIds=[tools]), 2)):
            result = self.sheet(ledger, skill_ranks=ranks, skill_tool_uses={'open-lock': use})
            self.assertEqual(result['toolCheckModifiersBySkillId']['open-lock']['amount'], delta)

    def test_mithral_fitted_profile_movement_and_spell_failure(self):
        ledger, armor = register_magic_loot(self.core, new_inventory(), self.location,
                      base_item_id='armor:chainmail', material_id='mithral', base_facts={'primarilyMetal': True})
        ledger = equip_item(self.core, ledger, 'hero', armor)
        sheet = self.sheet(ledger)
        self.assertEqual(sheet['landSpeedFt'], 30)
        self.assertEqual(sheet['inventory']['carriedWeightLb'], 20)
        profile, = sheet['wornEquipment']
        self.assertEqual((profile['effectiveArmorBand'], profile['armorCheckPenalty'], profile['maxDexBonus']),
                         ('light', -2, 4))
        item = [profile['itemId']]
        self.assertEqual(armor_spell_failure(self.core, 'wizard', 'arcane', ['S'], item,
                                            inventory_state=ledger)['percent'], 20)
        self.assertEqual(armor_spell_failure(self.core, 'bard', 'arcane', ['S'], item,
                                            inventory_state=ledger)['percent'], 0)

    def test_adamantine_defense_and_composite_bow_strength(self):
        ledger, armor = register_magic_loot(self.core, new_inventory(), self.location,
                       base_item_id='armor:chainmail', material_id='adamantine', base_facts={'primarilyMetal': True})
        ledger = equip_item(self.core, ledger, 'hero', armor)
        ledger, bow = add_item(self.core, ledger, 'weapon:longbow-composite', self.location,
                               item_state={'strengthRating': 5})
        ledger = equip_item(self.core, ledger, 'hero', bow, gripHands=['primary','offhand'], proficient=True)
        sheet = self.sheet(ledger)
        self.assertEqual(sheet['damageReduction'][0]['amount'], 2)
        attack, = sheet['attacks']
        self.assertEqual(attack['strengthDamageModifier'], 4)
        self.assertEqual(attack['breakdown']['strengthRating'], -2)

    def test_masterwork_is_instanced_and_tower_penalty_is_not_a_weapon_property(self):
        ledger, sword = add_item(self.core, new_inventory(), 'weapon:longsword', self.location,
                                 item_state={'masterwork': True})
        ledger = equip_item(self.core, ledger, 'hero', sword, hand='primary', proficient=True)
        alone = self.sheet(ledger)['attacks'][0]
        self.assertEqual(alone['breakdown']['effects'], 1)
        self.assertEqual(alone['weaponDamageModifier'], 0)
        ledger, shield = add_item(self.core, ledger, 'armor:shield-tower', self.location,
                                  item_state={'masterwork': True})
        ledger = equip_item(self.core, ledger, 'hero', shield, hand='offhand')
        sheet = self.sheet(ledger)
        self.assertEqual(sheet['attacks'][0]['attackBonus'], alone['attackBonus'] - 2)
        self.assertEqual(sheet['wornEquipment'][0]['armorCheckPenalty'], -9)
