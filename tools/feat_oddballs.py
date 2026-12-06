"""The class-support and oddball feat machines: the final transcription slice.

Each machine carries its feat's verbatim contribution, parsing tables from
the feat's own baked text where the prose is a table (Track's surface DCs,
Leadership's score/cohort/followers tables) and stating the facts the caller
composes elsewhere. Dice, recruitment, and in-world choices stay table-side;
a machine raises on absent prerequisites or unreadable tables rather than
guessing. Canon: FEATS.txt, SKILLS.txt.
"""
import re


def _text(core, feat_id):
    return core['feats']['byId'][feat_id]['text']


def _takes(core, feat_ids, feat_id):
    return sum(1 for owned in (feat_ids or ()) if owned == feat_id)


def _owns(core, feat_ids, feat_id):
    return feat_id in set(feat_ids or ())


# ---------------------------------------------------------------- Track

def track_plan(core):
    """The Survival tracking plan: surface DCs and the pace/condition modifiers.

    The feat's own prose is the table; the parser fails closed if the baked
    text loses it. Without the feat, Survival can follow only DC 10 or lower.
    """
    text = _text(core, 'track')
    pairs = re.findall(r'(Very soft ground|Soft ground|Firm ground|Hard ground)\t(\d+)(?=\t|\n)', text)
    surfaces = {name: int(dc) for name, dc in pairs}
    if set(surfaces) != {'Very soft ground', 'Soft ground', 'Firm ground', 'Hard ground'}:
        raise ValueError('The Track surface table is unreadable from the baked text')
    size_rows = re.findall(r'(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal)\t([+\u2013-]\d+)', text)
    size_modifiers = {'fine': 8, 'diminutive': 4, 'tiny': 2, 'small': 1, 'medium': 0,
                      'large': -1, 'huge': -2, 'gargantuan': -4, 'colossal': -8}
    for size, value in size_rows:
        size_modifiers[size.lower()] = int(value.replace('\u2013', '-'))
    if len(size_rows) < 9:
        raise ValueError('The Track size-modifier table is unreadable from the baked text')
    return dict(survivalDcBySurface=surfaces,
                paceModifiers=dict(halfSpeed=0, normalSpeed=-5, doubleSpeed=-20),
                groupModifierPerThreeCreatures=-1,
                sizeModifierByLargestCreature=size_modifiers,
                perDaySinceTrailMade=1, perHourOfRain=1, freshSnowCoverSinceMade=10,
                visibilityModifiers=dict(overcastOrMoonlessNight=6, moonlight=3,
                                         fogOrPrecipitation=3),
                hidesTrailAtHalfSpeed=5,
                retry=dict(outdoors='1 hour', indoors='10 minutes'),
                withoutFeat=dict(maximumFollowDc=10),
                passWithoutTraceBlocks=True)


def track_gate(core, feat_ids):
    """Only a ranger or a Track owner may follow tracks above DC 10."""
    if not _owns(core, feat_ids, 'track'):
        raise ValueError('Following tracks above DC 10 requires the Track feat '
                         '(or the ranger class)')


# ------------------------------------------------------------ Leadership

_ROW = re.compile(r'^(1 or lower|\d+|25 or higher)\t(—|\d+(?:st|nd|rd|th))'
                  r'((?:\t(?:—|\d+)){0,6})$', re.M)


