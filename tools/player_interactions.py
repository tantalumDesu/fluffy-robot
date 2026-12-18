"""Player-to-player interaction: aid another, allies' buffs, and item swaps.

Sheets interact directly through these receipts; the canon rules them.

**Aid another** (SPECIAL ATTACKS.txt): a standard action; the helper makes an
attack roll against AC 10 and, on success, the ally gains either a +2 bonus on
the ally's next attack roll against that opponent or a +2 bonus to AC against
that opponent's next attack (the helper's choice), as long as that attack
comes before the beginning of the helper's next turn. Multiple characters can
aid the same friend, and similar bonuses stack. The printed action also
covers helping in other ways (a spell, a skill check); the corpus states no
bonus for those uses, so `aid_skill_check` records the assist with the bonus
the DM sets — nothing is invented.

**Spell buffs on allies** need no new machinery: the caster resolves casting
with `actor_state.apply_cast` on the *recipient's* state — the effect lands on
the target's sheet, whose projection already applies typed effects. This
module's `cast_on_ally` is the two-state convenience: it applies the casting
to the ally's state and returns both states.

**Item swaps** run the custody engine's ownership transfer in one transition
(`transfer_item` changes the carrier and the owner; it never duplicates a
stack).

The DM-screen policy holds here too: these rolls are the players' own
(explicitly rolled on the player side), so they may resolve directly, but a
receipt is a confirmed record the DM can veto or fudge before anything is
applied — the DM has the final say.
"""
from copy import deepcopy

AID_SOURCE = dict(file='SPECIAL ATTACKS.txt', line=19)
AID_BONUS = 2


def aid_another(*, helperId, recipientId, opponentId, attackRoll, choice):
    """One combat aid-another attempt; returns the typed receipt.

    ``attackRoll`` is the helper's attack total against AC 10; ``choice`` is
    ``'attack'`` (the ally's next attack roll against that opponent) or
    ``'ac'`` (against that opponent's next attack). The bonus window closes
    before the beginning of the helper's next turn, as printed.
    """
    if not isinstance(helperId, str) or not helperId.strip():
        raise ValueError('Aid another needs the helping character')
    if not isinstance(recipientId, str) or not recipientId.strip():
        raise ValueError('Aid another needs the helped character')
    if not isinstance(opponentId, str) or not opponentId.strip():
        raise ValueError('Aid another names the opponent it is against')
    if type(attackRoll) is not int:
        raise ValueError('attackRoll is the helper\'s attack total')
    if choice not in ('attack', 'ac'):
        raise ValueError("The helper chooses 'attack' or 'ac'")
    succeeded = attackRoll >= 10
    return dict(
        effectId='aid-another', source=dict(AID_SOURCE),
        helperId=helperId.strip(), recipientId=recipientId.strip(),
        opponentId=opponentId.strip(), attackRoll=attackRoll, choice=choice,
        succeeded=succeeded,
        bonus=AID_BONUS if succeeded else 0,
        window="until the beginning of the helper's next turn",
        stacking='similar bonuses stack')


def aid_skill_check(*, helperId, recipientId, skillId, checkResult=None,
                    helperRanks=0, bonus=None, note=None):
    """The printed action's other-helping use (a skill check).

    The Rules Compendium is the winning text (owner ruling 2026-12-18, "RC
    always takes precedence"; RC AID ANOTHER.txt): the helper rolls — no
    taking 10 or 20 — and a check of 10 or higher grants a +2 bonus. With 5
    or more ranks, Expert Assistance scales the bonus to check // 10 + 1.
    A recorded roll below 10 fails the aid. The receipt records the inputs
    (``checkResult``, ``helperRanks``); ``bonus`` stays the DM's explicit
    override, so the screen can still fudge.
    """
    if not isinstance(skillId, str) or not skillId.strip():
        raise ValueError('Name the skill being assisted')
    if bonus is not None and type(bonus) is not int:
        raise ValueError('bonus is the DM-set integer modifier, if any')
    if checkResult is not None and (type(checkResult) is not int or checkResult < 0):
        raise ValueError("checkResult is the helper's rolled check total")
    if type(helperRanks) is not int or helperRanks < 0:
        raise ValueError("helperRanks is the helper's ranks in the skill")
    succeeded = checkResult is None or checkResult >= 10
    if bonus is None:
        if not succeeded:
            bonus = None
        elif checkResult is not None and helperRanks >= 5:
            bonus = checkResult // 10 + 1                 # Expert Assistance
        else:
            bonus = 2                                     # the printed +2
    return dict(
        effectId='aid-skill-check', source=dict(file='RC AID ANOTHER.txt'),
        helperId=helperId, recipientId=recipientId, skillId=skillId.strip(),
        checkResult=checkResult, helperRanks=helperRanks,
        bonus=bonus, succeeded=succeeded,
        note=note or 'Rules Compendium aid another: +2 on a check of 10 or '
             'higher; Expert Assistance scales with 5 or more ranks',
        stacking='the bonuses they provide stack')


def stacked_aid_bonus(receipts, *, opponentId=None, choice=None):
    """The stacked +2s from successful combat aids (the printed stacking)."""
    total = 0
    for receipt in receipts:
        if receipt.get('effectId') != 'aid-another' or not receipt.get('succeeded'):
            continue
        if opponentId is not None and receipt.get('opponentId') != opponentId:
            continue
        if choice is not None and receipt.get('choice') != choice:
            continue
        total += receipt['bonus']
    return total


def cast_on_ally(core, caster_state, ally_state, spell_id, caster_level, now,
                 roll_die, **confirmation):
    """Resolve a casting whose target is an ally; returns both states.

    The spell instance lands on the ally's state (the recipient's sheet), the
    ordinary `actor_state.apply_cast` path — the caster's state is returned
    unchanged apart from anything the caller's own flow records there.
    """
    from .actor_state import apply_cast

    ally = apply_cast(deepcopy(ally_state), core, spell_id, caster_level, now,
                      roll_die, **confirmation)
    return deepcopy(caster_state), ally


def swap_items(core, inventory, swap_a, swap_b):
    """Exchange two items between carriers in one custody transition.

    Each swap names ``instanceId``, ``newOwnerId``, and ``destination`` (the
    ordinary custody location shape). Ownership and carrier change; the stack
    is never duplicated. Either both transfers succeed or neither does.
    """
    from .item_custody import transfer_item

    state = inventory
    first = dict(swap_a)
    second = dict(swap_b)
    try:
        state = transfer_item(core, state, first['instanceId'], first['newOwnerId'],
                              first['destination'], **first.get('access', {}))
        state = transfer_item(core, state, second['instanceId'], second['newOwnerId'],
                              second['destination'], **second.get('access', {}))
    except (KeyError, ValueError) as error:
        raise ValueError(f'Swap refused: {error}') from None
    return state
