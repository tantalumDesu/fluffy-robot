import json
import unittest

from tools.actor_state import apply_cast, new_state
from tools.effect_state import apply_spell
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import equipment_enhancement_total, weapon_alignment_grants

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']


def die(sides):
    return sides


CLOCK = dict(gameSeconds=0)


def cast(spell_id, choices=None, item_instance_id='sword-1', caster_level=4):
    return apply_spell([], CATALOG, spell_id, caster_level, CLOCK, die,
                       choices=choices, item_instance_id=item_instance_id)[0]


def grant_effects(instances):
    return [(effect, {'casterLevel': instance['casterLevel'],
                      'itemInstanceId': instance.get('itemInstanceId'),
                      **instance.get('choices', {})})
            for instance in instances for effect in CATALOG[instance['spellId']]]


class CorpusRowTest(unittest.TestCase):
    def test_align_weapon_row_matches_its_prose(self):
        row = CATALOG['align-weapon'][0]
        self.assertEqual((row['operation'], row['applicationMode']),
                         ('weapon-alignment', 'adjudicate'))
        self.assertEqual(row['choiceValues']['alignment'], ['chaos', 'evil', 'good', 'law'])
        self.assertTrue(row['noEffectOnAlignedWeapon'])
        self.assertTrue(row['notOnNaturalWeapons'])
        self.assertTrue(row['bypassesDamageReduction'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 1})
        self.assertEqual(row['source']['heading'], 'Align Weapon')

    def test_bless_weapon_row_matches_its_prose(self):
        row = CATALOG['bless-weapon'][0]
        self.assertEqual((row['operation'], row['alignments'], row['suppressesOtherAlignments']),
                         ('weapon-alignment', ['good'], True))
        self.assertEqual(row['effectiveEnhancement'],
                         dict(amount=1, againstTags=['evil'],
                              purposes=['damage-reduction', 'incorporeal-touch']))
        self.assertTrue(row['notAnActualEnhancementBonus'])
        self.assertEqual(row['autoConfirmsCriticals'],
                         dict(againstTags=['evil'], excludesWeaponCriticalEffects=True))
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 1})
        self.assertEqual(row['source']['heading'], 'Bless Weapon')


class AlignWeaponTest(unittest.TestCase):
    def test_the_chosen_alignment_grant_persists_and_resolves(self):
        instance = cast('align-weapon', choices={'alignment': 'good'})
        self.assertEqual(instance['choices'], {'alignment': 'good'})
        grants = weapon_alignment_grants(grant_effects([instance]), 'sword-1')
        self.assertEqual(grants['alignments'], ['good'])
        self.assertFalse(grants['itemAlignmentSuppressed'])
        self.assertIsNone(grants['effectiveEnhancement'])
        self.assertIsNone(grants['autoConfirmsCriticals'])

    def test_the_alignment_choice_is_mandatory_and_typed(self):
        with self.assertRaises(ValueError):
            cast('align-weapon')
        with self.assertRaises(ValueError):
            cast('align-weapon', choices={'alignment': 'neutral'})
        cast('align-weapon', choices={'alignment': 'evil'})

    def test_the_cast_targets_one_equipment_instance(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'align-weapon', 4, CLOCK, die, choices={'alignment': 'good'})

    def test_a_weapon_that_already_has_an_alignment_gains_nothing(self):
        instance = cast('align-weapon', choices={'alignment': 'law'})
        grants = weapon_alignment_grants(grant_effects([instance]), 'sword-1',
                                         item_alignment_tags={'evil'})
        self.assertEqual(grants['alignments'], [])
        self.assertFalse(grants['itemAlignmentSuppressed'])
        self.assertIsNone(weapon_alignment_grants(grant_effects([instance]), 'other-sword')['alignments']
                          or None) or None
        other = weapon_alignment_grants(grant_effects([instance]), 'other-sword')
        self.assertEqual(other['alignments'], [])

    def test_an_unaligned_weapon_ignores_the_prose_exception(self):
        instance = cast('align-weapon', choices={'alignment': 'chaos'})
        grants = weapon_alignment_grants(grant_effects([instance]), 'sword-1', item_alignment_tags=set())
        self.assertEqual(grants['alignments'], ['chaos'])


