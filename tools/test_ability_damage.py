import json
import unittest

from tools.actor_state import new_state, project_sheet
from tools.ability_damage import contagion_actor, disease_actor, poison_actor
from tools.condition_cures import cure_actor
from tools.derived_stats import derive_sheet
from tools.effect_state import active_spells, apply_spell, break_enchantment, dispel_spell_instance
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import act_normally_chance

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']
DISEASES = {disease['id']: disease for disease in CORE['effects']['diseases']}


def die(sides):
    return sides


def low_die(sides):
    return 1


HISTORY = dict(characterLevel=6, classLevels={'druid': 6},
               classBaseCombat=dict(bab=4, fort=4, ref=2, will=4))
SCORES = dict(str=15, dex=14, con=14, int=12, wis=16, cha=10)
CLOCK = dict(gameSeconds=0)


def active_effects(instances, now=CLOCK):
    pairs = []
    for instance in active_spells(instances, now):
        rolled = instance.get('rolled', {})
        for effect in CATALOG[instance['spellId']]:
            params = {'casterLevel': instance['casterLevel'], **instance.get('choices', {})}
            key = effect.get('rollGroup') or effect['id']
            if key in rolled:
                params['rolled'] = rolled[key]
            pairs.append((effect, params))
    return pairs


class CorpusRowTest(unittest.TestCase):
    def test_ray_of_enfeeblement_row_matches_its_prose(self):
        row = CATALOG['ray-of-enfeeblement'][0]
        self.assertEqual(row['operation'], 'modifier')
        self.assertEqual(row['statId'], 'ability:str')
        self.assertEqual((row['amount']['kind'], row['amount']['dice']), ('dice-plus-caster-level-steps', '1d6'))
        self.assertEqual((row['amount']['base'], row['amount']['every'], row['amount']['max']), (1, 2, 5))
        self.assertEqual(row['floorScore'], 1)
        self.assertEqual(row['source']['heading'], 'Ray of Enfeeblement')

    def test_bestow_curse_rows_cover_the_three_curse_forms(self):
        rows = CATALOG['bestow-curse']
        self.assertEqual(len(rows), 11)
        self.assertTrue(all(row['cannotBeDispelled'] for row in rows))
        ability_rows = [row for row in rows if row.get('statId', '').startswith('ability:')]
        self.assertEqual(len(ability_rows), 6)
        for row in ability_rows:
            self.assertEqual((row['amount'], row['floorScore']), (-6, 1))
            self.assertEqual(row['choiceRequiredWhen'], {'ability': {'curseEffect': 'ability-score'}})
        penalties = {row['statId']: row['amount'] for row in rows
                     if row.get('statId', '').startswith(('attack', 'save', 'ability-check', 'skill'))}
        self.assertEqual(penalties, {'attack': -4, 'save': -4, 'ability-check': -4, 'skill': -4})
        chance = next(row for row in rows if row['operation'] == 'act-normally-chance')
        self.assertEqual((chance['percent'], chance['applicationMode']), (50, 'adjudicate'))

    def test_poison_and_contagion_rows_match_their_prose(self):
        poison = CATALOG['poison'][0]
        self.assertEqual((poison['operation'], poison['statId'], poison['dice']),
                         ('ability-damage', 'ability:con', '1d10'))
        self.assertEqual((poison['saveDcBase'], poison['saveDcHalfCasterLevel'], poison['saveDcAbility']),
                         (10, True, 'wis'))
        self.assertEqual(poison['onsetSeconds'], [0, 60])
        self.assertEqual(poison['duration'], {'kind': 'instantaneous'})
        contagion = CATALOG['contagion'][0]
        self.assertEqual(contagion['operation'], 'infect-disease')
        self.assertEqual(contagion['choiceValues']['disease'],
                         ['blinding-sickness', 'cackle-fever', 'filth-fever', 'mindfire',
                          'red-ache', 'the-shakes', 'slimy-doom'])
        self.assertTrue(contagion['strikesImmediately'])
        self.assertIn('permanently blinded', contagion['diseaseNotes']['blinding-sickness'])
        remove = CATALOG['remove-curse'][0]
        self.assertEqual((remove['dispelsSpellIds'], remove['doesNotCleanseCursedEquipment']),
                         (['bestow-curse'], True))
        breaker = CATALOG['break-enchantment'][0]
        self.assertEqual((breaker['casterLevelCheckCap'], breaker['dcBase'], breaker['cursedItemDc']),
                         (15, 11, 25))


