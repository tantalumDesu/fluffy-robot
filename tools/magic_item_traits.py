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
            'not flat-footed', "doesn’t count as an action", 'can’t be deflected')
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
            'just before the creature’s next turn')
    bind('weapon-returning', dict(returns=dict(timing='just-before-throwers-next-turn', readyToUseAgain=True,
         throwableBaseOnly=True)), spells=['telekinesis'])
    require('weapon-spell-storing', 'single targeted spell of up to 3rd level', 'casting time of 1 standard action',
            'as a free action if the wielder desires', 'can cast any other targeted spell of up to 3rd level into it')
    bind('weapon-spell-storing', dict(storedSpell=dict(maximumLevel=3, requiresStandardActionCast=True,
         targetedOnly=True, release=dict(action='free', requiresHitAndDamage=True, wieldersChoice=True),
         canRestoreAfterRelease=True)))
    effects['weapon-spell-storing']['requiredCreatorCasterLevel'] = 12
