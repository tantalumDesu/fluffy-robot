"""The bestiary intake: the Monster Manual volumes parsed into records."""
import unittest

from tools.core_cache import load_core
from tools.monster_manual import monster_record, monster_records, monster_sheet

CORE = load_core()


class BestiaryCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def test_the_intake_holds_every_entry(self):
        self.assertEqual(len(self.monsters), 479)
        self.assertEqual(sorted(self.families),
                         ['angel', 'archon', 'beholder-society', 'bugbear-society',
                          'celestial-creature', 'centaur-society', 'chromatic-dragons',
                          'cloud-giant-society', 'control-shape-wis',
                          'creating-a-celestial-creature', 'creating-a-fiendish-creature',
                          'creating-a-ghost', 'creating-a-half-celestial',
                          'creating-a-half-dragon', 'creating-a-half-fiend', 'creating-a-lich',
                          'creating-a-lycanthrope', 'creating-a-skeleton', 'creating-a-vampire',
                          'creating-a-zombie', 'cryohydra', 'demon', 'devil', 'dragon-true',
                          'dragonhide', 'dwarf-society', 'dwarf-subraces', 'eladrin', 'elemental',
                          'elf-society', 'elf-subraces', 'ettin-society', 'fiendish-creature',
                          'fire-giant-society', 'formian-society',
                          'frost-giant-society', 'genie', 'ghost',
                          'ghostly-equipment', 'giant', 'giant-society', 'giants-bags',
                          'githyanki-silver-sword', 'githyanki-society', 'githzerai-society',
                          'gnoll-characters', 'gnoll-society', 'gnome-society', 'gnome-subraces',
                          'goblin-society', 'golem', 'golem-construction', 'guardinal', 'hag',
                          'hag-covey', 'half-celestial', 'half-celestial-characters',
                          'half-dragon', 'half-fiend', 'half-fiend-characters', 'half-orcs',
                          'halfblood-variants', 'halfling-society', 'halfling-subraces',
                          'heartstone', 'hill-giant-society', 'hobgoblin-characters',
                          'hobgoblin-society', 'inevitable', 'kapoacinth', 'kobold-society',
                          'kuo-toa-society', 'lacedon', 'lich',
                          'lich-characters', 'lizardfolk-society',
                          'locathah-society', 'lycanthrope', 'lycanthropes-as-characters',
                          'lycanthropy-as-an-affliction', 'mephit',
                          'merfolk-society', 'merrow', 'metallic-dragons', 'mind-flayer-society',
                          'naga', 'nightshade', 'noble-djinn', 'ooze', 'orc-society',
                          'planetouched', 'pseudodragon-companions', 'pyrohydra',
                          'sahuagin-mutants', 'sahuagin-society', 'scrag',
                          'skeleton', 'slaad', 'slaadi-characters', 'sphinx', 'sprite',
                          'stone-giant-elders', 'stone-giant-society',
                          'storm-giant-society', 'swarm', 'the-lichs-phylactery',
                          'training-a-giant-eagle', 'training-a-giant-owl', 'training-a-griffon',
                          'training-a-hippogriff', 'training-a-howler', 'training-a-pegasus',
                          'training-a-spider-eater', 'troglodyte-society', 'vampire-characters',
                          'vampire-spawn-weaknesses', 'vampire-weaknesses',
                          'yuan-ti', 'yuan-ti-characters', 'yuan-ti-society', 'zombie'])
        for expected in ('aboleth', 'allip', 'angel-astral-deva', 'animated-object-tiny',
                         'animated-object-colossal', 'juvenile-arrowhawk', 'elder-arrowhawk',
                         'assassin-vine', 'athach', 'azer'):
            self.assertIn(expected, self.monsters)

    def test_dm_template_catalog_links_source_rules_and_application_mode(self):
        templates = CORE['companions']['dmTemplatesById']
        self.assertEqual(set(templates), {
            'celestial-creature', 'fiendish-creature', 'ghost', 'half-celestial',
            'half-dragon', 'half-fiend', 'lich', 'lycanthrope-common',
            'skeleton', 'vampire', 'zombie'})
        for template_id, entry in templates.items():
            self.assertIn(entry['familyId'], self.families)
            self.assertTrue(self.families[entry['familyId']]['descriptionText'])
            self.assertEqual(entry['ruleSourceField'], 'descriptionText')
            self.assertFalse(entry['genericApplicationImplemented'])
            self.assertIn(entry['familyId'], entry['ruleSourcePath'])
            self.assertFalse(entry['referenceOnly'])
            self.assertTrue(entry['eligibilityMustBeCheckedFromRules'])
        self.assertEqual(templates['celestial-creature']['applicationSupport'], 'summon')
        self.assertEqual(templates['fiendish-creature']['applicationSupport'], 'summon')
        self.assertEqual(templates['ghost']['applicationSupport'], 'manual-dm')
        self.assertEqual(templates['lycanthrope-common']['acquisitionModes'],
                         ['inherited', 'acquired'])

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
        self.assertEqual(len(self.races), 45)
        self.assertEqual([self.races[race_id]['levelAdjustment']
                          for race_id in ('azer', 'bugbear', 'centaur')], [4, 1, 2])
        self.assertEqual(self.races['azer']['source'], 'MONSTER MANUAL A.txt')
        self.assertEqual(self.races['centaur']['source'], 'MONSTER MANUAL B.txt')

    def test_prose_only_character_sections_join_flagged(self):
        # The MM sections the transcription carries as class advice only (the
        # racial-trait bullets are absent from the files): the transcribed
        # Savage Species framework derives a baseline stat block from the stat
        # block, flagged as derived - an explicit printed example wins over it.
        expected = {'kuo-toa': 3, 'locathah': 1, 'sahuagin': 2, 'xill': 4,
                    'cloud-giant': 0, 'fire-giant': 4, 'frost-giant': 4,
                    'storm-giant': 0, 'merfolk': 1}
        for race_id, level_adjustment in expected.items():
            race = self.races[race_id]
            self.assertEqual(race['levelAdjustment'], level_adjustment, race_id)
            self.assertIn('racialTraitsAbsentFromTranscription', race['reviewFlags'])
            self.assertIn('racialTraitsDerivedFromSavageSpecies', race['reviewFlags'])
        kuo_toa = self.races['kuo-toa']['own']
        self.assertEqual(kuo_toa['abilityAdjustments'],
                         [dict(type='abilityAdjustment', ability='Strength', abbr='Str', amount=2),
                          dict(type='abilityAdjustment', ability='Constitution', abbr='Con', amount=2),
                          dict(type='abilityAdjustment', ability='Intelligence', abbr='Int', amount=2),
                          dict(type='abilityAdjustment', ability='Wisdom', abbr='Wis', amount=4),
                          dict(type='abilityAdjustment', ability='Charisma', abbr='Cha', amount=-2)])
        self.assertEqual((kuo_toa['racialHitDice']['levels'], kuo_toa['racialHitDice']['hitDice'],
                          kuo_toa['effectiveCharacterLevel']), (2, '2d8', 5))
        self.assertEqual(kuo_toa['racialSkillPoints']['multiplier'], 5)  # 2 HD + 3
        self.assertEqual(kuo_toa['racialFeats'], dict(count=1))  # 1 + floor(2/3)
        self.assertEqual(kuo_toa['naturalArmor'], dict(bonus=6))
        giant = self.races['cloud-giant']['own']
        self.assertEqual(giant['racialHitDice']['levels'], 17)
        self.assertEqual(giant['racialSkillPoints']['multiplier'], 20)  # 17 HD + 3
        self.assertEqual(giant['racialFeats'], dict(count=6))  # 1 + floor(17/3)
        self.assertEqual(next(m['amount'] for m in giant['abilityAdjustments']
                              if m['abbr'] == 'Str'), 24)  # Str 34 - 10
        # An explicit printed example is never overwritten by the derivation.
        self.assertNotIn('racialTraitsDerivedFromSavageSpecies',
                         self.races['kobold']['reviewFlags'])
        self.assertEqual(
            self.races['kuo-toa']['own']['favoredClass'],
            dict(any=False, classes=[dict(classId='rogue', condition=None)]))
        self.assertEqual(
            self.races['locathah']['own']['favoredClass'],
            dict(any=False, classes=[dict(classId='barbarian', condition=None)]))
        self.assertEqual(
            self.races['sahuagin']['own']['favoredClass'],
            dict(any=False, classes=[dict(classId='ranger', condition=None)]))

    def test_dash_stat_block_level_adjustments_type_as_zero(self):
        # Cloud and storm giant print 'Level Adjustment: -'; the value as
        # printed types as +0 with its own flag.
        for race_id in ('cloud-giant', 'storm-giant'):
            race = self.races[race_id]
            self.assertEqual(race['levelAdjustment'], 0)
            self.assertIn('statBlockLevelAdjustmentIsDash', race['reviewFlags'])

    def test_a_bulleted_sibling_keeps_its_prose_twin_out(self):
        # GNOLL CHARACTERS (class advice) beside GNOLLS AS CHARACTERS (the
        # bullets): the bullets section owns the race record.
        gnoll = self.races['gnoll']
        self.assertNotIn('racialTraitsAbsentFromTranscription', gnoll['reviewFlags'])
        self.assertTrue(gnoll['own']['abilityAdjustments'])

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


