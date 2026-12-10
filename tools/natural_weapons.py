"""Natural weapon types shared by racial, creature and transformation rosters."""
import re

TYPES = {
    'bite': ('bludgeoning', 'piercing', 'slashing'),
    'claw': ('piercing', 'slashing'), 'talon': ('piercing', 'slashing'),
    'gore': ('piercing',), 'slam': ('bludgeoning',), 'hoof': ('bludgeoning',),
    'stamp': ('bludgeoning',), 'tail-slap': ('bludgeoning',),
    'arm': ('bludgeoning',), 'tentacle': ('bludgeoning',), 'sting': ('piercing',),
    'quill': ('piercing',), 'rake': ('piercing', 'slashing'), 'wing': ('bludgeoning',),
    'head-butt': ('bludgeoning',),
}
ALIASES = {'quills': 'quill', 'claws': 'claw', 'foreclaws': 'claw', 'talons': 'talon', 'hooves': 'hoof',
           'stamps': 'stamp', 'arms': 'arm', 'tentacles': 'tentacle', 'tail slap': 'tail-slap',
           'head butt': 'head-butt'}
FEAT = 'improved-natural-attack'


def catalog():
    progressions = ('1 1d2 1d3 1d4 1d6 1d8 2d6 3d6 4d6 6d6 8d6 12d6',
                    '1d10 2d8 3d8 4d8 6d8 8d8 12d8')
    steps = {a: b for seq in progressions for a, b in zip(seq.split(), seq.split()[1:])}
    steps.update({'2d4': '2d6', '1d12': '3d6'})
    return dict(typesById={key: dict(name=key.replace('-', ' ').title(), damageTypes=list(types))
                           for key, types in TYPES.items()}, improvedDamageDiceByDice=steps)


def weapon(name, damage, *, count=1, damage_types=None, **details):
    key = ALIASES.get(name.lower(), name.lower())
    if key not in TYPES:
        raise ValueError(f'Unknown natural weapon type: {name}')
    dice = re.match(r'\d+(?:d\d+)?', damage)
    return dict(kind='natural-weapon', naturalAttackId=key, name=name, count=count,
                damageDice=dice[0] if dice else None, damageText=damage,
                damageTypes=list(TYPES[key] if damage_types is None else damage_types), **details)


def creature_roster(text):
    """Extract named natural attacks; keep the source routine and its alternatives."""
    rows = [line.strip() for line in text.splitlines()]
    routine = next((value for label, value in zip(rows, rows[1:]) if label == 'Full Attack'), '')
    names = '|'.join(re.escape(key) for key in sorted(TYPES.keys() | ALIASES.keys(), key=len, reverse=True))
    pattern = rf'(?:^|(?<=\s))(?:(\d+(?:d\d+)?)\s+)?({names})\s+([+−–-]\d+)\s+(melee|ranged)\*?\s*\(([^)]+)\)'
    return [weapon(name, damage, count=(count if "d" in count else int(count or 1)), attackBonus=int(bonus.replace('−', '-').replace('–', '-')),
                   attackMode=mode.lower(), routineText=routine)
            for count, name, bonus, mode, damage in re.findall(pattern, routine, re.I)]


def pounce_roster(text):
    """Rake is two extra claws after a confirmed pounce (a charge)."""
    if not re.search(r'^Pounce \(Ex\):.*\btwo rake attacks\b', text, re.M | re.I):
        return []
    rake = re.search(r'^Rake \(Ex\): Attack bonus ([+−–-]\d+) melee, damage ([^\s.]+)', text, re.M | re.I)
    if rake is None:
        return []
    bonus, damage = rake.groups()
    return [weapon('claw', damage, count=2, attackBonus=int(bonus.replace('−', '-').replace('–', '-')),
                   attackMode='melee', attackLabel='Rake', requiresConfirmedPounce=True)]


def selection_ids(*rosters):
    return {entry['naturalAttackId'] for roster in rosters for entry in roster}


def owned_types(feats):
    return {p.get('choices', {}).get('naturalAttackId') for p in feats if p.get('featId') == FEAT}


