import json
import unittest
from pathlib import Path

from tools.audit_core import audit
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
CLASSES = {c['id']: c for c in CORE['progression']['classes'] if c['type'] == 'base'}


def _ability(class_id, ability_id):
    return next(a for a in CLASSES[class_id]['abilities'] if a['id'] == ability_id)


def _displays(class_id, ability_id):
    return [e['display'] for e in _ability(class_id, ability_id).get('effects') or ()]


class ClassAbilityCorrectionsTest(unittest.TestCase):
    def test_audit_stays_clean(self):
        self.assertFalse(any(audit(CORE)['errors'].values()))

    def test_fighter_bonus_feat_ladder_matches_the_prose(self):
        rows = _ability('fighter', 'bonus-feats')['effects']
        ladder = sorted(int(e['condition'].split()[-1]) for e in rows
                        if isinstance(e.get('condition'), str) and e['condition'].startswith('class level '))
        self.assertEqual(ladder, [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20])
        # The generic grant row is superseded by the ladder.
        self.assertNotIn("a bonus feat of the player's choice", _displays('fighter', 'bonus-feats'))

    def test_wizard_bonus_feat_ladder_matches_the_prose(self):
        rows = _ability('wizard', 'bonus-feats')['effects']
        ladder = sorted(int(e['condition'].split()[-1]) for e in rows
                        if isinstance(e.get('condition'), str) and e['condition'].startswith('class level '))
        self.assertEqual(ladder, [5, 10, 15, 20])
        self.assertIn('choose a metamagic feat, an item creation feat, or Spell Mastery',
                      _displays('wizard', 'bonus-feats'))
        self.assertNotIn('gains a bonus feat', _displays('wizard', 'bonus-feats'))

    def test_monk_bonus_feat_rows_carry_their_choice_levels(self):
        rows = _ability('monk', 'bonus-feat')['effects']
        levels = {e['display']: e['level'] for e in rows}
        self.assertEqual(levels['Combat Reflexes'], 2)
        self.assertEqual(levels['Deflect Arrows'], 2)
        self.assertEqual(levels['Improved Disarm'], 6)
        self.assertEqual(levels['Improved Trip'], 6)

    def test_monk_fast_movement_ladder_matches_the_class_table(self):
        rows = _ability('monk', 'fast-movement')['effects']
        ladder = {int(e['condition'].split()[-1]): e['amount'] for e in rows
                  if e.get('condition', '').startswith('class level ')}
        self.assertEqual(ladder, {3: 10, 6: 20, 9: 30, 12: 40, 15: 50, 18: 60})
        self.assertTrue(all(e['bonusType'] == 'enhancement' for e in rows))
        self.assertNotIn('by level; see the Speed column of the class table',
                         _displays('monk', 'fast-movement'))

    def test_monk_wholeness_of_body_heals_twice_her_level(self):
        rows = _ability('monk', 'wholeness-of-body')['effects']
        self.assertEqual([e['display'] for e in rows], ['2 x monk level per day'])
        self.assertTrue(all(e['amount'] == 2 for e in rows))

    def test_barbarian_damage_reduction_ladder_replaces_the_stale_rows(self):
        rows = _ability('barbarian', 'damage-reduction')['effects']
        ladder = {int(e['condition'].split()[-1]): e['amount'] for e in rows
                  if e.get('condition', '').startswith('class level ')}
        self.assertEqual(ladder, {7: 1, 10: 2, 13: 3, 16: 4, 19: 5})
        self.assertNotIn('subtract 1 per hit', _displays('barbarian', 'damage-reduction'))
        self.assertNotIn('+1 per 3 levels', _displays('barbarian', 'damage-reduction'))

    def test_cleric_turning_synergy_row_is_typed(self):
        row = next(e for e in _ability('cleric', 'turn-or-rebuke-undead')['effects']
                   if e['direction'] == 'bonus')
        self.assertEqual(row['amount'], 2)
        self.assertEqual(row['condition'], 'against undead')
        self.assertEqual(row['target'], {'type': 'check', 'check': 'turning'})
        gate = next(g for g in row['gates'] if g['kind'] == 'skill-use')
        self.assertEqual((gate['skillId'], gate['specialty'], gate['minRanks']),
                         ('knowledge', 'religion', 5))
        displays = _displays('cleric', 'turn-or-rebuke-undead')
        self.assertNotIn('+2', [display for display in displays
                                if next((e for e in _ability('cleric', 'turn-or-rebuke-undead')['effects']
                                         if e['display'] == display), {}).get('direction') == 'formula'])

    def test_paladin_turn_undead_uses_the_clerical_offset(self):
        rows = _ability('paladin', 'turn-undead')['effects']
        self.assertEqual(rows[0]['display'], 'turns as a cleric of three levels lower')
        self.assertNotIn('uses class level', _displays('paladin', 'turn-undead'))

    def test_paladin_spells_drop_the_impossible_spontaneous_conversion(self):
        self.assertEqual(_ability('paladin', 'spells')['effects'], [])

    def test_paladin_smite_keeps_one_charisma_bonus_row(self):
        displays = _displays('paladin', 'smite-evil')
        self.assertIn('add Charisma bonus', displays)
        self.assertNotIn('add Charisma mod', displays)

    def test_paladin_special_mount_penalties_share_their_condition(self):
        rows = _ability('paladin', 'special-mount')['effects']
        conditions = {e['condition'] for e in rows if e['stat'] in ('Attack Rolls', 'Damage Rolls')}
        self.assertEqual(len(conditions), 1)
        self.assertIn('thirty-day period', next(iter(conditions)))

    def test_familiar_death_save_is_scoped_to_the_death(self):
        for class_id in ('sorcerer', 'wizard'):
            rows = [e for e in _ability(class_id, 'familiar')['effects'] if e['stat'] == 'Save DC']
            self.assertEqual(len(rows), 1, class_id)
            self.assertEqual(rows[0]['condition'], 'familiar dies or is dismissed', class_id)

    def test_wild_empathy_penalty_is_scoped_to_magical_beasts(self):
        for class_id in ('druid', 'ranger'):
            row = next(e for e in _ability(class_id, 'wild-empathy')['effects']
                       if e['direction'] == 'penalty')
            self.assertEqual(row['condition'],
                             'magical beast with an Intelligence score of 1 or 2', class_id)

    def test_ranger_favored_enemy_increments(self):
        rows = [e for e in _ability('ranger', 'favored-enemy')['effects']
                if e.get('condition', '').startswith('class level ')]
        self.assertEqual([(e['condition'], e['amount']) for e in rows],
                         [('class level 5', 2), ('class level 10', 2),
                          ('class level 15', 2), ('class level 20', 2)])

    def test_rogue_sneak_attack_immunity_row_is_scoped_to_critical_hits(self):
        row = next(e for e in _ability('rogue', 'sneak-attack')['effects'] if e['stat'] == 'Immunity')
        self.assertEqual(row['target'], {'type': 'immunity', 'to': 'critical hits'})
        dice = {e['condition']: e['dice'] for e in _ability('rogue', 'sneak-attack')['effects']
                if e['stat'] == 'Sneak Attack Damage'}
        self.assertEqual(dice['class level 1'], {'count': 1, 'sides': 6})
        self.assertEqual(dice['class level 19'], {'count': 10, 'sides': 6})

    def test_improved_uncanny_dodge_denies_flanking(self):
        for class_id, onset in (('barbarian', 5), ('rogue', 8)):
            rows = _ability(class_id, 'improved-uncanny-dodge')['effects']
            flanked = [e for e in rows if e['display'] == 'cannot be flanked']
            self.assertEqual(len(flanked), 1, class_id)
            self.assertEqual(flanked[0]['level'], onset, class_id)
            sneak = [e for e in rows if e['direction'] == 'forbid']
            self.assertEqual(len(sneak), 1, class_id)
            self.assertIn('four more rogue levels', sneak[0]['condition'], class_id)

    def test_rogue_opportunist_is_once_per_round(self):
        rows = _ability('rogue', 'opportunist')['effects']
        self.assertEqual([(e['stat'], e['display'], e['amount']) for e in rows],
                         [('Uses per Round', '1 per round', 1)])

    def test_cleric_spontaneous_casting_keeps_the_cure_side(self):
        rows = _ability('cleric', 'spontaneous-casting')['effects']
        self.assertEqual(len(rows), 1)
        self.assertIn('cure spell', rows[0]['display'])
        self.assertIn('good', rows[0]['condition'])

    def test_sla_effect_targets_name_the_prose_spell(self):
        # 2026-12-04 whole-core audit: the paladin's "use detect evil, as the
        # spell" and the blackguard's "use detect good as a spell-like ability"
        # pointed at a composite detect-chaos-evil-good-law id that exists in no
        # spell record — a leftover that survived regeneration in a carried-over
        # field. The targets now name the spells the prose names.
        classes = {c['id']: c for c in CORE['progression']['classes']}
        for class_id, ability_id, spell_id in (('paladin', 'detect-evil', 'detect-evil'),
                                               ('blackguard', 'detect-good', 'detect-good')):
            target = next(a for a in classes[class_id]['abilities'] if a['id'] == ability_id)
            self.assertEqual(target['effects'][0]['target'], {'type': 'spell', 'spellId': spell_id}, class_id)
        rows = {row['ability']: row['target']['spellId']
                for row in CORE['referenceIndexes']['stats']['Spell-Like Abilities']
                if isinstance(row, dict) and row.get('ownerId') in ('paladin', 'blackguard')
                and row['ability'] in ('Detect Evil', 'Detect Good')
                and isinstance(row.get('target'), dict)}
        self.assertEqual(rows, {'Detect Evil': 'detect-evil', 'Detect Good': 'detect-good'})


if __name__ == '__main__':
    unittest.main()
