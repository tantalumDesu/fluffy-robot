"""Illumination: the light-source table read against the scene the caller
describes.

MOVEMENT & TRAVEL.txt's Table: LIGHT SOURCES AND ILLUMINATION is the canon —
bright and shadowy radii for the objects and the spells, durations, and the
bullseye-lantern cone note. Context-aware by design: the caller describes
the scene (which sources are lit, how far away each is, whether the viewer
stands within a cone source's spread) and the machine answers what the
illumination is *there* — the best band wins (bright over shadowy over
darkness), cone sources only cover their cone, and a candle's shadowy-only
nature is the canon's own special text. Darkvision composes at the caller's
scene: the receipt names whether darkness applies within the viewer's
darkvision reach; the combat concealment consequences stay with the combat
machines, which own the miss-chance rules.
"""


def light_profile(core, source_id):
    """One baked light-source row, validated."""
    row = core['mechanics']['illumination']['sourcesById'].get(source_id)
    if row is None:
        raise ValueError(f'Unknown light source: {source_id}')
    return dict(row)


def illumination_at(core, *, sources, distance_ft):
    """The illumination band at one point of the scene.

    `sources` describes each lit source: `sourceId` (a baked row),
    `distanceFt` (from the point), and `withinCone` (True by default; False
    places the point outside a cone source's spread). Bright beats shadowy;
    shadowy beats darkness. A source whose bright radius is None (the
    candle) contributes shadowy only — its special text is the canon's own.
    """
    if type(distance_ft) is not int or distance_ft < 0:
        raise ValueError('The point distance is a nonnegative whole number of feet')
    bright_from, shadowy_from, considered = [], [], []
    for source in tuple(sources):
        scene = dict(source)
        source_id = scene.get('sourceId')
        row = core['mechanics']['illumination']['sourcesById'].get(source_id)
        if row is None:
            raise ValueError(f'Unknown light source: {source_id}')
        distance = scene.get('distanceFt')
        if type(distance) is not int or distance < 0:
            raise ValueError(f'{source_id}: the source distance is a nonnegative whole number of feet')
        if row['cone'] and not scene.get('withinCone', True):
            considered.append(dict(sourceId=source_id, applies=False,
                                   reason='outside the cone'))
            continue
        applies = False
        if row['brightRadiusFt'] is not None and distance <= row['brightRadiusFt']:
            bright_from.append(source_id)
            applies = True
        elif distance <= row['shadowyRadiusFt']:
            shadowy_from.append(source_id)
            applies = True
        considered.append(dict(sourceId=source_id, applies=applies,
                               brightRadiusFt=row['brightRadiusFt'],
                               shadowyRadiusFt=row['shadowyRadiusFt'],
                               distanceFt=distance))
    band = 'bright' if bright_from else 'shadowy' if shadowy_from else 'none'
    return dict(band=band, distanceFt=distance_ft,
                brightFrom=bright_from, shadowyFrom=shadowy_from,
                considered=considered)


def visibility(core, *, sources, distance_ft, darkvision_ft=0):
    """Illumination plus the viewer's darkvision reach, as scene facts.

    In bright or shadowy light the point is seen; in darkness it is seen
    only within the viewer's darkvision reach. The receipt carries the facts
    (band, darkvisionApplies) — what concealment a shadowy or darkened
    target grants is the combat machines' ruling, not this module's.
    """
    if type(darkvision_ft) is not int or darkvision_ft < 0:
        raise ValueError('Darkvision reach is a nonnegative whole number of feet')
    scene = illumination_at(core, sources=sources, distance_ft=distance_ft)
    scene['darkvisionFt'] = darkvision_ft
    scene['darkvisionApplies'] = scene['band'] == 'none' and distance_ft <= darkvision_ft
    return scene
