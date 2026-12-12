"""Artifact machines: the transactions the artifact profiles name as engine-side.

The profiles (tools/artifacts.py) carry the verbatim mechanics; this module
owns the state machines: the deck of many things' announced-draw economy, the
staff of the magi's charge economy and retributive strike, the hammer of
thunderbolts' full effect and thunderclap, the book of infinite spells' one-way
paging, the talismans' flaming crack and touch damage, the reluctant-wishes
touch outcomes, and the orbs of dragonkind's keyed powers. The dice are the
caller's — the receipts name the saves, the DCs, and the consequences. Canon:
INTELLIGENT & ARTIFACTS.txt.
"""
from copy import deepcopy

from .encounter_membership import require_encounter_custody
from .game_time import spend_action

_HOUR = 3600
ORB_VARIETIES = ('black', 'blue', 'brass', 'bronze', 'copper', 'gold', 'green',
                 'red', 'silver', 'white')
BELT_IDS = ('magic:wondrous:belt-of-giant-strength-4', 'magic:wondrous:belt-of-giant-strength-6')
GAUNTLET_ID = 'magic:wondrous:gauntlets-of-ogre-power'

# Structured per-card facts, each guarded against the verbatim effect text.
CARD_FACTS = {
    'Balance': dict(alignmentChange='radically different', failureToAct='gains a negative level'),
    'Comet': dict(singleHandedDefeat=True, gain='enough XP to attain the next experience level',
                  lostIfFailed=True),
    'Donjon': dict(imprisonment=True, gearAndSpellsStripped=True, drawNoMore=True),
    'Euryale': dict(savePenalty=-1, appliesTo='all saving throws', permanent=True,
                    removedOnlyBy=['the fates card', 'a deity']),
    'The Fates': dict(avoid='any situation, once', cannotMakeSomethingHappen=True,
                  reversalOnlyForTheDrawer=True),
    'Flames': dict(outsiderEnmity=True, endsOnlyWhenOnePartyIsSlain=True,
                   attacksWithinDays='1d20'),
    'Fool': dict(xpLoss=10000, redrawMandatory=True, discarded=True),
    'Gem': dict(jewelry=dict(count=25, eachWorthGp=2000), gems=dict(count=50, eachWorthGp=1000)),
    'Idiot': dict(intelligenceDrain='1d4+1', additionalDrawOptional=True),
    'Jester': dict(xpGain=10000, orTwoMoreDraws=True, redrawsOptional=True, discarded=True),
    'Key': dict(grants='a major magic weapon usable by the character', appearsInHand=True),
    'Knight': dict(serviceOf='a 4th-level fighter', sameRaceKindAndGender=True,
                   servesUntil='death'),
    'Moon': dict(wishesDice='1d4', sameAs='the 9th-level wizard spell',
                 useWithin='a number of minutes equal to the number received'),
    'Rogue': dict(cohortTurnsHostile=True,
                  substitute='the enmity of some powerful personage when there is no cohort',
                  hatredSecretUntilRevealed=True),
    'Ruin': dict(lose='all nonmagical possessions'),
    'Skull': dict(dreadWraith=True, unturnable=True, mustFightAlone=True,
                  slainForever='cannot be revived, even with a wish or a miracle'),
    'Star': dict(inherentBonus=2, oneAbility=True, indivisible=True),
    'Sun': dict(mediumWondrous='roll until a useful item is indicated', xpGain=50000),
    'Talons': dict(allMagicItemsGone='instantly and irrevocably'),
    'Throne': dict(diplomacyBonus=6, keep=True, placementDecidedWithinHours=1),
    'Vizier': dict(oneTimeWisdom=True, queryWithin='one year'),
    'The Void': dict(bodyFunctions=True, soulTrapped=True,
                     wishOrMiracleRevealsPlaneOnly=True, drawNoMore=True),
}
CARD_GUARDS = {
    'Balance': 'gains a negative level', 'Comet': 'single-handedly defeat',
    'Donjon': 'Draw no more cards', 'Euryale': 'only the fates card or a deity can remove',
    'The Fates': 'fabric of reality is unraveled and respun', 'Flames': 'within 1d20 days',
    'Fool': 'The payment of XP and the redraw are mandatory',
    'Gem': 'each piece worth 2,000 gp, the gems 1,000 gp value each',
    'Idiot': 'drain of 1d4+1 points of Intelligence',
    'Jester': 'The redraws are optional', 'Key': 'must be one usable by the character',
    'Knight': 'serves loyally until death', 'Moon': 'equal to the number received',
    'Rogue': 'totally alienated and forever after hostile',
    'Ruin': 'all nonmagical possessions of the drawer are lost',
    'Skull': 'slain forever and cannot be revived', 'Star': 'cannot be divided among two abilities',
    'Sun': 'Roll for a medium wondrous item until a useful item is indicated',
    'Talons': 'instantly and irrevocably gone', 'Throne': 'must be made within 1 hour',
    'Vizier': 'query or request must be made within one year',
    'The Void': 'A wish or a miracle does not bring the character back',
}


