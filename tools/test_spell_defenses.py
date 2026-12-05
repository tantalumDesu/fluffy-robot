import json
import unittest

from tools.actor_state import apply_cast, new_state, project_sheet
from tools.effect_state import active_spells, apply_spell, blocks_effect
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.spell_defenses import spell_immunity_profile

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


CLOCK = dict(gameSeconds=0)


def pairs(instance):
    return [(effect, {'casterLevel': instance['casterLevel'], **instance.get('choices', {})})
            for effect in CATALOG[instance['spellId']]]


class CorpusRowTest(unittest.TestCase):
    def test_spell_immunity_row_matches_its_prose(self):
        row = CATALOG['spell-immunity'][0]
        self.assertEqual((row['operation'], row['maxSpellLevel'], row['exclusiveGroup']),
                         ('spell-immunity', 4, 'spell-immunity'))
        self.assertEqual(row['protectionVia'], 'unbeatable-spell-resistance')
        self.assertEqual((row['choiceFields'], row['choiceKind']), (['selectedSpells'], 'spell-selection'))
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10})
        self.assertEqual(row['source']['heading'], 'Spell Immunity')

    def test_greater_spell_immunity_row_raises_the_ceiling(self):
        row = CATALOG['spell-immunity-greater'][0]
        self.assertEqual((row['maxSpellLevel'], row['exclusiveGroup']), (8, 'spell-immunity'))
        self.assertEqual(row['source']['heading'], 'Spell Immunity, Greater')

    def test_globe_row_nets_fourth_level_or_lower(self):
        row = CATALOG['globe-of-invulnerability'][0]
        self.assertEqual(row['operation'], 'globe-invulnerability')
        self.assertEqual(row['spellLevelMax'], 4)
        self.assertEqual(row['levelRule'], 'use the level appropriate to the caster')
        self.assertTrue(row['suppressesEnteringEffects'])
        self.assertEqual(row['areaSemantics'], 'caller-adjudicated')
        self.assertEqual(row['duration'], {'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})


class SelectionProfileTest(unittest.TestCase):
    def test_allowance_is_one_spell_per_four_caster_levels(self):
        for level, allowance in ((4, 1), (7, 1), (8, 2), (12, 3), (20, 5)):
            profile = spell_immunity_profile(CORE, level, ['fireball'])
            self.assertEqual((profile['allowance'], profile['maxSpellLevel']), (allowance, 4))

    def test_multi_list_spells_count_at_their_lowest_level(self):
        # Bestow curse is cleric 3 / sorcerer-wizard 4 / adept 3: lowest listed 3.
        profile = spell_immunity_profile(CORE, 4, ['bestow-curse'])
        self.assertEqual(profile['levelsBySpellId'], {'bestow-curse': 3})

    def test_selections_above_the_ceiling_fail_closed(self):
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, ['cone-of-cold'])  # wizard 5
        profile = spell_immunity_profile(CORE, 8, ['cone-of-cold'], greater=True)
        self.assertEqual(profile['levelsBySpellId'], {'cone-of-cold': 5})

    def test_bad_selections_fail_closed(self):
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 3, ['fireball'])  # one per four levels: zero below 4th
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, [])
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, 'fireball')
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, [''])
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, ['fireball', 'fireball'])
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, ['no-such-spell'])
        with self.assertRaises(ValueError):
            spell_immunity_profile(CORE, 4, ['fireball', 'lightning-bolt'])  # allowance 1
        self.assertTrue(spell_immunity_profile(CORE, 8, ['fireball', 'lightning-bolt']))


class ApplySpellTest(unittest.TestCase):
    def test_selections_persist_on_the_instance(self):
        instances = apply_spell([], CATALOG, 'spell-immunity', 8, CLOCK, die,
                                choices={'selectedSpells': ['fireball', 'lightning-bolt']})
        self.assertEqual(instances[0]['choices'], {'selectedSpells': ['fireball', 'lightning-bolt']})
        self.assertEqual(active_spells(instances, dict(gameSeconds=600 * 8 - 1)), instances)
        self.assertEqual(active_spells(instances, dict(gameSeconds=600 * 8 + 1)), [])

    def test_structural_selections_fail_closed_at_application(self):
        for bad in ({}, {'selectedSpells': 'fireball'}, {'selectedSpells': []},
                    {'selectedSpells': ['fireball', '  ']},
                    {'selectedSpells': ['fireball', 'fireball']},
                    {'selectedSpells': ['fireball', 'lightning-bolt']}):  # allowance 1 at CL 4
            with self.assertRaises(ValueError):
                apply_spell([], CATALOG, 'spell-immunity', 4, CLOCK, die, choices=bad)
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'spell-immunity', 3, CLOCK, die, choices={'selectedSpells': ['fireball']})

    def test_only_one_immunity_spell_is_active_at_a_time(self):
        first = apply_spell([], CATALOG, 'spell-immunity', 8, CLOCK, die,
                            choices={'selectedSpells': ['fireball']})
        with self.assertRaises(ValueError):
            apply_spell(first, CATALOG, 'spell-immunity-greater', 12, CLOCK, die,
                        choices={'selectedSpells': ['cone-of-cold']})
        greater = apply_spell([], CATALOG, 'spell-immunity-greater', 12, CLOCK, die,
                              choices={'selectedSpells': ['cone-of-cold']})
        with self.assertRaises(ValueError):
            apply_spell(greater, CATALOG, 'spell-immunity', 8, CLOCK, die,
                        choices={'selectedSpells': ['fireball']})
        # Unrelated spells are unaffected by the exclusion group.
        apply_spell(greater, CATALOG, 'mage-armor', 8, CLOCK, die)

    def test_the_globe_takes_its_rounds_from_the_caster_level(self):
        instances = apply_spell([], CATALOG, 'globe-of-invulnerability', 6, CLOCK, die)
        self.assertEqual(active_spells(instances, dict(gameSeconds=35)), instances)
        self.assertEqual(active_spells(instances, dict(gameSeconds=37)), [])


