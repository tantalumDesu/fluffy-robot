"""The deck of many things: announced draws and the twenty-two plaques.

Canon (INTELLIGENT & ARTIFACTS.txt): a character who wishes to draw must
announce how many cards she will draw before she begins; the cards must
be drawn within 1 hour of each other; she can never draw more than she
announced; if she does not willingly draw her allotment (or is prevented)
the cards flip out of the deck on their own. Each drawn card is replaced
— the same card can come up twice — except the jester and the fool, which
are discarded from the pack. Drawing the jester lets the possessor elect
two additional cards; the fool's effect forces another draw. The magic of
each card bestows itself upon the drawer the moment it leaves the pack;
the effects themselves resolve caller-side from the table's verbatim
rows. The machine owns the announced allotment, the one-hour window, the
discards, and the draw ledger.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action

_DRAW_WINDOW_SECONDS = 3600


def _deck(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('deckProfile')
    if not profile:
        raise ValueError('A supported deck of many things is required')
    return item, definition, profile


def announce_draw(core, inventory, instance_id, *, count):
    """Announce the allotment before the first card leaves the pack."""
    item, definition, profile = _deck(core, inventory, instance_id)
    if type(count) is not int or count < 1:
        raise ValueError('Announce at least one card')
    state = item.get('state') or {}
    if state.get('announced'):
        raise ValueError('The allotment is already announced for this deck')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})[
        'announced'] = dict(count=count, remaining=count, extraDraws=0)
    receipt = dict(announced=count, remaining=count,
                   windowText='cards must be drawn within 1 hour of each other',
                   unwillingNote='if the character does not willingly draw her '
                                 'allotted number (or is prevented), the cards '
                                 'flip out of the deck on their own',
                   status='announced')
    return updated, receipt


def draw_card(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
              plaque_id, now_seconds, confirmed_action='standard',
              caller_provokes=True, elect_jester_extras=False):
    """Draw one plaque; its magic bestows itself and the effect adjudicates caller-side."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the drawer’s turn')
    item, definition, profile = _deck(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'free', 'move', 'full-round'):
        raise ValueError('Confirm the action spent drawing')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation from the item prose')
    state = item.get('state') or {}
    announced = state.get('announced')
    if not announced:
        raise ValueError('Announce the number of cards before drawing')
    draws = state.get('draws') or []
    discarded = state.get('discarded') or []
    if announced['remaining'] <= 0:
        raise ValueError('The announced allotment is spent')
    if draws:
        if now_seconds - draws[-1]['nowSeconds'] > _DRAW_WINDOW_SECONDS:
            raise ValueError('The cards must be drawn within 1 hour of each other')
    cards = profile['cardsById']
    if plaque_id not in cards:
        raise ValueError('Choose one of the deck’s twenty-two plaques')
    if plaque_id in discarded:
        raise ValueError('That card was discarded from the pack (the jester '
                         'and the fool are not replaced)')
    card = cards[plaque_id]
    extra = 1 if plaque_id == 'Fool' else 0
    if elect_jester_extras:
        if not draws or draws[-1]['plaqueId'] != 'Jester':
            raise ValueError('Only drawing the jester elects two additional '
                             'cards')
        extra += 2
    remaining = announced['remaining'] - 1 + extra
    replaced = not card['discardedWhenDrawn']
    new_discards = list(discarded) + ([] if replaced else [plaque_id])
    updated = deepcopy(inventory)
    item_state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    new_draws = list(draws) + [dict(plaqueId=plaque_id, nowSeconds=now_seconds)]
    item_state['draws'] = new_draws
    item_state['discarded'] = new_discards
    item_state['announced'] = dict(announced, remaining=remaining,
                                   extraDraws=announced.get('extraDraws', 0) + extra)
    spent = spend_action(encounter, confirmed_action)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   plaqueId=plaque_id, tarotCard=card['tarotCard'],
                   playingCard=card['playingCard'],
                   summary=card['summary'],
                   effect=profile['effectsByCardId'][plaque_id],
                   replaced=replaced, discardedFromPack=not replaced,
                   drawsRemaining=remaining,
                   magicBestowsImmediately=True,
                   effectResolution='caller-side adjudication of the card’s '
                                    'full description',
                   status='drawn')
    if plaque_id == 'Fool':
        receipt['forcedAnotherDraw'] = True
        receipt['note'] = 'the fool’s effect forces another draw beyond the ' \
                          'announcement (+1 draw)'
    if plaque_id == 'Jester':
        receipt['jesterElection'] = ('the possessor may elect to draw two '
                                     'additional cards')
    return updated, spent, receipt
