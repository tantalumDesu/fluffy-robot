"""Stamp the thirteen artifacts onto the typed machines and the power pool.

The artifact catalogue (tools/artifacts.py) already byte-verifies every
prose line of INTELLIGENT & ARTIFACTS.txt and parses each record's
profile; this link pass copies those verified pieces onto the item
records and types each artifact where machinery exists. The book of
infinite spells and the deck of many things ride their own new machines
(tools/book_of_infinite_spells.py, tools/deck_of_many_things.py), the
orbs of dragonkind ride theirs (tools/orbs_of_dragonkind.py), and the
saint's mace, the Shadowstaff, and the shield of the sun ride the pooled
command-word powers and passive records. Gaps stay caller-side by design:
every world-moving card effect, the breath weapon's damage, and the
orb powers resolve from the caller's dice, never invented here.
"""

ARTIFACT_FILE = 'INTELLIGENT & ARTIFACTS.txt'


def link_artifacts(items, artifact_records, source):
    """Type the artifacts that ride existing machinery; leave true stays."""
    def typed(key):
        record = artifact_records[key]
        item = items[record['itemId']]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Artifact already typed: {key}')
        item['resolution'] = 'supported-workflow'
        return item, record

    def powers(item, record, line, *power_list):
        item['commandWordPowers'] = list(power_list)
        for row in power_list:
            row['source'] = source(ARTIFACT_FILE, line=line)

    def passive(item, record, line, *effects):
        item['passiveEffects'] = list(effects)
        for row in effects:
            row['source'] = source(ARTIFACT_FILE, line=line)

    # --- the book of infinite spells: the page ledger and daily castings ---
    item, record = typed('book-of-infinite-spells')
    profile = record['profile']
    line = profile['use']['source']['line']
    item['bookProfile'] = dict(
        castsPerDay=profile['use']['castsPerDay'],
        onClassListCastsPerDay=profile['use']['castsPerDayIfOnClassSpellList'],
        pagesText=profile['pages']['dice'],
        pageNature=profile['pages']['pageNature'],
        spellDeterminedBy=profile['pages']['spellDeterminedBy'],
        oneWayPaging=profile['pages']['paging'],
        reopensToSamePage=profile['pages']['reopensToSamePage'],
        vanishesWhenLastPageTurned=profile['pages']['vanishesWhenLastPageTurned'],
        pageTurnChanceByCondition=[dict(condition=row['condition'],
                                        percent=row['percent'],
                                        source=row['source'])
                                   for row in profile['pageTurnChanceByCondition']],
        castAsScrollText=profile['scrollEquivalence'],
        pagesCannotBeRippedOut=profile['use'][
            'pagesCannotBeRippedOutWithoutDestroyingTheBook'],
        cannotBeCastAsScrollSpells=profile['use']['cannotBeCastAsScrollSpells'],
        cannotBeCopiedIntoASpellbook=profile['use']['cannotBeCopiedIntoASpellbook'],
        ownerNeedNotCarry=profile['use']['bookNeedNotBeOnPerson'],
        negativeLevel=dict(gainsFor=profile['negativeLevel']['gainsFor'],
                           whileCondition=profile['negativeLevel']['whileCondition']),
        source=source(ARTIFACT_FILE, line=profile['pages']['source']['line']))

    # --- the deck of many things: announced draws over the 22 plaques ---
    item, record = typed('deck-of-many-things')
    profile = record['profile']
    item['deckProfile'] = dict(
        deckSize=profile['deckSize'],
        cardsById=profile['cardsById'],
        effectsByCardId=profile['effectsByCardId'],
        draw=profile['draw'],
        replacement=profile['replacement'],
        source=source(ARTIFACT_FILE, line=profile['draw']['source']['line']))

    # --- the orbs of dragonkind: keyed varieties and dragon powers ---
    item, record = typed('orbs-of-dragonkind')
    profile = record['profile']
    line = profile['dominate']['source']['line']
    item['orbProfile'] = dict(
        orbCount=profile['orbCount'],
        keyedVarieties=sorted(profile['individualPowers']['byOrb']),
        breathUsesPerDay=3,
        dominate=profile['dominate'],
        individualPowers=profile['individualPowers'],
        communication=profile['communication'],
        bestowal=profile['bestowal'],
        source=source(ARTIFACT_FILE, line=line))
    powers(item, record, line,
           dict(id='dominate-dragon', action='standard',
                activation='command-word',
                payload=dict(asSpell='dominate monster', withinFt=500,
                             keyedVarietyOnly=True,
                             save=dict(kind='Will', dc=25,
                                       spellResistanceUseless=True),
                             dominationResolution='caller-side dominate monster '
                                                  'adjudication of the keyed '
                                                  'dragon')),
           dict(id='breath-weapon', action=None, activation='command-word',
                dailyLimit=3,
                payload=dict(breathOf='the keyed dragon',
                             worldResolution='the caller adjudicates the keyed '
                                             'dragon’s breath weapon damage and '
                                             'shape',
                             ownerIsImmune='to the keyed dragon’s breath weapon '
                                           '(only the breath weapon)')),
           dict(id='individual-power', action=None, activation='command-word',
                payload=dict(oncePerRound=True,
                             casterLevel=10,
                             byOrbTexts={variety: row['text'] for variety, row
                                         in profile['individualPowers'][
                                             'byOrb'].items()},
                             worldResolution='caller-side adjudication of the '
                                             'verbatim power text')))
    passive(item, record, line,
            dict(bestowal=dict(text=profile['bestowal']['acAndSaveBonuses']),
                 breathImmunity=dict(text=profile['bestowal']['breathImmunity']),
                 breathWeaponUse=dict(text=profile['bestowal']['breathWeaponUse']),
                 dragonSense=dict(text=profile['communication']['dragonSense']),
                 orbCommunion=dict(text=profile['communication'][
                     'withOtherOrbPossessors']),
                 enmity=dict(text='The bearer of one of these Orbs earns the '
                                  'enmity forever of all dragonkind for '
                                  'profiting by the enslavement of one of their '
                                  'kin, even if she later loses the item')))

    # --- the saint's mace: the weapon record and the at-will searing light ---
    item, record = typed('saints-mace')
    profile = record['profile']
    line = profile['searingLight']['source']['line']
    powers(item, record, line,
           dict(id='searing-light', action=None, activation='command-word',
                payload=dict(asSpell='searing light', atWill=True,
                             casterLevel=20,
                             projectedFrom='the mace',
                             worldResolution='caller-side searing light')))
    passive(item, record, line,
            dict(weapon=dict(base=profile['weapon']['base'],
                             enhancementBonus=profile['weapon'][
                                 'enhancementBonus'],
                             specialAbilities=profile['weapon'][
                                 'specialAbilities'],
                             appearance=profile['weapon']['appearance'],
                             weaponSheet='the caller applies the enhancement and '
                                         'special abilities to the wielded '
                                         'weapon')))

    # --- the Shadowstaff: four pooled powers and the shadowy wielder ---
    item, record = typed('shadowstaff')
    profile = record['profile']
    line = profile['powers']['Summon Shadows']['source']['line']
    powers(item, record, line,
           dict(id='summon-shadows', action=None, activation='command-word',
                dailyLimit=3,
                payload=dict(summons='2d4 shadows',
                             callerDice='2d4',
                             asSpell='summon monster V', casterLevel=20,
                             shadowsImmuneToTurning=True,
                             worldResolution='caller-side summons')),
           dict(id='summon-nightshade', action=None, activation='command-word',
                dailyLimit=1,
                payload=dict(summons='a nightcrawler nightshade',
                             asSpell='summon monster IX', casterLevel=20,
                             window=dict(days=30, text='once per month'),
                             worldResolution='caller-side summons')),
           dict(id='shadow-form', action=None, activation='command-word',
                dailyLimit=3,
                payload=dict(becomes='a living shadow',
                             movementAs='the gaseous form spell',
                             worldResolution='caller-side form')),
           dict(id='shadow-bolt', action=None, activation='command-word',
                dailyLimit=3,
                payload=dict(ray=True, damage='10d6', damageKind='cold',
                             rangeFt=100,
                             worldResolution='caller-side ray attack')))
    passive(item, record, line,
            dict(shadowyWielder=dict(
                incorporeal='slightly shadowy and incorporeal',
                acBonus=profile['wielder']['shadowyAndIncorporeal']['acBonus'],
                reflexSaveBonus=profile['wielder']['shadowyAndIncorporeal'][
                    'reflexSaveBonus'],
                stacks=profile['wielder']['shadowyAndIncorporeal']['stacks']),
                lightPenalty=dict(when=profile['wielder']['penalty']['when'],
                                  amount=profile['wielder']['penalty']['amount'],
                                  on=profile['wielder']['penalty']['on'])))

    # --- the shield of the sun: the paladin casting and its burden ---
    item, record = typed('shield-of-the-sun')
    profile = record['profile']
    line = profile['spellcasting']['source']['line']
    passive(item, record, line,
            dict(shield=dict(base=profile['shield']['base'],
                             emblazonedWith=profile['shield']['emblazonedWith'],
                             shieldSheet='the caller applies the +5 large shield '
                                         'to the wielder’s shield slot')),
            dict(spellcasting=dict(asIf=profile['spellcasting']['asIf'],
                              cumulative=profile['spellcasting']['cumulative'],
                              spellsPerDay='the caller grants the 20th-level '
                                           'paladin, Wisdom 20 spells per day')),
            dict(resistances=dict(spellResistance=profile['resistances'][
                'spellResistance'],
                energyAbsorption=profile['resistances']['energyAbsorption'])),
            dict(yearlyQuest=dict(required=profile['yearlyQuest']['required'],
                             noSavingThrow=profile['yearlyQuest']['noSavingThrow'],
                             behestOf=profile['yearlyQuest']['behestOf'])),
            dict(misalignedWielder=dict(gainsFourNegativeLevels=profile[
                'misalignedWielder']['gainsFourNegativeLevels'],
                alignments=profile['misalignedWielder']['alignments'],
                neverActualLevelLoss=profile['misalignedWielder'][
                    'neverActualLevelLoss'],
                remainWhileInHand=profile['misalignedWielder'][
                    'remainWhileInHand'],
                cannotBeOvercome=profile['misalignedWielder'][
                    'cannotBeOvercome'],
                disappearWhen=profile['misalignedWielder']['disappearWhen'])))
