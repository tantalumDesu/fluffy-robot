"""Attack-roll resolution primitives shared by hit and critical consumers."""


def confirm_critical(natural_roll, attack_bonus, target_ac, threat_minimum):
    """Resolve a rolled threat into a confirmed critical for one declared attack.

    A threat is a natural roll at or above the weapon's threat minimum (a natural
    1 never threatens); confirmation is a second roll at the same bonus meeting
    or beating the target's Armor Class.
    """
    values = (natural_roll, attack_bonus, target_ac, threat_minimum)
    if any(type(value) is not int for value in values):
        raise ValueError('Expected integer rolls, bonuses, AC and threat minimum')
    if not 1 <= natural_roll <= 20 or not 1 <= threat_minimum <= 20:
        raise ValueError('Rolls and threat minimums are d20 values')
    threatens = natural_roll >= threat_minimum and natural_roll != 1
    return dict(threatens=threatens,
                confirmed=threatens and natural_roll + attack_bonus >= target_ac,
                confirmationTotal=natural_roll + attack_bonus, targetAc=target_ac)
