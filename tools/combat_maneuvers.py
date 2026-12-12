"""The opposed melee maneuver attempts: bull rush, disarm, feint, grapple,
overrun, sunder, trip, and the unarmed-strike profile.

SPECIAL ATTACKS.txt is the baseline; the eight Improved feats' record stamps
(feat_selection.MANEUVER_GRANTS and unarmedStrikeGrant) carry each feat's
verbatim benefit and this module consumes them attempt by attempt. The engine
computes every side's modifier stack from confirmed facts (size, ability
modifiers, feats, weapon grip, stability) and resolves each outcome from
caller-rolled d20s: dice, table-facing choices, and movement the rules leave
to the table stay caller-side. An illegal attempt raises ValueError (a bull
rush against a target two sizes larger is not an attempt); an attempt whose
outcome depends on an undetermined table fact returns a needs-review receipt
with reasonIds instead of guessing.
"""


MEDIUM_ORDER = 4

# Table: Common Armor, Weapon, and Shield Hardness and Hit Points
# (SPECIAL ATTACKS.txt). hp is the Medium value; scale by item size.
OBJECT_HP = {
    'light-blade': (10, 2), 'one-handed-blade': (10, 5), 'two-handed-blade': (10, 10),
    'light-metal-hafted': (10, 10), 'one-handed-metal-hafted': (10, 20),
    'light-hafted': (5, 2), 'one-handed-hafted': (5, 5), 'two-handed-hafted': (5, 10),
    'projectile': (5, 5), 'armor': (None, None), 'buckler': (10, 5),
    'light-wooden-shield': (5, 7), 'light-steel-shield': (10, 10),
    'heavy-wooden-shield': (5, 15), 'heavy-steel-shield': (10, 20), 'tower-shield': (5, 20),
}


def _size_categories(core):
    return core['mechanics']['sizeCategoriesById']


def _order(core, size_id):
    categories = _size_categories(core)
    if size_id not in categories:
        raise ValueError(f'Unknown size: {size_id}')
    return categories[size_id]['order']


def size_check_modifier(core, size_id):
    """±4 per size category from Medium (Bull Rush, Overrun, Trip Strength checks)."""
    return (_order(core, size_id) - MEDIUM_ORDER) * 4


def grapple_size_modifier(core, size_id):
    """The size table's special grapple column (Fine −16 ... Colossal +16)."""
    return _size_categories(core)[size_id]['grapple']


def _grants(core, feat_ids, *, stamp, maneuver=None):
    records = core['feats']['byId']
    grants = []
    for feat_id in feat_ids or ():
        record = records.get(feat_id)
        if record is None:
            raise ValueError(f'Unknown feat in maneuver facts: {feat_id}')
        grant = record.get(stamp)
        if grant is None:
            continue
        if maneuver is not None and grant['maneuver'] != maneuver:
            raise ValueError(f'{feat_id} grants {grant["maneuver"]}, not {maneuver}')
        grants.append(grant)
    return grants


def _maneuver_grant(core, side, maneuver):
    grants = _grants(core, side.get('featIds'), stamp='maneuverGrant', maneuver=maneuver)
    return grants[0] if grants else None


def _stability_bonus(side):
    """+4 on opposed checks for more than two legs or exceptional stability."""
    return 4 if side.get('legs', 2) > 2 or side.get('exceptionallyStable') else 0


def _grip_bonus(grip):
    """The disarm and sunder opposed attack roll modifier for a weapon grip.

    A two-handed wielder gains +4, a light weapon −4; an unarmed strike
    counts as a light weapon. One-handed wielders take no modifier.
    """
    if grip == 'two-handed':
        return 4
    if grip in ('light', 'unarmed'):
        return -4
    if grip == 'one-handed':
        return 0
    raise ValueError(f'Unknown weapon grip: {grip}')


def _size_difference_bonus(core, attacker, defender):
    """The larger combatant gains +4 per size category of difference (disarm/sunder)."""
    difference = _order(core, attacker['sizeId']) - _order(core, defender['sizeId'])
    return difference * 4 if difference > 0 else 0, (-difference) * 4 if difference < 0 else 0


