"""Creature template machinery: the layered override model, applied.

Implements the recorded design (template-design.md): base creature →
persistent template overrides → active form overrides → temporary effects.
The normalized standalone catalogue (dnd35_templates.json) stays outside
dnd-core.json; this engine reads it directly and derives — it never rewrites
a build. Character state carries the acquisition events, choices, and the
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
import json
import os
from copy import deepcopy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGUE_FILE = os.path.join(ROOT, 'dnd35_templates.json')

_SIZE_RANKS = {'fine': 0, 'diminutive': 1, 'tiny': 2, 'small': 3, 'medium': 4,
               'large': 5, 'huge': 6, 'gargantuan': 7, 'colossal': 8}

# The catalogue's parsed alignment adjectives to the campaign's alignment ids.
_ALIGNMENT_IDS = {'neutral evil': 'neutral-evil', 'lawful good': 'lawful-good',
                  'lawful evil': 'lawful-evil', 'lawful neutral': 'lawful-neutral',
                  'neutral good': 'neutral-good', 'chaotic good': 'chaotic-good',
                  'chaotic evil': 'chaotic-evil', 'chaotic neutral': 'chaotic-neutral',
                  'neutral': 'neutral'}


def catalogue():
    with open(CATALOGUE_FILE, encoding='utf-8') as handle:
        return json.load(handle)


def _entry(catalog, template_id):
    entry = next((e for e in catalog['templates'] if e['id'] == template_id), None)
    if entry is None:
        raise ValueError(f'Unknown template in the catalogue: {template_id}')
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
    if modes and acquisition_mode not in modes:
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
