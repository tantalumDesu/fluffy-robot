"""Stamp the thirteen artifacts onto the typed machines and the power pool.

The artifact catalogue (tools/artifacts.py) byte-verifies every prose
line of INTELLIGENT & ARTIFACTS.txt and parses each record's profile, and
the transaction layer already exists: tools/artifact_machines.py owns the
deck of many things' announced-draw economy, the staff of the magi's
charge economy and retributive strike, the hammer of thunderbolts' full
effect and thunderclap, the book of infinite spells' one-way paging, the
talismans' flaming crack and touch outcomes, and the orbs of dragonkind's
keyed powers — each resolves the item instance through its artifactId and
the artifactsById record. This link pass flips each item's resolution to
supported-workflow with a machine pointer, keeps the wielder-facing
passive records (and the powers for the artifacts with no machine: the
saint's mace's at-will searing light, the Shadowstaff's four pooled
powers, the shield of the sun's caller-side burden), and names the two
new machines built where none existed (tools/philosophers_stone.py,
tools/moaning_diamond.py). The dice stay caller-side; nothing is
invented.
"""

ARTIFACT_FILE = 'INTELLIGENT & ARTIFACTS.txt'

MACHINES = {
    'book-of-infinite-spells':
        'tools/artifact_machines.py prepare_book_of_infinite_spells / '
        'cast_from_book_of_infinite_spells',
    'deck-of-many-things':
        'tools/artifact_machines.py announce_deck_draws / '
        'draw_from_deck_of_many_things / force_remaining_cards',
    'orbs-of-dragonkind':
        'tools/artifact_machines.py attune_orb_of_dragonkind / '
        'dominate_dragon_with_orb / use_orb_breath_weapon / invoke_orb_power / '
        'borrow_orb_power / dominate_orb_possessor',
    'staff-of-the-magi':
        'tools/artifact_machines.py activate_staff_power / absorb_spell_levels / '
        'retributive_strike',
    'hammer-of-thunderbolts':
        'tools/artifact_machines.py wield_hammer_of_thunderbolts / '
        'strike_giant_with_hammer / hurl_hammer_of_thunderbolts',
    'talisman-of-pure-good':
        'tools/artifact_machines.py open_flaming_crack / touch_talisman',
    'talisman-of-ultimate-evil':
        'tools/artifact_machines.py open_flaming_crack / touch_talisman',
    'talisman-of-reluctant-wishes':
        'tools/artifact_machines.py touch_talisman_of_reluctant_wishes / '
        'discard_failed_talisman_of_reluctant_wishes / '
        'wish_upon_talisman_of_reluctant_wishes / '
        'expire_talisman_of_reluctant_wishes',
    'philosophers-stone': 'tools/philosophers_stone.py break_open / transmute / '
                          'harvest_oil_of_life',
    'moaning-diamond': 'tools/moaning_diamond.py reshape_stone / summon_elemental',
    # No engine machine: the saint's mace, the Shadowstaff, and the shield
    # of the sun ride the item-layer pooled powers and passive records.
    'saints-mace': None,
    'shadowstaff': None,
    'shield-of-the-sun': None,
}


def link_artifacts(items, artifact_records, source):
    """Type the artifacts that ride machinery; the stays stay prose-only."""
    def typed(key):
        record = artifact_records[key]
        item = items[record['itemId']]
        if item.get('resolution') != 'reference-only':
            raise ValueError(f'Artifact already typed: {key}')
        item['resolution'] = 'supported-workflow'
        if MACHINES[key] is not None:
            item['machine'] = MACHINES[key]
        return item, record

    def powers(item, record, line, *power_list):
        item['commandWordPowers'] = list(power_list)
        for row in power_list:
            row['source'] = source(ARTIFACT_FILE, line=line)

    def passive(item, record, line, *effects):
        item['passiveEffects'] = list(effects)
        for row in effects:
            row['source'] = source(ARTIFACT_FILE, line=line)

    # --- the book of infinite spells: one-way paging on the book machine ---
    item, record = typed('book-of-infinite-spells')
    profile = record['profile']

    # --- the deck of many things: the announced-draw economy ---
    item, record = typed('deck-of-many-things')

    # --- the orbs of dragonkind: keyed varieties on the orb machine ---
    item, record = typed('orbs-of-dragonkind')
    profile = record['profile']
    line = profile['dominate']['source']['line']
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

    # --- the staff of the magi: the charge economy on the staff machine ---
    item, record = typed('staff-of-the-magi')
    profile = record['profile']

    # --- the hammer of thunderbolts: full effect and thunderclap ---
    item, record = typed('hammer-of-thunderbolts')

    # --- the talismans: the flaming crack and the touch outcomes ---
    item, record = typed('talisman-of-pure-good')
    item, record = typed('talisman-of-ultimate-evil')
    item, record = typed('talisman-of-reluctant-wishes')

    # --- the philosopher's stone and the Moaning Diamond: the new machines ---
    item, record = typed('philosophers-stone')
    item, record = typed('moaning-diamond')
