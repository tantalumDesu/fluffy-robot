"""The player-side save: format round-trip, fail-closed load, ledger import."""
import json
import unittest

from tools.campaign_ledger import new_campaign_ledger
from tools.core_cache import load_core
from tools.item_custody import add_item
from tools.player_save import (apply_players_to_ledger, load_players_json,
                               player_record, save_players_json)

CORE = load_core()

BUILD = dict(raceId='human', abilityScores=dict(str=14, dex=12, con=13, int=10, wis=11, cha=9),
             classChoices=['fighter', 'fighter', 'fighter'], xp=3000,
             enabledRuleOptionIds=['reputation'], bonusLanguages=['Draconic'],
             literacyPurchased=False)


def hero_with_entourage():
    return dict(
        actorId='aria', build=BUILD,
        actors=[
            dict(actorId='aria', role='character', name='Aria'),
            dict(actorId='whisper', role='familiar', masterActorId='aria', name='Whisper'),
            dict(actorId='stout', role='animal-companion', masterActorId='aria'),
            dict(actorId='dawn', role='mount', masterActorId='aria', name='Dawn'),
            dict(actorId='mule', role='beast-of-burden', masterActorId='aria')],
        vehicleAssignments={'wagon-1': ['mule', 'dawn']})


class PlayerFormatTest(unittest.TestCase):
    def test_the_record_round_trips_through_json(self):
        record = player_record(CORE, **hero_with_entourage())
        document = save_players_json([record])
        loaded = load_players_json(document)
        self.assertEqual(loaded, [record])
        parsed = json.loads(document)
        self.assertEqual(parsed['playerSaveSchema'], 1)

    def test_the_build_records_inputs_not_totals(self):
        record = player_record(CORE, **hero_with_entourage())
        self.assertEqual(record['build']['classChoices'], ['fighter', 'fighter', 'fighter'])
        self.assertEqual(record['build']['raceId'], 'human')
        self.assertEqual(record['build']['bonusLanguages'], ['Draconic'])
        self.assertIsNone(record['build']['racialHitDice'])

    def test_a_player_without_actors_gets_its_character_lead(self):
        record = player_record(CORE, actorId='aria', build=BUILD)
        self.assertEqual(record['actors'][0],
                         dict(actorId='aria', role='character', masterActorId=None,
                              name=None, currentHp=None, negativeLevels=None,
                              abilityDamage={}, actorState=None))

    def test_fail_closed_validation(self):
        with self.assertRaisesRegex(ValueError, 'Unknown race id'):
            player_record(CORE, actorId='aria', build=dict(BUILD, raceId='gray-elf'))
        with self.assertRaisesRegex(ValueError, 'Unknown rules variant'):
            player_record(CORE, actorId='aria',
                          build=dict(BUILD, enabledRuleOptionIds=['spell-points']))
        with self.assertRaisesRegex(ValueError, 'classChoices'):
            player_record(CORE, actorId='aria', build=dict(BUILD, classChoices=[]))
        with self.assertRaisesRegex(ValueError, 'Unknown actor role'):
            player_record(CORE, actorId='aria', build=BUILD,
                          actors=[dict(actorId='aria', role='character'),
                                  dict(actorId='x', role='cohorts')])
        with self.assertRaisesRegex(ValueError, 'master link'):
            player_record(CORE, actorId='aria', build=BUILD,
                          actors=[dict(actorId='aria', role='character'),
                                  dict(actorId='pup', role='mount')])
        with self.assertRaisesRegex(ValueError, 'exactly one character'):
            player_record(CORE, actorId='aria', build=BUILD,
                          actors=[dict(actorId='aria', role='character'),
                                  dict(actorId='b', role='character')])
        with self.assertRaisesRegex(ValueError, 'custody state shape'):
            player_record(CORE, actorId='aria', build=BUILD,
                          inventory=dict(itemsByInstanceId={}))

    def test_the_envelope_refuses_doubles_and_wrong_schemas(self):
        record = player_record(CORE, **hero_with_entourage())
        document = save_players_json([record])
        doubled = json.loads(document)
        doubled['players'].append(json.loads(document)['players'][0])
        with self.assertRaisesRegex(ValueError, 'Duplicate player'):
            load_players_json(json.dumps(doubled))
        wrong = json.loads(document)
        wrong['playerSaveSchema'] = 2
        with self.assertRaisesRegex(ValueError, 'schema'):
            load_players_json(json.dumps(wrong))


class LedgerImportTest(unittest.TestCase):
    def test_authored_players_import_into_a_campaign(self):
        record = player_record(CORE, **hero_with_entourage())
        inventory, instance_id = add_item(
            CORE, new_campaign_ledger()['inventory'], 'weapon:longsword',
            dict(kind='carrier', actorId='aria'))
        record['inventory'] = inventory
        ledger = apply_players_to_ledger(CORE, new_campaign_ledger(day_id=1), [record])
        self.assertIn('aria', ledger['party'])
        self.assertEqual(
            ledger['inventory']['itemsByInstanceId'][instance_id]['itemId'], 'weapon:longsword')

    def test_imports_never_overwrite_play(self):
        record = player_record(CORE, actorId='aria', build=BUILD)
        ledger = apply_players_to_ledger(CORE, new_campaign_ledger(), [record])
        with self.assertRaisesRegex(ValueError, 'already in the party'):
            apply_players_to_ledger(CORE, ledger, [record])
        inventory, instance_id = add_item(
            CORE, new_campaign_ledger()['inventory'], 'weapon:longsword',
            dict(kind='carrier', actorId='aria'))
        first = player_record(CORE, actorId='aria', build=BUILD, inventory=inventory)
        second = player_record(CORE, actorId='ben', build=BUILD, inventory=inventory)
        with self.assertRaisesRegex(ValueError, 'already holds instance'):
            apply_players_to_ledger(
                CORE, apply_players_to_ledger(CORE, new_campaign_ledger(), [first]), [second])


if __name__ == '__main__':
    unittest.main()
