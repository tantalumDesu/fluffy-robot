import json
import unittest

from tools.effect_state import (active_effects, active_spells, apply_spell, blocks_effect, constitution_hp_delta,
                                consume_temporary_hp, full_attack_extra_attacks, movement_speed, opportunity_attack_limit)
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import modifier_total


class EffectStateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.spells = cls.core['effects']['spellEffectsBySpellId']
        cls.feats = cls.core['effects']['featEffectsByFeatId']

    def test_equipment_and_creature_updates(self):
        inventory = self.core['inventory']
        items = inventory['itemsById']
        self.assertEqual(inventory['fallbackWeaponId'], 'weapon:unarmed-strike')
        for item in items.values():
            profile = item.get('attackProfile')
            if profile:
                self.assertEqual(item['weightLb'], 0)
                self.assertFalse(profile['carriedSeparately'])
                self.assertTrue(all(id_ in items for id_ in profile.get('hostItemIds', [])))
                if profile.get('requiredAdditionId'):
                    self.assertEqual(items[profile['requiredAdditionId']]['weightLb'], 0)
        creatures = self.core['companions']['creaturesById']
        self.assertEqual(creatures['ape']['sizeId'], 'large')
        self.assertEqual(creatures['bear-black']['sizeId'], 'medium')

    def test_expiry_and_dispel(self):
        active = apply_spell([], self.spells, 'bless', 1, 12, lambda sides: sides)
        self.assertEqual(modifier_total('attack', active_effects(active, self.spells, 21)), 1)
        self.assertEqual(active_spells(active, 22), [])
        self.assertEqual(apply_spell(active, self.spells, 'bane', 1, 13, lambda sides: sides,
                                     opposed_spell_ids=['bless']), [])
        with self.assertRaises(ValueError):
            apply_spell(active, self.spells, 'bless', 1, 13, lambda sides: sides)

    def test_temporary_hp_and_constitution(self):
        cast, = apply_spell([], self.spells, 'false-life', 12, 0, lambda sides: 5)
        effect, = self.spells['false-life']
        self.assertEqual(cast['temporaryHp'][effect['id']], 15)
        self.assertEqual(consume_temporary_hp(cast, [effect], effect['id'], 17), (None, 2))
        self.assertEqual(cast['temporaryHp'][effect['id']], 15)
        self.assertEqual(constitution_hp_delta(11, 15, 6), 12)
        self.assertEqual(constitution_hp_delta(15, 11, 6), -12)

    def test_new_feat_and_spell_context(self):
        point_blank = [(e, {}) for e in self.feats['point-blank-shot']]
        self.assertEqual(modifier_total('attack', point_blank, {'attackKind': 'ranged', 'distanceFt': 30}), 1)
        self.assertEqual(modifier_total('attack', point_blank, {'attackKind': 'ranged', 'distanceFt': 31}), 0)
        defense = [(e, {}) for e in self.feats['two-weapon-defense']]
        self.assertEqual(modifier_total('ac', defense, {'qualifiesForTwoWeaponDefense': True, 'defensiveStance': True}), 2)
        reflexes = [(e, {}) for e in self.feats['combat-reflexes']]
        self.assertEqual(opportunity_attack_limit(3, False, reflexes), 4)
        # 2026-12-15 DM ruling (live-copy intake of the feat text, FEATS.txt:
        # "With this feat, you may also make attacks of opportunity while
        # flat-footed"): Combat Reflexes is the printed flat-footed exception;
        # without the feat a flat-footed character's allowance is 0.
        self.assertEqual(opportunity_attack_limit(3, True, reflexes), 4)
        self.assertEqual(opportunity_attack_limit(3, True, []), 0)
        haste = [(e, {}) for e in self.spells['haste']]
        self.assertEqual(movement_speed(20, haste * 2), 40)
        self.assertEqual(movement_speed(40, haste, other_enhancement=10), 70)
        self.assertEqual(movement_speed(0, haste), 0)

        self.assertEqual(full_attack_extra_attacks(haste * 2, full_attack=True, held_weapon=True,
                                                  other_noncumulative=1), 1)
        self.assertEqual(full_attack_extra_attacks(haste, full_attack=False, held_weapon=True), 0)
        shield = [(effect, {}) for effect in self.spells['shield']]
        self.assertTrue(blocks_effect(shield, spell_id='magic-missile'))
        self.assertFalse(blocks_effect(shield, spell_id='fireball'))

    def test_divine_power_buff_and_temp_hp(self):
        inst = apply_spell([], self.spells, 'divine-power', 10, 0, lambda sides: 1)
        effects = active_effects(inst, self.spells, 0)
        self.assertEqual(modifier_total('ability:str', effects), 6)
        effect = next(e for e in self.spells['divine-power'] if e['operation'] == 'temporary-hp')
        # Temp HP scales with caster level, uncapped per SPELLBOOK.txt (1/CL).
        self.assertEqual(inst[0]['temporaryHp'][effect['id']], 10)
        inst25 = apply_spell([], self.spells, 'divine-power', 25, 0, lambda sides: 1)
        self.assertEqual(inst25[0]['temporaryHp'][effect['id']], 25)

    def test_land_speed_enhancement_buffs(self):
        exp = apply_spell([], self.spells, 'expeditious-retreat', 1, 0, lambda sides: 1)
        self.assertEqual(modifier_total('speed:land', active_effects(exp, self.spells, 0)), 30)
        long = apply_spell([], self.spells, 'longstrider', 1, 0, lambda sides: 1)
        self.assertEqual(modifier_total('speed:land', active_effects(long, self.spells, 0)), 10)

    def test_jump_cl_steps(self):
        for cl, expected in ((1, 10), (4, 10), (5, 20), (9, 30)):
            with self.subTest(caster_level=cl):
                inst = apply_spell([], self.spells, 'jump', cl, 0, lambda sides: 1)
                self.assertEqual(modifier_total('skill:jump', active_effects(inst, self.spells, 0)), expected)

    def test_prayer_allegiance_split(self):
        ally = [(e, {}) for e in self.spells['prayer'] if e.get('requires', {}).get('allegiance') == 'ally']
        enemy = [(e, {}) for e in self.spells['prayer'] if e.get('requires', {}).get('allegiance') == 'enemy']
        self.assertEqual(modifier_total('attack', ally, {'allegiance': 'ally'}), 1)
        self.assertEqual(modifier_total('attack', ally, {'allegiance': 'enemy'}), 0)
        self.assertEqual(modifier_total('attack', enemy, {'allegiance': 'enemy'}), -1)
        self.assertEqual(modifier_total('attack', enemy, {'allegiance': 'ally'}), 0)
        self.assertEqual(modifier_total('save', ally, {'allegiance': 'ally'}), 1)

    def test_rage_concentration_buff(self):
        inst = apply_spell([], self.spells, 'rage', 5, 0, lambda sides: 1)
        effects = active_effects(inst, self.spells, 0)
        self.assertEqual(modifier_total('ability:str', effects), 2)
        self.assertEqual(modifier_total('ability:con', effects), 2)
        self.assertEqual(modifier_total('save:will', effects), 1)
        self.assertEqual(modifier_total('ac', effects), -2)

    def test_item_targeting_spell_records_and_requires_instance(self):
        inst = apply_spell([], self.spells, 'magic-weapon', 4, 0, lambda sides: 1, item_instance_id='blade')
        self.assertEqual(inst[0]['itemInstanceId'], 'blade')
        effects = active_effects(inst, self.spells, 0)
        self.assertEqual({params['itemInstanceId'] for _, params in effects}, {'blade'})
        with self.assertRaisesRegex(ValueError, 'equipment instance'):
            apply_spell([], self.spells, 'magic-weapon', 4, 0, lambda sides: 1)
        with self.assertRaisesRegex(ValueError, 'equipment instance'):
            apply_spell([], self.spells, 'magic-vestment', 4, 0, lambda sides: 1)
        # Item-targeting spells without an instance must resolve to nothing, never leak.
        untargeted = [(effect, {'casterLevel': 4, 'itemInstanceId': None})
                      for effect in self.spells['magic-weapon']]
        self.assertEqual(modifier_total('attack', untargeted), 0)

    def test_selection_spells_persist_choices_and_counters(self):
        inst = apply_spell([], self.spells, 'resist-energy', 7, 0, lambda sides: 1, choices={'energyType': 'fire'})
        self.assertEqual(inst[0]['choices'], {'energyType': 'fire'})
        effects = active_effects(inst, self.spells, 0)
        self.assertEqual(effects[0][1]['energyType'], 'fire')
        # Good hope counters and dispels crushing despair (both directions in canon);
        # an opposed cast dispels the countered instance without applying itself.
        despair = apply_spell([], self.spells, 'crushing-despair', 6, 0, lambda sides: 1)
        cleared = apply_spell(despair, self.spells, 'good-hope', 6, 0, lambda sides: 1,
                              opposed_spell_ids=['crushing-despair'])
        self.assertEqual(cleared, [])
        despair_again = apply_spell([], self.spells, 'crushing-despair', 6, 0, lambda sides: 1,
                                    opposed_spell_ids=['good-hope'])
        self.assertEqual([entry['spellId'] for entry in despair_again], ['crushing-despair'])
        with self.assertRaises(ValueError):
            apply_spell(despair, self.spells, 'good-hope', 6, 0, lambda sides: 1,
                        opposed_spell_ids=['bane'])