class BlocksEffectTest(unittest.TestCase):
    def setUp(self):
        self.immune = apply_spell([], CATALOG, 'spell-immunity', 8, CLOCK, die,
                                  choices={'selectedSpells': ['fireball', 'lightning-bolt']})[0]
        self.globe = apply_spell([], CATALOG, 'globe-of-invulnerability', 6, CLOCK, die)[0]

    def test_a_selected_spell_is_blocked_while_the_immunity_last(self):
        self.assertTrue(blocks_effect(pairs(self.immune), spell_id='fireball', spell_level=3))
        self.assertFalse(blocks_effect(pairs(self.immune), spell_id='cone-of-cold', spell_level=5))
        self.assertFalse(blocks_effect(pairs(self.immune), spell_id='magic-missile', spell_level=1))

    def test_unbeatable_spell_resistance_never_blocks_sr_immune_spells(self):
        self.assertTrue(blocks_effect(pairs(self.immune), spell_id='fireball', spell_level=3))
        self.assertFalse(blocks_effect(pairs(self.immune), spell_id='fireball', spell_level=3,
                                       sr_applies=False))

    def test_a_selected_spell_stays_warded_on_any_list(self):
        # The ward is per spell, not per level: a spell selected at its lowest
        # listed level is warded even when another list offers it higher.
        self.assertTrue(blocks_effect(pairs(self.immune), spell_id='fireball', spell_level=4))

    def test_greater_immunity_wards_eighth_level_spells(self):
        greater = apply_spell([], CATALOG, 'spell-immunity-greater', 12, CLOCK, die,
                              choices={'selectedSpells': ['cone-of-cold']})[0]
        self.assertTrue(blocks_effect(pairs(greater), spell_id='cone-of-cold', spell_level=5))
        self.assertFalse(blocks_effect(pairs(greater), spell_id='meteor-swarm', spell_level=9))

    def test_the_globe_excludes_by_level_regardless_of_spell_resistance(self):
        self.assertTrue(blocks_effect(pairs(self.globe), spell_id='fireball', spell_level=3,
                                      sr_applies=False))
        self.assertTrue(blocks_effect(pairs(self.globe), spell_id='ice-storm', spell_level=4))
        self.assertFalse(blocks_effect(pairs(self.globe), spell_id='cone-of-cold', spell_level=5))

    def test_spell_defenses_and_immunity_tags_still_block(self):
        shield = apply_spell([], CATALOG, 'shield', 6, CLOCK, die)[0]
        self.assertTrue(blocks_effect(pairs(shield), spell_id='magic-missile'))
        death_ward = apply_spell([], CATALOG, 'death-ward', 12, CLOCK, die)[0]
        self.assertTrue(blocks_effect(pairs(death_ward), effect_tags=('energy-drain',)))


class ActorStateIntegrationTest(unittest.TestCase):
    def test_the_warded_state_sweeps_and_projections_stay_clean(self):
        state = new_state()
        state = apply_cast(state, CORE, 'spell-immunity', 8, CLOCK, die,
                           choices={'selectedSpells': ['fireball']})
        scores = dict(str=10, dex=10, con=10, int=10, wis=18, cha=12)
        sheet, swept, expired = project_sheet(CORE, dict(characterLevel=8, classLevels={'cleric': 8},
                                                        classBaseCombat=dict(bab=6, fort=6, ref=2, will=6)),
                                              'human', scores, state, now=CLOCK)
        self.assertEqual((expired, swept['spellInstances']), ([], swept['spellInstances']))
        # Immunity is adjudicate-mode: the scores carry no standing modifiers
        # from the ward, and its selection still answers blocks_effect through
        # the same swept state.
        self.assertEqual(sheet['abilityScores']['wis'], 18)
        self.assertTrue(blocks_effect([(effect, {'casterLevel': 8, **instance.get('choices', {})})
                                       for instance in swept['spellInstances']
                                       for effect in CATALOG[instance['spellId']]],
                                      spell_id='fireball', spell_level=3))


if __name__ == '__main__':
    unittest.main()
