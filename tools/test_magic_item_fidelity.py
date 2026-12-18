"""Re-derive magic-item typed data from the source tables and compare with core.

Every check re-parses the cited source lines independently, so a transcription
edit that is not re-stamped fails here; nothing is sampled — full tables are
compared row by row. This is the machine-checkable half of the fidelity audit
in CANON-AUDIT.md; the source prose itself stays the baseline.
"""
import json
import re
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH, ROOT
from tools.organize_core import canon_path

MULT = {'pp': 1000, 'gp': 100, 'sp': 10, 'cp': 1}


def coins_to_cp(text):
    return sum(int(n.replace(',', '')) * MULT[unit]
               for n, unit in re.findall(r'([\d,]+) (pp|gp|sp|cp)', text))


def source_lines(name):
    return canon_path(name).read_text(encoding='utf-8').splitlines()


class CreationEconomyFidelityTest(unittest.TestCase):
    """MAGIC ITEM CREATION.txt numeric rules against the typed parameters."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.crafting = cls.core['inventory']['magicItemCreation']['crafting']

    def test_supplies_half_and_xp_one_twentyfifth(self):
        text = source_lines('MAGIC ITEM CREATION.txt')[11]
        self.assertIn('half of the base price in gp and 1/25 of the base price in XP', text)
        self.assertEqual(self.crafting['suppliesPriceRatio'], [1, 2])
        self.assertEqual(self.crafting['xpBasePriceGpRatio'], [1, 25])

    def test_work_days_and_hours(self):
        days = source_lines('MAGIC ITEM CREATION.txt')[17]
        hours = source_lines('MAGIC ITEM CREATION.txt')[19]
        self.assertIn('one day per 1,000 gp', days)
        self.assertIn('8 hours each day', hours)
        self.assertEqual(self.crafting['basePriceGpPerDay'], 1000)
        self.assertEqual(self.crafting['workHoursPerDay'], 8)
        self.assertEqual(self.crafting['minimumDays'], 1)

    def test_double_weapons_count_as_two_weapons(self):
        self.assertIn('treated as creating two weapons', source_lines('MAGIC ITEM CREATION.txt')[57])
        self.assertEqual(self.crafting['doubleWeaponAccounting'], 'per-head')

    def test_enhancement_cl_is_three_times_the_bonus(self):
        for text in source_lines('MAGIC ITEM CREATION.txt'):
            if 'at least three times the enhancement bonus' in text:
                break
        else:
            self.fail('The three-times CL rule is missing from the source')
        effects = self.core['inventory']['magicItemCreation']['effectsById']
        for tier in range(1, 6):
            self.assertEqual(effects[f'weapon-enhancement-{tier}']['minimumCasterLevel'], tier * 3)
            self.assertEqual(effects[f'armor-enhancement-{tier}']['minimumCasterLevel'], tier * 3)


class CreationPolicyFidelityTest(unittest.TestCase):
    """Creation-policy facts the audit promoted from prose into typed data."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.crafting = cls.core['inventory']['magicItemCreation']['crafting']
        cls.limits = cls.core['inventory']['magicItemCreation']['limits']
        cls.recipes = cls.core['inventory']['magicItemCreation']['recipesById']

    def test_xp_components_add_five_gp_each(self):
        text = source_lines('MAGIC ITEM CREATION.txt')[15]
        m = re.search(r'Each XP in the component costs adds (\d+) gp', text)
        self.assertIsNotNone(m, text)
        self.assertEqual(self.crafting['xpComponentMarketGpPerXp'], int(m[1]))

    def test_potions_brew_in_one_day_and_costs_commit_at_start(self):
        text = source_lines('MAGIC ITEM CREATION.txt')[17]
        self.assertIn('Potions are an exception to this rule; they always take just one day to brew', text)
        self.assertIn('The character must spend the gold and XP at the beginning', text)
        self.assertEqual(self.crafting['potionBrewingDays'], 1)
        self.assertEqual(self.crafting['spendTiming'], 'at-start')

    def test_one_item_at_a_time_and_wasted_materials(self):
        text = source_lines('MAGIC ITEM CREATION.txt')[21]
        self.assertIn('work on only one item at a time', text)
        self.assertIn('all materials used and XP spent on the under-construction item are wasted', text)
        self.assertTrue(self.crafting['oneItemAtATime'])
        self.assertTrue(self.crafting['switchWastesMaterials'])

    def test_prerequisite_spell_policy_differs_by_family(self):
        armor = source_lines('MAGIC ITEM CREATION.txt')[37]
        weapon = source_lines('MAGIC ITEM CREATION.txt')[53]
        self.assertIn('must provide any material components or focuses the spells require, and must pay any XP costs', armor)
        self.assertIn('need not provide any material components', weapon)
        self.assertIn('nor are any XP costs inherent in a prerequisite spell incurred', weapon)
        self.assertEqual({key: value for key, value in self.recipes['magic-armor-shield']['prerequisiteSpellPolicy'].items()
                          if key != 'source'},
                         dict(componentsRequired=True, xpCostIncurred=True, slotsExpendedDaily=True))
        self.assertEqual({key: value for key, value in self.recipes['magic-weapon']['prerequisiteSpellPolicy'].items()
                          if key != 'source'},
                         dict(componentsRequired=False, xpCostIncurred=False, slotsExpendedDaily=True))
        for key in self.recipes:
            self.assertTrue(self.recipes[key]['prerequisiteSpellPolicy']['slotsExpendedDaily'], key)

    def test_glow_decision_is_binding_and_weapon_only(self):
        text = source_lines('MAGIC ITEM CREATION.txt')[55]
        self.assertIn('decide if the weapon glows or not', text)
        self.assertIn('once the item is finished, the decision is binding', text)
        decisions = self.recipes['magic-weapon']['creationDecisions']
        self.assertEqual([{key: value for key, value in row.items() if key != 'source'} for row in decisions],
                         [dict(id='glow', binding=True)])
        self.assertNotIn('creationDecisions', self.recipes['magic-armor-shield'])

    def test_actual_bonus_cap_is_five_but_pricing_runs_to_ten(self):
        weapon_note = source_lines('MAGICAL WEAPON TABLES.txt')[15]
        armor_note = source_lines('MAGICAL ARMOR TABLES.txt')[self.limits['actualSources'][1]['line'] - 1]
        self.assertIn('can\'t actually have a bonus higher than +5', weapon_note.replace('\'', '\''))
        self.assertIn('bonuses higher than +5', armor_note)
        self.assertEqual(self.limits['actualBonusCapByKind'], {'weapon': 5, 'armor': 5, 'shield': 5})
        self.assertEqual(self.limits['effectiveBonusCapByKind'], {'weapon': 10, 'armor': 10, 'shield': 10})

    def test_wand_and_staff_creation_charges(self):
        charges = self.core['inventory']['magicAccessoryTables']['creationChargesByFamilyId']
        wand_text = source_lines('SCROLLS STAVES AND WANDS.txt')[charges['wand']['source']['line'] - 1]
        staff_text = source_lines('SCROLLS STAVES AND WANDS.txt')[charges['staff']['source']['line'] - 1]
        self.assertIn(f"Each wand has {charges['wand']['charges']} charges when created", wand_text)
        self.assertIn(f"A staff has {charges['staff']['charges']} charges when created", staff_text)


