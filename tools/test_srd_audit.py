"""The SRD cross-audit machinery: parser shapes, diff rules, and — when the
external mirror is cloned — the whole-corpus report.

The mirror is an OGL document clone, not vendored corpus; without it the
corpus tests skip (the tool itself exits 2). The parser pins exist so a
mirror format surprise fails here first, not as a flood of bogus diffs.
Fixtures are built column-aligned with the helpers below because RST tables
only parse when the dashed column spec and the rows share columns — the
same discipline the mirror's own files follow.
"""
import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

try:
    from . import srd_audit
except ImportError:  # bare-import fallback
    import srd_audit

MIRROR_PRESENT = Path(srd_audit.DEFAULT_MIRROR).is_dir()


def rst_spec(widths):
    """A dashed column spec with one dash-run per column width."""
    return '  ' + '  '.join('-' * (width + 2) for width in widths)


def rst_row(widths, *cells):
    """One aligned row; a None cell renders as an empty (continuation) label."""
    padded = [('' if cell is None else str(cell)).ljust(width + 2)
              for cell, width in zip(cells, widths)]
    return '  ' + '  '.join(padded).rstrip()


class SrdCleanTest(unittest.TestCase):
    """Cosmetic mirror artifacts normalize away; meaning survives."""

    def test_wiki_links_and_escapes_and_dashes(self):
        self.assertEqual(srd_audit.srd_clean('[Blind-Fight](Blind-Fight.md)'), 'Blind-Fight')
        self.assertEqual(srd_audit.srd_clean('[[Astral Deva]]'), 'Astral Deva')
        self.assertEqual(srd_audit.srd_clean('Hide \\*'), 'Hide *')
        self.assertEqual(srd_audit.srd_clean('Move Silently +8\\*'), 'Move Silently +8*')
        self.assertEqual(srd_audit.srd_clean('17--20'), '17–20')
        self.assertEqual(srd_audit.srd_clean('a  b\t c'), 'a b c')

    def test_spec_lines_are_dashes_without_letters(self):
        self.assertTrue(srd_audit._is_spec('  ----------  ----------  '))
        self.assertTrue(srd_audit._is_spec('---- ----- ----'))
        self.assertFalse(srd_audit._is_spec('---- Hit Dice: ----'))
        self.assertFalse(srd_audit._is_spec('plain prose line'))


class RstTableTest(unittest.TestCase):
    """The mirror table shapes parse: contiguous rows, blank-line separated
    rows, and multi-column name rows."""

    def test_contiguous_rows(self):
        widths = (10, 14)
        section = '\n'.join([
            rst_spec(widths),
            rst_row(widths, 'Hit Dice:', '4d8+16 (34 hp)'),
            rst_row(widths, 'Armor Class:', '17 (+2 Dex)'),
            rst_spec(widths),
        ])
        name_cells, fields = srd_audit._rst_tables(section)[0]
        self.assertEqual(name_cells, [])
        self.assertEqual(fields, {'Hit Dice': '4d8+16 (34 hp)', 'Armor Class': '17 (+2 Dex)'})

    def test_blank_line_separated_rows_and_wrapped_values(self):
        widths = (10, 10)
        section = '\n'.join([
            rst_spec(widths),
            rst_row(widths, 'Hit Dice:', '1d8+1'),
            rst_row(widths, None, '(5 hp)'),
            '',
            rst_row(widths, 'Speed:', '30 ft.'),
            rst_spec(widths),
        ])
        _, fields = srd_audit._rst_tables(section)[0]
        self.assertEqual(fields['Hit Dice'], '1d8+1 (5 hp)')
        self.assertEqual(fields['Speed'], '30 ft.')

    def test_multi_column_name_rows_split_per_creature(self):
        widths = (10, 12, 12)
        section = '\n'.join([
            rst_spec(widths),
            rst_row(widths, None, 'Hunter', 'Steed'),
            '',
            rst_row(widths, 'Hit Dice:', '46d6+598', '12d10+36'),
            rst_row(widths, 'Speed:', '30 ft.', '40 ft.'),
            rst_spec(widths),
        ])
        tables = srd_audit._rst_tables(section)
        self.assertEqual([t[0] for t in tables], [['Hunter'], ['Steed']])
        self.assertEqual(tables[0][1]['Hit Dice'], '46d6+598')
        self.assertEqual(tables[1][1]['Hit Dice'], '12d10+36')

    def test_the_open_ended_last_bound_captures_a_long_value(self):
        long_feats = 'Blind-Fight, Cleave, Great Cleave, Improved Critical, ' \
                     'Improved Initiative, Mounted Combat, Power Attack, Track, Trample'
        widths = (8, 20)
        section = '\n'.join([
            rst_spec(widths),
            rst_row(widths, 'Feats:', long_feats),
            rst_spec(widths),
        ])
        _, fields = srd_audit._rst_tables(section)[0]
        self.assertIn('Trample', fields['Feats'])
        self.assertIn('Mounted Combat', fields['Feats'])


