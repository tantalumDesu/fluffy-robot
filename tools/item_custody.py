"""Persistent item instances, custody, equipment, and mundane purchases."""
from copy import deepcopy
from decimal import Decimal
import re
from uuid import uuid4

from .equipment_slots import allocate_slots
from .item_purchase import purchase_items
from .composed_items import effective_item_core


def new_inventory(*, balances_cp=None):
    return dict(itemsByInstanceId={}, equipmentByActorId={}, balancesCp=dict(balances_cp or {}),
                unavailableCarrierIds=[], mountCreatureIdByInstanceId={})


def _root(items, instance_id):
    if instance_id not in items:
        raise ValueError('Unknown item instance')
    seen = set()
    while True:
        if instance_id in seen:
            raise ValueError('Container custody cannot contain a cycle')
        seen.add(instance_id)
        location = items[instance_id]['location']
        if location['kind'] != 'container':
            return location
        instance_id = location['containerInstanceId']


def _subtree(items, instance_id):
    found = {instance_id}
    while True:
        added = {key for key, item in items.items()
                 if item['location'].get('containerInstanceId') in found} - found
        if not added:
            return found
        found.update(added)


def _definition_id(core, item):
    return core['inventory']['itemsById'][item['itemId']].get('baseItemId', item['itemId'])


def _is_vehicle(core, item_id):
    return 'pulledVehicle' in core['inventory']['itemsById'][item_id]


def purchase_location_for(core, item_id, buyer_id):
    """Where a purchased unit lands: carried, or world-held for a pulled vehicle."""
    if _is_vehicle(core, item_id):
        return dict(kind='world', stored=True, storedByActorId=buyer_id)
    return dict(kind='carrier', actorId=buyer_id)


def _weight_lb(core, item_id, item=None):
    pounds = (item or {}).get('weightLbOverride', core['inventory']['itemsById'][item_id].get('weightLb'))
    if pounds is None:
        raise ValueError(f'Unknown weight for {item_id}; a content limit cannot be checked')
    return Decimal(str(pounds))


def _content_weight_lb(core, items, container_id, *, exclude=()):
    """Own-weight sum of the container's descendants, each counted exactly once."""
    descendants = _subtree(items, container_id) - {container_id} - set(exclude)
    return sum((_weight_lb(core, items[key]['itemId'], items[key]) for key in descendants), Decimal(0))


def _container_capacity_lb(core, state, items, container_id):
    """Stated content limit, the mount's light load for saddlebags, or None for a vehicle."""
    rules = core['inventory']['custodyRules']
    item_id = _definition_id(core, items[container_id])
    if item_id in rules.get('containerCapacityLb', {}):
        return Decimal(str(rules['containerCapacityLb'][item_id]['limitLb']))
    if item_id in {entry['itemId'] for entry in rules.get('mountLightLoadContainerIds', [])}:
        root = _root(items, container_id)
        creature_id = state.get('mountCreatureIdByInstanceId', {}).get(root.get('actorId'))
        if root['kind'] != 'carrier' or not creature_id:
            raise ValueError("Saddlebags hold up to the mount's light load; record the mount in the ledger first")
        light = core['companions']['creaturesById'][creature_id].get('carryingCapacity', {}).get('lightLb')
        if light is None:
            raise ValueError('The mount states no light load; the saddlebags stay empty')
        return Decimal(str(light))
    if item_id in {entry['itemId'] for entry in rules.get('vehicleContainerIds', [])}:
        return None
    raise ValueError('Container has no stated content limit')


def _check_container_capacity(core, state, items, target, *, exclude=(), incoming_lb=Decimal(0)):
    if target['kind'] != 'container':
        return
    container_id = target['containerInstanceId']
    capacity = _container_capacity_lb(core, state, items, container_id)
    if capacity is None:
        return
    content = _content_weight_lb(core, items, container_id, exclude=exclude)
    if content + incoming_lb > capacity:
        raise ValueError(f'Container content limit exceeded: {content + incoming_lb} lb of contents '
                         f'against a stated {capacity} lb limit')


def _unavailable(state, extra=()):
    return set(state.get('unavailableCarrierIds', ())) | set(extra)


def _available(root, unavailable):
    if root['kind'] == 'carrier' and root['actorId'] in unavailable:
        raise ValueError('Item carrier is unavailable')