def _check_total(roll, modifiers):
    return roll + sum(value for _, value in modifiers)


def _receipt(**fields):
    fields.setdefault('status', 'resolved')
    fields.setdefault('reasonIds', [])
    fields.setdefault('notes', [])
    fields.setdefault('consequences', [])
    fields.setdefault('attackerModifiers', [])
    fields.setdefault('defenderModifiers', [])
    return fields


def _needs_review(reasons):
    return _receipt(status='needs-review', reasonIds=reasons)


def _review(receipt, reasons):
    """Flag a post-computation receipt as needs-review, keeping the modifier stack."""
    receipt['status'] = 'needs-review'
    receipt['reasonIds'] = reasons
    return receipt


def _verify_size_limit(core, maneuver, attacker, defender):
    """Bull rush, overrun, and trip only target a defender one size larger or smaller."""
    if _order(core, defender['sizeId']) > _order(core, attacker['sizeId']) + 1:
        raise ValueError(f'A {maneuver} target may be at most one size category larger')


def _strength_stack(core, attacker, defender, maneuver, *, defender_ability='strength'):
    """The opposed Strength/Dexterity check stack shared by the strength maneuvers."""
    attacker_mods = [['size', size_check_modifier(core, attacker['sizeId'])]]
    defender_mods = [['size', size_check_modifier(core, defender['sizeId'])]]
    grant = _maneuver_grant(core, attacker, maneuver)
    if grant:
        attacker_mods.append([f'improved-{maneuver}', grant['checkBonus']])
    stability = _stability_bonus(defender)
    if stability:
        defender_mods.append(['stability', stability])
    defender_score = (defender[f'{defender_ability}Modifier'] if defender_ability != 'better'
                      else max(defender['dexterityModifier'], defender['strengthModifier']))
    return attacker_mods, defender_mods, defender_score


