import json
import unittest
from pathlib import Path

from tools.class_abilities import bardic_music_profile, bardic_song_effects, class_sheet_modifiers
from tools.derived_stats import derive_sheet

CORE = json.loads((Path(__file__).resolve().parents[1] / 'dnd-core.json').read_text())
BARD = next(c for c in CORE['progression']['classes'] if c['id'] == 'bard')
SONGS = {a['id']: a for a in BARD['abilities']}


def _song(aid):
    return SONGS[aid]


class BardicMusicCorpusTest(unittest.TestCase):
    def test_perform_gates_match_the_prose(self):
        expected = {'countersong': 3, 'fascinate': 3, 'inspire-courage': 3, 'inspire-competence': 6,
                    'suggestion': 9, 'inspire-greatness': 12, 'song-of-freedom': 15,
                    'inspire-heroics': 18, 'mass-suggestion': 21}
        for song_id, ranks in expected.items():
            gates = [gate for gate in _song(song_id).get('gates') or ()
                     if gate.get('kind') == 'skill-use' and gate.get('skillId') == 'perform']
            self.assertEqual(len(gates), 1, song_id)
            self.assertEqual(gates[0]['minRanks'], ranks, song_id)

    def test_gained_levels_match_the_class_table(self):
        expected = {'countersong': 1, 'fascinate': 1, 'inspire-courage': 1, 'inspire-competence': 3,
                    'suggestion': 6, 'inspire-greatness': 9, 'song-of-freedom': 12,
                    'inspire-heroics': 15, 'mass-suggestion': 18}
        for song_id, level in expected.items():
            self.assertEqual(_song(song_id)['gainedLevel'], level, song_id)

    def test_inspire_courage_rows_carry_their_first_level_onset(self):
        self.assertEqual({row['level'] for row in _song('inspire-courage')['effects']}, {1})
        ladder = [row for row in _song('inspire-courage')['effects']
                  if row['stat'] == 'Inspire Courage Bonus']
        self.assertEqual([(row['condition'], row['amount']) for row in ladder],
                         [('class level 1', 1), ('class level 8', 2),
                          ('class level 14', 3), ('class level 20', 4)])

    def test_inspire_greatness_rows_start_at_ninth(self):
        for row in _song('inspire-greatness')['effects']:
            self.assertEqual(row['level'], 9, row['stat'])
        rows = {row['stat']: row for row in _song('inspire-greatness')['effects']
                if row['stat'] != 'Targets'}
        self.assertEqual((rows['Attack Rolls']['amount'], rows['Fortitude Save']['amount']), (2, 1))
        self.assertEqual(rows['Attack Rolls']['bonusType'], 'competence')
        self.assertEqual(rows['Fortitude Save']['bonusType'], 'competence')

    def test_inspire_heroics_types_match_the_prose(self):
        rows = {row['stat']: row for row in _song('inspire-heroics')['effects'] if row['stat'] != 'Targets'}
        self.assertEqual(rows['Armor Class']['bonusType'], 'dodge')
        self.assertEqual(rows['Saving Throws']['bonusType'], 'morale')
        self.assertEqual((rows['Armor Class']['amount'], rows['Saving Throws']['amount']), (4, 4))

    def test_target_ladders_match_the_scaling_prose(self):
        ladders = {}
        for song_id in ('fascinate', 'inspire-greatness', 'inspire-heroics'):
            rows = [row for row in _song(song_id)['effects'] if row['stat'] == 'Targets']
            ladders[song_id] = [(int(row['condition'].split()[-1]), row['amount']) for row in rows]
        self.assertEqual(ladders['fascinate'],
                         [(1, 1), (4, 2), (7, 3), (10, 4), (13, 5), (16, 6), (19, 7)])
        self.assertEqual(ladders['inspire-greatness'], [(9, 1), (12, 2), (15, 3), (18, 4)])
        self.assertEqual(ladders['inspire-heroics'], [(15, 1), (18, 2)])

    def test_countersong_and_mass_suggestion_are_typed(self):
        countersong = {row['stat']: row for row in _song('countersong')['effects']}
        self.assertIn('Save Substitution', countersong)
        self.assertEqual(countersong['Save Substitution']['target'], {'type': 'save-substitution', 'check': 'perform'})
        self.assertEqual(_song('countersong')['duration']['rounds'], 10)
        mass = {row['stat']: row for row in _song('mass-suggestion')['effects']}
        self.assertIn('Save DC', mass)
        self.assertIn('Cha modifier', mass['Save DC']['display'])

    def test_fascinate_save_dc_and_durations(self):
        fascinate = _song('fascinate')
        dc = next(row for row in fascinate['effects']
                  if (row.get('target') or {}).get('type') == 'save-dc')
        self.assertIn('Perform check result', dc['display'])
        self.assertEqual(fascinate['duration']['roundsPerLevel'], 1)
        self.assertEqual(_song('inspire-competence')['duration']['maximumMinutes'], 2)
        for song_id in ('inspire-courage', 'inspire-greatness', 'inspire-heroics'):
            self.assertEqual(_song(song_id)['duration'].get('lingerRounds'), 5, song_id)
        self.assertEqual(_song('song-of-freedom')['duration']['activationMinutes'], 1)

    def test_bardic_music_usage_is_one_per_bard_level(self):
        music = _song('bardic-music')
        self.assertEqual(music['usage']['limits'], [{'per': 'day', 'perLevel': 1}])

    def test_bardic_knowledge_bonus_stays_on_the_check(self):
        rows = _song('bardic-knowledge')['effects']
        for row in rows:
            if row.get('detail') == 'this check':
                self.assertNotEqual((row.get('target') or {}).get('type'), 'skill', row['stat'])
        synergy = [row for row in rows if row.get('detail') == 'this check' and row.get('amount')]
        self.assertEqual([row['amount'] for row in synergy], [2])

    def test_ranged_legerdemain_has_its_uses_ladder(self):
        trickster = next(c for c in CORE['progression']['classes'] if c['id'] == 'arcane-trickster')
        rows = [row for row in next(a for a in trickster['abilities']
                                    if a['id'] == 'ranged-legerdemain')['effects']
                if row['stat'] == 'Ranged Legerdemain Uses']
        self.assertEqual([(int(row['condition'].split()[-1]), row['amount']) for row in rows],
                         [(1, 1), (5, 2), (9, 3)])


