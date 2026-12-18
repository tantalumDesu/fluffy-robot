"""Report structural integrity and selected canon coverage, not full semantic parity."""
import json
import re
from collections import Counter
try:
    from tools.core_cache import load_core
except ImportError:  # direct run: python tools/<script>.py
    from core_cache import load_core

if __package__:
    from .effect_policy import POLICY, application_mode
    from .organize_core import PATH, canon_paths, lines
else:
    from effect_policy import POLICY, application_mode
    from organize_core import PATH, canon_paths, lines


if __package__:
    from . import damage_types, game_time
    from .domain_selection import prerequisites as domain_prerequisites
    from .sheet_effects import BONUS_TYPES
    from .condition_rules import condition_policies
else:
    import damage_types, game_time
    from domain_selection import prerequisites as domain_prerequisites
    from sheet_effects import BONUS_TYPES
    from condition_rules import condition_policies

def _duplicates(values):
    return sorted(value for value, count in Counter(values).items() if count > 1)


def _source_files(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'file' and isinstance(item, str) and item.endswith('.txt'):
                yield item
            elif key == 'files' and isinstance(item, list):
                yield from (name for name in item if isinstance(name, str) and name.endswith('.txt'))
            else:
                yield from _source_files(item)
    elif isinstance(value, list):
        for item in value:
            yield from _source_files(item)


def audit(core):
    rules = core['mechanics']['rules']
    rule_ids = {rule['id'] for rule in rules}
    spells = core['magic']['spells']
    spell_ids = {spell['id'] for spell in spells}
    conditions = {record['id'] for record in core['effects']['conditions']}
    feats = core['feats']['byId']
    effects = core['effects']
    listed = set(re.findall(r'^- `([a-z][a-z0-9-]+)`(?=[: (])', '\n'.join(lines('RULES.txt')), re.M))
    missing_rules = set(core['progression']['ruleIds']) | {rule_id for c in core['progression']['classes']
                                                            for rule_id in c.get('ruleIds', [])}
    missing_spells = {id_ for spell_list in core['magic']['spellLists'] for level in spell_list['levels']
                      for id_ in level['spellIds']}
    missing_conditions = {ref['conditionId'] for spell in spells for ref in spell.get('conditions', [])}
    typed_spell_ids = (set(effects['spellEffectsBySpellId']) | set(effects.get('negativeLevelOperationsBySpellId', {}))
                       | set(core['magic'].get('alignmentTargetRulesBySpellId', {}))
                       | set(effects.get('conditionCuresBySpellId', {})))
    classes = core['progression']['classes']
    text_categories = {
        'spells': (spells, ('longDescription',)),
        'conditions': (effects['conditions'], ('desc',)),
        'feats': (list(feats.values()), ('benefitText', 'text')),
        'specialAbilities': (effects['specialAbilities'], ('summary', 'paragraphs', 'tables', 'subsections')),
        'classAbilities': ([a for c in classes for a in c.get('abilities', [])], ('description',)),
        'raceTraits': ([t for r in core['progression']['races'] for t in r.get('traits', [])], ('text',)),
        'rules': (rules, ('summary', 'table', 'source')),
        'inventory': (list(core['inventory']['itemsById'].values()), ('raw', 'source')),
        'creatures': (list(core['companions']['creaturesById'].values()), ('raw', 'source')),
        'diseases': (effects['diseases'], ('description', 'note', 'damage')),
        'poisons': (effects['poisons'], ('initialDamage', 'secondaryDamage', 'natureNote')),
    }
    missing_text = {category: [r['id'] for r in records if not any(r.get(key) for key in keys)]
                    for category, (records, keys) in text_categories.items()}
    scoped = [entry for entries in (*effects['spellEffectsBySpellId'].values(),
                                    *effects['featEffectsByFeatId'].values(),
                                    *(r['modifiers'] for r in condition_policies(core).values()))
              for entry in entries]
    focus_choices = feats['weapon-focus']['selection']['specialWeaponChoices']
    creature_catalog = core['companions']
    base_ids = set(creature_catalog['creaturesById']) | {
        key for key, option in creature_catalog['improvedFamiliarOptionsById'].items() if 'creatureId' not in option}
    creature_links = [*creature_catalog['sharedCreatureOptionsById'].values(),
                      *creature_catalog['improvedFamiliarOptionsById'].values(),
                      *core['inventory']['packAnimalsById'].values(), *core['inventory']['itemsById'].values()]
    records_by_domain = {'rules': rules, 'spells': spells, 'conditions': effects['conditions'],
                         'classes': classes, 'races': core['progression']['races'],
                         'skills': core['skills']['skills']}
    duplicates_by_domain = {key: _duplicates(record['id'] for record in records)
                            for key, records in records_by_domain.items()}
    maps = (core['inventory']['itemsById'], feats, creature_catalog['creaturesById'])
    item_rules = core['inventory']
    tool_rules = item_rules['skillTools']['byItemId']
    skill_ids = {skill['id'] for skill in records_by_domain['skills']}
    magic_options = item_rules['magicItemCreation']['effectsById']
    wondrous = item_rules['wondrousItemTables']
    wondrous_rows = wondrous['rowsById']
    class_ability_bonus_types = {entry.get('bonusType') for record in classes
                                 for ability in record.get('abilities') or ()
                                 for entry in ability.get('effects') or ()
                                 if isinstance(entry.get('bonusType'), str)}
    racial_bonus_types = set()
    for race in core['progression']['races']:
        for field in ('saveBonuses', 'acBonuses', 'abilityCheckBonuses', 'dcBonuses',
                      'attackBonuses', 'skillBonuses'):
            for trait in race['own'].get(field) or ():
                if isinstance(trait.get('bonusType'), str):
                    racial_bonus_types.add(trait['bonusType'])
    gained_level_drift = []
    for record in classes:
        first_mention = {}
        for row in record['progression']:
            for special in row.get('special') or ():
                ability_id = special.get('abilityId')
                if ability_id and ability_id not in first_mention:
                    first_mention[ability_id] = row['level']
        for ability in record.get('abilities') or ():
            gained = ability.get('gainedLevel')
            if gained is not None and gained < first_mention.get(ability['id'], gained):
                gained_level_drift.append(f"{record['id']}:{ability['id']}")
    # An effect whose excerpt states its own onset ("At Nth level, ...") must not
    # carry a level below it. Ladder/option prose ("every four levels thereafter",
    # "may select") is excluded, and so is any display the ability's conditioned
    # ladder also carries: those legacy grant rows are superseded duplicates.
    onset_markers = ('thereafter', 'may select', 'or higher', 'and every', 'every four', 'every three')
    effect_level_drift = []
    for record in classes:
        for ability in record.get('abilities') or ():
            ladder_displays = {entry.get('display') for entry in ability.get('effects') or ()
                               if isinstance(entry.get('condition'), str)
                               and entry['condition'].startswith('class level ')}
            for entry in ability.get('effects') or ():
                excerpt = entry.get('excerpt') or ''
                match = re.match(r'At (\d+)(?:st|nd|rd|th) level\b', excerpt)
                level = entry.get('level')
                if not match or any(marker in excerpt for marker in onset_markers) \
                        or entry.get('display') in ladder_displays or level is None:
                    continue
                if level < int(match.group(1)):
                    effect_level_drift.append(f"{record['id']}:{ability['id']}:{entry.get('display')}")
    # Rows describing what happens after the rage ("At the end of the rage...")
    # must be tagged with their post-rage state, not 'Raging' — a consumer that
    # applies Raging rows while the barbarian is raging would otherwise also
    # apply the fatigue penalties to the rage itself.
    post_rage_state_drift = []
    for record in classes:
        for ability in record.get('abilities') or ():
            for entry in ability.get('effects') or ():
                if (entry.get('excerpt') or '').startswith('At the end of the rage') \
                        and entry.get('state') != 'Post-rage fatigue':
                    post_rage_state_drift.append(f"{record['id']}:{ability['id']}:{entry.get('display')}")
    # Unconditioned effect rows must not carry a level above the ability's own
    # onset. Exempt: conditioned ladder rows (their 'class level N' condition
    # carries the semantics), rows whose excerpt states a true onset ("At Nth
    # level", ki strike), and static rows superseded by a conditioned ladder
    # with the same display (the rage/smite uses pairs).
    effect_level_beyond_gained = []
    for record in classes:
        for ability in record.get('abilities') or ():
            gained = ability.get('gainedLevel')
            rows = ability.get('effects') or ()
            ladder_displays = {entry.get('display') for entry in rows
                               if isinstance(entry.get('condition'), str)
                               and entry['condition'].startswith('class level ')}
            for entry in rows:
                level, condition, excerpt = entry.get('level'), entry.get('condition'), (entry.get('excerpt') or '')
                if level is None or gained is None or level <= gained:
                    continue
                if isinstance(condition, str) and condition.startswith('class level '):
                    continue
                if re.match(r'At \d+(?:st|nd|rd|th) level\b', excerpt) or entry.get('display') in ladder_displays:
                    continue
                effect_level_beyond_gained.append(f"{record['id']}:{ability['id']}:{entry.get('display')}")
    # Modifier rows must carry the bonus type their own excerpt states.
    bonus_type_excerpt_drift = []
    for record in classes:
        for ability in record.get('abilities') or ():
            for entry in ability.get('effects') or ():
                excerpt, bonus_type = (entry.get('excerpt') or ''), entry.get('bonusType')
                target_type = (entry.get('target') or {}).get('type')
                if bonus_type is None:
                    continue
                if 'dodge bonus to AC' in excerpt and target_type == 'armor-class' and bonus_type != 'dodge':
                    bonus_type_excerpt_drift.append(f"{record['id']}:{ability['id']}:{entry.get('stat')}")
                if 'competence bonus' in excerpt and target_type in ('attack', 'save') and bonus_type != 'competence':
                    bonus_type_excerpt_drift.append(f"{record['id']}:{ability['id']}:{entry.get('stat')}")
                if re.search(r'morale bonus on (saving throws|Will saves|attack)', excerpt) \
                        and target_type in ('attack', 'save') and bonus_type != 'morale':
                    bonus_type_excerpt_drift.append(f"{record['id']}:{ability['id']}:{entry.get('stat')}")
    # A row whose own detail scopes it to "this check" must not target a skill.
    check_targeted_bonus_drift = []
    for record in classes:
        for ability in record.get('abilities') or ():
            for entry in ability.get('effects') or ():
                if entry.get('detail') == 'this check' and (entry.get('target') or {}).get('type') == 'skill':
                    check_targeted_bonus_drift.append(f"{record['id']}:{ability['id']}:{entry.get('stat')}")
    # The bonus-spell table must match the progression it encodes: a castable
    # modifier grants 1 + (modifier - level) // 4 bonus spells of each spell
    # level it can cast (0-level never gains bonus spells), score below 10
    # cannot cast at all, and the epic extension for spell levels above 9th
    # states that same progression (EPIC FEATS.txt, Improved Spell Capacity).
    bonus_spell_table_drift = []
    bonus_spell_rule = next((rule for rule in rules if rule['id'] == 'ability-modifiers-and-bonus-spells'), None)
    if bonus_spell_rule is None:
        bonus_spell_table_drift.append('missing rule')
    else:
        extension = bonus_spell_rule['mechanic'].get('epicExtension') or {}
        if extension.get('formula') != '1 + floor((modifier - level) / 4)':
            bonus_spell_table_drift.append('epicExtension.formula')
        if extension.get('appliesWhen') != 'modifier >= level':
            bonus_spell_table_drift.append('epicExtension.appliesWhen')
        if [row['modifier'] for row in bonus_spell_rule['table']['rows']] != list(range(-5, 18)):
            bonus_spell_table_drift.append('rows')
        for row in bonus_spell_rule['table']['rows']:
            modifier = row['modifier']
            if row.get('canCast') != (modifier >= 0):
                bonus_spell_table_drift.append(f'modifier {modifier}: canCast')
            cells = row.get('bonusSpells') or []
            if len(cells) != 10:
                bonus_spell_table_drift.append(f'modifier {modifier}: cells')
                continue
            for level in range(10):
                expected = None if (level == 0 or modifier < level) else 1 + (modifier - level) // 4
                if cells[level] != expected:
                    bonus_spell_table_drift.append(f'modifier {modifier}: spell level {level}')
    errors = {
        'untypedBonusTypeIds': sorted({entry.get('bonusType') for entry in scoped
                                       if isinstance(entry.get('bonusType'), str)}
                                      - core['mechanics']['bonusTypesById'].keys()),
        'classAbilityBonusTypeCatalogDrift': sorted((class_ability_bonus_types | racial_bonus_types)
                                                    - {'untyped'}
                                                    - core['mechanics']['bonusTypesById'].keys()),
        'classAbilityGainedLevelDrift': gained_level_drift,
        'classAbilityEffectLevelDrift': effect_level_drift,
        'classAbilityPostRageStateDrift': post_rage_state_drift,
        'classAbilityEffectLevelBeyondGained': effect_level_beyond_gained,
        'classAbilityBonusTypeExcerptDrift': bonus_type_excerpt_drift,
        'classAbilityCheckTargetedBonusDrift': check_targeted_bonus_drift,
        'bonusSpellTableFormulaDrift': bonus_spell_table_drift,
        'bonusTypeCatalogMismatch': sorted(
            key for key, rule in BONUS_TYPES.items()
            if any(core['mechanics']['bonusTypesById'].get(key, {}).get(field) != value
                   for field, value in rule.items())),
        'timeUnitsMismatch': sorted({unit for unit in set(game_time.SECONDS)
                                     | set(core['mechanics']['timing']['secondsByUnit'])
                                     if game_time.SECONDS.get(unit)
                                     != core['mechanics']['timing']['secondsByUnit'].get(unit)}),
        'physicalDamageTypesMismatch': sorted(set(damage_types.PHYSICAL)
                                              ^ set(core['mechanics']['physicalDamageTypesById'])),
        'domainAlignmentRequirementDrift': sorted(
            record['id'] for record in core['magic']['domains']
            if record.get('alignmentRequirement', {}).get('orderAxis')
            != domain_prerequisites(lines('DOMAINS.txt')).get(record['name'].casefold(), {}).get('orderAxis')
            or record.get('alignmentRequirement', {}).get('moralAxis')
            != domain_prerequisites(lines('DOMAINS.txt')).get(record['name'].casefold(), {}).get('moralAxis')),
        'danglingAlignmentAxisIds': sorted(
            {axis for entry in core['mechanics']['alignmentsById'].values()
             for axis in (entry['orderAxis'], entry['moralAxis']) if axis != 'neutral'}
            - core['mechanics']['alignmentAxesById'].keys()
            | {tag for tag, rule in core['mechanics']['alignmentAxesById'].items()
               if rule['opposes'] not in core['mechanics']['alignmentAxesById']
               or core['mechanics']['alignmentAxesById'][rule['opposes']]['opposes'] != tag}),
        'danglingWondrousItemIds': sorted({row['itemId'] for row in wondrous_rows.values()}
                                          - item_rules['itemsById'].keys()),
        'danglingWondrousTierRowIds': sorted({key for tier in wondrous['tiersById'].values()
                                            for key in tier['rowIds']} - wondrous_rows.keys()),
        'danglingWondrousDescriptionFamilyIds': sorted({item['descriptionFamilyId']
            for item in item_rules['itemsById'].values() if item.get('family') == 'wondrous'
            and 'descriptionFamilyId' in item} - wondrous['descriptionFamiliesById'].keys()),
        'danglingSkillToolItemIds': sorted(tool_rules.keys() - item_rules['itemsById'].keys()),
        'danglingSkillToolSkillIds': sorted({row['skillId'] for rows in tool_rules.values() for row in rows}
                                           - skill_ids - {'*'}),
        'danglingMagicItemPrerequisiteSpellIds': sorted({spell for option in magic_options.values()
            for field in ('requiredSpellIds', 'requiredAnySpellIds') for spell in option.get(field, ())} - spell_ids),
        'duplicateRecordIds': {key: ids for key, ids in duplicates_by_domain.items() if ids},
        'mismatchedRecordKeys': sorted(key for records in maps for key, record in records.items()
                                       if key != record.get('id')),
        'missingCanonFiles': sorted({name for name in _source_files(core)
                                if name not in canon_paths()}),
        'invalidCreatureDefinitionIds': sorted(key for key in base_ids if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', key)),
        'danglingCreatureDefinitionIds': sorted({entry['creatureId'] for entry in creature_links
                                                  if 'creatureId' in entry and entry['creatureId'] not in base_ids}),
        'danglingSpellSchoolIds': sorted(s['id'] for s in spells if s.get('schoolId') not in core['magic']['schoolsById']),
        'danglingSpellAttackFocusChoices': sorted(s['id'] for s in spells if s.get('attackProfile')
            and s['attackProfile'].get('weaponFocusChoiceId') not in focus_choices),
        'missingAdjudicationText': {key: value for key, value in missing_text.items() if value},
        'invalidApplicationModes': [e['id'] for e in scoped if e.get('applicationMode') != application_mode(e)],
        'missingGlobalEffectPolicy': [key for key, value in POLICY.items()
                                      if effects['applicationPolicy'].get(key) != value],
        'danglingRuleIds': sorted(missing_rules - rule_ids),
        'danglingSpellIds': sorted((missing_spells | typed_spell_ids) - spell_ids),
        'danglingAbilitySpellTargets': sorted((
            {e['target']['spellId'] for c in classes for a in c.get('abilities', [])
             for e in a.get('effects', []) if isinstance((e.get('target') or {}).get('spellId'), str)}
            | {row['target']['spellId'] for rows in core['referenceIndexes']['stats'].values()
               for row in rows if isinstance(row, dict)
               and isinstance((row.get('target') or {}).get('spellId'), str)})
            - spell_ids),
        'danglingSpellConditionIds': sorted(missing_conditions - conditions),
        'danglingFeatEffectIds': sorted(set(effects['featEffectsByFeatId']) - feats.keys()),
        'spellsWithMissingDescriptions': sorted(s['id'] for s in spells if not all(
            (s.get(field) or '').strip() for field in ('shortDescription', 'longDescription'))),
    }
    return {'errors': errors, 'adjudicationTextCoverage': {key: len(rows) - len(missing_text[key])
                    for key, (rows, _) in text_categories.items()}, 'rulesListedInCanonButAbsent': sorted(listed - rule_ids),
            'spellsWithoutTypedEffects': len(spell_ids - typed_spell_ids),
            # Typed feats carry effect rows or a machine pointer (the 2026-12-06
            # ruling: machine-consumed feats flip to automation='partial' with a
            # pointer naming the consuming function).
            'featsWithoutTypedEffects': sum(feat['automation'] == 'reference'
                                            for feat in feats.values()),
            'featsWithoutSelectionMetadata': sum('selection' not in feat for feat in feats.values())}


if __name__ == '__main__':
    report = audit(load_core())
    print(json.dumps(report, indent=2))
    raise SystemExit(int(any(report['errors'].values())))
