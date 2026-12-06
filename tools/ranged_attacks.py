"""The ranged attack plan machines: range increments, cover and melee
modifiers, rapid shot, manyshot, shot on the run, deflect and snatch arrows,
and quick draw.

WEAPONS.txt is the baseline: its Thrown Weapons and Projectile Weapons
prose lists classify each catalogue weapon's delivery, the −2 cumulative
per-increment penalty and the five/ten increment maxima set the range
rules, and the eight feats' record stamps (feat_selection's ranged grants)
carry each feat's verbatim benefit. The machines compute the modifier
stacks and action patterns from confirmed caller facts; dice, movement,
and targeting stay table-side. An illegal attempt raises ValueError; a
reaction whose round-use is spent raises likewise.
"""

THROWN_WEAPONS = ('dagger', 'club', 'shortspear', 'spears', 'spear', 'dart', 'javelin',
                  'throwing axe', 'light hammer', 'trident', 'shuriken', 'net')
PROJECTILE_WEAPONS = ('light crossbow', 'sling', 'heavy crossbow', 'shortbow',
                      'composite shortbow', 'longbow', 'composite longbow',
                      'hand crossbow', 'repeating crossbow')

IMPROVISED_THROW_INCREMENT_FT = 10
IMPROVISED_THROW_PENALTY = -4
PENALTY_PER_INCREMENT = -2
THROWN_MAX_INCREMENTS = 5
PROJECTILE_MAX_INCREMENTS = 10


def _delivery_name(item):
    """'Axe, throwing' and 'Crossbow, heavy' reorder to the prose's word order."""
    name = item['name'].casefold()
    if ',' in name:
        first, rest = (part.strip() for part in name.split(',', 1))
        name = f'{rest} {first}'
    return name


def delivery_kind(core, weapon_id):
    """Classify a weapon's delivery from WEAPONS.txt: 'projectile', 'thrown', or None.

    A melee weapon without a range increment can still be hurled as an
    improvised throw; that case returns None rather than a class.
    """
    item = core['inventory']['itemsById'].get(weapon_id)
    if item is None or item.get('kind') != 'weapon':
        raise ValueError(f'Unknown weapon: {weapon_id}')
    name = _delivery_name(item)
    if name in PROJECTILE_WEAPONS:
        return 'projectile'
    if name in THROWN_WEAPONS:
        return 'thrown'
    return None


def _grant(core, feat_ids, stamp):
    for feat_id in feat_ids or ():
        row = core['feats']['byId'].get(feat_id)
        if row is None:
            raise ValueError(f'Unknown feat in ranged facts: {feat_id}')
        if stamp in row:
            return row[stamp]
    return None


def _owns(core, feat_ids, feat_id):
    return feat_id in set(feat_ids or ())


def range_increment_ft(core, weapon_id, *, feat_ids=(), far_shot=False,
                       improvised_throw=False):
    """The weapon's range increment with Far Shot's delivery multipliers.

    WEAPONS.txt: each full increment costs −2 on the attack roll; a thrown
    weapon's maximum range is five increments, a projectile's ten. Throwing
    a weapon not designed to be thrown uses the 10-foot improvised increment
    at −4 on the attack roll, and Far Shot does not multiply it. Far Shot
    multiplies a projectile's increment by 1-1/2 and a thrown weapon's by 2.
    """
    item = core['inventory']['itemsById'][weapon_id]
    kind = delivery_kind(core, weapon_id)
    if kind is None and improvised_throw:
        return dict(incrementFt=IMPROVISED_THROW_INCREMENT_FT,
                    attackPenalty=IMPROVISED_THROW_PENALTY,
                    penaltyPerIncrement=PENALTY_PER_INCREMENT,
                    maximumRangeFt=IMPROVISED_THROW_INCREMENT_FT * THROWN_MAX_INCREMENTS,
                    delivery='improvised-throw')
    if kind is None:
        raise ValueError(f'{item["name"]} has no ranged delivery; throw it as an '
                         'improvised throw')
    multiplier = 1
    if far_shot:
        far = _grant(core, feat_ids, 'farShotGrant')
        multiplier = (far or {}).get(f'{kind}Multiplier', 1.5 if kind == 'projectile' else 2)
    increment = item.get('rangeIncrementFt')
    if increment is None:
        raise ValueError(f'{item["name"]} has no range increment in the catalogue')
    return dict(incrementFt=increment * multiplier,
                penaltyPerIncrement=PENALTY_PER_INCREMENT,
                maximumRangeFt=increment * (PROJECTILE_MAX_INCREMENTS if kind == 'projectile'
                                            else THROWN_MAX_INCREMENTS),
                delivery=kind, farShotMultiplier=multiplier if far_shot else None)


