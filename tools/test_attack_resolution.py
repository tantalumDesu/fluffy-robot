import unittest

from tools.attack_resolution import confirm_critical, resolve_attack_roll
from tools.spellcasting import resolve_spell_resistance


class ResolutionTest(unittest.TestCase):
    def test_confirm_critical_threats_and_confirmation(self):
        pending = confirm_critical(19, 8, 20, 19)
        self.assertEqual(pending, dict(threatens=True, confirmed=None, confirmationTotal=None, targetAc=20))
        confirmed = confirm_critical(19, 8, 20, 19, confirmation_roll=12)
        self.assertEqual(confirmed, dict(threatens=True, confirmed=True, confirmationTotal=20, targetAc=20))
        failed = confirm_critical(19, 8, 20, 19, confirmation_roll=2)
        self.assertFalse(failed['confirmed'])
        self.assertFalse(confirm_critical(19, 8, 29, 19)['threatens'])
        self.assertFalse(confirm_critical(18, 8, 20, 19)['threatens'])
        self.assertFalse(confirm_critical(1, 30, 10, 1)['threatens'])
        self.assertTrue(confirm_critical(20, 0, 50, 20, confirmation_roll=20)['confirmed'])
        self.assertFalse(confirm_critical(20, 40, 10, 20, confirmation_roll=1)['confirmed'])
        self.assertTrue(confirm_critical(20, 8, 20, 20, confirmation_roll=10, confirmation_bonus=10)['confirmed'])
        with self.assertRaises(ValueError):
            confirm_critical(18, 8, 20, 19, confirmation_roll=20)
        for roll in (0, 21, '20', True):
            with self.assertRaises(ValueError):
                confirm_critical(roll, 1, 10, 19)
        with self.assertRaises(ValueError):
            confirm_critical(20, 1, 10, 19, confirmation_roll=0)

    def test_natural_attack_rolls_override_total(self):
        self.assertFalse(resolve_attack_roll(1, 100, 1)['hit'])
        self.assertTrue(resolve_attack_roll(20, -100, 100)['hit'])
        self.assertTrue(resolve_attack_roll(10, 5, 15)['hit'])
        self.assertFalse(resolve_attack_roll(9, 5, 15)['hit'])

    def test_resolve_spell_resistance_check(self):
        cleared = resolve_spell_resistance(6, 2, 17, 9)
        self.assertEqual(cleared, dict(roll=9, total=17, targetSr=17, overcomes=True, margin=0))
        beaten = resolve_spell_resistance(6, 2, 17, 10)
        self.assertEqual((beaten['overcomes'], beaten['margin']), (True, 1))
        failed = resolve_spell_resistance(6, 2, 17, 8)
        self.assertEqual((failed['overcomes'], failed['margin']), (False, -1))
        with self.assertRaises(ValueError):
            resolve_spell_resistance(0, 2, 17, 9)
        with self.assertRaises(ValueError):
            resolve_spell_resistance(6, 2, 17, 21)
