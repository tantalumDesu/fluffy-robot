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
        self.assertEqual(len(self.monsters), 45)
        self.assertEqual(sorted(self.families),
                         ['abyssal-greater-basilisk', 'angel', 'archon', 'beholder',
                          'beholder-society', 'bugbear-society', 'celestial-creature',
                          'centaur-society', 'creating-a-celestial-creature',
                          'greater-barghest'])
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


class MonsterManualBTest(unittest.TestCase):
    """The second volume: same conventions, new transcription quirks."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def test_the_second_volume_intakes_alongside_the_first(self):
        barghest = self.monsters['barghest']
        self.assertEqual(barghest['source']['file'], 'MONSTER MANUAL B.txt')
        self.assertEqual((barghest['sizeId'], barghest['typeId'],
                          sorted(barghest['subtypes'])),
                         ('medium', 'outsider',
                          ['evil', 'extraplanar', 'lawful', 'shapechanger']))

    def test_the_barghest_pair_parses_per_column(self):
        barghest = self.monsters['barghest']
        greater = self.monsters['greater-barghest']
        self.assertEqual((barghest['challengeRating'], greater['challengeRating']), (4, 5))
        self.assertEqual((barghest['hitPoints'], greater['hitPoints']), (33, 67))
        self.assertEqual((greater['sizeId'], greater['typeId']), ('large', 'outsider'))
        self.assertEqual(greater['abilityScores']['int'], 18)
        self.assertEqual(greater['saves'], {'fort': 9, 'ref': 8, 'will': 10})
        # The untabbed type row still types the columns; the transcription's
        # missing comma between 'Spot +16' and 'Survival' stays verbatim.
        self.assertIn('Spot +16 Survival +16', greater['skillsText'])

    def test_the_basilisk_pair_parses_per_column(self):
        abyssal = self.monsters['abyssal-greater-basilisk']
        self.assertEqual((abyssal['challengeRating'], abyssal['hitPoints']), (12, 189))
        self.assertEqual((abyssal['typeId'], sorted(abyssal['subtypes'])),
                         ('outsider', ['augmented magical beast', 'extraplanar']))
        # The AC's missing comma before 'touch' still types.
        self.assertEqual(abyssal['armorClass']['touchAc'], 8)
        self.assertEqual(abyssal['armorClassText'],
                         '17 (–1 Dex, –1 size, +9 natural) touch 8, flat-footed 17')

    def test_a_label_run_into_the_previous_word_recovers(self):
        choker = self.monsters['choker']
        self.assertEqual((choker['sizeId'], choker['typeId']), ('small', 'aberration'))
        self.assertEqual(choker['environmentText'], 'Underground')
        self.assertEqual(choker['featsText'],
                         'Improved InitiativeB, Lightning Reflexes, Stealthy')

    def test_the_beholder_family_and_creature_coexist(self):
        beholder = self.monsters['beholder']
        self.assertEqual((beholder['challengeRating'], beholder['hitPoints']), (13, 93))
        # 'touch11' types through; the verbatim line keeps the transcription's spacing.
        self.assertEqual(beholder['armorClass']['touchAc'], 11)
        self.assertIn('touch11', beholder['armorClassText'])
        self.assertEqual(beholder['speeds']['flySpeedFt'], 20)
        self.assertIn('fly 20 ft (good)', beholder['speedText'])
        self.assertIn('gen erally', beholder['combatText'])
        family = self.families['beholder']
        self.assertEqual(family['kind'], 'family')
        self.assertIn('stuff of nightmares', family['descriptionText'])
        self.assertIn('Eye Rays (Su):', family['combatText'])

    def test_level_adjustment_variants_type_from_their_leading_figure(self):
        self.assertEqual(self.monsters['gauth']['levelAdjustmentText'], '-')
        self.assertIsNone(self.monsters['gauth']['levelAdjustment'])
        blink_dog = self.monsters['blink-dog']
        self.assertEqual((blink_dog['levelAdjustment'],
                          blink_dog['levelAdjustmentText']), (2, '+2 (cohort)'))
        self.assertEqual(self.monsters['chimera']['levelAdjustment'], 2)
        self.assertEqual(self.monsters['couatl']['levelAdjustment'], 7)
        self.assertEqual(self.monsters['bugbear']['levelAdjustment'], 1)

    def test_the_negative_and_quirky_figures_type_through(self):
        self.assertEqual(self.monsters['cockatrice']['grappleBonus'], -1)
        self.assertEqual(self.monsters['basilisk']['initiative'], -1)
        self.assertIsNone(self.monsters['bodak']['abilityScores']['con'])
        self.assertEqual(self.monsters['cloaker']['spaceReach'],
                         dict(spaceFt=10, reachFt=10, note='5 ft. with bite'))
        self.assertIn('it it establishes', self.monsters['behir']['combatText'])
        self.assertIn('Constitu- tion-based',
                      self.monsters['carrion-crawler']['combatText'])

    def test_the_companion_prose_sections_record_as_families(self):
        greater = self.families['greater-barghest']
        self.assertIn('maximum of 18 Hit Dice', greater['descriptionText'])
        self.assertIn('magic two-handed weapon', greater['combatText'])
        self.assertIn('Smite Good (Su):',
                      self.families['abyssal-greater-basilisk']['descriptionText'])
        self.assertIn('varietyof',
                      self.families['beholder-society']['descriptionText'])
        celestial = self.families['creating-a-celestial-creature']
        self.assertIn('inherited template', celestial['descriptionText'])
        # The template's non-stat table stays verbatim prose on the record.
        self.assertIn('12 or more\t10\t10/magic', celestial['descriptionText'])
        self.assertIn('40-foot line of acid', self.monsters['chimera']['combatText'])

    def test_the_prose_tails_keep_the_transcriptions_trailing_lines(self):
        self.assertTrue(self.monsters['bodak']['descriptionText']
                        .endswith('(or some other humanoid language)'))
        self.assertTrue(self.monsters['basilisk']['descriptionText']
                        .endswith('weighs about 300 pounds'))
        # The excluded AS CHARACTERS sidebar folds into the society entry's
        # prose — the fold is lossless, ending on the sidebar's last bullet.
        self.assertIn('a god of nature and community',
                      self.families['centaur-society']['descriptionText'])
        self.assertTrue(self.families['centaur-society']['descriptionText']
                        .endswith('Level adjustment +2.'))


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
        self.assertEqual(len(records), 45)
        names = [record['name'] for record in records]
        self.assertEqual(names, sorted(names))
        self.assertEqual(names[0], 'Aboleth')


if __name__ == '__main__':
    unittest.main()
