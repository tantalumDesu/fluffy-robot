"""UNUSUAL MOUNTS.txt: the DM's mount sheets, typed for the mount flows.

The sheets use a label + indented-value format (see `pack_animals.beasts`,
`unusual_mounts=True`); the unicorn and the celestial charger joined the
griffon/pegasus/eagle/owl/wasp/spider set as the SRD's Large Magical Beasts.
Every pin here is verified against the sheet itself and the SRD cross-audit
(the file is in the audit's FILES and `--check` closes only with every diff
adjudicated). The records land in `companions.creaturesById` with the
mount + paladin-mount role flags (DM approval per the campaign ruling) and
resolve the summon lists' unicorn entries.
"""
import os
import unittest

from pathlib import Path

try:
    from .core_cache import load_core
    from .mounted import mount_candidates
    from .summon_creatures import resolve_summon_entry
    from . import srd_audit
except ImportError:  # bare-import fallback
    from core_cache import load_core
    from mounted import mount_candidates
    from summon_creatures import resolve_summon_entry
    import srd_audit

CORE = load_core()
COMPANIONS = CORE['companions']

MIRROR_PRESENT = Path(srd_audit.DEFAULT_MIRROR).is_dir()


class CatalogShapeTest(unittest.TestCase):
    """The eight mount sheets, typed into creaturesById as ordinary mounts."""

    @classmethod
    def setUpClass(cls):
        cls.creatures = COMPANIONS['creaturesById']

    def test_the_eight_mount_sheets(self):
        ids = ('griffon', 'pegasus', 'eagle-giant', 'owl-giant', 'giant-wasp',
               'monstrous-spider-large', 'unicorn', 'celestial-charger')
        for creature_id in ids:
            record = self.creatures[creature_id]
            self.assertEqual(record['role'], 'ordinary-mount', creature_id)
            self.assertIn('statBlockText', record, creature_id)
        for creature_id in ('griffon', 'pegasus', 'eagle-giant', 'owl-giant'):
            self.assertIn('combatRidingTraining', self.creatures[creature_id],
                          creature_id)
        # The vermin sheets carry no training prose (the giant wasp is not
        # mount-flagged), and the unicorn/celestial charger sheets carry no
        # training prose and no purchase prices: training and acquisition
        # are DM rulings, so both stay fail-closed rather than invented.
        self.assertNotIn('combatRidingTraining', self.creatures['giant-wasp'])
        self.assertNotIn('combatRidingTraining', self.creatures['unicorn'])
        self.assertNotIn('combatRidingTraining', self.creatures['celestial-charger'])
        for record in COMPANIONS['unusualMountPurchasesById'].values():
            self.assertNotEqual(record['creatureId'], 'unicorn')
            self.assertNotEqual(record['creatureId'], 'celestial-charger')

    def test_mount_and_paladin_flags_with_dm_approval(self):
        # CREATURE ROLES.txt flags both like the griffon and pegasus: mount
        # eligibility plus the campaign ruling's DM-approved paladin path.
        for creature_id in ('unicorn', 'celestial-charger'):
            record = self.creatures[creature_id]
            self.assertEqual(record['roleFlags'], ['mount', 'paladin-mount'],
                             creature_id)
            self.assertTrue(record['paladinMountRequiresApproval'], creature_id)

    def test_the_unicorn_sheet(self):
        unicorn = self.creatures['unicorn']
        self.assertEqual(unicorn['classification'], 'Large Magical Beast — CR 3')
        self.assertEqual((unicorn['sizeId'], unicorn['hitPoints']), ('large', 42))
        self.assertEqual((unicorn['baseAttackBonus'], unicorn['grappleBonus']),
                         (4, 13))
        self.assertEqual(unicorn['saves'], dict(fort=9, ref=7, will=6))
        self.assertEqual(unicorn['abilityScores'],
                         dict(str=20, dex=17, con=21, int=10, wis=21, cha=24))
        self.assertEqual(unicorn['featNames'], ['Alertness', 'Skill Focus (Survival)'])
        self.assertEqual(unicorn['skillText'],
                         'Jump +21, Listen +11, Move Silently +9, Spot +11, Survival +8*')
        self.assertNotIn('flight', unicorn)

    def test_the_celestial_charger_sheet(self):
        charger = self.creatures['celestial-charger']
        self.assertEqual(charger['classification'], 'Large Magical Beast — CR 13')
        self.assertEqual((charger['sizeId'], charger['hitPoints']), ('large', 155))
        self.assertEqual((charger['baseAttackBonus'], charger['grappleBonus']),
                         (13, 24))
        self.assertEqual(charger['saves'], dict(fort=16, ref=12, will=15))
        self.assertEqual(charger['abilityScores'],
                         dict(str=24, dex=18, con=20, int=13, wis=27, cha=22))
        self.assertEqual(charger['featNames'],
                         ['Alertness', 'Combat Casting', 'Extra Turning',
                          'Improved Turning', 'Run', 'Skill Focus (Survival)'])
        self.assertIn('Survival +15 (+17 aboveground)*', charger['skillText'])

    def test_the_saddle_family_is_the_standard_quadruped(self):
        # Both are horse-shaped non-flying quadrupeds: a standard (military)
        # saddle family, bespoke barding, and DM suitability review like the
        # griffon and pegasus.
        for creature_id in ('unicorn', 'celestial-charger'):
            profile = self.creatures[creature_id]['mountProfile']
            self.assertEqual(profile['saddleFamily'], 'standard', creature_id)
            self.assertTrue(profile['requiresBespokeBarding'], creature_id)
            self.assertEqual(profile['suitability'], 'needs-review', creature_id)


