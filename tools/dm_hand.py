"""The DM's hand: character changes the DM assigns, with the canon's guards.

TRAITS.txt's own sentences govern post-creation trait grants: the game master
allows it ("after she has roleplayed the character ... or after a traumatic or
life changing experience"), a new trait arrives **no more frequently than
once every five levels**, and the Special-line gates and gates already
enforced at creation still run — a Brawler can't gain Improved Unarmed
Strike's contradiction later any more than at creation. FLAWS.txt governs
flaws: after 1st level a character takes one only when the game master
specifically allows it, and **each flaw still entitles its bonus feat** — a
later flaw grants a later feat, the entitlement is per flaw, not per
creation. Alignment changes and atonement run through the existing
alignment_change machinery; this module wraps them in the ruling log so the
campaign remembers the DM's hand and the player layer can surface it.

Every function returns (updated_character, ruling) with the ruling text the
caller records; the DM's reason is mandatory — a hand that changes a
character without saying why is not a hand, it's a glitch.
"""
from copy import deepcopy

from .alignment_change import change_character_alignment, commit_atonement
from .traits_flaws import (traits_and_flaws_plan, _MAX_TRAITS, _MAX_FLAWS)


def _level_from_choices(character):
    choices = character.get('classChoices') or ()
    if not isinstance(choices, (list, tuple)) or not choices:
        raise ValueError('Traits ride recorded class levels — record the character first')
    return len(tuple(choices))


def _ruling(text, context):
    return dict(text=text.strip(), context=context)


def _existing_ids(character, kind):
    picks = character.get('traitsAndFlaws', {}).get(f'{kind}s', ())
    return [pick['id'] if isinstance(pick, dict) else pick for pick in picks]


def _existing_level(character, kind, id_):
    """The character level at which the kind's id arrived (creation = 1)."""
    picks = character.get('traitsAndFlaws', {}).get(f'{kind}s', ())
    for pick in picks:
        picked = pick['id'] if isinstance(pick, dict) else pick
        if picked == id_:
            return pick.get('characterLevel', 1) if isinstance(pick, dict) else 1
    return None


def grant_trait(core, character, trait_id, *, at_character_level, reason,
                ability_scores=None, base_land_speed_ft=None, has_darkvision=False,
                owns_improved_unarmed_strike=False, has_fear_immunity=False,
                already_illiterate=False, campaign_variants=()):
    """The DM grants one trait to a character past creation.

    The canon's guards run in order: the character must have at least one
    class level (traits are a character feature, not an NPC's by default),
    the total including this grant may not exceed the creation cap of two,
    no repeat of a held trait (Inattentive's repeatability is a creation
    rule and stays there), the once-every-five-levels cadence measured from
    the character level of the last trait grant, and every Special-line
    gate against the character's current facts. The commit raises with the
    blocker summary; the ruling names the DM's reason.
    """
    if _level_from_choices(character) is None:
        raise ValueError('Traits ride recorded class levels — record the character first')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the game master grants the trait')
    held = _existing_ids(character, 'trait')
    if trait_id in held:
        raise ValueError(f'The character already carries the {trait_id} trait')
    if len(held) + 1 > _MAX_TRAITS:
        raise ValueError(f'A character carries at most {_MAX_TRAITS} traits')
    last_level = max((_existing_level(character, 'trait', id_) for id_ in held), default=0)
    if last_level and at_character_level < last_level + 5:
        raise ValueError(f'The canon allows a new trait no more frequently than once every '
                         f'five levels — the last came at {last_level}')
    plan = traits_and_flaws_plan(core, trait_ids=[trait_id],
                                 ability_scores=ability_scores,
                                 base_land_speed_ft=base_land_speed_ft,
                                 has_darkvision=has_darkvision,
                                 owns_improved_unarmed_strike=owns_improved_unarmed_strike,
                                 has_fear_immunity=has_fear_immunity,
                                 already_illiterate=already_illiterate,
                                 campaign_variants=campaign_variants)
    if plan['blockers']:
        raise ValueError('Trait grant refused: ' + ', '.join(plan['blockers']))
    result = deepcopy(character)
    section = result.setdefault('traitsAndFlaws', {})
    traits = section.setdefault('traits', [])
    traits.append(dict(id=trait_id, characterLevel=at_character_level,
                       grantedBy='the game master', reason=reason.strip()))
    ruling = _ruling(
        f"Trait {trait_id} granted at character level {at_character_level}: {reason.strip()}",
        dict(kind='trait-granted', traitId=trait_id, characterLevel=at_character_level))
    return result, ruling