class CurseApplicationTest(unittest.TestCase):
    def test_bestow_curse_ability_form_targets_one_score_and_never_expires(self):
        instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                choices={'curseEffect': 'ability-score', 'ability': 'str'})
        self.assertEqual(instances[0]['expiry'], {'kind': 'permanent'})
        self.assertEqual(active_spells(instances, dict(gameSeconds=10**9)), instances)
        self.assertEqual(active_spells(instances, 999), instances)
        effects = active_effects(instances)
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, active_effects=effects)
        self.assertEqual(sheet['abilityScores']['str'], 9)
        self.assertEqual(sheet['abilityScores']['dex'], 14)

    def test_bestow_curse_ability_form_requires_the_ability_choice(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                        choices={'curseEffect': 'ability-score'})
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                        choices={'curseEffect': 'attap-proof'})
        apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die, choices={'curseEffect': 'penalties'})

    def test_bestow_curse_penalty_form_hits_rolls_not_scores(self):
        instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                choices={'curseEffect': 'penalties'})
        effects = active_effects(instances)
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, active_effects=effects)
        self.assertEqual(sheet['abilityScores']['str'], 15)
        from tools.sheet_effects import modifier_total
        self.assertEqual(modifier_total('attack', effects), -4)
        self.assertEqual(modifier_total('save', effects), -4)
        self.assertEqual(modifier_total('ability-check', effects), -4)
        self.assertEqual(modifier_total('skill', effects), -4)

    def test_bestow_curse_act_normally_form_is_adjudicated(self):
        instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                choices={'curseEffect': 'act-normally'})
        self.assertEqual(act_normally_chance(active_effects(instances)), 50)
        penalty_instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                        choices={'curseEffect': 'penalties'})
        self.assertEqual(act_normally_chance(active_effects(penalty_instances)), 0)

    def test_remove_curse_dispels_an_active_bestow_curse(self):
        instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                choices={'curseEffect': 'ability-score', 'ability': 'str'})
        out, removed = dispel_spell_instance(instances, CLOCK, 'bestow-curse')
        self.assertTrue(removed)
        self.assertEqual(out, [])
        out, removed = dispel_spell_instance(instances, CLOCK, 'contagion')
        self.assertFalse(removed)
        self.assertEqual(out, instances)

    def test_break_enchantment_check_beats_the_effect_save_dc(self):
        instances = apply_spell([], CATALOG, 'bestow-curse', 6, CLOCK, die,
                                choices={'curseEffect': 'ability-score', 'ability': 'str'})
        # DC 11 + caster level 6 = 17; a 16 fails, a 17 frees the victim.
        out, removed = break_enchantment(CORE, instances, CLOCK, target_spell_id='bestow-curse', check_total=16)
        self.assertFalse(removed)
        out, removed = break_enchantment(CORE, instances, CLOCK, target_spell_id='bestow-curse', check_total=17)
        self.assertTrue(removed)
        self.assertEqual(out, [])

    def test_break_enchantment_cannot_free_a_higher_nondispellable_spell(self):
        core = json.loads(json.dumps(CORE))
        core['effects']['spellEffectsBySpellId']['meteor-swarm'] = [dict(
            operation='modifier', statId='ability:str', amount=-6, cannotBeDispelled=True,
            id='meteor-swarm:1', target='recipient', stacking='once-per-effect',
            duration={'unit': 'minute', 'perCasterLevel': 1})]
        instances = [dict(spellId='meteor-swarm', casterLevel=20, rolled={},
                          expiry={'kind': 'permanent'})]
        out, removed = break_enchantment(core, instances, CLOCK, target_spell_id='meteor-swarm',
                                         check_total=99)
        self.assertFalse(removed)
        with self.assertRaises(ValueError):
            break_enchantment(core, instances, CLOCK, target_spell_id='bestow-curse', check_total=0)


