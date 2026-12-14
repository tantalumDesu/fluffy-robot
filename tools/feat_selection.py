"""Extract feat requirements and validate selections against a level-time snapshot."""
import re

if __package__:
    from .ability_scores import ability_modifier
    from .feat_grants import weapon_proficiency_grants
    from .weapon_focus import special_choices, weapon_focus_choices
else:
    from ability_scores import ability_modifier
    from feat_grants import weapon_proficiency_grants
    from weapon_focus import special_choices, weapon_focus_choices


CHOICES = {
    **dict.fromkeys(('exotic-weapon-proficiency', 'martial-weapon-proficiency', 'greater-weapon-focus',
                     'greater-weapon-specialization', 'improved-critical', 'rapid-reload',
                     'weapon-focus', 'weapon-specialization', 'overwhelming-critical'), 'weaponId'),
    'improved-natural-attack': 'naturalAttackId', 'skill-focus': 'skillId',
    'spell-focus': 'schoolId', 'greater-spell-focus': 'schoolId', 'familiar-spell': 'spellId',
}
# These choices have constraints beyond simply supplying an ID.
CHOICE_REVIEW = {'exotic-weapon-proficiency', 'martial-weapon-proficiency', 'improved-critical',
                 'rapid-reload', 'improved-natural-attack', 'overwhelming-critical', 'familiar-spell'}
# The opposed maneuver feats (SPECIAL ATTACKS.txt): the exact benefit prose each
# stamp states. tools/combat_maneuvers.py consumes these attempt by attempt.
MANEUVER_GRANTS = {
    'improved-bull-rush': {'noAoOFromDefender': True, 'checkBonus': 4},
    'improved-disarm': {'noAoO': True, 'noCounterDisarm': True, 'attackRollBonus': 4},
    'improved-feint': {'action': 'move'},
    'improved-grapple': {'noAoO': True, 'grappleCheckBonus': 4},
    'improved-overrun': {'targetMayNotAvoid': True, 'checkBonus': 4},
    'improved-sunder': {'noAoO': True, 'attackRollBonus': 4},
    'improved-trip': {'noAoO': True, 'checkBonus': 4, 'followUpAttackOnWin': True},
}


def _field(text, label):
    match = re.search(rf'^{label}\s*:\s*(.*?)(?=^[A-Z][\w ]*\s*:|\Z)', text, re.M | re.S)
    return match[1].strip() if match else ''


def _clause(text, feat_names):
    normalized = text.casefold()
    for pattern, kind in (
        (r'(str|dex|con|int|wis|cha) (\d+)', 'ability'),
        (r'(base attack bonus) \+(\d+)', 'baseAttackBonus'),
        (r'(caster|character|fighter|wizard) level (\d+)(?:st|nd|rd|th)?', 'level'),
        (r'(ride|spellcraft|intimidate|perform \(any one\)) (\d+) ranks?', 'skillRanks'),
        (r'(sneak attack) \+(\d+)d6', 'sneakAttackDice'),
        (r'(rage) (\d+)/day', 'rageUsesPerDay'),
    ):
        if match := re.fullmatch(pattern, normalized):
            return dict(kind=kind, key=match[1].replace(' (any one)', ''), minimum=int(match[2]))
    if normalized == 'familiar':
        return dict(kind='hasFamiliar')
    if normalized in ('proficiency with selected weapon', 'proficient with weapon',
                      'weapon proficiency (crossbow type chosen)'):
        return dict(kind='weaponProficiency', choiceKey='weaponId')
    for suffix in (' with selected weapon', ' (chosen weapon)'):
        if normalized.endswith(suffix) and normalized[:-len(suffix)] in feat_names:
            return dict(kind='feat', featId=feat_names[normalized[:-len(suffix)]], choiceKey='weaponId')
    if normalized == 'spell focus (conjuration)':
        return dict(kind='feat', featId='spell-focus', choiceKey='schoolId', choiceValue='conjuration')
    if normalized in feat_names:
        return dict(kind='feat', featId=feat_names[normalized])
    known_features = {'ability to turn or rebuke creatures': 'turn-or-rebuke-creatures',
                      'ability to turn or rebuke undead': 'turn-or-rebuke-undead',
                      'wild shape ability': 'wild-shape', 'bardic music class feature': 'bardic-music',
                      'smite ability (from class feature or domain granted power)': 'smite',
                      'ability to wild shape into an elemental': 'elemental-wild-shape',
                      'natural weapon': 'natural-weapon'}
    if normalized in known_features:
        return dict(kind='feature', key=known_features[normalized])
    if normalized == 'five or more favored enemies':
        return dict(kind='favoredEnemyCount', minimum=5)
    if normalized == 'four metamagic feats':
        return dict(kind='metamagicFeatCount', minimum=4)
    return dict(kind='manual', text=text)


