"""Compose an actor's size, build, equipped gear and active effects into sheet totals."""
from functools import partial
from fractions import Fraction

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

from .reputation import reputation_plan
from . import variant_kit
from .tactical_speed import reduced_speed
from .aerial_modes import project_aerial_modes
from .condition_rules import condition_policies, condition_state, expand_conditions
from .companion_sheet import apply_active_conditions, project_creature, stat_block
from .creature_roles import resolve_creature_option
from .animal_companions import animal_companion_feature, is_animal_companion_link
from .mounted import project_mount
from .paladin_mount import mount_service
from .item_custody import inventory_for
from .composed_items import effective_item_core
from .item_combat import weapon_properties
from .item_skill_tools import project_tool_check
from .item_weapon_rules import weapon_ability_damage
from .vehicle_load import _nonnegative, evaluate_vehicle_load, validate_vehicle_assignments
from .animal_training import work_command
from .rule_dialogues import driven_work_dialogue
from .alignment import weapon_alignment_tags
from .damage_reduction import project_damage_reduction
from .creature_size import armor_fit, carrying_limits, equipment_size, size_adjusted_abilities, size_profile, weapon_fit
from .class_abilities import (class_sheet_modifiers, class_weapon_proficiencies, racial_sheet_modifiers, rage_blocked_skill_ids, situational_rows)
from .languages import known_languages
from .feat_grants import critical_profile, feat_effects, weapon_proficiency_grants
from .skill_rules import skill_definition, synergies, domain_bonus_feats
from .spell_components import divine_focus_profile
from .spell_focus import focus_grants as focus_grants_for_sheet, school_choices
from .weapon_focus import GRAPPLE, RAY, known_spell_entries, weapon_focus_choices, weapon_focus_grants
from .familiar_spell import familiar_spell_choices, familiar_spell_grants
from .equipment_slots import allocate_slots, fighting_feats, grip_adjustment, two_weapon_routine
from .attack_trades import finesse_applies
from .damage_types import equipment_attack_damage
from .locked_gauntlet import ITEM_ID as LOCKED_GAUNTLET_ID, project_gauntlets
from .natural_weapons import (attach_sheet_numbers, form_pounce_roster, form_roster, owned_types,
                              project as project_natural, selection_ids, source_improved_natural_attacks)
from .negative_levels import summarize_negative_levels, weapon_negative_levels
from .sheet_effects import (damage_reduction_rows, energy_resistance_totals, equipment_enhancement_total,
                            equipment_keen_instances, modifier_total, natural_enhancement_grants,
                            resolve_amount, spell_resistance_total, typed_effects)




SHEET_INPUT_KEYS = (
    'equipment', 'active_effects', 'condition_ids', 'negative_levels', 'alignment_id',
    'carried_weight_lb', 'attack_context', 'skill_ranks', 'damage_reduction_grants',
    'companion_links', 'master_max_hp', 'feat_ids', 'ranger_combat_style',
    'double_weapon_instance_id', 'feat_choices', 'known_spell_levels',
    'verified_material_cost_gp', 'weapon_proficiencies', 'turning_pool_ids',
    'deafness_adapted', 'holy_weapon_id', 'after_level_loss', 'natural_attacks',
    'active_natural_form_id', 'available_natural_form_ids', 'natural_forms_by_id',
    'confirmed_pounce', 'mount_link', 'draft_links', 'animal_companion_state',
    'paladin_mount_state', 'game_seconds', 'day_id', 'fallen_class_ids',
    'inventory_state', 'actor_id', 'skill_tool_uses',
    'natural_speeds', 'fly_maneuverability', 'domains', 'natural_form_source_attack_feats', 'aerial_context',
    'bonus_languages', 'literacy_purchased', 'raging', 'bardic_song', 'defensive_stance',
    'max_hp', 'temporary_hp', 'trait_picks', 'flaw_ids',
    'campaign_variants', 'reputation_deeds', 'reputation_columns', 'ability_damage',
)
DEFAULT_SHEET_INPUTS = dict(equipment=(), active_effects=(), condition_ids=(),
                            negative_levels=(), alignment_id=None, carried_weight_lb=None,
                            attack_context=None, skill_ranks=None, damage_reduction_grants=(),
                            companion_links=(), master_max_hp=None, feat_ids=(),
                            ranger_combat_style=None, double_weapon_instance_id=None,
                            feat_choices=(), known_spell_levels=None,
                            verified_material_cost_gp=None, weapon_proficiencies=(),
                            turning_pool_ids=(), deafness_adapted=False, holy_weapon_id=None,
                            after_level_loss=False, natural_attacks=(),
                            active_natural_form_id=None, available_natural_form_ids=(),
                            natural_forms_by_id=None, confirmed_pounce=False, mount_link=None,
                            draft_links=(), animal_companion_state=None,
                            paladin_mount_state=None, game_seconds=0, day_id=0,
                            fallen_class_ids=(), inventory_state=None, actor_id=None,
                            skill_tool_uses=None, natural_speeds=None, fly_maneuverability=None, domains=(),
                            natural_form_source_attack_feats=None, aerial_context=None,
                            bonus_languages=(), literacy_purchased=False, raging=False, bardic_song=None,
                            defensive_stance=False, max_hp=None, temporary_hp=0,
                            trait_picks=(), flaw_ids=(), campaign_variants=(),
                            reputation_deeds=0, reputation_columns=None, ability_damage=None)


def wearer_gate_matches(core, history, gate, race_id):
    """Wearer gates on itemGrants: the belt's numbers need a non-dwarf wearer
    and the robe's an arcane tradition. The race gate reads the sheet's race;
    the tradition gate reads the spellcasting kinds of the wearer's classes
    (progression classes carry spellcasting.kind). An absent gate always
    matches."""
    if not gate:
        return True
    if 'notRaceId' in gate and race_id == gate['notRaceId']:
        return False
    if 'casterTradition' in gate:
        classes = {entry['id']: entry for entry in core['progression']['classes']}
        if not any((classes.get(class_id) or {}).get('spellcasting', {}).get('kind') == gate['casterTradition']
                   for class_id in (history.get('classLevels') or {})):
            return False
    return True


def sheet_inputs(**kwargs):
    """Build a validated sheet-input record; unknown keys fail closed on typos."""
    unknown = sorted(set(kwargs) - set(SHEET_INPUT_KEYS))
    if unknown:
        raise ValueError(f'Unknown sheet inputs: {unknown}')
    return {**DEFAULT_SHEET_INPUTS, **kwargs}


