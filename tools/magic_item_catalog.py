"""Extract the currently transcribed arms, armor, and materials canon."""
import re

if __package__:
    from .magic_item_prices import price_catalog
    from .magic_item_traits import bind_traits, bind_specific_compositions
else:
    from magic_item_prices import price_catalog
    from magic_item_traits import bind_traits, bind_specific_compositions


def catalog(lines, source, slug, items):
    def find(file, pattern):
        (row, match), = ((i, match) for i, text in enumerate(lines(file), 1)
                         if (match := re.search(pattern, text)))
        return source(file, line=row), match

    creation = 'MAGIC ITEM CREATION.txt'
    epic_file = 'CREATING EPIC MAGIC ITEMS.txt'
    weapon = 'MAGICAL WEAPONS.txt'
    armor = 'MAGICAL ARMOR.txt'
    materials_file = 'SPECIAL MATERIALS.txt'
    economy_source, denominator = find(creation, r'Magic supplies .*half .*1/(\d+)')
    time_source, daily = find(creation, r'works for (\d+) hours each day')
    days_source, days = find(creation, r'one day per ([\d,]+) gp')
    double_source, _ = find(creation, r'^Creating magic double-headed weapons')
    xp_component_source, xp_component = find(creation, r'Each XP in the component costs adds (\d+) gp')
    potion_source, _ = find(creation, r'Potions are an exception to this rule; they always take just one day to brew')
    spend_source, _ = find(creation, r'The character must spend the gold and XP at the beginning')
    one_item_source, _ = find(creation, r'work on only one item at a time')
    armor_policy_source, _ = find(creation, r'^If spells are involved in the prerequisites for making the armor')
    weapon_policy_source, _ = find(creation, r'^If spells are involved in the prerequisites for making the weapon')
    glow_source, _ = find(creation, r'^At the time of creation, the creator must decide if the weapon glows')
    weapon_actual_source, weapon_actual = find('MAGICAL WEAPON TABLES.txt', r"can't actually have a bonus higher than \+(\d+)")
    armor_actual_source, armor_actual = find('MAGICAL ARMOR TABLES.txt', r"can't actually have bonuses higher than \+(\d+)")
    weapon_source, bounds = find(weapon, r'^Magic weapons have enhancement bonuses ranging from \+(\d+) to \+(\d+)')
    armor_source, armor_max = find(armor, r'enhancement bonuses, never rise above \+(\d+)')
    weapon_cap_source, weapon_cap = find(weapon, r'modified bonus .*higher than \+(\d+)')
    armor_cap_source, armor_cap = find(armor, r'^In addition to an enhancement bonus, armor .*higher than \+(\d+)')
    shield_cap_source, shield_cap = find(armor, r'^As with armor, special abilities .*higher than \+(\d+)')
    caps = {'weapon': int(weapon_cap[1]), 'armor': int(armor_cap[1]), 'shield': int(shield_cap[1])}
    caster_sources = [i for i, row in enumerate(lines(creation), 1)
                      if 'at least three times the enhancement bonus' in row]
    armor_caster, weapon_caster = caster_sources
    recipes = {}
    feat_rows = [i for i, row in enumerate(lines(creation), 1)
                 if row == 'Item Creation Feat Required: Craft Magic Arms and Armor.']
    armor_feat, weapon_feat = feat_rows
    policies = {'magic-weapon': dict(componentsRequired=False, xpCostIncurred=False, slotsExpendedDaily=True,
                                     source=weapon_policy_source),
                'magic-armor-shield': dict(componentsRequired=True, xpCostIncurred=True, slotsExpendedDaily=True,
                                           source=armor_policy_source)}
    for key, kinds, feat_row in (('magic-weapon', ['weapon'], weapon_feat),
                                 ('magic-armor-shield', ['armor', 'shield'], armor_feat)):
        recipes[key] = dict(baseKinds=kinds, requiresMasterwork=True, requiresEnhancement=True,
                            requiredFeatIds=['craft-magic-arms-and-armor'],
                            prerequisiteSpellPolicy=policies[key], source=source(creation, line=feat_row))
    recipes['magic-weapon']['creationDecisions'] = [
        dict(id='glow', binding=True, source=glow_source)]
    effects = {}
    for kinds, limit, src in ((['weapon'], int(bounds[2]), weapon_source),
                              (['armor', 'shield'], int(armor_max[1]), armor_source)):
        for bonus in range(int(bounds[1]), limit + 1):
            key = f'{kinds[0]}-enhancement-{bonus}'
            effects[key] = dict(name=f'+{bonus} {kinds[0]} enhancement', baseKinds=kinds,
                                group='enhancement', enhancementBonus=bonus, minimumCasterLevel=3 * bonus,
                                source=src, casterLevelSource=source(creation, line=
                                    weapon_caster if kinds == ['weapon'] else armor_caster))
    for file, first, stop, kinds in (
        (weapon, 'Magic Weapon Special Ability Descriptions', 'Specific Weapons', ['weapon']),
        (armor, 'Magic Armor and Shield Special Ability Descriptions', 'Specific Armors', ['armor', 'shield']),
    ):
        text = lines(file)
        start, end = text.index(first), text.index(stop)
        starts = [(i, match) for i in range(start + 1, end) if
                  (match := re.match(r"^([A-Z][\w ,'\'-]+): ", text[i])) and match[1] != 'Designated Foes']
        for index, (i, match) in enumerate(starts):
            limit = starts[index + 1][0] if index + 1 < len(starts) else end
            description = '\n'.join(text[i:limit]).strip()
            row = dict(name=match[1], baseKinds=kinds, status='reference', requiresEnhancement=True,
                       description=description, source=source(file, line=i + 1))
            if cl := re.search(r'\bCL (\d+)(?:st|nd|rd|th)', description):
                row['minimumCasterLevel'] = int(cl[1])
            if equivalent := re.search(r'Price \+(\d+) bonus\.', description):
                row['bonusEquivalent'] = int(equivalent[1])
            if flat := re.search(r'Price \+([\d,]+) gp\.', description):
                row['flatPriceCp'] = int(flat[1].replace(',', '')) * 100
            if kinds == ['weapon'] and match[1] == 'Keen':
                if 'Only piercing or slashing weapons' not in description or 'bonusEquivalent' not in row:
                    raise ValueError('Keen source changed; review the typed binding')
                if 'Craft Magic Arms and Armor, keen edge;' not in description:
                    raise ValueError('Keen craft prerequisite changed; review the typed binding')
                row.update(status='typed', doublesThreatRange=True, requiredPhysicalDamageTypeIds=['piercing', 'slashing'],
                           requiredSpellIds=['keen-edge'])
            effects[f'{kinds[0]}-{slug(match[1])}'] = row
    materials = {}
    material_names = {'Adamantine': 'adamantine', 'Darkwood': 'darkwood', 'Dragonhide': 'dragonhide',
                      'Iron, Cold': 'cold-iron', 'Mithral': 'mithral', 'Silver, Alchemical': 'alchemical-silver'}
    text = lines(materials_file)
    starts = [(i, head) for i, row in enumerate(text) if (head := row.partition(':')[0]) in material_names]
    for index, (i, name) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(text)
        materials[material_names[name]] = dict(name=name, status='reference', description='\n'.join(text[i:end]).strip(),
                                              source=source(materials_file, line=i+1))
    # Bind the supported weapon material downside to its actual source amount.
    silver = materials['alchemical-silver']
    penalty = re.search(r'[–-](\d+) penalty on the damage roll', silver['description'])
    if not penalty:
        raise ValueError('Alchemical silver source changed; review its damage modifier')
    silver.update(status='typed', baseKinds=['weapon'], requiredBaseFacts=['steelWeapon'],
                  damageBypassTags=['silver'], grants=[dict(scope='wielded-weapon', modifier=dict(
                      id='alchemical-silver-damage', operation='modifier', statId='weapon-damage',
                      amount=-int(penalty[1]), stacking='sum'))])
    if 'Items without metal parts cannot be made from cold iron' not in materials['cold-iron']['description']:
        raise ValueError('Cold iron source changed; review material compatibility')
    materials['cold-iron'].update(status='typed', baseKinds=['weapon'], requiredBaseFacts=['hasMetalParts'],
                                  damageBypassTags=['cold-iron'])
    for key, fact, phrase in (('darkwood', 'mostlyWood', 'weighs only half'),
                              ('mithral', 'primarilyMetal', 'weighs half')):
        material = materials[key]
        if phrase not in material['description']:
            raise ValueError(f'{key} source changed; review the weight modifier')
        material.update(status='typed', baseKinds=['weapon'], requiredBaseFacts=[fact],
                        weightRatio=[1, 2], masterwork=True)
    darkwood = materials['darkwood']
    darkwood.update(baseKinds=['weapon', 'shield'], armorCheckImprovement=int(re.search(
        r'armor check penalty of a darkwood shield is lessened by (\d+)', darkwood['description'])[1]))
    mithral = materials['mithral']
    m = re.search(r'decreased by (\d+)%, maximum Dexterity bonus is increased by (\d+), and armor check penalties are lessened by (\d+)',
                  mithral['description'])
    mithral.update(baseKinds=['weapon', 'armor', 'shield'], spellFailureReduction=int(m[1]),
                   maxDexIncrease=int(m[2]), armorCheckImprovement=int(m[3]),
                   movementArmorBands={'heavy':'medium', 'medium':'light', 'light':'light'})
    adam = materials['adamantine']
    dr = re.search(r"damage reduction of (\d+)/[–-] if it's light armor, (\d+)/[–-] if it's medium armor, and (\d+)/[–-] if it's heavy armor",
                   adam['description'])
    adam.update(status='typed', baseKinds=['weapon', 'armor', 'shield'], requiredBaseFacts=['primarilyMetal'],
                masterwork=True, damageBypassTags=['adamantine'],
                ignoreObjectHardnessBelow=int(re.search(r'ignoring hardness less than (\d+)', adam['description'])[1]),
                armorDamageReductionByBand=dict(zip(('light','medium','heavy'), map(int, dr.groups()))))
    materials['dragonhide'].update(status='typed', baseKinds=['armor', 'shield'], masterwork=True,
                requiredBaseFacts=['dragonhideConstructionConfirmed'], nonmetal=True,
                baseItemIds=['armor:' + key for key in ('hide','banded-mail','half-plate','breastplate',
                'full-plate','shield-light-wooden','shield-light-steel','shield-heavy-wooden','shield-heavy-steel')
                if 'armor:' + key in items])
    cl_source, cl = find(epic_file, r'minimum caster level for any spell of (\d+)th level or higher is set at (\d+) \+ spell level')
    cl_ex1_source, cl_ex1 = find(epic_file, r'casts a (\d+)th-level spell must have a caster level of at least (\d+)')
    cl_ex2_source, cl_ex2 = find(epic_file, r'a (\d+)(?:st|nd|rd|th)-level spell would have a minimum caster level of (\d+)')
    prereq_source, _ = find(epic_file, r'requires at least two item creation feats: the epic and nonepic version')
    prereq_example_source, prereq_example = find(epic_file, r'an epic staff requires the creator to have both (Craft Staff) and (Craft Epic Staff)')
    price_source, price_mult = find(epic_file, r'multiply the portion of the market price derived from that characteristic by (\d+)')
    belt_base_source, belt_base = find(epic_file, r'a belt of giant strength \(\+6\) costs 1,000 x \(6 x 6\), or ([\d,]+) gp')
    belt_epic_source, belt_epic = find(epic_file, r'1,000 x \(8 x 8\) x (\d+), or ([\d,]+) gp')
    belt_combo_source, belt_combo = find(epic_file, r'plus ([\d,]+) gp for the Constitution enhancement \(doubled from ([\d,]+) gp because')
    belt_total_source, belt_total = find(epic_file, r'for a total of ([\d,]+) gp\. Only multiply')
    xp_item_source, xp_item = find(epic_file, r'other than scrolls, divide the market price by (\d+), then add ([\d,]+) XP')
    xp_scroll_source, xp_scroll = find(epic_file, r'For epic scrolls, divide the market price by (\d+) \(as normal for creating a nonepic scroll\), then add ([\d,]+) XP')
    ring_source, ring = find(epic_file, r'ring of epic protection \+(\d+) has a market price of ([\d,]+) gp')
    ring_xp_source, ring_xp = find(epic_file, r'create this item would be ([\d,]+) / (\d+) \(which is ([\d,]+) XP\) \+ ([\d,]+) XP, for a total of ([\d,]+) XP')
    scroll_price_source, scroll_price = find(epic_file, r'such as a quickened antimagic field, has a market price of ([\d,]+) gp')
    scroll_xp_source, scroll_xp = find(epic_file, r'create this scroll would be ([\d,]+) / (\d+) \(which is ([\d,]+) XP\) \+ ([\d,]+) XP, for a total of ([\d,]+) XP')

    def gp(value):
        return int(value.replace(',', ''))

    epic_crafting = dict(
        status='typed',
        minimumCasterLevel=dict(
            appliesToSpellLevelAtLeast=int(cl[1]), formula=f'{int(cl[2])} + spell level',
            examples=[dict(spellLevel=int(cl_ex1[1]), minimumCasterLevel=int(cl_ex1[2])),
                      dict(spellLevel=int(cl_ex2[1]), minimumCasterLevel=int(cl_ex2[2]))],
            sources=[cl_source, cl_ex1_source, cl_ex2_source]),
        prerequisites=dict(
            rule='requires at least two item creation feats: the epic and nonepic version',
            exampleFeatIds=['craft-staff', 'craft-epic-staff'],
            exampleNames=[prereq_example[1], prereq_example[2]],
            sources=[prereq_source, prereq_example_source]),
        marketPrice=dict(
            beyondLimitMultiplier=int(price_mult[1]),
            multiplierScope="only the epic characteristic's portion of the price",
            examples=[dict(item='belt of giant strength +6', priceGp=gp(belt_base[1]), beyondLimit=False),
                      dict(item='epic belt +8 Strength', priceGp=gp(belt_epic[2]),
                           multiplierApplied=int(belt_epic[1]), beyondLimit=True),
                      dict(item='epic belt +8 Strength and +6 Constitution',
                           strengthPriceGp=gp(belt_epic[2]), constitutionPriceGp=gp(belt_combo[1]),
                           constitutionBasisGp=gp(belt_combo[2]), priceGp=gp(belt_total[1]), beyondLimit=True)],
            sources=[price_source, belt_base_source, belt_epic_source, belt_combo_source, belt_total_source]),
        xpCost=dict(
            item=dict(marketPriceDivisor=int(xp_item[1]), flatXp=gp(xp_item[2])),
            scroll=dict(marketPriceDivisor=int(xp_scroll[1]), flatXp=gp(xp_scroll[2])),
            examples=[dict(item=f'ring of epic protection +{ring[1]}', marketPriceGp=gp(ring[2]),
                           divisor=int(ring_xp[2]), quotientXp=gp(ring_xp[3]), flatXp=gp(ring_xp[4]),
                           xpCost=gp(ring_xp[5])),
                      dict(item='epic scroll (quickened antimagic field)', marketPriceGp=gp(scroll_price[1]),
                           divisor=int(scroll_xp[2]), quotientXp=gp(scroll_xp[3]), flatXp=gp(scroll_xp[4]),
                           xpCost=gp(scroll_xp[5]))],
            sources=[xp_item_source, xp_scroll_source, ring_source, ring_xp_source,
                     scroll_price_source, scroll_xp_source]),
        epicWeapon=dict(
            definition='Epic weapons are any weapon with >+10 effective enhancement bonus.',
            rule=dict(effectiveEnhancementBonusMoreThan=10),
            provenance=('user adjudication 2026-12-16 (fills the corpus gap: the DR rules '
                        'reference "epic weapon" but the term is never defined in the corpus)')))
    bind_traits(effects, slug)
    pricing = price_catalog(lines, source, slug, items, effects, caps)
    creation = dict(status='partial-canon', pricing=pricing, recipesById=recipes, materialsById=materials, effectsById=effects,
                limits=dict(effectiveBonusCapByKind=caps,
                            actualBonusCapByKind={'weapon': int(weapon_actual[1]), 'armor': int(armor_actual[1]),
                                                  'shield': int(armor_actual[1])},
                            sources=[weapon_cap_source, armor_cap_source, shield_cap_source],
                            actualSources=[weapon_actual_source, armor_actual_source]),
                crafting=dict(suppliesPriceRatio=[1, 2], xpBasePriceGpRatio=[1, int(denominator[1])],
                              basePriceGpPerDay=int(days[1].replace(',', '')), minimumDays=1,
                              workHoursPerDay=int(daily[1]), doubleWeaponAccounting='per-head',
                              xpComponentMarketGpPerXp=int(xp_component[1]), potionBrewingDays=1,
                              spendTiming='at-start', oneItemAtATime=True, switchWastesMaterials=True,
                              sources=[economy_source, time_source, days_source, double_source,
                                       xp_component_source, potion_source, spend_source, one_item_source]),
                epicCrafting=epic_crafting)
    bind_specific_compositions(creation, items, lines, source)
    return creation
