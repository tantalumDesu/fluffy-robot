"""Vital statistics: starting ages, aging effects, and heights and weights.

VITAL STATISTICS.txt drives everything. The engine never rolls — the caller
supplies the rolled values (and a player may override any result with an
explicit choice, which is the canon's own first sentence: "You can choose or
randomly generate your character's age" — the same choose-first posture
covers height and weight). Class columns come from the table as
transcribed; a class off the table refuses rather than guess. Races outside
the seven transcribed ones refuse likewise.
"""
import re


def _vitals(core):
    return core['progression']['vitalStatisticsByRaceId']


def _parse_dice(expression):
    """'+2d6', '2d10', '4d%' -> (count, sides) with '%' as 100."""
    match = re.match(r'^\+?(\d+)d(%|\d+)(?: years)?$', expression.strip())
    if match is None:
        raise ValueError(f'Unrecognised dice expression: {expression!r}')
    return int(match.group(1)), 100 if match.group(2) == '%' else int(match.group(2))


def starting_age_plan(core, *, race_id, class_id):
    """The minimum and rolled starting age for a race and class.

    The minimum starting age is the race's adulthood plus the number of dice
    in the class column's entry (a +2d6 column means at least two years over
    adulthood); the caller rolls the dice and adds the total. A class in no
    column (the transcribed table carries three, and not every class lives
    in one) refuses rather than guess — the DM assigns it.
    """
    vitals = _vitals(core)
    ages = vitals['startingAgesByRaceId'].get(race_id)
    if ages is None:
        raise ValueError(f'{race_id} is not on Table: Random Starting Ages '
                         f'(the table has {sorted(vitals["startingAgesByRaceId"])})')
    column = next((index for index, classes in enumerate(vitals['classColumns'])
                   if class_id in classes), None)
    if column is None:
        raise ValueError(f'{class_id} is on no starting-age column (the table carries '
                         f'{vitals["classColumns"]}) — the DM assigns a column')
    dice = ages['columnDiceByColumn'][column]
    count, sides = _parse_dice(dice)
    return dict(raceId=race_id, classId=class_id, adulthoodYears=ages['adulthoodYears'],
                columnIndex=column, columnClasses=vitals['classColumns'][column],
                dice=dice.lstrip('+'), diceCount=count, diceSides=sides,
                minimumStartingAge=ages['adulthoodYears'] + count,
                source=ages['source'])


def aging_effect(core, *, race_id, age_years):
    """The cumulative physical and mental adjustments at the reached stage.

    The canon's step lines are deltas ("At middle age, -1 to Str, Dex, and
    Con; +1 to Int, Wis, and Cha") and the effects of each step are
    cumulative — so old age totals -3 physical and +2 mental, venerable -6
    and +3. No ability score drops below 1 through aging; the receipt carries
    the canon's own note. Below middle age, nothing adjusts.
    """
    vitals = _vitals(core)
    row = vitals['agingByRaceId'].get(race_id)
    if row is None:
        raise ValueError(f'{race_id} is not on Table: Aging Effects')
    if type(age_years) is not int or age_years < 1:
        raise ValueError('The character age is a positive whole number of years')
    cumulative = dict(physicalPenalty=0, mentalBonus=0, stage=None)
    for step in vitals['agingSteps']:
        threshold = {'middle age': row['middleAgeYears'], 'old age': row['oldYears'],
                     'venerable age': row['venerableYears']}[step['stage']]
        if age_years >= threshold:
            cumulative['physicalPenalty'] += step['physicalPenalty']
            cumulative['mentalBonus'] += step['mentalBonus']
            cumulative['stage'] = step['stage']
    return dict(raceId=race_id, ageYears=age_years,
                physicalPenalty=cumulative['physicalPenalty'],
                mentalBonus=cumulative['mentalBonus'], stage=cumulative['stage'],
                appliesTo=dict(physical=('str', 'dex', 'con'), mental=('int', 'wis', 'cha')),
                neverBelowOne=True, maximumAgeDice=row['maximumAgeDice'],
                source=row['source'])


