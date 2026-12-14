"""Type the TREASURE TABLES.txt roll tables into the core at build time.

The .txt corpus is the intake source and archival record; this builder is the
only place the project reads TREASURE TABLES.txt. At runtime the treasure
generator consumes the typed `treasure` section of dnd-core.json and never
opens a canon file (core-first-design.md). Blocks keep their canon headings and
row lines so every generated result can cite its source cell, and duplicate
headings are preserved as separate blocks (Melee Weapon Special Abilities
appears twice).

The build also bakes the deterministic runtime derivations into the section:
catalogue matches for every roll-table row name (`coreItemMatchesByQueryId`,
`stockMatchesByQueryId`), the scroll-stock item IDs on the spell subtables,
the 'Average Treasure Results' constants, and the goods-material calibration
per art design. `tools/treasure_resolution.py` holds the reference matcher the
bake runs.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction
from pathlib import Path

if __package__:
    from .canon_tables import block_tables
    from .treasure_materials import expected_material_percent
    from .treasure_resolution import (core_queries, goods_template_id, match_core_item, match_stock,
                                      normalize_name, stock_queries)
else:
    from canon_tables import block_tables
    from treasure_materials import expected_material_percent
    from treasure_resolution import (core_queries, goods_template_id, match_core_item, match_stock,
                                     normalize_name, stock_queries)

SPELL_HEADING = re.compile(r'^(\d+)(?:st|nd|rd|th)?-Level (Arcane|Divine) Spells$')
ORDINAL = re.compile(r'^\d+(?:st|nd|rd|th)$')
BONUS_COUNT = re.compile(r'^\+\d+$')
RANGE = re.compile(r'(\d{1,3})(?:\s*[-\u2013]\s*(\d{1,3}))?')


def _range_cell(cell):
    cell = cell.strip()
    if not cell or cell in {'\u2014', '-'}:
        return None
    match = RANGE.fullmatch(cell)
    return (int(match.group(1)), int(match.group(2) or match.group(1))) if match else None


def read_tables(lines):
    """The headed roll tables, in file order, with duplicate names preserved."""
    return block_tables(lines)


def read_spell_tables(lines):
    """The untabled 'Nth-Level Arcane/Divine Spells' d100 subtables by key.

    Keys are '{arcane|divine}-{level}' (for example 'arcane-1'); rows carry
    their canon line numbers like every other block.
    """
    found = {}
    for index, line in enumerate(lines):
        match = SPELL_HEADING.fullmatch(line.strip())
        if not match:
            continue
        level, school = match.group(1), match.group(2).lower()
        rows = []
        for cursor in range(index + 2, len(lines)):
            raw = lines[cursor]
            if not raw.strip() or SPELL_HEADING.fullmatch(raw.strip()):
                if rows:
                    break
                continue
            cells = [cell.strip() for cell in raw.split('\t')]
            if not cells or not _range_cell(cells[0]) or len(cells) < 2:
                continue
            rows.append({'cells': cells, 'line': cursor + 1})
        if not rows:
            raise ValueError(f'No spell rows in source table: {line.strip()}')
        key = f'{school}-{level}'
        if key in found:
            raise ValueError(f'Duplicate source spell table: {key}')
        found[key] = {'name': line.strip(), 'headers': ['d%', 'Spell', 'Market Price'],
                      'rows': rows}
    return found


def read_above_twentieth(lines):
    """The above-20th-level major-item counts ('21st' -> '+1' means one)."""
    found = {}
    for index, line in enumerate(lines):
        cells = [cell.strip() for cell in line.split('\t')]
        if len(cells) == 2 and ORDINAL.fullmatch(cells[0]) and BONUS_COUNT.fullmatch(cells[1]):
            found[cells[0]] = int(cells[1][1:])
    if not found:
        raise ValueError('No above-twentieth-level rows in source')
    return found


def average_results(block):
    """The 'Average Treasure Results' rows keyed by normalized label."""
    found = {}
    for row in block['rows']:
        label = row['cells'][0]
        value = row['cells'][1] if len(row['cells']) > 1 else ''
        gp = re.search(r'([\d,]+) gp', value)
        found[normalize_name(label)] = {
            'label': label, 'valueText': value, 'line': row['line'],
            'averageGp': int(gp[1].replace(',', '')) if gp else None}
    if not found:
        raise ValueError('No average-result rows in source')
    return found


def stock_choices(row, items):
    """Preserve the actual spell and stock form of each alternative for the DM."""
    return [{'itemId': key, 'form': items[key]['family'], 'spellId': items[key]['itemUse']['spellId']}
            for key in row['itemIds']]


def annotate_spell_rows(spell_tables, *, stock, items):
    """Attach matching canonical core item IDs and prices to each spell subtable row."""
    for key, typed in spell_tables.items():
        spell_type, level = key.split('-')
        core_table = stock[f'{spell_type}-scrolls']
        canonical = [row for row in core_table['rowsById'].values()
                     if row.get('spellLevel') == int(level)]
        priced = {}
        for entry in core_table['rowsById'].values():
            priced[(entry.get('spellLevel'), normalize_name(entry['name']))] = entry
        for row in typed['rows']:
            item = next((item for item in canonical
                         if normalize_name(item['name']) == normalize_name(row['cells'][1])), None)
            if item:
                row['itemId'] = item.get('itemId')
                if item.get('itemIds'):
                    row['itemChoices'] = stock_choices(item, items)
            entry = priced.get((int(level), normalize_name(row['cells'][1])))
            if entry is not None and entry.get('priceCp') is not None:
                row['priceCp'] = entry['priceCp']
    return spell_tables


def goods_catalogue():
    return json.loads(Path(__file__).with_name('treasure_goods.json').read_text(encoding='utf-8'))


def goods_section(goods, source):
    """Type the generator's goods designs (intake: tools/treasure_goods.json).

    Each art design with primary materials carries its precomputed mean-preserving
    material calibration; caller-supplied designs compute their own.
    """
    designs_by_band, seen = {}, set()
    for band, entries in goods['Art Objects'].items():
        typed = []
        for entry in entries:
            record = json.loads(json.dumps(entry))  # Deep copy the intake record.
            if 'primaryMaterialsByCategory' in entry:
                key = goods_template_id(entry['template'])
                if key in seen:
                    raise ValueError(f'Duplicate art design template: {entry["template"]!r}')
                seen.add(key)
                expected = expected_material_percent(entry['primaryMaterialsByCategory'])
                record['materialCalibration'] = {
                    'numerator': expected.numerator, 'denominator': expected.denominator}
            typed.append(record)
        designs_by_band[band] = typed
    return {
        'source': source('tools/treasure_goods.json'),
        'gemNamesByBand': {band: list(names) for band, names in goods['Gems'].items()},
        'artDesignsByBand': designs_by_band,
        'embellishmentsById': {key: value for key, value in goods['Embellishments'].items()},
    }


def bake_matches(blocks, *, items, wondrous_rows, accessory_tables):
    """Resolve every roll-table row name once, at build time."""
    core_matches, stock_matches = {}, {}
    for query_id, hint in core_queries(blocks).items():
        found = match_core_item(hint['name'], category=hint['category'], tier=hint['tier'],
                               items=items, wondrous_rows=wondrous_rows,
                               accessory_tables=accessory_tables)
        core_matches[query_id] = ({'outcome': 'match', 'rowId': found[0]} if found
                                  else {'outcome': 'no-match'})
    for query_id, hint in stock_queries(blocks).items():
        field, item_id, detail = match_stock(hint['name'], set(hint['kinds']), hint['priceGp'],
                                             items=items)
        if field == 'itemChoices':
            stock_matches[query_id] = {'outcome': 'choices', 'choices': detail}
        elif field:
            stock_matches[query_id] = {'outcome': 'match', 'field': field, 'itemId': item_id}
        else:
            stock_matches[query_id] = {'outcome': 'no-match'}
    return core_matches, stock_matches


def treasure_tables(lines, source, *, items=None, accessory_tables=None, wondrous_rows=None,
                    goods=None):
    """Build the typed `treasure` section from the canon corpus."""
    tables = read_tables(lines)
    if not tables:
        raise ValueError('No treasure tables in source')
    for block in tables:
        if not block['rows']:
            raise ValueError(f"Empty treasure table: {block['name']}")
    spell_tables = annotate_spell_rows(read_spell_tables(lines),
                                       stock=accessory_tables, items=items)
    by_name = {block['name']: block for block in tables}
    section = {
        'source': source('TREASURE TABLES.txt', line=1),
        'tables': tables,
        'spellTablesByKey': spell_tables,
        'aboveTwentiethLevelByLevel': read_above_twentieth(lines),
        'averageResultsByLabelId': average_results(by_name['Average Treasure Results']),
    }
    if items is not None:
        core_matches, stock_matches = bake_matches(
            tables, items=items, wondrous_rows=wondrous_rows, accessory_tables=accessory_tables)
        section['coreItemMatchesByQueryId'] = core_matches
        section['stockMatchesByQueryId'] = stock_matches
    if goods is not None:
        section['goodsCatalogue'] = goods_section(goods, source)
    return section
