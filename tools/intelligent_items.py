"""Intelligent item generation rules and the ego/dominance machine.

The d% tables parse from the user-supplied INTELLIGENT & ARTIFACTS source at
bake time (the file is deliberately not committed — the owner supplies it),
so the rows stay source-true; the prose rules are verbatim-guarded. The
machine reads the parsed point table to score ego, resolves generation rolls
against the tables, and carries the misalignment and dominance facts the
prose states. Canon: INTELLIGENT & ARTIFACTS.txt.
"""
import re
from copy import deepcopy

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

FILE = 'INTELLIGENT & ARTIFACTS.txt'

CELL_CODES = {'Chaotic good': 'CG', 'Chaotic neutral': 'CN', 'Chaotic evil': 'CE',
              'Neutral evil': 'NE', 'Lawful evil': 'LE', 'Lawful good': 'LG',
              'Lawful neutral': 'LN', 'Neutral good': 'NG', 'Neutral': 'N'}
# The asterisked rows admit any character whose alignment corresponds to the
# item's nonneutral portion; the axis that portion sits on.
STARRED_AXIS = {'CN': 'chaos', 'NE': 'evil', 'LN': 'law', 'NG': 'good'}
AXES_BY_CODE = {'LG': ('law', 'good'), 'NG': ('good',), 'CG': ('chaos', 'good'),
                'LN': ('law',), 'N': (), 'CN': ('chaos',),
                'LE': ('law', 'evil'), 'NE': ('evil',), 'CE': ('chaos', 'evil')}
WORD_NUMBERS = {'one': 1, 'two': 2, 'three': 3, 'four': 4}
EGO_IDS = [('Each +1 of item', 'enhancement-bonus'),
           ('Each +1 of bonus for special abilities', 'special-ability-bonus'),
           ('Each lesser power', 'lesser-power'),
           ('Each greater power', 'greater-power'),
           ('Special purpose (and dedicated power)', 'special-purpose-and-dedicated-power'),
           ('Telepathic ability', 'telepathy'),
           ('Read languages ability', 'read-languages'),
           ('Read magic ability', 'read-magic'),
           ('Each +1 of Intelligence bonus', 'intelligence-bonus'),
           ('Each +1 of Wisdom bonus', 'wisdom-bonus'),
           ('Each +1 of Charisma bonus', 'charisma-bonus')]


def _range(cell):
    low, _, high = cell.partition('–')
    return int(low), int(high or low)


def _d100_rows(text, header_line):
    """Rows of a d% table: tab cells from the header line until it breaks."""
    rows = []
    i = header_line  # 0-based index of the 'd% ...' header
    if i + 1 < len(text) and text[i + 1].strip() and '\t' not in text[i + 1]:
        i += 1  # the wrapped 'Base Price / Modifier' header continuation
    for line in text[i + 1:]:
        if '\t' not in line:
            break
        rows.append([cell.strip() for cell in line.split('\t')])
    return rows


def _price_cp(cell):
    return int(cell.lstrip('+').replace(',', '').split()[0]) * 100


def _capabilities(cell):
    """'Three lesser powers and one greater power6' -> (3, 1, [6])."""
    footnotes = [int(n) for n in re.findall(r'(?<![–\d])\d+$', cell)]
    stripped = re.sub(r'\d+\s*$', '', cell).strip()
    lesser = re.search(r'(\w+) lesser power', stripped)
    greater = re.search(r'(\w+) greater power', stripped)
    return (WORD_NUMBERS[lesser.group(1).lower()] if lesser else 0,
            WORD_NUMBERS[greater.group(1).lower()] if greater else 0, footnotes)


def _communication(cell):
    """'Speech, telepathy3 4' -> (['Speech', 'telepathy'], [3, 4])."""
    footnotes = [int(n) for n in re.findall(r'\d+', cell)]
    stripped = re.sub(r'\d', '', cell)
    return [mode.strip() for mode in stripped.split(',')], footnotes


def _scores(cell):
    """'Two at 12, one at 10' -> [12, 12, 10] (highest first)."""
    scores = []
    for part in cell.split(','):
        count, _, value = part.strip().partition(' at ')
        scores += [int(value)] * WORD_NUMBERS[count.strip().lower()]
    return sorted(scores, reverse=True)


