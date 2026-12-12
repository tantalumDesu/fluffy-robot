"""Bind transcribed item properties to sheet and encounter-facing fields."""
import re

if __package__:
    from .magic_item_prices import quote_composition
else:
    from magic_item_prices import quote_composition


def bind_specific_compositions(creation, items, lines, source):
    """Anchor each named arms/armor market row to a composable selection.

    The 54 rows in `pricing.specificItemsById` are market prices only. This
    binds each to the composition its prose states — base item, material,
    typed effects — plus the abilities the typed vocabulary does not carry,
    which stay visible as `unwiredAbilityText` and never auto-apply. The
    row's listed market price remains the canon value: where the composed
    quote disagrees, the row wins and the divergence is recorded, not
    reconciled. Single-instance ammunition has no catalog base, so those
    rows stay manual-only and unregistrable until wired.
    """
    pricing = creation['pricing']
    specific, effects, materials = pricing['specificItemsById'], creation['effectsById'], creation['materialsById']
    weapon_file, armor_file = 'MAGICAL WEAPONS.txt', 'MAGICAL ARMOR.txt'
    weapon_lines, armor_lines = lines(weapon_file), lines(armor_file)

    def anchor(file, text, prefix):
        hits = [i for i, row in enumerate(text, 1) if row.startswith(prefix)]
        if len(hits) != 1:
            raise ValueError(f'Named-item prose anchor not unique: {prefix}')
        return hits[0]

    def construction_guard(text, at, phrase):
        window = text[at:at + 4]
        line = next((row for row in window if phrase in row), None)
        if line is None:
            raise ValueError(f'Named-item construction line changed: {phrase!r} not near {text[at]!r}')
        return line

    def bind(row_id, file, prefix, base_item_id, *, material_id=None, effect_ids=(), base_facts=None,
             unwired=None, manual_only=False, review_ids=()):
        text = weapon_lines if file == weapon_file else armor_lines
        line = anchor(file, text, prefix)
        unwired_text = ' '.join(unwired) if isinstance(unwired, (list, tuple)) else (unwired or '')
        entry = dict(baseItemId=base_item_id, materialId=material_id, effectIds=list(effect_ids),
                     baseFacts=dict(base_facts or {}), manualOnly=manual_only,
                     unwiredAbilityText=unwired_text, reviewIds=list(review_ids),
                     source=source(file, line=line))
        if base_item_id is not None:
            if base_item_id not in items:
                raise ValueError(f'Named item {row_id} names an unknown base: {base_item_id}')
            base = items[base_item_id]
            quote_effective = (max((effects[key]['enhancementBonus'] for key in effect_ids
                                    if 'enhancementBonus' in effects[key]), default=0)
                               + sum(effects[key].get('bonusEquivalent', 0) for key in effect_ids))
            quote = quote_composition(creation, base, material_id=material_id, effect_ids=list(effect_ids),
                                      effective_bonus=quote_effective)
            if quote['status'] == 'quoted':
                entry['composedMarketPriceCp'] = quote['marketPriceCp']
                entry['pricingReviewIds'] = ([] if quote['marketPriceCp'] == specific[row_id]['marketPriceCp']
                                             else ['named-item-price-divergence'])
            else:
                # The shared quote's zero-bonus early return would mask why no
                # composed price exists; name the real reason for this row.
                entry['composedMarketPriceCp'] = None
                entry['pricingReviewIds'] = (['material-pricing-not-wired'] if material_id
                                             else list(quote['reasonIds'])) if not manual_only else []
        else:
            entry['composedMarketPriceCp'] = None
            entry['pricingReviewIds'] = []
        specific[row_id]['composition'] = entry

    # Nonmagical masterwork material pieces (MAGICAL WEAPONS.txt, Specific Weapons).
    for row_id, base, material, facts, prefix, aura in (
            ('adamantine-battleaxe', 'weapon:battleaxe', 'adamantine', {'primarilyMetal': True},
             'Adamantine Battleaxe: This nonmagical axe', 'As a masterwork weapon, it has a +1 enhancement bonus'),
            ('adamantine-dagger', 'weapon:dagger', 'adamantine', {'primarilyMetal': True},
             'Adamantine Dagger: This nonmagical dagger', 'As a masterwork weapon, it has a +1 enhancement bonus'),
            ('cold-iron-longsword-masterwork', 'weapon:longsword', 'cold-iron',
             {'hasMetalParts': True, 'masterwork': True},
             'Masterwork Cold Iron Longsword: This nonmagical longsword', 'As a masterwork weapon, it has a +1 enhancement bonus'),
            ('silver-dagger-masterwork', 'weapon:dagger', 'alchemical-silver',
             {'steelWeapon': True, 'masterwork': True},
             'Silver Dagger, Masterwork: This masterwork alchemical silver dagger', 'As a masterwork weapon, it has a +1 enhancement bonus')):
        bind(row_id, weapon_file, prefix, base, material_id=material, base_facts=facts)
        construction_guard(weapon_lines, anchor(weapon_file, weapon_lines, prefix) - 1, aura)
    bind('darkwood-buckler', armor_file, 'Darkwood Buckler: This nonmagical light wooden shield',
         'armor:buckler', material_id='darkwood', base_facts={'mostlyWood': True})
    bind('darkwood-shield', armor_file, 'Darkwood Shield: This nonmagical heavy wooden shield',
         'armor:shield-heavy-wooden', material_id='darkwood', base_facts={'mostlyWood': True})
    for row_id, base, prefix in (('adamantine-breastplate', 'armor:breastplate',
                                  'Adamantine Breastplate: This nonmagical breastplate'),
                                 ('dwarven-plate', 'armor:full-plate',
                                  'Dwarven Plate: This full plate is made of adamantine')):
        bind(row_id, armor_file, prefix, base, material_id='adamantine', base_facts={'primarilyMetal': True})
    bind('dragonhide-plate', armor_file, 'Dragonhide Plate: This suit of full plate',
         'armor:full-plate', material_id='dragonhide', base_facts={'dragonhideConstructionConfirmed': True})
    bind('mithral-shirt', armor_file, 'Mithral Shirt: This extremely light chain shirt',
         'armor:chain-shirt', material_id='mithral', base_facts={'primarilyMetal': True},
         review_ids=['specific-item-physical-divergence'])
    bind('mithral-heavy-shield', armor_file, 'Mithral Heavy Shield: This heavy shield is made of mithral',
         'armor:shield-heavy-steel', material_id='mithral', base_facts={'primarilyMetal': True})
    bind('elven-chain', armor_file, 'Elven Chain: This extremely light chainmail',
         'armor:chainmail', material_id='mithral', base_facts={'primarilyMetal': True},
         unwired=('Extremely light mithral chainmail: speed 30 feet for Medium creatures (20 for '
                  'Small), arcane spell failure 20%, maximum Dexterity bonus +4, armor check '
                  'penalty –2, considered light armor, weighs 20 pounds;'))
    bind('mithral-full-plate-of-speed', armor_file, 'Mithral Full Plate of Speed: As a free action',
         'armor:full-plate', material_id='mithral', base_facts={'primarilyMetal': True},
         effect_ids=['armor-enhancement-1'],
         unwired=('As a free action the wearer activates haste for up to 10 rounds each day, '
                  'in consecutive or separate rounds;'))

    # Magical weapons: the prose enhancement tier and special abilities are the
    # typed selection; the unique powers stay unwired text.
    bind('dagger-of-venom', weapon_file, 'Dagger of Venom: This black +1 dagger',
         'weapon:dagger', effect_ids=['weapon-enhancement-1'],
         unwired=('Once per day, as a free action in the same round it strikes, the wielder can use '
                  'a poison effect (as the spell, save DC 14) on the creature struck;'))
    bind('assassin-s-dagger', weapon_file, 'Assassin\'s Dagger: This wicked-looking',
         'weapon:dagger', effect_ids=['weapon-enhancement-2'],
         unwired=('Provides a +1 bonus to the DC of the Fortitude save forced by an assassin\'s '
                  'death attack;'))
    bind('dwarven-thrower', weapon_file, 'Dwarven Thrower: This weapon commonly functions',
         'weapon:warhammer', effect_ids=['weapon-enhancement-2'],
         unwired=('In the hands of a dwarf it gains an additional +1 enhancement (total +3) and the '
                  'returning special ability; can be hurled with a 30-foot range increment, dealing '
                  '+2d8 damage against giants or +1d8 against any other target;'))
    bind('flame-tongue', weapon_file, 'Flame Tongue: This is a +1 flaming burst longsword',
         'weapon:longsword', effect_ids=['weapon-enhancement-1', 'weapon-flaming-burst'],
         unwired=('Once per day the sword blasts a fiery ray at any target within 30 feet as a ranged '
                  'touch attack, dealing 4d6 fire damage on a hit;'))
    bind('frost-brand', weapon_file, 'Frost Brand: This +3 frost greatsword',
         'weapon:greatsword', effect_ids=['weapon-enhancement-3', 'weapon-frost'],
         unwired=('Sheds light as a torch below 0°F and cannot be concealed then; the wielder is '
                  'protected from fire, absorbing the first 10 points each round; extinguishes '
                  'nonmagical fires in its area; as a standard action can dispel lasting fire '
                  'spells (not instantaneous) with a 1d20+14 check against DC 11 + caster level;'))
    bind('holy-avenger', weapon_file, 'Holy Avenger: This +2 cold iron longsword',
         'weapon:longsword', material_id='cold-iron', base_facts={'hasMetalParts': True},
         effect_ids=['weapon-enhancement-2', 'weapon-holy'],
         unwired=('In the hands of a paladin it becomes a +5 holy cold iron longsword; grants spell '
                  'resistance 5 + paladin level to the wielder and anyone adjacent; enables greater '
                  'dispel magic (area dispel only) once per round at the paladin\'s class level;'))
    bind('life-drinker', weapon_file, 'Life-Drinker: This +1 greataxe',
         'weapon:greataxe', effect_ids=['weapon-enhancement-1'],
         unwired=('Bestows two negative levels on its target whenever it deals damage (one day later '
                  'DC 16 Fortitude each or lose a character level) and one negative level on the '
                  'wielder lasting 1 hour; undead and constructs do not suffer the drawback;'))
    for row_id, wishes in (('luck-blade-0-wishes', 0), ('luck-blade-1-wish', 1),
                           ('luck-blade-2-wishes', 2), ('luck-blade-3-wishes', 3)):
        bind(row_id, weapon_file, 'Luck Blade: This +2 short sword', 'weapon:sword-short',
             effect_ids=['weapon-enhancement-2'],
             unwired=(f'Grants the possessor a +1 luck bonus on all saving throws and good fortune '
                      f'(reroll one roll just made, keeping the result) once per day; contains {wishes} '
                      f'wish(es); when the last wish is used it remains a +2 short sword with the '
                      f'luck bonus and reroll;'))
    bind('mace-of-smiting', weapon_file, 'Mace of Smiting: This +3 adamantine heavy mace',
         'weapon:mace-heavy', material_id='adamantine', base_facts={'primarilyMetal': True},
         effect_ids=['weapon-enhancement-3'],
         unwired=('Has a +5 enhancement bonus against constructs; any critical hit to a construct '
                  'completely destroys it (no save); a critical hit to an outsider deals x4 damage;'))
    bind('mace-of-terror', weapon_file, 'Mace of Terror: On command, this +2 heavy mace',
         'weapon:mace-heavy', effect_ids=['weapon-enhancement-2'],
         unwired=('On command up to three times per day, transforms the wielder\'s appearance into '
                  'darkest horror: living creatures in a 30-foot cone become panicked as fear (Will '
                  'DC 16 partial), take a –2 morale penalty on saves, and flee;'))
    bind('nine-lives-stealer', weapon_file, 'Nine Lives Stealer: This longsword always performs',
         'weapon:longsword', effect_ids=['weapon-enhancement-2'],
         unwired=('On a critical hit (nine uses, then it becomes a plain +2 longsword), the victim '
                  'must make DC 20 Fortitude or die; no effect on creatures not subject to critical '
                  'hits; a failed save expends no use; evil — a good wielder gains two negative '
                  'levels while wielding;'))
    bind('oathbow', weapon_file, 'Oathbow: Of elven make',
         'weapon:longbow-composite', effect_ids=['weapon-enhancement-2'],
         unwired=('A +2 composite longbow (+2 Str bonus); once per day, after the firer swears aloud '
                  'to slay her target (free action), the bow grants a +5 enhancement bonus and its '
                  'arrows deal +2d6 damage (x4 on a critical) against that sworn enemy, while the '
                  'bow counts as only masterwork against all other foes and the wielder takes –1 '
                  'on attack rolls with any other weapon; lasts seven days or until the sworn enemy '
                  'is slain, one sworn enemy at a time;'))
    bind('rapier-of-puncturing', weapon_file, 'Rapier of Puncturing: Three times per day',
         'weapon:rapier', effect_ids=['weapon-enhancement-2', 'weapon-wounding'],
         unwired=('Three times per day the wielder can make a touch attack with the weapon dealing '
                  '1d6 Constitution damage by draining blood; creatures immune to critical hits are '
                  'immune to this drain;'))
    bind('shatterspike', weapon_file, 'Shatterspike: Wielders without the Improved Sunder',
         'weapon:longsword', effect_ids=['weapon-enhancement-1'],
         unwired=('Wielders with Improved Sunder add a +4 bonus (including the sword\'s +1 '
                  'enhancement) to the opposed roll to strike a foe\'s weapon; on success deals '
                  '1d8+4 plus Strength to the target weapon (hardness still applies); can damage '
                  'weapons of up to +4;'))
    bind('shifter-s-sorrow', weapon_file, 'Shifter\'s Sorrow: This +1/+1 two-bladed sword',
         'weapon:sword-two-bladed', material_id='alchemical-silver', base_facts={'steelWeapon': True},
         unwired=('A +1/+1 two-bladed sword (per-head enhancement not wired); deals +2d6 damage '
                  'against shapechanger-subtype creatures; a shapechanger or creature in an '
                  'alternate form struck must make DC 15 Will or return to its natural form;'),
         review_ids=['double-weapon-head-selection-not-wired'])
    bind('sleep-arrow', weapon_file, 'Sleep Arrow: This +1 arrow is painted', None,
         manual_only=True,
         unwired=('+1 arrow; on a hit it bursts into magical energy dealing nonlethal damage equal '
                  'to the lethal amount and forces DC 11 Will or sleep;'),
         review_ids=['single-instance-ammunition-base-not-wired'])
    for row_id, dc in (('slaying-arrow', 20), ('slaying-arrow-greater', 23)):
        bind(row_id, weapon_file, 'Slaying Arrow: This +1 arrow is keyed', None, manual_only=True,
             unwired=(f'+1 arrow keyed to a creature type or subtype (rolled); if it strikes such a '
                      f'creature the target makes DC {dc} Fortitude or dies instantly (destroyed if '
                      f'unliving); even undead and constructs are subject; a death effect, so death '
                      f'ward protects;'),
             review_ids=['single-instance-ammunition-base-not-wired'])
    bind('screaming-bolt', weapon_file, 'Screaming Bolt: One of these +2 bolts', None,
         manual_only=True,
         unwired=('+2 bolt that screams when fired; enemies of the wielder within 20 feet of the '
                  'path make DC 14 Will or become shaken (mind-affecting fear);'),
         review_ids=['single-instance-ammunition-base-not-wired'])
    bind('javelin-of-lightning', weapon_file, 'Javelin of Lightning: This javelin becomes',
         'weapon:javelin', manual_only=True,
         unwired=('When thrown the javelin becomes a 5d6 lightning bolt (Reflex DC 14 half) and is '
                  'consumed in the attack;'),
         review_ids=['specific-item-abilities-not-wired'])
    bind('sun-blade', weapon_file, 'Sun Blade: This sword is the size of a bastard sword',
         'weapon:sword-bastard', effect_ids=['weapon-enhancement-2'],
         unwired=('Bastard-sword size, wielded as a short sword for weight and ease (proficiency and '
                  'Weapon Focus/Specialization for either apply, not stacking); +4 enhancement '
                  'against evil creatures; double damage (x3 critical) against Negative Energy Plane '
                  'creatures and undead; once per day on command sheds full-daylight radiance from '
                  '10 feet outward at 5 feet per round for 10 rounds to a 60-foot globe; good '
                  'aligned — an evil wielder gains one negative level while wielding;'))
    bind('sword-of-life-stealing', weapon_file, 'Sword of Life Stealing: This black iron +2 longsword',
         'weapon:longsword', effect_ids=['weapon-enhancement-2'],
         unwired=('Bestows a negative level on a critical hit; the wielder gains 1d6 temporary hit '
                  'points for 24 hours each time; one day later the subject makes DC 16 Fortitude '
                  'per negative level or loses a character level;'))
    bind('sword-of-subtlety', weapon_file, 'Sword of Subtlety: A +1 short sword',
         'weapon:sword-short', effect_ids=['weapon-enhancement-1'],
         unwired=('Grants a +4 bonus on the wielder\'s attack and damage rolls when making a sneak '
                  'attack with it;'))
    bind('sword-of-the-planes', weapon_file, 'Sword of the Planes: This longsword has an enhancement bonus of +1',
         'weapon:longsword', effect_ids=['weapon-enhancement-1'],
         unwired=('+2 on any Elemental Plane (+2 on the Material Plane against elementals); +3 on '
                  'the Astral or Ethereal Plane or against natives of either; +4 on any other plane '
                  'or against any outsider;'))
    bind('sylvan-scimitar', weapon_file, 'Sylvan Scimitar: This +3 scimitar',
         'weapon:scimitar', effect_ids=['weapon-enhancement-3'],
         unwired=('Outdoors in a temperate climate grants the wielder the Cleave feat and deals an '
                  'extra 1d6 points of damage;'))
    bind('trident-of-fish-command', weapon_file, 'Trident of Fish Command: The magical properties',
         'weapon:trident', effect_ids=['weapon-enhancement-1'],
         unwired=('Up to three times per day charms up to 14 HD of aquatic animals (Will DC 16 '
                  'negates, +5 if under attack by the wielder or allies, no two more than 30 feet '
                  'apart) and communicates as speak with animals; animals that save keep free will '
                  'but will not approach within 10 feet;'))
    bind('trident-of-warning', weapon_file, 'Trident of Warning: A weapon of this type',
         'weapon:trident', effect_ids=['weapon-enhancement-2'],
         unwired=('While grasped and pointed, one round of scanning reveals location, depth, kind, '
                  'and number of aquatic predators within 680 feet;'))

    # Magical armors and shields.
    bind('banded-mail-of-luck', armor_file, 'Banded Mail of Luck: Ten 100-gp gems',
         'armor:banded-mail', effect_ids=['armor-enhancement-3'],
         unwired=('Ten 100-gp gems adorn it; once per week the wearer can require an attack roll '
                  'against him to be rerolled, taking the consequences of the second roll (decided '
                  'before damage is rolled);'))
    bind('breastplate-of-command', armor_file, 'Breastplate of Command: This finely crafted +2 breastplate',
         'armor:breastplate', effect_ids=['armor-enhancement-2'],
         unwired=('+2 competence on all Charisma checks including turning and Charisma-based skills; '
                  '+2 competence on Leadership score; friendly troops within 360 feet become braver; '
                  'the wearer cannot hide or conceal herself and keep the effect;'))
    bind('celestial-armor', armor_file, 'Celestial Armor: This bright silver or gold +3 chainmail',
         'armor:chainmail', effect_ids=['armor-enhancement-3'],
         unwired=('So fine and light it wears under clothing unnoticed; maximum Dexterity bonus +8, '
                  'armor check penalty –2, arcane spell failure 15%, considered light armor, weighs '
                  '20 pounds; fly on command (as the spell) once per day;'))
    bind('demon-armor', armor_file, 'Demon Armor: This plate armor is fashioned',
         'armor:full-plate', effect_ids=['armor-enhancement-4'],
         unwired=('Fashioned to look like a demon; claw attacks from the vambraces and gauntlets '
                  'deal 1d10 damage, strike as +1 weapons, and afflict the target as contagion '
                  '(Fortitude DC 14 negates) on a normal melee attack; bestows one negative level '
                  'on any nonevil wearer for as long as it is worn;'))
    bind('plate-armor-of-the-deep', armor_file, 'Plate Armor of the Deep: This +1 full plate',
         'armor:full-plate', effect_ids=['armor-enhancement-1'],
         unwired=('The wearer is treated as unarmored for Swim checks, can breathe underwater, and '
                  'can converse with any water-breathing creature that has a language;'))
    bind('rhino-hide', armor_file, 'Rhino Hide: This +2 hide armor',
         'armor:hide', effect_ids=['armor-enhancement-2'],
         unwired=('Has a –1 armor check penalty and deals an additional 2d6 damage on any successful '
                  'charge attack by the wearer, including a mounted charge;'))
    bind('absorbing-shield', armor_file, 'Absorbing Shield: This +1 heavy steel shield is flat black',
         'armor:shield-heavy-steel', effect_ids=['armor-enhancement-1'],
         unwired=('Once every two days, on command, it can disintegrate an object it touches, as the '
                  'spell but requiring a melee touch attack;'))
    bind('caster-s-shield', armor_file, 'Caster\'s Shield: This +1 light wooden shield',
         'armor:shield-light-wooden', effect_ids=['armor-enhancement-1'],
         unwired=('A leather strip on the back holds one scribed spell as a scroll (medium or lower, '
                  'half the base raw material cost, XP and components unchanged, reusable); a random '
                  'one has a 50% chance of a scribed divine (01–80) or arcane (81–100) spell;'))
    bind('lion-s-shield', armor_file, 'Lion\'s Shield: This +2 heavy steel shield',
         'armor:shield-heavy-steel', effect_ids=['armor-enhancement-2'],
         unwired=('Fashioned as a roaring lion\'s head; three times per day as a free action the head '
                  'can attack independently of the wearer, biting with the wearer\'s base attack '
                  'bonus (multiple attacks included) for 2d6 damage, in addition to any wearer '
                  'actions;'))
    bind('spined-shield', armor_file, 'Spined Shield: This +1 heavy steel shield is covered in spines',
         'armor:shield-heavy-steel', effect_ids=['armor-enhancement-1'],
         unwired=('Acts as a normal spiked shield; on command up to three times per day the wearer '
                  'fires one spine: +1 enhancement, 120-foot range increment, 1d10 damage '
                  '(19–20/x2); spines regenerate each day;'))
    bind('winged-shield', armor_file, 'Winged Shield: This round heavy wooden shield',
         'armor:shield-heavy-wooden', effect_ids=['armor-enhancement-3'],
         unwired=('Once per day on command it flies (as the spell) carrying the wielder: up to 133 '
                  'pounds at 60 feet per round, or up to 266 pounds at 40 feet per round;'))

    # Coverage: every specific row must carry a composition.
    missing = [row_id for row_id in specific if 'composition' not in specific[row_id]]
    if missing:
        raise ValueError(f'Named items without compositions: {missing}')


