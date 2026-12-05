"""Extradimensional containers (item-system audit: the container family).

Canon: WONDROUS ITEMS.txt — the bag of holding opens into a nondimensional
space and weighs a fixed amount regardless of contents; the handy haversack
keeps the sought item always on top; the portable hole spreads into a
10-foot-deep extradimensional space; the efficient quiver produces its
stored items as if from a regular quiver. The container machine types the
placement and retrieval transactions the prose supports: weight-limited
placement with compartment assignment and per-compartment count limits, the
bag's overload-gated full-round retrieval (the ordinary backpack's stated
content limit in custodyRules supplies the comparison), the haversack's
move-action retrieval that never provokes, the inside-out spill with its
put-right reuse gate, and the bag/hole rupture pair — a rift that swallows
both containers forever, or a gate that also draws creatures within a
10-foot radius (the caller adjudicates that world effect).

Volume limits and living-creature air stay caller facts: no ledger item
carries volume data, and creatures are not ledger items. Overload rupture
cannot happen through the engine — placements over the stated limit are
refused before they land — so piercing and overload stay caller-adjudicated.
"""
from decimal import Decimal

from .game_time import spend_action
from .item_custody import (_available, _clear_equipment, _root, _subtree,
                           _unavailable, _weight_lb)


def _instance(inventory, instance_id):
    try:
        return inventory['itemsByInstanceId'][instance_id]
    except KeyError:
        raise ValueError(f'Unknown item instance: {instance_id}') from None


def _profile(definition):
    profile = definition.get('containerProfile')
    if not profile:
        raise ValueError(f'{definition["id"]} is not a typed container')
    return profile


def _descendants(inventory, container_instance_id):
    return _subtree(inventory['itemsByInstanceId'], container_instance_id) - {container_instance_id}


def _content_weight_lb(core, inventory, container_instance_id, compartment_id=None):
    """Own-weight sum of the container's descendants, each counted exactly once.

    With a compartment, only the contents assigned to that compartment count.
    """
    total = Decimal(0)
    for key in _descendants(inventory, container_instance_id):
        instance = inventory['itemsByInstanceId'][key]
        if compartment_id is not None \
                and (instance.get('state') or {}).get('compartmentId') != compartment_id:
            continue
        total += _weight_lb(core, instance['itemId'])
    return total


def _compartment(profile, compartment_id):
    compartments = profile.get('compartments') or []
    if compartment_id is None:
        if compartments:
            raise ValueError('Choose a compartment: '
                             + ', '.join(c['compartmentId'] for c in compartments))
        return None
    if not compartments:
        raise ValueError('This container has no compartments')
    for compartment in compartments:
        if compartment['compartmentId'] == compartment_id:
            return compartment
    raise ValueError(f'Unknown compartment: {compartment_id}')


def _check_weight_limit(core, inventory, container_instance_id, profile, compartment,
                        incoming_weight):
    limit_source = compartment if compartment is not None else profile
    limit = limit_source.get('contentsWeightLimitLb')
    if limit is None:
        return None
    compartment_id = compartment['compartmentId'] if compartment is not None else None
    content = _content_weight_lb(core, inventory, container_instance_id, compartment_id)
    if content + incoming_weight > Decimal(str(limit)):
        raise ValueError(f'Container content limit exceeded: {content + incoming_weight} lb '
                         f'of contents against a stated {limit} lb limit')
    return content


def _check_count_limit(inventory, container_instance_id, compartment):
    limit = compartment.get('contentsCountLimit')
    if limit is None:
        return
    compartment_id = compartment['compartmentId']
    filled = sum(1 for key in _descendants(inventory, container_instance_id)
                 if (inventory['itemsByInstanceId'][key].get('state') or {})
                 .get('compartmentId') == compartment_id)
    if filled >= limit:
        raise ValueError(f'The compartment already holds its stated {limit} items')


def _rupture_outcome(item_definition, container_definition):
    """Canon rupture outcome for placing the item into the container, or None.

    The receiving container's own prose rules first (the paired item placed
    within it); the placed item's prose second (it placed within the paired
    container). Bag and hole carry the same pair, so either side resolves.
    """
    container_rupture = (container_definition.get('containerProfile') or {}).get('rupture')
    if container_rupture and container_rupture.get('pairedItemId') == item_definition['id']:
        return container_rupture['whenPairedItemPlacedWithin']
    item_rupture = (item_definition.get('containerProfile') or {}).get('rupture')
    if item_rupture and item_rupture.get('pairedItemId') == container_definition['id']:
        return item_rupture['whenPlacedWithinPairedItem']
    return None


def _destroy_subtree(state, root_id):
    ids = _subtree(state['itemsByInstanceId'], root_id)
    _clear_equipment(state, ids)
    for key in ids:
        del state['itemsByInstanceId'][key]
    return ids


