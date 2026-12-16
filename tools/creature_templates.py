"""Creature template machinery: the layered override model, applied.

Implements the recorded design (template-design.md): base creature →
persistent template overrides → active form overrides → temporary effects.
The normalized template catalogue lives in dnd-core.json; this engine reads
its records and derives — it never rewrites a build. Character state carries the acquisition events, choices, and the
active form per group; the original build is preserved by construction
(overrides are composed at read time, not written onto the record), so a
removal or cure returns everything and a rebuild never re-charges costs.

Priorities from the audit: lycanthropy (the common template plus its three
forms in one form group — the animal and hybrid forms read the base animal's
physical scores) and undead (skeleton, zombie: explicit ability removals and
sets, the Undead type change, and the always-neutral-evil alignment). The
contributions compose in the race `effective` shape — summed ability
adjustments, the greater darkvision and resistance per damage type, LA summed
but never treated as Hit Dice — with the catalogue's fixed and absent ability
scores kept explicit as remove/set operations, never disguised as adjustments
or zeros. Recheck rules (the skeleton's BAB = HD/2, its size-based claw table)
and grant suppressions (loses all skills and feats) surface verbatim for the
caller and the sheet: the engine does not recompute a build it cannot see.
"""
from copy import deepcopy

try:
    from .core_cache import load_core
except ImportError:  # bare-import fallback
    from core_cache import load_core

_SIZE_RANKS = {'fine': 0, 'diminutive': 1, 'tiny': 2, 'small': 3, 'medium': 4,
               'large': 5, 'huge': 6, 'gargantuan': 7, 'colossal': 8}

# The catalogue's parsed alignment adjectives to the campaign's alignment ids.
_ALIGNMENT_IDS = {'neutral evil': 'neutral-evil', 'lawful good': 'lawful-good',
                  'lawful evil': 'lawful-evil', 'lawful neutral': 'lawful-neutral',
                  'neutral good': 'neutral-good', 'chaotic good': 'chaotic-good',
                  'chaotic evil': 'chaotic-evil', 'chaotic neutral': 'chaotic-neutral',
                  'neutral': 'neutral'}


def catalogue():
    return load_core()['companions']['templateCatalogue']


def _entry(catalog, template_id):
    entry = catalog['templatesById'].get(template_id)
    if entry is None:
        raise ValueError(f'Unknown template in the core catalogue: {template_id}')
    return entry


def _persistent(entry, template_id):
    if entry.get('overrideLayer') != 'persistentTemplate':
        raise ValueError(f'{template_id} is not a persistent template — listing-only '
                         'entries are reference records, not acquisitions')
    return entry


def _form(entry, form_id):
    if entry.get('overrideLayer') != 'activeForm' or not entry.get('formGroupId'):
        raise ValueError(f'{form_id} is not a selectable form')
    return entry


def _state(state):
    return state.setdefault('templatesByActorId', {})


def _actor_state(state, actor_id):
    return _state(state).setdefault(actor_id, dict(acquiredById={}, removedEvents=[],
                                                   activeFormsByGroupId={}))


def _base_facts(actor_state, template_id):
    return (actor_state['acquiredById'].get(template_id) or {}).get('baseFacts')


def _type_from_facts(base_facts):
    return (base_facts or {}).get('creatureType')


def _validate_lycanthropy_eligibility(entry, base_facts, base_animal_facts):
    """The recorded gates: Humanoid or Giant base creature, an Animal base
    animal within one size category (larger or smaller)."""
    creature_type = _type_from_facts(base_facts)
    if creature_type not in ('humanoid', 'giant'):
        raise ValueError(f'The lycanthrope template applies to a Humanoid or Giant '
                         f'base creature, not {creature_type!r}')
    if not base_animal_facts or not base_animal_facts.get('sizeId'):
        raise ValueError('The lycanthrope template needs the base animal\'s facts '
                         '(its size at minimum)')
    creature_size = base_facts.get('sizeId')
    if not creature_size:
        raise ValueError('The base creature\'s size is required for the one-category '
                         'gate')
    for name, size in (('base creature', creature_size),
                       ('base animal', base_animal_facts['sizeId'])):
        if size not in _SIZE_RANKS:
            raise ValueError(f'Unknown size id {size!r} for the {name}')
    if abs(_SIZE_RANKS[creature_size] - _SIZE_RANKS[base_animal_facts['sizeId']]) > 1:
        raise ValueError('The base creature and base animal must be within one size '
                         'category (larger or smaller) of each other')


def _validate_undead_eligibility(entry, template_id, base_facts):
    """Any corporeal creature other than an undead that has a skeletal system."""
    creature_type = _type_from_facts(base_facts)
    if creature_type == 'undead':
        raise ValueError(f'The {template_id} template applies to a creature other '
                         'than an undead')
    corporeal = (base_facts or {}).get('corporeal')
    if corporeal is False:
        raise ValueError(f'The {template_id} template applies to a corporeal creature')
    if (base_facts or {}).get('hasSkeletalSystem') is False:
        raise ValueError(f'The {template_id} template needs a base creature with a '
                         'skeletal system')


def acquire_template(core, state, actor_id, template_id, *, base_facts=None,
                     base_animal_facts=None, acquisition_mode=None, cost_event=None):
    """Record one template acquisition for an actor; costs charge once.

    The caller supplies the eligibility facts (creature type and size, and
    the base animal's facts for the lycanthrope). `cost_event` — XP, level
    loss, a ritual — is stored verbatim on the acquisition event; acquiring
    the same template again refuses, so rebuilding the sheet can never
    re-charge. After a removal the template can be acquired again as a fresh
    event. Returns the actor's template state.
    """
    catalog = catalogue()
    entry = _persistent(_entry(catalog, template_id), template_id)
    modes = entry.get('acquisitionModes')
    if modes and (acquisition_mode is None or
                  acquisition_mode.casefold() not in {mode.casefold() for mode in modes}):
        raise ValueError(f'{template_id} records acquisition modes {modes}; '
                         f'confirm one (got {acquisition_mode!r})')
    actor = _actor_state(state, actor_id)
    if template_id in actor['acquiredById']:
        raise ValueError(f'{template_id} is already acquired — acquisition records '
                         'once; removal must come first')
    if not base_facts or not base_facts.get('creatureType'):
        raise ValueError('The base creature\'s facts (creature type at minimum) are '
                         'required for eligibility')
    if template_id == 'lycanthrope-common':
        _validate_lycanthropy_eligibility(entry, base_facts, base_animal_facts)
    elif template_id in ('skeleton', 'zombie'):
        _validate_undead_eligibility(entry, template_id, base_facts)
    actor['acquiredById'][template_id] = dict(
        acquisitionMode=acquisition_mode, costEvent=deepcopy(cost_event),
        baseFacts=deepcopy(base_facts),
        baseAnimalFacts=deepcopy(base_animal_facts))
    return deepcopy(actor)


def set_active_form(core, state, actor_id, form_id):
    """Select the active form for the form group the form belongs to.

    One active form per group: selecting switches the group's selection and
    nothing else — the derived contributions recompose, the build stays
    untouched (no HP, equipment, or use counters live here).
    """
    catalog = catalogue()
    form = _form(_entry(catalog, form_id), form_id)
    group = form['formGroupId']
    actor = _actor_state(state, actor_id)
    if group not in {entry_id for entry_id in actor['acquiredById']
                     if _entry(catalog, entry_id).get('formGroupId') == group} \
            and 'lycanthrope-common' not in actor['acquiredById']:
        raise ValueError(f'No acquired template provides the {group!r} form group')
    if form.get('formOf') != group:
        raise ValueError(f'{form_id} belongs to the {form.get("formOf")!r} group')
    actor['activeFormsByGroupId'][group] = form_id
    return deepcopy(actor)


def clear_active_form(core, state, actor_id, group_id):
    actor = _actor_state(state, actor_id)
    if group_id not in actor['activeFormsByGroupId']:
        raise ValueError(f'No active form in the {group_id!r} group')
    del actor['activeFormsByGroupId'][group_id]
    return deepcopy(actor)


def remove_template(core, state, actor_id, template_id, *, consequence=None):
    """Record a removal with its own consequences; the build returns whole.

    The catalogue notes removals that are not simple undos (the Necropolitan's
    spent level does not return; a Mirage Mullah can lose its template). The
    caller confirms the consequence text; it is stored on the event.
    """
    _entry(catalogue(), template_id)
    actor = _actor_state(state, actor_id)
    if template_id not in actor['acquiredById']:
        raise ValueError(f'{template_id} is not acquired')
    del actor['acquiredById'][template_id]
    for group, form_id in list(actor['activeFormsByGroupId'].items()):
        form = _entry(catalogue(), form_id)
        if form.get('formOf') == template_id:
            del actor['activeFormsByGroupId'][group]
    actor['removedEvents'].append(dict(templateId=template_id,
                                       consequence=consequence))
    return deepcopy(actor)


_ABBR = {'str': 'Str', 'dex': 'Dex', 'con': 'Con', 'int': 'Int', 'wis': 'Wis',
         'cha': 'Cha'}


