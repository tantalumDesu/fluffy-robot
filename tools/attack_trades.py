"""The declared attack trades and attack-flow plans: Power Attack, Combat
Expertise, the Cleave pair, Whirlwind Attack, Spring Attack, Mobility, and
the Weapon Finesse ability swap.

FEATS.txt is the baseline; each machine consumes its feat's record stamp
(feat_selection's trade grants) and resolves the caller's declared trade or
movement pattern into the modifier stack, checking every cap the prose
states (BAB caps, the five-foot minimums, the once-per-round cleave
economy, heavy armor's spring-attack block). Dice, maps, and the decision
to trade stay caller-side. The two-weapon-fighting family and improved
shield bash ride the existing two_weapon_routine and shield-bash machinery
(their pointers name them), and the mighty-cleaving weapon trait keys on
owning cleave itself.
"""

FINESSE_NAMED_IDS = ('weapon:rapier', 'weapon:whip', 'weapon:chain-spiked')


def _grant(core, feat_ids, stamp):
    for feat_id in feat_ids or ():
        row = core['feats']['byId'].get(feat_id)
        if row is None:
            raise ValueError(f'Unknown feat in trade facts: {feat_id}')
        if stamp in row:
            return row[stamp]
    return None


def power_attack_trade(core, *, bab, amount, grip='one-handed', natural_or_unarmed=False):
    """The Power Attack trade: subtract from melee attacks, add to melee damage.

    The amount may not exceed the base attack bonus; a two-handed weapon (or
    a one-handed weapon wielded in two hands) adds twice the number
    subtracted, a light weapon adds none (unarmed strikes and natural weapon
    attacks are excepted), and the penalty on attack rolls still applies to a
    light weapon either way. The trade lasts until the attacker's next turn.
    """
    if type(amount) is not int or not 0 <= amount <= bab:
        raise ValueError('The Power Attack trade may not exceed the base attack bonus')
    if grip not in ('light', 'one-handed', 'two-handed'):
        raise ValueError(f'Unknown weapon grip: {grip}')
    if grip == 'two-handed':
        bonus = amount * 2
    elif grip == 'light':
        bonus = amount if natural_or_unarmed else 0
    else:
        bonus = amount
    notes = ['The penalty and bonus last until your next turn']
    if grip == 'light' and not natural_or_unarmed:
        notes.append('A light weapon gains no damage bonus, though the attack '
                     'penalty still applies')
    if natural_or_unarmed:
        notes.append('Unarmed strikes and natural weapon attacks gain the bonus '
                     'despite counting as light')
    return dict(attackPenalty=-amount, meleeDamageBonus=bonus,
                twoHandedMultiplier=2 if grip == 'two-handed' else 1,
                notes=notes)


def combat_expertise_trade(core, *, bab, amount):
    """The Combat Expertise trade: up to −5 (never beyond BAB) on melee
    attack rolls for the same number as a dodge bonus to AC, lasting until
    the attacker's next action."""
    if type(amount) is not int or not 0 <= amount <= min(5, bab):
        raise ValueError('The Combat Expertise trade may not exceed 5 or the '
                         'base attack bonus')
    return dict(attackPenalty=-amount, dodgeAcBonus=amount,
                lastsUntilNextAction=True)


def cleave_plan(core, feat_ids, *, used_this_round=0):
    """The extra melee attack after dropping a creature (Cleave).

    The attack uses the same weapon at the same bonus, may not be preceded
    by a 5-foot step, and Cleave allows one use per round; Great Cleave has
    no limit. The mighty-cleaving weapon trait keys on owning cleave itself.
    """
    great = 'great-cleave' in set(feat_ids or ())
    if not great and 'cleave' not in set(feat_ids or ()):
        raise ValueError('The cleave plan requires the cleave or great-cleave feat')
    grant = _grant(core, ('great-cleave',) if great else ('cleave',), 'cleaveGrant')
    if type(used_this_round) is not int or used_this_round < 0:
        raise ValueError('Supply a non-negative used-this-round count')
    if great:
        return dict(usesRemaining=None, unlimited=True, sameWeaponSameBonus=True,
                    triggeredByDrop=True, noFiveFootStepBefore=True)
    remaining = max(0, 1 - used_this_round)
    return dict(usesRemaining=remaining, unlimited=False, sameWeaponSameBonus=True,
                triggeredByDrop=True, noFiveFootStepBefore=True)


