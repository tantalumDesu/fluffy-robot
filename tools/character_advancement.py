"""Evaluate character-level XP and grants without advancing any class."""
from math import isqrt


def _integer(value, minimum, label):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{label} must be an integer >= {minimum}')
    return value


def minimum_xp(level, track):
    formula = track['thresholdFormula']
    level = _integer(level, formula['minimumCharacterLevel'], 'Character level')
    return formula['multiplier'] * level * (level - 1)


def character_xp_track(core):
    """The character-advancement XP track from the mechanics rules."""
    for rule in core['mechanics']['rules']:
        if rule['id'] == 'character-advancement':
            return rule['mechanic']
    raise ValueError('The character-advancement XP track is missing from the core')


def enforce_xp_payment(core, character_level, xp, cost, *, payer='creator'):
    """Enforce an XP expenditure against the character's own ledger.

    The XP ledger lives on character records ('xp', or 'drainXpOverride'
    while a drain is active — effective_xp in tools/drain_history.py reads
    it). A payment may not drop the payer below the current level's minimum
    XP (the DMG no-delevel rule; the same check
    restore_character_drain applies for the restoration payment). Returns
    the XP after the debit for the caller to commit to the character
    record; the machine never mutates character state itself.
    """
    if type(xp) is not int or isinstance(xp, bool) or xp < 0:
        raise ValueError('Supply the payer\'s effective XP as a non-negative integer')
    if type(cost) is not int or isinstance(cost, bool) or cost < 0:
        raise ValueError('The XP cost must be a non-negative integer')
    if type(character_level) is not int or isinstance(character_level, bool) or character_level < 1:
        raise ValueError('Supply the payer\'s character level')
    floor = minimum_xp(character_level, character_xp_track(core))
    if xp - cost < floor:
        raise ValueError(f'{payer} cannot pay the {cost} XP without losing a level')
    return xp - cost


def level_for_xp(xp, track):
    """Return the highest threshold met, before any single-award cap."""
    xp = _integer(xp, 0, 'XP')
    units = xp // track['thresholdFormula']['multiplier']
    return (1 + isqrt(1 + 4 * units)) // 2


def character_level_grants(level, benefits):
    """Return new choices earned at this level, excluding class/racial bonuses."""
    level = _integer(level, 1, 'Character level')
    feats = benefits['generalFeats']
    abilities = benefits['abilityIncreases']
    return {
        'generalFeatChoices': feats['atFirstLevel'] if level == 1 else
                              feats['amount'] if level % feats['everyLevels'] == 0 else 0,
        'abilityScoreIncrease': abilities['amount'] if level % abilities['everyLevels'] == 0 else 0,
    }