def _adjustments_for(entries):
    summed = {}
    for entry in entries:
        reference = entry.get('coreV2Reference') or {}
        for adjustment in (reference.get('effectiveContributions') or {}).get('abilityAdjustments') or []:
            ability = adjustment['abbr'].lower()
            summed[ability] = summed.get(ability, 0) + adjustment['amount']
    return [dict(ability=ability, abbr=_ABBR[ability], amount=amount)
            for ability, amount in sorted(summed.items())]


def _ability_overrides(entries):
    overrides = []
    for entry in entries:
        reference = entry.get('coreV2Reference') or {}
        for change in reference.get('unsupportedAbilityChanges') or []:
            override = dict(operation=change['operation'],
                            ability=change['abbr'].lower(),
                            entryId=entry['id'])
            if change.get('value') is not None:
                override['value'] = change['value']
            overrides.append(override)
    return overrides


def _type_override(entries):
    for entry in entries:
        becomes = (entry.get('stats', {}).get('parsed') or {}).get('becomes')
        if becomes:
            return dict(typeId=becomes.lower(), entryId=entry['id'])
    return None


def _alignment_fact(entries):
    import re
    for entry in entries:
        raw = entry.get('stats', {}).get('raw') or ''
        match = re.search(r'Always ([A-Za-z ]+?)\.', raw)
        if match:
            alignment = match.group(1).strip().lower()
            if alignment in _ALIGNMENT_IDS:
                return dict(alignmentId=_ALIGNMENT_IDS[alignment],
                            raw=match.group(0), entryId=entry['id'])
    return None


def _natural_armor(entries):
    total = None
    for entry in entries:
        value = (entry.get('stats', {}).get('parsed') or {}).get('natural_armor')
        if value:
            total = (total or 0) + value
    return total


def _darkvision(entries):
    best = None
    for entry in entries:
        reference = entry.get('coreV2Reference') or {}
        value = (reference.get('effectiveContributions') or {}).get('darkvisionFeet')
        if value and (best is None or value > best):
            best = value
    return best


def _energy_resistance(entries):
    merged = {}
    for entry in entries:
        reference = entry.get('coreV2Reference') or {}
        for resistance in (reference.get('effectiveContributions') or {}).get('energyResistance') or []:
            damage = resistance.get('damageType') or resistance.get('energy') or resistance.get('type')
            amount = resistance.get('amount') if resistance.get('amount') is not None \
                else resistance.get('value')
            if damage is None or amount is None:
                raise ValueError(f'Unreadable energy resistance row in {entry["id"]}: '
                                 f'{resistance!r}')
            merged[damage] = max(merged.get(damage, amount), amount)
    return [dict(damageType=damage, amount=amount)
            for damage, amount in sorted(merged.items())]


def _level_adjustment(entries):
    total = 0
    for entry in entries:
        reference = entry.get('coreV2Reference') or {}
        contribution = (reference.get('effectiveContributions') or {}).get('levelAdjustment')
        if contribution:
            total += contribution
    return total


def _recheck_rules(entry):
    """Verbatim recheck and derived-rate rules the sheet applies, not us."""
    return list(entry.get('other_effects') or [])


def template_contributions(core, state, actor_id):
    """Compose the current layered contributions for one actor.

    Persistent template layers apply in acquisition order, then the active
    form layer. Returns the composed overlay in the race `effective` shape
    (abilityAdjustments, darkvisionFeet, energyResistance, levelAdjustment,
    naturalArmor) plus the explicit `abilityOverrides` (remove/set), the
    `creatureTypeOverride`, the `alwaysAlignment` fact, the recheck rules and
    grant suppressions carried verbatim, and the lycanthrope form facts
    (`formPhysicalScoresFrom` and the per-form damage-reduction line).
    """
    catalog = catalogue()
    actor = _actor_state(state, actor_id)
    if not actor['acquiredById']:
        raise ValueError(f'{actor_id} has no acquired templates')
    persistent = [_entry(catalog, entry_id) for entry_id in actor['acquiredById']]
    layers = [('persistentTemplate', template_id, entry)
              for template_id, entry in zip(actor['acquiredById'], persistent)]
    active_form_id = None
    form_physical = None
    form_grants = []
    for form_id in actor['activeFormsByGroupId'].values():
        form = _entry(catalog, form_id)
        layers.append(('activeForm', form_id, form))
        active_form_id = form_id
        parsed = (form.get('stats', {}).get('parsed') or {})
        if parsed.get('natural_armor'):
            form_grants.append(dict(naturalArmorBonus=parsed['natural_armor'],
                                    formId=form_id))
        if form_id in ('lycanthrope-animal-form', 'lycanthrope-hybrid-form'):
            base_animal = _base_facts(actor, 'lycanthrope-common') \
                and actor['acquiredById']['lycanthrope-common'].get('baseAnimalFacts')
            if not base_animal:
                raise ValueError('The animal and hybrid forms read the base animal\'s '
                                 'physical scores; record them at acquisition')
            form_physical = dict(scoresFrom='base-animal',
                                 baseAnimalName=base_animal.get('name'),
                                 str=base_animal.get('str'), dex=base_animal.get('dex'),
                                 con=base_animal.get('con'))
    contributions = dict(
        abilityAdjustments=_adjustments_for([entry for _, _, entry in layers]),
        abilityOverrides=_ability_overrides([entry for _, _, entry in layers]),
        creatureTypeOverride=_type_override([entry for _, _, entry in layers]),
        alwaysAlignment=_alignment_fact(persistent),
        naturalArmorBonus=_natural_armor([entry for _, _, entry in layers]),
        darkvisionFeet=_darkvision([entry for _, _, entry in layers]),
        energyResistance=_energy_resistance([entry for _, _, entry in layers]),
        levelAdjustment=_level_adjustment([entry for _, _, entry in layers]),
        formGrants=form_grants,
        activeFormId=active_form_id,
        recheckRules=[dict(entryId=entry_id, rules=_recheck_rules(entry))
                      for _, entry_id, entry in layers],
        layers=[dict(layer=layer, templateId=template_id)
                for layer, template_id, _ in layers])
    if form_physical:
        contributions['formPhysicalScores'] = form_physical
    if any(entry['id'] == 'lycanthrope-common' for entry in persistent):
        contributions['lycanthropy'] = dict(
            formsShareOneFormGroup=True,
            baseAnimalFacts=deepcopy(actor['acquiredById']['lycanthrope-common']
                                     .get('baseAnimalFacts')))
        if active_form_id in ('lycanthrope-animal-form', 'lycanthrope-hybrid-form'):
            contributions['lycanthropy']['naturalWeaponRules'] = \
                _recheck_rules(catalogue_entry(catalog, active_form_id))
    return contributions


def catalogue_entry(catalog, entry_id):
    return _entry(catalog, entry_id)


# ---------------------------------------------------------------------------
# Creature-entry derivation: templates as a creature-generation layer.
#
# The overlay engine above composes contributions for a character actor. This
# section is the other half of the same machinery: it generates a derived
# creature ENTRY from a base monster/animal/vermin record or a PC/NPC race
# record plus one template (stackable — the output is itself a valid base).
# Every mechanical delta is typed from the Monster Manual template-chapter
# rule text carried verbatim in `companions.monsterFamiliesById`
# (`creating-a-<template>`), with the family source recorded on each output.
# Fail-closed like the rest of the module: a positively-known misfit refuses,
# and an unverifiable gate is carried as a note, never silently assumed.
# ---------------------------------------------------------------------------
from fractions import Fraction
import re as _re

_TYPE_PATTERN = _re.compile(
    r'\b(Aberration|Animal|Construct|Dragon|Fey|Giant|Humanoid|Magical Beast|'
    r'Monstrous Humanoid|Ooze|Outsider|Plant|Undead|Vermin)\b')

_DIE_SIDES_ORDER = (4, 6, 8, 10, 12)

ZOMBIE_NATURAL_ARMOR_BY_SIZE = {'fine': 0, 'diminutive': 0, 'tiny': 0, 'small': 1,
                                'medium': 2, 'large': 3, 'huge': 4,
                                'gargantuan': 7, 'colossal': 11}
ZOMBIE_SLAM_BY_SIZE = {'fine': '1', 'diminutive': '1d2', 'tiny': '1d3', 'small': '1d4',
                       'medium': '1d6', 'large': '1d8', 'huge': '2d6',
                       'gargantuan': '2d8', 'colossal': '4d6'}
SKELETON_NATURAL_ARMOR_BY_SIZE = {'fine': 0, 'diminutive': 0, 'tiny': 0, 'small': 1,
                                  'medium': 2, 'large': 2, 'huge': 3,
                                  'gargantuan': 6, 'colossal': 10}
SKELETON_CLAW_BY_SIZE = {'fine': '1', 'diminutive': '1', 'tiny': '1d2', 'small': '1d3',
                         'medium': '1d4', 'large': '1d6', 'huge': '1d8',
                         'gargantuan': '2d6', 'colossal': '2d8'}
HALF_DRAGON_BITE_BY_SIZE = {'fine': '1', 'diminutive': '1d2', 'tiny': '1d3',
                            'small': '1d4', 'medium': '1d6', 'large': '1d8',
                            'huge': '2d6', 'gargantuan': '3d6', 'colossal': '4d6'}
HALF_DRAGON_CLAW_BY_SIZE = {'fine': None, 'diminutive': '1', 'tiny': '1d2',
                            'small': '1d3', 'medium': '1d4', 'large': '1d6',
                            'huge': '1d8', 'gargantuan': '2d6', 'colossal': '3d6'}
