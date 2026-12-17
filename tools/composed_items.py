"""Resolve campaign magic-item definitions by typed IDs, never by display name."""
from copy import deepcopy
from uuid import uuid4

from .magic_item_creation import preview_creation


def effective_item_core(core, state):
    definitions = state.get('composedItemsById', {})
    custom = state.get('customItemsById') or {}
    if not definitions and not custom:
        return core
    inventory = core['inventory']
    catalog = inventory['magicItemCreation']
    bases = inventory['itemsById']
    items = dict(bases)
    for key, definition in custom.items():
        if key in bases:
            raise ValueError('Campaign item definition conflicts with canon')
        record = dict(id=key, name=definition['name'], kind='custom',
                      descriptionText=definition['description'],
                      properties=list(definition.get('properties') or ()))
        if definition.get('marketPriceCp') is not None:
            record['marketPriceCp'] = definition['marketPriceCp']
        if definition.get('weightLb') is not None:
            record['weightLb'] = definition['weightLb']
        if definition.get('allowedSlotIds') is not None:
            record['allowedSlotIds'] = sorted(definition['allowedSlotIds'])
        items[key] = record
    for key, definition in definitions.items():
        if key in bases:
            raise ValueError('Campaign item definition conflicts with canon')
        base = bases[definition['baseItemId']]
        material = catalog['materialsById'][definition['materialId']] if definition.get('materialId') else {}
        traits = [material, *(catalog['effectsById'][effect] for effect in definition['effectIds'])]
        slots = [set(trait['allowedSlotIds']) for trait in traits if 'allowedSlotIds' in trait]
        if 'allowedSlotIds' in base:
            slots.append(set(base['allowedSlotIds']))
        allowed = set.intersection(*slots) if slots else None
        if allowed is not None and not allowed <= set(inventory['equipmentSlots']['bodySlotIds']):
            raise ValueError('Composition declares an unknown equipment slot')
        if allowed == set():
            raise ValueError('Composition has no compatible equipment slot')
        grants = []
        for trait in traits:
            for grant in trait.get('grants', ()):
                scope, modifier = grant['scope'], grant['modifier']
                if (scope not in ('worn', 'wielded-weapon') or modifier.get('operation') != 'modifier'
                        or type(modifier.get('amount')) is not int or not modifier.get('statId')
                        or not modifier.get('id') or modifier.get('stacking') not in
                        ('sum', 'highest-same-type', 'once-per-effect')
                        or (modifier['stacking'] == 'highest-same-type' and not modifier.get('bonusType'))
                        or (scope == 'worn' and (allowed is None or base['kind'] in ('armor', 'shield', 'weapon')))
                        or (scope == 'wielded-weapon' and (base['kind'] != 'weapon'
                            or modifier['statId'] not in ('attack', 'weapon-damage')))):
                    raise ValueError('Unsupported typed item grant')
                grants.append(deepcopy(grant))
        profiles = []
        for effect_id in definition['effectIds']:
            effect = catalog['effectsById'][effect_id]
            if 'combatProfile' in effect:
                profile = deepcopy(effect['combatProfile'])
                if 'baneFoesById' in profile:
                    profile.pop('baneFoesById')
                    profile['baneFoeId'] = definition['propertyChoices']['baneFoeId']
                profiles.append(dict(profile, propertyId=effect_id, source=effect['source']))
        masterwork_rules = inventory['weaponSheetRules']['masterwork']
        enhancement = max((trait.get('enhancementBonus', 0) for trait in traits), default=0)
        # Masterwork is implied by an enhancement tier or a material that
        # requires it; a caller-attested base fact covers the remaining
        # nonmagical pieces (e.g. a masterwork cold iron longsword).
        masterwork = bool(enhancement or material.get('masterwork')
                          or definition.get('baseFacts', {}).get('masterwork'))
        if masterwork and not enhancement and base['kind'] == 'weapon':
            grants.append(dict(scope='wielded-weapon', modifier=dict(id='masterwork-weapon',
                               operation='modifier', statId='attack', amount=masterwork_rules['weaponAttackBonus'], bonusType='enhancement',
                               stacking='highest-same-type')))
        if enhancement and base['kind'] == 'weapon':
            grants.extend(dict(scope='wielded-weapon', modifier=dict(id='magic-enhancement:' + stat,
                               operation='modifier', statId=stat, amount=enhancement,
                               bonusType='enhancement', stacking='highest-same-type'))
                          for stat in ('attack', 'weapon-damage'))
        # No prices are inferred from mundane bases or from display names.
        record = dict(base, id=key, name=definition['name'], baseItemId=base['id'],
                      priceCp=None, masterwork=masterwork,
                      combatProfiles=profiles, magicEffectIds=list(definition['effectIds']),
                      magicMaterialId=definition.get('materialId'),
                      manualPropertyIds=list(definition.get('manualPropertyIds', ())), marketPriceCp=definition.get('marketPriceCp'), itemGrants=grants, enhancementBonus=enhancement,
                      doublesThreatRange=any(trait.get('doublesThreatRange') for trait in traits),
                      materialBypassTags=list(material.get('damageBypassTags', ())))
        # Named-item provenance and unwired abilities ride through so the DM
        # sees exactly which prose powers are not automated.
        for field in ('specificItemId', 'unwiredAbilityText', 'reviewIds'):
            if definition.get(field):
                record[field] = definition[field]
        if base['kind'] in ('armor', 'shield'):
            quality = max(masterwork_rules['armorCheckImprovement'] if record['masterwork'] else 0,
                          material.get('armorCheckImprovement', 0))
            if quality:
                record['armorCheckPenalty'] = min(0, (base.get('armorCheckPenalty') or 0) + quality)
            if base.get('maxDexBonus') is not None:
                record['maxDexBonus'] = base['maxDexBonus'] + material.get('maxDexIncrease', 0)
            if 'spellFailureReduction' in material:
                record['arcaneSpellFailurePercent'] = max(0, (base.get('arcaneSpellFailurePercent') or 0)
                                                            - material['spellFailureReduction'])
            band = base['category'].lower().split()[0]
            if lighter := material.get('movementArmorBands', {}).get(band):
                record['effectiveArmorBand'] = lighter
                if lighter == 'light' and lighter != band:
                    record['speedByBaseFt'] = {}
            if amount := material.get('armorDamageReductionByBand', {}).get(band):
                profiles.append(dict(propertyId=definition['materialId'], source=material['source'],
                                     damageReduction=dict(amount=amount, bypassAnyOf=[])))
            if material.get('nonmetal'):
                record['nonmetalArmor'] = True
        if 'ignoreObjectHardnessBelow' in material and base['kind'] == 'weapon':
            record['ignoreObjectHardnessBelow'] = material['ignoreObjectHardnessBelow']
        if 'weightLb' in material:
            record['weightLb'] = material['weightLb']
        if 'weightRatio' in material and record.get('weightLb') is not None:
            numerator, denominator = material['weightRatio']
            record['weightLb'] *= numerator / denominator
        if allowed is not None:
            record['allowedSlotIds'] = sorted(allowed)
        items[key] = record
    return dict(core, inventory=dict(inventory, itemsById=items))


