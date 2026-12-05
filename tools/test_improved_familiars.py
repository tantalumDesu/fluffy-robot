import json
import unittest

from tools.feat_selection import check_feat_selection
from tools.improved_familiars import check_improved_familiar
from tools.core_cache import load_core
from tools.organize_core import PATH


class ImprovedFamiliarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_feat_and_acquisition_are_separate(self):
        feats = self.core['feats']['byId']
        self.assertEqual(check_feat_selection(feats, 'improved-familiar', {
            'feats': [], 'hasFamiliarAcquisitionAbility': True})['status'], 'eligible')
        facts = dict(feats=[{'featId': 'improved-familiar'}], canAcquireFamiliar=True,
                     effectiveArcaneCasterLevel=5, alignmentId='N', baseAttackBonus=5)

        def status(option='blink-dog', **updates):
            return check_improved_familiar(self.core, option, dict(facts, **updates))['status']

        self.assertEqual(status(), 'eligible')
        self.assertEqual(status(baseAttackBonus=4), 'ineligible')
        self.assertEqual(status(baseAttackBonus=None), 'needs-review')
        self.assertEqual(status(effectiveArcaneCasterLevel=4), 'ineligible')
        self.assertEqual(status(effectiveArcaneCasterLevel=None), 'needs-review')
        self.assertEqual(status(effectiveArcaneCasterLevel=7, classLevels={'sorcerer': 5}), 'eligible')
        self.assertEqual(status(alignmentId='CE'), 'ineligible')
        self.assertEqual(status(canAcquireFamiliar=False), 'ineligible')
        self.assertEqual(status('imp'), 'needs-review')
        self.assertEqual(status('fire-elemental-small', baseAttackBonus=None), 'eligible')

    def test_vargouille_excludes_kiss_and_retains_source(self):
        options = self.core['companions']['improvedFamiliarOptionsById']
        option = options['vargouille-without-kiss']
        self.assertEqual(option['excludedAbilityIds'], ['kiss'])
        self.assertIn('does not have Kiss', option['adjudicationText'])
        for option in options.values():
            if 'creatureId' in option:
                self.assertIn(option['creatureId'], self.core['companions']['creaturesById'])
                self.assertIn('minimumEffectiveArcaneCasterLevel', option)
            else:
                self.assertIn(f"Minimum Effective Arcane Caster Level\n    {option['minimumEffectiveArcaneCasterLevel']}",
                              option['statBlockText'])

    def test_shared_familiar_options_use_canonical_base(self):
        from tools.companion_sheet import project_creature
        from tools.level_history import replay_level_history
        from tools.creature_roles import creature_options_by_role

        core = self.core
        wizard = replay_level_history(core, ['wizard'] * 3)
        for option, canonical in [('hawk-familiar', 'hawk'),
                                  ('owl-familiar', 'owl'),
                                  ('badger-improved-familiar', 'badger'),
                                  ('viper-medium-improved-familiar', 'snake-viper-medium')]:
            sheet = project_creature(core, wizard, dict(instanceId='familiar', definitionId=option), master_max_hp=20)
            self.assertEqual((sheet['definitionId'], sheet['acquisitionOptionId'], sheet['role'], sheet['maxHp']),
                             (canonical, option, 'familiar', 10))
            self.assertIn(canonical, creature_options_by_role(core, 'familiar'))
            self.assertNotIn(option, creature_options_by_role(core, 'familiar'))
