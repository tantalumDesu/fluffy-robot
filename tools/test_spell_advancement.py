import json
import unittest

from tools.test_level_drain_lifecycle import fail_drain

from tools.drain_history import apply_permanent_level_loss, projected_level_grants, restore_character_drain
from tools.level_choices import record_level_choices
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.spellcasting import new_slots, plan_cast, reconcile_slot_budget, spend_slot


class SpellAdvancementTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_prestige_gains_swap_and_loss_restore(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, cha=16, int=12))

        def level_choices(learn, ranks={}, feats=(), **spell):
            character_level = len(actor['classChoices']) + 1
            return dict(hitDieRoll=6,
                        abilityIncreases={'cha': 1} if character_level in (4, 8) else {},
                        skillRanks=ranks, featChoices=list(feats),
                        spellChoicesByClassId={'bard': dict(learn=learn, **spell)} if learn or spell else {},
                        **({'bonusLanguages': ['Draconic']} if character_level == 1 else {}))

        # Ranks and feats accumulate toward the loremaster entry gates (the
        # rank cap grows with level, so ranks spread across levels).
        plan = [
            (['detect-magic', 'read-magic', 'light', 'lullaby'],
             {'knowledge:arcana': 4}, [{'featId': 'skill-focus', 'choices': {'skillId': 'knowledge:arcana'}, 'dmConfirmation': True}]),
            (['daze', 'identify', 'charm-person'], {'knowledge:arcana': 1}, ()),
            (['prestidigitation', 'silent-image'], {'knowledge:arcana': 1}, [{'featId': 'extend-spell'}]),
            (['detect-thoughts', 'tongues'], {'knowledge:arcana': 1}, ()),
            (['locate-object', 'comprehend-languages'], {'knowledge:arcana': 1, 'knowledge:local': 4}, ()),
            ([], {'knowledge:arcana': 1, 'knowledge:local': 3}, [{'featId': 'enlarge-spell'}]),
            (['invisibility', 'scrying', 'cure-serious-wounds'], {'knowledge:arcana': 1, 'knowledge:local': 3}, ()),
            (['confusion'], {'knowledge:local': 1}, ()),
            ([], {}, [{'featId': 'empower-spell'}]),
            (['good-hope', 'break-enchantment', 'freedom-of-movement'], {}, ()),
        ]
        awards = (0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 10000)
        for award, (learn, ranks, feats) in zip(awards, plan):
            actor = record_level_choices(core, actor, 'elf', class_id='bard', xp_award=award,
                                         choices=level_choices(learn, ranks, feats))
        # Admission prerequisites are table-owned and now met; this fixture
        # exercises the advancement row (the bard swap is due at track 11).
        eleventh = dict(level_choices(['cure-critical-wounds'],
                                      swap={'remove': 'light', 'learn': 'flare'}),
                        castingTargets=['bard'], hitDieRoll=4, featChoices=[])
        with self.assertRaisesRegex(ValueError, 'prestige casting target'):
            record_level_choices(core, actor, 'elf', class_id='loremaster', xp_award=11000,
                                 choices=dict(eleventh, castingTargets=[]))
        advanced = record_level_choices(core, actor, 'elf', class_id='loremaster', xp_award=11000, choices=eleventh)
        active = projected_level_grants(core, advanced)
        self.assertEqual(active['spellcastingLevels'], {'bard': 11})
        self.assertEqual(advanced['levelGrantsByLevel']['11']['prestigeAdmissionResult']['status'], 'eligible')
        self.assertIn('flare', active['knownSpellIdsByClassId']['bard'])
        self.assertNotIn('light', active['knownSpellIdsByClassId']['bard'])
        lost = fail_drain(core, advanced, 'lost')
        lowered = projected_level_grants(core, lost)
        self.assertEqual(lowered['spellcastingLevels'], {'bard': 10})
        self.assertIn('light', lowered['knownSpellIdsByClassId']['bard'])
        self.assertNotIn('cure-critical-wounds', lowered['knownSpellIdsByClassId']['bard'])
        restored = restore_character_drain(core, lost, 'restoration', 86401, 7)
        self.assertEqual(projected_level_grants(core, restored)['knownSpellIdsByClassId'], active['knownSpellIdsByClassId'])

    def test_slot_budget_change_does_not_refund_spent_slot(self):
        core = self.core
        plan = plan_cast(core, 'sorcerer', 'magic-missile', 16)
        state = new_slots('sorcerer', {('regular', 1): 2})
        state = spend_slot(state, 'regular:1:1', plan, known_spell_ids=['magic-missile'], game_seconds=50)
        lowered = reconcile_slot_budget(state, {('regular', 1): 1})
        self.assertTrue(lowered['slots']['regular:1:1']['outsideBudget'])
        restored = reconcile_slot_budget(lowered, {('regular', 1): 2})
        self.assertNotIn('outsideBudget', restored['slots']['regular:1:1'])
        self.assertEqual(restored['slots']['regular:1:1']['spentAtSeconds'], 50)

    def test_magewright_mastery_gains_extra_cantrip_on_new_tier(self):
        core = self.core
        actor = dict(classChoices=[], xp=0, abilityScores=dict(con=12, int=14))
        def choices(learn, feats=(), intelligence=0):
            return dict(hitDieRoll=4, abilityIncreases={'int': 1} if intelligence else {}, skillRanks={},
                        featChoices=list(feats), spellChoicesByClassId={'magewright': dict(learn=learn)},
                        **({'bonusLanguages': ['Draconic', 'Gnoll']} if len(actor['classChoices']) == 0 else {}))
        actor = record_level_choices(core, actor, 'elf', class_id='magewright', choices=choices(
            ['alarm', 'identify'], [{'featId': 'toughness'}]))
        actor = record_level_choices(core, actor, 'elf', class_id='magewright', xp_award=1000, choices=choices([]))
        actor = record_level_choices(core, actor, 'elf', class_id='magewright', xp_award=2000,
                                     choices=choices([], [{'featId': 'iron-will'}]))
        advanced = record_level_choices(core, actor, 'elf', class_id='magewright', xp_award=3000,
                                        choices=choices(['arcane-lock', 'augury', 'detect-magic'], intelligence=1))
        self.assertEqual(projected_level_grants(core, advanced)['knownSpellIdsByClassId']['magewright'],
                         ['alarm', 'arcane-lock', 'augury', 'detect-magic', 'identify'])
