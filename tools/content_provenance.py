"""Campaign content provenance: where every piece of content came from.

The DM can disinclude content — the campaign setup's source allowlists say
which canon is in play — so the campaign logs where content has come from as
it enters play. Typed catalogue records carry their canon provenance: a
`source` of a file and line, a `sources` list, or a bare `file`/`source`
string. Campaign-authored definitions are provenance too: their origin is the
campaign itself, not any canon file.

The content log is a DM-side ledger record. `record_content` appends one
entry per event (a grant, a player import, an encounter prep, a definition),
each subject resolved to {kind, id, name, origin, sources}. The ordinary
entry points log themselves: `campaign_ledger.grant_item`,
`player_save.apply_players_to_ledger`, `encounter_prep.record_encounter_prep`,
and the custom-definition transactions. `campaign_setup.check_content_allowed`
cross-checks subjects against the setup's source allowlist, so an audit of
the log answers both questions at once: what is in this campaign, and did the
DM allow where it came from.
"""
from copy import deepcopy

from .campaign_ledger import _require_ledger, campaign_day

KINDS = ('item', 'feat', 'spell', 'monster', 'race', 'class')

_REGISTRIES = {
    'item': ('inventory', 'itemsById'),
    'feat': ('feats', 'byId'),
    'spell': ('magic', 'spells'),
    'monster': ('companions', 'monstersById'),
    'race': ('progression', 'races'),
    'class': ('progression', 'classes'),
}


def _records(core, kind):
    section, key = _REGISTRIES[kind]
    registry = core[section][key]
    if isinstance(registry, dict):
        return registry
    return {record['id']: record for record in registry}


def _sources(record):
    """Normalize the provenance shapes the typed records actually carry."""
    raw = record.get('source') or record.get('sources') or record.get('file')
    if raw is None:
        return []
    if isinstance(raw, str):
        return [dict(file=raw)]
    if isinstance(raw, dict):
        raw = [raw]
    out = []
    for entry in raw:
        if isinstance(entry, str):
            out.append(dict(file=entry))
        elif isinstance(entry, dict) and isinstance(entry.get('file'), str):
            item = dict(file=entry['file'])
            if entry.get('line') is not None:
                item['line'] = entry['line']
            out.append(item)
    return out


def _campaign_definition(state, key):
    for family in ('customItemsById', 'composedItemsById'):
        if key in (state.get(family) or {}):
            definition = state[family][key]
            return dict(kind='item', id=key,
                        name=definition.get('name') or key,
                        origin='campaign', sources=[])
    return None


def content_provenance(core, kind, content_id, *, inventory=None):
    """Resolve one content subject to {kind, id, name, origin, sources}.

    ``custom:`` ids and campaign definitions resolve with origin 'campaign'
    (pass ``inventory`` so composed/custom definitions can be found); every
    other id must name a typed catalogue record or the lookup fails closed.
    """
    if kind not in KINDS:
        raise ValueError(f'Unknown content kind: {kind!r}')
    if kind == 'item' and inventory is not None:
        found = _campaign_definition(inventory, content_id)
        if found is not None:
            return found
    if isinstance(content_id, str) and content_id.startswith('custom:') and kind == 'item':
        return dict(kind='item', id=content_id, name=content_id,
                    origin='campaign', sources=[])
    record = _records(core, kind).get(content_id)
    if record is None:
        raise ValueError(f'Unknown {kind} id: {content_id!r}')
    return dict(kind=kind, id=content_id,
                name=record.get('name') or content_id,
                origin='canon', sources=_sources(record))


def record_content(ledger, core=None, *, subjects, how, inventory=None):
    """Append one content-log entry; returns the next ledger state.

    ``subjects`` is an iterable of ``(kind, id)`` pairs (resolved against
    ``core``) or subject dicts already resolved by `content_provenance`;
    ``how`` names the event that brought the content into the campaign (a
    grant, a player import, an encounter prep, a definition).
    """
    _require_ledger(ledger)
    if not isinstance(how, str) or not how.strip():
        raise ValueError('Name how the content entered the campaign')
    resolved = []
    for subject in subjects:
        if isinstance(subject, dict) and 'kind' in subject and 'id' in subject:
            entry = deepcopy(subject)
            entry.setdefault('name', entry['id'])
            entry.setdefault('origin', 'canon')
            entry.setdefault('sources', [])
        else:
            if core is None:
                raise ValueError('Resolving content subjects needs the core')
            kind, content_id = subject
            entry = content_provenance(core, kind, content_id, inventory=inventory)
        resolved.append(entry)
    updated = deepcopy(ledger)
    # The content log is an append-only audit stream with its own dense ids;
    # the ledger's shared entry counter stays the transaction-record sequence.
    updated['contentLog'].append(dict(
        entryId=len(updated['contentLog']) + 1, dayId=campaign_day(updated),
        how=how.strip(), subjects=resolved))
    return updated


def logged_subjects(ledger):
    """Every subject the content log has recorded, in entry order."""
    out = []
    for entry in ledger.get('contentLog', ()):
        out.extend(entry['subjects'])
    return out
