import json
import unittest

from tools.campaign_ledger import (add_party_member, adjust_purses, advance_encounter_turn,
                                   award_xp, begin_delayed_activation, campaign_day,
                                   close_encounter, complete_delayed_activation, grant_item,
                                   grant_time, identify_item, new_campaign_ledger,
                                   open_encounter, player_campaign_view, purchase_for,
                                   record_ruling, sell_to, share_identification)
from tools.crafting_jobs import complete_crafting_job, start_crafting_job, work_on_job
from tools.game_time import end_turn
from tools.item_custody import equip_item
from tools.magic_item_use import active_wondrous_effects, use_wondrous_timed_power
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.scroll_inscriptions import register_scroll, use_scroll_inscription

CORE = load_core()

CREATOR = dict(casterLevel=10, featIds=['craft-magic-arms-and-armor'],
               availableSpellIds=['keen-edge', 'magic-weapon'])
SELECTION = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
                 effect_ids=('weapon-enhancement-1', 'weapon-keen'),
                 base_facts={'masterwork': True, 'steelWeapon': True})
AUGURY_FACTS = dict(deciphered=True, canRead=True, tradition='divine', spellListId='cleric',
                    abilityScore=14, casterLevel=5)
BLESS_FACTS = dict(AUGURY_FACTS, casterLevel=3)