def _artifact(core, inventory, instance_id, artifact_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance')
    definition = core['inventory']['itemsById'].get(item['itemId'], {})
    if definition.get('artifactId') != artifact_id:
        raise ValueError(f'A {artifact_id} instance is required')
    return item, core['inventory']['artifactsById'][artifact_id]


def _new_attempt(inventory, attempt_id):
    if not isinstance(attempt_id, str) or not attempt_id \
            or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')


def _on_turn(encounter, actor_id, inventory=None, instance_id=None, *,
             remote_custody_confirmed=False):
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the actor\'s turn')
    if inventory is not None:
        # Encounter membership (2026-12-07 ruling): the initiative roster is
        # the membership; an item whose carrier sits outside it fails closed,
        # with the caller's remote-custody confirmation the only exception.
        require_encounter_custody(inventory, encounter, actor_id, instance_id,
                                  remote_custody_confirmed=remote_custody_confirmed)


def _record(inventory, attempt_id, receipt):
    inventory.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)


def _charges(inventory, instance_id):
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    charges = state.get('charges')
    if type(charges) is not int or charges < 0:
        raise ValueError('The instance needs a recorded charge count')
    return state, charges


def _equipped(core, inventory, actor_id, item_id):
    for key in inventory.get('equipmentByActorId', {}).get(actor_id, {}):
        if inventory['itemsByInstanceId'].get(key, {}).get('itemId') == item_id:
            return True
    return False


# --- deck of many things ---


def announce_deck_draws(core, inventory, instance_id, *, count):
    """The caller announces how many cards she will draw before she begins."""
    _artifact(core, inventory, instance_id, 'deck-of-many-things')
    if type(count) is not int or count < 1:
        raise ValueError('Announce at least one draw')
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    if state.get('deck'):
        raise ValueError('This deck\'s draws are already announced')
    state['deck'] = dict(announced=count, drawn=0, lastDrawSeconds=None,
                         discardedCardIds=[], mandatoryRedraw=False)
    return deepcopy(state['deck'])


def _deck_state(inventory, instance_id):
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    if not state.get('deck'):
        raise ValueError('Announce how many cards she will draw before she begins')
    return state['deck']


def draw_from_deck_of_many_things(core, inventory, instance_id, *, attempt_id, card_id,
                                  now_seconds, jester_election=False):
    """Draw one card: announced counts, the 1-hour window, replacement rules.

    Each card is replaced unless the fool or the jester is drawn; the jester
    may be elected for two additional draws; the fool's redraw is mandatory.
    The receipt carries the card's verbatim effect text and structured facts.
    """
    _new_attempt(inventory, attempt_id)
    _, record = _artifact(core, inventory, instance_id, 'deck-of-many-things')
    profile = record['profile']
    cards = profile['cardsById']
    if card_id not in cards:
        raise ValueError(f'Unknown card: {card_id!r}')
    if CARD_GUARDS[card_id] not in profile['effectsByCardId'][card_id]['text']:
        raise ValueError(f'{card_id} effect text changed')
    deck = _deck_state(inventory, instance_id)
    if deck['drawn'] >= deck['announced']:
        raise ValueError('No announced draws remain')
    if deck['lastDrawSeconds'] is not None and now_seconds - deck['lastDrawSeconds'] > _HOUR:
        raise ValueError('Cards must be drawn within 1 hour of each other')
    if card_id in deck['discardedCardIds']:
        raise ValueError(f'The {card_id} was discarded from this pack')
    deck['drawn'] += 1
    deck['lastDrawSeconds'] = now_seconds
    if card_id in ('Fool', 'Jester'):
        deck['discardedCardIds'].append(card_id)
    if card_id == 'Fool':
        deck['mandatoryRedraw'] = True
    elif card_id == 'Jester':
        deck['mandatoryRedraw'] = False
        if jester_election:
            deck['announced'] += 2
    else:
        deck['mandatoryRedraw'] = False
    receipt = dict(attemptId=attempt_id, cardId=card_id, card=cards[card_id],
                   effect=profile['effectsByCardId'][card_id],
                   facts=deepcopy(CARD_FACTS[card_id]),
                   drawnOfAnnounced=deck['drawn'], deck=deepcopy(deck), status='drawn')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def force_remaining_cards(core, inventory, instance_id, *, attempt_id, card_ids):
    """The cards flip out of the deck on their own when the draw is refused."""
    _new_attempt(inventory, attempt_id)
    _artifact(core, inventory, instance_id, 'deck-of-many-things')
    deck = _deck_state(inventory, instance_id)
    remaining = deck['announced'] - deck['drawn']
    if len(tuple(card_ids)) != remaining:
        raise ValueError(f'Flip out the {remaining} remaining cards, in order')
    receipts = []
    for card_id in card_ids:
        inventory, receipt = draw_from_deck_of_many_things(
            core, inventory, instance_id, attempt_id=f'{attempt_id}:{card_id}',
            card_id=card_id, now_seconds=deck['lastDrawSeconds'] or 0)
        receipts.append(receipt)
    receipt = dict(attemptId=attempt_id, forced=True,
                   cardsFlippedOut=[entry['cardId'] for entry in receipts],
                   receipts=receipts, status='forced')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


