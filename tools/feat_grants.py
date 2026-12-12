"""Project confirmed feat selections without spending actions or uses."""
import re


def feat_effects(core, picks, keys):
    catalog = core['effects']['featEffectsByFeatId']
    return [(effect, pick.get('choices', {})) for pick in picks if pick['featId'] in keys
            for effect in catalog.get(pick['featId'], ())]


def weapon_proficiency_grants(core, picks):
    items = core['inventory']['itemsById']
    rules = core['feats']['byId']
    result = set()
    for pick in picks:
        feat = rules.get(pick['featId'], {})
        grant = feat.get('weaponProficiencyGrant')
        if not grant:
            continue
        if feat.get('selection', {}).get('choiceKey') is None:
            # A whole-category grant (simple-weapon-proficiency's prose has no
            # weapon choice): every catalogue weapon of that category is held.
            result |= {item_id for item_id, item in items.items()
                       if item.get('kind') == 'weapon' and item.get('proficiency') == grant['category']}
            continue
        key = pick.get('choices', {}).get('weaponId')
        item = items.get(key, {})
        if item.get('kind') != 'weapon' or item.get('proficiency') != grant['category']:
            raise ValueError('Weapon proficiency feat must select a weapon of its category')
        result.add(key)
    return result


def critical_profile(raw, *, expanded=False):
    match = re.fullmatch(r'(?:(\d+)[–-]20/)?[xx](\d+)', raw or '')
    if not match:
        return None
    minimum, multiplier = int(match[1] or 20), int(match[2])
    return dict(threatMinimum=max(1, 21 - (21 - minimum) * (2 if expanded else 1)), multiplier=multiplier)
