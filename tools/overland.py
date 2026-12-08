"""Overland travel: the day's miles from speed, terrain, path, and hampering.

MOVEMENT & TRAVEL.txt's four tables drive this module: the movement-and-
distance rows (the one-day and one-hour overland rates for each speed), the
terrain multipliers (highway, road or trail, trackless), the hampered-
movement costs (each condition multiplies the movement cost; impassable ends
the journey), and the mounts-and-vehicles rows with the downstream-current
prose. The engine never rolls and never interpolates: a speed between the
table's columns refuses, and the current bonus applies only to the vehicles
whose canon special text states it.

Developing further (the owner's note, 2026-12-07): overland encounters,
random encounter tables, and travel pacing are future work — canon for them
is absent from the corpus, so they stay caller-side until transcribed or
ruled.
"""
from fractions import Fraction

_SPEED_COLUMNS = (15, 20, 30, 40)
_CURRENT_BONUS_MILES_PER_DAY = 42.0
_ROWING_HOURS = 10


def _rules(core):
    return core['mechanics']['overlandMovement']


def _mileage(cell):
    """A bake cell already floated: '12' miles, '3.5', '0.5'."""
    value = float(cell)
    return value


def _terrain_multiplier(rules, terrain, path):
    row = rules['terrainById'].get(terrain.casefold())
    if row is None:
        raise ValueError(f'Unknown terrain: {terrain} (the table has {sorted(rules["terrainById"])})')
    multiplier = row['multiplier'].get(path)
    if multiplier is None:
        raise ValueError(f'Unknown path: {path} (highway, road-or-trail, trackless)')
    return multiplier, row


def _hampered_factor(rules, hampered):
    factor = Fraction(1)
    rows = []
    for condition in tuple(hampered):
        row = rules['hamperedById'].get(condition.casefold())
        if row is None:
            raise ValueError(f'Unknown hampered condition: {condition} '
                             f'(the table has {sorted(rules["hamperedById"])})')
        if row['additionalCost'] is None:
            raise ValueError(f'{row["condition"]} is impassable — the journey ends here')
        # A multiplied movement cost covers less ground: x2 cost is half the miles.
        factor *= Fraction(1) / Fraction(row['additionalCost']).limit_denominator(20)
        rows.append(row)
    return float(factor), rows


def _mount_row(rules, mount):
    row = next((entry for entry in rules['mountsAndVehicles']
                if entry['name'].casefold() == mount.casefold()), None)
    if row is None:
        raise ValueError(f'Unknown mount or vehicle: {mount}')
    return row


def travel_day(core, *, terrain, path='road-or-trail', hampered=(), speed_ft=None,
               mount=None, downstream_current=False):
    """Miles in a standard 8-hour travel day on foot, or a mount's listed day.

    Pass `speed_ft` (one of the table's four columns) for foot travel, or
    `mount` (a mounts-and-vehicles row name) for the mounted or vehicular
    rate. Terrain and path multiply; each hampered condition multiplies the
    cost again. `downstream_current` applies the boat prose only to the
    vessels whose special text states it — the rowed-and-floated boats gain
    the canon's additional 42 miles (ten hours rowed, fourteen more floating
    with the current, at the typical 3 mph); it refuses for anything else.
    """
    rules = _rules(core)
    multiplier, terrain_row = _terrain_multiplier(rules, terrain, path)
    hampered_factor, hampered_rows = _hampered_factor(rules, hampered)
    if (speed_ft is None) == (mount is None):
        raise ValueError('Travel by foot speed or by a named mount — exactly one')
    if mount is not None:
        row = _mount_row(rules, mount)
        base_day, base_hour = row['perDayMiles'], row['perHourMiles']
        source = row['source']
        label = row['name']
        if downstream_current and (row['kind'] != 'ship'
                                   or not (row['special'] or '').startswith('Rafts, barges, keelboats')):
            raise ValueError('The downstream-current prose applies only to rafts, barges, '
                             'keelboats, and rowboats')
    else:
        if speed_ft not in _SPEED_COLUMNS:
            raise ValueError(f'The overland table covers speeds {_SPEED_COLUMNS} — '
                             f'{speed_ft} refuses rather than interpolate')
        day_rows = rules['speeds'].get('one day (overland)', {}).get('walk')
        hour_rows = rules['speeds'].get('one hour (overland)', {}).get('walk')
        if day_rows is None or hour_rows is None:
            raise ValueError('The movement-and-distance table is missing its overland rows')
        base_day = _mileage(day_rows['bySpeedFt'][str(speed_ft)])
        base_hour = _mileage(hour_rows['bySpeedFt'][str(speed_ft)])
        source = day_rows['source']
        label = f'{speed_ft}-foot speed'
    miles_per_day = base_day * multiplier * hampered_factor
    receipt = dict(label=label, milesPerDay=miles_per_day,
                   baseMilesPerDay=base_day, baseMilesPerHour=base_hour,
                   terrain=terrain_row['terrain'], path=path,
                   terrainMultiplier=multiplier, hamperedFactor=hampered_factor,
                   hampered=[row['condition'] for row in hampered_rows],
                   source=source)
    if downstream_current:
        receipt['downstreamCurrent'] = dict(
            additionalMilesPerDay=_CURRENT_BONUS_MILES_PER_DAY,
            note='Ten hours rowed plus fourteen hours floating with the typical '
                 '3-mph current, per the vehicle\'s special text')
        miles_per_day += _CURRENT_BONUS_MILES_PER_DAY
        receipt['milesPerDay'] = miles_per_day
    return receipt


def travel_hour(core, *, terrain, path='road-or-trail', hampered=(), speed_ft=None,
                mount=None):
    """Miles in one hour, from the same tables (foot speeds only refuse
    off-table speeds; mounts carry their own per-hour rate)."""
    rules = _rules(core)
    multiplier, terrain_row = _terrain_multiplier(rules, terrain, path)
    hampered_factor, hampered_rows = _hampered_factor(rules, hampered)
    if (speed_ft is None) == (mount is None):
        raise ValueError('Travel by foot speed or by a named mount — exactly one')
    if mount is not None:
        row = _mount_row(rules, mount)
        base_hour = row['perHourMiles']
        source = row['source']
        label = row['name']
    else:
        if speed_ft not in _SPEED_COLUMNS:
            raise ValueError(f'The overland table covers speeds {_SPEED_COLUMNS} — '
                             f'{speed_ft} refuses rather than interpolate')
        hour_rows = rules['speeds'].get('one hour (overland)', {}).get('walk')
        if hour_rows is None:
            raise ValueError('The movement-and-distance table is missing its overland rows')
        base_hour = _mileage(hour_rows['bySpeedFt'][str(speed_ft)])
        source = hour_rows['source']
        label = f'{speed_ft}-foot speed'
    return dict(label=label, milesPerHour=base_hour * multiplier * hampered_factor,
                baseMilesPerHour=base_hour, terrain=terrain_row['terrain'], path=path,
                terrainMultiplier=multiplier, hamperedFactor=hampered_factor,
                hampered=[row['condition'] for row in hampered_rows], source=source)
