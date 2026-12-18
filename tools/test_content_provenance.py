"""Campaign content provenance: resolution, the content log, and the allowlist."""
import unittest

from tools.campaign_ledger import grant_item, new_campaign_ledger
from tools.campaign_setup import check_content_allowed, new_campaign_setup
from tools.content_provenance import (content_provenance, logged_subjects,
                                     record_content)
from tools.core_cache import load_core
from tools.custom_definitions import define_custom_item, define_custom_spell
from tools.encounter_prep import prep_encounter, record_encounter_prep
from tools.player_save import apply_players_to_ledger

CORE = load_core()

BUILD = dict(raceId='human', classChoices=['fighter', 'fighter'])


class ResolutionTest(unittest.TestCase):
    def test_canon_records_resolve_to_their_printed_provenance(self):
        orc = content_provenance(CORE, 'monster', 'orc')
        self.assertEqual(orc['origin'], 'canon')
        self.assertEqual(orc['sources'], [dict(file='MONSTER MANUAL OPQR.txt', line=272)])
        self.assertEqual(content_provenance(CORE, 'item', 'weapon:longsword')['sources'],
                         [dict(file='WEAPONS.txt', line=136)])
        self.assertEqual(content_provenance(CORE, 'feat', 'power-attack')['sources'],
                         [dict(file='FEATS.txt', line=702)])
        self.assertEqual(content_provenance(CORE, 'spell', 'bless')['sources'],
                         [dict(file='SPELLBOOK.txt')])
        self.assertEqual(content_provenance(CORE, 'race', 'human')['sources'],
                         [dict(file='RACES.txt')])
        self.assertEqual(content_provenance(CORE, 'class', 'fighter')['sources'],
                         [dict(file='FIGHTER.txt')])

    def test_campaign_definitions_are_the_dms_own(self):
        inventory, key = define_custom_item(
            CORE, new_campaign_ledger()['inventory'], name='Lantern of the Long Night',
            description='A brass lantern.')
        item = content_provenance(CORE, 'item', key, inventory=inventory)
        self.assertEqual(item['origin'], 'campaign')
        self.assertEqual(item['sources'], [])
        self.assertEqual(item['name'], 'Lantern of the Long Night')

    def test_unknown_content_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'Unknown content kind'):
            content_provenance(CORE, 'prestige-class', 'archmage')
        with self.assertRaisesRegex(ValueError, 'Unknown monster id'):
            content_provenance(CORE, 'monster', 'dragon-turtle-king')


class ContentLogTest(unittest.TestCase):
    def test_grants_log_where_the_item_came_from(self):
        ledger, _ = grant_item(CORE, new_campaign_ledger(day_id=2), 'weapon:longsword',
                               dict(kind='carrier', actorId='hero'))
        entry = ledger['contentLog'][0]
        self.assertEqual(entry['how'], 'grant')
        self.assertEqual(entry['dayId'], 2)
        self.assertEqual(entry['subjects'][0]['sources'],
                         [dict(file='WEAPONS.txt', line=136)])

    def test_player_imports_log_races_and_classes(self):
        ledger = apply_players_to_ledger(
            CORE, new_campaign_ledger(),
            [dict(actorId='aria', build=BUILD)])
        subjects = logged_subjects(ledger)
        self.assertEqual([(s['kind'], s['id']) for s in subjects],
                         [('race', 'human'), ('class', 'fighter')])
        self.assertEqual(ledger['contentLog'][0]['how'], 'player-import')
        self.assertEqual(subjects[1]['sources'], [dict(file='FIGHTER.txt')])

    def test_encounter_preps_log_their_monsters_with_provenance(self):
        plan = prep_encounter(CORE, partyLevel=3,
                              roster=[dict(monsterId='ogre', count=1)])
        self.assertEqual(plan['roster'][0]['sources'],
                         [dict(file='MONSTER MANUAL OPQR.txt', line=5)])
        ledger = record_encounter_prep(new_campaign_ledger(), plan, reason='Ambush')
        entry = ledger['contentLog'][0]
        self.assertEqual(entry['how'], 'encounter-prep')
        self.assertEqual(entry['subjects'][0]['id'], 'ogre')

    def test_custom_definitions_log_the_campaign_as_their_origin(self):
        ledger, key = define_custom_spell(new_campaign_ledger(), name='Frostward',
                                          description='Wards one creature.')
        subject = logged_subjects(ledger)[0]
        self.assertEqual((subject['kind'], subject['id'], subject['origin']),
                         ('spell', key, 'campaign'))

    def test_record_content_resolves_against_the_core(self):
        ledger = record_content(new_campaign_ledger(), CORE,
                                subjects=[('feat', 'power-attack')], how='player-import')
        self.assertEqual(logged_subjects(ledger)[0]['sources'],
                         [dict(file='FEATS.txt', line=702)])
        with self.assertRaisesRegex(ValueError, 'needs the core'):
            record_content(new_campaign_ledger(), subjects=[('feat', 'power-attack')],
                           how='player-import')


class ContentAllowlistTest(unittest.TestCase):
    def test_the_setup_cross_checks_logged_content(self):
        setup = new_campaign_setup(
            name='Core humans only', allowedSourceFiles=['RACES.txt', 'FEATS.txt'])
        self.assertEqual(
            check_content_allowed(CORE, setup, content=[
                ('race', 'human'), ('feat', 'power-attack')]), [])
        violations = check_content_allowed(CORE, setup, content=[
            ('item', 'weapon:longsword'), ('monster', 'orc')])
        self.assertEqual(violations, [
            "Content not allowed at this table: item 'weapon:longsword' — "
            "Source not allowed at this table: 'WEAPONS.txt'",
            "Content not allowed at this table: monster 'orc' — "
            "Source not allowed at this table: 'MONSTER MANUAL OPQR.txt'"])

    def test_campaign_content_passes_and_unknown_provenance_fails_closed(self):
        setup = new_campaign_setup(name='Core only', allowedSourceFiles=['RACES.txt'])
        custom = dict(kind='spell', id='custom:1', name='Frostward', origin='campaign')
        self.assertEqual(check_content_allowed(CORE, setup, content=[custom]), [])
        unresolved = dict(kind='feat', id='power-attack', origin='canon', sources=())
        self.assertEqual(check_content_allowed(CORE, setup, content=[unresolved]),
                         ["Provenance unknown for feat 'power-attack'"])
        self.assertEqual(check_content_allowed(CORE, setup, content=[('feat', 'no-such-feat')]),
                         ["Unknown feat id: 'no-such-feat'"])


if __name__ == '__main__':
    unittest.main()
