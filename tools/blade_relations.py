"""The scabbard of keen edges' cross-item blade relation.

The scabbard (a typed wondrous item) holds one blade and, up to three times
per day on command, "casts keen edge on any blade placed within it" — the
corpus entry carries no after-draw clause, so the typed keen-edge spell's own
duration governs (10 minutes per level at the scabbard's CL 5th). The relation
is the missing cross-item machine: the blade is a weapon item instance, the
cast applies the typed spell with that instance pinned as the effect's
itemInstanceId, and the sheet resolver doubles that weapon's threat range
while the instance is live — never past doubled, only piercing or slashing.
The 3/day budget rides the scabbard's commandWordPowers row's usage state, so
the generic command-word transaction and this machine share one bookkeeping
slot. Storing the blade, drawing it, and the daily cast are the caller's
transactions to persist. Canon: WONDROUS ITEMS.txt (the scabbard entry).
"""
from copy import deepcopy

try:
    from .effect_state import active_spells, apply_spell
    from .game_time import encounter_clock, spend_action
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from effect_state import active_spells, apply_spell
    from game_time import encounter_clock, spend_action

_ACTIONS = ('free', 'swift', 'move', 'standard', 'full-round')


def _profile(definition):
    profile = definition.get('bladeProfile')
    if not profile:
        raise ValueError('An item with a bladeProfile is required')
    return profile


def _blade_instance(core, inventory, scabbard, profile):
    blade_instance_id = scabbard['state'].get('bladeInstanceId')
    if not blade_instance_id:
        raise ValueError('A blade must be placed in the scabbard first')
    blade = inventory['itemsByInstanceId'].get(blade_instance_id)
    if blade is None:
        raise ValueError('The placed blade is no longer in the ledger')
    blade_def = core['inventory']['itemsById'][blade['itemId']]
    if blade_def.get('kind') != 'weapon':
        raise ValueError('The placed item is not a weapon')
    return blade_instance_id, blade_def


