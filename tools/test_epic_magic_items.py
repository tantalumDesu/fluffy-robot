import unittest

from tools.core_cache import load_core


class EpicRandomGenerationTest(unittest.TestCase):
    """ELH slice 2: random epic magic item generation (Tables and procedure)."""

    def setUp(self):
        self.rg = load_core()['inventory']['epicMagicItems']['randomGeneration']

    def test_table_4_1_covers_the_d_percent_range(self):
        rows = self.rg['table41']['rows']
        self.assertEqual(self.rg['table41']['name'], 'RANDOM EPIC MAGIC ITEM GENERATION')
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[0], {'low': 1, 'high': 15, 'item': 'Armor and Shields',
                                   'referencedTable': 'Table 4–2'})
        self.assertEqual(rows[-1], {'low': 88, 'high': 100, 'item': 'Wondrous Items',
                                    'referencedTable': 'Table 4–25'})
        covered = [n for row in rows for n in range(row['low'], row['high'] + 1)]
        self.assertEqual(covered, list(range(1, 101)))
        # The Rods row's garbled reference (printed "Table 4-1 9") is fixed
        # to Table 4-19 per user ruling 2026-12-15; EPIC-MAGIC-ITEMS-AUDIT.md
        # records the adjudication.
        self.assertEqual(rows[3]['referencedTable'], 'Table 4–19')

    def test_no_epic_potions_or_wands(self):
        step = self.rg['steps']['generateType']
        self.assertTrue(step['excludesEpicPotionsAndWands'])
        self.assertIn('higher than 3rd level', step['reason'])
        self.assertIn('wands is 4th level', step['reason'])

    def test_special_quality_tables_by_weapon_class(self):
        tables = self.rg['specialQualityTables']
        heavy = tables['armor-shields-rings-rods-staffs-wondrous']['rows']
        self.assertEqual(heavy[0], {'low': 1, 'high': 1, 'text': 'The object is intelligent'})
        self.assertEqual(heavy[-1]['high'], 100)
        ranged = tables['ranged-weapons']['rows']
        self.assertEqual(ranged[0]['high'], 5)
        melee = tables['melee-weapons']['rows']
        self.assertEqual(len(melee), 5)
        self.assertIn('sheds light', melee[0]['text'])
        for group in tables.values():
            covered = [n for row in group['rows'] for n in range(row['low'], row['high'] + 1)]
            self.assertEqual(covered, list(range(1, 101)))

    def test_step_four_cross_references_the_dmg_charges_rules(self):
        self.assertIn('Charges, Doses, and Multiple Charges and Uses',
                      self.rg['steps']['rollCharges']['crossReference'])


