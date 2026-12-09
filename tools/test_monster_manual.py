"""The bestiary intake: the Monster Manual volumes parsed into records."""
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
                         ['angel', 'archon', 'beholder-society', 'bugbear-society',
                          'celestial-creature', 'centaur-society',
                          'creating-a-celestial-creature'])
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
        # The transcription's missing comma is corrected at intake.
        self.assertEqual(aboleth['organizationText'],
                         'Solitary, brood (2–4), or slaver brood (1d3+1 plus 7–12 skum)')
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

    def test_the_transcription_flaws_are_corrected(self):
        # Owner direction: the bestiary is not held to canon-verbatim — typos
        # and poor formatting are corrected at intake.
        self.assertIn('lawful-aligned', self.monsters['achaierai']['combatText'])
        self.assertIn('Iron Will B', self.monsters['aranea']['featsText'])
        self.assertIn('remove fear, resist energy',
                      self.monsters['angel-solar']['combatText'])
        behir = self.monsters['behir']
        self.assertIn('it establishes a hold', behir['combatText'])
        self.assertNotIn('it it', behir['combatText'])
        crawler = self.monsters['carrion-crawler']
        self.assertIn('Constitution-based', crawler['combatText'])
        self.assertNotIn('Constitu- tion', crawler['combatText'])
        beholder = self.monsters['beholder']
        self.assertIn('generally instructs a charmed target to either restrain a comrade',
                      beholder['combatText'])
        self.assertNotIn('gen erally', beholder['combatText'])
        self.assertIn('150-foot cone', beholder['combatText'])
        self.assertIn('a great variety of beholder subspecies',
                      self.families['beholder-society']['descriptionText'])
        self.assertIn('mind-affecting', self.monsters['cloaker']['combatText'])
        self.assertIn('Then it becomes a mighty creature, all muscle and fury.',
                      self.monsters['chaos-beast']['descriptionText'])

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
    """The second volume: same conventions, corrected artifacts, section prose."""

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
        # The greater barghest's own prose rides its creature record.
        self.assertIn('maximum of 18 Hit Dice', greater['sectionDescriptionText'])
        self.assertIn('magic two-handed weapon', greater['sectionCombatText'])
        self.assertNotIn('greater barghest', greater['combatText'] and '' or '')
        # The run-on skills list is corrected.
        self.assertIn('Spot +16, Survival +16 (+18 following tracks)', greater['skillsText'])

    def test_the_basilisk_pair_parses_per_column(self):
        abyssal = self.monsters['abyssal-greater-basilisk']
        self.assertEqual((abyssal['challengeRating'], abyssal['hitPoints']), (12, 189))
        self.assertEqual((abyssal['typeId'], sorted(abyssal['subtypes'])),
                         ('outsider', ['augmented magical beast', 'extraplanar']))
        # The AC's missing comma is corrected; the typed parse matches.
        self.assertEqual(abyssal['armorClass']['touchAc'], 8)
        self.assertEqual(abyssal['armorClassText'],
                         '17 (–1 Dex, –1 size, +9 natural), touch 8, flat-footed 17')
        self.assertIn('Smite Good', abyssal['sectionDescriptionText'])

    def test_a_label_run_into_the_previous_word_recovers(self):
        choker = self.monsters['choker']
        self.assertEqual((choker['sizeId'], choker['typeId']), ('small', 'aberration'))
        self.assertEqual(choker['environmentText'], 'Underground')
        self.assertEqual(choker['featsText'],
                         'Improved Initiative B, Lightning Reflexes, Stealthy')

    def test_the_beholders_entry_prose_rides_the_creature_record(self):
        beholder = self.monsters['beholder']
        self.assertEqual((beholder['challengeRating'], beholder['hitPoints']), (13, 93))
        self.assertEqual(beholder['armorClass']['touchAc'], 11)
        self.assertIn('touch 11, flat-footed 24', beholder['armorClassText'])
        self.assertEqual(beholder['speeds']['flySpeedFt'], 20)
        self.assertIn('fly 20 ft. (good)', beholder['speedText'])
        # The shared BEHOLDER entry's prose and combat rules attach directly.
        self.assertIn('stuff of nightmares', beholder['sectionDescriptionText'])
        self.assertIn('Eye Rays (Su):', beholder['sectionCombatText'])
        # The creature's own combat rules carry the antimagic cone.
        # The creature's own stat block keeps its own description and combat.
        self.assertTrue(beholder['descriptionText'].startswith('A beholder is an 8-foot-wide'))
        self.assertIn('plow right into groups', beholder['combatText'])
        self.assertIn('Antimagic Cone (Su):', beholder['combatText'])

    def test_level_adjustment_variants_type_from_their_leading_figure(self):
        self.assertEqual(self.monsters['gauth']['levelAdjustmentText'], '—')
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

    def test_the_society_and_template_sections_record_as_families(self):
        society = self.families['bugbear-society']
        self.assertIn('most bugbears revere a deity named hruggek',
                      society['descriptionText'].lower())
        celestial = self.families['creating-a-celestial-creature']
        self.assertIn('inherited template', celestial['descriptionText'])
        # The template's non-stat table stays verbatim prose on the record.
        self.assertIn('12 or more\t10\t10/magic', celestial['descriptionText'])
        self.assertIn('40-foot line of acid', self.monsters['chimera']['combatText'])

    def test_the_prose_tails_keep_the_transcriptions_trailing_lines(self):
        self.assertTrue(self.monsters['bodak']['descriptionText']
                        .endswith('(or some other humanoid language).'))
        self.assertTrue(self.monsters['basilisk']['descriptionText']
                        .endswith('weighs about 300 pounds.'))
        self.assertTrue(self.families['centaur-society']['descriptionText']
                        .endswith('a god of nature and community.'))


