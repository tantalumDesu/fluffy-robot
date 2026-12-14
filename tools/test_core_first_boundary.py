"""Pin the runtime core-first boundary.

The dnd-core.json core is the only file gameplay code may consult at runtime;
the ``*.txt`` corpus is build-time intake and archival reference
(core-first-design.md). The treasure generator was the last runtime canon
reader; these tests keep it that way.
"""
import re
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


class RuntimeBoundaryTest(unittest.TestCase):

    def test_treasure_reads_only_the_core_at_runtime(self):
        text = (TOOLS / 'treasure.py').read_text(encoding='utf-8')
        reads = re.findall(r"[\w.]+\.read_text\(", text)
        self.assertEqual(reads, ['CORE_FILE.read_text('],
                         'runtime treasure code may open only dnd-core.json')

    def test_treasure_does_not_import_build_time_canon_readers(self):
        text = (TOOLS / 'treasure.py').read_text(encoding='utf-8')
        for module in ('treasure_tables', 'canon_tables', 'organize_core', 'wondrous_items'):
            self.assertNotRegex(text, rf'^\s*(from|import)\s+.*\b{module}\b',
                                f'runtime code must not import build-time reader {module}')

    def test_treasure_helpers_open_no_files(self):
        for name in ('treasure_weights', 'treasure_materials', 'treasure_resolution'):
            text = (TOOLS / f'{name}.py').read_text(encoding='utf-8')
            self.assertNotRegex(text, r'\.read_text\(|[^.\w]open\(',
                                f'{name} must stay pure')

    def test_experience_reads_only_the_core_at_runtime(self):
        text = (TOOLS / 'experience.py').read_text(encoding='utf-8')
        reads = re.findall(r"[\w.]+\.read_text\(", text)
        self.assertEqual(reads, ['CORE_FILE.read_text('],
                         'runtime experience code may open only dnd-core.json')

    def test_experience_does_not_import_build_time_canon_readers(self):
        text = (TOOLS / 'experience.py').read_text(encoding='utf-8')
        for module in ('organize_core', 'canon_tables', 'treasure_tables', 'experience_awards'):
            self.assertNotRegex(text, rf'^\s*(from|import)\s+.*\b{module}\b',
                                f'runtime code must not import build-time reader {module}')

    def test_experience_helpers_open_no_files(self):
        text = (TOOLS / 'experience_rules.py').read_text(encoding='utf-8')
        self.assertNotRegex(text, r'\.read_text\(|[^.\w]open\(',
                            'experience_rules must stay pure')


if __name__ == '__main__':
    unittest.main()