class PipeFieldsTest(unittest.TestCase):
    """The compendium's real pipe shape: a name row carrying Size/Type,
    labeled rows with colons, escaped pipes inside wiki links."""

    def test_the_name_row_and_labeled_rows(self):
        section = (
            '|  | Medium Animal | \n'
            '|---|---|\n'
            '| Hit Dice: | 4d8+16 (34 hp) | \n'
            '| Armor Class: | 17 (+2 Dex, +5 natural), touch 12, flat-footed 15 | \n'
            '| Level Adjustment: | --- | \n'
        )
        self.assertEqual(srd_audit._pipe_fields(section), {
            'Size/Type': 'Medium Animal',
            'Hit Dice': '4d8+16 (34 hp)',
            'Armor Class': '17 (+2 Dex, +5 natural), touch 12, flat-footed 15',
            'Level Adjustment': '—',
        })

    def test_escaped_pipes_inside_wiki_links_survive_the_split(self):
        section = (
            '|  | Large Outsider (Evil, Extraplanar, Lawful) | \n'
            '|---|---|\n'
            '| Skills: | [[3.5 Skill List#Balance\\|Balance]] +10, [[3.5 Skill List#Hide\\|Hide]] +6; | \n'
            '| Feats: | [[3.5 Feat List#Dodge\\|Dodge]] , [[3.5 Feat List#Mobility\\|Mobility]] ; | \n'
        )
        fields = srd_audit._pipe_fields(section)
        self.assertEqual(fields['Size/Type'], 'Large Outsider (Evil, Extraplanar, Lawful)')
        self.assertEqual(fields['Skills'], 'Balance +10, Hide +6;')
        self.assertEqual(fields['Feats'], 'Dodge , Mobility ;')

    def test_a_non_size_name_row_is_skipped(self):
        section = '|  | Just a note | \n|---|---|\n| Speed: | 50 ft. | \n'
        self.assertEqual(srd_audit._pipe_fields(section), {'Speed': '50 ft.'})


class DiffRulesTest(unittest.TestCase):
    def test_identical_blocks_produce_no_diffs(self):
        theirs = {'Hit Dice': '4d8+16 (34 hp)', 'Saves': 'Fort +8, Ref +6, Will +2'}
        self.assertEqual(srd_audit.diff_block(theirs, dict(theirs)), {})

    def test_label_synonyms_match(self):
        self.assertEqual(srd_audit.diff_block({'AC': '17 (+2 Dex)'},
                                              {'Armor Class': '17 (+2 Dex)'}), {})
        self.assertEqual(srd_audit.diff_block({'Climate/Terrain': 'Any cold'},
                                              {'Environment': 'Any cold'}), {})

    def test_skills_and_feats_compare_as_token_sets(self):
        self.assertEqual(srd_audit.diff_block({'Feats': 'Dodge , Mobility'},
                                              {'Feats': 'Mobility, Dodge'}), {})
        self.assertNotEqual(srd_audit.diff_block({'Feats': 'Dodge'},
                                                 {'Feats': 'Dodge, Mobility'}), {})

    def test_flatfooted_spelling_difference_is_cosmetic(self):
        self.assertEqual(srd_audit.diff_block({'AC': '15 flatfooted'},
                                              {'Armor Class': '15 flat-footed'}), {})

    def test_missing_and_extra_rows_are_kinds(self):
        diffs = srd_audit.diff_block({'Hit Dice': '1d8'}, {'Hit Dice': '1d8', 'Treasure': 'None'})
        self.assertEqual(diffs['Treasure'], {'srd': None, 'txt': 'None', 'kind': 'extra'})
        diffs = srd_audit.diff_block({'Hit Dice': '1d8', 'Alignment': 'Always neutral'},
                                     {'Hit Dice': '1d8'})
        self.assertEqual(diffs['Alignment']['kind'], 'missing')

    def test_the_escaped_footnote_asterisk_matches_the_raw_one(self):
        self.assertEqual(srd_audit.diff_block({'Skills': 'Hide +12\\*, Jump +10'},
                                              {'Skills': 'Hide +12*, Jump +10'}), {})


CORPUS_BLOCK = (
    'CORPUS\n'
    '\n'
    'A test intro line.\n'
    'Features\n'
    '\n'
    'd8 Hit Dice.\n'
    '\n'
    'Traits\n'
    '\n'
    'Low-light vision.\n'
    '\n'
    'TEST BEAST\n'
    'Size/Type:\tMedium Animal\n'
    'Hit Dice:\t4d8+16 (34 hp)\n'
    'Initiative:\t+2\n'
    'Speed:\t60 ft. (12 squares)\n'
    'Armor Class:\t17 (+2 Dex, +5 natural), touch 12, flat-footed 15\n'
    'Base Attack/Grapple:\t+3/+7\n'
    'Attack:\tTalons +7 melee (1d8+4)\n'
    'Full Attack:\tTalons +7 melee (1d8+4)\n'
    'Space/Reach:\t5 ft./5 ft.\n'
    'Special Attacks:\t—\n'
    'Special Qualities:\tLow-light vision\n'
    'Saves:\tFort +8, Ref +6, Will +2\n'
    'Abilities:\tStr 19, Dex 15, Con 19, Int 2, Wis 12, Cha 10\n'
    'Skills:\tHide +12, Jump +26\n'
    'Feats:\tRun, Track\n'
    'Environment:\tWarm forests\n'
    'Organization:\tSolitary\n'
    'Challenge Rating:\t3\n'
    'Treasure:\tNone\n'
    'Alignment:\tAlways neutral\n'
    'Advancement:\t5–8 HD (Medium)\n'
    'Level Adjustment:\t—\n'
)