def ranged_attack_modifiers(core, *, feat_ids, target_engaged_in_melee=False,
                            target_cover_ac_bonus=0, target_total_cover=False,
                            target_concealment_miss_percent=0,
                            target_total_concealment=False,
                            target_grappled_by_opponent=False):
    """The cover, concealment, and melee-engagement modifiers for one shot.

    Precise Shot removes the −4 penalty for shooting or throwing at an
    opponent engaged in melee; Improved Precise Shot ignores the AC bonus of
    anything less than total cover and the miss chance of anything less than
    total concealment, and strikes the chosen grappled opponent rather than
    the grappler.
    """
    modifiers, ignored, notes = [], [], []
    if target_engaged_in_melee:
        if _owns(core, feat_ids, 'precise-shot') or \
                _owns(core, feat_ids, 'improved-precise-shot'):
            ignored.append('shooting-into-melee')
        else:
            modifiers.append(['shooting-into-melee', -4])
    precise = _grant(core, feat_ids, 'improvedPreciseShotGrant')
    if precise:
        if target_cover_ac_bonus and not target_total_cover:
            ignored.append(f'cover-ac-{target_cover_ac_bonus}')
            notes.append('Improved Precise Shot: the target\'s cover bonus to AC '
                         'below total cover does not apply')
        if target_concealment_miss_percent and not target_total_concealment:
            ignored.append(f'concealment-miss-{target_concealment_miss_percent}')
            notes.append('Improved Precise Shot: the target\'s concealment miss chance '
                         'below total concealment does not apply')
        if target_grappled_by_opponent:
            notes.append('Improved Precise Shot: the shot automatically strikes the '
                         'grappled opponent you have chosen')
    cover = 0 if precise and not target_total_cover else target_cover_ac_bonus
    miss = 0 if precise and not target_total_concealment else target_concealment_miss_percent
    return dict(modifiers=modifiers, ignoredFacts=ignored, notes=notes,
                effectiveCoverAcBonus=cover,
                effectiveConcealmentMissPercent=miss,
                shootingIntoMeleePenalty=0 if 'shooting-into-melee' in ignored else
                (-4 if target_engaged_in_melee else 0))


def rapid_shot_plan(core, bab, *, feat_ids):
    """One extra ranged attack at the highest base attack bonus, all rolls −2.

    The extra attack and the round's normal attacks each take −2; the feat
    requires the full attack action. The normal iterative count follows the
    base attack bonus (+5 steps).
    """
    if not _owns(core, feat_ids, 'rapid-shot'):
        raise ValueError('rapid-shot-plan requires the rapid-shot feat')
    grant = _grant(core, feat_ids, 'rapidShotGrant') or {}
    normal = 1 + (bab >= 6) + (bab >= 11) + (bab >= 16)
    return dict(action='full-round', normalAttacks=normal,
                extraAttacks=grant.get('extraAttacks', 1),
                totalAttacks=normal + grant.get('extraAttacks', 1),
                attackPenaltyPerRoll=grant.get('attackPenaltyPerRoll', -2))


