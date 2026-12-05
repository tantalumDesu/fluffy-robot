import json
import unittest
from pathlib import Path

from tools.audit_core import audit
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
CLASSES = {c['id']: c for c in CORE['progression']['classes']}


def _ability(class_id, ability_id):
    return next(a for a in CLASSES[class_id]['abilities'] if a['id'] == ability_id)


def _rows(class_id, ability_id):
    return _ability(class_id, ability_id).get('effects') or ()


class PrestigeClassAbilitiesTest(unittest.TestCase):
    def test_audit_stays_clean(self):
        self.assertFalse(any(audit(CORE)['errors'].values()))

    def test_dwarven_defender_ac_bonus_is_a_dodge_ladder_from_1st(self):
        ability = _ability('dwarven-defender', 'ac-bonus')
        self.assertEqual(ability['gainedLevel'], 1)
        rows = _rows('dwarven-defender', 'ac-bonus')
        self.assertTrue(rows)
        self.assertTrue(all(e['bonusType'] == 'dodge' for e in rows))
        ladder = {int(e['condition'].split()[-1]): e['amount'] for e in rows
                  if isinstance(e.get('condition'), str) and e['condition'].startswith('class level ')}
        self.assertEqual(ladder[1], 1)
        self.assertEqual(ladder[10], 4)

    def test_dwarven_defender_defensive_stance_rows_are_conditioned(self):
        rows = _rows('dwarven-defender', 'defensive-stance')
        stance = [e for e in rows if e['condition'] == 'defensive stance']
        self.assertEqual({e['stat'] for e in stance},
                         {'Saving Throws', 'Armor Class', 'Strength', 'Constitution', 'Hit Points'})
        resistance = next(e for e in stance if e['stat'] == 'Saving Throws')
        self.assertEqual(resistance['bonusType'], 'resistance')
        ac = next(e for e in stance if e['stat'] == 'Armor Class')
        self.assertEqual(ac['bonusType'], 'dodge')
        winded = [e for e in rows if e['stat'] == 'Strength' and e['direction'] == 'penalty']
        self.assertEqual(winded[0]['condition'], 'after the defensive stance ends')
        entries = _ability('dwarven-defender', 'defensive-stance')['entries']
        self.assertEqual(entries['durationRounds'], '3 + the newly improved Constitution modifier')
        self.assertEqual(entries['perDayByClassLevel'],
                         {'1': 1, '3': 2, '5': 3, '7': 4, '9': 5})
        self.assertTrue(entries['noMovement'])
        self.assertEqual(entries['source']['file'], 'Prestige Class DWARVEN DEFENDER.txt')

    def test_dwarven_defender_improved_uncanny_dodge_denies_flanking(self):
        rows = _rows('dwarven-defender', 'improved-uncanny-dodge')
        flanked = [e for e in rows if e['display'] == 'cannot be flanked']
        self.assertEqual(len(flanked), 1)
        self.assertEqual(flanked[0]['level'], 6)
        sneak = [e for e in rows if e['direction'] == 'forbid']
        self.assertEqual(sneak[0]['condition'], 'except by a rogue with at least four more rogue levels')

    def test_assassin_and_shadowdancer_improved_uncanny_dodge_denies_flanking(self):
        for class_id, onset in (('assassin', 5), ('shadowdancer', 5)):
            rows = _rows(class_id, 'improved-uncanny-dodge')
            flanked = [e for e in rows if e['display'] == 'cannot be flanked']
            self.assertEqual(len(flanked), 1, class_id)
            self.assertEqual(flanked[0]['level'], onset, class_id)
            sneak = [e for e in rows if e['direction'] == 'forbid']
            self.assertEqual(len(sneak), 1, class_id)
            self.assertIn('four more rogue levels', sneak[0]['condition'], class_id)

    def test_assassin_poison_save_bonus_targets_fortitude(self):
        rows = _rows('assassin', 'save-bonus-against-poison')
        ladder = {int(e['display'].lstrip('+')): e for e in rows}
        self.assertEqual(sorted(ladder), [1, 2, 3, 4, 5])
        for amount, row in ladder.items():
            self.assertEqual(row['target'], {'type': 'save', 'save': 'fort'}, amount)
            self.assertEqual(row['condition'], 'against poison', amount)
            self.assertEqual(row['amount'], amount, amount)

    def test_assassin_death_attack_keeps_one_save_dc_row(self):
        displays = [e['display'] for e in _rows('assassin', 'death-attack')]
        self.assertEqual(displays,
                         ["DC 10 + the assassin's class level + the assassin's Int modifier"])

    def test_poison_use_is_typed_for_assassin_and_blackguard(self):
        for class_id in ('assassin', 'blackguard'):
            rows = _rows(class_id, 'poison-use')
            self.assertEqual(len(rows), 1, class_id)
            self.assertEqual(rows[0]['stat'], 'Poison Use', class_id)
            self.assertIn('poisoning', rows[0]['display'], class_id)

    def test_blackguard_aura_of_despair_is_scoped(self):
        row = next(e for e in _rows('blackguard', 'aura-of-despair'))
        self.assertEqual(row['amount'], -2)
        self.assertEqual(row['condition'], 'enemies within 10 feet of him')

    def test_blackguard_command_undead_uses_the_clerical_offset(self):
        rows = _rows('blackguard', 'command-undead')
        self.assertEqual([(e['stat'], e['display'], e['level'], e['target']) for e in rows],
                         [('Turn Undead', 'commands undead as a cleric of two levels lower', 3,
                           {'type': 'turning'})])

    def test_blackguard_aura_of_evil_power_formula(self):
        rows = _rows('blackguard', 'aura-of-evil')
        self.assertEqual(rows[0]['display'], 'power of the aura equals class level + cleric level')
        self.assertEqual(rows[0]['direction'], 'formula')

    def test_blackguard_smite_good_keeps_its_charisma_attack_row(self):
        rows = _rows('blackguard', 'smite-good')
        attack = [e for e in rows if e['stat'] == 'Attack Rolls']
        self.assertEqual(len(attack), 1)
        self.assertEqual(attack[0]['display'], 'add Charisma bonus')
        self.assertEqual(attack[0]['level'], 2)

    def test_duelist_canny_defense_and_precise_strike_ladder(self):
        canny = _rows('duelist', 'canny-defense')
        self.assertEqual([(e['stat'], e['direction'], e['level']) for e in canny],
                         [('Armor Class', 'formula', 1)])
        self.assertIn('Intelligence bonus', canny[0]['display'])
        precise = _rows('duelist', 'precise-strike')
        dice = [e for e in precise if e['stat'] == 'Damage Rolls']
        self.assertEqual([(e['display'], e['dice'], e.get('condition')) for e in dice],
                         [('1d6', {'count': 1, 'sides': 6}, None),
                          ('+2d6', {'count': 2, 'sides': 6}, 'class level 10')])
        immunity = next(e for e in precise if e['stat'] == 'Immunity')
        self.assertEqual(immunity['target'], {'type': 'immunity', 'to': 'critical hits'})
        self.assertIn('precise strike', immunity['display'])

    def test_hierophant_mastery_of_energy_splits_checks_and_damage(self):
        rows = _rows('hierophant', 'mastery-of-energy')
        self.assertEqual([(e['stat'], e['display']) for e in rows],
                         [('Damage Rolls', '+4'), ('Turn Undead', '+4')])
        self.assertIn('turning damage rolls', next(
            e for e in rows if e['stat'] == 'Damage Rolls')['detail'])
        check = next(e for e in rows if e['stat'] == 'Turn Undead')
        self.assertEqual((check['direction'], check['target']),
                         ('bonus', {'type': 'check', 'check': 'turning'}))

    def test_spell_like_abilities_are_twice_per_day(self):
        for class_id in ('archmage', 'hierophant'):
            rows = _rows(class_id, 'spell-like-ability')
            self.assertEqual([(e['display'], e['amount']) for e in rows],
                             [('2/day', 2)], class_id)

    def test_arcane_archer_enhance_arrow_ladder_and_imbue_arrow(self):
        rows = _rows('arcane-archer', 'enhance-arrow')
        ladder = {int(e['condition'].split()[-1]): e['amount'] for e in rows
                  if isinstance(e.get('condition'), str) and e['condition'].startswith('class level ')}
        self.assertEqual(ladder, {1: 1, 3: 2, 5: 3, 7: 4, 9: 5})
        self.assertTrue(all(e['bonusType'] == 'enhancement' for e in rows))
        imbue = _rows('arcane-archer', 'imbue-arrow')
        self.assertEqual(imbue[0]['stat'], 'Imbue Arrow')
        self.assertEqual(imbue[0]['level'], 2)

    def test_dragon_disciple_breath_reaches_6d8_and_wings_are_typed(self):
        rows = _rows('dragon-disciple', 'breath-weapon')
        ladder = {int(e['condition'].split()[-1]): e['display'] for e in rows
                  if isinstance(e.get('condition'), str) and e['condition'].startswith('class level ')
                  and e['stat'] == 'Breath Weapon'}
        self.assertEqual(ladder, {3: '+2d8', 7: '+4d8', 10: '+6d8'})
        wings = _rows('dragon-disciple', 'wings')
        self.assertEqual(wings[0]['stat'], 'Speed')
        self.assertIn('average maneuverability', wings[0]['display'])
        self.assertEqual(wings[0]['level'], 9)


