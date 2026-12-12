"""The four elemental-command rings' activation machine — vs POTIONS RINGS
AND RODS.txt.

Each ring masquerades as its lesser cousin until fully activated by a
special condition (caller-adjudicated; the air ring's verbatim per-wearer
reactivation rule applies to all four). The common properties and the
fire ring's activation-gated energy-resistance grant are profile payload
(elementals are world state); the per-element powers are typed spell
equivalences cast at CL 15th through the shared apply_spell path, on
unlimited/daily/rolling-week cadences, with the air ring's resist energy
pinned to electricity. The charm trade-off: foregoing the 5-ft protection
for one charm monster attempt (Will DC 17); a failed save loses the
absolute protection permanently. Canon: POTIONS RINGS AND RODS.txt
(the elemental command entry).
"""
import unittest

from tools.core_cache import load_core
from tools.elemental_command import activate_ring, attempt_charm, cast_power
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, equip_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
CATALOG = CORE['effects']['spellEffectsBySpellId']


def encounter(start=0):
    enc, _ = start_next_turn(new_encounter(['hero'], start_seconds=start))
    return enc


def ring(element='earth', worn=True, slot='ring-right', activated=True):
    ledger = new_inventory()
    ledger, key = add_item(CORE, ledger, 'magic:rings:elemental-command-' + element,
                           dict(kind='carrier', actorId='hero'), owner_id='hero')
    if activated:
        ledger, _ = activate_ring(CORE, ledger, 'hero', key, attempt_id=f'a-{element}',
                                  condition_confirmed=True)
    if worn:
        ledger = equip_item(CORE, ledger, 'hero', key, slotId=slot)
    return ledger, key


class ElementalProfileTest(unittest.TestCase):
    """The four rings stamp with verbatim guards and typed powers."""

    def test_the_four_rings_type_with_their_powers(self):
        expected = {
            'air': dict(fixed={'resist-energy': 'electricity'},
                        unlimited={'feather-fall', 'resist-energy', 'wind-wall'},
                        daily={'gust-of-wind': 2, 'air-walk': 1},
                        weekly={'chain-lightning': 1}),
            'earth': dict(fixed={},
                          unlimited={'meld-into-stone', 'soften-earth-and-stone'},
                          daily={'stone-shape': 2, 'wall-of-stone': 1},
                          weekly={'stoneskin': 1, 'passwall': 2}),
            'fire': dict(fixed={},
                         unlimited={'burning-hands'},
                         daily={'flaming-sphere': 2, 'pyrotechnics': 2,
                                'wall-of-fire': 1},
                         weekly={'flame-strike': 2}),
            'water': dict(fixed={},
                          unlimited={'water-walk', 'create-water', 'water-breathing'},
                          daily={'wall-of-ice': 1},
                          weekly={'ice-storm': 2, 'control-water': 2}),
        }
        for element, spec in expected.items():
            profile = ITEMS['magic:rings:elemental-command-' + element][
                'elementalCommandProfile']
            self.assertEqual((profile['element'], profile['casterLevel']),
                             (element, 15), element)
            self.assertEqual(len(profile['variantPowersById']), 6 if element != 'fire'
                             else 5, element)
            unlimited, daily, weekly, fixed = set(), {}, {}, {}
            for power_id, row in profile['variantPowersById'].items():
                self.assertIn(row['spellId'], CATALOG, (element, power_id))
                cadence = row['cadence']
                if cadence['kind'] == 'unlimited':
                    unlimited.add(power_id)
                elif cadence['kind'] == 'per-day':
                    daily[power_id] = cadence['amount']
                else:
                    weekly[power_id] = cadence['amount']
                if row.get('fixedEnergyType'):
                    fixed[power_id] = row['fixedEnergyType']
            self.assertEqual((unlimited, daily, weekly, fixed),
                             (spec['unlimited'], spec['daily'], spec['weekly'],
                              spec['fixed']), element)

    def test_the_common_properties_and_save_penalties_stamp(self):
        penalties = {'air': 'earth-based effects', 'earth': 'air- or electricity-based '
                     'effects', 'fire': 'water- or cold-based effects',
                     'water': 'fire-based effects'}
        masquerades = {'air': 'ring of feather falling',
                       'earth': 'ring of meld into stone',
                       'fire': 'major ring of energy resistance (fire)',
                       'water': 'ring of water walking'}
        for element, against in penalties.items():
            profile = ITEMS['magic:rings:elemental-command-' + element][
                'elementalCommandProfile']
            self.assertEqual(profile['savePenalty'],
                             dict(amount=-2, against=against), element)
            self.assertEqual(profile['masqueradeAs'], masquerades[element], element)
            common = profile['common']
            self.assertEqual(common['protection']['elementalsOfAttunedPlane'],
                             'cannot attack the wearer or approach within 5 feet',
                             element)
            attackers = common['planarAttackers']
            self.assertEqual((attackers['attackRollPenalty'],
                              attackers['wearerSaveBonus']['amount'],
                              attackers['wearerAttackBonus']['amount'],
                              attackers['weaponsBypassDamageReduction']),
                             (-1, 2, 4, True), element)
            charm = profile['charm']
            self.assertEqual((charm['spellId'], charm['will']),
                             ('charm-monster', dict(dc=17, mode='negates')), element)
            self.assertTrue(profile['reactivationPerNewWearer'], element)

    def test_the_fire_ring_carries_the_activation_gated_grant(self):
        grants = ITEMS['magic:rings:elemental-command-fire']['itemGrants']
        grant, = grants
        self.assertTrue(grant['activationGated'])
        self.assertEqual(grant['modifier'],
                         dict(operation='energy-resistance', amount=20,
                              energyTypes=['fire'], energyTypeChosenByCreator=False,
                              equivalence='as a major ring of energy resistance (fire) '
                                          '— applies while the ring is fully activated',
                              id='magic:rings:elemental-command-fire:resistance'))


