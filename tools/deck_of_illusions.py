"""The deck of illusions: thrown cards become major-image creatures.

Canon (WONDROUS ITEMS.txt): a full deck has thirty-four cards; a card
drawn at random and thrown to the ground forms a major image of the
table's creature; the figment lasts until dispelled, cannot move more
than 30 feet from where the card landed, otherwise moves and acts as if
real, and obeys the character who drew the card; when the illusion is
dispelled the card becomes blank and cannot be used again; picking the
card up dispels the illusion instantly. The machine types the draw
transaction (the card leaves the ready pool and goes in play with its
recorded facts) and the blanking transaction (the dispel or pickup that
consumes the card); the figment itself stays caller-side. The 34-card
table rides the profile verbatim from WONDROUS ITEMS.txt.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action

_CARD_ACTIONS = ('standard', 'move', 'full-round', 'free')


def draw_card(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
              card_id, confirmed_action):
    """Draw and throw one card; the figment's facts ride the receipt."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the drawing actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('deckProfile')
    if not profile:
        raise ValueError('A supported illusion deck is required')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The deck must be carried by the drawing actor')
    if confirmed_action not in _CARD_ACTIONS:
        raise ValueError('Confirm the action spent throwing the card')
    cards = item['state'].get('cardStates')
    if cards is None:
        cards = {card_id: 'ready' for card_id in profile['cardsById']}
    card = profile['cardsById'].get(card_id)
    if card is None:
        raise ValueError('Choose a card this deck names; known cards are: '
                         f'{sorted(profile["cardsById"])}')
    if cards.get(card_id) == 'blank':
        raise ValueError('The card is blank and cannot be used again')
    if cards.get(card_id) == 'in-play':
        raise ValueError('That card\'s illusion is already in play')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    cards[card_id] = 'in-play'
    updated['itemsByInstanceId'][instance_id].setdefault('state', {})['cardStates'] = cards
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   cardId=card_id, playingCard=card['playingCard'],
                   tarotCard=card['tarotCard'], creature=card['creature'],
                   asSpell='major-image',
                   obedience='At all times it obeys the desires of the character '
                             'who drew the card',
                   leash=dict(radiusFt=30,
                              text='The illusory creature cannot move more than '
                                   '30 feet away from where the card landed'),
                   blankedWhen='the illusion is dispelled, or the card is picked up '
                               '(dispelling the illusion automatically and instantly)',
                   worldResolution='caller-side figment',
                   status='thrown')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt


def blank_card(core, inventory, instance_id, *, card_id, cause):
    """Record the dispel or pickup that blanks an in-play card."""
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    if not definition.get('deckProfile'):
        raise ValueError('A supported illusion deck is required')
    if not isinstance(cause, str) or not cause:
        raise ValueError('Record the cause (dispelled, or picked up)')
    cards = item['state'].get('cardStates') or {}
    if cards.get(card_id) != 'in-play':
        raise ValueError('Blank a card whose illusion is in play')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['cardStates'][card_id] = 'blank'
    return updated, dict(cardId=card_id, cause=cause, status='blank')
