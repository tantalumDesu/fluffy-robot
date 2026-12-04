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


def _is_living(target_creature_types):
    return not set(target_creature_types or ()) & {'undead', 'construct'}


def _pick_band(bands, value, minimum_key, maximum_key):
    for band in bands:
        low = band.get(minimum_key)
        high = band.get(maximum_key)
        if (low is None or value >= low) and (high is None or value <= high):
            return band
    return None


def _stage_seconds(stage, *, rolled, stage_index):
    seconds = stage.get('durationRounds', 0) * SECONDS['round']
    if 'durationRoundsDice' in stage:
        if rolled is None:
            raise ValueError('Supply the stage duration rolls')
        value = rolled[stage_index] if isinstance(rolled, (dict, list)) else rolled
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError('The stage duration roll is a positive integer')
        seconds = value * SECONDS['round']
    return seconds


_OUTCOME_RUNTIME_KEYS = {'conditionId', 'permanent', 'recoversPerConditionRules', 'durationRounds',
                         'durationRoundsDice', 'durationMinutes', 'durationMinutesDice',
                         'durationMinutesPerCasterLevel', 'durationRoundsPerCasterLevel',
                         'durationMultiplier', 'startsAfterConditionId'}


def _attach_outcome(core, result, spell_id, now, row, outcome, save_dc, *, rolled=None, row_index=0,
                    caster_level=None, occurrence=0, elapsed_seconds=0, choice=None):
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
                                   caster_level=caster_level) + elapsed_seconds
        instance_extra.update(expiresAtSeconds=now + seconds, temporary=True)
    instance_extra.update({key: value for key, value in outcome.items()
                           if key not in _OUTCOME_RUNTIME_KEYS})
    instance = _instance(core, spell_id, now, condition_id, save_dc,
                         row.get('effectFamily'), occurrence=occurrence, **instance_extra)
    result['conditionOverrides'].append(instance)
    return instance


def _outcome_seconds(outcome, *, rolled, row_index, caster_level):
    seconds = outcome.get('durationRounds', 0) * SECONDS['round']
    if 'durationRoundsDice' in outcome:
        if rolled is None:
            raise ValueError('Supply the duration die roll')
        if isinstance(rolled, dict):
            if row_index not in rolled:
                raise ValueError(f'Supply the duration roll for row {row_index}')
            value = rolled[row_index]
        elif isinstance(rolled, list):
            if row_index >= len(rolled):
                raise ValueError(f'Supply the duration roll for row {row_index}')
            value = rolled[row_index]
        else:
            value = rolled
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError('The duration roll is a positive integer')
        seconds = value * outcome.get('durationMultiplier', 1) * SECONDS['round']
    if 'durationMinutes' in outcome:
        seconds = outcome['durationMinutes'] * SECONDS['minute']
    if 'durationMinutesDice' in outcome:
        if rolled is None:
            raise ValueError('Supply the duration die roll')
        if isinstance(rolled, dict):
            if row_index not in rolled:
                raise ValueError(f'Supply the duration roll for row {row_index}')
            value = rolled[row_index]
        elif isinstance(rolled, list):
            if row_index >= len(rolled):
                raise ValueError(f'Supply the duration roll for row {row_index}')
            value = rolled[row_index]
        else:
            value = rolled
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError('The duration roll is a positive integer')
        seconds = value * outcome.get('durationMultiplier', 1) * SECONDS['minute']
    for key, unit in (('durationRoundsPerCasterLevel', 'round'),
                      ('durationMinutesPerCasterLevel', 'minute')):
        if key in outcome:
            if not isinstance(caster_level, int) or isinstance(caster_level, bool) or caster_level < 1:
                raise ValueError('Supply the caster level for the duration')
            seconds = outcome[key] * caster_level * SECONDS[unit]
    # A flat add on top of the rolled duration ("1d6+2 rounds", "1d4+1 rounds").
    seconds += outcome.get('durationRoundsFlatAdd', 0) * SECONDS['round']
    return seconds



def _instance(core, spell_id, now, condition_id, save_dc, effect_family, *, occurrence=0, **extra):
    suffix = '' if not occurrence else f'#{occurrence}'
    record = dict(id=f'{spell_id}:{now}:{condition_id}{suffix}', conditionId=condition_id,
                  sourceSpellId=spell_id, saveDc=save_dc)
    if effect_family:
        record['effectFamily'] = effect_family
    record.update(extra)
    return record