def catalog(lines, source):
    text = lines(FILE)

    def line_of(prefix):
        return next(i for i, line in enumerate(text, 1) if line.startswith(prefix))

    def verify(line_no, *phrases):
        for phrase in phrases:
            if phrase not in text[line_no - 1]:
                raise ValueError(f'{FILE} changed: missing {phrase!r}')

    def anchor(line_no, key):
        return source(FILE, line=line_no, **({} if key is None else {'fact': key}))

    intro = line_of('Magic items sometimes have intelligence of their own.')
    verify(intro,
           'Only permanent magic items (as opposed to single-use items or those with charges) can be intelligent.',
           'should be treated as NPCs')
    construct = line_of('Intelligent items can actually be considered creatures')
    verify(construct, 'Treat them as constructs.',
           'Intelligent items often have the ability to illuminate their surroundings at will')
    activation = line_of('Unlike most magic items, intelligent items can activate their own powers')
    verify(activation, 'without waiting for a command word from their owner',
           'Intelligent items act during their owner\'s turn in the initiative order')
    alignment_intro = line_of('Any item with intelligence has an alignment.')
    verify(alignment_intro, 'that weapon\'s alignment must fit with any alignment-oriented special abilities')
    pickup = line_of('Any character whose alignment does not correspond to that of the item')
    verify(pickup,
           'gains one negative level if he or she so much as picks up the item',
           'Although this negative level never results in actual level loss, it remains as long as '
           'the item is in hand and cannot be overcome in any way (including restoration spells).',
           'Items with Ego scores (see below) of 20 to 29 bestow two negative levels.',
           'Items with Ego scores of 30 or higher bestow three negative levels.')
    languages = line_of('Like a character, an intelligent item speaks Common plus one additional language')
    verify(languages, 'one additional language per point of Intelligence bonus',
           'taking into account the item\'s origin and purposes')

    # Alignment d%.
    alignment_header = line_of('d%\tAlignment of Item')
    alignment_rows = []
    for cells in _d100_rows(text, alignment_header - 1):
        roll, cell = cells
        starred = cell.endswith('*')
        name = cell.rstrip('*').strip()
        alignment_rows.append(dict(rollFrom=_range(roll)[0], rollThrough=_range(roll)[1],
                                   alignment=name, code=CELL_CODES[name], starred=starred,
                                   source=anchor(alignment_header + 1 + len(alignment_rows), None)))
    asterisk = line_of('* The item can also be used by any character whose alignment corresponds')
    verify(asterisk, 'the nonneutral portion of the item\'s alignment')

    # Capabilities d% (mental scores, communication, powers, senses, price).
    capabilities_header = line_of('Table: ITEM INTELLIGENCE, WISDOM, CHARISMA, AND CAPABILITIES')
    capability_rows = []
    for cells in _d100_rows(text, capabilities_header):
        roll, scores, communication, capabilities, senses, price = cells
        lesser, greater, capability_footnotes = _capabilities(capabilities)
        modes, communication_footnotes = _communication(communication)
        capability_rows.append(dict(
            rollFrom=_range(roll)[0], rollThrough=_range(roll)[1],
            mentalAbilityScoresVerbatim=scores, scores=_scores(scores),
            communicationVerbatim=communication, communication=modes,
            communicationFootnotes=communication_footnotes,
            capabilitiesVerbatim=capabilities, lesserPowers=lesser, greaterPowers=greater,
            capabilitiesFootnotes=capability_footnotes, senses=senses,
            priceModifierText=price, priceModifierCp=_price_cp(price),
            source=anchor(capabilities_header + 2 + len(capability_rows), None)))
    footnotes = {}
    for line in text[capabilities_header + 1 + len(capability_rows):
                     capabilities_header + 1 + len(capability_rows) + 6]:
        number, _, note = line.partition(' ')
        if number.isdigit():
            footnotes[number] = note.strip()  # JSON string keys
    verify(line_of('1 The possessor feels urges and sometimes emotions'),
           'The possessor feels urges and sometimes emotions from the item that encourage or '
           'discourage certain courses of action.')
    verify(line_of('2 Like a character, an intelligent item speaks Common plus one language'),
           'It can communicate telepathically withthe wielder.')  # source's own spacing
    verify(line_of('3 The item can also read any languages it can speak.'),
           'The item can also read any languages it can speak.')
    verify(line_of('4 The item can use either communication mode at will'),
           'It can communicate telepathically with the wielder.')
    verify(line_of('5 The item can read all languages as well as use read magic.'),
           'The item can read all languages as well as use read magic.')
    footnote6 = line_of('6 The intelligent item can have a special purpose')
    verify(footnote6,
           'The intelligent item can have a special purpose (and corresponding dedicated power) '
           'rather than a greater power, if appropriate.')

    powers_intro = line_of('The table above determines how many lesser and greater powers')
    verify(powers_intro, 'choose or roll on the appropriate tables below')

    def power_table(header_prefix, key):
        header = line_of(header_prefix)
        rows = []
        for cells in _d100_rows(text, header - 1):
            roll, power = cells[0], cells[1]
            price = cells[2] if len(cells) > 2 else ''
            rows.append(dict(rollFrom=_range(roll)[0], rollThrough=_range(roll)[1],
                             power=power, priceModifierCp=_price_cp(price),
                             source=anchor(header + 2 + len(rows), None)))
        return rows

    lesser_rows = power_table('d%\tLesser Power', 'lesserPowers')
    verify(line_of('All powers function at the direction of the item'),
           'All powers function at the direction of the item, although intelligent items generally '
           'follow the wishes of their owner. Activating a power or concentrating on an active one '
           'is a standard action the item takes.')
    greater_rows = power_table('d%\tGreater Power', 'greaterPowers')
    reroll = line_of('If the same power is rolled twice, roll again.')
    verify(reroll, 'If the same power is rolled twice, roll again.')

    purpose_header = line_of('d%\tPurpose')
    purpose_rows = []
    for cells in _d100_rows(text, purpose_header - 1):
        roll, cell = cells
        starred = cell.endswith('*')
        purpose_rows.append(dict(rollFrom=_range(roll)[0], rollThrough=_range(roll)[1],
                                 purpose=cell.rstrip('*').strip(), starred=starred,
                                 chooseOne=cell.rstrip('*').strip() == 'Choose one',
                                 source=anchor(purpose_header + 1 + len(purpose_rows), None)))
    verify(line_of('* The purpose of the neutral (N) version of this item'),
           'The purpose of the neutral (N) version of this item is to preserve the balance by '
           'defeating/slaying powerful beings of the extreme alignments (LG, LE, CG, CE).')
    purpose_prose = line_of('An item\'s purpose must suit the type and alignment of the item')
    verify(purpose_prose,
           'A purpose of "defeat/slay all" isn\'t just a matter of self-preservation.',
           'It means that the item won\'t rest (or let its wielder rest) until it places itself '
           'above all others.')
    dedicated_intro = line_of('A dedicated power operates only when an intelligent item is in pursuit')
    verify(dedicated_intro, 'This determination is always made by the item.',
           'an intelligent item can refuse to use its dedicated power even if the owner is dominant')
    dedicated_rows = power_table('d%\tDedicated Power', 'dedicatedPowers')

    # Ego point table (no d% header — attribute rows).
    ego_header = line_of('Attribute of Item\tEgo Points')
    ego_rows = []
    for cells in _d100_rows(text, ego_header - 1):
        attribute, points = cells
        matches = [ego_id for prefix, ego_id in EGO_IDS if attribute.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f'{FILE} changed: unmatched ego attribute {attribute!r}')
        ego_rows.append(dict(id=matches[0], attribute=attribute, points=int(points),
                             source=anchor(ego_header + 1 + len(ego_rows), None)))
    if {row['id'] for row in ego_rows} != {ego_id for _, ego_id in EGO_IDS}:
        raise ValueError(f'{FILE} changed: ego attribute table incomplete')

    dominance = line_of('When a personality conflict occurs, the possessor must make a Will saving throw')
    verify(dominance,
           'When a personality conflict occurs, the possessor must make a Will saving throw (DC = item\'s Ego).',
           'If the possessor succeeds, she is dominant. If she fails, the item is dominant.',
           'Dominance lasts for one day or until a critical situation occurs')
    superiority = line_of('When an item has an Ego of its own, it has a will of its own.')
    verify(superiority, 'always considers itself superior to any character')
    rivalry = line_of('All magic items with personalities desire to play an important role')
    verify(rivalry,
           'An intelligent item is aware of the presence of any other intelligent item within 60 feet,',
           'most intelligent items try their best to mislead or distract their host')
    undaunted = line_of('Items with personalities are never totally controlled or silenced')
    verify(undaunted, 'They may be powerless to force their demands but remain undaunted')
    # Both anchors tail paragraphs, not their own lines.
    demands = _bullet_run(text, next(i for i, line in enumerate(text, 1)
                                     if 'demands concessions such as any of the following.'
                                     in line))
    harsher = _bullet_run(text, next(i for i, line in enumerate(text, 1)
                                     if 'the item can resort to even harsher measures' in line))
    if len(demands) != 7 or len(harsher) != 5:
        raise ValueError(f'{FILE} changed: dominance bullet lists {len(demands)}/{len(harsher)}')

    return dict(
        id='intelligent-item-rules',
        source=anchor(intro, None),
        permanence=dict(text='Only permanent magic items (as opposed to single-use items or those '
                             'with charges) can be intelligent.',
                        source=anchor(intro, 'permanence')),
        creatureTreatment=dict(text='Treat them as constructs.',
                               illuminatesSurroundingsAtWill=True,
                               source=anchor(construct, 'creature-treatment')),
        activation=dict(withoutCommandWord=True, actsDuringOwnerTurn=True,
                        source=anchor(activation, 'activation')),
        alignment=dict(rows=alignment_rows,
                       asteriskNote='The item can also be used by any character whose alignment '
                                    'corresponds to the nonneutral portion of the item\'s alignment.',
                       asteriskNoteSource=anchor(asterisk, 'asterisk-rule'),
                       source=anchor(alignment_intro, None)),
        misalignedWielder=dict(pickupNegativeLevels=1, neverActualLevelLoss=True,
                               remainsWhileItemInHand=True,
                               cannotBeOvercome='including restoration spells',
                               ego20To29Levels=2, ego30OrHigherLevels=3,
                               source=anchor(pickup, None)),
        languages=dict(commonPlusOnePerIntelligenceBonus=True,
                       source=anchor(languages, None)),
        capabilitiesRoll=dict(rows=capability_rows, footnotes=footnotes,
                              source=anchor(capabilities_header + 1, None)),
        lesserPowers=dict(rows=lesser_rows,
                          directionNote='All powers function at the direction of the item; '
                                        'activating or concentrating on one is a standard action '
                                        'the item takes.',
                          source=anchor(line_of('d%\tLesser Power'), None)),
        greaterPowers=dict(rows=greater_rows, rerollOnDuplicate=True,
                           sourceOverlapNote='the source lists 91 in both 86–91 and 91–97; a roll '
                                             'of 91 resolves to the first range',
                           source=anchor(line_of('d%\tGreater Power'), None)),
        purposeRoll=dict(rows=purpose_rows,
                         neutralBalanceNote='the purpose of the neutral (N) version preserves the '
                                            'balance by defeating/slaying powerful beings of the '
                                            'extreme alignments (LG, LE, CG, CE)',
                         source=anchor(purpose_header, None)),
        dedicatedPowers=dict(rows=dedicated_rows,
                             operatesOnlyInPursuitOfSpecialPurpose=True,
                             determinationMadeByTheItem=True,
                             canRefuseEvenWhenOwnerDominant=True,
                             source=anchor(dedicated_intro, None)),
        egoPoints=dict(rows=ego_rows, source=anchor(ego_header, None)),
        dominance=dict(willSaveDcEqualsEgo=True, possessorWinsOnSuccess=True,
                       lasts='one day or until a critical situation',
                       ego20OrHigherAlwaysConsidersItselfSuperior=True,
                       source=anchor(dominance, None)),
        dominanceConsequences=dict(demands=[dict(text=line) for line in demands],
                                   harsherMeasures=[dict(text=line) for line in harsher],
                                   source=anchor(dominance, None)),
        rivalry=dict(awareOfOtherIntelligentItemsWithinFt=60, rivalsEvenSameAlignment=True,
                     neverTotallyControlledOrSilenced=True,
                     source=anchor(rivalry, None)),
    )