class ActivationTest(unittest.TestCase):
    """The masquerade gates everything until the condition is confirmed."""

    def test_the_masquerade_gates_the_powers(self):
        ledger, key = ring('earth', worn=False, activated=False)
        with self.assertRaisesRegex(ValueError, 'not fully activated'):
            cast_power(CORE, ledger, encounter(), 'hero', key, attempt_id='c0',
                       power_id='stoneskin', day_id=1, now_seconds=0)

    def test_activation_needs_the_confirmed_condition(self):
        ledger, key = ring('earth', worn=False, activated=False)
        with self.assertRaisesRegex(ValueError, 'Confirm the special activation'):
            activate_ring(CORE, ledger, 'hero', key, attempt_id='a0',
                          condition_confirmed=False)
        ledger, receipt = activate_ring(CORE, ledger, 'hero', key, attempt_id='a1',
                                        condition_confirmed=True)
        self.assertEqual((receipt['status'], receipt['element'],
                          receipt['masqueradeEnded']),
                         ('fully-activated', 'earth', 'ring of meld into stone'))
        with self.assertRaisesRegex(ValueError, 'already fully activated'):
            activate_ring(CORE, ledger, 'hero', key, attempt_id='a2',
                          condition_confirmed=True)

    def test_a_new_wearer_needs_reactivation(self):
        from tools.game_time import new_encounter as new_enc
        ledger, key = ring('air', worn=False)
        from tools.game_time import end_turn
        enc, _ = start_next_turn(new_enc(['hero', 'sidekick']))
        enc, _ = end_turn(enc)
        enc, _ = start_next_turn(enc)
        with self.assertRaisesRegex(ValueError, 'reactivated each time a new wearer'):
            cast_power(CORE, ledger, enc, 'sidekick', key, attempt_id='c0',
                       power_id='feather-fall')


