import tempfile
import unittest
from pathlib import Path

from tools.audit_docs import audit_docs, findings_exit_code


class DocsAuditTest(unittest.TestCase):
    """The living docs cannot name what the repository does not have."""

    def test_the_documentation_resolves(self):
        report = audit_docs()
        self.assertGreater(report['checked']['callReferences'], 20)
        self.assertGreater(report['checked']['fileReferences'], 20)
        self.assertGreater(report['checked']['documentLinks'], 10)
        for category in ('missingFunction', 'missingFile'):
            self.assertEqual(report['findings'].get(category), [], category)
        self.assertEqual(findings_exit_code(report), 0)

    def test_drift_is_actually_detected(self):
        # A synthetic repository: one real helper, one doc claiming a helper
        # that does not exist and a link that goes nowhere. The audit must
        # catch both — a clean bill of health must never be vacuous.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'tools').mkdir()
            (root / 'tools' / 'real_helper.py').write_text(
                'def real_helper(state):\n    return state\n', encoding='utf-8')
            (root / 'REALDOC.md').write_text(
                'Uses `real_helper(state)` and `ghost_helper(state)`; see\n'
                '[the missing page](NOWHERE.md) and [the real one](REALDOC.md).\n',
                encoding='utf-8')
            report = audit_docs(root=root, docs=('REALDOC.md',))
        self.assertEqual([f['name'] for f in report['findings']['missingFunction']],
                         ['ghost_helper'])
        self.assertEqual([f['reference'] for f in report['findings']['missingFile']],
                         ['NOWHERE.md'])
        self.assertEqual(findings_exit_code(report), 1)

    def test_parent_relative_links_are_checked_too(self):
        # The folder reorganisation rewrote links as ../docs/... style. A
        # checker that silently skips parent-relative links would call rot
        # clean, so both directions must be exercised. Code links count too:
        # the reorg's rewrite missed .py targets and 21 rotted silently.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs').mkdir()
            (root / 'tools').mkdir()
            (root / 'tools' / 'helper.py').write_text('def helper():\n    pass\n',
                                                      encoding='utf-8')
            (root / 'TARGET.md').write_text('# target\n', encoding='utf-8')
            (root / 'docs' / 'NESTED.md').write_text(
                'Lives beside [the target](../TARGET.md) but not\n'
                '[the ghost](../GHOST.md), and names\n'
                '[the helper](../tools/helper.py) next to\n'
                '[a phantom](../tools/phantom.py).\n', encoding='utf-8')
            report = audit_docs(root=root, docs=('docs/NESTED.md',))
        self.assertEqual(report['checked']['documentLinks'], 4)
        self.assertEqual([f['reference'] for f in report['findings']['missingFile']],
                         ['../GHOST.md', '../tools/phantom.py'])

    def test_findings_exit_code(self):
        self.assertEqual(findings_exit_code({'findings': {'missingFunction': [], 'missingFile': []}}), 0)
        self.assertEqual(findings_exit_code({'findings': {'missingFunction': [{'name': 'x'}], 'missingFile': []}}), 1)
        self.assertEqual(findings_exit_code({'findings': {'missingFunction': [], 'missingFile': [{'reference': 'x'}]}}), 1)

    def test_default_docs_cover_living_markdown(self):
        from tools.audit_docs import _default_docs
        from tools.organize_core import PATH
        docs = _default_docs(PATH.parent)
        self.assertIn('AGENTS.md', docs)
        self.assertIn('docs/template-design.md', docs)
        self.assertIn('docs/pending-rules.md', docs)
        self.assertIn('audits/UNTYPED-ENTRIES.md', docs)
        self.assertIn('audits/CANON-AUDIT.md', docs)
        self.assertNotIn('HISTORY.md', docs)


if __name__ == '__main__':
    unittest.main()
