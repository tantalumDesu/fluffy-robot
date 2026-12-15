"""Item-creation job transactions: quote, start, work, abandon, complete.

This is the sibling of tools/crafting_jobs.py for the seven creation feats
that compose a whole item rather than enchanting a mundane base. Canon:
FEATS.txt (each feat's Benefit) and MAGIC ITEM CREATION.txt — supplies are
half the base price in gp and 1/25 of the base price in XP; creation needs
one day per 1,000 gp of base price with a minimum of one day; the gold and
XP are spent at the beginning; a character works on only one item at a
time and starting a new item wastes the under-construction job's
materials and XP; the caster works 8 hours each day and the days need not
be consecutive.

The potion, scroll, and wand base prices are formula-quoted from their
feats' verbatim formulas (spell level x caster level x 50/25/750 gp); the
rod, staff, ring, and wondrous prices are table-quoted
(creationPricingById), the wondrous tables carrying the market-vs-base
assumption the caller confirms at start. The work and abandon
transactions are the crafting-job module's own — one job, forward-only
clock, prerequisite slots confirmed, abandonment wastes the materials. A fractional days figure becomes
the whole-day ceiling plus the final day's remaining hours — the work is
measured in 8-hour days, the arithmetic is the prose's own, and the
caller confirms the partial final day at start (fail-closed, nothing
rounded silently). Completions materialize the catalog item into the
creator's possession; wands and staffs materialize with their 50 creation
charges (magicAccessoryTables.creationChargesByFamilyId). The mend path is
quote-only: the engine carries no broken-item state.
"""
from copy import deepcopy

if __package__:
    from .crafting_jobs import _active_job, _clock_seconds, work_on_job, abandon_crafting_job
else:
    from crafting_jobs import _active_job, _clock_seconds, work_on_job, abandon_crafting_job


def _spell_by_id(core, spell_id):
    spell = next((s for s in core['magic']['spells'] if s['id'] == spell_id), None)
    if spell is None:
        raise ValueError(f'Unknown spell: {spell_id}')
    return spell


def _spell_level(spell):
    """The spell's minimum class spell level (the wand and potion tables'
    prices are keyed to it — e.g. Bear's endurance, Cleric 2, prices as a
    2nd-level spell)."""
    levels = []
    for entry in spell['classSpellLevels']:
        match = entry.rsplit(' ', 1)
        try:
            levels.append(int(match[1]))
        except (IndexError, ValueError):
            raise ValueError(f'Spell level missing from class list: {entry}')
    if not levels:
        raise ValueError(f"The spell has no class spell level: {spell['id']}")
    return min(levels)


def _rule(core, feat_id):
    catalog = core['inventory']['magicItemCreation']['featsById']
    rule = catalog.get(feat_id)
    if rule is None:
        raise ValueError(f'Not a typed creation feat: {feat_id}')
    return rule


def _pricing(core, item_id):
    pricing = core['inventory']['magicItemCreation'].get('creationPricingById', {})
    if item_id not in pricing:
        raise ValueError(f'The item has no creation-price row: {item_id}')
    return pricing[item_id]


