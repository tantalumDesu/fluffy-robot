"""Material registry and weighted selection for primary art-object materials.

Selection categories are assigned to each design in ``treasure_goods.json``. Category rolls are
uniform among that design's allowed categories; concrete materials are then rolled within the
selected category using that design's per-material weights. Every concrete material carries an
explicit category and appraisal percent in ``MATERIALS`` below, so variant labels such as
"diamond-set platinum" can never be appraised at a base-metal value.

Appraisal percents and weights are engine assumptions, not facts transcribed from the treasure
tables. Weights express how plausible a material is for a given design: common materials roll more
often than premium ones (``default_weight``), and exotic materials are always rare. The effective
material multiplier is mean-preserving per design: it equals the raw factor divided by the design's
expected raw factor, so the expected multiplier over all of that design's material rolls is exactly
1. Art values therefore stay paced to the source bracket dice while individual appraisals still
vary.

Campaign agnostic: materials may borrow ideas from the rules (the DMG special materials, dragon
craft, core monsters) but nothing with a firm campaign identity.
"""
from __future__ import annotations

import re
from fractions import Fraction

CATEGORY_LABELS = {
    'metal': 'metal', 'precious-metal': 'precious metal', 'stone': 'stone',
    'gemstone': 'gemstone', 'glass': 'glass', 'wood': 'wood', 'fabric': 'fabric',
    'bone-horn': 'bone or horn', 'leather': 'leather', 'ceramic': 'ceramic',
    'paper': 'paper or parchment', 'composite': 'composite material',
}

