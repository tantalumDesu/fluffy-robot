"""Creation pricing assembled from the corpus tables' already-joined rows.

The accessory-table parser (magic_accessory_tables.catalog) reads Table:
RINGS, Table: RODS, Table: STAFFS, and Table: WANDS with each row's market
price, and the link passes mint the catalog items and stamp
``row['itemId']`` on every row; the wondrous catalog (wondrous_catalog)
does the same for the minor/medium/major wondrous tables through
link_wondrous. This module assembles ``creationPricingById`` from those
verified rows — no re-parsing, no name guessing: each row's price joins
the item its own itemId names, and every joined id must exist. MAGIC ITEM
CREATION.txt states the market price equals the base price for many
items; the wondrous rows carry the market-vs-base assumption (items with
a value independent of their magical properties add item cost to the
market price) that the start transaction confirms.
"""


def creation_pricing_catalog(accessory_tables, wondrous_tables, items):
    """Assemble creationPricingById from the parsed tables' priced rows."""
    pricing = {}
    for table_id in ('rings', 'rods', 'staffs', 'wands'):
        for row_id, row in accessory_tables['tablesById'][table_id]['rowsById'].items():
            item_id = row.get('itemId')
            if not item_id:
                raise ValueError(f'Creation-price row lost its item: {table_id}/{row_id}')
            if item_id not in items:
                raise ValueError(f'Creation-price row lost its catalog item: {item_id}')
            if item_id in pricing:
                raise ValueError(f'Duplicate creation-price row: {item_id}')
            pricing[item_id] = dict(
                itemId=item_id, name=row['name'], marketPriceCp=row['priceCp'],
                priceText=row.get('priceText'), source=row['source'],
                note='MAGIC ITEM CREATION.txt: for many items the market price '
                     'equals the base price')
    for key, row in wondrous_tables['rowsById'].items():
        item_id = row.get('itemId')
        if not item_id:
            raise ValueError(f'Wondrous price row lost its item: {key}')
        if item_id not in items:
            raise ValueError(f'Wondrous price row lost its catalog item: {item_id}')
        if item_id in pricing:
            raise ValueError(f'Duplicate creation-price row: {item_id}')
        tier, = sorted(row['sourcesByTier'])
        pricing[item_id] = dict(
            itemId=item_id, name=row['name'], marketPriceCp=row['priceCp'],
            priceText=row.get('priceText'), source=row['sourcesByTier'][tier],
            assumptionIds=['market-price-used-as-base-price'],
            note='items with a value independent of their magically enhanced '
                 'properties add their item cost to the market price — confirm '
                 'the market-vs-base assumption at start (MAGIC ITEM CREATION.txt)')
    return pricing


def scroll_caster_levels(accessory_tables):
    """Table: SCROLL SPELL LEVELS — the standard spell's caster level by level."""
    rows = accessory_tables['tablesById']['scroll-levels']['rowsById']
    levels = {str(row['spellLevel']): dict(casterLevel=row['casterLevel'], source=row['source'])
              for row in rows.values()}
    if sorted(int(level) for level in levels) != list(range(10)):
        raise ValueError(f'Scroll caster-level table incomplete: {sorted(levels)}')
    table = accessory_tables['tablesById']['scroll-levels']
    return dict(defaultCasterLevelBySpellLevel=levels, source=table['source'])