def resolve_bull_rush(core, *, attacker, defender, attacker_roll, defender_roll,
                      moved_with_defender=None, retreat_space_occupied=None):
    """Push the defender straight back (BULL RUSH, SPECIAL ATTACKS.txt).

    `moved_with_defender` resolves the optional move-along on a win; on a loss
    `retreat_space_occupied` resolves whether the attacker falls prone. The
    25% stray AoO chance and the movement limits stay table-side.
    """
    _verify_size_limit(core, 'bull rush', attacker, defender)
    attacker_mods, defender_mods, defender_score = _strength_stack(
        core, attacker, defender, 'bull-rush')
    if attacker.get('charging'):
        attacker_mods.append(['charge', 2])
    attacker_mods.append(['strength', attacker['strengthModifier']])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=_check_total(defender_roll,
                                                  defender_mods + [['strength', defender_score]]))
    grant = _maneuver_grant(core, attacker, 'bull-rush')
    if not grant or not grant['noAoOFromDefender']:
        receipt['notes'].append('Entering the defender\'s space provokes an attack of '
                                'opportunity from the defender')
    receipt['notes'].append('The defender\'s movement and the attacker\'s move-along '
                            'provoke attacks of opportunity from the other combatants')
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        receipt['outcome'] = 'pushed'
        receipt['pushedFt'] = 5
        receipt['notes'].append('The push cannot exceed the attacker\'s normal movement '
                                'limit')
        if moved_with_defender is not None:
            receipt['movedWithDefenderFt'] = 5 + 5 * ((receipt['attackerTotal']
                                                       - receipt['defenderTotal']) // 5) \
                if moved_with_defender else 0
        return receipt
    receipt['outcome'] = 'failed'
    if retreat_space_occupied is None:
        return _review(receipt, ['attacker-retreat-occupancy-undetermined'])
    receipt['attackerPushedBackFt'] = 5
    receipt['attackerFallsProne'] = bool(retreat_space_occupied)
    return receipt


def resolve_disarm(core, *, attacker, defender, attacker_roll, defender_roll,
                   target_item='melee-weapon', defender_weapon_grip='one-handed',
                   attack_of_opportunity_damage=None, defender_gauntlet=None,
                   grabbing_worn_item=False, poorly_secured=False,
                   defender_counter_roll=None, attacker_counter_defense_roll=None):
    """Opposed disarm attack rolls (DISARM, SPECIAL ATTACKS.txt).

    `target_item` is 'melee-weapon', another held item, or 'worn' for the
    grabbing-items variant (which must be unarmed and cannot be countered).
    """
    if defender_gauntlet == 'spiked':
        raise ValueError('A defender wearing spiked gauntlets cannot be disarmed')
    attacker_grip = attacker['weaponGrip']
    if grabbing_worn_item:
        target_item = 'worn'
        if attacker_grip != 'unarmed':
            raise ValueError('Snatching a worn item must be an unarmed disarm attempt')
        if not poorly_secured and not defender.get('pinned'):
            raise ValueError('Only a poorly secured item can be snatched without pinning '
                             'the wearer')
    attacker_mods = [['size-difference', 0]]
    defender_mods = [['size-difference', 0]]
    attacker_larger, defender_larger = _size_difference_bonus(core, attacker, defender)
    attacker_mods[0][1] = attacker_larger
    defender_mods[0][1] = defender_larger
    attacker_mods.append(['grip', _grip_bonus(attacker_grip)])
    defender_mods.append(['grip', _grip_bonus(defender_weapon_grip)])
    grant = _maneuver_grant(core, attacker, 'disarm')
    if grant:
        attacker_mods.append(['improved-disarm', grant['attackRollBonus']])
    if target_item == 'worn' and poorly_secured:
        attacker_mods.append(['poorly-secured', 4])
    if target_item != 'melee-weapon' and target_item != 'worn':
        defender_mods.append(['not-a-melee-weapon', -4])
    if defender_gauntlet == 'locked':
        defender_mods.append(['locked-gauntlet', 10])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=_check_total(defender_roll, defender_mods))
    provokes = not (grant and grant['noAoO']) and not grabbing_worn_item
    if provokes and attack_of_opportunity_damage is None:
        return _needs_review(['attack-of-opportunity-undetermined'])
    if provokes and attack_of_opportunity_damage > 0:
        receipt['outcome'] = 'failed'
        receipt['consequences'].append('The defender\'s attack of opportunity dealt '
                                       'damage: the disarm attempt fails')
        return receipt
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        receipt['outcome'] = 'disarmed'
        receipt['consequences'].append(
            'The attacker ends up with the weapon in hand' if attacker_grip == 'unarmed'
            else 'The defender\'s weapon falls to the ground in the defender\'s square')
        if target_item == 'worn':
            receipt['consequences'] = ['The snatched item is in the attacker\'s hand']
        return receipt
    receipt['outcome'] = 'defender-holds'
    if target_item == 'worn' or (grant and grant['noCounterDisarm']) or \
            target_item != 'melee-weapon':
        receipt['consequences'].append('The defender gets no counter-disarm attempt')
        return receipt
    if defender_counter_roll is None or attacker_counter_defense_roll is None:
        return _review(receipt, ['defender-counter-disarm-undetermined'])
    counter_mods = [mod for mod in defender_mods if mod[0] in ('size-difference', 'grip')]
    if defender_gauntlet == 'locked':
        counter_mods.append(['locked-gauntlet', 10])
    counter_total = _check_total(defender_counter_roll, counter_mods)
    defense_total = _check_total(attacker_counter_defense_roll,
                                 [mod for mod in attacker_mods
                                  if mod[0] in ('size-difference', 'grip')])
    receipt['counterModifiers'] = counter_mods
    receipt['counterTotal'] = counter_total
    receipt['counterResponseTotal'] = defense_total
    receipt['counterOutcome'] = 'attacker-disarmed' if counter_total > defense_total \
        else 'counter-failed'
    receipt['consequences'].append('A failed counter gives the original attacker no '
                                   'free disarm attempt')
    return receipt


