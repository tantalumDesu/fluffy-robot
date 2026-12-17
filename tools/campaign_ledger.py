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
from fractions import Fraction

from .item_custody import (add_item, adjust_purse, equipment_for, inventory_for, leave_behind,
                           move_item, new_inventory, preview_leave_behind, purchase_location_for,
                           purse_for, sell_items)
from .game_time import (advance_time, campaign_clock_view, close_campaign_encounter,
                        new_campaign_clock, open_campaign_encounter, campaign_next_turn)
from .item_delayed import begin_delayed_use, complete_delayed_use, interrupt_delayed_use
from .item_purchase import purchase_items
from . import intelligent_items
from .loot_visibility import player_inventory, reveal_loot, set_loot_appearance

IDENTIFY_SPELLS = ('identify', 'analyze-dweomer')


def new_campaign_ledger(*, day_id=0, clock=None):
    """A fresh campaign: roster, custody ledger, campaign clock, and records.

    The campaign clock (game_time's elapsed-seconds state) is the single time
    authority: the campaign day is the clock's day count, and long item
    activations queue their deadlines on it. `day_id` seeds the clock at the
    start of that day.
    """
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    if clock is None:
        clock = new_campaign_clock(game_seconds=day_id * 86400)
    return dict(clock=clock, party=[], inventory=new_inventory(), identifications=[],
                reveals=[], xpLedger=[], purchases=[], sales=[], treasure=[],
                activations=[], timePassage=[], encounters=[], rulings=[], leftBehind=[],
                npcsById={}, encounterPreps=[], customSpellsById={}, customEffects=[],
                setup=None, contentLog=[], nextEntryId=1)


def campaign_day(ledger):
    """The campaign day, derived from the clock's elapsed seconds."""
    return campaign_clock_view(ledger['clock'])['dayId']


def _require_ledger(ledger):
    """DM-side operations run on the ledger, never on a player view.

    For a future multi-user deployment: the campaign clock and the DM-private
    records live outside any player. A player-shaped object (the allowlisted
    view) passed where the ledger belongs fails closed here instead of leaking
    or moving the clock.
    """
    if not isinstance(ledger, dict) or 'clock' not in ledger or 'party' not in ledger:
        raise ValueError('The campaign clock is DM-side: these operations run on the '
                         'ledger, which a player never holds')


def _entry(updated, payload):
    """Consume the next record ID from the updated copy, never the caller's ledger."""
    entry = dict(entryId=updated['nextEntryId'], dayId=campaign_day(updated), **payload)
    updated['nextEntryId'] += 1
    return entry


def add_party_member(ledger, actor_id, *, record=None):
    """Join the party; `record` carries whatever campaign facts the DM tracks."""
    _require_ledger(ledger)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError('Supply the joining actor ID')
    if actor_id in ledger['party']:
        raise ValueError(f'{actor_id} is already in the party')
    updated = deepcopy(ledger)
    updated['party'] = sorted(updated['party'] + [actor_id])
    return updated


def remove_party_member(core, ledger, actor_id, *, drop_location=None):
    """Remove a party member, dropping their carried and worn gear into tracked world
    custody (a moved container keeps its nested contents).

    A caller may include an optional descriptive world location, but the ledger
    does not require campaign geography. Owned items in tracked storage stay
    owned and must be transferred or taken by the leaving actor's own choice.
    """
    _require_ledger(ledger)
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    updated = deepcopy(ledger)
    state = updated['inventory']
    # Only directly carried gear moves: a relocated container keeps its nested
    # contents (the mount-death precedent), so no descendant record rewrites.
    held = {key for key in inventory_for(core, state, actor_id)['carriedInstanceIds']
            if state['itemsByInstanceId'][key]['location'] == dict(kind='carrier', actorId=actor_id)}
    worn = {entry['instanceId'] for entry in equipment_for(state, actor_id)}
    if held or worn:
        for key in sorted(worn):
            from .item_custody import unequip_item
            state = unequip_item(state, actor_id, key)
        destination = drop_location or dict(kind='world', dropped=True,
                                            droppedByActorId=actor_id)
        for key in sorted(held | worn):
            state = move_item(core, state, key, destination, access_confirmed=True)
    updated['inventory'] = state
    updated['party'] = [member for member in updated['party'] if member != actor_id]
    return updated