class DicePenaltyTest(unittest.TestCase):
    def test_ray_penalty_rolls_die_plus_caster_level_steps(self):
        for level, expected in ((1, 7), (5, 9), (9, 11), (12, 11)):
            instance = apply_spell([], CATALOG, 'ray-of-enfeeblement', level, CLOCK, die)[0]
            effects = active_effects([instance])
            from tools.sheet_effects import modifier_total
            self.assertEqual(modifier_total('ability:str', effects), -expected)

    def test_ray_penalty_floors_strength_at_one(self):
        scores = dict(SCORES, str=6)
        instance = apply_spell([], CATALOG, 'ray-of-enfeeblement', 6, CLOCK, die)[0]
        sheet = derive_sheet(CORE, HISTORY, 'human', scores, active_effects=active_effects([instance]))
        self.assertEqual((sheet['abilityScores']['str'], sheet['abilityModifiers']['str']), (1, -5))

    def test_ray_of_enfeeblement_expires_with_the_spell_duration(self):
        instance = apply_spell([], CATALOG, 'ray-of-enfeeblement', 6, CLOCK, die)[0]
        self.assertEqual(active_spells([instance], dict(gameSeconds=359)), [instance])
        self.assertEqual(active_spells([instance], dict(gameSeconds=361)), [])

    def test_touch_of_idiocy_rolls_one_die_for_all_three_scores(self):
        instance = apply_spell([], CATALOG, 'touch-of-idiocy', 4, CLOCK, die)[0]
        effects = active_effects([instance])
        rolled = {params.get('rolled') for effect, params in effects
                  if effect['operation'] == 'modifier'}
        self.assertEqual(rolled, {6})
        from tools.sheet_effects import modifier_total
        for stat in ('ability:int', 'ability:wis', 'ability:cha'):
            self.assertEqual(modifier_total(stat, effects), -6)

    def test_touch_of_idiocy_floors_mental_scores_at_one(self):
        scores = dict(SCORES, int=4, wis=3, cha=10)
        instance = apply_spell([], CATALOG, 'touch-of-idiocy', 4, CLOCK, die)[0]
        sheet = derive_sheet(CORE, HISTORY, 'human', scores, active_effects=active_effects([instance]))
        self.assertEqual((sheet['abilityScores']['int'], sheet['abilityScores']['wis'],
                          sheet['abilityScores']['cha']), (1, 1, 4))


class PoisonDeliveryTest(unittest.TestCase):
    def test_failed_initial_save_deals_damage_and_schedules_the_secondary_tick(self):
        actor = dict(abilityScores=dict(con=14), abilityDamage={})
        result = poison_actor(CORE, actor, 'poison', onset=0, rolled=7, save_total=12,
                              caster_level=6, wis_modifier=2, now=100)
        self.assertEqual(result['abilityDamage'], {'con': 7})
        self.assertEqual(result['poisons'], [dict(spellId='poison', saveDc=15, dueSeconds=160)])

    def test_successful_save_negates_and_leaves_no_pending_tick(self):
        actor = dict(abilityScores=dict(con=14), abilityDamage={})
        result = poison_actor(CORE, actor, 'poison', onset=0, rolled=7, save_total=15,
                              caster_level=6, wis_modifier=2, now=100)
        self.assertEqual((result['abilityDamage'], result.get('poisons')), ({}, []))

    def test_secondary_tick_requires_the_due_time_and_the_pending_record(self):
        actor = dict(abilityScores=dict(con=14), abilityDamage={})
        with self.assertRaises(ValueError):
            poison_actor(CORE, actor, 'poison', onset=60, rolled=7, save_total=5, now=100)
        struck = poison_actor(CORE, actor, 'poison', onset=0, rolled=7, save_total=5,
                              caster_level=6, wis_modifier=2, now=100)
        with self.assertRaises(ValueError):
            poison_actor(CORE, struck, 'poison', onset=60, rolled=4, save_total=5, now=159)
        result = poison_actor(CORE, struck, 'poison', onset=60, rolled=4, save_total=14, now=160)
        self.assertEqual((result['abilityDamage'], result['poisons']), ({'con': 11}, []))

    def test_heal_cancels_the_pending_poison_tick(self):
        actor = dict(abilityScores=dict(con=14), abilityDamage={})
        struck = poison_actor(CORE, actor, 'poison', onset=0, rolled=7, save_total=5,
                              caster_level=6, wis_modifier=2, now=100)
        healed = cure_actor(CORE, struck, 'heal', 200, resolved=True)
        self.assertEqual(healed['abilityDamage'], {})
        self.assertEqual(healed['poisons'], [])
        with self.assertRaises(ValueError):
            poison_actor(CORE, healed, 'poison', onset=60, rolled=4, save_total=5, now=200)