def resolve_feint(core, *, attacker, defender, attacker_roll):
    """Bluff against Sense Motive + BAB (FEINT, SPECIAL ATTACKS.txt).

    The defender's Sense Motive total is `senseMotiveModifier` plus the base
    attack bonus the prose lets the target add (disable with addsBabToSenseMotive).
    """
    grant = _maneuver_grant(core, attacker, 'feint')
    defender_intelligence = defender.get('intelligence', 'normal')
    if defender_intelligence == 'nonintelligent':
        raise ValueError('Feinting against a nonintelligent creature is impossible')
    attacker_mods = [['bluff', attacker['bluffModifier']]]
    if defender_intelligence == 'animal':
        attacker_mods.append(['animal-intelligence', -8])
    elif not defender.get('humanoid', True):
        attacker_mods.append(['nonhumanoid', -4])
    defender_mods = [['sense-motive', defender['senseMotiveModifier']]]
    if defender.get('addsBabToSenseMotive', True):
        defender_mods.append(['base-attack', defender['bab']])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=_check_total(0, defender_mods),
                       action=grant['action'] if grant else 'standard')
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        receipt['outcome'] = 'deceived'
        receipt['consequences'].append('The defender loses his Dexterity bonus to AC '
                                       'against the attacker\'s next melee attack on or '
                                       'before the attacker\'s next turn')
    else:
        receipt['outcome'] = 'unmoved'
    return receipt


def start_grapple(core, *, attacker, defender, attacker_grapple_roll, defender_grapple_roll,
                  touch_attack_total=None, defender_touch_ac=None,
                  target_already_grappling=False):
    """Start a grapple: touch attack, then opposed grapple checks (GRAPPLE).

    A grapple check is base attack bonus + Strength modifier + the special
    size modifier; the target already grappling someone else denies its
    attack of opportunity and auto-succeeds the grab.
    """
    attacker_grant = _maneuver_grant(core, attacker, 'grapple')
    defender_grant = _maneuver_grant(core, defender, 'grapple')
    if target_already_grappling:
        grab_succeeds = True
        receipt_notes = ['The target is already grappling someone else: the grab '
                         'automatically succeeds and provokes no attack of opportunity']
    else:
        if not (attacker_grant and attacker_grant['noAoO']):
            receipt_notes = ['The touch attack to start the grapple provokes an attack '
                             'of opportunity from the target']
        else:
            receipt_notes = []
        if touch_attack_total is None or defender_touch_ac is None:
            return _needs_review(['touch-attack-undetermined'])
        grab_succeeds = touch_attack_total >= defender_touch_ac
    attacker_mods = [['base-attack', attacker['bab']],
                     ['strength', attacker['strengthModifier']],
                     ['size', grapple_size_modifier(core, attacker['sizeId'])]]
    defender_mods = [['base-attack', defender['bab']],
                     ['strength', defender['strengthModifier']],
                     ['size', grapple_size_modifier(core, defender['sizeId'])]]
    if attacker_grant:
        attacker_mods.append(['improved-grapple', attacker_grant['grappleCheckBonus']])
    if defender_grant:
        defender_mods.append(['improved-grapple', defender_grant['grappleCheckBonus']])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_grapple_roll, attacker_mods),
                       defenderTotal=_check_total(defender_grapple_roll, defender_mods),
                       grabSucceeds=grab_succeeds, notes=receipt_notes)
    if not grab_succeeds:
        receipt['outcome'] = 'grab-failed'
        receipt['consequences'].append('The touch attack missed: no grapple is started')
        return receipt
    receipt['outcome'] = 'attacker-grapples' if receipt['attackerTotal'] > \
        receipt['defenderTotal'] else 'defender-grapples'
    receipt['consequences'].append('The winner holds the loser and both are grappling')
    return receipt


