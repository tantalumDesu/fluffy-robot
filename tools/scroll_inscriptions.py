"""Multi-inscription scrolls and the automated scroll activation checks.

Canon (SCROLLS STAVES AND WANDS.txt): a scroll may hold more than one spell
(one extra foot per extra spell, reinforcing rods at three or more); each
inscription is deciphered and activated separately and "the writing for an
activated spell disappears from the scroll". A user who meets the type, class
list, and ability requirements activates automatically when her caster level
is at least the scroll's; otherwise she makes a caster level check (DC =
scroll's caster level + 1) in which a natural roll of 1 always fails, and a
failed check forces a DC 5 Wisdom check to avoid a mishap. The seven mishap
outcomes are transcribed below; what happens to the writing on a failed or
mishap activation is not settled by the source, so the caller confirms it.

Use Magic Device (SKILLS.txt): "Use a scroll" is DC 20 + caster level, and an
emulated ability score is the check result minus 15. A natural 1 on a failed
activation attempt locks the same actor out of the same item for 24 hours.
"""
from copy import deepcopy

from .encounter_membership import custody_blockers
from .game_time import seconds, spend_action
from .item_custody import add_item
from .magic_item_use import _in_hand, encounter_clock
from .effect_state import apply_spell

SCROLL_MISHAPS = (
    dict(mishapId='uncontrolled-magical-energy',
         text='A surge of uncontrolled magical energy deals 1d6 points of damage per spell level to the scroll user.'),
    dict(mishapId='spell-strikes-user-or-ally',
         text='Spell strikes the scroll user or an ally instead of the intended target, or a random target nearby if the scroll user was the intended recipient.'),
    dict(mishapId='random-location-within-range',
         text='Spell takes effect at some random location within spell range.'),
    dict(mishapId='contrary-effect-on-target',
         text='Spell\'s effect on the target is contrary to the spell\'s normal effect.'),
    dict(mishapId='minor-bizarre-effect',
         text='The scroll user suffers some minor but bizarre effect related to the spell in some way. Most such effects should last only as long as the original spell\'s duration, or 2d10 minutes for instantaneous spells.'),
    dict(mishapId='innocuous-items-appear',
         text='Some innocuous item or items appear in the spell\'s area.'),
    dict(mishapId='spell-has-delayed-effect',
         text='Spell has delayed effect. Sometime within the next 1d12 hours, the spell activates. If the scroll user was the intended recipient, the spell takes effect normally. If the user was not the intended recipient, the spell goes off in the general direction of the original recipient or target, up to the spell\'s maximum range, if the target has moved away.'),
)

SCROLL_UMD_BASE_DC = 20  # SKILLS.txt: "Use a scroll — 20 + caster level"
ABILITY_EMULATION_OFFSET = 15  # SKILLS.txt: effective ability score = result − 15
UMD_FAIL_LOCK = dict(unit='hour', amount=24)  # SKILLS.txt: natural 1 + failure locks the item for 24 hours
WIS_MISHAP_DC = 5  # SCROLLS STAVES AND WANDS.txt: DC 5 Wisdom check


def _scroll_definition(core, item_id):
    item = core['inventory']['itemsById'][item_id]
    power = item.get('itemUse', {})
    if power.get('method') != 'spell-completion':
        raise ValueError('A scroll entry requires a spell-completion scroll definition')
    return item, power


def register_scroll(core, inventory, actor_id, shell_item_id, entries, *, location=None):
    """Register one physical scroll holding one or more inscriptions.

    Each entry names a scroll item definition and the caster level the scribe
    used; entries are spent independently. The shell definition's own itemUse
    is never activated — entries drive planning — so any scroll definition may
    serve as the physical shell.
    """
    if not entries:
        raise ValueError('A scroll holds at least one inscription')
    _scroll_definition(core, shell_item_id)
    state = []
    for entry in entries:
        definition, power = _scroll_definition(core, entry['scrollItemId'])
        caster_level = entry.get('casterLevel')
        if type(caster_level) is not int or caster_level < 1:
            raise ValueError('Each inscription needs a positive caster level')
        state.append(dict(scrollItemId=entry['scrollItemId'], casterLevel=caster_level,
                          consumed=False, spellId=power['spellId'], spellLevel=power['spellLevel']))
    return add_item(core, inventory, shell_item_id, location or dict(kind='carrier', actorId=actor_id),
                    owner_id=actor_id, item_state=dict(entries=state))


