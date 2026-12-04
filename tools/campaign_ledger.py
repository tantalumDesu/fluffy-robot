"""Authoritative campaign ledger for the DM layer.

The DM layer owns the campaign state: the party roster, the item-custody
ledger, identification discoveries, experience awards, and the adjudication
rulings log. It is accessible (documented, tested, composed from the ordinary
custody helpers) and separate from the player layer: player helpers receive
explicit views (`player_campaign_view`, `player_inventory`) and never the
ledger itself. Nothing here mutates the catalogue; every transaction returns
the next ledger state, core-first, like the rest of the engine.

Canon: SPECIFIC CURSED ITEMS.txt — "An identify spell only has a 1% chance per
caster level to reveal a cursed item's true properties, including the cursed
aspect. Analyze dweomer reveals the true nature of a cursed item." Identify
carries no stated failure convention for non-cursed items, so a non-cursed
identify simply reveals (a DM confirmation, not a rolled chance), and analyze
dweomer reveals unless the attended object saves (the caller confirms the save
outcome; unattended objects never save).
"""
from copy import deepcopy

from .item_custody import (add_item, adjust_purse, equipment_for, inventory_for, move_item,
                           new_inventory, purse_for, sell_items)
from .item_purchase import purchase_items
from .loot_visibility import player_inventory, reveal_loot, set_loot_appearance

IDENTIFY_SPELLS = ('identify', 'analyze-dweomer')


def new_campaign_ledger(*, day_id=0):
    """A fresh campaign: roster, custody ledger, and the record counters."""
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    return dict(dayId=day_id, party=[], inventory=new_inventory(), identifications=[],
                reveals=[], xpLedger=[], purchases=[], sales=[], treasure=[], rulings=[],
                nextEntryId=1)


def _entry(updated, payload):
    """Consume the next record ID from the updated copy, never the caller's ledger."""
    entry = dict(entryId=updated['nextEntryId'], dayId=updated['dayId'], **payload)
    updated['nextEntryId'] += 1
    return entry


def add_party_member(ledger, actor_id, *, record=None):
    """Join the party; `record` carries whatever campaign facts the DM tracks."""
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError('Supply the joining actor ID')
    if actor_id in ledger['party']:
        raise ValueError(f'{actor_id} is already in the party')
    updated = deepcopy(ledger)
    updated['party'] = sorted(updated['party'] + [actor_id])
    return updated


def remove_party_member(core, ledger, actor_id, *, drop_location=None):
    """Leave the party; refuse while the actor still holds or wears items.

    `drop_location` (a world location) moves everything the actor carries or
    wears there first, contents included; owned items in tracked storage stay
    owned and must be transferred or taken by the leaving actor's own choice.
    """
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    updated = deepcopy(ledger)
    state = updated['inventory']
    held = {key for key in inventory_for(core, state, actor_id)['carriedInstanceIds']}
    worn = {entry['instanceId'] for entry in equipment_for(state, actor_id)}
    if (held or worn) and drop_location is None:
        raise ValueError(f'{actor_id} still holds {len(held | worn)} item(s); '
                         'confirm a drop location or transfer them first')
    if drop_location is not None:
        for key in sorted(worn):
            from .item_custody import unequip_item
            state = unequip_item(state, actor_id, key)
        for key in sorted(held | worn):
            state = move_item(core, state, key, drop_location, access_confirmed=True)
    updated['inventory'] = state
    updated['party'] = [member for member in updated['party'] if member != actor_id]
    return updated


def set_campaign_day(ledger, day_id):
    """Advance the campaign clock; the day never moves backwards."""
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    if day_id < ledger['dayId']:
        raise ValueError('The campaign day cannot move backwards')
    updated = deepcopy(ledger)
    updated['dayId'] = day_id
    return updated


def _cursed_item_ids(core):
    return {record['itemId'] for record in core['inventory']['specificCursedItemsById'].values()}


def grant_item(core, ledger, item_id, location, *, owner_id=None, apparent_name=None):
    """Grant any catalogue item through ordinary custody.

    Specific cursed items are concealed by default (the corpus introduction:
    detect magic yields a misleading aura), taking `apparent_name` or the
    plain `Unidentified item`; a non-cursed item conceals only when the DM
    supplies an apparent name.
    """
    updated = deepcopy(ledger)
    state, key = add_item(core, updated['inventory'], item_id, location, owner_id=owner_id)
    updated['inventory'] = state
    if item_id in _cursed_item_ids(core) or apparent_name is not None:
        updated['inventory'] = set_loot_appearance(
            updated['inventory'], key, apparent_name or 'Unidentified item')
    return updated, key


def identify_item(core, ledger, instance_id, *, spell_id, caster_level=None,
                  roll_percent=None, save_failed=None, observer_id=None):
    """Adjudicate an identification attempt against the corpus convention.

    Identify reveals a non-cursed item outright; for a cursed item it needs a
    rolled d% at or under the caster level (1% per caster level). Analyze
    dweomer reveals unless the attended object saves — the caller confirms
    the save outcome (`save_failed=True` means the object failed or was never
    attended). Every attempt is recorded, successful or not.
    """
    if spell_id not in IDENTIFY_SPELLS:
        raise ValueError(f'Spell must be one of {", ".join(IDENTIFY_SPELLS)}')
    if observer_id is not None and observer_id not in ledger['party']:
        raise ValueError(f'{observer_id} is not in the party')
    updated = deepcopy(ledger)
    state = updated['inventory']
    item = state['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Identify an item in the campaign ledger')
    presentation = item.get('lootPresentation')
    cursed = item['itemId'] in _cursed_item_ids(core)
    already_concealed = bool(presentation and not presentation['revealed'])
    if not cursed and not already_concealed:
        raise ValueError('The item’s identity is not concealed')
    revealed = False
    if spell_id == 'identify':
        if cursed:
            if type(caster_level) is not int or caster_level < 1:
                raise ValueError('Identify needs the caster level for the 1%-per-level chance')
            if type(roll_percent) is not int or not 1 <= roll_percent <= 100:
                raise ValueError('Roll the d% for the cursed item’s 1%-per-caster-level chance')
            revealed = roll_percent <= caster_level
        else:
            revealed = True
    else:
        if save_failed is not True:
            if save_failed is False:
                revealed = False
            else:
                raise ValueError('Confirm the Will save outcome; unattended objects '
                                 'never save (pass save_failed=True)')
            revealed = False
        else:
            revealed = True
    if revealed:
        if not presentation:
            state = set_loot_appearance(state, instance_id, 'Unidentified item')
        state = reveal_loot(state, instance_id, confirmed=True, observers=None if observer_id is None else [observer_id])
    updated['inventory'] = state
    updated['identifications'].append(_entry(updated, dict(
        instanceId=instance_id, spellId=spell_id, casterLevel=caster_level,
        rollPercent=roll_percent, saveFailed=save_failed, observerId=observer_id,
        revealed=revealed)))
    return updated


def share_identification(ledger, instance_id, *, observers=None):
    """Widen who knows an identified item's true identity.

    The caster learned it; the party sharing the knowledge is the DM's call.
    Pass `observers` (party members) to widen the observer set cumulatively,
    or omit it to make the knowledge public. Every share is recorded.
    """
    updated = deepcopy(ledger)
    item = updated['inventory']['itemsByInstanceId'].get(instance_id)
    if item is None or not item.get('lootPresentation'):
        raise ValueError('Share an item the campaign ledger has concealed')
    if observers is not None:
        if not isinstance(observers, (list, tuple)) or not observers:
            raise ValueError('Share with a non-empty list of party members, or omit it to share publicly')
        for actor_id in observers:
            if actor_id not in ledger['party']:
                raise ValueError(f'{actor_id} is not in the party')
    updated['inventory'] = reveal_loot(updated['inventory'], instance_id, confirmed=True,
                                       observers=observers)
    updated['reveals'].append(_entry(updated, dict(
        instanceId=instance_id,
        observers=None if observers is None else sorted(observers))))
    return updated


def award_xp(ledger, awards):
    """Record an experience award per party member; the caller applies advancement."""
    if not isinstance(awards, dict) or not awards:
        raise ValueError('Award XP as a mapping of actor ID to amount')
    for actor_id, amount in awards.items():
        if actor_id not in ledger['party']:
            raise ValueError(f'{actor_id} is not in the party')
        if type(amount) is not int or amount <= 0:
            raise ValueError('XP awards are positive whole numbers')
    updated = deepcopy(ledger)
    updated['xpLedger'].append(_entry(updated, dict(awards=dict(awards))))
    return updated