def resolve_overrun(core, *, attacker, defender, attacker_roll=None, defender_roll=None,
                    defender_avoided=None, defender_counter_roll=None,
                    attacker_counter_response_roll=None, retreat_space_occupied=None):
    """Plow past or over the defender during movement (OVERRUN).

    The defender always gets its attack of opportunity as the attacker moves
    into the defender's space; `defender_avoided` resolves the avoid-or-block
    choice unless Improved Overrun removes it.
    """
    _verify_size_limit(core, 'overrun', attacker, defender)
    grant = _maneuver_grant(core, attacker, 'overrun')
    # Trample: an overrun from a mounted rider may not be avoided, and the
    # mount may hoof-attack any target the rider knocks down.
    trample = None
    if attacker.get('mounted'):
        for feat_id in attacker.get('featIds') or ():
            record = core['feats']['byId'].get(feat_id)
            if record is None:
                raise ValueError(f'Unknown feat in maneuver facts: {feat_id}')
            if 'trampleGrant' in record:
                trample = record['trampleGrant']
                break
    if (grant and grant['targetMayNotAvoid']) or (trample and trample['targetMayNotAvoid']):
        avoided = False
        source = 'Improved Overrun' if grant and grant['targetMayNotAvoid'] else 'Trample'
        notes = [f'{source}: the target may not choose to avoid the overrun']
    else:
        if defender_avoided is None:
            return _needs_review(['defender-avoid-or-block-undetermined'])
        avoided = defender_avoided
        notes = []
    if avoided:
        return _receipt(outcome='avoided', notes=notes + [
            'The defender avoids the overrun and suffers no ill effect; the attacker '
            'keeps moving'])
    if attacker_roll is None or defender_roll is None:
        return _receipt(status='needs-review', notes=notes,
                        reasonIds=['block-check-rolls-undetermined'])
    attacker_mods, defender_mods, defender_score = _strength_stack(
        core, attacker, defender, 'overrun', defender_ability='better')
    attacker_mods.append(['strength', attacker['strengthModifier']])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=_check_total(defender_roll,
                                                  defender_mods + [['score', defender_score]]),
                       notes=notes)
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        receipt['outcome'] = 'knocked-prone'
        receipt['consequences'].append('The defender is knocked prone and the attacker '
                                       'continues the movement')
        if trample:
            receipt['consequences'].append(
                'Trample: the mount may make one hoof attack against the prone target, '
                'gaining the standard +4 bonus on attack rolls against prone targets')
        return receipt
    receipt['outcome'] = 'held'
    counter_mods = [['size', size_check_modifier(core, defender['sizeId'])]]
    response_mods = [['size', size_check_modifier(core, attacker['sizeId'])]]
    if defender_counter_roll is None or attacker_counter_response_roll is None:
        return _review(receipt, ['defender-counter-knockdown-undetermined'])
    receipt['counterModifiers'] = counter_mods
    receipt['counterResponseModifiers'] = response_mods
    receipt['counterTotal'] = _check_total(defender_counter_roll, counter_mods)
    receipt['counterResponseTotal'] = _check_total(attacker_counter_response_roll,
                                                   response_mods)
    if retreat_space_occupied is None:
        return _review(receipt, ['attacker-retreat-occupancy-undetermined'])
    receipt['attackerPushedBackFt'] = 5
    if receipt['counterTotal'] > receipt['counterResponseTotal']:
        receipt['counterOutcome'] = 'attacker-knocked-prone'
        receipt['attackerFallsProne'] = bool(retreat_space_occupied)
    else:
        receipt['counterOutcome'] = 'counter-failed'
        receipt['attackerFallsProne'] = False
    return receipt


def _object_hp(size_categories, item_class, item_size_id):
    hardness, hp = OBJECT_HP[item_class]
    if item_class == 'armor':
        raise ValueError('Armor hit points come from its material; you cannot sunder '
                         'armor worn by another character')
    steps = size_categories[item_size_id]['order'] - MEDIUM_ORDER
    scaled = hp * (2 ** steps)
    return hardness, scaled


