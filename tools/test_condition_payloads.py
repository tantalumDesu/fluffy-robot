"""Value pins and prose bridges for condition mechanics payloads (DRIFT-AUDIT.md D3).

`source_audit` keeps each condition's `desc` honest against `CONDITIONS.txt`; these
tests freeze the typed `mechanics` payloads beside that prose. Every dice string a
payload rolls must appear verbatim in the audited description ('1d100' is canon's
'd%'), every behavior outcome range must match a range the description spells out,
and every numeric payload leaf is pinned below, its condition id as the citation to
the record's own `source` anchor. The coverage check fails when a payload carries a
number the pins do not name, so new mechanics force an explicit freeze.
"""
import re
import unittest

from tools.core_cache import load_core

CORE = load_core()

DICE = re.compile(r'^\d+d\d+(?:[x\u00d7]\d+)?$')
PROSE_RANGE = re.compile(r'(\d+)[\u2013-](\d+)')

CONDITION_PAYLOAD_PINS = {
    'ability-damaged:operations.scoreLoss.defaultRecovery.points': 1,
    'blinded:modifiers[0].amount': -2,
    'blinded:modifiers[1].amount': -4,
    'blinded:modifiers[2].amount': -4,
    'blinded:operations.adaptation.numericDivisor': 2,
    'blinded:operations.opponentConcealment.missChancePercent': 50,
    'blown-away:operations.forcedMovement.flying.feetPerUnit': 10,
    'blown-away:operations.forcedMovement.ground.feetPerUnit': 10,
    'confused:operations.behavior.outcomes[0][0]': 1,
    'confused:operations.behavior.outcomes[0][1]': 10,
    'confused:operations.behavior.outcomes[1][0]': 11,
    'confused:operations.behavior.outcomes[1][1]': 20,
    'confused:operations.behavior.outcomes[2][0]': 21,
    'confused:operations.behavior.outcomes[2][1]': 50,
    'confused:operations.behavior.outcomes[3][0]': 51,
    'confused:operations.behavior.outcomes[3][1]': 70,
    'confused:operations.behavior.outcomes[4][0]': 71,
    'confused:operations.behavior.outcomes[4][1]': 100,
    'cowering:modifiers[0].amount': -2,
    'dazed:operations.typicalDuration.amount': 1,
    'dazzled:modifiers[0].amount': -1,
    'dazzled:modifiers[1].amount': -1,
    'dazzled:modifiers[2].amount': -1,
    'dead:operations.triggers.constitutionEquals': 0,
    'dead:operations.triggers.hpAtMost': -10,
    'deafened:modifiers[0].amount': -4,
    'deafened:operations.adaptation.numericDivisor': 2,
    'deafened:operations.spellFailure.chancePercent': 20,
    'disabled:operations.actionBudget.maximum': 1,
    'disabled:operations.strenuousAction.hpDamage': 1,
    'disabled:operations.unaidedRecovery.failureHpLoss': 1,
    'disabled:operations.unaidedRecovery.successPercent': 10,
    'dying:operations.hpRange[0]': -9,
    'dying:operations.hpRange[1]': -1,
    'dying:operations.stabilization.chancePercent': 10,
    'dying:operations.stabilization.failureHpLoss': 1,
    'entangled:modifiers[0].amount': -2,
    'entangled:modifiers[1].amount': -4,
    'entangled:operations.castingCheck.dcBase': 15,
    'exhausted:modifiers[0].amount': -6,
    'exhausted:modifiers[1].amount': -6,
    'fascinated:modifiers[0].amount': -4,
    'fatigued:modifiers[0].amount': -2,
    'fatigued:modifiers[1].amount': -2,
    'frightened:modifiers[0].amount': -2,
    'frightened:modifiers[1].amount': -2,
    'frightened:modifiers[2].amount': -2,
    'frightened:modifiers[3].amount': -2,
    'helpless:modifiers[0].amount': -4,
    'helpless:operations.coupDeGrace.dcBase': 10,
    'helpless:operations.effectiveScores.dex': 0,
    'invisible:modifiers[0].amount': 2,
    'knocked-down:operations.forcedMovement.flying.feetPerUnit': 10,
    'nauseated:operations.actionBudget.maximum': 1,
    'panicked:modifiers[0].amount': -2,
    'panicked:modifiers[1].amount': -2,
    'panicked:modifiers[2].amount': -2,
    'paralyzed:operations.effectiveScores.dex': 0,
    'paralyzed:operations.effectiveScores.str': 0,
    'paralyzed:operations.occupiedSquareMovementCost': 2,
    'pinned:modifiers[0].amount': -4,
    'pinned:modifiers[1].amount': 4,
    'pinned:operations.effectiveScores.dex': 0,
    'prone:modifiers[0].amount': -4,
    'prone:modifiers[1].amount': 4,
    'prone:modifiers[2].amount': -4,
    'shaken:modifiers[0].amount': -2,
    'shaken:modifiers[1].amount': -2,
    'shaken:modifiers[2].amount': -2,
    'shaken:modifiers[3].amount': -2,
    'sickened:modifiers[0].amount': -2,
    'sickened:modifiers[1].amount': -2,
    'sickened:modifiers[2].amount': -2,
    'sickened:modifiers[3].amount': -2,
    'sickened:modifiers[4].amount': -2,
    'stable:operations.wakeCheck.chancePercent': 10,
    'stable:operations.wakeCheck.unaidedFailureHpLoss': 1,
    'staggered:operations.actionBudget.maximum': 1,
    'stunned:modifiers[0].amount': -2,
    'turned:operations.duration.amount': 10,
    'unconscious:operations.triggers.hpRange[0]': -9,
    'unconscious:operations.triggers.hpRange[1]': -1,}