class SessionScenarioTest(unittest.TestCase):
    """One session through every subsystem, composed on the ledger's own clock.

    Every fixture here is one already pinned by its own slice test; the scenario
    invents no rules and adds no canon. What it pins is the composition contract:
    the DM's item mutations, crafting state, and combat turns are caller-held
    states written back into the authoritative ledger; the crafting clock, the
    activation deadlines, and the encounter rounds are the same clock the time
    grants move; and the player view stays allowlisted at the end of it all.
    """

    def test_a_session_in_the_life_of_the_ledger(self):
        # The session opens on day 1 with two party members and their purses.
        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger = add_party_member(ledger, 'ally')
        ledger['inventory']['balancesCp']['hero'] = 60000
        ledger['inventory']['balancesCp']['ally'] = 20000
        self.assertEqual(campaign_day(ledger), 1)

        # Act I — the morning watch is the DM's recorded grant.
        ledger, view = grant_time(ledger, 'hour', 2, reason='The morning watches pass quietly')
        self.assertEqual(view['elapsedSeconds'], 7200)
        self.assertEqual(ledger['timePassage'][-1]['reason'], 'The morning watches pass quietly')

        # Act II — the hoard: a cursed net under an honest name, and a broom.
        ledger, net = grant_item(CORE, ledger, 'magic:cursed:net-of-snaring',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Old net')
        ledger, broom = grant_item(CORE, ledger, 'magic:wondrous:broom-of-flying',
                                   dict(kind='carrier', actorId='ally'), owner_id='ally',
                                   apparent_name='Broom')
        rows = {r['instanceId']: r for r in player_campaign_view(CORE, ledger, 'hero')['inventory']}
        self.assertEqual(rows[net]['name'], 'Old net')
        self.assertNotIn('itemId', rows[net])
        # An identify from the wizard reveals the net (1% per caster level; a 3
        # on the die against 9% succeeds) and the broom needs no roll at all.
        ledger = identify_item(CORE, ledger, net, spell_id='identify', caster_level=9,
                               roll_percent=3)
        ledger = identify_item(CORE, ledger, broom, spell_id='identify')
        # Each player's view carries their own custody: the hero sees the net's
        # truth, the ally sees the broom's.
        hero_rows = {r['instanceId']: r
                     for r in player_campaign_view(CORE, ledger, 'hero')['inventory']}
        ally_rows = {r['instanceId']: r
                     for r in player_campaign_view(CORE, ledger, 'ally')['inventory']}
        self.assertEqual(hero_rows[net]['name'], 'Net of Snaring')
        self.assertEqual(hero_rows[net]['itemId'], 'magic:cursed:net-of-snaring')
        self.assertEqual(ally_rows[broom]['name'], 'Broom of flying')
        # The wizard tells the ally; the ally's view carries the true names.
        ledger = share_identification(ledger, net, observers=['ally'])
        self.assertEqual(ledger['reveals'][-1]['observers'], ['ally'])

        # Act III — the cleric reads the augury from a multi-inscription scroll.
        ledger['inventory'], scroll = register_scroll(
            CORE, ledger['inventory'], 'hero', 'magic:divine-scrolls:1:bless',
            [dict(scrollItemId='magic:divine-scrolls:1:bless', casterLevel=3),
             dict(scrollItemId='magic:divine-scrolls:2:augury', casterLevel=5),
             dict(scrollItemId='magic:divine-scrolls:1:cure-light-wounds', casterLevel=3)])
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', scroll,
                                         hand='primary', held=True)
        ledger = begin_delayed_activation(CORE, ledger, 'hero', scroll, attempt_id='augury-1',
                                          target_id='hero', target_confirmed=True,
                                          scroll_access=AUGURY_FACTS, entry_index=1,
                                          caller_provokes=True)
        # The quoted minute is rule-owned: half a grant leaves it unfinished.
        ledger, _ = grant_time(ledger, 'round', 5, reason='The party waits while it is read')
        with self.assertRaisesRegex(ValueError, 'not yet due'):
            complete_delayed_activation(CORE, ledger, 'augury-1', roll_die=lambda sides: 3,
                                        outcome='resolved-by-table')
        ledger, view = grant_time(ledger, 'round', 5, reason='The full minute passes')
        self.assertEqual(view['dueDeadlines'][0]['deadlineId'], 'item-activation:augury-1')
        self.assertEqual(ledger['timePassage'][-1]['stoppedAtDeadlineIds'],
                         ['item-activation:augury-1'])
        ledger, _, receipt = complete_delayed_activation(CORE, ledger, 'augury-1',
                                                         roll_die=lambda sides: 3,
                                                         outcome='resolved-by-table')
        self.assertEqual(receipt['status'], 'resolved-by-table')
        ledger = record_ruling(ledger, 'The augury: forging the blade is weal; seeking the '
                                        'hoard deeper is folly.',
                               context=dict(attemptId='augury-1'))

        # Act IV — the ambush. Combat runs on the same clock the grants move:
        # fiat refuses while it lasts, the bless scroll rides the fighter's
        # round-1 standard action, and the rounds tick six seconds each.
        seconds_before = ledger['clock']['gameSeconds']
        ledger, encounter = open_encounter(ledger, ['hero', 'orc'])
        with self.assertRaisesRegex(ValueError, 'encounter owns the clock'):
            grant_time(ledger, 'hour', 1, reason='no fighting the clock')
        ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
        self.assertTrue(report['turnStarted'])
        ledger['inventory'], spent, _, receipt = use_scroll_inscription(
            CORE, ledger['inventory'], encounter, 'hero', scroll, attempt_id='bless-1',
            entry_index=0, target_id='hero', roll_die=lambda sides: 3,
            scroll_access=BLESS_FACTS, target_confirmed=True, caller_provokes=True)
        self.assertEqual(receipt['status'], 'applied')
        # Only the spent inscriptions are consumed: the augury at its delayed
        # completion, the bless now; the cure-light entry still awaits.
        entries = ledger['inventory']['itemsByInstanceId'][scroll]['state']['entries']
        self.assertEqual([entry['consumed'] for entry in entries], [True, True, False])
        encounter, _ = end_turn(encounter)
        for _ in range(4):
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            if not report['turnStarted']:
                break
            encounter, _ = end_turn(encounter)
            if encounter['round'] == 2:
                break
        self.assertEqual(encounter['round'], 2)
        # Two rounds on the shared clock: six seconds after the fight began.
        self.assertEqual(ledger['clock']['gameSeconds'], seconds_before + 6)
        ledger, report = close_encounter(ledger, encounter,
                                         end_seconds=ledger['clock']['gameSeconds'] + 30)
        self.assertTrue(report['encounterClosed'])
        ledger, _ = grant_time(ledger, 'hour', 1, reason='After the fight')
        ledger = award_xp(ledger, {'hero': 300, 'ally': 300})

        # Act V — town, the hoard split, and eight granted days at the forge.
        ledger = adjust_purses(CORE, ledger, {'hero': 900000, 'ally': 100000},
                               reason='The hoard under the bridge')
        arrows, mace, longsword = 'weapon:arrows-20', 'weapon:mace-heavy', 'weapon:longsword'
        ledger = purchase_for(CORE, ledger, 'hero', {arrows: 2, mace: 1, longsword: 1})
        purchase = ledger['purchases'][-1]
        arrow_instance = next(line for line in purchase['lines']
                              if line['itemId'] == arrows)['instanceIds'][0]
        sword_instance = next(line for line in purchase['lines']
                              if line['itemId'] == longsword)['instanceIds'][0]
        ledger = sell_to(CORE, ledger, 'hero', 'blacksmith', [arrow_instance])
        self.assertEqual(ledger['sales'][-1]['totalCp'],
                         CORE['inventory']['itemsById'][arrows]['priceCp'] // 2)
        ledger['inventory'] = start_crafting_job(CORE, ledger['inventory'], 'hero',
                                                 now=ledger['clock'],
                                                 base_instance_id=sword_instance,
                                                 creator=CREATOR, glow=True, xp_paid=True,
                                                 **SELECTION)
        day_before_forge = campaign_day(ledger)
        # The forge days are a DM grant like any other: eight days of downtime,
        # recorded, and the job's work days ride exactly those granted days.
        ledger, view = grant_time(ledger, 'day', 8, reason='Eight days at the forge')
        self.assertEqual(view['elapsedSeconds'], 8 * 86400)
        self.assertEqual(campaign_day(ledger), day_before_forge + 8)
        ledger['inventory'] = work_on_job(CORE, ledger['inventory'], now=ledger['clock'], days=8,
                                          prerequisite_slots_expended=True)
        ledger['inventory'], blade = complete_crafting_job(CORE, ledger['inventory'],
                                                           name='Keen Longsword +1')
        instance = ledger['inventory']['itemsByInstanceId'][sword_instance]
        self.assertEqual(instance['itemId'], blade)
        self.assertEqual(instance['instanceId'], sword_instance)

        # Act VI — the boots of speed on the next morning's scout.
        ledger, boots = grant_item(CORE, ledger, 'magic:wondrous:boots-of-speed',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', boots, slotId='feet')
        ledger, encounter = open_encounter(ledger, ['hero', 'goblin'])
        ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
        ledger['inventory'], spent, effect, receipt = use_wondrous_timed_power(
            CORE, ledger['inventory'], encounter, 'hero', boots, attempt_id='boots-1',
            duration=6, day_id=campaign_day(ledger), confirmed_action='free')
        self.assertEqual(receipt['spellId'], 'haste')
        pairs = active_wondrous_effects(CORE, [effect], 'hero',
                                        dict(gameSeconds=ledger['clock']['gameSeconds']))
        self.assertIn(('movement-enhancement', None), [(e['operation'], e.get('statId'))
                                                       for e, _ in pairs])
        encounter, _ = end_turn(encounter)
        for _ in range(4):
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            if not report['turnStarted']:
                break
            encounter, _ = end_turn(encounter)
            if encounter['round'] == 2:
                break
        ledger, report = close_encounter(ledger, encounter,
                                         end_seconds=ledger['clock']['gameSeconds'] + 30)
        self.assertTrue(report['encounterClosed'])

        # Act VII — the boundary holds after everything: the player view is the
        # exact allowlist, and no DM record leaks into it.
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])
        self.assertEqual(view['xp'], 300)
        self.assertEqual(view['party'], ['ally', 'hero'])
        blob = json.dumps(view)
        for dm_private in ('gameSeconds', 'deadlinesById', 'timePassage', 'encounters',
                           'activations', 'identifications', 'rulings', 'purchases', 'sales',
                           'treasure', 'reveals', 'craftingJob'):
            self.assertNotIn(dm_private, blob)
        self.assertIn('Keen Longsword +1', json.dumps(view['inventory']))
        for operation in (lambda state: grant_time(state, 'hour', 1, reason='no'),
                          lambda state: open_encounter(state, ['hero']),
                          lambda state: record_ruling(state, 'no')):
            with self.assertRaisesRegex(ValueError, 'clock is DM-side'):
                operation(view)
        # Every record kind draws from one monotonic entry counter: no gaps,
        # no duplicates, across the whole session.
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['xpLedger'],
                            ledger['purchases'], ledger['sales'], ledger['treasure'],
                            ledger['rulings'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))


if __name__ == '__main__':
    unittest.main()
