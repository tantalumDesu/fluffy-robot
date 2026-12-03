import json
import unittest
from pathlib import Path

from tools.character_advancement import minimum_xp
from tools.companion_sheet import project_creature
from tools.improved_familiars import check_improved_familiar
from tools.level_history import replay_level_history
from tools.mounted import mount_candidates, project_mount


class AnimalFollowersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads((Path(__file__).resolve().parents[1] / 'dnd-core.json').read_text())
        cls.track = next(r for r in cls.core['mechanics']['rules']
                         if r['id'] == 'character-advancement')['mechanic']

    def history(self, *classes):
        return replay_level_history(self.core, list(classes), xp=minimum_xp(len(classes), self.track))

    def riding_training(self, combat=False):
        return dict(purposeId='combat-riding' if combat else 'riding',
                    learnedTrickIds=['come', 'defend', 'down', 'guard', 'attack-all'] if combat
                    else ['come', 'defend', 'down', 'guard'], bonusTrickIds=[])

    def test_stat_block_improved_familiars_carry_typed_numbers(self):
        options = self.core['companions']['improvedFamiliarOptionsById']
        for key in ('worg', 'hippogriff', 'howler', 'winter-wolf'):
            entry = options[key]
            for field in ('abilityScores', 'saves', 'hitDiceText', 'hitPoints',
                          'baseAttackBonus', 'grappleBonus'):
                self.assertIn(field, entry, f'{key}.{field}')
        self.assertEqual(options['worg']['abilityScores']['str'], 17)
        self.assertEqual(options['worg']['saves'], dict(fort=6, ref=6, will=3))
        self.assertEqual(options['hippogriff']['carryingCapacity']['heavyLb'], 900)
        self.assertEqual(options['hippogriff']['landSpeedFt'], 50)

    def test_small_rider_can_ride_a_worg(self):
        # Canon (MM-verified Medium worg): a gnome or goblin rides at one size
        # step; a Medium rider does not fit.
        worg = self.core['companions']['improvedFamiliarOptionsById']['worg']
        training = self.riding_training()
        gnome = project_mount(self.core, worg, rider_size_id='small', rider_weight_lb=80,
                              training=training)
        self.assertEqual(gnome['status'], 'ready')
        self.assertEqual(gnome['mountSizeSteps'], 1)
        human = project_mount(self.core, worg, rider_size_id='medium', rider_weight_lb=180,
                              training=training)
        self.assertIn('Mount must be larger than its rider', human['blockedReasons'])

    def test_hippogriff_familiar_serves_as_mount_end_to_end(self):
        # The improved-familiar table gates the hippogriff on BAB +7 and caster 7;
        # a wizard 7/fighter 4 qualifies and the Large hippogriff can bear a rider.
        history = self.history(*(['wizard'] * 7 + ['fighter'] * 4))
        link = dict(instanceId='hip1', definitionId='hippogriff', acquiredByClassId='wizard',
                    acquisitionOptionId='hippogriff', training=self.riding_training())
        sheet = project_creature(self.core, history, link, master_max_hp=88)
        self.assertEqual(sheet['role'], 'familiar')
        self.assertEqual(sheet['abilityScores']['str'], 18)
        saddle = dict(itemId='gear:saddle-exotic-military', sizeId='large')
        projection = project_mount(self.core, self.core['companions']['improvedFamiliarOptionsById']['hippogriff'],
                                   creature_sheet=sheet, rider_size_id='medium', rider_weight_lb=180,
                                   training=link['training'], saddle=saddle)
        self.assertEqual(projection['status'], 'ready')
        self.assertEqual(projection['mountSizeSteps'], 1)
        self.assertEqual(projection['blockedReasons'], [])
        # The repo's hippogriff block lists no fly speed; the sheet says so, not a guess.
        self.assertEqual(projection['flightStatus'], 'available')

    def test_worg_improved_familiar_eligibility_gates(self):
        snapshot = dict(feats=[dict(featId='improved-familiar', choices={})], canAcquireFamiliar=True,
                        effectiveArcaneCasterLevel=7, baseAttackBonus=3, alignmentId='N')
        self.assertEqual(check_improved_familiar(self.core, 'worg', snapshot)['status'], 'eligible')
        low = dict(snapshot, effectiveArcaneCasterLevel=2)
        self.assertEqual(check_improved_familiar(self.core, 'worg', low)['status'], 'ineligible')
        evil_master = dict(snapshot, alignmentId='LG')
        self.assertEqual(check_improved_familiar(self.core, 'worg', evil_master)['status'], 'ineligible')
        low_bab = dict(snapshot, baseAttackBonus=6, effectiveArcaneCasterLevel=7)
        self.assertEqual(check_improved_familiar(self.core, 'hippogriff', low_bab)['status'], 'ineligible')
        qualified = dict(snapshot, effectiveArcaneCasterLevel=7, baseAttackBonus=7)
        self.assertEqual(check_improved_familiar(self.core, 'hippogriff', qualified)['status'], 'eligible')

    def test_alternative_paladin_mounts_project_with_table_confirmation(self):
        history = self.history(*(['paladin'] * 10))
        for creature, expected_bab in (('griffon', 8), ('pegasus', 6), ('hippogriff', 5)):
            link = dict(instanceId='mnt', definitionId=creature, acquiredByClassId='paladin',
                        dmConfirmedSpecialMount=True, training=self.riding_training(combat=True))
            sheet = project_creature(self.core, history, link, master_max_hp=90)
            self.assertEqual(sheet['role'], 'special-mount', creature)
            self.assertEqual(sheet['baseAttackBonus'], expected_bab, creature)
        link = dict(instanceId='mnt', definitionId='griffon', acquiredByClassId='paladin',
                    training=self.riding_training(combat=True))
        with self.assertRaisesRegex(ValueError, 'nonstandard'):
            project_creature(self.core, history, link)

    def test_companion_paladin_mounts_keep_working(self):
        history = self.history(*(['paladin'] * 10))
        for creature in ('dog-riding', 'horse-light', 'shark-large'):
            link = dict(instanceId='mnt', definitionId=creature, acquiredByClassId='paladin',
                        dmConfirmedSpecialMount=True, training=self.riding_training(combat=True))
            sheet = project_creature(self.core, history, link)
            self.assertEqual(sheet['role'], 'special-mount', creature)

    def test_mount_candidates_list_acquisition_modes(self):
        history = self.history(*(['paladin'] * 10))
        candidates = mount_candidates(self.core, history, rider_size_id='medium')
        griffon = candidates['griffon']
        self.assertEqual(griffon['sizeEligible'], True)
        self.assertEqual(sorted(griffon['acquisitionModes']), ['paladin-mount', 'purchase'])
        paladin = griffon['acquisitionModes']['paladin-mount']
        self.assertTrue(paladin['dmApprovalRequired'])
        self.assertTrue(paladin['paladinLevelSufficient'])
        warpony = candidates['warpony']['acquisitionModes']
        self.assertFalse(warpony['paladin-mount']['dmApprovalRequired'])
        trained = warpony['purchase'][0]
        self.assertEqual(trained['purchaseItemId'], 'gear:warpony')
        self.assertEqual(trained['trainingPurposeId'], 'combat-riding')
        # A creature smaller than the rider is listed but size-blocked.
        hawk = candidates['hawk']
        self.assertEqual(hawk['sizeEligible'], False)
        # Improved-familiar mounts gate on the arcane snapshot when it is supplied.
        snapshot = dict(feats=[dict(featId='improved-familiar', choices={})], canAcquireFamiliar=True,
                        effectiveArcaneCasterLevel=7, baseAttackBonus=3, alignmentId='N')
        wizard_history = self.history(*(['wizard'] * 7))
        candidates = mount_candidates(self.core, wizard_history, rider_size_id='medium',
                                      arcane_snapshot=snapshot)
        worg = candidates['worg']['acquisitionModes']['improved-familiar']
        self.assertEqual(worg['status'], 'eligible')
        self.assertEqual(worg['minimumEffectiveArcaneCasterLevel'], 3)

    def test_new_paladin_candidate_requires_approval_and_defers_advancement(self):
        history = self.history(*(['paladin'] * 5))
        options = mount_candidates(self.core, history, rider_size_id='small')
        candidate = options['worg']['acquisitionModes']['paladin-mount']
        self.assertTrue(candidate['dmApprovalRequired'])
        self.assertTrue(candidate['advancementNeedsReview'])
        link = dict(instanceId='worg', definitionId='worg', acquiredByClassId='paladin')
        with self.assertRaisesRegex(ValueError, 'Confirm'):
            project_creature(self.core, history, link)
        sheet = project_creature(self.core, history, dict(link, dmConfirmedSpecialMount=True))
        self.assertEqual(sheet['role'], 'special-mount')
        self.assertTrue(sheet['advancementInactive'])
        self.assertTrue(sheet['paladinMountAdvancementNeedsReview'])
        self.assertNotIn('bonusHitDice', sheet)

    def test_unusual_mount_purchase_catalog_matches_source(self):
        purchases = self.core['companions']['unusualMountPurchasesById']
        self.assertEqual(purchases['griffon-egg']['priceCp'], 350000)
        self.assertEqual(purchases['griffon-young']['priceCp'], 700000)
        self.assertEqual(purchases['griffon-egg']['trainerFeeCp'], 150000)
        self.assertEqual(purchases['pegasus-egg']['priceCp'], 200000)
        self.assertEqual(purchases['pegasus-young']['priceCp'], 300000)
        self.assertEqual(purchases['owl-giant-egg']['priceCp'], 250000)
        self.assertEqual(purchases['owl-giant-young']['priceCp'], 400000)
        self.assertEqual(purchases['eagle-giant-egg']['priceCp'], 250000)
        self.assertEqual(purchases['eagle-giant-young']['priceCp'], 400000)
        self.assertEqual(purchases['eagle-giant-egg']['trainerFeeCp'], 100000)
        self.assertTrue(purchases['eagle-giant-egg']['requiresFriendly'])
        self.assertEqual(purchases['hippogriff-egg']['priceCp'], 200000)
        self.assertEqual(purchases['hippogriff-young']['trainerFeeCp'], 100000)
        for record in purchases.values():
            self.assertEqual(record['trainingDc'], 25, record['id'])
            self.assertEqual(record['trainingWeeks'], 6, record['id'])
        # The friendly-attitude requirement is per creature: stated for griffon,
        # pegasus, and giant owl, not for the hippogriff.
        for key in ('griffon-egg', 'pegasus-young', 'owl-giant-egg'):
            self.assertTrue(purchases[key]['requiresFriendly'], key)
        self.assertFalse(purchases['hippogriff-egg']['requiresFriendly'])
        # Canon restriction: a pegasus serves a good or neutral master.
        self.assertEqual(purchases['pegasus-egg']['masterMoralAxes'], ['good', 'neutral'])
        self.assertNotIn('masterMoralAxes', purchases['griffon-egg'])


if __name__ == '__main__':
    unittest.main()
