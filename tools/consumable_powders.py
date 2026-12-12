"""The powders and salves: item-as-unit consumables with confirmed modes.

Canon (WONDROUS ITEMS.txt): each of the five dusts, the salve of
slipperiness, and the stone salve is spent whole per use — the owner's
item-as-unit ruling (2026-12-06): one purchased item is one dose, so the
transaction consumes the item exactly like the bead of force and the
feather tokens, superseding the earlier unstated-count stays. Every use
confirms its mode from the item's prose (the dust of dryness's two uses,
the tracelessness chamber and trail, the slipperiness anointment and floor
smear, the stone salve's two targets); action timing the prose does not
state is confirmed. Timed modes carry their facts on the returned effect
(the dose convention); untimed modes record everything on the receipt and
resolve caller-side.
"""
from copy import deepcopy

try:
    from .game_time import encounter_clock, expiry_at, spend_action
except ImportError:  # bare-import fallback
    from game_time import encounter_clock, expiry_at, spend_action


def apply_powder(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                 mode_id, confirmed_action, duration_amount=None, target_id=None):
    """Spend a powder or salve whole on one confirmed mode from its prose."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the applying actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('powderProfile')
    if not profile or item['state'].get('consumed'):
        raise ValueError('An unconsumed supported powder or salve is required')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The powder must be carried by the applying actor')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent applying the powder')
    modes = profile['modesById']
    mode = modes.get(mode_id)
    if not mode:
        raise ValueError('Confirm a mode from the item description; known '
                         f'modes are: {sorted(modes)}')
    if target_id is None:
        target_id = actor_id
    duration = mode.get('duration')
    if duration and duration.get('dice') and duration_amount is None:
        raise ValueError(f"Roll {duration['dice']} and confirm the duration amount")
    clock = encounter_clock(encounter)
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], modeId=mode_id, modeText=mode['text'],
                   action=confirmed_action, targetId=target_id,
                   consumed=dict(kind='item-as-unit', ruling=profile['countRuling']),
                   status='applied')
    if duration:
        amount = duration_amount if duration.get('dice') else duration['amount']
        expiry = expiry_at(clock, duration['unit'], amount)
        receipt['expiry'] = expiry
        receipt['durationAmount'] = amount
        if duration.get('dice'):
            receipt['durationDice'] = duration['dice']
    if mode.get('facts'):
        receipt['facts'] = dict(mode['facts'])
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
