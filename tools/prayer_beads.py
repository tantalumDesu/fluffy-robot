"""Strand of prayer beads: the bead inventory and the activation machine.

Canon: WONDROUS ITEMS.txt — a strand appears to be a normal string of prayer
beads until the owner casts a divine spell while owning it, which reveals the
powers. Each special bead works once per day; the bead of summons works only
once ever and then becomes nonmagical. The beads of blessing, smiting, and
wind walking function as spell trigger items — the wearer triggers them under
the transcribed spell-trigger rule (the spell on her class list or Use Magic
Device; the caller owns that check, as with wands and staffs) and the bead
casts a typed spell at a caller-confirmed caster level (the prose states
none). The beads of karma and summons can be activated by any character
capable of casting divine spells. Karma grants +4 caster level for 10
minutes as a timed effect the sheet consumes through the vocabulary's
caster-level-bonus op; summons calls a powerful outsider of appropriate
alignment from the Outer Planes for one day — world state resolved
caller-side, with the deity's punishment recorded for frivolous use. The
owner need not hold or wear the strand in any specific location as long as
he carries it somewhere on his person; the power of a special bead is lost
if it is removed from the strand, and the recorded deductions price partial
strands.

Every bead-castable spell is typed in the spell catalog (bless, cure serious
wounds, remove blindness/deafness, remove disease, chaos hammer, holy smite,
order's wrath, unholy blight, wind walk); the queued "type karma/summons/wind
walk first" resolved on recon — karma and summons are item effects, not
spells, and wind walk typed with the transmutation slices.
"""
from copy import deepcopy

try:
    from .effect_state import apply_spell
    from .game_time import encounter_clock, expiry_at, spend_action
except ImportError:  # bare-import fallback (organize_core's top-level import path)
    from effect_state import apply_spell
    from game_time import encounter_clock, expiry_at, spend_action

_FILE = 'WONDROUS ITEMS.txt'

_BEAD_TABLE = {
    'blessing': 'Wearer can cast bless.',
    'healing': 'Wearer can cast his choice of cure serious wounds, remove blindness/deafness, '
               'or remove disease.',
    'karma': 'Wearer casts his spells at +4 caster level. Effect lasts 10 minutes.',
    'smiting': 'Wearer can cast chaos hammer, holy smite, order\'s wrath, or unholy blight '
               '(Will DC 17 partial).',
    'summons': 'Summons a powerful creature of appropriate alignment from the Outer Planes '
               '(an angel, devil, etc.) to aid the wearer for one day.',
    'wind-walking': 'Wearer can cast wind walk.',
}

_BEAD_SPELLS = {
    'blessing': ['bless'],
    'healing': ['cure-serious-wounds', 'remove-blindness-deafness', 'remove-disease'],
    'smiting': ['chaos-hammer', 'holy-smite', 'orders-wrath', 'unholy-blight'],
    'wind-walking': ['wind-walk'],
}

_PRICE_DEDUCTIONS = {'blessing': 600, 'healing': 9000, 'karma': 20000, 'smiting': 16800,
                     'summons': 20000, 'wind-walking': 46800}

_STRANDS = {
    'magic:wondrous:strand-of-prayer-beads-lesser': ('blessing', 'healing'),
    'magic:wondrous:strand-of-prayer-beads': ('healing', 'karma', 'smiting'),
    'magic:wondrous:strand-of-prayer-beads-greater': ('healing', 'karma', 'summons',
                                                      'wind-walking'),
}


