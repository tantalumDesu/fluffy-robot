import json
import unittest
from pathlib import Path

from tools.condition_rules import condition_policies
from tools.derived_stats import derive_sheet
from tools.effect_state import active_effects, apply_spell
from tools.game_time import new_encounter, spend_action, start_next_turn
from tools.injury import resolve_sheet_damage


class DerivedSheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads((Path(__file__).resolve().parents[1] / 'dnd-core.json').read_text())

    def sheet(self, race='human', **kwargs):
        return derive_sheet(self.core, dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)),
                            race, dict(str=14, dex=16, con=12, int=10, wis=10, cha=10), **kwargs)

    def test_load_and_armor(self):
        armor = dict(instanceId='armor', itemId='armor:leather')
        sheet = self.sheet(equipment=[armor], carried_weight_lb=150)
        self.assertEqual(sheet['loadBand'], 'heavy')
        self.assertEqual(sheet['landSpeedFt'], 20)
        self.assertEqual(sheet['armorCheckPenalty'], -6)
        self.assertEqual({key: sheet['ac'][key]['total'] for key in ('normal', 'touch', 'flatFooted')},
                         dict(normal=13, touch=11, flatFooted=12))
        self.assertEqual(self.sheet('dwarf', carried_weight_lb=150)['landSpeedFt'], 20)

    def test_load_penalties_stack_with_the_armor_check_penalty(self):
        chainmail = dict(instanceId='armor', itemId='armor:chainmail')  # armor check penalty -5
        light = self.sheet(equipment=[dict(chainmail)], carried_weight_lb=50)
        self.assertEqual((light['loadBand'], light['armorCheckPenalty']), ('light', -5))
        medium = self.sheet(equipment=[dict(chainmail)], carried_weight_lb=100)
        self.assertEqual((medium['loadBand'], medium['armorCheckPenalty']), ('medium', -8))
        heavy = self.sheet(equipment=[dict(chainmail)], carried_weight_lb=150)
        self.assertEqual((heavy['loadBand'], heavy['armorCheckPenalty']), ('heavy', -11))
        leather = dict(instanceId='armor', itemId='armor:leather')
        self.assertEqual(self.sheet(equipment=[dict(leather)], carried_weight_lb=150)['armorCheckPenalty'], -6)
        # the stacked penalties reach the flagged skills, doubled for Swim,
        # and the reduced speed penalizes Jump too
        skills = self.sheet(equipment=[dict(chainmail)], carried_weight_lb=100,
                            skill_ranks={'climb': 5, 'swim': 5, 'jump': 2})['skillTotals']
        self.assertEqual((skills['climb'], skills['swim'], skills['jump']), (-1, -9, -10))

    def test_run_pace_follows_the_load_rows(self):
        self.assertEqual(self.sheet(carried_weight_lb=50)['runSpeedFt'], 120)   # 30 ft x4
        self.assertEqual(self.sheet(carried_weight_lb=100)['runSpeedFt'], 80)   # 20 ft x4
        self.assertEqual(self.sheet(carried_weight_lb=150)['runSpeedFt'], 60)   # 20 ft x3
        fatigued = self.sheet(carried_weight_lb=50, condition_ids=['fatigued'])
        self.assertEqual((fatigued['landSpeedFt'], fatigued['runSpeedFt']), (20, 0))
        # the dwarven exception exempts the load's speed reduction (20 ft stays
        # 20 ft); the row's other effects, Run x3 included, still bind
        dwarf = self.sheet('dwarf', carried_weight_lb=150)
        self.assertEqual((dwarf['landSpeedFt'], dwarf['runSpeedFt']), (20, 60))

    def test_capacity_extends_above_the_sourced_table(self):
        scores = dict(str=30, dex=16, con=12, int=10, wis=10, cha=10)
        giant = derive_sheet(self.core, dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)),
                             'human', scores, carried_weight_lb=1000)
        self.assertEqual({key: int(value) for key, value in giant['carryingLimits'].items()},
                         dict(lightLb=533, mediumLb=1066, heavyLb=1600))
        self.assertEqual(giant['loadBand'], 'medium')
        scores['str'] = 35
        taller = derive_sheet(self.core, dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)),
                              'human', scores, carried_weight_lb=50)
        self.assertEqual({key: int(value) for key, value in taller['carryingLimits'].items()},
                         dict(lightLb=1066, mediumLb=2133, heavyLb=3200))

    def test_container_contents_weigh_toward_the_load_band(self):
        from tools.item_custody import add_item, new_inventory
        state, chest = add_item(self.core, new_inventory(), 'gear:chest-empty',
                                dict(kind='carrier', actorId='hero'), owner_id='hero')
        state, mail = add_item(self.core, state, 'armor:chainmail',
                               dict(kind='container', containerInstanceId=chest), owner_id='hero')
        sheet = derive_sheet(self.core, dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)),
                             'human', dict(str=14, dex=16, con=12, int=10, wis=10, cha=10),
                             inventory_state=state, actor_id='hero')
        # the chest's 25 lb plus the nested chainmail's 40 lb: 65 lb lands in
        # the medium band and runs at the medium row's pace
        self.assertEqual((sheet['loadBand'], sheet['runSpeedFt']), ('medium', 80))

    def test_sheet_inputs_record_and_options_agree(self):
        from tools.derived_stats import sheet_inputs
        with self.assertRaisesRegex(ValueError, 'Unknown sheet inputs'):
            sheet_inputs(feat_idz=())
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True,
                     hand='primary')
        scores = dict(str=14, dex=12, con=12, int=10, wis=10, cha=10)
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        through_record = derive_sheet(self.core, history, 'human', scores,
                                      inputs=sheet_inputs(equipment=[blade]))
        through_options = derive_sheet(self.core, history, 'human', scores,
                                       equipment=[blade])
        self.assertEqual(through_record['attacks'][0]['attackBonus'],
                         through_options['attacks'][0]['attackBonus'])
        # Explicit options override the record, and unknown options fail closed.
        mixed = derive_sheet(self.core, history, 'human', scores,
                             inputs=sheet_inputs(equipment=[blade]),
                             condition_ids=['fatigued'])
        self.assertIn('no-run', mixed['conditionFlags'])
        with self.assertRaisesRegex(ValueError, 'Unknown sheet inputs'):
            derive_sheet(self.core, history, 'human', scores, feat_idz=())

    def test_stun_drops_opposed_weapon_and_blocks_turn(self):
        weapon = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True,
                      alignmentPropertyIds=['holy'])
        ready = self.sheet(equipment=[weapon], alignment_id='NE')
        stunned = self.sheet(equipment=[weapon], alignment_id='NE', condition_ids=['stunned'])
        self.assertEqual(ready['attacks'][0]['attackBonus'], 4)
        self.assertEqual(stunned['saves']['fort'], ready['saves']['fort'] + 1)
        self.assertEqual(stunned['droppedInstanceIds'], ['blade'])
        self.assertEqual(stunned['attacks'][0]['itemId'], 'weapon:unarmed-strike')
        self.assertEqual(stunned['ac']['normal']['total'], 8)
        turn, _ = start_next_turn(new_encounter(['actor']), condition_flags_by_actor={'actor': stunned['conditionFlags']})
        with self.assertRaisesRegex(ValueError, 'cannot take actions'):
            spend_action(turn, 'standard')

    def test_absent_constitution_is_not_zero_and_ignores_bonuses(self):
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=None, int=10, wis=10, cha=10)
        effect = dict(id='test-con', operation='modifier', statId='ability:con', amount=4, stacking='sum')
        absent = derive_sheet(self.core, history, 'human', scores, active_effects=[(effect, {})])
        self.assertIsNone(absent['abilityScores']['con'])
        self.assertEqual(absent['abilityModifiers']['con'], 0)
        self.assertEqual(absent['saves']['fort'], 3)
        zero = derive_sheet(self.core, history, 'human', dict(scores, con=0))
        self.assertEqual(zero['abilityModifiers']['con'], -5)

    def test_all_named_conditions_have_structured_rules(self):
        conditions = self.core['effects']['conditions']
        rules = condition_policies(self.core)
        self.assertEqual(len(conditions), 38)
        self.assertNotIn('sheetConditionRulesById', self.core['effects'])
        self.assertEqual(len(rules), len(conditions))
        for rule in rules.values():
            self.assertTrue(any(rule[k] for k in ('flags', 'modifiers', 'operations')))

    def test_condition_modifiers_and_implications(self):
        sheet = self.sheet(condition_ids=['sickened', 'frightened', 'shaken', 'entangled'])
        self.assertEqual(sheet['abilityScores']['dex'], 12)
        self.assertEqual(sheet['saves']['fort'], 0)
        self.assertEqual(sheet['landSpeedFt'], 15)
        paralyzed = self.sheet(condition_ids=['paralyzed'])
        self.assertEqual(paralyzed['abilityScores']['str'], 0)
        self.assertEqual(paralyzed['abilityScores']['dex'], 0)
        self.assertEqual(paralyzed['landSpeedFt'], 0)
        self.assertFalse(paralyzed['attacks'][0]['canAct'])

    def test_sickened_penalty_applies_to_weapon_damage(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True, hand='primary')
        base = self.sheet(equipment=[blade])['attacks'][0]
        sick = self.sheet(equipment=[blade], condition_ids=['sickened'])['attacks'][0]
        self.assertEqual(sick['attackBonus'], base['attackBonus'] - 2)
        self.assertEqual(sick['weaponDamageModifier'], base['weaponDamageModifier'] - 2)
        self.assertEqual(sick['totalWeaponDamageModifier'], base['totalWeaponDamageModifier'] - 2)
        bare = self.sheet()['attacks'][0]
        self.assertEqual(self.sheet(condition_ids=['sickened'])['attacks'][0]['weaponDamageModifier'],
                         bare['weaponDamageModifier'] - 2)

    def test_half_speed_preserves_fraction_and_is_json_serializable(self):
        history = dict(characterLevel=3, classBaseCombat=dict(bab=3, fort=3, ref=1, will=1))
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        sheet = derive_sheet(self.core, history, 'human', scores, condition_ids=['blinded'],
                             natural_speeds={'climb': 15, 'fly': 35}, fly_maneuverability='good')
        self.assertEqual(sheet['landSpeedFt'], 15)
        self.assertEqual(sheet['speedsById'], {'land': 15, 'climb': 7.5,
                                               'fly': {'speedFt': 17.5, 'maneuverability': 'good'}})
        json.dumps({'landSpeedFt': sheet['landSpeedFt'], 'speedsById': sheet['speedsById']})

    def test_helpless_and_prone_melee_penalties_do_not_double(self):
        context = {'incomingAttackKind': 'melee'}
        helpless = self.sheet(condition_ids=['helpless'], attack_context=context)
        both = self.sheet(condition_ids=['helpless', 'prone'], attack_context=context)
        self.assertEqual(both['ac']['normal']['total'], helpless['ac']['normal']['total'])
        ranged = self.sheet(condition_ids=['helpless', 'prone'], attack_context={'incomingAttackKind': 'ranged'})
        helpless_ranged = self.sheet(condition_ids=['helpless'], attack_context={'incomingAttackKind': 'ranged'})
        self.assertEqual(ranged['ac']['normal']['total'], helpless_ranged['ac']['normal']['total'] + 4)

    def test_pinned_cannot_make_normal_weapon_attacks(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True, hand='primary')
        pinned = self.sheet(equipment=[blade], condition_ids=['pinned'])
        self.assertFalse(pinned['attacks'][0]['canAct'])
        self.assertEqual(pinned['attacks'][0]['blockedReason'], 'pinned-weapon-attack-restriction')
        self.assertEqual(pinned['landSpeedFt'], 0)

    def test_pinned_defense_uses_attacker_context(self):
        def pinned(**ctx):
            return self.sheet(condition_ids=['pinned'], attack_context=ctx)
        pinner = pinned(attackerIsPinner=True, incomingAttackKind='melee')
        outsider = pinned(attackerIsPinner=False, incomingAttackKind='melee')
        ranged = pinned(attackerIsPinner=False, incomingAttackKind='ranged')
        self.assertEqual(pinner['abilityScores']['dex'], 0)
        self.assertEqual(pinner['abilityModifiers']['dex'], -5)
        self.assertEqual(pinner['ac']['normal']['total'], 5)
        self.assertEqual(outsider['ac']['normal']['total'], 1)
        self.assertEqual(ranged['ac']['normal']['total'], 5)
        self.assertEqual(pinner['disarmDefenseModifier'], 4)
        self.assertEqual(outsider['disarmDefenseModifier'], 0)
        self.assertIn('pinned-defense-requires-attacker-context', pinned()['needsReview'])
        self.assertNotIn('helpless', pinner['conditionFlags'])
        self.assertTrue(condition_policies(self.core)['helpless']['operations']['coupDeGrace']['cannotTargetCriticalImmune'])

    def test_haste_applies_to_known_modes_and_competes_with_enhancement(self):
        from tools.effect_state import active_effects, apply_spell
        catalog = self.core['effects']['spellEffectsBySpellId']
        haste = active_effects(apply_spell([], catalog, 'haste', 5, 0, lambda _: 1), catalog, 0)
        longstrider = active_effects(apply_spell([], catalog, 'longstrider', 5, 0, lambda _: 1), catalog, 0)
        sheet = self.sheet(active_effects=haste + longstrider,
                           natural_speeds={'climb': 10, 'fly': 50, 'swim': 0}, fly_maneuverability='good')
        self.assertEqual(sheet['landSpeedFt'], 60)  # +30, not +30 and +10
        self.assertEqual(sheet['speedsById']['climb'], 20)
        self.assertEqual(sheet['speedsById']['fly']['speedFt'], 80)
        self.assertEqual(sheet['speedsById']['swim'], 0)
        blinded = self.sheet(active_effects=haste, condition_ids=['blinded'], natural_speeds={'fly': 35},
                             fly_maneuverability='good')
        self.assertEqual(blinded['landSpeedFt'], 30)
        self.assertEqual(blinded['speedsById']['fly']['speedFt'], 32.5)
        armor = dict(instanceId='armor', itemId='armor:chainmail')
        boosted = self.sheet(active_effects=haste, equipment=[armor])
        self.assertEqual(boosted['landSpeedFt'], 40)
        self.assertNotIn('enhanced-speed-with-armor-or-load-needs-review', boosted['needsReview'])
        known = self.sheet('gnome', active_effects=longstrider, equipment=[dict(armor, sizeId='small')])
        self.assertEqual(known['landSpeedFt'], 20)
        self.assertNotIn('enhanced-speed-with-armor-or-load-needs-review', known['needsReview'])

    def test_limited_turn_budgets(self):
        for condition in ('staggered', 'disabled', 'nauseated'):
            flags = self.sheet(condition_ids=[condition])['conditionFlags']
            turn, _ = start_next_turn(new_encounter(['actor']), condition_flags_by_actor={'actor': flags})
            with self.assertRaises(ValueError):
                spend_action(turn, 'full-round')
            turn = spend_action(turn, 'move')
            with self.assertRaises(ValueError):
                spend_action(turn, 'move')

    def test_locked_gauntlet_projects_numbers_and_keeps_adjudication_text(self):
        gauntlet = dict(instanceId='g', itemId='armor:gauntlet-locked', hand='primary')
        blade = dict(instanceId='blade', itemId='weapon:longsword', held=True)
        plate = dict(instanceId='armor', itemId='armor:full-plate', fitted=True)
        open_sheet = self.sheet(equipment=[gauntlet])
        self.assertEqual(open_sheet['lockedGauntlets'][0]['effectiveWeightLb'], 5)
        self.assertTrue(open_sheet['attacks'][0]['allowsLethalViaGauntlet'])
        locked = dict(gauntlet, securedWeaponInstanceId='blade')
        sheet = self.sheet(equipment=[locked, blade, plate], carried_weight_lb=60)
        self.assertEqual(sheet['carriedWeightAdjustmentLb'], -5)
        self.assertEqual(sheet['attacks'][0]['disarmDefenseBonus'], 10)
        self.assertTrue(sheet['lockedGauntlets'][0]['handUnavailableForCastingOrSkills'])
        self.assertIn('full-round action', sheet['lockedGauntlets'][0]['adjudicationText'])
        stunned = self.sheet(equipment=[locked, blade], condition_ids=['stunned'])
        self.assertIn('adjudicate-drop-secured-weapon', stunned['needsReview'])
        self.assertFalse(stunned['attacks'][0]['canAct'])
        with self.assertRaises(ValueError):
            self.sheet(equipment=[locked])

    def test_prone_attack_profiles_and_defense(self):
        restriction = condition_policies(self.core)['prone']['operations']['prohibitedWeaponUse']
        ids = [*restriction['exceptWeaponIds'], 'weapon:longbow', 'weapon:longsword']
        equipment = [dict(instanceId=id_, itemId=id_, proficient=True) for id_ in ids]
        upright = self.sheet(equipment=equipment)
        prone = self.sheet(equipment=equipment, condition_ids=['prone'], attack_context={'incomingAttackKind': 'ranged'})
        self.assertEqual([a['canAct'] for a in prone['attacks']], [True] * 7 + [False, True])
        for item_id in ('weapon:dart', 'weapon:shuriken-5'):
            with self.subTest(item_id=item_id):
                index = ids.index(item_id)
                self.assertEqual(prone['attacks'][index]['attackBonus'], upright['attacks'][index]['attackBonus'])
        self.assertEqual(prone['attacks'][-1]['attackBonus'], upright['attacks'][-1]['attackBonus'] - 4)
        self.assertEqual(prone['ac']['normal']['total'], upright['ac']['normal']['total'] + 4)
        melee = self.sheet(condition_ids=['prone'], attack_context={'incomingAttackKind': 'melee'})
        self.assertEqual(melee['ac']['normal']['total'], upright['ac']['normal']['total'] - 4)

    def test_sheet_damage_reduction_into_hp(self):
        from tools.injury import resolve_sheet_damage
        from tools.level_history import replay_level_history
        history = replay_level_history(self.core, ['barbarian'] * 7)
        defender = derive_sheet(self.core, history, 'human',
                                dict(str=14, dex=16, con=12, int=10, wis=10, cha=10),
                                damage_reduction_grants=[dict(sourceId='confirmed-ward', amount=5,
                                                              bypassAnyOf=[['good', 'slashing']])])
        self.assertEqual([r['amount'] for r in defender['damageReduction']], [1, 5])
        blade = dict(instanceId='blade', itemId='weapon:longsword', held=True, alignmentPropertyIds=['holy'])
        attack = self.sheet(equipment=[blade], alignment_id='LG')['attacks'][0]
        state = dict(hp=20, maxHp=20)
        first = resolve_sheet_damage(self.core, state, defender, attack=attack, weapon=4, round_id=1)
        self.assertEqual(first['weaponPrevented'], 1)
        self.assertEqual(first['state']['hp'], 17)
        second = resolve_sheet_damage(self.core, first['state'], defender, weapon=6, round_id=1)
        self.assertEqual(second['weaponPrevented'], 4)
        self.assertEqual(second['state']['hp'], 15)
        third = resolve_sheet_damage(self.core, second['state'], defender, weapon=6, round_id=2)
        self.assertEqual(third['weaponPrevented'], 5)

    def test_equipment_slots_two_weapon_feats_and_defense(self):
        sword = dict(instanceId='sword', itemId='weapon:longsword', hand='primary', proficient=True)
        dagger = dict(instanceId='dagger', itemId='weapon:dagger', hand='offhand', proficient=True)
        baseline = self.sheet(equipment=[sword, dagger])
        routine = baseline['twoWeaponRoutine']
        self.assertEqual((routine['mainHandPenalty'], routine['offHandPenalty']), (-4, -8))
        self.assertEqual(routine['mainHand']['instanceId'], 'sword')
        self.assertEqual(baseline['equipmentSlots']['bySlot']['grip-offhand'], 'dagger')
        feats = ['two-weapon-fighting', 'improved-two-weapon-fighting', 'greater-two-weapon-fighting', 'two-weapon-defense']
        trained = self.sheet(equipment=[sword, dagger], feat_ids=feats,
                             attack_context={'fightingDefensively': True})
        routine = trained['twoWeaponRoutine']
        self.assertEqual((routine['mainHandPenalty'], routine['offHandPenalty']), (-2, -2))
        self.assertEqual(routine['offHand']['attackBonuses'], [3, -2, -7])
        self.assertEqual(trained['ac']['normal']['total'], baseline['ac']['normal']['total'] + 2)
        self.assertEqual(trained['ac']['touch']['total'], baseline['ac']['touch']['total'])
        with self.assertRaisesRegex(ValueError, 'occupied'):
            self.sheet(equipment=[sword, dict(dagger, hand='primary')])
        with self.assertRaisesRegex(ValueError, 'ring-left'):
            self.sheet(equipment=[dict(sword, slotId='ring-left'), dict(dagger, slotId='ring-left')])

    def test_two_handed_double_weapon_and_shield_bash(self):
        staff = dict(instanceId='staff', itemId='weapon:quarterstaff', proficient=True)
        self.assertFalse(self.sheet(equipment=[dict(staff, hand='primary')])['attacks'][0]['canAct'])
        two_hands = self.sheet(equipment=[dict(staff, gripHands=['primary', 'offhand'])], double_weapon_instance_id='staff')
        self.assertTrue(two_hands['twoWeaponRoutine']['doubleWeapon'])
        shield = dict(instanceId='shield', itemId='armor:shield-light-steel', hand='offhand', proficient=True,
                      bashWeaponId='weapon:spiked-shield-light', additionIds=['armor:shield-spikes'])
        sword = dict(instanceId='sword', itemId='weapon:longsword', hand='primary', proficient=True)
        context = {'shieldBashUsedInstanceIds': ['shield']}
        no_feat = self.sheet(equipment=[sword, shield], attack_context=context)
        feat = self.sheet(equipment=[sword, shield], attack_context=context, feat_ids=['improved-shield-bash'])
        self.assertEqual(no_feat['twoWeaponRoutine']['offHand']['instanceId'], 'shield')
        self.assertEqual(no_feat['attacks'][1]['physicalDamage']['typeIds'], ['piercing'])
        self.assertEqual(feat['ac']['normal']['total'], no_feat['ac']['normal']['total'] + 1)

    def test_ranger_style_and_buckler(self):
        from tools.level_history import replay_level_history
        history = replay_level_history(self.core, ['ranger'] * 6)
        gear = [dict(instanceId='sword', itemId='weapon:longsword', hand='primary', proficient=True),
                dict(instanceId='dagger', itemId='weapon:dagger', hand='offhand', proficient=True),
                dict(instanceId='buckler', itemId='armor:buckler', hand='offhand')]
        scores = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
        light = derive_sheet(self.core, history, 'human', scores, equipment=gear,
                             ranger_combat_style='two-weapon')
        heavy = derive_sheet(self.core, history, 'human', scores, equipment=gear + [
            dict(instanceId='plate', itemId='armor:full-plate', fitted=True)], ranger_combat_style='two-weapon')
        self.assertEqual(light['twoWeaponRoutine']['offHandPenalty'], -2)
        self.assertEqual(len(light['twoWeaponRoutine']['offHand']['attackBonuses']), 2)
        self.assertEqual(heavy['twoWeaponRoutine']['offHandPenalty'], -8)
        self.assertEqual(light['attacks'][1]['breakdown']['grip'], -1)
        used = derive_sheet(self.core, history, 'human', scores, equipment=gear,
                            attack_context={'bucklerArmUsedInstanceIds': ['buckler']})
        self.assertEqual(used['ac']['normal']['total'], light['ac']['normal']['total'] - 1)

    def test_familiar_spell_choices_and_repeated_grants(self):
        from tools.feat_selection import check_familiar_spell_selection
        known = {'chain-lightning': 6, 'magic-missile': 1, 'time-stop': 9, 'fireball': 3, 'identify': 1, 'wish': 8}
        picks = [dict(featId='familiar-spell', choices={'spellId': key})
                 for key in ('chain-lightning', 'magic-missile', 'magic-missile')]
        sheet = self.sheet(known_spell_levels=known, feat_choices=picks)
        self.assertEqual([o['spellId'] for o in sheet['familiarSpellChoices']['eligible']],
                         ['magic-missile', 'fireball', 'chain-lightning'])
        self.assertEqual([o['spellId'] for o in sheet['familiarSpellChoices']['needsReview']], ['identify'])
        self.assertEqual([o['label'] for o in sheet['familiarSpellGrants']],
                         ['Familiar Spell, Chain Lightning 1/day', 'Familiar Spell, Magic Missile 2/day'])
        facts = dict(feats=picks, characterLevel=21, hasFamiliar=True, abilityScores={'int': 25})
        self.assertEqual(check_familiar_spell_selection(self.core, facts, 'magic-missile',
                         known_spell_levels=known)['status'], 'eligible')
        self.assertEqual(check_familiar_spell_selection(self.core, facts, 'identify',
                         known_spell_levels=known, verified_material_cost_gp={'identify': 100})['status'], 'ineligible')

    def test_weapon_focus_choices_and_dynamic_ray_spells(self):
        from tools.feat_selection import check_weapon_focus_selection
        from tools.level_history import replay_level_history
        known = {'ray-of-frost': 0, 'magic-missile': 1}
        weapon = dict(instanceId='sword', itemId='weapon:longsword')
        picks = [dict(featId='weapon-focus', choices={'weaponId': id_}) for id_ in
                 ('weapon:longsword', 'weapon:grapple', 'weapon:ray', 'weapon:unarmed-strike')]
        history = replay_level_history(self.core, ['fighter', 'wizard'])
        scores = dict(str=14, dex=16, con=12, int=16, wis=10, cha=10)
        args = dict(equipment=[weapon], weapon_proficiencies=['weapon:longsword'], known_spell_levels=known)
        clean = derive_sheet(self.core, history, 'human', scores, **args)
        focused = derive_sheet(self.core, history, 'human', scores, feat_choices=picks, **args)
        self.assertEqual(focused['attacks'][0]['attackBonus'], clean['attacks'][0]['attackBonus'] + 1)
        self.assertEqual(focused['grappleBonus'], clean['grappleBonus'] + 1)
        self.assertEqual(focused['specialAttackModifiers']['weapon:unarmed-strike'], 1)
        choices = {o['weaponId'] for o in focused['weaponFocusChoices']}
        self.assertTrue({'weapon:longsword', 'weapon:grapple', 'weapon:ray',
                         'weapon:unarmed-strike'} <= choices)
        # the fighter's own proficiency grant widens the focus choices too
        self.assertIn('weapon:greataxe', choices)
        self.assertIn('Weapon Focus, Ray', [o['label'] for o in focused['weaponFocusGrants']])
        later = derive_sheet(self.core, history, 'human', scores, feat_choices=picks,
                             **dict(args, known_spell_levels=dict(known, **{'scorching-ray': 2})))
        self.assertEqual({o['spellId'] for o in later['knownSpells'] if o.get('weaponFocusAttackBonus') == 1},
                         {'ray-of-frost', 'scorching-ray'})
        facts = dict(feats=[], weaponProficiencies=['weapon:longsword'], classLevels={'fighter': 1}, baseAttackBonus=1)
        self.assertEqual(check_weapon_focus_selection(self.core, facts, 'weapon:ray')['status'], 'ineligible')
        self.assertEqual(check_weapon_focus_selection(self.core, facts, 'weapon:dagger')['status'], 'ineligible')
        self.assertEqual(check_weapon_focus_selection(self.core, dict(facts, classLevels={'wizard': 1}),
                         'weapon:ray')['status'], 'eligible')

    def test_dependent_weapon_feats_use_exact_choice(self):
        from tools.feat_selection import check_weapon_focus_selection
        ray = {'weaponId': 'weapon:ray'}
        picks = [dict(featId=feat, choices=ray) for feat in (
            'weapon-focus', 'greater-weapon-focus', 'weapon-specialization', 'greater-weapon-specialization')]
        facts = dict(feats=picks[:1], classLevels={'fighter': 8, 'wizard': 1},
                     weaponProficiencies=['weapon:longsword'])
        for feat in ('greater-weapon-focus', 'weapon-specialization'):
            self.assertEqual(check_weapon_focus_selection(self.core, facts, 'weapon:ray', feat_id=feat)['status'], 'eligible')
            self.assertEqual(check_weapon_focus_selection(self.core, facts, 'weapon:longsword', feat_id=feat)['status'], 'ineligible')
        sheet = self.sheet(feat_choices=picks, known_spell_levels={'ray-of-frost': 0})
        self.assertEqual(sheet['knownSpells'][0]['weaponFocusAttackBonus'], 2)
        self.assertEqual(sheet['knownSpells'][0]['weaponSpecializationDamageBonus'], 4)

    def test_confirmed_feat_grants_reach_sheet(self):
        picks = [dict(featId=key, choices=choice) for key, choice in (
            ('martial-weapon-proficiency', {'weaponId': 'weapon:longsword'}),
            ('improved-critical', {'weaponId': 'weapon:longsword'}),
            ('skill-focus', {'skillId': 'jump'}), ('toughness', {}), ('toughness', {}),
            ('extra-turning', {}), ('extra-turning', {}), ('rapid-reload', {'weaponId': 'weapon:crossbow-light'}))]
        sheet = self.sheet(feat_choices=picks, skill_ranks={'jump': 0}, turning_pool_ids=['turn-undead'], equipment=[
            dict(instanceId='sword', itemId='weapon:longsword', keen=True),
            dict(instanceId='bow', itemId='weapon:crossbow-light')])
        self.assertEqual(sheet['skillTotals']['jump'], 5)
        self.assertEqual(sheet['featMaxHpBonus'], 6)
        self.assertEqual(sheet['extraTurningUsesByPool'], {'turn-undead': 8})
        self.assertEqual(sheet['attacks'][0]['nonproficiencyPenalty'], 0)
        self.assertEqual(sheet['attacks'][0]['criticalProfile'], {'threatMinimum': 17, 'multiplier': 2})
        self.assertEqual(sheet['attacks'][1]['reload'], {'action': 'free', 'provokes': True})

    def test_grip_and_familiar_spell_read_generated_rules(self):
        from copy import deepcopy
        from tools.equipment_slots import grip_adjustment
        from tools.familiar_spell import familiar_spell_choices
        core = deepcopy(self.core)
        weapon = core['inventory']['itemsById']['weapon:crossbow-heavy']
        self.assertEqual(grip_adjustment(weapon, {'effectiveCategory': 'Ranged Weapon'}, ('primary',)), (True, -4))
        weapon['gripProfile']['oneHandAttackPenalty'] = -3
        self.assertEqual(grip_adjustment(weapon, {'effectiveCategory': 'Ranged Weapon'}, ('primary',)), (True, -3))
        known = {'chain-lightning': 6}
        self.assertTrue(familiar_spell_choices(core, known)['eligible'])
        core['feats']['byId']['familiar-spell']['spellGrant']['maximumKnownSpellLevel'] = 5
        self.assertFalse(familiar_spell_choices(core, known)['eligible'])

    def test_deity_weapon_inherits_focus_only_for_selected_actor(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True)
        item = self.core['inventory']['itemsById']
        self.assertEqual(item['gear:holly']['divineFocus']['kind'], 'nature')
        self.assertEqual(item['gear:holy-symbol-wooden']['divineFocus']['kind'], 'holy-symbol')
        self.assertNotIn('divineFocus', self.sheet(equipment=[blade])['attacks'][0])
        focus = self.sheet(equipment=[blade], holy_weapon_id='weapon:longsword')['attacks'][0]['divineFocus']
        self.assertEqual(focus, {'kind': 'holy-symbol', 'requiresEquipped': True, 'via': 'deity-weapon'})
        self.assertNotIn('divineFocus', item['weapon:longsword'])

    def spell_sheet(self, casts, equipment, **kw):
        spells = self.core['effects']['spellEffectsBySpellId']
        instances = []
        for spell_id, caster_level, instance_id in casts:
            instances = apply_spell(instances, spells, spell_id, caster_level, 100, lambda sides: sides,
                                    item_instance_id=instance_id)
        return derive_sheet(self.core, dict(characterLevel=6, classBaseCombat=dict(bab=6, fort=5, ref=2, will=0)),
                            'human', dict(str=14, dex=16, con=12, int=10, wis=10, cha=10),
                            equipment=equipment,
                            active_effects=active_effects(instances, spells, 100), alignment_id='LN', **kw)

    def test_magic_weapon_enhancement_is_intrinsic_to_the_instance(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True,
                     hand='primary', masterwork=True)
        plain = dict(blade, instanceId='plain', masterwork=False)
        base = self.spell_sheet([], [blade])['attacks'][0]
        self.assertEqual(base['attackBonus'], 9)
        self.assertEqual(base['damageBypassTags'], [])
        # +1 spell grant vs +1 masterwork: enhancement does not stack.
        enchanted = self.spell_sheet([('magic-weapon', 6, 'blade')], [blade])['attacks'][0]
        self.assertEqual(enchanted['attackBonus'], base['attackBonus'])
        self.assertEqual(enchanted['weaponDamageModifier'], base['weaponDamageModifier'] + 1)
        self.assertIn('magic', enchanted['damageBypassTags'])
        ordinary = self.spell_sheet([('magic-weapon', 6, 'plain')], [plain])['attacks'][0]
        # A plain weapon fully gains the +1: spell grant equals masterwork baseline.
        self.assertEqual(ordinary['attackBonus'], base['attackBonus'])
        # Greater magic weapon: +1 per four caster levels, maximum +5.
        for caster_level, damage in ((5, 2), (9, 3), (17, 5), (20, 5)):
            with self.subTest(caster_level=caster_level):
                attack = self.spell_sheet([('magic-weapon-greater', caster_level, 'blade')], [blade])['attacks'][0]
                self.assertEqual(attack['weaponDamageModifier'], damage)
        # Two active grants resolve to the highest, never the sum.
        both = self.spell_sheet([('magic-weapon', 6, 'blade'), ('magic-weapon-greater', 9, 'blade')],
                                [blade])['attacks'][0]
        self.assertEqual(both['weaponDamageModifier'], 3)
        # A grant naming another instance leaves this weapon untouched.
        other = self.spell_sheet([('magic-weapon', 6, 'other')], [blade])['attacks'][0]
        self.assertEqual(other['attackBonus'], base['attackBonus'])
        self.assertEqual(other['damageBypassTags'], [])

    def test_magic_vestment_enhances_armor_and_shield_instances(self):
        shirt = dict(instanceId='shirt', itemId='armor:chain-shirt')
        base = self.spell_sheet([], [shirt])
        self.assertEqual({key: base['ac'][key]['total'] for key in ('normal', 'touch', 'flatFooted')},
                         dict(normal=17, touch=13, flatFooted=14))
        vested = self.spell_sheet([('magic-vestment', 9, 'shirt')], [shirt])
        self.assertEqual({key: vested['ac'][key]['total'] for key in ('normal', 'touch', 'flatFooted')},
                         dict(normal=20, touch=13, flatFooted=17))
        self.assertEqual(self.spell_sheet([('magic-vestment', 20, 'shirt')], [shirt])['ac']['normal']['total'], 22)
        # A weapon-kind grant does not touch armor, and armor does not touch touch-AC.
        self.assertEqual(self.spell_sheet([('magic-weapon', 6, 'shirt')], [shirt])['ac']['normal']['total'], 17)
        shield = dict(instanceId='sh', itemId='armor:shield-heavy-steel', hand='offhand')
        shielded = self.spell_sheet([('magic-vestment', 9, 'sh')], [shield])
        self.assertEqual({key: shielded['ac'][key]['total'] for key in ('normal', 'touch', 'flatFooted')},
                         dict(normal=18, touch=13, flatFooted=15))

    def spell_sheet_with_choices(self, casts):
        """Build active effects where each cast is (spell_id, caster_level, kwargs)."""
        spells = self.core['effects']['spellEffectsBySpellId']
        instances = []
        for spell_id, caster_level, kwargs in casts:
            instances = apply_spell(instances, spells, spell_id, caster_level, 100, lambda sides: sides, **kwargs)
        return active_effects(instances, spells, 100)

    def bare_sheet(self, active_effects=(), equipment=(), **kw):
        return derive_sheet(self.core, dict(characterLevel=6, classBaseCombat=dict(bab=6, fort=5, ref=2, will=0)),
                            'human', dict(str=14, dex=16, con=12, int=10, wis=10, cha=10),
                            equipment=equipment, active_effects=active_effects, alignment_id='LN', **kw)

    def test_resist_energy_and_spell_resistance_reach_item_defenses(self):
        chosen = self.spell_sheet_with_choices([('resist-energy', 7, {'choices': {'energyType': 'fire'}}),
                                                ('spell-resistance', 5, {})])
        sheet = self.bare_sheet(chosen)
        self.assertEqual(sheet['itemDefenses']['energyResistance'], {'fire': 20})
        self.assertEqual(sheet['itemDefenses']['spellResistance'], 17)
        maxed = self.bare_sheet(self.spell_sheet_with_choices([('resist-energy', 11, {'choices': {'energyType': 'cold'}})]))
        self.assertEqual(maxed['itemDefenses']['energyResistance'], {'cold': 30})
        # Without a confirmed energy type the spell grants nothing.
        unchosen = self.bare_sheet([(effect, {'casterLevel': 7})
                                    for effect in self.core['effects']['spellEffectsBySpellId']['resist-energy']])
        self.assertEqual(unchosen['itemDefenses']['energyResistance'], {})

    def test_stoneskin_damage_reduction_applies_until_adamantine(self):
        stoned = self.bare_sheet(self.spell_sheet_with_choices([('stoneskin', 10, {})]))
        self.assertEqual(stoned['damageReduction'], [{'amount': 10, 'bypassAnyOf': [['adamantine']]}])
        hit = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), stoned, weapon=8, round_id=1)
        self.assertEqual(hit['weaponPrevented'], 8)
        bypassed = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), stoned, weapon=8, round_id=1,
                                        bypass_tags={'adamantine'})
        self.assertEqual(bypassed['weaponPrevented'], 0)

    def test_protection_from_arrows_applies_only_vs_ranged(self):
        warded = self.bare_sheet(self.spell_sheet_with_choices([('protection-from-arrows', 10, {})]))
        melee = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), warded, weapon=8, round_id=1,
                                     attack=dict(attackKind='melee'))
        ranged = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), warded, weapon=8, round_id=1,
                                      attack=dict(attackKind='ranged'))
        unknown = resolve_sheet_damage(self.core, dict(hp=30, maxHp=30), warded, weapon=8, round_id=1)
        self.assertEqual((melee['weaponPrevented'], ranged['weaponPrevented'], unknown['weaponPrevented']),
                         (0, 8, 0))

    def test_keen_edge_doubles_only_piercing_or_slashing(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True, hand='primary')
        staff = dict(instanceId='staff', itemId='weapon:quarterstaff', proficient=True,
                     gripHands=['primary', 'offhand'])
        base_blade = self.bare_sheet(equipment=[blade])['attacks'][0]['criticalProfile']
        self.assertEqual(base_blade, {'threatMinimum': 19, 'multiplier': 2})
        keen = self.bare_sheet(self.spell_sheet_with_choices([('keen-edge', 6, {'item_instance_id': 'blade'})]),
                               equipment=[blade])['attacks'][0]['criticalProfile']
        self.assertEqual(keen, {'threatMinimum': 17, 'multiplier': 2})
        # A blunt weapon keeps its threat range.
        base_staff = self.bare_sheet(equipment=[staff])['attacks'][0]['criticalProfile']
        denied = self.bare_sheet(self.spell_sheet_with_choices([('keen-edge', 6, {'item_instance_id': 'staff'})]),
                                 equipment=[staff])['attacks'][0]['criticalProfile']
        self.assertEqual(base_staff, denied)

    def test_shillelagh_enhances_a_wielded_club_or_staff(self):
        staff = dict(instanceId='staff', itemId='weapon:quarterstaff', proficient=True,
                     gripHands=['primary', 'offhand'])
        base = self.bare_sheet(equipment=[staff], double_weapon_instance_id='staff')['attacks'][0]
        enhanced = self.bare_sheet(self.spell_sheet_with_choices(
            [('shillelagh', 6, {'item_instance_id': 'staff'})]),
            equipment=[staff], double_weapon_instance_id='staff')['attacks'][0]
        self.assertEqual(enhanced['attackBonus'], base['attackBonus'] + 1)
        self.assertEqual(enhanced['weaponDamageModifier'], base['weaponDamageModifier'] + 1)
        self.assertIn('magic', enhanced['damageBypassTags'])

    def test_morale_swings_and_conditional_deflection_on_the_sheet(self):
        blade = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True, hand='primary')
        base = self.bare_sheet(equipment=[blade])['attacks'][0]
        hope = self.bare_sheet(self.spell_sheet_with_choices([('good-hope', 6, {})]),
                               equipment=[blade])
        despair = self.bare_sheet(self.spell_sheet_with_choices([('crushing-despair', 6, {})]),
                                  equipment=[blade])
        self.assertEqual(hope['attacks'][0]['attackBonus'], base['attackBonus'] + 2)
        self.assertEqual(hope['saves']['will'], self.bare_sheet()['saves']['will'] + 2)
        self.assertEqual(despair['attacks'][0]['attackBonus'], base['attackBonus'] - 2)
        self.assertEqual(despair['attacks'][0]['weaponDamageModifier'], base['weaponDamageModifier'] - 2)
        # Magic circle's deflection gates on the incoming source alignment.
        good_attacker = self.bare_sheet(self.spell_sheet_with_choices([('magic-circle-against-evil', 6, {})]),
                                        attack_context=dict(sourceAlignmentTags=['evil']))
        evil_attacker = self.bare_sheet(self.spell_sheet_with_choices([('magic-circle-against-evil', 6, {})]),
                                        attack_context=dict(sourceAlignmentTags=['good']))
        self.assertEqual(good_attacker['ac']['normal']['total'], evil_attacker['ac']['normal']['total'] + 2)

    def test_ability_checks_carry_condition_and_spell_modifiers(self):
        base = self.bare_sheet()
        shaken = self.bare_sheet(condition_ids=['shaken'])
        self.assertEqual(base['abilityChecks'],
                         {stat: base['abilityModifiers'][stat] for stat in base['abilityModifiers']})
        self.assertEqual(shaken['abilityChecks'],
                         {stat: value - 2 for stat, value in base['abilityChecks'].items()})

    def test_movement_modes_resolve_per_mode_with_fly_maneuverability(self):
        buffed = self.bare_sheet(self.spell_sheet_with_choices([('expeditious-retreat', 6, {})]),
                                 natural_speeds={'swim': 20, 'fly': 50}, fly_maneuverability='average')
        self.assertEqual(buffed['speedsById'],
                         {'land': 60, 'swim': 20, 'fly': dict(speedFt=50, maneuverability='average')})
        plain = self.bare_sheet(natural_speeds={'swim': 20, 'climb': 15})
        self.assertEqual(plain['speedsById'], {'land': 30, 'swim': 20, 'climb': 15})
        self.assertEqual(plain['landSpeedFt'], 30)
        # Without any non-land data the map is land-only, matching the legacy field.
        bare = self.bare_sheet()
        self.assertEqual(bare['speedsById'], {'land': 30})

    def test_item_grants_apply_on_direct_equipment_sheets(self):
        # The effectsById itemGrants bridge reaches both input modes: a direct
        # equipment entry resolves the same catalogue grants as the ledger.
        belt = dict(instanceId='b', itemId='magic:wondrous:belt-of-giant-strength-4', slotId='waist')
        self.assertEqual(self.sheet(equipment=[belt])['abilityScores']['str'], 18)
        # Assignment gates still bind outside the ledger.
        stone = dict(instanceId='i', itemId='magic:wondrous:ioun-stone-pale-blue-rhomboid')
        self.assertEqual(self.sheet(equipment=[stone])['abilityScores']['str'], 14)
        self.assertEqual(self.sheet(equipment=[dict(stone, iounOrbitConfirmed=True)])['abilityScores']['str'], 16)
        # Wearer gates still bind outside the ledger.
        dwarf_belt = dict(instanceId='d', itemId='magic:wondrous:belt-of-dwarvenkind', slotId='waist')
        self.assertEqual(self.sheet('dwarf', equipment=[dwarf_belt])['abilityScores']['con'], 12)
        self.assertEqual(self.sheet(equipment=[dwarf_belt])['abilityScores']['con'], 14)

    def test_consumed_item_grants_nothing(self):
        from tools.item_custody import add_item, equip_item, new_inventory

        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:belt-of-giant-strength-4',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        state = equip_item(self.core, state, 'hero', key, slotId='waist')
        sheet = self.sheet(inventory_state=state, actor_id='hero')
        self.assertEqual(sheet['abilityScores']['str'], 18)
        state['itemsByInstanceId'][key]['state']['consumed'] = True
        sheet = self.sheet(inventory_state=state, actor_id='hero')
        self.assertEqual(sheet['abilityScores']['str'], 14)

    def test_two_weapon_heavy_off_hand_rows(self):
        # The typed penalties table (COMBAT MODIFIERS.txt:42-46): the heavy
        # off-hand rows and the double weapon's light off-hand treatment.
        main = dict(instanceId='m', itemId='weapon:longsword', hand='primary', proficient=True)
        heavy = dict(instanceId='o', itemId='weapon:longsword', hand='offhand', proficient=True)
        routine = self.sheet(equipment=[main, heavy])['twoWeaponRoutine']
        self.assertEqual((routine['mainHandPenalty'], routine['offHandPenalty']), (-6, -10))
        routine = self.sheet(equipment=[main, heavy],
                             feat_ids=['two-weapon-fighting'])['twoWeaponRoutine']
        self.assertEqual((routine['mainHandPenalty'], routine['offHandPenalty']), (-4, -4))
        staff = dict(instanceId='d', itemId='weapon:flail-dire', gripHands=['primary', 'offhand'],
                     proficient=True)
        routine = self.sheet(equipment=[staff], double_weapon_instance_id='d')['twoWeaponRoutine']
        self.assertTrue(routine['doubleWeapon'])
        self.assertEqual((routine['mainHandPenalty'], routine['offHandPenalty']), (-4, -8))

    def test_melee_strength_grip_multipliers(self):
        sword = dict(instanceId='w', itemId='weapon:longsword', proficient=True)
        one = self.sheet(equipment=[dict(sword, gripHands=['primary'])])['attacks'][0]
        two = self.sheet(equipment=[dict(sword, gripHands=['primary', 'offhand'])])['attacks'][0]
        off = self.sheet(equipment=[dict(sword, hand='offhand')])['attacks'][0]
        self.assertEqual((one['strengthDamageModifier'], two['strengthDamageModifier'],
                          off['strengthDamageModifier']), (2, 3, 1))
        light = dict(instanceId='w', itemId='weapon:sword-short', gripHands=['primary', 'offhand'],
                     proficient=True)
        rapier = dict(instanceId='w', itemId='weapon:rapier', gripHands=['primary', 'offhand'],
                      proficient=True)
        # Light weapons two-handed and the rapier never get the 1-1/2 Strength bonus.
        self.assertEqual(self.sheet(equipment=[light])['attacks'][0]['strengthDamageModifier'], 2)
        self.assertEqual(self.sheet(equipment=[rapier])['attacks'][0]['strengthDamageModifier'], 2)
        # A Strength penalty applies in full: the halving and the 1-1/2 multiplier
        # speak of the Strength bonus.
        weak = dict(str=9, dex=16, con=12, int=10, wis=10, cha=10)
        grip = derive_sheet(self.core, dict(characterLevel=3,
                            classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)), 'human', dict(weak),
                            equipment=[dict(sword, gripHands=['primary', 'offhand'])])['attacks'][0]
        self.assertEqual(grip['strengthDamageModifier'], -1)

    def test_grapple_uses_the_special_size_column(self):
        self.assertEqual(self.sheet()['grappleBonus'], 5)
        self.assertEqual(self.sheet('halfling')['grappleBonus'], 1)
        bull = (dict(id='bull', operation='modifier', statId='ability:str', amount=4,
                     bonusType='enhancement'), {})
        self.assertEqual(self.sheet(active_effects=[bull])['grappleBonus'], 7)

    def test_ability_damage_reduces_scores_on_the_sheet(self):
        # Ability damage is lost score points (CONDITIONS.txt "Ability Damaged"):
        # the ledger reduces the score itself, and the poison machines' ledger
        # reaches the sheet through the actor-state projection.
        damaged = self.sheet(ability_damage={'str': 4, 'dex': 2})
        self.assertEqual((damaged['abilityScores']['str'], damaged['abilityScores']['dex']), (10, 14))
        self.assertEqual(float(damaged['carryingLimits']['heavyLb']), 100.0)
        self.assertEqual(damaged['ac']['normal']['total'], 12)
        for bad in ({'str': -1}, {'luck': 1}):
            with self.assertRaises(ValueError):
                self.sheet(ability_damage=bad)
        from tools.ability_damage import poison_actor
        from tools.actor_state import new_state, project_sheet
        state = poison_actor(self.core, new_state(), 'poison', onset=0, rolled=7, save_total=5,
                             caster_level=6, wis_modifier=2, now=100)
        sheet, swept, _ = project_sheet(self.core, dict(characterLevel=3,
                                        classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)),
                                        'human', dict(str=14, dex=16, con=12, int=10, wis=10, cha=10),
                                        state, now=100)
        self.assertEqual((sheet['abilityScores']['con'], sheet['saves']['fort'], swept['abilityDamage']),
                         (5, 0, {'con': 7}))
        with self.assertRaisesRegex(ValueError, 'live in the actor state'):
            project_sheet(self.core, dict(characterLevel=3,
                          classBaseCombat=dict(bab=3, fort=3, ref=1, will=1)), 'human',
                          dict(str=14, dex=16, con=12, int=10, wis=10, cha=10), state,
                          now=100, ability_damage={})

    def test_effective_scores_floor_at_zero(self):
        drain = (dict(id='str-drain', operation='modifier', statId='ability:str', amount=-20,
                      bonusType='penalty'), {})
        sheet = self.sheet(active_effects=[drain])
        self.assertEqual(sheet['abilityScores']['str'], 0)
        self.assertEqual((float(sheet['carryingLimits']['lightLb']),
                          float(sheet['carryingLimits']['heavyLb'])), (0.0, 0.0))

    def test_negative_level_penalties_reach_the_sheet(self):
        levels = [dict(id='l1', kind='energy-drain', saveDc=15),
                  dict(id='l2', kind='energy-drain', saveDc=15)]
        clean = self.sheet(skill_ranks={'hide': 5})
        drained = self.sheet(skill_ranks={'hide': 5}, negative_levels=levels)
        self.assertEqual((clean['saves']['fort'] - drained['saves']['fort'],
                          clean['abilityChecks']['str'] - drained['abilityChecks']['str'],
                          clean['skillTotals']['hide'] - drained['skillTotals']['hide']), (2, 2, 2))
        self.assertEqual((drained['negativeLevels']['count'], drained['negativeLevels']['hitPointPenalty'],
                          drained['negativeLevels']['effectiveLevel']), (2, -10, 1))

    def test_condition_score_forcing_and_supersession(self):
        paralyzed = self.sheet(condition_ids=['paralyzed'])
        self.assertEqual((paralyzed['abilityScores']['dex'], paralyzed['ac']['normal']['total']), (0, 5))
        both = self.sheet(condition_ids=['fatigued', 'exhausted'])
        self.assertEqual((both['abilityScores']['str'], both['abilityScores']['dex']), (8, 10))
