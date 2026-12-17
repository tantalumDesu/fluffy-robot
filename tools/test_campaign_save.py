"""The campaign save/load slice: envelope, fail-closed load, migrations.

The audit's recommendation for making future development easy — nothing can be
used longitudinally until state survives. The round trip must be lossless over
the full composed campaign (party, custody, concealed loot, the clock, a live
encounter mid-round, XP records), and the load must refuse everything the
engine did not mint.
"""
import json
from unittest import TestCase

from tools.core_cache import load_core
from tools.campaign_ledger import (add_party_member, adjust_purses, award_xp,
                                   campaign_day, grant_item, grant_time, new_campaign_ledger,
                                   open_encounter, advance_encounter_turn,
                                   player_campaign_view)
from tools.campaign_save import (CAMPAIGN_SAVE_SCHEMA, load_campaign,
                                 load_campaign_json, save_campaign,
                                 save_campaign_json)
from tools.game_time import end_turn


def composed_campaign(core):
    """A campaign worth saving: party, purse, carried items, and a live
    encounter partway through round two (its turn active on the shared clock),
    with XP records. Returns (ledger, encounter) as the engine threads them."""
    ledger = add_party_member(new_campaign_ledger(day_id=3), 'hero')
    ledger = add_party_member(ledger, 'ally')
    ledger = adjust_purses(core, ledger, {'hero': 60000, 'ally': 20000}, reason='treasure split')
    ledger, key = grant_item(core, ledger, 'magic:potions-oils:mage-armor-potion',
                             dict(kind='carrier', actorId='hero'))
    ledger, encounter = open_encounter(ledger, ['hero', 'orc'])
    ledger, encounter, _, _ = advance_encounter_turn(ledger, encounter)
    encounter, _ = end_turn(encounter)
    ledger, encounter, _, _ = advance_encounter_turn(ledger, encounter)
    ledger = award_xp(ledger, {'hero': 135, 'ally': 135})
    return ledger, encounter


class SaveEnvelopeTest(TestCase):
    """The envelope stamps the schema over a deep copy, live fights included."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def setUp(self):
        self.ledger, self.encounter = composed_campaign(self.core)

    def test_the_envelope_stamps_the_schema(self):
        saved = save_campaign(self.ledger, open_encounters=[self.encounter])
        self.assertEqual(saved['campaignSaveSchema'], CAMPAIGN_SAVE_SCHEMA)
        self.assertEqual(saved['campaign'], self.ledger)
        self.assertEqual(saved['openEncounters'], [self.encounter])
        self.assertEqual(save_campaign(self.ledger)['openEncounters'], [])

    def test_the_snapshot_is_independent_of_later_play(self):
        saved = save_campaign(self.ledger, open_encounters=[self.encounter])
        saved['campaign']['party'].append('latecomer')
        saved['openEncounters'][0]['round'] = 99
        self.assertNotIn('latecomer', self.ledger['party'])
        self.assertNotEqual(self.encounter.get('round'), 99)

    def test_a_player_view_refuses_to_save(self):
        view = player_campaign_view(self.core, self.ledger, 'hero')
        with self.assertRaisesRegex(ValueError, 'clock is DM-side'):
            save_campaign(view)

    def test_non_ledger_state_refuses_to_save(self):
        with self.assertRaisesRegex(ValueError, 'clock is DM-side'):
            save_campaign({'party': ['hero']})

    def test_an_anonymous_open_encounter_refuses_to_save(self):
        with self.assertRaisesRegex(ValueError, 'missing its identity'):
            save_campaign(self.ledger, open_encounters=[{'order': ['hero']}])


class LoadRoundTripTest(TestCase):
    """Save → JSON document → load reproduces the composed campaign exactly,
    and the loaded campaign still operates."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_the_json_round_trip_is_lossless(self):
        ledger, encounter = composed_campaign(self.core)
        document = save_campaign_json(ledger, open_encounters=[encounter])
        loaded, encounters = load_campaign_json(document)
        self.assertEqual(loaded, ledger)
        self.assertEqual(encounters, [encounter])
        self.assertEqual(campaign_day(loaded), 3)
        self.assertEqual(len(loaded['encounters']), 1)

    def test_the_loaded_campaign_operates(self):
        ledger, encounter = composed_campaign(self.core)
        loaded, encounters = load_campaign_json(
            save_campaign_json(ledger, open_encounters=[encounter]))
        # the guards are alive on the loaded state: the encounter owns the
        # clock, the roster governs membership, the ledger takes awards
        with self.assertRaisesRegex(ValueError, 'encounter owns the clock'):
            grant_time(loaded, 'hour', 1, reason='no fighting the clock')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            award_xp(loaded, {'orc': 10})
        # and the saved fight continues on the loaded encounter: the orc's
        # round-one turn was live at save; ending it and advancing starts
        # the hero's second round
        loaded_encounter = encounters[0]
        loaded_encounter, _ = end_turn(loaded_encounter)
        continued, loaded_encounter, _, report = advance_encounter_turn(loaded, loaded_encounter)
        self.assertTrue(report['turnStarted'])
        self.assertEqual(loaded_encounter['round'], 2)
        self.assertEqual(len(continued['encounters']), 1)  # the snapshot stays put

    def test_loading_is_independent_of_the_document(self):
        ledger, encounter = composed_campaign(self.core)
        document = save_campaign_json(ledger, open_encounters=[encounter])
        loaded, _ = load_campaign_json(document)
        loaded['party'].append('mutant')
        again, _ = load_campaign_json(document)
        self.assertNotIn('mutant', again['party'])


