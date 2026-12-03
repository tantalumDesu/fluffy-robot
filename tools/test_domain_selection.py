"""Domain alignment prerequisites and first-level cleric domain selection."""
import json
import unittest

from tools.drain_history import (apply_permanent_level_loss, materialize_active_levels,
                                 projected_level_grants, restore_character_drain)
from tools.domain_selection import (alignment_passes, check_domain, check_domain_selection,
                                    cleric_deity_prompt, domain_choice_counts, domain_spell_levels,
                                    prerequisites, recorded_domains)
from tools.level_choices import record_level_choices
from tools.organize_core import PATH, ROOT
from tools.test_level_drain_lifecycle import fail_drain

GATED = {
    'chaos': ('chaos', 'neutral'), 'community': ('neutral', 'good'), 'death': ('law', 'neutral'),
    'destruction': ('neutral', 'evil'), 'evil': ('neutral', 'evil'), 'good': ('neutral', 'good'),
    'hatred': ('chaos', 'evil'), 'healing': ('neutral', 'good'), 'inquisition': ('law', 'neutral'),
    'law': ('law', 'neutral'), 'liberation': ('neutral', 'good'), 'nobility': ('law', 'neutral'),
    'protection': ('neutral', 'good'), 'sun': ('neutral', 'good'), 'trickery': ('chaos', 'neutral'),
    'tyranny': ('law', 'evil'), 'undeath': ('neutral', 'evil'),
}
ALL_ALIGNMENTS = ('LG', 'NG', 'CG', 'LN', 'N', 'CN', 'LE', 'NE', 'CE')
CLERIC_SCORES = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
CLERIC_FEATS = [{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}]


def cleric_first_level(core, *, domains, alignment_id='NG', deity_context=True):
    actor = dict(classChoices=[], xp=0, abilityScores=dict(CLERIC_SCORES), maxHp=0)
    facts = None if alignment_id is None else dict(alignmentId=alignment_id)
    if facts is not None and deity_context:
        facts['deityKnown'] = True
    return record_level_choices(core, actor, 'human', class_id='cleric', xp_award=0,
                                choices=dict(hitDieRoll=8, abilityIncreases={},
                                             skillRanks={'concentration': 4}, featChoices=CLERIC_FEATS,
                                             domains=domains),
                                current_alignment=facts)


class DomainPrerequisitesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())
        cls.parsed = prerequisites((ROOT / 'DOMAINS.txt').read_text(encoding='utf-8').splitlines())

    def test_every_domain_parsed_with_expected_axes(self):
        core_domains = {record['name'].casefold(): record['id'] for record in self.core['magic']['domains']}
        self.assertEqual(set(self.parsed), set(core_domains))
        for name, record in self.parsed.items():
            axes = (record['orderAxis'], record['moralAxis'])
            if name in GATED:
                self.assertEqual(axes, GATED[name], name)
                self.assertGreater(record['line'], 0, name)
            else:
                self.assertEqual(axes, ('neutral', 'neutral'), name)
                self.assertEqual(record['line'], 0, name)

    def test_stamped_records_match_canon_and_carry_source(self):
        for record in self.core['magic']['domains']:
            requirement = record['alignmentRequirement']
            parsed = self.parsed[record['name'].casefold()]
            self.assertEqual((requirement['orderAxis'], requirement['moralAxis']),
                             (parsed['orderAxis'], parsed['moralAxis']), record['id'])
            self.assertEqual(requirement.get('source'), (
                {'file': 'DOMAINS.txt', 'line': parsed['line']} if parsed['line'] else None), record['id'])

    def test_neutral_requirement_passes_every_alignment(self):
        for alignment_id in ALL_ALIGNMENTS:
            for domain_id in ('air', 'fire', 'knowledge', 'travel'):
                self.assertIs(check_domain(self.core, domain_id, alignment_id=alignment_id)['status'],
                              'eligible', (domain_id, alignment_id))

    def test_alignment_domains_gate_on_their_own_axis(self):
        cases = {'law': {'LG', 'LN', 'LE', 'N', 'NG', 'NE'}, 'chaos': {'CG', 'CN', 'CE', 'N', 'NG', 'NE'},
                 'good': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'}, 'evil': {'LE', 'NE', 'CE', 'LN', 'N', 'CN'}}
        for domain_id, eligible in cases.items():
            for alignment_id in ALL_ALIGNMENTS:
                checked = check_domain(self.core, domain_id, alignment_id=alignment_id)
                self.assertEqual(checked['status'] == 'eligible', alignment_id in eligible,
                                 (domain_id, alignment_id, checked))

    def test_one_step_rulings(self):
        cases = {'death': {'LG', 'LN', 'LE', 'N', 'NG', 'NE'}, 'tyranny': {'LE', 'NE', 'LN', 'N'},
                 'hatred': {'CE', 'CN', 'NE', 'N'}, 'inquisition': {'LG', 'LN', 'LE', 'N', 'NG', 'NE'},
                 'trickery': {'CG', 'CN', 'CE', 'N', 'NG', 'NE'}, 'sun': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'},
                 'healing': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'}, 'community': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'},
                 'destruction': {'LE', 'NE', 'CE', 'LN', 'N', 'CN'}, 'nobility': {'LG', 'LN', 'LE', 'N', 'NG', 'NE'},
                 'liberation': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'}, 'protection': {'LG', 'NG', 'CG', 'LN', 'N', 'CN'},
                 'undeath': {'LE', 'NE', 'CE', 'LN', 'N', 'CN'}}
        for domain_id, eligible in cases.items():
            for alignment_id in ALL_ALIGNMENTS:
                checked = check_domain(self.core, domain_id, alignment_id=alignment_id)
                self.assertEqual(checked['status'] == 'eligible', alignment_id in eligible,
                                 (domain_id, alignment_id, checked))

    def test_unknown_alignment_flags_review_and_unknown_domain_fails(self):
        self.assertEqual(check_domain(self.core, 'sun', alignment_id='ZZ')['status'], 'needs-review')
        checked = check_domain(self.core, 'jester', alignment_id='CG')
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('unknown domain', checked['failed'][0])

    def test_selection_requires_two_distinct_known_domains(self):
        for picks in ([], ['sun'], ['sun', 'sun'], ['sun', 'jester']):
            checked = check_domain_selection(self.core, picks, alignment_id='NG')
            self.assertEqual(checked['status'], 'ineligible', picks)
        self.assertEqual(check_domain_selection(self.core, ['sun', 'war'], alignment_id='NG')['status'],
                         'eligible')

    def test_selection_reports_each_failing_domain(self):
        checked = check_domain_selection(self.core, ['good', 'tyranny'], alignment_id='CE')
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Good: alignment prerequisite', checked['failed'])
        self.assertIn('Tyranny: alignment prerequisite', checked['failed'])

    def test_alignment_passes_rejects_unknown_ids(self):
        requirement = dict(orderAxis='neutral', moralAxis='good')
        self.assertIsNone(alignment_passes(requirement, 'ZZ', self.core['mechanics']['alignmentsById']))


class ClericDomainRecordingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_first_level_cleric_records_picked_domains(self):
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        self.assertEqual(cleric['domains'], ['good', 'healing'])
        self.assertEqual(cleric['domainsByLevel'], {'1': ['good', 'healing']})
        self.assertEqual(cleric['levelGrantsByLevel']['1']['domains'], ['good', 'healing'])
        self.assertEqual(projected_level_grants(self.core, cleric)['domains'], ['good', 'healing'])

    def test_missing_or_duplicate_domains_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Record exactly two domains'):
            cleric_first_level(self.core, domains=None)
        for picks in (['sun'], ['sun', 'sun']):
            with self.assertRaisesRegex(ValueError, 'exactly two distinct domains'):
                cleric_first_level(self.core, domains=picks)

    def test_unknown_domain_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unknown domain'):
            cleric_first_level(self.core, domains=['sun', 'jester'])

    def test_prerequisite_failure_names_the_domain(self):
        with self.assertRaisesRegex(ValueError, 'Good: alignment prerequisite'):
            cleric_first_level(self.core, domains=['good', 'war'], alignment_id='LE')
        with self.assertRaisesRegex(ValueError, 'Death: alignment prerequisite'):
            cleric_first_level(self.core, domains=['death', 'travel'], alignment_id='CN')

    def test_alignment_fact_is_required(self):
        with self.assertRaisesRegex(ValueError, 'alignment'):
            cleric_first_level(self.core, domains=['good', 'healing'], alignment_id=None)

    def test_cleric_requires_an_established_deity_context(self):
        with self.assertRaisesRegex(ValueError, 'needs-review'):
            cleric_first_level(self.core, domains=['good', 'healing'], deity_context=False)

    def test_explicit_deity_alignment_checks_the_named_deity(self):
        scores = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
        feats = [{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}]
        actor = dict(classChoices=[], xp=0, abilityScores=dict(scores), maxHp=0)
        cleric = record_level_choices(self.core, actor, 'human', class_id='cleric', xp_award=0,
                                      choices=dict(hitDieRoll=8, abilityIncreases={},
                                                   skillRanks={'concentration': 4}, featChoices=feats,
                                                   domains=['good', 'healing']),
                                      current_alignment=dict(alignmentId='NG',
                                                             deityAlignmentId='LG'))
        self.assertEqual(cleric['alignmentFacts'], dict(deityAlignmentId='LG'))
        with self.assertRaisesRegex(ValueError, 'ineligible'):
            record_level_choices(self.core, dict(classChoices=[], xp=0, abilityScores=dict(scores),
                                                 maxHp=0), 'human', class_id='cleric', xp_award=0,
                                 choices=dict(hitDieRoll=8, abilityIncreases={},
                                              skillRanks={'concentration': 4}, featChoices=feats,
                                              domains=['good', 'healing']),
                                 current_alignment=dict(alignmentId='NG', deityAlignmentId='CE'),
                                 )

    def test_domains_are_cleric_first_level_only(self):
        with self.assertRaisesRegex(ValueError, 'only with the first cleric level'):
            actor = dict(classChoices=[], xp=0, abilityScores=dict(CLERIC_SCORES), maxHp=0)
            record_level_choices(self.core, actor, 'human', class_id='fighter', xp_award=0,
                                 choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={'climb': 4},
                                              featChoices=CLERIC_FEATS, domains=['war', 'strength']))

    def test_domain_spell_levels_helper(self):
        book = domain_spell_levels(self.core, ['good', 'healing'])
        self.assertEqual(book['protection-from-evil'], 1)
        self.assertEqual(book['cure-light-wounds'], 1)
        self.assertEqual(book['blade-barrier'], 6)
        self.assertEqual(domain_spell_levels(self.core, []), {})


class DomainLevelLossTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_permanent_loss_of_the_cleric_level_discards_domains(self):
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        lost = apply_permanent_level_loss(self.core, cleric, 'raise', 0, cause='raise-dead')
        self.assertNotIn('domains', lost)
        self.assertEqual(lost.get('domainsByLevel'), {})
        self.assertEqual(projected_level_grants(self.core, lost)['domains'], [])
        self.assertEqual(recorded_domains(lost), [])

    def test_restored_drain_keeps_the_cleric_domains(self):
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        cleric = record_level_choices(self.core, cleric, 'human', class_id='cleric', xp_award=1000,
                                      choices=dict(hitDieRoll=5, abilityIncreases={}, skillRanks={},
                                                   featChoices=[]))
        drained = fail_drain(self.core, cleric, 'domain-drain-event')
        self.assertTrue(drained.get('drainedLevels'))
        self.assertEqual(projected_level_grants(self.core, drained)['domains'], ['good', 'healing'])
        restored = restore_character_drain(self.core, drained, 'restoration-greater', 86400, 40)
        self.assertEqual(restored['domains'], ['good', 'healing'])
        self.assertEqual(restored['domainsByLevel'], {'1': ['good', 'healing']})
        self.assertEqual(projected_level_grants(self.core, restored)['domains'], ['good', 'healing'])

    def test_losing_a_later_level_keeps_the_cleric_domains(self):
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        cleric = record_level_choices(self.core, cleric, 'human', class_id='cleric', xp_award=1000,
                                      choices=dict(hitDieRoll=5, abilityIncreases={}, skillRanks={},
                                                   featChoices=[]))
        drained = fail_drain(self.core, cleric, 'domain-drain-event-2')
        view = projected_level_grants(self.core, drained)
        self.assertEqual(view['domains'], ['good', 'healing'])
        materialized = materialize_active_levels(self.core, drained)
        self.assertEqual(materialized['domains'], ['good', 'healing'])
        self.assertEqual(materialized['domainsByLevel'], {'1': ['good', 'healing']})