def multiclass_xp_penalty(core, class_levels, *, race_id, sex=None, enabled=None):
    """Resolve the multiclass XP penalty for a character's current class mix.

    Canon (MULTICLASS CHARACTERS.txt): favored classes do not count — compute as
    if the character did not have them; prestige classes are exempt; each counted
    class two or more levels below the highest counted class costs 20% of earned
    XP. A human's or half-elf's highest-level class is always favored (exactly
    one class tied at the highest is exempted; the survivor sets the same bar).
    The caller resolves the option: an explicit
    `enabled` wins, else the rulesets group decides (disabled list, option list,
    then the option's defaultEnabled).
    """
    classes = {record['id']: record for record in core['progression']['classes']}
    levels = dict(class_levels)
    if not levels:
        raise ValueError('Supply the character class levels')
    unknown = sorted(set(levels) - classes.keys())
    if unknown:
        raise ValueError(f'Unknown class levels: {unknown}')
    if any(type(value) is not int or value < 1 for value in levels.values()):
        raise ValueError('Class levels must be positive integers')
    option = core['rulesets']['optionsById']['multiclass-xp-penalty']
    active = core['rulesets']['byId'][core['rulesets']['defaultId']]
    if enabled is None:
        enabled = option['id'] not in active.get('disabledOptionIds', ()) and (
            option['id'] in active.get('optionIds', ()) or option['defaultEnabled'])
    rule = next(rule for rule in core['mechanics']['rules']
                if rule['id'] == option['ruleId'])['mechanic']
    race = next((record for record in core['progression']['races'] if record['id'] == race_id), None)
    if race is None:
        raise ValueError(f'Unknown race: {race_id!r}')
    favored = race['effective']['favoredClass']
    favored_ids = set()
    highest_exempt = False
    if favored['any']:
        highest_exempt = True
    else:
        for entry in favored['classes']:
            if entry['condition'] is not None and sex is None:
                raise ValueError(f'Supply the character sex to resolve {race_id} conditional favored classes')
            if entry['condition'] is None or entry['condition'] == sex:
                favored_ids.add(entry['classId'])
    dangling = sorted(favored_ids - classes.keys())
    if dangling:
        raise ValueError(f'Favored classes missing from the class catalog: {dangling}')
    exempted = set(class_id for class_id in levels
                   if class_id in favored_ids or classes[class_id]['type'] == 'prestige')
    counted = {class_id: value for class_id, value in levels.items()
               if class_id not in exempted}
    if counted and highest_exempt:
        # A human's or half-elf's highest-level class is always favored and does
        # not count. Exactly one class tied at the top of the counted set is
        # exempted — the survivor sets the same comparison bar whichever it is,
        # and a favored or prestige class already exempt never absorbs the slot.
        top = max(counted.values())
        tied = sorted(class_id for class_id, value in counted.items() if value == top)
        exempted.add(tied[0])
        del counted[tied[0]]
    exempted = sorted(exempted)
    if not counted:
        return dict(id=option['id'], enabled=bool(enabled), applied=False, percent=0,
                    penalizedClassIds=[], referenceClassId=None, exemptedClassIds=exempted,
                    highestExempt=highest_exempt)
    highest = max(counted.values())
    reference = sorted(class_id for class_id, value in counted.items() if value == highest)[-1]
    penalized = sorted(class_id for class_id, value in counted.items()
                       if value <= highest - rule['minimumLevelGap'])
    return dict(id=option['id'], enabled=bool(enabled), applied=bool(enabled and penalized),
                percent=rule['percentPerClass'] * len(penalized) if enabled else 0,
                penalizedClassIds=penalized, referenceClassId=reference,
                exemptedClassIds=exempted, highestExempt=highest_exempt)


def apply_multiclass_xp_penalty(core, class_levels, award, *, race_id, sex=None, enabled=None):
    """Reduce an XP award by the resolved multiclass penalty; 1200 at -20% is 960.

    The -20% penalties stack with no canon cap, so a pathological class count
    can resolve past -100%; an award reduced that far records zero, never a
    negative XP change.
    """
    penalty = multiclass_xp_penalty(core, class_levels, race_id=race_id, sex=sex, enabled=enabled)
    award = _integer(award, 0, 'XP award')
    adjusted = max(0, award * (100 - penalty['percent']) // 100)
    return penalty, adjusted


def apply_xp_award(current_level, xp, award, track, benefits):
    """Resolve an already adjusted award against the applied character level."""
    xp = _integer(xp, 0, 'XP')
    award = _integer(award, 0, 'XP award')
    if level_for_xp(xp, track) != current_level or type(current_level) is not int:
        raise ValueError('Current XP and character level must agree before applying an award')
    raw_total = xp + award
    max_level = current_level + track['maxLevelsPerAdventureAward']
    retained = min(raw_total, minimum_xp(max_level + 1, track) - 1)
    attained = level_for_xp(retained, track)
    return dict(xp=retained, characterLevel=attained, discardedXp=raw_total - retained,
                grants=[dict(characterLevel=level, **character_level_grants(level, benefits))
                        for level in range(current_level + 1, attained + 1)])