def _location(core, items, location):
    kind = location.get('kind')
    field = {'carrier': 'actorId', 'container': 'containerInstanceId', 'world': 'locationId'}.get(kind)
    if not field or (kind != 'world' and
                     (not isinstance(location.get(field), str) or not location[field])):
        raise ValueError('Invalid item location')
    if kind == 'world' and location.get('locationId') is not None and (
            not isinstance(location['locationId'], str) or not location['locationId']):
        raise ValueError('Invalid world location')
    if kind == 'container':
        host = items.get(location[field])
        if (not host or core['inventory']['itemsById'][host['itemId']].get('baseItemId', host['itemId'])
                not in core['inventory']['custodyRules']['containerItemIds']):
            raise ValueError('Destination is not a recognized container instance')
    if (location.get('dropped') or location.get('stored')) and kind != 'world':
        raise ValueError('Only a world item can be dropped or stored')
    if location.get('dropped') and location.get('stored'):
        raise ValueError('An item cannot be both dropped and stored')
    for flag, hint in (('dropped', 'droppedByActorId'), ('stored', 'storedByActorId')):
        attribution = location.get(hint)
        if attribution is not None and (not location.get(flag)
                                        or not isinstance(attribution, str) or not attribution):
            raise ValueError('Drop and storage attribution needs its flag and a nonempty actor ID')
    return {key: value for key, value in location.items() if key in ('kind', field, 'dropped', 'droppedByActorId', 'stored', 'storedByActorId')}


def _clear_equipment(state, instance_ids):
    for assignments in state['equipmentByActorId'].values():
        for instance_id in instance_ids:
            assignments.pop(instance_id, None)


def add_item(core, state, item_id, location, *, owner_id=None, instance_id=None, item_state=None,
             weight_lb=None):
    """Register purchased, granted, or discovered gear without changing funds."""
    core = effective_item_core(core, state)
    if item_id not in core['inventory']['itemsById']:
        raise ValueError('Unknown catalogue item')
    if weight_lb is not None:
        try:
            weight = Decimal(str(weight_lb))
        except Exception as exc:
            raise ValueError('Weight override must be a known nonnegative number') from exc
        if not weight.is_finite() or weight < 0:
            raise ValueError('Weight override must be a known nonnegative number')
        weight_lb = float(weight)
    out = deepcopy(state)
    items = out['itemsByInstanceId']
    prefix = re.sub(r'[^A-Za-z0-9]', '', owner_id or '') or 'UNOWNED'
    key = instance_id or f'{prefix}-{uuid4().hex}'
    if key in items:
        raise ValueError('Item instance already exists')
    target = _location(core, items, location)
    _available(_root(items, target['containerInstanceId']) if target['kind'] == 'container' else target,
               _unavailable(state))
    if _is_vehicle(core, item_id) and target['kind'] != 'world':
        raise ValueError('A pulled vehicle is held at a world location, never carried or nested')
    if target['kind'] == 'container':
        _check_container_capacity(core, state, items, target,
                                  incoming_lb=_weight_lb(core, item_id, {'weightLbOverride': weight_lb}
                                                         if weight_lb is not None else {}))
    items[key] = dict(instanceId=key, itemId=item_id, originalOwnerId=owner_id,
                      currentOwnerId=owner_id, location=target,
                      state=deepcopy(item_state or {}))
    if weight_lb is not None:
        items[key]['weightLbOverride'] = weight_lb
    return out, key


def buy_items(core, state, buyer_id, quantities_by_item_id, **context):
    """Debit funds and mint carried instances in one returned state."""
    receipt = purchase_items(core, quantities_by_item_id,
                             funds_cp=state['balancesCp'].get(buyer_id, 0), **context)
    out = state
    created = []
    for line in receipt['lines']:
        for _ in range(line['quantity']):
            out, key = add_item(core, out, line['itemId'],
                                purchase_location_for(core, line['itemId'], buyer_id),
                                owner_id=buyer_id)
            created.append(key)
    out['balancesCp'][buyer_id] = receipt['remainingCp']
    return out, dict(receipt, instanceIds=created)


