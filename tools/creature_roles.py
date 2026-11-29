"""Catalogue queries for overlapping creature roles, not acquisition permission."""


def creature_options_by_role(core, role_id):
    catalog = core['companions']
    return {definition_id: definition
            for collection in ('creaturesById', 'improvedFamiliarOptionsById')
            for definition_id, definition in catalog[collection].items()
            if role_id in definition.get('roleFlags', ())}


def resolve_creature_option(core, key):
    """Resolve a standalone definition or an acquisition option referencing one."""
    catalog = core['companions']
    improved = catalog['improvedFamiliarOptionsById'].get(key)
    option = improved or catalog['sharedCreatureOptionsById'].get(key)
    if option and 'creatureId' in option:
        base = catalog['creaturesById'][option['creatureId']]
        merged = dict(base)
        merged.update({field: value for field, value in option.items() if field not in ('id', 'source', 'creatureId')})
        merged.update(acquisitionOptionId=key, acquisitionOptionSource=option['source'])
        return merged, improved
    return (improved or catalog['creaturesById'][key]), improved
