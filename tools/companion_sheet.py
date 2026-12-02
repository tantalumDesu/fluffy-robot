"""Project linked companion actors without mutating their base stat blocks."""
import re

from fractions import Fraction

if __package__:
    from .condition_rules import condition_state
    from .natural_weapons import creature_roster, project as project_natural
    from .sheet_effects import modifier_total
    from .weapon_focus import GRAPPLE
else:
    from condition_rules import condition_state
    from natural_weapons import creature_roster, project as project_natural
    from sheet_effects import modifier_total
    from weapon_focus import GRAPPLE


FIELDS = {'Hit Dice', 'Initiative', 'Speed', 'Armor Class', 'Base Attack / Grapple',
          'Attack', 'Full Attack', 'STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA', 'Fort / Ref / Will',
          'Challenge Rating', 'Alignment', 'Organization', 'Treasure', 'Environment',
          'Level Adjustment', 'Minimum Effective Druid Level', 'Companion Level Adjustment',
          'Minimum Effective Arcane Caster Level', 'Special Abilities', 'Skills', 'Feats', 'Description', 'Combat'}


def stat_block(text):
    fields = {}
    current = None
    for line in text.splitlines():
        if line.strip() in FIELDS:
            current = line.strip()
            fields[current] = []
        elif current is not None:
            fields[current].append(line)
    return {key: '\n'.join(value).strip() for key, value in fields.items()}


def ability_mod(score):
    return (score - 10) // 2 if score is not None else 0


