import copy
import json
import unittest

from tools.animal_training import (command_animal, plan_training, training_choices,
                                   training_status, work_command)
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.mounted import acquisition_training


class AnimalTrainingTest(unittest.TestCase):
    def setUp(self):
        core = load_core()
        self.rules = core['skills']['animalTraining']
        self.pony = core['companions']['creaturesById']['pony']
        self.assertEqual(acquisition_training(core, self.pony, purchase_item_id='gear:pony')['purposeId'], 'riding')
        self.state = dict(purposeId=None, learnedTrickIds=[], bonusTrickIds=[])

    def plan(self, kind, choice_id, state=None, **kwargs):
        return plan_training(self.rules, self.pony, self.state if state is None else state,
                             kind=kind, choice_id=choice_id, **dict({'handler_ranks': 1}, **kwargs))

    def test_heavy_labor_unlocks_handling_work_after_completion(self):
        self.assertEqual(work_command(self.rules, self.state), {'action': 'full-round', 'dc': 25})
        plan = self.plan('purpose', 'heavy-labor', purpose_eligible=True)
        self.assertEqual((plan['totalHours'], plan['checkAtHours']), (42, 21))
        self.assertEqual(training_status(plan, 21), {'status': 'check-due', 'dc': 15})
        self.assertEqual(training_status(plan, 21, check_total=14), {'status': 'failed'})
        self.assertEqual(training_status(plan, 21, check_total=15), {'status': 'working'})
        self.assertEqual(training_status(plan, 42, check_total=15, interrupted=True), {'status': 'failed'})
        learned = training_status(plan, 42, check_total=15)['trainingState']
        self.assertEqual(learned['learnedTrickIds'], ['come', 'work'])
        self.assertEqual(work_command(self.rules, learned, injured=True), {'action': 'move', 'dc': 12})
        self.assertEqual(self.state['learnedTrickIds'], [])

    def test_combat_riding_upgrade_replaces_normal_tricks_not_stats(self):
        state = dict(self.state, purposeId='riding', learnedTrickIds=['come', 'heel', 'stay', 'work'],
                     bonusTrickIds=['fetch'])
        plan = self.plan('purpose', 'combat-riding', state, purpose_eligible=True)
        self.assertEqual((plan['totalHours'], plan['dc']), (63, 20))
        self.assertNotIn('work', plan['resultingState']['learnedTrickIds'])
        self.assertEqual(plan['resultingState']['bonusTrickIds'], ['fetch'])
        self.assertNotIn('combatTrained', self.pony)
        self.assertTrue(self.pony['naturalWeapons'])

    def test_constraints(self):
        with self.assertRaises(ValueError):
            self.plan('trick', 'work', handler_ranks=0)
        with self.assertRaises(ValueError):
            self.plan('trick', 'track', has_scent=False)
        self.assertEqual(self.plan('trick', 'track', has_scent=True)['dc'], 20)
        with self.assertRaises(ValueError):
            self.plan('purpose', 'riding')
        state = dict(self.state, learnedTrickIds=['attack', 'come', 'heel', 'stay', 'fetch', 'work'])
        with self.assertRaises(ValueError):
            self.plan('trick', 'attack-all', state)

    def test_choices_explain_prerequisites_without_assigning_training(self):
        original = copy.deepcopy(self.state)
        choices = training_choices(self.rules, self.pony, self.state, handler_ranks=1, has_scent=False,
                                   purpose_suitability={'riding': True, 'heavy-labor': False})
        tricks, purposes = choices['tricksById'], choices['purposesById']
        self.assertEqual(tricks['track']['reasonId'], 'requires-scent')
        self.assertEqual(purposes['hunting']['status'], 'blocked')
        self.assertEqual(purposes['heavy-labor']['status'], 'blocked')
        self.assertEqual(purposes['guarding']['status'], 'needs-review')
        self.assertEqual(purposes['riding']['status'], 'available')
        plan = self.plan('purpose', 'riding', purpose_eligible=True)
        self.assertEqual(purposes['riding']['totalHours'], plan['totalHours'])
        self.assertEqual(self.state, original)

    def test_choices_keep_known_tricks_and_report_riding_upgrade(self):
        state = dict(self.state, purposeId='riding', learnedTrickIds=['come', 'heel', 'stay'], bonusTrickIds=['fetch'])
        choices = training_choices(self.rules, self.pony, state, handler_ranks=1,
                                   purpose_suitability={'combat-riding': True})
        self.assertEqual(choices['tricksById']['fetch']['status'], 'known')
        self.assertEqual(choices['purposesById']['riding']['status'], 'known')
        self.assertEqual(choices['purposesById']['combat-riding']['totalHours'], 63)
        self.assertEqual(choices['purposesById']['fighting']['reasonId'], 'existing-purpose')
        exotic = dict(self.pony, creatureType='magical beast')
        self.assertEqual(training_choices(self.rules, exotic, state, handler_ranks=1)['tricksById']['work']['dc'], 20)

    def test_sheet_training_choices_and_source_specific_training(self):
        from tools.companion_sheet import project_creature
        core = load_core()
        link = dict(instanceId='mount', definitionId='griffon',
                    trainingContext=dict(handler_ranks=2, purpose_suitability={'combat-riding': True}))
        subject = project_creature(core, {}, link)
        self.assertEqual(subject['trainingChoices']['purposesById']['combat-riding']['reasonId'], 'friendliness')
        link['trainingContext']['friendly_confirmed'] = True
        subject = project_creature(core, {}, link)
        choice = subject['trainingChoices']['purposesById']['combat-riding']
        self.assertEqual((choice['status'], choice['dc'], choice['totalHours']), ('available', 25, 126))
        self.assertIsNone(subject['training']['purposeId'])