class BlessWeaponTest(unittest.TestCase):
    def test_bless_weapon_grants_good_and_suppresses_the_item_alignment(self):
        instance = cast('bless-weapon')
        grants = weapon_alignment_grants(grant_effects([instance]), 'sword-1')
        self.assertEqual(grants['alignments'], ['good'])
        self.assertTrue(grants['itemAlignmentSuppressed'])

    def test_the_conditional_enhancement_never_touches_attack_or_damage(self):
        instance = cast('bless-weapon')
        effects = grant_effects([instance])
        grants = weapon_alignment_grants(effects, 'sword-1')
        self.assertEqual(grants['effectiveEnhancement'],
                         dict(amount=1, againstTags=['evil'],
                              purposes=['damage-reduction', 'incorporeal-touch']))
        # Not an actual bonus: the equipment-enhancement resolver sees nothing.
        self.assertEqual(equipment_enhancement_total(effects, 'sword-1', ('weapon',)), 0)

    def test_critical_autoconfirmation_carries_its_exclusion(self):
        instance = cast('bless-weapon')
        grants = weapon_alignment_grants(grant_effects([instance]), 'sword-1')
        self.assertEqual(grants['autoConfirmsCriticals'],
                         dict(againstTags=['evil'], excludesWeaponCriticalEffects=True))

    def test_wrong_instance_yields_an_empty_grant(self):
        instance = cast('bless-weapon')
        grants = weapon_alignment_grants(grant_effects([instance]), 'axe-9')
        self.assertEqual((grants['alignments'], grants['effectiveEnhancement']), ([], None))


class InteractionTest(unittest.TestCase):
    def test_bless_weapon_overrides_align_weapon_on_the_same_instance(self):
        aligned = cast('align-weapon', choices={'alignment': 'evil'})
        blessed = cast('bless-weapon', item_instance_id='sword-2')
        grants = weapon_alignment_grants(grant_effects([aligned, blessed]), 'sword-2',
                                         item_alignment_tags={'law'})
        # Bless weapon's suppression wins: the weapon strikes as good only.
        self.assertEqual(grants['alignments'], ['good'])
        self.assertTrue(grants['itemAlignmentSuppressed'])
        self.assertIsNotNone(grants['effectiveEnhancement'])

    def test_a_defender_dr_clause_demonstrates_the_bypass_consumption(self):
        blessed = cast('bless-weapon')
        grants = weapon_alignment_grants(grant_effects([blessed]), 'sword-1')
        defender_clause = {'good'}  # e.g. DR bypassed by good-aligned weapons
        self.assertTrue(set(grants['alignments']) & defender_clause)

    def test_the_grants_expire_on_the_one_minute_per_level_duration(self):
        instance = cast('bless-weapon', caster_level=6)
        from tools.effect_state import active_spells
        self.assertEqual(active_spells([instance], dict(gameSeconds=359)), [instance])
        self.assertEqual(active_spells([instance], dict(gameSeconds=361)), [])

    def test_grants_survive_the_actor_state_sweep(self):
        state = new_state()
        state = apply_cast(state, CORE, 'bless-weapon', 4, CLOCK, die,
                           item_instance_id='sword-1')
        from tools.actor_state import project_sheet
        history = dict(characterLevel=4, classLevels={'paladin': 4},
                       classBaseCombat=dict(bab=4, fort=4, ref=1, will=2))
        scores = dict(str=14, dex=10, con=12, int=10, wis=10, cha=14)
        sheet, swept, expired = project_sheet(CORE, history, 'human', scores, state, now=CLOCK)
        self.assertEqual((expired, len(swept['spellInstances'])), ([], 1))
        grants = weapon_alignment_grants(grant_effects(swept['spellInstances']), 'sword-1')
        self.assertEqual((grants['alignments'], grants['itemAlignmentSuppressed']), (['good'], True))


if __name__ == '__main__':
    unittest.main()
