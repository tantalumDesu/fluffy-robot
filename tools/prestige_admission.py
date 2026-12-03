"""Prestige-class admission: typed entry requirements with narrative review.

Prestige entry requirements are typed data on each prestige class record
(``requirements`` with ``parsed`` kinds). This module evaluates them against
a level-time snapshot, mirroring the feat-selection contract:

- a contradictory fact fails (``ineligible``),
- an absent fact is unknown (``needs-review``),
- narrative or unsupported clauses never silently pass.

Narrative clauses (unparsed ``Special`` rows and the archmage five-schools
knowledge detail) surface as ``needs-review`` for DM confirmation. The
eldritch-knight "proficient with all martial weapons" row is a statement
of the class's own granted proficiency, not an entry gate (CANON-AUDIT.md),
and is skipped. The arcane-trickster sneak-attack row is evaluated from the
snapshot's sneak-attack dice when available.

Snapshot fields (each optional; absent means unknown, an explicit empty
collection means known absent):

- ``raceId``, ``alignmentId``, ``baseAttackBonus``, ``sneakAttackDice``
- ``skillRanks``: purchased ranks keyed by skill identifier
- ``abilityScores``: lowercase stat scores, for slot-gated casting checks
- ``feats``: owned feat picks (``featId`` plus ``choices``), including
  racial, class, and domain grants
- ``spellcastingLevels``: replayed casting tracks (``spellcasting_levels``)
- ``knownSpellIdsByClassId``: known spells per track, with wizard spellbook
  and ``wizardLearning`` contents merged into the ``wizard`` track by the
  caller (mirroring ``active_spellbooks``; damaged pages excluded)
- ``languages``: tracked language state from ``languages.known_languages``
  (a dict with ``spoken`` and source categories — a complete fact) or, for
  legacy characters, an explicit spoken-language list plus ``skillRanks``
  ``speak-language:`` keys (partial facts, review only)

The corpus carries the adjudication policy for every requirement row: unparsed
rows carry ``admission.kind`` (``sneak-attack-dice`` with ``minimumDice``,
``restates-class-grant`` rows are skipped, anything else is a DM declaration),
enriched parsed rows carry ``schoolKnowledge`` (``schools`` and
``minimumSpellLevel``) or the dragon-disciple ``anyNonDragon`` /
``excludedRaceIds`` race shape. Kinds the evaluator does not know stay review.

Full-list prepared casters (``prepares`` tracks outside the known-spell
tables, excluding the wizard book and any track whose spellcasting record
carries a ``knownSpellLedger`` such as the magewright's mastery) know their
whole list: they satisfy known-spell and school requirements from list spells
up to their highest castable level, gated by casting-ability slots via
``slot_budget``.

``replay_level_history`` stays structural and never enforces admission;
``record_level_choices`` enforces on every recorded prestige level, with
narrative clauses gated by the same ``dmConfirmation`` pattern as feats.
"""

if __package__:
    from .skill_rules import slug
    from .spellcasting import slot_budget
else:
    from skill_rules import slug
    from spellcasting import slot_budget


def _classes(core):
    return {record['id']: record for record in core['progression']['classes']}


def _feat_name_map(core):
    return {record['name'].casefold(): key for key, record in core['feats']['byId'].items()}


def _owns(picks, feat_id, choice_key=None, choice_value=None):
    """True/False when picks are known, None when the choice is unverifiable."""
    if picks is None:
        return None
    for pick in picks:
        if pick.get('featId') != feat_id:
            continue
        if choice_key is None:
            return True
        value = (pick.get('choices') or {}).get(choice_key)
        if value is None:
            return None
        if choice_value is None or value == choice_value:
            return True
    return False


def _check_feat_text(core, text, picks, feat_names):
    """Evaluate one parsed feat string. Returns True/False/None."""
    raw = text.strip()
    # Loremaster's second clause is prefixed with "plus".
    if raw.casefold().startswith('plus '):
        raw = raw[5:].strip()
    normalized = raw.casefold()
    feats_by_id = core['feats']['byId']

    # Simple feat names (catalog names are uppercase; compare casefolded).
    if normalized in feat_names:
        return _owns(picks, feat_names[normalized])

    # Weapon Focus (longbow or shortbow)
    if normalized.startswith('weapon focus ('):
        if picks is None:
            return None
        wanted = {'weapon:longbow', 'weapon:shortbow',
                  'weapon:longbow-composite', 'weapon:shortbow-composite'}
        outcome = False
        for pick in picks:
            if pick.get('featId') != 'weapon-focus':
                continue
            value = (pick.get('choices') or {}).get('weaponId')
            if value is None:
                outcome = None
            elif value in wanted:
                return True
        return outcome

    # Skill Focus (Spellcraft) / Skill Focus (Knowledge [any individual ...])
    if normalized.startswith('skill focus ('):
        if picks is None:
            return None
        inner = raw[raw.find('(') + 1:raw.rfind(')')].strip()
        if inner.casefold() == 'spellcraft':
            return _owns(picks, 'skill-focus', 'skillId', 'spellcraft')
        if 'knowledge' in inner.casefold():
            outcome = False
            for pick in picks:
                if pick.get('featId') != 'skill-focus':
                    continue
                value = (pick.get('choices') or {}).get('skillId')
                if value is None:
                    outcome = None
                elif isinstance(value, str) and value.startswith('knowledge:'):
                    return True
            return outcome
        return None

    # Spell Focus in two schools of magic
    if normalized == 'spell focus in two schools of magic':
        if picks is None:
            return None
        schools = set()
        for pick in picks:
            if pick.get('featId') != 'spell-focus':
                continue
            value = (pick.get('choices') or {}).get('schoolId')
            if value is None:
                return None
            schools.add(value)
        return len(schools) >= 2

    # Spell Focus (conjuration)
    if normalized == 'spell focus (conjuration)':
        return _owns(picks, 'spell-focus', 'schoolId', 'conjuration')

    # Any metamagic feat
    if normalized == 'any metamagic feat':
        if picks is None:
            return None
        return any(feats_by_id.get(pick.get('featId'), {}).get('category', '').casefold() == 'metamagic'
                   for pick in picks)

    # Any three metamagic or item creation feats
    if normalized == 'any three metamagic or item creation feats':
        if picks is None:
            return None
        owned = {pick.get('featId') for pick in picks}
        count = sum(1 for feat_id in owned
                    if feats_by_id.get(feat_id, {}).get('category', '').casefold()
                    in ('metamagic', 'item creation'))
        return count >= 3

    return None


def _spell_catalog(core):
    return {spell['id']: spell for spell in core['magic']['spells']}


def _spell_level_on_track(spell, list_id):
    for entry in spell.get('lists', ()):
        if entry.get('listId') == list_id:
            return entry.get('level')
    return None


def _track_list_id(core, track):
    record = _classes(core).get(track)
    if record is None:
        return track
    return (record.get('spellcasting') or {}).get('spellListId', track)


def _highest_castable_full_list(core, track, casting_levels, ability_scores):
    """Highest castable spell level for a full-list prepared track, else None."""
    record = _classes(core).get(track)
    if record is None:
        return None
    casting = record.get('spellcasting') or {}
    # Ledger-driven tracks (known-spell tables, the wizard's spellbook, or a
    # typed ledger such as the magewright's mastery) never know the full list.
    if (casting.get('knownSpellLedger') or track in core['magic']['ordinarySpellsKnown']
            or core['magic']['wizardSpellbook'].get('classId') == track
            or not casting.get('prepares') or casting.get('source') != 'own'):
        return None
    effective = casting_levels.get(track) if casting_levels is not None else None
    if not effective or ability_scores is None:
        return None
    ability = (casting.get('abilityStat') or '').lower()
    score = ability_scores.get(ability)
    if score is None:
        return None
    try:
        budget = slot_budget(core, track, effective, score)
    except (ValueError, KeyError):
        return None
    return max((level for pool, level in budget if pool == 'regular'), default=None)


def _casting_can_cast(core, track, effective_level, min_spell_level, ability_scores):
    """True/False/None: can this track cast the required spell level?"""
    if effective_level is None:
        return None
    if min_spell_level is None:
        return effective_level >= 1
    if ability_scores is None:
        return None
    record = _classes(core).get(track)
    if record is None:
        return None
    casting = record.get('spellcasting') or {}
    ability = (casting.get('abilityStat') or '').lower()
    score = ability_scores.get(ability)
    if score is None:
        return None
    try:
        budget = slot_budget(core, track, effective_level, score)
    except (ValueError, KeyError):
        return None
    return ('regular', min_spell_level) in budget


def _check_casting_entries(core, entries, snapshot, spell_catalog, label_check):
    """Evaluate the ``casting`` rows of one spellcasting requirement."""
    casting_levels = snapshot.get('spellcastingLevels')
    ability_scores = snapshot.get('abilityScores')
    known = snapshot.get('knownSpellIdsByClassId')
    for entry in entries:
        want_type, want_method = entry.get('type'), entry.get('method')
        min_level = entry.get('minSpellLevel')
        if casting_levels is None:
            label_check(None)
            continue
        outcomes = []
        for track, effective in casting_levels.items():
            record = _classes(core).get(track)
            if record is None:
                outcomes.append(None)
                continue
            casting = record.get('spellcasting') or {}
            if want_type is not None and casting.get('kind') != want_type:
                outcomes.append(False)
                continue
            if want_method == 'spontaneous' and not casting.get('spontaneous'):
                outcomes.append(False)
                continue
            outcomes.append(_casting_can_cast(core, track, effective, min_level, ability_scores))
        if True in outcomes:
            label_check(True)
        elif None in outcomes:
            label_check(None)
        else:
            label_check(False)


def _check_known_spells(core, spell_ids, snapshot, spell_catalog, check):
    """Each required spell must be known or castable from a full list."""
    known = snapshot.get('knownSpellIdsByClassId')
    for spell_id in spell_ids:
        label = f'Knows {spell_id}'
        if known is not None and any(spell_id in ids for ids in known.values()):
            check(True, label)
            continue
        spell = spell_catalog.get(spell_id)
        if spell is None or known is None or snapshot.get('spellcastingLevels') is None \
                or snapshot.get('abilityScores') is None:
            check(None, label)
            continue
        castable = False
        for track in snapshot['spellcastingLevels']:
            highest = _highest_castable_full_list(core, track, snapshot['spellcastingLevels'],
                                                  snapshot['abilityScores'])
            if highest is None:
                continue
            level = _spell_level_on_track(spell, _track_list_id(core, track))
            if level is not None and level <= highest:
                castable = True
                break
        check(castable, label)


def _check_school_spells(core, parsed, snapshot, spell_catalog, label_check):
    """A school-count requirement with its optional minimum spell level.

    Counts distinct spells of the school that are known on a track's list,
    plus (for full-list prepared tracks) list spells within the highest
    castable level. The optional level minimum applies to at least one
    counted spell.
    """
    school = parsed['school'].casefold()
    minimum = parsed['minSpellsOfSchool']
    # Loremaster's untyped casting row carries the "one of which" level.
    min_level = next((entry.get('minSpellLevel') for entry in parsed.get('casting', ())
                      if entry.get('type') is None), None)
    known = snapshot.get('knownSpellIdsByClassId')
    if known is None:
        label_check(None)
        return
    distinct = set()
    best_level = None
    for track, ids in known.items():
        list_id = _track_list_id(core, track)
        for spell_id in ids:
            spell = spell_catalog.get(spell_id)
            if spell is None or spell.get('school', '').casefold() != school:
                continue
            level = _spell_level_on_track(spell, list_id)
            if level is None:
                continue
            distinct.add(spell_id)
            best_level = level if best_level is None else max(best_level, level)
    casting_levels, ability_scores = snapshot.get('spellcastingLevels'), snapshot.get('abilityScores')
    if casting_levels is not None and ability_scores is not None:
        for track in casting_levels:
            highest = _highest_castable_full_list(core, track, casting_levels, ability_scores)
            if highest is None:
                continue
            list_id = _track_list_id(core, track)
            for spell in spell_catalog.values():
                if spell.get('school', '').casefold() != school:
                    continue
                level = _spell_level_on_track(spell, list_id)
                if level is not None and level <= highest:
                    distinct.add(spell['id'])
                    best_level = level if best_level is None else max(best_level, level)
    if len(distinct) < minimum:
        label_check(False)
    elif min_level is not None and (best_level is None or best_level < min_level):
        label_check(False)
    else:
        label_check(True)


def _check_school_knowledge(core, requirement, snapshot, spell_catalog, label_check):
    """Typed ``schoolKnowledge`` row: distinct schools with spells at a minimum level.

    Schools are counted from known spells on each track's list (the archmage's
    "knowledge of 5th-level or higher spells from at least five schools").
    """
    block = requirement['schoolKnowledge']
    minimum_level, wanted = block['minimumSpellLevel'], block['schools']
    known = snapshot.get('knownSpellIdsByClassId')
    if known is None:
        label_check(None)
        return
    schools = set()
    for track, ids in known.items():
        list_id = _track_list_id(core, track)
        for spell_id in ids:
            spell = spell_catalog.get(spell_id)
            if spell is None:
                continue
            level = _spell_level_on_track(spell, list_id)
            if level is not None and level >= minimum_level:
                schools.add(spell.get('school', '').casefold())
    label_check(len(schools) >= wanted)


def evaluate_prestige_requirements(core, class_id, snapshot):
    """Evaluate one prestige class's typed requirements against a snapshot.

    Returns (failed, review) label lists. Absent facts are review,
    contradictory facts fail, narrative clauses never silently pass.
    """
    classes = _classes(core)
    if class_id not in classes:
        raise ValueError(f'Unknown class: {class_id!r}')
    record = classes[class_id]
    if record['type'] != 'prestige':
        return [], []
    snapshot = snapshot or {}
    failed, review = [], []

    def check(value, label):
        if value is None:
            review.append(label)
        elif not value:
            failed.append(label)

    def label_check(label):
        return lambda value: check(value, label)

    feat_names = _feat_name_map(core)
    picks = None if snapshot.get('feats') is None else list(snapshot['feats'])
    spell_catalog = _spell_catalog(core)

    for req in record.get('requirements', ()):
        label = req.get('label', 'Requirement')
        text = req.get('text', '')
        parsed = req.get('parsed')
        if parsed is None:
            # Deliberately unparsed adjudication clauses carry their policy
            # in the corpus (`admission.kind`, stamped at build time).
            admission = req.get('admission') or {}
            policy = admission.get('kind')
            if policy == 'sneak-attack-dice':
                dice = snapshot.get('sneakAttackDice')
                check(None if dice is None else dice >= admission['minimumDice'], text)
            elif policy == 'restates-class-grant':
                continue
            else:
                check(None, text)
            continue

        kind = parsed.get('kind')
        if kind == 'race':
            race_id = snapshot.get('raceId')
            if race_id is None:
                check(None, text)
                continue
            normalized = race_id.casefold().replace('_', '-')
            if parsed.get('anyNonDragon'):
                # "Any nondragon (cannot already be a half-dragon)": typed at
                # build time with the excluded race ids.
                check(normalized not in {race.casefold().replace('_', '-')
                                         for race in parsed.get('excludedRaceIds', ())}, text)
                continue
            wanted = {race.casefold().replace('_', '-') for race in parsed.get('races', ())}
            check(normalized in wanted, text)
            continue

        if kind == 'bab':
            value = snapshot.get('baseAttackBonus')
            check(None if value is None else value >= parsed['min'], text)
            continue

        if kind == 'alignment':
            alignment_id = snapshot.get('alignmentId')
            entry = core['mechanics']['alignmentsById'].get(alignment_id) if alignment_id else None
            if entry is None:
                check(None, text)
                continue
            wanted = parsed.get('alignment', '').casefold()
            if wanted == 'any nonlawful':
                check(entry['orderAxis'] != 'law', text)
            elif wanted == 'any evil':
                check(entry['moralAxis'] == 'evil', text)
            elif wanted == 'any lawful':
                check(entry['orderAxis'] == 'law', text)
            else:
                check(None, text)
            continue

        if kind == 'skills':
            ranks = snapshot.get('skillRanks')
            if ranks is None:
                check(None, text)
                continue
            for rank_req in parsed.get('ranks', ()):
                skill_id = rank_req['skillId']
                specialty = rank_req.get('specialty')
                minimum = rank_req['ranks']
                if specialty == 'any two':
                    # Loremaster: any two Knowledge specialties at the minimum.
                    count = sum(1 for key, value in ranks.items()
                                if key.startswith(skill_id + ':') and value >= minimum)
                    check(count >= 2, text)
                    continue
                key = f"{skill_id}:{slug(specialty)}" if specialty else skill_id
                check(ranks.get(key, 0) >= minimum, f"{rank_req.get('name', key)} {minimum} ranks")
            continue

        if kind == 'languages':
            # Tracked state (from `languages.known_languages`) is a complete
            # fact: an absent spoken language contradicts the requirement.
            state = snapshot.get('languages')
            if isinstance(state, dict):
                spoken = {str(name).casefold() for name in state.get('spoken', ())}
                check(all(str(name).casefold() in spoken
                          for name in parsed.get('languages', ())), text)
                continue
            # Legacy characters without tracked language state only offer
            # partial facts (explicit list, purchased speak-language ranks), so
            # an unpurchased language is unknown, not contradictory.
            languages = state or ()
            known = {str(name).casefold() for name in languages}
            ranks = snapshot.get('skillRanks') or {}
            known.update(key.partition(':')[2].replace('-', ' ') for key in ranks
                         if key.startswith('speak-language:'))
            wanted = [str(name).casefold() for name in parsed.get('languages', ())]
            if all(name in known for name in wanted):
                check(True, text)
            else:
                check(None, text)
            continue

        if kind == 'feats':
            for feat_text in parsed.get('feats', ()):
                check(_check_feat_text(core, feat_text, picks, feat_names), feat_text)
            continue

        if kind == 'spellcasting':
            parsed_casting = parsed.get('casting', ())
            # A school-count requirement governs its own untyped casting row.
            if parsed.get('school') is not None and parsed.get('minSpellsOfSchool') is not None:
                typed = [entry for entry in parsed_casting if entry.get('type') is not None]
                _check_casting_entries(core, typed, snapshot, spell_catalog, label_check(text))
                _check_school_spells(core, parsed, snapshot, spell_catalog, label_check(text))
            else:
                _check_casting_entries(core, parsed_casting, snapshot, spell_catalog, label_check(text))
                _check_known_spells(core, parsed.get('spellIds', ()), snapshot, spell_catalog, check)
            if parsed.get('schoolKnowledge') is not None:
                _check_school_knowledge(core, parsed, snapshot, spell_catalog,
                                        label_check(text))
            continue

        # Unknown parsed kinds never silently pass.
        check(None, text)

    return failed, review


def check_prestige_admission(core, class_id, snapshot):
    """Check one prestige entry against facts available immediately before it.

    Pass an explicit empty collection when a fact is known absent. Absent
    snapshot fields are unknown; narrative clauses cannot silently pass.
    Returns ``{'status', 'failed', 'needsReview', 'classId'}`` where status
    is ``eligible``, ``needs-review`` or ``ineligible``.
    """
    failed, review = evaluate_prestige_requirements(core, class_id, snapshot)
    return dict(classId=class_id,
                status='ineligible' if failed else 'needs-review' if review else 'eligible',
                failed=failed, needsReview=review)
