"""The chime of interruption — the strike transaction and its windows.

Canon (WONDROUS ITEMS.txt): the chime can be struck once every 10 minutes,
its resonant tone lasts for 3 full minutes, and while resonating no spell
requiring a verbal component can be cast within 30 feet unless the caster
makes a Concentration check (DC 15 + the spell's level). The machine gates
the cooldown against the game clock (the last strike recorded on the
item's state) and records the resonance window and its field facts; the
silencing stays caller-side. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import encounter_clock, new_encounter, start_next_turn
from tools.instruments import strike_chime
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, move_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def carry(slug='chime-of-interruption', actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


class ChimeTypingTest(unittest.TestCase):
    """The chime types with its stated windows; unsupported chimes do not."""

    def test_the_profile(self):
        item = ITEMS['magic:wondrous:chime-of-interruption']
        self.assertEqual(item['resolution'], 'supported-workflow')
        profile = item['chimeInterruptionProfile']
        self.assertEqual((profile['cooldownMinutes'], profile['resonanceMinutes']),
                         (10, 3))
        self.assertEqual(profile['radiusFt'], 30)
        self.assertEqual(profile['concentrationDCBase'], 15)
        self.assertTrue(profile['concentrationDCPlusSpellLevel'])
        self.assertIn('no spell requiring a verbal component', profile['gateText'])
        self.assertIn('DC 15 + the spell\'s level', profile['gateText'])

    def test_the_chime_of_opening_has_no_strike_machine(self):
        self.assertEqual(ITEMS['magic:wondrous:chime-of-opening']['resolution'],
                         'supported-workflow')
        self.assertNotIn('chimeInterruptionProfile', ITEMS['magic:wondrous:chime-of-opening'])


class ChimeStrikeTest(unittest.TestCase):
    """The strike transaction: cooldown gated, resonance window recorded."""

    def strike(self, seconds=9000, attempt_id='strike-1', slug='chime-of-interruption',
               **overrides):
        inventory, key = carry(slug)
        facts = dict(confirmed_action='standard')
        facts.update(overrides)
        return strike_chime(CORE, inventory, clock(seconds), 'hero', key,
                            attempt_id=attempt_id, **facts), key

    def test_the_first_strike_resonates(self):
        (inventory, spent, receipt), key = self.strike()
        self.assertEqual(receipt['status'], 'resonating')
        self.assertEqual(receipt['struckAtSeconds'], 9000)
        self.assertEqual(receipt['resonatesUntilSeconds'], 9000 + 180)
        self.assertEqual(receipt['cooldownUntilSeconds'], 9000 + 600)
        self.assertEqual(receipt['radiusFt'], 30)
        self.assertEqual(receipt['gate']['concentrationDCBase'], 15)
        self.assertTrue(receipt['gate']['concentrationDCPlusSpellLevel'])
        state = inventory['itemsByInstanceId'][key]['state']['chimeState']
        self.assertEqual(state['lastStruckSeconds'], 9000)
        self.assertEqual(state['lastResonatedUntilSeconds'], 9180)
        self.assertIn('strike-1', inventory['resolvedItemUses'])

    def test_the_ten_minute_cooldown_gates(self):
        (inventory, spent, receipt), key = self.strike()
        with self.assertRaisesRegex(ValueError, 'struck 100 seconds ago'):
            strike_chime(CORE, inventory, clock(9100), 'hero', key,
                         attempt_id='strike-2', confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'once every 10 minutes'):
            strike_chime(CORE, inventory, clock(9599), 'hero', key,
                         attempt_id='strike-2', confirmed_action='standard')
        inventory, spent, receipt = strike_chime(CORE, inventory, clock(9600), 'hero',
                                                 key, attempt_id='strike-2',
                                                 confirmed_action='standard')
        self.assertEqual(receipt['struckAtSeconds'], 9600)
        self.assertEqual(receipt['resonatesUntilSeconds'], 9780)

    def test_the_gates(self):
        with self.assertRaisesRegex(ValueError, 'A supported chime is required'):
            self.strike(slug='chime-of-opening')
        with self.assertRaisesRegex(ValueError, 'Confirm the action spent striking'):
            self.strike(confirmed_action=None)
        inventory, key = carry()
        inventory = move_item(CORE, inventory, key, dict(kind='world', locationId='camp'),
                              access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'carried by the striking actor'):
            strike_chime(CORE, inventory, clock(), 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')
        inventory, key = carry()
        not_my_turn, _ = start_next_turn(new_encounter(['ally', 'hero']))
        with self.assertRaisesRegex(ValueError, 'Not the striking actor'):
            strike_chime(CORE, inventory, not_my_turn, 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')
        inventory, spent, receipt = strike_chime(CORE, inventory, clock(), 'hero', key,
                                                 attempt_id='strike-1',
                                                 confirmed_action='standard')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            strike_chime(CORE, inventory, clock(9600), 'hero', key,
                         attempt_id='strike-1', confirmed_action='standard')


INSTRUMENTS = ('horn-of-blasting', 'horn-of-blasting-greater', 'horn-of-fog',
               'horn-of-goodness-evil', 'horn-of-the-tritons', 'horn-of-valhalla',
               'drums-of-panic', 'harp-of-charming', 'gem-of-brightness',
               'gem-of-seeing', 'pipes-of-haunting', 'pipes-of-pain',
               'pipes-of-the-sewers', 'pipes-of-sounding', 'eversmoking-bottle',
               'robe-of-scintillating-colors')


def hold(slug, actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


def sound(slug, power_id, attempt_id='try-1', seconds=9000, **overrides):
    inventory, key = hold(slug)
    encounter = clock(seconds)
    facts = dict(caller_action='standard', caller_provokes=False)
    facts.update(overrides)
    return speak_command_word(CORE, inventory, encounter, 'hero', key,
                              attempt_id=attempt_id, power_id=power_id, **facts), key


def day_of(seconds):
    return seconds // 86400


class InstrumentStampsTest(unittest.TestCase):
    """The sixteen instruments activate on the command-word machine."""

    def test_all_sixteen_type_with_powers(self):
        for slug in INSTRUMENTS:
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertTrue(item.get('commandWordPowers'), slug)
            for row in item['commandWordPowers']:
                self.assertTrue(row.get('payload'), (slug, row.get('id')))

    def test_the_wondrous_family_still_confirms_the_item_prose_action(self):
        inventory, key = hold('horn-of-blasting')
        with self.assertRaisesRegex(ValueError, 'confirm-action-from-the-item-prose'):
            speak_command_word(CORE, inventory, clock(), 'hero', key,
                               attempt_id='try-1', power_id='sonic-blast')

    def test_the_gem_of_brightness_spends_its_charge_pool(self):
        (inventory, spent, receipt), key = sound('gem-of-brightness',
                                                 'hooded-lantern-light')
        self.assertNotIn('chargesRemaining', receipt)
        # re-sound on the same ledger with the charges already drawn down
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9006), 'hero', key, attempt_id='try-ray',
            power_id='blinding-ray', caller_action='standard', caller_provokes=False)
        self.assertEqual(receipt['chargesRemaining'], 49)
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9012), 'hero', key, attempt_id='try-flare',
            power_id='blinding-flare', caller_action='standard', caller_provokes=False)
        self.assertEqual(receipt['chargesRemaining'], 44)
        for attempt in range(44, 0, -1):
            inventory, spent, receipt = speak_command_word(
                CORE, inventory, clock(9018 + attempt), 'hero', key,
                attempt_id=f'drain-{attempt}', power_id='blinding-ray',
                caller_action='standard', caller_provokes=False)
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['nonmagical'])
        with self.assertRaisesRegex(ValueError, 'no-charges-remaining'):
            speak_command_word(CORE, inventory, clock(9100), 'hero', key,
                               attempt_id='post-empty', power_id='blinding-ray',
                               caller_action='standard', caller_provokes=False)

    def test_the_valhalla_window_is_the_rolling_seven_days(self):
        (inventory, spent, receipt), key = sound('horn-of-valhalla',
                                                 'summon-barbarians',
                                                 weekly_limit=1)
        self.assertEqual(receipt['weekUsesRemaining'], 0)
        varieties = ITEMS['magic:wondrous:horn-of-valhalla']['commandWordPowers'][0]
        self.assertEqual(sorted(varieties['payload']['varietiesById']),
                         ['brass', 'bronze', 'iron', 'silver'])
        with self.assertRaisesRegex(ValueError, 'no-weekly-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9000 + 6 * 86400), 'hero', key,
                               attempt_id='v-2', power_id='summon-barbarians',
                               caller_action='standard', caller_provokes=False,
                               weekly_limit=1)
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9000 + 7 * 86400), 'hero', key,
            attempt_id='v-3', power_id='summon-barbarians',
            caller_action='standard', caller_provokes=False,
            weekly_limit=1)
        self.assertEqual(receipt['weekUsesRemaining'], 0)

    def test_the_daily_limited_instruments_gate_on_the_campaign_day(self):
        (inventory, spent, receipt), key = sound('horn-of-goodness-evil', 'blow-ward',
                                                 daily_limit=1,
                                                 day_id=day_of(9000))
        self.assertEqual(receipt['usage']['uses'], 1)
        day = receipt['usage']['dayId']
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9006), 'hero', key,
                               attempt_id='h-2', power_id='blow-ward',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=1, day_id=day)
        inventory2, key2 = hold('pipes-of-haunting')
        encounter = clock(9000)
        day2 = day_of(9000)
        inventory2, spent, receipt = speak_command_word(
            CORE, inventory2, encounter, 'hero', key2,
            attempt_id='p-1', power_id='play',
            caller_action='standard', caller_provokes=False,
            daily_limit=2, day_id=day2)
        inventory2, spent, receipt = speak_command_word(
            CORE, inventory2, clock(9006), 'hero', key2,
            attempt_id='p-2', power_id='play',
            caller_action='standard', caller_provokes=False,
            daily_limit=2, day_id=day2)
        self.assertEqual(receipt['usage']['uses'], 2)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory2, clock(9012), 'hero', key2,
                               attempt_id='p-3', power_id='play',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=2, day_id=day2)

    def test_the_payloads_carry_the_prose_facts(self):
        rows = {slug: ITEMS['magic:wondrous:' + slug]['commandWordPowers']
                for slug in INSTRUMENTS}
        blast = rows['horn-of-blasting'][0]['payload']
        self.assertEqual((blast['sonicDamage'], blast['coneFt']), ('5d6', 40))
        self.assertEqual(blast['cumulativeExplosion']['chancePct'], 20)
        greater = rows['horn-of-blasting-greater'][0]['payload']
        self.assertEqual((greater['sonicDamage'], greater['save']['dc']), ('10d6', 19))
        self.assertEqual(rows['horn-of-the-tritons'][0]['payload']['tritonDailyLimit'], 3)
        self.assertEqual(len(rows['horn-of-the-tritons'][0]['payload']['functionsById']), 3)
        valhalla = rows['horn-of-valhalla'][0]['payload']
        self.assertEqual(valhalla['unqualified'],
                         'attacked by the barbarians she herself summoned')
        self.assertTrue(valhalla['constructs'])
        self.assertIn('1 hour has elapsed', valhalla['serviceLimit'])
        drums = rows['drums-of-panic'][0]['payload']
        self.assertEqual((drums['radiusFt'], drums['safeZoneRadiusFt']), (120, 20))
        harp = rows['harp-of-charming'][0]['payload']
        self.assertEqual(harp['performCheck'], dict(skill='Perform (string instruments)',
                                                    dc=14))
        gem = rows['gem-of-seeing'][0]
        self.assertEqual((gem['dailyLimit'], gem['payload']['asSpell']),
                         (30, 'true-seeing'))
        sewers = rows['pipes-of-the-sewers'][0]['payload']
        self.assertEqual(sewers['performCheck']['secondCallWithinADayDC'], 15)
        self.assertIn('caller-side', sewers['summonResolution'])
        scintillate = rows['robe-of-scintillating-colors'][0]
        self.assertEqual(scintillate['payload']['concealment'],
                         dict(startPct=10, stepPct=10, maxPct=50))
        self.assertEqual(scintillate['dailyLimit'], 10)
        bottle = rows['eversmoking-bottle']
        self.assertEqual(sorted(row['id'] for row in bottle), ['reseal', 'unstopper'])
        unstopper = next(row for row in bottle if row['id'] == 'unstopper')
        self.assertEqual(unstopper['payload']['fullRadiusFt'], 100)


if __name__ == '__main__':
    unittest.main()