class BardicMusicProfileTest(unittest.TestCase):
    def test_uses_per_day_follow_bard_level(self):
        self.assertIsNone(bardic_music_profile(CORE, {'rogue': 5}))
        for level in (1, 4, 20):
            self.assertEqual(bardic_music_profile(CORE, {'bard': level})['usesPerDay'], level)

    def test_gates_lock_songs_by_level_and_ranks(self):
        profile = bardic_music_profile(CORE, {'bard': 1}, perform_ranks=2)
        by_id = {song['id']: song for song in profile['songs']}
        self.assertFalse(by_id['inspire-courage']['available'])
        self.assertTrue(by_id['inspire-courage']['performRanksLocked'])
        self.assertFalse(by_id['suggestion']['available'])
        self.assertTrue(by_id['suggestion']['levelLocked'])
        self.assertFalse(by_id['inspire-courage']['levelLocked'])
        unknown_ranks = bardic_music_profile(CORE, {'bard': 1})
        self.assertTrue({song['id']: song for song in unknown_ranks['songs']}['inspire-courage']['available'])

    def test_profile_carries_targets_courage_and_dc(self):
        profile = bardic_music_profile(CORE, {'bard': 12}, perform_ranks=12)
        by_id = {song['id']: song for song in profile['songs']}
        self.assertEqual(by_id['fascinate']['targets'], 4)
        self.assertEqual(by_id['inspire-greatness']['targets'], 2)
        self.assertEqual(by_id['inspire-heroics']['targets'], 1)
        self.assertEqual(by_id['inspire-courage']['courageBonus'], 2)
        self.assertEqual(by_id['suggestion']['saveDc'], "DC 10 +1/2 bard's level + bard's Cha modifier")
        self.assertEqual(by_id['mass-suggestion']['targets'], 'any number of fascinated creatures')
        self.assertEqual(by_id['countersong']['duration']['rounds'], 10)

    def test_bardic_knowledge_summary(self):
        profile = bardic_music_profile(CORE, {'bard': 3})
        knowledge = profile['bardicKnowledge']
        self.assertEqual(knowledge['levelBonus'], 3)
        self.assertEqual(knowledge['historySynergy'], 2)
        self.assertIn('Int', knowledge['formula'])


