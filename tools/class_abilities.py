"""Class-ability sheet numbers, feature snapshots, and adjudication rows.

Class abilities are typed at the target level, but their arithmetic splits three
ways: table ladders the progression rows already carry (monk/defender AC bonus,
monk speed), per-level typed rows (sneak-attack dice, dragon-disciple boosts),
and fixed prose formulas with canon semantics (divine grace, dark blessing,
diamond soul). This module interprets all three and follows the contract in
effects.applicationPolicy: deterministic recipient sheet numbers become modifier
effects the sheet resolver consumes; everything situational becomes an
adjudication row carrying its own condition text. Fail-closed throughout: an
ability whose anchor is missing raises instead of guessing.
"""
import re

try:
    from .alignment import class_alignment_status
except ImportError:  # direct (non-package) imports in sandboxed test runs
    from alignment import class_alignment_status

_SAVE_KEYS = ('fort', 'ref', 'will')


def _class(core, class_id):
    return next(record for record in core['progression']['classes'] if record['id'] == class_id)


def _extension(core, class_id):
    return next((record for record in core['progression']['classes']
                 if record['type'] == 'epic' and record.get('extends') == class_id), None)


def progression_row(core, class_id, level):
    """The class's progression row at a level, epic extension rows included."""
    record = _class(core, class_id)
    rows = [row for row in record['progression'] if row['level'] == level]
    if not rows:
        extension = _extension(core, class_id)
        if extension is not None:
            rows = [row for row in extension['progression'] if row['level'] == level]
    if len(rows) != 1:
        raise ValueError(f'Expected one progression row for {class_id} level {level}; found {len(rows)}')
    return rows[0]


def gained_abilities(core, class_levels):
    """(classId, ability) for every ability the recorded class levels have reached."""
    result = []
    for class_id, level in sorted(class_levels.items()):
        for ability in _class(core, class_id)['abilities']:
            gained = ability.get('gainedLevel')
            if gained is None or gained <= level:
                result.append((class_id, ability))
    return result


def _condition_level(effect):
    """Parse 'class level N' row conditions from typed ladder rows; None otherwise."""
    condition = effect.get('condition')
    if isinstance(condition, str):
        text = condition.casefold().removeprefix('class level').strip()
        if text.isdigit():
            return int(text)
    return None


def _row_at(effects, level):
    """The typed ladder row at the highest level not above `level` (absolute ladders)."""
    best = None
    for effect in effects:
        marker = _condition_level(effect)
        if marker is not None and marker <= level and (best is None or marker > best[0]):
            best = (marker, effect)
    return None if best is None else best[1]


def _rows_through(effects, level):
    """Every typed ladder row whose level is not above `level` (cumulative ladders)."""
    return [effect for effect in effects
            if _condition_level(effect) is not None and _condition_level(effect) <= level]


def _modifier(stat_id, amount, *, bonus_type=None, stacking=None, **qualifiers):
    effect = dict(id='class-ability:' + stat_id + ':' + str(amount), operation='modifier',
                  statId=stat_id, amount=amount, bonusType=bonus_type,
                  stacking=stacking or ('highest-same-type' if bonus_type else 'sum'))
    effect.update(qualifiers)
    return effect


def _gated_unarmored(worn_armor_categories, worn_shield, load_band):
    """Monk gate: any armor, any shield, or a medium/heavy load turns it off."""
    return (not worn_armor_categories and not worn_shield
            and load_band not in ('medium', 'heavy'))


def _barbarian_speed_allowed(worn_armor_categories, load_band):
    return not ('heavy' in worn_armor_categories or load_band == 'heavy')


def _ability_stat_key(name):
    return {'strength': 'str', 'dexterity': 'dex', 'constitution': 'con',
            'intelligence': 'int', 'wisdom': 'wis', 'charisma': 'cha'}.get((name or '').casefold(), (name or '').casefold())


