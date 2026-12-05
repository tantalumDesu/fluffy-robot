"""Resolve summon-list entries to creature blocks.

The summon-list rows carry the corpus's verbatim entry names; this resolver
maps each name to the creature block or blocks it summons, applying the
celestial or fiendish template where the name prefixes one. Lookup order:
`companions.summonCreaturesById` (transcribed summon creatures), then
`companions.creaturesById` (companion and mount blocks), then
`companions.animalsById` and `companions.feyById` (the transcribed ANIMALS.txt
and FEY.txt blocks), then
`companions.improvedFamiliarOptionsById` (full stat blocks behind the
improved-familiar choices — the only corpus blocks for the small vermin).
Fail-closed: an entry whose block has not been transcribed raises, listing
the name — coverage grows as transcription lands.
"""
import re

_TEMPLATE_PREFIXES = {'celestial': 'celestial-creature', 'fiendish': 'fiendish-creature'}
_ELEMENTAL_SIZES = {'small', 'medium', 'large', 'huge', 'greater', 'elder'}
# The summon lists use the Monster Manual's name order; the companion
# registry uses inverted forms ("Ape, Dire"). Explicit, reviewable aliases.
ALIASES = {
    'dire rat': 'Rat, Dire', 'dire badger': 'Badger, Dire', 'dire bat': 'Bat, Dire',
    'dire weasel': 'Weasel, Dire', 'dire wolf': 'Wolf, Dire', 'dire ape': 'Ape, Dire',
    'dire boar': 'Boar, Dire', 'dire wolverine': 'Wolverine, Dire',
    'dire lion': 'Lion, Dire', 'dire bear': 'Bear, Dire', 'dire tiger': 'Tiger, Dire',
    'dire shark': 'Shark, Dire', 'riding dog': 'Dog, Riding',
    'snake, small viper': 'Snake, Viper Small', 'snake, medium viper': 'Snake, Viper Medium',
    'snake, large viper': 'Snake, Viper Large', 'snake, huge viper': 'Snake, Viper Huge',
    'deinonychus': 'Dinosaur, Deinonychus', 'elasmosaurus': 'Dinosaur, Elasmosaurus',
    'megaraptor': 'Dinosaur, Megaraptor', 'triceratops': 'Dinosaur, Triceratops',
    'tyrannosaurus': 'Dinosaur, Tyrannosaurus',
    'black bear': 'Bear, Black', 'brown bear': 'Bear, Brown', 'polar bear': 'Bear, Polar',
    'giant eagle': 'Eagle, Giant', 'giant owl': 'Owl, Giant',
    'giant crocodile': 'Crocodile, Giant', 'giant octopus': 'Octopus, Giant',
    # The summon lists carry the charger as the unicorn group's member.
    'unicorn, celestial charger': 'Celestial Charger',
    'porpoise': 'Porpoise', 'squid': 'Squid', 'squid, giant': 'Squid, Giant',
    'octopus, giant': 'Octopus, Giant', 'shark, huge': 'Shark, Huge',
    'shark, large': 'Shark, Large', 'shark, medium': 'Shark, Medium',
    'whale, orca': 'Whale, Orca', 'orca whale': 'Whale, Orca',
    'whale, baleen': 'Baleen Whale', 'whale, cachalot': 'Cachalot Whale',
    # The summon lists invert the OUTSIDERS.txt group titles.
    'archon, hound': 'Hound Archon', 'archon, lantern': 'Lantern Archon',
    'arrowhawk, adult': 'Adult Arrowhawk', 'arrowhawk, juvenile': 'Juvenile Arrowhawk',
    'arrowhawk, elder': 'Elder Arrowhawk',
    'devil, barbed': 'Barbed Devil', 'devil, bearded': 'Bearded Devil',
    'devil, bone': 'Bone Devil', 'devil, chain': 'Chain Devil',
    'salamander, average': 'Average Salamander',
    'salamander, flamebrother': 'Flamebrother Salamander',
    'salamander, noble': 'Noble Salamander',
    'tojanida, adult': 'Adult Tojanida', 'tojanida, juvenile': 'Juvenile Tojanida',
    'tojanida, elder': 'Elder Tojanida',
    'xorn, average': 'Average Xorn', 'xorn, minor': 'Minor Xorn',
    'xorn, elder': 'Elder Xorn',
    'giant squid': 'Squid, Giant',
    # The summon lists invert the VERMIN.txt size ladders.
    'monstrous centipede, medium': 'Medium Monstrous Centipede',
    'monstrous centipede, large': 'Large Monstrous Centipede',
    'monstrous centipede, huge': 'Huge Monstrous Centipede',
    'monstrous centipede, gargantuan': 'Gargantuan Monstrous Centipede',
    'monstrous centipede, colossal': 'Colossal Monstrous Centipede',
    'monstrous scorpion, medium': 'Medium Monstrous Scorpion',
    'monstrous scorpion, large': 'Large Monstrous Scorpion',
    'monstrous scorpion, huge': 'Huge Monstrous Scorpion',
    'monstrous scorpion, gargantuan': 'Gargantuan Monstrous Scorpion',
    'monstrous spider, medium': 'Medium Monstrous Spider',
    'monstrous spider, huge': 'Huge Monstrous Spider',
    'monstrous spider, gargantuan': 'Gargantuan Monstrous Spider',
    'monstrous spider, colossal': 'Colossal Monstrous Spider',
}