class LoadRefusalTest(TestCase):
    """The load fails closed: wrong shape, wrong schema, wrong keys, wrong
    types — anything the engine did not mint refuses."""

    @classmethod
    def setUpClass(cls):
        ledger, encounter = composed_campaign(load_core())
        cls.campaign = save_campaign(ledger, open_encounters=[encounter])

    def setUp(self):
        self.saved = json.loads(json.dumps(self.campaign))

    def test_a_newer_schema_refuses(self):
        self.saved['campaignSaveSchema'] = CAMPAIGN_SAVE_SCHEMA + 1
        with self.assertRaisesRegex(ValueError, 'newer than this engine understands'):
            load_campaign(self.saved)

    def test_an_older_schema_without_a_migration_refuses(self):
        self.saved['campaignSaveSchema'] = 0
        with self.assertRaisesRegex(ValueError, 'No migration path from campaign save schema 0'):
            load_campaign(self.saved)

    def test_a_non_envelope_refuses(self):
        for saved in (None, [], 'save', {}, dict(campaign=self.campaign),
                      dict(campaignSaveSchema=1)):
            with self.assertRaisesRegex(ValueError, 'Not a campaign save'):
                load_campaign(saved)

    def test_a_missing_or_extra_top_level_key_refuses(self):
        missing = dict(self.saved)
        missing['campaign'] = {key: value for key, value in self.saved['campaign'].items()
                               if key != 'rulings'}
        with self.assertRaisesRegex(ValueError, 'missing rulings'):
            load_campaign(missing)
        extra = dict(self.saved)
        extra['campaign'] = dict(self.saved['campaign'], houseRule='counted')
        with self.assertRaisesRegex(ValueError, 'unknown houseRule'):
            load_campaign(extra)

    def test_malformed_records_refuse(self):
        broken = dict(self.saved)
        broken['campaign'] = dict(self.saved['campaign'], party=[('hero', 1)])
        with self.assertRaisesRegex(ValueError, 'party roster in the save is malformed'):
            load_campaign(broken)
        broken['campaign'] = dict(self.saved['campaign'], nextEntryId=0)
        with self.assertRaisesRegex(ValueError, 'entry counter'):
            load_campaign(broken)
        broken['campaign'] = dict(self.saved['campaign'], encounters='none')
        with self.assertRaisesRegex(ValueError, 'encounters records'):
            load_campaign(broken)

    def test_a_broken_clock_refuses(self):
        broken = dict(self.saved)
        broken['campaign'] = dict(self.saved['campaign'], clock=None)
        with self.assertRaisesRegex(ValueError, 'campaign clock is missing'):
            load_campaign(broken)

    def test_malformed_open_encounters_refuse(self):
        for broken in (['fight'], [{'encounterId': 'e'}], 'round two'):
            saved = dict(self.saved, openEncounters=broken)
            with self.assertRaisesRegex(ValueError, 'open encounters in the save are malformed'):
                load_campaign(saved)

    def test_garbage_json_refuses(self):
        with self.assertRaisesRegex(ValueError, 'Not a campaign save'):
            load_campaign_json('{not json')