def _bullet_run(text, intro_line):
    """The 4-space-indented bullet lines that follow an intro sentence.

    The source separates the bullets with blank lines; the run ends at the
    next non-blank, non-indented paragraph.
    """
    bullets = []
    for line in text[intro_line:]:
        if line.startswith('    '):
            bullets.append(line.strip())
        elif bullets and line.strip():
            break
    return bullets


def _rules(core):
    rules = core['inventory']['intelligentItemRules']
    if not rules:
        raise ValueError('No intelligent item rules in the core')
    return rules


def _roll_row(rows, roll, table):
    if type(roll) is not int or not 1 <= roll <= 100:
        raise ValueError(f'{table}: roll a d100 (1-100)')
    for row in rows:
        if row['rollFrom'] <= roll <= row['rollThrough']:
            return row
    raise ValueError(f'{table}: d100 roll {roll} falls in no row')


def _alignment_code(core, alignment):
    rules = _rules(core)
    code = str(alignment).strip().upper()
    if code in core['mechanics']['alignmentsById']:
        return code
    for row in rules['alignment']['rows']:
        if row['alignment'].casefold() == str(alignment).strip().casefold():
            return row['code']
    raise ValueError(f'Unknown alignment: {alignment!r}')


def alignment_corresponds(core, *, item_alignment, character_alignment):
    """Whether the character may handle the item without the pickup penalty.

    Exact correspondence always qualifies; an asterisked row also admits any
    character whose alignment shares the item's nonneutral portion.
    """
    item_code = _alignment_code(core, item_alignment)
    character_code = _alignment_code(core, character_alignment)
    if item_code == character_code:
        return True
    row = next(row for row in _rules(core)['alignment']['rows'] if row['code'] == item_code)
    if row['starred'] and STARRED_AXIS[item_code] in AXES_BY_CODE[character_code]:
        return True
    return False


