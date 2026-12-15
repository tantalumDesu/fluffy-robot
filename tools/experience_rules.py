"""Pure experience-award and encounter-level arithmetic.

No file access, no imports of tools that read files: the functions operate on
the typed ``mechanics.experienceAwards`` / ``mechanics.encounterLevels``
structures (plain dicts) so that runtime code (tools/experience.py), the
builders, and the tests all share one implementation and nothing is
re-derived downstream (AGENTS.md: everything wired through as much as
possible).

Canon basis (DMG 3.5, transcribed in EXPERIENCE AWARDS.txt / ENCOUNTER
LEVELS.txt): the base award for a defeated monster is the printed Table 2-6
cell at the character's level row and the monster's CR. Fractional CRs are
calculated as if the creature were CR [numerator], then divided by the
denominator ("calculate XP as if the creature were CR 1, then divide the
result by 2"; the extension to any m/n fraction is DM-blessed, 2026-12-14). CRs above 20 double the award two levels below. The award is
divided by the party size (exact rational division; the per-character total
rounds half up once at the end, the table's own convention). Encounter
selection and group ELs come from Table 3-1 cells, the mixed-pair rule
(CR one below EL plus a companion three below), and the doubling rule
(two same-CR monsters add 2 to the EL; each doubling adds 2; not for CR 1
or lower).

Epic basis (ELH ch. 3, transcribed in EPIC EXPERIENCE AWARDS.txt / EPIC
ENCOUNTERS.txt): Table 3-9 rows cover party levels 21st-40th at CR 14-40
with the same '*'/'**' policy, and the printed formulas (300/400/200 x
level at CR = level/+1/-1, doubling or halving per 2 CR) cover levels and
CRs above the grid. Table 3-8 gives epic encounter mixes for rows 21st-30th
and 40th plus an 'Any' row of EL-relative cells that generates every other
party level, so nothing above the printed rows is invented.
"""
from fractions import Fraction

__all__ = [
    'round_half_up', 'parse_cr', 'cr_label', 'row_for_level', 'base_award',
    'award_bounds', 'character_awards', 'count_bands_for_el',
    'el_options_for_group', 'el_by_doubling', 'mixed_pair_for_el',
    'el_for_mixed_pair', 'difficulty_for',
    'epic_award_formula', 'instantiate_epic_row', 'el_options_from_any_row',
]


def round_half_up(value):
    """Round a Fraction or float to an int, ties away from zero for positives.

    The printed table rounds this way (262.5 -> 263 at level 7); the same
    convention covers fractional-CR divisions and per-character totals.
    """
    return int(Fraction(value) + Fraction(1, 2)) if value >= 0 else -int(-Fraction(value) + Fraction(1, 2))


def parse_cr(text):
    """Parse a printed CR ('7', '1/2', '19+') to int or Fraction ('19+' -> (19, True))."""
    text = str(text).strip()
    if text.endswith('+'):
        base = parse_cr(text[:-1])
        if not isinstance(base, int):
            raise ValueError('Unsupported CR qualifier: %r' % text)
        return (base, True)
    if '/' in text:
        numerator, denominator = text.split('/', 1)
        return Fraction(int(numerator), int(denominator))
    return int(text)


def cr_label(cr):
    """Inverse of parse_cr for int/Fraction values."""
    if isinstance(cr, tuple):
        return '%d+' % cr[0]
    if isinstance(cr, Fraction):
        return '%d/%d' % (cr.numerator, cr.denominator)
    return str(int(cr))


def row_for_level(rows, level):
    """Find the printed Table 2-6 row covering a character level."""
    for row in rows:
        if row['minLevel'] <= level <= row['maxLevel']:
            return row
    raise ValueError('No experience-award row covers character level %r' % level)


def base_award(rows, level, cr, formula=None):
    """Base XP award for one character of ``level`` defeating one ``cr`` monster.

    ``rows`` covers the printed Table 2-6 levels 1-20 and the epic Table 3-9
    levels 21st-40th (each row keeps its minLevel/maxLevel). ``cr`` is an int,
    a Fraction, or a printed label. Integer CRs read the printed cell
    (unsupported cells raise ValueError - both tables send them to ad hoc
    awards). Fractional CRs follow the printed rule: as if CR [numerator],
    divided by the denominator. At levels 1-20, CRs above 20 double the award
    two levels below (DMG 38). Above the printed ranges (level over 40th, or
    CR over 40 against an epic party) the printed epic formulas apply when
    ``formula`` is given, with the tables' eight-CR ad hoc policy.
    """
    if isinstance(cr, str):
        cr = parse_cr(cr)
    if isinstance(cr, tuple):
        raise ValueError('base_award needs an exact CR, got %r' % (cr,))
    if isinstance(cr, Fraction):
        if cr.denominator == 1:
            cr = cr.numerator
        else:
            award = base_award(rows, level, cr.numerator, formula=formula)
            return round_half_up(Fraction(award, cr.denominator))
    cr = int(cr)
    if level < 1:
        raise ValueError('Character level must be positive, got %r' % level)
    if level <= 20:
        if cr > 20:
            return 2 * base_award(rows, level, cr - 2, formula=formula)
    elif level > 40 or cr > 40:
        if formula is None:
            raise ValueError('level %d CR %d needs the epic award formula' % (level, cr))
        return epic_award_formula(formula, level, cr)
    row = row_for_level(rows, level)
    key = str(cr)
    if key in row['awardsByCr']:
        return row['awardsByCr'][key]
    raise ValueError('CR %s is unsupported at level %d (see the ad hoc rules)' % (key, level))


