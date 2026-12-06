"""Crafting-job transactions: start, work, abandon, complete.

The read-only composition and price previews stay in magic_item_creation; this
module owns the one confirmed crafting job a creator may hold. Canon: MAGIC
ITEM CREATION.txt — the character must spend the gold (magic supplies, half
the base price) and the XP (1/25 of the base price) at the beginning of
construction; creation requires one day per 1,000 gp of base price with a
minimum of one day; a character can work on only one item at a time and
starting a new item wastes all materials and XP spent on the under-construction
item; the weapon glow decision is binding, weapon-only, and affects neither
price nor time; prerequisite spell slots are expended as if cast during each
day of creation, with the armor recipe also paying components and spell XP the
weapon recipe subsumes (the asymmetry lives on the recipe and is the caller's
to honor). The engine never rounds fractional crafting quantities — a quote
with remainders is needs-review and refuses. Upgrade pricing has no local
source text, so upgrades are not offered here.

The XP ledger lives on character records, not in this state: the job takes the
creator's effective XP and character level, enforces the DMG no-delevel rule
(the payment may not drop the creator below the current level's minimum XP),
and records the debit and the post-debit XP for the caller to commit to the
character record. The mundane base instance is enchanted in place — completion
swaps that instance's itemId to the composed definition, preserving
instanceId, ownership, custody and state.
"""
from copy import deepcopy

from .magic_item_creation import preview_creation
from .composed_items import register_composed_definition


def _clock_seconds(now):
    if not isinstance(now, dict) or isinstance(now.get('gameSeconds'), bool) \
            or not isinstance(now.get('gameSeconds'), int):
        raise ValueError('Crafting jobs use the campaign clock (a dict with gameSeconds)')
    return now['gameSeconds']


def _active_job(state):
    return state.get('craftingJob')


def _quote_or_raise(preview, core):
    quote = preview.get('priceQuote')
    if quote is None or quote.get('status') == 'unavailable':
        raise ValueError(f"Composition is not quotable: {preview['blockerIds'] + preview['missingFactIds']}")
    if quote.get('status') == 'needs-review':
        raise ValueError(f'Resolve the quote before starting work: {quote["reasonIds"]}')
    if not (isinstance(quote.get('suppliesCp'), int) and isinstance(quote.get('xp'), int)
            and isinstance(quote.get('workDays'), int)):
        raise ValueError(f'Quote carries fractional crafting quantities: {quote["reasonIds"]}')
    return quote


def _creator_has_access(state, creator_id, instance_id, base_item_id):
    instance = state['itemsByInstanceId'].get(instance_id)
    if instance is None:
        raise ValueError('The base item instance does not exist')
    if instance['itemId'] != base_item_id:
        raise ValueError('The named instance is not the proposed base item')
    from .item_custody import _root
    root = _root(state['itemsByInstanceId'], instance_id)
    owner_ok = (root.get('actorId') == creator_id
                or (root.get('kind') == 'world'
                    and instance['currentOwnerId'] == creator_id
                    and (root.get('storedByActorId') == creator_id or root.get('droppedByActorId') == creator_id)))
    if not owner_ok:
        raise ValueError('The creator must hold the base item to enchant it')


