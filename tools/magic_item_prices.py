"""Source-backed pricing tables for magic arms and armor, and shared price-text parsing."""
import re
from decimal import Decimal

COIN_UNIT_CP = {'pp': 1000, 'gp': 100, 'sp': 10, 'cp': 1}
# The one price-text vocabulary: amounts with optional decimals, bare unit words.
PRICE_AMOUNT_PATTERN = r'(\d[\d,]*(?:\.\d+)?)\s*(pp|gp|sp|cp)'
_PRICE_TEXT = re.compile(
    r'\d[\d,]*(?:\.\d+)? (?:pp|gp|sp|cp)(?: \d[\d,]*(?:\.\d+)? (?:pp|gp|sp|cp))*')
_PRICE_AMOUNTS = re.compile(PRICE_AMOUNT_PATTERN)


def price_to_cp(text, *, strict=True):
    """Parse market-price text ('+302 gp 5 sp', '2 pp', '12.5 gp') into whole copper.

    Strict mode raises on text that is not a price; otherwise None is returned, as
    is a price whose copper total is fractional.
    """
    cleaned = str(text).strip().lstrip('+')
    if not _PRICE_TEXT.fullmatch(cleaned):
        if strict:
            raise ValueError(f'Invalid magic item price: {text}')
        return None
    total = sum(Decimal(amount.replace(',', '')) * COIN_UNIT_CP[unit]
                for amount, unit in _PRICE_AMOUNTS.findall(cleaned))
    return int(total) if total == int(total) else None


def _coins(text):
    return price_to_cp(text)


def split_price_footnote(value):
    """Split a market cell's trailing footnote digit from its price ('1,500 gp2')."""
    match = re.fullmatch(r'(.*(?:gp|sp|cp|pp))(\d*)', value)
    if not match:
        raise ValueError(f'Invalid magic item price cell: {value}')
    return match.groups()


def price_catalog(lines, source, slug, items, effects, caps):
    weapon, armor = 'MAGICAL WEAPON TABLES.txt', 'MAGICAL ARMOR TABLES.txt'
    def rows(file, heading, header=True):
        text = lines(file)
        first, = (i for i, row in enumerate(text) if row == heading)
        for i in range(first + (2 if header else 1), len(text)):
            if '\t' not in text[i]:
                break
            yield source(file, line=i+1), [part.strip() for part in text[i].split('\t')]

    weapon_prices = {str(int(bonus)): dict(priceCp=_coins(price), source=src)
                     for src, (bonus, price) in rows(weapon, 'Table: WEAPONS')}
    armor_prices = {re.fullmatch(r'\+(\d+) armor/shield', bonus)[1]: dict(priceCp=_coins(price), source=src)
                    for src, (bonus, price) in rows(armor, 'Table: ARMOR AND SHIELDS')}
    for table, kind in ((weapon_prices, 'weapon'), (armor_prices, 'armor'), (armor_prices, 'shield')):
        if sorted(map(int, table)) != list(range(1, caps[kind] + 1)):
            raise ValueError(f'Incomplete {kind} enhancement price table')
    masterwork = {}
    for file, table, header, kinds in (
        (weapon, 'Table: COMMON MELEE WEAPONS', True, ('weapon',)),
        (weapon, 'Table: COMMON RANGED WEAPONS', False, ('weapon',)),
        (weapon, 'Table: UNCOMMON WEAPONS', True, ('weapon',)),
        (armor, 'Table: ARMOR/SHIELD TYPE', True, ('armor', 'shield')),
    ):
        for src, (name, price) in rows(file, table, header):
            key = slug(name)
            matches = [item_id for item_id, item in items.items() if item['kind'] in kinds and slug(item['name']) == key]
            if len(matches) > 1 or key in masterwork:
                raise ValueError(f'Ambiguous masterwork row: {name}')
            masterwork[key] = dict(name=name, priceCp=_coins(price), source=src)
            if matches:
                masterwork[key]['baseItemId'] = matches[0]
    property_tables = {}
    conflicts = []
    for key, file, heading, prefix in (
        ('melee', weapon, 'Special Ability\tBase Price Modifier\tSpecial', 'weapon'),
        ('ranged', weapon, 'Table: RANGED WEAPON SPECIAL ABILITIES', 'weapon'),
        ('armor-shield', armor, 'Table: ARMOR SPECIAL ABILITIES', 'armor'),
    ):
        property_tables[key] = options = {}
        for src, (name, modifier, *notes) in rows(file, heading, header=key != 'melee'):
            field = 'bonusEquivalent' if modifier.endswith(' bonus') else 'flatPriceCp'
            amount = int(modifier.split()[0]) if field == 'bonusEquivalent' else _coins(modifier)
            option_id = f'{prefix}-{slug(name)}'
            if option_id in options:
                raise ValueError(f'Duplicate property price: {name}')
            options[option_id] = dict(name=name, **{field: amount}, source=src)
            if notes and notes[0] != '—':
                options[option_id]['restrictionText'] = notes[0]
            if option_id in effects:
                effect = effects[option_id]
                effect.setdefault('pricingSourcesByTable', {})[key] = src
                if field in effect and effect[field] != amount:
                    conflicts.append(dict(effectId=option_id, tableId=key, field=field,
                                          descriptionValue=effect[field], tableValue=amount, source=src))
                else:
                    effect[field] = amount
    specific = {}
    for file, heading, header in ((weapon, 'Specific Weapon\tMarket Price', False),
                                  (armor, 'Table: SPECIFIC ARMORS/SHIELDS', True)):
        for src, (name, price) in rows(file, heading, header):
            key = slug(name)
            if key in specific:
                raise ValueError(f'Duplicate specific item price: {name}')
            specific[key] = dict(name=name, marketPriceCp=_coins(price), status='reference', source=src)
    heads = ['weapon:' + slug(name) for name in ('quarterstaff', 'axe, orc double', 'hammer, gnome hooked',
                                                'sword, two-bladed', 'urgrosh, dwarven', 'flail, dire')]
    return dict(weaponByEffectiveBonus=weapon_prices, armorShieldByEffectiveBonus=armor_prices,
                masterworkByNameId=masterwork, propertyTablesById=property_tables,
                specificItemsById=specific, propertyPriceConflicts=conflicts,
                doubleWeaponItemIds=[key for key in heads if key in items])


