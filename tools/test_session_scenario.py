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
from tools.cursed_traps import don_cursed_item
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
                                                 creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20,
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


class SessionMachinesCrossingTest(unittest.TestCase):
    """Integration pass, stage 1 — the acquisition-to-sheet spine.

    INTEGRATION-PASS.md's first stage: one ledger, one clock, one inventory
    state flows through the economy of loot and identification, the command-
    word machine (the ram's charge pool), the store/expend machine (a spell
    into the carried storing ring), and the elemental-command activation
    machine (the air ring's daily/weekly cadences across the day boundary
    and the rolling seven-day window), with a typed power landing on the
    derived sheet and expiring on the same clock. Every fixture is one
    already pinned by its own slice test; what is new here is the seam.
    """

    def test_one_ledger_three_machines_and_the_boundaries(self):
        from tools.blade_relations import command_keen_edge  # noqa: F401 (stage-5 import smoke)
        from tools.campaign_ledger import campaign_day as day_of
        from tools.derived_stats import derive_sheet
        from tools.effect_state import active_effects
        from tools.elemental_command import activate_ring, cast_power
        from tools.game_time import new_encounter
        from tools.item_command_word import speak_command_word
        from tools.level_history import replay_level_history
        from tools.spell_storing import store_spell

        catalog = CORE['effects']['spellEffectsBySpellId']
        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger['inventory']['balancesCp']['hero'] = 20000

        # The hoard: three rings under plain names, identified the same day.
        ledger, ram = grant_item(CORE, ledger, 'magic:rings:ram',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='A ring')
        ledger, air = grant_item(CORE, ledger, 'magic:rings:elemental-command-air',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Another ring')
        ledger, storing = grant_item(CORE, ledger, 'magic:rings:spell-storing',
                                     dict(kind='carrier', actorId='hero'), owner_id='hero',
                                     apparent_name='A third ring')
        for instance in (ram, air, storing):
            ledger = identify_item(CORE, ledger, instance, spell_id='identify')
        view_rows = {r['instanceId']: r
                     for r in player_campaign_view(CORE, ledger, 'hero')['inventory']}
        self.assertEqual(view_rows[ram]['itemId'], 'magic:rings:ram')

        # Two rings worn on the one actor; the storing ring stays carried.
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', ram,
                                         slotId='ring-left')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', air,
                                         slotId='ring-right')

        def open_turn():
            nonlocal ledger
            ledger, encounter = open_encounter(ledger, ['hero', 'orc'])
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            self.assertTrue(report['turnStarted'])
            return encounter

        def close(encounter):
            nonlocal ledger
            encounter, _ = end_turn(encounter)
            ledger, report = close_encounter(ledger, encounter,
                                             end_seconds=ledger['clock']['gameSeconds'])
            self.assertTrue(report['encounterClosed'])

        # Machine 1 — the command-word transaction spends the ram's pool.
        encounter = open_turn()
        ledger['inventory'], spent, receipt = speak_command_word(
            CORE, ledger['inventory'], encounter, 'hero', ram, attempt_id='ram-1',
            power_id='ram-blow', caller_action='standard', caller_provokes=False,
            charge_cost=3)
        self.assertEqual(receipt['chargesRemaining'], 47)
        close(encounter)

        # Machine 2 — the store/expend machine records a spell into the
        # carried storing ring; the storing cast is caller-side.
        ledger['inventory'], store_receipt = store_spell(
            CORE, ledger['inventory'], 'hero', storing, attempt_id='store-1',
            spell_id='bless', storing_cast_confirmed=True)
        self.assertEqual(store_receipt['storedLevels'], 1)

        # Machine 3 — the elemental-command ring activates and its air
        # powers run on the day and rolling-week cadences.
        ledger['inventory'], activation = activate_ring(
            CORE, ledger['inventory'], 'hero', air, attempt_id='activate-air',
            condition_confirmed=True)
        self.assertEqual(activation['masqueradeEnded'], 'ring of feather falling')

        # Gust of wind (2/day): the first cast lives for its round, the
        # second fires once that instance has expired, the third refuses on
        # the daily budget, and the next day it is fresh again.
        encounter = open_turn()
        ledger['inventory'], spent, live, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='gust-1',
            power_id='gust-of-wind', day_id=day_of(ledger))
        self.assertEqual(receipt['status'], 'applied')
        close(encounter)
        ledger, _ = grant_time(ledger, 'round', 2, reason='The wind subsides')
        encounter = open_turn()
        ledger['inventory'], spent, live, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='gust-2',
            power_id='gust-of-wind', day_id=day_of(ledger), active_effects=live)
        self.assertEqual(receipt['status'], 'applied')
        close(encounter)
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            encounter = open_turn()
            try:
                cast_power(CORE, ledger['inventory'], encounter, 'hero', air,
                           attempt_id='gust-3', power_id='gust-of-wind',
                           day_id=day_of(ledger), active_effects=live)
            finally:
                encounter, _ = end_turn(encounter)
                ledger, _ = close_encounter(
                    ledger, encounter,
                    end_seconds=ledger['clock']['gameSeconds'])
        ledger, view = grant_time(ledger, 'day', 1, reason='Night passes')
        self.assertEqual(day_of(ledger), 2)
        encounter = open_turn()
        ledger['inventory'], spent, live, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='gust-4',
            power_id='gust-of-wind', day_id=day_of(ledger), active_effects=live)
        self.assertEqual(receipt['status'], 'applied')
        close(encounter)

        # Chain lightning (once per week): refused inside the window, freed
        # once seven consecutive days have passed.
        encounter = open_turn()
        ledger['inventory'], spent, _, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='chain-1',
            power_id='chain-lightning', now_seconds=ledger['clock']['gameSeconds'])
        self.assertEqual(receipt['status'], 'instantaneous-caller-side')
        close(encounter)
        with self.assertRaisesRegex(ValueError, 'no weekly uses remaining'):
            encounter = open_turn()
            try:
                cast_power(CORE, ledger['inventory'], encounter, 'hero', air,
                           attempt_id='chain-2', power_id='chain-lightning',
                           now_seconds=ledger['clock']['gameSeconds'] + 60)
            finally:
                encounter, _ = end_turn(encounter)
                ledger, _ = close_encounter(
                    ledger, encounter,
                    end_seconds=ledger['clock']['gameSeconds'])
        ledger, _ = grant_time(ledger, 'day', 7, reason='A week on the road')
        encounter = open_turn()
        ledger['inventory'], spent, _, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='chain-3',
            power_id='chain-lightning', now_seconds=ledger['clock']['gameSeconds'])
        self.assertEqual(receipt['status'], 'instantaneous-caller-side')
        close(encounter)

        # Air walk (once per day, wearer only) — the typed effect lands on
        # the derived sheet, and expires on the same clock.
        encounter = open_turn()
        ledger['inventory'], spent, walking, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='airwalk-1',
            power_id='air-walk', day_id=day_of(ledger))
        self.assertEqual(receipt['status'], 'applied')
        close(encounter)
        history = replay_level_history(CORE, ['fighter'])
        sheet = derive_sheet(CORE, history, 'human',
                             dict(str=14, dex=14, con=12, int=10, wis=10, cha=10),
                             inventory_state=ledger['inventory'], actor_id='hero',
                             skill_ranks={},
                             active_effects=active_effects(
                                 walking, catalog,
                                 dict(gameSeconds=ledger['clock']['gameSeconds'] + 1)))
        self.assertIsNotNone(sheet['aerialModesById'].get('air-walk'))
        expiry = walking[-1]['expiry']['gameSeconds']
        pairs = active_effects(walking, catalog, dict(gameSeconds=expiry + 1))
        self.assertEqual(pairs, [])

        # One state object: all three machines wrote the same inventory.
        state = ledger['inventory']['itemsByInstanceId']
        self.assertEqual(state[ram]['state']['remainingCharges'], 47)
        self.assertEqual(state[storing]['state']['storedSpells'][0]['spellId'], 'bless')
        usage = state[air]['state']['powerUsageById']
        self.assertEqual(usage['gust-of-wind'], dict(dayId=2, uses=1))
        self.assertEqual(len(usage['chain-lightning']['weekUses']), 1)
        self.assertTrue(state[air]['state']['elementalCommand']['activated'])
        attempt_ids = list(ledger['inventory'].get('resolvedItemUses', {}))
        self.assertEqual(len(attempt_ids), len(set(attempt_ids)))
        self.assertEqual(sorted(attempt_ids),
                         ['activate-air', 'airwalk-1', 'chain-1', 'chain-3', 'gust-1',
                          'gust-2', 'gust-4', 'ram-1', 'store-1'])

        # The session's own invariants still hold across the added machines:
        # the entry counter stays gapless, and the player view stays
        # allowlisted with nothing DM-side leaking.
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['purchases'],
                            ledger['sales'], ledger['treasure'], ledger['rulings'],
                            ledger['leftBehind'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])
        blob = json.dumps(view)
        for dm_private in ('gameSeconds', 'deadlinesById', 'timePassage', 'encounters',
                           'activations', 'identifications', 'rulings', 'purchases',
                           'sales', 'treasure', 'reveals', 'resolvedItemUses'):
            self.assertNotIn(dm_private, blob)