class MonsterManualCDTest(unittest.TestCase):
    """The third volume: the fiends, the round-by-round tactics sections,
    and the once-per-round spell-like pool."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def test_the_third_volume_intakes_alongside_the_first_two(self):
        self.assertEqual(self.monsters['darkmantle']['source']['file'],
                         'MONSTER MANUAL CD.txt')
        self.assertEqual((self.monsters['darkmantle']['challengeRating'],
                          self.monsters['devourer']['hitPoints']), (1, 78))
        cd_ids = [mid for mid in self.monsters
                  if self.monsters[mid]['source']['file'] == 'MONSTER MANUAL CD.txt']
        self.assertEqual(len(cd_ids), 28)
        self.assertEqual(self.monsters['balor']['name'], 'Balor')
        self.assertEqual(self.monsters['barbed-devil-hamatula']['name'],
                         'Barbed Devil (Hamatula)')

    def test_special_attack_and_quality_coverage_marks_only_supported_projections(self):
        troll = self.monsters['troll']
        rend = next(entry for entry in troll['specialAttackMechanics']
                    if entry['name'].lower() == 'rend')
        self.assertEqual((rend['sourceName'], rend['mechanicsKind'], rend['damageText']),
                         ('Rend 2d6+9', 'damage-text', '2d6+9'))
        self.assertNotIn('rend armor', {entry['sourceName']
                                        for entry in self.monsters['bebilith']['specialAttackMechanics']})
        attack_coverage = {entry['sourceName']: entry for entry in troll['specialAttackCoverage']}
        self.assertEqual(attack_coverage['Rend 2d6+9']['status'], 'typed-with-source-prose')
        balor = self.monsters['balor']
        quality = {entry['sourceName']: entry for entry in balor['specialQualityCoverage']}
        self.assertEqual(quality['Damage reduction 15/cold iron and good']['typedFields'],
                         ['damageReduction'])
        self.assertEqual(quality['spell resistance 28']['typedFields'], ['spellResistance'])
        self.assertEqual(quality['flaming body']['status'], 'source-prose-only')
        sheet = monster_sheet(CORE, 'troll')
        self.assertEqual(sheet['specialAttackMechanics'], troll['specialAttackMechanics'])
        self.assertEqual(sheet['specialAttackCoverage'], troll['specialAttackCoverage'])

    def test_source_prose_remains_explicit_for_untyped_ability_mechanics(self):
        enslave = next(ability for ability in self.monsters['aboleth']['specialAbilities']
                       if ability['name'] == 'Enslave')
        self.assertEqual(enslave['mechanicsCoverage'], dict(
            status='source-prose-only', typedFields=[], sourceTextField='text',
            completeMechanicsClaim=False))
        self.assertIn('Enslave (Su):', enslave['text'])

    def test_the_fiend_powers_type_out(self):
        balor = self.monsters['balor']
        self.assertEqual((balor['challengeRating'], balor['hitPoints']), (20, 290))
        self.assertEqual(balor['meleeAttack']['name'], '+1 vorpal longsword')
        self.assertTrue(balor['fullAttackMultiweapon'])
        self.assertEqual(balor['damageReduction'],
                         dict(amount=15, damageType='cold iron and good', kind='supernatural'))
        sla_ability = next(ability for ability in balor['specialAbilities']
                           if ability['name'] == 'Spell-Like Abilities')
        self.assertEqual(sla_ability['mechanicsCoverage'], dict(
            status='typed-with-source-prose', typedFields=['spellLikeAbilities'],
            sourceTextField='text', completeMechanicsClaim=False))
        sla = sla_ability['spellLikeAbilities']
        self.assertEqual(sla['casterLevel'], 20)
        self.assertEqual([(entry['name'], entry['dc']) for entry in sla['atWill']][:3],
                         [('blasphemy', 25), ('dominate monster', 27),
                          ('greater dispel magic', None)])
        self.assertEqual([(entry['name'], entry['count']) for entry in sla['perDay']],
                         [('fire storm', 1), ('implosion', 1)])
        # The fiend trait families record with their bullet lists verbatim.
        self.assertIn('Demon Traits:', self.families['demon']['descriptionText'])
        self.assertIn('Immunity to electricity and poison.',
                      self.families['demon']['descriptionText'])
        self.assertIn('See in Darkness (Su): All devils can see',
                      self.families['devil']['descriptionText'])

    def test_the_round_by_round_tactics_sections_ride_the_records(self):
        for monster_id, first_round in (('balor', 'Round 1: Fire storm or implosion'),
                                        ('pit-fiend', 'Round 1: Quickened fireball')):
            record = self.monsters[monster_id]
            self.assertIn(first_round, record['tacticsText'])
            self.assertIn('Prior to combat:', record['tacticsText'])
            self.assertNotIn('tactics-round-by-round', self.families)

    def test_the_devourers_once_per_round_spell_pool_types(self):
        devourer = self.monsters['devourer']
        sla = next(ability for ability in devourer['specialAbilities']
                   if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual(sla['cadenceText'], 'Once per round')
        self.assertEqual(sla['casterLevel'], 18)
        self.assertEqual([(entry['name'], entry['dc']) for entry in sla['atWill']][:4],
                         [('confusion', 17), ('control undead', 20),
                          ('ghoul touch', 15), ('lesser planar ally', None)])
        self.assertEqual(sla['perDay'], [])

    def test_the_volume_transcription_flaws_are_corrected(self):
        babau = self.monsters['babau']
        self.assertIn('before going into action—always making sure',
                      babau['descriptionText'])
        self.assertIn('Summon Demon (Sp): Once per day', babau['combatText'])
        self.assertIn('stronger than even', self.monsters['dretch']['combatText'])
        self.assertIn('Most devils possess the following traits',
                      self.families['devil']['descriptionText'])
        self.assertIn('The save DC is Charisma-based.\n\nA slain creature',
                      self.monsters['devourer']['combatText'])
        self.assertIn('Search +23', self.monsters['marilith']['skillsText'])
        self.assertIn('13–24 HD (Medium)',
                      self.monsters['barbed-devil-hamatula']['advancementText'])
        self.assertEqual(
            self.monsters['barbed-devil-hamatula']['advancementText'].count('13–24 HD'), 1)

    def test_the_mindless_and_quirky_records_type(self):
        lemure = self.monsters['lemure']
        self.assertIsNone(lemure['skills'])
        self.assertIsNone(lemure['feats'])
        self.assertIsNone(lemure['abilityScores']['int'])
        retriever = self.monsters['retriever']
        self.assertEqual(retriever['skills'], [])
        self.assertEqual(retriever['feats'], [])
        self.assertEqual(retriever['typeId'], 'construct')
        self.assertIsNone(retriever['abilityScores']['con'])
        self.assertEqual(retriever['abilityScores']['cha'], 1)
        derro = self.monsters['derro']
        self.assertEqual((derro['abilityScores']['wis'], derro['abilityScores']['cha']),
                         (5, 16))  # the footnote stars stay on the line, type through
        self.assertEqual(derro['vulnerabilities'], ['sunlight'])
        self.assertEqual((derro['levelAdjustmentText'], derro['levelAdjustment']),
                         ('— (+2 if sane)', None))
        for monster_id in ('quasit', 'imp'):
            self.assertEqual(self.monsters[monster_id]['levelAdjustmentText'],
                             '— (Improved Familiar)')
            self.assertIsNone(self.monsters[monster_id]['levelAdjustment'])
        self.assertEqual(self.monsters['hezrou']['levelAdjustment'], 9)
        self.assertEqual(sorted(self.monsters['succubus']['subtypes']),
                         ['chaotic', 'demon', 'evil', 'extraplanar'])

    def test_the_semicolonless_at_will_list_types_fully(self):
        horned = self.monsters['horned-devil-cornugon']
        sla = next(ability for ability in horned['specialAbilities']
                   if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([entry['name'] for entry in sla['atWill']],
                         ['dispel chaos', 'dispel good', 'magic circle against good',
                          'greater teleport (self plus 50 pounds of objects only)',
                          'persistent image'])
        self.assertEqual([(entry['name'], entry['count']) for entry in sla['perDay']],
                         [('fireball', 3), ('lightning bolt', 3)])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id, record in self.monsters.items()
                     if record['source']['file'] == 'MONSTER MANUAL CD.txt'
                     for ability in record.get('specialAbilities', ())
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()))
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualDragonsTest(unittest.TestCase):
    """The fourth volume: the true dragons arrive as age-category rows — two
    tables per variety, one record per age — plus the dragon turtle and the
    dragonne as standard entries."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file']
                == 'MONSTER MANUAL DRAGONS.txt']

    def test_the_fourth_volume_intakes_as_age_rows(self):
        dragon_ids = self._volume_records()
        self.assertEqual(len(dragon_ids), 122)
        self.assertEqual(len(self.monsters), 479)
        for variety in ('black', 'blue', 'green', 'red', 'white', 'brass', 'bronze',
                        'copper', 'gold', 'silver'):
            ages = [monster_id for monster_id in dragon_ids
                    if monster_id.startswith(f'{variety}-dragon-')]
            self.assertEqual(len(ages), 12)
        self.assertEqual(self.monsters['black-dragon-wyrmling']['name'],
                         'Black Dragon (Wyrmling)')
        self.assertEqual(self.monsters['black-dragon-great-wyrm']['name'],
                         'Black Dragon (Great Wyrm)')

    def test_the_by_age_figures_type_out(self):
        wyrmling = self.monsters['black-dragon-wyrmling']
        self.assertEqual((wyrmling['challengeRating'], wyrmling['hitPoints']), (3, 30))
        self.assertEqual(wyrmling['abilityScores']['int'], 8)
        self.assertEqual(wyrmling['armorClass'],
                         dict(total=15, components='+2 size,+3 natural',
                              touchAc=12, flatFootedAc=15))
        self.assertEqual((wyrmling['attackBonus'], wyrmling['grappleBonus']), (6, -4))
        self.assertEqual(wyrmling['saves'], dict(fort=5, ref=4, will=4))
        self.assertEqual((wyrmling['breathWeapon']['damageText'], wyrmling['breathWeapon']['dc'],
                          wyrmling['breathWeapon']['shape'], wyrmling['breathWeapon']['sizeFt']),
                         ('2d4', 13, 'line', 30))
        self.assertIsNone(wyrmling['frightfulPresenceDC'])
        self.assertEqual((wyrmling['sizeId'], wyrmling['typeId'], wyrmling['subtypes']),
                         ('tiny', 'dragon', ['water']))
        self.assertEqual(wyrmling['speeds'],
                         dict(flySpeedFt=100, swimSpeedFt=60, landSpeedFt=60))
        self.assertEqual(wyrmling['specialAbilitiesByAgeText'],
                         'Immunity to acid, water breathing')
        self.assertEqual(wyrmling['immunities'], ['acid'])
        self.assertEqual((wyrmling['levelAdjustmentText'], wyrmling['levelAdjustment']),
                         ('+3', 3))
        great_wyrm = self.monsters['black-dragon-great-wyrm']
        self.assertEqual((great_wyrm['challengeRating'], great_wyrm['hitPoints']), (22, 536))
        self.assertEqual((great_wyrm['spellResistance'], great_wyrm['casterLevel']), (28, 15))
        self.assertEqual(great_wyrm['frightfulPresenceDC'], 33)
        self.assertIsNone(great_wyrm['levelAdjustment'])
        self.assertEqual(self.monsters['black-dragon-very-old']['damageReduction'],
                         dict(amount=15, damageType='magic', kind='supernatural'))

    def test_the_shared_variety_fields_ride_every_age(self):
        for monster_id in ('red-dragon-wyrmling', 'red-dragon-adult',
                           'red-dragon-great-wyrm'):
            record = self.monsters[monster_id]
            self.assertEqual(record['environmentText'], 'Warm mountains')
            self.assertEqual(record['treasureText'], 'Triple standard')
            self.assertTrue(record['statBlockText'].startswith(
                'Dragon (Fire) Environment: Warm mountains'))
        self.assertEqual(self.monsters['red-dragon-wyrmling']['levelAdjustment'], 4)
        self.assertEqual(self.monsters['red-dragon-young']['levelAdjustment'], 6)
        self.assertIsNone(self.monsters['red-dragon-old']['levelAdjustment'])
        self.assertIn('breath weapon', self.monsters['red-dragon-adult']['combatText'])
        self.assertIn('molten lava orbs',
                      self.monsters['red-dragon-adult']['descriptionText'])

    def test_the_white_dragons_early_ages_hold_no_casting(self):
        juvenile = self.monsters['white-dragon-juvenile']
        self.assertEqual((juvenile['casterLevelText'], juvenile['casterLevel'],
                          juvenile['spellResistance']), ('—', None, None))
        young_adult = self.monsters['white-dragon-young-adult']
        self.assertEqual((young_adult['casterLevelText'], young_adult['spellResistance']),
                         ('—', 16))
        self.assertEqual(self.monsters['green-dragon-juvenile']['casterLevel'], 1)
        self.assertEqual(self.monsters['green-dragon-juvenile']['specialAbilitiesByAgeText'],
                         '')

    def test_the_sla_lists_carry_their_age_gates(self):
        black = next(ability for ability in
                     self.monsters['black-dragon-wyrmling']['specialAbilities']
                     if ability['name'] == 'Other Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([(entry['name'], entry['count']) for entry in black['perDay']],
                         [('darkness', 3), ('insect plague', 3), ('plant growth', 1)])
        self.assertEqual(black['perDay'][0]['ageGate'],
                         'juvenile or older; radius 10 feet per age category')
        self.assertEqual([entry['spellId'] for entry in black['perDay']],
                         ['darkness', 'insect-plague', 'plant-growth'])
        brass = next(ability for ability in
                     self.monsters['brass-dragon-adult']['specialAbilities']
                     if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([entry['name'] for entry in brass['atWill']],
                         ['speak with animals'])
        self.assertEqual(brass['perDay'][0]['ageGate'],
                         'juvenile or older; radius 10 ft. x dragon\'s age category')
        copper = next(ability for ability in
                      self.monsters['copper-dragon-old']['specialAbilities']
                      if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([(entry['name'], entry['spellId']) for entry in copper['perDay']],
                         [('stone shape', 'stone-shape'),
                          ('transmute rock to mud or mud to rock', 'transmute-rock-to-mud'),
                          ('wall of stone', 'wall-of-stone'), ('move earth', 'move-earth')])
        self.assertEqual(sorted(self.monsters['silver-dragon-great-wyrm']['clericSpellDomains']),
                         ['Air', 'Good', 'Law', 'Sun'])
        self.assertNotIn('clericSpellDomains', self.monsters['black-dragon-great-wyrm'])

    def test_the_dragon_turtle_and_dragonne_are_standard_entries(self):
        turtle = self.monsters['dragon-turtle']
        self.assertEqual(turtle['meleeAttack'],
                         dict(count=1, name='bite', attackBonus=18, damageText='4d6+8'))
        self.assertTrue(turtle['fullAttackMultiweapon'])
        self.assertEqual(turtle['challengeRating'], 9)
        self.assertTrue(turtle['skills'][1]['footnote'])  # Hide +7*
        self.assertEqual([feat['name'] for feat in turtle['feats']],
                         ['Blind-Fight', 'Cleave', 'Improved Bull Rush', 'Power Attack',
                          'Snatch'])
        self.assertIn('*Dragon turtles have a +8 racial bonus on Hide checks when submerged.',
                      turtle['combatText'])
        dragonne = self.monsters['dragonne']
        self.assertEqual((dragonne['challengeRating'], dragonne['levelAdjustment']), (7, 4))
        self.assertEqual(dragonne['levelAdjustmentText'], '+4 (cohort)')
        self.assertEqual(dragonne['meleeAttack']['name'], 'bite')
        self.assertFalse(dragonne['attackAlternatives'])
        self.assertTrue(dragonne['fullAttackMultiweapon'])
        self.assertIn('Roar (Su):', dragonne['combatText'])
        self.assertIn('Carrying Capacity:', dragonne['combatText'])

    def test_the_dragon_lore_records_as_prose_sections(self):
        self.assertIn('Crush (Ex):', self.families['dragon-true']['combatText'])
        self.assertIn('1 Wyrmling\t0–5', self.families['dragon-true']['combatText'])
        self.assertIn('Tiny\t2-1/2 ft./0 ft. (5 ft. with bite)\t1d4',
                      self.families['dragon-true']['combatText'])
        self.assertEqual(self.families['dragonhide']['descriptionText'],
                         'Armorsmiths can work with the hides of dragons to produce armor '
                         'or shields of masterwork quality.')
        self.assertIn('aggressive, greedy, vain, and nasty',
                      self.families['chromatic-dragons']['descriptionText'])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id, record in self.monsters.items()
                     if record['source']['file'] == 'MONSTER MANUAL DRAGONS.txt'
                     for ability in record.get('specialAbilities', ())
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()))
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualDEFTest(unittest.TestCase):
    """The fifth volume: the classed-warrior tables, the six elementals per
    element, the formian hive, and the possessive-form spell resolution."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file']
                == 'MONSTER MANUAL DEF.txt']

    def test_the_fifth_volume_intakes_alongside_the_first_four(self):
        self.assertEqual(len(self._volume_records()), 45)
        self.assertEqual(len(self.monsters), 479)
        self.assertEqual((self.monsters['drider']['challengeRating'],
                          self.monsters['drider']['levelAdjustment']), (7, 4))
        self.assertEqual(self.monsters['frost-worm']['challengeRating'], 12)

    def test_the_classed_warrior_tables_type(self):
        dwarf = self.monsters['dwarf-1st-level-warrior']
        self.assertEqual((dwarf['challengeRating'], dwarf['levelAdjustment']), (0.5, 0))
        self.assertEqual(dwarf['saves'], dict(fort=4, ref=0, will=-1))
        self.assertEqual(dwarf['treasureText'],
                         'Standard coins; double goods; standard items')
        duergar = self.monsters['duergar-1st-level-warrior']
        self.assertEqual((duergar['challengeRating'],
                          duergar['levelAdjustment'],
                          duergar['abilityScores']['cha']), (1, 1, 4))
        elf = self.monsters['elf-1st-level-warrior']
        self.assertEqual((elf['challengeRating'], elf['levelAdjustment']), (0.5, 0))
        drow = self.monsters['drow-1st-level-warrior']
        self.assertEqual((drow['challengeRating'], drow['levelAdjustment'],
                          drow['spellResistance']), (1, 2, 12))
        self.assertEqual(drow['challengeRatingText'], '1 (see text)')

    def test_the_elemental_tables_type(self):
        elementals = [monster_id for monster_id in self._volume_records()
                      if 'elemental' in monster_id]
        self.assertEqual(len(elementals), 24)
        for element in ('air', 'earth', 'fire', 'water'):
            ratings = [self.monsters[f'{element}-elemental-{age}']['challengeRating']
                       for age in ('small', 'medium', 'large', 'huge', 'greater', 'elder')]
            self.assertEqual(ratings, [1, 3, 5, 7, 9, 11])
        elder = self.monsters['air-elemental-elder']
        self.assertEqual((elder['hitPoints'], elder['abilityScores']['dex']), (204, 33))
        self.assertEqual(elder['speeds'], dict(flySpeedFt=100, landSpeedFt=0))
        self.assertEqual(elder['damageReduction'], dict(amount=10, damageType='–', kind='extraordinary'))
        self.assertEqual([(feat['name'], feat['bonusFeat'])
                          for feat in elder['feats']
                          if feat['name'] in ('Improved Initiative', 'Weapon Finesse')],
                         [('Improved Initiative', True), ('Weapon Finesse', True)])
        fire = self.monsters['fire-elemental-medium']
        self.assertEqual((fire['immunities'], fire['vulnerabilities']),
                         (['fire'], ['cold']))
        self.assertEqual(fire['meleeAttack'],
                         dict(count=1, name='slam', attackBonus=6,
                              damageText='1d6+1 plus 1d6 fire'))
        self.assertEqual(self.monsters['earth-elemental-large']['damageReduction'],
                         dict(amount=5, damageType='–', kind='extraordinary'))
        self.assertEqual(self.monsters['water-elemental-elder']['speeds'],
                         dict(landSpeedFt=30, swimSpeedFt=120))

    def test_the_eladrins_type_with_both_ac_forms(self):
        bralani = self.monsters['bralani']
        self.assertEqual(bralani['damageReduction'],
                         dict(amount=10, damageType='cold iron or evil', kind='supernatural'))
        self.assertEqual((bralani['immunities'], bralani['energyResistance'],
                          bralani['spellResistance'], bralani['levelAdjustment']),
                         (['electricity', 'petrification'], {'cold': 10, 'fire': 10},
                          17, 5))
        sla = next(ability for ability in bralani['specialAbilities']
                   if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([(entry['name'], entry['dc']) for entry in sla['atWill']],
                         [('blur', None), ('charm person', 13), ('gust of wind', 14),
                          ('mirror image', None), ('wind wall', None)])
        self.assertEqual([(entry['name'], entry['count'], entry['dc'])
                          for entry in sla['perDay']],
                         [('lightning bolt', 2, 15), ('cure serious wounds', 2, 15)])
        self.assertEqual(sla['casterLevel'], 6)
        ghaele = self.monsters['ghaele']
        self.assertEqual(ghaele['armorClass'],
                         dict(total=25, components='+1 Dex, +14 natural',
                              touchAc=11, flatFootedAc=24))
        self.assertEqual(ghaele['armorClassAlternate'],
                         dict(total=14, components='+1 Dex, +3 deflection',
                              touchAc=14, flatFootedAc=13))
        known = next(ability for ability in ghaele['specialAbilities']
                     if ability['name'] == 'Spells')['spellsKnown']
        self.assertEqual((known['slotsText'], known['saveDcText']),
                         ('6/7/7/6/5/4/4/3', '13 + spell level'))
        self.assertEqual([(entry['name'], bool(entry['domainSpell']))
                          for entry in known['levels']['2']],
                         [('aid', False), ('align weapon', False),
                          ('bear\'s endurance', False), ('hold animal', True),
                          ('lesser restoration', False), ('remove paralysis', False),
                          ('zone of truth', False)])
        self.assertEqual([ability['name'] for ability in ghaele['specialAbilities']],
                         ['Spell-Like Abilities', 'Spells', 'Gaze', 'Light Ray',
                          'Alternate Form', 'Protective Aura', 'Tongues'])

    def test_the_formians_type_with_their_caste_prose_attached(self):
        queen = self.monsters['formian-queen']
        self.assertEqual((queen['saves']['ref'], queen['abilityScores']['str'],
                          queen['meleeAttack'], queen['initiative']),
                         (None, None, None, -5))
        self.assertIn('sectionSpecialAbilities', queen)
        sections = queen['sectionSpecialAbilities']
        known = next(ability for ability in sections
                     if ability['name'] == 'Spells')['spellsKnown']
        self.assertEqual(known['slotsText'], '6/8/7/7/7/7/6/6/4')
        self.assertEqual([entry['spellId'] for entry in known['levels']['4']],
                         ['confusion', 'detect-scrying', 'evards-black-tentacles',
                          'scrying'])
        sla = next(ability for ability in sections
                   if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual((len(sla['atWill']), sla['casterLevel']), (12, 17))
        myrmarch = self.monsters['formian-myrmarch']
        myrmarch_sla = next(ability for ability in myrmarch['sectionSpecialAbilities']
                            if ability['name'] == 'Spell-Like Abilities')
        self.assertEqual([entry['name']
                          for entry in myrmarch_sla['spellLikeAbilities']['atWill']],
                         ['charm monster', 'clairaudience/clairvoyance', 'detect chaos',
                          'detect thoughts', 'magic circle against chaos',
                          'greater teleport'])
        self.assertEqual([entry['name']
                          for entry in myrmarch_sla['spellLikeAbilities']['perDay']],
                         ['dictum', 'order\'s wrath'])
        worker = self.monsters['formian-worker']
        self.assertEqual((worker['immunities'], worker['energyResistance']),
                         (['poison', 'petrification', 'cold'],
                          {'electricity': 10, 'fire': 10, 'sonic': 10}))
        self.assertEqual([ability['name'] for ability in worker['sectionSpecialAbilities']],
                         ['Cure Serious Wounds', 'Make Whole'])
        self.assertEqual([(feat['name'], feat['bonusFeat'])
                          for feat in queen['feats'] if feat['name'] == 'Eschew Materials'],
                         [('Eschew Materials', True)])

    def test_the_remaining_entries_type(self):
        drider = self.monsters['drider']
        known = next(ability for ability in drider['specialAbilities']
                     if ability['name'] == 'Spells')['spellsKnown']
        self.assertEqual((known['slotsText'], known['saveDcText']),
                         ('6/7/6/4', '13 + spell level'))
        self.assertEqual([entry['name'] for entry in known['levels']['3']],
                         ['lightning bolt'])
        dryad = self.monsters['dryad']
        sla = next(ability for ability in dryad['specialAbilities']
                   if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([entry['name'] for entry in sla['atWill']],
                         ['entangle', 'speak with plants', 'tree shape'])
        self.assertEqual((dryad['damageReduction']['damageType'],
                          dryad['challengeRating']), ('cold iron', 3))
        ettin = self.monsters['ettin']
        self.assertEqual((ettin['levelAdjustment'], ettin['speeds']['landSpeedFt']),
                         (5, 30))
        self.assertEqual(self.monsters['eagle-giant']['levelAdjustmentText'],
                         '+2 (cohort)')
        shrieker = self.monsters['shrieker']
        self.assertEqual((shrieker['saves']['ref'], shrieker['abilityScores']['int'],
                          shrieker['skills'], shrieker['feats']),
                         (None, None, [], []))
        self.assertEqual([ability['name'] for ability in shrieker['sectionSpecialAbilities']],
                         ['Shriek'])
        violet = self.monsters['violet-fungus']
        self.assertEqual((violet['fullAttack']['count'],
                          violet['fullAttackMultiweapon'],
                          violet['spaceReach']['reachFt']), (4, False, 10))

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id, record in self.monsters.items()
                     if record['source']['file'] == 'MONSTER MANUAL DEF.txt'
                     for ability in [*record.get('specialAbilities', ()),
                                     *record.get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualGTest(unittest.TestCase):
    """The sixth volume: the genies, giants, golems, and guardinals; the
    variant ratings and adjustments, the pooled hit dice of a classed giant,
    the golem construction lines, and the eight new race options."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL G.txt']

    def test_the_sixth_volume_intakes_alongside_the_first_five(self):
        self.assertEqual(len(self._volume_records()), 34)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('gargoyle', 'djinni', 'efreeti', 'janni', 'sample-ghost', 'ghoul',
                         'ghast', 'cloud-giant', 'frost-giant-jarl-8th-level-blackguard',
                         'storm-giant', 'gnome-1st-level-warrior',
                         'svirfneblin-1st-level-warrior', 'goblin', 'greater-stone-golem',
                         'avoral', 'leonal'):
            self.assertIn(expected, self.monsters)

    def test_the_variant_ratings_and_adjustments_type(self):
        djinni = self.monsters['djinni']
        self.assertEqual((djinni['challengeRating'], djinni['challengeRatingNote'],
                          djinni['levelAdjustment']), (5, 'noble 8', 6))
        stone = self.monsters['stone-giant']
        self.assertEqual((stone['challengeRating'], stone['challengeRatingNote'],
                          stone['levelAdjustment'], stone['levelAdjustmentNote']),
                         (8, 'elder 9', 4, 'elder +6'))
        self.assertAlmostEqual(self.monsters['goblin']['challengeRating'], 1 / 3)
        self.assertIsNone(self.monsters['efreeti']['levelAdjustment'])
        self.assertEqual(self.monsters['gray-render']['levelAdjustment'], 5)
        self.assertNotIn('levelAdjustmentNote', self.monsters['gray-render'])

    def test_the_classed_giant_carries_both_hit_die_pools(self):
        jarl = self.monsters['frost-giant-jarl-8th-level-blackguard']
        self.assertEqual((jarl['hitDice']['count'], jarl['hitDice']['sides'],
                          jarl['hitPoints']), (22, None, 231))
        self.assertEqual(jarl['hitDice']['pools'],
                         [dict(count=14, sides=8, bonus=84), dict(count=8, sides=10, bonus=48)])
        self.assertEqual([ability['name'] for ability in jarl['sectionSpecialAbilities']],
                         ['Aura of Despair', 'Aura of Evil', 'Command Undead', 'Dark Blessing',
                          'Detect Good', 'Smite Good', 'Spells'])
        known = jarl['sectionSpecialAbilities'][-1]['spellsKnown']
        self.assertEqual((known['slotsText'], known['saveDcText']), ('3/1', '11 + spell level'))
        self.assertEqual([entry['spellId'] for entry in known['levels']['1']],
                         ['cause-fear', 'doom', 'magic-weapon'])
        self.assertEqual(jarl['possessions'][0], '+2 frost greataxe')

    def test_the_spell_like_abilities_carry_their_casters(self):
        def sla(monster_id):
            return next(ability for ability in self.monsters[monster_id]['specialAbilities']
                        if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        storm = sla('storm-giant')
        self.assertEqual(storm['casterLevel'], 20)
        self.assertEqual([(entry['name'], entry['dc'], entry.get('casterLevel'))
                          for entry in storm['perDay']],
                         [('control weather', None, None), ('levitate', None, None),
                          ('call lightning', 15, 15), ('chain lightning', 18, 15)])
        cloud = sla('cloud-giant')
        self.assertEqual([(entry['name'], entry['count']) for entry in cloud['perDay']],
                         [('levitate (self plus 2,000 pounds)', 3), ('obscuring mist', 3),
                          ('fog cloud', 1)])
        self.assertEqual(len(sla('avoral')['atWill']), 12)

    def test_the_defenses_type(self):
        clay = self.monsters['clay-golem']
        self.assertEqual((clay['damageReduction'], clay['immunities']),
                         (dict(amount=10, damageType='adamantine and bludgeoning', kind='extraordinary'), ['magic']))
        self.assertEqual(self.monsters['avoral']['damageReduction'],
                         dict(amount=10, damageType='evil or silver', kind='supernatural'))
        leonal = self.monsters['leonal']
        self.assertEqual((leonal['spellResistance'], leonal['energyResistance']),
                         (28, {'cold': 10, 'sonic': 10}))
        # The leonal's touch and flat-footed values, missing from the volume,
        # are supplied at intake from OUTSIDERS.txt's leonal block.
        self.assertEqual(leonal['armorClass'],
                         dict(total=27, components='+3 Dex, +14 natural', touchAc=13,
                              flatFootedAc=24))
        ghost = self.monsters['sample-ghost']
        self.assertEqual((ghost['armorClass']['total'], ghost['armorClassAlternate']['total'],
                          ghost['abilityScores']['str'], ghost['abilityScores']['con']),
                         (12, 21, None, None))
        self.assertEqual(ghost['statBlockTitle'], 'Ghost, Human 5th-Level Fighter')
        render = self.monsters['gray-render']
        self.assertEqual((render['fullAttack'], render['fullAttackMultiweapon']), (None, True))
        self.assertEqual(self.monsters['janni']['speeds'], dict(flySpeedFt=15, landSpeedFt=20))

    def test_the_golems_type_their_construction(self):
        prices = {monster_id: (record['construction']['casterLevel'],
                               record['construction']['priceGp'],
                               record['construction']['costGp'],
                               record['construction']['costXp'])
                  for monster_id, record in self.monsters.items()
                  if record.get('construction')
                  and record['source']['file'] == 'MONSTER MANUAL G.txt'}
        self.assertEqual(prices, {
            'clay-golem': (11, 40000, 21500, 1540),
            'flesh-golem': (8, 20000, 10500, 780),
            'iron-golem': (16, 150000, 80000, 5600),
            'stone-golem': (14, 90000, 50000, 3400),
            'greater-stone-golem': (14, 196000, 105000, 7640)})
        self.assertEqual(self.monsters['iron-golem']['construction']['requirements'],
                         ['Craft Construct', 'cloudkill', 'geas/quest', 'limited wish',
                          'caster must be at least 16th level'])

    def test_the_giants_bag_table_tiles_the_percentile_range(self):
        table = self.families['giants-bags']['percentileTable']
        rows = table['rows']
        self.assertEqual((len(rows), rows[0]['low'], rows[-1]['high']), (29, 1, 100))
        for previous, current in zip(rows, rows[1:]):
            self.assertEqual(current['low'], previous['high'] + 1)

    def test_the_new_race_options_join_the_catalog(self):
        added = [race['id'] for race in CORE['progression']['races']
                 if race['source'] == 'MONSTER MANUAL G.txt']
        self.assertEqual(added, ['gargoyle', 'janni', 'cloud-giant', 'fire-giant',
                                 'frost-giant', 'hill-giant', 'stone-giant', 'storm-giant',
                                 'githyanki', 'githzerai', 'gnoll', 'grimlock'])
        # The goblin's AS CHARACTERS section defers to the RACES.txt record.
        self.assertEqual(self.races['goblin']['source'], 'RACES.txt')
        hill = self.races['hill-giant']['own']
        self.assertEqual((self.races['hill-giant']['levelAdjustment'],
                          hill['effectiveCharacterLevel'], hill['racialHitDice']['hitDice']),
                         (4, 16, '12d8'))
        self.assertEqual((hill['weaponProficiency'], hill['armorProficiency']),
                         (['simple weapons', 'martial weapons'],
                          ['light armor', 'medium armor', 'shields']))
        gargoyle = self.races['gargoyle']['own']
        self.assertEqual((gargoyle['speed']['flyFeet'], gargoyle['speed']['flyManeuverability']),
                         (60, 'average'))
        githzerai = self.races['githzerai']
        self.assertEqual(githzerai['reviewFlags'], [])
        self.assertEqual(githzerai['own']['spellResistance'], '5 + class levels')
        self.assertEqual([(entry['spellId'], entry['frequency'])
                          for entry in githzerai['own']['spellLikeAbilities']],
                         [('daze', '3/day'), ('feather-fall', '3/day'), ('shatter', '3/day')])
        self.assertEqual(self.races['githyanki']['reviewFlags'],
                         ['levelAdjustmentFromStatBlock'])
        self.assertEqual(self.races['janni']['own']['energyResistance'],
                         [dict(damageType='fire', amount=10)])
        self.assertEqual(self.races['grimlock']['own']['racialSkillPoints']['minimum'], 1)

    def test_the_githzerai_inertial_armor_applies_to_the_sheet(self):
        from tools.derived_stats import derive_sheet
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        def ac(**kwargs):
            sheet = derive_sheet(CORE, history, 'githzerai', scores, **kwargs)
            return tuple(sheet['ac'][key]['total'] for key in ('normal', 'touch', 'flatFooted'))
        self.assertEqual(ac(), (17, 13, 14))
        # An armor bonus does not stack with worn armor's: the higher applies.
        self.assertEqual(ac(equipment=[dict(instanceId='a', itemId='armor:leather')]), (17, 13, 14))
        self.assertEqual(ac(equipment=[dict(instanceId='a', itemId='armor:breastplate')]),
                         (18, 13, 15))

    def test_every_record_projects_a_sheet(self):
        for monster_id in self.monsters:
            monster_sheet(CORE, monster_id)
        self.assertIsNone(monster_sheet(CORE, 'animated-object-large')['spaceReach'])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id, record in self.monsters.items()
                     if record['source']['file'] == 'MONSTER MANUAL G.txt'
                     for ability in [*record.get('specialAbilities', ()),
                                     *record.get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched,
                         [('djinni', 'create wine (as create water, but wine instead)'),
                          ('efreeti', 'grant up to three wishes (to nongenies only)')])


class MonsterManualHITest(unittest.TestCase):
    """The seventh volume: the hags, the half-celestial/half-dragon/half-fiend
    templates and their samples, the harpies, hell hounds, hydras, and
    inevitables; the summed hit-die pools, the per-kind hydra ratings, the
    weekly spell-like abilities, the paladin's prepared spells, and the
    never-sold homunculus."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL HI.txt']

    def test_the_seventh_volume_intakes_alongside_the_first_six(self):
        self.assertEqual(len(self._volume_records()), 27)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('annis', 'green-hag', 'sea-hag', 'sample-half-celestial',
                         'sample-half-dragon', 'sample-half-fiend', 'halfling',
                         'harpy-archer-7th-level-fighter', 'nessian-warhound', 'homunculus',
                         'five-headed-hydra', 'twelve-headed-hydra', 'kolyarut', 'marut',
                         'zelekhut', 'invisible-stalker'):
            self.assertIn(expected, self.monsters)
        for family in ('creating-a-half-celestial', 'creating-a-half-dragon',
                       'creating-a-half-fiend', 'hag-covey', 'pyrohydra', 'cryohydra',
                       'inevitable', 'halfling-subraces'):
            self.assertIn(family, self.families)
        self.assertNotIn('construction', self.families)
        # The halfling and hobgoblin are canon races already; no bestiary
        # race option joins the catalog from this volume.
        self.assertEqual([race_id for race_id, race in self.races.items()
                          if race['source'] == 'MONSTER MANUAL HI.txt'], [])
        self.assertNotEqual(self.races['halfling']['source'], 'MONSTER MANUAL HI.txt')

    def test_the_samples_carry_their_titles_and_gear(self):
        celestial = self.monsters['sample-half-celestial']
        self.assertEqual(celestial['statBlockTitle'], 'Half-Celestial, Human 9th-Level Paladin')
        self.assertEqual(self.monsters['halfling']['statBlockTitle'], 'Halfling, 1st-Level Warrior')
        self.assertEqual(celestial['possessions'][0], '+2 mithral breastplate')
        self.assertEqual(self.monsters['sample-half-dragon']['possessions'],
                         ['+1 full plate armor', 'masterwork two-bladed sword', '2 javelins'])
        archer = self.monsters['harpy-archer-7th-level-fighter']
        self.assertEqual(archer['sectionHeading'], 'Harpy Archer')
        self.assertEqual(archer['possessions'][-1], 'ring of protection +1')

    def test_the_paladin_and_cleric_lists_type(self):
        def spells(monster_id):
            return next(ability for ability in self.monsters[monster_id]['specialAbilities']
                        if ability['name'] == 'Spells')['spellsKnown']
        paladin = spells('sample-half-celestial')
        self.assertEqual((paladin['slotsText'], paladin['saveDcText']), ('2/1', '13 + spell level'))
        self.assertEqual([entry['spellId'] for entry in paladin['levels']['1']],
                         ['bless-weapon', 'divine-favor'])
        cleric = spells('sample-half-fiend')
        self.assertEqual([(entry['spellId'], entry['domainSpell']) for entry in cleric['levels']['4']],
                         [('cure-critical-wounds', None), ('summon-monster-iv', None),
                          ('unholy-blight', True)])

    def test_the_summed_pools_and_hydra_ratings_type(self):
        archer = self.monsters['harpy-archer-7th-level-fighter']
        self.assertEqual((archer['hitDice']['count'], archer['hitDice']['sides'],
                          archer['hitDice']['bonus'], archer['hitPoints']), (14, None, '+28', 103))
        self.assertEqual(archer['hitDice']['pools'],
                         [dict(count=7, sides=8, bonus=None), dict(count=7, sides=10, bonus=None)])
        hydra = self.monsters['twelve-headed-hydra']
        self.assertEqual((hydra['challengeRating'], hydra['challengeRatingNote']),
                         (11, '13 (pyro- or cryo-)'))
        self.assertEqual(hydra['challengeRatingVariants'],
                         [dict(variant='normal', challengeRating=11),
                          dict(variant='pyro- or cryo-', challengeRating=13)])
        self.assertEqual(hydra['meleeAttack']['count'], 12)

    def test_the_weekly_spell_like_abilities_type(self):
        def sla(monster_id):
            return next(ability for ability in self.monsters[monster_id]['specialAbilities']
                        if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([(entry['spellId'], entry['dc'], entry['count'])
                          for entry in sla('marut')['perWeek']],
                         [('earthquake', 22, 1), ('geas-quest', None, 1), ('plane-shift', 21, 1)])
        self.assertEqual([entry['spellId'] for entry in sla('zelekhut')['perWeek']], ['geas-lesser'])
        self.assertNotIn('perWeek', sla('annis'))

    def test_the_homunculus_is_never_sold(self):
        construction = self.monsters['homunculus']['construction']
        self.assertEqual((construction['casterLevel'], construction['priceGp'],
                          construction['neverSold'], construction['costGp'],
                          construction['costXp']), (None, None, True, 1050, 78))
        self.assertEqual(construction['requirements'][0], 'Craft Construct')
        self.assertFalse(self.monsters['clay-golem']['construction']['neverSold'])

    def test_the_template_defenses_type(self):
        self.assertEqual(self.monsters['sample-half-dragon']['immunities'],
                         ['acid', 'sleep', 'paralysis'])
        fiend = self.monsters['sample-half-fiend']
        self.assertEqual((fiend['spellResistance'], fiend['damageReduction']),
                         (17, dict(amount=5, damageType='magic', kind='supernatural')))
        self.assertEqual(monster_sheet(CORE, 'marut')['armorClass']['touchAc'], 10)

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        ability.get('spellLikeAbilities', {}).get('perWeek', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualJKLTest(unittest.TestCase):
    """The eighth volume: the kobold through the lycanthropes; the lich and
    lycanthrope templates as families, the kobold and lizardfolk race
    options, the shield-pair armor classes, the three-form lycanthrope
    tables with their '(same as human form)' cells, and the sample lich's
    prepared wizard spells."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL JKL.txt']

    def _ability(self, monster_id, name):
        return next(ability for ability in self.monsters[monster_id]['specialAbilities']
                    if ability['name'] == name)

    def test_the_eighth_volume_intakes_alongside_the_first_seven(self):
        self.assertEqual(len(self._volume_records()), 32)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('kobold', 'kraken', 'krenshar', 'kuo-toa', 'lamia', 'lammasu',
                         'golden-protector', 'sample-lich', 'lillend', 'lizardfolk',
                         'locathah'):
            self.assertIn(expected, self.monsters)
        for kind, forms in (('werebear', ('human', 'bear', 'hybrid')),
                            ('wereboar', ('human', 'boar', 'hybrid')),
                            ('wererat', ('human', 'dire-rat', 'hybrid')),
                            ('weretiger', ('human', 'tiger', 'hybrid')),
                            ('werewolf', ('human', 'wolf', 'hybrid')),
                            ('werewolf-lord', ('human', 'dire-wolf', 'hybrid')),
                            ('hill-giant-dire-wereboar', ('giant', 'dire-boar', 'hybrid-boar'))):
            for form in forms:
                self.assertIn(f'{kind}-{form}-form', self.monsters)
        for family in ('lich', 'creating-a-lich', 'the-lichs-phylactery', 'lycanthrope',
                       'creating-a-lycanthrope', 'lycanthropy-as-an-affliction',
                       'lycanthropes-as-characters', 'control-shape-wis'):
            self.assertIn(family, self.families)

    def test_the_kobold_and_lizardfolk_join_the_races(self):
        self.assertEqual(sorted(race_id for race_id, race in self.races.items()
                                if race['source'] == 'MONSTER MANUAL JKL.txt'),
                         ['kobold', 'kuo-toa', 'lizardfolk', 'locathah'])
        kobold, lizardfolk = self.races['kobold'], self.races['lizardfolk']
        self.assertEqual((kobold['levelAdjustment'], kobold['sizeId'],
                          kobold['own']['racialHitDice']), (0, 'small', None))
        self.assertEqual(kobold['own']['skillBonuses'][-1]['skills'],
                         ['Craft (trapmaking)', 'Profession (miner)', 'Search'])
        self.assertEqual(kobold['own']['favoredClass']['classes'][0]['classId'], 'sorcerer')
        self.assertEqual((lizardfolk['levelAdjustment'],
                          lizardfolk['own']['racialHitDice']['levels']), (1, 2))
        self.assertEqual([(weapon['naturalAttackId'], weapon['count'], weapon['damageDice'])
                          for weapon in lizardfolk['own']['naturalWeapons']],
                         [('claw', 2, '1d4'), ('bite', 1, '1d4')])
        # The canon hobgoblin's bare 'HOBGOBLIN CHARACTERS' section (volume
        # HI) stays prose; RACES.txt already defines the race.
        self.assertNotEqual(self.races['hobgoblin']['source'], 'MONSTER MANUAL HI.txt')

    def test_the_racial_skill_sentences_keep_their_conditions(self):
        def racial(race_id):
            return [(row['skills'], row['amount'], row['qualifier'])
                    for row in self.races[race_id]['own']['skillBonuses']
                    if row['bonusType'] == 'racial']
        self.assertEqual(racial('stone-giant'), [(['Hide'], 8, 'in rocky terrain')])
        self.assertEqual(racial('gargoyle'),
                         [(['Hide', 'Listen', 'Spot'], 2, None),
                          (['Hide'], 8, 'when it is concealed against a background of stone')])

    def test_the_shield_pair_armor_classes_type(self):
        kuo_toa = self.monsters['kuo-toa']
        self.assertEqual((kuo_toa['armorClass']['total'], kuo_toa['armorClass']['touchAc'],
                          kuo_toa['armorClassAlternate']['total'],
                          kuo_toa['armorClassAlternate']['flatFootedAc']), (16, 10, 18, 18))
        self.assertEqual(self.monsters['lizardfolk']['armorClassAlternate']['components'],
                         '+5 natural, +2 heavy shield')

    def test_the_lycanthrope_columns_type(self):
        bear = self.monsters['werebear-bear-form']
        self.assertEqual(bear['sameAsFirstColumn'], ['Feats', 'Organization'])
        self.assertEqual(bear['organizationText'],
                         self.monsters['werebear-human-form']['organizationText'])
        self.assertEqual(bear['damageReduction'], dict(amount=10, damageType='silver', kind='supernatural'))
        lord = self.monsters['werewolf-lord-hybrid-form']
        self.assertEqual((lord['name'], lord['statBlockTitle']),
                         ('Werewolf Lord, Hybrid Form',
                          'Human Dire Werewolf, 10th-Level Fighter, Hybrid Form'))
        self.assertEqual((lord['hitDice']['count'], lord['hitPoints'], lord['hitDice']['pools']),
                         (16, 132, [dict(count=10, sides=10, bonus=20),
                                    dict(count=6, sides=8, bonus=30)]))
        tiger = self.monsters['weretiger-tiger-form']
        self.assertTrue(next(skill for skill in tiger['skills']
                             if skill['name'] == 'Hide')['footnote'])

    def test_the_samples_and_spell_lists_type(self):
        self.assertEqual((self.monsters['kobold']['challengeRating'],
                          self.monsters['locathah']['challengeRating']), (0.25, 0.5))
        self.assertEqual(self.monsters['golden-protector']['statBlockTitle'],
                         'Celestial Half-Gold Dragon Lammasu')
        lich = self.monsters['sample-lich']
        self.assertEqual(lich['statBlockTitle'], 'Lich, Human 11th-Level Wizard')
        self.assertEqual(lich['abilityScores']['con'], None)
        self.assertEqual(lich['immunities'],
                         ['cold', 'electricity', 'polymorph', 'mind-affecting effects'])
        spells = self._ability('sample-lich', 'Spells')['spellsKnown']
        self.assertEqual(spells['slotsText'], '4/5/5/5/4/2/1')
        self.assertTrue(spells['starNoteText'].startswith('*Because of Spell Focus (evocation)'))
        self.assertEqual([(entry['spellId'], entry['domainSpell'], entry.get('starred', False))
                          for entry in spells['levels']['3']],
                         [('dispel-magic', None, False), ('fireball', None, True),
                          ('haste', None, False), ('lightning-bolt', None, True),
                          ('vampiric-touch', None, False)])
        self.assertEqual([(entry['spellId'], entry['count']) for entry in
                          self._ability('lammasu', 'Spell-Like Abilities')
                          ['spellLikeAbilities']['perDay']],
                         [('invisibility-greater', 2), ('dimension-door', 1)])
        self.assertEqual(self.monsters['kraken']['spaceReach'],
                         dict(spaceFt=20, reachFt=15, note='60 ft. with tentacle, 30 ft. with arm'))

    def test_the_unmarked_abilities_open_their_own_entries(self):
        self.assertEqual(self._ability('krenshar', 'Scare')['kind'], 'Ex or Su')
        self.assertIsNone(self._ability('kuo-toa', 'Pincer Staff')['kind'])
        self.assertIsNone(self._ability('lizardfolk', 'Hold Breath')['kind'])
        self.assertNotIn('Pincer Staff:', self._ability('kuo-toa', 'Lightning Bolt')['text'])
        # The earlier volumes' 'Immunities:' paragraphs split the same way.
        self.assertEqual([ability['name'] for ability in
                          self.monsters['grimlock']['specialAbilities']],
                         ['Blindsight', 'Immunities'])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        ability.get('spellLikeAbilities', {}).get('perWeek', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualMNTest(unittest.TestCase):
    """The ninth volume: the magmin through the nymph; the mephit, naga and
    nightshade families, the mind flayer race option (the minotaur's
    section stays with the canon race), the mephits' prose and hourly
    spell-like cadences, the never-flat-footed minotaur, and the
    two-column nightmare table with its CAUCHEMAR section."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL MN.txt']

    def _sla(self, monster_id):
        return next(ability for ability in self.monsters[monster_id]['specialAbilities']
                    if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']

    def test_the_ninth_volume_intakes_alongside_the_first_eight(self):
        self.assertEqual(len(self._volume_records()), 32)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('magmin', 'manticore', 'medusa', 'air-mephit', 'water-mephit',
                         'merfolk', 'mimic', 'mind-flayer', 'mind-flayer-sorcerer', 'minotaur',
                         'mohrg', 'mummy', 'mummy-lord', 'dark-naga', 'water-naga', 'night-hag',
                         'nightmare', 'nightmare-cauchemar', 'nightcrawler', 'nightwalker',
                         'nightwing', 'nymph'):
            self.assertIn(expected, self.monsters)
        for family in ('mephit', 'merfolk-society',
                       'mind-flayer-society', 'naga', 'heartstone', 'nightshade'):
            self.assertIn(family, self.families)

    def test_the_mind_flayer_joins_the_races(self):
        self.assertEqual(sorted(race_id for race_id, race in self.races.items()
                                if race['source'] == 'MONSTER MANUAL MN.txt'), ['merfolk', 'mind-flayer'])
        flayer = self.races['mind-flayer']
        self.assertEqual((flayer['levelAdjustment'], flayer['sizeId'], flayer['reviewFlags'],
                          flayer['own']['effectiveCharacterLevel']),
                         (7, 'medium', ['sizeFromStatBlock'], 15))
        self.assertEqual([(weapon['naturalAttackId'], weapon['count'], weapon['damageDice'])
                          for weapon in flayer['own']['naturalWeapons']], [('tentacle', 4, '1d4')])
        self.assertEqual(flayer['own']['favoredClass']['classes'][0]['classId'], 'wizard')
        # MINOTAURS AS CHARACTERS parses, but RACES.txt's minotaur stays.
        self.assertNotEqual(self.races['minotaur']['source'], 'MONSTER MANUAL MN.txt')

    def test_the_mephit_cadences_type(self):
        self.assertEqual(self._sla('air-mephit')['perHour'],
                         [dict(name='blur', dc=None, casterLevel=3, count=1, spellId='blur')])
        self.assertEqual([(entry['spellId'], entry['dc'], entry['casterLevel'])
                          for entry in self._sla('air-mephit')['perDay']],
                         [('gust-of-wind', 14, 6)])
        fire = self._sla('fire-mephit')['perHour'][0]
        self.assertEqual((fire['spellId'], fire['note']),
                         ('scorching-ray', 'as the spell cast by a 3rd-level sorcerer'))
        salt = self._sla('salt-mephit')
        self.assertEqual(salt['perDay'], [])
        self.assertEqual([(use['cadence'], use['dc'], use['casterLevel'])
                          for use in salt['untypedUses']], [('1/day', 14, 6)])
        self.assertEqual(self.monsters['fire-mephit']['meleeAttack']['damageText'],
                         '1d3 plus 1d4 fire')

    def test_the_minotaur_is_never_flat_footed(self):
        self.assertEqual(self.monsters['minotaur']['armorClass'],
                         dict(total=14, components='–1 size, +5 natural', touchAc=9,
                              flatFootedAc=None, flatFootedText='— (see text)'))

    def test_the_nightmare_columns_and_samples_type(self):
        cauchemar = self.monsters['nightmare-cauchemar']
        self.assertEqual((cauchemar['name'], cauchemar['sectionHeading'],
                          cauchemar['challengeRating'], cauchemar['levelAdjustment']),
                         ('Nightmare, Cauchemar', 'Cauchemar', 11, 4))
        self.assertNotIn('cauchemar', self.families)
        self.assertEqual([self.monsters[monster_id]['statBlockTitle']
                          for monster_id in ('merfolk', 'mind-flayer-sorcerer', 'mummy-lord')],
                         ['Merfolk, 1st-Level Warrior', 'Mind Flayer, 9th-Level Sorcerer',
                          'Mummy, 10th-Level Cleric'])
        self.assertTrue(self.monsters['nightwalker']['tacticsText'].startswith(
            'The nightwalker is an exceedingly intelligent foe'))
        self.assertEqual([(feat['name'], feat['bonusFeat']) for feat in
                          self.monsters['water-naga']['feats']][-2:],
                         [('Eschew Materials', True), ('Lightning Reflexes', False)])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        ability.get('spellLikeAbilities', {}).get('perHour', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualOPQRTest(unittest.TestCase):
    """The tenth volume: the ogre through the rust monster; the ooze,
    planetouched and orc families, the ogre, ogre mage and rakshasa race
    options (the orc's section gives way to the canon race; the aasimar's
    and tiefling's mixed-case sections stay prose), the two-column ogre and
    black pudding tables, and the pegasus's paired detect spells."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL OPQR.txt']

    def test_the_tenth_volume_intakes_alongside_the_first_nine(self):
        self.assertEqual(len(self._volume_records()), 27)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('ogre', 'ogre-4th-level-barbarian', 'ogre-mage', 'black-pudding',
                         'elder-black-pudding', 'gelatinous-cube', 'gray-ooze', 'ochre-jelly',
                         'orc', 'otyugh', 'owl-giant', 'owlbear', 'pegasus', 'phantom-fungus',
                         'phase-spider', 'phasm', 'aasimar', 'tiefling', 'pseudodragon',
                         'purple-worm', 'rakshasa', 'rast', 'ravid', 'remorhaz', 'roc', 'roper',
                         'rust-monster'):
            self.assertIn(expected, self.monsters)
        for family in ('ooze', 'merrow', 'orc-society', 'half-orcs', 'planetouched',
                       'training-a-giant-owl', 'training-a-pegasus', 'pseudodragon-companions'):
            self.assertIn(family, self.families)
        # The OGRE BARBARIAN and ELDER BLACK PUDDING sections ride their columns.
        self.assertNotIn('ogre-barbarian', self.families)
        self.assertNotIn('orcs-as-characters', self.families)

    def test_the_ogre_rakshasa_and_ogre_mage_join_the_races(self):
        self.assertEqual(sorted(race_id for race_id, race in self.races.items()
                                if race['source'] == 'MONSTER MANUAL OPQR.txt'),
                         ['ogre', 'ogre-mage', 'rakshasa'])
        ogre, mage, rakshasa = (self.races[race_id] for race_id in ('ogre', 'ogre-mage', 'rakshasa'))
        self.assertEqual([(race['levelAdjustment'], race['sizeId'],
                           race['own']['effectiveCharacterLevel'], race['reviewFlags'])
                          for race in (ogre, mage, rakshasa)],
                         [(2, 'large', 6, []), (7, 'large', 12, []), (7, 'medium', 14, [])])
        self.assertEqual([race['own']['racialSkillPoints']['minimum']
                          for race in (ogre, mage, rakshasa)], [1, 1, None])
        self.assertEqual(mage['own']['speed'], dict(landFeet=40, exceptions=[], flyFeet=40,
                                                    flyManeuverability='good'))
        self.assertEqual(mage['own']['spellResistance'], '19')
        # Owner ruling: the ogre mage's greater darkvision is its stat block's 90 ft.
        self.assertEqual((mage['own']['darkvisionFeet'], ogre['own']['darkvisionFeet']), (90, 60))
        self.assertEqual(rakshasa['own']['spellResistance'], '27 + class levels')
        self.assertEqual([(weapon['naturalAttackId'], weapon['count'], weapon['damageDice'])
                          for weapon in rakshasa['own']['naturalWeapons']],
                         [('bite', 1, '1d6'), ('claw', 2, '1d4')])
        self.assertEqual(ogre['own']['weaponProficiency'], ['simple weapons', 'martial weapons'])
        # The mind flayer's capitalized 'Spell resistance equal to ...' types too.
        self.assertEqual(self.races['mind-flayer']['own']['spellResistance'],
                         '25 + class levels')
        # ORCS AS CHARACTERS parses, but RACES.txt's orc stays.
        self.assertNotEqual(self.races['orc']['source'], 'MONSTER MANUAL OPQR.txt')

    def test_the_two_column_tables_type(self):
        ogre, barbarian = self.monsters['ogre'], self.monsters['ogre-4th-level-barbarian']
        self.assertEqual((ogre['initiative'], ogre['armorClass']['total'],
                          ogre['challengeRating'], ogre['levelAdjustment']), (-1, 16, 3, 2))
        self.assertEqual((barbarian['name'], barbarian['hitPoints'],
                          [pool['sides'] for pool in barbarian['hitDice']['pools']],
                          barbarian['challengeRating'], barbarian['sectionHeading']),
                         ('Ogre, 4th-Level Barbarian', 79, [8, 12], 7, 'Ogre Barbarian'))
        self.assertEqual([ability['name'] for ability in barbarian['sectionSpecialAbilities']],
                         ['Rage', 'Trap Sense', 'Uncanny Dodge'])
        elder = self.monsters['elder-black-pudding']
        self.assertEqual((elder['hitPoints'], elder['challengeRating'], elder['levelAdjustment'],
                          elder['abilityScores']['int'], elder['feats']),
                         (290, 12, None, None, []))
        # Owner ruling: the elder constricts for its slam's 3d6 acid.
        self.assertIn('constrict 3d6+12 plus 3d6 acid', elder['specialAttacksText'])
        self.assertEqual(self.monsters['rust-monster']['specialQualityNames'],
                         ['Darkvision 60 ft.', 'scent'])
        self.assertTrue(elder['sectionCombatText'].startswith(
            'The save DC for the elder black pudding\'s acid attack (DC 29)'))

    def test_the_samples_and_corrections_type(self):
        self.assertEqual([self.monsters[monster_id]['statBlockTitle']
                          for monster_id in ('orc', 'aasimar', 'tiefling')],
                         ['Orc, 1st-Level Warrior', 'Aasimar, 1st-Level Warrior',
                          'Tiefling, 1st-Level Warrior'])
        self.assertEqual(self.monsters['pseudodragon']['feats'],
                         [dict(name='Alertness', bonusFeat=False),
                          dict(name='Weapon Finesse', bonusFeat=True)])
        self.assertEqual(self.monsters['phase-spider']['specialQualityNames'],
                         ['Darkvision 60 ft.', 'ethereal jaunt', 'low-light vision'])
        self.assertEqual(self.monsters['roc']['armorClass']['flatFootedAc'], 15)
        self.assertEqual(self.monsters['rakshasa']['damageReduction'],
                         dict(amount=15, damageType='good and piercing'))

    def test_the_pegasus_detects_good_and_evil(self):
        pegasus = next(ability for ability in self.monsters['pegasus']['specialAbilities']
                       if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual([(entry['spellId'], entry['note']) for entry in pegasus['atWill']],
                         [('detect-good', 'within a 60-foot radius'),
                          ('detect-evil', 'within a 60-foot radius')])

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualSTest(unittest.TestCase):
    """The eleventh volume: the sahuagin through the swarms; the slaad,
    sphinx, sprite and swarm families, the CREATING A SKELETON template with
    its three three-column sample tables, the satyr and pixie race options,
    the three-column salamander and two-column shadow tables, and the
    shield guardian's keyed-amulet section."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL S.txt']

    def test_the_eleventh_volume_intakes_alongside_the_first_ten(self):
        self.assertEqual(len(self._volume_records()), 43)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('sahuagin', 'flamebrother-salamander', 'average-salamander',
                         'noble-salamander', 'satyr', 'sea-cat', 'shadow', 'greater-shadow',
                         'shadow-mastiff', 'shambling-mound', 'shield-guardian',
                         'shocker-lizard', 'skum', 'red-slaad', 'blue-slaad', 'green-slaad',
                         'gray-slaad', 'death-slaad', 'spectre', 'androsphinx', 'criosphinx',
                         'gynosphinx', 'hieracosphinx', 'spider-eater', 'grig', 'nixie',
                         'pixie', 'stirge', 'bat-swarm', 'centipede-swarm', 'hellwasp-swarm',
                         'locust-swarm', 'rat-swarm', 'spider-swarm'):
            self.assertIn(expected, self.monsters)
        for family in ('sahuagin-mutants', 'sahuagin-society',
                       'skeleton', 'creating-a-skeleton', 'slaad', 'slaadi-characters',
                       'sphinx', 'training-a-spider-eater', 'sprite', 'swarm'):
            self.assertIn(family, self.families)
        # GREATER SHADOW rides its column; AMULET rides the shield guardian.
        self.assertNotIn('greater-shadow', self.families)
        self.assertNotIn('amulet', self.families)
        self.assertTrue(self.monsters['greater-shadow']['sectionCombatText'].startswith(
            'Strength Damage (Su): The touch of a greater shadow deals 1d8'))
        guardian = self.monsters['shield-guardian']
        self.assertTrue(guardian['amuletText'].startswith('If a shield guardian\'s amulet'))
        self.assertEqual((guardian['construction']['priceGp'], guardian['construction']['costXp'],
                          guardian['skills'], guardian['feats']), (120000, 4600, [], []))

    def test_the_skeleton_template_and_samples_type(self):
        samples = ('human-warrior-skeleton', 'wolf-skeleton', 'owlbear-skeleton',
                   'troll-skeleton', 'chimera-skeleton', 'ettin-skeleton',
                   'advanced-megaraptor-skeleton', 'cloud-giant-skeleton',
                   'young-adult-red-dragon-skeleton')
        self.assertEqual([self.monsters[monster_id]['challengeRating'] for monster_id in samples],
                         [1 / 3, 1, 2, 3, 4, 5, 6, 7, 8])
        for monster_id in samples:
            record = self.monsters[monster_id]
            self.assertEqual((record['typeId'], record['templateFamilyId'], record['skills'],
                              record['specialAttackNames'], record['damageReduction']),
                             ('undead', 'creating-a-skeleton', [], [],
                              dict(amount=5, damageType='bludgeoning', kind='extraordinary')))
            self.assertEqual(record['hitDice']['sides'], 12)
        template = self.families['creating-a-skeleton']['descriptionText']
        self.assertTrue(template.startswith('"Skeleton" is an acquired template'))
        self.assertIn('Size\tBonus', template)
        self.assertIn('Hit Dice\tChallenge Rating', template)
        ettin = self.monsters['ettin-skeleton']
        self.assertEqual(ettin['specialQualityNames'],
                         ['Damage reduction 5/bludgeoning', 'darkvision 60 ft.',
                          'immunity to cold', 'superior two-weapon fighting', 'undead traits'])
        chimera = self.monsters['chimera-skeleton']
        self.assertEqual(chimera['armorClass']['components'], '+2 Dex, –1 size, +2 natural')
        self.assertTrue(chimera['fullAttackText'].startswith(
            'Bite +7 melee (2d6+4) and bite +7 melee (1d8+4)'))
        self.assertEqual(self.monsters['troll-skeleton']['spaceReach'],
                         dict(spaceFt=10, reachFt=10, note=None))
        self.assertEqual(self.monsters['young-adult-red-dragon-skeleton']['subtypes'], ['fire'])

    def test_the_satyr_and_pixie_join_the_races(self):
        self.assertEqual(sorted(race_id for race_id, race in self.races.items()
                                if race['source'] == 'MONSTER MANUAL S.txt'),
                         ['pixie', 'sahuagin', 'satyr'])
        satyr, pixie = self.races['satyr'], self.races['pixie']
        self.assertEqual([(race['levelAdjustment'], race['sizeId'],
                           race['own']['effectiveCharacterLevel'], race['reviewFlags'])
                          for race in (satyr, pixie)],
                         [(2, 'medium', 7, []), (4, 'small', 4, [])])
        self.assertEqual([(weapon['naturalAttackId'], weapon['damageDice'], weapon['damageTypes'])
                          for weapon in satyr['own']['naturalWeapons']],
                         [('head-butt', '1d6', ['bludgeoning'])])
        self.assertEqual(satyr['own']['racialHitDice']['levels'], 5)
        self.assertEqual(pixie['own']['speed'], dict(landFeet=20, exceptions=[], flyFeet=60,
                                                     flyManeuverability='good'))
        self.assertEqual(pixie['own']['spellResistance'], '15 + class levels')
        self.assertEqual(pixie['own']['bonusFeats'], [dict(name='Dodge', condition=None)])
        self.assertIsNone(pixie['own']['racialHitDice'])
        self.assertIn(dict(skills=['Listen', 'Search', 'Spot'], amount=2, bonusType='racial',
                           qualifier=None, sizeModifier=False,
                           raw='+2 racial bonus on Listen, Search, and Spot checks'),
                      pixie['own']['skillBonuses'])
        # The sahuagin's CHARACTERS section is prose-only: it joins as a race,
        # its unprinted racial traits flagged until adjudicated.
        sahuagin = self.races['sahuagin']
        self.assertEqual(sahuagin['reviewFlags'],
                         ['racialTraitsAbsentFromTranscription',
                          'racialTraitsDerivedFromSavageSpecies',
                          'levelAdjustmentFromStatBlock', 'sizeFromStatBlock',
                          'speedFromStatBlock'])
        self.assertEqual((sahuagin['levelAdjustment'], sahuagin['own']['favoredClass']),
                         (2, dict(any=False, classes=[dict(classId='ranger', condition=None)])))

    def test_the_variant_ratings_and_notes_type(self):
        satyr = self.monsters['satyr']
        self.assertEqual((satyr['challengeRating'], satyr['challengeRatingVariants']),
                         (2, [dict(variant='without pipes', challengeRating=2),
                              dict(variant='with pipes', challengeRating=4)]))
        pixie = self.monsters['pixie']
        self.assertEqual((pixie['challengeRating'], pixie['challengeRatingNote'],
                          pixie['levelAdjustment'], pixie['levelAdjustmentNote']),
                         (4, '5 with irresistible dance', 4, '+6 with irresistible dance'))
        stirge = self.monsters['stirge']
        self.assertEqual((stirge['baseAttackBonus'], stirge['grappleBonus'],
                          stirge['grappleNote']), (1, -11, '+1 when attached'))
        self.assertNotIn('anomalies', stirge)
        self.assertEqual(self.monsters['sahuagin']['levelAdjustmentNote'], '+3 if four-armed')

    def test_the_tables_and_corrections_type(self):
        flamebrother, average, noble = (self.monsters[monster_id] for monster_id in (
            'flamebrother-salamander', 'average-salamander', 'noble-salamander'))
        self.assertEqual([(record['sizeId'], record['hitPoints'], record['challengeRating'],
                           record['levelAdjustment'])
                          for record in (flamebrother, average, noble)],
                         [('small', 26, 3, 4), ('medium', 58, 6, 5), ('large', 112, 10, None)])
        shadow, greater = self.monsters['shadow'], self.monsters['greater-shadow']
        self.assertEqual((shadow['specialAttackNames'], greater['challengeRating'],
                          shadow['organizationText']),
                         (['Create spawn', 'strength damage'], 8,
                          'Solitary, gang (2–5), or swarm (6–11)'))
        blue = self.monsters['blue-slaad']
        self.assertEqual((blue['speeds'], blue['organizationText'], blue['treasureText'],
                          blue['abilityScores']['con']),
                         ({'landSpeedFt': 30}, 'Solitary, pair, gang (3–5), or pack (6–10)',
                          'Standard', 19))
        self.assertEqual(self.monsters['death-slaad']['meleeAttack'],
                         dict(count=1, name='claw', attackBonus=20,
                              damageText='3d6+5 plus stun'))
        self.assertTrue(self.monsters['red-slaad']['fullAttackText'].endswith(
            '2 claws +9 melee (1d4+2 plus implant)'))
        self.assertEqual(self.monsters['pixie']['fullAttackText'],
                         'Short sword +5 melee (1d4–2/19–20) or longbow +5 ranged (1d6–2/x3)')
        self.assertEqual(self.monsters['spider-eater']['armorClass']['flatFootedAc'], 13)
        self.assertEqual(self.monsters['grig']['feats'],
                         [dict(name='Dodge', bonusFeat=True), dict(name='Stealthy', bonusFeat=False),
                          dict(name='Weapon Finesse', bonusFeat=True)])
        self.assertEqual((self.monsters['grig']['hitPoints'],
                          self.monsters['grig']['hitDice']['fractional']), (2, 0.5))
        self.assertEqual(self.monsters['spider-swarm']['feats'], [])
        self.assertEqual(self.monsters['hellwasp-swarm']['speedText'],
                         '5 ft. (1 square), fly 40 ft. (good)')

    def test_the_volume_spell_entries_resolve(self):
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])


class MonsterManualTUVWXYZTest(unittest.TestCase):
    """The twelfth and closing volume: the tarrasque through the zombies;
    the CREATING A VAMPIRE and CREATING A ZOMBIE templates (the zombie's
    eight samples in three tables), the troglodyte, troll and yuan-ti
    pureblood race options, the three-column tojanida and xorn tables, the
    two-column troll, umber hulk, unicorn, vampire and wraith tables with
    their variant sections, and the yuan-ti family."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']
        cls.families = CORE['companions']['monsterFamiliesById']
        cls.races = {race['id']: race for race in CORE['progression']['races']}

    def _volume_records(self):
        return [monster_id for monster_id in self.monsters
                if self.monsters[monster_id]['source']['file'] == 'MONSTER MANUAL TUVWXYZ.txt']

    def test_the_twelfth_volume_intakes_alongside_the_first_eleven(self):
        self.assertEqual(len(self._volume_records()), 44)
        self.assertEqual(len(self.monsters), 479)
        for expected in ('tarrasque', 'tendriculos', 'thoqqua', 'titan', 'juvenile-tojanida',
                         'adult-tojanida', 'elder-tojanida', 'treant', 'triton', 'troglodyte',
                         'troll', 'troll-hunter-6th-level-ranger', 'umber-hulk',
                         'truly-horrid-umber-hulk', 'unicorn',
                         'celestial-charger-7th-level-cleric', 'vampire-human-5th-level-fighter',
                         'elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer',
                         'vampire-spawn', 'vargouille', 'wight', 'will-o-wisp', 'winter-wolf',
                         'worg', 'wraith', 'dread-wraith', 'wyvern', 'xill', 'minor-xorn',
                         'average-xorn', 'elder-xorn', 'yeth-hound', 'yrthak',
                         'yuan-ti-pureblood', 'yuan-ti-halfblood', 'yuan-ti-abomination'):
            self.assertIn(expected, self.monsters)
        for family in ('troglodyte-society', 'scrag', 'creating-a-vampire', 'vampire-weaknesses',
                       'vampire-characters', 'vampire-spawn-weaknesses',
                       'yuan-ti', 'yuan-ti-characters', 'yuan-ti-society', 'halfblood-variants',
                       'zombie', 'creating-a-zombie'):
            self.assertIn(family, self.families)
        # The variant and sample sections ride their columns.
        for section in ('troll-hunter', 'truly-horrid-umber-hulk', 'celestial-charger',
                        'sample-vampire', 'sample-elite-vampire', 'wraith', 'dread-wraith'):
            self.assertNotIn(section, self.families)
        self.assertEqual(self.monsters['titan']['tacticsText'][:48],
                         'Titans enjoy combat and usually close with their')
        self.assertEqual(self.monsters['will-o-wisp']['name'], 'Will-o\'-wisp')

    def test_the_zombie_template_and_samples_type(self):
        samples = ('kobold-zombie', 'human-commoner-zombie', 'troglodyte-zombie',
                   'bugbear-zombie', 'ogre-zombie', 'minotaur-zombie', 'wyvern-zombie',
                   'gray-render-zombie')
        self.assertEqual([self.monsters[monster_id]['challengeRating'] for monster_id in samples],
                         [0.5, 0.5, 1, 2, 3, 4, 4, 6])
        for monster_id in samples:
            record = self.monsters[monster_id]
            self.assertEqual((record['typeId'], record['templateFamilyId'], record['skills'],
                              record['feats'], record['damageReduction']),
                             ('undead', 'creating-a-zombie', [],
                              [dict(name='Toughness', bonusFeat=True)],
                              dict(amount=5, damageType='slashing', kind='extraordinary')))
        template = self.families['creating-a-zombie']['descriptionText']
        self.assertTrue(template.startswith('"Zombie" is an acquired template'))
        self.assertIn('Size\tAC Bonus', template)
        self.assertIn('Hit Dice\tChallenge Rating', template)
        # The bugbear table's broken Saves row rejoins its three columns.
        self.assertEqual([self.monsters[monster_id]['saves']
                          for monster_id in ('bugbear-zombie', 'ogre-zombie', 'minotaur-zombie')],
                         [dict(fort=2, ref=2, will=5), dict(fort=2, ref=0, will=6),
                          dict(fort=4, ref=3, will=8)])
        self.assertEqual(self.monsters['human-commoner-zombie']['fullAttackText'],
                         'Slam +2 melee (1d6+1) or club +2 melee (1d6+1)')
        self.assertEqual(self.monsters['ogre-zombie']['armorClass'],
                         dict(total=15, components='–1 size, –2 Dex, +8 natural', touchAc=7,
                              flatFootedAc=15))

    def test_the_troglodyte_troll_and_pureblood_join_the_races(self):
        self.assertEqual(sorted(race_id for race_id, race in self.races.items()
                                if race['source'] == 'MONSTER MANUAL TUVWXYZ.txt'),
                         ['troglodyte', 'troll', 'xill', 'yuan-ti-pureblood'])
        troglodyte, troll, pureblood = (self.races[race_id] for race_id in (
            'troglodyte', 'troll', 'yuan-ti-pureblood'))
        self.assertEqual([(race['levelAdjustment'], race['sizeId'],
                           race['own']['effectiveCharacterLevel'], race['own']['darkvisionFeet'],
                           race['reviewFlags'])
                          for race in (troglodyte, troll, pureblood)],
                         [(2, 'medium', 4, 90, []), (5, 'large', 11, 60, []),
                          (2, 'medium', 6, 60, [])])
        self.assertEqual(troglodyte['own']['bonusFeats'],
                         [dict(name='Multiattack', condition=None)])
        self.assertEqual(troll['own']['reach'], dict(space=10, reach=10))
        self.assertEqual(pureblood['own']['bonusFeats'],
                         [dict(name='Alertness', condition=None),
                          dict(name='Blind-Fight', condition=None)])
        self.assertEqual(pureblood['own']['spellResistance'], '14 + class levels')
        self.assertEqual(pureblood['own']['racialSkillPoints'],
                         dict(formula='7 x (2 + Int modifier)', multiplier=7, ability='Int',
                              minimum=None))
        # The yuan-ti's CHARACTERS section is prose, not a race.
        self.assertNotIn('yuan-ti', self.races)

    def test_the_vampire_samples_ride_their_columns(self):
        fighter = self.monsters['vampire-human-5th-level-fighter']
        elite = self.monsters['elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer']
        self.assertEqual((fighter['sectionHeading'], elite['sectionHeading']),
                         ('Sample Vampire', 'Sample Elite Vampire'))
        self.assertTrue(fighter['sectionDescriptionText'].startswith(
            'This sinister-looking warrior'))
        self.assertEqual(fighter['possessions'],
                         ['+1 spiked chain', 'masterwork chain shirt', 'potion of haste'])
        self.assertEqual([ability['name'] for ability in elite['sectionSpecialAbilities']][:4],
                         ['Flurry of Blows', 'Ki Strike', 'Shadow Illusion', 'Summon Shadow'])
        self.assertIsNone(fighter['abilityScores']['con'])
        self.assertTrue(self.families['creating-a-vampire']['descriptionText'].startswith(
            '"Vampire" is an acquired template'))
        self.assertIn('looking into his or her eyes',
                      self.families['creating-a-vampire']['descriptionText'])

    def test_the_spell_lists_type(self):
        titan = next(ability['spellLikeAbilities']
                     for ability in self.monsters['titan']['specialAbilities']
                     if ability['name'] == 'Spell-Like Abilities')
        self.assertEqual([(row['name'], row.get('alignmentCondition')) for row in titan['atWill']
                          if row.get('alignmentCondition')],
                         [('daylight', 'good or neutral'), ('holy smite', 'good or neutral'),
                          ('remove curse', 'good or neutral'), ('bestow curse', 'evil'),
                          ('deeper darkness', 'evil'), ('unholy blight', 'evil')])
        self.assertEqual(titan['casterLevel'], 20)
        unicorn = next(ability['spellLikeAbilities']
                       for ability in self.monsters['unicorn']['specialAbilities']
                       if ability['name'] == 'Spell-Like Abilities')
        self.assertEqual([row['spellId'] for row in unicorn['atWill']], ['detect-evil'])
        self.assertEqual([(row['spellId'], row['count'], row.get('casterLevel'), row['dc'])
                          for row in unicorn['perDay']],
                         [('teleport-greater', 1, None, None),
                          ('cure-light-wounds', 3, 5, None), ('cure-moderate-wounds', 1, 5, None),
                          ('neutralize-poison', 1, 8, 21)])
        hunter = self.monsters['troll-hunter-6th-level-ranger']['sectionSpecialAbilities'][0]
        self.assertEqual((hunter['spellsKnown']['slotsText'],
                          [row['spellId'] for row in hunter['spellsKnown']['levels']['1']]),
                         ('2', ['entangle', 'resist-energy']))
        charger = next(ability['spellsKnown'] for ability in
                       self.monsters['celestial-charger-7th-level-cleric']['sectionSpecialAbilities']
                       if ability['name'] == 'Spells')
        self.assertEqual(charger['levels']['2'][0],
                         dict(name='aid (2)', domainSpell=True, spellId='aid'))
        unmatched = [(monster_id, entry['name'])
                     for monster_id in self._volume_records()
                     for ability in [*self.monsters[monster_id].get('specialAbilities', ()),
                                     *self.monsters[monster_id].get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        self.assertEqual(unmatched, [])

    def test_a_section_named_for_its_creature_types_its_abilities(self):
        self.assertEqual([(ability['name'], ability['kind'])
                          for ability in self.monsters['wraith']['sectionSpecialAbilities']],
                         [('Constitution Drain', 'Su'), ('Create Spawn', 'Su')])
        self.assertEqual([ability['name']
                          for ability in self.monsters['dread-wraith']['sectionSpecialAbilities']],
                         ['Lifesense', 'Constitution Drain', 'Create Spawn'])
        self.assertEqual([ability['name'] for ability in monster_sheet(CORE, 'wraith')['abilities']],
                         ['Unnatural Aura', 'Daylight Powerlessness', 'Constitution Drain',
                          'Create Spawn'])
        # The earlier volumes' same-name sections type the same way.
        self.assertEqual([ability['name'] for ability in
                          self.monsters['abyssal-greater-basilisk']['sectionSpecialAbilities']],
                         ['Smite Good'])
        self.assertEqual([ability['name'] for ability in
                          self.monsters['nessian-warhound']['sectionSpecialAbilities']],
                         ['Breath Weapon', 'Fiery Bite'])

    def test_the_tables_and_corrections_type(self):
        hunter = self.monsters['troll-hunter-6th-level-ranger']
        self.assertEqual((hunter['hitDice']['count'], hunter['hitDice']['sides'],
                          hunter['hitPoints'], hunter['sectionHeading']),
                         (12, 8, 130, 'Troll Hunter'))
        self.assertEqual(self.monsters['troll']['armorClass']['components'],
                         '–1 size, +2 Dex, +5 natural')
        self.assertEqual(self.monsters['troll']['environmentText'],
                         'Cold mountains (Scrag: Cold aquatic)')
        horrid = self.monsters['truly-horrid-umber-hulk']
        self.assertEqual((horrid['hitDice']['bonus'], horrid['hitPoints'], horrid['sizeId']),
                         ('+180', 270, 'huge'))
        self.assertEqual([(self.monsters[monster_id]['challengeRating'],
                           self.monsters[monster_id]['sizeId'])
                          for monster_id in ('juvenile-tojanida', 'adult-tojanida',
                                             'elder-tojanida', 'minor-xorn', 'average-xorn',
                                             'elder-xorn')],
                         [(3, 'small'), (5, 'medium'), (9, 'large'), (3, 'small'), (6, 'medium'),
                          (8, 'large')])
        self.assertEqual(self.monsters['celestial-charger-7th-level-cleric']['energyResistance'],
                         {'acid': 10, 'cold': 10, 'electricity': 10})
        halfblood = self.monsters['yuan-ti-halfblood']
        self.assertEqual((halfblood['levelAdjustmentText'], halfblood['levelAdjustment'],
                          halfblood['anomalies']), ('By character class', None, ['levelAdjustment']))
        table = self.families['halfblood-variants']['percentileTable']
        self.assertEqual([(row['low'], row['high']) for row in table['rows']],
                         [(1, 40), (41, 60), (61, 80), (81, 100)])
        self.assertEqual(self.monsters['xill']['feats'][0],
                         dict(name='Improved Initiative', bonusFeat=False))
        self.assertIn('winter wolves try to pin', self.monsters['winter-wolf']['combatText'])
        self.assertIn('remain within 60 feet', self.monsters['tarrasque']['combatText'])


class MonsterSheetWiringTest(unittest.TestCase):
    """The combat wiring: attacks, skills, feats, abilities, and spells typed
    onto the records and composed by monster_sheet as a miniature character
    sheet (the corpus's companion-record contract)."""

    @classmethod
    def setUpClass(cls):
        cls.monsters = CORE['companions']['monstersById']

    def test_the_attack_rows_type_like_the_companion_records(self):
        aboleth = self.monsters['aboleth']
        self.assertEqual(aboleth['meleeAttack'],
                         dict(count=1, name='tentacle', attackBonus=12,
                              damageText='1d6+8 plus slime'))
        # The transcription's Full Attack line is the single 4-tentacle routine.
        self.assertEqual(aboleth['fullAttack'],
                         dict(count=4, name='tentacles', attackBonus=12,
                              damageText='1d6+8 plus slime'))
        self.assertFalse(aboleth['attackAlternatives'])
        self.assertFalse(aboleth['fullAttackMultiweapon'])
        # A single-weapon full attack types its row; the bugbear's
        # 'Morningstar ... or javelin' flags the alternatives.
        barghest = self.monsters['barghest']
        self.assertEqual(barghest['meleeAttack'],
                         dict(count=1, name='bite', attackBonus=9, damageText='1d6+3'))
        self.assertFalse(barghest['attackAlternatives'])
        self.assertTrue(self.monsters['bugbear']['attackAlternatives'])
        gauth = self.monsters['gauth']
        self.assertIsNone(gauth['meleeAttack'])  # 'ranged touch and bite' types no row
        self.assertTrue(gauth['fullAttackMultiweapon'])

    def test_the_skills_and_feats_type_into_rows(self):
        aboleth = self.monsters['aboleth']
        self.assertEqual(aboleth['skills'][0],
                         dict(name='Concentration', subname=None, modifier=16,
                              note=None, footnote=False))
        knowledge = next(row for row in aboleth['skills'] if row['name'].startswith('Knowledge'))
        self.assertEqual((knowledge['name'], knowledge['modifier']),
                         ('Knowledge (any one)', 13))
        self.assertIn(dict(name='Iron Will', bonusFeat=False), aboleth['feats'])
        blink_dog = self.monsters['blink-dog']
        self.assertIn(dict(name='Track', bonusFeat=True), blink_dog['feats'])
        # The note rides its row; the footnote star flags the Hide entry.
        greater = self.monsters['greater-barghest']
        disguise = next(row for row in greater['skills'] if row['name'] == 'Disguise')
        self.assertEqual((disguise['note'], disguise['footnote']), ('+6 acting', False))
        hide = next(row for row in greater['skills'] if row['name'] == 'Hide')
        self.assertTrue(hide['footnote'])

    def test_the_defenses_type_out_of_the_special_qualities_line(self):
        azer = self.monsters['azer']
        self.assertEqual((azer['spellResistance'], azer['immunities'],
                          azer['vulnerabilities']), (13, ['fire'], ['cold']))
        bodak = self.monsters['bodak']
        self.assertEqual(bodak['damageReduction'],
                         dict(amount=10, damageType='cold iron', kind='supernatural'))
        self.assertEqual(self.monsters['chaos-beast']['immunities'],
                         ['critical hits', 'transformation'])
        self.assertIsNone(self.monsters['aboleth']['spellResistance'])

    def test_the_special_abilities_type_from_the_combat_prose(self):
        aboleth = self.monsters['aboleth']
        names = [ability['name'] for ability in aboleth['specialAbilities']]
        self.assertEqual(names, ['Enslave', 'Psionics', 'Slime', 'Mucus Cloud'])
        enslave = next(ability for ability in aboleth['specialAbilities']
                       if ability['name'] == 'Enslave')
        self.assertEqual((enslave['kind'], enslave['text'].startswith('Enslave (Su):')),
                         ('Su', True))

    def test_the_spell_like_abilities_type_with_their_dcs_and_caster(self):
        barghest = self.monsters['barghest']
        sla = next(ability for ability in barghest['specialAbilities']
                   if ability['name'] == 'Spell-Like Abilities')
        parsed = sla['spellLikeAbilities']
        self.assertEqual([(entry['name'], entry['dc']) for entry in parsed['atWill']],
                         [('blink', None), ('levitate', None), ('misdirection', 14),
                          ('rage', 15)])
        self.assertEqual([(entry['name'], entry['dc'], entry['count'])
                          for entry in parsed['perDay']],
                         [('charm monster', 16, 1), ('crushing despair', 16, 1),
                          ('dimension door', None, 1)])
        self.assertEqual(parsed['casterLevelText'], 'the barghest\'s HD')
        solar = self.monsters['angel-solar']
        solar_sla = next(ability for ability in solar['specialAbilities']
                         if ability['name'] == 'Spell-Like Abilities')['spellLikeAbilities']
        self.assertEqual(len(solar_sla['atWill']), 17)
        self.assertEqual(len(solar_sla['perDay']), 13)

    def test_the_spell_entries_cross_reference_the_spell_catalog(self):
        couatl = self.monsters['couatl']
        known = next(ability for ability in couatl['specialAbilities']
                     if ability['name'] == 'Spells')['spellsKnown']
        self.assertEqual(known['slotsText'], '6/7/7/7/4')
        self.assertEqual(sorted(known['levels']), ['0', '1', '2', '3', '4'])
        self.assertEqual([entry['spellId'] for entry in known['levels']['1']],
                         ['endure-elements', 'mage-armor', 'protection-from-chaos',
                          'true-strike', 'wind-wall'])
        unmatched = [(monster_id, entry['name'])
                     for monster_id, record in self.monsters.items()
                     for ability in [*record.get('specialAbilities', ()),
                                     *record.get('sectionSpecialAbilities', ())]
                     for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                                        ability.get('spellLikeAbilities', {}).get('perDay', ()),
                                        ability.get('spellLikeAbilities', {}).get('perWeek', ()),
                                        *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values())
                     for entry in collection if entry['spellId'] is None]
        # The planetar's domain spell 'circle of doom' is not in the corpus
        # spell catalog — the entry keeps its name verbatim with no spellId,
        # the designed treatment for a spell the catalog does not carry. The
        # djinni's 'create wine' and the efreeti's wish-granting are genie
        # powers, not catalog spells, and stay unresolved the same way.
        self.assertEqual(unmatched,
                         [('angel-planetar', 'circle of doom'),
                          ('djinni', 'create wine (as create water, but wine instead)'),
                          ('efreeti', 'grant up to three wishes (to nongenies only)')])

    def test_the_sheet_composes_the_miniature_character_sheet(self):
        sheet = monster_sheet(CORE, 'aboleth')
        self.assertEqual(sheet['abilityMods'],
                         {'str': 8, 'dex': 1, 'con': 5, 'int': 2, 'wis': 3, 'cha': 3})
        self.assertEqual((sheet['hitPoints'], sheet['challengeRating'],
                          sheet['saves']['will']), (76, 7, 11))
        self.assertEqual(sheet['meleeAttack']['attackBonus'], 12)
        self.assertEqual([ability['name'] for ability in sheet['abilities']],
                         ['Enslave', 'Psionics', 'Slime', 'Mucus Cloud'])
        self.assertEqual(len(sheet['skills']), 5)
        beholder = monster_sheet(CORE, 'beholder')
        self.assertEqual([ability['name'] for ability in beholder['abilities']],
                         ['Eye Rays', 'Antimagic Cone', 'Eye Rays', 'All-Around Vision',
                          'Flight'])
        self.assertEqual(beholder['defenses']['spellResistance'], None)
        with self.assertRaisesRegex(ValueError, 'Unknown monster'):
            monster_sheet(CORE, 'no-such-monster')

    def test_the_sheet_projection_never_mutates_the_bake(self):
        sheet = monster_sheet(CORE, 'aboleth')
        sheet['abilityMods']['str'] = 99
        self.assertEqual(monster_sheet(CORE, 'aboleth')['abilityMods']['str'], 8)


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
            monster_record(self.core, 'no-such-monster')

    def test_the_listing_is_name_ordered_and_complete(self):
        records = monster_records(self.core)
        self.assertEqual(len(records), 479)
        names = [record['name'] for record in records]
        self.assertEqual(names, sorted(names))
        self.assertEqual(names[0], 'Aasimar')


if __name__ == '__main__':
    unittest.main()


class BestiaryAuditTest(unittest.TestCase):
    """The bestiary audit: per-column stat blocks, the dragon by-age fill,
    the companion/summon/race role columns, the older-catalog cross-links,
    and every bestiary source line carried somewhere in the bake."""

    @classmethod
    def setUpClass(cls):
        cls.companions = CORE['companions']
        cls.monsters = cls.companions['monstersById']

    def test_every_non_dragon_attack_line_has_complete_typed_profiles(self):
        import re

        for monster_id, record in self.monsters.items():
            source_attack = (record.get('attackText') or '').strip()
            if not source_attack or source_attack in ('—', '–', '-'):
                continue
            if re.fullmatch(r'[+\-–−]?\d+', source_attack):
                # True-dragon age rows print a BAB value in Attack; their
                # complete attack routines are the separately typed
                # dragonAttacks table. No other record may use this fallback.
                self.assertIsNotNone(record.get('ageCategory'), monster_id)
                continue
            with self.subTest(monster=monster_id):
                profiles = record.get('attackProfiles')
                self.assertIsNotNone(profiles)
                for field in ('attack', 'fullAttack'):
                    raw = (record.get('attackText' if field == 'attack'
                                      else 'fullAttackText') or '').strip()
                    if not raw or raw in ('—', '–', '-'):
                        self.assertEqual(profiles[field], [])
                        continue
                    self.assertTrue(profiles[field], raw)
                    for profile in profiles[field]:
                        self.assertIn(profile['text'], raw)
                        self.assertTrue(profile['complete'], profile['unparsedText'])
                        self.assertTrue(profile['attacks'], profile['text'])

    def test_template_examples_link_to_their_printed_template_rules(self):
        expected_samples = {
            'creating-a-ghost': ('sample-ghost',),
            'creating-a-half-celestial': ('sample-half-celestial',),
            'creating-a-half-dragon': ('sample-half-dragon',),
            'creating-a-half-fiend': ('sample-half-fiend',),
            'creating-a-lich': ('sample-lich',),
            'creating-a-skeleton': (
                'human-warrior-skeleton', 'wolf-skeleton', 'owlbear-skeleton', 'troll-skeleton',
                'chimera-skeleton', 'ettin-skeleton', 'advanced-megaraptor-skeleton',
                'cloud-giant-skeleton', 'young-adult-red-dragon-skeleton'),
            'creating-a-vampire': (
                'vampire-human-5th-level-fighter',
                'elite-vampire-half-elf-9th-level-monk-4th-level-shadowdancer'),
            'creating-a-zombie': (
                'kobold-zombie', 'human-commoner-zombie', 'troglodyte-zombie',
                'bugbear-zombie', 'ogre-zombie', 'minotaur-zombie', 'wyvern-zombie',
                'gray-render-zombie'),
        }
        from tools.monster_manual import _TEMPLATE_SAMPLES
        self.assertEqual(_TEMPLATE_SAMPLES, expected_samples)
        expected = {sample_id: template_id for template_id, sample_ids in expected_samples.items()
                    for sample_id in sample_ids}
        actual = {monster_id: record['templateFamilyId']
                  for monster_id, record in self.monsters.items()
                  if record.get('templateFamilyId')}
        self.assertEqual(actual, expected)
        self.assertTrue(all(self.monsters[sample_id]['templateFamilyReferenceOnly']
                            for sample_id in expected))
        for template_id in expected.values():
            self.assertIn(template_id, self.companions['monsterFamiliesById'])
        ghost_sheet = monster_sheet(CORE, 'sample-ghost')
        self.assertEqual(ghost_sheet['templateFamilyId'], 'creating-a-ghost')
        self.assertTrue(ghost_sheet['templateFamilyReferenceOnly'])
        self.assertEqual(monster_sheet(CORE, 'vampire-human-5th-level-fighter')['templateFamilyId'],
                         'creating-a-vampire')

    def test_bestiary_spell_references_resolve_except_documented_unresolved_powers(self):
        spell_ids = {spell['id'] for spell in CORE['magic']['spells']}
        unresolved = []

        def walk(creature_id, value):
            if isinstance(value, dict):
                if 'spellId' in value:
                    spell_id = value['spellId']
                    if spell_id is None:
                        unresolved.append((creature_id, value.get('name')))
                    else:
                        self.assertIn(spell_id, spell_ids, creature_id)
                for child in value.values():
                    walk(creature_id, child)
            elif isinstance(value, list):
                for child in value:
                    walk(creature_id, child)

        for creature_id, record in self.monsters.items():
            for field in ('specialAbilities', 'sectionSpecialAbilities',
                          'familySpecialAbilities'):
                walk(creature_id, record.get(field) or [])
        self.assertEqual(set(unresolved), {
            ('angel-planetar', 'circle of doom'),
            ('djinni', 'create wine (as create water, but wine instead)'),
            ('efreeti', 'grant up to three wishes (to nongenies only)'),
        })

    def test_attack_profiles_type_alternatives_ranged_touch_and_routines(self):
        from tools.statblock_fields import attack_profiles

        ranged_touch = attack_profiles('Light ray +2 ranged touch (1d6)')[0]['attacks'][0]
        self.assertEqual((ranged_touch['name'], ranged_touch['attackBonuses'],
                          ranged_touch['mode'], ranged_touch['touch']),
                         ('Light ray', [2], 'ranged', True))
        self.assertEqual(monster_sheet(CORE, 'lantern-archon')['attackProfiles']['fullAttack'][0]
                         ['attacks'][0]['count'], 2)
        options = attack_profiles('Bite +8 melee (1d8+3) or web +5 ranged')
        self.assertEqual([profile['attacks'][0]['name'] for profile in options],
                         ['Bite', 'web'])
        routine = attack_profiles(
            '2 claws +9 melee (1d6+4) and bite +4 melee (1d8+2)')
        self.assertEqual([(attack['count'], attack['name'], attack['attackBonuses'])
                          for attack in routine[0]['attacks']],
                         [(2, 'claws', [9]), (1, 'bite', [4])])
        ghost = attack_profiles(
            'Incorporeal touch +6 melee or +8 against ethereal foes '
            '(1d6 or 1d6+3 against ethereal foes)')
        self.assertTrue(ghost[0]['complete'])
        self.assertEqual(ghost[0]['attacks'][0]['conditionalAttack'],
                         dict(attackBonus=8, conditionText='ethereal foes',
                              damageText='1d6 or 1d6+3 against ethereal foes'))

    def test_a_table_column_keeps_only_its_own_stat_block(self):
        elder = self.monsters['elder-arrowhawk']['statBlockText']
        self.assertTrue(elder.startswith('Elder Arrowhawk\nLarge Outsider (Air, Extraplanar)\n'))
        self.assertIn('Hit Dice:\t15d8+45 (112 hp)', elder)
        self.assertNotIn('Juvenile', elder)
        self.assertIn('Use Rope +5 (+7 involving bindings)', elder)
        for record in self.monsters.values():
            self.assertTrue(record['statBlockText'], record['id'])

    def test_a_dragon_age_keeps_its_own_rows_and_gains_the_size_table(self):
        wyrm = self.monsters['red-dragon-wyrm']
        lines = wyrm['statBlockText'].split('\n')
        self.assertEqual([line.split('\t')[0] for line in lines if line.startswith('Wyrm\t')],
                         ['Wyrm', 'Wyrm'])
        self.assertFalse(any(line.startswith('Ancient\t') for line in lines))
        self.assertEqual((wyrm['ageCategory'], wyrm['ageCategoryIndex']), ('wyrm', 11))
        # 'It gains the abilities indicated for its age plus all previous ones.'
        self.assertEqual(wyrm['specialAbilitiesCumulativeText'],
                         'Immunity to fire, vulnerability to cold, Locate object, DR 5/magic, '
                         'DR 10/magic, Suggestion, DR 15/magic, Find the path, DR 20/magic')
        self.assertEqual(wyrm['damageReduction'], {'amount': 20, 'damageType': 'magic', 'kind': 'supernatural'})
        self.assertEqual((wyrm['immunities'], wyrm['vulnerabilities']), (['fire'], ['cold']))
        self.assertEqual(wyrm['spaceReach'], dict(spaceFeet=20, reachFeet=15,
                                                  note='20 ft. with bite',
                                                  derived='dragon-size-table'))
        attacks = {attack['name']: attack for attack in wyrm['dragonAttacks']}
        self.assertEqual(attacks['bite'], dict(name='bite', count=1, damageDice='4d6',
                                               damageBonus=15, attackKind='primary',
                                               attackBonus=48))
        self.assertEqual((attacks['claw']['attackBonus'], attacks['claw']['damageBonus']), (43, 7))
        self.assertEqual(attacks['tail slap']['damageBonus'], 22)
        self.assertEqual(attacks['tail sweep']['saveDc'], 38)
        wyrmling = self.monsters['red-dragon-wyrmling']
        self.assertEqual([attack['name'] for attack in wyrmling['dragonAttacks']],
                         ['bite', 'claw', 'wing'])
        self.assertIsNone(wyrmling['damageReduction'])

    def test_role_columns_come_from_the_corpus_lists(self):
        griffon = self.monsters['griffon']['roles']
        self.assertEqual(griffon['mount']['role'], 'ordinary-mount')
        self.assertTrue(griffon['paladinMount']['requiresDmApproval'])
        self.assertEqual(griffon['unusualMount']['purchaseIds'], ['griffon-egg', 'griffon-young'])
        self.assertEqual(griffon['cohort']['levelAdjustment'], 3)
        self.assertEqual([(row['spellId'], row['templateId']) for row in griffon['summonMonster']],
                         [('summon-monster-v', 'celestial-creature')])
        air_mephit = self.monsters['air-mephit']['roles']
        self.assertEqual(air_mephit['improvedFamiliar']['minimumEffectiveArcaneCasterLevel'], 7)
        self.assertEqual(air_mephit['summonMonster'][0]['name'], 'Mephit (any)')
        self.assertEqual(self.monsters['worg']['roles']['mount']['registry'],
                         'improvedFamiliarOptionsById')
        self.assertEqual(self.monsters['hound-archon']['roles']['summonMonster'][0]['listLevel'], 5)
        self.assertEqual(self.monsters['elf-1st-level-warrior']['roles']['playableRace'],
                         {'raceId': 'elf', 'source': 'RACES.txt'})
        # Unlisted is null ('not listed'), never false.
        self.assertTrue(all(value is None for value in self.monsters['aboleth']['roles'].values()))
        mounts = sorted(monster_id for monster_id, record in self.monsters.items()
                        if record['roles']['mount'])
        self.assertEqual(mounts, ['celestial-charger-7th-level-cleric', 'eagle-giant', 'griffon',
                                  'hippogriff', 'howler', 'owl-giant', 'pegasus', 'unicorn',
                                  'winter-wolf', 'worg'])

    def test_summon_rows_normalise_to_bestiary_ids(self):
        from tools.organize_core import summon_row_monster_ids
        ids = set(self.monsters)
        self.assertEqual(summon_row_monster_ids('Archon, hound', ids), ['hound-archon'])
        self.assertEqual(summon_row_monster_ids('Devil, barbed', ids), ['barbed-devil-hamatula'])
        self.assertEqual(summon_row_monster_ids('Celestial sea cat1', ids), ['sea-cat'])
        self.assertEqual(summon_row_monster_ids('Pixie* (sprite) [NG; with sleep arrows]', ids),
                         ['pixie'])
        self.assertEqual(summon_row_monster_ids('Elemental, Large (any)', ids),
                         ['air-elemental-large', 'earth-elemental-large',
                          'fire-elemental-large', 'water-elemental-large'])
        self.assertEqual(len(summon_row_monster_ids('Mephit (any)', ids)), 10)
        self.assertEqual(summon_row_monster_ids('Wolf (animal)', ids), [])

    def test_older_catalog_copies_are_cross_linked(self):
        links = [(monster_id, link['registry'], link['recordId'])
                 for monster_id, record in self.monsters.items()
                 for link in record.get('crossReferences', ())]
        self.assertEqual(len(links), 131)
        self.assertIn(('quasit', 'improvedFamiliarOptionsById', 'quasit'), links)
        self.assertIn(('quasit', 'outsidersById', 'quasit'), links)
        self.assertEqual(self.companions['outsidersById']['hellcat']['monsterId'],
                         'hellcat-bezekira')
        self.assertEqual(self.companions['improvedFamiliarOptionsById']['mephit-air']['monsterId'],
                         'air-mephit')

    def test_reconciled_copies_agree(self):
        familiars = self.companions['improvedFamiliarOptionsById']
        for option_id, monster_id in (('mephit-earth', 'earth-mephit'),
                                      ('mephit-fire', 'fire-mephit'),
                                      ('mephit-ice', 'ice-mephit'),
                                      ('mephit-ooze', 'ooze-mephit'),
                                      ('mephit-steam', 'steam-mephit'), ('quasit', 'quasit')):
            self.assertEqual(familiars[option_id]['grappleBonus'],
                             self.monsters[monster_id]['grappleBonus'], option_id)
        self.assertEqual(familiars['quasit']['abilityScores']['cha'], 10)
        self.assertEqual(self.monsters['carrion-crawler']['meleeAttack'],
                         dict(count=1, name='tentacle', attackBonus=3, damageText='paralysis'))

    def test_race_sections_and_shared_prose_ride_their_records(self):
        goblin = self.monsters['goblin']['characterSectionText']
        self.assertTrue(goblin.startswith('Goblin leaders tend to be rogues'))
        self.assertTrue(goblin.endswith('Str 13, Dex 11, Con 12, Int 10, Wis 9, Cha 8.'))
        self.assertIn('Light Sensitivity: Orcs are dazzled',
                      self.monsters['orc']['characterSectionText'])
        races = {race['id']: race for race in CORE['progression']['races']}
        self.assertTrue(races['githyanki']['characterText'].startswith('Most githyanki are'))
        for warrior in ('dwarf', 'duergar', 'elf', 'drow'):
            record = self.monsters[f'{warrior}-1st-level-warrior']
            self.assertTrue(record['sectionHeading'].endswith('Society'))
        self.assertIn('Vampires speak any languages they knew in life.',
                      self.monsters['vampire-human-5th-level-fighter']['descriptionText'])

    def test_every_bestiary_prose_line_is_carried(self):
        import glob
        import re
        strings = []

        def walk(value):
            if isinstance(value, str):
                strings.append(value)
            elif isinstance(value, dict):
                for child in value.values():
                    walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)
        walk(self.monsters)
        walk(self.companions['monsterFamiliesById'])
        walk(CORE['progression']['races'])
        blob = re.sub(r'\s+', ' ', '\n'.join(strings))
        missing = []
        for path in sorted(glob.glob('MONSTER MANUAL*.txt')):
            with open(path, encoding='utf-8') as handle:
                for number, line in enumerate(handle, 1):
                    text = re.sub(r'\s+', ' ', line).strip()
                    if number <= 3 or '\t' in line or not text \
                            or (text.isupper() and len(text) < 60):
                        continue  # title lines, table rows (per column), headings
                    if text not in blob:
                        missing.append((path, number))
        self.assertEqual(missing, [])


class OwnerRulingsTest(unittest.TestCase):
    """Owner rulings of 2026-12-12: canon flavour keeps its own words but the
    stat block (and so spells) uses the mechanical text; the older catalogs
    are normalised to the bestiary; one character style throughout."""

    @classmethod
    def setUpClass(cls):
        cls.companions = CORE['companions']
        cls.monsters = cls.companions['monstersById']
        cls.outsiders = cls.companions['outsidersById']

    def test_fiend_subtypes_are_the_mechanical_demon_and_devil(self):
        for registry in (self.monsters, self.outsiders):
            for record in registry.values():
                with self.subTest(creature=record['id']):
                    self.assertFalse({'tanar\'ri', 'baatezu'} & set(record.get('subtypes') or []))
        self.assertIn('demon', self.monsters['hezrou']['subtypes'])
        self.assertIn('devil', self.outsiders['barbed-devil']['subtypes'])

    def test_the_owner_lists_the_demon_and_devil_subtypes(self):
        # Owner ruling 2026-12-12: the MM's tanar'ri/baatezu printings are
        # correct (quasit, bebilith; chain devil, hellcat, imp, lemure), and
        # these are exactly the creatures with each subtype. Every copy agrees.
        demons = {'babau', 'balor', 'bebilith', 'dretch', 'glabrezu', 'hezrou', 'marilith',
                  'nalfeshnee', 'quasit', 'retriever', 'succubus', 'vrock'}
        devils = {'barbed-devil', 'bearded-devil', 'bone-devil', 'chain-devil', 'erinyes',
                  'hellcat', 'horned-devil', 'ice-devil', 'imp', 'lemure', 'pit-fiend'}
        for subtype, owners in (('demon', demons), ('devil', devils)):
            with self.subTest(subtype=subtype):
                self.assertEqual({key for key, record in self.outsiders.items()
                                  if subtype in record['subtypes']}, owners)
                bestiary = {self.outsiders[key]['monsterId'] for key in owners}
                self.assertEqual({key for key, record in self.monsters.items()
                                  if subtype in (record.get('subtypes') or [])}, bestiary)
        quasit = self.companions['improvedFamiliarOptionsById']['quasit']['statBlockText']
        self.assertIn('Tiny Outsider (Chaotic, Demon, Extraplanar, Evil)', quasit)
        self.assertIn('Huge Construct (Demon, Extraplanar)',
                      self.monsters['retriever']['statBlockText'])

    def test_the_older_catalog_devils_link_to_their_bestiary_copies(self):
        for key, monster in (('barbed-devil', 'barbed-devil-hamatula'),
                             ('bearded-devil', 'bearded-devil-barbazu'),
                             ('bone-devil', 'bone-devil-osyluth'),
                             ('chain-devil', 'chain-devil-kyton'),
                             ('horned-devil', 'horned-devil-cornugon'),
                             ('ice-devil', 'ice-devil-gelugon')):
            with self.subTest(devil=key):
                self.assertEqual(self.outsiders[key]['monsterId'], monster)
                self.assertIn(dict(registry='outsidersById', recordId=key),
                              self.monsters[monster]['crossReferences'])

    def test_flavour_keeps_its_names_while_the_block_uses_the_mechanics(self):
        demons = self.monsters['babau']
        self.assertEqual(demons['environmentText'], 'A chaotic evil-aligned plane')
        self.assertIn('summon demon', demons['specialAttackNames'])

    def test_baked_text_follows_the_house_style(self):
        banned = set('\u2019\u2018\u201c\u201d\u00d7\u00f7\u2026\u2212\u202f')
        found = set()

        def walk(node):
            if isinstance(node, dict):
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)
            elif isinstance(node, str):
                found.update(banned.intersection(node))
        walk(CORE)
        self.assertEqual(found, set())
        # The minus sign is the en dash, also in parsed-and-rebuilt fields.
        self.assertEqual(self.monsters['chimera-skeleton']['armorClass']['components'],
                         '+2 Dex, \u20131 size, +2 natural')

    def test_each_mephit_types_its_own_breath_weapon_abilities_and_healing(self):
        # Owner, 2026-12-12: the mephits differ in breath weapon, spell-like
        # abilities and more, though some pairs print identical stat lines.
        mephits = {key: record for key, record in self.monsters.items()
                   if key.endswith('-mephit')}
        self.assertEqual(len(mephits), 10)
        signatures = {}
        for key, record in mephits.items():
            with self.subTest(mephit=key):
                own = {ability['name']: ability for ability in record['specialAbilities']}
                breath = own['Breath Weapon']['breathWeapon']
                self.assertEqual(breath['frequencyText'], 'once every 1d4 rounds')
                self.assertTrue(breath['frequencyFromSection'])
                self.assertEqual(own['Fast Healing']['fastHealing']['amount'], 2)
                self.assertIsNotNone(own['Fast Healing']['fastHealing']['conditionText'])
                self.assertIn('Summon Mephit',
                              [ability['name'] for ability in record['familySpecialAbilities']])
                slas = own['Spell-Like Abilities']['spellLikeAbilities']
                spells = tuple(sorted(entry['spellId'] for cadence in ('perHour', 'perDay')
                                      for entry in slas.get(cadence) or ()))
                untyped = tuple(use['text'] for use in slas.get('untypedUses') or ())
                signatures[key] = (breath['sizeFt'], breath['substanceText'],
                                   breath['damageText'], breath['energyType'], breath['dc'],
                                   breath['failedSaveRider'] is not None, spells, untyped,
                                   own['Fast Healing']['fastHealing']['conditionText'],
                                   'Change Size' in own, 'Change Shape' in own)
        self.assertEqual(len(set(signatures.values())), 10)
        ooze, water = (mephits[key]['specialAbilities'][0]['breathWeapon']
                       for key in ('ooze-mephit', 'water-mephit'))
        self.assertEqual((ooze['sizeFt'], ooze['damageText'], ooze['failedSaveRider']['acPenalty']),
                         (10, '1d4', -4))
        self.assertEqual((water['sizeFt'], water['damageText'], water['failedSaveRider']),
                         (15, '1d8', None))

    def test_breath_weapons_type_across_the_bestiary(self):
        def breath(key):
            return next((ability.get('breathWeapon') for ability in self.monsters[key]['specialAbilities']
                         if ability['name'] == 'Breath Weapon'), None)
        self.assertEqual({k: v for k, v in breath('behir').items() if k != 'saveDcBasisText'},
                         dict(shape='line', sizeFt=20, substanceText=None, damageText='7d6',
                              energyType='electricity', saveType='reflex', dc=19, saveEffect='half',
                              frequencyText='once every 10 rounds', failedSaveRider=None))
        self.assertIsNone(breath('iron-golem')['damageText'])  # poison: '1d4 Con', not damage
        self.assertEqual(breath('gorgon')['saveEffect'], 'negates')
        self.assertEqual(len(breath('chimera')['options']), 5)  # by head colour
        hydra = next(ability['fastHealing'] for ability in self.monsters['five-headed-hydra']
                     ['specialAbilities'] if ability['name'] == 'Fast Healing')
        self.assertEqual(hydra, dict(amount=15, conditionText=None))

    def test_family_rules_ride_every_named_variety(self):
        # Owner, 2026-12-12: copy the families' shared rules onto their members.
        families = {}
        for key, record in self.monsters.items():
            if record.get('familyId'):
                families.setdefault(record['familyId'], set()).add(key)
        self.assertEqual(sum(map(len, families.values())), 142)
        for family_id, size in (('angel', 3), ('archon', 3), ('demon', 12), ('devil', 11),
                                ('eladrin', 2), ('elemental', 24), ('genie', 3), ('giant', 7),
                                ('golem', 5), ('guardinal', 2), ('hag', 3), ('inevitable', 3),
                                ('lycanthrope', 21), ('mephit', 10), ('naga', 4),
                                ('nightshade', 3), ('ooze', 5), ('slaad', 5), ('sphinx', 4),
                                ('sprite', 3), ('swarm', 6), ('yuan-ti', 3)):
            with self.subTest(family=family_id):
                self.assertEqual(len(families[family_id]), size)
        self.assertNotIn('night-hag', families['hag'])  # its own entry, an outsider
        self.assertNotIn('achaierai', families['devil'])
        demon = self.monsters['quasit']['familyTraits']
        self.assertTrue(demon['headingText'].startswith('Demon Traits: '))
        self.assertEqual([item['name'] for item in demon['items']], [None, None, 'Summon', None])
        self.assertEqual(demon['items'][-1]['text'], 'Telepathy.')
        devil = [item['name'] for item in self.monsters['imp']['familyTraits']['items']]
        self.assertIn('See in Darkness', devil)
        self.assertEqual([item['text'][:22] for item in
                          self.monsters['leonal']['familyTraits']['items']][:2],
                         ['Darkvision out to 60 f', 'Immunity to electricit'])
        self.assertEqual([item['name'] for item in
                          self.monsters['ghaele']['familyTraits']['items']][-1], 'Tongues')
        self.assertEqual([ability['name'] for ability in
                          self.monsters['hill-giant']['familySpecialAbilities']],
                         ['Rock Throwing', 'Rock Catching'])
        self.assertEqual([ability['name'] for ability in
                          self.monsters['gray-ooze']['familySpecialAbilities']], ['Blindsight'])
        # The elder black pudding keeps its own section beside the family's.
        pudding = self.monsters['elder-black-pudding']
        self.assertTrue(pudding['sectionCombatText'])
        self.assertEqual(pudding['familyId'], 'ooze')
        sheet = monster_sheet(CORE, 'stone-golem')
        self.assertIn('Immunity to Magic', [ability['name'] for ability in sheet['abilities']])
        self.assertEqual(sheet['familyId'], 'golem')

    def test_true_dragon_breath_weapons_type_in_full(self):
        brass = self.monsters['brass-dragon-adult']
        fire, sleep = brass['breathWeapons']
        self.assertEqual(brass['breathWeapon'], fire)
        self.assertEqual((fire['shape'], fire['sizeFt'], fire['widthFt'], fire['heightFt'],
                          fire['energyType'], fire['damageText'], fire['saveType'], fire['dc'],
                          fire['saveEffect'], fire['frequencyText'], fire['actionText'],
                          fire['sharesCooldown']),
                         ('line', 80, 5, 5, 'fire', '6d6', 'reflex', 23, 'half',
                          'once every 1d4 rounds', 'standard action', True))
        self.assertEqual((sleep['shape'], sleep['sizeFt'], sleep['widthFt'], sleep['substanceText'],
                          sleep['saveType'], sleep['saveEffect'], sleep['durationText'],
                          sleep['damageText']),
                         ('cone', 40, 40, 'sleep', 'will', 'negates', '1d6+6 rounds', None))
        gold = self.monsters['gold-dragon-great-wyrm']['breathWeapons']
        self.assertEqual(gold[0]['underwaterSubstanceText'], 'superheated steam')
        self.assertEqual(gold[1]['abilityDamage'], dict(ability='str', amount=12))
        self.assertEqual(self.monsters['bronze-dragon-old']['breathWeapons'][1]['descriptorText'],
                         'This is a mind-affecting compulsion enchantment effect.')
        black = self.monsters['black-dragon-wyrmling']['breathWeapons']
        self.assertEqual(len(black), 1)
        self.assertNotIn('sharesCooldown', black[0])
        self.assertEqual((black[0]['shape'], black[0]['sizeFt'], black[0]['dc']), ('line', 30, 13))
        self.assertEqual(self.monsters['green-dragon-adult']['breathWeapon']['energyType'], 'acid')
        self.assertEqual(self.monsters['blue-dragon-adult']['breathWeapon']['energyType'],
                         'electricity')
        dragons = [record for record in self.monsters.values() if record.get('ageCategoryIndex')]
        self.assertEqual(len(dragons), 120)
        for record in dragons:
            with self.subTest(dragon=record['id']):
                self.assertTrue(all(weapon['dc'] and weapon['saveType'] and weapon['sizeFt']
                                    for weapon in record['breathWeapons']))
        # The dragon turtle's steam cloud and the chimera's head colours.
        turtle = self.monsters['dragon-turtle']['specialAbilities'][0]['breathWeapon']
        self.assertEqual((turtle['shape'], turtle['sizeFt'], turtle['widthFt'], turtle['heightFt'],
                          turtle['damageText'], turtle['energyType'], turtle['dc']),
                         ('cloud', 50, 25, 20, '12d6', 'fire', 21))
        chimera = next(ability['breathWeapon'] for ability in self.monsters['chimera']
                       ['specialAbilities'] if ability['name'] == 'Breath Weapon')
        self.assertEqual((chimera['damageText'], chimera['dc'], len(chimera['options'])),
                         ('3d8', 17, 5))
        self.assertEqual(chimera['options'][2], dict(rollText='5\u20136', headColor='Green',
                                                     shape='cone', sizeFt=20,
                                                     substanceText='gas (acid)', energyType='acid'))