def misaligned_wielder_levels(core, *, item_alignment, character_alignment, ego):
    """The pickup penalty for a misaligned wielder, by the item's ego band."""
    if type(ego) is not int or ego < 0:
        raise ValueError('Provide the item\'s ego score (a nonnegative integer)')
    corresponds = alignment_corresponds(core, item_alignment=item_alignment,
                                        character_alignment=character_alignment)
    levels = 0
    if not corresponds:
        levels = 1
        if 20 <= ego <= 29:
            levels = 2
        elif ego >= 30:
            levels = 3
    return dict(itemAlignment=_alignment_code(core, item_alignment),
                characterAlignment=_alignment_code(core, character_alignment),
                corresponds=corresponds, negativeLevels=levels,
                neverActualLevelLoss=True, remainsWhileItemInHand=True,
                cannotBeOvercome='including restoration spells',
                cumulativeWithOtherWielderPenalties=True)


def ego_score(core, *, enhancement_bonus=0, special_ability_bonus=0, lesser_powers=0,
              greater_powers=0, special_purpose=False, telepathy=False, read_languages=False,
              read_magic=False, intelligence_bonus=0, wisdom_bonus=0, charisma_bonus=0):
    """Score ego from the parsed point table; every weight is source-true."""
    supplied = dict(**{key: value for key, value in (
        ('enhancement-bonus', enhancement_bonus), ('special-ability-bonus', special_ability_bonus),
        ('lesser-power', lesser_powers), ('greater-power', greater_powers),
        ('special-purpose-and-dedicated-power', int(bool(special_purpose))),
        ('telepathy', int(bool(telepathy))), ('read-languages', int(bool(read_languages))),
        ('read-magic', int(bool(read_magic))), ('intelligence-bonus', intelligence_bonus),
        ('wisdom-bonus', wisdom_bonus), ('charisma-bonus', charisma_bonus))})
    for key, value in supplied.items():
        if type(value) is not int or value < 0:
            raise ValueError(f'{key}: provide a nonnegative integer')
    weights = {row['id']: row['points'] for row in _rules(core)['egoPoints']['rows']}
    breakdown = [dict(id=key, count=value, pointsEach=weights[key], points=value * weights[key])
                 for key, value in supplied.items() if value]
    return dict(total=sum(entry['points'] for entry in breakdown), breakdown=breakdown)


