"""Machine pointers for the feats the typed machinery already consumes.

The 2026-12-06 ruling: a feat the typed machinery consumes is typed — it
flips to automation='partial' with a pointer naming the consuming
function. This module owns that flip table. Each pointer names the module
and function that reads the feat (its record fields or its id in an
owned-feats set), verified against the prose: the ten metamagic feats ride
metamagic_catalog's regex-verified slot increases (the quicken action
economy in game_time.schedule_cast); the weapon proficiencies ride
weapon_proficiency_grants over the records' weaponProficiencyGrant stamps;
the armor and shield proficiencies waive the nonproficiency penalties in
derived_stats; improved-critical's doubled threat range and rapid reload's
per-crossbow actions ride their record stamps; spell mastery and familiar
spell ride their selection grants; improved spell capacity and spell
knowledge ride the epic casting-feat machines; the eight opposed
maneuver feats (bull rush, disarm, feint, grapple, overrun, sunder, trip,
unarmed strike) ride the maneuver-attempt machines in combat_maneuvers over
their maneuverGrant and unarmedStrikeGrant stamps; the nine ranged feats
(far shot, precise shot, improved precise shot, manyshot, rapid shot, shot
on the run, deflect arrows, snatch arrows, quick draw) ride the ranged plan
machines in ranged_attacks over their delivery and reaction stamps; and the
five mounted feats (mounted combat, mounted archery, ride-by attack,
spirited charge, trample) ride the mounted encounter machines and the
overrun engine. The sheet-facing feats that remain untyped (the declared
attack trades and attack-flow feats, the class-support feats) stay
automation='reference' until their slice.
"""

METAMAGIC = ('empower-spell', 'enlarge-spell', 'extend-spell', 'heighten-spell',
             'improved-metamagic', 'maximize-spell', 'quicken-spell', 'silent-spell',
             'still-spell', 'widen-spell')

_METAMAGIC_MACHINE = ('tools/spellcasting.py metamagic_catalog — slot increases '
                      'regex-verified against each feat\'s prose; consumed by '
                      'spellcasting.plan_cast, with the quicken action economy in '
                      'game_time.schedule_cast and improved-metamagic\'s reduction '
                      'applied in plan_cast')