def scroll_entry_plan(core, inventory, actor_id, instance_id, *, entry_index, target_id,
                      target_confirmed=False, scroll_access=None, game_seconds=0,
                      caller_provokes=None, encounter=None, remote_custody_confirmed=False):
    """Describe activating one inscription; checks are returned, never rolled.

    Real access means the stated tradition and a class list carrying the spell;
    anything else is a Use Magic Device activation (list emulation DC 20 +
    scroll caster level), whose roll the transaction resolves. The caster level
    check DC appears only when the user's own caster level is below the
    inscription's. `caller_provokes` is the prose-confirmed provocation: the
    corpus never states a scroll activation's provocation, so the plan stays
    fail-closed None until confirmed.
    """
    item = inventory['itemsByInstanceId'][instance_id]
    shell = core['inventory']['itemsById'][item['itemId']]
    if shell.get('itemUse', {}).get('method') != 'spell-completion':
        raise ValueError('Expected a scroll')
    entries = item['state'].get('entries')
    if not entries:
        raise ValueError('This scroll was not registered with inscriptions')
    if not 0 <= entry_index < len(entries):
        raise ValueError('Choose a valid inscription index')
    entry = entries[entry_index]
    definition, power = _scroll_definition(core, entry['scrollItemId'])
    policy = core['inventory']['magicAccessoryTables']['activationTimingByMethodId']['spell-completion']
    spell = next(s for s in core['magic']['spells'] if s['id'] == power['spellId'])
    spell_level = entry.get('spellLevel', power['spellLevel'])
    caster_level = entry['casterLevel']
    blockers = []
    if entry.get('consumed'):
        blockers.append('entry-already-consumed')
    if item['state'].get('consumed'):
        blockers.append('already-consumed')
    if not _in_hand(inventory, actor_id, instance_id):
        blockers.append('item-not-in-hand')
    if not target_id or not target_confirmed:
        blockers.append('target-confirmation-required')
    lock = item['state'].get('umdLockoutUntilByActorId', {}).get(actor_id, 0)
    if game_seconds < lock:
        blockers.append('umd-lockout')
    facts = scroll_access or {}
    lists = {row['listId'] for row in spell['lists']}
    real_list = facts.get('spellListId') in lists
    real_tradition = facts.get('tradition') == power['tradition']
    real_access = real_list and real_tradition
    ability_ok = type(facts.get('abilityScore')) is int and facts['abilityScore'] >= 10 + spell_level
    cl_ok = type(facts.get('casterLevel')) is int and facts['casterLevel'] >= 0
    if not cl_ok:
        blockers.append('scroll-user-caster-level-required')
    cl_check = None
    if not blockers and cl_ok and facts['casterLevel'] < caster_level:
        cl_check = caster_level + 1
    if not facts.get('deciphered') or not facts.get('canRead'):
        blockers.append('deciphered-readable-scroll-required')
    timing = spell['timing']['casting']
    if timing['completion'] != 'current-turn':
        blockers.append('long-or-manual-activation-not-implemented')
    # The activated spell works exactly like a normally cast spell, so the
    # spell's own typed casting time governs the action. Provocation is the
    # transcribed table's ruling (2026-12-07: reading a scroll provokes,
    # ACTIONS IN COMBAT.txt's "Read a scroll" row and Spell Completion Items
    # prose); the caller's prose confirmation still overrides for a scroll
    # whose own text states an exception.
    action = timing.get('action') or policy.get('defaultAction')
    provokes = policy['provokes']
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
    return dict(spellId=spell['id'], spellLevel=spell_level, casterLevel=caster_level,
                method='spell-completion', itemInstanceId=instance_id, entryIndex=entry_index,
                effectiveCasterId=actor_id, targetId=target_id, action=action,
                provokes=provokes,
                defensiveActivationDc=15 + spell_level,
                arcaneSpellFailureApplies=power['tradition'] in policy.get('arcaneSpellFailureTraditionIds', ()),
                casterLevelCheckDc=cl_check, umdRequired=not real_access,
                abilityEmulationRequired=not ability_ok,
                umdListDc=SCROLL_UMD_BASE_DC + caster_level,
                abilityEmulationOffset=ABILITY_EMULATION_OFFSET,
                qualifierText=power.get('qualifierText'),
                sharedEffect=(spell['id'] in core['effects']['spellEffectsBySpellId']
                              and power.get('resolution') != 'confirmed-only'),
                entriesRemaining=sum(1 for e in entries if not e.get('consumed')),
                blockerIds=blockers, source=power['source'])


