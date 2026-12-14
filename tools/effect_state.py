"""State helpers for confirmed spell applications on a single actor.

Use a clock dictionary for encounter or elapsed game time, or integer rounds
consistently for round-only effects. The caller handles targeting, saves, spell
resistance, and the order of consumption for distinct pools.
"""

if __package__:
    from .ability_scores import ability_modifier
    from .game_time import SECONDS, expired, expiry_at
else:
    from ability_scores import ability_modifier
    from game_time import SECONDS, expired, expiry_at


def active_spells(instances, now):
    if isinstance(now, dict):
        return [instance for instance in instances
                if instance['expiry'].get('kind') == 'permanent' or not expired(instance['expiry'], now)]
    return [instance for instance in instances
            if instance['expiry'].get('kind') == 'permanent' or now < instance['expiry']['round']]


def apply_spell(instances, catalog, spell_id, caster_level, now, roll_die, *, opposed_spell_ids=(), cast_plan=None,
                item_instance_id=None, choices=None):
    """Apply a confirmed cast; opt in to removing confirmed opposing effects.

    Refuse a second active casting with the same spell ID so the caller can
    keep the existing instance or explicitly replace it without stacking pools.
    Item-targeting spells record the equipment instance they were cast on so
    the sheet resolver can raise that item's intrinsic enhancement. Selection
    spells (e.g. resist energy's energy type) persist their confirmed choices.
    """
    if type(caster_level) is not int or caster_level < 1:
        raise ValueError('Expected a positive caster level')
    effects = catalog[spell_id]
    current = active_spells(instances, now)
    if any(instance['spellId'] == spell_id for instance in current):
        raise ValueError('Choose which casting to keep before applying the spell again')
    group = effects[0].get('exclusiveGroup')
    if group and any(catalog[instance['spellId']][0].get('exclusiveGroup') == group
                     for instance in current if instance['spellId'] != spell_id):
        raise ValueError('Only one spell from this exclusion group can be active at a time')
    if item_instance_id is None and any(e['operation'] in ('equipment-enhancement', 'weapon-alignment')
                                        for e in effects):
        raise ValueError('Name the equipment instance this spell targets')
    allowed = set(effects[0].get('countersAndDispels', ()))
    opposed = set(opposed_spell_ids)
    if not opposed <= allowed:
        raise ValueError('The spell does not dispel the selected effect')
    if opposed.intersection(instance['spellId'] for instance in current):
        return [instance for instance in current if instance['spellId'] not in opposed]
    duration = effects[0]['duration']
    if duration.get('kind') == 'instantaneous':
        # Instantaneous casts leave no lingering instance; their delivery is
        # caller-adjudicated (poison ticks, contagion infection, curse removal).
        return current
    if duration.get('kind') == 'permanent':
        # Permanent until removed: the instance never expires on its own.
        permanent = True
        amount = None
    else:
        permanent = False
        amount = duration.get('amount') or duration['perCasterLevel'] * caster_level
        if cast_plan is not None:
            if cast_plan['spellId'] != spell_id:
                raise ValueError('Cast plan does not match spell')
            amount *= cast_plan['transforms'].get('durationMultiplier', 1)
    rolled = {}
    for effect in effects:
        dice = (effect.get('amount') or {}).get('dice') if isinstance(effect.get('amount'), dict) else None
        if not dice:
            continue
        key = effect.get('rollGroup') or effect['id']
        if key in rolled:
            continue
        count, sides = map(int, dice.split('d'))
        for _ in range(count):
            result = roll_die(sides)
            if type(result) is not int or not 1 <= result <= sides:
                raise ValueError('Die roll out of range')
            rolled[key] = rolled.get(key, 0) + result
    for effect in effects:
        if effect.get('choiceKind') == 'spell-selection':
            selected = (choices or {}).get('selectedSpells')
            if (not isinstance(selected, list) or not selected
                    or not all(isinstance(s, str) and s.strip() for s in selected)
                    or len(set(selected)) != len(selected)):
                raise ValueError('Select the spells this immunity wards against')
            allowance = caster_level // 4
            if allowance < 1 or len(selected) > allowance:
                raise ValueError(f'Caster level {caster_level} wards {max(allowance, 0)} spells')
            continue
        fields = effect.get('choiceFields') or ()
        if not fields:
            continue
        provided = {key: (choices or {}).get(key) for key in fields}
        when = effect.get('choiceRequiredWhen') or {}
        missing = [key for key in fields
                   if all((choices or {}).get(other) == value
                          for other, value in when.get(key, {}).items())
                   and (not isinstance(provided[key], str) or not provided[key].strip())]
        if effect.get('allAttacksBonus') and provided.get('mode') == 'all':
            missing = [key for key in missing if key != 'naturalAttackId']
        for key, allowed_values in (effect.get('choiceValues') or {}).items():
            if provided.get(key) is not None and provided[key] not in allowed_values:
                raise ValueError(f"Choice '{key}' must be one of: {allowed_values}")
        if missing:
            raise ValueError(f"Confirm this spell's choices: {missing}")
    pools = {}
    for effect in effects:
        if effect['operation'] != 'temporary-hp':
            continue
        pool_amount = effect.get('amount', 0)
        if 'dice' in effect:
            count, sides = map(int, effect['dice'].split('d'))
            for _ in range(count):
                result = roll_die(sides)
                if type(result) is not int or not 1 <= result <= sides:
                    raise ValueError('Die roll out of range')
                pool_amount += result
        if 'casterLevelBonusMax' in effect:
            steps = effect.get('casterLevelSteps', 1)
            pool_amount += min(caster_level // steps, effect['casterLevelBonusMax'])
        # Uncapped per-caster-level pool (e.g. divine power: 1 temp HP/CL, no stated cap).
        if 'perCasterLevel' in effect:
            pool_amount += effect['perCasterLevel'] * caster_level
        pools[effect['id']] = pool_amount
    expiry = ({'expiry': {'kind': 'permanent'}} if permanent else
              {'expiry': expiry_at(now, duration['unit'], amount)} if isinstance(now, dict) else
              {'expiry': {'kind': 'rounds', 'round': now + SECONDS[duration['unit']] // SECONDS['round'] * amount}})
    one_shots = [dict(effectId=effect['id'], scope=effect['scope'],
                      scopeChoices=list(effect.get('scopeChoices') or ()),
                      bonus=effect['bonus'], bonusType=effect['bonusType'],
                      endsSpellWhenUsed=bool(effect.get('endsSpellWhenUsed')), used=False)
                 for effect in effects if effect['operation'] == 'one-shot']
    return current + [dict(spellId=spell_id, casterLevel=caster_level, temporaryHp=pools,
                           rolled=dict(rolled), oneShots=one_shots,
                           itemInstanceId=item_instance_id,
                           choices=dict(choices or {}), **expiry)]


def consume_temporary_hp(instance, effects, effect_id, damage):
    """Consume one chosen pool. Return (updated instance or None, remaining damage)."""
    if type(damage) is not int or damage < 0:
        raise ValueError('Expected nonnegative integer damage')
    effect = next(e for e in effects if e['id'] == effect_id and e['operation'] == 'temporary-hp')
    pools = instance['temporaryHp'].copy()
    absorbed = min(pools[effect_id], damage)
    pools[effect_id] -= absorbed
    if not pools[effect_id] and effect.get('endsWhenPoolDepleted'):
        return None, damage - absorbed
    return dict(instance, temporaryHp=pools), damage - absorbed


def one_shot_available(instances, now):
    """Armed, unused one-shot grants on active casts, for the caller's UI."""
    grants = []
    for instance in active_spells(instances, now):
        for pending in instance.get('oneShots') or ():
            if not pending['used']:
                grants.append(dict(spellId=instance['spellId'], effectId=pending['effectId'],
                                   scope=pending['scope'],
                                   scopeChoices=list(pending['scopeChoices']),
                                   bonus=pending['bonus'], bonusType=pending['bonusType']))
    return grants


def consume_one_shot(instances, now, spell_id, *, choice=None):
    """Consume an armed one-shot grant. Return (instances, consumed grant).

    Guidance-style grants carry scopeChoices the caller must pick before the
    roll; a consumed grant ends its own spell when the effect says so ("until
    discharged"). The consumed bonus is caller-threaded into the roll it
    applies to; it is never a standing sheet modifier.
    """
    current = active_spells(instances, now)
    instance = next((i for i in current if i['spellId'] == spell_id), None)
    if instance is None:
        raise ValueError(f'No active {spell_id} effect to discharge')
    pending = next((o for o in instance.get('oneShots') or () if not o['used']), None)
    if pending is None:
        raise ValueError(f'{spell_id} has no unused one-shot effect')
    if pending['scopeChoices']:
        if choice is None:
            raise ValueError('Choose which roll this bonus applies to')
        if choice not in pending['scopeChoices']:
            raise ValueError(f'This bonus does not apply to a {choice} roll')
    consumed = dict(spellId=spell_id, effectId=pending['effectId'], scope=pending['scope'],
                    choice=choice, bonus=pending['bonus'], bonusType=pending['bonusType'])
    if pending['endsSpellWhenUsed']:
        # "Until discharged": the cast ends the moment its bonus is used.
        return [i for i in instances if i is not instance], consumed
    one_shots = [dict(o, used=True) if o['effectId'] == pending['effectId'] else o
                 for o in instance['oneShots']]
    return [dict(i, oneShots=one_shots) if i is instance else i for i in instances], consumed


def current_temporary_hp(instances, now):
    """Current remaining temporary-HP pools across active casts, for the sheet."""
    return sum(sum(instance.get('temporaryHp', {}).values())
               for instance in active_spells(instances, now))


def constitution_hp_delta(old_score, new_score, hit_dice):
    """Apply to both current and maximum HP, never to temporary HP pools."""
    return (ability_modifier(new_score) - ability_modifier(old_score)) * hit_dice


def active_effects(instances, catalog, now):
    """Adapt persisted spell instances to the sheet resolver input contract."""
    return [(effect, {'casterLevel': instance['casterLevel'],
                      'itemInstanceId': instance.get('itemInstanceId'),
                      **instance.get('choices', {})})
            for instance in active_spells(instances, now)
            for effect in catalog[instance['spellId']]]


def movement_speed(base_speed, instances, other_enhancement=0):
    """Resolve one existing movement mode; enhancement bonuses do not stack."""
    best = other_enhancement
    for effect, _ in instances:
        if effect['operation'] == 'movement-enhancement' and base_speed > 0:
            best = max(best, min(effect['amountFt'], base_speed * (effect['maxSpeedMultiplier'] - 1)))
    return base_speed + best if base_speed > 0 else 0


def opportunity_attack_limit(dexterity_modifier, flat_footed, instances):
    """Return the per-round allowance, not attacks already spent.

    A flat-footed character can't make attacks of opportunity (COMBAT
    INITIATIVE & SURPRISE.txt, Flat-Footed); an effect must state
    `allowedWhileFlatFooted` explicitly to override the rule.
    """
    eligible = [e for e, _ in instances if e['operation'] == 'opportunity-attacks']
    if flat_footed and not any(e.get('allowedWhileFlatFooted') for e in eligible):
        return 0
    return 1 + (max(0, dexterity_modifier) if any(e.get('extraFrom') == 'positive-dexterity-modifier'
                                               for e in eligible) else 0)


def full_attack_extra_attacks(instances, *, full_attack, held_weapon, other_noncumulative=0):
    """Return additional attacks at full BAB, not additional actions."""
    if not full_attack or not held_weapon:
        return 0
    return max([other_noncumulative] + [effect['amount'] for effect, _ in instances
                                       if effect['operation'] == 'extra-full-attack-attack'])


def blocks_effect(instances, *, spell_id=None, effect_tags=(), spell_level=None, sr_applies=True):
    """Check explicit defenses after the caller has identified the incoming effect.

    Spell immunity wards exactly the spells selected at application (selection
    already enforced the 4th/8th-level ceiling, so a selected spell stays
    warded whatever list it comes in from): it is unbeatable spell resistance,
    so it never blocks a spell for which spell resistance does not apply (pass
    sr_applies=False for those). A globe excludes incoming effects by spell
    level regardless of spell resistance; the caller supplies the incoming
    spell's level using the level appropriate to its caster.
    """
    for e, params in instances:
        if (e['operation'] == 'spell-defense' and e.get('negatesSpellId') == spell_id
                or e['operation'] == 'immunity' and e.get('effectTag') in effect_tags):
            return True
        if (e['operation'] == 'spell-immunity' and sr_applies
                and spell_id in (params.get('selectedSpells') or [])):
            return True
        if (e['operation'] == 'globe-invulnerability' and spell_level is not None
                and e['spellLevelMax'] >= spell_level):
            return True
    return False


def dispel_spell_instance(instances, now, spell_id):
    """Remove one active spell instance (remove curse, break enchantment).

    Returns (updated instances, removed). The removal check itself is the
    caller's: remove curse dispels bestow curse outright, break enchantment
    adjudicates its caster level check through break_enchantment().
    """
    target = next((i for i in active_spells(instances, now) if i['spellId'] == spell_id), None)
    if target is None:
        return list(instances), False
    out = list(instances)
    out.remove(target)
    return out, True


def break_enchantment(core, instances, now, *, target_spell_id, check_total):
    """Break Enchantment against one active effect: caster level check (1d20
    plus caster level, maximum +15 -- the caller caps the level bonus) against
    DC 11 + the effect's caster level; a cursed item's DC is 25. A spell that
    dispel magic cannot dispel is freed only while it is 5th level or lower."""
    if type(check_total) is not int or check_total < 1:
        raise ValueError('Expected a positive break enchantment check total')
    row = next(e for e in core['effects']['spellEffectsBySpellId']['break-enchantment']
               if e['operation'] == 'break-enchantment')
    target = next((i for i in active_spells(instances, now) if i['spellId'] == target_spell_id), None)
    if target is None:
        raise ValueError(f'No active {target_spell_id} to free')
    target_rows = core['effects']['spellEffectsBySpellId'].get(target_spell_id, ())
    spell = next(s for s in core['magic']['spells'] if s['id'] == target_spell_id)
    level = min(entry['level'] for entry in spell['lists'])
    if any(r.get('cannotBeDispelled') for r in target_rows) and level > row['nondispellableSpellMaxLevel']:
        return list(instances), False
    if check_total < row['dcBase'] + target['casterLevel']:
        return list(instances), False
    out, removed = dispel_spell_instance(instances, now, target_spell_id)
    return out, removed