def _normalize(name):
    # The asterisk is the summon lists' variant footnote marker ('Pixie*');
    # it never appears inside a creature name.
    name = name.strip().replace('*', '').strip()
    # Parenthesized scope markers first — the aquatic `1` suffix sits before
    # them ("Elasmosaurus1 (dinosaur)"), so the trailing-digit strip only
    # fires afterwards.
    name = re.sub(r'\s*\((?:any|animal|dinosaur|sprite|genie|devil|demon|guardinal|eladrin)\)\s*',
                  ' ', name, flags=re.I).strip()
    name = re.sub(r'\d$', '', name).strip()
    name = re.sub(r'\s*\[[^\]]*\]\s*', ' ', name).strip()
    return re.sub(r'\s+', ' ', name)


def _match(registry, name):
    for record in registry.values():
        if record['name'].casefold() == name.casefold():
            return record
    return None


def _if_block_facts(record):
    """Assemble the facts apply_summon_template needs from an improved-familiar
    option: its classification line comes from the verbatim stat block text,
    everything else from the option's structured fields (hitDiceText,
    abilityScores — with Int null for mindless vermin, which the template
    applier floors)."""
    text = record['statBlockText']
    classification = re.search(r'^\s*(\w+ \w[\w ]*?) — CR', text, re.M)
    if not classification or not record.get('hitDiceText') or not record.get('abilityScores'):
        raise ValueError(f'Cannot read the improved-familiar block for '
                         f'{record["name"]!r}; answer the eligibility gates yourself')
    return dict(classification=classification.group(1), hitDiceText=record['hitDiceText'],
                abilityScores=record['abilityScores'])


def _apply_template(core, record, template_id):
    facts = _if_block_facts(record) if 'statBlockText' in record and 'classification' not in record \
        else record
    return apply_template(core, facts, template_id)


def apply_template(core, record, template_id):
    from . import summon_templates
    return summon_templates.apply_summon_template(core, record, template_id)


def _elemental_options(core, size):
    creatures = core['companions']['summonCreaturesById']
    # Greater and Elder elementals stat out as Huge on their Size/Type line;
    # the summon-list sizes are the name ranks, so match on sizeRank.
    ids = sorted(key for key, record in creatures.items() if record['sizeRank'] == size)
    if len(ids) != 4:
        raise ValueError(f'Expected four {size} elementals, found {sorted(ids)}')
    return [dict(registry='summonCreaturesById', creatureId=creature_id,
                 record=creatures[creature_id], templateId=None, applied=None)
            for creature_id in ids]


def _mephit_options(core):
    options = core['companions']['improvedFamiliarOptionsById']
    ids = sorted(key for key, record in options.items()
                 if record['name'].casefold().startswith('mephit'))
    if len(ids) != 10:
        raise ValueError(f'Expected the ten corpus mephit blocks, found {len(ids)}')
    return [dict(registry='improvedFamiliarOptionsById', creatureId=creature_id,
                 record=options[creature_id], templateId=None, applied=None)
            for creature_id in ids]


