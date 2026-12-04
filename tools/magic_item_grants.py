"""Cost-free acquisition of magical loot and owned items (item-system audit follow-up).

The crafting-job engine is the priced path. Canon gives no purchase price for
magic items (no listed `priceCp` on any magic entry), so a DM granting found
gear or an already-owned item needs the mirror: one cost-free entry point that
adds a magical item to a carrier, container, or the world without touching a
purse or a craft job. Family registrars already own their per-family facts —
wands and staffs need explicitly supplied charges (found charges are never
assumed), potions, oils and scrolls need a confirmed caster level — and this
dispatcher routes to them. Composed selections (base item, material, effects)
route to the validated loot registration. Cursed loot keeps its concealment
registrar. Reference-only items are carried as inventory references; their
`resolution` stays on the definition, so projection awards nothing automatic.
"""
from .composed_items import register_composed_definition, register_magic_loot
from .magic_item_use import register_single_use_loot, register_trigger_loot


def _definition(core, item_id):
    items = core['inventory']['itemsById']
    if item_id not in items:
        raise ValueError('Unknown catalogue item')
    return items[item_id]


def register_magic_item(core, state, location, *, item_id=None, owner_id=None, instance_id=None,
                        item_state=None, charges=None, spell_level=None, caster_level=None,
                        specific_id=None, **selection):
    """Add one magical item without spending anything and return (state, instanceId).

    Either name a catalog `item_id`, a named arms/armor `specific_id`, or pass
    a composed `selection` (base item, material, effects) exactly as
    `register_magic_loot` accepts it. Wand and staff grants must state
    `charges`; potions, oils and scrolls must state `caster_level` (with
    `spell_level` where the definition leaves the value to the instance).
    Everything else — rings, rods, wondrous items — carries any `item_state`
    facts verbatim.
    """
    if specific_id is not None:
        if selection or item_id is not None:
            raise ValueError('Name either a catalog item, a named specific item, or a composition')
        return register_specific_item(core, state, location, specific_id=specific_id, owner_id=owner_id,
                                      instance_id=instance_id, item_state=item_state)
    if selection or item_id is None:
        return register_magic_loot(core, state, location, name=None, owner_id=owner_id,
                                   instance_id=instance_id, item_state=item_state, **selection)
    definition = _definition(core, item_id)
    if definition['kind'] != 'magic-accessory':
        raise ValueError(f'{item_id} is not a magic item; use buy_items or add_item for '
                         'mundane gear')
    method = (definition.get('itemUse') or {}).get('method')
    if method == 'spell-trigger':
        if charges is None:
            raise ValueError('State the explicit charge count; found charges are never assumed')
        return register_trigger_loot(core, state, None, item_id, remaining_charges=charges,
                                     spell_level=spell_level, caster_level=caster_level, location=location)
    if method in ('spell-completion', 'consumable'):
        if caster_level is None:
            raise ValueError('State the caster level for the dose or inscription')
        return register_single_use_loot(core, state, None, item_id, caster_level=caster_level,
                                        spell_level=spell_level, location=location)
    if definition.get('family') == 'specific-cursed':
        raise ValueError('Cursed loot keeps its concealment registrar: grant_cursed_loot')
    return _add_anywhere(core, state, item_id, location, owner_id=owner_id,
                         instance_id=instance_id, item_state=item_state)


def register_specific_item(core, state, location, *, specific_id, owner_id=None, instance_id=None,
                           item_state=None, name=None):
    """Add the named arms/armor item a market row describes, free of charge.

    The row's composition (transcribed from the item's prose, with the row's
    listed market price as the canon value) is validated through the ordinary
    loot preview, then registered as a composed definition carrying
    `specificItemId`, the row price, and any unwired ability text. Manual-only
    rows register the base item with nothing auto-applied. The four
    single-ammunition rows have no catalog base and refuse until wired.
    """
    pricing = core['inventory'].get('magicItemCreation', {}).get('pricing', {})
    row = (pricing.get('specificItemsById') or {}).get(specific_id)
    if row is None:
        raise ValueError('Unknown named arms/armor item')
    composition = row['composition']
    if not composition['baseItemId']:
        raise ValueError(f'{row["name"]} has no single-instance catalog base; '
                         'it stays a pricing row until one is wired')
    if composition['effectIds'] or composition['materialId']:
        from .magic_item_creation import preview_creation
        preview = preview_creation(core, base_item_id=composition['baseItemId'],
                                   material_id=composition['materialId'],
                                   effect_ids=composition['effectIds'], acquisition='loot',
                                   base_facts=composition['baseFacts'])
        if not preview['canRegisterLoot']:
            raise ValueError(f'Cannot register {row["name"]}: '
                             f"{preview['blockerIds'] + preview['missingFactIds']}")
        proposal = preview['proposal']
    else:
        proposal = dict(baseItemId=composition['baseItemId'], recipeId=None,
                        materialId=composition['materialId'], effectIds=[],
                        baseFacts=dict(composition['baseFacts']), propertyChoices={}, manualPropertyIds=[])
    proposal['specificItemId'] = specific_id
    proposal['unwiredAbilityText'] = composition['unwiredAbilityText']
    proposal['reviewIds'] = list(composition['reviewIds']) + list(composition['pricingReviewIds'])
    out, key = register_composed_definition(core, state, proposal, name=name or row['name'])
    out['composedItemsById'][key]['marketPriceCp'] = row['marketPriceCp']
    from .item_custody import add_item
    return add_item(core, out, key, location, owner_id=owner_id, instance_id=instance_id,
                    item_state=item_state)


def _add_anywhere(core, state, item_id, location, *, owner_id=None, instance_id=None, item_state=None):
    """Add at any location; the family registrars hardcode a carrier."""
    from .item_custody import add_item
    return add_item(core, state, item_id, location, owner_id=owner_id,
                    instance_id=instance_id, item_state=item_state)