def leadership_plan(core, character_level, charisma_modifier, *, modifiers=(),
                    cohort_kills=0, has_companion=False, has_stronghold=False,
                    moves_around_a_lot=False,
                    recruiting_alignment_difference=False):
    """The Leadership score, cohort level, and follower counts, from the table.

    The base score is level plus the Charisma modifier; the feat's own tables
    (reputation, cohort attraction, follower attraction) supply the modifiers
    the caller declares. The cohort may not exceed the score's cohort level
    and must be two or more levels below the leader.
    """
    text = _text(core, 'leadership')
    rows = _ROW.findall(text)
    if len(rows) < 20:
        raise ValueError('The Leadership score table is unreadable from the baked text')
    table = {}
    for key, cohort, follower_cells in rows:
        followers = [int(cell) for cell in follower_cells.split('\t') if cell and cell != '—']
        cohort_level = None if cohort == '—' else int(re.sub(r'(st|nd|rd|th)$', '', cohort))
        if key == '1 or lower':
            table['1-or-lower'] = dict(cohortLevel=None, followersByLevel={})
            continue
        level = int(key) if key != '25 or higher' else 25
        table['25-or-higher' if level == 25 else str(level)] = dict(
            cohortLevel=cohort_level, followersByLevel=dict(enumerate(followers, start=1)))
    reputation_values = {'great-renown': 2, 'fairness-and-generosity': 1, 'special-power': 1,
                         'failure': -1, 'aloofness': -1, 'cruelty': -2}
    score = character_level + charisma_modifier
    applied = []
    for modifier in modifiers or ():
        if modifier not in reputation_values:
            raise ValueError(f'Unknown leadership modifier: {modifier}')
        score += reputation_values[modifier]
        applied.append([modifier, reputation_values[modifier]])
    if has_companion:
        score -= 2
        applied.append(['has-a-familiar-special-mount-or-animal-companion', -2])
    if recruiting_alignment_difference:
        score -= 1
        applied.append(['recruits-a-cohort-of-a-different-alignment', -1])
    if cohort_kills:
        score -= cohort_kills * 2
        applied.append(['caused-the-death-of-a-cohort', -2 * cohort_kills])
    if has_stronghold:
        score += 2
        applied.append(['has-a-stronghold-base-of-operations-guildhouse-or-the-like', 2])
    if moves_around_a_lot:
        score -= 1
        applied.append(['moves-around-a-lot', -1])
    entry = table['1-or-lower'] if score < 2 else (
        table['25-or-higher'] if score >= 25 else table[str(score)])
    cohort_level = entry['cohortLevel']
    return dict(leadershipScore=score,
                appliedModifiers=applied,
                cohortLevel=cohort_level,
                maximumCohortLevel=(None if cohort_level is None
                                    else min(cohort_level, character_level - 2)),
                followersByLevel=entry['followersByLevel'],
                cohortAlignmentMayNotBeOpposedOnOneAxis=True)


# ------------------------------------------------------- Rage and smite

def terrifying_rage_context(core, *, character_level, intimidate_total):
    """The fear aura while raging (terrifying-rage).

    Any enemy that views the raging character makes a Will save opposed by
    the Intimidate check: panicked at fewer HD than the character level,
    shaken at HD equal to or up to twice the level, unaffected above twice
    the level. Duration 4d6 rounds.
    """
    text = _text(core, 'terrifying-rage')
    match = re.search(r'(\d+d\d+) rounds', text)
    if not match:
        raise ValueError('The terrifying-rage duration is unreadable')
    return dict(opposingCheck=dict(kind='will-save', opposedBy='intimidate'),
                outcomeByHitDice=dict(panicked=dict(maximum='less-than-character-level',
                                                    threshold=character_level),
                                      shaken=dict(maximum='up-to-twice-character-level',
                                                  threshold=character_level * 2)),
                durationDice=match[1], characterLevel=character_level,
                intimidateTotal=intimidate_total)


def great_smiting_damage(core, feat_ids):
    """A successful smite adds twice the level per take; takings stack as
    repeated doublings (two doublings equal a tripling)."""
    takes = _takes(core, feat_ids, 'great-smiting')
    if not takes:
        raise ValueError('great-smiting requires the great-smiting feat')
    return dict(levelMultiplier=takes + 1, takes=takes,
                stacksByRepeatedDoublings=True)


# -------------------------------------------------------------- Turning

def improved_turning_level(core, feat_ids, class_levels, *, fallen_class_ids=()):
    """Turn or rebuke as if one level higher (improved-turning)."""
    from .class_abilities import turning_levels
    if not _owns(core, feat_ids, 'improved-turning'):
        raise ValueError('improved-turning requires the improved-turning feat')
    effective = turning_levels(core, class_levels, fallen_class_ids=fallen_class_ids)
    if not effective:
        raise ValueError('improved-turning requires the ability to turn or rebuke')
    return dict(effectiveLevelBonus=1, turningLevel=effective,
                improvedTurningLevel=effective + 1)


def planar_turning_facts(core, feat_ids, *, turning_undead=True):
    """Turn or rebuke outsiders as undead (planar-turning).

    An outsider's effective turn resistance equals half its spell resistance,
    rounded down. Turning undead turns (or destroys) evil outsiders and
    rebukes (or commands) nonevil outsiders; rebuking undead inverts the
    split.
    """
    if not _owns(core, feat_ids, 'planar-turning'):
        raise ValueError('planar-turning requires the planar-turning feat')
    return dict(outsidersAffected='as-undead',
                turnResistanceFromSpellResistance='half-round-down',
                channel=dict(turnsEvilOutsiders=turning_undead,
                             rebukesNonevilOutsiders=turning_undead,
                             rebukesEvilOutsiders=not turning_undead,
                             turnsNonevilOutsiders=not turning_undead))


# ------------------------------------------------------ The stacking +1s