# --- staff of the magi ---


def activate_staff_power(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                         attempt_id, power, confirmed_action='standard'):
    """Activate one listed power at its charge cost; insufficient charges refuse."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'staff-of-the-magi')
    profile = record['profile']
    costs = profile['powersByChargeCost']
    cost = next((int(level) for level in ('0', '1', '2')
                 if any(entry['power'] == power for entry in costs[level])), None)
    if cost is None:
        raise ValueError('Not a listed staff power')
    state, charges = _charges(inventory, instance_id)
    if charges < cost:
        raise ValueError(f'The staff has {charges} charges; this power drains {cost}')
    spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['charges'] = charges - cost
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   power=power, chargeCost=cost, chargesRemaining=charges - cost,
                   spellResistance=profile['spellResistance'], status='activated')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def retributive_explosion(profile, charges, roll_percent):
    """The strike's damage bands and the breaker's d% outcome (shared shape)."""
    if type(roll_percent) is not int or not 1 <= roll_percent <= 100:
        raise ValueError('Roll d% (1-100) for the breaker\'s fate')
    strike = profile['retributiveStrike']
    return dict(spreadFt=strike['spreadFt'],
                damageByDistance=[dict(band=band,
                                       hitPointsDamage=charges * band['multiplier'])
                                  for band in strike['damageByDistance']],
                save=dict(strike['save']),
                breaker=dict(strike['breaker'], roll=roll_percent,
                             outcome='travels to another plane' if roll_percent <= 50
                             else 'destroyed by the explosive release'))


def absorb_spell_levels(core, inventory, instance_id, *, attempt_id, spell_levels,
                        breaker_roll_percent):
    """Willingly lowered SR: the staff converts spell levels into charges.

    Past the 50-charge limit it explodes as if a retributive strike had been
    performed; the wielder is never told how many levels were absorbed.
    """
    _new_attempt(inventory, attempt_id)
    _, record = _artifact(core, inventory, instance_id, 'staff-of-the-magi')
    profile = record['profile']
    if type(spell_levels) is not int or spell_levels < 1:
        raise ValueError('Provide the spell levels absorbed (a positive integer)')
    if type(breaker_roll_percent) is not int or not 1 <= breaker_roll_percent <= 100:
        raise ValueError('Roll d% for the exploding staff\'s plane-travel chance')
    state, charges = _charges(inventory, instance_id)
    absorbed = charges + spell_levels
    if absorbed > profile['absorption']['chargeLimit']:
        updated = deepcopy(inventory)
        receipt = dict(attemptId=attempt_id, spellLevelsAbsorbed=spell_levels,
                       wielderNotToldSpellLevelsAbsorbed=True, chargeLimitExceeded=True,
                       explosion=retributive_explosion(profile, absorbed, breaker_roll_percent),
                       status='exploded')
        del updated['itemsByInstanceId'][instance_id]
        _record(updated, attempt_id, receipt)
        return updated, receipt
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['charges'] = absorbed
    receipt = dict(attemptId=attempt_id, spellLevelsAbsorbed=spell_levels,
                   wielderNotToldSpellLevelsAbsorbed=True, chargesRecorded=absorbed,
                   status='absorbed')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def retributive_strike(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                       attempt_id, roll_percent, reflex_save_succeeded):
    """Break the staff on purpose; all charges release in the 30-foot spread."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'staff-of-the-magi')
    profile = record['profile']
    if type(reflex_save_succeeded) is not bool:
        raise ValueError('Roll the DC 17 Reflex save and confirm the outcome')
    state, charges = _charges(inventory, instance_id)
    spend_action(encounter, 'standard')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['charges'] = 0
    updated['itemsByInstanceId'][instance_id]['state']['broken'] = True
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   charges=charges, reflexSaveHalf=reflex_save_succeeded,
                   explosion=retributive_explosion(profile, charges, roll_percent),
                   status='broken')
    _record(updated, attempt_id, receipt)
    return updated, receipt


