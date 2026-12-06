"""The philosopher's stone: the cavity, the transmutations, the oil of life.

Canon (INTELLIGENT & ARTIFACTS.txt): the stone appears to be an ordinary,
sooty piece of blackish rock. If it is broken open (break DC 20), a
cavity lined with a magical type of quicksilver is revealed at its heart.
The quicksilver found in the center of the stone may be put to two uses:
any arcane spellcaster can use it to transmute up to 5,000 pounds of iron
into silver, or up to 1,000 pounds of lead into gold; and it creates a
special oil of life (mixing it with any cure potion while the substance
is still potent) that acts as a true resurrection spell for any dead
body it is sprinkled upon. The quicksilver becomes unstable once the
stone is opened and loses its potency within 24 hours. The machine owns
the opened state and the potency window; the break roll, the
spellcasting, the masses, and the resurrection stay caller-side.
"""
from copy import deepcopy

POTENCY_SECONDS = 24 * 3600


def _stone(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'].get(item['itemId'], {})
    if definition.get('artifactId') != 'philosophers-stone':
        raise ValueError('A philosophers-stone instance is required')
    profile = core['inventory']['artifactsById']['philosophers-stone']['profile']
    return item, profile


def break_open(core, inventory, instance_id, *, attempt_id, break_succeeded,
               now_seconds, confirmed_action='standard', caller_provokes=True):
    """Break the stone open (break DC 20) and start the 24-hour potency window."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, profile = _stone(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'full-round', 'move'):
        raise ValueError('Confirm the action spent breaking the stone open')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    if state.get('opened'):
        raise ValueError('The stone is already broken open')
    if break_succeeded is not True:
        raise ValueError('Record the break DC 20 outcome — only a success '
                         'opens the stone')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {}).update(
        opened=True, openedAtSeconds=now_seconds,
        potencyEndsSeconds=now_seconds + POTENCY_SECONDS)
    receipt = dict(attemptId=attempt_id, breakDc=profile['open']['breakDc'],
                   reveals=profile['open']['reveals'],
                   potency=dict(hours=24,
                                text='the quicksilver becomes unstable once the '
                                     'stone is opened and loses its potency '
                                     'within 24 hours'),
                   potencyEndsSeconds=now_seconds + POTENCY_SECONDS,
                   transmutor=profile['open']['transmutor'],
                   status='opened')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def _potency_window(item, now_seconds):
    state = item.get('state') or {}
    if not state.get('opened'):
        raise ValueError('Break the stone open first (break DC 20)')
    if now_seconds >= state['potencyEndsSeconds']:
        raise ValueError('The quicksilver has lost its potency (the 24-hour '
                         'window has closed)')
    return state


def transmute(core, inventory, instance_id, *, attempt_id, kind, pounds,
              caster_is_arcane, now_seconds, confirmed_action='standard',
              caller_provokes=True):
    """Transmute iron to silver (5,000 lb) or lead to gold (1,000 lb)."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, profile = _stone(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'full-round'):
        raise ValueError('Confirm the action spent transmuting')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = _potency_window(item, now_seconds)
    if not caster_is_arcane:
        raise ValueError('Only an arcane spellcaster can perform the '
                         'transmutation')
    limits = dict(ironToSilver=profile['open']['ironToSilverPounds'],
                  leadToGold=profile['open']['leadToGoldPounds'])
    if kind not in limits:
        raise ValueError('Choose a transmutation: iron to silver, or lead to '
                         'gold')
    if type(pounds) is not int or not 1 <= pounds <= limits[kind]:
        raise ValueError(f'The {kind.replace("To", " to ")} transmutation takes '
                         f'up to {limits[kind]} pounds')
    uses = state.get('uses') or []
    receipt = dict(attemptId=attempt_id, transmutation=kind, pounds=pounds,
                   limitPounds=limits[kind],
                   potencyRemainingSeconds=state['potencyEndsSeconds'] - now_seconds,
                   status='transmuted')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'uses'] = uses + [dict(attemptId=attempt_id, kind=kind, pounds=pounds)]
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt


def harvest_oil_of_life(core, inventory, instance_id, *, attempt_id, now_seconds,
                        mixed_with_cure_potion=True):
    """Mix the quicksilver with a cure potion: an oil of true resurrection."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, profile = _stone(core, inventory, instance_id)
    state = _potency_window(item, now_seconds)
    if mixed_with_cure_potion is not True:
        raise ValueError('The oil of life mixes the quicksilver with a cure '
                         'potion while it is still potent')
    receipt = dict(attemptId=attempt_id,
                   mixesWith=profile['oilOfLife']['mixesWith'],
                   actsAs=profile['oilOfLife']['actsAs'],
                   sprinkledUpon='any dead body',
                   potencyRemainingSeconds=state['potencyEndsSeconds'] - now_seconds,
                   resurrectionResolution='caller-side true resurrection',
                   status='oil-of-life')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {}).setdefault(
        'uses', []).append(dict(attemptId=attempt_id, kind='oil-of-life'))
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, receipt