def improved_favored_enemy_bonus(core, feat_ids, *, character_level):
    """Add +1 to the favored-enemy skill bonuses and damage rolls per take."""
    takes = _takes(core, feat_ids, 'improved-favored-enemy')
    if not takes:
        raise ValueError('improved-favored-enemy requires the improved-favored-enemy feat')
    from .class_abilities import epic_take_cap
    cap = epic_take_cap(character_level)
    if takes > cap:
        raise ValueError(
            f'improved-favored-enemy takes exceed the epic feat rate: '
            f'{takes} takes need {21 + 3 * (takes - 1)} character levels at one '
            f'epic feat every three levels; the character is {character_level}')
    return dict(bonusPerTake=1, takes=takes, totalBonus=takes,
                appliesTo=('bluff', 'listen', 'sense-motive', 'spot', 'survival', 'damage'),
                appliesToAllFavoredEnemies=True)


def improved_sneak_attack_dice(core, feat_ids, class_dice, *, character_level):
    """Add +1d6 per take to the sneak-attack damage (improved-sneak-attack)."""
    takes = _takes(core, feat_ids, 'improved-sneak-attack')
    if not takes:
        raise ValueError('improved-sneak-attack requires the improved-sneak-attack feat')
    from .class_abilities import epic_take_cap
    cap = epic_take_cap(character_level)
    if takes > cap:
        raise ValueError(
            f'improved-sneak-attack takes exceed the epic feat rate: '
            f'{takes} takes need {21 + 3 * (takes - 1)} character levels at one '
            f'epic feat every three levels; the character is {character_level}')
    return dict(classDice=class_dice, takes=takes, totalDice=class_dice + takes,
                stacks=True)


def improved_counterspell_plan(core, feat_ids, *, counter_spell_level=0):
    """Counter a spell with one of the same school one or more levels higher
    (improved-counterspell); the normal rule keeps the level match."""
    improved = _owns(core, feat_ids, 'improved-counterspell')
    return dict(sameSchoolRequired=True,
                sameOrDesignatedSpellOnly=not improved,
                mayCounterWithHigherLevel=improved,
                counterSpellLevel=counter_spell_level)


# ------------------------------------------------- Bardic and wild shape

def lasting_inspiration_durations(core, feat_ids, post_song_rounds_by_song):
    """Bardic music inspiration effects last ten times as long after the
    singing stops (lasting-inspiration); abilities with no post-song duration
    are unchanged."""
    if not _owns(core, feat_ids, 'lasting-inspiration'):
        raise ValueError('lasting-inspiration requires the lasting-inspiration feat')
    return dict(multiplierAfterStopping=10,
                durationsBySong={song: rounds * 10 for song, rounds in
                                 post_song_rounds_by_song.items()},
                noPostSongDurationUnchanged=True)


def natural_spell_gate(core, feat_ids):
    """Cast in wild shape (natural-spell): verbal and somatic components
    complete in the form's noises and gestures, and melded material
    components and focuses are still usable."""
    if not _owns(core, feat_ids, 'natural-spell'):
        raise ValueError('Casting while wild-shaped requires the natural-spell feat')
    return dict(castingInWildShape=True, substitutedComponents=True,
                meldedComponentsUsable=True)


# ---------------------------------------------------- Creature oddballs

def multiattack_adjustments(core, feat_ids, *, secondary_attack_ids=(), normal_penalty=-5):
    """Secondary natural attacks take −2 instead of −5 (multiattack)."""
    if not _owns(core, feat_ids, 'multiattack'):
        raise ValueError('multiattack requires the multiattack feat')
    return {attack_id: dict(normalPenalty=normal_penalty, withFeat=-2,
                            improvement=normal_penalty + 2)
            for attack_id in secondary_attack_ids}


def flyby_attack_plan(core, feat_ids, *, has_fly_speed):
    """Move (including a dive) and take a standard action at any point during
    the move; no second move action that round (flyby-attack)."""
    if not _owns(core, feat_ids, 'flyby-attack'):
        raise ValueError('flyby-attack requires the flyby-attack feat')
    if not has_fly_speed:
        raise ValueError('flyby-attack requires a fly speed')
    return dict(standardDuringMove=True, diveAllowed=True,
                secondMoveActionThisRound=False)


def wingover_plan(core, feat_ids, *, has_fly_speed, used_this_round=False):
    """Once per round while airborne, turn up to 180 degrees beyond the turns
    maneuverability allows; no altitude gain in that round, diving allowed
    (wingover)."""
    if not _owns(core, feat_ids, 'wingover'):
        raise ValueError('wingover requires the wingover feat')
    if not has_fly_speed:
        raise ValueError('wingover requires a fly speed')
    if used_this_round:
        raise ValueError('The wingover has already been used this round')
    return dict(maximumTurnDegrees=180, ignoresManeuverabilityLimits=True,
                oncePerRound=True, altitudeGainThisRound=False, diveAllowed=True)
