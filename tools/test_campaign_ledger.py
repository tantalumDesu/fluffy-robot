import json
import unittest

from tools.campaign_ledger import (add_party_member, adjust_purses, advance_encounter_turn,
                                   award_xp, begin_delayed_activation, bind_intelligence, campaign_day,
                                   close_encounter, grant_time, open_encounter,
                                   campaign_xp_totals, complete_delayed_activation, confirm_leave_behind,
                                   grant_item, identify_item, interrupt_delayed_activation,
                                   new_campaign_ledger, player_campaign_view, purchase_for,
                                   record_ruling, remove_party_member, sell_to,
                                   set_campaign_day, share_identification)
from tools.item_custody import equip_item
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class CampaignLedgerTest(unittest.TestCase):
    """The DM layer's authoritative ledger: roster, grants, identification,
    XP, rulings — and a player view that never carries DM-private state."""

    def member(self, ledger, actor_id='hero'):
        return add_party_member(ledger, actor_id)

    def test_campaign_day_never_moves_backwards(self):
        ledger = set_campaign_day(new_campaign_ledger(), 5, reason='A week on the road')
        self.assertEqual(campaign_day(ledger), 5)
        entry = ledger['timePassage'][0]
        self.assertEqual((entry['kind'], entry['toDayId'], entry['elapsedSeconds']),
                         ('set-day', 5, 5 * 86400))
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            set_campaign_day(ledger, 4, reason='no')
        with self.assertRaisesRegex(ValueError, 'campaign day number'):
            set_campaign_day(ledger, 'monday', reason='x')
        with self.assertRaisesRegex(ValueError, 'Record why time passes'):
            set_campaign_day(ledger, 6, reason='   ')

    def test_time_passage_is_a_recorded_dm_grant(self):
        ledger = self.member(new_campaign_ledger())
        # DM fiat: the world moving forward, recorded with its reason.
        ledger, view = grant_time(ledger, 'hour', 3, reason='The watch passes uneventfully')
        self.assertEqual(view['elapsedSeconds'], 3 * 3600)
        entry = ledger['timePassage'][-1]
        self.assertEqual((entry['kind'], entry['unit'], entry['amount']),
                         ('window', 'hour', 3))
        self.assertEqual(entry['reason'], 'The watch passes uneventfully')
        self.assertEqual(entry['stoppedAtDeadlineIds'], [])
        with self.assertRaisesRegex(ValueError, 'rounds, minutes, hours, days, or weeks'):
            grant_time(ledger, 'fortnight', 1, reason='no such unit')
        with self.assertRaisesRegex(ValueError, 'positive whole amount'):
            grant_time(ledger, 'hour', 0, reason='x')
        with self.assertRaisesRegex(ValueError, 'Record why time passes'):
            grant_time(ledger, 'hour', 1, reason='   ')

    def test_fiat_never_overrules_a_rule_owned_duration(self):
        # An augury scroll quoted at one minute (SPELLBOOK.txt) completes only
        # when a full minute has actually passed: a granted half-minute leaves
        # it unfinished — never accelerated — and the second grant lets it
        # fall due.
        ledger = self.member(new_campaign_ledger())
        from tools.scroll_inscriptions import register_scroll
        ledger['inventory'], key = register_scroll(
            CORE, ledger['inventory'], 'hero', 'magic:divine-scrolls:1:bless',
            [dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5)])
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', key,
                                         hand='primary', held=True)
        facts = dict(deciphered=True, canRead=True, tradition='divine', spellListId='cleric',
                     abilityScore=14, casterLevel=5)
        ledger = begin_delayed_activation(CORE, ledger, 'hero', key, attempt_id='d1',
                                          target_id='hero', target_confirmed=True,
                                          scroll_access=facts, entry_index=0,
                                          caller_provokes=True)
        ledger, _ = grant_time(ledger, 'round', 5, reason='Thirty seconds pass')
        with self.assertRaisesRegex(ValueError, 'not yet due'):
            complete_delayed_activation(CORE, ledger, 'd1', roll_die=lambda s: 3,
                                        outcome='resolved-by-table')
        ledger, view = grant_time(ledger, 'round', 5, reason='The full minute passes')
        entry = ledger['timePassage'][-1]
        self.assertEqual(entry['stoppedAtDeadlineIds'], ['item-activation:d1'])
        self.assertEqual(entry['elapsedSeconds'], 30)
        self.assertEqual([d['deadlineId'] for d in view['dueDeadlines']], ['item-activation:d1'])
        ledger, _, receipt = complete_delayed_activation(CORE, ledger, 'd1', roll_die=lambda s: 3,
                                                         outcome='resolved-by-table')
        self.assertEqual(receipt['status'], 'resolved-by-table')

    def test_combat_resolves_on_the_campaign_clock(self):
        # Combat runs on the same timeline the players experience: opening an
        # encounter locks the clock against fiat, rounds move the clock turn
        # by turn, and closing returns downtime time-grants.
        ledger = self.member(new_campaign_ledger())
        ledger, encounter = open_encounter(ledger, ['hero', 'orc'])
        self.assertEqual(ledger['encounters'][0]['kind'], 'opened')
        with self.assertRaisesRegex(ValueError, 'encounter owns the clock'):
            grant_time(ledger, 'hour', 1, reason='no fighting the clock')
        with self.assertRaisesRegex(ValueError, 'encounter owns the clock'):
            set_campaign_day(ledger, 3, reason='no skipping the fight')
        # Turns cycle the roster; a new round begins only after every actor
        # has acted, and the round boundary is six seconds of clock.
        from tools.game_time import end_turn
        for _ in range(4):
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            if not report['turnStarted']:
                break
            self.assertEqual(ledger['clock']['gameSeconds'],
                             (encounter['round'] - 1) * 6)
            encounter, _ = end_turn(encounter)
            if encounter['round'] == 2:
                break
        self.assertEqual(encounter['round'], 2)
        self.assertEqual(ledger['clock']['gameSeconds'], 6)
        # Closing at a confirmed end time; then fiat is available again.
        ledger, report = close_encounter(ledger, encounter,
                                         end_seconds=ledger['clock']['gameSeconds'] + 30)
        self.assertTrue(report['encounterClosed'])
        self.assertEqual(ledger['encounters'][1]['kind'], 'closed')
        ledger, view = grant_time(ledger, 'hour', 1, reason='After the fight')
        self.assertEqual(view['elapsedSeconds'], 3600)

    def test_party_roster_and_leaving_with_gear(self):
        ledger = self.member(new_campaign_ledger())
        with self.assertRaisesRegex(ValueError, 'already in the party'):
            self.member(ledger)
        ledger, key = grant_item(CORE, ledger, 'magic:wondrous:broom-of-flying',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        left = remove_party_member(CORE, ledger, 'hero')
        self.assertEqual(left['party'], [])
        self.assertEqual(left['inventory']['itemsByInstanceId'][key]['location']['kind'], 'world')
        self.assertNotIn('locationId', left['inventory']['itemsByInstanceId'][key]['location'])
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            remove_party_member(CORE, left, 'hero')

    def test_leaving_a_party_member_keeps_containers_intact(self):
        from tools.item_custody import inventory_for
        ledger = self.member(new_campaign_ledger())
        ledger, bag = grant_item(CORE, ledger, 'gear:backpack-empty',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, dagger = grant_item(CORE, ledger, 'weapon:dagger',
                                    dict(kind='container', containerInstanceId=bag),
                                    owner_id='hero')
        left = remove_party_member(CORE, ledger, 'hero')
        self.assertEqual(left['inventory']['itemsByInstanceId'][bag]['location'],
                         dict(kind='world', dropped=True, droppedByActorId='hero'))
        self.assertEqual(left['inventory']['itemsByInstanceId'][dagger]['location'],
                         dict(kind='container', containerInstanceId=bag))
        self.assertEqual(inventory_for(CORE, left['inventory'], 'hero')['droppedInstanceIds'],
                         [bag, dagger])

    def test_purchase_for_holds_purchased_vehicles_in_world_custody(self):
        from tools.item_custody import inventory_for
        ledger = self.member(new_campaign_ledger())
        ledger = adjust_purses(CORE, ledger, {'hero': 2_000_000}, reason='A cart is bought')
        ledger = purchase_for(CORE, ledger, 'hero', {'gear:cart': 1})
        key, = ledger['purchases'][-1]['lines'][0]['instanceIds']
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][key]['location'],
                         dict(kind='world', stored=True, storedByActorId='hero'))
        self.assertEqual(inventory_for(CORE, ledger['inventory'], 'hero')['storedInstanceIds'],
                         [key])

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

    def test_identify_reveals_only_to_the_casting_observer(self):
        ledger = self.member(new_campaign_ledger())
        ledger = self.member(ledger, 'ally')
        ledger, key = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='ally'), owner_id='ally',
                                 apparent_name='Old net')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            identify_item(CORE, ledger, key, spell_id='identify', caster_level=10,
                          roll_percent=5, observer_id='stranger')
        revealed = identify_item(CORE, ledger, key, spell_id='identify', caster_level=10,
                                 roll_percent=5, observer_id='hero')
        # The caster learned it; the carrier still sees the apparent name.
        presentation = revealed['inventory']['itemsByInstanceId'][key]['lootPresentation']
        self.assertEqual(presentation['revealedTo'], ['hero'])
        self.assertFalse(presentation['revealed'])
        ally_rows = {r['instanceId']: r for r in player_campaign_view(CORE, revealed, 'ally')['inventory']}
        self.assertEqual(ally_rows[key]['name'], 'Old net')
        self.assertNotIn('itemId', ally_rows[key])
        self.assertEqual(revealed['identifications'][0]['observerId'], 'hero')
        # A failed attempt records the observer but conceals from everyone.
        ledger, other = grant_item(CORE, revealed, 'magic:cursed:stone-of-weight-loadstone',
                                   dict(kind='carrier', actorId='ally'), owner_id='ally')
        missed = identify_item(CORE, ledger, other, spell_id='identify', caster_level=5,
                               roll_percent=80, observer_id='hero')
        self.assertEqual(missed['identifications'][-1]['observerId'], 'hero')
        self.assertEqual(missed['identifications'][-1]['revealed'], False)
        self.assertEqual(missed['inventory']['itemsByInstanceId'][other]
                         ['lootPresentation'].get('revealedTo', ()), [])

    def test_share_identification_widens_and_records(self):
        ledger = self.member(new_campaign_ledger())
        ledger = self.member(ledger, 'ally')
        ledger, key = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='ally'), owner_id='ally')
        ledger = identify_item(CORE, ledger, key, spell_id='identify', caster_level=10,
                               roll_percent=5, observer_id='hero')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            share_identification(ledger, key, observers=['stranger'])
        with self.assertRaisesRegex(ValueError, 'non-empty list'):
            share_identification(ledger, key, observers=[])
        shared = share_identification(ledger, key, observers=['ally'])
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, shared, 'ally')['inventory']}
        self.assertEqual(rows[key]['itemId'], 'magic:cursed:net-of-snaring')
        self.assertEqual(shared['reveals'][0]['observers'], ['ally'])
        # Sharing is cumulative and the presentation stays concealed until public.
        self.assertFalse(shared['inventory']['itemsByInstanceId'][key]
                         ['lootPresentation']['revealed'])
        wider = share_identification(shared, key, observers=['ally', 'hero'])
        self.assertEqual(wider['reveals'][1]['observers'], ['ally', 'hero'])
        # A public share supersedes the observer list.
        public = share_identification(wider, key)
        self.assertTrue(public['inventory']['itemsByInstanceId'][key]
                        ['lootPresentation']['revealed'])
        self.assertIsNone(public['reveals'][2]['observers'])
        # Non-cursed, never-concealed items have nothing to share.
        ledger, broom = grant_item(CORE, public, 'magic:wondrous:broom-of-flying',
                                   dict(kind='carrier', actorId='ally'), owner_id='ally')
        with self.assertRaisesRegex(ValueError, 'concealed'):
            share_identification(public, broom)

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

    def test_purchase_debits_the_purse_and_grants_each_unit(self):
        ledger = self.member(new_campaign_ledger())
        ledger['inventory']['balancesCp']['hero'] = 50000
        arrows, mace = 'weapon:arrows-20', 'weapon:mace-heavy'
        prices = {k: CORE['inventory']['itemsById'][k]['priceCp'] for k in (arrows, mace)}
        ledger = purchase_for(CORE, ledger, 'hero', {arrows: 2, mace: 1})
        entry = ledger['purchases'][0]
        self.assertEqual(entry['totalCp'], prices[arrows] * 2 + prices[mace])
        self.assertEqual(entry['resultingBalanceCp'], 50000 - entry['totalCp'])
        self.assertEqual(ledger['inventory']['balancesCp']['hero'], entry['resultingBalanceCp'])
        for line in entry['lines']:
            self.assertEqual(len(line['instanceIds']), line['quantity'])
        rows = player_campaign_view(CORE, ledger, 'hero')['inventory']
        self.assertEqual([row['itemId'] for row in rows],
                         [arrows, arrows, mace])
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            purchase_for(CORE, ledger, 'stranger', {arrows: 1})
        broke = self.member(new_campaign_ledger())
        broke['inventory']['balancesCp']['hero'] = 1
        with self.assertRaisesRegex(ValueError, 'Insufficient funds'):
            purchase_for(CORE, broke, 'hero', {mace: 1})

    def test_sale_credits_the_purse_and_transfers_to_the_merchant(self):
        ledger = self.member(new_campaign_ledger())
        mace = 'weapon:mace-heavy'
        listed = CORE['inventory']['itemsById'][mace]['priceCp']
        ledger['inventory']['balancesCp']['hero'] = listed
        ledger = purchase_for(CORE, ledger, 'hero', {mace: 1})
        self.assertEqual(ledger['inventory']['balancesCp']['hero'], 0)
        key = ledger['purchases'][0]['lines'][0]['instanceIds'][0]
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            sell_to(CORE, ledger, 'stranger', 'blacksmith', [key])
        ledger = sell_to(CORE, ledger, 'hero', 'blacksmith', [key])
        entry = ledger['sales'][0]
        self.assertEqual(entry['totalCp'], listed // 2)
        self.assertEqual(entry['resultingBalanceCp'], listed // 2)
        self.assertEqual(ledger['inventory']['balancesCp']['hero'], listed // 2)
        moved = ledger['inventory']['itemsByInstanceId'][key]['location']
        self.assertEqual(moved, dict(kind='carrier', actorId='blacksmith'))
        # Cursed loot has no listed sale basis and refuses in the quote.
        ledger, cursed = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'no listed sale basis'):
            sell_to(CORE, ledger, 'hero', 'blacksmith', [cursed])

    def test_treasure_adjustments_are_recorded_rulings(self):
        ledger = self.member(new_campaign_ledger())
        ledger = self.member(ledger, 'ally')
        with self.assertRaisesRegex(ValueError, 'nonzero whole copper'):
            adjust_purses(CORE, ledger, {'hero': 0}, reason='nothing')
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            adjust_purses(CORE, ledger, {'stranger': 500}, reason='no')
        with self.assertRaisesRegex(ValueError, 'Record why'):
            adjust_purses(CORE, ledger, {'hero': 500}, reason='  ')
        ledger['inventory']['balancesCp']['hero'] = 100
        with self.assertRaisesRegex(ValueError, 'Insufficient funds'):
            adjust_purses(CORE, ledger, {'hero': -200}, reason='party expense')
        ledger = adjust_purses(CORE, ledger, {'hero': 300, 'ally': 200}, reason='Goblin hoard')
        self.assertEqual(ledger['inventory']['balancesCp']['hero'], 400)
        entry = ledger['treasure'][0]
        self.assertEqual((entry['adjustments'], entry['reason'], entry['dayId']),
                         ({'hero': 300, 'ally': 200}, 'Goblin hoard', 0))
        self.assertNotIn(json.dumps(entry), json.dumps(player_campaign_view(CORE, ledger, 'hero')))

    def test_long_activations_run_on_the_campaign_clock(self):
        ledger = self.member(new_campaign_ledger())
        from tools.scroll_inscriptions import register_scroll
        ledger['inventory'], key = register_scroll(
            CORE, ledger['inventory'], 'hero', 'magic:divine-scrolls:1:bless',
            [dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5)])
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', key,
                                         hand='primary', held=True)
        facts = dict(deciphered=True, canRead=True, tradition='divine', spellListId='cleric',
                     abilityScore=14, casterLevel=5)
        with self.assertRaisesRegex(ValueError, 'not in the party'):
            begin_delayed_activation(CORE, ledger, 'stranger', key, attempt_id='d1',
                                     target_id='hero', target_confirmed=True,
                                     scroll_access=facts, entry_index=0)
        ledger = begin_delayed_activation(CORE, ledger, 'hero', key, attempt_id='d1',
                                          target_id='hero', target_confirmed=True,
                                          scroll_access=facts, entry_index=0,
                                          caller_provokes=True)
        self.assertEqual(list(ledger['clock']['deadlinesById']), ['item-activation:d1'])
        self.assertEqual(ledger['activations'][0]['status'], 'reserved')
        self.assertEqual(ledger['activations'][0]['completesAtGameSeconds'], 60)
        # The granted day stops at the one-minute deadline, not the full day.
        ledger, view = grant_time(ledger, 'day', 1, reason='Waiting on the ritual')
        self.assertEqual(view['elapsedSeconds'], 60)
        self.assertEqual(view['remainingSeconds'], 86340)
        self.assertEqual(campaign_day(ledger), 0)
        self.assertEqual([d['deadlineId'] for d in view['dueDeadlines']], ['item-activation:d1'])
        entry = ledger['timePassage'][-1]
        self.assertEqual(entry['stoppedAtDeadlineIds'], ['item-activation:d1'])
        self.assertEqual(entry['elapsedSeconds'], 60)
        # The clock sits exactly at the deadline; completion is legal now.
        ledger, effects, receipt = complete_delayed_activation(
            CORE, ledger, 'd1', roll_die=lambda s: 3, outcome='resolved-by-table')
        self.assertEqual(receipt['status'], 'resolved-by-table')
        self.assertTrue(ledger['inventory']['itemsByInstanceId'][key]['state']['entries'][0]['consumed'])
        self.assertEqual(ledger['activations'][1]['status'], 'resolved-by-table')
        self.assertEqual(list(ledger['clock']['deadlinesById']), [])
        # The next granted day runs uninterrupted from the current moment
        # (a relative grant, not a day-aligned boundary).
        ledger, view = grant_time(ledger, 'day', 1, reason='The road continues')
        self.assertEqual(view['elapsedSeconds'], 86400)
        self.assertEqual(view['remainingSeconds'], 0)
        self.assertEqual(campaign_day(ledger), 1)
        # set_campaign_day refuses while activations are queued, then works.
        ledger['inventory'], key2 = register_scroll(
            CORE, ledger['inventory'], 'hero', 'magic:divine-scrolls:1:bless',
            [dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5)])
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', key2,
                                         hand='offhand', held=True)
        ledger = begin_delayed_activation(CORE, ledger, 'hero', key2, attempt_id='d2',
                                          target_id='hero', target_confirmed=True,
                                          scroll_access=facts, entry_index=0,
                                          caller_provokes=True)
        with self.assertRaisesRegex(ValueError, 'Resolve the queued activations'):
            set_campaign_day(ledger, 9, reason='skipping ahead')
        ledger = interrupt_delayed_activation(CORE, ledger, 'd2', consume_on_failure=True)
        self.assertTrue(ledger['inventory']['itemsByInstanceId'][key2]['state']['entries'][0]['consumed'])
        self.assertEqual(ledger['activations'][3]['status'], 'interrupted')
        ledger = set_campaign_day(ledger, 9, reason='The season turns')
        self.assertEqual(campaign_day(ledger), 9)
        self.assertEqual(ledger['timePassage'][-1]['kind'], 'set-day')
        with self.assertRaisesRegex(ValueError, 'cannot move backwards'):
            set_campaign_day(ledger, 8, reason='no')

    def test_rulings_log_stays_out_of_player_views(self):
        ledger = self.member(new_campaign_ledger())
        secret = 'The loadstone stays: the failed identify is not announced.'
        ledger = record_ruling(ledger, secret, context=dict(instance='x'))
        with self.assertRaisesRegex(ValueError, 'Record what the ruling decided'):
            record_ruling(ledger, '   ')
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertNotIn(secret, json.dumps(view))
        self.assertEqual(ledger['rulings'][0]['text'], secret)

    def test_the_clock_is_outside_any_player(self):
        ledger = self.member(new_campaign_ledger())
        ledger, _ = grant_time(ledger, 'hour', 2, reason='A quiet morning')
        view = player_campaign_view(CORE, ledger, 'hero')
        # The view is an exact allowlist: future fields fail this test.
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])
        blob = json.dumps(view)
        for dm_private in ('gameSeconds', 'deadlinesById', 'clock', 'timePassage',
                           'encounters', 'activations', 'identifications', 'rulings', 'leftBehind',
                           'purchases', 'sales', 'treasure', 'reveals'):
            self.assertNotIn(dm_private, blob)
        # Viewing never mutates DM state.
        self.assertEqual(player_campaign_view(CORE, ledger, 'hero'), view)
        self.assertNotIn('timePassage', json.dumps(player_campaign_view(CORE, ledger, 'hero')))
        # A player view cannot drive the clock or the DM records: every
        # ledger operation refuses it fail-closed instead of treating the
        # view as the ledger.
        for operation in (lambda state: grant_time(state, 'hour', 1, reason='no'),
                          lambda state: set_campaign_day(state, 3, reason='no'),
                          lambda state: open_encounter(state, ['hero']),
                          lambda state: advance_encounter_turn(state, {}),
                          lambda state: close_encounter(state, {}, end_seconds=0),
                          lambda state: begin_delayed_activation(
                              CORE, state, 'hero', 'x', attempt_id='d', target_id='hero',
                              target_confirmed=True),
                          lambda state: complete_delayed_activation(CORE, state, 'x', roll_die=10),
                          lambda state: interrupt_delayed_activation(
                              CORE, state, 'x', consume_on_failure=False),
                          lambda state: add_party_member(state, 'intruder'),
                          lambda state: remove_party_member(CORE, state, 'hero'),
                          lambda state: grant_item(CORE, state, 'weapon:dagger',
                                                   dict(kind='world'), owner_id='hero'),
                          lambda state: identify_item(CORE, state, 'x', spell_id='identify'),
                          lambda state: share_identification(state, 'x'),
                          lambda state: award_xp(state, {'hero': 1}),
                          lambda state: purchase_for(CORE, state, 'hero', {'weapon:dagger': 1}),
                          lambda state: sell_to(CORE, state, 'hero', 'merchant', ['x']),
                          lambda state: adjust_purses(CORE, state, {'hero': 1}, reason='no'),
                          lambda state: confirm_leave_behind(CORE, state, 'x'),
                          lambda state: bind_intelligence(CORE, state, 'x', receipt=None,
                                                          scores_by_ability=None),
                          lambda state: record_ruling(state, 'no')):
            with self.assertRaisesRegex(ValueError, 'clock is DM-side'):
                operation(view)
        # And the real ledger still works afterwards.
        ledger, view2 = grant_time(ledger, 'hour', 1, reason='Still DM-side')
        self.assertEqual(view2['elapsedSeconds'], 3600)

    def test_leave_behind_is_a_player_proposal_the_dm_confirms(self):
        from tools.campaign_ledger import confirm_leave_behind
        from tools.item_custody import leave_behind, request_leave_behind
        ledger = new_campaign_ledger()
        ledger, key = grant_item(CORE, ledger, 'weapon:club',
                                 dict(kind='world', locationId='road', dropped=True),
                                 owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'pending leave-behind'):
            confirm_leave_behind(CORE, ledger, key)
        with self.assertRaisesRegex(ValueError, 'confirms'):
            leave_behind(ledger['inventory'], key)
        ledger['inventory'] = request_leave_behind(ledger['inventory'], key)
        self.assertIn(key, ledger['inventory']['itemsByInstanceId'])
        confirmed = confirm_leave_behind(CORE, ledger, key)
        self.assertNotIn(key, confirmed['inventory']['itemsByInstanceId'])
        self.assertEqual([row['instanceId'] for row in confirmed['leftBehind']], [key])

    def test_leave_behind_confirmation_refuses_contents_added_after_the_proposal(self):
        from tools.campaign_ledger import confirm_leave_behind
        from tools.item_custody import request_leave_behind
        ledger = new_campaign_ledger()
        ledger, bag = grant_item(CORE, ledger, 'gear:chest-empty',
                                 dict(kind='world', locationId='road', dropped=True),
                                 owner_id='hero')
        ledger, dagger = grant_item(CORE, ledger, 'weapon:dagger',
                                    dict(kind='container', containerInstanceId=bag),
                                    owner_id='hero')
        ledger['inventory'] = request_leave_behind(ledger['inventory'], bag,
                                                   confirm_contents=True)
        ledger, club = grant_item(CORE, ledger, 'weapon:club',
                                  dict(kind='container', containerInstanceId=bag),
                                  owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'Contents changed since the request'):
            confirm_leave_behind(CORE, ledger, bag)
        ledger['inventory'] = request_leave_behind(ledger['inventory'], bag,
                                                   confirm_contents=True)
        confirmed = confirm_leave_behind(CORE, ledger, bag)
        self.assertEqual(sorted(confirmed['leftBehind'][-1]['removedInstanceIds']),
                         sorted([bag, dagger, club]))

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
