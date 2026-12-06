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
knowledge ride the epic casting-feat machines. The sheet-facing feats that
remain untyped (the maneuvers, the ranged and mounted families, the
class-support feats) stay automation='reference' until their slice.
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
