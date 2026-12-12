"""The attack trades: the declared trade machines, the attack-flow plans,
and the Weapon Finesse ability swap.

The 2026-12-06 trades slice splits twelve feats between the new
tools/attack_trades.py machines (power attack, combat expertise, the cleave
pair, whirlwind attack, spring attack, mobility, weapon finesse) and the
existing two-weapon and shield-bash machinery the feats already ride
(two_weapon_routine's penalty table and off-hand steps, derived_stats'
shield-bash suppression). The sheet integration swaps Dexterity for
Strength on finesse weapons end to end. Canon: FEATS.txt, COMBAT
MODIFIERS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, equip_item, new_inventory
from tools.level_history import replay_level_history
from tools.attack_trades import (cleave_plan, combat_expertise_trade, finesse_applies,
                                 mobility_context, power_attack_trade, spring_attack_plan,
                                 whirlwind_plan)

CORE = load_core()
FEATS = CORE['feats']['byId']
TRADES = ('power-attack', 'combat-expertise', 'cleave', 'great-cleave', 'whirlwind-attack',
          'spring-attack', 'mobility', 'weapon-finesse', 'two-weapon-fighting',
          'improved-two-weapon-fighting', 'greater-two-weapon-fighting',
          'improved-shield-bash')


class TradeStampsTest(unittest.TestCase):
    """The eight stamps carry each feat's verbatim benefit."""

    def test_the_stamps(self):
        self.assertEqual(FEATS['power-attack']['powerAttackGrant'],
                         {'maximumTradeFromBab': True, 'twoHandedDamageMultiplier': 2,
                          'lightWeaponDamageBonus': 0, 'unarmedAndNaturalGetBonus': True,
                          'lastsUntilNextTurn': True})
        self.assertEqual(FEATS['combat-expertise']['combatExpertiseGrant'],
                         {'maximumTrade': 5, 'maximumTradeFromBab': True,
                          'acBonusType': 'dodge', 'lastsUntilNextAction': True})
        self.assertEqual(FEATS['cleave']['cleaveGrant']['usesPerRound'], 1)
        self.assertIsNone(FEATS['great-cleave']['cleaveGrant']['usesPerRound'])
        self.assertTrue(FEATS['cleave']['cleaveGrant']['sameWeaponSameBonus'])
        self.assertEqual(FEATS['whirlwind-attack']['whirlwindGrant']['action'], 'full-round')
        self.assertTrue(FEATS['whirlwind-attack']['whirlwindGrant']['forfeitsBonusAttacks'])
        self.assertEqual(FEATS['spring-attack']['springAttackGrant']['minimumFiveFeetEachSide'],
                         True)
        self.assertTrue(FEATS['spring-attack']['springAttackGrant']['heavyArmorBlocks'])
        self.assertEqual(FEATS['mobility']['mobilityGrant']['dodgeAcVsMovementAoOs'], 4)
        self.assertTrue(FEATS['mobility']['mobilityGrant']['stacksWithOtherDodgeBonuses'])
        self.assertEqual(FEATS['weapon-finesse']['weaponFinesseGrant']['abilityId'], 'dex')
        self.assertEqual(FEATS['weapon-finesse']['weaponFinesseGrant']['namedWeaponIds'],
                         ['weapon:rapier', 'weapon:whip', 'weapon:chain-spiked'])
        self.assertTrue(FEATS['weapon-finesse']['weaponFinesseGrant']['shieldAcpStillApplies'])

    def test_the_prose(self):
        self.assertIn('If you attack with a two-handed weapon, or with a one-handed '
                      'weapon wielded in two hands, instead add twice the number '
                      'subtracted', FEATS['power-attack']['text'])
        self.assertIn('You can\'t add the bonus from Power Attack to the damage dealt '
                      'with a light weapon', FEATS['power-attack']['text'])
        self.assertIn('you can take a penalty of as much as –5 on your attack roll',
                      FEATS['combat-expertise']['text'])
        self.assertIn('You cannot take a 5-foot step before making this extra attack.',
                      FEATS['cleave']['text'])
        self.assertIn('there is no limit to the number of times you can use it per round.',
                      FEATS['great-cleave']['text'])
        self.assertIn('you also forfeit any bonus or extra attacks granted by other '
                      'feats, spells, or abilities.', FEATS['whirlwind-attack']['text'])
        self.assertIn('You can\'t use this feat if you are wearing heavy armor.',
                      FEATS['spring-attack']['text'])
        self.assertIn('You get a +4 dodge bonus to Armor Class against attacks of '
                      'opportunity caused when you move out of or within a threatened '
                      'area.', FEATS['mobility']['text'])
        self.assertIn('you may use your Dexterity modifier instead of your Strength '
                      'modifier on attack rolls', FEATS['weapon-finesse']['text'])
        self.assertIn('its armor check penalty applies to your attack rolls.',
                      FEATS['weapon-finesse']['text'])
        self.assertIn('Natural weapons are always considere',
                      FEATS['weapon-finesse']['text'])

    def test_the_twelve_feats_flip_onto_the_trades_and_existing_machines(self):
        self.assertEqual(sorted(key for key in FEATS if 'attack_trades' in
                                (FEATS[key].get('machine') or '')),
                         sorted(('power-attack', 'combat-expertise', 'cleave',
                                 'great-cleave', 'whirlwind-attack', 'spring-attack',
                                 'mobility', 'weapon-finesse')))
        self.assertIn('equipment_slots.py two_weapon_routine',
                      FEATS['two-weapon-fighting']['machine'])
        self.assertIn('-5', FEATS['improved-two-weapon-fighting']['machine'])
        self.assertIn('-10', FEATS['greater-two-weapon-fighting']['machine'])
        self.assertIn('shield-bash suppression', FEATS['improved-shield-bash']['machine'])
        for key in TRADES:
            self.assertEqual(FEATS[key]['automation'], 'partial', key)


