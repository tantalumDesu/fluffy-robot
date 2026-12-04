"""Source rows for accessory pricing and scroll-generation references."""
import re

FILES = ('POTIONS RINGS AND RODS TABLES.txt', 'SCROLLS STAVES AND WANDS TABLES.txt')
TABLES = {
    'POTIONS AND OILS': 'potions-oils', 'RINGS': 'rings', 'RODS': 'rods',
    'NUMBER OF SPELLS ON A SCROLL': 'scroll-count', 'SCROLL SPELL LEVELS': 'scroll-levels',
    'ARCANE SPELL SCROLLS': 'arcane-scrolls', 'DIVINE SPELL SCROLLS': 'divine-scrolls',
    'STAFFS': 'staffs', 'WANDS': 'wands',
}


def catalog(lines, source, slug, coins, *, files=FILES, table_ids=TABLES, optional_table_ids=('divine-scrolls',)):
    tables = {}
    for file in files:
        table = None
        for line, text in enumerate(lines(file)[1:], 2):
            if not text.strip():
                continue
            name, *columns = map(str.strip, text.split('\t'))
            anchor = source(file, line=line)
            if name.startswith('Table: '):
                key = table_ids[name[7:]]
                if key in tables:
                    raise ValueError(f'Duplicate table: {name}')
                table = tables[key] = dict(source=anchor, rowsById={})
                level = None
                continue
            if table is None:
                raise ValueError(f'Unexpected prose before table: {anchor}')
            match = re.fullmatch(r'(\d+)(?:st|nd|rd|th)?-Level (?:Arcane|Divine) Spells', name)
            if match:
                level = int(match[1])
                continue
            if not columns:
                table.setdefault('notes', []).append(dict(text=name, source=anchor))
                continue
            value, *notes = columns
            if value in ('Market Price', 'Number of Spells', 'Spell’s Caster Level1'):
                continue
            row = dict(name=name, source=anchor)
            row_id = slug(name)
            if key == 'scroll-count':
                row['countDice'] = re.fullmatch(r'(\d+d\d+) spells', value)[1]
            elif key == 'scroll-levels':
                row.update(spellLevel=int(re.fullmatch(r'(\d+)(?:st|nd|rd|th)?', name)[1]), casterLevel=int(re.fullmatch(r'(\d+)(?:st|nd|rd|th)', value)[1]))
            else:
                price, footnote = re.fullmatch(r'(.*(?:gp|sp|cp|pp))(\d*)', value).groups()
                row.update(priceCp=coins(price), priceText=value)
                if footnote:
                    row['priceFootnoteMarker'] = footnote
                if key.endswith('-scrolls'):
                    if level is None:
                        raise ValueError(f'Missing scroll level heading: {anchor}')
                    row['spellLevel'] = level
                    row_id = f'{level}:{row_id}'
            if any(notes):
                row['notes'] = [note for note in notes if note]
            if row_id in table['rowsById']:
                raise ValueError(f'Duplicate row {key}/{row_id}: {anchor}')
            table['rowsById'][row_id] = row
    required = set(table_ids.values()) - set(optional_table_ids)
    if required - tables.keys():
        raise ValueError(f'Missing accessory tables: {sorted(required - tables.keys())}')
    return {'tablesById': tables, 'missingTableIds': sorted(set(table_ids.values()) - tables.keys())}