class SessionCustodyClusterTest(unittest.TestCase):
    """Integration pass, stage 2 — the storage & custody cluster.

    INTEGRATION-PASS.md's second stage: container nesting, the checkout
    loan with its clock deadline, the leave-behind with its contents
    confirmation, the bag/hole rupture pair, a month-window summon drawn
    from inside a stored container, a cursed don-trap firing on gear
    retrieved out of a container, and sphere contact — the sphere
    annihilates a container and its contents as matter (the machine fix
    this stage pinned at machine level in test_cursed_items), while the
    transcribed sphere prose names no container interaction beyond that,
    so no planar-rift consequence is composed and none is invented (the
    recording lives in the stage's CANON-AUDIT/HISTORY entries).
    """

    def test_the_storage_and_custody_cluster(self):
        from tools.campaign_ledger import close_encounter, open_encounter
        from tools.item_checkout import check_in_item, check_out_item, overdue_loans
        from tools.item_containers import place_in_container, retrieve_from_container
        from tools.campaign_ledger import confirm_leave_behind
        from tools.item_custody import (leave_behind, move_item, preview_leave_behind,
                                       request_leave_behind, store_item)
        from tools.item_summons import animate_summon_item
        from tools.sphere_annihilation import annihilate_item

        def open_turn(first_actor):
            nonlocal ledger
            ledger, encounter = open_encounter(ledger, [first_actor])
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            self.assertTrue(report['turnStarted'])
            return encounter

        def close(encounter):
            nonlocal ledger
            encounter, _ = end_turn(encounter)
            ledger, report = close_encounter(ledger, encounter,
                                             end_seconds=ledger['clock']['gameSeconds'])
            self.assertTrue(report['encounterClosed'])

        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger = add_party_member(ledger, 'ally')

        # Act I — the containers. Two extradimensional bags, one hole, the
        # mundane pack and chest. Nesting works and the weight accumulates.
        ledger, bag = grant_item(CORE, ledger, 'magic:wondrous:bag-of-holding-type-ii',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Bag')
        ledger, hole = grant_item(CORE, ledger, 'magic:wondrous:portable-hole',
                                  dict(kind='carrier', actorId='ally'), owner_id='ally',
                                  apparent_name='Folded cloth')
        ledger, spare_bag = grant_item(CORE, ledger, 'magic:wondrous:bag-of-holding-type-i',
                                       dict(kind='carrier', actorId='ally'), owner_id='ally',
                                       apparent_name='Small bag')
        ledger, backpack = grant_item(CORE, ledger, 'gear:backpack-empty',
                                      dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, rope = grant_item(CORE, ledger, 'gear:rope-hemp-50-ft',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, chest = grant_item(CORE, ledger, 'gear:chest-empty',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger['inventory'], first = place_in_container(CORE, ledger['inventory'], rope, bag)
        ledger['inventory'], second = place_in_container(CORE, ledger['inventory'],
                                                         backpack, bag)
        self.assertGreater(second['contentWeightLb'], first['contentWeightLb'])

        # Retrieval names the retriever and lands the item in their gear.
        ledger['inventory'], retrieval = retrieve_from_container(
            CORE, ledger['inventory'], rope, retriever_id='hero')
        self.assertEqual(retrieval['action'], 'move')

        # The chest goes to camp, the rope goes into it, and leaving the
        # chest behind takes its contents with it — previewed first, the
        # player proposes (refused without the contents confirmation), and
        # the DM's ledger confirmation takes effect.
        ledger['inventory'] = store_item(CORE, ledger['inventory'], chest, 'camp',
                                         access_confirmed=True)
        # The mundane chest is custody machinery, not a typed container:
        # its contents move through move_item's container destination.
        ledger['inventory'] = move_item(CORE, ledger['inventory'], rope,
                                        dict(kind='container', containerInstanceId=chest),
                                        access_confirmed=True)
        preview = preview_leave_behind(CORE, ledger['inventory'], chest)
        self.assertTrue(preview['requiresContentsConfirmation'])
        self.assertEqual({row['instanceId'] for row in preview['items']}, {chest, rope})
        with self.assertRaisesRegex(ValueError, 'Confirm leaving'):
            request_leave_behind(ledger['inventory'], chest)
        with self.assertRaisesRegex(ValueError, 'confirms'):
            leave_behind(ledger['inventory'], chest, confirm_contents=True)
        ledger['inventory'] = request_leave_behind(ledger['inventory'], chest,
                                                  confirm_contents=True)
        ledger = confirm_leave_behind(CORE, ledger, chest)
        self.assertNotIn(rope, ledger['inventory']['itemsByInstanceId'])
        self.assertNotIn(chest, ledger['inventory']['itemsByInstanceId'])

        # The checkout loan: the bag physically transfers to the borrower,
        # its deadline rides the campaign clock, and its nested contents
        # (the backpack) ride with it.
        due = ledger['clock']['gameSeconds'] + 86400
        with self.assertRaisesRegex(ValueError, 'Confirm the physical handoff'):
            check_out_item(CORE, ledger['inventory'], ledger['clock'], bag,
                           loan_id='loan-1', borrower_id='ally', keeper_id='hero',
                           due_game_seconds=due)
        ledger['inventory'], clock, loan = check_out_item(
            CORE, ledger['inventory'], ledger['clock'], bag, loan_id='loan-1',
            borrower_id='ally', keeper_id='hero', due_game_seconds=due,
            handoff_confirmed=True)
        ledger['clock'] = clock
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][bag]['location'],
                         dict(kind='carrier', actorId='ally'))
        self.assertIn('item-checkout:loan-1', ledger['clock']['deadlinesById'])
        ledger, view = grant_time(ledger, 'day', 1, reason='The loan comes due')
        self.assertEqual(ledger['timePassage'][-1]['stoppedAtDeadlineIds'],
                         ['item-checkout:loan-1'])
        self.assertEqual(overdue_loans(ledger['inventory'], ledger['clock']),
                         [dict(loan)])
        ledger['inventory'], clock, returned = check_in_item(
            CORE, ledger['inventory'], ledger['clock'], 'loan-1', return_confirmed=True)
        ledger['clock'] = clock
        self.assertTrue(returned['returned'])
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][bag]['location'],
                         dict(kind='carrier', actorId='hero'))
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][backpack]['location'],
                         dict(kind='container', containerInstanceId=bag))
        self.assertNotIn('item-checkout:loan-1', ledger['clock']['deadlinesById'])

        # The rupture pair: the hole placed within the bag opens the gate —
        # both containers and everything nested inside them are destroyed.
        ledger['inventory'], rupture = place_in_container(CORE, ledger['inventory'],
                                                          hole, bag)
        self.assertEqual(rupture['rupture']['effect'], 'gate')
        self.assertEqual(rupture['rupture']['creaturesDrawn']['radiusFt'], 10)
        self.assertEqual(rupture['rupture']['destroyedInstanceIds'],
                         sorted([bag, hole, backpack]))

        # Act II — the month-window summon and the custody seam around it.
        # The figurine carries no stated weight in the source, so no typed
        # container accepts it (even the limit-free hole: the incoming weight
        # itself cannot be computed) — that conservative gate is recorded,
        # not relaxed. Stored at camp it is out of possession and the
        # animation refuses; carried, the four-per-month budget runs on the
        # fixed month boundary.
        ledger, figurine = grant_item(
            CORE, ledger, 'magic:wondrous:figurine-of-wondrous-power-marble-elephant',
            dict(kind='carrier', actorId='ally'), owner_id='ally',
            apparent_name='Lead elephant')
        with self.assertRaisesRegex(ValueError, 'a content limit cannot be checked'):
            place_in_container(CORE, ledger['inventory'], figurine, spare_bag)
        ledger['inventory'] = store_item(CORE, ledger['inventory'], figurine, 'camp',
                                         access_confirmed=True)
        encounter = open_turn('ally')
        with self.assertRaisesRegex(ValueError, 'possession'):
            animate_summon_item(CORE, ledger['inventory'], encounter, 'ally', figurine,
                                attempt_id='eleph-stored', confirmed_action='standard')
        close(encounter)
        ledger['inventory'] = move_item(CORE, ledger['inventory'], figurine,
                                        dict(kind='carrier', actorId='ally'),
                                        access_confirmed=True)
        encounter = open_turn('ally')
        ledger['inventory'], _, receipt = animate_summon_item(
            CORE, ledger['inventory'], encounter, 'ally', figurine,
            attempt_id='eleph-1', confirmed_action='standard')
        close(encounter)
        self.assertEqual(receipt['monthIndex'], 0)
        self.assertEqual(receipt['windowUsesRemaining'], 3)
        self.assertEqual(receipt['creatureId'], 'elephant')
        ledger, _ = grant_time(ledger, 'day', 1, reason='The elephant serves its day')
        encounter = open_turn('ally')
        ledger['inventory'], _, receipt = animate_summon_item(
            CORE, ledger['inventory'], encounter, 'ally', figurine,
            attempt_id='eleph-2', confirmed_action='standard')
        close(encounter)
        self.assertEqual(receipt['windowUsesRemaining'], 2)
        ledger, _ = grant_time(ledger, 'day', 30, reason='The month turns')
        encounter = open_turn('ally')
        ledger['inventory'], _, receipt = animate_summon_item(
            CORE, ledger['inventory'], encounter, 'ally', figurine,
            attempt_id='eleph-3', confirmed_action='standard')
        close(encounter)
        self.assertEqual(receipt['monthIndex'], 1)
        self.assertEqual(receipt['windowUsesRemaining'], 3)

        # Act III — the cursed don-trap. The four typed don-trap items carry
        # no stated weight in the source either, so none can ride in a
        # container (the same conservative capacity gate, recorded with the
        # figurine seam) — the trap composes from a custody handoff instead:
        # a concealed grant to the ally, moved to the hero, donned with no
        # save.
        ledger, necklace = grant_item(CORE, ledger, 'magic:cursed:necklace-of-strangulation',
                                      dict(kind='carrier', actorId='ally'), owner_id='ally',
                                      apparent_name='Plain necklace')
        ledger['inventory'] = move_item(CORE, ledger['inventory'], necklace,
                                        dict(kind='carrier', actorId='hero'),
                                        access_confirmed=True)
        encounter = open_turn('hero')
        ledger['inventory'], _, don = don_cursed_item(
            CORE, ledger['inventory'], encounter, 'hero', necklace, attempt_id='don-1')
        close(encounter)
        self.assertEqual(don['status'], 'curse-took-hold')
        self.assertTrue(ledger['inventory']['itemsByInstanceId'][necklace]
                        ['state']['curseState']['active'])
        self.assertIn('wish', str(don['curseState']['removal']))

        # Act IV — sphere contact. The annihilated mundane item is gone
        # outright; the loaded bag is destroyed with its contents (the
        # rupture precedent); the transcribed prose's larger planar rift is
        # caller-adjudicated and composed by no machine here.
        ledger, mirror = grant_item(CORE, ledger, 'gear:mirror-small-steel',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger, spare_rope = grant_item(CORE, ledger, 'gear:rope-hemp-50-ft',
                                        dict(kind='carrier', actorId='ally'), owner_id='ally')
        ledger['inventory'], _ = place_in_container(CORE, ledger['inventory'],
                                                    spare_rope, spare_bag)
        field = {}
        field, ledger['inventory'], gone = annihilate_item(
            CORE, field, ledger['inventory'], 'orb-1', mirror, attempt_id='void-1')
        self.assertEqual(gone['destroyedInstanceIds'], [mirror])
        field, ledger['inventory'], gone = annihilate_item(
            CORE, field, ledger['inventory'], 'orb-1', spare_bag, attempt_id='void-2')
        self.assertEqual(gone['destroyedInstanceIds'], sorted([spare_bag, spare_rope]))
        for destroyed in (mirror, spare_bag, spare_rope):
            self.assertNotIn(destroyed, ledger['inventory']['itemsByInstanceId'])

        # One receipt space: every machine's attempt IDs are unique across
        # the item ledger and the sphere field, and the session's own
        # invariants — the gapless entry counter and the allowlisted player
        # view — survive every write above.
        item_ids = list(ledger['inventory'].get('resolvedItemUses', {}))
        field_ids = list(field.get('resolvedSphereUses', {}))
        self.assertEqual(len(item_ids + field_ids), len(set(item_ids + field_ids)))
        self.assertEqual(set(item_ids) & set(field_ids), set())
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['purchases'],
                            ledger['sales'], ledger['treasure'], ledger['rulings'],
                            ledger['leftBehind'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])
        rows = {r['instanceId']: r for r in view['inventory']}
        self.assertEqual(rows[necklace]['name'], 'Plain necklace')
        self.assertNotIn('itemId', rows[necklace])