class FakeMirrorTest(unittest.TestCase):
    """run_audit against a synthetic mirror directory: the corpus reader and
    the EXPECTED_DIFFS gate."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        comp = Path(self.tmp, '3.5 Compendium', 'Monsters')
        comp.mkdir(parents=True)
        corpus_path = Path(self.tmp, 'CORPUS.txt')
        corpus_path.write_text(CORPUS_BLOCK, encoding='utf-8')
        fields = srd_audit.corpus_blocks(str(corpus_path))['test-beast']
        rows = ['|  | Medium Animal | ', '|---|---|']
        rows += [f'| {label}: | {value} | ' for label, value in fields.items()
                 if label != 'Size/Type']
        Path(comp, '3.5 Monsters - T.md').write_text(
            '# Test Beast\n\n' + '\n'.join(rows) + '\n', encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_corpus_blocks_read_through_the_shared_parser(self):
        path = Path(self.tmp, 'CORPUS.txt')
        path.write_text(CORPUS_BLOCK, encoding='utf-8')
        blocks = srd_audit.corpus_blocks(str(path))
        self.assertIn('test-beast', blocks)
        self.assertEqual(blocks['test-beast']['Hit Dice'], '4d8+16 (34 hp)')
        self.assertEqual(blocks['test-beast']['Armor Class'],
                         '17 (+2 Dex, +5 natural), touch 12, flat-footed 15')

    def test_a_matching_corpus_block_surfaces_no_pending_diffs(self):
        path = Path(self.tmp, 'CORPUS.txt')
        path.write_text(CORPUS_BLOCK, encoding='utf-8')
        report = srd_audit.run_audit(mirror_root=self.tmp, files=(str(path),))
        self.assertEqual(report['unmatched'][str(path)], [])
        self.assertEqual(report['diffs'][str(path)], {})
        self.assertEqual(report['matched'][str(path)], {'test-beast': 'Test Beast'})

    def test_expected_diffs_suppress_only_their_entry(self):
        theirs = {'Size/Type': 'Large Animal', 'Hit Dice': '4d8+16 (34 hp)'}
        mine = {'Size/Type': 'Medium Animal', 'Hit Dice': '4d8+16 (34 hp)'}
        with unittest.mock.patch.dict(srd_audit.EXPECTED_DIFFS, {
                ('test-beast', 'Size/Type'): 'test adjudication'}):
            pending = {label: value
                       for label, value in srd_audit.diff_block(theirs, mine).items()
                       if not srd_audit.EXPECTED_DIFFS.get(('test-beast', label))}
            self.assertEqual(pending, {})
            pending = {label: value for label, value in srd_audit.diff_block(
                {**theirs, 'Hit Dice': '4d8+4 (8 hp)'}, mine).items()
                if not srd_audit.EXPECTED_DIFFS.get(('test-beast', label))}
            self.assertEqual(sorted(pending), ['Hit Dice'])


@unittest.skipUnless(MIRROR_PRESENT, 'external SRD mirror not cloned')
class WholeCorpusTest(unittest.TestCase):
    """When the mirror is present, the report must hold together: the
    committed adjudications hold, and pending diffs stay structured —
    they are the adjudication work list, never silently swallowed."""

    @classmethod
    def setUpClass(cls):
        cls.report = srd_audit.run_audit()

    def test_the_mirror_was_found_and_every_file_reported(self):
        self.assertTrue(self.report['mirror'])
        for file_name in srd_audit.FILES:
            self.assertIn(file_name, self.report['matched'])

    def test_the_dinosaur_adjudications_hold(self):
        matched = self.report['matched']['ANIMALS.txt']
        self.assertIn('deinonychus', matched)
        self.assertIn('megaraptor', matched)
        pending = self.report['diffs']['ANIMALS.txt'].get('deinonychus', {})
        self.assertNotIn('Size/Type', pending)

    def test_the_fey_file_matches_completely(self):
        self.assertEqual(self.report['unmatched']['FEY.txt'], [])

    def test_pending_diffs_carry_both_sides(self):
        for file_name, blocks in self.report['diffs'].items():
            for block_id, diffs in blocks.items():
                for label, value in diffs.items():
                    self.assertIn(value['kind'], ('missing', 'extra', 'differs'),
                                  (file_name, block_id, label))
                    self.assertTrue(value['srd'] is not None or value['txt'] is not None,
                                    (file_name, block_id, label))


if __name__ == '__main__':
    unittest.main()
