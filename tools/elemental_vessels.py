"""The elemental commanding vessels (bowl, brazier, censer, stone).

Canon: WONDROUS ITEMS.txt — filling the vessel with its medium and speaking
the summoning words (1 full round) brings a fixed elemental that arrives "in
all ways" as the recorded summon monster equivalence at the vessel's caster
level (bowl and brazier CL 13th, censer CL 17th, stone CL 13th). Only one
elemental at a time, and the new medium cannot be prepared until the first
elemental disappears (the prose names dispelled, dismissed, or slain; the
equivalence's own duration ending is a disappearance too). The stone's
elemental appears in 1d4 rounds. The creature is world state: the receipt
names the resolved creature from companions.summonCreaturesById, and combat,
burden, and commands stay caller-side. The medium is consumed caller-side
(confirm `medium_confirmed`), exactly like the spell-storing machine's
caller-side storing cast; the equivalence's duration rides the shared
effects pipeline, so the summon's rounds-per-level clock is the same clock
the encounter moves.
"""
from copy import deepcopy

try:
    from .effect_state import apply_spell
    from .game_time import encounter_clock, spend_action
    from .item_custody import _root
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from effect_state import apply_spell
    from game_time import encounter_clock, spend_action
    from item_custody import _root


def _profile(definition):
    profile = definition.get('elementalVesselProfile')
    if not profile:
        raise ValueError('An elemental vessel profile is required')
    return profile


def _possession_root(inventory, instance_id):
    return _root(inventory['itemsByInstanceId'], instance_id)


def summon_elemental(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                     medium_id, medium_confirmed=False, confirmed_action='full-round',
                     caller_provokes=None, active_effects=(), roll_die=None,
                     appear_delay_rounds=None):
    """Fill the vessel with a medium and speak the summoning words.

    The caller confirms the consumed medium (`medium_confirmed`) — filling
    the bowl, lighting the fire, burning the incense, or preparing the
    patch of earth happens outside the machine. The words take 1 full
    round. The equivalence's typed effect lands on the shared effects
    pipeline at the vessel's caster level; the resolved creature id names
    the world state the caller adjudicates. The stone's elemental appears
    after the caller's confirmed 1d4 rounds.
    """
    if (not isinstance(attempt_id, str) or not attempt_id
            or attempt_id in inventory.get('resolvedItemUses', {})):
        raise ValueError('A new attempt ID is required')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    root = _possession_root(inventory, instance_id)
    if root.get('kind') != 'carrier' or root.get('actorId') != actor_id:
        raise ValueError('The vessel must be in the caller\'s possession to summon from it')
    if item['state'].get('nonmagical'):
        raise ValueError('The vessel has lost all its magical properties')
    mediums = profile['mediumsById']
    if medium_id not in mediums:
        raise ValueError(f'The vessel\'s mediums are: {sorted(mediums)}')
    if medium_confirmed is not True:
        raise ValueError('Confirm the consumed medium (the fill, fire, incense, or earth '
                         'is spent caller-side)')
    state = item['state'].get('vesselState') or {}
    if state.get('active'):
        raise ValueError('Only one elemental at a time — record the first elemental\'s '
                         'disappearance before preparing a new medium')
    if confirmed_action != 'full-round':
        raise ValueError('The summoning words require 1 full round to speak')
    if not isinstance(caller_provokes, bool):
        raise ValueError('Confirm whether the summoning provokes (the corpus\'s AoO table '
                         'is untranscribed)')
    delay_spec = profile.get('appearDelayDice')
    if delay_spec:
        if (type(appear_delay_rounds) is not int
                or not 1 <= appear_delay_rounds <= 4):
            raise ValueError(f'Roll {delay_spec["dice"]} and confirm the rounds until '
                             'the elemental appears')
    elif appear_delay_rounds is not None:
        raise ValueError('This vessel\'s elemental appears with the words — no '
                         'appearance delay applies')
    medium = mediums[medium_id]
    creature_id = medium['creatureId']
    if creature_id not in core['companions']['summonCreaturesById']:
        raise ValueError(f'Unknown creature: {creature_id}')
    catalog = core['effects']['spellEffectsBySpellId']
    spell_id = medium['summonSpellId']
    if spell_id not in catalog:
        raise ValueError(f'The vessel\'s summon equivalence has no typed effects: {spell_id}')
    clock = encounter_clock(encounter)
    updated = deepcopy(inventory)
    effects = apply_spell(list(active_effects), catalog, spell_id, profile['casterLevel'],
                          clock, roll_die, item_instance_id=instance_id)
    new_instance = len(effects) > len(list(active_effects))
    vessel_state = dict(updated['itemsByInstanceId'][instance_id]
                        ['state'].get('vesselState') or {})
    vessel_state['active'] = dict(creatureId=creature_id, mediumId=medium_id,
                                  summonSpellId=spell_id,
                                  summonedAt=clock['gameSeconds'])
    updated['itemsByInstanceId'][instance_id]['state']['vesselState'] = vessel_state
    expiry = effects[-1].get('expiry') if new_instance and effects else None
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], element=profile['element'],
                   casterLevel=profile['casterLevel'], mediumId=medium_id,
                   mediumText=medium['text'], creatureId=creature_id,
                   summonSpellId=spell_id,
                   appearDelayRounds=appear_delay_rounds,
                   worldResolution=profile['worldResolution'],
                   status='applied' if new_instance else 'instantaneous-caller-side',
                   expiry=expiry)
    spent = spend_action(encounter, confirmed_action)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt


def vessel_elemental_gone(core, inventory, instance_id, *, now_seconds, gone_by):
    """Record the summoned elemental's disappearance.

    The prose names dispelled, dismissed, or slain; the equivalence's own
    duration ending is a disappearance too. The caller adjudicates which —
    confirm it with a nonempty `gone_by`. Recording it frees the vessel:
    the new medium can only be prepared after the first elemental is gone.
    """
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    _profile(definition)
    state = item['state'].get('vesselState') or {}
    if not state.get('active'):
        raise ValueError('No elemental is summoned from this vessel')
    if not isinstance(gone_by, str) or not gone_by.strip():
        raise ValueError('Confirm how the elemental disappeared (dispelled, dismissed, '
                         'slain, or its duration ending)')
    updated = deepcopy(inventory)
    vessel_state = dict(updated['itemsByInstanceId'][instance_id]
                        ['state'].get('vesselState') or {})
    vessel_state['lastGone'] = dict(by=gone_by.strip(),
                                    atSeconds=now_seconds,
                                    creatureId=vessel_state['active']['creatureId'])
    vessel_state.pop('active')
    updated['itemsByInstanceId'][instance_id]['state']['vesselState'] = vessel_state
    return updated, dict(status='elemental-gone', goneBy=gone_by.strip(),
                         creatureId=vessel_state['lastGone']['creatureId'],
                         freedAtSeconds=now_seconds)