def quote_composition(catalog, base, *, material_id, effect_ids, effective_bonus):
    """Quote a supported standard item, not an upgrade or a crafting transaction."""
    pricing = catalog.get('pricing')
    if not pricing or not effective_bonus:
        return dict(status='unavailable', reasonIds=['enhancement-price-not-available'])
    reasons = []
    if material_id:
        reasons.append('material-pricing-not-wired')
    if base['id'] in pricing['doubleWeaponItemIds']:
        reasons.append('double-weapon-head-pricing-not-wired')
    if base['category'] == 'Ammunition':
        reasons.append('ammunition-batch-pricing-not-wired')
    masterwork = next((row for row in pricing['masterworkByNameId'].values()
                       if row.get('baseItemId') == base['id']), None)
    if masterwork is None:
        reasons.append('masterwork-base-price-not-matched')
    effects = catalog['effectsById']
    properties = [effects[key] for key in effect_ids if 'enhancementBonus' not in effects[key]]
    if any(not ({'bonusEquivalent', 'flatPriceCp'} & effect.keys()) for effect in properties):
        reasons.append('property-price-not-known')
    if set(effect_ids) & {row['effectId'] for row in pricing['propertyPriceConflicts']}:
        reasons.append('property-price-sources-disagree')
    table = pricing['weaponByEffectiveBonus' if base['kind'] == 'weapon' else 'armorShieldByEffectiveBonus']
    price = table.get(str(effective_bonus))
    if not price:
        reasons.append('enhancement-price-not-available')
    if reasons:
        return dict(status='needs-review', reasonIds=reasons)
    flat = sum(effect.get('flatPriceCp', 0) for effect in properties)
    magic_base = price['priceCp'] + flat
    rules = catalog['crafting']
    supplies_num, supplies_den = rules['suppliesPriceRatio']
    xp_num, xp_den = rules['xpBasePriceGpRatio']
    supplies, supplies_remainder = divmod(magic_base * supplies_num, supplies_den)
    xp, xp_remainder = divmod(magic_base * xp_num, 100 * xp_den)
    days, days_remainder = divmod(magic_base, 100 * rules['basePriceGpPerDay'])
    rounding_review = bool(supplies_remainder or xp_remainder or (days_remainder and days >= rules['minimumDays']))
    return dict(status='needs-review' if rounding_review else 'quoted',
                reasonIds=['fractional-crafting-quantity'] if rounding_review else [],
                magicEnhancementPriceCp=price['priceCp'], flatPropertiesPriceCp=flat,
                magicBasePriceCp=magic_base, masterworkItemPriceCp=masterwork['priceCp'],
                marketPriceCp=magic_base + masterwork['priceCp'],
                suppliesCp=None if supplies_remainder else supplies, xp=None if xp_remainder else xp,
                workDays=None if days_remainder and days >= rules['minimumDays'] else max(days, rules['minimumDays']),
                workHoursPerDay=rules['workHoursPerDay'],
                sources=[price['source'], masterwork['source'],
                         *(source for effect in properties for source in effect.get('pricingSourcesByTable', {}).values()),
                         *rules['sources']])
