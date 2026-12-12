"""The TotM scene kit: one composition receipt for the scene the DM describes.

The theater-of-the-mind scene is composed, not adjudicated: the receipt
names what the canon's own tables say about the scene the caller describes —
illumination x darkvision per viewer, the Listen DC to hear each sound,
shared languages per pair, and the attitude matrix plus reputation
modifiers per pair. Every section reads the baked canon records (their
`source` fields ride along); nothing rolls dice, nothing decides — the DM
calls for the checks. Caller facts stay caller facts: languages and
reputation bonuses arrive as arguments (the languages and reputation
modules derive them from the character build; the kit composes the scene).
"""
from .illumination import visibility

_ACTIVITIES = frozenset({'in-combat-or-speaking', 'moving-at-half-speed',
                         'moving-at-full-speed', 'running-or-charging'})


def _listen_rows(core):
    return {row['id']: row for row in core['mechanics']['listenCheckDCs']['rows']}


def listen_dc(core, *, activity_id, distance_ft=0, obstacle_id=None, move_silently_result=None):
    """The Listen DC to hear an invisible (or merely hidden) creature's sound.

    The canon table (SPECIAL ABILITIES.txt) composes additively: the
    activity row (a fixed DC, or the creature's Move Silently result
    adjusted by the row's modifier — full speed −4, running or charging
    −20, per the canon's own raw text), plus the table's distance row (+1
    per whole 10 feet, the canon's perDistance numbers), plus at most one
    obstacle row (door +5, stone wall +15). The parts ride in the receipt
    so the DM can quote the composition.
    """
    rows = _listen_rows(core)
    if activity_id not in _ACTIVITIES:
        raise ValueError(f'activity_id must be one of {", ".join(sorted(_ACTIVITIES))}')
    row = rows[activity_id]
    if type(distance_ft) is not int or distance_ft < 0:
        raise ValueError('The listening distance is a nonnegative whole number of feet')
    if row['dc']['type'] == 'moveSilentlyResult':
        if type(move_silently_result) is not int:
            raise ValueError(f'{activity_id}: the DC is the creature\'s Move Silently '
                             'check result — provide move_silently_result')
        base = move_silently_result + row['dc']['modifier']
        base_text = (f"Move Silently {move_silently_result}"
                     + (f" {row['dc']['modifier']:+d}" if row['dc']['modifier'] else ''))
    else:
        if move_silently_result is not None:
            raise ValueError(f'{activity_id}: a fixed activity row takes no Move Silently result')
        base = row['dc']['modifier']
        base_text = str(base)
    distance_row = rows['some-distance-away']
    step = distance_row['dc']['feetPerStep']
    per_step = distance_row['dc']['modifierPerStep']
    distance_modifier = (distance_ft // step) * per_step
    parts = [dict(rowId=activity_id,
                  modifier=row['dc']['modifier'] if row['dc']['type'] == 'moveSilentlyResult' else base,
                  baseText=base_text)]
    if distance_modifier:
        parts.append(dict(rowId='some-distance-away', modifier=distance_modifier,
                          baseText=f'+{per_step} per {step} feet'))
    obstacle = None
    if obstacle_id is not None:
        obstacle_row = rows.get(obstacle_id)
        if obstacle_row is None or obstacle_row['dc']['type'] != 'fixed':
            raise ValueError(f'{obstacle_id}: name an obstacle row of the Listen table')
        obstacle = obstacle_row['dc']['modifier']
        parts.append(dict(rowId=obstacle_id, modifier=obstacle,
                          baseText=f"+{obstacle}"))
    return dict(dc=base + distance_modifier + (obstacle or 0), parts=parts,
                distanceFt=distance_ft, obstacleId=obstacle_id,
                source=rows[activity_id]['source'])


def attitude_shift(core, current, desired):
    """The Influencing Attitudes matrix cell: the DC (if any) and its text.

    A diagonal cell ("Hostile → Hostile") is the canon's "Less than N" —
    unreachable, no DC. A "—" cell is no route at all. The DC is the
    interaction check's target; attitudes.improve_attitude applies it.
    """
    matrix = core['skills']['influencingAttitudes']['matrix']
    for attitude in (current, desired):
        if attitude not in matrix:
            raise ValueError(f'Unknown attitude: {attitude}')
    cell = matrix[current][desired]
    return dict(current=current, desired=desired, dc=cell.get('dc'),
                cellText=cell['cellText'], unreachable=bool(cell.get('unreachable')),
                source=core['skills']['influencingAttitudes']['source'])


def shared_languages(a_languages, b_languages):
    """The languages both actors speak, canon order (as the caller lists them)."""
    a = list(a_languages)
    if not all(isinstance(language, str) and language for language in a + list(b_languages)):
        raise ValueError('Languages are non-empty strings')
    return [language for language in a if language in set(b_languages)]


def reputation_interaction(core, *, recognized, opinion=None, reputation_bonus=0,
                           recognizer_int=None):
    """What the canon's reputation rules do to this pair's interaction checks.

    Recognition is the gate: the standard Reputation check DC (the baked
    `check.standardDc`, 25) is whom the DM asks for; an unrecognized
    character's reputation does nothing to the pair — the canon's own
    sentence ("Others present in the encounter are unaffected"). When the
    recognizer knows of the character (Int 5 or higher per the baked
    `recognition.recognizerMinimumInt`): a positive opinion adds the
    character's reputation bonus to Bluff, Diplomacy, Gather Information,
    and Perform; a negative opinion penalizes Bluff and Intimidate by it.
    The skill lists and the minimum Int are the baked canon records.
    """
    catalog = core['characterOptions']['reputation']
    if type(reputation_bonus) is not int or reputation_bonus < 0:
        raise ValueError('The reputation bonus is a nonnegative whole number')
    receipt = dict(recognized=bool(recognized),
                   recognitionCheck=dict(die=catalog['check']['die'],
                                         standardDc=catalog['check']['standardDc'],
                                         compositionText=catalog['check']['compositionText']),
                   skillModifiers={}, source=catalog['recognition']['positiveOpinionText'])
    if not recognized:
        receipt['note'] = "The recognizer has not placed the character — reputation does nothing here."
        return receipt
    minimum = catalog['recognition']['recognizerMinimumInt']
    if recognizer_int is not None and recognizer_int < minimum:
        receipt['note'] = f'The recognizer\'s Intelligence is below {minimum} — reputation does nothing here.'
        return receipt
    if opinion not in ('positive', 'negative'):
        raise ValueError("opinion must be 'positive' or 'negative'")
    skill_ids = (catalog['recognition']['positiveOpinionSkillIds'] if opinion == 'positive'
                 else catalog['recognition']['negativeOpinionSkillIds'])
    amount = reputation_bonus if opinion == 'positive' else -reputation_bonus
    receipt['opinion'] = opinion
    receipt['skillModifiers'] = {skill_id: amount for skill_id in skill_ids}
    return receipt


def compose_scene(core, *, viewers=(), listeners=(), pairs=()):
    """One composition receipt for the whole scene.

    - `viewers`: `[{viewerId, darkvisionFt, sources: [{sourceId, distanceFt,
      withinCone}]}]` — each viewer's own point, the sources' distances
      measured from it; the receipt carries the illumination band and
      whether darkness sits within the viewer's darkvision reach.
    - `listeners`: `[{listenerId, activityId, distanceFt, obstacleId?,
      moveSilentlyResult?}]` — each sound's composed Listen DC and parts.
    - `pairs`: `[{actorIds, aLanguages, bLanguages, attitude?:
      {current, desired}, reputation?: {...}}]` — shared languages, the
      attitude-shift DC when the pair names one, and the reputation
      interaction when the pair names recognition.
    """
    illumination = []
    for viewer in tuple(viewers):
        scene = visibility(core, sources=viewer.get('sources', ()),
                           distance_ft=0, darkvision_ft=viewer.get('darkvisionFt', 0))
        scene['viewerId'] = viewer['viewerId']
        scene.pop('distanceFt')
        illumination.append(scene)
    listening = []
    for listener in tuple(listeners):
        receipt = listen_dc(core, activity_id=listener['activityId'],
                            distance_ft=listener.get('distanceFt', 0),
                            obstacle_id=listener.get('obstacleId'),
                            move_silently_result=listener.get('moveSilentlyResult'))
        receipt['listenerId'] = listener['listenerId']
        listening.append(receipt)
    pairings = []
    for pair in tuple(pairs):
        actors = pair['actorIds']
        if len(actors) != 2 or len(set(actors)) != 2:
            raise ValueError('A pair names two distinct actors')
        composed = dict(actorIds=list(actors),
                        sharedLanguages=shared_languages(pair.get('aLanguages', ()),
                                                         pair.get('bLanguages', ())))
        if pair.get('attitude') is not None:
            composed['attitudeShift'] = attitude_shift(core, pair['attitude']['current'],
                                                       pair['attitude']['desired'])
        if pair.get('reputation') is not None:
            composed['reputation'] = reputation_interaction(core, **pair['reputation'])
        pairings.append(composed)
    return dict(illumination=illumination, listening=listening, pairings=pairings)
