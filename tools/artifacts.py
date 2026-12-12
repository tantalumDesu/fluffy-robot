"""Artifact definitions: the ten minor and five major artifacts.

The records parse from the user-supplied INTELLIGENT & ARTIFACTS source at
bake time (the file is deliberately not committed — the owner supplies it);
prose guards are verbatim, tables and power lists are stored verbatim from
the source with anchors. The sphere of annihilation and the talisman of the
sphere already have typed machines — their records point at those items
rather than minting duplicates. Canon: INTELLIGENT & ARTIFACTS.txt.
"""
import re

FILE = 'INTELLIGENT & ARTIFACTS.txt'
BLOCK_WINDOW = 26
AURA = re.compile(r'^Strong (?P<schools>[^;]+); CL (?P<cl>\d+)th\.?(?:; ?Weight (?P<weight>\d+) lb\.)?$')


def catalog(lines, source):
    text = lines(FILE)

    def line_of(prefix):
        return next(i for i, line in enumerate(text, 1) if line.startswith(prefix))

    def verify(start, *phrases):
        window = text[start - 1:start - 1 + BLOCK_WINDOW]
        for phrase in phrases:
            if not any(phrase in candidate for candidate in window):
                raise ValueError(f'{FILE} changed: missing {phrase!r}')

    def aura_of(start):
        line_no = next(i for i in range(start - 1, start - 1 + BLOCK_WINDOW)
                       if text[i].startswith('Strong '))
        match = AURA.match(text[line_no].strip())
        if not match:
            raise ValueError(f'{FILE} changed: unmatched aura line {text[line_no]!r}')
        schools = match.group('schools')
        parsed = dict(strength='strong', casterLevel=int(match.group('cl')),
                      schools=['all'] if schools == '(all schools)'
                      else [re.sub(r'^and ', '', school.strip())
                            for school in schools.split(',')])
        if match.group('weight'):
            parsed['weightLb'] = int(match.group('weight'))
        return dict(**parsed, source=source(FILE, line=line_no + 1))

    records = {}

    # --- minor artifacts ---
    start = line_of('Book of Infinite Spells:')
    verify(start,
           'This work bestows upon any character of any class the ability to use the spells within its pages.',
           'any character not already able to use spells gains one negative level for as long as the '
           'book is in her possession or while she uses its power',
           'Once a page is turned, it can never be flipped back—paging through a book of infinite '
           'spells is a one-way trip.',
           'Once per day the owner of the book can cast the spell to which the book is opened.')
    turn_header = line_of('Condition\tChance of')
    turn_rows = []
    for i, line in enumerate(text[turn_header:], turn_header + 1):
        if not line.strip():
            break
        if '\t' not in line:
            continue  # the wrapped 'Chance of / Page Turning' header cell
        condition, percent = (cell.strip() for cell in line.split('\t'))
        turn_rows.append(dict(condition=condition, percent=int(percent.rstrip('%')),
                              source=source(FILE, line=i)))
    if [row['percent'] for row in turn_rows] != [10, 20, 25, 30]:
        raise ValueError(f'{FILE} changed: page-turn chances {turn_rows!r}')
    records['book-of-infinite-spells'] = dict(
        id='book-of-infinite-spells', name='Book of Infinite Spells', tier='minor',
        source=source(FILE, line=start), itemId='artifact:book-of-infinite-spells',
        resolution='reference-only', profile=dict(
            negativeLevel=dict(gainsFor='characters not already able to use spells',
                               whileCondition='the book is in her possession or while she uses '
                                              'its power',
                               source=source(FILE, line=start)),
            pages=dict(dice='1d8+22', pageNature=dict(rollArcaneThrough=50, otherwise='divine'),
                       spellDeterminedBy='the tables for determining major scroll spells',
                       paging='one-way — a turned page can never be flipped back',
                       reopensToSamePage=True, vanishesWhenLastPageTurned=True,
                       source=source(FILE, line=start + 4)),
            use=dict(castsPerDay=1, castsPerDayIfOnClassSpellList=4,
                     bookNeedNotBeOnPerson=True,
                     pagesCannotBeRippedOutWithoutDestroyingTheBook=True,
                     cannotBeCastAsScrollSpells=True, cannotBeCopiedIntoASpellbook=True,
                     source=source(FILE, line=start + 6)),
            scrollEquivalence='Treat each spell use as if a scroll were being employed, for '
                              'purposes of determining casting time, spell failure, and so on.',
            pageTurnChanceByCondition=turn_rows))
    records['book-of-infinite-spells']['aura'] = aura_of(start)

    start = line_of('Deck of Many Things:')
    verify(start,
           'As soon as one of these cards is drawn from the pack, its magic is bestowed upon the '
           'person who drew it, for better or worse.',
           'must announce how many cards she will draw before she begins',
           'Cards must be drawn within 1 hour of each other, and a character can never again draw '
           'from this deck any more cards than she has announced.',
           'Each time a card is taken from the deck, it is replaced (making it possible to draw the '
           'same card twice) unless the draw is the jester or the fool, in which case the card is '
           'discarded from the pack.',
           'A deck of many things contains 22 cards.')
    card_header = line_of('Plaque\tTarot Card')
    cards = {}
    for i, line in enumerate(text[card_header:], card_header + 1):
        if '\t' not in line:
            break
        plaque, tarot, playing, summary = [cell.strip() for cell in line.split('\t')]
        cards[plaque] = dict(plaque=plaque, tarotCard=tarot, playingCard=playing, summary=summary,
                             discardedWhenDrawn=plaque in ('Fool', 'Jester'),
                             source=source(FILE, line=i))
    if len(cards) != 22:
        raise ValueError(f'{FILE} changed: expected the 22-card deck, got {len(cards)}')
    effects = {}
    for plaque in cards:
        candidates = (f'{plaque}:', f'{plaque.removeprefix("The ")}:')
        effect_line = next(i for i, line in enumerate(text, 1)
                           if any(line.startswith(candidate) for candidate in candidates))
        effects[plaque] = dict(text=text[effect_line - 1], source=source(FILE, line=effect_line))
    jester = line_of('The character with a deck of many things who wishes to draw a card')
    verify(jester, 'Exception: If the jester is drawn, the possessor of the deck may elect to '
                   'draw two additional cards.')
    records['deck-of-many-things'] = dict(
        id='deck-of-many-things', name='Deck of Many Things', tier='minor',
        source=source(FILE, line=start), itemId='artifact:deck-of-many-things',
        resolution='reference-only', profile=dict(
            deckSize=22,
            draw=dict(announceCountBeforeDrawing=True, drawsWithinHours=1,
                      neverMoreThanAnnounced=True,
                      cardsFlipOutOnTheirOwnIfNotWillinglyDrawn=True,
                      jesterElection='the possessor may elect to draw two additional cards',
                      jesterElectionSource=source(FILE, line=jester),
                      source=source(FILE, line=start + 2)),
            replacement=dict(cardsAreReplacedExcept='the fool and the jester, which are discarded',
                             source=source(FILE, line=start + 5)),
            cardsById=cards, effectsByCardId=effects))
    records['deck-of-many-things']['aura'] = aura_of(line_of('Strong (all schools); CL 20th.'))

    start = line_of('Hammer of Thunderbolts:')
    verify(start,
           'This +3 Large returning warhammer deals 4d6 points of damage on any hit.',
           'if the wielder wears a belt of giant Strength and gauntlets of ogre power and he knows '
           'that the hammer is a hammer of thunderbolts',
           'It gains a total +5 enhancement bonus, allows all belt and gauntlet bonuses to stack '
           '(only when using this weapon), and strikes dead any giant upon whom it scores a hit '
           '(Fortitude DC 20 negates the death effect but not the damage).')
    hurled = line_of('When hurled, on a successful attack the hammer emits a great noise')
    verify(hurled,
           'causing all creatures within 90 feet to be stunned for 1 round (Fortitude DC 15 negates)',
           'The hammer\'s range increment is 30 feet.')
    records['hammer-of-thunderbolts'] = dict(
        id='hammer-of-thunderbolts', name='Hammer of Thunderbolts', tier='minor',
        source=source(FILE, line=start), itemId='artifact:hammer-of-thunderbolts',
        resolution='reference-only', profile=dict(
            weapon=dict(base='+3 Large returning warhammer', damageOnAnyHit='4d6',
                        returning=True, rangeIncrementFt=30, source=source(FILE, line=start)),
            fullEffect=dict(requires=['wearing a belt of giant Strength',
                                      'wearing gauntlets of ogre power',
                                      'knowing the hammer is a hammer of thunderbolts '
                                      '(not just a +3 warhammer)'],
                            totalEnhancementBonus=5,
                            beltAndGauntletBonusesStack='only when using this weapon',
                            giantHit=dict(effect='death', save='Fortitude', dc=20,
                                          negates='the death effect but not the damage'),
                            source=source(FILE, line=start)),
            hurled=dict(thunderclapStuns=dict(radiusFt=90, duration='1 round', save='Fortitude',
                                              dc=15, on='a successful attack'),
                        source=source(FILE, line=hurled))))
    records['hammer-of-thunderbolts']['aura'] = aura_of(start)

    start = line_of('Philosopher\'s Stone:')
    verify(start,
           'If the stone is broken open (break DC 20), a cavity is revealed at the stone\'s heart.',
           'A single philosopher\'s stone can turn from up to 5,000 pounds of iron into silver, or '
           'up to 1,000 pounds of lead into gold.',
           'the quicksilver becomes unstable once the stone is opened and loses its potency within '
           '24 hours')
    oil = line_of('The quicksilver found in the center of the stone may also be put to another use.')
    verify(oil,
           'it creates a special oil of life that acts as a true resurrection spell for any dead '
           'body it is sprinkled upon')
    records['philosophers-stone'] = dict(
        id='philosophers-stone', name='Philosopher\'s Stone', tier='minor',
        source=source(FILE, line=start), itemId='artifact:philosophers-stone',
        resolution='reference-only', profile=dict(
            appearance='an ordinary, sooty piece of blackish rock',
            open=dict(breakDc=20, reveals='a cavity lined with a magical type of quicksilver',
                      transmutor='any arcane spellcaster',
                      ironToSilverPounds=5000, leadToGoldPounds=1000,
                      potencyWindowHours=24, source=source(FILE, line=start)),
            oilOfLife=dict(mixesWith='any cure potion while the substance is still potent',
                           actsAs='a true resurrection spell for any dead body it is sprinkled upon',
                           source=source(FILE, line=oil))))
    records['philosophers-stone']['aura'] = aura_of(start)

    sphere_heading = line_of('Sphere of Annihilation:')
    verify(sphere_heading,
           'Any matter that comes in contact with a sphere is instantly sucked into the void, gone, '
           'and utterly destroyed. Only the direct intervention of a deity can restore an '
           'annihilated character.',
           'A control check is 1d20 + character level + character Int modifier.',
           'See also talisman of the sphere (below).')
    control_line = line_of('A sphere of annihilation is static')
    gate_line = line_of('Should a gate spell be cast upon a sphere of annihilation')
    records['sphere-of-annihilation'] = dict(
        id='sphere-of-annihilation', name='Sphere of Annihilation', tier='minor',
        source=source(FILE, line=sphere_heading),
        itemId='magic:cursed:sphere-of-annihilation', resolution='supported-workflow',
        profile=dict(
            machine='tools/sphere_annihilation.py',
            preview='tools/specific_cursed_items.py sphere_control_check',
            geometry=dict(diameterFt=2, appearance='a globe of absolute blackness',
                          nature='a hole in the continuity of the multiverse',
                          restoration='only the direct intervention of a deity',
                          source=source(FILE, line=sphere_heading)),
            control=dict(dice='1d20', termIds=['characterLevel', 'intelligenceModifier'], dc=30,
                         action='move', movementAction='free', establishmentRangeFt=40,
                         maintenance='each round (all DC 30)',
                         controlledRange='40 feet + 10 feet per character level',
                         speed='10 feet + 5 feet for every 5 points the check exceeded 30',
                         failedCheckSlideFt=10,
                         contest='opposed — if none are successful, the sphere slips toward the '
                                 'one who rolled lowest',
                         source=source(FILE, line=control_line)),
            interactions=dict(gate=dict(chanceDestroyPercent=50, chanceNothingPercent=35,
                                        chanceGapPercent=15, gapRadiusFt=180),
                              rodOfCancellation=dict(result='they negate each other in a '
                                                              'tremendous explosion',
                                                     radiusFt=60, damage='2d6x10'),
                              noEffect=['dispel magic', 'mage\'s disjunction'],
                              seeAlso='talisman of the sphere',
                              source=source(FILE, line=gate_line))))
    records['sphere-of-annihilation']['aura'] = aura_of(sphere_heading)

    staff_start = line_of('Staff of the Magi:')
    verify(staff_start,
           'A long wooden staff, shod in iron and inscribed with sigils and runes of all types')
    sr_line = line_of('A staff of the magi gives the wielder spell resistance 23.')
    verify(sr_line,
           'If the staff absorbs enough spell levels to exceed its limit of 50 charges, it explodes '
           'as if a retributive strike had been performed',
           'The wielder has no idea how many spell levels are cast at her')
    strike = line_of('Retributive Strike: A staff of the magi can be broken for a retributive strike.')
    verify(strike,
           'All within 10 feet of the broken staff take hit points of damage equal to 8 times the '
           'number of charges in the staff, those between 11 feet and 20 feet away take points '
           'equal to 6 times the number of charges, and those 21 feet to 30 feet distant take 4 '
           'times the number of charges.',
           'A DC 17 Reflex save reduces damage by half.',
           'The character breaking the staff has a 50% chance (01–50 on d%) of traveling to another '
           'plane of existence, but if she does not (51–100), the explosive release of spell energy '
           'destroys her.')

    def power_list(intro_prefix):
        # The first intro sentence tails the heading paragraph, not its own line.
        intro = next(i for i, line in enumerate(text, 1) if intro_prefix in line)
        powers = []
        for i, line in enumerate(text[intro:], intro + 1):
            if not line.strip():
                if powers:
                    break  # the list ended
                continue  # the intro paragraph's trailing blank
            if line.startswith('    '):
                powers.append(dict(power=line.strip(), source=source(FILE, line=i)))
        return powers

    records['staff-of-the-magi'] = dict(
        id='staff-of-the-magi', name='Staff of the Magi', tier='minor',
        source=source(FILE, line=staff_start), itemId='artifact:staff-of-the-magi',
        resolution='reference-only', profile=dict(
            spellResistance=23, source=source(FILE, line=sr_line),
            powersByChargeCost={'0': power_list('The following powers do not use charges:'),
                                '1': power_list('The following powers drain 1 charge per usage:'),
                                '2': power_list('These powers drain 2 charges per usage:')},
            absorption=dict(requires='the wielder willingly lowers her spell resistance',
                            converts='spell levels into charges (not spell energy usable by the '
                                     'spellcaster, unlike a rod of absorption)',
                            chargeLimit=50,
                            overflow='explodes as if a retributive strike had been performed',
                            wielderNotToldSpellLevelsAbsorbed=True,
                            source=source(FILE, line=sr_line)),
            retributiveStrike=dict(declaredByTheWielder=True, spreadFt=30,
                                   damageByDistance=[dict(withinFt=10, multiplier=8),
                                                     dict(withinFt=20, multiplier=6),
                                                     dict(withinFt=30, multiplier=4)],
                                   save=dict(kind='Reflex', dc=17, reduces='half'),
                                   breaker=dict(percentOtherPlane=50,
                                                otherwise='the explosive release of spell energy '
                                                          'destroys her'),
                                   alsoCapable='the staff of power',
                                   source=source(FILE, line=strike))))
    records['staff-of-the-magi']['aura'] = aura_of(line_of('Strong (all schools); CL 20th;Weight 5 lb.'))

    start = line_of('Talisman of Pure Good:')
    verify(start,
           'A good (LG, NG, CG) divine spellcaster who possesses this item can cause a flaming '
           'crack to open at the feet of an evil (LE, NE, CE) divine spellcaster who is up to 100 '
           'feet away.',
           'if he is not exceptionally pure in thought and deed the evil character gains a DC 19 '
           'Reflex saving throw to leap away from the crack',
           'A talisman of pure good has 6 charges.',
           'If a neutral (LN, N, CN) divine spellcaster touches one of these stones, he takes 6d6 '
           'points of damage. If an evil divine spellcaster touches one, he takes 8d6 points of '
           'damage.')
    records['talisman-of-pure-good'] = dict(
        id='talisman-of-pure-good', name='Talisman of Pure Good', tier='minor',
        source=source(FILE, line=start), itemId='artifact:talisman-of-pure-good',
        resolution='reference-only', profile=dict(
            wielder=dict(mustBe='a good (LG, NG, CG) divine spellcaster',
                         purity='if he is not exceptionally pure in thought and deed the victim '
                                'gains its saving throw'),
            attack=dict(target='an evil (LE, NE, CE) divine spellcaster up to 100 feet away',
                        effect='a flaming crack opens at the victim\'s feet; she is swallowed up '
                               'forever and sent hurtling to the center of the earth',
                        victimsSave=dict(kind='Reflex', dc=19,
                                         grantedWhen='the wielder is not exceptionally pure',
                                         effect='leap away from the crack'),
                        requires='the target standing on solid ground',
                        charges=6, source=source(FILE, line=start)),
            touchByOtherDivineSpellcasters=dict(neutral='6d6 points of damage',
                                                evil='8d6 points of damage',
                                                allOtherCharacters='unaffected',
                                                source=source(FILE, line=start + 2))))
    records['talisman-of-pure-good']['aura'] = aura_of(start)

    start = line_of('Talisman of the Sphere:')
    verify(start,
           'This small adamantine loop and handle are useless to those unable to cast arcane spells.',
           'Characters who cannot cast arcane spells take 5d6 points of damage merely from picking '
           'up and holding a talisman of this sort.',
           'a talisman of the sphere doubles the character\'s modifier on his control check '
           '(doubling both his Intelligence bonus and his character level for this purpose).',
           'If the wielder of a talisman establishes control, he need check for maintaining control '
           'only every other round thereafter.',
           'the talisman\'s power of control can be suppressed or canceled.')
    records['talisman-of-the-sphere'] = dict(
        id='talisman-of-the-sphere', name='Talisman of the Sphere', tier='minor',
        source=source(FILE, line=start),
        itemId='magic:wondrous:talisman-of-the-sphere', resolution='supported-workflow',
        profile=dict(
            machine='tools/specific_cursed_items.py sphere_control_check (confirmed_talisman)',
            typedProfile='itemsById magic:wondrous:talisman-of-the-sphere sphereControlProfile',
            material='adamantine loop and handle',
            nonArcaneWielder=dict(useless=True, pickupAndHoldingDamage='5d6',
                                  source=source(FILE, line=start)),
            sphereControl=dict(doubles='the character\'s modifier on his control check — both the '
                                       'Intelligence bonus and the character level',
                               maintenance='check only every other round after control is '
                                           'established',
                               failureToEstablish='the sphere moves toward him',
                               canBeSuppressedOrCancelled=True,
                               source=source(FILE, line=start + 2))))
    records['talisman-of-the-sphere']['aura'] = aura_of(start)

    start = line_of('Talisman of Reluctant Wishes:')
    verify(start,
           'A talisman of this sort appears the same as a stone of controlling earth elementals.',
           'Whenever a character touches a talisman of reluctant wishes, he must make a DC 15 '
           'Charisma check.',
           'If he fails, the device acts as a stone of weight.',
           'If he rolls a natural 20, the character finds it impossible to be rid of the talisman '
           'for as many months as he has points of Charisma.',
           'a talisman of reluctant wishes disappears when its time period expires, leaving behind '
           'a 10,000 gp diamond in its stead.')
    records['talisman-of-reluctant-wishes'] = dict(
        id='talisman-of-reluctant-wishes', name='Talisman of Reluctant Wishes', tier='minor',
        source=source(FILE, line=start), itemId='artifact:talisman-of-reluctant-wishes',
        resolution='reference-only', profile=dict(
            masqueradesAs=dict(itemId='magic:wondrous:stone-of-controlling-earth-elementals',
                               note='appears the same as a stone of controlling earth elementals'),
            relatedItems=['magic:wondrous:stone-of-controlling-earth-elementals',
                          'magic:cursed:stone-of-weight-loadstone'],
            touch=dict(check=dict(kind='Charisma', dc=15), source=source(FILE, line=start)),
            failedCheck=dict(actsAs='a stone of weight (the loadstone)',
                             discardingOrDestroying='5d6 points of damage and the talisman '
                                                    'disappears',
                             source=source(FILE, line=start + 2)),
            succeededCheck=dict(stays='for 5d6 hours, or until a wish is made with it, whichever '
                                      'comes first', then='disappears',
                                source=source(FILE, line=start + 4)),
            natural20=dict(cannotBeRidOfFor='as many months as he has points of Charisma',
                           wishes='one wish for every 6 points of the character\'s Charisma',
                           trapWarning=dict(withinFt=20, of='a mechanical or magic trap',
                                            onlyWhenHeld='if the talisman is not held, its '
                                                         'warning heat and pulses are of no avail'),
                           source=source(FILE, line=start + 6)),
            expiration=dict(leavesBehind='a 10,000 gp diamond',
                            source=source(FILE, line=start + 8))))
    records['talisman-of-reluctant-wishes']['aura'] = aura_of(start)

    start = line_of('Talisman of Ultimate Evil:')
    verify(start,
           'An evil (LE, NE, CE) divine spellcaster who possesses this item can cause a flaming '
           'crack to open at the feet of a good (LG, NG, CG) divine spellcaster who is up to 100 '
           'feet away.',
           'if she is not exceptionally foul and perverse in the sights of her evil deity the good '
           'character gains a DC 19 Reflex save to leap away from the crack',
           'A talisman of ultimate evil has 6 charges.',
           'If a good divine spellcaster touches one, she takes 8d6 points of damage.')
    records['talisman-of-ultimate-evil'] = dict(
        id='talisman-of-ultimate-evil', name='Talisman of Ultimate Evil', tier='minor',
        source=source(FILE, line=start), itemId='artifact:talisman-of-ultimate-evil',
        resolution='reference-only', profile=dict(
            wielder=dict(mustBe='an evil (LE, NE, CE) divine spellcaster',
                         purity='if she is not exceptionally foul and perverse in the sights of '
                                'her evil deity the victim gains its saving throw'),
            attack=dict(target='a good (LG, NG, CG) divine spellcaster up to 100 feet away',
                        effect='a flaming crack opens at the victim\'s feet; she is swallowed up '
                               'forever and sent hurtling to the center of the earth',
                        victimsSave=dict(kind='Reflex', dc=19,
                                         grantedWhen='the wielder is not exceptionally foul and '
                                                     'perverse',
                                         effect='leap away from the crack'),
                        requires='the target standing on solid ground',
                        charges=6, source=source(FILE, line=start)),
            touchByOtherDivineSpellcasters=dict(neutral='6d6 points of damage',
                                                good='8d6 points of damage',
                                                allOtherCharacters='unaffected',
                                                source=source(FILE, line=start + 2))))
    records['talisman-of-ultimate-evil']['aura'] = aura_of(start)

    # --- major artifacts ---
    start = line_of('The Moaning Diamond:')
    verify(start,
           'The Moaning Diamond appears to be an uncut diamond the size of a human fist.',
           'The wielder of the stone can, three times per day, call upon it to reshape earth and '
           'stone as if by the spell stone shape, affecting 5,000 cubic feet of material.',
           'The Moaning Diamond can summon an elder earth elemental with maximum hit points that '
           'serves the caster until it is slain.',
           'Only one such elemental can be summoned at a time; if it is slain, a new creature '
           'cannot be summoned for 24 hours.')
    records['moaning-diamond'] = dict(
        id='moaning-diamond', name='The Moaning Diamond', tier='major',
        source=source(FILE, line=start), itemId='artifact:moaning-diamond',
        resolution='reference-only', aura=None, profile=dict(
            appearance='an uncut diamond the size of a human fist, moaning balefully as if in '
                       'pain at all times', notEvil=True,
            stoneShape=dict(timesPerDay=3, affects='5,000 cubic feet of earth and stone',
                            source=source(FILE, line=start)),
            summon=dict(creature='elder earth elemental', maximumHitPoints=True,
                        servesUntil='it is slain', oneAtATime=True,
                        refractoryHoursAfterSlain=24, callerAdjudicatedCreature=True,
                        source=source(FILE, line=start))))

    start = line_of('The Orbs of Dragonkind:')
    verify(start,
           'The bearer of an Orb can dominate dragons of its particular variety within 500 feet '
           '(as dominate monster), the dragon being forced to make a DC 25 Will save to resist.',
           'Each Orb of Dragonkind bestows upon the wielder the AC and saving throw bonuses of the '
           'dragon within. These values replace whatever values the character would otherwise '
           'have, whether they are better or worse.',
           'A character possessing an Orb of Dragonkind is immune to the breath weapon—but only '
           'the breath weapon—of the dragon variety keyed to the Orb.',
           'The bearer of one of these Orbs earns the enmity forever of all dragonkind')
    powers_intro = line_of('Each Orb also has an individual power that can be invoked once per '
                           'round at 10th caster level.')
    orb_powers = {}
    for i, line in enumerate(text[powers_intro:], powers_intro + 1):
        if line.startswith('The Saint\'s Mace:'):
            break
        match = re.match(r'^    (\w+) Dragon Orb: (.+)$', line)
        if match:
            orb_powers[match.group(1).lower()] = dict(text=match.group(2),
                                                      source=source(FILE, line=i))
    if set(orb_powers) != {'black', 'blue', 'brass', 'bronze', 'copper', 'gold', 'green',
                           'red', 'silver', 'white'}:
        raise ValueError(f'{FILE} changed: expected the ten orb powers, got {sorted(orb_powers)}')
    records['orbs-of-dragonkind'] = dict(
        id='orbs-of-dragonkind', name='The Orbs of Dragonkind', tier='major',
        source=source(FILE, line=start), itemId='artifact:orbs-of-dragonkind',
        resolution='reference-only', aura=None, profile=dict(
            orbCount=10,
            keyedVarieties='one for each of the major ten different chromatic and metallic dragons',
            dominate=dict(withinFt=500, asSpell='dominate monster', keyedVarietyOnly=True,
                          save=dict(kind='Will', dc=25,
                                    note='spell resistance is not useful against this effect'),
                          source=source(FILE, line=start)),
            bestowal=dict(acAndSaveBonuses='of the dragon within — these values REPLACE the '
                                           'character\'s own, better or worse, and cannot be '
                                           'modified short of ridding the character of the Orb',
                          breathImmunity='of the keyed dragon variety — but only the breath weapon',
                          breathWeaponUse='3/day, the breath weapon of the dragon in the Orb',
                          source=source(FILE, line=start)),
            communication=dict(withOtherOrbPossessors='verbally and visually',
                               dragonSense='knows whether there are dragons within 10 miles at '
                                           'all times; keyed variety 100 miles; within 1 mile the '
                                           'exact location and age',
                               enmity='the bearer earns the enmity forever of all dragonkind, '
                                      'even if she later loses the item',
                               source=source(FILE, line=start + 2)),
            individualPowers=dict(oncePerRound=True, casterLevel=10, byOrb=orb_powers,
                                  goldOrb=dict(
                                      canCallUpon='any power possessed by one of the other Orbs — '
                                                  'including dominate and breath weapon abilities '
                                                  'but not AC, save bonuses, or breath weapon '
                                                  'immunity',
                                      individualPowerOncePerDay=True,
                                      dominateOtherPossessors=dict(within='1 mile',
                                                                   save=dict(kind='Will', dc=23))),
                                  source=source(FILE, line=powers_intro))))
    records['orbs-of-dragonkind']['aura'] = None

    start = line_of('The Saint\'s Mace:')
    verify(start,
           'The saint\'s mace has a +5 enhancement bonus and functions as a heavy mace with the '
           'holy, axiomatic, and disruption special abilities.',
           'The wielder can project searing light from the mace at will, at caster level 20th.')
    records['saints-mace'] = dict(
        id='saints-mace', name='The Saint\'s Mace', tier='major',
        source=source(FILE, line=start), itemId='artifact:saints-mace',
        resolution='reference-only', aura=None, profile=dict(
            weapon=dict(base='heavy mace', enhancementBonus=5,
                        specialAbilities=['holy', 'axiomatic', 'disruption'],
                        appearance='a simple, well-used cudgel',
                        source=source(FILE, line=start)),
            searingLight=dict(atWill=True, casterLevel=20, source=source(FILE, line=start))))

    start = line_of('The Shadowstaff:')
    verify(start,
           'The Shadowstaff makes the wielder slightly shadowy and incorporeal, granting him a +4 '
           'bonus to AC and Reflex saves (which stacks with any other bonuses).',
           'in bright light (such as that of the sun, but not a torch) or in absolute darkness, the '
           'wielder takes a –2 penalty on all attack rolls, saves, and checks.')
    shadow_powers = {}
    for i, line in enumerate(text[start:start + BLOCK_WINDOW], start + 1):
        match = re.match(r'^    (Summon Shadows|Summon Nightshade|Shadow Form|Shadow Bolt): (.+)$',
                         line)
        if match:
            shadow_powers[match.group(1)] = dict(text=match.group(2), source=source(FILE, line=i))
    if set(shadow_powers) != {'Summon Shadows', 'Summon Nightshade', 'Shadow Form', 'Shadow Bolt'}:
        raise ValueError(f'{FILE} changed: expected the four Shadowstaff powers')
    records['shadowstaff'] = dict(
        id='shadowstaff', name='The Shadowstaff', tier='major',
        source=source(FILE, line=start), itemId='artifact:shadowstaff',
        resolution='reference-only', aura=None, profile=dict(
            wielder=dict(shadowyAndIncorporeal=dict(acBonus=4, reflexSaveBonus=4,
                                                    stacks='with any other bonuses'),
                         penalty=dict(when=['bright light (such as that of the sun, but not a '
                                            'torch)', 'absolute darkness'],
                                      amount=-2, on='all attack rolls, saves, and checks'),
                         source=source(FILE, line=start)),
            powers=shadow_powers))
    records['shadowstaff']['aura'] = None

    start = line_of('The Shield of the Sun:')
    verify(start,
           'This +5 large shield, emblazoned with the symbol of the sun, allows the wielder to '
           'cast spells as if she were a 20th-level paladin with a Wisdom score of 20.',
           'The Shield of the Sun also grants spell resistance 15 to its wielder.',
           'It absorbs the first 10 points of damage from any energy attack (fire, cold, acid, '
           'electricity, or sonic).',
           'once per year the shield\'s owner must undertake a quest (no saving throw to avoid) at '
           'the behest of a lawful good deity.',
           'A character who is evil or chaotic (LE, NE, CE, CN, CG) gains four negative levels if '
           'she attempts to use this artifact.')
    records['shield-of-the-sun'] = dict(
        id='shield-of-the-sun', name='The Shield of the Sun', tier='major',
        source=source(FILE, line=start), itemId='artifact:shield-of-the-sun',
        resolution='reference-only', aura=None, profile=dict(
            shield=dict(base='+5 large shield', emblazonedWith='the symbol of the sun',
                        source=source(FILE, line=start)),
            spellcasting=dict(asIf='a 20th-level paladin with a Wisdom score of 20',
                              cumulative='with any existing spells per day, even for a paladin',
                              source=source(FILE, line=start)),
            resistances=dict(spellResistance=15,
                             energyAbsorption=dict(firstPoints=10,
                                                   of=['fire', 'cold', 'acid', 'electricity',
                                                       'sonic']),
                             source=source(FILE, line=start)),
            yearlyQuest=dict(required=True, noSavingThrow=True,
                             behestOf='a lawful good deity', source=source(FILE, line=start)),
            misalignedWielder=dict(gainsFourNegativeLevels=True,
                                   alignments=['LE', 'NE', 'CE', 'CN', 'CG'],
                                   neverActualLevelLoss=True, remainWhileInHand=True,
                                   cannotBeOvercome='including restoration spells',
                                   disappearWhen='the shield is stowed or leaves the wearer\'s '
                                                 'possession',
                                   source=source(FILE, line=start + 4))))
    records['shield-of-the-sun']['aura'] = None

    if len(records) != 15:
        raise ValueError(f'{FILE}: expected 15 artifacts, built {len(records)}')
    return records
