"""Animal companion choice, compatible class levels, and acquisition lifecycle."""
from copy import deepcopy
from math import isfinite

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

try:
    from .alignment import class_alignment_status
except ImportError:  # direct (non-package) imports in sandboxed test runs
    from alignment import class_alignment_status


def qualifying_companion_classes(core, history):
    rules = core['companions']['animalCompanionAcquisition']
    levels = history.get('classLevels', {})
    return [class_id for class_id, policy in rules['classesById'].items()
            if levels.get(class_id, 0) >= policy['minClassLevel']]


def companion_class_levels(core, history):
    if not qualifying_companion_classes(core, history):
        return {}
    rules = core['companions']['animalCompanionAcquisition']
    levels = history.get('classLevels', {})
    return {class_id: levels[class_id] // policy['levelDivisor']
            for class_id, policy in rules['classesById'].items()
            if levels.get(class_id, 0) // policy['levelDivisor'] > 0}


def animal_companion_feature(core, history, *, fallen_class_ids=(), alignment_id=None):
    """Derive access and progression from class levels, never from creature history.

    Classes locked behind atonement (a fallen druid) or whose alignment bar
    suspends them contribute neither access nor effective druid level; both
    resume automatically when the lock clears or the alignment fits again.
    """
    excluded = set(fallen_class_ids or ())
    if alignment_id is not None:
        for key, rule in core['mechanics']['alignmentConsequencesByClassId'].items():
            if (rule['requiresAtonement'] and key in (history.get('classLevels') or {})
                    and class_alignment_status(core, key, alignment_id) == 'ineligible'):
                excluded.add(key)
    qualifying = [class_id for class_id in qualifying_companion_classes(core, history)
                  if class_id not in excluded]
    contributions = {class_id: level for class_id, level in companion_class_levels(core, history).items()
                     if class_id not in excluded}
    return dict(enabled=bool(qualifying), qualifyingClassIds=qualifying,
                effectiveDruidLevel=sum(contributions.values()), classContributions=contributions)


def companion_level(core, definition, effective_druid_level):
    rules = core['companions']['animalCompanionAcquisition']
    minimum = rules['minimumCompanionLevel']
    adjusted = effective_druid_level + definition.get('effectiveLevelAdjustment', 0)
    eligible = effective_druid_level >= definition.get('minimumEffectiveDruidLevel', minimum) and adjusted >= minimum
    return adjusted, eligible


def animal_companion_choices(core, history, *, aquatic_campaign=False):
    """List base and alternative choices; level before the adjustment gates selection."""
    catalog = core['companions']
    rules = catalog['animalCompanionAcquisition']
    feature = animal_companion_feature(core, history)
    master = feature['effectiveDruidLevel']
    choices = {}
    from .creature_roles import resolve_creature_option

    for key in (*catalog['creaturesById'], *catalog['sharedCreatureOptionsById']):
        base, _ = resolve_creature_option(core, key)
        if base['role'] != 'animal-companion' or 'animal-companion' not in base['roleFlags']:
            continue
        minimum = base.get('minimumEffectiveDruidLevel', rules['minimumCompanionLevel'])
        effective, eligible = companion_level(core, base, master)
        aquatic = key in rules['aquaticCampaignOnlyCreatureIds']
        reasons = []
        if not feature['enabled']:
            reasons.append('no-qualifying-class')
        elif not eligible:
            reasons.append('effective-druid-level-too-low')
        if aquatic and not aquatic_campaign:
            reasons.append('aquatic-campaign-required')
        choices[key] = dict(name=base['name'], creatureId=base['id'], status='blocked' if reasons else 'available',
                            reasonIds=reasons, minimumEffectiveDruidLevel=minimum,
                            effectiveCompanionLevel=effective, aquaticCampaignOnly=aquatic,
                            mountCandidate='mount' in base['roleFlags'], mountProfile=base['mountProfile'], source=base['source'])
    return dict(feature, choicesById=choices)


def is_animal_companion_link(core, link):
    from .creature_roles import resolve_creature_option

    base, improved = resolve_creature_option(core, link.get('acquisitionOptionId', link['definitionId']))
    return (not improved and base.get('role') == 'animal-companion' and link.get('acquisition') != 'ordinary'
            and link.get('acquiredByClassId') != 'paladin'
            and not (link.get('purchaseItemId') and not link.get('acquiredByClassId')))


def acquire_animal_companion(core, history, state, *, definition_id, instance_id,
                             acquired_by_class_id=None, aquatic_campaign=False,
                             uninterrupted_prayer_hours=0):
    """Select the initial companion or complete a confirmed replacement ceremony."""
    if state.get('activeLink') is not None:
        raise ValueError('Release the current animal companion before selecting another')
    if not isinstance(instance_id, str) or not instance_id.strip():
        raise ValueError('Supply an individual companion instance ID')
    retired = state.get('retiredCompanions', ())
    if any(event['link']['instanceId'] == instance_id for event in retired):
        raise ValueError('Use a new companion instance ID for a replacement')
    options = animal_companion_choices(core, history, aquatic_campaign=aquatic_campaign)
    choice = options['choicesById'].get(definition_id)
    if choice is None or choice['status'] != 'available':
        raise ValueError('Ineligible animal companion: ' + ', '.join(choice['reasonIds'] if choice else ['not-a-companion-option']))
    eligible = options['qualifyingClassIds']
    class_id = acquired_by_class_id or next(iter(eligible))
    if class_id not in eligible:
        raise ValueError('Acquisition requires an eligible animal companion class')
    hours = core['companions']['animalCompanionAcquisition']['replacementPrayerHours']
    if retired and (type(uninterrupted_prayer_hours) not in (int, float) or not isfinite(uninterrupted_prayer_hours) or uninterrupted_prayer_hours < hours):
        raise ValueError(f'Replacement requires {hours} uninterrupted hours of prayer')
    link = dict(instanceId=instance_id, definitionId=choice['creatureId'],
                acquiredByClassId=class_id, aquaticCampaign=aquatic_campaign)
    if definition_id != choice['creatureId']:
        link['acquisitionOptionId'] = definition_id
    return dict(deepcopy(state), activeLink=link)


def release_animal_companion(state, *, reason='dismissed'):
    """End the link voluntarily or record death; neither carries a familiar XP penalty."""
    if reason not in ('dismissed', 'died'):
        raise ValueError('Unknown animal companion departure reason')
    if state.get('activeLink') is None:
        raise ValueError('No animal companion to release')
    result = deepcopy(state)
    previous = list(result.get('retiredCompanions', ()))
    previous.append(dict(reason=reason, link=result.pop('activeLink')))
    return dict(result, activeLink=None, retiredCompanions=previous)


def bonus_trick_choices(core, sheet, state, *, has_scent=None):
    """Preview permanent bonus picks; they use neither training time nor normal slots."""
    from .animal_training import _listed_scent, known_tricks

    rules = core['skills']['animalTraining']['tricksById']
    saved = state.get('companionBonusTrickIds', ())
    remaining = max(0, sheet.get('bonusTricks', 0) - sum(rules[key]['slots'] for key in saved))
    known = known_tricks(state)
    scent = _listed_scent(sheet) if has_scent is None else has_scent
    choices = {}
    for key, rule in rules.items():
        if key in known or key in saved:
            status, reason = 'known', None
        elif rule['slots'] > remaining:
            status, reason = 'blocked', 'bonus-trick-capacity'
        elif rule.get('requiresScent') and scent is not True:
            status, reason = ('blocked' if scent is False else 'needs-review'), 'requires-scent'
        else:
            status, reason = 'available', None
        choices[key] = dict(status=status, reasonId=reason, bonusSlots=rule['slots'], source=rule['source'])
    return dict(remainingBonusSlots=remaining, choicesById=choices)


def assign_bonus_trick(core, sheet, state, trick_id, *, has_scent=None):
    """Append one permanent selection; do not rewrite earlier picks."""
    choice = bonus_trick_choices(core, sheet, state, has_scent=has_scent)['choicesById'][trick_id]
    if sheet.get('role') != 'animal-companion' or choice['status'] != 'available':
        raise ValueError(f"Bonus trick is unavailable: {choice['reasonId'] or choice['status']}")
    return dict(deepcopy(state), companionBonusTrickIds=[*state.get('companionBonusTrickIds', ()), trick_id])


def project_bonus_tricks(core, sheet, state):
    rules = core['skills']['animalTraining']['tricksById']
    saved = list(state.get('companionBonusTrickIds', ()))
    if len(saved) != len(set(saved)) or any(key not in rules for key in saved):
        raise ValueError('Invalid recorded companion bonus trick selections')
    remaining = sheet.get('bonusTricks', 0)
    active = []
    for key in saved:
        remaining -= rules[key]['slots']
        if remaining < 0:
            break
        active.append(key)
    other_bonus = [key for key in state.get('bonusTrickIds', ()) if key not in saved]
    return dict(state, bonusTrickIds=list(dict.fromkeys([*other_bonus, *active])))


def companion_handling(sheet, trick_id, *, injured=False, training_rules):
    from .animal_training import known_tricks

    link = sheet['companionFeatures']['link']
    known = trick_id in known_tricks(sheet['training'])
    return dict(action=link['handleAction'] if known else link['pushAction'],
                dc=training_rules['handleDc' if known else 'pushDc'] + (training_rules['injuredDcIncrease'] if injured else 0),
                circumstanceBonus=link['circumstanceBonus'], requiresRanks=False)


def companion_reflex_damage(sheet, damage, *, reflex_for_half, save_succeeded):
    """Modify one confirmed Reflex-for-half damage event before applying defenses."""
    if type(damage) is not int or damage < 0:
        raise ValueError('Damage must be a nonnegative integer')
    if not reflex_for_half:
        return damage
    evasion = sheet.get('companionFeatures', {}).get('reflexForHalf', {})
    if save_succeeded:
        return 0 if evasion.get('successNoDamage') else damage // 2
    return damage // 2 if evasion.get('failureHalfDamage') else damage


def companion_share_spell(sheet, *, mode, distance_ft, target_is_self, is_spell=True,
                          touch_confirmed=False, sustained=True, share_already_ended=False):
    """Check the companion-specific exception; caller applies and tracks the spell."""
    rule = sheet.get('companionFeatures', {}).get('shareSpells')
    if mode not in ('share', 'touch-instead', 'maintain'):
        raise ValueError('Unknown Share Spells mode')
    if not rule or not is_spell or not target_is_self:
        return False
    if mode == 'touch-instead':
        return touch_confirmed
    if mode == 'maintain':
        return sustained and not share_already_ended and 0 <= distance_ft <= rule['shareRangeFt']
    return 0 <= distance_ft <= rule['shareRangeFt']


def bonus_hd_advancement(core, rule, base_hd, bonus_hd, intelligence, records, *, definition, base_fields,
                         source_attack_feats=(), source_feats_ambiguous=False):
    """Project exact recorded picks by bonus-HD index; keep future picks dormant."""
    if base_hd < 1 or int(base_hd) != base_hd:
        return None
    base_hd = int(base_hd)
    progression = core['mechanics']['creatureImprovement']
    mindless = intelligence is None
    skill_type = progression['byTypeId'][rule['skillProgressionTypeId']]
    budget = 0 if mindless else max(progression['minimumSkillPointsPerHd'],
                                     skill_type['baseSkillPointsPerHd'] + ability_modifier(intelligence))
    feat_interval = progression['featIntervalHd']
    active = []
    unresolved = []
    ranks = {}
    feats = []
    seen = set()
    feat_catalog = core['feats']['byId']
    from .feat_selection import check_feat_selection

    roster = definition.get('naturalWeapons', ())
    natural_ids = sorted({attack['naturalAttackId'] for attack in roster})
    routine = base_fields.get('Full Attack', '')
    parsed_count = (sum(attack['count'] for attack in roster) if roster and ' or ' not in routine.lower()
                    and all(type(attack['count']) is int for attack in roster) else None)
    numerator, denominator = progression['babRatioByClassId'][rule['babAsClassId']]
    if any(type(record.get('bonusHdIndex')) is not int for record in records):
        raise ValueError('Bonus-HD records need unique positive indices')
    seen_attack_feats = set(source_attack_feats)
    for record in sorted(records, key=lambda row: row['bonusHdIndex']):
        index = record['bonusHdIndex']
        if type(index) is not int or index < 1 or index in seen:
            raise ValueError('Bonus-HD records need unique positive indices')
        seen.add(index)
        allocations = record.get('skills', ())
        feat = record.get('featChoice')
        from .skill_rules import skill_definition
        for pick in allocations:
            skill_definition(core, pick['skillId'])
        if any(type(pick['points']) is not int or pick['points'] < 1 or type(pick['ranks']) not in (int, float)
               or pick['ranks'] not in (pick['points'], pick['points'] / 2) for pick in allocations):
            raise ValueError('Record confirmed skill points and ranks at class or cross-class cost')
        if sum(pick['points'] for pick in allocations) > budget:
            raise ValueError('Bonus-HD skill allocation exceeds that Hit Die\'s budget')
        if feat and (mindless or (base_hd + index) % feat_interval or feat['featId'] not in feat_catalog):
            raise ValueError('No valid feat slot at that bonus Hit Die')
        suppress_feat = False
        if feat and feat['featId'] == 'improved-natural-attack':
            target = feat.get('choices', {}).get('naturalAttackId')
            if target in seen_attack_feats or source_feats_ambiguous:
                suppress_feat = True
                if index <= bonus_hd:
                    reason = ('Already reflected in source or an earlier feat selection' if target in seen_attack_feats
                              else 'Confirm which attacks the source Improved Natural Attack feats affect')
                    unresolved.append(dict(bonusHdIndex=index, featId=feat['featId'], reasons=[reason]))
            if target:
                seen_attack_feats.add(target)
        if feat and feat['featId'] in {'flyby-attack', 'wingover', 'multiattack', 'improved-natural-attack'}:
            facts = dict(baseAttackBonus=(base_hd + index) * numerator // denominator,
                         flight=definition.get('flight'), naturalAttackCount=parsed_count,
                         naturalAttackIds=natural_ids if roster else None)
            if feat['featId'] == 'improved-natural-attack':
                # Source and earlier choices were checked above; avoid the generic
                # unknown-ownership warning for the same question.
                facts['feats'] = []
            result = check_feat_selection(feat_catalog, feat['featId'], facts, choices=feat.get('choices'),
                                          policy=core['feats']['prerequisitePolicy'])
            if result['status'] == 'ineligible':
                raise ValueError(f"Creature feat prerequisites not met: {feat['featId']}")
            if result['status'] == 'needs-review' and index <= bonus_hd:
                unresolved.append(dict(bonusHdIndex=index, featId=feat['featId'], reasons=result['needsReview']))
        if index <= bonus_hd:
            active.append(index)
            for pick in allocations:
                ranks[pick['skillId']] = ranks.get(pick['skillId'], 0) + pick['ranks']
            if feat and not suppress_feat:
                feats.append(feat)
    return dict(skillPointsPerBonusHd=budget, activeRecordedBonusHdIndices=sorted(active),
                featSlotBonusHdIndices=[i for i in range(1, bonus_hd + 1) if not mindless and (base_hd + i) % feat_interval == 0],
                addedSkillRanks=ranks, activeFeatChoices=feats, featPrerequisitesNeedingReview=unresolved)


def companion_devotion_bonus(sheet, *, save_id, effect_school_id):
    """Return the typed conditional grant for ordinary morale stacking."""
    rule = sheet.get('companionFeatures', {}).get('devotion')
    return rule if rule and (save_id, effect_school_id) == (rule['save'], rule['effectSchoolId']) else None
