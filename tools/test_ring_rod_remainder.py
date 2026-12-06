"""Ring and rod remainder batch — vs POTIONS RINGS AND RODS.txt.

The 2026-12-06 slice types the last sixteen command-ring powers and the last
eleven rods. Rings ride the family baseline (a standard-action command word
that does not provoke); rods follow per-item prose — verbatim-stated actions
ride verbatim, and physical manipulations (touches, button pushes, the
pointed ray) default to a move action per the ruling. Charged pools and
total-use consumables deplete item state; the caller adjudicates payloads.
Canon: POTIONS RINGS AND RODS.txt.
"""
import json
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory
from tools.item_command_word import command_word_plan, speak_command_word

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def encounter():
    enc, _ = start_next_turn(new_encounter(['hero']))
    return enc


def worn(item_id, slot='ring-right'):
    ledger = new_inventory()
    ledger, key = add_item(CORE, ledger, item_id,
                           dict(kind='carrier', actorId='hero'), owner_id='hero')
    return equip_item(CORE, ledger, 'hero', key, slotId=slot), key


def grant_operations(item):
    return [g['modifier']['operation'] for g in item.get('itemGrants', [])]


def row_for(item, power_id):
    row, = [r for r in item['commandWordPowers'] if r['id'] == power_id]
    return row


class RingRemainderGrantTest(unittest.TestCase):
    """Continual and payload rings ride itemGrants with verbatim facts."""

    def test_the_payload_grants_type(self):
        self.assertEqual(grant_operations(ITEMS['magic:rings:counterspells']),
                         ['counterspell-store'])
        store = ITEMS['magic:rings:counterspells']['itemGrants'][0]['modifier']
        self.assertEqual((store['storedSpellLevelMin'], store['storedSpellLevelMax'],
                          store['castOut']), (1, 6, False))
        self.assertIn('no knowledge required', store['countersAction'])
        self.assertEqual(grant_operations(ITEMS['magic:rings:evasion']), ['evasion'])
        self.assertEqual(grant_operations(ITEMS['magic:rings:feather-falling']),
                         ['feather-fall'])
        fall = ITEMS['magic:rings:feather-falling']['itemGrants'][0]['modifier']
        self.assertEqual(fall['spellLikeComparableTo'], 'feather-fall')
        self.assertIn('falls more than 5 feet', fall['trigger'])
        self.assertEqual(grant_operations(ITEMS['magic:rings:force-shield']),
                         ['shield-ac'])
        shield = ITEMS['magic:rings:force-shield']['itemGrants'][0]['modifier']
        self.assertEqual((shield['amount'], shield['bonusType'], shield['armorCheckPenalty']),
                         (2, 'shield', 0))
        self.assertEqual(shield['toggle']['action'], 'free')
        self.assertEqual(grant_operations(ITEMS['magic:rings:friend-shield-pair']),
                         ['spell-like'])
        pair = ITEMS['magic:rings:friend-shield-pair']['itemGrants'][0]['modifier']
        self.assertEqual(pair['spellId'], 'shield-other')
        self.assertEqual(pair['rangeLimit'], 'none between the pair')
        self.assertEqual(grant_operations(ITEMS['magic:rings:regeneration']),
                         ['regeneration'])
        regen = ITEMS['magic:rings:regeneration']['itemGrants'][0]['modifier']
        self.assertEqual(regen['hpPerLevel'], dict(amount=1, per='hour'))
        self.assertEqual(regen['nonlethalPerLevel'], dict(amount=1, per='5-minutes'))
        self.assertEqual(grant_operations(ITEMS['magic:rings:sustenance']),
                         ['nourishment'])
        nourish = ITEMS['magic:rings:sustenance']['itemGrants'][0]['modifier']
        self.assertEqual((nourish['sleepHoursForFullRest'], nourish['fullRestHoursEquivalent']),
                         (2, 8))
        self.assertEqual(nourish['attunement'], dict(days=7, breaksIfRemoved=True))

    def test_wizardry_doubles_one_arcane_level_each(self):
        for suffix, level in (('wizardry-i', 1), ('wizardry-ii', 2),
                              ('wizardry-iii', 3), ('wizardry-iv', 4)):
            grants = ITEMS['magic:rings:' + suffix]['itemGrants']
            self.assertEqual(len(grants), 1, suffix)
            modifier = grants[0]['modifier']
            self.assertEqual(modifier['operation'], 'spell-slots-doubling', suffix)
            self.assertEqual(modifier['arcaneSpellLevelDoubled'], level, suffix)
            self.assertEqual(modifier['bonusSpellsNotDoubled'], True, suffix)


