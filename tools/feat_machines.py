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
machines in ranged_attacks over their delivery and reaction stamps; the
five mounted feats (mounted combat, mounted archery, ride-by attack,
spirited charge, trample) ride the mounted encounter machines and the
overrun engine; and the attack-trade family splits between the declared
trade machines in attack_trades (power attack, combat expertise, cleave,
great cleave, whirlwind attack, spring attack, mobility, weapon finesse)
and the existing two-weapon and shield-bash machinery (two_weapon_routine's
penalty table and off-hand attack steps, derived_stats' shield-bash
suppression); and the class-support and oddball feats ride feat_oddballs'
table machines (track, leadership, terrifying rage, great smiting, the
turning pair, the favored-enemy and sneak-attack and counterspell and
bardic feats, multiattack, flyby attack, wingover, natural spell) plus the
in-place extensions (stunning fist's epic DC takes in stunning_fist_profile,
the elemental wild shape expansion), with eschew materials, improved
familiar, and improved natural attack pointing at the machinery that
already consumed them.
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
    'power-attack':
        'tools/attack_trades.py power_attack_trade (record powerAttackGrant: the BAB-capped '
        'melee attack trade, doubled for two-handed grips, no light-weapon damage bonus '
        'except unarmed strikes and natural weapons)',
    'combat-expertise':
        'tools/attack_trades.py combat_expertise_trade (record combatExpertiseGrant: up to '
        '–5, never beyond BAB, on melee attacks for the same dodge bonus to AC)',
    'cleave':
        'tools/attack_trades.py cleave_plan (record cleaveGrant: one extra same-weapon, '
        'same-bonus melee attack per round after dropping a creature; the mighty-cleaving '
        'weapon trait keys on owning this feat)',
    'great-cleave':
        'tools/attack_trades.py cleave_plan (record cleaveGrant: as cleave with no '
        'per-round limit)',
    'whirlwind-attack':
        'tools/attack_trades.py whirlwind_plan (record whirlwindGrant: a full-round action '
        'making one full-BAB melee attack against each opponent in reach, forfeiting all '
        'bonus or extra attacks)',
    'spring-attack':
        'tools/attack_trades.py spring_attack_plan (record springAttackGrant: move at least '
        '5 feet before and after the melee attack, total within speed, no attack of '
        'opportunity from the attacked defender, heavy armor blocks)',
    'mobility':
        'tools/attack_trades.py mobility_context (record mobilityGrant: a stacking +4 dodge '
        'bonus to AC against movement-caused attacks of opportunity, lost when Dexterity '
        'is denied)',
    'weapon-finesse':
        'tools/attack_trades.py finesse_applies, consumed by derived_stats — with a light '
        'weapon, rapier, whip, or spiked chain made for the wielder\'s size, the melee '
        'attack ability is Dexterity instead of Strength, and a carried shield\'s armor '
        'check penalty still applies to the attack roll (record weaponFinesseGrant)',
    'two-weapon-fighting':
        'tools/equipment_slots.py two_weapon_routine (the baked two-weapon penalties table '
        'row with the feat: main-hand -4, off-hand -4; consumed by derived_stats\' '
        'full-attack routine and two-weapon defense)',
    'improved-two-weapon-fighting':
        'tools/equipment_slots.py two_weapon_routine (a second off-hand attack at -5 in '
        'the full-attack routine)',
    'greater-two-weapon-fighting':
        'tools/equipment_slots.py two_weapon_routine (a third off-hand attack at -10 in '
        'the full-attack routine)',
    'improved-shield-bash':
        'tools/derived_stats.py shield-bash suppression (the shield keeps its armor/shield '
        'bonus to AC while being used to bash)',
    'eschew-materials':
        'tools/spell_components.py (the eschewFeatId: an unpriced material component, '
        'including named ones, is cast without the pouch; costed materials still required)',
    'improved-familiar':
        'tools/improved_familiars.py check_improved_familiar (the feat gate over the '
        'transcribed improved-familiar options)',
    'improved-natural-attack':
        'tools/natural_weapons.py project / source_improved_natural_attacks (the chosen '
        'attack\'s damage die steps up one size, source-confirmed against printed feats)',
    'track':
        'tools/feat_oddballs.py track_plan / track_gate (record text is the table: surface '
        'DCs, pace and condition modifiers; the ranger-or-feat restriction above DC 10)',
    'leadership':
        'tools/feat_oddballs.py leadership_plan (record text is the table: the score, the '
        'cohort level, and the follower counts, with the reputation and attraction '
        'modifiers)',
    'terrifying-rage':
        'tools/feat_oddballs.py terrifying_rage_context (while raging, viewing enemies '
        'make a Will save opposed by Intimidate: panicked below the character level, '
        'shaken up to twice, unaffected above; 4d6 rounds)',
    'great-smiting':
        'tools/feat_oddballs.py great_smiting_damage (a successful smite adds twice the '
        'level per take; takings stack as repeated doublings)',
    'improved-turning':
        'tools/feat_oddballs.py improved_turning_level (turn or rebuke as if one level '
        'higher in the granting class)',
    'planar-turning':
        'tools/feat_oddballs.py planar_turning_facts (turn or rebuke outsiders as undead; '
        'effective turn resistance equals half the outsider\'s spell resistance)',
    'improved-favored-enemy':
        'tools/feat_oddballs.py improved_favored_enemy_bonus (+1 on Bluff, Listen, Sense '
        'Motive, Spot, Survival, and damage rolls against all favored enemies per take)',
    'improved-sneak-attack':
        'tools/feat_oddballs.py improved_sneak_attack_dice (+1d6 per take over the class '
        'dice, stacking)',
    'improved-stunning-fist':
        'tools/class_abilities.py stunning_fist_profile (improved_takes adds +2 to the '
        'Stunning Attack DC per take)',
    'improved-elemental-wild-shape':
        'tools/wild_shape.py elemental_wild_shape_plan / assume_elemental_form (improved '
        'expands the elements to all elemental creatures and the sizes to whatever the '
        'druid could take as an animal)',
    'natural-spell':
        'tools/feat_oddballs.py natural_spell_gate (complete verbal and somatic components '
        'in wild shape; melded material components and focuses remain usable)',
    'lasting-inspiration':
        'tools/feat_oddballs.py lasting_inspiration_durations (bardic inspiration lasts '
        'ten times as long after the singing stops; no-post-duration abilities unchanged)',
    'improved-counterspell':
        'tools/feat_oddballs.py improved_counterspell_plan (counter with a spell of the '
        'same school one or more levels higher than the target spell)',
    'multiattack':
        'tools/feat_oddballs.py multiattack_adjustments (secondary natural attacks take '
        '-2 instead of -5)',
    'flyby-attack':
        'tools/feat_oddballs.py flyby_attack_plan (a move action including a dive and a '
        'standard action at any point during the move; no second move action that round)',
    'wingover':
        'tools/feat_oddballs.py wingover_plan (once per round, turn up to 180 degrees '
        'beyond maneuverability; no altitude gain that round, diving allowed)',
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
