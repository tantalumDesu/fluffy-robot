"""Vocabulary-batch items: the ops the sheet consumes beyond plain modifiers.

The generic grant vocabularies land here with their first consuming items:
sustenance and regeneration (the sustaining and pearly-white ioun stones), a
feat grant (the dark blue rhomboid), a caster-level bonus (the orange ioun
prism), spell absorption with the burn-out clock (the two lavender
ellipsoids), an immunity fold with web movement (the cloak of arachnida), a
language grant with wearer-race gates (the belt of dwarvenkind), and the
wearer-tradition gate (the robe of the archmagi). The vibrant purple prism
types on the shared store/expend machine (tools/spell_storing.py) the three
spell-storing rings ride — a machine, not a vocabulary row. Each typing is
guarded against the prose. Canon: WONDROUS ITEMS.txt.
"""

FILE = 'WONDROUS ITEMS.txt'


def link_vocab_items(items, lines, source):
    file = FILE
    text = lines(file)

    def typed(key, name, *phrases):
        line = next(i for i, row in enumerate(text, 1) if row.startswith(name + ':'))
        description = text[line - 1]
        for phrase in phrases:
            if phrase not in description and phrase not in _window(text, line):
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        item = items[key]
        return item, line

    def _window(rows, line, span=30):
        return '\n'.join(rows[line - 1:line - 1 + span])

    def grant(item, scope, modifier, requires_assignment=None, wearer_gate=None):
        row = dict(scope=scope, modifier=modifier)
        if requires_assignment:
            row['requiresAssignment'] = requires_assignment
        if wearer_gate:
            row['wearerGate'] = wearer_gate
        item.setdefault('itemGrants', []).append(row)
        return row

    def orbit(item, item_id):
        item.setdefault('orbitProfile', dict(maxDistanceFt=3, requiresActiveOrbit=True))
        for row in item.get('itemGrants', ()):
            row.setdefault('requiresAssignment', {})['iounOrbitConfirmed'] = True
            row['modifier']['id'] = f"{item_id}:{row['modifier'].get('statId', row['modifier']['operation'])}"

    # The ioun stones are table rows: their variantText and row anchor already
    # exist, so the guards pin the shared prose paragraphs and each row's own
    # effect text, and typing clears the recorded stay.
    stones_intro = next(i for i, row in enumerate(text, 1)
                        if row.startswith('Ioun Stones:'))
    for phrase in ('always float in the air and must be within 3 feet of their owner to be of '
                   'any use', 'takes up a circling orbit 1d3 feet from her head',
                   'she loses the benefits of the stone during that time',
                   'Ioun stones have AC 24, 10 hit points, and hardness 5'):
        if phrase not in text[stones_intro - 1]:
            raise ValueError(f'{file} changed: missing {phrase!r}')
    stone_tail = '\n'.join(text[stones_intro + 17:stones_intro + 22])
    for phrase in ('works like a ring of regeneration',
                   'It only cures damage taken while the character is using the stone',
                   'work like a rod of absorption, but absorbing a spell requires a readied '
                   'action', 'cannot be used to empower spells',
                   'must be placed by a spellcaster but can be used by anyone',
                   'After absorbing twenty spell levels, the stone burns out and turns to '
                   'dull gray, forever useless',
                   'After absorbing fifty spell levels, the stone burns out and turns dull '
                   'gray, forever useless'):
        if phrase not in stone_tail:
            raise ValueError(f'{file} changed: missing {phrase!r}')

    def ioun(key, variant, operation, fields):
        item = items[key]
        if item.get('variantText') != variant:
            raise ValueError(f'{key} source changed: variant {item.get("variantText")!r}')
        grant(item, 'possessed', dict(operation=operation,
                                      id=f'{key}:{operation}', **fields))
        orbit(item, key)
        item.pop('stayReason', None)
        item['resolution'] = 'supported-workflow'
        return item

    # --- sustenance: the clear and iridescent spindles ---
    ioun('magic:wondrous:ioun-stone-clear-spindle', 'Sustains creature without food or water',
         'sustenance', dict(noFoodOrWater=True))
    ioun('magic:wondrous:ioun-stone-iridescent-spindle', 'Sustains creature without air',
         'sustenance', dict(noAir=True))

    # --- regeneration: the pearly white spindle ---
    ioun('magic:wondrous:ioun-stone-pearly-white-spindle', 'Regenerate 1 point of damage per hour',
         'regeneration', dict(hitPointsPerHour=1, onlyDamageTakenWhileUsed=True,
                              like='a ring of regeneration'))

    # --- feat grant: the dark blue rhomboid ---
    ioun('magic:wondrous:ioun-stone-dark-blue-rhomboid', 'Alertness (as the feat)',
         'feat-grant', dict(featId='alertness'))

    # --- caster level bonus: the orange prism ---
    ioun('magic:wondrous:ioun-stone-orange', '+1 caster level',
         'caster-level-bonus', dict(amount=1))

    # --- spell absorption with the burn-out clock: the two ellipsoids ---
    for key, variant, max_level, burn_out, footnote in (
            ('magic:wondrous:ioun-stone-pale-lavender-ellipsoid',
             'Absorbs spells of 4th level or lower1', 4, 20, '1'),
            ('magic:wondrous:ioun-stone-lavender-and-green-ellipsoid',
             'Absorbs spells of 8th level or lower2', 8, 50, '2')):
        item = ioun(key, variant, 'spell-absorption',
                    dict(maxSpellLevel=max_level, burnOutAfterSpellLevels=burn_out,
                         requiresReadiedAction=True, cannotEmpower=True,
                         like='magic:rods:absorption',
                         burnOutNote=f'After absorbing {burn_out} spell levels, the stone '
                                     f'burns out and turns dull gray, forever useless '
                                     f'(footnote {footnote})'))
        item['absorptionProfile'] = dict(
            maxSpellLevel=max_level, burnOutAfterSpellLevels=burn_out,
            requiresReadiedAction=True, cannotEmpower=True)

    # --- the vibrant purple prism: the shared store/expend machine ---
    # The stone stores three levels "as a ring of spell storing"; the shared
    # paragraph pins the placement and use gates (placed by a spellcaster,
    # used by anyone — see ring of minor spell storing). The machine is
    # tools/spell_storing.py, not a vocabulary row.
    item = items['magic:wondrous:ioun-stone-vibrant-purple-prism']
    if item.get('variantText') != 'Stores three levels of spells, as a ring of spell storing':
        raise ValueError(f'{item["id"]} source changed: variant {item.get("variantText")!r}')
    item['orbitProfile'] = dict(maxDistanceFt=3, requiresActiveOrbit=True)
    item['spellStoringProfile'] = dict(
        capacityLevels=3, placedBySpellcaster=True, usedByAnyone=True,
        asItem='ring of spell storing (minor capacity)',
        casterLevel='the minimum level needed to cast that spell',
        activation='the stored spell\'s casting time, with a minimum of 1 standard action',
        componentless=True, noXpCost=True, noArcaneSpellFailure=True,
        storingRule='a spellcaster casts the spell into the stone — total stored levels '
                    '<= capacity; a scroll works too (as the minor ring)',
        metamagicStorage='levels modified by the metamagic feat',
        impartsStoredNames=True)
    item.pop('stayReason', None)
    item['resolution'] = 'supported-workflow'

    # --- cloak of arachnida ---
    item, line = typed('magic:wondrous:cloak-of-arachnida', 'Cloak of Arachnida',
                       'This black garment, embroidered with a weblike pattern in silk',
                       'gives the wearer the ability to climb as if a spider climb spell had '
                       'been placed upon her',
                       'immunity to entrapment by web spells or webs of any sort—she can '
                       'actually move in webs at half her normal speed',
                       'Once per day, the wearer of this cloak can cast web',
                       '+2 luck bonus on all Fortitude saves against poison from spiders')
    item['allowedSlotIds'] = ['shoulders']
    # The climb is continuous — "as if a spider climb spell had been placed
    # upon her" — so it rides the same climb-movement row the typed spell
    # emits, not an activation machine.
    grant(item, 'worn', dict(
        operation='climb-movement', climbSpeedFt=20, noClimbChecksOnTraversedSurfaces=True,
        upsideDownOk=True, handsFreeRequired=True, retainsDexBonusToAcWhileClimbing=True,
        noOpponentAttackBonusWhileClimbing=True, cannotRunWhileClimbing=True,
        asSpell='spider-climb', continuous='while worn',
        id='magic:wondrous:cloak-of-arachnida:spider-climb'))
    item['commandWordPowers'] = [dict(
        id='web', action='standard', dailyLimit=1, activation='command-word',
        payload=dict(kind='item-spell', spellId='web', casterLevel=6,
                     effectResolution='the caller applies the typed web effect at CL 6th in '
                                      'the chosen area'))]
    grant(item, 'worn', dict(
        operation='immunity', tags=['web-entrapment'], moveThroughWebsSpeedMultiple=0.5,
        note='she can actually move in webs at half her normal speed',
        id='magic:wondrous:cloak-of-arachnida:web-immunity'))
    grant(item, 'worn', dict(
        operation='modifier', statId='save:fort', amount=2, bonusType='luck',
        stacking='highest-same-type', requires={'saveAgainst': 'poison'},
        poisonSource='spiders',
        id='magic:wondrous:cloak-of-arachnida:spider-poison'))
    item['resolution'] = 'supported-workflow'

    # --- belt of dwarvenkind ---
    item, line = typed('magic:wondrous:belt-of-dwarvenkind', 'Belt of Dwarvenkind',
                       'a +4 competence bonus on Charisma checks and Charisma-based skill '
                       'checks as they relate to dealing with dwarves',
                       'a +2 competence bonus on similar checks when dealing with gnomes and '
                       'halflings',
                       'a –2 competence penalty on similar checks when dealing with anyone else',
                       'The wearer can understand, speak, and read Dwarven',
                       'If the wearer is not a dwarf, he gains 60-foot darkvision, dwarven '
                       'stonecunning, a +2 enhancement bonus to Constitution, and a +2 '
                       'resistance bonus on saves against poison, spells, or spell-like effects')
    item['allowedSlotIds'] = ['waist']
    grant(item, 'worn', dict(
        operation='language-grant', languageId='dwarven', literacy=True,
        id='magic:wondrous:belt-of-dwarvenkind:dwarven'))
    grant(item, 'worn', dict(
        operation='senses', darkvisionFt=60,
        id='magic:wondrous:belt-of-dwarvenkind:darkvision'),
        wearer_gate=dict(notRaceId='dwarf'))
    grant(item, 'worn', dict(
        operation='trait-grant', traitId='stonecunning',
        racialTrait='the dwarven stonecunning trait — a +2 racial bonus on Search checks to '
                    'notice unusual stonework, the 10-foot automatic-search allowance, '
                    'stonework traps as a rogue can, and the underground depth sense',
        id='magic:wondrous:belt-of-dwarvenkind:stonecunning'),
        wearer_gate=dict(notRaceId='dwarf'))
    grant(item, 'worn', dict(
        operation='modifier', statId='ability:con', amount=2, bonusType='enhancement',
        stacking='highest-same-type',
        id='magic:wondrous:belt-of-dwarvenkind:ability:con'),
        wearer_gate=dict(notRaceId='dwarf'))
    for tag in ('poison', 'spell', 'spell-like-ability'):
        grant(item, 'worn', dict(
            operation='modifier', statId='save', amount=2, bonusType='resistance',
            stacking='highest-same-type', requires={'saveAgainst': tag},
            id=f'magic:wondrous:belt-of-dwarvenkind:save:{tag}'),
            wearer_gate=dict(notRaceId='dwarf'))
    item['charismaInteractionProfile'] = dict(
        bonusType='competence', appliesTo='Charisma checks and Charisma-based skill checks',
        table=[dict(dealWith='dwarves', amount=4), dict(dealWith='gnomes', amount=2),
               dict(dealWith='halflings', amount=2), dict(dealWith='anyone else', amount=-2)],
        adjudication='the caller names the people being dealt with; the table never applies '
                     'itself')
    item['resolution'] = 'supported-workflow'

    # --- robe of the archmagi ---
    item, line = typed('magic:wondrous:robe-of-the-archmagi', 'Robe of the Archmagi',
                       'This normal-appearing garment can be white (01–45 on d%, good '
                       'alignment), gray (46–75, neither good nor evil alignment), or black '
                       '(76–100, evil alignment)',
                       'Its wearer, if an arcane spellcaster, gains the following powers',
                       '+5 armor bonus to AC', 'Spell resistance 18',
                       '+4 resistance bonus on all saving throws',
                       '+2 enhancement bonus on caster level checks made to overcome spell '
                       'resistance',
                       'gains three negative levels',
                       'cannot be overcome in any way (including restoration spells)')
    item['allowedSlotIds'] = ['body']
    item['varietyTable'] = [
        dict(variety='white', rollFrom=1, rollThrough=45, alignment='good'),
        dict(variety='gray', rollFrom=46, rollThrough=75, alignment='neither good nor evil'),
        dict(variety='black', rollFrom=76, rollThrough=100, alignment='evil')]
    wearer_gate = dict(casterTradition='arcane')
    grant(item, 'worn', dict(
        operation='modifier', statId='ac', amount=5, bonusType='armor',
        stacking='highest-same-type', id='magic:wondrous:robe-of-the-archmagi:ac'),
        wearer_gate=wearer_gate)
    grant(item, 'worn', dict(
        operation='spell-resistance', amount=18,
        id='magic:wondrous:robe-of-the-archmagi:sr'),
        wearer_gate=wearer_gate)
    for key in ('fort', 'ref', 'will'):
        grant(item, 'worn', dict(
            operation='modifier', statId=f'save:{key}', amount=4, bonusType='resistance',
            stacking='highest-same-type',
            id=f'magic:wondrous:robe-of-the-archmagi:save:{key}'),
            wearer_gate=wearer_gate)
    grant(item, 'worn', dict(
        operation='modifier', statId='caster-level-check-vs-sr', amount=2, bonusType='enhancement',
        stacking='highest-same-type',
        id='magic:wondrous:robe-of-the-archmagi:cl-vs-sr'),
        wearer_gate=wearer_gate)
    item['misalignedWearerProfile'] = dict(
        negativeLevelsByCase=[
            dict(robeVariety='white', wearerAlignment='evil', levels=3),
            dict(robeVariety='black', wearerAlignment='good', levels=3),
            dict(robeVariety='gray', wearerAlignment='evil', levels=2),
            dict(robeVariety='gray', wearerAlignment='good', levels=2),
            dict(robeVariety='white', wearerAlignment='neutral', levels=2),
            dict(robeVariety='black', wearerAlignment='neutral', levels=2)],
        neverResultsInLostLevels=True, remainWhileWorn=True,
        cannotBeOvercome='including restoration spells')
    item['resolution'] = 'supported-workflow'

    # --- the five golem manuals ---
    manual_intro = next(i for i, row in enumerate(text, 1)
                        if row.startswith('Golem Manual:'))
    window = _window(text, manual_intro)
    for phrase in ('grant a +5 competence bonus on skill checks made to craft the golem\'s body',
                   'effectively grants the builder use of the Craft Construct feat during the '
                   'construction of the golem',
                   'grants the character an increase to her caster level for the purpose of '
                   'crafting a golem',
                   'does not cost the creator any XP',
                   'require a spell trigger activation and can be activated only to assist in '
                   'the construction of a golem',
                   'the writing in the manual fades and the book is consumed in flames',
                   'When the book\'s ashes are sprinkled upon the golem, it becomes fully '
                   'animated'):
        if phrase not in window:
            raise ValueError(f'Golem Manual source changed: missing {phrase!r}')
    manuals = {
        'magic:wondrous:golem-manual-clay': dict(
            golem='clay', spells=['animate objects', 'bless', 'commune', 'resurrection'],
            casterLevelBonus=2, suppliesXp=1540, priceText='12,000 gp', costGp=2150,
            costXp=1712, creatorCasterLevel=11),
        'magic:wondrous:golem-manual-flesh': dict(
            golem='flesh', spells=['animate dead', 'bull\'s strength', 'geas/quest',
                                   'limited wish'],
            casterLevelBonus=1, suppliesXp=780, priceText='8,000 gp', costGp=2050,
            costXp=944, creatorCasterLevel=8),
        'magic:wondrous:golem-manual-iron': dict(
            golem='iron', spells=['cloudkill', 'geas/quest', 'limited wish',
                                  'polymorph any object'],
            casterLevelBonus=4, suppliesXp=5600, priceText='35,000 gp', costGp=3500,
            costXp=5880, creatorCasterLevel=16),
        'magic:wondrous:golem-manual-stone': dict(
            golem='stone', spells=['geas/quest', 'limited wish', 'polymorph any object', 'slow'],
            casterLevelBonus=3, suppliesXp=3400, priceText='22,000 gp', costGp=2500,
            costXp=3600, creatorCasterLevel=14),
        'magic:wondrous:golem-manual-greater-stone': dict(
            golem='greater stone',
            spells=['geas/quest', 'limited wish', 'polymorph any object', 'slow'],
            casterLevelBonus=3, suppliesXp=7640, priceText='44,000 gp', costGp=2900,
            costXp=7872, creatorCasterLevel=16),
    }
    for key, facts in manuals.items():
        heading = ('Stone Golem Manual, Greater:' if 'greater' in key
                   else f'{facts["golem"].capitalize()} Golem Manual:')
        line = next(i for i, row in enumerate(text, 1) if row.startswith(heading))
        prose = text[line - 1]
        spells_sentence = 'The book contains ' + ', '.join(
            parts for parts in _manual_spells(facts['spells']))
        if spells_sentence not in prose:
            raise ValueError(f'{key} source changed: missing {spells_sentence!r}')
        item = items[key]
        item['craftingContext'] = dict(
            golem=facts['golem'],
            craftCheckBonus=dict(amount=5, bonusType='competence',
                                 appliesTo='skill checks made to craft the golem\'s body'),
            grantsPrerequisiteSpells=True,
            grantsCraftConstructFeat='effectively — during the construction of the golem',
            casterLevelBonus=dict(amount=facts['casterLevelBonus'],
                                  appliesTo='for the purpose of crafting a '
                                            f'{facts["golem"]} golem'),
            suppliesXp=dict(amount=facts['suppliesXp'],
                            note='the requisite XP are "contained" in the book and '
                                 '"expended" by the book during the creation process'),
            costGp=facts['costGp'], costXp=facts['costXp'], priceText=facts['priceText'],
            creatorCasterLevel=facts['creatorCasterLevel'],
            spellTriggerOnly='the contained spells require a spell trigger activation and '
                             'can be activated only to assist in the construction of a golem',
            completion=dict(consumed=True,
                            ashes='when the book\'s ashes are sprinkled upon the golem, it '
                                  'becomes fully animated'),
            workDays='not stated in the manual prose — the caller confirms the construction '
                     'schedule')
        item['containedSpells'] = facts['spells']
        item.pop('stayReason', None)
        item['resolution'] = 'supported-workflow'


def _manual_spells(spells):
    """'The book contains a, b, and c.' with the source's own commas."""
    if len(spells) == 1:
        return [spells[0]]
    return [', '.join(spells[:-1]), 'and ' + spells[-1]]
