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
        self.assertEqual(srd_audit._pipe_fields(section),
                         [([], {'Size/Type': 'Medium Animal',
                                'Hit Dice': '4d8+16 (34 hp)',
                                'Armor Class': '17 (+2 Dex, +5 natural), touch 12, flat-footed 15',
                                'Level Adjustment': '—'})])

    def test_escaped_pipes_inside_wiki_links_survive_the_split(self):
        section = (
            '|  | Large Outsider (Evil, Extraplanar, Lawful) | \n'
            '|---|---|\n'
            '| Skills: | [[3.5 Skill List#Balance\\|Balance]] +10, [[3.5 Skill List#Hide\\|Hide]] +6; | \n'
            '| Feats: | [[3.5 Feat List#Dodge\\|Dodge]] , [[3.5 Feat List#Mobility\\|Mobility]] ; | \n'
        )
        self.assertEqual(srd_audit._pipe_fields(section),
                         [([], {'Size/Type': 'Large Outsider (Evil, Extraplanar, Lawful)',
                                'Skills': 'Balance +10, Hide +6;',
                                'Feats': 'Dodge , Mobility ;'})])

    def test_a_shared_family_table_yields_one_entry_per_name(self):
        # The compendium's elemental family tables: the name row carries one
        # creature per column and each value row carries one value per
        # creature, in the same cell positions as the names.
        section = (
            '| |Earth Elemental, Huge Huge Elemental (Earth, Extraplanar)| '
            '|Earth Elemental, Elder Huge Elemental (Earth, Extraplanar)|\n'
            '|---|---|---|---|\n'
            '|**Hit Dice:**|16d8+80 (152 hp)||24d8+120 (228 hp)|\n'
            '| Skills: | [[3.5 Skill List#Listen\\|Listen]] +10; | '
            '| [[3.5 Skill List#Listen\\|Listen]] +29; | \n'
        )
        entries = srd_audit._pipe_fields(section)
        self.assertEqual([names[0] for names, _ in entries],
                         ['Earth Elemental, Huge Huge Elemental (Earth, Extraplanar)',
                          'Earth Elemental, Elder Huge Elemental (Earth, Extraplanar)'])
        self.assertEqual(entries[0][1]['Hit Dice'], '16d8+80 (152 hp)')
        self.assertEqual(entries[0][1]['Skills'], 'Listen +10;')
        self.assertEqual(entries[1][1]['Hit Dice'], '24d8+120 (228 hp)')

    def test_a_non_size_name_row_names_a_shared_table(self):
        section = '|  | Just a note | \n|---|---|\n| Speed: | 50 ft. | \n'
        entries = srd_audit._pipe_fields(section)
        self.assertEqual(entries, [(['Just a note'], {'Speed': '50 ft.'})])


class SharedTableTest(unittest.TestCase):
    """The compendium family tables: names and values share cell positions,
    a follow-up empty-label row carries per-column Size/Type, and a value
    that wraps joins the row above."""

    def test_per_column_size_type_row_under_a_family_name_row(self):
        section = (
            '| |Hound Archon| |Hound Archon Hero, 11th-Level Paladin|\n'
            '|---|---|---|---|\n'
            '|  | Medium Outsider (Archon, Extraplanar, Good, Lawful) '
            '| Medium Outsider (Archon, Extraplanar, Good, Lawful) |\n'
            '| Hit Dice: | 6d8+6 (33 hp) | | 6d8+18 (51 hp) |\n'
        )
        entries = srd_audit._pipe_fields(section)
        self.assertEqual(len(entries), 2)
        names, fields = entries[0]
        self.assertEqual(names[0], 'Hound Archon')
        self.assertEqual(fields['Size/Type'], 'Medium Outsider (Archon, Extraplanar, Good, Lawful)')
        self.assertEqual(fields['Hit Dice'], '6d8+6 (33 hp)')
        self.assertEqual(entries[1][0][0], 'Hound Archon Hero, 11th-Level Paladin')

    def test_a_wrapped_value_joins_the_row_above(self):
        section = (
            '|  | Medium Outsider (Chaotic, |\n'
            '|---|---|\n'
            '|  | Extraplanar, Good) |\n'
            '| Hit Dice: | 10d8+20 (65 hp) |\n'
        )
        entries = srd_audit._pipe_fields(section)
        self.assertEqual(entries, [([], {'Size/Type': 'Medium Outsider (Chaotic, Extraplanar, Good)',
                                         'Hit Dice': '10d8+20 (65 hp)'})])

    def test_a_family_name_row_after_a_table_is_not_a_wrap_tail(self):
        # The huge/greater/elder name row follows the small/medium/large
        # table's last wrapped-looking value; it opens a new table, never
        # appends to it.
        section = (
            '| |Earth Elemental, Small Small Elemental (Earth, Extraplanar)| '
            '|Earth Elemental, Medium Medium Elemental (Earth, Extraplanar)|\n'
            '|---|---|---|---|\n'
            '|**Hit Dice:**|2d8+2 (11 hp)||4d8+12 (30 hp)|\n'
            '| |Earth Elemental, Huge Huge Elemental (Earth, Extraplanar)| '
            '|Earth Elemental, Elder Huge Elemental (Earth, Extraplanar)|\n'
            '|---|---|---|---|\n'
            '|**Hit Dice:**|16d8+80 (152 hp)||24d8+120 (228 hp)|\n'
        )
        entries = srd_audit._pipe_fields(section)
        self.assertEqual(len(entries), 4)
        self.assertEqual(entries[0][1]['Hit Dice'], '2d8+2 (11 hp)')
        self.assertEqual(entries[2][1]['Hit Dice'], '16d8+80 (152 hp)')

    def test_placeholder_cells_are_dropped(self):
        # The broken shared tables carry rows whose value is just the
        # label again ('Feats:' under Feats); a placeholder is an absence.
        self.assertEqual(srd_audit._real_fields({'Feats': 'Feats:',
                                                 'Hit Dice': '1d8'}),
                         {'Hit Dice': '1d8'})