def class_sheet_modifiers(core, class_levels, *, ability_mod=None, worn_armor_categories=(),
                          worn_shield=False, load_band=None, fallen_class_ids=(), alignment_id=None,
                          raging=False, bardic_song=None, defensive_stance=False):
    """Deterministic class-ability sheet numbers.

    Returns (effects, senses): effects are modifier/operation dicts for the sheet's
    effect stream; senses aggregates darkvision/blindsense/low-light grants. The
    caller supplies the derived state the gates need; a gate whose facts are absent
    (load_band None) treats the character as unencumbered, matching a caller that
    did not track load.
    """
    ability_mod = ability_mod or {}
    effects, senses = [], {}
    # Classes locked behind atonement contribute nothing (proficiencies stay
    # with the caller); suppressed ethos prestige classes restore automatically.
    excluded = set(fallen_class_ids or ())
    if alignment_id is not None:
        for key, rule in core['mechanics']['alignmentConsequencesByClassId'].items():
            if (rule['featurePolicy'] == 'suppress-class-abilities' and key in class_levels
                    and class_alignment_status(core, key, alignment_id) == 'ineligible'):
                excluded.add(key)
    class_levels = {key: level for key, level in class_levels.items() if key not in excluded}
    if class_levels.get('druid', 0):
        ability = next(a for a in _class(core, 'druid')['abilities'] if a['id'] == 'nature-sense')
        for effect in ability['effects']:
            target = effect.get('target') or {}
            if target.get('type') == 'skill':
                key = target['skillId'] + (':' + target['specialty'].replace(' ', '-') if target.get('specialty') else '')
                effects.append(_modifier('skill:' + key, effect['amount']))
    monk_level = class_levels.get('monk', 0)
    monk_unarmored = _gated_unarmored(worn_armor_categories, worn_shield, load_band)
    if monk_level:
        row = progression_row(core, 'monk', monk_level)
        if monk_unarmored:
            wisdom = ability_mod.get('wis') or 0
            if wisdom > 0 or row.get('acBonus'):
                amount = max(0, wisdom) + (row.get('acBonus') or 0)
                if amount:
                    effects.append(_modifier('ac', amount, stacking='sum'))
            speed_bonus = row.get('speedBonus') or 0
            if speed_bonus:
                effects.append(_modifier('speed:land', speed_bonus))
    barbarian_level = class_levels.get('barbarian', 0)
    if barbarian_level and _barbarian_speed_allowed(worn_armor_categories, load_band):
        ability = next(a for a in _class(core, 'barbarian')['abilities'] if a['id'] == 'fast-movement')
        amount = next((e.get('amount') for e in ability['effects']
                       if (e.get('target') or {}).get('type') == 'speed' and e.get('amount')), None)
        if amount is None:
            raise ValueError('Barbarian fast movement has no typed speed amount')
        effects.append(_modifier('speed:land', amount))
    effects.extend(rage_sheet_effects(core, class_levels, raging=raging,
                                      alignment_id=alignment_id,
                                      fallen_class_ids=fallen_class_ids))
    effects.extend(bardic_song_effects(core, class_levels, song=bardic_song))
    effects.extend(defensive_stance_sheet_effects(core, class_levels,
                                                  stance=defensive_stance,
                                                  ability_mod=ability_mod))
    defender_level = class_levels.get('dwarven-defender', 0)
    if defender_level:
        row = progression_row(core, 'dwarven-defender', defender_level)
        if row.get('acBonus'):
            effects.append(_modifier('ac', row['acBonus'], bonus_type='dodge'))
    paladin_level = class_levels.get('paladin', 0)
    charisma = ability_mod.get('cha') or 0
    if paladin_level >= next(a['gainedLevel'] for a in _class(core, 'paladin')['abilities']
                             if a['id'] == 'divine-grace') and charisma > 0:
        effects.extend(_modifier('save:' + key, charisma) for key in _SAVE_KEYS)
    blackguard_level = class_levels.get('blackguard', 0)
    if blackguard_level >= next(a['gainedLevel'] for a in _class(core, 'blackguard')['abilities']
                                if a['id'] == 'dark-blessing') and charisma > 0:
        effects.extend(_modifier('save:' + key, charisma) for key in _SAVE_KEYS)
    if monk_level >= next(a['gainedLevel'] for a in _class(core, 'monk')['abilities']
                          if a['id'] == 'diamond-soul'):
        effects.append(dict(id='class-ability:diamond-soul', operation='spell-resistance',
                            amount=10 + monk_level))
    perfect_self = next(a for a in _class(core, 'monk')['abilities'] if a['id'] == 'perfect-self')
    if monk_level >= perfect_self['gainedLevel']:
        if 'forevermore treated as an outsider' not in perfect_self['description'] \
                or 'damage reduction 10/magic' not in perfect_self['description']:
            raise ValueError('Perfect self source changed: the type-shift or DR line drifted')
        # The prose scopes the type shift to "spells and magical effects" and
        # keeps the revival rules of the previous type; no subtype is stated
        # and none is invented.
        effects.append(dict(
            id='class-ability:perfect-self', operation='creature-type-override',
            typeId='outsider', appliesTo='spells and magical effects',
            revival='can still be brought back from the dead as if she were a member of '
                    'her previous creature type'))
        effects.append(dict(id='class-ability:perfect-self-dr', operation='damage-reduction',
                            amount=10, bypassAnyOf=[['magic']]))
    still_mind = next((a for a in _class(core, 'monk')['abilities'] if a['id'] == 'still-mind'), None)
    if still_mind is not None and monk_level >= (still_mind.get('gainedLevel') or 3):
        for effect in still_mind.get('effects') or ():
            if effect.get('amount') and 'enchantment' in (effect.get('condition') or '').casefold():
                effects.append(_modifier('save:will', effect['amount'],
                                         requires={'saveAgainst': 'school:enchantment'}))
    duelist_level = class_levels.get('duelist', 0)
    if duelist_level:
        ability = next(a for a in _class(core, 'duelist')['abilities'] if a['id'] == 'improved-reaction')
        row = _row_at(ability['effects'], duelist_level)
        if row is None and duelist_level >= (ability.get('gainedLevel') or 0):
            # Single-grant abilities carry the amount without a ladder condition.
            row = next((e for e in ability['effects'] if e.get('amount')), None)
        if row is not None and row.get('amount'):
            effects.append(_modifier('initiative', row['amount']))
    disciple_level = class_levels.get('dragon-disciple', 0)
    if disciple_level:
        boosts = next(a for a in _class(core, 'dragon-disciple')['abilities'] if a['id'] == 'ability-boost')
        totals = {}
        for row in _rows_through(boosts['effects'], disciple_level):
            if row.get('amount'):
                key = _ability_stat_key(row.get('stat'))
                totals[key] = totals.get(key, 0) + row['amount']
        for key, amount in sorted(totals.items()):
            effects.append(_modifier('ability:' + key, amount))
        armor = next(a for a in _class(core, 'dragon-disciple')['abilities']
                     if a['id'] == 'natural-armor-increase')
        row = _row_at(armor['effects'], disciple_level)
        if row is not None and row.get('amount'):
            effects.append(_modifier('natural-armor', row['amount'], bonus_type='natural-armor'))
        if disciple_level >= next(a['gainedLevel'] for a in _class(core, 'dragon-disciple')['abilities']
                                  if a['id'] == 'dragon-apotheosis'):
            apotheosis = next(a for a in _class(core, 'dragon-disciple')['abilities']
                              if a['id'] == 'dragon-apotheosis')
            for effect in apotheosis['effects']:
                target = effect.get('target') or {}
                if target.get('type') == 'ability-score' and effect.get('amount'):
                    effects.append(_modifier('ability:' + _ability_stat_key(effect.get('stat')), effect['amount']))
                if target.get('type') == 'armor-class' and effect.get('amount'):
                    effects.append(_modifier('natural-armor', effect['amount'], bonus_type='natural-armor'))
            senses['lowLightVision'] = True
        blindsense = next((a for a in _class(core, 'dragon-disciple')['abilities'] if a['id'] == 'blindsense'), None)
        if blindsense is not None:
            amounts = [(effect.get('amount') or 0) for effect in blindsense['effects']
                       if (effect.get('target') or {}).get('type') == 'sense']
            if amounts:
                senses['blindsenseFt'] = max(amounts)
    return effects, senses


