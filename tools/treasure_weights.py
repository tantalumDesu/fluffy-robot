"""Explicit, fail-closed physical-weight estimates for generated treasure goods.

The treasure canon gives no general gem or art-object weights. This module is therefore a
transparent estimate model, not a transcription of canon. Its size profiles, effective material
densities, and approximations are exposed on each result so a DM can replace them with an
adjudicated instance weight. Unknown materials/forms stay unknown; they are never treated as zero.
"""
from __future__ import annotations

import re

from .treasure_materials import material_value_percent

MODEL_ID = 'treasure-goods-physical-estimate-v1'
IN3_TO_CM3 = 16.387064
GRAMS_PER_POUND = 453.59237

# Gem size is represented as a round brilliant's equivalent diameter, solely as a repeatable
# volume convention; actual cuts and dimensions are not specified by TREASURE TABLES.txt.
GEM_DIAMETER_IN = {'Small': 0.25, 'Medium': 0.5, 'Large': 1.0}

# Typical mineral densities (g/cm3), grouped by mineral family. These are deliberately rounded
# model inputs, not item-specific source facts. Only named, recognized families resolve.
_GEM_FAMILIES = {
    'agate': (2.65, ('agate',)),
    'quartz': (2.65, ('quartz', 'amethyst', 'citrine', 'chalcedony', 'chrysoprase',
                      'jasper', 'onyx', 'sard', 'sardonyx', 'aventurine', 'iolite', 'bloodstone',
                      'carnelian', 'peridot',
                      'labradorite', 'moonstone', 'sunstone', 'rutilated', 'tiger eye')),
    'corundum': (4.00, ('sapphire', 'ruby', 'corundum')),
    'beryl': (2.75, ('beryl', 'emerald', 'aquamarine', 'morganite')),
    'garnet': (4.00, ('garnet', 'demantoid')),
    'spinel': (3.60, ('spinel',)),
    'tourmaline': (3.10, ('tourmaline',)),
    'topaz': (3.55, ('topaz',)),
    'diamond': (3.52, ('diamond',)),
    'opal': (2.15, ('opal',)),
    'jade': (3.20, ('jade',)),
    'zircon': (4.65, ('zircon', 'jacinth')),
    'pearl': (2.75, ('pearl',)),
    'coral': (2.70, ('coral',)),
    'amber': (1.08, ('amber',)),
    'jet': (1.30, ('jet',)),
    'obsidian': (2.40, ('obsidian',)),
    'hematite': (5.25, ('hematite',)),
    'azurite': (3.80, ('azurite',)),
    'malachite': (3.80, ('malachite',)),
    'rhodochrosite': (3.60, ('rhodochrosite',)),
    'turquoise': (2.80, ('turquoise',)),
    'lapis lazuli': (2.75, ('lapis lazuli',)),
    'fluorite': (3.18, ('fluorite',)),
    'calcite': (2.71, ('calcite',)),
    'petrified wood': (2.60, ('petrified wood',)),
    'chrysoberyl': (3.70, ('chrysoberyl', 'alexandrite', 'cat\'s-eye')),
    'spodumene': (3.20, ('kunzite',)),
    'apatite': (3.20, ('apatite',)),
    'sphene': (3.55, ('sphene',)),
    'painite': (4.00, ('painite',)),
    'diopside': (3.30, ('diopside',)),
    'tanzanite': (3.50, ('tanzanite',)),
}

