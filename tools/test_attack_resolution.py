import unittest

from tools.attack_resolution import confirm_critical
from tools.spellcasting import resolve_spell_resistance


class ResolutionTest(unittest.TestCase):
    def test_confirm_critical_threats_and_confirmation(self):
        # Longsword 19-20/x2, +8 attack vs AC 20.
        hit = confirm_critical(20, 8, 20, 19)
        self.assertEqual(hit, dict(threatens=True, confirmed=True, confirmationTotal=28, targetAc=20))
        threat_miss = confirm_critical(19, 8, 29, 19)
        self.assertEqual((threat_miss['threatens'], threat_miss['confirmed']), (True, False))
        self.assertEqual(confirm_critical(18, 8, 20, 19)['threatens'], False)
        # A natural 1 never threatens, whatever the expanded range claims.
        self.assertEqual(confirm_critical(1, 30, 10, 1)['threatens'], False)
        with self.assertRaisesRegex(ValueError, 'd20'):
            confirm_critical(21, 1, 10, 19)
        with self.assertRaisesRegex(ValueError, 'integer'):
            confirm_critical('20', 8, 20, 19)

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
