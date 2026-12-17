"""Persist a campaign: the composed ledger snapshots into a schema-versioned
envelope and loads back fail-closed.

The ledger already composes everything — party roster, the custody ledger with
concealed loot, the campaign clock, XP and purchase records, open encounters
(their rounds live on the same clock), and the rulings log — as plain JSON-clean
data, so persistence is an envelope and a guard, not a serialization project:
`save_campaign` stamps the schema version over a deep copy, and `load_campaign`
refuses anything that is not exactly what the engine mints today. An unknown or
newer schema refuses outright (forward compatibility is fail-closed: a newer
engine reading an older file is a deliberate migration, never an accident), a
missing or extra top-level key refuses, and a `migrations` hook carries older
saves forward one registered step at a time when the schema grows.

DM-side only, like everything that touches the ledger: a player-shaped view
refuses here for the same reason it refuses everywhere else — the clock and the
DM's records live outside any player. Load validates the envelope's structure;
the family guards stay the authority on the contents, so corrupted internals
still surface at operation time rather than being re-derived at load.
"""
from copy import deepcopy
import json

from .campaign_ledger import _require_ledger, campaign_day, new_campaign_ledger

CAMPAIGN_SAVE_SCHEMA = 3

_ENVELOPE_KEYS = frozenset(('campaignSaveSchema', 'campaign', 'openEncounters'))


def _migrate_1_to_2(campaign):
    """Schema 1 predates the DM-prep records; supply them at empty defaults."""
    updated = deepcopy(campaign)
    fresh = new_campaign_ledger()
    for key in ('npcsById', 'encounterPreps', 'customSpellsById', 'customEffects', 'setup'):
        updated.setdefault(key, deepcopy(fresh[key]))
    return updated


def _migrate_2_to_3(campaign):
    """Schema 2 predates the content provenance log; supply it empty."""
    updated = deepcopy(campaign)
    updated.setdefault('contentLog', [])
    return updated


#: The registered migration steps. Older saves carry forward one step at a
#: time; a version without a registered step refuses (fail-closed).
CAMPAIGN_MIGRATIONS = {1: _migrate_1_to_2, 2: _migrate_2_to_3}


def save_campaign(ledger, *, open_encounters=()):
    """Snapshot the campaign into a schema-versioned envelope.

    The live encounter dicts are caller-held between turns (the engine's own
    flows thread them alongside the ledger), so a fight saved mid-round rides
    in the envelope's `openEncounters` slot — a downtime save omits it. The
    envelope is a deep copy: later play never mutates a saved snapshot.
    """
    _require_ledger(ledger)
    encounters = list(open_encounters)
    for encounter in encounters:
        if not isinstance(encounter, dict) or 'encounterId' not in encounter \
                or 'order' not in encounter:
            raise ValueError('An open encounter save is missing its identity')
    return dict(campaignSaveSchema=CAMPAIGN_SAVE_SCHEMA, campaign=deepcopy(ledger),
                openEncounters=deepcopy(encounters))


def load_campaign(saved, *, migrations=None):
    """Load a snapshot, refusing anything the engine did not mint.

    Returns the loaded ledger and the saved open encounters as the engine
    threads them: (ledger, encounters). `migrations` maps an older schema
    version to a callable that upgrades the campaign dict one step toward the
    current schema; caller steps compose over the engine's registered
    `CAMPAIGN_MIGRATIONS` (a caller step wins its version), and the walk
    refuses at the first version without a registered step. The loaded state
    is a deep copy, independent of the envelope it came from.
    """
    if not isinstance(saved, dict) or not _ENVELOPE_KEYS.issuperset(saved.keys()) \
            or 'campaignSaveSchema' not in saved or 'campaign' not in saved:
        raise ValueError('Not a campaign save')
    version = saved['campaignSaveSchema']
    if type(version) is not int:
        raise ValueError('The campaign save schema is a version number')
    campaign = deepcopy(saved['campaign'])
    extra = migrations or {}
    while version < CAMPAIGN_SAVE_SCHEMA:
        step = extra.get(version, CAMPAIGN_MIGRATIONS.get(version))
        if not callable(step):
            raise ValueError(f'No migration path from campaign save schema {version}')
        campaign = step(campaign)
        version += 1
    if version != CAMPAIGN_SAVE_SCHEMA:
        raise ValueError(f'Campaign save schema {version} is newer than this engine '
                         f'understands ({CAMPAIGN_SAVE_SCHEMA})')
    _validate(campaign)
    encounters = deepcopy(saved.get('openEncounters', []))
    if not isinstance(encounters, list) \
            or not all(isinstance(encounter, dict) and 'encounterId' in encounter
                       and 'order' in encounter for encounter in encounters):
        raise ValueError('The open encounters in the save are malformed')
    return campaign, encounters


