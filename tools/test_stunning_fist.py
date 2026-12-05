import unittest

from tools.class_abilities import stunning_fist_profile
from tools.effect_state import apply_spell, current_temporary_hp, consume_temporary_hp
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import typed_effects

import json
from copy import deepcopy

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']
FEAT_EFFECTS = CORE['effects']['featEffectsByFeatId']


def die(sides):
    return sides


class StunningFistCorpusTest(unittest.TestCase):
    def test_corpus_row_matches_the_feat_prose(self):
        rows = FEAT_EFFECTS['stunning-fist']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['operation'], 'stunning-attack')
        self.assertEqual(row['saveDcFormula'], 'DC 10 + 1/2 your character level + your Wis modifier')
        self.assertEqual((row['saveDcBase'], row['saveDcHalfCharacterLevel'], row['saveDcAbility']),
                         (10, True, 'wis'))
        self.assertEqual(row['declaration'], 'before the attack roll')
        self.assertTrue(row['requiresUnarmedDamage'])
        self.assertEqual(row['cannotStun'], ['construct', 'ooze', 'plant', 'undead', 'incorporeal',
                                             'immune-to-critical-hits'])
        self.assertEqual(row['source']['file'], 'FEATS.txt')

    def test_never_a_standing_sheet_modifier(self):
        effects = [(effect, {}) for effect in FEAT_EFFECTS['stunning-fist']]
        self.assertEqual(list(typed_effects(effects, 'modifier')), [])


class StunningFistProfileTest(unittest.TestCase):
    def test_monk_uses_are_monk_level_plus_one_per_four_other_levels(self):
        profile = stunning_fist_profile(CORE, {'monk': 6})
        self.assertEqual(profile['usesPerDay'], 6)
        profile = stunning_fist_profile(CORE, {'monk': 4, 'fighter': 8})
        # 4 monk levels + one per four fighter levels.
        self.assertEqual(profile['usesPerDay'], 6)
        profile = stunning_fist_profile(CORE, {'monk': 1, 'fighter': 3})
        self.assertEqual(profile['usesPerDay'], 1)

    def test_non_monk_uses_follow_the_four_levels_rule(self):
        self.assertEqual(stunning_fist_profile(CORE, {'fighter': 3})['usesPerDay'], 0)
        self.assertEqual(stunning_fist_profile(CORE, {'fighter': 4})['usesPerDay'], 1)
        self.assertEqual(stunning_fist_profile(CORE, {'fighter': 12})['usesPerDay'], 3)

    def test_dc_follows_half_character_level_plus_wisdom(self):
        profile = stunning_fist_profile(CORE, {'monk': 10}, ability_mod={'wis': 3})
        self.assertEqual(profile['saveDc'], 10 + 5 + 3)
        self.assertEqual(profile['saveDcFormula'], 'DC 10 + 1/2 your character level + your Wis modifier')

    def test_dc_is_not_computed_without_wisdom(self):
        profile = stunning_fist_profile(CORE, {'monk': 10})
        self.assertNotIn('saveDc', profile)

    def test_prose_gates_carry_through(self):
        profile = stunning_fist_profile(CORE, {'monk': 2})
        self.assertEqual(profile['declaration'], 'before the attack roll')
        self.assertTrue(profile['requiresUnarmedDamage'])
        self.assertIn('immune-to-critical-hits', profile['cannotStun'])

    def test_none_without_levels(self):
        self.assertIsNone(stunning_fist_profile(CORE, {}))

    def test_missing_corpus_row_fails_closed(self):
        core = deepcopy(load_core())
        core['effects']['featEffectsByFeatId']['stunning-fist'] = []
        with self.assertRaises(ValueError):
            stunning_fist_profile(core, {'monk': 4})


class TemporaryHpWiringTest(unittest.TestCase):
    def test_current_temporary_hp_sums_active_pools(self):
        instances = apply_spell([], CATALOG, 'false-life', 5, 0, die)
        total = current_temporary_hp(instances, 0)
        # 1d10 + up to 5 caster levels; the die helper returns the maximum.
        self.assertGreaterEqual(total, 6)
        self.assertLessEqual(total, 15)
        # After absorbing 3 damage, three fewer points remain.
        effect_id = next(iter(instances[0]['temporaryHp']))
        consumed_instance, _ = consume_temporary_hp(instances[0], CATALOG['false-life'],
                                                    effect_id, 3)
        self.assertEqual(current_temporary_hp([consumed_instance], 0), total - 3)

    def test_expired_pools_do_not_count(self):
        instances = apply_spell([], CATALOG, 'virtue', 1, 0, die)
        self.assertGreater(current_temporary_hp(instances, 0), 0)
        # Virtue lasts 1 minute: 10 rounds.
        self.assertEqual(current_temporary_hp(instances, 11), 0)


if __name__ == '__main__':
    unittest.main()