class PowerAttackTest(unittest.TestCase):
    """The BAB-capped melee damage trade with the grip multipliers."""

    def test_the_grip_multipliers(self):
        self.assertEqual(power_attack_trade(CORE, bab=8, amount=5)['meleeDamageBonus'], 5)
        two_handed = power_attack_trade(CORE, bab=8, amount=5, grip='two-handed')
        self.assertEqual(two_handed['meleeDamageBonus'], 10)
        self.assertEqual(two_handed['twoHandedMultiplier'], 2)
        light = power_attack_trade(CORE, bab=8, amount=3, grip='light')
        self.assertEqual(light['meleeDamageBonus'], 0)
        self.assertEqual(light['attackPenalty'], -3)
        natural = power_attack_trade(CORE, bab=8, amount=3, grip='light',
                                     natural_or_unarmed=True)
        self.assertEqual(natural['meleeDamageBonus'], 3)

    def test_the_bab_cap_and_the_duration(self):
        for kwargs in (dict(bab=4, amount=5), dict(bab=8, amount=-1)):
            with self.assertRaisesRegex(ValueError, 'may not exceed'):
                power_attack_trade(CORE, **kwargs)
        result = power_attack_trade(CORE, bab=8, amount=2)
        self.assertEqual(result['notes'], ['The penalty and bonus last until your '
                                           'next turn'])
        light = power_attack_trade(CORE, bab=8, amount=2, grip='light')
        self.assertTrue(any('gains no damage bonus' in note for note in light['notes']))
        with self.assertRaisesRegex(ValueError, 'Unknown weapon grip'):
            power_attack_trade(CORE, bab=8, amount=2, grip='ranged')


class CombatExpertiseTest(unittest.TestCase):
    """The −5 (and BAB-capped) trade into a dodge AC bonus."""

    def test_the_caps(self):
        result = combat_expertise_trade(CORE, bab=8, amount=5)
        self.assertEqual((result['attackPenalty'], result['dodgeAcBonus']), (-5, 5))
        low_bab = combat_expertise_trade(CORE, bab=3, amount=3)
        self.assertEqual(low_bab['dodgeAcBonus'], 3)
        for bab, amount in ((3, 4), (8, 6), (8, -1)):
            with self.assertRaisesRegex(ValueError, 'may not exceed'):
                combat_expertise_trade(CORE, bab=bab, amount=amount)