_SAVE_TAG_MAP = (
    ('poison', ('poison',)),
    ('spells and spell-like effects', ('spell', 'spell-like-ability')),
    ('spell-like effects', ('spell-like-ability',)),
)


def _save_against_tags(against):
    text = (against or '').casefold()
    for needle, tags in _SAVE_TAG_MAP:
        if needle in text:
            return tags
    if 'enchantment' in text:
        return ('school:enchantment',)
    if 'fear' in text:
        return ('fear',)
    return None


def racial_sheet_modifiers(core, race_id):
    """Racial-trait sheet numbers that are unconditional or context-gated modifiers.

    Deterministic traits become modifier effects (halfling +1 all saves; the
    established saveAgainst vocabulary fires dwarf poison/spell saves when save
    resolution supplies the context). Conditions outside the sheet's context
    vocabulary become situational rows instead of silent modifiers.
    """
    race = next(record for record in core['progression']['races'] if record['id'] == race_id)
    own = race['own']
    effects, rows = [], []
    for trait in own.get('saveBonuses') or ():
        tags = _save_against_tags(trait.get('against'))
        amount = trait.get('amount') or 0
        if not amount:
            continue
        if trait.get('against') in (None, '', 'all'):
            for key in _SAVE_KEYS:
                effects.append(_modifier('save:' + key, amount, bonus_type=trait.get('bonusType')))
        elif tags:
            for tag in tags:
                if tag.startswith('school:'):
                    rows.append(dict(sourceId='race:' + race_id + ':save', stat='saves',
                                     amount=amount, bonusType=trait.get('bonusType'),
                                     condition=trait.get('raw')))
                else:
                    for key in _SAVE_KEYS:
                        effects.append(_modifier('save:' + key, amount, bonus_type=trait.get('bonusType'),
                                                 requires={'saveAgainst': tag}))
        else:
            rows.append(dict(sourceId='race:' + race_id + ':save', stat='saves', amount=amount,
                             bonusType=trait.get('bonusType'), condition=trait.get('raw')))
    for trait in own.get('acBonuses') or ():
        if trait.get('sizeModifier') or trait.get('bonusType') == 'size':
            continue
        amount = trait.get('amount') or 0
        if not amount:
            continue
        against = (trait.get('against') or '').casefold()
        if 'giant' in against:
            effects.append(_modifier('ac', amount, bonus_type=trait.get('bonusType'),
                                     requires={'attackerCreatureType': 'giant'}))
        elif not against and trait.get('target') == 'Armor Class':
            # An unconditional typed bonus (the githzerai's inertial armor,
            # +4 armor) applies to the sheet; the bonus type's stacking rule
            # sets it against worn armor.
            effects.append(_modifier('ac', amount, bonus_type=trait.get('bonusType')))
        else:
            rows.append(dict(sourceId='race:' + race_id + ':ac', stat='armor class', amount=amount,
                             bonusType=trait.get('bonusType'), condition=trait.get('against')))
    for trait in own.get('abilityCheckBonuses') or ():
        rows.append(dict(sourceId='race:' + race_id + ':ability-check', stat='ability checks',
                         amount=trait.get('amount') or 0, bonusType=trait.get('bonusType'),
                         condition=trait.get('raw') or trait.get('target') or trait.get('against')))
    for trait in own.get('dcBonuses') or ():
        rows.append(dict(sourceId='race:' + race_id + ':dc', stat='spell save DC',
                         amount=trait.get('amount') or 0, bonusType=None,
                         condition=trait.get('appliesTo') or trait.get('raw')))
    for trait in own.get('attackBonuses') or ():
        if trait.get('sizeModifier') or trait.get('bonusType') == 'size':
            continue
        if trait.get('against') in (None, '', 'size') and not trait.get('target'):
            continue
        rows.append(dict(sourceId='race:' + race_id + ':attack', stat='attack rolls',
                         amount=trait.get('amount') or 0, bonusType=trait.get('bonusType'),
                         condition=trait.get('target') or trait.get('against')))
    darkvision = (own.get('darkvisionFeet') or 0)
    senses = {}
    if darkvision:
        senses['darkvisionFt'] = darkvision
    if own.get('lowLightVision'):
        senses['lowLightVision'] = True
    return effects, senses, rows


def situational_rows(core, history, race_id=None):
    """Conditional class-ability grants as adjudication rows, race traits included.

    Ladder rows keyed 'class level N' are level arithmetic, not situational, so
    they are skipped; every other typed condition (and gate) becomes a row the
    caller and DM can see, with the source excerpt attached.
    """
    class_levels = history.get('classLevels', {}) if isinstance(history, dict) else {}
    rows = []
    for class_id, ability in gained_abilities(core, class_levels):
        for effect in ability.get('effects') or ():
            condition = effect.get('condition')
            if condition is not None and _condition_level(effect) is not None:
                continue
            target = (effect.get('target') or {}).get('type')
            if condition is None and not effect.get('gates'):
                continue
            if condition is None and target in ('proficiency', 'feature'):
                continue
            rows.append(dict(sourceId=f'{class_id}:{ability["id"]}', stat=effect.get('stat'),
                             amount=effect.get('amount'), bonusType=effect.get('bonusType'),
                             condition=condition or ' / '.join(
                                 gate.get('raw') or str(gate.get('value')) for gate in effect['gates']),
                             abilityType=ability.get('abilityType'), excerpt=effect.get('excerpt')))
    if race_id:
        _, _, racial_rows = racial_sheet_modifiers(core, race_id)
        rows.extend(racial_rows)
    return rows


def sneak_attack_dice(core, class_levels):
    """Total sneak-attack dice; dice stack across classes (MULTICLASS CHARACTERS.txt)."""
    total = 0
    for class_id, ability in gained_abilities(core, class_levels):
        if ability['id'] != 'sneak-attack':
            continue
        row = _row_at([e for e in ability['effects'] if e.get('dice')], class_levels[class_id])
        if row is not None:
            total += (row['dice'].get('count') or 0)
    return total


