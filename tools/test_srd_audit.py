"""The stat-block corpus audit's tests: the shared parsers on synthetic
fixtures and the structural intake gate over the repository's own corpus.
The former SRD-mirror cross-audit is retired (CANON-AUDIT.md); no test
needs an external clone."""
import json
import shutil
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

try:
    from . import srd_audit
except ImportError:  # bare-import fallback
    import srd_audit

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


class CorpusParseTest(unittest.TestCase):
    """corpus_blocks reads a synthetic tab-label file through the shared
    fail-closed parser."""

    def test_the_fixture_block_parses_with_its_fields(self):
        tmp = tempfile.mkdtemp()
        try:
            path = Path(tmp, 'CORPUS.txt')
            path.write_text(CORPUS_BLOCK, encoding='utf-8')
            blocks = srd_audit.corpus_blocks(str(path))
            self.assertIn('test-beast', blocks)
            self.assertEqual(blocks['test-beast']['name'], 'Test Beast')
            self.assertEqual(blocks['test-beast']['fields']['Hit Dice'], '4d8+16 (34 hp)')
            self.assertEqual(blocks['test-beast']['fields']['Armor Class'],
                             '17 (+2 Dex, +5 natural), touch 12, flat-footed 15')
        finally:
            shutil.rmtree(tmp)


class RealCorpusIntakeTest(unittest.TestCase):
    """The standing structural gate over the repository's own corpus — the
    re-tooled whole-corpus audit, self-contained."""

    def test_every_covered_file_parses(self):
        report = srd_audit.run_audit()
        self.assertEqual(set(report), set(srd_audit.FILES))
        for file_name, entry in report.items():
            self.assertIn('blocks', entry, f'{file_name}: {entry}')
            self.assertNotIn('error', entry, f'{file_name}: {entry}')

    def test_the_corpus_holds_over_a_hundred_blocks(self):
        report = srd_audit.run_audit()
        self.assertGreater(sum(entry['blocks'] for entry in report.values()), 100)

    def test_the_ox_sheet_parses_like_the_rest(self):
        blocks = srd_audit.mount_sheet_blocks('BEASTS OF BURDEN.txt')
        self.assertIn('ox', blocks)
        self.assertIn('Size/Type', blocks['ox']['fields'])

    def test_the_warpony_resolves_through_its_alias(self):
        blocks = srd_audit.mount_sheet_blocks('WAR MOUNTS.txt')
        self.assertEqual(blocks['warpony']['alternateName'], 'Pony, War')

    def test_every_statblock_block_carries_its_size_type(self):
        for file_name in ('ELEMENTALS.txt', 'OUTSIDERS.txt', 'ANIMALS.txt',
                          'FEY.txt', 'VERMIN.txt'):
            for block_id, entry in srd_audit.corpus_blocks(file_name).items():
                self.assertIn('Size/Type', entry['fields'], f'{file_name}: {block_id}')


class IntakeGateTest(unittest.TestCase):
    """A file the parsers cannot read is the gate's finding; --check exits 1."""

    BAD_BLOCK = ('BROKEN\n'
                 '\n'
                 'TEST BEAST\n'
                 'Size/Type:\tMedium Animal\n'
                 'A line the parser has never seen\n')

    def _broken_file(self):
        tmp = tempfile.mkdtemp()
        path = Path(tmp, 'BROKEN.txt')
        path.write_text(self.BAD_BLOCK, encoding='utf-8')
        return tmp, str(path)

    def test_an_unreadable_file_is_reported_as_the_work_list(self):
        tmp, path = self._broken_file()
        try:
            report = srd_audit.run_audit(files=(path,))
            self.assertIn('error', report[path])
        finally:
            shutil.rmtree(tmp)

    def test_an_empty_file_is_a_finding(self):
        tmp = tempfile.mkdtemp()
        try:
            path = Path(tmp, 'EMPTY.txt')
            path.write_text('', encoding='utf-8')
            report = srd_audit.run_audit(files=(str(path),))
            self.assertIn('No stat blocks found', report[str(path)]['error'])
        finally:
            shutil.rmtree(tmp)

    def test_the_check_gate_exits_clean_on_the_real_corpus(self):
        out = StringIO()
        with redirect_stdout(out):
            code = srd_audit.main(['--check'])
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertEqual(set(report), set(srd_audit.FILES))

    def test_the_check_gate_exits_one_when_a_file_reports_an_error(self):
        with unittest.mock.patch.object(srd_audit, 'run_audit',
                return_value={'BROKEN.txt': {'error': 'ValueError: Unrecognized stat line'}}):
            out = StringIO()
            with redirect_stdout(out):
                code = srd_audit.main(['--check'])
        self.assertEqual(code, 1)


if __name__ == '__main__':
    unittest.main()
