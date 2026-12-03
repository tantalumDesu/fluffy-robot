"""Separate airborne movement modes and explicit spell-end decisions."""
import math
import re

from .tactical_speed import reduced_speed


def project_aerial_modes(effects, *, core, land_speed, natural_flight=None, armor_band=None,
                         load_band=None, flags=(), fly_bonus=None, context=None):
    """Project available spell modes without replacing natural flight.

    Armor/load and the continued usability of a natural flight mode are caller
    facts. Unknown facts stay unknown; overload may still be legal because Fly
    permits maximum load plus worn armor, so it needs explicit confirmation.
    Land speed is already adjusted for effects and conditions; Air Walk uses it
    directly and must not receive Haste a second time.
    """
    context = context or {}
    if armor_band not in (None, 'none', 'light', 'medium', 'heavy'):
        raise ValueError('Unknown armor band')
    if load_band not in (None, 'light', 'medium', 'heavy', 'overloaded'):
        raise ValueError('Unknown load band')
    if any(context.get(k) is not None and type(context[k]) is not bool
           for k in ('naturalFlightUsable', 'flyOverloadAllowed')):
        raise ValueError('Aerial usability confirmations must be boolean')
    def valid_speed(value):
        return value is None or (not isinstance(value, bool) and isinstance(value, (int, float))
                                 and math.isfinite(value) and value >= 0)
    if not valid_speed(land_speed):
        raise ValueError('Air Walk land speed must be a nonnegative finite number')
    if natural_flight is not None:
        natural_speed = natural_flight.get('speedFt') if isinstance(natural_flight, dict) else natural_flight
        if not valid_speed(natural_speed):
            raise ValueError('Natural flight speed must be a nonnegative finite number')
    flags = set(flags)
    modes = {}
    if natural_flight is not None:
        flight = dict(natural_flight) if isinstance(natural_flight, dict) else {'speedFt': natural_flight}
        flight.update(kind='natural-flight', magical=False,
                      usable=False if 'immobile' in flags or flight.get('speedFt') == 0 else context.get('naturalFlightUsable'))
        modes['natural-fly'] = flight
    for effect, _ in effects:
        if effect.get('operation') != 'aerial-movement-mode' or effect.get('applicationMode') == 'adjudicate':
            continue
        key = effect['modeId']
        if key in modes:
            raise ValueError('Duplicate aerial movement mode')
        entry = dict(kind=effect['kind'], magical=True, source=effect['source'],
                     ascentSpeedMultiplier=effect['ascentSpeedMultiplier'],
                     descentSpeedMultiplier=effect['descentSpeedMultiplier'],
                     slowDescent=dict(effect['slowDescent']))
        if effect['kind'] == 'flight':
            reduced = armor_band in ('medium', 'heavy') or load_band in ('medium', 'heavy')
            certain = reduced or (armor_band is not None and load_band == 'light')
            normal = effect['normalSpeedFt']
            bonus = fly_bonus(normal) if fly_bonus else 0
            # Preserve the spell's specific rate; use the campaign fallback
            # for enhanced rates after applying the movement bonus.
            speed = (None if not certain else reduced_speed(normal + bonus,
                     {str(normal): effect['reducedSpeedFt']},
                     core['mechanics']['tacticalGroundMovement']['speedAdjustment'])
                     if reduced else normal + bonus)
            if speed is not None and 'half-speed' in flags:
                speed /= 2
                if speed.is_integer():
                    speed = int(speed)
            usable = True if load_band in ('light', 'medium', 'heavy') else (
                context.get('flyOverloadAllowed') if load_band == 'overloaded' else None)
            if not certain:
                entry.setdefault('needsReview', []).append('Confirm armor and load for the flight rate')
            if usable is None:
                entry.setdefault('needsReview', []).append('Confirm load and flight carrying limit')
            entry['enhancedBeforeReductionFt'] = normal + bonus
            entry.update(speedFt=speed, maneuverability=effect['maneuverability'],
                         canCharge=effect['canCharge'], canRun=effect['canRun'],
                         maximumLoadPlusArmor=True, usable=usable)
        else:
            entry.update(speedFt=land_speed, usable=None if land_speed is None or load_band is None else load_band != 'overloaded',
                         maxSlopeDegrees=effect['maxSlopeDegrees'], mountTraining=dict(effect['mountTraining']),
                         windMinimumMph=effect['windMinimumMph'], windFeetPerFiveMph=effect['windFeetPerFiveMph'])
        if 'immobile' in flags:
            entry.update(speedFt=0, usable=False)
        elif entry['speedFt'] == 0:
            entry['usable'] = False
        modes[key] = entry
    return modes