def rage_uses_per_day(core, class_levels, *, alignment_id=None):
    """Rage uses per day at the recorded barbarian level, from the usage table.

    A barbarian whose live alignment is lawful has lost rage (lose-rage-only
    policy); uses return to the table automatically once the alignment is
    non-lawful again.
    """
    if (alignment_id is not None and class_levels.get('barbarian')
            and core['mechanics']['alignmentConsequencesByClassId']['barbarian']['featurePolicy'] == 'lose-rage-only'
            and class_alignment_status(core, 'barbarian', alignment_id) == 'ineligible'):
        return 0
    for class_id, ability in gained_abilities(core, class_levels):
        if ability['id'] != 'rage':
            continue
        ladder = next((limit.get('byLevel') for limit in (ability.get('usage') or {}).get('limits', ())
                       if limit.get('per') == 'day' and limit.get('byLevel')), None)
        if ladder:
            return max(entry['count'] for entry in ladder if entry['level'] <= class_levels[class_id])
    return None


def favored_enemy_count(class_levels):
    """1st level plus one more per five ranger levels (ranger table)."""
    level = class_levels.get('ranger', 0)
    return 1 + level // 5 if level else 0


_RAGE_MISSING = object()


def _rage_amount(rows, type_, key=None, value=None, default=_RAGE_MISSING):
    """The typed rage row amount for one target shape; default when absent."""
    for row in rows:
        target = row.get('target') or {}
        if target.get('type') != type_ or (key is not None and target.get(key) != value):
            continue
        return row.get('amount')
    if default is _RAGE_MISSING:
        raise ValueError(f'Rage row missing for target {type_}' + (f' {key}={value}' if key else ''))
    return default


def rage_profile(core, class_levels, *, ability_mod=None, alignment_id=None, fallen_class_ids=()):
    """Typed rage summary for the recorded barbarian level; None without rage.

    Tier bonuses come from the rage ability's Raging rows, overridden by the
    greater-rage and mighty-rage set-rows once their levels are reached;
    indomitable will adds an untyped enchantment-save bonus at 14th. Duration
    and the per-level hit points follow the newly improved Constitution
    modifier when the caller supplies base ability modifiers.
    """
    fallen = set(fallen_class_ids or ())
    level = 0 if 'barbarian' in fallen else class_levels.get('barbarian', 0)
    abilities = {ability['id']: ability for ability in _class(core, 'barbarian')['abilities']}
    rage = abilities['rage']
    if level < (rage.get('gainedLevel') or 1):
        return None
    tier = {}
    for ability_id in ('rage', 'greater-rage', 'mighty-rage'):
        rows = [entry for entry in (abilities.get(ability_id) or {}).get('effects') or ()
                if entry.get('state') == 'Raging']
        if not rows or level < (abilities[ability_id].get('gainedLevel') or 1):
            continue
        for key, type_, key_, value in (('strength', 'ability-score', 'ability', 'Str'),
                                        ('constitution', 'ability-score', 'ability', 'Con'),
                                        ('will', 'save', 'save', 'will'),
                                        ('ac', 'armor-class', None, None)):
            amount = _rage_amount(rows, type_, key_, value, default=None)
            if amount is not None:
                tier[key] = amount
    missing = {'strength', 'constitution', 'will', 'ac'} - tier.keys()
    if missing:
        raise ValueError(f'Barbarian rage is missing typed rows: {sorted(missing)}')
    indomitable = abilities.get('indomitable-will') or {}
    will_enchantment = 0
    if (indomitable.get('effects') or []) and level >= (indomitable.get('gainedLevel') or level + 1):
        will_enchantment = _rage_amount(indomitable['effects'], 'save', 'save', 'will')
    con_bonus = tier['constitution']
    con_improvement = con_bonus // 2
    uses_per_day = rage_uses_per_day(
        core, {key: value for key, value in class_levels.items() if key not in fallen},
        alignment_id=alignment_id) or 0
    tireless = (abilities.get('tireless-rage') or {}).get('gainedLevel') or 17
    duration_row = next((entry for entry in rage['effects'] if entry.get('stat') == 'Rage Duration'), None)
    profile = dict(
        strengthBonus=tier['strength'],
        constitutionBonus=con_bonus,
        willMoraleBonus=tier['will'],
        acPenalty=tier['ac'],
        willVsEnchantmentBonus=will_enchantment,
        hitPointsPerLevel=con_improvement,
        improvedConstitutionModifier=None,
        durationRounds=None,
        durationFormula=duration_row['display'] if duration_row else None,
        usesPerDay=uses_per_day,
        fatiguesAfterRage=level < tireless,
        entry=rage.get('entry'),
        restrictions=rage.get('restrictions'),
        featRestrictions=rage.get('featRestrictions'),
    )
    if ability_mod is not None:
        profile['improvedConstitutionModifier'] = (ability_mod.get('con') or 0) + con_improvement
        profile['durationRounds'] = 3 + profile['improvedConstitutionModifier']
    return profile


def rage_sheet_effects(core, class_levels, *, raging=False, ability_mod=None,
                       alignment_id=None, fallen_class_ids=()):
    """Effect-stream modifiers for an active barbarian rage (none otherwise).

    Strength/Constitution bonuses are untyped so derived stats recompute
    attack, Fortitude and hit-point math from the improved scores; the Will
    bonus is morale and the Armor Class penalty is untyped. Indomitable will's
    enchantment bonus rides the saveAgainst context vocabulary. A barbarian
    whose live alignment is lawful has lost rage entirely (lose-rage-only
    policy), so zero uses per day suppresses the modifiers.
    """
    if not raging:
        return []
    level = 0 if 'barbarian' in set(fallen_class_ids or ()) else class_levels.get('barbarian', 0)
    profile = rage_profile(core, class_levels, ability_mod=ability_mod,
                           alignment_id=alignment_id, fallen_class_ids=fallen_class_ids)
    if profile is None or not profile['usesPerDay']:
        return []
    effects = [
        _modifier('ability:str', profile['strengthBonus']),
        _modifier('ability:con', profile['constitutionBonus']),
        _modifier('save:will', profile['willMoraleBonus'], bonus_type='morale'),
        _modifier('ac', profile['acPenalty']),
    ]
    if profile['hitPointsPerLevel']:
        # The improved Constitution raises hit points by this amount per level
        # while the rage lasts; the sheet reports it as a temporary maximum.
        effects.append(dict(operation='temporary-max-hit-points', statId='max-hp',
                            amount=profile['hitPointsPerLevel'] * level,
                            perLevel=profile['hitPointsPerLevel']))
    if profile['willVsEnchantmentBonus']:
        effects.append(_modifier('save:will', profile['willVsEnchantmentBonus'],
                                 requires={'saveAgainst': 'school:enchantment'}))
    return effects


def rage_blocked_skill_ids(core):
    """Skill ids unusable while raging, from the rage restrictions and skill keys."""
    rage = next(ability for ability in _class(core, 'barbarian')['abilities'] if ability['id'] == 'rage')
    restrictions = rage['restrictions']
    blocked_keys = {key.casefold() for key in restrictions['blockedSkillAbilityKeys']}
    allowed = set(restrictions['allowedSkillIds'])
    blocked = set(restrictions['blockedSkillIds'])
    return sorted(blocked | {skill['id'] for skill in core['skills']['skills']
                             if (skill.get('keyAbility') or '').casefold() in blocked_keys
                             and skill['id'] not in allowed})


def rage_blocked_feat_ids(core, feat_ids):
    """Which of the caller's owned feats are unusable while raging."""
    rage = next(ability for ability in _class(core, 'barbarian')['abilities'] if ability['id'] == 'rage')
    restrictions = rage['featRestrictions']
    blocked_categories = set(restrictions['blockedFeatCategoryIds'])
    blocked = set(restrictions['blockedFeatIds'])
    blocked |= {key for key, feat in core['feats']['byId'].items()
                if blocked_categories & set(feat.get('categoryIds') or [])}
    return sorted(blocked & set(feat_ids))


def _stance_amount(rows, stat, direction='bonus'):
    row = next(e for e in rows if e['stat'] == stat and e.get('direction') == direction
               and e.get('condition') == 'defensive stance')
    return row['amount']


def defensive_stance_profile(core, class_levels, *, ability_mod=None):
    """Typed defensive-stance summary for the recorded defender level; None without.

    Mirrors rage_profile: the stance rows carry condition 'defensive stance' and
    the winded -2 Strength row is the post-stance penalty. Uses per day come
    from the typed entries ladder; the duration follows the newly improved
    Constitution modifier when the caller supplies base ability modifiers.
    """
    defender = _class(core, 'dwarven-defender')
    abilities = {ability['id']: ability for ability in defender['abilities']}
    stance = abilities['defensive-stance']
    level = class_levels.get('dwarven-defender', 0)
    if level < (stance.get('gainedLevel') or 1):
        return None
    rows = stance['effects']
    entries = stance.get('entries') or {}
    ladder = {int(per_day): uses for per_day, uses in
              (entries.get('perDayByClassLevel') or {}).items()}
    uses_per_day = max((uses for onset, uses in ladder.items() if onset <= level), default=0)
    winded = next(e for e in rows if e['stat'] == 'Strength' and e['direction'] == 'penalty')
    hp_row = next(e for e in rows if e['stat'] == 'Hit Points')
    mobile = abilities.get('mobile-defense') or {}
    profile = dict(
        strengthBonus=_stance_amount(rows, 'Strength'),
        constitutionBonus=_stance_amount(rows, 'Constitution'),
        savesResistanceBonus=_stance_amount(rows, 'Saving Throws'),
        acDodgeBonus=_stance_amount(rows, 'Armor Class'),
        hitPointsPerLevel=hp_row['amount'],
        usesPerDay=uses_per_day,
        durationRounds=None,
        durationFormula=entries.get('durationRounds'),
        windedStrengthPenalty=winded['amount'],
        mobileDefense=level >= (mobile.get('gainedLevel') or 8),
        noMovement=bool(entries.get('noMovement')),
        blocksPositionShiftingSkills=bool(entries.get('noPositionShiftingSkills')),
    )
    if ability_mod is not None:
        improved = (ability_mod.get('con') or 0) + profile['constitutionBonus'] // 2
        profile['improvedConstitutionModifier'] = improved
        profile['durationRounds'] = 3 + improved
    return profile


def defensive_stance_sheet_effects(core, class_levels, *, stance=False, ability_mod=None):
    """Effect-stream modifiers for an active defensive stance (none otherwise).

    Strength/Constitution bonuses are untyped so derived stats recompute
    attack, Fortitude and hit-point math from the improved scores; saves are
    resistance and the AC bonus is dodge, per the stance prose. The no-movement
    and position-shifting-skill restrictions stay caller-enforced conditions.
    """
    if not stance:
        return []
    profile = defensive_stance_profile(core, class_levels, ability_mod=ability_mod)
    if profile is None or not profile['usesPerDay']:
        return []
    level = class_levels.get('dwarven-defender', 0)
    return [
        _modifier('ability:str', profile['strengthBonus']),
        _modifier('ability:con', profile['constitutionBonus']),
        *(_modifier('save:' + key, profile['savesResistanceBonus'], bonus_type='resistance')
          for key in _SAVE_KEYS),
        _modifier('ac', profile['acDodgeBonus'], bonus_type='dodge'),
        dict(operation='temporary-max-hit-points', statId='max-hp',
             amount=profile['hitPointsPerLevel'] * level,
             perLevel=profile['hitPointsPerLevel']),
    ]


