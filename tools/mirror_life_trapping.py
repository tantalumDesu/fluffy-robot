"""The mirror of life trapping: fifteen cells and their paired commands.

Canon (WONDROUS ITEMS.txt): the mirror activates and deactivates by
command word; it holds fifteen nonspatial extradimensional compartments;
any creature coming within 30 feet and looking at its own reflection must
make a DC 23 Will save or be trapped bodily in one of the cells (a
creature unaware of the device always sees its reflection; an aware one
has a 50% chance, treated as a gaze attack); constructs, undead,
inanimate objects, and other nonliving matter are not trapped; the
victim's equipment remains behind. The owner's per-prisoner command-word
pair calls the reflection to the surface for powerless conversation and
frees the prisoner. The machine owns the cell ledger; the save rolls and
the reflections stay caller-side.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action


def _mirror(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('mirrorProfile')
    if not profile:
        raise ValueError('A supported trapping mirror is required')
    return item, definition, profile


def _cells(item):
    state = item.get('state') or {}
    return state.get('cells') or {}


def trap_creature(core, inventory, instance_id, *, target_id, target_kind_id,
                  save_failed, aware_of_mirror, confirmed_cell_index=None):
    """Record a creature's failed reflection save into a cell."""
    item, definition, profile = _mirror(core, inventory, instance_id)
    if save_failed is not True:
        raise ValueError('Record the DC 23 Will save outcome — only a failure '
                         'traps')
    if target_kind_id in ('construct', 'undead', 'object'):
        raise ValueError('Constructs, undead, and nonliving matter are not '
                         'trapped')
    cells = _cells(item)
    occupied = [c for c in cells.values()]
    if len(occupied) >= profile['cellsCount']:
        raise ValueError('The mirror\'s compartments are all filled')
    if confirmed_cell_index is None:
        cell_index = next(i for i in range(profile['cellsCount'])
                          if i not in cells)
    else:
        if confirmed_cell_index in cells:
            raise ValueError('That cell already holds a prisoner')
        cell_index = confirmed_cell_index
    chances = profile['reflectionChance']
    reflection_chance = chances['unaware'] if not aware_of_mirror else chances['aware']
    updated = deepcopy(inventory)
    new_cells = dict(cells)
    new_cells[cell_index] = dict(targetId=target_id, kindId=target_kind_id,
                                 equipmentLeftBehind=True)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['cells'] = new_cells
    return updated, dict(cellIndex=cell_index, targetId=target_id,
                         reflectionChance=reflection_chance,
                         equipmentLeftBehind=True,
                         powerless=True, status='trapped')


def call_prisoner(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  cell_index):
    """Call a prisoner's reflection to the surface for powerless conversation."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the owner\'s turn')
    item, definition, profile = _mirror(core, inventory, instance_id)
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The mirror must be carried by the owner')
    cells = _cells(item)
    if cell_index not in cells:
        raise ValueError('Choose a cell that holds a prisoner')
    spent = spend_action(encounter, 'standard')
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   cellIndex=cell_index, targetId=cells[cell_index]['targetId'],
                   powerlessConversation=True,
                   commandWordsText=profile['perPrisonerCommandWordsText'],
                   status='called')
    updated = deepcopy(inventory)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def free_prisoner(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  cell_index):
    """Free a prisoner; the cell empties and the mirror may trap again."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the owner\'s turn')
    item, definition, profile = _mirror(core, inventory, instance_id)
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The mirror must be carried by the owner')
    cells = _cells(item)
    if cell_index not in cells:
        raise ValueError('Choose a cell that holds a prisoner')
    prisoner = cells[cell_index]
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(inventory)
    remaining = dict(cells)
    del remaining[cell_index]
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['cells'] = remaining
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   cellIndex=cell_index, targetId=prisoner['targetId'],
                   cellsRemaining=len(remaining), status='freed')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
