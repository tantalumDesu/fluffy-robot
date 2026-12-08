"""The reputation variant: scores from class levels, the reputation feats,
and the caller-rolled reputation check.

REPUTATION.txt (the owner's optional feature, following the traits-and-flaws
intake-then-machines pattern) accrues a reputation bonus from class levels:
Table: Reputation Scores read per class level in each class, a multiclass
character summing the per-class scores regardless of character level. Classes
off the table take a caller-assigned column "of a similar sort" — the plan
never guesses. The reputation feats (Low Profile, Renown) shift the bonus by
3 points and refuse to coexist. The reputation check itself is the caller's
roll: this module supplies the composition — the character's reputation bonus
plus the recognizer's Int modifier or a substituted Knowledge bonus, the
situational modifiers, and the standard DC 25 — and the recognition effects,
the signed interaction-skill adjustments that apply only against a recognizer
whose Intelligence is 5 or higher and whose opinion the caller has
established. Identities track separate reputation scores (the nom-de-plume
and mask clause); accomplishments made while disguised move no score.

The plan is level with the engine's other plan surfaces: blockers never
raise; `selected_reputation` is the commit and raises with the blocker
summary if any stand. The reputation feats are standard feat records injected
into the main pipe by the bake (variantId 'reputation'); their shift totals
through the baked effect rows like every other owned feat.
"""
from tools import variant_kit
from tools.sheet_effects import modifier_total

_TABLE_COLUMNS = ('A', 'B', 'C', 'D')
_REPUTATION_FEAT_IDS = ('low-profile', 'renown')
_TRUE_IDENTITY = 'true identity'


def _catalog(core):
    return core['characterOptions']['reputation']


def _column_scores(catalog):
    scores = catalog['scoresByColumnId']
    return {column: scores[column] for column in _TABLE_COLUMNS if column in scores}


def reputation_plan(core, *, class_levels, columns_by_class_id=None, feat_ids=(),
                    additional_reputation=0, identity_adjustments=None):
    """Plan the character's reputation bonus; blockers never raise.

    `class_levels` maps class id to that class's level — the score sums the
    per-class table values, not character levels. `columns_by_class_id`
    carries the caller's "of a similar sort" column assignment for classes
    the table does not mention (the canon's assassin example); a class with
    neither a table column nor an assignment blocks. `feat_ids` is the
    character's owned feats; this module applies only the baked reputation
    feats among them. `additional_reputation` is the caller's deeds ledger —
    the corpus lets reputation represent infamy as readily as fame, so the
    sign is the caller's to carry. `identity_adjustments` maps an alter ego's
    name to its own deeds adjustment; the class-derived score is the same for
    every identity, the ledger is not.
    """
    catalog = _catalog(core)
    columns_by_class_id = dict(columns_by_class_id or {})
    levels = dict(class_levels)
    blockers = []
    scores_by_column = _column_scores(catalog)
    total = 0
    for class_id, level in levels.items():
        column = catalog['columnsByClassId'].get(class_id)
        if column is None:
            column = columns_by_class_id.get(class_id)
            if column is None:
                blockers.append(class_id + '-needs-a-reputation-column')
                continue
        if column not in scores_by_column:
            blockers.append(class_id + '-reputation-column-is-not-a-table-column')
            continue
        if type(level) is not int:
            blockers.append(class_id + '-reputation-level-must-be-a-whole-number')
            continue
        if not 1 <= level <= len(scores_by_column[column]):
            blockers.append(class_id + '-reputation-level-is-outside-the-reputation-table')
            continue
        total += scores_by_column[column][level - 1]
    feat_ids = tuple(feat_ids)
    owned = [feat_id for feat_id in _REPUTATION_FEAT_IDS if feat_id in feat_ids]
    for feat_id in owned:
        rows = core['effects']['featEffectsByFeatId'].get(feat_id)
        if not rows:
            blockers.append(feat_id + '-has-no-reputation-row')
            continue
        total += modifier_total('reputation-bonus', [(row, {}) for row in rows])
    if all(feat_id in owned for feat_id in _REPUTATION_FEAT_IDS):
        blockers.append('low-profile-and-renown-are-mutually-exclusive')
    if type(additional_reputation) is not int:
        blockers.append('additional-reputation-must-be-a-whole-number')
    else:
        total += additional_reputation
    by_identity = {_TRUE_IDENTITY: total}
    adjustments = dict(identity_adjustments or {})
    for name, adjustment in adjustments.items():
        if not isinstance(name, str) or not name.strip():
            blockers.append('identity-names-must-be-non-empty')
        elif type(adjustment) is not int:
            blockers.append('identity-adjustments-must-be-whole-numbers')
        else:
            by_identity[name] = total + adjustment
    return dict(blockers=blockers, bonus=total, byIdentity=by_identity,
                featIds=owned)