def move_item(core, state, instance_id, destination, *, access_confirmed=False, unavailable_actor_ids=()):
    """Move an item and its nested contents; never change ownership implicitly."""
    core = effective_item_core(core, state)
    if access_confirmed is not True:
        raise ValueError('Confirm access to the item and destination')
    out = deepcopy(state)
    items = out['itemsByInstanceId']
    unavailable = _unavailable(state, unavailable_actor_ids)
    _available(_root(items, instance_id), unavailable)
    old = items[instance_id]['location']
    target = _location(core, items, destination)
    if _is_vehicle(core, items[instance_id]['itemId']) and target['kind'] != 'world':
        raise ValueError('A pulled vehicle is held at a world location, never carried or nested')
    if target['kind'] == 'container':
        moved = _subtree(items, instance_id)
        incoming = sum((_weight_lb(core, items[key]['itemId'], items[key]) for key in moved), Decimal(0))
        _check_container_capacity(core, state, items, target, exclude=moved, incoming_lb=incoming)
    items[instance_id]['location'] = target
    _available(_root(items, instance_id), unavailable)
    if old != target:
        _clear_equipment(out, _subtree(items, instance_id))
    return out


def transfer_item(core, state, instance_id, new_owner_id, destination, **access):
    if not isinstance(new_owner_id, str) or not new_owner_id:
        raise ValueError('A transfer requires a new owner ID')
    out = move_item(core, state, instance_id, destination, **access)
    out['itemsByInstanceId'][instance_id]['currentOwnerId'] = new_owner_id
    return out


def drop_item(core, state, instance_id, location_id=None, **access):
    root = _root(state['itemsByInstanceId'], instance_id)
    destination = dict(kind='world', dropped=True)
    if location_id is not None:
        destination['locationId'] = location_id
    actor = root.get('actorId') or root.get('droppedByActorId') or root.get('storedByActorId')
    if actor is not None:
        destination['droppedByActorId'] = actor
    return move_item(core, state, instance_id, destination, **access)


def store_item(core, state, instance_id, location_id=None, **access):
    """Set an item aside in tracked world custody without requiring a location identifier."""
    root = _root(state['itemsByInstanceId'], instance_id)
    destination = dict(kind='world', stored=True)
    if location_id is not None:
        destination['locationId'] = location_id
    actor = root.get('actorId') or root.get('storedByActorId') or root.get('droppedByActorId')
    if actor is not None:
        destination['storedByActorId'] = actor
    return move_item(core, state, instance_id, destination, **access)


def _leave_set(items, instance_id):
    if instance_id not in items:
        raise ValueError('Unknown item instance')
    location = items[instance_id]['location']
    if location['kind'] != 'world' or not (location.get('dropped') or location.get('stored')):
        raise ValueError('Only a dropped or stored world item can be left behind')
    return _subtree(items, instance_id)


def preview_leave_behind(core, state, instance_id):
    """List the exact instances and contents a Leave behind choice will remove."""
    core = effective_item_core(core, state)
    items = state['itemsByInstanceId']
    removed = _leave_set(items, instance_id)
    return dict(instanceId=instance_id, locationId=items[instance_id]['location'].get('locationId'),
                requiresContentsConfirmation=len(removed) > 1,
                items=[dict(instanceId=key, itemId=items[key]['itemId'],
                            name=core['inventory']['itemsById'][items[key]['itemId']]['name'],
                            location=deepcopy(items[key]['location']))
                       for key in (instance_id, *sorted(removed - {instance_id}))])


def request_leave_behind(state, instance_id, *, confirm_contents=False):
    """Player proposal: mark a dropped/stored item to be left behind.

    The request removes nothing: the instance stays tracked until the DM
    confirms it in the campaign ledger (owner ruling 2026-12-14: the player
    proposes, the DM confirms). Picking the item up or moving it withdraws
    the request. The proposal snapshots the exact instance set it covers, so
    a confirmation whose contents changed since refuses and the player
    re-proposes over the new contents.
    """
    out = deepcopy(state)
    items = out['itemsByInstanceId']
    removed = _leave_set(items, instance_id)
    if len(removed) > 1 and confirm_contents is not True:
        raise ValueError('Confirm leaving the container and its contents behind')
    location = items[instance_id]['location']
    location['leaveBehindRequested'] = True
    location['leaveBehindContentsConfirmed'] = (confirm_contents is True)
    location['leaveBehindProposedInstanceIds'] = sorted(removed)
    return out


def leave_behind_requests(state):
    """Instance IDs with a pending leave-behind request (the DM's confirm queue)."""
    return sorted(key for key, item in state['itemsByInstanceId'].items()
                  if item['location'].get('leaveBehindRequested'))