class RingRemainderCommandTest(unittest.TestCase):
    """On-command rings ride the command-word transaction on the baseline."""

    def test_the_family_baseline_carries_the_rows(self):
        for key in ('magic:rings:djinni-calling', 'magic:rings:ram',
                    'magic:rings:shooting-stars', 'magic:rings:three-wishes',
                    'magic:rings:x-ray-vision'):
            for row in ITEMS[key]['commandWordPowers']:
                self.assertEqual((row['action'], row['provokes'],
                                  row['activation']), ('standard', False,
                                                       'command-word'), (key, row['id']))

    def test_djinni_calling_gates_on_the_next_round(self):
        payload = row_for(ITEMS['magic:rings:djinni-calling'], 'djinni-call')['payload']
        self.assertTrue(payload['gatesSpecificDjinni'])
        self.assertEqual(payload['djinniArrivesOn'], 'next-round')
        self.assertEqual(payload['serviceMax'], dict(amount=1, unit='hour', per='day'))
        self.assertTrue(payload['ringDiesIfDjinniKilled'])

    def test_the_ram_pool_depletes_to_nonmagical(self):
        state, key = worn('magic:rings:ram')
        plan = command_word_plan(CORE, state, 'hero', key, power_id='ram-blow',
                                 caller_provokes=False, charge_cost=3, day_id=1)
        self.assertEqual(plan['action'], 'standard')
        payload = row_for(ITEMS['magic:rings:ram'], 'ram-blow')['payload']['rangedAttack']
        self.assertEqual(payload['damageByChargeCost'], {'1': '1d6', '2': '2d6', '3': '3d6'})
        self.assertEqual(payload['maxRangeFt'], 50)
        bull = payload['bullRush']
        self.assertEqual((bull['strengthScore'], bull['size'],
                          bull['bonusByChargeCost']), (25, 'Large', {'2': 1, '3': 2}))
        doors = row_for(ITEMS['magic:rings:ram'], 'ram-doors')['payload']['doorOpening']
        self.assertEqual(doors['strengthScoreByChargeCost'], {'1': 25, '2': 27, '3': 29})
        state, _, receipt = speak_command_word(CORE, state, encounter(), 'hero', key,
                                               attempt_id='ram-1', power_id='ram-blow',
                                               caller_provokes=False, charge_cost=3)
        self.assertEqual(receipt['chargesRemaining'], 47)
        for n in range(47):
            state, _, receipt = speak_command_word(
                CORE, state, encounter(), 'hero', key,
                attempt_id=f'ram-{n + 2}', power_id='ram-blow',
                caller_provokes=False, charge_cost=1)
        self.assertEqual((receipt['chargesRemaining'],
                          state['itemsByInstanceId'][key]['state']['nonmagical']), (0, True))
        with self.assertRaisesRegex(ValueError, 'no-charges-remaining'):
            speak_command_word(CORE, state, encounter(), 'hero', key,
                               attempt_id='ram-dry', power_id='ram-blow',
                               caller_provokes=False, charge_cost=1)

    def test_shooting_stars_rides_six_powers(self):
        rows = ITEMS['magic:rings:shooting-stars']['commandWordPowers']
        self.assertEqual([r['id'] for r in rows],
                         ['dancing-lights', 'light', 'ball-lightning',
                          'shooting-stars', 'faerie-fire', 'spark-shower'])
        by_id = {r['id']: r for r in rows}
        self.assertEqual(by_id['light']['dailyLimit'], 2)
        self.assertEqual(by_id['faerie-fire']['dailyLimit'], 2)
        self.assertEqual(by_id['spark-shower']['dailyLimit'], 1)
        self.assertEqual(by_id['dancing-lights']['payload']['cadence'],
                         dict(amount=1, per='hour'))
        self.assertEqual(by_id['shooting-stars']['payload']['cadence'],
                         dict(amount=3, per='week'))
        volley = by_id['shooting-stars']['payload']['volley']
        self.assertEqual((volley['stars'], volley['impactDamage'],
                          volley['fireSpread']['reflexDc']), (3, 12, 13))
        shower = by_id['spark-shower']['payload']['arc']
        self.assertEqual((shower['damageNonmetal'], shower['damageMetal']),
                         ('2d8', '4d8'))
        balls = by_id['ball-lightning']['payload']['rangedAttack']['damagePerBall']
        self.assertEqual((balls['1'], balls['4']), ('4d6', '1d6'))
        # The daily limiter holds on the typed daily powers.
        state, key = worn('magic:rings:shooting-stars')
        for n in (1, 2):
            state, _, _ = speak_command_word(CORE, state, encounter(), 'hero', key,
                                             attempt_id=f'ss-light-{n}', power_id='light',
                                             caller_provokes=False, daily_limit=2, day_id=1)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, state, encounter(), 'hero', key,
                               attempt_id='ss-light-3', power_id='light',
                               caller_provokes=False, daily_limit=2, day_id=1)

    def test_three_wishes_empties_to_nonmagical(self):
        row = row_for(ITEMS['magic:rings:three-wishes'], 'wish')
        self.assertEqual(row['usesEver'], 3)
        state, key = worn('magic:rings:three-wishes')
        for n in (1, 2, 3):
            state, _, receipt = speak_command_word(CORE, state, encounter(), 'hero', key,
                                                   attempt_id=f'wish-{n}', power_id='wish',
                                                   caller_provokes=False)
            self.assertEqual(receipt['usesRemaining'], 3 - n)
        self.assertTrue(state['itemsByInstanceId'][key]['state']['nonmagical'])
        with self.assertRaisesRegex(ValueError, 'no-uses-remaining'):
            speak_command_word(CORE, state, encounter(), 'hero', key,
                               attempt_id='wish-4', power_id='wish',
                               caller_provokes=False)

    def test_x_ray_vision_rides_the_penetration_table(self):
        payload = row_for(ITEMS['magic:rings:x-ray-vision'], 'x-ray-vision')['payload']
        self.assertEqual((payload['visionRangeFt'], payload['seesAsNormalLight'],
                          payload['leadBlocks']), (20, True, True))
        self.assertEqual(payload['penetration'], dict(stoneFt=1, commonMetalIn=1,
                                                     woodOrDirtFt=3))
        self.assertEqual(payload['exhaustion'],
                         dict(constitutionDamage=1, per='minute', graceMinutesPerDay=10))