def set_campaign_day(ledger, day_id, *, reason):
    """Move the campaign to a given day by DM fiat; the day never moves backwards.

    The time of day is kept. Every passage of time is a DM decision, so the
    move carries a reason and is recorded like any other grant. Refuses while
    item-activation deadlines are queued (resolve them so nothing silently
    lapses) and while an encounter is active on the clock — combat is
    resolved, not skipped.
    """
    _require_ledger(ledger)
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why time passes')
    if ledger['clock']['deadlinesById']:
        raise ValueError('Resolve the queued activations before moving the campaign day')
    if ledger['clock'].get('activeEncounterId') is not None:
        raise ValueError('An active encounter owns the clock; resolve it before moving the day')
    view = campaign_clock_view(ledger['clock'])
    target = day_id * 86400 + view['secondsIntoDay']
    if target < view['gameSeconds']:
        raise ValueError('The campaign day cannot move backwards')
    updated = deepcopy(ledger)
    updated['clock']['gameSeconds'] = target
    updated['timePassage'].append(_entry(updated, dict(
        kind='set-day', toDayId=day_id, reason=reason.strip(),
        elapsedSeconds=target - view['gameSeconds'])))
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
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    state, key = add_item(core, updated['inventory'], item_id, location, owner_id=owner_id)
    updated['inventory'] = state
    if item_id in _cursed_item_ids(core) or apparent_name is not None:
        masquerade = (core['inventory']['itemsById'].get(item_id, {})
                      .get('curseProfile', {}).get('masqueradeAs'))
        if apparent_name is not None:
            presented = apparent_name
        elif isinstance(masquerade, str) and masquerade.strip():
            presented = masquerade.strip()
        else:
            presented = 'Unidentified item'
        updated['inventory'] = set_loot_appearance(updated['inventory'], key, presented)
    from .content_provenance import record_content
    updated = record_content(updated, core, subjects=[('item', item_id)], how='grant',
                             inventory=updated['inventory'])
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
    _require_ledger(ledger)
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
        raise ValueError('The item\'s identity is not concealed')
    revealed = False
    if spell_id == 'identify':
        if cursed:
            if type(caster_level) is not int or caster_level < 1:
                raise ValueError('Identify needs the caster level for the 1%-per-level chance')
            if type(roll_percent) is not int or not 1 <= roll_percent <= 100:
                raise ValueError('Roll the d% for the cursed item\'s 1%-per-caster-level chance')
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
    _require_ledger(ledger)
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
    _require_ledger(ledger)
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
    _require_ledger(ledger)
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
                                  purchase_location_for(core, line['itemId'], actor_id),
                                  owner_id=actor_id)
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
    _require_ledger(ledger)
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
    _require_ledger(ledger)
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


def begin_delayed_activation(core, ledger, actor_id, instance_id, *, attempt_id, target_id,
                             target_confirmed=False, can_use_dose=False,
                             unconscious_recipient=False, scroll_access=None, entry_index=None,
                             caller_provokes=None):
    """Reserve a long scroll/oil/wand/staff activation on the campaign clock.

    Composes item_delayed's reserve with the ledger's clock and custody; the
    deadline is queued and the reservation recorded. The party member must
    hold the item, per the ordinary plan checks. `caller_provokes` is the
    DM's confirmed provocation ruling for spell-completion items whose prose
    never states one (passed to the ordinary plan).
    """
    _require_ledger(ledger)
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    updated = deepcopy(ledger)
    updated['inventory'], updated['clock'], receipt = begin_delayed_use(
        core, updated['inventory'], updated['clock'], actor_id, instance_id,
        attempt_id=attempt_id, target_id=target_id, target_confirmed=target_confirmed,
        can_use_dose=can_use_dose, unconscious_recipient=unconscious_recipient,
        scroll_access=scroll_access, entry_index=entry_index,
        caller_provokes=caller_provokes)
    updated['activations'].append(_entry(updated, dict(
        attemptId=attempt_id, actorId=actor_id, instanceId=instance_id,
        spellId=receipt['spellId'], completesAtGameSeconds=receipt['completesAtGameSeconds'],
        status='reserved')))
    return updated


TIME_UNITS = ('round', 'minute', 'hour', 'day', 'week')


