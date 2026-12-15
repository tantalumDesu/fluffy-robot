"""The monster/nonepic feats and Control Shape intake (2026-12-15) pins.

The pasted Monster Skills and Feats + Nonepic Feats sections type thirteen new
feats and the Control Shape skill. Eleven overlapping feats are adjudicated
field-by-field: ten keep their earlier canon text byte-for-byte and Improved
Counterspell adopts the pasted print (the one canon text change). Improved
Flyby Attack adapts "partial action" to "standard action" in two places
(3.5-tense adaptation, ledgered). Table 1-37 joins the eleven nonepic rows,
its lone `*` fighter footnote stamps the printed fighter-bonus permission on
Greater Multiweapon Fighting, and the Empower/Quicken spell-like-ability
caster-level table gets one typed home. Canon: FEATS.txt, SKILLS.txt.
"""
import unittest

from tools.core_cache import load_core

CORE = load_core()
FEATS = CORE['feats']['byId']
SKILLS = CORE['skills']['skills']
NONEPIC = CORE['feats']['nonepicFeatTable']
SLA_LEVELS = CORE['feats']['spellLikeAbilityCasterLevels']

NEW_FEATS = ('ability-focus', 'awesome-blow', 'craft-construct', 'empower-spell-like-ability',
             'greater-multiweapon-fighting', 'hover', 'improved-flyby-attack', 'improved-multiattack',
             'improved-multiweapon-fighting', 'improved-natural-armor', 'multiweapon-fighting',
             'quicken-spell-like-ability', 'snatch')

KEPT_OVERLAPS = ('eschew-materials', 'flyby-attack', 'greater-spell-focus', 'greater-spell-penetration',
                 'greater-two-weapon-fighting', 'improved-natural-attack', 'manyshot', 'multiattack',
                 'rapid-reload', 'wingover')


class IntakeCountTest(unittest.TestCase):
    """283 feats total; the 13 new records join and the skill catalog grows."""

    def test_counts(self):
        self.assertEqual(len(FEATS), 283)
        for key in NEW_FEATS:
            self.assertIn(key, FEATS)
        self.assertEqual(len(SKILLS), 37)

    def test_all_new_feats_carry_automation(self):
        self.assertEqual([key for key in NEW_FEATS if FEATS[key]['automation'] != 'partial'], [])
        rows = CORE['effects']['featEffectsByFeatId']
        self.assertEqual([key for key in NEW_FEATS if key not in rows], [])
        self.assertEqual([key for key, feat in FEATS.items() if feat['automation'] == 'reference'], [])


class AdjudicationTest(unittest.TestCase):
    """The field-by-field rulings hold: 10 keep-canon, one adoption, one adaptation."""

    def test_improved_counterspell_adopts_the_paste(self):
        text = FEATS['improved-counterspell']['text']
        self.assertIn('You understand the nuances of magic to such an extent', text)
        self.assertIn('instead of using the exact spell you are trying to counter', text)
        self.assertIn('one or more levels higher than the target spell', text)
        self.assertNotIn('Normal:', text)
        self.assertNotIn('spell levels higher', text)

    def test_ten_kept_overlaps_keep_their_canon_text(self):
        self.assertIn('Table rule:', FEATS['eschew-materials']['text'])
        self.assertEqual(FEATS['greater-spell-focus']['prerequisites']['text'], 'Spell Focus.')
        self.assertIn('Add +1', FEATS['greater-spell-focus']['text'])
        self.assertEqual(FEATS['greater-spell-penetration']['prerequisites']['text'], 'Spell Penetration.')
        self.assertIn('a +2 bonus on caster level checks', FEATS['greater-spell-penetration']['text'])
        self.assertIn('Dex 19', FEATS['greater-two-weapon-fighting']['prerequisites']['text'])
        self.assertIn('base attack bonus +11', FEATS['greater-two-weapon-fighting']['prerequisites']['text'])
        self.assertIn('Dex 17', FEATS['manyshot']['prerequisites']['text'])
        self.assertIn('first arrow', FEATS['manyshot']['text'])
        self.assertEqual(FEATS['rapid-reload']['prerequisites']['text'], 'Weapon Proficiency (crossbow type chosen).')
        self.assertEqual(FEATS['wingover']['prerequisites']['text'], 'Fly speed.')
        self.assertEqual(FEATS['multiattack']['prerequisites']['text'], 'Three or more natural attacks.')

    def test_improved_flyby_adapts_partial_to_standard(self):
        text = FEATS['improved-flyby-attack']['text']
        self.assertNotIn('partial action', text)
        self.assertEqual(text.count('standard action'), 3)
        self.assertIn('takes a standard action either before or after its move', text)

    def test_pasted_quirks_held_verbatim(self):
        self.assertIn('spell-like abilites', FEATS['empower-spell-like-ability']['text'])
        self.assertIn('page 160 of the Player', FEATS['multiweapon-fighting']['text'])