def project_paladin_mount(core, history, link, base, sheet, *, after_level_loss=False):
    """Apply the Paladin acquisition package to a supported base creature."""
    level = history['classLevels'].get('paladin', 0)
    if level < 5:
        if not after_level_loss:
            raise ValueError('Special mount acquisition requires Paladin 5')
        return dict(sheet, advancementInactive=True, needsReview=['Confirm the mount relationship after level loss.'])
    if base['paladinMountRequiresApproval'] and not link.get('dmConfirmedSpecialMount'):
        raise ValueError('Confirm this nonstandard Paladin mount at the table')
    catalog = core['companions']
    rows = catalog['paladinMountAdvancement']
    row = next(r for r in rows if r['minEffectiveLevel'] <= min(level, 20) <= r['maxEffectiveLevel'])
    epic = catalog['paladinMountEpic']
    steps = max(0, (level - epic['afterLevel']) // epic['interval'])
    def grant(key):
        return row[key] + steps * epic[key]
    bonus_hd, armor = grant('bonusHitDice'), grant('naturalArmorAdjustment')
    base_hd = int(re.match(r'\d+', base['hitDiceText'])[0])
    hd = base_hd + bonus_hd
    rolls = link.get('bonusHitDieRolls', ())
    if any(type(roll) is not int or not 1 <= roll <= 8 for roll in rolls):
        raise ValueError('Special mount bonus Hit Die rolls must be integers from 1 to 8')
    scores = dict(base['abilityScores'], str=base['abilityScores']['str'] + grant('strengthAdjustment'),
                  int=grant('intelligence'))
    strength_delta = ability_mod(scores['str']) - ability_mod(base['abilityScores']['str'])
    bab = hd * 3 // 4
    bab_delta = bab - base['baseAttackBonus']
    combat = history['classBaseCombat']
    saves = {}
    for save, stat in (('fort', 'con'), ('ref', 'dex'), ('will', 'wis')):
        good = save != 'will'
        base_progression = 2 + base_hd // 2 if good else base_hd // 3
        progression = 2 + hd // 2 if good else hd // 3
        ability = ability_mod(scores[stat])
        misc = base['saves'][save] - base_progression - ability
        saves[save] = max(progression, combat[save]) + ability + misc
    natural = []
    for attack in base['naturalWeapons']:
        entry = dict(attack, attackBonus=attack['attackBonus'] + bab_delta + strength_delta)
        if attack['naturalAttackId'] == 'bite':
            delta = ability_mod(scores['str']) // 2 - ability_mod(base['abilityScores']['str']) // 2
        else:
            delta = strength_delta
        if match := re.fullmatch(r'(\d+d\d+)([+-]\d+)?', attack['damageText']):
            modifier = int(match[2] or 0) + delta
            entry['damageText'] = match[1] + (f'{modifier:+d}' if modifier else '')
        natural.append(entry)
    from .creature_size import carrying_limits
    aquatic = base['id'] == 'shark-large'
    capacity = None if aquatic else carrying_limits(core, scores['str'], base['sizeId'], 'quadruped')
    speed_increase = 10 if level >= 8 else 0
    movement = {'swimSpeedFt': base['swimSpeedFt'] + speed_increase} if aquatic else {
        'landSpeedFt': sheet['landSpeedFt'] + speed_increase}
    return dict(sheet, role='special-mount', creatureType='magical beast', acquiredByClassId='paladin',
                effectiveMasterLevel=level, abilityScores=scores, actualHitDice=hd, bonusHitDice=bonus_hd,
                maxHp=sheet['maxHp'] + sum(max(1, n + ability_mod(scores['con'])) for n in rolls[:bonus_hd])
                if len(rolls) >= bonus_hd else None,
                carryingCapacity={key: float(value) for key, value in capacity.items()} if capacity is not None else None,
                armorClass=dict(normal=sheet['armorClass']['normal'] + armor, touch=sheet['armorClass']['touch'],
                                flatFooted=sheet['armorClass']['flatFooted'] + armor),
                naturalArmorAdjustment=armor, baseAttackBonus=bab,
                grappleBonus=base['grappleBonus'] + bab_delta + strength_delta, saves=saves,
                **movement,
                naturalWeapons=project_natural(core, natural, link.get('featChoices', ())),
                spellResistance=level + 5 if level >= 15 else None,
                specialAbilities=[ability for tier in rows if tier['minEffectiveLevel'] <= level
                                  for ability in tier['special'].split(', ')], advancementSource=row['source'],
                needsReview=['Record bonus-HD skill and feat choices and adjudicate the mount’s special abilities.']
                + (['Record remaining bonus d8 HP rolls.'] if len(rolls) < bonus_hd else []))


def apply_active_conditions(sheet, core, *, active_effects=(), condition_ids=()):
    """Fold confirmed spell and condition numbers into a projected creature sheet.

    Creature sheets project stat-block text, so effects land as overlays on the
    displayed numbers: typed folds apply directly, and anything the projection
    cannot represent gets a review note instead of a silent zero.
    """
    flags, modifiers, review = condition_state(core, condition_ids)
    effects = [*((effect, {}) for effect in modifiers), *active_effects]
    out = dict(sheet)
    if condition_ids:
        out['conditionFlags'] = sorted(flags)
    notes = [f'Unknown condition: {key}' for key in review]
    if not effects:
        if notes:
            out.setdefault('needsReview', []).extend(notes)
        return out

    def total(stat, context=None):
        return modifier_total(stat, effects, context)

    scores = sheet.get('abilityScores')
    old_scores = dict(scores) if isinstance(scores, dict) else None
    if isinstance(scores, dict):
        adjusted, applied = dict(scores), {}
        for stat in ('str', 'dex', 'con', 'int', 'wis', 'cha'):
            if adjusted.get(stat) is None:
                continue
            delta = total('ability:' + stat)
            if delta:
                adjusted[stat] += delta
                applied[stat] = delta
        if applied:
            out['abilityScores'] = adjusted
            notes.append('Ability effect ' + ', '.join(f'{delta:+d} {stat}'
                                                       for stat, delta in applied.items())
                         + ' applied to the displayed scores.')
        if 'con' in applied or total('max-hp'):
            notes.append('Temporary Constitution or hit-point effects do not change HP '
                         'until the caller updates the HP ledger.')
    # Ability-score changes cascade like they would on any sheet: saves ride their
    # key ability, Dexterity rides AC, Strength rides melee attacks and grapple.
    def score_delta(stat):
        if not old_scores or old_scores.get(stat) is None or not isinstance(out.get('abilityScores'), dict) \
                or out['abilityScores'].get(stat) is None:
            return 0
        return ability_mod(out['abilityScores'][stat]) - ability_mod(old_scores[stat])

    saves = sheet.get('saves')
    if isinstance(saves, dict) and all(isinstance(value, int) for value in saves.values()):
        adjusted = dict(saves)
        for save, ability in (('fort', 'con'), ('ref', 'dex'), ('will', 'wis')):
            delta = score_delta(ability) + total('save:' + save)
            if delta:
                adjusted[save] += delta
        if adjusted != saves:
            out['saves'] = adjusted
            notes.append('Save modifiers and ability changes folded into the displayed saves.')
    ac = sheet.get('armorClass')
    if isinstance(ac, dict):
        dex_delta = score_delta('dex')
        adjusted = dict(ac)
        adjusted['normal'] = adjusted['normal'] + dex_delta + total('ac')
        adjusted['touch'] = adjusted['touch'] + dex_delta + total('ac', {'attackMode': 'touch'})
        adjusted['flatFooted'] = (adjusted['flatFooted']
                                  + (min(0, ability_mod(out['abilityScores']['dex']))
                                     - min(0, ability_mod(old_scores['dex'])) if dex_delta else 0)
                                  + total('ac', {'flags': ['denied-dex-to-ac']}))
        if adjusted != ac:
            out['armorClass'] = adjusted
            notes.append('AC modifiers and Dexterity changes folded into normal, touch and flat-footed AC.')
    initiative = sheet.get('initiative')
    if isinstance(initiative, int):
        delta = total('initiative')
        if delta:
            out['initiative'] = initiative + delta
            notes.append('Initiative modifiers folded into the displayed initiative.')
    melee_delta, ranged_delta = score_delta('str'), score_delta('dex')
    attack_delta = total('attack')
    if attack_delta or melee_delta or ranged_delta:
        roster = sheet.get('naturalWeapons')
        if roster:
            out['naturalWeapons'] = [dict(attack, attackBonus=attack['attackBonus'] + attack_delta
                                          + (ranged_delta if attack.get('attackMode') == 'ranged' else melee_delta))
                                     for attack in roster]
        routines = sheet.get('attackRoutines')
        if isinstance(routines, dict):
            out['attackRoutines'] = {field: re.sub(
                r'([+−–-]\d+)\s+(melee|ranged)\b',
                lambda match: f'{int(match[1].replace("−", "-").replace("–", "-")) + attack_delta:+d} {match[2]}',
                text, flags=re.I) for field, text in routines.items()}
        if isinstance(sheet.get('grappleBonus'), int):
            out['grappleBonus'] = sheet['grappleBonus'] + total('attack', {'weaponId': GRAPPLE}) + melee_delta
        notes.append('Attack modifiers, Strength and Dexterity changes folded into the attack roster and grapple bonus.')
    speed = sheet.get('landSpeedFt')
    if isinstance(speed, int):
        delta = total('speed:land')
        if delta:
            out['landSpeedFt'] = speed + delta
            notes.append('Land-speed modifiers folded into the displayed speed.')
    if notes:
        notes.append('Folded effect numbers are overlays on the stat-block projection; '
                     'confirm them at the table.')
        out.setdefault('needsReview', []).extend(notes)
    return out


def project_creature(core, history, link, *, active_effects=(), condition_ids=(), **context):
    """Build one creature sheet from its acquisition definition, not its current job.

    Confirmed spell effects and condition ids overlay the projected numbers;
    they are popped from the advancement context, which stays definition-only.
    """
    from .mounted import acquisition_training, training_seed

    from .creature_roles import resolve_creature_option

    catalog = core['companions']
    option_id = link.get('acquisitionOptionId', link['definitionId'])
    base, improved = resolve_creature_option(core, option_id)
    key = base['id']
    if link['definitionId'] not in (option_id, key):
        raise ValueError('Acquisition option and base definition do not match')
    role = 'familiar' if improved else base['role']
    paladin = link.get('acquiredByClassId') == 'paladin'
    if paladin and 'paladin-mount' not in base['roleFlags']:
        raise ValueError('This creature is not listed as a Paladin mount candidate')

    purchased = bool(link.get('purchaseItemId')) and not link.get('acquiredByClassId')
    if link.get('purchaseItemId'):
        item = core['inventory']['itemsById'].get(link['purchaseItemId'], {})
        if item.get('creatureId') != key or not {'mount', 'beast-of-burden'}.intersection(base['roleFlags']):
            raise ValueError('Purchase item must match an eligible base mount or beast of burden')
    ordinary = paladin or purchased or role in ('pack-animal', 'ordinary-mount') or link.get('acquisition') == 'ordinary'
    if ordinary and not paladin and not {'mount', 'beast-of-burden'}.intersection(base['roleFlags']):
        raise ValueError('Ordinary stock requires a mount or beast-of-burden eligible creature')
    if link.get('acquisition') == 'ordinary' and link.get('acquiredByClassId'):
        raise ValueError('An ordinary acquisition cannot also have a class package')
    if not ordinary:
        sheet = project_companion(core, history, link, **context)
    else:
        text = base.get('statBlockText') or base['raw']
        fields = stat_block(text)
        armor = re.match(r'(\d+), touch (\d+), flat-footed (\d+)', fields.get('Armor Class', ''))
        sheet = {field: base[field] for field in ('abilityScores', 'saves', 'landSpeedFt', 'initiative',
                                                  'baseAttackBonus', 'grappleBonus', 'naturalWeapons', 'flight') if field in base}
        hd_text = fields.get('Hit Dice', '')
        hp = re.search(r'\((\d+)\s*hp\)', hd_text, re.I)
        speed = re.match(r'(?:Land )?(\d+) ft', fields.get('Speed', ''), re.I)
        if speed:
            sheet.setdefault('landSpeedFt', int(speed[1]))
        if 'saves' not in sheet and (saves := re.fullmatch(r'([+-]?\d+)\s*/\s*([+-]?\d+)\s*/\s*([+-]?\d+)', fields.get('Fort / Ref / Will', ''))):
            sheet['saves'] = dict(zip(('fort', 'ref', 'will'), map(int, saves.groups())))
        if combat := re.fullmatch(r'([+-]?\d+)\s*/\s*([+-]?\d+)', fields.get('Base Attack / Grapple', '')):
            sheet.update(baseAttackBonus=int(combat[1]), grappleBonus=int(combat[2]))
        sheet.update(hitDiceText=hd_text, featNames=base.get('featNames', []),
                     instanceId=link['instanceId'], definitionId=key, name=base['name'],
                     role='pack-animal' if role == 'pack-animal' else 'ordinary-mount',
                     maxHp=base.get('hitPoints', int(hp[1]) if hp else None),
                     carryingCapacity=base.get('carryingCapacity'), baseFields=fields,
                     statBlockText=text, source=base.get('statBlockSource', base['source']))
        if armor:
            sheet['armorClass'] = dict(zip(('normal', 'touch', 'flatFooted'), map(int, armor.groups())))
    if paladin:
        profile_fields = {field: sheet.get(field) for field in
                          ('hitDiceText', 'maxHp', 'baseAttackBonus', 'grappleBonus', 'saves')}
        missing = sorted(field for field, value in profile_fields.items()
                         if value in (None, '', {}, ()))
        if missing:
            raise ValueError(f'This alternative Paladin mount lacks a typed special-mount profile: {missing}')
        sheet = project_paladin_mount(core, history, link, dict(base, **profile_fields), sheet,
                                      after_level_loss=context.get('after_level_loss', False))
    if 'pounceNaturalWeapons' in base and ordinary:
        if sheet['role'] == 'ordinary-mount':
            sheet['naturalWeapons'] = project_natural(core, base['naturalWeapons'], link.get('featChoices', ()))
        pounce = project_natural(core, base['pounceNaturalWeapons'], link.get('featChoices', ()))
        sheet['pounceNaturalWeapons'] = pounce
        if link.get('confirmedPounce'):
            sheet['naturalWeapons'] = [*sheet['naturalWeapons'], *pounce]
    for field in ('climbSpeedFt', 'swimSpeedFt'):
        if field in base:
            sheet.setdefault(field, base[field])
    sheet['training'] = link['training'] if 'training' in link else acquisition_training(
        core, base, purchase_item_id=link.get('purchaseItemId'))
    if base.get('defaultTrickIds'):
        training = sheet['training']
        sheet['training'] = dict(training, learnedTrickIds=list(dict.fromkeys(
            [*training.get('learnedTrickIds', ()), *base['defaultTrickIds']])))
    if sheet['role'] == 'special-mount':
        seed = training_seed(core['skills']['animalTraining'], catalog['paladinMountInitialTrainingPurposeId'])
        existing = sheet['training']
        learned = list(dict.fromkeys([*seed['learnedTrickIds'], *existing.get('learnedTrickIds', ())]))
        if 'attack-all' in learned and 'attack' in learned:
            learned.remove('attack')
        sheet['training'] = {**seed, **existing}
        sheet['training'].update(purposeId=seed['purposeId'], learnedTrickIds=learned)
    if base.get('acquisitionOptionId'):
        sheet['acquisitionOptionId'] = base['acquisitionOptionId']
    sheet['roleFlags'] = list(base['roleFlags'])
    if 'paladinMountRequiresApproval' in base:
        sheet['paladinMountRequiresApproval'] = base['paladinMountRequiresApproval']
    sheet['sizeId'] = base['sizeId']
    sheet['mountProfile'] = base.get('mountProfile', {'suitability': 'needs-review'})
    if sheet['role'] == 'animal-companion':
        from .animal_companions import bonus_trick_choices, project_bonus_tricks

        sheet['training'] = project_bonus_tricks(core, sheet, sheet['training'])
        sheet['bonusTrickChoices'] = bonus_trick_choices(core, sheet, sheet['training'],
            has_scent=link.get('trainingContext', {}).get('has_scent'))
    if 'trainingContext' in link:
        from .animal_training import training_choices

        training_context = dict(link['trainingContext'])
        subject = dict(base, abilityScores=sheet.get('abilityScores', base['abilityScores']))
        if 'creatureType' in sheet:
            subject['creatureType'] = sheet['creatureType']
        sheet['trainingChoices'] = training_choices(core['skills']['animalTraining'], subject,
                                                   sheet['training'], **training_context)
    result = apply_active_conditions(sheet, core, active_effects=active_effects,
                                     condition_ids=condition_ids)
    # Uniform movement view; fly carries its maneuverability like the flight catalog.
    speeds = {'land': result['landSpeedFt']} if result.get('landSpeedFt') is not None else {}
    for field in ('climbSpeedFt', 'swimSpeedFt'):
        if field in sheet:
            speeds[field[:-7]] = sheet[field]
    if sheet.get('flight'):
        speeds['fly'] = dict(sheet['flight'])
    if speeds:
        result['speedsById'] = speeds
    return result


def project_companion(core, history, link, *, master_max_hp=None, master_skill_ranks=None, after_level_loss=False):
    """Build a display-ready source block with a separate layer of current numbers."""
    catalog = core['companions']
    from .creature_roles import resolve_creature_option

    option_id = link.get('acquisitionOptionId', link['definitionId'])
    base, improved = resolve_creature_option(core, option_id)
    key = base['id']
    role = 'familiar' if improved else base['role']
    if role not in ('familiar', 'animal-companion'):
        raise ValueError('Only familiar or animal-companion definitions can advance')
    if role not in base['roleFlags']:
        raise ValueError('The creature is not eligible for this acquisition role')
    familiar = role == 'familiar'
    levels = history.get('classLevels', {})
    if familiar:
        class_id = link.get('acquiredByClassId', 'wizard')
        if class_id not in ('wizard', 'sorcerer'):
            raise ValueError('Invalid acquisition class for this advancement package')
        master_level = levels.get(class_id, 0) + link.get('otherEligibleClassLevels', 0)
    else:
        from .animal_companions import animal_companion_feature, companion_level

        feature = animal_companion_feature(core, history)
        contributions = feature['classContributions']
        rules = catalog['animalCompanionAcquisition']
        qualifying = feature['qualifyingClassIds']
        class_id = link.get('acquiredByClassId', next(iter(qualifying), 'druid'))
        if class_id not in rules['classesById']:
            raise ValueError('Invalid acquisition class for this advancement package')
        if class_id not in qualifying and not after_level_loss:
            raise ValueError('Acquisition class does not grant an animal companion yet')
        if option_id in rules['aquaticCampaignOnlyCreatureIds'] and not link.get('aquaticCampaign'):
            raise ValueError('This animal companion requires aquatic campaign confirmation')
        master_level = feature['effectiveDruidLevel']
    if familiar:
        effective = master_level + base.get('effectiveLevelAdjustment', 0)
        eligible = effective >= 1 and master_level >= base.get('minimumMasterLevel', 1)
    else:
        effective, eligible = companion_level(core, base, master_level)
    if not eligible:
        if not after_level_loss:
            raise ValueError(f'{base["name"]} does not meet the master level requirement')
        if effective < 1:
            return dict(instanceId=link['instanceId'], definitionId=key, name=base['name'], role=role,
                        effectiveMasterLevel=0, advancementInactive=True, statBlockText=base['statBlockText'],
                        baseFields=stat_block(base['statBlockText']),
                        needsReview=['Confirm the companion relationship after losing the qualifying master level.'])
    rows = catalog['familiarAdvancement' if familiar else 'animalCompanionAdvancement']
    row = next(r for r in rows if r['minEffectiveLevel'] <= min(effective, 20) <= r['maxEffectiveLevel'])
    fields = stat_block(base['statBlockText'])
    review = []
    scores = {stat.lower(): int(fields[stat]) if fields.get(stat, '').isdigit() else None
              for stat in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')}
    old = {stat: ability_mod(score) for stat, score in scores.items()}
    armor = row['naturalArmorAdjustment']
    special = [part for r in rows if r['minEffectiveLevel'] <= effective
               for part in r['special'].split(', ') if part.strip() not in ('', '—', '-')]
    combat = history['classBaseCombat']
    hd_match = re.match(r'([0-9/¼½⅓⅔¾]+)\s*d\d+', fields.get('Hit Dice', ''), re.I)
    hd = Fraction(hd_match[1].translate(str.maketrans({'¼': '1/4', '½': '1/2', '⅓': '1/3', '⅔': '2/3', '¾': '3/4'}))) if hd_match else None
    hp_match = re.search(r'\((\d+)\s*hp\)', fields.get('Hit Dice', ''), re.I)
    base_hp = int(hp_match[1]) if hp_match else None
    result = dict(instanceId=link['instanceId'], definitionId=key, name=base['name'], role=role, acquiredByClassId=class_id,
                  effectiveMasterLevel=effective, statBlockText=base['statBlockText'], baseFields=fields,
                  source=base.get('statBlockSource', base['source']), advancementSource=row['source'],
                  excludedAbilityIds=base.get('excludedAbilityIds', []), specialAbilities=special, needsReview=review)
    if familiar:
        epic = max(0, (effective - 19) // 2) if effective > 20 else 0
        armor += epic
        scores['int'] = row['intelligence'] + epic
        if improved:
            special[:] = [name for name in special if name != 'Speak with animals of its kind']
        result.update(maxHp=None if master_max_hp is None else master_max_hp // 2,
                      actualHitDice=str(hd) if hd is not None else None,
                      effectiveHitDice=str(max(hd, history['characterLevel'])) if hd is not None else None,
                      baseAttackBonus=combat['bab'] + (history.get('epicCharacterBonuses') or {}).get('attackBonus', 0),
                      spellResistance=effective + 5 if effective >= 11 else None,
                      familiarSpellChoices=1 + (effective - 21) // 10 if effective >= 21 else 0,
                      creatureType='magical beast' if re.search(r'^\w+ Animal\b', base['statBlockText'], re.M)
                      else 'retain base type')
        if master_max_hp is None:
            review.append('Supply master maximum HP excluding temporary HP.')
        if master_skill_ranks is not None:
            result['masterSkillRanks'] = dict(master_skill_ranks)
        review.append('Compare master and familiar skill ranks; listed base skills are not rank allocations.')
        if improved:
            review.append('Confirm the improved familiar’s base save bonuses when they differ from the standard familiar defaults.')
        base_saves = link.get('baseSaveBonuses', dict(fort=2, ref=2, will=0))
        result['saves'] = {save: max(base_saves[save], combat[save]) + ability_mod(scores[ability])
                           for save, ability in (('fort', 'con'), ('ref', 'dex'), ('will', 'wis'))}
    else:
        epic_rule = catalog['animalCompanionEpic']
        epic = max(0, (effective - epic_rule['afterEffectiveLevel']) // epic_rule['interval'])
        bonus_hd = row['bonusHitDice'] + epic_rule['bonusHitDice'] * epic
        result.update(effectiveDruidLevel=master_level, companionClassContributions=contributions)
        for stat in ('str', 'dex'):
            if scores[stat] is not None:
                scores[stat] += row['strengthDexterityAdjustment'] + epic_rule['strengthDexterityAdjustment'] * epic
        total_hd = hd + bonus_hd if hd is not None else None
        hp_rolls = link.get('bonusHitDieRolls', ())
        if any(type(roll) is not int or not 1 <= roll <= 8 for roll in hp_rolls):
            raise ValueError('Companion bonus Hit Die rolls must be integers from 1 to 8')
        if bonus_hd > len(hp_rolls):
            review.append('Record remaining bonus d8 rolls and choose skill ranks and feats for the added Hit Dice.')
        result.update(actualHitDice=str(total_hd) if total_hd is not None else None,
                      bonusHitDice=bonus_hd, bonusTricks=row['bonusTricks'] + epic_rule['bonusTricks'] * epic,
                      maxHp=base_hp + sum(max(1, n + old['con']) for n in hp_rolls[:bonus_hd])
                      if base_hp is not None and len(hp_rolls) >= bonus_hd else None)
        features = catalog['animalCompanionFeatures']
        active_features = dict(link=features['link'], shareSpells=features['shareSpells'])
        if 'Devotion' in special:
            active_features['devotion'] = features['devotion']
        if 'Improved evasion' in special:
            active_features['reflexForHalf'] = features['improvedEvasion']
        elif 'Evasion' in special:
            active_features['reflexForHalf'] = features['evasion']
        if 'Multiattack' in special:
            active_features['multiattack'] = features['multiattack']
        result['companionFeatures'] = active_features
        result['bonusHitDiceKind'] = features['bonusHitDice']['kind']
        result['racialHitDice'] = str(total_hd) if total_hd is not None else None
        if total_hd is not None:
            from .animal_companions import bonus_hd_advancement

            n, initial = int(total_hd), int(hd)
            bab_class = features['bonusHitDice']['babAsClassId']
            numerator, denominator = core['mechanics']['creatureImprovement']['babRatioByClassId'][bab_class]
            result['baseAttackBonus'] = n * numerator // denominator
            listed_saves = re.fullmatch(r'([+−–-]?\d+)\s*/\s*([+−–-]?\d+)\s*/\s*([+−–-]?\d+)', fields.get('Fort / Ref / Will', ''))
            if listed_saves:
                fort, ref, will = (int(value.replace('−', '-').replace('–', '-')) for value in listed_saves.groups())
                good_delta = n // 2 - initial // 2
                will_delta = good_delta if 'good will' in (base.get('classification') or '').lower() else n // 3 - initial // 3
                result['saves'] = dict(fort=fort + good_delta, ref=ref + good_delta + ability_mod(scores['dex']) - old['dex'], will=will + will_delta)
            else:
                review.append('Confirm the base saving throws before projecting bonus-HD changes.')
            hd_choices = bonus_hd_advancement(core, features['bonusHitDice'], hd, bonus_hd, scores['int'],
                                              link.get('bonusHdChoices', ()), definition=base, base_fields=fields)
            if hd_choices is not None:
                result['bonusHdAdvancement'] = hd_choices
            if bonus_hd and (not hd_choices or len(hd_choices['activeRecordedBonusHdIndices']) < bonus_hd):
                review.append('Record remaining bonus-HD skill and feat choices.')
    dex_delta = ability_mod(scores['dex']) - old['dex']
    ac = re.fullmatch(r'(\d+),\s*touch\s*(\d+),\s*flat-footed\s*(\d+)', fields.get('Armor Class', ''), re.I)
    if ac:
        normal, touch, flat = map(int, ac.groups())
        result['armorClass'] = dict(normal=normal + armor + dex_delta, touch=touch + dex_delta,
                                   flatFooted=flat + armor + min(0, ability_mod(scores['dex'])) - min(0, old['dex']))
    else:
        review.append('Apply the natural armor and Dexterity adjustments to the source AC.')
    if re.fullmatch(r'[+−–-]?\d+', fields.get('Initiative', '')):
        result['initiative'] = int(fields['Initiative'].replace('−', '-').replace('–', '-')) + dex_delta
    bab_grapple = re.fullmatch(r'([+−–-]?\d+)\s*/\s*([+−–-]?\d+)', fields.get('Base Attack / Grapple', ''))
    if bab_grapple and 'baseAttackBonus' in result:
        base_bab, grapple = (int(value.replace('−', '-').replace('–', '-')) for value in bab_grapple.groups())
        bab_delta = result['baseAttackBonus'] - base_bab
        strength_delta = ability_mod(scores['str']) - old['str']
        result['grappleBonus'] = grapple + bab_delta + strength_delta
        finesse = 'weapon finesse' in fields.get('Feats', '').casefold()

        def update_attack(match):
            raw, mode = match.groups()
            value = int(raw.replace('−', '-').replace('–', '-'))
            if mode.lower() == 'ranged':
                adjustment = dex_delta
            elif familiar:
                adjustment = max(0, old['dex'] - old['str']) if not finesse else 0
            else:
                adjustment = dex_delta if finesse else strength_delta
            return f'{value + bab_delta + adjustment:+d} {mode}'

        result['attackRoutines'] = {field: re.sub(r'([+−–-]\d+)\s+(melee|ranged)\b', update_attack,
                                                  fields[field], flags=re.I)
                                    for field in ('Attack', 'Full Attack') if field in fields}
    routine = result.get('attackRoutines', {}).get('Full Attack')
    roster = creature_roster('Full Attack\n' + routine) if routine else base.get('naturalWeapons', ())
    pounce = base.get('pounceNaturalWeapons', ())
    if pounce and 'Full Attack' in fields and 'baseAttackBonus' in result and bab_grapple:
        pounce = [dict(entry, attackBonus=int(update_attack(re.fullmatch(
            r'([+−–-]\d+) (melee)', f"{entry['attackBonus']:+d} melee")).split()[0])) for entry in pounce]
    result['pounceNaturalWeapons'] = project_natural(core, pounce, link.get('featChoices', ()))
    feat_choices = [*link.get('featChoices', ()), *result.get('bonusHdAdvancement', {}).get('activeFeatChoices', ())]
    multiattack = result.get('companionFeatures', {}).get('multiattack')
    if multiattack:
        multiattack_feat = core['feats']['byId'][multiattack['featId']]
        feat_rules = multiattack_feat['monsterEffects']
        minimum_attacks = multiattack_feat['prerequisites']['allOf'][0]['minimum']
        single = creature_roster('Full Attack\n' + fields.get('Attack', ''))
        if roster and len(single) == 1 and ' or ' not in (routine or fields.get('Full Attack', '')).lower() and all(
                type(attack['count']) is int and attack['attackMode'] == 'melee' for attack in roster):
            count = sum(attack['count'] for attack in roster)
            primary = single[0]['naturalAttackId']
            if count < minimum_attacks:
                attack = next((attack for attack in roster if attack['naturalAttackId'] == primary), None)
                if attack is not None:
                    roster = [*roster, dict(attack, count=1, attackBonus=attack['attackBonus'] + multiattack['fallbackAttackPenalty'],
                                           attackLabel='Companion extra primary attack')]
                else:
                    review.append('Confirm the primary natural weapon for the companion’s extra attack.')
            else:
                feat_id = multiattack['featId']
                already = feat_id in [choice['featId'] for choice in feat_choices] or 'multiattack' in fields.get('Feats', '').lower()
                if not already:
                    result['companionBonusFeatIds'] = [feat_id]
                    baseline = next((attack['attackBonus'] for attack in roster if attack['naturalAttackId'] == primary), None)
                    penalty = feat_rules['ordinarySecondaryNaturalAttackPenalty']
                    if baseline is not None:
                        roster = [dict(attack, attackBonus=attack['attackBonus'] + feat_rules['secondaryNaturalAttackPenalty'] - penalty)
                                  if attack['attackBonus'] == baseline + penalty else attack for attack in roster]
                    review.append('Confirm secondary natural attacks if source bonuses obscure the standard penalty.')
        else:
            review.append('Confirm the routine’s primary and secondary attacks for Multiattack.')
    if link.get('confirmedPounce'):
        roster = [*roster, *pounce]
    result['naturalWeapons'] = project_natural(core, roster, feat_choices)
    result.update(abilityScores=scores, naturalArmorAdjustment=armor)
    review.append('Confirm damage adjustments, skill choices, and special abilities at the table; source attack damage dice and bonuses are retained.')
    return result


def familiar_loss_catalog(lines, source):
    result = {}
    for class_id in ('wizard', 'sorcerer'):
        file = class_id.upper() + '.txt'
        line, text = next((i, row) for i, row in enumerate(lines(file), 1)
                          if row.startswith('If the familiar dies or is dismissed'))
        result[class_id] = dict(source=source(file, line=line), description=text,
                                triggers=['death', 'dismissal'], fortitudeDc=15,
                                xpPerClassLevelOnFailure=200, xpPerClassLevelOnSuccess=100,
                                minimumXp=0, replacementWait={'years': 1, 'days': 1},
                                raisedFamiliarLosesLevelOrConstitution=False)
    return result


def resolve_familiar_loss(core, *, class_id, class_level, current_xp, fortitude_save_total, event):
    """Calculate XP loss after the table confirms the loss and adjudicates the save."""
    rule = core['companions']['familiarLossByClassId'][class_id]
    if event not in rule['triggers']:
        raise ValueError('Expected familiar death or dismissal')
    if (type(class_level) is not int or class_level < 1 or type(current_xp) is not int
            or current_xp < 0 or type(fortitude_save_total) is not int):
        raise ValueError('Supply a positive class level, nonnegative XP and an integer save total')
    passed = fortitude_save_total >= rule['fortitudeDc']
    rate = rule['xpPerClassLevelOnSuccess' if passed else 'xpPerClassLevelOnFailure']
    xp_after = max(rule['minimumXp'], current_xp - rate * class_level)
    return dict(event=event, saveSucceeded=passed, xpLost=current_xp - xp_after, xpAfter=xp_after,
                replacementWait=dict(rule['replacementWait']), description=rule['description'])