class PriceTableFidelityTest(unittest.TestCase):
    """Bonus, masterwork, ability, and named-item prices re-parsed from sources."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.pricing = cls.core['inventory']['magicItemCreation']['pricing']

    def test_bonus_price_tables(self):
        for table, path in (('weaponByEffectiveBonus', 'MAGICAL WEAPON TABLES.txt'),
                            ('armorShieldByEffectiveBonus', 'MAGICAL ARMOR TABLES.txt')):
            src = {}
            for i, raw in enumerate(source_lines(path), 1):
                m = re.fullmatch(r'\+?(\d+)[^\t]*\t.*?([\d,]+ gp)(?: \d+ sp)?\r?', raw)
                if m and 1 <= i <= 15:
                    src[int(m[1])] = (coins_to_cp(m[2]), i)
            self.assertEqual(sorted(src), list(range(1, 11)), path)
            for bonus, record in self.pricing[table].items():
                price, line_no = src[int(bonus)]
                self.assertEqual(record['priceCp'], price, (table, bonus))
                self.assertEqual(record['source']['line'], line_no, (table, bonus))

    def test_masterwork_surcharge_rows(self):
        src = {}
        for path in ('MAGICAL WEAPON TABLES.txt', 'MAGICAL ARMOR TABLES.txt'):
            rows = {}
            for i, raw in enumerate(source_lines(path), 1):
                m = re.fullmatch(r'([^\t\r]+)\t\+([\d,]+ (?:pp|gp|sp|cp)(?: [\d,]+ (?:pp|gp|sp|cp))*)\r?', raw)
                if m:
                    rows[i] = coins_to_cp(m[2])
            src[path] = rows
        for key, record in self.pricing['masterworkByNameId'].items():
            line_no = record['source']['line']
            self.assertIn(line_no, src.get(record['source']['file'], {}), key)
            self.assertEqual(record['priceCp'], src[record['source']['file']][line_no], key)

    def test_double_weapon_masterwork_is_doubled(self):
        prices = self.pricing['masterworkByNameId']
        self.assertEqual(prices['quarterstaff']['priceCp'], 60000, '600 gp = two heads of +300')
        self.assertEqual(prices['axe-orc-double']['priceCp'], 66000, '60 gp base + 600 gp')
        self.assertEqual(prices['sword-two-bladed']['priceCp'], 70000, '100 gp base + 600 gp')

    def test_ability_price_tables(self):
        melee, ranged, armor = [], [], []
        for i, raw in enumerate(source_lines('MAGICAL WEAPON TABLES.txt'), 1):
            m = re.fullmatch(r'([^\t\r]+)\t\+(\d+) bonus(?:\t.*)?\r?', raw)
            if m and 101 < i < 130:
                melee.append((i, int(m[2])))
            if m and 131 < i < 151:
                ranged.append((i, int(m[2])))
        for i, raw in enumerate(source_lines('MAGICAL ARMOR TABLES.txt'), 1):
            m = re.fullmatch(r'([^\t\r]+)\t\+(\d+) bonus(?:\t.*)?\r?', raw)
            if m and 39 < i < 73:
                armor.append((i, ('bonus', int(m[2]))))
            m = re.fullmatch(r'([^\t\r]+)\t\+([\d,]+ (?:pp|gp|sp|cp)(?: [\d,]+ (?:pp|gp|sp|cp))*)\r?', raw)
            if m and 39 < i < 73:
                armor.append((i, ('price', coins_to_cp(m[2]))))
        typed_melee = {r['source']['line']: r for r in self.pricing['propertyTablesById']['melee'].values()}
        typed_armor = {r['source']['line']: r for r in self.pricing['propertyTablesById']['armor-shield'].values()}
        typed_ranged = {r['source']['line']: r for r in self.pricing['propertyTablesById']['ranged'].values()}
        for line_no, value in melee:
            record = typed_melee.get(line_no)
            self.assertIsNotNone(record, f'no typed melee ability for line {line_no}')
            self.assertEqual(record.get('bonusEquivalent'), value, line_no)
        for line_no, value in ranged:
            record = typed_ranged.get(line_no)
            self.assertIsNotNone(record, f'no typed ranged ability for line {line_no}')
            self.assertEqual(record.get('bonusEquivalent'), value, line_no)
        for line_no, (kind, value) in armor:
            record = typed_armor[line_no]
            self.assertEqual(record.get('bonusEquivalent' if kind == 'bonus' else 'flatPriceCp'),
                             value, line_no)
        self.assertEqual(len(melee), len(typed_melee))
        self.assertEqual(len(ranged), len(typed_ranged))
        self.assertEqual(len(armor), len(typed_armor))

    def test_named_items_match_their_rows(self):
        for key, record in self.pricing['specificItemsById'].items():
            raw = source_lines(record['source']['file'])[record['source']['line'] - 1].rstrip('\r\n')
            m = re.fullmatch(r'([^\t\r]+)\t([\d,]+ (?:pp|gp|sp|cp)(?: [\d,]+ (?:pp|gp|sp|cp))*)', raw)
            self.assertIsNotNone(m, key)
            self.assertEqual(record['marketPriceCp'], coins_to_cp(m[2]), key)
            self.assertEqual(record['name'], m[1].strip(), key)

    def test_specific_named_items_are_reference_only(self):
        for record in self.pricing['specificItemsById'].values():
            self.assertEqual(record['status'], 'reference',
                             'named arms and armor are not executable until wired')


class AccessoryFidelityTest(unittest.TestCase):
    """Potion, ring, rod, wand, staff, and scroll rows re-parsed from sources."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.tables = cls.core['inventory']['magicAccessoryTables']['tablesById']

    def test_market_rows_match_their_lines(self):
        bad = []
        for key in ('potions-oils', 'rings', 'rods', 'wands', 'staffs', 'arcane-scrolls', 'divine-scrolls'):
            for rid, record in self.tables[key]['rowsById'].items():
                raw = source_lines(record['source']['file'])[record['source']['line'] - 1]
                prices = re.findall(r'([\d,]+(?: [\d,]+)* (?:pp|gp|sp|cp))', raw)
                if len(prices) != 1:
                    continue  # grouped rows keep shared pricing; covered by the join tests
                if record['priceCp'] != coins_to_cp(prices[0]):
                    bad.append((key, rid, record['priceCp'], prices[0]))
        self.assertEqual(bad, [])

    def test_scroll_spell_level_caster_level_ladder(self):
        ladder = []
        for i, raw in enumerate(source_lines('SCROLLS STAVES AND WANDS TABLES.txt'), 1):
            m = re.fullmatch(r'(\d|1st|2nd|3rd|4th|5th|6th|7th|8th|9th)\t(\d+)(st|nd|rd|th)\r?', raw.rstrip('\r\n'))
            if m and 10 < i < 22:
                ladder.append((m[1], int(m[2])))
        typed = {row['spellLevel']: row['casterLevel']
                 for row in self.tables['scroll-levels']['rowsById'].values()}
        for level_text, caster in ladder:
            level = 0 if level_text == '0' else int(level_text[0])
            self.assertEqual(typed[level], caster, level_text)

    def test_activation_timing_matches_prose(self):
        timing = self.core['inventory']['magicAccessoryTables']['activationTimingByMethodId']
        self.assertIn('standard action that doesn\'t provoke', source_lines('SCROLLS STAVES AND WANDS.txt')[296])
        self.assertIn('standard action', source_lines('POTIONS RINGS AND RODS.txt')[16])
        self.assertIn('provokes attacks of opportunity', source_lines('POTIONS RINGS AND RODS.txt')[16])
        self.assertIn('full-round action', source_lines('POTIONS RINGS AND RODS.txt')[22])
        self.assertEqual(timing['spell-trigger']['defaultAction'], 'standard')
        self.assertFalse(timing['spell-trigger']['provokes'])
        self.assertEqual(timing['spell-trigger']['longerTiming'], 'use-spell-casting-time')
        self.assertIn('works exactly like a spell prepared and cast the normal way',
                      source_lines('SCROLLS STAVES AND WANDS.txt')[30])
        self.assertEqual(timing['spell-completion']['actionFrom'], 'spell-casting-time')
        # 2026-12-07 corpus ruling: reading a scroll provokes (Table: Actions
        # in Combat; Spell Completion Items prose) with the on-the-defensive
        # option at Concentration DC 15 + spell level.
        self.assertIs(timing['spell-completion']['provokes'], True)
        self.assertEqual(timing['spell-completion']['provocationSource']['file'], 'ACTIONS IN COMBAT.txt')
        self.assertEqual(timing['spell-completion']['defensiveActivationSource']['file'], 'ACTIONS IN COMBAT.txt')
        self.assertEqual(timing['spell-completion']['arcaneSpellFailureTraditionIds'], ['arcane'])
        self.assertEqual(timing['consumable']['unconsciousRecipientAction'], 'full-round')