def link_definitions(catalogue, spells, items, lines, source, slug, ring_slots):
    """Link unambiguous spell rows; only reviewed powers become usable items."""
    names = {}
    for spell in spells:
        names.setdefault(slug(spell['name']), []).append(spell['id'])
    tables = catalogue['tablesById']
    aliases = {'acid-arrow': 'melfs-acid-arrow', 'greater-invisibility': 'invisibility-greater',
               'greater-magic-fang': 'magic-fang-greater', 'greater-magic-weapon': 'magic-weapon-greater',
               'lesser-restoration': 'restoration-lesser', 'magic-aura': 'nystuls-magic-aura',
               'floating-disk': 'tensers-floating-disk', 'phantom-trap': 'leomunds-trap',
               'hideous-laughter': 'tashas-hideous-laughter', 'tiny-hut': 'leomunds-tiny-hut',
               'black-tentacles': 'evards-black-tentacles', 'secure-shelter': 'leomunds-secure-shelter',
               'resilient-sphere': 'otilukes-resilient-sphere', 'mnemonic-enhancer': 'rarys-mnemonic-enhancer',
               'interposing-hand': 'bigbys-interposing-hand', 'secret-chest': 'leomunds-secret-chest',
               'mage-s-faithful-hound': 'mordenkainens-faithful-hound',
               'mage-s-private-sanctum': 'mordenkainens-private-sanctum', 'telepathic-bond': 'rarys-telepathic-bond',
               'forceful-hand': 'bigbys-forceful-hand', 'mage-s-lucubration': 'mordenkainens-lucubration',
               'freezing-sphere': 'otilukes-freezing-sphere', 'transformation': 'tensers-transformation',
               'grasping-hand': 'bigbys-grasping-hand', 'instant-summons': 'drawmijs-instant-summons',
               'mage-s-magnificent-mansion': 'mordenkainens-magnificent-mansion',
               'mage-s-sword': 'mordenkainens-sword', 'clenched-fist': 'bigbys-clenched-fist',
               'telekinetic-sphere': 'otilukes-telekinetic-sphere', 'irresistible-dance': 'ottos-irresistible-dance',
               'crushing-hand': 'bigbys-crushing-hand', 'mage-s-disjunction': 'mordenkainens-disjunction'}
    spell_ids = {spell['id'] for spell in spells}
    for table_id in ('arcane-scrolls', 'divine-scrolls', 'potions-oils', 'wands'):
        for row in tables.get(table_id, {}).get('rowsById', {}).values():
            name = row['name']
            if table_id == 'wands':
                suffix = re.search(r' \((\d+)(?:st|nd|rd|th)\)$', name)
                if suffix:
                    row['casterLevel'] = int(suffix[1])
                    name = name[:suffix.start()]
            elif table_id == 'potions-oils':
                form = re.search(r' \((potion or oil|potion|oil)\)$', name)
                if form:
                    if form[1] == 'potion or oil':
                        row['formChoices'] = ['potion', 'oil']
                    else:
                        row['form'] = form[1]
                    name = name[:form.start()]
            if table_id == 'potions-oils':
                for qualifier in (r' \+\d+$', r' \(type\)(?: \d+)?$', r' \d+/magic$'):
                    if match := re.search(qualifier, name):
                        row['variantText'] = match[0].strip()
                        name = name[:match.start()]
                        break
            if table_id == 'wands':
                heightened = re.fullmatch(r'(.+), heightened \((\d+)(?:st|nd|rd|th)[- ]level(?: spell)?\)', name)
                if heightened:
                    name = heightened[1]
                    row['spellLevelOverride'] = int(heightened[2])
            group = re.fullmatch(r'(detect|protection from|magic circle against|dispel) (?:\(alignment\)|chaos/evil/good/law)', name, re.I)
            if group:
                spell_choices = [slug(group[1]) + '-' + a for a in ('chaos', 'evil', 'good', 'law')]
                if set(spell_choices) <= spell_ids:
                    row['spellChoices'] = spell_choices
                    continue
            normalized = slug(name)
            matches = names.get(normalized, []) or ([aliases[normalized]] if aliases.get(normalized) in spell_ids else [])
            if len(matches) == 1:
                row['spellId'] = matches[0]
            else:
                row['spellLinkReview'] = 'ambiguous-name' if matches else 'explicit-variant-link-required'
    def anchor(file, prefix):
        line, = (i for i, text in enumerate(lines(file), 1) if text.startswith(prefix))
        return source(file, line=line)

    ring_source = anchor('POTIONS RINGS AND RODS.txt', 'Protection:')
    for bonus in range(1, 6):
        row = tables['rings']['rowsById'][f'protection-{bonus}']
        key = f'magic:ring-protection-{bonus}'
        row['itemId'] = key
        items[key] = dict(id=key, kind='magic-accessory', name=f'Ring of protection +{bonus}', weightLb=0,
                          allowedSlotIds=list(ring_slots), source=ring_source,
                          itemGrants=[dict(scope='worn', modifier=dict(id=key, operation='modifier',
                                          statId='ac', amount=bonus, bonusType='deflection',
                                          stacking='highest-same-type'))])
    row = tables['wands']['rowsById']['light']
    if row.get('spellId') != 'light':
        raise ValueError('Light wand row does not resolve to the Light spell')
    key = row['itemId'] = 'magic:wand-light'
    wand_source = anchor('SCROLLS STAVES AND WANDS.txt', 'A wand is a thin baton')
    items[key] = dict(id=key, kind='magic-accessory', name='Wand of light', weightLb=0.0625, source=wand_source,
                      itemUse=dict(method='spell-trigger', spellId=row['spellId'], spellLevel=0,
                                   casterLevel=1, initialCharges=50, chargeCost=1,
                                   source=anchor('SCROLLS STAVES AND WANDS.txt', 'Activation: Wands use')))


