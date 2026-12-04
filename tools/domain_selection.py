"""Domain alignment prerequisites and cleric first-level domain selection.

DOMAINS.txt states a prerequisite line for each gated domain; every domain in
core carries an `alignmentRequirement` with both axes (lawful/neutral/chaotic,
good/neutral/evil), so one evaluator covers all of them. Within one step on an
axis means the axis values match or either side is neutral on that axis — the
same per-axis semantics improved familiars use — and a neutral requirement is
therefore open to every alignment. The four alignment domains gate on their
single axis per CLERIC.txt ("A cleric can select an alignment domain ... only
if his alignment matches that domain"), read as the one-step axis rule per
campaign direction.
"""
import re

try:
    from .alignment import class_alignment_status
except ImportError:  # direct (non-package) imports in sandboxed test runs
    from alignment import class_alignment_status

HEADING = re.compile(r'^([A-Z ]+) DOMAIN\s*\r?$')
PREREQUISITE = re.compile(
    r'^Prerequisite: A cleric\u2019s alignment must be within one step of ([a-z ]+)\.\s*\r?$')
AXES = {'lawful': ('orderAxis', 'law'), 'chaotic': ('orderAxis', 'chaos'),
        'good': ('moralAxis', 'good'), 'evil': ('moralAxis', 'evil')}
NEUTRAL = dict(orderAxis='neutral', moralAxis='neutral')


def prerequisites(lines):
    """Parse the canon prerequisite lines: name.casefold() -> axis requirement.

    Every domain heading in the text yields a record, neutral on both axes when
    no prerequisite line is present, so the build stamps all domains uniformly.
    `line` anchors the requirement to its source line (0 when defaulted), and
    `headingLine` anchors the domain's own heading for record-level provenance.
    """
    result = {}
    current = None
    for index, line in enumerate(lines, 1):
        heading = HEADING.fullmatch(line)
        if heading:
            current = (heading[1].strip().casefold(), index)
            if current[0] in result:
                raise ValueError(f'Duplicate domain heading in DOMAINS.txt: {current[0]}')
            result[current[0]] = dict(NEUTRAL, line=0, headingLine=index)
            continue
        if current is None:
            continue
        match = PREREQUISITE.fullmatch(line)
        if not match:
            continue
        tokens = match[1].split(' and ')
        if any(token not in AXES and token != 'neutral' for token in tokens):
            raise ValueError(f'Unrecognized prerequisite axis at line {index}: {match[1]!r}')
        listed = [AXES[token] for token in tokens if token in AXES]
        listed_axes = [axis for axis, _ in listed]
        if len(listed_axes) != len(set(listed_axes)):
            raise ValueError(f'Prerequisite sets an axis twice: line {index}')
        if tokens.count('neutral') > 1 or ('neutral' in tokens and not listed_axes):
            raise ValueError(f'Neutral fills exactly one open axis: line {index}')
        requirement = dict(NEUTRAL)
        for axis, value in listed:
            requirement[axis] = value
        result[current[0]] = dict(requirement, line=index, headingLine=current[1])
        current = None
    if not result:
        raise ValueError('No domain headings parsed from DOMAINS.txt')
    return result


def alignment_passes(requirement, alignment_id, alignments_by_id):
    """True/False against one requirement; None when the alignment is unknown."""
    alignment = alignments_by_id.get(alignment_id)
    if alignment is None:
        return None
    return all(alignment[axis] == requirement[axis]
               or 'neutral' in (alignment[axis], requirement[axis])
               for axis in ('orderAxis', 'moralAxis'))


def check_domain(core, domain_id, *, alignment_id=None):
    """Eligibility of one domain for one alignment; never acquires anything."""
    by_id = {record['id']: record for record in core['magic']['domains']}
    domain = by_id.get(domain_id)
    if domain is None:
        return dict(status='ineligible', failed=[f'unknown domain: {domain_id}'], needsReview=[])
    requirement = domain.get('alignmentRequirement')
    if requirement is None:
        return dict(status='needs-review', failed=[],
                    needsReview=[f'{domain["name"]}: alignment requirement not typed'])
    result = alignment_passes(requirement, alignment_id, core['mechanics']['alignmentsById'])
    if result is None:
        return dict(status='needs-review', failed=[],
                    needsReview=[f'{domain["name"]}: alignment unknown'])
    if not result:
        return dict(status='ineligible',
                    failed=[f'{domain["name"]}: alignment prerequisite'],
                    needsReview=[])
    return dict(status='eligible', failed=[], needsReview=[])


