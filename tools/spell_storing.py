"""The store/expend machine shared by the spell-storing rings and the
vibrant purple ioun prism.

The three rings (minor 3 / normal 5 / major 10 spell levels) and the prism
("Stores three levels of spells, as a ring of spell storing"; "must be
placed by a spellcaster but can be used by anyone") ride one transaction
pair. Storing: a spellcaster casts the spell into the item (or uses a
scroll) and the machine records the stored spell at the minimum caster
level needed to cast it; the storing cast's own slot/preparation (or the
storing scroll) is expended caller-side, exactly like the bead machines'
caller-side gates. Casting out: the wearer (anyone, for the orbiting
prism) triggers the stored spell — the activation is the stored spell's
casting time with a minimum of 1 standard action, with no material
components, focus, or XP cost, and no arcane spell failure from armor —
and the stored spell is expended on use. Delivery applies the typed spell
effects at the stored caster level via the same apply_spell path the bead
and trigger machines ride. Canon: POTIONS RINGS AND RODS.txt and
WONDROUS ITEMS.txt.
"""
from copy import deepcopy

try:
    from .effect_state import apply_spell
    from .game_time import encounter_clock, spend_action
    from .item_custody import equipment_for
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from effect_state import apply_spell
    from game_time import encounter_clock, spend_action
    from item_custody import equipment_for

_STANDARD_OR_SHORTER = ('Standard action', 'Free action')
_LONGER = ('Rounds', 'Minutes', 'Hours', 'See text')


def _spell_row(core, spell_id):
    for row in core['magic']['spells']:
        if row['id'] == spell_id:
            return row
    raise ValueError(f'No such spell in the catalog: {spell_id}')


def _base_spell_level(row):
    levels = [entry['level'] for entry in row.get('lists') or ()
              if isinstance(entry.get('level'), int)]
    if not levels:
        raise ValueError(f'The spell row carries no class-list levels: {row["id"]}')
    return min(levels)


def _profile(definition):
    profile = definition.get('spellStoringProfile')
    if not profile:
        raise ValueError('An item with a spellStoringProfile is required')
    return profile


def _stored(item):
    return item['state'].setdefault('storedSpells', [])


