"""Mid-game alignment changes with automatic class repercussions.

A character carries a live alignment state — `alignment`, `alignmentFacts`
(deity context), `fallenClassIds` (persistent locks awaiting atonement), and an
append-only `alignmentChangeHistory` — alongside the selection-time facts that
`alignmentByLevel` preserves per level. Changing alignment re-evaluates every
recorded class against the typed consequences catalog (CLERIC.txt, PALADIN.txt,
and the prestige ethos lines): paladin and druid fall into atonement locks,
barbarian rage dies while lawful, monk and bard keep features but can no longer
advance, prestige ethos classes are suppressed while incompatible and restore
automatically. A cleric whose live alignment no longer satisfies his recorded
domain prerequisites is locked behind atonement like a gross code violation —
see CANON-AUDIT.md. Nothing here rewrites past level records: history keeps the
facts each level was selected under.
"""
from copy import deepcopy

try:
    from .alignment import class_alignment_status, evaluate_alignment_change
    from .domain_selection import check_domain_selection, recorded_domains
    from .drain_history import projected_history
except ImportError:  # direct (non-package) imports in sandboxed test runs
    from alignment import class_alignment_status, evaluate_alignment_change
    from domain_selection import check_domain_selection, recorded_domains
    from drain_history import projected_history


def live_alignment_facts(character):
    """Current alignment facts for casting/sheet consumers; None when untracked."""
    if character.get('alignment') is None:
        return None
    return dict(character.get('alignmentFacts') or {},
                alignmentId=character['alignment'],
                fallenClassIds=tuple(character.get('fallenClassIds', ())))


def _cleric_domain_conflict(core, character, alignment_id):
    """Describe recorded domain picks the new alignment can no longer support."""
    if not character.get('classChoices'):
        return None
    if not projected_history(core, character)['classLevels'].get('cleric'):
        return None
    domains = recorded_domains(character)
    if not domains:
        return None
    checked = check_domain_selection(core, domains, alignment_id=alignment_id)
    return None if checked['status'] == 'eligible' else checked


def change_character_alignment(core, character, alignment_id, *, at_seconds=None,
                               deity_alignment=None, deity_known=None, conduct_events=None):
    """Commit a new live alignment and apply every automatic repercussion.

    Raises for an unknown alignment or a classless character. Persistent locks
    survive unless atoned; the returned `change` block carries per-class
    advancement/feature policies for the caller to confirm and display.
    """
    if alignment_id not in core['mechanics']['alignmentsById']:
        raise ValueError(f'Unknown alignment: {alignment_id}')
    if not character.get('classChoices'):
        raise ValueError('Alignment changes require recorded class levels')
    prior = live_alignment_facts(character) or {}
    if deity_known is None:
        deity_known = prior.get('deityKnown', False)
    if deity_alignment is None:
        deity_alignment = prior.get('deityAlignmentId')
    classes = sorted(projected_history(core, character)['classLevels'])
    state = evaluate_alignment_change(core, classes, alignment_id,
                                      fallen=tuple(character.get('fallenClassIds', ())),
                                      deity_alignment=deity_alignment, deity_known=bool(deity_known),
                                      conduct_events=conduct_events)
    conflict = _cleric_domain_conflict(core, character, alignment_id)
    if conflict is not None and 'cleric' not in state['fallenClassIds']:
        state['fallenClassIds'] = sorted([*state['fallenClassIds'], 'cleric'])
        state['classes']['cleric'] = dict(advancement='atonement-required',
                                          features=core['mechanics']['alignmentConsequencesByClassId']
                                          ['cleric']['featurePolicy'])
    state = dict(state, domainConflict=conflict is not None)
    result = deepcopy(character)
    result['alignment'] = alignment_id
    kept = dict(character.get('alignmentFacts') or {})
    if deity_alignment is not None:
        kept['deityAlignmentId'] = deity_alignment
    kept['deityKnown'] = bool(deity_known)
    result['alignmentFacts'] = kept
    result['fallenClassIds'] = state['fallenClassIds']
    result.setdefault('alignmentChangeHistory', []).append(dict(state, atSeconds=at_seconds))
    return dict(character=result, change=state)


def commit_atonement(core, character, class_id, *, at_seconds=None):
    """Clear one atonement lock when the live alignment can support the class.

    Atonement cannot restore a class the current alignment bars, and a cleric
    must rededicate to his recorded domains: they must satisfy their
    prerequisites under the live alignment before the lock clears.
    """
    locks = list(character.get('fallenClassIds', ()))
    if class_id not in locks:
        raise ValueError(f'{class_id}: no atonement outstanding')
    alignment_id = character.get('alignment')
    facts = character.get('alignmentFacts') or {}
    status = class_alignment_status(core, class_id, alignment_id,
                                    deity_alignment=facts.get('deityAlignmentId'),
                                    deity_known=facts.get('deityKnown', False))
    if status == 'ineligible':
        raise ValueError(f'{class_id}: atonement cannot restore the current alignment')
    if class_id == 'cleric':
        conflict = _cleric_domain_conflict(core, character, alignment_id)
        if conflict is not None:
            raise ValueError(f'{class_id}: recorded domains still conflict: {conflict["failed"]}')
    result = deepcopy(character)
    locks.remove(class_id)
    result['fallenClassIds'] = locks
    result.setdefault('alignmentChangeHistory', []).append(dict(
        alignmentId=alignment_id, atSeconds=at_seconds, atonedClassId=class_id,
        fallenClassIds=locks,
        classes={class_id: dict(advancement=status, features='retain-features')}))
    return dict(character=result, restored=dict(classId=class_id, advancement=status))


def alignment_status_report(core, character):
    """Per-class policy summary for the live alignment, without mutating."""
    if character.get('alignment') is None:
        raise ValueError('The character has no live alignment to report')
    facts = live_alignment_facts(character)
    classes = sorted(projected_history(core, character)['classLevels'])
    state = evaluate_alignment_change(core, classes, character['alignment'],
                                      fallen=tuple(character.get('fallenClassIds', ())),
                                      deity_alignment=facts.get('deityAlignmentId'),
                                      deity_known=facts.get('deityKnown', False))
    conflict = _cleric_domain_conflict(core, character, character['alignment'])
    if conflict is not None and 'cleric' not in state['fallenClassIds']:
        state['fallenClassIds'] = sorted([*state['fallenClassIds'], 'cleric'])
        state['classes']['cleric'] = dict(advancement='atonement-required',
                                          features=core['mechanics']['alignmentConsequencesByClassId']
                                          ['cleric']['featurePolicy'])
    return dict(state, domainConflict=conflict is not None)
