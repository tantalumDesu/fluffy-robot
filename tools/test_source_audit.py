import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.source_audit import audit_source, findings_exit_code


class SourceAuditTest(unittest.TestCase):
    def test_source_descriptions_preserved(self):
        core = load_core()
        report = audit_source(core)
        expected_categories = {
            'spellSummary', 'spellDescription', 'conditionDescription', 'featDescription',
            'classAbilityDescription', 'raceTraitDescription', 'specialAbilityParagraph',
            'domainGrantedPower',
        }
        self.assertEqual(set(report['compared']), expected_categories)
        self.assertEqual(report['findings'], {})
        ward = next(s for s in core['magic']['spells'] if s['id'] == 'protection-from-energy')
        self.assertIn('same absorption pool', ward['longDescription'])

    def test_findings_exit_code(self):
        self.assertEqual(findings_exit_code({'findings': {}}), 0)
        self.assertEqual(findings_exit_code({'findings': {'spellSummary': []}}), 0)
        self.assertEqual(findings_exit_code({'findings': {'spellSummary': [{'id': 'x'}]}}), 1)
