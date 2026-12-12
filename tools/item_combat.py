"""Project typed magic item combat rules without making the attack roll."""
from copy import deepcopy

from .game_time import spend_action


def command_weapon_property(core, inventory, encounter, actor_id, instance_id, property_id):
    """Toggle an equipped, wielded weapon property and spend its encounter action."""
    from .composed_items import effective_item_core
    from .item_custody import equipment_for

    if encounter['phase'] not in ('start', 'acting') or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('It is not the wielder\'s action phase')
    entry = next((e for e in equipment_for(inventory, actor_id) if e['instanceId'] == instance_id), None)
    if not entry or not (entry.get('hand') or entry.get('gripHands')) or not entry.get('held', True):
        raise ValueError('The weapon must be wielded to speak the command')
    item = effective_item_core(core, inventory)['inventory']['itemsById'][entry['itemId']]
    profile = next((p for p in item.get('combatProfiles', ()) if p['propertyId'] == property_id), {})
    if 'commandAction' not in profile:
        raise ValueError('This property has no supported command toggle')
    battle = spend_action(encounter, profile['commandAction'])
    out = deepcopy(inventory)
    modes = out['itemsByInstanceId'][instance_id]['state'].setdefault('activeWeaponProperties', {})
    modes[property_id] = not modes.get(property_id, profile['initiallyActive'])
    return out, battle


def weapon_properties(item, state, context, *, critical_multiplier):
    """Return attack traits and only the dice enabled by supplied target facts."""
    damage, saves, review, active_ids, hit_effects = [], [], [], [], []
    out = dict(extraDamageDice=damage, criticalPropertySaves=saves, propertyReviewIds=review,
               activeWeaponPropertyIds=active_ids, onHitPropertyEffects=hit_effects)
    for profile in item.get('combatProfiles', ()):
        key = profile['propertyId']
        enabled = state.get('activeWeaponProperties', {}).get(key, profile.get('initiallyActive', True))
        if enabled:
            active_ids.append(key)
        foe = profile.get('baneFoeId')
        target_foes = context.get('targetBaneFoeIds')
        if foe and target_foes is None:
            review.append('target-creature-type-required')
        matches = foe is None or target_foes is not None and foe in target_foes
        if foe and matches:
            out['conditionalEnhancementIncrease'] = profile['conditionalEnhancementIncrease']
        for dice in profile.get('extraDamage', ()) if matches else ():
            if dice.get('requiresCommandActive') and not enabled:
                continue
            target_tag = dice.get('targetAlignmentTag')
            if target_tag and 'targetAlignmentTags' not in context:
                review.append('target-alignment-required')
            if target_tag and target_tag not in context.get('targetAlignmentTags', ()):
                continue
            row = dict(dice, propertyId=key)
            if row.get('diceCountFrom'):
                if not critical_multiplier:
                    review.append('critical-multiplier-required')
                    continue
                row['dice'] = f"{critical_multiplier - 1}d{row['dieSides']}"
            damage.append(row)
        hit_effects.extend(dict(effect, propertyId=key) for effect in profile.get('onHitEffects', ()))
        if profile.get('onCriticalSave'):
            saves.append(dict(profile['onCriticalSave'], propertyId=key))
        for field in ('rangeIncrementMultiplier', 'ignoresMissChance', 'requiresCorrectTargetSquare',
                      'ignoresIncorporealMissChance', 'extraFullAttackCount', 'nonStackingGroup',
                      'thrownRangeIncrementFt', 'emitsLightRadiusFt', 'ignoresArmorAndShieldBonusToAc',
                      'acBonusesStillApply', 'cannotHarmCreatureKinds', 'cannotHarmObjects',
                      'returns', 'kiFocus', 'storedSpell', 'dance', 'reallocation'):
            if field in profile:
                out[field] = profile[field]
        if profile.get('nonlethalWhenActive') and enabled:
            out['nonlethal'] = True
    return out


def fortification_check(sheet, percentile_roll):
    """Resolve a confirmed critical/sneak-attack fortification check before rolling damage."""
    if type(percentile_roll) is not int or not 1 <= percentile_roll <= 100:
        raise ValueError('Fortification requires a percentile roll from 1 to 100')
    chance = sheet.get('itemDefenses', {}).get('fortificationPercent', 0)
    return dict(chancePercent=chance, roll=percentile_roll, useNormalDamage=percentile_roll <= chance)
