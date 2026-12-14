"""Project linked companion actors without mutating their base stat blocks."""
import re

from fractions import Fraction

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier


def _signed(text):
    """A printed signed number; the canon's minus sign is the en dash."""
    return int(text.replace('\u2013', '-').replace('\u2212', '-'))


if __package__:
    from .condition_rules import condition_state, condition_policies, expand_conditions
    from .natural_weapons import creature_roster, project as project_natural, source_improved_natural_attacks
    from .sheet_effects import modifier_total
    from .weapon_focus import GRAPPLE
else:
    from condition_rules import condition_state, condition_policies, expand_conditions
    from natural_weapons import creature_roster, project as project_natural, source_improved_natural_attacks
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
    return 0 if score is None else ability_modifier(score)


def project_paladin_mount(core, history, link, base, sheet, *, after_level_loss=False, source_attack_feats=(), source_feats_ambiguous=False):
    """Apply the Paladin acquisition package to a supported base creature."""
    level = history['classLevels'].get('paladin', 0)
    if level < 5:
        if not after_level_loss:
            raise ValueError('Special mount acquisition requires Paladin 5')
        return dict(sheet, advancementInactive=True, needsReview=['Confirm the mount relationship after level loss.'])
    if base['paladinMountRequiresApproval'] and not link.get('dmConfirmedSpecialMount'):
        raise ValueError('Confirm this nonstandard Paladin mount at the table')
    if base.get('paladinMountAdvancementNeedsReview'):
        result = dict(sheet, role='special-mount', advancementInactive=True,
                      paladinMountAdvancementNeedsReview=True)
        result['needsReview'] = [*sheet.get('needsReview', ()),
                                 'Alternative special mount advancement and balance require DM review.']
        return result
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
        if match := re.fullmatch(r'(\d+d\d+)([+\u2013-]\d+)?', attack['damageText']):
            modifier = _signed(match[2] or '0') + delta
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
                naturalWeapons=project_natural(core, natural, link.get('featChoices', ()),
                                               source_attack_feats=source_attack_feats, source_feats_ambiguous=source_feats_ambiguous),
                spellResistance=level + 5 if level >= 15 else None,
                specialAbilities=[ability for tier in rows if tier['minEffectiveLevel'] <= level
                                  for ability in tier['special'].split(', ')], advancementSource=row['source'],
                needsReview=['Record bonus-HD skill and feat choices and adjudicate the mount\'s special abilities.']
                + (['Record remaining bonus d8 HP rolls.'] if len(rolls) < bonus_hd else []))