# Effective material densities in lb/in3, intentionally rounded. For textiles and paper these
# represent compacted article mass per modeled volume; for hard materials they approximate the
# bulk material density. Mixed material names use their principal named material only.
_MATERIAL_DENSITIES = {
    'gold': 0.698, 'rose gold': 0.698, 'electrum': 0.55, 'silver': 0.379,
    'platinum': 0.774, 'copper': 0.323, 'bronze': 0.320, 'brass': 0.307,
    'pewter': 0.260, 'tin': 0.264, 'lead': 0.410, 'iron': 0.284, 'steel': 0.284,
    'gilt silver': 0.379, 'gilded bronze': 0.320, 'gilt bronze': 0.320,
    'gilded copper': 0.323, 'enamelled silver': 0.379,
    'solid gold': 0.698, 'gold leaf': 0.040, 'gold thread': 0.025,
    'silver thread': 0.025, 'platinum thread': 0.025, 'cloth of gold': 0.035,
    'silk': 0.025, 'velvet': 0.035, 'wool': 0.035, 'linen': 0.025,
    'lace': 0.018, 'leather': 0.040, 'hide': 0.040, 'soft hide': 0.040, 'canvas': 0.035, 'parchment': 0.040, 'vellum': 0.045,
    'paper': 0.035, 'bone': 0.065, 'ivory': 0.065, 'antler': 0.060,
    'horn': 0.060, 'ox horn': 0.060, 'wood': 0.025, 'oak': 0.026,
    'carved oak': 0.026, 'ebony': 0.040, 'boxwood': 0.030, 'rosewood': 0.035,
    'walnut': 0.025, 'pine': 0.018, 'birch': 0.023, 'maple': 0.026,
    'ash': 0.025, 'yew': 0.026, 'cherrywood': 0.024, 'briarwood': 0.030,
    'sandalwood': 0.030, 'reed': 0.012, 'exotic hardwood': 0.030,
    'stone': 0.090, 'marble': 0.097, 'granite': 0.098, 'limestone': 0.092,
    'slate': 0.095, 'alabaster': 0.090, 'soapstone': 0.095, 'jade': 0.116,
    'agate': 0.096, 'amber': 0.039, 'pearl': 0.099, 'lapis lazuli': 0.099,
    'rock crystal': 0.096, 'amethyst': 0.096, 'carnelian': 0.096,
    'glass': 0.090, 'crystal glass': 0.090, 'blue glass': 0.090,
    'coloured glass': 0.090, 'stained glass': 0.090, 'cut glass': 0.090,
    'enamelled glass': 0.090, 'porcelain': 0.086, 'ceramic': 0.086,
    'clay': 0.075, 'terracotta': 0.075, 'stoneware': 0.086,
    'earthenware': 0.075, 'fired clay': 0.075, 'glazed clay': 0.075,
    'sun-dried clay': 0.060, 'coloured stone': 0.090,
    # Rules-derived exotic materials (DMG special materials, dragon craft, core monsters).
    # Mithral and darkwood are stated to weigh about half their mundane counterparts; the rest
    # are plausible model densities for hard organic trophy materials.
    'mithral': 0.142, 'adamantine': 0.380, 'darkwood': 0.013,
    'dragonbone': 0.075, 'dragon ivory': 0.070, 'dragonhide': 0.045,
    'dragon scale': 0.070, 'phase spider silk': 0.018,
}

# Solid-equivalent material volume estimates by object form, in cubic inches. The values are
# illustrative profiles, not dimensions or physical claims from the treasure tables.
_ART_PROFILE_VOLUME_IN3 = {
    'jewellery': 0.35,
    'small_hand_object': 2.0,
    'small_vessel': 8.0,
    'small_container': 10.0,
    'instrument_or_mechanism': 18.0,
    'book_or_document': 24.0,
    'painting_or_panel': 20.0,
    'textile': 12.0,
    'large_textile': 48.0,
    'large_vessel_or_case': 32.0,
    'large_object': 64.0,
    'monumental_object': 160.0,
}


def _norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', str(value).casefold()).strip()


def _gem_density(name):
    normalized = _norm(name)
    matches = [(len(alias), density, family) for family, (density, aliases) in _GEM_FAMILIES.items()
               for alias in aliases if _norm(alias) in normalized]
    if not matches:
        return None
    _, density, family = max(matches)
    return density, family


