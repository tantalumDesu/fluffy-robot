"""SEED DESCRIPTIONS.txt: the 24 printed seeds and their base DCs.

The cross-check pins compare every seed marker in EPIC SPELL DESCRIPTIONS.txt
against the cited seed's printed base DC. Five markers deviate; each is pinned
with its printed value and interpreted in EPIC-SEEDS-AUDIT.md (print provenance,
never silent). The print-quirk pins hold the upload's transcription oddities
verbatim so they stay visible until adjudicated.
"""
import unittest

from tools.core_cache import load_core
from tools.epic_spells import (SEED_INTRO, _slug, compose_dc, seed_catalog, seed_marker_deltas)
from tools.organize_core import lines as canon_lines

SEED_FILE = 'SEED DESCRIPTIONS.txt'
SPELL_FILE = 'EPIC SPELL DESCRIPTIONS.txt'

BASE_DCS = {
    'afflict': 14, 'animate': 25, 'animate-dead': 23, 'armor': 14, 'banish': 27,
    'compel': 19, 'conceal': 17, 'conjure': 21, 'contact': 23, 'delude': 14,
    'destroy': 29, 'dispel': 19, 'energy': 19, 'foresee': 17, 'fortify': 17,
    'heal': 25, 'life': 27, 'reflect': 27, 'reveal': 19, 'slay': 25,
    'summon': 14, 'transform': 21, 'transport': 27, 'ward': 14,
}
# Seed markers whose printed DC deviates from the cited seed's printed base DC.
MARKER_DELTAS = {
    'create-living-vault': [('fortify', 27, 17, 'fortify (DC 27)')],
    'greater-spell-resistance': [('fortify', 27, 17, 'fortify (DC 27)')],
    'hellball': [('energy', 76, 19,
                  'energy (deals 10d6 each of acid, fire, electricity, sonic) (DC 76)')],
    'mummy-dust': [('animate', 23, 25, 'animate (DC 23)')],
    'pestilence': [('afflict', 19, 14, 'afflict (DC 19)')],
}
PRINT_QUIRKS = ('Instantaneousous', 'Morhg', 'natural armora bonus')


class EpicSeedCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.seeds = {seed['id']: seed for seed in cls.core['magic']['epicSeeds']}
        cls.spells = cls.core['magic']['epicSpells']

    def test_every_printed_seed_is_typed_with_its_anchor(self):
        canon = canon_lines(SEED_FILE)
        self.assertEqual(len(self.seeds), 24)
        for seed in self.seeds.values():
            self.assertEqual(canon[seed['source']['line'] - 1], seed['title'])
            self.assertEqual(seed['title'], 'SEED: ' + seed['name'])
        self.assertEqual({seed['id'] for seed in self.seeds.values()}, set(BASE_DCS))

    def test_base_dcs_match_the_printed_lines(self):
        self.assertEqual({seed_id: seed['spellcraftDc'] for seed_id, seed in self.seeds.items()},
                         BASE_DCS)
        qualified = {seed_id: seed.get('spellcraftDcRaw')
                     for seed_id, seed in self.seeds.items() if seed.get('spellcraftDcRaw')}
        self.assertEqual(qualified, {'fortify': '17 (see text)', 'reveal': '19 (see text)'})

    def test_compound_and_absent_fields_are_typed_verbatim(self):
        transport = self.seeds['transport']
        self.assertEqual(transport['savingThrow'], {'raw': 'None or Will negates (see text)'})
        self.assertEqual(transport['spellResistance'], {'raw': 'No or Yes (see text)'})
        conceal = self.seeds['conceal']
        self.assertEqual(conceal['savingThrow'], {'raw': 'None or Will negates (harmless, object)'})
        self.assertEqual(conceal['spellResistance'], {'raw': 'No or Yes (harmless, object)'})
        self.assertEqual(self.seeds['heal']['savingThrow'], {'raw': 'Yes (harmless; see text)'})
        self.assertEqual(self.seeds['slay']['savingThrow'],
                         {'raw': 'Fortitude partial or half (see text)'})
        self.assertEqual(self.seeds['delude']['savingThrow'],
                         {'raw': 'Will disbelief (if interacted with)'})
        for seed_id in ('foresee', 'reflect'):
            self.assertNotIn('savingThrow', self.seeds[seed_id])
            self.assertNotIn('spellResistance', self.seeds[seed_id])
        self.assertEqual(self.seeds['energy']['schools'],
                         [{'name': 'Evocation',
                           'descriptors': ['Acid', 'Fire', 'Electricity', 'Cold', 'or Sonic']}])
        self.assertEqual(self.seeds['ward']['targetOrEffect'],
                         {'raw': 'Touched creature or object of 2,000 lb. or less; '
                                 'or 10-ft.-radius spherical emanation, centered on you'})

    def test_every_seed_marker_cites_a_typed_seed(self):
        names = {_slug(seed['name']) for spell in self.spells
                 for seed in spell['toDevelop']['seeds']}
        self.assertEqual(len(names), 22)
        self.assertNotIn('guard', names)
        self.assertNotIn('weird', names)
        self.assertEqual(set(BASE_DCS) - names, {'banish', 'heal'})

    def test_seed_markers_match_their_base_dcs_but_the_ledgered_five(self):
        deltas = seed_marker_deltas(self.spells, self.seeds.values())
        self.assertEqual(deltas, MARKER_DELTAS)
        for spell in self.spells:
            composed, _ = compose_dc(spell)
            if spell['id'] not in ('dragon-strike', 'eidolon', 'momento-mori',
                                   'origin-of-species-achaierai'):
                self.assertEqual(composed, spell['spellcraftDc'], spell['id'])

    def test_undead_table_matches_the_printed_undead_markers(self):
        table = self.seeds['animate-dead']['longDescription']
        for row in ('Skeleton \u201312 | Wraith \u20132', 'Zombie \u201312 | Mummy +0',
                    'Ghoul \u201310 | Spectre +2', 'Shadow \u20138 | Morhg +4',
                    'Ghast \u20136 | Vampire +6', 'Wight \u20134 | Ghost +8'):
            self.assertIn(row, table)
        markers = {spell['id']: [factor for group in ('factors', 'mitigatingFactors')
                                 for factor in spell['toDevelop'][group] for factor in [factor]]
                   for spell in self.spells}
        self.assertEqual(
            [adjustment['value'] for factor in markers['animus-blast']
             if 'undead type to skeleton' in factor['text'] for adjustment in factor['adjustments']],
            [-12])
        self.assertEqual(
            [adjustment['value'] for factor in markers['animus-blizzard']
             if 'undead type to wight' in factor['text'] for adjustment in factor['adjustments']],
            [-4])
        self.assertEqual(
            [adjustment['value'] for factor in markers['demise-unseen']
             if 'undead type to ghoul' in factor['text'] for adjustment in factor['adjustments']],
            [-10])

    def test_intro_rule_holds_the_printed_prose_and_anchor(self):
        canon = canon_lines(SEED_FILE)
        rules = {rule['id']: rule for rule in self.core['mechanics']['rules']}
        rule = rules['epic-seed-base-dc']
        self.assertEqual(rule['source'], {'file': SEED_FILE, 'line': 3})
        self.assertEqual(rule['mechanic']['prose'], SEED_INTRO)
        self.assertIn(SEED_INTRO, canon[2])

    def test_print_quirks_are_held_verbatim(self):
        canon = canon_lines(SEED_FILE)
        joined = '\n'.join(canon)
        for quirk in PRINT_QUIRKS:
            self.assertIn(quirk, joined, quirk)
        self.assertNotIn('cre-1 ated', joined)   # print hyphenation + page number -> "created"
        self.assertIn('undead created', joined)
        self.assertIn('life', self.seeds)        # the life/heal gate keys the typed seed ids
        self.assertIn('heal', self.seeds)


if __name__ == '__main__':
    unittest.main()
