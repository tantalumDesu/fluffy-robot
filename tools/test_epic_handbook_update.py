"""ELH Update document: typed sections and the applied magic-item updates."""
import unittest

from tools.core_cache import load_core

CORE = load_core()


class PrestigeProgressionsTest(unittest.TestCase):
    def setUp(self):
        self.classes = CORE['progression']['epicPrestigeProgressionsById']

    def test_eleven_progressions(self):
        self.assertEqual(len(self.classes), 11)
        trickster = self.classes['epic-arcane-trickster']
        self.assertEqual(trickster['hitDie'], 'd4')
        rows = trickster['table']['rows']
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]['level'], '11th')
        self.assertEqual(rows[0]['special'], 'Impromptu sneak attack 3/day')
        self.assertEqual(trickster['bonusFeatList'][-1], 'Spell Stowaway')

    def test_blackguard_and_dragon_disciple_tables(self):
        blackguard = self.classes['epic-blackguard']['table']['rows']
        self.assertEqual([row['level'] for row in blackguard if row['special'] != '\u2014'],
                         ['13th', '15th', '16th', '19th', '20th'])
        disciple = self.classes['epic-dragon-disciple']
        self.assertEqual(disciple['hitDie'], 'd12')
        self.assertTrue(any('Hover' in note for note in disciple.get('notes', [])))

    def test_prose_only_classes(self):
        for key in ('epic-assassin', 'epic-loremaster', 'epic-shadowdancer'):
            self.assertNotIn('table', self.classes[key], key)


class EpicSkillsUpdateTest(unittest.TestCase):
    def test_reassignments_and_scry(self):
        skills = CORE['skills']['epicUpdate']
        self.assertEqual({row['skill'] for row in skills['reassignments']},
                         {'Alchemy', 'Intuit Direction', 'Read Lips'})
        tasks = skills['scry']['tasks']
        self.assertEqual([task['name'] for task in tasks],
                         ['Learn Scryer', 'Return Scrying', 'Break Scrying'])
        self.assertEqual(tasks[0]['dc'], 30)
        self.assertEqual(tasks[1]['dc'], 50)
        self.assertEqual(tasks[2]['check'], 'opposed caster level check')
        self.assertEqual(tasks[2]['minimumCasterLevel'], 21)


class EpicFeatsUpdateTest(unittest.TestCase):
    def setUp(self):
        self.feats = CORE['feats']['epicUpdate']

    def test_table_renames_and_elimination(self):
        self.assertEqual(len(self.feats['table']['rows']), 18)
        self.assertEqual(self.feats['renames'], [
            {'fromName': 'Beast Companion', 'toName': 'Magical Beast Companion'},
            {'fromName': 'Trap Sense', 'toName': 'Epic Trapfinding'}])
        self.assertEqual(self.feats['eliminatedFeat'], 'Beast Wild Shape')

    def test_revised_blocks(self):
        blocks = self.feats['revisedById']
        self.assertEqual(len(blocks), 19)
        self.assertIn('epicWeaponCrossReference', blocks['improved-ki-strike'])
        self.assertIn('Normal:', blocks['legendary-rider']['benefit'])  # run-in Normal
        self.assertIn('add rage 5/day', blocks['mighty-rage']['prerequisites'])

    def test_magical_beast_companion_lists(self):
        lists = self.feats['revisedById']['magical-beast-companion']['companionLists']
        self.assertEqual([level['levelLabel'] for level in lists],
                         ['1st Level (no adjustment)', '4th Level (\u20133)', '7th Level (\u20136)',
                          '10th Level (\u20139)', '13th Level (\u201312)', '16th Level (\u201315)'])
        sea_cat, = [c for level in lists for c in level['creatures']
                    if c['name'] == 'sea cat']
        self.assertTrue(sea_cat['aquaticOnly'])


class MagicItemUpdateTest(unittest.TestCase):
    def setUp(self):
        self.items = CORE['inventory']['epicMagicItems']
        self.update = self.items['updateApplied']

    def test_dispositions(self):
        verdicts = {row['item']: row['disposition'] for row in self.update['dispositions']}
        self.assertEqual(verdicts['Universal Elemental Resistance, Minor'], 'active-pending')
        self.assertEqual(len([v for v in verdicts.values() if v == 'applied']), 12)

    def test_chapter_reflects_the_updates(self):
        abilities = self.items['weapon']['abilitiesById']
        self.assertIn('weapon-ability-anarchic-power', abilities)
        self.assertIn('weapon-ability-axiomatic-power', abilities)
        self.assertIn('chaos-aligned and thus bypasses',
                      abilities['weapon-ability-anarchic-power']['description'])
        unerring = abilities['weapon-ability-unerring-accuracy']['description']
        self.assertIn('negate the AC bonus granted by any cover short of total cover', unerring)
        self.assertNotIn('negates any cover or concealment bonuses', unerring)
        rings = self.items['slotItems']['ringsById']
        self.assertIn('epic-ring-universal-energy-resistance-greater', rings)
        self.assertIn('epic-ring-universal-energy-immunity', rings)
        self.assertIn('15/adamantine', rings['epic-ring-ironskin']['description'])


