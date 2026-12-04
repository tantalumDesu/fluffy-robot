"""Join wondrous market rows to prose and compile reviewed mechanical variants."""
import re

if __package__:
    from .sheet_effects import modifier
else:
    from sheet_effects import modifier

PROSE = 'WONDROUS ITEMS.txt'
ABILITY = dict(Strength='str', Dexterity='dex', Constitution='con', Intelligence='int', Wisdom='wis', Charisma='cha')
# Guard phrases for the six typed worn/possessed wondrous items; the transcribed
# prose must still state each number and each unwired power verbatim.
WEAR_PROSE = {
    'stone-of-good-luck-luckstone': ('+1 luck bonus on saving throws, ability checks, and skill checks',),
    'cloak-of-the-bat': ('+5 competence bonus on Hide checks', 'hang upside down from the ceiling, like a bat'),
    'robe-of-blending': ('+10 competence bonus on Hide checks', 'as with the disguise self spell, at will',
                         'All creatures acquainted with and friendly to the wearer see him normally'),
    'goggles-of-minute-seeing': ('+5 competence bonus on Search checks to find secret doors',
                                 'Both lenses must be worn for the magic to be effective'),
    'vest-of-escape': ('lockpicks that provide a +4 competence bonus on Open Lock checks',
                       '+6 competence bonus on Escape Artist checks'),
    'helm-of-comprehend-languages-and-read-magic': ('+5 competence bonus on Decipher Script checks',
                                                    'understanding a magical text does not necessarily imply spell use'),
}
BOOSTS = {
    'amulet-of-health': ('con', 'throat'), 'belt-of-giant-strength': ('str', 'waist'),
    'gloves-of-dexterity': ('dex', 'hands'), 'headband-of-intellect': ('int', 'head'),
    'periapt-of-wisdom': ('wis', None), 'cloak-of-charisma': ('cha', None),
}
BOOKS = dict(zip(('manual-of-gainful-exercise', 'manual-of-quickness-in-action', 'manual-of-bodily-health',
                  'tome-of-clear-thought', 'tome-of-understanding', 'tome-of-leadership-and-influence'),
                 ('str', 'dex', 'con', 'int', 'wis', 'cha')))


