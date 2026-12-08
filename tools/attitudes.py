"""Social influence: the NPC-attitude ladder and the knowledge checks that
read a creature.

SKILLS.txt's Influencing NPC Attitudes table is the whole ladder — the DC to
move an NPC one step at a time, with the behavior rows that say what each
attitude means. The knowledge rule rides the same table-side surface: a
Knowledge check against DC 10 + the monster's Hit Dice recalls a bit of
useful information, one more per 5 points over the DC. All numbers are
source-true from the bake; the caller rolls and applies the result.
"""
_TRUE_ORDER = ('hostile', 'unfriendly', 'indifferent', 'friendly', 'helpful')


def _catalog(core):
    return core['skills']['influencingAttitudes']


def _step(core, attitude):
    order = tuple(name.casefold() for name in _catalog(core)['orderedAttitudes'])
    if attitude not in order:
        raise ValueError(f'Unknown attitude: {attitude} (the ladder is {order})')
    return order, order.index(attitude)


def improve_attitude(core, *, current, check_result, rushed=False):
    """Attempt one step up the ladder with the caller's rolled check.

    The DC comes from the matrix row for the current attitude and the next
    attitude up; success moves the NPC one step, failure leaves the attitude
    as it is (the canon states no worsening rule — the machine invents none).
    A rushed check takes the baked -10 penalty; pass `rushed=True` and the
    caller supplies the already-penalized `check_result`, or `rushed=False`
    and applies nothing — the receipt always names the penalty so the log
    shows how the roll was made.
    """
    catalog = _catalog(core)
    order, index = _step(core, current)
    if current == order[-1]:
        raise ValueError('The NPC is already helpful — the ladder tops out')
    target = order[index + 1]
    cell = catalog['matrix'][next(name for name in catalog['orderedAttitudes']
                                  if name.casefold() == current)][next(
        name for name in catalog['orderedAttitudes'] if name.casefold() == target)]
    if cell['dc'] is None:
        raise ValueError(f'The matrix marks {current} to {target} as unreachable: {cell["cellText"]!r}')
    success = check_result >= cell['dc']
    return dict(fromAttitude=current, toAttitude=target, dc=cell['dc'],
                cellText=cell['cellText'], checkResult=check_result, success=success,
                rushedPenalty=-10 if rushed else 0,
                behavior=attitude_actions(core, target))


def attitude_actions(core, attitude):
    """What the attitude means and what the NPC might do at it."""
    catalog = _catalog(core)
    behavior = catalog['behaviorsById'].get(attitude.casefold())
    if behavior is None:
        raise ValueError(f'Unknown attitude: {attitude}')
    return dict(attitude=behavior, means=behavior['means'],
                possibleActions=behavior['possibleActions'],
                source=behavior['source'])