def manyshot_plan(core, bab, distance_ft, *, feat_ids):
    """The standard-action volley: one roll, several arrows, one target.

    Two arrows within 30 feet, one more per 5 BAB above +6 to a maximum of
    four; the roll takes −4, with a cumulative −2 per arrow after the second
    (−6 for three, −8 for four). Damage reduction and other resistances apply
    separately to each arrow; precision-based damage applies once.
    """
    if not _owns(core, feat_ids, 'manyshot'):
        raise ValueError('manyshot-plan requires the manyshot feat')
    if distance_ft > 30:
        raise ValueError('Manyshot fires only at an opponent within 30 feet')
    grant = _grant(core, feat_ids, 'manyshotGrant') or {}
    arrows = min(grant.get('maximumArrows', 4),
                 2 + max(0, (bab - 6)) // 5)
    penalty = grant.get('basePenalty', -4) + \
        grant.get('penaltyPerArrowAfterSecond', -2) * max(0, arrows - 2)
    return dict(action=grant.get('action', 'standard'), arrows=arrows,
                attackPenalty=penalty, singleAttackRoll=True,
                maximumRangeFt=30,
                resistancesApplyPerArrow=True, precisionDamageAppliesOnce=True)


def shot_on_the_run_plan(core, *, speed_ft, moved_before_ft, moved_after_ft, feat_ids):
    """Move both before and after a ranged attack action, total within speed."""
    if not _owns(core, feat_ids, 'shot-on-the-run'):
        raise ValueError('shot-on-the-run-plan requires the shot-on-the-run feat')
    if moved_before_ft < 0 or moved_after_ft < 0 or \
            moved_before_ft + moved_after_ft > speed_ft:
        raise ValueError('Shot on the Run cannot move farther than your speed in total')
    return dict(action='attack', movedBeforeFt=moved_before_ft,
                movedAfterFt=moved_after_ft, totalMovedFt=moved_before_ft + moved_after_ft,
                speedLimitFt=speed_ft)


def _deflect_gates(core, feat_ids, stamp, *, aware, flat_footed, hand_free, massive,
                   from_spell_effect, used_this_round):
    grant = _grant(core, feat_ids, stamp)
    if grant is None:
        raise ValueError(f'Deflection requires the deflect-arrows feat (missing {stamp})')
    if not aware or flat_footed:
        raise ValueError('Deflection requires awareness of the attack and not being '
                         'flat-footed')
    if massive:
        raise ValueError('Unusually massive ranged weapons cannot be deflected')
    if from_spell_effect:
        raise ValueError('Ranged attacks generated by spell effects cannot be deflected')
    if not hand_free:
        raise ValueError('Deflection requires at least one hand free, holding nothing')
    if used_this_round:
        raise ValueError('The deflection has already been used this round')
    return grant


def deflect_ranged_attack(core, *, feat_ids, aware, flat_footed, hand_free,
                          massive=False, from_spell_effect=False, used_this_round=False):
    """Once per round, deflect a ranged weapon hit before it deals damage.

    The reaction costs no action; the caller supplies the awareness, seat,
    and weapon facts. Attempting the deflection consumes the round's use.
    """
    _deflect_gates(core, feat_ids, 'deflectArrowsGrant', aware=aware, flat_footed=flat_footed,
                   hand_free=hand_free, massive=massive, from_spell_effect=from_spell_effect,
                   used_this_round=used_this_round)
    return dict(deflected=True, countsAsAction=False, oncePerRound=True)


def snatch_ranged_attack(core, *, feat_ids, aware, flat_footed, hand_free,
                         thrown_weapon=False, catch_choice=None,
                         massive=False, from_spell_effect=False, used_this_round=False):
    """Catch the weapon instead of deflecting it (snatch-arrows on Deflect Arrows).

    Thrown weapons can immediately be thrown back at the original attacker
    (even though it is not your turn) or kept for later use; choose at the
    catch. The same once-per-round and awareness gates as Deflect Arrows hold.
    """
    if not _owns(core, feat_ids, 'snatch-arrows'):
        raise ValueError('Snatch Arrows requires the snatch-arrows feat')
    if not _owns(core, feat_ids, 'deflect-arrows'):
        raise ValueError('Snatch Arrows is used with the Deflect Arrows feat')
    _deflect_gates(core, feat_ids, 'snatchArrowsGrant', aware=aware, flat_footed=flat_footed,
                   hand_free=hand_free, massive=massive, from_spell_effect=from_spell_effect,
                   used_this_round=used_this_round)
    result = dict(catched=True, deflected=False, countsAsAction=False, oncePerRound=True)
    if thrown_weapon and catch_choice:
        if catch_choice not in ('throw-back', 'keep'):
            raise ValueError('A caught thrown weapon is thrown back or kept')
        result['catchChoice'] = catch_choice
        result['thrownBackAtOriginalAttacker'] = catch_choice == 'throw-back'
        result['notes'] = ['Thrown back even though it is not your turn'
                           if catch_choice == 'throw-back' else
                           'Kept for later use']
    return result


def draw_plan(core, *, feat_ids, hidden=False):
    """Quick Draw: a weapon comes to hand as a free action.

    A hidden weapon (Sleight of Hand) is drawn as a move action, and thrown
    weapons are thrown at the character's full normal rate of attacks.
    """
    if not _owns(core, feat_ids, 'quick-draw'):
        raise ValueError('draw-plan requires the quick-draw feat')
    grant = _grant(core, feat_ids, 'quickDrawGrant') or {}
    if hidden:
        return dict(drawAction=grant.get('hiddenDrawAction', 'move'),
                    fullRateThrowing=grant.get('fullRateThrowing', True))
    return dict(drawAction=grant.get('drawAction', 'free'),
                fullRateThrowing=grant.get('fullRateThrowing', True))
