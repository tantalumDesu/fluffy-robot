import json
import unittest

from tools.actor_state import apply_cast, new_state
from tools.creature_size import equipment_size, size_adjusted_abilities, size_profile
from tools.effect_state import active_spells, apply_spell
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.polymorph_forms import alter_self_profile
from tools.sheet_effects import damage_reduction_rows, modifier_total

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


CLOCK = dict(gameSeconds=0)


def pairs(instances):
    return [(effect, {'casterLevel': instance['casterLevel'], **instance.get('choices', {})})
            for instance in instances for effect in CATALOG[instance['spellId']]]


HISTORY = dict(characterLevel=6, classLevels={'cleric': 6},
               classBaseCombat=dict(bab=4, fort=4, ref=2, will=4))
SCORES = dict(str=15, dex=14, con=14, int=12, wis=16, cha=10)

DOG_FORM = dict(creatureType='humanoid', sizeId='small', hitDice=1, naturalArmorBonus=0,
                movement={'land': 40},
                naturalWeapons=[dict(kind='natural-weapon', naturalAttackId='bite', name='Bite',
                                     count=1, damageDice='1d4', damageText='1d4+1',
                                     damageTypes=['bludgeoning', 'piercing', 'slashing'],
                                     attackBonus=2, attackMode='melee')],
                racialSkillBonuses=['+4 racial bonus on Jump checks'],
                racialBonusFeats=['Alertness'], canSpeak=False, hasFineManipulation=False,
                templated=False)


