import json
import unittest
from pathlib import Path

from tools.character_advancement import minimum_xp
from tools.class_abilities import (class_proficiency_categories, class_sheet_modifiers,
                                   class_weapon_proficiencies, familiarity_proficiencies,
                                   favored_enemy_count, feature_snapshot, progression_row,
                                   racial_sheet_modifiers, rage_uses_per_day, situational_rows,
                                   sneak_attack_dice, turning_levels)
from tools.derived_stats import derive_sheet, sheet_inputs
from tools.level_history import replay_level_history


class ClassAbilitiesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads((Path(__file__).resolve().parents[1] / 'dnd-core.json').read_text())
        cls.track = next(r for r in cls.core['mechanics']['rules']
                         if r['id'] == 'character-advancement')['mechanic']

    def history(self, *classes):
        return replay_level_history(self.core, list(classes), xp=minimum_xp(len(classes), self.track))

    def sheet(self, classes, scores, race='human', **kwargs):
        history = self.history(*classes) if isinstance(classes, (list, tuple)) else classes
        return derive_sheet(self.core, history, race, scores, inputs=sheet_inputs(skill_ranks={}), **kwargs)

    def test_monk_sheet_numbers_gated_by_armor_and_load(self):
        scores = dict(str=10, dex=14, con=12, int=10, wis=18, cha=10)
        clean = self.sheet(['monk'] * 8, scores)
        # Wis +4 and the +1 table bonus apply unarmored; touch AC keeps them.
        self.assertEqual(clean['ac']['normal']['total'], 17)
        self.assertEqual(clean['ac']['touch']['total'], 17)
        self.assertEqual(clean['ac']['flatFooted']['total'], 15)
        self.assertEqual(clean['landSpeedFt'], 50)
        armored = self.sheet(['monk'] * 8, scores,
                             equipment=[dict(instanceId='armor', itemId='armor:studded-leather')])
        # Monk AC bonus (wis 4 + table 1) is lost; studded leather's own +3 remains.
        self.assertEqual(armored['ac']['normal']['total'], 15)
        self.assertEqual(armored['landSpeedFt'], 30)

    def test_barbarian_fast_movement_survives_medium_armor_but_not_heavy(self):
        scores = dict(str=14, dex=12, con=14, int=10, wis=10, cha=10)
        medium = self.sheet(['barbarian'] * 1, scores,
                            equipment=[dict(instanceId='armor', itemId='armor:studded-leather')])
        self.assertEqual(medium['landSpeedFt'], 40)
        heavy = self.sheet(['barbarian'] * 1, scores,
                           equipment=[dict(instanceId='armor', itemId='armor:half-plate')])
        self.assertEqual(heavy['landSpeedFt'], 20)

    def test_paladin_divine_grace_and_blackguard_dark_blessing_add_positive_charisma(self):
        saves = self.sheet(['paladin'] * 2, dict(str=10, dex=10, con=10, int=10, wis=10, cha=16))['saves']
        self.assertEqual((saves['fort'], saves['ref'], saves['will']), (6, 3, 3))
        negative = self.sheet(['paladin'] * 2, dict(str=10, dex=10, con=10, int=10, wis=10, cha=6))['saves']
        self.assertEqual(negative['fort'], 3)
        blackguard = self.sheet(['blackguard'] * 2, dict(str=10, dex=10, con=10, int=10, wis=10, cha=16))['saves']
        self.assertEqual((blackguard['fort'], blackguard['ref'], blackguard['will']), (6, 3, 3))

    def test_monk_diamond_soul_spell_resistance_and_duelist_initiative(self):
        core = self.core
        effects, _ = class_sheet_modifiers(core, {'monk': 15})
        resistance = next(e for e in effects if e.get('operation') == 'spell-resistance')
        self.assertEqual(resistance['amount'], 25)  # 10 + monk 15
        effects, _ = class_sheet_modifiers(core, {'duelist': 3})
        self.assertIn(('initiative', 2), [(e['statId'], e['amount']) for e in effects])

    def test_dwarven_defender_dodge_and_dragon_disciple_ladders(self):
        effects, _ = class_sheet_modifiers(self.core, {'dwarven-defender': 10})
        self.assertIn(('ac', 4), [(e['statId'], e['amount']) for e in effects
                                  if e.get('bonusType') == 'dodge'])
        effects, senses = class_sheet_modifiers(self.core, {'dragon-disciple': 8})
        by_stat = {e['statId']: e['amount'] for e in effects if e['statId'].startswith('ability:')}
        self.assertEqual(by_stat, {'ability:str': 4, 'ability:con': 2, 'ability:int': 2})
        armor = [e['amount'] for e in effects if e.get('bonusType') == 'natural-armor']
        self.assertEqual(armor, [3])
        effects, senses = class_sheet_modifiers(self.core, {'dragon-disciple': 10})
        by_stat = {e['statId']: e['amount'] for e in effects if e['statId'].startswith('ability:')}
        self.assertIn('ability:str', by_stat)
        self.assertEqual(senses.get('lowLightVision'), True)
        self.assertEqual(senses.get('blindsenseFt'), 30)

    def test_epic_monk_table_continues_ac_and_speed_ladders(self):
        effects, _ = class_sheet_modifiers(self.core, {'monk': 25})
        modifiers = [(e['statId'], e['amount']) for e in effects if e.get('statId')]
        self.assertIn(('ac', 5), modifiers)
        self.assertIn(('speed:land', 80), modifiers)

    def test_racial_save_bonuses_are_context_gated_and_halfling_all_saves_apply(self):
        effects, _, _ = racial_sheet_modifiers(self.core, 'dwarf')
        self.assertEqual(sum(1 for e in effects if e.get('requires', {}).get('saveAgainst') == 'poison'), 3)
        halfling, _, _ = racial_sheet_modifiers(self.core, 'halfling')
        self.assertEqual(sum(1 for e in halfling if e['statId'].startswith('save:') and 'requires' not in e), 3)
        fear = [e for e in halfling if e.get('requires', {}).get('saveAgainst') == 'fear']
        self.assertEqual(len(fear), 3)

    def test_sheet_senses_and_situational_rows(self):
        sheet = self.sheet(['sorcerer'] * 5 + ['dragon-disciple'] * 5,
                           dict(str=14, dex=10, con=12, int=10, wis=10, cha=14))
        self.assertEqual(sheet['senses'].get('blindsenseFt'), 30)
        self.assertTrue(sheet['situationalBonuses'])
        dwarf_sheet = self.sheet(['fighter'] * 2, dict(str=14, dex=10, con=14, int=10, wis=10, cha=10),
                                 race='dwarf')
        conditions = ' '.join(str(row.get('condition')) for row in dwarf_sheet['situationalBonuses'])
        self.assertIn('bull rushed or tripped', conditions)
        # The giant-AC dodge is a real context-gated effect, not an adjudication row.
        from tools.sheet_effects import modifier_total
        effects, _, _ = racial_sheet_modifiers(self.core, 'dwarf')
        giant = [(e, {}) for e in effects if e.get('requires', {}).get('attackerCreatureType') == 'giant']
        self.assertEqual(modifier_total('ac', giant, {'attackerCreatureType': 'giant'}), 4)
        self.assertEqual(modifier_total('ac', giant, {}), 0)

    def test_feature_snapshot_counts_and_feature_keys(self):
        snapshot = feature_snapshot(self.core, self.history(*(['rogue'] * 5 + ['assassin'] * 3)),
                                    owned_feats=(), feats_by_id=self.core['feats']['byId'])
        self.assertEqual(snapshot['sneakAttackDice'], 5)
        snapshot = feature_snapshot(self.core, self.history(*(['barbarian'] * 12)),
                                    owned_feats=(), feats_by_id=self.core['feats']['byId'])
        self.assertEqual(snapshot['rageUsesPerDay'], 4)
        self.assertEqual(favored_enemy_count({'ranger': 10}), 3)
        self.assertEqual(favored_enemy_count({}), 0)
        snapshot = feature_snapshot(self.core, self.history(*(['cleric'] * 5 + ['paladin'] * 4)),
                                    owned_feats=(), feats_by_id=self.core['feats']['byId'])
        self.assertIn('turn-or-rebuke-undead', snapshot['features'])
        self.assertIn('turn-or-rebuke-creatures', snapshot['features'])
        self.assertEqual(turning_levels(self.core, snapshot.keys() and {'cleric': 5, 'paladin': 4}), 6)
        self.assertEqual(turning_levels(self.core, {'cleric': 5, 'paladin': 3}), 5)
        snapshot = feature_snapshot(self.core, self.history(*(['wizard'] * 7)),
                                    owned_feats=(), feats_by_id=self.core['feats']['byId'])
        self.assertEqual(snapshot['maximumNormalSpellcasting'], 4)
        self.assertTrue(snapshot['arcaneCastingClass'])
        self.assertTrue(snapshot['hasFamiliar'])

    def test_weapon_familiarity_treats_racial_weapons_as_the_declared_category(self):
        categories, _ = class_proficiency_categories(self.core, {'fighter': 1})
        familiar = familiarity_proficiencies(self.core, 'dwarf', categories)
        self.assertIn('weapon:waraxe-dwarven', familiar)
        self.assertIn('weapon:urgrosh-dwarven', familiar)
        self.assertNotIn('weapon:waraxe-dwarven', familiarity_proficiencies(self.core, 'elf', categories))
        commoner, _ = class_proficiency_categories(self.core, {'commoner': 1})
        self.assertNotIn('weapon:waraxe-dwarven', familiarity_proficiencies(self.core, 'dwarf', commoner))
        gnome = familiarity_proficiencies(self.core, 'gnome', categories)
        self.assertIn('weapon:hammer-gnome-hooked', gnome)

    def test_racial_weapon_proficiencies_derive_from_the_race_record(self):
        # The 2026-12-04 racial sweep wired the race records' typed
        # weapon-proficiency lists into the same derivation as class grants:
        # the elf's bonus feats include the composite variants the prose names,
        # the minotaur's trait covers all simple weapons plus the greataxe, and
        # the drow's trait replaces the elf's proficiency per its prose.
        elf = class_weapon_proficiencies(self.core, {}, race_id='elf')
        self.assertEqual({i.split(':')[1] for i in elf},
                         {'longsword', 'rapier', 'longbow', 'longbow-composite',
                          'shortbow', 'shortbow-composite'})
        minotaur = class_weapon_proficiencies(self.core, {}, race_id='minotaur')
        names = {i.split(':')[1] for i in minotaur}
        simple = {i.split(':')[1] for i, item in self.core['inventory']['itemsById'].items()
                  if item.get('kind') == 'weapon' and item.get('proficiency') == 'simple'}
        self.assertEqual(names, simple | {'greataxe'})
        drow = class_weapon_proficiencies(self.core, {}, race_id='drow')
        self.assertEqual({i.split(':')[1] for i in drow},
                         {'crossbow-hand', 'rapier', 'sword-short'})

    def test_drain_history_audit_uses_class_feature_snapshot(self):
        from tools.drain_history import apply_permanent_level_loss, derive_level_loss_sheet
        core = self.core
        pick = dict(featId='natural-spell', choices={})
        grants = dict(hpGain=5, abilityIncreases={}, skillRanks={}, featChoices=[])
        actor = dict(classChoices=['druid'] * 6, xp=minimum_xp(6, self.track), maxHp=45,
                     featChoices=[pick],
                     abilityScores=dict(str=10, dex=10, con=14, int=10, wis=16, cha=10),
                     skillRanks={}, levelGrantsByLevel={str(level): grants for level in range(2, 7)})
        lost = apply_permanent_level_loss(core, actor, 'loss:1', 0)
        sheet = derive_level_loss_sheet(core, lost, 'human')
        records = {record['featId']: record for record in sheet['featPrerequisiteAudit']}
        # A 5th-level druid still has wild shape after losing one level, so the
        # class-feature snapshot keeps Natural Spell eligible.
        self.assertEqual(records['natural-spell']['status'], 'eligible')


if __name__ == '__main__':
    unittest.main()

    def test_class_weapon_proficiencies_read_the_prose_qualifiers(self):
        # Monk: 'crossbow (light or heavy)' grants both simple crossbows but not
        # the exotic hand or repeating crossbows, and bare 'dagger' is the dagger
        # only, not the punching dagger.
        monk = class_weapon_proficiencies(self.core, {'monk': 1})
        self.assertTrue({'weapon:crossbow-light', 'weapon:crossbow-heavy', 'weapon:kama',
                         'weapon:siangham', 'weapon:shuriken-5'} <= monk)
        self.assertNotIn('weapon:crossbow-hand', monk)
        self.assertNotIn('weapon:crossbow-repeating-light', monk)
        self.assertNotIn('weapon:dagger-punching', monk)
        # Assassin: 'crossbow (hand, light, or heavy)' grants the hand crossbow and
        # 'dagger (any type)' widens to the punching dagger; 'shortbow (normal and
        # composite)' adds the composite shortbow.
        assassin = class_weapon_proficiencies(self.core, {'assassin': 1})
        self.assertIn('weapon:crossbow-hand', assassin)
        self.assertIn('weapon:dagger-punching', assassin)
        self.assertIn('weapon:shortbow-composite', assassin)
        self.assertNotIn('weapon:crossbow-repeating-heavy', assassin)
        # Shadowdancer: bare 'mace' adopts the SRD variant reading - both maces.
        shadowdancer = class_weapon_proficiencies(self.core, {'shadowdancer': 1})
        self.assertIn('weapon:mace-light', shadowdancer)
        self.assertIn('weapon:mace-heavy', shadowdancer)
        self.assertIn('weapon:crossbow-hand', shadowdancer)
        # Wizard: the explicit prose list only; no armor-style auto-widening.
        wizard = class_weapon_proficiencies(self.core, {'wizard': 1})
        self.assertEqual(wizard, {'weapon:club', 'weapon:dagger', 'weapon:crossbow-heavy',
                                  'weapon:crossbow-light', 'weapon:quarterstaff'})
        # A fighter category grant plus dwarf familiarity merge through race_id.
        fighter = class_weapon_proficiencies(self.core, {'fighter': 1}, race_id='dwarf')
        self.assertIn('weapon:greatsword', fighter)
        self.assertIn('weapon:waraxe-dwarven', fighter)