class CommandAnimalTest(unittest.TestCase):
    """2026-12-08 interaction sweep, area 1: the in-encounter Handle Animal
    envelope — the canon's handle-or-push tasks as one machine."""

    def setUp(self):
        core = load_core()
        self.rules = core['skills']['animalTraining']
        self.state = dict(purposeId=None, learnedTrickIds=['attack', 'come'], bonusTrickIds=[])

    def test_handling_a_known_trick_is_a_move_action_at_dc_10(self):
        plan = command_animal(self.rules, self.state, trick_id='attack', handler_ranks=4)
        self.assertEqual((plan['status'], plan['kind'], plan['action'], plan['dc']),
                         ('planned', 'handle', 'move', 10))
        receipt = command_animal(self.rules, self.state, trick_id='attack',
                                 handler_ranks=4, check_total=10)
        self.assertEqual(receipt['status'], 'performed')
        self.assertTrue(receipt['performsOnNextAction'])
        self.assertEqual(receipt['ruling']['context']['kind'], 'animal-command')

    def test_wounded_raises_either_dc_by_two(self):
        wounded = command_animal(self.rules, self.state, trick_id='attack',
                                 handler_ranks=4, wounded=True)
        self.assertEqual(wounded['dc'], 12)
        pushed = command_animal(self.rules, self.state, trick_id='down', handler_ranks=4,
                                check_total=27, capable=True, wounded=True)
        self.assertEqual(pushed['dc'], 27)

    def test_a_push_awaits_the_dm_capability_confirmation(self):
        plan = command_animal(self.rules, self.state, trick_id='down', handler_ranks=4)
        self.assertEqual((plan['status'], plan['kind'], plan['action'], plan['dc']),
                         ('needs-review', 'push', 'full-round', 25))
        with self.assertRaisesRegex(ValueError, 'not capable'):
            command_animal(self.rules, self.state, trick_id='down', handler_ranks=4,
                           check_total=30, capable=False)
        receipt = command_animal(self.rules, self.state, trick_id='down', handler_ranks=4,
                                 check_total=25, capable=True)
        self.assertEqual(receipt['status'], 'performed')
        self.assertEqual(receipt['mediation'], 'dm-confirmed-capability')

    def test_a_companion_handler_reduces_the_action_cost(self):
        free = command_animal(self.rules, self.state, trick_id='attack', handler_ranks=4,
                              animal_companion_of='druid')
        self.assertEqual(free['action'], 'free')
        moved = command_animal(self.rules, self.state, trick_id='down', handler_ranks=4,
                               animal_companion_of='ranger', check_total=26, capable=True)
        self.assertEqual((moved['action'], moved['dc']), ('move', 25))
        with self.assertRaisesRegex(ValueError, "'druid' or 'ranger'"):
            command_animal(self.rules, self.state, trick_id='attack', handler_ranks=4,
                           animal_companion_of='paladin')

    def test_the_trained_only_gate_and_the_unknown_trick_refuse(self):
        with self.assertRaisesRegex(ValueError, 'requires ranks'):
            command_animal(self.rules, self.state, trick_id='attack', handler_ranks=0)
        with self.assertRaisesRegex(ValueError, 'Unknown trick'):
            command_animal(self.rules, self.state, trick_id='juggle', handler_ranks=4)
        with self.assertRaisesRegex(ValueError, 'whole number'):
            command_animal(self.rules, self.state, trick_id='attack', handler_ranks=4,
                           check_total='natural 20')

    def test_a_failed_check_leaves_the_animal_uncommanded(self):
        receipt = command_animal(self.rules, self.state, trick_id='attack',
                                 handler_ranks=4, check_total=9)
        self.assertEqual((receipt['status'], receipt['performsOnNextAction']), ('failed', False))
        self.assertIn('failed', receipt['ruling']['text'])