def grant_time(ledger, unit, amount, *, reason):
    """Grant a window of downtime; the DM decides how much time has passed.

    DM fiat never changes how long anything takes. A rule-owned duration — a
    crafting job's quoted work days, a scroll activation's completion time —
    is inviolable: granted time lets those engines accrue or fall due, and a
    grant that covers less than an activity needs leaves it unfinished, not
    accelerated. An activity interrupted by events resolves through its own
    rules (the crafting engine's abandonment, the activation engine's
    interrupt), never through a shorter grant. A queued item activation
    stops the grant where the clock reaches it: resolve the due activation
    (complete or interrupt), then grant the remainder. Refuses while an
    encounter is active on the clock — combat is resolved, not skipped. Every
    grant is recorded with its reason, how much was granted versus how far
    the clock actually moved, and which deadlines stopped it. Day boundaries
    are not rests or recoveries (game_time's contract).
    """
    _require_ledger(ledger)
    if unit not in TIME_UNITS:
        raise ValueError('Grant time in rounds, minutes, hours, days, or weeks')
    if type(amount) is not int or amount < 1:
        raise ValueError('Grant a positive whole amount')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why time passes')
    if ledger['clock'].get('activeEncounterId') is not None:
        raise ValueError('An active encounter owns the clock; resolve it before granting time')
    updated = deepcopy(ledger)
    updated['clock'], view = advance_time(updated['clock'], unit, amount)
    updated['timePassage'].append(_entry(updated, dict(
        kind='window', unit=unit, amount=amount, reason=reason.strip(),
        elapsedSeconds=view['elapsedSeconds'],
        remainingSeconds=view['remainingSeconds'],
        stoppedAtDeadlineIds=[entry['deadlineId'] for entry in view['dueDeadlines']])))
    return updated, view


def complete_delayed_activation(core, ledger, attempt_id, *, roll_die, outcome='applied',
                                target_effects=()):
    """Resolve a due activation: debit the resource, apply the effect, record it.

    `outcome` follows item_delayed's contract ('applied' applies the typed
    spell effects; 'resolved-by-table' or 'negated-by-table' records the
    caller's confirmed table outcome). The clock must already sit at or past
    the deadline.
    """
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    updated['inventory'], updated['clock'], effects, receipt = complete_delayed_use(
        core, updated['inventory'], updated['clock'], attempt_id=attempt_id,
        roll_die=roll_die, outcome=outcome, target_effects=target_effects)
    updated['activations'].append(_entry(updated, dict(
        attemptId=attempt_id, actorId=receipt['actorId'], instanceId=receipt['itemInstanceId'],
        spellId=receipt['spellId'], status=outcome)))
    return updated, effects, receipt


def interrupt_delayed_activation(core, ledger, attempt_id, *, consume_on_failure):
    """Break a reserved activation; failure consumption is a confirmed ruling."""
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    updated['inventory'], updated['clock'], receipt = interrupt_delayed_use(
        core, updated['inventory'], updated['clock'], attempt_id=attempt_id,
        consume_on_failure=consume_on_failure)
    updated['activations'].append(_entry(updated, dict(
        attemptId=attempt_id, actorId=receipt['actorId'], instanceId=receipt['itemInstanceId'],
        spellId=receipt['spellId'], status='interrupted', consumed=consume_on_failure)))
    return updated


def open_encounter(ledger, actor_order, **options):
    """Open initiative on the campaign clock: combat runs on the same time.

    The encounter's rounds are the players' experience of time — each turn
    advances the same clock the campaign grants move, so combat can never be
    skipped, fast-forwarded, or taken out of sync. Time-granting wrappers
    refuse while the encounter is open. Settles due events first (the engine
    refuses to open initiative over unresolved deadlines).
    """
    _require_ledger(ledger)
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    updated['clock'], encounter = open_campaign_encounter(updated['clock'], actor_order, **options)
    updated['encounters'].append(_entry(updated, dict(
        kind='opened', encounterId=encounter['encounterId'], roster=list(actor_order))))
    return updated, encounter


def advance_encounter_turn(ledger, encounter, **turn_context):
    """Take the next initiative turn; the clock moves with the combat rounds.

    Returns the updated ledger, the updated encounter (caller-held between
    turns, like the engine's own flows), the actors whose turns completed,
    and the engine's report. The turn only starts after any deadline falling
    at or before it resolves.
    """
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    updated['clock'], encounter, completed, report = campaign_next_turn(
        updated['clock'], encounter, **turn_context)
    return updated, encounter, completed, report


