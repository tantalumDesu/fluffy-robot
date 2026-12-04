"""Save-gated condition delivery: cause fear, doom, blindness/deafness, fear.

The conditions themselves are fully typed; the spell side is the save and the
condition instance its outcome attaches. Instances carry sourceSpellId and
effectFamily so remove fear's suppression and dispel can match them, and
expiresAtSeconds so the encounter sweep drops them when the duration ends.
Canon: SPELLBOOK.txt.
"""
from copy import deepcopy

from .game_time import SECONDS


def _rows(core, spell_id):
    rows = core['effects']['spellEffectsBySpellId'][spell_id]
    delivery = [row for row in rows if row['operation'] == 'condition-delivery']
    if not delivery:
        raise ValueError(f'{spell_id} carries no condition-delivery row')
    return delivery


def _gate_check(row, *, target_creature_types, target_senses, target_intelligence):
    """Fail-closed restriction gates: the caller answers for the target or the spell refuses."""
    affects = row.get('affectsCreatureTypes')
    excludes = row.get('excludesCreatureTypes')
    if (affects or excludes) and target_creature_types is None:
        raise ValueError('Supply the target creature types; the row restricts them')
    types = set(target_creature_types or ())
    if affects and not types & set(affects):
        raise ValueError(f'The spell only affects {sorted(affects)}')
    if excludes and types & set(excludes):
        raise ValueError(f'{sorted(types & set(excludes))} creatures are unaffected')
    senses = row.get('requiresAnySense')
    if senses and target_senses is None:
        raise ValueError(f'Supply the target senses; the spell needs one of {senses}')
    if senses and not set(target_senses or ()) & set(senses):
        raise ValueError(f'The target lacks the required senses {senses}')
    if 'requiresIntelligenceMaximum' in row:
        if target_intelligence is None:
            raise ValueError('Supply the target Intelligence score; the spell gates on it')
        if target_intelligence > row['requiresIntelligenceMaximum']:
            raise ValueError(f"Intelligence above {row['requiresIntelligenceMaximum']} is unaffected")
    if 'requiresIntelligenceMinimum' in row:
        if target_intelligence is None:
            raise ValueError('Supply the target Intelligence score; the spell gates on it')
        if target_intelligence < row['requiresIntelligenceMinimum']:
            raise ValueError(f"Intelligence below {row['requiresIntelligenceMinimum']} is unaffected")


def _refusal_check(actor, row):
    for condition_id in row.get('refusesWhenActive') or ():
        carried = {instance.get('conditionId') for instance in actor.get('conditionOverrides') or ()}
        carried |= set(actor.get('conditionIds') or ())
        if condition_id in carried:
            raise ValueError(f'The target is already {condition_id}; the spell has no effect')


def _outcome_seconds(outcome, *, rolled, row_index, caster_level):
    seconds = outcome.get('durationRounds', 0) * SECONDS['round']
    if 'durationRoundsDice' in outcome:
        if rolled is None:
            raise ValueError('Supply the duration die roll')
        if isinstance(rolled, dict):
            if row_index not in rolled:
                raise ValueError(f'Supply the duration roll for row {row_index}')
            value = rolled[row_index]
        else:
            value = rolled
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError('The duration roll is a positive integer')
        seconds = value * outcome.get('durationMultiplier', 1) * SECONDS['round']
    if 'durationMinutes' in outcome:
        seconds = outcome['durationMinutes'] * SECONDS['minute']
    for key, unit in (('durationRoundsPerCasterLevel', 'round'),
                      ('durationMinutesPerCasterLevel', 'minute')):
        if key in outcome:
            if not isinstance(caster_level, int) or isinstance(caster_level, bool) or caster_level < 1:
                raise ValueError('Supply the caster level for the duration')
            seconds = outcome[key] * caster_level * SECONDS[unit]
    return seconds



def _instance(core, spell_id, now, condition_id, save_dc, effect_family, **extra):
    record = dict(id=f'{spell_id}:{now}:{condition_id}', conditionId=condition_id,
                  sourceSpellId=spell_id, saveDc=save_dc)
    if effect_family:
        record['effectFamily'] = effect_family
    record.update(extra)
    return record


def condition_spell_actor(core, actor, spell_id, *, now, save_total, save_dc, rolled=None,
                          caster_level=None, choice=None, target_hit_dice=None,
                          target_creature_types=None, target_senses=None, target_intelligence=None):
    """Apply one confirmed condition spell's outcome to an actor.

    A failed save attaches the failed-outcome condition for its duration; a
    partial save's success still attaches the saved-outcome condition (cause
    fear and fear leave a shaken target, greater shout halves its deafness).
    Cause fear refuses targets above its 5-Hit-Die ceiling outright rather than
    applying silently, and every restriction the prose states (creature type,
    senses, Intelligence band, a condition the target already carries) fails
    closed: the caller answers for the target or the spell refuses. A spell may
    carry several condition-delivery rows (greater shout stuns and deafens);
    each row applies the same save result to its own outcome. `rolled` is the
    total duration roll, or a per-row mapping when several rows roll dice.
    """
    if type(save_total) is not int or type(save_dc) is not int:
        raise ValueError('Supply the save total and DC')
    rows = _rows(core, spell_id)
    result = deepcopy(actor)
    result['conditionOverrides'] = list(result.get('conditionOverrides') or [])
    for row_index, row in enumerate(rows):
        _refusal_check(result, row)
        _gate_check(row, target_creature_types=target_creature_types, target_senses=target_senses,
                    target_intelligence=target_intelligence)
        if row.get('hitDiceMaximum') is not None:
            if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
                raise ValueError('Supply the target Hit Dice; the spell only affects lesser creatures')
            if target_hit_dice > row['hitDiceMaximum']:
                raise ValueError(f'Creatures above {row["hitDiceMaximum"]} Hit Dice are immune')
        outcomes = row['outcomes']
        key = 'saved' if save_total >= save_dc else 'failed'
        if key not in outcomes:
            # Negates: a successful save leaves the target untouched.
            continue
        outcome = outcomes[key]
        condition_id = outcome['conditionId']
        if condition_id.startswith('$'):
            values = row.get('choiceValues', {}).get('conditionId', [])
            if choice not in values:
                raise ValueError(f'Choose one of: {values}')
            condition_id = choice
        instance_extra = {}
        if outcome.get('permanent') or outcome.get('recoversPerConditionRules'):
            # No spell-duration expiry: the instance ends when its condition
            # rules recover it (permanent rows) or the condition's own recovery
            # applies (fatigue and exhaustion from the wave spells).
            instance_extra['dismissible'] = bool(row.get('dismissible'))
        else:
            seconds = _outcome_seconds(outcome, rolled=rolled, row_index=row_index,
                                       caster_level=caster_level)
            instance_extra.update(expiresAtSeconds=now + seconds, temporary=True)
        result['conditionOverrides'].append(_instance(core, spell_id, now, condition_id, save_dc,
                                                      row.get('effectFamily'), **instance_extra))
    return result
