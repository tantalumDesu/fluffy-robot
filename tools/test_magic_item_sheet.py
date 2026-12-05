import json
import unittest

from tools.composed_items import register_magic_loot
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.injury import resolve_sheet_damage
from tools.item_combat import command_weapon_property, fortification_check
from tools.item_custody import equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH


class MagicItemSheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.history = replay_level_history(cls.core, ['fighter'] * 6)

    def sheet(self, ledger, **kwargs):
        return derive_sheet(self.core, self.history, 'human', dict(str=14, dex=12, con=12, int=10, wis=10, cha=10),
                            inventory_state=ledger, actor_id='hero', weapon_proficiencies=['weapon:longsword'], **kwargs)

    def item(self, ledger, base, effects, *, property_choices=None, **assignment):
        ledger, key = register_magic_loot(self.core, ledger, dict(kind='carrier', actorId='hero'),
                                         owner_id='hero', base_item_id=base, effect_ids=effects,
                                         property_choices=property_choices)
        return equip_item(self.core, ledger, 'hero', key, **assignment), key

    def test_weapon_alignment_bane_burst_and_extra_full_attack(self):
        ledger, key = self.item(new_inventory(), 'weapon:longsword',
                                ['weapon-enhancement-1', 'weapon-holy', 'weapon-bane',
                                 'weapon-flaming-burst', 'weapon-speed'],
                                property_choices={'baneFoeId':'undead'}, hand='primary', held=True)
        unknown = self.sheet(ledger, alignment_id='LG')['attacks'][0]
        self.assertEqual(unknown['weaponDamageModifier'], 1)
        self.assertEqual(set(unknown['propertyReviewIds']), {'target-alignment-required', 'target-creature-type-required'})
        self.assertEqual([(r['dice'], r['timing']) for r in unknown['extraDamageDice']], [('1d10','confirmed-critical')])
        context = dict(targetAlignmentTags=['evil'], targetBaneFoeIds=['undead'])
        pre = self.sheet(ledger, alignment_id='LG', attack_context=context)
        self.assertEqual(pre['attacks'][0]['weaponDamageModifier'], 3)
        self.assertEqual(pre['attacks'][0]['damageBypassTags'], ['good','magic'])
        self.assertEqual(pre['fullAttackOptions']['speedWeaponChoices'][0]['attackBonus'], pre['attacks'][0]['attackBonus'])
        haste = self.core['effects']['spellEffectsBySpellId']['haste']
        hasted = self.sheet(ledger, alignment_id='LG', active_effects=[(effect, {}) for effect in haste])
        self.assertTrue(hasted['fullAttackOptions']['speedWeaponChoices'][0]['suppressedByHaste'])
        self.assertEqual(self.sheet(ledger, alignment_id='LE')['attacks'][0]['attackBonus'], unknown['attackBonus']-1)
        battle, _ = start_next_turn(new_encounter(['hero']))
        updated, spent = command_weapon_property(self.core, ledger, battle, 'hero', key, 'weapon-flaming-burst')
        self.assertEqual(spent['actions']['standard'], 0)
        post = self.sheet(updated, alignment_id='LG', attack_context=context)['attacks'][0]
        self.assertEqual([r['dice'] for r in post['extraDamageDice']], ['2d6','2d6','1d6','1d10'])
        self.assertTrue(all(not r['multiplyOnCritical'] for r in post['extraDamageDice']))

    def test_armor_and_shield_defenses_reach_damage_resolution(self):
        ledger, _ = self.item(new_inventory(), 'armor:chain-shirt',
                              ['armor-enhancement-1', 'armor-invulnerability', 'armor-fortification-light',
                               'armor-fire-resistance', 'armor-shadow'])
        ledger, _ = self.item(ledger, 'armor:shield-light-wooden',
                              ['armor-enhancement-1', 'armor-fire-resistance-improved'], hand='offhand')
        sheet = self.sheet(ledger, skill_ranks={'hide': 1})
        self.assertEqual(sheet['itemDefenses']['energyResistance'], {'fire':20})
        self.assertEqual(sheet['itemDefenses']['fortificationPercent'], 25)
        self.assertTrue(fortification_check(sheet, 25)['useNormalDamage'])
        self.assertFalse(fortification_check(sheet, 26)['useNormalDamage'])
        self.assertEqual(sheet['damageReduction'][0]['bypassAnyOf'], [['magic']])
        hit = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), sheet, weapon=8, energy={'fire':22}, round_id=1)
        self.assertEqual(hit['weaponPrevented'], 5)
        self.assertEqual(hit['energyPrevented']['fire'], 20)
        again = resolve_sheet_damage(self.core, hit['state'], sheet, energy={'fire':22}, round_id=1)
        self.assertEqual(again['energyPrevented']['fire'], 20)

    def test_typed_named_abilities_register_as_ordinary_loot(self):
        ledger, key = register_magic_loot(self.core, new_inventory(), dict(kind='carrier', actorId='hero'),
                                         owner_id='hero', base_item_id='weapon:longsword',
                                         effect_ids=['weapon-enhancement-1','weapon-defending'])
        view = self.sheet(ledger)['inventory']['magicItemsByInstanceId'][key]
        # Defending is typed now: no manual-property confirmation is needed, and
        # its structured payload rides the composed definition.
        self.assertEqual(view['manualPropertyIds'], [])
        self.assertIn('defending', self.core['inventory']['magicItemCreation']['effectsById']
                      ['weapon-defending']['description'].lower())
        self.assertFalse(self.sheet(ledger)['fullAttackOptions']['maxNonStackingExtraAttacks'])

    def test_item_enhancement_spell_never_exceeds_the_composed_bonus(self):
        spells = self.core['effects']['spellEffectsBySpellId']
        ledger, key = register_magic_loot(self.core, new_inventory(), dict(kind='carrier', actorId='hero'),
                                          owner_id='hero', base_item_id='weapon:longsword',
                                          effect_ids=['weapon-enhancement-2'])
        ledger = equip_item(self.core, ledger, 'hero', key, hand='primary', held=True)

        def spell_effects(casts):
            return [(effect, {'casterLevel': level, 'itemInstanceId': key})
                    for spell_id, level in casts for effect in spells[spell_id]]

        base = self.sheet(ledger, alignment_id='LN')['attacks'][0]['attackBonus']
        # A +1 spell grant cannot push a composed +2 weapon past +2.
        weaker = self.sheet(ledger, alignment_id='LN',
                            active_effects=spell_effects([('magic-weapon', 6)]))['attacks'][0]
        self.assertEqual(weaker['attackBonus'], base)
        self.assertIn('magic', weaker['damageBypassTags'])
        stronger = self.sheet(ledger, alignment_id='LN',
                              active_effects=spell_effects([('magic-weapon-greater', 9)]))['attacks'][0]
        self.assertEqual(stronger['attackBonus'], base + 1)
