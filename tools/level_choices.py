"""Validate and record concrete level-up choices with the XP transaction."""
from copy import deepcopy
from fractions import Fraction

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

from .drain_history import (discard_permanent_losses, effective_xp, forget_level_inscriptions,
                            materialize_active_levels, projected_history, reconcile_character_spell_ledgers,
                            restore_suppressed_suffix)
from .domain_selection import check_domain_selection
from .epic_spell_feats import CAPACITY, KNOWLEDGE, apply_epic_spell_pick
from .natural_weapons import FEAT as NATURAL_ATTACK_FEAT, form_roster, selection_ids
from .prestige_admission import check_prestige_admission
from .languages import (check_bonus_language_selection, character_languages, literacy_status,
                        purchasable_language_name)
from .skill_rules import class_skill, skill_definition, domain_bonus_feats
from .feat_selection import check_feat_selection
from .spell_advancement import active_known, casting_targets, record_casting_choices
from .spellcasting import spellcasting_levels
from .level_history import advance_level_history, replay_level_history


def record_level_choices(core, character, race_id, *, class_id=None, xp_award=0, choices=None,
                         current_alignment=None, feat_snapshot=None):
    """Record first class level or award XP and commit the resulting level choices.

    Scores include racial adjustments. The caller confirms class-specific feat
    slots, prerequisites requiring table facts, and spell/class choices.
    """
    result = deepcopy(character)
    choices = deepcopy(choices)
    alignment_facts = current_alignment
    if alignment_facts is None and result.get('alignment') is not None:
        # The live alignment applies from now on: future levels validate
        # against it automatically, even between recorded changes.
        alignment_facts = dict(result.get('alignmentFacts') or {}, alignmentId=result['alignment'],
                               fallenClassIds=tuple(result.get('fallenClassIds', ())))
    result = discard_permanent_losses(core, result)
    outstanding = sorted([*result.get('drainedLevels', ()), *result.get('permanentLosses', ())],
                         key=lambda loss: loss['characterLevel'])
    if outstanding:
        result = materialize_active_levels(core, result)
        if class_id is not None:
            forget_level_inscriptions(result, outstanding.pop(0))
    if 'drainXpOverride' in result:
        result['xp'] = effective_xp(result)
        del result['drainXpOverride']
    history_args = dict(racial_hit_dice=result.get('racialHitDice', 0),
                        level_adjustment=result.get('levelAdjustment', 0),
                        alignment_by_level={int(k): v for k, v in result.get('alignmentByLevel', {}).items()})
    prior = projected_history(core, result)
    if not result['classChoices']:
        if class_id is None or xp_award != 0:
            raise ValueError('Record the starting class before giving XP awards')
        if alignment_facts is not None:
            history_args['alignment_by_level'][prior['characterLevel'] + 1] = alignment_facts
        history = replay_level_history(core, [class_id], xp=result['xp'], **history_args)
    else:
        history = advance_level_history(core, result['classChoices'], result['xp'], xp_award,
                                        class_id=class_id, current_alignment=alignment_facts, **history_args)
        result['xp'] = history['xp']
    if class_id is None:
        if choices is not None:
            raise ValueError('Choices are only recorded when a level is gained')
        return restore_suppressed_suffix(result, outstanding)
    required = {'hitDieRoll', 'abilityIncreases', 'skillRanks', 'featChoices'}
    if choices is None or not required <= choices.keys():
        raise ValueError('Record the Hit Die, ability, skill, and feat choices for this level')
    entry = history['entries'][-1]
    level = entry['characterLevel']
    cls = next(c for c in core['progression']['classes'] if c['id'] == class_id)
    race = next(r['effective'] for r in core['progression']['races'] if r['id'] == race_id)
    cleric_key = cls['extends'] or class_id
    if cls['type'] == 'prestige':
        # Admission is judged on the character as it stood before this level:
        # ranks, feats, and slots granted now do not backdate entry.
        prestige_known = {track: set(ids) for track, ids in
                          active_known(result, prior, result.get('featChoices', ())).items()}
        prestige_known.setdefault('wizard', set()).update(
            result.get('wizardLearning', {}).get('knownSpellIds', ()))
        for book in (result.get('spellbooksById') or {}).values():
            if book.get('lost') or book.get('destroyed'):
                continue
            prestige_known['wizard'].update(key for key in book.get('spellsById', {})
                                            if key not in book.get('damagedSpellIds', ()))
        prestige_facts = dict(
            raceId=race_id,
            alignmentId=(alignment_facts or {}).get('alignmentId', result.get('alignment')),
            baseAttackBonus=prior['classBaseCombat']['bab'],
            skillRanks=dict(result.get('skillRanks', {})),
            abilityScores=dict(result['abilityScores']),
            feats=list(result.get('featChoices', ())),
            spellcastingLevels=spellcasting_levels(core, prior, casting_targets(result, prior)),
            knownSpellIdsByClassId={track: sorted(ids) for track, ids in prestige_known.items()},
        )
        if result.get('languages'):
            prestige_facts['languages'] = list(result['languages'])
        elif 'bonusLanguages' in result:
            prestige_facts['languages'] = character_languages(core, result, race_id)
        # Legacy characters without recorded bonus-language choices keep the
        # partial-fact path: the evaluator can only review, never fail.
        if class_id == 'arcane-trickster':
            from .class_abilities import feature_snapshot
            prestige_facts['sneakAttackDice'] = feature_snapshot(core, prior)['sneakAttackDice']
        admission = check_prestige_admission(core, class_id, prestige_facts)
        if admission['status'] == 'ineligible':
            raise ValueError(f'Prestige class admission not met: {admission}')
        if admission['status'] == 'needs-review' \
                and not (choices.get('prestigeAdmission') or {}).get('dmConfirmation'):
            raise ValueError(f'Prestige class admission needs DM confirmation: {class_id}: {admission}')
    if choices.get('bonusLanguages') is not None and result['classChoices']:
        raise ValueError('Bonus languages are chosen with the first character level')
    literacy_requested = choices.get('literacyPurchased', False)
    if not isinstance(literacy_requested, bool):
        raise ValueError('literacyPurchased must be a boolean')
    if literacy_requested:
        if history['classLevels'].get('barbarian', 0) < 1:
            raise ValueError('Only a barbarian may spend skill points to become literate')
        if literacy_status(core, history['classLevels'], result.get('literacyPurchased', False)) == 'literate':
            raise ValueError('The character is already literate')
        result['literacyPurchased'] = True
    first_character_level = not result['classChoices']
    if first_character_level:
        result['bonusLanguages'] = check_bonus_language_selection(
            core, race_id, result['abilityScores']['int'], choices.get('bonusLanguages', ()))
    domains_choice = choices.get('domains')
    if cleric_key == 'cleric' and history['classLevels'].get('cleric') == 1:
        if domains_choice is None:
            raise ValueError('Record exactly two domains with the first cleric level')
        level_facts = (result.get('alignmentByLevel', {}).get(str(level))
                       or result.get('alignmentByLevel', {}).get(level))
        selected_facts = alignment_facts if alignment_facts is not None else level_facts
        if not isinstance(selected_facts, dict) or 'alignmentId' not in selected_facts:
            raise ValueError('Record the cleric alignment with the domain choice')
        alignment_id = selected_facts['alignmentId']
        checked = check_domain_selection(core, domains_choice, alignment_id=alignment_id)
        if checked['status'] != 'eligible':
            raise ValueError(f'Domain selection not allowed: {checked}')
        result['domains'] = list(domains_choice)
        result.setdefault('domainsByLevel', {})[str(level)] = list(domains_choice)
    elif domains_choice is not None:
        raise ValueError('Domains are recorded only with the first cleric level')
    scores = result['abilityScores']
    prior_scores = dict(scores)
    old_con = ability_modifier(scores['con'])
    increases = choices['abilityIncreases']
    if (any(key not in scores or scores[key] is None or type(n) is not int or n != 1 for key, n in increases.items())
            or sum(increases.values()) != entry['abilityScoreIncrease']):
        raise ValueError('Record exactly the ability increases granted at this level')
    for key, amount in increases.items():
        scores[key] += amount
    roll = choices['hitDieRoll']
    if type(roll) is not int or not 1 <= roll <= cls['hitDie'] or level == 1 and roll != cls['hitDie']:
        raise ValueError('Invalid Hit Die result; use the maximum at first character level')
    con = ability_modifier(scores['con'])
    hp_gain = max(1, roll + con) + (level - 1) * (con - old_con)
    ranks = result.setdefault('skillRanks', {})
    ranks_gained = choices['skillRanks']
    domains = result.get('domains', ())
    fallen_cleric = 'cleric' in ((alignment_facts or {}).get('fallenClassIds', result.get('fallenClassIds', ())))
    skill_domains = () if fallen_cleric else domains
    if 'expertClassSkillIds' in choices:
        if cleric_key != 'expert' or history['classLevels'].get('expert') != 1 or 'expertClassSkillIds' in result:
            raise ValueError('Expert class skills are selected with the first expert level')
        result['expertClassSkillIds'] = list(choices['expertClassSkillIds'])
    expert_skills = result.get('expertClassSkillIds', ())
    if len(expert_skills) > 10 or len(set(expert_skills)) != len(expert_skills):
        raise ValueError('Expert may choose at most ten distinct class skills')
    for skill in expert_skills:
        skill_definition(core, skill)
    budget = max(1, cls['skillPoints']['base'] + ability_modifier(scores['int']))
    if level == 1:
        budget *= cls['skillPoints']['firstLevelMultiplier']
    budget += sum(grant['firstLevel' if level == 1 else 'perLevel'] for grant in race.get('bonusSkillPoints') or ())
    spent = 2 if literacy_requested else 0
    literate_now = literacy_requested or bool(result.get('literacyPurchased')) \
        or literacy_status(core, history['classLevels'], literacy_requested) == 'literate'
    for skill, raw in ranks_gained.items():
        if skill.startswith('speak-language:'):
            purchasable_language_name(core, skill.partition(':')[2])
        gained = Fraction(str(raw))
        definition = skill_definition(core, skill)
        if definition.get('requiresLiteracy') and not literate_now:
            raise ValueError(f'{definition["name"].capitalize()} requires the ability to read and write: '
                             'a barbarian must first spend 2 skill points to become literate')
        is_class = class_skill(core, class_id, skill, skill_domains, expert_skills)
        ever_class = is_class or any(class_skill(core, cid, skill, skill_domains, expert_skills)
                                     for cid in history['classLevels'])
        cost = gained * (1 if is_class else 2)
        total = Fraction(str(ranks.get(skill, 0))) + gained
        cap = Fraction(level + 3, 1 if ever_class else 2)
        if skill.startswith('speak-language:') and (total != 1 or gained != 1):
            raise ValueError(f'Languages must be purchased one at a time: {skill}')
        if gained <= 0 or cost.denominator != 1 or total > cap:
            raise ValueError(f'Invalid skill purchase: {skill}')
        spent += cost
        ranks[skill] = float(total) if total.denominator != 1 else int(total)
    if spent > budget:
        raise ValueError('Skill purchases exceed the level budget')
    targets, casting_levels, spell_changes = record_casting_choices(core, result, prior, history, choices, prior_scores=prior_scores)
    known = active_known(result, prior, result.get('featChoices', ()))
    for track, change in spell_changes.items():
        ids = set(known.get(track, ())) - set(change['removed'])
        known[track] = sorted(ids | change['learned'].keys())
    feats = result.setdefault('featChoices', [])
    domain_picks = domain_bonus_feats(core, domains_choice) if domains_choice else []
    feats.extend(deepcopy(domain_picks))
    picks = deepcopy(choices['featChoices'])
    racial = sum(grant['count'] for grant in race.get('bonusFeats') or () if grant.get('atLevel') == level)
    if sum(pick.get('source', 'general') == 'general' for pick in picks) != entry['generalFeatChoices']:
        raise ValueError('Record exactly the general feats granted at this level')
    if sum(pick.get('source') == 'racial' for pick in picks) != racial:
        raise ValueError('Record exactly the racial feat choices granted at this level')
    for pick in picks:
        if pick.get('source', 'general') not in ('general', 'racial', 'class'):
            raise ValueError('Unknown feat grant source')
        if pick.get('source') == 'class' and not pick.get('classGrantConfirmed'):
            raise ValueError('Confirm the class bonus feat grant and allowed choice')
        active_feats = [feat for feat in feats if not (str(feat.get('source', '')).startswith('domain:')
                        and fallen_cleric)]
        if not fallen_cleric:
            active_sources = {feat.get('source') for feat in active_feats}
            active_feats += [feat for feat in domain_bonus_feats(core, result.get('domains', ()))
                             if feat['source'] not in active_sources]
        facts = dict(feat_snapshot or {}, feats=active_feats, characterLevel=level, classLevels=history['classLevels'],
                     abilityScores=scores, baselineAbilityScores=scores, skillRanks=ranks, baseAttackBonus=history['classBaseCombat']['bab'])
        facts['spellcastingLevels'] = casting_levels
        if pick['featId'] == NATURAL_ATTACK_FEAT:
            facts['naturalAttackIds'] = selection_ids(race.get('naturalWeapons') or (),
                result.get('naturalAttacks', ()),
                *(form_roster(core, key, result.get('naturalFormsById')) for key in result.get('availableNaturalFormIds', ())))
        checked = check_feat_selection(core['feats']['byId'], pick['featId'], facts, policy=core['feats']['prerequisitePolicy'],
                                       choices=pick.get('choices'), monk_bonus_slot=pick.get('monkBonusSlot'))
        if checked['status'] == 'ineligible' or checked['status'] == 'needs-review' and not pick.get('dmConfirmation'):
            raise ValueError(f"Feat selection not confirmed: {pick['featId']}: {checked}")
        if pick['featId'] in (CAPACITY, KNOWLEDGE):
            if 'accessibleSpellbookIds' in choices:
                facts['accessibleSpellbookIds'] = choices['accessibleSpellbookIds']
            pick, result['spellbooksById'] = apply_epic_spell_pick(core, dict(result, knownSpellIdsByClassId=known), pick, facts)
        feats.append(pick)
        hp_gain += sum(effect['amount'] for effect in core['effects']['featEffectsByFeatId'].get(pick['featId'], ())
                       if effect.get('statId') == 'max-hp' and type(effect.get('amount')) is int)
    grants = dict(choices, classId=class_id, classLevel=entry['classLevel'], hpGain=hp_gain,
                  featChoices=[*domain_picks, *(feats[-len(picks):] if picks else [])], skillRanks=dict(ranks_gained))
    grants.update(castingTargets=targets, knownSpellChanges=spell_changes)
    if cls['type'] == 'prestige':
        grants['prestigeAdmissionResult'] = admission
    if first_character_level:
        grants['bonusLanguages'] = list(result['bonusLanguages'])
    if literacy_requested:
        grants['literacyPurchased'] = True
    result.setdefault('levelGrantsByLevel', {})[str(level)] = grants
    result['maxHp'] = result.get('maxHp', 0) + hp_gain
    result['classChoices'] = [*result['classChoices'], class_id]
    if alignment_facts is not None:
        result.setdefault('alignmentByLevel', {})[str(level)] = deepcopy(alignment_facts)
        result['alignment'] = alignment_facts['alignmentId']
        kept = {key: value for key, value in alignment_facts.items()
                if key in ('deityAlignmentId', 'deityKnown')}
        result['alignmentFacts'] = kept
    return reconcile_character_spell_ledgers(core, restore_suppressed_suffix(result, outstanding))