def place_blade(core, inventory, scabbard_instance_id, blade_instance_id, *,
                attempt_id, similar_blade_confirmed=False):
    """Place one blade in the scabbard; the caller persists the returned state.

    The scabbard fits "any knife, dagger, sword, or similar weapon up to and
    including a greatsword": the machine gates on the weapon row's bladed
    damage types (piercing or slashing — what keen edge doubles) and the
    caller confirms exotic "similar" shapes per placement. Placing replaces
    any previously placed blade (the receipt names it).
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    scabbard = inventory['itemsByInstanceId'].get(scabbard_instance_id)
    if scabbard is None:
        raise ValueError('No such scabbard instance')
    profile = _profile(core['inventory']['itemsById'][scabbard['itemId']])
    blade = inventory['itemsByInstanceId'].get(blade_instance_id)
    if blade is None:
        raise ValueError('No such blade instance')
    blade_def = core['inventory']['itemsById'][blade['itemId']]
    if blade_def.get('kind') != 'weapon':
        raise ValueError('The scabbard holds a weapon')
    type_ids = ((blade_def.get('physicalDamage') or {}).get('typeIds') or ())
    if not set(type_ids) & set(t.lower() for t in profile['bladeDamageTypes']):
        if not similar_blade_confirmed:
            raise ValueError('The scabbard fits bladed weapons (piercing or slashing); '
                             'confirm an exotic similar blade per placement')
    replaced = scabbard['state'].get('bladeInstanceId')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][scabbard_instance_id]['state']['bladeInstanceId'] =  \
        blade_instance_id
    receipt = dict(attemptId=attempt_id, scabbardInstanceId=scabbard_instance_id,
                   bladeInstanceId=blade_instance_id, bladeItemId=blade['itemId'],
                   replacedBladeInstanceId=replaced, oneBladeAtATime=True)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def draw_blade(core, inventory, scabbard_instance_id, *, attempt_id):
    """Draw the placed blade; the caller persists the returned state.

    Bookkeeping only: the relation clears so a later command cast cannot hit
    a blade no longer inside. The corpus entry carries no after-draw clause,
    so a live keen-edge effect persists to its own expiry (the typed spell's
    duration at the scabbard's caster level).
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    scabbard = inventory['itemsByInstanceId'].get(scabbard_instance_id)
    if scabbard is None:
        raise ValueError('No such scabbard instance')
    _profile(core['inventory']['itemsById'][scabbard['itemId']])
    blade_instance_id = scabbard['state'].get('bladeInstanceId')
    if not blade_instance_id:
        raise ValueError('No blade is placed in the scabbard')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][scabbard_instance_id]['state'].pop('bladeInstanceId',
                                                                    None)
    receipt = dict(attemptId=attempt_id, scabbardInstanceId=scabbard_instance_id,
                   bladeInstanceId=blade_instance_id, cleared=True,
                   liveEffectPersists='the typed keen-edge spell\'s own duration governs '
                                      '— no after-draw clause in the corpus entry')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def command_keen_edge(core, inventory, encounter, actor_id, scabbard_instance_id, *,
                      attempt_id, day_id, confirmed_action, caller_provokes,
                      active_effects=(), roll_die=None):
    """Cast the scabbard's keen edge on the placed blade (3/day); the caller
    persists the returned state and the returned active-effect list.

    The activation is the prose's on-command cast — the corpus states no
    action type, so the caller confirms the action and provocation per cast.
    The budget is three per day on the scabbard's commandWordPowers row's
    usage state (shared with the generic command-word transaction). The cast
    applies the typed keen-edge spell at the scabbard's caster level with the
    blade's instance pinned as the effect's itemInstanceId; a second active
    keen-edge refuses so the caller chooses which casting to keep.
    """
    if not isinstance(attempt_id, str) or not attempt_id  \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    scabbard = inventory['itemsByInstanceId'].get(scabbard_instance_id)
    if scabbard is None:
        raise ValueError('No such scabbard instance')
    definition = core['inventory']['itemsById'][scabbard['itemId']]
    profile = _profile(definition)
    blade_instance_id, blade_def = _blade_instance(core, inventory, scabbard, profile)
    if type(day_id) is not int or day_id < 0:
        raise ValueError('The daily cast budget needs the campaign day number')
    if confirmed_action not in _ACTIONS:
        raise ValueError('Confirm the activation action (the corpus states none for the '
                         'on-command cast)')
    if not isinstance(caller_provokes, bool):
        raise ValueError('Confirm whether the cast provokes (the corpus\'s AoO table is '
                         'untranscribed)')
    spell_id = profile['spellId']
    row_id = profile['rowId']
    catalog = core['effects']['spellEffectsBySpellId']
    if spell_id not in catalog:
        raise ValueError(f'The scabbard\'s spell has no typed effects: {spell_id}')
    usage = (scabbard['state'].get('commandWordPowersById', {}).get(row_id, {})
             .get('usage') or {})
    if usage.get('dayId') == day_id and usage.get('uses', 0) >= profile['usesPerDay']:
        raise ValueError(f'The scabbard has no daily casts remaining '
                         f'({profile["usesPerDay"]} per day)')
    if usage.get('dayId') != day_id:
        usage = dict(dayId=day_id, uses=0)
    clock = encounter_clock(encounter)
    effects = apply_spell(list(active_effects), catalog, spell_id, profile['casterLevel'],
                          clock, roll_die, item_instance_id=blade_instance_id)
    new_instance = len(effects) > len(active_spells(list(active_effects), clock))
    usage = dict(usage)
    usage['uses'] += 1
    updated = deepcopy(inventory)
    scabbard = updated['itemsByInstanceId'][scabbard_instance_id]
    (scabbard['state'].setdefault('commandWordPowersById', {})
     .setdefault(row_id, {'active': False, 'usage': {}})['usage']) = usage
    expiry = (effects[-1].get('expiry') if new_instance and effects else None)
    receipt = dict(attemptId=attempt_id, actorId=actor_id,
                   scabbardInstanceId=scabbard_instance_id,
                   bladeInstanceId=blade_instance_id, spellId=spell_id,
                   casterLevel=profile['casterLevel'], action=confirmed_action,
                   provokes=caller_provokes,
                   status='applied' if new_instance else 'instantaneous-caller-side',
                   usesPerDay=profile['usesPerDay'], usesUsed=usage['uses'],
                   expiry=expiry,
                   effectRides=f'the blade item instance — the sheet doubles that '
                               f'weapon\'s threat range while the effect is live')
    spent = spend_action(encounter, confirmed_action)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt
