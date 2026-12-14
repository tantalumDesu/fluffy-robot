"""Spell-trigger item use: shared inventory, action budget, and spell effects."""
from copy import deepcopy

from .effect_state import apply_spell
from .ability_scores import ability_modifier
from .encounter_membership import custody_blockers
from .game_time import encounter_clock, seconds, spend_action
from .item_custody import add_item, equipment_for
from .spell_focus import focus_bonus


def _in_hand(inventory, actor_id, instance_id):
    return any(e['instanceId'] == instance_id and e.get('hand') and e.get('held', True)
               for e in equipment_for(inventory, actor_id))


def register_trigger_loot(core, inventory, actor_id, item_id, *, remaining_charges, spell_level=None,
                          caster_level=None, location=None):
    """Found charge counts are explicit; registering loot never debits funds."""
    item = core['inventory']['itemsById'][item_id]
    power = item.get('itemUse', {})
    if power.get('method') != 'spell-trigger':
        raise ValueError('Expected a supported spell-trigger item')
    if type(remaining_charges) is not int or not 0 <= remaining_charges <= power['initialCharges']:
        raise ValueError('Invalid remaining charge count')
    state = {'remainingCharges': remaining_charges}
    if 'powersById' not in power:
        state.update(_spell_profile(power, spell_level, caster_level, maximum_level=4))
    elif spell_level is not None or caster_level is not None:
        raise ValueError('Staff spell parameters are defined per power or by the wielder')
    return add_item(core, inventory, item_id, location or dict(kind='carrier', actorId=actor_id),
                    owner_id=actor_id, item_state=state)


def _spell_profile(power, spell_level, caster_level, *, maximum_level):
    """Require explicit item values where canon gives no row-specific value."""
    fixed_level = power.get('spellLevelOverride', power.get('spellLevel'))
    fixed_caster = power.get('casterLevel')
    if (fixed_level is not None and spell_level not in (None, fixed_level) or
            fixed_caster is not None and caster_level not in (None, fixed_caster)):
        raise ValueError('Instance spell values contradict the definition')
    level = fixed_level if fixed_level is not None else spell_level
    caster = fixed_caster if fixed_caster is not None else caster_level
    if type(level) is not int or not 0 <= level <= maximum_level or type(caster) is not int or caster < 1:
        raise ValueError('Confirm valid item spell level and caster level')
    return dict(spellLevel=level, casterLevel=caster)


def preview_trigger(core, inventory, actor_id, instance_id, *, spell_list_ids=(),
                    game_seconds, target_confirmed=False, power_id=None,
                    staff_track=None, feat_choices=(), manual_outcome=None,
                    encounter=None, remote_custody_confirmed=False):
    item = inventory['itemsByInstanceId'][instance_id]
    power = core['inventory']['itemsById'][item['itemId']].get('itemUse', {})
    if power.get('method') != 'spell-trigger':
        raise ValueError('Expected a supported spell-trigger item')
    policy = core['inventory']['magicAccessoryTables']['activationTimingByMethodId'][power['method']]
    device = power
    is_staff = 'powersById' in device
    if is_staff:
        power = device['powersById'].get(power_id, {})
        if 'spellId' not in power:
            raise ValueError('Choose a linked staff power')
    elif power_id is not None:
        raise ValueError('This device has no selectable powers')
    spell = next(s for s in core['magic']['spells'] if s['id'] == power['spellId'])
    timing = spell['timing']['casting']
    blockers = []
    if not _in_hand(inventory, actor_id, instance_id):
        blockers.append('item-not-in-hand')
    charges = item['state'].get('remainingCharges')
    if type(charges) is not int or not 0 <= charges <= device['initialCharges']:
        blockers.append('charges-unknown-or-invalid')
    elif charges < power['chargeCost']:
        blockers.append('insufficient-charges')
    if timing['completion'] != 'current-turn':
        blockers.append('long-or-manual-activation-not-implemented')
    if not target_confirmed:
        blockers.append('target-confirmation-required')
    if encounter is not None:
        # Encounter membership (2026-12-07 ruling): the roster gates custody.
        for blocker in custody_blockers(inventory, encounter, actor_id, instance_id):
            if blocker == 'carrier-not-in-the-encounter' and remote_custody_confirmed:
                continue
            blockers.append(blocker)
    shared_effect = (power['spellId'] in core['effects']['spellEffectsBySpellId']
                     and power.get('resolution') != 'confirmed-only')
    if not shared_effect and manual_outcome not in ('resolved-by-table', 'negated-by-table'):
        blockers.append('table-outcome-required')
    if manual_outcome not in (None, 'resolved-by-table', 'negated-by-table'):
        raise ValueError('Unknown table outcome')
    levels = {row['listId']: row['level'] for row in spell['lists']}
    class_access = bool(set(spell_list_ids).intersection(levels))
    if is_staff:
        caster_level, save_dc = device['casterLevel'], None
    else:
        profile = _spell_profile(power, item['state'].get('spellLevel'), item['state'].get('casterLevel'), maximum_level=4)
        caster_level, level = profile['casterLevel'], profile['spellLevel']
        save_dc = 10 + level + level // 2
    if is_staff:
        track = staff_track or {}
        track_list = track.get('spellListId')
        ability = track.get('abilityScore')
        actor_level = track.get('casterLevel')
        level = levels.get(track_list)
        track_ok = track_list in spell_list_ids and level is not None and type(ability) is int and ability >= 1 \
            and type(actor_level) is int and actor_level >= 0
        if track_ok:
            caster_level = max(caster_level, actor_level)
            save_dc = 10 + power.get('spellLevelOverride', level) + ability_modifier(ability) \
                + focus_bonus(core, spell, feat_choices)
        else:
            # UMD path: a confirmed casting track is no longer demanded; the
            # wielder's own caster level and ability are welcome facts but the
            # engine never conjures the save DC inputs it was not given (the
            # spell level on the wielder's list is unknown under emulation).
            if track_list is not None and level is None:
                blockers.append('confirmed-staff-casting-track-required')
            elif type(actor_level) is int and actor_level >= 0:
                caster_level = max(caster_level, actor_level)
            save_dc = None
    skill = core['inventory']['magicAccessoryTables']['spellTriggerSkillRule']
    lock = item['state'].get('triggerLockUntilByActorId', {}).get(actor_id, 0)
    if not class_access and game_seconds < lock:
        blockers.append('umd-lockout')
    return dict(itemInstanceId=instance_id, spellId=spell['id'], casterLevel=caster_level, saveDc=save_dc, powerId=power_id,
                sharedEffect=shared_effect, qualifierText=power.get('qualifierText'),
                chargeCost=power['chargeCost'], remainingCharges=charges, provokes=policy['provokes'],
                action='full-round' if timing.get('action') == 'full-round' else policy['defaultAction'],
                activationCheck=None if class_access else dict(skillId=skill['skillId'], dc=skill['dc']),
                blockerIds=blockers, source=power['source'])


def use_trigger(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                target_id, target_effects=(), roll_die, spell_list_ids=(),
                target_confirmed=False, umd_roll=None, power_id=None, staff_track=None, feat_choices=(),
                manual_outcome=None, remote_custody_confirmed=False):
    """Return replacement states and a receipt. Persist all together on commit."""
    if not isinstance(attempt_id, str) or not attempt_id or not target_id:
        raise ValueError('Attempt and target IDs are required')
    if attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('Item use already resolved')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    now = encounter_clock(encounter)
    plan = preview_trigger(core, inventory, actor_id, instance_id, spell_list_ids=spell_list_ids,
                           game_seconds=now['gameSeconds'], target_confirmed=target_confirmed, power_id=power_id,
                           staff_track=staff_track, feat_choices=feat_choices, manual_outcome=manual_outcome,
                           encounter=encounter, remote_custody_confirmed=remote_custody_confirmed)
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    check = plan['activationCheck']
    if check:
        die, total = umd_roll if umd_roll is not None else (None, None)
        if type(die) is not int or not 1 <= die <= 20 or type(total) is not int:
            raise ValueError('Supply a rolled Use Magic Device result')
    spent = spend_action(encounter, plan['action'])
    updated = deepcopy(inventory)
    item_state = updated['itemsByInstanceId'][instance_id]['state']
    receipt = dict(attemptId=attempt_id, itemInstanceId=instance_id, actorId=actor_id,
                   targetId=target_id, spellId=plan['spellId'], powerId=power_id,
                   casterLevel=plan['casterLevel'], saveDc=plan['saveDc'], chargeSpent=0)
    if check and total < check['dc']:
        receipt['status'] = 'activation-check-failed'
        if die == 1:
            duration = core['inventory']['magicAccessoryTables']['spellTriggerSkillRule']['failedNaturalOneLock']
            item_state.setdefault('triggerLockUntilByActorId', {})[actor_id] = now['gameSeconds'] + seconds(duration['unit'], duration['amount'])
        effects = deepcopy(list(target_effects))
    else:
        effects = deepcopy(list(target_effects))
        if manual_outcome is None:
            effects = apply_spell(target_effects, core['effects']['spellEffectsBySpellId'], plan['spellId'],
                                  plan['casterLevel'], now, roll_die)
            effects[-1].update(itemInstanceId=instance_id, activationId=attempt_id)
        item_state['remainingCharges'] -= plan['chargeCost']
        receipt.update(status=manual_outcome or 'applied', chargeSpent=plan['chargeCost'])
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt


def register_single_use_loot(core, inventory, actor_id, item_id, *, caster_level, spell_level=None,
                             location=None):
    """Register one inscription or dose; no market or crafting assumptions."""
    item = core['inventory']['itemsById'][item_id]
    power = item.get('itemUse', {})
    method = power.get('method')
    if method not in ('spell-completion', 'consumable'):
        raise ValueError('Expected a scroll, potion or oil')
    profile = _spell_profile(power, spell_level, caster_level, maximum_level=9 if method == 'spell-completion' else 3)
    spell = next(s for s in core['magic']['spells'] if s['id'] == power['spellId'])
    timing = spell['timing']['casting']
    if method == 'consumable' and (timing['completion'] == 'manual' or
            timing['completion'] == 'elapsed' and seconds(**timing['elapsed']) >= 60 or
            timing['completion'] == 'initiative' and seconds(**timing['elapsed']) >= 60):
        raise ValueError('Spell is not confirmed eligible for a consumable')
    return add_item(core, inventory, item_id, location or dict(kind='carrier', actorId=actor_id),
                    owner_id=actor_id, item_state=profile)


def single_use_plan(core, inventory, actor_id, instance_id, *, target_id, target_confirmed=False,
                    can_use_dose=False, unconscious_recipient=False, scroll_access=None,
                    caller_provokes=None, encounter=None, remote_custody_confirmed=False):
    """Describe an immediate use; explicit table facts do not waive inventory rules.

    `caller_provokes` is the prose-confirmed provocation for a scroll activation
    (the corpus never states it); potions need no confirmation, their prose
    states provocation.
    """
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    power = definition.get('itemUse', {})
    method = power.get('method')
    if method not in ('spell-completion', 'consumable'):
        raise ValueError('Expected a scroll, potion or oil')
    policy = core['inventory']['magicAccessoryTables']['activationTimingByMethodId'][method]
    spell = next(s for s in core['magic']['spells'] if s['id'] == power['spellId'])
    profile = _spell_profile(power, item['state'].get('spellLevel'), item['state'].get('casterLevel'),
                             maximum_level=9 if method == 'spell-completion' else 3)
    blockers = []
    if item['state'].get('consumed'):
        blockers.append('already-consumed')
    if not _in_hand(inventory, actor_id, instance_id):
        blockers.append('item-not-in-hand')
    if not target_id or not target_confirmed:
        blockers.append('target-confirmation-required')
    caster = actor_id
    cl_check = None
    provokes = policy['provokes']
    if method == 'consumable':
        if not can_use_dose:
            blockers.append('confirm-swallowing-or-application')
        if definition['family'] == 'potion':
            caster = target_id
        action = policy['unconsciousRecipientAction'] if unconscious_recipient else policy['defaultAction']
    else:
        facts = scroll_access or {}
        if not facts.get('deciphered') or not facts.get('canRead'):
            blockers.append('deciphered-readable-scroll-required')
        if (facts.get('tradition') != power['tradition'] or
                facts.get('spellListId') not in {r['listId'] for r in spell['lists']}):
            blockers.append('compatible-scroll-casting-track-required')
        if type(facts.get('abilityScore')) is not int or facts['abilityScore'] < 10 + profile['spellLevel']:
            blockers.append('requisite-scroll-ability-score-required')
        if type(facts.get('casterLevel')) is not int or facts['casterLevel'] < 0:
            blockers.append('scroll-user-caster-level-required')
        elif facts['casterLevel'] < profile['casterLevel']:
            cl_check = profile['casterLevel'] + 1
        timing = spell['timing']['casting']
        if timing['completion'] != 'current-turn':
            blockers.append('long-or-manual-activation-not-implemented')
        # The activated spell works exactly like a normally cast spell, so the
        # spell's own typed casting time governs the action. Provocation is
        # the transcribed table's ruling (2026-12-07: reading a scroll
        # provokes, ACTIONS IN COMBAT.txt's "Read a scroll" row and Spell
        # Completion Items prose); the caller's prose confirmation still
        # overrides for a scroll whose own text states an exception.
        action = timing.get('action') or policy.get('defaultAction')
        if isinstance(caller_provokes, bool):
            provokes = caller_provokes
        if action is None:
            blockers.append('activation-action-unknown-confirm-from-the-item-prose')
    if encounter is not None:
        # Encounter membership (2026-12-07 ruling): the roster gates custody.
        for blocker in custody_blockers(inventory, encounter, actor_id, instance_id):
            if blocker == 'carrier-not-in-the-encounter' and remote_custody_confirmed:
                continue
            blockers.append(blocker)
    plan = dict(**profile, spellId=spell['id'], method=method, itemInstanceId=instance_id,
                effectiveCasterId=caster, targetId=target_id, action=action, provokes=provokes,
                arcaneSpellFailureApplies=power.get('tradition') in policy.get('arcaneSpellFailureTraditionIds', ()), casterLevelCheckDc=cl_check,
                qualifierText=power.get('qualifierText'),
                sharedEffect=(spell['id'] in core['effects']['spellEffectsBySpellId']
                              and power.get('resolution') != 'confirmed-only'),
                blockerIds=blockers, source=power['source'])
    if method == 'spell-completion':
        # The corpus's defensive-activation option: "you can attempt to
        # activate the item while on the defensive, as with casting a
        # spell" — Concentration DC 15 + spell level, activation lost on a
        # failure (ACTIONS IN COMBAT.txt, Spell Completion Items).
        plan['defensiveActivationDc'] = 15 + profile['spellLevel']
    return plan


def use_single(core, inventory, encounter, actor_id, instance_id, *, attempt_id, target_id,
               target_effects=(), roll_die, outcome, consume_on_failure=None, **facts):
    """Commit a confirmed dose/inscription outcome without spending a spell slot.

    The caller resolves provocation, disruption, ASF, caster-level checks and
    mishaps. No unstated failure-consumption rule is imposed.
    """
    if outcome not in ('applied', 'resolved-by-table', 'negated-by-table', 'interrupted', 'failed', 'mishap', 'destroyed'):
        raise ValueError('Confirm a supported activation outcome')
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    plan = single_use_plan(core, inventory, actor_id, instance_id, target_id=target_id,
                           encounter=encounter, **facts)
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    consumed = outcome in ('applied', 'resolved-by-table', 'negated-by-table', 'destroyed')
    if not consumed:
        if type(consume_on_failure) is not bool:
            raise ValueError('Confirm whether the interrupted or failed use consumes the item')
        consumed = consume_on_failure
    if outcome == 'applied' and not plan['sharedEffect']:
        raise ValueError('Confirm a table-resolved effect instead')
    spent = spend_action(encounter, plan['action'])
    effects = deepcopy(list(target_effects))
    if outcome == 'applied':
        effects = apply_spell(effects, core['effects']['spellEffectsBySpellId'], plan['spellId'],
                              plan['casterLevel'], encounter_clock(encounter), roll_die)
        effects[-1].update(itemInstanceId=instance_id, activationId=attempt_id)
    updated = deepcopy(inventory)
    if consumed:
        updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(**plan, status=outcome, attemptId=attempt_id, actorId=actor_id, consumed=consumed)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt


def metamagic_rod_for(core, inventory, actor_id, instance_id, *, day_id):
    """Resolve a held rod and today's remaining uses for spell planning."""
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    if not _in_hand(inventory, actor_id, instance_id):
        raise ValueError('Metamagic rod must be held')
    item = inventory['itemsByInstanceId'][instance_id]
    rod = core['inventory']['itemsById'][item['itemId']].get('metamagicRod')
    if not rod:
        raise ValueError('Unknown metamagic rod')
    usage = item['state'].get('metamagicRodUsage', {})
    if usage.get('dayId', day_id) > day_id:
        raise ValueError('Cannot move the daily usage clock backwards')
    used = usage['uses'] if usage.get('dayId') == day_id else 0
    if used >= rod['dailyUses']:
        raise ValueError('Metamagic rod has no daily uses remaining')
    return dict(rod, instanceId=instance_id, dayId=day_id, used=used)


def begin_rod_cast(core, inventory, encounter, actor_id, spell_slots, slot_id, plan, *, day_id, **access):
    """Spend one rod use, the actual caster slot and the encounter action together."""
    from .spellcasting import _commit_encounter_cast

    chosen = plan.get('metamagicRod')
    if not chosen:
        raise ValueError('Plan a metamagic rod cast first')
    current = metamagic_rod_for(core, inventory, actor_id, chosen['instanceId'], day_id=day_id)
    if current != chosen:
        raise ValueError('Rod plan is stale')
    next_encounter, next_slots, completed = _commit_encounter_cast(encounter, actor_id, spell_slots, slot_id, plan, **access)
    out = deepcopy(inventory)
    out['itemsByInstanceId'][chosen['instanceId']]['state']['metamagicRodUsage'] = dict(dayId=day_id, uses=current['used'] + 1)
    return out, next_encounter, next_slots, completed


