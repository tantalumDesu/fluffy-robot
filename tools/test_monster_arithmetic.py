"""Monster stat-line arithmetic re-derivations (BESTIARY-AUDIT.md).

Every bestiary stat block is re-derived from the derived combat arithmetic: the
initiative line from Dexterity (plus Improved Initiative), the grapple line from
base attack + Strength + size, the armor-class total from its component list, the
touch line from the corpus's own touch rule (COMBAT STATISTICS.txt: "your AC
doesn't include any armor bonus, shield bonus, or natural armor bonus"), the
flat-footed line by dropping the Dexterity bonus and dodge, and the hit points
from the hit-dice average. Published figures that deviate from the arithmetic are
pinned verbatim below with their citations in BESTIARY-AUDIT.md — the corpus
preserves what the source prints — and each test asserts the exact deviation set,
so a changed typed figure, a fixed source figure, or a new transcription fails
until the pins are updated deliberately.
"""
import math
import re
import unittest
from fractions import Fraction

from tools.core_cache import load_core

CORE = load_core()
MONSTERS = CORE['companions']['monstersById']

SIZE_GRAPPLE = {
    'fine': -16, 'diminutive': -12, 'tiny': -8, 'small': -4, 'medium': 0,
    'large': 4, 'huge': 8, 'gargantuan': 12, 'colossal': 16,
}

# Deviating published figures, pinned verbatim (see BESTIARY-AUDIT.md).
INITIATIVE_EXCEPTIONS = {
    'mohrg': 9,
}
GRAPPLE_EXCEPTIONS = {
    'barbed-devil-hamatula': 22,
    'black-pudding': 18,
    'choker': 5,
    'iron-golem': 28,
    'nightcrawler': 45,
    'nightwalker': 34,
    'nightwing': 28,
    'werewolf-lord-hybrid-form': 27,
}
TOUCH_EXCEPTIONS = {
    'bat-swarm': 14,
    'ghast': 12,
    'vargouille': 11,
}
FLAT_EXCEPTIONS = {
    'bat-swarm': 12,
    'elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer': 32,
    'girallon': 15,
    'grig': 16,
    'mimic': 15,
    'mohrg': 14,
    'spectre': 13,
    'titan': 38,
    'truly-horrid-umber-hulk': 24,
}
HP_EXCEPTIONS = {
    'celestial-charger-7th-level-cleric': 155,
    'elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer': 90,
    'frost-giant-jarl-8th-level-blackguard': 231,
    'gorgon': 85,
    'harpy-archer-7th-level-fighter': 103,
    'rat-swarm': 13,
    'sample-half-celestial': 90,
    'sample-half-dragon': 43,
    'sample-half-fiend': 49,
    'troll-hunter-6th-level-ranger': 130,
}

ARMOR_WORDS = (
    'armor', 'mail', 'plate', 'chain', 'hide', 'leather', 'banded', 'studded',
    'breastplate', 'bracers', 'padded', 'robe', 'chainmail', 'mithral', 'barding',
)
SHIELD_WORDS = ('shield', 'buckler')


def ability_mod(score):
    return (score - 10) // 2


def fold(text):
    return (text.replace('\u2013', '-').replace('\u2014', '-').replace('\u2212', '-'))


def component_value(part):
    numbers = re.findall(r'[+-]?\d+', fold(part))
    return int(numbers[0]) if numbers else None