def encode_feats(feats, maximum_casting_rows):
    casting_options = [dict(classId=class_id, tradition=tradition, ability=ability,
                            minimumSpellcastingLevel=int(level), minimumAbilityScore=int(score),
                            source={'file': 'EPIC FEATS.txt', 'line': line})
                       for line, (class_id, tradition, ability, level, score) in maximum_casting_rows]
    names = {record['name'].casefold(): key for key, record in feats.items()}
    for key, record in feats.items():
        text = record['text']
        raw = _field(text, r'Prerequisites?')
        requirements = [_clause(clause.strip(), names) for clause in raw.rstrip('.').split(',') if clause.strip()]
        if key == 'exotic-weapon-proficiency':
            requirements = [dict(kind='baseAttackBonus', minimum=1),
                            dict(kind='ability', key='str', minimum=13,
                                 whenWeaponIds=['weapon:sword-bastard', 'weapon:waraxe-dwarven'])]
        if key == 'improved-spell-capacity':
            requirements = [dict(kind='maximumNormalSpellcasting', anyOf=casting_options)]
        if key == 'spell-knowledge':
            requirements = [dict(kind='arcaneCastingClass', minimum=1,
                                 classIds=sorted({option['classId'] for option in casting_options
                                                  if option['tradition'] == 'arcane'}))]
        if key in ('flyby-attack', 'wingover'):
            requirements = [dict(kind='flySpeed')]
        if key == 'multiattack':
            requirements = [dict(kind='naturalAttackCount', minimum=3)]
        monster_effects = {
            'flyby-attack': dict(standardDuringFlyMove=True, allowsDive=True, maxMoveActionsThatRound=1),
            'multiattack': dict(secondaryNaturalAttackPenalty=-2, ordinarySecondaryNaturalAttackPenalty=-5),
            'wingover': dict(extraTurnDegrees=180, usesPerRound=1, forbidsAltitudeGain=True, allowsDive=True),
        }
        if key in monster_effects:
            record['monsterEffects'] = monster_effects[key]
        if key == 'improved-natural-attack':
            requirements = [dict(kind='baseAttackBonus', minimum=4), dict(kind='naturalWeapon')]
        if key == 'improved-familiar':
            requirements = [dict(kind='familiarAcquisitionAbility')]
        if key == 'greater-spell-focus':
            requirements = [dict(kind='feat', featId='spell-focus', choiceKey='schoolId')]
        repeat_evidence = next((line for line in text.splitlines() if re.search(
            r'(?:\b(?:gain|take|taken|select)\b[^.]*?\bmultiple times\b)', line, re.I)), None)
        distinct = bool(repeat_evidence and re.search(r'\b(?:new|different)\b', repeat_evidence, re.I)
                        and key != 'familiar-spell')
        # The grant sentence and the target constraint can be on separate lines.
        if repeat_evidence and key in CHOICES and key != 'familiar-spell':
            distinct = True
        stack = bool(repeat_evidence and re.search(r'\beffects stack\b', repeat_evidence, re.I))
        if key == 'spell-mastery':
            record['spellMasteryGrant'] = {'choiceKey': 'spellIds', 'countFrom': 'intelligenceModifier', 'knownClassId': 'wizard'}
            repeat_evidence = next(line for line in text.splitlines() if 'Each time you take this feat' in line)
        if key == 'familiar-spell':
            stack = True  # additional daily uses of the same chosen spell
            record['spellGrant'] = dict(maximumKnownSpellLevel=8, maximumMaterialCostGp=1,
                                        prohibitedComponentCodes=['XP'], dailyUsesPerTake=1)
        record['benefitText'] = _field(text, r'Benefits?')
        record['prerequisites'] = {'text': raw, 'allOf': requirements}
        record['selection'] = dict(repeatable=bool(repeat_evidence), maxTakes=None if repeat_evidence else 1,
                                   stacksWithSelf=stack if not repeat_evidence or stack or distinct else None,
                                   distinctChoice=distinct, choiceKey=CHOICES.get(key), evidence=repeat_evidence,
                                   choiceNeedsReview=key in CHOICE_REVIEW)
        if key in ('simple-weapon-proficiency', 'exotic-weapon-proficiency',
                   'martial-weapon-proficiency'):
            # Simple's prose grants the whole category ("You make attack rolls with
            # simple weapons normally"); druids, monks, rogues, and wizards are the
            # characters who need the feat.
            record['weaponProficiencyGrant'] = {'category': key.split('-', 1)[0]}
        if key in MANEUVER_GRANTS:
            # The opposed maneuver feats (SPECIAL ATTACKS.txt is the engine
            # baseline): each stamp is the exact benefit the prose states and
            # combat_maneuvers consumes it attempt by attempt.
            record['maneuverGrant'] = dict(MANEUVER_GRANTS[key], maneuver=key.removeprefix('improved-'))
        if key == 'improved-unarmed-strike':
            record['unarmedStrikeGrant'] = {'armedWhileUnarmed': True, 'lethalAtOption': True,
                                            'keepsAoOAgainstUnarmedAttackers': True}
        if key == 'far-shot':
            record['farShotGrant'] = {'projectileMultiplier': 1.5, 'thrownMultiplier': 2}
        if key == 'precise-shot':
            record['preciseShotGrant'] = {'ignoresShootingIntoMeleePenalty': True}
        if key == 'improved-precise-shot':
            record['improvedPreciseShotGrant'] = {'ignoresCoverLessThanTotal': True,
                                                  'ignoresConcealmentLessThanTotal': True,
                                                  'strikesChosenGrappledOpponent': True}
        if key == 'manyshot':
            record['manyshotGrant'] = {'action': 'standard', 'maximumArrows': 4,
                                       'basePenalty': -4, 'penaltyPerArrowAfterSecond': -2,
                                       'maximumRangeFt': 30}
        if key == 'rapid-shot':
            record['rapidShotGrant'] = {'extraAttacks': 1, 'attackPenaltyPerRoll': -2,
                                        'action': 'full-round'}
        if key == 'shot-on-the-run':
            record['shotOnTheRunGrant'] = {'moveBeforeAndAfter': True}
        if key == 'deflect-arrows':
            record['deflectArrowsGrant'] = {'deflectsPerRound': 1, 'requiresFreeHand': True,
                                            'requiresAwareNotFlatFooted': True,
                                            'massiveCannotBeDeflected': True,
                                            'spellEffectsCannotBeDeflected': True}
        if key == 'snatch-arrows':
            record['snatchArrowsGrant'] = {'catchesInsteadOfDeflecting': True,
                                           'thrownMayBeReturnedImmediately': True,
                                           'requiresFreeHand': True}
        if key == 'quick-draw':
            record['quickDrawGrant'] = {'drawAction': 'free', 'hiddenDrawAction': 'move',
                                        'fullRateThrowing': True}
        if key == 'mounted-combat':
            record['rideNegationGrant'] = {'perRound': 1, 'action': 'reaction',
                                           'negatesWhenRideExceedsAttack': True}
        if key == 'mounted-archery':
            record['mountedArcheryGrant'] = {'rangedPenaltyHalved': True}
        if key == 'ride-by-attack':
            record['rideByGrant'] = {'continuesTheChargeLine': True,
                                     'maximumTotalMultiplier': 2,
                                     'noAoOFromAttackedOpponent': True}
        if key == 'spirited-charge':
            record['spiritedChargeGrant'] = {'meleeDamageMultiplier': 2,
                                             'lanceDamageMultiplier': 3}
        if key == 'trample':
            record['trampleGrant'] = {'targetMayNotAvoid': True,
                                      'mountHoofAttackOnKnockdown': True,
                                      'proneAttackBonus': 4}
        if key == 'power-attack':
            record['powerAttackGrant'] = {'maximumTradeFromBab': True,
                                          'twoHandedDamageMultiplier': 2,
                                          'lightWeaponDamageBonus': 0,
                                          'unarmedAndNaturalGetBonus': True,
                                          'lastsUntilNextTurn': True}
        if key == 'combat-expertise':
            record['combatExpertiseGrant'] = {'maximumTrade': 5, 'maximumTradeFromBab': True,
                                              'acBonusType': 'dodge',
                                              'lastsUntilNextAction': True}
        if key in ('cleave', 'great-cleave'):
            record['cleaveGrant'] = {'extraMeleeAttackOnDrop': True,
                                     'sameWeaponSameBonus': True,
                                     'noFiveFootStepBefore': True,
                                     'usesPerRound': 1 if key == 'cleave' else None}
        if key == 'whirlwind-attack':
            record['whirlwindGrant'] = {'action': 'full-round',
                                        'oneAttackPerOpponentInReach': True,
                                        'atFullBaseAttackBonus': True,
                                        'forfeitsBonusAttacks': True}
        if key == 'spring-attack':
            record['springAttackGrant'] = {'moveAttackMove': True, 'totalWithinSpeed': True,
                                           'minimumFiveFeetEachSide': True,
                                           'noAoOFromAttackedDefender': True,
                                           'heavyArmorBlocks': True}
        if key == 'mobility':
            record['mobilityGrant'] = {'dodgeAcVsMovementAoOs': 4,
                                       'stacksWithOtherDodgeBonuses': True,
                                       'lostWhenDexterityDenied': True}
        if key == 'weapon-finesse':
            record['weaponFinesseGrant'] = {'abilityId': 'dex',
                                            'namedWeaponIds': ['weapon:rapier', 'weapon:whip',
                                                               'weapon:chain-spiked'],
                                            'madeForWielderSize': True,
                                            'naturalWeaponsConsideredLight': True,
                                            'shieldAcpStillApplies': True}
        if key == 'rapid-reload':
            record['reloadByWeaponId'] = {'weapon:crossbow-' + kind: dict(action=action, provokes=True)
                                          for kind, action in (('hand', 'free'), ('light', 'free'), ('heavy', 'move'))}
        if key == 'improved-critical':
            record['criticalThreatRange'] = {'multiplier': 2, 'stacksWithOtherRangeExpansion': False}
        if key == 'weapon-focus':
            record['selection']['specialWeaponChoices'] = special_choices()
    return feats