def link_strand_profiles(items, lines, source):
    """Type the three strands with their bead inventories, guarded verbatim."""
    text = lines(_FILE)

    def paragraph(prefix):
        for row in text:
            if row.startswith(prefix):
                return row
        raise ValueError(f'{_FILE} changed: missing paragraph {prefix!r}')

    intro = paragraph('Strand of Prayer Beads:')
    rules = paragraph('Each special bead can be used once per day')
    strands = paragraph('A lesser strand of prayer beads')
    prices = paragraph('The power of a special bead is lost')
    for phrase in ('This item appears to be a normal string of prayer beads until the owner '
                   'casts a divine spell. Once that occurs, the owner instantly knows the '
                   'powers of the prayer beads and how to activate them.',):
        if phrase not in intro:
            raise ValueError(f'{_FILE} changed: missing {phrase!r}')
    for phrase in (
            'Each special bead can be used once per day, except for the bead of summons, '
            'which works only once and then becomes nonmagical.',
            'The beads of blessing, smiting, and wind walking function as spell trigger '
            'items; the beads of karma and summons can be activated by any character capable '
            'of casting divine spells.',
            'The owner need not hold or wear the strand of prayer beads in any specific '
            'location, as long as he carries it somewhere on his person.'):
        if phrase not in rules:
            raise ValueError(f'{_FILE} changed: missing {phrase!r}')
    for phrase in ('A lesser strand of prayer beads has a bead of blessing and a bead of '
                   'healing.',
                   'A strand of prayer beads has a bead of healing, a bead of karma, and a '
                   'bead of smiting.',
                   'A greater strand of prayer beads has a bead of healing, a bead of karma, '
                   'a bead of summons, and a bead of wind walking.'):
        if phrase not in strands:
            raise ValueError(f'{_FILE} changed: missing {phrase!r}')
    for phrase in ('The power of a special bead is lost if it is removed from the strand.',
                   'bead of blessing –600 gp, bead of healing –9,000 gp, bead of karma '
                   '–20,000 gp, bead of smiting –16,800 gp, bead of summons –20,000 gp, bead '
                   'of wind walking –46,800 gp.'):
        if phrase not in prices:
            raise ValueError(f'{_FILE} changed: missing {phrase!r}')
    for bead, ability in _BEAD_TABLE.items():
        if not any(ability in row for row in text):
            raise ValueError(f'{_FILE} changed: missing bead-of-{bead} ability text')
    line = next(i for i, row in enumerate(text, 1) if row.startswith('Strand of Prayer Beads:'))

    def bead_spec(bead):
        spec = dict(kind=('spell-trigger' if bead in _BEAD_SPELLS else 'divine-activated'),
                    revealed=_BEAD_TABLE[bead])
        if bead in _BEAD_SPELLS:
            spec['spells'] = list(_BEAD_SPELLS[bead])
        if bead == 'smiting':
            spec['willSave'] = dict(dc=17, mode='partial')
        if bead == 'karma':
            spec['casterLevelBonus'] = dict(amount=4, durationMinutes=10)
        if bead == 'summons':
            spec['usesEver'] = 1
            spec['emissary'] = dict(
                durationHours=24,
                resolution='caller-side powerful outsider of appropriate alignment from the '
                           'Outer Planes',
                frivolousPunishment='If the wearer uses the bead of summons to summon a '
                                    'deity\'s emissary frivolously, the deity takes that '
                                    'character\'s items and places a geas upon him as '
                                    'punishment in the very least.')
        return spec

    for item_id, beads in _STRANDS.items():
        item = items[item_id]
        item['beadProfile'] = dict(
            beadsById={bead: bead_spec(bead) for bead in beads},
            activation='the beads of blessing, smiting, and wind walking function as spell '
                       'trigger items; the beads of karma and summons can be activated by any '
                       'character capable of casting divine spells',
            dailyRule='each special bead can be used once per day, except for the bead of '
                      'summons, which works only once and then becomes nonmagical',
            carriedAnywhereOnPerson='the owner need not hold or wear the strand in any '
                                    'specific location, as long as he carries it somewhere '
                                    'on his person',
            removedBeadLosesPower='the power of a special bead is lost if it is removed from '
                                  'the strand',
            priceDeductionsGpById={bead: _PRICE_DEDUCTIONS[bead] for bead in beads},
            source=source(_FILE, line=line))
        item.pop('stayReason', None)
        item['resolution'] = 'supported-workflow'


def use_bead(core, inventory, encounter, actor_id, instance_id, *, attempt_id, bead_id,
             confirmed_action, caller_provokes, day_id, divine_spell_cast=False,
             divine_caster=False, trigger_confirmed=False, spell_id=None, caster_level=None,
             target_effects=(), roll_die=None):
    """Activate one special bead; the caller persists the returned state.

    The reveal gate: a strand's powers are known only after the owner casts a
    divine spell while owning it — confirm it with `divine_spell_cast` on the
    first activation; the machine records the reveal in the strand's state.
    Spell-trigger beads need `trigger_confirmed` (the wearer can trigger under
    the transcribed spell-trigger rule) and a caller-confirmed caster level
    (the prose states none); karma and summons need `divine_caster`. The
    activation action follows the transcribed spell-trigger timing (standard,
    no provocation) unless the spell's own casting time is longer — the caller
    confirms both per activation. Karma returns an effect pair for the sheet's
    active-effect input with its expiry in the receipt; the caller drops the
    pair once the expiry passes. Summons is caller-side world state: the
    receipt carries the day-long emissary window and the deity's punishment
    note, and the bead flips nonmagical while the strand keeps working.
    """
    if not isinstance(attempt_id, str) or not attempt_id or attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the activating actor\'s turn')
    if type(day_id) is not int or day_id < 0:
        raise ValueError('A daily bead use needs the campaign day number')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('beadProfile')
    if not profile:
        raise ValueError('A strand of prayer beads with a bead inventory is required')
    bead = profile['beadsById'].get(bead_id)
    if not bead:
        raise ValueError(f'Name one of the strand\'s beads: {sorted(profile["beadsById"])}')
    state = item['state']
    bead_state = (state.get('beadsById') or {}).get(bead_id) or {}
    if bead_state.get('nonmagical'):
        raise ValueError(f'The bead of {bead_id} is nonmagical')
    if not state.get('powersRevealed'):
        if not divine_spell_cast:
            raise ValueError('The strand reveals its powers when the owner casts a divine '
                             'spell while owning it')
    if bead['kind'] == 'spell-trigger':
        if not trigger_confirmed:
            raise ValueError('A spell-trigger bead needs the trigger capability confirmed '
                             '(the spell on the wearer\'s list or Use Magic Device)')
        if spell_id not in bead['spells']:
            raise ValueError(f'The bead of {bead_id} casts one of: {sorted(bead["spells"])}')
        if type(caster_level) is not int or caster_level < 1:
            raise ValueError('Confirm a positive caster level (the prose states none)')
        catalog = core['effects']['spellEffectsBySpellId']
        if spell_id not in catalog:
            raise ValueError(f'The bead\'s spell has no typed effects: {spell_id}')
        needs_die = any(isinstance(e.get('amount'), dict) and e['amount'].get('dice')
                        or e.get('dice') for e in catalog[spell_id])
        if needs_die and roll_die is None:
            raise ValueError('A spell whose effects roll dice needs a roll function')
    else:
        if not divine_caster:
            raise ValueError(f'The bead of {bead_id} can be activated by any character '
                             'capable of casting divine spells')
    clock = encounter_clock(encounter)
    now = clock['gameSeconds']
    usage = bead_state.get('usage') or {}
    if bead.get('usesEver'):
        if bead_state.get('usedEver'):
            raise ValueError('The bead of summons works only once')
    else:
        if usage.get('dayId') == day_id and usage.get('uses', 0) >= 1:
            raise ValueError(f'The bead of {bead_id} has no daily uses remaining')
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['powersRevealed'] = True
    bead_state = dict(updated['itemsByInstanceId'][instance_id]['state']
                      .setdefault('beadsById', {}).setdefault(bead_id, {}))
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], beadId=bead_id, kind=bead['kind'],
                   spellId=spell_id, casterLevel=caster_level,
                   action=confirmed_action, provokes=caller_provokes, dayId=day_id)
    effects = []
    if bead['kind'] == 'spell-trigger':
        effects = apply_spell(list(target_effects), catalog, spell_id, caster_level, clock,
                              roll_die, item_instance_id=instance_id)
        new_instance = len(effects) > len(target_effects)
        receipt['status'] = 'applied' if new_instance else 'instantaneous-caller-side'
        bead_state['usage'] = dict(dayId=day_id, uses=1)
    elif bead_id == 'karma':
        expiry = expiry_at(clock, 'minute', bead['casterLevelBonus']['durationMinutes'])
        effects = [(dict(operation='caster-level-bonus',
                         amount=bead['casterLevelBonus']['amount'],
                         id=f'{item["itemId"]}:bead-of-karma',
                         source=definition['beadProfile']['source']),
                    {'itemInstanceId': instance_id})]
        receipt['status'] = 'applied'
        receipt['expiry'] = expiry
        receipt['effect'] = 'caster level +4 for 10 minutes'
        bead_state['usage'] = dict(dayId=day_id, uses=1)
    else:
        expiry = expiry_at(clock, 'hour', bead['emissary']['durationHours'])
        bead_state['usedEver'] = True
        bead_state['nonmagical'] = True
        receipt['status'] = 'summoned'
        receipt['expiry'] = expiry
        receipt['emissary'] = dict(bead['emissary'])
    updated['itemsByInstanceId'][instance_id]['state']['beadsById'][bead_id] = bead_state
    spent = spend_action(encounter, confirmed_action)
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, effects, receipt
