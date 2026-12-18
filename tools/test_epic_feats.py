"""The epic feats intake (ELH chapter 1) pins.

Table 1-36 joins the prose blocks 1:1; the thirteen overlapping feats keep
their earlier canon text byte-for-byte (the printed ELH wording is provenance,
ledgered in EPIC-FEATS-AUDIT.md); the 141 new feats adapt printed 3e
vocabulary to the corpus's 3.5 vocabulary with every substitution ledgered.
The epic class bonus feat lists join every name to a typed feat record, the
Epic Spellcasting prerequisite resolves as three alternative tracks, and the
printed feat references that have no typed record in this corpus surface as
explicit needs-review clauses rather than silent passes. Canon: EPIC FEATS.txt,
EPIC FIGHTER.txt, EPIC RANGER.txt, EPIC SORCERER.txt.
"""
import re
import unittest
from pathlib import Path

from tools.core_cache import load_core
from tools.organize_core import _PSIONIC_FEAT_IDS
from tools.organize_core import canon_path

CORE = load_core()
FEATS = CORE['feats']['byId']
TABLE = CORE['feats']['epicFeatTable']
ROOT = Path(__file__).resolve().parent.parent

KEEPS = ('familiar-spell', 'great-smiting', 'improved-elemental-wild-shape', 'improved-favored-enemy',
         'improved-metamagic', 'improved-sneak-attack', 'improved-spell-capacity', 'improved-stunning-fist',
         'lasting-inspiration', 'overwhelming-critical', 'planar-turning', 'spell-knowledge', 'terrifying-rage')

KEEP_CANON_PREREQUISITES = {
    'familiar-spell': 'Int 25, familiar.',
    'great-smiting': 'Cha 25, smite ability (from class feature or domain granted power).',
    'improved-elemental-wild-shape': 'Wis 25, ability to wild shape into an elemental.',
    'improved-favored-enemy': 'Five or more favored enemies.',
    'improved-metamagic': 'Four metamagic feats, Spellcraft 30 ranks.',
    'improved-sneak-attack': 'Sneak attack +8d6.',
    'improved-spell-capacity': 'Ability to cast spells of the normal maximum spell level in at least one spellcasting class.',
    'improved-stunning-fist': 'Dex 19, Wis 19, Improved Unarmed Strike, Stunning Fist.',
    'lasting-inspiration': 'Perform (any one) 25 ranks, bardic music class feature.',
    'overwhelming-critical': 'Str 23, Cleave, Great Cleave, Improved Critical (chosen weapon), Power Attack, Weapon Focus (chosen weapon).',
    'planar-turning': 'Wis 25, Cha 25, ability to turn or rebuke undead.',
    'spell-knowledge': 'At least one level in the chosen arcane spellcasting class and the ability to cast at least one spell in that class.',
    'terrifying-rage': 'Intimidate 25 ranks, rage 5/day.',
}

# Table-vs-prose prerequisite wording differences surviving in the shipped
# canon file (both homes kept). Each entry is ledgered in EPIC-FEATS-AUDIT.md;
# Death of Enemies, Rapid Inspiration, Spell Knowledge, Tenacious Magic and
# Epic Spellcasting are substantive, the rest are wording, footnotes, or OCR
# strays held verbatim in prose. Any new difference fails the agreement pin.
TABLE_PROSE_DIVERGENCES = (
    'COLOSSAL WILD SHAPE', 'DEATH OF ENEMIES', 'EPIC SPELL FOCUS', 'EPIC SPELLCASTING',
    'FAMILIAR SPELL', 'IMPROVED AURA OF COURAGE', 'IMPROVED AURA OF DESPAIR', 'LASTING INSPIRATION',
    'OVERWHELMING CRITICAL', 'RANGED INSPIRATION', 'RAPID INSPIRATION', 'SHATTERING STRIKE',
    'SPELL KNOWLEDGE', 'TENACIOUS MAGIC', 'WIDEN AURA OF COURAGE', 'WIDEN AURA OF DESPAIR',
)

