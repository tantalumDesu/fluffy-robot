"""The chime of interruption: a strike's resonant tone silences verbal spells.

Canon (WONDROUS ITEMS.txt): the instrument can be struck once every 10
minutes, and its resonant tone lasts for 3 full minutes; while the chime is
resonating, no spell requiring a verbal component can be cast within a
30-foot radius of it unless the caster can make a Concentration check
(DC 15 + the spell's level). The machine types the strike transaction — the
once-per-10-minutes cooldown gates against the game clock (the last strike
recorded on the item's state), the resonance window and its field facts are
recorded on the receipt, and the silencing itself stays caller-side (like
every area effect). Action timing the prose does not state is confirmed.
"""
from copy import deepcopy

try:
    from .game_time import encounter_clock, spend_action
except ImportError:  # bare-import fallback
    from game_time import encounter_clock, spend_action


def strike_chime(core, inventory, encounter, actor_id, instance_id, *, attempt_id,
                 confirmed_action):
    """Strike a supported chime; the cooldown and resonance window type."""
    if not isinstance(attempt_id, str) or not attempt_id or \
            attempt_id in inventory.get('resolvedItemUses', {}):
        raise ValueError('A new attempt ID is required')
    if encounter['index'] < 0 or encounter['order'][encounter['index']] != actor_id:
        raise ValueError('Not the striking actor\'s turn')
    item = inventory['itemsByInstanceId'][instance_id]
    definition = core['inventory']['itemsById'][item['itemId']]
    profile = definition.get('chimeInterruptionProfile')
    if not profile:
        raise ValueError('A supported chime is required')
    if item['location'] != dict(kind='carrier', actorId=actor_id):
        raise ValueError('The chime must be carried by the striking actor')
    if confirmed_action not in ('standard', 'move', 'full-round', 'free'):
        raise ValueError('Confirm the action spent striking the chime')
    clock = encounter_clock(encounter)
    now = clock['gameSeconds']
    state = item['state'].get('chimeState') or {}
    last = state.get('lastStruckSeconds')
    cooldown = profile['cooldownMinutes'] * 60
    resonance = profile['resonanceMinutes'] * 60
    if last is not None and now < last + cooldown:
        remaining = last + cooldown - now
        raise ValueError(f'The chime was struck {now - last} seconds ago — it can be '
                         f'struck once every {profile["cooldownMinutes"]} minutes '
                         f'({remaining} seconds remain)')
    spent = spend_action(encounter, confirmed_action)
    updated = deepcopy(inventory)
    updated['itemsByInstanceId'][instance_id]['state']['chimeState'] = \
        dict(lastStruckSeconds=now, lastResonatedUntilSeconds=now + resonance)
    receipt = dict(attemptId=attempt_id, actorId=actor_id, itemInstanceId=instance_id,
                   itemId=item['itemId'], struckAtSeconds=now,
                   resonatesUntilSeconds=now + resonance,
                   cooldownUntilSeconds=now + cooldown,
                   radiusFt=profile['radiusFt'],
                   gate=dict(gateText=profile['gateText'],
                             concentrationDCBase=profile['concentrationDCBase'],
                             concentrationDCPlusSpellLevel=True,
                             spellcasterIds='the casters inside the radius resolve '
                                            'caller-side'),
                   status='resonating')
    updated.setdefault('resolvedItemUses', {})[attempt_id] = receipt
    return updated, spent, receipt
