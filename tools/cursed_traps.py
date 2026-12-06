"""Cursed-item transactions: donning traps, consumable traps, and readers.

The curseProfiles (tools/cursed_items.py) record the verbatim mechanics; this
module owns the transactions those profiles name as engine-side: donning a
trap (the cloak's death save, the helm's once-only alignment change, the
necklace's permanent grip, the robe's immediate penalty), drinking or
throwing the consumable traps (each consumes the item and emits its save
ladder for the caller to roll), the crystal hypnosis ball's per-use
escalation, the vacuous grimoire's reading event, and the periapt's 24-hour
possession timer. The dice are the caller's — the receipts name the saves,
the DCs, and the consequences. Canon: SPECIFIC CURSED ITEMS.txt.
"""
from copy import deepcopy

from .game_time import encounter_clock, spend_action

_DAY = 86400
_HOUR = 3600


def _definition(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'][instance_id]
    return item, core['inventory']['itemsById'][item['itemId']]


def _profile(core, inventory, instance_id):
    _, definition = _definition(core, inventory, instance_id)
    profile = definition.get('curseProfile')
    if not profile:
        raise ValueError('A typed cursed item is required')
    return profile


def _new_attempt(inventory, attempt_id):
    if not isinstance(attempt_id, str) or not attempt_id \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')


def _on_turn(encounter, actor_id):
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the actor’s turn')


def don_cursed_item(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                    save_succeeded=None, confirmed_action='standard'):
    """Don a cursed item whose profile carries a donTrigger.

    The caller rolls the trigger's save where one exists and confirms the
    outcome: the cloak of poisonousness kills on a failed DC 28 Fortitude
    (revival waits for the recorded removal sequence); the helm of opposite
    alignment changes the alignment on a failed DC 15 Will and then loses
    its magical properties forever (the caller applies the new alignment
    through the alignment machinery — the choice of "as different as
    possible" is a table judgment); the necklace of strangulation grips
    immediately with no save and locks its removal to limited wish, wish,
    or miracle; the robe of powerlessness bites with no save. The curse
    state rides the item instance.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    item = inventory['itemsByInstanceId'][instance_id]
    profile = _profile(core, inventory, instance_id)
    trigger = profile.get('donTrigger')
    if not trigger:
        raise ValueError(f'{definition_id(core, inventory, instance_id)} has no '
                         'donning trigger — its curseProfile records the mechanics')
    if 'save' in trigger and save_succeeded is None:
        raise ValueError('Roll the trigger save and confirm the outcome')
    state = item.get('state') or {}
    if trigger.get('oncePerWearer') and state.get('curseState', {}).get('functioned'):
        raise ValueError('The curse only works once')
    if item.get('state', {}).get('curseState', {}).get('active'):
        raise ValueError('The curse has already taken hold')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    curse_state = dict(active=True, functioned=False,
                       effects=deepcopy(trigger.get('immediate')
                                        or trigger.get('failure') or {}),
                       removal=deepcopy(profile.get('removal') or trigger.get('immediate', {})
                                        .get('removalRequirement')))
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action=confirmed_action, saved=save_succeeded)
    if 'save' in trigger:
        receipt['save'] = dict(trigger['save'], succeeded=save_succeeded)
    if save_succeeded is False or 'save' not in trigger:
        if trigger.get('deathOnFailure') or 'killed instantly' in str(trigger.get('save', {}).get('failure', '')):
            curse_state['victim'] = dict(dead=True,
                                         revival='only after the recorded removal '
                                                 'sequence')
        if trigger.get('oncePerWearer'):
            curse_state['functioned'] = True
        if trigger.get('itemDiesAfterFunctioning') and save_succeeded is False:
            updated['itemsByInstanceId'][instance_id]['state']['nonmagical'] = True
        updated['itemsByInstanceId'][instance_id].setdefault('state', {})['curseState'] = curse_state
        receipt['curseState'] = deepcopy(curse_state)
        receipt['status'] = 'curse-took-hold'
    else:
        receipt['status'] = 'save-succeeded'
        receipt['note'] = trigger.get('success', 'the curse did not take hold')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def definition_id(core, inventory, instance_id):
    _, definition = _definition(core, inventory, instance_id)
    return definition['id']


def use_cursed_consumable(core, inventory, encounter, actor_id, instance_id, *,
                          attempt_id, confirmed_action='standard'):
    """Fire a consumable trap: the potion, the thrown dust, the opened flask.

    Each profile's activation names the trigger (imbibed, thrown-into-air,
    first-unstoppered); the item is consumed and the receipt carries the
    save ladder verbatim — the caller rolls for every creature in the area
    (the dust's 20-foot spread, the flask's 30-foot radius) and applies the
    Constitution damage, the curse penalties, and the choking condition.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    profile = _profile(core, inventory, instance_id)
    activation = profile.get('activation')
    if activation not in ('imbibed', 'thrown-into-air', 'first-unstoppered'):
        raise ValueError('use_cursed_consumable covers the potion, the dust, and '
                         'the flask; other items have their own machines')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['consumed'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   action=confirmed_action, effect=deepcopy(profile['effect']),
                   activation=activation, status='emitted')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def attempt_crystal_hypnosis_ball(core, inventory, encounter, actor_id, instance_id, *,
                                  attempt_id, suggestion_save_succeeded=None,
                                  fascinated_minutes=None, confirmed_action='standard'):
    """Scry through the crystal hypnosis ball; each use deepens the influence.

    The user is fascinated for a rolled 1d6 minutes and a telepathic
    suggestion is implanted (Will DC 19 negates); the caller rolls both.
    The ball is not consumed — the state carries the use count and the
    escalating influence facts, and the user remains unaware throughout.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    profile = _profile(core, inventory, instance_id)
    trigger = profile.get('useTrigger')
    if not trigger:
        raise ValueError('A crystal hypnosis ball is required')
    if fascinated_minutes is None:
        raise ValueError(f'Roll {trigger["fascinated"]["dice"]} minutes of fascination')
    if suggestion_save_succeeded is None:
        raise ValueError('Roll the suggestion save and confirm the outcome')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    uses = state.get('hypnosisUses', 0) + 1
    state['hypnosisUses'] = uses
    if uses > 1:
        state['influenceDeepening'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   fascinated=dict(minutes=fascinated_minutes),
                   suggestion=dict(trigger['suggestion'], succeeded=suggestion_save_succeeded),
                   uses=uses, deeperUnderTheInfluence=uses > 1,
                   userRemainsUnaware=True, status='used')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def read_vacuous_grimoire(core, inventory, encounter, actor_id, instance_id, *,
                          attempt_id, int_drain_taken=None, wis_drain_taken=None,
                          confirmed_action='standard'):
    """Open and read the vacuous grimoire: two DC 15 Will saves, every reading.

    The caller rolls both saves and confirms how much permanent drain each
    failure dealt (the first save guards 1 point of permanent Intelligence
    drain, the second guards 2 points of permanent Wisdom drain). The book
    is not consumed — it can be read again, and its appearance mimics nearby
    books. The ability drain lands through the caller's drain machinery.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id)
    profile = _profile(core, inventory, instance_id)
    if profile.get('activation') != 'opened-and-read':
        raise ValueError('A vacuous grimoire is required')
    for taken in (int_drain_taken, wis_drain_taken):
        if taken not in (0, 1, 2):
            raise ValueError('Confirm the drain taken: 0 on a successful save, or '
                             'the failed save’s amount (1 Int / 2 Wis)')
    spent = spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   intelligenceDrainTaken=int_drain_taken,
                   wisdomDrainTaken=wis_drain_taken, permanent=True,
                   destruction=profile['destruction'], status='read')
    updated = deepcopy(inventory)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def contract_foul_rotting(core, inventory, actor_id, instance_id, *, attempt_id,
                          now_seconds):
    """The periapt of foul rotting's 24-hour possession timer.

    If the periapt has been possessed more than 24 hours the carrier
    contracts the rotting affliction: a permanent 1-point drain of
    Dexterity, Constitution, and Charisma every week. The weekly drains
    themselves are caller-adjudicated on the campaign calendar; the engine
    records the contract event and the removal requirements.
    """
    _new_attempt(inventory, attempt_id)
    profile = _profile(core, inventory, instance_id)
    if profile.get('activation') != 'possessed-more-than-24-hours':
        raise ValueError('A periapt of foul rotting is required')
    possessed_at = (inventory['itemsByInstanceId'][instance_id].get('state') or {}) \
        .get('possessedAtSeconds')
    if possessed_at is None:
        raise ValueError('Record the possession start on the item state')
    if now_seconds < possessed_at + 24 * _HOUR:
        raise ValueError('The 24 hours are not yet spent')
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    state['rottingContractedAtSeconds'] = now_seconds
    receipt = dict(attemptId=attempt_id, itemInstanceId=instance_id,
                   carrierId=actor_id, contractedAtSeconds=now_seconds,
                   affliction=deepcopy(profile['affliction']),
                   removal=deepcopy(profile['removal']), status='contracted')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, receipt
