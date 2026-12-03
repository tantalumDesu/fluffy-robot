"""Delivery of dice-based ability damage: poison ticks and contagion's diseases.

The ledger shape matches the condition cures (cure_actor): actor['abilityDamage']
maps lowercase ability keys to points lost, and base scores stay untouched so
restoration and nightly recovery keep working off the same record. Poison keeps
its pending secondary tick in actor['poisons']; contagion keeps disease
afflictions in actor['diseases'], where heal and remove disease can clear them.
Canon: SPELLBOOK.txt, SPECIAL ABILITIES.txt.
"""
from copy import deepcopy


def _effect_row(core, spell_id, operation):
    rows = core['effects']['spellEffectsBySpellId'][spell_id]
    return next(row for row in rows if row['operation'] == operation)


def _disease_record(core, disease_id):
    return next(disease for disease in core['effects']['diseases'] if disease['id'] == disease_id)


def _damage_components(disease):
    """Ability components of one disease damage instance, lowercase keys, in table order."""
    return [{'ability': component['ability'].lower(), 'dice': component['dice']}
            for component in disease['damage']['components']
            if component.get('kind') == 'ability']


# SPECIAL ABILITIES.txt: devil chills needs three successful saves in a row
# (note 3: "three, not two"); mummy rot never recovers on saves alone (note 4:
# only magical healing saves the character). The remaining diseases recover on
# two consecutive successful saves -- the baseline the devil chills note counts
# against.
SAVES_TO_RECOVER = {'devil-chills': 3, 'mummy-rot': None}

# Note 2 diseases: when damaged, the character must succeed on another saving
# throw or 1 point of the damage is permanent ability drain instead.
DRAIN_RIDER_DISEASES = ('demon-fever', 'slimy-doom')


def _apply_damage(actor, amounts):
    ledger = dict(actor.get('abilityDamage', {}))
    for ability, points in amounts.items():
        if points:
            ledger[ability] = ledger.get(ability, 0) + points
    actor['abilityDamage'] = ledger


def _checked_rolls(components, rolled):
    """Validate the caller's per-component damage rolls against the disease table."""
    if not isinstance(rolled, dict):
        raise ValueError('Supply the damage roll per component')
    expected = [component['ability'] for component in components]
    if sorted(rolled) != sorted(expected):
        raise ValueError(f'Rolls must cover exactly the damage components: {expected}')
    for ability, points in rolled.items():
        if not isinstance(points, int) or isinstance(points, bool) or points < 1:
            raise ValueError('Damage rolls must be positive integers')


def poison_actor(core, actor, spell_id, *, onset, rolled, save_total, now,
                 caster_level=None, wis_modifier=None):
    """Resolve one poison damage instance (onset 0 seconds, then 60).

    Each instance is negated by a Fortitude save (DC 10 + 1/2 the caster's
    level + the caster's Wis modifier). A failed initial instance deals the
    rolled Constitution damage and schedules the secondary tick; heal cancels
    the pending tick before it comes due.
    """
    row = _effect_row(core, spell_id, 'ability-damage')
    onsets = row['onsetSeconds']
    if onset not in onsets:
        raise ValueError(f'Poison damage onset must be one of: {onsets}')
    if not isinstance(rolled, int) or isinstance(rolled, bool) or rolled < 1:
        raise ValueError('Expected the poison die roll')
    if type(save_total) is not int:
        raise ValueError('Supply the Fortitude save total')
    ability = row['statId'].partition(':')[2]
    result = deepcopy(actor)
    result['poisons'] = list(result.get('poisons') or [])
    pending = [p for p in result['poisons'] if p['spellId'] == spell_id]
    if onset == onsets[0]:
        if caster_level is None or wis_modifier is None:
            raise ValueError('Supply the caster level and Wis modifier for the poison DC')
        dc = row['saveDcBase'] + caster_level // 2 + wis_modifier
        if save_total >= dc:
            return result
        _apply_damage(result, {ability: rolled})
        result['poisons'] = pending + [dict(spellId=spell_id, saveDc=dc,
                                            dueSeconds=now + onsets[1])]
        return result
    if not pending:
        raise ValueError('No pending poison tick for this spell')
    if now < pending[0]['dueSeconds']:
        raise ValueError('Poison secondary damage is not due yet')
    dc = pending[0]['saveDc']
    if save_total >= dc:
        result['poisons'] = [p for p in result['poisons'] if p['spellId'] != spell_id]
        return result
    _apply_damage(result, {ability: rolled})
    result['poisons'] = [p for p in result['poisons'] if p['spellId'] != spell_id]
    return result