class EpicArmorSliceTest(unittest.TestCase):
    """ELH slice 3: armor and shields (Tables 4-2..4-8, abilities, specific items)."""

    def setUp(self):
        self.armor = load_core()['inventory']['epicMagicItems']['armor']

    def test_seven_tables_are_range_complete(self):
        self.assertEqual(sorted(self.armor['tablesById']),
                         ['4–2', '4–3', '4–4', '4–5', '4–6', '4–7', '4–8'])
        for number, table in self.armor['tablesById'].items():
            covered = [n for row in table['rows']
                       for n in range(row['low'], row['high'] + 1)]
            self.assertEqual(covered, list(range(1, 101)), number)

    def test_base_price_rows_and_footnote(self):
        table = self.armor['tablesById']['4–2']
        self.assertEqual(table['rows'][0], {'low': 1, 'high': 1,
                                            'cells': ['+1 shield 1', '+1,000 gp'],
                                            'value': {'gp': 1000}})
        self.assertEqual(table['footnotes'],
                         ["1 Roll also on DUNGEON MASTER's Guide Table 8–7: Shield"])

    def test_special_ability_modifiers_are_typed(self):
        table = self.armor['tablesById']['4–6']
        self.assertEqual(table['rows'][0]['cells'][0], 'Great invulnerability (10/magic)')
        self.assertEqual(table['rows'][0]['value'], {'bonus': 4})

    def test_ability_descriptions_carry_their_trailers(self):
        abilities = self.armor['abilitiesById']
        self.assertEqual(len(abilities), 11)
        acid = abilities['armor-ability-acid-warding']
        self.assertEqual(acid['casterLevel'], '21st')
        self.assertEqual(acid['marketPrice'], '+6 bonus')
        self.assertIn('first 50 points of acid damage', acid['description'])
        # The tiered trailer's missing space was adjudicated 2026-12-16.
        great = abilities['armor-ability-great-invulnerability']
        self.assertEqual(great['casterLevel'],
                         '19th (10/magic), 20th (15/magic), 21st (5/epic), 22nd (10/epic)')
        self.assertEqual(great['marketPrice'],
                         '+4 bonus (10/magic), +5 bonus (15/magic), +6 bonus (5/epic), +7 bonus (10/epic)')

    def test_specific_items_carry_creation_trailers(self):
        items = self.armor['specificItemsById']
        self.assertEqual(len(items), 6)
        antimagic = items['specific-armor-antimagic-armor']
        self.assertEqual(antimagic['casterLevel'], '21st')
        self.assertEqual(antimagic['marketPrice'], '871,500 gp')
        self.assertEqual(antimagic['costToCreate'], '436,500 gp + 18,700 XP')
        self.assertIn('crafted of adamantine', antimagic['description'])
        celestial = items['specific-armor-armor-of-the-celestial-battalion']
        self.assertIn('Line of acid', celestial['description'])
        self.assertEqual(celestial['casterLevel'], '20th')


class EpicWeaponSliceTest(unittest.TestCase):
    """ELH slice 4: weapons (Tables 4-9..4-17, abilities, specific weapons)."""

    def setUp(self):
        self.weapon = load_core()['inventory']['epicMagicItems']['weapon']

    def test_nine_tables_are_range_complete(self):
        self.assertEqual(sorted(self.weapon['tablesById']),
                         ['4–10', '4–11', '4–12', '4–13', '4–14', '4–15', '4–16', '4–17', '4–9'])
        for number, table in self.weapon['tablesById'].items():
            if number == '4–17':
                continue  # held range garble pinned below
            covered = [n for row in table['rows']
                       for n in range(row['low'], row['high'] + 1)]
            self.assertEqual(covered, list(range(1, 101)), number)

    def test_ammunition_sub_rows_are_typed_under_their_parent(self):
        rows = self.weapon['tablesById']['4–14']['rows']
        ammunition = rows[0]
        self.assertEqual(ammunition['cells'], ['Ammunition'])
        self.assertEqual([sub['cells'][0] for sub in ammunition['subRows']],
                         ['Arrows (50)', 'Bolts, crossbow (50)', 'Bullets, sling (50)'])

    def test_adjudicated_finaldeath_range(self):
        rows = self.weapon['tablesById']['4–17']['rows']
        finaldeath, = [row for row in rows if row['cells'][0] == 'Finaldeath']
        # The transcription printed 79-64 (reversed); adjudicated to 79-84 on 2026-12-16.
        # Held verbatim until adjudicated; EPIC-MAGIC-ITEMS-AUDIT.md logs it.
        self.assertEqual((finaldeath['low'], finaldeath['high']), (79, 84))

    def test_base_price_and_type_determination(self):
        self.assertEqual(self.weapon['tablesById']['4–9']['rows'][0],
                         {'low': 1, 'high': 3, 'cells': ['+1', '+2,000 gp'],
                          'value': {'gp': 2000}})
        kind = self.weapon['tablesById']['4–11']['rows'][0]
        self.assertIn('Common melee weapon (roll on Table 4–12)', kind['cells'])

    def test_adjudicated_98_100_row_parses_normally(self):
        row = self.weapon['tablesById']['4–15']['rows'][-1]
        self.assertEqual((row['low'], row['high']), (98, 100))
        self.assertEqual(row['cells'], ['Roll twice again 2'])
        self.assertNotIn('heldTranscription', row)  # re-tabbed per ruling 2026-12-16

    def test_ability_and_specific_weapon_trailers(self):
        abilities = self.weapon['abilitiesById']
        self.assertEqual(len(abilities), 15)
        acid = abilities['weapon-ability-acidic-blast']
        self.assertEqual((acid['casterLevel'], acid['marketPrice']), ('21st', '+6 bonus'))
        weapons = self.weapon['specificItemsById']
        self.assertEqual(len(weapons), 12)
        backstabber = weapons['specific-weapon-backstabber']
        self.assertIn("+6 short sword", backstabber['description'])
        self.assertEqual(backstabber['casterLevel'], '21st')
        self.assertEqual(backstabber['marketPrice'], '770,310 gp')


