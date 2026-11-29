"""Quote catalogue purchases without mutating campaign funds or inventory."""


def _nonnegative_int(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f'{label} must be a nonnegative integer')
    return value


def first_level_equipment(core, *, character_level, initial_generation):
    rules = core['inventory']['purchaseRules']['firstLevelGeneration']
    if initial_generation is not True or type(character_level) is not int or character_level != rules['characterLevel']:
        raise ValueError('Starting equipment is only available during initial level-one character generation')
    return {key: list(ids) for key, ids in rules['itemIdsByGroup'].items()}


def quote_purchase(core, quantities_by_item_id, *, funds_cp, character_level=None, initial_generation=False):
    """Quantities count catalogue units (e.g. one unit of Arrows (20))."""
    funds = _nonnegative_int(funds_cp, 'Funds in copper')
    inventory = core['inventory']
    allowed = None
    if initial_generation:
        groups = first_level_equipment(core, character_level=character_level, initial_generation=initial_generation)
        allowed = {item_id for ids in groups.values() for item_id in ids}
    if not quantities_by_item_id:
        raise ValueError('Select at least one item to purchase')
    lines = []
    for item_id, quantity in quantities_by_item_id.items():
        if not _nonnegative_int(quantity, 'Purchase quantity'):
            raise ValueError('Purchase quantity must be positive')
        item = inventory['itemsById'].get(item_id)
        if item is None:
            raise ValueError(f'Unknown item: {item_id}')
        if allowed is not None and item_id not in allowed:
            raise ValueError(f'Item is not on the starting equipment shortlist: {item_id}')
        price = item.get(inventory['purchaseRules']['priceField'])
        if price is None:
            raise ValueError(f'Item has no listed purchase price: {item_id}')
        _nonnegative_int(price, 'Listed price in copper')
        lines.append(dict(itemId=item_id, quantity=quantity, unitPriceCp=price, subtotalCp=price * quantity))
    total = sum(line['subtotalCp'] for line in lines)
    return dict(lines=lines, totalCp=total, fundsCp=funds, canAfford=total <= funds,
                shortfallCp=max(0, total-funds), remainingCp=funds-total if total <= funds else None)


def purchase_items(core, quantities_by_item_id, **context):
    """Return a paid receipt and resulting balance; caller applies them together once."""
    receipt = quote_purchase(core, quantities_by_item_id, **context)
    if not receipt['canAfford']:
        raise ValueError('Insufficient funds for purchase')
    return receipt