def creation_charges(lines, source):
    """Charges a newly created wand or staff holds — distinct from found-instance counts."""
    text = lines('SCROLLS STAVES AND WANDS.txt')
    wand_line, = (i for i, row in enumerate(text, 1)
                  if re.search(r'Each wand has (\d+) charges when created', row))
    staff_line, = (i for i, row in enumerate(text, 1)
                   if re.search(r'A staff has (\d+) charges when created', row))
    wand = int(re.search(r'Each wand has (\d+) charges when created', text[wand_line - 1])[1])
    staff = int(re.search(r'A staff has (\d+) charges when created', text[staff_line - 1])[1])
    return {'wand': dict(charges=wand, source=source('SCROLLS STAVES AND WANDS.txt', line=wand_line)),
            'staff': dict(charges=staff, source=source('SCROLLS STAVES AND WANDS.txt', line=staff_line))}


def trigger_skill_rule(lines, source):
    text = lines('SKILLS.txt')
    dc_line, = (i for i, row in enumerate(text, 1) if row.startswith('Use a wand\t'))
    retry_line, = (i for i, row in enumerate(text, 1) if row.startswith('Try Again: Yes, but if you ever roll a natural 1'))
    hours = int(re.search(r'for (\d+) hours', text[retry_line - 1])[1])
    return dict(skillId='use-magic-device', dc=int(text[dc_line - 1].split('\t')[1]),
                source=source('SKILLS.txt', line=dc_line),
                failedNaturalOneLock=dict(unit='hour', amount=hours, source=source('SKILLS.txt', line=retry_line)))