def source_improved_natural_attacks(feat_text, roster, confirmed=None):
    """Resolve feats already reflected in printed damage, without guessing.

    Unnamed entries remain ambiguous: a stat block can omit attacks from its
    ordinary routine. Callers may explicitly confirm the complete selection.
    """
    attacks = selection_ids(roster)
    if not feat_text:
        if confirmed is None:
            return set(), True
        selected = set(confirmed)
        if len(selected) != len(confirmed) or not selected <= attacks:
            raise ValueError('Confirmed source Improved Natural Attack choices must match listed attacks')
        return selected, False
    names = re.findall(r'\bImproved Natural Attack\b(?:\s*\(([^)]*)\))?', feat_text, re.I)
    explicit, unresolved = set(), 0
    for name in names:
        key = ALIASES.get(name.strip().casefold(), name.strip().casefold())
        if key and key in attacks:
            explicit.add(key)
        else:
            unresolved += 1
    if confirmed is not None:
        selected = set(confirmed)
        if (len(selected) != len(confirmed) or len(selected) != len(names)
                or not explicit <= selected or not selected <= attacks):
            raise ValueError('Confirmed source Improved Natural Attack choices must match the printed feats and attacks')
        return selected, False
    return explicit, bool(unresolved)


def project(core, roster, feats, *, source_attack_feats=(), source_feats_ambiguous=False,
            require_source_feat_confirmation=False):
    steps = core['mechanics']['naturalWeapons']['improvedDamageDiceByDice']
    selected = owned_types(feats)
    result = []
    for entry in roster:
        attack = dict(entry)
        if attack['naturalAttackId'] in selected:
            source_flag = attack.get('sourceIncludesImprovedNaturalAttack')
            if source_flag not in (None, True, False) or type(source_flag) not in (bool, type(None)):
                raise ValueError('sourceIncludesImprovedNaturalAttack must be a boolean')
            if attack['naturalAttackId'] in source_attack_feats or source_flag is True:
                attack['needsReview'] = 'Improved Natural Attack is already reflected in the source damage; do not apply it again.'
                result.append(attack)
                continue
            if source_feats_ambiguous or require_source_feat_confirmation and source_flag is None:
                attack['needsReview'] = 'Confirm the source Improved Natural Attack choices before changing printed damage.'
                result.append(attack)
                continue
            base = attack['damageDice']
            attack['baseDamageDice'] = base
            if base not in steps:
                attack['needsReview'] = 'Confirm the Improved Natural Attack damage step for these base dice.'
            else:
                attack['damageDice'] = steps[base]
                attack['damageText'] = steps[base] + entry['damageText'][len(base):]
        result.append(attack)
    return result


def attach_sheet_numbers(roster, enhancements=()):
    """Add computed sheet numbers to projected roster lines.

    Enhancements are resolved grants: each names its appliesTo ('single-attack'
    with a naturalAttackId, or 'all-attacks') and amount. Per attack the
    enhancement is the highest applicable grant — they are all enhancement
    bonuses and never stack — and it adds to both the attack total and damage.
    Source-printed attackBonus stays untouched beside the computed total.
    """
    result = []
    for entry in roster:
        attack = dict(entry)
        applicable = [grant['amount'] for grant in enhancements
                      if grant['appliesTo'] == 'all-attacks'
                      or grant.get('naturalAttackId') == attack['naturalAttackId']]
        enhancement = max(applicable, default=0)
        if enhancement:
            attack['enhancement'] = enhancement
        if 'attackBonus' in attack:
            attack['attackBonusTotal'] = attack['attackBonus'] + enhancement
        attack['damageBonus'] = enhancement
        result.append(attack)
    return result


def form_roster(core, form_id, custom_forms=None):
    if form_id in (custom_forms or {}):
        return [entry for entry in custom_forms[form_id] if not entry.get('requiresConfirmedPounce')]
    return core['companions']['creaturesById'][form_id]['naturalWeapons']


def form_pounce_roster(core, form_id, custom_forms=None):
    if form_id in (custom_forms or {}):
        return [entry for entry in custom_forms[form_id] if entry.get('requiresConfirmedPounce')]
    return core['companions']['creaturesById'][form_id].get('pounceNaturalWeapons', ())