class CorpusRowTest(unittest.TestCase):
    def test_righteous_might_rows_match_its_prose(self):
        rows = CATALOG['righteous-might']
        change = rows[0]
        self.assertEqual((change['operation'], change['steps'], change['exclusiveGroup']),
                         ('size-change', 1, 'magical-size-change'))
        self.assertEqual((change['sizeAbilityAdjustments'], change['bodyWeightMultiplier'],
                          change['resizesWornAndCarriedGear'], change['speedChanges']),
                         ({'str': 4, 'con': 2}, '8', True, False))
        self.assertFalse(change.get('multipleSizeEffectsStack'))
        self.assertNotIn('requiresCreatureType', change)
        armor = next(row for row in rows if row.get('statId') == 'natural-armor')
        self.assertEqual((armor['amount'], armor['bonusType']), (2, 'enhancement'))
        dr = [row for row in rows if row['operation'] == 'damage-reduction']
        self.assertEqual(len(dr), 2)
        self.assertEqual((dr[0]['amount'], dr[0]['bypassAnyOf'], dr[0]['choiceGate']),
                         (3, [['evil']], {'field': 'channel', 'equals': 'positive'}))
        self.assertEqual((dr[1]['amount'], dr[1]['bypassAnyOf'], dr[1]['choiceGate']),
                         (3, [['good']], {'field': 'channel', 'equals': 'negative'}))
        self.assertEqual(change['duration'], {'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})

    def test_enlarge_and_reduce_share_the_size_stacking_group(self):
        for spell_id in ('enlarge-person', 'enlarge-person-mass', 'reduce-person', 'reduce-person-mass'):
            row = CATALOG[spell_id][0]
            self.assertEqual((row['exclusiveGroup'], row['multipleSizeEffectsStack']),
                             ('magical-size-change', False))

    def test_iron_body_rows_match_its_prose(self):
        rows = CATALOG['iron-body']
        by_stat = {row['statId']: row['amount'] for row in rows if row.get('statId', '').startswith('ability:')}
        self.assertEqual(by_stat, {'ability:str': 6, 'ability:dex': -6})
        dex = next(row for row in rows if row.get('statId') == 'ability:dex')
        self.assertEqual((dex['floorScore'], dex['bonusType']), (1, None))
        dr = next(row for row in rows if row['operation'] == 'damage-reduction')
        self.assertEqual((dr['amount'], dr['bypassAnyOf']), (15, [['adamantine']]))
        tags = {row['effectTag'] for row in rows if row['operation'] == 'immunity'}
        self.assertEqual(tags, {'blindness', 'deafness', 'ability-damage', 'disease', 'drowning',
                                'electricity', 'poison', 'stunning', 'critical-hits'})
        half = next(row for row in rows if row['operation'] == 'energy-half-damage')
        self.assertEqual(half['energyTypes'], ['acid', 'fire'])
        speed = next(row for row in rows if row['operation'] == 'speed-multiplier')
        self.assertEqual((speed['multiplier'], speed['mode']), (0.5, 'land'))
        armor_profile = next(row for row in rows if row['operation'] == 'body-armor-profile')
        self.assertEqual((armor_profile['armorCheckPenalty'], armor_profile['arcaneSpellFailurePercent'],
                          armor_profile['likeArmorId']), (-8, 50, 'armor:full-plate'))
        unarmed = next(row for row in rows if row['operation'] == 'unarmed-damage-override')
        self.assertEqual((unarmed['damageDiceBySize'], unarmed['consideredArmed']),
                         ({'small': '1d4', 'medium': '1d6'}, True))
        properties = next(row for row in rows if row['operation'] == 'form-properties')
        self.assertEqual((properties['weightFactor'], properties['sinksInWater'],
                          properties['survivesOceanPressure'], properties['cannotDrink'],
                          properties['cannotUseWindInstruments'],
                          properties['vulnerableToMetalSpecialAttacks'],
                          properties['noPhysiologyOrRespiration']),
                         (10, True, True, True, True, True, True))
        self.assertEqual(rows[0]['duration'], {'unit': 'minute', 'perCasterLevel': 1, 'dismissible': True})

    def test_tensers_transformation_rows_match_its_prose(self):
        rows = CATALOG['tensers-transformation']
        by_stat = {row['statId']: (row['amount'], row['bonusType']) for row in rows
                   if row.get('statId', '').startswith('ability:')}
        self.assertEqual(by_stat, {'ability:str': (4, 'enhancement'), 'ability:dex': (4, 'enhancement'),
                                   'ability:con': (4, 'enhancement')})
        con = next(row for row in rows if row.get('statId') == 'ability:con')
        self.assertEqual(con['hpPolicy'], 'adjust-current-and-max-by-hd-not-temporary-hp')
        natural = next(row for row in rows if row.get('statId') == 'natural-armor')
        self.assertEqual((natural['amount'], natural['bonusType']), (4, None))
        fort = next(row for row in rows if row.get('statId') == 'save:fort')
        self.assertEqual((fort['amount'], fort['bonusType']), (5, 'competence'))
        proficiencies = next(row for row in rows if row['operation'] == 'grants-proficiencies')
        self.assertEqual(proficiencies['categories'], ['simple', 'martial'])
        bab = next(row for row in rows if row['operation'] == 'bab-override')
        self.assertEqual(bab['formula'], 'equals-character-level')
        blocks = next(row for row in rows if row['operation'] == 'blocks-spellcasting')
        self.assertEqual(blocks['blocks'], ['spells', 'spell-completion-items', 'spell-activation-items'])
        self.assertEqual(rows[0]['duration'], {'unit': 'round', 'perCasterLevel': 1})

    def test_alter_self_row_matches_its_prose(self):
        row = CATALOG['alter-self'][0]
        self.assertEqual((row['operation'], row['sameCreatureTypeRequired'], row['maximumSizeSteps'],
                          row['hitDiceCap']), ('form-assumption', True, 1, 5))
        self.assertEqual(row['movementCaps'], {'flying': 120, 'nonflying': 60})
        self.assertTrue(all((row['retainsAbilityScores'], row['retainsClassBabAndSaves'],
                             row['keepsExtraordinaryFromClassLevels'], row['noNewExtraordinary'],
                             row['noSupernaturalOrSpellLikeFromForm'], row['templateFormsBarred'],
                             row['equipmentMeldsOrStays'])))
        self.assertEqual((row['disguiseBonus'], row['choiceFields']), (10, ['formCreatureId']))
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10, 'dismissible': True})


