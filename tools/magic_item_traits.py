"""Bind transcribed item properties to sheet and encounter-facing fields."""
import re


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
