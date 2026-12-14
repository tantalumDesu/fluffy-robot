"""Class-ability progression arithmetic (ABILITIES-AUDIT.md).

Every class table row is re-derived from the class's own rate vocabulary —
base attack from `rates.bab` (full = level, three-quarter = 3/4 level, half =
1/2 level) and the saves from `rates.{fort,ref,will}` (good = 2 + level/2,
poor = level/3) — the attack lists from the base attack bonus (base and NPC
classes print their iteratives "+6/+1"; prestige and epic tables print a single
bonus "+6", and the typed list mirrors the printed form), and the `special`
rows' ability references against each class's declared abilities. Ability
effect numbers must appear in the ability's own description (dash and
word-number folded) or sit in the pinned unrolled-progression table below:
the description states a formula ("every three levels thereafter") whose
per-tier values the typed effects unroll. The pin tables are exact dicts, so a
new or edited number fails until the pins move deliberately.
"""
import re
import unittest

from tools.core_cache import load_core

CORE = load_core()
CLASSES = CORE['progression']['classes']

BAB_RATES = {
    'full': lambda level: level,
    'three-quarter': lambda level: (level * 3) // 4,
    'half': lambda level: level // 2,
}
SAVE_RATES = {
    'good': lambda level: 2 + level // 2,
    'poor': lambda level: level // 3,
}

# Unrolled per-tier scalars the description states as a progression formula;
# pinned verbatim with each class ability id as the citation (ABILITIES-AUDIT.md).
UNROLLED_PROGRESSION_PINS = {
    'barbarian:rage:14.amount': 5,
    'barbarian:trap-sense:3.amount': 2,
    'barbarian:trap-sense:5.amount': 4,
    'barbarian:trap-sense:6.amount': 5,
    'barbarian:damage-reduction:1.amount': 2,
    'barbarian:damage-reduction:3.amount': 4,
    'barbarian:damage-reduction:4.amount': 5,
    'bard:fascinate:4.amount': 2,
    'bard:fascinate:7.amount': 5,
    'bard:fascinate:8.amount': 6,
    'bard:fascinate:9.amount': 7,
    'bard:inspire-heroics:3.amount': 2,
    'druid:wild-shape:4.amount': 4,
    'epic-barbarian:barbarian-rage:0.amount': 7,
    'epic-barbarian:barbarian-rage:1.amount': 8,
    'epic-barbarian:trap-sense:1.amount': 7,
    'epic-barbarian:trap-sense:2.amount': 8,
    'epic-barbarian:trap-sense:3.amount': 9,
    'epic-barbarian:trap-sense:4.amount': 10,
    'epic-bard:inspire-courage:1.amount': 5,
    'epic-druid:wild-shape:1.amount': 7,
    'epic-druid:wild-shape:2.amount': 8,
    'epic-druid:wild-shape:3.amount': 9,
    'epic-paladin:smite-evil:1.amount': 6,
    'epic-rogue:trap-sense:1.amount': 7,
    'epic-rogue:trap-sense:2.amount': 8,
    'epic-rogue:trap-sense:3.amount': 9,
    'epic-rogue:trap-sense:4.amount': 10,
    'monk:ac-bonus:2.amount': 0,
    'monk:ac-bonus:3.amount': 0,
    'monk:ac-bonus:4.amount': 0,
    'monk:ac-bonus:5.amount': 0,
    'monk:fast-movement:0.amount': 10,
    'monk:fast-movement:1.amount': 20,
    'monk:fast-movement:2.amount': 30,
    'monk:fast-movement:3.amount': 40,
    'monk:fast-movement:4.amount': 50,
    'monk:fast-movement:5.amount': 60,
    'paladin:smite-evil:5.amount': 2,
    'paladin:smite-evil:6.amount': 3,
    'paladin:smite-evil:7.amount': 4,
    'arcane-archer:seeker-arrow:0.amount': 1,
    'arcane-archer:phase-arrow:0.amount': 1,
    'assassin:save-bonus-against-poison:2.amount': 3,
    'assassin:save-bonus-against-poison:3.amount': 4,
    'assassin:save-bonus-against-poison:4.amount': 5,
    'blackguard:smite-good:4.amount': 3,
    'dragon-disciple:natural-armor-increase:1.amount': 2,
    'dragon-disciple:natural-armor-increase:2.amount': 3,
    'dragon-disciple:ability-boost:0.amount': 2,
    'dragon-disciple:ability-boost:1.amount': 2,
    'dragon-disciple:ability-boost:2.amount': 2,
    'dragon-disciple:ability-boost:3.amount': 2,
    'dragon-disciple:breath-weapon:4.amount': 1,
    'dwarven-defender:ac-bonus:3.amount': 2,
    'dwarven-defender:ac-bonus:4.amount': 2,
    'dwarven-defender:ac-bonus:5.amount': 2,
    'dwarven-defender:ac-bonus:6.amount': 3,
    'dwarven-defender:ac-bonus:7.amount': 3,
    'dwarven-defender:ac-bonus:8.amount': 3,
    'loremaster:spellcasting-advancement:0.amount': 1,
    'loremaster:true-lore:0.amount': 1,
    'shadowdancer:shadow-illusion:0.amount': 1,
    'shadowdancer:defensive-roll:1.amount': 1,
    'rogue:defensive-roll:1.amount': 1,
    'rogue:opportunist:0.amount': 1,
}

