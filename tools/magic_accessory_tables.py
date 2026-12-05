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
            if table_id == 'rods':
                item['family'] = 'rod'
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
            # Rod activation "details ... vary from item to item" the same
            # way: the action and provocation are caller-confirmed from each
            # rod's own description, never defaults.
            'rod': dict(defaultAction=None, provokes=None, requiresItemProse=True,
                        source=anchor(dose_file, 'Activation: Details relating to rod use')),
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


def link_ring_powers(items, lines, source, ring_slots):
    """Type the ring powers the engine vocabulary supports (audit gap 5).

    POTIONS RINGS AND RODS.txt's ring activation paragraph states the family
    baseline: "a command word (a standard action that does not provoke
    attacks of opportunity) or it works continually." On-command rings whose
    prose states no daily cap activate through the at-will timed-power
    transaction; continual powers ride itemGrants. Spell-equivalent powers
    apply the compared spell's typed effects at the ring's own caster level,
    so each activation's cap is that spell's duration cap at the ring's CL.
    Payload grants (energy resistance, movement freedom, mind shielding)
    carry structured shapes for typed consumers without inventing sheet
    mechanics. The rest of the rings stay reference-only with recorded
    family needs; UNTYPED-ENTRIES.md remains the adjudication list.
    """
    file = 'POTIONS RINGS AND RODS.txt'
    text = lines(file)

    def entry(name):
        """The heading line number and a prose window (the entry spans the
        heading line plus the following construction line)."""
        prefix = name + ':'
        line, = (i for i, row in enumerate(text, 1) if row.startswith(prefix))
        window = ' '.join(text[line - 1:line + 3])
        return line, window

    def typed(key, name, *phrases):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ring already typed: {key}')
        line, window = entry(name)
        for phrase in phrases:
            if phrase not in window:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        return item, line

    # Chameleon power: a free-action +10 competence bonus on Hide checks plus
    # an at-will disguise self as a standard action. The grant reads the
    # bonus; the timed power applies the typed disguise-self effects at the
    # ring's CL 3rd (10 minutes per level, 30 minutes maximum per use).
    item, line = typed('magic:rings:chameleon-power', 'Chameleon Power',
                       'gain the ability to magically blend in with the surroundings',
                       '+10 competence bonus on her Hide checks',
                       'utilize the spell disguise self as often as she wants', 'CL 3rd')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='modifier', statId='skill:hide',
                                    amount=10, bonusType='competence',
                                    stacking='highest-same-type',
                                    id='magic:rings:chameleon-power:skill:hide')))
    item['timedPower'] = dict(spellId='disguise-self', action='standard', atWill=True,
                              unit='minute', maxDurationPerUse=30,
                              source=source(file, line=line))
    item['timedPowerNote'] = ('The Hide bonus is gained as a free action per the prose; the '
                              'sheet applies it while worn, with the toggle caller-adjudicated.')

    # Water walking: continual spell equivalence, so an adaptation payload
    # grant (the pearl-of-the-sirines family) rather than a transaction.
    item, line = typed('magic:rings:water-walking', 'Water Walking',
                       'allows the wearer to continually utilize the effects of the spell water walk',
                       'CL 9th')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='adaptation', waterSurfaceTravel=True,
                                    spellLikeComparableTo='water-walk',
                                    id='magic:rings:water-walking:surface')))

    # Energy resistance: continual damage subtraction at 10/20/30 for one
    # creator-chosen type; the sheet has no energy-resistance grant consumer,
    # so the grant is a structured payload for the damage adjudicator.
    item = items['magic:rings:energy-resistance-minor']
    if item.get('resolution') != 'reference-only':
        raise ValueError('Ring already typed: energy resistance')
    line, window = entry('Energy Resistance')
    for phrase in ('subtract the ring’s resistance value from the damage dealt',
                   'A minor ring of energy resistance grants 10 points of resistance',
                   'A major ring of energy resistance grants 20 points of resistance',
                   'A greater ring of energy resistance grants 30 points of resistance'):
        if phrase not in window:
            raise ValueError(f'energy resistance source changed: missing {phrase!r}')
    for suffix, amount in (('minor', 10), ('major', 20), ('greater', 30)):
        key = 'magic:rings:energy-resistance-' + suffix
        item = items[key]
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        item.setdefault('itemGrants', []).append(dict(
            scope='worn', modifier=dict(operation='energy-resistance', amount=amount,
                                        energyTypes=['acid', 'cold', 'electricity', 'fire', 'sonic'],
                                        energyTypeChosenByCreator=True,
                                        note='chosen by the creator; determine randomly if found '
                                             'as part of a treasure hoard',
                                        id=key + ':resistance')))
        item['source'] = source(file, line=line)

    # Freedom of movement: continual spell equivalence as a payload grant;
    # the movement-freedom operation matches the typed spell's operation.
    item, line = typed('magic:rings:freedom-of-movement', 'Freedom of Movement',
                       'allows the wearer to act as if continually under the effect of a '
                       'freedom of movement spell', 'CL 7th')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='movement-freedom', continuous=True,
                                    spellLikeComparableTo='freedom-of-movement',
                                    id='magic:rings:freedom-of-movement:continual')))

    # Mind shielding: continual immunity to the three discernment families.
    # The effect tags mirror the typed divination operations where they exist
    # (thought-detection, discern-lies) and propose the alignment tag; the
    # spell-blocking path activates once divination effects carry them.
    item, line = typed('magic:rings:mind-shielding', 'Mind Shielding',
                       'continually immune to detect thoughts, discern lies, and any attempt '
                       'to magically discern her alignment', 'CL 3rd')
    for tag in ('thought-detection', 'lie-detection', 'alignment-detection'):
        item.setdefault('itemGrants', []).append(dict(
            scope='worn', modifier=dict(operation='immunity', effectTag=tag,
                                        id='magic:rings:mind-shielding:' + tag)))

    # At-will command rings: on command, no daily cap; each activation's cap
    # is the compared spell's duration cap at the ring's stated caster level.
    for key, name, spell_id, unit, cap, cl, guard in (
            ('magic:rings:animal-friendship', 'Animal Friendship', 'charm-animal',
             'hour', 3, 'CL 3rd',
             'affects an animal as if the wearer had cast charm animal'),
            ('magic:rings:blinking', 'Blinking', 'blink', 'round', 7, 'CL 7th',
             'makes the wearer blink, as with the blink spell'),
            ('magic:rings:invisibility', 'Invisibility', 'invisibility',
             'minute', 3, 'CL 3rd',
             'benefit from invisibility, as the spell'),
            ('magic:rings:telekinesis', 'Telekinesis', 'telekinesis',
             'round', 9, 'CL 9th',
             'use the spell telekinesis on command')):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ring already typed: {key}')
        line, window = entry(name)
        if guard not in window or cl not in window:
            raise ValueError(f'{key} source changed: guard {guard!r} / {cl} missing')
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        item['timedPower'] = dict(spellId=spell_id, action='standard', atWill=True,
                                  unit=unit, maxDurationPerUse=cap,
                                  source=source(file, line=line))

    # Spell turning: three per day on command; the fixed nine spell levels
    # override the compared spell's 1d4+6 roll via spellLevelOverride, and
    # the duration cap is the spell's 10 minutes per level at CL 13th.
    item = items['magic:rings:spell-turning']
    if item.get('resolution') != 'reference-only':
        raise ValueError('Ring already typed: magic:rings:spell-turning')
    line, window = entry('Spell Turning')
    for phrase in ('Up to three times per day on command',
                   'automatically reflects the next nine levels of spells cast at the wearer',
                   'exactly as if spell turning had been cast upon the wearer', 'CL 13th'):
        if phrase not in window:
            raise ValueError(f'magic:rings:spell-turning source changed: missing {phrase!r}')
    item['resolution'] = 'supported-workflow'
    item['allowedSlotIds'] = list(ring_slots)
    item['weightLb'] = 0
    item['timedPower'] = dict(spellId='spell-turning', action='standard', usesPerDay=3,
                              unit='minute', maxDurationPerUse=130, spellLevelOverride=9,
                              source=source(file, line=line))