if __name__ == '__main__':
    unittest.main()


class ClericDeityPromptTest(unittest.TestCase):
    """The pantheon is DM fiat; recorded cleric choices derive the DM's feedback prompt."""

    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_good_cleric_prompt_offers_one_step_deity_candidates(self):
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        prompt = cleric_deity_prompt(self.core, cleric)
        self.assertEqual(prompt['ruleId'], 'cleric-deity')
        self.assertEqual(prompt['status'], 'dm-fiat')
        self.assertEqual({entry['id'] for entry in prompt['deity']['alignmentCandidates']},
                         {'LG', 'NG', 'CG', 'N'})
        self.assertEqual(prompt['deity']['requiredDomainIds'], ['good', 'healing'])
        self.assertFalse(prompt['deity']['neutralClericRequiresNeutralDeity'])
        self.assertIn('DM fiat', prompt['prompt'])
        self.assertIn('Good and Healing', prompt['prompt'])

    def test_neutral_cleric_requires_a_neutral_deity(self):
        cleric = cleric_first_level(self.core, domains=['travel', 'knowledge'], alignment_id='N')
        prompt = cleric_deity_prompt(self.core, cleric)
        self.assertEqual([entry['id'] for entry in prompt['deity']['alignmentCandidates']], ['N'])
        self.assertTrue(prompt['deity']['neutralClericRequiresNeutralDeity'])

    def test_evil_cleric_prompt_excludes_good_deities(self):
        cleric = cleric_first_level(self.core, domains=['destruction', 'undeath'], alignment_id='CE')
        prompt = cleric_deity_prompt(self.core, cleric)
        self.assertEqual({entry['id'] for entry in prompt['deity']['alignmentCandidates']},
                         {'CE', 'CN', 'NE'})

    def test_prompt_follows_the_live_alignment_when_present(self):
        from tools.alignment_change import change_character_alignment
        cleric = cleric_first_level(self.core, domains=['good', 'healing'])
        lawful = change_character_alignment(self.core, cleric, 'LN', at_seconds=10)['character']
        prompt = cleric_deity_prompt(self.core, lawful)
        self.assertEqual({entry['id'] for entry in prompt['deity']['alignmentCandidates']},
                         {'LG', 'LN', 'LE', 'N'})

    def test_prompt_needs_a_cleric(self):
        with self.assertRaisesRegex(ValueError, 'cleric level'):
            cleric_deity_prompt(self.core, dict(classChoices=['fighter'] * 2, xp=1000))


class DomainBalanceTest(unittest.TestCase):
    """The one-step rule's domain availability spread across alignments."""

    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_availability_spread(self):
        counts = domain_choice_counts(self.core)
        self.assertEqual(counts, {'CE': 28, 'CG': 30, 'CN': 34, 'LE': 30, 'LG': 32,
                                  'LN': 36, 'N': 39, 'NE': 33, 'NG': 34})
        self.assertEqual(min(counts, key=counts.get), 'CE')
        self.assertEqual(max(counts, key=counts.get), 'N')

    def test_evil_clerics_lose_the_good_block_and_chaos_loses_the_law_block(self):
        cleric = cleric_first_level(self.core, domains=['evil', 'undeath'], alignment_id='CE')
        domains = set(recorded_domains(cleric))
        for domain_id in ('community', 'healing', 'liberation', 'protection', 'sun', 'good',
                          'death', 'inquisition', 'law', 'nobility', 'tyranny'):
            self.assertEqual(check_domain(self.core, domain_id, alignment_id='CE')['status'],
                             'ineligible', domain_id)
        # The six gated domains a CE cleric can still draw on.
        for domain_id in ('chaos', 'trickery', 'destruction', 'evil', 'undeath', 'hatred'):
            self.assertEqual(check_domain(self.core, domain_id, alignment_id='CE')['status'],
                             'eligible', domain_id)
