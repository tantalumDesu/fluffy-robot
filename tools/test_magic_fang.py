import json
import unittest
from pathlib import Path

from tools.derived_stats import derive_sheet
from tools.effect_state import apply_spell
from tools.natural_weapons import attach_sheet_numbers
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


BITE = dict(kind='natural-weapon', naturalAttackId='bite', name='Bite', count=1, damageDice='1d6',
            damageText='1d6', damageTypes=['bludgeoning', 'piercing', 'slashing'],
            attackBonus=4, attackMode='melee')
SLAM = dict(kind='natural-weapon', naturalAttackId='slam', name='Slam', count=1, damageDice='1d8',
            damageText='1d8', damageTypes=['bludgeoning'], attackBonus=2, attackMode='melee')
HISTORY = dict(characterLevel=6, classLevels={'druid': 6},
               classBaseCombat=dict(bab=4, fort=4, ref=2, will=4))
SCORES = dict(str=15, dex=14, con=14, int=12, wis=16, cha=10)


class MagicFangCorpusTest(unittest.TestCase):
    def test_magic_fang_row_matches_its_prose(self):
        rows = CATALOG['magic-fang']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['operation'], 'natural-weapon-enhancement')
        self.assertEqual(row['amount'], 1)
        self.assertEqual(row['appliesTo'], 'single-attack')
        self.assertEqual(row['choiceFields'], ['naturalAttackId'])
        self.assertEqual(row['source']['heading'], 'Magic Fang')

    def test_greater_magic_fang_row_matches_its_prose(self):
        rows = CATALOG['magic-fang-greater']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['amount']['kind'], 'caster-level-steps')
        self.assertEqual((row['amount']['base'], row['amount']['every'], row['amount']['max']),
                         (1, 4, 5))
        self.assertEqual(row['allAttacksBonus'], 1)
        self.assertEqual(row['choiceFields'], ['mode', 'naturalAttackId'])

    def test_greater_scales_one_per_four_levels_to_five(self):
        from tools.sheet_effects import resolve_amount
        amount = CATALOG['magic-fang-greater'][0]['amount']
        for level, expected in ((1, 1), (3, 1), (4, 2), (7, 2), (8, 3), (12, 4), (16, 5), (20, 5)):
            self.assertEqual(resolve_amount(amount, {'casterLevel': level}), expected, level)


class CastChoiceTest(unittest.TestCase):
    def test_magic_fang_requires_a_named_attack(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'magic-fang', 4, 0, die)
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'magic-fang', 4, 0, die, choices={'naturalAttackId': '  '})
        instances = apply_spell([], CATALOG, 'magic-fang', 4, 0, die,
                                choices={'naturalAttackId': 'bite'})
        self.assertEqual(instances[0]['choices']['naturalAttackId'], 'bite')

    def test_greater_requires_the_mode(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'magic-fang-greater', 8, 0, die)
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'magic-fang-greater', 8, 0, die, choices={'mode': 'single'})
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'magic-fang-greater', 8, 0, die, choices={'mode': 'both'})
        single = apply_spell([], CATALOG, 'magic-fang-greater', 8, 0, die,
                             choices={'mode': 'single', 'naturalAttackId': 'bite'})
        self.assertEqual(single[0]['choices']['mode'], 'single')
        all_attacks = apply_spell([], CATALOG, 'magic-fang-greater', 8, 0, die,
                                  choices={'mode': 'all'})
        self.assertEqual(all_attacks[0]['choices']['mode'], 'all')


class AttachSheetNumbersTest(unittest.TestCase):
    def test_totals_appear_beside_the_source_numbers(self):
        attached = attach_sheet_numbers([BITE])
        self.assertEqual((attached[0]['attackBonus'], attached[0]['attackBonusTotal'],
                          attached[0]['damageBonus']), (4, 4, 0))

    def test_single_attack_grant_targets_one_attack(self):
        attached = attach_sheet_numbers([BITE, SLAM],
                                        [dict(appliesTo='single-attack', naturalAttackId='bite', amount=2)])
        self.assertEqual((attached[0]['attackBonusTotal'], attached[0]['damageBonus'],
                          attached[0]['enhancement']), (6, 2, 2))
        self.assertEqual((attached[1]['attackBonusTotal'], attached[1]['damageBonus']), (2, 0))

    def test_all_attacks_grant_reaches_every_attack(self):
        attached = attach_sheet_numbers([BITE, SLAM], [dict(appliesTo='all-attacks', amount=1)])
        self.assertEqual([(a['attackBonusTotal'], a['damageBonus']) for a in attached],
                         [(5, 1), (3, 1)])

    def test_enhancement_bonuses_never_stack(self):
        attached = attach_sheet_numbers(
            [BITE, SLAM],
            [dict(appliesTo='single-attack', naturalAttackId='bite', amount=3),
             dict(appliesTo='all-attacks', amount=1),
             dict(appliesTo='single-attack', naturalAttackId='bite', amount=2)])
        # Bite takes the highest applicable grant; slam keeps the all-attacks +1.
        self.assertEqual((attached[0]['enhancement'], attached[1]['enhancement']), (3, 1))


class SheetIntegrationTest(unittest.TestCase):
    def test_sheet_totals_without_enhancements(self):
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, natural_attacks=[BITE, SLAM])
        self.assertEqual([(w['naturalAttackId'], w['attackBonusTotal'], w['damageBonus'])
                          for w in sheet['naturalWeapons']], [('bite', 4, 0), ('slam', 2, 0)])

    def test_greater_magic_fang_single_attack_reaches_the_sheet(self):
        instance = apply_spell([], CATALOG, 'magic-fang-greater', 6, 0, die,
                               choices={'mode': 'single', 'naturalAttackId': 'bite'})[0]
        effects = [(effect, {'casterLevel': 6, **instance['choices']})
                   for effect in CATALOG['magic-fang-greater']]
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, natural_attacks=[BITE, SLAM],
                             active_effects=effects)
        by_id = {w['naturalAttackId']: w for w in sheet['naturalWeapons']}
        self.assertEqual(by_id['bite']['attackBonusTotal'], 6)
        self.assertEqual(by_id['bite']['damageBonus'], 2)
        self.assertEqual(by_id['slam']['attackBonusTotal'], 2)

    def test_all_attacks_mode_reaches_the_sheet(self):
        instance = apply_spell([], CATALOG, 'magic-fang-greater', 10, 0, die,
                               choices={'mode': 'all'})[0]
        effects = [(effect, {'casterLevel': 10, **instance['choices']})
                   for effect in CATALOG['magic-fang-greater']]
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, natural_attacks=[BITE, SLAM],
                             active_effects=effects)
        self.assertEqual([(w['naturalAttackId'], w['damageBonus']) for w in sheet['naturalWeapons']],
                         [('bite', 1), ('slam', 1)])

    def test_magic_fang_reaches_the_sheet(self):
        instance = apply_spell([], CATALOG, 'magic-fang', 4, 0, die,
                               choices={'naturalAttackId': 'bite'})[0]
        effects = [(effect, {'casterLevel': 4, **instance['choices']})
                   for effect in CATALOG['magic-fang']]
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, natural_attacks=[BITE, SLAM],
                             active_effects=effects)
        by_id = {w['naturalAttackId']: w for w in sheet['naturalWeapons']}
        self.assertEqual(by_id['bite']['damageBonus'], 1)
        self.assertEqual(by_id['slam']['damageBonus'], 0)


if __name__ == '__main__':
    unittest.main()
