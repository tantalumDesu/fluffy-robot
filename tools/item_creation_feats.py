"""The item-creation feats: their typed rules and their machines.

Each record byte-pins the Benefit prose it implements (the formulas, the
caps, the days rule, the obligations) and names the machine that consumes
it. Craft Magic Arms and Armor rides the existing crafting-job machinery
(tools/crafting_jobs.py, recipes magic-weapon / magic-armor-shield); the
other seven ride tools/item_creation_jobs.py — the potion, scroll, and
wand quotes are formula-quoted from the feat's own prose, the rod, staff,
ring, and wondrous quotes are table-quoted from creation_pricing. Canon:
FEATS.txt and MAGIC ITEM CREATION.txt.
"""
if __package__:
    from .creation_pricing import creation_pricing_catalog, scroll_caster_levels
else:
    from creation_pricing import creation_pricing_catalog, scroll_caster_levels

MACHINE_JOBS = ('tools/item_creation_jobs.py quote_creation / start_creation_job / '
                'work_on_job / abandon_crafting_job / complete_creation_job')

CREATION_FEATS = ('brew-potion', 'scribe-scroll', 'craft-wand', 'craft-rod',
                  'craft-staff', 'forge-ring', 'craft-wondrous-item',
                  'craft-magic-arms-and-armor')

_PINNED = {
    'brew-potion': (
        'You can create a potion of any 3rd-level or lower spell that you know and that targets one or '
        'more creatures.',
        'Brewing a potion takes one day.',
        'The base price of a potion is its spell level x its caster level x 50 gp.',
        'you must spend 1/25 of this base price in XP and use up raw materials costing one half this '
        'base price.'),
    'scribe-scroll': (
        'You can create a scroll of any spell that you know.',
        'Scribing a scroll takes one day for each 1,000 gp in its base price.',
        'The base price of a scroll is its spell level x its caster level x 25 gp.',
        'In addition to the costs derived from the base price, you must expend the material component '
        'or pay the XP when scribing the scroll.'),
    'craft-wand': (
        'You can create a wand of any 4th-level or lower spell that you know.',
        'Crafting a wand takes one day for each 1,000 gp in its base price.',
        'The base price of a wand is its caster level x the spell level x 750 gp.',
        'A newly created wand has 50 charges.',
        'you must expend fifty copies of the material component or pay fifty times the XP cost.'),
    'craft-rod': (
        'You can create any rod whose prerequisites you meet.',
        'Crafting a rod takes one day for each 1,000 gp in its base price.',
        'you must spend 1/25 of its base price in XP and use up raw materials costing one-half of its '
        'base price.'),
    'craft-staff': (
        'You can create any staff whose prerequisites you meet.',
        'Crafting a staff takes one day for each 1,000 gp in its base price.',
        'A newly created staff has 50 charges.'),
    'forge-ring': (
        'You can create any ring whose prerequisites you meet.',
        'Crafting a ring takes one day for each 1,000 gp in its base price.',
        'You can also mend a broken ring if it is one that you could make. Doing so costs half the '
        'XP, half the raw materials, and half the time it would take to forge that ring in the first '
        'place.'),
    'craft-wondrous-item': (
        'You can create any wondrous item whose prerequisites you meet.',
        'Enchanting a wondrous item takes one day for each 1,000 gp in its price.',
        'you must spend 1/25 of the item\'s price in XP and use up raw materials costing half of this '
        'price.',
        'You can also mend a broken wondrous item if it is one that you could make. Doing so costs '
        'half the XP, half the raw materials, and half the time it would take to craft that item in '
        'the first place.'),
    'craft-magic-arms-and-armor': (
        'You can create any magic weapon, armor, or shield whose prerequisites you meet.',
        'Enhancing a weapon, suit of armor, or shield takes one day for each 1,000 gp in the price of '
        'its magical features.',
        'The weapon, armor, or shield to be enhanced must be a masterwork item that you provide.'),
}

_PREREQUISITE_CL = {'brew-potion': 3, 'scribe-scroll': 1, 'craft-wand': 5,
                    'craft-rod': 9, 'craft-staff': 12, 'forge-ring': 12,
                    'craft-wondrous-item': 3, 'craft-magic-arms-and-armor': 5}

# The one home of the formula feats' base-price coefficients (gp per spell level
# per caster level); the prose strings and item_creation_jobs' arithmetic both
# render from these numbers.
FORMULA_GP_PER_SPELL_LEVEL_CASTER_LEVEL = {
    'brew-potion': 50, 'scribe-scroll': 25, 'craft-wand': 750}


def link_item_creation_feats(feat_records, lines, source, accessory_tables, wondrous_tables, items):
    """Pin each creation feat's prose, flip it typed, and build its rule record."""
    rules = {}
    for key in CREATION_FEATS:
        record = feat_records[key]
        text = record['text'].replace('\'', "'") if key == 'craft-wondrous-item' else record['text']
        for phrase in _PINNED[key]:
            probe = phrase.replace('\'', "'")
            if probe not in text and phrase not in record['text']:
                raise ValueError(f'{key} source changed: missing {phrase!r}')
        machine = ('tools/crafting_jobs.py start_crafting_job / work_on_job / '
                   'abandon_crafting_job / complete_crafting_job (recipes '
                   'magic-weapon / magic-armor-shield)'
                   if key == 'craft-magic-arms-and-armor' else MACHINE_JOBS)
        record['machine'] = machine
        record['automation'] = 'partial'
        coefficient = FORMULA_GP_PER_SPELL_LEVEL_CASTER_LEVEL.get(key)
        factors = 'casterLevel x spellLevel' if key == 'craft-wand' else 'spellLevel x casterLevel'
        rules[key] = dict(
            id=key, machine=machine,
            prerequisiteCasterLevel=_PREREQUISITE_CL[key],
            priceMode=('formula' if coefficient is not None
                       else 'table' if key != 'craft-magic-arms-and-armor' else 'recipe'),
            basePriceFormula=(f'{factors} x {coefficient} gp' if coefficient is not None else None),
            basePriceGpPerSpellLevelCasterLevel=coefficient,
            source=record['source'])
    pricing = creation_pricing_catalog(accessory_tables, wondrous_tables, items)
    scrolls = scroll_caster_levels(accessory_tables)
    return dict(
        featsById=rules,
        creationPricingById=pricing,
        scrollCasterLevels=scrolls,
        potionsNote='The Brew Potion prose covers potions ("targets one or more '
                    'creatures", caller-confirmed); the oil family has no local '
                    'brewing rule text, so oil brewing stays caller-side.',
        mendNote='The mend path (half XP, half raw materials, half time; ring, '
                 'wondrous, arms and armor) is quote-only: the engine carries no '
                 'broken-item state, so the mend adjudicates caller-side.',
        extraCostNote='Costly material components or XP costs noted in an item\'s '
                      'own description ride that description and stay caller-side '
                      '(MAGIC ITEM CREATION.txt).')