def epic_take_cap(character_level):
    """The epic feat selections a character could have made, at the general
    rate: one at 21st level and one more every three levels after
    ((level - 18) // 3; zero below 21st). Any per-take stack of an epic feat
    (improved-stunning-fist, improved-favored-enemy, improved-sneak-attack)
    may not exceed this rate; a class whose epic bonus feats arrive faster
    than the general rate (the epic fighter's every two levels) may spend
    those selections on other feats, so the general rate bounds a single
    stacked feat under the standard reading. Canon: EPIC LEVEL HANDBOOK
    progression as recorded in EPIC FEATS.txt's level-21 prerequisite.
    """
    if type(character_level) is not int or isinstance(character_level, bool) or character_level < 1:
        raise ValueError('Character level must be a positive integer')
    return max(0, (character_level - 18) // 3)


def stunning_fist_profile(core, class_levels, *, ability_mod=None, character_level=None,
                          improved_takes=0):
    """Typed Stunning Fist summary from the feat's corpus row; None below 1st.

    Uses per day follow FEATS.txt exactly: a monk attempts one per monk level
    plus one more per four levels in other classes; any other character
    attempts one per four character levels (so zero below 4th — the feat is
    monk-oriented). The DC is 10 + half character level + Wisdom modifier,
    plus 2 per improved-stunning-fist take (the epic feat stacks).
    Declaration happens before the attack roll and the attempt is spent on a
    missed attack; consumption stays caller-tracked like rage uses.
    """
    character_level = sum(class_levels.values()) if character_level is None else character_level
    if character_level < 1:
        return None
    rows = core['effects']['featEffectsByFeatId'].get('stunning-fist') or ()
    row = next((e for e in rows if e['operation'] == 'stunning-attack'), None)
    if row is None:
        raise ValueError('Stunning Fist has no typed stunning-attack row')
    monk = class_levels.get('monk', 0)
    if monk:
        other = character_level - monk
        uses_per_day = monk + other // 4
    else:
        uses_per_day = character_level // 4
    profile = dict(usesPerDay=uses_per_day,
                   saveDcFormula=row['saveDcFormula'],
                   cannotStun=list(row['cannotStun']),
                   declaration=row['declaration'],
                   requiresUnarmedDamage=bool(row['requiresUnarmedDamage']),
                   oncePerRound=bool(row.get('oncePerRound')))
    if improved_takes:
        cap = epic_take_cap(character_level)
        if improved_takes > cap:
            raise ValueError(
                f'improved-stunning-fist takes exceed the epic feat rate: '
                f'{improved_takes} takes need {21 + 3 * (improved_takes - 1)} '
                f'character levels at one epic feat every three levels; '
                f'the character is {character_level}')
        profile['improvedTakes'] = improved_takes
        profile['improvedDcBonus'] = improved_takes * 2
    if ability_mod is not None:
        profile['saveDc'] = 10 + character_level // 2 + (ability_mod.get('wis') or 0) \
            + improved_takes * 2
    return profile


_BARDIC_SONGS = ('countersong', 'fascinate', 'inspire-courage', 'inspire-competence',
                 'suggestion', 'inspire-greatness', 'song-of-freedom', 'inspire-heroics',
                 'mass-suggestion')
_SELF_SONGS = ('inspire-courage', 'inspire-greatness', 'inspire-heroics')


def _perform_min_ranks(ability):
    return next((gate['minRanks'] for gate in ability.get('gates') or ()
                 if gate.get('kind') == 'skill-use' and gate.get('skillId') == 'perform'), None)


def _song_save_rows(ability, class_level):
    """Sheet modifier rows for one song, mapped from its typed effect targets.

    A song with a magnitude ladder ('Inspire Courage Bonus' rows keyed by class
    level) scales its shape rows — attack, damage and saves carry the ladder
    amount at the recorded level, not the static base row's. Rows whose
    condition spans charm and fear emit both saveAgainst variants (charm rides
    the enchantment-school tag, fear the fear tag); 'save' rows named 'all' fan
    out over the three saves.
    """
    ladder = [entry for entry in ability.get('effects') or ()
              if entry.get('stat') == 'Inspire Courage Bonus' and _condition_level(entry) is not None]
    magnitude_row = _row_at(ladder, class_level) if ladder else None
    magnitude = magnitude_row.get('amount') if magnitude_row is not None else None
    rows = [entry for entry in ability.get('effects') or ()
            if entry.get('direction') in ('bonus', 'penalty') and entry.get('amount')]
    effects = []
    for row in rows:
        target = row.get('target') or {}
        bonus_type = row.get('bonusType')
        amount = magnitude if magnitude is not None else row['amount']
        if target.get('type') == 'attack':
            effects.append(_modifier('attack', amount, bonus_type=bonus_type))
        elif target.get('type') == 'damage':
            effects.append(_modifier('weapon-damage', amount, bonus_type=bonus_type))
        elif target.get('type') == 'armor-class':
            effects.append(_modifier('ac', amount, bonus_type=bonus_type))
        elif target.get('type') == 'save':
            condition = row.get('condition') or ''
            requires_variants = ({'saveAgainst': 'school:enchantment'}, {'saveAgainst': 'fear'}) \
                if 'charm' in condition and 'fear' in condition else (None,)
            keys = _SAVE_KEYS if target.get('save') == 'all' else (target.get('save'),)
            for key in keys:
                for requires in requires_variants:
                    effects.append(_modifier('save:' + key, amount, bonus_type=bonus_type,
                                             **({'requires': requires} if requires else {})))
    return effects


def bardic_music_profile(core, class_levels, *, perform_ranks=None):
    """Typed bardic-music summary for the recorded bard level; None without a bard.

    Uses per day come from the bardic-music usage record (one per bard level).
    Each song reports level/Perform-rank availability, its target count from the
    typed Targets ladder, the save-DC display where the song sets one, and the
    attached duration facts. Perform ranks unknown (None) skips rank gating;
    the caller owns the ranks.
    """
    level = class_levels.get('bard', 0)
    if not level:
        return None
    bard = _class(core, 'bard')
    abilities = {ability['id']: ability for ability in bard['abilities']}
    music = abilities['bardic-music']
    per_level = next((limit.get('perLevel') for limit in (music.get('usage') or {}).get('limits', ())
                      if limit.get('per') == 'day' and limit.get('perLevel')), None)
    if per_level is None:
        raise ValueError('Bardic music usage has no typed per-level limit')
    songs = []
    for song_id in _BARDIC_SONGS:
        ability = abilities[song_id]
        min_level = ability.get('gainedLevel') or 1
        min_ranks = _perform_min_ranks(ability)
        level_ok = level >= min_level
        ranks_ok = perform_ranks is None or min_ranks is None or perform_ranks >= min_ranks
        targets_rows = [entry for entry in ability.get('effects') or () if entry.get('stat') == 'Targets']
        target_row = _row_at(targets_rows, level) if targets_rows else None
        if song_id == 'mass-suggestion':
            targets = 'any number of fascinated creatures'
        else:
            targets = (target_row or {}).get('amount', 1)
        save_dc = next((entry.get('display') for entry in ability.get('effects') or ()
                        if (entry.get('target') or {}).get('type') == 'save-dc'), None)
        courage_rows = [entry for entry in ability.get('effects') or ()
                        if entry.get('stat') == 'Inspire Courage Bonus']
        courage_row = _row_at(courage_rows, level) if courage_rows else None
        songs.append(dict(
            id=song_id,
            name=ability['name'],
            available=level_ok and ranks_ok,
            levelLocked=not level_ok,
            performRanksLocked=level_ok and not ranks_ok,
            minimumBardLevel=min_level,
            minimumPerformRanks=min_ranks,
            targets=targets,
            saveDc=save_dc,
            duration=ability.get('duration'),
            courageBonus=courage_row['amount'] if courage_row is not None else None,
        ))
    return dict(
        bardLevel=level,
        usesPerDay=level * per_level,
        songs=songs,
        bardicKnowledge=dict(
            levelBonus=level,
            formula=next((entry.get('display') for entry in abilities['bardic-knowledge']['effects']
                          if entry.get('stat') == 'Bardic Knowledge Check'), None),
            historySynergy=next((entry.get('amount') for entry in abilities['bardic-knowledge']['effects']
                                 if entry.get('detail') == 'this check' and entry.get('amount')), None),
        ),
    )


def bardic_song_effects(core, class_levels, *, song=None, perform_ranks=None):
    """Effect-stream modifiers for the bard's own sheet while performing.

    Only the three songs that can include the bard himself apply sheet
    modifiers (inspire courage/greatness/heroics); numbers come from the typed
    song rows so the ladder, competence and dodge/morale types all ride corpus
    data. Level and, when the caller supplies ranks, Perform gates apply.
    """
    if song is None:
        return []
    if song not in _SELF_SONGS:
        raise ValueError(f'{song} does not affect the bard himself')
    level = class_levels.get('bard', 0)
    ability = next(a for a in _class(core, 'bard')['abilities'] if a['id'] == song)
    if level < (ability.get('gainedLevel') or 1):
        raise ValueError(f'{song} requires bard level {ability["gainedLevel"]}')
    min_ranks = _perform_min_ranks(ability)
    if perform_ranks is not None and min_ranks is not None and perform_ranks < min_ranks:
        raise ValueError(f'{song} requires {min_ranks} ranks in a Perform skill')
    return _song_save_rows(ability, level)



def _turning_rule(core):
    return next(rule['mechanic'] for rule in core['mechanics']['rules']
                if rule['id'] == 'multiclass-feature-stacking')['turning']


def _weapon_tokens(name):
    """Plural-tolerant token set: 'dwarven waraxes' and 'Waraxe, dwarven' match."""
    def stems(token):
        options = {token}
        if token.endswith('s'):
            options.add(token[:-1])
            options.add(token[:-2])
        return options
    tokens = set()
    for token in (name or '').casefold().replace(',', ' ').split():
        tokens.update(stems(token))
    return tokens


def turning_levels(core, class_levels, *, fallen_class_ids=()):
    """Effective cleric level for turning (MULTICLASS CHARACTERS.txt feature stacking)."""
    parameters = _turning_rule(core)
    fallen = set(fallen_class_ids or ())
    cleric = 0 if 'cleric' in fallen else class_levels.get('cleric', 0)
    paladin = 0 if 'paladin' in fallen else class_levels.get('paladin', 0)
    if paladin >= parameters['minimumPaladinLevel']:
        cleric += paladin + parameters['paladinLevelAdjustment']
    return cleric


def feature_snapshot(core, history, *, race_id=None, owned_feats=(), feats_by_id=None,
                     has_familiar=None):
    """The class-derived fragment of a feat-prerequisite snapshot.

    Provides what evaluate_requirements reads: features (ability ids plus the
    semantic aliases feat clauses use), feature-count keys, class weapon
    proficiencies including racial familiarity, and the catalogue weapons per
    proficiency category. The caller still owns ability
    scores and skill ranks.
    """
    class_levels = history['classLevels']
    gained = gained_abilities(core, class_levels)
    features = {ability['id'] for _, ability in gained}
    if turning_levels(core, class_levels) > 0:
        features.update(('turn-or-rebuke-undead', 'turn-or-rebuke-creatures'))
    if any(ability['id'] in ('smite-evil', 'smite-good') for _, ability in gained):
        features.add('smite')
    druid_level = class_levels.get('druid', 0)
    if druid_level >= 16:
        features.add('elemental-wild-shape')
    caster_levels = []
    for class_id, level in class_levels.items():
        record = _class(core, class_id)
        spellcasting = record.get('spellcasting') or {}
        if spellcasting.get('kind') != 'arcane' or record['type'] == 'prestige':
            continue
        caster_levels.append(level)
    maximum_normal = 0
    for class_id, level in class_levels.items():
        record = _class(core, class_id)
        if record['type'] == 'prestige':
            continue
        try:
            row = progression_row(core, class_id, level)
        except ValueError:
            continue
        spells_per_day = row.get('spellsPerDay') or []
        levels = [index for index, count in enumerate(spells_per_day)
                  if isinstance(count, int) and count > 0]
        if levels:
            maximum_normal = max(maximum_normal, max(levels))
    if has_familiar is None:
        has_familiar = bool(class_levels.get('sorcerer') or class_levels.get('wizard'))
    snapshot = dict(
        features=features,
        sneakAttackDice=sneak_attack_dice(core, class_levels),
        rageUsesPerDay=rage_uses_per_day(core, class_levels) or 0,
        favoredEnemyCount=favored_enemy_count(class_levels),
        hasFamiliar=bool(has_familiar),
        familiarAcquisitionAbility=bool(class_levels.get('sorcerer') or class_levels.get('wizard')),
        arcaneCastingClass=bool(caster_levels),
        maximumNormalSpellcasting=maximum_normal,
    )
    if owned_feats is not None and feats_by_id is not None:
        snapshot['metamagicFeatCount'] = len({pick['featId'] for pick in owned_feats
                                              if feats_by_id.get(pick['featId'], {}).get('category', '').casefold() == 'metamagic'})
    snapshot['weaponProficiencies'] = class_weapon_proficiencies(core, class_levels, race_id=race_id)
    items = core['inventory']['itemsById']
    # The catalogue weapons per proficiency category: lets the selection checker
    # test whether a whole-category proficiency feat (simple-weapon-proficiency)
    # is already fully covered by held proficiencies.
    snapshot['weaponCatalogByCategory'] = {category: {item_id for item_id, item in items.items()
                                                     if item.get('kind') == 'weapon'
                                                     and item.get('proficiency') == category}
                                           for category in ('simple', 'martial', 'exotic')}
    return snapshot


def class_proficiency_categories(core, class_levels):
    """Weapon proficiency categories and specific weapons granted by the recorded classes."""
    categories, specific = set(), set()
    for class_id in class_levels:
        proficiencies = _class(core, class_id).get('proficiencies') or {}
        weapons = proficiencies.get('weapons') or {}
        categories.update(weapons.get('categories') or ())
        specific.update(weapons.get('specific') or ())
    return categories, specific


def familiarity_proficiencies(core, race_id, categories):
    """Item ids a race's weapon familiarity treats as an owned proficiency category."""
    items = core['inventory']['itemsById']
    result = set()
    race = next(record for record in core['progression']['races'] if record['id'] == race_id)
    for rule in race['own'].get('weaponFamiliarity') or ():
        treat_as = rule.get('treatAs')
        if not treat_as or treat_as not in categories:
            continue
        race_names = [_weapon_tokens(name) for name in rule.get('weapons', ())]
        for item_id, item in items.items():
            # Familiarity: a weapon of another proficiency category (exotic)
            # is treated as the racial category for this character.
            if (item.get('kind') == 'weapon' and item.get('proficiency') != treat_as
                    and any(_weapon_tokens(item.get('name')) <= tokens for tokens in race_names)):
                result.add(item_id)
    return result


def class_weapon_proficiencies(core, class_levels, race_id=None):
    """Item ids proficient by class grants (categories plus specifics) and race familiarity.

    The generated `specific` lists are lossy against the class prose: parenthetical
    qualifiers were dropped ('crossbow (light or heavy)', 'dagger (any type)'). The
    matcher therefore re-reads each recorded class's own `raw` text: qualifier lists
    become qualified weapon names matched exactly ('light crossbow', 'hand
    crossbow', 'composite shortbow'); 'any type' widens to the one-qualifier comma
    variants of the named weapon (dagger, dagger punching); and a bare family name
    that matches no single catalogue item ('mace') adopts the SRD variant reading -
    both light and heavy. Race grants merge through race_id: weapon familiarity and
    the race's typed weapon-proficiency list (elf bows including their composite
    variants; minotaur's greataxe and all simple weapons).
    """
    items = core['inventory']['itemsById']
    weapons_by_id = {item_id: item for item_id, item in items.items() if item.get('kind') == 'weapon'}
    tokens_by_id = {item_id: _weapon_tokens(item.get('name')) for item_id, item in weapons_by_id.items()}
    result, names, family_names, parenthetical = set(), [], [], set()
    for class_id in class_levels:
        prof = _class(core, class_id).get('proficiencies') or {}
        weapons = prof.get('weapons') or {}
        result |= {item_id for item_id, item in weapons_by_id.items()
                   if item.get('proficiency') in (weapons.get('categories') or ())}
        listed = [str(name) for name in (weapons.get('specific') or ())]
        names.extend(listed)
        raw = (prof.get('raw') or '').replace('\u2019', "'")
        for base, qualifiers in re.findall(r'([a-z][a-z ]*?) \(([^)]+)\)', raw):
            base = base.strip().casefold()
            # The lazy capture may drag in preceding prose ('the crossbow'); the
            # grant is the longest listed-name suffix of the captured words.
            base = next((name for name in listed if base == name or base.endswith(' ' + name)), base)
            if base not in listed:
                continue
            parts = [part.strip() for part in re.split(r',|\bor\b|\band\b', qualifiers) if part.strip()]
            if parts == ['any type']:
                parenthetical.add(base)
                family_names.append(base)
                continue
            if not parts or not all(part in ('hand', 'light', 'heavy', 'normal', 'composite')
                                    for part in parts):
                continue
            parenthetical.add(base)
            names.extend(f'{part} {base}' for part in parts if part != 'normal')
    for name in names:
        tokens = _weapon_tokens(name)
        exact = [item_id for item_id, item_tokens in tokens_by_id.items() if item_tokens == tokens]
        result.update(exact)
        if not exact and name not in parenthetical:
            # A bare family name the catalogue splits into comma variants ('mace'):
            # one qualifier word on the same weapon family, never a different weapon.
            result.update(item_id for item_id, item_tokens in tokens_by_id.items()
                          if len(item_tokens - tokens) == 1 and tokens < item_tokens)
    for name in family_names:
        tokens = _weapon_tokens(name)
        result.update(item_id for item_id, item_tokens in tokens_by_id.items()
                      if tokens <= item_tokens and len(item_tokens - tokens) <= 1)
    if race_id:
        result |= familiarity_proficiencies(core, race_id,
                                            class_proficiency_categories(core, class_levels)[0])
        race = next(record for record in core['progression']['races'] if record['id'] == race_id)
        for name in race['effective'].get('weaponProficiency') or ():
            if name.casefold() == 'simple weapons':
                result |= {item_id for item_id, item in weapons_by_id.items()
                           if item.get('proficiency') == 'simple'}
                continue
            tokens = _weapon_tokens(name)
            # The prose grants composite variants with the bare bow, so a
            # one-qualifier variant of the named weapon matches ('longbow' to
            # the longbow and its composite); never a different weapon.
            result.update(item_id for item_id, item_tokens in tokens_by_id.items()
                          if item_tokens == tokens
                          or (tokens < item_tokens and len(item_tokens - tokens) <= 1))
    return result
