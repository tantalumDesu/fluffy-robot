"""Knowledge checks that read a creature: DC 10 + Hit Dice, one more piece of
useful information per 5 points over the DC.

SKILLS.txt's Knowledge rule, exactly as transcribed; the caller rolls, the
machine computes the DC and the pieces. Where a future combat engine grows,
it composes with this (identifying the monster is step one of fighting it).
"""
_WHOLE = ('The result must be a whole number of pieces')


def identify_monster(core, *, hit_dice, check_result):
    """The Knowledge DC for a monster and what the rolled result recalls.

    `hit_dice` is the monster's Hit Dice (the corpus's creatures carry their
    hit-dice text; the caller supplies the number). A successful check
    remembers one bit of useful information, plus one more for every 5 full
    points the result exceeds the DC. A failed check recalls nothing.
    """
    rule = core['skills']['knowledgeMonsterIdentification']
    if type(hit_dice) is not int or hit_dice < 1:
        raise ValueError('The monster Hit Dice are a positive whole number')
    if type(check_result) is not int:
        raise ValueError('The Knowledge check result is a whole number')
    dc = rule['dcBase'] + rule['dcPerHitDie'] * hit_dice
    margin = check_result - dc
    pieces = 0
    if margin >= 0:
        pieces = 1 + margin // rule['oneMorePiecePer']
    return dict(dc=dc, hitDice=hit_dice, checkResult=check_result,
                success=margin >= 0, pieces=pieces,
                oneMorePiecePer=rule['oneMorePiecePer'], ruleText=rule['text'])
