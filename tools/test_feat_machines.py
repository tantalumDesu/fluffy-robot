"""The machine-pointer flips: feats the typed machinery already consumes.

The 2026-12-06 ruling types a machine-consumed feat with a pointer naming
the consuming function. This module pins the flip table's 58 feats and
their pointers, the simple-weapon grant stamp its prose states, and the
deep facts each pointer relies on: the metamagic catalog's ten
regex-verified slot increases (quicken's action economy, improved
metamagic's reduction), the crossbow reload actions, the doubled threat
range, the mastery counts from intelligence, the familiar's daily casting,
the epic slot grants, and the armor/shield proficiency waivers in
derived_stats. Canon: FEATS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.feat_machines import FEAT_MACHINES, link_feat_machines

CORE = load_core()
FEATS = CORE['feats']['byId']
MM = CORE['magic']['metamagicByFeatId']


class FlipTableTest(unittest.TestCase):
    """The 58 machine-consumed feats flip typed with pointers."""

    def test_the_table_covers_exactly_the_58(self):
        self.assertEqual(len(FEAT_MACHINES), 58)
        for key in FEAT_MACHINES:
            self.assertEqual(FEATS[key]['automation'], 'partial', key)
            self.assertEqual(FEATS[key]['machine'], FEAT_MACHINES[key], key)
            self.assertIn('tools/', FEAT_MACHINES[key])

    def test_the_flip_is_idempotent_guarded(self):
        records = {key: dict(automation='partial') for key in FEAT_MACHINES}
        with self.assertRaisesRegex(ValueError, 'already typed'):
            link_feat_machines(records)
        with self.assertRaisesRegex(ValueError, 'lost its record'):
            link_feat_machines({'weave-wind': dict(automation='reference')})

    def test_the_metamagic_ten(self):
        self.assertEqual(sorted(key for key in FEAT_MACHINES
                                if 'metamagic_catalog' in FEAT_MACHINES[key]),
                         sorted(('empower-spell', 'enlarge-spell', 'extend-spell',
                                 'heighten-spell', 'improved-metamagic',
                                 'maximize-spell', 'quicken-spell', 'silent-spell',
                                 'still-spell', 'widen-spell')))

    def test_the_tail(self):
        self.assertEqual(sum(f['automation'] == 'reference' for f in FEATS.values()), 19)


class PointerFactsTest(unittest.TestCase):
    """The deep facts each pointer relies on."""

    def test_the_metamagic_slot_increases(self):
        increases = {key: MM[key].get('slotIncrease') for key in MM}
        self.assertEqual(increases, {
            'empower-spell': 2, 'enlarge-spell': 1, 'extend-spell': 1,
            'heighten-spell': None, 'improved-metamagic': None, 'maximize-spell': 3,
            'quicken-spell': 4, 'silent-spell': 1, 'still-spell': 1, 'widen-spell': 3})
        self.assertEqual(MM['improved-metamagic']['reductionPerTake'], 1)
        self.assertEqual(MM['improved-metamagic']['minimumIncrease'], 1)
        self.assertTrue(MM['quicken-spell']['spontaneousAllowed'] is False)
        self.assertEqual(MM['quicken-spell']['action'], 'free')
        self.assertEqual(MM['heighten-spell']['operation'], 'raise-effective-level')

    def test_the_catalog_keys_match_the_ten_feats(self):
        self.assertEqual(sorted(MM), sorted(key for key in FEAT_MACHINES
                                            if 'metamagic_catalog' in FEAT_MACHINES[key]))

    def test_the_weapon_proficiency_grants(self):
        self.assertEqual(FEATS['simple-weapon-proficiency']['weaponProficiencyGrant'],
                         {'category': 'simple'})
        self.assertEqual(FEATS['martial-weapon-proficiency']['weaponProficiencyGrant'],
                         {'category': 'martial'})
        self.assertEqual(FEATS['exotic-weapon-proficiency']['weaponProficiencyGrant'],
                         {'category': 'exotic'})

    def test_the_simple_grant_expands_its_whole_category(self):
        """A choiceless category grant contributes every catalogue weapon of
        that category instead of raising on a missing weaponId choice: before
        the 2026-12-06 fix, owning simple-weapon-proficiency crashed
        derive_sheet (ValueError 'must select a weapon of its category')."""
        from tools.feat_grants import weapon_proficiency_grants
        simple = {item_id for item_id, item in CORE['inventory']['itemsById'].items()
                  if item.get('kind') == 'weapon' and item.get('proficiency') == 'simple'}
        self.assertTrue(simple)
        self.assertEqual(weapon_proficiency_grants(CORE, [dict(featId='simple-weapon-proficiency',
                                                               choices={})]), simple)
        # A per-weapon pick still validates its choice against the category...
        self.assertEqual(weapon_proficiency_grants(CORE, [dict(featId='martial-weapon-proficiency',
                                                               choices={'weaponId': 'weapon:rapier'})]),
                         {'weapon:rapier'})
        # ...and fails closed on a malformed or cross-category pick.
        for pick in (dict(featId='martial-weapon-proficiency', choices={}),
                     dict(featId='martial-weapon-proficiency', choices={'weaponId': 'weapon:club'})):
            with self.assertRaisesRegex(ValueError, 'must select a weapon of its category'):
                weapon_proficiency_grants(CORE, [pick])
        # End to end: deriving a sheet whose owner holds the simple feat no
        # longer crashes, and the class weapon lines stay proficient.
        from tools.derived_stats import derive_sheet
        from tools.level_history import replay_level_history
        sheet = derive_sheet(CORE, replay_level_history(CORE, ['wizard']), 'human',
                             dict(str=10, dex=14, con=12, int=16, wis=12, cha=10),
                             feat_choices=[dict(featId='simple-weapon-proficiency', choices={})],
                             inventory_state=None, actor_id='hero')
        self.assertTrue(sheet['attacks'])

    def test_the_proficiency_prose(self):
        self.assertIn('You make attack rolls with simple weapons normally.',
                      FEATS['simple-weapon-proficiency']['text'])
        self.assertIn('All characters except for druids, monks, rogues, and wizards '
                      'are automatically profici',
                      FEATS['simple-weapon-proficiency']['text'])
        self.assertIn('You can use a shield (except a tower shield)',
                      FEATS['shield-proficiency']['text'])
        self.assertIn('You can use a tower shield and suffer only the standard '
                      'penalties.',
                      FEATS['tower-shield-proficiency']['text'])

    def test_the_improved_critical_and_reload_stamps(self):
        self.assertEqual(FEATS['improved-critical']['criticalThreatRange'],
                         {'multiplier': 2, 'stacksWithOtherRangeExpansion': False})
        self.assertIn('your threat range is doubled',
                      FEATS['improved-critical']['text'])
        reloads = FEATS['rapid-reload']['reloadByWeaponId']
        self.assertEqual(reloads['weapon:crossbow-hand']['action'], 'free')
        self.assertEqual(reloads['weapon:crossbow-heavy']['action'], 'move')
        self.assertIn('reduced to a free action (for a hand or light crossbow)',
                      FEATS['rapid-reload']['text'])

    def test_the_grant_feats(self):
        self.assertEqual(FEATS['spell-mastery']['spellMasteryGrant'],
                         {'choiceKey': 'spellIds', 'countFrom': 'intelligenceModifier',
                          'knownClassId': 'wizard'})
        self.assertIn('a number of spells equal to your Intelligence modifier',
                      FEATS['spell-mastery']['text'])
        self.assertEqual(FEATS['familiar-spell']['spellGrant']['dailyUsesPerTake'], 1)
        self.assertEqual(FEATS['familiar-spell']['spellGrant']['maximumKnownSpellLevel'], 8)

    def test_the_epic_casting_feats(self):
        self.assertIn('epic_slot_grants', FEATS['improved-spell-capacity']['machine'])
        self.assertIn('one slot per take above the', FEATS['improved-spell-capacity'][
            'machine'])
        self.assertIn('epic_known_levels', FEATS['spell-knowledge']['machine'])
        self.assertIn('You learn two new arcane spells',
                      FEATS['spell-knowledge']['text'])


if __name__ == '__main__':
    unittest.main()