def use_wondrous_dose(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                      confirmed_action, duration_amount=None):
    """Drink a supported elixir; action timing not specified by its text is confirmed.

    A dose whose duration is rolled (the elixir of love's 1d3 hours) carries
    `dice` instead of `amount`; the caller rolls it and confirms the amount.
    The receipt surfaces the dose's recorded facts (the elixir of fire
    breath's blasts, the love/truth compulsion saves) next to the modifier.
    """
    from .game_time import expiry_at

    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    dose = definition.get('timedDose')
    if not dose or item['state'].get('consumed') or not _in_hand(inventory, actor_id, instance_id):
        raise ValueError('An unconsumed supported elixir must be held')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent drinking the elixir')
    spent = spend_action(encounter, confirmed_action)
    duration = dose['duration']
    if duration.get('dice'):
        if duration_amount is None:
            raise ValueError(f"Roll {duration['dice']} and confirm the duration amount")
        expiry = expiry_at(encounter_clock(encounter), duration['unit'], duration_amount)
    else:
        expiry = expiry_at(encounter_clock(encounter), **duration)
    effect = dict(itemId=item['itemId'], itemInstanceId=instance_id, activationId=attempt_id,
                  recipientId=actor_id, expiry=expiry)
    if dose.get('facts'):
        effect['facts'] = deepcopy(dose['facts'])
    if dose.get('modifier'):
        effect['modifier'] = deepcopy(dose['modifier'])
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    updated.setdefault('resolvedItemUses', {})[attempt_id] = dict(effect, status='applied')
    return updated, spent, effect


def use_salve(core, inventory, encounter, actor_id, instance_id, *, attempt_id, mode_id,
              delivery, confirmed_action):
    """Apply one dose of a multi-application salve; effects resolve caller-side.

    Canon (restorative ointment): a jar contains five applications; placed on
    a poisoned wound or swallowed it detoxifies poison as neutralize poison,
    applied to a diseased area it removes disease, rubbed on a wound it cures
    1d8+5 damage as cure light wounds. The transaction spends one application
    and records the confirmed mode, delivery and the caller-side resolution
    facts (spell equivalent, cure amount) in the receipt. The action timing is
    not specified by the text, so the caller confirms it.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the applying actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('salveProfile')
    if not profile:
        raise ValueError('A supported salve is required')
    applications = item['state'].get('applications', profile['applications'])
    if applications <= 0:
        raise ValueError('The salve has no applications remaining')
    mode = next((m for m in profile['modes'] if m['modeId'] == mode_id), None)
    if not mode:
        raise ValueError('Confirm a mode from the item description')
    if delivery not in profile['delivery']:
        raise ValueError('Confirm a delivery the item description names')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The salve must be carried by the applying actor')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent applying the salve')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['applications'] = applications - 1
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   modeId=mode_id, appliedTo=mode['appliedTo'], delivery=delivery,
                   action=confirmed_action, applicationsRemaining=applications - 1,
                   spellEquivalent=mode['spellEquivalent'], cures=mode.get('cures'),
                   effectResolution=mode['effectResolution'], status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def hurl_bead(core, inventory, encounter, actor_id, instance_id, *, attempt_id, dice,
              confirmed_action):
    """Detach and hurl one fireball bead; damage resolves caller-side.

    Canon (necklace of fireballs): the spheres are detachable by the wearer
    only, can be hurled up to 70 feet, and detonate as a fireball spell with
    Reflex DC 14 for half damage when they arrive. The bead's dice come from
    the traditional-combinations table; the damage roll is caller-side like
    every untyped damage spell. The throwing action is not specified by the
    text, so the caller confirms it.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wearer\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('beadProfile')
    if not profile:
        raise ValueError('A supported bead necklace is required')
    state_beads = item['state'].get('beadsByDice')
    beads = state_beads if state_beads is not None else {b['dice']: b['count'] for b in profile['beads']}
    if beads.get(dice, 0) <= 0:
        raise ValueError('No bead of that strength remains')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('Only the wearer carrying the necklace can detach a bead')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent hurling the bead')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    beads = dict(beads, **{dice: beads[dice] - 1})
    updated['itemsByInstanceId'][instance_id]['state']['beadsByDice'] = beads
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   beadDice=dice, action=confirmed_action, beadsRemaining=sum(beads.values()),
                   fireball=dict(profile['fireball']), status='hurled')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def detonate_remaining_beads(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                             chain_save_failed):
    """Record the failed-save hazard: every remaining sphere detonates at once.

    Canon: if the wearer fails her saving throw against a magical fire attack,
    the necklace saves as an item (+7); if it fails, all its remaining spheres
    detonate simultaneously. The caller rolls both saves and confirms the
    failure; the damage of the combined detonation is caller-side.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wearer\'s turn')
    if not chain_save_failed:
        raise ValueError('Confirm the necklace failed its own saving throw')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('beadProfile')
    if not profile:
        raise ValueError('A supported bead necklace is required')
    state_beads = item['state'].get('beadsByDice')
    beads = state_beads if state_beads is not None else {b['dice']: b['count'] for b in profile['beads']}
    remaining = {dice: count for dice, count in beads.items() if count > 0}
    if not remaining:
        raise ValueError('No beads remain to detonate')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('Only the wearer carrying the necklace can lose its beads')
    spent = spend_action(encounter, 'free')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['beadsByDice'] = {k: 0 for k in beads}
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   detonated=remaining, chainSave=dict(bonus=profile['chainSaveBonus'], failed=True),
                   fireball=dict(profile['fireball']), status='detonated-simultaneously')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def strike_chime(core, inventory, encounter, actor_id, instance_id, *, attempt_id, confirmed_action):
    """Strike a chime of opening; one locking form per sounding, ten per chime.

    Canon: the chime must be pointed at a visible, known target; in 1 round
    the lock is unlocked (one form of locking per sounding), it dispels hold
    portal or arcane lock cast by a wizard below 15th, silence negates it,
    and a brand-new chime works ten times before cracking. The opening itself
    is caller-adjudicated; the transaction spends the use.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the striking actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('chimeProfile')
    if not profile:
        raise ValueError('A supported chime is required')
    uses = item['state'].get('remainingUses', profile['totalUses'])
    if uses <= 0:
        raise ValueError('The chime has cracked: no uses remain')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The chime must be carried by the striking actor')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent striking the chime')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['remainingUses'] = uses - 1
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   usesRemaining=uses - 1, action=confirmed_action,
                   facts=dict(profile['facts']), status='struck')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def detach_patch(core, inventory, encounter, actor_id, instance_id, *, attempt_id, patch_index,
                 confirmed_action='free'):
    """Detach one robe-of-useful-items patch; item patches become real items.

    Canon: only the wearer sees, recognizes, and detaches patches; one patch
    detaches per round and detaching causes it to become the actual item. The
    engine detaches only the standard patches that map to exact catalog items;
    the special mirror and every rolled extra patch resolve caller-side. The
    detachment action is free (one per round is the stated limit).
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wearer\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('patchProfile')
    if not profile:
        raise ValueError('A supported patch robe is required')
    patches = item['state'].get('patches')
    if patches is None:
        patches = [dict(patchId=p['patchId'], itemId=p['itemId'], resolution=p['resolution'])
                   for p in profile['standardPatches'] for _ in range(p['count'])]
    if not 0 <= patch_index < len(patches):
        raise ValueError('Choose a valid patch index')
    patch = patches[patch_index]
    if patch['resolution'] != 'supported-workflow':
        raise ValueError('This patch resolves caller-side: ' + patch['patchId'])
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('Only the wearer carrying the robe can detach a patch')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['patches'] = [
        dict(p) for i, p in enumerate(patches) if i != patch_index]
    from .item_custody import add_item
    updated, new_key = add_item(core, updated, patch['itemId'],
                                dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   patchId=patch['patchId'], patchItemId=patch['itemId'],
                   spawnedItemInstanceId=new_key, patchesRemaining=len(patches) - 1,
                   status='detached')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def recall_with_pearl(core, inventory, encounter, actor_id, instance_id, *, attempt_id, slot_id,
                      spell_slots, day_id, confirmed_action):
    """Recall one prepared-and-cast spell through a pearl of power.

    Canon: the pearl is an aid to spellcasters who prepare spells; once per day
    on command it recalls one spell the possessor had prepared and then cast,
    and the spell is prepared again just as if it had not been cast. The
    transaction therefore restores an expended slot whose preparation signature
    is intact, clears the cast timestamp, and counts the pearl's daily use per
    campaign day. The two-spell pearl recalls two spells per day of different
    levels, each 6th or lower. "On command" has no transcribed timing, so the
    caller confirms the action spent.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the possessor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('pearlProfile')
    if not profile:
        raise ValueError('A pearl of power is required')
    carried = item['location'] == dict(kind='carrier', actorId=actor_id)
    worn = any(e['instanceId'] == instance_id for e in equipment_for(inventory, actor_id))
    if not (carried or worn):
        raise ValueError('The possessor must hold or wear the pearl')
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    usage = item['state'].get('pearlUsage', {})
    if usage and day_id < usage.get('dayId', day_id):
        raise ValueError('The pearl usage day cannot move backwards')
    if usage.get('dayId') != day_id:
        usage = dict(dayId=day_id, used=0, recalledLevels=[])
    if usage['used'] >= profile['dailyRecalls']:
        raise ValueError('The pearl has no daily recalls remaining')
    if confirmed_action not in ('free', 'swift', 'move', 'standard', 'full-round'):
        raise ValueError('Confirm the action spent uttering the command')
    slot = spell_slots.get('slots', {}).get(slot_id)
    if slot is None:
        raise ValueError('The named spell slot does not exist')
    if not slot.get('expended'):
        raise ValueError('Only an expended slot can be recalled')
    if slot.get('outsideBudget') or slot.get('negativeLevelLoss'):
        raise ValueError('A slot outside the budget or lost to a negative level cannot be recalled')
    if profile.get('requiresPreparedSlots') and slot.get('preparation') is None:
        raise ValueError('The pearl aids spellcasters who prepare spells; this slot has no preparation')
    if slot['level'] > profile['maximumRecalledSpellLevel']:
        raise ValueError(f'This pearl recalls spells of up to level {profile["maximumRecalledSpellLevel"]}')
    if profile.get('requiresDifferentLevels') and slot['level'] in usage['recalledLevels']:
        raise ValueError('The two-spell pearl recalls two spells of different levels')
    spent = spend_action(encounter, confirmed_action)
    slots_out = deepcopy(spell_slots)
    restored = slots_out['slots'][slot_id]
    restored['expended'] = False
    restored.pop('spentAtSeconds', None)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['pearlUsage'] = dict(
        dayId=day_id, used=usage['used'] + 1, recalledLevels=usage['recalledLevels'] + [slot['level']])
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   slotId=slot_id, slotLevel=slot['level'], preparation=slot['preparation'],
                   status='recalled', action=confirmed_action,
                   pearl=dict(dayId=day_id, used=usage['used'] + 1,
                              recalledLevels=usage['recalledLevels'] + [slot['level']],
                              maximumRecalledSpellLevel=profile['maximumRecalledSpellLevel'],
                              dailyRecalls=profile['dailyRecalls'],
                              requiresDifferentLevels=profile.get('requiresDifferentLevels', False)))
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, slots_out, spent, receipt