WORD_NUMBERS = {
    'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6',
    'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'twice': '2', 'double': '2',
}


def fold(text):
    text = (text.replace('\u2013', '-').replace('\u2014', '-').replace('\u2212', '-')
            .replace(',', ''))
    for word, number in WORD_NUMBERS.items():
        text = re.sub(rf'\b{word}\b', number, text)
    return text


class ClassProgressionArithmeticTest(unittest.TestCase):
    """Re-derive each class table; pin the unrolled progression scalars."""

    def test_save_and_attack_tables_rederive_from_rates(self):
        for klass in CLASSES:
            rates = klass.get('rates') or {}
            for row in klass.get('progression') or []:
                level = row['level']
                if 'bab' in rates and row.get('bab') is not None:
                    self.assertEqual(row['bab'], BAB_RATES[rates['bab']](level),
                                     f"{klass['id']}:L{level} bab")
                for field in ('fort', 'ref', 'will'):
                    if field in rates and row.get(field) is not None:
                        self.assertEqual(row[field], SAVE_RATES[rates[field]](level),
                                         f"{klass['id']}:L{level} {field}")

    def test_attack_lists_follow_the_printed_convention(self):
        for klass in CLASSES:
            multi = klass.get('type') in ('base', 'npc')
            for row in klass.get('progression') or []:
                bab = row.get('bab')
                attacks = row.get('attacks')
                if bab is None or attacks is None:
                    continue
                iteratives = [bab - 5 * i for i in range((bab + 4) // 5)
                              if bab - 5 * i > 0] or [0]
                expected = iteratives if multi else [bab]
                self.assertEqual(attacks, expected,
                                 f"{klass['id']}:L{row['level']} attacks")

    def test_special_rows_reference_declared_abilities(self):
        for klass in CLASSES:
            declared = {a['id'] for a in klass.get('abilities') or []}
            for row in klass.get('progression') or []:
                for special in row.get('special') or []:
                    ability = special.get('abilityId')
                    if ability:
                        self.assertIn(ability, declared,
                                      f"{klass['id']}:L{row['level']}")

    def test_gained_level_matches_the_progression_table(self):
        for klass in CLASSES:
            rows_by_ability = {}
            for row in klass.get('progression') or []:
                for special in row.get('special') or []:
                    rows_by_ability.setdefault(special.get('abilityId'),
                                               []).append(row['level'])
            for ability in klass.get('abilities') or []:
                gained = ability.get('gainedLevel')
                where = rows_by_ability.get(ability['id'])
                if gained is not None and where:
                    self.assertIn(gained, where, f"{klass['id']}:{ability['id']}")

    def test_ability_effect_numbers_appear_in_the_description(self):
        deviations = {}
        for klass in CLASSES:
            for ability in klass.get('abilities') or []:
                text = fold(ability.get('description') or '')
                for index, effect in enumerate(ability.get('effects') or []):
                    for field in ('amount', 'dice'):
                        value = effect.get(field)
                        if not isinstance(value, int) or isinstance(value, bool):
                            continue
                        number = abs(value)
                        if re.search(rf'(?<![\d.])-?{number}(?!(?:\d|\.\d))', text):
                            continue
                        deviations[f"{klass['id']}:{ability['id']}:{index}.{field}"] = value
        self.assertEqual(deviations, UNROLLED_PROGRESSION_PINS)


if __name__ == '__main__':
    unittest.main()