# --- hammer of thunderbolts ---


def wield_hammer_of_thunderbolts(core, inventory, actor_id, instance_id, *,
                                 attempt_id, knows_identity):
    """The full effect needs belt, gauntlets, and knowing the hammer's identity."""
    _new_attempt(inventory, attempt_id)
    _, record = _artifact(core, inventory, instance_id, 'hammer-of-thunderbolts')
    profile = record['profile']
    belt = next((item_id for item_id in BELT_IDS
                 if _equipped(core, inventory, actor_id, item_id)), None)
    gauntlets = _equipped(core, inventory, actor_id, GAUNTLET_ID)
    missing = []
    if belt is None:
        missing.append('a belt of giant Strength (waist)')
    if not gauntlets:
        missing.append('gauntlets of ogre power (hands)')
    if not knows_identity:
        missing.append('knowing the hammer is a hammer of thunderbolts (not just a +3 warhammer)')
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   beltItemId=belt, gauntletsEquipped=gauntlets, knowsIdentity=knows_identity,
                   base=dict(profile['weapon']), fullEffectActive=not missing)
    if missing:
        receipt['missingForFullEffect'] = missing
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def strike_giant_with_hammer(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                             attempt_id, full_effect_active, fortitude_save_succeeded):
    """A scored hit on a giant kills unless the Fort 20 save negates the death."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'hammer-of-thunderbolts')
    profile = record['profile']
    if not full_effect_active:
        raise ValueError('The death effect needs the hammer used to full effect')
    if type(fortitude_save_succeeded) is not bool:
        raise ValueError('Roll the giant\'s Fortitude save (DC 20) and confirm the outcome')
    spend_action(encounter, 'standard')
    giant_hit = profile['fullEffect']['giantHit']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   giantHit=dict(giant_hit, deathEffectNegated=fortitude_save_succeeded,
                                 outcome='alive — the damage still applies'
                                 if fortitude_save_succeeded else 'dead',
                                 damageAppliesRegardless=True),
                   status='struck')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def hurl_hammer_of_thunderbolts(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                                attempt_id, attack_succeeded, fortitude_save_succeeded):
    """On a successful hurl the thunderclap stuns everything within 90 feet."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'hammer-of-thunderbolts')
    profile = record['profile']
    if not attack_succeeded:
        raise ValueError('The thunderclap follows a successful attack')
    if type(fortitude_save_succeeded) is not bool:
        raise ValueError('Roll the DC 15 Fortitude saves and confirm the outcomes')
    spend_action(encounter, 'standard')
    stun = profile['hurled']['thunderclapStuns']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   thunderclap=dict(stun, saved=fortitude_save_succeeded,
                                    outcome='stunned for 1 round' if not fortitude_save_succeeded
                                    else 'unaffected'),
                   rangeIncrementFt=profile['weapon']['rangeIncrementFt'], status='hurled')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


# --- book of infinite spells ---


def prepare_book_of_infinite_spells(core, inventory, instance_id, *, page_natures):
    """The caller rolls 1d8+22 pages and each page's arcane/divine nature."""
    _artifact(core, inventory, instance_id, 'book-of-infinite-spells')
    if not page_natures or any(nature not in ('arcane', 'divine') for nature in page_natures):
        raise ValueError('Provide each page\'s nature: arcane or divine')
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    if state.get('pages'):
        raise ValueError('This book\'s pages are already inscribed')
    state['pages'] = list(page_natures)
    state['pageIndex'] = 1
    state['castsByDayId'] = {}
    return dict(pages=len(page_natures), currentPageNature=page_natures[0])


TURN_CONDITION_PREFIX = {
    'own-class': 'Caster employing a spell usable',
    'not-own-class': 'Caster employing a spell not usable',
    'nonspellcaster-divine': 'Nonspellcaster employing divine',
    'nonspellcaster-arcane': 'Nonspellcaster employing arcane',
}