def contagion_actor(core, actor, spell_id, *, disease_id, save_total, spell_save_dc,
                    rolled, now, rider_save_total=None):
    """Resolve contagion's initial save and the chosen disease's immediate strike.

    The disease strikes immediately (no incubation period) once the target
    fails the spell's own save; later daily saves use the disease's DC. Blinding
    sickness demands another save whenever a single strike deals 2 or more
    points of Strength damage -- failure leaves the victim permanently blinded.
    """
    row = _effect_row(core, spell_id, 'infect-disease')
    if disease_id not in row['diseaseIds']:
        raise ValueError('Contagion infects one of the spell table diseases')
    if type(save_total) is not int:
        raise ValueError('Supply the initial Fortitude save total')
    disease = _disease_record(core, disease_id)
    components = _damage_components(disease)
    _checked_rolls(components, rolled)
    result = deepcopy(actor)
    result['diseases'] = list(result.get('diseases') or [])
    result['conditionOverrides'] = list(result.get('conditionOverrides') or [])
    if save_total >= spell_save_dc:
        return result
    result['diseases'].append(dict(
        diseaseId=disease_id, saveDc=disease['dc'], consecutiveSaves=0,
        contractedAtSeconds=now, sourceSpellId=spell_id))
    _apply_damage(result, dict(rolled))
    if disease_id == 'blinding-sickness' and rolled.get('str', 0) >= 2:
        if type(rider_save_total) is not int:
            raise ValueError('Supply the blinding sickness rider save total')
        if rider_save_total < disease['dc']:
            result['conditionOverrides'].append(dict(
                id=f'{spell_id}:{now}:blinded', conditionId='blinded',
                sourceSpellId=spell_id))
    return result


def disease_actor(core, actor, *, disease_id, rolled, save_total, drain_save_total=None):
    """One daily Fortitude save against an ongoing disease.

    A successful save prevents the damage instance and counts toward recovery
    (two consecutive saves, or the disease's stated exception); a failed save
    deals the rolled damage and resets the count. Note-2 diseases convert one
    point of a failed instance into permanent ability drain unless the rider
    save succeeds.
    """
    diseases = [d for d in actor.get('diseases', []) if d['diseaseId'] == disease_id]
    if not diseases:
        raise ValueError(f'No active {disease_id} affliction')
    disease = _disease_record(core, disease_id)
    components = _damage_components(disease)
    _checked_rolls(components, rolled)
    if type(save_total) is not int:
        raise ValueError('Supply the daily Fortitude save total')
    threshold = SAVES_TO_RECOVER.get(disease_id, 2)
    result = deepcopy(actor)
    affliction = next(d for d in result['diseases'] if d['diseaseId'] == disease_id)
    if save_total >= disease['dc']:
        affliction['consecutiveSaves'] += 1
        if threshold and affliction['consecutiveSaves'] >= threshold:
            result['diseases'].remove(affliction)
        return result
    affliction['consecutiveSaves'] = 0
    amounts = dict(rolled)
    if disease_id in DRAIN_RIDER_DISEASES:
        if type(drain_save_total) is not int:
            raise ValueError('Supply the permanent-drain rider save total')
        if drain_save_total < disease['dc']:
            first = components[0]['ability']
            amounts[first] -= 1
            drain = dict(result.get('abilityDrain', {}))
            drain[first] = drain.get(first, 0) + 1
            result['abilityDrain'] = drain
    _apply_damage(result, amounts)
    return result