def _owned_lookup(owned):
    """Lookup for owned picks: owns(featId, choice_key=None, choice_value=None) -> True/False/None."""
    if owned is None:
        return None

    def owns(key, choice_key=None, choice_value=None):
        return any(entry['featId'] == key and (choice_key is None or
                   entry.get('choices', {}).get(choice_key) == choice_value) for entry in owned)

    return owns


def evaluate_requirements(feats, feat_id, snapshot, *, choices=None, monk_bonus_slot=None, policy=None):
    """Evaluate one feat's typed prerequisite clauses against a snapshot.

    Returns (failed, review) label lists: an absent fact is review, a
    contradictory fact fails, and unsupported clauses never silently pass.
    """
    choices = choices or {}
    # abilityScores is the legacy baseline-only contract; callers with both
    # baseline and effective scores must supply baselineAbilityScores.
    policy = policy or {'explicitBaselineField': 'baselineAbilityScores', 'legacyBaselineField': 'abilityScores'}
    baseline_scores = snapshot.get(policy['explicitBaselineField'], snapshot.get(policy['legacyBaselineField'], {})) or {}
    failed, review = [], []

    def check(value, label):
        if value is None:
            review.append(label)
        elif not value:
            failed.append(label)

    owns = _owned_lookup(snapshot.get('feats'))
    choice_value = (choices or {}).get(feats[feat_id]['selection']['choiceKey']) \
        if feats[feat_id]['selection']['choiceKey'] else None
    requirements = list(feats[feat_id]['prerequisites']['allOf'])
    if monk_bonus_slot is not None:
        allowed = {1: {'improved-grapple', 'stunning-fist'}, 2: {'combat-reflexes', 'deflect-arrows'},
                   6: {'improved-disarm', 'improved-trip'}}
        level = snapshot.get('classLevels', {}).get('monk')
        if feat_id not in allowed.get(monk_bonus_slot, ()):
            check(False, 'Feat is not offered in this Monk bonus slot')
        elif level is None:
            check(None, 'Verify Monk level for the bonus slot')
        elif level != monk_bonus_slot:
            check(False, 'Monk bonus slot does not match the selection-time class level')
        else:
            requirements = []
    for req in requirements:
        kind, key = req['kind'], req.get('key')
        if kind == 'flySpeed':
            speed = snapshot.get('flySpeedFt', (snapshot.get('flight') or {}).get('speedFt'))
            check(None if speed is None else speed > 0, 'Requires a fly speed')
            continue
        if kind == 'naturalAttackCount':
            count = snapshot.get('naturalAttackCount')
            check(None if count is None else count >= req['minimum'], 'Requires three or more natural attacks')
            continue
        if kind == 'naturalWeapon':
            ids = snapshot.get('naturalAttackIds')
            check(None if ids is None else choice_value in ids, 'Possess the chosen natural weapon type')
            continue
        if kind == 'arcaneCastingClass':
            track = choices.get('castingClassId')
            levels = snapshot.get('classLevels', snapshot.get('spellcastingLevels'))
            check(None if track is None or levels is None else
                  track in req['classIds'] and levels.get(track, 0) >= req['minimum'],
                  'At least one level in the chosen arcane casting class')
            continue
        if kind == 'maximumNormalSpellcasting':
            levels = snapshot.get('spellcastingLevels')
            scores = baseline_scores
            selected_class = choices.get('castingClassId')
            outcomes = []
            for option in req['anyOf']:
                class_id = option['classId']
                if selected_class is not None and class_id != selected_class:
                    continue
                level = levels.get(class_id, 0) if levels is not None else None
                score = scores.get(option['ability'])
                if ((level is not None and level < option['minimumSpellcastingLevel']) or
                        (score is not None and score < option['minimumAbilityScore'])):
                    outcomes.append(False)
                elif level is None or score is None:
                    outcomes.append(None)
                else:
                    outcomes.append(True)
            check(True if True in outcomes else None if None in outcomes else False,
                  'Ability to cast the maximum normal spell level for a qualifying class')
            continue
        if kind == 'familiarAcquisitionAbility':
            value = snapshot.get('hasFamiliarAcquisitionAbility')
            check(value if type(value) is bool else None, 'Ability to acquire a familiar')
            continue
        if kind == 'hasFamiliar':
            value = snapshot.get('hasFamiliar')
            check(value if type(value) is bool else None, 'Has a familiar')
            continue
        if kind == 'manual':
            check(None, req['text'])
            continue
        if req.get('whenWeaponIds') and choices.get('weaponId') not in req['whenWeaponIds']:
            continue
        if kind == 'feat':
            matching = req.get('choiceKey')
            value = req.get('choiceValue', choices.get(matching))
            check(owns(req['featId'], matching, value) if not matching or value else None, req['featId'])
            continue
        if kind in ('weaponProficiency', 'feature'):
            values = snapshot.get('weaponProficiencies' if kind == 'weaponProficiency' else 'features')
            expected = choices.get('weaponId') if kind == 'weaponProficiency' else key
            check(None if values is None or expected is None else expected in values, kind + ': ' + str(expected))
            continue
        if kind == 'ability':
            value = baseline_scores.get(key)
        elif kind == 'skillRanks':
            ranks = snapshot.get('skillRanks')
            value = (None if ranks is None else max([ranks.get(key, 0),
                     *(amount for name, amount in ranks.items() if name.startswith(key + ':'))]))
        elif kind == 'level':
            value = (snapshot.get(key + 'Level') if key in ('caster', 'character') else
                     snapshot.get('classLevels', {}).get(key))
        elif kind == 'metamagicFeatCount' and owns is not None:
            value = len({entry['featId'] for entry in snapshot['feats'] if entry['featId'] in feats
                         and feats[entry['featId']]['category'].casefold() == 'metamagic'})
        else:
            value = snapshot.get(kind)
        check(None if value is None else value >= req['minimum'], f'{key or kind} ≥ {req["minimum"]}')
    return failed, review