class CastPowerTest(unittest.TestCase):
    """The per-element powers cast typed spells at CL 15th on cadences."""

    def setUp(self):
        self.ledger, self.key = ring('earth')

    def cast(self, power_id, *, attempt_id, start=0, **kwargs):
        params = dict(confirmed_action='standard', caller_provokes=False)
        params.update(kwargs)
        return cast_power(CORE, self.ledger, encounter(start), 'hero', self.key,
                          attempt_id=attempt_id, power_id=power_id, **params)

    def test_the_powers_need_the_ring_worn(self):
        ledger, key = ring('earth', worn=False)
        with self.assertRaisesRegex(ValueError, 'Wear the ring'):
            cast_power(CORE, ledger, encounter(), 'hero', key, attempt_id='c0',
                       power_id='meld-into-stone')

    def test_unlimited_powers_cast_freely(self):
        for n in range(3):
            self.ledger, spent, effects, receipt = self.cast('meld-into-stone',
                                                             attempt_id=f'm{n}',
                                                             start=n * 10)
            self.assertEqual(receipt['status'], 'applied', n)
            self.assertEqual((receipt['cadence']['kind'], receipt['casterLevel'],
                              receipt['wearerOnly']), ('unlimited', 15, True))

    def test_daily_and_weekly_budgets_and_their_boundaries(self):
        self.ledger, _, _, r1 = self.cast('stone-shape', attempt_id='d1', start=0,
                                          day_id=1)
        self.ledger, _, _, r2 = self.cast('stone-shape', attempt_id='d2', start=10,
                                          day_id=1)
        self.assertEqual((r1['status'], r2['status']),
                         ('instantaneous-caller-side', 'instantaneous-caller-side'))
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            self.cast('stone-shape', attempt_id='d3', start=20, day_id=1)
        self.ledger, _, _, r3 = self.cast('stone-shape', attempt_id='d4', start=30,
                                          day_id=2)
        self.assertEqual(r3['status'], 'instantaneous-caller-side')
        self.ledger, _, effects, r4 = self.cast('stoneskin', attempt_id='w1', start=100,
                                                day_id=1, now_seconds=100)
        self.assertEqual((r4['status'], r4['cadence']),
                         ('applied', dict(kind='per-week', amount=1)))
        self.assertEqual(effects[-1]['expiry']['gameSeconds'], 9100)
        with self.assertRaisesRegex(ValueError, 'no weekly uses remaining'):
            self.cast('stoneskin', attempt_id='w2', start=200, day_id=1,
                      now_seconds=200, active_effects=effects)
        self.ledger, _, effects, r5 = self.cast('stoneskin', attempt_id='w3',
                                                start=605000, day_id=8,
                                                now_seconds=605000,
                                                active_effects=effects)
        self.assertEqual(r5['status'], 'applied')

    def test_a_weekly_power_needs_the_clock(self):
        with self.assertRaisesRegex(ValueError, 'campaign clock position'):
            self.cast('stoneskin', attempt_id='w0', day_id=1)

    def test_a_daily_power_needs_the_day_number(self):
        with self.assertRaisesRegex(ValueError, 'campaign day number'):
            self.cast('stone-shape', attempt_id='d0')

    def test_confirmations_are_required(self):
        with self.assertRaisesRegex(ValueError, 'Confirm the activation action'):
            self.cast('meld-into-stone', attempt_id='a1', confirmed_action=None)
        with self.assertRaisesRegex(ValueError, 'provokes'):
            self.cast('meld-into-stone', attempt_id='a2', caller_provokes=None)

    def test_only_this_rings_powers_are_castable(self):
        with self.assertRaisesRegex(ValueError, 'earth ring\'s powers'):
            self.cast('burning-hands', attempt_id='x1')

    def test_the_air_ring_pins_resist_energy_to_electricity(self):
        ledger, key = ring('air')
        ledger, spent, effects, receipt = cast_power(
            CORE, ledger, encounter(), 'hero', key, attempt_id='r1',
            power_id='resist-energy', confirmed_action='standard', caller_provokes=False)
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(effects[-1]['choices']['energyType'], 'electricity')
        with self.assertRaisesRegex(ValueError, 'fixed to electricity'):
            cast_power(CORE, ledger, encounter(), 'hero', key, attempt_id='r2',
                       power_id='resist-energy', confirmed_action='standard',
                       caller_provokes=False, choices={'energyType': 'fire'})

    def test_the_sheet_consumes_the_typed_air_walk(self):
        from tools.derived_stats import derive_sheet
        from tools.effect_state import active_effects
        from tools.level_history import replay_level_history
        ledger, key = ring('air')
        ledger, _, effects, _ = cast_power(
            CORE, ledger, encounter(), 'hero', key, attempt_id='aw1',
            power_id='air-walk', confirmed_action='standard', caller_provokes=False,
            day_id=1)
        history = replay_level_history(CORE, ['fighter'])
        sheet = derive_sheet(CORE, history, 'human',
                             dict(str=14, dex=14, con=12, int=10, wis=10, cha=10),
                             inventory_state=ledger, actor_id='hero', skill_ranks={},
                             active_effects=active_effects(effects, CATALOG,
                                                           dict(gameSeconds=10)))
        modes = sheet['aerialModesById'].get('air-walk')
        self.assertIsNotNone(modes, 'the air-walk effect feeds the sheet aerial modes')