def link_named_items(catalogue, spells, items, lines, source, slug, ring_slots, effects):
    """Compile sourced staff power lists and continuous skill rings."""
    tables = catalogue['tablesById']
    prose = 'POTIONS RINGS AND RODS.txt'
    for skill in ('climb', 'jump', 'swim'):
        name = {'climb': 'climbing', 'jump': 'jumping', 'swim': 'swimming'}[skill]
        for improved in (False, True):
            row_id = name + ('-improved' if improved else '')
            row = tables['rings']['rowsById'][row_id]
            heading = name.capitalize() + (', Improved' if improved else '') + ':'
            line, text = next((i, t) for i, t in enumerate(lines(prose), 1) if t.startswith(heading))
            amount = int(re.search(r'\+(\d+) competence bonus', text)[1])
            key = row['itemId'] = 'magic:ring-' + row_id
            items[key] = dict(id=key, kind='magic-accessory', name='Ring of ' + row['name'], weightLb=0,
                              allowedSlotIds=list(ring_slots), source=source(prose, line=line),
                              itemGrants=[dict(scope='worn', modifier=dict(id=key, operation='modifier',
                                  statId='skill:' + skill, amount=amount, bonusType='competence',
                                  stacking='highest-same-type'))])

    prose = 'SCROLLS STAVES AND WANDS.txt'
    text = lines(prose)
    start, end = text.index('STAFFS'), text.index('WANDS')
    staff_rows = tables['staffs']['rowsById']
    spell_names = {slug(s['name']): s['id'] for s in spells}
    aliases = {'suggestion-mass': 'mass-suggestion', 'lesser-restoration': 'restoration-lesser',
               'hideous-laughter': 'tashas-hideous-laughter', 'greater-teleport': 'teleport-greater', 'lesser-globe-of-invulnerability': 'globe-of-invulnerability-lesser'}
    spell_ids = {s['id'] for s in spells}
    current = None
    for i in range(start + 1, end):
        line = text[i]
        heading = slug(line.split(':', 1)[0]) if ':' in line and not line.startswith(' ') else None
        if heading in staff_rows:
            row = staff_rows[heading]
            key = row['itemId'] = 'magic:staff-' + heading
            current = items[key] = dict(id=key, kind='magic-accessory', name='Staff of ' + row['name'],
                                        weightLb=5, source=source(prose, line=i+1),
                                        itemUse=dict(method='spell-trigger', initialCharges=50, powersById={}))
        elif current is not None and (match := re.fullmatch(r'\s+(.+) \((\d+) charges?\)', line)):
            name, charge = match.groups()
            base, _, qualifier = name.partition(' (')
            base_id = slug(base)
            spell_id = spell_names.get(base_id) or aliases.get(base_id)
            power = dict(name=name, chargeCost=int(charge), source=source(prose, line=i+1))
            if spell_id in spell_ids:
                power['spellId'] = spell_id
                power['resolution'] = 'shared-effect' if spell_id in effects and not qualifier else 'confirmed-only'
            else:
                power['spellLinkReview'] = 'explicit-variant-link-required'
            if qualifier:
                power['qualifierText'] = qualifier.rstrip(')')
                if heighten := re.fullmatch(r'heightened to (\d+)(?:st|nd|rd|th) level', power['qualifierText']):
                    power['spellLevelOverride'] = int(heighten[1])
            powers = current['itemUse']['powersById']
            if base_id in powers:
                raise ValueError(f'Duplicate staff power: {current["id"]}/{base_id}')
            powers[base_id] = power
        elif current is not None and (cl := re.search(r'; CL (\d+)(?:st|nd|rd|th);', line)):
            current['itemUse'].update(casterLevel=int(cl[1]), source=source(prose, line=i+1))
            if int(cl[1]) < 8 or not current['itemUse']['powersById']:
                raise ValueError(f'Incomplete staff definition: {current["id"]}')
            current = None
    if current or any('itemId' not in row for row in staff_rows.values()):
        raise ValueError('Missing staff description or caster level')


def link_spell_stock(catalogue, items):
    """Create stock definitions without fabricating a crafting spell track."""
    tables = catalogue['tablesById']
    for table_id in ('wands', 'arcane-scrolls', 'divine-scrolls', 'potions-oils'):
        for row_id, row in tables[table_id]['rowsById'].items():
            spells = row.get('spellChoices', [row['spellId']] if 'spellId' in row else [])
            if 'itemId' in row or not spells:
                continue
            if table_id == 'wands':
                families, method, weight = ['wand'], 'spell-trigger', 0.0625
            elif table_id.endswith('-scrolls'):
                families, method, weight = ['scroll'], 'spell-completion', None
            else:
                families = row.get('formChoices', [row['form']] if 'form' in row else [])
                method, weight = 'consumable', 0.0625
            expanded = len(families) * len(spells) > 1
            for family in families:
                for spell_id in spells:
                    key = f'magic:{table_id}:{row_id}'
                    if expanded:
                        key += f':{family}:{spell_id}'
                        row.setdefault('itemIds', []).append(key)
                    else:
                        row['itemId'] = key
                    power = dict(method=method, spellId=spell_id, source=row['source'])
                    for field in ('spellLevel', 'casterLevel', 'spellLevelOverride'):
                        if field in row:
                            power[field] = row[field]
                    if 'variantText' in row:
                        power.update(resolution='confirmed-only', qualifierText=row['variantText'])
                    if family == 'wand':
                        power.update(initialCharges=50, chargeCost=1)
                    if family == 'scroll':
                        power['tradition'] = table_id.split('-')[0]
                    item = dict(id=key, name=row['name'], kind='magic-accessory', family=family,
                                source=row['source'], itemUse=power)
                    if weight is not None:
                        item['weightLb'] = weight
                    items[key] = item


