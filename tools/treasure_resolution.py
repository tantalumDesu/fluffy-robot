"""Name resolution between roll-table rows and catalogue entries.

Pure matching logic and row-name derivations shared by the build-time bake
(``tools/treasure_tables.py``) and the generator. At runtime the generator
reads the baked matches from ``dnd-core.json`` and never re-derives; this
module is the reference matcher the bridge tests pin the baked entries
against (core-first-design.md). No file I/O happens here.
"""
from __future__ import annotations

import re


def normalize_name(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def name_tokens(name):
    return frozenset(re.findall(r'[a-z0-9]+', name.casefold()))


def paren_count(name):
    match = re.search(r'\((\d+)\)', name)  # Pure-digit parens are bundle counts ('Arrows (20)').
    return int(match.group(1)) if match else None


def range_cell(cell):
    cell = (cell or '').strip()
    if not cell or cell in {'\u2014', '-'}:
        return None
    match = re.fullmatch(r'(\d{1,3})(?:\s*[-\u2013]\s*(\d{1,3}))?', cell)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2) or match.group(1))


def row_dict(headers, cells):
    return {header: cells[i] if i < len(cells) else '' for i, header in enumerate(headers)}


# Canon bridges for treasure names the staged matcher cannot reach on its own.
# Keys are normalized source names; values are the stock-side names they resolve to.
STOCK_NAME_ALIASES = {
    # TREASURE TABLES 'Lock, superior (150 gp)' is the top lock tier; the gear table
    # names that tier 'Lock (Amazing)' at the same 150 gp (MUNDANE ITEMS.txt).
    'locksuperior': 'Lock (Amazing)',
    # The Darkwood section's bare 'Shield (257 gp)' is the canon Darkwood Shield, a
    # heavy wooden shield of darkwood (MAGICAL ARMOR.txt); 257 gp = 7 gp shield +
    # 150 gp masterwork + 10 lb x 10 gp darkwood (TREASURE TABLES.txt). The rewritten
    # name keeps both the darkwood qualifier and the heavy-wooden stock key.
    'darkwoodshield': 'Darkwood Shield, heavy wooden',
    # Repeating-crossbow bolts are crossbow bolts packed in 5-bolt cases
    # (WEAPONS.txt: "Bolts come in a wooden case that holds 10 bolts (or 5, for a
    # repeating crossbow)"), so the (50) bundle is a bundle-size variant of the
    # stock bolts.
    'boltsrepeatingcrossbow': 'Bolts, crossbow',
    'boltsrepeatingcrossbow50': 'Bolts, crossbow (50)',
}


def stock_name_alias(normal):
    return normalize_name(STOCK_NAME_ALIASES.get(normal, normal))


def core_query_id(name, category, tier):
    return f"core|{category or ''}|{tier or ''}|{normalize_name(name)}"


def stock_query_id(name, kinds, price_gp):
    price = '' if price_gp is None else str(price_gp)
    return f"stock|{','.join(sorted(kinds))}|{price}|{normalize_name(name)}"


# Row-name derivations shared by the roll paths and the build-time query
# enumeration, so the baked matches cover exactly the queries runtime can ask.
def magic_row_query_name(item_data, category):
    name = next(item_data[key] for key in ('Potion or Oil', 'Ring', 'Rod', 'Staff', 'Wand', 'Item')
                if key in item_data)
    if category == 'wands':
        # The last two wand names carry source note numbers, not spell levels.
        name = re.sub(r'(?<=\D)[12]$', '', name)
    return name


def equipment_base_name(base):
    return base[:-1] if base.endswith('2') else base  # Double-weapon footnote.


def mundane_leaf_name(text):
    return text.partition(' (')[0]


def mundane_leaf_price(text):
    match = re.search(r', ([\d,]+) gp each\)', text) or re.search(r'\(([\d,]+) gp\)', text)
    return int(match[1].replace(',', '')) if match else None


def parenthesized_price(text):
    match = re.search(r'\(([\d,]+) gp\)', text)
    return int(match[1].replace(',', '')) if match else None


def weapon_masterwork_name(name):
    name = re.sub(r'(?<=\D)\d+$', '', name).strip()  # Drop source footnote digits.
    return f'{name}, masterwork'


def goods_template_id(template):
    return re.sub(r'[^a-z0-9]+', '-', template.casefold()).strip('-')