def leave_behind(state, instance_id, *, confirm_contents=False):
    """Effective removal from tracked play: the DM confirming a pending request.

    Fail closed: without the player's recorded request (`request_leave_behind`)
    nothing is removed, and a set that grew since the proposal refuses too
    (`Contents changed since the request`) — the player re-proposes over the
    new contents. A set that merely shrank confirms fine: nothing extra is
    lost, and the record names what actually left.
    """
    out = deepcopy(state)
    items = out['itemsByInstanceId']
    removed = _leave_set(items, instance_id)
    if not items[instance_id]['location'].get('leaveBehindRequested'):
        raise ValueError('Leave behind takes effect only when the DM confirms a pending request')
    proposed = set(items[instance_id]['location'].get('leaveBehindProposedInstanceIds') or ())
    if removed - proposed:
        raise ValueError('Contents changed since the request; have the player re-propose')
    if len(removed) > 1 and confirm_contents is not True:
        raise ValueError('Confirm leaving the container and its contents behind')
    _clear_equipment(out, removed)
    for key in removed:
        del items[key]
    return out


def replace_item_definition(core, state, instance_id, new_item_id, *, access_confirmed=False,
                            unavailable_actor_ids=()):
    """Confirmed form/quality change; preserve identity, custody, owner and state."""
    core = effective_item_core(core, state)
    if access_confirmed is not True or new_item_id not in core['inventory']['itemsById']:
        raise ValueError('Confirm the replacement catalogue definition and access')
    if instance_id not in state['itemsByInstanceId']:
        raise ValueError('Unknown item instance')
    if _is_vehicle(core, new_item_id) and state['itemsByInstanceId'][instance_id]['location']['kind'] != 'world':
        raise ValueError('A pulled vehicle is held at a world location, never carried or nested')
    out = deepcopy(state)
    items = out['itemsByInstanceId']
    _available(_root(items, instance_id), _unavailable(state, unavailable_actor_ids))
    if len(_subtree(items, instance_id)) > 1 and core['inventory']['itemsById'][new_item_id].get('baseItemId', new_item_id) not in core['inventory']['custodyRules']['containerItemIds']:
        raise ValueError('Empty the container before replacing its definition')
    items[instance_id]['itemId'] = new_item_id
    _clear_equipment(out, [instance_id])
    return out


def equipment_for(state, actor_id, *, unavailable_actor_ids=()):
    if actor_id in _unavailable(state, unavailable_actor_ids):
        return []
    return [dict(deepcopy(assignment), instanceId=key, itemId=state['itemsByInstanceId'][key]['itemId'])
            for key, assignment in state['equipmentByActorId'].get(actor_id, {}).items()]


def equip_item(core, state, actor_id, instance_id, *, unavailable_actor_ids=(), **assignment):
    core = effective_item_core(core, state)
    if actor_id in _unavailable(state, unavailable_actor_ids):
        raise ValueError('Item carrier is unavailable')
    if instance_id not in state['itemsByInstanceId']:
        raise ValueError('Unknown item instance')
    item = state['itemsByInstanceId'][instance_id]
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('Only directly carried items can be equipped')
    rules = core['inventory']['custodyRules']
    if _definition_id(core, item) in {entry['itemId'] for entry in rules.get('mountLightLoadContainerIds', [])}:
        if assignment.get('slotId') != 'saddle' or actor_id not in state.get('mountCreatureIdByInstanceId', {}):
            raise ValueError('Saddlebags wear on the saddle of a mount recorded in the ledger')
    # Mount and vehicle slots (campaign ruling, 2026-12-06): a slot from the
    # mount-slot relation is claimable only by an actor recorded as a mount
    # in the ledger — the saddlebags precedent generalized to hooves,
    # barding, bridle, harness, yoke, and vehicle.
    if assignment.get('slotId') in core['inventory']['equipmentSlots'].get('mountSlotIds', ()) \
            and actor_id not in state.get('mountCreatureIdByInstanceId', {}):
        raise ValueError(f'Mount-slot {assignment.get("slotId")} wear requires an actor '
                         'recorded as a mount in the ledger')
    out = deepcopy(state)
    out['equipmentByActorId'].setdefault(actor_id, {})[instance_id] = deepcopy(assignment)
    allocate_slots(core, equipment_for(out, actor_id))
    return out


def unequip_item(state, actor_id, instance_id):
    out = deepcopy(state)
    out['equipmentByActorId'].get(actor_id, {}).pop(instance_id, None)
    return out