def register_composed_definition(core, state, proposal, *, name=None, glow=None):
    """Record one campaign definition from a validated preview proposal.

    Keys are stable custom IDs that cannot shadow canon; the definition carries
    the proposal's composition facts so projection, sale and future upgrades
    stay auditable. No instance is minted and no purse is touched.
    """
    out = deepcopy(state)
    definitions = out.setdefault('composedItemsById', {})
    key = f'custom:{uuid4().hex}'
    definitions[key] = dict(proposal, name=name or core['inventory']['itemsById'][proposal['baseItemId']]['name'])
    if glow is not None:
        definitions[key]['glow'] = bool(glow)
    return out, key


def register_magic_loot(core, state, location, *, name=None, owner_id=None, instance_id=None, item_state=None, **selection):
    """Add found gear without running a craft job or charging a purse."""
    from .item_custody import add_item

    preview = preview_creation(core, acquisition='loot', **selection)
    if not preview['canRegisterLoot']:
        raise ValueError(f"Cannot register magic loot: {preview['blockerIds'] + preview['missingFactIds']}")
    out, key = register_composed_definition(core, state, preview['proposal'], name=name)
    if (preview.get('priceQuote') or {}).get('marketPriceCp') is not None:
        out['composedItemsById'][key]['marketPriceCp'] = preview['priceQuote']['marketPriceCp']
    return add_item(core, out, key, location, owner_id=owner_id, instance_id=instance_id, item_state=item_state)
