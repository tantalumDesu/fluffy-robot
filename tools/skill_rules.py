"""Skill identifiers, class-skill matching and synergy projections."""
import re

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

# Existing catalog entries whose text does not occur in the checked-in canon.
UNVERIFIED_SYNERGIES = frozenset(('perform-to-appraise', 'perform-to-concentration',
    'diplomacy-to-rally-checks', 'intimidate-to-rally-checks',
    'decipher-script-to-spellcraft', 'knowledge-local-to-survival'))


UNVERIFIED_SYNERGY_TEXTS = frozenset(('If you have 5 or more ranks in Decipher Script, you get a +2 bonus on Spellcraft checks to identify the effects of a rune circle.', 'If you have 5 or more ranks in Diplomacy, you gain a +2 bonus on rally checks.', 'If you have 5 or more ranks in Intimidate, you gain a +2 bonus on rally checks.', 'If you have 5 or more ranks in Knowledge (local), you gain a +2 bonus on Survival checks within urban areas covered by your expertise in that skill.', 'If you have 5 or more ranks in any Perform skill, you get a +2 bonus on Appraise checks related to performances using that Perform skill.', 'If you have 5 or more ranks in any Perform skill, you get a +2 bonus on Concentration checks to resist heckling while using that skill.'))

def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.casefold()).strip('-')