def use_wondrous_timed_power(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                             duration, day_id, confirmed_action, rage_state=None):
    """Activate a timed spell-equivalent power against its daily budget.

    Canon: boots of speed — as a free action the wearer clicks her heels and
    is affected by haste for up to 10 rounds per day, not necessarily
    consecutive (a pooled round budget). Boots, winged — on command the
    wearer flies without maintaining concentration as if affected by a fly
    spell, three times per day for up to 5 minutes per flight (per-use
    capped). The spell effects are typed (haste, fly), so activation applies
    the catalog spell facts until expiry; the caller tracks the active effect
    and passes it to the sheet via active_wondrous_effects. The activation
    action follows the prose where the item states one (boots of speed: free)
    and is caller-confirmed otherwise; command-word-activated items are
    blocked while raging. At-will command powers (rings whose prose states
    on-command activation with no daily cap — blinking, invisibility,
    telekinesis, animal friendship, the chameleon's disguise self) skip the
    daily budget and per-day use checks; only the per-activation
    spell-duration cap applies, and per-day usage is still recorded for the
    audit trail. A profile's spellLevelOverride (ring of spell turning: a
    fixed nine levels where the compared spell rolls 1d4+6) rides the effect
    and receipt so the adjudicator applies the item's number, not the
    spell's roll.
    """
    from .game_time import expiry_at
    from .item_command_word import _rage_blocks_activation

    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the wearer\'s turn')
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    if type(duration) is not int or duration < 1:
        raise ValueError('Confirm a positive activation duration in the item\'s own unit')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('timedPower')
    if not profile:
        raise ValueError('A supported timed power is required')
    if profile['spellId'] not in core['effects']['spellEffectsBySpellId']:
        raise ValueError('The compared spell has no typed effects')
    allowed = definition.get('allowedSlotIds')
    worn = any(e['instanceId'] == instance_id
               and (allowed is None or e.get('slotId') in allowed) for e in equipment_for(inventory, actor_id))
    if not worn:
        raise ValueError('The item must be worn to activate its power')
    if _rage_blocks_activation(core, rage_state):
        raise ValueError('Activation is blocked while raging')
    if profile.get('action'):
        if confirmed_action != profile['action']:
            raise ValueError(f'The prose activation is a {profile["action"]} action')
    elif confirmed_action not in ('free', 'swift', 'move', 'standard', 'full-round'):
        raise ValueError('Confirm the action spent activating the power')
    usage = dict(item['state'].get('timedPowerUsage') or {})
    if usage and day_id < usage.get('dayId', day_id):
        raise ValueError('The timed power usage day cannot move backwards')
    if usage.get('dayId') != day_id:
        usage = dict(dayId=day_id, consumed=0, uses=0)
    if profile.get('budget'):
        budget = profile['budget']
        remaining = budget['amount'] - usage.get('consumed', 0)
        if duration > remaining:
            raise ValueError(f'Only {remaining} {budget["unit"]} remain in the daily budget')
    elif profile.get('atWill'):
        if duration > profile['maxDurationPerUse']:
            raise ValueError(f'A single activation lasts at most {profile["maxDurationPerUse"]} '
                             f'{profile["unit"]}')
    else:
        if duration > profile['maxDurationPerUse']:
            raise ValueError(f'A single activation lasts at most {profile["maxDurationPerUse"]} '
                             f'{profile["unit"]}')
        if usage.get('uses', 0) >= profile['usesPerDay']:
            raise ValueError('The timed power has no daily uses remaining')
    clock = encounter_clock(encounter)
    expiry = expiry_at(clock, profile.get('unit', profile.get('budget', {}).get('unit')), duration)
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['timedPowerUsage'] = dict(
        dayId=day_id, consumed=usage.get('consumed', 0) + duration,
        uses=usage.get('uses', 0) + 1)
    effect = dict(itemId=item['itemId'], itemInstanceId=instance_id, activationId=attempt_id,
                  recipientId=actor_id, expiry=expiry, spellId=profile['spellId'])
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   spellId=profile['spellId'], unit=profile.get('unit', profile.get('budget', {}).get('unit')),
                   duration=duration, expiry=expiry,
                   usage=updated['itemsByInstanceId'][instance_id]['state']['timedPowerUsage'],
                   noConcentrationRequired=profile.get('noConcentrationRequired', False),
                   status='activated')
    if profile.get('spellLevelOverride') is not None:
        effect['spellLevelOverride'] = profile['spellLevelOverride']
        receipt['spellLevelOverride'] = profile['spellLevelOverride']
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effect, receipt


