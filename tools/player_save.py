"""The player-side save: builds, entourage actors, and inventory as editable JSON.

This is the player half of the game state, kept beside the DM's campaign save.
A player file records inputs, not cached totals (the save-format note in the
integration guide): the build (race, ability scores, ordered level choices,
enabled rule variants, languages), the actors (the character plus the linked
entourage — animal companion, familiar, mount, beast of burden — each with an
instance id, a role, a master link, and mutable state), and the inventory
custody slice (item instances, carriers, containers, equipment assignments,
purses, and mounted-creature links; vehicles are items whose pullers ride in
`vehicleAssignments`).

The records validate fail-closed against the core: unknown races, rule
variants, or item ids refuse; an entourage actor must name its master; exactly
one character lead per player. `apply_players_to_ledger` imports authored or
edited players into a campaign ledger (party roster, custody, purses), so a
file round-trips: save, edit, load, play. The ledger stays authoritative in
play — the player file is the portable, editable record the player owns.
"""
from copy import deepcopy
import json

from .item_custody import new_inventory

PLAYER_SAVE_SCHEMA = 1

_ENVELOPE_KEYS = frozenset(('playerSaveSchema', 'players'))
_ROLES = ('character', 'animal-companion', 'familiar', 'mount', 'beast-of-burden')
_BUILD_INT_FIELDS = ('xp', 'racialHitDice', 'levelAdjustment')
_ACTOR_INT_FIELDS = ('currentHp', 'negativeLevels')
_PLAYER_KEYS = frozenset(('actorId', 'build', 'actors', 'inventory', 'vehicleAssignments'))


def _text(value, label, *, required=False):
    if value is None:
        if required:
            raise ValueError(f'{label} is required')
        return None
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f'{label} must be text')
    value = value.strip()
    return value or None


def _race_ids(core):
    races = core['progression']['races']
    return set(races) if isinstance(races, dict) else {r['id'] for r in races}


def _validate_build(core, build):
    if not isinstance(build, dict):
        raise ValueError('Each player needs a build record')
    race_id = build.get('raceId')
    if race_id not in _race_ids(core):
        raise ValueError(f'Unknown race id: {race_id!r}')
    out = dict(raceId=race_id)
    scores = build.get('abilityScores') or {}
    if not isinstance(scores, dict) \
            or any(not isinstance(k, str) or type(v) is not int for k, v in scores.items()):
        raise ValueError('abilityScores map ability ids to integer scores')
    out['abilityScores'] = dict(scores)
    choices = build.get('classChoices')
    if not isinstance(choices, list) or not choices \
            or any(not isinstance(choice, (str, dict)) for choice in choices):
        raise ValueError('classChoices is the ordered list of level choices')
    out['classChoices'] = deepcopy(choices)
    for field in _BUILD_INT_FIELDS:
        value = build.get(field)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f'{field} must be a nonnegative integer')
        out[field] = value
    variants = set(core['rulesets']['optionsById']) \
        | set(core['characterOptions']['variantsById'])
    enabled = list(build.get('enabledRuleOptionIds') or ())
    for variant_id in enabled:
        if variant_id not in variants:
            raise ValueError(f'Unknown rules variant: {variant_id!r}')
    out['enabledRuleOptionIds'] = enabled
    for field in ('bonusLanguages', 'literacyPurchased'):
        out[field] = deepcopy(build.get(field)) if field in build else None
    if out['literacyPurchased'] is not None and not isinstance(out['literacyPurchased'], bool):
        raise ValueError('literacyPurchased must be true or false')
    return out


def _validate_actor(actor):
    if not isinstance(actor, dict):
        raise ValueError('Each actor entry must be a record')
    actor_id = actor.get('actorId')
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError('Each actor needs an actorId')
    role = actor.get('role')
    if role not in _ROLES:
        raise ValueError(f'Unknown actor role: {role!r}')
    out = dict(actorId=actor_id.strip(), role=role,
               masterActorId=_text(actor.get('masterActorId'), 'masterActorId'),
               name=_text(actor.get('name'), 'name'))
    for field in _ACTOR_INT_FIELDS:
        value = actor.get(field)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f'{field} must be a nonnegative integer')
        out[field] = value
    damage = actor.get('abilityDamage') or {}
    if not isinstance(damage, dict) \
            or any(not isinstance(k, str) or type(v) is not int or v < 0
                   for k, v in damage.items()):
        raise ValueError('abilityDamage maps ability ids to lost points')
    out['abilityDamage'] = dict(damage)
    state = actor.get('actorState')
    if state is not None and not isinstance(state, dict):
        raise ValueError('actorState is the actor effect state')
    out['actorState'] = deepcopy(state)
    return out


def _validate_inventory(inventory):
    if inventory is None:
        return None
    if not isinstance(inventory, dict) or set(inventory) != set(new_inventory()):
        raise ValueError('inventory is the custody state shape')
    try:
        json.dumps(inventory)
    except (TypeError, ValueError):
        raise ValueError('inventory must be JSON data') from None
    return deepcopy(inventory)


