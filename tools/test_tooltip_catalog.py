import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH, draft_policies
from unittest.mock import patch
from tools.tooltip_catalog import pointer, tooltip
from tools.game_time import encounter_clock, new_encounter, start_next_turn


class TooltipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_catalogue_links_resolve(self):
        core = self.core
        for entry in core['ruleTooltips']['byId'].values():
            for field in ('corePath', 'textPath', 'sourcePath'):
                if field in entry:
                    self.assertIsNotNone(pointer(core, entry[field]))

    def test_all_canon_files_and_mechanics_have_entries(self):
        core = self.core
        entries = core['ruleTooltips']['byId']
        for file in core['sources']:
            self.assertIn(f'canon/{file}', entries)
        for record in core['mechanics']['rules']:
            result = tooltip(core, 'mechanics.rules/' + record['id'])
            self.assertEqual(result['title'], record['name'])
            self.assertEqual(result.get('text'), record.get('summary') or None)
            self.assertEqual(result.get('source'), record.get('source'))
        self.assertIn('progression.classes/barbarian/abilities/fast-movement', entries)

    def test_bestiary_attack_tooltip_reads_the_creature_sheet_projection(self):
        from tools.monster_manual import monster_sheet

        sheet = monster_sheet(self.core, 'lantern-archon')
        result = tooltip(self.core, 'bestiary-attacks', sheet)
        self.assertEqual(result['title'], 'Creature attack options')
        self.assertEqual([row['value'] for row in result['rows']],
                         [sheet['attackProfiles']['attack'],
                          sheet['attackProfiles']['fullAttack']])
        self.assertEqual(result['rows'][0]['value'][0]['attacks'][0]['mode'], 'ranged')
        dragon_sheet = monster_sheet(self.core, 'red-dragon-wyrm')
        dragon_result = tooltip(self.core, 'bestiary-attacks', dragon_sheet)
        self.assertEqual(dragon_result['rows'][-1]['value'], dragon_sheet['dragonAttacks'])

    def test_encounter_tooltip_reads_the_actual_clock_projection(self):
        core = self.core
        state, _ = start_next_turn(new_encounter(['actor']))
        clock = encounter_clock(state)
        result = tooltip(core, 'encounter-clock', clock)
        self.assertEqual([row['value'] for row in result['rows']],
                         [clock[key] for key in ('round', 'initiativeIndex', 'phase', 'gameSeconds')])

    def test_cleric_deity_prompt_renders_as_a_projection(self):
        from tools.domain_selection import cleric_deity_prompt
        from tools.level_choices import record_level_choices
        scores = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
        feats = [{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}]
        cleric = record_level_choices(self.core, dict(classChoices=[], xp=0, abilityScores=dict(scores),
                                                      maxHp=0), 'human', class_id='cleric', xp_award=0,
                                      choices=dict(hitDieRoll=8, abilityIncreases={},
                                                   skillRanks={'concentration': 4}, featChoices=feats,
                                                   domains=['good', 'healing']),
                                      current_alignment=dict(alignmentId='NG', deityKnown=True))
        prompt = cleric_deity_prompt(self.core, cleric)
        result = tooltip(self.core, 'cleric-deity', prompt)
        self.assertEqual(result['title'], 'Name this cleric\'s deity (DM fiat)')
        self.assertEqual([row['value'] for row in result['rows']],
                         [prompt['status'], prompt['clericAlignmentName'], prompt['domainNames'],
                          prompt['deity']['alignmentCandidates'], prompt['deity']['requiredDomainIds'],
                          prompt['deity']['neutralClericRequiresNeutralDeity'], prompt['prompt']])

    def test_draft_policy_is_parsed_from_canon_rows(self):
        rows = [[(20, ('2', 'no', 'no', 'no'))], [(24, ('no', '2', 'no', 'work'))]]
        with patch('tools.organize_core.table', side_effect=rows):
            policy = draft_policies('PULLED VEHICLES.txt', {'tricksById': {'work': {}}})
        self.assertEqual(policy['combinedLoad']['pullLbLostPerCarriedLb'], 2)
        self.assertFalse(policy['combinedLoad']['allowsOrdinaryRiding'])
        self.assertFalse(policy['driverAssignment']['optional'])
        self.assertEqual(policy['driverAssignment']['maxVehiclesPerDriver'], 2)

    def test_dynamic_rows_preserve_false_and_zero_but_omit_unknown(self):
        core = self.core
        result = tooltip(core, 'animal-companion', dict(enabled=False, effectiveDruidLevel=0))
        self.assertEqual([row['value'] for row in result['rows']], [False, 0])