# The roll tables whose rows feed _core_item queries, with the query category
# and either a fixed tier (wondrous tables) or tier columns (shared tables).
MAGIC_QUERY_TABLES = (
    ('Potions and Oils', 'potions', None),
    ('Rings', 'rings', None),
    ('Rods', 'rods', None),
    ('Staffs', 'staffs', None),
    ('Wands', 'wands', None),
    ('Minor Wondrous Items', 'wondrous items', 'minor'),
    ('Medium Wondrous Items', 'wondrous items', 'medium'),
    ('Major Wondrous Items', 'wondrous items', 'major'),
)
WEAPON_QUERY_TABLES = ('Common Melee Weapons', 'Uncommon Weapons', 'Common Ranged Weapons')
TIERS = ('minor', 'medium', 'major')


def core_queries(blocks):
    """Every catalogue query the magic-item roll paths can ask, from the rows."""
    by_name = {block['name']: block for block in blocks}
    queries = {}

    def add(name, category, tier, line):
        queries[core_query_id(name, category, tier)] = {
            'name': name, 'category': category, 'tier': tier, 'line': line}

    for table_name, category, fixed_tier in MAGIC_QUERY_TABLES:
        block = by_name[table_name]
        for row in block['rows']:
            data = row_dict(block['headers'], row['cells'])
            name = magic_row_query_name(data, category)
            if fixed_tier:
                add(name, category, fixed_tier, row['line'])
            else:
                for tier in TIERS:
                    if range_cell(data.get(tier.title(), '')):
                        add(name, category, tier, row['line'])
    for table_name in WEAPON_QUERY_TABLES:
        block = by_name[table_name]
        for row in block['rows']:
            if len(row['cells']) >= 4 and not row['cells'][0] and range_cell(row['cells'][1]):
                add(equipment_base_name(row['cells'][2]), None, None, row['line'])
                continue
            data = row_dict(block['headers'], row['cells'])
            if not range_cell(data.get('d%', '')):
                continue
            name = data.get('Weapon', '')
            if name and not name.startswith('Ammunition'):
                add(equipment_base_name(name), None, None, row['line'])
    for table_name, key in (('Random Armor Type', 'Armor'), ('Random Shield Type', 'Shield')):
        block = by_name[table_name]
        for row in block['rows']:
            data = row_dict(block['headers'], row['cells'])
            if not range_cell(data.get('d%', '')):
                continue
            name = data.get(key, '')
            if name:
                add(name, None, None, row['line'])
    return queries


def stock_queries(blocks):
    """Every stock query the mundane roll paths can ask, from the rows."""
    by_name = {block['name']: block for block in blocks}
    queries = {}

    def add(name, kinds, price_gp, line):
        queries[stock_query_id(name, kinds, price_gp)] = {
            'name': name, 'kinds': sorted(kinds), 'priceGp': price_gp, 'line': line}

    category = None
    for row in by_name['Mundane Items']['rows']:
        text = row['cells'][-1]
        if text == 'Alchemical item':
            category = 'alch'
            continue
        if text.startswith('Armor (roll'):
            category = 'armor'
            continue
        if text in ('Weapons', 'Tools and gear'):
            category = 'weapons' if text == 'Weapons' else 'gear'
            continue
        if text in ('Darkwood', 'Masterwork shield'):
            category = 'darkwood' if text == 'Darkwood' else 'mwshield'
            continue
        price_gp = mundane_leaf_price(text)
        if category in ('darkwood', 'mwshield'):
            prefix = 'Darkwood' if category == 'darkwood' else 'Masterwork'
            add(f'{prefix} {text}'.partition(' (')[0], {'armor', 'shield'}, price_gp, row['line'])
        elif category in ('alch', 'gear'):
            add(mundane_leaf_name(text), {'gear'}, price_gp, row['line'])
        elif category == 'armor':
            add(mundane_leaf_name(text), {'armor', 'shield'}, price_gp, row['line'])
    for table_name in WEAPON_QUERY_TABLES:
        block = by_name[table_name]
        for row in block['rows']:
            if len(row['cells']) >= 4 and not row['cells'][0] and range_cell(row['cells'][1]):
                add(weapon_masterwork_name(row['cells'][2]), {'weapon', 'ammunition'}, None,
                    row['line'])
                continue
            data = row_dict(block['headers'], row['cells'])
            if not range_cell(data.get('d%', '')):
                continue
            name = data.get('Weapon', '')
            if name and not name.startswith('Ammunition'):
                add(weapon_masterwork_name(name), {'weapon', 'ammunition'}, None, row['line'])
    return queries


