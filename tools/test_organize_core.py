import json
import unittest

from tools.character_advancement import apply_xp_award, character_level_grants, level_for_xp, minimum_xp
from tools.core_cache import load_core
from tools.magic_item_prices import price_to_cp
from tools.organize_core import GROUPS, PATH, ROOT, build, lines
from tools.organize_core import canon_path


class CoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_idempotent_and_lossless(self):
        core = self.core
        self.assertEqual(build(core), core)
        meta = core['meta'].copy()
        meta.update(schema='old', validation={'ok': True}, counts={'rules': 3})
        meta['rules'] = core['mechanics']['lookups']
        legacy = {'meta': meta, **{key: core[group][key] for group, keys in GROUPS.items() for key in keys}}
        legacy['spells'] = [dict(spell, description=spell['longDescription'], summary=spell['shortDescription'])
                            for spell in legacy['spells']]
        self.assertEqual(build(legacy), core)

    def test_core_omits_superseded_metadata_and_bonus_spell_lookup(self):
        self.assertFalse({'revision', 'generatedAt', 'legacyCounts', 'legacyValidation'} & self.core['meta'].keys())
        mechanics = self.core['mechanics']
        self.assertNotIn('bonusSpellsTable', mechanics['lookups'])
        rule = next(rule for rule in mechanics['rules'] if rule['id'] == 'ability-modifiers-and-bonus-spells')
        self.assertTrue(rule['table'])
        self.assertNotIn('note', rule['source'])

    def test_level_loss_uses_recorded_grants_without_fallbacks(self):
        level_loss = self.core['mechanics']['levelLoss']
        self.assertTrue(level_loss['requiresRecordedLevelGrants'])
        self.assertFalse({'unknownAbilityGain', 'unknownSkillPurchases'} & level_loss.keys())
        reference = next(rule for rule in self.core['effects']['specialAbilities'] if rule['id'] == 'level-loss')
        self.assertIn('Use the recorded grants', reference['summary'])
        self.assertNotIn('highest-ranked', reference['summary'])

    def test_tactical_ground_movement_keeps_minimum_move_distinct_from_step(self):
        ground = self.core['mechanics']['tacticalGroundMovement']
        self.assertEqual(ground['source']['file'], 'COMBAT STATISTICS.txt')
        self.assertEqual(ground['diagonals']['alternatingSquareCosts'], [1, 2])
        self.assertEqual(ground['difficultTerrain']['diagonalCostSquares'], 3)
        self.assertEqual(ground['minimumMovement'], dict(action='full-round', distanceFt=5,
                                                         provokes=True, isFiveFootStep=False))

    def test_creature_role_flags_overlap_without_granting_packages(self):
        from tools.creature_roles import creature_options_by_role

        paladin = creature_options_by_role(self.core, 'paladin-mount')
        mounts = creature_options_by_role(self.core, 'mount')
        self.assertLessEqual(paladin.keys(), mounts.keys())
        self.assertIn('pegasus', paladin)
        self.assertFalse(paladin['warhorse-heavy']['paladinMountRequiresApproval'])
        self.assertTrue(paladin['dog-riding']['paladinMountRequiresApproval'])
        self.assertTrue(paladin['pegasus']['paladinMountRequiresApproval'])
        self.assertTrue(paladin['worg']['paladinMountRequiresApproval'])
        self.assertTrue(paladin['worg']['paladinMountAdvancementNeedsReview'])
        self.assertEqual(set(paladin['dog-riding']['roleFlags']),
                         {'mount', 'paladin-mount', 'animal-companion'})
        self.assertIn('hippogriff', creature_options_by_role(self.core, 'familiar'))
        self.assertIn('hippogriff', mounts)
        self.assertIn('ox', creature_options_by_role(self.core, 'beast-of-burden'))

    def test_creature_acquisition_fields_follow_combat_stats(self):
        catalog = self.core['companions']
        records = [*(v for v in catalog['improvedFamiliarOptionsById'].values() if 'statBlockText' in v),
                   *(v for v in catalog['creaturesById'].values() if 'minimumEffectiveDruidLevel' in v)]
        for record in records:
            with self.subTest(creature=record['id']):
                labels = record['statBlockText'].splitlines()
                field = ('Minimum Effective Druid Level' if 'minimumEffectiveDruidLevel' in record
                         else 'Minimum Effective Arcane Caster Level')
                self.assertLess(labels.index('Fort / Ref / Will'), labels.index(field))
                self.assertLess(labels.index(field), labels.index('Challenge Rating'))

    def test_spell_descriptions_have_no_aliases(self):
        for spell in self.core['magic']['spells']:
            self.assertNotIn('description', spell)
            self.assertNotIn('summary', spell)
            self.assertTrue(spell['longDescription'].strip())
            self.assertTrue(spell['shortDescription'].strip())

    def test_ki_strike_tier_effects_carry_their_own_levels(self):
        monk = next(row for row in self.core['progression']['classes'] if row['id'] == 'monk')
        ki_strike = next(ability for ability in monk['abilities'] if ability['id'] == 'ki-strike')
        levels = {effect['display']: effect['level'] for effect in ki_strike['effects']}
        self.assertEqual(levels, {'counts as magic': 4, 'counts as lawful': 10, 'counts as adamantine': 16})
        for level, lead in ((10, 'At 10th level, her unarmed attacks are also treated as lawful'),
                            (16, 'At 16th level, her unarmed attacks are treated as adamantine')):
            self.assertTrue(any(lead in line for line in lines('MONK.txt')), lead)

    def test_multiclass_and_spell_references(self):
        classes = {row['id']: row for row in self.core['progression']['classes']}
        self.assertEqual(sum(classes[id_]['progression'][0]['fort'] for id_ in ('fighter', 'barbarian')), 4)
        spell_ids = {spell['id'] for spell in self.core['magic']['spells']}
        self.assertTrue(set(self.core['effects']['spellEffectsBySpellId']) <= spell_ids)
        for spell_list in self.core['magic']['spellLists']:
            for level in spell_list['levels']:
                self.assertTrue(set(level['spellIds']) <= spell_ids)

    def test_progression_rules(self):
        core = self.core
        rules = {r['id']: r for r in core['mechanics']['rules']}
        for rule_id in core['progression']['ruleIds']:
            anchor = rules[rule_id]['source']
            text = canon_path(anchor['file']).read_text(encoding='utf-8').splitlines()
            self.assertTrue(text[anchor['line'] - 1].startswith(anchor['headingOrLead']))
        wealth = rules['starting-wealth-by-class']['mechanic']['byClassId']
        self.assertEqual(len(wealth), 11)
        for class_id, entry in wealth.items():
            anchor = entry['source']
            self.assertEqual(anchor['file'], class_id.upper() + '.txt')
            text = canon_path(anchor['file']).read_text(encoding='utf-8').splitlines()
            self.assertTrue(text[anchor['line'] - 1].startswith('Starting Wealth: ' + entry['roll'] + ' gp'))
        self.assertEqual(wealth['monk']['averageCp'], 1250)
        xp = rules['character-advancement']['mechanic']
        benefits = rules['ability-increases-and-feats']['mechanic']
        self.assertEqual([minimum_xp(level, xp) for level in (1, 2, 3, 4, 5, 20, 21)],
                         [0, 1000, 3000, 6000, 10000, 190000, 210000])
        for level in (2, 4, 12, 21, 24, 10**9):
            boundary = minimum_xp(level, xp)
            self.assertEqual(level_for_xp(boundary - 1, xp), level - 1)
            self.assertEqual(level_for_xp(boundary, xp), level)
        self.assertEqual(character_level_grants(1, benefits), {'generalFeatChoices': 1, 'abilityScoreIncrease': 0})
        result = apply_xp_award(3, 5000, 6000, xp, benefits)
        self.assertEqual((result['xp'], result['characterLevel'], result['discardedXp']), (9999, 4, 1001))
        self.assertEqual(result['grants'], [{'characterLevel': 4, 'generalFeatChoices': 0, 'abilityScoreIncrease': 1}])
        self.assertEqual(apply_xp_award(4, 6000, 0, xp, benefits)['grants'], [])
        self.assertEqual(apply_xp_award(20, 209999, 1, xp, benefits)['grants'],
                         [{'characterLevel': 21, 'generalFeatChoices': 1, 'abilityScoreIncrease': 0}])
        self.assertEqual(character_level_grants(24, benefits), {'generalFeatChoices': 1, 'abilityScoreIncrease': 1})
        skills = rules['skill-points-and-ranks']['mechanic']
        self.assertEqual((skills['purchaseClassSkillScope'], skills['capClassSkillScope']), ('class-advanced', 'any-class-taken'))
        self.assertEqual(skills['crossClassRanksPerPoint'], 0.5)
        self.assertEqual(rules['multiclassing-progression']['mechanic']['startingBenefits'], 'first-character-level-only')
        option = core['rulesets']['optionsById']['multiclass-xp-penalty']
        self.assertTrue(option['defaultEnabled'])
        self.assertFalse(core['rulesets']['byId']['baseline'].get('disabledOptionIds', []))
        self.assertEqual(rules[option['ruleId']]['mechanic']['percentPerClass'], 20)

    def test_mundane_weights_match_source(self):
        items = self.core['inventory']['itemsById']
        text = canon_path('MUNDANE ITEMS.txt').read_text(encoding='utf-8').splitlines()
        gear = [item for item in items.values() if item['kind'] == 'gear']
        self.assertEqual(sum(1 + len(item.get('aliases', [])) for item in gear), len(text) - 2)
        for item in gear:
            for entry in [item, *item.get('aliases', [])]:
                row = text[entry['source']['line'] - 1].split('\t')
                self.assertEqual(item['weightLb'], float(row[3]), entry['name'])
        self.assertEqual(items['gear:backpack-empty']['weightLb'], 2)
        self.assertEqual(items['gear:fishhook']['weightLb'], 0.01)

    def test_mundane_prices_match_source(self):
        # Drift guard (DRIFT-AUDIT.md D1): the price column is denominated in gold
        # pieces ("Price (GP)"), so a bare cell parses through the canonical price
        # parser with its unit appended.
        items = self.core['inventory']['itemsById']
        text = canon_path('MUNDANE ITEMS.txt').read_text(encoding='utf-8').splitlines()
        gear = [item for item in items.values() if item['kind'] == 'gear']
        for item in gear:
            for entry in [item, *item.get('aliases', [])]:
                row = text[entry['source']['line'] - 1].split('\t')
                self.assertEqual(item['priceCp'], price_to_cp(row[2].strip() + ' gp'), entry['name'])

    @staticmethod
    def parse_weight_lb(cell):
        cell = cell.removesuffix(' lb.').lstrip('+')
        return 0.5 if cell == '1/2' else float(cell)

    def test_weapon_armor_costs_and_weights_match_source(self):
        # Drift guard (DRIFT-AUDIT.md D2): re-derive every anchored weapon/armor
        # cost and weight from its WEAPONS.txt / ARMOR.txt row. Canon spells the
        # priceless cases as 'special' (shields and spiked armor are priced as
        # armor) and '—' (unarmed strike); those entries carry no price.
        items = self.core['inventory']['itemsById']
        sources = {name: canon_path(name).read_text(encoding='utf-8').splitlines()
                   for name in ('WEAPONS.txt', 'ARMOR.txt')}
        checked = 0
        for item in items.values():
            for entry in [item, *item.get('aliases', [])]:
                src = entry.get('source') or {}
                if src.get('file') not in sources or 'line' not in src:
                    continue
                row = sources[src['file']][src['line'] - 1].split('\t')
                cost = row[1].strip()
                weight_cell = (row[6] if src['file'] == 'WEAPONS.txt' else row[8]).strip()
                if cost in ('special', '—', '-'):
                    self.assertIsNone(item['priceCp'], entry['name'])
                else:
                    self.assertEqual(item['priceCp'], price_to_cp(cost), f"{entry['name']} cost {cost!r}")
                self.assertEqual(item['weightLb'], self.parse_weight_lb(weight_cell), entry['name'])
                checked += 1
        self.assertEqual(checked, 98)  # every anchored row; a silent gap is drift

    def test_pack_animal_sources_and_purchase_choices(self):
        pack = self.core['inventory']['packAnimalsById']
        creatures = self.core['companions']['creaturesById']
        for key, limits in {
            'donkey': (50, 100, 150, 750), 'mule': (230, 460, 690, 3450), 'pony': (75, 150, 225, 1125),
            'ox': (400, 800, 1200, 6000), 'horse-light': (150, 300, 450, 2250),
            'horse-heavy': (200, 400, 600, 3000),
        }.items():
            capacity = creatures[pack[key]['creatureId']]['carryingCapacity']
            self.assertEqual(tuple(capacity[k] for k in ('lightLb', 'mediumLb', 'heavyLb', 'dragLb')), limits)
        self.assertNotIn('donkey-or-mule', pack)
        items = self.core['inventory']['itemsById']
        for animal, weight in [('donkey', 500), ('mule', 800)]:
            item = items[pack[animal]['purchaseItemId']]
            self.assertEqual((item['priceCp'], item['weightLb']), (800, weight))
            self.assertEqual(creatures[pack[animal]['creatureId']]['name'].lower(), animal)
        ox = creatures[pack['ox']['creatureId']]
        self.assertEqual((ox['role'], ox['abilityScores']['str'], ox['landSpeedFt']), ('pack-animal', 20, 30))
        self.assertEqual((ox['baseAttackBonus'], ox['grappleBonus'], ox['saves']['will']), (2, 11, 1))
        for profile in pack.values():
            beast = creatures[profile['creatureId']]
            self.assertNotIn('combatTrained', beast)
            if profile['id'] in ('horse-light', 'horse-heavy', 'pony'):
                self.assertEqual(beast['id'], profile['id'])
                self.assertTrue(beast['naturalWeapons'])
            else:
                self.assertEqual(beast['attacks'], [])
            self.assertNotIn('attackText', beast)
            self.assertNotIn('fullAttackText', beast)
        self.assertEqual(ox['skillText'], 'Listen +5, Spot +5')
        self.assertEqual(ox['featNames'], ['Alertness', 'Endurance'])
        self.assertEqual(ox['rulesOrigin'], 'Custom draft-animal rules')

    def test_equipment_and_companion_sources(self):
        inventory = self.core['inventory']
        creatures = self.core['companions']['creaturesById']
        self.assertEqual(inventory['itemsById']['weapon:dart']['weightLb'], 0.5)
        self.assertEqual(inventory['itemsById']['weapon:dart']['priceCp'], 50)
        self.assertEqual(inventory['itemsById']['armor:full-plate']['armorClassBonus'], 8)
        self.assertEqual(inventory['carryingCapacity'][9]['heavyLb'], 100)
        for animal in inventory['packAnimalsById'].values():
            self.assertIn(animal['purchaseItemId'], inventory['itemsById'])
            if animal['creatureId']:
                self.assertIn(animal['creatureId'], creatures)
        ape = creatures['ape']
        self.assertEqual((ape['minimumEffectiveDruidLevel'], ape['effectiveLevelAdjustment']), (4, -3))
        for creature in creatures.values():
            anchor = creature['source']
            text = canon_path(anchor['file']).read_text(encoding='utf-8').splitlines()
            self.assertEqual(text[anchor['line'] - 1], creature['name'])
            self.assertEqual(set(creature['abilityScores']), set(('str', 'dex', 'con', 'int', 'wis', 'cha')))

    def test_canonical_core_shapes_have_no_mechanical_mirrors(self):
        from tools.creature_size import race_size_id

        sizes = self.core['mechanics']['sizeCategoriesById']
        for race in self.core['progression']['races']:
            self.assertIn(race_size_id(self.core, race['id']), sizes)
            self.assertTrue(all('size' not in race[block] for block in ('own', 'effective')))
        drow = next(r for r in self.core['progression']['races'] if r['id'] == 'drow')
        self.assertNotIn('sizeId', drow)
        self.assertEqual(race_size_id(self.core, 'drow'), 'medium')
        for catalog in ('creaturesById', 'improvedFamiliarOptionsById'):
            for creature in self.core['companions'][catalog].values():
                if 'creatureId' in creature:
                    self.assertIn(creature['creatureId'], self.core['companions']['creaturesById'])
                    self.assertNotIn('statBlockText', creature)
                    continue
                self.assertIn(creature['sizeId'], sizes)
                self.assertNotIn('size', creature)
                self.assertNotIn('saddleSizeId', creature['mountProfile'])
        inventory = self.core['inventory']
        for link in inventory['packAnimalsById'].values():
            self.assertIn(link['creatureId'], self.core['companions']['creaturesById'])
            self.assertIn(link['purchaseItemId'], inventory['itemsById'])
            self.assertNotIn('carryingCapacity', link)
            self.assertNotIn('initialTraining', link)
        self.assertNotIn('sheetConditionRulesById', self.core['effects'])
        self.assertNotIn('castingProfilesByClassId', self.core['magic'])
        for policy in self.core['magic']['castingPoliciesByClassId'].values():
            self.assertFalse({'tradition', 'mode', 'spellListId', 'allowsDomainSlots'} & policy.keys())


if __name__ == '__main__':
    unittest.main()