class SessionCastingClusterTest(unittest.TestCase):
    """Integration pass, stage 3 — the casting-side cluster.

    INTEGRATION-PASS.md's third stage: the minor ring's scroll path stores a
    spell, the normal ring stores and casts out through the trigger rule,
    a staff power reserves its long activation on the campaign clock, a
    wand works under Use Magic Device for a character with no caster track
    (the natural-1 lockout composing with the raging barbarian's blocked
    skill list), and the metamagic rod rides a real slot on the stored
    spell's re-cast. Acceptance: typed spell effects land on the derived
    sheet from three different delivery machines — the storing ring's
    cast-out, the staff's delayed trigger use, and the wand's spell-trigger
    use — all on one shared inventory state.
    """

    def test_the_casting_side_cluster(self):
        from tools.campaign_ledger import close_encounter, open_encounter
        from tools.class_abilities import rage_blocked_skill_ids
        from tools.derived_stats import derive_sheet
        from tools.effect_state import active_effects
        from tools.encounter_conditions import change_conditions
        from tools.item_custody import unequip_item
        from tools.item_delayed import begin_delayed_trigger_use, complete_delayed_use
        from tools.level_history import replay_level_history
        from tools.magic_item_use import (begin_rod_cast, metamagic_rod_for,
                                          preview_trigger, register_trigger_loot,
                                          use_trigger)
        from tools.spell_storing import cast_stored_spell, store_spell
        from tools.spellcasting import new_slots, plan_cast, slot_budget

        def open_turn(first_actor):
            nonlocal ledger
            ledger, encounter = open_encounter(ledger, [first_actor])
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            self.assertTrue(report['turnStarted'])
            return encounter

        def close(encounter):
            nonlocal ledger
            encounter, _ = end_turn(encounter)
            ledger, report = close_encounter(ledger, encounter,
                                             end_seconds=ledger['clock']['gameSeconds'])
            self.assertTrue(report['encounterClosed'])

        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger = add_party_member(ledger, 'ally')
        hero_effects = []
        ally_effects = []

        # Act I — the minor ring's scroll path: the storing scroll is
        # expended caller-side and the machine records the spell at its
        # minimum caster level.
        ledger, minor = grant_item(CORE, ledger, 'magic:rings:spell-storing-minor',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero',
                                   apparent_name='Thin ring')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', minor,
                                         slotId='ring-left')
        ledger['inventory'], stored_minor = store_spell(
            CORE, ledger['inventory'], 'hero', minor, attempt_id='store-minor-1',
            spell_id='resist-energy', via_scroll=True)
        self.assertEqual(stored_minor['storedLevels'], 1)
        self.assertEqual(stored_minor['capacityLevels'], 3)
        self.assertTrue(stored_minor['stored']['viaScroll'])
        # The minimum caster level needed to cast it (the ranger's 1st-level
        # entry, not the sorcerer's 2nd).
        self.assertEqual(stored_minor['stored']['casterLevel'], 1)

        # Act II — the normal ring stores a spell-castable buff and casts it
        # out through the trigger rule — but only the wearer casts.
        ledger, normal = grant_item(CORE, ledger, 'magic:rings:spell-storing',
                                    dict(kind='carrier', actorId='hero'), owner_id='hero',
                                    apparent_name='Plain gold band')
        ledger['inventory'], stored = store_spell(
            CORE, ledger['inventory'], 'hero', normal, attempt_id='store-normal-1',
            spell_id='bulls-strength', storing_cast_confirmed=True)
        self.assertEqual(stored['storedSpellNames'], ['Bull\'s Strength'])
        encounter = open_turn('hero')
        with self.assertRaisesRegex(ValueError, 'The wearer casts the stored spells'):
            cast_stored_spell(CORE, ledger['inventory'], encounter, 'hero', normal,
                              attempt_id='carried-refusal', spell_id='bulls-strength',
                              confirmed_action='standard', caller_provokes=False)
        close(encounter)
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', normal,
                                         slotId='ring-right')
        encounter = open_turn('hero')
        ledger['inventory'], _, effects, cast_out = cast_stored_spell(
            CORE, ledger['inventory'], encounter, 'hero', normal,
            attempt_id='castout-normal-1', spell_id='bulls-strength',
            confirmed_action='standard', caller_provokes=False)
        close(encounter)
        self.assertEqual(cast_out['status'], 'applied')
        self.assertEqual(cast_out['casterLevel'], 2)
        self.assertTrue(cast_out['componentless'] and cast_out['noXpCost'])
        hero_effects.extend(effects)
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][normal]
                         ['state']['storedSpells'], [])

        # Act III — the staff's delayed trigger: the immediate workflow
        # refuses the long casting time, the reservation rides the campaign
        # clock, and the completion debits the charge and applies the typed
        # effect at the staff's own caster level.
        ledger, staff = grant_item(CORE, ledger, 'magic:staff-size-alteration',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero',
                                   apparent_name='Polished rod')
        ledger['inventory']['itemsByInstanceId'][staff]['state']['remainingCharges'] = 50
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', staff,
                                         hand='primary', held=True)
        plan = preview_trigger(CORE, ledger['inventory'], 'hero', staff,
                               spell_list_ids=('sorcerer-wizard',),
                               game_seconds=ledger['clock']['gameSeconds'],
                               target_confirmed=True, power_id='enlarge-person')
        self.assertEqual(plan['blockerIds'],
                         ['long-or-manual-activation-not-implemented'])
        ledger['inventory'], ledger['clock'], reservation = begin_delayed_trigger_use(
            CORE, ledger['inventory'], ledger['clock'], 'hero', staff,
            attempt_id='staff-delay-1', target_id='hero', target_confirmed=True,
            power_id='enlarge-person', spell_list_ids=('sorcerer-wizard',))
        self.assertEqual(reservation['completesAtGameSeconds'],
                         ledger['clock']['gameSeconds'] + 6)
        ledger, view = grant_time(ledger, 'round', 1, reason='The round completes')
        self.assertEqual(ledger['timePassage'][-1]['stoppedAtDeadlineIds'],
                         ['item-activation:staff-delay-1'])
        ledger['inventory'], ledger['clock'], effects, completion = complete_delayed_use(
            CORE, ledger['inventory'], ledger['clock'], attempt_id='staff-delay-1',
            roll_die=lambda sides: 3, outcome='applied')
        self.assertEqual(completion['status'], 'applied')
        self.assertEqual(completion['casterLevel'], 8)
        hero_effects.extend(effects)
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][staff]
                         ['state']['remainingCharges'], 49)
        ledger['inventory'] = unequip_item(ledger['inventory'], 'hero', staff)

        # Two of the three deliveries read off one sheet: Bull's Strength
        # (the ring's stored minimum level) and Enlarge Person (the staff's
        # own caster level) are both live here.
        catalog = CORE['effects']['spellEffectsBySpellId']
        history = replay_level_history(CORE, ['sorcerer'])
        hero_sheet = derive_sheet(CORE, history, 'human',
                                  dict(str=12, dex=12, con=12, int=10, wis=10, cha=10),
                                  inventory_state=ledger['inventory'], actor_id='hero',
                                  skill_ranks={},
                                  active_effects=active_effects(
                                      hero_effects, catalog,
                                      dict(gameSeconds=ledger['clock']['gameSeconds'] + 1)))
        # Bull's Strength's +4 enhancement plus Enlarge Person's +2 size
        # adjustment land together on the same score.
        self.assertEqual(hero_sheet['abilityScores']['str'], 18)
        self.assertEqual(hero_sheet['size'], 'large')

        # Act IV — the wand under Use Magic Device: no caster track, a
        # rolled check at DC 20, and the typed effect at the registered
        # caster level.
        ledger['inventory'], wand = register_trigger_loot(
            CORE, ledger['inventory'], 'ally', 'magic:wands:bear-s-endurance',
            remaining_charges=50, spell_level=2, caster_level=4)
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'ally', wand,
                                         hand='primary', held=True)
        encounter = open_turn('ally')
        ledger['inventory'], _, effects, wand_receipt = use_trigger(
            CORE, ledger['inventory'], encounter, 'ally', wand, attempt_id='wand-1',
            target_id='ally', roll_die=lambda sides: 3, spell_list_ids=(),
            target_confirmed=True, umd_roll=(20, 20))
        close(encounter)
        self.assertEqual(wand_receipt['status'], 'applied')
        self.assertEqual(wand_receipt['casterLevel'], 4)
        ally_effects.extend(effects)
        ledger['inventory'] = unequip_item(ledger['inventory'], 'ally', wand)
        ally_sheet = derive_sheet(CORE, replay_level_history(CORE, ['barbarian']), 'human',
                                  dict(str=14, dex=12, con=12, int=10, wis=10, cha=12),
                                  inventory_state=ledger['inventory'], actor_id='ally',
                                  skill_ranks={},
                                  active_effects=active_effects(
                                      ally_effects, catalog,
                                      dict(gameSeconds=ledger['clock']['gameSeconds'] + 1)))
        self.assertEqual(ally_sheet['abilityScores']['con'], 16)

        # Act V — the metamagic rod on the stored spell's re-cast: the rod
        # supplies Extend without a slot surcharge, spending its daily use
        # and the caster's real slot on the shared inventory.
        ledger, rod = grant_item(CORE, ledger, 'magic:rod-metamagic-extend-lesser',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='Short scepter')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', rod,
                                         hand='primary', held=True)
        rod_plan = metamagic_rod_for(CORE, ledger['inventory'], 'hero', rod, day_id=1)
        plan = plan_cast(CORE, 'sorcerer', 'resist-energy', 14, metamagic_rod=rod_plan)
        self.assertEqual((plan['requiredSlotLevel'],
                          plan['transforms']['durationMultiplier']), (2, 2))
        slots = new_slots('sorcerer', slot_budget(CORE, 'sorcerer', 5, 14))
        encounter = open_turn('hero')
        ledger['inventory'], _, used_slots, _ = begin_rod_cast(
            CORE, ledger['inventory'], encounter, 'hero', slots, 'regular:2:0',
            plan, day_id=1, known_spell_ids={'resist-energy'})
        close(encounter)
        self.assertTrue(used_slots['slots']['regular:2:0']['expended'])
        self.assertEqual(metamagic_rod_for(CORE, ledger['inventory'], 'hero', rod,
                                           day_id=1)['used'], 1)
        self.assertEqual(metamagic_rod_for(CORE, ledger['inventory'], 'hero', rod,
                                           day_id=2)['used'], 0)

        # Act VI — the UMD lockout and the rage gate on one actor's day: a
        # natural 1 locks the staff away for 24 hours, and while raging the
        # Use Magic Device skill itself is barred — two machines gating the
        # same attempt.
        ledger, charming = grant_item(CORE, ledger, 'magic:staff-charming',
                                      dict(kind='carrier', actorId='ally'),
                                      owner_id='ally', apparent_name='Carved staff')
        ledger['inventory']['itemsByInstanceId'][charming]['state']['remainingCharges'] = 10
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'ally', charming,
                                         hand='primary', held=True)
        encounter = open_turn('ally')
        ledger['inventory'], _, _, failed = use_trigger(
            CORE, ledger['inventory'], encounter, 'ally', charming,
            attempt_id='umd-fail-1', target_id='ally', roll_die=lambda sides: 3,
            spell_list_ids=(), target_confirmed=True, power_id='charm-person',
            umd_roll=(1, 1), manual_outcome='negated-by-table')
        self.assertEqual(failed['status'], 'activation-check-failed')
        self.assertTrue(ledger['inventory']['itemsByInstanceId'][charming]
                        ['state']['triggerLockUntilByActorId']['ally'])
        locked = preview_trigger(CORE, ledger['inventory'], 'ally', charming,
                                 spell_list_ids=(),
                                 game_seconds=ledger['clock']['gameSeconds'],
                                 target_confirmed=True, power_id='charm-person',
                                 manual_outcome='negated-by-table')
        self.assertEqual(locked['blockerIds'], ['umd-lockout'])
        encounter = change_conditions(CORE, encounter, 'ally', machine='rage',
                                      event='rage-started')
        self.assertEqual(encounter['actorConditions']['ally']['rage']['id'], 'raging')
        self.assertIn('use-magic-device', rage_blocked_skill_ids(CORE))
        close(encounter)
        ledger, _ = grant_time(ledger, 'day', 1, reason='The lockout runs its day')
        unlocked = preview_trigger(CORE, ledger['inventory'], 'ally', charming,
                                   spell_list_ids=(),
                                   game_seconds=ledger['clock']['gameSeconds'],
                                   target_confirmed=True, power_id='charm-person',
                                   manual_outcome='negated-by-table')
        self.assertEqual(unlocked['blockerIds'], [])

        # One state object and the session's own invariants, unchanged.
        attempt_ids = list(ledger['inventory'].get('resolvedItemUses', {}))
        self.assertEqual(len(attempt_ids), len(set(attempt_ids)))
        self.assertEqual(sorted(attempt_ids),
                         ['castout-normal-1', 'staff-delay-1', 'store-minor-1',
                          'store-normal-1', 'umd-fail-1', 'wand-1'])
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['purchases'],
                            ledger['sales'], ledger['treasure'], ledger['rulings'],
                            ledger['leftBehind'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])


