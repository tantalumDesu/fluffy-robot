"""Source-backed offensive equipment modifiers for the character sheet."""
import re


def catalog(lines, source):
    def anchor(file, start):
        (i, row), = ((i, row) for i, row in enumerate(lines(file), 1) if row.startswith(start))
        return source(file, line=i), row

    weapons = 'WEAPONS.txt'
    combat = 'COMBAT STATISTICS.txt'
    thrown, _ = anchor(weapons, 'Thrown Weapons:')
    longbow, long = anchor(weapons, 'Longbow, Composite:')
    shortbow, short = anchor(weapons, 'Shortbow, Composite:')
    tower, tower_text = anchor('ARMOR.txt', 'When employing a tower shield in combat,')
    masterwork_weapon, mw_weapon = anchor(weapons, 'A masterwork weapon is a finely crafted')
    masterwork_armor, mw_armor = anchor('ARMOR.txt', 'Just as with weapons, you can purchase or craft masterwork versions')
    strength, _ = anchor(combat, 'Strength Bonus:')
    offhand, _ = anchor(combat, 'Off-Hand Weapon:')
    two_handed, _ = anchor(combat, 'Wielding a Weapon Two-Handed:')
    return dict(masterwork=dict(weaponAttackBonus=int(re.search(r'\+(\d+) enhancement bonus', mw_weapon)[1]),
                armorCheckImprovement=int(re.search(r'lessened by (\d+)', mw_armor)[1]),
                sources=[masterwork_weapon, masterwork_armor]), compositeBowsById={key: dict(defaultStrengthRating=0,
                      lowStrengthAttackPenalty=-int(re.search(r'[–-](\d+) penalty on attacks', text)[1]), source=src)
                for key, text, src in (('weapon:longbow-composite', long, longbow),
                                       ('weapon:shortbow-composite', short, shortbow))},
                ordinaryBowIds=['weapon:longbow', 'weapon:shortbow'],
                thrownWeaponIds=['weapon:dagger', 'weapon:club', 'weapon:shortspear', 'weapon:spear',
                    'weapon:dart', 'weapon:javelin', 'weapon:axe-throwing', 'weapon:hammer-light',
                    'weapon:trident', 'weapon:shuriken'], slingIds=['weapon:sling'],
                noTwoHandedStrengthBonusIds=['weapon:rapier'],
                towerShield=dict(itemId='armor:shield-tower', attackPenalty=-int(re.search(
                    r'[–-](\d+) penalty on attack rolls', tower_text)[1]), source=tower),
                strengthSources=[strength, offhand, two_handed, thrown])


def weapon_ability_damage(rules, item_id, line, strength, *, ranged, grip, strength_rating=None):
    """Keep ability damage separate from magical and situational modifiers."""
    if ranged:
        if bow := rules['compositeBowsById'].get(item_id):
            rating = bow['defaultStrengthRating'] if strength_rating is None else strength_rating
            if type(rating) is not int or rating < 0:
                raise ValueError('Composite bow Strength rating must be a nonnegative integer')
            return dict(strengthDamageModifier=min(strength, rating), strengthRating=rating,
                        strengthRatingAttackPenalty=bow['lowStrengthAttackPenalty'] if strength < rating else 0)
        if item_id in rules['ordinaryBowIds']:
            return dict(strengthDamageModifier=min(0, strength))
        if item_id in (*rules['slingIds'], *rules['thrownWeaponIds']) or line.get('thrownRangeIncrementFt'):
            return dict(strengthDamageModifier=strength)
        return dict(strengthDamageModifier=0)
    if strength > 0:
        if grip == ('offhand',):
            strength //= 2
        elif len(grip) == 2 and line.get('effectiveCategory') != 'Light Melee Weapon' and item_id not in rules['noTwoHandedStrengthBonusIds']:
            strength = strength * 3 // 2
    return dict(strengthDamageModifier=strength)