def dominance_check(core, *, item_ego, will_save_total):
    """Will DC = ego; success leaves the possessor dominant."""
    if type(item_ego) is not int or item_ego < 0 or type(will_save_total) is not int:
        raise ValueError('Provide the item\'s ego score and the possessor\'s Will save total')
    return dict(itemEgo=item_ego, willSaveDc=item_ego, willSaveTotal=will_save_total,
                dominant='possessor' if will_save_total >= item_ego else 'item',
                lasts='one day or until a critical situation',
                ego20OrHigherAlwaysConsidersItselfSuperior=item_ego >= 20)


def dominance_consequences(core, *, item_ego, will_save_total):
    """The dominance contest plus the prose consequences each side faces.

    A dominant item names its demanded concessions and, in extreme
    circumstances, its harsher measures; even a dominant possessor faces the
    dedicated power's refusal. Items are rivals within 60 feet and are never
    totally controlled or silenced.
    """
    rules = _rules(core)
    receipt = dominance_check(core, item_ego=item_ego, will_save_total=will_save_total)
    receipt['itemDominant'] = receipt.pop('dominant') == 'item'
    receipt['demandsIfItemDominant'] = [entry['text'] for entry in
                                        rules['dominanceConsequences']['demands']]
    receipt['harsherMeasuresIfItemDominant'] = [entry['text'] for entry in
                                                rules['dominanceConsequences']['harsherMeasures']]
    receipt['dedicatedPowerRefusalEvenWhenOwnerDominant'] = \
        rules['dedicatedPowers']['canRefuseEvenWhenOwnerDominant']
    receipt['rivalry'] = dict(rules['rivalry'])
    return receipt