def check_domain_selection(core, domain_ids, *, alignment_id=None):
    """Validate the cleric's two-domain pick: distinct, known, prerequisites met."""
    failed, review = [], []
    ids = list(domain_ids or ())
    if len(ids) != 2 or len(set(ids)) != 2:
        failed.append('record exactly two distinct domains')
        ids = []
    for domain_id in ids:
        if domain_id not in {record['id'] for record in core['magic']['domains']}:
            failed.append(f'unknown domain: {domain_id}')
            continue
        checked = check_domain(core, domain_id, alignment_id=alignment_id)
        failed.extend(checked['failed'])
        review.extend(checked['needsReview'])
    return dict(status='ineligible' if failed else 'needs-review' if review else 'eligible',
                failed=failed, needsReview=review)


def recorded_domains(character):
    """Active cleric domain ids: stored picks minus grants of suppressed levels."""
    domains = list(character.get('domains', ()))
    for loss in [*character.get('drainedLevels', ()), *character.get('permanentLosses', ())]:
        for domain_id in loss.get('suppressedGrants', {}).get('domains', ()):
            if domain_id in domains:
                domains.remove(domain_id)
    return domains


def domain_spell_levels(core, domain_ids):
    """spellId -> lowest domain spell level across the recorded domain picks."""
    by_id = {record['id']: record for record in core['magic']['domains']}
    result = {}
    for domain_id in domain_ids:
        for entry in by_id[domain_id]['spells']:
            for spell_id in entry['spellIds']:
                result.setdefault(spell_id, entry['level'])
    return result


def cleric_deity_prompt(core, character):
    """DM-facing feedback derived backwards from a cleric's recorded choices.

    The pantheon is DM fiat — the deity's name and its full domain list belong
    to the campaign and are never stored or validated here — so this returns
    only the constraints the cleric's own alignment and two recorded domains
    impose on a fitting deity, for the DM to pick or invent one. Pure dialogue:
    nothing mutates, and the DM's decision is confirmed through the caller's
    deity-known fact (or an explicit deity alignment to check a named deity).
    """
    from .drain_history import projected_history
    history = projected_history(core, character)
    if not history['classLevels'].get('cleric'):
        raise ValueError('The deity prompt needs a recorded cleric level')
    if character.get('alignment') is not None:
        facts = dict(character.get('alignmentFacts') or {}, alignmentId=character['alignment'])
    else:
        entry = next((row for row in history['entries'] if row['classId'] == 'cleric'), None)
        selected = (entry or {}).get('alignmentAtSelection') or {}
        if 'alignmentId' not in selected:
            raise ValueError('The cleric alignment facts are missing; record the deity context')
        facts = selected
    alignment_id = facts['alignmentId']
    domains = recorded_domains(character)
    if not domains:
        raise ValueError('The deity prompt needs two recorded domains')
    alignments = core['mechanics']['alignmentsById']
    candidates = sorted(candidate for candidate in alignments
                        if class_alignment_status(core, 'cleric', alignment_id, deity_alignment=candidate,
                                                  deity_known=True) == 'eligible')
    by_id = {record['id']: record for record in core['magic']['domains']}
    candidate_names = ', '.join(alignments[key]['name'] for key in candidates)
    domain_names = ' and '.join(by_id[key]['name'] for key in domains)
    return dict(
        ruleId='cleric-deity',
        status='dm-fiat',
        clericAlignmentId=alignment_id,
        clericAlignmentName=alignments[alignment_id]['name'],
        domainIds=domains,
        domainNames=[by_id[key]['name'] for key in domains],
        deity=dict(
            nameDecision='dm-fiat',
            domainListDecision='dm-fiat',
            alignmentCandidates=[dict(id=key, name=alignments[key]['name']) for key in candidates],
            requiredDomainIds=domains,
            neutralClericRequiresNeutralDeity=alignment_id == 'N',
        ),
        prompt=('Name this cleric’s deity (DM fiat): the deity’s alignment must be within one '
                f'step of {alignments[alignment_id]["name"]} — candidates: {candidate_names}. '
                f'The deity’s domain list must include {domain_names}. Confirm with the '
                'deity-known fact, or pass an explicit deity alignment to check a specific '
                'named deity.'),
    )


def domain_choice_counts(core):
    """Eligible domain count per alignment id, for balance inspection.

    Pure derived data: re-runs the selection evaluator across the catalog, so
    it can never drift from the canon requirements.
    """
    alignments = core['mechanics']['alignmentsById']
    domain_ids = [record['id'] for record in core['magic']['domains']]
    return {alignment_id: sum(1 for domain_id in domain_ids
                              if check_domain(core, domain_id, alignment_id=alignment_id)['status'] == 'eligible')
            for alignment_id in alignments}
