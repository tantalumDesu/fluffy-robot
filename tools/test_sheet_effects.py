import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import (damage_reduction_rows, energy_resistance_totals, equipment_enhancement_total,
                                 equipment_keen_instances, modifier, modifier_total, resolve_amount,
                                 spell_resistance_total)


class SheetEffectsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        effects = load_core()['effects']
        cls.spells = effects['spellEffectsBySpellId']
        cls.feats = effects['featEffectsByFeatId']

    def active(self, key, **params):
        return [(effect, params) for effect in (self.spells if key in self.spells else self.feats)[key]]

    def test_armor_stacking_and_touch(self):
        effects = self.active('mage-armor') + self.active('shield') + [(modifier('ac', 6, 'armor'), {})]
        self.assertEqual(modifier_total('ac', effects), 10)
        self.assertEqual(modifier_total('ac', effects, {'attackMode': 'touch'}), 0)
        self.assertEqual(modifier_total('ac', effects, {'attackMode': 'incorporeal-touch'}), 8)

    def test_morale_and_fear(self):
        effects = self.active('bless') + self.active('aid') + self.active('heroism')
        self.assertEqual(modifier_total('save:will', effects, {'saveAgainst': 'fear'}), 2)
        self.assertEqual(modifier_total('save:will', self.active('bless')), 0)
        self.assertEqual(modifier_total('save:will', self.active('bane'), {'saveAgainst': 'fear'}), -1)

    def test_scaling_and_durations(self):
        self.assertEqual(modifier_total('natural-armor', self.active('barkskin', casterLevel=6)), 3)
        self.assertEqual(modifier_total('natural-armor', self.active('barkskin', casterLevel=15)), 5)
        self.assertEqual(modifier_total('attack', self.active('divine-favor', casterLevel=2)), 1)
        self.assertEqual(modifier_total('weapon-damage', self.active('divine-favor', casterLevel=15)), 3)
        self.assertEqual(self.spells['resistance'][0]['duration'], {'unit': 'minute', 'amount': 1})
        self.assertEqual(self.spells['shield'][0]['duration']['perCasterLevel'], 1)

    def test_feat_choices_and_repeated_grants(self):
        focus = self.active('weapon-focus', weaponId='sword')
        greater = self.active('greater-weapon-focus', weaponId='sword')
        self.assertEqual(modifier_total('attack', focus * 2 + greater, {'weaponId': 'sword'}), 2)
        self.assertEqual(modifier_total('attack', focus, {'weaponId': 'axe'}), 0)
        self.assertEqual(modifier_total('max-hp', self.active('toughness') * 2), 6)
        dodge = self.active('dodge', opponentId='orc')
        self.assertEqual(modifier_total('ac', dodge, {'attackerId': 'orc'}), 1)
        self.assertEqual(modifier_total('ac', dodge, {'attackerId': 'orc', 'flags': ['denied-dex-to-ac']}), 0)

    def test_ability_enhancements_do_not_stack(self):
        effects = self.active('foxs-cunning') + self.active('foxs-cunning-mass')
        self.assertEqual(modifier_total('ability:int', effects), 4)
        self.assertFalse(self.spells['foxs-cunning'][0]['grantsSkillPoints'])
        self.assertFalse(self.spells['foxs-cunning'][0]['grantsBonusSpellSlots'])

    def test_deflection_scaling_and_alignment_context(self):
        faith = self.active('shield-of-faith', casterLevel=12)
        evil = self.active('protection-from-evil')
        self.assertEqual(modifier_total('ac', faith + evil, {'sourceAlignmentTags': ['evil']}), 4)
        self.assertEqual(modifier_total('ac', evil, {'sourceAlignmentTags': ['good']}), 0)
        self.assertEqual(modifier_total('save:ref', evil, {'sourceAlignmentTags': ['evil']}), 2)
        self.assertEqual(modifier_total('ac', self.active('shield-of-faith', casterLevel=-1)), 0)

    def test_skill_identity_and_dodge_suppression(self):
        focus = self.active('skill-focus', skillId='jump')
        self.assertEqual(modifier_total('skill:jump', focus), 3)
        self.assertEqual(modifier_total('skill:listen', focus, {'skillId': 'jump'}), 0)
        effects = [(dict(modifier('ac', amount, 'dodge'), id=id_), {})
                   for id_, amount in [('one', 1), ('two', 2)]]
        self.assertEqual(modifier_total('ac', effects + effects), 3)
        self.assertEqual(modifier_total('ac', effects, {'flags': ['denied-dex-to-ac']}), 0)

    def test_named_types_take_best_bonus_and_worst_penalty(self):
        for tag in ('morale',):
            with self.subTest(tag=tag):
                effects = [(dict(modifier('attack', amount, tag), stacking='sum'), {})
                           for amount in (2, 4, -1, -3)]
                effects.append((modifier('attack', 3, 'luck'), {}))
                self.assertEqual(modifier_total('attack', effects), 4)

    def test_dodge_stacks_and_circumstance_stacks_by_source(self):
        def grant(key, amount, tag, source):
            return (dict(modifier('ac', amount, tag), id=key), {'sourceId': source})
        dodge = [grant('one', 1, 'dodge', 'same'), grant('two', 2, 'dodge', 'same')]
        self.assertEqual(modifier_total('ac', dodge + dodge), 3)
        self.assertEqual(modifier_total('ac', dodge, {'flags': ['denied-dex-to-ac']}), 0)
        circumstances = [grant('a', 2, 'circumstance', 'rain'), grant('b', 4, 'circumstance', 'rain'),
                         grant('c', 3, 'circumstance', 'fog'), grant('d', -1, 'circumstance', 'rain'),
                         grant('e', -3, 'circumstance', 'rain')]
        self.assertEqual(modifier_total('ac', circumstances), 4)

    def test_equipment_enhancement_targets_one_instance_and_kind(self):
        grant = self.spells['magic-weapon'][0]
        higher = self.spells['magic-weapon-greater'][0]
        vestment = self.spells['magic-vestment'][0]
        grants = [(grant, {'casterLevel': 4, 'itemInstanceId': 'blade'}),
                  (higher, {'casterLevel': 9, 'itemInstanceId': 'blade'})]
        # Enhancement never stacks: highest single grant wins.
        self.assertEqual(equipment_enhancement_total(grants, 'blade', ('weapon',)), 3)
        self.assertEqual(equipment_enhancement_total(grants, 'other', ('weapon',)), 0)
        self.assertEqual(equipment_enhancement_total(grants, 'blade', ('armor', 'shield')), 0)
        self.assertEqual(equipment_enhancement_total(
            [(vestment, {'casterLevel': 9, 'itemInstanceId': 'shield'})], 'shield', ('armor', 'shield')), 3)
        self.assertEqual(equipment_enhancement_total(
            [(vestment, {'casterLevel': 9, 'itemInstanceId': 'shield'})], 'shield', ('weapon',)), 0)
        # A level-scaled grant with a missing or invalid caster level resolves to nothing;
        # a flat grant is level-independent and still resolves.
        self.assertEqual(equipment_enhancement_total(
            [(higher, {'itemInstanceId': 'blade'})], 'blade', ('weapon',)), 0)
        self.assertEqual(equipment_enhancement_total(
            [(higher, {'casterLevel': 0, 'itemInstanceId': 'blade'})], 'blade', ('weapon',)), 0)
        self.assertEqual(equipment_enhancement_total(
            [(grant, {'itemInstanceId': 'blade'})], 'blade', ('weapon',)), 1)
        # Manual-adjudication entries never contribute sheet numbers.
        manual = [(dict(grant, applicationMode='adjudicate'),
                   {'casterLevel': 4, 'itemInstanceId': 'blade'})]
        self.assertEqual(equipment_enhancement_total(manual, 'blade', ('weapon',)), 0)

    def test_item_enhancement_spell_catalogs(self):
        self.assertEqual(self.spells['magic-weapon'][0]['amount'], 1)
        self.assertEqual(self.spells['magic-weapon'][0]['equipmentKinds'], ['weapon'])
        for key in ('magic-weapon-greater', 'magic-vestment'):
            steps = self.spells[key][0]['amount']
            self.assertEqual((steps['base'], steps['every'], steps['max']), (1, 4, 5))
        self.assertEqual(self.spells['magic-vestment'][0]['equipmentKinds'], ['armor', 'shield'])
        # +1 per four caster levels: +1 at CL1-4 through +5 at CL17-20.
        grant = self.spells['magic-vestment'][0]
        for cl, expected in ((1, 1), (4, 1), (5, 2), (9, 3), (13, 4), (17, 5), (20, 5)):
            with self.subTest(caster_level=cl):
                self.assertEqual(resolve_amount(grant['amount'], {'casterLevel': cl}), expected)

    def test_defense_rating_helpers_fail_closed(self):
        # Resist energy resolves one chosen type; nothing applies without a choice.
        grant = self.spells['resist-energy'][0]
        for cl, expected in ((6, 10), (7, 20), (10, 20), (11, 30), (15, 30)):
            with self.subTest(caster_level=cl):
                self.assertEqual(energy_resistance_totals(
                    [(grant, {'casterLevel': cl, 'energyType': 'fire'})]), {'fire': expected})
        self.assertEqual(energy_resistance_totals([(grant, {'casterLevel': 7})]), {})
        self.assertEqual(energy_resistance_totals(
            [(grant, {'casterLevel': 7, 'energyType': 'force'})]), {})
        # Spell resistance is base plus caster level, never stacking.
        self.assertEqual(spell_resistance_total(
            [(self.spells['spell-resistance'][0], {'casterLevel': 5})]), 17)
        self.assertEqual(spell_resistance_total([(self.spells['spell-resistance'][0], {})]), 0)
        # Damage-reduction rows keep their bypass clauses and attack-kind filters.
        rows = damage_reduction_rows([
            (self.spells['stoneskin'][0], {'casterLevel': 10}),
            (self.spells['protection-from-arrows'][0], {'casterLevel': 10})])
        self.assertIn({'amount': 10, 'bypassAnyOf': [['adamantine']]}, rows)
        self.assertIn({'amount': 10, 'bypassAnyOf': [['magic']], 'attackKinds': ['ranged']}, rows)
        # Threat-range doubling is a boolean per instance, never a stack.
        self.assertEqual(equipment_keen_instances(
            [(self.spells['keen-edge'][0], {'itemInstanceId': 'blade'})]), {'blade'})
        self.assertEqual(equipment_keen_instances([(self.spells['keen-edge'][0], {})]), set())

    def test_morale_swing_catalogs_counter_each_other(self):
        for stat, amount in (('attack', 2), ('weapon-damage', 2), ('save', 2), ('skill', 2), ('ability-check', 2)):
            with self.subTest(stat=stat):
                self.assertEqual(modifier_total(stat, self.active('good-hope')), amount)
                self.assertEqual(modifier_total(stat, self.active('crushing-despair')), -amount)
        self.assertEqual(self.spells['good-hope'][0]['countersAndDispels'], ['crushing-despair'])
        self.assertEqual(self.spells['crushing-despair'][0]['countersAndDispels'], ['good-hope'])

    def test_conditional_deflection_and_resistance_catalogs(self):
        # Magic circle mirrors its protection spell's gating.
        circle = self.active('magic-circle-against-evil')
        self.assertEqual(modifier_total('ac', circle, {'sourceAlignmentTags': ['evil']}), 2)
        self.assertEqual(modifier_total('ac', circle, {'sourceAlignmentTags': ['good']}), 0)
        self.assertEqual(modifier_total('save:will', circle, {'sourceAlignmentTags': ['evil']}), 2)
        lawful = self.active('magic-circle-against-law')
        self.assertEqual(modifier_total('ac', lawful, {'sourceAlignmentTags': ['law']}), 2)
        self.assertEqual(modifier_total('ac', lawful, {'sourceAlignmentTags': ['evil']}), 0)
        # Protection from spells keys on the caller's save context.
        self.assertEqual(modifier_total('save:ref', self.active('protection-from-spells'),
                                        {'saveAgainst': 'spell'}), 8)
        self.assertEqual(modifier_total('save:ref', self.active('protection-from-spells'),
                                        {'saveAgainst': 'extraordinary-ability'}), 0)

    def test_bonus_type_catalog_drives_touch_and_dodge_rules(self):
        from tools.sheet_effects import BONUS_TYPES
        # Armor-family bonuses stay off touch AC; dodge dies with denied Dexterity.
        armor = [(modifier('ac', 4, 'armor'), {}), (modifier('ac', 2, 'deflection'), {})]
        self.assertEqual(modifier_total('ac', armor, {'attackMode': 'touch'}), 2)
        dodge = [(modifier('ac', 1, 'dodge', 'once-per-effect', requires={'attackerId': 'orc'},
                           suppressedWhen='denied-dex-to-ac'), {})]
        self.assertEqual(modifier_total('ac', dodge, {'attackerId': 'orc'}), 1)
        self.assertEqual(modifier_total('ac', dodge, {'attackerId': 'orc', 'flags': ['denied-dex-to-ac']}), 0)
        # The rules come from the catalog: a caller-supplied catalog reclassifies types.
        tweaked = dict(BONUS_TYPES, deflection=dict(stacking='highest-same-type', countsOnTouch=False))
        self.assertEqual(modifier_total('ac', armor, {'attackMode': 'touch'}, bonus_types=tweaked), 0)
        self.assertEqual(modifier_total('ac', armor, {'attackMode': 'touch'}), 2)
        # Every named bonus type core uses is in the published catalog.
        self.assertLessEqual(
            {entry.get('bonusType') for entries in self.spells.values() for entry in entries
             if isinstance(entry.get('bonusType'), str)}, set(BONUS_TYPES))

    def test_prose_audit_drift_guards(self):
        """2026-12-04 spell-and-feat-families audit pins (see CANON-AUDIT.md)."""
        from tools.sheet_effects import resolve_amount
        # Resist energy resolves to its prose: 10 at 1st, 20 at 7th, 30 at 11th.
        ladder = self.spells['resist-energy'][0]['amount']
        self.assertEqual({level: resolve_amount(ladder, {'casterLevel': level})
                          for level in (1, 6, 7, 10, 11, 20)},
                         {1: 10, 6: 10, 7: 20, 10: 20, 11: 30, 20: 30})
        # Crushing despair's prose states an untyped penalty (good hope alone
        # names its morale bonus); the row must not carry a bonus type.
        for row in self.spells['crushing-despair']:
            self.assertIsNone(row.get('bonusType'))
        # Protection spells and magic circles carry the barrier's second and
        # third effects as adjudicate rows beside the two modifiers.
        for key in ('protection-from-evil', 'protection-from-good',
                    'protection-from-law', 'protection-from-chaos',
                    'magic-circle-against-evil', 'magic-circle-against-good',
                    'magic-circle-against-law', 'magic-circle-against-chaos'):
            rows = self.spells[key]
            self.assertEqual(len(rows), 3, key)
            barrier = rows[-1]
            self.assertEqual(barrier['operation'], 'blocks-mental-control', key)
            self.assertTrue(barrier['blocksPossession'] and barrier['blocksMentalControl'])
            self.assertTrue(barrier['summonedContactBlocked'])
        # The magic circle's control block applies regardless of spell
        # resistance; keeping a summoned creature at bay must overcome SR.
        circle = self.spells['magic-circle-against-evil'][-1]
        self.assertTrue(circle['controlBlockRegardlessOfSpellResistance'])
        self.assertTrue(circle['atBayRequiresOvercomingSpellResistance'])
        # Light states its 20-foot bright radius, 20-foot dim fringe, and the
        # light-versus-darkness countering convention.
        light = self.spells['light'][0]
        self.assertEqual((light['brightRadiusFt'], light['dimBeyondFt']), (20, 20))
        self.assertTrue(light['countersDarknessOfEqualOrLowerLevel'])
        self.assertTrue(light['inertInsideMagicalDarkness'])
        # Magic fang can affect a fist but never makes the unarmed strike
        # nonlethal damage lethal.
        for key in ('magic-fang', 'magic-fang-greater'):
            self.assertTrue(self.spells[key][0]['doesNotMakeUnarmedStrikeLethal'], key)
        # Stunning Fist's prose caps attempts at one per round.
        self.assertTrue(self.feats['stunning-fist'][0]['oncePerRound'])