class MigrationHookTest(TestCase):
    """Schema growth is explicit: a registered step upgrades an older save,
    and the walk refuses at the first missing step."""

    @classmethod
    def setUpClass(cls):
        ledger, _ = composed_campaign(load_core())
        cls.campaign = save_campaign(ledger)['campaign']

    def test_a_registered_migration_upgrades_the_legacy_save(self):
        legacy_campaign = {key: value for key, value in self.campaign.items()
                           if key != 'rulings'}
        document = json.dumps(dict(campaignSaveSchema=0, campaign=legacy_campaign))

        def add_rulings(campaign):
            return dict(campaign, rulings=[])

        loaded, encounters = load_campaign_json(document, migrations={0: add_rulings})
        self.assertEqual(loaded['rulings'], [])
        self.assertEqual(encounters, [])  # a downtime save carries no fights

    def test_the_walk_stops_at_the_first_missing_step(self):
        two_back = dict(campaignSaveSchema=-1, campaign=self.campaign)
        with self.assertRaisesRegex(ValueError, 'No migration path from campaign save schema 0'):
            load_campaign(two_back, migrations={-1: lambda campaign: campaign, 0: None})


class RegisteredStepAndFileTest(TestCase):
    """The registered 1-to-2 step and the file helpers."""

    def setUp(self):
        from tools.campaign_ledger import new_campaign_ledger

        self.campaign = new_campaign_ledger(day_id=3)

    def test_a_schema_one_save_migrates_with_the_registered_step(self):
        legacy = save_campaign(self.campaign)
        for key in ('npcsById', 'encounterPreps', 'customSpellsById', 'customEffects', 'setup'):
            del legacy['campaign'][key]
        legacy['campaignSaveSchema'] = 1
        loaded, encounters = load_campaign(legacy)
        self.assertEqual(loaded['npcsById'], {})
        self.assertIsNone(loaded['setup'])
        self.assertEqual(loaded['customEffects'], [])
        self.assertEqual(encounters, [])

    def test_the_json_document_is_editable(self):
        document = save_campaign_json(self.campaign)
        self.assertIn('\n', document)
        edited = document.replace('"day_id"', '"day_id"')
        loaded, _ = load_campaign_json(edited)
        self.assertEqual(loaded['clock'], self.campaign['clock'])

    def test_the_file_helpers_round_trip(self):
        import os
        import tempfile

        from tools.campaign_save import load_campaign_file, save_campaign_file

        handle, path = tempfile.mkstemp(suffix='.json')
        os.close(handle)
        try:
            save_campaign_file(self.campaign, path)
            loaded, encounters = load_campaign_file(path)
            self.assertEqual(loaded, self.campaign)
            self.assertEqual(encounters, [])
        finally:
            os.remove(path)


class ContentLogMigrationTest(TestCase):
    """Schema 2 saves gain the content provenance log through the registered step."""

    def test_a_schema_two_save_migrates(self):
        from tools.campaign_ledger import new_campaign_ledger

        legacy = save_campaign(new_campaign_ledger(day_id=1))
        del legacy['campaign']['contentLog']
        legacy['campaignSaveSchema'] = 2
        loaded, _ = load_campaign(legacy)
        self.assertEqual(loaded['contentLog'], [])