class ContagionDeliveryTest(unittest.TestCase):
    def test_failed_save_infects_and_the_disease_strikes_immediately(self):
        actor = dict(abilityScores=dict(dex=12, con=12), abilityDamage={})
        result = contagion_actor(CORE, actor, 'contagion', disease_id='filth-fever',
                                 save_total=5, spell_save_dc=14, rolled={'dex': 2, 'con': 3}, now=50)
        self.assertEqual(result['abilityDamage'], {'dex': 2, 'con': 3})
        self.assertEqual(len(result['diseases']), 1)
        record = result['diseases'][0]
        self.assertEqual((record['diseaseId'], record['saveDc'], record['consecutiveSaves']),
                         ('filth-fever', DISEASES['filth-fever']['dc'], 0))

    def test_successful_initial_save_and_bad_choices_fail_closed(self):
        actor = dict(abilityDamage={})
        result = contagion_actor(CORE, actor, 'contagion', disease_id='cackle-fever',
                                 save_total=14, spell_save_dc=14, rolled={'wis': 4}, now=0)
        self.assertEqual((result.get('diseases'), result['abilityDamage']), ([], {}))
        with self.assertRaises(ValueError):
            contagion_actor(CORE, actor, 'contagion', disease_id='mummy-rot',
                            save_total=5, spell_save_dc=14, rolled={'con': 4}, now=0)
        with self.assertRaises(ValueError):
            contagion_actor(CORE, actor, 'contagion', disease_id='cackle-fever',
                            save_total=5, spell_save_dc=14, rolled={'str': 4}, now=0)

    def test_blinding_sickness_rider_blinds_on_two_or_more_strength_damage(self):
        actor = dict(abilityDamage={})
        with self.assertRaises(ValueError):
            contagion_actor(CORE, actor, 'contagion', disease_id='blinding-sickness',
                            save_total=5, spell_save_dc=14, rolled={'str': 3}, now=10)
        blinded = contagion_actor(CORE, actor, 'contagion', disease_id='blinding-sickness',
                                  save_total=5, spell_save_dc=14, rolled={'str': 3}, now=10,
                                  rider_save_total=15)
        self.assertEqual(blinded['conditionOverrides'][0]['conditionId'], 'blinded')
        resisted = contagion_actor(CORE, actor, 'contagion', disease_id='blinding-sickness',
                                   save_total=5, spell_save_dc=14, rolled={'str': 3}, now=10,
                                   rider_save_total=16)
        self.assertEqual(resisted['conditionOverrides'], [])
        mild = contagion_actor(CORE, actor, 'contagion', disease_id='blinding-sickness',
                               save_total=5, spell_save_dc=14, rolled={'str': 1}, now=10,
                               rider_save_total=None)
        self.assertEqual(mild.get('conditionOverrides'), [])

    def test_daily_saves_recover_after_two_consecutive_successes(self):
        actor = dict(abilityDamage={}, diseases=[
            dict(diseaseId='red-ache', saveDc=15, consecutiveSaves=0, contractedAtSeconds=0,
                 sourceSpellId='contagion')])
        result = disease_actor(CORE, actor, disease_id='red-ache', rolled={'str': 5}, save_total=14)
        self.assertEqual((result['abilityDamage'], result['diseases'][0]['consecutiveSaves']),
                         ({'str': 5}, 0))
        result = disease_actor(CORE, result, disease_id='red-ache', rolled={'str': 5}, save_total=15)
        self.assertEqual((result['abilityDamage'], result['diseases'][0]['consecutiveSaves']), ({'str': 5}, 1))
        result = disease_actor(CORE, result, disease_id='red-ache', rolled={'str': 5}, save_total=15)
        self.assertEqual((result['abilityDamage'], result['diseases']), ({'str': 5}, []))

    def test_devil_chills_needs_three_saves_and_slimy_doom_risks_drain(self):
        actor = dict(abilityDamage={}, diseases=[
            dict(diseaseId='devil-chills', saveDc=14, consecutiveSaves=0, contractedAtSeconds=0,
                 sourceSpellId='contagion')])
        result = disease_actor(CORE, actor, disease_id='devil-chills', rolled={'str': 3}, save_total=15)
        self.assertEqual(result['diseases'][0]['consecutiveSaves'], 1)
        result = disease_actor(CORE, result, disease_id='devil-chills', rolled={'str': 3}, save_total=15)
        self.assertEqual(result['diseases'][0]['consecutiveSaves'], 2)
        result = disease_actor(CORE, result, disease_id='devil-chills', rolled={'str': 3}, save_total=15)
        self.assertEqual(result['diseases'], [])

        slimy = dict(abilityDamage={}, abilityDrain={}, diseases=[
            dict(diseaseId='slimy-doom', saveDc=14, consecutiveSaves=0, contractedAtSeconds=0,
                 sourceSpellId='contagion')])
        with self.assertRaises(ValueError):
            disease_actor(CORE, slimy, disease_id='slimy-doom', rolled={'con': 4}, save_total=5)
        struck = disease_actor(CORE, slimy, disease_id='slimy-doom', rolled={'con': 4},
                               save_total=5, drain_save_total=13)
        self.assertEqual((struck['abilityDamage'], struck['abilityDrain']), ({'con': 3}, {'con': 1}))
        resisted = disease_actor(CORE, slimy, disease_id='slimy-doom', rolled={'con': 4},
                                 save_total=5, drain_save_total=14)
        self.assertEqual(resisted['abilityDamage'], {'con': 4})

    def test_mummy_rot_never_recovers_on_saves_alone(self):
        actor = dict(abilityDamage={}, diseases=[
            dict(diseaseId='mummy-rot', saveDc=20, consecutiveSaves=8, contractedAtSeconds=0,
                 sourceSpellId='contagion')])
        result = disease_actor(CORE, actor, disease_id='mummy-rot', rolled={'con': 5}, save_total=20)
        self.assertEqual((result['abilityDamage'], result['diseases']), ({}, [
            dict(diseaseId='mummy-rot', saveDc=20, consecutiveSaves=9, contractedAtSeconds=0,
                 sourceSpellId='contagion')]))

    def test_remove_disease_and_heal_clear_afflictions(self):
        actor = dict(abilityDamage={'con': 6}, diseases=[
            dict(diseaseId='slimy-doom', saveDc=14, consecutiveSaves=1, contractedAtSeconds=0,
                 sourceSpellId='contagion')], poisons=[])
        cured = cure_actor(CORE, actor, 'remove-disease', 30, resolved=True)
        self.assertEqual((cured['diseases'], cured['abilityDamage']), ([], {'con': 6}))
        healed = cure_actor(CORE, actor, 'heal', 30, resolved=True)
        self.assertEqual((healed['diseases'], healed['abilityDamage']), ([], {}))

    def test_contagion_row_choices_match_the_spell_table_diseases(self):
        spell_diseases = set(CATALOG['contagion'][0]['diseaseIds'])
        self.assertEqual(spell_diseases, {'blinding-sickness', 'cackle-fever', 'filth-fever',
                                          'mindfire', 'red-ache', 'the-shakes', 'slimy-doom'})
        for disease_id in spell_diseases:
            self.assertIn(disease_id, DISEASES)


class ActorStateIntegrationTest(unittest.TestCase):
    def test_ray_of_enfeeblement_flows_through_the_projected_sheet(self):
        state = new_state()
        state = dict(state, spellInstances=apply_spell(state['spellInstances'], CATALOG,
                                                       'ray-of-enfeeblement', 6, CLOCK, die))
        sheet, swept, expired = project_sheet(CORE, HISTORY, 'human', SCORES, state, now=CLOCK)
        self.assertEqual((expired, swept['spellInstances']), ([], swept['spellInstances']))
        # Die 6 + three caster-level steps = 9 off Strength 15.
        self.assertEqual((sheet['abilityScores']['str'], sheet['abilityModifiers']['str']), (6, -2))


if __name__ == '__main__':
    unittest.main()
