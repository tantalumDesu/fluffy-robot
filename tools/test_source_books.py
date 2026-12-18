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
            self.assertIsNotNone(record['book'], name)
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

    def test_house_material_is_the_owners_own_core(self):
        # Owner attribution 2026-12-17: these are extensions of explicit rules
        # or house tweaks for core rules — book HOUSE, tier core.
        self.assertEqual(sorted(name for name, record in SOURCES.items()
                                if record['book'] == 'HOUSE'),
                         ['ALTERNATIVE ANIMAL COMPANIONS.txt', 'ANIMALS.txt',
                          'BEASTS OF BURDEN.txt', 'CREATURE ADVANCEMENT.txt',
                          'CREATURE ROLES.txt', 'ITEM SHEET RULES.txt',
                          'NPC MAGEWRIGHT.txt', 'PULLED VEHICLES.txt', 'RULES.txt',
                          'UNUSUAL MOUNTS.txt', 'WAR MOUNTS.txt'])
        self.assertTrue(all(SOURCES[name]['tier'] == 'core' for name
                            in SOURCES if SOURCES[name]['book'] == 'HOUSE'))

    def test_the_prestige_classes_are_the_dmgs(self):
        prestige = [name for name in SOURCES if name.startswith('Prestige Class ')]
        self.assertEqual(len(prestige), 14)
        self.assertTrue(all(SOURCES[name]['book'] == 'DMG' for name in prestige))


class PsionicQuarantineTest(unittest.TestCase):
    """Psionics is an optional tacked-on system, quarantined entirely."""

    def test_the_psionic_feat_is_not_typed(self):
        self.assertNotIn('improved-manifestation', CORE['feats']['byId'])
        self.assertNotIn('improved-manifestation',
                         CORE['effects']['featEffectsByFeatId'])

    def test_printed_tables_keep_their_printed_rows(self):
        row = CORE['feats']['epicFeatTable']['rowsById']['improved-manifestation']
        self.assertEqual(row['name'], 'Improved Manifestation')

    def test_no_curated_category_carries_the_quarantine(self):
        from tools.feat_categories import CURATED

        members = {key for values in CURATED.values() for key in values}
        self.assertNotIn('improved-manifestation', members)


if __name__ == '__main__':
    unittest.main()