def whirlwind_plan(core, *, opponents_in_reach, feat_ids):
    """One full-BAB melee attack against each opponent in reach, giving up
    the regular attacks and forfeiting every bonus or extra attack from
    feats, spells, or abilities."""
    if 'whirlwind-attack' not in set(feat_ids or ()):
        raise ValueError('The whirlwind plan requires the whirlwind-attack feat')
    if type(opponents_in_reach) is not int or opponents_in_reach < 0:
        raise ValueError('Supply a non-negative opponent count in reach')
    return dict(action='full-round', attacksMade=opponents_in_reach,
                oneAttackPerOpponent=True, atFullBaseAttackBonus=True,
                forfeitsBonusAttacks=True)


def spring_attack_plan(core, feat_ids, *, speed_ft, moved_before_ft, moved_after_ft,
                       armor_category='light'):
    """Move both before and after the melee attack, total within speed.

    Both legs must be at least 5 feet, the total may not exceed the speed,
    heavy armor blocks the feat, and the movement provokes no attack of
    opportunity from the attacked defender (other creatures may still
    threaten).
    """
    if 'spring-attack' not in set(feat_ids or ()):
        raise ValueError('The spring attack plan requires the spring-attack feat')
    if armor_category == 'heavy':
        raise ValueError('Spring Attack cannot be used in heavy armor')
    if type(moved_before_ft) not in (int, float) or type(moved_after_ft) not in (int, float) \
            or moved_before_ft < 0 or moved_after_ft < 0:
        raise ValueError('Supply non-negative movement for each leg')
    if moved_before_ft < 5 or moved_after_ft < 5:
        raise ValueError('Spring Attack must move at least 5 feet before and after '
                         'the attack')
    if moved_before_ft + moved_after_ft > speed_ft:
        raise ValueError('The spring attack legs exceed your speed in total')
    return dict(movedBeforeFt=moved_before_ft, movedAfterFt=moved_after_ft,
                totalMovedFt=moved_before_ft + moved_after_ft, speedLimitFt=speed_ft,
                noAoOFromAttackedDefender=True,
                notes=['Moving in this way may still provoke attacks of opportunity '
                       'from other creatures'])


def mobility_context(core, feat_ids, *, denied_dexterity=False,
                     against_movement_aoo=True):
    """The +4 dodge bonus to AC against attacks of opportunity caused by
    moving out of or within a threatened area.

    Dodge bonuses stack with each other; a condition that denies the
    Dexterity bonus to AC also denies this one, and the bonus applies only
    against movement-caused attacks of opportunity.
    """
    if 'mobility' not in set(feat_ids or ()):
        raise ValueError('The mobility context requires the mobility feat')
    grant = _grant(core, ('mobility',), 'mobilityGrant')
    if denied_dexterity:
        return dict(dodgeAcBonus=0, applies=False,
                    reason='A condition that denies the Dexterity bonus to AC also '
                           'denies dodge bonuses')
    if not against_movement_aoo:
        return dict(dodgeAcBonus=0, applies=False,
                    reason='The bonus applies only against attacks of opportunity '
                           'caused by movement')
    return dict(dodgeAcBonus=grant['dodgeAcVsMovementAoOs'], applies=True,
                stacks=True)


def finesse_applies(core, item, weapon_size_id, wielder_size_id, *, ranged=False):
    """Whether Weapon Finesse swaps Dexterity for Strength on this weapon.

    A light weapon, rapier, whip, or spiked chain made for a creature of the
    wielder's size category (natural weapons are always considered light);
    ranged weapons never finesse.
    """
    if ranged or weapon_size_id != wielder_size_id:
        return False
    return item.get('category') == 'Light Melee Weapon' or item['id'] in FINESSE_NAMED_IDS