class SessionHostileClusterTest(unittest.TestCase):
    """Integration pass, stage 4 — the hostile-item cluster.

    INTEGRATION-PASS.md's fourth stage: an intelligent item's ego and
    dominance contest resolved at the moment of a command-word activation,
    a cursed don-trap firing mid-scenario with its recorded removal path,
    and the artifact machines — the staff of the magi's charge economy
    ending in a retributive strike, the deck of many things' announced
    draws and their consequences, and the orb of dragonkind's attunement —
    all sharing the same clock and the same receipt space.
    """

    def test_the_hostile_item_cluster(self):
        from tools.alignment_change import change_character_alignment
        from tools.artifact_machines import (absorb_spell_levels, activate_staff_power,
                                             announce_deck_draws, attune_orb_of_dragonkind,
                                             draw_from_deck_of_many_things,
                                             invoke_orb_power, retributive_strike,
                                             use_orb_breath_weapon)
        from tools.campaign_ledger import close_encounter, open_encounter
        from tools.cursed_traps import don_cursed_item
        from tools.intelligent_items import (dominance_consequences, ego_score,
                                             misaligned_wielder_levels)
        from tools.item_command_word import speak_command_word

        def open_turn(first_actor):
            nonlocal ledger
            ledger, encounter = open_encounter(ledger, [first_actor])
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            self.assertTrue(report['turnStarted'])
            return encounter

        def close(encounter):
            nonlocal ledger
            encounter, _ = end_turn(encounter)
            ledger, report = close_encounter(ledger, encounter,
                                             end_seconds=ledger['clock']['gameSeconds'])
            self.assertTrue(report['encounterClosed'])

        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger = add_party_member(ledger, 'ally')

        # Act I — the ego and dominance contest at the moment of a command
        # word. The ram's activation is the critical situation the prose
        # names; the caller resolves the contest with the wielder's facts.
        ledger, ram = grant_item(CORE, ledger, 'magic:rings:ram',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='A battered ring')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', ram,
                                         slotId='ring-left')
        encounter = open_turn('hero')
        ledger['inventory'], spent, receipt = speak_command_word(
            CORE, ledger['inventory'], encounter, 'hero', ram, attempt_id='ram-1',
            power_id='ram-blow', caller_action='standard', caller_provokes=False,
            charge_cost=3)
        self.assertEqual(receipt['chargesRemaining'], 47)
        ego = ego_score(CORE, enhancement_bonus=5, lesser_powers=2, greater_powers=1,
                        telepathy=True, read_languages=True, read_magic=True,
                        intelligence_bonus=2, wisdom_bonus=2, charisma_bonus=2,
                        special_purpose=True)
        self.assertTrue(ego['total'] >= 20)
        contested = dominance_consequences(CORE, item_ego=ego['total'],
                                           will_save_total=ego['total'] - 2)
        self.assertTrue(contested['itemDominant'])
        self.assertTrue(contested['demandsIfItemDominant'])
        self.assertTrue(contested['harsherMeasuresIfItemDominant'])
        held = dominance_consequences(CORE, item_ego=ego['total'],
                                      will_save_total=ego['total'] + 5)
        self.assertFalse(held['itemDominant'])
        self.assertTrue(held['dedicatedPowerRefusalEvenWhenOwnerDominant'])
        self.assertTrue(contested['rivalry'])
        misaligned = misaligned_wielder_levels(CORE, item_alignment='CE',
                                               character_alignment='CG', ego=ego['total'])
        # Ego 20-29 costs a misaligned wielder two effective levels.
        self.assertEqual(misaligned['negativeLevels'], 2)
        self.assertTrue(misaligned['remainsWhileItemInHand'])
        close(encounter)

        # Act II — the cursed don-trap mid-scenario and its removal path:
        # the helm takes hold on a failed Will, obliterates itself, and the
        # victim's realignment runs through the alignment machinery with the
        # wish-tier restoration and the atonement note recorded.
        ledger, helm = grant_item(CORE, ledger, 'magic:cursed:helm-of-opposite-alignment',
                                  dict(kind='carrier', actorId='ally'), owner_id='ally',
                                  apparent_name='An imposing helm')
        encounter = open_turn('ally')
        ledger['inventory'], _, don = don_cursed_item(
            CORE, ledger['inventory'], encounter, 'ally', helm,
            attempt_id='helm-don-1', save_succeeded=False)
        close(encounter)
        self.assertEqual(don['status'], 'curse-took-hold')
        helm_state = ledger['inventory']['itemsByInstanceId'][helm]['state']
        self.assertTrue(helm_state['nonmagical'])
        self.assertTrue(helm_state['curseState']['functioned'])
        # The helm's recorded removal path: the restoration block on the
        # typed don-trigger (the curse obliterates itself, so the curseState
        # carries no ongoing removal requirement).
        restoration = (CORE['inventory']['itemsById']
                       ['magic:cursed:helm-of-opposite-alignment']
                       ['curseProfile']['donTrigger']['restoration'])
        self.assertEqual(restoration['means'], ['wish', 'miracle'])
        self.assertIn('atonement', restoration['atonementNote'])
        victim = dict(alignment='LG', classChoices=['fighter'])
        changed = change_character_alignment(CORE, victim, 'CE',
                                             at_seconds=ledger['clock']['gameSeconds'])
        self.assertEqual(changed['character']['alignment'], 'CE')
        encounter = open_turn('ally')
        with self.assertRaisesRegex(ValueError, 'The curse only works once'):
            don_cursed_item(CORE, ledger['inventory'], encounter, 'ally', helm,
                            attempt_id='helm-don-2', save_succeeded=False)
        close(encounter)

        # Act III — the artifact machines on the same clock and receipts.
        # The staff of the magi: one charge spent, spell levels absorbed,
        # and the deliberate retributive strike releasing every charge.
        ledger, magi = grant_item(CORE, ledger, 'artifact:staff-of-the-magi',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero',
                                  apparent_name='A black staff')
        ledger['inventory']['itemsByInstanceId'][magi]['state']['charges'] = 48
        encounter = open_turn('hero')
        ledger['inventory'], activated = activate_staff_power(
            CORE, ledger['inventory'], encounter, 'hero', magi,
            attempt_id='staff-power-1', power='Light')
        # A zero-level power costs no charge (the receipt still records it);
        # a 1st-level power drains one.
        self.assertEqual(activated['chargeCost'], 0)
        self.assertEqual(activated['chargesRemaining'], 48)
        ledger['inventory'], free = activate_staff_power(
            CORE, ledger['inventory'], encounter, 'hero', magi,
            attempt_id='staff-power-2', power='Fireball (10d6 damage, Reflex DC 17 half )')
        self.assertEqual(free['chargeCost'], 1)
        self.assertEqual(free['chargesRemaining'], 47)
        close(encounter)
        ledger['inventory'], absorbed = absorb_spell_levels(
            CORE, ledger['inventory'], magi, attempt_id='absorb-1', spell_levels=2,
            breaker_roll_percent=40)
        self.assertEqual(absorbed['chargesRecorded'], 49)
        encounter = open_turn('hero')
        ledger['inventory'], strike = retributive_strike(
            CORE, ledger['inventory'], encounter, 'hero', magi, attempt_id='strike-1',
            roll_percent=40, reflex_save_succeeded=False)
        close(encounter)
        self.assertEqual(strike['status'], 'broken')
        self.assertEqual(strike['explosion']['damageByDistance'][0]['hitPointsDamage'],
                         49 * strike['explosion']['damageByDistance'][0]['band']['multiplier'])
        self.assertEqual(strike['explosion']['breaker']['outcome'],
                         'travels to another plane')

        # The deck of many things: announced draws, the Fool's mandatory
        # redraw, and the verbatim effect text riding the receipt.
        ledger, deck = grant_item(CORE, ledger, 'artifact:deck-of-many-things',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero',
                                  apparent_name='An ornate deck')
        announced = announce_deck_draws(CORE, ledger['inventory'], deck, count=2)
        self.assertEqual(announced['announced'], 2)
        ledger['inventory'], fool = draw_from_deck_of_many_things(
            CORE, ledger['inventory'], deck, attempt_id='draw-1', card_id='Fool',
            now_seconds=ledger['clock']['gameSeconds'])
        self.assertTrue(fool['deck']['mandatoryRedraw'])
        ledger['inventory'], second = draw_from_deck_of_many_things(
            CORE, ledger['inventory'], deck, attempt_id='draw-2', card_id='Comet',
            now_seconds=ledger['clock']['gameSeconds'])
        self.assertEqual(second['drawnOfAnnounced'], 2)
        self.assertTrue(second['effect']['text'])

        # The orb of dragonkind: attunement keys the variety; the breath
        # weapon runs its daily budget and the individual power fires at
        # 10th caster level.
        ledger, orb = grant_item(CORE, ledger, 'artifact:orbs-of-dragonkind',
                                 dict(kind='carrier', actorId='ally'), owner_id='ally',
                                 apparent_name='A scaled disc')
        attunement = attune_orb_of_dragonkind(CORE, ledger['inventory'], orb,
                                              variety='red')
        self.assertTrue(attunement['individualPower'])
        encounter = open_turn('ally')
        ledger['inventory'], breath = use_orb_breath_weapon(
            CORE, ledger['inventory'], encounter, 'ally', orb, attempt_id='breath-1',
            day_id=campaign_day(ledger))
        self.assertEqual(breath['usesUsedToday'], 1)
        ledger['inventory'], invoked = invoke_orb_power(
            CORE, ledger['inventory'], encounter, 'ally', orb, attempt_id='orb-power-1')
        self.assertEqual(invoked['casterLevel'], 10)
        close(encounter)

        # One receipt space across the intelligent, cursed, and artifact
        # machines, and the session's own invariants, unchanged.
        attempt_ids = list(ledger['inventory'].get('resolvedItemUses', {}))
        self.assertEqual(len(attempt_ids), len(set(attempt_ids)))
        self.assertEqual(sorted(attempt_ids),
                         ['absorb-1', 'breath-1', 'draw-1', 'draw-2', 'helm-don-1',
                          'orb-power-1', 'ram-1', 'staff-power-1', 'staff-power-2',
                          'strike-1'])
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['purchases'],
                            ledger['sales'], ledger['treasure'], ledger['rulings'],
                            ledger['leftBehind'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])