def skill_definition(core, key):
    base, sep, specialty = key.partition(':')
    definition = next((row for row in core['skills']['skills'] if row['id'] == base), None)
    if definition is None or bool(definition.get('specialized')) != bool(sep) \
            or (sep and not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', specialty)):
        raise ValueError(f'Invalid skill identifier: {key}')
    if base in ('knowledge', 'perform') and specialty not in {slug(row['name']) for row in definition['specialties']}:
        raise ValueError(f'Unknown skill specialty: {key}')
    return definition


def class_skill(core, class_id, key, domains=(), expert_skills=()):
    skill_definition(core, key)
    base, _, specialty = key.partition(':')
    classes = {row['id']: row for row in core['progression']['classes']}
    cls = classes[class_id]
    while cls.get('extends'):
        cls = classes[cls['extends']]
    if cls['id'] == 'expert' and key in expert_skills:
        return True
    if cls['id'] == 'cleric':
        by_id = {row['id']: row for row in core['magic']['domains']}
        granted = {skill for domain in domains for skill in by_id[domain].get('skillRules', {}).get('classSkills', ())}
        if key in granted or base + ':*' in granted:
            return True
    for row in cls['classSkills']:
        if row['skillId'] != base:
            continue
        selected = row.get('specialty')
        if not selected or selected.startswith('all skills') or specialty in {slug(part) for part in selected.split('/')}:
            return True
    return False


def synergies(core, ranks):
    effects, rows = [], []
    specialized = {row['id'] for row in core['skills']['skills'] if row.get('specialized')}
    for rule in core['skills']['synergies']:
        if rule['id'] in UNVERIFIED_SYNERGIES:
            continue
        source = rule['from']
        base = source['skillId']
        specialty = source.get('specialty')
        prefix = base + ':'
        keys = ([prefix + slug(specialty)] if specialty else
                [k for k in ranks if k.startswith(prefix)] if base in specialized else [base])
        for key in keys:
            if ranks.get(key, 0) < rule['minRanks']:
                continue
            target = rule.get('to')
            target_key = (target['skillId'] + (':' + slug(target['specialty']) if target.get('specialty') else '')) if target else None
            if target_key and not rule.get('condition') and not rule.get('toCheck'):
                effects.append((dict(id='synergy:' + rule['id'] + ':' + key, operation='modifier',
                                     statId='skill:' + target_key, amount=rule['bonus'],
                                     bonusType=None, stacking='once-per-effect'), {}))
            else:
                rows.append(dict(sourceId='synergy:' + rule['id'], sourceSkillId=key,
                                 stat=target_key or rule.get('toCheck'), amount=rule['bonus'],
                                 bonusType=None, condition=rule.get('condition'), excerpt=rule['text'],
                                 sourceVerified=rule['id'] not in UNVERIFIED_SYNERGIES))
    return effects, rows


def domain_skill_catalog(lines):
    """Extract source-anchored cleric class skills and fixed domain grants."""
    patterns = {
        'animal': ('Add Knowledge (nature) to your list of cleric class skills.', ['knowledge:nature'], [], []),
        'plant': ('Add Knowledge (nature) to your list of cleric class skills.', ['knowledge:nature'], [], []),
        'knowledge': ('Add all Knowledge skills to your list of cleric class skills.', ['knowledge:*'], [], []),
        'travel': ('Add Survival to your list of cleric class skills.', ['survival'], [], []),
        'trickery': ('Add Bluff, Disguise, and Hide to your list of cleric class skills.', ['bluff', 'disguise', 'hide'], [], []),
        'community': ('Gain a +2 competence bonus on Diplomacy checks.', [],
                      [dict(skillId='diplomacy', amount=2, bonusType='competence')], []),
        'wealth': ('Add Appraise to your list of cleric class skills. You gain Skill Focus (Appraise) as a bonus feat.',
                   ['appraise'], [], [dict(featId='skill-focus', choices={'skillId': 'appraise'})]),
        'planning': ('You gain Extend Spell as a bonus feat.', [], [], [dict(featId='extend-spell')]),
        'undeath': ('You gain Extra Turning as a bonus feat.', [], [], [dict(featId='extra-turning')]),
    }
    found, current = {}, None
    for line_no, text in enumerate(lines, 1):
        heading = re.fullmatch(r'([A-Z ]+) DOMAIN', text.strip())
        if heading:
            current = slug(heading[1])
        if current in patterns and patterns[current][0] in text:
            phrase, classes, modifiers, feats = patterns[current]
            if current in found:
                raise ValueError(f'Duplicate domain skill grant: {current}')
            found[current] = dict(classSkills=classes, skillModifiers=modifiers, bonusFeats=feats,
                                  source=dict(file='DOMAINS.txt', line=line_no), excerpt=text.strip())
    if set(found) != set(patterns):
        raise ValueError(f'Domain skill/feat source drift: {sorted(set(patterns) - set(found))}')
    return found


def domain_bonus_feats(core, domains):
    by_id = {row['id']: row for row in core['magic']['domains']}
    return [dict(feat, source='domain:' + key, granted=True)
            for key in domains for feat in by_id[key].get('skillRules', {}).get('bonusFeats', ())]


def familiar_master_catalog(lines):
    """Parse the familiar benefit table; keep light-dependent benefits conditional."""
    catalog = {}
    skill_names = {'Listen': 'listen', 'Move Silently': 'move-silently', 'Spot': 'spot',
                   'Climb': 'climb', 'Appraise': 'appraise', 'Bluff': 'bluff'}
    for line_no, line in enumerate(lines, 1):
        if '\t' not in line or 'Master gains' not in line:
            continue
        name, text = (part.strip() for part in line.split('\t', 1))
        key = slug(name)
        hp = re.fullmatch(r'Master gains \+(\d+) hit points', text)
        match = re.fullmatch(r'Master gains a \+(\d+) bonus on (.+?) (checks|saves)(?: (.+))?', text)
        if hp:
            record = dict(statId='max-hp', amount=int(hp[1]), condition=None)
        elif match:
            amount, target, kind, condition = match.groups()
            if kind == 'checks' and target in skill_names:
                stat = 'skill:' + skill_names[target]
            elif kind == 'saves' and target in ('Fortitude', 'Reflex'):
                stat = 'save:' + {'Fortitude': 'fort', 'Reflex': 'ref'}[target]
            else:
                raise ValueError(f'Unknown familiar master bonus: {line}')
            record = dict(statId=stat, amount=int(amount), condition=condition)
        else:
            raise ValueError(f'Unrecognized familiar master bonus: {line}')
        if key in catalog:
            raise ValueError(f'Duplicate familiar master bonus: {key}')
        record.update(source=dict(file='FAMILIARS.txt', line=line_no), excerpt=text)
        catalog[key] = record
    if len(catalog) != 10:
        raise ValueError(f'Expected 10 familiar master benefits, found {len(catalog)}')
    return catalog


def familiar_skills(core, familiar_scores, master_ranks, familiar_ranks, misc_bonuses=None):
    """Compare confirmed allocations; never derive ranks from a printed total.

    The optional per-skill misc amount is the familiar's confirmed non-rank,
    non-ability modifier (including any applicable racial/size/feat effects).
    An absent amount is unknown, not zero.
    """
    from fractions import Fraction
    if master_ranks is None or familiar_ranks is None:
        return None
    if not isinstance(master_ranks, dict) or not isinstance(familiar_ranks, dict):
        raise ValueError('Familiar and master skill ranks must be complete mappings')
    if misc_bonuses is not None and not isinstance(misc_bonuses, dict):
        raise ValueError('Familiar skill miscellaneous modifiers must be a mapping')
    values = {}
    for ranks in (master_ranks, familiar_ranks):
        for key, amount in ranks.items():
            skill_definition(core, key)
            try:
                rank = Fraction(str(amount))
            except (ValueError, ZeroDivisionError):
                raise ValueError(f'Invalid familiar skill rank: {key}') from None
            if isinstance(amount, bool) or rank < 0 or (rank * 2).denominator != 1:
                raise ValueError(f'Invalid familiar skill rank: {key}')
    for key, amount in (misc_bonuses or {}).items():
        skill_definition(core, key)
        if type(amount) is not int:
            raise ValueError(f'Invalid familiar skill miscellaneous modifier: {key}')
    for key in sorted(set(master_ranks) | set(familiar_ranks)):
        skill = skill_definition(core, key)
        if key.startswith('speak-language:'):
            continue
        master = Fraction(str(master_ranks.get(key, 0)))
        familiar = Fraction(str(familiar_ranks.get(key, 0)))
        effective = max(master, familiar)
        if not effective:
            continue
        ability = (skill.get('keyAbility') or '').lower()
        score = familiar_scores.get(ability)
        modifier = None if score is None else ability_modifier(score)
        trained = not skill.get('trainedOnly') or int(effective) >= 1 or key.startswith('knowledge:')
        misc = (misc_bonuses or {}).get(key)
        total = None if modifier is None or misc is None or not trained else int(effective) + modifier + misc
        values[key] = dict(masterRanks=float(master) if master.denominator != 1 else int(master),
                           familiarRanks=float(familiar) if familiar.denominator != 1 else int(familiar),
                           effectiveRanks=float(effective) if effective.denominator != 1 else int(effective),
                           abilityModifier=modifier, miscModifier=misc, trained=trained, total=total,
                           requiresAbilityReview=True)
        if key.startswith('knowledge:') and int(effective) < 1:
            values[key]['maxUntrainedDc'] = 10
    return values
