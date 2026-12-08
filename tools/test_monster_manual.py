"""The bestiary intake: MONSTER MANUAL A parsed into structured records."""
import unittest

from tools.core_cache import load_core
from tools.monster_manual import monster_record, monster_records

CORE = load_core()


class BestiaryCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def test_the_intake_holds_every_entry(self):
        self.assertEqual(len(self.monsters), 24)
        self.assertEqual(sorted(self.families), ['angel', 'archon'])
        for expected in ('aboleth', 'allip', 'angel-astral-deva', 'animated-object-tiny',
                         'animated-object-colossal', 'juvenile-arrowhawk', 'elder-arrowhawk',
                         'assassin-vine', 'athach', 'azer'):
            self.assertIn(expected, self.monsters)

    def test_an_inline_prose_block_parses_fully(self):
        aboleth = self.monsters['aboleth']
        self.assertEqual((aboleth['sizeId'], aboleth['typeId'], aboleth['subtypes']),
                         ('huge', 'aberration', ['aquatic']))
        self.assertEqual((aboleth['hitPoints'], aboleth['challengeRating']), (76, 7))
        self.assertEqual(aboleth['saves'], {'fort': 7, 'ref': 3, 'will': 11})
        self.assertEqual(aboleth['abilityScores']['str'], 26)
        self.assertEqual(aboleth['hitDice'], dict(count=8, sides=8, bonus='+40',
                                                  hitPoints=76, fractional=None))
        # The transcription's own spacing anomaly, verbatim.
        self.assertEqual(aboleth['organizationText'],
                         'Solitary, brood (2–4),or slaver brood (1d3+1 plus 7–12 skum)')
        self.assertTrue(aboleth['descriptionText'].startswith('The cool, refreshing water'))
        self.assertIn('Enslave (Su):', aboleth['combatText'])
        self.assertEqual(aboleth['source']['file'], 'MONSTER MANUAL A.txt')

    def test_dash_ability_scores_record_none(self):
        allip = self.monsters['allip']
        self.assertIsNone(allip['abilityScores']['str'])
        self.assertIsNone(allip['abilityScores']['con'])
        self.assertEqual(allip['abilityScores']['int'], 11)
        self.assertEqual(allip['speeds'], {'landSpeedFt': 0, 'flySpeedFt': 30})

    def test_poison_notes_ride_the_verbatim_line(self):
        deva = self.monsters['angel-astral-deva']
        self.assertEqual(deva['saves']['fort'], 14)
        self.assertIn('(+18 against poison)', deva['savesText'])
        self.assertEqual((deva['challengeRating'], deva['levelAdjustment']), (14, 8))

    def test_a_two_line_stat_block_joins(self):
        athach = self.monsters['athach']
        self.assertEqual((athach['challengeRating'], athach['levelAdjustment']), (8, 5))
        self.assertEqual(athach['hitPoints'], 133)
        self.assertIn('Poison', athach['specialAttacksText'])

    def test_the_transcription_quirks_stay_verbatim(self):
        self.assertIn('lawfulaligned', self.monsters['achaierai']['combatText'])
        self.assertIn('Iron WillB', self.monsters['aranea']['featsText'])
        self.assertIn('remove fearresist energy', self.monsters['angel-solar']['combatText'])
        self.assertIn('Use Rope +5 (involving bindings)',
                      self.monsters['elder-arrowhawk']['skillsText'])

    def test_a_mindless_entry_omits_skills_and_feats(self):
        vine = self.monsters['assassin-vine']
        self.assertIsNone(vine['skillsText'])
        self.assertIsNone(vine['featsText'])
        self.assertEqual((vine['typeId'], vine['challengeRating']), ('plant', 3))

    def test_the_family_entries_carry_prose_only(self):
        angel = self.families['angel']
        self.assertEqual((angel['kind'], angel['name']), ('family', 'Angel'))
        self.assertNotIn('challengeRating', angel)
        self.assertIn('Angel Traits:', angel['combatText'])
        self.assertIn('Archon Traits:', self.families['archon']['combatText'])


