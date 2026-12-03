import unittest

from tools.format_canon import ROOT, format_text


class CanonFormattingTest(unittest.TestCase):
    def test_line_endings_tables_and_empty_cells(self):
        source = 'Heading\r\n\r\nItem \t price \t \r\n  indented line  \r\n \t \r\nEnd'
        expected = 'Heading\n\nItem\tprice\t\n  indented line\n\nEnd\n'
        self.assertEqual(format_text(source), expected)
        self.assertEqual(format_text(expected), expected)
        self.assertEqual(format_text(''), '')

    def test_canonical_files_follow_the_format(self):
        for path in sorted(ROOT.glob('*.txt')):
            with self.subTest(file=path.name):
                raw = path.read_bytes()
                self.assertEqual(raw, format_text(raw.decode('utf-8')).encode('utf-8'))

    def test_preserves_line_count_and_column_count(self):
        source = '  label  \t  value \t\r\n\t\t heading \r\nplain text \n'
        result = format_text(source)
        before, after = source.splitlines(), result.splitlines()
        self.assertEqual(len(before), len(after))
        self.assertEqual([len(row.split('\t')) for row in before],
                         [len(row.split('\t')) for row in after])
        self.assertEqual([[cell.strip() for cell in row.split('\t')] for row in before],
                         [[cell.strip() for cell in row.split('\t')] for row in after])
