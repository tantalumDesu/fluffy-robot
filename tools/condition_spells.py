"""Save-gated condition delivery: cause fear, doom, blindness/deafness, fear.

The conditions themselves are fully typed; the spell side is the save and the
condition instance its outcome attaches. Instances carry sourceSpellId and
effectFamily so remove fear's suppression and dispel can match them, and
expiresAtSeconds so the encounter sweep drops them when the duration ends.
Canon: SPELLBOOK.txt.
"""
from copy import deepcopy

from .game_time import SECONDS


def _row(core, spell_id):
    rows = core['effects']['spellEffectsBySpellId'][spell_id]
    return next(row for row in rows if row['operation'] == 'condition-delivery')


def _instance(core, spell_id, now, condition_id, save_dc, effect_family, **extra):
    record = dict(id=f'{spell_id}:{now}:{condition_id}', conditionId=condition_id,
                  sourceSpellId=spell_id, saveDc=save_dc)
    if effect_family:
        record['effectFamily'] = effect_family
    record.update(extra)
    return record


def condition_spell_actor(core, actor, spell_id, *, now, save_total, save_dc, rolled=None,
                          caster_level=None, choice=None, target_hit_dice=None):
    """Apply one confirmed condition spell's outcome to an actor.

    A failed save attaches the failed-outcome condition for its duration; a
    partial save's success still attaches the saved-outcome condition (cause
    fear and fear leave a shaken target). Cause fear refuses targets above its
    5-Hit-Die ceiling outright rather than applying silently.
    """
    row = _row(core, spell_id)
    if type(save_total) is not int or type(save_dc) is not int:
        raise ValueError('Supply the save total and DC')
    if row.get('hitDiceMaximum') is not None:
        if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
            raise ValueError('Supply the target Hit Dice; the spell only affects lesser creatures')
        if target_hit_dice > row['hitDiceMaximum']:
            raise ValueError(f'Creatures above {row["hitDiceMaximum"]} Hit Dice are immune')
    outcomes = row['outcomes']
    key = 'saved' if save_total >= save_dc else 'failed'
    if key not in outcomes:
        # Negates: a successful save leaves the target untouched.
        return deepcopy(actor)
    outcome = outcomes[key]
    condition_id = outcome['conditionId']
    if condition_id.startswith('$'):
        values = row.get('choiceValues', {}).get('conditionId', [])
        if choice not in values:
            raise ValueError(f'Choose one of: {values}')
        condition_id = choice
    result = deepcopy(actor)
    result['conditionOverrides'] = list(result.get('conditionOverrides') or [])
    instance_extra = {}
    if outcome.get('permanent'):
        instance_extra['dismissible'] = bool(row.get('dismissible'))
    else:
        seconds = outcome.get('durationRounds', 0) * SECONDS['round']
        if 'durationRoundsDice' in outcome:
            if not isinstance(rolled, int) or isinstance(rolled, bool) or rolled < 1:
                raise ValueError('Supply the duration die roll')
            seconds = rolled * SECONDS['round']
        for key, unit in (('durationRoundsPerCasterLevel', 'round'),
                          ('durationMinutesPerCasterLevel', 'minute')):
            if key in outcome:
                if not isinstance(caster_level, int) or isinstance(caster_level, bool) or caster_level < 1:
                    raise ValueError('Supply the caster level for the duration')
                seconds = outcome[key] * caster_level * SECONDS[unit]
        instance_extra.update(expiresAtSeconds=now + seconds, temporary=True)
    result['conditionOverrides'].append(_instance(core, spell_id, now, condition_id, save_dc,
                                                  row.get('effectFamily'), **instance_extra))
    return result
