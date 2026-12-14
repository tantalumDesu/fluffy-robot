"""Type the TREASURE TABLES.txt roll tables into the core at build time.

The .txt corpus is the intake source and archival record; this builder is the
only place the project reads TREASURE TABLES.txt. At runtime the treasure
generator consumes the typed `treasure` section of dnd-core.json and never
opens a canon file (core-first-design.md). Blocks keep their canon headings and
row lines so every generated result can cite its source cell, and duplicate
headings are preserved as separate blocks (Melee Weapon Special Abilities
appears twice).
"""
from __future__ import annotations

import re

if __package__:
    from .canon_tables import block_tables
else:
    from canon_tables import block_tables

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


def treasure_tables(lines, source):
    """Build the typed `treasure` section from the canon corpus."""
    tables = read_tables(lines)
    if not tables:
        raise ValueError('No treasure tables in source')
    for block in tables:
        if not block['rows']:
            raise ValueError(f"Empty treasure table: {block['name']}")
    spell_tables = read_spell_tables(lines)
    return {
        'source': source('TREASURE TABLES.txt', line=1),
        'tables': tables,
        'spellTablesByKey': spell_tables,
        'aboveTwentiethLevelByLevel': read_above_twentieth(lines),
    }
