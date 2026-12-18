"""Compare explicit Price/Cost pairs, not purchase prices against bare supplies.

Run from the root with python -m tools.audit_magic_prices [--check].
This is a diagnostic, not a price resolver or a change to crafting rules.
"""
import argparse
import csv
import re
from collections import Counter
from decimal import Decimal
from io import StringIO
from pathlib import Path

from .core_cache import load_core
from .item_creation_jobs import quote_creation
from .organize_core import canon_paths, slug

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'MAGIC-CREATION-COSTS.csv'
FILES = ('WONDROUS ITEMS.txt', 'POTIONS RINGS AND RODS.txt',
         'MAGICAL ARMOR.txt', 'MAGICAL WEAPONS.txt')
PRICE = re.compile(r'([\d,]+) *gp(?: \(([^)]+)\))?')
COST = re.compile(r'([\d,]+) gp(?:(?: and)? (\d+) sp)? \+ ([\d,]+) XP(?: \(([^)]+)\))?')


def number(text):
    return Decimal(text.replace(',', ''))


def source_rows():
    paths = canon_paths()
    for file in FILES:
        heading = None
        for line, text in enumerate(paths[file].read_text().splitlines(), 1):
            if re.match(r'^[A-Z][^:;.]{2,55}:', text):
                heading = text
                name = heading.split(':')[0]
            if '; Cost ' not in text or ' XP' not in text:
                continue
            before, costs = text.split('; Cost ', 1)
            prices = PRICE.findall(before.split('; Price ')[1])
            values = COST.findall(costs)
            if not heading or not prices or len(prices) != len(values) or len(values) != costs.count(' XP'):
                raise ValueError(f'Unparsed price or cost at {file}:{line}')
            for (market, label), (gold, silver, xp, variant) in zip(prices, values):
                if (variant or len(values) > 1) and variant != label:
                    raise ValueError(f'Variant mismatch at {file}:{line}')
                title = name
                if variant:
                    title += ' ' + variant if variant.startswith('+') else f' ({variant})'
                cost_gp = number(gold) + number(silver or '0') / 10
                yield file, line, title, heading, number(market), cost_gp, number(xp)


def reconcile(name, heading, market, gold, xp):
    """Return status, market implied by cost, and the model used. All values in gp or XP."""
    if 'Golem Manual' in name:
        extra = number(re.search(r'book supplies ([\d,]+) XP', heading)[1])
        method = 'XP supplied by book'
    elif name == 'Three Wishes' or re.fullmatch(r'(Manual|Tome) of .+ \+[1-5]', name):
        # Infer, rather than assume, the XP component. This tests consistency only.
        extra = xp - 2 * gold / 25
        method = 'XP above ordinary supplies; no separate gp component'
    elif name == 'Rulership':
        minimum = number(re.search(r'worth at least ([\d,]+) gp', heading)[1])
        if 2 * gold == 25 * xp and market - 2 * gold == minimum:
            return 'conditional', 2 * gold + minimum, 'Minimum physical value supplied separately'
        return 'review', None, 'Check separate physical value'
    elif re.search(r'\([1-9]\d* wish(?:es)?\)', name):
        return 'review', None, 'Stored wishes: no component breakdown established'
    else:
        # If the same physical cost is included once on both sides, it cancels
        # in market - gold. A sub-XP residual is not a confirmed transcription error.
        base = 2 * (market - gold)
        implied = gold + 25 * xp / 2
        residual = xp - base / 25
        method = 'Same physical cost in both totals; no extra XP'
        if not 0 <= base <= market or abs(residual) >= 1:
            return 'mismatch', implied, method
        return ('sub-XP' if residual else 'balanced'), implied, method
    implied = 2 * gold + 5 * extra
    ok = extra >= 0 and xp == 2 * gold / 25 + extra and implied == market
    return ('balanced' if ok else 'mismatch'), implied, method


def catalogue_key(file, name):
    if file == 'WONDROUS ITEMS.txt':
        if 'Golem Manual' in name:
            kind, _, grade = name.partition(' Golem Manual')
            name = 'Golem manual ' + grade.strip(', ') + ' ' + kind
        return 'magic:wondrous:' + slug(name), 'craft-wondrous-item'
    if file == 'POTIONS RINGS AND RODS.txt':
        if name == 'Three Wishes':
            return 'magic:rings:three-wishes', 'forge-ring'
        if name == 'Rulership':
            return 'magic:rods:rulership', 'craft-rod'
        raise ValueError(f'Unknown accessory family: {name}')
    if name.startswith('Slaying Arrow ('):
        name = 'Slaying arrow (greater)' if 'greater' in name else 'Slaying arrow'
    return slug(name), None


def audit(core):
    creation = core['inventory']['magicItemCreation']
    for file, line, name, heading, market, gold, xp in source_rows():
        status, implied, method = reconcile(name, heading, market, gold, xp)
        key, feat = catalogue_key(file, name)
        quote_gp = quote_xp = None
        engine = 'not compared'
        if feat:
            record = creation['creationPricingById'][key]
            quote = quote_creation(core, feat_id=feat, item_id=key)
            quote_gp = Decimal(quote['suppliesCp']) / 100
            quote_xp = quote['xp']
            engine = 'matches' if (quote_gp, quote_xp) == (gold, xp) else 'differs'
        else:
            record = creation['pricing']['specificItemsById'][key]
        listed = Decimal(record['marketPriceCp']) / 100
        yield {'Item': name, 'Source arithmetic': status, 'Engine vs cost': engine,
               'Catalogue vs prose': 'matches' if listed == market else 'differs',
               'Market gp': market, 'Catalogue gp': listed, 'Prose cost gp': gold,
               'Prose cost XP': xp, 'Model market gp': implied,
               'Market minus model gp': market - implied if implied is not None else None,
               'Quoted supplies gp': quote_gp, 'Quoted XP': quote_xp,
               'Model': method, 'Prose file': file, 'Line': line, 'Catalogue key': key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the report, not absence of findings')
    args = parser.parse_args()
    rows = sorted(audit(load_core()), key=lambda r: r['Item'])
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        if OUTPUT.read_text() != buffer.getvalue():
            raise SystemExit(f'{OUTPUT.name} is stale')
    else:
        OUTPUT.write_text(buffer.getvalue())
    for field in ('Source arithmetic', 'Engine vs cost', 'Catalogue vs prose'):
        print(field, dict(Counter(row[field] for row in rows)))


if __name__ == '__main__':
    main()