class EpicClassAbilitiesTest(unittest.TestCase):
    def test_audit_stays_clean(self):
        self.assertFalse(any(audit(CORE)['errors'].values()))

    def test_epic_monk_fast_movement_is_enhancement(self):
        rows = _rows('epic-monk', 'fast-movement')
        self.assertTrue(all(e['bonusType'] == 'enhancement' for e in rows))
        speeds = {e['display']: e['amount'] for e in rows}
        self.assertEqual(speeds, {'+10 ft': 10, '+5 ft': 5})

    def test_epic_ladders_reach_level_30(self):
        for class_id, ability_id, last_level, last_value in (
                ('epic-barbarian', 'barbarian-rage', 28, '8/day'),
                ('epic-barbarian', 'trap-sense', 30, '+10'),
                ('epic-druid', 'wild-shape', 30, '9/day'),
                ('epic-rogue', 'sneak-attack', 29, '+15d6'),
                ('epic-rogue', 'trap-sense', 30, '+10')):
            ladder = {int(e['condition'].split()[-1]): e['display']
                      for e in _rows(class_id, ability_id)
                      if isinstance(e.get('condition'), str)
                      and e['condition'].startswith('class level ')}
            self.assertEqual(ladder[last_level], last_value, (class_id, ability_id))

    def test_epic_bard_inspire_courage_ladder(self):
        ladder = {int(e['condition'].split()[-1]): e['display']
                  for e in _rows('epic-bard', 'inspire-courage')
                  if isinstance(e.get('condition'), str)
                  and e['condition'].startswith('class level ')}
        self.assertEqual(ladder, {26: '+5'})

    def test_epic_bonus_feat_grants_carry_their_cadence(self):
        cadence = {'epic-barbarian': (24, 'every four levels higher than 20th'),
                   'epic-fighter': (22, 'every two levels after 20th'),
                   'epic-monk': (25, 'every five levels higher than 20th')}
        for class_id, (onset, phrase) in cadence.items():
            rows = _rows(class_id, 'bonus-feats')
            self.assertTrue(any(e['level'] == onset for e in rows), class_id)
            self.assertIn(phrase, next(a for a in CLASSES[class_id]['abilities']
                                       if a['id'] == 'bonus-feats')['description'], class_id)

    def test_epic_paladin_turn_undead_wording_is_retained(self):
        # The epic source states two levels lower where the base class states
        # three; the epic wording is canon as transcribed.
        description = next(a for a in CLASSES['epic-paladin']['abilities']
                           if a['id'] == 'turn-undead')['description']
        self.assertIn('cleric of two levels lower', description)

    def test_epic_spell_progression_caps_are_recorded(self):
        for class_id in ('epic-bard', 'epic-cleric', 'epic-druid', 'epic-sorcerer', 'epic-wizard'):
            rows = _rows(class_id, 'spells')
            self.assertEqual(rows[0]['display'], 'caps at level 20', class_id)


if __name__ == '__main__':
    unittest.main()
