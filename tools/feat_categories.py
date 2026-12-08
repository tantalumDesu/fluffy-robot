"""Curated, nonexclusive feat browsing categories; printed types remain untouched."""
import re

CATEGORIES = {
    'combat': ('Combat', 'Attacks, weapons, armor, maneuvers and battlefield tactics.'),
    'skill': ('Skill', 'Skills or specific skill checks.'),
    'item-creation': ('Item Creation', 'Magic item creation feats.'),
    'creature': ('Creature', 'Natural attacks, flight, animal forms or companion/familiar mechanics.'),
    'metamagic': ('Metamagic', 'Feats printed with the Metamagic type.'),
    'fighter-bonus': ('Fighter Bonus', 'Explicitly available as a fighter bonus feat in its source.'),
    'spellcasting': ('Spellcasting', 'Spellcasting, spells or magical ability.'),
    'defense': ('Defense', 'Saving throws, survival or defensive capabilities.'),
    'class-feature': ('Class Feature', 'Improves or depends on a specific class feature.'),
    'social': ('Social', 'Leadership, influence or related interactions.'),
    'epic': ('Epic', 'Printed as an epic feat.'),
}

# Browse labels are editorial groupings, not rules prerequisites or source types.
CURATED = {
    'combat': '''armor-proficiency-heavy armor-proficiency-light armor-proficiency-medium blind-fight cleave
        combat-expertise combat-reflexes deflect-arrows dodge exotic-weapon-proficiency far-shot great-cleave
        greater-two-weapon-fighting greater-weapon-focus greater-weapon-specialization improved-bull-rush
        improved-critical improved-disarm improved-feint improved-grapple improved-initiative improved-natural-attack
        improved-overrun improved-precise-shot improved-shield-bash improved-sunder improved-trip
        improved-two-weapon-fighting improved-unarmed-strike manyshot martial-weapon-proficiency mobility
        mounted-archery mounted-combat point-blank-shot power-attack precise-shot quick-draw rapid-reload rapid-shot
        ride-by-attack shield-proficiency shot-on-the-run simple-weapon-proficiency snatch-arrows spirited-charge
        spring-attack stunning-fist tower-shield-proficiency trample two-weapon-defense two-weapon-fighting
        weapon-finesse weapon-focus weapon-specialization whirlwind-attack flyby-attack multiattack wingover
        great-smiting improved-sneak-attack improved-stunning-fist overwhelming-critical terrifying-rage'''.split(),
    'skill': '''run acrobatic agile alertness animal-affinity athletic combat-casting deceitful deft-hands diligent
        endurance investigator magical-aptitude negotiator nimble-fingers persuasive self-sufficient skill-focus
        stealthy track improved-favored-enemy lasting-inspiration terrifying-rage'''.split(),
    'creature': '''improved-natural-attack flyby-attack multiattack wingover improved-familiar familiar-spell
        improved-elemental-wild-shape natural-spell augment-summoning'''.split(),
    'spellcasting': '''augment-summoning combat-casting eschew-materials greater-spell-focus greater-spell-penetration
        improved-counterspell improved-familiar natural-spell spell-focus spell-mastery spell-penetration familiar-spell
        improved-metamagic improved-spell-capacity spell-knowledge'''.split(),
    'defense': '''armor-proficiency-heavy armor-proficiency-light armor-proficiency-medium deflect-arrows diehard dodge
        endurance great-fortitude iron-will lightning-reflexes mobility shield-proficiency toughness
        tower-shield-proficiency two-weapon-defense'''.split(),
    'class-feature': '''extra-turning improved-turning natural-spell great-smiting improved-elemental-wild-shape
        improved-favored-enemy improved-sneak-attack improved-stunning-fist lasting-inspiration planar-turning
        terrifying-rage familiar-spell'''.split(),
    'social': '''leadership negotiator persuasive low-profile renown'''.split(),
}


def annotate(feats):
    """Assign all feats at least one browse category; fail on stale classifications."""
    unknown = {key for values in CURATED.values() for key in values} - feats.keys()
    if unknown:
        raise ValueError(f'Unknown categorized feats: {sorted(unknown)}')
    for key, feat in feats.items():
        tags = {group for group, values in CURATED.items() if key in values}
        original = feat['category'].casefold()
        if original == 'item creation':
            tags.add('item-creation')
        if original == 'metamagic':
            tags.update(('metamagic', 'spellcasting'))
        if feat['epic']:
            tags.add('epic')
        # This is an explicit source permission, not an inference from combat.
        match = re.search(r'^.*?A fighter may select .+? as one of his fighter bonus feats\.', feat['text'], re.I | re.M)
        if match:
            tags.add('fighter-bonus')
            feat['fighterBonusEligibility'] = dict(eligible=True, source=feat['source'], excerpt=match[0].strip())
        else:
            feat.pop('fighterBonusEligibility', None)
        if not tags or tags == {'epic'}:
            raise ValueError(f'Feat needs a curated browse category: {key}')
        feat['categoryIds'] = [category for category in CATEGORIES if category in tags]
    return {key: dict(id=key, name=name, description=description,
                      basis='printed' if key in ('metamagic', 'item-creation', 'epic', 'fighter-bonus') else 'curated')
            for key, (name, description) in CATEGORIES.items()}


def feat_ids_in_category(core, category_id):
    """Return stable IDs for UI filtering, without implying eligibility."""
    if category_id not in core['feats']['categoriesById']:
        raise ValueError(f'Unknown feat category: {category_id}')
    return [key for key, feat in core['feats']['byId'].items() if category_id in feat['categoryIds']]