class EpicSlotItemsSliceTest(unittest.TestCase):
    """ELH slice 5: rings, rods, scrolls, staffs, wondrous items (Tables 4-18..4-25)."""

    def setUp(self):
        self.slots = load_core()['inventory']['epicMagicItems']['slotItems']

    def test_eight_tables_and_two_section_series(self):
        self.assertEqual(sorted(self.slots['tablesById']),
                         ['4–18', '4–19', '4–20', '4–21', '4–22', '4–23', '4–24', '4–25'])
        for number in ('4–20', '4–21', '4–24', '4–25'):
            table = self.slots['tablesById'][number]
            covered = [n for row in table['rows']
                       for n in range(row['low'], row['high'] + 1)]
            self.assertEqual(covered, list(range(1, 101)), number)
        levels = self.slots['tablesById']['4–22']['sections']
        self.assertEqual([section['title'] for section in levels],
                         ['10th-Level Spell', '11th-Level Spell', '12th-Level Spell',
                          '13th-Level Spell', '14th-Level Spell', '15th-Level Spell',
                          '16th-Level Spell', '17th-Level Spell', '18th-Level Spell',
                          '19th-Level Spell'])
        meta = self.slots['tablesById']['4–23']['sections']
        self.assertEqual([section['title'] for section in meta],
                         [f'Metamagic ({n})' for n in range(1, 11)])

    def test_adjudicated_ranges_are_complete(self):
        # 4-18's `14-15` became `14-18` and 4-19's `05-16` became `09-16`
        # per ruling 2026-12-16; both ladders now cover 1-100 cleanly.
        rings = self.slots['tablesById']['4–18']
        covered = [n for row in rings['rows'] for n in range(row['low'], row['high'] + 1)]
        self.assertEqual(covered, list(range(1, 101)))
        rods = self.slots['tablesById']['4–19']
        self.assertEqual((rods['rows'][0]['low'], rods['rows'][0]['high']), (1, 8))
        self.assertEqual((rods['rows'][1]['low'], rods['rows'][1]['high']), (9, 16))
        covered = [n for row in rods['rows'] for n in range(row['low'], row['high'] + 1)]
        self.assertEqual(covered, list(range(1, 101)))

    def test_rapid_healing_entry_restored_with_description_gap_held(self):
        ring = self.slots['ringsById']['epic-ring-rapid-healing']
        self.assertEqual(ring['casterLevel'], '20th')  # the orphan trailer is reattached
        self.assertEqual(ring['description'], '')  # the printed description is lost
        self.assertIn('regenerate', ring['prerequisites'])

    def test_named_item_collections(self):
        self.assertEqual(len(self.slots['ringsById']), 13)
        self.assertEqual(len(self.slots['rodsById']), 15)
        self.assertEqual(len(self.slots['staffsById']), 13)
        self.assertEqual(len(self.slots['wondrousItemsById']), 15)
        self.assertNotIn('epic-rod-the-following-weapon-uses-of-the-rod-have-no-limits-on-their-use',
                         self.slots['rodsById'])

    def test_epic_protection_trailer_adjudicated(self):
        ring = self.slots['ringsById']['epic-ring-epic-protection']
        self.assertEqual(ring['casterLevel'], '20th')  # printed "20th:" -> "20th;"
        self.assertIn('1,280,000 gp (+8)', ring['marketPrice'])  # was (+3)
        self.assertIn('1,620,000 gp', ring['marketPrice'])  # was 1,620.000