def place_in_container(core, state, instance_id, container_instance_id, *,
                       compartment_id=None):
    """Move a ledger item into an extradimensional container.

    The profile supplies the stated weight limit (per compartment when the
    container splits one) and any per-compartment count limit; the bag/hole
    rupture pair resolves before any capacity math. A rupture destroys both
    containers and everything inside them permanently and never moves the
    item — a gate receipt also flags the 10-foot-radius creatures drawn to
    the Astral Plane for the caller to adjudicate.
    """
    if instance_id == container_instance_id:
        raise ValueError('An item cannot contain itself')
    item = _instance(state, instance_id)
    container = _instance(state, container_instance_id)
    if container_instance_id in _subtree(state['itemsByInstanceId'], instance_id):
        raise ValueError('A container cannot be placed within its own contents')
    if item['location'].get('kind') == 'container' \
            and item['location'].get('containerInstanceId') == container_instance_id:
        raise ValueError('The item is already in that container')
    definition = core['inventory']['itemsById'][item['itemId']]
    container_definition = core['inventory']['itemsById'][container['itemId']]
    profile = _profile(container_definition)
    _available(_root(state['itemsByInstanceId'], container_instance_id), _unavailable(state))
    if (state['itemsByInstanceId'][container_instance_id].get('state') or {}).get('insideOut'):
        raise ValueError('The bag is inside out — put it right before using it again')

    outcome = _rupture_outcome(definition, container_definition)
    if outcome:
        destroyed = sorted(_destroy_subtree(state, instance_id)
                           | _destroy_subtree(state, container_instance_id))
        receipt = dict(placedInstanceId=instance_id, containerInstanceId=container_instance_id,
                       rupture=dict(effect=outcome['effect'], text=outcome['text'],
                                    destroyedInstanceIds=destroyed))
        if outcome['effect'] == 'gate':
            receipt['rupture']['creaturesDrawn'] = dict(radiusFt=10, to='the Astral Plane',
                                                        adjudicatedBy='caller')
        return state, receipt

    compartment = _compartment(profile, compartment_id)
    incoming = _weight_lb(core, item['itemId'])
    content = _check_weight_limit(core, state, container_instance_id, profile,
                                  compartment, incoming)
    if compartment is not None:
        _check_count_limit(state, container_instance_id, compartment)
    item['location'] = dict(kind='container', containerInstanceId=container_instance_id)
    if compartment is not None:
        item.setdefault('state', {})['compartmentId'] = compartment['compartmentId']
    receipt = dict(placedInstanceId=instance_id, containerInstanceId=container_instance_id)
    if compartment is not None:
        receipt['compartmentId'] = compartment['compartmentId']
    if content is not None:
        receipt['contentWeightLb'] = float(content + incoming)
        receipt['contentLimitLb'] = (compartment if compartment is not None else profile)['contentsWeightLimitLb']
    return state, receipt


def retrieve_from_container(core, state, instance_id, *, encounter=None, retriever_id=None):
    """Take a specific item out of an extradimensional container.

    The profile's retrieval facts set the action: the bag of holding goes
    full-round once its contents exceed the ordinary backpack's stated
    limit, the haversack is always a move action that never provokes, and
    the quiver and hole record only comparables (no action is stated in
    prose) — the receipt carries None for the caller to pick.
    """
    if retriever_id is None:
        raise ValueError('Name the retriever (the item lands in their carried gear)')
    item = _instance(state, instance_id)
    location = item['location']
    if location.get('kind') != 'container':
        raise ValueError('The item is not inside a container')
    container_instance_id = location['containerInstanceId']
    container = _instance(state, container_instance_id)
    container_definition = core['inventory']['itemsById'][container['itemId']]
    profile = _profile(container_definition)
    _available(_root(state['itemsByInstanceId'], container_instance_id), _unavailable(state))
    if (container.get('state') or {}).get('insideOut'):
        raise ValueError('The bag is inside out — put it right before using it again')
    retrieval = profile.get('retrieval') or {}
    action = retrieval.get('action')
    if retrieval.get('fullRoundWhenContentWeightExceedsComparable'):
        comparable_id = retrieval['ordinaryBackpackComparable']
        rules = core['inventory']['custodyRules'].get('containerCapacityLb', {})
        if comparable_id not in rules:
            raise ValueError(f'The comparable container {comparable_id} states no content limit')
        threshold = Decimal(str(rules[comparable_id]['limitLb']))
        if _content_weight_lb(core, state, container_instance_id) > threshold:
            action = 'full-round'
    if encounter is not None and action:
        spend_action(encounter, action)
    compartment_id = (item.get('state') or {}).get('compartmentId')
    if compartment_id:
        item['state'].pop('compartmentId', None)
    item['location'] = dict(kind='carrier', actorId=retriever_id)
    receipt = dict(retrievedInstanceId=instance_id, containerInstanceId=container_instance_id,
                   action=action,
                   provokesAttackOfOpportunity=retrieval.get('provokesAttackOfOpportunity'))
    if retrieval.get('comparableTo'):
        receipt['retrievalComparableTo'] = retrieval['comparableTo']
    if compartment_id:
        receipt['fromCompartmentId'] = compartment_id
    return (state, encounter, receipt) if encounter is not None else (state, receipt)


def turn_inside_out(core, state, instance_id, *, location_id):
    """Spill the bag's contents unharmed; the bag waits to be put right."""
    item = _instance(state, instance_id)
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = _profile(definition)
    if not profile.get('turnInsideOut'):
        raise ValueError('This container records no inside-out procedure')
    descendants = sorted(_descendants(state, instance_id))
    for key in descendants:
        state['itemsByInstanceId'][key]['location'] = dict(kind='world', locationId=location_id)
        state['itemsByInstanceId'][key].setdefault('state', {}).pop('compartmentId', None)
    item.setdefault('state', {})['insideOut'] = True
    receipt = dict(turnedInsideOutInstanceId=instance_id, spilledInstanceIds=descendants,
                   contents='spill out, unharmed')
    return state, receipt


def put_bag_right(state, instance_id):
    item = _instance(state, instance_id)
    if not (item.get('state') or {}).get('insideOut'):
        raise ValueError('The bag is not inside out')
    item['state'].pop('insideOut')
    return state, dict(putRightInstanceId=instance_id)
