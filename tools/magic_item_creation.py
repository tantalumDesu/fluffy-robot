"""Read-only composition, eligibility and price previews for crafting and loot."""
from .magic_item_prices import quote_composition


def _check_option(option_id, option, base, recipe_id, creator, *, selected_material=None, acquisition='craft', base_facts=None):
    blockers, missing = [], []
    facts = base_facts or {}
    if option.get('status') == 'reference':
        blockers.append('effect-or-material-not-wired')
    for fact in option.get('requiredBaseFacts', ()):
        if fact not in facts:
            missing.append(fact)
        elif facts[fact] is not True:
            blockers.append('base-material-incompatible')
    if option.get('requiredPhysicalDamageTypeIds') and not (
            set(option['requiredPhysicalDamageTypeIds']) & set((base.get('physicalDamage') or {}).get('typeIds', ()))):
        blockers.append('physical-damage-type-not-allowed')
    if option.get('group') == 'enhancement' and (base.get('attackProfile', {}).get('kind') in ('intrinsic', 'equipment-attack')
            or base.get('category') == 'Unarmed Attack'):
        blockers.append('not-a-manufactured-item')
    for key, fact, reason in (
        ('baseItemIds', base['id'], 'base-item-not-allowed'),
        ('baseKinds', base['kind'], 'base-kind-not-allowed'),
        ('requiredBaseCategories', base.get('category'), 'base-category-not-allowed'),
        ('recipeIds', recipe_id, 'recipe-not-allowed'),
        ('requiredMaterialIds', selected_material, 'required-material-not-selected'),
    ):
        if key in option and fact not in option[key]:
            if fact is None and key in ('recipeIds', 'requiredMaterialIds'):
                missing.append('recipeId' if key == 'recipeIds' else 'materialId')
            else:
                blockers.append(reason)
    if option.get('requiresMasterwork'):
        masterwork = facts.get('masterwork', base.get('masterwork'))
        if masterwork is None and acquisition == 'craft':
            missing.append('base-masterwork')
        elif masterwork is False:
            blockers.append('masterwork-required')
    if acquisition == 'loot':
        return dict(optionId=option_id, blockerIds=blockers, missingFactIds=missing,
                    status='blocked' if blockers else 'needs-input' if missing else 'eligible')
    for key, creator_key, reason in (
        ('requiredFeatIds', 'featIds', 'creator-feat-required'),
        ('requiredSpellIds', 'availableSpellIds', 'creator-spell-required'),
    ):
        if option.get(key):
            if creator_key not in creator:
                missing.append(creator_key)
            elif set(option[key]) - set(creator[creator_key]):
                blockers.append(reason)
    if options := option.get('requiredAnySpellIds'):
        if 'availableSpellIds' not in creator:
            missing.append('availableSpellIds')
        elif not set(options) & set(creator['availableSpellIds']):
            blockers.append('creator-spell-alternative-required')
    if tag := option.get('requiredCreatorAlignmentTag'):
        if 'alignmentTags' not in creator:
            missing.append('alignmentTags')
        elif tag not in creator['alignmentTags']:
            blockers.append('creator-alignment-not-allowed')
    if class_id := option.get('requiredCreatorClassId'):
        if 'classIds' not in creator:
            missing.append('classIds')
        elif class_id not in creator['classIds']:
            blockers.append('creator-class-required')
    if level := option.get('requiredCreatorCasterLevel'):
        if 'casterLevel' not in creator:
            missing.append('casterLevel')
        elif creator['casterLevel'] < level:
            blockers.append('creator-caster-level-too-low')
    if 'minimumCasterLevel' in option:
        if 'casterLevel' not in creator:
            missing.append('casterLevel')
        elif creator['casterLevel'] < option['minimumCasterLevel']:
            blockers.append('creator-caster-level-too-low')
    return dict(optionId=option_id, blockerIds=blockers, missingFactIds=missing,
                status='blocked' if blockers else 'needs-input' if missing else 'eligible')


