"""The book of infinite spells: one-way pages and their daily castings.

Canon (INTELLIGENT & ARTIFACTS.txt): the book holds 1d8+22 pages (the
caller rolls the count and the major-scroll spell of each page); any
character of any class can use its spells, but a nonspellcaster carries
one negative level while possessing or using the book; pages turn one
way only, the book reopens to the page it was on, and turning the last
page makes the book vanish. The owner casts the opened page's spell once
per day — up to four times per day when the spell is on her class list —
treating each use as a scroll for casting time and spell failure. After
each cast there is a chance the page turns anyway: 10% for a spell usable
by the caster's own class and level, 20% for a spell not usable, 25% for
a nonspellcaster employing a divine spell, 30% for a nonspellcaster
employing an arcane one. Pages cannot be ripped out or copied; the owner
need not carry the book. The machine owns the page ledger and the daily
castings; the rolls and the actual spellcasting stay caller-side.
"""
from copy import deepcopy

try:
    from .game_time import spend_action
except ImportError:  # bare-import fallback
    from game_time import spend_action

_TURN_CHANCES = dict(ownClassSpell=10, otherClassSpell=20,
                     nonspellcasterDivine=25, nonspellcasterArcane=30)


def _book(core, inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError('Unknown item instance: ' + str(instance_id))
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('bookProfile')
    if not profile:
        raise ValueError('A supported book of infinite spells is required')
    return item, definition, profile


def materialize_book(core, inventory, instance_id, *, page_count, first_page):
    """Record the rolled 1d8+22 count and the first page the book opens to."""
    item, definition, profile = _book(core, inventory, instance_id)
    if type(page_count) is not int or not 23 <= page_count <= 30:
        raise ValueError('The page count is the rolled 1d8+22 (23–30)')
    state = item.get('state') or {}
    if state.get('pageCount'):
        raise ValueError('The book’s page count is already materialized')
    spell_id = first_page['spellId']
    tradition = first_page['tradition']
    if tradition not in ('arcane', 'divine'):
        raise ValueError('Each page is an arcane or a divine spell')
    class_usable = bool(first_page['classUsable'])
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id].setdefault('state', {}).update(
        pageCount=page_count,
        pages=[dict(index=0, spellId=spell_id, tradition=tradition,
                    classUsable=class_usable)])
    return updated, dict(pageCount=page_count, pages=1, vanished=False,
                         openedTo=dict(spellId=spell_id, tradition=tradition,
                                       classUsable=class_usable))


def turn_page(core, inventory, instance_id, *, spell_id, tradition,
              class_usable, caused_by_cast=False):
    """Advance the one-way page ledger; the last page vanishes the book."""
    item, definition, profile = _book(core, inventory, instance_id)
    if tradition not in ('arcane', 'divine'):
        raise ValueError('Each page is an arcane or a divine spell')
    if caused_by_cast is not True:
        raise ValueError('Pages turn only after a cast — record the cast that '
                         'turned it')
    state = item.get('state') or {}
    page_count = state.get('pageCount')
    if not page_count:
        raise ValueError('Materialize the rolled page count first')
    pages = state.get('pages') or []
    if state.get('vanished'):
        raise ValueError('The book has vanished')
    if len(pages) >= page_count:
        raise ValueError('The book holds no further pages')
    updated = deepcopy(inventory)
    item_state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    new_pages = list(pages) + [dict(index=len(pages), spellId=spell_id,
                                    tradition=tradition, classUsable=class_usable)]
    item_state['pages'] = new_pages
    receipt = dict(pageIndex=len(pages), spellId=spell_id, tradition=tradition,
                   classUsable=class_usable, pagesTurned=len(new_pages),
                   pageCount=page_count, reopenedToSamePage=True,
                   status='page-turned')
    if len(new_pages) >= page_count:
        item_state['vanished'] = True
        receipt['vanished'] = True
        receipt['status'] = 'book-vanished'
    return updated, receipt


def cast_open_page(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                   day_id, is_spellcaster, confirmed_action='standard',
                   caller_provokes=True):
    """Cast the opened page's spell; the daily budget keys on the class list."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the owner’s turn')
    item, definition, profile = _book(core, inventory, instance_id)
    if confirmed_action not in ('standard', 'full-round', 'move'):
        raise ValueError('Confirm the action spent casting as a scroll would')
    if caller_provokes is not True:
        raise ValueError('Confirm the provocation — scroll-casting provokes '
                         'from the item prose')
    state = item.get('state') or {}
    pages = state.get('pages') or []
    if state.get('vanished'):
        raise ValueError('The book has vanished')
    if not state.get('pageCount') or not pages:
        raise ValueError('The book holds no opened page to cast')
    page = pages[-1]
    on_class_list = bool(page['classUsable']) and is_spellcaster
    daily_cap = profile['onClassListCastsPerDay'] if on_class_list \
        else profile['castsPerDay']
    ledger = (state.get('castsByDay') or {}).get(str(day_id), 0)
    if ledger >= daily_cap:
        raise ValueError(f'The daily budget is spent ({daily_cap} casting'
                         f'{"s" if daily_cap != 1 else ""} today)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    item_state = updated['itemsByInstanceId'][instance_id].setdefault('state', {})
    item_state['castsByDay'] = dict(state.get('castsByDay') or {},
                                    **{str(day_id): ledger + 1})
    if not is_spellcaster:
        item_state['nonspellcasterNegativeLevel'] = True
    if on_class_list:
        chance = _TURN_CHANCES['ownClassSpell']
    else:
        chance = _TURN_CHANCES['otherClassSpell'] if is_spellcaster else \
            _TURN_CHANCES['nonspellcasterDivine' if page['tradition'] == 'divine'
                          else 'nonspellcasterArcane']
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   spellId=page['spellId'], tradition=page['tradition'],
                   onClassList=on_class_list, castsToday=ledger + 1,
                   castsPerDay=daily_cap, castAsScroll=True,
                   pageTurnChancePct=chance,
                   pageTurnNote='roll the chance caller-side; on a turn, call '
                                'turn_page with caused_by_cast=True',
                   negativeLevelWhilePossessed=None if is_spellcaster else
                   'one negative level while the book is possessed or used',
                   status='cast')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