class RighteousMightTest(unittest.TestCase):
    def test_the_channel_choice_is_mandatory_and_typed(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die)
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die, choices={'channel': 'none'})
        apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die, choices={'channel': 'positive'})

    def test_the_channel_choice_picks_the_dr_bypass(self):
        positive = pairs([apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die,
                                      choices={'channel': 'positive'})[0]])
        self.assertEqual(damage_reduction_rows(positive),
                         [dict(amount=3, bypassAnyOf=[['evil']])])
        negative = pairs([apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die,
                                      choices={'channel': 'negative'})[0]])
        self.assertEqual(damage_reduction_rows(negative), [dict(amount=3, bypassAnyOf=[['good']])])

    def test_size_machinery_applies_the_growth(self):
        instance = apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die,
                               choices={'channel': 'positive'})[0]
        profile = size_profile(CORE, 'human', active_effects=pairs([instance]))
        self.assertEqual((profile['sizeId'], profile['reachFt']), ('large', 10))
        self.assertEqual(size_adjusted_abilities(profile, SCORES),
                         dict(SCORES, str=19, con=16))
        self.assertEqual(equipment_size(CORE, profile, 'medium', affected_by_size_change=True), 'large')
        self.assertEqual(equipment_size(CORE, profile, 'medium'), 'medium')

    def test_size_effects_do_not_stack_with_enlarge_person(self):
        grown = apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die,
                            choices={'channel': 'positive'})
        with self.assertRaises(ValueError):
            apply_spell(grown, CATALOG, 'enlarge-person', 6, CLOCK, die)
        enlarged = apply_spell([], CATALOG, 'enlarge-person', 6, CLOCK, die)
        with self.assertRaises(ValueError):
            apply_spell(enlarged, CATALOG, 'righteous-might', 6, CLOCK, die,
                        choices={'channel': 'positive'})
        # Unrelated spells are unaffected by the group.
        apply_spell(grown, CATALOG, 'mage-armor', 6, CLOCK, die)

    def test_it_expires_on_its_rounds_per_level_duration(self):
        instance = apply_spell([], CATALOG, 'righteous-might', 6, CLOCK, die,
                               choices={'channel': 'positive'})[0]
        self.assertEqual(active_spells([instance], dict(gameSeconds=35)), [instance])
        self.assertEqual(active_spells([instance], dict(gameSeconds=37)), [])


class IronBodyTest(unittest.TestCase):
    def setUp(self):
        self.instance = apply_spell([], CATALOG, 'iron-body', 6, CLOCK, die)[0]
        self.effects = pairs([self.instance])

    def test_ability_swaps_reach_the_sheet(self):
        from tools.derived_stats import derive_sheet
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, active_effects=self.effects)
        self.assertEqual((sheet['abilityScores']['str'], sheet['abilityScores']['dex']),
                         (21, 8))
        low_dex = derive_sheet(CORE, HISTORY, 'human', dict(SCORES, dex=4),
                               active_effects=self.effects)
        self.assertEqual(low_dex['abilityScores']['dex'], 1)

    def test_dr_immunities_and_protections_resolve(self):
        self.assertEqual(damage_reduction_rows(self.effects), [dict(amount=15, bypassAnyOf=[['adamantine']])])
        from tools.effect_state import blocks_effect
        self.assertTrue(blocks_effect(self.effects, effect_tags=('critical-hits',)))
        self.assertTrue(blocks_effect(self.effects, effect_tags=('poison',)))
        self.assertFalse(blocks_effect(self.effects, effect_tags=('energy-drain',)))


class TensersTransformationTest(unittest.TestCase):
    def setUp(self):
        self.effects = pairs([apply_spell([], CATALOG, 'tensers-transformation', 6, CLOCK, die)[0]])

    def test_bonuses_resolve_as_typed(self):
        self.assertEqual(modifier_total('ability:str', self.effects), 4)
        self.assertEqual(modifier_total('ability:dex', self.effects), 4)
        self.assertEqual(modifier_total('ability:con', self.effects), 4)
        self.assertEqual(modifier_total('natural-armor', self.effects), 4)
        self.assertEqual(modifier_total('save:fort', self.effects), 5)
        # ...and none of it leaks onto other saves.
        self.assertEqual(modifier_total('save:will', self.effects), 0)

    def test_the_sheet_applies_the_enhancements(self):
        from tools.derived_stats import derive_sheet
        sheet = derive_sheet(CORE, HISTORY, 'human', SCORES, active_effects=self.effects)
        self.assertEqual((sheet['abilityScores']['str'], sheet['abilityScores']['con']),
                         (19, 18))