def inventory_for(core, state, actor_id, *, unavailable_actor_ids=()):
    """One sheet view; dropped roots and their contents do not count toward load."""
    core = effective_item_core(core, state)
    items = state['itemsByInstanceId']
    available = actor_id not in _unavailable(state, unavailable_actor_ids)
    carried, dropped, stored, unknown = [], [], [], []
    weight = Decimal(0)
    magic = {}
    for key, item in items.items():
        root = _root(items, key)
        if root.get('actorId') == actor_id and available:
            carried.append(key)
            pounds = _weight_lb(core, item['itemId'], item) if (
                item.get('weightLbOverride') is not None or
                core['inventory']['itemsById'][item['itemId']].get('weightLb') is not None) else None
            if pounds is None:
                unknown.append(key)
            else:
                weight += Decimal(str(pounds))
        if root.get('dropped') and actor_id in (item['currentOwnerId'], root.get('droppedByActorId')):
            dropped.append(key)
        if root.get('stored') and actor_id in (item['currentOwnerId'], root.get('storedByActorId')):
            stored.append(key)
    equipment = equipment_for(state, actor_id, unavailable_actor_ids=unavailable_actor_ids)
    worn_slots = {entry['instanceId']: entry.get('slotId') for entry in equipment}
    for key in (*carried, *dropped, *stored):
        item_id = items[key]['itemId']
        definition = core['inventory']['itemsById'][item_id]
        if 'magicEffectIds' in definition:
            magic[key] = dict(itemId=item_id, baseItemId=definition['baseItemId'],
                              effectIds=definition['magicEffectIds'], materialId=definition['magicMaterialId'],
                              manualPropertyIds=definition['manualPropertyIds'])
        elif definition['kind'] == 'magic-accessory':
            usage = items[key]['state']
            magic[key] = dict(itemId=item_id, resolution=definition.get('resolution', 'supported-workflow'),
                              source=definition['source'])
            if 'pairedWear' in definition:
                worn = worn_slots.get(key) in definition['allowedSlotIds']
                magic[key].update(pairWorn=worn, pieceCount=definition['pairedWear']['pieceCount'],
                                  modifiers=[grant['modifier'] for grant in definition['itemGrants']] if worn else [])
            for field in ('remainingCharges', 'consumed', 'metamagicRodUsage'):
                if field in usage:
                    magic[key][field] = deepcopy(usage[field])
    return dict(magicItemsByInstanceId=magic, carriedInstanceIds=carried, droppedInstanceIds=dropped, storedInstanceIds=stored,
                leaveBehindRequestedInstanceIds=[k for k in (*dropped, *stored)
                                                if state['itemsByInstanceId'][k]['location'].get('leaveBehindRequested')],
                purse=purse_for(core, state, actor_id),
                knownCarriedWeightLb=float(weight), carriedWeightLb=None if unknown or not available else float(weight),
                unknownWeightInstanceIds=unknown, carrierAvailable=available,
                equipment=equipment)


def transition_mount_inventory(core, history, mount_state, inventory_state, event, *, drop_location_id=None, **context):
    """Apply a mount service event and any death drop as one returned transaction."""
    from .paladin_mount import transition_mount

    if mount_state.get('gear'):
        raise ValueError('Migrate legacy mount gear into the item ledger first')
    updated, encounter, outcome = transition_mount(core, history, mount_state, event, **context)
    inventory = deepcopy(inventory_state)
    mounts = inventory.setdefault('mountCreatureIdByInstanceId', {})
    if event == 'call':
        mounts[updated['mountLink']['instanceId']] = updated['mountLink']['definitionId']
    elif event == 'death' and outcome['mountInstanceId'] is not None:
        mounts.pop(outcome['mountInstanceId'], None)
    if event == 'death':
        carrier = outcome['mountInstanceId']
        roots = [key for key, item in inventory['itemsByInstanceId'].items()
                 if item['location'] == dict(kind='carrier', actorId=carrier)]
        for key in roots:
            inventory = drop_item(core, inventory, key, drop_location_id, access_confirmed=True)
        outcome['droppedInstanceIds'] = roots
    unavailable = _unavailable(inventory)
    if event == 'call':
        unavailable.discard(updated['mountLink']['instanceId'])
    elif outcome['mountInstanceId'] is not None:
        unavailable.add(outcome['mountInstanceId'])
    inventory['unavailableCarrierIds'] = sorted(unavailable)
    return updated, inventory, encounter, outcome