def player_record(core, *, actorId, build, actors=(), inventory=None, vehicleAssignments=None):
    """Validate one player's portable record; returns the normalized form."""
    record = dict(actorId=_text(actorId, 'actorId', required=True),
                  build=_validate_build(core, build),
                  actors=[_validate_actor(actor) for actor in actors],
                  inventory=_validate_inventory(inventory),
                  vehicleAssignments=None)
    lead = [actor for actor in record['actors'] if actor['role'] == 'character']
    if record['actors'] and len(lead) != 1:
        raise ValueError('A player file needs exactly one character actor')
    if not record['actors'] and build is not None:
        record['actors'] = [dict(actorId=record['actorId'], role='character',
                                 masterActorId=None, name=None, currentHp=None,
                                 negativeLevels=None, abilityDamage={}, actorState=None)]
        lead = record['actors']
    if lead and lead[0]['actorId'] != record['actorId']:
        raise ValueError('The character actor is the player record\'s actorId')
    ids = {actor['actorId'] for actor in record['actors']}
    for actor in record['actors']:
        if actor['role'] != 'character':
            if actor['masterActorId'] is None:
                raise ValueError(f"{actor['role']} {actor['actorId']!r} needs its master link")
            if actor['masterActorId'] not in ids:
                raise ValueError(f"Unknown master actor: {actor['masterActorId']!r}")
    if vehicleAssignments is not None:
        if not isinstance(vehicleAssignments, dict) \
                or any(not isinstance(k, str) or not isinstance(v, list)
                       or any(not isinstance(puller, str) for puller in v)
                       for k, v in vehicleAssignments.items()):
            raise ValueError('vehicleAssignments map vehicle instance ids to puller actor ids')
        record['vehicleAssignments'] = deepcopy(vehicleAssignments)
    return record


def save_players_json(players):
    """The player records as one JSON document (the file-format boundary)."""
    return json.dumps(save_players(players), indent=2)


def save_players(players):
    """Wrap validated player records in the schema-versioned envelope."""
    records = []
    for player in players:
        if not isinstance(player, dict) or not _PLAYER_KEYS.issuperset(player.keys()) \
                or 'actorId' not in player or 'build' not in player or 'actors' not in player:
            raise ValueError('Not a player record')
        records.append(deepcopy(player))
    return dict(playerSaveSchema=PLAYER_SAVE_SCHEMA, players=records)


def load_players_json(document):
    """Load a JSON document produced by `save_players_json` (editable in between)."""
    if not isinstance(document, str):
        raise ValueError('Not a player save')
    try:
        saved = json.loads(document)
    except json.JSONDecodeError as error:
        raise ValueError(f'Not a player save: {error}') from None
    return load_players(saved)


def load_players(saved):
    """Load a player envelope, refusing anything the engine did not mint."""
    if not isinstance(saved, dict) or not _ENVELOPE_KEYS.issuperset(saved.keys()) \
            or 'playerSaveSchema' not in saved or 'players' not in saved:
        raise ValueError('Not a player save')
    if saved['playerSaveSchema'] != PLAYER_SAVE_SCHEMA:
        raise ValueError(f"Player save schema {saved['playerSaveSchema']} is not this "
                         f'engine\'s ({PLAYER_SAVE_SCHEMA})')
    players = saved['players']
    if not isinstance(players, list):
        raise ValueError('The players list in the save is malformed')
    seen = set()
    out = []
    for player in players:
        if not isinstance(player, dict) or not _PLAYER_KEYS.issuperset(player.keys()) \
                or 'actorId' not in player or 'build' not in player or 'actors' not in player:
            raise ValueError('Not a player record')
        if player['actorId'] in seen:
            raise ValueError(f"Duplicate player actor: {player['actorId']!r}")
        seen.add(player['actorId'])
        out.append(deepcopy(player))
    return out


def apply_players_to_ledger(core, ledger, players):
    """Import authored or edited players into a campaign ledger.

    Adds each player to the party roster and merges their inventory custody
    (items, carriers, equipment, purses, mount links) into the ledger's
    custody state. Refuses an actor already in the party or an instance id the
    custody ledger already holds — imports never silently overwrite play.
    """
    from .campaign_ledger import _require_ledger

    _require_ledger(ledger)
    out = deepcopy(ledger)
    inventory = out['inventory']
    subjects = []
    seen = set()
    for player in players:
        record = player_record(core, **player)
        actor_id = record['actorId']
        picks = [('race', record['build']['raceId'])]
        for choice in record['build']['classChoices']:
            class_id = choice if isinstance(choice, str) else choice.get('classId')
            if isinstance(class_id, str):
                picks.append(('class', class_id))
        for pick in picks:
            if pick not in seen:
                seen.add(pick)
                subjects.append(pick)
        if actor_id in out['party']:
            raise ValueError(f'{actor_id} is already in the party')
        out['party'].append(actor_id)
        if record['inventory'] is not None:
            for instance_id, item in record['inventory']['itemsByInstanceId'].items():
                if instance_id in inventory['itemsByInstanceId']:
                    raise ValueError(f'Custody already holds instance {instance_id!r}')
                inventory['itemsByInstanceId'][instance_id] = deepcopy(item)
            for holder, assignments in record['inventory']['equipmentByActorId'].items():
                slot = inventory['equipmentByActorId'].setdefault(holder, {})
                for instance_id, assignment in assignments.items():
                    if instance_id in slot:
                        raise ValueError(f'Equipment slot already holds instance {instance_id!r}')
                    slot[instance_id] = deepcopy(assignment)
            for holder, purse in record['inventory']['balancesCp'].items():
                inventory['balancesCp'][holder] = \
                    inventory['balancesCp'].get(holder, 0) + purse
            for holder in record['inventory']['unavailableCarrierIds']:
                if holder not in inventory['unavailableCarrierIds']:
                    inventory['unavailableCarrierIds'].append(holder)
            for instance_id, creature_id \
                    in record['inventory']['mountCreatureIdByInstanceId'].items():
                if instance_id in inventory['mountCreatureIdByInstanceId']:
                    raise ValueError(f'Mount link already recorded for {instance_id!r}')
                inventory['mountCreatureIdByInstanceId'][instance_id] = creature_id
    if subjects:
        from .content_provenance import record_content

        out = record_content(out, core, subjects=subjects, how='player-import')
    return out
