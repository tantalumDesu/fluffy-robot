"""The traits-and-flaws variant: selection gates and the per-level helpers.

TRAITS.txt and FLAWS.txt (the owner's optional 1st-level feature) select
through this module: up to two traits and up to two flaws at character
creation, each flaw entitling one bonus feat beyond normal entitlements, the
Special-line selection gates enforced as plan blockers, and the numbers no
sheet stat carries — the per-level hit-point adjustments, the speed changes,
the Pathetic ability reduction, Murky-Eyed's doubled concealment miss roll,
Cautious's defensive-fighting bonus, and Spellgifted's caster-level shift —
as pure helpers the caller applies where the corpus states them.

The plan is level with the engine's other plan surfaces: blockers never
raise; `selected_traits_and_flaws` is the commit and raises with the blocker
summary if any stand. Identity is namespaced by kind — the printed sources
give both a Slow and an Inattentive trait and flaw with different effects —
and the bake keeps them in separate catalogues (`traitsById`, `flawsById`).
Campaign-variant tokens (`campaign_variants`) are registry-validated against
`characterOptions.variantsById` — an unknown token is a blocker, never a
silently disabled gate.
"""
from tools import variant_kit
_MAX_TRAITS = 2
_MAX_FLAWS = 2


def _records(core, kind, ids):
    catalogue = core['characterOptions'][f'{kind}sById']
    records = []
    for trait_id in ids:
        record = catalogue.get(trait_id)
        if record is None:
            raise ValueError(f'Unknown {kind}: {trait_id}')
        records.append(record)
    return records


def _ability_modifier(score):
    return (score - 10) // 2


def _ability_modifier_total(ability_scores):
    return sum(_ability_modifier(score) for score in ability_scores.values())


def traits_and_flaws_plan(core, *, trait_ids=(), flaw_ids=(), ability_scores=None,
                          base_land_speed_ft=None, has_darkvision=False,
                          owns_improved_unarmed_strike=False, has_fear_immunity=False,
                          already_illiterate=False, campaign_variants=()):
    """Plan a creation-time traits-and-flaws selection; blockers never raise.

    `ability_scores` (mapping of ability id to score) grounds the Quick and
    Frail Constitution gate and the Pathetic modifier-total gate;
    `base_land_speed_ft` grounds the two Slow gates; `has_darkvision` the
    Nightsighted gate; `owns_improved_unarmed_strike` the Brawler gate;
    `has_fear_immunity` the Cautious gate; `already_illiterate` Illiterate's
    gate; `campaign_variants` (an iterable holding 'reputation' and/or
    'complex-skill-checks') gates Distinctive and the Inattentive trait.
    """
    trait_ids = tuple(trait_ids)
    flaw_ids = tuple(flaw_ids)
    traits = _records(core, 'trait', trait_ids)
    flaws = _records(core, 'flaw', flaw_ids)
    variants = set(campaign_variants)
    scores = dict(ability_scores or {})
    blockers = [f'unknown-campaign-variant:{token}'
                for token in sorted(variants - set(core['characterOptions']['variantsById']))]
    if len(trait_ids) > _MAX_TRAITS:
        blockers.append('too-many-traits')
    if len(flaw_ids) > _MAX_FLAWS:
        blockers.append('too-many-flaws')
    if len(set(trait_ids)) != len(trait_ids):
        repeated = sorted({trait_id for trait_id in trait_ids if trait_ids.count(trait_id) > 1})
        allowed = {'inattentive'}
        if any(trait_id not in allowed for trait_id in repeated):
            blockers.append('duplicate-trait')
        if 'inattentive' in repeated and trait_ids.count('inattentive') > _MAX_TRAITS:
            blockers.append('too-many-traits')
    constitution = scores.get('con')
    if constitution is not None:
        if 'quick' in trait_ids and constitution < 4:
            blockers.append('quick-requires-constitution-4')
        if 'frail' in flaw_ids and constitution < 4:
            blockers.append('frail-requires-constitution-4')
    if base_land_speed_ft is not None:
        if 'slow' in trait_ids and base_land_speed_ft < 20:
            blockers.append('slow-trait-requires-land-speed-20-feet')
        if 'slow' in flaw_ids and base_land_speed_ft < 20:
            blockers.append('slow-flaw-requires-land-speed-20-feet')
    if 'nightsighted' in trait_ids and not has_darkvision:
        blockers.append('nightsighted-requires-darkvision')
    if 'brawler' in trait_ids and owns_improved_unarmed_strike:
        blockers.append('brawler-refuses-improved-unarmed-strike')
    if 'cautious' in trait_ids and has_fear_immunity:
        blockers.append('cautious-refuses-fear-immunity')
    if 'illiterate' in trait_ids and already_illiterate:
        blockers.append('illiterate-refuses-existing-illiteracy')
    if 'distinctive' in trait_ids and 'reputation' not in variants:
        blockers.append('distinctive-requires-the-reputation-variant')
    if 'inattentive' in trait_ids and 'complex-skill-checks' not in variants:
        blockers.append('inattentive-trait-requires-the-complex-skill-checks-variant')
    if 'pathetic' in flaw_ids and ability_scores is not None:
        if _ability_modifier_total(scores) >= 8:
            blockers.append('pathetic-refuses-ability-modifier-total-8-or-higher')
    return dict(traits=traits, flaws=flaws, traitIds=list(trait_ids), flawIds=list(flaw_ids),
                bonusFeats=len(flaw_ids), blockers=blockers)