def payload_leaves(mechanics):
    """Yield (path, value) for every leaf of a condition's mechanics tree."""
    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                yield from walk(value, f'{path}.{key}' if path else key)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from walk(value, f'{path}[{index}]')
        else:
            yield path, node
    yield from walk(mechanics, '')


class ConditionPayloadFreezeTest(unittest.TestCase):
    """Numeric payload leaves pinned; dice and outcome ranges bridged to prose."""

    @staticmethod
    def conditions():
        return {record['id']: record for record in CORE['effects']['conditions']}

    def test_every_numeric_payload_leaf_is_pinned(self):
        found = {}
        for condition_id, record in self.conditions().items():
            for path, value in payload_leaves(record.get('mechanics') or {}):
                if path.startswith('source.'):
                    continue
                if isinstance(value, bool) or isinstance(value, str):
                    continue
                if isinstance(value, int):
                    found[f'{condition_id}:{path}'] = value
        self.assertEqual(found, CONDITION_PAYLOAD_PINS)

    def test_dice_strings_appear_in_the_audited_description(self):
        for condition_id, record in self.conditions().items():
            desc = record['desc'].replace('\u00d7', 'x')
            for path, value in payload_leaves(record.get('mechanics') or {}):
                if isinstance(value, str) and DICE.fullmatch(value):
                    dice = value.replace('\u00d7', 'x')
                    # Canon writes the percentile die as d%; 1d100 is its typed form.
                    bridged = dice in desc or (dice == '1d100' and 'd%' in desc)
                    self.assertTrue(bridged, f'{condition_id}:{path} rolls {value} but the description does not')

    def test_behavior_outcome_ranges_match_the_description(self):
        for condition_id, record in self.conditions().items():
            behavior = ((record.get('mechanics') or {}).get('operations') or {}).get('behavior') or {}
            if not behavior.get('outcomes'):
                continue
            prose_ranges = {tuple(int(n) for n in pair) for pair in PROSE_RANGE.findall(record['desc'])}
            for low, high, _outcome in behavior['outcomes']:
                self.assertIn((low, high), prose_ranges,
                              f'{condition_id}: outcome {low}-{high} is not spelled out in the description')