def _attach_concurrent(effects, attach, row, row_index, now, *, ends):
    """Attach a band's concurrent effects; one may start when another ends."""
    for effect_index, effect in enumerate(effects):
        if 'conditionId' not in effect:
            continue  # caller-side effect data
        outcome = dict(effect)
        start_after = outcome.pop('startsAfterConditionId', None)
        elapsed = ends.get(start_after, 0) if start_after else 0
        instance = attach(row, outcome, elapsed_seconds=elapsed, row_index=effect_index)
        if instance is not None and 'expiresAtSeconds' in instance:
            ends[outcome['conditionId']] = instance['expiresAtSeconds'] - now
    return ends


def condition_spell_actor(core, actor, spell_id, *, now, save_total=None, save_dc=None, rolled=None,
                          caster_level=None, choice=None, target_hit_dice=None,
                          target_creature_types=None, target_senses=None, target_intelligence=None,
                          target_current_hp=None, target_alignment_tags=None):
    """Apply one confirmed condition spell's outcome to an actor.

    A failed save attaches the failed-outcome condition for its duration; a
    partial save's success still attaches the saved-outcome condition (cause
    fear and fear leave a shaken target, greater shout halves its deafness).
    Every restriction the prose states (creature type, senses, Intelligence
    band, Hit-Die ceiling, a condition the target already carries) fails
    closed: the caller answers for the target or the spell refuses. A spell may
    carry several condition-delivery rows (greater shout stuns and deafens);
    each row applies the same save result to its own outcome.

    Banded rows: `hitDiceBands` (color spray) pick their band by
    `target_hit_dice` and attach each stage's conditions over cumulative
    windows from the per-stage `rolled` values; `hitPointBands` (the power
    words) pick by `target_current_hp` and need no save; `appliesUpToHitDice` /
    `appliesBelowHitDice` rows are skipped rather than refused for larger creatures (the rest of
    the spell still applies), while rows with no `saveType` apply automatically. `rolled` is the
    total duration roll, a list, or a per-row mapping when several rolls happen.
    """
    rows = _rows(core, spell_id)
    needs_save = any(row.get('saveType') for row in rows)
    if needs_save and (type(save_total) is not int or type(save_dc) is not int):
        raise ValueError('Supply the save total and DC')
    result = deepcopy(actor)
    result['conditionOverrides'] = list(result.get('conditionOverrides') or [])
    occurrences = {}

    def attach(row, outcome, *, elapsed_seconds=0, row_index=0):
        if 'conditionId' not in outcome:
            return None  # caller-side effect data (a kill, an ability rider)
        upgrade = row.get('ifAlreadyConditionId')
        if upgrade:
            carried = {instance['conditionId'] for instance in result['conditionOverrides']
                       if now < instance.get('expiresAtSeconds', float('inf'))}
            carried |= set(result.get('conditionIds') or ())
            for existing, replacement in upgrade.items():
                if existing in carried:
                    outcome = dict(outcome, conditionId=replacement)
                    break
        key = outcome['conditionId']
        occurrences[key] = occurrences.get(key, 0)
        instance = _attach_outcome(core, result, spell_id, now, row, outcome, save_dc,
                                   rolled=rolled, row_index=row_index, caster_level=caster_level,
                                   occurrence=occurrences[key], elapsed_seconds=elapsed_seconds,
                                   choice=choice)
        occurrences[key] += 1
        return instance

    for row_index, row in enumerate(rows):
        _refusal_check(result, row)
        _gate_check(row, target_creature_types=target_creature_types, target_senses=target_senses,
                    target_intelligence=target_intelligence)
        # The word spells gate on alignment: creatures of the excluded
        # alignment are untouched rather than refused, but the caller must
        # answer the target's alignment either way.
        excluded_tags = row.get('excludesAlignmentTags')
        if excluded_tags:
            if target_alignment_tags is None:
                raise ValueError('Supply the target alignment tags; the spell excludes one')
            if set(target_alignment_tags or ()) & set(excluded_tags):
                continue
        # Inapplicable rather than immune bands (prismatic spray's blindness
        # touches only 8 HD or less; the wall and sphere only under 8 HD): the
        # row is skipped for larger creatures — the rest of the spell still
        # applies — but the Hit Dice must be answered either way.
        ceiling, below = row.get('appliesUpToHitDice'), row.get('appliesBelowHitDice')
        if ceiling is not None or below is not None:
            if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
                raise ValueError('Supply the target Hit Dice; the row bands on them')
            if ceiling is not None and target_hit_dice > ceiling:
                continue
            if below is not None and target_hit_dice >= below:
                continue
        # Caster-level-relative bands (the word spells): the band keys on
        # target Hit Dice against the caster's level; effects are cumulative
        # and concurrent, so each band lists its full effect set.
        if row.get('relativeHitDiceBands'):
            if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
                raise ValueError('Supply the target Hit Dice; the spell bands on them')
            if not isinstance(caster_level, int) or isinstance(caster_level, bool) or caster_level < 1:
                raise ValueError('Supply the caster level; the bands key on it')
            band = None
            for candidate in sorted(row['relativeHitDiceBands'],
                                    key=lambda b: b['hdAtCasterLevelOffset']):
                if target_hit_dice <= caster_level + candidate['hdAtCasterLevelOffset']:
                    band = candidate
                    break
            if band is None:
                continue  # above the caster's level: unaffected
            if row.get('saveType') and save_total >= save_dc:
                continue  # negates
            _attach_concurrent(band['effects'], attach, row, row_index, now, ends={})
            continue
        if row.get('hitDiceBands'):
            if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
                raise ValueError('Supply the target Hit Dice; the spell bands on them')
            band = _pick_band(row['hitDiceBands'], target_hit_dice, 'minHitDice', 'maxHitDice')
            if band is None:
                continue
            if row.get('saveType') and save_total >= save_dc:
                continue  # negates
            if 'effects' in band:
                # Concurrent effect lists (eyebite): each effect carries its
                # own duration, and one may start when another ends.
                _attach_concurrent(band['effects'], attach, row, row_index, now, ends={})
                continue
            living = _is_living(target_creature_types)
            elapsed = 0
            for stage_index, stage in enumerate(band['stages']):
                seconds = _stage_seconds(stage, rolled=rolled, stage_index=stage_index)
                stage_outcome = {key: value for key, value in stage.items()
                                 if key.startswith('duration')}
                condition_ids = stage['conditionIds']
                if not living and stage.get('nonlivingSubstituteConditionId'):
                    condition_ids = [stage['nonlivingSubstituteConditionId']]
                for condition_id in condition_ids:
                    attach(row, dict(conditionId=condition_id, **stage_outcome),
                           elapsed_seconds=elapsed, row_index=stage_index)
                if living:
                    for condition_id in stage.get('livingConditionIds', ()):
                        attach(row, dict(conditionId=condition_id, **stage_outcome),
                               elapsed_seconds=elapsed, row_index=stage_index)
                elapsed += seconds
            continue
        if row.get('hitPointBands'):
            if not isinstance(target_current_hp, int) or isinstance(target_current_hp, bool) or target_current_hp < 1:
                raise ValueError("Supply the target's current hit points; the spell bands on them")
            band = _pick_band(row['hitPointBands'], target_current_hp,
                              'minimumHitPoints', 'maximumHitPoints')
            if band is None:
                continue  # above the spell's ceiling: unaffected
            for outcome in band['outcomes']:
                attach(row, outcome, row_index=row_index)
            continue
        if row.get('hitDiceMaximum') is not None:
            if not isinstance(target_hit_dice, int) or isinstance(target_hit_dice, bool) or target_hit_dice < 1:
                raise ValueError('Supply the target Hit Dice; the spell only affects lesser creatures')
            if target_hit_dice > row['hitDiceMaximum']:
                raise ValueError(f'Creatures above {row["hitDiceMaximum"]} Hit Dice are immune')
        outcomes = row['outcomes']
        if not row.get('saveType'):
            key = 'failed'  # automatic: no save governs the outcome
        else:
            key = 'saved' if save_total >= save_dc else 'failed'
        if key not in outcomes:
            # Negates: a successful save leaves the target untouched.
            continue
        attach(row, outcomes[key], row_index=row_index)
    return result


def attempt_condition_escape(core, actor, spell_id, *, now, save_total):
    """One escape save against a held condition spell's instances.

    The hold family's prose lets the subject retry the save each round on its
    turn (a full-round action that does not provoke); the DC is the one the
    instance already carries, and a success ends the effect — every instance
    the spell attached to the target. The save must have been confirmed.
    """
    rows = _rows(core, spell_id)
    if not any(row.get('escapeSave') for row in rows):
        raise ValueError(f'{spell_id} carries no escape save')
    if type(save_total) is not int:
        raise ValueError('Supply the escape save total')
    instances = [i for i in actor.get('conditionOverrides') or ()
                 if i.get('sourceSpellId') == spell_id]
    if not instances:
        raise ValueError('The target carries no condition from this spell')
    dc = instances[0]['saveDc']
    result = deepcopy(actor)
    if save_total < dc:
        return result
    result['conditionOverrides'] = [i for i in result['conditionOverrides']
                                    if i.get('sourceSpellId') != spell_id]
    return result