def link_metamagic_rods(catalogue, items, lines, source, slug, metamagic):
    file = 'POTIONS RINGS AND RODS.txt'
    prose = lines(file)
    tier_line, = (i for i, text in enumerate(prose, 1) if text.startswith('Lesser and Greater Metamagic Rods:'))
    limits = dict(zip(('normal', 'lesser', 'greater'), map(int, re.findall(r'of (\d+)(?:rd|th) level', prose[tier_line - 1]))))
    for row_id, row in catalogue['tablesById']['rods']['rowsById'].items():
        if not row_id.startswith('metamagic-'):
            continue
        _, name, *tier = row['name'].split(', ')
        feat_id = slug(name) + '-spell'
        if feat_id not in metamagic:
            raise ValueError(f'Unknown rod feat: {feat_id}')
        line, text = next((i, text) for i, text in enumerate(prose, 1) if text.startswith(f'Metamagic, {name}:'))
        if 'up to three spells per day' not in text:
            raise ValueError(f'Review rod usage: {name}')
        key = row['itemId'] = 'magic:rod-' + row_id
        items[key] = dict(id=key, name='Rod of ' + row['name'], kind='magic-accessory', weightLb=5,
                          source=source(file, line=line), description=text, metamagicRod=dict(featId=feat_id, dailyUses=3,
                              maximumSpellLevel=limits[tier[0] if tier else 'normal'],
                              tierSource=source(file, line=tier_line)))


def link_reference_accessories(catalogue, items, lines, source, slug):
    """Unimplemented named items remain usable as inventory references only."""
    file = 'POTIONS RINGS AND RODS.txt'
    text = lines(file)
    for table_id, heading, end, weight in (('rings', 'RINGS', 'RODS', 0), ('rods', 'RODS', None, 5)):
        first = text.index(heading)
        last = text.index(end) if end else len(text)
        descriptions = {slug(entry.split(':', 1)[0]): source(file, line=i+1)
                        for i, entry in enumerate(text) if first < i < last and ':' in entry}
        for row_id, row in catalogue['tablesById'][table_id]['rowsById'].items():
            if 'itemId' in row:
                continue
            name = row['name'].split(' (', 1)[0].split(', ', 1)[0]
            anchor = descriptions.get(row_id) or descriptions.get(slug(name))
            key = row['itemId'] = f'magic:{table_id}:{row_id}'
            item = dict(id=key, kind='magic-accessory', name=row['name'], weightLb=weight,
                        source=anchor or row['source'], resolution='reference-only')
            if not anchor:
                item['reviewId'] = 'description-link-required'
            if row_id == 'friend-shield-pair':
                item['reviewId'] = 'linked-pair-instances-required'
            items[key] = item