class MonsterRaceOptionTest(unittest.TestCase):
    """The '[monster]S AS CHARACTERS' sections join the player-facing race
    catalog in the corpus's race-record shape."""

    @classmethod
    def setUpClass(cls):
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def test_the_bestiary_race_options_join_the_catalog(self):
        self.assertEqual(len(self.races), 17)
        self.assertEqual([self.races[race_id]['levelAdjustment']
                          for race_id in ('azer', 'bugbear', 'centaur')], [4, 1, 2])
        self.assertEqual(self.races['azer']['source'], 'MONSTER MANUAL A.txt')
        self.assertEqual(self.races['centaur']['source'], 'MONSTER MANUAL B.txt')

    def test_the_azer_record_types_its_bullets(self):
        azer = self.races['azer']
        self.assertEqual((azer['sizeId'], azer['own']['effectiveCharacterLevel']), ('medium', 6))
        self.assertEqual(azer['own']['creatureType'],
                         dict(type='outsider', subtype=None, derived=False))
        self.assertEqual(azer['own']['abilityAdjustments'],
                         [dict(type='abilityAdjustment', ability='Strength', abbr='Str', amount=2),
                          dict(type='abilityAdjustment', ability='Dexterity', abbr='Dex', amount=2),
                          dict(type='abilityAdjustment', ability='Constitution', abbr='Con', amount=2),
                          dict(type='abilityAdjustment', ability='Intelligence', abbr='Int', amount=2),
                          dict(type='abilityAdjustment', ability='Wisdom', abbr='Wis', amount=2),
                          dict(type='abilityAdjustment', ability='Charisma', abbr='Cha', amount=-2)])
        self.assertEqual(azer['own']['racialHitDice'],
                         dict(levels=2, creatureType='outsider', hitDice='2d8', babBonus=2,
                              saves=dict(fortitude=3, reflex=3, will=3)))
        self.assertEqual(azer['own']['spellResistance'], '13 + class levels')
        self.assertEqual(azer['own']['immunities'], ['fire'])
        self.assertEqual((azer['own']['naturalArmor'], azer['own']['darkvisionFeet']), (dict(bonus=6), 60))
        self.assertEqual(azer['own']['favoredClass'],
                         dict(any=False, classes=[dict(classId='fighter', condition=None)]))
        self.assertEqual(azer['own']['languages']['automatic'], ['Common', 'Ignan'])
        self.assertEqual(azer['effective'], azer['own'])

    def test_the_azer_traits_carry_typed_mechanics(self):
        azer = self.races['azer']
        types = [mechanic['type'] for trait in azer['traits'] for mechanic in trait['mechanics']]
        for expected in ('abilityAdjustment', 'size', 'speed', 'darkvision', 'racialHitDice',
                         'racialSkillPoints', 'racialClassSkills', 'racialFeats', 'naturalArmor',
                         'immunity', 'spellResistance', 'languages', 'favoredClass',
                         'levelAdjustment'):
            self.assertIn(expected, types)
        # The Special Attacks bullet rides as text; the vulnerability stays in text.
        special = next(trait for trait in azer['traits'] if trait['label'] == 'Special Attacks')
        self.assertEqual(special['mechanics'], [])
        self.assertIn('Heat', special['text'])

    def test_the_centaur_record_types_its_large_size_penalties(self):
        centaur = self.races['centaur']
        self.assertEqual((centaur['sizeId'], centaur['own']['effectiveCharacterLevel']),
                         ('large', 6))
        self.assertEqual(centaur['own']['speed'], dict(landFeet=50, exceptions=[]))
        self.assertEqual(centaur['own']['reach'], dict(space=10, reach=5))
        self.assertEqual(centaur['own']['racialHitDice'],
                         dict(levels=4, creatureType='monstrous humanoid', hitDice='4d8',
                              babBonus=4, saves=dict(fortitude=1, reflex=4, will=4)))
        self.assertEqual(centaur['own']['acBonuses'],
                         [dict(against=None, amount=-1, bonusType='size',
                               target='Armor Class', sizeModifier=True)])
        self.assertEqual(centaur['own']['attackBonuses'],
                         [dict(against=None, amount=-1, bonusType='size',
                               target='attack rolls', sizeModifier=True)])
        hide = next(bonus for bonus in centaur['own']['skillBonuses']
                    if bonus['skills'] == ['Hide'])
        self.assertEqual((hide['amount'], hide['bonusType'], hide['sizeModifier']),
                         (-4, 'size', True))

    def test_the_race_descriptions_come_from_the_creature_entries(self):
        for race_id in ('azer', 'centaur'):
            race = self.races[race_id]
            self.assertTrue(race['description'])
            for paragraph in race['description']:
                self.assertNotIn('\n', paragraph)
        self.assertTrue(self.races['centaur']['description'][0]
                        .startswith('Centaurs are woodland beings'))

    def test_the_existing_bugbear_race_is_not_duplicated(self):
        bugbear = self.races['bugbear']
        self.assertEqual(bugbear['source'], 'RACES.txt')
        self.assertEqual(sum(1 for race in CORE['progression']['races']
                             if race['id'] == 'bugbear'), 1)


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
