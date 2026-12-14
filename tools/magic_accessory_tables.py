"""Source rows for accessory pricing and scroll-generation references."""
import re

if __package__:
    from .magic_item_prices import split_price_footnote
else:
    from magic_item_prices import split_price_footnote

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
            if value in ('Market Price', 'Number of Spells', 'Spell\'s Caster Level1'):
                continue
            row = dict(name=name, source=anchor)
            row_id = slug(name)
            if key == 'scroll-count':
                row['countDice'] = re.fullmatch(r'(\d+d\d+) spells', value)[1]
            elif key == 'scroll-levels':
                row.update(spellLevel=int(re.fullmatch(r'(\d+)(?:st|nd|rd|th)?', name)[1]), casterLevel=int(re.fullmatch(r'(\d+)(?:st|nd|rd|th)', value)[1]))
            else:
                price, footnote = split_price_footnote(value)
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


def _link_meld_ring(catalogue, spells, items, lines, source, ring_slots):
    """Campaign adaptation: the treasure ring is not the earth command ring."""
    spell_id = 'meld-into-stone'
    spell, = (s for s in spells if s['id'] == spell_id)
    row = catalogue['tablesById']['rings']['rowsById'][spell_id]
    key = row['itemId'] = 'magic:rings:' + spell_id
    anchor = source(spell['file'], line=lines(spell['file']).index(spell['name']) + 1)
    policy = catalogue['activationTimingByMethodId']['command-word']['familyPoliciesById']['ring']
    # Use the minimum cleric/druid CL for the adaptation, not the CL of the
    # elemental command ring. The time scale comes from the spell itself.
    caster_level = 5
    timing = spell['timing']['duration']
    cap = timing['perCasterLevel'] * caster_level
    text = spell['longDescription']
    for phrase, replacement in (
            ('Meld into stone enables you', 'While wearing this ring, you can speak its command word'),
            ('When the casting is complete', 'When you activate the ring'),
            ('the spell fails and is wasted', 'the activation fails and is wasted'),
            ("the spell's duration expires or the effect is dispelled", "the ring's effect expires or is dispelled")):
        if phrase not in text:
            raise ValueError(f'Meld into Stone spell text changed: {phrase}')
        text = text.replace(phrase, replacement, 1)
    items[key] = dict(id=key, name='Ring of ' + spell['name'], kind='magic-accessory',
                      resolution='supported-workflow', allowedSlotIds=list(ring_slots), weightLb=0,
                      source=anchor, casterLevel=caster_level,
                      description=(f'You can activate this ring at will as a {policy["defaultAction"]} '
                                   f'action. Each use lasts up to {cap} {timing["unit"]}s.\n\n' + text),
                      timedPower=dict(spellId=spell_id, action=policy['defaultAction'], atWill=True,
                                      unit=timing['unit'], maxDurationPerUse=cap, source=anchor))


