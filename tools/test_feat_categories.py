import json
import unittest

from tools.feat_categories import feat_ids_in_category
from tools.core_cache import load_core
from tools.organize_core import PATH


class FeatCategoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_every_feat_has_known_nonexclusive_browse_categories(self):
        feats = self.core['feats']['byId']
        categories = self.core['feats']['categoriesById']
        for key, feat in feats.items():
            with self.subTest(feat=key):
                self.assertTrue(feat['categoryIds'])
                self.assertEqual(len(feat['categoryIds']), len(set(feat['categoryIds'])))
                self.assertTrue(set(feat['categoryIds']) <= categories.keys())
        self.assertIn('combat', feats['dodge']['categoryIds'])
        self.assertIn('fighter-bonus', feats['dodge']['categoryIds'])
        self.assertIn('defense', feats['dodge']['categoryIds'])
        self.assertEqual(feats['dodge']['category'], 'GENERAL')
        self.assertIn('skill-focus', feat_ids_in_category(self.core, 'skill'))
        self.assertIn('multiattack', feat_ids_in_category(self.core, 'creature'))
        self.assertIn('extend-spell', feat_ids_in_category(self.core, 'metamagic'))
        self.assertIn('scribe-scroll', feat_ids_in_category(self.core, 'item-creation'))
        with self.assertRaises(ValueError):
            feat_ids_in_category(self.core, 'unknown')

    def test_fighter_bonus_flag_is_explicit_source_permission_not_combat_label(self):
        feats = self.core['feats']['byId']
        for feat in feats.values():
            eligible = 'fighter-bonus' in feat['categoryIds']
            self.assertEqual(eligible, 'fighterBonusEligibility' in feat)
            if eligible:
                self.assertIn(feat['fighterBonusEligibility']['excerpt'], feat['text'])
                self.assertIn('fighter bonus feats', feat['fighterBonusEligibility']['excerpt'])
        self.assertIn('combat', feats['martial-weapon-proficiency']['categoryIds'])
        self.assertNotIn('fighter-bonus', feats['martial-weapon-proficiency']['categoryIds'])
        self.assertNotIn('fighter-bonus', feats['armor-proficiency-heavy']['categoryIds'])