# The hybrid form's natural weapons (MM lycanthrope template table).
LYCANTHROPE_HYBRID_BY_SIZE = {'small': ('1d3', '1d4'), 'medium': ('1d4', '1d6'),
                              'large': ('1d6', '1d8'), 'huge': ('2d4', '2d6')}
# Common lycanthrope physical modifiers (animal or hybrid form).
LYCANTHROPE_ANIMAL_MODIFIERS = {
    'werebear': dict(str=16, dex=2, con=8),
    'wereboar': dict(str=4, con=6),
    'wererat': dict(dex=6, con=2),
    'weretiger': dict(str=12, dex=4, con=6),
    'werewolf': dict(str=2, dex=4, con=4),
    'dire werewolf': dict(str=14, dex=4, con=6),
    'dire wereboar': dict(str=16, con=6),
}
# CR by the base animal's Hit Dice (MM lycanthrope template).
_LYCANTHROPE_CR_BANDS = ((1, 2), (3, 3), (6, 4), (11, 5), (21, 6))

# The MM zombie CR table lists band starts (2 covers 2-3, 4 covers 4-5, 6
# covers 6-7); the source leaves HD 11 and 17 unlisted and the fall-through
# is reported in the derivation notes.
_ZOMBIE_CR_BANDS = ((Fraction(1, 2), Fraction(1, 8)), (1, Fraction(1, 4)),
                    (2, Fraction(1, 2)), (4, Fraction(1)), (6, Fraction(2)),
                    (8, Fraction(3)), (12, Fraction(4)), (15, Fraction(5)),
                    (18, Fraction(6)))
_SKELETON_CR_BANDS = ((Fraction(1, 2), Fraction(1, 6)), (1, Fraction(1, 3)),
                      (2, Fraction(1)), (4, Fraction(2)), (6, Fraction(3)),
                      (8, Fraction(4)), (10, Fraction(5)), (12, Fraction(6)),
                      (15, Fraction(7)), (18, Fraction(8)))
_CELESTIAL_CR_BANDS = ((1, 0), (4, 1), (8, 2))          # HD 3 or less / 4-7 / 8+
_HALF_CELESTIAL_CR_BANDS = ((1, 1), (6, 2), (11, 3))    # HD 5 or less / 6-10 / 11+
_HALF_FIEND_CR_BANDS = ((1, 1), (5, 2), (11, 3))        # HD 4 or less / 5-10 / 11+

# MM half-dragon: breath weapon and energy immunity by dragon variety.
DRAGON_VARIETIES = {
    'black': dict(breath='60-foot line of acid', immunity='acid'),
    'blue': dict(breath='60-foot line of lightning', immunity='electricity'),
    'green': dict(breath='30-foot cone of corrosive (acid) gas', immunity='acid'),
    'red': dict(breath='30-foot cone of fire', immunity='fire'),
    'white': dict(breath='30-foot cone of cold', immunity='cold'),
    'brass': dict(breath='60-foot line of fire', immunity='fire'),
    'bronze': dict(breath='60-foot line of lightning', immunity='electricity'),
    'copper': dict(breath='60-foot line of acid', immunity='acid'),
    'gold': dict(breath='30-foot cone of fire', immunity='fire'),
    'silver': dict(breath='30-foot cone of cold', immunity='cold'),
}

_FIENDISH_TYPES = ['aberration', 'animal', 'dragon', 'fey', 'giant', 'humanoid',
                   'magical-beast', 'monstrous-humanoid', 'ooze', 'plant', 'vermin']
_CELESTIAL_TYPES = ['aberration', 'animal', 'dragon', 'fey', 'giant', 'humanoid',
                    'magical-beast', 'monstrous-humanoid', 'plant', 'vermin']

