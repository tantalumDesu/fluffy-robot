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
from functools import lru_cache
from pathlib import Path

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


def _core_item(name, *, tier=None):
    """Find a canonical item ID in dnd-core.json without inventing aliases."""
    inventory = _core()['inventory']
    key = _normalize_name(name)
    for table in inventory['magicAccessoryTables']['tablesById'].values():
        for row in table['rowsById'].values():
            if _normalize_name(row['name']) == key and row.get('itemId'):
                return row
    catalog = inventory['wondrousItemTables']
    for row in catalog['rowsById'].values():
        if _normalize_name(row['name']) == key and (tier is None or tier in row.get('sourcesByTier', {})):
            return row
    for row in inventory['itemsById'].values():
        if _normalize_name(row.get('name', '')) == key:
            return row
    return None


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
    matches = [t for t in tables if t['name'].casefold() == name.casefold()
               or t['name'].casefold().startswith(name.casefold() + ' ')]
    if not matches:
        raise ValueError(f'Treasure source table not found: {name}')
    return matches[0]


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


def _goods(result, rng, tables):
    if result == '—':
        return {'kind': 'none', 'items': [], 'totalValueGp': 0}
    count, kind = _dice_count(result, rng)
    table_name = {'gem': 'Gems', 'gems': 'Gems', 'art': 'Art Objects'}.get(kind.casefold())
    if table_name is None:
        raise ValueError(f'Unsupported goods result: {result!r}')
    items, total = [], 0
    for _ in range(count):
        d100 = _die(rng, 100)
        row = _pick(table_name, d100, 'd%', tables)
        data = _row_dict(row)
        value = _roll_dice(data['Value'], rng)
        items.append({'kind': kind.rstrip('s'), 'roll': d100, 'valueGp': value,
                      'averageGp': data.get('Average'), 'description': data.get('Examples'),
                      'source': {'file': SOURCE.name, 'line': row['sourceLine']}})
        total += value
    return {'kind': kind.casefold(), 'items': items, 'totalValueGp': total}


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
        return {'kind': 'mundane', 'category': label, 'item': f'{name}, masterwork',
                'marketPrice': price, 'rolls': detail_rolls,
                'source': {'file': SOURCE.name, 'line': row['sourceLine']}, 'followUpRequired': False}
    if label.startswith('Armor (roll d%:'):
        size_roll = _die(rng, 100)
        armor_roll = _die(rng, 100)
        row = next((r for r in children if (bounds := _range(r['cells'][1]))
                    and bounds[0] <= armor_roll <= bounds[1]), None)
        if row is None:
            raise ValueError('No mundane armor result for the rolled result')
        item = row['cells'][2]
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
            item = f'Darkwood {nested["cells"][3]}' if row['cells'][2] == 'Darkwood' else nested['cells'][3]
            detail_rolls.append(shield_roll)
        size = 'Small' if size_roll <= 10 else 'Medium'
        price_match = re.search(r'\(([\d,]+) gp\)', item)
        price = int(price_match[1].replace(',', '')) if price_match else None
        item_name = item.partition(' (')[0]
        result = {'kind': 'mundane', 'category': 'Armor', 'item': item_name, 'size': size,
                  'rolls': detail_rolls, 'source': {'file': SOURCE.name, 'line': row['line']},
                  'followUpRequired': False}
        if price is not None:
            result['marketPriceGp'] = price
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
    return {'tier': tier, 'category': 'Scrolls', 'scrollType': scroll_type,
            'scrollTypeRoll': scroll_type_roll, 'spellCount': spell_count,
            'spellLevels': [_row_dict(row) for row in level_rows], 'spells': spells,
            'item': f'{scroll_type.title()} scroll ({spell_count} spell'
                    f'{"s" if spell_count != 1 else ""})', 'followUpRequired': False,
            'source': {'file': SOURCE.name, 'line': level_rows[0]['sourceLine']}}


def _random_armor_or_shield(rng, tables, shield):
    table_name = 'Random Shield Type' if shield else 'Random Armor Type'
    roll = _die(rng, 100)
    row = _pick(table_name, roll, 'd%', tables)
    data = _row_dict(row)
    name_key = 'Shield' if shield else 'Armor'
    price_key = 'Shield Cost1' if shield else 'Armor Cost1'
    return data[name_key], data.get(price_key), roll, row['sourceLine']


