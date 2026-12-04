import json
import unittest

from tools.campaign_ledger import (add_party_member, award_xp, campaign_xp_totals,
                                   grant_item, identify_item, new_campaign_ledger,
                                   player_campaign_view, record_ruling, remove_party_member,
                                   set_campaign_day)
from tools.organize_core import PATH

CORE = json.loads(PATH.read_bytes())


class CampaignLedgerTest(unittest.TestCase):
    """The DM layer's authoritative ledger: roster, grants, identification,
    XP, rulings — and a player view that never carries DM-private state."""

    def member(self, ledger, actor_id='hero'):
        return add_party_member(ledger, actor_id)

    def test_campaign_day_never_moves_backwards(self):
        ledger = set_campaign_day(new_campaign_ledger(), 5)
        self.assertEqual(ledger['dayId'], 5)
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            set_campaign_day(ledger, 4)
        with self.assertRaisesRegex(ValueError, 'campaign day number'):
            set_campaign_day(ledger, 'monday')

    def test_party_roster_and_leaving_with_gear(self):
        ledger = self.member(new_campaign_ledger())
        with self.assertRaisesRegex(ValueError, 'already in the party'):
            self.member(ledger)
        ledger, key = grant_item(CORE, ledger, 'magic:wondrous:broom-of-flying',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'still holds 1 item'):
            remove_party_member(CORE, ledger, 'hero')
        left = remove_party_member(CORE, ledger, 'hero',
                                   drop_location=dict(kind='world', locationId='camp'))
        self.assertEqual(left['party'], [])
        self.assertEqual(left['inventory']['itemsByInstanceId'][key]['location']['kind'], 'world')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            remove_party_member(CORE, left, 'hero')

    def test_cursed_grants_conceal_and_the_view_hides_them(self):
        ledger = self.member(new_campaign_ledger())
        ledger, net = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, cloak = grant_item(CORE, ledger, 'magic:cursed:ring-of-clumsiness',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero',
                                   apparent_name='Silver ring')
        view = player_campaign_view(CORE, ledger, 'hero')
        rows = {row['instanceId']: row for row in view['inventory']}
        self.assertEqual(rows[net]['name'], 'Unidentified item')
        self.assertNotIn('itemId', rows[net])
        self.assertEqual(rows[cloak]['name'], 'Silver ring')
        # The player boundary serializes clean: no rulings, no ledger dump.
        self.assertEqual(json.loads(json.dumps(view)), view)
        self.assertNotIn('rulings', json.dumps(view))

    def test_identify_rolls_one_percent_per_caster_level_on_cursed_items(self):
        ledger = self.member(new_campaign_ledger())
        ledger, key = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Old net')
        with self.assertRaisesRegex(ValueError, '1%-per-caster-level chance'):
            identify_item(CORE, ledger, key, spell_id='identify', caster_level=12)
        with self.assertRaisesRegex(ValueError, 'caster level for the 1%'):
            identify_item(CORE, ledger, key, spell_id='identify', roll_percent=5)
        missed = identify_item(CORE, ledger, key, spell_id='identify',
                               caster_level=12, roll_percent=15)
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, missed, 'hero')['inventory']}
        self.assertEqual(rows[key]['name'], 'Old net')
        self.assertNotIn('itemId', rows[key])
        self.assertEqual(missed['identifications'][0]['revealed'], False)
        seen = identify_item(CORE, missed, key, spell_id='identify',
                             caster_level=12, roll_percent=10)
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, seen, 'hero')['inventory']}
        self.assertEqual(rows[key]['name'], 'Net of Snaring')
        self.assertEqual(rows[key]['itemId'], 'magic:cursed:net-of-snaring')
        self.assertEqual(seen['identifications'][1]['revealed'], True)

    def test_identify_reveals_non_cursed_items_without_a_roll(self):
        ledger = self.member(new_campaign_ledger())
        ledger, key = grant_item(CORE, ledger, 'magic:wondrous:broom-of-flying',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Broom')
        ledger = identify_item(CORE, ledger, key, spell_id='identify')
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, ledger, 'hero')['inventory']}
        self.assertEqual(rows[key]['name'], 'Broom of flying')
        with self.assertRaisesRegex(ValueError, 'not concealed'):
            identify_item(CORE, ledger, key, spell_id='identify')

    def test_analyze_dweomer_needs_the_confirmed_save_outcome(self):
        ledger = self.member(new_campaign_ledger())
        ledger, key = grant_item(CORE, ledger, 'magic:cursed:stone-of-weight-loadstone',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'Confirm the Will save outcome'):
            identify_item(CORE, ledger, key, spell_id='analyze-dweomer')
        resisted = identify_item(CORE, ledger, key, spell_id='analyze-dweomer', save_failed=False)
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, resisted, 'hero')['inventory']}
        self.assertEqual(rows[key]['name'], 'Unidentified item')
        revealed = identify_item(CORE, resisted, key, spell_id='analyze-dweomer', save_failed=True)
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, revealed, 'hero')['inventory']}
        self.assertEqual(rows[key]['name'], 'Stone of Weight (Loadstone)')

    def test_identification_records_carry_the_audit_facts(self):
        ledger = self.member(new_campaign_ledger())
        ledger, key = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger = identify_item(CORE, ledger, key, spell_id='identify',
                               caster_level=9, roll_percent=3)
        record = ledger['identifications'][0]
        self.assertEqual((record['entryId'], record['dayId'], record['instanceId'],
                          record['spellId'], record['casterLevel'], record['rollPercent'],
                          record['revealed']),
                         (1, 0, key, 'identify', 9, 3, True))

    def test_xp_ledger_totals_and_isolation(self):
        ledger = self.member(new_campaign_ledger())
        ledger = self.member(ledger, 'ally')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            award_xp(ledger, {'stranger': 500})
        with self.assertRaisesRegex(ValueError, 'positive whole numbers'):
            award_xp(ledger, {'hero': 0})
        ledger = award_xp(ledger, {'hero': 1200})
        ledger = award_xp(ledger, {'hero': 300, 'ally': 1500})
        self.assertEqual(campaign_xp_totals(ledger), {'hero': 1500, 'ally': 1500})
        self.assertEqual(player_campaign_view(CORE, ledger, 'hero')['xp'], 1500)
        self.assertEqual(player_campaign_view(CORE, ledger, 'ally')['xp'], 1500)
        # Entry ids share one monotonic counter across every record kind.
        self.assertEqual(ledger['xpLedger'][0]['entryId'], 1)
        self.assertEqual(ledger['xpLedger'][1]['entryId'], 2)

    def test_rulings_log_stays_out_of_player_views(self):
        ledger = self.member(new_campaign_ledger())
        secret = 'The loadstone stays: the failed identify is not announced.'
        ledger = record_ruling(ledger, secret, context=dict(instance='x'))
        with self.assertRaisesRegex(ValueError, 'Record what the ruling decided'):
            record_ruling(ledger, '   ')
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertNotIn(secret, json.dumps(view))
        self.assertEqual(ledger['rulings'][0]['text'], secret)

    def test_player_view_refuses_non_members_and_lists_the_party(self):
        ledger = new_campaign_ledger()
        ledger = self.member(ledger)
        ledger = self.member(ledger, 'ally')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            player_campaign_view(CORE, ledger, 'stranger')
        view = player_campaign_view(CORE, ledger, 'ally')
        self.assertEqual(view['party'], ['ally', 'hero'])
        self.assertEqual(view['dayId'], 0)


if __name__ == '__main__':
    unittest.main()