_DERIVATION_RULES = {
    'zombie': dict(
        name='Zombie', templateType='acquired',
        ruleSource=dict(file='MONSTER MANUAL TUVWXYZ.txt', line=1165),
        namePattern='Zombie, {base}',
        eligibility='Any corporeal creature (other than an undead) that has a skeletal system.',
        refusesTypes=('undead',),
        typeAfter='undead',
        hitDice=dict(operation='drop-class-double-d12'),
        baseAttack='Base attack bonus = 1/2 Hit Dice.',
        saves='Fort +1/3 HD, Ref +1/3 HD, Will +1/2 HD + 2.',
        naturalArmor=dict(operation='increase-by-size', table=ZOMBIE_NATURAL_ARMOR_BY_SIZE),
        addedAttacks=dict(operation='slam-by-size', table=ZOMBIE_SLAM_BY_SIZE),
        addedSpecialQualities=['Damage Reduction 5/Slashing.',
                               'Single Actions Only (Ex).'],
        abilityChanges=dict(add=dict(str=2, dex=-2), remove=('con', 'int'),
                            set=dict(wis=10, cha=1)),
        crRule=dict(operation='by-hd-table', table=_ZOMBIE_CR_BANDS,
                    verbatim='Challenge Rating depends on Hit Dice, as follows: '
                             '1/2 - 1/8; 1 - 1/4; 2 - 1/2; 4 - 1; 6 - 2; 8-10 - 3; '
                             '12-14 - 4; 15-16 - 5; 18-20 - 6.'),
        levelAdjustment=None,
        alignment='Always neutral evil.',
        skills='A zombie has no skills.',
        feats='Loses all feats of the base creature and gains Toughness.',
        otherNotes=['Drops any Hit Dice from class levels (to a minimum of 1), '
                    'doubles the Hit Dice left, and raises them to d12s.',
                    'Retains natural weapons and manufactured weapon attacks; '
                    "retains none of the base creature's special attacks.",
                    'If the base creature can fly, maneuverability drops to clumsy.']),
    'skeleton': dict(
        name='Skeleton', templateType='acquired',
        ruleSource=dict(file='MONSTER MANUAL S.txt', line=361),
        namePattern='Skeleton, {base}',
        eligibility='Any corporeal creature (other than an undead) that has a skeletal system.',
        refusesTypes=('undead',),
        typeAfter='undead',
        hitDice=dict(operation='drop-class-d12'),
        baseAttack='Base attack bonus = 1/2 Hit Dice.',
        saves='Fort +1/3 HD, Ref +1/3 HD, Will +1/2 HD + 2.',
        naturalArmor=dict(operation='set-by-size', table=SKELETON_NATURAL_ARMOR_BY_SIZE),
        addedAttacks=dict(operation='claw-by-size', table=SKELETON_CLAW_BY_SIZE),
        addedSpecialQualities=['Immunity to Cold (Ex).',
                               'Damage Reduction 5/Bludgeoning.'],
        abilityChanges=dict(add=dict(dex=2), remove=('con', 'int'),
                            set=dict(wis=10, cha=1)),
        crRule=dict(operation='by-hd-table', table=_SKELETON_CR_BANDS,
                    verbatim='Challenge Rating depends on Hit Dice, as follows: '
                             '1/2 - 1/6; 1 - 1/3; 2-3 - 1; 4-5 - 2; 6-7 - 3; '
                             '8-9 - 4; 10-11 - 5; 12-14 - 6; 15-17 - 7; 18-20 - 8.'),
        levelAdjustment=None,
        alignment='Always neutral evil.',
        skills='A skeleton has no skills.',
        feats='Loses all feats of the base creature and gains Improved Initiative.',
        otherNotes=['Drops any Hit Dice gained from class levels (to a minimum of 1) '
                    'and raises the remaining Hit Dice to d12s (no doubling).',
                    'Retains natural weapons except attacks that cannot work without '
                    'flesh; a creature with hands gains one claw attack per hand.',
                    'Winged skeletons cannot use their wings to fly.']),
    'fiendish-creature': dict(
        name='Fiendish Creature', templateType='inherited',
        ruleSource=dict(file='MONSTER MANUAL DEF.txt', line=941),
        namePattern='Fiendish {base}',
        eligibility='Any corporeal aberration, animal, dragon, fey, giant, humanoid, '
                    'magical beast, monstrous humanoid, ooze, plant, or vermin of '
                    'nongood alignment.',
        eligibleTypes=_FIENDISH_TYPES,
        refusesAlignment='good',
        typeChange={'animal': 'magical-beast', 'vermin': 'magical-beast'},
        extraplanarOnMaterial=True,
        hitDice=dict(operation='unchanged'),
        naturalArmor=dict(operation='none'),
        addedSpecialAttacks=['Smite Good (Su): 1/day, extra damage equal to HD '
                             '(maximum +20) against a good foe.'],
        addedSpecialQualities=['Darkvision out to 60 feet.',
                               'Damage reduction (see HD bands: none at 1-3 HD; '
                               '5/magic at 4-11 HD; 10/magic at 12+ HD).',
                               'Resistance to cold and fire (5 at 1-7 HD; '
                               '10 at 8+ HD).',
                               'Spell resistance equal to HD + 5 (maximum 25).'],
        abilityChanges=dict(floor=dict(int=3)),
        crRule=dict(operation='plus-by-hd-bands', table=_CELESTIAL_CR_BANDS,
                    verbatim='HD 3 or less, as base creature; HD 4 to 7, as base '
                             'creature +1; HD 8 or more, as base creature +2.'),
        levelAdjustment=2,
        alignment='Always evil (any).',
        otherNotes=['Do not recalculate Hit Dice, base attack bonus, saves, or '
                    'skill points if the type changes.',
                    'If a fiendish creature gains damage reduction, its natural '
                    'weapons are treated as magic weapons.']),
    'celestial-creature': dict(
        name='Celestial Creature', templateType='inherited',
        ruleSource=dict(file='MONSTER MANUAL B.txt', line=367),
        namePattern='Celestial {base}',
        eligibility='Any corporeal aberration, animal, dragon, fey, giant, humanoid, '
                    'magical beast, monstrous humanoid, plant, or vermin of good or '
                    'neutral alignment.',
        eligibleTypes=_CELESTIAL_TYPES,
        refusesAlignment='evil',
        typeChange={'animal': 'magical-beast', 'vermin': 'magical-beast'},
        extraplanarOnMaterial=True,
        hitDice=dict(operation='unchanged'),
        naturalArmor=dict(operation='none'),
        addedSpecialAttacks=['Smite Evil (Su): 1/day, extra damage equal to HD '
                             '(maximum +20) against an evil foe.'],
        addedSpecialQualities=['Darkvision out to 60 feet.',
                               'Damage reduction (see HD bands: none at 1-3 HD; '
                               '5/magic at 4-11 HD; 10/magic at 12+ HD).',
                               'Resistance to acid, cold, and electricity '
                               '(5 at 1-7 HD; 10 at 8+ HD).',
                               'Spell resistance equal to HD + 5 (maximum 25).'],
        abilityChanges=dict(floor=dict(int=3)),
        crRule=dict(operation='plus-by-hd-bands', table=_CELESTIAL_CR_BANDS,
                    verbatim='HD 3 or less, as base creature; HD 4 to 7, as base '
                             'creature +1; HD 8 or more, as base creature +2.'),
        levelAdjustment=2,
        alignment='Always good (any).',
        otherNotes=['Do not recalculate Hit Dice, base attack bonus, saves, or '
                    'skill points if the type changes.',
                    'If a celestial creature gains damage reduction, its natural '
                    'weapons are treated as magic weapons.']),
    'half-dragon': dict(
        name='Half-Dragon', templateType='inherited',
        ruleSource=dict(file='MONSTER MANUAL HI.txt', line=231),
        namePattern='Half-Dragon {base}',
        eligibility='Any living, corporeal creature.',
        refusesTypes=('undead', 'construct'),
        typeAfter='dragon',
        hitDice=dict(operation='bump-racial-die'),
        naturalArmor=dict(operation='plus', value=4),
        addedAttacks=dict(operation='bite-claw-by-size'),
        addedSpecialAttacks=['Breath weapon ({breath}) usable once per day, '
                             '6d8 damage; Reflex save (DC 10 + 1/2 racial HD + '
                             'Con modifier) for half damage.'],
        addedSpecialQualities=['Darkvision out to 60 feet and low-light vision.',
                               'Immunity to sleep and paralysis effects.',
                               'Immunity to {immunity} (dragon variety).'],
        abilityChanges=dict(add=dict(str=8, con=2, int=2, cha=2)),
        crRule=dict(operation='plus-flat', value=2, minimum=3,
                    verbatim='Challenge Rating: Same as the base creature + 2 '
                             '(minimum 3).'),
        levelAdjustment=3,
        alignment='Same as the dragon variety.',
        requiresChoice='dragonVariety',
        otherNotes=['Increase the base creature\'s racial HD by one die size, to a '
                    'maximum of d12; do not increase class HD.',
                    'A half-dragon that is Large or larger has wings and can fly at '
                    'twice its base land speed (maximum 120 ft.) with average '
                    'maneuverability.',
                    'Natural weapons are two claws (primary) and a bite; use the '
                    'table values or the base creature\'s, whichever are greater.']),
    'half-celestial': dict(
        name='Half-Celestial', templateType='inherited',
        ruleSource=dict(file='MONSTER MANUAL HI.txt', line=153),
        namePattern='Half-Celestial {base}',
        eligibility='Any living, corporeal creature with Intelligence 4 or higher '
                    'and nonevil alignment.',
        refusesTypes=('undead', 'construct'),
        refusesAlignment='evil',
        requiresIntelligence=4,
        typeAfter='outsider',
        hitDice=dict(operation='unchanged'),
        naturalArmor=dict(operation='plus', value=1),
        addedSpecialAttacks=['Daylight (Su) at will.',
                             'Smite Evil (Su): 1/day, extra damage equal to HD '
                             '(maximum +20) against an evil foe.',
                             'Spell-like abilities by HD (1-2: protection from evil '
                             '3/day, bless; ... 19-20: resurrection); caster level '
                             'equals HD, save DC Charisma-based.'],
        addedSpecialQualities=['Darkvision out to 60 feet.',
                               'Immunity to disease.',
                               'Resistance to acid 10, cold 10, and electricity 10.',
                               'Damage reduction 5/magic (HD 11 or less) or '
                               '10/magic (HD 12 or more); natural weapons count as '
                               'magic weapons.',
                               'Spell resistance equal to HD + 10 (maximum 35).',
                               '+4 racial bonus on Fortitude saves against poison.'],
        abilityChanges=dict(add=dict(str=4, dex=2, con=4, int=2, wis=4, cha=4)),
        crRule=dict(operation='plus-by-hd-bands', table=_HALF_CELESTIAL_CR_BANDS,
                    verbatim='HD 5 or less, as base creature +1; HD 6 to 10, as '
                             'base creature +2; HD 11 or more, as base creature +3.'),
        levelAdjustment=4,
        alignment='Always good (any).',
        otherNotes=['Type changes to outsider (normally native); do not '
                    'recalculate HD, base attack bonus, or saves.',
                    'Has feathered wings and can fly at twice the base land speed '
                    '(good maneuverability).']),
    'half-fiend': dict(
        name='Half-Fiend', templateType='inherited',
        ruleSource=dict(file='MONSTER MANUAL HI.txt', line=338),
        namePattern='Half-Fiend {base}',
        eligibility='Any living, corporeal creature with Intelligence 4 or more '
                    'and nongood alignment.',
        refusesTypes=('undead', 'construct'),
        refusesAlignment='good',
        requiresIntelligence=4,
        typeAfter='outsider',
        hitDice=dict(operation='unchanged'),
        naturalArmor=dict(operation='plus', value=1),
        addedAttacks=dict(operation='bite-claw-by-size'),
        addedSpecialAttacks=['Smite Good (Su): 1/day, extra damage equal to HD '
                             '(maximum +20) against a good foe.',
                             'Spell-like abilities by HD (1-2: darkness 3/day; '
                             '... 19-20: destruction); caster level equals HD, '
                             'save DC Charisma-based.'],
        addedSpecialQualities=['Darkvision out to 60 feet.',
                               'Immunity to poison.',
                               'Resistance to acid 10, cold 10, electricity 10, '
                               'and fire 10.',
                               'Damage reduction 5/magic (HD 11 or less) or '
                               '10/magic (HD 12 or more); natural weapons count as '
                               'magic weapons.',
                               'Spell resistance equal to HD + 10 (maximum 35).'],
        abilityChanges=dict(add=dict(str=4, dex=4, con=2, int=4, cha=2)),
        crRule=dict(operation='plus-by-hd-bands', table=_HALF_FIEND_CR_BANDS,
                    verbatim='HD 4 or less, as base creature +1; HD 5 to 10, as '
                             'base creature +2; HD 11 or more, as base creature +3.'),
        levelAdjustment=4,
        alignment='Always evil (any).',
        otherNotes=['Type changes to outsider (normally native); do not '
                    'recalculate HD, base attack bonus, or saves.',
                    'Has bat wings and can fly at the base land speed (average '
                    'maneuverability) unless the base creature has a better fly '
                    'speed.']),
    'ghost': dict(
        name='Ghost', templateType='acquired',
        ruleSource=dict(file='MONSTER MANUAL G.txt', line=221),
        namePattern='Ghost ({base})',
        eligibility='Any aberration, animal, dragon, giant, humanoid, magical beast, '
                    'monstrous humanoid, or plant with a Charisma score of at least 6.',
        eligibleTypes=['aberration', 'animal', 'dragon', 'giant', 'humanoid',
                       'magical-beast', 'monstrous-humanoid', 'plant'],
        requiresCharisma=6,
        typeAfter='undead',
        typeSubtypeAfter='incorporeal',
        hitDice=dict(operation='raise-d12'),
        baseAttack='Do not recalculate base attack bonus, saves, or skill points.',
        naturalArmor=dict(operation='none'),
        addedSpecialAttacks=['Manifestation (Su) (every ghost); plus one to three of: '
                             'Corrupting Gaze, Corrupting Touch, Draining Touch, '
                             'Frightful Moan, Horrific Appearance, Malevolence, '
                             'Telekinesis.'],
        addedSpecialQualities=['Rejuvenation (Su): returns after destruction with a '
                               'successful level check (1d20 + HD) against DC 16.',
                               'Turn Resistance (Ex): +4.',
                               'Fly speed 30 feet (perfect) unless the base creature '
                               'has a higher fly speed.',
                               'Natural armor applies only to ethereal encounters; '
                               'manifested, a deflection bonus equal to the Charisma '
                               'modifier or +1, whichever is higher.'],
        abilityChanges=dict(add=dict(cha=4), remove=('con',)),
        crRule=dict(operation='plus-flat', value=2,
                    verbatim='Challenge Rating: Same as the base creature + 2.'),
        levelAdjustment=5,
        alignment='Any.',
        skills='+8 racial bonus on Hide, Listen, Search, and Spot checks.',
        otherNotes=['Hit Dice: all current and future Hit Dice become d12s.',
                    'Physical-contact attacks do not affect nonethereal creatures '
                    'while manifested.']),
    'lich': dict(
        name='Lich', templateType='acquired',
        ruleSource=dict(file='MONSTER MANUAL JKL.txt', line=296),
        namePattern='Lich ({base})',
        eligibility='Any humanoid creature that can create the required phylactery '
                    '(liches of other kinds of creatures use different templates).',
        eligibleTypes=['humanoid'],
        typeAfter='undead',
        hitDice=dict(operation='raise-d12'),
        baseAttack='Do not recalculate base attack bonus, saves, or skill points.',
        naturalArmor=dict(operation='at-least', value=5),
        addedSpecialAttacks=['Touch attack (negative energy, 1d8+5 damage to living '
                             'creatures; Will save, DC 10 + 1/2 HD + Cha modifier, '
                             'halves).',
                             'Fear Aura (Su): creatures of less than 5 HD within '
                             '60 feet must save or be affected as by a fear spell.',
                             'Paralyzing Touch (Su): living creatures hit must save '
                             '(Fortitude) or be permanently paralyzed.',
                             'Spells: casts any spells it could cast while alive.'],
        addedSpecialQualities=['Turn Resistance (Ex): +4.',
                               'Damage Reduction (Su): 15/bludgeoning and magic; '
                               'natural weapons count as magic weapons.',
                               'Immunities (Ex): cold, electricity, polymorph, and '
                               'mind-affecting attacks.'],
        abilityChanges=dict(add=dict(int=2, wis=2, cha=2), remove=('con',)),
        crRule=dict(operation='plus-flat', value=2,
                    verbatim='Challenge Rating: Same as the base creature + 2.'),
        levelAdjustment=4,
        alignment='Any evil.',
        skills='+8 racial bonus on Hide, Listen, Move Silently, Search, Sense Motive, '
               'and Spot checks.',
        otherNotes=['Requires a phylactery (The Lich\'s Phylactery).',
                    'Save DCs: 10 + 1/2 HD + Cha modifier unless otherwise noted.']),
    'vampire': dict(
        name='Vampire', templateType='acquired',
        ruleSource=dict(file='MONSTER MANUAL TUVWXYZ.txt', line=597),
        namePattern='Vampire ({base})',
        eligibility='Any humanoid or monstrous humanoid creature.',
        eligibleTypes=['humanoid', 'monstrous-humanoid'],
        typeAfter='undead',
        typeSubtypeAfter='augmented humanoid or monstrous humanoid',
        hitDice=dict(operation='raise-d12'),
        baseAttack='Do not recalculate base attack bonus, saves, or skill points.',
        naturalArmor=dict(operation='plus', value=6),
        addedAttacks=dict(operation='slam-by-size', table=ZOMBIE_SLAM_BY_SIZE),
        addedSpecialAttacks=['Blood Drain (Ex): 1d4 Constitution drain per round on a '
                             'pin; +5 temporary hit points per attack.',
                             'Children of the Night (Su): 1/day, 1d6+1 rat swarms, '
                             '1d4+1 bat swarms, or 3d6 wolves (arrive in 2d6 rounds, '
                             'serve 1 hour).',
                             'Dominate (Su): gaze-like, standard action, range 30 feet, '
                             'as dominate person (caster level 12th).',
                             'Create Spawn (Su): humanoids or monstrous humanoids slain '
                             'by energy drain rise as vampire spawn 1d4 days after '
                             'burial; Con-drained victims return as spawn (4 HD or less) '
                             'or vampires (5+ HD); enslaved spawn max twice the '
                             'vampire\'s Hit Dice.',
                             'Energy Drain (Su): slam (or any natural weapon) bestows '
                             'two negative levels; +5 temporary hit points each.'],
        addedSpecialQualities=['Alternate Form (Su): bat, dire bat, wolf, or dire wolf.',
                               'Damage Reduction (Su): 10/silver and magic; natural '
                               'weapons count as magic weapons.',
                               'Fast Healing (Ex): 5 (at least 1 hp; 0 hp forces '
                               'gaseous form and a return to the coffin within 2 hours).',
                               'Gaseous Form (Su) at will (caster level 5th), fly 20 feet '
                               '(perfect).',
                               'Resistances (Ex): cold 10, electricity 10.',
                               'Spider Climb (Ex).',
                               'Turn Resistance (Ex): +4.'],
        abilityChanges=dict(add=dict(str=6, dex=4, int=2, wis=2, cha=4), remove=('con',)),
        crRule=dict(operation='plus-flat', value=2,
                    verbatim='Challenge Rating: Same as the base creature +2.'),
        levelAdjustment=8,
        alignment='Always evil (any).',
        skills='+8 racial bonus on Bluff, Hide, Listen, Move Silently, Search, Sense '
               'Motive, and Spot checks.',
        feats='Gains Alertness, Combat Reflexes, Dodge, Improved Initiative, and '
              'Lightning Reflexes (if prerequisites are met and not already held).',
        otherNotes=['Slam damage: use the size table or the base creature\'s, '
                    'whichever is better.']),
    'lycanthrope-common': dict(
        name='Lycanthrope', templateType='inherited-or-acquired',
        ruleSource=dict(file='MONSTER MANUAL JKL.txt', line=809),
        namePattern='Lycanthrope ({base})',
        eligibility='Any humanoid or giant, with a base animal within one size category.',
        eligibleTypes=['humanoid', 'giant'],
        requiresBaseAnimal=True,
        typeAfter=None,  # unchanged; gains the shapechanger subtype
        typeSubtypeAfter='shapechanger',
        hitDice=dict(operation='add-animal-hd'),
        baseAttack='Add the base animal\'s base attack bonus to the base creature\'s.',
        naturalArmor=dict(operation='plus', value=2),
        addedAttacks=dict(operation='hybrid-claw-bite'),
        addedSpecialAttacks=['Curse of Lycanthropy (Su): natural lycanthropes only; '
                             'DC 15 Fortitude save on a bite in animal or hybrid form '
                             '(victim must be within one size category).'],
        addedSpecialQualities=['Alternate Form (Su): specific animal and a hybrid form; '
                               'adds the animal\'s physical ability modifiers in animal '
                               'or hybrid form.',
                               'Lycanthropic Empathy (Ex): +4 racial bonus influencing '
                               'the base animal\'s attitude.',
                               'Low-Light Vision (Ex) and Scent (Ex) in any form.',
                               'Damage Reduction (Ex, animal or hybrid form only): '
                               '5/silver (afflicted) or 10/silver (natural).'],
        abilityChanges=dict(add=dict(wis=2)),
        crRule=dict(operation='by-animal-hd-bands', table=_LYCANTHROPE_CR_BANDS,
                    verbatim='Challenge Rating: by class level or base creature, '
                             'modified by the base animal HD: 1-2 HD, +2; 3-5 HD, +3; '
                             '6-10 HD, +4; 11-20 HD, +5; 21+ HD, +6.'),
        levelAdjustment=None,  # variant-dependent: +2 afflicted, +3 natural
        alignment='Any.',
        feats='Adds the base animal\'s feats; gains Iron Will as a bonus feat.',
        otherNotes=['Hit Dice and saving throws: base creature plus base animal '
                    '(Con modifiers per form).',
                    'A lycanthrope spellcaster cannot cast spells with verbal, '
                    'somatic, or material components in animal form, or with verbal '
                    'components in hybrid form.']),
}