class MirrorPriorityTest(unittest.TestCase):
    """Multiple mirror trees render the same monster; the index keeps the
    best-ranked source (MIRROR_GLOBS order) and, within one source, the
    fullest rendering."""

    def test_better_rank_wins_and_fullest_wins_within_a_rank(self):
        index = {}
        srd_audit._keep(index, 'Beast', {'Hit Dice': '1d8', 'Speed': '30 ft.'}, 1)
        # A better-ranked (earlier-glob) source replaces even a thinner
        # rendering of the same key.
        srd_audit._keep(index, 'Beast', {'Hit Dice': '2d8'}, 0)
        fields, rank = index['Beast']
        self.assertEqual((rank, fields), (0, {'Hit Dice': '2d8'}))
        # Within one rank, the fullest rendering wins.
        srd_audit._keep(index, 'Beast', {'Hit Dice': '2d8', 'Speed': '30 ft.'}, 0)
        fields, rank = index['Beast']
        self.assertEqual((rank, fields['Speed']), (0, '30 ft.'))


class MatcherTiebreakTest(unittest.TestCase):
    """A stub rendering (a truncated mirror table that kept only
    Size/Type, or a placeholder Feats cell) must never beat a whole one."""

    def test_the_fullest_block_wins_over_the_stub(self):
        index = {
            'Beast': ({'Size/Type': 'Medium Humanoid'}, 0),
            'Beast :: Beast': ({'Size/Type': 'Medium Humanoid',
                                'Hit Dice': '1d8', 'Speed': '30 ft.'}, 1),
        }
        key, fields = srd_audit._find_block(index, 'Beast')
        self.assertEqual(key, 'Beast :: Beast')
        self.assertEqual(fields['Hit Dice'], '1d8')

    def test_rank_breaks_ties_when_completeness_matches(self):
        index = {
            'Beast': ({'Hit Dice': '2d8', 'Speed': 'broken value'}, 0),
            'Beast :: Beast': ({'Hit Dice': '2d8', 'Speed': '30 ft.'}, 1),
        }
        key, _fields = srd_audit._find_block(index, 'Beast')
        self.assertEqual(key, 'Beast')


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
        diffs = srd_audit.diff_block({'Hit Dice': '1d8'}, {'Hit Dice': '1d8', 'Environment': 'Any land'})
        self.assertEqual(diffs['Environment'], {'srd': None, 'txt': 'Any land', 'kind': 'extra'})
        diffs = srd_audit.diff_block({'Hit Dice': '1d8', 'Alignment': 'Always neutral'},
                                     {'Hit Dice': '1d8'})
        self.assertEqual(diffs['Alignment']['kind'], 'missing')

    def test_layout_class_extra_labels_are_exempt(self):
        # Treasure/Alignment/Size/Type rows the 3.5-era table layout puts
        # where the mirror does not carry them are exempt as a class — but
        # only on the extra side; when both sides carry the label, a
        # differing value still surfaces.
        corpus = {'Hit Dice': '1d8'}
        self.assertEqual(srd_audit.diff_block(corpus,
                                              dict(corpus, Treasure='None', Alignment='Usually neutral')), {})
        diffs = srd_audit.diff_block(dict(corpus, Treasure='None'),
                                     dict(corpus, Treasure='Double standard'))
        self.assertEqual(diffs['Treasure']['kind'], 'differs')

    def test_empty_corpus_rows_are_not_missing(self):
        # The epic tables label rows they leave empty ('Grapple:' with no
        # value); an empty corpus cell is not a loss against the mirror.
        self.assertEqual(srd_audit.diff_block({'Hit Dice': '1d8', 'Grapple': ''},
                                              {'Hit Dice': '1d8'}), {})

    def test_epic_feats_merged_into_the_feats_line_is_not_a_loss(self):
        corpus = {'Hit Dice': '1d8', 'Epic Feats': 'Dire Charge, Superior Initiative'}
        self.assertEqual(srd_audit.diff_block(corpus, {'Hit Dice': '1d8',
                                                       'Feats': 'Alertness, Dire Charge, Superior Initiative'}), {})
        # A feat the corpus lacks still surfaces.
        diffs = srd_audit.diff_block(corpus, {'Hit Dice': '1d8', 'Feats': 'Alertness'})
        self.assertEqual(diffs['Epic Feats']['kind'], 'missing')

    def test_the_mirror_missing_touch_comma_is_cosmetic(self):
        self.assertEqual(srd_audit.diff_block({'Armor Class': '27 (+19 natural), touch 8'},
                                              {'Armor Class': '27 (+19 natural) touch 8'}), {})

    def test_ascii_hyphens_and_en_em_dashes_are_one_character_class(self):
        self.assertEqual(srd_audit.diff_block({'Armor Class': '18 (–2 size, –1 Dex)'}, {'Armor Class': '18 (-2 size, -1 Dex)'}), {})
        self.assertEqual(srd_audit.diff_block({'Advancement': '17–20 HD (Huge)'}, {'Advancement': '17-20 HD (Huge)'}), {})
        self.assertEqual(srd_audit.diff_block({'Level Adjustment': '—'}, {'Level Adjustment': '-'}), {})

    def test_letter_case_alone_is_cosmetic(self):
        self.assertEqual(srd_audit.diff_block({'Attack': 'Short sword +6 melee'},
                                              {'Attack': 'Short Sword +6 melee'}), {})

    def test_hyphenation_and_spacing_alone_are_cosmetic(self):
        self.assertEqual(srd_audit.diff_block({'Special Qualities': 'low-light vision'},
                                              {'Special Qualities': 'lowlight vision'}), {})
        self.assertEqual(srd_audit.diff_block({'Space/Reach': '10 ft./10 ft.'},
                                              {'Space/Reach': '10 ft./ 10 ft.'}), {})
        self.assertEqual(srd_audit.diff_block({'Armor Class': '24, or 14'},
                                              {'Armor Class': '24,or 14'}), {})

    def test_reordered_melee_tags_match_but_drops_and_dupes_do_not(self):
        self.assertEqual(srd_audit.diff_block({'Attack': 'Hoof +17 melee (3d6+6)'},
                                              {'Attack': 'Hoof +17 (3d6+6) melee'}), {})
        self.assertNotEqual(srd_audit.diff_block({'Attack': 'bite +20 melee (2d6+9)'},
                                                 {'Attack': 'bite +21 melee (2d6+9)'}), {})
        self.assertNotEqual(
            srd_audit.diff_block(
                {'Special Qualities': 'mindless, see in darkness'},
                {'Special Qualities': 'mindless, mindless, see in darkness'}), {})

    def test_parenthesized_subtype_lists_compare_as_subsets(self):
        self.assertEqual(srd_audit.diff_block({'Size/Type': 'Medium Outsider (Chaotic, Extraplanar, Evil)'},
                                              {'Size/Type': 'Medium Outsider (Chaotic, Evil)'}), {})
        self.assertNotEqual(srd_audit.diff_block({'Size/Type': 'Medium Outsider (Chaotic, Extraplanar, Evil)'},
                                                 {'Size/Type': 'Large Outsider (Chaotic, Evil)'}), {})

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
        fields = srd_audit.corpus_blocks(str(corpus_path))['test-beast']['fields']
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
        self.assertEqual(blocks['test-beast']['name'], 'Test Beast')
        self.assertEqual(blocks['test-beast']['fields']['Hit Dice'], '4d8+16 (34 hp)')
        self.assertEqual(blocks['test-beast']['fields']['Armor Class'],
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

    def test_every_block_is_matched_or_recorded_absent(self):
        # No corpus block may fall out of the report silently: the SRD
        # cross-audit either matched it or carries a greppable absence
        # reason (see SRD_ABSENT for the crysmal precedent).
        from tools.srd_audit import corpus_blocks, mount_sheet_blocks, SRD_ABSENT
        for file_name in srd_audit.FILES:
            reader = (mount_sheet_blocks if file_name in srd_audit.MOUNT_SHEET_FILES
                      else corpus_blocks)
            missing = (set(reader(file_name))
                       - set(self.report['matched'][file_name])
                       - set(self.report['absent'].get(file_name, {})))
            self.assertEqual(missing, set(), file_name)

    def test_the_committed_batch_is_fully_adjudicated(self):
        # The 2026-12-05 intake batch closed with --check exit 0: every
        # block matched (crysmal recorded absent) and every diff either
        # fixed in the TXT or adjudicated into EXPECTED_DIFFS. New intake
        # reopens this test — that failure IS the work list; adjudicate
        # per the protocol in the srd_audit module docstring.
        for file_name in srd_audit.FILES:
            self.assertEqual(self.report['diffs'][file_name], {}, file_name)
            self.assertEqual(self.report['unmatched'][file_name], [], file_name)


if __name__ == '__main__':
    unittest.main()