def audit_owned_feats(feats, owned, snapshot, *, policy=None):
    """Revalidate each owned feat pick's prerequisites against the current snapshot.

    Canon: a character who loses a prerequisite cannot use the feat until it is
    regained, so loss must surface as a review flag, not a silent grant. Each
    pick is judged with its own stored choices (Weapon Specialization stays tied
    to the weapon its Weapon Focus chose). This flags usability for the caller;
    it never suppresses grants automatically.
    """
    records = []
    for pick in owned or ():
        failed, review = evaluate_requirements(feats, pick['featId'], snapshot,
                                               choices=pick.get('choices'),
                                               monk_bonus_slot=pick.get('monkBonusSlot'), policy=policy)
        records.append(dict(featId=pick['featId'], choices=dict(pick.get('choices') or {}),
                            status='ineligible' if failed else 'needs-review' if review else 'eligible',
                            failed=failed, needsReview=review))
    return records


def check_feat_selection(feats, feat_id, snapshot, *, choices=None, monk_bonus_slot=None, policy=None):
    """Check a single choice against facts available immediately before it is taken.

    Pass an explicit empty collection when a fact is known absent. Absent snapshot
    fields are unknown; unsupported clauses cannot silently pass.
    """
    feat = feats[feat_id]
    selection = feat['selection']
    choices = choices or {}
    owned = snapshot.get('feats')
    failed, review = [], []

    def check(value, label):
        if value is None:
            review.append(label)
        elif not value:
            failed.append(label)

    owns = _owned_lookup(owned)

    choice_key = selection['choiceKey']
    choice_value = choices.get(choice_key) if choice_key else None
    if choice_key:
        check(isinstance(choice_value, str) and bool(choice_value.strip()), 'Choose ' + choice_key)
        options = snapshot.get('validChoiceIdsByKey', {}).get(choice_key)
        if choice_value and options is not None:
            check(choice_value in options, 'Choice is not in the eligible catalog')
        elif choice_value and not selection['choiceNeedsReview']:
            check(None, 'Verify the selected ' + choice_key)
    if not selection['repeatable'] or selection['distinctChoice']:
        existing = owns(feat_id, choice_key if selection['distinctChoice'] else None, choice_value) if owns else None
        check(None if existing is None else not existing, 'Feat already possessed for this selection')
    grant = feat.get('weaponProficiencyGrant')
    if grant:
        # Redundancy gate: a proficiency feat is ineligible when the character
        # already holds what it grants (race/class grants and owned proficiency
        # feats). Unknown proficiency facts stay review, never silently pass.
        proficiencies = snapshot.get('weaponProficiencies')
        per_weapon, category_granted = set(), False
        for pick in owned or ():
            pick_grant = feats.get(pick['featId'], {}).get('weaponProficiencyGrant')
            if not pick_grant:
                continue
            if feats[pick['featId']].get('selection', {}).get('choiceKey') is None:
                category_granted = True
            elif pick.get('choices', {}).get('weaponId'):
                per_weapon.add(pick['choices']['weaponId'])
        if selection['choiceKey'] is None:
            # The prose grants the whole category: redundant only when every
            # weapon of that category is already held, not when one matches.
            needed = (snapshot.get('weaponCatalogByCategory') or {}).get(grant['category'])
            held = None if proficiencies is None else set(proficiencies) | per_weapon
            known = category_granted or (bool(needed) and held is not None)
            check(None if not known else not (category_granted or needed <= held),
                  'You are already proficient with all ' + grant['category'] + ' weapons')
        else:
            known = proficiencies is not None or bool(per_weapon)
            held = set(proficiencies or ()) | per_weapon
            redundant = None if not known or not choice_value else choice_value not in held
            check(redundant, 'You are already proficient with ' +
                  (str(choice_value).split(':')[-1] if choice_value else 'the chosen weapon'))
    if selection['choiceNeedsReview']:
        verified = (snapshot.get('naturalAttackIds') if feat_id == 'improved-natural-attack' else
                    snapshot.get('eligibleChoiceIdsByFeat', {}).get(feat_id))
        check(None if not choice_key or verified is None or not choice_value else choice_value in verified,
              'Verify feat-specific selection restrictions against the benefit text')
    if feat_id == 'spell-mastery':
        selected = choices.get('spellIds')
        known = snapshot.get('knownWizardSpellIds')
        score = snapshot.get('abilityScores', {}).get('int')
        valid = isinstance(selected, (list, tuple)) and all(isinstance(key, str) for key in selected)
        check(valid and len(set(selected)) == len(selected) and bool(selected), 'Choose distinct spells for Spell Mastery')
        if valid:
            check(None if score is None else len(selected) == max(0, ability_modifier(score)),
                  'Choose spells equal to Intelligence modifier')
            check(None if known is None else set(selected) <= set(known), 'Spell Mastery requires known Wizard spells')
    clause_failed, clause_review = evaluate_requirements(feats, feat_id, snapshot, choices=choices,
                                                         monk_bonus_slot=monk_bonus_slot, policy=policy)
    failed.extend(clause_failed)
    review.extend(clause_review)
    return {'status': 'ineligible' if failed else 'needs-review' if review else 'eligible',
            'failed': failed, 'needsReview': review}