class CleaveTest(unittest.TestCase):
    """The once-per-round economy and Great Cleave's no-limit flip."""

    def test_the_uses(self):
        fresh = cleave_plan(CORE, ('cleave',))
        self.assertEqual(fresh['usesRemaining'], 1)
        self.assertFalse(fresh['unlimited'])
        spent = cleave_plan(CORE, ('cleave',), used_this_round=1)
        self.assertEqual(spent['usesRemaining'], 0)
        self.assertTrue(spent['sameWeaponSameBonus'])
        self.assertTrue(spent['noFiveFootStepBefore'])
        great = cleave_plan(CORE, ('great-cleave',), used_this_round=3)
        self.assertIsNone(great['usesRemaining'])
        self.assertTrue(great['unlimited'])

    def test_the_gates(self):
        with self.assertRaisesRegex(ValueError, 'requires the cleave'):
            cleave_plan(CORE, ())
        with self.assertRaisesRegex(ValueError, 'non-negative'):
            cleave_plan(CORE, ('cleave',), used_this_round=-1)


class FlowPlansTest(unittest.TestCase):
    """Whirlwind's full-round sweep, Spring Attack's legs, Mobility's context."""

    def test_the_whirlwind_plan(self):
        result = whirlwind_plan(CORE, opponents_in_reach=3, feat_ids=('whirlwind-attack',))
        self.assertEqual(result['attacksMade'], 3)
        self.assertTrue(result['oneAttackPerOpponent'])
        self.assertTrue(result['atFullBaseAttackBonus'])
        self.assertTrue(result['forfeitsBonusAttacks'])
        with self.assertRaisesRegex(ValueError, 'requires the whirlwind-attack feat'):
            whirlwind_plan(CORE, opponents_in_reach=2, feat_ids=())
        with self.assertRaisesRegex(ValueError, 'non-negative'):
            whirlwind_plan(CORE, opponents_in_reach=-1, feat_ids=('whirlwind-attack',))

    def test_the_spring_attack_legs(self):
        result = spring_attack_plan(CORE, ('spring-attack',), speed_ft=30,
                                    moved_before_ft=10, moved_after_ft=15)
        self.assertEqual(result['totalMovedFt'], 25)
        self.assertEqual(result['speedLimitFt'], 30)
        self.assertTrue(result['noAoOFromAttackedDefender'])
        self.assertTrue(any('other creatures' in note for note in result['notes']))
        for kwargs in (dict(moved_before_ft=0, moved_after_ft=10),
                       dict(moved_before_ft=10, moved_after_ft=0),
                       dict(moved_before_ft=15, moved_after_ft=20)):
            with self.assertRaises(ValueError):
                spring_attack_plan(CORE, ('spring-attack',), speed_ft=30, **kwargs)
        with self.assertRaisesRegex(ValueError, 'heavy armor'):
            spring_attack_plan(CORE, ('spring-attack',), speed_ft=30, moved_before_ft=10,
                               moved_after_ft=10, armor_category='heavy')
        with self.assertRaisesRegex(ValueError, 'requires the spring-attack feat'):
            spring_attack_plan(CORE, (), speed_ft=30, moved_before_ft=10, moved_after_ft=10)

    def test_the_mobility_context(self):
        moving = mobility_context(CORE, ('mobility',))
        self.assertEqual(moving['dodgeAcBonus'], 4)
        self.assertTrue(moving['applies'])
        self.assertTrue(moving['stacks'])
        denied = mobility_context(CORE, ('mobility',), denied_dexterity=True)
        self.assertEqual(denied['dodgeAcBonus'], 0)
        self.assertFalse(denied['applies'])
        still = mobility_context(CORE, ('mobility',), against_movement_aoo=False)
        self.assertEqual(still['dodgeAcBonus'], 0)
        self.assertTrue(any('movement' in reason for reason in (still['reason'],)))
        with self.assertRaisesRegex(ValueError, 'requires the mobility feat'):
            mobility_context(CORE, ())