class SessionComposedMachinesTest(unittest.TestCase):
    """Integration pass, stage 5 — the 2026-12-06 machines, composed.

    INTEGRATION-PASS.md's fifth stage: the crystal ball scries through its
    ritual and the telepathy channel carries the once-per-day suggestion to
    the target viewed; the scabbard casts keen edge on its placed blade and
    the sheet composes the threat range with Improved Critical without
    stacking; the spell-storing major holds the scrying-tier spell and
    casts it out through the confirmed longer activation (the 1-hour
    ritual stays caller-timed, like the ball's own ritual); the
    elemental-command ring activated by the confirmed condition feeds
    stoneskin, resist energy, and air walk to the sheet; and the recorded
    mount carries horseshoes, saddlebags, and the pulled vehicle.
    """

    def test_the_2026_12_06_machines_composed(self):
        from tools.blade_relations import (command_keen_edge, draw_blade, place_blade)
        from tools.campaign_ledger import close_encounter, open_encounter
        from tools.crystal_ball import scry, use_ball_power
        from tools.derived_stats import derive_sheet
        from tools.effect_state import active_effects
        from tools.elemental_command import activate_ring, cast_power
        from tools.item_custody import move_item, vehicle_cargo_weight_lb
        from tools.level_history import replay_level_history
        from tools.spell_storing import cast_stored_spell, store_spell
        from tools.vehicle_load import evaluate_vehicle_load

        def open_turn(first_actor):
            nonlocal ledger
            ledger, encounter = open_encounter(ledger, [first_actor])
            ledger, encounter, _, report = advance_encounter_turn(ledger, encounter)
            self.assertTrue(report['turnStarted'])
            return encounter

        def close(encounter):
            nonlocal ledger
            encounter, _ = end_turn(encounter)
            ledger, report = close_encounter(ledger, encounter,
                                             end_seconds=ledger['clock']['gameSeconds'])
            self.assertTrue(report['encounterClosed'])

        ledger = new_campaign_ledger(day_id=1)
        ledger = add_party_member(ledger, 'hero')
        ledger = add_party_member(ledger, 'ally')

        # Act I — the crystal ball: the 1-hour ritual puts a sensor on the
        # chieftain, the telepathy channel opens, and the once-per-day
        # suggestion rides the sensor at its Will DC 14.
        ledger, ball = grant_item(CORE, ledger, 'magic:wondrous:crystal-ball-with-telepathy',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero',
                                  apparent_name='The orb')
        encounter = open_turn('hero')
        ledger['inventory'], seen = scry(
            CORE, ledger['inventory'], encounter, 'hero', ball, attempt_id='scry-1',
            target_creature_id='ogre-chieftain', knowledge_level='secondhand',
            connection='possession-or-garment', target_save_succeeded=False, ritual_completed=True)
        self.assertEqual(seen['status'], 'sensor-live')
        self.assertEqual(seen['save']['modifier'], 1)
        ledger['inventory'], channel = use_ball_power(
            CORE, ledger['inventory'], encounter, 'hero', ball, attempt_id='telepathy-1',
            power_id='telepathy', target_creature_id='ogre-chieftain', day_id=1)
        self.assertEqual(channel['status'], 'caller-adjudicated')
        ledger['inventory'], spoken = use_ball_power(
            CORE, ledger['inventory'], encounter, 'hero', ball, attempt_id='suggestion-1',
            power_id='suggestion', target_creature_id='ogre-chieftain', day_id=1)
        self.assertEqual(spoken['save'], dict(dc=14, mode='negates'))
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            use_ball_power(CORE, ledger['inventory'], encounter, 'hero', ball,
                           attempt_id='suggestion-2', power_id='suggestion',
                           target_creature_id='ogre-chieftain', day_id=1)
        with self.assertRaisesRegex(ValueError, 'No live sensor'):
            use_ball_power(CORE, ledger['inventory'], encounter, 'hero', ball,
                           attempt_id='telepathy-2', power_id='telepathy',
                           target_creature_id='the-dragon')
        close(encounter)

        # Act II — the scabbard: the longsword is placed, keen edge is cast
        # on it (3/day row), the blade is drawn and wielded, and the sheet
        # composes the threat range with Improved Critical without stacking.
        ledger, scabbard = grant_item(CORE, ledger, 'magic:wondrous:scabbard-of-keen-edges',
                                      dict(kind='carrier', actorId='hero'), owner_id='hero',
                                      apparent_name='A worn scabbard')
        ledger, longsword = grant_item(CORE, ledger, 'weapon:longsword',
                                       dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger['inventory'], placed = place_blade(CORE, ledger['inventory'], scabbard,
                                                  longsword, attempt_id='place-1')
        encounter = open_turn('hero')
        ledger['inventory'], _, keen_effects, cast = command_keen_edge(
            CORE, ledger['inventory'], encounter, 'hero', scabbard, attempt_id='keen-1',
            day_id=1, confirmed_action='standard', caller_provokes=False)
        close(encounter)
        self.assertEqual(cast['status'], 'applied')
        self.assertEqual(cast['usesUsed'], 1)
        self.assertEqual(cast['bladeInstanceId'], longsword)
        ledger['inventory'], drawn = draw_blade(CORE, ledger['inventory'], scabbard,
                                                attempt_id='draw-1')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', longsword,
                                         hand='primary')
        catalog = CORE['effects']['spellEffectsBySpellId']
        history = replay_level_history(CORE, ['fighter'])
        pairs = active_effects(keen_effects, catalog,
                               dict(gameSeconds=ledger['clock']['gameSeconds'] + 1))
        feat = [dict(featId='improved-critical', choices=dict(weaponId='weapon:longsword'))]

        def threat(active_effects, feats):
            sheet = derive_sheet(CORE, history, 'human',
                                 dict(str=14, dex=12, con=12, int=10, wis=10, cha=10),
                                 inventory_state=ledger['inventory'], actor_id='hero',
                                 skill_ranks={}, active_effects=active_effects,
                                 feat_choices=feats)
            line = next(a for a in sheet['attacks'] if a.get('itemId') == 'weapon:longsword')
            return line['criticalProfile']['threatMinimum']

        self.assertEqual(threat([], []), 19)
        self.assertEqual(threat(pairs, []), 17)
        self.assertEqual(threat([], feat), 17)
        # The doubling never stacks: feat and spell land on the same 17.
        self.assertEqual(threat(pairs, feat), 17)

        # Act III — the spell-storing major holds the scrying-tier spell at
        # its minimum caster level. The stored 1-hour ritual needs the
        # confirmed longer activation; the cast then runs caller-timed and
        # the stored spell is expended.
        ledger, major = grant_item(CORE, ledger, 'magic:rings:spell-storing-major',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero',
                                   apparent_name='A heavy band')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', major,
                                         slotId='ring-left')
        ledger['inventory'], scrying_stored = store_spell(
            CORE, ledger['inventory'], 'hero', major, attempt_id='store-major-1',
            spell_id='scrying', storing_cast_confirmed=True)
        self.assertEqual(scrying_stored['storedLevels'], 3)
        self.assertEqual(scrying_stored['stored']['casterLevel'], 3)
        encounter = open_turn('hero')
        with self.assertRaisesRegex(ValueError, 'confirm the longer cast'):
            cast_stored_spell(CORE, ledger['inventory'], encounter, 'hero', major,
                              attempt_id='castout-major-1', spell_id='scrying',
                              confirmed_action='standard', caller_provokes=False)
        ledger['inventory'], spent, scry_effects, castout = cast_stored_spell(
            CORE, ledger['inventory'], encounter, 'hero', major,
            attempt_id='castout-major-1', spell_id='scrying', longer_cast_confirmed=True,
            caller_provokes=False)
        close(encounter)
        self.assertIsNone(castout['action'])
        self.assertEqual(ledger['inventory']['itemsByInstanceId'][major]
                         ['state']['storedSpells'], [])

        # Act IV — the elemental-command rings activated by the confirmed
        # condition feed the sheet: the air ring's air walk and unlimited
        # resist energy, and the earth ring's stoneskin (the air ring has no
        # stoneskin row — the earth ring's week window carries it), all at
        # CL 15th.
        ledger, air = grant_item(CORE, ledger, 'magic:rings:elemental-command-air',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero',
                                 apparent_name='A thin silver ring')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'hero', air,
                                         slotId='ring-right')
        ledger, earth = grant_item(CORE, ledger, 'magic:rings:elemental-command-earth',
                                   dict(kind='carrier', actorId='ally'), owner_id='ally',
                                   apparent_name='A stone-grey ring')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'ally', earth,
                                         slotId='ring-left')
        ledger['inventory'], activation = activate_ring(
            CORE, ledger['inventory'], 'hero', air, attempt_id='activate-air',
            condition_confirmed=True)
        self.assertEqual(activation['masqueradeEnded'], 'ring of feather falling')
        ledger['inventory'], earth_activation = activate_ring(
            CORE, ledger['inventory'], 'ally', earth, attempt_id='activate-earth',
            condition_confirmed=True)
        air_effects = []
        encounter = open_turn('hero')
        ledger['inventory'], _, walking, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='airwalk-1',
            power_id='air-walk', day_id=1)
        air_effects.extend(walking)
        ledger['inventory'], _, resisting, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'hero', air, attempt_id='resist-1',
            power_id='resist-energy')
        air_effects.extend(resisting)
        close(encounter)
        ally_effects = []
        encounter = open_turn('ally')
        ledger['inventory'], _, skin, receipt = cast_power(
            CORE, ledger['inventory'], encounter, 'ally', earth, attempt_id='stoneskin-1',
            power_id='stoneskin', now_seconds=ledger['clock']['gameSeconds'])
        ally_effects.extend(skin)
        close(encounter)
        hero_pairs = active_effects(air_effects, catalog,
                                    dict(gameSeconds=ledger['clock']['gameSeconds'] + 1))
        hero_sheet = derive_sheet(CORE, history, 'human',
                                  dict(str=14, dex=12, con=12, int=10, wis=10, cha=10),
                                  inventory_state=ledger['inventory'], actor_id='hero',
                                  skill_ranks={}, active_effects=hero_pairs)
        self.assertIn('air-walk', hero_sheet['aerialModesById'])
        ally_pairs = active_effects(ally_effects, catalog,
                                    dict(gameSeconds=ledger['clock']['gameSeconds'] + 1))
        ally_sheet = derive_sheet(CORE, replay_level_history(CORE, ['barbarian']), 'human',
                                  dict(str=16, dex=12, con=14, int=10, wis=10, cha=10),
                                  inventory_state=ledger['inventory'], actor_id='ally',
                                  skill_ranks={}, active_effects=ally_pairs)
        self.assertEqual(ally_sheet['damageReduction'],
                         [dict(amount=10, bypassAnyOf=[['adamantine']])])

        # Act V — the recorded mount: horseshoes on the hooves, saddlebags
        # on the saddle with cargo inside, and the cart on the vehicle slot
        # — all on the same recorded mount, with the unrecorded actor
        # refused.
        ledger['inventory']['mountCreatureIdByInstanceId']['steed'] = 'horse-heavy'
        ledger, shoes = grant_item(CORE, ledger, 'magic:wondrous:horseshoes-of-speed',
                                   dict(kind='carrier', actorId='steed'), owner_id='steed',
                                   apparent_name='Four bright shoes')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'steed', shoes,
                                         slotId='hooves')
        ledger, bags = grant_item(CORE, ledger, 'gear:saddlebags',
                                  dict(kind='carrier', actorId='steed'), owner_id='steed')
        ledger['inventory'] = equip_item(CORE, ledger['inventory'], 'steed', bags,
                                         slotId='saddle')
        ledger, feed = grant_item(CORE, ledger, 'gear:rope-hemp-50-ft',
                                  dict(kind='carrier', actorId='steed'), owner_id='steed')
        ledger['inventory'] = move_item(CORE, ledger['inventory'], feed,
                                        dict(kind='container', containerInstanceId=bags),
                                        access_confirmed=True)
        # The vehicle is a world container; the recorded mount pulls it.
        ledger, cart = grant_item(CORE, ledger, 'gear:cart',
                                  dict(kind='world', locationId='camp'), owner_id='hero')
        ledger, chest = grant_item(CORE, ledger, 'gear:chest-empty',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        ledger['inventory'] = move_item(CORE, ledger['inventory'], chest,
                                        dict(kind='container', containerInstanceId=cart),
                                        access_confirmed=True)
        cargo = vehicle_cargo_weight_lb(CORE, ledger['inventory'], cart)
        self.assertGreater(cargo, 0)
        pull = evaluate_vehicle_load(CORE, 'gear:cart', {'steed': 'horse-heavy'},
                                     cargo_weight_lb=cargo)
        self.assertTrue(pull['canPull'])
        ledger, stray_bags = grant_item(CORE, ledger, 'gear:saddlebags',
                                        dict(kind='carrier', actorId='ally'), owner_id='ally')
        with self.assertRaisesRegex(ValueError, 'Saddlebags wear on the saddle of a mount'):
            equip_item(CORE, ledger['inventory'], 'ally', stray_bags, slotId='saddle')

        # One receipt space across the five machines, and the session's own
        # invariants, unchanged.
        attempt_ids = list(ledger['inventory'].get('resolvedItemUses', {}))
        self.assertEqual(len(attempt_ids), len(set(attempt_ids)))
        self.assertEqual(sorted(attempt_ids),
                         ['activate-air', 'activate-earth', 'airwalk-1',
                          'castout-major-1', 'draw-1', 'keen-1', 'place-1', 'resist-1',
                          'scry-1', 'stoneskin-1', 'store-major-1', 'suggestion-1',
                          'telepathy-1'])
        entry_ids = sorted(record['entryId'] for group in
                           (ledger['timePassage'], ledger['encounters'], ledger['activations'],
                            ledger['identifications'], ledger['reveals'], ledger['purchases'],
                            ledger['sales'], ledger['treasure'], ledger['rulings'],
                            ledger['leftBehind'])
                           for record in group)
        self.assertEqual(entry_ids, list(range(1, len(entry_ids) + 1)))
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(sorted(view.keys()), ['dayId', 'inventory', 'party', 'xp'])


if __name__ == '__main__':
    unittest.main()
