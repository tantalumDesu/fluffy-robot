"""Source book attribution: the core/extension/variant taxonomy and its pins."""
import unittest

from tools.core_cache import load_core

CORE = load_core()

SOURCES = CORE['sources']


class SourceBookTest(unittest.TestCase):
    def test_every_canon_file_carries_its_book_and_tier(self):
        self.assertEqual(len(SOURCES), 132)
        for name, record in SOURCES.items():
            self.assertEqual(record['file'], name)
            if record['book'] is None:
                self.assertIsNone(record['tier'], name)
            else:
                self.assertIn(record['tier'], ('core', 'extension', 'variant'), name)

    def test_the_scope_decision_pins(self):
        self.assertEqual(SOURCES['FEATS.txt'], dict(file='FEATS.txt', book='PHB', tier='core'))
        self.assertEqual(SOURCES['TREASURE TABLES.txt']['book'], 'DMG')
        self.assertEqual(SOURCES['MONSTER MANUAL A.txt']['tier'], 'core')
        self.assertEqual(SOURCES['EPIC FEATS.txt'], dict(file='EPIC FEATS.txt', book='ELH',
                                                         tier='extension'))
        self.assertEqual(SOURCES['MONSTER CHARACTERS.txt']['tier'], 'extension')
        self.assertEqual(SOURCES['TRAITS.txt'], dict(file='TRAITS.txt', book='UA',
                                                     tier='variant'))

    def test_unattributed_files_type_no_book(self):
        self.assertEqual(SOURCES['RULES.txt'], dict(file='RULES.txt', book=None, tier=None))
        self.assertEqual(SOURCES['NPC MAGEWRIGHT.txt']['book'], None)
        self.assertEqual(sorted(name for name, record in SOURCES.items()
                                if record['book'] is None),
                         ['ALTERNATIVE ANIMAL COMPANIONS.txt', 'ANIMALS.txt',
                          'BEASTS OF BURDEN.txt', 'CREATURE ADVANCEMENT.txt',
                          'CREATURE ROLES.txt', 'ITEM SHEET RULES.txt',
                          'NPC MAGEWRIGHT.txt', 'PULLED VEHICLES.txt', 'RULES.txt',
                          'UNUSUAL MOUNTS.txt', 'WAR MOUNTS.txt'])

    def test_the_prestige_classes_are_the_dmgs(self):
        prestige = [name for name in SOURCES if name.startswith('Prestige Class ')]
        self.assertEqual(len(prestige), 14)
        self.assertTrue(all(SOURCES[name]['book'] == 'DMG' for name in prestige))


class PsionicScopeTest(unittest.TestCase):
    def test_the_one_psionic_feat_is_tagged_out_of_scope(self):
        feat = CORE['feats']['byId']['improved-manifestation']
        self.assertEqual(feat['rulesScope'], 'psionic')
        self.assertEqual(feat['source']['file'], 'EPIC FEATS.txt')
        self.assertNotIn('rulesScope', CORE['feats']['byId']['power-attack'])


if __name__ == '__main__':
    unittest.main()