def bind_traits(effects, slug):
    def bind(key, fields, *, spells=(), any_spell=(), kinds=None):
        row = effects[key]
        row.update(status='typed', combatProfile=fields)
        if spells:
            row['requiredSpellIds'] = list(spells)
        if any_spell:
            row['requiredAnySpellIds'] = list(any_spell)
        if kinds:
            row['baseKinds'] = kinds

    for name, opposite, spell, creator in (
        ('anarchic', 'lawful', 'chaos-hammer', 'chaotic'), ('axiomatic', 'chaotic', 'orders-wrath', 'lawful'),
        ('holy', 'evil', 'holy-smite', 'good'), ('unholy', 'good', 'unholy-blight', 'evil'),
    ):
        row = effects['weapon-' + name]
        dice = re.search(r'extra (\d+d\d+) points of damage against all of (\w+) alignment', row['description'])
        if not dice or dice[2] != opposite:
            raise ValueError(f'Alignment weapon source changed: {name}')
        bind('weapon-' + name, dict(alignmentPropertyId=name, extraDamage=[
            dict(dice=dice[1], targetAlignmentTag=opposite, timing='hit', multiplyOnCritical=False,
                 inheritsWeaponDamageType=True)]), spells=[spell])
        row['requiredCreatorAlignmentTag'] = creator
        row['incompatibleEffectIds'] = ['weapon-' + {'anarchic':'axiomatic', 'axiomatic':'anarchic',
                                                   'holy':'unholy', 'unholy':'holy'}[name]]
    for name, element, spells in (
        ('flaming', 'fire', ['flame-blade', 'flame-strike', 'fireball']),
        ('frost', 'cold', ['chill-metal', 'ice-storm']),
        ('shock', 'electricity', ['call-lightning', 'lightning-bolt']),
    ):
        base_id = 'weapon-' + name
        row = effects[base_id]
        dice = re.search(r'extra (\d+d\d+) points of '+element+r' damage', row['description'])[1]
        payload = dict(dice=dice, damageTypeId=element, timing='hit', multiplyOnCritical=False,
                       requiresCommandActive=True)
        bind(base_id, dict(commandAction='standard', initiallyActive=False, extraDamage=[payload]), any_spell=spells)
        burst = {'flaming':'flaming-burst', 'frost':'icy-burst', 'shock':'shocking-burst'}[name]
        burst_id = 'weapon-' + burst
        sides = int(re.search(r'extra 1d(\d+) points of '+element+r' damage', effects[burst_id]['description'])[1])
        bind(burst_id, dict(commandAction='standard', initiallyActive=False, extraDamage=[payload,
             dict(dieSides=sides, diceCountFrom='critical-multiplier-minus-one', damageTypeId=element,
                  timing='confirmed-critical', multiplyOnCritical=False)]), any_spell=spells)
        row['incompatibleEffectIds'] = [burst_id]
    bane = effects['weapon-bane']['description']
    foes = bane.split('Designated Foes:\n', 1)[1].split('\n\n', 1)[0].splitlines()
    bind('weapon-bane', dict(baneFoesById={slug(foe): foe for foe in foes},
         conditionalEnhancementIncrease=2, extraDamage=[dict(dice='2d6', timing='hit',
              multiplyOnCritical=False, inheritsWeaponDamageType=True)]), spells=['summon-monster-i'])
    bind('weapon-speed', dict(extraFullAttackCount=1, nonStackingGroup='haste-extra-attack'), spells=['haste'])
    bind('weapon-ghost-touch', dict(ignoresIncorporealMissChance=True), spells=['plane-shift'])
    bind('weapon-distance', dict(rangeIncrementMultiplier=2), spells=['clairaudience-clairvoyance'])
    bind('weapon-seeking', dict(ignoresMissChance=True, requiresCorrectTargetSquare=True), spells=['true-seeing'])
    bind('weapon-merciful', dict(commandAction='standard', initiallyActive=True, nonlethalWhenActive=True,
         extraDamage=[dict(dice='1d6', timing='hit', multiplyOnCritical=False,
                           inheritsWeaponDamageType=True, requiresCommandActive=True)]), spells=['cure-light-wounds'])
    bind('weapon-thundering', dict(extraDamage=[dict(dieSides=8, diceCountFrom='critical-multiplier-minus-one',
         damageTypeId='sonic', timing='confirmed-critical', multiplyOnCritical=False)],
         onCriticalSave=dict(saveId='fort', dc=14, onFailureConditionId='deafened', duration='permanent')), spells=['blindness-deafness'])
    for key in ('weapon-distance', 'weapon-seeking'):
        effects[key]['requiredBaseCategories'] = ['Ranged Weapon']
    bind('weapon-disruption', dict(onHitEffects=[dict(kind='saving-throw', targetBaneFoeId='undead',
         saveId='will', dc=14, onFailure='destroy')]), spells=['heal'])
    effects['weapon-disruption']['requiredPhysicalDamageTypeIds'] = ['bludgeoning']
    bind('weapon-wounding', dict(onHitEffects=[dict(kind='ability-damage', abilityId='con', amount=1,
         immuneIfCriticalImmune=True, multiplyOnCritical=False)]), spells=['mordenkainens-sword'])
    bind('weapon-vorpal', dict(onHitEffects=[dict(kind='decapitation', naturalRoll=20,
         requiresCriticalConfirmation=True, requiresHeadAndVulnerability=True)]), spells=['circle-of-death', 'keen-edge'])
    effects['weapon-vorpal']['requiredPhysicalDamageTypeIds'] = ['slashing']
    bind('weapon-vicious', dict(extraDamage=[dict(dice='2d6', timing='hit', multiplyOnCritical=False,
         damageTypeId='untyped', recipient='target'), dict(dice='1d6', timing='hit', multiplyOnCritical=False,
         damageTypeId='untyped', recipient='wielder')]), spells=['enervation'])
    bind('weapon-throwing', dict(thrownRangeIncrementFt=10), spells=['magic-stone'])
    for key in ('weapon-vicious', 'weapon-throwing'):
        effects[key]['requiredBaseCategories'] = ['Light Melee Weapon', 'One-Handed Melee Weapon', 'Two-Handed Melee Weapon']
    bind('weapon-mighty-cleaving', dict(onHitEffects=[dict(kind='extra-cleave-attempt', perRound=1,
         requiresFeatId='cleave', requiresCleaveTrigger=True)]), spells=['divine-power'])
    bind('armor-ghost-touch', dict(armorCountsAgainstIncorporeal=True), spells=['etherealness'])
    bind('armor-invulnerability', dict(damageReduction=dict(amount=5, bypassAnyOf=[['magic']])),
         spells=['stoneskin'], any_spell=['wish', 'miracle'], kinds=['armor'])
    for key, row in effects.items():
        if match := re.fullmatch(r'armor-(acid|cold|electricity|fire|sonic)-resistance(?:-improved|-greater)?', key):
            amount = int(re.search(r'(?:absorbs the first) (\d+) points', row['description'])[1])
            bind(key, dict(energyResistance={match[1]:amount}), spells=['resist-energy'])
        if match := re.fullmatch(r'armor-(shadow|silent-moves|slick)(?:-improved|-greater)?', key):
            skill, spell = {'shadow':('hide','invisibility'), 'silent-moves':('move-silently','silence'),
                            'slick':('escape-artist','grease')}[match[1]]
            amount = int(re.search(r'\+(\d+) competence bonus', row['description'])[1])
            bind(key, dict(skillBonus=dict(skillId=skill, amount=amount, bonusType='competence')),
                 spells=[spell], kinds=['armor'])
    fortification = {label.lower(): int(value) for label, value in re.findall(
        r'^(Light|Moderate|Heavy)\s+(\d+)%', effects['armor-fortification']['description'], re.M)}
    sr_values = re.search(r'spell resistance can be (\d+), (\d+), (\d+), or (\d+)',
                          effects['armor-spell-resistance']['description']).groups()
    for family, grades, spell_options in (
        ('fortification', fortification, ['limited-wish', 'miracle']),
        ('spell-resistance', {n: int(n) for n in sr_values}, ['spell-resistance']),
    ):
        template = effects['armor-' + family]
        for grade, value in grades.items():
            key = f'armor-{family}-{grade}'
            effects[key] = dict(template, name=f'{template["name"]} ({grade})', group=family)
            profile = ({'fortificationPercent': value, 'fortificationAppliesTo': ['critical-hit', 'sneak-attack'],
                        'fortificationOutcome': 'normal-damage'} if family == 'fortification'
                       else {'spellResistance': value})
            bind(key, profile, any_spell=spell_options, kinds=['armor'] if family == 'spell-resistance' else None)
        # The generic prose rows are tier selectors, not separately priced
        # abilities: they stay reference-only pointers at their typed tiers.
        template['tierVariantsById'] = {grade: f'armor-{family}-{grade}' for grade in grades}

    # The remaining named arms and armor abilities (the audit's 18
    # reference-only rows) transcribe to structured payloads. Activation-based
    # world effects route through the generic command-word/use-activated
    # engine (family policies in activationTimingByMethodId); combat numbers
    # ride combatProfile payloads exactly like the typed families above.
    def require(key, *phrases):
        text = effects[key]['description']
        for phrase in phrases:
            if phrase not in text:
                raise ValueError(f'Named-ability source changed: {key} lost {phrase!r}')

    require('armor-animated', 'protecting her as if she were using it herself', 'freeing up both her hands',
            'Only one shield can protect a character at a time')
    bind('armor-animated', dict(activationMethod='command-word', freesBothHands=True, protectsAsIfWorn=True,
         oneShieldProtectsAtATime=True, retainsShieldPenalties=True), spells=['animate-objects'])
    require('armor-arrow-catching', 'deflection bonus of +1 against ranged weapons', 'within 5 feet',
            'total cover', 'ignore any miss chances', 'activate or deactivate this ability with a command word')
    bind('armor-arrow-catching', dict(activationMethod='command-word', initiallyActive=True,
         deflectionBonusVsRangedAc=1, divertsRangedAttacksWithin5FtToWearer=True,
         diversionRequiresNoTotalCover=True, diversionRequiresEnhancementAtMostBaseAcBonus=True,
         rangedAttacksIgnoreMissChancesAgainstWearer=True), spells=['entropic-shield'])
    require('armor-arrow-deflection', 'DC 20 Reflex save', 'Once per round', 'aware of the attack',
            'not flat-footed', "doesn't count as an action", 'can\'t be deflected')
    bind('armor-arrow-deflection', dict(rangedDeflection=dict(saveId='reflex', dc=20, oncePerRound=True,
         dcAddsTargetEnhancementBonus=True, requiresAwareOfAttack=True, failsIfFlatFooted=True,
         costsNoAction=True, exceptionalWeaponsCannotBeDeflected=True)), spells=['shield'])
    require('armor-bashing', 'two size categories larger', 'acts as a +1 weapon when used to bash',
            'Only light and heavy shields can have this ability')
    bind('armor-bashing', dict(shieldBash=dict(damageSizeCategoriesLarger=2, actsAsMagicPlus1=True,
         lightAndHeavyShieldsOnly=True)), spells=['bulls-strength'])
    require('armor-blinding', 'up to twice per day', 'DC 14 Reflex save', 'blinded for 1d4 rounds',
            'except the wielder')
    bind('armor-blinding', dict(activationMethod='command-word', dailyUsesPerDay=2,
         flash=dict(radiusFt=20, saveId='reflex', dc=14, onFailureConditionId='blinded',
                    durationDice='1d4', durationUnit='rounds', sparesWielder=True)), spells=['searing-light'])
    require('armor-etherealness', 'once per day', 'as the ethereal jaunt spell', 'as long as desired')
    bind('armor-etherealness', dict(activationMethod='command-word', dailyUsesPerDay=1,
         effectSpellId='ethereal-jaunt', durationUnlimitedUntilReturn=True), spells=['ethereal-jaunt'])
    require('armor-glamered', 'appears normal', 'normal set of clothing', 'retains all its properties')
    bind('armor-glamered', dict(activationMethod='command-word',
         disguise=dict(appearsAs='normal-clothing', retainsAllPropertiesAndWeight=True,
                       revealedBy=['true-seeing'])), spells=['disguise-self'])
    require('armor-reflecting', 'Once per day', 'spell turning spell')
    bind('armor-reflecting', dict(dailyUsesPerDay=1, effectSpellId='spell-turning'), spells=['spell-turning'])
    require('armor-undead-controlling', 'control up to 26 HD of undead per day', 'At dawn each day',
            'entirely decorative')
    bind('armor-undead-controlling', dict(dailyUsesPerDay=1, effectSpellId='control-undead',
         controlledUndeadHdPerDay=26, controlExpiresAtDawn=True, boneAppearanceDecorativeOnly=True),
         spells=['control-undead'])
    require('armor-wild', 'preserves his armor bonus (and any enhancement bonus) while in a wild shape',
            'cannot be seen')
    bind('armor-wild', dict(wildShape=dict(preservesArmorBonus=True, preservesEnhancementBonus=True,
         armorInvisibleWhileShaped=True)), spells=['baleful-polymorph'])
    require('weapon-brilliant-energy', '20-foot radius', 'do not count against it',
            'cannot harm undead, constructs, and objects', 'melee weapons, thrown weapons, and ammunition')
    bind('weapon-brilliant-energy', dict(emitsLightRadiusFt=20, ignoresArmorAndShieldBonusToAc=True,
         acBonusesStillApply=['dexterity', 'deflection', 'dodge', 'natural-armor'],
         cannotHarmCreatureKinds=['undead', 'constructs'], cannotHarmObjects=True),
         spells=['gaseous-form', 'continual-flame'])
    require('weapon-dancing', 'As a standard action', 'fights for 4 rounds', 'cannot make attacks of opportunity',
            'not considered armed with the weapon', 'grasp it while it is attacking on its own as a free action')
    bind('weapon-dancing', dict(activationMethod='command-word', dance=dict(action='standard', durationRounds=4,
         babSource='loosening-wielder', noAttacksOfOpportunity=True, wielderNotConsideredArmed=True,
         graspAction='free', accompaniesTheLoosener=True)), spells=['animate-objects'])
    require('weapon-defending', 'transfer some or all of', 'to his AC as a bonus that stacks with all others',
            'As a free action', 'before using the weapon', 'until his next turn')
    bind('weapon-defending', dict(reallocation=dict(action='free', timing='start-of-turn-before-attacking',
         lastsUntilNextTurn=True, transfersEnhancementBonusToAc=dict(stacksWithAllOthers=True,
         maximum='weapon-enhancement-bonus'))), any_spell=['shield', 'shield-of-faith'])
    require('weapon-ki-focus', 'as if they were unarmed attacks', 'stunning attack, ki strike, and quivering palm')
    bind('weapon-ki-focus', dict(kiFocus=dict(usableThroughWeapon=['stunning-attack', 'ki-strike',
         'quivering-palm', 'stunning-fist'])), kinds=None)
    effects['weapon-ki-focus']['requiredCreatorClassId'] = 'monk'
    effects['weapon-ki-focus']['requiredBaseCategories'] = ['Light Melee Weapon', 'One-Handed Melee Weapon',
                                                            'Two-Handed Melee Weapon']
    require('weapon-returning', 'can be thrown', 'back to the creature that threw it',
            'just before the creature\'s next turn')
    bind('weapon-returning', dict(returns=dict(timing='just-before-throwers-next-turn', readyToUseAgain=True,
         throwableBaseOnly=True)), spells=['telekinesis'])
    require('weapon-spell-storing', 'single targeted spell of up to 3rd level', 'casting time of 1 standard action',
            'as a free action if the wielder desires', 'can cast any other targeted spell of up to 3rd level into it')
    bind('weapon-spell-storing', dict(storedSpell=dict(maximumLevel=3, requiresStandardActionCast=True,
         targetedOnly=True, release=dict(action='free', requiresHitAndDamage=True, wieldersChoice=True),
         canRestoreAfterRelease=True)))
    effects['weapon-spell-storing']['requiredCreatorCasterLevel'] = 12