def _umd_failed(core, inventory, encounter, plan, now, attempt_id, actor_id, instance_id,
                check, *, locked, status):
    """Record a failed emulation; a natural 1 with failure locks the item."""
    updated = deepcopy(inventory)
    receipt = dict(**plan, status=status, attemptId=attempt_id, actorId=actor_id,
                   consumed=False, mishap=None, mishapDelayHours=None, umdCheck=check)
    if locked:
        lock_until = now['gameSeconds'] + seconds(UMD_FAIL_LOCK['unit'], UMD_FAIL_LOCK['amount'])
        updated['itemsByInstanceId'][instance_id]['state'].setdefault(
            'umdLockoutUntilByActorId', {})[actor_id] = lock_until
        receipt['umdCheck']['lockedUntilGameSeconds'] = lock_until
        receipt['umdCheck']['source'] = dict(file='SKILLS.txt', line=1335)
    spent = spend_action(encounter, plan['action'])
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, [], receipt


def use_scroll_inscription(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                           entry_index, target_id, target_effects=(), roll_die, scroll_access=None,
                           umd=None, cl_check=None, wis_check=None, mishap=None,
                           mishap_delay_hours=None, table_outcome=None, consume_on_failure=None,
                           target_confirmed=False, caller_provokes=None,
                           remote_custody_confirmed=False):
    """Commit one inscription with the automated checks the canon spells out.

    The caller rolls every die and supplies (die, total) pairs. A caster level
    check is demanded only when the user's caster level is below the scroll's;
    a natural 1 on it always fails whatever the total. A failed check forces a
    DC 5 Wisdom check; failing that check triggers a mishap, whose outcome the
    caller confirms from the transcribed table (the delayed-effect entry takes
    rolled hours). A Use Magic Device activation resolves its list emulation
    here: a natural 1 with failure locks this actor out of this item for 24
    hours. Whether a failed or mishap activation consumes the writing is not
    settled by the source, so consume_on_failure must be confirmed, and a
    spell without typed effects needs an explicit table outcome.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    now = encounter_clock(encounter)
    plan = scroll_entry_plan(core, inventory, actor_id, instance_id, entry_index=entry_index,
                             target_id=target_id, target_confirmed=target_confirmed,
                             scroll_access=scroll_access, game_seconds=now['gameSeconds'],
                             caller_provokes=caller_provokes, encounter=encounter,
                             remote_custody_confirmed=remote_custody_confirmed)
    if plan['blockerIds']:
        raise ValueError(', '.join(plan['blockerIds']))
    status = 'applied'

    mishap_id = None
    consumed = True
    umd_check = None
    if plan['umdRequired']:
        die, total = (umd or {}).get('listDie'), (umd or {}).get('listTotal')
        if type(die) is not int or not 1 <= die <= 20 or type(total) is not int:
            raise ValueError('Supply the rolled Use Magic Device list emulation')
        if total < plan['umdListDc']:
            return _umd_failed(core, inventory, encounter, plan, now, attempt_id, actor_id,
                               instance_id, dict(listDie=die, listTotal=total, dc=plan['umdListDc']),
                               locked=die == 1, status='umd-failed-natural-one' if die == 1 else 'umd-failed')
        umd_check = dict(die=die, total=total, dc=plan['umdListDc'])
    if plan['abilityEmulationRequired']:
        ability_total = (umd or {}).get('abilityTotal')
        die_a = (umd or {}).get('abilityDie')
        if type(ability_total) is not int or type(die_a) is not int or not 1 <= die_a <= 20:
            raise ValueError('Supply the rolled Use Magic Device ability emulation')
        effective = ability_total - plan['abilityEmulationOffset']
        if effective < 10 + plan['spellLevel']:
            return _umd_failed(core, inventory, encounter, plan, now, attempt_id, actor_id,
                               instance_id, dict(listDie=(umd or {}).get('listDie'),
                                                 listTotal=(umd or {}).get('listTotal'),
                                                 dc=plan['umdListDc'],
                                                 abilityDie=die_a, abilityTotal=ability_total,
                                                 abilityEmulationOffset=plan['abilityEmulationOffset']),
                               locked=die_a == 1,
                               status='umd-failed-natural-one' if die_a == 1 else 'umd-ability-emulation-failed')
    if plan['casterLevelCheckDc'] is not None:
        die, total = cl_check if cl_check is not None else (None, None)
        if type(die) is not int or not 1 <= die <= 20 or type(total) is not int:
            raise ValueError('Supply the rolled caster level check')
        if die == 1 or total < plan['casterLevelCheckDc']:
            status = 'caster-level-check-failed'
            die_w, total_w = wis_check if wis_check is not None else (None, None)
            if type(die_w) is not int or not 1 <= die_w <= 20 or type(total_w) is not int:
                raise ValueError('A failed check forces a DC 5 Wisdom check to avoid a mishap')
            if total_w < WIS_MISHAP_DC:
                status = 'mishap'
                mishap_id = (mishap or {}).get('mishapId')
                if mishap_id not in {m['mishapId'] for m in SCROLL_MISHAPS}:
                    raise ValueError('Confirm the mishap outcome from the transcribed table')
                if mishap_id == 'spell-has-delayed-effect' and (
                        type(mishap_delay_hours) is not int or not 1 <= mishap_delay_hours <= 12):
                    raise ValueError('Roll the delayed effect in hours (1d12)')
            if type(consume_on_failure) is not bool:
                raise ValueError('Confirm whether the failed or mishap activation consumes the writing')
            consumed = consume_on_failure
    if status == 'applied' and not plan['sharedEffect']:
        if table_outcome not in ('resolved-by-table', 'negated-by-table'):
            raise ValueError('Confirm a table-resolved effect for a spell without typed effects')
        status = table_outcome
    spent = spend_action(encounter, plan['action'])
    effects = deepcopy(list(target_effects))
    updated = deepcopy(inventory)
    entries = updated['itemsByInstanceId'][instance_id]['state']['entries']
    if consumed:
        entries[entry_index]['consumed'] = True
        if all(e['consumed'] for e in entries):
            updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    if status == 'applied':
        effects = apply_spell(effects, core['effects']['spellEffectsBySpellId'], plan['spellId'],
                              plan['casterLevel'], now, roll_die)
        # Instantaneous typed spells (the wound family) leave no lingering
        # instance — their delivery is caller-adjudicated — so there may be
        # nothing to mark.
        if effects:
            effects[-1].update(itemInstanceId=instance_id, activationId=attempt_id)
    receipt = dict(plan, status=status, attemptId=attempt_id, actorId=actor_id,
                   consumed=consumed, mishap=mishap_id, umdCheck=umd_check,
                   entriesRemaining=sum(1 for e in entries if not e['consumed']),
                   mishapDelayHours=mishap_delay_hours if mishap_id == 'spell-has-delayed-effect' else None,
                   clCheck=dict(die=cl_check[0], total=cl_check[1], dc=plan['casterLevelCheckDc'],
                                naturalOneFails=True,
                                source=dict(file='SCROLLS STAVES AND WANDS.txt', line=29))
                   if plan['casterLevelCheckDc'] is not None and cl_check is not None else None,
                   wisCheck=dict(die=wis_check[0], total=wis_check[1], dc=WIS_MISHAP_DC)
                   if plan['casterLevelCheckDc'] is not None and wis_check is not None else None)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt


