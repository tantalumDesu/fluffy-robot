"""Campaign setup: the session-zero profile the DM defines before play.

The setup record is campaign state, never canon: the allowed content and
rules variants for this table, the allowed playable races and classes, the
pantheon (campaign deities and their alignments), and the starting location
and environment with everything that entails. Names the DM invents stay in
this record; nothing here is added to the shared catalogue.

Validation is fail-closed against the core's real IDs: an allowlist naming an
unknown race, class, rules variant, source file, or alignment is an error,
not a silent pass. An allowlist of None means the core's full catalogue is
allowed at this table; an empty allowlist means nothing is.
"""

ALIGNMENT_IDS = ('LG', 'NG', 'CG', 'LN', 'N', 'CN', 'LE', 'NE', 'CE')


def _record_ids(records):
    if isinstance(records, dict):
        return set(records)
    return {record['id'] for record in records}


def _string_list(values, label):
    values = list(values or ())
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'{label} entries must be nonempty strings')
    return [value.strip() for value in values]


def _optional_allowlist(values, label):
    if values is None:
        return None
    return _string_list(values, label)


def new_campaign_setup(*, name, allowedSourceFiles=None, allowedRaceIds=None,
                       allowedClassIds=None, allowedBooks=None, allowedTiers=None,
                       rulesVariantIds=(), pantheon=(), startingLocation=None,
                       notes=None):
    """Build one campaign setup record (see the module docstring).

    ``allowedSourceFiles`` names root canon TXT files; ``allowedBooks`` names
    source books (``'PHB'``, ``'DMG'``, ``'MM'``, ``'ELH'``, ``'SS'``, ``'UA'``);
    ``allowedTiers`` names book tiers (``'core'``, ``'extension'``,
    ``'variant'``) — the owner's scope decision: PHB/DMG/MM are the core
    rules, ELH and Savage Species are core-preserving extensions, and
    Unearthed Arcana-derived material is variant. ``rulesVariantIds`` names
    entries of ``rulesets.optionsById`` or ``characterOptions.variantsById``.
    The allowlists compose: a source must pass every limit that is set.
    ``pantheon`` entries are ``name`` (required), ``alignment`` (an alignment
    id such as ``'LG'``), and optional ``portfolio`` and ``notes``.
    ``startingLocation`` is ``name`` (required) plus optional free-text
    ``terrain``, ``climate``, ``environment``, and ``notes`` fields.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError('A campaign setup needs a name')
    setup = dict(
        name=name.strip(),
        allowedSourceFiles=_optional_allowlist(allowedSourceFiles, 'Source allowlist'),
        allowedBooks=_optional_allowlist(allowedBooks, 'Book allowlist'),
        allowedTiers=_optional_allowlist(allowedTiers, 'Tier allowlist'),
        allowedRaceIds=_optional_allowlist(allowedRaceIds, 'Race allowlist'),
        allowedClassIds=_optional_allowlist(allowedClassIds, 'Class allowlist'),
        rulesVariantIds=_string_list(rulesVariantIds, 'Rules variants'),
        pantheon=[], startingLocation=None,
        notes=notes.strip() if isinstance(notes, str) and notes.strip() else None)
    for deity in pantheon:
        if not isinstance(deity, dict) or not isinstance(deity.get('name'), str) \
                or not deity['name'].strip():
            raise ValueError('Each deity needs a name')
        alignment = deity.get('alignment')
        if alignment is not None and alignment not in ALIGNMENT_IDS:
            raise ValueError(f"Unknown deity alignment: {alignment!r}")
        record = dict(name=deity['name'].strip(), alignment=alignment)
        for field in ('portfolio', 'notes'):
            value = deity.get(field)
            if value is not None and not isinstance(value, str):
                raise ValueError(f'Deity {field} must be text')
            record[field] = value
        setup['pantheon'].append(record)
    if startingLocation is not None:
        if not isinstance(startingLocation, dict) \
                or not isinstance(startingLocation.get('name'), str) \
                or not startingLocation['name'].strip():
            raise ValueError('The starting location needs a name')
        location = dict(name=startingLocation['name'].strip())
        for field in ('terrain', 'climate', 'environment', 'notes'):
            value = startingLocation.get(field)
            if value is not None and not isinstance(value, str):
                raise ValueError(f'Starting location {field} must be text')
            location[field] = value
        setup['startingLocation'] = location
    return setup


def validate_campaign_setup(core, setup):
    """Fail closed on a setup that names IDs the core does not have."""
    if not isinstance(setup, dict) or not isinstance(setup.get('name'), str):
        raise ValueError('A campaign setup record is required')
    sources = set(core['sources'])
    for file in setup.get('allowedSourceFiles') or ():
        if file not in sources:
            raise ValueError(f'Unknown canon source file: {file!r}')
    books = {record.get('book') for record in core['sources'].values()}
    for book in setup.get('allowedBooks') or ():
        if book not in books:
            raise ValueError(f'Unknown source book: {book!r}')
    tiers = {record.get('tier') for record in core['sources'].values()}
    for tier in setup.get('allowedTiers') or ():
        if tier not in tiers:
            raise ValueError(f'Unknown book tier: {tier!r}')
    races = _record_ids(core['progression']['races'])
    for race_id in setup.get('allowedRaceIds') or ():
        if race_id not in races:
            raise ValueError(f'Unknown race id: {race_id!r}')
    classes = _record_ids(core['progression']['classes'])
    for class_id in setup.get('allowedClassIds') or ():
        if class_id not in classes:
            raise ValueError(f'Unknown class id: {class_id!r}')
    variants = set(core['rulesets']['optionsById']) \
        | set(core['characterOptions']['variantsById'])
    for variant_id in setup.get('rulesVariantIds') or ():
        if variant_id not in variants:
            raise ValueError(f'Unknown rules variant: {variant_id!r}')
    for deity in setup.get('pantheon') or ():
        if deity.get('alignment') is not None \
                and deity['alignment'] not in core['mechanics']['alignmentsById']:
            raise ValueError(f"Unknown deity alignment: {deity['alignment']!r}")
    return setup


def _source_violation(core, setup, file):
    """The allowlist verdict for one canon source file, or None if it passes."""
    if file not in core['sources']:
        return f'Unknown canon source file: {file!r}'
    allowed_sources = setup.get('allowedSourceFiles')
    if allowed_sources is not None and file not in allowed_sources:
        return f'Source not allowed at this table: {file!r}'
    allowed_books = setup.get('allowedBooks')
    allowed_tiers = setup.get('allowedTiers')
    if allowed_books is None and allowed_tiers is None:
        return None
    record = core['sources'][file]
    book, tier = record.get('book'), record.get('tier')
    if book is None:
        return (f'Source book unknown for {file!r}; a book- or tier-limited '
                'table refuses it until the owner attributes it')
    if allowed_books is not None and book not in allowed_books:
        return f'Book not allowed at this table: {book} ({file})'
    if allowed_tiers is not None and tier not in allowed_tiers:
        return f'Tier not allowed at this table: {tier} ({file})'
    return None


def check_allowed(core, setup, *, raceId=None, classIds=(), variantIds=(), sourceFiles=()):
    """Return violation strings for choices this table's setup does not allow.

    An empty list means every checked choice passes. Unknown IDs are
    violations too: a choice the core cannot name is never silently allowed.
    """
    validate_campaign_setup(core, setup)
    violations = []
    if raceId is not None:
        races = _record_ids(core['progression']['races'])
        allowed = setup.get('allowedRaceIds')
        if raceId not in races:
            violations.append(f'Unknown race id: {raceId!r}')
        elif allowed is not None and raceId not in allowed:
            violations.append(f'Race not allowed at this table: {raceId!r}')
    classes = _record_ids(core['progression']['classes'])
    allowed_classes = setup.get('allowedClassIds')
    for class_id in classIds:
        if class_id not in classes:
            violations.append(f'Unknown class id: {class_id!r}')
        elif allowed_classes is not None and class_id not in allowed_classes:
            violations.append(f'Class not allowed at this table: {class_id!r}')
    variants = set(core['rulesets']['optionsById']) \
        | set(core['characterOptions']['variantsById'])
    allowed_variants = set(setup.get('rulesVariantIds') or ())
    for variant_id in variantIds:
        if variant_id not in variants:
            violations.append(f'Unknown rules variant: {variant_id!r}')
        elif variant_id not in allowed_variants:
            violations.append(f'Rules variant not allowed at this table: {variant_id!r}')
    for file in sourceFiles:
        violation = _source_violation(core, setup, file)
        if violation is not None:
            violations.append(violation)
    return violations


def assert_allowed(core, setup, **choices):
    """Raise on any violation; return the setup unchanged on success."""
    violations = check_allowed(core, setup, **choices)
    if violations:
        raise ValueError('; '.join(violations))
    return setup


def check_content_allowed(core, setup, *, content, inventory=None):
    """Violations for content whose provenance the table's setup does not allow.

    ``content`` is an iterable of ``(kind, id)`` pairs or resolved subject
    dicts (the content log's shape). Campaign-authored content is the DM's
    own and always passes; canon content whose source files fall outside
    ``allowedSourceFiles`` — or whose provenance cannot be resolved at all —
    is a violation. An empty list means every subject passes.
    """
    from .content_provenance import content_provenance

    validate_campaign_setup(core, setup)
    violations = []
    for subject in content:
        try:
            if isinstance(subject, dict) and 'kind' in subject and 'id' in subject:
                entry = dict(subject)
                entry.setdefault('origin', 'canon')
                entry.setdefault('sources', ())
            else:
                kind, content_id = subject
                entry = content_provenance(core, kind, content_id, inventory=inventory)
        except ValueError as error:
            violations.append(str(error))
            continue
        if entry.get('origin') != 'canon':
            continue
        files = sorted({s['file'] for s in entry.get('sources') or () if 'file' in s})
        if not files:
            violations.append(f"Provenance unknown for {entry['kind']} {entry['id']!r}")
        for file in files:
            violation = _source_violation(core, setup, file)
            if violation is not None:
                violations.append(
                    f"Content not allowed at this table: {entry['kind']} {entry['id']!r} "
                    f'— {violation}')
    return violations