def vehicle_cargo_weight_lb(core, state, instance_id):
    """Contents weight of a vehicle instance; pass it to evaluate_vehicle_load as cargo."""
    core = effective_item_core(core, state)
    items = state['itemsByInstanceId']
    if instance_id not in items or not _is_vehicle(core, items[instance_id]['itemId']):
        raise ValueError('Not a pulled vehicle instance')
    return float(_content_weight_lb(core, items, instance_id))


def purse_for(core, state, actor_id):
    """Display the existing balance; denominations are not a second ledger."""
    balance = state['balancesCp'].get(actor_id, 0)
    if type(balance) is not int or balance < 0:
        raise ValueError('Purse balance must be a nonnegative integer in copper')
    remaining, display = balance, {}
    denominations = core['inventory']['tradeRules']['purse']['denominationsCp']
    for coin, value in sorted(denominations.items(), key=lambda entry: -entry[1]):
        display[coin], remaining = divmod(remaining, value)
    return dict(balanceCp=balance, denominations=display)


def quote_sale(core, state, seller_id, instance_ids):
    """Preview standard merchant offers for accessible, seller-owned gear."""
    core = effective_item_core(core, state)
    ids, items = tuple(instance_ids), state['itemsByInstanceId']
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('Select distinct item instances to sell')
    inventory = core['inventory']
    rule = inventory['tradeRules']['sale']
    lines = []
    for key in ids:
        if key not in items:
            raise ValueError('Unknown item instance')
        item = items[key]
        if item['currentOwnerId'] != seller_id:
            raise ValueError('Only the current owner can sell an item')
        root = _root(items, key)
        _available(root, _unavailable(state))
        is_vehicle = _is_vehicle(core, item['itemId'])
        if is_vehicle:
            if root['kind'] != 'world':
                raise ValueError('A pulled vehicle must remain at its world location for sale')
        elif root['kind'] != 'carrier':
            raise ValueError('Retrieve the item before selling it')
        if len(_subtree(items, key)) != 1:
            raise ValueError('Empty the container before selling it')
        definition = inventory['itemsById'][item['itemId']]
        if definition.get('category') in rule['excludedCategories']:
            raise ValueError('Trade goods require a separate sale ruling')
        price = definition.get(inventory['purchaseRules']['priceField'])
        if price is None:
            # Composed campaign definitions quote their market value from the
            # transcribed creation tables at registration; that recorded value
            # is their sale basis. A definition with neither refuses rather
            # than guessing.
            price = definition.get('marketPriceCp')
        if price is None:
            raise ValueError('Item has no listed sale basis')
        amount = price * rule['priceNumerator'] // rule['priceDenominator']
        if amount <= 0:
            raise ValueError('Item has no positive standard merchant offer')
        lines.append(dict(instanceId=key, itemId=item['itemId'], listedPriceCp=price, offerCp=amount))
    total = sum(line['offerCp'] for line in lines)
    balance = purse_for(core, state, seller_id)['balanceCp']
    return dict(lines=lines, totalCp=total, balanceCp=balance, resultingBalanceCp=balance+total)


def sell_items(core, state, seller_id, merchant_id, instance_ids, *, sale_confirmed=False):
    """Credit the sale and transfer the same instances in one returned state."""
    if sale_confirmed is not True or not merchant_id or seller_id == merchant_id:
        raise ValueError('Confirm access and the sale with a separate merchant')
    receipt = quote_sale(core, state, seller_id, instance_ids)
    out = state
    for line in receipt['lines']:
        item = out['itemsByInstanceId'][line['instanceId']]
        if _is_vehicle(core, item['itemId']):
            destination = deepcopy(item['location'])
        else:
            destination = dict(kind='carrier', actorId=merchant_id)
        out = transfer_item(core, out, line['instanceId'], merchant_id,
                            destination, access_confirmed=True)
    out['balancesCp'][seller_id] = receipt['resultingBalanceCp']
    return out, receipt


def adjust_purse(core, state, actor_id, delta_cp):
    """Record a confirmed award or expense outside a purchase or sale."""
    if type(delta_cp) is not int:
        raise ValueError('Purse adjustment must be whole copper')
    balance = purse_for(core, state, actor_id)['balanceCp'] + delta_cp
    if balance < 0:
        raise ValueError('Insufficient funds for purse adjustment')
    out = deepcopy(state)
    out['balancesCp'][actor_id] = balance
    return out