class EpicIntelligentItemsSliceTest(unittest.TestCase):
    """ELH slice 6: intelligent items (Tables 4-26..4-35) under intelligentItemRules.epic."""

    def setUp(self):
        self.epic = load_core()['inventory']['intelligentItemRules']['epic']

    def test_mental_ability_scores_roll(self):
        rows = self.epic['mentalAbilityScoresRoll']['rows']
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]['highScore'], 'Intelligence')
        self.assertEqual((rows[0]['low'], rows[0]['high']), (1, 1))

    def test_capabilities_roll_types_the_counts(self):
        rows = self.epic['capabilitiesRoll']['rows']
        self.assertEqual(rows[0]['abilityScores'], 'Two 2d6+10, one 3d6')
        self.assertEqual(rows[0]['primaryAbilities'], 3)
        self.assertEqual(rows[0]['extraordinaryPowers'], 1)
        top = [row for row in rows if row['low'] == 72][0]
        self.assertEqual(top['awesomePowers'], 2)
        instruction = [row for row in rows if row['low'] == 74][0]
        self.assertIn('Roll again, but add 1d6', instruction['instruction'])

    def test_power_purpose_and_ego_tables(self):
        self.assertEqual(len(self.epic['primaryAbilitiesRoll']['rows']), 24)
        self.assertEqual(len(self.epic['extraordinaryPowersRoll']['rows']), 27)
        self.assertEqual(len(self.epic['awesomePowersRoll']['rows']), 21)
        self.assertEqual(len(self.epic['purposeRoll']['rows']), 11)
        self.assertEqual(len(self.epic['specialPurposePowersRoll']['rows']), 8)
        ego = self.epic['egoTable']['rows']
        self.assertEqual(ego[0], {'attribute': 'Each +1 enhancement of item up to +5',
                                  'points': 1})
        self.assertEqual(ego[1]['points'], 2)

    def test_prose_rules_are_anchored(self):
        self.assertIn('marketPriceModifierSource', self.epic)
        self.assertIn('egoRuleSource', self.epic)
        self.assertIn('purposeRuleSource', self.epic)
        self.assertEqual(self.epic['status'], 'typed')


class EpicArtifactsSliceTest(unittest.TestCase):
    """ELH slice 7: artifacts, merged into inventory.artifactsById."""

    def setUp(self):
        self.artifacts = load_core()['inventory']['artifactsById']
        self.elh = {key: value for key, value in self.artifacts.items()
                    if value.get('source', {}).get('file') == 'CREATING EPIC MAGIC ITEMS.txt'}

    def test_fifteen_elh_artifacts_with_tiers(self):
        self.assertEqual(len(self.elh), 15)
        self.assertEqual(len(self.artifacts), 30)  # 15 DMG + 15 ELH
        self.assertEqual(len([a for a in self.elh.values() if a['tier'] == 'minor']), 7)
        self.assertEqual(len([a for a in self.elh.values() if a['tier'] == 'major']), 8)
        for key, entry in self.elh.items():
            self.assertEqual(entry['itemId'], 'artifact:' + key)
            self.assertEqual(entry['resolution'], 'reference-only')

    def test_everfull_purse_trailer(self):
        purse = self.artifacts['everfull-purse']
        self.assertEqual(purse['name'], 'Everfull Purse')
        self.assertEqual(purse['casterLevel'], '20th')
        self.assertEqual(purse['weight'], '1/2 lb')
        self.assertIn('single gold coin into many overnight', purse['description'])

    def test_major_artifact_without_trailer(self):
        gauntlet = self.artifacts['iron-gauntlet-of-hextor']
        self.assertEqual(gauntlet['tier'], 'major')
        self.assertNotIn('casterLevel', gauntlet)  # the entry carries no stat line
        self.assertIn('implosion', gauntlet['description'])

    def test_apostrophe_slugs_follow_dmg_style(self):
        self.assertIn('olidammaras-dice', self.artifacts)
        self.assertIn('cup-and-talisman-of-alakbar', self.artifacts)
        dice = self.artifacts['olidammaras-dice']
        self.assertEqual(dice['weight'], '—')
