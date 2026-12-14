"""The one ability-modifier computation.

Every mechanic that converts an ability score to its modifier imports
`ability_modifier` from here, so a house rule threads through one place.
None-handling and nonability substitutions stay with the callers, which keep
their own policies.
"""


def ability_modifier(score):
    """The standard ability modifier: (score - 10) // 2, rounding down."""
    return (score - 10) // 2