class EpicMonstersUpdateTest(unittest.TestCase):
    def setUp(self):
        self.monsters = CORE['companions']['epicMonsterUpdate']

    def test_subtype_updates(self):
        self.assertEqual(self.monsters['coldSubtype']['includes'],
                         ['xixecal abomination', 'hoary hunter', 'hoary steed',
                          'shadow of the void', 'winterwight'])
        self.assertEqual(self.monsters['fireSubtype']['includes'][-1], 'shape of fire')

    def test_overcoming_damage_reduction(self):
        dr = self.monsters['overcomingDamageReduction']
        self.assertEqual(len(dr['table']['rows']), 13)
        self.assertEqual(dr['table']['rows'][0],
                         {'creature': 'abomination, anaxim', 'alignments': 'lawful'})
        self.assertIn('mu spore', dr['epicTreated'])
        self.assertIn('hagunemnon', dr['epicTreated'])
        self.assertEqual(dr['magicTreated'][0]['creature'], 'hoary steed')

    def test_ruin_swarm_stat_block(self):
        swarm = self.monsters['ruinSwarm']
        self.assertEqual(swarm['sizeType'], 'Tiny Vermin (Swarm)')
        self.assertEqual(swarm['Hit Dice'], '50d8+500 (725 hp)')
        self.assertEqual(swarm['Challenge Rating'], '23')
        blinding, = [c for c in swarm['combat'] if c.get('name') == 'Blinding']
        self.assertIn('DC 51', blinding['text'])


class ConversionTableTest(unittest.TestCase):
    def test_skill_and_feat_conversions(self):
        conversions = CORE['skills']['conversion30to35']
        self.assertEqual(len(conversions), 10)
        wilderness, = [row for row in conversions if row['oldName'] == 'Wilderness Lore']
        self.assertEqual(wilderness, {'oldName': 'Wilderness Lore', 'newName': 'Survival',
                                      'foldedInto': 'n/a', 'notes': ''})
        feats = CORE['feats']['conversion30to35']
        self.assertEqual(len(feats), 5)
        ambidexterity, = [row for row in feats if row['oldName'] == 'Ambidexterity']
        self.assertEqual(ambidexterity['foldedInto'], 'Two-Weapon Fighting')


class ExampleSpecialEpicCohortsTest(unittest.TestCase):
    """The printed cohort example table types beside Epic Leadership."""

    def setUp(self):
        self.cohorts = CORE['feats']['epicUpdate']['exampleSpecialEpicCohorts']

    def test_the_table_types_with_printed_rows(self):
        self.assertEqual(self.cohorts['columns'],
                         ['Creature', 'Alignment', 'Level Equivalent'])
        rows = self.cohorts['rows']
        self.assertEqual(len(rows), 16)
        self.assertEqual(rows[0], dict(creature='Angel, astral deva', alignment='Any good',
                                       levelEquivalent='20th'))
        self.assertEqual(rows[-1], dict(creature='Dragon, wyrm white', alignment='Chaotic evil',
                                        levelEquivalent='41st'))
        self.assertEqual([row for row in rows if row['creature'] == 'Giant, cloud'],
                         [dict(creature='Giant, cloud', alignment='Neutral good',
                               levelEquivalent='24th'),
                          dict(creature='Giant, cloud', alignment='Neutral evil',
                               levelEquivalent='24th')])
        self.assertEqual([row['levelEquivalent'] for row in rows
                          if row['creature'] == 'Dragon, wyrm brass'], ['42nd'])

    def test_the_feat_text_keeps_only_its_prose(self):
        leadership = CORE['feats']['epicUpdate']['revisedById']['epic-leadership']
        self.assertNotIn('TABLE:', leadership['description'])
        self.assertIn('effective character level', leadership['description'])
        self.assertTrue(leadership['description'].startswith('Use the information'))


if __name__ == '__main__':
    unittest.main()