def _augment_summoning_overlay(core):
    """Derive the Augment Summoning overlay from the feat's typed rows.

    The feat (FEATS.txt) grants +4 Strength and +4 Constitution as
    enhancement bonuses to the summoned creature; the derived hit points
    (+2 per Hit Die) and Fortitude save (+2) follow from the Constitution
    adjustment. Melee attack, damage, and grapple bonuses follow from the
    Strength adjustment through the normal math. Fails closed if the typed
    rows change shape.
    """
    rows = core['effects']['featEffectsByFeatId'].get('augment-summoning')
    if not rows:
        raise ValueError('Augment Summoning has no typed feat effects')
    adjustments = {}
    for row in rows:
        if (row.get('operation') != 'modifier' or row.get('target') != 'summoned-creature'
                or row.get('bonusType') != 'enhancement'):
            raise ValueError(f'Unexpected Augment Summoning effect row: {row!r}')
        match = re.fullmatch(r'ability:(\w+)', row.get('statId', ''))
        if not match:
            raise ValueError(f'Unexpected Augment Summoning stat {row.get("statId")!r}')
        ability = match.group(1)
        adjustments[ability] = adjustments.get(ability, 0) + row['amount']
    overlay = dict(abilityAdjustments=adjustments, bonusType='enhancement',
                   stacking='highest-same-type')
    if 'con' in adjustments:
        # The row carries the bonus (+4), not the score: +4 → +2 modifier.
        bonus = adjustments['con'] // 2
        overlay['hitPointsPerHitDice'] = bonus
        overlay['fortitudeSave'] = bonus
    return overlay


def resolve_summon_entry(core, name, *, augment_summoning=False):
    """Resolve one verbatim summon-list entry name to its creature block(s).

    Returns a dict with the verbatim name, the parsed base name, and the
    creature `options` (one for a named creature, four for an elemental size,
    ten for a mephit). Each option carries the registry it came from, the
    record, and the applied celestial/fiendish template when the name calls
    for one. With `augment_summoning` the caster's feat rides on every
    option as `augmentSummoning`.
    """
    augment = _augment_summoning_overlay(core) if augment_summoning else None
    stripped = name.strip()
    template_id = None
    base = stripped
    prefix = re.match(r'^(Celestial|Fiendish) (.+)$', base)
    if prefix:
        template_id = _TEMPLATE_PREFIXES[prefix.group(1).casefold()]
        base = prefix.group(2)
    normalized = _normalize(base)
    elemental = re.match(r'^Elemental, (Small|Medium|Large|Huge|Greater|Elder)( \(any\))?$',
                         normalized, re.I)
    if elemental:
        size = elemental.group(1).casefold()
        options = _elemental_options(core, size)
        if augment:
            for option in options:
                option['augmentSummoning'] = augment
        if template_id:
            raise ValueError('The elemental entries carry no celestial or fiendish template')
        return dict(name=stripped, baseName=normalized, options=options)
    if normalized.casefold() == 'mephit':
        options = _mephit_options(core)
        if augment:
            for option in options:
                option['augmentSummoning'] = augment
        if template_id:
            raise ValueError('The mephit entry carries no celestial or fiendish template')
        return dict(name=stripped, baseName=normalized, options=options)
    lookup = ALIASES.get(normalized.casefold(), normalized)
    registries = (('summonCreaturesById', core['companions']['summonCreaturesById']),
                  ('outsidersById', core['companions']['outsidersById']),
                  ('creaturesById', core['companions']['creaturesById']),
                  ('animalsById', core['companions']['animalsById']),
                  ('feyById', core['companions']['feyById']),
                  ('verminById', core['companions']['verminById']),
                  ('improvedFamiliarOptionsById', core['companions']['improvedFamiliarOptionsById']))
    for registry_name, registry in registries:
        record = _match(registry, lookup)
        if record is None:
            continue
        applied = _apply_template(core, record, template_id) if template_id else None
        option = dict(registry=registry_name, creatureId=record['id'],
                      record=record, templateId=template_id, applied=applied)
        if augment:
            option['augmentSummoning'] = augment
        return dict(name=stripped, baseName=normalized, options=[option])
    raise ValueError(f'No creature block for summon list entry {stripped!r} '
                     f'(base {normalized!r}); awaiting transcription')


def resolve_summon_list(core, spell_id, level=None, *, augment_summoning=False):
    """Resolve every entry of one summon spell's list.

    Returns dict(resolved={name: resolution}, missing=[verbatim names]) —
    `missing` carries the entries whose blocks are not transcribed yet so
    callers and tests can pin the coverage frontier. `augment_summoning`
    rides through to every resolved option.
    """
    row = next(r for r in core['effects']['spellEffectsBySpellId'][spell_id]
               if r['operation'] == 'summon-list')
    levels = row['levels']
    levels = levels if level is None else {level: levels[level]}
    resolved, missing = {}, []
    for level_key in sorted(levels):
        for entry in levels[level_key]:
            try:
                resolved[entry['name']] = resolve_summon_entry(
                    core, entry['name'], augment_summoning=augment_summoning)
            except ValueError:
                missing.append(entry['name'])
    return dict(resolved=resolved, missing=missing)