def activation_timing_catalog(lines, source):
    """Shared activation defaults; spell duration remains on the spell record."""
    dose_file, spell_file = 'POTIONS RINGS AND RODS.txt', 'SCROLLS STAVES AND WANDS.txt'
    armor_file, weapon_file, wondrous_file = 'MAGICAL ARMOR.txt', 'MAGICAL WEAPONS.txt', 'WONDROUS ITEMS.txt'

    def anchor(file, prefix):
        line, = (i for i, text in enumerate(lines(file), 1) if text.startswith(prefix))
        return source(file, line=line)

    ring_activation = anchor(dose_file, "Activation: Usually, a ring")
    # The corpus states each family's action type where shown, but provocation
    # only where the sentence says so: rings "does not provoke", potions
    # "provokes", wands and staffs "doesn't provoke". The armor, shield, and
    # weapon prose states only "(a standard action)" and the scroll prose never
    # states an action type or provocation (the activated spell works exactly
    # like a normally cast spell, SCROLLS STAVES AND WANDS.txt's Determine
    # Effect, so the spell's own typed casting time governs); the corpus never
    # transcribed the Actions-in-Combat table the AoO rules point at. Unstated
    # provocation is a fail-closed None the caller confirms, never a default.
    return {
        'spell-trigger': dict(defaultAction='standard', longerTiming='use-spell-casting-time',
                              provokes=False, source=anchor(spell_file, 'Activation: Wands use'),
                              staffSource=anchor(spell_file, 'Activation: Staffs use')),
        'spell-completion': dict(actionFrom='spell-casting-time', provokes=None,
                                 provokesRequiresRuling=True,
                                 arcaneSpellFailureTraditionIds=['arcane'],
                                 source=anchor(spell_file, 'Activating a scroll spell requires'),
                                 spellRuleSource=anchor(spell_file, 'Determine Effect: A spell successfully activated')),
        'consumable': dict(defaultAction='standard', unconsciousRecipientAction='full-round',
                           completion='current-turn', provokes=True,
                           source=anchor(dose_file, 'Drinking a potion or using an oil'),
                           unconsciousSource=anchor(dose_file, 'A character can carefully administer')),
        'command-word': dict(familyPoliciesById={
            'ring': dict(defaultAction='standard', provokes=False, source=ring_activation),
            'armor': dict(defaultAction='standard', provokes=None, provokesRequiresRuling=True,
                          source=anchor(armor_file, 'Activation: Usually a character benefits from magic armor')),
            'shield': dict(defaultAction='standard', provokes=None, provokesRequiresRuling=True,
                           source=anchor(armor_file, 'Activation: Usually a character benefits from magic armor')),
            'weapon': dict(defaultAction='standard', provokes=None, provokesRequiresRuling=True,
                           source=anchor(weapon_file, 'Activation: Usually a character benefits from a magic weapon')),
            # Wondrous activation details vary from item to item, so the action
            # and provocation are caller-confirmed prose facts, never defaults.
            'wondrous': dict(defaultAction=None, provokes=None, requiresItemProse=True,
                             source=anchor(wondrous_file, 'Activation: Usually use activated')),
        }, source=ring_activation),
        'use-activated': dict(activation='works-while-used-in-its-intended-manner',
                              requiresItemProse=True, source=anchor(wondrous_file, 'Activation: Usually use activated'),
                              ringContinualSource=ring_activation,
                              rodVariationSource=anchor(dose_file, 'Activation: Details relating to rod use')),
    }


def wondrous_catalog(lines, source, slug, coins):
    """Keep market records separate from their tier appearances and runtime items."""
    tiers = ('minor', 'medium', 'major')
    parsed = catalog(lines, source, slug, coins, files=('WONDROUS ITEM TABLES.txt',),
                     table_ids={f'{tier.upper()} WONDROUS ITEMS': tier for tier in tiers}, optional_table_ids=())
    rows, tier_index, conflicts = {}, {}, []
    for tier in tiers:
        table = parsed['tablesById'][tier]
        tier_index[tier] = dict(source=table['source'], rowIds=list(table['rowsById']))
        for key, row in table['rowsById'].items():
            baseline = rows.setdefault(key, dict(name=row['name'], priceCp=row['priceCp'],
                                                  priceText=row['priceText'], sourcesByTier={}))
            baseline['sourcesByTier'][tier] = row['source']
            if baseline['priceCp'] != row['priceCp']:
                conflicts.append(dict(rowId=key, tierId=tier, priceCp=row['priceCp'], priceText=row['priceText'],
                                      source=row['source']))
    return dict(descriptionSource=source('WONDROUS ITEMS.txt'), rowsById=rows,
                tiersById=tier_index, priceConflicts=conflicts, resolution='reference-only')
