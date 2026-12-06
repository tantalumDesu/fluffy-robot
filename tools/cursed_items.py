"""The specific cursed items: masquerades, triggers, and typed penalties.

Canon: SPECIFIC CURSED ITEMS.txt. Detect magic yields a misleading aura and
identify has only a 1%-per-caster-level chance to reveal the curse — the
ledger machinery (tools/campaign_ledger.py, tools/loot_visibility.py) owns
that concealment, and this linker stamps each item's prose masquerade so a
grant can present the apparent name. The curseProfile carries the verbatim
activation trigger, effect, and removal facts; penalties the sheet consumes
ride itemGrants with the requires vocabulary the sheet already reads
(conditional saves by school, AC by attack kind). Conditional-activation
curses (defenselessness, fumbling, vermin, dancing, berserking) record their
trigger and the caller confirms the trigger event — the engine never guesses
when a curse engages. The consumable and don traps own transactions in
tools/cursed_traps.py; the sphere of annihilation's control checks own
tools/sphere_annihilation.py (the talisman of the sphere's existing profile
pairs with it).
"""
import re

PROSE = 'SPECIFIC CURSED ITEMS.txt'


def link_cursed_items(items, lines, source):
    """Type the thirty specific cursed items.

    Every item's curseProfile carries the activation trigger, the effect
    facts, and the removal rule verbatim; masquerades the prose names a
    specific item for ride the profile as masqueradeAs (the ledger presents
    that apparent name by default). Sheet-consumed penalties ride itemGrants.
    """
    def entry(name, span=6):
        prefix = name + ':'
        line, = (i for i, row in enumerate(lines(PROSE), 1) if row.startswith(prefix))
        return line, ' '.join(lines(PROSE)[line - 1:line + span])

    def typed(key, name, *phrases, span=6):
        item = items[key]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Item already typed: {key}')
        line, prose = entry(name, span=span)
        for phrase in phrases:
            if phrase not in prose:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        return item, line

    def curse(key, name, *phrases, masquerade=None, span=6, **profile):
        item, line = typed(key, name, *phrases, span=span)
        profile['masqueradeAs'] = masquerade
        profile['source'] = source(PROSE, line=line)
        item['curseProfile'] = profile
        item['resolution'] = 'supported-workflow'
        return item, line

    # --- amulet: saves against divination take a -10 penalty ---
    item, line = curse('magic:cursed:amulet-of-inescapable-location',
                       'Amulet of Inescapable Location',
                       'It appears, to magical analysis, to prevent location, scrying '
                       'or detection or influence by detect thoughts or telepathy',
                       'the amulet gives the wearer a –10 penalty on all saves against '
                       'divination spells',
                       masquerade='Amulet of proof against detection and location',
                       activation='worn',
                       removal='the curse rides the item; a remove curse is the general '
                               'curse remedy the corpus states elsewhere')
    item['allowedSlotIds'] = ['throat']
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='modifier', statId='save', amount=-10,
                                    requires={'saveAgainst': 'school:divination'},
                                    id='magic:cursed:amulet-of-inescapable-location:save')))

    # --- armor of arrow attraction: -15 AC against ranged attacks ---
    item, line = curse('magic:cursed:armor-of-arrow-attraction',
                       'Armor of Arrow Attraction',
                       'It works normally with regard to melee attacks but actually '
                       'serves to attract ranged weapons',
                       'The wearer takes a –15 penalty to AC against any attack by a '
                       'ranged weapon',
                       'does not reveal itself until the character is fired upon in earnest',
                       masquerade='Full plate +3',
                       activation='fired-upon-in-earnest',
                       masqueradeNote='magical analysis indicates a normal suit of +3 '
                                      'full plate; melee works normally')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='modifier', statId='ac', amount=-15,
                                    requires={'attackKind': 'ranged'},
                                    id='magic:cursed:armor-of-arrow-attraction:ac')))

    # --- armor of rage: -4 Charisma; unfriendly foes within 300 ft gain +1 ---
    item, line = curse('magic:cursed:armor-of-rage', 'Armor of Rage',
                       'functions as a suit of +1 full plate',
                       'the armor causes the character to take a –4 penalty to Charisma',
                       'All unfriendly characters within 300 feet have a +1 morale bonus '
                       'on attack rolls against her',
                       'The effect is not noticeable to the wearer or those affected',
                       masquerade='Armor of command',
                       activation='worn')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='modifier', statId='ability:cha', amount=-4,
                                    id='magic:cursed:armor-of-rage:cha')))
    item['curseProfile']['foeAura'] = dict(radiusFt=300, moraleBonus=1,
                                           appliesTo='attack rolls against the wearer',
                                           targets='unfriendly characters',
                                           unnoticed=True)

    # --- bag of devouring: a creature's feeding orifice ---
    curse('magic:cursed:bag-of-devouring', 'Bag of Devouring',
          'The sack is, however, a lure used by an extradimensional creature—in fact, '
          'one of its feeding orifices',
          'The bag of devouring is 90% likely to ignore any initial intrusion',
          '60% likely to close around the offending member and attempt to draw the '
          'whole victim in',
          'The bag has a +8 bonus on grapple checks made to pull someone in',
          'It acts as a bag of holding type I, but each hour it has a 5% cumulative '
          'chance of swallowing the contents and then spitting the stuff out in some '
          'nonspace or on some other plane',
          'Creatures drawn within are consumed in 1 round',
          'There is a 50% chance that a wish, miracle, or true resurrection spell can '
          'restore a devoured victim to life',
          masquerade='Bag of holding', span=14,
          activation='on-contact', resolution='caller-adjudicated-creature',
          holds=dict(capacityCuFt=30, actsAs='bag-of-holding-type-i'),
          grappleBonus=8, ignoreInitialIntrusionPercent=90,
          grabOnLivingFleshPercent=60, bodyDestroyed=True,
          resurrection=dict(chancePercent=50, spells=['wish', 'miracle',
                                                      'true resurrection'],
                            note='check once per destroyed creature; on a failure the '
                                 'creature cannot be brought back by mortal magic'),
          hourlySwallow=dict(chancePercent=5, cumulative=True),
          cannotBeCreated=True)

    # --- boots of dancing: irresistible dance in melee ---
    curse('magic:cursed:boots-of-dancing', 'Boots of Dancing',
          'These boots initially appear and function as one of the other kinds of '
          'magic boots',
          'when the wearer is in (or fleeing from) melee combat, boots of dancing '
          'impede movement, making him behave as if irresistible dance had been cast '
          'upon him',
          'Only a remove curse spell enables the wearer to be rid of the boots once '
          'their true nature is revealed', span=6,
          activation='in-or-fleeing-melee-combat',
          masquerade=None,
          masqueradeNote='appears and functions as one of the other kinds of magic '
                         'boots — which kind is unspecified and not invented',
          effect=dict(comparableTo='ottos-irresistible-dance',
                      trigger='the wearer is in (or fleeing from) melee combat'),
          removal=dict(spell='remove-curse', note='only once the true nature is revealed'))

    # --- bracers of defenselessness: -5 AC once activated ---
    curse('magic:cursed:bracers-of-defenselessness', 'Bracers of Defenselessness',
          'appear to be bracers of armor +5 and actually serve as such until the '
          'wearer is attacked in anger by an enemy with a Challenge Rating equal to '
          'or greater than her level',
          'the bracers cause a –5 penalty to AC',
          'bracers of defenselessness can be removed only by means of a remove curse '
          'spell', span=6,
          masquerade='Bracers of armor +5',
          activation='attacked-in-anger-by-enemy-with-cr-equal-or-greater-than-level',
          masqueradeWorksUntil='the activation trigger fires',
          activatedEffect=dict(acPenalty=5),
          removal=dict(spell='remove-curse', after='activation'))

    # --- broom of animated attack: dumps and beats its rider ---
    curse('magic:cursed:broom-of-animated-attack', 'Broom of Animated Attack',
          'indistinguishable in appearance from a normal broom',
          'identical to a broom of flying by all tests short of attempted use',
          'the broom does a loop-the-loop with its hopeful rider, dumping him on his '
          'head from 1d4+5 feet off the ground (no falling damage, since the fall is '
          'less than 10 feet)',
          'four attacks per round', 'attacks with a +5 bonus on each attack roll',
          'The straw end causes a victim to be blinded for 1 round when it hits',
          'The handle deals 1d6 points of damage when it hits',
          'The broom has AC 13, 18 hit points, and hardness 4',
          masquerade='Broom of flying', span=12,
          activation='command-spoken', resolution='caller-adjudicated-creature',
          riderFall=dict(dice='1d4+5', feetOffGround=True, fallingDamage=False),
          attacks=[dict(end='straw', attacksPerRound=2, attackBonus=5,
                        effect='blinded 1 round on hit'),
                   dict(end='handle', attacksPerRound=2, attackBonus=5,
                        damage='1d6')],
          defenses=dict(ac=13, hitPoints=18, hardness=4))

    # --- cloak of poisonousness: death on donning ---
    item, line = curse('magic:cursed:cloak-of-poisonousness', 'Cloak of Poisonousness',
                       'as soon as it is actually donned the wearer is killed instantly '
                       'unless she succeeds on a DC 28 Fortitude save',
                       'Once donned, a cloak of poisonousness can be removed only with '
                       'a remove curse spell; doing this destroys the magical property '
                       'of the cloak',
                       'If a neutralize poison spell is then used, it is possible to '
                       'revive the victim with a raise dead or resurrection spell, but '
                       'not before',
                       span=6,
                       activation='donned',
                       donTrigger=dict(save=dict(kind='Fortitude', dc=28,
                                                 failure='killed instantly')),
                       removal=dict(sequence=['remove curse (destroys the cloak’s '
                                               'magic)', 'neutralize poison',
                                               'raise dead or resurrection'],
                                    note='revival is possible only in that order'))
    item['allowedSlotIds'] = ['shoulders']

    # --- crystal hypnosis ball: fascination and implanted suggestion ---
    curse('magic:cursed:crystal-hypnosis-ball', 'Crystal Hypnosis Ball',
          'indistinguishable from a normal crystal ball',
          'anyone attempting to use the scrying device becomes fascinated for 1d6 '
          'minutes, and a telepathic suggestion is implanted in his mind (Will DC 19 '
          'negates)',
          'Each further use brings the crystal hypnosis ball gazer deeper under the '
          'influence of the controller, either as a servant or a tool',
          'the user remains unaware of his subjugation', span=8,
          masquerade='Crystal ball', activation='attempted-scrying-use',
          useTrigger=dict(fascinated=dict(dice='1d6', unit='minutes'),
                          suggestion=dict(save=dict(kind='Will', dc=19, mode='negates'),
                                          implantedBy='a powerful wizard, lich, or some '
                                          'power or being from another plane')),
          perUseEscalation=True, cannotBeCreated=True)

    # --- dust of sneezing and choking: the thrown trap ---
    curse('magic:cursed:dust-of-sneezing-and-choking', 'Dust of Sneezing and Choking',
          'This fine dust appears to be dust of appearance',
          'it causes those within a 20- foot spread to fall into fits of sneezing and '
          'coughing',
          'Those failing a DC 15 Fortitude save take 2d6 points of Constitution '
          'damage immediately',
          'those failing a second DC 15 Fortitude save 1 minute later are dealt 1d6 '
          'points of Constitution damage',
          'Those who succeed on either saving throw are nonetheless disabled by '
          'choking (treat as stunned) for 5d4 rounds',
          masquerade='Dust of appearance', span=8,
          activation='thrown-into-air',
          effect=dict(radiusFt=20,
                      saves=[dict(kind='Fortitude', dc=15, timing='immediate',
                                  failure='2d6 Constitution damage'),
                             dict(kind='Fortitude', dc=15, timing='1 minute later',
                                  failure='1d6 Constitution damage')],
              evenOnSuccess=dict(condition='disabled by choking (treat as stunned)',
                                 duration=dict(dice='5d4', unit='rounds'))))

    # --- flask of curses: the unstoppered curse ---
    curse('magic:cursed:flask-of-curses', 'Flask of Curses',
          'looks like an ordinary beaker, bottle, container, decanter, flask, or jug',
          'When the flask is first unstoppered, all within 30 feet must make a DC 17 '
          'Will save or be cursed, taking a –2 penalty on attack rolls, saving throws, '
          'and skill checks until a remove curse spell is cast upon them',
          span=6, activation='first-unstoppered',
          effect=dict(radiusFt=30, save=dict(kind='Will', dc=17),
                      penalty=dict(amount=-2, appliesTo=['attack rolls', 'saving '
                                                          'throws', 'skill checks'],
                                   lastsUntil='a remove curse spell is cast upon them')))

    # --- gauntlets of fumbling: conditional activation ---
    curse('magic:cursed:gauntlets-of-fumbling', 'Gauntlets of Fumbling',
          'In the former instance, they appear to be gloves of Dexterity',
          'they appear to be gauntlets of ogre power',
          'The gauntlets perform according to every test as if they were gloves of '
          'Dexterity or gauntlets of ogre power until the wearer finds herself under '
          'attack or in a life-and-death situation',
          'The wearer becomes fumble-fingered, with a 50% chance each round of '
          'dropping anything held in either hand',
          'The gauntlets also lower Dexterity by 2 points',
          'the gloves can be removed only by means of a remove curse spell, a wish, '
          'or a miracle',
          masquerade=['Gloves of Dexterity', 'Gauntlets of ogre power'], span=8,
          activation='under-attack-or-life-and-death-situation',
          activatedEffect=dict(dropChancePercentPerRound=50, dexterityPenalty=2),
          removal=dict(after='activation', means=['remove curse', 'wish', 'miracle']))

    # --- helm of opposite alignment: the donning save ---
    item, line = curse('magic:cursed:helm-of-opposite-alignment',
                       'Helm of Opposite Alignment',
                       'its curse immediately takes effect (Will DC 15 negates)',
                       'the alignment of the wearer is radically altered to an '
                       'alignment as different as possible from the former '
                       'alignment—good to evil, chaotic to lawful, neutral to some '
                       'extreme commitment (LE, LG, CE, or CG)',
                       'A character who succeeds on his save can continue to wear the '
                       'helmet without suffering the effect of the curse',
                       'if he takes it off and later puts it on again, another save is '
                       'required',
                       'The curse only works once',
                       'Only a wish or a miracle can restore former alignment',
                       'When a helm of opposite alignment has functioned once, it loses '
                       'its magical properties',
                       span=10, activation='donned')
    item['curseProfile']['donTrigger'] = dict(
        save=dict(kind='Will', dc=15, mode='negates'),
        failure='alignment radically altered to an alignment as different as possible '
                '(good↔evil, chaotic↔lawful, neutral → an extreme commitment); mental '
                'as well as moral — the victim approves of the new outlook',
        success='can keep wearing the helmet; a later re-donning requires a new save',
        oncePerWearer=True, itemDiesAfterFunctioning=True,
        restoration=dict(means=['wish', 'miracle'],
                        atonementNote='a class with an alignment requirement also needs '
                                      'atonement for the curse to be obliterated'))

    # --- incense of obsession: the meditation trap ---
    curse('magic:cursed:incense-of-obsession', 'Incense of Obsession',
          'These blocks of incense appear to be incense of meditation',
          'If meditation and prayer are conducted while incense of obsession is '
          'burning nearby, its odor and smoke cause the user to become totally '
          'confident that her spell ability is superior, due to the magic incense',
          'The user is determined to use her spells at every opportunity, even when '
          'not needed or when useless',
          'The user remains obsessed with her abilities and spells until all have '
          'been used or cast, or until 24 hours have elapsed',
          masquerade='Incense of meditation', span=6,
          activation='burning-during-meditation-and-prayer',
          effect=dict(obsession='total confidence in her spell ability; uses spells at '
                                'every opportunity',
                      endsWhen='all spells have been used or cast, or 24 hours elapse'))

    # --- mace of blood: the upkeep blade ---
    curse('magic:cursed:mace-of-blood', 'Mace of Blood',
          'This +3 heavy mace must be coated in blood every day, or its bonus fades '
          'away (until the mace is coated again)',
          'The character using this mace must make a DC 13 Will save every day it is '
          'within his possession or become chaotic evil',
          span=6, activation='possessed',
          upkeep=dict(dailyBloodCoating=True, lapse='the +3 bonus fades until coated '
                                                  'again'),
          dailyRisk=dict(save=dict(kind='Will', dc=13), on='every day of possession',
                         failure='becomes chaotic evil'))

    # --- medallion of thought projection: the lying telepathy ---
    curse('magic:cursed:medallion-of-thought-projection',
          'Medallion of Thought Projection',
          'This device seems like a medallion of thoughts, even down to the range at '
          'which it functions',
          'the thoughts overheard are muffled and distorted, requiring a DC 15 Will '
          'save to sort out',
          'all she is really hearing are figments created by the medallion itself',
          'These illusory thoughts always seem plausible and thus can seriously '
          'mislead any who rely upon them',
          'the cursed medallion actually broadcasts her thoughts to creatures in the '
          'path of the beam, thus alerting them to her presence',
          masquerade='Medallion of thoughts', span=8, activation='used',
          effect=dict(thoughtsAreFigments=True, sortOut=dict(kind='Will', dc=15),
                      broadcastsWearerThoughts=dict(to='creatures in the path of the '
                                                     'beam', effect='alerts them')))

    # --- necklace of strangulation: the death-grip ---
    item, line = curse('magic:cursed:necklace-of-strangulation',
                       'Necklace of Strangulation',
                       'can only be identified as a cursed item when placed around a '
                       'character’s neck',
                       'The necklace immediately constricts, dealing 6 points of '
                       'damage per round',
                       'It cannot be removed by any means short of a limited wish, '
                       'wish, or miracle',
                       'remains clasped around the victim’s throat even after his death',
                       'Only when he has decayed to a dry skeleton (after approximately '
                       'one month) does the necklace loosen, ready for another victim',
                       span=6, activation='donned')
    item['curseProfile']['donTrigger'] = dict(
        immediate=dict(damagePerRound=6, removalRequirement=['limited wish', 'wish',
                                                             'miracle'],
                       persistsAfterDeath=True,
                       loosens=dict(after=dict(unit='month', amount=1,
                                               note='when the victim has decayed to a '
                                                    'dry skeleton'),
                                    then='ready for another victim')))
    item['allowedSlotIds'] = ['throat']

    # --- net of snaring: the underwater tool ---
    curse('magic:cursed:net-of-snaring', 'Net of Snaring',
          'This net provides a +3 bonus on attack rolls but can only be used '
          'underwater, thus making it a somewhat useful item rather than what most '
          'would really call a cursed item',
          'it can be commanded to shoot forth up to 30 feet to trap a creature',
          span=6, activation='underwater-use',
          effect=dict(attackBonus=3, underwaterOnly=True,
                      command=dict(shootForth=dict(maxDistanceFt=30,
                                                   purpose='to trap a creature'))))

    # --- periapt of foul rotting: the possession timer ---
    curse('magic:cursed:periapt-of-foul-rotting', 'Periapt of Foul Rotting',
          'If any character keeps the periapt in her possession for more than 24 '
          'hours, she contracts a terrible rotting affliction that permanently drains '
          '1 point of Dexterity, Constitution, and Charisma every week',
          'The periapt (and the affliction) can be removed only by application of a '
          'remove curse spell followed by a cure disease and then a heal, miracle, '
          'limited wish, or wish spell',
          'crushing a periapt of health and sprinkling its dust upon the afflicted '
          'character (a full-round action), whereupon the periapt of foul rotting '
          'likewise crumbles to dust',
          span=8, activation='possessed-more-than-24-hours',
          affliction=dict(permanentlyDrains=dict(perWeek=1, abilities=['Dexterity',
                                                                      'Constitution',
                                                                      'Charisma'])),
          removal=dict(sequence=['remove curse', 'cure disease',
                                 'heal, miracle, limited wish, or wish'],
                       counter=dict(item='periapt of health',
                                    action='crush and sprinkle the dust (a full-round '
                                           'action)',
                                    also='the periapt of foul rotting crumbles to dust')))

    # --- potion of poison: the drink ---
    curse('magic:cursed:potion-of-poison', 'Potion of Poison',
          'This potion has lost its once beneficial magical abilities and has become '
          'a potent poison',
          'The imbiber must make a DC 16 Fortitude save or take 1d10 points of '
          'Constitution damage',
          'A minute later he must save again (DC 16) or take 1d10 points of '
          'Constitution damage',
          span=6, activation='imbibed',
          effect=dict(saves=[dict(kind='Fortitude', dc=16, timing='on drinking',
                                  failure='1d6 Constitution damage'.replace('1d6', '1d10')),
                             dict(kind='Fortitude', dc=16, timing='one minute later',
                                  failure='1d10 Constitution damage')]))

    # --- robe of powerlessness: the donning penalty ---
    item, line = curse('magic:cursed:robe-of-powerlessness', 'Robe of Powerlessness',
                       'A robe of powerlessness appears to be a magic robe of another '
                       'sort',
                       'As soon as a character dons this garment, she takes a –10 '
                       'penalty to Strength and Intelligence, forgetting spells and '
                       'magic knowledge accordingly',
                       'The robe can be removed easily, but in order to restore mind '
                       'and body, the character must receive a remove curse spell '
                       'followed by heal',
                       span=6, activation='donned',
                       donTrigger=dict(noSave=True,
                                       immediate=dict(strengthPenalty=10,
                                                      intelligencePenalty=10,
                                                      memoryLoss='forgets spells and '
                                                                 'magic knowledge '
                                                                 'accordingly')))
    item['allowedSlotIds'] = ['body']
    item.setdefault('itemGrants', []).extend([
        dict(scope='worn', modifier=dict(operation='modifier', statId='ability:str',
                                         amount=-10,
                                         id='magic:cursed:robe-of-powerlessness:str')),
        dict(scope='worn', modifier=dict(operation='modifier', statId='ability:int',
                                         amount=-10,
                                         id='magic:cursed:robe-of-powerlessness:int'))])
    item['curseProfile']['memoryLoss'] = dict(
        effect='forgets spells and magic knowledge accordingly',
        restoration=dict(sequence=['remove curse', 'heal'], removal='easy'))

    # --- robe of vermin: the combat reveal ---
    curse('magic:cursed:robe-of-vermin', 'Robe of Vermin',
          'The wearer notices nothing unusual when the robe is donned, other than '
          'that it offers great magical defense (as a cloak of protection +4)',
          'as soon as he is in a situation requiring concentration and action against '
          'hostile opponents, the true nature of the garment is revealed',
          'The wearer immediately suffers a multitude of bites from the insects that '
          'magically infest the garment',
          'He must cease all other activities in order to scratch, shift the robe',
          'The wearer takes a –5 penalty on initiative checks and a –2 penalty on all '
          'attack rolls, saves, and skill checks',
          'he must make a Concentration check (DC 20 + spell level) or lose the spell',
          span=10, activation='concentration-and-action-against-hostile-opponents',
          masqueradeNote='appears to offer great magical defense as a cloak of '
                         'protection +4; which robes it mimics by analysis is not '
                         'stated and not invented',
          activatedEffect=dict(initiativePenalty=-5, attackSaveSkillPenalty=-2,
                               bites='a multitude of insect bites; the wearer must '
                                     'cease other activities to scratch and shift '
                                     'the robe',
                               casting=dict(concentrationDcFormula='20 + spell level',
                                            failure='lose the spell')))

    # --- ring of clumsiness: feather fall plus the price ---
    item, line = curse('magic:cursed:ring-of-clumsiness', 'Ring of Clumsiness',
                       'This ring operates exactly like a ring of feather falling',
                       'She takes a –4 penalty to Dexterity',
                       'a 20% chance of spell failure when trying to cast any arcane '
                       'spell that has a somatic component',
                       'This chance of spell failure stacks with other arcane spell '
                       'failure chances',
                       span=6, activation='worn')
    item.setdefault('itemGrants', []).append(dict(
        scope='worn', modifier=dict(operation='modifier', statId='ability:dex',
                                    amount=-4,
                                    id='magic:cursed:ring-of-clumsiness:dex')))
    item['curseProfile']['arcaneSpellFailure'] = dict(
        percent=20, appliesTo='arcane spells with a somatic component', stacks=True)
    item['curseProfile']['worksAs'] = 'ring of feather falling'

    # --- scarab of death: the carried assassin ---
    curse('magic:cursed:scarab-of-death', 'Scarab of Death',
          'This small pin appears to be any one of the various beneficial amulets, '
          'brooches, or scarabs',
          'if it is held for more than 1 round or carried by a living creature for 1 '
          'minute, it changes into a horrible burrowing beetlelike creature',
          'reaches the victim’s heart in 1 round, causing death',
          'A DC 25 Reflex save allows the wearer to tear the scarab away before it '
          'burrows out of sight, but he still takes 3d6 points of damage',
          'Placing the scarab in a container of wood, ceramic, bone, ivory, or metal '
          'prevents the monster from coming to life and allows for long-term storage '
          'of the item',
          span=10, activation='held-over-1-round-or-carried-1-minute',
          effect=dict(beetle=dict(reachesHeartIn=dict(unit='round', amount=1),
                                  outcome='death'),
                      escape=dict(save=dict(kind='Reflex', dc=25),
                                  outcome='tear it away, still take 3d6 damage')),
          safeStorage=dict(containers=['wood', 'ceramic', 'bone', 'ivory', 'metal'],
                           effect='prevents the transformation; allows long-term '
                                  'storage'))

    # --- spear, cursed backbiter: the natural 1 ---
    curse('magic:cursed:spear-cursed-backbiter', 'Spear, Cursed Backbiter',
          'This is a +2 shortspear, but each time it is used in melee against a foe '
          'and the attack roll is a natural 1, it damages its wielder instead of her '
          'intended target',
          'the spear curls around to strike its wielder in the back, automatically '
          'dealing the damage to the wielder',
          'The curse even functions when the spear is hurled, and in such a case the '
          'damage to the hurler is doubled',
          span=6, activation='natural-1-in-melee-or-hurled',
          effect=dict(weapon='+2 shortspear', meleeFailure='damage to the wielder, '
                                                   'automatically',
                      hurledFailure='damage to the hurler, doubled'))

    # --- sphere of annihilation: the control machine's subject ---
    curse('magic:cursed:sphere-of-annihilation', 'Sphere of Annihilation',
          'a ball of nothingness 2 feet in diameter',
          'Any matter that comes in contact with a sphere is instantly sucked into '
          'the void, gone, and utterly destroyed',
          'Only the direct intervention of a deity can restore an annihilated '
          'character',
          'a control check against DC 30 (a move action)',
          'A control check is 1d20 + character level + character Int modifier',
          'Control of a sphere can be established from as far away as 40 feet',
          'it must be maintained by continuing to make control checks (all DC 30) '
          'each round',
          'he can control the sphere from a distance of 40 feet + 10 feet per '
          'character level',
          'The sphere’s speed in a round is 10 feet +5 feet for every 5 points by '
          'which the character’s control check result in that round exceeded 30',
          'If a control check fails, the sphere slides 10 feet in the direction of '
          'the character attempting to move it',
          'the rolls are opposed',
          '50% chance (01–50 on d%) that the spell destroys it',
          '35% chance (51–85) that the spell does nothing',
          '15% chance (86–100) that a gap is torn in the spatial fabric, catapulting '
          'everything within a 180-foot radius into another plane',
          'If a rod of cancellation touches a sphere of annihilation, they negate '
          'each other in a tremendous explosion. Everything within a 60-foot radius '
          'takes 2d6x10 points of damage',
          'Dispel magic and mage’s disjunction have no effect on a sphere',
          span=20, activation='control-check', machine='tools/sphere_annihilation.py',
          contact=dict(outcome='instantly sucked into the void, gone, utterly destroyed',
                       restoration='only the direct intervention of a deity'),
          movement='static until controlled by mental effort')

    # --- stone of weight: the loadstone ---
    curse('magic:cursed:stone-of-weight-loadstone', 'Stone of Weight (Loadstone)',
          'It reduces the possessor’s base land speed to one-half of normal',
          'Once picked up, the stone cannot be disposed of by any nonmagical means—if '
          'it is thrown away or smashed, it reappears somewhere on his person',
          'If a remove curse spell is cast upon a loadstone, the item may be '
          'discarded normally and no longer haunts the individual',
          span=6, activation='picked-up',
          effect=dict(baseLandSpeedMultiplier='one-half'),
          disposal=dict(nonmagical='impossible — it reappears somewhere on the '
                                   'possessor’s person',
                        after='remove curse: discard normally'))

    # --- sword, berserking: the battle rage ---
    curse('magic:cursed:sword-berserking', 'Sword, Berserking',
          'This item appears to have the characteristics of a +2 greatsword',
          'whenever the sword is used in battle, its wielder goes berserk (gaining '
          'all the benefits and drawbacks of the barbarian’s rage ability)',
          'He attacks the nearest creature and continues to fight until unconscious '
          'or dead or until no living thing remains within 30 feet',
          span=6, masquerade='+2 greatsword',
          activation='used-in-battle',
          effect=dict(rage='the barbarian’s rage ability, benefits and drawbacks '
                           'alike',
                      targeting='attacks the nearest creature, fighting until '
                                'unconscious or dead or until no living thing remains '
                                'within 30 feet',
                      resolution='caller-adjudicated; the rage machinery supplies '
                                 'the barbarian’s numbers'))

    # --- the -2 sword: the faithful weapon ---
    curse('magic:cursed:2-sword-cursed', '–2 Sword, Cursed',
          'This longsword performs well against targets in practice, but when used '
          'against an opponent in combat, it causes its wielder to take a –2 penalty '
          'on attack rolls',
          'All damage dealt is also reduced by 2 points, but never below a minimum of '
          '1 point of damage on any successful hit',
          'After one week in a character’s possession, the sword always forces that '
          'character to employ it rather than another weapon',
          'The sword’s owner automatically draws it and fights with it even when she '
          'meant to draw or ready some other weapon',
          'The sword can be gotten rid of only by means of limited wish, wish, or '
          'miracle',
          span=10, activation='used-against-an-opponent-in-combat',
          effect=dict(attackPenalty=-2, damagePenalty=-2, damageMinimum=1),
          compulsion=dict(after=dict(unit='week', amount=1, unitNote='in the '
                                     'character’s possession'),
                          effect='the character always employs the sword; it is '
                                 'drawn automatically even when another weapon was '
                                 'meant'),
          disposal=dict(means=['limited wish', 'wish', 'miracle']))

    # --- vacuous grimoire: the reader's trap ---
    curse('magic:cursed:vacuous-grimoire', 'Vacuous Grimoire',
          'looks like a normal one on some mildly interesting topic',
          'Any character who opens the work and reads so much as a single word '
          'therein must make two DC 15 Will saves',
          'The first is to determine if the reader takes 1 point of permanent '
          'Intelligence drain',
          'The second is to find out if the reader takes 2 points of permanent Wisdom '
          'drain',
          'To destroy the book, a character must burn it while casting remove curse',
          'If the grimoire is placed with other books, its appearance instantly '
          'alters to conform to the look of those other works',
          span=10, activation='opened-and-read',
          effect=dict(twoSaves=dict(kind='Will', dc=15),
                      first=dict(failure='1 point of permanent Intelligence drain'),
                      second=dict(failure='2 points of permanent Wisdom drain')),
          destruction=dict(ritual='burn it while casting remove curse'),
          appearanceMimicry='conforms instantly to the look of nearby books')