def derivation_rules(template_id):
    rules = _DERIVATION_RULES.get(template_id)
    if rules is None:
        raise ValueError(f'No derivation rules for template {template_id!r}; the '
                         f'deriver covers {sorted(_DERIVATION_RULES)}')
    return rules


def _norm_type(label):
    return label.lower().replace(' ', '-')


def _creature_type_of(rec):
    if rec.get('typeAfterTemplate'):
        return _norm_type(rec['typeAfterTemplate'])
    if rec.get('typeId'):
        return _norm_type(str(rec['typeId']))
    match = _TYPE_PATTERN.search(rec.get('classification') or '')
    if not match:
        raise ValueError(f'Cannot read the creature type from {rec.get("name")!r}; '
                         f'answer the eligibility gates yourself')
    return _norm_type(match.group(1))


def _size_of(rec):
    size = rec.get('sizeId') or rec.get('size')
    if isinstance(size, dict):
        size = size.get('id') or size.get('name')
    if not size:
        raise ValueError(f'Cannot read the size of {rec.get("name")!r}')
    return str(size).lower()


_HD_TEXT = _re.compile(r'([¼½¾]?)(\d*)d(\d+)([+-]\d+)?')


def _hit_dice_of(rec):
    """(count, sides, bonus_text, hit_points, source_text) — fractional Hit
    Dice round up to one die, as in the summon resolver, and the fraction is
    reported in the derivation notes."""
    hd = rec.get('hitDice')
    if isinstance(hd, dict) and hd.get('count'):
        return (int(hd['count']), int(hd['sides']), str(hd.get('bonus') or ''),
                hd.get('hitPoints'), rec.get('hitDiceText') or
                f'{hd["count"]}d{hd["sides"]}{hd.get("bonus") or ""}')
    text = rec.get('hitDiceText') or ''
    match = _HD_TEXT.search(text)
    if not match:
        raise ValueError(f'Cannot read Hit Dice from {text!r}')
    fraction, count, sides, bonus = match.groups()
    count_value = int(count) if count else 0
    if fraction:
        count_value = max(count_value, 1)
    return count_value, int(sides), bonus or '', None, text


