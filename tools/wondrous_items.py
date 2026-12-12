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
            if '+3 competence bonus on the wearer\'s Charisma-based checks' not in description:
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
        elif section == 'cloak-of-the-manta-ray':
            # Canon: in salt water the cloak adheres and the wearer becomes
            # nearly identical to a manta ray (as the polymorph spell, except
            # that it allows only manta ray form), gaining a +3 natural armor
            # bonus, the ability to breathe underwater, and a swim speed of 60
            # feet. The salt-water activation and the missing manta-ray bite
            # are recorded, not simulated.
            if ('as the polymorph spell, except that it allows only manta ray form' not in description
                    or '+3 natural armor bonus' not in description
                    or 'the ability to breathe underwater' not in description
                    or 'a swim speed of 60 feet' not in description):
                raise ValueError('Cloak of the manta ray source changed')
            item['allowedSlotIds'] = ['shoulders']
            item['useCondition'] = ('The cloak activates when the wearer enters salt water; the '
                                    'powers apply while it adheres.')
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=modifier('natural-armor', 3, 'natural-armor',
                                                id=f'{item_id}:natural-armor')))
            item['itemGrants'].append(dict(
                scope='worn', modifier=dict(operation='adaptation', waterBreathing=True,
                                            swimSpeedFt=60, spellLikeComparableTo='polymorph',
                                            spellLikeException='allows only manta ray form',
                                            activatesInSaltWater=True, id=f'{item_id}:water')))
            item['unwiredAbilityText'] = ('The cloak does not enable the manta ray\'s bite; its tail '
                                          'spine strikes at opponents behind the wearer for 1d6 '
                                          'points of damage in addition to any other attacks, using '
                                          'the highest melee attack bonus — an extra-attack rule no '
                                          'sheet vocabulary covers. The wearer can release his arms '
                                          'from the cloak without sacrificing underwater movement.')
            item['resolution'] = 'supported-workflow'
        elif section == 'boots-of-the-winterlands':
            # Canon: travel across snow at normal speed leaving no tracks,
            # across slippery ice at normal speed without falling (horizontal
            # surfaces only), and warmth as if affected by an endure elements
            # spell — travel conditions and a spell comparison, not speed
            # grants, so they surface as adaptation facts.
            if ('travel across snow at his normal speed, leaving no tracks' not in description
                    or 'travel at normal speed across the most slippery ice' not in description
                    or 'horizontal surfaces only, not vertical or sharply slanted ones' not in description
                    or 'as if he were affected by an endure elements spell' not in description):
                raise ValueError('Boots of the winterlands source changed')
            item['allowedSlotIds'] = ['feet']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='adaptation',
                                            snowTravelNormalSpeed=True, leavesNoTracks=True,
                                            iceTravelNormalSpeed=True,
                                            iceHorizontalSurfacesOnly=True,
                                            warmthSpellLikeComparableTo='endure-elements',
                                            id=f'{item_id}:winterlands')))
            item['resolution'] = 'supported-workflow'
        elif section == 'necklace-of-adaptation':
            # Canon: a shell of fresh air — immune to all harmful vapors and
            # gases (cloudkill and stinking cloud effects, inhaled poisons) and
            # able to breathe even underwater or in a vacuum.
            if ('shell of fresh air' not in description
                    or 'immune to all harmful vapors and gases' not in description
                    or 'inhaled poisons' not in description
                    or 'allowing him to breathe, even underwater or in a vacuum' not in description):
                raise ValueError('Necklace of adaptation source changed')
            item['allowedSlotIds'] = ['throat']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='adaptation', freshAirShell=True,
                                            vaporGasImmunity=True,
                                            vaporGasExamples=['cloudkill', 'stinking-cloud',
                                                              'inhaled-poisons'],
                                            waterBreathing=True, vacuumBreathing=True,
                                            id=f'{item_id}:fresh-air')))
            item['resolution'] = 'supported-workflow'
        elif section == 'mantle-of-spell-resistance':
            if 'grants the wearer spell resistance 21' not in description:
                raise ValueError('Mantle of spell resistance source changed')
            item['allowedSlotIds'] = ['body']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='spell-resistance', amount=21,
                                            id=f'{item_id}:sr')))
            item['resolution'] = 'supported-workflow'
        elif section == 'scarab-of-protection':
            # SR 20 rides the same vocabulary; the absorption pool is a fact,
            # not an interception mechanic. The powers sit in the paragraph
            # after the heading.
            after = headings[section][0]
            powers = next((text[j] for j in range(after, len(text))
                           if 'gains spell resistance 20' in text[j]), '')
            if ('gains spell resistance 20' not in powers
                    or 'absorb energy-draining attacks, death effects, and negative energy effects' not in powers
                    or 'Upon absorbing twelve such attacks' not in powers):
                raise ValueError('Scarab of protection source changed')
            item['allowedSlotIds'] = ['throat']
            item.setdefault('itemGrants', []).append(dict(
                scope='worn', modifier=dict(operation='spell-resistance', amount=20,
                                            id=f'{item_id}:sr')))
            item['scarabProfile'] = dict(
                absorptionPool=12,
                absorbs=['energy-draining-attacks', 'death-effects', 'negative-energy-effects'],
                destroyedWhenPoolExhausted=True,
                inscriptionAfterHeldOneRound=True,
                absorptionResolution='caller-adjudicated',
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section in ('circlet-of-blasting-minor', 'circlet-of-blasting-major'):
            # On command, a searing-light blast once per day; damage resolves
            # caller-side like every untyped damage spell, and the daily
            # counter rides the command-word engine's daily_limit.
            minor = section == 'circlet-of-blasting-minor'
            if minor:
                if 'projects a blast of searing light (3d8 points of damage) once per day' not in description:
                    raise ValueError('Circlet of blasting minor source changed')
            elif 'projects a blast of searing light (5d8 maximized for 40 points of damage) once per day' not in description:
                raise ValueError('Circlet of blasting major source changed')
            item['allowedSlotIds'] = ['head']
            item['blastProfile'] = dict(
                damageDice='5d8' if not minor else '3d8',
                **({'maximized': True, 'totalDamage': 40} if not minor else {}),
                comparableTo='searing-light', oncePerDay=True,
                damageResolution='caller-adjudicated',
                source=source(PROSE, line=headings[section][0]))
            item['resolution'] = 'supported-workflow'
        elif section == 'boots-winged':
            # Canon: on command the boots sprout wings and the wearer flies
            # without maintaining concentration, as if affected by a fly
            # spell — three flights per day, up to 5 minutes per flight. The
            # fly effect is typed, so the timed power applies the catalog
            # spell facts; the activation action is not transcribed and stays
            # caller-confirmed.
            if ('let the wearer fly, without having to maintain concentration, as if affected by a fly spell' not in description
                    or 'He can fly three times day for up to 5 minutes per flight' not in description):
                raise ValueError('Winged boots source changed')
            item['allowedSlotIds'] = ['feet']
            item['timedPower'] = dict(spellId='fly', unit='minute', usesPerDay=3,
                                      maxDurationPerUse=5, noConcentrationRequired=True,
                                      spellLikeComparableTo='fly', activation='caller-confirmed')
            item['resolution'] = 'supported-workflow'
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
                                    'to the breast while attempting actions related to the pearl\'s '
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
                retrieval=dict(comparableTo='a regular quiver or scabbard'),
                source=source(PROSE, line=headings[section][0]), resolution='supported-workflow')
            item['resolution'] = 'supported-workflow'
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
                retrieval=dict(action='move', alwaysOnTop=True, provokesAttackOfOpportunity=False,
                               text='Retrieving any specific item from a haversack is a move '
                                    'action, but it does not provoke the attacks of '
                                    'opportunity that retrieving a stored item usually does'),
                source=source(PROSE, line=headings[section][0]), resolution='supported-workflow')
            item['resolution'] = 'supported-workflow'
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
                item['unwiredAbilityText'] = ('The lockpicks live in the vest\'s secret pockets; '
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
            # Canon: as a free action the wearer clicks her heels and is
            # affected by haste for up to 10 rounds per day, not necessarily
            # consecutive. The haste effect is typed; the timed-power
            # transaction applies the catalog spell facts against the pool.
            item['timedPower'] = dict(spellId='haste', action='free',
                                      budget=dict(unit='round', amount=10, per='day'),
                                      consecutiveRequired=False)
            item['resolution'] = 'supported-workflow'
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
            item['resolution'] = 'supported-workflow'
        elif section == 'bag-of-holding':
            i, weight, limit, volume = bags[key.removeprefix('bag-of-holding-')]
            item.update(weightLb=weight, containerProfile=dict(
                contentsWeightLimitLb=limit, contentsVolumeLimitCuFt=volume,
                contentsCountTowardCarriedWeight=False,
                retrieval=dict(action='move', ordinaryBackpackComparable='gear:backpack-empty',
                               fullRoundWhenContentWeightExceedsComparable=True,
                               text='Retrieving a specific item from a bag of holding is a '
                                    'move action—unless the bag contains more than an '
                                    'ordinary backpack would hold, in which case retrieving '
                                    'a specific item is a full-round action'),
                livingCreatures=dict(surviveMinutes=10, then='suffocate'),
                overloadRupture=dict(
                    statement='If the bag is overloaded, or if sharp objects pierce it '
                              '(from inside or outside), the bag ruptures and is ruined. '
                              'All contents are lost forever',
                    engineBehavior='the engine refuses placements over the stated limit; '
                                   'piercing and overload stay caller-adjudicated'),
                turnInsideOut=dict(contents='spill out, unharmed', unusableUntilPutRight=True),
                rupture=dict(pairedItemId='magic:wondrous:portable-hole',
                             whenPairedItemPlacedWithin=dict(
                                 effect='gate', radiusFt=10,
                                 text='The hole, the bag, and any creatures within a 10-foot '
                                      'radius are drawn there, destroying the portable hole '
                                      'and bag of holding in the process'),
                             whenPlacedWithinPairedItem=dict(
                                 effect='rift',
                                 text='Bag and hole alike are sucked into the void and '
                                      'forever lost')),
                source=source(PROSE, line=i), resolution='supported-workflow'))
            item['resolution'] = 'supported-workflow'


def link_wondrous_powers(items, lines, source):
    """Type the wondrous powers the engine vocabulary supports (audit gap 5).

    Second slice over the adjudication tail: items whose
    prose maps onto the timed-power transaction, command-word payloads, or
    immunity grants, and — since the mount-slot relation resolved
    (campaign ruling, 2026-12-06) — the horseshoes pair, whose footwear
    occupies the recorded mount's 'hooves' slot with caller-applied world
    statistics. UNTYPED-ENTRIES.md remains the adjudication
    list. Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=4):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=4):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['resolution'] = 'supported-workflow'
        return item, line

    def power(power_id, action, *, daily=None, **payload):
        return dict(id=power_id, action=action, dailyLimit=daily,
                    activation='command-word', payload=payload)

    # At-will command: boots of levitation — on command, levitate as the
    # spell; the per-activation cap is the spell's duration cap at CL 3rd
    # (3 minutes).
    item, line = typed('magic:wondrous:boots-of-levitation', 'Boots of Levitation',
                       'On command, these leather boots allow the wearer to levitate as if '
                       'she had cast levitate on herself', 'CL 3rd')
    item['allowedSlotIds'] = ['feet']
    item['timedPower'] = dict(spellId='levitate', atWill=True, unit='minute',
                              maxDurationPerUse=3, source=source(file, line=line))

    # Pooled daily budget: slippers of spider climbing — spider climb
    # equivalence for 10 minutes per day, split as the wearer chooses.
    item, line = typed('magic:wondrous:slippers-of-spider-climbing',
                       'Slippers of Spider Climbing',
                       'enable movement on vertical surfaces or even upside down along '
                       'ceilings, leaving the wearer\'s hands free', 'Her speed is 20 feet',
                       'Severely slippery surfaces', 'The slippers can be used for 10 '
                       'minutes per day, split up as the wearer chooses', 'CL 4th')
    item['allowedSlotIds'] = ['feet']
    item['timedPower'] = dict(spellId='spider-climb', action='free',
                              budget=dict(unit='minute', amount=10, per='day'),
                              consecutiveRequired=False,
                              slipperySurfacesDefeat=True,
                              source=source(file, line=line))

    # Daily command powers with instantaneous world effects: the activation
    # transaction records the use and the caller resolves the travel/blast
    # through the typed travel and damage paths (the thunderclap precedent).
    item, line = typed('magic:wondrous:cape-of-the-mountebank', 'Cape of the Mountebank',
                       'allows the wearer to use the magic of the dimension door spell once '
                       'per day', 'he leaves behind a cloud of smoke', 'CL 9th')
    item['allowedSlotIds'] = ['shoulders']
    item['commandWordPowers'] = [power(
        'dimension-door', 'standard', daily=1, comparableTo='dimension-door',
        smokeCloud=True, travelResolution='caller-adjudicated')]

    item, line = typed('magic:wondrous:boots-of-teleportation', 'Boots of Teleportation',
                       'may teleport three times per day, exactly as if he had cast the '
                       'spell of the same name', 'CL 9th')
    item['allowedSlotIds'] = ['feet']
    item['commandWordPowers'] = [power(
        'teleport', 'standard', daily=3, comparableTo='teleport',
        travelResolution='caller-adjudicated')]

    item, line = typed('magic:wondrous:helm-of-teleportation', 'Helm of Teleportation',
                       'may teleport three times per day, exactly as if he had cast the '
                       'spell of the same name', 'CL 9th')
    item['allowedSlotIds'] = ['head']
    item['commandWordPowers'] = [power(
        'teleport', 'standard', daily=3, comparableTo='teleport',
        travelResolution='caller-adjudicated')]

    # Amulet of the planes: no use cap; the DC 15 Intelligence check is the
    # activation gate and the failure table rides the payload.
    item, line = typed('magic:wondrous:amulet-of-the-planes', 'Amulet of the Planes',
                       'The amulet allows its wearer to utilize plane shift',
                       'The user must make a DC 15 Intelligence check',
                       'the amulet transports her and all those traveling with her to a '
                       'random location on that plane (01–60 on d%) or to a random plane '
                       '(61–100)', 'CL 15th', span=6)
    item['allowedSlotIds'] = ['throat']
    item['commandWordPowers'] = [power(
        'plane-shift', 'standard', comparableTo='plane-shift',
        activationCheck=dict(ability='int', dc=15),
        onFailure=dict(roll='d%', randomLocationOnIntendedPlane='01–60',
                       randomPlane='61–100'),
        travelResolution='caller-adjudicated')]

    # Lantern of revealing: while lit (a toggle), the area reveals
    # invisibility as the purge spell within 25 feet.
    item, line = typed('magic:wondrous:lantern-of-revealing', 'Lantern of Revealing',
                       'operates as a normal hooded lantern', 'While it is lit, it also '
                       'reveals all invisible creatures and objects within 25 feet of it, '
                       'just like the spell invisibility purge', 'CL 5th')
    item['commandWordPowers'] = [power(
        'lit', 'standard', toggle=True, comparableTo='invisibility-purge',
        revealInvisibleRadiusFt=25, requiresLit=True)]

    # Stone of alarm: affixes to an object and screeches when a stranger
    # touches it — the typed alarm operation, custom trigger.
    item, line = typed('magic:wondrous:stone-of-alarm', 'Stone of Alarm',
                       'when given the command word, affixes itself to any object',
                       'If that object is touched thereafter by anyone who does not first '
                       'speak that same command word, the stone emits a piercing screech '
                       'for 1 hour that can be heard up to a quarter-mile away',
                       'CL 3rd')
    item['commandWordPowers'] = [power(
        'affix', 'standard', comparableTo='alarm', affixesToObject=True,
        trigger=dict(anyoneTouchesExceptCommandWordSpeaker=True),
        screech=dict(duration=dict(unit='hour', amount=1), audibleRadius='quarter-mile'))]

    # Wind fan: gust of wind once per day safely; extra uses carry the
    # transcribed cumulative tear risk, which stays caller-adjudicated.
    item, line = typed('magic:wondrous:wind-fan', 'Wind Fan',
                       'causes the fan to generate air movement duplicating a gust of wind '
                       'spell', 'The fan can be used once per day with no risk',
                       'there is a 20% cumulative chance per usage during that day that '
                       'the device tears into useless, nonmagical tatters', 'CL 5th')
    item['commandWordPowers'] = [power(
        'gust', 'standard', daily=1, comparableTo='gust-of-wind',
        riskProfile=dict(extraUseTearChancePercentPerUse=20,
                         outcome='tears into useless, nonmagical tatters'),
        riskResolution='caller-adjudicated')]

    # Immunity grants: the two periapts on the throat slot; the effect tags
    # mirror the typed condition families.
    item, line = typed('magic:wondrous:periapt-of-health', 'Periapt of Health',
                       'immune to disease, including supernatural diseases', 'CL 5th')
    item['allowedSlotIds'] = ['throat']
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='immunity', effectTag='disease',
                                    includesSupernatural=True,
                                    id='magic:wondrous:periapt-of-health:immunity')))

    item, line = typed('magic:wondrous:periapt-of-proof-against-poison',
                       'Periapt of Proof against Poison',
                       'The wearer is immune to poison, although poisons still active when '
                       'the periapt is first donned still run their course', 'CL 5th')
    item['allowedSlotIds'] = ['throat']
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='immunity', effectTag='poison',
                                    note='poisons already in the wearer\'s system when '
                                         'donned still run their course',
                                    id='magic:wondrous:periapt-of-proof-against-poison:'
                                       'immunity')))

    # Wings of flying: on command the cloak becomes wings granting fly at
    # speed 60 (good). At will (no daily cap stated); the per-activation cap
    # is the fly spell's duration at the item's own CL 10th — 10 minutes —
    # per the boots-of-levitation precedent.
    item, line = typed('magic:wondrous:wings-of-flying', 'Wings of Flying',
                       'When the wearer speaks the command word, the cloak turns into a pair '
                       'of bat or bird wings that empower her to fly with a speed of 60 feet '
                       '(good maneuverability)', 'CL 10th')
    item['allowedSlotIds'] = ['shoulders']
    item['timedPower'] = dict(spellId='fly', atWill=True, unit='minute', maxDurationPerUse=10,
                              capNote='the per-activation cap is the fly spell duration at '
                                      'the item\'s CL 10th (1 minute per level)',
                              noConcentrationRequired=True,
                              source=source(file, line=line))

    # Hat of disguise: alter her appearance as with disguise self, at will;
    # the per-activation cap is the disguise self spell duration at the
    # item's own CL 1st — 10 minutes.
    item, line = typed('magic:wondrous:hat-of-disguise', 'Hat of Disguise',
                       'This apparently normal hat allows its wearer to alter her appearance '
                       'as with a disguise self spell',
                       'the hat can be changed to appear as a comb, ribbon, headband, cap, '
                       'coif, hood, helmet, and so on', 'CL 1st')
    item['allowedSlotIds'] = ['head']
    item['timedPower'] = dict(spellId='disguise-self', atWill=True, unit='minute',
                              maxDurationPerUse=10,
                              capNote='the per-activation cap is the disguise self spell '
                                      'duration at the item\'s CL 1st (10 minutes per level)',
                              source=source(file, line=line))

    # The horseshoes type on the resolved mount-slot relation (campaign
    # ruling, 2026-12-06): footwear occupies the recorded mount's 'hooves'
    # slot, and the mount is world state — the profile carries the caller's
    # application facts rather than sheet numbers no mount sheet consumes.
    item, line = typed('magic:wondrous:horseshoes-of-speed', 'Horseshoes of Speed',
                       'These iron shoes come in sets of four like ordinary horseshoes',
                       'When affixed to an animal\'s hooves, they increase the animal\'s base '
                       'land speed by 30 feet; this counts as an enhancement bonus',
                       'As with other effects that increase speed, jumping distances increase '
                       'proportionally',
                       'All four shoes must be worn by the same animal for the magic to be '
                       'effective')
    item['allowedSlotIds'] = ['hooves']
    item['mountWearerProfile'] = dict(
        slot='hooves', shoeCount=4,
        speedEnhancementBonus=30, appliesTo='the mount\'s base land speed',
        bonusType='enhancement',
        jumpingDistancesIncreaseProportionally=True,
        resolution='caller applies the speed to the mount\'s world statistics — mounts are '
                   'world state, and no mount sheet consumes numbers',
        source=source(file, line=line))

    item, line = typed('magic:wondrous:horseshoes-of-a-zephyr', 'Horseshoes of a Zephyr',
                       'These four iron shoes are affixed like normal horseshoes',
                       'They allow a horse to travel without actually touching the ground',
                       'The horse must still run above (always around 4 inches above) a '
                       'roughly horizontal surface',
                       'nonsolid or unstable surfaces can be crossed, and that movement is '
                       'possible without leaving tracks on any sort of ground',
                       'The horse moves at its normal base land speed',
                       'All four shoes must be worn by the same animal for the magic to be '
                       'effective')
    item['allowedSlotIds'] = ['hooves']
    item['mountWearerProfile'] = dict(
        slot='hooves', shoeCount=4,
        noTouchFlight=dict(inchesAboveSurface=4, surface='roughly horizontal',
                           crossesNonsolidAndUnstableSurfaces=True, leavesNoTracks=True),
        speed='the mount\'s normal base land speed',
        resolution='caller applies the no-touch travel to the mount\'s world statistics — '
                   'mounts are world state, and no mount sheet consumes numbers',
        source=source(file, line=line))

    # Recorded stays: the 6x9 carpet — flagged broken (a known edition mistake).
    _stays = (
        ('magic:wondrous:carpet-of-flying-6-ft-by-9-ft', 'Carpet of Flying',
         'flagged broken — a known mistake for this edition (owner ruling 2026-12-06): '
         'the canon capacity table lists three sizes, so the 6-ft-by-9-ft market row '
         'carries no capacity/speed row and none is awaited'),
    )
    for key, name, reason in _stays:
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Stay already typed: {key}')
        item['stayReason'] = reason
        item['knownEditionMistake'] = True
        if item.get('descriptionFamilyId') is None:
            line, prose = entry(name, span=4)
            item['stayReasonSource'] = source(file, line=line)


def link_summon_items(items, lines, source):
    """Type the figurine, stone horse, and bag-of-tricks summon machines.

    The engine's transform machine (tools/item_summons.py) owns the
    statue/creature state, rolling-window budgets on the resolved ruling,
    per-use caps, the goats' cooldown, the lions' death lock, the owl's
    destruction counter, and the bag's ten-draw weekly budget. Creature
    ids validate against companions.creaturesById; the ebony fly names the
    hippogriff statistics it borrows (not in the registry). The marble
    elephant and the goat of travail carry monthly windows on the resolved
    month convention (pending-rules.md, 2026-12-06): fixed 30-day months,
    uses counted within the current month.
    Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=4):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=4):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['resolution'] = 'supported-workflow'
        return item, line

    def figurine(**spec):
        return dict(kind='figurine', **spec)

    creatures = set()
    from .core_cache import load_core  # noqa: F401  (companions read via core passed in? keep local)
    # Creature validation happens at animate time; profiles carry ids verbatim.

    W = _WEEK_SECONDS = 604800

    # --- figurines of wondrous power (the shared prose) ---
    typed('magic:wondrous:figurine-of-wondrous-power-bronze-griffon', 'Bronze Griffon',
          'acts in all ways like a normal griffon under the command of its possessor',
          'used twice per week for up to 6 hours per use', 'CL 11th', span=4)
    items['magic:wondrous:figurine-of-wondrous-power-bronze-griffon']['figurineProfile'] = figurine(
        creatureId='griffon', window=dict(uses=2, seconds=W), maxDurationHours=6,
        understandsCommon=True)
    typed('magic:wondrous:figurine-of-wondrous-power-ebony-fly', 'Ebony Fly',
          'the size of a pony and has all the statistics of a hippogriff but can make no '
          'attacks', 'used three times per week for up to 12 hours per use', 'CL 11th',
          span=4)
    items['magic:wondrous:figurine-of-wondrous-power-ebony-fly']['figurineProfile'] = figurine(
        statsFrom='hippogriff (not in the creature registry — the caller supplies the '
                  'statistics)', noAttacks=True, ponySized=True,
        window=dict(uses=3, seconds=W), maxDurationHours=12, understandsCommon=True)
    typed('magic:wondrous:figurine-of-wondrous-power-golden-lions', 'Golden Lions',
          'come in pairs', 'become normal adult male lions',
          'cannot be brought back from statuette form for one full week',
          'used once per day for up to 1 hour', 'CL 11th', span=4)
    items['magic:wondrous:figurine-of-wondrous-power-golden-lions']['figurineProfile'] = figurine(
        creatureId='lion', pairCount=2, window=dict(uses=1, unit='day', seconds=86400),
        maxDurationHours=1, deathLockSeconds=W, understandsCommon=True)
    typed('magic:wondrous:figurine-of-wondrous-power-onyx-dog', 'Onyx Dog',
          'the same properties as a riding dog', 'endowed with an Intelligence of 8, can '
          'communicate in Common', 'has the scent ability and adds +4 to its Spot and '
          'Search checks', 'It has 60-foot darkvision, and it can see invisibility',
          'used once per week for up to 6 hours', 'It obeys only its owner',
          'CL 11th', span=4)
    items['magic:wondrous:figurine-of-wondrous-power-onyx-dog']['figurineProfile'] = figurine(
        creatureId='dog-riding', window=dict(uses=1, seconds=W), maxDurationHours=6,
        creatureFacts=dict(intelligence=8, speaksCommon=True, scent=True,
                           spotSearchBonus=4, darkvisionFt=60, seesInvisibility=True,
                           obeysOnlyItsOwner=True))
    typed('magic:wondrous:figurine-of-wondrous-power-obsidian-steed', 'Obsidian Steed',
          'Treat it as a heavy warhorse with the following additional powers usable once '
          'per round at will: overland flight, plane shift, and ethereal jaunt',
          'if the rider is of good alignment, the steed is 10% likely per use to carry him '
          'to the lower planes and then return to its statuette form',
          'used once per week for one continuous period of up to 24 hours',
          'its rider and his gear follow suit', 'CL 15th', span=6)
    items['magic:wondrous:figurine-of-wondrous-power-obsidian-steed']['figurineProfile'] = figurine(
        creatureId='warhorse-heavy', window=dict(uses=1, seconds=W), maxDurationHours=24,
        continuousOnly=True,
        atWillPowers=['overland flight', 'plane shift', 'ethereal jaunt'],
        atWillPowersPerRound=True, riderAndGearFollowSuit=True,
        goodRiderMishap=dict(chancePercentPerUse=10, outcome='carried to the lower planes '
                             'and returns to its statuette form'))
    typed('magic:wondrous:figurine-of-wondrous-power-serpentine-owl', 'Serpentine Owl',
          'either a normal-sized horned owl or a giant owl according to the command word '
          'used', 'The transformation can take place once per day, with a maximum duration '
          'of 8 continuous hours',
          'after three transformations into giant owl form, the statuette loses all its '
          'magical properties',
          'communicates with its owner by telepathic means', 'CL 11th',
          span=4)
    items['magic:wondrous:figurine-of-wondrous-power-serpentine-owl']['figurineProfile'] = figurine(
        window=dict(uses=1, unit='day', seconds=86400), maxDurationHours=8,
        forms=dict(normal='owl', giant='owl-giant'), destruction=dict(form='giant-owl',
                                                                      limit=3),
        telepathicBondWithOwner=True, understandsCommon=True)
    typed('magic:wondrous:figurine-of-wondrous-power-silver-raven', 'Silver Raven',
          'turns into a raven on command (but it retains its metallic consistency, which '
          'gives it hardness 10)', 'bearing a message just like a creature affected by an '
          'animal messenger spell',
          'It can maintain its nonfigurine status for only 24 hours per week, but the '
          'duration need not be continuous', 'CL 6th',
          span=4)
    items['magic:wondrous:figurine-of-wondrous-power-silver-raven']['figurineProfile'] = figurine(
        creatureId='raven', pooled=dict(hours=24, windowSeconds=W), maxDurationHours=24,
        metallicConsistency=dict(hardness=10), messageFlightComparableTo='animal-messenger',
        understandsCommon=True)

    # --- ivory goats: the trio — travail on the resolved month window ---
    item, line = typed('magic:wondrous:figurine-of-wondrous-power-ivory-goats',
                       'Ivory Goats', 'come in threes',
                       'a speedy and enduring mount equal to that of a heavy horse in every '
                       'way except appearance',
                       'The goat can travel for a maximum of one day each week—continuously '
                       'or in any combination of periods totaling 24 hours',
                       'it returns to its statuette form for not less than one day before '
                       'it can again be used', 'CL 11th', span=8)
    item['figurineProfile'] = figurine(functionsById={
        'goat-of-traveling': dict(
            creatureId='horse-heavy', appearsAs='a heavy horse, goat-shaped',
            pooled=dict(hours=24, windowSeconds=W), maxDurationHours=24,
            cooldownSeconds=86400, understandsCommon=True),
        'goat-of-travail': dict(
            window=dict(uses=1, unit='month'), maxDurationHours=12,
            statsFrom='nightmare (not in the creature registry — the caller supplies the '
                      'statistics) plus a pair of horns (1d8+4 each)',
            creatureFacts=dict(largerThanABull=True, hornsDamage='1d8+4',
                               chargeHornsOnly=dict(extraDamagePerAttack=6))),
        'goat-of-terror': dict(
            creatureId='warhorse-light', appearsAs='a destrier-like mount',
            window=dict(uses=1, seconds=2 * W), maxDurationHours=3,
            riderWeapons=['+3 heavy lance', '+5 longsword'],
            fearAura=dict(comparableTo='fear', radiusFt=30,
                          will=dict(dc=16, mode='partial'), when='ridden in an attack'),
            understandsCommon=True)})

    # --- stone horses: animate once, no revert cycle, repair profile ---
    for slug, name, creature, price in (('stone-horse-courser', 'Courser',
                                         'horse-heavy', '10,000 gp'),
                                        ('stone-horse-destrier', 'Destrier',
                                         'warhorse-heavy', '14,800 gp')):
        typed('magic:wondrous:' + slug, name,
              'the statistics of a heavy ' + ('horse' if slug.endswith('courser')
                                             else 'warhorse'),
              'hardness 10', 'CL 14th', span=4)
        items['magic:wondrous:' + slug]['figurineProfile'] = figurine(
            creatureId=creature, noRevertCycle=True, hardnessWhenAnimated=10,
            carriesLbTirelessly=1000, neverRestsOrFeeds=True,
            repair=dict(stoneToFleshThenHealNormally=True,
                        gemFeeding=dict(inStoneForm=True, hitPointsPer=1, gpPerPoint=50)))

    # --- bags of tricks ---
    tables = {
        'gray': [(1, 30, 'bat'), (31, 60, 'rat'), (61, 75, 'cat'), (76, 90, 'weasel'),
                 (91, 100, 'badger')],
        'rust': [(1, 30, 'wolverine'), (31, 60, 'wolf'), (61, 85, 'boar'),
                 (86, 100, 'bear-black')],
        'tan': [(1, 30, 'bear-brown'), (31, 60, 'lion'), (61, 80, 'warhorse-heavy'),
                (81, 90, 'tiger'), (91, 100, 'rhinoceros')],
    }
    # One shared entry carries all three kinds: the construction line lists
    # each CL and price parenthetically.
    for kind, cl_guard, price_guard in (('gray', 'CL 3rd (gray)', '900 gp (gray)'),
                                        ('rust', '5th (rust)', '3,000 gp (rust)'),
                                        ('tan', '9th (tan)', '6,300 gp (tan)')):
        item, line = typed('magic:wondrous:bag-of-tricks-' + kind, 'Bag of Tricks',
                           'anyone reaching into the bag feels a small, fuzzy ball',
                           'tossed up to 20 feet away, it turns into an animal',
                           'serves the character who drew it from the bag for 10 minutes '
                           '(or until slain or ordered back into the bag), at which point '
                           'it disappears',
                           'only one may exist at a time',
                           'Up to ten animals can be drawn from the bag each week',
                           cl_guard, price_guard, span=10)
        rows = [dict(min=lo, max=hi, creatureId=cid) for lo, hi, cid in tables[kind]]
        known = [r['creatureId'] for r in rows]
        item['bagProfile'] = dict(
            kind=kind, table=rows, tossRangeFt=20,
            fixedDurationSeconds=600, window=dict(uses=10, seconds=604800),
            obeysHandleAnimalCommands=True,
            note='the heavy warhorse appears with harness and tack and accepts the drawer '
                 'as a rider' if 'warhorse-heavy' in known else None)

    # Marble elephant: four uses per month for up to 24 hours each — the
    # monthly window on the resolved month convention (fixed 30-day months).
    item, line = typed('magic:wondrous:figurine-of-wondrous-power-marble-elephant',
                       'Marble Elephant', 'the statuette being about the size of a human hand',
                       'Upon utterance of the command word, a marble elephant grows to the '
                       'size and specifications of a true elephant',
                       'fully obedient to the figurine\'s owner, serving as a beast of burden, '
                       'a mount, or a combatant',
                       'used four times per month for up to 24 hours at a time', span=4)
    item['figurineProfile'] = figurine(
        creatureId='elephant', window=dict(uses=4, unit='month'), maxDurationHours=24)

    # --- the elemental commanding vessels ---
    # Four vessels share the prose shape: a consumed medium, summoning
    # words that take 1 full round, and a fixed elemental that arrives "in
    # all ways" as a summon monster equivalence. Only one elemental at a
    # time, and the new medium cannot be prepared until the first elemental
    # disappears (dispelled, dismissed, or slain). The stone's elemental
    # appears in 1d4 rounds. Creature ids resolve from
    # companions.summonCreaturesById (the summon machinery's registry).

    def vessel(key, name, element, caster_level, base_medium_id, mediums,
               gate_one, gate_new, *guards, appear_delay=None):
        item, line = typed(key, name, *guards, span=4)
        item['elementalVesselProfile'] = dict(
            kind='elemental-vessel', element=element, casterLevel=caster_level,
            summoningWords='The summoning words require 1 full round to speak',
            baseMediumId=base_medium_id, mediumsById=mediums,
            oneAtATime=True,
            newMediumGate=dict(requiresFirstGone=True,
                               reasons=['dispelled', 'dismissed', 'slain'],
                               text=gate_new),
            appearDelayDice=appear_delay,
            worldResolution='caller-side creature from companions.summonCreaturesById')

    fresh_water = dict(text='When the bowl is filled with fresh water, and certain words '
                            'are spoken, a Large water elemental appears',
                       summonSpellId='summon-monster-vi', creatureId='water-elemental-large')
    salt_water = dict(text='If salt water is used, the elemental is Huge rather than Large '
                           '(as if summon monster VII had been cast)',
                      summonSpellId='summon-monster-vii', creatureId='water-elemental-huge')
    vessel('magic:wondrous:bowl-of-commanding-water-elementals',
           'Bowl of Commanding Water Elementals', 'water', 13, 'fresh-water',
           {'fresh-water': fresh_water, 'salt-water': salt_water},
           'Only one elemental can be called at a time',
           'A new elemental requires the bowl to be filled with new water, which cannot '
           'happen until after the first elemental disappears (is dispelled, dismissed, '
           'or slain)',
           'When the bowl is filled with fresh water, and certain words are spoken, a Large '
           'water elemental appears', 'The summoning words require 1 full round to speak',
           'In all ways the bowl functions as the summon monster VI spell',
           'If salt water is used, the elemental is Huge rather than Large (as if summon '
           'monster VII had been cast)', 'Only one elemental can be called at a time',
           'which cannot happen until after the first elemental disappears (is dispelled, '
           'dismissed, or slain)', 'Strong conjuration; CL 13th')

    fire_medium = dict(text='When a fire is lit in the brazier and the proper summoning '
                            'words are spoken, a Large fire elemental appears',
                       summonSpellId='summon-monster-vi', creatureId='fire-elemental-large')
    brimstone = dict(text='If brimstone is added, the elemental is Huge instead of Large, '
                          'and the brazier works as a summon monster VII spell',
                     summonSpellId='summon-monster-vii', creatureId='fire-elemental-huge')
    vessel('magic:wondrous:brazier-of-commanding-fire-elementals',
           'Brazier of Commanding Fire Elementals', 'fire', 13, 'fire',
           {'fire': fire_medium, 'brimstone': brimstone},
           'Only one elemental can be summoned at a time',
           'A new elemental requires a new fire, which cannot be lit until after the first '
           'elemental disappears (is dispelled, dismissed, or slain)',
           'When a fire is lit in the brazier and the proper summoning words are spoken, a '
           'Large fire elemental appears', 'The summoning words require 1 full round to speak',
           'In all ways the brazier functions as the summon monster VI spell',
           'If brimstone is added, the elemental is Huge instead of Large, and the brazier '
           'works as a summon monster VII spell', 'Only one elemental can be summoned at a time',
           'A new elemental requires a new fire, which cannot be lit until after the first '
           'elemental disappears (is dispelled, dismissed, or slain)',
           'Strong conjuration; CL 13th')

    incense = dict(text='If it is filled with incense and lit, summoning words spoken over '
                        'it summon forth a Large air elemental',
                   summonSpellId='summon-monster-vi', creatureId='air-elemental-large')
    meditation = dict(text='If incense of meditation is burned within the censer, the air '
                           'elemental is an elder air elemental instead (as if summon '
                           'monster IX had just been cast)',
                      summonSpellId='summon-monster-ix', creatureId='air-elemental-elder',
                      crossReferenceItemId='magic:wondrous:incense-of-meditation')
    vessel('magic:wondrous:censer-of-controlling-air-elementals',
           'Censer of Controlling Air Elementals', 'air', 17, 'incense',
           {'incense': incense, 'incense-of-meditation': meditation},
           'Only one elemental can be summoned at a time',
           'A new elemental requires a new piece of incense, which cannot be lit until after '
           'the first elemental disappears (is dispelled, dismissed, or slain)',
           'If it is filled with incense and lit, summoning words spoken over it summon forth '
           'a Large air elemental', 'The summoning words require 1 full round to speak',
           'In all ways the censer functions as the summon monster VI spell',
           'If incense of meditation is burned within the censer, the air elemental is an '
           'elder air elemental instead (as if summon monster IX had just been cast)',
           'Only one elemental can be summoned at a time',
           'A new elemental requires a new piece of incense, which cannot be lit until after '
           'the first elemental disappears (is dispelled, dismissed, or slain)',
           'Strong conjuration; CL 17th')

    earth_or_stone = dict(text='The possessor of such a stone need but utter a few words of '
                               'summoning, and a Huge earth elemental comes to the summoner',
                          summonSpellId='summon-monster-vii', creatureId='earth-elemental-huge')
    sand = dict(text='(If sand or rough, unhewn stone is the summoning medium, the elemental '
                     'that comes is Large instead, and the stone functions as the summon '
                     'monster VI spell.)',
                summonSpellId='summon-monster-vi', creatureId='earth-elemental-large')
    vessel('magic:wondrous:stone-of-controlling-earth-elementals',
           'Stone of Controlling Earth Elementals', 'earth', 13, 'earth-or-stone',
           {'earth-or-stone': earth_or_stone, 'sand-or-unhewn-stone': sand},
           'Only one elemental can be summoned at a time',
           'A new elemental requires a new patch of earth or stone, which cannot be accessed '
           'until after the first elemental disappears (is dispelled, dismissed, or slain)',
           'The possessor of such a stone need but utter a few words of summoning, and a Huge '
           'earth elemental comes to the summoner',
           'The summoning words require 1 full round to speak, and in all ways the stone '
           'functions as the summon monster VII spell',
           '(If sand or rough, unhewn stone is the summoning medium, the elemental that comes '
           'is Large instead, and the stone functions as the summon monster VI spell.)',
           'The elemental appears in 1d4 rounds', 'Only one elemental can be summoned at a time',
           'A new elemental requires a new patch of earth or stone, which cannot be accessed '
           'until after the first elemental disappears (is dispelled, dismissed, or slain)',
           'Strong conjuration; CL 13th',
           appear_delay=dict(dice='1d4', unit='round',
                             text='The elemental appears in 1d4 rounds'))