def cast_from_book_of_infinite_spells(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                                      attempt_id, day_id, spell_on_class_list,
                                      caster_condition, page_turn_roll_percent,
                                      confirmed_action='standard'):
    """Cast the spell the book is opened to; the page may magically turn.

    One cast per day, four if the spell is on the character's class spell
    list; the page-turn chance follows the caster condition table; when the
    last page is turned the book vanishes.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'book-of-infinite-spells')
    profile = record['profile']
    if caster_condition not in TURN_CONDITION_PREFIX:
        raise ValueError('Name the caster condition from the page-turn table')
    if (caster_condition == 'own-class') != bool(spell_on_class_list):
        raise ValueError('own-class must match whether the spell is on the character\'s class '
                         'spell list')
    if type(page_turn_roll_percent) is not int or not 1 <= page_turn_roll_percent <= 100:
        raise ValueError('Roll d% for the page turn')
    spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    state = updated['itemsByInstanceId'][instance_id]['state']
    pages = state.get('pages')
    if not pages:
        raise ValueError('Inscribe the book\'s pages first')
    if state['pageIndex'] > len(pages):
        raise ValueError('The book has already vanished')
    cap = profile['use']['castsPerDayIfOnClassSpellList'] if spell_on_class_list \
        else profile['use']['castsPerDay']
    used = state['castsByDayId'].get(day_id, 0)
    if used >= cap:
        raise ValueError(f'No casts remaining today (cap {cap})')
    state['castsByDayId'][day_id] = used + 1
    chance = next(row['percent'] for row in profile['pageTurnChanceByCondition']
                  if row['condition'].startswith(TURN_CONDITION_PREFIX[caster_condition]))
    turned = page_turn_roll_percent <= chance
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   dayId=day_id, castsUsedToday=used + 1, castsPerDayCap=cap,
                   currentPageIndex=state['pageIndex'],
                   currentPageNature=pages[state['pageIndex'] - 1],
                   spellOnClassList=spell_on_class_list,
                   pageTurn=dict(chancePercent=chance, roll=page_turn_roll_percent,
                                 turned=turned),
                   scrollEquivalence=profile['scrollEquivalence'])
    if turned:
        state['pageIndex'] += 1
        if state['pageIndex'] > len(pages):
            receipt['bookVanished'] = True
            del updated['itemsByInstanceId'][instance_id]
        else:
            receipt['nextPageNature'] = pages[state['pageIndex'] - 1]
    _record(updated, attempt_id, receipt)
    return updated, receipt


# --- talismans of pure good and ultimate evil ---


def _crack_talisman(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance')
    definition = core['inventory']['itemsById'].get(item['itemId'], {})
    artifact_id = definition.get('artifactId')
    if artifact_id in ('talisman-of-pure-good', 'talisman-of-ultimate-evil'):
        return _artifact(core, inventory, instance_id, artifact_id)
    raise ValueError('A talisman of pure good or ultimate evil instance is required')


def open_flaming_crack(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                       attempt_id, wielder_pure, target_on_solid_ground,
                       target_save_succeeded=None, confirmed_action='standard'):
    """The crack opens at the opposed divine spellcaster's feet; charges drain."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _crack_talisman(core, inventory, instance_id)
    attack = record['profile']['attack']
    wielder_kind, victim_kind = (('good', 'evil') if record['id'] == 'talisman-of-pure-good'
                                 else ('evil', 'good'))
    if not target_on_solid_ground:
        raise ValueError('The target must be standing on solid ground for this item to function')
    state, charges = _charges(inventory, instance_id)
    if charges == 0:
        raise ValueError('The talisman has no charges left')
    if charges > attack['charges']:
        raise ValueError('The talisman has more recorded charges than the prose grants')
    if not wielder_pure:
        if type(target_save_succeeded) is not bool:
            raise ValueError(f'The impure wielder grants the victim its DC '
                             f'{attack["victimsSave"]["dc"]} Reflex save — roll and confirm')
    elif target_save_succeeded is not None:
        raise ValueError('The pure wielder grants no saving throw')
    spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['charges'] = charges - 1
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   wielderKind=f'{wielder_kind} divine spellcaster',
                   targetKind=f'{victim_kind} divine spellcaster', wielderPure=wielder_pure,
                   victimsSave=dict(attack['victimsSave'], granted=not wielder_pure,
                                    succeeded=target_save_succeeded),
                   effect=attack['effect'], targetMustBeOnSolidGround=True,
                   chargesRemaining=charges - 1, status='crack-opened')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def touch_talisman(core, inventory, actor_id, instance_id, *, attempt_id, toucher_kind):
    """Neutral divine spellcasters take 6d6; the opposed kind takes 8d6."""
    _new_attempt(inventory, attempt_id)
    _, record = _crack_talisman(core, inventory, instance_id)
    touch = record['profile']['touchByOtherDivineSpellcasters']
    if toucher_kind not in ('neutral', 'evil', 'good'):
        raise ValueError('Name the touching divine spellcaster\'s alignment kind')
    damage = touch.get(toucher_kind)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   toucherKind=toucher_kind, damage=damage, affected=damage is not None,
                   status='touched')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