def resolve_generation(core, *, alignment_roll=None, capabilities_roll=None,
                       lesser_rolls=(), greater_rolls=(), purpose_roll=None,
                       dedicated_roll=None):
    """Resolve the caller's d100 rolls against the generation tables.

    The power counts must match the capabilities row the caller rolled; a
    duplicate power roll is refused (roll again, per the prose).
    """
    rules = _rules(core)
    receipt = dict()
    if alignment_roll is not None:
        row = _roll_row(rules['alignment']['rows'], alignment_roll, 'Alignment')
        receipt['alignment'] = dict(roll=alignment_roll, alignment=row['alignment'],
                                    code=row['code'], starred=row['starred'],
                                    asteriskNote=rules['alignment']['asteriskNote'],
                                    source=row['source'])
    if capabilities_roll is None:
        raise ValueError('Roll on the capabilities table (d100)')
    row = _roll_row(rules['capabilitiesRoll']['rows'], capabilities_roll, 'Capabilities')
    receipt['capabilities'] = dict(
        roll=capabilities_roll, mentalAbilityScores=row['mentalAbilityScoresVerbatim'],
        scores=row['scores'], communication=row['communication'],
        communicationFootnotes=row['communicationFootnotes'],
        senses=row['senses'], priceModifierCp=row['priceModifierCp'],
        lesserPowerCount=row['lesserPowers'], greaterPowerCount=row['greaterPowers'],
        source=row['source'])
    if len(tuple(lesser_rolls)) != row['lesserPowers'] or len(tuple(greater_rolls)) != row['greaterPowers']:
        raise ValueError(f'The capabilities row calls for {row["lesserPowers"]} lesser and '
                         f'{row["greaterPowers"]} greater powers')
    resolved_lesser = [_roll_row(rules['lesserPowers']['rows'], roll, 'Lesser power')
                       for roll in lesser_rolls]
    if len({entry['power'] for entry in resolved_lesser}) != len(resolved_lesser):
        raise ValueError('The same lesser power was rolled twice — roll again')
    resolved_greater = [_roll_row(rules['greaterPowers']['rows'], roll, 'Greater power')
                        for roll in greater_rolls]
    if len({entry['power'] for entry in resolved_greater}) != len(resolved_greater):
        raise ValueError('The same greater power was rolled twice — roll again')
    receipt['lesserPowers'] = [dict(roll=roll, power=entry['power'],
                                    priceModifierCp=entry['priceModifierCp'],
                                    source=entry['source'])
                               for roll, entry in zip(lesser_rolls, resolved_lesser)]
    receipt['greaterPowers'] = [dict(roll=roll, power=entry['power'],
                                     priceModifierCp=entry['priceModifierCp'],
                                     source=entry['source'])
                                for roll, entry in zip(greater_rolls, resolved_greater)]
    if purpose_roll is not None:
        purpose = _roll_row(rules['purposeRoll']['rows'], purpose_roll, 'Purpose')
        receipt['purpose'] = dict(roll=purpose_roll, purpose=purpose['purpose'],
                                  starred=purpose['starred'], chooseOne=purpose['chooseOne'],
                                  neutralBalanceNote=rules['purposeRoll']['neutralBalanceNote'],
                                  source=purpose['source'])
    if dedicated_roll is not None:
        dedicated = _roll_row(rules['dedicatedPowers']['rows'], dedicated_roll, 'Dedicated power')
        receipt['dedicatedPower'] = dict(
            roll=dedicated_roll, power=dedicated['power'], priceModifierCp=dedicated['priceModifierCp'],
            operatesOnlyInPursuitOfSpecialPurpose=True, theItemCanRefuseEvenWhenOwnerDominant=True,
            ratherThanAGreaterPowerIfAppropriate=True,
            source=dedicated['source'])
    return receipt