def save_campaign_json(ledger, *, open_encounters=()):
    """The save envelope as an indented JSON document (the file-format boundary).

    Indented and key-stable so a DM can open the file, edit values, and load
    it back — editing is a supported workflow, not an accident.
    """
    return json.dumps(save_campaign(ledger, open_encounters=open_encounters), indent=2)


def load_campaign_json(document, *, migrations=CAMPAIGN_MIGRATIONS):
    """Load a JSON document produced by `save_campaign_json`.

    Returns (ledger, open_encounters), like `load_campaign`.
    """
    if isinstance(document, str):
        try:
            saved = json.loads(document)
        except json.JSONDecodeError as error:
            raise ValueError(f'Not a campaign save: {error}') from None
    else:
        raise ValueError('Not a campaign save')
    return load_campaign(saved, migrations=migrations)


def save_campaign_file(ledger, path, *, open_encounters=()):
    """Write the campaign save to a JSON file; returns the document written."""
    document = save_campaign_json(ledger, open_encounters=open_encounters)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(document)
        handle.write('\n')
    return document


def load_campaign_file(path, *, migrations=CAMPAIGN_MIGRATIONS):
    """Load a campaign save from a JSON file; returns (ledger, open_encounters)."""
    with open(path, encoding='utf-8') as handle:
        return load_campaign_json(handle.read(), migrations=migrations)


def _validate(campaign):
    """The structural guard: exactly the keys a fresh ledger mints, sane types.

    The reference key set comes from `new_campaign_ledger` itself, so a key the
    engine grows makes older saves refuse until a migration supplies it — the
    fail-closed direction, never a silent default.
    """
    if not isinstance(campaign, dict):
        raise ValueError('Not a campaign save')
    expected = new_campaign_ledger().keys()
    if set(campaign.keys()) != set(expected):
        missing = sorted(set(expected) - set(campaign.keys()))
        extra = sorted(set(campaign.keys()) - set(expected))
        detail = []
        if missing:
            detail.append('missing ' + ', '.join(missing))
        if extra:
            detail.append('unknown ' + ', '.join(extra))
        raise ValueError('The campaign save does not match this engine\'s schema ('+
                         '; '.join(detail) + ')')
    if not isinstance(campaign['clock'], dict):
        raise ValueError('The campaign clock is missing from the save')
    if not isinstance(campaign['party'], list) \
            or not all(isinstance(member, str) for member in campaign['party']):
        raise ValueError('The party roster in the save is malformed')
    if not isinstance(campaign['inventory'], dict):
        raise ValueError('The custody ledger is missing from the save')
    if type(campaign['nextEntryId']) is not int or campaign['nextEntryId'] < 1:
        raise ValueError('The ledger entry counter in the save is malformed')
    for name in ('identifications', 'reveals', 'xpLedger', 'purchases', 'sales',
                 'treasure', 'activations', 'timePassage', 'encounters', 'rulings',
                 'encounterPreps', 'customEffects', 'contentLog'):
        if not isinstance(campaign[name], list):
            raise ValueError(f'The {name} records in the save are malformed')
    campaign_day(campaign)