# --- talisman of reluctant wishes ---


def touch_talisman_of_reluctant_wishes(core, inventory, actor_id, instance_id, *,
                                       attempt_id, check_die, charisma_modifier,
                                       charisma_score):
    """The DC 15 Charisma check picks the reaction; a natural 20 binds it."""
    _new_attempt(inventory, attempt_id)
    _, record = _artifact(core, inventory, instance_id, 'talisman-of-reluctant-wishes')
    profile = record['profile']
    if type(check_die) is not int or not 1 <= check_die <= 20:
        raise ValueError('Roll the Charisma check\'s d20')
    if type(charisma_score) is not int or charisma_score < 1:
        raise ValueError('Provide the character\'s Charisma score')
    total = check_die + charisma_modifier
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    if state.get('touch'):
        raise ValueError('This talisman has already reacted to a touch')
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   check=dict(kind='Charisma', dc=15, die=check_die, total=total))
    if check_die == 20:
        state['touch'] = 'natural-20'
        state['stuckMonths'] = charisma_score
        state['wishesOwed'] = charisma_score // 6
        receipt.update(natural20=deepcopy(profile['natural20']),
                       stuckMonths=charisma_score, wishesOwed=charisma_score // 6,
                       status='bound-to-wielder')
    elif total < 15:
        state['touch'] = 'failed'
        receipt.update(failedCheck=deepcopy(profile['failedCheck']),
                       status='acts-as-stone-of-weight')
    else:
        state['touch'] = 'succeeded'
        receipt.update(succeededCheck=deepcopy(profile['succeededCheck']),
                       status='stays-with-wielder')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def discard_failed_talisman_of_reluctant_wishes(core, inventory, instance_id, *, attempt_id):
    """Discarding or destroying a failed talisman: 5d6 damage, then it goes."""
    _new_attempt(inventory, attempt_id)
    _artifact(core, inventory, instance_id, 'talisman-of-reluctant-wishes')
    if inventory['itemsByInstanceId'][instance_id].get('state', {}).get('touch') != 'failed':
        raise ValueError('Only the failed check leaves the talisman discardable with harm')
    updated = deepcopy(inventory)
    del updated['itemsByInstanceId'][instance_id]
    receipt = dict(attemptId=attempt_id, damage='5d6', talismanDisappears=True,
                   status='discarded')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def wish_upon_talisman_of_reluctant_wishes(core, inventory, instance_id, *, attempt_id):
    """A wish uses the talisman up (success band) or draws down the owed wishes."""
    _new_attempt(inventory, attempt_id)
    _artifact(core, inventory, instance_id, 'talisman-of-reluctant-wishes')
    state = inventory['itemsByInstanceId'][instance_id].get('state', {})
    mode = state.get('touch')
    if mode not in ('succeeded', 'natural-20'):
        raise ValueError('A wish resolves only a succeeded or natural-20 touch')
    updated = deepcopy(inventory)
    if mode == 'succeeded':
        del updated['itemsByInstanceId'][instance_id]
        receipt = dict(attemptId=attempt_id, talismanDisappears=True,
                       leavesBehind='a 10,000 gp diamond', status='used-up')
    else:
        if state.get('wishesOwed', 0) < 1:
            raise ValueError('The talisman owes no further wishes')
        state['wishesOwed'] -= 1
        receipt = dict(attemptId=attempt_id, wishesOwedRemaining=state['wishesOwed'],
                       stuckMonthsRemaining=state['stuckMonths'], status='wish-granted')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def expire_talisman_of_reluctant_wishes(core, inventory, instance_id, *, attempt_id):
    """Its time expired, the talisman disappears, leaving a 10,000 gp diamond."""
    _new_attempt(inventory, attempt_id)
    _artifact(core, inventory, instance_id, 'talisman-of-reluctant-wishes')
    if inventory['itemsByInstanceId'][instance_id].get('state', {}).get('touch') \
            not in ('succeeded', 'natural-20'):
        raise ValueError('Only a bound talisman expires (a failed one is discarded)')
    updated = deepcopy(inventory)
    del updated['itemsByInstanceId'][instance_id]
    receipt = dict(attemptId=attempt_id, leavesBehind='a 10,000 gp diamond', status='expired')
    _record(updated, attempt_id, receipt)
    return updated, receipt