# --- intelligence in play ---

# The canon's permanence gate: only permanent items can be intelligent —
# "potions, scrolls, and wands, among other items, are never intelligent",
# and charged items are excluded by the same sentence. The catalogue's
# families and the charged base ids are the corpus signals.
_NON_PERMANENT_FAMILIES = ('potion', 'scroll', 'wand', 'oil')
_CHARGED_ID_PREFIXES = ('magic:wand-', 'magic:staff-')
_ABILITY_IDS = ('cha', 'int', 'wis')


def _instance(inventory, instance_id):
    item = inventory['itemsByInstanceId'].get(instance_id)
    if item is None:
        raise ValueError(f'No such item instance: {instance_id}')
    return item


def _ability_bonus(score):
    return ability_modifier(score)


def bind_intelligence(core, inventory, instance_id, *, receipt, scores_by_ability,
                      enhancement_bonus=0, special_ability_bonus=0):
    """Bind a resolved generation receipt to an inventory instance, in place.

    The receipt comes from `resolve_generation`; the caller assigns the
    rolled mental-ability values onto the item's Intelligence, Wisdom, and
    Charisma (a permutation of the capabilities row's scores, never a guess),
    and supplies the item's enhancement and special-ability bonuses — the
    two ego inputs that live in the instance's magic state, not the tables.
    Everything else derives source-true: the power counts from the receipt,
    the special purpose from its presence, telepathy from the communication
    modes, and the read-languages (footnote 3 or 5) and read-magic (footnote
    5) abilities from the capabilities row's footnotes. Ego scores at bind
    time; a double binding refuses.
    """
    item = _instance(inventory, instance_id)
    core_item = core['inventory']['itemsById'].get(item['itemId'])
    if core_item is None:
        raise ValueError(f'Unknown catalogue item: {item["itemId"]}')
    charged = isinstance(core_item.get('itemUse'), dict) and 'initialCharges' in core_item['itemUse']
    consumable = 'timedDose' in core_item
    if (core_item.get('family') in _NON_PERMANENT_FAMILIES
            or item['itemId'].startswith(_CHARGED_ID_PREFIXES) or charged or consumable):
        raise ValueError('Only permanent magic items can be intelligent — '
                         'potions, scrolls, wands, oils, dosed items, and charged items never are')
    state = item.setdefault('state', {})
    if state.get('intelligence'):
        raise ValueError('This instance already carries a bound intelligence')
    if not isinstance(receipt, dict) or 'capabilities' not in receipt or 'alignment' not in receipt:
        raise ValueError('Bind the receipt resolve_generation returned')
    rules = _rules(core)
    caps = receipt['capabilities']
    rolled = list(caps.get('scores') or [])
    assignment = dict(scores_by_ability)
    if sorted(assignment) != list(_ABILITY_IDS) or sorted(assignment.values()) != sorted(rolled):
        raise ValueError('Assign the rolled scores onto Int, Wis, and Cha — '
                         f'the capabilities row rolled {rolled}')
    lesser = list(receipt.get('lesserPowers') or [])
    greater = list(receipt.get('greaterPowers') or [])
    for kind, entries, rows in (('lesser', lesser, rules['lesserPowers']['rows']),
                                ('greater', greater, rules['greaterPowers']['rows'])):
        for entry in entries:
            if not any(row['power'] == entry['power'] for row in rows):
                raise ValueError(f'Unknown {kind} power: {entry["power"]}')
    communication = list(caps.get('communication') or [])
    footnotes = list(caps.get('communicationFootnotes') or [])
    telepathy = any(mode.casefold() == 'telepathy' for mode in communication)
    read_languages = 3 in footnotes or 5 in footnotes
    read_magic = 5 in footnotes
    ego = ego_score(core, enhancement_bonus=enhancement_bonus,
                    special_ability_bonus=special_ability_bonus,
                    lesser_powers=len(lesser), greater_powers=len(greater),
                    special_purpose='purpose' in receipt, telepathy=telepathy,
                    read_languages=read_languages, read_magic=read_magic,
                    intelligence_bonus=max(0, _ability_bonus(assignment['int'])),
                    wisdom_bonus=max(0, _ability_bonus(assignment['wis'])),
                    charisma_bonus=max(0, _ability_bonus(assignment['cha'])))
    purpose = receipt.get('purpose') or {}
    dedicated = receipt.get('dedicatedPower') or {}
    profile = dict(
        alignment=dict(alignment=receipt['alignment']['alignment'],
                       code=receipt['alignment']['code'], starred=receipt['alignment']['starred']),
        scoresByAbility=dict(assignment), rolledScores=rolled,
        communication=communication, communicationVerbatim=caps.get('communicationVerbatim'),
        senses=caps.get('senses'),
        # LANGUAGES SPOKEN BY ITEM: Common plus one additional language per
        # point of Intelligence bonus (a negative bonus leaves just Common).
        languagesCount=max(1, 1 + _ability_bonus(assignment['int'])),
        telepathy=telepathy, readLanguages=read_languages, readMagic=read_magic,
        lesserPowers=[entry['power'] for entry in lesser],
        greaterPowers=[entry['power'] for entry in greater],
        specialPurpose=purpose.get('purpose'),
        dedicatedPower=dedicated.get('power'),
        ego=dict(total=ego['total'], breakdown=ego['breakdown']),
        source=rules['source'])
    state['intelligence'] = profile
    return deepcopy(profile)