CLASS_LISTS = (('EPIC FIGHTER.txt', 'Epic Fighter Bonus Feat List:', 33),
               ('EPIC RANGER.txt', 'Epic Ranger Bonus Feat List:', 26),
               ('EPIC SORCERER.txt', 'Epic Sorcerer Bonus Feat List:', 23))


def _class_list_names(file, label):
    line = next(text for text in canon_path(file).read_text(encoding='utf-8').splitlines()
                if text.startswith(label))
    payload = re.split(r'\.\s', line.split(':', 1)[1], maxsplit=1)[0]
    return [segment.strip().rstrip('.') for segment in payload.split(',') if segment.strip()]


class IntakeCountsTest(unittest.TestCase):
    """The paste's 154 table rows are 154 prose blocks: 13 keeps and 141 new."""

    def test_counts_and_table_join(self):
        self.assertEqual(len(FEATS), 282)
        self.assertEqual(sum(1 for feat in FEATS.values() if feat.get('epic')), 153)
        self.assertEqual(len(TABLE['rows']), 154)
        # The printed table keeps every printed row; the psionic quarantine
        # (owner ruling 2026-12-17 — psionics is an optional tacked-on system,
        # run at no table) is exactly the printed rows without typed feats.
        self.assertEqual(set(TABLE['rowsById'])
                         - {key for key, feat in FEATS.items() if feat.get('epic')},
                         _PSIONIC_FEAT_IDS)


    def test_printed_type_census(self):
        tags = [row['typeTag'] for row in TABLE['rows']]
        self.assertEqual({tag: tags.count(tag) for tag in ('W', 'M', 'D', 'I')},
                         {'W': 11, 'M': 3, 'D': 3, 'I': 6})
        self.assertEqual(tags.count(None), 131)

    def test_the_thirteen_keep_canon(self):
        for key, text in KEEP_CANON_PREREQUISITES.items():
            self.assertEqual(FEATS[key]['prerequisites']['text'], text, key)
        # The metamagic parser reads Improved Metamagic's benefit; the Spell
        # Knowledge table fork stays a campaign ruling line in the canon text.
        self.assertIn('one level lower than normal', FEATS['improved-metamagic']['benefitText'])
        self.assertIn('Table ruling:', FEATS['spell-knowledge']['text'])


class TableProseAgreementTest(unittest.TestCase):
    """Every table row's prerequisites join its prose block; differences are the ledgered twenty."""

    def test_names_join_one_to_one(self):
        prose = {key for key, feat in FEATS.items() if feat.get('epic')}
        # The quarantined psionic feats are printed table rows with no typed
        # prose block — the only permitted gap in the join.
        self.assertEqual(set(TABLE['rowsById']) - _PSIONIC_FEAT_IDS, prose)

    def test_substantive_differences_are_ledgered(self):
        rows = {row['name'].casefold(): row['prerequisites'] for row in TABLE['rows']}
        normalize = lambda text: re.sub(r'[^a-z0-9]+', '', text.casefold()).rstrip('s')
        differences = [feat['name'] for feat in FEATS.values() if feat.get('epic')
                       and feat['name'].casefold() in rows
                       and normalize(rows[feat['name'].casefold()]) != normalize(feat['prerequisites']['text'])]
        self.assertEqual(sorted(differences), sorted(TABLE_PROSE_DIVERGENCES))


class EpicClassListJoinTest(unittest.TestCase):
    """The epic bonus feat lists name only feats this corpus types."""

    def test_every_listed_name_joins_a_feat(self):
        for file, label, count in CLASS_LISTS:
            names = _class_list_names(file, label)
            self.assertEqual(len(names), count, file)
            missing = [name for name in names
                       if name.casefold() not in {feat['name'].casefold() for feat in FEATS.values()}]
            self.assertEqual(missing, [], file)