def _supplies_and_xp(base_price_cp):
    supplies, supplies_remainder = divmod(base_price_cp, 2)
    xp_cp, xp_remainder = divmod(base_price_cp, 25)
    if supplies_remainder or xp_remainder:
        return dict(suppliesCp=None, xp=None,
                    reasonIds=['fractional-crafting-quantity'])
    return dict(suppliesCp=supplies, xp=xp_cp // 100, reasonIds=[])


def _days(base_price_cp, *, minimum=1, hours_per_day=8, fixed_work_days=None):
    exact_days = base_price_cp / 100 / 1000
    whole, remainder = divmod(base_price_cp, 100 * 1000)
    days = max(minimum, whole + (1 if remainder else 0))
    final_day_hours = round(remainder / (100 * 1000) * hours_per_day, 2)
    if fixed_work_days is not None:
        # Fixed-time creations (potions: "they always take just one day to
        # brew" — MAGIC ITEM CREATION.txt) schedule their own day count and
        # never carry a partial final day.
        return dict(workDaysExact=exact_days, workDays=fixed_work_days, minimumDays=minimum,
                    finalDayHours=None, workHoursPerDay=hours_per_day)
    return dict(workDaysExact=exact_days, workDays=days, minimumDays=minimum,
                finalDayHours=final_day_hours if remainder and days > minimum else None,
                workHoursPerDay=hours_per_day)


def quote_creation(core, *, feat_id, item_id=None, spell_id=None, caster_level=None,
                   targets_creatures=None):
    """Quote one creation: base price, supplies, XP, days, and obligations.

    The potion, scroll, and wand formulas need the spell and the chosen
    caster level; the rod, staff, ring, and wondrous quotes join the item's
    table row. Nothing is charged and no eligibility is checked here — the
    start transaction owns the gates.
    """
    rule = _rule(core, feat_id)
    obligations = []
    if rule['priceMode'] == 'formula':
        if spell_id is None or caster_level is None:
            raise ValueError(f'{feat_id} quotes from the spell and the chosen '
                             f'caster level')
        spell = _spell_by_id(core, spell_id)
        level = _spell_level(spell)
        if feat_id == 'brew-potion':
            if targets_creatures is not True:
                raise ValueError('Confirm the spell targets one or more creatures '
                                 '(the Brew Potion prose)')
            if level > 3:
                raise ValueError(f'A potion carries a 3rd-level or lower spell '
                                 f'(the spell is {level}th)')
            base_price_gp = level * caster_level * rule['basePriceGpPerSpellLevelCasterLevel']
            item_id = _potion_item(core, spell_id)
        elif feat_id == 'scribe-scroll':
            base_price_gp = level * caster_level * rule['basePriceGpPerSpellLevelCasterLevel']
            item_id = _scroll_item(core, spell_id, level)
            profile = spell['componentProfile']
            if profile.get('material'):
                obligations.append('you must expend the material component when '
                                   f'scribing the scroll '
                                   f'({profile["material"]["itemText"][0]})')
            if 'XP' in profile['codes']:
                obligations.append('you must pay the spell\'s XP cost when scribing '
                                   'the scroll')
        elif feat_id == 'craft-wand':
            if level > 4:
                raise ValueError(f'A wand carries a 4th-level or lower spell '
                                 f'(the spell is {level}th)')
            base_price_gp = caster_level * level * rule['basePriceGpPerSpellLevelCasterLevel']
            item_id = _wand_item(core, spell_id, level)
            charges = core['inventory']['magicAccessoryTables']['creationChargesByFamilyId'][
                'wand']
            obligations.append(f'A newly created wand has {charges["charges"]} charges')
            profile = spell['componentProfile']
            if profile.get('material'):
                obligations.append('you must expend fifty copies of the material '
                                   f'component ({profile["material"]["itemText"][0]})')
            if 'XP' in profile['codes']:
                obligations.append('you must pay fifty times the spell\'s XP cost')
        if caster_level < 1:
            raise ValueError('The chosen caster level is at least 1st')
        base_price_cp = base_price_gp * 100
        pricing = None
    else:
        if item_id is None:
            raise ValueError(f'{feat_id} quotes from the item\'s table row')
        pricing = _pricing(core, item_id)
        if pricing['itemId'] != item_id:
            raise ValueError('The price row does not name the proposed item')
        base_price_cp = pricing['marketPriceCp']
        if feat_id == 'craft-staff':
            charges = core['inventory']['magicAccessoryTables']['creationChargesByFamilyId'][
                'staff']
            obligations.append(f'A newly created staff has {charges["charges"]} charges')
        if pricing.get('assumptionIds'):
            obligations.append('confirm that the market price equals the base '
                               'price for this item (items with a value '
                               'independent of their magical properties add item '
                               'cost to the market price — MAGIC ITEM '
                               'CREATION.txt)')
    costs = _supplies_and_xp(base_price_cp)
    # Potions are the one exception to the one-day-per-1,000-gp rule: they
    # always take just one day to brew (MAGIC ITEM CREATION.txt).
    days = _days(base_price_cp, fixed_work_days=1 if feat_id == 'brew-potion' else None)
    reason_ids = list(costs['reasonIds'])
    if days['finalDayHours'] and days['workDays'] > days['minimumDays']:
        reason_ids.append('partial-final-day')
    quote = dict(featId=feat_id, itemId=item_id, spellId=spell_id,
                 casterLevel=caster_level, basePriceCp=base_price_cp,
                 suppliesCp=costs['suppliesCp'], xp=costs['xp'],
                 reasonIds=reason_ids, workDays=days['workDays'],
                 workDaysExact=days['workDaysExact'],
                 finalDayHours=days['finalDayHours'],
                 workHoursPerDay=days['workHoursPerDay'],
                 obligations=obligations)
    if pricing is not None:
        quote['tablePriceSource'] = pricing['source']
        quote['assumptionIds'] = list(pricing.get('assumptionIds', ()))
    quote['status'] = 'needs-review' if reason_ids else 'quoted'
    return quote


def _potion_item(core, spell_id):
    matches = [item_id for item_id, item in core['inventory']['itemsById'].items()
               if item.get('family') == 'potion'
               and (item.get('itemUse') or {}).get('spellId') == spell_id]
    if len(matches) != 1:
        raise ValueError(f'The spell\'s potion is not a single catalog row: {matches}')
    return matches[0]


def _scroll_item(core, spell_id, level):
    items = core['inventory']['itemsById']
    matches = [item_id for item_id, item in items.items()
               if item.get('family') == 'scroll'
               and (item.get('itemUse') or {}).get('spellId') == spell_id
               and item['itemUse']['spellLevel'] == level]
    if len(matches) != 1:
        raise ValueError(f'The spell\'s scroll is not a single catalog row: {matches}')
    return matches[0]


def _wand_item(core, spell_id, level):
    items = core['inventory']['itemsById']
    matches = [item_id for item_id, item in items.items()
               if item.get('family') == 'wand'
               and (item.get('itemUse') or {}).get('spellId') == spell_id]
    if len(matches) != 1:
        raise ValueError(f'The spell\'s wand is not a single catalog row: {matches}')
    return matches[0]


def start_creation_job(core, state, creator_id, *, now, feat_id, creator, item_id=None,
                       spell_id=None, caster_level=None, targets_creatures=None,
                       assumptions_confirmed=False, partial_final_day_confirmed=False,
                       creator_xp=None, creator_character_level=None):
    """Open the single allowed creation job and spend supplies at start.

    Gates: no active job, a typed creation feat the creator owns, the
    creator's caster level at least the feat's prerequisite and at least
    the chosen caster level, spell knowledge for the formula feats, the
    confirmed creature-targeting for potions, the wondrous market-vs-base
    assumption, the partial final day, a purse that covers the supplies,
    and the XP debit enforced against the creator's own ledger: pass the
    creator's effective XP and character level; the machine refuses a
    payment that would drop the creator below the current level's minimum
    XP (the DMG no-delevel rule, shared with the restoration payment in
    tools/drain_history.py) and records the debit for the caller to commit
    to the character record.
    """
    if _active_job(state) is not None:
        raise ValueError('A character can work on only one item at a time; '
                         'finish or abandon the active job first')
    rule = _rule(core, feat_id)
    if feat_id == 'craft-magic-arms-and-armor':
        raise ValueError('The arms-and-armor feat enchants a mundane base; use '
                         'tools/crafting_jobs.py start_crafting_job')
    if feat_id not in creator.get('featIds', ()):
        raise ValueError(f'The creator does not own {feat_id}')
    creator_cl = creator.get('casterLevel')
    if not isinstance(creator_cl, int) or isinstance(creator_cl, bool):
        raise ValueError('The creator\'s caster level is a caller fact')
    if creator_cl < rule['prerequisiteCasterLevel']:
        raise ValueError(f"{feat_id} requires caster level "
                         f"{rule['prerequisiteCasterLevel']}")
    quote = quote_creation(core, feat_id=feat_id, item_id=item_id, spell_id=spell_id,
                           caster_level=caster_level,
                           targets_creatures=targets_creatures)
    blocking = [reason for reason in quote['reasonIds'] if reason != 'partial-final-day']
    if blocking:
        raise ValueError(f'Resolve the quote before starting work: {blocking}')
    if 'partial-final-day' in quote['reasonIds'] and partial_final_day_confirmed is not True:
        raise ValueError(f"The {quote['workDays']} work days include a final partial day "
                         f"of {quote['finalDayHours']} hours; confirm it")
    if caster_level is not None and caster_level > creator_cl:
        raise ValueError('The chosen caster level cannot exceed your own')
    if quote.get('assumptionIds') and assumptions_confirmed is not True:
        raise ValueError('Confirm that the market price equals the base price for '
                         'this wondrous item')
    xp_after_debit = None
    if quote['xp']:
        if creator_xp is None or creator_character_level is None:
            raise ValueError(f"Spend the {quote['xp']} XP at the beginning of construction: "
                             "supply the creator's effective XP and character level")
        from .character_advancement import enforce_xp_payment
        xp_after_debit = enforce_xp_payment(core, creator_character_level, creator_xp,
                                            quote['xp'])
    supplies = quote['suppliesCp']
    balance = state['balancesCp'].get(creator_id, 0)
    if not isinstance(balance, int) or isinstance(balance, bool) or balance < supplies:
        raise ValueError(f'The purse cannot cover the {supplies} cp of magic supplies')
    out = deepcopy(state)
    from .item_custody import adjust_purse
    out = adjust_purse(core, out, creator_id, -supplies)
    seconds = _clock_seconds(now)
    out['craftingJob'] = dict(
        jobId=f'creation:{creator_id}:{seconds}', creatorId=creator_id,
        startedAtSeconds=seconds, lastWorkedSeconds=seconds,
        proposal=dict(featId=feat_id, itemId=quote['itemId'], spellId=spell_id,
                      casterLevel=caster_level, effectIds=(),
                      targetsCreatures=targets_creatures is True),
        quote=dict(basePriceCp=quote['basePriceCp'], suppliesCp=supplies,
                   xp=quote['xp'], workDaysRequired=quote['workDays'],
                   finalDayHours=quote['finalDayHours'],
                   workHoursPerDay=quote['workHoursPerDay'],
                   obligations=quote['obligations']),
        daysWorked=0, status='in-progress',
        **({'xpDebit': quote['xp'], 'creatorXpAfterDebit': xp_after_debit}
           if xp_after_debit is not None else {}))
    return out


__all__ = ('quote_creation', 'start_creation_job', 'work_on_job',
           'abandon_crafting_job', 'complete_creation_job', 'mend_creation_quote')


def complete_creation_job(core, state, creator_id, *, now, new_instance_id=None):
    """Materialize the created item into the creator's possession.

    The instance is a fresh custody entry of the catalog definition; wands
    and staffs materialize with their 50 creation charges. Nothing is
    charged at completion — supplies and XP were spent at the start.
    """
    job = _active_job(state)
    if job is None:
        raise ValueError('No active creation job')
    if job['status'] != 'work-complete':
        raise ValueError(f"The work is not done: {job['daysWorked']} of "
                         f"{job['quote']['workDaysRequired']} days")
    item_id = job['proposal']['itemId']
    items = core['inventory']['itemsById']
    if item_id not in items:
        raise ValueError(f'The created item lost its catalog row: {item_id}')
    creation_state = None
    family = items[item_id].get('family')
    if family == 'wand':
        charges = core['inventory']['magicAccessoryTables']['creationChargesByFamilyId'][
            'wand']
        creation_state = dict(remainingCharges=charges['charges'])
    elif items[item_id].get('itemUse', {}).get('initialCharges'):
        creation_state = dict(remainingCharges=items[item_id]['itemUse']['initialCharges'])
    from .item_custody import add_item
    out, key = add_item(core, state, item_id, dict(kind='carrier', actorId=creator_id),
                        owner_id=creator_id, item_state=creation_state,
                        instance_id=new_instance_id)
    out = deepcopy(out)
    out.setdefault('resolvedItemUses', {})[f"creation:{key}"] = dict(
        jobId=job['jobId'], featId=job['proposal']['featId'], itemId=item_id,
        spellId=job['proposal'].get('spellId'),
        casterLevel=job['proposal'].get('casterLevel'),
        basePriceCp=job['quote']['basePriceCp'], suppliesCp=job['quote']['suppliesCp'],
        xp=job['quote']['xp'], workDays=job['quote']['workDaysRequired'],
        createdInstanceId=key, status='created')
    del out['craftingJob']
    return out, key


def mend_creation_quote(core, *, feat_id, item_id):
    """Quote a mend: half the XP, half the raw materials, half the time.

    Quote-only — the engine carries no broken-item state, so the mend's
    application stays caller-side (forge-ring, craft-wondrous-item; the
    arms-and-armor mend rides the same rule).
    """
    rule = _rule(core, feat_id)
    if feat_id not in ('forge-ring', 'craft-wondrous-item'):
        raise ValueError('Quote-only mends are typed for the ring and the '
                         'wondrous feats')
    base = quote_creation(core, feat_id=feat_id, item_id=item_id)
    return dict(featId=feat_id, itemId=item_id, mend=True,
                xp=base['xp'] / 2, suppliesCp=base['suppliesCp'] / 2,
                workDays=base['workDays'] / 2,
                needsReview=list(base['reasonIds']),
                text='half the XP, half the raw materials, and half the time '
                     'it would take to make the item in the first place',
                application='caller-side (the engine carries no broken-item state)')