FEAT_MACHINES = {key: _METAMAGIC_MACHINE for key in METAMAGIC}
FEAT_MACHINES.update({
    'simple-weapon-proficiency':
        'tools/feat_grants.py weapon_proficiency_grants (record weaponProficiencyGrant '
        'category simple; derived_stats unions the grant with the class proficiencies)',
    'martial-weapon-proficiency':
        'tools/feat_grants.py weapon_proficiency_grants (record weaponProficiencyGrant '
        'category martial)',
    'exotic-weapon-proficiency':
        'tools/feat_grants.py weapon_proficiency_grants (record weaponProficiencyGrant '
        'category exotic; the choice field carries the chosen weapon)',
    'armor-proficiency-light':
        'tools/derived_stats.py armor proficiency — the band\'s nonproficiency '
        'penalties are waived for a wearer who owns the feat',
    'armor-proficiency-medium':
        'tools/derived_stats.py armor proficiency (as for light; the feat stacks the '
        'bands)',
    'armor-proficiency-heavy':
        'tools/derived_stats.py armor proficiency (as for light; the feat stacks the '
        'bands)',
    'shield-proficiency':
        'tools/derived_stats.py shield proficiency — the shield\'s armor check penalty '
        'stops applying to attack rolls for a proficient wearer',
    'tower-shield-proficiency':
        'tools/derived_stats.py tower shield proficiency',
    'improved-critical':
        'tools/derived_stats.py critical threat range (record criticalThreatRange: the '
        'chosen weapon\'s threat minimum doubles, no stacking with other range '
        'expansions)',
    'rapid-reload':
        'tools/derived_stats.py reload rules (record reloadByWeaponId: free action for '
        'the hand and light crossbows, move action for the heavy)',
    'spell-mastery':
        'tools/feat_selection.py spellMasteryGrant (spellIds choice count from the '
        'intelligence modifier, prepared without the spellbook)',
    'familiar-spell':
        'tools/feat_selection.py spellGrant (one 8th-level-or-lower spell, cast by the '
        'familiar once per day per take)',
    'improved-spell-capacity':
        'tools/epic_spell_feats.py epic_slot_grants — one slot per take above the '
        'class\'s normal maximum, consumed by spellcasting.feat_slot_budget',
    'spell-knowledge':
        'tools/epic_spell_feats.py epic_known_levels — two new arcane spells per take '
        'up to the maximum castable level, no additional slots',
    'improved-bull-rush':
        'tools/combat_maneuvers.py resolve_bull_rush (record maneuverGrant: no attack of '
        'opportunity from the defender, +4 on the opposed Strength check)',
    'improved-disarm':
        'tools/combat_maneuvers.py resolve_disarm (record maneuverGrant: no attack of '
        'opportunity, no defender counter-disarm, +4 on the opposed attack roll)',
    'improved-feint':
        'tools/combat_maneuvers.py resolve_feint (record maneuverGrant: the Bluff check '
        'is a move action instead of a standard action)',
    'improved-grapple':
        'tools/combat_maneuvers.py start_grapple (record maneuverGrant: no attack of '
        'opportunity on the starting touch attack, +4 on all grapple checks)',
    'improved-overrun':
        'tools/combat_maneuvers.py resolve_overrun (record maneuverGrant: the target may '
        'not choose to avoid, +4 on the Strength check to knock down)',
    'improved-sunder':
        'tools/combat_maneuvers.py resolve_sunder (record maneuverGrant: no attack of '
        'opportunity, +4 on attacks against held or carried objects)',
    'improved-trip':
        'tools/combat_maneuvers.py resolve_trip (record maneuverGrant: no attack of '
        'opportunity, +4 on the Strength check, immediate follow-up attack on a win)',
    'improved-unarmed-strike':
        'tools/combat_maneuvers.py unarmed_strike_profile (record unarmedStrikeGrant: '
        'armed while unarmed, lethal damage at option; resolve_trip reads the grant\'s '
        'provocation removal for unarmed trip attempts)',
    'far-shot':
        'tools/ranged_attacks.py range_increment_ft (record farShotGrant: the projectile '
        'increment multiplies by 1-1/2, the thrown increment by 2, per WEAPONS.txt)',
    'precise-shot':
        'tools/ranged_attacks.py ranged_attack_modifiers (record preciseShotGrant: no -4 '
        'penalty for shooting or throwing into melee)',
    'improved-precise-shot':
        'tools/ranged_attacks.py ranged_attack_modifiers (record improvedPreciseShotGrant: '
        'ignores cover and concealment below total, strikes the chosen grappled opponent)',
    'manyshot':
        'tools/ranged_attacks.py manyshot_plan (record manyshotGrant: standard-action '
        'volley of two to four arrows on one roll within 30 feet)',
    'rapid-shot':
        'tools/ranged_attacks.py rapid_shot_plan (record rapidShotGrant: one extra attack '
        'at the highest base attack bonus on a full attack, every roll that round -2)',
    'shot-on-the-run':
        'tools/ranged_attacks.py shot_on_the_run_plan (record shotOnTheRunGrant: move '
        'before and after the ranged attack action, total within speed)',
    'deflect-arrows':
        'tools/ranged_attacks.py deflect_ranged_attack (record deflectArrowsGrant: once '
        'per round, no action, free hand, aware and not flat-footed; massive weapons and '
        'spell effects cannot be deflected)',
    'snatch-arrows':
        'tools/ranged_attacks.py snatch_ranged_attack (record snatchArrowsGrant: catch '
        'instead of deflecting on Deflect Arrows; a caught thrown weapon is thrown back '
        'at once or kept)',
    'quick-draw':
        'tools/ranged_attacks.py draw_plan (record quickDrawGrant: draw as a free action, '
        'a hidden weapon as a move action, throwing at the full rate of attacks)',
    'mounted-combat':
        'tools/mounted_encounter.py negate_mount_hit (record rideNegationGrant: once per '
        'round, a Ride reaction negating a hit whose result exceeds the attack roll)',
    'mounted-archery':
        'tools/mounted_encounter.py mounted_attack_context (record mountedArcheryGrant: '
        'the ranged penalty for a double-moving or running mount is halved)',
    'ride-by-attack':
        'tools/mounted_encounter.py ride_by_charge (record rideByGrant: the charge moves, '
        'attacks, and continues the straight line within double mounted speed, no attack '
        'of opportunity from the attacked opponent)',
    'spirited-charge':
        'tools/mounted_encounter.py mounted_attack_context (record spiritedChargeGrant: '
        'double melee charge damage, triple with a lance)',
    'trample':
        'tools/combat_maneuvers.py resolve_overrun (record trampleGrant: a mounted overrun '
        'may not be avoided; the mount may hoof-attack a knocked-down target at +4)',
})

EXPECTED_TAIL_REDUCTION = len(FEAT_MACHINES)


def link_feat_machines(feat_records):
    """Flip the machine-consumed feats to partial with their pointers."""
    flipped = []
    for key, machine in FEAT_MACHINES.items():
        record = feat_records.get(key)
        if record is None:
            raise ValueError(f'Machine-pointer feat lost its record: {key}')
        if record['automation'] != 'reference':
            raise ValueError(f'Feat is already typed: {key}')
        record['machine'] = machine
        record['automation'] = 'partial'
        flipped.append(key)
    return sorted(flipped)
