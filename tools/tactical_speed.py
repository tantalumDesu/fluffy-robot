"""Apply specific speed tables and the campaign's general reduction fallback."""
from fractions import Fraction
import math


def reduced_speed(speed, table, policy):
    """Prefer a specific source rate, falling back to the core campaign rule."""
    if isinstance(speed, bool) or not isinstance(speed, (int, float, Fraction)) or not math.isfinite(speed) or speed < 0:
        raise ValueError('Speed must be a nonnegative finite number')
    if not policy['modifiersBeforeArmorAndLoad'] or policy['unsupportedRate'] != 'campaign-reduction':
        raise ValueError('Unsupported tactical speed-adjustment policy')
    rate = Fraction(str(speed))
    key = str(rate.numerator) if rate.denominator == 1 else str(speed)
    if key in table:
        return table[key]
    fallback = policy['fallbackReduction']
    if key in fallback['speedByBaseFt']:
        return fallback['speedByBaseFt'][key]
    interval = fallback['roundUpToFt']
    amount = interval * math.ceil(rate * fallback['numerator'] / (fallback['denominator'] * interval))
    return min(speed, amount) if fallback['cannotIncreaseSpeed'] else amount