class PlacementTest(unittest.TestCase):
    """Printed and conventioned tags; the two table-stamped fighter permissions."""

    def test_printed_tags(self):
        self.assertEqual(FEATS['awesome-blow']['printedTags'], ['MONSTER', 'FIGHTER'])
        self.assertEqual(FEATS['craft-construct']['printedTags'], ['ITEM CREATION'])
        self.assertEqual(FEATS['ability-focus']['printedTags'], ['MONSTER'])
        self.assertEqual(FEATS['snatch']['printedTags'], ['MONSTER'])

    def test_fighter_permissions(self):
        for key in ('awesome-blow', 'greater-multiweapon-fighting'):
            self.assertIn('fighter-bonus', FEATS[key]['categoryIds'], key)
            self.assertTrue(FEATS[key]['fighterBonusEligibility']['eligible'], key)
        self.assertNotIn('fighter-bonus', FEATS['multiweapon-fighting']['categoryIds'])
        self.assertNotIn('fighter-bonus', FEATS['improved-multiweapon-fighting']['categoryIds'])


class NonepicTableTest(unittest.TestCase):
    """Table 1-37: 11 rows in print order, one fighter footnote, typed markers."""

    def test_shape(self):
        self.assertEqual(len(NONEPIC['rows']), 11)
        self.assertEqual([row['name'] for row in NONEPIC['rows']],
                         ['Eschew Materials', 'Greater Multiweapon Fighting', 'Greater Spell Focus',
                          'Greater Spell Penetration', 'Greater Two-Weapon Fighting', 'Improved Counterspell',
                          'Improved Multiattack', 'Improved Flyby Attack', 'Improved Multiweapon Fighting',
                          'Manyshot', 'Rapid Reload'])
        self.assertEqual([row['featId'] for row in NONEPIC['rows'] if row['footnoteMarked']],
                         ['greater-multiweapon-fighting'])
        self.assertEqual({row['name']: row['typeTag'] for row in NONEPIC['rows'] if row['typeTag']},
                         {'Eschew Materials': 'M'})

    def test_rows_join_feats(self):
        for row in NONEPIC['rows']:
            self.assertIn(row['featId'], FEATS, row['name'])
        self.assertEqual(len(NONEPIC['legend']), 3)

    def test_gmf_table_prerequisite_matches_prose(self):
        row = next(row for row in NONEPIC['rows'] if row['featId'] == 'greater-multiweapon-fighting')
        prose = FEATS['greater-multiweapon-fighting']['prerequisites']['text']
        self.assertEqual(row['prerequisite'], prose.rstrip('.'))


class SpellLikeAbilityTableTest(unittest.TestCase):
    """The Empower/Quicken caster-level caps get one typed home."""

    def test_rows(self):
        self.assertEqual([row['spellLevelNumber'] for row in SLA_LEVELS['rows']], list(range(10)))
        levels = {row['spellLevelNumber']: (row['empowerCasterLevel'], row['quickenCasterLevel'])
                  for row in SLA_LEVELS['rows']}
        self.assertEqual(levels, {0: (4, 8), 1: (6, 10), 2: (8, 12), 3: (10, 14), 4: (12, 16),
                                  5: (14, 18), 6: (16, 20), 7: (18, None), 8: (20, None), 9: (None, None)})

    def test_feats_reference_the_shared_table(self):
        rows = CORE['effects']['featEffectsByFeatId']
        for key in ('empower-spell-like-ability', 'quicken-spell-like-ability'):
            effect = rows[key][0]
            self.assertEqual(effect['casterLevelTable'], 'feats.spellLikeAbilityCasterLevels')


class PrerequisiteTypingTest(unittest.TestCase):
    """The new prerequisite phrases parse to typed clauses; never manual."""

    def test_zero_manual_among_new_feats(self):
        self.assertEqual([key for key in NEW_FEATS
                          for clause in FEATS[key]['prerequisites']['allOf']
                          if clause['kind'] == 'manual'], [])

    def test_typed_phrases(self):
        awesome = FEATS['awesome-blow']['prerequisites']['allOf']
        self.assertIn(dict(kind='sizeAtLeast', size='Large'), awesome)
        self.assertIn(dict(kind='ability', key='str', minimum=25), awesome)
        snatch = FEATS['snatch']['prerequisites']['allOf']
        self.assertEqual(snatch, [dict(kind='sizeAtLeast', size='Huge')])
        empower = FEATS['empower-spell-like-ability']['prerequisites']['allOf']
        self.assertIn(dict(kind='spellLikeAbilityCasterLevel', minimum=6), empower)
        quicken = FEATS['quicken-spell-like-ability']['prerequisites']['allOf']
        self.assertIn(dict(kind='spellLikeAbilityCasterLevel', minimum=10), quicken)
        multi = FEATS['improved-multiattack']['prerequisites']['allOf']
        self.assertIn(dict(kind='naturalAttackCount', minimum=3), multi)
        self.assertIn(dict(kind='feature', key='natural-armor'),
                      FEATS['improved-natural-armor']['prerequisites']['allOf'])

    def test_multiweapon_references_resolve_to_feat_clauses(self):
        rend = FEATS['multiweapon-rend']['prerequisites']['allOf']
        self.assertIn(dict(kind='feat', featId='multiweapon-fighting', footnoteMarked=False), rend)
        self.assertEqual([clause['name'] for clause in rend if clause['kind'] == 'featReference'],
                         ['Multidexterity'])
        perfect = FEATS['perfect-multiweapon-fighting']['prerequisites']['allOf']
        self.assertIn(dict(kind='feat', featId='greater-multiweapon-fighting', footnoteMarked=True), perfect)
        self.assertIn(dict(kind='feat', featId='multiweapon-fighting', footnoteMarked=False), perfect)


class SelectionTest(unittest.TestCase):
    """Repeatable selections carry their printed choices."""

    def test_repeatable_choices(self):
        for key in ('ability-focus', 'empower-spell-like-ability', 'quicken-spell-like-ability'):
            self.assertTrue(FEATS[key]['selection']['repeatable'], key)
            self.assertIsNone(FEATS[key]['selection']['maxTakes'], key)
            self.assertTrue(FEATS[key]['selection']['distinctChoice'], key)
        self.assertEqual(FEATS['ability-focus']['selection']['choiceKey'], 'specialAttackId')
        self.assertEqual(FEATS['quicken-spell-like-ability']['selection']['choiceKey'], 'spellLikeAbilityId')
        self.assertTrue(FEATS['improved-natural-armor']['selection']['repeatable'])
        self.assertEqual(FEATS['snatch']['selection']['maxTakes'], 1)


class ControlShapeTest(unittest.TestCase):
    """The Control Shape (WIS) skill types from its SKILLS.txt block."""

    def setUp(self):
        self.skill = next(skill for skill in SKILLS if skill['id'] == 'control-shape')

    def test_heading_flags(self):
        self.assertEqual(self.skill['heading'], 'CONTROL SHAPE (WIS)')
        self.assertEqual(self.skill['keyAbility'], 'Wis')
        self.assertFalse(self.skill['trainedOnly'])
        self.assertFalse(self.skill['armorCheckPenalty'])

    def test_parts(self):
        self.assertEqual([part['label'] for part in self.skill['parts']],
                         ['Description', 'Check (Involuntary Change)', 'Check (Voluntary Change)',
                          'Retry (Involuntary Change)', 'Retry (Voluntary Change)', 'Special'])

    def test_tables(self):
        tables = {table['title']: table for table in self.skill['tables']}
        self.assertEqual(tables['Involuntary Change']['rows'], [['Resist involuntary change', 25]])
        self.assertEqual(tables['Voluntary Change']['rows'],
                         [['Return to humanoid (full moon*)', 25], ['Return to humanoid (not full moon)', 20],
                          ['Assume hybrid form', 15], ['Voluntary to animal (full moon)', 15],
                          ['Voluntary to animal (not full moon)', 20]])
        self.assertEqual(tables['Voluntary Change']['footnotes'],
                         ['Full moon lasts three days every month. See Lycanthropy as an Affliction, '
                          'page 178 of the Monster Manual.'])


if __name__ == '__main__':
    unittest.main()
