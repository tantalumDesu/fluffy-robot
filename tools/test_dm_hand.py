"""The DM's hand: post-creation trait and flaw grants and alignment rulings."""
import unittest

from tools.core_cache import load_core
from tools.dm_hand import (atone, character_bonus_feats, grant_flaw, grant_trait,
                           set_alignment)
from tools.level_history import replay_level_history

CORE = load_core()


def leveled_character(*, level=3, class_id='fighter'):
    return dict(classChoices=[class_id] * level, alignment='LG')


class TraitGrantTest(unittest.TestCase):
    def test_the_dm_grants_a_trait_past_creation(self):
        character, ruling = grant_trait(CORE, leveled_character(), 'hardy',
                                        at_character_level=3, reason='she died and returned')
        self.assertEqual(character['traitsAndFlaws']['traits'][0]['id'], 'hardy')
        self.assertEqual(character['traitsAndFlaws']['traits'][0]['characterLevel'], 3)
        self.assertIn('died and returned', ruling['text'])
        self.assertEqual(ruling['context']['kind'], 'trait-granted')

    def test_the_five_level_cadence_measures_from_the_last_grant(self):
        character, _ = grant_trait(CORE, leveled_character(), 'hardy',
                                   at_character_level=3, reason='a traumatic return')
        with self.assertRaisesRegex(ValueError, 'once every five levels'):
            grant_trait(CORE, character, 'focused', at_character_level=6,
                        reason='too soon — three levels after the last')
        character, _ = grant_trait(CORE, character, 'focused', at_character_level=8,
                                   reason='five levels have passed')
        self.assertEqual([pick['id'] for pick in character['traitsAndFlaws']['traits']],
                         ['hardy', 'focused'])

    def test_the_cap_and_repeats_still_hold(self):
        character, _ = grant_trait(CORE, leveled_character(), 'hardy',
                                   at_character_level=3, reason='first')
        with self.assertRaisesRegex(ValueError, 'already carries'):
            grant_trait(CORE, character, 'hardy', at_character_level=8, reason='again')
        second, _ = grant_trait(CORE, character, 'focused', at_character_level=8, reason='second')
        with self.assertRaisesRegex(ValueError, 'at most 2 traits'):
            grant_trait(CORE, second, 'aggressive', at_character_level=13, reason='third')

    def test_the_special_line_gates_run_at_grant_time(self):
        with self.assertRaisesRegex(ValueError, 'nightsighted-requires-darkvision'):
            grant_trait(CORE, leveled_character(), 'nightsighted', at_character_level=5,
                        reason='a dark gift', has_darkvision=False)
        granted, _ = grant_trait(CORE, leveled_character(), 'nightsighted',
                                 at_character_level=5, reason='a dark gift',
                                 has_darkvision=True)
        self.assertEqual(granted['traitsAndFlaws']['traits'][0]['id'], 'nightsighted')

    def test_creation_only_repeatability_stays_at_creation(self):
        with self.assertRaisesRegex(ValueError, 'already carries'):
            grant_trait(CORE, dict(classChoices=['fighter'] * 6,
                                   traitsAndFlaws={'traits': [dict(id='inattentive', characterLevel=1)]}),
                           'inattentive', at_character_level=6, reason='distracted again')

    def test_the_reason_and_the_character_record_are_mandatory(self):
        with self.assertRaises(ValueError):
            grant_trait(CORE, leveled_character(), 'hardy', at_character_level=3, reason='  ')
        with self.assertRaisesRegex(ValueError, 'recorded class levels'):
            grant_trait(CORE, dict(), 'hardy', at_character_level=1, reason='too early')


class FlawGrantTest(unittest.TestCase):
    def test_the_dm_allows_a_flaw_and_the_bonus_feat_entitlement_accrues(self):
        character, ruling = grant_flaw(CORE, leveled_character(), 'meager-fortitude',
                                       at_character_level=4, reason='the curse of the swamp')
        self.assertEqual(character['traitsAndFlaws']['flaws'][0]['id'], 'meager-fortitude')
        self.assertEqual(ruling['context']['bonusFeats'], 1)
        self.assertIn('bonus-feat entitlement now 1', ruling['text'])
        second, _ = grant_flaw(CORE, character, 'shaky', at_character_level=9,
                               reason='the wound never healed')
        self.assertEqual(character_bonus_feats(second), 2)
        self.assertEqual(second['traitsAndFlaws']['flaws'][0]['characterLevel'], 4)

    def test_the_cap_repeats_and_gates_hold(self):
        character, _ = grant_flaw(CORE, leveled_character(), 'meager-fortitude',
                                  at_character_level=4, reason='first')
        with self.assertRaisesRegex(ValueError, 'already carries'):
            grant_flaw(CORE, character, 'meager-fortitude', at_character_level=9, reason='again')
        two, _ = grant_flaw(CORE, character, 'shaky', at_character_level=9, reason='second')
        with self.assertRaisesRegex(ValueError, 'at most 2 flaws'):
            grant_flaw(CORE, two, 'vulnerable', at_character_level=14, reason='third')
        with self.assertRaisesRegex(ValueError, 'frail-requires-constitution-4'):
            grant_flaw(CORE, character, 'frail', at_character_level=9, reason='weak frame',
                       ability_scores={'str': 10, 'dex': 10, 'con': 3, 'int': 10,
                                       'wis': 10, 'cha': 10})

    def test_the_reason_is_mandatory(self):
        with self.assertRaises(ValueError):
            grant_flaw(CORE, leveled_character(), 'shaky', at_character_level=4, reason='')


class AlignmentHandTest(unittest.TestCase):
    def test_the_dm_sets_alignment_and_the_ruling_carries_the_falls(self):
        character, ruling = set_alignment(CORE, dict(alignment='LG', classChoices=['paladin'] * 3),
                                          'CE', reason='she broke her oath at the altar')
        self.assertEqual(character['alignment'], 'CE')
        self.assertIn('paladin', character['fallenClassIds'])
        self.assertEqual(ruling['context']['fallenClassIds'], ['paladin'])
        self.assertIn('broke her oath', ruling['text'])

    def test_atonement_clears_the_lock_once_the_alignment_supports_it(self):
        fallen, _ = set_alignment(CORE, dict(alignment='LG', classChoices=['paladin'] * 3),
                                  'CE', reason='the oath is broken')
        reformed, _ = set_alignment(CORE, fallen, 'LG', reason='genuine remorse and a quest')
        with self.assertRaisesRegex(ValueError, 'no atonement outstanding'):
            atone(CORE, dict(classChoices=['fighter'], fallenClassIds=[]), 'fighter',
                  reason='nothing to atone')
        restored, ruling = atone(CORE, reformed, 'paladin', reason='the quest is done')
        self.assertEqual(restored['fallenClassIds'], [])
        self.assertEqual(ruling['context']['kind'], 'atonement-committed')

    def test_the_reason_is_mandatory_everywhere(self):
        with self.assertRaises(ValueError):
            set_alignment(CORE, dict(alignment='LG', classChoices=['fighter']), 'CN', reason='')
        with self.assertRaises(ValueError):
            atone(CORE, dict(classChoices=['paladin'], fallenClassIds=['paladin'],
                             alignment='LG'), 'paladin', reason='')


if __name__ == '__main__':
    unittest.main()