class RodRemainderTest(unittest.TestCase):
    """Rods: verbatim actions ride verbatim; physical acts default to move."""

    def test_absorption_pools_passively(self):
        grants = ITEMS['magic:rods:absorption']['itemGrants']
        self.assertEqual(grants[0]['modifier']['operation'], 'spell-absorption')
        pool = grants[0]['modifier']
        self.assertEqual((pool['poolMax'], pool['rechargeable']), (50, False))
        self.assertIn('none if the rod is in hand', pool['absorbAction'])
        self.assertEqual(grants[0]['scope'], 'possessed')

    def test_cancellation_is_a_move_action_with_one_brittle_use(self):
        row = row_for(ITEMS['magic:rods:cancellation'], 'drain-item')
        self.assertEqual((row['action'], row['payload']['chargePool']),
                         ('move', dict(total=1, depletesTo='brittle')))
        payload = row['payload']
        self.assertEqual(payload['will'], dict(dc=23, mode='prevents'))
        self.assertTrue(payload['holderSaveSubstitution']['betterBonus'])
        self.assertIn('wish or miracle', payload['restoration'])
        state, key = worn('magic:rods:cancellation', slot='hands')
        plan = command_word_plan(CORE, state, 'hero', key, power_id='drain-item',
                                 caller_provokes=True, day_id=1)
        self.assertEqual((plan['action'], plan['provokes'], plan['blockerIds']),
                         ('move', True, []))
        state, _, receipt = speak_command_word(CORE, state, encounter(), 'hero', key,
                                               attempt_id='canx-1', power_id='drain-item',
                                               caller_provokes=True)
        self.assertEqual(receipt['chargesRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'no-charges-remaining'):
            speak_command_word(CORE, state, encounter(), 'hero', key,
                               attempt_id='canx-2', power_id='drain-item',
                               caller_provokes=True)

    def test_flailing_transforms_on_the_verbatim_move_action(self):
        rows = {r['id']: r for r in ITEMS['magic:rods:flailing']['commandWordPowers']}
        self.assertEqual((rows['flail-form']['action'],
                          rows['flail-form']['payload']['toggle']), ('move', True))
        self.assertEqual(rows['flail-form']['payload']['weaponForm'],
                         '+3 dire flail (double weapon)')
        burst = rows['defense-burst']
        self.assertEqual((burst['action'], burst['dailyLimit']), ('free', 1))
        self.assertEqual(burst['payload']['bonuses'],
                         dict(ac=dict(amount=4, bonusType='deflection'),
                              saves=dict(amount=4, bonusType='resistance')))

    def test_flame_extinguishing_touches_free_and_spends_the_pool(self):
        rows = {r['id']: r for r in
                ITEMS['magic:rods:flame-extinguishing']['commandWordPowers']}
        self.assertEqual(rows['touch-extinguish']['action'], 'standard')
        self.assertEqual(rows['touch-extinguish']['payload']['chargeCost'], 0)
        charged = rows['extinguish']
        self.assertEqual(charged['action'], 'standard')
        self.assertEqual(charged['payload']['chargePool']['total'], 10)
        modes = charged['payload']['modes']
        self.assertEqual((modes['large-or-larger-nonmagical']['cost'],
                          modes['large-or-larger-magic']['cost'],
                          modes['fire-creature']['cost']), (1, 2, 3))
        self.assertEqual(modes['fire-creature']['damage'], dict(dice='6d6'))
        state, key = worn('magic:rods:flame-extinguishing', slot='hands')
        state, _, receipt = speak_command_word(CORE, state, encounter(), 'hero', key,
                                               attempt_id='flame-1', power_id='extinguish',
                                               caller_provokes=False, charge_cost=2)
        self.assertEqual(receipt['chargesRemaining'], 8)
        state, _, receipt = speak_command_word(CORE, state, encounter(), 'hero', key,
                                               attempt_id='flame-touch',
                                               power_id='touch-extinguish',
                                               caller_provokes=False)
        self.assertNotIn('chargesRemaining', receipt)
        self.assertEqual(state['itemsByInstanceId'][key]['state']['remainingCharges'], 8)

    def test_lordly_might_verbatim_standard_and_ruled_moves(self):
        rows = {r['id']: r for r in ITEMS['magic:rods:lordly-might']['commandWordPowers']}
        self.assertEqual(rows['fear']['action'], 'standard')
        self.assertEqual(rows['fear']['payload']['will'], dict(dc=16, mode='partial'))
        for power_id in ('hold-person', 'vampiric-touch'):
            self.assertEqual(rows[power_id]['action'], 'move', power_id)
            self.assertTrue(rows[power_id]['payload']['meleeTouchAttack'], power_id)
        for power_id in ('flaming-sword', 'battleaxe', 'spear', 'pole-ladder', 'compass'):
            self.assertEqual(rows[power_id]['action'], 'move', power_id)
        self.assertEqual(rows['fear']['dailyLimit'], 1)
        self.assertEqual(rows['hold-person']['dailyLimit'], 1)
        mace, = [g for g in ITEMS['magic:rods:lordly-might']['itemGrants']]
        self.assertEqual(mace['modifier']['form'], '+2 light mace')

    def test_negation_rays_as_a_move_action_three_per_day(self):
        row = row_for(ITEMS['magic:rods:negation'], 'negate-item')
        self.assertEqual((row['action'], row['dailyLimit']), ('move', 3))
        self.assertEqual((row['payload']['casterLevel'], row['payload']['itemsOnly']),
                         (15, True))
        self.assertEqual(row['payload']['ray'], dict(rangedTouchAttack=True, save='none'))
        self.assertTrue(row['payload']['instantaneousEffectsNeedReadyAction'])

    def test_python_rides_the_verbatim_standard_and_full_round(self):
        rows = {r['id']: r for r in ITEMS['magic:rods:python']['commandWordPowers']}
        self.assertEqual((rows['animate']['action'], rows['revert']['action']),
                         ('standard', 'full-round'))
        payload = rows['animate']['payload']
        self.assertEqual((payload['creatureId'], payload['retainsEnhancementBonus']),
                         ('snake-giant-constrictor', 1))
        revert = rows['revert']['payload']
        self.assertEqual(revert['deathCooldown'], dict(days=3))
        staff, = ITEMS['magic:rods:python']['itemGrants']
        self.assertEqual((staff['modifier']['operation'],
                          staff['modifier']['attackBonus']), ('weapon-form', '+1/+1'))

    def test_rulership_rules_for_a_consumable_500_minutes(self):
        row = row_for(ITEMS['magic:rods:rulership'], 'rulership')
        self.assertEqual(row['action'], 'standard')
        payload = row['payload']
        self.assertEqual((payload['radiusFt'], payload['hitDiceMax']), (120, 300))
        self.assertEqual(payload['will'], dict(dc=16, mode='negates', intScoreMin=12))
        self.assertEqual(payload['durationPool'],
                         dict(totalMinutes=500, nonContinuous=True,
                              crumblesWhenExhausted=True))

    def test_security_gates_on_the_week_window(self):
        row = row_for(ITEMS['magic:rods:security'], 'enter-paradise')
        self.assertEqual((row['action'], row['weeklyLimit']), ('standard', 1))
        payload = row['payload']
        self.assertEqual(payload['capacity'],
                         dict(otherCreaturesMax=199, daysPool=200,
                              dividedByCreatures=True, fractionsRoundedDown=True))
        self.assertEqual(payload['unwilling']['will'], dict(dc=17, mode='negates'))
        state, key = worn('magic:rods:security', slot='hands')
        state, _, _ = speak_command_word(CORE, state, encounter(), 'hero', key,
                                         attempt_id='paradise-1', power_id='enter-paradise',
                                         caller_provokes=False, weekly_limit=1)
        with self.assertRaisesRegex(ValueError, 'no-weekly-uses-remaining'):
            speak_command_word(CORE, state, encounter(), 'hero', key,
                               attempt_id='paradise-2', power_id='enter-paradise',
                               caller_provokes=False, weekly_limit=1)

    def test_viper_keeps_the_caller_confirmed_activation(self):
        row = row_for(ITEMS['magic:rods:viper'], 'serpent-head')
        self.assertIsNone(row['action'])
        self.assertEqual(row['dailyLimit'], 1)
        poison = row['payload']['strikes']['poison']
        self.assertEqual((poison['immediate']['dice'], poison['oneMinuteLater']['dice'],
                          poison['immediate']['fort']),
                         ('1d10', '1d10', dict(dc=14, mode='negates')))
        self.assertTrue(row['payload']['evilPossessorOnly'])
        state, key = worn('magic:rods:viper', slot='hands')
        plan = command_word_plan(CORE, state, 'hero', key, power_id='serpent-head',
                                 caller_action='standard', caller_provokes=False,
                                 daily_limit=1, day_id=1)
        self.assertEqual(plan['blockerIds'], [])

    def test_withering_touches_as_a_move_action(self):
        row = row_for(ITEMS['magic:rods:withering'], 'withering-touch')
        self.assertEqual(row['action'], 'move')
        self.assertEqual(row['payload']['abilityDamage'],
                         dict(strength=dict(dice='1d4'), constitution=dict(dice='1d4')))
        self.assertEqual(row['payload']['fort'], dict(dc=17, mode='negates'))
        mace, = ITEMS['magic:rods:withering']['itemGrants']
        self.assertTrue(mace['modifier']['dealsNoHitPointDamage'])


if __name__ == '__main__':
    unittest.main()
