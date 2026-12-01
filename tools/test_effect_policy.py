import unittest

from tools.effect_policy import application_mode
from tools.sheet_effects import modifier_total


class EffectPolicyTest(unittest.TestCase):
    def test_non_sheet_and_other_target_effects_are_manual(self):
        self.assertEqual(application_mode({'operation': 'immunity', 'amount': 2}), 'adjudicate')
        effect = dict(operation='modifier', target='opponent', statId='ac', amount=2,
                      stacking='sum', applicationMode='adjudicate')
        self.assertEqual(application_mode(effect), 'adjudicate')
        self.assertEqual(modifier_total('ac', [(effect, {})]), 0)
        self.assertEqual(application_mode(dict(effect, target='recipient')), 'recipient-sheet')

    def test_item_enhancement_is_a_recipient_sheet_number(self):
        grant = dict(operation='equipment-enhancement', equipmentKinds=['weapon'], amount=1)
        self.assertEqual(application_mode(grant), 'recipient-sheet')
        self.assertEqual(application_mode(dict(grant, amount={'base': 1, 'every': 4, 'max': 5})),
                         'recipient-sheet')

    def test_spell_defense_ratings_are_recipient_sheet_numbers(self):
        for effect in (dict(operation='energy-resistance', energyTypes=['fire'], amount=10),
                       dict(operation='spell-resistance', amount=12),
                       dict(operation='damage-reduction', amount=10, bypassAnyOf=[['magic']]),
                       dict(operation='equipment-threat-range', equipmentKinds=['weapon'])):
            self.assertEqual(application_mode(effect), 'recipient-sheet')