def _material_density(material):
    normalized = _norm(material)
    # Exact entries win; composite names are resolved by the longest recognized material phrase.
    if normalized in {_norm(key) for key in _MATERIAL_DENSITIES}:
        key = next(key for key in _MATERIAL_DENSITIES if _norm(key) == normalized)
        return _MATERIAL_DENSITIES[key], key
    matches = []
    for key, density in _MATERIAL_DENSITIES.items():
        phrase = _norm(key)
        match = re.search(rf'(?:^| ){re.escape(phrase)}(?: |$)', normalized)
        if match:
            matches.append((match.start(), -len(phrase), density, key))
    if matches:
        _, _, density, key = min(matches)
        return density, key
    gem = _gem_density(material)
    if gem:
        grams_per_cm3, family = gem
        return grams_per_cm3 * IN3_TO_CM3 / GRAMS_PER_POUND, family
    return None


def _has_phrase(text, phrases):
    return any(re.search(rf'(?:^| ){re.escape(_norm(phrase))}(?: |$)', text)
               for phrase in phrases)


def _art_profile(base_name):
    text = _norm(base_name)
    if _has_phrase(text, ('10 lb',)) and _has_phrase(text, ('idol',)):
        return 'large_object'
    if _has_phrase(text, ('necklace', 'ring', 'bracelet', 'brooch', 'earring', 'earrings', 'hairpin',
                          'amulet', 'medallion', 'pendant', 'circlet', 'torc', 'crown', 'diadem',
                          'buckle', 'clasp', 'girdle', 'anklet', 'stopper')):
        return 'jewellery'
    if _has_phrase(text, ('tapestry', 'vestment', 'vestments', 'mask', 'eyepatch', 'fan', 'purse', 'banner',
                          'shawl', 'curtain', 'canopy', 'mantle', 'robe', 'gown', 'veil', 'stole',
                          'glove', 'war standard', 'altar cloth', 'pavilion', 'handkerchief',
                          'bed curtain', 'cloak', 'train')):
        large_textile = ('tapestry', 'canopy', 'war standard', 'bed curtain', 'train')
        return 'large_textile' if _has_phrase(text, large_textile) else 'textile'
    if _has_phrase(text, ('manuscript', 'encyclopaedia', 'treaty', 'book', 'poetic cycle')):
        return 'book_or_document'
    if _has_phrase(text, ('painting', 'painted on', 'portrait', 'chart', 'map', 'triptych',
                          'panel', 'mosaic', 'rose window', 'relief map', 'relief', 'window',
                          'screen', 'moon dial', 'genealogy')):
        return 'painting_or_panel'
    if _has_phrase(text, ('clock', 'astrolabe', 'orrery', 'automaton', 'mechanical', 'instrument',
                          'music box', 'musical', 'hourglass', 'device', 'globe', 'flute', 'lyre',
                          'harp', 'bell')):
        return 'instrument_or_mechanism'
    if _has_phrase(text, ('cabinet', 'casket', 'jewellery box', 'jewelry box', 'case', 'snuffbox',
                          'reliquary', 'urn', 'desk', 'chess set', 'gaming board', 'tea service',
                          'collection of', 'chariot model', 'miniature of a ship')):
        return 'large_vessel_or_case'
    if _has_phrase(text, ('ewer', 'chalice', 'mug', 'cup', 'bowl', 'vase', 'vessel', 'flask',
                          'incense burner', 'perfume', 'basin', 'teapot', 'drinking horn',
                          'candlestick', 'candlesticks', 'platter')):
        return 'small_vessel'
    if _has_phrase(text, ('figurine', 'statuette', 'carving', 'seal', 'whistle', 'pipe', 'token',
                          'dagger', 'sceptre', 'scepter', 'badge', 'comb', 'mirror', 'tablet',
                          'gaming pieces', 'chess knight')):
        return 'small_hand_object'
    if _has_phrase(text, ('statue', 'sculpture', 'idol', 'throne', 'fountain', 'shield', 'breastplate',
                          'armour', 'armor', 'sword', 'longsword', 'axe', 'hammer', 'bow', 'helmet', 'regalia',
                          'war trophy', 'plaque', 'altar', 'bust')):
        monumental = ('throne', 'fountain', 'breastplate', 'armour', 'armor', 'shield',
                      'statue of an emperor', 'single enormous')
        return 'monumental_object' if _has_phrase(text, monumental) else 'large_object'
    return None