def check_familiar_spell_selection(core, snapshot, spell_id, *, known_spell_levels,
                                   verified_material_cost_gp=None):
    """Feed the generated known-spell options into the ordinary feat checker."""
    if __package__:
        from .familiar_spell import familiar_spell_choices
    else:
        from familiar_spell import familiar_spell_choices
    options = familiar_spell_choices(core, known_spell_levels,
                                    verified_material_cost_gp=verified_material_cost_gp)
    eligible = [option['spellId'] for option in options['eligible']]
    pending = {option['spellId'] for option in options['needsReview']}
    verified = dict(snapshot.get('eligibleChoiceIdsByFeat', {}))
    if spell_id in pending:
        verified.pop('familiar-spell', None)
    else:
        verified['familiar-spell'] = eligible
    return check_feat_selection(core['feats']['byId'], 'familiar-spell',
                                dict(snapshot, eligibleChoiceIdsByFeat=verified), choices={'spellId': spell_id},
                                policy=core['feats']['prerequisitePolicy'])


def check_weapon_focus_selection(core, snapshot, weapon_id, *, feat_id='weapon-focus'):
    """Validate a generated Weapon Focus choice and the usual feat prerequisites."""
    proficiencies = set(snapshot.get('weaponProficiencies') or ()) | weapon_proficiency_grants(core, snapshot.get('feats') or ())
    options = weapon_focus_choices(core, proficiencies, snapshot.get('classLevels') or {})
    ids = [option['weaponId'] for option in options]
    if feat_id == 'overwhelming-critical':
        items = core['inventory']['itemsById']
        ids = [key for key, item in items.items() if item['kind'] == 'weapon' and 'Melee Weapon' in item['category']]
    verified = dict(snapshot.get('eligibleChoiceIdsByFeat', {}), **{feat_id: ids})
    return check_feat_selection(core['feats']['byId'], feat_id,
                                dict(snapshot, weaponProficiencies=ids, eligibleChoiceIdsByFeat=verified,
                                     validChoiceIdsByKey=dict(snapshot.get('validChoiceIdsByKey', {}), weaponId=ids)),
                                choices={'weaponId': weapon_id}, policy=core['feats']['prerequisitePolicy'])


def check_spell_focus_selection(core, snapshot, feat_id, school_id):
    """Validate a school choice against the generated school catalog."""
    ids = [key for key, school in core['magic']['schoolsById'].items() if school['focusEligible']]
    return check_feat_selection(core['feats']['byId'], feat_id,
                                dict(snapshot, validChoiceIdsByKey=dict(snapshot.get('validChoiceIdsByKey', {}), schoolId=ids)),
                                choices={'schoolId': school_id}, policy=core['feats']['prerequisitePolicy'])