def bound_intelligence(core, inventory, instance_id):
    """The bound profile, or None when the instance is not intelligent."""
    item = _instance(inventory, instance_id)
    bound = item.get('state', {}).get('intelligence')
    return deepcopy(bound) if bound else None


def wielder_penalty(core, inventory, instance_id, *, character_alignment):
    """The pickup/wield penalty against a bound item's alignment and ego."""
    bound = bound_intelligence(core, inventory, instance_id)
    if bound is None:
        raise ValueError('This instance carries no bound intelligence')
    return misaligned_wielder_levels(core, item_alignment=bound['alignment']['alignment'],
                                     character_alignment=character_alignment,
                                     ego=bound['ego']['total'])


def resolve_personality_conflict(core, inventory, instance_id, *, holder_id,
                                 will_save_total, day_id=None):
    """Run the personality conflict for a possessor and record it on the state.

    The possessor makes a Will save (DC = the item's ego); success leaves the
    possessor dominant, failure the item, lasting one day or until a critical
    situation. The receipt carries the demanded concessions and harsher
    measures a dominant item imposes and the rivalry facts. A standing
    conflict refuses until released.
    """
    bound = bound_intelligence(core, inventory, instance_id)
    if bound is None:
        raise ValueError('This instance carries no bound intelligence')
    if not isinstance(holder_id, str) or not holder_id.strip():
        raise ValueError('Name the possessor the item conflicts with')
    state = inventory['itemsByInstanceId'][instance_id].setdefault('state', {})
    standing = state.get('personality')
    if standing and standing.get('standing'):
        raise ValueError('A personality conflict already stands — release it first '
                         '(one day elapsed, or a critical situation)')
    receipt = dominance_consequences(core, item_ego=bound['ego']['total'],
                                     will_save_total=will_save_total)
    record = dict(holderId=holder_id, standing=True, dayId=day_id,
                  itemEgo=bound['ego']['total'], willSaveTotal=will_save_total,
                  itemDominant=receipt['itemDominant'])
    state['personality'] = record
    return dict(record, receipt=receipt)


def release_personality_conflict(core, inventory, instance_id, *, reason):
    """End a standing conflict: the day elapsed, or a critical situation came."""
    state = _instance(inventory, instance_id).setdefault('state', {})
    standing = state.get('personality')
    if not standing or not standing.get('standing'):
        raise ValueError('No personality conflict stands for this instance')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the conflict ends')
    standing['standing'] = False
    standing['releasedReason'] = reason.strip()
    return deepcopy(standing)