def apply_active_conditions(sheet, core, *, active_effects=(), condition_ids=(), source_bonuses_by_stat=None,
                            source_attack_abilities=None, attack_context=None, aerial_context=None):
    """Fold confirmed spell and condition numbers into a projected creature sheet.

    Creature sheets project stat-block text, so effects land as overlays on the
    displayed numbers: typed folds apply directly, and anything the projection
    cannot represent gets a review note instead of a silent zero.
    """
    condition_ids, active_effects = tuple(condition_ids), tuple(active_effects)
    if sheet.get('creatureEffectOverlayApplied') and (condition_ids or active_effects):
        raise ValueError('Reproject from the unmodified creature sheet before applying effects')
    from .creature_overlays import CreatureOverlayResolver

    flags, modifiers, review = condition_state(core, condition_ids)
    effects = [*((effect, {}) for effect in modifiers), *active_effects]
    out = dict(sheet)
    if 'needsReview' in out:
        out['needsReview'] = list(out['needsReview'])
    if condition_ids or active_effects:
        out['creatureEffectOverlayApplied'] = True
    if condition_ids:
        out['conditionFlags'] = sorted(flags)
    notes = [f'Unknown condition: {key}' for key in review]
    attack_context = dict(attack_context or {})
    if 'pinned' in condition_ids and ('attackerIsPinner' not in attack_context or 'incomingAttackKind' not in attack_context):
        notes.append('Pinned defense requires attacker and attack-kind context.')
    supported_stats = {'ac', 'natural-armor', 'attack', 'save', 'save:fort', 'save:ref', 'save:will',
                       'initiative', 'speed:land',
                       *(f'ability:{stat}' for stat in ('str', 'dex', 'con', 'int', 'wis', 'cha'))}
    for effect, _ in effects:
        if effect.get('operation') == 'aerial-movement-mode':
            continue
        if (effect.get('applicationMode') == 'adjudicate' or effect.get('operation') != 'modifier'
                or effect.get('statId') not in supported_stats):
            notes.append('Creature effect needs separate adjudication: ' + str(effect.get('id', effect.get('operation'))))
    resolver = CreatureOverlayResolver(core, effects, source_bonuses_by_stat)

    def total(stat, context=None):
        return resolver.total(stat, dict(attack_context, **(context or {})))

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
        policies = condition_policies(core)
        effective = {}
        for condition in sorted(expand_conditions(policies, condition_ids)):
            for stat, value in policies.get(condition, {}).get('operations', {}).get('effectiveScores', {}).items():
                if adjusted.get(stat) is not None:
                    adjusted[stat] = value
                    effective[stat] = value
        if effective:
            out['abilityScores'] = adjusted
            notes.append('Condition effective ability scores applied: ' + ', '.join(
                f'{stat} {value}' for stat, value in effective.items()) + '.')
        if applied:
            out['abilityScores'] = adjusted
            notes.append('Ability effect ' + ', '.join(f'{delta:+d} {stat}'
                                                       for stat, delta in applied.items())
                         + ' applied to the displayed scores.')
        if 'con' in applied or any(effect.get('statId') == 'max-hp' for effect, _ in effects):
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
    if 'pinned' in condition_ids:
        # This is situational; it is not a generic attack modifier.
        out['disarmDefenseModifier'] = modifier_total('disarm-defense', effects, attack_context)
    ac = sheet.get('armorClass')
    if isinstance(ac, dict):
        dex_delta = score_delta('dex')
        adjusted = dict(ac)
        adjusted['normal'] = adjusted['normal'] + dex_delta + total('ac') + total('natural-armor')
        adjusted['touch'] = adjusted['touch'] + dex_delta + total('ac', {'attackMode': 'touch'})
        adjusted['flatFooted'] = (adjusted['flatFooted']
                                  + (min(0, ability_mod(out['abilityScores']['dex']))
                                     - min(0, ability_mod(old_scores['dex'])) if dex_delta else 0)
                                  + total('ac', {'flags': ['denied-dex-to-ac']}) + total('natural-armor'))
        if adjusted != ac:
            out['armorClass'] = adjusted
            notes.append('AC modifiers and Dexterity changes folded into normal, touch and flat-footed AC.')
    initiative = sheet.get('initiative')
    if isinstance(initiative, int):
        delta = total('initiative') + score_delta('dex')
        if delta:
            out['initiative'] = initiative + delta
            notes.append('Initiative modifiers folded into the displayed initiative.')
    melee_delta, ranged_delta = score_delta('str'), score_delta('dex')
    attack_delta = total('attack')
    grapple_delta = total('attack', {'weaponId': GRAPPLE, 'sourceStatId': 'grapple'}) if isinstance(sheet.get('grappleBonus'), int) else 0
    attack_abilities = {} if source_attack_abilities is None else source_attack_abilities
    if not isinstance(attack_abilities, dict) or any(key not in core['mechanics']['naturalWeapons']['typesById']
            or value not in ('str', 'dex') for key, value in attack_abilities.items()):
        raise ValueError('sourceAttackAbilitiesById must map natural attack IDs to str or dex')
    feats = sheet.get('baseFields', {}).get('Feats')
    finesse = None if not feats else bool(re.search(r'\bweapon finesse\b', feats, re.I))

    def ability_adjustment(attack):
        if attack.get('attackMode') == 'ranged':
            return ranged_delta
        if sheet.get('role') == 'familiar' and old_scores and old_scores.get('str') is not None and old_scores.get('dex') is not None:
            return (max(ability_mod(out['abilityScores']['str']), ability_mod(out['abilityScores']['dex']))
                    - max(ability_mod(old_scores['str']), ability_mod(old_scores['dex'])))
        chosen = attack_abilities.get(attack.get('naturalAttackId'))
        if chosen:
            return score_delta(chosen)
        if finesse is False:
            return melee_delta
        if melee_delta == ranged_delta:
            return melee_delta
        return None

    if attack_delta or grapple_delta or melee_delta or ranged_delta:
        unknown_attack = False
        for field in ('naturalWeapons', 'pounceNaturalWeapons'):
            roster = sheet.get(field)
            if roster:
                adjusted_roster = []
                for attack in roster:
                    adjustment = ability_adjustment(attack)
                    if adjustment is None:
                        unknown_attack = True
                        adjustment = 0
                    if isinstance(attack.get('attackBonus'), int):
                        adjusted_roster.append(dict(attack, attackBonus=attack['attackBonus'] + attack_delta + adjustment))
                    else:
                        adjusted_roster.append(dict(attack))
                        unknown_attack = True
                out[field] = adjusted_roster
        routines = sheet.get('attackRoutines')
        if isinstance(routines, dict):
            updated = {}
            for field, text in routines.items():
                parsed = creature_roster('Full Attack\n' + text)
                matches = list(re.finditer(r'([+−–-]\d+)\s+(melee|ranged)\b', text, re.I))
                if len(parsed) != len(matches):
                    unknown_attack = True
                    # A generic attack overlay still applies; the source ability
                    # contribution to an unparsed routine is not guessed.
                    adjustments = [None] * len(matches)
                else:
                    adjustments = [ability_adjustment(attack) for attack in parsed]
                if any(value is None for value in adjustments):
                    unknown_attack = True
                iterator = iter(adjustments)
                updated[field] = re.sub(
                    r'([+−–-]\d+)\s+(melee|ranged)\b',
                    lambda match: f'{int(match[1].replace("−", "-").replace("–", "-")) + attack_delta + (next(iterator) or 0):+d} {match[2]}',
                    text, flags=re.I)
            out['attackRoutines'] = updated
        if isinstance(sheet.get('grappleBonus'), int):
            out['grappleBonus'] = sheet['grappleBonus'] + grapple_delta + melee_delta
        if unknown_attack:
            notes.append('Confirm the source attack ability and any unparsed routines before applying ability changes.')
        if melee_delta:
            notes.append('Strength-dependent natural attack damage changes require confirmation of the source damage breakdown.')
        notes.append('Attack modifiers and confirmed ability changes folded into attacks and grapple.')
    for field in ('landSpeedFt', 'climbSpeedFt', 'swimSpeedFt'):
        speed = sheet.get(field)
        if isinstance(speed, int):
            delta = total('speed:land') if field == 'landSpeedFt' else 0
            value = max(0, speed + delta)
            if 'immobile' in flags:
                value = 0
            elif 'half-speed' in flags:
                value = Fraction(value, 2)
                value = int(value) if value.denominator == 1 else float(value)
            if value != speed:
                out[field] = value
    if isinstance(sheet.get('flight'), dict) and 'speedFt' in sheet['flight']:
        flight = dict(sheet['flight'])
        if 'immobile' in flags:
            flight['speedFt'] = 0
        elif 'half-speed' in flags:
            flight['speedFt'] /= 2
            if flight['speedFt'].is_integer():
                flight['speedFt'] = int(flight['speedFt'])
        out['flight'] = flight
    if isinstance(sheet.get('speedsById'), dict):
        speeds = dict(sheet['speedsById'])
        for mode in ('land', 'climb', 'swim'):
            field = mode + 'SpeedFt'
            if field in out:
                speeds[mode] = out[field]
        if 'flight' in out:
            speeds['fly'] = dict(out['flight'])
        out['speedsById'] = speeds
    from .aerial_modes import project_aerial_modes
    from .effect_state import movement_speed
    aerial_context = dict(aerial_context or {})
    movement_effect = any(effect.get('operation') == 'movement-enhancement' for effect, _ in effects)
    air_walk_land = aerial_context.get('airWalkLandSpeedFt', out.get('landSpeedFt'))
    if movement_effect and 'airWalkLandSpeedFt' not in aerial_context:
        # A printed creature speed may already include an enhancement. Do not
        # silently assume it does not; a caller can confirm the final speed.
        air_walk_land = None
    natural_flight = out.get('flight')
    if natural_flight and movement_effect:
        natural_flight = dict(natural_flight, speedFt=aerial_context.get('naturalFlightSpeedFt'))
        if natural_flight['speedFt'] is None:
            notes.append('Confirm natural flight speed after Haste and creature source bonuses.')
    aerial_modes = project_aerial_modes(effects, core=core, land_speed=air_walk_land,
        natural_flight=natural_flight, armor_band=aerial_context.get('armorBand'),
        load_band=aerial_context.get('loadBand'), flags=flags,
        fly_bonus=lambda base: movement_speed(base, effects) - base, context=aerial_context)
    if aerial_modes:
        out['aerialModesById'] = aerial_modes
        if movement_effect and 'air-walk' in aerial_modes and air_walk_land is None:
            notes.append('Confirm Air Walk land speed after Haste and creature source bonuses.')
        if any(mode.get('needsReview') for mode in aerial_modes.values()):
            notes.append('Confirm aerial movement armor, load, and usability.')
    if 'denied-dex-to-ac' in flags:
        notes.append('Confirm loss of Dexterity to AC against the source AC breakdown.')
    pending = resolver.finish(supported_stats)
    if pending:
        out['pendingCreatureEffects'] = pending
        notes.append('Confirm source typed bonuses or unresolved effect amounts before applying pending creature effects.')
    if sheet.get('skillTotals') and (effects or condition_ids):
        notes.append('Creature skill totals do not include active overlays; review ability, skill and situational modifiers.')
    if notes:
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
    source_fields = stat_block(base.get('statBlockText') or base.get('raw', ''))
    source_feats, ambiguous_feats = source_improved_natural_attacks(
        source_fields.get('Feats'), base.get('naturalWeapons', ()),
        link.get('sourceImprovedNaturalAttackIds'))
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
        if 'saves' not in sheet and (saves := re.fullmatch(r'([+\u2013-]?\d+)\s*/\s*([+\u2013-]?\d+)\s*/\s*([+\u2013-]?\d+)', fields.get('Fort / Ref / Will', ''))):
            sheet['saves'] = dict(zip(('fort', 'ref', 'will'), map(_signed, saves.groups())))
        if combat := re.fullmatch(r'([+\u2013-]?\d+)\s*/\s*([+\u2013-]?\d+)', fields.get('Base Attack / Grapple', '')):
            sheet.update(baseAttackBonus=_signed(combat[1]), grappleBonus=_signed(combat[2]))
        sheet.update(hitDiceText=hd_text, featNames=base.get('featNames', []),
                     instanceId=link['instanceId'], definitionId=key, name=base['name'],
                     role='pack-animal' if role == 'pack-animal' else 'ordinary-mount',
                     maxHp=base.get('hitPoints', int(hp[1]) if hp else None),
                     carryingCapacity=base.get('carryingCapacity'), baseFields=fields,
                     statBlockText=text, source=base.get('statBlockSource', base['source']))
        if armor:
            sheet['armorClass'] = dict(zip(('normal', 'touch', 'flatFooted'), map(int, armor.groups())))
    if ordinary and any(choice.get('featId') == 'multiattack' for choice in link.get('featChoices', ())):
        sheet.setdefault('needsReview', []).append('Confirm and apply new Multiattack on this ordinary or special mount; source attacks are retained.')
    if paladin:
        profile_fields = {field: sheet.get(field) for field in
                          ('hitDiceText', 'maxHp', 'baseAttackBonus', 'grappleBonus', 'saves')}
        missing = sorted(field for field, value in profile_fields.items()
                         if value in (None, '', {}, ()))
        if missing and not base.get('paladinMountAdvancementNeedsReview'):
            raise ValueError(f'This alternative Paladin mount lacks a typed special-mount profile: {missing}')
        sheet = project_paladin_mount(core, history, link, dict(base, **profile_fields), sheet,
                                      after_level_loss=context.get('after_level_loss', False),
                                      source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
    # Some familiar/companion definitions have only a printed Speed line. Use
    # explicit movement modes from that line; do not invent a land speed from a
    # fly-only or swim-only number. Mount advancement may already change speed.
    speed_text = source_fields.get('Speed', '')
    if sheet.get('role') != 'special-mount':
        for mode, before, amount, after in re.findall(
                r'\b(Land|Swim|Climb|Fly)\s*(?:\(([^)]+)\)\s*)?(\d+)\s*ft\.?(?:\s*\(([^)]+)\))?',
                speed_text, re.I):
            mode = mode.lower()
            if mode == 'fly':
                maneuver = (before or after).strip().lower() or None
                sheet['flight'] = dict(speedFt=int(amount), maneuverability=maneuver)
            else:
                sheet[mode + 'SpeedFt'] = int(amount)
    if 'pounceNaturalWeapons' in base and ordinary:
        if sheet['role'] == 'ordinary-mount':
            sheet['naturalWeapons'] = project_natural(core, base['naturalWeapons'], link.get('featChoices', ()),
                                                       source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
        pounce = project_natural(core, base['pounceNaturalWeapons'], link.get('featChoices', ()),
                                 source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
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
    if 'sourceSkillChecksById' in link:
        if sheet.get('role') == 'familiar':
            raise ValueError('Use familiarSkillRanks and familiarSkillMiscBonuses for familiar skills')
        from .creature_skills import project_recorded_skills
        sheet['skillAdvancement'] = project_recorded_skills(core, sheet, base['abilityScores'],
                                                           link['sourceSkillChecksById'])
        sheet.setdefault('needsReview', []).append(
            'Skill advancement totals omit overlay effects and require feat, synergy and check-context review.')
    result = apply_active_conditions(sheet, core, active_effects=active_effects,
                                     condition_ids=condition_ids, source_bonuses_by_stat=link.get('sourceBonusesByStat'),
                                     source_attack_abilities=link.get('sourceAttackAbilitiesById'),
                                     attack_context=link.get('attackContext'),
                                     aerial_context=link.get('aerialContext'))
    # Uniform movement view; fly carries its maneuverability like the flight catalog.
    speeds = {'land': result['landSpeedFt']} if result.get('landSpeedFt') is not None else {}
    for field in ('climbSpeedFt', 'swimSpeedFt'):
        if field in result:
            speeds[field[:-7]] = result[field]
    if result.get('flight'):
        speeds['fly'] = dict(result['flight'])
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
        class_id = link.get('acquiredByClassId', 'wizard' if levels.get('wizard') else 'sorcerer')
        if class_id not in ('wizard', 'sorcerer'):
            raise ValueError('Invalid acquisition class for this advancement package')
        master_level = sum(levels.get(key, 0) for key in ('wizard', 'sorcerer')) + link.get('otherEligibleClassLevels', 0)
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
    source_feats, ambiguous_feats = source_improved_natural_attacks(
        fields.get('Feats'), base.get('naturalWeapons', ()),
        link.get('sourceImprovedNaturalAttackIds'))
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
        from .skill_rules import familiar_skills
        ranks = link.get('familiarSkillRanks')
        projected_skills = familiar_skills(core, scores, master_skill_ranks, ranks,
                                           link.get('familiarSkillMiscBonuses'))
        if projected_skills is None:
            review.append('Supply complete master and familiar rank allocations; printed skill totals are not rank allocations.')
        else:
            result['skillRankProjection'] = projected_skills
            result['skillTotals'] = {key: value['total'] for key, value in projected_skills.items()
                                     if value['total'] is not None}
            if any(value['total'] is None for value in projected_skills.values()):
                review.append('Confirm familiar non-rank skill modifiers before using totals.')
            review.append('Confirm that each skill is within the familiar\'s capabilities.')
        if improved:
            review.append('Confirm the improved familiar\'s base save bonuses when they differ from the standard familiar defaults.')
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
                                              link.get('bonusHdChoices', ()), definition=base, base_fields=fields,
                                              source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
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
        feat_text = fields.get('Feats')
        finesse = None if not feat_text else 'weapon finesse' in feat_text.casefold()
        source_attack_abilities = link.get('sourceAttackAbilitiesById', {})
        if source_attack_abilities is None:
            source_attack_abilities = {}
        if (not isinstance(source_attack_abilities, dict) or
                any(key not in core['mechanics']['naturalWeapons']['typesById'] or value not in ('str', 'dex')
                    for key, value in source_attack_abilities.items())):
            raise ValueError('sourceAttackAbilitiesById must map natural attack IDs to str or dex')
        uncertain_attack = [False]

        def update_attack(match, natural_id=None):
            raw, mode = match.groups()
            value = int(raw.replace('−', '-').replace('–', '-'))
            if mode.lower() == 'ranged':
                adjustment = dex_delta
            else:
                chosen = source_attack_abilities.get(natural_id)
                if chosen is None and finesse is False:
                    chosen = 'str'
                if familiar:
                    if chosen is not None:
                        adjustment = max(ability_mod(scores['str']), ability_mod(scores['dex'])) - old[chosen]
                    elif old['str'] == old['dex']:
                        adjustment = max(ability_mod(scores['str']), ability_mod(scores['dex'])) - old['str']
                    else:
                        adjustment = 0
                        uncertain_attack[0] = True
                elif chosen == 'dex':
                    adjustment = dex_delta
                elif chosen == 'str':
                    adjustment = strength_delta
                elif strength_delta == dex_delta:
                    adjustment = strength_delta
                else:
                    adjustment = 0
                    uncertain_attack[0] = True
            return f'{value + bab_delta + adjustment:+d} {mode}'

        routines = {}
        for field in ('Attack', 'Full Attack'):
            if field not in fields:
                continue
            text = fields[field]
            parsed = creature_roster('Full Attack\n' + text)
            matches = list(re.finditer(r'([+−–-]\d+)\s+(melee|ranged)\b', text, re.I))
            ids = [attack['naturalAttackId'] for attack in parsed] if len(parsed) == len(matches) else [None] * len(matches)
            iterator = iter(ids)
            routines[field] = re.sub(r'([+−–-]\d+)\s+(melee|ranged)\b',
                                     lambda match: update_attack(match, next(iterator)), text, flags=re.I)
        result['attackRoutines'] = routines
    routine = result.get('attackRoutines', {}).get('Full Attack')
    roster = creature_roster('Full Attack\n' + routine) if routine else base.get('naturalWeapons', ())
    pounce = base.get('pounceNaturalWeapons', ())
    if pounce and 'Full Attack' in fields and 'baseAttackBonus' in result and bab_grapple:
        pounce = [dict(entry, attackBonus=int(update_attack(re.fullmatch(
            r'([+−–-]\d+) (melee)', f"{entry['attackBonus']:+d} melee"), entry['naturalAttackId']).split()[0])) for entry in pounce]
    if bab_grapple and 'baseAttackBonus' in result and uncertain_attack[0]:
        review.append('Confirm the source attack ability for Weapon Finesse, missing feats or unparsed attacks.')
    result['pounceNaturalWeapons'] = project_natural(core, pounce, link.get('featChoices', ()),
                                                   source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
    feat_choices = [*link.get('featChoices', ()), *result.get('bonusHdAdvancement', {}).get('activeFeatChoices', ())]
    multiattack = result.get('companionFeatures', {}).get('multiattack')
    selected_multiattack = any(choice['featId'] == 'multiattack' for choice in feat_choices)
    source_feat_text = fields.get('Feats')
    source_multiattack = bool(source_feat_text and re.search(r'\bmultiattack\b', source_feat_text, re.I))
    feat_rules = core['feats']['byId']['multiattack']['monsterEffects']
    if multiattack:
        minimum_attacks = core['feats']['byId']['multiattack']['prerequisites']['allOf'][0]['minimum']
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
                    review.append('Confirm the primary natural weapon for the companion\'s extra attack.')
            elif not source_multiattack and not selected_multiattack:
                result['companionBonusFeatIds'] = [multiattack['featId']]
        else:
            review.append('Confirm the routine\'s primary and secondary attacks for Multiattack.')

    # Source attacks already contain source feats. Never infer which entries
    # are secondary from their numerical bonus: different attacks may have
    # different ability or weapon modifiers. The caller must confirm roles.
    gained_multiattack = selected_multiattack or bool(result.get('companionBonusFeatIds'))
    if gained_multiattack and not source_multiattack:
        secondary = link.get('sourceSecondaryNaturalAttackIds')
        penalty = link.get('sourceSecondaryNaturalAttackPenalty')
        if secondary is None or not source_feat_text or penalty != feat_rules['ordinarySecondaryNaturalAttackPenalty'] or type(penalty) is not int:
            review.append('Confirm source feats, secondary natural attacks and their ordinary penalty before applying new Multiattack.')
        else:
            roster_ids = {attack['naturalAttackId'] for attack in roster}
            if (not isinstance(secondary, list) or any(not isinstance(key, str) for key in secondary)
                    or len(set(secondary)) != len(secondary) or any(key not in roster_ids for key in secondary)):
                raise ValueError('sourceSecondaryNaturalAttackIds must be unique natural attack IDs in the routine')
            delta = feat_rules['secondaryNaturalAttackPenalty'] - feat_rules['ordinarySecondaryNaturalAttackPenalty']
            roster = [dict(attack, attackBonus=attack['attackBonus'] + delta)
                      if attack['naturalAttackId'] in secondary else attack for attack in roster]
    if link.get('confirmedPounce'):
        roster = [*roster, *pounce]
    result['naturalWeapons'] = project_natural(core, roster, feat_choices,
                                              source_attack_feats=source_feats, source_feats_ambiguous=ambiguous_feats)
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