def _to_fraction(value):
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    text = str(value).strip().replace('¼', '1/4').replace('½', '1/2') \
                        .replace('¾', '3/4')
    if '/' in text:
        numerator, denominator = text.split('/', 1)
        return Fraction(int(numerator), int(denominator))
    return Fraction(text)


def _cr_of(rec):
    if rec.get('challengeRating') is not None:
        return _to_fraction(rec['challengeRating'])
    match = _re.search(r'CR\s+([0-9]+(?:\.[0-9]+)?|\d+/\d+|[¼½¾])',
                       rec.get('classification') or '')
    if not match:
        return None
    return _to_fraction(match.group(1))


def _fmt_cr(value):
    if value is None:
        return None
    if value.denominator == 1:
        return str(value.numerator)
    if value.denominator in (2, 3, 4, 6, 8, 10):
        return f'{value.numerator}/{value.denominator}'
    return f'{float(value):g}'


def _fmt_hit_dice(count, sides, bonus):
    return f'{count}d{sides}{bonus}'


def _natural_armor_of(rec):
    if isinstance(rec.get('naturalArmor'), int):
        return rec['naturalArmor']
    components = ((rec.get('armorClass') or {}).get('components') or
                  rec.get('armorClassText') or '')
    match = _re.search(r'([+-]\d+)\s*natural', components)
    if match:
        return int(match.group(1))
    return None


def _band(table, hit_dice):
    """Pick the highest band whose start is at or below hit_dice."""
    chosen = None
    for start, value in table:
        if hit_dice >= start:
            chosen = (start, value)
    return chosen


def _ability_scores_of(rec):
    return rec.get('abilityScoresAfter') or rec.get('abilityScores') or None


def _apply_abilities(scores, changes):
    """Return (after, applied, overrides) — adjustments sum, removals and sets
    stay explicit operations, never disguised as zeros."""
    after = dict(scores) if scores else None
    applied, overrides = [], []
    for ability, amount in sorted((changes.get('add') or {}).items()):
        applied.append(dict(ability=ability, amount=amount))
        if after is not None:
            after[ability] = after.get(ability, 0) + amount
    for ability in changes.get('remove') or ():
        overrides.append(dict(operation='remove', ability=ability))
        if after is not None:
            after.pop(ability, None)
    for ability, value in sorted((changes.get('set') or {}).items()):
        overrides.append(dict(operation='set', ability=ability, value=value))
        if after is not None:
            after[ability] = value
    for ability, value in sorted((changes.get('floor') or {}).items()):
        if after is not None and (after.get(ability) or 0) < value:
            overrides.append(dict(operation='set', ability=ability, value=value,
                                  reason='template Intelligence minimum'))
            after[ability] = value
        elif after is None:
            overrides.append(dict(operation='floor', ability=ability, value=value))
    return after, applied, overrides


def _gate(rules, type_id, size, scores, base_alignment_axis, rec):
    """Fail closed on positively-known misfits; carry unverifiable gates as
    notes rather than guessing."""
    notes = []
    refuses = rules.get('refusesTypes') or ()
    if type_id in refuses:
        raise ValueError(f'The {rules["name"]} template does not apply to '
                         f'{type_id} creatures')
    eligible = rules.get('eligibleTypes')
    if eligible and type_id not in eligible:
        raise ValueError(f'The {rules["name"]} template does not apply to '
                         f'{type_id} creatures')
    if rules.get('refusesAlignment') and base_alignment_axis == rules['refusesAlignment']:
        raise ValueError(f'The {rules["name"]} template does not apply to '
                         f'{rules["refusesAlignment"]} creatures')
    required = rules.get('requiresIntelligence')
    if required is not None:
        intelligence = (scores or {}).get('int')
        if intelligence is None:
            notes.append('Intelligence score not stated on the base record; the '
                         f'template needs Intelligence {required} or higher.')
        elif intelligence < required:
            raise ValueError(f'The {rules["name"]} template needs Intelligence '
                             f'{required} or higher (base has {intelligence})')
    if rec.get('corporeal') is False or rec.get('hasSkeletalSystem') is False:
        raise ValueError(f'The {rules["name"]} template needs a corporeal base '
                         f'creature with a skeletal system')
    if base_alignment_axis is None and rules.get('refusesAlignment'):
        notes.append('Base alignment not stated; alignment eligibility '
                     'unverified.')
    if rec.get('corporeal') is None and 'corporeal' in rules.get('eligibility', ''):
        notes.append('Corporeality not stated on the base record; assumed '
                     'corporeal.')
    return notes