class EffectFidelityTest(unittest.TestCase):
    """CL, prerequisite spells, and combat claims against the prose descriptions."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.effects = cls.core['inventory']['magicItemCreation']['effectsById']
        cls.spell_names = {spell['id']: spell['name'].casefold() for spell in cls.core['magic']['spells']}

    def test_minimum_cl_matches_prose(self):
        bad = []
        for key, record in self.effects.items():
            m = re.search(r'\bCL (\d+)\w{0,2}\b', record.get('description') or '')
            if m and record.get('minimumCasterLevel') is not None:
                if int(m.group(1)) != record['minimumCasterLevel']:
                    bad.append((key, m.group(1), record['minimumCasterLevel']))
        self.assertEqual(bad, [])

    def test_prerequisite_spells_match_prose(self):
        feats = {'craft magic arms and armor', 'craft wand', 'craft rod', 'craft wondrous item',
                 'craft ring', 'brew potion', 'craft staff', 'craft psionic arms and armor'}
        bad = []
        for key, record in self.effects.items():
            m = re.search(r'\bCL \d+\w{0,2}; ([^.;]+(?:,[^.;]+)*?)\.(?:\s|$)', record.get('description') or '')
            if not m:
                continue
            parts = [part.strip().casefold() for part in m.group(1).split(',')]
            prose_spells = sorted({part for part in parts if part not in feats and part in self.spell_names.values()})
            typed_ids = (record.get('requiredSpellIds') or []) + (record.get('requiredAnySpellIds') or [])
            typed_spells = sorted({self.spell_names[sid] for sid in typed_ids if sid in self.spell_names})
            if prose_spells != typed_spells:
                bad.append((key, prose_spells, typed_spells))
        self.assertEqual(bad, [])

    def test_armor_abilities_require_enhancement_bonus(self):
        for key, record in self.effects.items():
            if key.startswith('armor-') and record.get('bonusEquivalent'):
                self.assertTrue(record.get('requiresEnhancement'), key)

    def test_typed_combat_claims(self):
        def prof(key):
            return self.effects[key].get('combatProfile') or {}
        self.assertEqual(prof('weapon-flaming')['extraDamage'][0]['dice'], '1d6')
        self.assertEqual(prof('weapon-flaming')['extraDamage'][0]['damageTypeId'], 'fire')
        self.assertFalse(prof('weapon-flaming')['initiallyActive'])
        self.assertEqual(prof('weapon-frost')['extraDamage'][0]['damageTypeId'], 'cold')
        self.assertEqual(prof('weapon-shock')['extraDamage'][0]['damageTypeId'], 'electricity')
        for key in ('weapon-flaming-burst', 'weapon-icy-burst', 'weapon-shocking-burst'):
            burst = [d for d in prof(key)['extraDamage'] if d['timing'] == 'confirmed-critical']
            self.assertTrue(burst and burst[0]['dieSides'] == 10, key)
        thundering = prof('weapon-thundering')['extraDamage'][0]
        self.assertEqual((thundering['dieSides'], thundering.get('diceCountFrom')),
                         (8, 'critical-multiplier-minus-one'))
        vicious = prof('weapon-vicious')['extraDamage']
        self.assertEqual((vicious[0]['dice'], vicious[0]['recipient']), ('2d6', 'target'))
        self.assertEqual((vicious[1]['dice'], vicious[1]['recipient']), ('1d6', 'wielder'))
        self.assertFalse(vicious[0]['multiplyOnCritical'])
        merciful = prof('weapon-merciful')
        self.assertEqual(merciful['extraDamage'][0]['dice'], '1d6')
        self.assertTrue(merciful['nonlethalWhenActive'] and merciful['initiallyActive'])
        holy = prof('weapon-holy')
        self.assertEqual(holy['extraDamage'][0]['targetAlignmentTag'], 'evil')
        self.assertEqual(holy.get('alignmentPropertyId'), 'holy')
        unholy = prof('weapon-unholy')
        self.assertEqual(unholy['extraDamage'][0]['targetAlignmentTag'], 'good')
        self.assertTrue(prof('weapon-speed')['extraFullAttackCount'] == 1
                        and prof('weapon-speed')['nonStackingGroup'] == 'haste-extra-attack')
        self.assertTrue(any(effect.get('abilityId') == 'con' and effect.get('amount') == 1
                            for effect in prof('weapon-wounding')['onHitEffects']))
        disruption = prof('weapon-disruption')['onHitEffects'][0]
        self.assertEqual((disruption['targetBaneFoeId'], disruption['saveId'], disruption['dc']),
                         ('undead', 'will', 14))
        self.assertTrue(self.effects['weapon-keen']['doublesThreatRange'])
        self.assertEqual(set(self.effects['weapon-keen']['requiredPhysicalDamageTypeIds']),
                         {'piercing', 'slashing'})
        bane = prof('weapon-bane')
        self.assertEqual(bane['conditionalEnhancementIncrease'], 2)
        self.assertEqual(bane['extraDamage'][0]['dice'], '2d6')
        self.assertGreaterEqual(len(bane['baneFoesById']), 20)
        for key, percent in (('armor-fortification-light', 25), ('armor-fortification-moderate', 75),
                             ('armor-fortification-heavy', 100)):
            self.assertEqual(prof(key)['fortificationPercent'], percent)
        for key, value in (('armor-spell-resistance-13', 13), ('armor-spell-resistance-15', 15),
                           ('armor-spell-resistance-17', 17), ('armor-spell-resistance-19', 19)):
            self.assertEqual(prof(key)['spellResistance'], value)
        for key, value in (('armor-acid-resistance', 10), ('armor-sonic-resistance', 10),
                           ('armor-acid-resistance-improved', 20), ('armor-sonic-resistance-improved', 20),
                           ('armor-acid-resistance-greater', 30), ('armor-sonic-resistance-greater', 30)):
            self.assertEqual(list(prof(key)['energyResistance'].values()), [value])
        self.assertTrue(prof('armor-ghost-touch')['armorCountsAgainstIncorporeal'])
        self.assertTrue(prof('weapon-ghost-touch')['ignoresIncorporealMissChance'])

    def test_reference_only_effects_have_no_combat_profiles(self):
        for key, record in self.effects.items():
            if record.get('status') == 'reference':
                self.assertNotIn('combatProfile', record, key)


class WondrousFidelityTest(unittest.TestCase):
    """Wondrous rows link completely; typed grants match their prose claims."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.wondrous = cls.core['inventory']['wondrousItemTables']

    def test_every_row_links_to_prose_without_conflicts(self):
        self.assertEqual(self.wondrous['unlinkedRowIds'], [])
        self.assertEqual(self.wondrous['priceConflicts'], [])

    def test_tiered_grants_match_prose_bounds(self):
        items = self.core['inventory']['itemsById']
        for name, stat, bonus in (('cloak-of-resistance', 'save', 'resistance'),
                                  ('amulet-of-natural-armor', 'natural-armor', 'enhancement'),
                                  ('bracers-of-armor', 'ac', 'armor')):
            for amount in range(1, 6):
                record = items[f'magic:wondrous:{name}-{amount}']
                grant = record['itemGrants'][0]['modifier']
                self.assertEqual((grant['statId'], grant['amount'], grant['bonusType']),
                                 (stat, amount, bonus), name)
                self.assertEqual(record['resolution'], 'supported-workflow')

    def test_bracers_of_armor_apply_against_incorporeal(self):
        items = self.core['inventory']['itemsById']
        grant = items['magic:wondrous:bracers-of-armor-2']['itemGrants'][0]['modifier']
        self.assertTrue(grant['appliesAgainstIncorporeal'])

    def test_untyped_wondrous_items_stay_reference_only(self):
        items = self.core['inventory']['itemsById']
        reference = [record for record in items.values()
                     if record.get('family') == 'wondrous' and record.get('resolution') != 'supported-workflow']
        self.assertGreater(len(reference), 1, 'a large wondrous corpus remains prose-only by design')
        for record in reference:
            self.assertNotIn('itemGrants', record)


if __name__ == '__main__':
    unittest.main()
