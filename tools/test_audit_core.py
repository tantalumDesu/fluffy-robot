import json
from copy import deepcopy
import unittest

from tools.audit_core import audit
from tools.core_cache import load_core
from tools.organize_core import PATH, lines


class AuditCoreTest(unittest.TestCase):
    def test_reference_integrity_and_spell_swap_sources(self):
        core = load_core()
        self.assertFalse(any(audit(core)['errors'].values()))
        rules = {rule['id']: rule for rule in core['mechanics']['rules']}
        self.assertNotIn('spell-replacement', rules)
        for class_id, stated, derived in (
            ('bard', [5, 8, 11], [14, 17, 20]), ('sorcerer', [4, 6, 8], [10, 12, 14, 16, 18, 20]),
            ('assassin', [6, 8, 10], []),
        ):
            key = class_id + '-spell-swap'
            rule = rules[key]
            anchor = rule['source']
            self.assertEqual(lines(anchor['file'])[anchor['line'] - 1], anchor['excerpt'])
            params = rule['mechanic']['parameters']
            self.assertEqual((params['statedEligibleLevels'], params['derivedEligibleLevels']), (stated, derived))
            klass = next(c for c in core['progression']['classes'] if c['id'] == class_id)
            self.assertIn(key, klass['ruleIds'])

    def test_flags_stale_sources_duplicate_ids_and_mismatched_keys(self):
        # Private copies: these tests poison the core on purpose, and the
        # shared parsed core must stay clean for the rest of the process.
        core = deepcopy(load_core())
        core['mechanics']['rules'].append(core['mechanics']['rules'][0].copy())
        core['inventory']['itemsById']['wrong-key'] = {
            'id': 'gear:test-only', 'source': {'file': 'MISSING CANON.txt'},
        }
        errors = audit(core)['errors']
        self.assertEqual(errors['duplicateRecordIds']['rules'], [core['mechanics']['rules'][0]['id']])
        self.assertIn('wrong-key', errors['mismatchedRecordKeys'])
        self.assertEqual(errors['missingCanonFiles'], ['MISSING CANON.txt'])

    def test_flags_effect_levels_below_their_stated_onset(self):
        core = deepcopy(load_core())
        monk = next(record for record in core['progression']['classes'] if record['id'] == 'monk')
        ki_strike = next(ability for ability in monk['abilities'] if ability['id'] == 'ki-strike')
        lawful = next(effect for effect in ki_strike['effects'] if effect['display'] == 'counts as lawful')
        self.assertEqual(lawful['level'], 10)
        monk['abilities'] = [dict(ability, effects=[dict(effect, level=4) for effect in ability['effects']])
                              if ability['id'] == 'ki-strike' else ability for ability in monk['abilities']]
        self.assertEqual(audit(core)['errors']['classAbilityEffectLevelDrift'],
                         ['monk:ki-strike:counts as lawful', 'monk:ki-strike:counts as adamantine'])
