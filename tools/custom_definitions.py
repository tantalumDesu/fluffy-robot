"""Campaign definitions: DM-authored items, spells, and effects.

Custom magic-item, spell, and effect definitions live outside the shared
catalogue: they are campaign state the DM authors, never canon records.
The rules vocabulary stays core — a definition's mechanics are the DM's own
write-up plus confirmed numeric adjustments; nothing here adds a rule to
``dnd-core.json`` and nothing resolves itself.

Custom items are text properties only (name, description, property lines):
their numeric effects reach a sheet only as DM-confirmed adjustments, which
is the standing policy — automatically apply only confirmed numeric effects;
everything else keeps its source text for adjudication. Custom spells follow
the same shape: the DM's definition of what the spell does, adjudicated at
the table. Custom effects ARE those confirmed adjustments: recording one is
the DM confirming the numbers, exactly as recording a ruling is the DM
confirming a call.

Keys are stable ``custom:`` IDs that cannot shadow canon.
"""
from copy import deepcopy
from uuid import uuid4

TEXT_FIELDS = ('description', 'school', 'componentsText', 'castingTimeText', 'rangeText',
               'targetText', 'durationText', 'savingThrowText', 'spellResistanceText',
               'shortDescription')
STACKING_VALUES = ('sum', 'highest-same-type', 'once-per-effect')


def _custom_key():
    return f'custom:{uuid4().hex}'


def _text(value, label, *, required=False):
    if value is None:
        if required:
            raise ValueError(f'{label} is required')
        return None
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f'{label} must be text')
    value = value.strip()
    return value or None


def define_custom_item(core, inventory, *, name, description, properties=(),
                       marketPriceCp=None, weightLb=None, allowedSlotIds=None):
    """Record one DM-authored magic item in the inventory state.

    Returns ``(inventory, key)``; no instance is minted and no purse is
    touched. ``properties`` are text lines — the item's adjudicated effects.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError('A custom item needs a name')
    description = _text(description, 'Item description', required=True)
    lines = []
    for line in properties or ():
        text = _text(line, 'Item property')
        if text is not None:
            lines.append(text)
    if marketPriceCp is not None and (type(marketPriceCp) is not int or marketPriceCp < 0):
        raise ValueError('marketPriceCp must be a nonnegative integer of copper pieces')
    if weightLb is not None and (not isinstance(weightLb, (int, float))
                                 or isinstance(weightLb, bool) or weightLb < 0):
        raise ValueError('weightLb must be a nonnegative number')
    slots = None
    if allowedSlotIds is not None:
        known = set(core['inventory']['equipmentSlots']['bodySlotIds'])
        slots = list(allowedSlotIds)
        for slot in slots:
            if slot not in known:
                raise ValueError(f'Unknown equipment slot: {slot!r}')
    out = deepcopy(inventory)
    definitions = out.setdefault('customItemsById', {})
    key = _custom_key()
    definitions[key] = dict(
        name=name.strip(), description=description, properties=lines,
        marketPriceCp=marketPriceCp, weightLb=weightLb, allowedSlotIds=slots)
    return out, key


def custom_spell_record(*, name, description, spellLevel=None, **fields):
    """Validate one DM-authored spell definition; returns the record body."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError('A custom spell needs a name')
    record = dict(name=name.strip(),
                  description=_text(description, 'Spell description', required=True))
    if spellLevel is not None and (type(spellLevel) is not int
                                   or not 0 <= spellLevel <= 9):
        raise ValueError('spellLevel must be an integer from 0 to 9')
    record['spellLevel'] = spellLevel
    for field in TEXT_FIELDS:
        record[field] = _text(fields.get(field), field)
    unknown = set(fields) - set(TEXT_FIELDS)
    if unknown:
        raise ValueError(f'Unknown custom spell fields: {sorted(unknown)}')
    return record


def define_custom_spell(ledger, **spec):
    """Record one DM-authored spell on the ledger; returns ``(ledger, key)``."""
    from .campaign_ledger import _require_ledger
    from .content_provenance import record_content

    _require_ledger(ledger)
    record = custom_spell_record(**spec)
    out = deepcopy(ledger)
    spells = out.setdefault('customSpellsById', {})
    key = _custom_key()
    spells[key] = record
    out = record_content(out, subjects=[
        dict(kind='spell', id=key, name=record['name'], origin='campaign', sources=())],
        how='definition')
    return out, key


def _adjustments_by_actor(adjustments_by_actor_id):
    if adjustments_by_actor_id is None:
        return {}
    if not isinstance(adjustments_by_actor_id, dict):
        raise ValueError('adjustmentsByActorId maps actor ids to adjustment lists')
    out = {}
    for actor_id, adjustments in adjustments_by_actor_id.items():
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError('Adjustment targets must be actor ids')
        rows = []
        for adjustment in adjustments:
            if not isinstance(adjustment, dict) or not isinstance(adjustment.get('statId'), str) \
                    or not adjustment['statId'].strip() \
                    or type(adjustment.get('amount')) is not int:
                raise ValueError('Each adjustment needs a statId and an integer amount')
            stacking = adjustment.get('stacking')
            if stacking is not None and stacking not in STACKING_VALUES:
                raise ValueError(f'Unknown stacking rule: {stacking!r}')
            if stacking == 'highest-same-type' and not adjustment.get('bonusType'):
                raise ValueError('highest-same-type stacking needs a bonusType')
            row = dict(statId=adjustment['statId'].strip(), amount=adjustment['amount'])
            for field in ('bonusType', 'stacking', 'id'):
                if adjustment.get(field) is not None:
                    row[field] = adjustment[field]
            rows.append(row)
        out[actor_id.strip()] = rows
    return out


def record_custom_effect(ledger, *, text, targetActorIds=(), durationSeconds=None,
                         adjustmentsByActorId=None, context=None):
    """Record one DM-confirmed custom effect; returns ``(ledger, entryId)``.

    ``text`` is the effect as adjudicated. ``adjustmentsByActorId`` carries
    the confirmed numeric adjustments (statId and integer amount per actor) —
    recording them is the DM confirming the numbers, so the caller may apply
    them to the named sheets through the ordinary effect machinery.
    """
    from .campaign_ledger import _entry, _require_ledger

    _require_ledger(ledger)
    text = _text(text, 'Effect text', required=True)
    targets = [str(target).strip() for target in targetActorIds]
    if any(not t for t in targets):
        raise ValueError('Effect targets must be actor ids')
    if durationSeconds is not None \
            and (type(durationSeconds) is not int or durationSeconds < 0):
        raise ValueError('durationSeconds must be a nonnegative integer')
    adjustments = _adjustments_by_actor(adjustmentsByActorId)
    out = deepcopy(ledger)
    entry = _entry(out, dict(
        text=text, targetActorIds=targets, durationSeconds=durationSeconds,
        adjustmentsByActorId=adjustments, context=context))
    out.setdefault('customEffects', []).append(entry)
    return out, entry['entryId']
