"""Attack-roll resolution primitives shared by hit and critical consumers."""


def resolve_attack_roll(natural_roll, attack_bonus, target_ac):
    """Resolve one attack against AC, including natural 1 and natural 20."""
    if any(type(value) is not int for value in (natural_roll, attack_bonus, target_ac)):
        raise ValueError('Expected integer rolls, bonuses and AC')
    if not 1 <= natural_roll <= 20:
        raise ValueError('Roll must be a d20 value')
    total = natural_roll + attack_bonus
    return dict(roll=natural_roll, total=total, targetAc=target_ac,
                hit=natural_roll == 20 or (natural_roll != 1 and total >= target_ac))


def confirm_critical(natural_roll, attack_bonus, target_ac, threat_minimum, *,
                     confirmation_roll=None, confirmation_bonus=None):
    """Resolve the initial attack and, when provided, a separate confirmation roll.

    `confirmed` is None for an unresolved threat, not a successful critical.
    A threat-range roll must first hit. The confirmation uses the same bonus
    unless a caller supplies a separately confirmed bonus (e.g. a feat).
    Critical immunity and concealment are resolved separately by the caller.
    """
    if type(threat_minimum) is not int or not 1 <= threat_minimum <= 20:
        raise ValueError('Threat minimum must be a d20 value')
    initial = resolve_attack_roll(natural_roll, attack_bonus, target_ac)
    threatens = initial['hit'] and natural_roll >= threat_minimum and natural_roll != 1
    if confirmation_bonus is not None and type(confirmation_bonus) is not int:
        raise ValueError('Expected an integer confirmation bonus')
    if confirmation_roll is not None and not threatens:
        raise ValueError('A nonthreatening attack cannot be confirmed')
    confirmation = (resolve_attack_roll(confirmation_roll,
                    attack_bonus if confirmation_bonus is None else confirmation_bonus, target_ac)
                    if confirmation_roll is not None else None)
    return dict(threatens=threatens, confirmed=confirmation['hit'] if confirmation else (None if threatens else False),
                confirmationTotal=confirmation['total'] if confirmation else None, targetAc=target_ac)