class WeaponFinesseTest(unittest.TestCase):
    """The Dexterity swap end to end: light weapons and the named three,
    made for the wielder's size, never ranged."""

    def test_the_applies_matrix(self):
        dagger = CORE['inventory']['itemsById']['weapon:dagger']
        rapier = CORE['inventory']['itemsById']['weapon:rapier']
        whip = CORE['inventory']['itemsById']['weapon:whip']
        chain = CORE['inventory']['itemsById']['weapon:chain-spiked']
        longsword = CORE['inventory']['itemsById']['weapon:longsword']
        self.assertTrue(finesse_applies(CORE, dagger, 'medium', 'medium'))
        self.assertTrue(finesse_applies(CORE, rapier, 'medium', 'medium'))
        self.assertTrue(finesse_applies(CORE, whip, 'medium', 'medium'))
        self.assertTrue(finesse_applies(CORE, chain, 'medium', 'medium'))
        self.assertFalse(finesse_applies(CORE, longsword, 'medium', 'medium'))
        self.assertFalse(finesse_applies(CORE, dagger, 'small', 'medium'))
        self.assertFalse(finesse_applies(CORE, dagger, 'medium', 'medium', ranged=True))

    def test_the_sheet_swap(self):
        history = replay_level_history(CORE, ['fighter'])
        scores = dict(str=12, dex=18, con=14, int=10, wis=10, cha=10)
        state, key = add_item(CORE, new_inventory(), 'weapon:rapier',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        state = equip_item(CORE, state, 'hero', key, hand='primary', held=True)
        plain = derive_sheet(CORE, history, 'human', scores, inventory_state=state,
                             actor_id='hero')
        finessed = derive_sheet(CORE, history, 'human', scores, feat_ids=['weapon-finesse'],
                                inventory_state=state, actor_id='hero')
        plain_line = [w for w in plain['attacks'] if w.get('itemId') == 'weapon:rapier'][0]
        fine_line = [w for w in finessed['attacks'] if w.get('itemId') == 'weapon:rapier'][0]
        self.assertEqual(plain_line['breakdown']['ability'], 1)
        self.assertEqual(fine_line['breakdown']['ability'], 4)
        self.assertEqual(fine_line['attackBonus'], plain_line['attackBonus'] + 3)
        # A longsword never finesses.
        sword_state, sword = add_item(CORE, new_inventory(), 'weapon:longsword',
                                      dict(kind='carrier', actorId='hero'), owner_id='hero')
        sword_state = equip_item(CORE, sword_state, 'hero', sword, hand='primary', held=True)
        sheet = derive_sheet(CORE, history, 'human', scores, feat_ids=['weapon-finesse'],
                             inventory_state=sword_state, actor_id='hero')
        line = [w for w in sheet['attacks'] if w.get('itemId') == 'weapon:longsword'][0]
        self.assertEqual(line['breakdown']['ability'], 1)

    def test_a_light_off_hand_dagger_finesses(self):
        history = replay_level_history(CORE, ['fighter'])
        scores = dict(str=12, dex=18, con=14, int=10, wis=10, cha=10)
        state, rapier = add_item(CORE, new_inventory(), 'weapon:rapier',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        state = equip_item(CORE, state, 'hero', rapier, hand='primary', held=True)
        state, dagger = add_item(CORE, state, 'weapon:dagger',
                                 dict(kind='carrier', actorId='hero'), owner_id='hero')
        state = equip_item(CORE, state, 'hero', dagger, hand='offhand', held=True)
        sheet = derive_sheet(CORE, history, 'human', scores, feat_ids=['weapon-finesse'],
                             inventory_state=state, actor_id='hero')
        abilities = {w['itemId']: w['breakdown']['ability'] for w in sheet['attacks']}
        self.assertEqual(abilities['weapon:rapier'], 4)
        self.assertEqual(abilities['weapon:dagger'], 4)


if __name__ == '__main__':
    unittest.main()
