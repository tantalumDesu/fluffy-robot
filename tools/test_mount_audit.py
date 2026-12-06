"""The mount-system audit (tools/mount_audit.py): internal coherence of the
beast/mount sheets, role flags, acquisition paths, and the paladin mount
service on the organized core — plus the SRD gate's coverage of the beast
sheets (BEASTS OF BURDEN.txt, WAR MOUNTS.txt, UNUSUAL MOUNTS.txt).

The audit is fail closed: the census re-derives the sheets' numbers, and the
intended fail-closed gaps (saddlebag capacity, barding size coverage, DM-only
acquisition) are recorded gaps with reasons, never silent absences.
"""
import copy
import unittest

from io import StringIO
from contextlib import redirect_stdout

try:
    from . import mount_audit
    from .core_cache import load_core
    from . import srd_audit
except ImportError:  # bare-import fallback
    import mount_audit
    from core_cache import load_core
    import srd_audit


def _run_check():
    out = StringIO()
    with redirect_stdout(out):
        code = mount_audit.main(['--check'])
    return code, mount_audit.run_audit()


class MountAuditTest(unittest.TestCase):
    """The committed batch is internally coherent: zero contradictions, and
    the fail-closed gaps are exactly the recorded ones."""

    @classmethod
    def setUpClass(cls):
        cls.report = mount_audit.run_audit()

    def test_zero_contradictions(self):
        self.assertEqual(self.report['totals']['contradictions'], 0,
                         self.report['contradictionFindings'] if 'contradictionFindings'
                         in self.report else self.report)

    def test_every_check_is_reported(self):
        self.assertEqual([check['id'] for check in self.report['checks']],
                         [check_id for check_id, _title, _fn in mount_audit.CHECKS])
        for check in self.report['checks']:
            self.assertIn(check['status'], ('ok', 'findings'), check['id'])

    def test_every_flagged_mount_carries_typed_capacity(self):
        # The SRD derivation is typed for every mount-flagged creature, so
        # the custody rule always has a load to work with; the only capacity
        # findings left are the two official prose quirks (heavy/light horse
        # print the row one Strength below their own stat block).
        capacity = [finding for check in self.report['checks']
                    for finding in check['findings']
                    if finding['kind'] == 'gap' and 'horse' in finding['detail']]
        self.assertEqual(sorted(finding.split(':')[0] for finding in
                                (f['detail'] for f in capacity)),
                         ['horse-heavy', 'horse-light'])
        for creature_id in ('unicorn', 'celestial-charger', 'elephant', 'wolf', 'hawk'):
            record = load_core()['companions']['creaturesById'][creature_id]
            self.assertIn('derived', record['carryingCapacity'], creature_id)
        registry = load_core()['companions']['improvedFamiliarOptionsById']
        self.assertNotIn('derived', registry['hippogriff']['carryingCapacity'])
        self.assertNotIn('derived', registry['howler']['carryingCapacity'])

    def test_barding_gaps_are_the_three_unpriced_sizes(self):
        gaps = [finding['detail'] for check in self.report['checks']
                for finding in check['findings'] if finding['kind'] == 'gap']
        barding = [line for line in gaps if 'barding' in line]
        self.assertEqual({line.split()[0] for line in barding}, {'small', 'tiny', 'huge'})

    def test_check_exit_is_zero_on_the_committed_batch(self):
        code, report = _run_check()
        self.assertEqual(code, 0)
        self.assertEqual(report['totals']['contradictions'], 0)


class FailClosedCensusTest(unittest.TestCase):
    """The census fails closed: a corrupted sheet record surfaces as a
    contradiction, not silence."""

    def test_a_broken_bab_is_a_finding(self):
        # A deep copy: load_core serves the shared cached dict, and these
        # tests deliberately corrupt records.
        core = copy.deepcopy(load_core())
        unicorn = core['companions']['creaturesById']['unicorn']
        self.assertEqual(unicorn['baseAttackBonus'], 4)
        unicorn['baseAttackBonus'] = 5  # a magical beast's BAB is 1:1 on 4 HD
        findings = mount_audit.check_sheet_census(core)
        self.assertIn(('contradiction',
                       'unicorn: BAB 5 breaks its progression (expected 4 on 4 HD)'),
                      findings)

    def test_a_broken_grapple_is_a_finding(self):
        core = copy.deepcopy(load_core())
        griffon = core['companions']['creaturesById']['griffon']
        griffon['grappleBonus'] = 16  # +7 BAB, +4 Str, +4 Large = +15
        findings = mount_audit.check_sheet_census(core)
        self.assertIn(('contradiction',
                       'griffon: grapple 16 breaks the formula (expected 15)'),
                      findings)

    def test_the_charger_hybrid_progression_and_document_hp_hold(self):
        core = load_core()
        self.assertEqual(mount_audit.check_sheet_census(core), [])
        charger = core['companions']['creaturesById']['celestial-charger']
        # 8 magical-beast HD (1:1) + 7 cleric levels (3/4) = +13.
        self.assertEqual(charger['baseAttackBonus'], 13)
        # The official entry's own arithmetic rounds the d10 averages up:
        # 8x6 + 7x4.5 + 75 = 155.
        self.assertEqual(charger['hitPoints'], 155)
        self.assertIn('celestial-charger', mount_audit.EXPECTED_HP_EXCEPTIONS)


