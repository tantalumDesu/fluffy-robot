"""UNDEAD.txt: the skeleton and zombie templates, typed for the robe of bones.

The DM transcribed the templates chapter; this module parses it into
`companions.undeadCreaturesById` — the six embroidered undead figures a robe
of bones detaches (two of each kind per robe). Two figures' blocks are
verbatim samples in the file (the wolf skeleton, the human commoner zombie)
and parse like the elementals do; the other four derive from the templates'
own tables applied to their base creatures (the goblin; the human commoner
pinned by the file's own human commoner zombie block; the wolf from the
animal-companion registry), and each derived record carries its derivation
with a None statBlockText — no fabricated transcript. The template tables
the derivations consume are phrase-pinned so a source change fails the bake.
Registry shape mirrors summonCreaturesById so consumers share the field
contract; fractional challenge ratings stay text ('1/3', '1/2'). Canon:
UNDEAD.txt (the SRD skeleton and zombie).
"""
import re

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

FILE = 'UNDEAD.txt'

# The template tables the four derivations apply, phrase-pinned verbatim.
_TABLE_PINS = (
    # skeleton: natural armor by size, claw damage by size, CR by HD
    'Tiny or smaller\t+0\nSmall\t+1\nMedium or Large\t+2\nHuge\t+3\n'
    'Gargantuan\t+6\nColossal\t+10',
    'Diminutive or Fine\t1\nTiny\t1d2\nSmall\t1d3\nMedium\t1d4\nLarge\t1d6\n'
    'Huge\t1d8\nGargantuan\t2d6\nColossal\t2d8',
    'Hit Dice\tChallenge Rating\n1/2\t1/6\n1\t1/3\n2–3\t1\n4–5\t2\n'
    '6–7\t3\n8–9\t4\n10–11\t5\n12–14\t6\n15–17\t7\n18–20\t8',
    # zombie: natural armor by size, slam damage by size, CR by HD
    'Tiny or smaller\t+0\nSmall\t+1\nMedium\t+2\nLarge\t+3\nHuge\t+4\n'
    'Gargantuan\t+7\nColossal\t+11',
    'Fine\t1\nDiminutive\t1d2\nTiny\t1d3\nSmall\t1d4\nMedium\t1d6\n'
    'Large\t1d8\nHuge\t2d6\nGargantuan\t2d8\nColossal\t4d6',
    'Hit Dice\tChallenge Rating\n1/2\t1/8\n1\t1/4\n2\t1/2\n4\t1\n'
    '6\t2\n8–10\t3\n12–14\t4\n15–16\t5\n18–20\t6',
)

_BASE_GOBLIN = dict(size='Small', hitDice=1, strength=11, dexterity=15, constitution=10,
                    speedFt=30, hands=2,
                    source='the SRD goblin (Warrior 1st): Small humanoid (goblinoid), '
                           '1 HD (1d8), Str 11, Dex 15, Con 10, 30 ft.')
_BASE_HUMAN_COMMONER = dict(size='Medium', hitDice=1, strength=10, dexterity=10,
                            constitution=10, speedFt=30, hands=2,
                            source='the human commoner behind the file\'s own Human '
                                   'Commoner Zombie block (Str 12 –2, Dex 8 +2, Wis 10)')
_BASE_WOLF = dict(size='Medium', hitDice=2, strength=13, dexterity=15, constitution=15,
                  speedFt=50, hands=0, naturalWeapon=dict(name='bite', damageText='1d6',
                                                          note='1d6+1 at Str 13 in the base block'),
                  source='companions.creaturesById wolf: Medium animal, 2 HD (2d8+4), '
                         'Str 13, Dex 15, Con 15, 50 ft.')

_FIGURES = (
    dict(figure_id='goblin-skeleton-small', template='skeleton', base=_BASE_GOBLIN),
    dict(figure_id='human-commoner-skeleton-medium', template='skeleton', base=_BASE_HUMAN_COMMONER),
    dict(figure_id='wolf-skeleton-medium', template='skeleton', base=None),
    dict(figure_id='goblin-zombie-small', template='zombie', base=_BASE_GOBLIN),
    dict(figure_id='human-commoner-zombie-medium', template='zombie', base=None),
    dict(figure_id='wolf-zombie-medium', template='zombie', base=_BASE_WOLF),
)


