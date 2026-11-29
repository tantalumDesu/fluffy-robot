"""Source-backed timing coverage, including records that still need adjudication."""
import re


def catalog(lines, source, slug, classes, spells):
    def anchor(file, prefix):
        return source(file, line=next(i for i, text in enumerate(lines(file), 1) if text.startswith(prefix)))

    combat, special, initiative = 'COMBAT STATISTICS.txt', 'SPECIAL ATTACKS.txt', 'SPECIAL INITIATIVE ACTIONS.txt'
    actions = {}

    def action(key, file, prefix, **rules):
        actions[key] = dict(source=anchor(file, prefix), **rules)

    action('move', combat, 'If you use two move actions', action='move', speedMultiplier=1)
    action('double-move', combat, 'If you use two move actions', actions=['move', 'move'], speedMultiplier=2)
    action('run', combat, 'If you use two move actions', action='full-round', speedMultiplier=4,
           heavyArmorSpeedMultiplier=3)
    action('minimum-movement', combat, 'Minimum Movement:', action='full-round', distanceFt=5,
           provokesNormally=True, countsAsFiveFootStep=False)
    action('charge', special, 'Charging is a special full-round', action='full-round',
           movementBeforeAttack=True, minimumDistanceFt=10, speedMultiplier=2, meleeAttackCount=1,
           allowsFiveFootStep=False, acPenaltyEnds='start-of-actor-next-turn',
           restrictedTurn=dict(requiresSingleStandardOrMoveTurn=True, speedMultiplier=1),
           movementSource=anchor(special, 'Movement During a Charge:'),
           restrictedTurnSource=anchor(special, 'If you are able to take only a standard action'))
    action('aid-another', special, 'In melee combat, you can help', action='standard',
           benefitEnds='start-of-actor-next-turn', appliesToNextEligibleRoll=True)
    action('full-attack', 'ATTACKS OF OPPORTUNITY.txt', 'An experienced character', action='full-round',
           iterativeAttacks=True)
    action('attack-of-opportunity', 'ATTACKS OF OPPORTUNITY.txt', 'An experienced character',
           timing='reaction', usesNormalAttackBonus=True)
    action('ready', initiative, 'The ready action lets', action='standard', provokes=False,
           readiedActionIds=['standard', 'move', 'free'], triggerTiming='before-trigger',
           expires='start-of-actor-next-turn', changesInitiative=True, resolution='table-confirmed')
    action('delay', initiative, 'By choosing to delay', timing='defer-turn', interrupts=False,
           changesInitiative=True, resolution='table-confirmed')
    for key, prefix in (('five-foot-step', 'Moving:'), ('withdraw', 'Moving:')):
        action(key, 'ATTACKS OF OPPORTUNITY.txt', prefix, resolution='reference-only')
    rows = lines(special)
    start = rows.index('Table: Special Attacks') + 2
    for i in range(start, len(rows)):
        if not rows[i].strip():
            break
        name, _, summary = rows[i].partition('\t')
        key = slug(name.strip())
        actions.setdefault(key, dict(source=source(special, line=i+1), summary=summary.strip(),
                                     resolution='reference-only'))

    # The index identifies likely cadence rules, not pools or reset permissions.
    cadence = re.compile(r'\b(?:daily|(?:per|each|a) day|per encounter|per round|per week|at will)\b', re.I)
    files = sorted({cls['file'] for cls in classes} | {'RACES.txt'})
    review = {file: [source(file, line=i) for i, text in enumerate(lines(file), 1)
                     if cadence.search(text)] for file in files}
    summons = [spell['id'] for spell in spells if 'acts immediately, on your turn' in
               (spell.get('longDescription') or '') and spell.get('subschool', '').lower() == 'summoning']
    return dict(combatActionsById=actions, cadenceCandidatesByFile=review,
                manualCastingSpellIds=[s['id'] for s in spells if s['timing']['casting']['completion'] == 'manual'],
                manualDurationSpellIds=[s['id'] for s in spells if s['timing']['duration']['kind'] == 'manual'],
                summoning=dict(spellIds=summons, appears='on-cast-completion', firstAction='immediately-on-caster-turn',
                               durationOwner='spell', resolution='placement-and-turn-insertion-table-confirmed',
                               source=anchor('SPELLBOOK.txt', 'This spell summons an extraplanar creature')))


def usage_index(classes, races):
    """Index existing ability definitions; counts and prerequisites stay there."""
    return dict(
        classAbilityIdsByPeriod={period: {cls['id']: ids for cls in classes if (ids := [
            ability['id'] for ability in cls['abilities'] if any(limit['per'] == period
                for limit in ability.get('usage', {}).get('limits', ()))])}
            for period in ('day', 'week', 'encounter', 'round')},
        racialSpellIdsByPeriod={period: {race['id']: ids for race in races if (ids := sorted({
            ability['spellId'] for ability in race['effective'].get('spellLikeAbilities', ())
            if ability.get('spellId') and re.fullmatch(r'\d+/' + period, ability.get('frequency') or '')}))}
            for period in ('day', 'week', 'encounter', 'round')})