def start_crafting_job(core, state, creator_id, *, now, base_instance_id, creator,
                       base_item_id, recipe_id, material_id=None, effect_ids=(),
                       base_facts=None, property_choices=None, glow=None,
                       creator_xp=None, creator_character_level=None):
    """Open the single allowed crafting job and spend supplies at start.

    Fails closed on an active job, an ineligible composition, an unquotable or
    fractional quote, an inaccessible base instance, an unpaid XP cost, or a
    purse that cannot cover the magic supplies. The glow decision is required
    for the weapon recipe (binding, weapon-only) and refused elsewhere.
    """
    if _active_job(state) is not None:
        raise ValueError('A character can work on only one item at a time; '
                         'finish or abandon the active job first')
    preview = preview_creation(core, base_item_id=base_item_id, recipe_id=recipe_id,
                               material_id=material_id, effect_ids=effect_ids, creator=creator,
                               acquisition='craft', base_facts=base_facts,
                               property_choices=property_choices)
    if preview['status'] != 'composition-eligible':
        raise ValueError(f"Composition is not eligible: {preview['blockerIds'] + preview['missingFactIds']}")
    quote = _quote_or_raise(preview, core)
    recipe = core['inventory']['magicItemCreation']['recipesById'][recipe_id]
    decisions = {decision['id'] for decision in recipe.get('creationDecisions', ())}
    if 'glow' in decisions:
        if glow not in (True, False):
            raise ValueError('Decide at creation whether the weapon glows; the decision is binding')
    elif glow is not None:
        raise ValueError('The glow decision applies only to weapons')
    xp_after_debit = None
    if quote['xp']:
        if creator_xp is None or creator_character_level is None:
            raise ValueError(f'Spend the {quote["xp"]} XP at the beginning of construction: '
                             "supply the creator's effective XP and character level")
        from .character_advancement import enforce_xp_payment
        xp_after_debit = enforce_xp_payment(core, creator_character_level, creator_xp,
                                            quote['xp'])
    _creator_has_access(state, creator_id, base_instance_id, base_item_id)
    supplies = quote['suppliesCp']
    balance = state['balancesCp'].get(creator_id, 0)
    if not isinstance(balance, int) or isinstance(balance, bool) or balance < supplies:
        raise ValueError(f'The purse cannot cover the {supplies} cp of magic supplies')
    out = deepcopy(state)
    from .item_custody import adjust_purse
    out = adjust_purse(core, out, creator_id, -supplies)
    out['craftingJob'] = dict(
        jobId=f'craft:{creator_id}:{_clock_seconds(now)}', creatorId=creator_id,
        startedAtSeconds=_clock_seconds(now), lastWorkedSeconds=_clock_seconds(now),
        baseInstanceId=base_instance_id,
        proposal=dict(preview['proposal'], glow=glow),
        quote=dict(marketPriceCp=quote['marketPriceCp'], suppliesCp=quote['suppliesCp'],
                   xp=quote['xp'], workDaysRequired=quote['workDays'],
                   workHoursPerDay=quote['workHoursPerDay']),
        daysWorked=0, status='in-progress',
        **({'xpDebit': quote['xp'], 'creatorXpAfterDebit': xp_after_debit}
           if xp_after_debit is not None else {}))
    return out


def _spells_involved(core, job):
    effects = core['inventory']['magicItemCreation']['effectsById']
    return any(effects.get(effect_id, {}).get('requiredSpellIds')
               for effect_id in job['proposal']['effectIds'])


def work_on_job(core, state, *, now, days, prerequisite_slots_expended=None):
    """Record confirmed days of work; each day expends prerequisite spell slots.

    The clock must move forward, days cannot exceed the remaining requirement,
    and a composition whose effects carry prerequisite spells requires the
    caller to confirm the daily slot expenditure.
    """
    job = _active_job(state)
    if job is None:
        raise ValueError('No active crafting job')
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ValueError('Work is recorded in whole days, at least one')
    seconds = _clock_seconds(now)
    if seconds < job['lastWorkedSeconds']:
        raise ValueError('The crafting clock cannot move backwards')
    remaining = job['quote']['workDaysRequired'] - job['daysWorked']
    if days > remaining:
        raise ValueError(f'Only {remaining} work days remain on this job')
    if _spells_involved(core, job) and prerequisite_slots_expended is not True:
        raise ValueError('Confirm the prerequisite spell slots expended for each day worked')
    out = deepcopy(state)
    job_out = out['craftingJob']
    job_out['daysWorked'] += days
    job_out['lastWorkedSeconds'] = seconds
    if job_out['daysWorked'] >= job_out['quote']['workDaysRequired']:
        job_out['status'] = 'work-complete'
    return out


def abandon_crafting_job(state):
    """Abandon the active job: all materials and XP spent are wasted."""
    job = _active_job(state)
    if job is None:
        raise ValueError('No active crafting job')
    out = deepcopy(state)
    wasted = dict(suppliesCp=job['quote']['suppliesCp'], xp=job['quote']['xp'])
    del out['craftingJob']
    return out, wasted


def complete_crafting_job(core, state, *, name=None, new_instance_id=None):
    """Compose the finished item in place of the mundane base instance.

    Registers the composed definition from the job's validated proposal, then
    swaps the base instance's itemId to it — instanceId, ownership, custody and
    instance state survive. Work must be complete; nothing is charged at
    completion because supplies and XP were spent at the start.
    """
    job = _active_job(state)
    if job is None:
        raise ValueError('No active crafting job')
    if job['status'] != 'work-complete':
        raise ValueError(f"The work is not done: {job['daysWorked']} of "
                         f"{job['quote']['workDaysRequired']} days")
    out, key = register_composed_definition(core, state, job['proposal'], name=name,
                                            glow=job['proposal'].get('glow'))
    out['composedItemsById'][key]['marketPriceCp'] = job['quote']['marketPriceCp']
    from .item_custody import replace_item_definition
    out = replace_item_definition(core, out, job['baseInstanceId'], key, access_confirmed=True)
    if new_instance_id is not None:
        raise ValueError('Completion enchants the base instance in place; a new instance '
                         'would duplicate the item')
    del out['craftingJob']
    return out, key