def award_bounds(rows, level):
    """Printed row minimum and maximum: the least and most XP per defeated monster."""
    row = row_for_level(rows, level)
    values = row['awardsByCr'].values()
    return (min(values), max(values))


def character_awards(rows, monsters, party_levels, formula=None):
    """Per-character XP for a party that defeated ``monsters``.

    ``monsters`` is an iterable of ``(count, cr)`` with ``cr`` an int, Fraction,
    or printed label. Follows the printed six-step procedure: each character's
    award is the sum over monsters of count x base award for that character's
    level, divided by the party size (exact division; totals round half up).
    """
    party_levels = list(party_levels)
    if not party_levels:
        raise ValueError('A party needs at least one character')
    size = len(party_levels)
    resolved = [(int(count), parse_cr(cr) if isinstance(cr, str) else cr)
                for count, cr in monsters]
    for count, cr in resolved:
        if count < 1:
            raise ValueError('Monster counts must be positive, got %r' % count)
    per_character = []
    for level in party_levels:
        total = Fraction(0)
        shares = []
        for count, cr in resolved:
            award = base_award(rows, level, cr, formula=formula)
            share = Fraction(count * award, size)
            total += share
            shares.append({'count': count, 'cr': cr_label(cr), 'baseAward': award,
                           'share': round_half_up(share)})
        per_character.append({'level': level, 'xp': round_half_up(total),
                              'shares': shares})
    return {'partySize': size, 'perCharacter': per_character}


def count_bands_for_el(el_rows, el, cr):
    """Table 3-1 selection: count bands whose cell offers ``cr`` at ``el``.

    Returns a list of (min, max) creature counts; '' options and mixed-pair
    cells are not selection options for a single CR.
    """
    cr = parse_cr(cr) if isinstance(cr, str) else cr
    wanted = cr_label(cr)
    row = next((r for r in el_rows if r.get('encounterLevel') == el), None)
    if row is None:
        raise ValueError('No encounter-number row covers EL %r' % el)
    bands = []
    for column, band in (('1', (1, 1)), ('2', (2, 2)), ('3', (3, 3)), ('4', (4, 4)),
                         ('5\u20136', (5, 6)), ('7\u20139', (7, 9)), ('10\u201312', (10, 12))):
        for option in row['creaturesByCount'][column].split(', '):
            if parse_cr(option) == cr:
                bands.append(band)
                break
    return bands


def el_options_for_group(el_rows, count, cr):
    """Table 3-1 reverse: which ELs a uniform group falls at.

    One creature of an integer CR is the creature's own CR (the printed
    definition). For larger groups the printed cells that list the CR exactly
    are returned in ascending order; overlapping printed cells (for example
    three CR 1 monsters, listed at EL 2 and EL 3) return every match.
    """
    cr = parse_cr(cr) if isinstance(cr, str) else cr
    if count == 1:
        if isinstance(cr, int):
            return [cr]
        raise ValueError('A single fractional-CR creature is below the table')
    column = _count_column(count)
    if column is None:
        return []
    wanted = cr_label(cr)
    return [r['encounterLevel'] for r in el_rows
            if wanted in r['creaturesByCount'][column].split(', ')]


def _count_column(count):
    """Grid column key for a creature count (None for counts the tables cap)."""
    column = {2: '2', 3: '3', 4: '4'}.get(count)
    if column is None:
        for low, high, key in ((5, 6, '5\u20136'), (7, 9, '7\u20139'), (10, 12, '10\u201312')):
            if low <= count <= high:
                return key
    return column


def el_by_doubling(count, cr):
    """The printed doubling rule: two same-CR monsters add 2; each doubling adds 2.

    Not for CR 1 or lower (the printed caveat - Table 3-1 handles those).
    Counts that are not powers of two beyond the pair are unsupported here.
    """
    cr = parse_cr(cr) if isinstance(cr, str) else cr
    if not isinstance(cr, int) or cr <= 1:
        return None
    if count < 2 or count & (count - 1):
        return None
    doublings = count.bit_length() - 1
    return cr + 2 * doublings


def mixed_pair_for_el(el_rows, el):
    """The Mixed Pair column: (CR one below the EL, CR three below)."""
    row = next((r for r in el_rows if r.get('encounterLevel') == el), None)
    if row is None:
        raise ValueError('No encounter-number row covers EL %r' % el)
    high, low = row['creaturesByCount']['mixedPair'].split('+')
    return (parse_cr(high), parse_cr(low))


def el_for_mixed_pair(cr_a, cr_b):
    """Mixed-pair rule: a companion two CRs below the leader makes EL = leader CR + 1."""
    cr_a = parse_cr(cr_a) if isinstance(cr_a, str) else cr_a
    cr_b = parse_cr(cr_b) if isinstance(cr_b, str) else cr_b
    if isinstance(cr_a, int) and isinstance(cr_b, int) and cr_a - cr_b == 2:
        return cr_a + 1
    return None


def difficulty_for(el_bands, el, party_level):
    """Table 3-2 difficulty id for an encounter level against a party level."""
    delta = el - party_level
    matches = [difficulty_id for difficulty_id, (low, high) in el_bands.items()
               if (low is None or delta >= low) and (high is None or delta <= high)]
    if not matches:
        raise ValueError('No difficulty band covers EL %+d vs party level %d' % (delta, party_level))
    # 'easy' and 'easy-if-handled-properly' share a band; only the plain
    # 'easy' band is derivable from EL arithmetic (the trick version is a DM
    # judgment call), so prefer 'easy' when both match.
    return 'easy' if 'easy' in matches else matches[0]


def _el_relative_offsets(cell):
    """Offsets from EL in an epic 'Any'-row cell.

    'EL\u20133' -> (-3,); 'EL\u20131, EL, EL+1' -> (-1, 0, 1). The mixed-pair
    cell ('EL\u20131 + EL\u20133') is split by the caller.
    """
    offsets = []
    for token in cell.split(', '):
        token = token.strip()
        if token == 'EL':
            offsets.append(0)
        elif token.startswith('EL'):
            suffix = token[2:].replace('\u2013', '-').replace('\u2212', '-')
            offsets.append(int(suffix))
        else:
            raise ValueError('Not an EL-relative cell token: %r' % token)
    return tuple(offsets)


def instantiate_epic_row(any_row, level):
    """The printed 'Any' row of Table 3-8 instantiated at ``level``.

    The epic encounter table prints rows 21st-30th and 40th and then an 'Any'
    row whose cells are EL-relative ('EL\u20133', 'EL\u20131, EL, EL+1',
    'EL\u20131 + EL\u20133'). Every other party level's mix follows from that
    printed row, so levels without a printed row are printed rule, not
    derivation.
    """
    if not isinstance(level, int) or level < 21:
        raise ValueError('The epic Any row covers party levels 21+, got %r' % level)
    cells = {}
    for column, cell in any_row['creaturesByCount'].items():
        if ' + ' in cell:
            high, low = cell.split(' + ')
            cells[column] = '%d + %d' % (level + _el_relative_offsets(high)[0],
                                         level + _el_relative_offsets(low)[0])
        else:
            cells[column] = ', '.join(str(level + offset)
                                      for offset in _el_relative_offsets(cell))
    return {'partyLevel': level, 'encounterLevel': level,
            'creaturesByCount': cells, 'derivedFrom': any_row.get('source')}


def el_options_from_any_row(any_row, count, cr):
    """Group ELs from the printed epic 'Any' row (uniform groups, count >= 2).

    The count column's EL-relative cell decides (two creatures of CR x sit at
    x+2, and so on). Covers group ELs beyond the printed rows.
    """
    cr = parse_cr(cr) if isinstance(cr, str) else cr
    if count == 1 or not isinstance(cr, int):
        return []
    column = _count_column(count)
    if column is None:
        return []
    return [cr - offset for offset in _el_relative_offsets(any_row['creaturesByCount'][column])]


def epic_award_formula(formula, level, cr):
    """The printed award formulas for levels and CRs above the epic grid.

    Typed anchors (from the formula data): ``awardIfCrEqualsLevel`` x level
    when CR = level, ``awardIfCrEqualsLevelPlusOne`` x level at CR = level +
    1, ``awardIfCrEqualsLevelMinusOne`` x level at CR = level - 1, multiplied
    by ``perTwoCrIncreaseMultiplier`` per 2 CR up and
    ``perTwoCrDecreaseMultiplier`` per 2 CR down. The tables' notes carry
    over: eight or more CRs below or above the party level is ad hoc.
    """
    if isinstance(cr, str):
        cr = parse_cr(cr)
    cr = int(cr)
    if level < 1:
        raise ValueError('Character level must be positive, got %r' % level)
    delta = cr - level
    if delta <= -8 or delta >= 8:
        raise ValueError('CR %d is ad hoc at level %d (eight or more CRs away)' % (cr, level))
    if delta == 0:
        multiplier = Fraction(formula['awardIfCrEqualsLevel'])
    elif delta > 0:
        if delta % 2:
            base, steps = formula['awardIfCrEqualsLevelPlusOne'], (delta - 1) // 2
        else:
            base, steps = formula['awardIfCrEqualsLevel'], delta // 2
        multiplier = Fraction(base) * Fraction(str(formula['perTwoCrIncreaseMultiplier'])) ** steps
    else:
        if delta % 2:
            base, steps = formula['awardIfCrEqualsLevelMinusOne'], (-delta - 1) // 2
        else:
            base, steps = formula['awardIfCrEqualsLevel'], -delta // 2
        multiplier = Fraction(base) * Fraction(str(formula['perTwoCrDecreaseMultiplier'])) ** steps
    return round_half_up(Fraction(level) * multiplier)
