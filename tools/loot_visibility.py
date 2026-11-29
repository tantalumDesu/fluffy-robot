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
    item['lootPresentation'] = dict(apparentName=apparent_name.strip(), revealed=False)
    return updated


def grant_cursed_loot(core, state, cursed_id, location, *, owner_id=None, apparent_name='Unidentified item'):
    """DM operation: register the true catalogue ID using ordinary item custody."""
    definition = core['inventory']['specificCursedItemsById'][cursed_id]
    updated, key = add_item(core, state, definition['itemId'], location, owner_id=owner_id)
    return set_loot_appearance(updated, key, apparent_name), key


def reveal_loot(state, instance_id, *, confirmed=False):
    """DM confirms source-specific discovery; equipping alone is not a reveal."""
    if confirmed is not True:
        raise ValueError('Confirm successful discovery before revealing loot')
    updated = deepcopy(state)
    updated['itemsByInstanceId'][instance_id]['lootPresentation']['revealed'] = True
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
            concealed = (not presentation['revealed'] if presentation else
                         definitions[item['itemId']].get('family') == 'specific-cursed')
            name = (presentation['apparentName'] if presentation else 'Unidentified item') if concealed else definitions[item['itemId']]['name']
            row = dict(instanceId=key, name=name, custody=custody, equipped=key in equipped)
            if not concealed:
                row['itemId'] = item['itemId']
            result.append(row)
    return result
