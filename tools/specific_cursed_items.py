"""Specific cursed item definitions and bounded encounter calculations."""


def catalog(lines, source, slug, coins):
    file = 'SPECIFIC CURSED ITEMS.txt'
    text = lines(file)
    sphere_line = next(i for i, line in enumerate(text, 1) if line.startswith('Sphere of Annihilation:'))
    items = {'sphere-of-annihilation': dict(
        id='sphere-of-annihilation', name='Sphere of Annihilation', source=source(file, line=sphere_line),
        diameterFt=2, weightLb=0, aura=dict(strength='strong', schoolId='transmutation', casterLevel=20),
        contact=dict(outcome='annihilates-matter', restoration='direct-divine-intervention-only'),
        control=dict(dc=30, dice='1d20', termIds=['characterLevel', 'intelligenceModifier'],
                     action='move', movementAction='free', acquisitionRangeFt=40,
                     maintenanceRangeFtPerCharacterLevel=10, maintenance=dict(unit='round', amount=1),
                     speedFt=10, speedAddFt=5, speedPerMargin=5, failedCheckSlideFt=10,
                     contest='opposed', allFailSlideToward='lowest-result', source=source(file, line=sphere_line + 2)),
        interactions=dict(gate=dict(spellId='gate', cases=[
            dict(through=50, result='destroy-sphere'), dict(through=85, result='no-effect'),
            dict(through=100, result='planar-displacement', radiusFt=180)]),
            cancellation=dict(itemId='magic:rods:cancellation', result='destroy-both',
                              radiusFt=60, damageDice='2d6', damageMultiplier=10),
            unaffectedSpellIds=['dispel-magic', 'mordenkainens-disjunction'], source=source(file, line=sphere_line + 10)),
        talismanItemId='magic:wondrous:talisman-of-the-sphere', resolution='geometry-and-effects-require-confirmation')}

    table = next(i for i, line in enumerate(text) if line.strip() == 'Table: SPECIFIC CURSED ITEMS')
    headings = {slug(line.split(':', 1)[0]): i for i, line in enumerate(text[:table], 1) if ':' in line}
    aliases = {'insence-of-obsession': 'incense-of-obsession', 'stone-of-weight': 'stone-of-weight-loadstone'}
    for i, line in enumerate(text[table+2:], table+3):
        if not line.strip():
            continue
        name, price = map(str.strip, line.split('\t'))
        key = aliases.get(slug(name), slug(name))
        if key in items or key not in headings:
            raise ValueError(f'Duplicate or unmatched cursed item: {name}')
        anchor = headings[key]
        item = items[key] = dict(id=key, name=text[anchor-1].split(':', 1)[0], source=source(file, line=anchor),
                                 market=dict(listedName=name, priceText=price, source=source(file, line=i)),
                                 resolution='reference-only')
        if price != '—':
            item['market']['priceCp'] = coins(price)
        if key in ('bag-of-devouring', 'crystal-hypnosis-ball'):
            item['creationKnown'] = False
    return items


def sphere_control_check(core, *, die, character_level, intelligence_modifier, distance_ft,
                         maintaining=False, confirmed_talisman=False):
    """Preview one uncontested check. Caller confirms grip, arcane access and concentration."""
    artifact = core['inventory']['specificCursedItemsById']['sphere-of-annihilation']
    rule = artifact['control']
    if type(die) is not int or not 1 <= die <= 20 or type(character_level) is not int or character_level < 1 \
            or type(intelligence_modifier) is not int:
        raise ValueError('Provide a d20 roll, positive character level, and Intelligence modifier')
    reach = rule['acquisitionRangeFt'] + (rule['maintenanceRangeFtPerCharacterLevel'] * character_level if maintaining else 0)
    if type(distance_ft) not in (int, float) or not 0 <= distance_ft <= reach:
        raise ValueError('Sphere is outside control range')
    cadence = rule['maintenance']
    if confirmed_talisman:
        talisman = core['inventory']['itemsById'][artifact['talismanItemId']]['sphereControlProfile']
        factor = talisman['controlCheckMultiplierByTerm']
        level_term = character_level * factor['characterLevel']
        int_term = intelligence_modifier * factor['intelligenceBonus'] if intelligence_modifier > 0 else intelligence_modifier
        cadence = talisman['maintenanceAfterControl']
    else:
        level_term, int_term = character_level, intelligence_modifier
    result = die + level_term + int_term
    margin = result - rule['dc']
    return dict(total=result, success=margin >= 0, action=rule['action'], rangeFt=reach,
                speedFt=rule['speedFt'] + rule['speedAddFt'] * (margin // rule['speedPerMargin']) if margin >= 0 else 0,
                failedCheckSlideFt=rule['failedCheckSlideFt'] if margin < 0 else 0,
                maintenance=dict(cadence) if margin >= 0 else None)