class VariantTableTest(unittest.TestCase):
    """The multi-column convention: one record per column, typed per column."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']

    def test_the_seven_animated_objects_parse_per_column(self):
        expected = {'animated-object-tiny': 0.5, 'animated-object-small': 1,
                    'animated-object-medium': 2, 'animated-object-large': 3,
                    'animated-object-huge': 5, 'animated-object-gargantuan': 7,
                    'animated-object-colossal': 10}
        for monster_id, rating in expected.items():
            self.assertEqual(self.monsters[monster_id]['challengeRating'], rating,
                             monster_id)
        tiny = self.monsters['animated-object-tiny']
        self.assertEqual(tiny['hitDice']['fractional'], 0.5)  # '1/2 d10 (2 hp)'
        self.assertEqual((tiny['initiative'], tiny['saves']['will']), (2, -5))
        self.assertEqual(self.monsters['animated-object-large']['hitPoints'], 52)

    def test_the_colossal_block_reads_its_negative_figures(self):
        colossal = self.monsters['animated-object-colossal']
        self.assertEqual(colossal['armorClass']['touchAc'], -1)  # the en-dash touch
        self.assertEqual((colossal['baseAttackBonus'], colossal['grappleBonus']), (24, 49))
        self.assertEqual(colossal['armorClassText'],
                         '11 (–8 size, –3 Dex, +12 natural), touch –1, flat-footed 11')

    def test_the_doubled_space_reach_notes_stay_verbatim_only(self):
        for monster_id in ('animated-object-large', 'animated-object-huge',
                           'animated-object-gargantuan', 'animated-object-colossal'):
            self.assertEqual(self.monsters[monster_id].get('anomalies'), ['spaceReach'],
                             monster_id)
            self.assertIn('(long)', self.monsters[monster_id]['spaceReachText'])
        # The Tiny block's plain figures type through.
        self.assertEqual(self.monsters['animated-object-tiny']['spaceReach'],
                         dict(spaceFt=2.5, reachFt=0, note=None))
        self.assertEqual(self.monsters['animated-object-tiny'].get('anomalies'), None)

    def test_the_arrowhawk_ages_parse_per_column(self):
        self.assertEqual((self.monsters['juvenile-arrowhawk']['challengeRating'],
                          self.monsters['adult-arrowhawk']['challengeRating'],
                          self.monsters['elder-arrowhawk']['challengeRating']), (3, 5, 8))
        self.assertEqual(self.monsters['elder-arrowhawk']['abilityScores']['con'], 16)
        self.assertEqual(self.monsters['juvenile-arrowhawk']['typeId'], 'outsider')
        self.assertEqual(self.monsters['juvenile-arrowhawk']['subtypes'], ['air', 'extraplanar'])

    def test_the_table_variants_share_the_entry_prose(self):
        for monster_id in ('animated-object-tiny', 'animated-object-colossal'):
            self.assertTrue(self.monsters[monster_id]['descriptionText']
                            .startswith('Animated objects come in all sizes'))
            self.assertIn('Trample (Ex):', self.monsters[monster_id]['combatText'])
        for monster_id in ('juvenile-arrowhawk', 'elder-arrowhawk'):
            self.assertTrue(self.monsters[monster_id]['descriptionText']
                            .startswith('The creature has a sinuous'))
            self.assertIn('Electricity Ray (Su):', self.monsters[monster_id]['combatText'])


class MonsterRecordReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_reader_returns_a_validated_copy(self):
        record = monster_record(self.core, 'aboleth')
        self.assertEqual(record['name'], 'Aboleth')
        record['challengeRating'] = 99
        self.assertEqual(self.core['companions']['monstersById']['aboleth']['challengeRating'],
                         7)  # the copy, not the bake
        with self.assertRaisesRegex(ValueError, 'Unknown monster'):
            monster_record(self.core, 'goblin')

    def test_the_listing_is_name_ordered_and_complete(self):
        records = monster_records(self.core)
        self.assertEqual(len(records), 24)
        names = [record['name'] for record in records]
        self.assertEqual(names, sorted(names))
        self.assertEqual(names[0], 'Aboleth')


if __name__ == '__main__':
    unittest.main()
