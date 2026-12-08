"""The downtime envelope: requests between adventures, mediated."""
import unittest

from tools.campaign_ledger import new_campaign_ledger
from tools.core_cache import load_core
from tools.crafting_jobs import work_on_job
from tools.downtime import (adjudicate_downtime, describe_downtime_requests,
                            propose_downtime)
from tools.item_custody import buy_items, new_inventory

CORE = load_core()

CREATOR = dict(casterLevel=10, featIds=['craft-magic-arms-and-armor'],
               availableSpellIds=['keen-edge', 'magic-weapon'])
CRAFT = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
             effect_ids=('weapon-enhancement-1', 'weapon-keen'),
             base_facts={'masterwork': True, 'steelWeapon': True},
             creator=CREATOR, creator_xp=1000000, creator_character_level=20, glow=True)
PONY = dict(abilityScores={'int': 1})


def ledger_with_party(*, purse_cp=100000000, day_id=1):
    ledger = new_campaign_ledger(day_id=day_id)
    ledger['party'].append('smith')
    ledger['inventory'] = new_inventory(balances_cp={'smith': purse_cp})
    ledger['inventory'], receipt = buy_items(CORE, ledger['inventory'], 'smith',
                                             {'weapon:longsword': 1})
    ledger['inventory']['balancesCp']['smith'] = purse_cp  # the purse the job will draw on
    return ledger, receipt['instanceIds'][0]


def clock(seconds):
    return dict(gameSeconds=seconds)


class CraftRequestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_proposal_previews_without_committing(self):
        ledger, base = ledger_with_party()
        purse = ledger['inventory']['balancesCp']['smith']
        proposal = propose_downtime(self.core, ledger, 'smith', 'craft-item',
                                    arguments=dict(CRAFT, base_instance_id=base))
        self.assertEqual(proposal['status'], 'proposed')
        self.assertEqual(proposal['plan']['status'], 'composition-eligible')
        self.assertEqual(proposal['plan']['priceQuote']['suppliesCp'], 400000)
        self.assertEqual(ledger['rulings'], [])  # proposing rules nothing
        self.assertEqual(ledger['inventory']['balancesCp']['smith'], purse)
        self.assertIsNone(ledger['inventory'].get('craftingJob'))

    def test_an_ineligible_composition_surfaces_its_blockers(self):
        ledger, base = ledger_with_party()
        lacking = dict(CRAFT, creator=dict(casterLevel=10, featIds=[],
                                           availableSpellIds=['magic-weapon']))
        proposal = propose_downtime(self.core, ledger, 'smith', 'craft-item',
                                    arguments=dict(lacking, base_instance_id=base))
        self.assertTrue(proposal['plan']['blockerIds'])  # the feat is missing
        self.assertEqual(ledger['inventory']['balancesCp']['smith'], 100000000)

    def test_the_approval_opens_the_job_spends_and_records(self):
        ledger, base = ledger_with_party()
        ledger, receipt = adjudicate_downtime(
            self.core, ledger, 'smith', 'craft-item', approved=True,
            reason='the forge is rented for the season', arguments=dict(CRAFT, base_instance_id=base),
            now=ledger['clock'])
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['job']['quote']['workDaysRequired'], 8)
        job = ledger['inventory']['craftingJob']
        self.assertEqual(job['status'], 'in-progress')
        self.assertEqual(ledger['inventory']['balancesCp']['smith'],
                         100000000 - receipt['job']['quote']['suppliesCp'])
        ruling = ledger['rulings'][-1]
        self.assertEqual(ruling['context']['kind'], 'downtime-request-approved')
        self.assertEqual(ruling['context']['instanceId'], base)
        self.assertEqual(ruling['context']['suppliesCp'], 400000)
        # The caller works the job through the crafting machine as the days pass.
        advanced = work_on_job(CORE, dict(ledger['inventory']),
                               now=clock(86400 + 30 * 86400), days=2,
                               prerequisite_slots_expended=True)
        self.assertEqual(advanced['craftingJob']['daysWorked'], 2)

    def test_the_refusal_changes_nothing_and_still_records(self):
        ledger, base = ledger_with_party()
        ledger, receipt = adjudicate_downtime(
            self.core, ledger, 'smith', 'craft-item', approved=False,
            reason='the shrine forbids keen blades', arguments=dict(CRAFT, base_instance_id=base))
        self.assertEqual(receipt['status'], 'refused')
        self.assertEqual(ledger['inventory']['balancesCp']['smith'], 100000000)
        self.assertIsNone(ledger['inventory'].get('craftingJob'))
        self.assertEqual(ledger['rulings'][-1]['context']['kind'], 'downtime-request-refused')
        self.assertIn('forbids', ledger['rulings'][-1]['text'])


class TrainRequestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_proposal_surfaces_the_program_and_the_verdicts(self):
        ledger = new_campaign_ledger(day_id=2)
        ledger['party'].append('handler')
        arguments = dict(creature=PONY, training_state=dict(purposeId=None, learnedTrickIds=[],
                                                            bonusTrickIds=[]),
                         kind='trick', choice_id='attack', handler_ranks=4)
        proposal = propose_downtime(self.core, ledger, 'handler', 'train-animal',
                                    arguments=arguments)
        self.assertEqual((proposal['plan']['dc'], proposal['plan']['totalHours']), (20, 21))
        blocked = propose_downtime(self.core, ledger, 'handler', 'train-animal',
                                   arguments=dict(arguments, handler_ranks=0))
        self.assertEqual((blocked['plan']['status'], blocked['plan']['reasonId']),
                         ('blocked', 'handler-ranks'))
        self.assertEqual(ledger['rulings'], [])

    def test_the_approval_authorizes_the_program_and_records(self):
        ledger = new_campaign_ledger(day_id=2)
        ledger['party'].append('handler')
        arguments = dict(creature=PONY, training_state=dict(purposeId=None, learnedTrickIds=[],
                                                            bonusTrickIds=[]),
                         kind='trick', choice_id='come', handler_ranks=4)
        ledger, receipt = adjudicate_downtime(self.core, ledger, 'handler', 'train-animal',
                                              approved=True, reason='the stable is rented',
                                              arguments=arguments)
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['authorizedPlan']['dc'], 15)
        ruling = ledger['rulings'][-1]
        self.assertEqual(ruling['context']['trickOrPurpose'], 'come')
        self.assertEqual(ruling['context']['totalHours'], 21)
        with self.assertRaisesRegex(ValueError, 'not authorizeable'):
            adjudicate_downtime(self.core, ledger, 'handler', 'train-animal', approved=True,
                                reason='a blocked program cannot be waved through',
                                arguments=dict(arguments, handler_ranks=0))


class LanguageRequestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_proposal_validates_and_states_the_canon_rule(self):
        ledger = new_campaign_ledger(day_id=3)
        ledger['party'].append('scholar')
        proposal = propose_downtime(self.core, ledger, 'scholar', 'learn-language',
                                    arguments=dict(language_slug='abyssal'))
        self.assertEqual(proposal['plan']['languageName'], 'Abyssal')
        self.assertIn('instead of buying a rank', proposal['plan']['requirement'])
        with self.assertRaises(ValueError):  # Druidic is secret and cannot be purchased
            propose_downtime(self.core, ledger, 'scholar', 'learn-language',
                             arguments=dict(language_slug='druidic'))
        self.assertEqual(ledger['rulings'], [])

    def test_the_allowance_records_and_the_refusal_records(self):
        ledger = new_campaign_ledger(day_id=3)
        ledger['party'].append('scholar')
        ledger, receipt = adjudicate_downtime(self.core, ledger, 'scholar', 'learn-language',
                                              approved=True, reason='the gnome tutor takes payment',
                                              arguments=dict(language_slug='gnome'))
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['languageSlug'], 'gnome')
        self.assertEqual(ledger['rulings'][-1]['context']['languageSlug'], 'gnome')
        ledger, receipt = adjudicate_downtime(self.core, ledger, 'scholar', 'learn-language',
                                              approved=False, reason='infernal is not spoken here',
                                              arguments=dict(language_slug='infernal'))
        self.assertEqual(receipt['status'], 'refused')
        self.assertEqual(ledger['rulings'][-1]['context']['kind'], 'downtime-request-refused')


class EnvelopeGuardsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CORE

    def test_the_request_the_party_and_the_reason_are_all_mandatory(self):
        ledger, base = ledger_with_party()
        with self.assertRaisesRegex(ValueError, 'Unknown downtime request'):
            propose_downtime(self.core, ledger, 'smith', 'carouse')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            propose_downtime(self.core, ledger, 'stranger', 'learn-language',
                             arguments=dict(language_slug='gnome'))
        with self.assertRaisesRegex(ValueError, 'Record why'):
            adjudicate_downtime(self.core, ledger, 'smith', 'craft-item', approved=True,
                                reason='', arguments=dict(CRAFT, base_instance_id=base),
                                now=ledger['clock'])
        with self.assertRaisesRegex(ValueError, 'names the base item instance'):
            propose_downtime(self.core, ledger, 'smith', 'craft-item', arguments=dict(CRAFT))

    def test_the_registry_lists_the_requests(self):
        self.assertEqual(describe_downtime_requests(),
                         ['craft-item', 'learn-language', 'train-animal'])


if __name__ == '__main__':
    unittest.main()
