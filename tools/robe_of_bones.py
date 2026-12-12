"""The robe of bones: the embroidered undead figures detach as real undead.

Canon (WONDROUS ITEMS.txt): only the wearer sees the embroidery, recognizes
the figures for the creatures they become, and detaches them; one figure
detaches each round; detaching causes it to become an actual undead
creature; the skeleton or zombie is not under the control of the wearer,
but may be subsequently commanded, rebuked, turned, or destroyed; a newly
created robe always has two embroidered figures of each of six undead. The
six figures are registered creatures (companions.undeadCreaturesById, from
UNDEAD.txt); the spawn itself stays caller-side like every world effect,
with the receipt carrying the registered creature and its non-control.
The detachment action is the confirmed free action the one-per-round limit
permits.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action


def detach_figure(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                  figure_id, confirmed_action='free'):
    """Detach one embroidered figure; it becomes a registered undead creature."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wearer\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('figureProfile')
    if not profile:
        raise ValueError('A supported figure robe is required')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('Only the wearer carrying the robe can detach a figure')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent detaching the figure')
    figures = item['state'].get('figures')
    if figures is None:
        figures = [figure_id for figure_id, entry in profile['figuresById'].items()
                   for _ in range(profile['eachCount'])]
    if figure_id not in figures:
        known = sorted(set(figures) | set(profile['figuresById']))
        raise ValueError('Choose a figure the robe still carries (or names); '
                         f'known figures are: {known}')
    registry = core['companions']['undeadCreaturesById']
    creature = registry.get(figure_id)
    if not creature:
        raise ValueError(f'The figure\'s creature is not registered: {figure_id}')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    remaining = list(figures)
    remaining.remove(figure_id)
    updated['itemsByInstanceId'][instance_id]['state']['figures'] = remaining
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], figureId=figure_id,
                   creatureId=creature['id'], creatureName=creature['name'],
                   control=None,
                   controlText=profile['controlText'],
                   spawnResolution='caller-side creature from '
                                   'companions.undeadCreaturesById',
                   figuresRemaining=len(remaining),
                   status='detached')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