# --- orbs of dragonkind ---


def attune_orb_of_dragonkind(core, inventory, instance_id, *, variety):
    """Each Orb is keyed to one of the ten chromatic/metallic varieties."""
    _, record = _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    profile = record['profile']
    if variety not in ORB_VARIETIES:
        raise ValueError(f'The variety must be one of {", ".join(ORB_VARIETIES)}')
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    if state.get('variety'):
        raise ValueError('This Orb is already keyed to a variety')
    state['variety'] = variety
    state['breathUsesByDayId'] = {}
    state['borrowedPowerByDayId'] = {}
    return dict(variety=variety,
                individualPower=profile['individualPowers']['byOrb'][variety]['text'])


def _orb_state(inventory, instance_id):
    state = inventory['itemsByInstanceId'][instance_id].get('state', {})
    if not state.get('variety'):
        raise ValueError('Attune the Orb to its dragon variety first')
    return state


def dominate_dragon_with_orb(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                             attempt_id, dragon_variety, dragon_save_succeeded,
                             confirmed_action='standard'):
    """Dominate dragons of the keyed variety within 500 feet (Will DC 25)."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    profile = record['profile']
    state = _orb_state(inventory, instance_id)
    if dragon_variety != state['variety']:
        raise ValueError(f'This Orb dominates {state["variety"]} dragons only')
    if type(dragon_save_succeeded) is not bool:
        raise ValueError('Roll the dragon\'s Will save (DC 25) and confirm the outcome')
    spend_action(encounter, confirmed_action)
    dominate = profile['dominate']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   variety=state['variety'], withinFt=dominate['withinFt'],
                   asSpell=dominate['asSpell'],
                   save=dict(dominate['save'], succeeded=dragon_save_succeeded),
                   spellResistanceNotUseful=True, dragonEnmityForever=True,
                   status='dominated' if not dragon_save_succeeded else 'resisted')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def use_orb_breath_weapon(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                          attempt_id, day_id, confirmed_action='standard'):
    """Three uses per day of the keyed dragon's breath weapon."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    state = _orb_state(inventory, instance_id)
    used = state['breathUsesByDayId'].get(day_id, 0)
    if used >= 3:
        raise ValueError('No breath weapon uses remaining today (3/day)')
    spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['breathUsesByDayId'][day_id] = used + 1
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   variety=state['variety'], usesUsedToday=used + 1,
                   immunityNote='the wielder is immune to the keyed dragon\'s breath weapon — '
                                'but only the breath weapon', status='breath-used')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def invoke_orb_power(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                     attempt_id, confirmed_action='standard'):
    """The keyed Orb's individual power: once per round at 10th caster level."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    profile = record['profile']
    state = _orb_state(inventory, instance_id)
    spend_action(encounter, confirmed_action)
    power = profile['individualPowers']['byOrb'][state['variety']]
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   variety=state['variety'], power=power['text'], oncePerRound=True,
                   casterLevel=10, status='invoked')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


def borrow_orb_power(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                     attempt_id, borrowed_variety, day_id,
                     confirmed_action='standard'):
    """The gold Orb borrows another Orb's power — one borrowed power per day."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    profile = record['profile']
    state = _orb_state(inventory, instance_id)
    if state['variety'] != 'gold':
        raise ValueError('Only the gold Orb can call upon another Orb\'s power')
    if borrowed_variety not in ORB_VARIETIES or borrowed_variety == 'gold':
        raise ValueError('Name the keyed variety whose power is borrowed')
    if state['borrowedPowerByDayId'].get(day_id):
        raise ValueError('The gold Orb borrows an individual power once per day')
    spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['borrowedPowerByDayId'][day_id] = True
    gold = profile['individualPowers']['goldOrb']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   borrowedVariety=borrowed_variety,
                   borrowedPower=profile['individualPowers']['byOrb'][borrowed_variety]['text'],
                   canCallUpon=gold['canCallUpon'], individualPowerOncePerDay=True,
                   status='borrowed')
    _record(updated, attempt_id, receipt)
    return updated, receipt


