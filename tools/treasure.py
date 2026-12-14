"""Read-only, source-backed random treasure generator.

The treasure procedure and roll tables are read from ``TREASURE TABLES.txt`` at runtime; canonical
item IDs and spell references are looked up in ``dnd-core.json``. The function generates a treasure
result only: it does not grant items to a campaign ledger or decide which creatures own treasure.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from .treasure_materials import (CATEGORY_LABELS, expected_material_percent, material_categories,
                                 material_options, material_value_percent, uniform_category,
                                 uniform_material, weighted_material)
from .treasure_weights import estimate_good_weight

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'TREASURE TABLES.txt'
CORE_FILE = ROOT / 'dnd-core.json'
COIN_CP = {'cp': 1, 'sp': 10, 'gp': 100, 'pp': 1000}


@lru_cache(maxsize=1)
def _core():
    """Load canonical item catalogs used to enrich random table results."""
    return json.loads(CORE_FILE.read_text(encoding='utf-8'))


def _normalize_name(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def _core_item(name, *, category=None, tier=None):
    """Match only within the rolled catalogue; never substitute a same-named spell."""
    inventory = _core()['inventory']
    if category == 'wondrous items':
        # The prose and market table both use 'in action'; preserve the rolled bonus.
        name = re.sub(r'^Manual of quickness of action (?=\+[1-5]$)',
                      'Manual of quickness in action ', name)
        rows = (r for r in inventory['wondrousItemTables']['rowsById'].values()
                if tier in r['sourcesByTier'])
    elif category:
        key = 'potions-oils' if category == 'potions' else category
        rows = inventory['magicAccessoryTables']['tablesById'][key]['rowsById'].values()
    else:
        rows = (r for r in inventory['itemsById'].values() if r.get('kind') in {'weapon', 'armor', 'shield'})
    key = _normalize_name(name)
    matches = [r for r in rows if _normalize_name(r['name']) == key]
    return matches[0] if len(matches) == 1 else None


_STOCK_KINDS = {'weapon', 'armor', 'shield', 'ammunition', 'gear'}


def _price_text_cp(text):
    """Parse a market-price cell like '+308 gp' or '2,302 gp 5 sp' into total copper."""
    match = re.fullmatch(r'\+?([\d,]+) gp(?: (\d+) sp)?', str(text).strip())
    if not match:
        return None
    return int(match.group(1).replace(',', '')) * 100 + int(match.group(2) or 0) * 10


def _price_display(cp):
    gp, sp = divmod(cp, 100)
    parts = [f'{gp:,} gp'] if gp else []
    if sp:
        parts.append(f'{sp} sp')
    return ' '.join(parts) or '0 gp'


def _name_tokens(name):
    return frozenset(re.findall(r'[a-z0-9]+', name.casefold()))


def _paren_count(name):
    match = re.search(r'\((\d+)\)', name)  # Pure-digit parens are bundle counts ('Arrows (20)').
    return int(match.group(1)) if match else None


def _stock_lookup(name, kinds, price_gp=None):
    """Resolve a mundane treasure name against stock catalogue items; fail closed.

    Returns ``(field, item_id, item)`` where ``field`` is ``coreItemId`` (the same stock item),
    ``baseItemId`` (a variant: masterwork, darkwood or a different bundle size), or
    ``itemChoices`` (a unique small set of stock candidates the DM must pick from), or ``None``
    when nothing resolves. A price mismatch rejects a candidate instead of guessing.
    """
    pool = {k: v for k, v in _core()['inventory']['itemsById'].items()
            if v.get('kind') in kinds}
    cleaned = re.sub(r'(?<=\D)\d+$', '', str(name)).strip()  # Drop source footnote digits.
    bare = re.sub(r'\s*\([^)]*\)', ' ', cleaned).strip()
    keys = []
    for label in (cleaned, bare):
        normal = _normalize_name(label)
        keys.append((normal, None))
        for qualifier in ('masterwork', 'darkwood'):
            if normal.startswith(qualifier) and len(normal) > len(qualifier):
                keys.append((normal[len(qualifier):], qualifier))
            if normal.endswith(qualifier) and len(normal) > len(qualifier):
                keys.append((normal[:-len(qualifier)], qualifier))
    key_count = _paren_count(cleaned)
    qualifier_words = {qualifier for _, qualifier in keys if qualifier}

    def aliases(item):
        full = _normalize_name(item['name'])
        stripped = _normalize_name(re.sub(r'\s*\([^)]*\)', ' ', item['name']))
        return {full, full.rstrip('s'), stripped, stripped.rstrip('s')}

    def acceptable(item):
        if qualifier_words or price_gp is None or key_count != _paren_count(item['name']):
            return True
        listed = item.get('priceCp')
        return listed is None or listed == price_gp * 100

    def field_for(item):
        variant = any(word not in _normalize_name(item['name']) for word in qualifier_words)
        variant = variant or key_count not in (None, _paren_count(item['name']))
        return 'baseItemId' if variant else 'coreItemId'

    for key, qualifier in keys:
        found = [(item_id, item) for item_id, item in pool.items()
                 if key in aliases(item) and acceptable(item)]
        if len(found) == 1:
            item_id, item = found[0]
            return field_for(item), item_id, item
    tokens = _name_tokens(bare) - {'masterwork', 'darkwood'}
    subset = [(item_id, item) for item_id, item in pool.items()
              if (tokens <= _name_tokens(item['name']) or _name_tokens(item['name']) <= tokens)
              and acceptable(item)]
    if len(subset) == 1:
        item_id, item = subset[0]
        return field_for(item), item_id, item
    if 1 < len(subset) <= 4:
        return 'itemChoices', None, [dict(itemId=item_id, name=item['name'])
                                     for item_id, item in sorted(subset)]
    if not subset:
        key = _normalize_name(bare)
        prefix = [(item_id, item) for item_id, item in pool.items()
                  if (key.startswith(_normalize_name(item['name']))
                      or _normalize_name(item['name']).startswith(key)) and acceptable(item)]
        if len(prefix) == 1:
            item_id, item = prefix[0]
            return field_for(item), item_id, item
        if 1 < len(prefix) <= 4:
            return 'itemChoices', None, [dict(itemId=item_id, name=item['name'])
                                         for item_id, item in sorted(prefix)]
    return None, None, None


@lru_cache(maxsize=2)
def _tables(path=SOURCE):
    """Extract tabular sections while preserving source row numbers and duplicate headings."""
    lines = path.read_text(encoding='utf-8').splitlines()
    found = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith('Table: '):
            i += 1
            continue
        heading = lines[i][7:]
        inline = heading.split('\t')
        name = inline[0].strip()
        headers = [cell.strip() for cell in inline[1:]]
        if len(inline) > 1:
            for suffix in (' d%', ' Type', ' Medium'):
                if name.endswith(suffix):
                    name = name[:-len(suffix)].strip()
                    headers.insert(0, suffix.strip())
                    break
        start = i + 1
        if not any(headers):
            while start < len(lines) and not lines[start].strip():
                start += 1
            headers = [cell.strip() for cell in lines[start].split('\t')] if start < len(lines) else []
            start += 1
        rows = []
        j = start
        while j < len(lines):
            if lines[j].startswith('Table: '):
                break
            if lines[j].strip() and '\t' in lines[j]:
                cells = [cell.strip() for cell in lines[j].split('\t')]
                cells += [''] * max(0, len(headers) - len(cells))
                rows.append({'cells': cells, 'line': j + 1})
                j += 1
                continue
            if not lines[j].strip():
                lookahead = j + 1
                while lookahead < len(lines) and not lines[lookahead].strip():
                    lookahead += 1
                if lookahead < len(lines) and '\t' in lines[lookahead] and not lines[lookahead].startswith('Table: '):
                    j = lookahead
                    continue
            break
        found.append({'name': name, 'headers': headers, 'rows': rows, 'line': i + 1})
        i = max(j, i + 1)
    return found


def _table(name, tables=None):
    tables = _tables() if tables is None else tables
    exact = [t for t in tables if t['name'].casefold() == name.casefold()]
    matches = exact or [t for t in tables
                        if t['name'].casefold().startswith(name.casefold() + ' ')]
    if not matches:
        raise ValueError(f'Treasure source table not found: {name}')
    first = matches[0]
    for other in matches[1:]:
        if (other['headers'], [row['cells'] for row in other['rows']]) != \
                (first['headers'], [row['cells'] for row in first['rows']]):
            raise ValueError(f'Ambiguous source table {name!r}: '
                             f'{len(matches)} differing tables match the name')
    return first


def _range(cell):
    cell = cell.strip()
    if not cell or cell in {'—', '-'}:
        return None
    match = re.fullmatch(r'(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?', cell)
    if not match:
        return None
    first = int(match.group(1))
    last = int(match.group(2) or first)
    return first, last


def _pick(table_name, roll, column=0, tables=None):
    table = _table(table_name, tables)
    if isinstance(column, str):
        try:
            column = next(i for i, h in enumerate(table['headers']) if h.casefold() == column.casefold())
        except StopIteration as exc:
            raise ValueError(f'{table_name} has no {column!r} column') from exc
    matches = []
    for row in table['rows']:
        if column >= len(row['cells']):
            continue
        bounds = _range(row['cells'][column])
        if bounds and bounds[0] <= roll <= bounds[1]:
            matches.append(row)
    if len(matches) > 1:
        lines = ', '.join(str(row['line']) for row in matches)
        raise ValueError(f'Ambiguous roll {roll} in {table_name} column {column}; matching lines: {lines}')
    if not matches:
        raise ValueError(f'Roll {roll} has no result in {table_name} column {column}')
    row = matches[0]
    return {'headers': table['headers'], 'cells': row['cells'],
            'sourceLine': row['line'], 'table': table['name']}


def _row_dict(row):
    return {header: row['cells'][i] if i < len(row['cells']) else ''
            for i, header in enumerate(row['headers'])}


def _die(rng, sides):
    value = rng.randint(1, sides)
    if type(value) is not int or not 1 <= value <= sides:
        raise ValueError(f'RNG returned {value!r} for d{sides}')
    return value


def _roll_dice(expression, rng):
    match = re.fullmatch(r'\s*(?:(\d+)d(\d+)|(\d+))\s*(?:[×x]\s*([\d,]+))?\s*(?:gp)?\s*', expression)
    if not match:
        raise ValueError(f'Unsupported dice expression: {expression!r}')
    if match.group(3):
        total = int(match.group(3))
    else:
        count, sides = int(match.group(1)), int(match.group(2))
        total = sum(_die(rng, sides) for _ in range(count))
    return total * int((match.group(4) or '1').replace(',', ''))


def _coin_result(expression, rng):
    match = re.fullmatch(r'\s*((?:\d+d\d+|\d+)(?:\s*[×x]\s*[\d,]+)?)\s+(cp|sp|gp|pp)\s*', expression)
    if not match:
        raise ValueError(f'Unsupported coin result: {expression!r}')
    amount = _roll_dice(match.group(1), rng)
    denomination = match.group(2)
    return {'amount': amount, 'denomination': denomination,
            'valueCp': amount * COIN_CP[denomination], 'sourceResult': expression}


def _dice_count(text, rng):
    match = re.fullmatch(r'\s*(\d+d\d+|\d+)\s+(.+?)\s*', text)
    if not match:
        raise ValueError(f'Unsupported treasure quantity: {text!r}')
    return _roll_dice(match.group(1), rng), match.group(2)


@lru_cache(maxsize=1)
def _goods_catalogue():
    """Generator-only names and material variants, keyed by the source percentile bands."""
    return json.loads(Path(__file__).with_name('treasure_goods.json').read_text(encoding='utf-8'))


# (Inclusive d100 ceiling, price percent, label or material index.) Each mean is 100%.
_GEM_SIZE = ((25, 60, 'Small'), (75, 100, 'Medium'), (100, 140, 'Large'))
_GEM_QUALITY = ((10, 50, 'Rough'), (30, 75, 'Included'), (75, 100, 'Clean'),
                (95, 125, 'Nearly flawless'), (100, 200, 'Flawless'))
_ART_MATERIAL = ((25, 75, 0), (75, 100, 1), (100, 125, 2))
_ART_EMBELLISHMENT = ((25, 80, 0), (75, 100, 1), (100, 120, 2))
_ART_CRAFT = ((5, 50, 'Crude'), (25, 75, 'Ordinary'), (75, 100, 'Fine'),
              (95, 125, 'Exceptional'), (100, 150, 'Masterpiece'))
_ART_CONDITION = ((5, 50, 'Damaged'), (20, 75, 'Worn'), (75, 100, 'Intact'),
                  (100, 125, 'Pristine'))


def _goods_bases(result, rng, tables):
    if result == '—':
        return {'kind': 'none', 'items': []}
    count, kind = _dice_count(result, rng)
    table_name = {'gem': 'Gems', 'gems': 'Gems', 'art': 'Art Objects'}.get(kind.casefold())
    if table_name is None:
        raise ValueError(f'Unsupported goods result: {result!r}')
    items = []
    for _ in range(count):
        d100 = _die(rng, 100)
        row = _pick(table_name, d100, 'd%', tables)
        data = _row_dict(row)
        items.append({'kind': 'gem' if table_name == 'Gems' else 'art', 'roll': d100,
                      'bracket': data['d%'], 'baseValueGp': _roll_dice(data['Value'], rng),
                      'averageGp': data['Average'],
                      'source': {'file': SOURCE.name, 'line': row['sourceLine']}})
    return {'kind': kind.casefold(), 'items': items}


# Short phrases for inventory names and visible signs of workmanship for narration.
_CRAFT_PROSE = {
    'Crude': ('roughly made', 'Uneven spacing and unfinished edges betray a hurried hand.'),
    'Ordinary': ('simply made', 'The work is serviceable, with little attention to the finer details.'),
    'Fine': ('finely made', 'The maker took care to keep the lines clean and evenly spaced.'),
    'Exceptional': ('expertly made', 'Even the smallest details show a remarkably steady hand.'),
    'Masterpiece': ('masterfully made', 'The precision of the work would be hard for even a master to match.'),
}


def _art_prose(entry, result, ornament, condition_text):
    if 'decorativeMaterial' in result:
        base = entry['template'].format(result['material'], result['decorativeMaterial'])
    else:
        base = entry['template'].format(result['material'])
    subject = base[0].lower() + base[1:]
    article = 'An' if subject[0] in 'aeiou' else 'A'
    opening = base if entry.get('plural') else f'{article} {subject}'
    phrases = []
    format_values = (result['material'], result.get('decorativeMaterial'))
    sentences = [entry.get('opening', opening + '.').format(*format_values), ornament['description']]
    if 'craftsmanship' not in entry:
        phrase, evidence = _CRAFT_PROSE[result['craftsmanship']]
        phrases.append(phrase)
        sentences.append(evidence)
    if 'condition' not in entry:
        phrases.append(result['condition'].lower())
        sentences.append(condition_text[result['condition']])
    suffix = ' and '.join(phrases) + ', ' if phrases else ''
    name = base + ' — ' + suffix + 'with ' + ornament['name'].lower()
    return dict(baseName=base, name=name, description=' '.join(sentences))


def _appraise_art(item, entry, rng):
    """Price the whole object once. Traits intrinsic to the design are in its base dice.

    Rolled material choices carry the mean-preserving material multiplier: the effective factor is
    the rolled material's raw registry percent divided by the design's expected raw percent, so
    every design's expected multiplier is exactly 1.
    """
    result = dict(item)
    for field in ('weightMaterial', 'weightMaterialNote'):
        if field in entry:
            result[field] = entry[field]
    profile = _goods_catalogue()['Embellishments'][entry['decoration']]
    product = Fraction(1)
    for field, tiers in (('material', _ART_MATERIAL), ('embellishment', _ART_EMBELLISHMENT),
                         ('craftsmanship', _ART_CRAFT), ('condition', _ART_CONDITION)):
        if field in ('craftsmanship', 'condition') and field in entry:
            detail, factor = entry[field], Fraction(100)
        elif field == 'material' and 'primaryMaterialsByCategory' in entry:
            by_category = entry['primaryMaterialsByCategory']
            category_id, category_roll, category_total = uniform_category(list(by_category), rng)
            if category_id not in CATEGORY_LABELS:
                raise ValueError(f'Unknown primary material category: {category_id!r}')
            options = material_options(by_category[category_id])
            detail, material_roll, material_total = weighted_material(options, rng)
            if category_id not in material_categories(detail):
                raise ValueError(f'Material {detail!r} is not assigned to category {category_id!r}')
            result.update(materialCategoryId=category_id,
                          materialCategory=CATEGORY_LABELS[category_id],
                          materialCategoryRoll=category_roll,
                          materialCategoryRollTotal=category_total,
                          materialRoll=material_roll,
                          materialRollTotal=material_total,
                          detailRoll=material_roll)
            percent = material_value_percent(detail, category_id)
            expected = expected_material_percent(by_category)
            result.update(materialPercent=percent, materialCalibrationPercent=float(expected))
            factor = Fraction(percent * 100, 1) / expected
            if 'decorativeMaterials' in entry:
                decorative_material, decorative_roll, decorative_total = uniform_material(
                    entry['decorativeMaterials'], rng)
                result.update(decorativeMaterial=decorative_material,
                              decorativeMaterialRoll=decorative_roll,
                              decorativeMaterialRollTotal=decorative_total)
        else:
            roll = _die(rng, 100)
            result[field + 'Roll'] = roll
            _, percent, detail = next(t for t in tiers if roll <= t[0])
            if field == 'material':
                result['detailRoll'] = roll  # Original material roll field.
                detail = entry['materials'][detail]
                result.update(materialPercent=percent, materialCalibrationPercent=100.0)
            elif field == 'embellishment':
                ornament = profile['options'][detail]
                detail = ornament['name']
            factor = Fraction(percent)
        result[field] = detail
        result[field + 'Multiplier'] = float(factor) / 100
        product *= factor

    result.update(_art_prose(entry, result, ornament, profile['condition']))
    # Multiply all four percentages before rounding once to the nearest copper, half up.
    value_cp = Fraction(item['baseValueGp']) * product / 100 ** 3
    cp = (2 * value_cp.numerator + value_cp.denominator) // (2 * value_cp.denominator)
    return dict(result, multiplier=float(product / 100 ** 4), valueCp=cp, valueGp=cp / 100)


_GEM_PROSE = {
    'Rough': 'The surface is rough and unfinished, hiding much of its colour.',
    'Included': 'Visible inclusions interrupt the colour in several places.',
    'Clean': 'Its colour is clear of obvious blemishes.',
    'Nearly flawless': 'Only close inspection reveals a tiny blemish near the edge.',
    'Flawless': 'Even under magnification there is no visible flaw.',
}


def _appraise_good(item, rng):
    gem = item['kind'] == 'gem'
    pool = _goods_catalogue()['Gems' if gem else 'Art Objects'][item['bracket']]
    entry_roll = _die(rng, len(pool))
    entry = pool[entry_roll - 1]
    if not gem:
        return _appraise_art(dict(item, entryRoll=entry_roll), entry, rng)

    detail_roll = _die(rng, 100)
    _, percent, detail = next(tier for tier in _GEM_QUALITY if detail_roll <= tier[0])
    size_roll = _die(rng, 100)
    _, size_percent, size = next(tier for tier in _GEM_SIZE if size_roll <= tier[0])
    # Size steps of 20% and quality steps of 25% always yield whole percentage points.
    combined = size_percent * percent // 100
    cp = item['baseValueGp'] * combined
    name = f'{size}, {detail.lower()} {entry.lower()}'
    return dict(item, entryRoll=entry_roll, detailRoll=detail_roll, baseName=entry, name=name,
                quality=detail, qualityMultiplier=percent / 100,
                size=size, sizeRoll=size_roll, sizeMultiplier=size_percent / 100,
                description=f'A {size.lower()} {entry.lower()}. {_GEM_PROSE[detail]}',
                multiplier=combined / 100, valueCp=cp, valueGp=cp / 100)


def _appraise_goods(goods, rng):
    items = [_appraise_good(item, rng) for item in goods['items']]
    total = sum(item['valueCp'] for item in items)
    return dict(goods, items=items, totalBaseValueGp=sum(item['baseValueGp'] for item in items),
                totalValueCp=total, totalValueGp=total / 100)


_MUNDANE_SIMPLE_TABLES = {
    'Masterwork common melee weapon': 'Common Melee Weapons',
    'Masterwork uncommon weapon': 'Uncommon Weapons',
    'Masterwork common ranged weapon': 'Common Ranged Weapons',
}


def _mundane_leaf(text, category, rolls, line, rng):
    quantity_match = re.search(r'\((\d+d\d+|\d+) [^,]+,', text)
    quantity = _roll_dice(quantity_match[1], rng) if quantity_match else 1
    if quantity_match:
        rolls.append(quantity)
    price_match = re.search(r', ([\d,]+) gp each\)', text)
    if price_match:
        unit_price = int(price_match[1].replace(',', ''))
    else:
        price_match = re.search(r'\(([\d,]+) gp\)', text)
        unit_price = int(price_match[1].replace(',', '')) if price_match else None
    name = text.partition(' (')[0]
    result = {'kind': 'mundane', 'category': category, 'item': name, 'quantity': quantity,
              'rolls': rolls, 'source': {'file': SOURCE.name, 'line': line},
              'followUpRequired': False}
    if unit_price is not None:
        result['marketPriceEachGp'] = unit_price
        result['totalMarketPriceGp'] = unit_price * quantity
        result['priceCp'] = unit_price * quantity * 100
    field, item_id, detail = _stock_lookup(name, {'gear'}, unit_price)
    if field == 'itemChoices':
        result.update(itemChoices=detail, followUpRequired=True,
                      followUpReason='choose-stock-variant')
    elif field:
        result[field] = item_id
    else:
        result.update(followUpRequired=True, followUpReason='unresolved-catalogue-item')
    return result


def _mundane_item(rng, tables):
    table = _table('Mundane Items', tables)
    main_roll = _die(rng, 100)
    main = _pick('Mundane Items', main_roll, 0, tables)
    label = main['cells'][1]
    parent_index = next(i for i, row in enumerate(table['rows'])
                        if row['line'] == main['sourceLine'])
    end = next((i for i in range(parent_index + 1, len(table['rows']))
                if _range(table['rows'][i]['cells'][0])), len(table['rows']))
    children = table['rows'][parent_index + 1:end]
    if label == 'Weapons':
        subgroup_roll = _die(rng, 100)
        subgroup = next((row for row in children
                         if (bounds := _range(row['cells'][1])) and bounds[0] <= subgroup_roll <= bounds[1]), None)
        if subgroup is None:
            raise ValueError('No mundane weapon subgroup for the rolled result')
        weapon_table = _MUNDANE_SIMPLE_TABLES[subgroup['cells'][2]]
        weapon_roll = _die(rng, 100)
        row = _pick(weapon_table, weapon_roll, 'd%', tables)
        data = _row_dict(row)
        name = data.get('Weapon', '')
        price = data.get('Weapon Cost1', '')
        detail_rolls = [main_roll, subgroup_roll, weapon_roll]
        if name.startswith('Ammunition'):
            weapon_def = _table(weapon_table, tables)
            row_index = next(i for i, r in enumerate(weapon_def['rows'])
                             if r['line'] == row['sourceLine'])
            nested_roll = _die(rng, 100)
            nested = next((r for r in weapon_def['rows'][row_index + 1:]
                           if (bounds := _range(r['cells'][1])) and bounds[0] <= nested_roll <= bounds[1]), None)
            if nested is None:
                raise ValueError('No mundane ammunition type for the rolled result')
            name, price = nested['cells'][2], nested['cells'][3]
            row = {'sourceLine': nested['line']}
            detail_rolls.append(nested_roll)
        name = re.sub(r'(?<=\D)\d+$', '', name).strip()  # Drop source footnote digits.
        price_cp = _price_text_cp(price)
        result = {'kind': 'mundane', 'category': label, 'item': f'{name}, masterwork',
                  'marketPrice': _price_display(price_cp) if price_cp is not None else price,
                  'sourcePriceText': price, 'rolls': detail_rolls,
                  'source': {'file': SOURCE.name, 'line': row['sourceLine']},
                  'followUpRequired': False}
        if price_cp is not None:
            result['priceCp'] = price_cp
        field, item_id, detail = _stock_lookup(f'{name}, masterwork', {'weapon', 'ammunition'}, None)
        if field == 'itemChoices':
            result.update(itemChoices=detail, followUpRequired=True,
                          followUpReason='choose-stock-variant')
        elif field:
            result[field] = item_id
        else:
            result.update(followUpRequired=True, followUpReason='unresolved-catalogue-item')
        return result
    if label.startswith('Armor (roll d%:'):
        size_roll = _die(rng, 100)
        armor_roll = _die(rng, 100)
        row = next((r for r in children if (bounds := _range(r['cells'][1]))
                    and bounds[0] <= armor_roll <= bounds[1]), None)
        if row is None:
            raise ValueError('No mundane armor result for the rolled result')
        item = row['cells'][2]
        source = {'file': SOURCE.name, 'line': row['line']}
        detail_rolls = [main_roll, size_roll, armor_roll]
        if item in {'Darkwood', 'Masterwork shield'}:
            shield_roll = _die(rng, 100)
            nested_rows = []
            row_index = children.index(row)
            for nested in children[row_index + 1:]:
                if nested['cells'][1] and _range(nested['cells'][1]):
                    break
                if _range(nested['cells'][2]):
                    nested_rows.append(nested)
            nested = next((r for r in nested_rows if (bounds := _range(r['cells'][2]))
                           and bounds[0] <= shield_roll <= bounds[1]), None)
            if nested is None:
                raise ValueError(f'No {item.lower()} result for the rolled result')
            prefix = 'Darkwood' if item == 'Darkwood' else 'Masterwork'
            item = f'{prefix} {nested["cells"][3]}'
            source.update(parentLine=row['line'], line=nested['line'])
            detail_rolls.append(shield_roll)
        size = 'Small' if size_roll <= 10 else 'Medium'
        price_match = re.search(r'\(([\d,]+) gp\)', item)
        price = int(price_match[1].replace(',', '')) if price_match else None
        item_name = item.partition(' (')[0]
        result = {'kind': 'mundane', 'category': 'Armor', 'item': item_name, 'size': size,
                  'rolls': detail_rolls, 'source': source, 'followUpRequired': False}
        if price is not None:
            result['marketPriceGp'] = price
            result['priceCp'] = price * 100
            result['marketPrice'] = _price_display(price * 100)
        field, item_id, detail = _stock_lookup(item_name, {'armor', 'shield'}, price)
        if field == 'itemChoices':
            result.update(itemChoices=detail, followUpRequired=True,
                          followUpReason='choose-stock-variant')
        elif field:
            result[field] = item_id
        else:
            result.update(followUpRequired=True, followUpReason='unresolved-catalogue-item')
        return result
    subgroup_roll = _die(rng, 100)
    if label == 'Alchemical item':
        row = next((r for r in children if (bounds := _range(r['cells'][1]))
                    and bounds[0] <= subgroup_roll <= bounds[1]), None)
        if row is None:
            raise ValueError('No alchemical item for the rolled result')
        leaf = row['cells'][2]
        rolls = [main_roll, subgroup_roll]
        if re.search(r'\((\d+d\d+|\d+) [^,]+,', leaf):
            return _mundane_leaf(leaf, label, rolls, row['line'], rng)
    else:
        row = next((r for r in children if (bounds := _range(r['cells'][1]))
                    and bounds[0] <= subgroup_roll <= bounds[1]), None)
        if row is None:
            raise ValueError(f'No mundane item in {label!r} for the rolled result')
        leaf = row['cells'][2]
        rolls = [main_roll, subgroup_roll]
    return _mundane_leaf(leaf, label, rolls, row['line'], rng)


def _stock_choices(row):
    """Preserve the actual spell and stock form of each alternative for the DM."""
    items = _core()['inventory']['itemsById']
    return [{'itemId': key, 'form': items[key]['family'], 'spellId': items[key]['itemUse']['spellId']}
            for key in row['itemIds']]


def _spell_table(spell_type, level):
    """Read a spell-level d100 subtable and attach matching canonical core item IDs."""
    school = 'Arcane' if spell_type == 'arcane' else 'Divine'
    if level == 0:
        level_label = '0'
    elif 10 <= level % 100 <= 20:
        level_label = f'{level}th'
    else:
        level_label = f'{level}{ {1: "st", 2: "nd", 3: "rd"}.get(level % 10, "th")}'
    level_name = f'{level_label}-Level {school} Spells'
    lines = SOURCE.read_text(encoding='utf-8').splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == level_name) + 2
    except StopIteration as exc:
        raise ValueError(f'Missing source spell table: {level_name}') from exc
    rows = []
    for i in range(start, len(lines)):
        line = lines[i]
        if not line.strip() or re.fullmatch(r'\d+(?:st|nd|rd|th)?-Level (?:Arcane|Divine) Spells', line.strip()):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in line.split('\t')]
        bounds = _range(cells[0]) if cells else None
        if not bounds or len(cells) < 2:
            continue
        rows.append({'cells': cells, 'line': i + 1})
    core_table = _core()['inventory']['magicAccessoryTables']['tablesById'][f'{spell_type}-scrolls']
    canonical = [row for row in core_table['rowsById'].values() if row.get('spellLevel') == level]
    for row in rows:
        item = next((item for item in canonical
                     if _normalize_name(item['name']) == _normalize_name(row['cells'][1])), None)
        if item:
            row['itemId'] = item.get('itemId')
            if item.get('itemIds'):
                row['itemChoices'] = _stock_choices(item)
    if not rows:
        raise ValueError(f'No spell rows in source table: {level_name}')
    return {'name': level_name, 'headers': ['d%', 'Spell', 'Market Price'], 'rows': rows}


def _scroll_item(tier, rng, tables):
    scroll_type_roll = _die(rng, 100)
    scroll_type = 'arcane' if scroll_type_roll <= 70 else 'divine'
    count_sides = {'minor': 3, 'medium': 4, 'major': 6}[tier]
    spell_count = _die(rng, count_sides)
    spells = []
    level_rows = []
    for _ in range(spell_count):
        try:
            level_row = _pick('Scroll Spell Levels', _die(rng, 100), tier.title(), tables)
        except ValueError as exc:
            if 'Ambiguous roll' in str(exc):
                return {'tier': tier, 'category': 'Scrolls', 'scrollType': scroll_type,
                        'spellCount': spell_count, 'item': None, 'followUpRequired': True,
                        'followUpReason': 'overlapping-source-roll-ranges',
                        'detail': str(exc), 'source': {'file': SOURCE.name}}
            raise
        level_rows.append(level_row)
        level_text = _row_dict(level_row)['Spell Level']
        level = 0 if level_text == '0' else int(re.match(r'\d+', level_text).group())
        spell_roll = _die(rng, 100)
        spell_table = _spell_table(scroll_type, level)
        choices = [row for row in spell_table['rows'] if _range(row['cells'][0])
                   and _range(row['cells'][0])[0] <= spell_roll <= _range(row['cells'][0])[1]]
        if len(choices) != 1:
            raise ValueError(f'Spell roll {spell_roll} has {len(choices)} results in {spell_table["name"]}')
        row = choices[0]
        spells.append({'level': level, 'name': row['cells'][1], 'roll': spell_roll,
                       'itemId': row.get('itemId'), 'source': {'file': SOURCE.name, 'line': row['line']}})
        if 'itemChoices' in row:
            spells[-1]['itemChoices'] = row['itemChoices']
    unresolved = any(not spell['itemId'] for spell in spells)
    core_rows = _core()['inventory']['magicAccessoryTables']['tablesById'][f'{scroll_type}-scrolls']['rowsById']
    canonical = {(row.get('spellLevel'), _normalize_name(row['name'])): row
                 for row in core_rows.values()}
    price_cp = 0
    priced = True
    for spell in spells:
        entry = canonical.get((spell['level'], _normalize_name(spell['name'])))
        if entry is not None and entry.get('priceCp') is not None:
            spell['priceCp'] = entry['priceCp']
            price_cp += entry['priceCp']
        else:
            priced = False
    result = {'tier': tier, 'category': 'Scrolls', 'scrollType': scroll_type,
              'scrollTypeRoll': scroll_type_roll, 'spellCount': spell_count,
              'spellLevels': [_row_dict(row) for row in level_rows], 'spells': spells,
              'item': f'{scroll_type.title()} scroll ({spell_count} spell'
                      f'{"s" if spell_count != 1 else ""})', 'followUpRequired': unresolved,
              **({'followUpReason': 'unresolved-scroll-spell'} if unresolved else {}),
              'source': {'file': SOURCE.name, 'line': level_rows[0]['sourceLine']}}
    if priced:
        result['priceCp'] = price_cp
        result['marketPrice'] = _price_display(price_cp)
        if spell_count == 1 and spells[0].get('itemId') and 'itemChoices' not in spells[0]:
            result['coreItemId'] = spells[0]['itemId']
    elif not unresolved:
        result.update(followUpRequired=True, followUpReason='unresolved-scroll-price')
    return result


def _random_armor_or_shield(rng, tables, shield):
    table_name = 'Random Shield Type' if shield else 'Random Armor Type'
    roll = _die(rng, 100)
    row = _pick(table_name, roll, 'd%', tables)
    data = _row_dict(row)
    name_key = 'Shield' if shield else 'Armor'
    price_key = 'Shield Cost1' if shield else 'Armor Cost1'
    return data[name_key], data.get(price_key), roll, row['sourceLine']


def _random_weapon(rng, tables):
    type_roll = _die(rng, 100)
    type_row = _pick('Weapon Type Determination', type_roll, 'd%', tables)
    weapon_type = _row_dict(type_row)['Weapon Type']
    table_name = {'common melee weapon': 'Common Melee Weapons',
                  'uncommon weapon': 'Uncommon Weapons',
                  'common ranged weapon': 'Common Ranged Weapons'}[weapon_type.casefold()]
    weapon_roll = _die(rng, 100)
    row = _pick(table_name, weapon_roll, 'd%', tables)
    data = _row_dict(row)
    name = data.get('Weapon', '')
    cost = data['Weapon Cost1']
    line = row['sourceLine']
    rolls = [type_roll, weapon_roll]
    if name.startswith('Ammunition'):
        table = _table(table_name, tables)
        index = next(i for i, entry in enumerate(table['rows']) if entry['line'] == line)
        nested_roll = _die(rng, 100)
        nested = next((entry for entry in table['rows'][index + 1:]
                       if (bounds := _range(entry['cells'][1]))
                       and bounds[0] <= nested_roll <= bounds[1]), None)
        if nested is None:
            raise ValueError('No weapon ammunition type for the rolled result')
        name, cost, line = nested['cells'][2], nested['cells'][3], nested['line']
        rolls.append(nested_roll)
    return name, cost, weapon_type, rolls, line


def _equipment_price(base_cost, enhancement_cost):
    # Masterwork costs may include silver, e.g. a bundle of arrows.
    base = re.fullmatch(r'\+([\d,]+) gp(?: (\d+) sp)?', base_cost)
    bonus = re.fullmatch(r'([\d,]+) gp', enhancement_cost)
    if not base or not bonus:
        return None
    gp = sum(int(m[1].replace(',', '')) for m in (base, bonus))
    return f'{gp:,} gp' + (f' {base[2]} sp' if base[2] else '')


def _abilities(table, count, tier, bonus, rng, tables, rolls, base_item):
    """Expand nested instructions with a bound even for adversarial RNGs."""
    names = []
    weapon = 'Weapon' in table
    for _ in range(64):
        if not count:
            break
        roll = _die(rng, 100)
        rolls.append(roll)
        row = _pick(table, roll, tier.title(), tables)
        name, modifier = row['cells'][3:5]
        if name.startswith('Roll '):
            count += 1  # Replace one pending roll with two.
            continue
        if weapon:
            # Melee ability footnotes 2–4 restrict the eligible damage types.
            allowed = {'2': {'piercing', 'slashing'}, '3': {'bludgeoning'}, '4': {'slashing'}}
            if name[-1:] in allowed:
                types = (base_item or {}).get('physicalDamage', {}).get('typeIds')
                if not types:
                    return names, 'unknown-damage-type'
                if not allowed[name[-1]].intersection(types):
                    continue
                name = name[:-1]
            extra = int(re.fullmatch(r'\+(\d+) bonus', modifier)[1])
            if name in names or bonus + extra > 10:
                continue
            bonus += extra
        if name not in names:
            names.append(name)
        count -= 1
    # Don't claim a final price or compatibility for unvalidated combinations.
    return names, 'ability-roll-limit' if count else 'special-ability-review'


def _resolve_equipment(tier, data, rng, tables, *, weapon):
    label_key = 'Weapon Bonus' if weapon else 'Item'
    label = data[label_key]
    if label.startswith('Specific '):
        kind = label.rstrip('23').title()
        roll = _die(rng, 100)
        row = _pick(kind + 's', roll, tier.title(), tables)
        specific = _row_dict(row)
        price_cp = _price_text_cp(specific['Market Price'])
        result = {'item': specific[kind], 'marketPrice': specific['Market Price'],
                  'rolls': [roll], 'sourceLine': row['sourceLine'], 'followUpRequired': False}
        if price_cp is not None:
            result['priceCp'] = price_cp
        return result

    rolls = []
    if weapon:
        base, cost, weapon_type, rolls, line = _random_weapon(rng, tables)
    # Resolve the enhancement and final equipment type before choosing an ability table.
    pending = 0
    while label.startswith('Special ability') and pending < 12:
        pending += 1
        roll = _die(rng, 100)
        rolls.append(roll)
        table = 'Weapons' if weapon else 'Armor and Shields'
        data = _row_dict(_pick(table, roll, tier.title(), tables))
        label = data[label_key]
    if not label.startswith('+'):
        return {'item': label, 'rolls': rolls, 'followUpRequired': True,
                'followUpReason': 'unresolved-enhancement'}
    enhancement = label.split()[0]
    if not weapon:
        shield = 'shield' in label
        base, cost, roll, line = _random_armor_or_shield(rng, tables, shield)
        rolls.append(roll)
    double = weapon and base.endswith('2')
    if double:
        base = base[:-1]
    base_item = _core_item(base)
    abilities = []
    reason = None
    if pending and weapon and weapon_type == 'Uncommon weapon' and not base_item:
        reason = 'unknown-weapon-category'
    elif pending:
        if weapon:
            ranged = weapon_type == 'Common ranged weapon' or 'Ranged' in (base_item or {}).get('category', '')
            ability_table = 'Ranged Weapon Special Abilities' if ranged else 'Melee Weapon Special Abilities'
        else:
            ability_table = 'Shield Special Abilities' if shield else 'Armor Special Abilities'
        abilities, reason = _abilities(ability_table, pending, tier, int(enhancement), rng,
                                       tables, rolls, base_item)
    if double:
        reason = 'double-weapon-review'
    price = None if reason else _equipment_price(cost, data['Base Price1' if weapon else 'Base Price'])
    name = f'{enhancement} {base}'
    if abilities:
        name += ' (' + ', '.join(abilities) + ')'
    result = {'item': name, 'baseType': base, 'baseTypeCost': cost, 'marketPrice': price,
              'specialAbilities': abilities, 'rolls': rolls, 'sourceLine': line,
              'followUpRequired': price is None}
    if price is not None and (price_cp := _price_text_cp(price)) is not None:
        result['priceCp'] = price_cp
    if reason:
        result['followUpReason'] = reason
    if weapon:
        result['weaponType'] = weapon_type
    if base_item:
        result['baseItemId'] = base_item['id']
    return result


_MAGIC_TABLES = {
    'armor and shields': 'Armor and Shields',
    'weapons': 'Weapons',
    'potions': 'Potions and Oils',
    'rings': 'Rings',
    'rods': 'Rods',
    'scrolls': 'Scroll Spell Levels',
    'staffs': 'Staffs',
    'wands': 'Wands',
}


def _magic_item(tier, rng, tables):
    category_roll = _die(rng, 100)
    category_row = _pick('Random Magic Item Generation', category_roll, tier.title(), tables)
    category_data = _row_dict(category_row)
    category = category_data['Item']
    normalized = category.casefold()
    category_table = None
    tier_column = tier.title()
    if normalized == 'wondrous items':
        category_table = f'{tier.title()} Wondrous Items'
        tier_column = 'd%'
    elif normalized in _MAGIC_TABLES:
        category_table = _MAGIC_TABLES[normalized]
        tier_column = tier.title()
    if normalized == 'scrolls':
        result = _scroll_item(tier, rng, tables)
        result['categoryRoll'] = category_roll
        result['source']['categoryLine'] = category_row['sourceLine']
        return result
    if category_table is None:
        return {'tier': tier, 'categoryRoll': category_roll, 'category': category,
                'followUpRequired': True,
                'source': {'file': SOURCE.name, 'line': category_row['sourceLine']}}
    item_roll = _die(rng, 100)
    try:
        item_row = _pick(category_table, item_roll, tier_column, tables)
    except ValueError as exc:
        if 'Ambiguous roll' not in str(exc):
            raise
        return {'tier': tier, 'categoryRoll': category_roll, 'category': category,
                'itemRoll': item_roll, 'item': None, 'followUpRequired': True,
                'followUpReason': 'overlapping-source-roll-ranges',
                'detail': str(exc), 'source': {'file': SOURCE.name,
                                               'line': category_row['sourceLine']}}
    item_data = _row_dict(item_row)
    if normalized in {'armor and shields', 'weapons'}:
        detail = _resolve_equipment(tier, item_data, rng, tables, weapon=normalized == 'weapons')
        return {'tier': tier, 'categoryRoll': category_roll, 'category': category,
                'itemRoll': item_roll, 'marketPrice': detail.get('marketPrice'), 'details': detail,
                **{k: detail[k] for k in ('item', 'followUpRequired', 'followUpReason',
                                         'priceCp', 'baseItemId', 'coreItemId', 'itemChoices')
                   if k in detail},
                'tableResult': item_data,
                'source': {'file': SOURCE.name, 'line': item_row['sourceLine']}}
    item_name = next(item_data[key] for key in ('Potion or Oil', 'Ring', 'Rod', 'Staff', 'Wand', 'Item')
                     if key in item_data)
    price = item_data['Market Price']
    requires_detail = 'roll again' in item_name.casefold()
    result = {'tier': tier, 'categoryRoll': category_roll, 'category': category,
              'itemRoll': item_roll, 'item': item_name, 'marketPrice': price or None,
              'tableResult': item_data, 'followUpRequired': requires_detail,
              'source': {'file': SOURCE.name, 'line': item_row['sourceLine']}}
    # The last two wand names carry source note numbers, not spell levels.
    if normalized == 'wands':
        result['item'] = re.sub(r'(?<=\D)[12]$', '', item_name)
    canonical = _core_item(result['item'], category=normalized, tier=tier)
    if canonical and canonical.get('itemIds'):
        result.update(itemChoices=_stock_choices(canonical), followUpRequired=True,
                      followUpReason='choose-stock-variant')
    elif not canonical or not canonical.get('itemId'):
        result.update(followUpRequired=True, followUpReason='unresolved-catalogue-item')
    elif price and canonical.get('priceText') and price != canonical['priceText']:
        result.update(followUpRequired=True, followUpReason='conflicting-catalogue-price')
    else:
        result['coreItemId'] = canonical['itemId']
        for field in ('priceCp', 'priceText'):
            if canonical.get(field) is not None:
                result[field] = canonical[field]
    return result


def _item_result(result, rng, tables):
    if result == '—':
        return {'kind': 'none', 'items': []}
    count, tier = _dice_count(result, rng)
    if tier.casefold() == 'mundane':
        return {'kind': 'mundane', 'items': [_mundane_item(rng, tables) for _ in range(count)]}
    if tier.casefold() not in {'minor', 'medium', 'major'}:
        raise ValueError(f'Unsupported item result: {result!r}')
    return {'kind': 'magic', 'tier': tier.casefold(),
            'items': [_magic_item(tier.casefold(), rng, tables) for _ in range(count)]}


def _ordinal(level):
    if 10 <= level % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(level % 10, 'th')
    return f'{level}{suffix}'


def _average_result(tables):
    """Parse the canon 'Average Treasure Results' table for expected-value constants."""
    table = next(t for t in tables if t['name'] == 'Average Treasure Results')
    parsed = {_normalize_name(row['cells'][0]): row['cells'][1] for row in table['rows']}
    major = parsed.get(_normalize_name('Major magic item'), '0 gp')
    match = re.search(r'([\d,]+) gp', major)
    return {'majorItemAverageGp': int(match[1].replace(',', '')) if match else 0}


def treasure_value(level, tables=None):
    if type(level) is not int or level < 1 or level > 30:
        raise ValueError('Treasure level must be an integer from 1 through 30')
    tables = _tables() if tables is None else tables
    base = min(level, 20)
    table = _table('Treasure Values per Encounter', tables)
    row = next((row for row in table['rows'] if row['cells'][0] == str(base)), None)
    if row is None:
        raise ValueError(f'No encounter treasure value for level {base}')
    value_gp = int(row['cells'][1].replace(',', '').removesuffix(' gp'))
    extra_major = 0
    if level > 20:
        for line in SOURCE.read_text(encoding='utf-8').splitlines():
            cells = [cell.strip() for cell in line.split('\t')]
            if len(cells) == 2 and cells[0] == _ordinal(level) and re.fullmatch(r'\+\d+', cells[1]):
                extra_major = int(cells[1])
                break
        else:
            raise ValueError(f'No above-20 magic-item count for level {level}')
    major_average = _average_result(tables)['majorItemAverageGp']
    extra_value = extra_major * major_average
    return {'level': level, 'baseLevel': base, 'baseValueGp': value_gp,
            'valueGp': value_gp + extra_value,
            'additionalMajorItems': extra_major,
            'additionalMajorItemsValueGp': extra_value,
            'majorItemAverageGp': major_average}


def _treasure_outcome(level, roll, roll_column, tables):
    table = _table('Treasure Level', tables)
    active_level = None
    for row in table['rows']:
        label = row['cells'][0].strip()
        if label:
            active_level = label
        if active_level != _ordinal(level):
            continue
        offset = 0 if label else 1
        column = roll_column + offset
        bounds = _range(row['cells'][column]) if column < len(row['cells']) else None
        if bounds and bounds[0] <= roll <= bounds[1]:
            return row['cells'][column + 1], row['line']
    raise ValueError(f'No treasure-table outcome at level {level}, roll {roll}')


def _attach_inventory_weights(items, goods):
    """Project canonical item weight onto treasure entries without inventing missing weights.

    Equipment variants inherit the weight of their canonical base item. Unresolved equipment
    retains ``weightLb: None``; gems and art are then projected by the explicit estimate model in
    ``treasure_weights``. Unknown goods remain null rather than silently weightless.
    """
    catalogue = _core()['inventory']['itemsById']

    def annotate(entry):
        if not isinstance(entry, dict):
            return
        item_id = entry.get('coreItemId') or entry.get('baseItemId') or entry.get('itemId')
        if item_id not in catalogue and isinstance(entry.get('details'), dict):
            details = entry['details']
            item_id = details.get('baseItemId') or details.get('coreItemId') or details.get('itemId')
        if item_id in catalogue:
            weight = catalogue[item_id].get('weightLb')
            entry['weightLb'] = weight
            entry['weightSourceItemId'] = item_id
        else:
            entry['weightLb'] = None
            entry['weightSourceItemId'] = None

    for entry in items.get('items', []):
        annotate(entry)
        annotate(entry.get('details'))
    for entry in goods.get('items', []):
        annotate(entry)
        weight, basis = estimate_good_weight(entry)
        entry['weightLb'] = weight
        entry['weightSourceItemId'] = None
        entry['weightBasis'] = basis


def generate_treasure(level, *, rng=None):
    """Generate a source-table treasure result for encounter CR 1–30.

    ``rng`` may be a ``random.Random`` instance (including a seeded instance) for reproducibility.
    Coins, goods, and mundane items are resolved; magic items are rolled through their tier-specific
    category table. Results that direct to another table or require a campaign-specific choice are
    returned with ``followUpRequired`` instead of guessed. This function previews treasure and
    never mutates campaign or inventory state.
    """
    if type(level) is not int or level < 1 or level > 30:
        raise ValueError('Treasure level must be an integer from 1 through 30')
    rng = rng or random.SystemRandom()
    tables = _tables()
    base_level = min(level, 20)
    coin_roll, goods_roll, items_roll = (_die(rng, 100) for _ in range(3))
    coin_result, coin_line = _treasure_outcome(base_level, coin_roll, 1, tables)
    goods_result, goods_line = _treasure_outcome(base_level, goods_roll, 3, tables)
    items_result, items_line = _treasure_outcome(base_level, items_roll, 5, tables)
    coins = None if coin_result == '—' else _coin_result(coin_result, rng)
    goods = _goods_bases(goods_result, rng, tables)
    items = _item_result(items_result, rng, tables)
    value = treasure_value(level, tables)
    if value['additionalMajorItems']:
        items.setdefault('items', []).extend(_magic_item('major', rng, tables)
                                            for _ in range(value['additionalMajorItems']))
        if items['kind'] == 'none':
            items['kind'] = 'magic'
            items['tier'] = 'major'
        elif items['kind'] != 'magic':
            items['kind'] = 'mixed'  # Mundane plus magic additions.
            items.pop('tier', None)
        elif items.get('tier') != 'major':
            items.pop('tier', None)  # Mixed tiers: each item carries its own.
        items['extraMajorItems'] = value['additionalMajorItems']
    # Draw individual details last so they never shift the encounter's other rolls.
    goods = _appraise_goods(goods, rng)
    _attach_inventory_weights(items, goods)
    return {'level': level, 'treasureValue': value,
            'followUpRequired': (any(item.get('followUpRequired') for item in items['items'])
                                 or any(good.get('followUpRequired')
                                        for good in goods.get('items', []))),
            'rolls': {'coins': coin_roll, 'goods': goods_roll, 'items': items_roll},
            'coins': coins, 'goods': goods, 'items': items,
            'sources': [{'file': SOURCE.name, 'line': coin_line},
                        {'file': SOURCE.name, 'line': goods_line},
                        {'file': SOURCE.name, 'line': items_line}]}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Generate source-backed encounter treasure.')
    parser.add_argument('level', type=int, help='treasure level (encounter CR), 1–30')
    parser.add_argument('--seed', type=int, help='seed for a reproducible result')
    args = parser.parse_args(argv)
    rng = random.Random(args.seed) if args.seed is not None else random.SystemRandom()
    print(json.dumps(generate_treasure(args.level, rng=rng), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