def derive_creature(base, template_id, *, name=None, dragonVariety=None,
                    baseAlignmentAxis=None, base_animal=None, variant=None):
    """Generate a derived creature entry from a base record plus one template.

    `base` is any corpus creature record (monstersById, creaturesById,
    animalsById, verminById, ...) or a previous derivation output - the result
    is itself a valid base, so templates stack in order. The base record is
    never mutated. `dragonVariety` is required by the half-dragon template
    (breath weapon and immunity depend on it); `base_animal` and `variant`
    ('natural' or 'afflicted') by the lycanthrope template.
    """
    rules = derivation_rules(template_id)
    if rules.get('requiresChoice') == 'dragonVariety':
        if not dragonVariety:
            raise ValueError('The half-dragon template needs a dragonVariety '
                             '(breath weapon and immunity depend on it)')
        if dragonVariety not in DRAGON_VARIETIES:
            raise ValueError(f'Unknown dragon variety {dragonVariety!r}; '
                             f'{sorted(DRAGON_VARIETIES)}')
    if rules.get('requiresBaseAnimal'):
        if base_animal is None:
            raise ValueError('The lycanthrope template needs the base animal record '
                             '(form, Hit Dice, and physical scores come from it)')
        if variant not in ('natural', 'afflicted'):
            raise ValueError("The lycanthrope template needs variant='natural' or "
                             "'afflicted' (damage reduction and level adjustment "
                             'depend on it)')
    variety = DRAGON_VARIETIES.get(dragonVariety or '')
    base_name = base.get('name') or base.get('id') or 'unnamed creature'
    type_id = _creature_type_of(base)
    size = _size_of(base)
    scores = _ability_scores_of(base)
    count, sides, bonus, hit_points, hd_text = _hit_dice_of(base)
    base_cr = _cr_of(base)
    notes = _gate(rules, type_id, size, scores, baseAlignmentAxis, base)

    # Hit Dice
    operation = rules['hitDice']['operation']
    hd_after = dict(count=count, sides=sides, bonus=bonus, hitPoints=hit_points)
    if operation == 'drop-class-double-d12':
        hd_after.update(count=count * 2, sides=12, bonus='', hitPoints=None)
        notes.append(rules['otherNotes'][0])
        notes.append('Hit-point bonus dropped: undead have no Constitution.')
    elif operation == 'drop-class-d12':
        # Undead have no Constitution — the base hit-point bonus (the old Con
        # bonus) no longer applies.
        hd_after.update(sides=12, bonus='', hitPoints=None)
        notes.append(rules['otherNotes'][0])
        notes.append('Hit-point bonus dropped: undead have no Constitution.')
    elif operation == 'bump-racial-die':
        bigger = [d for d in _DIE_SIDES_ORDER if d > sides]
        hd_after['sides'] = min(bigger) if bigger else 12
        hd_after['hitPoints'] = None
        notes.append('Racial Hit Dice raised one die size (class HD unchanged); '
                     'hit points are not recalculated.')
    elif operation == 'raise-d12':
        # Ghost, lich, vampire: all current and future Hit Dice become d12s
        # (class levels are kept - unlike the zombie's class drop).
        hd_after.update(sides=12, hitPoints=None)
        notes.append('All Hit Dice raised to d12s (class levels kept); hit-point '
                     'bonus dropped - undead have no Constitution.')
    elif operation == 'add-animal-hd':
        animal_count, _, _, _, animal_text = _hit_dice_of(base_animal)
        hd_after['count'] = count + animal_count
        hd_after['hitPoints'] = None
        notes.append(f'Hit Dice: base creature plus the base animal ({animal_text}); '
                     'Con modifiers apply per form.')

    # Type
    type_change = rules.get('typeChange') or {}
    type_after = type_change.get(type_id, type_id) if type_change \
        else (rules.get('typeAfter') or type_id)
    classification_after = (f'{size.title()} {type_after.replace("-", " ").title()}'
                            f' — derived from {base_name}')

    # Abilities
    after, applied, overrides = _apply_abilities(scores, rules.get('abilityChanges') or {})

    # Natural armor
    armor_rule = rules.get('naturalArmor') or dict(operation='none')
    base_armor = _natural_armor_of(base)
    armor_change, armor_after = None, None
    if armor_rule['operation'] == 'increase-by-size':
        armor_change = armor_rule['table'][size]
        armor_after = (base_armor + armor_change) if base_armor is not None else None
    elif armor_rule['operation'] == 'set-by-size':
        armor_change = armor_rule['table'][size]
        armor_after = armor_change
    elif armor_rule['operation'] == 'plus':
        armor_change = armor_rule['value']
        armor_after = (base_armor + armor_change) if base_armor is not None else None
    elif armor_rule['operation'] == 'at-least':
        floor = armor_rule['value']
        armor_after = max(base_armor, floor) if base_armor is not None else floor
        armor_change = (armor_after - base_armor) if base_armor is not None else None

    # Added attacks
    added_attacks = []
    attack_rule = rules.get('addedAttacks')
    if attack_rule and attack_rule['operation'] == 'slam-by-size':
        added_attacks.append(dict(name='Slam', damageDice=attack_rule['table'][size]))
    elif attack_rule and attack_rule['operation'] == 'claw-by-size':
        added_attacks.append(dict(name='Claw', count=1,
                                  damageDice=attack_rule['table'][size],
                                  note='One claw per hand; full attack uses each.'))
    elif attack_rule and attack_rule['operation'] == 'hybrid-claw-bite':
        animal_size = _size_of(base_animal)
        hybrid_size = size if _SIZE_RANKS.get(size, 4) >= _SIZE_RANKS.get(animal_size, 4) \
            else animal_size
        claw, bite = LYCANTHROPE_HYBRID_BY_SIZE.get(
            hybrid_size, LYCANTHROPE_HYBRID_BY_SIZE['medium'])
        added_attacks.append(dict(name='Claw', count=2, damageDice=claw,
                                  note=f'Hybrid form ({hybrid_size}).'))
        added_attacks.append(dict(name='Bite', damageDice=bite,
                                  note='Secondary attack; hybrid form.'))
    elif attack_rule and attack_rule['operation'] == 'bite-claw-by-size':
        added_attacks.append(dict(name='Bite', damageDice=HALF_DRAGON_BITE_BY_SIZE[size]))
        claw = HALF_DRAGON_CLAW_BY_SIZE[size]
        if claw:
            added_attacks.append(dict(name='Claw', count=2, damageDice=claw,
                                      note='Claws are the primary natural weapon.'))

    # Challenge Rating
    cr_rule = rules.get('crRule') or {}
    cr_after, cr_note = base_cr, None
    if cr_rule.get('operation') == 'by-hd-table':
        start, cr_after = _band(cr_rule['table'], hd_after['count'])
        cr_note = f'CR set by Hit Dice ({hd_after["count"]} HD → {_fmt_cr(cr_after)}).'
        zombie_gaps = (11, 17) if template_id == 'zombie' else ()
        if hd_after['count'] in zombie_gaps:
            notes.append(f'HD {hd_after["count"]} is unlisted in the source CR '
                         'table; the nearest lower band is used.')
    elif cr_rule.get('operation') == 'plus-by-hd-bands':
        _, adjustment = _band(cr_rule['table'], count)
        cr_after = (base_cr + adjustment) if base_cr is not None else None
        cr_note = f'CR {"" if base_cr is None else _fmt_cr(base_cr)} + {adjustment} by HD.'
    elif cr_rule.get('operation') == 'by-animal-hd-bands':
        animal_count = _hit_dice_of(base_animal)[0]
        adjustment = next(value for start, value in reversed(cr_rule['table'])
                          if animal_count >= start)
        cr_after = (base_cr + adjustment) if base_cr is not None else None
        cr_note = f'CR +{adjustment} (base animal {animal_count} HD).'
    elif cr_rule.get('operation') == 'plus-flat':
        if base_cr is not None:
            cr_after = max(base_cr + cr_rule['value'], Fraction(cr_rule.get('minimum', 0)))
        cr_note = cr_rule.get('verbatim')

    # Filled rule texts
    def _fill(text):
        return text.format(breath=(variety or {}).get('breath', ''),
                           immunity=(variety or {}).get('immunity', ''))

    added_special_attacks = [_fill(t) for t in rules.get('addedSpecialAttacks') or []]
    added_special_qualities = [_fill(t) for t in rules.get('addedSpecialQualities') or []]
    notes.extend(rules.get('otherNotes') or [])

    record = dict(
        id=_re.sub(r'[^a-z0-9]+', '-', (name or rules['namePattern'].format(
            base=base_name)).lower()).strip('-'),
        name=name or rules['namePattern'].format(base=base_name),
        derived=True,
        automation='derived',
        templateId=template_id,
        templateName=rules['name'],
        templateType=rules['templateType'],
        baseCreature=dict(id=base.get('id'), name=base_name,
                          source=base.get('source')),
        ruleSource=rules['ruleSource'],
        sizeId=size,
        typeAfterTemplate=type_after,
        classificationAfter=classification_after,
        hitDice=dict(count=hd_after['count'], sides=hd_after['sides'],
                     bonus=hd_after['bonus'], hitPoints=hd_after['hitPoints'],
                     derived=True),
        hitDiceText=_fmt_hit_dice(hd_after['count'], hd_after['sides'],
                                  hd_after['bonus']),
        originalHitDiceText=hd_text,
        abilityScoresAfter=after,
        abilityAdjustments=applied,
        abilityOverrides=overrides,
        naturalArmorBonusChange=armor_change,
        naturalArmorAfter=armor_after,
        addedAttacks=added_attacks,
        addedSpecialAttacks=added_special_attacks,
        addedSpecialQualities=added_special_qualities,
        challengeRating=_fmt_cr(cr_after),
        challengeRatingNote=cr_note,
        levelAdjustment=rules['levelAdjustment'],
        alignmentAfter=rules['alignment'],
        skills=rules.get('skills'),
        feats=rules.get('feats'),
        grantsSuppressed=(['all skills', 'all feats'] if template_id in ('zombie', 'skeleton')
                          else []),
        recheckRules=[entry for entry in (rules.get('baseAttack'), rules.get('saves'))
                      if entry],
        eligibility=rules['eligibility'],
        eligibilityNotes=notes,
    )
    if dragonVariety:
        record['dragonVariety'] = dragonVariety
    if rules.get('typeSubtypeAfter'):
        record['typeSubtypeAfter'] = rules['typeSubtypeAfter']
    if template_id == 'lycanthrope-common':
        record['variant'] = variant
        record['levelAdjustment'] = 3 if variant == 'natural' else 2
        record['levelAdjustmentNote'] = (
            'Level adjustment: same as the base creature +2 (afflicted) or +3 '
            '(natural); in addition, character level increases by the base '
            "animal's racial Hit Dice.")
        record['baseAnimal'] = dict(id=base_animal.get('id'),
                                    name=base_animal.get('name'),
                                    source=base_animal.get('source'))
        modifiers = (LYCANTHROPE_ANIMAL_MODIFIERS.get((base_animal.get('name') or '').lower())
                     or {})
        if modifiers:
            record['animalFormAbilityModifiers'] = dict(modifiers)
        elif _ability_scores_of(base_animal):
            # The animal's ability score minus 10 or 11, i.e. its standard
            # ability modifier.
            record['animalFormAbilityModifiers'] = {
                ability: (score - 10) // 2
                for ability, score in _ability_scores_of(base_animal).items()
                if ability in ('str', 'dex', 'con')}
            record['eligibilityNotes'].append(
                'Animal-form physical modifiers computed as the animal ability '
                'score minus 10 or 11 (standard ability modifiers).')
    return record


