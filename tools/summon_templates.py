"""Summoning templates: the celestial and fiendish creature templates.

Typed from the Monster Manual rules (MM p31 and MM p107), with the source
records carried in dnd-core.json. The general template catalogue remains
reference-only for character sheets (template-design.md); this module cites
the two denizen templates the summon lists apply and resolves them over base
creature blocks. Every band
the catalogue states is a fail-closed datum the resolver selects by Hit Dice;
eligibility gates refuse rather than guess.
"""
import re


def catalog():
    resistance_bands = {
        'celestial-creature': [
            dict(maxHitDice=3, resistance=5,
                 energyTypes=['acid', 'cold', 'electricity'], damageReduction=None),
            dict(minHitDice=4, maxHitDice=7, resistance=5,
                 energyTypes=['acid', 'cold', 'electricity'],
                 damageReduction=dict(amount=5, bypassAnyOf=[['magic']])),
            dict(minHitDice=8, maxHitDice=11, resistance=10,
                 energyTypes=['acid', 'cold', 'electricity'],
                 damageReduction=dict(amount=5, bypassAnyOf=[['magic']])),
            dict(minHitDice=12, resistance=10,
                 energyTypes=['acid', 'cold', 'electricity'],
                 damageReduction=dict(amount=10, bypassAnyOf=[['magic']])),
        ],
        # The MM fiendish table mirrors the celestial one (MM p107): 1-3 HD
        # resist 5; 4-7 HD resist 5 and DR 5/magic; 8-11 HD resist 10 and
        # DR 5/magic; 12+ HD resist 10 and DR 10/magic. An earlier pass typed
        # 5/10/15/20 here; the canon text in monsterFamiliesById
        # (creating-a-fiendish-creature) wins.
        'fiendish-creature': [
            dict(maxHitDice=3, resistance=5, energyTypes=['cold', 'fire'],
                 damageReduction=None),
            dict(minHitDice=4, maxHitDice=7, resistance=5, energyTypes=['cold', 'fire'],
                 damageReduction=dict(amount=5, bypassAnyOf=[['magic']])),
            dict(minHitDice=8, maxHitDice=11, resistance=10, energyTypes=['cold', 'fire'],
                 damageReduction=dict(amount=5, bypassAnyOf=[['magic']])),
            dict(minHitDice=12, resistance=10, energyTypes=['cold', 'fire'],
                 damageReduction=dict(amount=10, bypassAnyOf=[['magic']])),
        ],
    }
    records = {
        'celestial-creature': dict(
            name='Celestial Creature', mmPage='MM p31',
            description='Version of corporeal living creatures associated with the Good planes; '
                        'applied to any non-evil corporeal aberration, animal, dragon, fey, '
                        'giant, humanoid, magical beast, monstrous humanoid, plant, or vermin.',
            alwaysAlignment='good', requiresCorporeal=True, requiresNotAlignment='evil',
            eligibleCreatureTypes=['aberration', 'animal', 'dragon', 'fey', 'giant',
                                   'humanoid', 'magical-beast', 'monstrous-humanoid',
                                   'plant', 'vermin'],
            typeChange={'animal': 'magical-beast', 'vermin': 'magical-beast'},
            otherTypesKeepOriginalType=True,
            extraplanarTraitOnTheMaterialPlane=True,
            darkvisionFeet=60, intelligenceMinimum=3, levelAdjustment=2,
            challengeRatingByHitDice=[dict(maxHitDice=3, adjustment=0),
                                      dict(minHitDice=4, maxHitDice=7, adjustment=1),
                                      dict(minHitDice=8, adjustment=2)],
            smite=dict(target='evil', damagePerHitDice=1, maximumDamage=20, usesPerDay=1,
                       requiresDesignatedNormalMeleeAttack=True),
            spellResistance=dict(perHitDice=5, maximum=25),
            resistanceBands=resistance_bands['celestial-creature'],
            naturalWeaponsCountAsMagicWhenDamageReductionPresent=True,
        ),
        'fiendish-creature': dict(
            name='Fiendish Creature', mmPage='MM p107',
            description='Version of corporeal living creatures associated with the Evil planes; '
                        'applied to any non-good corporeal aberration, animal, dragon, fey, '
                        'giant, humanoid, magical beast, monstrous humanoid, ooze, plant, or '
                        'vermin.',
            alwaysAlignment='evil', requiresCorporeal=True, requiresNotAlignment='good',
            eligibleCreatureTypes=['aberration', 'animal', 'dragon', 'fey', 'giant',
                                   'humanoid', 'magical-beast', 'monstrous-humanoid',
                                   'ooze', 'plant', 'vermin'],
            typeChange={'animal': 'magical-beast', 'vermin': 'magical-beast'},
            otherTypesKeepOriginalType=True,
            extraplanarTraitOnTheMaterialPlane=True,
            darkvisionFeet=60, intelligenceMinimum=3, levelAdjustment=2,
            challengeRatingByHitDice=[dict(maxHitDice=3, adjustment=0),
                                      dict(minHitDice=4, maxHitDice=7, adjustment=1),
                                      dict(minHitDice=8, adjustment=2)],
            smite=dict(target='good', damagePerHitDice=1, maximumDamage=20, usesPerDay=1,
                       requiresDesignatedNormalMeleeAttack=True),
            spellResistance=dict(perHitDice=5, maximum=25),
            resistanceBands=resistance_bands['fiendish-creature'],
            naturalWeaponsCountAsMagicWhenDamageReductionPresent=True,
        ),
    }
    return {key: dict(record, source={'file': 'dnd-core.json',
                                      'corePath': f'/companions/templateCatalogue/templatesById/{key}',
                                      'heading': record['name'], 'page': record['mmPage']})
            for key, record in records.items()}