def _resolve_armor_magic(tier, item_data, rng, tables):
    label = item_data.get('Item', '')
    rolls = []
    abilities = []
    if label.startswith('Specific armor') or label.startswith('Specific shield'):
        shield = label.startswith('Specific shield')
        d100 = _die(rng, 100)
        name = 'Specific shield' if shield else 'Specific armor'
        table = 'Specific Shields' if shield else 'Specific Armors'
        row = _pick(table, d100, tier.title(), tables)
        data = _row_dict(row)
        return {'item': data.get('Specific Shield' if shield else 'Specific Armor'),
                'marketPrice': data.get('Market Price'), 'rolls': [d100],
                'sourceLine': row['sourceLine'], 'followUpRequired': False}
    if 'special ability' in label.casefold():
        shield = _die(rng, 100) > 50
        rolls.append(1 if shield else 0)
        ability_table = 'Shield Special Abilities' if shield else 'Armor Special Abilities'
        ability_roll = _die(rng, 100)
        ability_row = _pick(ability_table, ability_roll, tier.title(), tables)
        ability_data = _row_dict(ability_row)
        abilities.append(ability_data.get('Special Ability', ''))
        rolls.append(ability_roll)
        if abilities[-1] == 'Roll twice again2':
            abilities.clear()
            for _ in range(2):
                roll = _die(rng, 100)
                row = _pick(ability_table, roll, tier.title(), tables)
                abilities.append(_row_dict(row).get('Special Ability', ''))
                rolls.append(roll)
        # The table says to roll again for the enhancement bonus; retry special/unique
        # directions until a numeric enhancement result is obtained.
        for _ in range(12):
            bonus_roll = _die(rng, 100)
            bonus_row = _pick('Armor and Shields', bonus_roll, tier.title(), tables)
            bonus_label = _row_dict(bonus_row).get('Item', '')
            rolls.append(bonus_roll)
            if re.match(r'\+\d+', bonus_label):
                break
        else:
            return {'item': label, 'rolls': rolls, 'followUpRequired': True}
        shield = 'shield' in bonus_label.casefold() or ('armor/shield' in bonus_label.casefold() and shield)
    else:
        bonus_label = label
        shield = 'shield' in label.casefold()
        if 'armor/shield' in label.casefold():
            shield = _die(rng, 100) > 50
            rolls.append(1 if shield else 0)
    base, base_cost, type_roll, line = _random_armor_or_shield(rng, tables, shield)
    rolls.append(type_roll)
    enhancement = re.search(r'\+(\d+)', bonus_label)
    pretty = f'+{enhancement.group(1)} {base}' if enhancement else base
    if abilities:
        pretty += ' (' + ', '.join(abilities) + ')'
    base_item = _core_item(base)
    result = {'item': pretty, 'baseType': base, 'marketPrice': item_data.get('Base Price'),
              'baseTypeCost': base_cost, 'specialAbilities': abilities, 'rolls': rolls,
              'followUpRequired': False, 'sourceLine': line}
    if base_item:
        result['baseItemId'] = base_item.get('itemId') or base_item.get('id')
    return result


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
        name, line = nested['cells'][2], nested['line']
        rolls.append(nested_roll)
    return name, weapon_type, rolls, line


