"""Player-race and creature-template bridges to their canon text (BESTIARY-AUDIT.md).

Race trait mechanics are typed beside each trait's own quoted text; every number
they carry must appear in that text (dash, comma, and word-number folded) or sit
in the pinned coefficient table below (the `perClassLevel` term of a
"class levels" spell-resistance phrase is a coefficient the prose spells out
impliedly). Creature-template `stats.parsed` values likewise must appear in the
template's own `stats.raw` lines. Race inheritance composes rather than copies:
`effective` merges the race's own adjustments with its parent's. The coverage
checks are exact dicts, so a new or edited number fails until the pins move.
"""
import re
import unittest

from tools.core_cache import load_core

CORE = load_core()
RACES = CORE['progression']['races']
TEMPLATES = CORE['companions']['templateCatalogue']['templatesById']

WORD_NUMBERS = {
    'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6',
    'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'twice': '2', 'double': '2',
}

# `perClassLevel` is the coefficient of the prose phrase "class levels"; the
# phrase spells the coefficient out impliedly ("13 + class levels" = +1/level),
# and a constant spell resistance carries 0 (ogre mage: "spell resistance 19").
RACE_TEXT_COEFFICIENT_PINS = {
    'azer-trait-10:[1].perClassLevel': 1,
    'githyanki-trait-07:[0].perClassLevel': 1,
    'githzerai-trait-08:[0].perClassLevel': 1,
    'mind-flayer-trait-10:[0].perClassLevel': 1,
    'ogre-mage-trait-11:[0].perClassLevel': 0,
    'pixie-trait-09:[0].perClassLevel': 1,
    'rakshasa-trait-12:[0].perClassLevel': 1,
    'yuan-ti-pureblood-trait-10:[0].perClassLevel': 1,
}


def fold(text):
    text = (text.replace('\u2013', '-').replace('\u2014', '-').replace('\u2212', '-')
            .replace(',', ''))
    for word, number in WORD_NUMBERS.items():
        text = re.sub(rf'\b{word}\b', number, text)
    return text


def leaves(node, path=''):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from leaves(value, f'{path}.{key}' if path else key)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from leaves(value, f'{path}[{index}]')
    else:
        yield path, node


class RaceTraitMechanicsBridgeTest(unittest.TestCase):
    """Race trait numbers must appear in the trait's own text or the pin table."""

    def test_trait_mechanics_numbers_appear_in_the_trait_text(self):
        deviations = {}
        for race in RACES:
            for trait in race.get('traits') or []:
                text = fold(trait.get('text') or '')
                for path, value in leaves(trait.get('mechanics') or []):
                    if not isinstance(value, int) or isinstance(value, bool):
                        continue
                    number = abs(value)
                    if re.search(rf'(?<![\d.])-?{number}(?!(?:\d|\.\d))', text):
                        continue
                    key = f"{trait.get('id')}:{path}"
                    deviations[key] = value
        self.assertEqual(deviations, RACE_TEXT_COEFFICIENT_PINS)

    def test_trait_mechanics_stat_ids_appear_in_the_trait_text(self):
        for race in RACES:
            for trait in race.get('traits') or []:
                text = (trait.get('text') or '').lower()
                for path, value in leaves(trait.get('mechanics') or []):
                    if not path.endswith('statId') or not isinstance(value, str):
                        continue
                    noun = value.split(':', 1)[-1].replace('-', ' ')
                    self.assertTrue(noun in text or noun.replace(' ', '-') in text,
                                    f"{trait.get('id')}:{path} = {value}")

    def test_own_equals_effective_without_inheritance(self):
        for race in RACES:
            if race.get('inherits'):
                continue
            own = race.get('own') or {}
            effective = race.get('effective') or {}
            for key in ('abilityAdjustments', 'abilityFloors', 'speed', 'creatureType'):
                self.assertEqual(own.get(key), effective.get(key), f"{race['id']}:{key}")

    def test_inherited_races_compose_effectively(self):
        by_name = {r['name'].casefold(): r for r in RACES}
        for race in RACES:
            parent_name = race.get('inherits')
            if not parent_name:
                continue
            parent = by_name[parent_name.casefold()]
            own = race.get('own') or {}
            effective = race.get('effective') or {}
            merged = {}
            for source in ((parent.get('effective') or {}).get('abilityAdjustments') or [],
                           own.get('abilityAdjustments') or []):
                for adjustment in source:
                    key = (adjustment['ability'], adjustment['abbr'])
                    merged[key] = merged.get(key, 0) + adjustment['amount']
            expected = sorted(
                ({'ability': ability, 'abbr': abbr, 'amount': amount}
                 for (ability, abbr), amount in merged.items()),
                key=lambda a: (a['abbr'], a['amount']))
            found = sorted(effective.get('abilityAdjustments') or [],
                           key=lambda a: (a['abbr'], a['amount']))
            self.assertEqual(found, expected, race['id'])
            own_speed = (own.get('speed') or {}).get('landFeet')
            parent_speed = (parent.get('effective') or {}).get('speed')
            if own_speed is None:
                self.assertEqual(effective.get('speed'), parent_speed, race['id'])
            else:
                self.assertEqual(effective.get('speed'), own.get('speed'), race['id'])


class TemplateStatsBridgeTest(unittest.TestCase):
    """Template parsed numbers must appear in the template's own raw stats."""

    def test_parsed_numbers_appear_in_the_raw_stats(self):
        for template_id, template in TEMPLATES.items():
            stats = template.get('stats') or {}
            raw = fold(stats.get('raw') or '')
            for path, value in leaves(stats.get('parsed') or {}):
                if not isinstance(value, int) or isinstance(value, bool):
                    continue
                number = abs(value)
                self.assertRegex(
                    raw, rf'(?<![\d.])-?{number}(?!(?:\d|\.\d))',
                    f'{template_id}:{path} = {value}')


if __name__ == '__main__':
    unittest.main()
