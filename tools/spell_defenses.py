"""Spell-immunity selection profiles: the spells one casting wards against.

Spell immunity and greater spell immunity grant unbeatable spell resistance
against one specified spell per four caster levels — spells of 4th level or
lower (8th for greater). The selections are validated here against the corpus
spell lists; when a spell appears on several class lists at different levels,
its lowest listed level counts, so a spell offered at 3rd level anywhere is
selectable. Only one immunity spell can be active on a creature at a time
(`exclusiveGroup`, enforced by apply_spell); the selections themselves persist
on the cast instance and blocks_effect reads them. Canon: SPELLBOOK.txt.
"""


def _row(core, greater):
    spell_id = 'spell-immunity-greater' if greater else 'spell-immunity'
    rows = core['effects']['spellEffectsBySpellId'][spell_id]
    return next(row for row in rows if row['operation'] == 'spell-immunity')


def spell_immunity_profile(core, caster_level, selected_spells, *, greater=False):
    """Validate one immunity casting's selections; return the confirmed profile."""
    row = _row(core, greater)
    if type(caster_level) is not int or isinstance(caster_level, bool) or caster_level < 1:
        raise ValueError('Expected a positive caster level')
    allowance = caster_level // 4
    if allowance < 1:
        raise ValueError(f'Caster level {caster_level} grants no immunity selections '
                         '(one per four caster levels)')
    if not isinstance(selected_spells, list) or not selected_spells:
        raise ValueError('Select the spells this immunity wards against')
    if not all(isinstance(s, str) and s.strip() for s in selected_spells):
        raise ValueError('Selections must be nonempty spell ids')
    if len(set(selected_spells)) != len(selected_spells):
        raise ValueError('Duplicate selections waste immunities')
    if len(selected_spells) > allowance:
        raise ValueError(f'Caster level {caster_level} wards {allowance} spells, '
                         f'not {len(selected_spells)}')
    levels_by_spell_id = {}
    for spell_id in selected_spells:
        spell = next((s for s in core['magic']['spells'] if s['id'] == spell_id), None)
        if spell is None:
            raise ValueError(f'Unknown spell selection: {spell_id}')
        level = min(entry['level'] for entry in spell['lists'])
        if level > row['maxSpellLevel']:
            raise ValueError(f'{spell["name"]} is a {level}-level spell; '
                             f'the ceiling is {row["maxSpellLevel"]}')
        levels_by_spell_id[spell_id] = level
    return dict(spellIds=list(selected_spells), levelsBySpellId=levels_by_spell_id,
                maxSpellLevel=row['maxSpellLevel'], allowance=allowance, greater=greater)