def derive_sheet(core, history, race_id, scores, *, inputs=None, **options):
    """Derive a basic humanoid sheet, without mutating inventory or build history.

    Inputs come through sheet_inputs: pass a validated `inputs` record, plain
    keyword options (validated here), or both — explicit options win. New sheet
    features extend SHEET_INPUT_KEYS instead of the call signature.

    Scores already include racial adjustments; equipped item instances supply
    instanceId, itemId, sizeId and, where relevant, proficiency, fit and held state.
    Weapon and armor proficiency derive from the recorded classes: categories expand
    to item IDs, and specific prose names resolve through the class's own source
    text, parenthetical qualifiers included; extra weapon_proficiencies item IDs
    merge in for special cases.
    The caller supplies recursively aggregated listed item weights, not vehicle cargo.
    The sheet adjusts fitted replacement gauntlets against those listed weights.
    """
    merged = sheet_inputs(**{**(inputs or {}), **options})
    if max_hp := merged['max_hp']:
        if type(max_hp) is not int or max_hp < 1:
            raise ValueError('max_hp must be a positive integer')
    if type(merged['temporary_hp']) is not int or merged['temporary_hp'] < 0:
        raise ValueError('temporary_hp must be a nonnegative integer')
    if merged['alignment_id'] is not None:
        merged['alignment_id'] = str(merged['alignment_id']).upper()
        if merged['alignment_id'] not in core['mechanics']['alignmentsById']:
            raise ValueError(f'Unknown alignment: {merged["alignment_id"]}')
    (equipment, active_effects, condition_ids, negative_levels, alignment_id, carried_weight_lb,
     attack_context, skill_ranks, damage_reduction_grants, companion_links, master_max_hp,
     feat_ids, ranger_combat_style, double_weapon_instance_id, feat_choices, known_spell_levels,
     verified_material_cost_gp, weapon_proficiencies, turning_pool_ids, deafness_adapted,
     holy_weapon_id, after_level_loss, natural_attacks, active_natural_form_id,
     available_natural_form_ids, natural_forms_by_id, confirmed_pounce, mount_link, draft_links,
     animal_companion_state, paladin_mount_state, game_seconds, day_id, fallen_class_ids,
     inventory_state, actor_id, skill_tool_uses, natural_speeds,
     fly_maneuverability, domains, natural_form_source_attack_feats, aerial_context,
     bonus_languages, literacy_purchased, raging, bardic_song, defensive_stance, max_hp,
     temporary_hp, trait_picks, flaw_ids, campaign_variants, reputation_deeds,
     reputation_columns, ability_damage) = (merged[key] for key in SHEET_INPUT_KEYS)

    companion_links = tuple(companion_links)
    feat_ids, feat_choices = tuple(feat_ids), tuple(feat_choices)
    trait_picks, flaw_ids = tuple(trait_picks), tuple(flaw_ids)
    # Fail closed on typos: every owned feat must exist in the bake, a
    # variant-gated feat (variantId) requires its campaign variant on, and the
    # variant tokens themselves must be registered in
    # characterOptions.variantsById.
    variants = set(campaign_variants)
    unknown_variants = sorted(variants - set(core['characterOptions']['variantsById']))
    if unknown_variants:
        raise ValueError(f'Unknown campaign variants: {unknown_variants}')
    by_id = core['feats']['byId']
    for owned in (*feat_ids, *(choice.get('featId') for choice in feat_choices if choice.get('featId'))):
        record = by_id.get(owned)
        if record is None:
            raise ValueError(f'Unknown feat: {owned}')
        gate = record.get('variantId')
        if gate and gate not in variants:
            raise ValueError(f'The {owned} feat requires the {gate} campaign variant')
    bonus_types = core['mechanics']['bonusTypesById']
    bonus_total = partial(modifier_total, bonus_types=bonus_types)
    race = next(r['effective'] for r in core['progression']['races'] if r['id'] == race_id)
    condition_ids = tuple(condition_ids)
    flags, conditions, review = condition_state(core, condition_ids, deafness_adapted=deafness_adapted)
    inventory_view = None
    if inventory_state is not None:
        if not actor_id or equipment or carried_weight_lb is not None:
            raise ValueError('Ledger-backed sheets require actor_id and no separate equipment or carried weight')
        inventory_view = inventory_for(core, inventory_state, actor_id)
        equipment = inventory_view['equipment']
        carried_weight_lb = inventory_view['carriedWeightLb']
        if carried_weight_lb is None:
            review.append('inventory-weight-unknown')
    equipment = list(equipment)
    secured_weapons = {e.get('securedWeaponInstanceId') for e in equipment
                       if e['itemId'] == LOCKED_GAUNTLET_ID}
    dropped = [item['instanceId'] for item in equipment if item.get('held') and 'drop-held' in flags
               and item['instanceId'] not in secured_weapons]
    if 'drop-held' in flags and secured_weapons - {None}:
        review.append('adjudicate-drop-secured-weapon')
    equipped = [item for item in equipment if item['instanceId'] not in dropped]
    effects = list(active_effects)
    if inventory_state is not None:
        resolved_items = effective_item_core(core, inventory_state)['inventory']['itemsById']
        grant_instances = [(instance_id, inventory_state['itemsByInstanceId'][instance_id])
                           for instance_id in inventory_view['carriedInstanceIds']]
    else:
        # Direct-equipment sheets resolve the same catalogue grants; outside the
        # ledger there is no carried-but-unequipped set, so the equipped entries
        # are the carried set.
        resolved_items = core['inventory']['itemsById']
        grant_instances = [(entry['instanceId'], entry) for entry in equipped]
    worn = {entry['instanceId']: entry for entry in equipped}
    for instance_id, instance in grant_instances:
        if instance_id in dropped:
            continue
        if instance.get('state', {}).get('consumed'):
            # A consumed instance is spent: it keeps its catalogue record but
            # grants nothing further.
            continue
        item = resolved_items[instance['itemId']]
        entry = worn.get(instance_id, {})
        for grant in item.get('itemGrants', ()):
            if grant['scope'] == 'worn' and entry.get('slotId') not in item.get('allowedSlotIds', ()):
                continue
            if grant['scope'] not in ('worn', 'possessed'):
                continue
            if any(entry.get(key) != value for key, value in grant.get('requiresAssignment', {}).items()):
                continue
            if not wearer_gate_matches(core, history, grant.get('wearerGate'), race_id):
                continue
            effects.append((grant['modifier'], {'itemInstanceId': instance_id}))
    paladin_service = None
    if paladin_mount_state is not None:
        paladin_service = mount_service(core, history, paladin_mount_state, game_seconds=game_seconds,
                                        day_id=day_id, fallen='paladin' in fallen_class_ids
                                        or alignment_id not in (None, 'LG'))
        if paladin_service['deathPenalty']:
            effects.extend((dict(id='paladin-mount-death:' + stat, operation='modifier', statId=stat,
                                 amount=paladin_service['deathPenalty'], bonusType='untyped'), {})
                           for stat in ('attack', 'weapon-damage'))
    # A recorded link is not a proximity assertion. Validate the familiar
    # through its normal acquisition projection before granting any benefits.
    familiar_rows, familiar_picks, familiar_hp_bonus, familiar_benefits = [], [], 0, []
    familiar_links = []
    for link in companion_links:
        option = link.get('acquisitionOptionId', link['definitionId'])
        base, improved = resolve_creature_option(core, option)
        if ((improved or base.get('role') == 'familiar') and not link.get('purchaseItemId')
                and link.get('acquisition') != 'ordinary' and link.get('acquiredByClassId') != 'paladin'):
            projected = project_creature(core, history, link, master_max_hp=master_max_hp,
                                         master_skill_ranks=skill_ranks, after_level_loss=after_level_loss)
            if not projected.get('advancementInactive'):
                familiar_links.append((link, base))
    if len(familiar_links) > 1:
        raise ValueError('Only one familiar can be active at a time')
    if familiar_links:
        link, base = familiar_links[0]
        context_familiar = link.get('masterContext') or {}
        if not isinstance(context_familiar, dict):
            raise ValueError('Familiar masterContext must be a mapping')
        within = context_familiar.get('withinArmReach')
        light = context_familiar.get('illumination')
        near = context_familiar.get('withinOneMile')
        if near is not None and type(near) is not bool:
            raise ValueError('withinOneMile must be a confirmed boolean')
        if within is not None and type(within) is not bool:
            raise ValueError('withinArmReach must be a confirmed boolean')
        if within is True and near is False:
            raise ValueError('A familiar within arm\'s reach must also be within one mile')
        if within is True:
            near = True
        elif near is False:
            within = False
        if light not in (None, 'bright', 'shadows', 'other'):
            raise ValueError('Familiar illumination must be bright, shadows, or other')
        alertness_rule = core['companions']['familiarAlertness']
        familiar_benefits.append(dict(definitionId=base['id'], featId=alertness_rule['featId'],
                                      condition="familiar within arm's reach", active=within, source=alertness_rule['source']))
        if within is True:
            familiar_picks.append(dict(featId='alertness', source='familiar:alertness', granted=True))
        elif within is None and 'alertness' not in feat_ids and not any(p['featId'] == 'alertness' for p in feat_choices):
            familiar_rows.append(dict(sourceId='familiar:alertness', stat='listen and spot', amount=2,
                                      condition="familiar within arm's reach", bonusType=None,
                                      source=alertness_rule['source']))
        rule = core['companions']['familiarMasterBonusesById'].get(base['id'])
        if rule:
            condition = rule.get('condition')
            required_light = {'in bright light': 'bright', 'in shadows': 'shadows'}.get(condition)
            light_applies = None if condition and light is None else not condition or light == required_light
            applies = False if near is False or light_applies is False else None if near is None or light_applies is None else True
            familiar_benefits.append(dict(definitionId=base['id'], **rule, active=applies, rangeSource=core['companions']['familiarMasterRange']['source']))
            if applies and rule['statId'] == 'max-hp':
                familiar_hp_bonus += rule['amount']
            elif applies:
                effects.append((dict(id='familiar:' + base['id'], operation='modifier',
                                     statId=rule['statId'], amount=rule['amount'], bonusType=None,
                                     stacking='once-per-effect', source=rule['source']), {}))
            elif applies is None:
                pending_conditions = []
                if near is None:
                    pending_conditions.append('familiar within one mile')
                if condition and light is None:
                    pending_conditions.append(condition)
                familiar_rows.append(dict(sourceId='familiar:' + base['id'], stat=rule['statId'],
                                          amount=rule['amount'], bonusType=None, condition=' and '.join(pending_conditions),
                                          source=rule['source']))
    domains = tuple(domains)
    known_domains = {row['id'] for row in core['magic']['domains']}
    if len(domains) != len(set(domains)) or any(key not in known_domains for key in domains):
        raise ValueError('Unknown or repeated cleric domain')
    active_domains = set(domains) if history.get('classLevels', {}).get('cleric', 0) and 'cleric' not in fallen_class_ids else set()
    feat_ids = set(feat_ids)
    feat_choices = [pick for pick in feat_choices if not str(pick.get('source', '')).startswith('domain:')
                    or pick['source'].removeprefix('domain:') in active_domains]
    owned_domain_sources = {pick.get('source') for pick in feat_choices}
    feat_choices.extend(pick for pick in domain_bonus_feats(core, sorted(active_domains))
                        if pick['source'] not in owned_domain_sources)
    for domain in core['magic']['domains']:
        if domain['id'] in active_domains:
            for bonus in domain.get('skillRules', {}).get('skillModifiers', ()):
                effects.append((dict(id='domain:' + domain['id'] + ':' + bonus['skillId'], operation='modifier',
                                     statId='skill:' + bonus['skillId'], amount=bonus['amount'],
                                     bonusType=bonus['bonusType'], stacking='highest-same-type'), {}))
    if familiar_picks and 'alertness' not in feat_ids and not any(p['featId'] == 'alertness' for p in feat_choices):
        feat_choices.extend(familiar_picks)
    picked_ids = {pick['featId'] for pick in feat_choices}
    feat_choices.extend(dict(featId=key) for key in set(feat_ids) - picked_ids)
    weapon_proficiencies = set(weapon_proficiencies) | weapon_proficiency_grants(core, feat_choices)
    weapon_proficiencies |= class_weapon_proficiencies(core, history.get('classLevels', {}), race_id=race_id)
    skill_feat_ids = {key for key, entries in core['effects']['featEffectsByFeatId'].items()
                      if any(row.get('statId', '').startswith('skill:') for row in entries)}
    effects.extend(feat_effects(core, feat_choices, skill_feat_ids | {'skill-focus', 'toughness', 'extra-turning'}))
    # Traits and flaws (the owner's optional variant) ride the same baked-row
    # pattern: owned ids fetch their rows; a trait pick's choices carry the
    # $-requires substitutions (Illiterate's one skill, Specialized's choice).
    # The catalog's conditional-bonus rows ride along and never auto-apply —
    # their application mode fails closed to adjudication, per the convention.
    effects.extend((effect, pick.get('choices', {}))
                   for pick in trait_picks
                   for effect in core['effects']['traitEffectsByTraitId'].get(pick['traitId'], ()))
    effects.extend((effect, {}) for flaw_id in flaw_ids
                   for effect in core['effects']['flawEffectsByFlawId'].get(flaw_id, ()))
    # Item-granted feats (the dark blue rhomboid's Alertness) ride the same
    # feat-effect catalog rows a chosen feat would, with no choices to gate
    # them; the sheet also lists the ids so the caller sees the grant.
    granted_feat_ids = {effect['featId'] for effect, _, _ in typed_effects(effects, 'feat-grant')}
    if granted_feat_ids:
        effects.extend(feat_effects(core, [dict(featId=key, choices={}) for key in sorted(granted_feat_ids)],
                                    granted_feat_ids))
    # Level-only class-ability numbers land before ability computation so boosts
    # (dragon-disciple Strength/Constitution/Intelligence) raise the derived scores.
    # An active rage's untyped ability bonuses ride the same path.
    for effect in class_sheet_modifiers(core, history.get('classLevels', {}),
                                        fallen_class_ids=fallen_class_ids,
                                        alignment_id=alignment_id, raging=raging,
                                        bardic_song=bardic_song,
                                        defensive_stance=defensive_stance)[0]:
        if (effect.get('statId') or '').startswith('ability:'):
            effects.append((effect, {}))
    choices_by_feat = {}
    for pick in feat_choices:
        choices_by_feat.setdefault(pick['featId'], set()).add(pick.get('choices', {}).get('weaponId'))
    focus_grants = weapon_focus_grants(core, feat_choices)
    weapon_feat_effects = [(effect, {'weaponId': grant['weaponId']}) for grant in focus_grants
                           for effect in core['effects']['featEffectsByFeatId'][grant['featId']]]
    effects.extend(weapon_feat_effects)
    profile = size_profile(core, race_id, active_effects=effects)
    effects.extend((e, {}) for e in [*profile['modifiers'].values(), *conditions])
    def item_alignment_properties(entry, item):
        return sorted(set(entry.get('alignmentPropertyIds', ())) | {
            row['alignmentPropertyId'] for row in item.get('combatProfiles', ()) if 'alignmentPropertyId' in row})

    wielded = {}
    for entry in equipped:
        if entry.get('held', bool(entry.get('hand') or entry.get('gripHands'))):
            tags = item_alignment_properties(entry, resolved_items[entry['itemId']])
            if tags:
                wielded[entry['instanceId']] = tags
    if wielded and alignment_id is None:
        raise ValueError('Alignment is required to evaluate a wielded aligned weapon')
    levels = list(negative_levels) + (weapon_negative_levels(core, alignment_id, wielded) if wielded else [])
    drain = summarize_negative_levels(core['mechanics']['negativeLevels'], levels, history['characterLevel'])
    effects.extend((effect, {}) for effect in drain['modifiers'])
    skill_ids = {skill['name'].casefold(): skill['id'] for skill in core['skills']['skills']}
    for i, rule in enumerate(race['skillBonuses']):
        if rule['sizeModifier'] or rule['bonusType'] == 'size':
            continue
        if rule.get('qualifier') or any(name.casefold() not in skill_ids for name in rule['skills']):
            review.append('conditional-racial-skill-bonus')
            continue
        for name in rule['skills']:
            effects.append((dict(id=f'racial-skill:{i}:{name}', operation='modifier',
                                 statId='skill:' + skill_ids[name.casefold()], amount=rule['amount'],
                                 bonusType=rule['bonusType'], stacking='highest-same-type'), {}))
    adjusted = size_adjusted_abilities(profile, scores)
    # Ability damage is lost score points (CONDITIONS.txt "Ability Damaged"): the
    # damage ledger reduces the score itself before bonuses and penalties apply.
    damage = merged['ability_damage'] or {}
    if damage:
        unknown = sorted(set(damage) - set(adjusted))
        if unknown:
            raise ValueError(f'Unknown abilities in ability damage: {unknown}')
        for key, points in damage.items():
            if type(points) is not int or isinstance(points, bool) or points < 0:
                raise ValueError('Ability damage points must be nonnegative integers')
        adjusted = {key: (None if value is None else value - damage.get(key, 0))
                    for key, value in adjusted.items()}
    abilities = {key: None if value is None else value + bonus_total('ability:' + key, effects) for key, value in adjusted.items()}
    # Score floors from penalty effects (e.g. ray of enfeeblement: the subject's
    # Strength score cannot drop below 1). A floor rides its own penalty row and
    # clamps the final score only while that penalty is active; conditions that
    # force an effective score below it still win afterwards.
    floors = {}
    for effect, params in effects:
        floor = effect.get('floorScore')
        stat_id = effect.get('statId') or ''
        if floor is None or not stat_id.startswith('ability:'):
            continue
        amount = effect.get('amount')
        if isinstance(amount, dict):
            amount = resolve_amount(amount, params)
        if isinstance(amount, (int, float)) and not isinstance(amount, bool) and amount < 0:
            key = stat_id.partition(':')[2]
            floors[key] = floor if key not in floors else min(floors[key], floor)
    for key, floor in floors.items():
        if abilities.get(key) is not None and abilities[key] < floor:
            abilities[key] = floor
    # Effective scores never fall below 0: the corpus frames its lowest states at
    # Strength/Charisma/... 0 (CONDITIONS.txt), and Strength 0 already derives
    # zero carrying limits below. Per-effect floors (Ray of Enfeeblement's
    # minimum 1) sit above this bound.
    abilities = {key: (0 if value is not None and value < 0 else value) for key, value in abilities.items()}
    policies = condition_policies(core)
    active_conditions = expand_conditions(policies, condition_ids)
    for key in sorted(active_conditions):
        for ability, score in policies.get(key, {}).get('operations', {}).get('effectiveScores', {}).items():
            if abilities[ability] is not None:
                abilities[ability] = score
    nonability = core['mechanics']['abilityScoreNonability']
    ability_mod = {key: nonability['modifier'] if value is None else ability_modifier(value)
                   for key, value in abilities.items()}
    limits = (None if abilities['str'] is None else
              dict(lightLb=0, mediumLb=0, heavyLb=0) if abilities['str'] == 0 else
              carrying_limits(core, abilities['str'], profile['sizeId']))
    load_band = None
    load_rules = core['inventory']['encumbranceByBand']
    caps = []
    armor_check = 0
    shield_check_penalty = 0
    nonproficient_check = 0
    armor_proficiencies = set()
    shield_proficient = tower_proficient = False
    classes = {c['id']: c for c in core['progression']['classes']}
    for cid in history.get('classLevels', {}):
        cls = classes[cid]
        while cls.get('extends'):
            cls = classes[cls['extends']]
        prof = (cls.get('proficiencies') or {}).get('armor') or {}
        armor_proficiencies.update(prof.get('categories') or ())
        shield_proficient |= bool(prof.get('shields'))
        tower_proficient |= bool(prof.get('towerShields'))
    owned_feats = {pick['featId'] for pick in feat_choices}
    armor_proficiencies.update(band for band in ('light', 'medium', 'heavy')
                               if 'armor-proficiency-' + band in owned_feats)
    shield_proficient |= 'shield-proficiency' in owned_feats
    tower_proficient |= 'tower-shield-proficiency' in owned_feats
    base_speed = race['speed']['landFeet']
    speed_candidates = [base_speed] if base_speed is not None else []
    speed_reduction_tables = []
    dwarf_style = {(kind, band) for rule in race['speed']['exceptions'] for kind in ('load', 'armor')
                   for band in rule.get(kind, [])}
    fits = []
    items = resolved_items
    equipment_core = dict(core, inventory=dict(core['inventory'], itemsById=items))
    slots = allocate_slots(equipment_core, equipped)
    context = dict(attack_context or {})
    if 'pinned' in active_conditions and ('attackerIsPinner' not in context or 'incomingAttackKind' not in context):
        review.append('pinned-defense-requires-attacker-context')
    feat_ids = set(feat_ids)
    weapons = []
    worn_armor = []
    worn_equipment = []
    weapon_rules = core['inventory']['weaponSheetRules']
    def physical_item_state(entry):
        return (inventory_state or {}).get('itemsByInstanceId', {}).get(entry['instanceId'], {}).get('state', {})
    item_dr = []
    item_defenses = dict(energyResistance={}, fortificationPercent=0, spellResistance=0,
                         deflectionVsRangedAc=0, sources=[])
    for entry in equipped:
        item = items[entry['itemId']]
        if item['kind'] not in ('weapon', 'armor', 'shield'):
            continue
        manufactured = entry.get('sizeId', 'medium')
        current = equipment_size(core, profile, manufactured, affected_by_size_change=entry.get('resizedBySpell', False))
        if item['kind'] == 'weapon':
            weapons.append((entry, item, current))
            continue
        base_armor_id = item.get('baseItemId', item['id'])
        fit = armor_fit(core, dict(item, id=base_armor_id), profile['sizeId'], manufactured, armor_shape=entry.get('shape', 'humanoid'),
                        wearer_shape=entry.get('wearerShape', 'humanoid'), fitted_for_wearer=entry.get('fitted'),
                        effective_armor_size=current)
        fits.append(dict(instanceId=entry['instanceId'], fits=fit['fits']))
        if not fit['fits']:
            continue
        armor_penalty = item['armorCheckPenalty'] or 0
        if not item.get('masterwork') and physical_item_state(entry).get('masterwork', entry.get('masterwork')) is True:
            armor_penalty = min(0, armor_penalty + weapon_rules['masterwork']['armorCheckImprovement'])
        band = item.get('effectiveArmorBand', item['category'].lower().split()[0])
        proficient = entry.get('proficient')
        if proficient is None:
            proficient = (band in armor_proficiencies if item['kind'] == 'armor' else
                          tower_proficient if base_armor_id == 'armor:shield-tower' else shield_proficient)
        if not proficient:
            nonproficient_check += armor_penalty
            effects.append((dict(id='armor-nonproficiency:' + entry['instanceId'], operation='modifier',
                                 statId='attack', amount=armor_penalty, bonusType=None, stacking='sum'), {}))
        worn_equipment.append(dict(instanceId=entry['instanceId'], itemId=item['id'], kind=item['kind'],
                                   armorCheckPenalty=armor_penalty, maxDexBonus=item['maxDexBonus'],
                                   arcaneSpellFailurePercent=item['arcaneSpellFailurePercent'],
                                   effectiveArmorBand=item.get('effectiveArmorBand', item['category'].lower().split()[0]),
                                   nonmetalArmor=item.get('nonmetalArmor', False)))
        if item['kind'] == 'armor':
            worn_armor.append(item)
        bash_id = entry.get('bashWeaponId') if item['kind'] == 'shield' else None
        if bash_id is not None:
            if entry.get('hand') is None:
                raise ValueError('Assign a hand to the shield before projecting a bash')
            damage = equipment_attack_damage(core, base_armor_id, bash_id, addition_ids=entry.get('additionIds', ()))
            bash = dict(items[bash_id], physicalDamage=damage)
            del bash['attackProfile']  # The equipped host has already been validated.
            slots['gripByInstance'][entry['instanceId']] = (entry['hand'],)
            weapons.append((entry, bash, current))
        suppress_shield = item['kind'] == 'shield' and (
            base_armor_id == 'armor:buckler' and entry['instanceId'] in context.get('bucklerArmUsedInstanceIds', ()) or
            bash_id is not None and entry['instanceId'] in context.get('shieldBashUsedInstanceIds', ())
            and 'improved-shield-bash' not in feat_ids)
        traits = item.get('combatProfiles', ())
        for trait in traits:
            item_defenses['sources'].append(dict(instanceId=entry['instanceId'], propertyId=trait['propertyId']))
            for energy, amount in trait.get('energyResistance', {}).items():
                ratings = item_defenses['energyResistance']
                ratings[energy] = max(ratings.get(energy, 0), amount)
            for field in ('fortificationPercent', 'spellResistance'):
                item_defenses[field] = max(item_defenses[field], trait.get(field, 0))
            if catch := trait.get('deflectionBonusVsRangedAc'):
                # Arrow catching rides a command-word toggle: an explicit
                # deactivation on the instance silences the bonus.
                powers = physical_item_state(entry).get('commandWordPowersById', {})
                if powers.get(trait['propertyId'], {}).get('active', trait.get('initiallyActive', True)):
                    item_defenses['deflectionVsRangedAc'] = max(item_defenses.get('deflectionVsRangedAc', 0), catch)
            if 'damageReduction' in trait:
                item_dr.append(dict(trait['damageReduction'], sourceId=entry['instanceId'], source=trait['source']))
            if skill := trait.get('skillBonus'):
                effects.append((dict(id=trait['propertyId'], operation='modifier', statId='skill:' + skill['skillId'],
                                     amount=skill['amount'], bonusType=skill['bonusType'], stacking='highest-same-type'), {}))
        if not suppress_shield:
            # A spell-raised enhancement (e.g. magic vestment) rides the same
            # armor/shield bonus and never stacks beyond highest-same-type.
            spell_bonus = equipment_enhancement_total(effects, entry['instanceId'], ('armor', 'shield'))
            effects.append((dict(id=entry['instanceId'], operation='modifier', statId='ac', amount=fit['armorClassBonus'] + item.get('enhancementBonus', 0) + spell_bonus,
                                 bonusType=item['kind'], stacking='highest-same-type',
                                 appliesAgainstIncorporeal=any(t.get('armorCountsAgainstIncorporeal') for t in traits)), {}))
        if item['maxDexBonus'] is not None:
            caps.append(item['maxDexBonus'])
        armor_check += armor_penalty
        if item['kind'] == 'shield':
            shield_check_penalty = shield_check_penalty + armor_penalty
        band = item.get('effectiveArmorBand', item['category'].lower().split()[0])
        reduced = item['speedByBaseFt'].get(str(base_speed))
        if reduced is not None and ('armor', band) not in dwarf_style:
            speed_candidates.append(reduced)
        if item['kind'] == 'armor' and band in ('medium', 'heavy') and ('armor', band) not in dwarf_style:
            speed_reduction_tables.append(item['speedByBaseFt'])
    # Spell-granted defenses fold into the same ratings gear traits use (max, never stack).
    for energy, amount in energy_resistance_totals(effects).items():
        item_defenses['energyResistance'][energy] = max(item_defenses['energyResistance'].get(energy, 0), amount)
    item_defenses['spellResistance'] = max(item_defenses['spellResistance'], spell_resistance_total(effects))
    spell_dr = damage_reduction_rows(effects)
    gauntlets = project_gauntlets(equipment_core, equipped, worn_armor)
    disarm_bonuses = {g['securedWeaponInstanceId']: g['disarmDefenseBonus'] for g in gauntlets
                      if g['securedWeaponInstanceId'] is not None}
    weight_adjustment = sum(g['effectiveWeightLb'] - items[LOCKED_GAUNTLET_ID]['weightLb'] for g in gauntlets)
    if carried_weight_lb is not None:
        weight = Fraction(str(carried_weight_lb))
        if weight < 0:
            raise ValueError('Carried weight must not be negative')
        weight += weight_adjustment
        if weight < 0:
            raise ValueError('Carried weight must include listed equipment weights')
        if limits is None:
            review.append('carrying-capacity-without-strength')
        else:
            load_band = next((key for key in ('light', 'medium', 'heavy') if weight <= limits[key + 'Lb']), 'overloaded')
        if load_band == 'overloaded':
            review.append('overloaded-movement')
    load = load_rules.get(load_band, {})
    if 'maxDexBonus' in load:
        caps.append(load['maxDexBonus'])
    if ('load', load_band) not in dwarf_style and str(base_speed) in load.get('speedByBaseFt', {}):
        speed_candidates.append(load['speedByBaseFt'][str(base_speed)])
    if load_band in ('medium', 'heavy') and ('load', load_band) not in dwarf_style:
        speed_reduction_tables.append(load['speedByBaseFt'])
    # Gated class-ability and racial numbers: the armor/load facts the gates need
    # are final here, before saves, natural armor, and AC consume the effects.
    armor_categories = [item['category'].lower().split()[0] for item in worn_armor]
    worn_shield = any(item.get('kind') == 'shield' for item in worn_armor)
    class_effects, class_senses = class_sheet_modifiers(
        core, history.get('classLevels', {}), ability_mod=ability_mod,
        worn_armor_categories=armor_categories, worn_shield=worn_shield, load_band=load_band,
        fallen_class_ids=fallen_class_ids, alignment_id=alignment_id, raging=raging,
        bardic_song=bardic_song, defensive_stance=defensive_stance)
    effects.extend((effect, {}) for effect in class_effects)
    racial_effects, racial_senses, racial_rows = racial_sheet_modifiers(core, race_id)
    effects.extend((effect, {}) for effect in racial_effects)
    senses = dict(class_senses, **racial_senses)
    for effect, params, amount in typed_effects(effects, 'senses'):
        if effect.get('darkvisionFt'):
            senses['darkvisionFt'] = max(senses.get('darkvisionFt', 0), effect['darkvisionFt'])
        if effect.get('lowLightVision'):
            senses['lowLightVision'] = True
        if effect.get('trueSeeingFt'):
            senses['trueSeeingFt'] = max(senses.get('trueSeeingFt', 0), effect['trueSeeingFt'])
        if effect.get('seeInvisible'):
            senses['seeInvisible'] = True
    # Environmental adaptations (e.g. the pearl of the sirines): water
    # breathing and the underwater check exception surface as senses facts,
    # and a granted swim speed joins the speed block like a natural one —
    # earning the same swim-skill bonus and staying exempt from land-only
    # armor reductions.
    adaptation_swim = 0
    for effect, _, _ in typed_effects(effects, 'adaptation'):
        if effect.get('swimSpeedFt'):
            adaptation_swim = max(adaptation_swim, effect['swimSpeedFt'])
        if effect.get('waterBreathing'):
            senses['waterBreathing'] = True
        if effect.get('underwaterChecksExempt'):
            senses['underwaterChecksExempt'] = True
    # Spider climb and levitate grant movement rates the same way the pearl
    # grants its swim speed: they join the speed block like natural modes,
    # and a granted climb speed earns the existing +8 racial Climb bonus.
    climb_speed = max(((effect.get('climbSpeedFt') or 0)
                       for effect, _, _ in typed_effects(effects, 'climb-movement')), default=0)
    levitate_speed = max(((effect.get('feetPerRound') or 0)
                          for effect, _, _ in typed_effects(effects, 'levitation')), default=0)
    # Vocabulary ops with no sheet number surface as itemGrantFacts the
    # caller reads: sustenance, regeneration (multiple sources would not
    # stack — the fastest applies and the scope flags AND together), the
    # caster-level bonus, spell absorption with its burn-out clock,
    # immunities with the web-movement exception, granted languages, and
    # granted traits. The numberless rows are facts by design: the sheet
    # never re-derives per-item adjudications.
    item_grant_facts = {}
    sustenance = {}
    for effect, _, _ in typed_effects(effects, 'sustenance'):
        if effect.get('noFoodOrWater'):
            sustenance['noFoodOrWater'] = True
        if effect.get('noAir'):
            sustenance['noAir'] = True
    if sustenance:
        item_grant_facts['sustenance'] = sustenance
    regen_rows = [effect for effect, _, _ in typed_effects(effects, 'regeneration')
                  if effect.get('hitPointsPerHour')]
    if regen_rows:
        best = max(regen_rows, key=lambda row: row['hitPointsPerHour'])
        item_grant_facts['hitPointRegeneration'] = dict(
            hitPointsPerHour=best['hitPointsPerHour'],
            onlyDamageTakenWhileUsed=all(row.get('onlyDamageTakenWhileUsed') for row in regen_rows),
            sources=sorted(row.get('id', '?') for row in regen_rows))
    if granted_feat_ids:
        item_grant_facts['grantedFeatIds'] = sorted(granted_feat_ids)
    caster_level_bonus = max((amount for _, _, amount in typed_effects(effects, 'caster-level-bonus')
                              if amount is not None), default=0)
    if caster_level_bonus:
        item_grant_facts['casterLevelBonus'] = caster_level_bonus
    absorption_rows = [dict(maxSpellLevel=row['maxSpellLevel'],
                            burnOutAfterSpellLevels=row.get('burnOutAfterSpellLevels'),
                            requiresReadiedAction=row.get('requiresReadiedAction', False),
                            cannotEmpower=row.get('cannotEmpower', False),
                            like=row.get('like'), source=row.get('id'))
                       for row, _, _ in typed_effects(effects, 'spell-absorption')]
    if absorption_rows:
        item_grant_facts['spellAbsorption'] = absorption_rows
    immunity_tags, webs_multiple = set(), None
    for row, _, _ in typed_effects(effects, 'immunity'):
        immunity_tags.update(row.get('tags', ()))
        if row.get('moveThroughWebsSpeedMultiple') is not None:
            webs_multiple = (row['moveThroughWebsSpeedMultiple'] if webs_multiple is None
                             else min(webs_multiple, row['moveThroughWebsSpeedMultiple']))
    if immunity_tags:
        item_grant_facts['immunities'] = sorted(immunity_tags)
        if webs_multiple is not None:
            item_grant_facts['webMovement'] = dict(speedMultiple=webs_multiple)
    language_rows = [dict(languageId=row['languageId'], literacy=row.get('literacy', False))
                     for row, _, _ in typed_effects(effects, 'language-grant')]
    if language_rows:
        item_grant_facts['grantedLanguages'] = language_rows
    trait_rows = [dict(traitId=row['traitId'], racialTrait=row.get('racialTrait'))
                  for row, _, _ in typed_effects(effects, 'trait-grant')]
    if trait_rows:
        item_grant_facts['grantedTraits'] = trait_rows
    class_situational_rows = situational_rows(core, history, race_id=race_id) + familiar_rows
    natural = (race['naturalArmor'] or {}).get('bonus', 0) + bonus_total('natural-armor', effects)
    effects.append((dict(id='natural-armor-subtotal', operation='modifier', statId='ac', amount=natural,
                         bonusType='natural-armor', stacking='highest-same-type'), {}))
    flags.update(context.get('flags', ()))
    combat = history['classBaseCombat']
    epic = history.get('epicCharacterBonuses') or {}
    racial = race.get('racialHitDice') or {}
    saves = {key: combat[key] + (racial.get('saves') or {}).get(long, 0) + epic.get('saveBonus', 0)
             + ability_mod[ability] + bonus_total('save:' + key, effects)
             for key, long, ability in (('fort', 'fortitude', 'con'), ('ref', 'reflex', 'dex'), ('will', 'will', 'wis'))}
    prone_restriction = policies['prone']['operations']['prohibitedWeaponUse']
    prone = 'prone' in expand_conditions(policies, condition_ids)
    spell_keen_instances = equipment_keen_instances(effects)
    attacks = []
    tower = weapon_rules['towerShield']
    tower_penalty = tower['attackPenalty'] if any(
        item['kind'] == 'shield' and items[item['itemId']].get('baseItemId', item['itemId']) == tower['itemId']
        for item in worn_equipment) else 0
    if not weapons:
        item = items[core['inventory']['fallbackWeaponId']]
        weapons.append(({'instanceId': 'unarmed', 'proficient': True}, item, profile['sizeId']))
    for entry, item, current in weapons:
        base_weapon_id = item.get('baseItemId', item['id'])
        line = weapon_fit(core, item, profile['sizeId'], current, proficient=entry.get('proficient', base_weapon_id in weapon_proficiencies))
        line.update(instanceId=entry['instanceId'], itemId=item['id'], physicalDamage=item.get('physicalDamage'))
        if 'ignoreObjectHardnessBelow' in item:
            line['ignoreObjectHardnessBelow'] = item['ignoreObjectHardnessBelow']
        critical = critical_profile(item.get('critical'), expanded=(
            base_weapon_id in choices_by_feat.get('improved-critical', ()) or entry.get('keen', False)
            or item.get('doublesThreatRange', False)
            # Keen edge doubles only piercing or slashing weapons and never stacks
            # with other threat-range doublings.
            or (entry['instanceId'] in spell_keen_instances and item.get('damageType') in ('Piercing', 'Slashing'))))
        if critical:
            line['criticalProfile'] = critical
        if base_weapon_id in choices_by_feat.get('rapid-reload', ()):
            reload_rule = core['feats']['byId']['rapid-reload']['reloadByWeaponId'].get(base_weapon_id)
            if reload_rule:
                line['reload'] = dict(reload_rule)
        focus = divine_focus_profile(core, base_weapon_id, holy_weapon_id)
        if focus:
            line['divineFocus'] = focus
        spell_bonus = equipment_enhancement_total(effects, entry['instanceId'], (item['kind'],))
        # A worn amulet of mighty fists enchants the unarmed strike line too;
        # its grant requires the fallback weapon id.
        unarmed_bonus = max((effect.get('amount', 0) for effect, _ in effects
                             if effect.get('operation') == 'modifier'
                             and effect.get('statId') in ('attack', 'weapon-damage')
                             and effect.get('bonusType') == 'enhancement'
                             and effect.get('requires', {}).get('weaponId') == base_weapon_id), default=0)
        line['damageBypassTags'] = sorted(set(entry.get('damageBypassTags', ())) |
                                           weapon_alignment_tags(core, item_alignment_properties(entry, item)) | set(item.get('materialBypassTags', ())) | ({'magic'} if item.get('enhancementBonus') or spell_bonus or unarmed_bonus else set()))
        if line['status'] == 'wieldable':
            ranged = entry.get('attackKind', 'ranged' if item['category'] == 'Ranged Weapon' else 'melee') == 'ranged'
            kind = 'ranged' if ranged else 'melee'
            blocked = prone and ranged and base_weapon_id not in prone_restriction['exceptWeaponIds']
            if blocked:
                line['blockedReason'] = 'prone-ranged-weapon-restriction'
            if 'pinned' in active_conditions:
                blocked = True
                line['blockedReason'] = 'pinned-weapon-attack-restriction'
            line['countsAsLightOffHand'] = item.get('gripProfile', {}).get('countsAsLightOffHand', False)
            grip = slots['gripByInstance'].get(entry['instanceId'], ())
            valid, grip_penalty = grip_adjustment(item, line, grip)
            if not valid:
                blocked = True
                line['blockedReason'] = 'two-hands-required'
            if any(slots['shieldByHand'].get(hand) == 'armor:buckler' for hand in grip):
                if not item.get('gripProfile', {}).get('ignoresBucklerAttackPenalty'):
                    grip_penalty -= 1
            if grip:
                line['gripHands'] = list(grip)
                line['handRole'] = 'both' if len(grip) == 2 else grip[0]
            attack_facts = dict(context, weaponId=base_weapon_id, attackKind=kind, flags=flags)
            weapon_effects = list(effects)
            if grip and valid and entry.get('held', True):
                physical_state = physical_item_state(entry)
                traits = weapon_properties(item, physical_state, context,
                                           critical_multiplier=(critical or {}).get('multiplier'))
                if item.get('combatProfiles'):
                    line.update(traits)
                    distance = traits.get('thrownRangeIncrementFt', item.get('rangeIncrementFt'))
                    if distance is not None:
                        line['rangeIncrementFt'] = distance * traits.get('rangeIncrementMultiplier', 1)
                if increase := traits.get('conditionalEnhancementIncrease'):
                    weapon_effects.extend((dict(id='bane-enhancement:' + stat, operation='modifier', statId=stat,
                                               amount=item['enhancementBonus'] + spell_bonus + increase,
                                               bonusType='enhancement', stacking='highest-same-type'), {})
                                          for stat in ('attack', 'weapon-damage'))
                if not item.get('masterwork') and physical_state.get('masterwork', entry.get('masterwork')) is True:
                    weapon_effects.append((dict(id='ordinary-masterwork-weapon', operation='modifier', statId='attack',
                                           amount=weapon_rules['masterwork']['weaponAttackBonus'],
                                           bonusType='enhancement', stacking='highest-same-type'), {}))
                if spell_bonus:
                    # The spell grant is intrinsic to the item: it flows through the
                    # same enhancement (highest-same-type) path as the item's own
                    # bonus or a masterwork bonus instead of adding to them.
                    weapon_effects.extend((dict(id='spell-enhancement:' + entry['instanceId'], operation='modifier', statId=stat,
                                                amount=spell_bonus, bonusType='enhancement', stacking='highest-same-type'), {})
                                          for stat in ('attack', 'weapon-damage'))
                weapon_effects.extend((grant['modifier'], {'itemInstanceId': entry['instanceId']})
                                      for grant in item.get('itemGrants', ()) if grant['scope'] == 'wielded-weapon')
                if any(t.get('propertyId') == 'weapon-defending' for t in item.get('combatProfiles', ())):
                    # A defending weapon moves part of its own enhancement bonus
                    # to AC as a free-action turn-start allocation recorded on
                    # the instance; what moves away no longer enhances attack
                    # or damage, and the AC part stacks with all others.
                    transferred = physical_state.get('defendingAcAllocation', 0)
                    bonus = item.get('enhancementBonus', 0)
                    if not isinstance(transferred, int) or isinstance(transferred, bool) or not 0 <= transferred <= bonus:
                        raise ValueError(f'The defending allocation must be a whole number from 0 to {bonus}')
                    if transferred:
                        effects.append((dict(id='weapon-defending:' + entry['instanceId'], operation='modifier',
                                             statId='ac', amount=transferred, bonusType=None, stacking='sum'),
                                        dict(itemInstanceId=entry['instanceId'])))
                        weapon_effects = [
                            (dict(effect, amount=effect['amount'] - transferred)
                             if effect.get('id') in ('magic-enhancement:attack', 'magic-enhancement:weapon-damage')
                             else effect, needs)
                            for effect, needs in weapon_effects]
            # Weapon Finesse: with a light weapon, rapier, whip, or spiked chain
            # made for the wielder's size, Dexterity replaces Strength on the
            # attack roll, and a carried shield's armor check penalty applies.
            finesse = (not ranged and 'weapon-finesse' in feat_ids
                       and finesse_applies(core, item, current, profile['sizeId']))
            parts = dict(baseAttack=combat['bab'] + racial.get('babBonus', 0) + epic.get('attackBonus', 0),
                         ability=ability_mod['dex' if ranged or finesse else 'str'], sizeFit=line['sizeAttackPenalty'],
                         proficiency=line['nonproficiencyPenalty'], effects=bonus_total('attack', weapon_effects, attack_facts))
            if finesse and shield_check_penalty:
                parts['finesseShield'] = shield_check_penalty
            line['weaponDamageModifier'] = bonus_total('weapon-damage', weapon_effects, attack_facts)
            physical_state = physical_item_state(entry)
            line.update(weapon_ability_damage(weapon_rules, base_weapon_id, line, ability_mod['str'], ranged=ranged,
                       grip=grip, strength_rating=physical_state.get('strengthRating', entry.get('strengthRating'))))
            line['totalWeaponDamageModifier'] = line['strengthDamageModifier'] + line['weaponDamageModifier']
            if tower_penalty:
                parts['towerShield'] = tower_penalty
            if line.get('strengthRatingAttackPenalty'):
                parts['strengthRating'] = line['strengthRatingAttackPenalty']
            parts['grip'] = grip_penalty
            line.update(attackKind=kind, attackBonus=sum(parts.values()), breakdown=parts, canAct=not blocked and not flags.intersection({'no-actions', 'mental-actions-only', 'attention-only', 'single-move-only', 'flee-only'}))
        if entry['instanceId'] in disarm_bonuses:
            line['disarmDefenseBonus'] = disarm_bonuses[entry['instanceId']]
        if item['id'] == core['inventory']['fallbackWeaponId'] and gauntlets:
            line['allowsLethalViaGauntlet'] = True
        if 'breakdown' in line:
            line['breakdown']['iterativeBaseAttack'] = combat['bab'] + racial.get('babBonus', 0)
        attacks.append(line)
    active_feats = fighting_feats(core, history, feat_ids, worn_armor, ranger_combat_style)
    routine = two_weapon_routine(core, slots, attacks, active_feats,
                                 double_weapon_instance_id=double_weapon_instance_id)
    haste_extra = any(effect.get('operation') == 'extra-full-attack-attack' for effect, _ in effects)
    extra_attack_choices = []
    for line in attacks:
        if not line.get('canAct') or not line.get('extraFullAttackCount'):
            continue
        penalty = 0
        if routine:
            for role in ('mainHand', 'offHand'):
                if routine[role]['instanceId'] == line['instanceId']:
                    penalty = routine[role + 'Penalty']
                    break
        extra_attack_choices.append(dict(instanceId=line['instanceId'], attackBonus=line['attackBonus'],
                                         twoWeaponAttackBonus=line['attackBonus'] + penalty,
                                         suppressedByHaste=haste_extra))
    full_attack_options = dict(speedWeaponChoices=extra_attack_choices,
                               maxNonStackingExtraAttacks=1 if extra_attack_choices or haste_extra else 0,
                               hasteSuppliesExtraAttack=haste_extra)
    defense_pair = two_weapon_routine(core, slots, attacks, active_feats, for_defense=True,
                                      double_weapon_instance_id=double_weapon_instance_id) if 'two-weapon-defense' in active_feats else None
    if defense_pair and all(
        next(a for a in attacks if a['instanceId'] == defense_pair[hand]['instanceId'])['itemId'] != core['inventory']['fallbackWeaponId']
        for hand in ('mainHand', 'offHand')
    ):
        effects.append((dict(id='two-weapon-defense', operation='modifier', statId='ac',
                             amount=2 if context.get('fightingDefensively') or context.get('totalDefense') else 1,
                             bonusType='shield', stacking='highest-same-type'), {}))
    dex = min([ability_mod['dex'], *caps])
    ac = {}
    for key, mode, flat in (('normal', None, False), ('touch', 'touch', False),
                            ('flatFooted', None, True), ('incorporealTouch', 'incorporeal-touch', False)):
        ac_flags = flags | ({'denied-dex-to-ac'} if flat else set())
        dex_part = min(0, dex) if 'denied-dex-to-ac' in ac_flags else dex
        other = bonus_total('ac', effects, dict(context, flags=ac_flags, attackMode=mode))
        ac[key] = dict(total=10 + dex_part + other, base=10, dexterity=dex_part, modifiers=other)
    # Armor and load check penalties are untyped penalties from different
    # sources, so they stack (RULES.txt's stacking rule; ARMOR.txt: a
    # character's encumbrance "may also apply an armor check penalty").
    check_penalty = armor_check + load.get('checkPenalty', 0)
    skills, tool_checks, skill_limits = {}, {}, {}
    # While raging the barbarian cannot use any Charisma-, Dexterity-, or
    # Intelligence-based skills (except Balance, Escape Artist, Intimidate, and
    # Ride) or the Concentration skill: blocked skill totals are omitted and
    # reported under skillsBlockedWhileRaging.
    rage_blocked = sorted(rage_blocked_skill_ids(core)) if raging else []
    available_tools = {entry['instanceId']: entry['itemId'] for entry in equipped}
    if inventory_view is not None:
        for key in inventory_view['carriedInstanceIds']:
            if key not in dropped:
                item_id = inventory_state['itemsByInstanceId'][key]['itemId']
                available_tools[key] = resolved_items[item_id].get('baseItemId', item_id)
    def movement_bonus(mode, normal_base):
        stat = 'speed:' + mode
        # Haste's enhancement cap uses the mode's normal speed, not another
        # enhancement bonus. Untyped class speed increases remain part of it.
        non_enhancement = [(effect, params) for effect, params in effects
                           if effect.get('bonusType') != 'enhancement']
        normal = max(0, normal_base + bonus_total(stat, non_enhancement))
        augmented = list(effects)
        for effect, params in effects:
            if effect.get('operation') == 'movement-enhancement' and normal > 0:
                amount = min(effect['amountFt'], normal * (effect['maxSpeedMultiplier'] - 1))
                augmented.append((dict(id=effect['id'] + ':' + mode, operation='modifier',
                                       statId=stat, amount=amount, bonusType='enhancement',
                                       stacking='highest-same-type'), params))
        return bonus_total(stat, augmented)

    speed_policy = core['mechanics']['tacticalGroundMovement']['speedAdjustment']
    speed = min(speed_candidates) if speed_candidates else None
    speed_bonus = movement_bonus('land', base_speed) if base_speed is not None else 0
    if speed is not None:
        adjusted = max(0, base_speed + speed_bonus)
        if speed_reduction_tables:
            speed = min(adjusted, *(reduced_speed(adjusted, table, speed_policy) for table in speed_reduction_tables))
        else:
            speed = adjusted
    # Other movement modes come from the caller's confirmed natural speeds; armor
    # and load reductions stay land-only. Mode modifiers are additive buffs.
    speeds = {} if speed is None else {'land': speed}
    for mode, base in sorted((natural_speeds or {}).items()):
        if mode == 'land':
            continue
        mode_bonus = movement_bonus(mode, base)
        total_speed = base + mode_bonus
        if mode == 'fly' and fly_maneuverability is not None:
            speeds['fly'] = dict(speedFt=total_speed, maneuverability=fly_maneuverability)
        else:
            speeds[mode] = total_speed
    if adaptation_swim:
        speeds['swim'] = max(speeds.get('swim', 0), adaptation_swim)
    if climb_speed:
        speeds['climb'] = max(speeds.get('climb', 0), climb_speed)
    if levitate_speed:
        speeds['levitate'] = max(speeds.get('levitate', 0), levitate_speed)
    if 'immobile' in flags:
        speed = 0
    elif speed is not None and 'half-speed' in flags:
        speed = speed / 2
        speed = int(speed) if speed.is_integer() else speed
    for key, value in speeds.items():
        entry = dict(value) if isinstance(value, dict) else value
        if 'immobile' in flags:
            speeds[key] = dict(entry, speedFt=0) if isinstance(entry, dict) else 0
        elif 'half-speed' in flags:
            value = (entry['speedFt'] if isinstance(entry, dict) else entry) / 2
            value = int(value) if value.is_integer() else value
            speeds[key] = dict(entry, speedFt=value) if isinstance(entry, dict) else value
    # Run pace (TACTICAL MOVEMENT.txt: quadruple speed; the load rows in
    # RULES.txt: heavy load runs at x3). Overloaded movement and no-run
    # conditions leave no run at all.
    if speed is None:
        run_speed_ft = None
    elif load_band == 'overloaded' or 'no-run' in flags:
        run_speed_ft = 0
    else:
        run_speed_ft = speed * load.get('runMultiplier', 4)
    aerial_armor_bands = [entry['effectiveArmorBand'] for entry in worn_equipment if entry['kind'] == 'armor']
    armor_band = ('heavy' if 'heavy' in aerial_armor_bands else 'medium' if 'medium' in aerial_armor_bands
                  else 'light' if 'light' in aerial_armor_bands else 'none')
    air_walk_speed = speed
    aerial_modes = project_aerial_modes(effects, core=core, land_speed=air_walk_speed, natural_flight=speeds.get('fly'),
        armor_band=armor_band, load_band=load_band, flags=flags,
        fly_bonus=lambda base: movement_bonus('fly', base), context=aerial_context)
    if 'air-walk' in aerial_modes and air_walk_speed is None:
        aerial_modes['air-walk'].setdefault('needsReview', []).append('Confirm the effective land speed for Air Walk')
    if any(mode.get('needsReview') for mode in aerial_modes.values()):
        review.append('aerial-movement-needs-review')
    if skill_ranks is not None:
        for key in skill_ranks:
            skill_definition(core, key)
        synergy_effects, synergy_rows = synergies(core, skill_ranks)
        effects.extend(synergy_effects)
        class_situational_rows.extend(synergy_rows)
        keys = {row['id'] for row in core['skills']['skills']
                if not row.get('specialized') and not row.get('trainedOnly')}
        keys.update(skill_ranks)
        for key in sorted(keys):
            skill = skill_definition(core, key)
            ranks = skill_ranks.get(key, 0)
            if ranks < 0:
                raise ValueError(f'Invalid skill ranks: {key}')
            base = key.split(':', 1)[0]
            if base == 'speak-language':
                continue
            if base == 'knowledge' and int(ranks) < 1:
                skill_limits[key] = dict(maxUntrainedDc=10)
            if skill.get('trainedOnly') and int(ranks) < 1 and base != 'knowledge':
                continue
            if key in rage_blocked or base in rage_blocked:
                continue
            ability = (skill.get('keyAbility') or '').lower()
            if ability not in ability_mod:
                continue
            skill_context = dict(context, blindnessPhysicalSkillPenalty=(base != 'search' and ability in ('str', 'dex')
                                 and base not in context.get('blindnessSkillExceptions', ())),
                                 keyAbility=ability)
            skills[key] = int(ranks) + ability_mod[ability] + bonus_total('skill:' + key, effects, skill_context)
            if key in (skill_tool_uses or {}):
                tool_checks[key] = project_tool_check(core, available_tools, key, skill_tool_uses[key])
                skills[key] += tool_checks[key]['amount']
            if skill.get('armorCheckPenalty'):
                skills[key] += check_penalty * (2 if base == 'swim' else 1)
            elif ability in ('str', 'dex'):
                skills[key] += nonproficient_check
            if base == 'jump' and speed is not None:
                difference = speed - 30
                skills[key] += int(difference / 10) * (4 if difference > 0 else 6)
            if base in ('climb', 'swim') and speeds.get(base, 0):
                # Same-type racial bonuses do not stack.
                speed_racial = (dict(id='natural-speed:' + base, operation='modifier', statId='skill:' + key,
                               amount=8, bonusType='racial', stacking='highest-same-type'), {})
                skills[key] += (bonus_total('skill:' + key, [*effects, speed_racial], skill_context)
                                - bonus_total('skill:' + key, effects, skill_context))
    familiar_spells = familiar_spell_grants(core, feat_choices)
    familiar_options = (None if known_spell_levels is None else familiar_spell_choices(
        core, known_spell_levels, verified_material_cost_gp=verified_material_cost_gp))
    proficiencies = set(weapon_proficiencies) | {e['itemId'] for e in equipment if e.get('proficient')}
    focus_choices = weapon_focus_choices(core, proficiencies, history.get('classLevels', {}))
    focused_specials = {key: bonus_total('attack', effects, dict(context, weaponId=key, flags=flags))
                        for key in (GRAPPLE, RAY, core['inventory']['fallbackWeaponId'])}
    # The special grapple size modifier replaces (rather than supplements) the
    # usual size modifier on attacks. Other attack effects, including armor
    # nonproficiency, already participate in the resolver exactly once.
    grapple_effects = [(effect, params) for effect, params in effects
                       if effect.get('id') != 'creature-size:attack']
    grapple_attack_modifiers = bonus_total('attack', grapple_effects, dict(context, weaponId=GRAPPLE, flags=flags))
    focused_specials[GRAPPLE] = grapple_attack_modifiers
    grapple = (combat['bab'] + racial.get('babBonus', 0) + epic.get('attackBonus', 0) + ability_mod['str']
               + core['mechanics']['sizeCategoriesById'][profile['sizeId']]['grapple'] + grapple_attack_modifiers)
    known_spells = None if known_spell_levels is None else known_spell_entries(
        core, known_spell_levels,
        bonus_total('attack', weapon_feat_effects, {'weaponId': RAY}),
        ray_damage_bonus=bonus_total('weapon-damage', weapon_feat_effects, {'weaponId': RAY}),
        feat_choices=feat_choices)
    skill_names = {skill['id']: skill['name'] for skill in core['skills']['skills']}
    focus_skill_ids = {pick.get('choices', {}).get('skillId') for pick in feat_choices if pick['featId'] == 'skill-focus'}
    skill_focus_grants = [dict(skillId=key, label=f'Skill Focus, {skill_names[key.split(chr(58), 1)[0]]}'
                               + (f' ({key.split(chr(58), 1)[1]})' if ':' in key else ''))
                          for key in sorted(k for k in focus_skill_ids if k and k.split(':', 1)[0] in skill_names)]
    max_hp_bonus = bonus_total('max-hp', feat_effects(core, feat_choices, {'toughness'}))
    extra_turning = bonus_total('turning-uses-per-day', feat_effects(core, feat_choices, {'extra-turning'}))
    base_natural = [*(race.get('naturalWeapons') or ()), *natural_attacks]
    current_natural = (base_natural if active_natural_form_id is None else form_roster(core, active_natural_form_id, natural_forms_by_id))
    conditional = (tuple(form_pounce_roster(core, active_natural_form_id, natural_forms_by_id))
                   if active_natural_form_id is not None else ())
    natural_options = selection_ids(base_natural, current_natural,
                                    *(form_roster(core, key, natural_forms_by_id) for key in available_natural_form_ids))
    natural_options -= owned_types(feat_choices)
    if history['classBaseCombat']['bab'] < 4:
        natural_options.clear()
    companion_feature = animal_companion_feature(core, history, fallen_class_ids=fallen_class_ids,
                                                 alignment_id=alignment_id)
    companion_flag = core['companions']['animalCompanionAcquisition']['featureFlag']
    companion_links = tuple(companion_links)
    absent_mount_id = None
    if paladin_mount_state is not None:
        if any(link.get('acquiredByClassId') == 'paladin' for link in companion_links):
            raise ValueError('Supply the special mount through paladin_mount_state only')
        service_link = paladin_mount_state.get('mountLink')
        if service_link:
            if paladin_service['active']:
                companion_links += (service_link,)
            else:
                absent_mount_id = service_link['instanceId']
    active_companion = (animal_companion_state or {}).get('activeLink')
    if active_companion is not None:
        if not is_animal_companion_link(core, active_companion):
            raise ValueError('Animal companion state must link a qualifying animal companion')
        companion_links += (active_companion,)
    if sum(is_animal_companion_link(core, link) for link in companion_links) > core['companions']['animalCompanionAcquisition']['maxActive']:
        raise ValueError('Only one animal companion can be active at a time')
    effective_master_hp = None if master_max_hp is None else max(0, master_max_hp + familiar_hp_bonus + drain['hitPointPenalty'])
    creatures = [project_creature(core, history, link, master_max_hp=effective_master_hp,
                                  master_skill_ranks=skill_ranks, after_level_loss=after_level_loss)
                 for link in companion_links]
    by_instance = {creature['instanceId']: creature for creature in creatures}
    if paladin_service and paladin_service['active']:
        special = by_instance[service_link['instanceId']]
        maximum = special['maxHp']
        special.update(currentHp=None if maximum is None else maximum - paladin_mount_state.get('hpDamage', 0),
                       conditionIds=list(paladin_mount_state.get('conditionIds', ())),
                       gear=[dict(item) for item in paladin_mount_state.get('gear', ())])
        # The mount's confirmed conditions now fold into its displayed numbers too.
        special.update(apply_active_conditions(special, core,
                                               condition_ids=paladin_mount_state.get('conditionIds', ()),
                                               source_bonuses_by_stat=service_link.get('sourceBonusesByStat'),
                                               source_attack_abilities=service_link.get('sourceAttackAbilitiesById')))
        if inventory_state is not None and special['gear']:
            raise ValueError('Migrate legacy mount gear into the item ledger before using both')
    if inventory_state is not None:
        for creature in creatures:
            creature['inventory'] = inventory_for(core, inventory_state, creature['instanceId'])
    if len(by_instance) != len(creatures):
        raise ValueError('Link each creature instance only once')
    mounted = None
    if mount_link is not None:
        args = dict(mount_link)
        instance_id = args.pop('instanceId')
        if instance_id == absent_mount_id:
            raise ValueError('The Paladin special mount is absent')
        creature = by_instance[instance_id]
        catalog = core['companions']
        key = creature['definitionId']
        definition = catalog['creaturesById'].get(key) or catalog['improvedFamiliarOptionsById'][key]
        mounted = dict(instanceId=instance_id, **project_mount(core, definition, creature_sheet=creature,
                       rider_size_id=profile['sizeId'], training=creature['training'], **args))
        if mounted['status'] != 'blocked' and 'ride' in skills:
            mounted['rideModifier'] = skills['ride'] + mounted['ridePenalty']
            mounted['stayMountedRideModifier'] = mounted['rideModifier'] + mounted['stayMountedRideCircumstance']
    draft = {}
    draft_links = tuple(draft_links)
    profile_by_definition = {p['creatureId']: key for key, p in core['inventory']['packAnimalsById'].items()}
    assignments = {}
    vehicles_by_driver = {}
    driver_rules = core['inventory']['pulledVehicleRules']['driverAssignment']
    for link in draft_links:
        vehicle_id = link['instanceId']
        if vehicle_id in assignments:
            raise ValueError('Link each vehicle instance only once')
        pullers = tuple(link['pullerInstanceIds'])
        if absent_mount_id in pullers:
            raise ValueError('The Paladin special mount is absent')
        if len(set(pullers)) != len(pullers):
            raise ValueError('List each puller only once per vehicle')
        driver = link.get('driverInstanceId')
        if driver is None and not driver_rules['optional']:
            raise ValueError('A driver is required for this draft assignment')
        if driver is not None:
            if not isinstance(driver, str) or not driver.strip():
                raise ValueError('Driver instance ID must be a nonempty string')
            assigned_vehicles = vehicles_by_driver.setdefault(driver, [])
            if len(assigned_vehicles) >= driver_rules['maxVehiclesPerDriver']:
                raise ValueError('Driver exceeds the simultaneous vehicle limit')
            assigned_vehicles.append(vehicle_id)
        assignments[vehicle_id] = pullers
    validate_vehicle_assignments(assignments)
    if (not driver_rules['pullerCanDrive']
            and vehicles_by_driver.keys() & {actor for team in assignments.values() for actor in team}):
        raise ValueError('A puller cannot also be a driver')
    for link in draft_links:
        vehicle_id = link['instanceId']
        pullers = {actor: by_instance[actor] for actor in assignments[vehicle_id]}
        profiles = {}
        for actor, creature in pullers.items():
            profile_id = profile_by_definition.get(creature['definitionId'])
            if profile_id is None:
                raise ValueError('Draft assignment requires a sourced pack-animal profile')
            profiles[actor] = profile_id
        carried = dict(link.get('carried_weight_lb_by_instance', {}))
        pack_saddles = link.get('pack_saddle_by_instance', {})
        if set(pack_saddles) - pullers.keys():
            raise ValueError('Pack saddles must belong to assigned pullers')
        for actor, item_id in pack_saddles.items():
            item = core['inventory']['itemsById'][item_id]
            if item.get('saddle', {}).get('purpose') != 'pack':
                raise ValueError('Draft pack saddle must be a pack saddle item')
            carried[actor] = (_nonnegative(carried.get(actor, 0), 'Puller carried weight')
                              + _nonnegative(item['weightLb'], 'Pack saddle weight'))
        if mounted and mounted['instanceId'] in pullers:
            actor = mounted['instanceId']
            combined = core['inventory']['pulledVehicleRules']['combinedLoad']
            mounted.update(draftAssignmentId=vehicle_id, combatRidingBlocked=not combined['allowsCombatRiding'])
            if actor in pack_saddles and not combined['packSaddleAllowsRider']:
                mounted['status'] = 'blocked'
                mounted['blockedReasons'].append('A creature wearing a pack saddle cannot be ridden')
            if not combined['allowsOrdinaryRiding']:
                mounted['status'] = 'blocked'
                mounted['blockedReasons'].append('Ordinary riding is not allowed while pulling')
            if mounted['status'] != 'blocked':
                if actor in carried:
                    raise ValueError('Put ridden puller cargo in mount_link to avoid counting carried weight twice')
                carried[actor] = mounted['mountedLoadLb']
        load = evaluate_vehicle_load(core, link['vehicleItemId'], profiles, carried_weight_lb_by_actor=carried, **{
            key: link[key] for key in ('passenger_weight_lb', 'cargo_weight_lb', 'terrain_multiplier') if key in link})
        if mounted and mounted.get('draftAssignmentId') == vehicle_id:
            mounted['draftCanPull'] = load['canPull']
        driver = link.get('driverInstanceId')
        draft[vehicle_id] = dict(load, driverInstanceId=driver,
                                 drivenPullerInstanceIds=list(pullers) if driver is not None else [],
                                 workCommandsByInstanceId={actor: work_command(
            core['skills']['animalTraining'], creature['training'],
            trick_id=driver_rules['commandTrickId']) for actor, creature in pullers.items()})
        draft[vehicle_id]['workDialoguesByInstanceId'] = {
            actor: driven_work_dialogue(draft[vehicle_id], actor) for actor in pullers}
    source_feats, source_ambiguous = set(), False
    custom_source = active_natural_form_id is not None and active_natural_form_id in (natural_forms_by_id or {})
    if active_natural_form_id is not None and active_natural_form_id not in (natural_forms_by_id or {}):
        form = core['companions']['creaturesById'][active_natural_form_id]
        fields = stat_block(form.get('statBlockText') or form.get('raw', ''))
        source_feats, source_ambiguous = source_improved_natural_attacks(
            fields.get('Feats'), current_natural, (natural_form_source_attack_feats or {}).get(active_natural_form_id))
    # The reputation variant's sheet block: the class-derived bonus plus the
    # owned reputation feats and the caller's deeds ledger, per identity.
    # Off the variant, the sheet carries no reputation surface at all.
    sheet_reputation = None
    if 'reputation' in variants:
        if reputation_columns is not None and not isinstance(reputation_columns, dict):
            raise ValueError('reputation_columns maps class ids to reputation-table columns')
        variant_kit.whole_number(reputation_deeds, 'reputation_deeds')
        plan = reputation_plan(core, class_levels=history.get('classLevels') or {},
                               columns_by_class_id=reputation_columns or {},
                               feat_ids=feat_ids, additional_reputation=reputation_deeds)
        variant_kit.refuse('Reputation plan', plan['blockers'])
        sheet_reputation = dict(bonus=plan['bonus'], byIdentity=plan['byIdentity'])

    # Rolled hit points stay a caller fact (the character record owns them);
    # the sheet reports the threaded maximum plus the temporary maximums from
    # active rage/stance Constitution gains and the remaining spell pools.
    temporary_max_hp = sum(effect.get('amount', 0) for effect, _ in effects
                           if effect.get('operation') == 'temporary-max-hit-points')
    hit_points = dict(
        max=max_hp,
        temporaryMaxHitPoints=temporary_max_hp,
        temporaryHp=temporary_hp,
        effective=(max_hp + temporary_max_hp + temporary_hp)
        if max_hp is not None else None,
    )
    return dict(naturalWeapons=attach_sheet_numbers(
        project_natural(core, [*current_natural, *(conditional if confirmed_pounce else ())], feat_choices,
                        source_attack_feats=source_feats, source_feats_ambiguous=source_ambiguous,
                        require_source_feat_confirmation=custom_source),
        natural_enhancement_grants(effects)),
                pounceNaturalWeapons=project_natural(core, conditional, feat_choices,
                                                    source_attack_feats=source_feats, source_feats_ambiguous=source_ambiguous,
                                                    require_source_feat_confirmation=custom_source),
                improvedNaturalAttackChoices=sorted(natural_options), skillFocusChoices=[dict(skillId=key, name=name) for key, name in skill_names.items()
                                  if key not in {grant['skillId'] for grant in skill_focus_grants}],
                skillFocusGrants=skill_focus_grants, featMaxHpBonus=max_hp_bonus,
                hitPoints=hit_points,
                familiarMaxHpBonus=familiar_hp_bonus, familiarMasterBenefits=familiar_benefits,
                extraTurningUsesByPool={key: extra_turning for key in turning_pool_ids},
                initiativeModifier=ability_mod['dex'] + bonus_total('initiative', effects),
                conditionFlags=sorted(flags), size=profile['sizeId'], reachFt=profile['reachFt'], abilityScores=abilities, abilityModifiers=ability_mod, ac=ac, saves=saves,
                weaponFocusChoices=focus_choices, weaponFocusGrants=focus_grants, grappleBonus=grapple,
                specialAttackModifiers=focused_specials,
                disarmDefenseModifier=bonus_total('disarm-defense', effects, context),
                spellFocusChoices={key: school_choices(core, key, feat_choices)
                                   for key in ('spell-focus', 'greater-spell-focus')},
                reputation=sheet_reputation,
                spellFocusGrants=focus_grants_for_sheet(core, feat_choices), knownSpells=known_spells, familiarSpellGrants=familiar_spells, familiarSpellChoices=familiar_options,
                featureFlags={companion_flag: companion_feature['enabled']},
                animalCompanionFeature=companion_feature, paladinMountService=paladin_service, inventory=inventory_view, companions=creatures, mounted=mounted, draftByInstanceId=draft,
                equipmentSlots=slots, twoWeaponRoutine=routine, fullAttackOptions=full_attack_options,
                itemDefenses=item_defenses, wornEquipment=worn_equipment, attacks=attacks, lockedGauntlets=gauntlets, carriedWeightAdjustmentLb=weight_adjustment, skillTotals=skills, skillCheckLimitsBySkillId=skill_limits,
                skillsBlockedWhileRaging=rage_blocked,
                purchasedLanguages=sorted(k.split(':', 1)[1] for k, ranks in (skill_ranks or {}).items()
                                          if k.startswith('speak-language:') and ranks >= 1),
                languages=known_languages(core, race_id, history.get('classLevels', {}), skill_ranks,
                                          bonus_languages=bonus_languages,
                                          literacy_purchased=literacy_purchased,
                                          illiterate=any(pick['traitId'] == 'illiterate'
                                                         for pick in trait_picks)),
                toolCheckModifiersBySkillId=tool_checks, armorFit=fits, loadBand=load_band, carryingLimits=limits,
                senses=senses, situationalBonuses=class_situational_rows, itemGrantFacts=item_grant_facts,
                landSpeedFt=speed, runSpeedFt=run_speed_ft, speedsById=speeds,
                aerialModesById=aerial_modes, armorCheckPenalty=check_penalty,
                abilityChecks={stat: ability_mod[stat] + bonus_total('ability-check', effects) + (nonproficient_check if stat in ('str', 'dex') else 0)
                               for stat, value in ability_mod.items()},
                damageReduction=project_damage_reduction(core, history.get('classLevels', {}), [*damage_reduction_grants, *item_dr, *spell_dr]),
                negativeLevels=drain, droppedInstanceIds=dropped, canAct='no-actions' not in flags,
                needsReview=review)
