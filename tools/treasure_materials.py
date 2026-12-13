"""Material taxonomy and rolls for primary art-object materials.

Selection categories are assigned to each design in ``treasure_goods.json``. Category rolls are
uniform among that design's allowed categories; concrete materials are then rolled within the
selected category. Concrete-material value modifiers and effective densities are engine assumptions,
not facts transcribed from the treasure tables.
"""
from __future__ import annotations

import re

CATEGORY_LABELS = {
    'metal': 'metal', 'precious-metal': 'precious metal', 'stone': 'stone',
    'gemstone': 'gemstone', 'glass': 'glass', 'wood': 'wood', 'fabric': 'fabric',
    'bone-horn': 'bone or horn', 'leather': 'leather', 'ceramic': 'ceramic',
    'paper': 'paper or parchment', 'composite': 'composite material',
}

_CATEGORY_VALUE_PERCENT = {
    'metal': 105, 'precious-metal': 135, 'stone': 110, 'gemstone': 150,
    'glass': 85, 'wood': 90, 'fabric': 90, 'bone-horn': 100,
    'leather': 90, 'ceramic': 95, 'paper': 90, 'composite': 110,
}

_VALUE_PERCENT_OVERRIDES = {
    'gold': 150, 'solid gold': 160, 'rose gold': 150, 'platinum': 175,
    'electrum': 130, 'silver': 125, 'gilt silver': 130,
    'diamond': 200, 'diamonds': 200, 'blue diamond': 200, 'blue diamonds': 200,
    'pink diamonds': 200, 'red diamond': 200, 'ruby': 175, 'rubies': 175,
    'star ruby': 185, 'sapphire': 165, 'sapphires': 165, 'star sapphire': 175,
    'emerald': 170, 'emeralds': 170, 'jade': 140, 'ivory': 125,
    'ebony': 120, 'silk': 115, 'gold-thread silk': 125,
    'cloth of gold': 135, 'pearl': 145, 'white': 145, 'pink': 145, 'black': 155, 'black pearl': 155,
}

_METAL_WORDS = (
    'gold', 'silver', 'platinum', 'electrum', 'copper', 'bronze', 'brass', 'pewter',
    'tin', 'lead', 'iron', 'steel', 'metal', 'gilt', 'gilded', 'enamelled silver',
)
_FABRIC_WORDS = (
    'silk', 'linen', 'wool', 'velvet', 'lace', 'cloth', 'canvas', 'gauze', 'thread', 'textile',
    'vestment', 'fabric', 'dyed linen',
)
_WOOD_WORDS = (
    'wood', 'oak', 'ebony', 'boxwood', 'rosewood', 'walnut', 'pine', 'birch', 'maple',
    'cherrywood', 'briarwood', 'sandalwood', 'ash', 'yew', 'reed', 'hardwood',
)
_BONE_WORDS = ('bone', 'ivory', 'antler', 'horn')
_GLASS_WORDS = ('glass',)
_CERAMIC_WORDS = ('porcelain', 'ceramic', 'clay', 'terracotta', 'stoneware', 'earthenware')
_LEATHER_WORDS = ('leather', 'hide')
_PAPER_WORDS = ('paper', 'parchment', 'vellum')
_GEMSTONE_WORDS = (
    'diamond', 'ruby', 'sapphire', 'emerald', 'garnet', 'spinel', 'topaz', 'amethyst',
    'quartz', 'agate', 'pearl', 'opal', 'carnelian',
    'citrine', 'amber', 'coral', 'jet', 'zircon', 'beryl', 'chrysoberyl', 'tourmaline',
    'moonstone', 'malachite', 'obsidian', 'jasper', 'onyx', 'bloodstone', 'peridot',
    'aquamarine', 'corundum', 'crystal', 'rhod', 'fluorite', 'calcite', 'diopside',
    'tanzanite', 'painite', 'stone', 'alabaster', 'granite', 'marble', 'limestone',
    'slate', 'soapstone', 'rock crystal',
)


def _norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', str(value).casefold()).strip()


def _has_word(text, words):
    return any(re.search(rf'(?:^| ){re.escape(_norm(word))}(?: |$)', text) for word in words)


def material_category(material):
    """Infer a broad category for one material label; explicit per-design overrides remain data."""
    text = _norm(material)
    if _has_word(text, _FABRIC_WORDS):
        return 'fabric'
    if _has_word(text, _WOOD_WORDS):
        return 'wood'
    if _has_word(text, _BONE_WORDS):
        return 'bone-horn'
    if _has_word(text, _GLASS_WORDS):
        return 'glass'
    if _has_word(text, _CERAMIC_WORDS):
        return 'ceramic'
    if _has_word(text, _LEATHER_WORDS):
        return 'leather'
    if _has_word(text, _PAPER_WORDS):
        return 'paper'
    if _has_word(text, _METAL_WORDS):
        return 'metal'
    if _has_word(text, _GEMSTONE_WORDS):
        return 'gemstone' if _has_word(text, _GEMSTONE_WORDS[:23]) else 'stone'
    if text in {'black', 'white', 'pink'}:
        return 'gemstone'
    if 'and' in text:
        return 'composite'
    return 'stone'


def material_value_percent(material, category_id=None):
    """Return the model appraisal factor for this concrete material as an integer percent."""
    normalized = _norm(material)
    for key, percent in _VALUE_PERCENT_OVERRIDES.items():
        if _norm(key) == normalized:
            return percent
    category = category_id or material_category(material)
    return _CATEGORY_VALUE_PERCENT[category]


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
    """Choose one concrete material uniformly from an item's category-specific list."""
    if not isinstance(materials, list) or not materials:
        raise ValueError('A material category needs at least one concrete material')
    if len(materials) != len(set(materials)) or any(not isinstance(x, str) or not x for x in materials):
        raise ValueError('Concrete material choices must be distinct nonempty names')
    roll = rng.randint(1, len(materials))
    if type(roll) is not int or not 1 <= roll <= len(materials):
        raise ValueError(f'RNG returned {roll!r} for material range 1..{len(materials)}')
    return materials[roll - 1], roll, len(materials)
