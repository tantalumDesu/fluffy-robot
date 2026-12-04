import tempfile
import unittest
from pathlib import Path

from tools.audit_docs import audit_docs


class DocsAuditTest(unittest.TestCase):
    """The living docs cannot name what the repository does not have."""

    def test_the_documentation_resolves(self):
        report = audit_docs()
        self.assertGreater(report['checked']['callReferences'], 20)
        self.assertGreater(report['checked']['fileReferences'], 20)
        self.assertGreater(report['checked']['documentLinks'], 10)
        for category in ('missingFunction', 'missingFile'):
            self.assertEqual(report['findings'].get(category), [], category)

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


if __name__ == '__main__':
    unittest.main()
