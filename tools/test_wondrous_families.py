import json
import unittest

from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, equip_item, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class WondrousFamiliesTest(unittest.TestCase):
    """Gauntlets, circlet, lens, robe of eyes, mantle, pale green prism (gap 5)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def sheet(self, state, *, ranks=None):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=state,
                            actor_id='hero', skill_ranks=ranks or {})

    def carried(self, item_id):
        state, key = add_item(self.core, new_inventory(), 'magic:wondrous:' + item_id,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def test_gauntlets_of_ogre_power_pair(self):
        state, key = self.carried('gauntlets-of-ogre-power')
        plain = self.sheet(new_inventory())
        self.assertEqual(self.sheet(state)['abilityScores']['str'], plain['abilityScores']['str'])
        worn = equip_item(self.core, state, 'hero', key, slotId='hands')
        self.assertEqual(self.sheet(worn)['abilityScores']['str'], plain['abilityScores']['str'] + 2)
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key))['abilityScores']['str'],
                         plain['abilityScores']['str'])
        definition = self.core['inventory']['itemsById']['magic:wondrous:gauntlets-of-ogre-power']
        self.assertEqual(definition['pairedWear']['pieceCount'], 2)
        self.assertIn('not one bonus per gauntlet', definition['pairedWear']['summary'])

    def test_circlet_of_persuasion_is_charisma_conditional(self):
        state, key = self.carried('circlet-of-persuasion')
        ranks = {'bluff': 1, 'diplomacy': 1, 'intimidate': 1, 'hide': 1}
        worn = equip_item(self.core, state, 'hero', key, slotId='head')
        sheet = self.sheet(worn, ranks=ranks)
        plain = self.sheet(new_inventory(), ranks=ranks)
        for skill in ('bluff', 'diplomacy', 'intimidate'):
            self.assertEqual(sheet['skillTotals'][skill] - plain['skillTotals'][skill], 3)
        self.assertEqual(sheet['skillTotals']['hide'], plain['skillTotals']['hide'])
        # Remove the circlet and every Charisma-based bonus stops.
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key), ranks=ranks)['skillTotals']['bluff'],
                         plain['skillTotals']['bluff'])

    def test_lens_of_detection_is_possessed(self):
        state, key = self.carried('lens-of-detection')
        plain = self.sheet(new_inventory(), ranks={'search': 1})
        sheet = self.sheet(state, ranks={'search': 1})
        self.assertEqual(sheet['skillTotals']['search'] - plain['skillTotals']['search'], 5)
        definition = self.core['inventory']['itemsById']['magic:wondrous:lens-of-detection']
        self.assertIn('Survival checks when tracking', definition['unwiredAbilityText'])

    def test_robe_of_eyes_grants_search_and_spot(self):
        state, key = self.carried('robe-of-eyes')
        ranks = {'search': 1, 'spot': 1}
        worn = equip_item(self.core, state, 'hero', key, slotId='body')
        sheet = self.sheet(worn, ranks=ranks)
        plain = self.sheet(new_inventory(), ranks=ranks)
        self.assertEqual((sheet['skillTotals']['search'] - plain['skillTotals']['search'],
                          sheet['skillTotals']['spot'] - plain['skillTotals']['spot']), (10, 10))
        definition = self.core['inventory']['itemsById']['magic:wondrous:robe-of-eyes']
        self.assertIn('120-foot darkvision', definition['unwiredAbilityText'])
        self.assertIn('gaze attack', definition['unwiredAbilityText'])

    def test_mantle_of_faith_grants_damage_reduction(self):
        state, key = self.carried('mantle-of-faith')
        worn = equip_item(self.core, state, 'hero', key, slotId='body')
        sheet = self.sheet(worn)
        self.assertEqual(sheet['damageReduction'], [dict(amount=5, bypassAnyOf=[['evil']])])
        bare = self.sheet(new_inventory())
        self.assertEqual(bare['damageReduction'], [])
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key))['damageReduction'], [])

    def test_pale_green_prism_needs_the_confirmed_orbit(self):
        state, key = self.carried('ioun-stone-pale-green-prism')
        ranks = {'hide': 1}
        plain = self.sheet(new_inventory(), ranks=ranks)
        # Carried but not orbiting: nothing applies.
        self.assertEqual((self.sheet(state, ranks=ranks)['saves']['fort'] - plain['saves']['fort'],
                          self.sheet(state, ranks=ranks)['skillTotals']['hide'] - plain['skillTotals']['hide']),
                         (0, 0))
        orbiting = equip_item(self.core, state, 'hero', key, iounOrbitConfirmed=True)
        sheet = self.sheet(orbiting, ranks=ranks)
        self.assertEqual((sheet['saves']['fort'] - plain['saves']['fort'],
                          sheet['saves']['ref'] - plain['saves']['ref'],
                          sheet['saves']['will'] - plain['saves']['will']), (1, 1, 1))
        self.assertEqual(sheet['skillTotals']['hide'] - plain['skillTotals']['hide'], 1)
        self.assertEqual(sheet['abilityChecks']['str'] - plain['abilityChecks']['str'], 1)
        # The attack-roll grant rides the manufactured attack line.
        bare_attack = next(l for l in plain['attacks'] if l['itemId'] == 'weapon:unarmed-strike')
        attack = next(l for l in sheet['attacks'] if l['itemId'] == 'weapon:unarmed-strike')
        self.assertEqual(attack['attackBonus'] - bare_attack['attackBonus'], 1)
        orbiting_off = equip_item(self.core, state, 'hero', key, iounOrbitConfirmed=False)
        self.assertEqual(self.sheet(orbiting_off, ranks=ranks)['saves']['fort'], plain['saves']['fort'])
        definition = self.core['inventory']['itemsById']['magic:wondrous:ioun-stone-pale-green-prism']
        self.assertEqual([g['modifier']['statId'] for g in definition['itemGrants']],
                         ['attack', 'save', 'skill', 'ability-check'])

    def test_handy_haversack_records_compartment_capacities(self):
        definition = self.core['inventory']['itemsById']['magic:wondrous:handy-haversack']
        profile = definition['containerProfile']
        self.assertEqual(definition['weightLb'], 5)
        self.assertFalse(profile['contentsCountTowardCarriedWeight'])
        self.assertEqual([dict(compartmentId=c['compartmentId'], weight=c['contentsWeightLimitLb'],
                               volume=c['contentsVolumeLimitCuFt']) for c in profile['compartments']],
                         [dict(compartmentId='pouch-left', weight=20, volume=2),
                          dict(compartmentId='pouch-right', weight=20, volume=2),
                          dict(compartmentId='main', weight=80, volume=8)])


if __name__ == '__main__':
    unittest.main()
