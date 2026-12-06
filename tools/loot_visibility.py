"""DM-side loot presentation; never send the authoritative ledger to players."""
from copy import deepcopy

from .composed_items import effective_item_core
from .item_custody import add_item, inventory_for


def set_loot_appearance(state, instance_id, apparent_name):
    """Give any item an apparent name, not just cursed items."""
    if not isinstance(apparent_name, str) or not apparent_name.strip():
        raise ValueError('Supply a player-facing item name')
    updated = deepcopy(state)
    item = updated['itemsByInstanceId'][instance_id]
    item['lootPresentation'] = dict(apparentName=apparent_name.strip(), revealed=False,
                                    revealedTo=[])
    return updated


def _apparent_name(core, item_id, apparent_name):
    """The presented name: the caller's choice, else the prose masquerade.

    The cursed-item profiles record the masquerade the prose names ('This
    fine dust appears to be dust of appearance'); an ambiguous or
    unspecified masquerade presents as the plain Unidentified item.
    """
    if apparent_name is not None:
        return apparent_name
    masquerade = (core['inventory']['itemsById'].get(item_id, {})
                  .get('curseProfile', {}).get('masqueradeAs'))
    if isinstance(masquerade, str) and masquerade.strip():
        return masquerade.strip()
    return 'Unidentified item'


def grant_cursed_loot(core, state, cursed_id, location, *, owner_id=None, apparent_name=None):
    """DM operation: register the true catalogue ID using ordinary item custody.

    Without an explicit apparent name the item presents its prose masquerade
    when the source names one specific item, else Unidentified item."""
    definition = core['inventory']['specificCursedItemsById'][cursed_id]
    updated, key = add_item(core, state, definition['itemId'], location, owner_id=owner_id)
    return set_loot_appearance(updated, key,
                               _apparent_name(core, definition['itemId'],
                                              apparent_name)), key


def reveal_loot(state, instance_id, *, confirmed=False, observers=None):
    """DM confirms source-specific discovery; equipping alone is not a reveal.

    Without `observers` the discovery is public — every viewer sees the true
    identity. With `observers` (a list of actor IDs) only those observers
    know it: identify's caster learns the properties, and whether the party
    shares the knowledge is the DM's call, made by widening the observer set
    later. Reveals are cumulative — knowledge is not unlearned — and a public
    reveal supersedes any observer list.
    """
    if confirmed is not True:
        raise ValueError('Confirm successful discovery before revealing loot')
    updated = deepcopy(state)
    presentation = updated['itemsByInstanceId'][instance_id]['lootPresentation']
    if observers is None:
        presentation['revealed'] = True
        presentation['revealedTo'] = []
        return updated
    if not isinstance(observers, (list, tuple)) or not observers:
        raise ValueError('Reveal to a non-empty list of observers, or omit it to reveal publicly')
    if any(not isinstance(actor_id, str) or not actor_id.strip() for actor_id in observers):
        raise ValueError('Observers are actor IDs')
    presentation['revealed'] = False
    presentation['revealedTo'] = sorted(set(presentation.get('revealedTo', ())) | set(observers))
    return updated


def player_inventory(core, state, actor_id):
    """Allowlisted, renderer-facing rows; never return true IDs or state for masked loot."""
    view = inventory_for(core, state, actor_id)
    definitions = effective_item_core(core, state)['inventory']['itemsById']
    equipped = {row['instanceId'] for row in view['equipment']}
    result = []
    for field, custody in (('carriedInstanceIds', 'carried'), ('droppedInstanceIds', 'dropped'),
                           ('storedInstanceIds', 'stored')):
        for key in view[field]:
            item = state['itemsByInstanceId'][key]
            presentation = item.get('lootPresentation')
            if presentation:
                concealed = (not presentation['revealed']
                             and actor_id not in presentation.get('revealedTo', ()))
            else:
                concealed = definitions[item['itemId']].get('family') == 'specific-cursed'
            name = (presentation['apparentName'] if presentation else 'Unidentified item') if concealed else definitions[item['itemId']]['name']
            row = dict(instanceId=key, name=name, custody=custody, equipped=key in equipped)
            if not concealed:
                row['itemId'] = item['itemId']
            result.append(row)
    return result