def link_named_items(catalogue, spells, items, lines, source, slug, ring_slots, effects):
    """Compile staff power lists and named rings."""
    _link_meld_ring(catalogue, spells, items, lines, source, ring_slots)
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
    actions_file = 'ACTIONS IN COMBAT.txt'

    def anchor(file, prefix):
        line, = (i for i, text in enumerate(lines(file), 1) if text.startswith(prefix))
        return source(file, line=line)

    ring_activation = anchor(dose_file, "Activation: Usually, a ring")
    # 2026-12-07 corpus ruling: Table: Actions in Combat is transcribed
    # (ACTIONS IN COMBAT.txt), so provocation is no longer caller-confirmed
    # where the table speaks. Reading a scroll provokes (the table's "Read a
    # scroll" row; the Spell Completion Items prose: the activation "is the
    # equivalent of casting a spell... provokes attacks of opportunity", with
    # the on-the-defensive option at Concentration DC 15 + spell level).
    # Command-word, spell-trigger, and use-activated activation never
    # provokes: "Spell Trigger, Command Word, or Use-Activated Items: ... does
    # not provoke attacks of opportunity", backed by the table row
    # "Activate a magic item other than a potion or oil — No". Potions keep
    # their own prose anchor ("provokes"); the armor, shield, and weapon
    # prose's "(a standard action)" remains the action anchor, now completed
    # by the table's provocation column. Wondrous and rod command-word
    # activation details still vary from item to item, so each item's prose
    # still confirms the action; provocation itself is the table's.
    return {
        'spell-trigger': dict(defaultAction='standard', longerTiming='use-spell-casting-time',
                              provokes=False, source=anchor(spell_file, 'Activation: Wands use'),
                              staffSource=anchor(spell_file, 'Activation: Staffs use')),
        'spell-completion': dict(actionFrom='spell-casting-time', provokes=True,
                                 provocationSource=anchor(actions_file, 'Read a scroll'),
                                 defensiveActivationSource=anchor(actions_file, 'Spell Completion Items:'),
                                 arcaneSpellFailureTraditionIds=['arcane'],
                                 source=anchor(spell_file, 'Activating a scroll spell requires'),
                                 spellRuleSource=anchor(spell_file, 'Determine Effect: A spell successfully activated')),
        'consumable': dict(defaultAction='standard', unconsciousRecipientAction='full-round',
                           completion='current-turn', provokes=True,
                           source=anchor(dose_file, 'Drinking a potion or using an oil'),
                           unconsciousSource=anchor(dose_file, 'A character can carefully administer')),
        'command-word': dict(familyPoliciesById={
            'ring': dict(defaultAction='standard', provokes=False, source=ring_activation),
            'armor': dict(defaultAction='standard', provokes=False,
                          provocationSource=anchor(actions_file, 'Spell Trigger, Command Word, or Use-Activated Items:'),
                          source=anchor(armor_file, 'Activation: Usually a character benefits from magic armor')),
            'shield': dict(defaultAction='standard', provokes=False,
                           provocationSource=anchor(actions_file, 'Spell Trigger, Command Word, or Use-Activated Items:'),
                           source=anchor(armor_file, 'Activation: Usually a character benefits from magic armor')),
            'weapon': dict(defaultAction='standard', provokes=False,
                           provocationSource=anchor(actions_file, 'Spell Trigger, Command Word, or Use-Activated Items:'),
                           source=anchor(weapon_file, 'Activation: Usually a character benefits from a magic weapon')),
            # Wondrous activation details vary from item to item, so the action
            # is still a caller-confirmed prose fact; provocation is the
            # Actions-in-Combat table's (command word never provokes).
            'wondrous': dict(defaultAction=None, provokes=False,
                             provocationSource=anchor(actions_file, 'Spell Trigger, Command Word, or Use-Activated Items:'),
                             requiresItemProse=True,
                             source=anchor(wondrous_file, 'Activation: Usually use activated')),
            # Rod activation "details ... vary from item to item" the same
            # way: the action is caller-confirmed from each rod's own
            # description, and provocation is the table's.
            'rod': dict(defaultAction=None, provokes=False,
                        provocationSource=anchor(actions_file, 'Spell Trigger, Command Word, or Use-Activated Items:'),
                        requiresItemProse=True,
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


def link_ring_powers(items, lines, source, ring_slots, effects=None):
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
    mechanics. The 2026-12-06 remainder batch types sixteen more rings on the
    same family baseline: payload grants (counterspell store, evasion,
    auto-feather-fall, force shield, pair shield-other, regeneration,
    sustenance, wizardry slot doubling) and engine-native command-word rows
    (djinni calling, the ram's charged blow and door mode, the six shooting-
    stars powers, three wishes via uses-ever, x-ray vision). The rest stay
    reference-only with recorded family needs (the four elemental-command
    compositions); the three spell-storing rings type on the shared
    store/expend machine (tools/spell_storing.py). UNTYPED-ENTRIES.md
    remains the adjudication list.
    """
    file = 'POTIONS RINGS AND RODS.txt'
    text = lines(file)

    def entry(name, span=3):
        """The heading line number and a prose window (the entry spans the
        heading line plus the following construction line by default; long
        entries widen the window with span)."""
        prefix = name + ':'
        line, = (i for i, row in enumerate(text, 1) if row.startswith(prefix))
        window = ' '.join(text[line - 1:line + span])
        return line, window

    def typed(key, name, *phrases, span=3):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ring already typed: {key}')
        line, window = entry(name, span=span)
        for phrase in phrases:
            if phrase not in window:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        return item, line

    def ring_power(power_id, action, *, daily=None, weekly=None, charge_pool=None,
                   charge_cost=None, uses_ever=None, **payload):
        row = dict(id=power_id, action=action, provokes=False, dailyLimit=daily,
                   weeklyLimit=weekly, activation='command-word')
        if charge_pool is not None:
            row['chargePool'] = charge_pool
        if charge_cost is not None:
            row['chargeCost'] = charge_cost
        if uses_ever is not None:
            row['usesEver'] = uses_ever
        row['payload'] = payload
        return row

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
    for phrase in ('subtract the ring\'s resistance value from the damage dealt',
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

    # ---- 2026-12-06 remainder batch: sixteen rings on the family baseline ----

    # Counterspells: one spell of 1st-6th goes in and never comes out; when
    # that spell is cast upon the wearer it is countered with no action and
    # no knowledge on the wearer's part. Payload grant (the store/expend
    # machine stays unwired — see the spell-storing family).
    item, line = typed('magic:rings:counterspells', 'Counterspells',
                       'a single spell of 1st through 6th level to be cast into it',
                       'that spell cannot be cast out of the ring again',
                       'the spell is immediately countered',
                       'requiring no action (or even knowledge) on the wearer\'s part')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='counterspell-store',
                                    storedSpellLevelMin=1, storedSpellLevelMax=6,
                                    castOut=False,
                                    trigger='the stored spell is cast upon the wearer',
                                    countersAction='none — immediate, no knowledge required',
                                    oncePerStoredSpell=True,
                                    id='magic:rings:counterspells:store')))
    item['source'] = source(file, line=line)

    # Djinni calling: rubbing the ring is a standard action; the specific
    # djinni gates in on the next round and serves at most 1 hour per day.
    item, line = typed('magic:rings:djinni-calling', 'Djinni Calling',
                       'special gate by means of which a specific djinni can be called '
                       'from the Elemental Plane of Air',
                       'When the ring is rubbed (a standard action)',
                       'the djinni appears on the next round',
                       'never for more than 1 hour per day',
                       'the ring becomes nonmagical and worthless')
    item['commandWordPowers'] = [ring_power(
        'djinni-call', 'standard',
        gatesSpecificDjinni=True, djinniArrivesOn='next-round',
        serviceMax=dict(amount=1, unit='hour', per='day'),
        ringDiesIfDjinniKilled=True)]
    item['source'] = source(file, line=line)

    # Evasion: continual — reflex saves for half damage succeed for no damage.
    item, line = typed('magic:rings:evasion', 'Evasion',
                       'continually grants the wearer the ability to avoid damage as if '
                       'she had evasion',
                       'a successful save results in no damage')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='evasion', continuous=True,
                                    appliesTo='reflex saves for half damage',
                                    successfulSave='no damage instead of half',
                                    id='magic:rings:evasion:evasion')))
    item['source'] = source(file, line=line)

    # Feather falling: the feather fall equivalence fires itself — no action.
    item, line = typed('magic:rings:feather-falling', 'Feather Falling',
                       'acts exactly like a feather fall spell, activated immediately if '
                       'the wearer falls more than 5 feet')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='feather-fall',
                                    spellLikeComparableTo='feather-fall',
                                    trigger='the wearer falls more than 5 feet',
                                    activation='automatic — no action',
                                    id='magic:rings:feather-falling:auto')))
    item['source'] = source(file, line=line)

    # Force shield: a free-action-toggleable wall-of-force heavy shield:
    # +2 shield AC with no armor check penalty or arcane spell failure.
    item, line = typed('magic:rings:force-shield', 'Force Shield',
                       'shield-sized (and shield-shaped) wall of force',
                       'as if it were a heavy shield (+2 AC)',
                       'no armor check penalty or arcane spell failure chance')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='shield-ac', amount=2, bonusType='shield',
                                    toggle=dict(action='free'),
                                    armorCheckPenalty=0,
                                    arcaneSpellFailureChance='none',
                                    form='shield-sized wall of force wielded as a heavy shield',
                                    id='magic:rings:force-shield:wall')))
    item['source'] = source(file, line=line)

    # Friend shield (pair): either wearer commands shield other at the mated
    # wearer with no range limitation; the family baseline supplies the
    # standard action (the prose states none). A lone ring is useless.
    item, line = typed('magic:rings:friend-shield-pair', 'Friend Shield',
                       'always come in pairs',
                       'cast a shield other spell with the wearer of the mated ring as '
                       'the recipient',
                       'no range limitation')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='spell-like', spellId='shield-other',
                                    activation=dict(action='standard', familyBaseline=True),
                                    target='the wearer of the mated ring',
                                    rangeLimit='none between the pair',
                                    pairOnly=True, mateless='useless',
                                    id='magic:rings:friend-shield-pair:shield-other')))
    item['source'] = source(file, line=line)

    # Ram: a charged force blow (1/2/3 charges → 1d6/2d6/3d6, ranged 50 ft,
    # bull rush at Strength 25 Large with +1/+2 for 2/3 charges) and a door
    # mode (Strength 25/27/29). The 50-charge pool depletes to nonmagical;
    # the caller passes the per-use charge cost (chargeCost default 1).
    item, line = typed('magic:rings:ram', 'Ram',
                       '1d6 points of damage if 1 charge is expended',
                       'The ram gains a +1 bonus on the bull rush attempt if 2 charges '
                       'are expended',
                       'as if it were a character with Strength 25',
                       'A newly created ring has 50 charges',
                       'the ring becomes a nonmagical item', span=10)
    item['commandWordPowers'] = [
        ring_power('ram-blow', 'standard',
                   charge_pool=dict(total=50, depletesToNonmagical=True), charge_cost=1,
                   rangedAttack=dict(maxRangeFt=50, noPenaltiesForDistance=True,
                                     damageByChargeCost={'1': '1d6', '2': '2d6', '3': '3d6'},
                                     bullRush=dict(strengthScore=25, size='Large',
                                                   bonusByChargeCost={'2': 1, '3': 2},
                                                   withinFt=30))),
        ring_power('ram-doors', 'standard',
                   charge_pool=dict(total=50, depletesToNonmagical=True), charge_cost=1,
                   doorOpening=dict(strengthScoreByChargeCost={'1': 25, '2': 27, '3': 29}))]
    item['source'] = source(file, line=line)

    # Regeneration: continual fast healing and limb regrowth as the spell.
    item, line = typed('magic:rings:regeneration', 'Regeneration',
                       'heal 1 point of damage per level every hour rather than every day',
                       '1 point of damage per level every 5 minutes',
                       'the ring regenerates it as the spell')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='regeneration',
                                    hpPerLevel=dict(amount=1, per='hour'),
                                    healSkillAided=False,
                                    nonlethalPerLevel=dict(amount=1, per='5-minutes'),
                                    limbRegrowth='as the regenerate spell',
                                    damageTakenWhileWornOnly=True,
                                    id='magic:rings:regeneration:continual')))
    item['source'] = source(file, line=line)

    # Shooting stars: six powers across the two modes. The per-day powers
    # ride the engine's daily limiter; the per-hour/night/week cadences are
    # recorded payloads (the caller enforces until a cadence machine lands).
    item, line = typed('magic:rings:shooting-stars', 'Shooting Stars',
                       'Dancing lights (once per hour)',
                       'Light (twice per night)',
                       'Ball lightning (special, once per night)',
                       'Shooting stars (special, three per week)',
                       'Faerie fire (twice per day)',
                       'Spark shower (special, once per day)',
                       'take 2d8 points of damage each if not wearing metal armor',
                       'Those wearing metal armor and/or carrying a metal weapon take '
                       '4d8 points of damage', span=28)
    item['commandWordPowers'] = [
        ring_power('dancing-lights', 'standard', cadence=dict(amount=1, per='hour'),
                   spellEffect=dict(spellId='dancing-lights')),
        ring_power('light', 'standard', daily=2, spellEffect=dict(spellId='light')),
        ring_power('ball-lightning', 'standard', cadence=dict(amount=1, per='night'),
                   rangedAttack=dict(maxRangeFt=120,
                                     ballsChoice='1 to 4, wearer\'s choice',
                                     damagePerBall={'4': '1d6', '3': '2d6', '2': '3d6',
                                                    '1': '4d6'})),
        ring_power('shooting-stars', 'standard', cadence=dict(amount=3, per='week'),
                   volley=dict(stars=3, impactDamage=12,
                               fireSpread=dict(radiusFt=5, damage=24, reflexDc=13))),
        ring_power('faerie-fire', 'standard', daily=2,
                   spellEffect=dict(spellId='faerie-fire')),
        ring_power('spark-shower', 'standard', daily=1,
                   arc=dict(lengthFt=20, widthFt=10, damageNonmetal='2d8',
                            damageMetal='4d8'))]
    item['source'] = source(file, line=line)

    # Sustenance: continual nourishment; 2 hours of sleep serves as 8 after
    # the week-long attunement, which breaks if the ring comes off.
    item, line = typed('magic:rings:sustenance', 'Sustenance',
                       'continually provides its wearer with life-sustaining nourishment',
                       'needs only sleep 2 hours per day',
                       'worn for a full week before it begins to work')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='nourishment', lifeSustaining=True,
                                    sleepHoursForFullRest=2, fullRestHoursEquivalent=8,
                                    attunement=dict(days=7, breaksIfRemoved=True),
                                    id='magic:rings:sustenance:continual')))
    item['source'] = source(file, line=line)

    # Three wishes: three rubies, each storing one wish; the engine's
    # uses-ever limiter empties the ring to nonmagical at the third use.
    item, line = typed('magic:rings:three-wishes', 'Three Wishes',
                       'set with three rubies',
                       'Each ruby stores a wish spell',
                       'that ruby disappears',
                       'the ring becomes a nonmagical item')
    item['commandWordPowers'] = [ring_power(
        'wish', 'standard', uses_ever=3,
        spellEffect=dict(spellId='wish', rubyVanishesPerUse=True),
        note='a randomly generated ring holds 1d3 rubies')]
    item['source'] = source(file, line=line)

    # Wizardry I-IV: the wearer's arcane spells per day for one level double;
    # bonus spells from high scores or specialization are not doubled.
    for key, level, guard in (
            ('magic:rings:wizardry-i', 1, 'A ring of wizardry I doubles 1st-level spells'),
            ('magic:rings:wizardry-ii', 2, 'a ring of wizardry II doubles 2nd-level spells'),
            ('magic:rings:wizardry-iii', 3, 'a ring of wizardry III doubles 3rd-level spells'),
            ('magic:rings:wizardry-iv', 4,
             'and a ring of wizardry IV doubles 4th-level spells')):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ring already typed: {key}')
        line, window = entry('Wizardry')
        if guard not in window:
            raise ValueError(f'{key} source changed: missing {guard!r}')
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        item['source'] = source(file, line=line)
        item.setdefault('itemGrants', []).append(dict(
            scope='worn', modifier=dict(operation='spell-slots-doubling',
                                        arcaneSpellLevelDoubled=level,
                                        bonusSpellsNotDoubled=True,
                                        id=key + f':level-{level}')))

    # X-ray vision: on command (family baseline — the prose states no
    # action type), 20-ft seeing-through with the stone/metal/wood-dirt
    # penetration table, lead blocking, and the Con-damage exhaustion tax.
    item, line = typed('magic:rings:x-ray-vision', 'X-Ray Vision',
                       'see into and through solid matter',
                       'Vision range is 20 feet',
                       '1 foot of stone, 1 inch of common metal, or up to 3 feet of '
                       'wood or dirt',
                       'a thin sheet of lead blocks the vision',
                       '1 point of Constitution damage per minute after the first 10 '
                       'minutes of use in a single day')
    item['commandWordPowers'] = [ring_power(
        'x-ray-vision', 'standard',
        visionRangeFt=20, seesAsNormalLight=True,
        penetration=dict(stoneFt=1, commonMetalIn=1, woodOrDirtFt=3),
        leadBlocks=True,
        exhaustion=dict(constitutionDamage=1, per='minute', graceMinutesPerDay=10))]
    item['source'] = source(file, line=line)

    # Spell storing (minor / normal / major): the shared store/expend
    # machine (tools/spell_storing.py). The minor ring's entry carries the
    # full storing rules; the other two inherit them "as the minor ring,
    # except" their larger capacity.
    item, line = typed('magic:rings:spell-storing-minor', 'Spell Storing, Minor',
                       'contains up to three levels of spells that the wearer can cast',
                       'Each spell has a caster level equal to the minimum level needed '
                       'to cast that spell',
                       'The user need not provide any material components or focus, or '
                       'pay an XP cost to cast the spell',
                       'there is no arcane spell failure chance for wearing armor',
                       'The activation time for the ring is same as the casting time for '
                       'the relevant spell, with a minimum of 1 standard action',
                       'A spellcaster can cast any spells into the ring, so long as the '
                       'total spell levels do not add up to more than three',
                       'Metamagic versions of spells take up storage space equal to '
                       'their spell level modified by the metamagic feat',
                       'A spellcaster can use a scroll to put a spell into the minor '
                       'ring of spell storing',
                       'The ring magically imparts to the wearer the names of all spells '
                       'currently stored within it',
                       'treat it as a scroll to determine what spells are stored in it',
                       span=9)
    item['spellStoringProfile'] = dict(
        capacityLevels=3,
        casterLevel='the minimum level needed to cast that spell',
        activation='the stored spell\'s casting time, with a minimum of 1 standard action',
        componentless=True, noXpCost=True, noArcaneSpellFailure=True,
        storingRule='a spellcaster casts the spell into the ring — total stored levels '
                    '<= capacity; a scroll works too',
        metamagicStorage='levels modified by the metamagic feat',
        impartsStoredNames=True,
        randomGeneration='treat as a scroll to determine the stored spells')
    item['source'] = source(file, line=line)
    for key, name, capacity, guard in (
            ('magic:rings:spell-storing', 'Spell Storing', 5,
             'As the minor ring of spell storing, except it holds up to five levels of '
             'spells'),
            ('magic:rings:spell-storing-major', 'Spell Storing, Major', 10,
             'As the minor ring of spell storing, except it holds up to ten levels of '
             'spells')):
        item, line = typed(key, name, guard)
        item['spellStoringProfile'] = dict(
            capacityLevels=capacity,
            casterLevel='the minimum level needed to cast that spell',
            activation='the stored spell\'s casting time, with a minimum of 1 standard '
                       'action',
            componentless=True, noXpCost=True, noArcaneSpellFailure=True,
            storingRule='a spellcaster casts the spell into the ring — total stored '
                        'levels <= capacity; a scroll works too (as the minor ring)',
            metamagicStorage='levels modified by the metamagic feat',
            impartsStoredNames=True,
            inherits='magic:rings:spell-storing-minor')
        item['source'] = source(file, line=line)

    # ---- the four elemental-command rings: the activation machine ----
    # (tools/elemental_command.py) Common properties ride the profile (the
    # 5-ft elemental exclusion with the charm trade-off, the planar attacker
    # penalties, the DR bypass, the conversation attitudes, the −2
    # opposite-element save penalty); the per-element powers are typed spell
    # equivalences cast at the rings' CL 15th on unlimited/daily/rolling-
    # week cadences, gated on the confirmed activation condition (the ring
    # masquerades as its lesser cousin until activated, and re-activation is
    # required per new wearer); the fire ring's resist energy rides the item
    # equivalence ("as a major ring of energy resistance (fire)") as an
    # activation-gated payload grant.
    line, prose = entry('Elemental Command', span=60)
    for phrase in ('until fully activated (by meeting a special condition',
                   'can\'t attack the wearer, or even approach within 5 feet of him',
                   'attempt to charm the elemental (as charm monster, Will DC 17 negates)',
                   'absolute protection is lost and no further attempt at charming can '
                   'be made',
                   'take a –1 penalty on their attack rolls',
                   '+2 resistance bonus',
                   '+4 morale bonus on all attack rolls',
                   'bypasses the damage reduction of such creatures',
                   'takes a saving throw penalty as follows',
                   'Air\t–2 against earth-based effects',
                   'Earth\t–2 against air- or electricity-based effects',
                   'Fire\t–2 against water- or cold-based effects',
                   'Water\t–2 against fire-based effects'):
        if phrase not in prose:
            raise ValueError(f'elemental command source changed: missing {phrase!r}')
    common = dict(
        protection=dict(elementalsOfAttunedPlane='cannot attack the wearer or approach '
                        'within 5 feet', foregoToCharm=True),
        planarAttackers=dict(attackRollPenalty=-1,
                             wearerSaveBonus=dict(amount=2, bonusType='resistance',
                                                  applies='saving throws from the '
                                                          'extraplanar creature\'s attacks'),
                             wearerAttackBonus=dict(amount=4, bonusType='morale',
                                                    applies='attack rolls against such '
                                                            'creatures'),
                             weaponsBypassDamageReduction=True,
                             regardlessOfWeaponQualities=True),
        conversation=dict(recognition='the creatures recognize the ring',
                          similarAlignments='healthy respect for the wearer',
                          opposedAlignments='fear the wearer if he is strong; hate and '
                                            'desire to slay him if he is weak'))
    elements = {
        'air': dict(
            key='magic:rings:elemental-command-air',
            masquerade='ring of feather falling',
            savePenalty=dict(amount=-2, against='earth-based effects'),
            masqueradeRow='The ring appears to be a ring of feather falling until a '
                          'certain condition is met to activate its full potential',
            powers=(
                ('feather-fall', 'Feather fall (unlimited use, wearer only)',
                 'feather-fall', dict(kind='unlimited'), True, None),
                ('resist-energy', 'Resist energy (electricity) (unlimited use, wearer '
                 'only)', 'resist-energy', dict(kind='unlimited'), True, 'electricity'),
                ('gust-of-wind', 'Gust of wind (twice per day)', 'gust-of-wind',
                 dict(kind='per-day', amount=2), False, None),
                ('wind-wall', 'Wind wall (unlimited use)', 'wind-wall',
                 dict(kind='unlimited'), False, None),
                ('air-walk', 'Air walk (once per day, wearer only)', 'air-walk',
                 dict(kind='per-day', amount=1), True, None),
                ('chain-lightning', 'Chain lightning (once per week)', 'chain-lightning',
                 dict(kind='per-week', amount=1), False, None)),
            tailPhrases=('Feather fall (unlimited use, wearer only)',
                         'Chain lightning (once per week)')),
        'earth': dict(
            key='magic:rings:elemental-command-earth',
            masquerade='ring of meld into stone',
            savePenalty=dict(amount=-2, against='air- or electricity-based effects'),
            masqueradeRow='The ring appears to be a ring of meld into stone until the '
                          'established condition is met',
            powers=(
                ('meld-into-stone', 'Meld into stone (unlimited use, wearer only)',
                 'meld-into-stone', dict(kind='unlimited'), True, None),
                ('soften-earth-and-stone', 'Soften earth or stone (unlimited use)',
                 'soften-earth-and-stone', dict(kind='unlimited'), False, None),
                ('stone-shape', 'Stone shape (twice per day)', 'stone-shape',
                 dict(kind='per-day', amount=2), False, None),
                ('stoneskin', 'Stoneskin (once per week, wearer only)', 'stoneskin',
                 dict(kind='per-week', amount=1), True, None),
                ('passwall', 'Passwall (twice per week)', 'passwall',
                 dict(kind='per-week', amount=2), False, None),
                ('wall-of-stone', 'Wall of stone (once per day)', 'wall-of-stone',
                 dict(kind='per-day', amount=1), False, None)),
            tailPhrases=('Meld into stone (unlimited use, wearer only)',
                         'Wall of stone (once per day)')),
        'fire': dict(
            key='magic:rings:elemental-command-fire',
            masquerade='major ring of energy resistance (fire)',
            savePenalty=dict(amount=-2, against='water- or cold-based effects'),
            masqueradeRow='The ring appears to be a major ring of energy resistance '
                          '(fire) until the established condition is met',
            powers=(
                ('burning-hands', 'Burning hands (unlimited use)', 'burning-hands',
                 dict(kind='unlimited'), False, None),
                ('flaming-sphere', 'Flaming sphere (twice per day)', 'flaming-sphere',
                 dict(kind='per-day', amount=2), False, None),
                ('pyrotechnics', 'Pyrotechnics (twice per day)', 'pyrotechnics',
                 dict(kind='per-day', amount=2), False, None),
                ('wall-of-fire', 'Wall of fire (once per day)', 'wall-of-fire',
                 dict(kind='per-day', amount=1), False, None),
                ('flame-strike', 'Flame strike (twice per week)', 'flame-strike',
                 dict(kind='per-week', amount=2), False, None)),
            tailPhrases=('Resist energy (fire) (as a major ring of energy resistance '
                         '[fire])',
                         'Flame strike (twice per week)')),
        'water': dict(
            key='magic:rings:elemental-command-water',
            masquerade='ring of water walking',
            savePenalty=dict(amount=-2, against='fire-based effects'),
            masqueradeRow='The ring appears to be a ring of water walking until the '
                          'established condition is met',
            powers=(
                ('water-walk', 'Water walk (unlimited use)', 'water-walk',
                 dict(kind='unlimited'), False, None),
                ('create-water', 'Create water (unlimited use)', 'create-water',
                 dict(kind='unlimited'), False, None),
                ('water-breathing', 'Water breathing (unlimited use)', 'water-breathing',
                 dict(kind='unlimited'), False, None),
                ('wall-of-ice', 'Wall of ice (once per day)', 'wall-of-ice',
                 dict(kind='per-day', amount=1), False, None),
                ('ice-storm', 'Ice storm (twice per week)', 'ice-storm',
                 dict(kind='per-week', amount=2), False, None),
                ('control-water', 'Control water (twice per week)', 'control-water',
                 dict(kind='per-week', amount=2), False, None)),
            tailPhrases=('Water walk (unlimited use)',
                         'Control water (twice per week)')),
    }
    for element, spec in elements.items():
        item = items[spec['key']]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ring already typed: {spec["key"]}')
        for phrase in spec['tailPhrases']:
            if phrase not in prose:
                raise ValueError(f'{spec["key"]} source changed: missing {phrase!r}')
        if spec['masqueradeRow'] not in prose:
            raise ValueError(f'{spec["key"]} source changed: masquerade missing')
        powers_by_id = {}
        for power_id, row_text, spell_id, cadence, wearer_only, energy_type in spec['powers']:
            if row_text not in prose:
                raise ValueError(f'{spec["key"]} source changed: missing {row_text!r}')
            if effects is not None and spell_id not in effects:
                raise ValueError(f'{spec["key"]} power has no typed effects: {spell_id}')
            row = dict(spellId=spell_id, cadence=cadence, wearerOnly=wearer_only,
                       rowText=row_text)
            if energy_type:
                row['fixedEnergyType'] = energy_type
            powers_by_id[power_id] = row
        profile = dict(
            element=element, casterLevel=15,
            activationCondition='a special condition, such as single-handedly slaying an '
                                'elemental of the appropriate type or exposure to a sacred '
                                'material of the appropriate element (caller-adjudicated '
                                'per ring)',
            masqueradeAs=spec['masquerade'], masqueradeRow=spec['masqueradeRow'],
            reactivationPerNewWearer=True,
            charm=dict(spellId='charm-monster', will=dict(dc=17, mode='negates'),
                       foregoesProtection=True, onFailure='absolute protection is lost '
                       'and no further attempt at charming can be made'),
            savePenalty=spec['savePenalty'], common=common,
            variantPowersById=powers_by_id,
            source=source(file, line=line))
        item['elementalCommandProfile'] = profile
        item['resolution'] = 'supported-workflow'
        item['allowedSlotIds'] = list(ring_slots)
        item['weightLb'] = 0
        item['source'] = source(file, line=line)
        if element == 'fire':
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', activationGated=True,
                modifier=dict(operation='energy-resistance', amount=20,
                              energyTypes=['fire'],
                              energyTypeChosenByCreator=False,
                              equivalence='as a major ring of energy resistance (fire) — '
                                          'applies while the ring is fully activated',
                              id='magic:rings:elemental-command-fire:resistance')))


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
    commandWordPowers payloads with verbatim prose guards. The 2026-12-06
    remainder batch types the other eleven on the same transaction: prose-
    stated actions ride verbatim (the flame rod's standard-action touch, the
    python's standard throw and full-round revert, rulership's and
    security's standard activations, flailing's move-action transform and
    free-action burst, lordly might's standard-action fear); physical
    manipulations (touches, button pushes, the pointed ray) default to a
    move action per the 2026-12-06 ruling; charged pools (the flame rod's
    daily-renewed 10, cancellation's single brittle use) and consumable
    totals (rulership's 500 minutes) ride item-state depletions. UNTYPED-
    ENTRIES.md remains the adjudication list.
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

    # ---- 2026-12-06 remainder batch: the eleven remaining rods ----

    # Absorption: a passive spell-level pool. Absorption itself requires no
    # action if the rod is in hand; the discharge casts prepared spells
    # without expending them. The pool cannot recharge past fifty levels.
    item, line, prose = typed('magic:rods:absorption', 'Absorption',
                              'Absorption requires no action on the part of the user if '
                              'the rod is in hand at the time',
                              'cast any spell she has prepared, without expending the '
                              'preparation itself',
                              'absorbs a maximum of fifty spell levels',
                              'The rod cannot be recharged', span=6)
    item.setdefault('itemGrants', []).append(dict(
        scope='possessed', modifier=dict(operation='spell-absorption',
                                         trigger='a single-target spell or ray directed at '
                                                 'the possessor or her gear',
                                         absorbAction='none if the rod is in hand',
                                         poolMax=50, rechargeable=False,
                                         discharge='cast a prepared spell without expending '
                                                   'the preparation, levels <= stored',
                                         detectsSpellLevelOnAbsorb=True,
                                         id='magic:rods:absorption:pool')))
    item['source'] = source(file, line=line)

    # Cancellation: the touch attack is a physical manipulation — move
    # action per the 2026-12-06 ruling. One use, then the rod is brittle.
    item, line, prose = typed('magic:rods:cancellation', 'Cancellation',
                              'for its touch drains an item of all magical properties',
                              'DC 23 Will save to prevent the rod from draining it',
                              'contact is made by making a melee touch attack roll',
                              'the rod itself becomes brittle and cannot be used again',
                              'Drained items are only restorable by wish or miracle')
    item['commandWordPowers'] = [power(
        'drain-item', 'move',
        target='a magic item touched', will=dict(dc=23, mode='prevents'),
        holderSaveSubstitution=dict(betterBonus=True, meleeTouchAttack=True),
        drain='all magical properties', restoration='wish or miracle only',
        chargePool=dict(total=1, depletesTo='brittle'))]
    item['source'] = source(file, line=line)

    # Flailing: the rod-to-flail transform is a move action (verbatim); the
    # 1/day defense burst is a free action with a 10-minute window.
    item, line, prose = typed('magic:rods:flailing', 'Flailing',
                              'changing from a normal-seeming rod to a +3 dire flail',
                              'Transforming it into a weapon or back into a rod is a move '
                              'action',
                              'use a free action to cause the rod to grant her a +4 '
                              'deflection bonus to Armor Class and a +4 resistance bonus '
                              'on saving throws for 10 minutes', span=6)
    item['commandWordPowers'] = [
        power('flail-form', 'move', toggle=True, weaponForm='+3 dire flail (double weapon)',
              extraAttackOption=dict(allAttacksPenalty=-2, twoWeaponFighting=True)),
        power('defense-burst', 'free', daily=1, duration=dict(unit='minute', amount=10),
              bonuses=dict(ac=dict(amount=4, bonusType='deflection'),
                           saves=dict(amount=4, bonusType='resistance')),
              note='the rod need not be in weapon form')]
    item['source'] = source(file, line=line)

    # Flame extinguishing: the uncharged touch on Medium-or-smaller
    # nonmagical fires is verbatim standard-action; the charged modes ride a
    # 10-charge pool renewed every day (caller passes the per-use cost).
    item, line, prose = typed('magic:rods:flame-extinguishing', 'Flame Extinguishing',
                              'extinguish Medium or smaller nonmagical fires with simply '
                              'a touch (a standard action)',
                              'extinguishing the flames expends 2 charges from the rod',
                              'it deals 6d6 points of damage to the creature',
                              'has 10 charges when found',
                              'Spent charges are renewed every day', span=10)
    item['commandWordPowers'] = [
        power('touch-extinguish', 'standard',
              target='Medium or smaller nonmagical fires', chargeCost=0,
              mode='free of the charge pool'),
        power('extinguish', 'standard',
              chargePool=dict(total=10, renewal='daily — up to 10 charges per '
                                              '24-hour period'),
              modes={'large-or-larger-nonmagical': dict(cost=1),
                     'medium-or-smaller-magic': dict(cost=1),
                     'large-or-larger-magic': dict(cost=2),
                     'fire-creature': dict(cost=3, meleeTouchAttack=True,
                                           damage=dict(dice='6d6'))})]
    item['source'] = source(file, line=line)

    # Lordly might: the three daily spell-like functions (fear verbatim
    # standard; hold person and the vampiric touch are melee-touch physical
    # acts, move action per the ruling) plus the button-driven weapon and
    # tool forms (physical manipulations, move).
    item, line, prose = typed('magic:rods:lordly-might', 'Lordly Might',
                              'Hold person upon touch, if the wielder so commands',
                              'Invoking this power is a standard action',
                              'Deal 2d4 hit points of damage to an opponent on a '
                              'successful touch attack',
                              'the rod can be used as a +2 light mace',
                              'the rod becomes a +1 flaming longsword',
                              'the rod becomes a +4 battleaxe',
                              'a spike that can anchor in granite',
                              'a Strength modifier of +12',
                              'indicates magnetic north', span=28)
    item.setdefault('itemGrants', []).append(dict(
        scope='wielded', modifier=dict(operation='weapon-form', form='+2 light mace',
                                       id='magic:rods:lordly-might:mace')))
    item['commandWordPowers'] = [
        power('hold-person', 'move', daily=1, comparableTo='hold-person',
              will=dict(dc=14, mode='negates'), meleeTouchAttack=True,
              lostIfAttackMisses=True),
        power('fear', 'standard', daily=1, comparableTo='fear', rangeFt=10,
              will=dict(dc=16, mode='partial')),
        power('vampiric-touch', 'move', daily=1, damage=dict(dice='2d4'),
              cureWielderEqual=True, will=dict(dc=17, mode='half'),
              meleeTouchAttack=True, chooseBeforeAttacking=True),
        power('flaming-sword', 'move', toggle=True, button=1,
              weaponForm='+1 flaming longsword', lengthFt=4),
        power('battleaxe', 'move', toggle=True, button=2, weaponForm='+4 battleaxe'),
        power('spear', 'move', toggle=True, button=3,
              weaponForm='+3 shortspear or +3 longspear',
              lengthFt=dict(min=6, max=15, handleExtendsTo=12)),
        power('pole-ladder', 'move', toggle=True, button=4,
              form='climbing pole/ladder 5 to 50 feet',
              doorForcing=dict(strengthModifier=12, rangeFt=30)),
        power('compass', 'move', toggle=True, button=6,
              sense='magnetic north plus approximate depth or height')]
    item['source'] = source(file, line=line)

    # Negation: the pointed gray beam is a ranged touch — physical, move
    # action per the ruling. Three per day; instantaneous effects need a
    # ready action; artifacts are immune.
    item, line, prose = typed('magic:rods:negation', 'Negation',
                              'a pale gray beam shoots forth to touch the target device, '
                              'attacking as a ray (a ranged touch attack)',
                              'functions as a greater dispel magic spell, except it only '
                              'affects magic items',
                              'the rod wielder needs to have used a ready action',
                              'the rod can\'t negate artifacts',
                              'can function three times per day')
    item['commandWordPowers'] = [power(
        'negate-item', 'move', daily=3,
        comparableTo='greater-dispel-magic', casterLevel=15, itemsOnly=True,
        ray=dict(rangedTouchAttack=True, save='none'),
        instantaneousEffectsNeedReadyAction=True,
        artifacts='cannot be negated')]
    item['source'] = source(file, line=line)

    # Python: the throw to the ground and the revert are verbatim standard
    # and full-round actions; the snake form rides the typed giant constrictor.
    item, line, prose = typed('magic:rods:python', 'Python',
                              'It strikes as a +1/+1 quarterstaff',
                              'If the user throws the rod to the ground (a standard '
                              'action), it grows to become a giant constrictor snake by '
                              'the end of the round',
                              'The serpent returns to rod form (a full-round action)',
                              'whenever it moves farther than 100 feet from the owner',
                              'cannot be activated again for three days',
                              'only functions if the possessor is good')
    item.setdefault('itemGrants', []).append(dict(
        scope='wielded', modifier=dict(operation='weapon-form', form='quarterstaff',
                                       attackBonus='+1/+1',
                                       id='magic:rods:python:staff')))
    item['commandWordPowers'] = [
        power('animate', 'standard', creatureId='snake-giant-constrictor',
              arrivesOn='by the end of the round', obeysOwner=True,
              retainsEnhancementBonus=1),
        power('revert', 'full-round',
              returnTriggers=['the wielder desires', 'moves farther than 100 feet from '
                              'the owner'],
              deathCooldown=dict(days=3))]
    item['source'] = source(file, line=line)

    # Rulership: verbatim standard activation; the consumable is a 500-total-
    # minute pool of rule (caller-tracked), crumbling when exhausted.
    item, line, prose = typed('magic:rods:rulership', 'Rulership',
                              'command the obedience and fealty of creatures within 120 '
                              'feet when she activates the device (a standard action)',
                              'Creatures totaling 300 Hit Dice can be ruled',
                              'Intelligence scores of 12 or higher are entitled to a DC 16 '
                              'Will save to negate the effect',
                              'can be used for 500 total minutes before crumbling to dust',
                              'This duration need not be continuous')
    item['commandWordPowers'] = [power(
        'rulership', 'standard', radiusFt=120, hitDiceMax=300,
        will=dict(dc=16, mode='negates', intScoreMin=12),
        obedience='absolute sovereign; contrary commands break the magic',
        durationPool=dict(totalMinutes=500, nonContinuous=True,
                          crumblesWhenExhausted=True))]
    item['source'] = source(file, line=line)

    # Security: verbatim standard activation; the pocket paradise carries
    # the 200-days/creatures budget, the DC 17 Will for the unwilling, and
    # the once-per-week reentry rule on the engine's week window.
    item, line, prose = typed('magic:rods:security', 'Security',
                              'as many as 199 other creatures can stay in complete safety',
                              'up to 200 days divided by the number of creatures affected',
                              'Activating the rod (a standard action)',
                              'Unwilling creatures get a DC 17 Will save to negate the '
                              'effect',
                              'the rod can only be activated once per week', span=34)
    item['commandWordPowers'] = [power(
        'enter-paradise', 'standard', weekly=1,
        capacity=dict(otherCreaturesMax=199, daysPool=200,
                      dividedByCreatures=True, fractionsRoundedDown=True),
        paradise=dict(noAging=True, naturalHealingRate=2,
                      foodAndWater='fresh water and fruits and vegetables in abundance'),
        transport='the wielder plus every creature touching the rod',
        unwilling=dict(will=dict(dc=17, mode='negates'), chainContinuesPastSaved=True),
        returnTrip='instant reappearance at activation locations when it expires or '
                   'is dispelled',
        dismissal='the possessor may dismiss it at any time')]
    item['source'] = source(file, line=line)

    # Viper: the serpent-head transformation is an on-command activation
    # with no stated action (caller-confirmed per family policy); the 1/day
    # poison rides the strikes for the 10-minute window.
    item, line, prose = typed('magic:rods:viper', 'Viper',
                              'This rod strikes as a +2 heavy mace',
                              'Once per day, upon command, the head of the rod becomes '
                              'that of an actual serpent for 10 minutes',
                              'deals 1d10 points of Constitution damage immediately',
                              'another 1d10 points of Constitution damage 1 minute later',
                              'only functions if its possessor is evil')
    item.setdefault('itemGrants', []).append(dict(
        scope='wielded', modifier=dict(operation='weapon-form', form='+2 heavy mace',
                                       id='magic:rods:viper:mace')))
    item['commandWordPowers'] = [power(
        'serpent-head', None, daily=1, duration=dict(unit='minute', amount=10),
        strikes=dict(poison=dict(immediate=dict(dice='1d10', damageType='Constitution',
                                                fort=dict(dc=14, mode='negates')),
                                oneMinuteLater=dict(dice='1d10', damageType='Constitution',
                                                    fort=dict(dc=14, mode='negates')))),
        evilPossessorOnly=True)]
    item['source'] = source(file, line=line)

    # Withering: the melee-touch delivery is physical — move action per the
    # ruling; the mace deals no hit point damage, only the ability damage.
    item, line, prose = typed('magic:rods:withering', 'Withering',
                              'acts as a +1 light mace that deals no hit point damage',
                              'deals 1d4 points of Strength damage and 1d4 points of '
                              'Constitution damage',
                              'by making a melee touch attack',
                              'the damage from that hit is permanent ability drain',
                              'the defender negates the effect with a DC 17 Fortitude save')
    item.setdefault('itemGrants', []).append(dict(
        scope='wielded', modifier=dict(operation='weapon-form', form='+1 light mace',
                                       dealsNoHitPointDamage=True,
                                       id='magic:rods:withering:mace')))
    item['commandWordPowers'] = [power(
        'withering-touch', 'move',
        abilityDamage=dict(strength=dict(dice='1d4'), constitution=dict(dice='1d4')),
        delivery=dict(meleeTouchAttack=True),
        critical=dict(permanentDrain=True),
        fort=dict(dc=17, mode='negates'))]
    item['source'] = source(file, line=line)
