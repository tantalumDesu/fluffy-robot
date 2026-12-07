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
           timing='reaction', usesNormalAttackBonus=True,
           baseAllowancePerRound=1,
           allowanceSource=anchor('ATTACKS OF OPPORTUNITY.txt', 'Making an Attack of Opportunity:'),
           flatFootedBlocks=anchor('COMBAT INITIATIVE & SURPRISE.txt', 'Flat-Footed:'),
           movementCountsOncePerOpponentPerRound=anchor('COMBAT INITIATIVE & SURPRISE.txt',
                                                        'Combat Reflexes and Additional Attacks of Opportunity:'))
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
    _merge_actions_table(actions, lines, source, slug)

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


# 2026-12-07: Table: Actions in Combat is transcribed (ACTIONS IN COMBAT.txt).
# Its rows carry the action type and the attack-of-opportunity column for the
# whole combat economy; rows here that only pointed at untranscribed sources
# become table-confirmed, and rows the table names under a different slug get
# an explicit rename so the table types the same record.
_RENAME = {'charge5': 'charge', 'ready-triggers-a-standard-action': 'ready',
           '5-foot-step': 'five-foot-step'}
_AOO_BY_CELL = {'Yes': True, 'No': False, 'Maybe': 'maybe', 'Usually': 'usually', 'Varies': 'varies'}
_KIND_BY_HEADER = {'Standard Action': 'standard', 'Move Action': 'move',
                   'Full-Round Action': 'full-round', 'Free Action': 'free',
                   'No Action': 'no-action', 'Action Type Varies': 'varies'}


def _merge_actions_table(actions, lines, source, slug):
    """Merge Table: Actions in Combat into the action index, typing the rows it covers."""
    rows = lines('ACTIONS IN COMBAT.txt')
    kind, parsed = None, []
    for i in range(rows.index('Table: Actions in Combat') + 1, len(rows)):
        text = rows[i]
        if not text.strip():
            continue
        if '\t' not in text:
            break
        cells = text.split('\t')
        header = _KIND_BY_HEADER.get(cells[0])
        if header and len(cells) >= 2 and cells[1] == 'Attack of Opportunity':
            kind = header
            continue
        if kind is None or len(cells) < 2:
            break
        name = cells[0].strip()
        special = cells[2].strip() if len(cells) > 2 else ''
        parsed.append(dict(key=_RENAME.get(slug(name), slug(name)), kind=kind,
                           aoo=_AOO_BY_CELL.get(cells[1].strip()), line=i + 1,
                           special='' if special in ('', '—') else special, name=name))
    table_file = 'ACTIONS IN COMBAT.txt'
    for row in parsed:
        if row['key'] not in actions:
            actions[row['key']] = dict(source=source(table_file, line=row['line']),
                                       tableKind=row['kind'],
                                       provokesAttacksOfOpportunity=row['aoo'],
                                       resolution='table-confirmed')
        else:
            existing = actions[row['key']]
            existing.setdefault('tableKind', row['kind'])
            existing.setdefault('provokesAttacksOfOpportunity', row['aoo'])
            if existing.get('resolution') == 'reference-only':
                # The table types what the pointer only referenced.
                existing['resolution'] = 'table-confirmed'
        if row['special']:
            actions[row['key']].setdefault('specialText', row['special'])
        actions[row['key']]['actionsTableSource'] = source(table_file, line=row['line'])
    step = actions['five-foot-step']
    step.update(distanceFt=5, oncePerRound=True, requiresNoOtherMovement=True,
                hamperedMovementOrDarknessBlocks=True, listedSpeedRequired=True,
                speedFiveFeetOrLessBlocks=True,
                proseSource=source(table_file, line=rows.index('Take 5-Foot Step') + 1))
    withdraw = actions['withdraw']
    withdraw.update(speedMultiplier=2, restrictedStandardSpeedMultiplier=1,
                    noFiveFootStepThisRound=True, startSquareProtectedFromVisibleEnemies=True,
                    listedSpeedRequired=True,
                    proseSource=source(table_file, line=rows.index('Withdraw') + 1))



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