class EpicSpellcastingTest(unittest.TestCase):
    """Three printed prerequisite tracks; arcane and divine slot formulas."""

    def test_three_tracks_with_full_clauses(self):
        alternatives = FEATS['epic-spellcasting']['prerequisites']['anyOf']
        self.assertEqual(len(alternatives), 3)
        knowledge_keys = set()
        for group in alternatives:
            self.assertEqual([(clause['kind'], clause['minimum']) for clause in group],
                             [('skillRanks', 24), ('skillRanks', 24), ('castSpellLevel', 9)])
            self.assertEqual(group[0]['key'], 'spellcraft')
            self.assertTrue(group[1]['key'].startswith('knowledge:'))
            knowledge_keys.add(group[1]['key'])
            self.assertIn(group[2]['tradition'], ('arcane', 'divine'))
            self.assertEqual(group[2]['minimum'], 9)
        self.assertEqual(knowledge_keys, {'knowledge:arcana', 'knowledge:religion', 'knowledge:nature'})
        rule = CORE['magic']['epicSpellFeatRules']['epic-spellcasting']
        self.assertEqual(rule['slotsPerDay']['divisor'], 10)
        self.assertTrue(rule['cumulativeAcrossQualifyingTracks'])


class PrintedReferenceTest(unittest.TestCase):
    """Printed feat references without typed records surface as review, never pass."""

    def test_unresolved_references_are_explicit(self):
        refs = {(clause['name'], key)
                for key, feat in FEATS.items()
                for clause in feat['prerequisites']['allOf']
                if clause['kind'] == 'featReference'}
        self.assertEqual(sorted({name for name, _ in refs}),
                         ['Multidexterity', 'Speak Language', 'Sunder'])
        self.assertEqual(sorted({key for _, key in refs}),
                         ['multiweapon-rend', 'perfect-multiweapon-fighting', 'polyglot', 'ruinous-rage'])

    def test_zero_manual_clauses(self):
        self.assertEqual([key for key, feat in FEATS.items()
                          for clause in feat['prerequisites']['allOf']
                          if clause['kind'] == 'manual'], [])


class AdaptationLedgerTest(unittest.TestCase):
    """Corpus 3.5 vocabulary in the 141 new feats; every substitution is ledgered."""

    def test_no_deprecated_vocabulary_in_new_texts(self):
        for key, feat in FEATS.items():
            if key in KEEP_CANON_PREREQUISITES:
                continue
            self.assertNotIn('Wilderness Lore', feat['text'], key)
            self.assertNotIn('Ambidexterity', feat['text'], key)

    def test_substitutions_appear(self):
        self.assertIn('Survival 24 ranks', FEATS['bane-of-enemies']['prerequisites']['text'])
        self.assertIn('Craft (alchemy)', FEATS['augmented-alchemy']['prerequisites']['text'])
        self.assertIn('Combat Expertise', FEATS['improved-whirlwind-attack']['prerequisites']['text'])
        self.assertIn('Medium skeletons', FEATS['positive-energy-aura']['text'])
        self.assertNotIn('Medium-size', FEATS['positive-energy-aura']['text'])


class LegendaryTrackerTest(unittest.TestCase):
    """The Track mini-table parses from the feat's own text."""

    def test_surface_rows_parse(self):
        text = FEATS['legendary-tracker']['text']
        rows = re.findall(r'(Water|Underwater|Air)\n(\d+)', text)
        self.assertEqual(dict(rows), {'Water': '60', 'Underwater': '80', 'Air': '120'})
        claim = next(effect for effect in CORE['effects']['featEffectsByFeatId']['legendary-tracker']
                     if effect['operation'] == 'track-surfaces')
        self.assertEqual(claim['surfaces'], {'water': 60, 'underwater': 80, 'air': 120})


class AutomationTest(unittest.TestCase):
    """Every epic feat carries typed rows or a named machine pointer."""

    def test_no_reference_tail_among_epic_feats(self):
        self.assertEqual([key for key, feat in FEATS.items()
                          if feat.get('epic') and feat['automation'] == 'reference'], [])

    def test_the_141_new_feats_carry_effect_rows(self):
        rows = CORE['effects']['featEffectsByFeatId']
        self.assertEqual([key for key, feat in FEATS.items()
                          if feat.get('epic') and key not in KEEPS and key not in rows], [])


if __name__ == '__main__':
    unittest.main()