def preview_creation(core, *, base_item_id, recipe_id=None, material_id=None, effect_ids=(), creator=None, acquisition='craft', base_facts=None, property_choices=None, manual_properties_confirmed=False):
    """Validate a proposal and list eligible choices without creating an item.

    Creator facts are supplied by the caller; an omitted fact is not a failed
    prerequisite. Supported prices and costs are quoted without spending resources.
    """
    if acquisition not in ('craft', 'loot'):
        raise ValueError('Unknown magic item acquisition mode')
    inventory = core['inventory']
    base = inventory['itemsById'].get(base_item_id)
    if base is None:
        raise ValueError(f'Unknown base item: {base_item_id}')
    catalog = inventory['magicItemCreation']
    recipes, materials, effects = (catalog[key] for key in ('recipesById', 'materialsById', 'effectsById'))
    creator = creator or {}
    effect_ids = tuple(effect_ids)
    property_choices = dict(property_choices or {})
    blockers, missing = [], []
    if len(effect_ids) != len(set(effect_ids)):
        blockers.append('duplicate-effect')
    if acquisition == 'craft' and not recipes:
        missing.append('creation-canon')
    elif acquisition == 'craft' and recipe_id is None:
        missing.append('recipeId')
    elif recipe_id is not None and recipe_id not in recipes:
        blockers.append('unknown-recipe')
    if material_id is not None and material_id not in materials:
        blockers.append('unknown-material')
    if set(effect_ids) - effects.keys():
        blockers.append('unknown-effect')

    def row(key, option):
        return _check_option(key, option, base, recipe_id, creator, selected_material=material_id, acquisition=acquisition, base_facts=base_facts)

    enhancements = [effects[key]['enhancementBonus'] for key in effect_ids
                    if key in effects and 'enhancementBonus' in effects[key]]
    groups = [effects[key].get('group') for key in effect_ids if key in effects and effects[key].get('group')]
    if any(groups.count(group) > 1 for group in set(groups) - {'enhancement'}):
        blockers.append('multiple-property-tiers')
    if len(enhancements) > 1:
        blockers.append('multiple-enhancement-tiers')
    enhancement = max(enhancements, default=0)
    if enhancement and base_item_id in catalog.get('pricing', {}).get('doubleWeaponItemIds', ()):
        blockers.append('double-weapon-head-selection-not-wired')
    if enhancement and base.get('category') == 'Ammunition':
        blockers.append('ammunition-batch-not-wired')
    effective_bonus = enhancement + sum(effects.get(key, {}).get('bonusEquivalent', 0) for key in effect_ids)
    cap = catalog.get('limits', {}).get('effectiveBonusCapByKind', {}).get(base['kind'])
    if cap is not None and effective_bonus > cap:
        blockers.append('effective-bonus-cap-exceeded')

    def effect_row(key, option):
        result = row(key, option)
        if (acquisition == 'loot' and manual_properties_confirmed is True and option.get('status') == 'reference'
                and key not in ('armor-fortification', 'armor-spell-resistance')):
            result['blockerIds'].remove('effect-or-material-not-wired')
            result['status'] = ('blocked' if result['blockerIds'] else
                                'needs-input' if result['missingFactIds'] else 'manual')
        if foes := option.get('combatProfile', {}).get('baneFoesById'):
            if 'baneFoeId' not in property_choices:
                result['missingFactIds'].append('baneFoeId')
                if not result['blockerIds']:
                    result['status'] = 'needs-input'
            elif property_choices['baneFoeId'] not in foes:
                result['blockerIds'].append('invalid-bane-foe')
        if option.get('requiresEnhancement') and not enhancement:
            result['blockerIds'].append('enhancement-required')
        if option.get('group') == 'enhancement' and enhancements and key not in effect_ids:
            result['blockerIds'].append('replace-current-enhancement-tier')
        if set(option.get('incompatibleEffectIds', ())) & (set(effect_ids) - {key}) or any(
                key in effects.get(other, {}).get('incompatibleEffectIds', ())
                for other in effect_ids if other != key):
            result['blockerIds'].append('incompatible-effects')
        if set(option.get('requiredEffectIds', ())) - set(effect_ids):
            result['blockerIds'].append('required-effect-not-selected')
        if result['blockerIds']:
            result['status'] = 'blocked'
        return result

    recipe_facts = dict(base_facts or {})
    if materials.get(material_id, {}).get('masterwork'):
        recipe_facts['masterwork'] = True
    recipe_choices = {key: _check_option(key, option, base, key, creator, selected_material=material_id,
                                         acquisition=acquisition, base_facts=recipe_facts)
                      for key, option in recipes.items()}
    if recipe_id in recipes and recipes[recipe_id].get('requiresEnhancement') and not enhancement:
        missing.append('enhancement-tier')
    material_choices = {key: row(key, option) for key, option in materials.items()}
    effect_choices = {key: effect_row(key, option) for key, option in effects.items()}
    selected = [recipe_choices.get(recipe_id), material_choices.get(material_id),
                *(effect_choices.get(key) for key in effect_ids)]
    for entry in filter(None, selected):
        blockers.extend(entry['blockerIds'])
        missing.extend(entry['missingFactIds'])
    if acquisition == 'loot' and not (material_id or effect_ids):
        missing.append('material-or-effect')
    status = 'blocked' if blockers else 'needs-input' if missing else 'composition-eligible'
    manual = [key for key in effect_ids if key in effects and effects[key].get('status') == 'reference']
    quote = (quote_composition(catalog, base, material_id=material_id, effect_ids=effect_ids,
                               effective_bonus=effective_bonus) if status == 'composition-eligible' else None)
    return dict(status=status, blockerIds=list(dict.fromkeys(blockers)), missingFactIds=list(dict.fromkeys(missing)),
                recipeChoicesById=recipe_choices, materialChoicesById=material_choices,
                effectChoicesById=effect_choices, priceQuote=quote, canCraft=False, manualPropertyIds=manual,
                enhancementBonus=enhancement, effectiveBonus=effective_bonus,
                canRegisterLoot=acquisition == 'loot' and status == 'composition-eligible',
                proposal=dict(baseItemId=base_item_id, recipeId=recipe_id, materialId=material_id,
                              effectIds=list(effect_ids), baseFacts=dict(base_facts or {}), propertyChoices=property_choices,
                              manualPropertyIds=manual))