def purchase_for(core, ledger, actor_id, quantities_by_item_id, *, character_level=None,
                 initial_generation=False):
    """A party member buys catalogue units through the ordinary purchase flow.

    The shared purse in the custody ledger funds the purchase; each purchased
    unit lands in the buyer's carried custody as its own instance (quantities
    count catalogue units — two of Arrows (20) are two bundles). The
    transaction is recorded with the granted instance IDs; refusing when the
    purse cannot cover it, exactly like the standalone flow.
    """
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    funds = purse_for(core, ledger['inventory'], actor_id)['balanceCp']
    receipt = purchase_items(core, quantities_by_item_id, funds_cp=funds,
                             character_level=character_level,
                             initial_generation=initial_generation)
    updated = deepcopy(ledger)
    state = updated['inventory']
    state['balancesCp'][actor_id] = receipt['remainingCp']
    lines = []
    for line in receipt['lines']:
        instance_ids = []
        for _ in range(line['quantity']):
            state, key = add_item(core, state, line['itemId'],
                                  dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
            instance_ids.append(key)
        lines.append(dict(line, instanceIds=instance_ids))
    updated['inventory'] = state
    updated['purchases'].append(_entry(updated, dict(
        actorId=actor_id, lines=lines, totalCp=receipt['totalCp'],
        resultingBalanceCp=receipt['remainingCp'])))
    return updated


def sell_to(core, ledger, seller_id, merchant_id, instance_ids):
    """A party member sells to a separate merchant through the ordinary flow.

    The standard merchant offer credits the seller's purse and transfers the
    instances to the merchant in one state; the transaction is recorded with
    each line's offer. Items with no sale basis (cursed loot included) refuse
    in the quote, per the custody rules.
    """
    if seller_id not in ledger['party']:
        raise ValueError(f'{seller_id} is not in the party')
    updated = deepcopy(ledger)
    updated['inventory'], receipt = sell_items(
        core, updated['inventory'], seller_id, merchant_id, tuple(instance_ids),
        sale_confirmed=True)
    updated['sales'].append(_entry(updated, dict(
        sellerId=seller_id, merchantId=merchant_id, lines=receipt['lines'],
        totalCp=receipt['totalCp'], resultingBalanceCp=receipt['resultingBalanceCp'])))
    return updated


def adjust_purses(core, ledger, adjustments_cp, *, reason):
    """Confirmed treasure awards or expenses outside a purchase or sale.

    The split is the DM's decision and is recorded as made: a mapping of
    party member to a nonzero whole-copper delta, with the reason. Negative
    deltas refuse when the purse cannot cover them, per adjust_purse.
    """
    if not isinstance(adjustments_cp, dict) or not adjustments_cp:
        raise ValueError('Adjust purses as a mapping of actor ID to copper delta')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the purses change')
    for actor_id, delta in adjustments_cp.items():
        if actor_id not in ledger['party']:
            raise ValueError(f'{actor_id} is not in the party')
        if type(delta) is not int or delta == 0:
            raise ValueError('Purse adjustments are nonzero whole copper')
    updated = deepcopy(ledger)
    state = updated['inventory']
    for actor_id, delta in adjustments_cp.items():
        state = adjust_purse(core, state, actor_id, delta)
    updated['inventory'] = state
    updated['treasure'].append(_entry(updated, dict(
        adjustments=dict(adjustments_cp), reason=reason.strip())))
    return updated


def campaign_xp_totals(ledger):
    """Awarded XP per actor across the whole campaign so far."""
    totals = {}
    for entry in ledger['xpLedger']:
        for actor_id, amount in entry['awards'].items():
            totals[actor_id] = totals.get(actor_id, 0) + amount
    return totals


def record_ruling(ledger, text, *, context=None):
    """Append to the adjudication log: the campaign's memory of DM rulings."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Record what the ruling decided')
    updated = deepcopy(ledger)
    updated['rulings'].append(_entry(updated, dict(text=text.strip(), context=context)))
    return updated


def player_campaign_view(core, ledger, actor_id):
    """The player layer's whole view of the campaign — nothing DM-private.

    Roster, campaign day, the actor's own allowlisted inventory rows, and the
    actor's own XP total. Rulings, identification attempts, other members'
    awards, and concealed true identities never leave this function's caller.
    """
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    totals = campaign_xp_totals(ledger)
    return dict(dayId=ledger['dayId'], party=list(ledger['party']),
                inventory=player_inventory(core, ledger['inventory'], actor_id),
                xp=totals.get(actor_id, 0))