def grant_flaw(core, character, flaw_id, *, at_character_level, reason,
               ability_scores=None, base_land_speed_ft=None):
    """The DM allows one flaw after 1st level — and its bonus feat lands too.

    FLAWS.txt: "After 1st level, a character cannot take on additional flaws
    unless the game master specifically allows it." The allowance is this
    call. The cap of two still holds, a held flaw never repeats, the gates
    (Constitution 4+, the land-speed floor, the modifier-total gate) run
    against the character's current facts, and the flaw's bonus-feat
    entitlement accrues — `bonus_feats` on the ruling names the running
    total, the caller feeds it to their feat budget.
    """
    if _level_from_choices(character) is None:
        raise ValueError('Flaws ride recorded class levels — record the character first')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the game master allows the flaw')
    held = _existing_ids(character, 'flaw')
    if flaw_id in held:
        raise ValueError(f'The character already carries the {flaw_id} flaw')
    if len(held) + 1 > _MAX_FLAWS:
        raise ValueError(f'A character carries at most {_MAX_FLAWS} flaws')
    plan = traits_and_flaws_plan(core, flaw_ids=[flaw_id], ability_scores=ability_scores,
                                 base_land_speed_ft=base_land_speed_ft)
    if plan['blockers']:
        raise ValueError('Flaw grant refused: ' + ', '.join(plan['blockers']))
    result = deepcopy(character)
    section = result.setdefault('traitsAndFlaws', {})
    flaws = section.setdefault('flaws', [])
    flaws.append(dict(id=flaw_id, characterLevel=at_character_level,
                      allowedBy='the game master', reason=reason.strip()))
    bonus_feats = len(flaws)
    ruling = _ruling(
        f"Flaw {flaw_id} allowed at character level {at_character_level}: {reason.strip()} "
        f"(bonus-feat entitlement now {bonus_feats})",
        dict(kind='flaw-allowed', flawId=flaw_id, characterLevel=at_character_level,
             bonusFeats=bonus_feats))
    return result, ruling


def character_bonus_feats(character):
    """The running bonus-feat entitlement: one per held flaw, whenever gained."""
    return len(character.get('traitsAndFlaws', {}).get('flaws', ()))


def set_alignment(core, character, alignment_id, *, reason, at_seconds=None,
                  deity_alignment=None, deity_known=None, conduct_events=None):
    """The DM sets the character's alignment through the existing machinery.

    Falls, atonement locks, cleric domain conflicts — every automatic
    repercussion the alignment machinery applies, now ruling-logged. The
    reason is the DM's to carry ("the character broke her oath").
    """
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the alignment changes')
    changed = change_character_alignment(core, character, alignment_id,
                                         at_seconds=at_seconds,
                                         deity_alignment=deity_alignment,
                                         deity_known=deity_known,
                                         conduct_events=conduct_events)
    ruling = _ruling(f"Alignment change to {alignment_id}: {reason.strip()}",
                     dict(kind='alignment-changed', alignmentId=alignment_id,
                          fallenClassIds=changed['change']['fallenClassIds']))
    return changed['character'], ruling


def atone(core, character, class_id, *, reason, at_seconds=None):
    """The DM confirms the atonement; the lock clears per the canon's own rules."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the atonement completes')
    result = commit_atonement(core, character, class_id, at_seconds=at_seconds)
    ruling = _ruling(f"Atonement completes for {class_id}: {reason.strip()}",
                     dict(kind='atonement-committed', classId=class_id))
    return result['character'], ruling
