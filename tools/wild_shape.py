"""Druid elemental wild shape — the form/template audit's recorded scope.

Canon: DRUID.txt (carried verbatim in the core class record). At 16th level
a druid can use wild shape to change into a Small, Medium, or Large elemental
(air, earth, or fire, or water) once per day; at 18th twice per day; at 20th
three times per day and she may take a Huge elemental. These uses are "in
addition to her normal wild shape usage" — this machine tracks the elemental
budget only. Like wild shape generally: changing form is a standard action
that doesn't provoke, the effect lasts 1 hour per druid level, gear melds
and becomes nonfunctional, each use regains hit points as if rested for a
night, and the form must be one the druid is familiar with (caller fact).
In addition to the normal effects, she gains all the elemental's
extraordinary, supernatural, and spell-like abilities and its feats for as
long as she maintains the form, but she retains her own creature type.

The elemental blocks resolve from `companions.summonCreaturesById` (the
transcribed elemental stat blocks the summon lists already use). The
transaction owns the gates, the daily budget on the campaign day, the
expiry, and the receipt; the sheet composition over the form's numbers is
caller-side exactly like the typed polymorph forms.
"""
from copy import deepcopy

from .game_time import encounter_clock, expiry_at, spend_action

_ELEMENTS = ('air', 'earth', 'fire', 'water')
_SIZES_AT_16 = ('small', 'medium', 'large')
_SIZE_AT_20 = 'huge'
_USES_BY_LEVEL = ((20, 3), (18, 2), (16, 1))

_GUARDS = (
    'a Small, Medium, or Large elemental (air, earth, fire, or water) once '
    'per day',
    "gains all the elemental's extraordinary, supernatural, and spell-like "
    'abilities',
    "gains the elemental's feats for as long as she maintains the wild shape, "
    'but she retains her own creature type',
    'assume elemental form twice per day',
    'she can do so three times per day',
    'change into a Huge elemental',
    'Each time you use wild shape, you regain lost hit points as if you had '
    'rested for a night',
    "a standard action and doesn't provoke an attack of opportunity",
    '1 hour per druid level',
)


def _druid_class(core):
    return next(c for c in core['progression']['classes'] if c['id'] == 'druid')


def _wild_shape_record(core):
    record = next(a for a in _druid_class(core)['abilities'] if a['id'] == 'wild-shape')
    for phrase in _GUARDS:
        if phrase not in record['description']:
            raise ValueError(f'Wild shape source changed: missing {phrase!r}')
    return record


def _druid_level(class_levels):
    return (class_levels or {}).get('druid', 0)


def _uses_per_day(level):
    for gate, uses in _USES_BY_LEVEL:
        if level >= gate:
            return uses
    return 0


def _available_sizes(level):
    if level >= 20:
        return _SIZES_AT_16 + (_SIZE_AT_20,)
    if level >= 16:
        return _SIZES_AT_16
    return ()


def _usage_state(state, actor_id):
    return state.setdefault('elementalWildShapeByActorId', {}).setdefault(
        actor_id, dict(dayId=None, uses=0, usesRemaining=0, activeForm=None))


def elemental_wild_shape_plan(core, class_levels, *, improved=False):
    """The gates and budget facts for the druid's elemental wild shape.

    Fails closed below 16th level; the ladder (1/2/3 per day, Huge at 20th)
    is read off the transcribed prose with guards on the class record. With
    the epic improved-elemental-wild-shape feat the element list expands to
    all elemental creatures and the sizes to everything the druid could take
    when wild shaping into an animal.
    """
    record = _wild_shape_record(core)
    level = _druid_level(class_levels)
    if level < 16:
        raise ValueError('Elemental wild shape begins at 16th level')
    return dict(druidLevel=level, usesPerDay=_uses_per_day(level),
                availableSizes=list(_available_sizes(level)),
                elements=list(_ELEMENTS),
                improvedElementalWildShape=improved,
                allElementalCreatures=improved,
                duration=dict(unit='hour', amount=level),
                activation=dict(action='standard', provokesAttackOfOpportunity=False),
                gainedFromTheForm=dict(
                    extraordinarySupernaturalSpellLikeAbilities=True,
                    feats=True, keepsOwnCreatureType=True),
                callerFacts=dict(formMustBeFamiliar=True,
                                 gearMeldsAndBecomesNonfunctional=True,
                                 eachUseRegainsHitPointsAsRestedNight=True),
                source=dict(file='DRUID.txt', abilityId='wild-shape'))


def assume_elemental_form(core, state, encounter, actor_id, class_levels, *,
                          element, size, attempt_id, day_id, improved=False):
    """Take an elemental form: gates, the daily budget, and the expiry.

    The elemental block resolves from `companions.summonCreaturesById`
    (`{element}-elemental-{size}`); the receipt names the block and carries
    the facts the caller needs to compose the form's sheet. The usage counter
    follows the campaign day and refuses a backwards clock. With the epic
    improved-elemental-wild-shape feat, any elemental creature is available.
    """
    plan = elemental_wild_shape_plan(core, class_levels, improved=improved)
    if element not in _ELEMENTS and not improved:
        raise ValueError(f'Element must be one of {list(_ELEMENTS)}')
    if size not in plan['availableSizes']:
        raise ValueError(f'Size must be one of {plan["availableSizes"]} at '
                         f'{plan["druidLevel"]}th level')
    if type(day_id) is not int or day_id < 0:
        raise ValueError('Use an explicit campaign day number')
    usage = _usage_state(state, actor_id)
    if usage.get('dayId') != day_id:
        if usage.get('dayId') is not None and day_id < usage['dayId']:
            raise ValueError('The elemental wild shape usage day cannot move backwards')
        usage = dict(dayId=day_id, uses=0, usesRemaining=plan['usesPerDay'],
                     activeForm=None)
    if usage.get('uses', 0) >= plan['usesPerDay']:
        raise ValueError('The elemental wild shape has no daily uses remaining')
    if usage.get('activeForm'):
        raise ValueError('An elemental form is already active — change back first')
    block_id = f'{element}-elemental-{size}'
    block = core['companions']['summonCreaturesById'].get(block_id)
    if block is None:
        raise ValueError(f'No transcribed elemental block for {block_id}')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the druid\'s turn')
    spent = spend_action(encounter, 'standard')
    clock = encounter_clock(encounter)
    expiry = expiry_at(clock, 'hour', plan['duration']['amount'])
    updated = deepcopy(state)
    new_usage = updated['elementalWildShapeByActorId'][actor_id]
    new_usage.update(dayId=day_id, uses=usage['uses'] + 1,
                     usesRemaining=plan['usesPerDay'] - usage['uses'] - 1,
                     activeForm=block_id)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, elementalBlockId=block_id,
                   element=element, size=size, expiry=expiry,
                   usesRemaining=new_usage['usesRemaining'],
                   activation=dict(action='standard', provokesAttackOfOpportunity=False),
                   gainedFromTheForm=plan['gainedFromTheForm'],
                   callerFacts=plan['callerFacts'], status='assumed')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt


def revert_elemental_form(core, state, encounter, actor_id, *, attempt_id):
    """Change back: a standard action that doesn't provoke; the budget stands.

    Canon: "changing form (to animal or back) is a standard action and
    doesn't provoke an attack of opportunity"; the used elemental charge is
    not refunded — the daily budget counts uses, not active time.
    """
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the druid\'s turn')
    usage = _usage_state(state, actor_id)
    if not usage.get('activeForm'):
        raise ValueError('No elemental form is active')
    spent = spend_action(encounter, 'standard')
    updated = deepcopy(state)
    updated['elementalWildShapeByActorId'][actor_id]['activeForm'] = None
    receipt = dict(attemptId=attempt_id, actorId=actor_id,
                   activation=dict(action='standard', provokesAttackOfOpportunity=False),
                   usesRemaining=updated['elementalWildShapeByActorId'][actor_id]['usesRemaining'],
                   status='reverted')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = deepcopy(receipt)
    return updated, spent, receipt
