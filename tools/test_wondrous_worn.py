import json
import unittest

from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, equip_item, inventory_for, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class WornWondrousGrantsTest(unittest.TestCase):
    """The six typed worn/possessed wondrous items (audit gap 5, first slice)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)

    def sheet(self, state, *, ranks=None):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=state,
                            actor_id='hero', skill_ranks=ranks or {})

    def carried(self, item_id):
        state, key = add_item(self.core, new_inventory(), item_id, dict(kind='carrier', actorId='hero'),
                              owner_id='hero')
        return state, key

    def test_stone_of_good_luck_applies_while_possessed(self):
        state, key = self.carried('magic:wondrous:stone-of-good-luck-luckstone')
        plain = self.sheet(new_inventory())
        sheet = self.sheet(state)
        self.assertEqual((sheet['saves']['fort'] - plain['saves']['fort'],
                          sheet['saves']['ref'] - plain['saves']['ref'],
                          sheet['saves']['will'] - plain['saves']['will']), (1, 1, 1))
        self.assertEqual(sheet['skillTotals']['hide'] - plain['skillTotals']['hide'], 1)
        item = self.core['inventory']['itemsById']['magic:wondrous:stone-of-good-luck-luckstone']
        self.assertEqual(item['resolution'], 'supported-workflow')
        self.assertNotIn('allowedSlotIds', item)
        self.assertEqual({g['scope'] for g in item['itemGrants']}, {'possessed'})

    def test_cloak_of_the_bat_hides_only_when_worn(self):
        state, key = self.carried('magic:wondrous:cloak-of-the-bat')
        plain = self.sheet(new_inventory(), ranks={'hide': 1})
        self.assertEqual(self.sheet(state, ranks={'hide': 1})['skillTotals']['hide'], plain['skillTotals']['hide'])
        worn = equip_item(self.core, state, 'hero', key, slotId='shoulders')
        self.assertEqual(self.sheet(worn, ranks={'hide': 1})['skillTotals']['hide'],
                         plain['skillTotals']['hide'] + 5)
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key), ranks={'hide': 1})['skillTotals']['hide'],
                         plain['skillTotals']['hide'])
        item = self.core['inventory']['itemsById']['magic:wondrous:cloak-of-the-bat']
        self.assertIn('hang upside down', item['unwiredAbilityText'])

    def test_robe_of_blending_and_vest_of_escape_use_the_body_slot(self):
        ranks = {'hide': 1, 'open-lock': 1, 'escape-artist': 1}
        plain = self.sheet(new_inventory(), ranks=ranks)
        state, robe = self.carried('magic:wondrous:robe-of-blending')
        state, vest = add_item(self.core, state, 'magic:wondrous:vest-of-escape',
                               dict(kind='carrier', actorId='hero'), owner_id='hero')
        robe_worn = equip_item(self.core, state, 'hero', robe, slotId='body')
        vest_worn = equip_item(self.core, state, 'hero', vest, slotId='body')
        robe_sheet = self.sheet(robe_worn, ranks=ranks)
        vest_sheet = self.sheet(vest_worn, ranks=ranks)
        self.assertEqual(robe_sheet['skillTotals']['hide'] - plain['skillTotals']['hide'], 10)
        self.assertEqual((vest_sheet['skillTotals']['open-lock'] - plain['skillTotals']['open-lock'],
                          vest_sheet['skillTotals']['escape-artist'] - plain['skillTotals']['escape-artist']),
                         (4, 6))
        # The body slot holds one garment at a time.
        with self.assertRaisesRegex(ValueError, 'already occupied'):
            equip_item(self.core, robe_worn, 'hero', vest, slotId='body')

    def test_goggles_of_minute_seeing_are_a_paired_face_item(self):
        state, key = self.carried('magic:wondrous:goggles-of-minute-seeing')
        worn = equip_item(self.core, state, 'hero', key, slotId='face')
        sheet = self.sheet(worn, ranks={'search': 1})
        plain = self.sheet(new_inventory(), ranks={'search': 1})
        self.assertEqual(sheet['skillTotals']['search'] - plain['skillTotals']['search'], 5)
        item = self.core['inventory']['itemsById']['magic:wondrous:goggles-of-minute-seeing']
        self.assertEqual(item['pairedWear']['pieceCount'], 2)
        self.assertIn('not one bonus per lens', item['pairedWear']['summary'])

    def test_helm_of_comprehend_languages_grants_decipher_script(self):
        state, key = self.carried('magic:wondrous:helm-of-comprehend-languages-and-read-magic')
        worn = equip_item(self.core, state, 'hero', key, slotId='head')
        sheet = self.sheet(worn, ranks={'decipher-script': 1})
        plain = self.sheet(new_inventory(), ranks={'decipher-script': 1})
        self.assertEqual(sheet['skillTotals']['decipher-script'] - plain['skillTotals']['decipher-script'], 5)
        item = self.core['inventory']['itemsById']['magic:wondrous:helm-of-comprehend-languages-and-read-magic']
        self.assertIn('does not imply spell use', item['unwiredAbilityText'])

    def test_unwired_abilities_stay_visible_and_do_not_apply(self):
        # The robe's disguise-self-at-will power is text, not a timed power.
        item = self.core['inventory']['itemsById']['magic:wondrous:robe-of-blending']
        self.assertNotIn('timedPower', item)
        self.assertNotIn('timedDose', item)
        # Eyes of petrification types on the command-word machine's daily
        # pool (slice 5 of the reduction); the crystal balls typed on the
        # scrying sensor machine (tools/crystal_ball.py) and the vibrant
        # purple prism on the store/expend machine (tools/spell_storing.py).

    def test_wondrous_reference_count_tracks_typed_families(self):
        items = self.core['inventory']['itemsById']
        reference = [v for v in items.values()
                     if v.get('family') == 'wondrous' and v.get('resolution') == 'reference-only']
        # Six worn items, ten pearls, five amulets, the gap-5 family slice
        # (gauntlets, circlet, lens, robe of eyes, mantle, pale green prism;
        # the haversack keeps reference-only with its profile), the summon,
        # container, consumable, and unique slices, the vocabulary batch
        # (seven ioun stones, cloak of arachnida, belt of dwarvenkind, robe
        # of the archmagi, five golem manuals), the marble elephant (the
        # resolved month convention unblocked it), and the three strands of
        # prayer beads (the bead inventory landed with the activation
        # machine), the no-cadence flight/glamer items (wings of flying,
        # hat of disguise — at-will on each item's own CL duration cap), and
        # the horseshoes pair (the resolved mount-slot relation), the
        # vibrant purple prism (the shared store/expend machine), the
        # five crystal balls (the scrying sensor machine), the four
        # elemental commanding vessels (the vessel machine), and the
        # consumable slice (the five dusts, the salve of slipperiness, the
        # stone salve, the robe of bones, the chime of interruption), and
        # the instrument slice (the horns, pipes, drums, harp, gems,
        # eversmoking bottle, robe of scintillating colors), and the
        # storage/scrying slice (glove of storing, blessed book,
        # sustaining spoon, medallion of thoughts, helm of telepathy,
        # mirror of mental prowess), the oddball slice (the talisman
        # of the sphere flip, the chaos diamond, the gauntlet, gloves,
        # hand, helm, orb, bands, rope, scarab, phylacteries, periapt,
        # titans, shackles, bracelet, deck), and the wearable slice (the
        # monk's belt, archery bracers, darkskull, druid's vestment, hand
        # of glory, ring gates, the eyes, cloak, lyre, mask), and the
        # big-machine slice (iron flask, cube of force, mirror of life
        # trapping, robe of stars, helm of brilliance, mirror of
        # opposition, cubic gate, frost cube, the well, apparatus). The
        # wondrous tail is the three recorded stays: the flagged carpet
        # row, universal solvent, the unguent and the shrouds. The artifact stamps'
        # first slice (book of infinite spells, deck of many things, orbs
        # of dragonkind, saint's mace, Shadowstaff, shield of the sun)
        # rides the artifact machinery and the pooled powers; the second
        # artifact slice types the seven machine-backed artifacts (staff,
        # hammer, talismans, philosopher's stone, Moaning Diamond), so the
        # reference-only tail is now four wondrous stays: the
        # flagged carpet row, universal solvent, the unguent and the shrouds.
        self.assertEqual(len(reference), 4)
        self.assertGreater(len(reference), 1, 'a large wondrous corpus remains prose-only by design')


if __name__ == '__main__':
    unittest.main()