class MountCandidatesTest(unittest.TestCase):
    """The mount playbook lists both with the size gate and the paladin
    mode; neither carries a purchase price, so acquisition stays DM-only."""

    @classmethod
    def setUpClass(cls):
        cls.candidates = mount_candidates(CORE, {'classLevels': {'paladin': 0}},
                                          rider_size_id='medium')

    def test_both_appear_with_the_size_gate(self):
        for creature_id in ('unicorn', 'celestial-charger'):
            candidate = self.candidates[creature_id]
            self.assertTrue(candidate['sizeEligible'], creature_id)
            self.assertEqual(candidate['sizeStepsOverRider'], 1, creature_id)

    def test_paladin_mode_requires_dm_approval(self):
        for creature_id in ('unicorn', 'celestial-charger'):
            modes = self.candidates[creature_id]['acquisitionModes']
            self.assertNotIn('purchase', modes, creature_id)
            paladin = modes['paladin-mount']
            self.assertTrue(paladin['dmApprovalRequired'], creature_id)
            self.assertTrue(paladin['profileTyped'], creature_id)
            self.assertFalse(paladin['paladinLevelSufficient'], creature_id)


class SummonResolutionTest(unittest.TestCase):
    """The summon lists carry the unicorn with the bracketed good-caller
    marker and the charger as the group's member; both resolve."""

    def test_the_bracketed_unicorn_entry_resolves(self):
        option = resolve_summon_entry(CORE, 'Unicorn [CG]')['options'][0]
        self.assertEqual((option['registry'], option['creatureId'], option['templateId']),
                         ('creaturesById', 'unicorn', None))

    def test_the_charger_entry_resolves_through_its_alias(self):
        option = resolve_summon_entry(CORE, 'Unicorn, celestial charger')['options'][0]
        self.assertEqual((option['registry'], option['creatureId'], option['templateId']),
                         ('creaturesById', 'celestial-charger', None))


@unittest.skipUnless(MIRROR_PRESENT, 'no SRD mirror cloned')
class SrdCrossAuditTest(unittest.TestCase):
    """The standing intake gate covers the mount sheets: every block matched
    against the mirror, every diff adjudicated."""

    def test_the_mount_sheets_are_fully_adjudicated(self):
        report = srd_audit.run_audit()
        self.assertEqual(report['unmatched']['UNUSUAL MOUNTS.txt'], [])
        self.assertEqual(report['diffs']['UNUSUAL MOUNTS.txt'], {})


if __name__ == '__main__':
    unittest.main()
