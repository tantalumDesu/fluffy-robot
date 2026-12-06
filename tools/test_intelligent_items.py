"""Intelligent item tables, ego, misalignment, dominance, and generation."""
import unittest

from tools.core_cache import load_core
from tools.intelligent_items import (alignment_corresponds, dominance_check, ego_score,
                                     misaligned_wielder_levels, resolve_generation)

CORE = load_core()
RULES = CORE['inventory']['intelligentItemRules']


class TableTranscriptionTest(unittest.TestCase):
    """The d% tables and the prose rules land from the user-supplied source."""

    def test_alignment_rows(self):
        rows = RULES['alignment']['rows']
        self.assertEqual([(row['rollFrom'], row['rollThrough'], row['code'])
                          for row in rows],
                         [(1, 5, 'CG'), (6, 15, 'CN'), (16, 20, 'CE'), (21, 25, 'NE'),
                          (26, 30, 'LE'), (31, 55, 'LG'), (56, 60, 'LN'), (61, 80, 'NG'),
                          (81, 100, 'N')])
        self.assertEqual([row['code'] for row in rows if row['starred']],
                         ['CN', 'NE', 'LN', 'NG'])
        self.assertTrue(RULES['alignment']['asteriskNote'].startswith(
            'The item can also be used by any character whose alignment'))

    def test_capability_rows(self):
        rows = RULES['capabilitiesRoll']['rows']
        self.assertEqual(len(rows), 8)
        self.assertEqual((rows[0]['scores'], rows[0]['communication'],
                          rows[0]['lesserPowers'], rows[0]['priceModifierCp'],
                          rows[0]['senses']),
                         ([12, 12, 10], ['Empathy'], 1, 100000, '30 ft. vision and hearing'))
        self.assertEqual((rows[-1]['scores'], rows[-1]['communication'],
                          rows[-1]['lesserPowers'], rows[-1]['greaterPowers'],
                          rows[-1]['priceModifierCp']),
                         ([19, 19, 10], ['Speech', 'telepathy'], 4, 3, 1500000))
        self.assertEqual(rows[5]['communicationFootnotes'], [3, 4])  # the d98 row
        self.assertTrue(RULES['capabilitiesRoll']['footnotes']['2'].startswith(
            'Like a character, an intelligent item speaks Common'))

    def test_power_purpose_and_dedicated_tables(self):
        self.assertEqual(len(RULES['lesserPowers']['rows']), 22)
        self.assertEqual(RULES['lesserPowers']['rows'][0]['power'], 'Item can bless its allies 3/day')
        self.assertEqual(RULES['lesserPowers']['rows'][0]['priceModifierCp'], 100000)
        self.assertEqual(len(RULES['greaterPowers']['rows']), 22)
        self.assertEqual(RULES['greaterPowers']['rows'][-1]['power'],
                         'Item can use detect thoughts at will')
        self.assertEqual(RULES['greaterPowers']['rows'][-1]['priceModifierCp'], 4400000)
        purposes = RULES['purposeRoll']['rows']
        self.assertEqual(len(purposes), 11)
        self.assertTrue(purposes[0]['starred'])  # defeat/slay diametrically opposed alignment
        self.assertTrue(purposes[-1]['chooseOne'])
        self.assertEqual(RULES['dedicatedPowers']['rows'][0]['power'], 'Item can use ice storm')
        self.assertEqual(len(RULES['dedicatedPowers']['rows']), 17)

    def test_ego_table(self):
        points = {row['id']: row['points'] for row in RULES['egoPoints']['rows']}
        self.assertEqual((points['greater-power'], points['special-purpose-and-dedicated-power'],
                          points['enhancement-bonus']), (2, 4, 1))


class EgoTest(unittest.TestCase):
    """Ego scores from the parsed point table."""

    def test_a_fully_equipped_item(self):
        ego = ego_score(CORE, enhancement_bonus=5, special_ability_bonus=2, lesser_powers=3,
                        greater_powers=2, special_purpose=True, telepathy=True, read_magic=True,
                        intelligence_bonus=2, charisma_bonus=1)
        self.assertEqual(ego['total'], 23)
        self.assertIn(dict(id='greater-power', count=2, pointsEach=2, points=4), ego['breakdown'])

    def test_rejects_nonsense(self):
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            ego_score(CORE, enhancement_bonus=-1)
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            ego_score(CORE, lesser_powers='three')


