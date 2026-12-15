"""Source-backed effects and a resolver for numeric sheet modifiers."""
import re

try:
    from . import summon_lists
except ImportError:  # pragma: no cover - direct execution
    import summon_lists

# The bonus-type vocabulary with its stacking and touch-AC semantics. organize_core
# publishes this catalog into core mechanics (bonusTypesById); the resolver reads
# core's copy when threaded through, falling back to this definition for direct calls.
BONUS_TYPES = {
    'armor': dict(stacking='highest-same-type', countsOnTouch=False),
    'shield': dict(stacking='highest-same-type', countsOnTouch=False),
    'natural-armor': dict(stacking='highest-same-type', countsOnTouch=False),
    'deflection': dict(stacking='highest-same-type', countsOnTouch=True),
    'resistance': dict(stacking='highest-same-type', countsOnTouch=True),
    'morale': dict(stacking='highest-same-type', countsOnTouch=True),
    'enhancement': dict(stacking='highest-same-type', countsOnTouch=True),
    'luck': dict(stacking='highest-same-type', countsOnTouch=True),
    'dodge': dict(stacking='sum', countsOnTouch=True, suppressedWhenDeniedDex=True),
    'circumstance': dict(stacking='by-source', countsOnTouch=True),
    'competence': dict(stacking='highest-same-type', countsOnTouch=True),
    'insight': dict(stacking='highest-same-type', countsOnTouch=True),
    'profane': dict(stacking='highest-same-type', countsOnTouch=True),
    'sacred': dict(stacking='highest-same-type', countsOnTouch=True),
    # Racial-trait and size-modifier bonuses (dwarf poison saves, elf enchantment
    # saves, size AC/attack adjustments). Published into core mechanics.
    'racial': dict(stacking='highest-same-type', countsOnTouch=True),
    'size': dict(stacking='highest-same-type', countsOnTouch=True),
}


def modifier(stat, amount, bonus=None, stacking=None, **qualifiers):
    return dict(operation='modifier', statId=stat, amount=amount, bonusType=bonus,
                stacking=stacking or ('sum' if bonus == 'dodge' else 'by-source' if bonus == 'circumstance'
                                      else 'highest-same-type' if bonus else 'once-per-effect'), **qualifiers)


def resolve_amount(amount, params):
    """Resolve a flat, die-persisted, or caster-level-steps amount; None when unknown.

    Dice-carrying amounts resolve from the roll apply_spell persisted on the
    cast instance (`rolled`), never re-rolled at projection time; a multiplier
    sign flips penalties without touching the persisted roll.
    """
    if not isinstance(amount, dict):
        return amount
    multiplier = amount.get('multiplier', 1)
    rolled = params.get('rolled')
    if amount.get('kind') == 'dice':
        return multiplier * rolled if isinstance(rolled, int) and not isinstance(rolled, bool) else None
    if amount.get('kind') == 'dice-plus-caster-level-steps':
        if not isinstance(rolled, int) or isinstance(rolled, bool):
            return None
        level = params.get('casterLevel')
        if isinstance(level, bool) or not isinstance(level, int) or level < 1:
            return None
        steps = amount.get('step', 1)
        return multiplier * (rolled + min(amount['max'], max(amount.get('min', amount['base']),
                             amount['base'] + steps * ((level - amount['start']) // amount['every']))))
    level = params.get('casterLevel')
    if isinstance(level, bool) or not isinstance(level, int) or level < 1:
        return None
    if amount.get('kind') == 'base-plus-caster-level':
        return multiplier * (amount['base'] + amount['perLevel'] * level)
    step = amount.get('step', 1)
    return multiplier * min(amount['max'], max(amount.get('min', amount['base']),
                            amount['base'] + step * ((level - amount['start']) // amount['every'])))


def choice_gates_match(effect, params):
    """True when the effect's choiceGate clauses all match the persisted choices."""
    gates = effect.get('choiceGate') or ()
    if isinstance(gates, dict):
        gates = [gates]
    return all(params.get(gate['field']) == gate['equals'] for gate in gates)


def typed_effects(instances, operation):
    """Yield (effect, params, amount) for sheet-visible numeric effects of one operation.

    The single gate every sheet-number consumer shares: adjudicate-mode effects
    are never sheet numbers, and a level-scaled amount resolves to None without
    a usable caster level while flat amounts always resolve.
    """
    for effect, params in instances:
        if effect.get('applicationMode') == 'adjudicate' or effect['operation'] != operation:
            continue
        if not choice_gates_match(effect, params):
            continue
        yield effect, params, resolve_amount(effect['amount'], params) if 'amount' in effect else None


def equipment_keen_instances(effects):
    """Instance IDs whose threat range a spell doubles; never stacks with item keen traits."""
    return {params['itemInstanceId']
            for effect, params, _ in typed_effects(effects, 'equipment-threat-range')
            if 'weapon' in effect.get('equipmentKinds', ()) and params.get('itemInstanceId')}


def energy_resistance_totals(effects):
    """Spell-granted energy resistance by type; the caller picks one energy type per casting."""
    totals = {}
    for effect, params, amount in typed_effects(effects, 'energy-resistance'):
        energy = params.get('energyType')
        if energy in effect.get('energyTypes', ()) and amount is not None:
            totals[energy] = max(totals.get(energy, 0), amount)
    return totals


def spell_resistance_total(effects):
    """Highest spell-granted spell resistance rating; SR never stacks."""
    return max((amount for _, _, amount in typed_effects(effects, 'spell-resistance')
                if amount is not None), default=0)


def damage_reduction_rows(effects):
    """Spell-granted damage reduction rows; per-attack-kind filters stay on the row."""
    rows = []
    for effect, _, amount in typed_effects(effects, 'damage-reduction'):
        if amount is not None:
            rows.append(dict(amount=amount,
                             bypassAnyOf=[list(clause) for clause in effect.get('bypassAnyOf', ())],
                             **({'attackKinds': list(effect['attackKinds'])} if 'attackKinds' in effect else {})))
    return rows


def natural_enhancement_grants(effects):
    """Resolved natural-weapon enhancement grants from active fang casts.

    A single-attack grant carries its persisted naturalAttackId choice;
    greater magic fang's all-attacks mode substitutes the flat alternative
    bonus, and a worn amulet of mighty fists carries the same all-attacks
    bonus on its grant with no per-attack choice at all. Unresolvable
    caster-level amounts (level unknown) are skipped.
    """
    grants = []
    for effect, params, amount in typed_effects(effects, 'natural-weapon-enhancement'):
        if params.get('mode') == 'all' or ('allAttacksBonus' in effect and 'naturalAttackId' not in params):
            grants.append(dict(appliesTo='all-attacks', amount=effect['allAttacksBonus']))
            continue
        if amount is None or not params.get('naturalAttackId'):
            continue
        grants.append(dict(appliesTo='single-attack',
                           naturalAttackId=params['naturalAttackId'], amount=amount))
    return grants


def act_normally_chance(effects):
    """Percent chance the target acts normally each turn (bestow curse's third form).

    Adjudicate rows never flow through typed_effects, so this reads the row
    directly, still honoring the persisted curse choice; 0 when no such curse
    is active.
    """
    return next((effect['percent'] for effect, params in effects
                 if effect.get('operation') == 'act-normally-chance'
                 and choice_gates_match(effect, params)), 0)


def weapon_alignment_grants(effects, item_instance_id, item_alignment_tags=()):
    """Attacker-side alignment grants one wielded weapon instance carries.

    Reads adjudicate-mode `weapon-alignment` rows for the targeted instance.
    Returns the weapon's effective alignment tags (spell-granted, replacing
    the item's own when a grant suppresses them), bless weapon's conditional
    +1-for-bypass enhancement (never an actual attack/damage bonus), and its
    evil-foes critical auto-confirmation flag with the caller's weapon
    critical-effect exclusion carried through. An align-weapon grant on a
    weapon that already has an alignment contributes nothing, per its prose.
    """
    granted, suppress, enhancement, autoconfirm = [], False, None, None
    for effect, params in effects:
        if (effect.get('operation') != 'weapon-alignment'
                or params.get('itemInstanceId') != item_instance_id):
            continue
        if effect.get('effectiveEnhancement'):
            granted.extend(effect.get('alignments', ()))
            suppress = suppress or bool(effect.get('suppressesOtherAlignments'))
            enhancement = dict(effect['effectiveEnhancement'])
            if effect.get('autoConfirmsCriticals'):
                autoconfirm = dict(effect['autoConfirmsCriticals'])
        elif effect.get('noEffectOnAlignedWeapon') and item_alignment_tags:
            continue
        else:
            granted.append(params.get('alignment'))
    tags = list(dict.fromkeys(tag for tag in granted if tag))
    return dict(alignments=tags,
                itemAlignmentSuppressed=suppress if tags else False,
                effectiveEnhancement=enhancement,
                autoConfirmsCriticals=autoconfirm)


def weapon_size_remap(core, effects, item_instance_id, item, weapon_size):
    """Effective-size damage remap for one targeted weapon instance (shillelagh).

    The weapon deals damage as if its size were `sizeSteps` categories larger,
    walked through the corpus size-damage ladder (weaponDamageByMediumDice,
    whose large cell is one step above medium): the medium-base dice step
    forward once per size above medium, so a Medium 1d6 club becomes 2d6 and a
    quarterstaff's 1d6/1d6 becomes 2d6/2d6. Double-weapon parts remap
    independently; the +1 enhancement damage rides the equipment-enhancement
    row the same casting carries. Only nonmagical wielded club-or-staff
    instances qualify, and a ladder cell the corpus does not transcribe fails
    closed. None when no remap spell targets this instance.
    """
    row = next(((effect, params) for effect, params in effects
                if effect.get('operation') == 'weapon-size-remap'
                and params.get('itemInstanceId') == item_instance_id), None)
    if row is None:
        return None
    effect, _ = row
    if item.get('kind') != 'weapon':
        raise ValueError('Expected a weapon')
    base = item['id'].partition(':')[2] if ':' in item['id'] else item['id']
    if base not in effect['allowedBaseIds']:
        raise ValueError(f'This spell only transmutes: {effect["allowedBaseIds"]}')
    if effect.get('requiresNonmagical') and item.get('enhancementBonus', 0):
        raise ValueError('Shillelagh targets a nonmagical weapon')
    sizes = core['mechanics']['sizeCategoriesById']
    ladder = core['inventory']['equipmentSizeRules']['weaponDamageByMediumDice']
    steps = sizes[weapon_size]['order'] + effect['sizeSteps'] - sizes['medium']['order']

    def walk(dice, remaining):
        if remaining == 0:
            return dice
        if remaining > 0:
            cell = ladder.get(dice, {}).get('large')
            if cell is None or cell == '—':
                raise ValueError(f'No size-damage ladder cell for {dice}; resolve by table')
            return walk(cell, remaining - 1)
        if remaining % 2:
            raise ValueError(f'No size-damage ladder cell for {dice}; resolve by table')
        cell = ladder.get(dice, {}).get('tiny')
        if cell is None or cell == '—':
            raise ValueError(f'No size-damage ladder cell for {dice}; resolve by table')
        return walk(cell, remaining + 2)

    medium_base = item.get('damageDice', {}).get('medium')
    if not medium_base:
        raise ValueError('The item lacks medium-base damage dice')
    remapped = '/'.join(walk(part, steps) for part in medium_base.split('/'))
    result_size = {v['order']: k for k, v in sizes.items()}[sizes[weapon_size]['order'] + effect['sizeSteps']]
    return dict(damageDice=remapped, baseDamageDice=medium_base, sizeSteps=effect['sizeSteps'],
                effectiveSizeId=result_size, wieldedOnly=effect['wieldedOnly'])


def defensive_concealment(effects, *, attack_kind=None, distance_ft=None,
                          attacker_sees=True, true_seeing=False, underwater=False):
    """Highest miss-chance percent defending against one identified attack.

    Reads adjudicate-mode `defensive-concealment` rows directly. Miss chances
    never stack, so the single highest applicable grant is the answer. Ranged
    rows need the attack kind and distance-banded rows (obscuring mist) need
    the distance — a missing fact fails closed. True seeing suppresses the
    grants that say so; an attacker that cannot see the subject ignores blur;
    spells that do not function underwater (obscuring mist) contribute nothing
    there.
    """
    best = 0
    for effect, _ in effects:
        if effect.get('operation') != 'defensive-concealment':
            continue
        if underwater and effect.get('functionsUnderwater') is False:
            continue
        if effect.get('suppressedByTrueSeeing') and true_seeing:
            continue
        if effect.get('ignoredWhenAttackerCannotSee') and not attacker_sees:
            continue
        kinds = effect.get('attackKinds')
        if kinds is not None:
            if attack_kind is None:
                raise ValueError('Identify the incoming attack kind')
            if attack_kind not in kinds:
                continue
        bands = effect.get('distanceBands')
        if bands is not None:
            if distance_ft is None:
                raise ValueError('Supply the distance to the attacker')
            if distance_ft < 0:
                raise ValueError('Distance must be nonnegative')
            band = next(b for b in bands
                        if (distance_ft <= b['withinFt'] if 'withinFt' in b
                            else distance_ft > b['beyondFt']))
            best = max(best, band['missChancePercent'])
            continue
        best = max(best, effect['missChancePercent'])
    return best


def equipment_enhancement_total(effects, instance_id, kinds):
    """Highest spell-granted enhancement targeting one equipment instance.

    Enhancement bonuses do not stack, so the result is the single highest
    grant; it composes with the item's own enhancement and masterwork bonus
    through highest-same-type resolution instead of adding to them.
    """
    best = 0
    for effect, params, amount in typed_effects(effects, 'equipment-enhancement'):
        if params.get('itemInstanceId') != instance_id:
            continue
        if not set(effect.get('equipmentKinds', ())) & set(kinds):
            continue
        if amount is not None:
            best = max(best, amount)
    return best



def _planar_binding_rules():
    """The shared trap-and-service machinery of the planar binding family
    (the tiers differ only in their Hit Dice maximum). Canon: SPELLBOOK.txt."""
    return dict(
        trap=dict(requiresAMagicCircleSpellFocusedInwardWithinRange=True,
                  creatureKindMustBeKnownAndStated=True,
                  specificIndividualRequiresItsProperName=True),
        call=dict(save=dict(type='will', negates=True, onSaved='the creature resists the spell'),
                 spellResistanceDoesNotPreventTheCall=True,
                 drawnToTheTrapOnFailedSave=True),
        escape=dict(eachMethodOncePerDay=True,
                    spellResistancePittedAgainstCasterLevelCheck=True,
                    dimensionalTravel=True,
                    charismaCheckDc='15 + 1/2 caster level + Cha modifier',
                    dimensionalAnchorPreventsDimensionalTravelEscape=True,
                    aCallingDiagramMakesTheTrapMoreSecure=True,
                    ifItBreaksLooseItCanFleeOrAttack=True),
        service=dict(compelByDescribingServiceAndOfferingReward=True,
                     opposedCharismaChecks=True,
                     casterCheckBonus=dict(minimum=0, maximum=6,
                                           note='assigned by the nature of the service and the reward'),
                     creatureWinsAndRefusesOnWinningTheOpposedCheck=True,
                     newOffersAndBribesCanBeMadeOrReofferedEveryHours=24,
                     impossibleDemandsAreNeverAgreedTo=True,
                     natural1OnTheCharismaCheckBreaksFree=True,
                     completedServiceSendsTheCreatureBackInstantly=True,
                     theCreatureMightLaterSeekRevenge=True,
                     openEndedTask=dict(maximumDurationDaysPerCasterLevel=1,
                                        creatureGainsAnImmediateChanceToBreakFree=True)))


def _planar_ally_rules():
    """The shared deity-sent bargain machinery of the planar ally family.
    Canon: SPELLBOOK.txt."""
    return dict(
        deitySendsAnElementalOrOutsiderOfTheDeitysChoice=True,
        paymentSchedule=[
            dict(taskUpTo='1 minute per caster level', paymentPerHitDiceGp=100),
            dict(taskUpTo='1 hour per caster level', paymentPerHitDiceGp=500),
            dict(taskUpTo='one day per caster level', paymentPerHitDiceGp=1000)],
        payment=dict(mustBeMadeBeforeTheCreatureAgreesToServe=True,
                     nonhazardousTaskRequiresHalf=True,
                     especiallyHazardousTaskMayRequireAGreaterGift=True,
                     suicidalTasksAreGenerallyRefused=True,
                     ethosAlignedTasksMayHalveOrWaivePayment=True),
        bargainingTakesAtLeastOneRoundActionsBeginTheRoundAfterArrival=True,
        mustBeAbleToCommunicateToBargain=True,
        calledCreatureActuallyDiesWhenKilledUnlikeASummonedCreature=True,
        atTaskEndTheCreatureReturnsHomeAfterReportingBack=True,
        spellTakesTheCalledCreaturesAlignmentType=True)



def _raise_dead_machinery():
    """The shared coming-back-from-the-dead ordeal of the raise-dead trio
    (the tiers differ in their remains requirements, duration limits,
    restoration, and the creatures they may return). Canon: SPELLBOOK.txt."""
    return dict(
        soulMustBeFreeAndWillingToReturn=dict(
            ifNotWillingTheSpellDoesNotWork=True,
            aSubjectThatWantsToReturnReceivesNoSavingThrow=True),
        deadNoLongerThan='one day per caster level',
        ordeal=dict(loses='one level (or 1 Hit Die), as if lost to an energy-draining '
                          'creature',
                    if1stLevelLosesConstitution=2,
                    ifThisWouldReduceConTo0OrLessItCantBeRaised=True,
                    thisLevelHdOrConstitutionLossCannotBeRepairedByAnyMeans=True,
                    preparedSpells='50% chance of losing any given prepared spell upon '
                                   'being raised, in addition to losing spells for losing '
                                   'a level',
                    spontaneousSlots='50% chance of losing any given unused spell slot '
                                     'as if it had been used to cast a spell, in addition '
                                     'to losing spell slots for losing a level'),
        raised=dict(hitPointsEqual='its current Hit Dice',
                    abilityScoresDamagedTo0AreRaisedTo=1,
                    normalPoisonAndNormalDiseaseAreCured=True,
                    magicalDiseasesAndCursesAreNotUndone=True,
                    closesMortalWoundsAndRepairsMostLethalDamage=True,
                    bodyMustBeWhole='otherwise, missing parts are still missing',
                    equipmentAndPossessionsUnaffected=True),
        cannotRaise=['a creature turned into an undead creature',
                     'a creature killed by a death effect', 'constructs',
                     'elementals', 'outsiders', 'undead creatures',
                     'a creature that has died of old age'],
        material='diamonds worth a total of at least 5,000 gp')



def _teleport_familiarity_table():
    """The d% arrival table of the teleport family (false destination
    rolls 1d20+80). Canon: SPELLBOOK.txt."""
    return dict(
        veryFamiliar=dict(onTarget='01-97', offTarget='98-99', similarArea='100', mishap='\u2014'),
        studiedCarefully=dict(onTarget='01-94', offTarget='95-97', similarArea='98-99',
                              mishap='100'),
        seenCasually=dict(onTarget='01-88', offTarget='89-94', similarArea='95-98',
                          mishap='99-100'),
        viewedOnce=dict(onTarget='01-76', offTarget='77-88', similarArea='89-96',
                        mishap='97-100'),
        falseDestination=dict(onTarget='\u2014', offTarget='\u2014', similarArea='81-92',
                              mishap='93-100'))


def _teleport_party_rules():
    """The carried-objects and willing-creature limits the teleport family
    spells share. Canon: SPELLBOOK.txt."""
    return dict(
        carriedObjectsLimit='caster-maximum-load',
        willingCreaturesPerThreeCasterLevels=1, largeCountsAsTwoMedium=True,
        hugeCountsAsTwoLarge=True, contactRequired=True)



def _energy_blast(energy, **fields):
    """The shared Evocation blast shape: energy, the dice schedule, the
    save, the area, and spell resistance; per-spell fields override. Canon:
    SPELLBOOK.txt."""
    row = dict(operation='damage-delivery', applicationMode='adjudicate',
               spellResistance=True)
    damage = dict(energy=energy)
    for key in ('dice', 'dicePerCasterLevel', 'maximumDice',
                'dicePerTwoCasterLevels'):
        if key in fields:
            damage[key] = fields.pop(key)
    row['damage'] = damage
    for key in ('save', 'area', 'attack'):
        if key in fields:
            row[key] = fields.pop(key)
    row.update(fields)
    return row



def _bigby_hand(**tier):
    """The shared Large-force-hand machinery of the Bigby's hand family
    (the tiers differ in their offense). Canon: SPELLBOOK.txt."""
    return dict(
        operation='bigby-hand', applicationMode='adjudicate',
        hand='a Large magic hand, 10 feet long and about that wide',
        hitPointsEqual='your undamaged hit points',
        armorClass=20, armorClassComponents='–1 size, +11 natural',
        nothingFoolsIt='sticks with the selected opponent in spite of darkness, '
                       'invisibility, polymorphing, or any other attempt at hiding '
                       'or disguise',
        neverProvokesAttacksOfOpportunity=True,
        cannotPushThroughAWallOfForceOrEnterAnAntimagicField=True,
        suffersTheFullEffectOfAPrismaticWallOrSphere=True,
        savingThrowsAsItsCaster=True,
        disintegrateOrASuccessfulDispelMagicDestroysIt=True,
        directingToANewTarget='a move action',
        pushPast=dict(creaturesWeighingAtMostPounds=2000,
                      slowedTo='half normal speed',
                      heavierCreatures='speed unaffected, but attacks still '
                                       'affected'),
        **tier)


def _alignment_detect(alignment, vulnerable_alignment, extra=None):
    """The shared machinery of the detect-alignment quartet: the three-round
    study ladder, the overwhelming-aura stun, the five-row aura-power table,
    the lingering-aura table, and the barrier list. The TXT prints detect
    good and detect law with detect evil's body verbatim plus an override
    paragraph, and detect chaos likewise; the override text rides each row
    with the borrowed body noted. Canon: SPELLBOOK.txt."""
    row = dict(
        operation='alignment-detection', applicationMode='adjudicate',
        detects=f'the auras of {alignment}',
        studyLadder=[
            dict(round=1, reveals=f'presence or absence of {alignment}'),
            dict(round=2, reveals='number of auras (creatures, objects, or '
                                  'spells) in the area and the power of the '
                                  'most potent aura present'),
            dict(round=3, reveals='the power and location of each aura',
                 outOfLineOfSight=dict(directionOnly=True))],
        overwhelmingAuraStun=dict(
            ifYouAreOf=vulnerable_alignment,
            andTheStrongestAurasPowerIsOverwhelming=True,
            andTheHdOrLevelOfTheSourceIs=dict(atLeast='twice your character '
                                                     'level'),
            youAreStunnedFor='1 round', theSpellEnds=True),
        auraPowerTable=[
            dict(creatureOrObject='evil creature¹ (HD)', faint='10 or lower',
                 moderate='11–25', strong='26–50',
                 overwhelming='51 or higher'),
            dict(creatureOrObject='undead (HD)', faint='2 or lower',
                 moderate='3–8', strong='9–20', overwhelming='21 or higher'),
            dict(creatureOrObject='evil outsider (HD)', faint='1 or lower',
                 moderate='2–4', strong='5–10', overwhelming='11 or higher'),
            dict(creatureOrObject='cleric of an evil deity² (class levels)',
                 faint='1', moderate='2–4', strong='5–10',
                 overwhelming='11 or higher'),
            dict(creatureOrObject='evil magic item or spell (caster level)',
                 faint='2nd or lower', moderate='3rd–8th', strong='9th–20th',
                 overwhelming='21st or higher')],
        auraPowerFootnotes=dict(
            exceptFor=dict(undead=True, outsiders=True,
                           whichHaveTheirOwnEntries=True),
            someNonClericsMayRadiate=dict(anAuraOfEquivalentPower=True,
                                          theClassDescriptionIndicates=True)),
        multipleCategories=dict(theSpellIndicatesTheStrongerOfTheTwo=True),
        lingeringAura=dict(
            afterItsOriginalSource=dict(
                spells='dissipates', creaturesOrMagicItems='is destroyed'),
            indicates='an aura strength of dim (even weaker than a faint '
                      'aura)',
            originalStrengthDuration=[
                dict(strength='Faint', duration='1d6 rounds'),
                dict(strength='Moderate', duration='1d6 minutes'),
                dict(strength='Strong', duration='1d6x10 minutes'),
                dict(strength='Overwhelming', duration='1d6 days')]),
        notDetected=dict(animals=True, traps=True, poisons=True,
                         otherPotentialPerils=True),
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']),
        borrowedBodyNote='the TXT prints this spell with the detect evil '
                         'body verbatim; the alignment-specific machinery '
                         'above is transcribed as the override paragraph '
                         'states it',
        area='cone-shaped emanation')
    if extra:
        row.update(extra)
    return row


def _energy_protection(energy, resist_energy_note=None):
    """The shared machinery of the protection-from-energy family: the
    temporary immunity, the 12-points-per-caster-level pool (120 maximum
    at 10th), and the resist-energy overlap note. Canon: SPELLBOOK.txt."""
    return dict(
        operation='energy-protection', applicationMode='adjudicate',
        grants=dict(temporaryImmunityTo=energy),
        pool=dict(absorbs='12 points per caster level',
                  maximum='120 points at 10th level',
                  of=f'{energy} damage',
                  whenDischarged=dict(theSpellIs=dict(discharged=True))),
        note=f'protection from {energy} overlaps (and does not stack with) '
             'resist energy. If a character is warded by protection from '
             f'{energy} and resist energy, the protection spell absorbs '
             'damage until its power is exhausted.',
        targetRange='creature touched',
        saveType='fortitude', saveMode='negates', harmless=True,
        spellResistance=True,
        **({'extraNote': resist_energy_note} if resist_energy_note else {}))


def _dispel_common(maximum, remove_curse=False):
    """The shared machinery of the dispel family — the TXT gives greater
    dispel magic the full dispel magic prose, overriding only the dispel
    check's maximum caster level and adding the remove-curse clause.
    Canon: SPELLBOOK.txt."""
    effect = dict(
        operation='dispel', applicationMode='adjudicate',
        threeModes=['targeted dispel', 'area dispel', 'counterspell'],
        note='a dispelled spell ends as if its duration had expired; '
             'spell-like effects can be dispelled but not countered',
        targetedDispel=dict(
            dispelCheck=dict(formula='1d20 + your caster level',
                             maximum=maximum,
                             againstDc="11 + the spell's caster level",
                             onSuccess='that spell is dispelled',
                             onFail='that spell remains in effect'),
            targetIsConjuredObjectOrCreature=dict(
                endsTheSpellThatConjuredIt=True),
            magicItem=dict(suppressed=dict(forRounds='1d4',
                                           becomesNonmagical=True),
                           interdimensionalInterface=dict(
                               temporarilyClosed=True)),
            artifactsAndDeities=dict(unaffectedByMortalMagic=True),
            spellsYouCastYourself=dict(dispelCheckSucceedsAutomatically=True)),
        areaDispel=dict(
            radiusFt=20,
            againstCreatures=dict(
                firstCheckAgainst='the spell with the highest caster level',
                onFail='checks against progressively weaker spells',
                until='one spell is dispelled (discharging the dispel magic '
                      'spell so far as that target is concerned) or all '
                      'checks fail',
                magicItemsNotAffected=True),
            againstObjects=dict(asWithCreatures=True,
                                magicItemsNotAffected=True),
            ongoingAreaOrEffectSpells=dict(
                pointOfOriginWithin=dict(dispelCheckToEnd=True)),
            overlappingArea=dict(endTheEffectOnlyWithin=True),
            conjuredObjectOrCreature=dict(
                checkToEnd=dict(returningItWhenceItCame=True)),
            spellsYouHaveCast=dict(mayChooseToSucceedAutomatically=True)),
        counterspell=dict(
            targets=dict(aSpellcaster=True),
            unlikeATrueCounterspell=dict(
                theDispelMayNotWork=dict(youMust=dict(
                    make=dict(aDispelCheck=True))))),
        instantaneousDurations=dict(
            cantBeDispelMagicTargets=dict(theEffectIsAlreadyOver=True)),
        targetRange='one spellcaster, creature, or object; or 20-ft.-radius '
                    'burst',
        spellResistance=False)
    if remove_curse:
        effect['greater'] = dict(
            canAlsoDispel=dict(anyEffectThatRemoveCurseCanRemove=True))
    return effect


def _glyph_common(blast_max, stored_max, diamond_gp):
    """The shared machinery of the glyph-of-warding pair — the TXT gives
    greater glyph of warding the full glyph of warding prose, overriding
    only the blast maximum (10d8), the stored spell's level cap (6th), and
    the diamond (400 gp). Canon: SPELLBOOK.txt."""
    return dict(
        operation='glyph-ward', applicationMode='adjudicate',
        inscription=dict(harms=dict(thoseWho=dict(
            enterPassOrOpen=dict(theWardedAreaOrObject=True)))),
        canGuard=['a bridge or passage', 'a portal', 'a chest or box'],
        triggerConditions=dict(
            password=dict(youSet=dict(whenCastingTheSpell=True),
                typicallyAnyCreatureEntering=dict(
                    withoutSpeaking=dict(it=True))),
            alternativelyOrInAddition=dict(
                physicalCharacteristics=['height', 'weight'],
                creatureTypeSubtypeOrKind=True,
                alignment=['good', 'evil', 'law', 'chaos'],
                thoseOfYourReligion=True)),
        cannotBeSetAccordingTo=dict(byClassHitDiceOrLevel=True),
        respondToInvisibleCreatures=dict(normally=True),
        notTriggeredBy=dict(thoseWhoTravelPast=dict(ethereally=True)),
        multipleGlyphs=dict(cannotBeCastOn=dict(theSameArea=True),
            cabinetDrawers=dict(separatelyWarded=True)),
        tracery=dict(faintlyGlowingLines=dict(aroundTheWardingSigil=True)),
        whenCompleted=dict(theGlyphAndTracery=dict(
            becomeNearlyInvisible=True)),
        glyphInteraction=dict(
            physicalOrMagicalProbing=dict(cannotAffectOrBypass=True),
            dispellable=True,
            canBeFooledBy=dict(
                magicalEffects=['mislead', 'polymorph', 'nondetection'],
                nonmagicalDisguises=False)),
        identification=dict(readMagic=dict(
            dc13SpellcraftCheck=True,
            doesNotDischarge=dict(theGlyph=True),
            reveals=dict(basicNature=['version', 'type of damage caused',
                                      'what spell is stored']))),
        magicTrapNote=dict(detectedAndDisabledBy=dict(
            aRogueOnly=dict(searchSkill=dict(toFind=True),
                             disableDevice=dict(toThwart=True))),
            dc='28 (25 + spell level)'),
        blastGlyph=dict(
            damage=dict(dice='1d8 per two caster levels',
                        maximum=blast_max,
                        to=['the intruder',
                            'all within 5 feet of him or her'],
                        type=['acid', 'cold', 'fire', 'electricity',
                              'sonic'],
                        typeChoiceMade=dict(atTimeOfCasting=True)),
            reflex=dict(save=dict(forHalfDamage=True)),
            spellResistanceApplies=True),
        spellGlyph=dict(
            stores=dict(anyHarmfulSpell=dict(
                youKnow=dict(ofLevelOrLower=stored_max))),
            levelDependentFeatures=dict(basedOn=dict(
                yourCasterLevel=dict(atGlyphCastingTime=True))),
            targeting=dict(
                aTargetSpell=dict(targets=dict(theIntruder=True)),
                anAreaOrAmorphousEffect=dict(centeredOn=dict(
                    theIntruder=True)),
                summonedCreatures=dict(appearAsCloseAsPossible=dict(
                    toTheIntruder=True, andAttack=True))),
            saves=dict(dcBasedOn=dict(theLevelOf=dict(
                theSpellStored=dict(inTheGlyph=True))))),
        material=f'incense sprinkled with powdered diamond worth at least '
                 f'{diamond_gp} gp',
        targetRange='object touched or up to 5 sq. ft./level',
        savingThrowSeeTextNote='blast glyph reflex half; spell glyph saves '
                               'per the stored spell',
        spellResistanceSeeTextNote='no (object) and yes; see text')


def catalogs(spells, feats, skills, traits=(), flaws=()):
    spell_by_id = {s['id']: s for s in spells}
    skill_by_name = {s['name'].casefold(): s['id'] for s in skills}
    spell_effects, feat_effects = {}, {}
    trait_effects, flaw_effects = {}, {}

    def spell(key, effects, *, duration=None, **extra):
        record = spell_by_id[key]
        timing = record['timing']['duration']
        derived = {field: timing[field] for field in ('unit', 'perCasterLevel', 'amount')
                   if field in timing}
        if duration is False:
            # Caller asserts the row is never applied as a spell instance
            # (adjudicate-only deliveries); its duration lives in the outcome
            # data instead.
            duration = None
        elif 'unit' not in derived:
            if duration is None:
                # Instantaneous and permanent spells carry no expiry math; the
                # kind rides the row so apply_spell treats them accordingly.
                if timing.get('kind') in ('instantaneous', 'permanent'):
                    duration = {'kind': timing['kind']}
                else:
                    raise ValueError(f'Missing effect duration: {key}')
        else:
            duration = derived
        if record['duration'].get('dismissible') and duration is not None:
            duration['dismissible'] = True
        spell_effects[key] = [dict(effect, id=f'{key}:{i}', target='recipient',
                                   application='confirmed-by-player', duration=duration,
                                   source={'file': record['file'], 'heading': record['name']}, **extra)
                              for i, effect in enumerate(effects, 1)]

    def feat(key, *effects):
        feat_effects[key] = [dict(effect, id=f'{key}:{i}', source=feats[key]['source'])
                             for i, effect in enumerate(effects, 1)]

    spell('protection-from-energy', [dict(
        operation='absorb-energy-damage', energyTypes=['acid', 'cold', 'electricity', 'fire', 'sonic'],
        pointsPerCasterLevel=12, maximumPoints=120, sharedPool=True,
        expiresWhenDepleted=True, precedesEnergyResistance=True)])
    spell('light', [dict(operation='illumination', applicationMode='adjudicate',
        brightRadiusFt=20, dimBeyondFt=20,
        countersDarknessOfEqualOrLowerLevel=True,
        inertInsideMagicalDarkness=True)])
    # Expenditure-driven one-shots: the bonus is consumed by the single roll it
    # applies to and is never a standing sheet modifier. True Strike's local
    # prose scopes it to "Your next single attack roll (if it is made before
    # the end of the next round)", so its window is two rounds from the cast;
    # the miss-chance immunity rides the same consumed grant. Guidance lasts
    # "1 minute or until discharged" and the caller picks the roll beforehand.
    def one_shot(scope, bonus, bonus_type, **extra):
        return dict(operation='one-shot', scope=scope, bonus=bonus, bonusType=bonus_type, **extra)

    spell('true-strike', [one_shot('attack-roll', 20, 'insight',
                                   ignoreMissChance=True)],
          duration={'unit': 'round', 'amount': 2})
    spell('guidance', [one_shot('any-single-roll', 1, 'competence',
                                scopeChoices=['attack-roll', 'save', 'skill-check'],
                                endsSpellWhenUsed=True)])
    # Magic fang raises one natural weapon's attack and damage rolls (+1
    # enhancement); greater magic fang scales +1 per four caster levels
    # (maximum +5) on one natural weapon, or all natural weapons at a flat +1
    # — the caller's mode and attack choice persist on the cast instance.
    spell('magic-fang', [dict(operation='natural-weapon-enhancement', amount=1,
                              appliesTo='single-attack', choiceFields=['naturalAttackId'],
                              doesNotMakeUnarmedStrikeLethal=True)])
    spell('magic-fang-greater', [dict(
        operation='natural-weapon-enhancement',
        amount={'kind': 'caster-level-steps', 'base': 1, 'start': 0, 'every': 4, 'step': 1, 'max': 5},
        appliesTo='single-attack', choiceFields=['mode', 'naturalAttackId'], allAttacksBonus=1,
        doesNotMakeUnarmedStrikeLethal=True,
        choiceValues={'mode': ['single', 'all']})])
    # Dice-based ability-score attacks. Ray of Enfeeblement and Touch of
    # Idiocy are temporary penalties (the die is rolled at application and
    # persists on the cast instance; the score cannot drop below 1). Bestow
    # curse is permanent until removed, never dispelled; its three forms are
    # choice-gated on the persisted curseEffect. Poison and contagion deal
    # true ability damage caller-side against the cure-ledger actor record.
    # Canon: SPELLBOOK.txt.
    spell('ray-of-enfeeblement', [dict(
        modifier('ability:str',
                 {'kind': 'dice-plus-caster-level-steps', 'dice': '1d6',
                  'base': 1, 'start': 1, 'every': 2, 'step': 1, 'max': 5, 'multiplier': -1},
                 floorScore=1, recalculateDerivedStats=True))])
    spell('touch-of-idiocy', [dict(
        modifier('ability:' + ability, {'kind': 'dice', 'dice': '1d6', 'multiplier': -1},
                 floorScore=1, rollGroup='penalty', recalculateDerivedStats=True,
                 **({'grantsSkillPoints': False} if ability == 'int' else
                    {'grantsBonusSpellSlots': False, 'affectsSpellSaveDc': True})))
        for ability in ('int', 'wis', 'cha')])
    curse_abilities = []
    for ability in ('str', 'dex', 'con', 'int', 'wis', 'cha'):
        qualifiers = dict(recalculateDerivedStats=True)
        if ability == 'con':
            qualifiers['hpPolicy'] = 'adjust-current-and-max-by-hd-not-temporary-hp'
        if ability == 'int':
            qualifiers['grantsSkillPoints'] = False
        if ability in ('int', 'wis', 'cha'):
            qualifiers.update(grantsBonusSpellSlots=False, affectsSpellSaveDc=True)
        curse_abilities.append(dict(
            modifier('ability:' + ability, -6, floorScore=1,
                     choiceFields=['curseEffect', 'ability'],
                     choiceValues={'curseEffect': ['ability-score', 'penalties', 'act-normally'],
                                   'ability': ['str', 'dex', 'con', 'int', 'wis', 'cha']},
                     choiceRequiredWhen={'ability': {'curseEffect': 'ability-score'}},
                     choiceGate=[{'field': 'curseEffect', 'equals': 'ability-score'},
                                 {'field': 'ability', 'equals': ability}], **qualifiers)))
    curse_rows = curse_abilities + [
        modifier(stat, -4, choiceFields=['curseEffect'],
                 choiceValues={'curseEffect': ['ability-score', 'penalties', 'act-normally']},
                 choiceGate={'field': 'curseEffect', 'equals': 'penalties'})
        for stat in ('attack', 'save', 'ability-check', 'skill')
    ] + [dict(operation='act-normally-chance', percent=50, applicationMode='adjudicate',
              choiceFields=['curseEffect'],
              choiceValues={'curseEffect': ['ability-score', 'penalties', 'act-normally']},
              choiceGate={'field': 'curseEffect', 'equals': 'act-normally'})]
    # Bestow curse cannot be dispelled, but break enchantment, limited wish,
    # miracle, remove curse, or wish remove it; remove curse counters it.
    spell('bestow-curse', [dict(row, cannotBeDispelled=True) for row in curse_rows])
    # Poison and contagion deal true ability damage caller-side against the
    # cure-ledger actor record.
    spell('poison', [dict(
        operation='ability-damage', applicationMode='adjudicate',
        statId='ability:con', dice='1d10',
        saveType='fortitude', saveMode='negates',
        saveDcFormula='DC 10 + 1/2 your caster level + your Wis modifier',
        saveDcBase=10, saveDcHalfCasterLevel=True, saveDcAbility='wis',
        onsetSeconds=[0, 60])])
    spell('contagion', [dict(
        operation='infect-disease', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates',
        choiceFields=['disease'],
        choiceValues={'disease': ['blinding-sickness', 'cackle-fever', 'filth-fever',
                                  'mindfire', 'red-ache', 'the-shakes', 'slimy-doom']},
        strikesImmediately=True, subsequentSavesFrom='disease',
        diseaseIds=['blinding-sickness', 'cackle-fever', 'filth-fever', 'mindfire',
                    'red-ache', 'the-shakes', 'slimy-doom'],
        diseaseNotes={'blinding-sickness': 'Each time a victim takes 2 or more points '
                      'of Strength damage from blinding sickness, he or she must make '
                      'another Fortitude save (using the disease\'s save DC) or be '
                      'permanently blinded.'})])
    spell('remove-curse', [dict(
        operation='remove-curse', applicationMode='adjudicate',
        dispelsSpellIds=['bestow-curse'], doesNotCleanseCursedEquipment=True,
        mayRequireMinimumCasterLevel=True)],
        countersAndDispels=['bestow-curse'])
    spell('break-enchantment', [dict(
        operation='break-enchantment', applicationMode='adjudicate',
        freesFrom=['enchantment', 'transmutation', 'curse'],
        casterLevelCheckDice='1d20', casterLevelCheckCap=15, dcBase=11,
        cursedItemDc=25, nondispellableSpellMaxLevel=5)])
    # Spell immunity wards one specified spell per four caster levels with
    # unbeatable spell resistance (ceiling 4th; greater 8th), so it never
    # blocks a spell for which spell resistance does not apply; only one
    # immunity spell can be active at a time. The selected spells persist on
    # the cast instance for blocks_effect. Globe of invulnerability excludes
    # spell effects of 3rd level or lower and "also excludes 4th-level spells"
    # — 4th or lower net — from affecting its occupants, using the level
    # appropriate to the incoming spell's caster; crossing-area suppression
    # stays caller-adjudicated. Canon: SPELLBOOK.txt.
    spell('spell-immunity', [dict(
        operation='spell-immunity', applicationMode='adjudicate',
        maxSpellLevel=4, selectionAllowance='one per four caster levels',
        exclusiveGroup='spell-immunity', protectionVia='unbeatable-spell-resistance',
        choiceFields=['selectedSpells'], choiceKind='spell-selection')])
    spell('spell-immunity-greater', [dict(
        operation='spell-immunity', applicationMode='adjudicate',
        maxSpellLevel=8, selectionAllowance='one per four caster levels',
        exclusiveGroup='spell-immunity', protectionVia='unbeatable-spell-resistance',
        choiceFields=['selectedSpells'], choiceKind='spell-selection')])
    spell('globe-of-invulnerability', [dict(
        operation='globe-invulnerability', applicationMode='adjudicate',
        spellLevelMax=4, levelRule='use the level appropriate to the caster',
        suppressesEnteringEffects=True, areaSemantics='caller-adjudicated')])
    # Defensive concealment: miss-chance grants the attack resolver consumes;
    # concealment is not a sheet number, so these are adjudicate rows read by
    # defensive_concealment. Miss chances never stack (combat catalog's
    # concealment row: stacks=False) — the caller uses the single highest
    # applicable grant. See invisibility does not counteract blur; only true
    # seeing suppresses it, and an attacker that cannot see the subject
    # ignores the spell (their own unseen-opponent penalties live elsewhere).
    # Displacement is total-concealment-like but targetable normally. Entropic
    # shield deflects only ranged attacks for which the attacker rolls.
    # Obscuring mist bands by distance, obscures all sight including
    # darkvision beyond 5 feet, disperses in the wind table's rounds (strong
    # wind 1, moderate 4), burns away under the named fiery spells, and does
    # not function underwater; the caller ends the instance on dispersal.
    # Canon: SPELLBOOK.txt.
    spell('blur', [dict(
        operation='defensive-concealment', applicationMode='adjudicate',
        missChancePercent=20, suppressedByTrueSeeing=True,
        ignoredWhenAttackerCannotSee=True)])
    spell('displacement', [dict(
        operation='defensive-concealment', applicationMode='adjudicate',
        missChancePercent=50, suppressedByTrueSeeing=True, totalConcealmentLike=True,
        targetableNormally=True)])
    spell('entropic-shield', [dict(
        operation='defensive-concealment', applicationMode='adjudicate',
        missChancePercent=20, attackKinds=['ranged'], requiresAttackRoll=True)])
    spell('obscuring-mist', [dict(
        operation='defensive-concealment', applicationMode='adjudicate',
        distanceBands=[dict(withinFt=5, missChancePercent=20),
                       dict(beyondFt=5, missChancePercent=50, totalConcealment=True)],
        obscuresSightBeyondFt=5,
        windDispersalRounds={'moderate': 4, 'strong': 1},
        burnedAwayBySpellIds=['fireball', 'flame-strike', 'wall-of-fire'],
        functionsUnderwater=False)])
    # Condition spells: the conditions are fully typed, so the spell wiring is
    # the save plus the condition instance its outcome attaches. Fear-family
    # rows carry effectFamily so remove fear's suppression and dispel match;
    # durations keep their canon units and the delivery module converts to
    # seconds. Canon: SPELLBOOK.txt.
    spell('cause-fear', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='partial', hitDiceMaximum=5, effectFamily='fear',
        outcomes=dict(failed=dict(conditionId='frightened', durationRoundsDice='1d4'),
                      saved=dict(conditionId='shaken', durationRounds=1)),
        countersAndDispels=['remove-fear'])], duration=False)
    spell('doom', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', effectFamily='fear',
        outcomes=dict(failed=dict(conditionId='shaken', durationMinutesPerCasterLevel=1)))])
    spell('blindness-deafness', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', dismissible=True,
        choiceFields=['conditionId'],
        choiceValues={'conditionId': ['blinded', 'deafened']},
        outcomes=dict(failed=dict(conditionId='$conditionId', permanent=True)))])
    spell('fear', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='partial', effectFamily='fear',
        outcomes=dict(failed=dict(conditionId='panicked', durationRoundsPerCasterLevel=1),
                      saved=dict(conditionId='shaken', durationRounds=1)))], duration=False)
    # The 2026-12-04 condition-delivery batch: one save, one known condition per
    # outcome, every restriction the prose states kept as a fail-closed gate the
    # caller answers for the target. Hit-dice pools (sleep, the fascinate family)
    # are caller allocations; the rows record the pool and its selection order.
    # Canon: SPELLBOOK.txt.
    spell('daze', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDiceMaximum=4,
        affectsCreatureTypes=['humanoid'],
        outcomes=dict(failed=dict(conditionId='dazed', durationRounds=1)),
        targetNote='A dazed subject is not stunned, so attackers get no special advantage against it.')],
        duration=False)
    spell('daze-monster', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDiceMaximum=6,
        excludesCreatureTypes=['undead', 'construct'],
        targetNote='Daze monster can affect any one living creature of any type; '
                   'a dazed subject is not stunned, so attackers get no special advantage against it.',
        outcomes=dict(failed=dict(conditionId='dazed', durationRounds=1)))],
        duration=False)
    spell('sleep', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDicePool=4,
        poolAllocation='fewest-first-closest-first-wasted-remainder',
        excludesCreatureTypes=['construct', 'undead'],
        refusesWhenActive=['unconscious'],
        wakeOnDamage=True, wakeByStandardAction=True,
        wakeNote='Slapping or wounding awakens an affected creature, but normal noise does not; '
                 'awakening a creature is a standard action (an application of the aid another action).',
        targetNote='Sleeping creatures are helpless.',
        outcomes=dict(failed=dict(conditionId='helpless', permanent=True)))], duration=False)
    spell('stinking-cloud', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates',
        outcomes=dict(failed=dict(conditionId='nauseated', durationRoundsDice='1d4+1')),
        durationBegins='when-the-target-leaves-the-area', nauseatingWhileInsideArea=True,
        reSaveEachRoundInArea=True)], duration=False)
    spell('confusion', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates',
        outcomes=dict(failed=dict(conditionId='confused', durationRoundsPerCasterLevel=1)),
        behaviorRidesCondition=True)], duration=False)
    spell('confusion-lesser', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates',
        outcomes=dict(failed=dict(conditionId='confused', durationRounds=1)),
        behaviorRidesCondition=True)], duration=False)
    spell('touch-of-fatigue', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates',
        outcomes=dict(failed=dict(conditionId='fatigued', durationRoundsPerCasterLevel=1)),
        refusesWhenActive=['fatigued'],
        targetNote='This spell has no effect on a creature that is already fatigued; unlike with '
                   'normal fatigue, the effect ends as soon as the spell\'s duration expires.')],
        duration=False)
    spell('waves-of-fatigue', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType=None, saveMode=None, excludesCreatureTypes=['undead', 'construct'],
        refusesWhenActive=['fatigued'],
        targetNote='This spell has no effect on a creature that is already fatigued.',
        outcomes=dict(failed=dict(conditionId='fatigued', recoversPerConditionRules=True)))],
        duration=False)
    spell('waves-of-exhaustion', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType=None, saveMode=None, excludesCreatureTypes=['undead', 'construct'],
        refusesWhenActive=['exhausted'],
        targetNote='This spell has no effect on a creature that is already exhausted.',
        outcomes=dict(failed=dict(conditionId='exhausted', recoversPerConditionRules=True)))],
        duration=False)
    spell('flare', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', requiresAnySense=['sight'],
        refusesWhenActive=['dazzled'],
        targetNote='Sightless creatures, as well as creatures already dazzled, are not affected by flare.',
        outcomes=dict(failed=dict(conditionId='dazzled', durationMinutes=1)))], duration=False)
    spell('sound-burst', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='partial', requiresAnySense=['hearing'],
        targetNote='Creatures that cannot hear are not stunned but are still damaged.',
        outcomes=dict(failed=dict(conditionId='stunned', durationRounds=1)))], duration=False)
    spell('shout', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='partial',
        outcomes=dict(failed=dict(conditionId='deafened', durationRoundsDice='2d6')),
        targetNote='A successful save negates the deafness and halves the damage (caller side).')],
        duration=False)
    spell('shout-greater', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='partial',
        outcomes=dict(failed=dict(conditionId='stunned', durationRounds=1)),
        targetNote='The stun is negated by a successful save.'),
        dict(operation='condition-delivery', applicationMode='adjudicate',
             saveType='fortitude', saveMode='partial',
             outcomes=dict(failed=dict(conditionId='deafened', durationRoundsDice='4d6'),
                           saved=dict(conditionId='deafened', durationRoundsDice='4d6',
                                      durationMultiplier=0.5)),
             targetNote='A successful save negates the stunning and halves the deafness duration.')], duration=False)
    spell('glitterdust', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates',
        # SPELLBOOK.txt, Glitterdust: "blinded ... for the duration of the spell"
        # with Duration: 1 round/level (drift audit D3 extension: the stray 1d4
        # contradicted the canon block).
        outcomes=dict(failed=dict(conditionId='blinded', durationRoundsPerCasterLevel=1)))],
        duration=False)
    spell('scare', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='partial', hitDiceMaximum=5, effectFamily='fear',
        outcomes=dict(failed=dict(conditionId='frightened', durationRoundsPerCasterLevel=1),
                      saved=dict(conditionId='shaken', durationRounds=1)),
        countersAndDispels=['cause-fear'])], duration=False)
    spell('hypnotism', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDicePoolDice='2d4',
        poolAllocation='fewest-first', requiresAnySense=['sight', 'hearing'],
        saveModifierContexts=dict(inCombat=2, singleTargetOutOfCombat=-2), dismissible=True,
        attitudeShiftSteps=2,
        targetNote='While the subject is fascinated it reacts as though two steps more friendly; '
                   'a creature that fails its save does not remember being enspelled.',
        outcomes=dict(failed=dict(conditionId='fascinated', durationRoundsDice='2d4')))],
        duration=False)
    spell('hypnotic-pattern', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDicePoolDice='2d4+caster level (maximum 10)',
        poolAllocation='fewest-first-closest-first-wasted-remainder', requiresAnySense=['sight'],
        outcomes=dict(failed=dict(conditionId='fascinated', followsConcentration=True)))],
        duration=False)
    spell('animal-trance', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDicePoolDice='2d6',
        poolAllocation='closest-first', requiresIntelligenceMaximum=2,
        saveExceptions='A magical beast, a dire animal, or an animal trained to attack or guard '
                       'is allowed a saving throw; an animal not trained to attack or guard is not.',
        outcomes=dict(failed=dict(conditionId='fascinated', followsConcentration=True)))],
        duration=False)
    spell('rainbow-pattern', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDicePool=24,
        poolAllocation='fewest-first-closest-first', requiresAnySense=['sight'],
        patternMayMoveFt=30, secondSaveWhenLedIntoDanger=True, dismissible=True,
        outcomes=dict(failed=dict(conditionId='fascinated', followsConcentration=True)))],
        duration=False)
    spell('tashas-hideous-laughter', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', requiresIntelligenceMinimum=3,
        saveModifierCrossType=4,
        targetNote='It collapses into gales of manic laughter, falling prone; it can take no actions '
                   'while laughing but is not considered helpless, and acts normally after the spell ends.',
        outcomes=dict(failed=dict(conditionId='prone', durationRoundsPerCasterLevel=1))),
        dict(operation='condition-delivery', applicationMode='adjudicate',
             saveType='will', saveMode='negates', requiresIntelligenceMinimum=3,
             saveModifierCrossType=4,
             outcomes=dict(failed=dict(conditionId='dazed', durationRoundsPerCasterLevel=1)))],
        duration=False)
    # The hold family: paralysis with the prose's retry clause — the subject
    # attempts a new saving throw each round on its turn (a full-round action
    # that does not provoke) and a success ends the effect, so the rows record
    # the escape save the resolver answers from the instance's stored DC.
    # Canon: SPELLBOOK.txt.
    hold_targets = {
        'hold-person': 'One humanoid creature',
        'hold-person-mass': 'All humanoids within 30 feet of the target point '
                            '(no two of which can be more than 30 feet apart)',
        'hold-monster': 'One living creature (unlike hold person, any monster instead of a humanoid)',
        'hold-monster-mass': 'All creatures within 30 feet (no two of which can be more than 30 feet apart)'}
    for key in hold_targets:
        spell(key, [dict(
            operation='condition-delivery', applicationMode='adjudicate',
            saveType='will', saveMode='negates', dismissible=True,
            affectsCreatureTypes=['humanoid'] if 'person' in key else None,
            excludesCreatureTypes=['undead', 'construct'] if key == 'hold-monster' else None,
            escapeSave=dict(onOwnTurn='each-round', actionCost='full-round', doesNotProvoke=True),
            targetRange=hold_targets[key],
            targetNote='A winged creature who is paralyzed cannot flap its wings and falls; '
                       'a swimmer can\'t swim and may drown.',
            outcomes=dict(failed=dict(conditionId='paralyzed', durationRoundsPerCasterLevel=1)))],
            duration=False)
    # Color spray's Hit-Dice bands carry ordered condition stages over cumulative
    # windows; only living creatures are knocked unconscious, and sightless
    # creatures are unaffected. Canon: SPELLBOOK.txt.
    spell('color-spray', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', requiresAnySense=['sight'],
        hitDiceBands=[
            dict(maxHitDice=2, stages=[
                dict(conditionIds=['blinded', 'stunned'], durationRoundsDice='2d4',
                     livingConditionIds=['unconscious']),
                dict(conditionIds=['blinded', 'stunned'], durationRoundsDice='1d4'),
                dict(conditionIds=['stunned'], durationRounds=1)]),
            dict(minHitDice=3, maxHitDice=4, stages=[
                dict(conditionIds=['blinded', 'stunned'], durationRoundsDice='1d4'),
                dict(conditionIds=['stunned'], durationRounds=1)]),
            dict(minHitDice=5, stages=[
                dict(conditionIds=['stunned'], durationRounds=1)])])],
        duration=False)
    # The power words band on the target's current hit points, with no save and
    # no effect above the stated ceiling. Canon: SPELLBOOK.txt.
    spell('power-word-blind', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType=None, saveMode=None,
        hitPointBands=[
            dict(maximumHitPoints=50, outcomes=[dict(conditionId='blinded', permanent=True)]),
            dict(minimumHitPoints=51, maximumHitPoints=100,
                 outcomes=[dict(conditionId='blinded', durationMinutesDice='1d4+1')]),
            dict(minimumHitPoints=101, maximumHitPoints=200,
                 outcomes=[dict(conditionId='blinded', durationRoundsDice='1d4+1')])],
        unaffectedAtHitPoints=201)], duration=False)
    spell('power-word-stun', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType=None, saveMode=None,
        hitPointBands=[
            dict(maximumHitPoints=50, outcomes=[dict(conditionId='stunned', durationRoundsDice='4d4')]),
            dict(minimumHitPoints=51, maximumHitPoints=100,
                 outcomes=[dict(conditionId='stunned', durationRoundsDice='2d4')]),
            dict(minimumHitPoints=101, maximumHitPoints=150,
                 outcomes=[dict(conditionId='stunned', durationRoundsDice='1d4')])],
        unaffectedAtHitPoints=151)], duration=False)
    spell('power-word-kill', [dict(
        operation='death-effect', applicationMode='adjudicate',
        hitPointMaximum=100, unaffectedAtHitPoints=101,
        targetNote='The target dies instantly; the caller marks the actor dead through the '
                   'injury state.')], duration=False)
    # The four great auras: a blanket deflection and resistance bonus, SR 25
    # against spells of one alignment cast by creatures of that alignment, the
    # protection-family mental-control block, and a strike retaliation against
    # an attacker of that alignment. Canon: SPELLBOOK.txt.
    retaliation = {
        'holy-aura': ('evil', 'fortitude', dict(conditionId='blinded', permanent=True),
                      'as blindness/deafness, but against holy aura\'s save DC'),
        'unholy-aura': ('good', 'fortitude', dict(abilityDamage='str', dice='1d6'),
                        '1d6 temporary Strength damage (Fortitude negates)'),
        'shield-of-law': ('chaos', 'will', dict(appliesSpellId='slow'),
                          'as the slow spell, but against shield of law\'s save DC'),
        'cloak-of-chaos': ('law', 'will', dict(conditionId='confused', durationRounds=1),
                           'as with the confusion spell, but against the save DC of cloak of chaos'),
    }
    for key, (tag, save_type, effect, note) in retaliation.items():
        effect_rows = [modifier('ac', 4, 'deflection'), modifier('save', 4, 'resistance'),
                       dict(operation='qualified-spell-resistance', applicationMode='adjudicate',
                            amount=25, appliesToSpellsCastByTag=tag,
                            appliesToSpellsWithTag=tag),
                       dict(operation='blocks-mental-control', applicationMode='adjudicate',
                            blocksPossession=True, blocksMentalControl=True,
                            suppressesControlForDuration=True, controlBlockIgnoresAlignment=True),
                       dict(operation='strike-retaliation', applicationMode='adjudicate',
                            onSuccessfulMeleeAttackByTag=tag, saveType=save_type, saveMode='negates',
                            outcome=effect, saveNote=note)]
        spell(key, effect_rows)
    spell('shield-other', [modifier('ac', 1, 'deflection'), modifier('save', 1, 'resistance'),
                           dict(operation='damage-split', applicationMode='adjudicate',
                                splitFraction=0.5, splitTo='warder',
                                hitPointDamageOnly=True,
                                notSplit=['charm-effects', 'temporary-ability-damage',
                                          'level-draining', 'death-effects',
                                          'lowered-constitution-hit-points'],
                                endsWhenOutOfRange=True)])
    spell('heroes-feast', [modifier('attack', 1, 'morale'), modifier('save:will', 1, 'morale'),
                           dict(operation='temporary-hp', dice='1d8', casterLevelSteps=2,
                                casterLevelBonusMax=10),
                           dict(operation='immunity', effectTag='poison'),
                           dict(operation='immunity', effectTag='fear')],
          duration={'unit': 'hour', 'amount': 12},
          targetNote='The feast takes 1 hour to consume and the benefits then last 12 hours; '
                     'if the feast is interrupted the spell is ruined and all effects are negated.')

    # Area sanctification: turning modifiers, undead disruption, and creation
    # blocks, each doubling at a fixture of the caster's own faith. The undead
    # penalty rows carry no bonus type — the prose names none for consecrate.
    # Canon: SPELLBOOK.txt.
    spell('consecrate', [modifier('turning-check', 3, 'sacred', doublesWithAlignedFixture=True),
                         modifier('attack', -1, None, requires={'creatureType': 'undead'},
                                  doublesWithAlignedFixture=True),
                         modifier('weapon-damage', -1, None, requires={'creatureType': 'undead'},
                                  doublesWithAlignedFixture=True),
                         modifier('save', -1, None, requires={'creatureType': 'undead'},
                                  doublesWithAlignedFixture=True),
                         dict(operation='blocks-undead-creation', applicationMode='adjudicate',
                              blocksCreationInArea=True, blocksSummoningIntoArea=True),
                         dict(operation='curse-area', applicationMode='adjudicate',
                              cutsOffDeityConnection=True, grantsNoUndeadModifiers=True,
                              requiresFixtureOfAnotherDeity=True)],
          countersAndDispels=['desecrate'],
          targetNote='If the area holds a fixture of a deity other than the caster\'s patron, '
                     'the spell instead curses the area (the secondary function grants none of the '
                     'undead modifiers).')
    spell('desecrate', [modifier('turning-check', -3, 'profane', doublesWithAlignedFixture=True),
                        modifier('attack', 1, 'profane', requires={'creatureType': 'undead'},
                                 doublesWithAlignedFixture=True),
                        modifier('weapon-damage', 1, 'profane', requires={'creatureType': 'undead'},
                                 doublesWithAlignedFixture=True),
                        modifier('save', 1, 'profane', requires={'creatureType': 'undead'},
                                 doublesWithAlignedFixture=True),
                        dict(operation='undead-hit-point-bonus', applicationMode='adjudicate',
                             hitPointsPerHitDice=1, appliesTo=['created', 'summoned'],
                             doublesWithAlignedFixture=True),
                        dict(operation='animate-dead-capacity', applicationMode='adjudicate',
                             hitDicePerCasterLevel=4, baseHitDicePerCasterLevel=2,
                             appliesWhenCastingAnimateDeadInArea=True),
                        dict(operation='curse-area', applicationMode='adjudicate',
                             cutsOffDeityConnection=True, grantsNoUndeadModifiers=True,
                             requiresFixtureOfAnotherDeity=True)],
          countersAndDispels=['consecrate'],
          targetNote='If the area holds a fixture of a deity other than the caster\'s patron, '
                     'the spell instead curses the area (the secondary function grants none of the '
                     'undead modifiers).')
    # Site hallowing: a magic-circle ward, turning modifiers that spell
    # resistance cannot touch (druid castings excluded), and the one-year
    # fixable spell effect chosen from the prose's list. Canon: SPELLBOOK.txt.
    hallow_fixables = ['aid', 'bane', 'bless', 'cause-fear', 'darkness', 'daylight', 'death-ward',
                       'deeper-darkness', 'detect-evil', 'detect-magic', 'dimensional-anchor',
                       'discern-lies', 'dispel-magic', 'endure-elements', 'freedom-of-movement',
                       'invisibility-purge', 'protection-from-acid', 'protection-from-frost',
                       'protection-from-lightning', 'protection-from-fire', 'protection-from-thunder',
                       'remove-fear', 'resist-energy', 'silence', 'tongues', 'zone-of-truth']
    unhallow_fixables = ['aid', 'bane', 'bless', 'cause-fear', 'darkness', 'daylight', 'death-ward',
                         'deeper-darkness', 'detect-good', 'detect-magic', 'dimensional-anchor',
                         'discern-lies', 'dispel-magic', 'endure-elements', 'freedom-of-movement',
                         'invisibility-purge', 'protection-from-acid', 'protection-from-frost',
                         'protection-from-lightning', 'protection-from-fire',
                         'protection-from-thunder', 'remove-fear', 'resist-energy', 'silence',
                         'tongues', 'zone-of-truth']
    spell('hallow', [dict(operation='magic-circle-ward', applicationMode='adjudicate',
                          alignmentTag='evil'),
                     modifier('turning-check', 4, 'sacred', spellResistanceDoesNotApply=True,
                              notForDruidVersion=True),
                     modifier('command-undead-check', -4, None, spellResistanceDoesNotApply=True,
                              notForDruidVersion=True),
                     dict(operation='interment-protection', applicationMode='adjudicate',
                          blocksUndeadCreationFromInterredBodies=True),
                     dict(operation='fixed-site-effect', applicationMode='adjudicate',
                          durationYears=1, choiceFromSpellIds=hallow_fixables,
                          savingThrowsAndSpellResistanceMayApply=True,
                          onePerArea=True)],
          countersSpellId='unhallow', doesNotDispel=True)
    spell('unhallow', [dict(operation='magic-circle-ward', applicationMode='adjudicate',
                            alignmentTag='good'),
                       modifier('turning-check', -4, None, spellResistanceDoesNotApply=True,
                                notForDruidVersion=True),
                       modifier('rebuke-undead-check', 4, 'profane', spellResistanceDoesNotApply=True,
                                notForDruidVersion=True),
                       dict(operation='fixed-site-effect', applicationMode='adjudicate',
                            durationYears=1, choiceFromSpellIds=unhallow_fixables,
                            savingThrowsAndSpellResistanceMayApply=True,
                            onePerArea=True)],
          countersSpellId='hallow', doesNotDispel=True)
    # Implosion: one corporeal creature per round of concentration dies; the
    # kill is instantaneous and cannot be dispelled. Canon: SPELLBOOK.txt.
    spell('implosion', [dict(
        operation='death-effect', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', oneCreaturePerConcentratedRound=True,
        concentrationMaximumRounds=4, oncePerTargetPerCasting=True,
        noEffectOn=['gaseous-form', 'incorporeal'],
        targetNote='The target collapses in on itself and dies; the caller marks death through the '
                   'injury state. The kill is instantaneous and cannot be dispelled.')])
    # Prismatic spray: creatures of 8 HD or less are automatically blinded, and
    # every creature in the area is struck by a rolled beam. Canon: SPELLBOOK.txt.
    spell('prismatic-spray', [dict(
        operation='condition-delivery', applicationMode='adjudicate', saveType=None,
        appliesUpToHitDice=8,
        outcomes=dict(failed=dict(conditionId='blinded', durationRoundsDice='2d4'))),
        dict(operation='prismatic-beam-table', applicationMode='adjudicate', rollDie='1d8',
             entries=[
                 dict(color='red', energy='fire', damage=20, saveType='reflex', saveMode='half'),
                 dict(color='orange', energy='acid', damage=40, saveType='reflex', saveMode='half'),
                 dict(color='yellow', energy='electricity', damage=80, saveType='reflex',
                      saveMode='half'),
                 dict(color='green', effect='poison-kill', saveType='fortitude', saveMode='partial',
                      partialEffect=dict(abilityDamage='con', dice='1d6')),
                 dict(color='blue', effect='petrified', saveType='fortitude', saveMode='negates'),
                 dict(color='indigo', effect='insane', asSpellId='insanity', saveType='will',
                      saveMode='negates'),
                 dict(color='violet', effect='sent-to-another-plane', saveType='will',
                      saveMode='negates'),
                 dict(color='two-beams', rerollTwiceIgnoringResult=8)])])
    # Prismatic wall and sphere share the seven-color table; only creatures
    # under 8 HD that look at the wall are blinded (2d4 rounds at the wall,
    # 2d4x10 minutes around the sphere). Canon: SPELLBOOK.txt.
    prismatic_colors = [
        dict(order=1, color='red', stops=['nonmagical-ranged-weapons'], energy='fire', damage=20,
             saveType='reflex', saveMode='half', negatedBy=['cone-of-cold']),
        dict(order=2, color='orange', stops=['magical-ranged-weapons'], energy='acid', damage=40,
             saveType='reflex', saveMode='half', negatedBy=['gust-of-wind']),
        dict(order=3, color='yellow', stops=['poisons', 'gases', 'petrification'],
             energy='electricity', damage=80, saveType='reflex', saveMode='half',
             negatedBy=['disintegrate']),
        dict(order=4, color='green', stops=['breath-weapons'], effect='poison-kill',
             saveType='fortitude', saveMode='partial',
             partialEffect=dict(abilityDamage='con', dice='1d6'), negatedBy=['passwall']),
        dict(order=5, color='blue', stops=['divination', 'mental-attacks'], effect='petrified',
             saveType='fortitude', saveMode='negates', negatedBy=['magic-missile']),
        dict(order=6, color='indigo', stops=['all-spells'], effect='insane', asSpellId='insanity',
             saveType='will', saveMode='negates', negatedBy=['daylight']),
        dict(order=7, color='violet', destroysObjectsAndEffects=True,
             effect='sent-to-another-plane', saveType='will', saveMode='negates',
             negatedBy=['dispel-magic'])]
    spell('prismatic-wall', [dict(
        operation='condition-delivery', applicationMode='adjudicate', saveType=None,
        appliesBelowHitDice=8, requiresAnySense=['sight'], rangeFt=20,
        outcomes=dict(failed=dict(conditionId='blinded', durationRoundsDice='2d4'))),
        dict(operation='prismatic-color-table', applicationMode='adjudicate', entries=prismatic_colors,
             destroyedColorByColorInOrder=True,
             rodOfCancellationOrMagesDisjunctionDestroys=True, antimagicFieldFailsToPenetrate=True,
             dispelMagicCannotDispelWallOrBeyond=True, srCasterLevelCheckPerColorPresent=True,
             canBeMadePermanent=True)],
        targetNote='A wall cast to materialize in a creature\'s space is disrupted and the '
                   'spell is wasted.')
    spell('prismatic-sphere', [dict(
        operation='condition-delivery', applicationMode='adjudicate', saveType=None,
        appliesBelowHitDice=8, requiresAnySense=['sight'], rangeFt=20,
        outcomes=dict(failed=dict(conditionId='blinded', durationMinutesDice='2d4',
                                  durationMultiplier=10))),
        dict(operation='prismatic-color-table', applicationMode='adjudicate', entries=prismatic_colors,
             destroyedColorByColorInOrder=True,
             rodOfCancellationOrMagesDisjunctionDestroys=True, antimagicFieldFailsToPenetrate=True,
             dispelMagicCannotDispelWallOrBeyond=True, srCasterLevelCheckPerColorPresent=True,
             canBeMadePermanent=True),
        dict(operation='blocks-projection', applicationMode='adjudicate',
             blocksProjectionThroughBarrier=True, whenSubjectInside=True)],
        targetNote='The caster may pass into and out of the sphere without harm; typically only '
                   'the upper hemisphere exists.')

    # The four word spells: caster-level-relative Hit-Dice bands with
    # cumulative, concurrent effect sets (each band lists its full effect
    # list), no save against the effects, and a home-plane banishment rider
    # with its own Will save at a -4 penalty. Killed and the non-condition
    # riders (blasphemy's Strength decrease, dictum's slow) are caller-side
    # effect data the resolver never turns into instances. Canon: SPELLBOOK.txt.
    word_spells = {
        'blasphemy': dict(
            excludes=['evil'], requiresHearing=False,
            bands=[
                dict(hdAtCasterLevelOffset=-10, effects=[
                    dict(killed=True, livingCreaturesDie=True, undeadDestroyed=True),
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(abilityPenalty=dict(ability='str', dice='2d6',
                                             durationRoundsDice='2d4')),
                    dict(conditionId='dazed', durationRounds=1)]),
                dict(hdAtCasterLevelOffset=-5, effects=[
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(abilityPenalty=dict(ability='str', dice='2d6',
                                             durationRoundsDice='2d4')),
                    dict(conditionId='dazed', durationRounds=1)]),
                dict(hdAtCasterLevelOffset=-1, effects=[
                    dict(abilityPenalty=dict(ability='str', dice='2d6',
                                             durationRoundsDice='2d4')),
                    dict(conditionId='dazed', durationRounds=1)]),
                dict(hdAtCasterLevelOffset=0, effects=[
                    dict(conditionId='dazed', durationRounds=1)])]),
        'dictum': dict(
            excludes=['lawful'], requiresHearing=False,
            bands=[
                dict(hdAtCasterLevelOffset=-10, effects=[
                    dict(killed=True, livingCreaturesDie=True, undeadDestroyed=True),
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(appliesSpellId='slow', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-5, effects=[
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(appliesSpellId='slow', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-1, effects=[
                    dict(appliesSpellId='slow', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=0, effects=[
                    dict(conditionId='deafened', durationRoundsDice='1d4')])]),
        'holy-word': dict(
            excludes=['good'], requiresHearing=True,
            bands=[
                dict(hdAtCasterLevelOffset=-10, effects=[
                    dict(killed=True, livingCreaturesDie=True, undeadDestroyed=True),
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(conditionId='blinded', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-5, effects=[
                    dict(conditionId='paralyzed', durationMinutesDice='1d10'),
                    dict(conditionId='blinded', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-1, effects=[
                    dict(conditionId='blinded', durationRoundsDice='2d4'),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=0, effects=[
                    dict(conditionId='deafened', durationRoundsDice='1d4')])]),
        'word-of-chaos': dict(
            excludes=['chaotic'], requiresHearing=True,
            bands=[
                dict(hdAtCasterLevelOffset=-10, effects=[
                    dict(killed=True, livingCreaturesDie=True, undeadDestroyed=True),
                    dict(conditionId='confused', durationMinutesDice='1d10',
                         mindAffectingEnchantment=True),
                    dict(conditionId='stunned', durationRounds=1),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-5, effects=[
                    dict(conditionId='confused', durationMinutesDice='1d10',
                         mindAffectingEnchantment=True),
                    dict(conditionId='stunned', durationRounds=1),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=-1, effects=[
                    dict(conditionId='stunned', durationRounds=1),
                    dict(conditionId='deafened', durationRoundsDice='1d4')]),
                dict(hdAtCasterLevelOffset=0, effects=[
                    dict(conditionId='deafened', durationRoundsDice='1d4')])]),
    }
    for key, spec in word_spells.items():
        row = dict(
            operation='condition-delivery', applicationMode='adjudicate',
            saveType=None, saveMode=None,
            excludesAlignmentTags=[tag for tag in ('evil', 'lawful', 'good', 'chaotic')
                                   if tag in spec['excludes']],
            relativeHitDiceBands=spec['bands'])
        if spec['requiresHearing']:
            row['requiresAnySense'] = ['hearing']
        spell(key, [row, dict(
            operation='banish-extraplanar', applicationMode='adjudicate',
            whenCasterOnHomePlane=True, excludesAlignmentTags=spec['excludes'],
            saveType='will', saveMode='negates', saveModifier=-4,
            cannotReturnHours=24, regardlessOfHearing=True)])
    # Eyebite: per-round strikes on one living creature, banded by Hit Dice
    # with cumulative concurrent effects; the shaken window starts when the
    # panic ends and the subject re-panics on sight during it. Canon:
    # SPELLBOOK.txt.
    spell('eyebite', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates',
        excludesCreatureTypes=['undead', 'construct'],
        targetNote='One living creature per round; spend a move action each round after the first '
                   'to retarget.',
        hitDiceBands=[
            dict(minHitDice=10, effects=[
                dict(conditionId='sickened', durationMinutesPerCasterLevel=10,
                     cureExclusions=['remove-disease', 'heal'], curedBySpellIds=['remove-curse'])]),
            dict(minHitDice=5, maxHitDice=9, effects=[
                dict(conditionId='panicked', durationRoundsDice='1d4', fearEffect=True),
                dict(conditionId='shaken', durationMinutesPerCasterLevel=10,
                     startsAfterConditionId='panicked', rePanicsOnSightOfCaster=True,
                     fearEffect=True),
                dict(conditionId='sickened', durationMinutesPerCasterLevel=10,
                     cureExclusions=['remove-disease', 'heal'], curedBySpellIds=['remove-curse'])]),
            dict(maxHitDice=4, effects=[
                dict(conditionId='unconscious', durationMinutesPerCasterLevel=10,
                     awakeningBlockedShortOfDispelling=True, notASleepEffect=True,
                     elvesNotImmune=True),
                dict(conditionId='panicked', durationRoundsDice='1d4', fearEffect=True),
                dict(conditionId='shaken', durationMinutesPerCasterLevel=10,
                     startsAfterConditionId='panicked', rePanicsOnSightOfCaster=True,
                     fearEffect=True),
                dict(conditionId='sickened', durationMinutesPerCasterLevel=10,
                     cureExclusions=['remove-disease', 'heal'], curedBySpellIds=['remove-curse'])])])],
        duration=False)
    # Ray of exhaustion: ranged touch, fort partial; a fatigued target is
    # exhausted regardless of the save, an exhausted target is refused, and
    # the effect ends exactly with the spell's 1-minute-per-level duration.
    # Canon: SPELLBOOK.txt.
    spell('ray-of-exhaustion', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='partial', requiresRangedTouchAttack=True,
        refusesWhenActive=['exhausted'], ifAlreadyConditionId={'fatigued': 'exhausted'},
        targetNote='Unlike normal exhaustion or fatigue, the effect ends as soon as the spell\'s '
                   'duration expires.',
        outcomes=dict(saved=dict(conditionId='fatigued', durationRoundsPerCasterLevel=10),
                      failed=dict(conditionId='exhausted', durationRoundsPerCasterLevel=10)))],
        duration=False)
    # Scintillating pattern: a Hit-Dice pool of one HD per caster level
    # (maximum 20) allocated fewest-first, closest-first, with insufficient HD
    # wasted; each affected creature rides its Hit-Dice band's staged windows,
    # and nonliving creatures substitute stunned for the unconscious stage.
    # Canon: SPELLBOOK.txt.
    spell('scintillating-pattern', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType=None, saveMode=None, requiresAnySense=['sight'],
        hitDicePool=dict(perCasterLevel=1, maximum=20),
        poolAllocation='fewest-first-closest-first-wasted-remainder',
        hitDiceBands=[
            dict(maxHitDice=6, stages=[
                dict(conditionIds=['unconscious'], durationRoundsDice='1d4',
                     nonlivingSubstituteConditionId='stunned'),
                dict(conditionIds=['stunned'], durationRoundsDice='1d4'),
                dict(conditionIds=['confused'], durationRoundsDice='1d4')]),
            dict(minHitDice=7, maxHitDice=12, stages=[
                dict(conditionIds=['stunned'], durationRoundsDice='1d4'),
                dict(conditionIds=['confused'], durationRoundsDice='1d4')]),
            dict(minHitDice=13, stages=[
                dict(conditionIds=['confused'], durationRoundsDice='1d4')])])],
        duration=False)

    # The aligned smites: damage is caller-side (the half/quarter split for
    # neutrals rides the save note), the condition rider is typed with the
    # partial save negating it on success. Canon: SPELLBOOK.txt.
    smites = {'unholy-blight': ('evil', 'sickened', '1d4',
                                '1d8 points of damage per two caster levels (maximum 5d8; or '
                                '1d6 per caster level, maximum 10d6, to a good outsider); '
                                'creatures neither evil nor good take half damage, quarter on a '
                                'successful save, and are never sickened'),
              'holy-smite': ('good', 'blinded', None,
                             '1d8 points of damage per two caster levels (maximum 5d8; or '
                             '1d6 per caster level, maximum 10d6, to an evil outsider); '
                             'creatures neither good nor evil take half damage, quarter on a '
                             'successful save, and are never blinded'),
              'orders-wrath': ('lawful', 'dazed', None,
                               '1d8 points of damage per two caster levels (maximum 5d8; or '
                               '1d6 per caster level, maximum 10d6, to a chaotic outsider); '
                               'creatures neither chaotic nor lawful take half damage, quarter '
                               'on a successful save, and are never dazed')}
    for key, (tag, condition_id, dice, damage_note) in smites.items():
        outcome = dict(conditionId=condition_id, durationRounds=1,
                       cureExclusions=['remove-disease', 'heal'], curedBySpellIds=['remove-curse'])
        if dice:
            del outcome['durationRounds']
            outcome['durationRoundsDice'] = dice
        spell(key, [dict(
            operation='condition-delivery', applicationMode='adjudicate',
            saveType='will', saveMode='partial', excludesAlignmentTags=[tag],
            targetNote=damage_note, outcomes=dict(failed=outcome))])
    # Ghoul touch: paralysis for the rolled spell duration, with the carrion
    # stench left to the caller (it sickens bystanders, not the subject).
    # Canon: SPELLBOOK.txt.
    spell('ghoul-touch', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', requiresMeleeTouchAttack=True,
        affectsCreatureTypes=['humanoid'],
        targetNote='The paralyzed subject exudes a carrion stench: living creatures other than the '
                   'caster in a 10-foot-radius spread are sickened (Fortitude negates); '
                   'neutralize poison removes the sickened effect and poison-immune creatures are '
                   'unaffected.',
        outcomes=dict(failed=dict(conditionId='paralyzed', durationRoundsDice='1d6',
                                  durationRoundsFlatAdd=2)))], duration=False)
    # Otto's irresistible dance carries no save in the corpus; the numeric
    # penalties are typed and the compulsion stays adjudication data.
    # Canon: SPELLBOOK.txt.
    spell('ottos-irresistible-dance', [dict(
        operation='compelled-dance', applicationMode='adjudicate',
        saveType=None, saveMode=None, durationRoundsDice='1d4', durationRoundsFlatAdd=1,
        acPenalty=-4, reflexSavePenalty=-10, negatesHeldShieldAcBonus=True,
        provokesAttacksOfOpportunityEachRound=True,
        targetNote='The subject can do nothing but caper and prance in place for the spell\'s '
                   'duration.')], duration=False)
    spell('status', [dict(
        operation='status-monitor', applicationMode='adjudicate',
        monitoredConditionIds=['disabled', 'staggered', 'unconscious', 'dying', 'nauseated',
                               'panicked', 'stunned', 'confused'],
        monitoredStates=['poisoned', 'diseased'],
        unharmedWoundedSummarized=True, distanceUnaffected=True, samePlaneOnly=True,
        endsWhenSubjectDiesOrLeavesPlane=True)])
    spell('geas-lesser', [dict(
        operation='geas-command', applicationMode='adjudicate',
        saveType='will', saveMode='negates', hitDiceMaximum=7,
        requiresUnderstandingTheCaster=True,
        cannotCompelSuicideOrCertainDeath=True,
        openEndedTaskMaximumDaysPerCasterLevel=1,
        disobediencePenalty=dict(abilityPenaltyPerDayBlocked=-2, maximumPenalty=-8,
                                 minimumAbilityScore=1, removedAfterResuming24Hours=True),
        notDispelledBy=['dispel-magic'],
        endedBy=['break-enchantment', 'limited-wish', 'remove-curse', 'miracle', 'wish'],
        targetNote='A clever recipient can subvert some instructions.')],
        duration={'unit': 'day', 'perCasterLevel': 1})

    # The alignment dispels: each spell gates on its own opposed alignment
    # (the transcription error that repeated the dispel-evil wording in the
    # three sibling texts was corrected in the canon on 2026-12-04).
    # Canon: SPELLBOOK.txt.
    dispel_opposed = {'dispel-chaos': 'chaotic', 'dispel-evil': 'evil',
                      'dispel-good': 'good', 'dispel-law': 'lawful'}
    ARTICLE = {'chaotic': 'a', 'evil': 'an', 'good': 'a', 'lawful': 'a'}
    for key, tag in dispel_opposed.items():
        spell(key, duration={'unit': 'round', 'perCasterLevel': 1}, effects=[modifier('ac', 4, 'deflection',
                             requires={'sourceAlignmentTag': tag}),
                    dict(operation='banish-extraplanar', applicationMode='adjudicate',
                         excludesAlignmentTags=[tag], saveType='will', saveMode='negates',
                         spellResistanceApplies=True, requiresSuccessfulMeleeTouchAttack=True,
                         dischargesSpellWhenUsed=True,
                         targetNote=f'Drive a touched {tag} creature from another plane back to '
                                    'its home plane.'),
                    dict(operation='dispel-by-alignment', applicationMode='adjudicate',
                         dischargesSpellWhenUsed=True,
                         dispelsOneEnchantmentCastByTag=tag, dispelsOneSpellWithTag=tag,
                         savingThrowsAndSpellResistanceDoNotApply=True,
                         spellsImmuneToDispelMagicAlsoImmune=True,
                         targetNote=f'A touch automatically dispels one enchantment spell cast by '
                                    f'{ARTICLE[tag]} {tag} creature or one {tag} spell.')])
    # Foresight: the sixth sense never leaves the caster surprised or
    # flat-footed, and the +2 insight bonuses to AC and Reflex saves are lost
    # whenever a Dexterity bonus to AC would be lost. Cast on another creature
    # the subject receives warnings only — never the insight bonuses.
    # Canon: SPELLBOOK.txt.
    spell('foresight', [dict(operation='never-flat-footed', applicationMode='adjudicate',
                             neverSurprised=True, neverFlatFooted=True),
                        modifier('ac', 2, 'insight', lostWhenDexterityBonusToAcLost=True,
                                 appliesWhenSubjectIsCaster=True),
                        modifier('save:ref', 2, 'insight', lostWhenDexterityBonusToAcLost=True,
                                 appliesWhenSubjectIsCaster=True)],
          targetNote='When another creature is the subject, the caster must communicate each '
                     'warning before it is useful; the subject gains no insight bonuses.')
    # Moment of prescience: a one-shot insight bonus equal to the caster level
    # (maximum +25) on one roll the caller names — attack, opposed check,
    # saving throw, or AC against one attack even flat-footed — chosen before
    # the roll, with no action to activate; using it ends the spell.
    # Canon: SPELLBOOK.txt.
    spell('moment-of-prescience', [one_shot('any-single-roll-or-ac',
                                            {'kind': 'caster-level-steps', 'base': 1,
                                             'start': 1, 'every': 1, 'max': 25},
                                            'insight',
                                            scopeChoices=['attack-roll', 'opposed-ability-check',
                                                          'opposed-skill-check', 'save',
                                                          'ac-vs-one-attack'],
                                            endsSpellWhenUsed=True, evenIfFlatFooted=True,
                                            noActionToActivate=True,
                                            chosenBeforeTheRoll=True,
                                            onlyOneActiveAtATime=True)])
    # The summon lists: each spell's level list verbatim from the corpus
    # (names, template references, alignment tags, aquatic-only flags), with
    # the shared prose rules and the nature's-ally pixie footnotes on the
    # rows. Canon: SPELLBOOK.txt; creature blocks resolve through
    # companions.creaturesById as they are transcribed.
    summon_lists_data = summon_lists.catalog()
    for key, data in summon_lists_data.items():
        row = dict(operation='summon-list', applicationMode='adjudicate',
                   levels=data['levels'], footnotes=data['footnotes'],
                   sourceHeading=data['source']['heading'], **data['rules'])
        if 'allCreaturesNeutralUnlessOtherwiseNoted' in data:
            row['allCreaturesNeutralUnlessOtherwiseNoted'] = True
        spell(key, [row])
    # Animal growth: a one-step size change with the prose's exact ability
    # adjustments (the +4 Constitution delivers its two extra hit points per
    # Hit Die through the normal Constitution math), natural-armor
    # enhancement, DR 10/magic, and the resistance bonus. Canon: SPELLBOOK.txt.
    spell('animal-growth', [dict(
        operation='size-change', applicationMode='recipient-sheet', steps=1,
        requiresCreatureType='animal', sizeAbilityAdjustments={'str': 8, 'dex': -2, 'con': 4},
        conHitPointsPerHitDice=2, bodyWeightMultiplier='8', resizesWornAndCarriedGear=True,
        speedChanges=False, exclusiveGroup='magical-size-change', multipleSizeEffectsStack=False,
        targetNote='Animals of Gargantuan size or smaller; with insufficient room the creature '
                   'reaches the largest possible size and may attempt a Strength check to burst '
                   'free, else it is constrained without harm. The spell gives no command or '
                   'influence over the enlarged animals.'),
        modifier('natural-armor', 2, 'enhancement'),
        dict(operation='damage-reduction', amount=10, bypassAnyOf=[['magic']]),
        modifier('save', 4, 'resistance')])

    spell('mage-armor', [dict(modifier('ac', 4, 'armor'), appliesAgainstIncorporeal=True)])
    # Retain the published ID for saved effect references.
    spell_effects['mage-armor'][0]['id'] = 'mage-armor:armor-bonus'
    spell('shield', [dict(modifier('ac', 4, 'shield'), appliesAgainstIncorporeal=True),
                                    {'operation': 'spell-defense', 'negatesSpellId': 'magic-missile'}])
    spell('shield-of-faith', [modifier('ac', {'kind': 'caster-level-steps',
          'base': 2, 'start': 0, 'every': 6, 'max': 5}, 'deflection')])
    spell('false-life', [{'operation': 'temporary-hp', 'dice': '1d10',
          'casterLevelBonusMax': 10, 'endsWhenPoolDepleted': True}])
    for alignment in ('chaos', 'evil', 'good', 'law'):
        spell('protection-from-' + alignment,
              [modifier(stat, 2, bonus, requires={'sourceAlignmentTag': alignment})
               for stat, bonus in (('ac', 'deflection'), ('save', 'resistance'))] +
              [dict(operation='blocks-mental-control', applicationMode='adjudicate',
                    blocksPossession=True, blocksMentalControl=True,
                    suppressesControlForDuration=True, controlBlockIgnoresAlignment=True,
                    summonedContactBlocked=True, summonedContactIgnoresAlignment=False,
                    contactBlockEndsOnAttackByWarded=True, contactBlockOvercomeBySpellResistance=True)])
    spell('death-ward', [{'operation': 'immunity', 'effectTag': tag}
          for tag in ('death-spell', 'magical-death', 'energy-drain', 'negative-energy')])
    spell('resistance', [modifier('save', 1, 'resistance')])
    for key, amount in [('bless', 1), ('bane', -1), ('aid', 1)]:
        bonus = 'morale' if amount > 0 else None
        effects = [modifier('attack', amount, bonus), modifier('save', amount, bonus, requires={'saveAgainst': 'fear'})]
        if key == 'aid':
            effects.append({'operation': 'temporary-hp', 'dice': '1d8', 'casterLevelBonusMax': 10})
        spell(key, effects, **({'countersAndDispels': ['bane' if key == 'bless' else 'bless']} if key != 'aid' else {}))
    spell('virtue', [{'operation': 'temporary-hp', 'amount': 1}])
    spell('heroism', [modifier(stat, 2, 'morale') for stat in ('attack', 'save', 'skill')])
    spell('heroism-greater',
          [modifier(stat, 4, 'morale') for stat in ('attack', 'save', 'skill')] +
          [{'operation': 'immunity', 'effectTag': 'fear'},
           {'operation': 'temporary-hp', 'casterLevelBonusMax': 20}])
    for key, ability in [('bulls-strength', 'str'), ('cats-grace', 'dex'), ('bears-endurance', 'con'),
                         ('eagles-splendor', 'cha'), ('foxs-cunning', 'int'), ('owls-wisdom', 'wis')]:
        for variant in (key, key + '-mass'):
            qualifiers = {'recalculateDerivedStats': True}
            if ability in ('int', 'wis', 'cha'):
                qualifiers.update(grantsBonusSpellSlots=False, affectsSpellSaveDc=True)
            if ability == 'int':
                qualifiers['grantsSkillPoints'] = False
            if ability == 'con':
                qualifiers['hpPolicy'] = 'adjust-current-and-max-by-hd-not-temporary-hp'
            spell(variant, [dict(modifier('ability:' + ability, 4, 'enhancement'), **qualifiers)])
    spell('barkskin', [modifier('natural-armor', {'kind': 'caster-level-steps', 'base': 2,
           'start': 3, 'every': 3, 'max': 5}, 'enhancement')])
    spell('divine-favor', [modifier(stat, {'kind': 'caster-level-steps', 'base': 0,
          'start': 0, 'every': 3, 'min': 1, 'max': 3}, 'luck') for stat in ('attack', 'weapon-damage')])

    for key, kind, normal, reduced, maneuverability in (
            ('fly', 'flight', 60, 40, 'good'),
            ('overland-flight', 'flight', 40, 30, 'average'),
            ('air-walk', 'air-walk', None, None, None)):
        spell(key, [dict(operation='aerial-movement-mode', modeId=key, kind=kind,
              **({'normalSpeedFt': normal, 'reducedSpeedFt': reduced,
                  'maneuverability': maneuverability, 'reductionFor': ['medium-heavy-armor', 'medium-heavy-load'],
                  'ascentSpeedMultiplier': 0.5, 'descentSpeedMultiplier': 2,
                  'canCharge': True, 'canRun': False, 'maximumLoadPlusArmor': True}
                 if kind == 'flight' else
                 {'speedFrom': 'land', 'ascentSpeedMultiplier': 0.5, 'descentSpeedMultiplier': 0.5,
                  'maxSlopeDegrees': 45, 'mountTraining': {'weeks': 1, 'dc': 25},
                  'windMinimumMph': 21, 'windFeetPerFiveMph': 5}),
              slowDescent={'feetPerRound': 60, 'durationDice': '1d6', 'on': ['expiration', 'dispel'],
                           'antimagic': False, 'fallDamageDice': '1d6', 'fallDamagePerFeet': 10})])

    # Movement and environmental effects (canon: SPELLBOOK.txt). Spider
    # climb grants a climb speed of 20 (no Climb checks on vertical or
    # horizontal surfaces, even upside down, hands free required); the sheet
    # folds it into the speed block like a natural climb speed, earning the
    # same +8 racial Climb bonus. Levitate moves its willing subject up or
    # down 20 feet per round (a move action per change) with no horizontal
    # movement; the instability penalty grows one per additional attack to a
    # maximum of 5 until a full round spent stabilizing resets it.
    spell('spider-climb', [dict(
        operation='climb-movement', climbSpeedFt=20, noClimbChecksOnTraversedSurfaces=True,
        upsideDownOk=True, handsFreeRequired=True, retainsDexBonusToAcWhileClimbing=True,
        noOpponentAttackBonusWhileClimbing=True, cannotRunWhileClimbing=True)])
    spell('levitate', [dict(
        operation='levitation', feetPerRound=20, moveActionPerChange=True, verticalOnly=True,
        horizontalPushAtHalfBaseLandSpeed=True, willingTargetOnly=True,
        objectWeightPerCasterLevel=100, attackPenaltyFirstAttack=1,
        attackPenaltyPerAdditionalAttack=1, attackPenaltyMax=5,
        fullRoundStabilizingResets=True)])
    # True seeing and see invisibility join the senses fold like darkvision
    # and low-light vision: the sheet's senses record carries the range and
    # the facts a caller needs to resolve concealment questions.
    spell('true-seeing', [dict(
        operation='senses', trueSeeingFt=120, seesThroughNormalAndMagicalDarkness=True,
        noticesMagicallyHiddenSecretDoors=True, seesExactLocationsUnderBlurOrDisplacement=True,
        seesInvisibleCreaturesOrObjects=True, seesThroughIllusions=True,
        seesTrueFormOfPolymorphedOrTransmuted=True, seesIntoEtherealPlane=True,
        seesIntoExtradimensionalSpaces=False)])
    spell('see-invisibility', [dict(
        operation='senses', seeInvisible=True, etherealAsTranslucent=True)])
    # Environmental adaptations mirror the item-side adaptation vocabulary
    # (the pearl of the sirines): water breathing joins the senses fold, and
    # endure elements records its comfort band with the equipment protection
    # and the dropped Fortitude saves.
    # The row's "2 hours/level; see text" duration is divided among the
    # touched creatures, so the cast instance carries the per-caster-level
    # hours and the caller records the division.
    spell('water-breathing', [dict(
        operation='adaptation', waterBreathing=True, durationSharedAmongTouched=True)],
        duration={'unit': 'hour', 'perCasterLevel': 2})
    spell('endure-elements', [dict(
        operation='adaptation', coldComfortDegreesF=-50, hotComfortDegreesF=140,
        equipmentProtectedToo=True, noFortitudeSavesForEnvironment=True)])

    # Caller-adjudicated spell records: their numbers are outcome facts the
    # DM resolves, not recipient sheet numbers, so applicationMode is
    # 'adjudicate' and typed_effects never treats them as modifiers.
    # Nondetection wards against divination and scrying; a diviner needs a
    # caster level check against 11 + the ward's caster level, or 15 + own
    # caster level when the ward is cast on oneself or a possessed item.
    spell('nondetection', [dict(
        operation='divination-defense', applicationMode='adjudicate',
        casterLevelCheckDcFormula='11 + ward caster level',
        selfOrPossessedItemDcFormula='15 + own caster level',
        blocksDetectionBy=['clairaudience/clairvoyance', 'locate-object', 'detect-spells',
                           'crystal-balls'])])
    # Dimensional anchor bars extradimensional travel: a ranged touch ray, no
    # save, SR applies, and gate/teleportation circle use fails for the
    # duration.
    spell('dimensional-anchor', [dict(
        operation='blocks-extradimensional-travel', applicationMode='adjudicate',
        appliedBy='ranged-touch', savingThrow='none', spellResistance=True,
        barredForms=['astral-projection', 'blink', 'dimension-door', 'ethereal-jaunt',
                     'etherealness', 'gate', 'maze', 'plane-shift', 'shadow-walk', 'teleport',
                     'similar-spell-like-or-psionic-abilities'],
        preventsUseOf=['gate', 'teleportation-circle'],
        doesNotPreventSummonedCreaturesDisappearingAtSpellEnd=True)])
    # Dimensional lock bars the same travel forms in an area for one
    # day/level, with the three carve-outs spelled out: creatures already in
    # ethereal or astral form when cast, extradimensional perception or
    # attack forms, and summoned creatures disappearing at the end of a
    # summoning spell. Canon: SPELLBOOK.txt.
    spell('dimensional-lock', [dict(
        operation='blocks-extradimensional-travel', applicationMode='adjudicate',
        area=True, savingThrow='none', spellResistance=True,
        barredForms=['astral-projection', 'blink', 'dimension-door', 'ethereal-jaunt',
                     'etherealness', 'gate', 'maze', 'plane-shift', 'shadow-walk', 'teleport',
                     'similar-spell-like-or-psionic-abilities'],
        doesNotBlockCreaturesAlreadyEtherealOrAstral=True,
        doesNotBlockExtradimensionalPerceptionOrAttackForms=True,
        doesNotPreventSummonedCreaturesDisappearingAtSpellEnd=True)],
        duration={'unit': 'day', 'perCasterLevel': 1})
    # Dismissal and banishment: the two spells whose job is ending an enemy
    # summoning. Dismissal uses its own save formula — DC = the spell's save
    # DC − the creature's Hit Dice + the caster's level — and carries the
    # 20% wrong-plane chance. Banishment budgets 2 Hit Dice of creatures per
    # caster level and gains +1 on the caster level check and +2 on the save
    # DC per presented object the target hates, fears, or opposes, with rare
    # items doubling both bonuses. Canon: SPELLBOOK.txt.
    spell('dismissal', [dict(
        operation='extraplanar-return', applicationMode='adjudicate',
        savingThrow='will-special',
        specialSaveDcFormula='spellSaveDc - targetHitDice + casterLevel',
        spellResistance=True, affectsExtraplanarCreaturesOnly=True,
        instantReturn=True, wrongPlaneChance=0.2)])
    spell('banishment', [dict(
        operation='extraplanar-return', applicationMode='adjudicate',
        savingThrow='will-negates', spellResistance=True,
        hitDiceBudgetPerCasterLevel=2, removesFromCastersHomePlane=True,
        objectBonusCasterLevelCheck=1, objectBonusSaveDc=2,
        rareItemDoublesObjectBonuses=True, arcaneFocusOptional=True)])
    # Antimagic field: suppression, not dispelling. The summoned-creature
    # rules ride on the row verbatim — any summoned creature (and
    # incorporeal undead) winks out on entry, reappears in the same spot
    # when the field ends, and winked-out time counts against the
    # maintaining conjuration's duration; a field cast on a summoned
    # creature's space needs a caster level check against its spell
    # resistance. Constructs, elementals, outsiders, and corporeal undead
    # function unless themselves summoned. Canon: SPELLBOOK.txt.
    spell('antimagic-field', [dict(
        operation='antimagic-area', applicationMode='adjudicate',
        radiusFt=10, suppressesRatherThanDispels=True,
        winkedOutTimeCountsAgainstSuppressedDuration=True,
        extraordinaryAbilitiesUnaffected=True,
        normalCreaturesAndMissilesEnterFreely=True,
        summonedCreaturesWinkOut=True, incorporealUndeadWinkOut=True,
        winkOutReappearsInSameSpotWhenFieldEnds=True,
        winkedOutTimeCountsAgainstConjurationDuration=True,
        winkOutSummonedWithSpellResistanceRequiresCasterLevelCheck=True,
        constructsElementalsOutsidersCorporealUndeadFunctionUnlessSummoned=True,
        instantaneousConjurationResultsUnaffected=True,
        magicItemsNonfunctionalButStillPhysical=True,
        continuousItemEffectsSuppressedNotCanceled=True,
        unaffectedSpells=['wall-of-force', 'prismatic-wall', 'prismatic-sphere'],
        artifactsAndDeitiesUnaffected=True,
        largerThanAreaPartiallyAffected=True,
        overlappingFieldsDoNotCancel=True,
        notDispelledBy=['dispel-magic'])])
    # The mount spell: a light horse or a pony arrives already tacked (bit,
    # bridle, riding saddle) and serves as a mount for 2 hours/level — the
    # one summon a player is expected to sit on. The horse resolves against
    # companions.creaturesById (mount-flagged, carrying capacity typed), so
    # project_mount works on it unchanged.
    spell('mount', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoiceIds=['horse-light', 'pony'], servesAsMount=True,
        arrivesWithTack=['bit-and-bridle', 'riding-saddle'],
        servesOnlyTheSummoner=True)])
    # The remaining creature-summons the Summoning school supports. The swarm
    # spells resolve their swarms against companions.verminById; the locust
    # and centipede counts ride the prose's per-level schedules, and the bat
    # and rat swarms summon swarm offers await transcription (recorded, fail
    # closed: the bake errors if the blocks appear without being promoted
    # into the choice list). Canon: SPELLBOOK.txt.
    spell('summon-swarm', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoices=[dict(registry='verminById', creatureId='spider-swarm')],
        awaitingTranscription=['Swarm of bats', 'Swarm of rats'],
        attacksAllOtherCreaturesInItsArea=True,
        mayShareAreaOfOtherCreatures=True,
        attacksOrPursuesNearestIfAreaEmpty=True,
        casterHasNoControlOfTargetOrDirection=True)])
    spell('insect-plague', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoices=[dict(registry='verminById', creatureId='locust-swarm')],
        swarmCount=dict(perThreeCasterLevels=1, maximum=6),
        mustFillOneContiguousArea=True,
        mayShareAreaOfOtherCreatures=True,
        stationaryAfterSummoned=True,
        willNotPursueCreaturesThatFlee=True)])
    spell('creeping-doom', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoices=[dict(registry='verminById', creatureId='centipede-swarm')],
        swarmCount=dict(perTwoCasterLevels=1, maximum=10),
        placementNeedNotBeAdjacent=True,
        mayShareAreaOfOtherCreatures=True,
        stationaryUnlessCommanded=dict(
            commandAction='standard', commandRangeFt=100,
            note='A standard action commands any number of the swarms toward prey within '
                 '100 feet; a swarm left more than 100 feet away stays stationary, attacking '
                 'the creatures in its area, until the caster moves within 100 feet of it '
                 'again (and can then command it).'))])
    # Elemental swarm: three waves two caster-decided elements apart — 2d4
    # Large at completion, 1d4 Huge ten minutes later, one greater ten
    # minutes after that — at maximum hit points per Hit Die. The druid
    # chooses the plane; the cleric's portal opens to the plane matching his
    # domain. The elementals obey explicitly, never attack the summoner even
    # if someone else gains control, need no concentration to maintain, and
    # are dismissible singly or in groups; the spell takes the summoned
    # element's type. Canon: SPELLBOOK.txt.
    spell('elemental-swarm', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoices=[dict(registry='summonCreaturesById',
                              creatureId=f'{plane}-elemental-{size}')
                         for plane in ('air', 'earth', 'fire', 'water')
                         for size in ('large', 'huge', 'greater')],
        waves=[dict(countDice='2d4', size='large', arrival='when the spell completes'),
               dict(countDice='1d4', size='huge', minutesAfterPreviousWave=10),
               dict(count=1, size='greater', minutesAfterPreviousWave=10)],
        planeChoice=dict(druid=['air', 'earth', 'fire', 'water'],
                         cleric='the plane matching the cleric\'s domain'),
        maximumHitPointsPerHitDice=True,
        elementalsObeyExplicitly=True,
        neverAttackTheSummonerEvenIfSomeoneElseGainsControl=True,
        noConcentrationNeededToMaintainControl=True,
        dismissibleSinglyOrInGroupsAtAnyTime=True,
        spellTakesTheSummonedElementsType=True)])
    # Summon instrument: one handheld musical instrument of the caster's
    # choice — in the hands or at the feet — typical for its type, playing
    # only for the summoner, and never too large to hold in two hands.
    # Canon: SPELLBOOK.txt.
    spell('summon-instrument', [dict(
        operation='summon-object', applicationMode='adjudicate',
        object='one handheld musical instrument of the caster\'s choice',
        appearsInHandsOrAtFeet=True,
        typicalForItsType=True,
        onlyTheSummonerCanPlayIt=True,
        mustBeHoldableInTwoHands=True,
        oneInstrumentPerCasting=True)])
    # Storm of vengeance: a 360-foot storm cloud whose concentrated rounds
    # deliver the staged effects — round 1 deafens on a failed Fortitude
    # save, round 2 acid, round 3 six caster-directed lightning bolts (no
    # two on one target), round 4 hail, rounds 5-10 the visibility, speed,
    # ranged-attack, and spell-disruption rules. Canon: SPELLBOOK.txt.
    spell('storm-of-vengeance', [dict(
        operation='storm-of-vengeance', applicationMode='adjudicate',
        radiusFt=360, concentratedRoundsMaximum=10,
        rounds=[
            dict(rounds=[1], save=dict(type='fortitude', negates=True),
                 onFailedSaveConditionId='deafened',
                 onFailedSaveDuration='1d4x10 minutes'),
            dict(rounds=[2], damageType='acid', dice='1d6', save=None),
            dict(rounds=[3], damageType='electricity', dice='10d6',
                 save=dict(type='reflex', mode='half'), bolts=6,
                 boltTargeting='the caster decides where the bolts strike; no two '
                               'bolts may be directed at the same target'),
            dict(rounds=[4], damageType='bludgeoning', dice='5d6', save=None),
            dict(rounds=[5, 6, 7, 8, 9, 10], areaRules=dict(
                sightObscuredBeyondFt=5, includesDarkvision=True,
                concealmentAt5Ft='20% miss chance',
                concealmentBeyond5Ft='total concealment (50% miss chance)',
                speedReducedBy='three-quarters',
                rangedAttacksImpossible=True,
                spellDisruptionDc='the storm\'s save DC + the level of the spell '
                                  'the caster is trying to cast'))])],
        duration=False)
    # The Conjuration (Calling) family: extraplanar beings arrive for real
    # (a called creature dies when killed), on bargains the prose prices
    # itself. Gate works two modes; the binding trio traps for service; the
    # ally trio buys the deity's own vassals. None of them summon from a
    # registry list — the called being is named, sent, or bargained for — so
    # they are their own operations, not summon-creature rows.
    # Canon: SPELLBOOK.txt.
    spell('gate', [dict(
        operation='gate', applicationMode='adjudicate',
        modes=[
            dict(mode='planar-travel', isCreationEffect=True,
                 openingDiameterFt=dict(minimum=5, maximum=20, casterChooses=True),
                 twoDimensionalWindowWithFrontAndBack=True,
                 travelInEitherDirection=True,
                 opensPreciselyWhereDesired=True,
                 likePlaneShiftExceptTheOpeningPoint=True,
                 cannotOpenToTheSamePlane=True,
                 planarRulersCanPreventOpeningInTheirPresenceOrDemesne=True,
                 heldOpenOnlyWhileConcentrating=True),
            dict(mode='calling', isCallingEffect=True, xpCost=1000,
                 pullsNamedBeingOrKindThroughWillingOrUnwilling=True,
                 deitiesAndUniqueBeingsNotCompelled=True,
                 severalCreaturesControlledWhileHdTotalAtMostCasterLevel=True,
                 singleCreatureControlledWhileHdAtMostTwiceCasterLevel=True,
                 deitiesAndUniqueBeingsNeverControlled=True,
                 uncontrolledBeingActsAsItPleasesAndMayReturnHomeAnytime=True,
                 immediateTasksWithinOneRoundPerCasterLevelCostNothing=True,
                 longerServicesRequireAFairTrade=dict(
                     seeLesserPlanarAllyForAppropriateRewards=True,
                     failureToFulfillThePromiseSubjectsYouToTheCreatureOrItsLiege=True))],
        spellTakesTheCalledCreaturesAlignmentType=True)], duration=False)
    spell('planar-binding-lesser', [dict(
        operation='planar-binding', applicationMode='adjudicate',
        hitDiceMaximum=6, **_planar_binding_rules())], duration=False)
    spell('planar-binding', [dict(
        operation='planar-binding', applicationMode='adjudicate',
        hitDiceMaximum=12, **_planar_binding_rules())], duration=False)
    spell('planar-binding-greater', [dict(
        operation='planar-binding', applicationMode='adjudicate',
        hitDiceMaximum=18, **_planar_binding_rules())], duration=False)
    spell('planar-ally-lesser', [dict(
        operation='planar-ally', applicationMode='adjudicate',
        hitDiceMaximum=6, calledCreatures=dict(singleCreatureOnly=True),
        xpCost=100, **_planar_ally_rules())], duration=False)
    spell('planar-ally', [dict(
        operation='planar-ally', applicationMode='adjudicate',
        hitDiceMaximum=12, calledCreatures=dict(
            singleCreatureOnly=False,
            upToTwoCreaturesOfTheSameKindWhileHdTotalAtMostHitDiceMaximum=True),
        xpCost=250, **_planar_ally_rules())], duration=False)
    spell('planar-ally-greater', [dict(
        operation='planar-ally', applicationMode='adjudicate',
        hitDiceMaximum=18, calledCreatures=dict(
            singleCreatureOnly=False,
            upToThreeCreaturesOfTheSameKindWhileHdTotalAtMostHitDiceMaximum=True),
        xpCost=500, **_planar_ally_rules())], duration=False)
    # The Creation neighbors: the quasi-real mount, the plant summons of the
    # freshly transcribed mound, and the mindless force servant. Phantom
    # steed keeps its derived duration (1 hour/level); shambler rides the
    # summon-creature operation against animalsById with the spell's own
    # 11-HD override recorded; unseen servant is its own force-object
    # operation. Canon: SPELLBOOK.txt.
    spell('phantom-steed', [dict(
        operation='phantom-steed', applicationMode='adjudicate',
        creature='one Large, quasi-real, horselike creature',
        rideableOnlyByCreatorOrTheNamedRider=True,
        doesNotFight=True,
        animalsShunItAndRefuseToAttackIt=True,
        armorClass=18, armorClassComponents='–1 size, +4 natural armor, +5 Dex',
        hitPoints=dict(base=7, perCasterLevel=1, disappearsAtZero=True),
        speedFtPerCasterLevel=20, maximumSpeedFt=240,
        carriesRidersWeightPlus=dict(perCasterLevelPounds=10),
        powersByCasterLevel=[
            dict(atCasterLevel=8, power='rides over sandy, muddy, or swampy ground '
                                       'without difficulty or decrease in speed'),
            dict(atCasterLevel=10, power='water walk at will (as the spell, no action '
                                         'required to activate)'),
            dict(atCasterLevel=12, power='air walk at will (as the spell, no action '
                                         'required to activate) for up to 1 round at a '
                                         'time, after which it falls to the ground'),
            dict(atCasterLevel=14, power='flies at its speed (average maneuverability)')],
        powersIncludeLowerCasterLevelsAbilities=True)])
    spell('shambler', [dict(
        operation='summon-creature', applicationMode='adjudicate',
        creatureChoices=[dict(registry='animalsById', creatureId='shambling-mound')],
        countDice='1d4+2',
        hitDiceOverride=dict(hitDice=11,
                             hitPointsFormula='11d8+33',
                             derivation='the spell summons 11-HD mounds; the block advances '
                                        '9-12 HD (Large) with Constitution +3 per HD'),
        placement=dict(noTwoMoreThanFtApart=30),
        willinglyAidInCombatMissionOrAsBodyguards=True,
        dismissible=True,
        durations=dict(combatMissionOrBodyguardDays=7,
                       guardDutyOnlyMonths=7,
                       guardDutyRestriction='can only be ordered to guard a specific site or '
                                            'location, and cannot move outside the spell\'s '
                                            'range measured from the point where each first appeared'),
        fireResistanceOnlyIfTerrainIsRainyMarshyOrDamp=True)], duration=False)
    spell('unseen-servant', [dict(
        operation='unseen-servant', applicationMode='adjudicate',
        creature='an invisible, mindless, shapeless force',
        oneActivityAtATimeRepeatingWhileYouRemainInRange=True,
        opensOnlyNormalDoorsDrawersLids=True,
        effectiveStrength=2,
        canLiftPounds=20, canDragPounds=100,
        canTriggerTrapsButOnlyTwentyPoundsOfForce=True,
        noTaskRequiringSkillCheckDcAbove=10,
        noTaskRequiringChecksOnSkillsUnusableUntrained=True,
        speedFt=15,
        cannotAttackInAnyWayNeverAllowedAnAttackRoll=True,
        dissipatesIfItTakesDamage=dict(pointsFromAreaAttacks=6, getsNoSaves=True),
        ceasesToExistIfSentBeyondRangeMeasuredFromCurrentPosition=True)])
    # The Creation school's remainder. The fog family shares a bank of fog
    # 20 feet in radius and 20 feet high; solid fog thickens it into a
    # movement barrier, acid fog adds its round-by-round acid, cloudkill
    # stages its poison by Hit Dice, and incendiary cloud burns. The area
    # hazards (sleet storm, web, Evard's black tentacles) attack movement
    # and grapple; the acid pair are the first damage-delivery rows (ranged
    # touch); the object creations are the Conjuration create-object family;
    # the wall trio builds obstacles with hit points, hardness, and break
    # DCs; the refuges and guards are their own operations.
    # Canon: SPELLBOOK.txt.
    spell('fog-cloud', [dict(
        operation='fog-area', applicationMode='adjudicate',
        radiusFt=20, heightFt=20,
        obscuresAllSightIncludingDarkvisionBeyondFt=5,
        concealmentAt5Ft='20% miss chance',
        concealmentBeyond5Ft='total concealment (50% miss chance, and the attacker '
                             'can\'t use sight to locate the target)',
        windDispersal=dict(moderateWind='11+ mph', moderateDispersesInRounds=4,
                           strongWind='21+ mph', strongDispersesInRounds=1),
        doesNotFunctionUnderwater=True)])
    spell('solid-fog', [dict(
        operation='fog-area', applicationMode='adjudicate',
        radiusFt=20, heightFt=20,
        obscuresAllSightIncludingDarkvisionBeyondFt=5,
        concealmentAt5Ft='20% miss chance',
        concealmentBeyond5Ft='total concealment (50% miss chance, and the attacker '
                             'can\'t use sight to locate the target)',
        movement=dict(speedFt=5, regardlessOfNormalSpeed=True,
                      noFiveFootStep=True),
        meleeAttackAndDamagePenalty=-2,
        preventsRangedWeaponAttacksExcept='magic rays and the like',
        falling=dict(slowed=True, each10FtOfVaporReducesFallingDamageBy='1d6'),
        windDispersal=dict(severeWind='31+ mph', severeDispersesInRounds=1),
        permanency=dict(permanentDispersedByWindReformsInMinutes=10),
        doesNotFunctionUnderwater=True)])
    spell('acid-fog', [dict(
        operation='fog-area', applicationMode='adjudicate',
        radiusFt=20, heightFt=20,
        obscuresAllSightIncludingDarkvisionBeyondFt=5,
        concealmentAt5Ft='20% miss chance',
        concealmentBeyond5Ft='total concealment (50% miss chance, and the attacker '
                             'can\'t use sight to locate the target)',
        movement=dict(speedFt=5, regardlessOfNormalSpeed=True,
                      noFiveFootStep=True),
        meleeAttackAndDamagePenalty=-2,
        preventsRangedWeaponAttacksExcept='magic rays and the like',
        damagePerRound=dict(dice='2d6', energy='acid',
                            onYourTurnEachRound=True,
                            toEachCreatureAndObjectWithin=True),
        windDispersal=dict(severeWind='31+ mph', severeDispersesInRounds=1),
        doesNotFunctionUnderwater=True)])
    spell('cloudkill', [dict(
        operation='cloudkill', applicationMode='adjudicate',
        radiusFt=20, heightFt=20,
        hitDiceBands=[
            dict(maxHitDice=3,
                 outcome='automatically killed (no save)'),
            dict(minHitDice=4, maxHitDice=6,
                 outcome='slain unless it succeeds on a Fortitude save; a successful '
                         'save deals 1d4 points of Constitution damage on your turn '
                         'each round while in the cloud'),
            dict(minHitDice=6,
                 outcome='1d4 points of Constitution damage on your turn each round '
                         'while in the cloud (a successful Fortitude save halves this '
                         'damage)')],
        holdingBreathDoesntHelp=True,
        creaturesImmuneToPoisonAreUnaffected=True,
        movesAwayFromYouFtPerRound=10,
        rollsAlongTheGroundSurface=True,
        sinksToTheLowestLevelPouringDownDenAndSinkholeOpenings=True,
        cannotPenetrateLiquids=True,
        cannotBeCastUnderwater=True)])
    spell('incendiary-cloud', [dict(
        operation='incendiary-cloud', applicationMode='adjudicate',
        radiusFt=20, heightFt=20,
        obscuresAllSightAsAFogCloudDoes=True,
        damagePerRound=dict(dice='4d6', energy='fire',
                            onYourTurnEachRound=True,
                            reflexHalfEachRound=True),
        movesAwayFromYouFtPerRound=10,
        concentratingMovesTheCloudFtPerRound=60,
        beyondMaximumRangeDissipatesHarmlesslyReducingTheSpread=True,
        windDispersesAsFogCloud=True,
        cannotBeCastUnderwater=True)])
    spell('sleet-storm', [dict(
        operation='sleet-storm', applicationMode='adjudicate',
        cylinderRadiusFt=40, cylinderHeightFt=20,
        blocksAllSightEvenDarkvision=True,
        icyGround=dict(walkAtHalfSpeedWithBalanceDc=10,
                       failure='can\'t move that round',
                       failureBy5OrMore='falls'),
        extinguishesTorchesAndSmallFires=True)])
    spell('web', [dict(
        operation='web-area', applicationMode='adjudicate',
        radiusFt=20,
        anchoredToTwoSolidDiametricallyOpposedPointsOrCollapses=True,
        attackingACreatureInAWebDoesntEntangleYou=True,
        initialSave=dict(type='reflex',
                         success='entangled but not prevented from moving',
                         failure=dict(entangled=True, cantMoveFromItsSpace=True,
                                      breakLoose=dict(takesRounds=1,
                                                      strengthDc=20,
                                                      escapeArtistDc=25))),
        movementThrough=dict(newCheckEachRound=True,
                             moves5FtPer5PointsByWhichTheCheckExceeds=10),
        cover=dict(atLeast5FtBetweenYouAndAnOpponent='cover',
                   atLeast20FtBetweenYou='total cover'),
        flammable=dict(burnAwaySquareFeetPerRound=5,
                       fireDamageToCreaturesWithin='2d4',
                       magicFlamingSlashesThemAway='as easily as a hand brushes '
                                                   'away cobwebs'),
        permanency=dict(damagedPermanentRegrowsInMinutes=10))])
    spell('evards-black-tentacles', [dict(
        operation='black-tentacles', applicationMode='adjudicate',
        radiusSpreadFt=20, tentacleLengthFt=10,
        tentacles=dict(grappleCheckModifier='caster level + 8',
                       treatAs=dict(size='Large', baseAttackBonus='caster level',
                                    strength=19),
                       opposedByEveryCreatureInTheArea=True,
                       damageOnceGrappled='1d6+4 bludgeoning each round on your '
                                          'turn until the spell ends or the '
                                          'opponent escapes',
                       immuneToAllTypesOfDamage=True),
        enteringTheAreaIsImmediatelyAttacked=True,
        nonGrappledCreaturesMoveAtHalfSpeed=True)])
    spell('acid-splash', [dict(
        operation='damage-delivery', applicationMode='adjudicate',
        attack='ranged touch', damage=dict(energy='acid', dice='1d3'),
        noSplashDamage=True)])
    spell('melfs-acid-arrow', [dict(
        operation='damage-delivery', applicationMode='adjudicate',
        attack='ranged touch', initialDamage=dict(energy='acid', dice='2d4'),
        additionalDamage=dict(energy='acid', dice='2d4',
                              rounds='1 round plus one round per three caster levels '
                                     '(maximum 18th)',
                              unlessSomehowNeutralized=True),
        noSplashDamage=True)], duration=False)
    spell('create-water', [dict(
        operation='create-object', applicationMode='adjudicate',
        object='wholesome, drinkable water, just like clean rain water',
        gallonsPerCasterLevel=2,
        placement=dict(asSmallAsWillContainTheLiquid=True,
                       orAnAreaThreeTimesAsLarge='possibly a downpour or filling '
                                                 'many small receptacles'),
        conjurationNote='conjuration spells can\'t create substances or objects '
                        'within a creature',
        waterWeights=dict(poundsPerGallon=8, gallonsPerCubicFoot=8,
                          poundsPerCubicFoot=60))])
    spell('create-food-and-water', [dict(
        operation='create-object', applicationMode='adjudicate',
        object='simple, nourishing, rather bland food of the caster\'s choice; '
               'water just like clean rain water',
        sustainsPerCasterLevel=dict(humans=3, orOneHorse=True, forHours=24),
        foodDecaysInedibleWithinHours=24,
        purifyFoodAndWaterKeepsItFreshAnotherHours=24,
        waterDoesntGoBad=True)], duration=False)
    spell('minor-creation', [dict(
        operation='create-object', applicationMode='adjudicate',
        object='a nonmagical, unattended object of nonliving, vegetable matter',
        volumeCubicFeetPerCasterLevel=1,
        complexItemRequiresAnAppropriateSkillCheck=True,
        usingACreatedObjectAsAMaterialComponentFailsTheSpell=True)])
    spell('major-creation', [dict(
        operation='create-object', applicationMode='adjudicate',
        object='as minor creation, plus mineral matter: stone, crystal, metal, '
               'or the like',
        volumeCubicFeetPerCasterLevel=1,
        complexItemRequiresAnAppropriateSkillCheck=True,
        usingACreatedObjectAsAMaterialComponentFailsTheSpell=True,
        durationByMaterial=[
            dict(matter='vegetable matter', unit='hour', perCasterLevel=2),
            dict(matter='stone, crystal, base metals', unit='hour', perCasterLevel=1),
            dict(matter='precious metals', unit='minute', perCasterLevel=20),
            dict(matter='gems', unit='minute', perCasterLevel=10),
            dict(matter='rare metals (adamantine, alchemical silver, mithral)',
                 unit='round', perCasterLevel=1)],
        cannotCreateAColdIronItem=True)], duration=False)
    spell('wall-of-iron', [dict(
        operation='wall', applicationMode='adjudicate',
        material='iron', thicknessInchesPerFourCasterLevels=1,
        fiveFootSquaresPerCasterLevel=1,
        doubleAreaByHalvingThickness=True,
        flatPlaneOnlyButEdgesShapedToFit=True,
        cannotConjureIntoTheSameSpaceAsACreatureOrObject=True,
        perFiveFootSquare=dict(hitPointsPerInchOfThickness=30, hardness=10,
                               breachedWhenHitPointsDropToZero=True),
        breakThroughStrengthDc='25 + 2 per inch of thickness',
        topple=dict(canRestUnattachedOnAFlatSurface=True,
                    unpushedTipEitherDirection50Percent=True,
                    pushOverStrengthDc=40,
                    roomToFleeReflexSaves=True,
                    failedSaveDamage='10d6',
                    maximumCrushedSize='Large or smaller',
                    cannotCrushHugeOrLarger=True),
        subjectToRustPerforationAndOtherNaturalPhenomena=True)])
    spell('wall-of-stone', [dict(
        operation='wall', applicationMode='adjudicate',
        material='stone', thicknessInchesPerFourCasterLevels=1,
        fiveFootSquaresPerCasterLevel=1,
        doubleAreaByHalvingThickness=True,
        almostAnyShapeNeedNotBeVerticalOrFounded=True,
        mustMergeWithAndBeSolidlySupportedByExistingStone=True,
        bridge=dict(spanBeyondFt=20, mustBeArchedAndButtressed=True,
                    requirementReducesAreaByHalf=True),
        crudelyShapedCrenellationsReduceAreaLikewise=True,
        cannotConjureIntoTheSameSpaceAsACreatureOrObject=True,
        perFiveFootSquare=dict(hitPointsPerInchOfThickness=15, hardness=8,
                               breachedWhenHitPointsDropToZero=True),
        breakThroughStrengthDc='20 + 2 per inch of thickness',
        disintegrateDestroysIt=True,
        trappingOpponents=dict(possibleButDifficult=True,
                               creaturesAvoidWithSuccessfulReflexSaves=True))])
    spell('wall-of-thorns', [dict(
        operation='wall', applicationMode='adjudicate',
        material='tangled brush bearing needle-sharp thorns',
        damagePerRoundOfMovement='25 minus the creature\'s AC (Dexterity and '
                                 'dodge bonuses do not count)',
        noDamageAtAc25OrHigherWithoutDexOrDodge=True,
        thinAs5Ft=dict(blocks10By10By5FtPerCasterLevel=2,
                       noEffectOnDamage=True,
                       breakingThroughTakesThatMuchLessTime=True),
        forcingThrough=dict(action='full-round Strength check',
                            moves5FtPer5PointsByWhichTheCheckExceeds=20,
                            maximumDistance='the creature\'s normal land speed'),
        creaturesWithinWhenCast=dict(damageAsIfTheyHadMovedIn=True,
                                     caughtInside=True,
                                     escape='push their way free or wait until '
                                            'the spell ends'),
        overgrownAreaPassersGoThroughAtNormalSpeedWithoutDamage=True,
        edgedWeaponBreach=dict(footOfDepthPer10MinutesOfWork=1),
        fire=dict(normalFireCannotHarm=True,
                  magicalFireBurnsItAwayInMinutes=10),
        notActuallyALivingPlantUnaffectedByPlantSpells=True)])
    spell('leomunds-secure-shelter', [dict(
        operation='secure-shelter', applicationMode='adjudicate',
        structure='a sturdy 20-ft.-square cottage or lodge of material common '
                  'in the area where the spell is cast',
        furnishings='eight bunks, a trestle table, eight stools, and a writing desk',
        asStrongAsANormalStoneBuildingRegardlessOfItsMaterial=True,
        resistsFlamesAndFireAsIfStone=True,
        imperviousToNormalMissilesNotSiegeEnginesOrGiants=True,
        doorAndShuttersArcaneLocked=True,
        chimneySecuredByIronGrateAndNarrowFlue=True,
        doorShuttersAndChimneyProtectedByAnAlarmSpell=True,
        unseenServantConjuredForTheDuration=True,
        noHeatingOrCoolingSourceBeyondNaturalInsulation=True)])
    spell('mordenkainens-faithful-hound', [dict(
        operation='faithful-hound', applicationMode='adjudicate',
        invisibleToEveryoneButYou=True,
        guardsWhereConjuredAndDoesNotMove=True,
        barking=dict(whenSmallOrLargerCreatureApproachesWithinFt=30,
                     conjuredOccupantsMayMoveAboutButLeavingAndReturningActivates=True),
        seesInvisibleAndEthereal=True,
        reactsToShadowIllusionsButNotFigments=True,
        bite=dict(whenAnIntruderIsWithinFt=5, stopsBarking=True,
                  attackBonus=10, damage='2d6+3 piercing', oncePerRound=True,
                  firstBiteOnTheIntrudersTurn=True,
                  equivalentToAMagicWeaponForDamageReduction=True),
        invisibleBonusesApply=True,
        cannotBeAttackedButCanBeDispelled=True,
        durations=dict(quietHoursPerCasterLevel=1,
                       onceBarkingBeginsRoundsPerCasterLevel=1,
                       endsIfYouAreMoreThanFtAway=100))], duration=False)
    spell('mordenkainens-magnificent-mansion', [dict(
        operation='magnificent-mansion', applicationMode='adjudicate',
        entry='a faint shimmering in the air, 4 feet wide and 8 feet high',
        onlyThoseYouDesignateMayEnter=True,
        portalShutAndInvisibleBehindYouOnEntering=True,
        reopenableFromYourSideAtWill=True,
        floorPlan='any you desire, to the limit of three 10-ft. cubes per '
                  'caster level',
        foodstuffs='a nine-course banquet for a dozen people per caster level',
        servants=dict(asManyAsTwoPerCasterLevel=True,
                      functionAsUnseenServantSpells=True,
                      visible=True, canGoAnywhereInTheMansion=True),
        sealedBothWays='outside conditions do not affect the mansion, nor do '
                       'conditions inside it pass to the plane beyond')])
    spell('phase-door', [dict(
        operation='phase-door', applicationMode='adjudicate',
        passageThrough='wood, plaster, or stone (not other materials)',
        opening=dict(widthFt=5, heightFt=8,
                     depthFt=10, depthFtMorePerThreeCasterLevels=5),
        invisibleAndInaccessibleToAllButYou=True,
        oneMediumOrSmallerCreatureThroughCostsTwoUses=True,
        allowsNoLightSoundOrSpellEffectsThrough=True,
        phaseSpidersCanFollow=True,
        gemOfTrueSeeingRevealsPresenceButNotUse=True,
        dispelled=dict(occupantEjectedHarmlesslyAsPasswall=True),
        triggerConditions=dict(basedOnNameIdentityOrAlignment='but otherwise must '
                               'be based on observable actions or qualities',
                               intangiblesDontQualify=['level', 'class', 'Hit Dice',
                                                       'hit points']),
        permanency=True,
        usagesPerTwoCasterLevels=1)], duration=False)
    spell('sepia-snake-sigil', [dict(
        operation='sepia-snake-sigil', applicationMode='adjudicate',
        sigil=dict(inTheTextOfOneWrittenWork='book, scroll, or map',
                   textMustBeAtLeastWordsLong=25,
                   undetectableByNormalObservation=True,
                   detectMagicRevealsOnlyThatTheEntireTextIsMagical=True),
        triggers=dict(when='anyone deliberately reads the text (simply seeing it '
                         'is not sufficient)',
                      requiresLineOfEffect=True),
        save=dict(type='reflex', negates=True,
                  onSaved='the sepia snake dissipates in a flash of brown light '
                          'with a puff of dun-colored smoke and a loud noise'),
        onFailed=dict(engulfedIn='a shimmering amber field of force',
                      immobilizedUntilReleased=dict(atYourCommand=True,
                                                    orAfter='1d4 days + one day '
                                                            'per caster level'),
                      suspendedAnimation=dict(noAgingBreathingHungerSleepOrSpellRegain=True,
                                              unawareOfSurroundings=True,
                                              noProtectionAgainstPhysicalInjury=True,
                                              aDyingSubjectDoesNotLoseHitPointsOrBecomeStableUntilTheSpellEnds=True)),
        removal=dict(dispelMagicRemovesTheSigil=True,
                     eraseDestroysTheEntirePage=True),
        stackableWithSecretPage=True)])
    # Fire seeds: the two-version conjuration — acorn grenades (a pool of
    # 1d6 per caster level, maximum 20d6, divided among up to four thrown
    # splash weapons) and holly berry bombs (up to eight command-detonated
    # 5-foot bursts). The seeds last 10 minutes per level or until used.
    # Canon: SPELLBOOK.txt.
    spell('fire-seeds', [dict(
        operation='fire-seeds', applicationMode='adjudicate',
        acornGrenades=dict(maximumAcorns=4, rangeFt=100,
                           attack='ranged touch',
                           damagePool=dict(dicePerCasterLevel='1d6', energy='fire',
                                           maximumDice='20d6',
                                           dividedAmongTheAcornsAsYouWish=True),
                           explodesOnStrikingAnyHardSurface=True,
                           splashDamagePerDie=1,
                           ignitesCombustiblesWithinFt=10,
                           creaturesInAreaReflexHalf=True,
                           creatureStruckDirectlyGetsNoSave=True),
        hollyBerryBombs=dict(maximumBerries=8,
                             placedByHandTooLightToThrowBeyondFt=5,
                             detonate=dict(ifYouAreWithinFt=200,
                                           byASpokenWordOfCommand=True,
                                           burst=dict(radiusFt=5,
                                                      damage='1d8 fire +1 per caster level'),
                                           ignitesCombustiblesWithinFt=5,
                                           reflexHalf=True)))], duration=False)
    # The Conjuration (Healing) family: the removal spells ride the healing
    # operation with explicit removal lists (the heal precedent), the
    # restoration tiers share one machinery, and the raise-dead trio shares
    # its ordeal machinery. Canon: SPELLBOOK.txt.
    spell('delay-poison', [dict(
        operation='delay-poison', applicationMode='adjudicate',
        temporarilyImmuneToPoison=True,
        poisonsInSystemOrExposedDuringTheDuration='do not affect the subject until '
                                                  'the spell\'s duration has expired',
        doesNotCureDamagePoisonHasAlreadyDone=True)])
    spell('neutralize-poison', [dict(
        operation='neutralize-poison', applicationMode='adjudicate',
        detoxifiesVenomInOrOnTheCreatureOrObjectTouched=dict(maxCubicFeetPerCasterLevel=1),
        noAdditionalEffectsFromThePoison=True,
        temporaryEffectsEnded=True,
        doesNotReverseInstantaneousEffects='hit point damage, temporary ability damage, '
                                           'or effects that don\'t go away on their own',
        immunityDuringTheDuration=dict(
            noSavesNeededAgainstPoisonAppliedDuringTheSpell=True,
            unlikeDelayPoison='effects aren\'t postponed until after the duration'),
        alternativeUse='neutralize the poison in a poisonous creature or object for '
                       'the duration of the spell, at the caster\'s option')])
    spell('remove-blindness-deafness', [dict(
        operation='healing', applicationMode='adjudicate',
        curesOneOf=['blinded', 'deafened'],
        whetherNormalOrMagicalInNature=True,
        doesNotRestoreEarsOrEyesThatHaveBeenLost=True,
        repairsDamagedEarsOrEyes=True,
        countersAndDispels=['blindness', 'deafness'])])
    spell('remove-disease', [dict(
        operation='healing', applicationMode='adjudicate',
        curesAllDiseasesTheSubjectIsSufferingFrom=True,
        killsParasitesIncludingGreenSlime=True,
        specialDiseases='certain special diseases may not be countered by this spell '
                        'or may be countered only by a caster of a certain level or higher',
        instantaneousDurationDoesNotPreventReinfection=True)])
    spell('remove-paralysis', [dict(
        operation='healing', applicationMode='adjudicate',
        freesFromTemporaryParalysisOrRelatedMagic=['a ghoul\'s touch', 'a slow spell'],
        targetCountBands=[
            dict(creatures=1, outcome='the paralysis is negated'),
            dict(creatures=2, outcome='each receives another save with a +4 resistance '
                                      'bonus against the effect that afflicts it'),
            dict(creatures='3 or 4', outcome='each receives another save with a +2 '
                                             'resistance bonus')],
        noTwoTargetsMoreThanFtApart=30,
        doesNotRestoreAbilityScoresReducedByPenaltiesDamageOrDrain=True)])
    spell('heal-mount', [dict(
        operation='healing', applicationMode='adjudicate',
        pointsPerCasterLevel=10, maxPoints=150,
        endsConditions=['ability-damaged', 'blinded', 'confused', 'dazed', 'dazzled',
                        'deafened', 'diseased', 'exhausted', 'fatigued', 'feebleminded',
                        'insanity', 'nauseated', 'sickened', 'stunned', 'poisoned'],
        doesNotRemoveNegativeLevels=True,
        doesNotRestorePermanentLevelOrAbilityDrains=True,
        energy='positive',
        onUndeadActsLike='harm',
        affectsOnlyThePaladinsSpecialMount=True)])
    spell('restoration-lesser', [dict(
        operation='restoration', applicationMode='adjudicate',
        tier='lesser',
        dispelsMagicalEffectsReducingOneAbilityScore=True,
        orCuresTemporaryAbilityDamage=dict(dice='1d4', toOneAbilityScore=True),
        eliminatesFatigue=True,
        improvesExhaustedToFatigued=True,
        doesNotRestorePermanentAbilityDrain=True)])
    spell('restoration', [dict(
        operation='restoration', applicationMode='adjudicate',
        tier='restoration',
        dispelsNegativeLevels=True,
        restoresLevelsLostToEnergyDrain=dict(maximumLevelsPerCasting=1,
                                             eligibleIfNoMoreThanElapsedSinceFailedSave='one day per caster level',
                                             xpSetToTheMinimumForTheRestoredLevel=True),
        hasNoXpCost=True,
        curesAllTemporaryAbilityDamage=True,
        restoresAllPointsPermanentlyDrainedFromOneAbilityScore=dict(yourChoiceIfMoreThanOneIsDrained=True),
        eliminatesFatigueOrExhaustion=True,
        doesNotRestoreLevelsOrConstitutionPointsLostDueToDeath=True,
        material='diamond dust worth 100 gp sprinkled over the target')])
    spell('restoration-greater', [dict(
        operation='restoration', applicationMode='adjudicate',
        tier='greater',
        dispelsAllNegativeLevels=dict(
            levelsRestoredIfNoMoreThanElapsedSinceEachFailedSave='one week per caster level',
            xpSetToTheMinimumForTheLevelReached=True),
        dispelsAllMagicalEffectsPenalizingAbilities=True,
        curesAllTemporaryAbilityDamage=True,
        restoresAllPointsPermanentlyDrainedFromAllAbilityScores=True,
        eliminatesFatigueAndExhaustion=True,
        removesAllInsanityConfusionAndSimilarMentalEffects=True,
        doesNotRestoreLevelsOrConstitutionPointsLostDueToDeath=True,
        xpCost=500)])
    spell('regenerate', [dict(
        operation='regenerate', applicationMode='adjudicate',
        severedMembers='fingers, toes, hands, feet, arms, legs, tails, or even heads '
                       'of multiheaded creatures, plus broken bones and ruined organs',
        regrowth=dict(roundsIfSeveredMembersPresentAndTouching=1,
                      roundsOtherwise='2d10'),
        cures=dict(dice='4d8', pointsPerCasterLevel=1, maximumPerCasterLevel=35),
        ridsSubjectOfExhaustionAndOrFatigue=True,
        eliminatesAllNonlethalDamage=True,
        noEffectOnNonlivingCreaturesIncludingUndead=True)])
    spell('raise-dead', [dict(
        operation='raise-dead', applicationMode='adjudicate',
        tier='raise-dead', **_raise_dead_machinery())], duration=False)
    spell('resurrection', [dict(
        operation='raise-dead', applicationMode='adjudicate',
        tier='resurrection',
        deadNoLongerThan='10 years per caster level',
        remains=dict(conditionIsNotAFactor=True,
                     anySmallPortionOfTheBodyStillExists=True,
                     thePortionMustHaveBeenPartOfTheBodyAtDeath=True,
                     disintegrateRemainsCount=True),
        restores=dict(fullHitPointsVigorAndHealth=True, noLossOfPreparedSpells=True),
        loses=dict(levels=1, orConstitutionIf1stLevel=2,
                   ifThisWouldBringConTo0OrLowerItCantBeResurrected=True,
                   cannotBeRepairedByAnyMeans=True),
        canResurrect=['killed by a death effect',
                      'turned into an undead creature and then destroyed'],
        cannotResurrect=['died of old age', 'constructs', 'elementals', 'outsiders',
                         'undead creatures'],
        material='a sprinkle of holy water and diamonds worth a total of at least '
                 '10,000 gp')], duration=False)
    spell('true-resurrection', [dict(
        operation='raise-dead', applicationMode='adjudicate',
        tier='true-resurrection',
        deadNoLongerThan='10 years per caster level',
        remains=dict(notNeeded=True,
                     bodiesDestroyedCanBeBroughtBack='provided that you unambiguously '
                     'identify the deceased in some fashion (reciting the deceased\'s '
                     'time and place of birth or death is the most common method)'),
        restores=dict(fullHitPointsVigorAndHealth=True,
                      noLossOfLevelOrConstitutionPointsOrPreparedSpells=True),
        canResurrect=['killed by a death effect',
                      'turned into an undead creature and then destroyed',
                      'elementals', 'outsiders'],
        cannotResurrect=['died of old age', 'constructs', 'undead creatures'],
        material='a sprinkle of holy water and diamonds worth a total of at least '
                 '25,000 gp')], duration=False)
    # The Conjuration (Teleportation) family closes the school. The shared
    # d% table and party rules live in the helpers the teleport row already
    # uses; the tiers override them. Canon: SPELLBOOK.txt.
    spell('teleport-greater', [dict(
        operation='teleport-travel', applicationMode='adjudicate',
        noRangeLimit=True, noOffTargetArrival=True, interplanarTravel=False,
        unseenDestination='must have at least a reliable description of the place',
        insufficientOrMisleadingInformation='you disappear and simply reappear in '
                                            'your original location',
        attendedObjectsGetSavesAndSpellResistance=True,
        familiarityTable=_teleport_familiarity_table(),
        **_teleport_party_rules())], duration=False)
    spell('teleport-object', [dict(
        operation='teleport-travel', applicationMode='adjudicate',
        teleportsAnObjectNotYou=dict(creaturesAndMagicalForcesCannotBeTeleported=True),
        distanceMilesPerCasterLevel=100, interplanarTravel=False,
        attendedObjectsGetSavesAndSpellResistance=True,
        familiarityTable=_teleport_familiarity_table(),
        falseDestinationRoll='1d20+80', mishapDamageDice='1d10',
        mishapReroll='1d20+80',
        etherealOption=dict(sendToFaintlyMagicalPoint=True,
                            originStaysFaintlyMagicalUntilRetrieved=True,
                            targetedDispelMagicBringsTheItemBack=True))], duration=False)
    spell('dimension-door', [dict(
        operation='teleport-travel', applicationMode='adjudicate',
        anySpotWithinRange=True, alwaysArrivesExactlyWhereDesired=True,
        arrivalByVisualizationOrStatedDirection=True,
        noOtherActionsUntilYourNextTurn=True,
        **_teleport_party_rules(),
        occupiedArrivalLadder=[
            dict(step='a solid body occupies the arrival spot',
                 damage='1d6 to each traveling creature',
                 shunt='a random open space on a suitable surface within 100 feet'),
            dict(step='no free space within 100 feet',
                 damage='an additional 2d6',
                 shunt='a free space within 1,000 feet'),
            dict(step='no free space within 1,000 feet',
                 damage='an additional 4d6',
                 shunt='the spell simply fails')])])
    spell('teleportation-circle', [dict(
        operation='teleportation-circle', applicationMode='adjudicate',
        radiusFt=5, teleportsAs='greater teleport',
        anyCreatureStandingOnItIsTeleported=True,
        destinationFixedOnceDesignated=True,
        fails=dict(intoASolidObject=True,
                   toAnUnfamiliarPlaceWithNoClearDescription=True,
                   toAnotherPlane=True),
        nearlyImpossibleToNoticeMarkItToPreventAccidentalActivation=True,
        permanency=dict(disabledPermanentInactiveForMinutes=10,
                        thenTriggersAgainAsNormal=True),
        trap=dict(rogueOnlySearchAndDisableDevice=True,
                  dc='25 + spell level (34 for teleportation circle)'),
        material='amber dust to cover the area of the circle (cost 1,000 gp)')])
    spell('plane-shift', [dict(
        operation='plane-shift', applicationMode='adjudicate',
        upToEightWillingCreaturesJoiningHands=True,
        arrivalPrecision='nigh impossible; from the Material Plane you appear 5d% '
                         'miles (5 to 500 miles) from your intended destination',
        instantaneousThenEnds='the creatures need to find other means if they are '
                              'to travel back',
        focus='a small, forked metal rod whose size and metal type dictate the '
              'destination plane',
        saveType='will', saveMode='negates', spellResistance=True)])
    spell('refuge', [dict(
        operation='refuge', applicationMode='adjudicate',
        item='a specially prepared object (construction requires gems worth 1,500 gp)',
        givenWillinglyWithACommandWord=True,
        discharge=dict(action='speak the command word while rending or breaking the '
                             'item (a standard action)',
                       effect='the possessor and all worn and carried objects (maximum '
                              'heavy load) are instantly transported across any '
                              'distance within the same plane to your abode',
                       noOtherCreaturesAffected='aside from a familiar touching the '
                                                'subject'),
        alteredCasting=dict(youAreTransportedToWithinFtOfThePossessor=10,
                            generalIdeaOfThePossessorsLocationAndSituation=True,
                            onceAlteredYouHaveNoChoiceWhetherToBeTransported=True))])
    spell('transport-via-plants', [dict(
        operation='transport-via-plants', applicationMode='adjudicate',
        entryPlant=dict(normalMediumOrLargerPlant=True, mustBeAlive=True),
        destinationPlant=dict(sameKind=True, mustBeAlive=True,
                              needNotBeFamiliar=True,
                              ifUncertainDesignateDirectionAndDistance='the spell moves '
                              'you as close as possible to the desired location',
                              notLiving='the spell fails and you are ejected from the '
                                        'entry plant'),
        passesAnyDistanceInASingleRound=True,
        **_teleport_party_rules(),
        cannotTravelThroughPlantCreatures=True,
        destructionOfAnOccupiedPlant='slays you and any creatures you brought along '
                                     'and ejects the bodies and all carried objects '
                                     'from the tree')])
    spell('tree-stride', [dict(
        operation='tree-stride', applicationMode='adjudicate',
        trees=dict(sameKind=True, mustBeLiving=True,
                   girthAtLeastEqualYours=True),
        knowAllSameKindTreesWithinTransportRange=True,
        transportRangeTable=[
            dict(kind='oak, ash, yew', rangeFt=3000),
            dict(kind='elm, linden', rangeFt=2000),
            dict(kind='other deciduous', rangeFt=1500),
            dict(kind='any coniferous', rangeFt=1000),
            dict(kind='all other trees', rangeFt=500)],
        maxEntries='one per caster level (passing from one tree to another counts as '
                   'moving into one tree)',
        eachTransportIsAFullRoundAction=True,
        spellEndsWhenTheDurationExpiresOrYouExitATree=True,
        mayRemainConcealedButAreForcedOutWhenTheSpellEnds=True,
        treeChoppedDownOrBurned='you are slain if you do not exit before the process '
                                'is complete',
        sourceNote='saving throw and spell resistance are unstated in the source '
                   '(review)')],
        duration={'unit': 'hour', 'perCasterLevel': 1})
    spell('word-of-recall', [dict(
        operation='teleport-travel', applicationMode='adjudicate',
        sanctuary=dict(designatedWhenTheSpellIsPrepared=True,
                       mustBeAVeryFamiliarPlace=True,
                       arrivalAreaNoLargerThanFt='10 by 10'),
        anyDistanceWithinAPlaneButNotBetweenPlanes=True,
        exceedingTheLimitsCausesTheSpellToFail=True,
        unwillingCreaturesCantBeTeleported=True,
        aCreaturesWillSaveOrSpellResistancePreventsItsPossessionsBeingTeleported=True,
        unattendedNonmagicalObjectsReceiveNoSavingThrow=True,
        **_teleport_party_rules())])
    spell('maze', [dict(
        operation='maze', applicationMode='adjudicate',
        banishesTheSubjectInto='an extradimensional labyrinth of force planes',
        escape=dict(checkDc=20, ability='intelligence',
                    eachRoundOnItsTurn=True, action='full-round'),
        mazeDisappearsAfterMinutes=10,
        reappearsWhereItHadBeen=dict(
            nearestOpenSpaceIfFilled=True,
            teleportAndDimensionDoorDoNotHelp=True,
            planeShiftAllowsExitToTheDesignatedPlane=True),
        minotaursAreNotAffected=True, spellResistance=True)], duration=False)
    # The Evocation energy-blast family: one damage-delivery shape per the
    # _energy_blast helper, with per-spell area, schedule, and special rules
    # on the rows. Canon: SPELLBOOK.txt.
    spell('fireball', [_energy_blast('fire',
        dicePerCasterLevel='1d6', maximumDice='10d6',
        save=dict(type='reflex', mode='half'),
        area='20-ft.-radius spread',
        unattendedObjectsAlsoTakeTheDamage=True,
        setsFireToCombustibles=True,
        meltsLowMeltingPointMetals=True,
        canContinueBeyondABreakthroughBarrier='if the area permits; otherwise it '
                                               'stops at the barrier',
        beadThroughNarrowPassage=dict(requiresARangedTouchHit=True,
                                      otherwiseDetonatesPrematurely=True))])
    spell('delayed-blast-fireball', [_energy_blast('fire',
        dicePerCasterLevel='1d6', maximumDice='20d6',
        save=dict(type='reflex', mode='half'),
        area='20-ft.-radius spread',
        asFireballExceptMorePowerful=True,
        detonation=dict(immediatelyOrDelayedUpToRounds=5,
                        delayChosenOnCompletionAndCannotChange=True,
                        beadSitsAtItsDestination=True),
        bead=dict(canBePickedUpAndHurled='as a thrown weapon (range increment '
                                         '10 feet)',
                  handledWithinOneRoundOfDetonation='25% chance the bead '
                                                    'detonates while being '
                                                    'handled'))], duration=False)
    spell('lightning-bolt', [_energy_blast('electricity',
        dicePerCasterLevel='1d6', maximumDice='10d6',
        save=dict(type='reflex', mode='half'),
        area='120-ft. line',
        setsFireToCombustibles=True,
        meltsLowMeltingPointMetals=True,
        mayContinueBeyondABreakthroughBarrier='if the spell\'s range permits')])
    spell('chain-lightning', [_energy_blast('electricity',
        dicePerCasterLevel='1d6', maximumDice='20d6',
        save=dict(type='reflex', mode='half'),
        strikesOnePrimaryTargetThenArcs=dict(
            secondaryTargets='one per caster level (maximum 20)',
            eachSecondaryDeals='half the primary damage, rounded down',
            secondaryTargetsMustBeWithinFtOfThePrimary=30,
            noTargetStruckMoreThanOnce=True,
            fewerThanTheMaximumAllowed=True))])
    spell('burning-hands', [_energy_blast('fire',
        dicePerCasterLevel='1d4', maximumDice='5d4',
        save=dict(type='reflex', mode='half'),
        area='cone-shaped burst',
        flammableMaterialsBurn=True,
        extinguishBurningItems='a full-round action')])
    spell('cone-of-cold', [_energy_blast('cold',
        dicePerCasterLevel='1d6', maximumDice='15d6',
        save=dict(type='reflex', mode='half'),
        area='cone-shaped burst')])
    spell('ice-storm', [_energy_blast('bludgeoning',
        dice='3d6',
        save=None,
        area='cylinder (20-ft. radius, 40 ft. high)',
        everyCreatureInTheAreaTakes=dict(bludgeoning='3d6', cold='2d6'),
        poundDownForAFullRound=True,
        listenCheckPenalty=-4,
        landMovementWithinTheAreaAtHalfSpeed=True,
        hailDisappearsAtTheEndLeavingNoAftereffects=True)],
        duration={'unit': 'round', 'amount': 1})
    spell('meteor-swarm', [_energy_blast('fire',
        dice='6d6',
        save=dict(type='reflex', mode='half', targeted='None or Reflex half; see text'),
        area='four 40-ft.-radius spreads',
        spheres=dict(count=4, diameterFt=2, streakToSpotsYouSelect=True,
                     aimMoreThanOneAtTheSameTarget=True),
        targetedSphere=dict(attack='ranged touch',
                            struckTakes=dict(bludgeoning='2d6 (no save)',
                                             fire='no saving throw'),
                            missesExplodeAtNearestCornerOfTheTargetSpace=True),
        inMultipleAreas='save separately against each sphere; fire resistance '
                        'applies to each sphere\'s damage individually')])
    spell('scorching-ray', [_energy_blast('fire',
        dice='4d6', attack='ranged touch',
        rays=dict(onePlusOnePerFourLevelsBeyond3rd=True, maximum=3,
                  maximumAtLevel=11),
        rayTargeting='the same or different targets, all within 30 feet of each '
                     'other, fired simultaneously')])
    spell('searing-light', [_energy_blast(None,
        attack='ranged touch',
        byTarget=dict(
            livingCreature=dict(dicePerTwoCasterLevels='1d8', maximumDice='5d8'),
            undead=dict(dicePerCasterLevel='1d6', maximumDice='10d6'),
            undeadVulnerableToBrightLight=dict(dicePerCasterLevel='1d8',
                                               maximumDice='10d8'),
            constructOrInanimateObject=dict(dicePerTwoCasterLevels='1d6',
                                            maximumDice='5d6')))])
    spell('polar-ray', [_energy_blast('cold',
        dicePerCasterLevel='1d6', maximumDice='25d6', attack='ranged touch')])
    spell('ray-of-frost', [_energy_blast('cold', dice='1d3', attack='ranged touch')])
    spell('magic-missile', [_energy_blast('force',
        dice='1d4', fixedDamageBonus=1,
        save=None, spellResistance=True,
        missiles=dict(onePlusOnePerTwoLevelsBeyond1st=True,
                      schedule='two at 3rd, three at 5th, four at 7th, five at '
                               '9th or higher',
                      maximum=5),
        strikesUnerringly='even if the target is in melee combat or has less than '
                          'total cover or total concealment',
        specificPartsCantBeSingledOut=True,
        inanimateObjectsAreNotDamaged=True,
        targets='up to five creatures, no two of which can be more than 15 ft. apart',
        targetDesignation='designate targets before checking spell resistance or '
                          'rolling damage')])
    spell('shocking-grasp', [_energy_blast('electricity',
        dicePerCasterLevel='1d6', maximumDice='5d6', attack='melee touch',
        attackBonusVsMetal=dict(bonus=3,
                                when='the opponent wears, is made of, or carries a '
                                     'lot of metal'))])
    spell('produce-flame', [_energy_blast('fire',
        dice='1d6', pointsPerCasterLevel=1, maximumPoints=5,
        flamesInYourHand=dict(provideIllumination=True,
                              harmNeitherYouNorYourEquipment=True),
        delivery=dict(meleeTouch=True,
                      hurled='up to 120 feet as a thrown weapon (ranged touch, '
                             'no range penalty)',
                      aNewSetAppearsAfterEachHurl=True),
        eachAttackReducesTheRemainingDurationByMinutes=1,
        spellEndsAfterTheAttackIfDurationReachesZero=True,
        doesNotFunctionUnderwater=True)])
    spell('flame-blade', [_energy_blast('fire',
        dice='1d8', pointsPerTwoCasterLevels=1, maximumPoints=10,
        wieldedAs='a scimitar (melee touch attacks)',
        bladelikeBeam=dict(lengthFt=3, strengthModifierDoesNotApplyToDamage=True,
                           immaterial=True, ignitesCombustibles=True),
        doesNotFunctionUnderwater=True)])
    spell('flame-strike', [_energy_blast('fire',
        dicePerCasterLevel='1d6', maximumDice='15d6',
        save=dict(type='reflex', mode='half'),
        area='cylinder (10-ft. radius, 40 ft. high)',
        halfTheDamage=dict(fire=True,
                           divine='the other half comes directly from divine '
                                  'power and is not subject to resistance to '
                                  'fire-based attacks'))])
    spell('fire-storm', [_energy_blast('fire',
        dicePerCasterLevel='1d6', maximumDice='20d6',
        save=dict(type='reflex', mode='half'),
        area='two 10-ft. cubes per level (S)',
        doesNotHarm='natural vegetation, ground cover, and any plant creatures '
                    'in the area that you wish to exclude')])
    spell('call-lightning', [_energy_blast('electricity',
        dice='3d6',
        save=dict(type='reflex', mode='half'),
        bolts=dict(widthFt=5, lengthFt=30, verticalStroke=True,
                   firstImmediatelyThenOncePerRound=True,
                   totalEqualCasterLevel=True, maximum=10,
                   otherActionsAllowedBetweenBolts=True,
                   laterBoltsUseAStandardActionConcentrating=True),
        stormyOutdoors='each bolt deals 3d10 instead of 3d6 (rain shower, clouds '
                       'and wind, hot and cloudy conditions, or a tornado '
                       'including a Large-or-larger djinni or air elemental '
                       'whirlwind)',
        functionsIndoorsOrUndergroundButNotUnderwater=True)])
    spell('call-lightning-storm', [_energy_blast('electricity',
        dice='5d6',
        save=dict(type='reflex', mode='half'),
        bolts=dict(widthFt=5, lengthFt=30, verticalStroke=True,
                   firstImmediatelyThenOncePerRound=True,
                   totalEqualCasterLevel=True, maximum=15),
        stormyOutdoors='each bolt deals 5d10 instead of 5d6',
        functionsIndoorsOrUndergroundButNotUnderwater=True)])
    spell('shatter', [_energy_blast('sonic',
        dicePerCasterLevel='1d6', maximumDice='10d6',
        save=dict(type='fortitude', mode='half', crystallineCreatures=True),
        areaForm=dict(objects='crystal, glass, ceramic, or porcelain, nonmagical, '
                              'within a 5-ft. radius, smashed to pieces',
                      weightLimit='objects weighing more than 1 pound per your '
                                  'level are not affected'),
        targetedForm=dict(singleSolidNonmagicalObject=True,
                          weightLimitPoundsPerCasterLevel=10,
                          save='Will negates (object)'))], duration=False)
    spell('sunbeam', [_energy_blast('light',
        dice='4d6',
        save=dict(type='reflex', negatesTheBlindnessAndHalvesTheDamage=True),
        beams=dict(perThreeCasterLevels=1, maximum=6, maximumAtLevel=18,
                   standardActionEach=True,
                   theSpellEndsWhenDurationRunsOutOrBeamsAreExhausted=True),
        eachCreatureInTheBeam=dict(blinded=True, damage='4d6'),
        sunlightHarmfulCreaturesTakeDoubleDamage=True,
        undead=dict(dicePerCasterLevel='1d6', maximumDice='20d6',
                    destroyedIfHarmedByBrightLightAndFailedTheSave=True),
        fungiMoldOozesAndSlimes='treated as undead creatures for the ultraviolet '
                                'damage')],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('sunburst', [_energy_blast('light',
        dice='6d6',
        save=dict(type='reflex', negatesTheBlindnessAndHalvesTheDamage=True),
        area='80-ft.-radius burst',
        eachCreatureInTheGlobe=dict(blinded=True, damage='6d6'),
        sunlightHarmfulCreaturesTakeDoubleDamage=True,
        undead=dict(dicePerCasterLevel='1d6', maximumDice='25d6',
                    destroyedIfHarmedByBrightLightAndFailedTheSave=True),
        fungiMoldOozesAndSlimes='treated as undead creatures for the ultraviolet '
                                'damage',
        dispelsDarknessSpellsOfLowerThanLevel=9)])
    spell('flaming-sphere', [_energy_blast('fire',
        dice='2d6',
        save=dict(type='reflex', negates=True),
        sphere=dict(diameterFt=5, moves30FtPerRound='as directed, ascending or '
                    'jumping up to 30 feet to strike a target',
                    rollsOverBarriersShorterThanFt=4,
                    stopsAndDamagesWhenItEntersACreaturesSpace=True,
                    directedWithAMoveAction=True,
                    otherwiseItMerelyStaysAtRestAndBurns=True,
                    ignitesFlammableSubstances=True,
                    illuminatesAsATorch=True,
                    extinguishedByAnyMeansThatWouldPutOutANormalFireOfItsSize=True,
                    winksOutIfItExceedsTheSpellsRange=True,
                    spongySurface='no damage except by its flame; cannot push '
                                  'aside unwilling creatures or batter down large '
                                  'obstacles'))],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('chaos-hammer', [_energy_blast('chaotic',
        dicePerTwoCasterLevels='1d8', maximumDice='5d8',
        save=dict(type='will', mode='partial',
                  halvedDamageAndNegatesTheSlow=True),
        area='20-ft.-radius burst',
        lawfulCreatures=dict(damage=dict(dicePerTwoCasterLevels='1d8',
                                         maximumDice='5d8'),
                             lawfulOutsiders=dict(dicePerCasterLevel='1d6',
                                                  maximumDice='10d6'),
                             slowedFor='1d6 rounds',
                             slowedPenalties='see the slow spell: –2 AC, attack '
                                             'rolls, damage rolls, and Reflex '
                                             'saves'),
        neutralCreatures=dict(halfDamage=True, notSlowed=True,
                              canHalveAgain='down to one-quarter with a '
                                            'successful Will save'),
        chaoticCreaturesAreUnaffected=True)], duration=False)
    spell('holy-sword', [dict(
        operation='weapon-enhancement', applicationMode='adjudicate',
        weapon=dict(becomes='+5 holy',
                    enhancementBonus=5,
                    extraDamage='2d6 against evil opponents'),
        emitsAMagicCircleAgainstEvil=dict(recreatedAsAFreeActionOnYourTurnIfItEnds=True),
        canceled='1 round after the weapon leaves your hand',
        supersedes='any powers of a magic weapon it is cast on (rendered '
                  'inoperative for the duration)',
        notCumulativeWith=['bless weapon', 'any other spell that might modify '
                           'the weapon'],
        doesNotWorkOnArtifacts=True,
        oneHolySwordAtATime=True)],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('sympathetic-vibration', [dict(
        operation='damage-delivery', applicationMode='adjudicate',
        # SPELLBOOK.txt, Sympathetic Vibration: "the vibration deals 2d10 points of
        # damage per round" (drift audit D3 extension: 2d6 was a payload error).
        damage=dict(energy='sonic', dice='2d10', dicePerRound=True),
        target='one freestanding structure',
        hardnessHasNoEffect=True,
        creaturesIncludingConstructsUnaffected=True,
        unattendedObjectGetsNoSave=True,
        notFreestanding='the surrounding stone dissipates the effect and no '
                        'damage occurs',
        optionalShorterDurationAtCasting=True)], duration=False)
    spell('whirlwind', [dict(
        operation='whirlwind', applicationMode='adjudicate',
        cyclone=dict(speedFtPerRound=60,
                     shape='10 ft. wide at base, 30 ft. wide at top, 30 ft. tall',
                     movesThroughAirGroundOrWater=True,
                     concentratingOrSimpleProgram=True,
                     directingIsAStandardAction=True,
                     alwaysMovesOnYourTurn=True,
                     beyondRange='moves randomly for 1d3 rounds and dissipates '
                                 '(uncontrollable even if it returns)'),
        contact=dict(largeOrSmaller=dict(save=dict(type='reflex', negates=True),
                                         damage='3d6'),
                      mediumOrSmallerFailedFirstSave=dict(
                          secondSave=dict(type='reflex', mode='negates'),
                          pickedUpAndHeld=True,
                          damage='1d8 each round on your turn, no save'),
                      mayEjectCarriedCreaturesWheneverYouWish=True,
                      depositedWhereverTheCycloneIs=True))],
        duration={'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})
    spell('blade-barrier', [_energy_blast('force',
        dicePerCasterLevel='1d6', maximumDice='15d6',
        save=dict(type='reflex', mode='half', onAppear='Reflex negates: avoid '
                  'the wall (side of your choice) and take no damage'),
        area='wall of whirling blades up to 20 ft. long/level, or a ringed wall '
             'of radius up to 5 ft. per two levels; either form 20 ft. high',
        providesCover=dict(acBonus=4, reflexBonus=2,
                           against='attacks made through it'))])
    spell('fire-shield', [dict(
        operation='fire-shield', applicationMode='adjudicate',
        attackerTakes=dict(dice='1d6', pointsPerCasterLevel=1, maximumPoints=15,
                           energy='cold if the shield protects against fire-based '
                                  'attacks, fire if it protects against cold-based',
                           spellResistanceApplies=True,
                           exceptionalReachWeaponsNotSubject=True),
        shieldChoice=dict(warm=dict(halfDamageFrom='cold-based attacks',
                                    successfulReflexSaveMeansNoDamage=True,
                                    flameColor='violet or blue'),
                          chill=dict(halfDamageFrom='fire-based attacks',
                                     successfulReflexSaveMeansNoDamage=True,
                                     flameColor='blue or green'),
                          colorRandom50Percent=True),
        light='half the illumination of a normal torch (10 feet)',
        sourceNote='saving throw and spell resistance are unstated in the source '
                   '(review)')],
        duration={'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})
    spell('gust-of-wind', [dict(
        operation='gust-of-wind', applicationMode='adjudicate',
        blast='severe (approximately 50 mph), originating from you',
        bySize=dict(
            tinyOrSmallerOnGround=dict(knockedDown=True,
                                       rolled='1d4x10 feet',
                                       nonlethal='1d4 per 10 feet'),
            tinyOrSmallerFlying=dict(blownBack='2d6x10 feet',
                                     nonlethal='2d6 from battering'),
            small=dict(knockedProne=True, blownBackIfFlying='1d6x10 feet'),
            medium=dict(cannotMoveForward=True, blownBackIfFlying='1d6x5 feet'),
            largeOrLarger=dict(moveNormally=True)),
        cantMoveACreatureBeyondTheRange=True,
        rangedAttackAndListenPenalty=-4,
        flames=dict(unprotectedExtinguishedAutomatically=True,
                    protectedDanceWildly=True,
                    protectedExtinguishChance='50%'),
        miscEffects='anything a sudden blast of wind would do: sand or dust '
                    'spray, fanning fires, overturning hangings, heeling small '
                    'boats, blowing gases to the range edge',
        save=dict(type='fortitude', mode='negates'))],
        duration={'unit': 'round', 'amount': 1})
    spell('wind-wall', [dict(
        operation='wind-wall', applicationMode='adjudicate',
        wall='an invisible vertical curtain of wind, 2 feet thick',
        blowsAway='any bird smaller than an eagle; papers and similar materials '
                  'from unsuspecting hands',
        grasp=dict(save=dict(type='reflex'), allows='a creature to maintain its '
                   'grasp on an object'),
        tinyAndSmallFlyingCreaturesCannotPass=True,
        looseMaterialsAndClothGarmentsFlyUpward=True,
        arrowsAndBoltsAreDeflectedUpwardAndMiss=True,
        otherNormalRangedWeapons=dict(missChance='30%'),
        massiveRangedWeapons='giant-thrown boulders, siege engine projectiles, '
                             'and other massive ranged weapons are not affected',
        gasesGaseousBreathWeaponsAndGaseousCreaturesCannotPass=True,
        noBarrierToIncorporealCreatures=True,
        shape='any continuous path along the ground; cylindrical or square walls '
              'to enclose points')],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('wall-of-fire', [dict(
        operation='wall-of-fire', applicationMode='adjudicate',
        wall='an opaque sheet of flame up to 20 ft. long/level, or a ring of fire '
             'with a radius of up to 5 ft. per two levels; either form 20 ft. high',
        oneSideSendsForthWavesOfHeat=True,
        radiantDamage=dict(within10Ft='2d4 fire',
                           past10Within20Ft='1d4 fire',
                           timing='when the wall appears and on your turn each '
                                  'round to all creatures in the area'),
        passingThrough=dict(dice='2d6', pointsPerCasterLevel=1, maximumPoints=20),
        doubleDamageToUndeadCreatures=True,
        appearingWhereCreaturesAre='each creature takes damage as if passing '
                                   'through the wall',
        coldExtinguishes=dict(lengthGoesOutAfterColdDamageInOneRound=20,
                              doNotDivideColdDamageBy4=True),
        permanency=dict(extinguishedByColdInactiveForMinutes=10,
                        thenReformsAtNormalStrength=True))])
    # The Evocation force-object family: the five Bigby's hands share one
    # machinery helper (the interposing-hand base), the floating weapons
    # strike on their own, the Otiluke's spheres trap, and the force walls
    # block. Canon: SPELLBOOK.txt.
    spell('bigbys-interposing-hand', [_bigby_hand(
        tier='interposing',
        providesCoverForYouAgainstThatOpponent=dict(acBonus=4),
        doesNotPursueAnOpponent=True)])
    spell('bigbys-forceful-hand', [_bigby_hand(
        tier='forceful',
        pursuesAndPushesAwayTheDesignatedOpponent=dict(
            bullRushStrengthCheckBonus=14,
            breakdown='+8 for Strength 27, +4 for being Large, +2 for charging '
                      '(which it always gets)',
            movesWithTheOpponent='to push that target back the full distance '
                                 'allowed',
            noSpeedLimit=True),
        cannotBePushedOutOfItsWay='it instantly repositions itself between the '
                                  'creature and you',
        canBePushedUpAgainstYou='an opponent could by successfully bull rushing '
                                'it')])
    spell('bigbys-grasping-hand', [_bigby_hand(
        tier='grasping',
        grapplesOneOpponent=dict(oneGrappleAttackPerRound=True,
                                 attackBonusToMakeContact='caster level + Int, '
                                 'Wis, or Cha modifier (wizard, cleric, or '
                                 'sorcerer) +10 (Strength 31) –1 for Large',
                                 grappleBonus='the same figure with +4 for Large '
                                              'instead of –1',
                                 holdsButDoesNotHarm=True),
        canAlsoBullRush=dict(asBigbysForcefulHand=True, strengthCheckBonus=16,
                             breakdown='+10 for Strength 35, +4 for being Large, '
                                       '+2 for charging (which it always gets)'),
        canAlsoInterpose=True)])
    spell('bigbys-clenched-fist', [_bigby_hand(
        tier='clenched-fist',
        interposesPushesOrStrikesOneOpponent=True,
        movesAsFarAsFt=60, canAttackInTheSameRound=True,
        noticesInvisibleOrConcealedCreaturesNoBetterThanYou=True,
        attack=dict(oncePerRound=True,
                    attackBonus='caster level + Int, Wis, or Cha modifier '
                                '(wizard, cleric, or sorcerer) +11 (Strength 33) '
                                '–1 for Large',
                    damage='1d8+11',
                    onHit='Fortitude save against this spell\'s save DC or '
                          'be stunned for 1 round'),
        canAlsoBullRush=dict(asBigbysForcefulHand=True, strengthCheckBonus=15),
        canAlsoInterpose=True)])
    spell('bigbys-crushing-hand', [_bigby_hand(
        tier='crushing',
        grapplesLikeBigbysGraspingHand=dict(
            grappleBonus='caster level + Int, Wis, or Cha modifier (wizard, '
                         'cleric, or sorcerer) +12 for Strength 35, +4 for '
                         'being Large',
            damageOnEachSuccessfulGrapple='2d6+12 (lethal, not nonlethal)'),
        canAlsoInterpose=True,
        canAlsoBullRush=dict(asBigbysForcefulHand=True, strengthCheckBonus=18))])
    spell('spiritual-weapon', [dict(
        operation='spiritual-weapon', applicationMode='adjudicate',
        weapon='a weapon of pure force shaped like your deity\'s favored '
               'weapon or something spiritually significant to you',
        damage=dict(dice='1d8', energy='force',
                    pointsPerThreeCasterLevels=1, maximumPoints=5,
                    maximumAtLevel=15,
                    sameThreatRangeAndCriticalMultiplierAsARealWeaponOfItsForm=True),
        attack=dict(bonus='your base attack bonus (possibly allowing multiple '
                          'attacks per round) + your Wisdom modifier',
                    firstInTheRoundCast=True, thenEachRoundOnYourTurn=True,
                    strikesAsASpell='it can damage creatures with damage '
                                    'reduction',
                    asAForceEffect='it strikes incorporeal creatures without the '
                                   'normal miss chance',
                    alwaysStrikesFromYourDirection=True,
                    noFlankingBonusAndDoesNotHelpOne=True,
                    yourFeatsOrCombatActionsDoNotAffectIt=True),
        redirection=dict(eachRoundAfterTheFirst='a move action',
                         switchingTargetsRound='one attack that round',
                         rangedWeapons='use the spell\'s range, not the '
                                       'weapon\'s range increment'),
        returnsAndHovers=dict(ifBeyondRange=True, ifOutOfYourSight=True,
                              ifYouAreNotDirectingIt=True),
        cannotBeAttackedOrHarmedByPhysicalAttacks=True,
        affectedBy=['dispel magic', 'disintegrate', 'a sphere of annihilation',
                    'a rod of cancellation'],
        armorClassAgainstTouchAttacks=12,
        spellResistance=dict(checkedTheFirstTimeItStrikes=True,
                             ifResistedTheSpellIsDispelled=True))])
    spell('mordenkainens-sword', [dict(
        operation='mordenkainens-sword', applicationMode='adjudicate',
        sword='a shimmering, swordlike plane of force',
        attack=dict(onceEachRoundOnYourTurn=True,
                    bonus='your caster level + your Int or Cha bonus (wizard or '
                          'sorcerer) +3 enhancement',
                    strikesEtherealAndIncorporeal=True),
        damage=dict(dice='4d6', fixedBonus=3, energy='force',
                    threatRange='19-20', criticalMultiplier='x2'),
        redirection=dict(eachRoundAfterTheFirst='a standard action',
                         otherwise='continues on the previous round\'s '
                                   'target'),
        returnsAndHovers=dict(ifBeyondRange=True, ifOutOfYourSight=True,
                              ifYouAreNotDirectingIt=True),
        cannotBeAttackedOrHarmedByPhysicalAttacks=True,
        affectedBy=['dispel magic', 'disintegrate', 'a sphere of annihilation',
                    'a rod of cancellation'],
        armorClass=13, armorClassComponents='10, +0 size (Medium), +3 deflection',
        spellResistance=dict(checkedTheFirstTimeItStrikes=True,
                             ifResistedTheSpellIsDispelled=True),
        focus='a miniature platinum sword (250 gp to construct)')])
    spell('tensers-floating-disk', [dict(
        operation='floating-disk', applicationMode='adjudicate',
        disk='a slightly concave, circular plane of force, 3 feet in diameter '
             'and 1 inch deep at its center',
        capacity=dict(poundsPerCasterLevel=100,
                      ifTransportingALiquidGallons=2),
        floats=dict(fourFeetAbove='approximately 3 feet above the ground',
                    remainsLevel=True,
                    followsYou='within spell range at no more than your normal '
                               'speed each round',
                    otherwiseMaintainsFtBetweenItselfAndYou=5),
        winksOut=dict(whenTheDurationExpires=True,
                      ifYouMoveBeyondRange=True,
                      ifYouTryToTakeItMoreThanFtFromTheSurfaceBeneath=3),
        whenItWinksOut='whatever it was supporting falls to the surface beneath '
                       'it')])
    spell('otilukes-resilient-sphere', [dict(
        operation='resilient-sphere', applicationMode='adjudicate',
        sphere=dict(diameterFtPerCasterLevel=1, centeredAroundACreature=True,
                    subjectMustBeSmallEnoughToFit=True),
        containsItsSubjectForTheDuration=True,
        notSubjectToDamageOfAnySortExcept=dict(destroyers=['a rod of cancellation',
                                                           'a rod of negation',
                                                           'a disintegrate spell',
                                                           'a targeted dispel '
                                                           'magic spell'],
                                               destroyTheSphereWithoutHarmToTheSubject=True),
        nothingPassesThroughInsideOrOut=True,
        theSubjectCanBreatheNormally=True,
        cannotBePhysicallyMoved=dict(byPeopleOutside=True,
                                     byTheStrugglesOfThoseWithin=True),
        save=dict(type='reflex', negates=True))])
    spell('otilukes-telekinetic-sphere', [dict(
        operation='resilient-sphere', applicationMode='adjudicate',
        sphere=dict(diameterFtPerCasterLevel=1,
                    centeredAroundCreaturesOrObjects=True),
        containsItsSubjectForTheDuration=True,
        notSubjectToDamageOfAnySortExcept=dict(destroyers=['a rod of cancellation',
                                                           'a rod of negation',
                                                           'a disintegrate spell',
                                                           'a targeted dispel '
                                                           'magic spell'],
                                               destroyTheSphereWithoutHarmToTheSubject=True),
        nothingPassesThroughInsideOrOut=True,
        theSubjectCanBreatheNormally=True,
        cannotBePhysicallyMoved=dict(byPeopleOutside=True,
                                     byTheStrugglesOfThoseWithin=True),
        telekinesis=dict(contentsWeighOneSixteenthOfNormal=True,
                         canLiftAnythingInTheSphereWeighingAtMostPounds=5000,
                         controlExtendsTo='medium range (100 feet + 10 feet per '
                                          'caster level) after encapsulation',
                         moveByConcentrating=dict(action='standard',
                                                  ftPerRound=30,
                                                  beginsTheRoundAfterCasting=True,
                                                  ceased='the sphere does not '
                                                         'move (level surface) '
                                                         'or descends at its '
                                                         'falling rate (aloft) '
                                                         'until it reaches a '
                                                         'level surface, the '
                                                         'duration expires, or '
                                                         'you begin again',
                                         resumable='your next turn or any later '
                                                   'turn'),
                         fallRateFtPerRound=60,
                         tooSlowToDamageContents=True,
                         youCanMoveItEvenIfYouAreInIt=True),
        save=dict(type='reflex', negates=True, object=True),
        spellResistance='yes (object)')])
    spell('otilukes-freezing-sphere', [_energy_blast('cold',
        dicePerCasterLevel='1d6', maximumDice='15d6',
        save=dict(type='reflex', mode='half'),
        area='10-ft.-radius burst',
        waterElementalCreatures=dict(dicePerCasterLevel='1d8', maximumDice='15d8'),
        freezesWater=dict(depthInches=6,
                          area='100 square feet (a 10-foot square) per caster '
                               'level, maximum 1,500 square feet',
                          iceLasts='1 round per caster level',
                          surfaceSwimmersTrapped=True,
                          breakFree='a full-round action; DC 25 Strength or DC 25 '
                                    'Escape Artist check'),
        holdTheCharge=dict(asATouchSpellHeld=True,
                           maximumRounds='1 round per level',
                           atExpiry='the sphere bursts centered on you (no save '
                                    'to resist)',
                           firingLaterIs='a standard action'))], duration=False)
    spell('forcecage', [dict(
        operation='forcecage', applicationMode='adjudicate',
        versions=dict(
            barredCage=dict(cubeFt=20,
                            bars='bands of force half an inch wide with half-inch '
                                 'gaps',
                            creaturesCapableOfPassingSuchASmallSpaceCanEscape=True,
                            weapons='you can\'t attack a creature inside with a '
                                    'weapon unless it fits between the gaps',
                            cover='a creature in the barred cage has cover even '
                                  'against weapons that fit',
                            spellsAndBreathWeaponsPassThroughTheGaps=True),
            windowlessCell=dict(cubeFt=10, solidWallsOfForceOnAllSixSides=True,
                                noWayInAndNoWayOut=True)),
        creaturesTooBigToFit='the spell automatically fails',
        escape=dict(teleportationAndAstralTravelWork=True,
                    theWallsExtendIntoTheEtherealPlaneBlockingEtherealTravel=True),
        resistsDispelMagic=True,
        vulnerableTo=['a disintegrate spell', 'a sphere of annihilation',
                      'a rod of cancellation'],
        material='ruby dust worth 1,500 gp')])
    spell('wall-of-force', [dict(
        operation='wall-of-force', applicationMode='adjudicate',
        wall='an invisible wall of force',
        cannotMove=True, immuneToDamageOfAllKinds=True,
        unaffectedByMostSpellsIncludingDispelMagic=True,
        destroyedImmediatelyBy=['disintegrate', 'a rod of cancellation',
                                'a sphere of annihilation',
                                'a mage\'s disjunction spell'],
        breathWeaponsAndSpellsCannotPassInEitherDirection=True,
        bypassedBy=['dimension door', 'teleport', 'and similar effects'],
        blocksEtherealCreaturesAsWellAsMaterialOnes=True,
        gazeAttacksCanOperateThroughIt=True,
        shape='a flat, vertical plane whose area is up to one 10-ft. square per '
              'level; continuous and unbroken when formed',
        ifItsSurfaceIsBrokenByAnyObjectOrCreatureTheSpellFails=True,
        permanency=True)],
        duration={'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})
    spell('wall-of-ice', [dict(
        operation='wall-of-ice', applicationMode='adjudicate',
        versions=dict(
            icePlane=dict(thicknessInchesPerCasterLevel=1,
                          area='up to a 10-ft. square per caster level',
                          anchoring='a vertical wall anchors on the floor; a '
                                    'horizontal or slanting wall on two opposite '
                                    'sides',
                          perTenFootSquare=dict(hitPointsPerInchOfThickness=3,
                                                breachedWhenHitPointsDropToZero=True),
                          creaturesHitItAutomatically=True,
                          breakThroughStrengthDc='15 + caster level',
                          frigidAirAfterBreach='1d6 cold +1 per caster level (no '
                                               'save) to any creature stepping '
                                               'through'),
            hemisphere=dict(maximumRadius='3 feet + 1 foot per caster level',
                            asHardToBreakThroughAsThePlane=True,
                            doesNotDealDamageToThoseWhoGoThroughABreach=True)),
        cannotFormInAnAreaOccupiedByPhysicalObjectsOrCreatures=True,
        surfaceMustBeSmoothAndUnbroken=True,
        adjacentCreatures=dict(save=dict(type='reflex', negates=True,
                                         seeText=True),
                               aSuccessfulSaveDisruptsTheWallAndTheSpellFails=True),
        fire='deals full damage to the wall (instead of the normal half taken by '
             'objects)',
        suddenMelting='creates a great cloud of steamy fog lasting 10 minutes')])
    # The Evocation light family and the odd fixtures close the school.
    # The light/darkness aura spells share the light-and-darkness operation;
    # the fixtures are their own operations. Canon: SPELLBOOK.txt.
    spell('dancing-lights', [dict(
        operation='dancing-lights', applicationMode='adjudicate',
        versions=['up to four lantern- or torch-like lights',
                  'up to four glowing spheres (like will-o\'-wisps)',
                  'one faintly glowing, vaguely humanoid shape'],
        mustStayWithinFtRadiusAreaOfEachOther=10,
        moveAsYouDesireNoConcentrationRequired=True,
        moveUpTo='100 feet per round',
        winksOutIfDistanceFromYouExceedsTheRange=True,
        permanency=True)])
    spell('continual-flame', [dict(
        operation='continual-flame', applicationMode='adjudicate',
        flame='equivalent in brightness to a torch, but creating no heat and '
              'using no oxygen',
        canBeCoveredAndHiddenButNotSmotheredOrQuenched=True,
        material='ruby dust worth 50 gp on the item to carry the flame',
        note='light spells counter and dispel darkness spells of an equal or '
             'lower level')])
    spell('darkness', [dict(
        operation='light-and-darkness', applicationMode='adjudicate',
        kind='darkness',
        radiusFt=20,
        allCreaturesGain=dict(concealment='20% miss chance',
                              evenDarkvisionAndLowLight=True),
        normalLightsCannotBrightenTheArea=True,
        lowerLevelLightSpells='incapable of brightening the area',
        higherLevelLightSpellsNotAffected=True,
        lightproofCoveringBlocksTheEffect=True,
        counters=dict(equalOrLowerLevelLightSpells=True))])
    spell('deeper-darkness', [dict(
        operation='light-and-darkness', applicationMode='adjudicate',
        kind='deeper-darkness',
        radiusFt=60,
        allCreaturesGain=dict(concealment='20% miss chance',
                              evenDarkvisionAndLowLight=True),
        normalLightsCannotBrightenTheArea=True,
        lowerLevelLightSpells='incapable of brightening the area',
        higherLevelLightSpellsNotAffected=True,
        lightproofCoveringBlocksTheEffect=True,
        daylightBroughtIn='temporarily negated (either direction), so the '
                          'otherwise prevailing light conditions exist in the '
                          'overlapping areas',
        counters=dict(equalOrLowerLevelLightSpells=True,
                      including=['daylight', 'light']))])
    spell('daylight', [dict(
        operation='light-and-darkness', applicationMode='adjudicate',
        kind='daylight',
        brightLightRadiusFt=60, dimLightBeyondFt=60,
        brightLightPenaltiesApply=True,
        notTrueDaylight='creatures damaged or destroyed by bright light are not '
                        'affected by this spell\'s light',
        lightproofCoveringBlocksTheEffect=True,
        magicalDarknessBroughtIn='temporarily negated (either direction), so the '
                                 'otherwise prevailing light conditions exist in '
                                 'the overlapping areas',
        counters=dict(equalOrLowerLevelDarknessSpells=True, suchAs=['darkness']))])
    spell('faerie-fire', [dict(
        operation='faerie-fire', applicationMode='adjudicate',
        glow='a pale glow surrounding and outlining the subjects',
        outlinedSubjectsShedLightAsCandles=True,
        negates=dict(concealment=['darkness (though a 2nd-level or higher magical '
                                  'darkness effect functions normally)', 'blur',
                                  'displacement', 'invisibility', 'and similar '
                                  'effects']),
        tooDimFor='special effect on undead or dark-dwelling creatures vulnerable '
                  'to light',
        color=dict(choices=['blue', 'green', 'violet'], chosenAtCasting=True),
        causesNoHarm=True,
        area='creatures and objects within a 5-ft.-radius burst')])
    spell('invisibility-purge', [dict(
        operation='invisibility-purge', applicationMode='adjudicate',
        sphere=dict(radiusFtPerCasterLevel=5),
        negatesAllFormsOfInvisibility=True,
        anythingInvisibleBecomesVisibleInTheArea=True,
        sourceNote='saving throw and spell resistance are unstated in the source '
                   '(review)')])
    spell('contingency', [dict(
        operation='contingency', applicationMode='adjudicate',
        companionSpell=dict(mustAffectYourPerson=True,
                            maximumLevel='one-third your caster level (rounded '
                                         'down, maximum 6th)'),
        castingTime='the minimum total for both castings is 10 minutes; use the '
                    'companion spell\'s casting time if longer',
        trigger=dict(conditionsMustBeClearThoughTheyCanBeGeneral=True,
                     bringsTheCompanionIntoEffectInstantaneously=True,
                     complicatedOrConvolutedConditions='the whole combination '
                                                       'may fail when called on',
                     occursRegardlessOfWhetherYouWantItTo=True),
        oneAtATime='casting a second dispels the first if still active',
        focus='a statuette of you carved from elephant ivory and decorated with '
              'gems (at least 1,500 gp); you must carry it',
        material='the companion spell\'s, plus quicksilver and an eyelash of an '
                 'ogre mage, rakshasa, or similar spell-using creature')])
    spell('earthquake', [dict(
        operation='earthquake', applicationMode='adjudicate',
        lastsForRounds=1,
        creaturesOnTheGround=dict(cantMoveOrAttack=True,
                                  spellcasters=dict(concentrationDc='20 + spell '
                                                    'level',
                                                    orLoseTheSpell=True)),
        byTerrain=dict(
            caveCavernOrTunnel=dict(roofCollapses='8d6 bludgeoning to creatures '
                                                  'caught under the cave-in '
                                                  '(Reflex DC 15 half)',
                                    pinnedBeneathTheRubble=True),
            cliffs=dict(landslide='travels horizontally as far as it fell '
                                  'vertically; creatures in the path take 8d6 '
                                  'bludgeoning (Reflex DC 15 half)',
                        pinnedBeneathTheRubble=True),
            openGround=dict(fall=dict(save='DC 15 Reflex', orFallDown=True),
                            fissures=dict(groundCreatures25PercentToFallIn=True,
                                          reflexDc20ToAvoid=True,
                                          grindShutAtTheEnd='killing any '
                                                            'creatures still '
                                                            'trapped within')),
            structure=dict(damage=100,
                           hardnessDoesNotReduce=True,
                           notHalvedAsObjectDamage=True,
                           collapsesTypicalWoodOrMasonry='but not stone or '
                                                         'reinforced masonry',
                           creaturesCaughtInside='8d6 bludgeoning (Reflex DC 15 '
                                                 'half), pinned'),
            riverLakeOrMarsh=dict(fissuresDrainTheWater=True,
                                  marshBecomesQuicksand=True,
                                  sink=dict(save='DC 15 Reflex', orSink=True),
                                  atTheEnd='the water rushes back in, possibly '
                                           'drowning those caught in the mud')),
        pinnedBeneathRubble=dict(nonlethalPerMinute='1d6',
                                 unconscious='DC 15 Constitution check or take '
                                             '1d6 lethal damage each minute '
                                             'thereafter until freed or dead'))])
    spell('helping-hand', [dict(
        operation='helping-hand', applicationMode='adjudicate',
        hand='a ghostly image of a hand, invisible to anyone but you and a '
             'potential subject',
        finds='a creature within 5 miles, specified by physical description only '
              '(race, gender, appearance - not level, alignment, or class)',
        locate=dict(findsTheClosestMatchingCreature=True,
                    ifItRefuses='the hand does not seek a second subject',
                    noSubjectWithinFiveMilesAfterFourHours='returns to you, '
                                                           'displays an '
                                                           'outstretched palm, '
                                                           'and disappears',
                    timeTable=[
                        dict(distance='100 ft. or less', time='1 round'),
                        dict(distance='1,000 ft.', time='1 minute'),
                        dict(distance='1 mile', time='10 minutes'),
                        dict(distance='2 miles', time='1 hour'),
                        dict(distance='3 miles', time='2 hours'),
                        dict(distance='4 miles', time='3 hours'),
                        dict(distance='5 miles', time='4 hours')]),
        leads=dict(hovers10FtAhead=True, asMuchAs='240 feet per round',
                   subjectNotCompelledToFollow=True,
                   ifTheSpellExpiresEnRoute='the hand disappears and the subject '
                                            'must find her own way'),
        cannotEngageInCombatOrAnyOtherTask=True,
        cantPassThroughSolidsBut='can ooze through small cracks and slits',
        cannotTravelMoreThanMilesFromWhereItAppeared=5)])
    spell('imbue-with-spell-ability', [dict(
        operation='imbue-spell-ability', applicationMode='adjudicate',
        recipient=dict(intelligenceAtLeast=5, wisdomAtLeast=9),
        transferable='only cleric spells from the schools of abjuration, '
                     'divination, and conjuration (healing)',
        hdTable=[
            dict(hitDice='2 or lower', spells='one 1st-level spell'),
            dict(hitDice='3-4', spells='one or two 1st-level spells'),
            dict(hitDice='5 or higher', spells='one or two 1st-level spells and '
                                              'one 2nd-level spell')],
        variableCharacteristicsUse='your level, not the recipient\'s',
        slotLock='you cannot prepare a new 4th-level spell to replace it until '
                 'the recipient uses the imbued spells, is slain, or you dismiss '
                 'the imbue',
        ifYour4thLevelAllocationDropsBelow='your active imbues, the more '
                                           'recently cast ones are dispelled',
        castingRequirements=dict(verbal='the subject must be able to speak',
                                 somatic='it must have humanlike hands',
                                 materialOrFocus='it must have the materials or '
                                                 'focus'),
        lastsUntilDischarged=True)])
    spell('leomunds-tiny-hut', [dict(
        operation='tiny-hut', applicationMode='adjudicate',
        hut='an unmoving, opaque sphere of force of any color, half above the '
            'ground, the lower hemisphere passing through it',
        occupants=dict(youPlusAsManyAsNineOtherMediumCreatures=True,
                       mayFreelyPassInAndOut=True,
                       cannotBeSeenFromOutside='total concealment',
                       missilesWeaponsAndMostSpellEffectsPass='without affecting '
                                                              'the hut'),
        ifYouLeaveTheHutTheSpellEnds=True,
        temperature=dict(interiorDegreesF=70,
                         exteriorBetween='0 and 100',
                         beyond='lowers or raises the interior on a '
                                '1-degree-for-1 basis'),
        protectsAgainst='the elements: rain, dust, sandstorms',
        wind=dict(withstands='any wind of less than hurricane force',
                  hurricaneOrGreater='75+ mph destroys it'),
        opaqueFromOutsideTransparentFromWithin=True,
        material='a small crystal bead that shatters when the duration expires '
                 'or the hut is dispelled')])
    spell('miracle', [dict(
        operation='miracle', applicationMode='adjudicate',
        standardRequests=dict(noXpCost=True, effects=[
            'duplicate any cleric spell of 8th level or lower (including domain '
            'spells)',
            'duplicate any other spell of 7th level or lower',
            'undo the harmful effects of certain spells, such as feeblemind or '
            'insanity',
            'have any effect whose power level is in line with the above']),
        powerfulRequests=dict(xpCost=5000, examples=[
            'raising fallen allies to swing the tide of battle',
            'planar travel with all gear through barriers to a specific locale '
            'with no chance of error',
            'protecting a city from an earthquake, volcanic eruption, flood, or '
            'other major natural disaster']),
        duplicated=dict(saveDcsAsFor='a 9th-level spell',
                        allowsSavesAndSpellResistanceAsNormal=True,
                        xpCostPassThrough=True,
                        componentsOverGp='you must provide material components '
                                         'costing more than 100 gp'),
        outOfLineWithTheDeitysNature='the request is refused')], duration=False)
    spell('sending', [dict(
        operation='sending', applicationMode='adjudicate',
        message='twenty-five words or less to a familiar creature',
        reply='the subject can answer in like manner immediately',
        intelligenceScoreAsLowAs=1,
        notObligatedToAct=True,
        crossPlane=dict(notSamePlane='5% chance the sending does not arrive',
                        localConditionsMayWorsenThis=True),
        material='a short piece of fine copper wire')],
        duration={'unit': 'round', 'amount': 1})
    # The Transmutation polymorph family: the form-assumption tiers ride the
    # alter-self operation's shape with the per-tier caps and gains; polymorph
    # any object is its own operation with the duration-factor tables.
    # Canon: SPELLBOOK.txt.
    spell('polymorph', [dict(
        operation='form-assumption', applicationMode='adjudicate',
        sameCreatureTypeRequired=True,
        maximumSizeSteps=1,
        hitDiceCap=5,
        gains=['natural-size', 'mundane-movement', 'natural-armor',
               'natural-weapons', 'racial-skill-bonuses', 'racial-bonus-feats',
               'gross-physical-qualities'],
        movementCaps={'flying': 120, 'nonflying': 60},
        retainsAbilityScores=True,
        retainsClassBabAndSaves=True,
        retainsSupernaturalAndSpellLikeOfNormalForm=dict(
            exceptThoseRequiringABodyPartTheNewFormLacks=True),
        keepsExtraordinaryFromClassLevels=True,
        losesOtherExtraordinary=True,
        noNewExtraordinary=True,
        noSupernaturalOrSpellLikeFromForm=True,
        typeAndSubtypeRemainTheSame=True,
        templateFormsBarred=True,
        minorAndSignificantPhysicalQualitiesUnderYourControl=True,
        effectivelyDisguisedAsAnAverageMember=True,
        disguiseBonus=10,
        equipmentMeldsOrStays=True,
        meldedItemsReappearFunctionalOnRevert=True,
        separatedBodyPartsOrEquipmentRevertToTrueForm=True,
        speech=dict(verbalRequiresIntelligibleSpeech=True,
                    somaticOrMaterialRequiresLimbsCapableOfFineManipulation=True),
        spellcastingRetained=True,
        extraLimbsDontGrantMoreAttacks=True)])
    spell('shapechange', [dict(
        operation='form-assumption', applicationMode='adjudicate',
        anyNonuniqueCreatureOfAnyType=True,
        sizeRange='Fine to Colossal',
        hitDiceCap=25,
        incorporealOrGaseousFormsAllowed=True,
        gains=['all-extraordinary-attacks-and-qualities',
               'all-supernatural-attacks-and-qualities'],
        losesYourOwnSupernaturalAbilities=True,
        typeAndSubtypeChangeToMatchTheNewForm=True,
        gainsStrDexCon=dict(retainsIntWisCha=True),
        anomalyNote='the source self-contradicts: the alter-self-derived body '
                    'text gains only extraordinary attacks while the override '
                    'grants all extraordinary and supernatural abilities '
                    '(both attacks and qualities); the override paragraph is '
                    'operative, the conflict transcribed as printed',
        regainsLostHpAsIfRestedOnEachChange=dict(changingBackDoesNotHealFurther=True),
        ifSlainRevertsToOriginalFormButRemainsDead=True,
        changeOncePerRoundAsAFreeAction=dict(
            beforeOrAfterYourRegularActionButNotDuringIt=True),
        incorporealOrGaseousCreaturesAreImmune=True,
        shapechangerSubtypeRevertsToNaturalForm='a standard action',
        separatedBodyPartsOrEquipmentDoNotRevert=True,
        disguiseBonus=10,
        focus='a jade circlet worth no less than 1,500 gp (melds into the new '
              'form when you change shape)')])
    spell('animal-shapes', [dict(
        operation='form-assumption', applicationMode='adjudicate',
        mass=dict(oneWillingCreaturePerCasterLevel=True,
                  allWithinFt=30,
                  allTakeTheSameKindOfAnimalForm=True,
                  noEffectOnUnwillingCreatures=True),
        hitDiceCap=20,
        usesTheAlternateFormSpecialAbility=True,
        gains=['natural-size', 'mundane-movement', 'natural-armor',
               'natural-weapons', 'racial-skill-bonuses', 'racial-bonus-feats',
               'gross-physical-qualities'],
        typeAndSubtypeRemainTheSame=True,
        dismissal=dict(youMayDismissForAllRecipients=True,
                       individualResume=dict(action='full-round',
                                             endsForThatSubjectAlone=True)))])
    spell('polymorph-any-object', [dict(
        operation='polymorph-any-object', applicationMode='adjudicate',
        targetLimit='one creature, or one nonmagical object of up to 100 cu. '
                    'ft./level',
        changesOneObjectOrCreatureIntoAnother=True,
        durationFactor=dict(increases=[
            dict(when='same kingdom (animal, vegetable, mineral)', increase=5),
            dict(when='same class (mammals, fungi, metals, etc.)', increase=2),
            dict(when='same size', increase=2),
            dict(when='related (twig is to tree, wolf fur is to wolf, etc.)',
                 increase=2),
            dict(when='same or lower Intelligence', increase=2)],
            durationTable=[
                dict(factor='0', duration='20 minutes', example='pebble to human'),
                dict(factor='2', duration='1 hour', example='marionette to human'),
                dict(factor='4', duration='3 hours', example='human to marionette'),
                dict(factor='5', duration='12 hours', example='lizard to manticore'),
                dict(factor='6', duration='2 days', example='sheep to wool coat'),
                dict(factor='7', duration='1 week', example='shrew to manticore'),
                dict(factor='9+', duration='permanent', example='manticore to shrew')]),
        grantsTheIntelligenceScoreOfTheNewForm=True,
        wisdomAndCharismaGainedAsAppropriateIfTheOriginalLackedThem=True,
        regainsLostHpAsIfRested=dict(changingBackDoesNotHealFurther=True),
        ifSlainRevertsToOriginalFormButRemainsDead=True,
        damageTakenByTheNewForm='injury or death can result; damage generally '
                                'occurs when the new form is changed through '
                                'physical force',
        incorporealOrGaseousCreaturesAreImmune=True,
        shapechangerSubtypeRevertsToNaturalForm='a standard action',
        cannot=dict(makeANonmagicalObjectIntoAMagicItem=True,
                    affectMagicItems=True,
                    createGreatIntrinsicValue=['copper', 'silver', 'gems',
                                               'silk', 'gold', 'platinum',
                                               'mithral', 'adamantine'],
                    reproduceColdIronSpecialProperties='to overcome damage '
                                                       'reduction'),
        duplicates=['baleful-polymorph', 'polymorph', 'flesh-to-stone',
                    'stone-to-flesh', 'transmute-mud-to-rock',
                    'transmute-metal-to-wood', 'transmute-rock-to-mud'])],
        duration=False)
    spell('reduce-animal', [dict(
        operation='size-change', applicationMode='adjudicate',
        steps=-1, requiresCreatureType='animal',
        sizeChoices=['small', 'medium', 'large', 'huge'],
        sizeAbilityAdjustments={'str': -2, 'dex': 2},
        minimumAdjustedAbilityScore=1, bodyWeightMultiplier='1/8',
        resizesWornAndCarriedGear=True, speedChanges=False,
        attackAndAcBonusFromReducedSize=1,
        naturalAttackDamageReducesWithTheNewSize=True,
        reducedItemsRevertWhenTheyLeaveTheCreaturesPossession=True,
        exclusiveGroup='magical-size-change', multipleSizeEffectsStack=False)],
        countersAndDispels=None)
    # The personal-transmutation buffs: movement modes, sensory grants, and
    # the planar-shifted states. Canon: SPELLBOOK.txt.
    spell('blink', [dict(
        operation='blink', applicationMode='adjudicate',
        blinksBetween='the Material Plane and the Ethereal Plane',
        defense=dict(physicalAttacks=dict(missChance='50%',
                                          blindFightDoesntHelp=True),
                     attacksStrikingEthereal=dict(missChance='20%',
                                                  note='concealment'),
                     attackerSeesInvisible=dict(missChance='20%'),
                     attackerSeesAndStrikesEthereal=dict(missChance=None),
                     targetedSpells=dict(failChance='50%',
                                         unlessTheyTargetInvisibleEthereal=True),
                     areaAttacks=dict(damage='half',
                                      fullOnEtherealExtendingEffects=True)),
        offense=dict(yourAttacks=dict(missChance='20%',
                                      strikeAsInvisible=dict(attackBonus=2,
                                                             targetDeniedDex=True)),
                     yourSpells=dict(failChance='20%',
                                     note='activating just as you go ethereal, '
                                          'typically not affecting the Material '
                                          'Plane')),
        falling=dict(damage='half',
                     because='you fall only while you are material'),
        steppingThrough=dict(solidObjects=True,
                             butNotSeeThrough=True,
                             each5FtOfSolidMaterial='50% chance you become '
                                                    'material, shunted to the '
                                                    'nearest open space, 1d6 '
                                                    'damage per 5 feet so '
                                                    'traveled'),
        speedMultiplier='three-quarters',
        etherealPerception=dict(canSeeAndAttackEtherealCreatures=True,
                                materialSightAndHearingLimitedToFt=60,
                                forceEffectsAndAbjurationsAffectNormally=True,
                                cantAttackMaterialCreatures=True,
                                yourSpellsAffectOnlyEtherealThings=True),
        duration={'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})])
    spell('darkvision', [dict(
        operation='senses', applicationMode='adjudicate',
        darkvision=dict(rangeFt=60,
                        blackAndWhiteOnly=True,
                        otherwiseLikeNormalSight=True,
                        doesNotSeeInMagicalDarkness=True),
        permanency=True)])
    spell('feather-fall', [dict(
        operation='feather-fall', applicationMode='adjudicate',
        fallRateFtPerRound=60,
        noDamageOnLandingWhileTheSpellIsInEffect=True,
        normalFallingResumesWhenTheDurationExpires=True,
        capacity=dict(oneMediumOrSmallerCreatureOrObjectPerLevel=True,
                      largeCountsAsTwo=True, hugeCountsAsFour=True,
                      includesGearUpToMaximumLoad=True),
        casting=dict(freeAction=True, evenWhenItIsntYourTurn=True,
                     countsTowardTheOneQuickenedPerRoundLimit=True),
        fallingItem=dict(halfNormalDamageBasedOnWeight=True,
                         noBonusForTheHeightOfTheDrop=True),
        onlyFreeFallingObjects='it does not affect a sword blow or a charging '
                               'or flying creature',
        noSpecialEffectOnRangedWeapons='unless they are falling quite a distance')],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('gaseous-form', [dict(
        operation='gaseous-form', applicationMode='adjudicate',
        subjectAndGearBecomeInsubstantialMistyAndTranslucent=True,
        armor=dict(materialArmorIncludingNaturalIsWorthless=True,
                   stillApplies=['size', 'Dexterity', 'deflection bonuses',
                                 'armor bonuses from force effects']),
        damageReduction='10/magic',
        immuneTo=['poison', 'critical hits'],
        cannot=dict(attack=True,
                    castSpellsWithVerbalSomaticMaterialOrFocusComponents=True,
                    run=True,
                    enterWaterOrOtherLiquid=True,
                    manipulateObjectsOrActivateItems=True),
        silentStillAndEschewedSpellsStillUsable=True,
        touchSpellReadyDischargesHarmlessly=True,
        losesSupernaturalAbilities=True,
        flight=dict(speedFt=10, maneuverability='perfect'),
        passesThroughSmallHolesNarrowOpeningsEvenCracks=True,
        subjectToWind=True,
        continuouslyActiveItemsRemainActive=True)])
    spell('glibness', [dict(
        operation='conditional-bonus', applicationMode='adjudicate',
        skill='bluff', bonus=30, bonusType=None,
        appliesOnlyTo='convincing another of the truth of your words (not '
                      'feinting, diversions, or hidden-message innuendo)',
        magicalLieDetection=dict(vsEffectsThatDetectLiesOrForceTruth=dict(
            casterLevelCheck=dict(dc='15 + your caster level',
                                  onFailure='the effect does not detect your '
                                            'lies or force you to speak only '
                                            'the truth'))),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])
    spell('pass-without-trace', [dict(
        operation='pass-without-trace', applicationMode='adjudicate',
        leavesNeitherFootprintsNorScent=True,
        trackingImpossible='by nonmagical means',
        worksAcrossAnyTypeOfTerrain=True)])
    spell('water-walk', [dict(
        operation='water-walk', applicationMode='adjudicate',
        treadsOnAnyLiquidAsIfFirmGround=True,
        surfaces=['mud', 'oil', 'snow', 'quicksand', 'running water', 'ice',
                  'even lava'],
        feetHoverAnInchOrTwoAboveTheSurface=True,
        moltenLavaStillDamagesFromTheHeat=True,
        canWalkRunChargeOrOtherwiseMoveNormally=True,
        castUnderwaterOrSubmerged='borne toward the surface at 60 feet per '
                                  'round until you can stand on it')])
    spell('wind-walk', [dict(
        operation='wind-walk', applicationMode='adjudicate',
        bodyBecomesCloudlikeVapor='as the gaseous form spell',
        companions=dict(oneTouchedCreaturePerThreeLevels=True,
                        eachActsIndependently=True),
        flight=dict(normal=dict(speedFt=10, maneuverability='perfect'),
                    withTheMagicalWind=dict(upToFtPerRound=600,
                                            note='60 mph',
                                            maneuverability='poor')),
        notInvisibleButMistyAndTranslucent=True,
        whiteCladMistakenForClouds=dict(chance='80%'),
        formChanges=dict(regainPhysicalFormAsDesired=True,
                         eachChangeTakesRounds=5,
                         countsTowardTheDuration='as does time spent in '
                                                'physical form'),
        dismissal=dict(youCanDismiss=True,
                       forIndividualWindWalkers=True),
        lastMinute=dict(descendsFtPerRound=60, totalFt=600,
                        mayDescendFaster=True,
                        warnsThatTheSpellIsAboutToEnd=True))],
        duration={'unit': 'hour', 'perCasterLevel': 1, 'dismissible': True})
    spell('ethereal-jaunt', [dict(
        operation='ethereal-shift', applicationMode='adjudicate',
        becomesEthereal='along with your equipment',
        ethereal=dict(invisible=True, insubstantial=True,
                      moveInAnyDirection=dict(speedMultiplier='half'),
                      passThroughSolidObjectsIncludingLivingCreatures=True,
                      materialSightAndHearingLimitedToFt=60,
                      seesTheMaterialPlaneAsGrayAndEphemeral=True),
        forceEffectsAndAbjurations=dict(affectNormally=True,
                                        extendOntoTheEtherealFromTheMaterial=True,
                                        notViceVersa=True),
        etherealCreaturesAndObjectsTreatedAsMaterial=True,
        endingInsideAMaterialObject=dict(shuntedToNearestOpenSpace=True,
                                         damage='1d6 per 5 feet so traveled'),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)',
        duration={'unit': 'round', 'perCasterLevel': 1, 'dismissible': True})])
    spell('etherealness', [dict(
        operation='ethereal-shift', applicationMode='adjudicate',
        becomesEthereal='along with your equipment',
        ethereal=dict(invisible=True, insubstantial=True,
                      moveInAnyDirection=dict(speedMultiplier='half'),
                      passThroughSolidObjectsIncludingLivingCreatures=True,
                      materialSightAndHearingLimitedToFt=60,
                      seesTheMaterialPlaneAsGrayAndEphemeral=True),
        forceEffectsAndAbjurations=dict(affectNormally=True,
                                        extendOntoTheEtherealFromTheMaterial=True,
                                        notViceVersa=True),
        etherealCreaturesAndObjectsTreatedAsMaterial=True,
        endingInsideAMaterialObject=dict(shuntedToNearestOpenSpace=True,
                                         damage='1d6 per 5 feet so traveled'),
        companions=dict(willingCreaturesJoinedByLinkedHands=True,
                        besidesYourselfOnePerThreeCasterLevels=True,
                        onceEtherealTheyNeedNotStayTogether=True),
        whenTheSpellExpires='all affected creatures on the Ethereal Plane '
                            'return to material existence')])
    spell('time-stop', [dict(
        operation='time-stop', applicationMode='adjudicate',
        apparentRounds='1d4+1',
        youSpeedUpGreatly=True,
        otherCreaturesSeemFrozen=dict(invulnerableToYourAttacksAndSpells=True,
                                      cannotBeTargetedByAnyAttackOrSpell=True),
        normalAndMagicalFireColdGasAndTheLikeCanStillHarmYou=True,
        areaSpellsLongerThanTheRemainingDuration=dict(
            normalEffectsOnOtherCreaturesOnceTheTimeStopEnds=True),
        cannotMoveOrHarmItemsHeldCarriedOrWornByCreaturesStuckInNormalTime=True,
        canAffectAnyItemNotInAnotherCreaturesPossession=True,
        undetectableWhileItLasts=True,
        cannotEnterAnAntimagicField=dict(whileUnderTheEffect=True),
        duration={'unit': 'round', 'amount': 1})], duration=False)
    spell('meld-into-stone', [dict(
        operation='meld-into-stone', applicationMode='adjudicate',
        melds='your body and not more than 100 pounds of nonliving gear into a '
              'single block of stone large enough to accommodate your body in '
              'all three dimensions',
        failsIfEitherConditionIsViolated=True,
        whileInTheStone=dict(remainInContactWithTheMeldedFace=True,
                             awareOfThePassageOfTime=True,
                             canCastSpellsOnYourself=True,
                             nothingOutsideCanBeSeen=True,
                             canStillHearAroundYou=True),
        damage=dict(minorPhysicalDamageDoesNotHarmYou=True,
                    partialDestructionThatYouNoLongerFit=dict(expelled=True,
                                                              damage='5d6'),
                    completeDestruction=dict(expelled=True,
                                             slainInstantlyUnless=dict(
                                                 save=dict(type='fortitude',
                                                           dc=18)))),
        voluntaryExit=dict(throughTheSurfaceYouEntered=True,
                           anyTimeBeforeTheDurationExpires=True),
        expiryOrDispel=dict(violentlyExpelled=True, damage='5d6'),
        spellsCastOnYourStone=dict(
            stoneToFlesh=dict(expelled=True, damage='5d6'),
            stoneShape=dict(damage='3d6', doesNotExpel=True),
            transmuteRockToMud=dict(expelled=True,
                                    slainInstantlyUnlessFortDc18=dict(
                                        onSavedExpelledOnly=True)),
            passwall=dict(expelledWithoutDamage=True)))])
    spell('statue', [dict(
        operation='statue', applicationMode='adjudicate',
        turnsToSolidStone='along with any garments and equipment worn or carried',
        hardness=8,
        retainsItsOwnHitPoints=True,
        can=dict(seeHearAndSmellNormally=True,
                 returnActAndReturnInstantly=dict(action='free action',
                                                  asLongAsTheDurationIsInEffect=True)),
        doesNotNeedToEatOrBreathe=True,
        feelingLimitedTo='sensations that can affect the granite-hard substance '
                         'of the body',
        chippingIsAMereScratch=dict(breakingOffAnArmIsSeriousDamage=True))])
    spell('tree-shape', [dict(
        operation='tree-shape', applicationMode='adjudicate',
        form='a Large living tree or shrub, or a Large dead tree trunk with a '
             'small number of limbs',
        closestInspectionCannotRevealYou=True,
        detectMagicRevealsOnly='a faint transmutation on the tree',
        observeEverythingAroundYouNormally=True,
        hitPointsAndSaveBonusesUnaffected=True,
        gains=dict(naturalArmorBonus=10),
        effectiveDexterityScore=0, speedFt=0,
        immuneToCriticalHits=True,
        allClothingAndGearChangesWithYou=True,
        dismissal=dict(freeActionInsteadOfStandard=True),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])

    # The plant/wood family: the area-denial ground effects (entangle and the
    # spike pair, the latter two magic traps), the growth pair with their
    # mutual counters, the plant-creature control pair, the treant-makers
    # (liveoak, changestaff), the spell-storage and substance utilities, and
    # the vermin/fire oddballs. Canon: SPELLBOOK.txt.
    spell('animate-plants', [dict(
        operation='animate-plants', applicationMode='adjudicate',
        animatedPlants=dict(
            immediatelyAttackYourInitialDesignation=True,
            fightAsAnAnimatedObjectOfTheAppropriateSizeCategory=True,
            useTheAnimatedObjectStatistics=True,
            plantsSmallerThanLargeUsuallyDontHaveHardness=True),
        capacity=dict(oneLargeOrSmallerPlantPerThreeCasterLevels=True,
                      hugePlantCountsAsTwo=True,
                      gargantuanPlantCountsAsFour=True,
                      colossalPlantCountsAsEight=True),
        retarget=dict(action='move action', asIfDirectingAnActiveSpell=True),
        cannot=dict(affectPlantCreatures=True,
                    affectNonlivingVegetableMaterial=True),
        entangleUsage=dict(duplicates='entangle',
                           imbuesAllPlantsInRangeWithMobility=True,
                           entwineAroundCreaturesInTheArea=True,
                           spellResistanceDoesNotPreventEntanglement=True,
                           duration=dict(unit='hour', perCasterLevel=1)))],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('changestaff', [dict(
        operation='changestaff', applicationMode='adjudicate',
        staffBecomes=dict(form='a Huge treantlike creature, about 24 feet tall',
                          looksAndFightsJustLikeATreant=True,
                          defendsYouAndObeysAnySpokenCommands=True),
        activation='plant the end of the staff in the ground and speak a '
                   'special command to conclude the casting of the spell',
        notATrueTreant=dict(cannotConverseWithActualTreants=True,
                            cannotControlTrees=True),
        ifReducedToZeroOrFewerHitPoints=dict(crumblesToPowder=True,
                                             staffIsDestroyed=True),
        otherwise=dict(returnsToNormalFormWhenTheDurationExpiresOrIsDismissed=True,
                       canBeUsedAsTheFocusForAnotherCasting=True,
                       alwaysAtFullStrengthWhenCreatedDespitePastWounds=True),
        focus=dict(staffMustBeASoundLimbCutFrom=['ash', 'oak', 'yew'],
                   preparation='cured, shaped, carved, and polished (a process '
                               'requiring twenty-eight days)',
                   noAdventuringOrStrenuousActivityDuringShaping=True))])
    spell('command-plants', [dict(
        operation='command-plants', applicationMode='adjudicate',
        saveType='will', saveMode='negates', spellResistance=True,
        targetRange='up to 2 HD/level of plant creatures, no two of which can '
                    'be more than 30 ft. apart',
        capacity=dict(combinedLevelOrHdDoNotExceedTwiceYourLevel=True),
        affected=dict(understandYou=True,
                      perceiveYourWordsAndActionsInTheMostFavorableWay=True,
                      attitude='friendly',
                      willNotAttackYouWhileTheSpellLasts=True),
        orders=dict(anythingItWouldntOrdinarilyDo=dict(
                        requiresWinningAnOpposedCharismaCheck=True,
                        retriesAreNotAllowed=True),
                    neverObeysSuicidalOrObviouslyHarmfulOrders=True,
                    butMightBeConvincedSomethingVeryDangerousIsWorthDoing=True))])
    spell('control-plants', [dict(
        operation='control-plants', applicationMode='adjudicate',
        saveType='will', saveMode='negates', spellResistance=False,
        targetRange='up to 2 HD/level of plant creatures, no two of which can '
                    'be more than 30 ft. apart',
        youCommandTheCreaturesByVoice=True,
        theyUnderstandYouNoMatterWhatLanguageYouSpeak=True,
        evenIfVocalCommunicationIsImpossible=dict(
            theControlledPlantsDoNotAttackYou=True),
        atTheEndOfTheSpellTheSubjectsRevertToTheirNormalBehavior=True,
        suicidalOrSelfDestructiveCommandsAreSimplyIgnored=True)])
    spell('diminish-plants', [dict(
        operation='diminish-plants', applicationMode='adjudicate',
        versions=dict(
            pruneGrowth=dict(
                normalVegetationShrinksToAboutOneThirdNormalSize=True,
                becomesUntangledAndLessBushy=True,
                appearsToHaveBeenCarefullyPrunedAndTrimmed=True,
                areaOptions=dict(oneHundredFtRadiusCircle=True,
                                 oneHundredFiftyFtRadiusSemicircle=True,
                                 twoHundredFtRadiusQuarterCircle=True),
                mayDesignatePortionsOfTheAreaNotAffected=True),
            stuntGrowth=dict(
                targetsNormalPlantsWithin='a range of one-half mile',
                productivityOverTheFollowingYear=dict(
                    reducedToOneThirdBelowNormal=True))),
        counters='plant-growth',
        noEffectOnPlantCreatures=True)])
    spell('entangle', [dict(
        operation='entangle', applicationMode='adjudicate',
        area='plants in a 40-ft.-radius spread',
        grassesWeedsBushesAndEvenTrees=dict(
            wrapTwistAndEntwineAboutCreaturesInTheAreaOrThoseThatEnter=True,
            holdingThemFast=True, causingThemToBecomeEntangled=True),
        breakFree=dict(action='full-round',
                       strengthCheckDc=20, escapeArtistCheckDc=20,
                       thenMoveHalfNormalSpeed=True),
        savingThrow=dict(type='reflex', mode='partial',
                         onSuccess=dict(notEntangled=True,
                                        canStillMoveOnlyHalfSpeed=True)),
        eachRoundOnYourTurn=dict(
            thePlantsAttemptToEntangleAllCreaturesThatHaveAvoidedOrEscaped=True),
        note='the effects of the spell may be altered somewhat, based on the '
             'nature of the entangling plants',
        spellResistance=False)])
    spell('giant-vermin', [dict(
        operation='giant-vermin', applicationMode='adjudicate',
        transmutes=dict(threeNormalCentipedes=True, twoNormalSpiders=True,
                        aSingleNormalScorpion=True),
        onlyOneTypeOfVerminCanBeTransmuted=True,
        allMustBeGrownToTheSameSize=True,
        sizeByCasterLevel=[
            dict(casterLevel='9th or lower', size='Medium'),
            dict(casterLevel='10th–13th', size='Large'),
            dict(casterLevel='14th–17th', size='Huge'),
            dict(casterLevel='18th–19th', size='Gargantuan'),
            dict(casterLevel='20th or higher', size='Colossal')],
        control=dict(doNotAttemptToHarmYou=True,
                     limitedToSimpleCommands=['Attack', 'Defend', 'Stop'],
                     ordersToAttackWhenItAppearsOrGuardAgainstOccurrenceAreTooComplex=True,
                     unlessCommandedOtherwiseAttackWhoeverOrWhateverIsNear=True),
        targetRange='up to three vermin, no two of which can be more than '
                    '30 ft. apart',
        spellResistance=True)])
    spell('goodberry', [dict(
        operation='goodberry', applicationMode='adjudicate',
        targetRange='2d4 fresh berries touched',
        berriesTransmuted='2d4',
        discernibleByYouAndAnyOtherDruidOf3rdOrHigherLevelImmediately=True,
        eachBerry=dict(
            providesNourishmentAsIfANormalMealForAMediumCreature=True,
            cures1PointOfDamageWhenEaten=True,
            maximum8PointsOfSuchCuringInAny24HourPeriod=True))])
    spell('ironwood', [dict(
        operation='ironwood', applicationMode='adjudicate',
        woodRemainsNaturalInAlmostEveryWay=True,
        asStrongHeavyAndResistantToFireAsSteel=True,
        spellsThatAffectMetalOrIronDoNotFunctionOnIronwood=True,
        spellsThatAffectWoodDoAffectIronwood=True,
        ironwoodDoesNotBurn=True,
        withWoodShapeOrAWoodRelatedCraftCheck=dict(
            fashionWoodenItemsThatFunctionAsSteelItems=True,
            examples=['wooden plate armor', 'wooden swords'],
            asDurableAsTheirNormalSteelCounterparts=True,
            freelyUsableByDruids=True),
        makingOnlyHalfAsMuchIronwood=dict(
            weaponShieldOrArmorTreatedAsAMagicItemWithA1EnhancementBonus=True),
        material='wood shaped into the form of the intended ironwood object',
        effect='an ironwood object weighing up to 5 lb./level')])
    spell('liveoak', [dict(
        operation='liveoak', applicationMode='adjudicate',
        turnsAnOakTreeIntoAProtectorOrGuardian=True,
        castOnOnlyASingleTreeAtATime=True,
        cantCastItAgainOnAnotherTreeWhileLiveoakIsInEffect=True,
        treeMustBe=dict(healthy=True, huge=True, oak=True,
                        within10FtOfYourDwellingPlace=True,
                        orWithinAPlaceSacredToYou=True,
                        orWithin300FtOfSomethingYouWishToGuardOrProtect=True),
        triggeringPhrase=dict(upToOneWordPerCasterLevel=True,
                              placedOnTheTargetedOak=True),
        triggersTheTreeIntoAnimatingAsATreant=True,
        ifDispelled=dict(treeTakesRootImmediatelyWhereverItHappensToBe=True),
        ifReleasedByYou=dict(
            triesToReturnToItsOriginalLocationBeforeTakingRoot=True))])
    spell('plant-growth', [dict(
        operation='plant-growth', applicationMode='adjudicate',
        versions=dict(
            overgrowth=dict(
                normalVegetationBecomesThickAndOvergrown=True,
                plantsEntwineToFormAThicketOrJungle=True,
                speedDropsToFt=5, speedFtForLargeOrLargerCreatures=10,
                areaMustHaveBrushAndTrees=True,
                areaOptions=dict(oneHundredFtRadiusCircle=True,
                                 oneHundredFiftyFtRadiusSemicircle=True,
                                 twoHundredFtRadiusQuarterCircle=True),
                mayDesignatePlacesWithinTheAreaNotAffected=True),
            enrichment=dict(
                targetsPlantsWithin='a range of one-half mile',
                productivityOverTheCourseOfTheNextYear=dict(
                    raisedToOneThirdAboveNormal=True))),
        counters='diminish-plants',
        noEffectOnPlantCreatures=True)])
    spell('quench', [dict(
        operation='quench', applicationMode='adjudicate',
        extinguishesAllNonmagicalFiresInItsArea=True,
        dispelsFireSpellsInItsArea=dict(
            dispelCheck='1d20 +1 per caster level, maximum +15',
            dc='11 + the caster level of the fire spell'),
        fireElementalCreaturesInTheArea=dict(
            damagePerCasterLevel='1d6', maximum='15d6', noSaveAllowed=True),
        alternativeTarget=dict(oneMagicItemThatCreatesOrControlsFlame=True,
                               losesAllFireBasedMagicalAbilitiesFor='1d4 hours',
                               unlessItSucceedsOnAWillSave=True,
                               artifactsAreImmune=True),
        areaOrTarget='one 20-ft. cube/level (S) or one fire-based magic item',
        savingThrow='None or Will negates (object)',
        spellResistance=False,
        spellResistanceNote='Yes (object) for the targeted magic item')])
    spell('spellstaff', [dict(
        operation='spellstaff', applicationMode='adjudicate',
        storesOneSpellYouCanNormallyCast=True,
        onlyOneSuchSpellCanBeStoredInAStaffAtAGivenTime=True,
        youCannotHaveMoreThanOneSpellstaffAtAnyGivenTime=True,
        castAStoredSpell=dict(justAsThoughItWereAmongThoseYouHadPrepared=True,
                              doesNotCountAgainstYourNormalAllotment=True),
        youUseUpApplicableMaterialComponentsWhenYouStoreTheSpell=True,
        focus='the staff that stores the spell')])
    spell('spike-growth', [dict(
        operation='spike-growth', applicationMode='adjudicate',
        groundCoveringVegetation='becomes very hard and sharply pointed '
                                 'without changing its appearance',
        inAreasOfBareEarth=dict(rootsAndRootletsActInTheSameWay=True),
        castInAnyOutdoorSettingExcept=['open water', 'ice', 'heavy snow',
                                      'sandy desert', 'bare stone'],
        damagePer5FtOfMovementOnFoot='1d4 piercing',
        saveOnDamage=dict(type='reflex', mode='partial',
                          onFailure=dict(injuriesToItsFeetAndLegs=dict(
                              slowLandSpeedByOneHalf=True,
                              lastsFor='24 hours or until the injured creature '
                                       'receives a cure spell (which also '
                                       'restores lost hit points)',
                              anotherCharacter=dict(
                                  removeByTakingTenMinutesToDress=True,
                                  healCheckVsTheSpellsSaveDc=True)))),
        cantBeDisabledWithTheDisableDeviceSkill=True,
        magicTrapSearch=dict(rogueOnly=True, dc='25 + spell level',
                             thisSpell=dict(druid=28, ranger=27)),
        area='one 20-ft. square/level', spellResistance=True)])
    spell('spike-stones', [dict(
        operation='spike-stones', applicationMode='adjudicate',
        rockyGroundStoneFloorsAndSimilarSurfaces='shape themselves into long, '
                                                 'sharp points that blend '
                                                 'into the background',
        impedesProgressThroughAnArea=True,
        movesAtHalfSpeedThroughTheArea=True,
        damagePer5FtOfMovementThroughTheArea='1d8 piercing',
        saveOnDamage=dict(type='reflex', mode='partial',
                          onFailure=dict(injuriesToItsFeetAndLegs=dict(
                              speedReducedToHalfNormalFor='24 hours or until '
                                                          'the injured creature '
                                                          'receives a cure '
                                                          'spell (which also '
                                                          'restores lost hit '
                                                          'points)',
                              anotherCharacter=dict(
                                  removeByTakingTenMinutesToDress=True,
                                  healCheckVsTheSpellsSaveDc=True)))),
        aMagicTrapThatCantBeDisabledWithTheDisableDeviceSkill=True,
        magicTrapSearch=dict(rogueOnly=True, dc='25 + spell level',
                             thisSpell=29),
        area='one 20-ft. square/level', spellResistance=True)])
    spell('warp-wood', [dict(
        operation='warp-wood', applicationMode='adjudicate',
        woodBendsAndWarps=dict(permanentlyDestroysItsStraightness=True,
                               form=True, strength=True),
        aWarpedDoor=dict(springsOpenOrBecomesStuckAtYourOption=True,
                         stuckRequiresAStrengthCheckToOpen=True),
        aBoatOrShip=dict(springsALeak=True),
        warpedRangedWeaponsAreUseless=True,
        warpedMeleeWeapon=dict(attackRollPenalty=-4),
        capacity=dict(oneSmallOrSmallerObjectOrItsEquivalentPerCasterLevel=True,
                      mediumCountsAsTwo=True, largeCountsAsFour=True,
                      hugeCountsAsEight=True, gargantuanCountsAsSixteen=True,
                      colossalCountsAsThirtyTwo=True),
        unwarp=dict(straightenWoodWarpedByThisSpellOrOtherMeans=True),
        makeWholeDoesNoGoodInRepairingAWarpedItem=True,
        canCombineMultipleConsecutiveCastings=True,
        untilTheObjectIsCompletelyWarpedItSuffersNoIllEffects=True,
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('wood-shape', [dict(
        operation='wood-shape', applicationMode='adjudicate',
        formOneExistingPieceOfWoodIntoAnyShapeThatSuitsYourPurpose=True,
        crudeCoffersDoorsAndSoForthPossible=dict(fineDetailIsntPossible=True),
        chanceAnyShapeIncludingMovingPartsSimplyDoesntWork='30%',
        targetRange='one touched piece of wood no larger than 10 cu. ft. + '
                    '1 cu. ft./level',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    # The object/cantrip utilities: the conjurer's pocket toolkit (mage hand,
    # open/close, the mending/make-whole repair pair), the writing utilities
    # (erase, secret page), the rope pair (animate rope, rope trick's
    # extradimensional pocket), the mass movers and makers (animate objects,
    # fabricate, shrink item), and the messaging pair (message,
    # whispering wind). Canon: SPELLBOOK.txt.
    spell('animate-objects', [dict(
        operation='animate-objects', applicationMode='adjudicate',
        animatedObjects=dict(
            immediatelyAttackYourInitialDesignation=True,
            anyNonmagicalMaterial=True),
        capacity=dict(oneSmallOrSmallerObjectPerCasterLevel=True,
                      mediumCountsAsTwo=True, largeCountsAsFour=True,
                      hugeCountsAsEight=True, gargantuanCountsAsSixteen=True,
                      colossalCountsAsThirtyTwo=True),
        retarget=dict(action='move action', asIfDirectingAnActiveSpell=True),
        cannotAnimateObjectsCarriedOrWornByACreature=True,
        permanency=True)])
    spell('animate-rope', [dict(
        operation='animate-rope', applicationMode='adjudicate',
        animates='a nonliving ropelike object',
        lengthLimit='50 ft. + 5 ft./level at a 1-inch diameter',
        lengthAdjustment=dict(
            reduceBy50PercentForEachAdditionalInchOfThickness=True,
            increaseBy50PercentForEachDiameterHalving=True),
        commands=['coil (form a neat, coiled stack)', 'coil and knot',
                  'loop', 'loop and knot', 'tie and knot',
                  'the opposites of all of the above (uncoil, and so forth)'],
        oneCommandEachRound=dict(action='move action',
                                 asIfDirectingAnActiveSpell=True),
        enwrap=dict(onlyWithin1FtOfTheRope=True, doesNotSnakeOutward=True,
                    thrownNearTheIntendedTarget=True,
                    viaRangedTouchAttack=dict(rangeIncrementFt=10)),
        typicalOneInchHempenRope=dict(hitPoints=2, armorClass=10,
                                      strengthCheckToBurstDc=23),
        ropeDoesNotDealDamage=True,
        uses=dict(tripLine=True,
                  entangle=dict(singleOpponent=True,
                                onFailedReflexSave=True)),
        boundSpellcaster=dict(castRequiresConcentrationCheckDc=15),
        entangledCreatureSlipsFree=dict(escapeArtistCheckDc=20),
        ropeAndKnotsAreNotMagical=True,
        useRopeBonus=2,
        cannotAnimateObjectsCarriedOrWornByACreature=True)])
    spell('erase', [dict(
        operation='erase', applicationMode='adjudicate',
        removes='writings of either magical or mundane nature, from a scroll '
                'or from one or two pages of paper, parchment, or similar '
                'surfaces',
        canRemove=['explosive runes', 'glyph of warding', 'sepia snake sigil',
                   'arcane mark'],
        cannotRemove=['illusory script', 'symbol spells'],
        nonmagicalWriting=dict(
            automaticallyErased=dict(ifYouTouchIt=True,
                                     noOneElseIsHoldingIt=True),
            otherwise=dict(chanceOfErasing='90%')),
        magicalWriting=dict(mustBeTouchedToBeErased=True,
                            casterLevelCheck=dict(formula='1d20 + caster level',
                                                  dc=15,
                                                  natural1Or2AlwaysFails=True),
                            failingOn=['explosive runes', 'glyph of warding',
                                       'sepia snake sigil'],
                            failureActivatesThatWritingInstead=True),
        savingThrowSeeText=True, proseDefinesNoSavingThrow=True)])
    spell('fabricate', [dict(
        operation='fabricate', applicationMode='adjudicate',
        converts='material of one sort into a product that is of the same '
                 'material',
        cannot=dict(createCreaturesOrMagicItems=True,
                    transmuteCreaturesOrMagicItems=True),
        qualityCommensurateWithTheMaterialUsed=True,
        minerals=dict(cubicFtPerLevel=1, insteadOfCubicFtPerLevel=10),
        craftsmanship=dict(highDegreeRequiresAnAppropriateCraftCheck=True),
        castingTime='1 round per 10 cu. ft. (or 1 cu. ft. of mineral) of '
                    'material affected',
        material='the original material, costing the same as the raw '
                 'materials required to craft the item')])
    spell('knock', [dict(
        operation='knock', applicationMode='adjudicate',
        opens=dict(stuck=True, barred=True, locked=True, held=True,
                   arcaneLocked=True,
                   secretDoors=True,
                   lockedOrTrickOpeningBoxesOrChests=True,
                   loosensWeldsShacklesOrChains=dict(
                       providedTheyServeToHoldClosuresShut=True)),
        arcaneLockedDoor=dict(doesNotRemoveTheLock=True,
                              suspendsItsFunctioningFor='10 minutes'),
        inAllOtherCases=dict(doesNotRelockOrRestickOnItsOwn=True),
        doesNot=dict(raiseBarredGatesOrSimilarImpediments=True,
                     affectRopesVinesAndTheLike=True),
        limitedByTheArea=True,
        undoesUpToTwoMeansOfPreventingEgressPerCasting=True)])
    spell('mage-hand', [dict(
        operation='mage-hand', applicationMode='adjudicate',
        targetRange='one nonmagical, unattended object weighing up to 5 lb.',
        pointYourFingerAndLift=True, moveItAtWillFromADistance=True,
        propel=dict(action='move action', upToFt=15, anyDirection=True),
        spellEndsIfTheDistanceEverExceedsTheSpellsRange=True)],
        duration={'kind': 'concentration'})
    spell('make-whole', [dict(
        operation='make-whole', applicationMode='adjudicate',
        completelyRepairs=dict(anySubstance=True, multipleBreaks=True,
                               asStrongAsNew=True),
        sharedMendingIntroNote='the printed block repeats the mending prose '
                               '(small breaks, one-break welds, rejoined '
                               'ceramic/wood/leather) before the override '
                               'paragraph \u2014 the override is make '
                               'whole\'s operative text',
        doesNotRestoreTheMagicalAbilitiesOfABrokenMagicItem=True,
        cannotMendBrokenMagicRodsStaffsOrWands=True,
        doesNotRepairItems=dict(warped=True, burned=True, disintegrated=True,
                                groundToPowder=True, melted=True,
                                vaporized=True),
        doesNotAffectCreaturesIncludingConstructs=True,
        targetRange='one object of up to 10 cu. ft./level',
        saveType='will', saveMode='negates', harmless=True,
        saveAppliesToObjects=True, spellResistance=True)])
    spell('mending', [dict(
        operation='mending', applicationMode='adjudicate',
        repairsSmallBreaksOrTears=True,
        doesNotRepairWarps=dict(suchAsMightBeCausedByAWarpWoodSpell=True),
        weldsBrokenMetallicObjects=dict(
            examples=['a ring', 'a chain link', 'a medallion',
                      'a slender dagger'],
            providingButOneBreakExists=True),
        ceramicOrWoodenObjectsWithMultipleBreaks=dict(
            invisiblyRejoined=True, asStrongAsNew=True),
        leatherHoleCompletelyHealedOver=True,
        canRepairAMagicItem=dict(butTheItemsMagicalAbilitiesAreNotRestored=True),
        cannot=dict(mendBrokenMagicRodsStaffsOrWands=True,
                    affectCreaturesIncludingConstructs=True),
        targetRange='one object of up to 1 lb.',
        saveType='will', saveMode='negates', harmless=True,
        saveAppliesToObjects=True, spellResistance=True)])
    spell('message', [dict(
        operation='message', applicationMode='adjudicate',
        whisperMessagesAndReceiveWhisperedReplies=True,
        littleChanceOfBeingOverheard=True,
        pointYourFingerAtEachCreatureYouWantToReceiveTheMessage=True,
        audibleToAllTargetedCreaturesInRange=True,
        blockedBy=['magical silence', '1 foot of stone',
                   '1 inch of common metal (or a thin sheet of lead)',
                   '3 feet of wood or dirt'],
        needNotTravelInAStraightLine=dict(
            circumventsABarrierIfThereIsAnOpenPath=True,
            pathsEntireLengthLiesWithinTheSpellsRange=True),
        recipientsCanWhisperAReply=True,
        transmitsSoundNotMeaning=True, doesntTranscendLanguageBarriers=True,
        mustMouthTheWordsAndWhisper=dict(
            observersMayReadYourLips=True),
        focus='a short piece of copper wire')])
    spell('open-close', [dict(
        operation='open-close', applicationMode='adjudicate',
        opensOrCloses=dict(yourChoice=True,
                           things=['a door', 'a chest', 'a box', 'a window',
                                   'a bag', 'a pouch', 'a bottle', 'a barrel',
                                   'other containers']),
        failsIfAnythingResists=dict(examples=['a bar on a door',
                                              'a lock on a chest']),
        weightLimitPounds=30,
        enormousCreatureSizedObjectsMayBeBeyondItsAbility=True,
        focus='a brass key',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('rope-trick', [dict(
        operation='rope-trick', applicationMode='adjudicate',
        rope='one touched piece of rope from 5 ft. to 30 ft. long',
        oneEndRisesUntilTheRopeHangsPerpendicular=True,
        upperEndFastenedTo=dict(
            anExtradimensionalSpace=True,
            outsideTheMultiverseOfExtradimensionalSpaces=True),
        creaturesHidden=True,
        beyondTheReachOfSpellsIncludingDivinations=dict(
            unlessThoseSpellsWorkAcrossPlanes=True),
        spaceHolds=dict(upToEightCreaturesOfAnySize=True,
                        aPulledUpRopeCountsAsOneOfTheEight=True),
        ropeSupports=dict(pounds=16000,
                          greaterWeightCanPullTheRopeFree=True),
        spellsCannotBeCastAcrossTheExtradimensionalInterface=True,
        areaEffectsCannotCrossIt=True,
        seeOut=dict(through='a 3-ft.-by-5-ft. window centered on the rope',
                    windowPresentOnTheMaterialPlane=True, invisible=True,
                    evenCreaturesThatCanSeeTheWindowCantSeeThroughIt=True),
        everythingInsideDropsOutWhenTheSpellEnds=True,
        onePersonClimbsAtATime=True,
        reachingANormalPlace=dict(
            possibleIfClimbersDoNotClimbAllTheWayToTheSpace=True),
        hazardNote='it is hazardous to create an extradimensional space '
                   'within an existing extradimensional space, or to take an '
                   'extradimensional space into an existing one',
        material='powdered corn extract and a twisted loop of parchment')])
    spell('sculpt-sound', [dict(
        operation='sculpt-sound', applicationMode='adjudicate',
        changes=dict(createSoundsWhereNoneExist=True, deadenSounds=True,
                     transformSoundsIntoOtherSounds=True),
        allAffectedCreaturesOrObjectsTransmutedInTheSameWay=True,
        onceTheTransmutationIsMadeYouCannotChangeIt=True,
        canChangeQualitiesBut=dict(cannotCreateWordsYouAreUnfamiliarWith=True),
        dramaticallyChangedVoice=dict(
            spellcasterCannotCastVerbalComponentSpells=True),
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('secret-page', [dict(
        operation='secret-page', applicationMode='adjudicate',
        altersAPage=dict(contentsAppearToBeSomethingEntirelyDifferent=True,
                         spellTextCanBeChangedToShowEvenAnotherSpell=True),
        explosiveRunesOrSepiaSnakeSigilCanBeCastUponIt=True,
        comprehendLanguagesAloneCannotRevealTheContents=True,
        reveal=dict(bySpeakingASpecialWord=True,
                    thenPeruseTheActualPage=True,
                    returnItToSecretPageFormAtWill=True,
                    doubleRepetitionOfTheWordRemovesTheSpell=True),
        detectMagic=dict(revealsDimMagicOnly=True,
                         doesNotRevealTheTrueContents=True),
        trueSeeing=dict(revealsThePresenceOfTheHiddenMaterial=True,
                        notTheContentsUnlessCombinedWithComprehendLanguages=True),
        canBeDispelled=True,
        hiddenWritingsDestroyedByAnEraseSpell=True,
        material='powdered herring scales and will-o\'-wisp essence')])
    spell('shrink-item', [dict(
        operation='shrink-item', applicationMode='adjudicate',
        shrinks=dict(oneNonmagicalItemWithinTheSizeLimit=True,
                     toOneSixteenthNormalSizeInEachDimension=True,
                     aboutOneFourThousandthOriginalVolumeAndMass=True,
                     reducesSizeByFourCategories=True),
        optionalClothlikeComposition=True,
        restore=dict(tossingOntoAnySolidSurface=True,
                     wordOfCommandFromTheOriginalCaster=True,
                     endsTheSpell=True),
        evenABurningFireAndItsFuelCanBeShrunk=True,
        permanency=dict(shrunkAndExpandedIndefinitely=True,
                        onlyByTheOriginalCaster=True),
        durationSeeTextNote='one day/level; the see text is the '
                            'restore-ends-spell clause and the permanency '
                            'option',
        targetRange='one touched object of up to 2 cu. ft./level',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)],
        duration={'unit': 'day', 'perCasterLevel': 1})
    spell('whispering-wind', [dict(
        operation='whispering-wind', applicationMode='adjudicate',
        sends='a message or sound on the wind to a designated spot within '
              'range that is familiar to you, provided it can find a way',
        gentleAndUnnoticedAsAZephyrUntilItReachesTheLocation=True,
        deliversWhisperQuietMessage=True,
        deliveredRegardlessOfWhetherAnyoneIsPresent=True,
        theWindThenDissipates=True,
        payload=dict(upToTwentyFiveWords=True,
                     otherSoundsFor=dict(rounds=1),
                     orAMereFaintStirringOfTheAir=True),
        speed=dict(asSlowAs='1 mile per hour',
                   asQuicklyAs='1 mile per 10 minutes'),
        atTheObjective=dict(swirlsAndRemainsUntilTheMessageIsDelivered=True),
        cannot=dict(speakVerbalComponents=True, useCommandWords=True,
                    activateMagicalEffects=True),
        area='a 10-ft.-radius spread')],
        duration={'unit': 'hour', 'perCasterLevel': 1, 'noMoreThan': True,
                  'untilDischarged': 'the destination is reached'})
    # The stone/earth/metal family: the terrain reshapers (soften earth and
    # stone, move earth), the transmute trio with its mud-to-rock /
    # rock-to-mud counters, the metal-bane pair (chill metal / heat metal
    # with their seven-round ladders), the wood-shaping stone twin, and the
    # targeted destroyers (rusting grasp, repel wood's wave, passwall,
    # reverse gravity, stone to flesh's petrification cure, awaken).
    # Canon: SPELLBOOK.txt.
    spell('awaken', [dict(
        operation='awaken', applicationMode='adjudicate',
        cast=dict(castingTime='24 hours',
                  willSaveToSucceed=dict(dcFormula='10 + HD',
                                         animalUsesCurrentHd=True,
                                         treeUsesAwakenedHd=True,
                                         target='Will negates (object)')),
        awakenedIsFriendlyTowardYou=True,
        noSpecialEmpathyOrConnection=dict(
            servesYouInSpecificTasksIfYouCommunicateYourDesires=True),
        awakenedTree=dict(characteristicsAsIfAnAnimatedObject=True,
                          gainsThePlantType=True,
                          intWisCha='each 3d6',
                          gainsAbilityToMoveLimbsRootsVinesCreepers=True,
                          sensesSimilarToAHumans=True),
        awakenedAnimal=dict(int='3d6', cha='+1d3', hd='+2',
                            typeBecomes='magical beast (augmented animal)',
                            cantServeAs=dict(animalCompanion=True,
                                             familiar=True,
                                             specialMount=True)),
        languages=dict(oneLanguageYouKnow=True,
                       plusOneAdditionalLanguagePerPointOfIntelligenceBonus=True),
        xpCost=250)])
    spell('chill-metal', [dict(
        operation='temperature-metal', applicationMode='adjudicate',
        damageType='cold', metal='extremely cold',
        saves=dict(unattendedNonmagicalMetal=None,
                   magicalMetal=dict(allowedASave=True),
                   itemInACreaturesPossession=dict(
                       usesTheCreaturesSaveBonusUnlessItsOwnIsHigher=True)),
        creatureDamage=dict(full=dict(ifItsArmorIsAffected=True,
                                      orMetalWeighingOneFifthOfItsWeight=True),
                            minimum='1 or 2 points',
                            minimumWhen=dict(notWearingMetalArmor=True,
                                             carriedMetalUnderOneFifthWeight=True)),
        roundLadder=[
            dict(round=1, temperature='cold', damage=None),
            dict(round=2, temperature='icy', damage='1d4'),
            dict(round='3–5', temperature='freezing', damage='2d4'),
            dict(round=6, temperature='icy', damage='1d4'),
            dict(round=7, temperature='cold', damage=None)],
        heatNegatesOnAPointForPointBasis=dict(viceVersa=True),
        underwater=dict(dealsNoDamage=True,
                        iceImmediatelyForms=dict(moreBuoyant=True)),
        countersAndDispels=['heat-metal'],
        targetRange='metal equipment of one creature per two levels, no two '
                    'of which can be more than 30 ft. apart; or 25 lb. of '
                    'metal/level, none of which can be more than 30 ft. away '
                    'from any of the rest',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)],
        duration={'unit': 'round', 'amount': 7})
    spell('heat-metal', [dict(
        operation='temperature-metal', applicationMode='adjudicate',
        damageType='fire', metal='extremely warm',
        saves=dict(unattendedNonmagicalMetal=None,
                   magicalMetal=dict(allowedASave=True),
                   itemInACreaturesPossession=dict(
                       usesTheCreaturesSaveBonusUnlessItsOwnIsHigher=True)),
        creatureDamage=dict(full=dict(ifItsArmorIsAffected=True,
                                      orMetalWeighingOneFifthOfItsWeight=True),
                            minimum='1 or 2 points',
                            minimumWhen=dict(notWearingMetalArmor=True,
                                             carriedMetalUnderOneFifthWeight=True)),
        roundLadder=[
            dict(round=1, temperature='warm', damage=None),
            dict(round=2, temperature='hot', damage='1d4'),
            dict(round='3–5', temperature='searing', damage='2d4'),
            dict(round=6, temperature='hot', damage='1d4'),
            dict(round=7, temperature='warm', damage=None)],
        coldNegatesOnAPointForPointBasis=dict(viceVersa=True),
        underwater=dict(dealsHalfDamage=True,
                        boilsTheSurroundingWater=True),
        countersAndDispels=['chill-metal'],
        targetRange='metal equipment of one creature per two levels, no two '
                    'of which can be more than 30 ft. apart; or 25 lb. of '
                    'metal/level, all of which must be within a 30-ft. circle',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)],
        duration={'unit': 'round', 'amount': 7})
    spell('move-earth', [dict(
        operation='move-earth', applicationMode='adjudicate',
        moves='dirt (clay, loam, sand)',
        effects=dict(collapsingEmbankments=True, movingHillocks=True,
                     shiftingDunes=True),
        rockFormationsCanBeCollapsedOrMoved=False,
        castingTime=dict(per='every 150-foot square up to 10 feet deep',
                         minutes=10, maximum=dict(area='750 ft. by 750 ft.',
                                                  takes='4 hours and 10 minutes')),
        doesNotViolentlyBreakTheSurface=dict(
            wavelikeCrestsAndTroughs=True,
            earthReactsWithGlacierlikeFluidity=True,
            treesStructuresRockFormationsMostlyUnaffectedExceptElevation=True),
        cannotBeUsedForTunneling=True,
        generallyTooSlowToTrapOrBuryCreatures=True,
        primaryUse='digging or filling moats or adjusting terrain contours '
                   'before a battle',
        noEffectOnEarthCreatures=True,
        material='a mixture of soils (clay, loam, and sand) in a small bag, '
                 'and an iron blade')])
    spell('passwall', [dict(
        operation='passwall', applicationMode='adjudicate',
        passageThrough=['wooden', 'plaster', 'stone walls'],
        notThrough=['metal or other harder materials'],
        depth=dict(baseFt=10,
                   plusPerThreeLevelsAbove9thFt=5,
                   examples=['15 feet at 12th', '20 feet at 15th'],
                   maximumFt=25),
        thickerThanThePassage=dict(aNicheOrShortTunnelOnly=True,
                                   severalCastingsFormAContinuingPassage=True),
        whenItEnds=dict(creaturesEjected=dict(
            naturalExpiry='out the nearest exit',
            dispelledOrDismissed='out the far exit if there is one, or out '
                                 'the sole exit if there is only one')),
        effect='a 5-ft. by 8-ft. opening, 10 ft. deep plus 5 ft. deep per '
               'three additional levels',
        material='a pinch of sesame seeds')])
    spell('repel-wood', [dict(
        operation='repel-wood', applicationMode='adjudicate',
        wavesPushAllWoodenObjectsInThePathAwayFromYou=True,
        fixed=dict(largerThan3InchesDiameterNotAffected=True,
                   threeInchesOrSmaller=dict(splinterAndBreak=True,
                                             piecesMoveWithTheWave=True)),
        looseObjectsAreAffected=True,
        repelledRate='40 feet per round',
        dragged=dict(shieldsSpearsShaftsHaftsArrowsBolts=True,
                     carryingCreatureCanLetGo=True,
                     shieldCanBeLoosed=dict(action='move action',
                                            drop='free action')),
        plantedSpearSplinters=True,
        evenMagicItemsWithWoodenSectionsAreRepelled=dict(
            antimagicFieldBlocksTheEffects=True),
        pathSetAtCasting=dict(youMayThenDoOtherThingsOrGoElsewhere=True))],
        duration={'unit': 'minute', 'perCasterLevel': 1})
    spell('reverse-gravity', [dict(
        operation='reverse-gravity', applicationMode='adjudicate',
        reversesGravityInAnArea=True,
        allUnattachedObjectsAndCreatures=dict(
            fallUpward=True, reachTheTopIn='1 round'),
        strikingSomethingSolid=dict(
            strikeItAsDuringANormalDownwardFall=True),
        reachingTheTopWithoutStriking=dict(
            remainsThereOscillatingSlightlyUntilTheSpellEnds=True),
        atTheEndOfTheDuration=dict(fallDownward=True),
        reflex=dict(save=dict(type='reflex'),
                    toSecureItselfWhenTheSpellStrikes=True,
                    requiresSomethingToHoldOnto=True),
        creaturesWhoCanFlyOrLevitate=dict(keepThemselvesFromFalling=True),
        area='up to one 10-ft. cube per two levels (S)',
        material='a lodestone and iron filings')])
    spell('rusting-grasp', [dict(
        operation='rusting-grasp', applicationMode='adjudicate',
        touchDestroys=dict(anyIronOrIronAlloyItem=True,
                           becomesRustedPittedAndWorthless=True),
        oversizedItems=dict(aThreeFtRadiusVolumeOfTheMetalIsRusted=True),
        magicItemsMadeOfMetalAreImmune=True,
        inCombat=dict(viaASuccessfulMeleeTouchAttack=True,
                      destroys='1d6 points of Armor Class gained from metal '
                               'armor (to the maximum amount of protection '
                               'the armor offered)'),
        opponentsWeapons=dict(moreDifficultToGrasp=True,
                              requiresAMeleeTouchAttackAgainstTheWeapon=True,
                              aMetalWeaponThatIsHitIsDestroyed=True,
                              provokesAnAttackOfOpportunity=True,
                              youMustTouchTheWeaponNotTheOtherWayAround=True),
        ferrousCreature=dict(damage='3d6 +1 per caster level (maximum +15)',
                             per='successful attack'),
        durationSeeTextNote='the spell lasts 1 round per level with one '
                            'melee touch attack per round; the touch-based '
                            'item destruction is instantaneous',
        targetRange='one nonmagical ferrous object (or the volume of the '
                    'object within 3 ft. of the touched point) or one '
                    'ferrous creature')],
        duration=False)
    spell('soften-earth-and-stone', [dict(
        operation='soften-earth-and-stone', applicationMode='adjudicate',
        softens='all natural, undressed earth or stone in the spell\'s area',
        wetEarthBecomesThickMud=True, dryEarthBecomesLooseSandOrDirt=True,
        stoneBecomesSoftClay=dict(easilyMoldedOrChopped=True),
        depthFt='1 to 4, depending on the toughness or resilience of the '
                'ground at that spot',
        cannot=dict(affectMagicalEnchantedDressedOrWorkedStone=True,
                    affectEarthOrStoneCreatures=True),
        creatureInMud=dict(
            reflex=dict(save=dict(type='reflex')),
            onFail=dict(caughtFor='1d2 rounds', unableTo=dict(move=True,
                                                             attack=True,
                                                             castSpells=True)),
            onSuccess=dict(moveThroughAtHalfSpeed=True,
                           cantRunOrCharge=True)),
        looseDirt=dict(allCreaturesMoveAtOnlyHalfSpeed=True,
                       cantRunOrCharge=True),
        stoneIntoClay=dict(doesNotHinderMovement=True,
                           allowsCuttingShapingExcavation=True),
        cavernCeilingsAndVerticalSurfaces=dict(
           CanBeAffected=True,
            usuallyCausesAModerateCollapseOrLandslide=True),
        manufacturedStructures=dict(
            moderateDamageBySofteningTheGroundBeneath=True,
            mostWellBuiltStructuresOnlyDamagedNotDestroyed=True),
        area='10-ft. square/level; see text')])
    spell('stone-shape', [dict(
        operation='stone-shape', applicationMode='adjudicate',
        formOneExistingPieceOfStoneIntoAnyShape=True,
        crudeCoffersDoorsAndSoForthPossible=dict(fineDetailIsntPossible=True),
        chanceAnyShapeIncludingMovingPartsSimplyDoesntWork='30%',
        targetRange='stone or stone object touched, up to 10 cu. ft. + '
                    '1 cu. ft./level',
        material='soft clay, worked into roughly the desired shape and '
                 'touched to the stone while the verbal component is uttered')])
    spell('stone-to-flesh', [dict(
        operation='stone-to-flesh', applicationMode='adjudicate',
        restores=dict(aPetrifiedCreatureToItsNormalState=True,
                      lifeAndGoods=True,
                      anyPetrifiedCreatureRegardlessOfSize=True),
        survival=dict(save=dict(type='fortitude', dc=15)),
        alsoConverts=dict(aMassOfStoneIntoAFleshySubstance=True,
                          fleshIsInertAndLackingLife=dict(
                              unlessALifeForceOrMagicalEnergyIsAvailable=True),
                          example='a stone golem becomes a flesh golem; an '
                                  'ordinary statue becomes a corpse'),
        affectedVolume=dict(cylinder='1 foot to 3 feet in diameter, up to '
                                     '10 feet long',
                            orThatCylinderWithinALargerMassOfStone=True),
        material='a pinch of earth and a drop of blood',
        saveType='fortitude', saveMode='negates',
        saveAppliesToObjects=True, spellResistance=True)])
    spell('transmute-metal-to-wood', [dict(
        operation='transmute-metal-to-wood', applicationMode='adjudicate',
        changesAllMetalObjectsWithinItsAreaToWood=True,
        carriedObjectsAffected=dict(weapons=True, armor=True, other=True),
        magicObjects=dict(spellResistance='20 + its caster level'),
        artifactsCannotBeTransmuted=True,
        convertedWeapons=dict(attackAndDamagePenalty=-2,
                              splinterAndBreakOnNaturalRoll=[1, 2]),
        convertedArmor=dict(armorBonusReducedBy=2,
                            losesAnotherPointWhenStruckWithNaturalRoll=[19, 20]),
        restoration='only limited wish, miracle, wish, or similar magic',
        area='all metal objects within a 40-ft.-radius burst',
        spellResistance=True)])
    spell('transmute-mud-to-rock', [dict(
        operation='transmute-mud-to-rock', applicationMode='adjudicate',
        transforms='normal mud or quicksand of any depth into soft stone '
                   '(sandstone or a similar mineral)',
        durationNote='permanent',
        creaturesInMud=dict(reflex=dict(save=dict(type='reflex'),
                                        toEscapeBeforeTheAreaIsHardened=True)),
        countersAndDispels=['transmute-rock-to-mud'],
        area='up to two 10-ft. cubes/level (S)',
        material='sand, lime, and water')])
    spell('transmute-rock-to-mud', [dict(
        operation='transmute-rock-to-mud', applicationMode='adjudicate',
        turns='natural, uncut or unworked rock of any sort into an equal '
              'volume of mud',
        magicalStoneNotAffected=True,
        mudDepthLimitFt=10,
        creatureSinking=dict(unableToLevitateFlyOrFreeItself=dict(
            sinksUntil='hip- or chest-deep',
            speedReducedToFt=5,
            attackRollAndAcPenalty=-2)),
        brushThrownAtop=dict(supportsCreaturesAbleToClimOnTop=True),
        bottomWalkers=dict(wadeAtSpeedFt=5),
        castOnACavernOrTunnelCeiling=dict(
            mudFallsToTheFloorInAPool=dict(depthFt=5),
            fallingMudAndCaveIn=dict(damage='8d6 bludgeoning',
                                     halfOnReflex=dict(
                                         save=dict(type='reflex',
                                                   mode='half')))),
        workedStone=dict(generallyImmune=dict(castlesAndLargeStoneBuildings=True,
                                              cantAffectWorkedStone=True,
                                              doesntReachFoundations=True),
                         smallBuildings=dict(foundationsShallowEnoughToBeDamagedOrPartiallyToppled=True)),
        mudRemainsUntil=dict(dispelMagic=True, transmuteMudToRock=True,
                             notNecessarilyItsForm=True),
        evaporationTurnsTheMudToNormalDirtOverDays=dict(
            dependsOnExposureToSunWindAndNormalDrainage=True),
        area='up to two 10-ft. cubes/level (S)',
        material='clay and water')])
    # The Transmutation misc tail: the creation/consumption pair (bless
    # water, purify food and drink), the elemental-control quartet (water,
    # weather, winds), the weapon rites (corrupt, disrupting, flame arrow,
    # magic stone), the death-and-undeath pair (disintegrate, temporal
    # stasis, reincarnate), the wizard's spell-slot utilities (mordenkainen's
    # lucubration, rary's mnemonic enhancer), the trap (snare), and the
    # force-trio workhorse (telekinesis). Canon: SPELLBOOK.txt.
    spell('bless-water', [dict(
        operation='bless-water', applicationMode='adjudicate',
        imbues='a flask (1 pint) of water with positive energy',
        turnsItIntoHolyWater=True,
        material='5 pounds of powdered silver (worth 25 gp)',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('control-water', [dict(
        operation='control-water', applicationMode='adjudicate',
        versions=dict(
            lowerWater=dict(
                reducesDepthBy='as much as 2 feet per caster level (to a '
                               'minimum depth of 1 inch)',
                depression=dict(sidesUpTo='caster level x 10 feet long',
                                squarish=True),
                extremelyLargeDeepBodiesOfWater=dict(
                    createsAWhirlpool=dict(sweepsShipsAndSimilarCraftDownward=True,
                                           putsThemAtRisk=True,
                                           unableToLeaveByNormalMovement=dict(
                                               forTheDuration=True))),
                onWaterElementalsAndOtherWaterBasedCreatures=dict(
                    actsAs='slow', save=dict(type='will', mode='negates')),
                noEffectOnOtherCreatures=True),
            raiseWater=dict(
                risesInHeight=dict(justAsLowerWaterCausesItToLower=True),
                boatsRaised=dict(slideDownTheSidesOfTheHump=True),
                ifTheAreaIncludesRiverbanksBeachOrOtherLand=dict(
                    waterCanSpillOverOntoDryLand=True))),
        eitherVersion=dict(reduceOneHorizontalDimensionByHalf=dict(
            doubleTheOtherHorizontalDimension=True)),
        material=dict(raiseWater='a drop of water', lowerWater='a pinch of dust'),
        area='water in a volume of 10 ft./level by 10 ft./level by 2 '
             'ft./level (S)')])
    spell('control-weather', [dict(
        operation='control-weather', applicationMode='adjudicate',
        casting=dict(tenMinutesToCast=True,
                     additionalTenMinutesForEffectsToManifest=True),
        weatherAppropriateToTheClimateAndSeason=True,
        seasonTable=[
            dict(season='Spring',
                 possible=['tornado', 'thunderstorm', 'sleet storm',
                           'hot weather']),
            dict(season='Summer',
                 possible=['torrential rain', 'heat wave', 'hailstorm']),
            dict(season='Autumn',
                 possible=['hot or cold weather', 'fog', 'sleet']),
            dict(season='Winter',
                 possible=['frigid cold', 'blizzard', 'thaw']),
            dict(season='Late winter',
                 possible=['hurricane-force winds',
                           'early spring (coastal area)'])],
        youControl=dict(generalTendencies=True,
                        suchAsWindDirectionAndIntensity=True),
        cannotControl=dict(specificApplications=dict(
            example='where lightning strikes, or the exact path of a '
                    'tornado')),
        selectedCondition=dict(assumesIt=dict(minutesLater=10,
                                              changingGraduallyNotAbruptly=True)),
        continuesAsYouLeftIt=dict(forTheDuration=True,
                                  orUntilAStandardActionDesignates=dict(
                                      newWeather=dict(fullyManifestsTenMinutesLater=True))),
        contradictoryConditionsNotPossibleSimultaneously=True,
        canDoAwayWithAtmosphericPhenomena=dict(naturallyOccurringOrOtherwise=True,
                                               asWellAsCreateThem=True),
        druidCasting=dict(doublesTheDuration=True,
                          affectsACircleWith='a 3-mile radius'),
        durationSeeTextNote='4d12 hours; the see text covers the standard-'
                            'action redesignation and the druid doubling',
        area='2-mile-radius circle, centered on you; see text')],
        duration={'unit': 'hour', 'amount': '4d12'})
    spell('control-winds', [dict(
        operation='control-winds', applicationMode='adjudicate',
        alterWindForce=dict(certainDirectionOrManner=True,
                            increaseStrength=True, decreaseStrength=True),
        newWindPersists=dict(untilTheSpellEnds=True,
                             alteringYourHandiwork=dict(requiresConcentration=True)),
        eye=dict(calmsUpTo='80 feet in diameter', atTheCenter=True),
        mayLimitTheAreaTo=dict(anyCylindricalAreaLessThanTheFullLimit=True),
        windPatterns=dict(
            downdraft='blows from the center outward in equal strength in '
                      'all directions',
            updraft='blows from the outer edges in toward the center in '
                    'equal strength from all directions, veering upward '
                    'before impinging on the eye in the center',
            rotation='causes the winds to circle the center in clockwise or '
                     'counterclockwise fashion',
            blast='simply causes the winds to blow in one direction across '
                  'the entire area from one side to the other'),
        windStrength=dict(increaseOrDecrease=dict(
            per='every three caster levels', levels=1)),
        eachRoundOnYourTurn=dict(
            creaturesInTheWind=dict(fortitude=dict(save=dict(type='fortitude',
                                                             mode='negates')),
                                    orSuffer=dict(theWindyAreaEffect=True))),
        windEffects=[
            dict(wind='strong', mph='21+', effect='makes sailing difficult'),
            dict(wind='severe', mph='31+',
                 effect='causes minor ship and building damage'),
            dict(wind='windstorm', mph='51+',
                 effect='drives most flying creatures from the skies, '
                        'uproots small trees, knocks down light wooden '
                        'structures, tears off roofs, and endangers ships'),
            dict(wind='hurricane force', mph='75+',
                 effect='destroys wooden buildings, sometimes uproots even '
                        'large trees, and causes most ships to founder'),
            dict(wind='tornado', mph='175+',
                 effect='destroys all nonfortified buildings and often '
                        'uproots large trees')],
        area='40 ft./level radius cylinder 40 ft. high')])
    spell('corrupt-weapon', [dict(
        operation='corrupt-weapon', applicationMode='adjudicate',
        counterpartOf='bless weapon (the paladin\'s spell)',
        makesAWeaponStrikeTrueAgainstGoodFoes=True,
        treatedAs=dict(aPlus1EnhancementBonus=dict(
            forThePurposeOf=dict(bypassingGoodCreaturesDamageReduction=True,
                                 strikingGoodIncorporealCreatures=True),
            doesntGrantAnActualEnhancementBonus=True)),
        weaponAlsoBecomesEvil=dict(
            bypassesTheDamageReductionOfCertainCreatures=dict(
                particularlyGoodOutsiders=True),
            overridesAndSuppressesAnyOtherAlignmentTheWeaponMightHave=True),
        projectiles=dict(individualArrowsOrBoltsCanBeTransmuted=True,
                         affectedProjectileWeapons=dict(
                             dontConferTheBenefitToTheProjectiles=True)),
        criticalHits=dict(allCriticalHitRollsAgainstGoodFoes=dict(
            automaticallySuccessful=True, everyThreatIsACriticalHit=True),
            doesNotApplyTo=dict(weaponsWithAMagicalEffectRelatedToCriticalHits=dict(
                suchAs=['a keen weapon', 'a vorpal sword']))),
        targetRange='one weapon', saveType=None, saveMode=None,
        spellResistance=False)])
    spell('disintegrate', [dict(
        operation='disintegrate', applicationMode='adjudicate',
        ray='a thin, green ray from your pointing finger',
        requiresASuccessfulRangedTouchAttack=True,
        creatureStruck=dict(damagePerCasterLevel='2d6', maximum='40d6',
                            reducedToZeroOrFewerHitPoints=dict(
                                entirelyDisintegrated=True,
                                leavingBehind='a trace of fine dust',
                                equipmentUnaffected=True)),
        againstAnObject=dict(disintegrates='as much as one 10-ft. cube of '
                                           'nonliving matter',
                             onlyPartOfAnyVeryLargeObjectOrStructure=True,
                             affectsEvenObjectsConstructedEntirelyOfForce=dict(
                                 suchAs=['Bigby\'s forceful hand',
                                         'a wall of force']),
                             doesNotAffectMagicalEffects=dict(
                                 suchAs=['a globe of invulnerability',
                                         'an antimagic field'])),
        successfulFortitudeSave=dict(save=dict(type='fortitude',
                                               mode='partial'),
                                     partial=dict(damage='5d6',
                                                  ifThatReducesToZeroOrFewer=dict(
                                                      entirelyDisintegrated=True))),
        onlyTheFirstCreatureOrObjectStruck=dict(oneTargetPerCasting=True),
        material='a lodestone and a pinch of dust', spellResistance=True)])
    spell('disrupting-weapon', [dict(
        operation='disrupting-weapon', applicationMode='adjudicate',
        makesAMeleeWeaponDeadlyToUndead=True,
        undeadWithHd=dict(equalOrLessThan='your caster level',
                          struckInCombatWithThisWeapon=dict(
                              must=dict(save=dict(type='will', mode='negates')),
                              orBeDestroyedUtterly=True)),
        spellResistanceDoesNotApplyAgainstTheDestructionEffect=True,
        targetRange='one melee weapon', saveType='will', saveMode='negates',
        harmless=True, saveAppliesToObjects=True, spellResistance=True)])
    spell('flame-arrow', [dict(
        operation='flame-arrow', applicationMode='adjudicate',
        turnsAmmunitionIntoFieryProjectiles=dict(
            suchAs=['arrows', 'bolts', 'shuriken', 'stones']),
        eachPiece=dict(extraDamage='1d6 fire', onAnyTargetItHits=True),
        canEasilyIgnite=dict(aFlammableObjectOrStructure=True),
        wontIgniteACreatureItStrikes=True,
        targetRange='fifty projectiles, all of which must be in contact with '
                    'each other at the time of casting',
        material='a drop of oil and a small piece of flint')])
    spell('magic-stone', [dict(
        operation='magic-stone', applicationMode='adjudicate',
        transmutes='as many as three pebbles, which can be no larger than '
                   'sling bullets',
        strikeWithGreatForceWhenThrownOrSlung=True,
        range=dict(hurled=dict(incrementFt=20),
                   slung='treat as sling bullets (range increment 50 feet)'),
        enhancementBonus=dict(attack=1, damage=1),
        userMakesANormalRangedAttack=True,
        eachStoneThatHits=dict(damage='1d6+1',
                               includingTheSpellsEnhancementBonus=True,
                               againstUndead='2d6+2'),
        targetRange='up to three pebbles touched', saveType='will',
        saveMode='negates', harmless=True, saveAppliesToObjects=True,
        spellResistance=True)])
    spell('mordenkainens-lucubration', [dict(
        operation='mordenkainens-lucubration', applicationMode='adjudicate',
        instantlyRecalls=dict(anyOneSpellOfLevelOrLower=5,
                              usedDuring='the past 24 hours',
                              mustHaveBeenActuallyCastDuringThatPeriod=True),
        recalledSpell=dict(storedInYourMind=dict(
            asIfPreparedInTheNormalFashion=True)),
        materialComponents=dict(mustBeProvided=dict(
            recoveredSpellNotUsableUntilAvailable=True)),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])
    spell('purify-food-and-drink', [dict(
        operation='purify-food-and-drink', applicationMode='adjudicate',
        makesPure=dict(spoiled=True, rotten=True, poisonous=True,
                       otherwiseContaminated=True),
        suitableForEatingAndDrinking=True,
        doesNot=dict(preventSubsequentNaturalDecayOrSpoilage=True,
                     affectCreaturesOfAnyType=True,
                     affectMagicPotions=True),
        unholyWaterAndSimilarFoodAndDrinkOfSignificance=dict(
            isSpoiledByThisSpell=True),
        note=dict(waterWeighs='about 8 pounds per gallon',
                  oneCubicFootOfWater=dict(gallons=8, weighs='about 60 pounds')),
        targetRange='1 cu. ft./level of contaminated food and water',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('pyrotechnics', [dict(
        operation='pyrotechnics', applicationMode='adjudicate',
        turnsOneFireSource=dict(upTo='a 20-ft. cube',
                                immediatelyExtinguished=True),
        largerThanA20FtCube=dict(onlyPartlyExtinguished=True),
        magicalFires=dict(notExtinguished=dict(
            fireBasedCreatureSourceTakes='1 point of damage per caster level')),
        fireworks=dict(
            creaturesWithinFt=120, becomeBlindedFor='1d4+1 rounds',
            save=dict(type='will', mode='negates'),
            mustHaveLineOfSightToTheFire=True,
            spellResistanceCanPreventBlindness=True),
        smokeCloud=dict(
            spreads='20 feet in all directions',
            lasts=dict(unit='round', perCasterLevel=1),
            allSightEvenDarkvision=dict(ineffectiveInOrThroughTheCloud=True),
            allWithin=dict(penalties=dict(strength=-4, dexterity=-4),
                           save=dict(type='fortitude', mode='negates')),
            effectsLast='1d4+1 rounds after the cloud dissipates or after '
                        'the creature leaves the area of the cloud',
            spellResistanceDoesNotApply=True))],
        duration=False)
    spell('rarys-mnemonic-enhancer', [dict(
        operation='rarys-mnemonic-enhancer', applicationMode='adjudicate',
        versions=dict(
            prepare=dict(upToThreeAdditionalLevelsOfSpells=True,
                         aCantripCountsAs='1/2 level',
                         youPrepareAndCastTheseSpellsNormally=True),
            retain=dict(anySpellOfLevelOrLower=3,
                        castUpTo='1 round before you started casting the '
                                'mnemonic enhancer',
                        restoresThePreviouslyCastSpellToYourMind=True)),
        inEitherEvent=dict(spellsFadeAfterHours=24, ifNotCast=True),
        material='a piece of string, and ink consisting of squid secretion '
                 'with black dragon\'s blood',
        focus='an ivory plaque of at least 50 gp value',
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])
    spell('reincarnate', [dict(
        operation='reincarnate', applicationMode='adjudicate',
        bringsBack=dict(aDeadCreatureInAnotherBody=True,
                        deathNoMoreThan='one week before the casting',
                        soulMustBe=dict(free=True, willingToReturn=True),
                        unwillingSoul=dict(theSpellDoesNotWork=True),
                        willingSubject=dict(receivesNoSavingThrow=True)),
        newBody=dict(allPhysicalIllsAndAfflictionsRepaired=True,
                     conditionOfTheRemainsNotAFactor=dict(
                         soLongAsSomeSmallPortionStillExists=True,
                         mustHaveBeenPartOfTheBodyAtDeath=True),
                     entirelyNewYoungAdultBody=True,
                     fromNaturalElementsAtHand=True,
                     processTakes='1 hour'),
        recalls=dict(theMajorityOfItsFormerLifeAndForm=True),
        retains=dict(classAbilities=True, feats=True, skillRanks=True),
        unchanged=dict(characterClass=True, baseAttackBonus=True,
                       baseSaveBonuses=True, hitPoints=True),
        abilityScores=dict(strDexConDependOnTheNewBody=True,
                           first=dict(eliminateRacialAdjustments=dict(
                               noLongerOfPreviousRace=True)),
                           then=dict(applyTheTableBelow=True)),
        levelLoss=dict(levelOrHdReducedBy=1,
                       if1stLevel=dict(newConstitutionReducedBy=2),
                       conAtZeroOrLower=dict(cantBeReincarnated=True),
                       cannotBeRepairedByAnyMeans=True),
        multiclassAdvice='if the new scores make the previous class '
                         'difficult, the subject is well advised to become '
                         'a multiclass character',
        humanoidTable=[
            dict(dPercent='1', incarnation='Bugbear', str='+4', dex='+2',
                 con='+2'),
            dict(dPercent='02–13', incarnation='Dwarf', str='+0', dex='+0',
                 con='+2'),
            dict(dPercent='14–25', incarnation='Elf', str='+0', dex='+2',
                 con='–2'),
            dict(dPercent='26', incarnation='Gnoll', str='+4', dex='+0',
                 con='+2'),
            dict(dPercent='27–38', incarnation='Gnome', str='–2', dex='+0',
                 con='+2'),
            dict(dPercent='39–42', incarnation='Goblin', str='–2', dex='+2',
                 con='+0'),
            dict(dPercent='43–52', incarnation='Half-elf', str='+0',
                 dex='+0', con='+0'),
            dict(dPercent='53–62', incarnation='Half-orc', str='+2',
                 dex='+0', con='+0'),
            dict(dPercent='63–74', incarnation='Halfling', str='–2',
                 dex='+2', con='+0'),
            dict(dPercent='75–89', incarnation='Human', str='+0', dex='+0',
                 con='+0'),
            dict(dPercent='90–93', incarnation='Kobold', str='–4', dex='+2',
                 con='–2'),
            dict(dPercent='94', incarnation='Lizardfolk', str='+2',
                 dex='+0', con='+2'),
            dict(dPercent='95–98', incarnation='Orc', str='+4', dex='+0',
                 con='+0'),
            dict(dPercent='99', incarnation='Troglodyte', str='+0',
                 dex='–2', con='+4'),
            dict(dPercent='100', incarnation='Other', str='?', dex='?',
                 con='?')],
        anomalyNote='the TXT table printed positive Con adjustments as bare '
                    'digits (2, 4, 0); the + prefixes restored from '
                    'd20srd.org (Elf \u20132, Kobold \u20132, Gnome \u20132, '
                    'Halfling \u20132 carry their minus signs in the TXT)',
        nonhumanoid=dict(aSimilarTableOfCreaturesOfTheSameType=dict(
            shouldBeCreated=True)),
        gains=dict(allAbilitiesAssociatedWithTheNewForm=dict(
            including=['forms of movement and speeds', 'natural armor',
                       'natural attacks', 'extraordinary abilities']),
            doesntAutomaticallySpeak=dict(theLanguageOfTheNewForm=True)),
        restoration='a wish or a miracle spell can restore the original form',
        cannot=dict(returnedToLife=dict(turnedIntoAnUndeadCreature=True,
                                        killedByADeathEffect=True),
                   reincarnated=dict(constructs=True, elementals=True,
                                     outsiders=True, undeadCreatures=True,
                                     diedOfOldAge=True)),
        material='rare oils and unguents worth a total of at least 1,000 gp, '
                 'spread over the remains',
        harmless=True, spellResistance=True)])
    spell('snare', [dict(
        operation='snare', applicationMode='adjudicate',
        makesASnareFrom=dict(anySuppleVine=True, aThong=True, aRope=True),
        functionsAsAMagicTrap=True,
        blendsWithItsSurroundings=dict(
            searchDc=23, requiresTheTrapfindingAbility=True),
        loop=dict(contrasts=dict(aroundOneOrMoreLimbs=dict(
            ofAnyCreatureSteppingInsideTheCircle=True))),
        ifAStrongSuppleTreeIsNearby=dict(
            fastenedToIt=True,
            treeBendsAndStraightensWhenTriggered=dict(
                damage='1d6', liftsTheCreatureOffTheGroundBy=dict(
                    theTrappedLimbOrLimbs=True))),
        ifNoTree=dict(tightensAroundTheCreature=dict(noDamage=True,
                                                     entangled=True)),
        escape=dict(escapeArtistCheckDc=23, strengthCheckDc=23,
                    action='full-round',
                    aSuccessfulEscape=dict(breaksTheLoop=True,
                                           endsTheSpell=True)),
        snare=dict(armorClass=7, hitPoints=5),
        lasts='until triggered or broken',
        targetRange='a touched nonmagical circle of vine, rope, or thong '
                    'with a 2-ft. diameter + 2 ft./level')],
        duration=False)
    spell('telekinesis', [dict(
        operation='telekinesis', applicationMode='adjudicate',
        sustainedForce=dict(
            weightLimit='25 pounds per caster level (maximum 375 pounds at '
                        '15th level)',
            upToFtPerRound=20,
            creatureCanNegate=dict(
                onAnObjectItPossesses=True,
                via=dict(willSave=True, spellResistance=True),
                save=dict(type='will', mode='negates')),
            lasts=dict(unit='round', perCasterLevel=1),
            endsIf=dict(youCeaseConcentration=True,
                        theObjectIsForcedBeyondRange=True),
            movement=dict(vertical=True, horizontal=True,
                         bothDirections=True),
            manipulateAsIfWithOneHand=dict(
                examples=['a lever or rope can be pulled',
                          'a key can be turned', 'an object rotated'],
                ifTheForceRequiredIsWithinTheWeightLimitation=True,
                untyingSimpleKnots=dict(
                    delicateActivities=dict(requireIntelligenceChecks=True)))),
        combatManeuver=dict(
            oncePerRound=dict(maneuvers=['bull rush', 'disarm',
                                         'grapple (including pin)', 'trip']),
            resolveAsNormalExcept=dict(
                dontProvokeAttacksOfOpportunity=True,
                casterLevelInPlaceOf=dict(
                    baseAttackBonus=dict(
                        forManeuvers=['disarm', 'grapple'])),
                abilityModifier=dict(wizard='Intelligence modifier',
                                     sorcerer='Charisma modifier',
                                     inPlaceOf='Strength or Dexterity'),
                aFailedAttempt=dict(doesntAllowAReactiveAttempt=True)),
            noSaveAllowed=True, spellResistanceAppliesNormally=True,
            lasts=dict(unit='round', perCasterLevel=1),
            endsIfYouCeaseConcentration=True),
        violentThrust=dict(
            spellEnergySpent=dict(inASingleRound=True),
            hurl=dict(oneObjectOrCreaturePerCasterLevel=dict(maximum=15),
                      withinRange=True, allWithinFt=10,
                      towardAnyTargetWithin='10 feet per level of all the '
                                           'objects'),
            totalWeight='up to 25 pounds per caster level (maximum 375 '
                        'pounds at 15th level)',
            attackRolls=dict(onePerCreatureOrObjectThrown=True,
                             using=dict(baseAttackBonus=True,
                                        wizard='Intelligence modifier',
                                        sorcerer='Charisma modifier')),
            damage=dict(weapons='standard damage (with no Strength bonus; '
                                'arrows or bolts deal damage as daggers of '
                                'their size)',
                        otherObjects='1 point per 25 pounds (less dangerous '
                                     'objects) to 1d6 per 25 pounds (hard, '
                                     'dense objects)'),
            creaturesHurled=dict(withinTheWeightCapacity=dict(
                save=dict(type='will', mode='negates'),
                spellResistance=dict(negateTheEffect=True),
                heldPossessions=dict(alsoCanBeTargeted=True)),
                hurledAgainstASolidSurface=dict(
                    damageAsIfFell='10 feet (1d6)'))))],
        duration={'kind': 'concentration'})
    spell('temporal-stasis', [dict(
        operation='temporal-stasis', applicationMode='adjudicate',
        requiresASuccessfulMeleeTouchAttack=True,
        suspendedAnimation=dict(
            timeCeasesToFlow=dict(conditionBecomesFixed=True),
            doesNotGrowOlder=True,
            bodyFunctionsVirtuallyCease=True,
            noForceOrEffectCanHarmIt=True),
        persistsUntil=dict(theMagicIsRemoved=dict(
            suchAs=['a successful dispel magic spell', 'a freedom spell'])),
        material='a powder composed of diamond, emerald, ruby, and sapphire '
                 'dust with a total value of at least 5,000 gp',
        saveType='fortitude', saveMode='negates', spellResistance=True)])
    # The Divination detect family: the alignment quartet on the shared
    # _alignment_detect machinery, the creature-kinds detector with its
    # condition categories, the one-shot poison probe, the scrying
    # countermeasure, and the round-ladder surveyors (secret doors, snares
    # and pits, thoughts, undead). Canon: SPELLBOOK.txt.
    spell('detect-animals-or-plants', [dict(
        operation='kind-detection', applicationMode='adjudicate',
        detects='a particular kind of animal or plant in a cone emanating '
                'out from you in whatever direction you face',
        mustThinkOfAKind=dict(canChangeTheKindEachRound=True),
        studyLadder=[
            dict(round=1, reveals='presence or absence of that kind of '
                                  'animal or plant in the area'),
            dict(round=2, reveals='number of individuals of the specified '
                                  'kind in the area, and the condition of '
                                  'the healthiest specimen'),
            dict(round=3, reveals='the condition and location of each '
                                  'individual present',
                 outOfLineOfSight=dict(directionOnly=True))],
        conditionCategories=dict(
            normal='has at least 90% of full normal hit points, free of '
                   'disease',
            fair='30% to 90% of full normal hit points remaining',
            poor='less than 30% of full normal hit points remaining, '
                 'afflicted with a disease, or suffering from a debilitating '
                 'injury',
            weak='0 or fewer hit points remaining, afflicted with a disease '
                 'in the terminal stage, or crippled'),
        multipleCategories=dict(theSpellIndicatesTheWeakerOfTheTwo=True),
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']))])
    spell('detect-chaos', [_alignment_detect(
        'chaotic creatures, clerics of chaotic deities, chaotic spells, and '
        'chaotic magic items', 'lawful',
        extra=dict(overrideNote='the override paragraph replaces the '
                                'evil-specific detects and vulnerability '
                                'with the chaotic ones; the body text is '
                                'otherwise detect evil\'s verbatim'))],
        duration=None)
    spell('detect-evil', [_alignment_detect(
        'evil creatures, clerics of evil deities, evil spells, and evil '
        'magic items', 'good')])
    spell('detect-good', [_alignment_detect(
        'good creatures, clerics or paladins of good deities, good spells, '
        'and good magic items', 'evil',
        extra=dict(beneficialItemsNote='healing potions, antidotes, and '
                                       'similar beneficial items are not '
                                       'good, and as such this spell does '
                                       'not detect them'))])
    spell('detect-law', [_alignment_detect(
        'lawful creatures, clerics of lawful deities, lawful spells, and '
        'lawful magic items', 'chaotic')])
    spell('detect-magic', [dict(
        operation='magic-detection', applicationMode='adjudicate',
        detects='magical auras',
        studyLadder=[
            dict(round=1, reveals='presence or absence of magical auras'),
            dict(round=2, reveals='number of different magical auras and '
                                  'the power of the most potent aura'),
            dict(round=3, reveals='the strength and location of each aura',
                 inLineOfSight=dict(spellcraftChecks=dict(
                     oneCheckPerAura=True,
                     dc=dict(formula='15 + spell level',
                             nonspellEffect='15 + half caster level',
                             determines='the school of magic involved in '
                                        'each'))))],
        auraPowerTable=[
            dict(spellOrObject='functioning spell (spell level)',
                 faint='3rd or lower', moderate='4th–6th', strong='7th–9th',
                 overwhelming='10th+ (deity-level)'),
            dict(spellOrObject='magic item (caster level)',
                 faint='5th or lower', moderate='6th–11th',
                 strong='12th–20th', overwhelming='21st+ (artifact)')],
        multipleCategories=dict(theSpellIndicatesTheStrongerOfTheTwo=True),
        distortionNote='magical areas, multiple types of magic, or strong '
                       'local magical emanations may distort or conceal '
                       'weaker auras',
        lingeringAura=dict(
            afterItsOriginalSource=dict(spells='dissipates',
                                        magicItems='is destroyed'),
            indicates='an aura strength of dim (even weaker than a faint '
                      'aura)',
            originalStrengthDuration=[
                dict(strength='Faint', duration='1d6 rounds'),
                dict(strength='Moderate', duration='1d6 minutes'),
                dict(strength='Strong', duration='1d6x10 minutes'),
                dict(strength='Overwhelming', duration='1d6 days')]),
        outsidersAndElementals=dict(notMagicalInThemselves=True,
                                    ifSummonedTheConjurationSpellRegisters=True),
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']),
        permanency=True)])
    spell('detect-poison', [dict(
        operation='detect-poison', applicationMode='adjudicate',
        determines=dict(creature=True, object=True, area=True,
                        whether='poisoned or poisonous'),
        exactType=dict(wisdomCheck=dict(dc=20),
                       craftAlchemy=dict(dc=20,
                                         ifTheWisdomCheckFails=True,
                                         orPriorToTheWisdomCheck=True)),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']),
        area='one creature, one object, or a 5-ft. cube')])
    spell('detect-scrying', [dict(
        operation='detect-scrying', applicationMode='adjudicate',
        immediatelyAwareOf=dict(anyAttemptToObserveYou=dict(
            byMeansOf='a divination (scrying) spell or effect')),
        areaRadiatesFromYou=dict(movesAsYouMove=True),
        youKnow=dict(locationOfEveryMagicalSensorWithinTheSpellsArea=True),
        scryingOriginates=dict(within=dict(youAlsoKnowItsLocation=True),
                               outside=dict(opposedCasterLevelChecks=dict(
                                   formula='1d20 + caster level',
                                   against='the scrier',
                                   ifYouAtLeastMatch=dict(
                                       youGet=dict(
                                           aVisualImageOfTheScrier=True,
                                           accurateSenseOf=dict(
                                               direction=True, distance=True)))))),
        material='a small piece of mirror and a miniature brass hearing '
                 'trumpet')])
    spell('detect-secret-doors', [dict(
        operation='portal-detection', applicationMode='adjudicate',
        detects=['secret doors', 'compartments', 'caches'],
        only=dict(passagesDoorsOrOpenings=dict(
            specificallyConstructedToEscapeDetection=True)),
        studyLadder=[
            dict(round=1, reveals='presence or absence of secret doors'),
            dict(round=2, reveals='number of secret doors and the location '
                                  'of each',
                 outOfLineOfSight=dict(directionOnly=True)),
            dict(round='each additional',
                 reveals='the mechanism or trigger for one particular '
                         'secret portal closely examined by you')],
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']))])
    spell('detect-snares-and-pits', [dict(
        operation='hazard-detection', applicationMode='adjudicate',
        detects=dict(simplePits=True, deadfalls=True, snares=True,
                     mechanicalTrapsConstructedOfNaturalMaterials=True),
        doesNotDetect=dict(complexTraps=dict(including='trapdoor traps'),
                           magicTraps=dict(exceptFor='those that operate by '
                                                  'pit, deadfall, or '
                                                  'snaring (see the spell '
                                                  'snare)'),
                           mechanicallyComplexOnes=True,
                           trapsRenderedSafeOrInactive=True),
        naturalHazardsDetected=dict(quicksand='a snare', sinkhole='a pit',
                                    unsafeWallsOfNaturalRock='a deadfall'),
        otherPotentiallyDangerousConditionsNotRevealed=True,
        studyLadder=[
            dict(round=1, reveals='presence or absence of hazards'),
            dict(round=2, reveals='number of hazards and the location of '
                                  'each',
                 outOfLineOfSight=dict(directionOnly=True)),
            dict(round='each additional',
                 reveals='the general type and trigger for one particular '
                         'hazard closely examined by you')],
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']))])
    spell('detect-thoughts', [dict(
        operation='thought-detection', applicationMode='adjudicate',
        detects='surface thoughts',
        studyLadder=[
            dict(round=1, reveals='presence or absence of thoughts (from '
                                  'conscious creatures with Intelligence '
                                  'scores of 1 or higher)'),
            dict(round=2, reveals='number of thinking minds and the '
                                  'Intelligence score of each',
                 overwhelmingMind=dict(
                     ifTheHighestIntelligence=dict(
                         atLeast=26,
                         andAtLeast='10 points higher than your own '
                                    'Intelligence score'),
                     youAreStunnedFor='1 round', theSpellEnds=True),
                 locationLimit=dict(cannotDetermineLocation=dict(
                     ifYouCantSeeTheCreatures=True))),
            dict(round=3, reveals='surface thoughts of any mind in the area',
                 will=dict(save=dict(type='will', mode='negates'),
                           preventsYouFromReadingItsThoughts=True,
                           mustCastDetectThoughtsAgain=dict(
                               forAnotherChance=True)),
                 animalIntelligence=dict(int='1 or 2',
                                         simpleInstinctualThoughts=dict(
                                             youCanPickUp=True)))],
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']),
        arcaneFocus='a copper piece')])
    spell('detect-undead', [dict(
        operation='undead-detection', applicationMode='adjudicate',
        detects='the aura that surrounds undead creatures',
        studyLadder=[
            dict(round=1, reveals='presence or absence of undead auras'),
            dict(round=2, reveals='number of undead auras in the area and '
                                  'the strength of the strongest undead '
                                  'aura present',
                 overwhelmingAuraStun=dict(
                     ifYouAreOf='good',
                     andTheStrongestAurasStrengthIsOverwhelming=True,
                     andTheCreatureHas=dict(hdAtLeast='twice your character '
                                                   'level'),
                     youAreStunnedFor='1 round', theSpellEnds=True)),
            dict(round=3, reveals='the strength and location of each undead '
                                  'aura',
                 outOfLineOfSight=dict(directionOnly=True))],
        auraStrengthTable=[
            dict(hd='1 or lower', strength='Faint'),
            dict(hd='2–4', strength='Moderate'),
            dict(hd='5–10', strength='Strong'),
            dict(hd='11 or higher', strength='Overwhelming')],
        lingeringAura=dict(
            afterItsOriginalSource='is destroyed',
            indicates='an aura strength of dim (even weaker than a faint '
                      'aura)',
            originalStrengthDuration=[
                dict(strength='Faint', duration='1d6 rounds'),
                dict(strength='Moderate', duration='1d6 minutes'),
                dict(strength='Strong', duration='1d6x10 minutes'),
                dict(strength='Overwhelming', duration='1d6 days')]),
        eachRound=dict(turnToANewArea=True),
        penetratesBarriers=dict(
            blockedBy=['1 foot of stone', '1 inch of common metal',
                       'a thin sheet of lead', '3 feet of wood or dirt']),
        material='a bit of earth from a grave')])
    spell('locate-creature', [dict(
        operation='direction-sensing', applicationMode='adjudicate',
        overrideNote='the printed block carries locate object\'s body '
                     'verbatim; the override paragraph is the operative '
                     'text',
        locates='a known or familiar creature',
        youSlowlyTurn=dict(senseWhenFacing=dict(
            theDirectionOfTheCreature=True, providedWithinRange=True)),
        youAlsoKnow=dict(whichDirectionTheCreatureIsMoving=dict(ifAny=True)),
        canLocate=dict(aCreatureOfASpecificKind=True,
                       aSpecificCreatureKnownToYou=True),
        cannot=dict(findACreatureOfACertainType=dict(
            toFindAKind=dict(mustHaveSeenUpClose=dict(
                within30Ft=True, atLeastOnce=True))),
            detectObjects=True),
        blockedBy='running water',
        fooledBy=['mislead', 'nondetection', 'polymorph spells'],
        material='a bit of fur from a bloodhound')])
    spell('locate-object', [dict(
        operation='direction-sensing', applicationMode='adjudicate',
        senses='the direction of a well-known or clearly visualized object',
        generalItems=dict(locateTheNearestOfItsKind=dict(
            ifMoreThanOneIsWithinRange=True)),
        specificItem=dict(requires=dict(aSpecificAndAccurateMentalImage=True,
                                        ifNotCloseEnough=dict(theSpellFails=True))),
        uniqueItems=dict(cannotBeSpecified=dict(unlessYouHaveObserved=dict(
            thatParticularItemFirsthand=True,
            notThroughDivination=True))),
        blockedBy='even a thin sheet of lead',
        creaturesCannotBeFound=True,
        fooledBy='polymorph any object',
        arcaneFocus='a forked twig')])
    # The Divination scry-and-locate family: the sensor spells (arcane eye,
    # clairaudience/clairvoyance, greater scrying's anti-scrier task list),
    # the absolute locators (discern location, find the path), the search
    # enhancer, and the compass cantrip. Canon: SPELLBOOK.txt.
    spell('arcane-eye', [dict(
        operation='scrying-sensor', applicationMode='adjudicate',
        creates='an invisible magical sensor that sends you visual '
                'information',
        createAt=dict(anyPointYouCanSee=True,
                      canThenTravel=dict(outsideYourLineOfSight=True,
                                         withoutHindrance=True)),
        speed=dict(viewingAhead=dict(ftPerRound=30, ftPerMinute=300,
                                     asIf='primarily looking at the floor'),
                   examiningCeilingAndWalls=dict(ftPerRound=10,
                                                 ftPerMinute=100)),
        seesExactlyAsYouWould=dict(ifYouWereThere=True),
        travel=dict(anyDirection=dict(forTheDuration=True),
                    solidBarriersBlock=True,
                    canPassThrough=dict(holeAsSmallAs='1 inch in diameter')),
        cantEnterAnotherPlaneOfExistence=dict(
            evenThrough=dict(aGateOrSimilarMagicalPortal=True)),
        concentration=dict(required=True,
                           ifYouDoNot=dict(theEyeIsInert=dict(
                               untilYouAgainConcentrate=True))),
        material='a bit of bat fur')])
    spell('clairaudience-clairvoyance', [dict(
        operation='scrying-sensor', applicationMode='adjudicate',
        creates=dict(anInvisibleMagicalSensor=dict(
            atASpecificLocation=True,
            enablesYouTo=dict(hearOrSee='your choice',
                              almostAsIfYouWereThere=True))),
        locale=dict(mustBeKnown=dict(aPlaceFamiliarToYouOrAnObviousOne=True),
                    noLineOfSightOrLineOfEffectNeeded=True),
        sensor=dict(doesntMove=True,
                    youCanRotateIt=dict(inAllDirections=True)),
        enhancedSenses=dict(
            unlikeOtherScryingSpells=dict(
                doesNotAllow=dict(magicallyOrSupernaturallyEnhancedSenses=dict(
                    toWorkThroughIt=True)))),
        lighting=dict(magicallyDark=dict(youSeeNothing=True),
                      naturallyPitchBlack=dict(youCanSee=dict(
                          radiusFt=10, around='the center of the spell\'s '
                                              'effect'))),
        planeLimit=dict(onlyOnThePlane=dict(youAreCurrentlyOccupying=True)),
        arcaneFocus='a small horn (for hearing) or a glass eye (for seeing)')])
    spell('discern-location', [dict(
        operation='absolute-location', applicationMode='adjudicate',
        among=dict(theMostPowerfulMeansOfLocating=dict(creatures=True,
                                                       objects=True)),
        nothingShortOf=['a mind blank spell',
                        'the direct intervention of a deity'],
        circumvents=dict(normalMeansOfProtectionFromScryingOrLocation=True),
        reveals=dict(theNameOfTheCreaturesOrObjectsLocation=dict(
            including=['place, name, business name, building name, or the '
                       'like', 'community',
                       'county (or similar political division)', 'country',
                       'continent',
                       'the plane of existence where the target lies'])),
        requirements=dict(toFindACreature=dict(
            mustHaveSeen=dict(theCreature=True),
            orHave=dict(someItemThatOnceBelongedToIt=True)),
            toFindAnObject=dict(mustHaveTouchedIt=dict(atLeastOnce=True))))])
    spell('find-the-path', [dict(
        operation='pathfinding', applicationMode='adjudicate',
        recipient=dict(canFind=dict(theShortestMostDirectPhysicalRoute=dict(
            toASpecifiedDestination=True,
            beIt=dict(theWayInto=True, orOutOf='a locale')))),
        locale=dict(canBe=['outdoors', 'underground',
                           'inside a maze spell'],
                    worksWithRespectTo=dict(locations=True,
                                            notObjects=dict(objectsOrCreaturesAtALocale=True)),
                    mustBeOn=dict(theSamePlane=dict(
                        asYouAreAtTheTimeOfCasting=True))),
        enables=dict(senseTheCorrectDirection=dict(
            thatWillEventuallyLeadTo=dict(itsDestination=True),
            indicating=dict(atAppropriateTimes=dict(
                theExactPathToFollow=dict(orPhysicalActionsToTake=True)))),
            example='the spell enables the subject to sense trip wires or '
                    'the proper word to bypass a glyph of warding'),
        endsWhen=dict(theDestinationIsReached=True,
                      orTheDurationExpires=dict(whicheverComesFirst=True)),
        maze=dict(canRemove=dict(theSubjectAndItsCompanions=dict(
            fromTheEffectOfAMazeSpell=dict(inASingleRound=True)))),
        keyedTo=dict(theRecipient=dict(
            notItsCompanions=True,
            doesNot=dict(predictOrAllowFor=dict(
                theActionsOfCreatures=dict(includingGuardians=True))))),
        focus='a set of divination counters of the sort you favor',
        savingThrow='None or Will negates (harmless)',
        spellResistance=False,
        spellResistanceNote='Yes (harmless) for the touched-creature target')])
    spell('find-traps', [dict(
        operation='find-traps', applicationMode='adjudicate',
        intuitiveInsightInto=dict(theWorkingsOfTraps=True),
        canUse=dict(theSearchSkill=dict(toDetectTraps=dict(
            justAsARogueCan=True))),
        insightBonus=dict(onSearchChecksToFindTraps=True,
                          equal=dict(oneHalfYourCasterLevel=dict(maximum=10)),
                          whileTheSpellIsInEffect=True),
        grants=dict(noAbilityTo=dict(disableTheTrapsYouMayFind=True)),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])
    spell('know-direction', [dict(
        operation='know-direction', applicationMode='adjudicate',
        instantlyKnow=dict(theDirectionOfNorth=dict(
            fromYourCurrentPosition=True)),
        effective=dict(inAnyEnvironment=dict(inWhich='north exists'),
                       mayNotWork=dict(inExtraplanarSettings=True)),
        correctAt=dict(theMomentOfCasting=True),
        youCanGetLostAgain=dict(withinMoments=dict(
            ifYouDontFind=dict(someExternalReferencePoint=dict(
                toHelpYouKeepTrackOfDirection=True)))),
        sourceNote='saving throw and spell resistance are unstated in the '
                   'source (review)')])
    spell('scrying-greater', [dict(
        operation='scrying-sensor', applicationMode='adjudicate',
        seeAndHear=dict(someCreature=dict(mayBeAtAnyDistance=True)),
        subject=dict(will=dict(save=dict(type='will', mode='negates'),
                               onSuccess=dict(theScryingAttemptSimplyFails=True)),
                     otherPlane=dict(saveBonus=5)),
        saveModifiers=dict(knowledge=dict(
            none=dict(modifier=10, note='you must have some sort of '
                                        'connection to a creature you have '
                                        'no knowledge of'),
            secondhand=dict(youHaveHeardOfTheSubject=True, modifier=5),
            firsthand=dict(youHaveMetTheSubject=True, modifier=0),
            familiar=dict(youKnowTheSubjectWell=True, modifier=-5)),
            connection=dict(likenessOrPicture=-2,
                            possessionOrGarment=-4,
                            bodyPartLockOfHairBitOfNailEtc=-10)),
        onFailedSave=dict(seeAndHear=dict(theSubject=True,
                                          immediateSurroundings=dict(
                                              approximately='10 feet in all '
                                                           'directions')),
                          subjectMoves=dict(sensorFollows=dict(
                              speedUpToFt=150))),
        sensorAcuity=dict(fullVisualAcuity=dict(
            includingAnyMagicalEffects=True)),
        spellsThroughSensor=dict(chance=dict(perCasterLevel='5%',
                                             spells=['detect chaos',
                                                     'detect evil',
                                                     'detect good',
                                                     'detect law',
                                                     'detect magic',
                                                     'message'])),
        onSuccessfulSave=dict(cannotAttempt=dict(toScryOnThatSubject=dict(
            againForAtLeast='24 hours'))),
        antiScrierActions=dict(
            eligibility=dict(youAreTheSubject=dict(
                andHave=dict(theScryingSpell=dict(onYourClassSpellList=dict(
                    thoughNeedNotBeAmongYourSpellsKnown=True))))),
            via=dict(casterLevelCheck=dict(
                against='the DCs given',
                add=dict(anyBonusesToYourScryingCasterLevel=True))),
            tasks=dict(learnScryer=dict(
                dc=30,
                determine=dict(intelligenceCheck=dict(dc=20)),
                success=dict(youLearn=dict(name=True, race=True,
                                           location=True))),
                returnScrying=dict(dc=50,
                                   allows=dict(spyOnTheScryingBeing=dict(
                                       asIfYouHadCast='a scrying spell upon '
                                                      'that person',
                                       detectableByYourTarget=dict(
                                           asNormal=True)))),
                breakScrying=dict(
                    dc='opposed caster level check',
                    yourCasterLevelMustBe=dict(atLeast='21st'),
                    onSuccess=dict(theScryingEnds=True,
                                   scryerMayNotTargetYouWith=dict(
                                       aDivinationScryingSpellOrEffect=dict(
                                           lasting='a number of hours equal to '
                                               'your Intelligence modifier '
                                               '(minimum 1)')))))),
        material='the eye of a hawk, an eagle, or a roc, plus nitric acid, '
                 'copper, and zinc',
        foci=dict(wizardSorcererOrBard='a mirror of finely wrought and '
                                       'highly polished silver costing not '
                                       'less than 1,000 gp (at least 2 feet '
                                       'by 4 feet)',
                  cleric='a holy water font costing not less than 100 gp',
                  druid='a natural pool of water'))])
    # The Divination divination-chain family: the yes/no pair, the deity
    # contact, the terrain commune, and the legend pair (vision printed
    # with legend lore's body verbatim plus an override, like the
    # alignment quartet). Canon: SPELLBOOK.txt.
    spell('analyze-dweomer', [dict(
        operation='analyze-dweomer', applicationMode='adjudicate',
        discerns='all spells and magical properties present in a number of '
                 'creatures or objects',
        eachRound=dict(mayExamine=dict(oneCreatureOrObject=dict(
            youCanSee=True),
            action='a free action')),
        magicItem=dict(learn=dict(functions=True,
                                  howToActivate=dict(ifAppropriate=True),
                                  howManyChargesLeft=dict(ifItUsesCharges=True))),
        activeSpells=dict(onObjectOrCreature=dict(learn=dict(eachSpell=True,
                                                             itsEffect=True,
                                                             itsCasterLevel=True))),
        attendedObject=dict(will=dict(save=dict(type='will', mode='negates'),
                                      ifItsHolderSoDesires=True),
                            onSuccess=dict(youLearnNothing=dict(
                                exceptWhatYouCanDiscern=dict(
                                    byLookingAtIt=True))),
                            cannotBeAffected=dict(
                                byAnyOtherAnalyzeDweomerSpells=dict(
                                    forHours='24 hours'))),
        artifactsNotAffected=True,
        focus='a tiny lens of ruby or sapphire set in a small golden loop '
              '(gemstone worth at least 1,500 gp)',
        savingThrow='None or Will negates; see text')])
    spell('arcane-sight', [dict(
        operation='arcane-sight', applicationMode='adjudicate',
        eyesGlowBlue=True,
        seeMagicalAuras=dict(withinFt=120),
        like='detect magic',
        doesntRequireConcentration=True,
        discernsAuraLocationAndPower=dict(moreQuickly=True),
        youKnow=dict(locationAndPowerOf=dict(allMagicalAuras=dict(
            withinYourSight=True))),
        auraPowerDependsOn=dict(spellFunctioningLevel=True,
                                itemCasterLevel=True,
                                asNotedIn='the description of the detect '
                                          'magic spell'),
        spellcraft=dict(inLineOfSight=dict(oneCheckPerAura=True,
                                           dc=dict(formula='15 + spell level',
                                                   nonspellEffect='15 + '
                                                                  'one-half '
                                                                  'caster '
                                                                  'level',
                                                   determines='the school of '
                                                              'magic '
                                                              'involved in '
                                                              'each'))),
        concentrate=dict(onASpecificCreature=dict(
            withinFt=120,
            action='a standard action',
            determine=dict(hasSpellcastingOrSpellLikeAbilities=True,
                           arcaneOrDivine=dict(
                               spellLikeRegisterAsArcane=True),
                           strengthOf=dict(theMostPowerfulSpellOrSpellLikeAbility=dict(
                               theCreatureCurrentlyHasAvailableForUse=True))))),
        permanency=True)])
    spell('arcane-sight-greater', [dict(
        operation='arcane-sight', applicationMode='adjudicate',
        overrideNote='the printed block carries arcane sight\'s body '
                     'verbatim; the override paragraph is the operative '
                     'text',
        automaticallyKnow=dict(whichSpellsOrMagicalEffects=dict(
            areActiveUpon=dict(anyIndividualOrObjectYouSee=True))),
        doesntLetYou=dict(identifyMagicItems=True),
        permanency=False,
        permanencyNote='unlike arcane sight, this spell cannot be made '
                       'permanent')])
    spell('augury', [dict(
        operation='divination-chain', applicationMode='adjudicate',
        tells=dict(whetherAParticularAction=dict(
            willBring=dict(good=dict(orBad=dict(results=dict(
                forYou=dict(inTheImmediateFuture=True))))))),
        baseChance=dict(formula='70% + 1% per caster level', maximum='90%',
                        rollMadeSecretly=True),
        straightforward=dict(successAutomatic=True),
        vague=dict(noChanceOfSuccess=True),
        results=['Weal (if the action will probably bring good results)',
                 'Woe (for bad results)',
                 'Weal and woe (for both)',
                 'Nothing (for actions that don\'t have especially good '
                 'or bad results)'],
        ifTheSpellFails=dict(youGet='the "nothing" result',
                             clericNote=dict(aCleric=dict(
                 whoGetsTheNothingResult=dict(
                     hasNoWayToTell=dict(whetherItWas=dict(
                         consequenceOf='a failed or successful augury')))))),
        foresight=dict(seesIntoTheFuture=dict(onlyAbout='half an hour'),
                       anythingAfter=dict(doesNotAffectTheResult=True),
                       longTermConsequences=dict(
                           mightNotBeTakenIntoAccount=True)),
        repeatedCastings=dict(allByTheSamePersonAboutTheSameTopic=dict(
            useTheSameDiceResult=dict(asTheFirstCasting=True))),
        material='incense worth at least 25 gp',
        focus='a set of marked sticks, bones, or similar tokens of at least '
              '25 gp value')])
    spell('commune', [dict(
        operation='divination-chain', applicationMode='adjudicate',
        contacts='your deity\u2014or agents thereof (a cleric of no '
                 'particular deity contacts a philosophically allied deity)',
        asks=dict(questionsAnsweredBy=dict(aSimpleYesOrNo=True)),
        questions=dict(onePerCasterLevel=True),
        answers=dict(correct=dict(withinTheLimitsOf=dict(
            theEntitysKnowledge=True)),
            unclear=dict(isALegitimateAnswer=dict(
                because=dict(powerfulBeingsOfTheOuterPlanes=dict(
                    notNecessarilyOmniscient=True)))),
            shortPhrase=dict(fiveWordsOrLess=dict(
                given=dict(inCasesWhere=dict(aOneWordAnswer=dict(
                    wouldBeMisleading=dict(orContraryTo=dict(
                        theDeitysInterests=True)))))))),
        atBest=dict(providesInformation=dict(toAidCharacterDecisions=True),
                   entitiesStructureTheirAnswers=dict(
                       toFurtherTheirOwnPurposes=True)),
        spellEndsIf=dict(youLag=True, youDiscussTheAnswers=True,
                         youGoOffToDoAnythingElse=True),
        material='holy (or unholy) water and incense',
        xpCost=100)])
    spell('commune-with-nature', [dict(
        operation='divination-chain', applicationMode='adjudicate',
        attainKnowledgeOf=dict(theSurroundingTerritory=True),
        facts=dict(asManyAs=3, subjects=['the ground or terrain', 'plants',
                                         'minerals', 'bodies of water',
                                         'people',
                                         'general animal population',
                                         'presence of woodland creatures',
                                         'presence of powerful unnatural '
                                         'creatures',
                                         'the general state of the natural '
                                         'setting']),
        radius=dict(outdoorSettings='1 mile per caster level',
                   naturalUndergroundSettings=dict(
                       cavesCavernsAndTheLike=dict(
                           limitedTo='100 feet per caster level'))),
        doesNotFunctionWhere=dict(natureReplacedBy=dict(
            construction=True, settlement=True,
            suchAs=['dungeons', 'towns'])))])
    spell('comprehend-languages', [dict(
        operation='language-comprehension', applicationMode='adjudicate',
        understand=dict(spokenWordsOfCreatures=True),
        read=dict(otherwiseIncomprehensibleWrittenMessages=True),
        mustTouch=dict(theCreatureOrTheWriting=True),
        literalMeaning=dict(doesNotImpart=dict(insightIntoTheMaterial=True)),
        enables=dict(understandOrRead=dict(anUnknownLanguage=True)),
        doesNot=dict(speakOrWrite=dict(it=True)),
        readingRate=dict(onePage=dict(words=250, per='minute')),
        magicalWriting=dict(cannotBeRead=dict(
            thoughTheSpellReveals=dict(thatItIsMagical=True))),
        foiledBy=dict(certainWardingMagic=dict(
            suchAs=['the secret page', 'illusory script spells'])),
        alsoDoesNot=dict(decipherCodes=True,
                         revealMessages=dict(concealedIn=dict(
                             otherwiseNormalText=True))),
        permanency=True,
        material='a pinch of soot and a few grains of salt')])
    spell('contact-other-plane', [dict(
        operation='divination-chain', applicationMode='adjudicate',
        sendsYourMind=dict(toAnotherPlane=dict(
            anElementalPlane=dict(orSomePlaneFartherRemoved=True),
            to=dict(receiveAdviceAndInformation=dict(fromPowersThere=True)))),
        replies=dict(inALanguageYouUnderstand=True,
                     powersResent=dict(suchContact=True),
                     briefAnswers=dict(
                         oneWord=['yes', 'no', 'maybe', 'never',
                                  'irrelevant',
                                  'some other one-word answer'])),
        concentration=dict(required=dict(toAskQuestions=dict(
            rate=dict(onePerRound=True),
            action='a standard action',
            answered=dict(duringTheSameRound=True)))),
        questions=dict(onePer='every two caster levels'),
        distantPlades=dict(note='the farther the plane, the greater the risk '
                                'of Int/Cha decrease but also the greater '
                                'the chance of a true answer'),
        outerPlanes=dict(powerOfTheDeityContacted=dict(
            determines=dict(theEffects=True),
            randomResults=dict(subjectTo=dict(
                personalitiesOfIndividualDeities=True)))),
        rareBlockedBy=dict(anActOf=dict(certainDeitiesOrForces=True)),
        planeTable=[
            dict(plane='Elemental Plane (appropriate)',
                 avoidIntCha='DC 7/1 week', trueAnswer='01–34',
                 dontKnow='35–62', lie='63–83', random='84–100',
                 parenthetical=dict(trueAnswer='01–68', dontKnow='69–75',
                                    lie='76–98', random='99–100')),
            dict(plane='Positive/Negative Energy Plane', avoidIntCha='DC '
                 '8/1 week', trueAnswer='01–39', dontKnow='40–65',
                 lie='66–86', random='87–100'),
            dict(plane='Astral Plane', avoidIntCha='DC 9/1 week',
                 trueAnswer='01–44', dontKnow='45–67', lie='68–88',
                 random='89–100'),
            dict(plane='Outer Plane, demideity', avoidIntCha='DC 10/2 weeks',
                 trueAnswer='01–49', dontKnow='50–70', lie='71–91',
                 random='92–100'),
            dict(plane='Outer Plane, lesser deity', avoidIntCha='DC 12/3 '
                 'weeks', trueAnswer='01–60', dontKnow='61–75', lie='76–95',
                 random='96–100'),
            dict(plane='Outer Plane, intermediate deity', avoidIntCha='DC '
                 '14/4 weeks', trueAnswer='01–73', dontKnow='74–81',
                 lie='82–98', random='99–100'),
            dict(plane='Outer Plane, greater deity', avoidIntCha='DC 16/5 '
                 'weeks', trueAnswer='01–88', dontKnow='89–90', lie='91–99',
                 random='100')],
        avoidDecrease=dict(intelligenceCheck=dict(
            againstThisDc=True),
            onFail=dict(intAndCha=dict(eachFallTo=8,
                                       forTheStatedDuration=True),
                        unableToCastArcaneSpells=True,
                        strikes=dict(asSoonAs=dict(theFirstQuestion=dict(
                            isAsked=True))),
                        noAnswerReceived=True)),
        results=dict(trueAnswer=dict(get='a true, one-word answer',
                                     unanswerableQuestions=dict(
                                         answeredRandomly=True)),
                     dontKnow=dict(theEntity=dict(tellsYou=dict(
                         thatItDoesntKnow=True))),
                     lie=dict(theEntity=dict(intentionallyLies=True)),
                     randomAnswer=dict(theEntity=dict(
                         triesToLie=dict(doesntKnowTheAnswer=dict(
                             makesOneUp=True))))))],
        duration={'kind': 'concentration'})
    spell('discern-lies', [dict(
        operation='discern-lies', applicationMode='adjudicate',
        eachRound=dict(concentrateOn=dict(oneSubject=dict(mustBe=dict(
            withinRange=True))),
                       mayConcentrateOn=dict(aDifferentSubject=True)),
        youKnow=dict(ifTheSubject=dict(
            deliberatelyAndKnowinglySpeaksALie=True,
            via=dict(discerningDisturbances=dict(
                inItsAura=dict(causedByLying=True))))),
        doesNot=dict(revealTheTruth=True,
                     uncoverUnintentionalInaccuracies=True,
                     necessarilyRevealEvasions=True),
        saveType='will', saveMode='negates', spellResistance=False)])
    spell('divination', [dict(
        operation='divination-chain', applicationMode='adjudicate',
        like='augury but more powerful',
        provides=dict(aUsefulPieceOfAdvice=dict(inReplyTo=dict(
            aQuestion=dict(concerning=dict(aSpecificGoalEventOrActivity=dict(
                thatIsToOccur=dict(within='one week'))))))),
        adviceForm=dict(asSimpleAs=dict(aShortPhrase=True),
                        orAs=dict(aCrypticRhymeOrOmen=True)),
        conditions=dict(mayChange=dict(
            ifYourPartyDoesntActOnTheInformation=dict(
                theInformation=dict(noLongerUseful=True)))),
        baseChance=dict(formula='70% + 1% per caster level', maximum='90%'),
        ifTheDiceRollFails=dict(youKnow=dict(theSpellFailed=True),
                                unless=dict(specificMagic=dict(
                                    yieldingFalseInformation=dict(
                                        isAtWork=True)))),
        repeatedCastings=dict(asWithAugury=dict(
            multipleAboutTheSameTopicByTheSameCaster=dict(
                useTheSameDiceResult=dict(asTheFirstDivinationSpell=True),
                yielding=dict(theSameAnswer=dict(eachTime=True))))),
        material='incense and a sacrificial offering appropriate to your '
                 'religion, together worth at least 25 gp')])
    spell('identify', [dict(
        operation='identify', applicationMode='adjudicate',
        determines=dict(allMagicPropertiesOf=dict(aSingleMagicItem=True),
                        including=dict(howToActivate=dict(
                            thoseFunctions=dict(ifAppropriate=True)),
                            howManyChargesLeft=dict(ifAny=True))),
        doesNotFunction=dict(onAnArtifact=True),
        material='a pearl of at least 100 gp value, crushed and stirred '
                 'into wine with an owl feather; the infusion must be '
                 'drunk prior to spellcasting')])
    spell('legend-lore', [dict(
        operation='legend-lore', applicationMode='adjudicate',
        bringsToMind=dict(legendsAbout=dict(anImportantPersonPlaceOrThing=True)),
        castingTimeByKnowledge=dict(
            personOrThingAtHand=dict(orYouAreInThePlace=dict(
                casting='1d4x10 minutes')),
            onlyDetailedInformation=dict(casting='1d10 days',
                                         lore=dict(lessCompleteAndSpecific=True,
                                                   oftenProvides=dict(
                                                       enoughToFind=dict(
                                                           allowing=dict(aBetterLegendLoreResult=dict(
                                                               nextTime=True)))))),
            onlyRumors=dict(casting='2d6 weeks',
                            lore=dict(vagueAndIncomplete=True,
                                      oftenDirectsYou=dict(toMoreDetailedInformation=dict(
                                          allowing=dict(aBetterLegendLoreResult=dict(
                                              nextTime=True))))))),
        duringCasting=dict(cannotEngage=dict(otherThan=dict(
            routineActivities=dict(suchAs=['eating', 'sleeping'])))),
        legends=dict(mayBe=dict(stillCurrent=True, forgotten=True,
                                neverGenerallyKnown=True)),
        notOfLegendaryImportance=dict(youGain=dict(noInformation=True)),
        ruleOfThumb=dict(charactersWhoAre=dict(levelAndHigher=11,
                                               are='legendary'),
                         asAre=dict(theSortsOfCreaturesTheyContendWith=True,
                                    theMajorMagicItemsTheyWield=True,
                                    thePlacesWhere=dict(
                                        theyPerform=dict(
                                            theirKeyDeeds=True)))),
        material='incense worth at least 250 gp',
        focus='four strips of ivory (worth 50 gp each) formed into a '
              'rectangle')],
        duration=False)
    spell('prying-eyes', [dict(
        operation='prying-eyes', applicationMode='adjudicate',
        eyes=dict(count='1d4 + your caster level',
                  form='semitangible, visible magical orbs called "eyes"',
                  moveOutScoutAroundAndReturn=dict(asYouDirect=dict(
                      whenCastingTheSpell=True)),
                  each=dict(see=dict(ft=120, normalVisionOnly=True,
                                     inAllDirections=True))),
        stats=dict(size='about the size of a small apple',
                   type='Fine construct', hitPoints=1,
                   armorClass=18, acNote='+8 bonus for its size',
                   fly=dict(speedFt=30, maneuverability='perfect'),
                   hideModifier=16,
                   spotModifier=dict(equal='your caster level', maximum=15),
                   subjectTo=['illusions', 'darkness', 'fog',
                              'other factors affecting visual information'],
                   darkness=dict(mustFindItsWay=dict(byTouch=True))),
        command=dict(noMoreThan='twenty-five words',
                     specifiedWhenYouCreateTheEyes=True,
                     yourKnowledge=dict(isKnownBy=dict(theEyes=dict(
                         asWell=True)))),
        reporting=dict(mustReturn=dict(toYourHand=True),
                       each=dict(replaysInYourMind=dict(allItHasSeen=dict(
                           duringItsExistence=True))),
                       replayRate='1 round to replay 1 hour of recorded '
                                  'images',
                       afterRelaying=dict(anEyeDisappears=True)),
        range=dict(ifEverMoreThan=dict(miles=1, away=dict(
            instantlyCeases=dict(toExist=True))),
            youWontKnow=dict(ifTheEyeWasDestroyed=dict(
                because=dict(outOfRange=dict(orSomeOtherEvent=True)))),
            fromYou=True),
        lifespan=dict(upTo=dict(unit='hour', perCasterLevel=1),
                      orUntil=dict(theyReturn=dict(toYou=True))),
        dispel=dict(canDestroyEyes=True,
                    rollSeparately=dict(forEachEye=dict(
                        caughtIn=dict(anAreaDispel=True)))),
        darknessHazard=dict(could=dict(hit=dict(aWallOrSimilarObstacle=dict(
            andDestroy=dict(itself=True))))),
        material='a handful of crystal marbles')],
        duration={'unit': 'hour', 'perCasterLevel': 1,
                  'orUntil': 'they return to you'})
    spell('prying-eyes-greater', [dict(
        operation='prying-eyes', applicationMode='adjudicate',
        overrideNote='the printed block carries prying eyes\'s body '
                     'verbatim; the override paragraph is the operative '
                     'text',
        eyes=dict(canSee=dict(allThings=dict(asTheyActuallyAre=True),
                              justAsIf=dict(theyHad=dict(trueSeeing=dict(
                                  rangeFt=120))))),
        darkenedAreas=dict(navigate=dict(atFullNormalSpeed=True)),
        spotModifierMaximum=25,
        spotNote='instead of +15')],
        duration={'unit': 'hour', 'perCasterLevel': 1,
                  'orUntil': 'they return to you'})
    spell('rarys-telepathic-bond', [dict(
        operation='telepathic-bond', applicationMode='adjudicate',
        forges=dict(aTelepathicBond=dict(
            among=dict(yourself=True,
                       aNumberOfWillingCreatures=dict(
                           eachMustHave=dict(intelligenceScore=dict(
                               atLeast=3)))),
            eachCreature=dict(isLinkedTo=dict(allTheOthers=True)))),
        communication=dict(telepathically=dict(
            regardlessOfLanguage=True)),
        noSpecialPowerOrInfluence=dict(established=dict(
            asAResultOf=dict(theBond=True))),
        works=dict(overAnyDistance=True,
                   butNot=dict(fromOnePlaneToAnother=True)),
        youMay=dict(leaveYourselfOut=dict(ofTheTelepathicBond=dict(
            decision=dict(made=dict(atTheTimeOfCasting=True))))),
        permanency=dict(canBeMadePermanent=True,
                        but=dict(onlyBonds=dict(twoCreatures=dict(
            perCastingOf=dict(permanency=True))))),
        material='pieces of eggshell from two different kinds of creatures')])
    spell('read-magic', [dict(
        operation='read-magic', applicationMode='adjudicate',
        deciphers=dict(magicalInscriptions=dict(
            on=['books', 'scrolls', 'weapons',
                'and the like that would otherwise be unintelligible'])),
        deciphering=dict(doesNotNormallyInvoke=dict(theMagic=dict(
            containedInTheWriting=True)),
            mayDoSo=dict(inTheCaseOf=dict(aCursedScroll=True))),
        thereafter=dict(readThatParticularWriting=dict(
            withoutRecourseTo=dict(theUseOfReadMagic=True))),
        readingRate=dict(onePage=dict(words=250, per='minute')),
        identify=dict(aGlyphOfWarding=dict(spellcraftDc=13),
                     aGreaterGlyphOfWarding=dict(spellcraftDc=16),
                     anySymbolSpell=dict(spellcraftDc='10 + spell level')),
        permanency=True,
        focus='a clear crystal or mineral prism')])
    spell('speak-with-animals', [dict(
        operation='beast-speech', applicationMode='adjudicate',
        comprehendAndCommunicate=dict(withAnimals=True),
        can=dict(askQuestionsOf=dict(andReceiveAnswersFrom=dict(animals=True))),
        doesntMakeThem=dict(anyMoreFriendly=dict(orCooperative=dict(
            thanNormal=True))),
        waryAndCunning=dict(likely=dict(toBe=dict(terse=True, evasive=True))),
        moreStupid=dict(mayMake=dict(inaneComments=True)),
        friendly=dict(anAnimal=dict(mayDo=dict(someFavorOrService=dict(
            forYou=True)))))])
    spell('speak-with-plants', [dict(
        operation='beast-speech', applicationMode='adjudicate',
        comprehendAndCommunicate=dict(withPlants=dict(
            including=dict(both=dict(normalPlants=True,
                                     plantCreatures=True)))),
        regularPlant=dict(senseOfSurroundings=dict(limited=dict(
            wontGive=dict(orRecognize=dict(
                detailedDescriptions=dict(ofCreatures=True),
                answersAbout=dict(events=dict(
                    outside=dict(itsImmediateVicinity=True)))))))),
        doesntMakePlantCreatures=dict(anyMoreFriendly=dict(
            orCooperative=dict(thanNormal=True))),
        waryAndCunning=dict(likely=dict(toBe=dict(terse=True, evasive=True))),
        moreStupid=dict(mayMake=dict(inaneComments=True)),
        friendly=dict(aPlantCreature=dict(mayDo=dict(someFavorOrService=dict(
            forYou=True)))))])
    spell('stone-tell', [dict(
        operation='beast-speech', applicationMode='adjudicate',
        speakWith=dict(natural=dict(orWorked=dict(stone=True))),
        stonesRelate=dict(whoOrWhat=dict(hasTouchedThem=True),
                          revealing=dict(whatIs=dict(coveredOrConcealed=dict(
                              behindOrUnderThem=True))),
                          completeDescriptions=dict(ifAsked=True)),
        perspective=dict(aStonesPerceptionAndKnowledge=dict(
            mayPrevent=dict(theStone=dict(fromProviding=dict(
                theDetails=dict(youAreLookingFor=True)))))))])
    spell('tongues', [dict(
        operation='language-comprehension', applicationMode='adjudicate',
        grants=dict(theCreatureTouched=dict(theAbility=dict(
            toSpeakAndUnderstand=dict(theLanguageOf=dict(
                anyIntelligentCreature=dict(
                    whether=dict(aRacialTongue=dict(
                        orARegionalDialect=True)))))))),
        speak=dict(onlyOneLanguage=dict(atATime=True),
                   asFarAs=dict(itsVoice=dict(carries=True))),
        may=dict(understandSeveralLanguages=True),
        doesNot=dict(enableSpeakingWith=dict(
            creatures=dict(whoDontSpeak=True)),
            predispose=dict(anyCreatureAddressed=dict(
                towardTheSubject=dict(inAnyWay=True)))),
        permanency=True,
        material='a small clay model of a ziggurat, which shatters when the '
                 'verbal component is pronounced',
        saveType='will', saveMode='negates', harmless=True)])
    # The Abjuration wards-and-barriers slice: the alarm ward, the portal
    # lock pair, the five-row energy-protection family on one shared helper,
    # the perception-hiding pair, the attack-refusing sanctuary, the fear
    # suppressor, and the divination-concealment pair. Canon: SPELLBOOK.txt.
    spell('alarm', [dict(
        operation='alarm', applicationMode='adjudicate',
        triggers=dict(anyCreatureOf=dict(sizeOrLarger='Tiny',
                                         entering=dict(theWardedArea=True),
                                         orTouching=dict(it=True))),
        password=dict(determinedByYou=dict(atTheTimeOfCasting=True),
                      speaker=dict(doesNotSetOffTheAlarm=True)),
        mental=dict(alerts=dict(you=dict(andOnlyYou=dict(
            soLongAs=dict(youRemain=dict(within='1 mile of the warded '
                                         'area'))))),
            singleMentalPing=dict(awakensYouFrom=dict(normalSleep=True),
                                  doesNotOtherwise=dict(disturbConcentration=True)),
            aSilenceSpellHas=dict(noEffect=True)),
        audible=dict(produces='the sound of a hand bell',
                     heardClearly=dict(withinFt=60, ofTheWardedArea=True),
                     reduce=dict(perClosedDoor='10 feet',
                                 perSubstantialInterposingWall='20 feet'),
                     quietConditions=dict(heardFaintly=dict(asFarAsFt=180)),
                     soundLasts='1 round',
                     creaturesInSilence=dict(cannotHearTheRinging=True)),
        etherealOrAstralCreatures=dict(doNotTriggerTheAlarm=True),
        permanency=True,
        arcaneFocus='a tiny bell and a piece of very fine silver wire')])
    spell('hold-portal', [dict(
        operation='portal-lock', applicationMode='adjudicate',
        magicallyHoldsShut=dict(aDoorGateWindowOrShutter=dict(
            of=['wood', 'metal', 'stone'])),
        affectsThePortal=dict(justAsIf=dict(securelyClosed=dict(
            andNormallyLocked=True))),
        negatedBy=['a knock spell', 'a successful dispel magic spell'],
        breakDc=dict(add=5, toTheNormalDc=dict(
            forForcingOpen=dict(thePortal=True))))])
    spell('arcane-lock', [dict(
        operation='portal-lock', applicationMode='adjudicate',
        magicallyLocks=dict(aDoorChestOrPortal=True),
        youCan=dict(freelyPass=dict(yourOwnArcaneLock=dict(
            withoutAffectingIt=True))),
        otherwise=dict(openedOnlyBy=dict(breakingIn=True,
                                         aSuccessfulDispelMagic=True,
                                         aKnockSpell=True)),
        breakDc=dict(add=10, toTheNormalDcToBreakOpen=dict(
            aDoorOrPortalAffectedByThisSpell=True)),
        knock=dict(doesNotRemoveTheLock=True,
                   onlySuppresses=dict(forMinutes=10)),
        material='gold dust worth 25 gp')])
    spell('hide-from-animals', [dict(
        operation='perception-hiding', applicationMode='adjudicate',
        wardedCreatures=dict(cannotBe=dict(seen=True, heard=True,
                                           smelled=True),
                             by='animals'),
        even=dict(extraordinaryOrSupernaturalSensory=dict(
            suchAs=['blindsense', 'blindsight', 'scent', 'tremorsense'],
            cannot=dict(detectOrLocate=dict(wardedCreatures=True)))),
        animalsSimplyAct=dict(asThough=dict(theWardedCreatures=dict(
            areNotThere=True))),
        spellEndsForAllRecipients=dict(when=dict(aWardedCharacter=dict(
            touchesAnAnimal=dict(orAttacksAnyCreature=dict(
                evenWithASpell=True))))),
        targetRange='one creature touched/level',
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)])
    spell('hide-from-undead', [dict(
        operation='perception-hiding', applicationMode='adjudicate',
        wardedCreatures=dict(cannotBe=dict(seen=True, heard=True,
                                          smelled=True),
                             by='undead'),
        even=dict(extraordinaryOrSupernaturalSensory=dict(
            suchAs=['blindsense', 'blindsight', 'scent', 'tremorsense'],
            cannot=dict(detectOrLocate=dict(wardedCreatures=True)))),
        nonintelligentUndead=dict(automaticallyAffected=dict(
            actAsThough=dict(theWardedCreatures=dict(areNotThere=True)))),
        intelligentUndead=dict(single=dict(will=dict(
            save=dict(type='will')))),
        onFailedSave=dict(theSubject=dict(cantSee=dict(
            anyOfTheWardedCreatures=True))),
        ifItHasReasonToBelieve=dict(unseenOpponents=dict(arePresent=dict(
            canAttempt=dict(toFind=dict(orStrike=dict(them=True)))))),
        spellEndsForAllRecipients=dict(when=dict(aWardedCreature=dict(
            attemptsTo=dict(turn=dict(orCommand=dict(undead=True))),
            touchesAnUndeadCreature=True,
            orAttacksAnyCreature=dict(evenWithASpell=True)))),
        targetRange='one touched creature/level',
        savingThrowSeeTextNote='Will negates (harmless); the see text is '
                               'the intelligent-undead single save',
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)])
    spell('obscure-object', [dict(
        operation='divination-concealment', applicationMode='adjudicate',
        hides=dict(anObject=dict(fromLocationBy=dict(
            divinationScryingEffects=dict(
                suchAs=['the scrying spell', 'a crystal ball'])))),
        attempt=dict(automaticallyFails=dict(
            ifTheDivinationIsTargetedOnTheObject=True),
            failsToPerceive=dict(ifTargetedOn=dict(
                aNearbyLocationObjectOrPerson=True))),
        material='a piece of chameleon skin',
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('remove-fear', [dict(
        operation='remove-fear', applicationMode='adjudicate',
        instillsCourage=dict(
            grants=dict(aPlus4MoraleBonus=dict(againstFearEffects=True)),
            forMinutes=10),
        suppressed=dict(aFearEffect=dict(
            theSubjectIsUnder=dict(whenReceivingTheSpell=True)),
            lastingFor=dict(theDurationOfTheSpell=True)),
        countersAndDispels=['cause-fear'],
        targetRange='one creature plus one additional creature per four '
                    'levels, no two of which can be more than 30 ft. apart',
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)],
        duration={'unit': 'minute', 'amount': 10})
    spell('sanctuary', [dict(
        operation='sanctuary', applicationMode='adjudicate',
        opponent=dict(
            attempting=dict(toStrike=dict(orOtherwise=dict(
                directlyAttack=dict(theWardedCreature=True,
                                    evenWith=dict(aTargetedSpell=True))))),
            must=dict(attempt=dict(aWill=dict(save=dict(type='will'))))),
        onSave=dict(succeeded=dict(theOpponent=dict(
            canAttackNormally=True,
            unaffectedBy=dict(thatCasting=dict(ofTheSpell=True))))),
        onFail=dict(theOpponent=dict(
            cantFollowThrough=dict(withTheAttack=True),
            thatPartOfItsAction=dict(isLost=True),
            cantDirectlyAttack=dict(theWardedCreature=dict(
                forTheDuration=True)))),
        nonAttackers=dict(remainUnaffected=True),
        areaSpells=dict(thisSpellDoesNot=dict(prevent=dict(
            theWardedCreature=dict(fromBeing=dict(attackedOrAffected=dict(
                by=dict(area=dict(orEffect=dict(spells=True))))))))),
        subject=dict(cannotAttack=dict(withoutBreaking=dict(theSpell=True)),
                     may=dict(useNonattackSpells=dict(orOtherwiseAct=True))),
        saveType='will', saveMode='negates', spellResistance=False)])
    spell('undetectable-alignment', [dict(
        operation='divination-concealment', applicationMode='adjudicate',
        conceals=dict(theAlignmentOf=dict(anObjectOrACreature=dict(
            fromAllFormsOf=dict(divination=True)))),
        saveType='will', saveMode='negates', saveAppliesToObjects=True,
        spellResistance=True)])
    spell('protection-from-acid', [_energy_protection('acid')])
    spell('protection-from-fire', [_energy_protection('fire')])
    spell('protection-from-frost', [_energy_protection('cold',
        resist_energy_note='the TXT spell name is protection from frost; '
                           'the damage type is cold')])
    spell('protection-from-lightning', [_energy_protection('electricity')])
    spell('protection-from-thunder', [_energy_protection('sonic',
        resist_energy_note='the TXT spell name is protection from thunder; '
                           'the damage type is sonic')])
    spell('antilife-shell', [dict(
        operation='hedge-barrier', applicationMode='adjudicate',
        mobileHemisphericalField=dict(
            preventsTheEntranceOf=dict(mostTypesOf=dict(
                livingCreatures=True))),
        hedgesOut=['animals', 'aberrations', 'dragons', 'fey', 'giants',
                   'humanoids', 'magical beasts', 'monstrous humanoids',
                   'oozes', 'plants', 'vermin'],
        doesNotHedgeOut=dict(constructs=True, elementals=True,
                             outsiders=True, undead=True),
        usableOnlyDefensively=dict(notAggressively=True),
        forcingTheBarrierAgainstCreaturesItKeepsAtBay=dict(
            collapses=dict(theBarrier=True)),
        spellResistance=True)],
        duration={'unit': 'minute', 'perCasterLevel': 10})
    spell('antiplant-shell', [dict(
        operation='hedge-barrier', applicationMode='adjudicate',
        invisibleMobileBarrier=dict(
            keepsAllCreaturesWithin=dict(theShell=dict(
                protectedFrom=dict(attacksBy=dict(
                    of=['plant creatures', 'animated plants']))))),
        forcingTheBarrierAgainstCreaturesItKeepsAtBay=dict(
            strainsAndCollapses=dict(theField=True)),
        spellResistance=True)],
        duration={'unit': 'minute', 'perCasterLevel': 10})
    spell('dispel-magic', [_dispel_common('+10')], duration=False)
    spell('dispel-magic-greater', [
        _dispel_common('+20', remove_curse=True)], duration=False)
    spell('repel-metal-or-stone', [dict(
        operation='repel-metal-or-stone', applicationMode='adjudicate',
        wavesOfInvisibleIntangibleEnergy=dict(
            rollForthFromYou=True,
            pushAllMetalOrStoneObjectsInThePath=dict(
                awayFromYou=dict(toTheLimitOf=dict(theRange=True)))),
        fixed=dict(largerThan3InchesDiameterNotAffected=True,
                   threeInchesOrSmaller=dict(bendOrBreak=True,
                                             piecesMoveWithTheWave=True)),
        looseObjects=dict(weighingMoreThan500Pounds=dict(notAffected=True)),
        everythingElseMovesBack=dict(including=['animated objects',
                                                'small boulders',
                                                'creatures in metal armor']),
        repelledRate='40 feet per round',
        objectsSuchAsMetalArmorAndSwords=dict(
            pushedBack=dict(draggingTheirBearersWithThem=True)),
        evenMagicItemsWithMetalComponents=dict(
            areRepelled=True,
            antimagicFieldBlocks=dict(theEffects=True)),
        pathSetAtCasting=dict(youMayThenDoOtherThingsOrGoElsewhere=True))],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('repel-vermin', [dict(
        operation='vermin-barrier', applicationMode='adjudicate',
        invisibleBarrier=dict(holdsBack=dict(vermin=True)),
        verminWithHitDiceLessThan=dict(oneThirdOf=dict(
            yourLevel=dict(cannotPenetrate=dict(theBarrier=True)))),
        verminWithHitDiceOfOneThirdYourLevelOrMore=dict(
            mayPenetrate=dict(on=dict(aWill=dict(save=dict(
                success=True))))),
        crossingTheBarrierDeals=dict(damage='2d6 points',
                                     toTheVermin=True),
        pressingAgainstTheBarrier=dict(causesPain=dict(
            deters=dict(mostVermin=True))),
        savingThrowSeeTextNote='none or will negates; see text (hit dice '
                               'one-third your level or more)',
        spellResistance=True)],
        duration={'unit': 'minute', 'perCasterLevel': 10})
    spell('repulsion', [dict(
        operation='approach-prevention', applicationMode='adjudicate',
        invisibleMobileField=dict(
            size=dict(youDecide=dict(atTheTimeOfCasting=True),
                      upTo='10-ft. radius per level, centered on you')),
        anyCreatureWithinOrEntering=dict(must=dict(attempt=dict(
            aSave=True))),
        onFail=dict(becomes=dict(unableToMoveTowardYou=dict(
            forTheDuration=True))),
        repelledCreatures=dict(actionsNotOtherwiseRestricted=dict(
            canFight=dict(otherCreatures=True),
            canCast=dict(spells=True),
            canAttackYouWith=dict(rangedWeapons=True))),
        ifYouMoveCloser=dict(nothingHappens=dict(
            theCreatureIsNotForcedBack=True,
            freeToMake=dict(meleeAttacksAgainstYou=dict(
                ifYouComeWithin=dict(reach=True))))),
        movingAwayThenTurningBack=dict(
            cannotMoveAnyCloser=dict(ifStillWithin=dict(theSpellsArea=True))),
        arcaneFocus='a pair of small iron bars attached to two small canine '
                    'statuettes, one black and one white, the whole array '
                    'worth 50 gp',
        saveType='will', saveMode='negates', spellResistance=True)],
        duration={'unit': 'round', 'perCasterLevel': 1})
    spell('mordenkainens-disjunction', [dict(
        operation='disjunction', applicationMode='adjudicate',
        disjoined=dict(allMagicalEffectsAndMagicItemsWithin=dict(
            theRadius=True),
            exceptFor=dict(thoseYou=dict(carryOrTouch=True))),
        spellsAndSpellLikeEffects=dict(
            separatedInto=dict(individualComponents=True),
            ending=dict(asADispelMagicSpellDoes=True)),
        eachPermanentMagicItem=dict(
            must=dict(make=dict(aWill=dict(save=True))),
            onFail=dict(turnedInto=dict(aNormalItem=True)),
            inACreaturesPossessionUses=dict(
                itsOwnWillSaveBonusOrItsPossessors=dict(
                    whicheverIsHigher=True))),
        antimagicField=dict(
            youHave=dict(aChancePerCasterLevel='1% of destroying',
                         one=dict(anAntimagicField=True)),
            ifItSurvives=dict(noItemsWithin=dict(areDisjoined=True))),
        artifacts=dict(
            subjectToDisjunction=True,
            chancePerCasterLevel='1% of actually affecting such powerful '
                                 'items',
            ifDestroyedYouMustMake=dict(aDc25WillSave=True),
            onFail=dict(permanentlyLose=dict(allSpellcastingAbilities=True),
                        cannotBeRecoveredBy=dict(mortalMagic=True,
                            notEven=['miracle', 'wish']))),
        destroyingArtifactsNote=dict(likelihood='95%',
            attracts=dict(theAttentionOf=dict(aPowerfulBeing=dict(
                withAnInterestIn=dict(orConnectionWith=dict(
                    theDevice=True)))))),
        targetRange='all magical effects and magic items within a 40-ft.-'
                    'radius burst',
        saveAppliesToObjects=True, spellResistance=False)], duration=False)
    spell('explosive-runes', [dict(
        operation='rune-trap', applicationMode='adjudicate',
        tracedUpon=dict(aBookMapScrollOrSimilarObject=dict(
            bearingWrittenInformation=True)),
        detonate=dict(when=dict(read=True)),
        damage=dict(dice='6d6', type='force'),
        readerNextToTheRunes=dict(takes=dict(fullDamage=True,
                                            noSavingThrow=True)),
        otherCreaturesWithin10Ft=dict(entitledTo=dict(
            aReflex=dict(save=dict(forHalfDamage=True)))),
        writtenObjectTakes=dict(fullDamage=True, noSavingThrow=True),
        exemptReaders=dict(you=True,
                           charactersYouSpecificallyInstruct=True),
        removal=dict(youCan=dict(removeWheneverDesired=True),
            anotherCreature=dict(via=['a successful dispel magic spell',
                                      'an erase spell'],
                failedAttemptTriggers=dict(theExplosion=True))),
        magicTrapNote=dict(detectedAndDisabledBy=dict(
            aRogueOnly=dict(searchSkill=dict(toFind=True),
                             disableDevice=dict(toThwart=True))),
            dc='28 (25 + spell level)'),
        targetRange='one touched object weighing no more than 10 lb.',
        savingThrowSeeTextNote='adjacent reader full damage no save; other '
                               'creatures within 10 ft. reflex half; the '
                               'written object full damage no save',
        spellResistance=True)])
    spell('fire-trap', [dict(
        operation='object-trap', applicationMode='adjudicate',
        wards=dict(anyObject=dict(thatCanBe=dict(openedAndClosed=True))),
        fieryExplosion=dict(when=dict(someoneOtherThanYou=dict(
            opens=dict(theObject=True))),
            area=dict(fiveFtRadiusAround=dict(theSpellsCenter=True))),
        damage=dict(dice='1d4 + 1 point per caster level', maximum='+20',
                    type='fire'),
        protectedItem=dict(notHarmedBy=dict(theExplosion=True)),
        noSecondClosureOrWardingSpell=dict(onTheItem=True),
        knockDoesNotBypass=True,
        unsuccessfulDispelMagic=dict(doesNotDetonate=True),
        underwater=dict(dealsHalfDamage=True,
            creates=dict(aLargeCloudOfSteam=True)),
        usableWithoutDischarging=dict(by=['you',
            'any individual specifically attuned when cast']),
        attuning=dict(usuallyInvolves=dict(aPassword=dict(
            youCanShareWithFriends=True))),
        magicTrapNote=dict(detectedAndDisabledBy=dict(
            aRogueOnly=dict(searchSkill=dict(toFind=True),
                             disableDevice=dict(toThwart=True))),
            dc='25 + spell level (DC 27 druid, DC 29 arcane)'),
        material='a half-pound of gold dust (cost 25 gp) sprinkled on the '
                 'warded object',
        saveType='reflex', saveMode='half',
        savingThrowSeeTextNote='see text for the attunement and open-object '
                               'rules',
        spellResistance=True)])
    spell('glyph-of-warding', [_glyph_common('5d8', 3, 200)])
    spell('glyph-of-warding-greater', [_glyph_common('10d8', 6, 400)])
    spell('guards-and-wards', [dict(
        operation='guards-and-wards', applicationMode='adjudicate',
        defends=dict(yourStronghold=True),
        ward=dict(protects='200 square feet per caster level',
            height='up to 20 feet', shaped=dict(asYouDesire=True)),
        severalStories=dict(byDividing=dict(theAreaAmongThem=True)),
        youMustBe=dict(somewhereWithin=dict(theAreaToBeWarded=True)),
        fog=dict(fills=dict(allCorridors=True),
            obscures=dict(allSight=True, includingDarkvision=True,
                          beyondFt=5),
            within5Ft=dict(concealment='20% miss chance'),
            farther=dict(totalConcealment='50% miss chance',
                attackerCannotUse=dict(sightToLocateTheTarget=True)),
            save='none', spellResistance='no'),
        arcaneLocks=dict(allDoors=dict(inTheWardedArea=dict(
            areArcaneLocked=True)), save='none', spellResistance='no'),
        webs=dict(fill=dict(allStairs=dict(topToBottom=True)),
            identicalWith=dict(theWebSpell=True),
            regrowIn='10 minutes',
            whenBurnedOrTornAway=dict(whileTheSpellLasts=True),
            save='reflex negates; see text for web',
            spellResistance='no'),
        confusion=dict(whereThereAreChoicesInDirection=[
            'a corridor intersection', 'a side passage'],
            fiftyPercentProbable=dict(intrudersBelieve=dict(
                theyAreGoing=dict(oppositeDirection=True))),
            enchantmentMindAffecting=True,
            save='none', spellResistance='yes'),
        lostDoors=dict(oneDoorPerCasterLevel=dict(coveredBy=dict(
            aSilentImage=dict(appearAsIf=dict(aPlainWall=True)))),
            save='will disbelief (if interacted with)',
            spellResistance='no'),
        youPlaceYourChoiceOf=dict(oneOfTheFollowingFive=[
            dict(effect='dancing lights in four corridors',
                 simpleProgram=dict(lightsRepeat=dict(
                     asLongAsTheSpellLasts=True)),
                 save='none', spellResistance='no'),
            dict(effect='a magic mouth in two places',
                 save='none', spellResistance='no'),
            dict(effect='a stinking cloud in two places',
                 vaporsReturnWithin='10 minutes if dispersed by wind',
                 save='fortitude negates; see text for stinking cloud',
                 spellResistance='no'),
            dict(effect='a gust of wind in one corridor or room',
                 save='fortitude negates', spellResistance='yes'),
            dict(effect='a suggestion in one place',
                 area='up to 5 feet square',
                 anyCreatureEntering=dict(receives=dict(theSuggestion=dict(
                     mentally=True))),
                 save='will negates', spellResistance='yes')]),
        wholeWardedArea=dict(radiates=dict(strongMagic=dict(
            ofTheAbjurationSchool=True))),
        dispelMagic=dict(onASpecificEffect=dict(
            ifSuccessful=dict(removes=dict(onlyThatEffect=True)))),
        magesDisjunction=dict(aSuccessful=dict(destroys=dict(
            theEntireGuardsAndWardsEffect=True))),
        material='burning incense, a small measure of brimstone and oil, a '
                 'knotted string, and a small amount of blood',
        focus='a small silver rod')])
    spell('freedom', [dict(
        operation='movement-liberation', applicationMode='adjudicate',
        freedFrom=dict(spellsAndEffectsThatRestrict=dict(
            movement=True,
            including=['binding', 'entangle', 'grappling', 'imprisonment',
                       'maze', 'paralysis', 'petrification', 'pinning',
                       'sleep', 'slow', 'stunning', 'temporal stasis',
                       'web'])),
        freeingFromImprisonmentOrMaze=dict(
            youMustKnow=dict(itsNameAndBackground=True),
            youMustCast=dict(atTheSpotWhere=dict(
                itWasEntombedOrBanished=dict(intoTheMaze=True)))),
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)], duration=False)
    spell('freedom-of-movement', [dict(
        operation='movement-freedom', applicationMode='adjudicate',
        enables=dict(youOrACreatureYouTouch=dict(
            toMoveAndAttackNormally=True,
            evenUnder=dict(magicThatImpedesMovement=dict(
                suchAs=['paralysis', 'solid fog', 'slow', 'web'])))),
        automaticallySucceeds=dict(
            grappleChecks=dict(toResist=dict(aGrappleAttempt=True)),
            escaping=dict(aGrapple=dict(orAPin=True),
                via=['grapple checks', 'escape artist checks'])),
        underwater=dict(moveAndAttackNormally=True,
            evenWith=dict(slashingWeapons=['axes', 'swords'],
                bludgeoningWeapons=['flails', 'hammers', 'maces'],
                provided=dict(theWeapon=dict(wieldedInTheHand=True,
                    ratherThanHurled=True)))),
        doesNot=dict(allowWaterBreathing=True),
        material='a leather thong, bound around the arm or a similar '
                 'appendage',
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)])
    spell('globe-of-invulnerability-lesser', [dict(
        operation='spell-globe', applicationMode='adjudicate',
        immobileFaintlyShimmeringSphere=dict(
            excludes=dict(allSpellEffects=dict(ofLevelOrLower=3))),
        excludedSpells=dict(areaOrEffect=dict(doesNotInclude=dict(
            theGlobesArea=True))),
        excludedTargets=dict(anyTarget=dict(locatedWithin=dict(
            theGlobe=True))),
        excludedKinds=['spell-like abilities',
                       'spells or spell-like effects from items'],
        castable=dict(through=dict(theGlobe=True),
                      outOf=dict(theGlobe=True)),
        notAffected=dict(spellsOf=dict(levelOrHigher=4),
            spellsAlreadyInEffect=dict(whenTheGlobeIsCast=True)),
        broughtDownBy=dict(aTargetedDispelMagic=dict(yes=True),
            anAreaDispelMagic=dict(no=True)),
        leaveAndReturn=dict(withoutPenalty=True),
        effectsEntering=dict(suppressed=True, notDispelled=True),
        multiClassLevelSpells=dict(useTheLevel=dict(appropriateTo=dict(
            theCaster=True))),
        material='a glass or crystal bead that shatters at the expiration '
                 'of the spell')])
    spell('imprisonment', [dict(
        operation='imprisonment', applicationMode='adjudicate',
        entombs=dict(theTouchedCreature=dict(
            inAStateOf=dict(suspendedAnimation=dict(
                see=dict(theTemporalStasisSpell=True))),
            inside=dict(aSmallSphere=dict(farBeneath=dict(
                theSurfaceOfTheEarth=True))))),
        remainsThereUnless=dict(aFreedomSpell=dict(castAt=dict(
            theLocaleWhere=dict(theImprisonmentTookPlace=True)))),
        magicalSearchBy=dict(doesNotReveal=dict(theImprisonedCreature=True),
            suchAs=['a crystal ball', 'a locate object spell'],
            butDiscernLocationDoes=True),
        wishOrMiracle=dict(willNotFree=True,
            willReveal=dict(whereItIsEntombed=True)),
        ifYouKnow=dict(theTargetsName=True,
            someFactsAbout=dict(itsLife=True)),
        then=dict(theTarget=dict(takes=dict(savePenalty=-4))),
        saveType='will', saveMode='negates',
        savingThrowSeeTextNote='see text: a –4 penalty if you know the '
                               "target's name and some facts about its life",
        spellResistance=True)], duration=False)
    spell('spell-turning', [dict(
        operation='spell-turning', applicationMode='adjudicate',
        spellsAndSpellLikeEffectsTargetedOnYou=dict(
            turnedBack=dict(upon=dict(theOriginalCaster=True))),
        turnsOnly=dict(spellsThatHave=dict(you=dict(asATarget=True))),
        notAffected=['effect and area spells', 'touch-range spells'],
        spellLevelsAffected=dict(formula='1d4+6', minimum=7, maximum=10,
                                 rolledSecretly=True),
        higherLevelIncomingPartiallyTurned=dict(
            subtractTheTurningLeftFrom=dict(theIncomingSpellLevel=True),
            divideTheResultBy=dict(theIncomingSpellLevel=dict(
                toSeeWhatFractionGetsThrough=True)),
            damagingSpells=dict(youAndTheCasterEachTake=dict(
                aFractionOf=dict(theDamage=True))),
            nondamagingSpells=dict(eachOfYou=dict(
                hasAProportionalChance=dict(toBeAffected=True)))),
        resonatingField=dict(
            whenYouAndASpellcastingAttacker=dict(
                bothWarded=dict(bySpellTurningEffects=dict(
                    inOperation=True))),
            rollRandomly=dict(d100=[
                dict(range='01-70',
                     effect='spell drains away without effect'),
                dict(range='71-80',
                     effect='spell affects both of you equally at full '
                            'effect'),
                dict(range='81-97',
                     effect='both turning effects are rendered '
                            'nonfunctional for 1d4 minutes'),
                dict(range='98-100',
                     effect='both of you go through a rift into another '
                            'plane')])),
        arcaneMaterial='a small silver mirror',
        saveNotStatedInSource=True,
        spellResistanceNotStatedInSource=True)],
        duration={'unit': 'minute', 'perCasterLevel': 10})
    spell('atonement', [dict(
        operation='atonement', applicationMode='adjudicate',
        removes=dict(theBurdenOf=dict(evilActsOrMisdeeds=True)),
        requires=dict(theCreature=dict(trulyRepentant=True,
            desirousOfSettingRight=dict(itsMisdeeds=True))),
        unwittingOrCompulsion=dict(atonementOperates=dict(
            normally=True, atNoCostToYou=True)),
        deliberateMisdeeds=dict(youMust=dict(
            intercedeWith=dict(yourDeity=True),
            expend=dict(xp=500))),
        questPrecedent=dict(manyCasters=dict(first=dict(
            assign=dict(aQuest=dict(see=dict(theGeasQuestSpell=True)),
                orSimilarPenance=True)))),
        versions=dict(
            reverseMagicalAlignmentChange=dict(
                returns=dict(itsAlignment=dict(toOriginalStatus=True)),
                atNoCostInExperiencePoints=True),
            restoreClass=dict(aPaladin=dict(whoLost=dict(
                herClassFeatures=dict(dueToCommitting=dict(
                    anEvilAct=True)))),
                mayHave=dict(herPaladinhood=dict(restored=True))),
            restoreClericOrDruidSpellPowers=dict(
                whoLost=dict(theAbilityToCastSpells=dict(byIncurring=dict(
                    theAngerOf=dict(hisOrHerDeity=True)))),
                mayRegain=dict(bySeeking=dict(atonementFrom=dict(
                    anotherClericOfTheSameDeity=True,
                    anotherDruid=True))),
                intentionalTransgression=dict(theCastingCleric=dict(
                    loses=dict(xp=500, forHisIntercession=True))),
                unintentionalTransgression=dict(noXpLoss=True)),
            redemptionOrTemptation=dict(
                castUpon=dict(aCreatureOf=dict(anOpposingAlignment=dict(
                    toOffer=dict(aChanceTo=dict(
                        changeTo=dict(yourAlignment=True)))))),
                prospectiveSubject=dict(mustBePresent=dict(
                    forTheEntireCastingProcess=True)),
                uponCompletion=dict(theSubject=dict(freelyChooses=dict(
                    retainOriginalAlignment=True,
                    orAcquiesce=dict(toYourOffer=True)))),
                noForce=dict(duress=True, compulsion=True,
                    magicalInfluence=True),
                doesNotWorkOn=dict(outsiders=True,
                    creaturesIncapableOf=dict(
                        changingAlignmentNaturally=True)))),
        alsoUsableOn=dict(anyCreature=dict(thatHasPerformed=dict(
            actsAgainst=dict(itsAlignment=True)),
            whether=['evil', 'good', 'chaotic', 'lawful'])),
        note='normally, changing alignment is up to the player; this use '
             'offers a believable way to change it drastically, suddenly, '
             'and definitively',
        material='burning incense',
        focus='a set of prayer beads (or other prayer device, such as a '
              'prayer wheel or prayer book) worth at least 500 gp, in '
              'addition to your holy symbol or normal divine focus',
        xpCost=dict(perCasting=500, when=dict(theCreaturesGuilt=dict(
            wasTheResultOf=dict(deliberateActs=True)))),
        spellResistance=True)], duration=False)
    spell('forbiddance',
    [{'operation': 'planar-seal',
      'applicationMode': 'adjudicate',
      'sealsAnAreaAgainst': {'allPlanarTravel': {'into': {'it': True},
                                                 'within': {'it': True}}},
      'includes': {'allTeleportationSpells': ['dimension door', 'teleport'],
                   'planeShifting': True,
                   'astralTravel': True,
                   'etherealTravel': True,
                   'allSummoningSpells': True,
                   'suchEffects': {'failAutomatically': True}},
      'damagesEnteringCreatures': {'alignmentsRelative': {'toYours': True},
                                   'identical': {'noEffect': True,
                                                 'mayEnter': {'freely': {'thoughNotBy': {'planarTravel': True}}}},
                                   'differentOnOneAxis': {'damage': '6d6',
                                                          'axis': 'law/chaos or '
                                                                  'good/evil',
                                                          'will': {'save': {'halves': {'theDamage': True}}},
                                                          'spellResistance': {'applies': True}},
                                   'differentOnBothAxes': {'damage': '12d6',
                                                           'axis': 'law/chaos and '
                                                                   'good/evil',
                                                           'will': {'save': {'halves': {'theDamage': True}}},
                                                           'spellResistance': {'applies': True}}},
      'insideAtCasting': {'takesNoDamage': {'unless': {'itExitsAndAttempts': {'toReenter': True}}}},
      'optionalPassword': {'differentAlignmentCreatures': {'avoidTheDamage': {'by': {'speaking': {'thePassword': {'asTheyEnter': True}}}}}},
      'selectedAtCasting': True,
      'dispelMagic': {'doesNotDispel': {'unless': {'theDispellersLevel': {'atLeast': {'yourCasterLevel': True}}}}},
      'multipleOverlapping': {'notAllowed': {'theMoreRecentEffect': {'stopsAt': {'theBoundaryOf': {'theOlderEffect': True}}}}},
      'material': 'a sprinkling of holy water and rare incenses worth at least 1,500 '
                  'gp, plus 1,500 gp per 60-foot cube; a password requires additional '
                  'rare incenses worth at least 1,000 gp, plus 1,000 gp per 60-foot '
                  'cube',
      'savingThrowSeeTextNote': 'see text: will halves the alignment damage',
      'spellResistance': True}])
    spell('mind-blank', [dict(
        operation='mind-blank', applicationMode='adjudicate',
        protectedFrom=dict(allDevicesAndSpells=dict(that=[
            'detect', 'influence', 'read emotions or thoughts']),
            allMindAffecting=dict(spellsAndEffects=True),
            informationGathering=dict(by=dict(
                divinationSpellsOrEffects=True))),
        foils=dict(whenUsedTo=dict(affectTheSubjectsMind=dict(
            orGainInformation=dict(aboutIt=True))),
            limitedWish=True, miracle=True, wish=True),
        areaScrying=dict(suchAs=dict(arcaneEye=True),
            theSpell=dict(works=True),
            theCreature=dict(simplyIsnt=dict(detected=True))),
        targetedScrying=dict(attempts=dict(doNotWork=dict(atAll=True))),
        saveType='will', saveMode='negates', harmless=True,
        spellResistance=True)])
    spell('mordenkainens-private-sanctum', [dict(
        operation='privacy-ward', applicationMode='adjudicate',
        ensures=dict(privacity=True),
        outsideViewers=dict(see=dict(only=dict(aDarkFoggyMass=True))),
        darkvision=dict(cannotPenetrate=True),
        sounds=dict(noSound=dict(canEscape=dict(theArea=True)),
            nobodyCan=dict(eavesdropFromOutside=True)),
        thoseInside=dict(canSeeOut=dict(normally=True)),
        divinationScrying=dict(cannotPerceive=dict(anythingWithin=True)),
        withinAre=dict(immuneTo=dict(detectThoughts=True)),
        speech=dict(prevented=dict(because=dict(itBlocksSound=True))),
        otherCommunication=dict(notPrevented=dict(suchAs=[
            'a sending spell', 'a message spell'],
            telepathicCommunication=dict(suchAs=dict(
                betweenAWizardAnd=dict(herFamiliar=True))))),
        movement=dict(notPrevented=dict(creaturesAndObjects=dict(
            intoAndOutOf=dict(theArea=True)))),
        permanency=dict(canBeMadePermanent=dict(
            via=dict(thePermanencySpell=True))),
        material='a thin sheet of lead, a piece of opaque glass, a wad of '
                 'cotton or cloth, and powdered chrysolite')])
    spell('sequester', [dict(
        operation='sequester', applicationMode='adjudicate',
        prevents=dict(divinationSpells=dict(fromWorking=dict(
            to=dict(detectOrLocate=dict(theAffectedCreatureOrObject
                                        =True))))),
        renders=dict(theAffectedCreatureOrObject=dict(
            invisibleTo=dict(anyFormOf=dict(sightOrSeeing=True)))),
        like=dict(theInvisibilitySpell=True),
        doesNotPrevent=dict(discovery=dict(by=['tactile means',
                                               'the use of devices'])),
        affectedCreatures=dict(becomeComatose=dict(
            effectively=dict(inAStateOf=dict(suspendedAnimation=dict(
                until=dict(theSpell=dict(wearsOff=True,
                                         orIsDispelMagic=dict(dispelled
                                                              =True)))))))),
        willSave=dict(prevents=dict(anAttendedOrMagicalObject=dict(
            fromBeing=dict(sequestered=True)))),
        noSave=dict(toSee=dict(theSequesteredCreatureOrObject=True),
            toDetectItWith=dict(aDivinationSpell=True)),
        material='a basilisk eyelash, gum arabic, and a dram of whitewash',
        saveAppliesToObjects=True)])
    spell('animate-dead', [dict(
        operation='undead-animation', applicationMode='adjudicate',
        turns=dict(theBonesOrBodiesOf=dict(deadCreatures=True)),
        creates=['undead skeletons', 'zombies'],
        undead=dict(followYour=dict(spokenCommands=True),
            remainAnimated=dict(until=dict(destroyed=True))),
        destroyed=dict(skeletonOrZombie=dict(cantBeAnimatedAgain=True)),
        hdCreated=dict(perCasting=dict(notMoreThan='twice your caster '
                                       'level of undead HD'),
            desecrate=dict(doubles=dict(thisLimit=True))),
        control=dict(perCasterLevel='4 HD worth of undead creatures',
            indefinitely=True,
            excess=dict(newlyCreated=dict(fallUnderYourControl=True),
                fromPreviousCastings=dict(becomeUncontrolled=True),
                youChoose=dict(whichCreatures=dict(areReleased=True)))),
        clericalCommandOrRebuke=dict(doesNotCount=dict(towardTheLimit=True)),
        skeletons=dict(createdOnlyFrom=dict(aMostlyIntact=dict(
            corpseOrSkeleton=dict(theCorpse=dict(mustHave=dict(bones=True))))),
            madeFromACorpse=dict(theFlesh=dict(fallsOffTheBones=True))),
        zombies=dict(createdOnlyFrom=dict(aMostlyIntactCorpse=dict(
            mustBe=dict(aCreatureWith=dict(trueAnatomy=True))))),
        material='a black onyx gem worth at least 25 gp per Hit Die of the '
                 'undead, placed into the mouth or eye socket of each '
                 'corpse; the magic turns the gems into worthless, '
                 'burned-out shells',
        spellResistance=False)])
    spell('chill-touch', [_energy_blast('negative energy',
        dice='1d6', attack='melee touch',
        touchedCreatureAlsoTakes=dict(
            strengthDamage=dict(points=1),
            unless=dict(aSuccessful=dict(fortitude=dict(savingThrow=True)))),
        touches=dict(upTo=dict(onePerLevel=dict(
            meleeTouchAttack=dict(each=True)))))])
    spell('command-undead', [dict(
        operation='undead-command', applicationMode='adjudicate',
        grantsSomeDegreeOf=dict(controlOver=dict(anUndeadCreature=True)),
        intelligentSubject=dict(
            perceivesYourWordsAndActions=dict(
                inTheMostFavorableWay=dict(attitudeTreatedAs=dict(
                    friendly=True))),
            willNotAttackYou=dict(whileTheSpellLasts=True),
            orders=dict(
                require=dict(anOpposedCharismaCheck=dict(
                    toConvince=dict(itToDo=dict(
                        anythingItWouldntOrdinarilyDo=True)),
                    retries=dict(notAllowed=True))),
                neverObeys=['suicidal orders',
                            'obviously harmful orders'],
                mightBeConvinced=dict(somethingVeryDangerous=dict(
                    isWorthDoing=True)))),
        nonintelligent=dict(gets=dict(noSavingThrow=True),
            basicCommandsOnly=['come here', 'go there', 'fight',
                               'stand still'],
            wontResist=dict(suicidalOrHarmfulOrders=True)),
        spellBrokenBy=dict(anyAct=dict(byYouOrYourApparentAllies=dict(
            thatThreatens=dict(theCommandedUndead=True)),
            regardlessOf=dict(itsIntelligence=True))),
        commands=dict(notTelepathic=dict(theUndeadMust=dict(
            beAbleToHear=dict(you=True)))),
        material='a shred of raw meat and a splinter of bone',
        saveType='will', saveMode='negates',
        savingThrowSeeTextNote='see text: a nonintelligent undead gets no '
                               'save',
        spellResistance=True)])
    spell('blight',
    [{'operation': 'blight',
      'applicationMode': 'adjudicate',
      'withers': {'aSinglePlant': {'ofAnySize': True}},
      'affectedPlantCreature': {'damage': {'dicePerCasterLevel': '1d6',
                                           'maximumDice': '15d6'},
                                'may': {'attempt': {'aFortitude': {'savingThrow': {'forHalfDamage': True}}}}},
      'plantThatIsntACreature': {'receives': {'noSave': True},
                                 'immediately': {'withersAndDies': True}},
      'noEffectOn': {'theSoil': True, 'surroundingPlantLife': True},
      'saveType': 'fortitude',
      'saveMode': 'half',
      'savingThrowSeeTextNote': 'see text: a plant that is not a creature gets no save '
                                'and dies',
      'spellResistance': True}])
    spell('circle-of-death',
    [{'operation': 'circle-of-death',
      'applicationMode': 'adjudicate',
      'snuffsOut': {'theLifeForce': {'ofLivingCreatures': {'killingThemInstantly': True}}},
      'slays': {'hdWorth': '1d4 per caster level',
                'maximumDice': '20d4',
                'of': 'living creatures'},
      'affectedFirst': {'fewestHD': True,
                        'amongEqual': {'closestTo': {'theBursts': {'pointOfOrigin': True}}}},
      'noCreatureOf': {'hdOrMore': 9, 'canBeAffected': True},
      'insufficientHD': {'areWasted': True},
      'material': 'the powder of a crushed black pearl with a minimum value of 500 gp',
      'saveType': 'fortitude',
      'saveMode': 'negates',
      'spellResistance': True}])
    spell('death-knell',
    [{'operation': 'death-knell',
      'applicationMode': 'adjudicate',
      'drawsForth': {'theEbbing': {'lifeForce': {'of': {'aCreature': True}}},
                     'to': {'fuel': {'yourOwnPower': True}}},
      'touch': {'aLivingCreature': {'thatHas': {'fewerHpThan': -1}}},
      'onFailedSave': {'theSubject': {'dies': True},
                       'youGain': {'temporaryHitPoints': {'dice': '1d8'},
                                   'strengthBonus': 2,
                                   'effectiveCasterLevel': {'increase': 1,
                                                            'improves': {'spellEffects': {'dependentOn': {'casterLevel': True}}}},
                                   'doesNot': {'grantAccess': {'toMoreSpells': True}}},
                       'lastFor': '10 minutes per HD of the subject creature'},
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True}])
    spell('destruction',
    [{'operation': 'destruction',
      'applicationMode': 'adjudicate',
      'instantlySlays': {'theSubject': True},
      'consumes': {'itsRemains': {'utterly': True},
                   'butNot': {'itsEquipmentAndPossessions': True}},
      'onSuccessfulSave': {'insteadTakes': {'damage': {'dice': '10d6'}}},
      'lifeRestorableOnlyBy': ['true resurrection',
                               'a carefully worded wish spell followed by resurrection',
                               'miracle'],
      'focus': 'a special holy (or unholy) symbol of silver marked with verses of '
               'anathema (cost 500 gp)',
      'saveType': 'fortitude',
      'saveMode': 'partial',
      'spellResistance': True}])
    spell('enervation',
    [{'operation': 'negative-level-ray',
      'applicationMode': 'adjudicate',
      'releases': {'aBlackRay': {'ofCrackling': {'negativeEnergy': {'suppresses': {'theLifeForce': {'ofAnyLivingCreature': {'itStrikes': True}}}}}}},
      'requires': {'aSuccessful': {'ranged': {'touchAttack': True}}},
      'subjectGains': {'negativeLevels': '1d4'},
      'dies': {'when': {'theSubject': {'hasAtLeastAsManyNegativeLevels': {'versus': {'itsHD': True}}}}},
      'eachNegativeLevel': {'penalty': -1,
                            'on': ['attack rolls',
                                   'saving throws',
                                   'skill checks',
                                   'ability checks',
                                   'effective level'],
                            'spellcaster': {'losesOneSpellOrSlot': {'off': {'theirHighest': {'availableLevel': True}}}},
                            'stack': True},
      'subjectSurvives': {'regainsLostLevels': {'after': {'hoursEqual': {'yourCasterLevel': {'maximum': 15}}}}},
      'undeadStruck': {'gains': {'temporaryHitPoints': '1d4x5', 'duration': '1 hour'}},
      'negativeLevelsDontLastLongEnough': {'toPermanentlyDrain': {'theVictimsLevels': True}},
      'noSavingThrow': True}])
    spell('energy-drain',
    [{'operation': 'negative-level-ray',
      'applicationMode': 'adjudicate',
      'releases': {'aBlackRay': {'ofCrackling': {'negativeEnergy': {'suppresses': {'theLifeForce': {'ofAnyLivingCreature': {'itStrikes': True}}}}}}},
      'requires': {'aSuccessful': {'ranged': {'touchAttack': True}}},
      'subjectGains': {'negativeLevels': '2d4'},
      'dies': {'when': {'theSubject': {'hasAtLeastAsManyNegativeLevels': {'versus': {'itsHD': True}}}}},
      'eachNegativeLevel': {'penalty': -1,
                            'on': ['attack rolls',
                                   'saving throws',
                                   'skill checks',
                                   'ability checks',
                                   'effective level'],
                            'spellcaster': {'losesOneSpellOrSlot': {'off': {'theirHighest': {'availableLevel': True}}}},
                            'stack': True},
      'subjectSurvives': {'regainsLostLevels': {'after': {'hoursEqual': {'yourCasterLevel': {'maximum': 15}}}}},
      'undeadStruck': {'gains': {'temporaryHitPoints': '2d4x5', 'duration': '1 hour'}},
      'negativeLevels': {'lastLonger': True},
      'savingThrow': {'noneToAvoidGaining': {'theNegativeLevels': True},
                      'each': {'after': '24 hours',
                               'aFortitude': {'save': {'dcEquals': {'theEnergyDrain': {'spellsSaveDc': True}}}},
                               'success': {'thatNegativeLevel': {'isRemoved': True}},
                               'fail': {'theNegativeLevel': {'alsoGoesAway': True},
                                        'oneOfTheSubjects': {'characterLevels': {'permanentlyDrained': True}}}}},
      'saveType': 'fortitude',
      'saveMode': 'partial',
      'savingThrowSeeTextNote': 'see text: no save to gain the levels; 24 hours later '
                                'a Fort save per negative level'}])
    spell('finger-of-death',
    [{'operation': 'finger-of-death',
      'applicationMode': 'adjudicate',
      'slays': {'anyOneLivingCreature': {'withinRange': True}},
      'theTarget': {'entitledTo': {'aFortitude': {'savingThrow': {'toSurvive': {'theAttack': True}}}}},
      'onSuccessfulSave': {'insteadTakes': {'damage': {'dice': '3d6',
                                                       'plusPerCasterLevel': 1,
                                                       'maximumPlus': 25}}},
      'subjectMight': {'dieFromDamage': {'evenIf': {'itSucceeds': {'onItsSavingThrow': True}}}},
      'saveType': 'fortitude',
      'saveMode': 'partial',
      'spellResistance': True}])
    spell('horrid-wilting',
    [{'operation': 'horrid-wilting',
      'applicationMode': 'adjudicate',
      'evaporates': {'moisture': {'outOf': {'theBodyOf': {'eachSubjectLivingCreature': True}}}},
      'damage': {'dicePerCasterLevel': '1d6', 'maximumDice': '20d6'},
      'especiallyDevastatingTo': {'take': {'dicePerCasterLevel': '1d8',
                                           'maximumDice': '20d8'},
                                  'creatures': ['water elementals', 'plant creatures']},
      'arcaneMaterial': 'a bit of sponge',
      'targetRange': 'living creatures, no two of which can be more than 60 ft. apart',
      'saveType': 'fortitude',
      'saveMode': 'half',
      'spellResistance': True}])
    spell('slay-living',
    [{'operation': 'slay-living',
      'applicationMode': 'adjudicate',
      'slays': {'anyOneLivingCreature': True},
      'requires': {'aSuccessful': {'melee': {'touchAttack': {'toTouch': {'theSubject': True}}}}},
      'avoidsDeath': {'via': {'aSuccessful': {'fortitude': {'save': True}}}},
      'onSuccessfulSave': {'insteadTakes': {'damage': {'dice': '3d6',
                                                       'plusPerCasterLevel': 1}}},
      'saveType': 'fortitude',
      'saveMode': 'partial',
      'spellResistance': True}])
    spell('wail-of-the-banshee',
    [{'operation': 'wail-of-the-banshee',
      'applicationMode': 'adjudicate',
      'emit': {'aTerribleScream': {'kills': {'creaturesThatHear': {'it': {'excluding': {'forYourself': True}}}}}},
      'affectedFirst': {'closestTo': {'thePointOfOrigin': True}},
      'targetRange': 'one living creature/level within a 40-ft.-radius spread',
      'saveType': 'fortitude',
      'saveMode': 'negates',
      'spellResistance': True}])
    spell('create-undead',
    [{'operation': 'undead-creation',
      'applicationMode': 'adjudicate',
      'muchMorePotentThan': {'theAnimateDeadSpell': True},
      'creates': 'more powerful sorts of undead: ghouls, ghasts, mummies, and mohrgs',
      'tierTable': {'basedOn': {'yourCasterLevel': True},
                    'tiers': [{'casterLevel': '11th or lower', 'undead': 'ghoul'},
                              {'casterLevel': '12th-14th', 'undead': 'ghast'},
                              {'casterLevel': '15th-17th', 'undead': 'mummy'},
                              {'casterLevel': '18th or higher', 'undead': 'mohrg'}]},
      'mayCreate': {'lessPowerfulUndead': {'thanYourLevel': {'wouldAllow': {'ifYouChoose': True}}}},
      'createdUndead': {'notAutomatically': {'underTheControl': {'ofTheirAnimator': True}},
                        'commandAsItForms': {'ifYou': {'areCapableOf': {'commandingUndead': True}}}},
      'mustBeCast': {'atNight': True},
      'material': 'a clay pot filled with grave dirt and another filled with brackish '
                  'water; the spell must be cast on a dead body; a black onyx gem '
                  'worth at least 50 gp per HD of the undead to be created into the '
                  'mouth or eye socket of each corpse; the magic turns these gems into '
                  'worthless shells',
      'spellResistance': False}])
    spell('create-greater-undead',
    [{'operation': 'undead-creation',
      'applicationMode': 'adjudicate',
      'muchMorePotentThan': {'theAnimateDeadSpell': True},
      'creates': 'more powerful and intelligent sorts of undead: shadows, wraiths, '
                 'spectres, and devourers',
      'tierTable': {'basedOn': {'yourCasterLevel': True},
                    'tiers': [{'casterLevel': '15th or lower', 'undead': 'shadow'},
                              {'casterLevel': '16th-17th', 'undead': 'wraith'},
                              {'casterLevel': '18th-19th', 'undead': 'spectre'},
                              {'casterLevel': '20th or higher', 'undead': 'devourer'}]},
      'mayCreate': {'lessPowerfulUndead': {'thanYourLevel': {'wouldAllow': {'ifYouChoose': True}}}},
      'createdUndead': {'notAutomatically': {'underTheControl': {'ofTheirAnimator': True}},
                        'commandAsItForms': {'ifYou': {'areCapableOf': {'commandingUndead': True}}}},
      'mustBeCast': {'atNight': True},
      'material': 'a clay pot filled with grave dirt and another filled with brackish '
                  'water; the spell must be cast on a dead body; a black onyx gem '
                  'worth at least 50 gp per HD of the undead to be created into the '
                  'mouth or eye socket of each corpse; the magic turns these gems into '
                  'worthless shells',
      'spellResistance': False}])
    spell('curse-water',
    [{'operation': 'unholy-water',
      'applicationMode': 'adjudicate',
      'imbues': {'aFlask': {'pint': 1,
                            'of': {'water': {'infusedWith': {'negativeEnergy': {'turningItInto': {'unholyWater': True}}}}}}},
      'damages': {'goodOutsiders': {'theWay': {'holyWater': {'damages': {'undeadAndEvilOutsiders': True}}}}},
      'material': '5 pounds of powdered silver (worth 25 gp)',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveAppliesToObjects': True,
      'spellResistance': True}])
    spell('gentle-repose',
    [{'operation': 'corpse-preservation',
      'applicationMode': 'adjudicate',
      'preserves': {'theRemains': {'of': {'aDeadCreature': {'soThat': {'theyDoNot': {'decay': True}}}}}},
      'effectively': {'extends': {'theTimeLimit': {'on': {'raising': {'thatCreature': {'fromTheDead': {'see': {'theRaiseDeadSpell': True}}}}}}}},
      'daysSpent': {'underTheInfluence': {'doNotCount': {'againstTheTimeLimit': True}}},
      'also': {'makes': {'transporting': {'aFallenComrade': {'morePleasant': True}}}},
      'alsoWorksOn': {'severedBodyParts': True},
      'arcaneMaterial': 'a pinch of salt, and a copper piece for each eye the corpse '
                        'has (or had)',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveAppliesToObjects': True,
      'spellResistance': True}])
    spell('symbol-of-death',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': 150}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level or until it has '
                                    "affected 150 hit points' worth of creatures, "
                                    'whichever comes first'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '33 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 5,000 gp each',
      'saveType': 'fortitude',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'slays': {'oneOrMoreCreatures': {'withinFtOf': 60, 'theSymbol': True},
                           'whoseCombined': {'total': {'currentHitPoints': {'doNotExceed': 150}}}}}}], duration=False)
    spell('symbol-of-fear',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': 150}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level or until it has '
                                    "affected 150 hit points' worth of creatures, "
                                    'whichever comes first'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '31 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 1,000 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'allCreatures': {'withinFtOf': 60,
                                  'theSymbolOfFear': {'instead': {'become': {'panicked': {'duration': '1 '
                                                                                                      'round '
                                                                                                      'per '
                                                                                                      'caster '
                                                                                                      'level'}}}}}}}], duration=False)
    spell('symbol-of-pain',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': None}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '30 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 1,000 gp',
      'saveType': 'fortitude',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'eachCreatureWithin': {'theRadius': {'suffers': {'wrackingPains': {'impose': {'aPenalty': -4,
                                                                                               'on': ['attack '
                                                                                                      'rolls',
                                                                                                      'skill '
                                                                                                      'checks',
                                                                                                      'ability '
                                                                                                      'checks']}}}}},
                 'effectsLast': {'after': 'the creature moves farther than 60 feet '
                                          'from the symbol',
                                 'lasting': '1 hour'}},
      'noHitPointLimit': {'onceTriggered': {'simplyRemainsActive': '10 minutes per '
                                                                   'caster level'}}}], duration=False)
    spell('symbol-of-weakness',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': None}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '32 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 5,000 gp',
      'saveType': 'fortitude',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'everyCreatureWithin': {'ftOf': 60,
                                         'theSymbolOfWeakness': {'instead': {'suffers': {'cripplingWeakness': {'deals': {'strengthDamage': {'dice': '3d6'}}}}}}}},
      'noHitPointLimit': {'onceTriggered': {'simplyRemainsActive': '10 minutes per '
                                                                   'caster level'}}}], duration=False)

    spell('astral-projection',
    [{'operation': 'astral-projection',
      'applicationMode': 'adjudicate',
      'frees': {'yourSpirit': {'outOf': {'yourPhysicalBody': {'projecting': {'anAstralBody': {'onto': {'anotherPlane': {'altogether': True}}}}}}}},
      'fellowTravelers': {'astralFormsOf': {'otherWillingCreatures': True},
                          'provided': {'linkedIn': {'aCircle': {'withYou': {'atTheTimeOf': {'theCasting': True}}}}},
                          'dependentUpon': {'you': True},
                          'mustAccompany': {'you': {'atAllTimes': True}},
                          'ifSomethingHappensTo': {'you': {'yourCompanions': {'areStranded': {'whereverYouLeftThem': True}}}}},
      'physicalBody': {'leftBehind': {'onTheMaterialPlane': {'inAStateOf': {'suspendedAnimation': True}}}},
      'astralCopy': {'ofYou': {'andAllYou': {'wearOrCarry': {'ontoTheAstralPlane': True}}}},
      'travel': {'astrallyTo': {'anyOfTheseOtherPlanes': {'asYouWill': True}},
                 'entering': {'youLeave': {'theAstralPlane': {'forming': {'aNewPhysicalBody': {'andEquipment': {'on': {'thePlaneOfExistence': {'youHaveChosen': {'toEnter': True}}}}}}}}}},
      'silveryCord': {'connects': {'yourAstralBody': {'to': {'yourPhysicalBody': {'atAllTimes': {'whileOnTheAstralPlane': True}}}}},
                      'broken': {'youAre': {'killed': {'astrally': {'andPhysically': True}}}},
                      'veryFewThings': {'canDestroy': {'aSilverCord': True}},
                      'secondBody': {'theCord': {'remains': {'invisibly': {'attached': {'to': {'theNewBody': True}}}}}},
                      'slain': {'secondBodyOrAstralForm': {'theCord': {'returns': {'toYourBody': {'reviving': {'it': {'fromSuspendedAnimation': True}}}}}}}},
      'actionsOnTheAstralPlane': {'affectOnly': {'creaturesExisting': {'onTheAstralPlane': {'aPhysicalBody': {'mustBe': {'materialized': {'onOtherPlanes': True}}}}}}},
      'travelIndefinitely': {'bodiesWait': {'inSuspendedAnimation': {'until': {'youChoose': {'toReturn': {'yourSpirits': {'toThem': True}}}}}}},
      'spellEnds': {'when': {'youDesire': {'toEnd': {'it': True}}},
                    'terminatedBy': {'outsideMeans': ['dispel magic cast upon either '
                                                      'the physical body or the astral '
                                                      'form',
                                                      'the breaking of the silver cord',
                                                      'the destruction of your body '
                                                      'back on the Material Plane'],
                                     'destruction': {'kills': {'you': True}}}},
      'material': 'a jacinth worth at least 1,000 gp, plus a silver bar worth 5 gp for '
                  'each person to be affected',
      'targetRange': 'you plus one additional willing creature touched per two caster '
                     'levels',
      'spellResistance': True}], duration=False)
    spell('clone',
    [{'operation': 'clone',
      'applicationMode': 'adjudicate',
      'makes': {'anInertDuplicate': {'of': {'aCreature': True}}},
      'originalSlain': {'soul': {'immediately': {'transfers': {'to': {'theClone': {'creating': {'aReplacement': {'provided': {'theSoul': {'free': {'andWilling': {'toReturn': True}}}}}}}}}}},
                        'remains': {'become': {'inert': {'cannotThereafter': {'beRestored': {'toLife': True}}}}}},
      'naturalDeath': {'anyCloningAttempt': {'fails': True}},
      'requirements': {'pieceOfFlesh': {'volume': 'at least 1 cubic inch',
                                        'takenFrom': {'theOriginalCreatures': {'livingBody': True}},
                                        'needNotBe': {'fresh': True},
                                        'mustBe': {'keptFromRotting': True}},
                       'growth': {'inALaboratory': {'duration': '2d4 months'}}},
      'whenCompleted': {'theOriginalsSoul': {'enters': {'it': {'immediately': {'whenAlreadyDead': True}}}}},
      'clone': {'physicallyIdentical': True,
                'possesses': {'theSame': {'personality': {'andMemories': {'asTheOriginal': True}}}}},
      'raisedFromDead': {'treatAs': {'theOriginal': {'including': {'lossOf': {'oneLevel': {'orConstitutionPoints': 2,
                                                                                           'when': {'theOriginal': {'was': {'a1stLevelCharacter': True}}}}}}}}},
      'constitutionZero': {'theSpell': {'fails': True}},
      'levelLoss': {'whenTheOriginal': {'diedAtALowerLevel': {'theClone': {'endsUp': {'oneLevelBelow': {'theLevel': {'atWhich': {'theOriginal': {'died': True}}}}}}}}},
      'duplicates': {'body': {'andMind': True}, 'notEquipment': True},
      'grownWhileOriginalLives': {'resultingBody': {'merelyASoulless': {'bitOfInertFlesh': {'rots': {'ifNotPreserved': True}}}}},
      'material': 'the piece of flesh and various laboratory supplies (cost 1,000 gp)',
      'focus': 'special laboratory equipment (cost 500 gp)',
      'spellResistance': False}])
    spell('deathwatch',
    [{'operation': 'deathwatch',
      'applicationMode': 'adjudicate',
      'determines': {'theCondition': {'of': {'creaturesNearDeath': {'within': {'theSpellsRange': True}}}}},
      'instantlyKnow': {'eachCreatureWithin': {'theArea': {'isOneOf': ['dead',
                                                                       'fragile (alive '
                                                                       'and wounded, '
                                                                       'with 3 or '
                                                                       'fewer hit '
                                                                       'points left)',
                                                                       'fighting off '
                                                                       'death (alive '
                                                                       'with 4 or more '
                                                                       'hit points)',
                                                                       'undead',
                                                                       'neither alive '
                                                                       'nor dead (such '
                                                                       'as a '
                                                                       'construct)']}}},
      'seesThrough': {'anySpellOrAbility': {'thatAllows': {'creatures': {'toFeign': {'death': True}}}}},
      'targetRange': 'cone-shaped emanation',
      'spellResistance': False}])
    spell('magic-jar',
    [{'operation': 'soul-transfer',
      'applicationMode': 'adjudicate',
      'casting': {'youPlace': {'yourSoul': {'into': {'aGemOrLargeCrystal': {'knownAs': {'theMagicJar': True}}}},
                               'leaving': {'yourBody': {'lifeless': True}}}},
      'possession': {'attemptToTake': {'controlOf': {'aNearbyBody': {'forcing': {'itsSoul': {'into': {'theMagicJar': True}}}}}},
                     'fullRoundAction': True,
                     'blockedBy': ['protection from evil', 'a similar ward'],
                     'subject': {'success': {'on': {'aWill': {'save': {'avoids': {'it': True}}}}}},
                     'failure': {'leaves': {'yourLifeForce': {'inTheMagicJar': True}},
                                 'target': {'automatically': {'succeeds': {'on': {'furtherSavingThrows': {'ifYouAttempt': {'toPossess': {'itsBody': {'again': True}}}}}}}}}},
      'whileInTheJar': {'senseAndAttack': {'anyLifeForce': {'withinFtPerCasterLevel': 10,
                                                            'on': {'theSamePlane': {'ofExistence': True}}}},
                        'youDoNeed': {'lineOfEffect': {'fromTheJar': True}},
                        'cannotDetermine': {'exactCreatureTypes': {'orPositions': True}},
                        'group': {'sense': {'aDifferenceOf': {'hitDiceOrMore': 4}},
                                  'determine': {'positiveOrNegative': {'energy': True}}},
                        'undead': {'poweredBy': {'negativeEnergy': True},
                                   'onlySentient': {'have': {'orAre': {'souls': True}}}}},
      'strongerOrWeaker': {'whichParticular': {'determined': {'randomly': True}}},
      'successful': {'yourLifeForce': {'occupies': {'theHostBody': True}},
                     'hostsLifeForce': {'imprisoned': {'inTheMagicJar': True}},
                     'youKeep': ['intelligence',
                                 'wisdom',
                                 'charisma',
                                 'level',
                                 'class',
                                 'base attack bonus',
                                 'base save bonuses',
                                 'alignment',
                                 'mental abilities'],
                     'bodyRetains': ['strength',
                                     'dexterity',
                                     'constitution',
                                     'hit points',
                                     'natural abilities',
                                     'automatic abilities'],
                     'extraLimbs': {'noMoreAttacks': {'thanNormal': True}},
                     'cantActivate': {'theBodys': {'extraordinaryOrSupernatural': {'abilities': True}}},
                     'spellsAndSpellLike': {'doNotStayWith': {'theBody': True}}},
      'shifting': {'asAStandardAction': {'freely': {'fromAHost': {'toTheMagicJar': {'ifWithinRange': {'sending': {'theTrappedSoul': {'back': {'toItsBody': True}}}}}}}}},
      'spellEnds': {'when': {'youShift': {'fromTheJar': {'to': {'yourOwnBody': True}}}}},
      'hostSlain': {'withinRange': {'youReturn': {'toTheMagicJar': True},
                                    'theHostsLifeForce': {'departs': {'itIsDead': True}}},
                    'beyondRange': {'both': {'youAndTheHost': {'die': True}}},
                    'nowhereToGo': {'treatedAs': {'slain': True}}},
      'endsWhileInTheJar': {'youReturn': {'toYourBody': {'orDie': {'when': {'yourBody': {'outOfRangeOrDestroyed': True}}}}}},
      'endsWhileInAHost': {'youReturn': {'toYourBody': {'orDie': {'whenOutOfRange': {'ofYourCurrentPosition': True}}}},
                           'theSoulInTheJar': {'returns': {'toItsBody': {'orDies': {'whenOutOfRange': True}}}}},
      'destroyingTheReceptacle': {'ends': {'theSpell': True}},
      'dispellable': {'at': ['the magic jar', "the host's location"]},
      'focus': 'a gem or crystal worth at least 100 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: a failed possession attempt gives the '
                                'target automatic success on further saves',
      'spellResistance': True}], duration=False)
    spell('mark-of-justice',
    [{'operation': 'justice-mark',
      'applicationMode': 'adjudicate',
      'draws': {'anIndelibleMark': {'on': {'theSubject': True}}},
      'youState': {'someBehavior': {'thatWill': {'activate': {'theMark': True}}}},
      'whenActivated': {'theMark': {'curses': {'theSubject': True}}},
      'typically': {'criminalBehavior': {'activates': {'theMark': True}},
                    'youCanPick': {'anyAct': {'youPlease': True}}},
      'effect': {'identicalWith': {'theEffectOf': {'theBestowCurseSpell': True}}},
      'casting': {'minutes': 10,
                  'involves': {'writing': {'onTheTarget': True}},
                  'onlyOn': {'aCreature': {'willing': {'orRestrained': True}}}},
      'notDispellable': True,
      'removableBy': {'via': ['break enchantment',
                              'limited wish',
                              'miracle',
                              'remove curse',
                              'wish'],
                      'removeCurse': {'worksOnly': {'when': {'itsCasterLevel': {'equalOrHigher': {'yourMarkOfJustice': {'casterLevel': True}}}}}}},
      'restrictionsApply': {'regardless': {'ofWhether': {'theMark': {'hasActivated': True}}}},
      'spellResistance': True}])
    spell('soul-bind',
    [{'operation': 'soul-bind',
      'applicationMode': 'adjudicate',
      'draws': {'theSoul': {'outOf': {'aNewlyDeadBody': {'imprisoning': {'it': {'inside': {'aBlackSapphireGem': True}}}}}}},
      'subject': {'dead': {'noMoreThan': '1 round per caster level'}},
      'trappedSoul': {'cannotBeReturned': {'through': ['clone',
                                                       'raise dead',
                                                       'reincarnation',
                                                       'resurrection',
                                                       'true resurrection',
                                                       'miracle',
                                                       'wish']},
                      'freedOnlyBy': {'destroysTheGem': True, 'dispelsTheSpell': True},
                      'which': {'then': {'stillDead': True}}},
      'focus': 'a black sapphire of at least 1,000 gp value for every Hit Die '
               'possessed by the creature whose soul is to be bound; an under-valued '
               'gem shatters when the binding is attempted',
      'targetRange': 'corpse',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': False}])
    spell('speak-with-dead',
    [{'operation': 'corpse-interview',
      'applicationMode': 'adjudicate',
      'grants': {'theSemblanceOf': {'lifeAndIntellect': {'to': {'aCorpse': {'allowing': {'it': {'toAnswer': {'severalQuestions': {'youPut': {'toIt': True}}}}}}}}}},
      'questions': {'onePer': {'twoCasterLevels': True},
                    'unasked': {'wasted': {'when': {'theDuration': {'expires': True}}}}},
      'knowledge': {'limitedTo': {'whatTheCreature': {'knew': {'duringLife': {'including': {'theLanguages': {'itSpoke': {'ifAny': True}}}}}}}},
      'answers': {'usually': ['brief', 'cryptic', 'repetitive']},
      'alignment': {'ifDifferent': {'fromYours': {'theCorpse': {'gets': {'aWill': {'save': {'toResist': {'theSpell': {'asIf': {'itWere': {'alive': True}}}}}}}}}}},
      'recentCasting': {'withinThePastWeek': {'theNewSpell': {'fails': True}}},
      'corpse': {'anyAge': True,
                 'mustBe': {'mostlyIntact': {'toRespond': True}},
                 'damaged': {'mayGive': {'partialOrPartiallyCorrect': {'answers': True}},
                             'mustHave': {'aMouth': {'toSpeak': {'atAll': True}}}}},
      'notThePerson': {'theSoul': {'hasDeparted': True},
                       'drawsOn': {'theImprintedKnowledge': {'storedIn': {'theCorpse': True}}},
                       'retains': {'theImprintOf': {'theSoul': {'thatOnce': {'inhabited': {'it': True}}}}},
                       'cannot': {'learn': {'newInformation': True}},
                       'cannotEven': {'remember': {'beingQuestioned': True}}},
      'undeadCorpse': {'notAffected': True},
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: the corpse saves as if alive only if its '
                                'alignment differed from yours',
      'spellResistance': False}])
    spell('undeath-to-death',
    [{'operation': 'circle-of-death',
      'applicationMode': 'adjudicate',
      'destroys': {'undeadCreatures': {'asNoted': {'above': True}}},
      'slays': {'hdWorth': '1d4 per caster level',
                'maximumDice': '20d4',
                'of': 'undead creatures'},
      'affectedFirst': {'fewestHD': True,
                        'amongEqual': {'closestTo': {'theBursts': {'pointOfOrigin': True}}}},
      'noCreatureOf': {'hdOrMore': 9, 'canBeAffected': True},
      'insufficientHD': {'areWasted': True},
      'material': 'the powder of a crushed diamond worth at least 500 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True}])

    spell('drawmijs-instant-summons',
    [{'operation': 'prepared-summons',
      'applicationMode': 'adjudicate',
      'calls': {'someNonlivingItem': {'from': {'virtuallyAnyLocation': {'directly': {'toYourHand': True}}}}},
      'setup': {'mustFirst': {'place': {'yourArcaneMark': {'on': {'theItem': True}}}},
                'casting': {'magically': {'invisibly': {'inscribes': {'theItemsName': {'on': {'aSapphire': {'worthAtLeast': '1,000 '
                                                                                                                            'gp'}}}}}}}},
      'summoning': {'speak': {'aSpecialWord': {'setBy': {'you': {'whenTheSpellIsCast': True}}}},
                    'andCrush': {'theGem': True},
                    'theItem': {'appearsInstantly': {'inYourHand': True}},
                    'onlyYou': {'canUse': {'theGem': {'thisWay': True}}}},
      'possessedByAnother': {'theSpell': {'doesNotWork': True},
                             'youStillKnow': {'whoThePossessor': {'is': True},
                                              'roughlyWhere': {'thatCreature': {'isLocated': {'when': {'theSummons': {'occurs': True}}}}}}},
      'inscription': {'invisible': True,
                      'unreadable': {'exceptBy': {'readMagic': True},
                                     'toAnyone': {'but': {'you': True}}}},
      'crossPlanar': {'canBeSummoned': {'fromAnotherPlane': {'onlyIf': {'noOtherCreature': {'hasClaimed': {'ownership': True}}}}}},
      'material': 'a sapphire worth at least 1,000 gp',
      'targetRange': 'one object weighing 10 lb. or less whose longest dimension is 6 '
                     'ft. or less',
      'spellResistance': False}])
    spell('leomunds-secret-chest',
    [{'operation': 'ethereal-chest',
      'applicationMode': 'adjudicate',
      'hides': {'aChest': {'onTheEtherealPlane': {'forUpTo': 'sixty days',
                                                  'retrieval': {'atWill': True}}}},
      'capacity': {'cubicFeetOfMaterialPerCasterLevel': 1,
                   'regardlessOf': {'theChestsActualSize': {'whichIs': 'about 3 feet '
                                                                       'by 2 feet by 2 '
                                                                       'feet'}}},
      'livingCreaturesInside': {'chance': 75, 'outcome': 'the spell simply fails'},
      'retrieval': {'by': {'concentrating': {'aStandardAction': True}},
                    'theChest': {'appears': {'nextToYou': True}}},
      'theChest': {'exceptionallyWellCrafted': True,
                   'expensive': True,
                   'constructedBy': {'masterCrafters': True},
                   'costNeverLessThan': '5,000 gp',
                   'nonmagical': True,
                   'canBeFitted': {'with': ['locks',
                                            'wards',
                                            'and so on, just as any normal chest can '
                                            'be']},
                   'onlyOnePair': {'atAnyGivenTime': True,
                                   'evenAWishSpell': {'doesNotAllow': {'more': True}}}},
      'replica': {'tiny': True,
                  'sameMaterials': True,
                  'perfectInEveryDetail': True,
                  'cost': '50 gp',
                  'required': {'toRecall': {'theChest': True}}},
      'casting': {'while': {'touching': {'both': {'theChest': {'andTheReplica': True}}}}},
      'theChestVanishes': {'intoTheEtherealPlane': True},
      'afterSixtyDays': {'cumulativeChance': {'percentagePerDay': 5,
                                              'outcome': 'the chest is irretrievably '
                                                         'lost'}},
      'replicaLostOrDestroyed': {'noWay': {'toSummon': {'theLargeChest': {'back': True}}},
                                 'notEvenWith': {'aWishSpell': True},
                                 'although': {'anExtraplanarExpedition': {'mightBeMounted': {'toFind': {'it': True}}}}},
      'inhabitants': {'livingThings': {'eatSleepAge': {'normally': True}},
                      'theyDie': {'ifTheyRunOutOf': ['food',
                                                     'air',
                                                     'water',
                                                     'whatever they need to survive']}},
      'focus': 'the chest and its replica',
      'targetRange': 'one chest and up to 1 cu. ft. of goods per caster level',
      'spellResistance': False,
      'durationNote': "kind=manual 'Sixty days or until discharged': sixty-day cap "
                      'with the 5%-per-day cumulative loss after, retrieval at will by '
                      'concentrating'}], duration=False)
    spell('trap-the-soul',
    [{'operation': 'soul-trap',
      'applicationMode': 'adjudicate',
      'forces': {'aCreatures': {'lifeForce': {'andMaterialBody': {'into': {'aGem': True}}}}},
      'theGem': {'holds': {'theTrappedEntity': {'indefinitely': True,
                                                'orUntil': {'theGemIsBroken': {'releasing': {'theLifeForce': {'whichAllows': {'theMaterialBody': {'toReform': True}}}}}}}}},
      'freed': {'powerfulExtraplanarCreature': {'canBeRequired': {'toPerform': {'aService': {'immediately': {'uponBeingFreed': True}}}}},
                'otherwise': {'theCreature': {'goesFree': {'once': {'theGemImprisoningIt': {'isBroken': True}}}}}},
      'versions': {'spellCompletion': {'aStandardAction': {'speaking': {'itsFinalWord': {'asIf': {'castingARegularSpell': {'atTheSubject': True}}}}},
                                       'grants': {'spellResistance': {'ifAny': True},
                                                  'aWillSave': {'toAvoid': {'theEffect': True}}},
                                       'nameSpoken': {'too': {'spellResistance': {'ignored': True},
                                                              'saveDc': {'increasesBy': 2}}},
                                       'saveOrSrSuccessful': {'theGem': {'shatters': True}}},
                   'triggerObject': {'farMoreInsidious': True,
                                     'inscribedWith': {'theFinalSpellWord': True,
                                                       'theCreaturesName': True,
                                                       'theTriggerWord': True,
                                                       'when': {'theGem': {'isEnspelled': True}}},
                                     'aSympathySpell': {'canAlsoBe': {'placed': {'onTheTriggerObject': True}}},
                                     'acceptance': {'asSoonAs': {'theSubject': {'picksUpOrAccepts': {'theTriggerObject': {'itsLifeForce': {'automaticallyTransferred': {'toTheGem': True}}}}}},
                                                    'without': {'spellResistance': True,
                                                                'aSave': True}}}},
      'material': 'a gem worth at least 1,000 gp for every Hit Die of the creature to '
                  'be trapped; an under-valued gem shatters when the entrapment is '
                  'attempted',
      'focus': 'trigger object method only: a special trigger object prepared as '
               'described above',
      'targetRange': 'one creature',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: the Will save (and spell resistance) '
                                'applies to the spell-completion method only; the '
                                'trigger-object method transfers the soul with no save '
                                'and no spell resistance',
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'see text: spell resistance applies to the '
                                    'spell-completion method (ignored if the '
                                    "creature's name is spoken) and is bypassed "
                                    'entirely by the trigger-object method'}])

    spell('charm-person',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'threatenedOrAttackedSaveBonus': 5,
      'targetRange': 'One humanoid creature',
      'targetNote': 'Charmed: treats the caster as a trusted friend and ally (attitude '
                    'friendly).',
      'outcomes': {'failed': {'durationOneHourPerLevel': True,
                              'charmed': True,
                              'attitude': 'friendly',
                              'ordersRequireOpposedCharismaCheck': True,
                              'orderRetriesNotAllowed': True,
                              'suicidalOrObviouslyHarmfulOrdersNeverObeyed': True,
                              'threatByCasterOrAlliesBreaksSpell': True,
                              'commandsRequireSharedLanguage': True}},
      'duration': {'unit': 'hour', 'perCasterLevel': 1},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Charm Person'}}])
    spell('charm-animal',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'threatenedOrAttackedSaveBonus': 5,
      'targetRange': 'One animal',
      'targetNote': 'Charmed: treats the caster as a trusted friend and ally (attitude '
                    'friendly); affects a creature of the animal type.',
      'outcomes': {'failed': {'durationOneHourPerLevel': True,
                              'charmed': True,
                              'attitude': 'friendly',
                              'ordersRequireOpposedCharismaCheck': True,
                              'orderRetriesNotAllowed': True,
                              'suicidalOrObviouslyHarmfulOrdersNeverObeyed': True,
                              'threatByCasterOrAlliesBreaksSpell': True,
                              'commandsRequireSharedLanguage': True}},
      'duration': {'unit': 'hour', 'perCasterLevel': 1},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Charm Animal'}}])
    spell('charm-monster-mass',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'threatenedOrAttackedSaveBonus': 5,
      'targetRange': 'One or more creatures, no two of which can be more than 30 ft. '
                     'apart',
      'targetNote': 'Charmed: treats the caster as a trusted friend and ally (attitude '
                    'friendly); not restricted by creature type or size.',
      'verbalOnly': True,
      'notRestrictedByCreatureTypeOrSize': True,
      'affects': {'combinedHitDice': {'doNotExceed': {'twiceYourLevel': True},
                                      'orAtLeast': {'oneCreature': {'regardlessOf': {'hd': True}}}},
                  'tooManyPotentialTargets': {'choose': {'oneAtATime': {'until': {'youChoose': {'aCreature': {'withTooMany': {'hd': True}}}}}}}},
      'outcomes': {'failed': {'durationOneDayPerLevel': True,
                              'charmed': True,
                              'attitude': 'friendly',
                              'ordersRequireOpposedCharismaCheck': True,
                              'orderRetriesNotAllowed': True,
                              'suicidalOrObviouslyHarmfulOrdersNeverObeyed': True,
                              'threatByCasterOrAlliesBreaksSpell': True,
                              'commandsRequireSharedLanguage': True}},
      'duration': {'unit': 'day', 'perCasterLevel': 1},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Charm Monster, Mass'}}])
    spell('enthrall',
    [{'operation': 'captivation',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: creatures of a race or religion unfriendly '
                                'to yours save with a +4 bonus; creatures of 4+ HD or '
                                'Wisdom 16+ remain aware (indifferent) and gain a new '
                                'save if they witness actions they oppose',
      'spellResistance': True,
      'targetRange': 'Any number of creatures',
      'casting': {'requires': {'youSpeakOrSing': {'withoutInterruption': {'for': '1 '
                                                                                 'full '
                                                                                 'round'}}}},
      'thoseAffected': {'give': {'you': {'undividedAttention': {'ignoring': {'theirSurroundings': True}}}},
                        'attitude': 'friendly'},
      'unfriendlyRaceOrReligion': {'saveBonus': 4},
      'awareRemain': {'creaturesWith': {'hdOrMore': 4, 'orWisdomScoreOf': 16},
                      'attitude': 'indifferent',
                      'gainNewSave': {'when': {'witnessing': {'actions': {'itOpposes': True}}}}},
      'effectLasts': {'asLongAs': {'youSpeakOrSing': True}, 'maximum': '1 hour'},
      'whileYouSpeakOrSing': {'theyTakeNoAction': True},
      'afterwards': {'delayRounds': '1d3',
                     'while': {'theyDiscuss': {'theTopicOrPerformance': True}}},
      'lateEntrants': {'mustSave': {'orBecome': {'enthralled': True}}},
      'speechEnds': {'when': {'youLose': {'concentration': True},
                              'orDo': {'anythingOtherThan': {'speakingOrSinging': True}}},
                     'but': {'theDelay': {'stillApplies': True}}},
      'heckling': {'who': {'nonEnthralledWith': {'unfriendlyOrHostile': {'attitudes': True}}},
                   'collectiveCharismaCheck': {'tries': {'toEnd': {'theSpell': {'byJeeringAndHeckling': True}}}},
                   'uses': {'theCharismaBonus': {'of': {'theCreature': {'withTheHighestCharisma': {'inTheGroup': True}}}},
                            'others': {'mayAssist': {'withCharismaChecks': True}}},
                   'endsTheSpell': {'when': {'theCheckResult': {'beats': {'yourCharismaCheckResult': True}}}},
                   'oneChallengePerUse': True},
      'audienceAttacked': {'anyMember': {'theSpell': {'ends': True},
                                         'andAnyOvertlyHostileAct': {'hasTheSameEffect': True}},
                           'previouslyEnthralled': {'become': {'immediately': {'unfriendly': {'towardYou': True}}}},
                           'eachCreatureWith': {'hdOrMore': 4,
                                                'orWisdomScoreOf': 16,
                                                'become': {'hostile': True}}},
      'durationNote': "kind=manual '1 hour or less': lasts as long as you keep "
                      'speaking or singing to a 1-hour maximum, plus the 1d3-round '
                      'daze after the performance ends',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Enthrall'}}], duration=False)
    spell('symbol-of-persuasion',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': None}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '31 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 5,000 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'everyCreatureWithin': {'ftOf': 60,
                                         'theSymbolOfPersuasion': {'instead': {'becomes': {'charmed': {'byTheCaster': True,
                                                                                                       'asTheCharmMonsterSpell': True,
                                                                                                       'forDuration': '1 '
                                                                                                                      'hour '
                                                                                                                      'per '
                                                                                                                      'caster '
                                                                                                                      'level'}}}}}},
      'noHitPointLimit': {'onceTriggered': {'simplyRemainsActive': '10 minutes per '
                                                                   'caster level'}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Symbol of Persuasion'}}], duration=False)

    spell('animal-messenger',
    [{'operation': 'animal-errand',
      'applicationMode': 'adjudicate',
      'compels': {'aTinyAnimal': {'toGoTo': {'aSpotYouDesignate': True},
                                  'cannotBe': {'tamedOrTrainedBySomeoneElse': {'including': ['familiars',
                                                                                             'animal '
                                                                                             'companions']}}}},
      'luring': {'using': {'foodDesirableToTheAnimal': {'asALure': True}},
                 'itAdvances': {'andAwaits': {'yourBidding': True}}},
      'directions': {'mentallyImpress': {'aCertainPlace': {'wellKnownToYou': True},
                                         'orAnObviousLandmark': True},
                     'mustBeSimple': {'because': {'theAnimalDependsOn': {'yourKnowledge': True},
                                                  'cantFind': {'aDestination': {'onItsOwn': True}}}}},
      'carrying': {'youCanAttach': {'someSmallItemOrNote': True},
                   'itWaits': {'atTheDesignatedLocation': {'until': {'theDuration': {'expires': True}}},
                               'whereupon': {'resumes': {'itsNormalActivities': True}}},
                   'duringWaiting': {'allowsOthers': {'toApproach': {'andRemove': {'anyScrollOrToken': {'itCarries': True}}}}},
                   'recipientGains': {'noSpecialAbility': {'toCommunicate': {'withTheAnimal': True},
                                                           'orRead': {'anyAttachedMessage': True}}}},
      'material': 'a morsel of food the animal likes',
      'targetRange': 'One Tiny animal',
      'spellResistance': True,
      'savingThrowSeeTextNote': 'see text: the registry lists no save; the prose '
                                'states none',
      'durationNote': None,
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Animal Messenger'}}])
    spell('calm-animals',
    [{'operation': 'calming',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: dire animals and animals trained to attack '
                                'or guard get a saving throw; other animals are not '
                                'allowed one',
      'spellResistance': True,
      'soothesAndQuiets': {'animals': {'renderingThem': {'docile': True,
                                                         'harmless': True}}},
      'onlyOrdinaryAnimals': {'intelligenceScoresOf': [1, 2]},
      'subjects': {'allSameKind': True, 'withinFtOfEachOther': 30},
      'maxHitDiceAffected': {'dice': '2d4', 'plusCasterLevel': True},
      'saveAllowedOnlyFor': ['dire animals', 'animals trained to attack or guard'],
      'affectedCreatures': {'remainWhereTheyAre': True,
                            'doNot': {'attack': True, 'flee': True},
                            'notHelpless': True,
                            'defendThemselves': {'normally': {'ifAttacked': True}}},
      'anyThreat': {'breaksTheSpell': {'onTheThreatenedCreatures': True}},
      'targetRange': 'Animals within 30 ft. of each other',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Calm Animals'}}])
    spell('calm-emotions',
    [{'operation': 'calming',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'calms': {'agitatedCreatures': True},
      'youHave': {'noControl': {'overTheAffectedCreatures': True}},
      'canStop': {'ragingCreatures': {'fromFighting': True},
                  'joyousOnes': {'fromReveling': True}},
      'affectedCreatures': {'cannotTake': {'violentActions': {'althoughThey': {'canDefendThemselves': True}}},
                            'cannotDo': {'anythingDestructive': True}},
      'aggressiveActionAgainstOrDamageDealtTo': {'aCalmedCreature': {'immediatelyBreaksTheSpell': {'onAllCalmedCreatures': True}}},
      'automaticallySuppresses': {'butDoesNotDispel': True,
                                  'moraleBonusesGrantedBy': ['bless',
                                                             'good hope',
                                                             'rage'],
                                  'negating': ["a bard's ability to inspire courage",
                                               "a barbarian's rage ability"],
                                  'fearEffects': True,
                                  'removes': {'theConfusedCondition': {'fromAllTargets': True}}},
      'whileTheSpellLasts': {'aSuppressedSpellOrEffect': {'hasNoEffect': True}},
      'whenTheSpellEnds': {'theOriginalSpellOrEffect': {'takesHoldAgain': True,
                                                        'provided': {'itsDuration': {'hasNotExpired': True}}}},
      'targetRange': 'Creatures in a 20-ft.-radius spread',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Calm Emotions'}}])
    spell('command',
    [{'operation': 'verbal-command',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'verbalOnly': True,
      'youGive': {'theSubject': {'aSingleCommand': {'whichItObeys': {'toTheBestOfItsAbility': {'atItsEarliestOpportunity': True}}}}},
      'youMaySelectFrom': [{'approach': 'On its turn, the subject moves toward you as '
                                        'quickly and directly as possible for 1 round; '
                                        'it may do nothing but move during its turn '
                                        'and provokes attacks of opportunity for this '
                                        'movement as normal.'},
                           {'drop': 'On its turn, the subject drops whatever it is '
                                    "holding and can't pick up any dropped item until "
                                    'its next turn.'},
                           {'fall': 'On its turn, the subject falls to the ground and '
                                    'remains prone for 1 round; it may act normally '
                                    'while prone but takes any appropriate penalties.'},
                           {'flee': 'On its turn, the subject moves away from you as '
                                    'quickly as possible for 1 round; it may do '
                                    'nothing but move during its turn and provokes '
                                    'attacks of opportunity for this movement as '
                                    'normal.'},
                           {'halt': 'The subject stands in place for 1 round; it may '
                                    'not take any actions but is not considered '
                                    'helpless.'}],
      'ifTheSubjectCantCarryOut': {'yourCommand': {'onItsNextTurn': {'theSpellAutomaticallyFails': True}}},
      'targetRange': 'One living creature',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Command'}}])
    spell('command-greater',
    [{'operation': 'verbal-command',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'verbalOnly': True,
      'youGive': {'theSubject': {'aSingleCommand': {'whichItObeys': {'toTheBestOfItsAbility': {'atItsEarliestOpportunity': True}}}}},
      'youMaySelectFrom': [{'approach': 'On its turn, the subject moves toward you as '
                                        'quickly and directly as possible for 1 round; '
                                        'it may do nothing but move during its turn '
                                        'and provokes attacks of opportunity for this '
                                        'movement as normal.'},
                           {'drop': 'On its turn, the subject drops whatever it is '
                                    "holding and can't pick up any dropped item until "
                                    'its next turn.'},
                           {'fall': 'On its turn, the subject falls to the ground and '
                                    'remains prone for 1 round; it may act normally '
                                    'while prone but takes any appropriate penalties.'},
                           {'flee': 'On its turn, the subject moves away from you as '
                                    'quickly as possible for 1 round; it may do '
                                    'nothing but move during its turn and provokes '
                                    'attacks of opportunity for this movement as '
                                    'normal.'},
                           {'halt': 'The subject stands in place for 1 round; it may '
                                    'not take any actions but is not considered '
                                    'helpless.'}],
      'ifTheSubjectCantCarryOut': {'yourCommand': {'onItsNextTurn': {'theSpellAutomaticallyFails': True}}},
      'affectsUpTo': {'creaturesPerLevel': 1},
      'theActivities': {'continue': {'beyond1Round': True}},
      'repeatedSaves': {'atTheStartOf': {'eachCommandedCreaturesAction': {'afterTheFirst': True}},
                        'anotherWillSave': {'toAttemptToBreakFree': {'fromTheSpell': True}}},
      'eachCreature': {'mustReceive': {'theSameCommand': True}},
      'targetRange': 'One creature/level, no two of which can be more than 30 ft. '
                     'apart',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Command, Greater'}}])
    spell('deep-slumber',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'hitDicePool': 10,
      'poolAllocation': 'fewest-first-closest-first-wasted-remainder',
      'unlikeSleep': {'affectsHd': 10},
      'excludesCreatureTypes': ['construct', 'undead'],
      'refusesWhenActive': ['unconscious'],
      'wakeOnDamage': True,
      'wakeByStandardAction': True,
      'wakeNote': 'Slapping or wounding awakens an affected creature, but normal noise '
                  'does not; awakening a creature is a standard action (an application '
                  'of the aid another action).',
      'targetNote': 'Sleeping creatures are helpless.',
      'material': 'a pinch of fine sand, rose petals, or a live cricket',
      'targetRange': 'One or more living creatures within a 10-ft.-radius burst',
      'outcomes': {'failed': {'conditionId': 'helpless', 'permanent': True}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Deep Slumber'}}])
    spell('dominate-animal',
    [{'operation': 'mental-domination',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'directsWith': {'simpleCommands': ['Attack', 'Run', 'Fetch']},
      'ignoredCommands': {'suicidalOrSelfDestructive': {'including': {'anOrderToAttack': {'aCreatureTwoOrMoreSizeCategoriesLarger': {'thanTheDominatedAnimal': True}}}},
                          'areSimply': {'ignored': True}},
      'establishes': {'aMentalLink': {'betweenYouAndTheSubject': True}},
      'theAnimal': {'canBeDirected': {'bySilentMentalCommand': {'asLongAs': {'itRemainsInRange': True}}},
                    'youNeedNotSee': {'it': {'toControl': {'it': True}}},
                    'youDoNotReceive': {'directSensoryInput': True},
                    'butYouKnow': {'whatItIsExperiencing': True},
                    'yourIntelligenceDirects': {'it': {'soItMay': {'undertakeActions': {'normallyBeyond': {'itsOwnComprehension': True}}}}}},
      'exclusiveConcentration': {'onlyWhen': {'directing': {'somethingItNormallyCouldntDo': True}}},
      'changingInstructionsOrNewCommand': {'equivalentTo': 'redirecting a spell',
                                           'actionCost': 'move action'},
      'targetRange': 'One animal',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Dominate Animal'}}])
    spell('hold-animal',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'dismissible': True,
      'spellResistance': True,
      'affectsCreatureTypes': ['animal'],
      'unlikeHoldPerson': {'affects': 'an animal instead of a humanoid'},
      'escapeSave': {'onOwnTurn': 'each-round',
                     'actionCost': 'full-round',
                     'doesNotProvoke': True},
      'arcaneMaterial': 'a small, straight piece of iron',
      'targetRange': 'One animal',
      'targetNote': 'A winged creature who is paralyzed cannot flap its wings and '
                    'falls; a swimmer can\'t swim and may drown.',
      'outcomes': {'failed': {'conditionId': 'paralyzed',
                              'durationRoundsPerCasterLevel': 1}},
      'savingThrowSeeTextNote': 'see text: each round on its turn the subject may '
                                'attempt a new saving throw to end the effect',
      'durationNote': "kind=manual '1 round/level (D); see text': dismissible, "
                      'paralysis persists round-by-round with the per-turn escape save',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Hold Animal'}}], duration=False)
    spell('lullaby',
    [{'operation': 'drowsiness',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'anyCreatureWithinTheArea': {'thatFails': {'aWillSave': {'becomes': {'drowsyAndInattentive': True,
                                                                           'takingAPenalty': {'on': {'listenAndSpotChecks': -5,
                                                                                                     'willSavesAgainstSleepEffects': -2}}}}}},
      'penaltiesLast': {'while': {'theLullabyIsInEffect': True}},
      'lastsFor': {'asLongAs': {'theCasterConcentrates': True},
                   'plusUpTo': {'roundsPerCasterLevel': 1, 'thereafter': True}},
      'targetRange': 'Living creatures within a 10-ft.-radius burst',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Lullaby'}}])
    spell('zone-of-truth',
    [{'operation': 'truth-zone',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'creaturesWithin': {'theEmanationArea': {'orThoseWhoEnter': {'cantSpeak': {'anyDeliberateAndIntentionalLies': True}}}},
      'eachPotentiallyAffectedCreature': {'allowedASave': {'when': {'theSpellIsCast': True,
                                                                    'orWhenFirstEntering': {'theEmanationArea': True}}}},
      'affectedCreatures': {'areAware': {'ofThisEnchantment': True},
                            'mayAvoidAnswering': {'questionsToWhichTheyWouldNormallyRespondWithALie': True},
                            'orBeEvasive': {'asLongAs': {'theyRemainWithin': {'theBoundariesOfTheTruth': True}}}},
      'creaturesWhoLeave': {'theArea': {'freeToSpeak': {'asTheyChoose': True}}},
      'targetRange': '20-ft.-radius emanation',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Zone of Truth'}}])

    spell('suggestion',
    [{'operation': 'suggestion-compulsion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'influences': {'theTargetCreature': {'by': {'suggesting': {'aCourseOfActivity': {'limitedTo': 'a '
                                                                                                    'sentence '
                                                                                                    'or '
                                                                                                    'two'}}}}},
      'mustBeWarded': {'inSuchAManner': {'asTo': {'make': {'theActivity': {'sound': {'reasonable': True}}}}}},
      'askingFor': {'anObviouslyHarmfulAct': {'automaticallyNegates': {'theEffect': {'ofTheSpell': True}}}},
      'theSuggestedCourse': {'canContinue': {'forTheEntireDuration': True},
                             'ifCompletableInShorterTime': {'theSpellEnds': {'when': {'theSubject': {'finishes': {'whatItWasAskedToDo': True}}}}}},
      'conditionalTriggers': {'youCanInsteadSpecify': {'conditions': {'thatWillTrigger': {'aSpecialActivity': {'during': {'theDuration': True}}}}},
                              'ifNotMetBefore': {'theSpellDuration': {'expires': {'theActivityIsNotPerformed': True}}}},
      'aVeryReasonableSuggestion': {'causes': {'theSave': {'toBeMadeWithAPenalty': {'suchAs': [-1,
                                                                                               -2]}}}},
      'material': "a snake's tongue and either a bit of honeycomb or a drop of sweet "
                  'oil',
      'durationNote': "kind=manual '1 hour/level or until completed': the suggested "
                      'course can run the whole 1 hour/level or ends early when the '
                      'subject finishes the task',
      'targetRange': 'One living creature',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Suggestion'}}], duration=False)
    spell('suggestion-mass',
    [{'operation': 'suggestion-compulsion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'influences': {'theTargetCreature': {'by': {'suggesting': {'aCourseOfActivity': {'limitedTo': 'a '
                                                                                                    'sentence '
                                                                                                    'or '
                                                                                                    'two'}}}}},
      'mustBeWarded': {'inSuchAManner': {'asTo': {'make': {'theActivity': {'sound': {'reasonable': True}}}}}},
      'askingFor': {'anObviouslyHarmfulAct': {'automaticallyNegates': {'theEffect': {'ofTheSpell': True}}}},
      'theSuggestedCourse': {'canContinue': {'forTheEntireDuration': True},
                             'ifCompletableInShorterTime': {'theSpellEnds': {'when': {'theSubject': {'finishes': {'whatItWasAskedToDo': True}}}}}},
      'conditionalTriggers': {'youCanInsteadSpecify': {'conditions': {'thatWillTrigger': {'aSpecialActivity': {'during': {'theDuration': True}}}}},
                              'ifNotMetBefore': {'theSpellDuration': {'expires': {'theActivityIsNotPerformed': True}}}},
      'aVeryReasonableSuggestion': {'causes': {'theSave': {'toBeMadeWithAPenalty': {'suchAs': [-1,
                                                                                               -2]}}}},
      'material': "a snake's tongue and either a bit of honeycomb or a drop of sweet "
                  'oil',
      'durationNote': "kind=manual '1 hour/level or until completed': the suggested "
                      'course can run the whole 1 hour/level or ends early when the '
                      'subject finishes the task',
      'affectsMoreCreatures': True,
      'theSameSuggestion': {'appliesTo': {'allTheseCreatures': True}},
      'targetRange': 'One creature/level, no two of which can be more than 30 ft. '
                     'apart',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Suggestion, Mass'}}], duration=False)
    spell('dominate-person',
    [{'operation': 'mental-domination',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'affectsCreatureTypes': ['humanoid'],
      'controls': {'theActions': {'of': {'anyHumanoidCreature': {'through': {'aTelepathicLink': {'thatYouEstablish': {'with': {'theSubjectsMind': True}}}}}}}},
      'commonLanguage': {'youCanGenerallyForce': {'theSubject': {'toPerform': {'asYouDesire': {'within': {'theLimitsOf': {'itsAbilities': True}}}}}}},
      'noCommonLanguage': {'basicCommandsOnly': ['Come here',
                                                 'Go there',
                                                 'Fight',
                                                 'Stand still']},
      'youKnow': {'whatTheSubjectIsExperiencing': True},
      'youDoNotReceive': {'directSensoryInput': True},
      'norCanItCommunicate': {'telepathically': True},
      'aDominatedCreature': {'continuesToAttempt': {'toCarryOut': {'thatCommand': {'toTheExclusionOf': {'allOtherActivities': {'except': {'thoseNecessaryForDayToDaySurvival': ['sleeping',
                                                                                                                                                                                'eating',
                                                                                                                                                                                'and '
                                                                                                                                                                                'so '
                                                                                                                                                                                'forth']}}}}}}},
      'senseMotive': {'againstDc': 15,
                      'ratherThan': 25,
                      'becauseOf': {'thisLimitedRange': {'ofActivity': True}},
                      'determines': {'that': {'theSubjectsBehavior': {'isBeingInfluenced': {'by': {'anEnchantmentEffect': True}}}}}},
      'changingInstructions': {'equivalentTo': 'redirecting a spell',
                               'actionCost': 'move action'},
      'fullConcentration': {'aStandardAction': {'receive': {'fullSensoryInput': {'asInterpreted': {'by': {'theMindOf': {'theSubject': True}}}}},
                                                'youCantActually': {'seeThrough': {'theSubjectsEyes': True}}}},
      'subjectsResist': {'forcedToActAgainstItsNature': {'receivesANewSavingThrow': {'withABonus': 2}}},
      'selfDestructiveOrders': {'areNot': {'carriedOut': True}},
      'controlRange': {'unlimited': {'asLongAs': {'youAndTheSubject': {'areOn': {'theSamePlane': True}}}}},
      'youNeedNotSee': {'theSubject': {'toControl': {'it': True}}},
      'dailyConcentration': {'ifYouDontSpend': {'atLeast': '1 round',
                                                'concentratingOn': {'theSpell': {'eachDay': True}}},
                             'theSubject': {'receives': {'aNewSavingThrow': {'toThrowOff': {'theDomination': True}}}}},
      'protectionFromEvil': {'canPrevent': {'youFrom': {'exercising': {'control': True},
                                                        'using': {'theTelepathicLink': True}}},
                             'butNeither': {'preventsTheEstablishment': True,
                                            'dispelsIt': True}},
      'duration': {'unit': 'day', 'perCasterLevel': 1},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Dominate Person'}}])
    spell('demand',
    [{'operation': 'sending-suggestion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'partial',
      'spellResistance': True,
      'contacts': {'aParticularCreature': {'withWhich': {'youAre': {'familiar': True}}}},
      'message': {'twentyFiveWordsOrLess': True,
                  'including': {'theSuggestion': True},
                  'theSubject': {'recognizesYou': {'ifItKnowsYou': True},
                                 'canAnswer': {'inLikeManner': {'immediately': True}},
                                 'orGive': {'aShortReply': {'immediately': True}}}},
      'understanding': {'evenIf': {'theSubjectsIntelligenceScore': {'asLowAs': 1}}},
      'theSubjectIsNot': {'obligatedToActUponIt': {'inAnyManner': True}},
      'crossPlanar': {'percentageChance': 5,
                      'outcome': 'the sending does not arrive (local conditions on '
                                 'other planes may worsen this chance considerably)'},
      'theSuggestion': {'see': {'theSuggestionSpell': True},
                        'which': {'theSubject': {'doesItsBest': {'toCarryOut': True}}}},
      'aSuccessfulWillSave': {'negates': {'theSuggestionEffect': {'butNot': {'theContactItself': True}}}},
      'impossibleOrMeaningless': {'messageUnderstood': {'but': {'theSuggestion': {'isIneffective': True}}}},
      'arcaneMaterial': 'a short piece of fine copper wire',
      'material': 'a short piece of copper wire and some small part of the subject (a '
                  'hair, a bit of nail, or the like)',
      'durationNote': "kind=manual '1 round; see text': the sending lasts one round; "
                      'the suggestion endures per the suggestion spell',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Demand'}}], duration=False)
    spell('geas-quest',
    [{'operation': 'quest-geas',
      'applicationMode': 'adjudicate',
      'spellResistance': True,
      'verbalOnly': True,
      'noSavingThrow': True,
      'dismissible': True,
      'functionsSimilarlyTo': {'lesserGeas': {'except': {'itAffects': {'aCreatureOfAnyHd': True},
                                                         'allows': {'noSavingThrow': True}}}},
      'insteadOfAbilityPenalties': {'theSubjectTakes': {'damageEachDayItDoesNotAttemptToFollow': {'dice': '3d6'}}},
      'eachDay': {'mustMake': {'aFortitudeSavingThrow': {'orBecome': {'sickened': True}}}},
      'theseEffectsEnd': {'twentyFourHoursAfter': {'theCreature': {'attempts': {'toResume': {'theGeasQuest': True}}}}},
      'removeCurse': {'ends': {'it': {'onlyIf': {'itsCasterLevel': {'atLeastTwoHigher': {'than': {'yourCasterLevel': True}}}}}}},
      'breakEnchantment': {'doesNotEnd': {'it': True}},
      'endedBy': ['limited wish', 'miracle', 'wish'],
      'naming': {'bardsSorcerersAndWizards': {'callIt': 'geas'},
                 'clerics': {'callTheSameSpell': 'quest'}},
      'targetRange': 'One living creature',
      'durationNote': "kind=manual 'One day/level or until discharged (D)': one day "
                      'per caster level, dismissible, lasts until discharged',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Geas/Quest'}}], duration=False)
    spell('feeblemind',
    [{'operation': 'feeblemind',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'onFailedSave': {'intelligence': {'dropsTo': 1}, 'charisma': {'dropsTo': 1}},
      'theAffectedCreature': {'isUnableTo': {'useIntelligenceOrCharismaBasedSkills': True,
                                             'castSpells': True,
                                             'understandLanguage': True,
                                             'communicateCoherently': True},
                              'still': {'knowsWhoItsFriendsAre': True,
                                        'canFollow': {'them': True},
                                        'canEven': {'protect': {'them': True}}}},
      'remainsUntil': {'cancelledBy': ['heal', 'limited wish', 'miracle', 'wish']},
      'anArcaneSpellcaster': {'savePenalty': -4},
      'material': 'a handful of clay, crystal, glass, or mineral spheres',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Feeblemind'}}])
    spell('insanity',
    [{'operation': 'condition-delivery',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'suffers': {'aContinuousConfusionEffect': {'asTheSpell': True}},
      'behaviorRidesCondition': True,
      'outcomes': {'failed': {'conditionId': 'confused', 'continuous': True}},
      'removeCurse': {'doesNotRemove': {'it': True}},
      'restoredBy': ['greater restoration', 'heal', 'limited wish', 'miracle', 'wish'],
      'targetRange': 'One living creature',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Insanity'}}])
    spell('mind-fog',
    [{'operation': 'mind-fog',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'produces': {'aBank': {'of': {'thinMist': {'thatWeakens': {'theMentalResistance': {'ofThoseCaughtInIt': True}}}}}},
      'creaturesIn': {'take': {'aCompetencePenalty': {'on': {'wisdomChecks': -10,
                                                             'willSaves': -10}}}},
      'aCreatureThatSuccessfullySaves': {'isNotAffected': True,
                                         'needNotMake': {'furtherSaves': {'evenIf': {'itRemains': {'inTheFog': True}}}}},
      'affectedCreatures': {'takeThePenalty': {'asLongAsTheyRemain': {'inTheFog': True},
                                               'andFor': {'rounds': '2d6',
                                                          'thereafter': True}}},
      'theFog': {'stationary': True,
                 'lastsFor': '30 minutes',
                 'orUntil': {'dispersedBy': {'wind': True}},
                 'isThin': {'doesNotSignificantly': {'hamper': {'vision': True}}}},
      'windDispersal': {'moderate': {'mphAtLeast': 11, 'rounds': 4},
                        'strong': {'mphAtLeast': 21, 'rounds': 1}},
      'durationNote': "kind=manual '30 minutes and 2d6 rounds; see text': the fog "
                      'lasts 30 minutes (less under wind); the penalty persists 2d6 '
                      'rounds after leaving',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Mind Fog'}}], duration=False)

    spell('antipathy',
    [{'operation': 'antipathy-projection',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'partial',
      'spellResistance': True,
      'emanates': {'magicalVibrations': {'repelling': {'either': {'aSpecificKindOfIntelligentCreature': {'namedSpecifically': True},
                                                                  'orCreatures': {'ofAParticularAlignment': {'namedSpecifically': True}}},
                                                       'asDefinedBy': {'you': True}}}},
      'tooBroad': {'aCreatureSubtype': {'isNotSpecificEnough': True},
                   'likewise': {'theSpecificAlignment': {'mustBeNamed': True}}},
      'affectedCreatures': {'feel': {'anOverpoweringUrge': {'toLeave': {'theArea': True},
                                                            'orAvoid': {'theAffectedItem': True}}}},
      'theCompulsion': {'forces': {'abandoning': {'theAreaOrItem': True},
                                   'shunning': {'it': True},
                                   'neverWillinglyReturning': {'while': {'theSpellIsInEffect': True}}}},
      'aSuccessfulSave': {'letsItStay': {'inTheArea': True,
                                         'orTouch': {'theItem': True}},
                          'butFeels': {'uncomfortable': {'doingSo': True}},
                          'theDistractingDiscomfort': {'reduces': {'theCreaturesDexterityScoreBy': 4}}},
      'countersAndDispels': ['sympathy'],
      'arcaneMaterial': 'a lump of alum soaked in vinegar',
      'targetRange': 'One location (up to a 10-ft. cube/level) or one object',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Antipathy'}}])
    spell('sympathy',
    [{'operation': 'sympathy-projection',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: a successful save releases the creature, '
                                'but it must save again 1d6x10 minutes later; failure '
                                'compels it to return',
      'spellResistance': True,
      'emanates': {'magicalVibrations': {'attracting': {'either': {'aSpecificKindOfIntelligentCreature': {'namedSpecifically': True},
                                                                   'orCreatures': {'ofAParticularAlignment': {'namedSpecifically': True}}},
                                                        'asDefinedBy': {'you': True}}}},
      'tooBroad': {'aCreatureSubtype': {'isNotSpecificEnough': True},
                   'likewise': {'theSpecificAlignment': {'mustBeNamed': True}}},
      'affectedCreatures': {'feel': {'elatedAndPleased': {'toBeInTheArea': True},
                                     'orDesire': {'toTouchOrToPossess': {'theObject': True}}}},
      'theCompulsion': {'toStayInTheAreaOrTouchTheObject': {'isOverpowering': True}},
      'ifTheSaveIsSuccessful': {'theCreature': {'isReleased': {'fromTheEnchantment': True}},
                                'aSubsequentSave': {'mustBeMade': {'minutesLater': '1d6x10'}},
                                'ifThisSaveFails': {'theAffectedCreature': {'attemptsToReturn': {'toTheAreaOrObject': True}}}},
      'countersAndDispels': ['antipathy'],
      'material': '1,500 gp worth of crushed pearls and a drop of honey',
      'targetRange': 'One location (up to a 10-ft. cube/level) or one object',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Sympathy'}}])

    spell('silent-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Silent Image'},
      'durationNote': 'registry kind=concentration: the illusion lasts while you '
                      'concentrate'}], duration={'kind': 'concentration'})
    spell('minor-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'includes': {'someMinorSounds': True},
      'butNot': {'understandableSpeech': True},
      'durationNote': 'concentration plus 2 rounds',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Minor Image'}}])
    spell('major-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'includes': {'sound': True, 'smell': True, 'thermalIllusions': True},
      'whileConcentrating': {'youCanMove': {'theImage': {'within': {'theRange': True}}}},
      'theImageDisappears': {'whenStruck': {'byAnOpponent': True}},
      'unless': {'youCause': {'theIllusion': {'toReact': {'appropriately': True}}}},
      'durationNote': 'concentration plus 3 rounds',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Major Image'}}])
    spell('programmed-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'activates': {'when': {'aSpecificCondition': {'occurs': True}}},
      'includes': {'visual': True,
                   'auditory': True,
                   'olfactory': True,
                   'thermal': True,
                   'intelligibleSpeech': True},
      'trigger': {'youSet': {'whenCasting': {'theSpell': True},
                             'mayBe': {'aSpecialWord': True}},
                  'theEvent': {'asGeneralOrAsSpecificAndDetailed': {'asDesired': True},
                               'mustBeBasedOn': ['an audible trigger',
                                                 'a tactile trigger',
                                                 'an olfactory trigger',
                                                 'a visual trigger'],
                               'cannotBeBasedOn': {'someQualityNotNormallyObviousToTheSenses': {'suchAs': {'alignment': True}}}},
                  'seeMagicMouth': {'forMoreDetailsAboutSuchTriggers': True}},
      'material': 'a bit of fleece and jade dust worth 25 gp',
      'durationNote': 'registry kind=permanent: permanent until triggered, then 1 '
                      'round per caster level',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Programmed Image'}}])
    spell('persistent-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'includes': {'visual': True,
                   'auditory': True,
                   'olfactory': True,
                   'thermal': True},
      'followsAScript': {'determinedBy': {'you': True},
                         'withoutYourHavingToConcentrate': True},
      'canInclude': {'intelligibleSpeech': {'ifYouWish': True}},
      'material': 'a bit of fleece and several grains of sand',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Persistent Image'}}])
    spell('permanent-image',
    [{'operation': 'figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theVisualIllusion': {'of': {'anObjectCreatureOrForce': {'asVisualizedBy': {'you': True}}}}},
      'theIllusion': {'doesNotCreate': ['sound', 'smell', 'texture', 'temperature']},
      'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theSizeOfTheEffect': True}}}},
      'focus': 'a bit of fleece',
      'includes': {'visual': True,
                   'auditory': True,
                   'olfactory': True,
                   'thermal': True},
      'theSpellIs': {'permanent': True},
      'byConcentrating': {'youCanMove': {'theImage': {'within': {'theLimitsOf': {'theRange': True}}}}},
      'but': {'itIsStatic': {'whileYouAreNotConcentrating': True}},
      'material': 'a bit of fleece plus powdered jade worth 100 gp',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Permanent Image'}}])
    spell('ghost-sound',
    [{'operation': 'sound-figment',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'aVolumeOfSound': {'thatCan': {'rise': True,
                                                 'recede': True,
                                                 'approach': True,
                                                 'remainAtAFixedPlace': True}}},
      'soundType': {'chosenWhenCasting': True,
                    'cannotThereafterChange': {'theSoundsBasicCharacter': True}},
      'volume': {'asMuchNoiseAs': {'normalHumans': 4, 'perCasterLevel': True},
                 'maximumHumans': 20,
                 'possibleSounds': ['talking',
                                    'singing',
                                    'shouting',
                                    'walking',
                                    'marching',
                                    'running']},
      'volumeExamples': {'aHordeOfRatsRunningAndSqueaking': {'sameVolumeAs': 'eight '
                                                                             'humans '
                                                                             'running '
                                                                             'and '
                                                                             'shouting'},
                         'aRoaringLion': {'equalTo': 'the noise from sixteen humans'},
                         'aRoaringDireTiger': {'equalTo': 'the noise from twenty '
                                                          'humans'}},
      'canEnhance': {'theEffectiveness': {'of': {'aSilentImageSpell': True}}},
      'canBeMadePermanentWith': 'a permanency spell',
      'material': 'a bit of wool or a small lump of wax',
      'durationNote': '1 round/level (D), dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Ghost Sound'}}])
    spell('ventriloquism',
    [{'operation': 'voice-throw',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'makesYourVoice': {'orAnySoundYouCanNormallyMakeVocally': {'seemTo': {'issueFrom': {'someplaceElse': True}}}},
      'youCanSpeak': {'inAnyLanguageYouKnow': True},
      'hearers': {'anyoneWhoHearsAndRollsASuccessfulSave': {'recognizesItAsIllusory': True,
                                                            'butStillHears': {'it': True}}},
      'focus': 'a parchment rolled up into a small cone',
      'durationNote': '1 min/level (D), dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Ventriloquism'}}])
    spell('illusory-wall',
    [{'operation': 'false-surface',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'creates': {'theIllusion': {'of': ['a wall',
                                         'a floor',
                                         'a ceiling',
                                         'a similar surface']}},
      'appearsAbsolutelyReal': {'whenViewed': True},
      'butPhysicalObjects': {'canPassThrough': {'withoutDifficulty': True}},
      'whenUsedToHide': {'pitsTrapsOrNormalDoors': {'detectionAbilities': {'thatDoNotRequireSight': {'workNormally': True}}}},
      'touchOrAProbingSearch': {'reveals': {'theTrueNature': {'ofTheSurface': True}},
                                'suchMeasures': {'doNotCause': {'theIllusion': {'toDisappear': True}}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Illusory Wall'}}])
    spell('mirror-image',
    [{'operation': 'decoy-duplicates',
      'applicationMode': 'adjudicate',
      'target': 'self',
      'creates': {'severalIllusoryDuplicates': {'ofYou': {'makingIt': {'difficultForEnemies': {'toKnowWhichTargetToAttack': True}}}}},
      'theFigments': {'stayNearYou': True,
                      'disappearWhenStruck': True,
                      'separateFromYou': {'andRemainInACluster': {'eachWithinFtOf': 5,
                                                                  'atLeastOneOther': {'figmentOrYou': True}}},
                      'mayMoveThroughEachOther': True,
                      'mimicYourActions': {'pretending': ['to cast spells when you '
                                                          'cast a spell',
                                                          'to drink potions when you '
                                                          'drink a potion',
                                                          'to levitate when you '
                                                          'levitate',
                                                          'and so on']}},
      'youCanMove': {'intoAndThrough': {'aMirrorImage': True}},
      'indistinguishable': {'observers': {'cantUseVisionOrHearing': {'toTellWhichIsYou': True}}},
      'count': {'dice': '1d4', 'plusOnePerThreeCasterLevels': True, 'maximumTotal': 8},
      'attackResolution': {'enemiesMustSelect': {'fromAmong': {'indistinguishableTargets': True}},
                           'generallyRollRandomly': {'toSeeWhether': {'theSelectedTarget': {'isRealOrAFigment': True}}},
                           'anySuccessfulAttackAgainstAnImage': {'destroysIt': True},
                           'anImagesAc': {'equals': '10 + your size modifier + your '
                                                    'Dex modifier'},
                           'areaSpells': {'figmentsSeemToReactNormally': {'suchAs': {'lookingLikeTheyreBurnedOrDead': {'afterBeingHit': {'byAFireball': True}}}}}},
      'mergeAndSplit': {'whileMoving': {'youCan': {'mergeWith': {'andSplitOffFrom': {'figments': True}},
                                                   'soThat': {'enemiesWhoHaveLearnedWhichImageIsReal': {'areAgainConfound': True}}}}},
      'attackerMustBeAbleToSee': {'theImages': {'toBeFooled': True}},
      'noEffect': {'ifYouAreInvisible': True,
                   'ifAnAttackerShutsEyes': True,
                   'note': 'being unable to see carries the same penalties as being '
                           'blinded'},
      'fieldNote': 'saving throw and spell resistance omitted in source: left unstated '
                   '(review)',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Mirror Image'}}])
    spell('mislead',
    [{'operation': 'invisibility-plus-double',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'see text: none for the invisibility half; Will '
                                'disbelief (if interacted with) for the double',
      'spellResistance': False,
      'somaticOnly': True,
      'youBecome': {'invisible': {'as': 'improved invisibility (a glamer)'}},
      'anIllusoryDouble': {'ofYou': {'as': 'major image (a figment)',
                                     'appearsWithinRange': True,
                                     'movesAsYouDirect': {'requires': {'concentration': {'beginningOn': {'theFirstRound': {'afterTheCasting': True}}}}}},
                           'canAppearSuperimposed': {'overYourOwnBody': {'soThat': {'observersDontNotice': ['an '
                                                                                                            'image '
                                                                                                            'appearing',
                                                                                                            'you '
                                                                                                            'turning '
                                                                                                            'invisible']}}},
                           'movesAt': {'yourSpeed': True},
                           'canTalkAndGesture': {'asIfItWereReal': True},
                           'cannot': ['attack', 'cast spells'],
                           'thoughItCan': {'pretend': True}},
      'theDouble': {'lastsAsLongAs': {'youConcentrate': {'uponIt': True}},
                    'plusAdditionalRounds': 3,
                    'afterConcentrationCeases': {'continuesToCarryOut': {'theSameActivity': {'until': {'theDurationExpires': True}}}}},
      'theInvisibility': {'lasts': {'roundsPerLevel': 1},
                          'regardlessOfConcentration': True},
      'durationNote': 'kind=manual: 1 round/level (D) for the invisibility half and '
                      'concentration + 3 rounds for the double',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Mislead'}}], duration=False)

    spell('invisibility',
    [{'operation': 'invisibility-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveQualifier': 'harmless',
      'spellResistance': True,
      'spellResistanceQualifier': 'harmless',
      'becomes': {'invisible': {'vanishing': {'fromSight': {'evenFromDarkvision': True}}}},
      'gear': {'vanishesToo': {'ifRecipientIsACreatureCarryingGear': True}},
      'castOnSomeoneElse': {'neitherYouNorYourAllies': {'canSee': {'theSubject': {'unless': {'youCanNormallySee': {'invisibleThings': True},
                                                                                             'orEmploy': {'magic': {'toDoSo': True}}}}}}},
      'itemsDroppedOrPutDown': {'become': {'visible': True}},
      'itemsPickedUp': {'disappearIf': {'tuckedInto': {'theClothingOrPouches': {'wornByTheCreature': True}}}},
      'light': {'neverBecomesInvisible': True,
                'aSourceOfLightCan': {'becomeSo': True},
                'note': 'the effect is that of a light with no visible source'},
      'itemsExtendingMoreThanFtBecomeVisible': 10,
      'notMagicallySilenced': True,
      'otherConditionsCanRenderDetectable': {'suchAs': {'steppingIn': {'aPuddle': True}}},
      'spellEndsIfSubjectAttacks': {'anyCreature': True},
      'attackDefinition': {'includes': {'anySpellTargetingAFoe': True,
                                        'anySpellWhoseAreaOrEffectIncludesAFoe': True},
                           'foeDependsOn': {'theInvisibleCharactersPerceptions': True},
                           'doesNotInclude': {'actionsDirectedAtUnattendedObjects': True,
                                              'causingHarmIndirectly': True},
                           'indirectExamples': ['open doors',
                                                'talk',
                                                'eat',
                                                'climb stairs',
                                                'summon monsters and have them attack',
                                                'cut the ropes holding a rope bridge '
                                                'while enemies are on the bridge',
                                                'remotely trigger traps',
                                                'open a portcullis to release attack '
                                                'dogs'],
                           'allyOnlySpellsNotAttacks': {'suchAs': {'bless': {'specificallyAffectAlliesButNotFoes': {'evenWhenTheyIncludeFoes': {'inTheirArea': True}}}}}},
      'canBeMadePermanentWith': 'a permanency spell (on objects only)',
      'arcaneMaterial': 'an eyelash encased in a bit of gum arabic',
      'targetRange': 'you or a creature or object weighing no more than 100 lb./level',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Invisibility'}}])
    spell('invisibility-sphere',
    [{'operation': 'invisibility-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveQualifier': 'harmless',
      'spellResistance': True,
      'spellResistanceQualifier': 'harmless',
      'becomes': {'invisible': {'vanishing': {'fromSight': {'evenFromDarkvision': True}}}},
      'gear': {'vanishesToo': {'ifRecipientIsACreatureCarryingGear': True}},
      'castOnSomeoneElse': {'neitherYouNorYourAllies': {'canSee': {'theSubject': {'unless': {'youCanNormallySee': {'invisibleThings': True},
                                                                                             'orEmploy': {'magic': {'toDoSo': True}}}}}}},
      'itemsDroppedOrPutDown': {'become': {'visible': True}},
      'itemsPickedUp': {'disappearIf': {'tuckedInto': {'theClothingOrPouches': {'wornByTheCreature': True}}}},
      'light': {'neverBecomesInvisible': True,
                'aSourceOfLightCan': {'becomeSo': True},
                'note': 'the effect is that of a light with no visible source'},
      'itemsExtendingMoreThanFtBecomeVisible': 10,
      'notMagicallySilenced': True,
      'otherConditionsCanRenderDetectable': {'suchAs': {'steppingIn': {'aPuddle': True}}},
      'spellEndsIfSubjectAttacks': {'anyCreature': True},
      'attackDefinition': {'includes': {'anySpellTargetingAFoe': True,
                                        'anySpellWhoseAreaOrEffectIncludesAFoe': True},
                           'foeDependsOn': {'theInvisibleCharactersPerceptions': True},
                           'doesNotInclude': {'actionsDirectedAtUnattendedObjects': True,
                                              'causingHarmIndirectly': True},
                           'indirectExamples': ['open doors',
                                                'talk',
                                                'eat',
                                                'climb stairs',
                                                'summon monsters and have them attack',
                                                'cut the ropes holding a rope bridge '
                                                'while enemies are on the bridge',
                                                'remotely trigger traps',
                                                'open a portcullis to release attack '
                                                'dogs'],
                           'allyOnlySpellsNotAttacks': {'suchAs': {'bless': {'specificallyAffectAlliesButNotFoes': {'evenWhenTheyIncludeFoes': {'inTheirArea': True}}}}}},
      'canBeMadePermanentWith': 'a permanency spell (on objects only)',
      'arcaneMaterial': 'an eyelash encased in a bit of gum arabic',
      'confersInvisibilityOn': {'allCreaturesWithinFtOf': 10, 'ofTheRecipient': True},
      'theCenter': {'isMobile': {'withTheRecipient': True}},
      'thoseAffected': {'canSeeEachOtherAndThemselves': {'asIf': {'unaffectedByTheSpell': True}},
                        'movingOutOfTheArea': {'becomesVisible': True}},
      'creaturesMovingIn': {'doNotBecome': {'invisible': True}},
      'affectedCreaturesOtherThanRecipient': {'attackingNegates': {'theInvisibility': {'onlyForThemselves': True}}},
      'ifTheRecipientAttacks': {'theInvisibilitySphere': {'ends': True}},
      'targetRange': '10-ft.-radius emanation around the creature or object touched',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Invisibility Sphere'}}])
    spell('invisibility-greater',
    [{'operation': 'invisibility-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveQualifier': 'harmless',
      'spellResistance': True,
      'spellResistanceQualifier': 'harmless',
      'becomes': {'invisible': {'vanishing': {'fromSight': {'evenFromDarkvision': True}}}},
      'gear': {'vanishesToo': {'ifRecipientIsACreatureCarryingGear': True}},
      'castOnSomeoneElse': {'neitherYouNorYourAllies': {'canSee': {'theSubject': {'unless': {'youCanNormallySee': {'invisibleThings': True},
                                                                                             'orEmploy': {'magic': {'toDoSo': True}}}}}}},
      'itemsDroppedOrPutDown': {'become': {'visible': True}},
      'itemsPickedUp': {'disappearIf': {'tuckedInto': {'theClothingOrPouches': {'wornByTheCreature': True}}}},
      'light': {'neverBecomesInvisible': True,
                'aSourceOfLightCan': {'becomeSo': True},
                'note': 'the effect is that of a light with no visible source'},
      'itemsExtendingMoreThanFtBecomeVisible': 10,
      'notMagicallySilenced': True,
      'otherConditionsCanRenderDetectable': {'suchAs': {'steppingIn': {'aPuddle': True}}},
      'spellEndsIfSubjectAttacks': {'anyCreature': True},
      'attackDefinition': {'includes': {'anySpellTargetingAFoe': True,
                                        'anySpellWhoseAreaOrEffectIncludesAFoe': True},
                           'foeDependsOn': {'theInvisibleCharactersPerceptions': True},
                           'doesNotInclude': {'actionsDirectedAtUnattendedObjects': True,
                                              'causingHarmIndirectly': True},
                           'indirectExamples': ['open doors',
                                                'talk',
                                                'eat',
                                                'climb stairs',
                                                'summon monsters and have them attack',
                                                'cut the ropes holding a rope bridge '
                                                'while enemies are on the bridge',
                                                'remotely trigger traps',
                                                'open a portcullis to release attack '
                                                'dogs'],
                           'allyOnlySpellsNotAttacks': {'suchAs': {'bless': {'specificallyAffectAlliesButNotFoes': {'evenWhenTheyIncludeFoes': {'inTheirArea': True}}}}}},
      'canBeMadePermanentWith': 'a permanency spell (on objects only)',
      'arcaneMaterial': 'an eyelash encased in a bit of gum arabic',
      'unlikeInvisibility': {'theEffect': {'doesNotEndIf': {'theSubject': {'attacks': True}}}},
      'targetRange': 'you or creature touched',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Invisibility, Greater'}}])
    spell('invisibility-mass',
    [{'operation': 'invisibility-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveQualifier': 'harmless',
      'spellResistance': True,
      'spellResistanceQualifier': 'harmless',
      'becomes': {'invisible': {'vanishing': {'fromSight': {'evenFromDarkvision': True}}}},
      'gear': {'vanishesToo': {'ifRecipientIsACreatureCarryingGear': True}},
      'castOnSomeoneElse': {'neitherYouNorYourAllies': {'canSee': {'theSubject': {'unless': {'youCanNormallySee': {'invisibleThings': True},
                                                                                             'orEmploy': {'magic': {'toDoSo': True}}}}}}},
      'itemsDroppedOrPutDown': {'become': {'visible': True}},
      'itemsPickedUp': {'disappearIf': {'tuckedInto': {'theClothingOrPouches': {'wornByTheCreature': True}}}},
      'light': {'neverBecomesInvisible': True,
                'aSourceOfLightCan': {'becomeSo': True},
                'note': 'the effect is that of a light with no visible source'},
      'itemsExtendingMoreThanFtBecomeVisible': 10,
      'notMagicallySilenced': True,
      'otherConditionsCanRenderDetectable': {'suchAs': {'steppingIn': {'aPuddle': True}}},
      'spellEndsIfSubjectAttacks': {'anyCreature': True},
      'attackDefinition': {'includes': {'anySpellTargetingAFoe': True,
                                        'anySpellWhoseAreaOrEffectIncludesAFoe': True},
                           'foeDependsOn': {'theInvisibleCharactersPerceptions': True},
                           'doesNotInclude': {'actionsDirectedAtUnattendedObjects': True,
                                              'causingHarmIndirectly': True},
                           'indirectExamples': ['open doors',
                                                'talk',
                                                'eat',
                                                'climb stairs',
                                                'summon monsters and have them attack',
                                                'cut the ropes holding a rope bridge '
                                                'while enemies are on the bridge',
                                                'remotely trigger traps',
                                                'open a portcullis to release attack '
                                                'dogs'],
                           'allyOnlySpellsNotAttacks': {'suchAs': {'bless': {'specificallyAffectAlliesButNotFoes': {'evenWhenTheyIncludeFoes': {'inTheirArea': True}}}}}},
      'canBeMadePermanentWith': 'a permanency spell (on objects only)',
      'arcaneMaterial': 'an eyelash encased in a bit of gum arabic',
      'unlikeInvisibility': {'affectsMultipleCreatures': {'upToOnePerCasterLevel': True}},
      'targetRange': 'any number of creatures, no two of which can be more than 180 '
                     'ft. apart',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Invisibility, Mass'}}])
    spell('disguise-self',
    [{'operation': 'appearance-glamer',
      'applicationMode': 'adjudicate',
      'target': 'self',
      'makesYourself': {'includingClothingArmorWeaponsAndEquipment': {'lookDifferent': True}},
      'apparentChange': {'canSeem': {'oneFootShorterOrTaller': True,
                                     'thin': True,
                                     'fat': True,
                                     'orInBetween': True},
                         'cannotChange': {'yourBodyType': True},
                         'extentUpToYou': {'suchAs': ['add or obscure a minor feature',
                                                      'look like an entirely different '
                                                      'person']}},
      'doesNotProvide': {'theAbilitiesOrMannerisms': {'of': {'theChosenForm': True}}},
      'doesNotAlter': {'thePerceivedTactileOrAudibleProperties': {'ofYouOrYourEquipment': True}},
      'disguiseBonus': {'disguiseCheckBonus': 10,
                        'when': {'youUseThisSpellToCreateADisguise': True}},
      'aCreatureThatInteracts': {'getsAWillSave': {'toRecognize': {'itAsAnIllusion': True}}},
      'fieldNote': 'saving throw and spell resistance omitted in source: left unstated '
                   '(review)',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Disguise Self'}}])
    spell('misdirection',
    [{'operation': 'aura-redirect',
      'applicationMode': 'adjudicate',
      'spellResistance': False,
      'misdirects': {'theInformation': {'from': {'divinationSpellsThatRevealAuras': ['detect '
                                                                                     'evil',
                                                                                     'detect '
                                                                                     'magic',
                                                                                     'discern '
                                                                                     'lies',
                                                                                     'and '
                                                                                     'the '
                                                                                     'like']}}},
      'onCasting': {'youChoose': {'anotherObject': {'withinRange': True}}},
      'forTheDuration': {'theSubject': {'isDetectedAsIfItWere': {'theOtherObject': True}}},
      'noSaveForTheSubjects': {'neitherTheSubject': True, 'norTheOtherObject': True},
      'detectionSpells': {'provideInformationBasedOn': {'theSecondObject': {'ratherThan': {'theActualTarget': True}}},
                          'unless': {'theCasterOfTheDetection': {'succeedsOn': {'aWillSave': True}}}},
      'example': {'youCouldMakeYourselfDetectAs': {'aTree': {'ifOneWereWithinRangeAtCasting': True}},
                  'readAs': ['not evil',
                             'not lying',
                             'not magical',
                             'neutral in alignment']},
      'doesNotAffect': {'otherTypesOfDivinationMagic': ['augury',
                                                        'detect thoughts',
                                                        'clairaudience/clairvoyance',
                                                        'and the like']},
      'targetRange': 'one creature or object, up to a 10-ft. cube in size',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Misdirection'}}])
    spell('nystuls-magic-aura',
    [{'operation': 'aura-falsification',
      'applicationMode': 'adjudicate',
      'spellResistance': False,
      'alters': {'anItemsAura': {'soItRegistersTo': {'detectSpellsAndSimilarCapabilities': {'asOneOf': ['though '
                                                                                                        'it '
                                                                                                        'were '
                                                                                                        'nonmagical',
                                                                                                        'a '
                                                                                                        'magic '
                                                                                                        'item '
                                                                                                        'of '
                                                                                                        'a '
                                                                                                        'kind '
                                                                                                        'you '
                                                                                                        'specify',
                                                                                                        'the '
                                                                                                        'subject '
                                                                                                        'of '
                                                                                                        'a '
                                                                                                        'spell '
                                                                                                        'you '
                                                                                                        'specify']}}}},
      'identifyExamination': {'theExaminer': {'recognizesTheAuraIsFalse': {'andDetectsTheObjectsActualQualities': {'ifHeSucceedsOn': {'aWillSave': True}}}},
                              'otherwise': {'heBelieves': {'theAura': True},
                                            'noAmountOfTesting': {'reveals': {'theTrueMagic': True}}}},
      'exceptionalAuras': {'ifTheItemsOwnAuraIsExceptionallyPowerful': {'suchAs': {'anArtifact': True}},
                           'magicAura': {'doesntWork': True}},
      'masterworkNote': {'aMagicWeaponShieldOrArmor': {'mustBe': {'aMasterworkItem': True}},
                         'aSwordOfAverageMake': {'looksSuspicious': {'ifItHas': {'aMagicalAura': True}}}},
      'focus': 'a small square of silk that must be passed over the object that '
               'receives the aura',
      'targetRange': 'one touched object weighing up to 5 lb./level',
      'durationNote': 'one day per level (D), dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': "Nystul's Magic Aura"}}])
    spell('silence',
    [{'operation': 'silence-zone',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text or none (object): an unwilling creature '
                                'saves and may use spell resistance; items in '
                                'possession and sound-emitting magic items get saves '
                                'and SR; unattended objects and points in space do not',
      'spellResistance': True,
      'uponCasting': {'completeSilence': {'prevailsIn': {'theAffectedArea': True}}},
      'allSoundIsStopped': {'conversationImpossible': True,
                            'verbalComponentSpellsCannotBeCast': True,
                            'noNoiseWhatsoever': {'issuesFrom': True,
                                                  'enters': True,
                                                  'passesThrough': {'theArea': True}}},
      'placement': {'canBeCastOn': ['a point in space',
                                    'a mobile object',
                                    'a creature'],
                    'pointInSpace': {'theEffectIsStationary': True},
                    'onACreatureOrMobileObject': {'radiatesFromIt': {'andMoves': {'asItMoves': True}}}},
      'unwillingCreature': {'canAttempt': {'aWillSave': {'toNegateTheSpell': True}},
                            'canUse': {'spellResistance': {'ifAny': True}}},
      'itemsInPossessionOrSoundEmittingMagicItems': {'receive': {'theBenefitsOfSavesAndSpellResistance': True}},
      'unattendedObjectsAndPointsInSpace': {'doNot': {'receiveSavesOrSr': True}},
      'providesADefenseAgainst': ['sonic attacks', 'language-based attacks'],
      'targetRange': '20-ft.-radius emanation centered on a creature, object, or point '
                     'in space',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Silence'}}])

    spell('false-vision',
    [{'operation': 'scry-falsifier',
      'applicationMode': 'adjudicate',
      'spellResistance': False,
      'anyDivinationScryingSpell': {'usedToViewAnythingWithinTheArea': {'insteadReceives': {'aFalseImage': {'asTheMajorImageSpell': True,
                                                                                                            'definedByYou': {'atTheTimeOfCasting': True}}}}},
      'asLongAsTheDurationLasts': {'youCanConcentrate': {'toChange': {'theImage': {'asDesired': True}}}},
      'whileYouArentConcentrating': {'theImageRemains': {'static': True}},
      'arcaneMaterial': 'the ground dust of a piece of jade worth at least 250 gp, '
                        'sprinkled into the air when the spell is cast',
      'targetRange': '40-ft.-radius emanation',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'False Vision'}}])
    spell('hallucinatory-terrain',
    [{'operation': 'terrain-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'makesNaturalTerrain': {'lookSoundAndSmellLike': {'someOtherSortOfNaturalTerrain': True}},
      'structuresEquipmentAndCreatures': {'withinTheArea': {'areNot': {'hidden': True,
                                                                       'changedInAppearance': True}}},
      'material': 'a stone, a twig, and a bit of green plant',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Hallucinatory Terrain'}}])
    spell('mirage-arcana',
    [{'operation': 'terrain-glamer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'makesNaturalTerrain': {'lookSoundAndSmellLike': {'someOtherSortOfNaturalTerrain': True}},
      'structuresEquipmentAndCreatures': {'withinTheArea': {'areNot': {'hidden': True,
                                                                       'changedInAppearance': True}}},
      'material': 'a stone, a twig, and a bit of green plant',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Mirage Arcana'},
      'enablesYouToMake': {'anyArea': {'appearToBe': {'somethingOtherThanItIs': True}}},
      'theIllusion': {'includes': ['audible', 'visual', 'tactile', 'olfactory']},
      'unlikeHallucinatoryTerrain': {'theSpell': {'canAlter': {'theAppearanceOfStructures': True},
                                                  'orAddThemWhereNoneArePresent': True}},
      'still': {'cantDisguiseConcealOrAddCreatures': True,
                'note': 'creatures within the area might hide themselves within the '
                        'illusion just as they can hide themselves within a real '
                        'location'},
      'targetRange': 'one 20-ft. cube/level (S)',
      'durationNote': 'registry kind=elapsed with maintenance=concentration: '
                      'concentration plus 1 hour/level (D)'}])
    spell('leomunds-trap',
    [{'operation': 'false-trap',
      'applicationMode': 'adjudicate',
      'spellResistance': False,
      'makesALockOrOtherSmallMechanism': {'seemToBeTrapped': {'toAnyoneWhoCanDetectTraps': True}},
      'youPlaceItOn': ['a lock',
                       'a hinge',
                       'a hasp',
                       'a cork',
                       'a cap',
                       'a ratchet',
                       'any small mechanism or device'],
      'anyCharacterAbleToDetectTraps': {'orWhoUses': {'anySpellOrDevice': {'enablingTrapDetection': True}},
                                        'isCertainARealTrapExists': {'percentage': 100}},
      'theEffectIsIllusory': {'nothingHappensIf': {'theTrap': {'isSprung': True}}},
      'primaryPurpose': ['to frighten away thieves',
                         'to make them waste precious time'],
      'castingFailsIf': {'anotherLeomundsTrapIsActiveWithinFt': 50},
      'material': 'a piece of iron pyrite touched to the object to be trapped while '
                  'the object is sprinkled with a special dust requiring 50 gp to '
                  'prepare',
      'targetRange': 'object touched',
      'durationNote': 'permanent (D), dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': "Leomund's Trap"}}])
    spell('magic-mouth',
    [{'operation': 'triggered-mouth',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'saveQualifier': 'object',
      'spellResistance': True,
      'spellResistanceQualifier': 'object',
      'imbues': {'theChosenObjectOrCreature': {'with': {'anEnchantedMouth': {'suddenlyAppears': {'andSpeaks': {'itsMessage': {'theNextTime': {'aSpecifiedEvent': {'occurs': True}}}}}}}}},
      'theMessage': {'twentyFiveWordsOrFewer': True,
                     'anyLanguageKnownByYou': True,
                     'deliverableOver': 'a period of 10 minutes'},
      'theMouthCannot': ['utter verbal components',
                         'use command words',
                         'activate magical effects'],
      'itDoes': {'moveAccordingTo': {'theWordsArticulated': True},
                 'statueExample': {'theMouthOfTheStatue': {'wouldMove': {'andAppear': {'toSpeak': True}}}}},
      'canBePlacedOn': ['a tree', 'a rock', 'any other object or creature'],
      'functionsWhen': {'specificConditions': {'fulfilled': {'accordingTo': {'yourCommand': {'asSetInTheSpell': True}}}}},
      'commands': {'asGeneralOrAsDetailed': {'asDesired': True}},
      'triggerRules': {'onlyVisualAndAudibleTriggers': True,
                       'reactTo': {'whatAppearsToBeTheCase': True},
                       'disguisesAndIllusions': {'canFoolThem': True},
                       'normalDarkness': {'doesNotDefeat': {'aVisualTrigger': True}},
                       'magicalDarknessOrInvisibility': {'defeats': {'aVisualTrigger': True}},
                       'silentMovementOrMagicalSilence': {'defeats': {'anAudibleTrigger': True}},
                       'audibleTriggers': {'canBeKeyedTo': ['general types of noises',
                                                            'a specific noise',
                                                            'a specific spoken word']},
                       'actions': {'canServeAsTriggers': {'ifTheyAre': ['visible',
                                                                        'audible']}},
                       'cannotDistinguish': {'alignment': True,
                                             'level': True,
                                             'hitDice': True,
                                             'class': True,
                                             'exceptBy': {'externalGarb': True}}},
      'triggerRangeLimit': {'ftPerCasterLevel': 15,
                            'example': {'a6thLevelCaster': {'canCommand': {'triggersAsFarAs': 90}}},
                            'regardlessOfRange': {'theMouthCanRespondOnlyTo': ['visible '
                                                                               'or '
                                                                               'audible '
                                                                               'triggers',
                                                                               'actions '
                                                                               'in '
                                                                               'line '
                                                                               'of '
                                                                               'sight',
                                                                               'actions '
                                                                               'within '
                                                                               'hearing '
                                                                               'distance']}},
      'canBeMadePermanentWith': 'a permanency spell',
      'material': 'a small bit of honeycomb and jade dust worth 10 gp',
      'targetRange': 'one creature or object',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Magic Mouth'}}])
    spell('screen',
    [{'operation': 'scry-screen',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'see text: scrying attempts detect the stated image '
                                'with no save; direct observation may allow a save if '
                                'there is cause to disbelieve',
      'spellResistance': False,
      'combinesSeveralElements': {'toCreate': {'aPowerfulProtection': {'from': ['scrying',
                                                                                'direct '
                                                                                'observation']}}},
      'whenCasting': {'youDictate': {'whatWillAndWillNotBeObserved': {'inTheSpellsArea': True}},
                      'theIllusionMustBeStated': {'inGeneralTerms': True}},
      'onceTheConditionsAreSet': {'theyCannotBeChanged': True},
      'attemptsToScryTheArea': {'automaticallyDetect': {'theImage': {'statedByYou': True}},
                                'noSaveAllowed': True},
      'appropriateToTheIllusion': ['sight', 'sound'],
      'directObservation': {'mayAllowASave': {'asPerANormalIllusion': True},
                            'if': {'thereIsCauseToDisbelieve': {'whatIsSeen': True}}},
      'evenEnteringTheArea': {'doesNotCancelTheIllusion': True,
                              'orNecessarilyAllowASave': {'assuming': {'hiddenBeings': {'takeCareToStay': {'outOfTheWayOf': {'thoseAffectedByTheIllusion': {'noticingThem': True}}}}}}},
      'targetRange': '30-ft. cube/level (S)',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Screen'}}])
    spell('seeming',
    [{'makesYourself': {'includingClothingArmorWeaponsAndEquipment': {'lookDifferent': True}},
      'apparentChange': {'canSeem': {'oneFootShorterOrTaller': True,
                                     'thin': True,
                                     'fat': True,
                                     'orInBetween': True},
                         'cannotChange': {'yourBodyType': True},
                         'extentUpToYou': {'suchAs': ['add or obscure a minor feature',
                                                      'look like an entirely different '
                                                      'person']}},
      'doesNotProvide': {'theAbilitiesOrMannerisms': {'of': {'theChosenForm': True}}},
      'doesNotAlter': {'thePerceivedTactileOrAudibleProperties': {'ofYouOrYourEquipment': True}},
      'disguiseBonus': {'disguiseCheckBonus': 10,
                        'when': {'youUseThisSpellToCreateADisguise': True}},
      'aCreatureThatInteracts': {'getsAWillSave': {'toRecognize': {'itAsAnIllusion': True}}},
      'operation': 'group-appearance-glamer',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: Will negates for unwilling targets, Will '
                                'disbelief (if interacted with) for interactors',
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'see text: yes for unwilling targets, no for '
                                    'interactors',
      'exceptThatYouCanChangeTheAppearanceOf': {'otherPeople': True},
      'affectedCreatures': {'resumeTheirNormalAppearances': {'ifSlain': True}},
      'unwillingTargets': {'canNegate': {'theSpellsEffectOnThem': {'by': ['making Will '
                                                                          'saves',
                                                                          'with spell '
                                                                          'resistance']}}},
      'targetRange': 'one creature per two levels, no two of which can be more than 30 '
                     'ft. apart',
      'durationNote': '12 hours (D), dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Seeming'}}])
    spell('veil',
    [{'operation': 'group-appearance-glamer',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: unwilling targets negate via Will save or '
                                'SR; interactors attempt Will disbelief saves but SR '
                                "doesn't help",
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'see text: yes for unwilling targets; spell '
                                    "resistance doesn't help interactors",
      'instantlyChanges': {'theAppearanceOfTheSubjects': {'thenMaintains': {'thatAppearance': {'forTheSpellsDuration': True}}}},
      'youCanMakeTheSubjects': {'appearToBeAnythingYouWish': True},
      'theSubjects': {'lookFeelAndSmellJustLike': {'theCreaturesTheSpellMakesThemResemble': True},
                      'resumeTheirNormalAppearances': {'ifSlain': True}},
      'mustSucceedOn': {'aDisguiseCheck': {'toDuplicate': {'theAppearanceOfASpecificIndividual': True}}},
      'givesYouABonusOnTheCheck': 10,
      'unwillingTargets': {'canNegate': {'theSpellsEffectOnThem': {'by': ['making Will '
                                                                          'saves',
                                                                          'with spell '
                                                                          'resistance']}}},
      'thoseWhoInteract': {'canAttempt': {'willDisbeliefSaves': {'toSeeThrough': {'theGlamer': True}}},
                           'butSpellResistance': {'doesntHelp': True}},
      'targetRange': 'one or more creatures, no two of which can be more than 30 ft. '
                     'apart',
      'durationNote': 'registry kind=elapsed with maintenance=concentration: '
                      'concentration plus 1 hour/level (D)',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Veil'}}])
    spell('zone-of-silence',
    [{'operation': 'sound-manipulation-zone',
      'applicationMode': 'adjudicate',
      'fieldNote': 'saving throw and spell resistance omitted in source: left unstated '
                   '(review)',
      'manipulates': {'soundWaves': {'inYourImmediateVicinity': True}},
      'youAndThoseWithinTheArea': {'canConverseNormally': True},
      'noOneOutside': {'canHear': ['your voices', 'any other noises from within'],
                       'including': ['language-dependent spell effects',
                                     'sonic spell effects']},
      'theEffect': {'centeredOnYou': True, 'movesWithYou': True},
      'anyoneWhoEnters': {'immediatelyBecomes': {'subjectToItsEffects': True}},
      'thoseWhoLeave': {'areNoLonger': {'affected': True}},
      'note': {'aSuccessfulSpotCheck': {'toReadLips': {'canStillReveal': {'whatsSaidInside': {'aZoneOfSilence': True}}}}},
      'targetRange': '5-ft.-radius emanation centered on you',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Zone of Silence'}}])

    spell('shadow-conjuration',
    [{'operation': 'shadow-illusion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'varies; see text: disbelievers still get any save the '
                                "simulated spell allows, at this spell's level",
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'yes; see text: any effect created allows spell '
                                    'resistance even if the simulated spell does not',
      'uses': {'materialFromThePlaneOfShadow': {'toShape': {'quasiRealIllusions': {'of': ['one '
                                                                                          'or '
                                                                                          'more '
                                                                                          'creatures',
                                                                                          'objects',
                                                                                          'forces']}}}},
      'believers': {'affectedAtFullStrength': True},
      'interactingCreature': {'canMakeAWillSave': {'toRecognize': {'itsTrueNature': True}}},
      'damagingSpells': {'haveNormalEffects': {'unless': {'theAffectedCreature': {'succeedsOn': {'aWillSave': True}}}}},
      'disbelievingCreatures': {'takeOnlyFractionDamage': {'fraction': 0.2,
                                                           'fromTheAttack': True},
                                'specialEffectOtherThanDamage': {'onlyPercentLikely': 20}},
      'simulatedSave': {'anAffectedCreatureIsAlsoAllowed': {'anySaveTheSimulatedSpellAllows': True},
                        'butTheSaveDcIsSetAccordingTo': {'thisSpellsLevel': 5,
                                                         'ratherThan': {'theSpellsNormalLevel': True}}},
      'shadowObjects': {'haveNormalEffects': {'exceptAgainst': {'thoseWhoDisbelieveThem': True}}},
      'againstDisbelievers': {'theyArePercentLikelyToWork': 20},
      'shadowCreature': {'hitPoints': {'oneFifthOfANormalCreature': True,
                                       'regardlessOfRecognition': True},
                         'dealsNormalDamage': {'andHasAllNormalAbilitiesAndWeaknesses': True},
                         'againstARecognizer': {'damageIsPercentNormal': 20,
                                                'specialAbilitiesNotDealingLethalDamage': {'onlyPercentLikely': 20},
                                                'note': 'roll for each use and each '
                                                        'affected character '
                                                        'separately'},
                         'acBonuses': {'oneFifthAsLarge': True}},
      'aCreatureThatSucceedsOnItsSave': {'sees': {'transparentImages': {'superimposedOn': {'vagueShadowyForms': True}}}},
      'objectsAutomaticallySucceed': {'onTheirWillSaves': {'againstThisSpell': True}},
      'mimics': {'anySorcererOrWizard': {'conjurationSummoningOrCreation': {'spellOfLevelOrLower': 3}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shadow Conjuration'},
      'durationNote': "kind=manual 'See text': duration/range/effect vary by the "
                      'simulated conjuration'}],
        duration=False)
    spell('shadow-conjuration-greater',
    [{'operation': 'shadow-illusion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'varies; see text: disbelievers still get any save the '
                                "simulated spell allows, at this spell's level",
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'yes; see text: any effect created allows spell '
                                    'resistance even if the simulated spell does not',
      'uses': {'materialFromThePlaneOfShadow': {'toShape': {'quasiRealIllusions': {'of': ['one '
                                                                                          'or '
                                                                                          'more '
                                                                                          'creatures',
                                                                                          'objects',
                                                                                          'forces']}}}},
      'believers': {'affectedAtFullStrength': True},
      'interactingCreature': {'canMakeAWillSave': {'toRecognize': {'itsTrueNature': True}}},
      'damagingSpells': {'haveNormalEffects': {'unless': {'theAffectedCreature': {'succeedsOn': {'aWillSave': True}}}}},
      'disbelievingCreatures': {'takeOnlyFractionDamage': {'fraction': 0.2,
                                                           'fromTheAttack': True},
                                'specialEffectOtherThanDamage': {'onlyPercentLikely': 20}},
      'simulatedSave': {'anAffectedCreatureIsAlsoAllowed': {'anySaveTheSimulatedSpellAllows': True},
                        'butTheSaveDcIsSetAccordingTo': {'thisSpellsLevel': 5,
                                                         'ratherThan': {'theSpellsNormalLevel': True}}},
      'shadowObjects': {'haveNormalEffects': {'exceptAgainst': {'thoseWhoDisbelieveThem': True}}},
      'againstDisbelievers': {'theyArePercentLikelyToWork': 20},
      'shadowCreature': {'hitPoints': {'oneFifthOfANormalCreature': True,
                                       'regardlessOfRecognition': True},
                         'dealsNormalDamage': {'andHasAllNormalAbilitiesAndWeaknesses': True},
                         'againstARecognizer': {'damageIsPercentNormal': 20,
                                                'specialAbilitiesNotDealingLethalDamage': {'onlyPercentLikely': 20},
                                                'note': 'roll for each use and each '
                                                        'affected character '
                                                        'separately'},
                         'acBonuses': {'oneFifthAsLarge': True}},
      'aCreatureThatSucceedsOnItsSave': {'sees': {'transparentImages': {'superimposedOn': {'vagueShadowyForms': True}}}},
      'objectsAutomaticallySucceed': {'onTheirWillSaves': {'againstThisSpell': True}},
      'mimics': {'anySorcererOrWizard': {'conjurationSummoningOrCreation': {'spellOfLevelOrLower': 6}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shadow Conjuration, Greater'},
      'durationNote': "kind=manual 'See text': duration/range/effect vary by the "
                      'simulated conjuration',
      'againstNonbelievers': {'damageFraction': 0.6,
                              'nondamagingEffectsPercentLikely': 60}}],
        duration=False)
    spell('shades',
    [{'operation': 'shadow-illusion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'varies; see text: disbelievers still get any save the '
                                "simulated spell allows, at this spell's level",
      'spellResistance': True,
      'spellResistanceSeeTextNote': 'yes; see text: any effect created allows spell '
                                    'resistance even if the simulated spell does not',
      'uses': {'materialFromThePlaneOfShadow': {'toShape': {'quasiRealIllusions': {'of': ['one '
                                                                                          'or '
                                                                                          'more '
                                                                                          'creatures',
                                                                                          'objects',
                                                                                          'forces']}}}},
      'believers': {'affectedAtFullStrength': True},
      'interactingCreature': {'canMakeAWillSave': {'toRecognize': {'itsTrueNature': True}}},
      'damagingSpells': {'haveNormalEffects': {'unless': {'theAffectedCreature': {'succeedsOn': {'aWillSave': True}}}}},
      'disbelievingCreatures': {'takeOnlyFractionDamage': {'fraction': 0.2,
                                                           'fromTheAttack': True},
                                'specialEffectOtherThanDamage': {'onlyPercentLikely': 20}},
      'simulatedSave': {'anAffectedCreatureIsAlsoAllowed': {'anySaveTheSimulatedSpellAllows': True},
                        'butTheSaveDcIsSetAccordingTo': {'thisSpellsLevel': 5,
                                                         'ratherThan': {'theSpellsNormalLevel': True}}},
      'shadowObjects': {'haveNormalEffects': {'exceptAgainst': {'thoseWhoDisbelieveThem': True}}},
      'againstDisbelievers': {'theyArePercentLikelyToWork': 20},
      'shadowCreature': {'hitPoints': {'oneFifthOfANormalCreature': True,
                                       'regardlessOfRecognition': True},
                         'dealsNormalDamage': {'andHasAllNormalAbilitiesAndWeaknesses': True},
                         'againstARecognizer': {'damageIsPercentNormal': 20,
                                                'specialAbilitiesNotDealingLethalDamage': {'onlyPercentLikely': 20},
                                                'note': 'roll for each use and each '
                                                        'affected character '
                                                        'separately'},
                         'acBonuses': {'oneFifthAsLarge': True}},
      'aCreatureThatSucceedsOnItsSave': {'sees': {'transparentImages': {'superimposedOn': {'vagueShadowyForms': True}}}},
      'objectsAutomaticallySucceed': {'onTheirWillSaves': {'againstThisSpell': True}},
      'mimics': {'sorcererAndWizard': {'conjuration': {'spellsOfLevelOrLower': 8}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shades'},
      'durationNote': "kind=manual 'See text': duration/range/effect vary by the "
                      'simulated conjuration',
      'againstNonbelievers': {'damageFraction': 0.8,
                              'nondamagingEffectsPercentLikely': 80}}],
        duration=False)
    spell('shadow-evocation',
    [{'operation': 'shadow-illusion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': True,
      'taps': {'energyFromThePlaneOfShadow': {'toCast': {'aQuasiRealIllusoryVersion': {'of': {'aSorcererOrWizardEvocationSpell': {'ofLevelOrLower': 4}}}}},
               'multiLevelSpells': {'useTheBestOneApplicableToYou': True}},
      'damagingSpells': {'haveNormalEffects': {'unless': {'anAffectedCreature': {'succeedsOn': {'aWillSave': True}}}}},
      'disbelievingCreatures': {'takeOnlyOneFifthDamage': {'fromTheAttack': True},
                                'specialEffectOtherThanDamage': {'oneFifthAsStrongIfApplicable': True,
                                                                 'orOnlyPercentLikely': 20}},
      'recognizedAsShadowEvocation': {'aDamagingSpellDealsOnlyFractionDamage': {'fraction': 0.2}},
      'simulatedSave': {'anAffectedCreatureIsAlsoAllowed': {'anySaveOrSpellResistanceTheSimulatedSpellAllows': True},
                        'butTheSaveDcIsSetAccordingTo': {'thisSpellsLevel': 5,
                                                         'ratherThan': {'theSpellsNormalLevel': True}}},
      'nondamagingEffects': {'haveNormalEffects': {'exceptAgainst': {'thoseWhoDisbelieveThem': True}}},
      'againstDisbelievers': {'theyHave': {'noEffect': True}},
      'objectsAutomaticallySucceed': {'onTheirWillSaves': {'againstThisSpell': True}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shadow Evocation'},
      'durationNote': "kind=manual 'See text': duration/range/effect vary by the "
                      'simulated evocation'}],
        duration=False)
    spell('shadow-evocation-greater',
    [{'operation': 'shadow-illusion',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': True,
      'taps': {'energyFromThePlaneOfShadow': {'toCast': {'aQuasiRealIllusoryVersion': {'of': {'aSorcererOrWizardEvocationSpell': {'ofLevelOrLower': 4}}}}},
               'multiLevelSpells': {'useTheBestOneApplicableToYou': True}},
      'damagingSpells': {'haveNormalEffects': {'unless': {'anAffectedCreature': {'succeedsOn': {'aWillSave': True}}}}},
      'disbelievingCreatures': {'takeOnlyOneFifthDamage': {'fromTheAttack': True},
                                'specialEffectOtherThanDamage': {'oneFifthAsStrongIfApplicable': True,
                                                                 'orOnlyPercentLikely': 20}},
      'recognizedAsShadowEvocation': {'aDamagingSpellDealsOnlyFractionDamage': {'fraction': 0.2}},
      'simulatedSave': {'anAffectedCreatureIsAlsoAllowed': {'anySaveOrSpellResistanceTheSimulatedSpellAllows': True},
                        'butTheSaveDcIsSetAccordingTo': {'thisSpellsLevel': 5,
                                                         'ratherThan': {'theSpellsNormalLevel': True}}},
      'nondamagingEffects': {'haveNormalEffects': {'exceptAgainst': {'thoseWhoDisbelieveThem': True}}},
      'againstDisbelievers': {'theyHave': {'noEffect': True}},
      'objectsAutomaticallySucceed': {'onTheirWillSaves': {'againstThisSpell': True}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shadow Evocation, Greater'},
      'durationNote': "kind=manual 'See text': duration/range/effect vary by the "
                      'simulated evocation',
      'enablesYouToCreate': {'partiallyRealIllusoryVersions': {'ofSorcererOrWizardEvocationSpellsOfLevelOrLower': 7}},
      'ifRecognizedAsGreaterShadowEvocation': {'aDamagingSpellDealsOnlyFractionDamage': {'fraction': 0.6}}}],
        duration=False)
    spell('shadow-walk',
    [{'operation': 'shadow-travel',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'requires': {'anAreaOf': {'shadowyIllumination': True}},
      'youAndAnyCreatureYouTouch': {'transportedAlong': {'aCoilingPathOfShadowstuff': {'toTheEdgeOf': {'theMaterialPlane': {'whereItBorders': {'thePlaneOfShadow': True}}}}},
                                    'theEffectLargelyIllusory': True,
                                    'butThePathQuasiReal': True},
      'companions': {'moreThanOneAllowed': {'subjectTo': {'yourLevelLimit': True}},
                     'allMustBe': {'touchingEachOther': True}},
      'inTheRegionOfShadow': {'moveAt': '50 miles per hour',
                              'movingNormallyOnTheBorders': True,
                              'muchMoreRapidlyRelativeTo': {'theMaterialPlane': True},
                              'travelTrick': {'stepOntoThePlaneOfShadow': {'moveTheDesiredDistance': {'thenStepBackOnto': {'theMaterialPlane': True}}}}},
      'blurringOfReality': {'cantMakeOutDetails': {'ofTheTerrainOrAreas': {'youPassOverDuringTransit': True}},
                            'cantPredictPerfectly': {'whereYourTravelWillEnd': True},
                            'impossibleToJudgeDistances': {'makingTheSpellVirtuallyUselessFor': ['scouting',
                                                                                                 'spying']}},
      'whenTheSpellEffectEnds': {'youAreShunted': {'feet': '1d10x100',
                                                   'direction': 'random horizontal',
                                                   'from': 'your desired endpoint',
                                                   'ifWithinASolidObject': {'shunted': '1d10x1,000 '
                                                                                       'feet '
                                                                                       'in '
                                                                                       'the '
                                                                                       'same '
                                                                                       'direction'},
                                                   'ifStillWithinASolidObject': {'shuntedTo': {'theNearestEmptySpace': True},
                                                                                 'theStrainRendersEachCreature': {'fatigued': {'noSave': True}}}}},
      'planeBorderTransit': {'canTravelTo': {'otherPlanesThatBorderOn': {'thePlaneOfShadow': True}},
                             'requires': {'theTransitOfThePlaneOfShadow': {'duration': '1d4 '
                                                                                       'hours'}}},
      'touchedCreatures': {'alsoMakeTheTransition': {'to': {'theBordersOf': {'thePlaneOfShadow': True}}}},
      'theyMay': ['follow you',
                  'wander off through the plane',
                  'stumble back into the Material Plane'],
      'lostOrAbandoned': {'fiftyPercentChance': True},
      'unwillingCreatures': {'receive': {'aWillSavingThrow': {'negatingTheEffect': {'ifSuccessful': True}}}},
      'targetRange': 'up to one touched creature per level',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Shadow Walk'}}])
    spell('project-image',
    [{'operation': 'projected-image',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'spellResistance': False,
      'taps': {'energyFromThePlaneOfShadow': {'toCreate': {'aQuasiRealIllusoryVersionOfYourself': True}}},
      'theProjectedImage': {'looksSoundsAndSmellsLikeYou': True,
                            'isIntangible': True,
                            'mimicsYourActions': {'includingSpeech': True,
                                                  'unlessYouDirectIt': {'toActDifferently': {'actionCost': 'move '
                                                                                                           'action'}}}},
      'senses': {'canSeeThroughItsEyes': {'andHearThroughItsEars': {'asIfYouWere': {'standingWhereItIs': True}}},
                 'switchSenses': {'duringYourTurn': {'fromUsingItsSenses': {'toUsingYourOwn': {'orBack': {'again': {'asA': {'freeAction': True}}}}}}}},
      'whileUsingItsSenses': {'yourBody': {'isConsidered': ['blinded', 'deafened']}},
      'spellOrigin': {'anySpellYouCast': {'whoseRangeIsTouchOrGreater': {'canOriginateFrom': {'theProjectedImage': {'insteadOf': {'you': True}}}}}},
      'theProjectedImageCantCast': {'spellsOnItself': {'exceptFor': {'illusionSpells': True}}},
      'spellsAffectOtherTargets': {'normally': {'despite': {'originatingFrom': {'theProjectedImage': True}}}},
      'objects': {'affectedByTheProjectedImage': {'asIfTheyHadSucceededOn': {'theirWillSave': True}}},
      'lineOfEffect': {'mustMaintain': {'atAllTimes': True},
                       'ifObstructed': {'theSpellEnds': True},
                       'brokenBy': ['dimension door',
                                    'teleport',
                                    'plane shift',
                                    'a similar spell that breaks your line of effect'],
                       'evenMomentarily': {'theSpellEnds': True}},
      'material': 'a small replica of you (a doll), which costs 5 gp to create',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Project Image'}}])
    spell('simulacrum',
    [{'operation': 'partial-duplicate',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': False,
      'creates': {'anIllusoryDuplicate': {'ofAnyCreature': {'partiallyReal': True,
                                                            'formedFrom': {'iceOrSnow': True}}}},
      'theDuplicate': {'appearsTheSameAs': {'theOriginal': True},
                       'hasOnly': {'fractionOfLevelsOrHitDice': {'fraction': 0.5,
                                                                 'withAppropriate': ['hit '
                                                                                     'points',
                                                                                     'feats',
                                                                                     'skill '
                                                                                     'ranks',
                                                                                     'special '
                                                                                     'abilities '
                                                                                     'for '
                                                                                     'a '
                                                                                     'creature '
                                                                                     'of '
                                                                                     'that '
                                                                                     'level '
                                                                                     'or '
                                                                                     'HD']}}},
      'cantCreate': {'aSimulacrumOf': {'aCreatureWhoseHitDiceOrLevels': {'exceedTwiceYourCasterLevel': True}}},
      'disguiseCheck': {'madeWhenYouCast': {'determines': {'howGoodTheLikenessIs': True}}},
      'detection': {'aCreatureFamiliarWithTheOriginal': {'mightDetect': {'theRuse': {'withASuccessfulSpotCheck': {'opposedBy': {'theCastersDisguiseCheck': True}},
                                                                                     'orADc20SenseMotiveCheck': True}}}},
      'underYourAbsoluteCommand': {'atAllTimes': True,
                                   'noSpecialTelepathicLink': True,
                                   'commandMustBeExercised': {'inSomeOtherManner': True}},
      'noAbilityToBecomeMorePowerful': {'cannotIncrease': {'itsLevelOrAbilities': True}},
      'reducedToZeroHitPointsOrDestroyed': {'revertsTo': {'snowAndMelts': {'instantlyIntoNothingness': True}}},
      'repair': {'requires': ['at least 24 hours',
                              '100 gp per hit point',
                              'a fully equipped magical laboratory']},
      'material': 'cast over the rough snow or ice form with a piece of the creature '
                  'to be duplicated (hair, nail, or the like) placed inside; powdered '
                  'ruby worth 100 gp per HD',
      'xpCost': '100 XP per HD of the simulacrum (minimum 1,000 XP)',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Simulacrum'}}])
    spell('phantasmal-killer',
    [{'operation': 'phantasmal-killer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'then Fortitude partial: death on a failed Fort save; '
                                '3d6 damage even on a successful one',
      'spellResistance': True,
      'creates': {'aPhantasmalImage': {'of': {'theMostFearsomeCreature': {'imaginableToTheSubject': True}},
                                       'byForming': {'theFearsOf': {'theSubjectsSubconsciousMind': {'intoSomething': {'itsConsciousMind': {'canVisualize': True}}}}}}},
      'onlyTheSpellsSubject': {'canSee': {'thePhantasmalKiller': True}},
      'youSeeOnly': {'aVagueShape': True},
      'theTargetFirstGets': {'aWillSave': {'toRecognize': {'theImage': {'asUnreal': True}}}},
      'ifThatSaveFails': {'thePhantasmTouches': {'theSubject': True},
                          'theSubjectMustSucceedOn': {'aFortitudeSave': {'orDieFrom': {'fear': True}}}},
      'evenIfTheFortitudeSaveIsSuccessful': {'theSubjectTakes': {'pointsOfDamage': {'dice': '3d6'}}},
      'helmOfTelepathy': {'ifTheSubjectSucceedsInDisbelieving': {'theBeast': {'canBeTurnedUponYou': True}},
                          'youMustThen': {'disbelieveIt': {'orBecomeSubjectTo': {'itsDeadlyFearAttack': True}}}},
      'targetRange': 'one living creature',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Phantasmal Killer'}}])
    spell('weird',
    [{'operation': 'phantasmal-killer',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'disbelief',
      'saveWhen': 'if interacted with',
      'savingThrowSeeTextNote': 'then Fortitude partial: death on a failed Fort save; '
                                '3d6 damage even on a successful one',
      'spellResistance': True,
      'creates': {'aPhantasmalImage': {'of': {'theMostFearsomeCreature': {'imaginableToTheSubject': True}},
                                       'byForming': {'theFearsOf': {'theSubjectsSubconsciousMind': {'intoSomething': {'itsConsciousMind': {'canVisualize': True}}}}}}},
      'onlyTheSpellsSubject': {'canSee': {'thePhantasmalKiller': True}},
      'youSeeOnly': {'aVagueShape': True},
      'theTargetFirstGets': {'aWillSave': {'toRecognize': {'theImage': {'asUnreal': True}}}},
      'ifThatSaveFails': {'thePhantasmTouches': {'theSubject': True},
                          'theSubjectMustSucceedOn': {'aFortitudeSave': {'orDieFrom': {'fear': True}}}},
      'evenIfTheFortitudeSaveIsSuccessful': {'theSubjectTakes': {'pointsOfDamage': {'dice': '3d6'}}},
      'helmOfTelepathy': {'ifTheSubjectSucceedsInDisbelieving': {'theBeast': {'canBeTurnedUponYou': True}},
                          'youMustThen': {'disbelieveIt': {'orBecomeSubjectTo': {'itsDeadlyFearAttack': True}}}},
      'canAffect': {'moreThanOneCreature': True},
      'onlyTheAffectedCreaturesSee': {'thePhantasmalCreatures': {'attackingThem': True}},
      'youSeeTheAttackersAs': {'shadowyShapes': True},
      'ifASubjectsFortitudeSaveSucceeds': {'itStillTakes': {'pointsOfDamage': {'dice': '3d6'},
                                                            'andIsStunned': {'rounds': 1}},
                                           'theSubjectAlsoTakes': {'temporaryStrengthDamage': {'dice': '1d4'}}},
      'targetRange': 'any number of creatures, no two of which can be more than 30 ft. '
                     'apart',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Weird'}}])

    spell('arcane-mark',
    [{'operation': 'personal-rune',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': False,
      'inscribes': {'yourPersonalRuneOrMark': {'noMoreThanSixCharacters': True,
                                               'writingCanBe': ['visible',
                                                                'invisible']}},
      'etchesTheRuneUpon': {'anySubstance': {'withoutHarmTo': {'theMaterial': True}}},
      'invisibleMark': {'detectMagic': {'causesItToGlowAndBeVisible': True,
                                        'thoughNotNecessarily': {'understandable': True}},
                        'alsoRevealedBy': ['see invisibility',
                                           'true seeing',
                                           'a gem of seeing',
                                           'a robe of eyes']},
      'readMagic': {'revealsTheWords': {'ifAny': True}},
      'theMark': {'cannotBeDispelled': True,
                  'canBeRemovedBy': ['the caster', 'an erase spell']},
      'onALivingBeing': {'normalWearGraduallyCausesTheEffectToFadeIn': {'aboutAMonth': True}},
      'prerequisiteFor': {'drawmijsInstantSummons': {'mustBeCastOnTheObject': {'priorToCasting': True}}},
      'effect': 'one personal rune or mark, all of which must fit within 1 sq. ft.',
      'targetRange': '0 ft.',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Arcane Mark'}}])
    spell('limited-wish',
    [{'operation': 'reality-wish',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': None,
      'durationNote': "kind=manual 'See text': duration/range/area follow the "
                      'duplicated or produced effect',
      'letsYouCreate': {'nearlyAnyTypeOfEffect': True},
      'canDoAnyOfTheFollowing': [{'sorcererWizardSpell': {'ofLevelOrLower': 6,
                                                          'providedNotOfAProhibitedSchool': True}},
                                 {'anyOtherSpell': {'ofLevelOrLower': 5,
                                                    'providedNotOfAProhibitedSchool': True}},
                                 {'sorcererWizardSpell': {'ofLevelOrLower': 5,
                                                          'evenIfOfAProhibitedSchool': True}},
                                 {'anyOtherSpell': {'ofLevelOrLower': 4,
                                                    'evenIfOfAProhibitedSchool': True}}],
      'undoTheHarmfulEffectsOfManySpells': {'suchAs': ['geas/quest', 'insanity']},
      'produceAnyOtherEffect': {'powerLevelInLineWithTheAbove': True,
                                'suchAs': ['a single creature automatically hitting on '
                                           'its next attack',
                                           'taking a –7 penalty on its next saving '
                                           'throw']},
      'duplicatedSpell': {'savesAndSpellResistance': {'asNormal': True},
                          'butTheSaveDcIsFor': {'spellLevel': 7}},
      'xpCostWhenDuplicating': {'payThatCostOr': 300, 'whicheverIsMore': True},
      'xpCostMinimum': 300,
      'materialRule': {'ifTheDuplicatedSpellHasAMaterialComponentCosting': {'moreThanGp': 1000,
                                                                            'youMustProvideThatComponent': True}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Limited Wish'}}],
        duration=False)
    spell('permanency',
    [{'operation': 'permanency',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': None,
      'makesCertainOtherSpells': {'permanent': True},
      'dependingOnTheSpell': {'youMustBeOf': {'aMinimumCasterLevel': True},
                              'andMustExpend': {'aNumberOfXp': True}},
      'personalSpells': {'youCanMakePermanentInRegardToYourself': {'arcane-sight': {'minimumCasterLevel': '11th',
                                                                                    'xpCost': 1500},
                                                                   'comprehend-languages': {'minimumCasterLevel': '9th',
                                                                                            'xpCost': 500},
                                                                   'darkvision': {'minimumCasterLevel': '10th',
                                                                                  'xpCost': 1000},
                                                                   'detect-magic': {'minimumCasterLevel': '9th',
                                                                                    'xpCost': 500},
                                                                   'read-magic': {'minimumCasterLevel': '9th',
                                                                                  'xpCost': 500},
                                                                   'see-invisibility': {'minimumCasterLevel': '10th',
                                                                                        'xpCost': 1000},
                                                                   'tongues': {'minimumCasterLevel': '11th',
                                                                               'xpCost': 1500}},
                         'cannotCastTheseOn': {'otherCreatures': True},
                         'dispellableOnlyBy': {'aCasterOfHigherLevelThanYouWereWhenYouCast': True}},
      'creatureAndObjectSpells': {'permanentOnYourselfAnotherCreatureOrAnObjectAsAppropriate': {'enlarge-person': {'minimumCasterLevel': '9th',
                                                                                                                   'xpCost': 500},
                                                                                                'magic-fang': {'minimumCasterLevel': '9th',
                                                                                                               'xpCost': 500},
                                                                                                'magic-fang-greater': {'minimumCasterLevel': '11th',
                                                                                                                       'xpCost': 1500},
                                                                                                'reduce-person': {'minimumCasterLevel': '9th',
                                                                                                                  'xpCost': 500},
                                                                                                'resistance': {'minimumCasterLevel': '9th',
                                                                                                               'xpCost': 500},
                                                                                                'rarys-telepathic-bond': {'minimumCasterLevel': '13th',
                                                                                                                          'xpCost': 2500,
                                                                                                                          'footnote': 'only '
                                                                                                                                      'bonds '
                                                                                                                                      'two '
                                                                                                                                      'creatures '
                                                                                                                                      'per '
                                                                                                                                      'casting '
                                                                                                                                      'of '
                                                                                                                                      'permanency'}}},
      'objectAndAreaOnlySpells': {'castUponObjectsOrAreasOnlyAndRenderedPermanent': {'alarm': {'minimumCasterLevel': '9th',
                                                                                               'xpCost': 500},
                                                                                     'animate-objects': {'minimumCasterLevel': '14th',
                                                                                                         'xpCost': 3000},
                                                                                     'dancing-lights': {'minimumCasterLevel': '9th',
                                                                                                        'xpCost': 500},
                                                                                     'ghost-sound': {'minimumCasterLevel': '9th',
                                                                                                     'xpCost': 500},
                                                                                     'gust-of-wind': {'minimumCasterLevel': '11th',
                                                                                                      'xpCost': 1500},
                                                                                     'invisibility': {'minimumCasterLevel': '10th',
                                                                                                      'xpCost': 1000},
                                                                                     'mages-private-sanctum': {'minimumCasterLevel': '13th',
                                                                                                               'xpCost': 2500},
                                                                                     'magic-mouth': {'minimumCasterLevel': '10th',
                                                                                                     'xpCost': 1000},
                                                                                     'phase-door': {'minimumCasterLevel': '15th',
                                                                                                    'xpCost': 3500},
                                                                                     'prismatic-sphere': {'minimumCasterLevel': '17th',
                                                                                                          'xpCost': 4500},
                                                                                     'prismatic-wall': {'minimumCasterLevel': '16th',
                                                                                                        'xpCost': 4000},
                                                                                     'shrink-item': {'minimumCasterLevel': '11th',
                                                                                                     'xpCost': 1500},
                                                                                     'solid-fog': {'minimumCasterLevel': '12th',
                                                                                                   'xpCost': 2000},
                                                                                     'stinking-cloud': {'minimumCasterLevel': '11th',
                                                                                                        'xpCost': 1500},
                                                                                     'symbol-of-death': {'minimumCasterLevel': '16th',
                                                                                                         'xpCost': 4000},
                                                                                     'symbol-of-fear': {'minimumCasterLevel': '14th',
                                                                                                        'xpCost': 3000},
                                                                                     'symbol-of-insanity': {'minimumCasterLevel': '16th',
                                                                                                            'xpCost': 4000},
                                                                                     'symbol-of-pain': {'minimumCasterLevel': '13th',
                                                                                                        'xpCost': 2500},
                                                                                     'symbol-of-persuasion': {'minimumCasterLevel': '14th',
                                                                                                              'xpCost': 3000},
                                                                                     'symbol-of-sleep': {'minimumCasterLevel': '16th',
                                                                                                         'xpCost': 4000},
                                                                                     'symbol-of-stunning': {'minimumCasterLevel': '15th',
                                                                                                            'xpCost': 3500},
                                                                                     'symbol-of-weakness': {'minimumCasterLevel': '15th',
                                                                                                            'xpCost': 3500},
                                                                                     'teleportation-circle': {'minimumCasterLevel': '17th',
                                                                                                              'xpCost': 4500},
                                                                                     'wall-of-fire': {'minimumCasterLevel': '12th',
                                                                                                      'xpCost': 2000},
                                                                                     'wall-of-force': {'minimumCasterLevel': '13th',
                                                                                                       'xpCost': 2500},
                                                                                     'web': {'minimumCasterLevel': '10th',
                                                                                             'xpCost': 1000}}},
      'spellsCastOnOtherCreaturesObjectsOrLocations': {'vulnerableToDispelMagicAsNormal': True},
      'xpCost': 'see tables above',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Permanency'}}])
    spell('prestidigitation',
    [{'operation': 'minor-tricks',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': False,
      'savingThrowSeeTextNote': 'see text: those affected by a trick save as '
                                'adjudicated',
      'enablesYouToPerform': {'simpleMagicalEffectsFor': {'duration': '1 hour'}},
      'theEffectsAreMinor': {'withSevereLimitations': True},
      'canSlowlyLift': {'poundsOfMaterial': 1},
      'canColorCleanOrSoil': {'itemsInA1FootCube': {'eachRound': True}},
      'canChillWarmOrFlavor': {'poundsOfNonlivingMaterial': 1},
      'cannot': ['deal damage', 'affect the concentration of spellcasters'],
      'createdObjects': {'lookCrudeAndArtificial': True,
                         'materialsExtremelyFragile': True,
                         'cannotBeUsedAs': ['tools', 'weapons', 'spell components']},
      'lacksThePowerToDuplicate': {'anyOtherSpellEffects': True},
      'anyActualChangeToAnObject': {'beyond': ['moving', 'cleaning', 'soiling'],
                                    'persistsOnly': '1 hour'},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Prestidigitation'}}])
    spell('wish',
    [{'operation': 'reality-wish',
      'applicationMode': 'adjudicate',
      'saveType': None,
      'spellResistance': None,
      'savingThrowSeeTextNote': 'see text: duplicated spells save as normal; unwilling '
                                'targets of transport or misfortune-undoing get Will '
                                'negates',
      'durationNote': "kind=manual 'See text': duration/range/area follow the produced "
                      'effect',
      'theMightiestSpellAWizardOrSorcererCanCast': True,
      'canProduceAnyOneOfTheFollowingEffects': [{'duplicateAnyOfTheFollowing': [{'wizardOrSorcererSpell': {'ofLevelOrLower': 8,
                                                                                                           'providedNotOfAProhibitedSchool': True}},
                                                                                {'anyOtherSpell': {'ofLevelOrLower': 6,
                                                                                                   'providedNotOfAProhibitedSchool': True}},
                                                                                {'wizardOrSorcererSpell': {'ofLevelOrLower': 7,
                                                                                                           'evenIfOfAProhibitedSchool': True}},
                                                                                {'anyOtherSpell': {'ofLevelOrLower': 5,
                                                                                                   'evenIfOfAProhibitedSchool': True}}]},
                                                {'undoTheHarmfulEffectsOfManyOtherSpells': {'suchAs': ['geas/quest',
                                                                                                       'insanity']}},
                                                {'createNonmagicalItem': {'valueGpMax': 25000}},
                                                {'createMagicItemOrAddToPowersOfAnExistingMagicItem': True},
                                                {'grantInherentBonus': {'abilityScoreBonus': 1,
                                                                        'successiveWishes': {'twoToFiveInImmediateSuccession': True,
                                                                                             'grants': '+2 '
                                                                                                       'to '
                                                                                                       '+5 '
                                                                                                       'inherent '
                                                                                                       'bonus '
                                                                                                       '(two '
                                                                                                       'wishes '
                                                                                                       'for '
                                                                                                       '+2, '
                                                                                                       'three '
                                                                                                       'for '
                                                                                                       '+3, '
                                                                                                       'and '
                                                                                                       'so '
                                                                                                       'on)'},
                                                                        'instantaneousSoCannotBeDispelled': True,
                                                                        'maxPerAbilityScore': 5,
                                                                        'bonusesDoNotStackOnlyTheBestApplies': True}},
                                                {'removeInjuriesAndAfflictions': {'aidsOneCreaturePerCasterLevel': True,
                                                                                  'allSubjectsCuredOfTheSameKindOfAffliction': True,
                                                                                  'canNeverRestore': ['the '
                                                                                                      'experience '
                                                                                                      'point '
                                                                                                      'loss '
                                                                                                      'from '
                                                                                                      'casting '
                                                                                                      'a '
                                                                                                      'spell',
                                                                                                      'the '
                                                                                                      'level '
                                                                                                      'loss '
                                                                                                      'from '
                                                                                                      'being '
                                                                                                      'raised '
                                                                                                      'from '
                                                                                                      'the '
                                                                                                      'dead',
                                                                                                      'the '
                                                                                                      'Constitution '
                                                                                                      'loss '
                                                                                                      'from '
                                                                                                      'being '
                                                                                                      'raised '
                                                                                                      'from '
                                                                                                      'the '
                                                                                                      'dead']}},
                                                {'reviveTheDead': {'byDuplicating': 'a '
                                                                                    'resurrection '
                                                                                    'spell',
                                                                   'destroyedBody': {'takesTwoWishes': True,
                                                                                     'firstRecreatesTheBody': True,
                                                                                     'secondInfusesItWithLife': True},
                                                                   'cannotPrevent': {'losingAnExperienceLevel': True}}},
                                                {'transportTravelers': {'oneCreaturePerCasterLevel': True,
                                                                        'fromAnywhereOnAnyPlaneToAnywhereElse': {'regardlessOfLocalConditions': True},
                                                                        'unwillingTarget': {'willSaveNegates': True,
                                                                                            'spellResistanceApplies': True}}},
                                                {'undoMisfortune': {'undoASingleRecentEvent': True,
                                                                    'forcesARerollOf': {'anyRollMadeWithin': 'the '
                                                                                                             'last '
                                                                                                             'round '
                                                                                                             '(including '
                                                                                                             'your '
                                                                                                             'last '
                                                                                                             'turn)'},
                                                                    'theRerollMayBe': 'as '
                                                                                      'bad '
                                                                                      'as '
                                                                                      'or '
                                                                                      'worse '
                                                                                      'than '
                                                                                      'the '
                                                                                      'original '
                                                                                      'roll',
                                                                    'examples': ['undo '
                                                                                 'an '
                                                                                 "opponent's "
                                                                                 'successful '
                                                                                 'save',
                                                                                 'undo '
                                                                                 'a '
                                                                                 "foe's "
                                                                                 'successful '
                                                                                 'critical '
                                                                                 'hit',
                                                                                 'undo '
                                                                                 'a '
                                                                                 "friend's "
                                                                                 'failed '
                                                                                 'save'],
                                                                    'unwillingTarget': {'willSaveNegates': True,
                                                                                        'spellResistanceApplies': True}}}],
      'greaterEffectsThanThese': {'dangerous': True,
                                  'theWishMay': ['pervert your intent into a literal '
                                                 'but undesirable fulfillment',
                                                 'grant only a partial fulfillment']},
      'duplicatedSpells': {'savesAndSpellResistance': {'asNormal': True},
                           'butSaveDcsAreFor': {'spellLevel': 9}},
      'materialRule': {'ifTheDuplicatedSpellHasAMaterialComponentCosting': {'moreThanGp': 10000,
                                                                            'youMustProvideThatComponent': True}},
      'xpCost': {'minimumForCasting': 5000,
                 'whenDuplicatingASpellWithAnXpCost': {'payThatCostOr': 5000,
                                                       'whicheverIsMore': True},
                 'whenCreatingOrImprovingAMagicItem': {'payTwiceTheNormalCost': True,
                                                       'plusAnAdditional': 5000}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Wish'}}],
        duration=False)
    spell('dream',
    [{'operation': 'dream-message',
      'applicationMode': 'adjudicate',
      'spellResistance': True,
      'youOrAMessengerTouchedByYou': {'sendsAPhantasmalMessage': {'toOthers': {'inTheFormOf': {'aDream': True}}}},
      'atTheBeginning': {'youMustName': {'theRecipient': True,
                                         'orIdentifyBy': {'someTitle': {'thatLeavesNoDoubt': {'asToIdentity': True}}}}},
      'theMessenger': {'entersATrance': True,
                       'appearsIn': {'theIntendedRecipientsDream': True},
                       'deliversTheMessage': True},
      'theMessage': {'anyLength': True, 'rememberedPerfectlyUponWaking': True},
      'oneWay': {'theRecipientCannot': ['ask questions', 'offer information'],
                 'norCanTheMessengerGainInformationBy': {'observing': {'theDreamsOfTheRecipient': True}}},
      'onceDelivered': {'theMessengersMind': {'returnsInstantly': {'toItsBody': True}}},
      'durationIs': {'theTimeRequiredFor': {'theMessenger': {'toEnter': {'theRecipientsDream': True},
                                                             'andDeliver': {'theMessage': True}}}},
      'ifTheRecipientIsAwake': {'theMessengerCanChooseTo': ['wake up (ending the '
                                                            'spell)',
                                                            'remain in the trance'],
                                'canRemainUntil': {'theRecipientGoesToSleep': {'thenEnter': {'theRecipientsDream': {'andDeliverAsNormal': True}}}}},
      'disturbedDuringTheTrance': {'comesAwake': {'endingTheSpell': True}},
      'nonSleepersOrNonDreamers': {'cannotBeContacted': {'suchAs': {'elves': True,
                                                                    'butNot': {'halfElves': True}}}},
      'whileInTheTrance': {'unawareOfSurroundings': True,
                           'defenseless': {'physically': True,
                                           'mentally': True,
                                           'alwaysFails': {'anySavingThrow': True}}},
      'targetRange': 'unlimited range; one living creature touched',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Dream'}}],
        duration=False)
    spell('nightmare',
    [{'operation': 'nightmare-vision',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': None,
      'sendsTo': {'aSpecificCreature': {'thatYouNameOrOtherwise': {'specificallyDesignate': True},
                                        'aHideousAndUnsettlingPhantasmalVision': True}},
      'theNightmare': {'preventsRestfulSleep': True,
                       'causes': {'damage': {'dice': '1d10'}},
                       'leavesTheSubject': {'fatigued': True,
                                            'unableToRegainArcaneSpellsFor': 'the next '
                                                                             '24 '
                                                                             'hours'}},
      'saveDifficulty': {'knowledge': {'none': 10,
                                       'secondhand': 5,
                                       'firsthand': 0,
                                       'familiar': -5},
                         'connection': {'likenessOrPicture': -2,
                                        'possessionOrGarment': -4,
                                        'bodyPartLockOfHairBitOfNail': -10}},
      'dispelEvil': {'castOnTheSubjectWhileYouAreCasting': {'dispelsTheNightmare': True,
                                                            'causesYouToBeStunned': {'minutesPerCasterLevelOfTheDispelEvil': 10}}},
      'ifTheRecipientIsAwake': {'youCanChooseTo': ['cease casting (ending the spell)',
                                                   'enter a trance until the recipient '
                                                   'goes to sleep'],
                                'thenCompleteTheCasting': True},
      'disturbedDuringTheTrance': {'mustSucceedOn': {'aConcentrationCheck': {'asIfIn': {'theMidstOf': {'castingASpell': True}},
                                                                             'orTheSpellEnds': True}}},
      'inTheTrance': {'notAwareOfSurroundings': True,
                      'defenseless': {'physicallyAndMentally': True,
                                      'alwaysFails': {'anySavingThrow': True}}},
      'immuneCreatures': {'whoDontSleepOrDream': {'suchAs': {'elves': True,
                                                             'butNot': {'halfElves': True}}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Nightmare'}}])
    spell('illusory-script',
    [{'operation': 'illusory-writing',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: unauthorized readers save against the '
                                'implanted suggestion; designated readers need none',
      'spellResistance': True,
      'writesOn': ['parchment', 'paper', 'any suitable writing material'],
      'theScriptAppearsToBe': {'someFormOf': ['foreign writing', 'magical writing']},
      'onlyDesignatedReaders': {'designatedAtTheTimeOfCasting': {'canReadTheWriting': True}},
      'unintelligibleToAnyOtherCharacter': True,
      'anIllusionist': {'recognizesItAs': {'illusoryScript': True}},
      'unauthorizedReader': {'attemptingToReadTriggers': {'aPotentIllusoryEffect': {'andMustMakeASavingThrow': True}}},
      'onASuccessfulSave': {'canLookAwayWith': {'aMildSenseOf': {'disorientation': True}}},
      'onFailure': {'subjectTo': {'aSuggestionImplantedInTheScript': {'byYouAtTheTimeOfCasting': True,
                                                                      'lastsOnly': '30 '
                                                                                   'minutes'}},
                    'typicalSuggestions': ['Close the book and leave',
                                           'Forget the existence of the book']},
      'ifSuccessfullyDispelled': {'theScriptAndItsSecretMessage': {'disappear': True}},
      'theHiddenMessageReadableBy': {'theCombinationOf': ['true seeing',
                                                          'read magic or comprehend '
                                                          'languages']},
      'castingTime': {'dependsOnMessageLength': {'alwaysAtLeast': '1 minute'}},
      'material': 'a lead-based ink (cost of not less than 50 gp)',
      'targetRange': 'one touched object weighing no more than 10 lb.',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Illusory Script'}}])
    spell('binding',
    [{'operation': 'binding',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'dismissible': True,
      'initialSave': {'onlyIf': {'theTargetsHitDice': {'equalAtLeast': {'oneHalfOfYourCasterLevel': True}}}},
      'assistants': {'asManyAsSix': True,
                     'eachCastingSuggestion': {'increasesYourCasterLevelBy': 1},
                     'eachCastingDominateAnimalPersonOrMonster': {'increasesYourCasterLevelBy': 'one-third '
                                                                                                'of '
                                                                                                'that '
                                                                                                "assistant's "
                                                                                                'level',
                                                                  'provided': {'theSpellsTarget': {'isAppropriateForABindingSpell': True}}},
                     'againstTheAssistantsSpells': {'savingThrowsAndSpellResistance': {'irrelevant': True}}},
      'yourCasterLevel': {'determines': {'initialWillSave': True,
                                         'howLongTheBindingLasts': True}},
      'allBindings': {'areDismissible': True},
      'releaseTriggers': {'conditions': {'asSimpleOrElaborate': {'asYouDesire': True},
                                         'mustBe': {'reasonable': True,
                                                    'withALikelihood': {'ofComingToPass': True}}},
                          'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': True},
                                           'otherwise': {'observableActionsOrQualities': True}},
                          'intangiblesDontQualify': ['level',
                                                     'class',
                                                     'Hit Dice',
                                                     'hit points'],
                          'unchangeableAfterCasting': True,
                          'settingOne': {'increasesTheSaveDcBy': 2,
                                         'assuming': {'aSavingThrowIsAllowed': True}}},
      'prolongation': {'theFirstThreeVersions': {'youMayCast': {'additionalBindingSpells': {'toProlong': {'theEffect': True},
                                                                                            'since': {'theDurationsOverlap': True}}}},
                       'theTargetGetsASave': {'atTheEndOf': {'theFirstSpellsDuration': True},
                                              'evenIf': {'yourCasterLevel': {'wasHighEnoughToDisallow': {'anInitialSavingThrow': True}}}},
                       'onSuccess': {'allTheBindingSpellsItHasReceived': {'areBroken': True}}},
      'versions': {'chaining': {'confinedBy': {'restraints': {'thatGenerate': {'anAntipathySpell': {'affecting': {'allCreaturesWhoApproach': {'theSubject': True},
                                                                                                                  'except': {'you': True}}}}}},
                                'duration': 'one year per caster level',
                                'confinedTo': {'theSpotItOccupied': {'whenItReceived': {'theSpell': True}}},
                                'saveDcAdjustment': 0},
                   'slumber': {'comatose': {'forAsLongAs': 'one year per caster level'},
                               'doesNotNeed': {'toEatOrDrink': True},
                               'norDoesItAge': True,
                               'slightlyEasierToResist': True,
                               'saveDcAdjustment': -1},
                   'boundSlumber': {'combinationOf': ['chaining', 'slumber'],
                                    'lastsForAsLongAs': 'one month per caster level',
                                    'saveDcAdjustment': -2},
                   'hedgedPrison': {'transportedTo': {'orOtherwiseBroughtWithin': {'aConfinedArea': {'fromWhich': {'itCannotWander': {'byAnyMeans': True}}}}},
                                    'effect': 'permanent',
                                    'saveDcAdjustment': -3},
                   'metamorphosis': {'assumes': {'gaseousForm': {'exceptFor': {'itsHeadOrFace': True}}},
                                     'heldHarmless': {'inAJarOrOtherContainer': {'mayBeTransparent': True}},
                                     'remainsAware': {'ofItsSurroundings': True},
                                     'canSpeak': True,
                                     'cannot': ['leave the container',
                                                'attack',
                                                'use any of its powers or abilities'],
                                     'binding': 'permanent',
                                     'doesNotNeed': {'toBreatheEatOrDrink': True},
                                     'norDoesItAge': True,
                                     'saveDcAdjustment': -4},
                   'minimusContainment': {'shrunkTo': {'aHeightOf': '1 inch or even '
                                                                    'less'},
                                          'heldWithin': {'someGemJarOrSimilarObject': True},
                                          'binding': 'permanent',
                                          'doesNotNeed': {'toBreatheEatOrDrink': True},
                                          'norDoesItAge': True,
                                          'saveDcAdjustment': -4}},
      'notDispellable': {'dispelMagic': True, 'similarEffects': True},
      'affectedNormallyBy': ['an antimagic field', "Mage's disjunction"],
      'boundExtraplanar': {'cannotBeSentBackToItsHomePlane': {'by': ['dismissal',
                                                                     'banishment',
                                                                     'a similar '
                                                                     'effect']}},
      'componentsNote': {'alwaysInclude': ['continuous chanting utterance read from '
                                           'the scroll or spellbook page containing '
                                           'the spell',
                                           'somatic gestures',
                                           'materials appropriate to the form of '
                                           'binding']},
      'material': 'specially made props suited to the specific type of binding (cost '
                  '500 gp), opals worth at least 500 gp for each HD of the target, and '
                  'a vellum depiction or carved statuette of the subject',
      'targetRange': 'One living creature',
      'durationNote': "kind=manual 'See text (D)': one year/CL (chaining, slumber), "
                      'one month/CL (bound slumber), or permanent (hedged prison, '
                      'metamorphosis, minimus containment); all bindings dismissible',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Binding'}}], duration=False)
    spell('modify-memory',
    [{'operation': 'memory-modification',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'modifies': {'asManyAs': '5 minutes',
                   'ofItsMemories': {'inOneOfTheFollowingWays': ['eliminate all memory '
                                                                 'of an event the '
                                                                 'subject actually '
                                                                 'experienced (this '
                                                                 'spell cannot negate '
                                                                 'charm, geas/quest, '
                                                                 'suggestion, or '
                                                                 'similar spells)',
                                                                 'allow the subject to '
                                                                 'recall with perfect '
                                                                 'clarity an event it '
                                                                 'actually experienced',
                                                                 'change the details '
                                                                 'of an event the '
                                                                 'subject actually '
                                                                 'experienced',
                                                                 'implant a memory of '
                                                                 'an event the subject '
                                                                 'never experienced']}},
      'casting': {'rounds': 1},
      'onFailedSave': {'youProceed': {'bySpendingAsMuchAs': '5 minutes',
                                      'visualizing': {'theMemoryYouWishToModify': {'inTheSubject': True}},
                                      'thePeriodEquals': {'theMemoryTimeYouWantToModify': True}}},
      'theSpellIsLost': {'ifConcentrationIsDisturbed': {'beforeTheVisualization': {'isComplete': True}},
                         'ifTheSubjectIsEverBeyond': {'theSpellsRange': {'duringThisTime': True}}},
      'aModifiedMemory': {'doesNotNecessarilyAffect': {'theSubjectsActions': {'particularlyIf': {'itContradicts': {'theCreaturesNaturalInclinations': True}}}}},
      'anIllogicalModifiedMemory': {'isDismissedByTheCreatureAs': ['a bad dream',
                                                                   'a memory muddied '
                                                                   'by too much wine']},
      'targetRange': 'One living creature',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Modify Memory'}}])
    spell('song-of-discord',
    [{'operation': 'discord-song',
      'applicationMode': 'adjudicate',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'causes': {'thoseWithinTheArea': {'toTurnOnEachOther': {'ratherThan': {'attack': {'theirFoes': True}}}}},
      'eachAffectedCreature': {'chanceToAttackTheNearestTargetEachRound': 50,
                               'behaviorRolled': {'everyRound': {'atTheBeginning': {'ofItsTurn': True}}}},
      'aCreatureThatDoesNotAttackItsNearestNeighbor': {'isFreeToAct': {'normally': {'forThatRound': True}}},
      'forcedAttackers': {'employ': {'allMethodsAtTheirDisposal': True,
                                     'choosing': {'theirDeadliestSpells': True,
                                                  'mostAdvantageousCombatTactics': True}},
                          'doNotHarm': {'targetsThatHaveFallen': {'unconscious': True}}},
      'targetRange': 'Creatures within a 20-ft.-radius spread',
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Song of Discord'}}])
    spell('symbol-of-insanity',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': None}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '33 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 5,000 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'everyCreatureWithin': {'ftOf': 60,
                                         'theSymbolOfInsanity': {'instead': {'becomes': {'permanentlyInsane': {'asTheInsanitySpell': True}}}}}},
      'noHitPointLimit': {'onceTriggered': {'simplyRemainsActive': '10 minutes per '
                                                                   'caster level'}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Symbol of Insanity'}}], duration=False)
    spell('symbol-of-sleep',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': None}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '30 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 1,000 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'allCreatures': {'ofHdOrLess': 10,
                                  'withinFtOf': 60,
                                  'theSymbolOfSleep': {'instead': {'fall': {'into': {'aCatatonicSlumber': {'forDuration': '3d6x10 '
                                                                                                                          'minutes',
                                                                                                           'unlikeTheSleepSpell': {'sleepingCreatures': {'cannotBeAwakened': {'byNonmagicalMeans': {'beforeThisTimeExpires': True}}}}}}}}}}},
      'noHitPointLimit': {'onceTriggered': {'simplyRemainsActive': '10 minutes per '
                                                                   'caster level'}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Symbol of Sleep'}}], duration=False)
    spell('symbol-of-stunning',
    [{'operation': 'symbol-rune',
      'applicationMode': 'adjudicate',
      'scribes': {'aPotentRune': {'ofPower': {'upon': {'aSurface': True}}}},
      'trigger': {'withinFt': 60,
                  'treatAs': {'aBurst': True},
                  'combinedTotal': {'currentHitPoints': {'doNotExceed': 150}},
                  'closestCreatures': {'first': True,
                                       'skipping': {'creaturesWith': {'tooManyHitPoints': {'toAffect': True}}}}},
      'onceTriggered': {'becomes': {'active': {'andGlows': True}},
                        'lastsFor': '10 minutes per caster level or until it has '
                                    "affected 150 hit points' worth of creatures, "
                                    'whichever comes first'},
      'enteringCreatures': {'subjectTo': {'itsEffect': {'whetherOrNot': {'thatCreature': {'wasInTheArea': {'whenItWasTriggered': True}}}}}},
      'saveOnce': {'whileItRemains': {'withinTheArea': True},
                   'leaveAndReturn': {'mustSave': {'again': True}}},
      'untilTriggered': {'inactive': True,
                         'visibleAndLegible': {'atADistanceOfFt': 60},
                         'mustBePlaced': {'inPlainSight': {'andAlso': {'aProminentLocation': True}}}},
      'covering': {'orHiding': {'theRune': {'renders': {'theSymbol': {'ineffective': True}}}},
                   'unless': {'aCreature': {'removes': {'theCovering': {'theSymbol': {'worksNormally': True}}}}}},
      'defaultTriggers': {'youSelectOneOrMoreOf': ['looks at the rune',
                                                   'reads the rune',
                                                   'touches the rune',
                                                   'passes over the rune',
                                                   'passes through a portal bearing '
                                                   'the rune'],
                          'beyond60Ft': {'cantTrigger': {'it': True}},
                          'afterCasting': {'conditions': {'cannotBeChanged': True}}},
      'reading': {'means': {'anyAttemptTo': ['study it',
                                             'identify it',
                                             'fathom its meaning']}},
      'coverThrow': {'triggers': {'it': {'when': {'theSymbol': {'reactsTo': {'touch': True}}}}}},
      'offensiveUse': {'forbidden': {'touchTriggered': {'untriggered': {'when': {'anItemBearing': {'theSymbol': {'isUsedTo': {'touch': {'aCreature': True}}}}}}},
                                     'cannotBePlaced': {'on': {'aWeapon': {'set': {'toActivate': {'when': {'theWeapon': {'strikes': {'aFoe': True}}}}}}}}}},
      'specialTriggering': {'limitations': {'asSimpleOrElaborate': {'asYouDesire': True}},
                            'canBeBasedOn': {'aCreatures': {'nameIdentityOrAlignment': {'otherwise': {'observable': {'actionsOrQualities': True}}}}},
                            'intangiblesDontQualify': ['level',
                                                       'class',
                                                       'hit dice',
                                                       'hit points']},
      'password': {'preventsTriggering': {'immunity': {'soLongAs': {'theCreature': {'remainsWithinFt': 60}}}},
                   'leaveAndReturn': {'mustUse': {'thePassword': {'again': True}}}},
      'attunement': {'anyNumberOfCreatures': {'but': {'canExtend': {'theCastingTime': True}}},
                     'oneOrTwo': {'negligibleTime': True},
                     'asManyAsTen': {'castingTime': '1 hour'},
                     'asManyAsTwentyFive': {'castingTime': '24 hours'},
                     'larger': {'proportionatelyLonger': True},
                     'attunedCreatures': {'cannotTrigger': {'it': True},
                                          'immuneTo': {'itsEffects': {'evenIf': {'withinItsRadius': {'whenTriggered': True}}}}},
                     'youAreAutomatically': {'attuned': {'toYourOwn': {'symbols': {'always': {'ignore': {'theEffects': True},
                                                                                              'cannot': {'inadvertentlyTrigger': {'them': True}}}}}}}},
      'identification': {'readMagic': {'dc19SpellcraftCheck': True,
                                       'ifSetToBeTriggeredBy': {'readingIt': {'thisWill': {'trigger': {'theSymbol': True}}}}}},
      'removal': {'dispelMagic': {'successful': {'targeted': {'solelyOn': {'theRune': True}}}},
                  'eraseSpell': {'noEffect': True},
                  'surfaceDestruction': {'destroys': {'theSymbol': True},
                                         'alsoTriggers': {'it': True}}},
      'permanency': {'canBeMadePermanent': True,
                     'permanentSymbol': {'disabled': {'orAlternatively': {'affectedItsMaximum': {'hitPoints': {'inactiveFor': '10 '
                                                                                                                              'minutes'}}}},
                                         'then': {'canBeTriggered': {'again': {'asNormal': True}}}}},
      'magicTrapNote': {'detectedAndDisabledBy': {'aRogueOnly': {'searchSkill': {'toFind': True},
                                                                 'disableDevice': {'toThwart': True}}},
                        'dc': '32 (25 + spell level)'},
      'material': 'mercury and phosphorus, plus powdered diamond and opal with a total '
                  'value of at least 5,000 gp',
      'saveType': 'will',
      'saveMode': 'negates',
      'spellResistance': True,
      'effect': {'allCreatures': {'withinFtOf': 60,
                                  'theSymbolOfStunning': {'instead': {'become': {'stunned': {'forRounds': '1d6'}}}}}},
      'source': {'file': 'SPELLBOOK.txt', 'heading': 'Symbol of Stunning'}}], duration=False)
    spell('control-undead', [dict(
        operation='undead-control', applicationMode='adjudicate',
        commandBy=dict(voice=True),
        understandYou=dict(noMatterWhatLanguage=dict(youSpeak=True)),
        withoutVocalCommunication=dict(theControlledUndead=dict(
            doNotAttack=dict(you=True))),
        atTheSpellsEnd=dict(theSubjects=dict(revertTo=dict(
            theirNormalBehavior=True))),
        intelligentUndead=dict(remember=dict(thatYouControlled=dict(
            them=True))),
        material='a small piece of bone and a small piece of raw meat',
        targetRange='up to 2 HD/level of undead creatures, no two of which '
                    'can be more than 30 ft. apart',
        saveType='will', saveMode='negates', spellResistance=True)])
    spell('disrupt-undead', [_energy_blast('positive energy',
        dice='1d6', attack='ranged touch',
        ifTheRayHits=dict(anUndeadCreature=dict(it=dict(
            deals=dict(theDamage=True)))))])
    spell('halt-undead',
    [{'operation': 'undead-hold',
      'applicationMode': 'adjudicate',
      'renders': {'upToThreeUndeadCreatures': {'immobile': True}},
      'nonintelligentUndead': {'gets': {'noSavingThrow': True}},
      'intelligentUndead': {'gets': {'aSavingThrow': True}},
      'immobile': {'forTheDuration': {'similarTo': {'theEffectOf': {'theHoldPersonSpell': {'onALivingCreature': True}}}}},
      'effectBroken': {'when': {'theHaltedCreatures': {'areAttacked': True,
                                                       'orTakeDamage': True}}},
      'material': 'a pinch of sulfur and powdered garlic',
      'saveType': 'will',
      'saveMode': 'negates',
      'savingThrowSeeTextNote': 'see text: nonintelligent undead get no save',
      'spellResistance': True}])
    spell('spectral-hand',
    [{'operation': 'spectral-hand',
      'applicationMode': 'adjudicate',
      'ghostlyGlowingHand': {'shapedFrom': {'yourLifeForce': True},
                             'materializes': {'andMoves': {'asYouDesire': True}}},
      'allows': {'delivering': {'lowLevelTouchRangeSpells': {'atADistance': True}}},
      'castingCost': {'youLose': {'hp': '1d4'}},
      'hitPointsReturn': {'when': {'theSpellEnds': {'evenIfItIsDispelMagic': {'dispelled': True}}}},
      'butNot': {'ifTheHandIs': {'destroyed': True}},
      'hitPoints': {'canBeHealed': {'asNormal': True}},
      'deliverable': {'anyTouchRangeSpell': {'youCast': {'ofLevelOrLower': 4}}},
      'meleeTouchAttackRoll': {'bonus': 2},
      'attackingWithTheHand': {'counts': {'normally': {'asAnAttack': True}}},
      'strikesFrom': {'yourDirection': True},
      'cannot': {'flankTargets': True},
      'returnsAndHovers': {'after': {'itDelivers': {'aSpell': True}},
                           'when': {'itGoes': {'beyondTheSpellRange': True,
                                               'outOfYourSight': True}}},
      'incorporeal': {'cannotBeHarmed': {'by': {'normalWeapons': True}}},
      'improvedEvasion': {'halfDamage': {'on': {'aFailed': {'reflex': {'save': True}}}},
                          'noDamage': {'on': {'aSuccessful': True}}},
      'saveBonuses': {'yours': True},
      'armorClass': {'atLeast': 22,
                     'intelligenceModifier': {'applies': {'asIf': {'itWere': {'theHands': {'dexterityModifier': True}}}}}},
      'hitPointsOf': {'oneToFour': {'theSameNumber': {'thatYouLost': {'inCreatingIt': True}}}},
      'spellResistance': False}])
    spell('vampiric-touch', [dict(
        operation='vampiric-touch', applicationMode='adjudicate',
        requires=dict(aSuccessful=dict(melee=dict(touchAttack=True))),
        touchDeals=dict(dicePerTwoCasterLevels='1d6', maximumDice='10d6'),
        youGain=dict(temporaryHitPoints=dict(equal=dict(toTheDamage=dict(
            youDeal=True)))),
        cantGainMoreThan=dict(theSubjects=dict(currentHitPoints=dict(
            plus=10, whichIs=dict(enoughToKill=dict(theSubject=True))))),
        temporaryHitPoints=dict(disappear=dict(oneHourLater=True)),
        spellResistance=True)])

    spell('vision', [dict(
        operation='legend-lore', applicationMode='adjudicate',
        overrideNote='the printed block carries legend lore\'s body '
                     'verbatim (plus the lesser-spells preamble); the '
                     'override paragraph is the operative text',
        works=dict(moreQuickly=dict(but=dict(produces=dict(
            someStrain=dict(onYou=True))))),
        poseAQuestion=dict(about=dict(somePersonPlaceOrObject=dict(
            then=dict(castTheSpell=True)))),
        atHand=dict(personOrObject=dict(orYouAreInThePlace=dict(
            receive=dict(aVision=dict(about=dict(it=dict(
                by=dict(succeeding=dict(on=dict(
                    casterLevelCheck=dict(
                        formula='1d20 +1 per caster level',
                        maximum='+25',
                        against=dict(dc=20))))))))))) ),
        onlyDetailedInformation=dict(dc=25,
                                     informationGained=dict(incomplete=True)),
        onlyRumors=dict(dc=30, informationGained=dict(vague=True)),
        xpCost=100)],
        duration=False)

    # The wound family: cure and inflict mirror each other — positive energy
    # cures living creatures and wounds undead, negative energy reverses it
    # (the undead-cure path matters for called undead services). The minor
    # pair moves a flat point; the rest roll dice plus 1 point per caster
    # level capped per the spell (5/10/15/20 single, 25/30/35/40 mass, one
    # creature per caster level). Canon: SPELLBOOK.txt.
    wound_spells = [
        ('cure-minor-wounds', 'positive', None, None, None, 'half-harmless'),
        ('cure-light-wounds', 'positive', '1d8', 1, 5, 'half-harmless'),
        ('cure-moderate-wounds', 'positive', '2d8', 1, 10, 'half-harmless'),
        ('cure-serious-wounds', 'positive', '3d8', 1, 15, 'half-harmless'),
        ('cure-critical-wounds', 'positive', '4d8', 1, 20, 'half-harmless'),
        ('inflict-minor-wounds', 'negative', None, None, None, 'negates'),
        ('inflict-light-wounds', 'negative', '1d8', 1, 5, 'half'),
        ('inflict-moderate-wounds', 'negative', '2d8', 1, 10, 'half'),
        ('inflict-serious-wounds', 'negative', '3d8', 1, 15, 'half'),
        ('inflict-critical-wounds', 'negative', '4d8', 1, 20, 'half'),
        ('cure-light-wounds-mass', 'positive', '1d8', 1, 25, 'half-harmless'),
        ('cure-moderate-wounds-mass', 'positive', '2d8', 1, 30, 'half-harmless'),
        ('cure-serious-wounds-mass', 'positive', '3d8', 1, 35, 'half-harmless'),
        ('cure-critical-wounds-mass', 'positive', '4d8', 1, 40, 'half-harmless'),
        ('inflict-light-wounds-mass', 'negative', '1d8', 1, 25, 'half'),
        ('inflict-moderate-wounds-mass', 'negative', '2d8', 1, 30, 'half'),
        ('inflict-serious-wounds-mass', 'negative', '3d8', 1, 35, 'half'),
        ('inflict-critical-wounds-mass', 'negative', '4d8', 1, 40, 'half'),
    ]
    for key, energy, dice, per_level, cap, save_mode in wound_spells:
        spell(key, [dict(
            operation='healing', applicationMode='adjudicate',
            energy=energy, dice=dice, hitPointsPerCasterLevel=per_level,
            maxCasterLevelBonus=cap,
            fixedPoints=None if dice else 1,
            touchDelivery=None if '-mass' in key else True,
            targetsPerCasterLevel=1 if '-mass' in key else None,
            saveType='will', saveMode=save_mode, spellResistance=True,
            healsLiving=energy == 'positive', healsUndead=energy == 'negative',
            damagesLiving=energy == 'negative', damagesUndead=energy == 'positive')])
    # Heal and harm: 10 points per caster level, capped at 150 at 15th —
    # and each inverts on the other creature kind. Heal ends the SRD's
    # condition list verbatim but keeps negative levels and permanent
    # drains. Harm's save (Will half) cannot reduce the target below 1 hp.
    heal_conditions = ['ability-damaged', 'blinded', 'confused', 'dazed', 'dazzled',
                       'deafened', 'diseased', 'exhausted', 'fatigued', 'feebleminded',
                       'insanity', 'nauseated', 'sickened', 'stunned', 'poisoned']
    for key, extra in [('heal', dict(energy='positive', onUndeadActsLike='harm')),
                       ('heal-mass', dict(energy='positive', onUndeadActsLike='harm',
                                          targetsPerCasterLevel=1))]:
        spell(key, [dict(
            operation='healing', applicationMode='adjudicate',
            pointsPerCasterLevel=10, maxPoints=150,
            endsConditions=heal_conditions,
            doesNotRemoveNegativeLevels=True,
            doesNotRestorePermanentLevelOrAbilityDrains=True,
            saveType='will', saveMode='negates-harmless', spellResistance=True, **extra)])
    spell('harm', [dict(
        operation='healing', applicationMode='adjudicate',
        energy='negative', pointsPerCasterLevel=10, maxPoints=150,
        saveType='will', saveMode='half', spellResistance=True,
        saveLimitsDamage=True, cannotReduceTargetBelowHp=1,
        onUndeadActsLike='heal')])
    # The mind-affecting pair players point at the enemy summoner's monster:
    # charm makes it friendly (orders still need an opposed Charisma check),
    # dominate controls it outright over the telepathic link. Canon:
    # SPELLBOOK.txt.
    spell('charm-monster', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', spellResistance=True,
        threatenedOrAttackedSaveBonus=5,
        targetRange='One monster', targetNote='Charmed: treats the caster as a trusted '
                     'friend and ally (attitude friendly).',
        outcomes=dict(failed=dict(charmed=True, attitude='friendly',
                                  durationOneDayPerLevel=True,
                                  ordersRequireOpposedCharismaCheck=True,
                                  orderRetriesNotAllowed=True,
                                  suicidalOrObviouslyHarmfulOrdersNeverObeyed=True,
                                  threatByCasterOrAlliesBreaksSpell=True,
                                  commandsRequireSharedLanguage=True)))])
    spell('dominate-monster', [dict(
        operation='mind-control', applicationMode='adjudicate',
        saveType='will', saveMode='negates', spellResistance=True,
        telepathicLink=True, casterKnowsWhatSubjectExperiences=True,
        noDirectSensoryInputToCaster=True, subjectCannotReplyTelepathically=True,
        sharedLanguageFullCommands=True,
        basicCommandsWithoutSharedLanguage=['come here', 'go there', 'fight', 'stand still'],
        newCommandAction='standard', commandCarriedOutToExclusionOfAllElse=True,
        senseMotiveDetectsDc=15,
        targetRange='One monster')])
    # Baleful polymorph: a Small-or-smaller, 1-HD animal form with the
    # retention list spelled out — hit points, alignment, normal Hit Dice
    # for HD-based effects, language comprehension — and the 24-hour Will
    # save that makes the change effectively real. Canon: SPELLBOOK.txt.
    spell('baleful-polymorph', [dict(
        operation='polymorph-target', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', spellResistance=True,
        newForm='small-or-smaller-animal-of-1-hd-or-less',
        retainsAlignment=True, retainsHitPoints=True,
        retainsNormalHitDiceForHdBasedEffects=True,
        usesNewFormStatisticsOtherwise=True,
        losesSpecialAbilitiesAndClassFeatures=True,
        retainsShapechangerSubtype=True,
        understandsButCannotSpeakOldLanguages=True, canWriteOnlyIfFormCan=True,
        itemsFallToGround=True, fatalFormSaveBonus=4,
        after24HoursWillSaveOrBecomesAverageAnimal=True,
        incorporealAndGaseousImmune=True,
        shapechangersRevertAsStandardAction=True)])
    # Flesh to stone delivers the corpus's petrified condition; carried gear
    # turns with the subject and damage persists through restoration.
    spell('flesh-to-stone', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='fortitude', saveMode='negates', spellResistance=True,
        targetRange='One creature',
        outcomes=dict(failed=dict(conditionId='petrified', permanentUntilRestored=True)),
        carriedGearTurnsWithSubject=True,
        statueDamagePersistsThroughRestoration=True,
        mindlessInertNotDead=True, fleshCreaturesOnly=True)])
    # Slow: the action-economy squeeze plus its three −1 penalties (attack,
    # AC, Reflex) as once-per-effect modifiers, with the haste mutual
    # counters. Canon: SPELLBOOK.txt.
    spell('slow', [dict(
        operation='condition-delivery', applicationMode='adjudicate',
        saveType='will', saveMode='negates', spellResistance=True,
        singleMoveOrStandardEachTurn=True, neverBoth=True, noFullRoundActions=True,
        halfSpeedRoundsDownToNext5Ft=True, affectsJumpDistance=True,
        multipleSlowEffectsDoNotStack=True,
        targetRange='One creature/level, no two of which can be more than 30 ft. apart'),
        modifier('attack', -1, None, stacking='once-per-effect'),
        modifier('ac', -1, None, stacking='once-per-effect'),
        modifier('save', -1, None, stacking='once-per-effect',
                 requires={'saveType': 'reflex'})])
    # Scrying is the full scrying procedure: knowledge and connection adjust
    # the subject's Will save, an other-plane subject saves at +5, a failed
    # save plants the sensor (10-ft. surroundings, follows at up to 150 ft.,
    # full visual acuity, detect-X family at 5% per caster level through it),
    # success locks the scryer out for 24 hours, and the subject's
    # counter-tasks (learn 30, return 50, break opposed with 21st-level CL)
    # stay with the caller.
    spell('scrying', [dict(
        operation='scrying-sensor', applicationMode='adjudicate',
        knowledgeSaveModifiers=dict(none=10, secondhand=5, firsthand=0, familiar=-5),
        knowledgeNoneRequiresConnection=True,
        connectionSaveModifiers=dict(likenessOrPicture=-2, possessionOrGarment=-4,
                                     bodyPartEtc=-10),
        otherPlaneSaveBonus=5, sensorSurroundingsFt=10, sensorFollowSpeedFt=150,
        sensorHasFullVisualAcuity=True, spellsThroughSensorPercentPerCasterLevel=5,
        spellsThroughSensor=['detect-chaos', 'detect-evil', 'detect-good', 'detect-law',
                             'detect-magic', 'message'],
        successfulSaveLockoutHours=24,
        counterTasks=dict(learnScryerDc=30, returnScryingDc=50,
                          breakScrying='opposed-caster-level', breakScryingMinimumLevel=21))])
    # Grease covers a surface or coats an item; every slip, Balance check,
    # drop and Escape Artist/grapple-resist bonus is caller-rolled.
    spell('grease', [dict(
        operation='slippery-surface', applicationMode='adjudicate',
        surface=dict(reflexSaveOrFallOnCast=True, saveRepeatedEachRoundInArea=True,
                     halfSpeedBalanceDc=10, failedBalanceMeansNoMoveThenReflexOrFall=True,
                     balanceFailByFiveOrMoreFalls=True),
        item=dict(unattendedAlwaysAffected=True, wieldedGetsReflexSave=True,
                  droppedOnInitialFailure=True, reflexEachRoundToPickUpOrUse=True,
                  wearingGreasedArmorEscapeArtistBonus=10,
                  wearingGreasedArmorGrappleResistBonus=10))])
    # Teleport carries its own d% arrival table: distance is 100 miles per
    # caster level, no interplanar travel, the party size rules (one willing
    # Medium per three caster levels with the size equivalence, contact
    # required, attended objects get saves and SR) are facts, and the table
    # below is transcribed from SPELLBOOK.txt; the caller rolls d% (or
    # 1d20+80 for a false destination) and reads the outcome.
    spell('teleport', [dict(
        operation='teleport-travel', applicationMode='adjudicate',
        distanceMilesPerCasterLevel=100, interplanarTravel=False,
        **_teleport_party_rules(),
        attendedObjectsGetSavesAndSpellResistance=True,
        familiarityTable=_teleport_familiarity_table(),
        falseDestinationRoll='1d20+80', mishapDamageDice='1d10',
        mishapReroll='1d20+80')])

    spell('haste', [modifier('attack', 1), modifier('ac', 1, 'dodge'),
          modifier('save:ref', 1, 'dodge', suppressedWhen='denied-dex-to-ac'),
          {'operation': 'extra-full-attack-attack', 'amount': 1, 'atFullBab': True, 'stacking': 'noncumulative'},
          {'operation': 'movement-enhancement', 'amountFt': 30, 'maxSpeedMultiplier': 2, 'modes': 'all'}],
          countersAndDispels=['slow'])

    for key, steps, strength, dexterity, opposite in (
            ('enlarge-person', 1, 2, -2, 'reduce-person'),
            ('reduce-person', -1, -2, 2, 'enlarge-person')):
        for variant in (key, key + '-mass'):
            spell(variant, [{'operation': 'size-change', 'steps': steps,
                  'requiresCreatureType': 'humanoid', 'sizeAbilityAdjustments': {'str': strength, 'dex': dexterity},
                  'minimumAdjustedAbilityScore': 1, 'bodyWeightMultiplier': '8' if steps > 0 else '1/8',
                  'resizesWornAndCarriedGear': True, 'speedChanges': False,
                  'exclusiveGroup': 'magical-size-change', 'multipleSizeEffectsStack': False}],
                  countersAndDispels=[opposite] if variant == key else [opposite, opposite + '-mass'])

    # Common divine/transmutation buffs (canon: SPELLBOOK.txt).
    spell('divine-power', [
        modifier('ability:str', 6, 'enhancement', recalculateDerivedStats=True),
        {'operation': 'temporary-hp', 'perCasterLevel': 1},
    ])
    # Divine Power's "base attack bonus equals character level" and "turn undead as a
    # cleric of twice your level" are not simple recipient-sheet modifiers; kept reference-only.
    spell('expeditious-retreat', [modifier('speed:land', 30, 'enhancement')])
    spell('longstrider', [modifier('speed:land', 10, 'enhancement')])
    spell('jump', [modifier('skill:jump', {'kind': 'caster-level-steps', 'base': 10,
          'step': 10, 'start': 1, 'every': 4, 'max': 30}, 'enhancement')])
    spell('prayer', [
        modifier('attack', 1, 'luck', requires={'allegiance': 'ally'}),
        modifier('weapon-damage', 1, 'luck', requires={'allegiance': 'ally'}),
        modifier('save', 1, 'luck', requires={'allegiance': 'ally'}),
        modifier('skill', 1, 'luck', requires={'allegiance': 'ally'}),
        modifier('attack', -1, None, requires={'allegiance': 'enemy'}),
        modifier('weapon-damage', -1, None, requires={'allegiance': 'enemy'}),
        modifier('save', -1, None, requires={'allegiance': 'enemy'}),
        modifier('skill', -1, None, requires={'allegiance': 'enemy'}),
    ])
    # Prayer's ally/enemy split keys on a caller-supplied `allegiance` context value per actor.

    # Concentration-duration buffs: the "Concentration +" prefix is a maintenance
    # requirement, not the duration (handled by duration_timing). Rage's numeric
    # modifiers per SPELLBOOK.txt: +2 morale Str/Con, +1 morale Will, -2 AC.
    spell('rage', [
        modifier('ability:str', 2, 'morale', recalculateDerivedStats=True),
        modifier('ability:con', 2, 'morale', recalculateDerivedStats=True),
        modifier('save:will', 1, 'morale'),
        modifier('ac', -2, None),
    ])

    # Equipment-intrinsic enhancement: the bonus raises the targeted item
    # instance's enhancement (typed, highest-same-type), so it never stacks
    # with the item's own enhancement or a masterwork bonus. Canon: SPELLBOOK.txt.
    # ("Magic Vestment, Greater" has no entry in SPELLBOOK.txt and stays unwired.)
    spell('magic-weapon', [dict(operation='equipment-enhancement', equipmentKinds=['weapon'], amount=1)])
    spell('magic-weapon-greater', [dict(operation='equipment-enhancement', equipmentKinds=['weapon'],
          amount={'kind': 'caster-level-steps', 'base': 1, 'start': 1, 'every': 4, 'max': 5})])
    spell('magic-vestment', [dict(operation='equipment-enhancement', equipmentKinds=['armor', 'shield'],
          amount={'kind': 'caster-level-steps', 'base': 1, 'start': 1, 'every': 4, 'max': 5})])
    # Shillelagh: the +1 enhancement rides the equipment row; the damage part
    # is an effective-size remap — the weapon deals damage as if two size
    # categories larger (Small 1d8, Medium 2d6, Large 3d6 for a club), which
    # weapon_size_remap walks through the corpus size-damage ladder. Only a
    # nonmagical wielded club or quarterstaff qualifies; a quarterstaff gains
    # the enhancement for both ends, so the remap maps each damage part.
    # Canon: SPELLBOOK.txt.
    spell('shillelagh', [dict(operation='equipment-enhancement', equipmentKinds=['weapon'], amount=1),
                         dict(operation='weapon-size-remap', applicationMode='adjudicate',
                              sizeSteps=2, requiresNonmagical=True, wieldedOnly=True,
                              allowedBaseIds=['club', 'quarterstaff'])])
    # Keen edge doubles one weapon's threat range (piercing or slashing only, checked at the
    # sheet); multiple threat-range doublings never stack, so a boolean per instance suffices.
    spell('keen-edge', [dict(operation='equipment-threat-range', equipmentKinds=['weapon'])])
    # Polymorph/form stacks. Righteous might is a pure size change: +1 size
    # category with size bonuses (+4 Str, +2 Con), +2 enhancement natural
    # armor, and DR 3 bypassed by evil (positive-energy clerics) or good
    # (negative) — the channeled energy persists as the cast choice. Multiple
    # magical size effects do not stack, so the row shares the enlarge/reduce
    # exclusion group. Canon: SPELLBOOK.txt.
    spell('righteous-might', [
        {'operation': 'size-change', 'steps': 1,
         'sizeAbilityAdjustments': {'str': 4, 'con': 2}, 'minimumAdjustedAbilityScore': 1,
         'bodyWeightMultiplier': '8', 'resizesWornAndCarriedGear': True, 'speedChanges': False,
         'exclusiveGroup': 'magical-size-change', 'multipleSizeEffectsStack': False},
        modifier('natural-armor', 2, 'enhancement'),
        dict(operation='damage-reduction', amount=3, bypassAnyOf=[['evil']],
             choiceFields=['channel'], choiceValues={'channel': ['positive', 'negative']},
             choiceGate={'field': 'channel', 'equals': 'positive'}),
        dict(operation='damage-reduction', amount=3, bypassAnyOf=[['good']],
             choiceFields=['channel'],
             choiceGate={'field': 'channel', 'equals': 'negative'})])
    # Iron body: living iron. +6 enhancement Strength against a -6 Dexterity
    # penalty floored at score 1, DR 15/adamantine, the prose immunity list,
    # half acid and fire damage, half speed, full-plate-like armor check and
    # arcane spell failure, unarmed attacks dealing a club's damage for the
    # wielder's size while counting as armed, and the weight/physiology facts
    # the caller adjudicates (sinks in water, survives ocean pressure,
    # vulnerable to metal-targeting special attacks, cannot drink or play wind
    # instruments). Canon: SPELLBOOK.txt.
    spell('iron-body', [
        modifier('ability:str', 6, 'enhancement', recalculateDerivedStats=True),
        modifier('ability:dex', -6, floorScore=1, recalculateDerivedStats=True),
        dict(operation='damage-reduction', amount=15, bypassAnyOf=[['adamantine']]),
        dict(operation='immunity', effectTag='blindness'),
        dict(operation='immunity', effectTag='deafness'),
        dict(operation='immunity', effectTag='ability-damage'),
        dict(operation='immunity', effectTag='disease'),
        dict(operation='immunity', effectTag='drowning'),
        dict(operation='immunity', effectTag='electricity'),
        dict(operation='immunity', effectTag='poison'),
        dict(operation='immunity', effectTag='stunning'),
        dict(operation='immunity', effectTag='critical-hits'),
        dict(operation='energy-half-damage', energyTypes=['acid', 'fire'], applicationMode='adjudicate'),
        dict(operation='speed-multiplier', multiplier=0.5, mode='land', applicationMode='adjudicate'),
        dict(operation='body-armor-profile', applicationMode='adjudicate', armorCheckPenalty=-8,
             arcaneSpellFailurePercent=50, likeArmorId='armor:full-plate'),
        dict(operation='unarmed-damage-override', applicationMode='adjudicate',
             damageDiceBySize={'small': '1d4', 'medium': '1d6'}, consideredArmed=True),
        dict(operation='form-properties', applicationMode='adjudicate',
             weightFactor=10, sinksInWater=True, survivesOceanPressure=True,
             cannotDrink=True, cannotUseWindInstruments=True,
             vulnerableToMetalSpecialAttacks=True,
             noPhysiologyOrRespiration=True,
             prose='You are immune to blindness, critical hits, ability score damage, deafness, '
                   'disease, drowning, electricity, poison, stunning, and all spells or attacks '
                   'that affect your physiology or respiration, because you have no physiology '
                   'or respiration while this spell is in effect.')])
    # Tenser's transformation: a combat body, not a form swap. Enhancement
    # bonuses to Str/Dex/Con, +4 natural armor bonus (untyped), +5 competence
    # on Fortitude, simple and martial weapon proficiency, base attack bonus
    # equal to character level, and total spellcasting loss including spell
    # activation and spell completion magic items. Canon: SPELLBOOK.txt.
    spell('tensers-transformation', [
        modifier('ability:str', 4, 'enhancement', recalculateDerivedStats=True),
        modifier('ability:dex', 4, 'enhancement', recalculateDerivedStats=True),
        dict(modifier('ability:con', 4, 'enhancement', recalculateDerivedStats=True),
             hpPolicy='adjust-current-and-max-by-hd-not-temporary-hp'),
        modifier('natural-armor', 4),
        modifier('save:fort', 5, 'competence'),
        dict(operation='grants-proficiencies', categories=['simple', 'martial'], applicationMode='adjudicate'),
        dict(operation='bab-override', applicationMode='adjudicate', formula='equals-character-level'),
        dict(operation='blocks-spellcasting', applicationMode='adjudicate',
             blocks=['spells', 'spell-completion-items', 'spell-activation-items'],
             prose='You lose your spellcasting ability, including your ability to use spell '
                   'activation or spell completion magic items, just as if the spells were no '
                   'longer on your class list.')])
    # Alter self: assume a same-type form within one size category and at most
    # 5 HD (caster level cap). The row carries the spell's rules; the chosen
    # form's physical facts are caller-confirmed through
    # polymorph_forms.alter_self_profile, which validates them and composes
    # the pieces (size change, natural weapons, movement, natural armor,
    # racial skills and feats) the sheet inputs consume. Canon: SPELLBOOK.txt.
    spell('alter-self', [dict(
        operation='form-assumption', applicationMode='adjudicate',
        sameCreatureTypeRequired=True, maximumSizeSteps=1, hitDiceCap=5,
        gains=['natural-size', 'mundane-movement', 'natural-armor', 'natural-weapons',
               'racial-skill-bonuses', 'racial-bonus-feats', 'gross-physical-qualities'],
        movementCaps={'flying': 120, 'nonflying': 60},
        retainsAbilityScores=True, retainsClassBabAndSaves=True,
        keepsExtraordinaryFromClassLevels=True,
        losesOtherExtraordinary=True, noNewExtraordinary=True,
        noSupernaturalOrSpellLikeFromForm=True, templateFormsBarred=True,
        equipmentMeldsOrStays=True, disguiseBonus=10,
        choiceFields=['formCreatureId'])])
    # Align weapon and bless weapon: attacker-side alignment grants on one
    # wielded weapon instance, consumed by the caller when resolving attacks
    # against the defender's damage reduction. Align weapon grants the chosen
    # alignment tag but has no effect on a weapon that already has an
    # alignment; bless weapon makes the weapon good (overriding and
    # suppressing any other alignment), treats it as +1 for bypassing evil
    # creatures' damage reduction and striking evil incorporeal creatures
    # without granting an actual enhancement bonus, and auto-confirms all
    # criticals against evil unless the weapon already has a critical-hit
    # effect (keen, vorpal). Canon: SPELLBOOK.txt.
    spell('align-weapon', [dict(
        operation='weapon-alignment', applicationMode='adjudicate',
        choiceFields=['alignment'], choiceValues={'alignment': ['chaos', 'evil', 'good', 'law']},
        noEffectOnAlignedWeapon=True, notOnNaturalWeapons=True, bypassesDamageReduction=True)])
    spell('bless-weapon', [dict(
        operation='weapon-alignment', applicationMode='adjudicate',
        alignments=['good'], suppressesOtherAlignments=True,
        effectiveEnhancement=dict(amount=1, againstTags=['evil'],
                                  purposes=['damage-reduction', 'incorporeal-touch']),
        notAnActualEnhancementBonus=True,
        autoConfirmsCriticals=dict(againstTags=['evil'],
                                   excludesWeaponCriticalEffects=True))])

    # Morale swings per SPELLBOOK.txt; each counters and dispels the other.
    # Good hope's prose names its +2 a morale bonus; crushing despair's prose
    # states only "a –2 penalty" with no bonus type, so the penalty is untyped
    # like the bane, prayer, and rage AC penalties.
    spell('good-hope', [
        modifier('attack', 2, 'morale'), modifier('weapon-damage', 2, 'morale'),
        modifier('save', 2, 'morale'), modifier('skill', 2, 'morale'),
        modifier('ability-check', 2, 'morale'),
    ], countersAndDispels=['crushing-despair'])
    spell('crushing-despair', [
        modifier('attack', -2), modifier('weapon-damage', -2),
        modifier('save', -2), modifier('skill', -2),
        modifier('ability-check', -2),
    ], countersAndDispels=['good-hope'])

    # Magic circle mirrors its protection spell's sheet numbers; the summon-binding
    # and focused-inward functions stay reference-only. Canon: SPELLBOOK.txt.
    for key, tag in (('magic-circle-against-evil', 'evil'), ('magic-circle-against-good', 'good'),
                     ('magic-circle-against-law', 'law'), ('magic-circle-against-chaos', 'chaos')):
        spell(key, [modifier('ac', 2, 'deflection', requires={'sourceAlignmentTag': tag}),
                    modifier('save', 2, 'resistance', requires={'sourceAlignmentTag': tag})] +
              [dict(operation='blocks-mental-control', applicationMode='adjudicate',
                    blocksPossession=True, blocksMentalControl=True,
                    suppressesControlForDuration=True, controlBlockIgnoresAlignment=True,
                    controlBlockRegardlessOfSpellResistance=True,
                    summonedContactBlocked=True, summonedContactIgnoresAlignment=False,
                    atBayRequiresOvercomingSpellResistance=True,
                    contactBlockEndsOnAttackByWarded=True)])
    spell('protection-from-spells', [
        modifier('save', 8, 'resistance', requires={'saveAgainst': 'spell'}),
        modifier('save', 8, 'resistance', requires={'saveAgainst': 'spell-like-ability'}),
    ])

    # Defensive ratings fold into the sheet's item defenses and damage reduction.
    # Resist energy's ladder resolves to its prose: resistance 10 at 1st,
    # 20 at 7th level, and 30 (the maximum) at 11th.
    spell('resist-energy', [dict(operation='energy-resistance',
          energyTypes=['acid', 'cold', 'electricity', 'fire', 'sonic'],
          amount={'kind': 'caster-level-steps', 'base': 10, 'step': 10, 'start': 3, 'every': 4, 'max': 30})])
    spell('spell-resistance', [dict(operation='spell-resistance',
          amount={'kind': 'base-plus-caster-level', 'base': 12, 'perLevel': 1})])
    # Stoneskin / protection from arrows: the DR number applies to the sheet; the
    # discharge pool (10 points per caster level) is tracked by the caller, as with
    # protection from energy's absorb pool.
    spell('stoneskin', [dict(operation='damage-reduction', amount=10, bypassAnyOf=[['adamantine']],
          poolPerCasterLevel=10, poolMaximum=150)])
    spell('protection-from-arrows', [dict(operation='damage-reduction', amount=10, bypassAnyOf=[['magic']],
          attackKinds=['ranged'], poolPerCasterLevel=10, poolMaximum=100)])

    for key, record in feats.items():
        match = re.search(r'^Benefit:\s*You get a \+2 bonus on all (.+?) checks and (.+?) checks\.$', record['text'], re.M)
        if match and all(name.casefold() in skill_by_name for name in match.groups()):
            feat(key, *(modifier('skill:' + skill_by_name[name.casefold()], 2) for name in match.groups()))
    for key, stat, amount in [('improved-initiative', 'initiative', 4), ('great-fortitude', 'save:fort', 2),
                              ('lightning-reflexes', 'save:ref', 2), ('iron-will', 'save:will', 2),
                              ('toughness', 'max-hp', 3)]:
        feat(key, modifier(stat, amount, stacking='sum' if key == 'toughness' else None))
    for key in ('spell-focus', 'greater-spell-focus'):
        feat(key, modifier('spell-save-dc', 1, requires={'schoolId': '$schoolId'}))
    for key in ('spell-penetration', 'greater-spell-penetration'):
        feat(key, modifier('spell-resistance-check', 2))
    # Stunning Fist: declaration before the attack roll; on hit the foe makes a
    # Fortitude save (DC 10 + 1/2 character level + Wis modifier) or is
    # stunned for 1 round. Uses per day are level-derived at runtime (monk:
    # monk level + 1 per four other-class levels; others: 1 per four levels).
    feat('stunning-fist', dict(
        operation='stunning-attack',
        saveDcFormula='DC 10 + 1/2 your character level + your Wis modifier',
        saveDcBase=10, saveDcHalfCharacterLevel=True, saveDcAbility='wis',
        declaration='before the attack roll', requiresUnarmedDamage=True,
        oncePerRound=True,
        cannotStun=['construct', 'ooze', 'plant', 'undead', 'incorporeal',
                    'immune-to-critical-hits']))
    feat('extra-turning', modifier('turning-uses-per-day', 4, stacking='sum'))
    feat('skill-focus', modifier('skill', 3, requires={'skillId': '$skillId'}))
    for key, stat, amount in [('weapon-focus', 'attack', 1), ('greater-weapon-focus', 'attack', 1),
                              ('weapon-specialization', 'weapon-damage', 2), ('greater-weapon-specialization', 'weapon-damage', 2)]:
        feat(key, modifier(stat, amount, requires={'weaponId': '$weaponId'}))
    feat('overwhelming-critical', dict(operation='critical-extra-dice', dieSides=6,
                                      diceByMultiplier={'2': 1, '3': 2, '4': 3},
                                      requires={'weaponId': '$weaponId', 'confirmedCritical': True},
                                      excludesCriticalImmune=True))
    feat('dodge', modifier('ac', 1, 'dodge', 'once-per-effect', requires={'attackerId': '$opponentId'},
                           suppressedWhen='denied-dex-to-ac'))
    feat('point-blank-shot', *(modifier(stat, 1, requires={'attackKind': 'ranged'}, maxDistanceFt=30)
                              for stat in ('attack', 'weapon-damage')))
    feat('two-weapon-defense', modifier('ac', 1, 'shield', requires={'qualifiesForTwoWeaponDefense': True}),
         modifier('ac', 2, 'shield', requires={'qualifiesForTwoWeaponDefense': True, 'defensiveStance': True}))
    # 2026-12-15 DM ruling (live-copy intake of the Combat Reflexes feat text):
    # "With this feat, you may also make attacks of opportunity while
    # flat-footed" and the Normal line ("without this feat... can't make
    # attacks of opportunity while flat-footed") — Combat Reflexes is the
    # printed flat-footed exception (FEATS.txt). It adds Dexterity bonus
    # attacks on top of the one any character is entitled to (1 + Dex bonus;
    # the Dex 15 example totals three), still one attack per opportunity.
    # Supersedes the 2026-12-07 note that read the feat row as carrying no
    # flat-footed exception.
    feat('combat-reflexes', {'operation': 'opportunity-attacks',
                             'extraFrom': 'positive-dexterity-modifier',
                             'allowedWhileFlatFooted': True})
    # 2026-12-04 untyped-feat batch: context-gated numbers the caller confirms
    # at the moment the context holds. `conditional-bonus` rows never auto-apply
    # (application_mode fails closed to adjudicate); the values and their exact
    # triggers are typed so the caller never guesses. Canon: FEATS.txt.
    feat('combat-casting', dict(
        operation='conditional-bonus', statId='skill:concentration', amount=4,
        bonusType=None,
        whenCastingSpellOrSpellLike=True,
        contexts=['on-the-defensive', 'grappling', 'pinned']))
    feat('endurance',
         dict(operation='conditional-bonus', statId='skill:swim', amount=4, bonusType=None,
              whenResistingNonlethalDamage=True),
         dict(operation='conditional-bonus', statId='ability-check', amount=4, bonusType=None,
              contexts=['continue-running', 'avoid-nonlethal-from-forced-march',
                        'hold-breath', 'avoid-nonlethal-from-starvation-or-thirst']),
         dict(operation='conditional-bonus', statId='save:fort', amount=4, bonusType=None,
              contexts=['avoid-nonlethal-from-hot-or-cold-environments',
                        'resist-damage-from-suffocation']),
         dict(operation='armor-sleep', armorClasses=['light', 'medium'], fatigueGrant=False))
    feat('run',
         dict(operation='conditional-bonus', statId='skill:jump', amount=4, bonusType=None,
              afterRunningStart=True),
         dict(operation='run-speed', multipliersByLoad=dict(lightOrNo=5, heavyOrHeavyLoad=4),
              retainDexterityToAcWhileRunning=True))
    feat('diehard', dict(
        operation='auto-stabilize', applicationMode='adjudicate',
        hitPointRange=[-9, -1], automaticStable=True,
        actAsDisabledChoice=True,
        choiceNote='When reduced to negative hit points you may choose to act as if disabled '
                   'rather than dying; a single move or standard action per turn, and a strenuous '
                   'standard action costs 1 point of damage. Requires Endurance.'),
        dict(operation='prerequisite', featId='endurance'))
    feat('augment-summoning',
         modifier('ability:str', 4, 'enhancement', target='summoned-creature'),
         modifier('ability:con', 4, 'enhancement', target='summoned-creature'))
    feat('blind-fight', dict(
        operation='melee-concealment-reroll', applicationMode='adjudicate', rerolls=1,
        meleeInvisibleAttackerNote='An invisible attacker gets no advantages related to hitting '
                                   'you in melee: you keep your Dexterity bonus to AC and the '
                                   'attacker does not get the usual +2 for being invisible.',
        poorVisibilitySpeedFactor=0.75,
        noUseAgainstBlink=True))
    # REPUTATION.txt's feats ride the main pipe: the bake injects their records
    # (variantId 'reputation') into feats.byId, and ownership on the sheet
    # still requires the reputation variant on. The two-stat ruling:
    # 'reputation-bonus' is the value Low Profile and Renown modify, and the
    # recognition skill adjustments scale from it through the machine;
    # 'reputation-check' is the 1d20 roll Distinctive +1s. They stay separate
    # stats on purpose — merging them would inflate recognition adjustments by
    # the feat's own shift.
    feat('low-profile', modifier('reputation-bonus', -3))
    feat('renown', modifier('reputation-bonus', 3))


    # ---------------------------------------------------------------- Epic feats
    # EPIC FEATS.txt (ELH chapter 1): one typed claim per new epic feat, each
    # number taken from the feat's own printed Benefit. Flat bonuses ride
    # modifier rows (recipient-sheet); shaped prose rides adjudicate rows whose
    # fields restate the printed facts and nothing more. The thirteen
    # earlier-typed epic feats keep their machines in tools/feat_machines.py.
    def epic(key, *effects):
        feat(key, *effects)

    # Ability scores: Great X raises the score by 1 point each.
    for key, stat in [('great-strength', 'ability:str'), ('great-dexterity', 'ability:dex'),
                      ('great-constitution', 'ability:con'), ('great-intelligence', 'ability:int'),
                      ('great-wisdom', 'ability:wis'), ('great-charisma', 'ability:cha')]:
        epic(key, modifier(stat, 1, stacking='sum'))  # Special: effects stack on repeat takes
    epic('armor-skin', modifier('natural-armor', 2, 'natural-armor',
                                doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('epic-fortitude', modifier('save:fort', 4, 'resistance'))
    epic('epic-reflexes', modifier('save:ref', 4, 'resistance'))
    epic('epic-will', modifier('save:will', 4, 'resistance'))
    epic('epic-toughness', modifier('max-hp', 20, stacking='sum'))
    epic('epic-prowess', modifier('attack', 1))
    epic('epic-weapon-focus', modifier('attack', 2, requires={'weaponId': '$weaponId'}))
    epic('epic-weapon-specialization', modifier('weapon-damage', 4, requires={'weaponId': '$weaponId'},
                                                rangedLimitationFt=30))
    epic('epic-skill-focus', modifier('skill', 10, requires={'skillId': '$skillId'}))
    epic('epic-speed', modifier('speed', 30, 'enhancement',
                                doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('superior-initiative', modifier('initiative', 8, overlaps='improved-initiative'))
    epic('epic-endurance', dict(operation='modifier', statId='prolonged-physical-action-check',
                                amount=10, scope='running, swimming, holding your breath, and so on'))
    epic('epic-spell-focus', modifier('spell-save-dc', 6, requires={'schoolId': '$schoolId'},
                                      overlaps=['spell-focus', 'greater-spell-focus']))
    epic('epic-spell-penetration', modifier('spell-resistance-check', 6,
                                            overlaps=['spell-penetration', 'greater-spell-penetration']))
    epic('epic-reputation', *(modifier('skill:' + skill_by_name[name], 4)
                              for name in ('bluff', 'diplomacy', 'gather information',
                                           'intimidate', 'perform')))
    epic('legendary-wrestler', modifier('grapple-check', 10))
    epic('improved-death-attack', modifier('death-attack-dc', 2, stacking='sum'))
    epic('improved-arrow-of-death', modifier('arrow-of-death-dc', 2, stacking='sum'))
    epic('improved-ki-strike', dict(operation='natural-weapon-enhancement', amount=1,
                                    appliesTo='unarmed-strike', effectiveEnhancement=True))
    epic('improved-spell-resistance', dict(operation='spell-resistance', amount=2,
                                           appliesAs='increase to existing spell resistance',
                                           doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('improved-darkvision', dict(operation='senses', sense='darkvision', range='doubled',
                                     doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('improved-low-light-vision', dict(operation='senses', sense='low-light vision', range='doubled',
                                          doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('damage-reduction', dict(operation='damage-reduction', amount=3, bypass=None,
                                  stacksWith=['permanent magical effects', 'class features', 'this feat itself'],
                                  doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('fast-healing', dict(operation='fast-healing', amount=3, increaseExisting=3,
                              doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('energy-resistance', dict(operation='energy-resistance', amount=10, increaseExisting=10,
                                   energyTypes=['acid', 'cold', 'electricity', 'fire', 'sonic'],
                                   choiceFields=['energyType'],
                                   doesNotStackWith='magic items or nonpermanent magical effects'))
    epic('self-concealment', dict(operation='miss-chance', percent=10, equivalent='one-quarter concealment',
                                  lostWhen='you would lose your Dexterity bonus to AC'))
    epic('blinding-speed', dict(operation='haste', usesPerDay=5, roundsPerUse=1, needNotBeConsecutive=True,
                                activation='free action'))
    epic('dexterous-fortitude', dict(operation='save-substitution', fromSave='fort', toSave='ref',
                                     oncePerRound=True, evasionNotApplicable=True))
    epic('dexterous-will', dict(operation='save-substitution', fromSave='will', toSave='ref',
                                oncePerRound=True, evasionNotApplicable=True))
    epic('epic-dodge', dict(operation='avoid-all-damage', oncePerRound=True,
                            requires={'dodgedOpponent': '$opponentId'}))
    epic('combat-archery', dict(operation='no-attack-of-opportunity', attackKind='firing a bow',
                                whenThreatened=True))
    epic('improved-combat-casting', dict(operation='no-attack-of-opportunity', attackKind='casting spells',
                                         whenThreatened=True))
    epic('improved-combat-reflexes', dict(operation='opportunity-attacks', maximumPerRound=None,
                                          stillOnePerAttackerPerRound=True,
                                          requires={'weaponId': '$weaponId'}))
    epic('dire-charge', dict(operation='full-attack-on-charge', firstRoundOfCombat=True,
                             includesSurpriseRound=True))
    epic('distant-shot', dict(operation='range-penalty-removal', withinLineOfSight=True))
    epic('exceptional-deflection', dict(operation='deflect-ranged-attack',
                                        includesRangedTouchSpells=True, spellLevelAddedToDeflectDc=True))
    epic('infinite-deflection', dict(operation='deflect-arrows', deflectsPerRound=None))
    epic('reflect-arrows', dict(operation='reflect-deflected-attack',
                                attackRoll='base ranged attack bonus'))
    epic('improved-whirlwind-attack', dict(operation='melee-attack-each-threatened', fullRoundAction=True,
                                           fullBaseAttackBonus=True))
    epic('storm-of-throws', dict(operation='throw-light-weapon-each-opponent', fullRoundAction=True,
                                 radiusFt=30, fullBaseAttackBonus=True, weaponsNeedNotMatch=True))
    epic('swarm-of-arrows', dict(operation='fire-arrow-each-opponent', fullRoundAction=True,
                                 radiusFt=30, fullBaseAttackBonus=True))
    epic('instant-reload', dict(operation='crossbow-reload', attackRate='full normal attack rate',
                                provokes=False, requires={'weaponId': '$weaponId'}))
    epic('improved-manyshot', dict(operation='manyshot', arrowCap='limited only by base attack bonus',
                                   arrowFormula='two arrows, plus one arrow for every 5 points of base attack bonus above +6',
                                   precisionDamageAppliesOnce=True, onlyOneArrowCritical=True))
    epic('penetrate-damage-reduction', dict(operation='enhancement-for-damage-reduction',
                                            additionalEffectiveBonus=2))
    epic('devastating-critical', dict(operation='save-or-die', on='confirmed critical hit',
                                      save='fortitude', saveDcFormula='DC 10 + 1/2 your character level + your Strength modifier',
                                      excludesCriticalImmune=True,
                                      requires={'weaponId': '$weaponId', 'confirmedCritical': True}))
    epic('death-of-enemies', dict(operation='save-or-die', on='confirmed critical hit against a favored enemy',
                                  save='fortitude',
                                  saveDcFormula='DC 10 + 1/2 your ranger class level + your Wisdom modifier'))
    epic('bane-of-enemies', dict(operation='alignment-or-type-bane', target='favored enemies',
                                 enhancementBonusIncrease=2, damageDice='2d6',
                                 doesNotStackWith='similar abilities'))
    epic('holy-strike', dict(operation='alignment-or-type-bane', target='creatures of evil alignment',
                             damageDice='2d6', weaponConsidered='blessed', doesNotStackWith='similar abilities'))
    epic('unholy-strike', dict(operation='alignment-or-type-bane', target='creatures of good alignment',
                               damageDice='2d6', doesNotStackWith='similar abilities'))
    epic('righteous-strike', dict(operation='alignment-or-type-bane', target='creatures of chaotic alignment',
                                  damageDice='2d6', weapon='unarmed strike', doesNotStackWith='similar abilities'))
    epic('chaotic-rage', dict(operation='alignment-or-type-bane', target='creatures of lawful alignment',
                              damageDice='2d6', whileRaging=True, doesNotStackWith='similar abilities'))
    epic('thundering-rage', dict(operation='weapon-quality', quality='thundering', whileRaging=True,
                                 deafnessSaveDcFormula='DC 10 + 1/2 your level', doesNotStackWith='similar abilities'))
    epic('keen-strike', dict(operation='weapon-quality', quality='keen', weapon='unarmed strike',
                             damageType='slashing', threatRange='19-20', doesNotStackWith='similar abilities'))
    epic('vorpal-strike', dict(operation='weapon-quality', quality='vorpal', weapon='unarmed strike',
                               damageType='slashing', doesNotStackWith='similar abilities'))
    epic('spectral-strike', dict(operation='damage-incorporeal', attacksDealDamageNormally=True))
    epic('sneak-attack-of-opportunity', dict(operation='sneak-attack', appliesTo='any attack of opportunity'))
    epic('uncanny-accuracy', dict(operation='ignore-cover-and-concealment',
                                  coverIgnoredUpTo='nine-tenths cover', concealmentIgnoredUpTo='nine-tenths concealment',
                                  totalCoverOrConcealmentStillApplies=True))
    epic('lingering-damage', dict(operation='delayed-damage', trigger='sneak attack damage',
                                  repeatsOn="the target's next turn", amount='your sneak attack bonus damage'))
    epic('two-weapon-rend', dict(operation='rend', trigger='hit with a weapon in each hand in the same round',
                                 damage='base damage of the smaller weapon plus 1 1/2 times your Strength modifier',
                                 oncePerRound=True))
    epic('multiweapon-rend', dict(operation='rend', trigger='hit with two or more weapons wielded in different hands in the same round',
                                  damage='base damage of the smallest weapon that hit plus 1 1/2 times your Strength modifier',
                                  oncePerRound=True))
    epic('perfect-two-weapon-fighting', dict(operation='off-hand-attack-count', offHandEqualsPrimary=True,
                                             sameBaseAttackBonus=True))
    epic('perfect-multiweapon-fighting', dict(operation='off-hand-attack-count', eachExtraWeaponEqualsPrimary=True,
                                              sameBaseAttackBonus=True))
    epic('trap-sense', dict(operation='passive-search', trigger='pass within 5 feet of a trap',
                            check='Search', asIfActivelyLooking=True))
    epic('shattering-strike', dict(operation='break-object-with-sudden-force', check='Concentration',
                                   replacesStrengthCheck=True, fullRoundAction=True, provokes=True,
                                   cannotEscapeBonds=True))
    epic('ruinous-rage', dict(operation='object-attacks', whileRaging=True, ignoresObjectHardness=True,
                              strengthCheckToBreakObjectDoubled=True))
    epic('mobile-defense', dict(operation='defensive-stance-mobility', fiveFootAdjustmentPerRound=1,
                                keepsStanceBenefits=True))
    epic('bulwark-of-defense', dict(operation='defensive-stance-bonuses', strengthBonus=4, constitutionBonus=6,
                                    saveResistanceBonus=4, acDodgeBonus=6, replaces='normal defensive stance bonuses'))
    epic('mighty-rage', dict(operation='rage-bonuses', strengthBonus=8, constitutionBonus=8,
                             willMoraleBonus=4, replaces='normal rage bonuses'))
    epic('incite-rage', dict(operation='incite-rage', rangeFt=60, strengthBonus=4, constitutionBonus=4,
                             willMoraleBonus=2, acPenalty=-2,
                             allyDuration='3 + their Constitution modifier rounds', fatigueAtEnd=True))
    epic('improved-aura-of-courage', dict(operation='aura', aura='aura of courage',
                                          moraleSaveBonusVsFear=8))
    epic('improved-aura-of-despair', dict(operation='aura', aura='aura of despair',
                                          moraleSavePenalty=-4))
    epic('widen-aura-of-courage', dict(operation='aura-range', aura='aura of courage', radiusFt=100))
    epic('widen-aura-of-despair', dict(operation='aura-range', aura='aura of despair', radiusFt=100))
    epic('additional-magic-item-space', dict(operation='extra-magic-item-slot',
                                             choiceFields=['itemTypeId'], simultaneousItemsWornPlus=1))
    epic('augmented-alchemy', dict(operation='alchemical-item-enhancement', craftDcIncrease=20,
                                   priceMultiplier=5, damageDoubled=True, durationDoubled=True,
                                   areaDimensionsDoubled=True))
    epic('efficient-item-creation', dict(operation='item-creation-time',
                                         craftingTime="one day per 10,000 gp of the item's market price",
                                         minimumDays=1, choiceFields=['itemCreationFeatId']))
    epic('craft-epic-magic-arms-and-armor', dict(operation='epic-item-creation', itemType='magic arms and armor',
                                                 exceedsNormalLimits=True))
    epic('craft-epic-rod', dict(operation='epic-item-creation', itemType='rod', exceedsNormalLimits=True))
    epic('craft-epic-staff', dict(operation='epic-item-creation', itemType='staff', exceedsNormalLimits=True))
    epic('craft-epic-wondrous-item', dict(operation='epic-item-creation', itemType='wondrous item',
                                          exceedsNormalLimits=True))
    epic('forge-epic-ring', dict(operation='epic-item-creation', itemType='ring', exceedsNormalLimits=True))
    epic('scribe-epic-scroll', dict(operation='epic-item-creation', itemType='scroll', exceedsNormalLimits=True,
                                    cannotScribeEpicSpells=True))
    epic('master-staff', dict(operation='charge-emulation', item='staff',
                              slotCost='a spell slot equal to or higher than the spell stored in the staff',
                              slotMustBeUnused=True, functionMustMatchASpecificSpell=True))
    epic('master-wand', dict(operation='charge-emulation', item='wand',
                             slotCost='a spell slot equal to or higher than the spell stored in the wand',
                             slotMustBeUnused=True))
    epic('automatic-quicken-spell', dict(operation='free-metamagic', metamagic='quicken',
                                         maximumSpellLevel=3, noHigherSlot=True, normalQuickenLimitsApply=True))
    epic('automatic-silent-spell', dict(operation='free-metamagic', metamagic='silent',
                                        maximumSpellLevel=3, noHigherSlot=True))
    epic('automatic-still-spell', dict(operation='free-metamagic', metamagic='still',
                                       maximumSpellLevel=3, noHigherSlot=True))
    epic('enhance-spell', dict(operation='damage-cap-increase', dicePerCasterLevelIncrease=10,
                               dicePerHalfLevelIncrease=5, slotCostLevels=4))
    epic('intensify-spell', dict(operation='intensify-spell', maximizeThenDouble=True, slotCostLevels=7,
                                 cannotCombineWith=['Empower Spell', 'Maximize Spell']))
    epic('improved-heighten-spell', dict(operation='heighten-spell', maximumLevel=None))
    epic('multispell', dict(operation='quicken-spells-per-round', additionalQuickenedSpells=1))
    epic('improved-alignment-based-casting', dict(operation='caster-level-bonus', amount=3,
                                                  requires={'alignmentDescriptor': '$alignment'}))
    epic('ignore-material-components', dict(operation='ignore-material-components',
                                            doesNotAffect=['focus', 'divine focus']))
    epic('epic-spellcasting', dict(operation='epic-spellcasting',
                                   slotsPerDay='ranks in Knowledge (arcana) for arcane spells, or Knowledge (religion) or Knowledge (nature) for divine spells, divided by 10',
                                   cumulativeAcrossQualifyingTracks=True))
    epic('spontaneous-spell', dict(operation='spontaneous-conversion', converts="any prepared spell of the selected spell's level",
                                   into='the selected spell', like='a cleric converts spells into cure spells',
                                   choiceFields=['spellId']))
    epic('spontaneous-domain-access', dict(operation='spontaneous-conversion',
                                           converts='any prepared cleric spell except a domain spell',
                                           into='a domain spell of the same level in the selected domain',
                                           like='a cleric converts spells into cure spells',
                                           choiceFields=['domainId']))
    epic('permanent-emanation', dict(operation='permanent-emanation', choiceFields=['spellId'],
                                     dismissOrRestart='free action', dispelSuppressesRounds='2d4'))
    epic('tenacious-magic', dict(operation='suppress-not-dispel', choiceFields=['spellId'],
                                 suppressedRounds='1d4', durationNotCountedWhileSuppressed=True))
    epic('spell-stowaway', dict(operation='spell-stowaway', choiceFields=['spellId'], rangeFt=300,
                                requiresDirectLineOfEffect=True, effectAtOriginalCastersLevel=True))
    epic('spell-opportunity', dict(operation='touch-spell-attack-of-opportunity',
                                   provokesAsIfCastNormally=True))
    epic('spellcasting-harrier', dict(operation='concentration-penalty', on='casting defensively',
                                      penalty='1/2 your level', target='spellcasters you threaten in melee'))
    epic('improved-manifestation', dict(operation='metapsionic-power-point-limit', increase=2,
                                        powerPointsGained=19, keyAbilityMustCover='total power point cost minus 2'))
    epic('beast-companion', dict(operation='companion-scope', adds='beasts to animal friendship and companions',
                                 combinedHdLimit='not more than twice your caster level'))
    epic('beast-wild-shape', dict(operation='wild-shape-form', creatureType='beast',
                                  sizeLimitation='same as your limitation on animal size',
                                  gainsExtrordinaryAbilities=True))
    epic('plant-wild-shape', dict(operation='wild-shape-form', creatureType='plant',
                                  sizeLimitation='same as your limitation on animal size'))
    epic('vermin-wild-shape', dict(operation='wild-shape-form', creatureType='vermin',
                                   sizeLimitation='same as your limitation on animal size'))
    epic('dragon-wild-shape', dict(operation='wild-shape-form', creatureType='dragon',
                                   sizeLimitation='same as your limitation on animal size',
                                   gainsAllExtraordinaryAndSupernaturalAbilities=True))
    epic('magical-beast-wild-shape', dict(operation='wild-shape-form', creatureType='magical beast',
                                          sizeLimitation='same as your limitation on animal size',
                                          gainsAllSupernaturalAbilities=True))
    epic('diminutive-wild-shape', dict(operation='wild-shape-form', creatureType='animal', size='Diminutive'))
    epic('fine-wild-shape', dict(operation='wild-shape-form', creatureType='animal', size='Fine'))
    epic('gargantuan-wild-shape', dict(operation='wild-shape-form', creatureType='animal', size='Gargantuan'))
    epic('colossal-wild-shape', dict(operation='wild-shape-form', creatureType='animal', size='Colossal'))
    epic('undead-mastery', dict(operation='command-undead', hdLimit='ten times your level'))
    epic('zone-of-animation', dict(operation='animate-undead', via='a rebuke or command undead attempt',
                                   hdAnimated='equal to the number of undead that would be commanded by your result',
                                   obeysCommandLimit=True, freshCorpses='zombies', olderCorpses='skeletons'))
    epic('negative-energy-burst', dict(operation='rebuke-burst', area='60-foot burst', affects='living creatures',
                                       negativeLevelsIfRebuked=1, negativeLevelsIfCommanded=2,
                                       removeLevelsSaveDcFormula='DC 10 + 1/2 your effective turning level + your Charisma modifier'))
    epic('positive-energy-aura', dict(operation='turn-aura', radiusFt=15, noTurningAttemptCost=True,
                                      automaticTurnHdLimit='your effective cleric level minus 10',
                                      automaticDestroyHdLimit='your effective cleric level minus 20',
                                      totalCoverBlocks=True))
    epic('bonus-domain', dict(operation='bonus-domain', choiceFields=['domainId'],
                              grantsSpellsAndPowers=True))
    epic('deafening-song', dict(operation='bardic-music', effect='deafen all enemies', area='30-foot spread',
                                save='fortitude', saveDcFormula='DC 10 + 1/2 your class level + your Charisma modifier',
                                maximumRounds=10, countsAsSongUse=True, mayExcludeAllies=True))
    epic('hindering-song', dict(operation='bardic-music', effect='hinder enemy spellcasters', area='30-foot spread',
                                concentrationPenalty='half your level', concentrationAsIf='casting defensively',
                                maximumRounds=10, countsAsSongUse=True, mayExcludeAllies=True))
    epic('epic-inspiration', dict(operation='bardic-music', effect='all inspiration bonuses doubled'))
    epic('group-inspiration', dict(operation='bardic-music',
                                   effect='allies affected by inspire competence or inspire greatness doubled'))
    epic('inspire-excellence', dict(operation='bardic-music', effect='+4 competence bonus to one chosen ability score',
                                    requires='1 full round of hearing', lasts='while singing and 5 rounds after',
                                    countsAsSongUse=True, mindAffecting=True))
    epic('ranged-inspiration', dict(operation='bardic-music', effect='ranges of bardic music abilities doubled'))
    epic('rapid-inspiration', dict(operation='bardic-music', effect='inspiration abilities usable as a standard action'))
    epic('reactive-countersong', dict(operation='bardic-music', effect='countersong usable at any time as a reaction',
                                      otherBardicMusicMustStop=True))
    epic('music-of-the-gods', dict(operation='bardic-music', affectsImmuneToMindAffecting=True,
                                   immuneCreaturesWillSaveBonus=10))
    epic('epic-leadership', dict(operation='epic-leadership', table='Table 1–33: Epic Leadership'))
    epic('legendary-commander', dict(operation='follower-count', multiplier=10, doesNotAffectCohorts=True))
    epic('extended-life-span', dict(operation='age-categories',
                                    add="one-half the maximum result of your race's maximum age modifier",
                                    to=['middle age', 'old', 'venerable'],
                                    cannotLowerCurrentAgeCategory=True))
    epic('perfect-health', dict(operation='immunity', immuneTo='all nonmagical diseases',
                                poisonsImmuneUpToFortitudeDc=25))
    epic('polyglot', dict(operation='languages', speakAll=True, readAndWriteAllIfLiterate=True,
                          excludes=['magical script']))
    epic('legendary-tracker', dict(operation='track-surfaces',
                                   surfaces={'water': 60, 'underwater': 80, 'air': 120}))
    epic('legendary-climber', dict(operation='skill-usage', skill='Climb',
                                   ignoresPenaltiesFor=['accelerated climbing', 'rapid climbing']))
    epic('legendary-leaper', dict(operation='skill-usage', skill='Jump',
                                  distanceNotRestrictedByHeight=True))
    epic('legendary-rider', dict(operation='skill-usage', skill='Ride',
                                 noReductionOnUnfamiliarMount=True, barebackPenalty=False,
                                 controlInCombatCheckNeverRequired=True))



    # The traits-and-flaws variant (TRAITS.txt / FLAWS.txt, the owner's optional
    # 1st-level feature). Flat numeric benefits and drawbacks ride the same
    # modifier rows the feats do; context-gated numbers ride conditional-bonus
    # rows the caller confirms at the moment the context holds (they never
    # auto-apply — application_mode fails closed to adjudicate, the same
    # convention as combat-casting). The selections gate through
    # tools/traits_flaws.py; the per-level hit-point and speed adjustments, the
    # Pathetic ability reduction, the Illiterate literacy buyout, Murky-Eyed's
    # doubled concealment miss roll, and Spellgifted's caster-level shift ride
    # that module's helpers (no sheet stat carries them).
    trait_by_id = {record['id']: record for record in (traits or ())}
    flaw_by_id = {record['id']: record for record in (flaws or ())}

    def trait(key, *effects):
        trait_effects[key] = [dict(effect, id=f'trait:{key}:{i}', source=trait_by_id[key]['source'])
                              for i, effect in enumerate(effects, 1)]

    def flaw(key, *effects):
        flaw_effects[key] = [dict(effect, id=f'flaw:{key}:{i}', source=flaw_by_id[key]['source'])
                             for i, effect in enumerate(effects, 1)]

    knowledge_skill_ids = sorted(skill['id'] for skill in skills
                                 if skill['name'].casefold().startswith('knowledge'))
    skill_ids_by_key_ability = {}
    for skill in skills:
        skill_ids_by_key_ability.setdefault((skill.get('keyAbility') or '').casefold(), []).append(skill['id'])

    trait('abrasive', modifier('skill:intimidate', 1), modifier('skill:diplomacy', -1),
          modifier('skill:bluff', -1))
    trait('absent-minded', *(modifier('skill:' + skill_id, 1, documentedTrainedOnly=True)
                             for skill_id in knowledge_skill_ids))
    trait('aggressive', modifier('initiative', 2), modifier('ac', -1))
    trait('brawler', dict(operation='conditional-bonus', statId='attack', amount=1, bonusType=None,
                          whenUnarmedAttack=True, appliesToNaturalWeapons=False),
          dict(operation='conditional-bonus', statId='grapple-check', amount=1, bonusType=None,
               whenGrappleCheck=True),
          dict(operation='conditional-bonus', statId='attack', amount=-1, bonusType=None,
               whenAttackOtherThanUnarmed=True))
    trait('cautious', dict(operation='conditional-bonus', statId='ac', amount=1, bonusType='dodge',
                           whenFightingDefensivelyOrTotalDefense=True))
    trait('detached', modifier('save:will', 1), modifier('save:ref', -1))
    trait('dishonest', modifier('skill:bluff', 1), modifier('skill:diplomacy', -2))
    # Distinctive rides the reputation-check stat the variant's machines carry
    # (tools/reputation.py totals it when the caller composes a reputation
    # check); its selection stays gated on the campaign's reputation variant.
    trait('distinctive', modifier('reputation-check', 1))
    trait('easygoing', modifier('skill:gather-information', 1), modifier('skill:intimidate', -1),
          modifier('skill:sense-motive', -1))
    trait('farsighted', modifier('skill:spot', 1), modifier('skill:search', -2))
    trait('focused', modifier('skill:concentration', 1))
    trait('hard-of-hearing', modifier('skill:spot', 1), modifier('skill:listen', -2))
    trait('hardy', modifier('save:fort', 1))
    trait('honest', modifier('skill:diplomacy', 1), modifier('skill:bluff', -1),
          modifier('skill:sense-motive', -1))
    trait('illiterate', modifier('skill', 1, requires={'skillId': '$skillId'},
                                 excludesSkillIds=['decipher-script', 'forgery'],
                                 choiceNote='Any one skill except Decipher Script or Forgery'))
    trait('musclebound', *(modifier('skill:' + skill_id, 1) for skill_id in
                           sorted(skill_ids_by_key_ability.get('str', []))),
          dict(operation='conditional-bonus', statId='ability-check', amount=1, bonusType=None,
               whenAbilityCheckOfAbility='strength'))
    trait('nearsighted', modifier('skill:search', 1), modifier('skill:spot', -1))
    trait('nightsighted', dict(operation='darkvision-extension', amountFt=10),
          dict(operation='conditional-bonus', statId='skill:spot', amount=-1, bonusType=None,
               whenInBrightLight=True))
    trait('passionate', modifier('save:fort', 1), modifier('save:will', -1))
    trait('plucky', modifier('save:will', 1), modifier('save:fort', -1))
    trait('polite', modifier('skill:diplomacy', 1), modifier('skill:intimidate', -2))
    trait('reckless', modifier('attack', -1, requires={'attackKind': 'melee'}),
          modifier('weapon-damage', 1, requires={'attackKind': 'melee'}))
    trait('saddleborn', modifier('skill:ride', 1), modifier('skill:handle-animal', -1))
    trait('skinny', modifier('skill:escape-artist', 1),
          dict(operation='conditional-bonus', statId='ability-check', amount=-2, bonusType=None,
               whenStrengthCheckToAvoidBullRushOrOverrun=True))
    trait('slippery', dict(operation='conditional-bonus', statId='skill:escape-artist', amount=1,
                           bonusType=None, whenEscapingAGrappleWithEscapeArtist=True),
          dict(operation='conditional-bonus', statId='grapple-check', amount=1, bonusType=None,
               whenEscapingOrAvoidingAGrapple=True),
          dict(operation='conditional-bonus', statId='grapple-check', amount=-1, bonusType=None,
               whenOtherGrappleCheck=True))
    trait('specialized', modifier('skill', 1, requires={'skillId': '$skillId'},
                                  choiceNote='One specific Craft, Knowledge, or Profession skill'),
          dict(operation='conditional-bonus', statId='skill', amount=-2, bonusType=None,
               whenOtherSkillOfSameKindAsChoice=True))
    trait('spellgifted', dict(operation='conditional-bonus', statId='caster-level', amount=1,
                              bonusType=None, whenCastingSpellOfSchool='$schoolId'),
          dict(operation='conditional-bonus', statId='caster-level', amount=-1, bonusType=None,
               whenCastingSpellOfAnotherSchool=True))
    trait('stout', modifier('skill:escape-artist', -1),
          dict(operation='conditional-bonus', statId='ability-check', amount=2, bonusType=None,
               whenStrengthCheckToAvoidBullRushOrOverrun=True))
    trait('suspicious', modifier('skill:sense-motive', 1), modifier('skill:diplomacy', -1),
          modifier('skill:intimidate', -1))
    trait('torpid', dict(operation='conditional-bonus', statId='save', amount=1, bonusType=None,
                         whenSaveAgainstCompulsion=True),
          modifier('initiative', -2))
    trait('uncivilized', modifier('skill:handle-animal', 1),
          dict(operation='conditional-bonus', statId='wild-empathy', amount=1, bonusType=None,
               whenWildEmpathyCheck=True),
          modifier('skill:bluff', -1), modifier('skill:diplomacy', -1),
          modifier('skill:gather-information', -1))

    flaw('feeble', *(modifier('skill:' + skill_id, -2) for ability in ('str', 'dex', 'con')
                     for skill_id in sorted(skill_ids_by_key_ability.get(ability, []))),
         *(dict(operation='conditional-bonus', statId='ability-check', amount=-2, bonusType=None,
                whenAbilityCheckOfAbility=ability) for ability in ('str', 'dex', 'con')))
    flaw('inattentive', modifier('skill:listen', -4), modifier('skill:spot', -4))
    flaw('meager-fortitude', modifier('save:fort', -3))
    flaw('noncombatant', modifier('attack', -2, requires={'attackKind': 'melee'}))
    flaw('poor-reflexes', modifier('save:ref', -3))
    flaw('shaky', modifier('attack', -2, requires={'attackKind': 'ranged'}))
    flaw('unreactive', modifier('initiative', -6))
    flaw('vulnerable', modifier('ac', -1))
    flaw('weak-will', modifier('save:will', -3))

    # Monster/nonepic intake (2026-12-15): the thirteen new canon feats, one
    # row per printed benefit (each id carries exactly one row).
    feat('ability-focus', dict(operation='ability-focus', saveDcBonus=2,
                               appliesTo='all saving throws against the chosen special attack',
                               choiceFields=['specialAttackId']))
    feat('awesome-blow', dict(operation='awesome-blow', action='standard', attackRollPenalty=-4,
                              saveType='Reflex', saveDc='damage dealt', knockbackFt=10, fallProne=True,
                              straightLineOnly=True, opponentCannotEndCloser=True,
                              obstacleAndOpponentDamageDie='1d6 each', stopAdjacentToObstacle=True,
                              targetSmallerThanAttacker=True))
    feat('craft-construct', dict(operation='construct-creation',
                                 craftingTime='one day per 1,000 gp of market price',
                                 xpCostFraction='1/25 of market price',
                                 rawMaterialFraction='1/2 of market price',
                                 repairHpPerDay=20, repairGpPerHp=50,
                                 newConstructHp='average for Hit Dice'))
    feat('empower-spell-like-ability', dict(
        operation='metamagic-spell-like-ability', metamagic='empower', usesPerDay=3,
        variableNumericEffectsIncrease='one-half', opposedRollsUnaffected=True,
        noRandomVariablesUnaffected=True,
        maximumSpellLevel='half caster level (round down) –2',
        casterLevelTable='feats.spellLikeAbilityCasterLevels',
        choiceFields=['spellLikeAbilityId'], spellLikeAbilityCasterLevelMinimum=6))
    feat('hover', dict(operation='hover', hoverAsMoveAction=True, halfSpeedAnyDirection=True,
                       fullRoundActionWhenHoveringFromTurnStart=True, wingAttacksForbidden=True,
                       debrisCloudRadiusFt=60, debrisCloudMaxHeightFt=20,
                       clearVisionFt=10, concealmentFromFt=15, concealmentMissChancePercent=20,
                       totalConcealmentFromFt=25, totalConcealmentMissChancePercent=50,
                       concentrationDc='10 + 1/2 creature HD'))
    feat('improved-natural-armor', modifier('natural-armor', 1, 'natural-armor', 'sum'))
    feat('multiweapon-fighting', dict(operation='multiweapon-fighting',
                                      primaryHandPenaltyReduction=2, offHandPenaltyReduction=6,
                                      normalPrimaryPenalty=-6, normalOffHandPenalty=-10,
                                      replacesFeat='two-weapon-fighting', requires='three or more hands'))
    feat('quicken-spell-like-ability', dict(
        operation='metamagic-spell-like-ability', metamagic='quicken', action='free',
        provokesNoAttackOfOpportunity=True, oncePerRound=True, usesPerDay=3,
        maximumSpellLevel='half caster level (round down) –4',
        casterLevelTable='feats.spellLikeAbilityCasterLevels',
        castingTimeOverOneRoundForbidden=True,
        choiceFields=['spellLikeAbilityId'], spellLikeAbilityCasterLevelMinimum=10))
    feat('snatch', dict(operation='snatch', grappleOnHit=['claw', 'bite'], asImprovedGrab=True,
                        squeezesForAutomaticDamage=True,
                        threeOrMoreSizesSmallerRequired=True,
                        heldInMouthDeniesReflexSaveVsBreath=True,
                        dropAsFreeAction=True, flingAsStandardAction=True,
                        flingDistance='1d6x10 feet', flingDamage='1d6 per 10 feet',
                        flingWhileFlying='greater of fling damage or falling damage',
                        prerequisite='size Huge or larger'))
    feat('greater-multiweapon-fighting', dict(operation='multiweapon-attacks',
                                              extraAttacksPerExtraWeapon=3, penalty=-10,
                                              replacesFeat='greater-two-weapon-fighting'))
    feat('improved-flyby-attack', dict(operation='flyby-attack',
                                       movePlusStandardActionAtAnyPoint=True,
                                       noProvokeFromTargetWhenMovingThrough=True,
                                       secondMoveActionForbidden=True))
    feat('improved-multiattack', dict(operation='multiattack', secondaryNaturalAttackPenalty=0,
                                      strengthBonusToDamage='one-half'))
    feat('improved-multiweapon-fighting', dict(operation='multiweapon-attacks',
                                               baseExtraAttacks=1, extraAttacksPerExtraWeapon=2,
                                               penalty=-5, replacesFeat='improved-two-weapon-fighting'))
    return spell_effects, feat_effects, trait_effects, flaw_effects


def modifier_total(stat_id, instances, context=None, *, bonus_types=None):
    """Total matching modifiers from active (effect, instance parameters) pairs for one stat.

    Caller resolves active durations, conditions and derived stats. Unknown choices fail closed.
    Touch-AC exclusion and dodge suppression come from the bonus-type catalog
    (core mechanics.bonusTypesById) rather than hardcoded type tuples.
    """
    catalog = bonus_types or BONUS_TYPES
    context = context or {}
    best, worst, seen, total = {}, {}, set(), 0
    circumstance_best, circumstance_worst = {}, {}
    family, _, member = stat_id.partition(':')
    context = dict(context)
    if family == 'skill' and member:
        context['skillId'] = member
    for effect, params, amount in typed_effects(instances, 'modifier'):
        matching_stats = (stat_id, family, 'skill:' + member.split(':', 1)[0]) if family == 'skill' and ':' in member else (stat_id, family)
        if effect['statId'] not in matching_stats or amount is None:
            continue
        rule = catalog.get(effect.get('bonusType'), {})
        if stat_id == 'ac' and not rule.get('countsOnTouch', True):
            if context.get('attackMode') == 'touch':
                continue
            if context.get('attackMode') == 'incorporeal-touch' and not effect.get('appliesAgainstIncorporeal'):
                continue
        if (effect.get('suppressedWhen') in context.get('flags', ())
                or (stat_id == 'ac' and rule.get('suppressedWhenDeniedDex')
                    and 'denied-dex-to-ac' in context.get('flags', ()))):
            continue
        required = effect.get('requires', {})
        resolved = {k: params.get(v[1:]) if isinstance(v, str) and v.startswith('$') else v for k, v in required.items()}
        if any(v is None or (v not in context.get('sourceAlignmentTags', ()) if k == 'sourceAlignmentTag'
                             else context.get(k) != v) for k, v in resolved.items()):
            continue
        if 'maxDistanceFt' in effect:
            distance = context.get('distanceFt')
            if not isinstance(distance, (float, int)) or not 0 <= distance <= effect['maxDistanceFt']:
                continue
        bonus_type = effect.get('bonusType')
        if bonus_type and rule.get('stacking') == 'sum':
            # A repeated projection of the same effect is not a new bonus.
            identity = (effect.get('id', id(effect)), params.get('sourceId', effect.get('sourceId')))
            if identity not in seen:
                total += amount
                seen.add(identity)
        elif bonus_type and rule.get('stacking') == 'by-source':
            source = params.get('sourceId', effect.get('sourceId', effect.get('id', id(effect))))
            if not isinstance(source, (str, int)):
                raise ValueError('Circumstance sourceId must be a string or integer')
            target = circumstance_worst if amount < 0 else circumstance_best
            target[source] = (min(target.get(source, 0), amount) if amount < 0
                              else max(target.get(source, 0), amount))
        elif bonus_type or effect['stacking'] == 'highest-same-type':
            key = effect['bonusType']
            if amount < 0:
                worst[key] = min(worst.get(key, 0), amount)
            else:
                best[key] = max(best.get(key, 0), amount)
        elif effect['stacking'] == 'once-per-effect':
            if effect['id'] not in seen:
                total += amount
                seen.add(effect['id'])
        elif effect['stacking'] == 'sum':
            total += amount
    return (total + sum(best.values()) + sum(worst.values())
            + sum(circumstance_best.values()) + sum(circumstance_worst.values()))