def _weight(grams):
    # Four decimal places preserve tiny stones without rounding a real estimate down to zero.
    return round(grams / GRAMS_PER_POUND, 4)


def estimate_good_weight(item):
    """Return (weight_lb, basis); unresolved inputs produce (None, explicit unknown basis)."""
    if item.get('kind') == 'gem':
        size = item.get('size')
        material = item.get('baseName')
        if size not in GEM_DIAMETER_IN:
            return None, dict(status='unknown', modelId=MODEL_ID, reason='unrecognized gem size')
        resolved = _gem_density(material or '')
        if not resolved:
            return None, dict(status='unknown', modelId=MODEL_ID,
                              reason='gem material has no density entry', material=material)
        density, family = resolved
        diameter = GEM_DIAMETER_IN[size]
        volume_in3 = 4 / 3 * 3.141592653589793 * (diameter / 2) ** 3
        grams = volume_in3 * IN3_TO_CM3 * density
        return _weight(grams), dict(status='estimated', modelId=MODEL_ID,
                                    method='equivalent-sphere volume multiplied by typical mineral density',
                                    size=size, equivalentDiameterIn=diameter,
                                    volumeIn3=round(volume_in3, 6), material=material,
                                    materialFamily=family, densityGPerCm3=density,
                                    source='tools/treasure_weights.py model assumptions; size label from TREASURE TABLES.txt')

    if item.get('kind') == 'art':
        selected_material = item.get('material')
        material = item.get('weightMaterial') or selected_material
        base_name = item.get('baseName', '')
        # One art example carries an explicit source weight; preserve it only for the matching
        # solid-gold variant, not the alternative materials in the generator's design.
        if '10 lb' in _norm(base_name) and _norm(material or '') == 'solid gold':
            return 10.0, dict(status='source-listed', modelId=MODEL_ID,
                              method='explicit weight in TREASURE TABLES.txt', material=material,
                              source={'file': 'TREASURE TABLES.txt', 'line': 176})
        profile = _art_profile(base_name)
        resolved = _material_density(material or '') or _material_density(base_name)
        if not profile:
            return None, dict(status='unknown', modelId=MODEL_ID,
                              reason='art form has no size profile', material=material)
        if not resolved:
            return None, dict(status='unknown', modelId=MODEL_ID,
                              reason='art material has no density entry', material=material,
                              sizeProfile=profile)
        density, family = resolved
        volume = _ART_PROFILE_VOLUME_IN3[profile]
        pounds = volume * density
        basis = dict(status='estimated', modelId=MODEL_ID,
                     method='solid-equivalent profile volume multiplied by effective material density',
                     sizeProfile=profile, volumeIn3=volume, material=material,
                     materialFamily=family, densityLbPerIn3=density,
                     source='tools/treasure_weights.py model assumptions')
        if item.get('materialCategoryId'):
            basis['materialCategoryId'] = item['materialCategoryId']
            basis['materialCategory'] = item.get('materialCategory')
            basis['materialValueMultiplier'] = material_value_percent(
                material, item['materialCategoryId']) / 100
            basis['materialBasis'] = 'rolled concrete material within the selected primary-material category'
            if item.get('decorativeMaterial'):
                basis['decorativeMaterial'] = item['decorativeMaterial']
        elif item.get('weightMaterial'):
            basis['materialBasis'] = 'explicit primary material declared by the treasure design'
            basis['materialNote'] = item.get('weightMaterialNote')
            if selected_material and _norm(selected_material) != _norm(material):
                basis['decorativeMaterial'] = selected_material
        return round(pounds, 4), basis
    return None, dict(status='unknown', modelId=MODEL_ID, reason='not a gem or art object')