def _resolve_weapon_magic(tier, item_data, rng, tables):
    label = item_data.get('Weapon Bonus', '')
    rolls = []
    abilities = []
    if label.casefold().startswith('specific weapon'):
        roll = _die(rng, 100)
        row = _pick('Specific Weapons', roll, tier.title(), tables)
        data = _row_dict(row)
        return {'item': data.get('Specific Weapon'), 'marketPrice': data.get('Market Price'),
                'rolls': [roll], 'sourceLine': row['sourceLine'], 'followUpRequired': False}
    base_name, weapon_type, subtype_rolls, line = _random_weapon(rng, tables)
    rolls.extend(subtype_rolls)
    if 'special ability' in label.casefold():
        ability_table = ('Ranged Weapon Special Abilities'
                         if weapon_type == 'Common ranged weapon' else 'Melee Weapon Special Abilities')
        bonus = None
        for _ in range(12):
            bonus_roll = _die(rng, 100)
            bonus_row = _pick('Weapons', bonus_roll, tier.title(), tables)
            bonus_label = _row_dict(bonus_row).get('Weapon Bonus', '')
            rolls.append(bonus_roll)
            if re.fullmatch(r'\+\d+', bonus_label):
                bonus = bonus_label
                break
        if bonus is None:
            return {'item': label, 'rolls': rolls, 'followUpRequired': True}
        ability_roll = _die(rng, 100)
        ability_row = _pick(ability_table, ability_roll, tier.title(), tables)
        ability = _row_dict(ability_row).get('Special Ability', '')
        abilities.append(ability)
        rolls.append(ability_roll)
        if ability == 'Roll again twice5' or ability == 'Roll again twice2':
            abilities.clear()
            for _ in range(2):
                roll = _die(rng, 100)
                ability_row = _pick(ability_table, roll, tier.title(), tables)
                abilities.append(_row_dict(ability_row).get('Special Ability', ''))
                rolls.append(roll)
    else:
        bonus = label
    name = f'{bonus} {base_name}'
    if abilities:
        name += ' (' + ', '.join(abilities) + ')'
    base_item = _core_item(base_name)
    result = {'item': name, 'baseType': base_name, 'weaponType': weapon_type,
              'specialAbilities': abilities, 'rolls': rolls, 'followUpRequired': False,
              'sourceLine': line}
    if base_item:
        result['baseItemId'] = base_item.get('itemId') or base_item.get('id')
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
    if normalized == 'armor and shields':
        detail = _resolve_armor_magic(tier, item_data, rng, tables)
        return {'tier': tier, 'categoryRoll': category_roll, 'category': category,
                'itemRoll': item_roll, 'item': detail.get('item'),
                'marketPrice': detail.get('marketPrice'), 'details': detail,
                'tableResult': item_data, 'followUpRequired': detail.get('followUpRequired', False),
                'source': {'file': SOURCE.name, 'line': item_row['sourceLine']}}
    if normalized == 'weapons':
        detail = _resolve_weapon_magic(tier, item_data, rng, tables)
        return {'tier': tier, 'categoryRoll': category_roll, 'category': category,
                'itemRoll': item_roll, 'item': detail.get('item'),
                'marketPrice': item_data.get('Base Price1'), 'details': detail,
                'tableResult': item_data, 'followUpRequired': detail.get('followUpRequired', False),
                'source': {'file': SOURCE.name, 'line': item_row['sourceLine']}}
    item_name = next((item_data.get(key) for key in (
        'Potion or Oil', 'Ring', 'Rod', 'Staff', 'Wand', 'Item', 'Weapon', 'Weapon Bonus',
        'Specific Weapon', 'Specific Armor', 'Specific Shield', 'Spell Level')
                      if item_data.get(key)), '')
    price = next((item_data.get(key) for key in
                  ('Market Price', 'Base Price', 'Base Price1', 'Weapon Cost1', 'Armor Cost1')
                  if item_data.get(key)), '')
    requires_detail = any(term in item_name.casefold() for term in
                          ('roll again', 'specific armor', 'specific shield', 'special ability'))
    if normalized in {'armor and shields', 'weapons', 'scrolls'}:
        requires_detail = True
    result = {'tier': tier, 'categoryRoll': category_roll, 'category': category,
              'itemRoll': item_roll, 'item': item_name, 'marketPrice': price or None,
              'tableResult': item_data, 'followUpRequired': requires_detail,
              'source': {'file': SOURCE.name, 'line': item_row['sourceLine']}}
    canonical = _core_item(item_name, tier=tier if normalized == 'wondrous items' else None)
    if canonical:
        result['coreItemId'] = canonical.get('itemId') or canonical.get('id')
        if canonical.get('priceCp') is not None:
            result['priceCp'] = canonical['priceCp']
        if canonical.get('priceText'):
            result['priceText'] = canonical['priceText']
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
        count_rows = {}
        for line in SOURCE.read_text(encoding='utf-8').splitlines():
            match = re.fullmatch(r'(2[1-9]|30)(?:st|nd|rd|th)\t\+(\d+)', line.strip())
            if match:
                count_rows[int(match.group(1))] = int(match.group(2))
        if level not in count_rows:
            raise ValueError(f'No above-20 magic-item count for level {level}')
        extra_major = count_rows[level]
    return {'level': level, 'baseLevel': base, 'valueGp': value_gp,
            'additionalMajorItems': extra_major}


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
    goods = _goods(goods_result, rng, tables)
    items = _item_result(items_result, rng, tables)
    value = treasure_value(level, tables)
    if value['additionalMajorItems']:
        items.setdefault('items', []).extend(_magic_item('major', rng, tables)
                                            for _ in range(value['additionalMajorItems']))
        items['kind'] = 'magic'
        items['extraMajorItems'] = value['additionalMajorItems']
    return {'level': level, 'treasureValue': value,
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