class BardicSongEffectsTest(unittest.TestCase):
    def test_inspire_courage_applies_ladder_morale(self):
        for level, magnitude in ((1, 1), (8, 2), (14, 3), (20, 4)):
            effects = bardic_song_effects(CORE, {'bard': level}, song='inspire-courage')
            by_stat = {}
            for effect in effects:
                by_stat.setdefault(effect['statId'], []).append(effect)
            self.assertEqual([effect['amount'] for effect in by_stat['attack']], [magnitude], level)
            self.assertEqual([effect['amount'] for effect in by_stat['weapon-damage']], [magnitude], level)
            self.assertEqual(by_stat['attack'][0]['bonusType'], 'morale')
            for key in ('save:fort', 'save:ref', 'save:will'):
                requires = {tuple(sorted(effect.get('requires', {}).items()))
                            for effect in by_stat[key]}
                self.assertEqual(requires, {(('saveAgainst', 'school:enchantment'),),
                                            (('saveAgainst', 'fear'),)}, (level, key))
                self.assertEqual({effect['amount'] for effect in by_stat[key]}, {magnitude})

    def test_inspire_greatness_and_heroics_ride_typed_rows(self):
        greatness = bardic_song_effects(CORE, {'bard': 9}, song='inspire-greatness')
        by_stat = {effect['statId']: effect for effect in greatness}
        self.assertEqual((by_stat['attack']['amount'], by_stat['attack']['bonusType']), (2, 'competence'))
        self.assertEqual((by_stat['save:fort']['amount'], by_stat['save:fort']['bonusType']), (1, 'competence'))
        heroics = bardic_song_effects(CORE, {'bard': 15}, song='inspire-heroics')
        by_stat = {}
        for effect in heroics:
            by_stat.setdefault(effect['statId'], []).append(effect)
        self.assertEqual((by_stat['ac'][0]['amount'], by_stat['ac'][0]['bonusType']), (4, 'dodge'))
        for key in ('save:fort', 'save:ref', 'save:will'):
            self.assertEqual([(effect['amount'], effect['bonusType']) for effect in by_stat[key]],
                             [(4, 'morale')])

    def test_gates_and_non_self_songs(self):
        with self.assertRaisesRegex(ValueError, 'does not affect the bard'):
            bardic_song_effects(CORE, {'bard': 10}, song='fascinate')
        with self.assertRaisesRegex(ValueError, 'requires bard level 15'):
            bardic_song_effects(CORE, {'bard': 10}, song='inspire-heroics')
        with self.assertRaisesRegex(ValueError, '18 ranks'):
            bardic_song_effects(CORE, {'bard': 15}, song='inspire-heroics', perform_ranks=12)
        self.assertEqual(bardic_song_effects(CORE, {'bard': 15}, song='inspire-heroics',
                                             perform_ranks=18)[0]['statId'], 'ac')
        self.assertEqual(bardic_song_effects(CORE, {'bard': 5}), [])

    def test_class_sheet_modifiers_and_sheet_integration(self):
        calm = class_sheet_modifiers(CORE, {'bard': 8})[0]
        singing = class_sheet_modifiers(CORE, {'bard': 8}, bardic_song='inspire-courage')[0]
        self.assertFalse(any(effect['statId'] in ('attack', 'weapon-damage') for effect in calm))
        self.assertEqual(next(effect['amount'] for effect in singing if effect['statId'] == 'attack'), 2)
        history = dict(characterLevel=8, classLevels={'bard': 8},
                       classBaseCombat=dict(bab=6, fort=3, ref=5, will=4))
        scores = dict(str=10, dex=14, con=12, int=14, wis=10, cha=16)
        quiet = derive_sheet(CORE, history, 'human', scores)
        song = derive_sheet(CORE, history, 'human', scores, bardic_song='inspire-courage')
        self.assertEqual(song['attacks'][0]['attackBonus'], quiet['attacks'][0]['attackBonus'] + 2)
        self.assertEqual(song['attacks'][0]['weaponDamageModifier'],
                         quiet['attacks'][0]['weaponDamageModifier'] + 2)
        self.assertEqual(song['saves']['will'], quiet['saves']['will'])
        hero = derive_sheet(CORE, dict(characterLevel=15, classLevels={'bard': 15},
                                       classBaseCombat=dict(bab=11, fort=5, ref=8, will=6)),
                            'human', scores, bardic_song='inspire-heroics')
        quiet15 = derive_sheet(CORE, dict(characterLevel=15, classLevels={'bard': 15},
                                          classBaseCombat=dict(bab=11, fort=5, ref=8, will=6)),
                               'human', scores)
        self.assertEqual(hero['ac']['normal']['total'], quiet15['ac']['normal']['total'] + 4)
        self.assertEqual(hero['saves']['fort'], quiet15['saves']['fort'] + 4)