def derive_creature_from_race(race, template_id, *, name=None, dragonVariety=None,
                              baseAlignmentAxis=None):
    """Generate a derived PC/NPC race view from a progression.races record plus
    one template. Level adjustment sums (never counted as Hit Dice), ability
    adjustments sum into the race `effective` shape, and removals/sets stay
    explicit — the same composition contract as the actor overlay engine."""
    if isinstance(race, str):
        races = load_core()['progression']['races']
        race = next((r for r in races if r.get('id') == race), None)
        if race is None:
            raise ValueError(f'Unknown race {race!r}')
    rules = derivation_rules(template_id)
    if rules.get('requiresChoice') == 'dragonVariety' and not dragonVariety:
        raise ValueError('The half-dragon template needs a dragonVariety')
    effective = race.get('effective') or race.get('own') or {}
    type_info = effective.get('creatureType') or {}
    type_id = _norm_type(type_info.get('type') or 'humanoid')
    size = str(race.get('sizeId') or 'medium').lower()
    scores = None  # PC/NPC ability scores come from the build, not the race
    notes = _gate(rules, type_id, size, scores, baseAlignmentAxis, dict(race))

    race_adjustments = {(_re.sub(r'[^a-z]', '', (row.get('ability') or row.get('abbr') or ''))): row['amount']
                        for row in effective.get('abilityAdjustments') or []}
    merged_add = dict(race_adjustments)
    for ability, amount in (rules.get('abilityChanges') or {}).get('add', {}).items():
        merged_add[ability] = merged_add.get(ability, 0) + amount
    adjustments = [dict(ability=ability, amount=amount)
                   for ability, amount in sorted(merged_add.items())]
    _, _, overrides = _apply_abilities(None, rules.get('abilityChanges') or {})

    base_la = (effective.get('levelAdjustment')
               if effective.get('levelAdjustment') is not None
               else race.get('levelAdjustment')) or 0
    template_la = rules['levelAdjustment']
    if template_la is None:
        level_adjustment = '—'
        notes.append('Level Adjustment — (mindless undead are not PC options).')
    else:
        level_adjustment = base_la + template_la

    type_change = rules.get('typeChange') or {}
    type_after = type_change.get(type_id, type_id) if type_change \
        else rules.get('typeAfter', type_id)
    variety = DRAGON_VARIETIES.get(dragonVariety or '')
    record = dict(
        id=_re.sub(r'[^a-z0-9]+', '-', (name or rules['namePattern'].format(
            base=race.get('name') or race.get('id'))).lower()).strip('-'),
        name=name or rules['namePattern'].format(base=race.get('name') or race.get('id')),
        derived=True,
        automation='derived',
        baseKind='race',
        baseRace=dict(id=race.get('id'), name=race.get('name'),
                      source=race.get('source')),
        templateId=template_id,
        templateName=rules['name'],
        templateType=rules['templateType'],
        ruleSource=rules['ruleSource'],
        sizeId=size,
        typeAfterTemplate=type_after,
        abilityAdjustments=adjustments,
        abilityOverrides=overrides,
        levelAdjustment=level_adjustment,
        addedSpecialAttacks=[t.format(breath=(variety or {}).get('breath', ''),
                                      immunity=(variety or {}).get('immunity', ''))
                             for t in rules.get('addedSpecialAttacks') or []],
        addedSpecialQualities=[t.format(breath=(variety or {}).get('breath', ''),
                                        immunity=(variety or {}).get('immunity', ''))
                               for t in rules.get('addedSpecialQualities') or []],
        alignmentAfter=rules['alignment'],
        challengeRatingNote='PC/NPC characters carry no Challenge Rating; the '
                            "template's CR rule: " +
                            (rules.get('crRule') or {}).get('verbatim', ''),
        eligibility=rules['eligibility'],
        eligibilityNotes=notes,
    )
    if dragonVariety:
        record['dragonVariety'] = dragonVariety
    return record


def base_facts_from_race(race):
    """Adapt a progression.races record to the eligibility facts the actor
    overlay engine (acquire_template) takes — PC/NPC races flow through the
    same gates as hand-supplied facts."""
    if isinstance(race, str):
        races = load_core()['progression']['races']
        race = next((r for r in races if r.get('id') == race), None)
        if race is None:
            raise ValueError(f'Unknown race {race!r}')
    effective = race.get('effective') or race.get('own') or {}
    type_info = effective.get('creatureType') or {}
    return dict(name=race.get('name'),
                creatureType=_norm_type(type_info.get('type') or 'humanoid'),
                sizeId=str(race.get('sizeId') or 'medium').lower(),
                corporeal=True, hasSkeletalSystem=True)


if __name__ == '__main__':
    # On-demand generation: python tools/creature_templates.py derive <template>
    # <base-creature-id> [--variety gold] [--name NAME] [--race RACE_ID]
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(description='Derive a templated creature entry')
    sub = parser.add_subparsers(dest='command', required=True)
    derive = sub.add_parser('derive')
    derive.add_argument('template_id')
    derive.add_argument('base_id')
    derive.add_argument('--variety', help='dragon variety for half-dragon')
    derive.add_argument('--name', help='override the derived name')
    derive.add_argument('--race', action='store_true',
                        help='read the base as a progression.races id')
    args = parser.parse_args()
    if args.race:
        record = derive_creature_from_race(args.base_id, args.template_id,
                                           name=args.name,
                                           dragonVariety=args.variety)
    else:
        core = load_core()
        companions = core['companions']
        base = None
        for collection in ('creaturesById', 'monstersById', 'summonCreaturesById',
                           'undeadCreaturesById', 'animalsById', 'verminById',
                           'feyById', 'outsidersById', 'improvedFamiliarOptionsById',
                           'templatedCreaturesById'):
            base = (companions.get(collection) or {}).get(args.base_id)
            if base is not None:
                break
        if base is None:
            print(f'Unknown base creature {args.base_id!r}', file=sys.stderr)
            sys.exit(1)
        record = derive_creature(base, args.template_id, name=args.name,
                                 dragonVariety=args.variety)
    print(json.dumps(record, indent=2, ensure_ascii=False))


# The 'X Characters' player-facing rules per template (MM sections), typed for
# the character engine: what changes when the template is a PC/NPC race layer.
_AS_CHARACTERS = {
    'half-celestial': dict(
        familyId='half-celestial-characters',
        ruleSource=dict(file='MONSTER MANUAL HI.txt', line=209),
        summary='Half-celestial humanoids often have a character class, preferring '
                'bard, cleric, fighter, and paladin; nonhumanoids are sometimes '
                'clerics or paladins. Half-celestial clerics serve good deities.',
        levelAdjustmentRule='Same as the base creature +4.'),
    'half-fiend': dict(
        familyId='half-fiend-characters',
        ruleSource=dict(file='MONSTER MANUAL HI.txt', line=278),
        summary='Half-fiends often have a character class, preferring barbarian, '
                'fighter, and rogue; half-fiend clerics serve evil deities.',
        levelAdjustmentRule='+4.'),
    'lich': dict(
        familyId='lich-characters',
        ruleSource=dict(file='MONSTER MANUAL JKL.txt', line=345),
        summary='The process of becoming a lich is unspeakably evil and can be '
                'undertaken only by a willing character. A lich retains all class '
                'abilities it had in life.',
        levelAdjustmentRule='Same as the base creature +4.'),
    'vampire': dict(
        familyId='vampire-characters',
        ruleSource=dict(file='MONSTER MANUAL TUVWXYZ.txt', line=689),
        summary='Vampires are always evil, which causes characters of certain '
                'classes to lose some class abilities. Cleric vampires lose the '
                'ability to turn undead but can rebuke undead; monk and paladin '
                'vampires lose their class abilities.',
        levelAdjustmentRule='Same as the base creature +8.'),
    'lycanthrope-common': dict(
        familyId='lycanthropes-as-characters',
        ruleSource=dict(file='MONSTER MANUAL JKL.txt', line=917),
        summary='Becoming a lycanthrope does not change a character\'s favored '
                'class but usually changes alignment. Lycanthrope characters '
                'possess the following racial traits: +2 Wisdom (physical scores '
                'gain the animal form\'s modifiers in hybrid or animal form); '
                'low-light vision and scent in any form; animal Hit Dice added for '
                'race, level, and class; animal skill points (2 + Int mod, minimum '
                '1, per animal Hit Die); animal feats plus Iron Will; +2 natural '
                'armor in any form; alternate form, lycanthropic empathy, curse of '
                'lycanthropy (animal or hybrid form only); damage reduction '
                '5/silver (afflicted) or 10/silver (natural) in animal or hybrid '
                'form only; automatic languages as base creature; favored class '
                'same as base creature.',
        levelAdjustmentRule='Same as the base creature +2 (afflicted) or +3 '
                            '(natural), plus the base animal\'s racial Hit Dice to '
                            'character level.'),
}


def templateDerivationCatalog():
    """Every 'creating a ...' template as a serializable typed record for
    dnd-core.json (companions.templateDerivationById): character and encounter
    engines read these rules and derive templated creatures at will - nothing
    is pre-generated. Each record carries its ruleSource (the MM template
    chapter) and, where the MM has one, the 'X Characters' player-race block.
    """
    catalog = {}
    for template_id, rules in sorted(_DERIVATION_RULES.items()):
        record = dict(id=template_id, name=rules['name'],
                      templateType=rules['templateType'],
                      ruleSource=rules['ruleSource'],
                      eligibility=rules['eligibility'],
                      namePattern=rules['namePattern'])
        for key in ('eligibleTypes', 'refusesTypes', 'refusesAlignment',
                    'requiresIntelligence', 'requiresCharisma', 'requiresBaseAnimal',
                    'requiresChoice', 'typeAfter', 'typeSubtypeAfter', 'typeChange',
                    'extraplanarOnMaterial', 'hitDice', 'baseAttack', 'saves',
                    'naturalArmor', 'addedAttacks', 'addedSpecialAttacks',
                    'addedSpecialQualities', 'abilityChanges', 'crRule',
                    'levelAdjustment', 'alignment', 'skills', 'feats',
                    'otherNotes'):
            if key in rules and rules[key] is not None:
                record[key] = rules[key]
        if template_id in ('half-dragon',):
            record['dragonVarieties'] = DRAGON_VARIETIES
        if template_id == 'lycanthrope-common':
            record['hybridAttacksBySize'] = LYCANTHROPE_HYBRID_BY_SIZE
            record['animalFormAbilityModifiers'] = LYCANTHROPE_ANIMAL_MODIFIERS
            record['levelAdjustmentByVariant'] = dict(natural=3, afflicted=2)
        if template_id in _AS_CHARACTERS:
            record['asCharacters'] = _AS_CHARACTERS[template_id]
        catalog[template_id] = _serializable(record)
    return catalog


def _serializable(node):
    if isinstance(node, Fraction):
        return f'{node.numerator}/{node.denominator}'
    if isinstance(node, dict):
        return {key: _serializable(value) for key, value in node.items()}
    if isinstance(node, (list, tuple)):
        return [_serializable(value) for value in node]
    return node