class AlterSelfTest(unittest.TestCase):
    def test_a_valid_form_composes_the_sheet_pieces(self):
        profile = alter_self_profile(CORE, 6, normal_creature_type='humanoid',
                                     normal_size_id='medium', form=DOG_FORM)
        self.assertEqual((profile['sizeChange']['steps'], profile['sizeChange']['requiresCreatureType']),
                         (-1, 'humanoid'))
        self.assertEqual(profile['naturalWeapons'][0]['naturalAttackId'], 'bite')
        self.assertEqual((profile['movement'], profile['naturalArmorBonus']), ({'land': 40}, 0))
        self.assertEqual((profile['spellcasting']['canUseVerbalComponents'],
                          profile['spellcasting']['canUseSomaticComponents']), (False, False))
        self.assertEqual((profile['disguiseBonus'], profile['racialBonusFeats']), (10, ['Alertness']))

    def test_the_spell_rules_fail_closed(self):
        for form in (dict(DOG_FORM, creatureType='animal'),
                     dict(DOG_FORM, sizeId='tiny'),
                     dict(DOG_FORM, sizeId='huge'),
                     dict(DOG_FORM, hitDice=6),
                     dict(DOG_FORM, hitDice=0),
                     dict(DOG_FORM, templated=True),
                     dict(DOG_FORM, movement={'fly': 150}),
                     dict(DOG_FORM, movement={'land': 90}),
                     dict(DOG_FORM, movement={}),
                     dict(DOG_FORM, naturalWeapons=[{'name': 'Bite'}])):
            with self.assertRaises(ValueError):
                alter_self_profile(CORE, 6, normal_creature_type='humanoid',
                                   normal_size_id='medium', form=form)
        with self.assertRaises(ValueError):
            alter_self_profile(CORE, 5, normal_creature_type='humanoid', normal_size_id='medium',
                               form=dict(DOG_FORM, hitDice=6))
        with self.assertRaises(ValueError):
            alter_self_profile(CORE, 4, normal_creature_type='humanoid', normal_size_id='medium',
                               form=dict(DOG_FORM, hitDice=5))
        alter_self_profile(CORE, 5, normal_creature_type='humanoid', normal_size_id='medium',
                           form=dict(DOG_FORM, hitDice=5))
        alter_self_profile(CORE, 6, normal_creature_type='humanoid', normal_size_id='medium',
                           form=dict(DOG_FORM, movement={'fly': 120}))

    def test_the_cast_requires_the_form_choice_and_its_rows_expire(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'alter-self', 6, CLOCK, die)
        instance = apply_spell([], CATALOG, 'alter-self', 6, CLOCK, die,
                               choices={'formCreatureId': 'dog'})[0]
        self.assertEqual(instance['choices'], {'formCreatureId': 'dog'})
        self.assertEqual(active_spells([instance], dict(gameSeconds=600 * 6 - 1)), [instance])
        self.assertEqual(active_spells([instance], dict(gameSeconds=600 * 6 + 1)), [])

    def test_the_profile_size_change_feeds_the_size_machinery(self):
        profile = alter_self_profile(CORE, 6, normal_creature_type='humanoid',
                                     normal_size_id='medium', form=DOG_FORM)
        sized = size_profile(CORE, 'human', active_effects=[(profile['sizeChange'], {})])
        self.assertEqual(sized['sizeId'], 'small')
        self.assertEqual(size_adjusted_abilities(sized, SCORES), SCORES)


class IntegrationTest(unittest.TestCase):
    def test_righteous_might_flows_through_the_actor_state(self):
        from tools.actor_state import project_sheet
        state = new_state()
        state = apply_cast(state, CORE, 'righteous-might', 6, CLOCK, die,
                           choices={'channel': 'positive'})
        sheet, swept, expired = project_sheet(CORE, HISTORY, 'human', SCORES, state, now=CLOCK)
        self.assertEqual((expired, len(swept['spellInstances'])), ([], 1))
        self.assertEqual(damage_reduction_rows([(effect, {'casterLevel': 6, **instance.get('choices', {})})
                                                for instance in swept['spellInstances']
                                                for effect in CATALOG[instance['spellId']]]),
                         [dict(amount=3, bypassAnyOf=[['evil']])])


if __name__ == '__main__':
    unittest.main()