def resolve_aerial_end(ended_mode_id, reason, remaining_modes, *, core, altitude_ft, use_mode_id=None,
                       decline_alternates=False, descent_rounds=None):
    """Resolve a flight-spell end without choosing a mode or rolling on the user's behalf.

    `remaining_modes` must describe the state *after* the effect ends. During an
    antimagic interruption all magical modes are suppressed regardless of the
    supplied snapshot. A natural mode's usability still needs confirmation.
    """
    catalog = core['effects']['spellEffectsBySpellId']
    matches = [effect for effects in catalog.values() for effect in effects
               if effect.get('operation') == 'aerial-movement-mode' and effect.get('modeId') == ended_mode_id]
    if len(matches) != 1:
        raise ValueError('Expected a uniquely defined flight-spell mode')
    slow = matches[0]['slowDescent']
    if reason not in (*slow['on'], 'antimagic'):
        raise ValueError('Expected expiration, dispel or antimagic')
    rule = core['mechanics']['aerialMovement']['spellModeInteraction']
    if isinstance(altitude_ft, bool) or not isinstance(altitude_ft, (int, float)) or not math.isfinite(altitude_ft) or altitude_ft < 0:
        raise ValueError('Altitude must be a nonnegative finite distance')
    if ended_mode_id in remaining_modes:
        raise ValueError('Remove the ended mode before resolving its end')
    if type(decline_alternates) is not bool or decline_alternates and use_mode_id is not None:
        raise ValueError('Choose an alternate or decline alternates, not both')
    if not isinstance(remaining_modes, dict) or any(
            not isinstance(mode, dict) or type(mode.get('magical')) is not bool or
            (mode.get('usable') is not None and type(mode['usable']) is not bool)
            for mode in remaining_modes.values()):
        raise ValueError('Remaining modes require confirmed magical and usability flags')
    candidates = {key: mode for key, mode in remaining_modes.items()
                  if not (reason == 'antimagic' and rule['antimagicSuppressesMagicalAlternatives']
                          and mode.get('magical'))}
    available = sorted(key for key, mode in candidates.items() if mode.get('usable') is True)
    unknown = sorted(key for key, mode in candidates.items() if mode.get('usable') is None)
    if use_mode_id is not None:
        if not rule['allowUsableAlternateOnEnd'] or use_mode_id not in available:
            raise ValueError('Selected alternate mode is not confirmed usable')
        return dict(outcome='alternate-mode', modeId=use_mode_id, altitudeFt=altitude_ft)
    if altitude_ft == 0:
        return dict(outcome='on-ground', altitudeFt=0)
    if not decline_alternates and rule['allowUsableAlternateOnEnd'] and available:
        return dict(outcome='choose-alternate-or-descent', availableModeIds=available, uncertainModeIds=unknown)
    if not decline_alternates and rule['allowUsableAlternateOnEnd'] and unknown:
        return dict(outcome='needs-review', uncertainModeIds=unknown)
    damage_rule = f"{slow['fallDamageDice']} per {slow['fallDamagePerFeet']} feet"
    if reason == 'antimagic' and not slow['antimagic']:
        return dict(outcome='fall', fallDistanceFt=altitude_ft, damageRule=damage_rule)
    dice = re.fullmatch(r'1d([1-9][0-9]*)', slow['durationDice'])
    if not dice:
        raise ValueError('Unsupported slow-descent die expression')
    if descent_rounds is None:
        return dict(outcome='roll-slow-descent', dice=slow['durationDice'], feetPerRound=slow['feetPerRound'])
    if type(descent_rounds) is not int or not 1 <= descent_rounds <= int(dice[1]):
        raise ValueError('Slow-descent die is out of range')
    remaining = max(0, altitude_ft - slow['feetPerRound'] * descent_rounds)
    return dict(outcome='land-safely' if remaining == 0 else 'fall-after-slow-descent',
                descentRounds=descent_rounds, feetPerRound=slow['feetPerRound'], fallDistanceFt=remaining,
                **({'damageRule': damage_rule} if remaining else {}))
