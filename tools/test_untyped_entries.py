import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.untyped_entries import DOC as UNTYPED_ENTRIES_DOC
from tools.untyped_entries import ROOT, build_document

CORE = load_core()


class UntypedEntriesDocTest(unittest.TestCase):
    """UNTYPED-ENTRIES.md is generated, current, and covers every reference-only entry."""

    def test_document_is_current(self):
        document, _ = build_document(CORE)
        committed = UNTYPED_ENTRIES_DOC.read_text(encoding='utf-8')
        self.assertEqual(document, committed,
                         'UNTYPED-ENTRIES.md is stale — run: python tools/untyped_entries.py')

    def test_document_covers_every_reference_only_entry(self):
        document, reference = build_document(CORE)
        self.assertEqual(len(reference), 19)  # 4 wondrous + 15 ELH artifacts
        self.assertIn('magic:wondrous:shrouds-of-disintegration', reference)
        for item_id in reference:
            # Artifact records are listed under their bare artifactsById key.
            doc_id = (item_id.split(':', 1)[1]
                      if item_id.startswith('artifact:') else item_id)
            self.assertIn(f'`{doc_id}`', document, item_id)
        for section, count in (('Wondrous items (4)', 4), ('Artifacts (28)', 28)):
            self.assertIn(f'## {section}', document)
        # The specific curses all type via their curseProfiles; the sphere and
        # the talisman of the sphere ride their existing machines.
        self.assertNotIn('## Specific cursed items', document)
        self.assertIn('with its canon text, for adjudication outside the engine.',
                      ' '.join(document.split()))

    def test_document_lives_in_the_audits_folder(self):
        self.assertEqual(UNTYPED_ENTRIES_DOC, ROOT / 'audits' / 'UNTYPED-ENTRIES.md')


if __name__ == '__main__':
    unittest.main()