def close_encounter(ledger, encounter, *, end_seconds):
    """Close a resolved encounter and return to downtime at a confirmed time.

    The end time is the DM's confirmation of when the fight actually ended —
    the seconds the encounter consumed are already on the clock, round by
    round; nothing is skipped. Refuses while pending casts remain or a
    deadline falls before the end time.
    """
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    updated['clock'], report = close_campaign_encounter(updated['clock'], encounter,
                                                        end_seconds=end_seconds)
    if report.get('encounterClosed'):
        updated['encounters'].append(_entry(updated, dict(
            kind='closed', encounterId=encounter['encounterId'], endSeconds=end_seconds,
            elapsedSeconds=report['elapsedSeconds'])))
    return updated, report


def campaign_xp_totals(ledger):
    """Awarded XP per actor across the whole campaign so far."""
    totals = {}
    for entry in ledger['xpLedger']:
        for actor_id, amount in entry['awards'].items():
            totals[actor_id] = totals.get(actor_id, 0) + amount
    return totals


def bind_intelligence(core, ledger, instance_id, *, receipt, scores_by_ability,
                      enhancement_bonus=0, special_ability_bonus=0, note=None):
    """Bind a resolved intelligent-item generation to an instance, DM-side.

    Wraps the inventory-level `intelligent_items.bind_intelligence` in a
    deepcopy, stamps the campaign day on the ruling log, and returns the
    bound profile receipt. The generation rolls stay DM-side; this records
    that the DM decided this item is intelligent and carries its ego.
    """
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    profile = intelligent_items.bind_intelligence(core, updated['inventory'], instance_id,
                                                  receipt=receipt,
                                                  scores_by_ability=scores_by_ability,
                                                  enhancement_bonus=enhancement_bonus,
                                                  special_ability_bonus=special_ability_bonus)
    text = note or f'Bound intelligence (ego {profile["ego"]["total"]}) to {instance_id}'
    updated['rulings'].append(_entry(updated, dict(
        kind='bind-intelligence', instanceId=instance_id, egoTotal=profile['ego']['total'],
        text=text)))
    return updated, dict(instanceId=instance_id, egoTotal=profile['ego']['total'],
                         profile=profile)


def confirm_leave_behind(core, ledger, instance_id):
    """DM layer: confirm a pending leave-behind request (owner ruling 2026-12-14:
    the player proposes leaving an item behind, the DM confirms it here).

    The confirmation takes effect immediately: the confirmed instance set
    leaves tracked play and the confirmation is recorded in `leftBehind`.
    Contents that changed since the proposal refuse the confirmation; the
    player re-proposes over the new contents.
    """
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    location = updated['inventory']['itemsByInstanceId'].get(instance_id, {}).get('location', {})
    if not location.get('leaveBehindRequested'):
        raise ValueError('No pending leave-behind request for this item')
    preview = preview_leave_behind(core, updated['inventory'], instance_id)
    removed = [row['instanceId'] for row in preview['items']]
    updated['inventory'] = leave_behind(
        updated['inventory'], instance_id,
        confirm_contents=location.get('leaveBehindContentsConfirmed') is True)
    updated['leftBehind'].append(_entry(updated, dict(
        instanceId=instance_id, removedInstanceIds=removed)))
    return updated


def set_campaign_setup(core, ledger, setup):
    """Attach the session-zero campaign setup to the ledger (DM-side).

    The setup names allowed content, rules variants, races and classes, the
    pantheon, and the starting location; it validates fail-closed against
    the core's real IDs before it is stored.
    """
    from .campaign_setup import validate_campaign_setup

    _require_ledger(ledger)
    validate_campaign_setup(core, setup)
    updated = deepcopy(ledger)
    updated['setup'] = deepcopy(setup)
    return updated


def add_named_npc(core, ledger, npc_id, *, name, raceId=None, classLevels=(),
                  cr=None, alignment=None, role=None, attitude=None,
                  location=None, status='active', notes=None):
    """Record one named NPC in the DM's roster of campaign characters.

    Named NPCs live DM-side like every ledger record: they never cross into a
    player view. ``classLevels`` entries are ``{classId, levels}``; ``cr`` is
    kept as the DM states it (a number or a printed label such as ``'1/2'``).
    """
    _require_ledger(ledger)
    if not isinstance(npc_id, str) or not npc_id.strip():
        raise ValueError('An NPC needs a stable id')
    npc_id = npc_id.strip()
    updated = deepcopy(ledger)
    if npc_id in updated['npcsById']:
        raise ValueError(f'NPC already recorded: {npc_id!r}')
    record = _npc_record(core, npcId=npc_id, name=name, raceId=raceId,
                         classLevels=classLevels, cr=cr, alignment=alignment,
                         role=role, attitude=attitude, location=location,
                         status=status, notes=notes)
    record['recordedDayId'] = campaign_day(updated)
    updated['npcsById'][npc_id] = record
    return updated