def store_spell(core, inventory, actor_id, instance_id, *, attempt_id, spell_id,
                storing_cast_confirmed=False, via_scroll=False, metamagic_levels=0,
                metamagic_feats=()):
    """Store one spell in a spell-storing item; the caller persists the state.

    The storing cast is a normal cast — the machine records the stored spell
    and the caller spends the caster's slot/preparation (or consumes the
    storing scroll), confirmed with `storing_cast_confirmed` or `via_scroll`.
    Metamagic versions take storage space equal to their modified level:
    pass the modified level as `metamagic_levels` (it must exceed the spell's
    base level) with the feat IDs for provenance. The receipt carries the
    stored spell's name — the item magically imparts the names of everything
    stored within it.
    """
    if (not isinstance(attempt_id, str) or not attempt_id
            or attempt_id in inventory.get('resolvedItemUses', {})):
        raise ValueError('A new attempt ID is required')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    row = _spell_row(core, spell_id)
    base = _base_spell_level(row)
    if metamagic_levels:
        if type(metamagic_levels) is not int or metamagic_levels <= base:
            raise ValueError('A metamagic storage level must exceed the spell\'s base '
                             'level (the modified level is the storage space)')
    levels = metamagic_levels or base
    stored = _stored(item)
    capacity = profile['capacityLevels']
    used = sum(entry['spellLevels'] for entry in stored)
    if used + levels > capacity:
        raise ValueError(f'The item stores {capacity} spell levels; {used} are already '
                         'stored')
    if not (storing_cast_confirmed or via_scroll):
        raise ValueError('Storing needs the storing cast confirmed (a spellcaster casts '
                         'the spell into the item) or a confirmed scroll storing')
    updated = deepcopy(inventory)
    item = updated['itemsByInstanceId'][instance_id]
    entry = dict(spellId=spell_id, name=row['name'], spellLevels=levels,
                 casterLevel=levels, storedBy=actor_id, viaScroll=bool(via_scroll),
                 metamagicFeats=list(metamagic_feats))
    stored = item['state'].setdefault('storedSpells', [])
    stored.append(entry)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], stored=dict(entry),
                   storedSpellNames=[e['name'] for e in stored],
                   storedLevels=sum(e['spellLevels'] for e in stored),
                   capacityLevels=capacity,
                   storingExpenditure='caller-side — the storing cast consumes the '
                                      'caster\'s slot or preparation (or the storing '
                                      'scroll)')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def cast_stored_spell(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                      spell_id, stored_index=None, target_effects=(), roll_die=None,
                      confirmed_action=None, caller_provokes=None,
                      longer_cast_confirmed=False, confirmed_orbit=False):
    """Cast one stored spell out of a spell-storing item; the stored spell is
    expended. The caller persists the returned state.

    The activation is the stored spell's casting time with a minimum of 1
    standard action: a standard-or-shorter casting time resolves to a
    standard action (a full-round confirmation also covers it), and a longer
    casting time needs `longer_cast_confirmed` — its encounter timing is
    caller-side, like the scroll/staff long-activation boundary. Provocation
    stays caller-confirmed (the corpus's AoO table is untranscribed). The
    wearer casts the stored spells; the vibrant purple prism is used by
    anyone while it orbits its owner (`confirmed_orbit`). Delivery applies
    the typed spell effects at the stored spell's minimum caster level.
    """
    if (not isinstance(attempt_id, str) or not attempt_id
            or attempt_id in inventory.get('resolvedItemUses', {})):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    if not profile.get('usedByAnyone'):
        worn = any(e['instanceId'] == instance_id
                   for e in equipment_for(inventory, actor_id))
        if not worn:
            raise ValueError('The wearer casts the stored spells — wear the item first')
    elif not confirmed_orbit:
        raise ValueError('The prism is used while it orbits its owner — confirm the '
                         'active orbit')
    stored = item['state'].get('storedSpells') or []
    matches = [i for i, entry in enumerate(stored) if entry['spellId'] == spell_id]
    if not matches:
        known = sorted({e['spellId'] for e in stored})
        raise ValueError(f'No stored {spell_id}: {known}')
    index = matches[0] if stored_index is None else stored_index
    if index not in matches:
        raise ValueError('stored_index does not match that stored spell')
    entry = stored[index]
    catalog = core['effects']['spellEffectsBySpellId']
    if spell_id not in catalog:
        raise ValueError(f'The stored spell has no typed effects: {spell_id}')
    row = _spell_row(core, spell_id)
    casting = row.get('castingTime') or {}
    category = casting.get('category')
    if category in _STANDARD_OR_SHORTER:
        if confirmed_action not in ('standard', 'full-round'):
            raise ValueError('The activation is the stored spell\'s casting time with a '
                             'minimum of 1 standard action')
        action = confirmed_action
    elif category in _LONGER:
        if not longer_cast_confirmed:
            raise ValueError(f'The stored spell\'s casting time ({casting.get("raw")}) is '
                             'longer than the standard minimum — confirm the longer cast')
        action = None
    else:
        raise ValueError(f'The spell row carries no usable casting time: {row["id"]}')
    if not isinstance(caller_provokes, bool):
        raise ValueError('Confirm whether the cast provokes (the corpus\'s AoO table is '
                         'untranscribed)')
    needs_die = any(isinstance(e.get('amount'), dict) and e['amount'].get('dice')
                    or e.get('dice') for e in catalog[spell_id])
    if needs_die and roll_die is None:
        raise ValueError('A spell whose effects roll dice needs a roll function')
    clock = encounter_clock(encounter)
    updated = deepcopy(inventory)
    effects = apply_spell(list(target_effects), catalog, spell_id, entry['casterLevel'],
                          clock, roll_die, item_instance_id=instance_id)
    new_instance = len(effects) > len(target_effects)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], spellId=spell_id,
                   casterLevel=entry['casterLevel'], action=action,
                   provokes=caller_provokes,
                   status='applied' if new_instance else 'instantaneous-caller-side',
                   componentless=True, noXpCost=True, noArcaneSpellFailure=True,
                   castingTime=dict(casting))
    item_state = updated['itemsByInstanceId'][instance_id]['state']
    item_state['storedSpells'] = [e for i, e in enumerate(item_state.get('storedSpells') or [])
                                  if i != index]
    spent = spend_action(encounter, action) if action else None
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt
