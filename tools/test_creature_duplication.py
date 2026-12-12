"""Source totals, size modifiers, and already-applied creature feats."""
from copy import deepcopy
import json
import re
import unittest

from tools.companion_sheet import project_creature, stat_block
from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.natural_weapons import project, source_improved_natural_attacks, weapon
from tools.core_cache import load_core
from tools.organize_core import PATH


class CreatureDuplicationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def test_all_nine_sizes_use_grapple_size_in_place_of_attack_size(self):
        history = replay_level_history(self.core, ['fighter'])
        for size, rule in self.core['mechanics']['sizeCategoriesById'].items():
            with self.subTest(size=size):
                core = deepcopy(self.core)
                human = next(row for row in core['progression']['races'] if row['id'] == 'human')
                human['sizeId'] = size
                sheet = derive_sheet(core, history, 'human', self.scores, skill_ranks={'hide': 0})
                self.assertEqual(sheet['grappleBonus'], 1 + rule['grapple'])
                self.assertEqual(sheet['attacks'][0]['attackBonus'], 1 + rule['acAndAttack'])
                self.assertEqual(sheet['ac']['normal']['total'], 10 + rule['acAndAttack'])
                self.assertEqual(sheet['skillTotals']['hide'], rule['hide'])

    def test_grapple_keeps_other_attack_modifiers_and_nonproficiency_once(self):
        history = replay_level_history(self.core, ['wizard'])
        armor = dict(instanceId='plate', itemId='armor:full-plate', fitted=True)
        bonus = dict(id='generic-attack-bonus', operation='modifier', statId='attack',
                     amount=2, bonusType=None, stacking='sum')
        sheet = derive_sheet(self.core, history, 'human', self.scores, equipment=[armor],
                             active_effects=[(bonus, {})])
        self.assertEqual(sheet['attacks'][0]['attackBonus'], -4)
        self.assertEqual(sheet['grappleBonus'], -4)

    def test_minotaur_and_small_races_grapple(self):
        for race, hd, la, expected in (('gnome', 0, 0, -3), ('halfling', 0, 0, -3),
                                        ('goblin', 0, 0, -3), ('minotaur', 6, 2, 11)):
            with self.subTest(race=race):
                h = replay_level_history(self.core, ['fighter'], racial_hit_dice=hd, level_adjustment=la)
                sheet = derive_sheet(self.core, h, race, self.scores, skill_ranks={'hide': 0})
                self.assertEqual(sheet['grappleBonus'], expected)
                self.assertEqual(sheet['skillTotals']['hide'], -4 if race == 'minotaur' else 4)

    def test_all_ordinary_creature_stat_blocks_keep_printed_ac_and_grapple(self):
        history = replay_level_history(self.core, ['fighter'])
        counts, checked = {}, {'ac': 0, 'grapple': 0}
        for key, base in self.core['companions']['creaturesById'].items():
            if not {'mount', 'beast-of-burden'}.intersection(base.get('roleFlags', ())):
                continue
            with self.subTest(creature=key):
                sheet = project_creature(self.core, history, dict(instanceId=key, definitionId=key, acquisition='ordinary'))
                fields = stat_block(base.get('statBlockText') or base.get('raw', ''))
                counts[base['sizeId']] = counts.get(base['sizeId'], 0) + 1
                match = re.fullmatch(r'(\d+), touch (\d+), flat-footed (\d+)', fields.get('Armor Class', ''), re.I)
                if match:
                    self.assertEqual(sheet['armorClass']['normal'], int(match[1]))
                    checked['ac'] += 1
                match = re.fullmatch(r'([+\u2013-]?\d+)\s*/\s*([+\u2013-]?\d+)', fields.get('Base Attack / Grapple', ''))
                if match:
                    self.assertEqual(sheet['grappleBonus'], int(match[2].replace('\u2013', '-')))
                    checked['grapple'] += 1
        for size, minimum in dict(large=31, medium=20, huge=11, small=5, tiny=2).items():
            self.assertGreaterEqual(counts.get(size, 0), minimum)
        self.assertGreaterEqual(checked['ac'], 67)
        self.assertGreaterEqual(checked['grapple'], 66)

    def test_source_improved_natural_attack_not_applied_twice(self):
        history = replay_level_history(self.core, ['druid'] * 19)
        choice = dict(featId='improved-natural-attack', choices=dict(naturalAttackId='claw'))
        link = dict(instanceId='tiger', definitionId='tiger-dire',
                    bonusHdChoices=[dict(bonusHdIndex=2, featChoice=choice)])
        sheet = project_creature(self.core, history, link)
        claw = next(row for row in sheet['naturalWeapons'] if row['naturalAttackId'] == 'claw')
        self.assertEqual(claw['damageDice'], '2d4')
        self.assertEqual(sheet['bonusHdAdvancement']['activeFeatChoices'], [])
        self.assertIn('Already reflected', sheet['bonusHdAdvancement']['featPrerequisitesNeedingReview'][0]['reasons'][0])
        link.pop('bonusHdChoices')
        link['featChoices'] = [choice]
        claw = project_creature(self.core, history, link)['naturalWeapons'][0]
        self.assertEqual(claw['damageDice'], '2d4')
        self.assertIn('already reflected', claw['needsReview'])

    def test_new_multiattack_needs_confirmed_secondary_and_never_doubles(self):
        history = replay_level_history(self.core, ['druid'] * 9)
        link = dict(instanceId='eagle', definitionId='eagle')
        pending = project_creature(self.core, history, link)
        self.assertIn('Confirm source feats, secondary natural attacks and their ordinary penalty before applying new Multiattack.', pending['needsReview'])
        confirmed = project_creature(self.core, history, dict(link, sourceSecondaryNaturalAttackIds=['bite'], sourceSecondaryNaturalAttackPenalty=-5))
        self.assertEqual(confirmed['naturalWeapons'][1]['attackBonus'], pending['naturalWeapons'][1]['attackBonus'] + 3)
        selected = project_creature(self.core, history, dict(link, sourceSecondaryNaturalAttackIds=['bite'], sourceSecondaryNaturalAttackPenalty=-5,
                                    featChoices=[dict(featId='multiattack')]))
        self.assertEqual(selected['naturalWeapons'][1]['attackBonus'], confirmed['naturalWeapons'][1]['attackBonus'])
        early_history = replay_level_history(self.core, ['druid'] * 3)
        before = project_creature(self.core, early_history, link)
        hd_feat = project_creature(self.core, early_history, dict(link,
                bonusHdChoices=[dict(bonusHdIndex=2, featChoice=dict(featId='multiattack'))],
                sourceSecondaryNaturalAttackIds=['bite'], sourceSecondaryNaturalAttackPenalty=-5))
        self.assertEqual(hd_feat['naturalWeapons'][1]['attackBonus'], before['naturalWeapons'][1]['attackBonus'] + 3)
        with self.assertRaises(ValueError):
            project_creature(self.core, history, dict(link, sourceSecondaryNaturalAttackIds=['unknown'], sourceSecondaryNaturalAttackPenalty=-5))
        core = deepcopy(self.core)
        eagle = core['companions']['creaturesById']['eagle']
        eagle['statBlockText'] = eagle['statBlockText'].replace('Weapon Finesse', 'Weapon Finesse\nMultiattack')
        already = project_creature(core, history, dict(link, sourceSecondaryNaturalAttackIds=['bite'], sourceSecondaryNaturalAttackPenalty=-5,
                                  featChoices=[dict(featId='multiattack')]))
        self.assertEqual(already['naturalWeapons'][1]['attackBonus'], pending['naturalWeapons'][1]['attackBonus'])

    def test_ambiguous_source_feats_fail_closed_until_confirmed(self):
        roster = [weapon('claw', '1d6'), weapon('bite', '1d8')]
        text = 'Improved Natural Attack'
        feats = [dict(featId='improved-natural-attack', choices=dict(naturalAttackId='claw'))]
        source, ambiguous = source_improved_natural_attacks(text, roster)
        result = project(self.core, roster, feats, source_attack_feats=source, source_feats_ambiguous=ambiguous)
        self.assertEqual(result[0]['damageDice'], '1d6')
        self.assertIn('Confirm the source', result[0]['needsReview'])
        source, ambiguous = source_improved_natural_attacks(text, roster, ['bite'])
        result = project(self.core, roster, feats, source_attack_feats=source, source_feats_ambiguous=ambiguous)
        self.assertEqual(result[0]['damageDice'], '1d8')
        with self.assertRaises(ValueError):
            source_improved_natural_attacks(text, roster, ['claw', 'bite'])

    def test_repeated_bonus_hd_attack_feat_is_suppressed(self):
        history = replay_level_history(self.core, ['druid'] * 15)
        feat = dict(featId='improved-natural-attack', choices=dict(naturalAttackId='bite'))
        link = dict(instanceId='wolf', definitionId='wolf',
                    bonusHdChoices=[dict(bonusHdIndex=7, featChoice=feat), dict(bonusHdIndex=4, featChoice=feat)])
        sheet = project_creature(self.core, history, link)
        self.assertEqual(len(sheet['bonusHdAdvancement']['activeFeatChoices']), 1)
        self.assertEqual(sheet['bonusHdAdvancement']['featPrerequisitesNeedingReview'][0]['bonusHdIndex'], 7)
        bite = next(row for row in sheet['naturalWeapons'] if row['naturalAttackId'] == 'bite')
        self.assertEqual((bite['baseDamageDice'], bite['damageDice']), ('1d6', '1d8'))

    def test_all_familiar_and_companion_size_categories_keep_base_size_once(self):
        from tools.companion_sheet import ability_mod
        dh = replay_level_history(self.core, ['druid'] * 20)
        wh = replay_level_history(self.core, ['wizard'] * 20)
        counts, ac_count, grapple_count = {}, 0, 0
        for key, base in self.core['companions']['creaturesById'].items():
            if base['role'] not in ('familiar', 'animal-companion'):
                continue
            with self.subTest(creature=key):
                sheet = project_creature(self.core, wh if base['role'] == 'familiar' else dh,
                                         dict(instanceId=key, definitionId=key, aquaticCampaign=True), master_max_hp=50)
                fields = stat_block(base['statBlockText'])
                counts[base['sizeId']] = counts.get(base['sizeId'], 0) + 1
                dex_delta = ability_mod(sheet['abilityScores']['dex']) - ability_mod(base['abilityScores']['dex'])
                ac = re.fullmatch(r'(\d+),\s*touch\s*(\d+),\s*flat-footed\s*(\d+)', fields.get('Armor Class', ''), re.I)
                if ac:
                    self.assertEqual(sheet['armorClass']['normal'], int(ac[1]) + sheet['naturalArmorAdjustment'] + dex_delta)
                    ac_count += 1
                grapple = re.fullmatch(r'([+−–-]?\d+)\s*/\s*([+−–-]?\d+)', fields.get('Base Attack / Grapple', ''))
                if grapple:
                    initial_bab, initial_grapple = (int(v.replace('−', '-').replace('–', '-')) for v in grapple.groups())
                    str_delta = ability_mod(sheet['abilityScores']['str']) - ability_mod(base['abilityScores']['str'])
                    self.assertEqual(sheet['grappleBonus'], initial_grapple + sheet['baseAttackBonus'] - initial_bab + str_delta)
                    grapple_count += 1
        for size, minimum in dict(large=22, medium=18, huge=11, tiny=8, small=5, diminutive=2).items():
            self.assertGreaterEqual(counts.get(size, 0), minimum)
        self.assertGreaterEqual(ac_count, 66)
        self.assertGreaterEqual(grapple_count, 66)

    def test_overlay_cannot_be_applied_twice_to_projected_totals(self):
        from tools.companion_sheet import apply_active_conditions
        base = dict(abilityScores=dict(str=10, dex=10, con=10, int=10, wis=10, cha=10),
                    armorClass=dict(normal=12, touch=10, flatFooted=12), needsReview=['Original'])
        effect = dict(id='shield-of-faith-test', operation='modifier', statId='ac',
                      amount=2, bonusType='deflection', stacking='highest-same-type')
        source = {'ac': {'deflection': {'bonus': 0, 'penalty': 0}}}
        first = apply_active_conditions(base, self.core, active_effects=[(effect, {})], source_bonuses_by_stat=source)
        self.assertEqual(first['armorClass']['normal'], 14)
        self.assertNotIn('pendingCreatureEffects', first)
        self.assertEqual(base['needsReview'], ['Original'])
        with self.assertRaisesRegex(ValueError, 'unmodified creature sheet'):
            apply_active_conditions(first, self.core, active_effects=[(effect, {})])
        self.assertEqual(apply_active_conditions(base, self.core, active_effects=[(effect, {})], source_bonuses_by_stat=source)['armorClass']['normal'], 14)

    def test_size_change_replaces_original_size_for_hide_and_grapple(self):
        history = replay_level_history(self.core, ['fighter'])
        effects = self.core['effects']['spellEffectsBySpellId']
        for race, spell, size, grapple, hide in (
                ('human', 'enlarge-person', 'large', 6, -5),
                ('human', 'reduce-person', 'small', -4, 5),
                ('gnome', 'enlarge-person', 'medium', 2, -1),
                ('gnome', 'reduce-person', 'tiny', -8, 9)):
            with self.subTest(race=race, spell=spell):
                sheet = derive_sheet(self.core, history, race, self.scores,
                                     active_effects=[(effects[spell][0], {})], skill_ranks={'hide': 0})
                self.assertEqual((sheet['size'], sheet['grappleBonus'], sheet['skillTotals']['hide']),
                                 (size, grapple, hide))

    def test_improved_familiar_sizes_do_not_reapply_base_size(self):
        from tools.companion_sheet import ability_mod
        history = replay_level_history(self.core, ['wizard'] * 20)
        counts = {}
        for key, base in self.core['companions']['improvedFamiliarOptionsById'].items():
            if 'statBlockText' not in base:
                continue
            with self.subTest(creature=key):
                sheet = project_creature(self.core, history, dict(instanceId=key, definitionId=key), master_max_hp=40)
                fields = stat_block(base['statBlockText'])
                counts[base['sizeId']] = counts.get(base['sizeId'], 0) + 1
                match = re.fullmatch(r'(\d+),\s*touch\s*(\d+),\s*flat-footed\s*(\d+)', fields['Armor Class'], re.I)
                self.assertIsNotNone(match)
                dex_delta = ability_mod(sheet['abilityScores']['dex']) - ability_mod(base['abilityScores']['dex'])
                self.assertEqual(sheet['armorClass']['normal'], int(match[1]) + sheet['naturalArmorAdjustment'] + dex_delta)
                match = re.fullmatch(r'([+−–-]?\d+)\s*/\s*([+−–-]?\d+)', fields['Base Attack / Grapple'])
                initial_bab, initial_grapple = (int(v.replace('−', '-').replace('–', '-')) for v in match.groups())
                str_delta = ability_mod(sheet['abilityScores']['str']) - ability_mod(base['abilityScores']['str'])
                self.assertEqual(sheet['grappleBonus'], initial_grapple + sheet['baseAttackBonus'] - initial_bab + str_delta)
        for size, minimum in dict(small=19, medium=4, large=3, tiny=3).items():
            self.assertGreaterEqual(counts.get(size, 0), minimum)

    def test_custom_form_requires_source_feat_confirmation(self):
        history = replay_level_history(self.core, ['fighter'] * 5)
        feat = dict(featId='improved-natural-attack', choices=dict(naturalAttackId='claw'))
        claw = weapon('claw', '1d6')
        def sheet(entry):
            return derive_sheet(self.core, history, 'human', self.scores, feat_choices=[feat],
                                active_natural_form_id='custom', natural_forms_by_id={'custom': [entry]})['naturalWeapons'][0]
        self.assertEqual(sheet(claw)['damageDice'], '1d6')
        self.assertIn('Confirm the source', sheet(claw)['needsReview'])
        self.assertEqual(sheet(dict(claw, sourceIncludesImprovedNaturalAttack=False))['damageDice'], '1d8')
        self.assertEqual(sheet(dict(claw, sourceIncludesImprovedNaturalAttack=True))['damageDice'], '1d6')

    def test_missing_monster_feat_list_is_unknown_not_absent(self):
        roster = [weapon('bite', '1d8')]
        self.assertEqual(source_improved_natural_attacks(None, roster), (set(), True))
        self.assertEqual(source_improved_natural_attacks(None, roster, []), (set(), False))
        self.assertEqual(source_improved_natural_attacks(None, roster, ['bite']), ({'bite'}, False))

    def test_catalog_form_source_confirmation_and_tooltip(self):
        from tools.tooltip_catalog import tooltip
        history = replay_level_history(self.core, ['fighter'] * 5)
        feat = dict(featId='improved-natural-attack', choices=dict(naturalAttackId='claw'))
        args = dict(feat_choices=[feat], active_natural_form_id='tiger')
        uncertain = derive_sheet(self.core, history, 'human', self.scores, **args)['naturalWeapons'][0]
        self.assertEqual(uncertain['damageDice'], '1d8')
        self.assertIn('Confirm the source', uncertain['needsReview'])
        confirmed = derive_sheet(self.core, history, 'human', self.scores,
                                 natural_form_source_attack_feats={'tiger': ['claw', 'bite']}, **args)['naturalWeapons'][0]
        self.assertEqual(confirmed['damageDice'], '1d8')
        self.assertIn('already reflected', confirmed['needsReview'])
        with self.assertRaises(ValueError):
            derive_sheet(self.core, history, 'human', self.scores,
                         natural_form_source_attack_feats={'tiger': ['claw']}, **args)
        projection = dict(sizeId='large', creatureEffectOverlayApplied=True, needsReview=['Check source'])
        rows = tooltip(self.core, 'creature-modifier-review', projection)['rows']
        self.assertEqual([row['value'] for row in rows], ['large', True, ['Check source']])

    def test_unknown_natural_armor_enhancement_is_not_silently_applied(self):
        from tools.companion_sheet import apply_active_conditions
        base = dict(abilityScores=dict(str=10, dex=10, con=10, int=10, wis=10, cha=10),
                    armorClass=dict(normal=12, touch=10, flatFooted=12))
        barkskin = self.core['effects']['spellEffectsBySpellId']['barkskin'][0]
        out = apply_active_conditions(base, self.core, active_effects=[(barkskin, {'casterLevel': 3})])
        self.assertEqual(out['armorClass'], base['armorClass'])
        self.assertEqual(out['pendingCreatureEffects'][0]['effectId'], 'barkskin:1')
        self.assertEqual(out['pendingCreatureEffects'][0]['reason'], 'source-bonus-unknown')
