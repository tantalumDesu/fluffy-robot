"""EPIC SPELL DESCRIPTIONS.txt: printed entries, arithmetic, and gates.

The composition pins hold every entry's printed Spellcraft DC against its
printed seeds-and-factors breakdown. Four printed breakdowns do not sum to
their printed DC; each is pinned with its composed value and the compensating
reading recorded in EPIC-SPELLS-AUDIT.md (print provenance, never silent —
the same stance as the 37th x CR 35 award). The development-tuple pins hold
the relationships the printed examples establish (gold = 9,000 x DC,
days = ceil(gold / 50,000), XP = gold / 25) with their own anomaly ledger.
"""
import math
import re
import unittest

from tools.core_cache import load_core
from tools.epic_spells import (compose_dc, development_gate, effective_dc,
                              DC_MARKER_RE, INTRO_DEVELOP, INTRO_SPELLCRAFT)
from tools.organize_core import lines as canon_lines

FILE = 'EPIC SPELL DESCRIPTIONS.txt'

# (composed, printed) for breakdowns that do not sum to their printed DC.
COMPOSITION_ANOMALIES = {
    'dragon-strike': (10, 50),
    'eidolon': (54, 79),
    'momento-mori': (85, 86),
    'origin-of-species-achaierai': (33, 38),
}
# Printed gold is 18,000 (two DC steps) above 9,000 x printed DC.
GOLD_ANOMALIES = {
    'create-living-vault': (540000, 522000),
    'epic-spell-reflection': (630000, 612000),
    'origin-of-species-achaierai': (360000, 342000),
    'raise-island': (360000, 342000),
}
XP_ANOMALIES = {
    'dreamscape': (10400, 10440),       # printed 10,400; gold/25 = 10,440
    'eclipse': (151200, 15120),         # printed "15,1200 XP"; gold/25 = 15,120
}
# Printed burn markers that break both the composition and the 1 DC per
# 100 XP rate; the compensating reading restores both.
BURN_ANOMALIES = {
    'dragon-strike': (-280, -240),      # -240 = 12 casters (11 + primary) x 2,000 XP / 100
    'eidolon': (-50, -25),              # -25 = 2,500 XP / 100
    'origin-of-species-achaierai': (-105, -100),   # -100 = 10,000 XP / 100
}
LIFE_HEAL_SPELLS = {
    'contingent-resurrection': ['life'],
    'living-lightning': ['life', 'energy'],
    'origin-of-species-achaierai': ['conjure', 'life', 'fortify'],
}
MULTIPLY_MARKERS = {
    'create-living-vault': 5, 'dragon-strike': 10, 'enslave': 5, 'epic-repulsion': 5,
    'epic-spell-reflection': 5, 'eternal-freedom': 5, 'living-lightning': 2,
    'origin-of-species-achaierai': 5, 'raise-island': 5, 'verdigris-tsunami': 5,
}


class EpicSpellCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.spells = {spell['id']: spell for spell in cls.core['magic']['epicSpells']}
        cls.by_id = cls.spells

    def test_every_printed_entry_is_typed_with_its_anchor(self):
        canon = canon_lines(FILE)
        self.assertEqual(len(self.spells), 46)
        self.assertEqual(len(set(self.spells)), 46)
        for spell in self.spells.values():
            self.assertEqual(canon[spell['source']['line'] - 1], spell['name'], spell['id'])
            self.assertEqual(spell['file'], FILE)
        self.assertEqual(sum(1 for s in self.spells.values() if s['ritual']), 9)
        self.assertEqual(sum(1 for s in self.spells.values() if s.get('xpCost')), 19)
        self.assertEqual(self.by_id['living-lightning']['components'], {'raw': 'None', 'codes': [],
                                                                       'ritual': False, 'xp': False})
        self.assertTrue(self.by_id['create-living-vault']['components']['ritual'])

    def test_school_lines_parse_including_the_double_descriptor(self):
        damnation = self.by_id['damnation']
        self.assertEqual(damnation['schoolFull'],
                         'Enchantment (Compulsion) [Teleportation] [Mind-Affecting]')
        self.assertEqual(damnation['schools'],
                         [{'name': 'Enchantment', 'subschools': ['Compulsion'],
                           'descriptors': ['Teleportation', 'Mind-Affecting']}])
        self.assertEqual(self.by_id['demise-unseen']['schools'],
                         [{'name': 'Necromancy', 'subschools': ['Death', 'Evil']},
                          {'name': 'Illusion', 'subschools': ['Figment']}])
        self.assertEqual(self.by_id['soul-scry']['schools'], [{'name': 'Divination'}])

    def test_composition_composes_every_printed_dc_but_the_ledgered_four(self):
        for spell_id, spell in self.spells.items():
            composed, steps = compose_dc(spell)
            if spell_id in COMPOSITION_ANOMALIES:
                self.assertEqual((composed, spell['spellcraftDc']),
                                 COMPOSITION_ANOMALIES[spell_id], spell_id)
            else:
                self.assertEqual(composed, spell['spellcraftDc'], spell_id)
        # Animus Blast: seeds 42, set undead type to skeleton (-12), 1-action (+20).
        animus = self.by_id['animus-blast']
        self.assertEqual([step['running'] for step in compose_dc(animus)[1]], [42, 30, 50])
        # Eternal Freedom pins multiplier-after-adds order: the specific
        # protections total 84 with the ward seed, "permanent (x5 DC)" runs
        # 84 to 420, and the mitigations land on the printed 150.
        _, steps = compose_dc(self.by_id['eternal-freedom'])
        self.assertEqual(steps[-3:], [
            {'item': 'permanent (x5 DC)', 'operation': 'multiply', 'value': 5, 'running': 420},
            {'item': 'ten additional casters contributing 9th-level spell slots (\u2013170 DC)',
             'operation': 'add', 'value': -170, 'running': 250},
            {'item': 'burn 10,000 XP (\u2013100 DC)', 'operation': 'add', 'value': -100,
             'running': 150}])

    def test_development_resources_follow_the_printed_examples(self):
        for spell_id, spell in self.spells.items():
            develop = spell['toDevelop']
            self.assertEqual(develop['days'], math.ceil(develop['gold'] / 50000), spell_id)
            if spell_id in GOLD_ANOMALIES:
                self.assertEqual((develop['gold'], spell['spellcraftDc'] * 9000),
                                 GOLD_ANOMALIES[spell_id], spell_id)
            else:
                self.assertEqual(develop['gold'], spell['spellcraftDc'] * 9000, spell_id)
            if spell_id in XP_ANOMALIES:
                self.assertEqual((develop['xp'], develop['gold'] // 25),
                                 XP_ANOMALIES[spell_id], spell_id)
            else:
                self.assertEqual(develop['xp'], develop['gold'] // 25, spell_id)

    def test_mitigation_marker_rates(self):
        burns = {}
        for spell_id, spell in self.spells.items():
            for factor in spell['toDevelop']['mitigatingFactors']:
                text, value = factor['text'], factor['adjustments'][0]['value']
                minutes = re.match(r'increase casting time by ([\d,]+) minutes', text)
                days = re.match(r'increase casting time by ([\d,]+) days', text)
                backlash = re.match(r'(\d+)d6 backlash', text)
                burn = re.match(r'burn ([\d,]+) XP( per [\w ]+)?', text)
                if minutes:
                    self.assertEqual(value, -2 * int(minutes.group(1).replace(',', '')), text)
                if days:
                    self.assertEqual(value, -2 * int(days.group(1).replace(',', '')), text)
                if backlash:
                    self.assertEqual(value, -int(backlash.group(1)), text)
                if burn:
                    burns[spell_id] = (value, int(burn.group(1).replace(',', '')),
                                       bool(burn.group(2)))
        for spell_id, expected in BURN_ANOMALIES.items():
            self.assertEqual(burns.pop(spell_id)[0], expected[0], spell_id)
        for spell_id, (value, xp, per_caster) in burns.items():
            if not per_caster:
                self.assertEqual(value, -xp // 100, spell_id)

    def test_printed_marker_inventory(self):
        ad_hoc = multiply = inverted = 0
        multipliers = {}
        for spell_id, spell in self.spells.items():
            for group in ('factors', 'mitigatingFactors'):
                for factor in spell['toDevelop'][group]:
                    for adjustment in factor['adjustments']:
                        ad_hoc += bool(adjustment['adHoc'])
                        if adjustment['operation'] == 'multiply':
                            multiply += 1
                            multipliers[spell_id] = adjustment['value']
                    inverted += '(DC +' in factor['text'] or '(DC \u2013' in factor['text']
        self.assertEqual(ad_hoc, 25)    # 24 additive markers + living-lightning's (ad hoc x2 DC)
        self.assertEqual(multiply, 10)
        self.assertEqual(inverted, 1)   # Summon Behemoth's inverted "(DC +38)"
        self.assertEqual(multipliers, MULTIPLY_MARKERS)

    def test_casting_check_applies_the_printed_school_rules(self):
        animus = self.by_id['animus-blast']
        self.assertEqual(effective_dc(animus), 50)
        self.assertEqual(effective_dc(animus, base_seed_specialty=True), 55)
        self.assertEqual(effective_dc(animus, base_seed_prohibited=True), 35)
        with self.assertRaises(ValueError):
            effective_dc(animus, base_seed_specialty=True, base_seed_prohibited=True)

    def test_life_and_heal_seeds_gate_on_knowledge(self):
        gated = {spell_id: [seed['name'] for seed in spell['toDevelop']['seeds']]
                 for spell_id, spell in self.spells.items()
                 if any(seed['name'] in ('life', 'heal') for seed in spell['toDevelop']['seeds'])}
        self.assertEqual(gated, LIFE_HEAL_SPELLS)
        for spell_id in LIFE_HEAL_SPELLS:
            with self.assertRaises(ValueError):
                development_gate(self.by_id[spell_id], knowledge_religion_ranks=23)
            self.assertEqual(development_gate(self.by_id[spell_id], knowledge_nature_ranks=24),
                             {'gold': self.by_id[spell_id]['toDevelop']['gold'],
                              'days': self.by_id[spell_id]['toDevelop']['days'],
                              'xp': self.by_id[spell_id]['toDevelop']['xp']})
        self.assertEqual(development_gate(self.by_id['animus-blast'])['gold'], 450000)

    def test_intro_rules_hold_the_printed_prose_and_anchors(self):
        canon = canon_lines(FILE)
        rules = {rule['id']: rule for rule in self.core['mechanics']['rules']}
        check = rules['epic-spellcraft-casting-check']
        gate = rules['epic-spell-development-gate']
        self.assertEqual(check['source'], {'file': FILE, 'line': 5})
        self.assertEqual(gate['source'], {'file': FILE, 'line': 7})
        self.assertEqual(check['mechanic']['prose'], INTRO_SPELLCRAFT)
        self.assertEqual(gate['mechanic']['prose'], INTRO_DEVELOP)
        self.assertIn(INTRO_SPELLCRAFT, canon[4])
        self.assertIn(INTRO_DEVELOP, canon[6])
        self.assertEqual(gate['mechanic']['lifeHealKnowledge'],
                         {'seeds': ['life', 'heal'], 'minimumRanks': 24,
                          'anyOf': ['Knowledge (religion)', 'Knowledge (nature)']})
        self.assertEqual(check['mechanic']['adjustments'],
                         [{'when': "base seed is from the caster's arcane school specialty or "
                                   'primary psionic discipline', 'delta': 5},
                          {'when': "base seed is from the caster's prohibited arcane school",
                           'delta': -15}])
        self.assertEqual(len(DC_MARKER_RE.findall('(DC +38)')), 1)


if __name__ == '__main__':
    unittest.main()
