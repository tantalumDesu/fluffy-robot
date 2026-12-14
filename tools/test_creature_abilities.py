"""Creature special-ability mechanics bridges and derivations (ABILITIES-AUDIT.md).

Every creature special ability carries its canon text beside typed payloads
(`breathWeapon`, `spellLikeAbilities`, `spellsKnown`, `fastHealing`); these
tests re-derive what the corpus proves and bridge the rest. The breath-weapon
save DC re-derives as 10 + 1/2 Hit Dice + Con modifier (+ any documented racial
term the ability's own basis sentence states), and a spell DC formula base
("N + spell level") re-derives as 10 + the modifier of the caster ability its
entry names (paladin/cleric/druid/ranger cast on Wisdom, sorcerer/bard on
Charisma, wizard/psion on Intelligence) — where no basis resolves the check
skips rather than guesses. The Ex/Sp/Su property matrix is pinned against the
corpus's Special Abilities table. Ability kinds, spell-like names, DCs, caster
levels, and spells-known lists are bridged to each entry's own text. The pin
tables are exact dicts, so a changed figure or a new transcription fails until
the pins move deliberately.
"""
import re
import unittest

from tools.core_cache import load_core

CORE = load_core()
MONSTERS = CORE['companions']['monstersById']
MATRIX = CORE['effects']['specialAbilityTypes']

# Published figures that deviate from the Constitution-based formula; the corpus
# prints them and no in-corpus contradiction proves a slip (ABILITIES-AUDIT.md).
BREATH_DC_EXCEPTIONS = {
    'sample-half-dragon': 14,
    'nessian-warhound': 13,
}

# Table: Special Ability Types (SPECIAL ABILITIES.txt), pinned as
# {label: (Extraordinary, Spell-Like, Supernatural)}.
SPECIAL_ABILITY_TYPE_PINS = {
    'Dispel': (False, True, False),
    'Spell resistance': (False, True, False),
    'Antimagic field': (False, True, True),
    'Attack of opportunity': (False, True, False),
}

BASIS_SCORE = {'Charisma': 'cha', 'Intelligence': 'int', 'Wisdom': 'wis',
               'Constitution': 'con'}
CLASS_TO_BASIS = {
    'paladin': 'Wisdom', 'ranger': 'Wisdom', 'cleric': 'Wisdom', 'druid': 'Wisdom',
    'wizard': 'Intelligence', 'sorcerer': 'Charisma', 'bard': 'Charisma',
    'psion': 'Intelligence',
}
HYDRA_HEADS = {'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
               'eleven': 11, 'twelve': 12}


def ability_mod(score):
    return (score - 10) // 2 if isinstance(score, int) else None


def class_basis(text):
    match = re.search(r'Typical (\w+) (?:Spells Prepared|Spells Known)', text)
    if match and match.group(1).lower() in CLASS_TO_BASIS:
        return CLASS_TO_BASIS[match.group(1).lower()]
    match = re.search(r'casts (?:divine )?spells as (?:a|an) \S+ (\w+)', text)
    if match and match.group(1).lower() in CLASS_TO_BASIS:
        return CLASS_TO_BASIS[match.group(1).lower()]
    return None


def stated_basis(text):
    match = re.search(r'(Charisma|Intelligence|Wisdom|Constitution)-based', text)
    return match.group(1) if match else None


class CreatureAbilityMechanicsTest(unittest.TestCase):
    """Re-derive the typed ability payloads; pin the deviating published figures."""

    def test_kind_matches_the_text_marker(self):
        for cid, monster in MONSTERS.items():
            for ability in monster.get('specialAbilities') or []:
                marker = re.search(r'\((Ex|Sp|Su|Ex or Su)\)', ability.get('text') or '')
                self.assertEqual(ability.get('kind'), marker.group(1) if marker else None,
                                 f"{cid}:{ability.get('name')}")

    def test_breath_weapon_dc_matches_the_con_formula(self):
        deviations = {}
        for cid, monster in MONSTERS.items():
            for ability in monster.get('specialAbilities') or []:
                breath = ability.get('breathWeapon')
                if not breath or breath.get('dc') is None:
                    continue
                con_mod = ability_mod((monster.get('abilityScores') or {}).get('con'))
                hits = (monster.get('hitDice') or {}).get('count') or 0
                racial = re.search(r'includes a \+(\d+) racial',
                                   breath.get('saveDcBasisText') or '')
                expected = 10 + hits // 2 + (con_mod or 0) + (int(racial.group(1)) if racial else 0)
                if breath['dc'] != expected:
                    deviations[cid] = breath['dc']
        self.assertEqual(deviations, BREATH_DC_EXCEPTIONS)

    def test_fast_healing_matches_the_text_or_hydra_formula(self):
        for cid, monster in MONSTERS.items():
            family = ' '.join(f.get('text') or ''
                              for f in monster.get('familySpecialAbilities') or [])
            for ability in monster.get('specialAbilities') or []:
                healing = ability.get('fastHealing')
                if not healing:
                    continue
                amount = healing.get('amount')
                text = ability.get('text') or ''
                if 'original heads' in text:
                    heads = re.match(r'([a-z]+)-headed', cid)
                    self.assertEqual(amount, 10 + HYDRA_HEADS[heads.group(1)], cid)
                    continue
                haystack = f"{text} {monster.get('statBlockText') or ''} {family}"
                self.assertIn(str(amount), haystack, f"{cid}:fast healing {amount}")

    def test_spell_like_ability_details_appear_in_the_text(self):
        for cid, monster in MONSTERS.items():
            for ability in monster.get('specialAbilities') or []:
                payload = ability.get('spellLikeAbilities')
                if not payload:
                    continue
                text = ability.get('text') or ''
                low = text.lower()
                self.assertIn(payload.get('casterLevelText') or '', text, cid)
                self.assertIn(payload.get('cadenceText') or '', text, cid)
                if payload.get('casterLevel') is not None:
                    self.assertRegex(low, rf"caster level {payload['casterLevel']}(?:st|nd|rd|th)?\b",
                                     cid)
                for group in ('atWill', 'perDay', 'perHour', 'perWeek', 'untypedUses'):
                    for item in payload.get(group) or []:
                        if not isinstance(item, dict):
                            continue
                        name = item.get('name')
                        if name:
                            self.assertIn(name.lower(), low, f"{cid}:{name}")
                        if item.get('dc') is not None:
                            self.assertRegex(low, rf"dc\s*{item['dc']}\b", f"{cid}:{name}")
                        if item.get('casterLevel') is not None:
                            self.assertRegex(
                                low,
                                rf"caster level {item['casterLevel']}(?:st|nd|rd|th)?\b",
                                f"{cid}:{name}")

    def test_spells_known_bridges_to_the_text(self):
        for cid, monster in MONSTERS.items():
            for ability in monster.get('specialAbilities') or []:
                known = ability.get('spellsKnown')
                if not known:
                    continue
                text = ability.get('text') or ''
                for field in ('slotsText', 'saveDcText'):
                    if known.get(field):
                        self.assertIn(known[field], text, f"{cid}:{field}")
                for level, spells in (known.get('levels') or {}).items():
                    for spell in spells or []:
                        self.assertIn(spell.get('name') or '', text,
                                      f"{cid}:{level}:{spell.get('name')}")

    def test_spell_dc_formula_base_matches_the_caster_ability(self):
        for cid, monster in MONSTERS.items():
            abilities = monster.get('specialAbilities') or []
            cast_pool = ' '.join(a.get('text') or '' for a in abilities
                                 if a.get('spellLikeAbilities') or a.get('spellsKnown'))
            scores = monster.get('abilityScores') or {}
            checks = []
            for ability in abilities:
                known = ability.get('spellsKnown') or {}
                match = re.match(r'(\d+) \+ spell level', known.get('saveDcText') or '')
                if match:
                    checks.append((known['saveDcText'], ability.get('text') or '', match))
            for family in monster.get('familySpecialAbilities') or []:
                match = re.search(r'save DC (\d+) \+ spell level', family.get('text') or '')
                if match:
                    checks.append((f"family:{match.group(1)}", cast_pool, match))
            for label, scope, match in checks:
                basis = class_basis(scope) or stated_basis(scope) or stated_basis(cast_pool)
                if basis is None:
                    continue
                score = scores.get(BASIS_SCORE[basis])
                if score is None:
                    continue
                self.assertEqual(int(match.group(1)), 10 + ability_mod(score),
                                 f"{cid}:{label} ({basis} {score})")

    def test_mechanics_coverage_names_exact_typed_fields(self):
        for cid, monster in MONSTERS.items():
            for index, ability in enumerate(monster.get('specialAbilities') or []):
                coverage = ability.get('mechanicsCoverage') or {}
                typed = set(coverage.get('typedFields') or [])
                actual = {key for key, value in ability.items()
                          if key not in ('name', 'kind', 'text', 'mechanicsCoverage')
                          and value is not None}
                self.assertEqual(typed, actual, f"{cid}:{index}")

    def test_special_ability_type_matrix_matches_the_pins(self):
        found = {}
        for row in MATRIX.get('rows') or []:
            values = row.get('values') or {}
            found[row.get('label')] = (values.get('Ex'), values.get('Sp'), values.get('Su'))
        self.assertEqual(found, SPECIAL_ABILITY_TYPE_PINS)


if __name__ == '__main__':
    unittest.main()