def selected_reputation(core, *, class_levels, columns_by_class_id=None, feat_ids=(),
                        additional_reputation=0, identity_adjustments=None):
    """Commit the reputation computation; raises with the blocker summary.

    Returns the plan: the bonus, the per-identity scores, and the owned
    reputation feats. Callers roll reputation checks themselves — pass the
    bonus to `reputation_check` for the composition and to
    `recognition_skill_adjustments` for what recognition does to the
    interaction skills.
    """
    plan = reputation_plan(core, class_levels=class_levels,
                           columns_by_class_id=columns_by_class_id, feat_ids=feat_ids,
                           additional_reputation=additional_reputation,
                           identity_adjustments=identity_adjustments)
    variant_kit.refuse('Reputation plan', plan['blockers'])
    return plan


def reputation_check(core, *, reputation_bonus, recognizer_int_modifier=None,
                     recognizer_knowledge_bonus=None, situational_modifier_ids=(),
                     check_adjustments=()):
    """Compose the reputation check the caller rolls against the standard DC.

    The check is 1d20 + the character's reputation bonus + the recognizer's
    Int modifier; the caller may substitute a Knowledge skill bonus for the
    Int modifier — exactly one of the two, never both, never neither.
    `situational_modifier_ids` names baked Table: Reputation Check Modifiers
    rows (famous +10, profession-or-social-circle +5, small-fame +2).
    `check_adjustments` carries caller-totalled stat rows that modify the
    check — the Distinctive trait's +1 rides the sheet's 'reputation-check'
    stat (`modifier_total('reputation-check', effects)`).
    """
    check = _catalog(core)['check']
    variant_kit.whole_number(reputation_bonus, 'The reputation bonus')
    if recognizer_int_modifier is not None:
        variant_kit.whole_number(recognizer_int_modifier, 'The recognizer Int modifier')
    if recognizer_knowledge_bonus is not None:
        variant_kit.whole_number(recognizer_knowledge_bonus, 'The substituted Knowledge bonus')
    if recognizer_int_modifier is None and recognizer_knowledge_bonus is None:
        raise ValueError('The recognizer needs an Int modifier or a substituted Knowledge bonus')
    if recognizer_int_modifier is not None and recognizer_knowledge_bonus is not None:
        raise ValueError('The Knowledge bonus substitutes for the Int modifier — carry one, not both')
    situational = {}
    for modifier_id in tuple(situational_modifier_ids):
        row = check['situationalModifiersById'].get(modifier_id)
        if row is None:
            raise ValueError(f'Unknown reputation-check modifier: {modifier_id}')
        situational[modifier_id] = row['amount']
    adjustments = tuple(variant_kit.whole_number(adjustment, 'A reputation-check adjustment')
                        for adjustment in check_adjustments)
    ability = (recognizer_knowledge_bonus if recognizer_knowledge_bonus is not None
               else recognizer_int_modifier)
    return dict(die=check['die'], standardDc=check['standardDc'],
                reputationBonus=reputation_bonus,
                recognizerIntModifier=recognizer_int_modifier,
                recognizerKnowledgeSkillBonus=recognizer_knowledge_bonus,
                situationalModifiers=situational, checkAdjustments=list(adjustments),
                totalModifier=reputation_bonus + ability
                + sum(situational.values()) + sum(adjustments))


def recognition_skill_adjustments(core, *, reputation_bonus, recognizer_int, opinion):
    """What recognition does to the interaction skills, recognizer only.

    A positive opinion grants the reputation bonus on Bluff, Diplomacy,
    Gather Information, and Perform; a negative one imposes it on Bluff and
    Intimidate. Both require a recognizer whose Intelligence is 5 or higher,
    and both apply only to that recognizer — the other parties in the
    encounter are unaffected. The caller rolls the recognizer's Int; the
    recognition itself is the caller's to establish.
    """
    recognition = _catalog(core)['recognition']
    variant_kit.whole_number(reputation_bonus, 'The reputation bonus')
    variant_kit.whole_number(recognizer_int, 'The recognizer Intelligence')
    if recognizer_int < recognition['recognizerMinimumInt']:
        raise ValueError(f'The recognizer Intelligence is below {recognition["recognizerMinimumInt"]}')
    if opinion == 'positive':
        return {skill_id: reputation_bonus for skill_id in recognition['positiveOpinionSkillIds']}
    if opinion == 'negative':
        return {skill_id: -reputation_bonus for skill_id in recognition['negativeOpinionSkillIds']}
    raise ValueError("The recognizer's opinion is 'positive' or 'negative'")