def active_wondrous_effects(core, effects, actor_id, clock):
    """Resolve active item-owned effects for the existing sheet effect input.

    Timed doses carry a single modifier; timed powers apply the compared
    spell's full typed effect set (haste's bonuses, the fly spell's aerial
    movement mode) until the recorded expiry.
    """
    from .game_time import expired

    items = core['inventory']['itemsById']
    result = []
    for e in effects:
        if e['recipientId'] != actor_id or expired(e['expiry'], clock):
            continue
        definition = items[e['itemId']]
        if 'timedDose' in definition:
            result.append((definition['timedDose']['modifier'], {'itemInstanceId': e['itemInstanceId']}))
        elif 'timedPower' in definition:
            for effect in core['effects']['spellEffectsBySpellId'][e['spellId']]:
                result.append((effect, {'itemInstanceId': e['itemInstanceId']}))
    return result


def study_wondrous_book(core, inventory, actor_id, instance_id, *, start_seconds, end_seconds):
    """Record one confirmed uninterrupted reading interval for a manual or tome."""
    from .item_custody import inventory_for

    if (type(start_seconds) is not int or type(end_seconds) is not int or
            not 0 <= start_seconds < end_seconds):
        raise ValueError('Use an increasing nonnegative reading interval')
    if instance_id not in inventory_for(core, inventory, actor_id)['carriedInstanceIds']:
        raise ValueError('Reader must have access to the book')
    item = inventory['itemsByInstanceId'][instance_id]
    profile = core['inventory']['itemsById'][item['itemId']].get('readingProfile')
    if not profile or item['state'].get('consumed'):
        raise ValueError('A magical, unconsumed manual or tome is required')
    previous = item['state'].get('reading')
    if previous and (previous['readerId'] != actor_id or start_seconds < previous['lastEndSeconds']):
        raise ValueError('Reading intervals must not overlap or be shared between readers')
    reading = deepcopy(previous) if previous else dict(readerId=actor_id, firstStartSeconds=start_seconds, workSeconds=0)
    reading.update(lastEndSeconds=end_seconds, workSeconds=reading['workSeconds'] + end_seconds - start_seconds)
    complete = (reading['workSeconds'] >= seconds(**profile['work']) and
                end_seconds - reading['firstStartSeconds'] >= seconds(**profile['minimumSpan']))
    updated = deepcopy(inventory)
    target = updated['itemsByInstanceId'][instance_id]['state']
    target['reading'] = reading
    benefit = None
    if complete:
        target['consumed'] = True
        benefit = dict(itemId=item['itemId'], itemInstanceId=instance_id, recipientId=actor_id,
                       modifier=deepcopy(profile['benefit']))
    return updated, benefit