# Canonical name -> (category id, appraisal percent). Lookup normalises case and punctuation, so
# catalogue spellings such as "Gilt silver" and "gilt silver" share one registry entry.
MATERIALS = {
    # Metal: base metals below 100, then silver, electrum, gold and platinum tiers, then exotics.
    'lead': ('metal', 90),
    'tin': ('metal', 95),
    'pewter': ('metal', 100),
    'iron': ('metal', 100),
    'copper': ('metal', 105),
    'bronze': ('metal', 110),
    'brass': ('metal', 110),
    'polished bronze': ('metal', 115),
    'gilded copper': ('metal', 115),
    'steel': ('metal', 115),
    'gilt bronze': ('metal', 120),
    'gilded bronze': ('metal', 120),
    'silver': ('metal', 125),
    'gilt silver': ('metal', 130),
    'electrum': ('metal', 130),
    'rock crystal with gold inclusions': ('metal', 135),
    'enamelled silver': ('metal', 135),
    'gold and silver': ('metal', 140),
    'gold-backed silver': ('metal', 140),
    'gold': ('metal', 150),
    'rose gold': ('metal', 150),
    'sapphire-set silver': ('metal', 150),
    'gold and jade': ('metal', 155),
    'solid gold': ('metal', 160),
    'ruby-set gold': ('metal', 165),
    'ruby-studded gold': ('metal', 165),
    'sapphire-inlaid gold': ('metal', 165),
    'gem-set gold': ('metal', 170),
    'emerald-set gold': ('metal', 175),
    'platinum': ('metal', 175),
    'adamantine': ('metal', 200),
    'diamond-set platinum': ('metal', 190),
    'mithral': ('metal', 225),
    # Wood.
    'reed': ('wood', 85),
    'pine': ('wood', 85),
    'birch': ('wood', 90),
    'ash': ('wood', 90),
    'oak': ('wood', 95),
    'carved oak': ('wood', 95),
    'oak panel': ('wood', 95),
    'maple': ('wood', 95),
    'cherrywood': ('wood', 100),
    'yew': ('wood', 100),
    'walnut': ('wood', 100),
    'boxwood': ('wood', 100),
    'briarwood': ('wood', 105),
    'ebony and boxwood': ('wood', 110),
    'rosewood': ('wood', 115),
    'sandalwood': ('wood', 115),
    'ebony': ('wood', 120),
    'exotic hardwood': ('wood', 120),
    'ivory-inlaid ebony': ('wood', 135),
    'gold-inlaid ebony': ('wood', 140),
    'darkwood': ('wood', 160),
    # Fabric.
    'canvas': ('fabric', 85),
    'linen': ('fabric', 90),
    'wool': ('fabric', 90),
    'dyed linen': ('fabric', 95),
    'fine wool': ('fabric', 100),
    'velvet': ('fabric', 105),
    'lace': ('fabric', 105),
    'silk': ('fabric', 115),
    'silver-thread silk': ('fabric', 120),
    'silk gauze': ('fabric', 120),
    'gold-thread silk': ('fabric', 125),
    'gold-leaf silk': ('fabric', 130),
    'cloth of gold': ('fabric', 135),
    'gold-thread lace': ('fabric', 135),
    'platinum-thread silk': ('fabric', 140),
    'phase spider silk': ('fabric', 150),
    'pearl-sewn cloth of gold': ('fabric', 155),
    # Stone.
    'soapstone': ('stone', 95),
    'limestone': ('stone', 100),
    'granite': ('stone', 105),
    'coloured stone': ('stone', 105),
    'slate': ('stone', 105),
    'alabaster': ('stone', 115),
    'obsidian': ('stone', 115),
    'veined alabaster': ('stone', 120),
    'marble': ('stone', 120),
    'rock crystal': ('stone', 125),
    'lapis lazuli': ('stone', 125),
    'aquamarine': ('stone', 130),
    'lapis lazuli and marble': ('stone', 130),
    'jade': ('stone', 140),
    'dragon scale': ('stone', 180),
    # Gemstone accents used as art-object materials.
    'agate': ('gemstone', 110),
    'carnelian': ('gemstone', 115),
    'jet': ('gemstone', 115),
    'amber': ('gemstone', 125),
    'coral': ('gemstone', 125),
    'amethyst': ('gemstone', 130),
    'opal': ('gemstone', 140),
    'pearl': ('gemstone', 145),
    'white': ('gemstone', 145),
    'pink': ('gemstone', 145),
    'black': ('gemstone', 155),
    'sapphire': ('gemstone', 165),
    'emerald': ('gemstone', 170),
    'ruby': ('gemstone', 175),
    'diamond': ('gemstone', 200),
    # Bone and horn.
    'bone': ('bone-horn', 95),
    'antler': ('bone-horn', 95),
    'horn': ('bone-horn', 95),
    'ox horn': ('bone-horn', 95),
    'ivory': ('bone-horn', 125),
    'jade and ivory': ('bone-horn', 135),
    'gold-leaf ivory': ('bone-horn', 145),
    'dragon ivory': ('bone-horn', 170),
    'dragonbone': ('bone-horn', 180),
    # Leather.
    'leather': ('leather', 90),
    'soft hide': ('leather', 90),
    'dyed leather': ('leather', 95),
    'tooled leather': ('leather', 100),
    'dragonhide': ('leather', 175),
    # Ceramic.
    'sun-dried clay': ('ceramic', 80),
    'clay': ('ceramic', 85),
    'fired clay': ('ceramic', 90),
    'terracotta': ('ceramic', 90),
    'earthenware': ('ceramic', 90),
    'ceramic': ('ceramic', 95),
    'glazed clay': ('ceramic', 95),
    'stoneware': ('ceramic', 100),
    'porcelain': ('ceramic', 115),
    'gilded porcelain': ('ceramic', 130),
    # Glass.
    'glass': ('glass', 85),
    'blown glass': ('glass', 85),
    'coloured glass': ('glass', 85),
    'tinted glass': ('glass', 85),
    'blue glass': ('glass', 90),
    'stained glass': ('glass', 95),
    'cut glass': ('glass', 100),
    'enamelled glass': ('glass', 105),
    'crystal glass': ('glass', 110),
    'gold-backed glass': ('glass', 115),
    # Paper.
    'paper': ('paper', 85),
    'parchment': ('paper', 90),
    'vellum': ('paper', 100),
    'gilded vellum': ('paper', 125),
}

# Rules-derived premium materials (DMG special materials, dragon craft, core monsters). They are
# offered as rare options on suitable designs, never as a campaign-identity statement.
EXOTIC_MATERIALS = frozenset({
    'adamantine', 'darkwood', 'dragonbone', 'dragon ivory', 'dragonhide', 'dragon scale',
    'mithral', 'phase spider silk',
})

# Some materials plausibly serve more than one categorical role (dragon scale works as a hard
# stone-like inlay material and as a seal stone). The registry category stays canonical.
EXTRA_CATEGORIES = {
    'dragon scale': frozenset({'gemstone'}),
}


def _norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', str(value).casefold()).strip()


_REGISTRY = {_norm(name): entry for name, entry in MATERIALS.items()}
_EXOTIC = {_norm(name) for name in EXOTIC_MATERIALS}
_EXTRA_CATEGORIES = {_norm(name): categories for name, categories in EXTRA_CATEGORIES.items()}


def material_categories(material):
    """Return every category id this material may serve, its registry category first."""
    key = _norm(material)
    entry = _REGISTRY.get(key)
    if entry is None:
        raise ValueError(f'Unknown material {material!r}: register it in MATERIALS first')
    return (entry[0],) + tuple(sorted(_EXTRA_CATEGORIES.get(key, ())))


def material_category(material):
    """Return the registry category for one concrete material name."""
    return material_categories(material)[0]


def material_value_percent(material, category_id=None):
    """Return the model appraisal factor for this concrete material as an integer percent."""
    key = _norm(material)
    entry = _REGISTRY.get(key)
    if entry is None:
        raise ValueError(f'Unknown material {material!r}: register it in MATERIALS first')
    category, percent = entry
    if category_id is not None and category_id not in material_categories(material):
        raise ValueError(f'Material {material!r} is not assigned to category {category_id!r}')
    return percent


def default_weight(material, percent):
    """Documented weighting policy for catalogue curation: common materials outroll premium ones.

    Exotic materials are always rare. Among ordinary materials the weight steps down as the
    appraisal factor rises, so a design's most modest plausible material is its most common form
    and premium forms are occasional finds. Designs may override these weights explicitly.
    """
    if _norm(material) in _EXOTIC:
        return 1
    for ceiling, weight in ((100, 6), (115, 5), (135, 4), (155, 3), (185, 2)):
        if percent <= ceiling:
            return weight
    return 1


def material_options(entries):
    """Normalise one category's material list to distinct (name, weight) options.

    Accepts plain names (weight 1) or ``{'name': ..., 'weight': n}`` mappings with integer
    weights of at least 1.
    """
    if not isinstance(entries, list) or not entries:
        raise ValueError('A material category needs at least one concrete material')
    options = []
    for entry in entries:
        if isinstance(entry, str):
            name, weight = entry, 1
        elif isinstance(entry, dict) and set(entry) == {'name', 'weight'}:
            name, weight = entry['name'], entry['weight']
        else:
            raise ValueError(f'Material option must be a name or a name/weight mapping: {entry!r}')
        if not isinstance(name, str) or not name:
            raise ValueError('Concrete material choices must be nonempty names')
        if type(weight) is not int or weight < 1:
            raise ValueError(f'Material weight must be an integer of at least 1: {entry!r}')
        options.append((name, weight))
    if len({_norm(name) for name, _ in options}) != len(options):
        raise ValueError('Concrete material choices must be distinct')
    return options


def weighted_material(options, rng):
    """Choose one concrete material by weight from an item's category-specific options."""
    total = sum(weight for _, weight in options)
    roll = rng.randint(1, total)
    if type(roll) is not int or not 1 <= roll <= total:
        raise ValueError(f'RNG returned {roll!r} for material range 1..{total}')
    running = 0
    for name, weight in options:
        running += weight
        if roll <= running:
            return name, roll, total
    raise ValueError(f'No material for roll {roll} in weighted options {options!r}')


def expected_material_percent(by_category):
    """Return the design's expected raw material percent as an exact Fraction.

    Categories are chosen uniformly; within a category materials are chosen by weight. The result
    is the divisor that makes the effective material multiplier mean-preserving.
    """
    if not isinstance(by_category, dict) or not by_category:
        raise ValueError('Primary material categories must be a nonempty mapping')
    total = Fraction(0)
    for category_id, entries in by_category.items():
        if category_id not in CATEGORY_LABELS:
            raise ValueError(f'Unknown primary material category: {category_id!r}')
        options = material_options(entries)
        weight_sum = sum(weight for _, weight in options)
        subtotal = sum(weight * material_value_percent(name, category_id)
                       for name, weight in options)
        total += Fraction(subtotal, weight_sum)
    return total / len(by_category)


def uniform_category(categories, rng):
    """Pick one allowed category uniformly and return its roll and total."""
    if not isinstance(categories, list) or not categories:
        raise ValueError('Primary material categories must be a nonempty list')
    if len(categories) != len(set(categories)) or any(c not in CATEGORY_LABELS for c in categories):
        raise ValueError('Primary material categories must be distinct known category IDs')
    roll = rng.randint(1, len(categories))
    if type(roll) is not int or not 1 <= roll <= len(categories):
        raise ValueError(f'RNG returned {roll!r} for category range 1..{len(categories)}')
    return categories[roll - 1], roll, len(categories)


def uniform_material(materials, rng):
    """Choose one decorative material uniformly from a plain list of names."""
    if not isinstance(materials, list) or not materials:
        raise ValueError('A material list needs at least one concrete material')
    if len(materials) != len(set(materials)) or any(not isinstance(x, str) or not x for x in materials):
        raise ValueError('Concrete material choices must be distinct nonempty names')
    roll = rng.randint(1, len(materials))
    if type(roll) is not int or not 1 <= roll <= len(materials):
        raise ValueError(f'RNG returned {roll!r} for material range 1..{len(materials)}')
    return materials[roll - 1], roll, len(materials)