def update_named_npc(core, ledger, npc_id, **fields):
    """Update one recorded NPC's editable fields; returns the next ledger."""
    _require_ledger(ledger)
    updated = deepcopy(ledger)
    record = updated['npcsById'].get(npc_id)
    if record is None:
        raise ValueError(f'No recorded NPC: {npc_id!r}')
    editable = {'name', 'raceId', 'classLevels', 'cr', 'alignment', 'role',
                'attitude', 'location', 'status', 'notes'}
    unknown = set(fields) - editable
    if unknown:
        raise ValueError(f'Not editable NPC fields: {sorted(unknown)}')
    merged = dict(record, **fields)
    updated['npcsById'][npc_id] = _npc_record(
        core, npcId=npc_id, **{key: merged.get(key) for key in editable},
        recordedDayId=record['recordedDayId'])
    return updated


def _npc_record(core, *, npcId, name, raceId=None, classLevels=(), cr=None,
                alignment=None, role=None, attitude=None, location=None,
                status='active', notes=None, recordedDayId=None):
    def text(value, label, *, required=False):
        if value is None:
            if required:
                raise ValueError(f'{label} is required')
            return None
        if not isinstance(value, str) or (required and not value.strip()):
            raise ValueError(f'{label} must be text')
        value = value.strip()
        return value or None

    if not isinstance(name, str) or not name.strip():
        raise ValueError('An NPC needs a name')
    if core is not None and raceId is not None:
        races = core['progression']['races']
        known = set(races) if isinstance(races, dict) else {r['id'] for r in races}
        if raceId not in known:
            raise ValueError(f'Unknown race id: {raceId!r}')
    levels = []
    for entry in classLevels or ():
        if not isinstance(entry, dict) or not isinstance(entry.get('classId'), str) \
                or type(entry.get('levels')) is not int or entry['levels'] < 1:
            raise ValueError('classLevels entries need classId and positive levels')
        if core is not None:
            classes = core['progression']['classes']
            known = set(classes) if isinstance(classes, dict) else {c['id'] for c in classes}
            if entry['classId'] not in known:
                raise ValueError(f"Unknown class id: {entry['classId']!r}")
        levels.append(dict(classId=entry['classId'], levels=entry['levels']))
    if cr is not None:
        if isinstance(cr, bool) or not isinstance(cr, (int, float, str, Fraction)):
            raise ValueError('cr must be a number or a printed label')
        if isinstance(cr, str) and not cr.strip():
            raise ValueError('cr must be a number or a printed label')
    if alignment is not None:
        if core is not None and alignment not in core['mechanics']['alignmentsById']:
            raise ValueError(f'Unknown alignment: {alignment!r}')
        alignment = text(alignment, 'alignment')
    record = dict(npcId=npcId, name=name.strip(), raceId=raceId, classLevels=levels,
                  cr=cr, alignment=alignment, role=text(role, 'role'),
                  attitude=text(attitude, 'attitude'),
                  location=text(location, 'location'),
                  status=text(status, 'status') or 'active',
                  notes=text(notes, 'notes'))
    if recordedDayId is not None:
        record['recordedDayId'] = recordedDayId
    return record


def record_ruling(ledger, text, *, context=None):
    """Append to the adjudication log: the campaign's memory of DM rulings.

    The rulings log lives DM-side with the clock: it refuses a player view
    fail-closed like every other operation that runs on the ledger.
    """
    _require_ledger(ledger)
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Record what the ruling decided')
    updated = deepcopy(ledger)
    updated['rulings'].append(_entry(updated, dict(text=text.strip(), context=context)))
    return updated


def player_campaign_view(core, ledger, actor_id):
    """The player layer's whole view of the campaign — nothing DM-private.

    Roster, the derived campaign day, the actor's own allowlisted inventory
    rows, and the actor's own XP total. The clock itself is outside any
    player: its state (elapsed seconds, queued deadlines), the time-passage
    and encounter and activation logs, rulings, identification attempts,
    other members' awards, and concealed true identities never cross. The
    only time fact a player sees is the derived day — fictional calendar
    knowledge, not the mechanism.
    """
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    totals = campaign_xp_totals(ledger)
    return dict(dayId=campaign_day(ledger), party=list(ledger['party']),
                inventory=player_inventory(core, ledger['inventory'], actor_id),
                xp=totals.get(actor_id, 0))