def _template_lines(lines):
    """The verbatim template paragraphs, phrase-pinned so a change fails the bake."""
    text = '\n'.join(lines(FILE))
    for pin in _TABLE_PINS:
        if pin not in text:
            raise ValueError(f'UNDEAD.txt template table changed: missing {pin.splitlines()[0]!r}')
    return text


def _block_bounds(text_lines, title):
    """A sample block's line range: its ALL-CAPS title through the blank line
    before the trailing prose (the shared 'Skeletons are...'/'Zombies are...')."""
    start, = (i for i, row in enumerate(text_lines) if row.rstrip() == title)
    for end in range(start + 1, len(text_lines)):
        if text_lines[end].startswith('Skeletons are the animated bones') or \
                text_lines[end].startswith('Zombies are corpses reanimated'):
            return start, end - 1
    raise ValueError(f'UNDEAD.txt block has no trailing prose: {title}')


def _parsed_record(name, template, block_lines, offset):
    fields = statblock_fields.fields(block_lines, template)
    size_id, _, subtypes = statblock_fields.size_type(fields['Size/Type'])
    count, sides, bonus, hp, fraction = statblock_fields.hit_dice(fields['Hit Dice'])
    total, components, touch, flat, alternate = statblock_fields.armor_class(fields['Armor Class'])
    space, reach, note = statblock_fields.space_reach(fields['Space/Reach'])
    bab, grapple = (int(value) for value
                    in fields['Base Attack/Grapple'].replace('\u2013', '-').split('/'))
    attack = statblock_fields.attacks(fields['Attack'])
    full_attack = statblock_fields.attacks(fields['Full Attack'])
    return dict(
        id=None, name=name, template=template, sizeId=size_id, sizeRank=size_id,
        classification=fields['Size/Type'], typeAfterTemplate='undead',
        subtypes=subtypes,
        hitDiceText=fields['Hit Dice'], hitDice=count, hitDieSize=sides,
        hitDiceBonus=bonus or None, averageHitPoints=hp, hitDiceFraction=fraction,
        initiative=int(fields['Initiative'].replace('\u2013', '-')),
        **statblock_fields.speeds(fields['Speed']),
        armorClass=total, armorClassComponents=components, touchAc=touch,
        flatFootedAc=flat, armorClassText=fields['Armor Class'],
        alternateArmorClass=alternate,
        baseAttackBonus=bab, grappleBonus=grapple,
        attackText=fields['Attack'], fullAttackText=fields['Full Attack'],
        meleeAttack=attack, fullAttack=full_attack,
        attackAlternatives=' or ' in fields['Attack'],
        fullAttackMultiweapon=' and ' in fields['Full Attack'],
        spaceFt=space, reachFt=reach, spaceReachNote=note,
        specialAttackNames=statblock_fields.names_list(fields['Special Attacks']),
        specialQualityNames=statblock_fields.names_list(fields['Special Qualities']),
        **statblock_fields.defenses(fields['Special Qualities']),
        **statblock_fields.saves(fields['Saves']),
        abilityScores=statblock_fields.abilities(fields['Abilities']),
        skillsText=fields['Skills'], featsText=fields['Feats'],
        environment=fields['Environment'], organization=fields['Organization'],
        challengeRating=fields['Challenge Rating'].strip(),
        treasure=fields['Treasure'], alignmentText=fields['Alignment'],
        advancementText=fields['Advancement'],
        levelAdjustment=None if fields['Level Adjustment'].strip() == '—'
        else fields['Level Adjustment'].strip(),
        statBlockText='\n'.join(block_lines).rstrip(),
        source={'file': FILE, 'line': offset + 1},
    )


def _attack(name, bonus, damage):
    return dict(count=1, name=name, attackBonus=bonus, damageText=damage)