class MonsterArithmeticTest(unittest.TestCase):
    """Re-derive each stat line; pin the deviating published figures exactly."""

    def monsters(self):
        return MONSTERS

    @staticmethod
    def feats_of(monster):
        return [f['name'] for f in (monster.get('feats') or []) if isinstance(f, dict)]

    def test_initiative_matches_dexterity_modifier(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            dex = monster.get('abilityScores', {}).get('dex')
            init = monster.get('initiative')
            if not isinstance(init, int) or not isinstance(dex, int):
                continue
            expected = ability_mod(dex)
            if any('Improved Initiative' in f for f in self.feats_of(monster)):
                expected += 4
            if init != expected:
                deviations[cid] = init
        self.assertEqual(deviations, INITIATIVE_EXCEPTIONS)

    def test_grapple_matches_base_attack_strength_and_size(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            bab = monster.get('baseAttackBonus')
            grapple = monster.get('grappleBonus')
            strength = monster.get('abilityScores', {}).get('str')
            size = monster.get('sizeId')
            if not all(isinstance(x, int) for x in (bab, grapple, strength)):
                continue
            if size not in SIZE_GRAPPLE:
                continue
            expected = bab + ability_mod(strength) + SIZE_GRAPPLE[size]
            if grapple != expected:
                deviations[cid] = grapple
        self.assertEqual(deviations, GRAPPLE_EXCEPTIONS)

    def test_armor_class_components_sum_to_total(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            ac = monster.get('armorClass') or {}
            comps = ac.get('components')
            total = ac.get('total')
            if comps is None or not isinstance(total, int):
                continue
            summed = 10
            for part in comps.split(','):
                value = component_value(part)
                if value is None:
                    self.fail(f'{cid}: unparsed armor component {part!r}')
                summed += value
            if summed != total:
                deviations[cid] = total
        self.assertEqual(deviations, {})

    def test_touch_ac_omits_armor_shield_and_natural(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            ac = monster.get('armorClass') or {}
            comps = ac.get('components')
            total = ac.get('total')
            touch = ac.get('touchAc')
            if comps is None or not isinstance(total, int) or not isinstance(touch, int):
                continue
            excluded = 0
            for part in comps.split(','):
                value = component_value(part)
                if value is None:
                    continue
                label = fold(part).lower()
                if (any(word in label for word in ARMOR_WORDS)
                        or any(word in label for word in SHIELD_WORDS)
                        or 'natural' in label):
                    excluded += value
            if total - excluded != touch:
                deviations[cid] = touch
        self.assertEqual(deviations, TOUCH_EXCEPTIONS)

    def test_flat_footed_ac_drops_dexterity_and_dodge(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            ac = monster.get('armorClass') or {}
            comps = ac.get('components')
            total = ac.get('total')
            flat = ac.get('flatFootedAc')
            dex = monster.get('abilityScores', {}).get('dex')
            if comps is None or not isinstance(total, int) or not isinstance(flat, int):
                continue
            dodge = 0
            for part in comps.split(','):
                value = component_value(part)
                if value is not None and 'dodge' in fold(part).lower():
                    dodge += value
            expected = total - max(ability_mod(dex) if isinstance(dex, int) else 0, 0) - dodge
            if flat != expected:
                deviations[cid] = flat
        self.assertEqual(deviations, FLAT_EXCEPTIONS)

    def test_hit_points_match_the_printed_parenthetical(self):
        for cid, monster in self.monsters().items():
            text = monster.get('hitDiceText') or ''
            claimed = re.search(r'\((\d+)(?:\s*hp)?\)', fold(text))
            if not claimed:
                continue
            hit_points = monster.get('hitPoints')
            dice_hit_points = (monster.get('hitDice') or {}).get('hitPoints')
            self.assertEqual(hit_points, int(claimed.group(1)), cid)
            self.assertEqual(dice_hit_points, int(claimed.group(1)), cid)

    def test_hit_points_match_the_hit_dice_average(self):
        deviations = {}
        for cid, monster in self.monsters().items():
            text = fold((monster.get('hitDiceText') or '')).replace('\u00bd', '1/2')
            claimed = re.search(r'\((\d+)(?:\s*hp)?\)', text)
            if not claimed:
                continue
            body = re.sub(r'\(\d+(?:\s*hp)?\)', '', text)
            average = Fraction(0)
            for group in re.finditer(r'(\d+)(?:/(\d+))?\s*d(\d+)', body):
                count = Fraction(int(group.group(1)), int(group.group(2) or 1))
                average += count * (int(group.group(3)) + 1) / 2
            leftovers = re.sub(r'(\d+)(?:/(\d+))?\s*d(\d+)', '', body)
            for number in re.findall(r'[+-]?\d+', leftovers):
                average += int(number)
            value = int(claimed.group(1))
            if value not in (math.floor(average), math.ceil(average)):
                deviations[cid] = value
        self.assertEqual(deviations, HP_EXCEPTIONS)


if __name__ == '__main__':
    unittest.main()