class PaladinApprovalSemanticsTest(unittest.TestCase):
    """CREATURE ROLES.txt: 'yes' is a default choice (no DM gate), 'approval'
    demands DM approval, and a plain mount row gains the paladin path with
    approval AND advancement review."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_default_choice_standard_mounts_are_not_approval_gated(self):
        for creature_id in ('warpony', 'warhorse-heavy'):
            record = self.core['companions']['creaturesById'][creature_id]
            self.assertIn('paladin-mount', record['roleFlags'], creature_id)
            self.assertFalse(record.get('paladinMountRequiresApproval'), creature_id)

    def test_approval_rows_are_gated(self):
        for creature_id in ('warhorse-light', 'griffon', 'pegasus',
                            'unicorn', 'celestial-charger'):
            record = self.core['companions']['creaturesById'][creature_id]
            self.assertIn('paladin-mount', record['roleFlags'], creature_id)
            self.assertTrue(record.get('paladinMountRequiresApproval'), creature_id)
            self.assertFalse(record.get('paladinMountAdvancementNeedsReview'),
                             creature_id)

    def test_plain_mount_rows_carry_both_flags(self):
        record = self.core['companions']['creaturesById']['monstrous-spider-large']
        self.assertIn('paladin-mount', record['roleFlags'])
        self.assertTrue(record['paladinMountRequiresApproval'])
        self.assertTrue(record['paladinMountAdvancementNeedsReview'])

    def test_the_service_constants(self):
        service = self.core['companions']['paladinMountService']
        self.assertEqual((service['minimumPaladinLevel'], service['callsPerDay'],
                          service['hoursPerPaladinLevel'], service['deathLockoutDays']),
                         (5, 1, 2, 30))


class BeastSheetGateTest(unittest.TestCase):
    """The structural intake gate covers the beast and war-mount sheets:
    every sheet parses through the shared fail-closed reader, aliases held."""

    def test_the_sheet_files_are_in_the_gate(self):
        for file_name in mount_audit.SHEET_FILES:
            self.assertIn(file_name, srd_audit.FILES)
            self.assertIn(file_name, srd_audit.MOUNT_SHEET_FILES)

    def test_the_beast_sheets_parse_clean(self):
        report = srd_audit.run_audit()
        for file_name in mount_audit.SHEET_FILES:
            self.assertIn('blocks', report[file_name], file_name)
            self.assertNotIn('error', report[file_name], file_name)

    def test_the_ox_sheet_parses_like_the_rest(self):
        blocks = srd_audit.mount_sheet_blocks('BEASTS OF BURDEN.txt')
        self.assertIn('ox', blocks)
        self.assertIn('Size/Type', blocks['ox']['fields'])

    def test_the_warpony_resolves_through_its_alias(self):
        blocks = srd_audit.mount_sheet_blocks('WAR MOUNTS.txt')
        self.assertEqual(blocks['warpony']['alternateName'], 'Pony, War')


class CapacityDerivationTest(unittest.TestCase):
    """The typed capacity records fail closed: derived records re-derive
    exactly, prose records cross-check with only the recorded official quirks
    excepted, and the limb-class table may not drift from the flagged set."""

    def _findings(self, core):
        return mount_audit.check_capacity_and_custody(core)

    def test_a_corrupted_derived_record_is_a_contradiction(self):
        core = copy.deepcopy(load_core())
        core['companions']['creaturesById']['elephant']['carryingCapacity']['heavyLb'] += 1
        self.assertIn(('contradiction',
                       'elephant: derived capacity 3200/6400/9601 does not re-derive from '
                       'Str 30 huge (expected 3200/6400/9600)'),
                      self._findings(core))

    def test_a_corrupted_drag_is_a_contradiction(self):
        core = copy.deepcopy(load_core())
        core['companions']['creaturesById']['wolf']['carryingCapacity']['dragLb'] = 1000
        self.assertIn(('contradiction',
                       'wolf: drag 1000 is not five times heavy (225)'),
                      self._findings(core))

    def test_a_corrupted_prose_record_without_an_exception_is_a_contradiction(self):
        core = copy.deepcopy(load_core())
        core['companions']['creaturesById']['mule']['carryingCapacity']['heavyLb'] = 691
        findings = self._findings(core)
        self.assertTrue(any(kind == 'contradiction' and 'mule: prose capacity '
                            '230/460/691 deviates from the SRD derivation' in detail
                            for kind, detail in findings), findings)

    def test_the_horse_quirks_stay_recorded_gaps(self):
        core = copy.deepcopy(load_core())
        findings = self._findings(core)
        for creature_id in ('horse-heavy', 'horse-light'):
            self.assertIn('gap', [kind for kind, detail in findings
                                  if detail.startswith(f'{creature_id}: ')],
                          f'{creature_id}: {findings}')

    def test_a_stale_limb_class_row_is_a_contradiction(self):
        core = copy.deepcopy(load_core())
        core['companions']['creaturesById']['wolf']['roleFlags'] = ['familiar']
        self.assertIn(('contradiction',
                       'limb-class row wolf is not a mount-flagged creature'),
                      self._findings(core))

    def test_an_untyped_flagged_mount_is_a_contradiction(self):
        core = copy.deepcopy(load_core())
        del core['companions']['creaturesById']['unicorn']['carryingCapacity']
        self.assertTrue(any(kind == 'contradiction' and detail.startswith(
            'unicorn: mount-flagged without typed carrying capacity')
            for kind, detail in self._findings(core)))


class TrainingPolicyTest(unittest.TestCase):
    """The purchase items carry the working-stock rule: war mounts train
    combat-riding, riding stock riding, working stock (donkey, mule, ox)
    nothing — purchase does not grant combat training."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_the_policy_holds(self):
        self.assertEqual(mount_audit.check_training_policy(self.core), [])

    def test_the_working_stock_items_are_untrained(self):
        for creature_id in ('donkey', 'mule', 'ox'):
            item = next(entry for entry in self.core['inventory']['itemsById'].values()
                        if entry.get('creatureId') == creature_id)
            self.assertIsNone(item.get('trainingPurposeId'), creature_id)


if __name__ == '__main__':
    unittest.main()