def link_rod_powers(items, lines, source):
    """Type the rod powers the engine vocabulary supports (audit gap 5).

    Rods activate under the transcribed 'rod' family policy ("details ...
    vary from item to item"), so each activation's action and provocation
    are caller-confirmed prose facts via the command-word transaction, and
    the world effect resolves caller-side from the payload exactly like the
    circlet blastProfile and hurl_bead precedents. Seven rods type:
    splendor and alertness carry possessed grants, enemy detection, metal
    and mineral detection, the immovable rod's anchor toggle, the wonder
    table, and thunder-and-lightning's four daily powers ride
    commandWordPowers payloads with verbatim prose guards. Week-window
    powers (splendor's palatial tent, the thunder-and-lightning combo) stay
    unwired pending the recorded week-window decision. The other eleven
    rods stay reference-only with recorded family needs; UNTYPED-ENTRIES.md
    remains the adjudication list.
    """
    file = 'POTIONS RINGS AND RODS.txt'
    text = lines(file)

    def window(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(text, 1) if row.startswith(prefix))
        return line, ' '.join(text[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Rod already typed: {key}')
        line, prose = window(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['resolution'] = 'supported-workflow'
        item['family'] = 'rod'
        return item, line, prose

    def power(power_id, action, *, daily=None, weekly=None, **payload):
        return dict(id=power_id, action=action, dailyLimit=daily, weeklyLimit=weekly,
                    activation='command-word', payload=payload)

    # Splendor: the +4 Charisma enhancement applies for as long as the rod
    # is held or carried (possessed grant); the daily garb power and the
    # once-per-week palatial tent (week-window pending) stay unwired.
    item, line, prose = typed('magic:rods:splendor', 'Splendor',
                              'gains a +4 enhancement bonus to her Charisma score for as long '
                              'as she holds or carries the item', 'CL 12th',
                              'creates a palatial tent', '60 feet across', span=8)
    item.setdefault('itemGrants', []).append(dict(
        scope='possessed', modifier=dict(operation='modifier', statId='ability:cha',
                                         amount=4, bonusType='enhancement',
                                         stacking='highest-same-type',
                                         id='magic:rods:splendor:ability:cha')))
    # The tent runs on the resolved rolling week window (one use, freed
    # again once seven consecutive days have passed); the garb stays
    # unwired on the creation transaction, not the window.
    item['unwiredAbilityText'] = ('Once per day the rod creates noble garb worth 1d4+6 x 1,000 '
                                  'gp that lasts 12 hours (and vanishes if sold, given away, '
                                  'used as a component, or taken) — a creation transaction '
                                  'the engine does not yet own.')
    item['commandWordPowers'] = [
        power('noble-garb', 'standard', daily=1, comparableTo='major-creation',
              fabricValue=dict(roll='1d4+6 x 1,000 gp', minGp=7000, maxGp=10000, fabricGp=1000,
                               fursGp=5000, gemTrim=dict(maxGems=20, maxGpEach=200)),
              lasts=dict(unit='hour', amount=12), creationResolution='caller-adjudicated',
              unwiredCreation=True),
        power('palatial-tent', 'standard', weekly=1, comparableTo='major-creation',
              pavilion=dict(shape='silk pavilion 60 feet across',
                            furnishings='temporary furnishings and food suitable to the '
                                        'splendor of the pavilion, sufficient to entertain '
                                        'as many as one hundred persons'),
              lasts=dict(unit='day', amount=1),
              vanishesWith=dict(includesItemsTakenOutOfTheTent=True,
                                endOfDuration=True))]

    # Alertness: the +1 insight initiative bonus rides on possession; the
    # eight held detection powers, the planted prayer-alertness, and the
    # planted animate objects are command-word powers.
    item, line, prose = typed('magic:rods:alertness', 'Alertness',
                              '+1 insight bonus on initiative checks',
                              'Each different use is a standard action', 'CL 11th', span=8)
    item.setdefault('itemGrants', []).append(dict(
        scope='possessed', modifier=dict(operation='modifier', statId='initiative',
                                         amount=1, bonusType='insight',
                                         stacking='highest-same-type',
                                         id='magic:rods:alertness:initiative')))
    item['commandWordPowers'] = [
        power('held-detection', 'standard',
              choices=['detect-evil', 'detect-good', 'detect-chaos', 'detect-law',
                       'detect-magic', 'discern-lies', 'light', 'see-invisibility'],
              comparableTo='typed-spell-powers', note='each different use is a standard action'),
        power('planted-alertness', 'standard', daily=1,
              senses=dict(hostileIntentRadiusFt=120, targeting='possessor'),
              comparableTo='prayer', prayerRadiusFt=20, alertDuration=dict(unit='minute',
              amount=10), recipientIds='friendly-creatures-in-radius'),
        power('planted-animate', 'standard', daily=1,
              comparableTo='animate-objects', maxObjects=11, objectSize='Small',
              arrangement='perimeter of a 5-ft.-radius circle centered on the rod',
              durationRounds=11)]

    # Enemy detection: a 3/day sweep with a 10-minute window per use.
    item, line, prose = typed('magic:rods:enemy-detection', 'Enemy Detection',
                              'points in the direction of any creature or creatures hostile '
                              'to the bearer', 'Detection range is 60 feet',
                              'The rod can be used three times each day, each use lasting up '
                              'to 10 minutes', 'Activating the rod is a standard action',
                              span=4)
    item['commandWordPowers'] = [power(
        'enemy-sweep', 'standard', daily=3, rangeFt=60, directionOnly=True,
        detectsThrough=['invisibility', 'etherealness', 'hiding', 'disguise'],
        fullRoundPinpoint=dict(nearestEnemyLocation=True, enemiesInRangeCount=True),
        useDurationCap=dict(unit='minute', amount=10))]

    # Metal and mineral detection: unlimited full-round operations.
    item, line, prose = typed('magic:rods:metal-and-mineral-detection',
                              'Metal and Mineral Detection',
                              'points to the largest mass of metal within 30 feet',
                              'Each operation requires a full-round action', span=4)
    item['commandWordPowers'] = [power(
        'metal-sweep', 'full-round', rangeFt=30, largestMassFirst=True,
        specificTargeting=dict(concentrateOnOneMetalOrMineral=True,
                               approximateQuantityKnown=True))]

    # Immovable rod: the button is a move-action toggle; staying put defies
    # gravity up to 8,000 pounds, DC 30 Strength to shove 10 feet.
    item, line, prose = typed('magic:rods:immovable', 'Immovable Rod',
                              'the rod does not move from where it is, even if staying in '
                              'place defies gravity',
                              'An immovable rod can support up to 8,000 pounds before falling '
                              'to the ground',
                              'it must make a DC 30 Strength check to move the rod up to 10 '
                              'feet in a single round', span=4)
    item['commandWordPowers'] = [power(
        'anchor-toggle', 'move', toggle=True, immovableWhileActive=True,
        supportsLbMax=8000, pushStrengthCheck=dict(dc=30, movesFtMax=10, per='round'),
        note='several rods can make a ladder (only two are needed)')]

    # Wonder: the activation is a standard action and the full 22-row effect
    # table transcribes verbatim; the caller rolls and adjudicates.
    item, line, prose = typed('magic:rods:wonder', 'Wonder',
                              'randomly generates any number of weird effects each time it '
                              'is used', 'Activating the rod is a standard action', span=8)
    start = next(i for i, row in enumerate(text, 1)
                 if row.startswith('Wondrous Effect')
                 and i > next(j for j, r in enumerate(text, 1)
                              if r.startswith('Wonder:')))
    end = next(i for i, row in enumerate(text, 1) if row.startswith('Moderate enchantment')
               and i > start)
    # start/end are 1-based line numbers; slice 0-based so the rows run
    # from the line after the header to the line before construction.
    table_rows = [row.strip() for row in text[start:end - 1] if row.strip()]
    if len(table_rows) != 22:
        raise ValueError(f'Wonder table row count changed: {len(table_rows)}')
    item['commandWordPowers'] = [power(
        'wondrous-effect', 'standard', effectTable=table_rows,
        tableRows=len(table_rows), effectResolution='caller-adjudicated-random')]

    # Thunder and lightning: the rod form is a +2 light mace (weapon-form
    # relation stays unwired); the four daily powers ride payloads with the
    # exact transcribed numbers, and the once-per-week combo stays unwired
    # pending the week-window decision.
    item, line, prose = typed('magic:rods:thunder-and-lightning',
                              'Thunder and Lightning',
                              'this rod has the properties of a +2 light mace',
                              'Once per day, the rod can strike as a +3 light mace',
                              'Fortitude DC 16 negates', 'Activating this power counts as a '
                              'free action',
                              'an extra 2d6 points of electricity damage',
                              'just as a shout spell (Fortitude DC 16 partial, 2d6 points of '
                              'sonic damage, target deafened for 2d6 rounds)',
                              'a 5-foot-wide lightning bolt (9d6 points of electricity '
                              'damage, Reflex DC 16 half ) to a range of 200 feet',
                              'Once per week as a standard action',
                              'The thunderclap affects all within 10 feet of the bolt',
                              'count rolls of 1 or 2 as rolls of 3, for a range of 27 to 54 '
                              'points',
                              'A single DC 16 Reflex save applies for both effects', span=16)
    # The weekly combo runs on the resolved rolling week window; the rod
    # form relation stays unwired.
    item['unwiredAbilityText'] = ('The rod form is a +2 light mace, pending the '
                                  'weapon-form relation.')
    item['commandWordPowers'] = [
        power('thunder-strike', 'free', daily=1, strikeAs='+3 light mace',
              stun=dict(fortDc=16, mode='negates'), activationWindow=dict(unit='round',
              amount=1, rider='works if the wielder strikes an opponent within 1 round')),
        power('lightning-spark', 'free', daily=1, extraDamage=dict(dice='2d6',
              damageType='electricity'),
              evenWithoutNormalHit=dict(meleeTouchAttackRule=True),
              activationWindow=dict(unit='round', amount=1, rider='works if he strikes an '
              'opponent within 1 round')),
        power('thunderclap', 'standard', daily=1, comparableTo='shout',
              fort=dict(dc=16, mode='partial'), damage=dict(dice='2d6',
              damageType='sonic'), deafened=dict(unit='round', dice='2d6')),
        power('lightning-stroke', 'standard', daily=1, damage=dict(dice='9d6',
              damageType='electricity'), reflex=dict(dc=16, mode='half'),
              rangeFt=200, lineFtWide=5),
        power('thunder-and-lightning', 'standard', weekly=1,
              combined=dict(thunderclap=dict(damage=dict(dice='2d6', damageType='sonic'),
                                             affectsAllWithin=dict(ofTheBolt=True, ft=10)),
                            lightningStroke=dict(damage=dict(dice='9d6',
                                                             damageType='electricity',
                                                             minPerDie=3,
                                                             note='count rolls of 1 or 2 as '
                                                                  'rolls of 3 (27-54 points)')),
                            singleSave=dict(reflex=dict(dc=16, mode='half'),
                                            appliesTo='both effects')))]