def dominate_orb_possessor(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                           attempt_id, possessor_save_succeeded,
                           confirmed_action='standard'):
    """The gold Orb dominates another Orb's possessor within 1 mile (Will 23)."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'orbs-of-dragonkind')
    profile = record['profile']
    state = _orb_state(inventory, instance_id)
    if state['variety'] != 'gold':
        raise ValueError('Only the gold Orb dominates other Orb possessors')
    if type(possessor_save_succeeded) is not bool:
        raise ValueError('Roll the possessor\'s Will save (DC 23) and confirm the outcome')
    spend_action(encounter, confirmed_action)
    gold = profile['individualPowers']['goldOrb']['dominateOtherPossessors']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   within=gold['within'],
                   save=dict(gold['save'], succeeded=possessor_save_succeeded),
                   status='dominated' if not possessor_save_succeeded else 'resisted')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


# --- the saint's mace and the Shadowstaff (the two with no engine machine) ---


def project_searing_light(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                          attempt_id, confirmed_action='standard'):
    """The saint's mace projects searing light at will, at caster level 20th."""
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _artifact(core, inventory, instance_id, 'saints-mace')
    spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   asSpell='searing light', atWill=True, casterLevel=20,
                   projectedFrom='the mace',
                   worldResolution='caller-side searing light',
                   status='projected')
    _record(inventory, attempt_id, receipt)
    return inventory, receipt


_SHADOW_DAILY_LIMITS = {'Summon Shadows': 3, 'Shadow Form': 3, 'Shadow Bolt': 3}


def _shadow_power_state(inventory, instance_id, power_id):
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    by_power = state.setdefault('shadowUsesByDayIdByPower', {})
    by_power.setdefault(power_id, {})
    return by_power[power_id]


def use_shadowstaff_power(core, inventory, encounter, actor_id, instance_id, *, remote_custody_confirmed=False,
                          attempt_id, power_id, day_id, now_seconds=None,
                          confirmed_action='standard'):
    """The Shadowstaff's pooled powers: three per day, the nightshade monthly.

    The shadow form, the shadow bolt, and the shadow summons each run on a
    three-per-day ledger; the nightcrawler nightshade summons once per
    month (the campaign's 30-day months). The summons' dice and the bolt's
    attack stay caller-side.
    """
    _new_attempt(inventory, attempt_id)
    _on_turn(encounter, actor_id, inventory, instance_id, remote_custody_confirmed=remote_custody_confirmed)
    _, record = _artifact(core, inventory, instance_id, 'shadowstaff')
    profile = record['profile']
    if power_id not in ('Summon Shadows', 'Summon Nightshade', 'Shadow Form',
                        'Shadow Bolt'):
        raise ValueError('Choose one of the Shadowstaff\'s four powers')
    if power_id in _SHADOW_DAILY_LIMITS:
        used = _shadow_power_state(inventory, instance_id, power_id).get(day_id, 0)
        limit = _SHADOW_DAILY_LIMITS[power_id]
        if used >= limit:
            raise ValueError(f'{power_id} is spent today ({limit} per day)')
    updated = deepcopy(inventory)
    if power_id == 'Summon Nightshade':
        if now_seconds is None:
            raise ValueError('The monthly nightshade needs the campaign seconds')
        month_id = now_seconds // (30 * 24 * 3600)
        months = updated['itemsByInstanceId'][instance_id]['state'].setdefault(
            'nightshadeMonthsUsed', {})
        if months.get(month_id):
            raise ValueError('The nightcrawler nightshade is summoned once per '
                             'month')
        months[month_id] = True
    else:
        power_state = updated['itemsByInstanceId'][instance_id]['state'][
            'shadowUsesByDayIdByPower']
        power_state[power_id][day_id] = power_state[power_id].get(day_id, 0) + 1
    spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   powerId=power_id, powerText=profile['powers'][power_id]['text'],
                   status='invoked')
    if power_id == 'Summon Shadows':
        receipt.update(callerDice='2d4', asSpell='summon monster V', casterLevel=20,
                       shadowsImmuneToTurning=True,
                       worldResolution='caller-side summons')
    elif power_id == 'Summon Nightshade':
        receipt.update(summons='a nightcrawler nightshade', asSpell='summon monster IX',
                       casterLevel=20, oncePerMonth=True,
                       worldResolution='caller-side summons')
    elif power_id == 'Shadow Form':
        receipt.update(becomes='a living shadow',
                       movementAs='the gaseous form spell',
                       worldResolution='caller-side form')
    else:
        receipt.update(ray=True, damage='10d6', damageKind='cold', rangeFt=100,
                       worldResolution='caller-side ray attack')
    _record(updated, attempt_id, receipt)
    return updated, receipt
