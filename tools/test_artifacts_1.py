"""The artifact stamps, part one — the item layer over the machines.

The transaction layer already exists (tools/artifact_machines.py: deck,
staff, hammer, book, talismans, orbs — see test_artifact_machines.py);
this module pins the item-layer stamps: each artifact flips to
supported-workflow with a machine pointer on the item and the record, the
orbs carry the wielder-facing passive records (the bestowal that replaces
the character's own AC and saves, the breath immunity, the dragon sense,
the orb communion, the forever enmity), the saint's mace carries the +5
heavy-mace weapon record and the at-will searing light, the Shadowstaff
carries its four pooled powers and the shadowy wielder, and the shield of
the sun carries the paladin casting, the resistances, the yearly quest,
and the misaligned-wielder negative levels. Canon: INTELLIGENT &
ARTIFACTS.txt.
"""
import unittest

from tools.core_cache import load_core

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
ARTIFACTS = CORE['inventory']['artifactsById']

TYPED = ('book-of-infinite-spells', 'deck-of-many-things', 'orbs-of-dragonkind',
         'saints-mace', 'shadowstaff', 'shield-of-the-sun', 'staff-of-the-magi',
         'hammer-of-thunderbolts', 'talisman-of-pure-good',
         'talisman-of-ultimate-evil', 'talisman-of-reluctant-wishes',
         'philosophers-stone', 'moaning-diamond')


class ArtifactStampTest(unittest.TestCase):
    """The item layer flips typed with machine pointers."""

    def test_all_thirteen_flip_typed(self):
        for key in TYPED:
            item = ITEMS['artifact:' + key]
            self.assertEqual(item['resolution'], 'supported-workflow', key)

    def test_the_machine_pointers(self):
        self.assertIn('prepare_book_of_infinite_spells',
                      ITEMS['artifact:book-of-infinite-spells']['machine'])
        self.assertIn('draw_from_deck_of_many_things',
                      ITEMS['artifact:deck-of-many-things']['machine'])
        self.assertIn('use_orb_breath_weapon',
                      ITEMS['artifact:orbs-of-dragonkind']['machine'])
        self.assertIn('retributive_strike',
                      ITEMS['artifact:staff-of-the-magi']['machine'])
        self.assertIn('hurl_hammer_of_thunderbolts',
                      ITEMS['artifact:hammer-of-thunderbolts']['machine'])
        self.assertIn('open_flaming_crack',
                      ITEMS['artifact:talisman-of-pure-good']['machine'])
        self.assertIn('wish_upon_talisman_of_reluctant_wishes',
                      ITEMS['artifact:talisman-of-reluctant-wishes']['machine'])
        self.assertIn('tools/philosophers_stone.py',
                      ITEMS['artifact:philosophers-stone']['machine'])
        self.assertIn('tools/moaning_diamond.py',
                      ITEMS['artifact:moaning-diamond']['machine'])
        self.assertIn('project_searing_light',
                      ITEMS['artifact:saints-mace']['machine'])
        self.assertIn('use_shadowstaff_power',
                      ITEMS['artifact:shadowstaff']['machine'])
        # The record layer stays a pure prose rebuild; the pointer lives on
        # the item only. The shield of the sun has no engine machine — its
        # effects are wielder-side conditionals on the passive records.
        self.assertNotIn('machine', ITEMS['artifact:shield-of-the-sun'])

    def test_the_orb_passives(self):
        records = ITEMS['artifact:orbs-of-dragonkind']['passiveEffects']
        bestowal, = [row['bestowal'] for row in records if 'bestowal' in row]
        self.assertIn('REPLACE', bestowal['text'])
        enmity, = [row['enmity'] for row in records if 'enmity' in row]
        self.assertIn('enmity forever of all dragonkind', enmity['text'])
        immunity, = [row['breathImmunity'] for row in records
                     if 'breathImmunity' in row]
        self.assertTrue(immunity['text'])

    def test_the_saints_mace(self):
        self.assertIn('project_searing_light',
                      ITEMS['artifact:saints-mace']['machine'])
        record = ITEMS['artifact:saints-mace']['passiveEffects'][0]
        self.assertEqual(record['weapon']['enhancementBonus'], 5)
        self.assertEqual(record['weapon']['specialAbilities'],
                         ['holy', 'axiomatic', 'disruption'])
        searing = ARTIFACTS['saints-mace']['profile']['searingLight']
        self.assertTrue(searing['atWill'])
        self.assertEqual(searing['casterLevel'], 20)

    def test_the_shadowstaff(self):
        self.assertIn('use_shadowstaff_power',
                      ITEMS['artifact:shadowstaff']['machine'])
        powers = ARTIFACTS['shadowstaff']['profile']['powers']
        self.assertEqual(sorted(powers),
                         ['Shadow Bolt', 'Shadow Form', 'Summon Nightshade',
                          'Summon Shadows'])
        self.assertIn('2d4 shadows', powers['Summon Shadows']['text'])
        self.assertIn('Once per month', powers['Summon Nightshade']['text'])
        self.assertIn('10d6 points of cold damage', powers['Shadow Bolt']['text'])
        record = ITEMS['artifact:shadowstaff']['passiveEffects'][0]
        self.assertEqual(record['shadowyWielder']['acBonus'], 4)
        self.assertEqual(record['lightPenalty']['amount'], -2)

    def test_the_shield_of_the_sun(self):
        records = ITEMS['artifact:shield-of-the-sun']['passiveEffects']
        spellcasting, = [row['spellcasting'] for row in records
                         if 'spellcasting' in row]
        self.assertEqual(spellcasting['asIf'], 'a 20th-level paladin with a Wisdom '
                         'score of 20')
        resistances, = [row['resistances'] for row in records
                        if 'resistances' in row]
        self.assertEqual(resistances['spellResistance'], 15)
        self.assertEqual(resistances['energyAbsorption']['firstPoints'], 10)
        misaligned, = [row['misalignedWielder'] for row in records
                       if 'misalignedWielder' in row]
        self.assertTrue(misaligned['gainsFourNegativeLevels'])
        self.assertTrue(misaligned['neverActualLevelLoss'])
        quest, = [row['yearlyQuest'] for row in records if 'yearlyQuest' in row]
        self.assertTrue(quest['noSavingThrow'])


if __name__ == '__main__':
    unittest.main()