def resolve_sunder(core, *, attacker, defender, attacker_roll=None, defender_roll=None,
                   item_class=None, item_size_id=None, prior_damage=0, damage=None,
                   attacking_carried_object=False, carried_object_ac=None,
                   carried_object_attack_total=None, carried_object_damage=None):
    """Strike a held weapon or shield (SUNDER), or a carried/worn object.

    The held path is the opposed attack roll; the carried/worn path is a
    plain attack against AC 10 + the object's size modifier + the carrier's
    Dexterity modifier. Damage applies after hardness; `prior_damage` carries
    the object's accumulated damage.
    """
    if not ({'slashing', 'bludgeoning'} & set(attacker.get('weaponDamageTypes', ()))):
        raise ValueError('Sundering requires a slashing or bludgeoning weapon')
    grant = _maneuver_grant(core, attacker, 'sunder')
    item_size_id = item_size_id or defender['sizeId']
    if attacking_carried_object:
        if carried_object_ac is None or carried_object_attack_total is None \
                or carried_object_damage is None:
            return _needs_review(['carried-object-attack-undetermined'])
        hardness, hp = _object_hp(_size_categories(core), item_class, item_size_id)
        receipt = _receipt(outcome='hit' if carried_object_attack_total >= carried_object_ac
                           else 'miss', notes=['Attacking a carried or worn object '
                                               'provokes an attack of opportunity'])
        if receipt['outcome'] == 'hit':
            receipt['damageToObject'] = max(0, carried_object_damage - hardness)
            receipt['objectHardness'] = hardness
            receipt['objectHitPoints'] = hp
            receipt['objectPriorDamage'] = prior_damage
            receipt['objectDestroyed'] = prior_damage + receipt['damageToObject'] >= hp
        return receipt
    attacker_mods = [['size-difference', 0]]
    defender_mods = [['size-difference', 0]]
    attacker_larger, defender_larger = _size_difference_bonus(core, attacker, defender)
    attacker_mods[0][1] = attacker_larger
    defender_mods[0][1] = defender_larger
    attacker_mods.append(['grip', _grip_bonus(attacker['weaponGrip'])])
    defender_mods.append(['grip', _grip_bonus(defender['weaponGrip'])])
    if grant:
        attacker_mods.append(['improved-sunder', grant['attackRollBonus']])
    if attacker_roll is None or defender_roll is None:
        return _needs_review(['opposed-rolls-undetermined'])
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=_check_total(defender_roll, defender_mods))
    if not (grant and grant['noAoO']):
        receipt['notes'].append('Sundering a held object provokes an attack of '
                                'opportunity from the target')
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        if damage is None:
            return _review(receipt, ['damage-undetermined'])
        hardness, hp = _object_hp(_size_categories(core), item_class, item_size_id)
        receipt['outcome'] = 'struck'
        receipt['objectHardness'] = hardness
        receipt['objectHitPoints'] = hp
        receipt['objectPriorDamage'] = prior_damage
        receipt['damageToObject'] = max(0, damage - hardness)
        receipt['objectDestroyed'] = prior_damage + receipt['damageToObject'] >= hp
    else:
        receipt['outcome'] = 'missed'
        receipt['consequences'].append('A failed sunder attempt deals no damage')
    return receipt


