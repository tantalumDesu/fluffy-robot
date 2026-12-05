import json
import unittest

from tools.actor_state import apply_cast, new_state, project_sheet, set_conditions, sweep_expired
from tools.core_cache import load_core
from tools.organize_core import PATH

HISTORY = dict(characterLevel=6, classBaseCombat=dict(bab=6, fort=5, ref=2, will=0))
SCORES = dict(str=14, dex=16, con=12, int=10, wis=10, cha=10)
BLADE = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True, hand='primary')


class ActorStateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def project(self, state, now=None, **options):
        return project_sheet(self.core, HISTORY, 'human', SCORES, state, now=now, **options)

    def test_state_feeds_effects_and_conditions_into_one_sheet(self):
        clock = {'gameSeconds': 0}
        state = apply_cast(new_state(), self.core, 'bulls-strength', 8, clock, lambda sides: sides)
        state = set_conditions(state, self.core, ['fatigued'])
        sheet, swept, expired = self.project(state, now=clock)
        self.assertEqual(sheet['abilityScores']['str'], 14 + 4 - 2)
        self.assertEqual(sheet['conditionFlags'], ['no-charge', 'no-run'])
        self.assertEqual((swept['spellInstances'], expired), (state['spellInstances'], []))

    def test_targeted_item_spell_and_expiry_sweep(self):
        clock = {'gameSeconds': 0}
        state = apply_cast(new_state(), self.core, 'magic-weapon', 8, clock, lambda sides: sides,
                           item_instance_id='blade')
        sheet, _, _ = self.project(state, now=clock, equipment=[BLADE])
        self.assertEqual(sheet['attacks'][0]['weaponDamageModifier'], 1)
        # Past 8 minutes (1 min/level at CL 8) both the grant and its magic tag drop.
        sheet, swept, expired = self.project(state, now={'gameSeconds': 8 * 60 + 1}, equipment=[BLADE])
        self.assertEqual(expired, ['magic-weapon'])
        self.assertEqual(swept['spellInstances'], [])
        self.assertEqual(sheet['attacks'][0]['weaponDamageModifier'], 0)
        self.assertNotIn('magic', sheet['attacks'][0]['damageBypassTags'])

    def test_round_mode_instances_expire_on_encounter_rounds(self):
        state = apply_cast(new_state(), self.core, 'mage-armor', 3, 0, lambda sides: sides)
        sheet, _, expired = self.project(state, now=0)
        self.assertEqual((sheet['ac']['normal']['total'], expired),
                         (self.project(new_state(), now=0)[0]['ac']['normal']['total'] + 4, []))
        _, _, expired = self.project(state, now=3600)
        self.assertEqual(expired, ['mage-armor'])

    def test_fail_closed_boundaries(self):
        with self.assertRaisesRegex(ValueError, 'Supply now'):
            self.project(apply_cast(new_state(), self.core, 'bless', 1, 0, lambda sides: sides))
        with self.assertRaisesRegex(ValueError, 'Unknown conditions'):
            set_conditions(new_state(), self.core, ['not-a-condition'])
        with self.assertRaisesRegex(ValueError, 'time mode'):
            self.project(apply_cast(new_state(), self.core, 'mage-armor', 3, 0, lambda sides: sides),
                         now={'gameSeconds': 0})
        with self.assertRaisesRegex(ValueError, 'live in the actor state'):
            self.project(new_state(), condition_ids=['fatigued'])
        with self.assertRaisesRegex(ValueError, 'live in the actor state'):
            self.project(new_state(), now={'gameSeconds': 0}, inputs=sheet_inputs_override())
        state = apply_cast(new_state(), self.core, 'mage-armor', 3, 0, lambda sides: sides)
        with self.assertRaisesRegex(ValueError, 'which casting to keep'):
            apply_cast(state, self.core, 'mage-armor', 3, 0, lambda sides: sides)
        # Sweeping an empty state without a clock is fine.
        self.assertEqual(sweep_expired(new_state()), (new_state(), []))


def sheet_inputs_override():
    from tools.derived_stats import sheet_inputs
    return sheet_inputs(active_effects=())