def maximum_age(core, *, race_id, roll_total):
    """The secretly rolled maximum age: venerable plus the caller's roll.

    The roll is the DM's ("secretly roll his or her maximum age ... which
    the player does not know"); a character who reaches it dies of old age
    at some time during the following year.
    """
    vitals = _vitals(core)
    row = vitals['agingByRaceId'].get(race_id)
    if row is None:
        raise ValueError(f'{race_id} is not on Table: Aging Effects')
    count, sides = _parse_dice(row['maximumAgeDice'])
    if type(roll_total) is not int or not count <= roll_total <= count * sides:
        raise ValueError(f'The maximum-age roll is {row["maximumAgeDice"]} — a total between '
                         f'{count} and {count * sides}')
    return dict(raceId=race_id, maximumAgeYears=row['venerableYears'] + roll_total,
                venerableYears=row['venerableYears'], rollTotal=roll_total,
                dice=row['maximumAgeDice'],
                diesDuringTheFollowingYear='at some time during the following year',
                source=row['source'])


def height_and_weight(core, *, race_id, gender, height_roll=None,
                      weight_multiplier_roll=None, overrides=None):
    """The character's height and weight, from rolls or from choice.

    The canon's rule: the height-modifier roll sets the extra height, and
    that same number multiplied by the weight-modifier roll sets the extra
    weight. `height_roll` is the caller's total of the height dice (such as
    2d10); `weight_multiplier_roll` totals the weight-multiplier dice — the
    races printed with 'x 1 lb.' (gnomes, halflings) take no multiplier roll.
    `overrides` carries the player's explicit choice (`heightInches`,
    `weightLb`) and wins over any roll; with neither rolls nor overrides the
    call refuses — the engine never invents a body.
    """
    vitals = _vitals(core)
    key = f'{race_id}:{gender.casefold()}'
    row = vitals['heightAndWeightById'].get(key)
    if row is None:
        raise ValueError(f'{key} is not on Table: Random Height and Weight '
                         f'(the table has {sorted(vitals["heightAndWeightById"])})')
    overrides = dict(overrides or {})
    receipt = dict(raceId=race_id, gender=gender.casefold(),
                   baseHeightInches=row['baseHeightInches'],
                   baseWeightLb=row['baseWeightLb'],
                   heightDice=row['heightDice'],
                   weightMultiplier=row['weightMultiplier'],
                   source=row['source'])
    height_inches = overrides.get('heightInches')
    weight_lb = overrides.get('weightLb')
    if height_inches is not None:
        if type(height_inches) is not int or height_inches < 1:
            raise ValueError('The chosen height is a positive whole number of inches')
    else:
        count, sides = _parse_dice(row['heightDice'])
        if type(height_roll) is not int or not count <= height_roll <= count * sides:
            raise ValueError(f'The height roll is {row["heightDice"]} — a total between '
                             f'{count} and {count * sides}, or choose the height outright')
        height_inches = row['baseHeightInches'] + height_roll
        receipt['heightRoll'] = height_roll
    if weight_lb is not None:
        if type(weight_lb) is not int or weight_lb < 1:
            raise ValueError('The chosen weight is a positive whole number of pounds')
    else:
        if height_roll is None:
            raise ValueError('The weight rule multiplies the height roll — supply it, '
                             'or choose the weight outright')
        multiplier_text = row['weightMultiplier']
        if multiplier_text == '0':
            extra_weight = height_roll  # the 'x 1 lb.' races: no multiplier roll
            receipt['weightMultiplierRoll'] = None
        else:
            count, sides = _parse_dice(multiplier_text)
            if type(weight_multiplier_roll) is not int or not count <= weight_multiplier_roll <= count * sides:
                raise ValueError(f'The weight-multiplier roll is {multiplier_text} — a total '
                                 f'between {count} and {count * sides}, or choose the weight outright')
            extra_weight = height_roll * weight_multiplier_roll
            receipt['weightMultiplierRoll'] = weight_multiplier_roll
        weight_lb = int(row['baseWeightLb'] + extra_weight)
        receipt['extraWeightLb'] = extra_weight
    receipt['heightInches'] = height_inches
    receipt['weightLb'] = weight_lb
    receipt['chosen'] = {'heightInches': 'heightInches' in overrides,
                         'weightLb': 'weightLb' in overrides}
    return receipt