def resolve_trip(core, *, attacker, defender, attacker_roll, defender_roll,
                 touch_attack_total=None, defender_touch_ac=None,
                 tripping_with_weapon=False, defender_mounted=False,
                 defender_ride_check=None, defender_ride_in_place=False,
                 defender_counter_roll=None, attacker_counter_response_roll=None,
                 attacker_drops_weapon=None):
    """Trip the defender (TRIP, SPECIAL ATTACKS.txt).

    The touch attack precedes the opposed Strength check. A weapon trip never
    provokes and may drop the weapon to avoid being tripped by the counter; a
    mounted defender may substitute a Ride check.
    """
    _verify_size_limit(core, 'trip', attacker, defender)
    grant = _maneuver_grant(core, attacker, 'trip')
    unarmed_strike = bool(_grants(core, attacker.get('featIds'),
                                  stamp='unarmedStrikeGrant'))
    # Unarmed attacks provoke only from armed opponents ('as normal for
    # unarmed attacks'); Improved Trip or a weapon trip removes it outright.
    provokes = defender.get('armed', True) and not (grant and grant['noAoO']) \
        and not tripping_with_weapon and not unarmed_strike
    notes = []
    if tripping_with_weapon:
        notes.append('Tripping with a weapon: a melee touch attack with the weapon, no '
                     'attack of opportunity; dropping the weapon avoids being tripped')
    if defender_mounted:
        notes.append('The defender may substitute a Ride check for its Dexterity or '
                     'Strength check; a win pulls the rider from the mount')
    if touch_attack_total is None or defender_touch_ac is None:
        return _needs_review(['touch-attack-undetermined'] +
                             (['attack-of-opportunity-undetermined'] if provokes else []))
    if provokes:
        notes.append('The unarmed trip attempt provokes an attack of opportunity from '
                     'the armed defender')
    if touch_attack_total < defender_touch_ac:
        return _receipt(outcome='grab-failed',
                        consequences=['The touch attack missed: no trip attempt is made'],
                        notes=notes)
    attacker_mods, defender_mods, defender_score = _strength_stack(
        core, attacker, defender, 'trip', defender_ability='better')
    attacker_mods.append(['strength', attacker['strengthModifier']])
    defender_total_mods = defender_mods + [['score', defender_score]]
    if defender_mounted and defender_ride_in_place and defender_ride_check is not None:
        defender_total = _check_total(defender_ride_check, defender_mods)
        defender_total_mods = defender_mods + [['ride', 0]]
    else:
        defender_total = _check_total(defender_roll, defender_total_mods)
    receipt = _receipt(attackerModifiers=attacker_mods, defenderModifiers=defender_mods,
                       attackerTotal=_check_total(attacker_roll, attacker_mods),
                       defenderTotal=defender_total, notes=notes)
    if receipt['attackerTotal'] > receipt['defenderTotal']:
        receipt['outcome'] = 'tripped'
        receipt['consequences'].append('The defender is prone (a tripped rider is '
                                       'pulled from the mount)' if defender_mounted
                                       else 'The defender is prone; standing up is a '
                                            'move action')
        if grant and grant['followUpAttackOnWin']:
            receipt['consequences'].append('Improved Trip: an immediate melee attack '
                                           'against the defender as if the attack had '
                                           'not been used for the trip attempt')
        return receipt
    receipt['outcome'] = 'held'
    counter_mods = [['size', size_check_modifier(core, defender['sizeId'])]]
    response_mods = [['size', size_check_modifier(core, attacker['sizeId'])]]
    if defender_counter_roll is None or attacker_counter_response_roll is None:
        return _review(receipt, ['defender-counter-trip-undetermined'])
    receipt['counterModifiers'] = counter_mods
    receipt['counterResponseModifiers'] = response_mods
    receipt['counterTotal'] = _check_total(defender_counter_roll, counter_mods)
    receipt['counterResponseTotal'] = _check_total(attacker_counter_response_roll,
                                                   response_mods)
    if receipt['counterTotal'] <= receipt['counterResponseTotal']:
        receipt['counterOutcome'] = 'counter-failed'
        return receipt
    if tripping_with_weapon and attacker_drops_weapon is None:
        return _review(receipt, ['weapon-drop-undetermined'])
    receipt['counterOutcome'] = 'attacker-tripped'
    if tripping_with_weapon and attacker_drops_weapon:
        receipt['attackerTripped'] = False
        receipt['consequences'].append('The attacker drops the weapon and is not tripped')
    else:
        receipt['attackerTripped'] = True
        receipt['consequences'].append('The attacker is tripped and falls prone')
    return receipt


def unarmed_strike_profile(core, attacker):
    """The Improved Unarmed Strike profile (the unarmedStrikeGrant stamp).

    The striker is armed even when unarmed, may deal lethal or nonlethal
    damage at option, does not provoke attacks of opportunity from armed
    opponents when attacking unarmed, and still gets the attack of
    opportunity against an unarmed attacker.
    """
    grants = _grants(core, attacker.get('featIds'), stamp='unarmedStrikeGrant')
    if not grants:
        raise ValueError('The unarmed strike profile requires improved-unarmed-strike')
    grant = grants[0]
    return {'armedWhileUnarmed': grant['armedWhileUnarmed'],
            'lethalDamageAtOption': grant['lethalAtOption'],
            'provokesAoOFromArmedOpponents': False,
            'getsAoOAgainstUnarmedAttackers': grant['keepsAoOAgainstUnarmedAttackers'],
            'featId': 'improved-unarmed-strike'}