def link_wondrous_containers(items, lines, source):
    """Type the portable hole, completing the container family.

    The bags of holding, handy haversack, and efficient quiver typed in
    link_wondrous; the hole closes the family with its space, air, and the
    rupture pair shared with the bag. The cloth's own weight is unstated in
    prose and its contents add none ("the cloth does not accumulate weight
    even if its hole is filled"), so the hole stamps weight 0. Volume limits
    and creature air stay caller facts — no ledger item carries volume data
    and creatures are not ledger items. Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    prefix = 'Glove of Storing:'
    glove_line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
    glove_prose = ' '.join(lines(file)[glove_line - 1:glove_line + 4])
    for phrase in ('On command, one item held in the hand wearing the glove disappears',
                   'The item can weigh no more than 20 pounds and must be able to be '
                   'held in one hand',
                   'While stored, the item has negligible weight',
                   'With a snap of the fingers wearing the glove, the item reappears',
                   'A glove can only store one item at a time',
                   'Storing or retrieving the item is a free action',
                   'The item is held in stasis and shrunk down so small within the '
                   'palm of the glove that it cannot be seen',
                   'Spell durations are not suppressed, but continue to expire',
                   'the stored item appears instantly'):
        if phrase not in glove_prose:
            raise ValueError(f'Glove of Storing source changed: missing {phrase!r}')
    glove = items['magic:wondrous:glove-of-storing']
    if glove.get('resolution') != 'reference-only':
        raise ValueError('Item already typed or stayed: magic:wondrous:glove-of-storing')
    glove['containerProfile'] = dict(
        compartments=[dict(compartmentId='palm', contentsCountLimit=1,
                           contentsWeightLimitLb=20,
                           itemShape='able to be held in one hand',
                           requiresHeldInWearingHand=True)],
        contentsCountTowardCarriedWeight=False,
        retrieval=dict(action='free', provokesAttackOfOpportunity=False,
                       text='Storing or retrieving the item is a free action',
                       retrieveText='With a snap of the fingers wearing the glove, '
                                    'the item reappears'),
        stasis=dict(text='The item is held in stasis and shrunk down so small within '
                         'the palm of the glove that it cannot be seen',
                    spellDurationsContinue=True,
                    suppressedOrDispelled='the stored item appears instantly'),
        oneItemAtATimeText='A glove can only store one item at a time',
        heldInWearingHand='the caller adjudicates the held-in-the-wearing-hand gate '
                          'from the prose',
        source=source(PROSE, line=glove_line), resolution='supported-workflow')
    glove['resolution'] = 'supported-workflow'

    prefix = 'Portable Hole:'
    line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
    prose = ' '.join(lines(file)[line - 1:line + 5])
    for phrase in ('When opened fully, a portable hole is 6 feet in diameter',
                   'it causes an extradimensional space 10 feet deep to come into being',
                   'It contains enough air to supply one Medium creature or two Small '
                   'creatures for 10 minutes',
                   'The cloth does not accumulate weight even if its hole is filled',
                   'Each portable hole opens on its own particular nondimensional space',
                   'Both the bag and the cloth are sucked into the void and forever lost',
                   'The hole, the bag, and any creatures within a 10-foot radius are '
                   'drawn there'):
        if phrase not in prose:
            raise ValueError(f'portable hole source changed: missing {phrase!r}')
    item = items['magic:wondrous:portable-hole']
    if item.get('resolution') != 'reference-only':
        raise ValueError('Item already typed: portable hole')
    item['weightLb'] = 0
    item['containerProfile'] = dict(
        space=dict(diameterFt=6, depthFt=10, foldsTo='as small as a pocket handkerchief'),
        pickedUpFromInsideOrOut=True, entranceDisappearsContentsRemain=True,
        opensOnItsOwnNondimensionalSpace=True,
        air=dict(oneMediumOrTwoSmallCreaturesForMinutes=10),
        contentsCountTowardCarriedWeight=False,
        clothWeight=dict(ownWeightUnstated=True, contentsAddNoWeight=True),
        rupture=dict(pairedItemId='magic:wondrous:bag-of-holding',
                     whenPairedItemPlacedWithin=dict(
                         effect='rift',
                         text='Both the bag and the cloth are sucked into the void and '
                              'forever lost'),
                     whenPlacedWithinPairedItem=dict(
                         effect='gate', radiusFt=10,
                         text='The hole, the bag, and any creatures within a 10-foot radius '
                              'are drawn there, the portable hole and bag of holding being '
                              'destroyed in the process')),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'


def link_wondrous_consumables(items, lines, source):
    """Type the one-use consumables; the powders ride the item-as-unit ruling.

    Typed: three elixirs (timed doses with their compulsion facts), six
    feather tokens, the elemental gem, the bead of force, both candles (the
    invocation candle's 4-hour burn pool and gate, the truth candle's
    snuff-ruin rule), incense of meditation, sovereign glue, silversheen,
    and marvelous pigments; then the reduction's consumable slice — the five
    dusts, the salve of slipperiness, and the stone salve (the owner's
    item-as-unit ruling: one purchased item is one dose, superseding the
    earlier unstated-count stays), the robe of bones (its six registered
    undead figures detach as real, uncontrolled creatures), and the chime of
    interruption (the strike transaction with its once-per-10-minutes
    cooldown and 3-minute resonance window). Universal solvent keeps its
    recorded stay (per-item dose count unstated is not invented). Canon:
    WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def stayed(key, name, reason, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item['stayReason'] = reason

    def dose(key, name, duration, facts, *phrases, span=6):
        item, line = typed(key, name, *phrases, span=span)
        item['timedDose'] = dict(duration=duration, facts=facts, delivery='drink',
                                 consumes=True, actionPolicy='table-confirmed',
                                 source=source(PROSE, line=line))
        item['resolution'] = 'supported-workflow'

    dose('magic:wondrous:elixir-of-fire-breath', 'Elixir of Fire Breath',
         dict(unit='hour', amount=1),
         dict(blasts=3, damage='4d6', rangeFt=25,
              save=dict(kind='Reflex', dc=13, mode='half'),
              unusedBlasts='dissipate 1 hour after the liquid is consumed'),
         'He can breathe fire up to three times',
         'dealing 4d6 points of fire damage to a single target up to 25 feet away',
         'DC 13 Reflex save for half damage',
         'Unused blasts dissipate 1 hour after the liquid is consumed')
    dose('magic:wondrous:elixir-of-love', 'Elixir of Love',
         dict(unit='hour', dice='1d3'),
         dict(spellEquivalent='charm-person',
              target='the first creature the drinker sees after consuming the draft',
              drinkerLimit='humanoid of Medium or smaller size',
              save=dict(kind='Will', dc=14, mode='negates')),
         'become charmed with the first creature she sees after consuming the draft '
         '(as charm person—the drinker must be a humanoid of Medium or smaller size, '
         'Will DC 14 negates)',
         'The charm effects wear off in 1d3 hours')
    dose('magic:wondrous:elixir-of-truth', 'Elixir of Truth',
         dict(unit='minute', amount=10),
         dict(spellComparable='zone-of-truth',
              save=dict(kind='Will', dc=13, mode='negates'),
              secondarySave=dict(kind='Will', dc=13, per='question', keepsCompulsion=True),
              maxQuestionsPerRound=1, subtype='mind-affecting compulsion enchantment'),
         'forces the individual drinking it to say nothing but the truth for 10 '
         'minutes (Will DC 13 negates)',
         'with each question she is free to make a separate DC 13 Will save',
         'No more than one question can be asked each round',
         'This is a mind-affecting compulsion enchantment')

    # --- feather tokens: one family heading, one payload per token ---
    line, prose = entry('Feather Token', span=16)
    for phrase in ('Each token is usable once',):
        if phrase not in prose:
            raise ValueError(f'feather token source changed: missing {phrase!r}')
    tokens = {
        'anchor': 'magic:wondrous:feather-token-anchor',
        'bird': 'magic:wondrous:feather-token-bird',
        'fan': 'magic:wondrous:feather-token-fan',
        'swan-boat': 'magic:wondrous:feather-token-swan-boat',
        'tree': 'magic:wondrous:feather-token-tree',
        'whip': 'magic:wondrous:feather-token-whip',
    }
    guards = {
        'anchor': 'moor a craft in water so as to render it immobile for up to one day',
        'bird': 'deliver a small written message unerringly to a designated target as '
                'would a carrier pigeon',
        'fan': 'propel one ship (about 25 mph)',
        'swan-boat': 'swanlike boat capable of moving on water at a speed of 60 feet',
        'tree': 'great oak to spring into being',
        'whip': 'wields itself against any opponent desired just like a dancing weapon',
    }
    payloads = {
        'anchor': dict(effect='renders the moored craft immobile', duration=dict(unit='day', amount=1)),
        'bird': dict(effect='carries a small written message unerringly to a designated '
                            'target, as a carrier pigeon', duration='as long as it takes '
                            'to carry the message'),
        'fan': dict(effect='a huge flapping fan: a breeze propelling one ship at about '
                           '25 mph, not cumulative with existing wind; can lessen '
                           'existing winds into relative calm (wave size unaffected)',
                    duration=dict(unit='hour', amount=8), doesNotFunctionOnLand=True),
        'swan-boat': dict(effect='a swanlike boat moving on water at 60 feet; carries '
                                 'eight horses and gear or thirty-two Medium characters '
                                 'or any equivalent combination',
                          duration=dict(unit='day', amount=1)),
        'tree': dict(effect='a great oak springs into being: 5-foot diameter trunk, '
                            '60-foot height, 40-foot top diameter',
                     duration='instantaneous'),
        'whip': dict(effect='a huge leather whip wielding itself like a dancing weapon: '
                            '+10 base attack bonus, 1d6+1 damage, +1 enhancement on '
                            'attack and damage, a free grapple attack (+15 attack bonus) '
                            'on a hit',
                     duration=dict(unit='hour', amount=1, maximum=True)),
    }
    window = lines(file)[line:line + 16]
    for slug, key in tokens.items():
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed: {key}')
        name = {'swan-boat': 'Swan Boat'}.get(slug, slug.replace('-', ' ').capitalize())
        offsets = [i for i, row in enumerate(window) if row.startswith(name + ':')]
        if not offsets or guards[slug] not in ' '.join(window):
            raise ValueError(f'{key} source changed: missing {guards[slug]!r}')
        item['consumableProfile'] = dict(kind='token', usableOnce=True,
                                         payload=payloads[slug],
                                         source=source(PROSE, line=line + offsets[0] + 1))
        item['resolution'] = 'supported-workflow'

    # --- elemental gem, bead of force ---
    item, line = typed('magic:wondrous:elemental-gem', 'Elemental Gem',
                       'attuned to a specific Elemental Plane (Air, Earth, Fire, or Water)',
                       'When the gem is crushed, smashed, or broken (a standard action), '
                       'a Large elemental appears as if summoned by a summon nature\'s '
                       'ally spell',
                       'The elemental is under the control of the creature that broke '
                       'the gem', span=8)
    item['consumableProfile'] = dict(
        kind='gem', payload=dict(size='Large', appearance='as if summoned by a summon '
                                 'nature\'s ally spell', comparableTo='summon-natures-ally-v',
                                 control='under the control of the creature that broke the gem'),
        attunements=[dict(attunementId='air', coloration='transparent'),
                     dict(attunementId='earth', coloration='light brown'),
                     dict(attunementId='fire', coloration='reddish orange'),
                     dict(attunementId='water', coloration='blue-green')],
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:bead-of-force', 'Bead of Force',
                       'You can throw it up to 60 feet with no range penalties',
                       'deals 5d6 points of force damage to all creatures within a '
                       '10-foot radius',
                       'It functions like a resilient sphere spell (Reflex DC 16 negates) '
                       'with a radius of 10 feet and a duration of 10 minutes',
                       'The explosion completely consumes the bead, making this a '
                       'one-use item', span=6)
    item['consumableProfile'] = dict(
        kind='bead', rangeFt=60,
        payload=dict(forceDamage='5d6', radiusFt=10,
                     sphere=dict(spellEquivalent='resilient-sphere',
                                 save=dict(kind='Reflex', dc=16, mode='negates'),
                                 radiusFt=10, duration=dict(unit='minute', amount=10),
                                 facts='impervious to all damage except a rod of '
                                       'cancellation, a rod of negation, disintegrate, or '
                                       'a targeted dispel magic; nothing passes through, '
                                       'inside or out; the subject breathes normally; the '
                                       'globe cannot be physically moved'),
                     oneUse=True),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'

    # --- candles ---
    item, line = typed('magic:wondrous:candle-of-invocation', 'Candle of Invocation',
                       'dedicated to one of the nine alignments',
                       'add a +2 morale bonus on attack rolls, saving throws, and skill '
                       'checks while within 30 feet of the flame',
                       'operates as if two levels higher for purposes of determining '
                       'spells per day',
                       'cast a gate spell, the respondent being of the same alignment as '
                       'the candle, but the taper is immediately consumed in the process',
                       'extinguish the candle simply by blowing it out',
                       'a candle burns for 4 hours', span=10)
    item['consumableProfile'] = dict(
        kind='candle', burnPoolSeconds=4 * 3600,
        alignmentAura=dict(moraleBonus=2, radiusFt=30,
                           appliesTo=['attack rolls', 'saving throws', 'skill checks'],
                           requires='same alignment as the burning candle'),
        clericalBoost=dict(effectiveLevels=2, appliesTo='spells per day during or just '
                           'prior to spell preparation; normal spells of the higher '
                           'level become castable while the candle burns'),
        gate=dict(consumesCandle=True, respondent='of the same alignment as the candle'),
        extinguishableByBlowing=True,
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:candle-of-truth', 'Candle of Truth',
                       'calls into place a zone of truth spell (Will DC 13 negates) in a '
                       '5-foot radius centered on the candle',
                       'The zone lasts for 1 hour, as the candle burns',
                       'If the candle is snuffed before that time, the effect is canceled '
                       'and the candle ruined', span=6)
    item['consumableProfile'] = dict(
        kind='candle', burnSeconds=3600,
        zone=dict(spellEquivalent='zone-of-truth', radiusFt=5,
                  save=dict(kind='Will', dc=13, mode='negates')),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'

    # --- incense, glue, silversheen, pigments ---
    item, line = typed('magic:wondrous:incense-of-meditation', 'Incense of Meditation',
                       'When a divine spellcaster lights a block of incense of meditation '
                       'and then spends 8 hours praying and meditating nearby',
                       'prepare all his spells as though affected by the Maximize Spell '
                       'feat', 'at their normal level, not at three levels higher',
                       'Each block of incense burns for 8 hours, and the effects persist '
                       'for 24 hours', span=8)
    item['consumableProfile'] = dict(
        kind='incense', requires='divine spellcaster',
        meditation=dict(unit='hour', amount=8),
        effect=dict(maximizeSpellAtNormalLevel=True,
                    note='spells prepared during the meditation are maximized at their '
                         'normal level, not three levels higher'),
        persistsHours=24, burnHours=8,
        spellcraftCheck=dict(dc=15, reveals='the special fragrance and pearly-hued '
                             'smoke while it burns'),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:sovereign-glue', 'Sovereign Glue',
                       'holds anywhere from 1 to 7 ounces of the stuff (1d8–1, minimum 1)',
                       'One ounce of this adhesive covers 1 square foot of surface, '
                       'bonding virtually any two substances together in a permanent union',
                       'The glue takes 1 round to set',
                       'If the objects are pulled apart (a move action) before that time '
                       'has elapsed, that application of the glue loses its stickiness '
                       'and is worthless',
                       'except when universal solvent is applied to the bond', span=8)
    item['consumableProfile'] = dict(
        kind='glue', ouncesRolled='1d8–1, minimum 1',
        ounce=dict(coversSqFt=1, setsInRounds=1, bond='permanent',
                   pullApartBeforeSet=dict(action='move', wastesApplication=True),
                   dissolvedBy='universal solvent'),
        flaskCoating='contained only in a flask coated with 1 ounce of salve of '
                     'slipperiness, renewed within 1 round of each pour',
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:silversheen', 'Silversheen',
                       'applied to a weapon as a standard action',
                       'give the weapon the properties of alchemical silver for 1 hour, '
                       'replacing the properties of any other special material it might have',
                       'One vial will coat a single melee weapon or 20 units of ammunition',
                       span=6)
    item['consumableProfile'] = dict(
        kind='coating',
        coating=dict(specialMaterial='alchemical silver',
                     duration=dict(unit='hour', amount=1),
                     replacesOtherSpecialMaterial=True),
        covers=dict(meleeWeapon=1, ammunitionUnits=20),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:marvelous-pigments', 'Marvelous Pigments',
                       'One pot of marvelous pigments is sufficient to create a '
                       '1,000-cubic-foot object by depicting it two-dimensionally over a '
                       '100-square-foot surface',
                       'It takes 10 minutes and a DC 15 Craft (painting) check',
                       'whose value does not exceed 2,000 gp', span=10)
    item['consumableProfile'] = dict(
        kind='pigments',
        creation=dict(volumeCuFt=1000, depictionSurfaceSqFt=100,
                      time=dict(unit='minute', amount=10),
                      check=dict(skill='Craft (painting)', dc=15)),
        limits=dict(onlyNormalInanimateObjects=True, noCreatures=True,
                    noMagicItems=True, valueGpLimit=2000,
                    valuableMaterialsAppearAs='tin, lead, paste, brass, bone, and other '
                                              'such inexpensive materials',
                    instantaneous=True),
        source=source(PROSE, line=line), resolution='supported-workflow')
    item['resolution'] = 'supported-workflow'

    # --- slice 2: the powders and salves type as item-as-unit consumables ---
    def powder(key, name, modes, *phrases, span=6):
        item, line = typed(key, name, *phrases, span=span)
        item['powderProfile'] = dict(
            modesById=modes, consumes=True, delivery='apply',
            actionPolicy='table-confirmed',
            countRuling='one purchased item is one dose — the item-as-unit ruling '
                        '(2026-12-06) supersedes the earlier unstated-count stay',
            source=source(PROSE, line=line))
        item['resolution'] = 'supported-workflow'

    powder('magic:wondrous:dust-of-appearance', 'Dust of Appearance',
           {'fling': dict(
               text='A single handful of this substance flung into the air coats '
                    'objects within a 10-foot radius',
               radiusFt=10, duration=dict(unit='minute', amount=5),
               facts=dict(makesInvisibleVisible=True, asSpell='faerie-fire',
                          negates=['blur', 'displacement'],
                          reveals=['figments', 'mirror images', 'projected images'],
                          hidePenalty=-30,
                          hidePenaltyText='takes a –30 penalty on its Hide checks'))},
           'A single handful of this substance flung into the air coats objects '
           'within a 10-foot radius',
           'making them visible even if they are invisible',
           'It likewise negates the effects of blur and displacement',
           'it works just like the faerie fire spell',
           'reveals figments, mirror images, and projected images for what they are',
           'takes a –30 penalty on its Hide checks',
           'The dust\'s effect lasts for 5 minutes')

    powder('magic:wondrous:dust-of-disappearance', 'Dust of Disappearance',
           {'apply': dict(
               text='A creature or object touched by it becomes invisible (as '
                    'greater invisibility)',
               duration=dict(unit='round', dice='2d6'),
               facts=dict(asSpell='greater-invisibility',
                          undetectableByMagic=['see invisibility', 'invisibility purge'],
                          revealedBy='magic:wondrous:dust-of-appearance',
                          otherDetection=['sound', 'smell'],
                          endText='The invisible creature doesn\'t know when the '
                                  'duration will end'))},
           'A creature or object touched by it becomes invisible (as greater '
           'invisibility)',
           'nor can they be detected by magical means, including see invisibility '
           'or invisibility purge',
           'Dust of appearance, however, does reveal people and objects made '
           'invisible by dust of disappearance',
           'such as sound and smell, also allow possible detection',
           'lasts for 2d6 rounds',
           'The invisible creature doesn\'t know when the duration will end')

    powder('magic:wondrous:dust-of-dryness', 'Dust of Dryness',
           {'dehydrate-water': dict(
               text='If it is thrown into water, a volume of as much as 100 gallons '
                    'is instantly transformed to nothingness',
               gallonsUpTo=100,
               pelletText='the dust becomes a marble-sized pellet, floating or '
                          'resting where it was thrown',
               releaseText='If this pellet is hurled down, it breaks and releases '
                           'the same volume of water',
               affectsOnlyText='The dust affects only water (fresh, salt, alkaline), '
                               'not other liquids'),
            'attack-water-elemental': dict(
                text='If the dust is employed against an elemental with the water '
                     'subtype, the creature must make a DC 18 Fortitude save or be '
                     'destroyed',
                requiresSubtype='water',
                save=dict(kind='Fortitude', dc=18, mode='destroyed'),
                damageText='5d6', damageEvenOnSaveSuccess=True)},
           'a volume of as much as 100 gallons is instantly transformed to nothingness',
           'the dust becomes a marble-sized pellet, floating or resting where it '
           'was thrown',
           'If this pellet is hurled down, it breaks and releases the same volume '
           'of water',
           'The dust affects only water (fresh, salt, alkaline), not other liquids',
           'the creature must make a DC 18 Fortitude save or be destroyed',
           'The dust deals 5d6 points of damage to the creature even if its saving '
           'throw succeeds')

    powder('magic:wondrous:dust-of-illusion', 'Dust of Illusion',
           {'apply': dict(
               text='Put dust of illusion on a creature, and that creature is '
                    'affected as if by a disguise self glamer',
               duration=dict(unit='hour', amount=2),
               facts=dict(asSpell='disguise-self',
                          envisioner='the individual who sprinkles the dust',
                          unwillingSave=dict(kind='Reflex', dc=11, mode='negates')))},
           'Put dust of illusion on a creature, and that creature is affected as '
           'if by a disguise self glamer',
           'with the individual who sprinkles the dust envisioning the illusion '
           'desired',
           'An unwilling target is allowed a DC 11 Reflex save to avoid the dust',
           'The glamer lasts for 2 hours')

    powder('magic:wondrous:dust-of-tracelessness', 'Dust of Tracelessness',
           {'dust-chamber': dict(
               text='Tossing a handful of this dust into the air causes a chamber '
                    'of up to 100 square feet of floor space to become as dusty, '
                    'dirty, and cobweb-laden as if it had been abandoned and '
                    'disused for a decade',
               floorSpaceSqFt=100,
               appearanceText='as dusty, dirty, and cobweb-laden as if it had been '
                              'abandoned and disused for a decade',
               instantaneous=True),
            'obliterate-trail': dict(
                text='A handful of dust sprinkled along a trail causes evidence of '
                     'the passage of as many as a dozen men and horses to be '
                     'obliterated for 250 feet back into the distance',
                creaturesLimitText='as many as a dozen men and horses',
                lengthFt=250, trackingDCIncrease=20,
                instantaneous=True, noLingeringAura=True)},
           'a chamber of up to 100 square feet of floor space to become as dusty, '
           'dirty, and cobweb-laden as if it had been abandoned and disused for '
           'a decade',
           'evidence of the passage of as many as a dozen men and horses to be '
           'obliterated for 250 feet back into the distance',
           'The results of the dust are instantaneous',
           'no magical aura lingers afterward from this use of the dust',
           'Survival checks made to track a quarry across an area affected by this '
           'dust have a DC 20 higher than normal')

    powder('magic:wondrous:salve-of-slipperiness', 'Salve of Slipperiness',
           {'anoint-self': dict(
               text='This substance provides a +20 competence bonus on all Escape '
                    'Artist checks',
               duration=dict(unit='hour', amount=8),
               facts=dict(escapeArtistBonus=dict(total=20, kind='competence'),
                          websDontAffect=True, magicRopesNoAvail=True,
                          wearOffText='The salve requires 8 hours to wear off '
                                      'normally, or it can be wiped off with an '
                                      'alcohol solution (even wine)')),
            'smear-area': dict(
                text='If it is smeared on a floor or on steps, the area should be '
                     'treated as a long-lasting grease spell',
                asSpell='grease', longLasting=True)},
           'provides a +20 competence bonus on all Escape Artist checks',
           'almost impossible to grapple such a character or to tie or chain him up',
           'such obstructions as webs (magical or otherwise) do not affect an '
           'anointed individual',
           'Magic ropes and the like do not avail against this salve',
           'If it is smeared on a floor or on steps, the area should be treated as '
           'a long-lasting grease spell',
           'The salve requires 8 hours to wear off normally, or it can be wiped off '
           'with an alcohol solution (even wine)',
           'Salve of slipperiness is needed to coat the inside of a container that '
           'is meant to hold sovereign glue')

    powder('magic:wondrous:stone-salve', 'Stone Salve',
           {'restore-petrified': dict(
               text='If an ounce of it is applied to the flesh of a petrified '
                    'creature, it returns the creature to flesh as the stone to '
                    'flesh spell',
               asSpell='stone-to-flesh',
               targetText='the flesh of a petrified creature'),
            'protect': dict(
                text='If an ounce of it is applied to the flesh of a nonpetrified '
                     'creature, it protects the creature as a stoneskin spell',
                asSpell='stoneskin',
                targetText='the flesh of a nonpetrified creature')},
           'If an ounce of it is applied to the flesh of a petrified creature, it '
           'returns the creature to flesh as the stone to flesh spell',
           'If an ounce of it is applied to the flesh of a nonpetrified creature, '
           'it protects the creature as a stoneskin spell',
           'Price 4,000 gp per ounce')

    # --- the remaining unstated-count stays ---
    unstated = ('per-item dose counts are unstated in prose — the '
                'salve-of-slipperiness ruling (not invented) holds')
    stayed('magic:wondrous:universal-solvent', 'Universal Solvent', unstated,
           'able to dissolve sovereign glue and tanglefoot bags')

    # --- the robe of bones: registered undead figures detach as real undead ---
    robe, line = typed(
        'magic:wondrous:robe-of-bones', 'Robe of Bones',
        'Only the wearer of the robe can see the embroidery and recognize them '
        'for the creatures they become, and detach them',
        'One figure can be detached each round',
        'Detaching a figure causes it to become an actual undead creature (see '
        'the list below)',
        'The skeleton or zombie is not under the control of the wearer of the '
        'robe, but may be subsequently commanded, rebuked, turned, or destroyed',
        'A newly created robe of bones always has two embroidered figures of each '
        'of the following undead',
        'Small goblin skeleton', 'Medium human commoner skeleton',
        'Medium wolf skeleton', 'Small goblin zombie',
        'Medium human commoner zombie', 'Medium wolf zombie',
        span=10)
    robe['figureProfile'] = dict(
        figuresById={
            'goblin-skeleton-small': dict(
                creatureId='goblin-skeleton-small', prose='Small goblin skeleton'),
            'human-commoner-skeleton-medium': dict(
                creatureId='human-commoner-skeleton-medium',
                prose='Medium human commoner skeleton'),
            'wolf-skeleton-medium': dict(
                creatureId='wolf-skeleton-medium', prose='Medium wolf skeleton'),
            'goblin-zombie-small': dict(
                creatureId='goblin-zombie-small', prose='Small goblin zombie'),
            'human-commoner-zombie-medium': dict(
                creatureId='human-commoner-zombie-medium',
                prose='Medium human commoner zombie'),
            'wolf-zombie-medium': dict(
                creatureId='wolf-zombie-medium', prose='Medium wolf zombie')},
        eachCount=2, detachAction='free', onePerRound=True,
        controlText='The skeleton or zombie is not under the control of the wearer '
                    'of the robe, but may be subsequently commanded, rebuked, '
                    'turned, or destroyed',
        spawnResolution='caller-side creature from companions.undeadCreaturesById',
        source=source(PROSE, line=line))
    robe['resolution'] = 'supported-workflow'

    # --- the chime of interruption: the strike transaction and its windows ---
    chime, line = typed(
        'magic:wondrous:chime-of-interruption', 'Chime of Interruption',
        'This instrument can be struck once every 10 minutes',
        'its resonant tone lasts for 3 full minutes',
        'no spell requiring a verbal component can be cast within a 30-foot radius '
        'of it',
        'unless the caster can make a Concentration check (DC 15 + the spell\'s '
        'level)')
    chime['chimeInterruptionProfile'] = dict(
        cooldownMinutes=10, resonanceMinutes=3, radiusFt=30, concentrationDCBase=15,
        concentrationDCPlusSpellLevel=True,
        gateText='no spell requiring a verbal component can be cast within a '
                 '30-foot radius of it unless the caster can make a Concentration '
                 'check (DC 15 + the spell\'s level)',
        source=source(PROSE, line=line))
    chime['resolution'] = 'supported-workflow'


def link_wondrous_instruments(items, lines, source):
    """Type the sounded and played instruments on the command-word machine.

    Typed: the two horns of blasting (the cone, the deafening, the
    crystalline overkill, the cumulative 20% explosion), the horn of fog,
    the horn of goodness/evil (the owner's alignment picks the circle;
    once per day), the horn of the tritons (three functions; once per day,
    three for a triton), the horn of Valhalla (four varieties on the d%
    table, the once-every-seven-days window, the prerequisite consequence,
    the summoned barbarians' construct nature and hour limit), the drums of
    panic, the harp of charming, the gem of brightness (three command
    words; the free light, the 1-charge ray, the 5-charge flare on the
    50-charge pool), the gem of seeing (30 rounds per day), the four pipes
    (haunting, pain, sewers, sounding), the eversmoking bottle (unstopper
    and reseal), and the robe of scintillating colors (10 rounds per day).
    Perform checks, the world effects (the fog, the summons, the sounds),
    and the explosion rolls stay caller-side; the payload records the prose
    facts the caller adjudicates from. Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def powers(item, line, *power_list):
        item['commandWordPowers'] = list(power_list)
        item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:horn-of-blasting', 'Horn of Blasting',
                       'deals 5d6 points of sonic damage to creatures within a '
                       '40-foot cone',
                       'deafened for 2d6 rounds',
                       'a DC 16 Fortitude save reduces the damage by half and negates '
                       'the deafening',
                       'Crystalline objects and creatures take 7d6 points of sonic '
                       'damage',
                       '(Will DC 16 negates)',
                       '20% cumulative chance with each extra use',
                       'explodes and deals 10d6 points of damage to the person '
                       'sounding it',
                       span=8)
    powers(item, line, dict(
        id='sonic-blast', action=None, activation='command word',
        payload=dict(sonicDamage='5d6', coneFt=40,
                     deafened=dict(text='deafened for 2d6 rounds'),
                     save=dict(kind='Fortitude', dc=16,
                               mode='reduces the damage by half and negates the '
                                    'deafening'),
                     crystalline=dict(damage='7d6', noSaveUnlessHeldWornOrCarried=True,
                                      save=dict(kind='Will', dc=16, mode='negates')),
                     cumulativeExplosion=dict(chancePct=20, perExtraUsePerDay=True,
                                              damageToSounding='10d6'))))

    item, line = typed('magic:wondrous:horn-of-blasting-greater',
                       'Horn of Blasting, Greater',
                       'deals 10d6 points of sonic damage',
                       'stuns creatures for 1 round',
                       'deafens them for 4d6 rounds',
                       'a DC 19 Fortitude reduces the damage by half and negates the '
                       'stunning and deafening',
                       'Crystalline objects take 16d6 points of sonic damage',
                       '20% cumulative chance of exploding')
    powers(item, line, dict(
        id='sonic-blast', action=None, activation='command word',
        payload=dict(sonicDamage='10d6',
                     stunned=dict(text='stuns creatures for 1 round'),
                     deafened=dict(text='deafens them for 4d6 rounds'),
                     save=dict(kind='Fortitude', dc=19,
                               mode='reduces the damage by half and negates the '
                                    'stunning and deafening'),
                     crystalline=dict(damage='16d6', noSaveUnlessHeldWornOrCarried=True,
                                      save=dict(kind='Will', dc=16, mode='negates')),
                     cumulativeExplosion=dict(chancePct=20, perExtraUsePerDay=True))))

    item, line = typed('magic:wondrous:horn-of-fog', 'Horn of Fog',
                       'thick cloud of heavy fog similar to that of an obscuring '
                       'mist spell',
                       'The fog covers a 10-foot square next to the horn blower each '
                       'round that the user continues to blow the horn',
                       'fog clouds travel 10 feet each round in a straight line',
                       'The fog dissipates after 3 minutes',
                       'disperses the fog in 4 rounds',
                       'disperses the fog in 1 round')
    powers(item, line, dict(
        id='blow-fog', action=None, activation='command word',
        payload=dict(asSpell='obscuring-mist',
                     coverage=dict(text='covers a 10-foot square next to the horn '
                                        'blower each round that the user continues '
                                        'to blow the horn', squareFt=10),
                     travelFtPerRound=10, straightLine=True,
                     dissipatesAfter=dict(unit='minute', amount=3),
                     windDispersal=dict(moderate=dict(mph='11+', rounds=4),
                                        strong=dict(mph='21+', rounds=1)),
                     worldResolution='caller-side fog clouds')))

    item, line = typed('magic:wondrous:horn-of-goodness-evil', 'Horn of Goodness/Evil',
                       'produces either a good or an evil effect depending on the '
                       'owner\'s alignment',
                       'the horn has no power whatsoever',
                       'blowing the horn has the effect of a magic circle against evil',
                       'blowing the horn has the effect of a magic circle against good',
                       'this ward lasts for 1 hour',
                       'The horn can be blown once per day')
    powers(item, line, dict(
        id='blow-ward', action=None, activation='command word', dailyLimit=1,
        payload=dict(alignmentDependent=True,
                     good='magic circle against evil',
                     evil='magic circle against good',
                     neutral='the horn has no power whatsoever',
                     duration=dict(unit='hour', amount=1),
                     callerConfirms='the owner\'s alignment, which picks the circle')))

    item, line = typed('magic:wondrous:horn-of-the-tritons', 'Horn of the Tritons',
                       'can be blown once per day except by a triton which can sound '
                       'it three times per day',
                       'Calm rough waters in a 1-mile radius',
                       'dispels a summoned water elemental if it fails a DC 16 Will '
                       'save',
                       '5d4 Large sharks', '5d6 Medium sharks', '1d10 sea lions',
                       'The creatures are friendly and obey',
                       'panicked as if they had been targeted by a fear spell',
                       'Will DC 16 partial',
                       'shaken for 3d6 rounds',
                       'heard by all tritons within a 3-mile radius',
                       span=12)
    powers(item, line, dict(
        id='blow', action=None, activation='command word',
        payload=dict(baseDailyLimit=1, tritonDailyLimit=3,
                     functionsById={
                         'calm-waters': dict(
                             text='Calm rough waters in a 1-mile radius',
                             dispelsSummonedWaterElemental=dict(
                                 save=dict(kind='Will', dc=16))),
                         'attract-sharks': dict(
                             d100=[dict(min=1, max=30, outcome='5d4 Large sharks'),
                                   dict(min=31, max=80, outcome='5d6 Medium sharks'),
                                   dict(min=81, max=100, outcome='1d10 sea lions')],
                             friendly=True,
                             requires='a body of water in which such creatures dwell',
                             summonResolution='caller-side friendly creatures'),
                         'panic-aquatic': dict(
                             intelligenceLimit='1 or 2', rangeFt=500, asSpell='fear',
                             save=dict(kind='Will', dc=16, mode='partial'),
                             savedEffect='shaken for 3d6 rounds')},
                     audibleByTritons=dict(radiusMiles=3))))

    item, line = typed('magic:wondrous:horn-of-valhalla', 'Horn of Valhalla',
                       'comes in four varieties',
                       'the horn summons a number of human barbarians to fight for '
                       'the character who summoned them',
                       'Each horn can be blown just once every seven days',
                       'Any character who uses a horn of Valhalla but doesn\'t have '
                       'the prerequisite is attacked by the barbarians she herself '
                       'summoned',
                       '01–40\tSilver\t2d4+2, 2nd level\tNone',
                       '41–75\tBrass\t2d4+1, 3rd level\tSpellcaster level 1st',
                       '76–90\tBronze\t2d4, 4th level\tProficiency with all martial '
                       'weapons or bardic music ability',
                       '91–100\tIron\t1d4+1, 5th level\tProficiency with all martial '
                       'weapons or bardic music ability',
                       'Summoned barbarians are constructs, not actual people',
                       'until they or their opponents are slain or until 1 hour has '
                       'elapsed, whichever comes first',
                       span=14)
    powers(item, line, dict(
        id='summon-barbarians', action=None, activation='command word',
        payload=dict(weeklyWindowDays=7,
                     varietiesById={
                         'silver': dict(d100='01–40', barbarians='2d4+2, 2nd level',
                                        prerequisite='None'),
                         'brass': dict(d100='41–75', barbarians='2d4+1, 3rd level',
                                       prerequisite='Spellcaster level 1st'),
                         'bronze': dict(d100='76–90', barbarians='2d4, 4th level',
                                        prerequisite='Proficiency with all martial '
                                                     'weapons or bardic music ability'),
                         'iron': dict(d100='91–100', barbarians='1d4+1, 5th level',
                                      prerequisite='Proficiency with all martial '
                                                   'weapons or bardic music ability')},
                     unqualified='attacked by the barbarians she herself summoned',
                     constructs=True,
                     startingEquipment='the starting equipment for barbarians',
                     serviceLimit='until they or their opponents are slain or until '
                                  '1 hour has elapsed, whichever comes first',
                     summonResolution='caller-side — the human barbarian stat blocks '
                                      'are not registered creatures',
                     callerConfirms='the horn\'s variety and the user\'s prerequisite')))

    item, line = typed('magic:wondrous:drums-of-panic', 'Drums of Panic',
                       'They come in pairs',
                       'If both of the pair are sounded',
                       'all creatures within 120 feet',
                       'those within a 20-foot-radius safe zone around the drums',
                       'affected as by a fear spell',
                       'Will DC 16 partial',
                       'Drums of panic can be used once per day')
    powers(item, line, dict(
        id='sound-drums', action=None, activation='command word', dailyLimit=1,
        payload=dict(asSpell='fear', radiusFt=120, safeZoneRadiusFt=20,
                     requiresBothOfPair=True,
                     save=dict(kind='Will', dc=16, mode='partial'))))

    item, line = typed('magic:wondrous:harp-of-charming', 'Harp of Charming',
                       'work one suggestion (as the spell, Will DC 14 negates) into '
                       'the music for each 10 minutes of playing',
                       'succeed on a DC 14 Perform (string instruments) check',
                       'If the check fails, the audience cannot be affected by any '
                       'further performances from the harpist for 24 hours')
    powers(item, line, dict(
        id='play', action=None, activation='command word',
        payload=dict(asSpell='suggestion',
                     save=dict(kind='Will', dc=14, mode='negates'),
                     per=dict(unit='minute', amount=10),
                     performCheck=dict(skill='Perform (string instruments)', dc=14),
                     failureConsequence='the audience cannot be affected by any '
                                        'further performances from the harpist for '
                                        '24 hours')))

    item, line = typed('magic:wondrous:gem-of-brightness', 'Gem of Brightness',
                       'One command word causes the gem to shed light as a hooded '
                       'lantern. This use of the gem does not expend any charges',
                       'send out a bright ray 1 foot in diameter and 50 feet long',
                       'strikes as a ranged touch attack',
                       'blinded for 1d4 rounds unless it makes a DC 14 Fortitude save',
                       'This use of the gem expends 1 charge',
                       'flare in a blinding flash of light that fills a 30-foot cone',
                       'DC 14 Fortitude save or be blinded for 1d4 rounds',
                       'This use expends 5 charges',
                       'A newly created gem of brightness has 50 charges',
                       'the gem becomes nonmagical',
                       span=10)
    powers(item, line,
           dict(id='hooded-lantern-light', action=None, activation='command word',
                payload=dict(light='as a hooded lantern', chargesExpended=0)),
           dict(id='blinding-ray', action=None, activation='command word',
                chargePool=dict(total=50, depletesToNonmagical=True), chargeCost=1,
                payload=dict(ray=dict(diameterFt=1, lengthFt=50),
                             strikesAs='a ranged touch attack',
                             blinded=dict(rounds='1d4',
                                          save=dict(kind='Fortitude', dc=14)))),
           dict(id='blinding-flare', action=None, activation='command word',
                chargePool=dict(total=50, depletesToNonmagical=True), chargeCost=5,
                payload=dict(coneFt=30,
                             blinded=dict(rounds='1d4',
                                          save=dict(kind='Fortitude', dc=14)))))

    item, line = typed('magic:wondrous:gem-of-seeing', 'Gem of Seeing',
                       'enables the user to see as though she were affected by the '
                       'true seeing spell',
                       'can be used for as much as 30 minutes a day',
                       'divided up into periods of minutes or rounds as the user '
                       'sees fit')
    powers(item, line, dict(
        id='gaze', action=None, activation='command word', dailyLimit=30,
        payload=dict(asSpell='true-seeing',
                     dailyPool='30 minutes a day',
                     granularity='periods of minutes or rounds as the user sees fit',
                     poolNote='each round of gazing counts one use of the daily '
                              'pool')))

    item, line = typed('magic:wondrous:pipes-of-haunting', 'Pipes of Haunting',
                       'succeeds on a DC 15 Perform (wind instruments) check',
                       'Those within 30 feet who hear the tune must succeed on a '
                       'DC 13 Will save or become frightened for 4 rounds',
                       'Creatures with 6 or more Hit Dice are unaffected',
                       'Pipes of haunting can be sounded twice a day')
    powers(item, line, dict(
        id='play', action=None, activation='command word', dailyLimit=2,
        payload=dict(performCheck=dict(skill='Perform (wind instruments)', dc=15),
                     radiusFt=30,
                     save=dict(kind='Will', dc=13,
                               mode='become frightened for 4 rounds'),
                     frightenedRounds=4,
                     hdImmunity='Creatures with 6 or more Hit Dice are unaffected')))

    item, line = typed('magic:wondrous:pipes-of-pain', 'Pipes of Pain',
                       'succeeds on a DC 15 Perform (wind instruments) check',
                       'All within 30 feet must make a DC 14 Will save or be '
                       'fascinated by the sound',
                       '(This is a mind-affecting sonic compulsion.)')
    powers(item, line, dict(
        id='play', action=None, activation='command word',
        payload=dict(performCheck=dict(skill='Perform (wind instruments)', dc=15),
                     radiusFt=30,
                     save=dict(kind='Will', dc=14, mode='be fascinated by the sound'),
                     mindAffectingSonicCompulsion=True)))

    item, line = typed('magic:wondrous:pipes-of-the-sewers', 'Pipes of the Sewers',
                       'attract 1d3 rat swarms if rats are within 400 feet',
                       'For each 50-foot distance the rats have to travel, there is '
                       'a 1-round delay',
                       'the piper must make a DC 10 Perform (wind instruments) check',
                       'they obey the piper\'s telepathic commands so long as he '
                       'continues to play',
                       'Failure indicates that they turn on the piper',
                       'the rats leave immediately',
                       'the Perform check DC is 15',
                       'add the HD of the controller to the Perform check DC',
                       span=8)
    powers(item, line, dict(
        id='call-rats', action=None, activation='command word',
        payload=dict(swarms='1d3 rat swarms', rangeFt=400,
                     delayText='For each 50-foot distance the rats have to travel, '
                               'there is a 1-round delay',
                     performCheck=dict(skill='Perform (wind instruments)', dc=10,
                                       secondCallWithinADayDC=15),
                     control='they obey the piper\'s telepathic commands so long as '
                             'he continues to play',
                     failure='they turn on the piper',
                     ceasePlaying='the rats leave immediately',
                     rivalControl='add the HD of the controller to the Perform '
                                  'check DC',
                     summonResolution='caller-side — rat swarms resolve caller-side')))

    item, line = typed('magic:wondrous:pipes-of-sounding', 'Pipes of Sounding',
                       'When played by a character who has the Perform (wind '
                       'instruments) skill',
                       'The figment sounds are the equivalent of ghost sound '
                       '(caster level 2nd)')
    powers(item, line, dict(
        id='play', action=None, activation='command word',
        payload=dict(asSpell='ghost-sound', casterLevel=2, figmentSounds=True,
                     performSkill='Perform (wind instruments)')))

    item, line = typed('magic:wondrous:eversmoking-bottle', 'Eversmoking Bottle',
                       'The amount of smoke is great if the stopper is pulled out',
                       'totally obscuring vision across a 50-foot spread in 1 round',
                       'the smoke billows out another 10 feet per round until it has '
                       'covered a 100-foot radius',
                       'This area remains smoke-filled until the eversmoking bottle '
                       'is stoppered',
                       'The bottle must be resealed by a command word, after which '
                       'the smoke dissipates normally',
                       'disperses the smoke in 4 rounds',
                       'disperses the smoke in 1 round')
    powers(item, line,
           dict(id='unstopper', action=None, activation='open',
                payload=dict(smoke=dict(spreadFt=50, time=dict(unit='round', amount=1)),
                             growthFtPerRound=10, fullRadiusFt=100,
                             persistsUntil='the eversmoking bottle is stoppered',
                             windDispersal=dict(moderate=dict(mph='11+', rounds=4),
                                                strong=dict(mph='21+', rounds=1)),
                             worldResolution='caller-side smoke fill')),
           dict(id='reseal', action=None, activation='command word',
                payload=dict(afterText='the smoke dissipates normally')))

    item, line = typed('magic:wondrous:robe-of-scintillating-colors',
                       'Robe of Scintillating Colors',
                       'It takes 1 full round after the wearer speaks the command '
                       'word for the colors to start flowing on the robe',
                       'dazed for 1d4+1 rounds (Will DC 16 negates)',
                       'mind-affecting pattern effect',
                       'starts at 10% and increases by 10% each round until it '
                       'reaches 50% (total concealment)',
                       'illuminates a 30-foot radius continuously',
                       'no more than a total of 10 rounds per day',
                       span=10)
    powers(item, line, dict(
        id='scintillate', action=None, activation='command word', dailyLimit=10,
        payload=dict(leadIn=dict(unit='round', amount=1,
                                 text='It takes 1 full round after the wearer speaks '
                                      'the command word for the colors to start '
                                      'flowing on the robe'),
                     gaze=dict(rangeFt=30,
                               daze=dict(text='dazed for 1d4+1 rounds',
                                         save=dict(kind='Will', dc=16, mode='negates')),
                               mindAffectingPattern=True),
                     concealment=dict(startPct=10, stepPct=10, maxPct=50),
                     illumination=dict(radiusFt=30, continuous=True),
                     poolNote='each round of scintillation counts one use of the '
                              'daily pool')))


def link_wondrous_scrying(items, lines, source):
    """Type the storage and scrying remainder on the pooled machines.

    Typed: the sustaining spoon (one gruel-filled vessel per day), the
    blessed book (its profile: 1,000 pages, the 100-gp-per-page cost
    waived — the book record opens through the spellbook machinery), the
    medallion of thoughts (detect thoughts at will), the helm of telepathy
    (detect thoughts and the telepathic message at will, the once-per-day
    suggestion), and the mirror of mental prowess (reflected thoughts at
    25 feet, clairvoyant viewing onto other planes, the step-through
    portal with its 24-hour close and its Intelligence-12 notice chance,
    and the once-per-week legend-lore question on the rolling seven-day
    window). The thoughts, views, portals, and answers stay caller-side;
    the payloads record the prose facts. Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def powers(item, line, *power_list):
        item['commandWordPowers'] = list(power_list)
        item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:sustaining-spoon', 'Sustaining Spoon',
                       'If the spoon is placed in an empty container the vessel '
                       'fills with a thick, pasty gruel',
                       'flavor similar to that of warm, wet cardboard',
                       'highly nourishing',
                       'sustain any herbivorous, omnivorous, or carnivorous creature',
                       'The spoon can produce sufficient gruel each day to feed up '
                       'to four humans')
    powers(item, line, dict(
        id='fill-gruel', action=None, activation='use', dailyLimit=1,
        payload=dict(gruel='a thick, pasty gruel',
                     flavor='similar to that of warm, wet cardboard',
                     nourishing=True,
                     sustains='any herbivorous, omnivorous, or carnivorous creature',
                     feeds='up to four humans per day',
                     requires='an empty container')))

    item, line = typed('magic:wondrous:blessed-book', 'Blessed Book',
                       'A wizard can fill the 1,000 pages of a blessed book with '
                       'spells without paying the 100 gp per page material cost',
                       'never found as randomly generated treasure with spells '
                       'already inscribed in it')
    item['blessedBookProfile'] = dict(
        pages=1000, waivesMaterialsGpPerPage=100,
        neverFoundInscribed=True,
        bookRecord='companions of the spellbook machinery open it via '
                   'spellbooks.open_blessed_book',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:medallion-of-thoughts', 'Medallion of Thoughts',
                       'allows the wearer to read the thoughts of others, as with '
                       'the spell detect thoughts')
    powers(item, line, dict(
        id='read-thoughts', action=None, activation='command word',
        payload=dict(asSpell='detect-thoughts', atWill=True)))

    item, line = typed('magic:wondrous:helm-of-telepathy', 'Helm of Telepathy',
                       'can use detect thoughts at will',
                       'send a telepathic message to anyone whose surface thoughts '
                       'he is reading',
                       'allowing two-way communication',
                       'Once per day, the wearer of the helm can implant a '
                       'suggestion (as the spell, Will DC 14 negates) along with '
                       'his telepathic message')
    powers(item, line,
           dict(id='detect-thoughts', action=None, activation='command word',
                payload=dict(asSpell='detect-thoughts', atWill=True)),
           dict(id='telepathic-message', action=None, activation='command word',
                payload=dict(atWill=True,
                             target='anyone whose surface thoughts he is reading',
                             twoWay=True)),
           dict(id='implant-suggestion', action=None, activation='command word',
                dailyLimit=1,
                payload=dict(asSpell='suggestion',
                             save=dict(kind='Will', dc=14, mode='negates'),
                             rides='along with his telepathic message')))

    item, line = typed('magic:wondrous:mirror-of-mental-prowess',
                       'Mirror of Mental Prowess',
                       'Read the thoughts of any creature reflected therein',
                       'as long as the owner is within 25 feet of the mirror',
                       'even if those thoughts are in an unknown language',
                       'View other places as if with clairvoyance',
                       'vision extends even onto other planes if the viewer is '
                       'sufficiently familiar',
                       'The user first views the place with the clairvoyance '
                       'function, then steps through the mirror to the place '
                       'pictured',
                       'An invisible portal remains on the other side where she '
                       'arrives, and she can return through that portal',
                       'Once she returns, the portal closes',
                       'The portal closes on its own after 24 hours',
                       'Creatures with Intelligence of 12 or higher might notice '
                       'the portal',
                       'Any creature who steps through the portal appears in front '
                       'of the mirror',
                       'Once per week the mirror accurately answers one short '
                       'question',
                       'giving answers similar to those from the legend lore spell',
                       span=14)
    powers(item, line,
           dict(id='read-reflected-thoughts', action=None, activation='command word',
                payload=dict(asSpell='detect-thoughts', rangeFt=25,
                             target='any creature reflected therein',
                             unknownLanguages=True)),
           dict(id='clairvoyant-viewing', action=None, activation='command word',
                payload=dict(asSpell='clairaudience-clairvoyance',
                             otherPlanes='if the viewer is sufficiently familiar')),
           dict(id='step-through', action=None, activation='command word',
                payload=dict(asSpell='gate',
                             requires='the clairvoyance view first',
                             portal=dict(invisible=True, closesOnReturn=True,
                                         selfClosesAfter=dict(unit='hour', amount=24),
                                         trappedText='trapping the user if she\'s '
                                                     'still in the other place',
                                         notice=dict(intelligenceLimit=12,
                                                     text='might notice the portal '
                                                          'just as they might '
                                                          'notice a magical sensor '
                                                          'from a scrying spell')),
                             arrival='in front of the mirror',
                             worldResolution='caller-side travel')),
           dict(id='legend-lore-question', action=None, activation='command word',
                payload=dict(asSpell='legend-lore',
                             question='one short question',
                             about='a creature whose image is shown on its surface',
                             weeklyWindowDays=7)))


def link_wondrous_oddballs(items, lines, source):
    """Type the oddballs that ride existing machinery honestly.

    Typed: the talisman of the sphere (its typed sphereControlProfile flips
    the flag), the chaos diamond (four powers, each on a 1d4-times-per-day
    pool the caller rolls; the nonchaotic negative level recorded), the
    gauntlet of rust, the gloves of arrow snaring, the hand of the mage,
    the helm of underwater action (the lens visual and the toggled air
    globe), the orb of storms (control weather daily; storm of vengeance
    on a rolling thirty-day window), the iron bands of binding, the rope
    of entanglement, the scarab golembane, the phylactery of faithfulness,
    the phylactery of undead turning, the periapt of wound closure, the
    mattock and maul of the titans, the dimensional shackles (its own
    shackle profile), the bracelet of friends (the charm machine), and the
    deck of illusions (the draw machine over the verbatim 34-card table).
    Passives ride passiveEffects records; world effects stay caller-side.
    Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def powers(item, line, *power_list, extra=None):
        item['commandWordPowers'] = list(power_list)
        if extra:
            item.update(extra)
        item['resolution'] = 'supported-workflow'

    def passive(item, line, *effects):
        item['passiveEffects'] = list(effects)
        item['resolution'] = 'supported-workflow'

    # --- chaos diamond: four powers, 1d4 uses per day, rolled secretly ---
    item, line = typed('magic:wondrous:chaos-diamond', 'Chaos Diamond',
                       'Confusion, lesser', 'Magic circle against law',
                       'Word of chaos', 'Cloak of chaos',
                       'Each power is usable 1d4 times per day',
                       'A nonchaotic character who possesses a chaos diamond gains '
                       'one negative level',
                       'never results in actual level loss',
                       'cannot be overcome in any way (including restoration spells)',
                       span=10)
    powers(item, line,
           dict(id='confusion-lesser', action=None, activation='command word',
                payload=dict(asSpell='confusion-lesser',
                             dailyPool=dict(dice='1d4', per='day',
                                            rolled='secretly by the DM, separately '
                                                   'for each power'))),
           dict(id='magic-circle-against-law', action=None, activation='command word',
                payload=dict(asSpell='magic-circle-against-law',
                             dailyPool=dict(dice='1d4', per='day',
                                            rolled='secretly by the DM, separately '
                                                   'for each power'))),
           dict(id='word-of-chaos', action=None, activation='command word',
                payload=dict(asSpell='word-of-chaos',
                             dailyPool=dict(dice='1d4', per='day',
                                            rolled='secretly by the DM, separately '
                                                   'for each power'))),
           dict(id='cloak-of-chaos', action=None, activation='command word',
                payload=dict(asSpell='cloak-of-chaos',
                             dailyPool=dict(dice='1d4', per='day',
                                            rolled='secretly by the DM, separately '
                                                   'for each power'))),
           extra=dict(negativeLevel=dict(
               text='A nonchaotic character who possesses a chaos '
                                   'diamond gains one negative level',
                              actualLevelLoss=False,
                              removal='cannot be overcome in any way (including '
                                      'restoration spells); remains while the '
                                      'diamond is possessed',
                              appliedBy='caller')))

    # --- gauntlet of rust: the daily grasp, the continual protection ---
    item, line = typed('magic:wondrous:gauntlet-of-rust', 'Gauntlet of Rust',
                       'Once per day, it can affect an object as with the rusting '
                       'grasp spell',
                       'completely protects the wearer and her gear from rust '
                       '(magical or otherwise)',
                       'including the attack of a rust monster')
    powers(item, line, dict(
        id='rusting-grasp', action=None, activation='command word', dailyLimit=1,
        payload=dict(asSpell='rusting-grasp',
                     passive=dict(text='completely protects the wearer and her gear '
                                       'from rust (magical or otherwise), including '
                                       'the attack of a rust monster',
                                  continual=True))))

    # --- gloves of arrow snaring: snatch arrows twice a day ---
    item, line = typed('magic:wondrous:gloves-of-arrow-snaring',
                       'Gloves of Arrow Snaring',
                       'Once snugly worn, these gloves seem to meld with the hands',
                       'Twice per day, the wearer can act as if he had the Snatch '
                       'Arrows feat, even if he does not meet the prerequisites',
                       'Both gloves must be worn for the magic to be effective',
                       'At least one hand must be free to take advantage of the magic')
    powers(item, line, dict(
        id='snatch-arrows', action=None, activation='command word', dailyLimit=2,
        payload=dict(actsAs='the Snatch Arrows feat',
                     prerequisitesWaived=True,
                     requires=dict(bothGlovesWorn=True, oneHandFree=True))))

    # --- hand of the mage: mage hand at will ---
    item, line = typed('magic:wondrous:hand-of-the-mage', 'Hand of the Mage',
                       'It allows the wearer to utilize the spell mage hand at will')
    powers(item, line, dict(
        id='mage-hand', action=None, activation='command word',
        payload=dict(asSpell='mage-hand', atWill=True)))

    # --- helm of underwater action: the lens visual, the toggled air globe ---
    item, line = typed('magic:wondrous:helm-of-underwater-action',
                       'Helm of Underwater Action',
                       'Drawing the small lenses in compartments on either side into '
                       'position before the wearer\'s eyes activates the visual '
                       'properties of the helm',
                       'see five times farther than water and light conditions would '
                       'allow for normal human vision',
                       'creates a globe of air around the wearer\'s head and maintains '
                       'it until the command word is spoken again',
                       'enabling her to breathe freely')
    powers(item, line,
           dict(id='position-lenses', action=None, activation='draw the lenses into '
                                                              'position',
                payload=dict(seeText='see five times farther than water and light '
                                     'conditions would allow for normal human vision',
                             obstructions='Weeds, obstructions, and the like block '
                                          'vision in the usual manner')),
           dict(id='air-globe', action=None, activation='command word', togglePower=True,
                payload=dict(creates='a globe of air around the wearer\'s head',
                             maintainsUntil='the command word is spoken again',
                             breatheFreely=True)))

    # --- orb of storms: daily control weather, monthly storm of vengeance ---
    item, line = typed('magic:wondrous:orb-of-storms', 'Orb of Storms',
                       'Once per day she can call upon the orb to use a control '
                       'weather spell',
                       'Once per month, she can conjure a storm of vengeance',
                       'continually protected by an endure elements effect')
    powers(item, line,
           dict(id='control-weather', action=None, activation='command word',
                dailyLimit=1,
                payload=dict(asSpell='control-weather')),
           dict(id='storm-of-vengeance', action=None, activation='command word',
                payload=dict(asSpell='storm-of-vengeance',
                             cadence='once per month')))
    passive(item, line, dict(
        asSpell='endure-elements', continual=True,
        text='The possessor of the orb is continually protected by an endure '
             'elements effect'))

    # --- iron bands of binding: the hurled capture ---
    item, line = typed('magic:wondrous:iron-bands-of-binding',
                       'Iron Bands of Binding',
                       'the spherical iron device is hurled at an opponent',
                       'the bands expand and then contract to bind the target '
                       'creature on a successful ranged touch attack',
                       'A single Large or smaller creature can be captured thus and '
                       'held immobile until the command word is spoken to bring the '
                       'bands into spherical form again',
                       'break (and ruin) the bands with a DC 30 Strength check',
                       'escape them with a DC 30 Escape Artist check',
                       'Iron bands of binding are usable once per day')
    powers(item, line, dict(
        id='bind', action=None, activation='command word', dailyLimit=1,
        payload=dict(capture=dict(rangedTouch=True, maxSize='Large'),
                     holds='immobile',
                     releasesWhen='the command word is spoken to bring the bands '
                                  'into spherical form again',
                     breakFree=dict(kind='Strength', dc=30, ruinsBands=True),
                     escape=dict(skill='Escape Artist', dc=30),
                     worldResolution='caller-side binding')))

    # --- dimensional shackles: the anchor while bound ---
    item, line = typed('magic:wondrous:dimensional-shackles',
                       'Dimensional Shackles',
                       'Any creature bound within them is affected as if a '
                       'dimensional anchor spell were cast upon her (no save)',
                       'They fit any Small to Large creature',
                       'The DC to break or slip out of the shackles is 30')
    item['shackleProfile'] = dict(
        asSpell='dimensional-anchor', noSave=True, appliesWhile='a creature is bound '
        'within them', fitsSizeIds=['small', 'medium', 'large'],
        breakOrSlipDC=30,
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # --- rope of entanglement: the lashing command, the rope body ---
    item, line = typed('magic:wondrous:rope-of-entanglement',
                       'Rope of Entanglement',
                       'Upon command, the rope lashes forward 20 feet or upward 10 '
                       'feet to entangle a victim',
                       'break free with a DC 20 Strength check or a DC 20 Escape '
                       'Artist check',
                       'The rope has AC 22, 12 hit points, and hardness 10',
                       'damage reduction 5/slashing',
                       'repairs damage to itself at a rate of 1 point per 5 minutes',
                       'if a rope of entanglement is severed (all 12 hit points lost '
                       'to damage), it is destroyed')
    powers(item, line, dict(
        id='entangle', action=None, activation='command word',
        payload=dict(lash=dict(forwardFt=20, upwardFt=10),
                     breakFree=dict(strengthDC=20, escapeArtistDC=20),
                     ropeBody=dict(armorClass=22, hitPoints=12, hardness=10,
                                   damageReduction='5/slashing',
                                   repairs=dict(points=1, per=dict(unit='minute',
                                                                   amount=5)),
                                   destroyedWhen='severed (all 12 hit points lost to '
                                                 'damage)'),
                     worldResolution='caller-side entangle')))

    # --- scarab golembane: the detection, the DR bypass ---
    item, line = typed('magic:wondrous:scarab-golembane', 'Scarab, Golembane',
                       'enables its wearer to detect any golem within 60 feet',
                       'he must concentrate (a standard action) in order for the '
                       'detection to take place',
                       'combat golems with weapons, unarmed attacks, or natural '
                       'weapons as if those golems had no damage reduction')
    powers(item, line, dict(
        id='detect-golems', action='standard', activation='command word',
        payload=dict(radiusFt=60, requiresConcentration=True, detects='any golem')))
    passive(item, line, dict(
        bypassesGolemDamageReduction=True,
        withAttacks=['weapons', 'unarmed attacks', 'natural weapons']))

    # --- phylactery of faithfulness: the alignment awareness ---
    item, line = typed('magic:wondrous:phylactery-of-faithfulness',
                       'Phylactery of Faithfulness',
                       'aware of any action or item that could adversely affect his '
                       'alignment and his standing with his deity, including magical '
                       'effects',
                       'prior to performing such an action or becoming associated '
                       'with such an item if he takes a moment to contemplate the act')
    passive(item, line, dict(
        awareness='any action or item that could adversely affect his alignment and '
                  'his standing with his deity, including magical effects',
        timing='prior to performing such an action or becoming associated with such '
               'an item, if he takes a moment to contemplate the act',
        appliedBy='caller'))

    # --- phylactery of undead turning: the turning level bonus ---
    item, line = typed('magic:wondrous:phylactery-of-undead-turning',
                       'Phylactery of Undead Turning',
                       'allowing him to do so as if his class level were four levels '
                       'higher than it actually is')
    passive(item, line, dict(
        turningLevelBonus=4,
        requires='able to turn undead',
        appliedBy='caller — the corpus carries no typed turning engine'))

    # --- periapt of wound closure: the stabilization and healing facts ---
    item, line = typed('magic:wondrous:periapt-of-wound-closure',
                       'Periapt of Wound Closure',
                       'automatically becomes stable if his hit points drop to '
                       'between –1 and –9 inclusive',
                       'doubles the wearer\'s normal rate of healing or allows normal '
                       'healing of wounds that would not do so normally',
                       'Hit point damage that involves bleeding is negated',
                       'still susceptible to damage from bleeding that causes '
                       'Constitution loss, such as that dealt by a wounding weapon')
    passive(item, line, dict(
        autoStabilize=dict(hpRange=[-9, -1]),
        healing=dict(doublesNormalRate=True,
                     grantsNormalHealingWhereNotOtherwisePossible=True),
        bleeding=dict(hitPointDamageNegated=True,
                      constitutionLossStillApplies=True)))

    # --- mattock and maul of the titans: the tool and weapon facts ---
    item, line = typed('magic:wondrous:mattock-of-the-titans',
                       'Mattock of the Titans',
                       'Any creature of at least Huge size can use it to loosen or '
                       'tumble earth or earthen ramparts (a 10-foot cube every 10 '
                       'minutes)',
                       'smashes rock (a 10-foot cube per hour)',
                       'the equivalent of a Gargantuan +3 adamantine warhammer, '
                       'dealing 4d6 points of base damage')
    item['titanToolProfile'] = dict(
        weaponEquivalent=dict(sizeId='gargantuan', enhancementBonus=3,
                              material='adamantine', weapon='warhammer',
                              baseDamage='4d6'),
        digging=dict(earth=dict(cubeFt=10, per=dict(unit='minute', amount=10)),
                     rock=dict(cubeFt=10, per=dict(unit='hour', amount=1)),
                     wielderMinimumSizeId='huge'),
        lengthFt=10, source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:maul-of-the-titans', 'Maul of the Titans',
                       'the equivalent of a +3 greatclub and deals triple damage '
                       'against inanimate objects',
                       'the wielder must have a Strength of at least 18 to wield it '
                       'properly',
                       'takes a –4 penalty on attack rolls')
    item['titanToolProfile'] = dict(
        weaponEquivalent=dict(enhancementBonus=3, weapon='greatclub'),
        tripleDamageAgainstInanimateObjects=True,
        wielder=dict(minimumStrength=18,
                     otherwiseAttackRollPenalty=-4),
        lengthFt=8, source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # --- bracelet of friends: the charm machine's profile ---
    item, line = typed('magic:wondrous:bracelet-of-friends', 'Bracelet of Friends',
                       'four charms upon it when created',
                       'The owner may designate one person known to him to be keyed '
                       'to one charm',
                       'This designation takes a standard action, but once done it '
                       'lasts forever or until changed',
                       'When a charm is grasped and the name of the keyed individual '
                       'is spoken, that person is called to the spot (a standard '
                       'action) along with his or her gear',
                       'as long as the owner and the called person are on the same '
                       'plane',
                       'The keyed individual knows who is calling',
                       'the bracelet of friends only functions on willing travelers',
                       'Once a charm is activated, it disappears',
                       'Charms separated from the bracelet are worthless',
                       'worth 25% less for each missing charm')
    item['charmProfile'] = dict(
        charmsCount=4, keying=dict(action='standard',
                                   lastsText='lasts forever or until changed'),
        calling=dict(action='standard', arrivesWithGear=True, samePlane=True,
                     willingOnly=True),
        knowsCallerText='the keyed individual knows who is calling',
        separatedCharmsText='Charms separated from the bracelet are worthless',
        missingCharmValue='worth 25% less for each missing charm',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # --- deck of illusions: the draw machine's verbatim 34-card table ---
    item, line = typed('magic:wondrous:deck-of-illusions', 'Deck of Illusions',
                       'A full deck consists of thirty-four cards',
                       'a major image of a creature is formed',
                       'The figment lasts until dispelled',
                       'cannot move more than 30 feet away from where the card landed',
                       'At all times it obeys the desires of the character who drew '
                       'the card',
                       'the card becomes blank and cannot be used again',
                       'If the card is picked up, the illusion is automatically and '
                       'instantly dispelled',
                       span=44)
    table = [
        ('hearts-ace', 'Ace of hearts', 'IV. The Emperor', 'Red dragon'),
        ('hearts-king', 'King of hearts', 'Knight of swords',
         'Male human fighter and four guards'),
        ('hearts-queen', 'Queen of hearts', 'Queen of staves', 'Female human wizard'),
        ('hearts-jack', 'Jack of hearts', 'King of staves', 'Male human druid'),
        ('hearts-ten', 'Ten of hearts', 'VII. The Chariot', 'Cloud giant'),
        ('hearts-nine', 'Nine of hearts', 'Page of staves', 'Ettin'),
        ('hearts-eight', 'Eight of hearts', 'Ace of cups', 'Bugbear'),
        ('hearts-two', 'Two of hearts', 'Five of staves', 'Goblin'),
        ('diamonds-ace', 'Ace of diamonds', 'III. The Empress', 'Glabrezu (demon)'),
        ('diamonds-king', 'King of diamonds', 'Two of cups',
         'Male elf wizard and female apprentice'),
        ('diamonds-queen', 'Queen of diamonds', 'Queen of swords',
         'Half-elf ranger (female)'),
        ('diamonds-jack', 'Jack of diamonds', 'XIV. Temperance', 'Harpy'),
        ('diamonds-ten', 'Ten of diamonds', 'Seven of staves',
         'Male half-orc barbarian'),
        ('diamonds-nine', 'Nine of diamonds', 'Four of pentacles', 'Ogre mage'),
        ('diamonds-eight', 'Eight of diamonds', 'Ace of pentacles', 'Gnoll'),
        ('diamonds-two', 'Two of diamonds', 'Six of pentacles', 'Kobold'),
        ('spades-ace', 'Ace of spades', 'II. The High Priestess', 'Lich'),
        ('spades-king', 'King of spades', 'Three of staves',
         'Three male human clerics'),
        ('spades-queen', 'Queen of spades', 'Four of cups', 'Medusa'),
        ('spades-jack', 'Jack of spades', 'Knight of pentacles',
         'Male dwarf paladin'),
        ('spades-ten', 'Ten of spades', 'Seven of swords', 'Frost giant'),
        ('spades-nine', 'Nine of spades', 'Three of swords', 'Troll'),
        ('spades-eight', 'Eight of spades', 'Ace of swords', 'Hobgoblin'),
        ('spades-two', 'Two of spades', 'Five of cups', 'Goblin'),
        ('clubs-ace', 'Ace of clubs', 'VIII. Strength', 'Iron golem'),
        ('clubs-king', 'King of clubs', 'Page of pentacles',
         'Three male halfling rogues'),
        ('clubs-queen', 'Queen of clubs', 'Ten of cups', 'Pixies'),
        ('clubs-jack', 'Jack of clubs', 'Nine of pentacles', 'Female half-elf bard'),
        ('clubs-ten', 'Ten of clubs', 'Nine of staves', 'Hill giant'),
        ('clubs-nine', 'Nine of clubs', 'King of swords', 'Ogre'),
        ('clubs-eight', 'Eight of clubs', 'Ace of staves', 'Orc'),
        ('clubs-two', 'Two of clubs', 'Five of cups', 'Kobold'),
        ('joker-owner', 'Joker', 'Two of pentacles', 'Illusion of deck\'s owner'),
        ('joker-owner-reversed', 'Joker', 'Two of staves',
         'Illusion of deck\'s owner (sex reversed)'),
    ]
    for phrase in (f'{row[1]}\t{row[2]}\t{row[3]}' for row in table):
        if phrase not in open(file, encoding='utf-8').read().replace('\r\n', '\n'):
            raise ValueError(f'Deck table source changed: missing {phrase!r}')
    item['deckProfile'] = dict(
        cardsCount=34,
        cardsById={row[0]: dict(playingCard=row[1], tarotCard=row[2], creature=row[3])
                   for row in table},
        figment=dict(asSpell='major-image', lastsUntil='dispelled',
                     leashRadiusFt=30,
                     obeys='the character who drew the card',
                     blankedWhen='dispelled, or the card is picked up (the illusion '
                                 'dispels automatically and instantly)'),
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # --- slice 6: the wearables, lenses, and small instruments ---

    item, line = typed('magic:wondrous:belt-monk-s', 'Belt, Monk\'s',
                       'The wearer\'s AC and unarmed damage is treated as a monk of '
                       'five levels higher',
                       'If donned by a character with the Stunning Fist feat, the '
                       'belt lets her make one additional stunning attack per day',
                       'If the character is not a monk, she gains the AC and unarmed '
                       'damage of a 5th-level monk',
                       'This AC bonus functions just like the monk\'s AC bonus')
    passive(item, line, dict(
        monkLevelEquivalence=5,
        nonMonkText='If the character is not a monk, she gains the AC and unarmed '
                    'damage of a 5th-level monk',
        acBonusFunctionsAs='the monk\'s AC bonus',
        stunningFist=dict(extraPerDay=1, requiresFeat='Stunning Fist'),
        appliedBy='caller — the sheet consumes the monk AC/unarmed-damage tables'))

    item, line = typed('magic:wondrous:bracers-of-archery-greater',
                       'Bracers of Archery, Greater',
                       'empower the wearer to use any bow (not including crossbows) '
                       'as if she were proficient in its use',
                       'she gains a +2 competence bonus on attack rolls and a +1 '
                       'competence bonus on damage rolls whenever using that type of '
                       'bow',
                       'Both bracers must be worn for the magic to be effective')
    passive(item, line, dict(
        bowProficiency=dict(grant='any bow (not including crossbows)',
                            ifAlreadyProficient=dict(attackBonus=2, damageBonus=1,
                                                     kind='competence')),
        requiresBothBracers=True))

    item, line = typed('magic:wondrous:bracers-of-archery-lesser',
                       'Bracers of Archery, Lesser',
                       'These wristbands function as greater bracers of archery',
                       'except that they grant a +1 competence bonus on attack rolls '
                       'and no bonus on damage rolls')
    passive(item, line, dict(
        bowProficiency=dict(grant='any bow (not including crossbows)',
                            ifAlreadyProficient=dict(attackBonus=1, damageBonus=0,
                                                     kind='competence')),
        requiresBothBracers=True,
        derivedFrom='magic:wondrous:bracers-of-archery-greater'))

    item, line = typed('magic:wondrous:cloak-of-etherealness',
                       'Cloak of Etherealness',
                       'On command, the cloak makes its wearer ethereal (as the '
                       'ethereal jaunt spell)',
                       'The effect is dismissible',
                       'The cloak works for a total of up to 10 minutes per day',
                       'This duration need not be continuous')
    powers(item, line, dict(
        id='go-ethereal', action=None, activation='command word', togglePower=True,
        dismissible=True, dailyLimit=10,
        payload=dict(asSpell='ethereal-jaunt',
                     poolNote='each minute of etherealness counts one use of the '
                              'daily pool; need not be continuous')))

    item, line = typed('magic:wondrous:darkskull', 'Darkskull',
                       'the area around it is treated as though an unhallow spell had '
                       'been cast with the skull as the touched point of origin',
                       'except that no additional spell effect is tied or fixed to '
                       'the darkskull')
    passive(item, line, dict(
        asSpell='unhallow', emanatesFrom='the skull wherever it goes',
        noFixedSpellEffect=True,
        worldResolution='caller-side area emanation'))

    item, line = typed('magic:wondrous:eyes-of-charming', 'Eyes of Charming',
                       'use charm person (one target per round) merely by meeting a '
                       'target\'s gaze',
                       'Those failing a DC 16 Will save are charmed as per the spell',
                       'If the wearer has only one lens, the DC of the saving throw '
                       'is reduced to 10')
    powers(item, line, dict(
        id='charming-gaze', action=None, activation='command word',
        payload=dict(asSpell='charm-person', targetsPerRound=1,
                     save=dict(kind='Will', dc=16, mode='negates'),
                     singleLens=dict(dc=10))))

    item, line = typed('magic:wondrous:eyes-of-doom', 'Eyes of Doom',
                       'cast doom upon those around him (one target per round) as a '
                       'gaze attack, except that the wearer must take a standard '
                       'action',
                       'those merely looking at the wearer are not affected',
                       'Those failing a DC 11 Will save are affected as by the doom '
                       'spell',
                       'If the wearer has only one lens, the DC of the saving throw '
                       'is reduced to 10',
                       'if the wearer has both lenses, he gains the additional power '
                       'of a continual deathwatch effect and can use fear (Will DC 16 '
                       'partial) as a normal gaze attack once per week')
    powers(item, line,
           dict(id='doom-gaze', action='standard', activation='command word',
                payload=dict(asSpell='doom', targetsPerRound=1,
                             gazeExcept='the wearer must take a standard action, and '
                                        'those merely looking at the wearer are not '
                                        'affected',
                             save=dict(kind='Will', dc=11, mode='negates'),
                             singleLens=dict(dc=10))),
           dict(id='fear-gaze', action=None, activation='command word',
                payload=dict(asSpell='fear',
                             save=dict(kind='Will', dc=16, mode='partial'),
                             requires='both lenses', gazeAttack=True,
                             window=dict(days=7, text='once per week'))))
    passive(item, line, dict(
        asSpell='deathwatch', continual=True, requires='both lenses',
        text='if the wearer has both lenses, he gains the additional power of a '
             'continual deathwatch effect'))

    item, line = typed('magic:wondrous:eyes-of-petrification',
                       'Eyes of Petrification',
                       'use a petrification gaze attack (Fortitude DC 19 negates) for '
                       '10 rounds per day',
                       'Both lenses must be worn for the magic to be effective')
    powers(item, line, dict(
        id='petrification-gaze', action=None, activation='command word', dailyLimit=10,
        payload=dict(gazeAttack=True, requiresBothLenses=True,
                     save=dict(kind='Fortitude', dc=19, mode='negates'),
                     poolNote='each round of gazing counts one use of the daily pool',
                     petrificationResolution='caller-side')))

    item, line = typed('magic:wondrous:hand-of-glory', 'Hand of Glory',
                       'If a magic ring is placed on one of the fingers of the hand, '
                       'the wearer benefits from the ring as if wearing it herself',
                       'it does not count against her two-ring limit',
                       'The hand can wear only one ring at a time',
                       'taking up space as a magic necklace would')
    item['handOfGloryProfile'] = dict(
        ringSlots=1,
        ringBenefits='the wearer benefits from the ring as if wearing it herself',
        ringLimitText='does not count against her two-ring limit',
        occupiedSlot='the necklace space (as a magic necklace would)',
        projectionNote='the sheet consumes the ring\'s typed effects on the wearer; '
                       'the custodial ring-in-finger placement stays caller-side',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:lyre-of-building', 'Lyre of Building',
                       'a single use of this lyre negates any attacks made against '
                       'all inanimate construction (walls, roof, floor, and so on) '
                       'within 300 feet',
                       'This includes the effects of a horn of blasting, a '
                       'disintegrate spell, or an attack from a ram or similar siege '
                       'weapon',
                       'The lyre can be used in this way once per day, with the '
                       'protection lasting for 30 minutes',
                       'Once a week its strings can be strummed so as to produce '
                       'chords that magically construct buildings, mines, tunnels, '
                       'ditches, or whatever',
                       'equal to the work of 100 humans laboring for three days',
                       'Each hour after the first, a character playing the lyre must '
                       'make a DC 18 Perform (string instruments) check',
                       'she must stop and cannot play the lyre again for this purpose '
                       'until a week has passed',
                       span=10)
    powers(item, line,
           dict(id='protection-song', action=None, activation='command word',
                dailyLimit=1,
                payload=dict(negates='any attacks made against all inanimate '
                                     'construction within 300 feet',
                             includes=['a horn of blasting', 'a disintegrate spell',
                                       'an attack from a ram or similar siege weapon'],
                             radiusFt=300,
                             protection=dict(unit='minute', amount=30))),
           dict(id='construction-strum', action=None, activation='command word',
                payload=dict(constructs='buildings, mines, tunnels, ditches, or '
                                        'whatever',
                             work='the work of 100 humans laboring for three days in '
                                  '30 minutes of playing',
                             performCheck=dict(skill='Perform (string instruments)',
                                               dc=18,
                                               note='each hour after the first'),
                             failure='she must stop and cannot play the lyre again '
                                     'for this purpose until a week has passed',
                             worldResolution='caller-side construction')))
    item['commandWordPowers'][1]['weeklyWindowDays'] = 7

    item, line = typed('magic:wondrous:mask-of-the-skull', 'Mask of the Skull',
                       'Once per day, after it has been worn for at least 1 hour, the '
                       'mask can be loosed to fly from the wearer\'s face',
                       'It travels up to 50 feet away from the wearer and attacks a '
                       'target assigned to it',
                       'makes a touch attack against the target based on the wearer\'s '
                       'base attack bonus',
                       'the target must make a DC 20 Fortitude save or be struck '
                       'dead, as if affected by a finger of death spell',
                       'If the target succeeds on his saving throw, he nevertheless '
                       'takes 3d6+13 points of damage',
                       'After attacking (whether successful or not), the mask flies '
                       'back to its user',
                       'The mask has AC 16, 10 hit points, and hardness 6',
                       span=8)
    powers(item, line, dict(
        id='fly-out-attack', action=None, activation='command word', dailyLimit=1,
        payload=dict(requires='worn for at least 1 hour first',
                     travelFt=50, target='assigned to it by the wearer',
                     attack=dict(kind='touch', bonus='the wearer\'s base attack bonus'),
                     save=dict(kind='Fortitude', dc=20,
                               mode='be struck dead, as if affected by a finger of '
                                    'death spell'),
                     savedEffect=dict(damage='3d6+13'),
                     returns='After attacking (whether successful or not), the mask '
                             'flies back to its user',
                     maskBody=dict(armorClass=16, hitPoints=10, hardness=6),
                     worldResolution='caller-side strike and save')))

    item, line = typed('magic:wondrous:ring-gates', 'Ring Gates',
                       'These always come in pairs—two iron rings, each about 18 '
                       'inches in diameter',
                       'The rings must be on the same plane of existence and within '
                       '100 miles of each other to function',
                       'Whatever is put through one ring comes out the other',
                       'up to 100 pounds of material can be transferred each day',
                       'A character can reach through to grab things near the other '
                       'ring, or even stab a weapon through if so desired',
                       'a character could stick his head through to look around',
                       'A spellcaster could even cast a spell through a ring gate',
                       'A Small character can make a DC 13 Escape Artist check to '
                       'slip through',
                       'Creatures of Tiny, Diminutive, or Fine size can pass through '
                       'easily',
                       'Each ring has a "entry side" and an "exit side," both marked '
                       'with appropriate symbols')
    item['ringGateProfile'] = dict(
        pair=True, diameterInches=18,
        requires=dict(samePlane=True, withinMiles=100),
        transfer=dict(poundsPerDay=100,
                      notCounted='Objects only partially pushed through and then '
                                 'retracted do not count'),
        allows=['reach through to grab things near the other ring',
                'stab a weapon through', 'stick a head through to look around',
                'cast a spell through'],
        passage=dict(small=dict(skill='Escape Artist', dc=13),
                     passFreely=['Tiny', 'Diminutive', 'Fine']),
        sides='each ring has an entry side and an exit side, both marked',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # --- slice 7: the big-machine items' stamps ---

    item, line = typed('magic:wondrous:robe-of-stars', 'Robe of Stars',
                       'travel physically to the Astral Plane, along with all that '
                       'she is wearing or carrying',
                       'It gives its wearer a +1 luck bonus on all saving throws',
                       'use up to six of the embroidered stars on the chest portion '
                       'of the robe as +5 shuriken',
                       'The robe grants its wearer proficiency with such weapons',
                       'Each shuriken disappears after it is used',
                       span=8)
    powers(item, line,
           dict(id='astral-travel', action=None, activation='command word',
                payload=dict(travelsTo='the Astral Plane',
                             physically=True,
                             carries='all that she is wearing or carrying',
                             asSpell='astral-projection',
                             worldResolution='caller-side planar travel')),
           dict(id='star-shuriken', action=None, activation='command word',
                usesEver=6,
                payload=dict(shuriken=dict(equivalent='+5 shuriken',
                                           count='up to six embroidered stars'),
                             proficiencyGranted=True,
                             disappearsAfterUse=True)))
    passive(item, line, dict(
        luckBonus=dict(statId='saves', amount=1, kind='luck'),
        text='It gives its wearer a +1 luck bonus on all saving throws'))

    item, line = typed('magic:wondrous:helm-of-brilliance', 'Helm of Brilliance',
                       'ten diamonds, twenty rubies, thirty fire opals, and forty '
                       'opals',
                       'Diamond: Prismatic spray (save DC 20)',
                       'Ruby: Wall of fire',
                       'Fire opal: Fireball (10d6, Reflex DC 20 half )',
                       'Opal: Daylight',
                       'The helm may be used once per round, but each gem can perform '
                       'its spell-like power just once',
                       'It emanates a bluish light when undead are within 30 feet',
                       'This light causes 1d6 points of damage per round',
                       'command any weapon he wields to become a flaming weapon',
                       'The command takes 1 round to take effect',
                       'The helm provides resistance to fire 30',
                       'does not stack with similar protection from other sources',
                       'the helm loses its powers and the gems turn to worthless '
                       'powder',
                       'Removing a jewel destroys it',
                       'If a creature wearing the helm is damaged by magical fire (after the fire '
                       'protection is taken into account) and fails an additional '
                       'DC 15 Will save',
                       'the remaining gems on the helm overload and detonate',
                       span=20)
    powers(item, line,
           dict(id='prismatic-spray-diamond', action=None, activation='command word',
                usesEver=10,
                payload=dict(asSpell='prismatic-spray', save=dict(kind='Will', dc=20),
                             gem='diamond')),
           dict(id='wall-of-fire-ruby', action=None, activation='command word',
                usesEver=20,
                payload=dict(asSpell='wall-of-fire', gem='ruby')),
           dict(id='fireball-fire-opal', action=None, activation='command word',
                usesEver=30,
                payload=dict(asSpell='fireball', damage='10d6',
                             save=dict(kind='Reflex', dc=20, mode='half'),
                             gem='fire opal')),
           dict(id='daylight-opal', action=None, activation='command word',
                usesEver=40,
                payload=dict(asSpell='daylight', gem='opal')))
    passive(item, line, dict(
        undeadLight=dict(radiusFt=30, damage='1d6',
                         per='round', text='emanates a bluish light when undead are '
                                           'within 30 feet, causing 1d6 points of '
                                           'damage per round to all such creatures '
                                           'within that range'),
        flamingWeapon=dict(takes='1 round to take effect',
                           inAddition='whatever abilities the weapon may already '
                                      'have, unless it already is a flaming weapon'),
        fireResistance=dict(amount=30,
                            doesNotStack=True),
        overload=dict(trigger='damaged by magical fire (after the fire protection is '
                              'taken into account) and fails an additional DC 15 '
                              'Will save',
                      diamonds='prismatic sprays that each randomly target a creature '
                               'within range (possibly the wearer)',
                      rubies='straight-line walls of fire extending outward in a '
                             'random direction',
                      fireOpals='fireballs centered on the helm wearer',
                      opalsAndHelm='destroyed',
                      resolution='caller-side detonation'),
        depletion='Once all its jewels have lost their magic, the helm loses its '
                  'powers and the gems turn to worthless powder; removing a jewel '
                  'destroys it',
        oneUsePerRound='The helm may be used once per round, but each gem can '
                       'perform its spell-like power just once'))

    item, line = typed('magic:wondrous:mirror-of-opposition',
                       'Mirror of Opposition',
                       'activated by speaking a command word',
                       'The same command word deactivates the mirror',
                       'If a creature sees its reflection in the mirror\'s surface, '
                       'an exact duplicate of that creature comes into being',
                       'This opposite immediately attacks the original',
                       'The duplicate has all the possessions and powers of its '
                       'original (including magic)',
                       'Upon the defeat or destruction of either the duplicate or the '
                       'original, the duplicate and her items disappear completely',
                       'The mirror functions up to four times per day')
    powers(item, line, dict(
        id='oppose', action=None, activation='command word', togglePower=True,
        dailyLimit=4,
        payload=dict(duplicate=dict(exact=True,
                                    possessions='all the possessions and powers of '
                                                'its original (including magic)',
                                    immediatelyAttacks='the original',
                                    disappearsWhen='upon the defeat or destruction of '
                                                   'either the duplicate or the '
                                                   'original',
                                    worldResolution='caller-side duplicate and '
                                                    'combat'))))

    item, line = typed('magic:wondrous:cubic-gate', 'Cubic Gate',
                       'Each of the six sides of the cube is keyed to a plane, one of '
                       'which is the Material Plane',
                       'If a side of the cubic gate is pressed once, it opens a gate '
                       'to a random point on the plane keyed to that side',
                       'There is a 10% chance per minute that an outsider from that '
                       'plane (determine randomly) comes through it',
                       'Pressing the side a second time closes the gate',
                       'It is impossible to open more than one gate at a time',
                       'If a side is pressed twice in quick succession, the character '
                       'so doing is transported to a random point on the other plane, '
                       'along with all creatures in adjacent squares',
                       'The other creatures may avoid this fate by succeeding on '
                       'DC 23 Will saves')
    powers(item, line,
           dict(id='press-open', action=None, activation='command word',
                payload=dict(opens='a gate to a random point on the plane keyed to '
                                   'that side',
                             oneGateOnly='It is impossible to open more than one '
                                         'gate at a time',
                             outsiderChance=dict(chancePct=10, per='minute',
                                                 determine='randomly'),
                             gateResolution='caller-side gate')),
           dict(id='press-close', action=None, activation='command word',
                payload=dict(closes='the gate (pressing the side a second time)')),
           dict(id='press-twice-transport', action=None, activation='command word',
                payload=dict(transports='the character to a random point on the '
                                        'other plane',
                             carries='all creatures in adjacent squares',
                             escape=dict(kind='Will', dc=23, mode='avoids this fate'),
                             travelResolution='caller-side')))

    item, line = typed('magic:wondrous:cube-of-frost-resistance',
                       'Cube of Frost Resistance',
                       'activated or deactivated by pressing one side',
                       'creates a cube-shaped area 10 feet on a side centered on the '
                       'possessor',
                       'The temperature within this area is always at least 65°F',
                       'The field absorbs all cold-based attacks',
                       'subjected to more than 50 points of cold damage in 1 round',
                       'it collapses into its portable form and cannot be reactivated '
                       'for 1 hour',
                       'If the field absorbs more than 100 points of cold damage in '
                       'a 10-round period, the cube is destroyed')
    powers(item, line, dict(
        id='press', action=None, activation='command word', togglePower=True,
        payload=dict(area=dict(cubeFt=10, centeredOn='the possessor, or the cube '
                                                  'itself if placed on a surface'),
                     temperature=dict(minFahrenheit=65),
                     absorbs='all cold-based attacks',
                     collapse=dict(when='more than 50 points of cold damage in 1 '
                                        'round',
                                   form='portable',
                                   lockout=dict(unit='hour', amount=1)),
                     destroyed=dict(when='more than 100 points of cold damage in a '
                                         '10-round period'),
                     worldResolution='caller-side field')))

    item, line = typed('magic:wondrous:well-of-many-worlds',
                       'Well of Many Worlds',
                       'Anything placed within it is immediately cast to another '
                       'world—a parallel world, another planet, or a different plane '
                       '(chosen randomly)',
                       'If the well is moved, the random factor again comes into '
                       'play',
                       'It can be picked up, folded, or rolled, just as a portable '
                       'hole can be',
                       'Objects from the world the well touches can come through the '
                       'opening just as easily as from the initiating place',
                       '(It is a two-way portal.)')
    item['wellProfile'] = dict(
        casts='anything placed within it',
        destination='a parallel world, another planet, or a different plane (chosen '
                    'randomly)',
        rerolls='If the well is moved, the random factor again comes into play',
        handling='It can be picked up, folded, or rolled, just as a portable hole '
                 'can be',
        twoWay=True,
        worldResolution='caller-side travel and arrivals',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:iron-flask', 'Iron Flask',
                       'he can force any creature from another plane into the '
                       'container, provided that creature fails a DC 19 Will save',
                       'The range of this effect is 60 feet',
                       'Only one creature at a time can be so contained',
                       'Loosing the stopper frees the captured creature',
                       'The command word can be given only once per day',
                       'the creature can be forced to serve for 1 hour',
                       'If freed without the command word, the creature acts '
                       'according to its natural inclinations',
                       'provides it a +2 bonus on its saving throw and makes it '
                       'hostile',
                       '01–50\tEmpty\t89\tDemon (glabrezu)',
                       '51–54\tLarge air elemental\t90\tDemon (succubus)',
                       '100\tDemon (balor) or devil (pit fiend)—equal chance for '
                       'either',
                       span=20)
    item['flaskProfile'] = dict(
        save=dict(kind='Will', dc=19, mode='forces the creature in on a failure'),
        rangeText='The range of this effect is 60 feet',
        dailyLimit=1, oneCaptiveText='Only one creature at a time can be so contained',
        freeing=dict(byCommandWord='forced to serve for 1 hour',
                     withoutIt='the creature acts according to its natural '
                               'inclinations (usually attacks the user)'),
        secondAttempt=dict(saveBonus=2, hostile=True),
        contentsTable=[
            dict(d100='01–50', contents='Empty'),
            dict(d100='51–54', contents='Large air elemental'),
            dict(d100='55–58', contents='Arrowhawk'),
            dict(d100='59–62', contents='Large earth elemental'),
            dict(d100='63–66', contents='Xorn'),
            dict(d100='67–70', contents='Large fire elemental'),
            dict(d100='71–74', contents='Salamander'),
            dict(d100='75–78', contents='Large water elemental'),
            dict(d100='79–82', contents='Adult tojanida'),
            dict(d100='83–84', contents='Chaos Beast'),
            dict(d100='85–86', contents='Formian taskmaster'),
            dict(d100='87', contents='Demon (vrock)'),
            dict(d100='88', contents='Demon (hezrou)'),
            dict(d100='89', contents='Demon (glabrezu)'),
            dict(d100='90', contents='Demon (succubus)'),
            dict(d100='91', contents='Devil (osyluth)'),
            dict(d100='92', contents='Devil (barbazu)'),
            dict(d100='93', contents='Devil (erinyes)'),
            dict(d100='94', contents='Devil (cornugon)'),
            dict(d100='95', contents='Celestial (avoral)'),
            dict(d100='96', contents='Celestial (ghaele)'),
            dict(d100='97', contents='Formian myrmarch'),
            dict(d100='98', contents='Arrowhawk, elder'),
            dict(d100='99', contents='Rakshasa'),
            dict(d100='100', contents='Demon (balor) or devil (pit fiend)—equal '
                                      'chance for either')],
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:cube-of-force', 'Cube of Force',
                       'The cube has 36 charges, which are renewed each day',
                       'presses one face of the cube to activate a particular type of '
                       'screen or to deactivate the device',
                       'Each effect costs a certain number of charges to maintain for '
                       'every minute (or portion of a minute) it is in operation',
                       'the possessor\'s speed is limited to the maximum value given '
                       'on the table',
                       'attacks dealing more than 30 points of damage drain 1 charge '
                       'for every 10 points of damage beyond 30',
                       'These spells (given in the list below) cannot be cast into or '
                       'out of the cube',
                       '1\t1\t30 ft.\tKeeps out gases, wind, etc.',
                       '2\t2\t20 ft.\tKeeps out nonliving matter',
                       '3\t3\t15 ft.\tKeeps out living matter',
                       '4\t4\t10 ft.\tKeeps out magic',
                       '5\t6\t10 ft.\tKeeps out all things',
                       '6\t0\tAs normal\tDeactivates',
                       'Horn of blasting\t6',
                       'Wall of fire\t2', 'Passwall\t3', 'Disintegrate\t6',
                       'Phase door\t5', 'Prismatic spray\t7',
                       span=24)
    item['cubeOfForceProfile'] = dict(
        chargesPerDay=36,
        damageDrain=dict(threshold=30, chargesPer='10 points beyond 30'),
        spellsCannotCross='cannot be cast into or out of the cube',
        spellDrainsById={'horn-of-blasting': 6, 'wall-of-fire': 2, 'passwall': 3,
                         'disintegrate': 6, 'phase-door': 5, 'prismatic-spray': 7},
        facesById=[
            dict(face=1, chargeCost=1, maxSpeed='30 ft.',
                 effect='Keeps out gases, wind, etc.'),
            dict(face=2, chargeCost=2, maxSpeed='20 ft.',
                 effect='Keeps out nonliving matter'),
            dict(face=3, chargeCost=3, maxSpeed='15 ft.',
                 effect='Keeps out living matter'),
            dict(face=4, chargeCost=4, maxSpeed='10 ft.',
                 effect='Keeps out magic'),
            dict(face=5, chargeCost=6, maxSpeed='10 ft.',
                 effect='Keeps out all things'),
            dict(face=6, chargeCost=0, maxSpeed='As normal',
                 effect='Deactivates')],
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:mirror-of-life-trapping',
                       'Mirror of Life Trapping',
                       'activated by giving a command word',
                       'The same command word deactivates the mirror',
                       'fifteen nonspatial extradimensional compartments',
                       'Any creature coming within 30 feet of the device and looking '
                       'at its own reflection must make a DC 23 Will save',
                       'A creature not aware of the nature of the device always sees '
                       'its own reflection',
                       'drops to 50% if the creature is aware that the mirror traps '
                       'life',
                       'constructs and undead are not trapped',
                       'nor are inanimate objects and other nonliving matter',
                       'A victim\'s equipment (including clothing and anything being '
                       'carried) remains behind',
                       'he can call the reflection of any creature trapped within to '
                       'its surface and engage his powerless prisoner in conversation',
                       'Another command word frees the trapped creature',
                       'Each pair of command words is specific to each prisoner',
                       span=14)
    item['mirrorProfile'] = dict(
        cellsCount=15,
        trap=dict(radiusFt=30, save=dict(kind='Will', dc=23, mode='trapped'),
                  immune=['constructs', 'undead', 'inanimate objects and other '
                          'nonliving matter'],
                  gazeText='drops to 50% if the creature is aware that the mirror '
                           'traps life and seeks to avoid looking at it (treat as a '
                           'gaze attack)'),
        reflectionChance=dict(unaware=100, aware=50),
        equipmentRemainsBehind=True,
        perPrisonerCommandWordsText='Each pair of command words is specific to each '
                                    'prisoner',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:apparatus-of-the-crab',
                       'Apparatus of the Crab',
                       'This item appears to be a large, sealed iron barrel',
                       'a secret catch (Search DC 20 to locate) that opens a hatch',
                       'Anyone who crawls inside finds ten (unlabeled) levers',
                       'hp 200; hardness 15; Spd 20 ft., swim 20 ft.',
                       'AC 20 (–1 size, +11 natural)',
                       'Atk +12 melee (2d8, 2 pincers)',
                       span=10)
    item['apparatusProfile'] = dict(
        barrel=dict(searchDC=20, opens='a hatch in one end'),
        levers=10, leversUnlabeled=True,
        vehicle=dict(hitPoints=200, hardness=15,
                     landSpeedFt=20, swimSpeedFt=20,
                     armorClass=20, armorClassComponents='–1 size, +11 natural',
                     attack='Atk +12 melee (2d8, 2 pincers)'),
        leverEffects='the ten levers\' functions resolve caller-side from the table',
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'


    item, line = typed('magic:wondrous:vestment-druid-s', 'Vestment, Druid\'s',
                       'When this item is worn by a character with the wild shape '
                       'ability, the character can use that ability one additional '
                       'time each day')
    passive(item, line, dict(
        extraWildShapeUsesPerDay=1, requires='the wild shape ability',
        appliedBy='caller — the wild shape engine consumes the extra use'))



def link_wondrous_uniques(items, lines, source):
    """Type the command-word uniques and the continual-defense wearables.

    Typed: three carpets of flying (the transcribed capacity table's three
    sizes — the 6-ft-by-9-ft market row is flagged broken: a known mistake for
    this edition, per the owner's ruling),
    the broom of flying, the decanter of endless water, the rope of climbing,
    the instant fortress, the folding boat, the scabbard of keen edges, both
    cloaks of displacement (the minor's continual 20% miss chance rides the
    defensive-concealment grant; the major's 15-rounds-per-day displacement
    rides the pooled timed power), the amulet of proof against detection and
    location (a fixed-DC divination-defense grant), the brooch of shielding
    (the magic-missile absorption pool), the efreeti bottle (a once-per-day
    opening against its d% outcomes), and the bottle of air. The command-word
    transaction machines these activations: the caller confirms the action
    and provocation from each item's prose each use. Canon: WONDROUS ITEMS.txt.
    """
    file = 'WONDROUS ITEMS.txt'

    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(file), 1) if row.startswith(prefix))
        return line, ' '.join(lines(file)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed or stayed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def powers(item, line, *power_list):
        item['commandWordPowers'] = list(power_list)
        item['resolution'] = 'supported-workflow'

    # --- carpets: one heading, a three-size table; the 6x9 has no row ---
    line, prose = entry('Carpet of Flying', span=10)
    for phrase in ('fly through the air as if affected by an overland flight spell of '
                   'unlimited duration',
                   'its own command word to activate it',
                   'whether the speaker is on the rug or not',
                   'controlled by spoken directions',
                   'carry up to double its capacity, but doing so reduces its speed to '
                   '30 feet',
                   'average maneuverability', 'can still hover'):
        if phrase not in prose:
            raise ValueError(f'carpet source changed: missing {phrase!r}')
    rows = {'5-ft-by-5-ft': (200, 40, 8), '5-ft-by-10-ft': (400, 40, 15),
            '10-ft-by-10-ft': (800, 40, 10)}
    carpet_line = line
    for slug, (capacity, speed, weight) in rows.items():
        item = items['magic:wondrous:carpet-of-flying-' + slug]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed: {item["id"]}')
        item['weightLb'] = weight
        item['commandWordPowers'] = [dict(
            id='deploy', action=None, activation='command-word',
            payload=dict(spellComparable='overland-flight', maneuverability='average',
                         duration='unlimited', control='spoken directions',
                         activationRange='voice range, whether the speaker is on the rug '
                                         'or not',
                         capacityLb=capacity, speedFt=speed,
                         doubleCapacitySpeedFt=30, canHover=True,
                         carryingResolution='caller-adjudicated'))]
        item['resolution'] = 'supported-workflow'
    item = items['magic:wondrous:carpet-of-flying-6-ft-by-9-ft']
    if item.get('resolution') != 'reference-only':
        raise ValueError('Item already typed: 6x9 carpet')
    item['stayReason'] = ('flagged broken — a known mistake for this edition (owner '
                          'ruling 2026-12-06): the canon capacity table lists three '
                          'sizes, so the 6-ft-by-9-ft market row carries no '
                          'capacity/speed row and none is awaited')
    item['knownEditionMistake'] = True

    item, line = typed('magic:wondrous:broom-of-flying', 'Broom of Flying',
                       'up to 9 hours per day (split up as its owner desires)',
                       'carry 200 pounds and fly at a speed of 40 feet, or up to 400 '
                       'pounds at a speed at 30 feet',
                       'comes to its owner from as far away as 300 yards when she speaks '
                       'the command word',
                       'speed of 40 feet when it has no rider', span=6)
    item['weightLb'] = 3
    powers(item, line,
           dict(id='fly', action=None, activation='command-word',
                payload=dict(spellComparable='overland-flight', maneuverability='average',
                             pooledPerDay=dict(unit='hour', amount=9,
                                               splitAsOwnerDesires=True,
                                               trackedBy='caller'),
                             capacityBySpeed=[dict(capacityLb=200, speedFt=40),
                                              dict(capacityLb=400, speedFt=30)],
                             unladenSpeedFt=40)),
           dict(id='recall', action=None, activation='command-word',
                payload=dict(distanceFt=900, distanceNote='300 yards',
                             soloTravel='travels alone to any destination the owner '
                                        'names and knows the location and layout of')))

    item, line = typed('magic:wondrous:decanter-of-endless-water',
                       'Decanter of Endless Water',
                       'Separate command words determine the type as well as the volume '
                       'and velocity',
                       ' pours out 1 gallon per round',
                       'produces a 5-foot-long stream at 5 gallons per round',
                       'produces a 20-foot-long, 1-foot-wide stream at 30 gallons per '
                       'round',
                       'DC 12 Strength check to avoid being knocked down',
                       'deals 1d4 points of damage but can only affect one target per '
                       'round',
                       'The command word must be spoken to stop it', span=10)
    powers(item, line,
           dict(id='stream', action=None, activation='command-word',
                payload=dict(gallonsPerRound=1, water='fresh or salt, chosen at activation')),
           dict(id='fountain', action=None, activation='command-word',
                payload=dict(streamLengthFt=5, gallonsPerRound=5,
                             water='fresh or salt, chosen at activation')),
           dict(id='geyser', action=None, activation='command-word',
                payload=dict(streamLengthFt=20, streamWidthFt=1, gallonsPerRound=30,
                             backPressure=dict(save=dict(kind='Strength', dc=12,
                                                         failure='knocked down')),
                             damage=dict(dice='1d4', targetsPerRound=1),
                             water='fresh or salt, chosen at activation'),
                stopsOnCommandWord=True))

    item, line = typed('magic:wondrous:rope-of-climbing', 'Rope of Climbing',
                       'no thicker than a wand, but it is strong enough to support '
                       '3,000 pounds',
                       'the rope snakes forward, upward, downward, or in any other '
                       'direction at 10 feet per round',
                       'It can unfasten itself and return in the same manner',
                       'commanded to knot or unknot itself',
                       'Knotting shortens the rope to a 50-foot length until the knots '
                       'are untied but lowers the DC of Climb checks while using it by 10',
                       'A creature must hold one end of the rope when its magic is invoked',
                       span=8)
    item['weightLb'] = 3
    powers(item, line,
           dict(id='animate', action=None, activation='on-command',
                payload=dict(lengthFt=60, movementFtPerRound=10, supportsLb=3000,
                             attaches='securely wherever its owner desires',
                             requires='a creature holds one end while its magic is invoked')),
           dict(id='unfasten-and-return', action=None, activation='on-command',
                payload=dict(requires='a creature holds one end while its magic is invoked')),
           dict(id='knot-or-unknot', action=None, activation='on-command', toggle=True,
                payload=dict(knotted=dict(lengthFt=50, climbCheckDcChange=-10),
                             unknots=dict(lengthFt=60, climbCheckDcChange=0))))

    item, line = typed('magic:wondrous:instant-fortress', 'Instant Fortress',
                       'speaking a command word it grows to form a tower 20 feet square '
                       'and 30 feet high',
                       'arrow slits on all sides and a crenellated battlement atop it',
                       'extend 10 feet into the ground, rooting it to the spot and '
                       'preventing it from being tipped over',
                       'a small door that opens only at the command of the owner of the '
                       'fortress—even knock spells can\'t open the door', span=6)
    powers(item, line, dict(
        id='deploy', action=None, activation='command-word',
        payload=dict(tower=dict(footprintFt=20, heightFt=30), wallsExtendFtIntoGround=10,
                     features='arrow slits on all sides, a crenellated battlement',
                     door='opens only at the owner\'s command; knock spells cannot open it',
                     deploymentResolution='caller-adjudicated')))

    item, line = typed('magic:wondrous:boat-folding', 'Boat, Folding',
                       'a command word is given, however, the box unfolds itself to form '
                       'a boat 10 feet long, 4 feet wide, and 2 feet in depth',
                       'A second command word causes it to unfold to a ship 24 feet long, '
                       '8 feet wide, and 6 feet deep',
                       'Any objects formerly stored in the box now rest inside the boat '
                       'or ship',
                       'A third word of command causes the boat or ship to fold itself '
                       'into a box once again',
                       'The boat can hold four people comfortably, while the ship '
                       'carries fifteen with ease', span=10)
    powers(item, line,
           dict(id='unfold-boat', action=None, activation='command-word',
                payload=dict(form='boat', dimensionsFt=dict(length=10, width=4, depth=2),
                             capacity='four people comfortably',
                             fittings='one pair of oars, an anchor, a mast, a lateen sail',
                             contentsTransfer='objects formerly stored in the box rest '
                                              'inside'),
                replacesForms=['ship']),
           dict(id='unfold-ship', action=None, activation='command-word',
                payload=dict(form='ship', dimensionsFt=dict(length=24, width=8, depth=6),
                             capacity='fifteen with ease',
                             fittings='a deck, single rowing seats, five sets of oars, a '
                                      'steering oar, an anchor, a deck cabin, a mast with '
                                      'a square sail',
                             contentsTransfer='objects formerly stored in the box rest '
                                              'inside'),
                replacesForms=['boat']),
           dict(id='fold-to-box', action=None, activation='command-word',
                payload=dict(form='box', dimensionsInches=dict(length=12, width=6, depth=6),
                             stores='items like any other box'),
                replacesForms=['boat', 'ship']))

    item, line = typed('magic:wondrous:scabbard-of-keen-edges', 'Scabbard of Keen Edges',
                       'It can shrink or enlarge to accommodate any knife, dagger, sword, '
                       'or similar weapon up to and including a greatsword',
                       'Up to three times per day on command, the scabbard casts keen edge '
                       'on any blade placed within it',
                       'Faint transmutation; CL 5th', span=5)
    item['weightLb'] = 1
    powers(item, line, dict(
        id='keen-edge', action=None, activation='on-command', dailyLimit=3,
        comparableTo='keen-edge', target='any blade placed within the scabbard'))
    # The cross-item blade relation (tools/blade_relations.py): the machine
    # places one bladed weapon, and the 3/day command cast applies the typed
    # keen-edge spell (10 min./level at the scabbard's CL 5th) with the
    # blade's instance pinned as the effect's itemInstanceId — the sheet
    # resolver doubles that weapon's threat range while the instance is live,
    # never past doubled, only piercing or slashing. The entry carries no
    # after-draw clause, so the spell's own duration governs.
    item['bladeProfile'] = dict(
        spellId='keen-edge', rowId='keen-edge', casterLevel=5, usesPerDay=3,
        fits='any knife, dagger, sword, or similar weapon up to and including a greatsword',
        bladeDamageTypes=['Piercing', 'Slashing'],
        similarShapes='caller-adjudicated for exotic blades (confirmed per placement)',
        oneBladeAtATime=True)

    item, line = typed('magic:wondrous:cloak-of-displacement-major',
                       'Cloak of Displacement, Major',
                       'on command its magical properties distort and warp light waves',
                       'works just like the displacement spell and lasts for a total of '
                       '15 rounds per day, which the wearer can divide up as she sees fit',
                       span=5)
    item['allowedSlotIds'] = ['shoulders']
    item['timedPower'] = dict(
        spellId='displacement', budget=dict(unit='round', amount=15, per='day'),
        consecutiveRequired=False, action=None,
        source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'
    item, line = typed('magic:wondrous:cloak-of-displacement-minor',
                       'Cloak of Displacement, Minor',
                       'only grants a 20% miss chance on attacks against the wearer',
                       'It functions continually', span=5)
    item['allowedSlotIds'] = ['shoulders']
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='defensive-concealment', applicationMode='adjudicate',
                                    missChancePercent=20, suppressedByTrueSeeing=True,
                                    totalConcealmentLike=False, targetableNormally=True,
                                    id='magic:wondrous:cloak-of-displacement-minor:concealment')))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:amulet-of-proof-against-detection-and-location',
                       'Amulet of Proof against Detection and Location',
                       'protects the wearer from scrying and magical location just as a '
                       'nondetection spell does',
                       'the caster of the divination must succeed on a caster level check '
                       '(1d20 + caster level) against a DC of 19 '
                       '(as if the caster had cast nondetection on herself )', span=5)
    item['allowedSlotIds'] = ['throat']
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='divination-defense', applicationMode='adjudicate',
                                    casterLevelCheckDcFixed=19,
                                    blocksDetectionBy=['scrying', 'magical location'],
                                    spellComparable='nondetection',
                                    id='magic:wondrous:amulet-of-proof-against-detection-and-location:defense')))
    item['resolution'] = 'supported-workflow'

    item, line = typed('magic:wondrous:brooch-of-shielding', 'Brooch of Shielding',
                       'absorb magic missiles of the sort generated by spell or '
                       'spell-like ability',
                       'absorb up to 101 points of damage from magic missiles before it '
                       'melts and becomes useless', span=5)
    item['allowedSlotIds'] = ['throat']
    item['absorptionProfile'] = dict(
        capacityPoints=101, absorbs='magic missiles generated by spell or spell-like '
        'ability', meltedState='useless', source=source(PROSE, line=line))
    item['resolution'] = 'supported-workflow'

    # The crystal balls: the scrying sensor machine (tools/crystal_ball.py).
    # The device rule ("as with the spell scrying (Will DC 16 negates)")
    # rides the typed scrying spell's sensor payload at the ball's CL 10th;
    # the 1-hour casting is a caller-timed ritual, the target's Will save
    # carries the typed knowledge/connection modifiers (caller-resolved —
    # targets are world state), a successful save locks the scryer out for
    # 24 hours, and the variant powers work through the ball on the target
    # viewed while a sensor is live.
    line, prose = entry('Crystal Ball', span=10)
    for phrase in ('see over virtually any distance or into other planes of existence',
                   'as with the spell scrying (Will DC 16 negates)',
                   'Certain crystal balls have additional powers that can be used '
                   'through the crystal ball on the target viewed',
                   'Crystal ball with detect thoughts (Will DC 13 negates)',
                   'send and receive silent mental messages with the person appearing '
                   'in the crystal ball',
                   'implant a suggestion (as the spell, Will DC 14 negates)'):
        if phrase not in prose:
            raise ValueError(f'crystal ball source changed: missing {phrase!r}')
    telepathy = dict(
        telepathy=dict(channel='send and receive silent mental messages with the '
                             'person appearing in the crystal ball'),
        suggestion=dict(spellId='suggestion', will=dict(dc=14, mode='negates'),
                        oncePerDay=True))
    ball_powers = {
        'magic:wondrous:crystal-ball': {},
        'magic:wondrous:crystal-ball-with-see-invisibility':
            dict(see_invisibility=dict(spellId='see-invisibility')),
        'magic:wondrous:crystal-ball-with-detect-thoughts':
            dict(detect_thoughts=dict(spellId='detect-thoughts',
                                      will=dict(dc=13, mode='negates'))),
        'magic:wondrous:crystal-ball-with-telepathy': telepathy,
        'magic:wondrous:crystal-ball-with-true-seeing':
            dict(true_seeing=dict(spellId='true-seeing')),
    }
    for key, powers_by_id in ball_powers.items():
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Ball already typed: {key}')
        item['resolution'] = 'supported-workflow'
        item['weightLb'] = 7
        item['scryingProfile'] = dict(
            casterLevel=10, willDc=16, durationMinutesPerLevel=1,
            successfulSaveLockoutHours=24, sensorEffectId='scrying',
            variantPowersById=powers_by_id, source=source(file, line=line))

    # The audit-noted families keep their recorded needs.
    stays = {
        'golem-manual': 'crafting-context bonus (audit)',
        'ioun-stones': 'orbit-confirmed grants stay recorded with the remaining stones '
                       'kept reference (audit)',
        'strand-of-prayer-beads': 'needs a bead inventory; bless and remove '
                                  'blindness/deafness are typed, karma/summons/wind walk '
                                  'are not (audit)',
    }
    for family, reason in stays.items():
        for key, definition in items.items():
            if key.startswith('magic:wondrous:') \
                    and definition.get('descriptionFamilyId') == family \
                    and definition.get('resolution') == 'reference-only':
                definition['stayReason'] = reason

    item, line = typed('magic:wondrous:efreeti-bottle', 'Efreeti Bottle',
                       'The bottle can be opened once per day',
                       '10% chance (01–10 on d%) that the efreeti is insane and attacks '
                       'immediately upon being released',
                       '10% chance (91–100) that the efreeti of the bottle grants three '
                       'wishes',
                       'the efreeti afterward disappears forever',
                       'the inhabitant of the bottle loyally serves the character for up '
                       'to 10 minutes per day (or until the efreeti\'s death), doing as '
                       'she commands',
                       'Roll each day the bottle is opened for that day\'s effect', span=8)
    item['weightLb'] = 1
    powers(item, line, dict(
        id='open-bottle', action=None, activation='open', dailyLimit=1,
        payload=dict(d100=[dict(min=1, max=10, outcome='an insane efreeti attacks '
                                'immediately, then disappears forever'),
                           dict(min=11, max=90, outcome='the efreeti loyally serves for '
                                'up to 10 minutes per day (or until slain), rolling each '
                                'day the bottle is opened'),
                           dict(min=91, max=100, outcome='the efreeti grants three '
                                'wishes, then disappears forever')],
                    serviceResolution='caller-adjudicated')))

    item, line = typed('magic:wondrous:bottle-of-air', 'Bottle of Air',
                       'retains air within it at all times, continually renewing its '
                       'contents',
                       'a character can draw air out of the bottle to breathe',
                       'shared by multiple characters who pass it around',
                       'Breathing out of the bottle is a standard action, but a character '
                       'so doing can then act for as long as she can hold her breath',
                       span=5)
    item['weightLb'] = 2
    powers(item, line, dict(
        id='draw-air', action='standard', activation='use',
        payload=dict(renewsAirContinually=True, shareable=True,
                     afterDrawing='the character can act for as long as she can hold '
                                  'her breath')))