class MisalignmentTest(unittest.TestCase):
    """The pickup negative level: exact or starred-portion correspondence."""

    def test_corresponding_alignments(self):
        self.assertTrue(alignment_corresponds(CORE, item_alignment='LG',
                                              character_alignment='LG'))
        # An asterisked row admits the nonneutral portion's axis.
        self.assertTrue(alignment_corresponds(CORE, item_alignment='CN',
                                              character_alignment='CE'))
        self.assertTrue(alignment_corresponds(CORE, item_alignment='NG',
                                              character_alignment='CG'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='CN',
                                               character_alignment='LG'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='LG',
                                               character_alignment='CG'))
        # The unstarred Neutral row matches only true neutrality.
        self.assertTrue(alignment_corresponds(CORE, item_alignment='N', character_alignment='N'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='N', character_alignment='CN'))

    def test_levels_by_ego_band(self):
        bands = [(10, 1), (19, 1), (20, 2), (29, 2), (30, 3), (40, 3)]
        for ego, levels in bands:
            receipt = misaligned_wielder_levels(CORE, item_alignment='LG',
                                                character_alignment='CG', ego=ego)
            self.assertEqual(receipt['negativeLevels'], levels, ego)
            self.assertFalse(receipt['neverActualLevelLoss'] is False)
        self.assertEqual(misaligned_wielder_levels(CORE, item_alignment='CN',
                                                   character_alignment='CN', ego=35)
                         ['negativeLevels'], 0)

    def test_unknown_alignments_raise(self):
        with self.assertRaisesRegex(ValueError, 'Unknown alignment'):
            misaligned_wielder_levels(CORE, item_alignment='QG', character_alignment='LG', ego=5)


class DominanceTest(unittest.TestCase):
    """Will DC = ego; the item wins on the possessor's failure."""

    def test_the_contest(self):
        self.assertEqual(dominance_check(CORE, item_ego=25, will_save_total=25)['dominant'],
                         'possessor')
        receipt = dominance_check(CORE, item_ego=25, will_save_total=24)
        self.assertEqual(receipt['dominant'], 'item')
        self.assertEqual(receipt['willSaveDc'], 25)
        self.assertEqual(receipt['lasts'], 'one day or until a critical situation')
        self.assertFalse(dominance_check(CORE, item_ego=15, will_save_total=14)
                         ['ego20OrHigherAlwaysConsidersItselfSuperior'])
        self.assertTrue(dominance_check(CORE, item_ego=30, will_save_total=30)
                        ['ego20OrHigherAlwaysConsidersItselfSuperior'])


class GenerationTest(unittest.TestCase):
    """d100 rolls resolve against the tables; counts and duplicates check."""

    def test_a_d98_generation(self):
        receipt = resolve_generation(CORE, alignment_roll=40, capabilities_roll=98,
                                     lesser_rolls=[7, 14, 21], greater_rolls=[5],
                                     purpose_roll=62, dedicated_roll=70)
        self.assertEqual(receipt['alignment']['code'], 'LG')
        self.assertEqual(receipt['capabilities']['scores'], [17, 17, 10])
        self.assertEqual(receipt['capabilities']['priceModifierCp'], 900000)
        self.assertEqual([p['power'] for p in receipt['lesserPowers']],
                         ['Item can use faerie fire 3/day',
                          'Item has deathwatch continually active',
                          'Item can use detect magic at will'])
        self.assertEqual(receipt['greaterPowers'][0]['power'],
                         'Item can detect opposing alignment at will')
        self.assertEqual(receipt['purpose']['purpose'],
                         'Defend a particular race or kind of creature')
        self.assertEqual(receipt['dedicatedPower']['power'],
                         'Item can use mass inflict light wounds')
        self.assertTrue(receipt['dedicatedPower']['operatesOnlyInPursuitOfSpecialPurpose'])

    def test_counts_and_duplicates_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'calls for 2 lesser and 0 greater'):
            resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 14, 21])
        with self.assertRaisesRegex(ValueError, 'roll again'):
            resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 7])
        with self.assertRaisesRegex(ValueError, 'roll again'):
            resolve_generation(CORE, capabilities_roll=99, lesser_rolls=[7, 14, 21],
                               greater_rolls=[5, 5])
        with self.assertRaisesRegex(ValueError, 'roll a d100'):
            resolve_generation(CORE, capabilities_roll=101, lesser_rolls=[])

    def test_the_overlap_and_choose_one_rows(self):
        # 91 appears in both 86–91 and 91–97; the first range resolves it.
        receipt = resolve_generation(CORE, capabilities_roll=99, lesser_rolls=[7, 14, 21],
                                     greater_rolls=[91, 95])
        self.assertEqual([entry['power'] for entry in receipt['greaterPowers']],
                         ['Item can locate creature 3/day', 'Item can use fear against foes 3/day'])
        receipt = resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 14],
                                     purpose_roll=97)
        self.assertTrue(receipt['purpose']['chooseOne'])
        self.assertEqual(receipt['purpose']['purpose'], 'Choose one')


if __name__ == '__main__':
    unittest.main()