def _consumable_profile(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    return item, definition, definition.get('consumableProfile')


def _carried_by(item, actor_id):
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The item must be carried by the activating actor')


def use_consumable(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                   confirmed_action=None, attunement_id=None):
    """Fire a one-use consumable: feather token, elemental gem, bead of force.

    Canon (WONDROUS ITEMS.txt): each feather token "is usable once" and the
    feather becomes its payload (the immobile craft, the message bird, the
    fan's wind, the swan boat, the great oak, the dancing whip); the bead of
    force explodes "upon sharp impact" and "the explosion completely consumes
    the bead"; the elemental gem is "crushed, smashed, or broken (a standard
    action)" and a Large elemental appears "as if summoned by a summon
    nature's ally spell", attuned by coloration to one of the four planes and
    "under the control of the creature that broke the gem". The gem's stated
    standard action is spent directly; token and bead timing is unstated and
    confirmed. The world effects themselves — the summoned elemental, the
    sphere of force, the created boat or oak — stay caller-side; the receipt
    carries the recorded payload.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or item['state'].get('consumed'):
        raise ValueError('A supported, unconsumed one-use item is required')
    _carried_by(item, actor_id)
    kind = profile['kind']
    if kind == 'gem':
        if confirmed_action is not None:
            raise ValueError('The gem states its activation: crushing (a standard action)')
        attunements = {a['attunementId']: a for a in profile['attunements']}
        attunement = attunements.get(attunement_id)
        if not attunement:
            raise ValueError('Confirm the gem\'s attunement from its coloration')
        spent = spend_action(encounter, 'standard')
        payload = dict(deepcopy(profile['payload']), attunement=deepcopy(attunement))
    elif kind == 'token':
        if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
            raise ValueError('Confirm the action spent using the token')
        spent = spend_action(encounter, confirmed_action)
        payload = deepcopy(profile['payload'])
    elif kind == 'bead':
        if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
            raise ValueError('Confirm the action spent hurling the bead')
        spent = spend_action(encounter, confirmed_action)
        payload = dict(deepcopy(profile['payload']),
                       range=dict(feet=profile['rangeFt'], rangePenalties=False))
    else:
        raise ValueError('use_consumable types tokens, gems, and beads; '
                         'candles and incense have their own machines')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action=confirmed_action if kind != 'gem' else 'standard', kind=kind,
                   payload=payload, status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def light_candle(core, inventory, now_seconds, actor_id, instance_id, *, attempt_id,
                 alignment_id=None):
    """Light a candle of invocation or truth; the burn runs on the campaign clock.

    Canon: a candle of invocation is "dedicated to one of the nine
    alignments" and "a candle burns for 4 hours" — blowing it out pauses the
    burn, so the pool survives across sessions; while it burns, characters of
    the same alignment within 30 feet gain the +2 morale aura and a matching
    cleric operates as if two levels higher for spells per day. The candle of
    truth calls a zone of truth (Will DC 13 negates, 5-foot radius) that
    lasts 1 hour as the candle burns. The candle's alignment is confirmed at
    first light and does not change.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'candle' or item['state'].get('consumed') \
            or item['state'].get('ruined'):
        raise ValueError('A supported, unspent candle is required')
    _carried_by(item, actor_id)
    state = item['state']
    if state.get('lit'):
        raise ValueError('The candle is already lit')
    alignment = state.get('alignmentId')
    if 'alignmentAura' in profile:
        if alignment_id is None and not alignment:
            raise ValueError('Confirm the candle\'s dedicated alignment')
        if alignment_id and alignment and alignment_id != alignment:
            raise ValueError('The candle\'s alignment does not change')
        alignment = alignment or alignment_id
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    state['lit'] = True
    state['litAtSeconds'] = now_seconds
    if alignment:
        state['alignmentId'] = alignment
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   litAtSeconds=now_seconds)
    if 'alignmentAura' in profile:
        receipt['alignmentAura'] = deepcopy(profile['alignmentAura'])
        receipt['clericalBoost'] = deepcopy(profile['clericalBoost'])
    if 'zone' in profile:
        receipt['zone'] = dict(deepcopy(profile['zone']),
                               lastsSeconds=profile['burnSeconds'])
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def snuff_candle(core, inventory, now_seconds, actor_id, instance_id, *, attempt_id):
    """Blow out a candle: invocation pauses its burn pool; truth ruins itself.

    Canon: the invocation candle can be extinguished "simply by blowing it
    out", preserving the remaining 4-hour pool. The truth candle's zone is
    canceled by an early snuff "and the candle ruined".
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'candle':
        raise ValueError('A supported candle is required')
    if not item['state'].get('lit'):
        raise ValueError('The candle is not lit')
    burned = now_seconds - item['state']['litAtSeconds']
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id]['state']
    state['lit'] = False
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   burnedSeconds=burned)
    if 'burnPoolSeconds' in profile:
        total = state.get('burnedSeconds', 0) + burned
        state['burnedSeconds'] = total
        receipt['burnPoolSecondsRemaining'] = max(profile['burnPoolSeconds'] - total, 0)
        if total >= profile['burnPoolSeconds']:
            state['consumed'] = True
            receipt['burnedOut'] = True
    if 'zone' in profile:
        state['ruined'] = True
        receipt['zone'] = 'canceled — the candle is ruined'
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def cast_gate_from_candle(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                          confirmed_action):
    """Cast gate through a burning candle of invocation; the taper is consumed.

    Canon: "burning a candle also allows the owner to cast a gate spell, the
    respondent being of the same alignment as the candle, but the taper is
    immediately consumed in the process." The candle must still be burning —
    a pool spent before the gate refuses — and the gate's action timing is
    unstated, so the caller confirms it. The respondent arrives caller-side.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'candle' or 'gate' not in profile:
        raise ValueError('This candle cannot open a gate')
    if item['state'].get('consumed') or item['state'].get('ruined'):
        raise ValueError('The candle is spent')
    if not item['state'].get('lit'):
        raise ValueError('Light the candle before casting the gate')
    now = encounter_clock(encounter)['gameSeconds']
    total = item['state'].get('burnedSeconds', 0) + (now - item['state']['litAtSeconds'])
    if total >= profile['burnPoolSeconds']:
        raise ValueError('The candle has burned out')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent casting the gate')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action=confirmed_action, gate=dict(deepcopy(profile['gate']),
                   alignmentId=item['state'].get('alignmentId')), status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def light_incense_of_meditation(core, inventory, now_seconds, actor_id, instance_id, *,
                                attempt_id, divine_spellcaster_confirmed):
    """Light a block of incense of meditation; the 8-hour meditation begins.

    Canon: "when a divine spellcaster lights a block of incense of meditation
    and then spends 8 hours praying and meditating nearby," the block lets him
    "prepare all his spells as though affected by the Maximize Spell feat" at
    "their normal level, not at three levels higher". While burning the smoke
    is recognizable on a DC 15 Spellcraft check. The divinity confirmation is
    the caller's fact.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if not divine_spellcaster_confirmed:
        raise ValueError('Only a divine spellcaster\'s meditation lights the block\'s power')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'incense' or item['state'].get('consumed'):
        raise ValueError('A supported, unburned incense block is required')
    _carried_by(item, actor_id)
    if item['state'].get('lit'):
        raise ValueError('The block is already lit')
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    state['lit'] = True
    state['litAtSeconds'] = now_seconds
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   meditate=dict(deepcopy(profile['meditation'])),
                   spellcraftReveal=deepcopy(profile['spellcraftCheck']))
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def complete_incense_meditation(core, inventory, now_seconds, actor_id, instance_id, *,
                                attempt_id):
    """Consume the block after its 8-hour meditation; the maximize effect lasts 24 hours.

    Canon: "each block of incense burns for 8 hours, and the effects persist
    for 24 hours" — the receipt's effect expiry is the completion moment plus
    24 hours, and the preparation session's maximize ruling (spells at normal
    level) stays caller-side with the prepared list.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'incense' or not item['state'].get('lit'):
        raise ValueError('A lit block of incense of meditation is required')
    elapsed = now_seconds - item['state']['litAtSeconds']
    required = profile['meditation']['amount'] * 3600
    if elapsed < required:
        raise ValueError(f'The meditation is short of {profile["meditation"]["amount"]} hours')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    updated['itemsByInstanceId'][instance_id]['state']['lit'] = False
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   effect=deepcopy(profile['effect']),
                   effectExpirySeconds=now_seconds + profile['persistsHours'] * 3600,
                   status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def pour_sovereign_glue(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                        confirmed_action):
    """Pour one ounce of sovereign glue; the application sets in 1 round.

    Canon: "one ounce of this adhesive covers 1 square foot of surface,
    bonding virtually any two substances together in a permanent union"; "the
    glue takes 1 round to set. If the objects are pulled apart (a move action)
    before that time has elapsed, that application of the glue loses its
    stickiness and is worthless"; only universal solvent dissolves a set bond.
    A flask "holds anywhere from 1 to 7 ounces of the stuff (1d8–1, minimum
    1)" — the rolled ounces are recorded in the item state at the find, and
    the flask's salve-of-slipperiness coating requirement rides the profile.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the pouring actor\'s turn')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'glue' or item['state'].get('consumed'):
        raise ValueError('A supported flask of sovereign glue is required')
    _carried_by(item, actor_id)
    ounces = item['state'].get('ounces')
    if ounces is None:
        raise ValueError('Record the flask\'s rolled ounces (1d8–1, minimum 1) at the find')
    if ounces < 1:
        raise ValueError('The flask holds no glue')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent pouring the glue')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['ounces'] = ounces - 1
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action=confirmed_action, ouncesRemaining=ounces - 1,
                   application=dict(deepcopy(profile['ounce'])),
                   flaskCoating=profile['flaskCoating'], status='poured')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def apply_silversheen(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                      target_instance_id):
    """Coat one weapon or 20 ammunition units; the vial is consumed.

    Canon: "this substance can be applied to a weapon as a standard action.
    It will give the weapon the properties of alchemical silver for 1 hour,
    replacing the properties of any other special material it might have. One
    vial will coat a single melee weapon or 20 units of ammunition." The
    coating's expiry and the ammunition count stay caller-side.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the applying actor\'s turn')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'coating' or item['state'].get('consumed'):
        raise ValueError('A supported, unopened vial of silversheen is required')
    _carried_by(item, actor_id)
    if target_instance_id not in inventory['itemsByInstanceId']:
        raise ValueError('Unknown target instance')
    if target_instance_id == instance_id:
        raise ValueError('The vial cannot coat itself')
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action='standard', targetInstanceId=target_instance_id,
                   coating=deepcopy(profile['coating']),
                   covers=deepcopy(profile['covers']), status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def paint_with_pigments(core, inventory, now_seconds, actor_id, instance_id, *, attempt_id,
                        craft_check_passed):
    """Consume the pot on one creation; the depicted object is caller-side.

    Canon: "one pot of marvelous pigments is sufficient to create a
    1,000-cubic-foot object by depicting it two-dimensionally over a
    100-square-foot surface"; "it takes 10 minutes and a DC 15 Craft
    (painting) check"; only normal inanimate objects of up to 2,000 gp value,
    and "objects of value depicted by the pigments — precious metals, gems,
    jewelry, ivory, and so on — appear to be valuable but are really made of
    tin, lead, paste, brass, bone, and other such inexpensive materials". The
    check is confirmed caller-side; the object itself is world state.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if not craft_check_passed:
        raise ValueError('Confirm the DC 15 Craft (painting) check')
    item, definition, profile = _consumable_profile(core, inventory, instance_id)
    if not profile or profile.get('kind') != 'pigments' or item['state'].get('consumed'):
        raise ValueError('A supported, unused pot of marvelous pigments is required')
    _carried_by(item, actor_id)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   creation=deepcopy(profile['creation']),
                   limits=deepcopy(profile['limits']), status='applied')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt


def absorb_magic_missile_damage(core, inventory, instance_id, *, attempt_id, points):
    """Absorb magic-missile damage into a brooch of shielding; it melts when spent.

    Canon: the brooch "can absorb magic missiles of the sort generated by
    spell or spell-like ability. A brooch can absorb up to 101 points of
    damage from magic missiles before it melts and becomes useless." The
    pool starts at the profile's capacity, drains by the absorbed damage,
    and the brooch becomes nonmagical when the pool is spent. The incoming
    damage and its spell provenance are the caller's facts.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if type(points) is not int or points < 0:
        raise ValueError('Confirm the nonnegative magic-missile damage absorbed')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('absorptionProfile')
    if not profile:
        raise ValueError('A supported absorption brooch is required')
    if item['state'].get('melted'):
        raise ValueError('The brooch has melted and is useless')
    absorbed = item['state'].get('absorbedPoints', 0)
    capacity = profile['capacityPoints']
    remaining = max(capacity - absorbed - points, 0)
    melted = absorbed + points >= capacity
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    state['absorbedPoints'] = min(absorbed + points, capacity)
    if melted:
        state['melted'] = True
    receipt = dict(attemptId=attempt_id, itemInstanceId=instance_id,
                   absorbedPoints=state['absorbedPoints'],
                   capacityPoints=capacity, melted=melted, status='absorbed')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt
