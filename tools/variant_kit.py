"""Shared kit for the optional-variant machines: the plan/commit glue and the
whole-number guards.

The engine's variant machines (tools/traits_flaws.py, tools/reputation.py)
speak the same surface language: a plan that accumulates blockers and never
raises, a commit that refuses with the blocker summary, and helpers that
refuse non-whole numbers under the caller's own label. This module is that
shared vocabulary, so the next variant machine starts from it instead of
duplicating it.
"""


def refuse(what, blockers):
    """Raise with the blocker summary when any stands; otherwise do nothing.

    `what` names the refused surface ('Traits-and-flaws selection'), so the
    error reads like the engine's other refusals.
    """
    if blockers:
        raise ValueError(what + ' refused: ' + ', '.join(blockers))


def whole_number(value, label):
    """Return `value` when it is a whole number; refuse anything else.

    `label` carries the caller's phrasing ('The reputation bonus'), keeping
    each machine's error message its own.
    """
    if type(value) is not int:
        raise ValueError(f'{label} is a whole number')
    return value