_BASE_TYPE_PATTERN = re.compile(r'\b(Aberration|Animal|Construct|Dragon|Fey|Giant|Humanoid|'
                                r'Magical Beast|Monstrous Humanoid|Ooze|Outsider|Plant|Undead|'
                                r'Vermin)\b')


def _creature_type(creature):
    match = _BASE_TYPE_PATTERN.search(creature.get('classification', ''))
    if not match:
        raise ValueError(f'Cannot read the creature type from the classification '
                         f'{creature.get("classification")!r}; answer the eligibility gates '
                         f'yourself')
    return match.group(1).lower().replace(' ', '-')


def _hit_dice(creature):
    """Hit Dice as an integer for band, spell-resistance, and smite math.

    Fractional Hit Dice (the corpus's ¼d8 raven and toad) round up to one
    die for template purposes; the fraction is reported so callers can
    record it. Returns (hit_dice, fractional).
    """
    match = re.match(r'([¼½¾]?)(\d*)d\d+', creature.get('hitDiceText', ''))
    if not match:
        raise ValueError(f'Cannot read Hit Dice from {creature.get("hitDiceText")!r}')
    fraction, count = match.groups()
    # ¼d8 has no integer part — the fraction alone is the die count.
    return max(int(count) if count else 0, 1), bool(fraction)


def _pick_band(bands, hit_dice):
    for band in bands:
        low, high = band.get('minHitDice'), band.get('maxHitDice')
        if (low is None or hit_dice >= low) and (high is None or hit_dice <= high):
            return band
    raise ValueError(f'No resistance band covers {hit_dice} Hit Dice')


def apply_summon_template(core, creature, template_id, *, base_alignment_axis=None):
    """Layer the celestial or fiendish template over a base creature block.

    Returns a new record; the base creature stays available untouched. The
    good/evil axis is forced by the template; `base_alignment_axis` supplies
    the base creature's law/chaos half of the final alignment ('lawful' or
    'chaotic', defaulting to 'neutral'). Type changes, resistance, damage
    reduction, spell resistance, smite, darkvision, the Intelligence floor,
    and the level adjustment come from the template record; challenge-rating
    bands are recorded, never recomputed.
    """
    record = core['companions']['summonTemplatesById'][template_id]
    creature_type = _creature_type(creature)
    eligible = {t.lower().replace(' ', '-') for t in record['eligibleCreatureTypes']}
    if creature_type not in eligible:
        raise ValueError(f'The {record["name"]} template does not apply to {creature_type} '
                         f'creatures')
    hit_dice, fractional_hit_dice = _hit_dice(creature)
    band = _pick_band(record['resistanceBands'], hit_dice)
    axis = base_alignment_axis or 'neutral'
    applied = dict(
        templateId=template_id,
        typeAfterTemplate=record['typeChange'].get(creature_type, creature_type),
        fractionalHitDice=fractional_hit_dice,
        alignment=f'{axis} {record["alwaysAlignment"]}',
        darkvisionFeet=record['darkvisionFeet'],
        # A base Int of None (mindless vermin and the like) is raised to the
        # template's stated minimum of 3.
        intelligenceFloor=max(record['intelligenceMinimum'],
                              creature['abilityScores'].get('int') or 0),
        energyResistance={tag: band['resistance'] for tag in band['energyTypes']},
        spellResistance=min(hit_dice + record['spellResistance']['perHitDice'],
                            record['spellResistance']['maximum']),
        # The template caps the extra damage ('equal to its HD total
        # (maximum of +20)'); the cap lives in the typed record.
        smite=dict(record['smite'], damage=min(hit_dice, record['smite']['maximumDamage'])),
        levelAdjustment=record['levelAdjustment'],
        challengeRatingAdjustment=next(
            b['adjustment'] for b in record['challengeRatingByHitDice']
            if (b.get('minHitDice') is None or hit_dice >= b['minHitDice'])
            and (b.get('maxHitDice') is None or hit_dice <= b['maxHitDice'])),
        extraplanarOnTheMaterialPlane=record['extraplanarTraitOnTheMaterialPlane'],
    )
    if band['damageReduction']:
        applied['damageReduction'] = dict(band['damageReduction'])
        applied['naturalWeaponsCountAsMagic'] = (
            record['naturalWeaponsCountAsMagicWhenDamageReductionPresent'])
    return dict(baseCreature=creature, templateId=template_id, applied=applied,
                source=record['source'])
