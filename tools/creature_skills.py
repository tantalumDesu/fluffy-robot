"""Advance creature skill checks only from explicitly confirmed source facts."""
from fractions import Fraction

from .skill_rules import skill_definition
from .ability_scores import ability_modifier


def project_recorded_skills(core, sheet, source_scores, checks):
    """Apply known ability and recorded rank changes to confirmed base checks.

    The supplied total includes every source bonus, and ranks are supplied
    separately. Neither is inferred from a stat-block total. No new feats,
    synergies, equipment or conditional modifiers are assumed.
    """
    if not isinstance(checks, dict):
        raise ValueError('sourceSkillChecksById must be a mapping')
    added = sheet.get('bonusHdAdvancement', {}).get('addedSkillRanks', {})
    out = {}
    for key, check in checks.items():
        definition = skill_definition(core, key)
        if key.startswith('speak-language:'):
            raise ValueError('Language purchases are not skill check totals')
        if not isinstance(check, dict) or set(check) != {'total', 'ranks'} or type(check['total']) is not int:
            raise ValueError('Each source skill check must explicitly specify integer total and ranks')
        try:
            rank = Fraction(str(check['ranks']))
            gained = Fraction(str(added.get(key, 0)))
        except (TypeError, ValueError, ZeroDivisionError):
            raise ValueError(f'Invalid source skill ranks: {key}') from None
        if (isinstance(check['ranks'], bool) or rank < 0 or (rank * 2).denominator != 1):
            raise ValueError(f'Invalid source skill ranks: {key}')
        ability = (definition.get('keyAbility') or '').lower()
        old_score = source_scores.get(ability)
        new_score = sheet.get('abilityScores', {}).get(ability)
        if old_score is None or new_score is None:
            out[key] = dict(sourceTotal=check['total'], total=None, reason='ability-score-unknown')
            continue
        if definition.get('trainedOnly') and int(rank) < 1:
            out[key] = dict(sourceTotal=check['total'], total=None, reason='source-check-not-confirmed-as-trained')
            continue
        ability_delta = ability_modifier(new_score) - ability_modifier(old_score)
        rank_delta = int(rank + gained) - int(rank)
        out[key] = dict(sourceTotal=check['total'], sourceRanks=float(rank) if rank.denominator != 1 else int(rank),
                        addedRanks=float(gained) if gained.denominator != 1 else int(gained),
                        abilityDelta=ability_delta, rankCheckDelta=rank_delta,
                        total=check['total'] + ability_delta + rank_delta)
    pending = sorted(set(added) - set(checks))
    return dict(bySkillId=out, pendingSkillIds=pending,
                limitations=['New feats, synergies, contextual modifiers and effects need separate adjudication.'])
