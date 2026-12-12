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

    def test_house_style_characters(self):
        # Owner ruling 2026-12-12: one style, the least confusing. Typed and
        # searched characters are ASCII; a minus sign is the en dash.
        source = ('The creature\u2019s \u201cbite\u201d (1d8/\u00d73), 55 \u00f7 5, 4\u00b4 10, '
                  '9\u202ffeet, more\u2026 a \u22122 penalty\n')
        self.assertEqual(format_text(source),
                         'The creature\'s "bite" (1d8/x3), 55 / 5, 4\' 10, 9 feet, more... '
                         'a \u20132 penalty\n')

    def test_minus_signs_and_ranges_take_the_en_dash(self):
        for before, after in (('take a -4 penalty', 'take a \u20134 penalty'),
                              ('Fort / Ref / Will\t+0/-5', 'Fort / Ref / Will\t+0/\u20135'),
                              ('Bite -1 melee (1d4-3)', 'Bite \u20131 melee (1d4\u20133)'),
                              ('2-3\t-4', '2\u20133\t\u20134'), ('(17-20)', '(17\u201320)'),
                              ('Level -3)', 'Level \u20133)'), ('(-1 size', '(\u20131 size')):
            with self.subTest(text=before):
                self.assertEqual(format_text(before + '\n'), after + '\n')

    def test_hyphens_stay_in_compounds_mixed_numbers_and_dates(self):
        for text in ('2-1/2 feet', 'Ruling (2026-12-04): x', '5-ft. step', 'x-1', 'well-known',
                     'Blind-Fight'):
            with self.subTest(text=text):
                self.assertEqual(format_text(text + '\n'), text + '\n')

    def test_the_canon_holds_no_typographic_lookalikes(self):
        banned = '\u2019\u2018\u201c\u201d\u00d7\u00b4\u00f7\u202f\u2026\u2212'
        for path in sorted(ROOT.glob('*.txt')):
            with self.subTest(file=path.name):
                text = path.read_text(encoding='utf-8')
                self.assertEqual([ch for ch in banned if ch in text], [])