def link_wondrous(catalogue, items, lines, source, slug):
    items_catalog = items
    text = lines(PROSE)
    headings = {slug(line.split(':', 1)[0]): (i, line) for i, line in enumerate(text, 1)
                if re.match(r'^[A-Z][^:.]{2,95}:', line)}
    ioun = {}
    bags = {}
    for i, line in enumerate(text, 1):
        cells = [cell.strip() for cell in line.split('\t')]
        if len(cells) == 4 and cells[1] in ('Spindle', 'Prism', 'Sphere', 'Rhomboid', 'Ellipsoid'):
            name = slug(' '.join(cells[:2]))
            ioun[name] = (i, cells[2])
            if name == 'orange-prism':
                ioun['orange'] = ioun[name]
        if len(cells) == 5 and re.fullmatch(r'Type I[V I]*', cells[0]):
            bags[slug(cells[0])] = (i, *(int(re.sub(r'[^0-9]', '', cell)) for cell in cells[1:4]))
    beads = {}
    for i, line in enumerate(text, 1):
        cells = [cell.strip() for cell in line.split('\t')]
        if len(cells) == 11 and cells[0] == 'Necklace':
            dice_columns = cells[1:10]
        elif len(cells) == 11 and re.fullmatch(r'Type [IVX]+', cells[0]):
            beads[slug(cells[0])] = [(dice, int(count)) for dice, count in zip(dice_columns, cells[1:10])
                                     if count not in ('—', '-')]
    catalogue['descriptionFamiliesById'] = families = {}
    catalogue['unlinkedRowIds'] = missing = []
    for key, row in catalogue['rowsById'].items():
        section = key if key in headings else max((h for h in headings if key.startswith(h + '-')), key=len, default=None)
        variant_source = None
        variant_text = None
        if key.startswith('ioun-stone-'):
            section = 'ioun-stones'
            line, variant_text = ioun[key.removeprefix('ioun-stone-')]
            variant_source = source(PROSE, line=line)
        elif key.startswith('figurine-of-wondrous-power-'):
            section = 'figurines-of-wondrous-power'
            variant = key.removeprefix('figurine-of-wondrous-power-')
            if variant in headings:
                line, _ = headings[variant]
                variant_source = source(PROSE, line=line)
        elif key.startswith('feather-token-'):
            variant = key.removeprefix('feather-token-')
            if variant in headings:
                variant_source = source(PROSE, line=headings[variant][0])
        item_id = row['itemId'] = 'magic:wondrous:' + key
        item = dict(id=item_id, name=row['name'], kind='magic-accessory', family='wondrous',
                    resolution='reference-only', source=variant_source or (source(PROSE, line=headings[section][0])
                                                                         if section else next(iter(row['sourcesByTier'].values()))))
        items[item_id] = item
        if section is None:
            missing.append(key)
            item['reviewId'] = 'description-link-required'
            continue
        families.setdefault(section, dict(source=source(PROSE, line=headings[section][0])))
        item['descriptionFamilyId'] = section
        if variant_text:
            item['variantText'] = variant_text
        description = headings[section][1]
        amount = re.search(r' \+(\d+)$', row['name'])
        amount = int(amount[1]) if amount else None

        def grant(stat, value, bonus, slot=None, *, requires=None):
            scope = 'worn' if slot else 'possessed'
            if slot:
                item['allowedSlotIds'] = [slot]
            effect = modifier(stat, value, bonus, id=f'{item_id}:{stat}')
            if requires:
                assignment = {'requiresAssignment': requires}
            else:
                assignment = {}
            item.setdefault('itemGrants', []).append(dict(scope=scope, modifier=effect, **assignment))
            item['resolution'] = 'supported-workflow'

        if section in BOOSTS:
            ability, slot = BOOSTS[section]
            if not amount or f'+{amount}' not in description:
                raise ValueError(f'Invalid ability bonus tier: {item_id}')
            grant('ability:' + ability, amount, 'enhancement', slot)
            if ability == 'int':
                item['itemGrants'][0]['modifier']['grantsSkillPoints'] = False
        elif section == 'gauntlets-of-ogre-power':
            # The +2 lives in the description, not a row-name suffix, so this
            # is not a BOOSTS tier. One instance (a pair) occupies the hands slot.
            if ('+2 enhancement bonus to his Strength score' not in description
                    or 'Both gauntlets must be worn' not in description):
                raise ValueError('Gauntlets of ogre power source changed')
            grant('ability:str', 2, 'enhancement', 'hands')
            item['pairedWear'] = dict(pieceCount=2, tooltipId='gauntlets-of-ogre-power-pair',
                summary='The two gauntlets are equipped together in the hands slot. The pair grants one +2 Strength enhancement bonus, not one bonus per gauntlet. Carrying or removing the pair grants nothing. A single gauntlet has no transcribed partial-wear rule, so partial wear requires table confirmation.',
                partialWearResolution='table-confirmed')
        elif section == 'circlet-of-persuasion':
            # One grant across every Charisma-based skill; the sheet resolver
            # supplies each skill's key ability to the requires matcher.
            if '+3 competence bonus on the wearer’s Charisma-based checks' not in description:
                raise ValueError('Circlet of persuasion source changed')
            item['allowedSlotIds'] = ['head']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=modifier('skill', 3, 'competence',
                                                id=f'{item_id}:skill', requires={'keyAbility': 'cha'})))
            item['resolution'] = 'supported-workflow'
        elif section == 'lens-of-detection':
            if ('+5 bonus on Search checks' not in description
                    or '+5 bonus on Survival checks when tracking' not in description):
                raise ValueError('Lens of detection source changed')
            grant('skill:search', 5, 'competence')
            item['unwiredAbilityText'] = ('Aids in following tracks, adding a +5 bonus on Survival '
                                          'checks when tracking; no tracking context is typed, so the '
                                          'tracking-conditional bonus is never applied automatically.')
        elif section == 'robe-of-eyes':
            # The Search/Spot sentence sits in the paragraph after the heading.
            after = headings[section][0]
            continuation = next((text[j] for j in range(after, len(text)) if text[j].strip()), '')
            if ('+10 competence bonus on Search checks and Spot checks' not in continuation
                    or '120-foot darkvision' not in description):
                raise ValueError('Robe of eyes source changed')
            grant('skill:search', 10, 'competence', 'body')
            grant('skill:spot', 10, 'competence', 'body')
            item['unwiredAbilityText'] = ('Sees in all directions at the same moment; 120-foot '
                                          'darkvision; sees all forms of invisible or ethereal things '
                                          'within 120 feet; retains her Dexterity bonus to AC even when '
                                          'flat-footed and cannot be flanked; cannot avert or close her '
                                          'eyes when confronted by a creature with a gaze attack; a light '
                                          'or continual flame spell cast directly on it blinds it for '
                                          '1d3 minutes and a daylight spell for 2d4 minutes.')
        elif section == 'pearl-of-the-sirines':
            # Canon: the possessor can breathe in water as if in clean fresh
            # air (a continuous spell-like power comparable to water
            # breathing), her swim speed is 60 feet, and she can cast spells
            # and act underwater without hindrance — an exception to all
            # checks related to swimming or being submerged, for any spell or
            # other action. The possessor must clasp it in hand or hold it to
            # the breast when employing the powers; the grant applies while
            # the pearl is carried on the person, with that condition recorded.
            # The breathing/swim/acting sentence sits in the paragraph after
            # the heading.
            after = headings[section][0]
            powers = next((text[j] for j in range(after, len(text))
                           if 'breathe in water' in text[j]), '')
            if ('clasped firmly in hand or held to the breast' not in description
                    or 'breathe in water as if she were in clean, fresh air' not in powers
                    or 'Her swim speed is 60 feet' not in powers
                    or 'she can cast spells and act underwater without hindrance' not in powers):
                raise ValueError('Pearl of the sirines source changed')
            item['useCondition'] = ('The possessor must clasp the pearl firmly in hand or hold it '
                                    'to the breast while attempting actions related to the pearl’s '
                                    'powers.')
            item.setdefault('itemGrants', []).append(dict(
                scope='possessed', modifier=dict(operation='adaptation', waterBreathing=True,
                                                 spellLikeComparableTo='water-breathing',
                                                 swimSpeedFt=60, underwaterChecksExempt=True,
                                                 id=f'{item_id}:water')))
            item['resolution'] = 'supported-workflow'
        elif section == 'goggles-of-night':
            # Darkvision as a senses grant; the sheet resolver raises the
            # wearer's rating to the highest granted value.
            if ('60-foot darkvision' not in description
                    or 'Both lenses must be worn' not in description):
                raise ValueError('Goggles of night source changed')
            item['allowedSlotIds'] = ['face']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='senses', darkvisionFt=60,
                                            id=f'{item_id}:senses')))
            item['pairedWear'] = dict(pieceCount=2, tooltipId='goggles-of-night-pair',
                summary='The two opaque lenses are equipped together in the face slot; darkvision applies once both are worn. Carrying or removing the pair grants nothing. Partial wear has no transcribed rule, so it requires table confirmation.',
                partialWearResolution='table-confirmed')
            item['resolution'] = 'supported-workflow'
        elif section == 'chime-of-opening':
            # The per-sounding rules sit in the paragraph after the heading.
            after = headings[section][0]
            rules = next((text[j] for j in range(after, len(text))
                          if 'A brand-new chime' in text[j]), '')
            if ('automatically dispels a hold portal spell' not in description
                    or 'A brand-new chime can be used a total of ten times' not in rules
                    or 'Each sounding only opens one form of locking' not in rules
                    or 'in 1 round the target lock is unlocked' not in rules
                    or 'A silence spell negates the power' not in rules):
                raise ValueError('Chime of opening source changed')
            item['chimeProfile'] = dict(
                totalUses=10,
                facts=dict(oneLockFormPerSounding=True, effectLandsIn=dict(unit='round', amount=1),
                           targetMustBeVisible=True, silenceNegates=True,
                           dispels=['hold-portal', 'arcane-lock-caster-below-15th'],
                           openingResolution='caller-adjudicated'),
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section == 'efficient-quiver':
            if ('up to sixty objects of the same general size and shape as an arrow' not in description
                    or 'up to eighteen objects of the same general size and shape as a javelin' not in description
                    or 'as many as six objects of the same general size and shape as a bow' not in description
                    or 'weighs the same no matter' not in description):
                raise ValueError('Efficient quiver source changed')
            item['weightLb'] = 2
            item['containerProfile'] = dict(
                compartments=[
                    dict(compartmentId='arrow', shape='arrow', contentsCountLimit=60),
                    dict(compartmentId='javelin', shape='javelin', contentsCountLimit=18),
                    dict(compartmentId='bow', shape='bow', contentsCountLimit=6)],
                contentsCountTowardCarriedWeight=False,
                source=source(PROSE, line=headings[section][0]), resolution='reference-only')
        elif section == 'robe-of-useful-items':
            # The twelve standard patches map to exact catalog items where one
            # exists; the robe's special mirror and every rolled extra patch
            # stay caller-adjudicated. new_robe_patches rolls 4d4 extras.
            standard = [('dagger', 'weapon:dagger'), ('bullseye-lantern', 'gear:lantern-bullseye'),
                        ('mirror', None), ('pole', 'gear:pole-10-ft'),
                        ('hempen-rope', 'gear:rope-hemp-50-ft'), ('sack', 'gear:sack-empty')]
            texts = {'dagger': 'Dagger', 'bullseye-lantern': 'Bullseye lantern (filled and lit)',
                     'mirror': 'Mirror (a highly polished 2-foot-by-4-foot steel mirror)',
                     'pole': 'Pole (10-foot length)', 'hempen-rope': 'Hempen rope (50-foot coil)',
                     'sack': 'Sack'}
            for _, item_ref in standard:
                if item_ref and item_ref not in items_catalog:
                    raise ValueError(f'Robe of useful items patch item missing: {item_ref}')
            if 'One patch can be detached each round' not in description:
                raise ValueError('Robe of useful items source changed')
            item['patchProfile'] = dict(
                standardPatches=[dict(patchId=pid, text=texts[pid], itemId=item_ref,
                                      count=2, resolution='supported-workflow' if item_ref
                                      else 'caller-adjudicated') for pid, item_ref in standard],
                onePatchPerRound=True, removedPatchesCannotBeReplaced=True,
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section == 'necklace-of-fireballs':
            # Bead strengths and counts come from the traditional-combinations
            # table; each bead detonates as a fireball (Reflex DC 14 half) at
            # up to 70 feet, and damage resolves caller-side like every
            # untyped damage spell. The wearer-only detach rule and the
            # failed-save simultaneous detonation ride the profile.
            tier = key.removeprefix('necklace-of-fireballs-type-')
            type_slug = 'type-' + tier
            if type_slug not in beads:
                raise ValueError(f'No bead table row for {item_id}')
            # The simultaneous-detonation hazard sits in the paragraph after
            # the construction line; guard both passages.
            after = headings[section][0]
            hazard = next((text[j] for j in range(after, len(text))
                           if 'necklace is being worn or carried' in text[j]), '')
            if ('it detonates as a fireball spell (Reflex DC 14 half' not in description
                    or 'up to 70 feet' not in description
                    or 'detachable by the wearer' not in description
                    or 'all its remaining spheres detonate simultaneously' not in hazard
                    or 'save bonus of +7' not in hazard):
                raise ValueError('Necklace of fireballs source changed')
            item['beadProfile'] = dict(
                beads=[dict(dice=dice, count=count) for dice, count in beads[type_slug]],
                fireball=dict(reflexDc=14, halfOnSuccessfulSave=True, rangeFt=70,
                              damageResolution='caller-adjudicated'),
                wearerOnlyDetach=True, chainSaveBonus=7,
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section == 'restorative-ointment':
            # Five applications per jar (stated), three prose modes; the
            # neutralize-poison, remove-disease and cure effects resolve
            # caller-side exactly like potion healing, with the receipt
            # carrying the spell equivalent and the cure amount.
            if ('contains five applications' not in description
                    or 'as neutralize poison' not in description
                    or 'as remove disease' not in description
                    or 'cures 1d8+5 points of damage (as cure light wounds)' not in description):
                raise ValueError('Restorative ointment source changed')
            item['salveProfile'] = dict(
                applications=5,
                delivery=['apply', 'swallow'],
                modes=[
                    dict(modeId='neutralize-poison', appliedTo='a poisoned wound, or swallowed',
                         spellEquivalent='neutralize-poison', effectResolution='caller-adjudicated'),
                    dict(modeId='remove-disease', appliedTo='a diseased area',
                         spellEquivalent='remove-disease', effectResolution='caller-adjudicated'),
                    dict(modeId='cure-wounds', appliedTo='a wound',
                         spellEquivalent='cure-light-wounds', cures='1d8+5',
                         effectResolution='caller-adjudicated')],
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section == 'mantle-of-faith':
            if 'damage reduction 5/evil' not in description:
                raise ValueError('Mantle of faith source changed')
            item['allowedSlotIds'] = ['body']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='damage-reduction', amount=5,
                                            bypassAnyOf=[['evil']], id=f'{item_id}:dr')))
            item['resolution'] = 'supported-workflow'
        elif section == 'handy-haversack':
            if ('up to 8 cubic feet or 80 pounds of material' not in description
                    or 'the backpack always weighs only 5 pounds' not in description):
                raise ValueError('Handy haversack source changed')
            item['weightLb'] = 5
            item['containerProfile'] = dict(
                compartments=[
                    dict(compartmentId='pouch-left', contentsWeightLimitLb=20, contentsVolumeLimitCuFt=2),
                    dict(compartmentId='pouch-right', contentsWeightLimitLb=20, contentsVolumeLimitCuFt=2),
                    dict(compartmentId='main', contentsWeightLimitLb=80, contentsVolumeLimitCuFt=8)],
                contentsCountTowardCarriedWeight=False,
                source=source(PROSE, line=headings[section][0]), resolution='reference-only')
        elif section == 'bracers-of-armor':
            grant('ac', amount, 'armor', 'arms')
            item['itemGrants'][0]['modifier']['appliesAgainstIncorporeal'] = True
        elif section == 'cloak-of-resistance':
            grant('save', amount, 'resistance', 'shoulders')
        elif section == 'amulet-of-natural-armor':
            grant('natural-armor', amount, 'enhancement', 'throat')
        elif section in ('boots-of-elvenkind', 'cloak-of-elvenkind', 'boots-of-striding-and-springing',
                         'gloves-of-swimming-and-climbing'):
            name = section.split('-')[0]
            slot = {'boots': 'feet', 'cloak': 'shoulders', 'gloves': 'hands'}[name]
            skills = {'boots-of-elvenkind': ['move-silently'], 'cloak-of-elvenkind': ['hide'],
                      'boots-of-striding-and-springing': ['jump'], 'gloves-of-swimming-and-climbing': ['swim', 'climb']}
            value = int(re.search(r'\+(\d+) competence bonus', description)[1])
            for skill in skills[section]:
                grant('skill:' + skill, value, 'competence', slot,
                      requires={'itemHoodRaised': True} if section == 'cloak-of-elvenkind' else None)
            if section == 'boots-of-striding-and-springing':
                grant('speed:land', int(re.search(r'by (\d+) feet', description)[1]), 'enhancement', slot)
        elif section == 'eyes-of-the-eagle':
            value = int(re.search(r'\+(\d+) competence bonus on Spot checks', description)[1])
            grant('skill:spot', value, 'competence', 'face')
            item['pairedWear'] = dict(pieceCount=2, tooltipId='eyes-of-the-eagle-pair',
                summary='The two lenses are equipped together in the face slot. The pair grants one competence bonus to Spot, not one bonus per lens. Carrying or removing the pair grants nothing. A single lens has separate dizziness and covered-eye rules that require table adjudication.',
                partialWearResolution='table-confirmed')
        elif section in ('stone-of-good-luck-luckstone', 'cloak-of-the-bat', 'robe-of-blending',
                         'goggles-of-minute-seeing', 'vest-of-escape',
                         'helm-of-comprehend-languages-and-read-magic'):
            # Typed worn or possessed bonuses from the six remaining items whose
            # powers fit the existing vocabulary; every other power in these
            # entries is named in unwiredAbilityText and never auto-applies.
            for phrase in WEAR_PROSE[section]:
                if phrase not in description:
                    raise ValueError(f'{section} source changed: lost {phrase!r}')
            if section == 'stone-of-good-luck-luckstone':
                # Possessed, not worn: the prose says possessor, and no slot.
                grant('save', 1, 'luck')
                grant('skill', 1, 'luck')
                grant('ability-check', 1, 'luck')
            elif section == 'cloak-of-the-bat':
                value = int(re.search(r'\+(\d+) competence bonus on Hide checks', description)[1])
                grant('skill:hide', value, 'competence', 'shoulders')
                item['unwiredAbilityText'] = ('The wearer can hang upside down from the ceiling '
                                              'like a bat;')
            elif section == 'robe-of-blending':
                value = int(re.search(r'\+(\d+) competence bonus on Hide checks', description)[1])
                grant('skill:hide', value, 'competence', 'body')
                item['unwiredAbilityText'] = ('The wearer can adopt the appearance of another '
                                              'creature as disguise self at will, and creatures '
                                              'acquainted with and friendly to the wearer see him '
                                              'normally;')
            elif section == 'goggles-of-minute-seeing':
                value = int(re.search(r'\+(\d+) competence bonus on Search checks', description)[1])
                grant('skill:search', value, 'competence', 'face')
                item['pairedWear'] = dict(pieceCount=2, tooltipId='goggles-of-minute-seeing-pair',
                    summary='The two lenses are equipped together in the face slot. The pair grants one competence bonus to Search, not one bonus per lens. Carrying or removing the pair grants nothing.',
                    partialWearResolution='table-confirmed')
            elif section == 'vest-of-escape':
                lock = int(re.search(r'lockpicks that provide a \+(\d+) competence bonus on Open Lock', description)[1])
                escape = int(re.search(r'\+(\d+) competence bonus on Escape Artist checks', description)[1])
                grant('skill:open-lock', lock, 'competence', 'body')
                grant('skill:escape-artist', escape, 'competence', 'body')
                item['unwiredAbilityText'] = ('The lockpicks live in the vest’s secret pockets; '
                                              'escape rules for being bound while wearing it are '
                                              'table adjudication;')
            else:
                value = int(re.search(r'\+(\d+) competence bonus on Decipher Script checks', description)[1])
                grant('skill:decipher-script', value, 'competence', 'head')
                item['unwiredAbilityText'] = ('Understanding the spoken words of any creature and '
                                              'reading text in any language and any magical writing '
                                              'are comprehension abilities, not check bonuses; '
                                              'understanding a magical text does not imply spell '
                                              'use;')
            item['resolution'] = 'supported-workflow'
        elif section == 'ioun-stones' and variant_text:
            numeric = re.fullmatch(r'\+(\d+) (enhancement|insight) bonus to (\w+)', variant_text)
            if numeric:
                value, bonus, stat = numeric.groups()
                grant('ac' if stat == 'AC' else 'ability:' + ABILITY[stat], int(value), bonus,
                      requires={'iounOrbitConfirmed': True})
                item['orbitProfile'] = dict(maxDistanceFt=3, requiresActiveOrbit=True)
            elif variant_text == '+1 competence bonus on attack rolls, saves, skill checks, and ability checks':
                # The pale green prism: four family grants, highest-same-type
                # competence like the luckstone's luck bonuses. The attack-roll
                # grant rides the manufactured attack lines; natural-weapon
                # attack totals do not consume attack-roll modifiers (documented
                # engine boundary).
                item['orbitProfile'] = dict(maxDistanceFt=3, requiresActiveOrbit=True)
                item.setdefault('itemGrants', []).extend(
                    dict(scope='possessed', requiresAssignment={'iounOrbitConfirmed': True},
                         modifier=modifier(stat, 1, 'competence', id=f'{item_id}:{stat}'))
                    for stat in ('attack', 'save', 'skill', 'ability-check'))
                item['resolution'] = 'supported-workflow'
        elif section in ('elixir-of-hiding', 'elixir-of-sneaking', 'elixir-of-swimming', 'elixir-of-vision'):
            skill = {'hiding': 'hide', 'sneaking': 'move-silently', 'swimming': 'swim', 'vision': 'search'}[section.split('-')[-1]]
            bonus, hours = map(int, re.search(r'\+(\d+) competence bonus on .+ checks? for (\d+) hour', description).groups())
            item['timedDose'] = dict(duration=dict(unit='hour', amount=hours),
                                     modifier=modifier('skill:' + skill, bonus, 'competence', id=item_id),
                                     delivery='drink', consumes=True, actionPolicy='table-confirmed')
            item['resolution'] = 'supported-workflow'
        elif section in BOOKS:
            hours = int(re.search(r'(\d+) hours over a minimum of six days', description)[1])
            days = 6
            item['readingProfile'] = dict(work=dict(unit='hour', amount=hours), minimumSpan=dict(unit='day', amount=days),
                                          benefit=modifier('ability:' + BOOKS[section], amount, 'inherent'),
                                          consumesMagic=True, resolution='confirmed-study')
            item['resolution'] = 'supported-workflow'
        elif section == 'amulet-of-mighty-fists':
            # Enhancement on all natural weapons and unarmed strikes; the
            # natural roster reads the all-attacks grant, the unarmed line the
            # fallback-weapon-scoped modifiers.
            if 'enhancement bonus of +1 to +5 on attack and damage rolls with unarmed attacks and natural weapons' not in description:
                raise ValueError('Amulet of mighty fists source changed')
            item['allowedSlotIds'] = ['throat']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='natural-weapon-enhancement',
                                            allAttacksBonus=amount, id=f'{item_id}:natural')))
            for stat in ('attack', 'weapon-damage'):
                item['itemGrants'].append(dict(
                    scope='worn', modifier=dict(operation='modifier', statId=stat, amount=amount,
                                                bonusType='enhancement', stacking='highest-same-type',
                                                id=f'{item_id}:{stat}:unarmed',
                                                requires={'weaponId': 'weapon:unarmed-strike'})))
            item['resolution'] = 'supported-workflow'
        elif section == 'pearl-of-power':
            # One mechanic, tiered rows: recall one prepared-and-cast spell per
            # day (two for the two-spell pearl, each a different level, 6th or
            # lower), prepared again just as if it had not been cast. Prose
            # restricts the aid to spellcasters who prepare spells.
            for phrase in ('potent aid to all spellcasters who prepare spells',
                           'Once per day on command',
                           'The spell is then prepared again, just as if it had not been cast'):
                if phrase not in description:
                    raise ValueError(f'Pearl of power source changed: lost {phrase!r}')
            tier = re.fullmatch(r'pearl-of-power-(\d+)st-level-spell', key) or \
                re.fullmatch(r'pearl-of-power-(\d+)nd-level-spell', key) or \
                re.fullmatch(r'pearl-of-power-(\d+)rd-level-spell', key) or \
                re.fullmatch(r'pearl-of-power-(\d+)th-level-spell', key)
            if tier:
                profile = dict(maximumRecalledSpellLevel=int(tier[1]), dailyRecalls=1)
            elif key == 'pearl-of-power-two-spells':
                if 'recall of two spells per day (each of a different level, 6th or lower)' not in description:
                    raise ValueError('Two-spell pearl source changed')
                profile = dict(maximumRecalledSpellLevel=6, dailyRecalls=2, requiresDifferentLevels=True)
            else:
                raise ValueError(f'Unknown pearl of power tier: {key}')
            profile.update(requiresPreparedSlots=True, restoresPreparation=True)
            item['pearlProfile'] = profile
            item['resolution'] = 'supported-workflow'
        elif section == 'boots-of-speed':
            item['timedPower'] = dict(spellId='haste', action='free', budget=dict(unit='round', amount=10, per='day'),
                                      consecutiveRequired=False, resolution='reference-only')
        elif section == 'talisman-of-the-sphere':
            line = headings[section][0]
            continuation = text[line + 1]
            metadata = text[line + 3]
            school, caster, weight = re.fullmatch(r'Strong (\w+); CL (\d+)th; Weight (\d+) lb\.', metadata).groups()
            item.update(weightLb=int(weight), aura=dict(strength='strong', schoolId=school, casterLevel=int(caster)),
                        sphereControlProfile=dict(
                            specificCursedItemId='sphere-of-annihilation', resolution='confirmed-control-check', requiresHeld=True,
                            requiresArcaneSpellcasting=True, requiresConcentration=True,
                            nonArcanePickupDamage=dict(dice=re.search(r'\b(\d+d\d+) points of damage', description)[1]),
                            controlCheckMultiplierByTerm={'intelligenceBonus': 2, 'characterLevel': 2},
                            maintenanceAfterControl=dict(unit='round', amount=2),
                            failureToEstablishControl='sphere-moves-toward-wielder',
                            talismanControlCanBeSuppressedOrCancelled=True,
                            maintenanceSource=source(PROSE, line=line + 2)))
            if 'every other round' not in continuation:
                raise ValueError('Review Talisman maintenance cadence')
        elif section == 'bag-of-holding':
            i, weight, limit, volume = bags[key.removeprefix('bag-of-holding-')]
            item.update(weightLb=weight, containerProfile=dict(contentsWeightLimitLb=limit,
                        contentsVolumeLimitCuFt=volume, contentsCountTowardCarriedWeight=False,
                        source=source(PROSE, line=i), resolution='reference-only'))