class CharmTradeoffTest(unittest.TestCase):
    """Foregoing the protection for one charm monster attempt."""

    def setUp(self):
        self.ledger, self.key = ring('earth')

    def test_a_successful_charm_keeps_the_protection(self):
        self.ledger, spent, receipt = attempt_charm(
            CORE, self.ledger, encounter(), 'hero', self.key, attempt_id='ch1',
            target_elemental_id='earth-1', target_save_succeeded=False,
            confirmed_action='standard', caller_provokes=False)
        self.assertEqual((receipt['status'], receipt['spellId'], receipt['save']['dc']),
                         ('charmed', 'charm-monster', 17))
        self.assertIn('intact on success', receipt['absoluteProtection'])
        self.ledger, spent, receipt = attempt_charm(
            CORE, self.ledger, encounter(), 'hero', self.key, attempt_id='ch2',
            target_elemental_id='earth-2', target_save_succeeded=False,
            confirmed_action='standard', caller_provokes=False)
        self.assertEqual(receipt['status'], 'charmed')

    def test_a_failed_charm_loses_the_protection_permanently(self):
        self.ledger, spent, receipt = attempt_charm(
            CORE, self.ledger, encounter(), 'hero', self.key, attempt_id='ch1',
            target_elemental_id='earth-1', target_save_succeeded=True,
            confirmed_action='standard', caller_provokes=False)
        self.assertEqual(receipt['status'], 'protection-lost')
        self.assertEqual(receipt['permanentLoss'],
                         'no further attempt at charming can be made')
        with self.assertRaisesRegex(ValueError, 'no further'):
            attempt_charm(CORE, self.ledger, encounter(), 'hero', self.key,
                          attempt_id='ch2', target_elemental_id='earth-2',
                          target_save_succeeded=False, confirmed_action='standard',
                          caller_provokes=False)

    def test_the_charm_confirmations_are_required(self):
        with self.assertRaisesRegex(ValueError, 'Confirm whether the charm attempt '
                                    'provokes'):
            attempt_charm(CORE, self.ledger, encounter(), 'hero', self.key,
                          attempt_id='c0', target_elemental_id='earth-1',
                          target_save_succeeded=False, confirmed_action='standard',
                          caller_provokes=None)
        with self.assertRaisesRegex(ValueError, 'Confirm the charm attempt'):
            attempt_charm(CORE, self.ledger, encounter(), 'hero', self.key,
                          attempt_id='c1', target_elemental_id='earth-1',
                          target_save_succeeded=False, confirmed_action=None,
                          caller_provokes=False)


if __name__ == '__main__':
    unittest.main()