def match_core_item(name, *, category=None, tier=None, items, wondrous_rows, accessory_tables):
    """Match only within the rolled catalogue; never substitute a same-named spell."""
    if category == 'wondrous items':
        # The prose and market table both use 'in action'; preserve the rolled bonus.
        name = re.sub(r'^Manual of quickness of action (?=\+[1-5]$)',
                      'Manual of quickness in action ', name)
        rows = ((row_id, r) for row_id, r in wondrous_rows.items() if tier in r['sourcesByTier'])
    elif category:
        key = 'potions-oils' if category == 'potions' else category
        rows = iter(accessory_tables[key]['rowsById'].items())
    else:
        rows = ((item_id, r) for item_id, r in items.items()
                if r.get('kind') in {'weapon', 'armor', 'shield'})
    key = normalize_name(name)
    matches = [(row_id, r) for row_id, r in rows if normalize_name(r['name']) == key]
    return matches[0] if len(matches) == 1 else None


def match_stock(name, kinds, price_gp=None, *, items):
    """Resolve a mundane treasure name against stock catalogue items; fail closed.

    Returns ``(field, item_id, item)`` where ``field`` is ``coreItemId`` (the same stock item),
    ``baseItemId`` (a variant: masterwork, darkwood or a different bundle size), or
    ``itemChoices`` (a unique small set of stock candidates the DM must pick from), or ``None``
    when nothing resolves. A price mismatch rejects a candidate instead of guessing.
    """
    pool = {k: v for k, v in items.items() if v.get('kind') in kinds}
    name = STOCK_NAME_ALIASES.get(normalize_name(str(name)), name)
    cleaned = re.sub(r'(?<=\D)\d+$', '', str(name)).strip()  # Drop source footnote digits.
    bare = re.sub(r'\s*\([^)]*\)', ' ', cleaned).strip()
    keys = []
    for label in (cleaned, bare):
        normal = normalize_name(label)
        keys.append((stock_name_alias(normal), None))
        for qualifier in ('masterwork', 'darkwood'):
            if normal.startswith(qualifier) and len(normal) > len(qualifier):
                keys.append((stock_name_alias(normal[len(qualifier):]), qualifier))
            if normal.endswith(qualifier) and len(normal) > len(qualifier):
                keys.append((stock_name_alias(normal[:-len(qualifier)]), qualifier))
    key_count = paren_count(cleaned)
    qualifier_words = {qualifier for _, qualifier in keys if qualifier}

    def aliases(item):
        full = normalize_name(item['name'])
        stripped = normalize_name(re.sub(r'\s*\([^)]*\)', ' ', item['name']))
        return {full, full.rstrip('s'), stripped, stripped.rstrip('s')}

    def acceptable(item):
        if qualifier_words or price_gp is None or key_count != paren_count(item['name']):
            return True
        listed = item.get('priceCp')
        return listed is None or listed == price_gp * 100

    def field_for(item):
        variant = any(word not in normalize_name(item['name']) for word in qualifier_words)
        variant = variant or key_count not in (None, paren_count(item['name']))
        return 'baseItemId' if variant else 'coreItemId'

    for key, qualifier in keys:
        found = [(item_id, item) for item_id, item in pool.items()
                 if key in aliases(item) and acceptable(item)]
        if len(found) == 1:
            item_id, item = found[0]
            return field_for(item), item_id, item
    tokens = name_tokens(bare) - {'masterwork', 'darkwood'}
    subset = [(item_id, item) for item_id, item in pool.items()
              if (tokens <= name_tokens(item['name']) or name_tokens(item['name']) <= tokens)
              and acceptable(item)]
    if len(subset) == 1:
        item_id, item = subset[0]
        return field_for(item), item_id, item
    if 1 < len(subset) <= 4:
        return 'itemChoices', None, [dict(itemId=item_id, name=item['name'])
                                     for item_id, item in sorted(subset)]
    if not subset:
        key = normalize_name(bare)
        prefix = [(item_id, item) for item_id, item in pool.items()
                  if (key.startswith(normalize_name(item['name']))
                      or normalize_name(item['name']).startswith(key)) and acceptable(item)]
        if len(prefix) == 1:
            item_id, item = prefix[0]
            return field_for(item), item_id, item
        if 1 < len(prefix) <= 4:
            return 'itemChoices', None, [dict(itemId=item_id, name=item['name'])
                                         for item_id, item in sorted(prefix)]
    return None, None, None