def _derived_record(figure, template_tables_line):
    """Apply the template's own tables to the base creature, recording how."""
    template, base = figure['template'], figure['base']
    retained = ''
    size = base['size'].lower()
    hd = base['hitDice'] * 2 if template == 'zombie' else base['hitDice']
    hp_bonus = 3  # the zombie's Toughness feat; the skeleton has none
    hp_text = f'{hd}d12' + (f'+{hp_bonus}' if template == 'zombie' else '')
    hp = hd * 6.5 // 1 + hp_bonus if template == 'zombie' else int(hd * 6.5)
    strength = base['strength'] + (2 if template == 'zombie' else 0)
    dexterity = base['dexterity'] + (-2 if template == 'zombie' else 2)
    natural = 1 if size == 'small' else 2
    size_ac = 1 if size == 'small' else 0
    dex_mod = ability_modifier(dexterity)
    total_ac = 10 + size_ac + natural + dex_mod
    touch_ac = 10 + size_ac + dex_mod
    flat_ac = total_ac - dex_mod
    bab = hd // 2
    str_bonus = ability_modifier(strength)
    dex_bonus = dex_mod
    if template == 'skeleton':
        claw_damage = {3: '1d3', 4: '1d4'}[base['size'] == 'Small' and 3 or 4]
        claw_bonus = bab + str_bonus
        attack_text = f'2 claws +{claw_bonus} melee ({claw_damage})'
        attack = [dict(count=2, name='claws', attackBonus=claw_bonus, damageText=claw_damage)]
        feats = 'Improved Initiative B'
        qualities = ['Damage reduction 5/bludgeoning', 'darkvision 60 ft.',
                     'immunity to cold', 'undead traits']
        dr = dict(amount=5, damageType='bludgeoning')
        immunities = ['cold']
        qualities_text = ('Damage reduction 5/bludgeoning, darkvision 60 ft., '
                          'immunity to cold, undead traits')
        hit_dice_note = None
    else:
        slam_damage = '1d4' if size == 'small' else '1d6'
        slam_bonus = bab + str_bonus
        retained = ''
        if base.get('naturalWeapon'):
            bite = base['naturalWeapon']['damageText'] + f'+{str_bonus}'
            slam = f'{slam_damage}+{str_bonus}'
            attack_text = f'Bite +{slam_bonus} melee ({bite}) or slam +{slam_bonus} ' \
                          f'melee ({slam})'
            attack = [_attack('bite', slam_bonus, bite), _attack('slam', slam_bonus, slam)]
            retained = f' The bite is the wolf\'s retained natural weapon ({bite}).'
        else:
            attack_text = f'Slam +{slam_bonus} melee ({slam_damage}+{str_bonus})'
            attack = [_attack('slam', slam_bonus, f'{slam_damage}+{str_bonus}')]
        feats = 'Toughness B'
        qualities = ['Single actions only', 'Damage reduction 5/slashing',
                     'darkvision 60 ft.', 'undead traits']
        dr = dict(amount=5, damageType='slashing')
        immunities = []
        qualities_text = ('Single actions only, damage reduction 5/slashing, '
                          'darkvision 60 ft., undead traits')
        hit_dice_note = 'the zombie template doubles the base creature\'s Hit Dice'
    fort = hd // 3
    ref = hd // 3 + dex_bonus
    will = hd // 2 + 2
    cr = ({1: '1/3', 2: '1/2', 4: '1'}[hd] if template == 'zombie'
          else {1: '1/3', 2: '1'}[hd])
    speed_note = '; can\'t run' if template == 'zombie' else ''
    classification = f'{"Small" if size == "small" else "Medium"} Undead'
    names = {('goblin-skeleton-small', 'skeleton'): 'Goblin Skeleton, Small',
             ('human-commoner-skeleton-medium', 'skeleton'): 'Human Commoner Skeleton, Medium',
             ('goblin-zombie-small', 'zombie'): 'Goblin Zombie, Small',
             ('wolf-zombie-medium', 'zombie'): 'Wolf Zombie, Medium'}
    name = names[(figure['figure_id'], template)]
    derived = dict(
        id=figure['figure_id'],
        name=name,
        template=template, sizeId=size, sizeRank=size,
        classification=classification, typeAfterTemplate='undead', subtypes=[],
        hitDiceText=f'{hp_text} ({int(hp)} hp)', hitDice=hd, hitDieSize=12,
        hitDiceBonus=f'+{hp_bonus}' if template == 'zombie' else None,
        averageHitPoints=int(hp), hitDiceFraction=None,
        initiative=(4 if template == 'skeleton' else 0) + dex_bonus,
        landSpeedFt=base['speedFt'], flySpeedFt=None, swimSpeedFt=None, burrowSpeedFt=None,
        climbSpeedFt=None, hover=None, perfectManeuverability=None,
        armorClass=total_ac,
        armorClassComponents=f'{f"+{size_ac} size, " if size_ac else ""}+{dex_bonus} Dex, '
                             f'+{natural} natural',
        touchAc=touch_ac, flatFootedAc=flat_ac,
        armorClassText=f'{total_ac} ({f"+{size_ac} size, " if size_ac else ""}+{dex_bonus} Dex, '
                       f'+{natural} natural), touch {touch_ac}, flat-footed {flat_ac}',
        alternateArmorClass=None,
        baseAttackBonus=bab,
        grappleBonus=bab + str_bonus - (1 if size == 'small' else 0),
        attackText=attack_text, fullAttackText=attack_text,
        meleeAttack=attack, fullAttack=attack,
        attackAlternatives=' or ' in attack_text, fullAttackMultiweapon=False,
        spaceFt=5, reachFt=5, spaceReachNote=None,
        specialAttackNames=[], specialQualityNames=qualities,
        spellResistance=None, damageReduction=dr, energyResistance={},
        immunities=immunities, vulnerabilities=[],
        fort=fort, ref=ref, will=will,
        abilityScores=dict(str=strength, dex=dexterity, con=None,
                           int=None, wis=10, cha=1),
        skillsText='—', featsText=feats,
        environment='Any', organization='Any', challengeRating=cr,
        treasure='None', alignmentText='Always neutral evil',
        advancementText='—', levelAdjustment=None,
        statBlockText=None,
        source={'file': FILE, 'line': template_tables_line},
    )
    derived['derivation'] = dict(
        template=template,
        templateTableLine=template_tables_line,
        base=base['source'],
        hitDiceNote=hit_dice_note,
        naturalArmorBySize=dict(skeleton='Small +1, Medium +2',
                                zombie='Small +1, Medium +2')[template],
        damageBySize=dict(skeleton='claw Small 1d3, Medium 1d4',
                          zombie='slam Small 1d4, Medium 1d6')[template],
        challengeRatingByHD=dict(skeleton='1 HD → 1/3, 2–3 HD → 1',
                                 zombie='1 HD → 1/4 (doubled 2 HD → 1/2), '
                                        '4 HD → 1')[template],
        saves='Fort +1/3 HD, Ref +1/3 HD, Will +1/2 HD + 2, with the ability modifiers',
        retainedWeaponsNote=retained.strip() or None,
        note='Derived by the UNDEAD.txt template tables from the base creature; '
             'the verbatim sample blocks (wolf skeleton, human commoner zombie) '
             'pin the same derivations at Medium size.',
    )
    return derived


def robe_figures(lines):
    """The six undeadCreaturesById records the robe of bones detaches."""
    _template_lines(lines)
    text_lines = lines(FILE)
    table_lines = [i for i, row in enumerate(text_lines, 1)
                   if row.startswith('Hit Dice\tChallenge Rating')]
    table_line_by_template = dict(zip(('skeleton', 'zombie'), table_lines))
    creatures = {}
    titles = {'wolf-skeleton-medium': 'WOLF SKELETON',
              'human-commoner-zombie-medium': 'HUMAN ZOMBIE'}
    for figure in _FIGURES:
        figure_id = figure['figure_id']
        if figure_id in titles:
            start, end = _block_bounds(text_lines, titles[figure_id])
            block = text_lines[start:end]
            record = _parsed_record(block[1].strip(), figure['template'], block, start)
            record['id'] = figure_id
            record['figureOf'] = 'robe-of-bones'
            creatures[figure_id] = record
        else:
            record = _derived_record(figure, table_line_by_template[figure['template']])
            record['figureOf'] = 'robe-of-bones'
            creatures[figure_id] = record
    return creatures
