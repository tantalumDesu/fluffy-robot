"""Polymorph form machinery: alter self's validated, composed assumed form.

Alter self changes the caster into a creature of the same type within one size
category and at most 5 HD. The spell's rules are typed on its
`form-assumption` row; the form's physical facts are caller-confirmed (from a
corpus creature record or a DM-confirmed description). This module validates
those facts against the rules and composes the pieces a sheet projection
consumes: a size-change row in the same shape the size machinery reads, the
natural-weapon roster, mundane movement, the form's natural armor bonus, and
racial skill bonuses and feats. Canon: SPELLBOOK.txt (Alter Self).

Boundary notes carried in the profile: ability scores, class and level, hit
points, alignment, BAB and base saves are retained (so nothing replaces them);
extraordinary special attacks/qualities from class levels are kept while other
extraordinary ones and everything supernatural or spell-like from the form are
lost; equipment either stays usable on the new form or melds and becomes
nonfunctional; a +10 Disguise bonus applies while disguised as an average
member of the form's race.
"""


def _order(core, size_id):
    try:
        return core['mechanics']['sizeCategoriesById'][size_id]['order']
    except KeyError:
        raise ValueError(f'Unknown size id: {size_id}') from None


def _validate_movement(caps, movement):
    if not isinstance(movement, dict) or not movement:
        raise ValueError('Describe the form mundane movement (speeds in feet by mode)')
    for mode, speed in movement.items():
        if not isinstance(speed, (int, float)) or isinstance(speed, bool) or speed <= 0:
            raise ValueError(f'Movement speed for {mode} must be positive')
        cap = caps['flying'] if mode in ('fly', 'flying') else caps['nonflying']
        if speed > cap:
            raise ValueError(f'{mode} speed {speed} exceeds the {cap}-foot cap')


def _validate_natural_weapons(weapons):
    if not isinstance(weapons, list) or not weapons:
        raise ValueError('Describe the form natural weapons (may be an empty roster)')
    for weapon in weapons:
        if not isinstance(weapon, dict) or not weapon.get('naturalAttackId') or not weapon.get('name'):
            raise ValueError('Each natural weapon needs a naturalAttackId and a name')
        if not weapon.get('damageDice') and not weapon.get('damageText'):
            raise ValueError(f'Natural weapon {weapon["name"]} needs damage dice')


def alter_self_profile(core, caster_level, *, normal_creature_type, normal_size_id, form):
    """Validate one alter self casting's form and compose its sheet pieces.

    `form` carries the caller-confirmed physical facts: creature type, sizeId,
    hitDice, naturalArmorBonus, movement (feet by mode), naturalWeapons,
    racialSkillBonuses, racialBonusFeats, canSpeak, hasFineManipulation,
    templated, plus optional grossPhysicalQualities text. The result is a
    confirmed form record: the equivalent size-change row (steps derived from
    the two sizes), the natural-weapon roster for the sheet's natural_attacks
    input, movement, natural armor, racial skills and feats, and the retained
    and lost ability notes with the disguise bonus.
    """
    row = next(row for row in core['effects']['spellEffectsBySpellId']['alter-self']
               if row['operation'] == 'form-assumption')
    if type(caster_level) is not int or isinstance(caster_level, bool) or caster_level < 1:
        raise ValueError('Expected a positive caster level')
    if not isinstance(form, dict):
        raise ValueError('Confirm the assumed form facts')
    if row['sameCreatureTypeRequired'] and form.get('creatureType') != normal_creature_type:
        raise ValueError('The new form must be of the same creature type as your normal form')
    if form.get('templated'):
        raise ValueError('You cannot take the form of any creature with a template')
    steps = _order(core, form['sizeId']) - _order(core, normal_size_id)
    if abs(steps) > row['maximumSizeSteps']:
        raise ValueError(f'The new form must be within {row["maximumSizeSteps"]} size '
                         'category of your normal size')
    hit_dice = form.get('hitDice')
    if not isinstance(hit_dice, int) or isinstance(hit_dice, bool) or hit_dice < 1:
        raise ValueError('Supply the assumed form Hit Dice')
    if hit_dice > min(row['hitDiceCap'], caster_level):
        raise ValueError(f'The assumed form cannot exceed {min(row["hitDiceCap"], caster_level)} '
                         'Hit Dice at your caster level')
    movement = form.get('movement', {})
    _validate_movement(row['movementCaps'], movement)
    _validate_natural_weapons(form.get('naturalWeapons', []))
    natural_armor = form.get('naturalArmorBonus', 0)
    if not isinstance(natural_armor, int) or isinstance(natural_armor, bool) or natural_armor < 0:
        raise ValueError('Natural armor bonus must be a nonnegative integer')
    racial_skills = form.get('racialSkillBonuses', [])
    racial_feats = form.get('racialBonusFeats', [])
    for named, values in (('racialSkillBonuses', racial_skills), ('racialBonusFeats', racial_feats)):
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f'{named} must be a list of names')
    return dict(
        spellId='alter-self',
        sizeChange=dict(operation='size-change', steps=steps,
                        sizeAbilityAdjustments={}, minimumAdjustedAbilityScore=1,
                        resizesWornAndCarriedGear=True, speedChanges=False,
                        requiresCreatureType=normal_creature_type,
                        source={'file': 'SPELLBOOK.txt', 'heading': 'Alter Self'}),
        naturalWeapons=list(form.get('naturalWeapons', [])),
        movement=dict(movement),
        naturalArmorBonus=natural_armor,
        racialSkillBonuses=list(racial_skills),
        racialBonusFeats=list(racial_feats),
        spellcasting=dict(retained=True,
                          canUseVerbalComponents=bool(form.get('canSpeak')),
                          canUseSomaticComponents=bool(form.get('hasFineManipulation'))),
        retained='Ability scores, class and level, hit points, alignment, base attack bonus, '
                 'and base save bonuses all remain the same.',
        keepsExtraordinary='Extraordinary special attacks and qualities derived from class '
                           'levels are kept; other extraordinary ones from the normal form are '
                           'lost, and none are gained from the new form.',
        lostFromForm='No extraordinary special attacks or qualities beyond the physical '
                     'qualities, and no supernatural, spell-like abilities, darkvision, '
                     'low-light vision, blindsense, blindsight, fast healing, regeneration, '
                     'or scent.',
        equipment=dict(meldsOrStays=True,
                       note='Equipment either remains worn or held by the new form (if capable), '
                            'or melds into it and becomes nonfunctional; separated parts revert.'),
        disguiseBonus=row['disguiseBonus'],
        grossPhysicalQualities=form.get('grossPhysicalQualities'))