def selected_traits_and_flaws(core, *, trait_ids=(), flaw_ids=(), ability_scores=None,
                              base_land_speed_ft=None, has_darkvision=False,
                              owns_improved_unarmed_strike=False, has_fear_immunity=False,
                              already_illiterate=False, campaign_variants=()):
    """Commit a creation-time selection; raises with the blocker summary.

    Returns the plan: the selected records, the flaw-granted bonus-feat count
    (each flaw entitles one bonus feat beyond normal entitlements), and the
    net per-level hit-point adjustment (apply `max(0, roll + adjustment)` per
    level — the corpus lets Quick and Frail reduce a level's hit points to 0,
    never below).
    """
    plan = traits_and_flaws_plan(core, trait_ids=trait_ids, flaw_ids=flaw_ids,
                                 ability_scores=ability_scores,
                                 base_land_speed_ft=base_land_speed_ft,
                                 has_darkvision=has_darkvision,
                                 owns_improved_unarmed_strike=owns_improved_unarmed_strike,
                                 has_fear_immunity=has_fear_immunity,
                                 already_illiterate=already_illiterate,
                                 campaign_variants=campaign_variants)
    variant_kit.refuse('Traits-and-flaws selection', plan['blockers'])
    return plan


def flaw_bonus_feats(core, flaw_ids):
    """Each selected flaw entitles the character to one bonus feat (FLAWS.txt)."""
    _records(core, 'flaw', tuple(flaw_ids))
    return len(tuple(flaw_ids))


def hp_per_level_adjustment(trait_ids=(), flaw_ids=()):
    """The net per-level hit-point adjustment from Quick, Slow (trait), Frail.

    Quick subtracts 1 from the hit points gained at each level including 1st
    (a result of 0 is possible); the Slow trait adds 1; Frail subtracts 1 (to
    0, never below). The caller applies the floor per level:
    `max(0, roll + adjustment)`.
    """
    trait_ids, flaw_ids = set(trait_ids), set(flaw_ids)
    adjustment = 0
    adjustment += 1 if 'slow' in trait_ids else 0
    adjustment -= 1 if 'quick' in trait_ids else 0
    adjustment -= 1 if 'frail' in flaw_ids else 0
    return adjustment


def _floor_to_5_feet(speed_ft):
    return (int(speed_ft) // 5) * 5


def adjusted_speeds(natural_speeds, *, trait_ids=(), flaw_ids=()):
    """Quick adds 10 feet to base land speed (or to the highest speed when
    there is no land speed); the Slow trait and the Slow flaw each halve base
    land speed, rounded down to the nearest 5-foot interval."""
    speeds = dict(natural_speeds or {})
    trait_ids, flaw_ids = set(trait_ids), set(flaw_ids)
    if 'quick' in trait_ids:
        if 'land' in speeds:
            speeds['land'] = speeds['land'] + 10
        elif speeds:
            highest = max(speeds, key=speeds.get)
            speeds[highest] = speeds[highest] + 10
        else:
            speeds['land'] = 10
    if 'slow' in trait_ids or 'slow' in flaw_ids:
        if 'land' in speeds:
            speeds['land'] = _floor_to_5_feet(speeds['land'] / 2)
    return speeds


def murky_eyed_miss_chance(miss_percent):
    """Murky-Eyed: against concealment, roll the miss chance twice — if either
    or both results indicate a miss, the attack fails."""
    if type(miss_percent) is not int or not 0 <= miss_percent <= 100:
        raise ValueError('The concealment miss chance is a whole percent')
    return dict(missChancePercent=miss_percent, rollCount=2)


def cautious_defensive_ac_bonus(*, fighting_defensively=False, total_defense=False):
    """Cautious: an additional +1 dodge bonus to AC whenever fighting
    defensively or taking the total defense action."""
    return 1 if (fighting_defensively or total_defense) else 0


def spellgifted_casting_level(caster_level, *, school_id, chosen_school_id):
    """Spellgifted: add 1 to caster level for the chosen school's spells;
    reduce caster level by 1 for any other school's spells."""
    if caster_level < 1:
        raise ValueError('Caster level is a positive whole number')
    shift = 1 if school_id == chosen_school_id else -1
    return caster_level + shift


def pathetic_ability_scores(ability_scores, ability_id):
    """Pathetic: reduce one ability score by 2 at creation (the caller passes
    the reduced scores onward; the selection gate already refused a modifier
    total of 8 or higher)."""
    if ability_id not in ability_scores:
        raise ValueError(f'Pathetic reduces one of the character\'s ability scores: {ability_id} is not one')
    reduced = dict(ability_scores)
    reduced[ability_id] = reduced[ability_id] - 2
    return reduced
