"""Migrate v1 or refresh source-backed catalogs in v2 (Python standard library).

This is a refresh/migration pass over existing grouped JSON, not a full rebuild
from canon text; some fields intentionally survive from the prior core.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import unicodedata

if __package__:
    from .skill_rules import domain_skill_catalog, familiar_master_catalog, UNVERIFIED_SYNERGIES, UNVERIFIED_SYNERGY_TEXTS
    from .tooltip_catalog import build_tooltips
    from .item_skill_tools import catalog as skill_tool_catalog
    from .item_weapon_rules import catalog as item_weapon_catalog
    from .magic_item_catalog import catalog as magic_item_creation_catalog
    from .magic_accessory_tables import catalog as magic_accessory_tables, link_definitions, link_named_items, link_spell_stock, link_metamagic_rods, link_reference_accessories, trigger_skill_rule, activation_timing_catalog, wondrous_catalog, creation_charges, link_ring_powers, link_rod_powers
    from .magic_item_prices import price_to_cp as magic_price_coins
    from .canon_tables import heading_rows
    from .treasure_tables import treasure_tables as treasure_table_catalog
    from .treasure_tables import goods_catalogue as treasure_goods_catalog
    from .casting_rules import casting_catalog, extend_recovery
    from .spell_components import annotate_divine_focus_items, component_profile, component_rules
    from .carrying_capacity import LIMB_CLASS as CAPACITY_LIMB_CLASS, derived_capacity as derived_carrying_capacity
    from .spellbooks import spellbook_catalog
    from .equipment_slots import equipment_rules
    from .weapon_focus import spell_attack_profile
    from .companion_sheet import familiar_loss_catalog
    from .improved_familiars import catalog as improved_familiar_catalog
    from .combat_catalog import combat_rules
    from .locked_gauntlet import ITEM_ID as LOCKED_GAUNTLET_ID, locked_gauntlet_rule
    from .damage_reduction import catalog as damage_reduction_catalog
    from .damage_types import PHYSICAL, physical_profile
    from .source_text import normalized, spell_sources
    from .effect_policy import POLICY, annotate
    from .condition_cures import catalog as cure_catalog
    from .statblock_fields import damage_reduction_kind
    from .epic_handbook_update import catalog as epic_handbook_update_catalog
    from .epic_magic_items import (artifacts_epic, catalog as epic_magic_items_catalog,
                                intelligent_items_epic)
    from . import summon_templates
    from . import elementals
    from . import outsiders
    from . import animals
    from . import fey
    from . import vermin
    from . import undead
    from . import monster_manual
    from . import normalize_templates
    from .injury import catalog as injury_catalog
    from .condition_rules import catalog as condition_catalog
    from .alignment import alignment_catalog
    from .creature_size import catalogs as size_catalogs
    from .animal_training import training_rules
    from .domain_selection import prerequisites as domain_prerequisites
    from .mounted import mount_profile, mounted_catalog
    from .feat_categories import annotate as categorize_feats
    from .feat_selection import encode_feats
    from .natural_weapons import catalog as natural_weapon_catalog, creature_roster, pounce_roster, weapon as natural_weapon
    from .negative_levels import level_loss_catalog, negative_level_rules, spell_drain_catalog
    from .pack_animals import beasts, capacity_from_prose
    from .progression_rules import continuity_rules, progression_rules, spell_swap_rules
    from .game_time import casting_timing, duration_timing, timing_catalog
    from .timing_audit import catalog as timing_audit_catalog, usage_index
    from .wondrous_items import link_wondrous, link_wondrous_powers, link_summon_items, link_wondrous_containers, link_wondrous_consumables, link_wondrous_instruments, link_wondrous_scrying, link_wondrous_oddballs, link_wondrous_uniques
    from .artifact_links import link_artifacts
    from .feat_machines import link_feat_machines
    from .item_creation_feats import link_item_creation_feats
    from .vocab_items import link_vocab_items
    from .prayer_beads import link_strand_profiles
    from .cursed_items import link_cursed_items
    from .specific_cursed_items import catalog as specific_cursed_item_catalog
    from .intelligent_items import catalog as intelligent_item_catalog
    from .artifacts import catalog as artifact_catalog
    from .spellcasting import metamagic_catalog
    from .epic_spells import catalog as epic_spell_catalog
    from .epic_spells import seed_catalog as epic_seed_catalog
    from .sheet_effects import BONUS_TYPES as bonus_types, catalogs
else:
    from skill_rules import domain_skill_catalog, familiar_master_catalog, UNVERIFIED_SYNERGIES, UNVERIFIED_SYNERGY_TEXTS
    from tooltip_catalog import build_tooltips
    from item_skill_tools import catalog as skill_tool_catalog
    from item_weapon_rules import catalog as item_weapon_catalog
    from magic_item_catalog import catalog as magic_item_creation_catalog
    from magic_accessory_tables import catalog as magic_accessory_tables, link_definitions, link_named_items, link_spell_stock, link_metamagic_rods, link_reference_accessories, trigger_skill_rule, activation_timing_catalog, wondrous_catalog, creation_charges, link_ring_powers, link_rod_powers
    from magic_item_prices import price_to_cp as magic_price_coins
    from canon_tables import heading_rows
    from treasure_tables import treasure_tables as treasure_table_catalog
    from treasure_tables import goods_catalogue as treasure_goods_catalog
    from casting_rules import casting_catalog, extend_recovery
    from spell_components import annotate_divine_focus_items, component_profile, component_rules
    from carrying_capacity import LIMB_CLASS as CAPACITY_LIMB_CLASS, derived_capacity as derived_carrying_capacity
    from spellbooks import spellbook_catalog
    from equipment_slots import equipment_rules
    from weapon_focus import spell_attack_profile
    from companion_sheet import familiar_loss_catalog
    from improved_familiars import catalog as improved_familiar_catalog
    from combat_catalog import combat_rules
    from locked_gauntlet import ITEM_ID as LOCKED_GAUNTLET_ID, locked_gauntlet_rule
    from damage_reduction import catalog as damage_reduction_catalog
    from damage_types import PHYSICAL, physical_profile
    from source_text import normalized, spell_sources
    from effect_policy import POLICY, annotate
    from condition_cures import catalog as cure_catalog
    from statblock_fields import damage_reduction_kind
    from epic_handbook_update import catalog as epic_handbook_update_catalog
    from epic_magic_items import (artifacts_epic, catalog as epic_magic_items_catalog,
                               intelligent_items_epic)
    import summon_templates
    import elementals
    import outsiders
    import animals
    import fey
    import vermin
    import undead
    import monster_manual
    import normalize_templates
    from injury import catalog as injury_catalog
    from condition_rules import catalog as condition_catalog
    from alignment import alignment_catalog
    from creature_size import catalogs as size_catalogs
    from animal_training import training_rules
    from domain_selection import prerequisites as domain_prerequisites
    from mounted import mount_profile, mounted_catalog
    from feat_categories import annotate as categorize_feats
    from feat_selection import encode_feats
    from natural_weapons import catalog as natural_weapon_catalog, creature_roster, pounce_roster, weapon as natural_weapon
    from negative_levels import level_loss_catalog, negative_level_rules, spell_drain_catalog
    from pack_animals import beasts, capacity_from_prose
    from progression_rules import continuity_rules, progression_rules, spell_swap_rules
    from game_time import casting_timing, duration_timing, timing_catalog
    from timing_audit import catalog as timing_audit_catalog, usage_index
    from wondrous_items import link_wondrous, link_wondrous_powers, link_summon_items, link_wondrous_containers, link_wondrous_consumables, link_wondrous_instruments, link_wondrous_scrying, link_wondrous_oddballs, link_wondrous_uniques
    from artifact_links import link_artifacts
    from feat_machines import link_feat_machines
    from item_creation_feats import link_item_creation_feats
    from vocab_items import link_vocab_items
    from prayer_beads import link_strand_profiles
    from cursed_items import link_cursed_items
    from specific_cursed_items import catalog as specific_cursed_item_catalog
    from intelligent_items import catalog as intelligent_item_catalog
    from artifacts import catalog as artifact_catalog
    from spellcasting import metamagic_catalog
    from epic_spells import catalog as epic_spell_catalog
    from epic_spells import seed_catalog as epic_seed_catalog
    from sheet_effects import BONUS_TYPES as bonus_types, catalogs

ROOT = Path(__file__).resolve().parents[1]

# Book attribution for every root canon file — the owner's scope decision
# (2026-12-16): PHB, DMG, and MM are the core rules. The Epic Level Handbook
# is a level extension of core that changes no core rules (its psionic
# material is out of scope), and Savage Species is the same kind of
# character-type extension. Unearthed Arcana-derived material is variant —
# opt-in rule options that do change core rules when enabled. The build fails
# closed: a new canon file without an attribution here refuses to compile
# until its book is declared (or its uncertainty admitted in
# _UNATTRIBUTED_SOURCES).
BOOK_TIERS = {'PHB': 'core', 'DMG': 'core', 'MM': 'core', 'HOUSE': 'core',
              'ELH': 'extension', 'SS': 'extension', 'UA': 'variant',
              'RC': 'extension'}

# Book precedence for rule ambiguity or contention (owner ruling 2026-12-18:
# "RC always takes precedence"). Among books the Rules Compendium is the most
# authoritative statement of a rule; the DM's adjudication and house material
# outrank every book at the table. Higher rank wins.
BOOK_PRECEDENCE = {'RC': 2}

_SOURCE_BOOKS = {
    # PHB — player-side core rules.
    'ACTIONS IN COMBAT.txt': 'PHB', 'ALIGNMENT.txt': 'PHB',
    'ANIMAL COMPANIONS.txt': 'PHB', 'ARMOR.txt': 'PHB',
    'ATTACKS OF OPPORTUNITY.txt': 'PHB', 'BARBARIAN.txt': 'PHB', 'BARD.txt': 'PHB',
    'CLERIC.txt': 'PHB', 'COMBAT BASICS.txt': 'PHB',
    'COMBAT INITIATIVE & SURPRISE.txt': 'PHB', 'COMBAT MODIFIERS.txt': 'PHB',
    'COMBAT STATISTICS.txt': 'PHB', 'CONDITIONS.txt': 'PHB', 'DOMAINS.txt': 'PHB',
    'DRUID.txt': 'PHB', 'EXPERIENCE AND LEVELS.txt': 'PHB', 'FAMILIARS.txt': 'PHB',
    'FEATS.txt': 'PHB', 'FIGHTER.txt': 'PHB', 'HIRELINGS.txt': 'PHB',
    'INJURY AND DEATH.txt': 'PHB', 'INITIATIVE.txt': 'PHB', 'MONK.txt': 'PHB',
    'MOVEMENT & TRAVEL.txt': 'PHB', 'MULTICLASS CHARACTERS.txt': 'PHB',
    'MULTICLASSING.txt': 'PHB', 'PALADIN.txt': 'PHB', 'RACES.txt': 'PHB',
    'RANGER.txt': 'PHB', 'ROGUE.txt': 'PHB', 'SKILLS.txt': 'PHB',
    'SORCERER.txt': 'PHB', 'SPELLBOOK.txt': 'PHB', 'STARTING EQUIPMENT.txt': 'PHB',
    'SPECIAL INITIATIVE ACTIONS.txt': 'PHB', 'TACTICAL MOVEMENT.txt': 'PHB',
    'TIMING.txt': 'PHB', 'VITAL STATISTICS.txt': 'PHB', 'WEAPONS.txt': 'PHB',
    'WIZARD.txt': 'PHB',
    # DMG — DM-side core rules, magic items, treasure, NPC classes, prestige
    # classes.
    'COIN AND TRADE.txt': 'DMG', 'ENCOUNTER LEVELS.txt': 'DMG',
    'EXPERIENCE AWARDS.txt': 'DMG', 'IMPROVED FAMILIARS.txt': 'DMG',
    'INTELLIGENT & ARTIFACTS.txt': 'DMG', 'MAGIC ITEM CREATION.txt': 'DMG',
    'MAGICAL ARMOR TABLES.txt': 'DMG', 'MAGICAL ARMOR.txt': 'DMG',
    'MAGICAL WEAPON TABLES.txt': 'DMG', 'MAGICAL WEAPONS.txt': 'DMG',
    'MUNDANE ITEMS.txt': 'DMG', 'NPC ADEPT.txt': 'DMG', 'NPC ARISTOCRAT.txt': 'DMG',
    'NPC COMMONER.txt': 'DMG', 'NPC EXPERT.txt': 'DMG', 'NPC WARRIOR.txt': 'DMG',
    'POTIONS RINGS AND RODS TABLES.txt': 'DMG', 'POTIONS RINGS AND RODS.txt': 'DMG',
    'SCROLLS STAVES AND WANDS TABLES.txt': 'DMG',
    'SCROLLS STAVES AND WANDS.txt': 'DMG', 'SPECIFIC CURSED ITEMS.txt': 'DMG',
    'SPECIAL MATERIALS.txt': 'DMG', 'TREASURE TABLES.txt': 'DMG',
    'WONDROUS ITEM TABLES.txt': 'DMG', 'WONDROUS ITEMS.txt': 'DMG',
    # MM — the bestiary.
    'ELEMENTALS.txt': 'MM', 'FEY.txt': 'MM', 'MONSTER MANUAL A.txt': 'MM',
    'MONSTER MANUAL B.txt': 'MM', 'MONSTER MANUAL CD.txt': 'MM',
    'MONSTER MANUAL DEF.txt': 'MM', 'MONSTER MANUAL DRAGONS.txt': 'MM',
    'MONSTER MANUAL G.txt': 'MM', 'MONSTER MANUAL HI.txt': 'MM',
    'MONSTER MANUAL JKL.txt': 'MM', 'MONSTER MANUAL MN.txt': 'MM',
    'MONSTER MANUAL OPQR.txt': 'MM', 'MONSTER MANUAL S.txt': 'MM',
    'MONSTER MANUAL TUVWXYZ.txt': 'MM', 'OUTSIDERS.txt': 'MM',
    'SPECIAL ABILITIES.txt': 'MM', 'SPECIAL ATTACKS.txt': 'MM', 'UNDEAD.txt': 'MM',
    'VERMIN.txt': 'MM',
    # ELH — the epic level extension (core-preserving).
    'CREATING EPIC MAGIC ITEMS.txt': 'ELH', 'EPIC BARBARIAN.txt': 'ELH',
    'EPIC BARD.txt': 'ELH', 'EPIC CLERIC.txt': 'ELH', 'EPIC DRUID.txt': 'ELH',
    'EPIC ENCOUNTERS.txt': 'ELH', 'EPIC EXPERIENCE AWARDS.txt': 'ELH',
    'EPIC FEATS.txt': 'ELH', 'EPIC FIGHTER.txt': 'ELH',
    'EPIC LEVEL HANDBOOK UPDATE.txt': 'ELH', 'EPIC MONK.txt': 'ELH',
    'EPIC PALADIN.txt': 'ELH', 'EPIC RANGER.txt': 'ELH', 'EPIC ROGUE.txt': 'ELH',
    'EPIC SAVE AND ATTACK BONUSES.txt': 'ELH', 'EPIC SORCERER.txt': 'ELH',
    'EPIC SPELL DESCRIPTIONS.txt': 'ELH', 'EPIC WIZARD.txt': 'ELH',
    'SEED DESCRIPTIONS.txt': 'ELH',
    # SS — Savage Species, the monster-character extension (core-preserving).
    'MONSTER CHARACTERS.txt': 'SS',
    # UA — Unearthed Arcana-derived variant options (opt-in rule changes).
    'FLAWS.txt': 'UA', 'REPUTATION.txt': 'UA', 'TRAITS.txt': 'UA',
    # HOUSE — the owner's own material: extensions of explicit rules and house
    # tweaks for core rules (owner attribution 2026-12-17). Core scope: these
    # are part of how core runs at this table.
    'ALTERNATIVE ANIMAL COMPANIONS.txt': 'HOUSE', 'ANIMALS.txt': 'HOUSE',
    'BEASTS OF BURDEN.txt': 'HOUSE', 'CREATURE ADVANCEMENT.txt': 'HOUSE',
    'CREATURE ROLES.txt': 'HOUSE', 'ITEM SHEET RULES.txt': 'HOUSE',
    'NPC MAGEWRIGHT.txt': 'HOUSE', 'PULLED VEHICLES.txt': 'HOUSE',
    'RULES.txt': 'HOUSE', 'UNUSUAL MOUNTS.txt': 'HOUSE', 'WAR MOUNTS.txt': 'HOUSE',
}

# Quarantined (owner ruling 2026-12-17): psionics is an optional, tacked-on
# system that this project does not run. Psionic feats are not typed at all;
# the printed feat tables keep every printed row (they are printed canon).
_PSIONIC_FEAT_IDS = {'improved-manifestation'}


def _source_registry():
    """Every root canon file with its book and tier; fail closed on drift."""
    files = {path.name for path in ROOT.glob('*.txt')}
    prestige = {name for name in files if name.startswith('Prestige Class ')}
    rc = {name for name in files if name.startswith('RC ')}
    declared = set(_SOURCE_BOOKS) | prestige | rc
    unknown = files - declared
    if unknown:
        raise ValueError(f'Canon files without a book attribution: {sorted(unknown)}')
    stale = declared - files
    if stale:
        raise ValueError(f'Book attributions without a canon file: {sorted(stale)}')
    registry = {}
    for name in sorted(files):
        if name in prestige:
            registry[name] = dict(file=name, book='DMG', tier=BOOK_TIERS['DMG'])
        elif name in rc:
            registry[name] = dict(file=name, book='RC', tier=BOOK_TIERS['RC'])
        else:
            book = _SOURCE_BOOKS[name]
            registry[name] = dict(file=name, book=book, tier=BOOK_TIERS[book])
    return registry


def rules_digest_catalog(source):
    """The Rules Compendium's topic digest: authoritative rules prose.

    One entry per ``RC *.txt`` topic file. The Compendium is the most
    authoritative statement of a rule (``books`` carries the precedence rank),
    so these entries win any rule ambiguity or contention by default; the DM's
    adjudication outranks every book.
    """
    entries = {}
    for path in sorted(ROOT.glob('RC *.txt')):
        text = lines(path.name)
        name = next(line for line in text if line.strip())
        entry = dict(id=slug(name), name=name.strip(), book='RC',
                     precedence=BOOK_PRECEDENCE['RC'],
                     text='\n'.join(text).strip(), source=source(path.name))
        if entry['id'] in entries:
            raise ValueError(f'Duplicate rules digest entry: {entry["id"]!r}')
        entries[entry['id']] = entry
    return {'entriesById': entries}
PATH = ROOT / 'dnd-core.json'
GROUPS = {
    'progression': ('classes', 'races', 'vitalStatisticsByRaceId'),
    'skills': ('skills', 'synergies', 'influencingAttitudes', 'knowledgeMonsterIdentification'),
    'magic': ('spells', 'spellLists', 'domains'),
    'effects': ('conditions', 'specialAbilities', 'specialAbilityTypes', 'diseases', 'poisons'),
    'characterOptions': ('traitsById', 'flawsById'),
    'mechanics': ('rules', 'listenCheckDCs', 'overlandMovement', 'illumination'),
    'referenceIndexes': ('stats', 'stateChanges'),
}


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', text).lower()).strip('-')


def signed_int(text):
    """An integer printed with the canon's minus sign (the en dash) or a hyphen."""
    return int(text.strip().replace('\u2013', '-').replace('\u2212', '-'))


def lines(file):
    return (ROOT / file).read_text(encoding='utf-8').splitlines()


def source(file, **anchor):
    return {'file': file, **anchor}


def _skill_body_text(skill):
    return ' '.join(block.get('text', '') for part in skill['parts']
                    for block in part.get('blocks', ()) if block.get('type') == 'text')


def stamp_skill_flags(groups, source):
    """Type the specialization and literacy facts the skills prose states.

    Specialized skills are those whose SKILLS.txt text says they are actually a
    number of separate skills (Speak Language's special selection paragraph);
    a Restriction requiring literacy is stamped as `requiresLiteracy`. The
    runtime helpers read these flags instead of carrying their own lists.
    """
    rows = lines('SKILLS.txt')
    for skill in groups['skills']['skills']:
        text = _skill_body_text(skill).replace('\'', "'")
        if ('actually a number of separate skills' in text
                or 'actually encompasses a number of unrelated skills' in text
                or "doesn't work like other skills" in text):
            start = next(i for i, row in enumerate(rows, 1) if row == skill['heading'])
            skill['specialized'] = True
            skill['specializedSource'] = source(skill['file'], line=start)
        restriction = next((part for part in skill['parts'] if part['label'] == 'Restriction'), None)
        if not restriction:
            continue
        text = ' '.join(block.get('text', '') for block in restriction['blocks']).replace('\'', "'")
        match = re.search(r"can't learn the ([A-Za-z ]+?) skill unless he has learned to read and write", text)
        if not match:
            continue
        if match.group(1).strip().casefold() != skill['name'].casefold():
            raise ValueError(f"Literacy restriction names another skill: {skill['id']}")
        line = next(i for i, row in enumerate(rows, 1) if row.startswith('Restriction:'))
        skill['requiresLiteracy'] = True
        skill['requiresLiteracySource'] = source(skill['file'], line=line)


def stamp_prestige_admission(record, source, lines):
    """Stamp the adjudication policy for prestige rows the parser leaves narrative.

    Adds typed `admission` blocks (with their source lines) for the rows the
    classes audit assigns mechanical treatment — the arcane-trickster sneak-
    attack dice, the eldritch-knight proficiency restatement, the archmage's
    five-schools knowledge, and the dragon-disciple race wording — so the
    runtime evaluator reads policy from the corpus instead of special-casing.
    """
    if record.get('type') != 'prestige':
        return
    file = record['file']
    rows = lines(file)
    for req in record.get('requirements', ()):
        parsed = req.get('parsed')
        if parsed is None:
            text = req.get('text', '').replace('\'', "'")
            dice = re.fullmatch(r'Sneak attack \+(\d+)d6\.', text.strip())
            if dice:
                line = next(i for i, row in enumerate(rows, 1) if row.startswith('Special: Sneak attack'))
                req['admission'] = dict(kind='sneak-attack-dice', minimumDice=int(dice.group(1)),
                                        source=source(file, line=line))
            elif req.get('label') == 'Weapon Proficiency' \
                    and 'proficient with all martial weapons' in text.casefold():
                line = next(i for i, row in enumerate(rows, 1) if row.startswith('Weapon Proficiency:'))
                req['admission'] = dict(
                    kind='restates-class-grant', source=source(file, line=line),
                    rationale="Statement of the class's own granted proficiency per the classes "
                              'audit; not an entry gate.')
            continue
        if parsed.get('kind') == 'race' and parsed.get('races') \
                and 'any nondragon' in str(parsed['races'][0]).casefold():
            line = next(i for i, row in enumerate(rows, 1) if row.startswith('Race:'))
            parsed['races'] = []
            parsed['anyNonDragon'] = True
            parsed['excludedRaceIds'] = ['half-dragon']
            parsed['source'] = source(file, line=line)
        if parsed.get('kind') == 'spellcasting' and 'five schools' in (parsed.get('detail') or '').casefold():
            match = re.search(r'knowledge of ([\w]+)-level or higher spells from at least (\w+) schools',
                              parsed['detail'], re.I)
            if not match:
                raise ValueError('Unrecognized five-schools requirement text')
            words = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5}
            line = next(i for i, row in enumerate(rows, 1) if 'five schools' in row.casefold())
            parsed['schoolKnowledge'] = dict(
                minimumSpellLevel=words.get(re.sub(r'(st|nd|rd|th)$', '', match.group(1).casefold()),
                                            None) or int(re.sub(r'\D', '', match.group(1))),
                schools=words[match.group(2).casefold()],
                source=source(file, line=line))


def number(text, unit=''):
    text = text.removesuffix(unit).strip().replace(',', '').replace('–', '-').replace('−', '-')
    if re.fullmatch(r'[+-]?\d+(?:[./]\d+)?', text):
        value = Fraction(text)
        return int(value) if value.denominator == 1 else float(value)
    return None


def copper(text):
    return magic_price_coins(text, strict=False)


def index(rows):
    result = {}
    for row in rows:
        key = row['id']
        if key in result:
            raise ValueError(f'Duplicate ID: {key}')
        result[key] = row
    return result


def table(file, heading):
    yield from heading_rows(lines(file), heading)


def treasure_market_row(heading, name):
    """Read a reviewed stock entry absent from the dedicated market tables."""
    file = 'TREASURE TABLES.txt'
    (line, cells), = ((n, cells) for n, cells in table(file, 'Table: ' + heading)
                      if len(cells) >= 3 and cells[-2] == name)
    return dict(name=name, priceText=cells[-1], priceCp=magic_price_coins(cells[-1]),
                source=source(file, line=line))


def prose_prices(file, heading):
    """Read a single price or a labelled series, stopping before costs and weights."""
    text = lines(file)
    start, = (n for n, line in enumerate(text) if line.casefold().startswith(heading.casefold() + ':'))
    for n in range(start + 1, len(text)):
        if re.match(r'^[A-Z][^:.]{2,95}:', text[n]):
            break
        match = re.search(r'; Price ([^;.]+)', text[n])
        if match:
            prices = {variant: price for price, variant in
                      re.findall(r'([\d,]+ gp)(?: \(([^)]+)\))?', match[1])}
            return prices, source(file, line=n + 1)
    raise ValueError(f'Missing price for {heading} in {file}')


def reconcile_wondrous_prices(catalogue):
    rows = catalogue['rowsById']
    tiers = catalogue['tiersById']
    file = 'WONDROUS ITEMS.txt'
    # The vestment's prose and medium treasure row agree. Retain the conflicting
    # minor market citation for review, not as a second purchasable definition.
    for tier, name in [('minor', 'Shrouds of disintegration'), ('medium', "Vestment, druid's")]:
        key = slug(name)
        row = treasure_market_row(tier.title() + ' Wondrous Items', name)
        prices, anchor = prose_prices(file, name)
        if row['priceText'] != prices['']:
            raise ValueError(f'Treasure and prose disagree for {name}')
        row.update(priceSource=anchor, sourcesByTier={tier: row.pop('source')})
        if key in rows:
            old = rows[key]
            row['supersededMarketRow'] = dict(priceText=old['priceText'], source=old['sourcesByTier']['minor'])
            tiers['minor']['rowIds'].remove(key)
        rows[key] = row
        tiers[tier]['rowIds'].append(key)
    prices, anchor = prose_prices(file, 'Manual of Quickness in Action')
    for bonus in range(1, 6):
        row = rows[f'manual-of-quickness-in-action-{bonus}']
        if row['priceText'] != prices[f'+{bonus}']:
            raise ValueError(f'Quickness manual price mismatch: +{bonus}')
        row['priceSource'] = anchor
    prices, anchor = prose_prices(file, 'Strand of Prayer Beads')
    for variant in ('lesser', 'standard', 'greater'):
        suffix = '' if variant == 'standard' else '-' + variant
        row = rows['strand-of-prayer-beads' + suffix]
        if row['priceText'] != prices[variant]:
            raise ValueError(f'Prayer bead price mismatch: {variant}')
        row['priceSource'] = anchor


def yes_no(value):
    if value not in ('yes', 'no'):
        raise ValueError(f'Expected yes/no, got {value!r}')
    return value == 'yes'


def draft_policies(file, training):
    combined = 'Table: Combined Carrying and Pulling'
    driver = 'Table: Driver Assignment'
    (load_line, (loss, ordinary, combat, pack)), = table(file, combined)
    (driver_line, (optional, maximum, puller, trick_id)), = table(file, driver)
    if int(loss) < 0 or int(maximum) < 1 or trick_id not in training['tricksById']:
        raise ValueError('Invalid draft policy')
    return dict(
        combinedLoad=dict(pullLbLostPerCarriedLb=int(loss), allowsOrdinaryRiding=yes_no(ordinary),
                          allowsCombatRiding=yes_no(combat), packSaddleAllowsRider=yes_no(pack),
                          source=source(file, line=load_line)),
        driverAssignment=dict(optional=yes_no(optional), maxVehiclesPerDriver=int(maximum),
                              pullerCanDrive=yes_no(puller), commandTrickId=trick_id,
                              commandRuleId='driven-work', source=source(file, line=driver_line)))


def creature_improvement():
    file = 'CREATURE ADVANCEMENT.txt'
    heading = 'Table: Creature Improvement by Type'
    by_type = {}
    bab_by_class = {}
    for line, (name, die, bab, saves, skills) in table(file, heading):
        class_id = re.search(r'\(as (\w+)\)', bab)[1]
        ratio = re.search(r'x(\d+)/(\d+)', bab)
        bab_by_class[class_id] = list(map(int, ratio.groups())) if ratio else [1, 1]
        record = dict(hitDieSides=int(die[1:]), babAsClassId=class_id, baseSkillPointsPerHd=int(skills.split()[0]),
                      goodSaveIds=[] if saves == '—' or '(' in saves else saves.lower().split(', '),
                      source=source(file, line=line))
        if name == 'Animal':
            record.update(goodSaveIds=['fort', 'ref'], optionalGoodSaveIds=['will'])
        elif name == 'Elemental':
            record['goodSaveIdsBySubtype'] = {'air': ['ref'], 'fire': ['ref'], 'earth': ['fort'], 'water': ['fort']}
        elif name == 'Humanoid':
            record['variableGoodSaveChoiceCount'] = 1
        by_type[slug(name)] = record
    bab_by_class['druid'] = bab_by_class['cleric']
    return dict(byTypeId=by_type, babRatioByClassId=bab_by_class, firstFeatCount=1,
                featIntervalHd=3, minimumSkillPointsPerHd=1, mindlessGainsSkillsOrFeats=False,
                source=source(file, heading=heading))


def ground_movement():
    file = 'COMBAT STATISTICS.txt'
    heading = 'TACTICAL GROUND MOVEMENT'
    text = lines(file)
    start, end = text.index(heading), text.index('TACTICAL AERIAL MOVEMENT')
    ruling_file = 'RULES.txt'
    ruling = lines(ruling_file)
    table_start = ruling.index('CAMPAIGN SPEED REDUCTION TABLE')
    table_end = ruling.index('FLIGHT SPELL INTERACTIONS (CAMPAIGN RULING)', table_start)
    formula = ('Multiply the enhanced base speed by two-thirds and round up to the next 5 feet. '
               'A reduction cannot increase the speed. This rule extends beyond the examples in the table.')
    if formula not in ruling[table_start:table_end]:
        raise ValueError('Campaign speed reduction formula changed; update its typed policy')
    speed_rows = {}
    for row in ruling[table_start:table_end]:
        if match := re.fullmatch(r'(\d+)\t(\d+)', row):
            base, reduced = map(int, match.groups())
            if base in speed_rows or reduced != min(base, 5 * ((2 * base + 14) // 15)):
                raise ValueError('Invalid campaign speed reduction table')
            speed_rows[base] = reduced
    if set(speed_rows) != set(range(5, 101, 5)):
        raise ValueError('Incomplete campaign speed reduction table')
    return dict(source=source(file, line=start + 1, endLine=end),
                adjudicationText='\n'.join(text[start + 1:end]).strip(),
                speedAdjustment=dict(modifiersBeforeArmorAndLoad=True, unsupportedRate='campaign-reduction',
                    fallbackReduction=dict(numerator=2, denominator=3, roundUpToFt=5,
                        cannotIncreaseSpeed=True, speedByBaseFt={str(k): v for k, v in speed_rows.items()},
                        source=source(ruling_file, line=table_start + 1, endLine=table_end)),
                    source=source(file, line=next(i for i, row in enumerate(text, 1) if row.startswith('Bonuses to Speed:')))),
                squareFt=5, diagonals=dict(alternatingSquareCosts=[1, 2], mayCutBlockingCorners=False),
                occupiedSquares=dict(allowFriendlyTransit=True, allowFriendlyTransitOnCharge=False,
                    allowHelplessTransit=True, helplessObstacleCostSquares=2,
                    mayEndWithHelplessCreature=True, sizeDifferenceForTransit=3,
                    verySmallSizeIds=['fine', 'diminutive', 'tiny'], verySmallTransitProvokes=True),
                difficultTerrain=dict(orthogonalCostSquares=2, diagonalCostSquares=3, blocksRun=True,
                    blocksCharge=True, exemptMovementModes=['fly'], exemptTraits=['incorporeal']),
                obstacles=dict(passableCostSquares=2, betweenSquaresCostIsAdditional=True),
                squeezing=dict(minWidthFraction='1/2', movementCostSquares=2, attackPenalty=-4,
                    armorClassPenalty=-4, narrowerRequiresSkillId='escape-artist',
                    escapeArtistProhibitsAttacks=True, escapeArtistLosesDexterityToAc=True),
                hamperedCostDoublingsStackMultiplicatively=True,
                minimumMovement=dict(action='full-round', distanceFt=5, provokes=True, isFiveFootStep=False))


def aerial_movement():
    file = 'COMBAT STATISTICS.txt'
    heading = 'Table: Manoeuvrability'
    def measure(cell):
        return cell.lower() if cell in ('Any', 'No') else int(cell)
    def turn(cell):
        if '/' not in cell:
            return cell.lower()
        degrees, distance = map(int, cell.split('/'))
        return dict(degrees=degrees, distanceFt=distance)
    by_grade = {}
    for line, cells in table(file, heading):
        grade, forward, hover, backward, reverse, after_move, in_place, max_turn, up, up_speed, down, down_speed, level = cells
        by_grade[slug(grade)] = dict(minForwardSpeedFraction='1/2' if forward == 'Half' else '0',
            canHover=hover == 'Yes', canMoveBackward=backward == 'Yes', reverseCostFt=measure(reverse),
            turnAfterMovement=turn(after_move), turnInPlace=turn(in_place), maximumTurnDegrees=measure(max_turn),
            upAngleDegrees=measure(up), upSpeedMultiplier=up_speed, downAngleDegrees=measure(down),
            downSpeedMultiplier=int(down_speed), levelDistanceAfterDescentFt=int(level), source=source(file, line=line))
    rule = lines('RULES.txt').index('FLIGHT SPELL INTERACTIONS (CAMPAIGN RULING)') + 1
    return dict(maxLoadBand='light', runRequiresStraightLine=True, maneuverabilityById=by_grade,
                spellModeInteraction=dict(modesRemainSeparate=True, addSpeeds=False,
                    hasteAppliesToEach=True, allowUsableAlternateOnEnd=True,
                    antimagicSuppressesMagicalAlternatives=True,
                    source=source('RULES.txt', line=rule)),
                dive=dict(minDistanceFt=30, minDescentFt=10, naturalAttackIds=['claw', 'talon'], damageMultiplier=2),
                stall=dict(initialFallFt=150, subsequentFallFt=300, recoverySaveId='ref', recoveryDc=20),
                source=source(file, heading=heading))


def feats():
    for file in ('FEATS.txt', 'EPIC FEATS.txt'):
        text = lines(file)
        headers = [(i, m) for i, line in enumerate(text) if (m := re.fullmatch(r"([A-Z][A-Z0-9 (),'\'/-]+)\s+((?:\[[^\]]+\]\s*)+)", line.strip()))]
        for j, (i, match) in enumerate(headers):
            name, brackets = match.groups()
            tags = re.findall(r'\[([^\]]+)\]', brackets)
            # Printed type first (WILD, METAMAGIC, ITEM CREATION, DIVINE); the
            # [EPIC] marker is redundant with the file the block came from.
            if slug(name) in _PSIONIC_FEAT_IDS:
                continue
            category = next((tag for tag in tags if tag != 'EPIC'), 'EPIC')
            end = headers[j + 1][0] if j + 1 < len(headers) else len(text)
            yield dict(id=slug(name), name=name.strip(), category=category,
                       epic=file.startswith('EPIC'), printedTags=tags,
                       text='\n'.join(text[i + 1:end]).strip(), automation='reference',
                       source=source(file, line=i + 1))


def epic_feat_table(lines, source):
    """Table 1-36 (EPIC FEATS.txt): printed epic feat rows in table order.

    The name cells carry the printed type markers (W), (M), (D), (I); they are
    split into a typeTag field, never dropped. Row order is the print order.
    """
    file = 'EPIC FEATS.txt'
    rows, rows_by_id = [], {}
    for line, cells in table(file, 'Table: Epic Feats'):
        name, prerequisites = cells[0], cells[1]
        match = re.match(r'^(.*?)\s*\(([WMID])\)$', name)
        record = dict(name=re.sub(r'\s*\([WMID]\)$', '', name), prerequisites=prerequisites,
                      featId=slug(re.sub(r'\s*\([WMID]\)$', '', name)),
                      typeTag=match.group(2) if match else None,
                      source=source(file, line=line))
        rows.append(record)
        rows_by_id[record['featId']] = record
    return dict(source=source(file, heading='Table: Epic Feats'), rows=rows, rowsById=rows_by_id)


def nonepic_feat_table(lines, source, feat_records):
    """Table 1-37 (FEATS.txt): the printed nonepic feat rows in table order.

    Name cells carry printed type markers ((M), (W)) and the fighter footnote
    `*` ("may be taken as one of a fighter's bonus (nonepic) feats"); both are
    typed fields, never dropped. Row order is the print order.
    """
    file = 'FEATS.txt'
    by_name = {record['name'].casefold(): key for key, record in feat_records.items()}
    text = lines(file)
    table_line = text.index('Table: Nonepic Feats')
    legend_start = next(i for i in range(table_line + 1, len(text)) if not text[i].strip())
    legend = []
    for line in text[legend_start + 1:]:
        if not line.strip():
            break
        legend.append(line)
    rows = []
    for line, cells in table(file, 'Table: Nonepic Feats'):
        name, prerequisite = cells[0], cells[1]
        footnote = '*' if name.endswith('*') else ''
        name = name.rstrip('*').rstrip()
        match = re.match(r'^(.*?)\s*\(([MWID])\)$', name)
        clean = re.sub(r'\s*\([MWID]\)$', '', name)
        key = by_name.get(clean.casefold())
        if key is None:
            raise ValueError(f'Nonepic table names an unknown feat: {clean}')
        rows.append(dict(name=clean, featId=key, prerequisite=prerequisite,
                         typeTag=match.group(2) if match else None,
                         footnoteMarked=bool(footnote),
                         source=source(file, line=line)))
    if not (len(rows) == 11 and sum(row['footnoteMarked'] for row in rows) == 1
            and legend[-1].startswith('*This feat may be taken as one of a fighter')):
        raise ValueError('Malformed Table: Nonepic Feats')
    return dict(source=source(file, heading='Table: Nonepic Feats'), legend=legend, rows=rows)


def spell_like_ability_caster_levels(lines, source):
    """Table: Empower and Quicken Spell-Like Ability (FEATS.txt) typed.

    One home for the shared caster-level caps both spell-like-ability feats
    reference; '—' cells type as None (never available at that spell level).
    """
    file = 'FEATS.txt'
    rows = []
    for line, cells in table(file, 'Table: Empower and Quicken Spell-Like Ability'):
        level, empower, quicken = cells

        def caster(text):
            return None if text == '—' else int(text[:-2])
        rows.append(dict(spellLevel=level, spellLevelNumber=int(level.rstrip('stndrdth')),
                         empowerCasterLevel=caster(empower), quickenCasterLevel=caster(quicken),
                         source=source(file, line=line)))
    if [row['spellLevelNumber'] for row in rows] != list(range(10)):
        raise ValueError('Malformed Empower and Quicken Spell-Like Ability table')
    return dict(source=source(file, heading='Table: Empower and Quicken Spell-Like Ability'),
                unavailableMarker='—', rows=rows)


def control_shape_skill(lines, source):
    """SKILLS.txt's Control Shape (WIS) block typed as a skills record.

    The label paragraphs and the two DC tables (including the full-moon
    footnote) are re-derived from the canon prose each build, the same way the
    feat pipeline re-derives FEATS.txt blocks.
    """
    file = 'SKILLS.txt'
    text = lines(file)
    heading_line = 'CONTROL SHAPE (WIS)'
    try:
        start = text.index(heading_line)
    except ValueError:
        raise ValueError('Control Shape missing from SKILLS.txt')
    end = next(i for i in range(start + 1, len(text))
               if re.fullmatch(r'[A-Z][A-Z /]+ \([^)]+\)\s*', text[i]))
    paragraphs, current = [], []
    for raw in text[start + 1:end]:
        if not raw.strip():
            if current:
                paragraphs.append(current)
                current = []
            continue
        current.append(raw)
    if current:
        paragraphs.append(current)
    label_re = re.compile(r'^([A-Z][A-Za-z]*(?: \([^)]+\))?):\s+(.*)$')
    parts, tables = [], []
    for paragraph in paragraphs:
        if paragraph[0].startswith('Table: '):
            title = paragraph[0][len('Table: '):]
            columns = paragraph[1].split('\t')
            rows = [[int(cell) if cell.isdigit() else cell for cell in line.split('\t')]
                    for line in paragraph[2:]]
            tables.append(dict(title=title, columns=columns,
                               columnTypes=['text', 'number'], rows=rows, footnotes=[]))
            parts.append(dict(label=None, blocks=[dict(type='table', title=title)]))
            continue
        if paragraph[0].startswith('* '):
            tables[-1]['footnotes'] = [paragraph[0][len('* '):]]
            continue
        match = label_re.match(paragraph[0])
        label = match.group(1) if match else 'Description'
        body = (match.group(2) if match else paragraph[0]) + \
            ('\n' + '\n'.join(paragraph[1:]) if len(paragraph) > 1 else '')
        parts.append(dict(label=label, blocks=[dict(type='text', text=body)]))
    merged = []
    for part in parts:
        if part['label'] is None and merged:
            merged[-1]['blocks'].extend(part['blocks'])
        else:
            if part['label'] is None:
                part['label'] = 'Description'
            merged.append(part)
    labels = [part['label'] for part in merged]
    if labels != ['Description', 'Check (Involuntary Change)', 'Check (Voluntary Change)',
                  'Retry (Involuntary Change)', 'Retry (Voluntary Change)', 'Special']:
        raise ValueError(f'Malformed Control Shape parts: {labels}')
    return dict(id='control-shape', name='Control Shape', keyAbility='Wis',
                trainedOnly=False, armorCheckPenalty=False,
                file=file, heading=heading_line, specialties=[],
                parts=merged, tables=tables)


def _variant_sections(file, marker):
    """The trait/flaw description sections: a Title-Case name line, then its
    paragraphs, ended by the next name line. Paragraph prefixes carry the
    structured fields (Benefit:/Drawback:/Effect:/Special:)."""
    text = lines(file)
    start = next(i for i, line in enumerate(text) if line.strip() == marker)
    name_pattern = re.compile(r"^[A-Z][A-Za-z' -]+$")
    sections, i = [], start + 1
    while i < len(text):
        line = text[i].strip()
        if line and name_pattern.fullmatch(line):
            end = next((j for j in range(i + 1, len(text))
                        if text[j].strip() and name_pattern.fullmatch(text[j].strip())), len(text))
            sections.append((line, i + 1, '\n'.join(text[i + 1:end]).strip()))
            i = end
        else:
            i += 1
    return sections


def _variant_record(kind, file, name, line, body):
    def field(prefix):
        match = re.search(rf'^{prefix} (.+)$', body, re.M)
        return match.group(1).strip() if match else None
    record = dict(id=slug(name), name=name, kind=kind, text=body, automation='reference',
                  source=source(file, line=line))
    if kind == 'trait':
        record.update(benefitText=field('Benefit:'), drawbackText=field('Drawback:'),
                      specialText=field('Special:'))
    else:
        record.update(effectText=field('Effect:'), specialText=field('Special:'))
    return record


_SPEED_COLUMNS_ORDER = (15, 20, 30, 40)


def influencing_attitudes_catalog():
    """SKILLS.txt's Influencing NPC Attitudes: the DC matrix and the behavior
    rows, plus the action-time and rushed-check prose."""
    text = lines('SKILLS.txt')
    header = text.index('Table: Influencing NPC Attitudes')
    order = ['Hostile', 'Unfriendly', 'Indifferent', 'Friendly', 'Helpful']
    matrix, row_order = {}, []
    for offset in range(header + 1, min(header + 14, len(text))):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if cells and cells[0] in order and len(cells) == 6:
            row_order.append(cells[0])
            for target, cell in zip(order, cells[1:]):
                if cell == '\u2014':
                    dc = None
                elif cell.startswith('Less than '):
                    dc = None
                else:
                    dc = int(cell)
                matrix.setdefault(cells[0], {})[target] = dict(
                    dc=dc, cellText=cell)
    if row_order != order:
        raise ValueError(f'The attitude matrix rows are out of order: {row_order}')
    # The 'Less than N' cells: no check reaches that attitude (it is already
    # the current one, or the attitude cannot be lowered). Preserve verbatim.
    for current, targets in matrix.items():
        for target, cell in targets.items():
            if cell['cellText'].startswith('Less than '):
                cell['unreachable'] = True
    actions_header = text.index('Table: NPC Attitude Actions')
    behaviors = {}
    for offset in range(actions_header + 1, min(actions_header + 8, len(text))):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if cells and cells[0] in order and len(cells) == 3:
            behaviors[cells[0].casefold()] = dict(means=cells[1], possibleActions=cells[2],
                                                  source=source('SKILLS.txt', line=offset + 1))
    if set(behaviors) != {name.casefold() for name in order}:
        raise ValueError(f'The attitude behavior rows are incomplete: {sorted(behaviors)}')
    action_line = next(i for i, row in enumerate(text, 1)
                       if row.startswith('Action: Changing others\' attitudes with Diplomacy'))
    rushed_line = next(i for i, row in enumerate(text, 1)
                       if 'A rushed Diplomacy check can be made as a full-round action' in row)
    return dict(orderedAttitudes=order, matrix=matrix, behaviorsById=behaviors,
                actionText=text[action_line - 1], rushedText=text[rushed_line - 1],
                rushedPenalty=-10,
                source=source('SKILLS.txt', line=header + 1))


def knowledge_identification_catalog():
    """SKILLS.txt's Knowledge monster identification: DC = 10 + HD, one more
    piece of useful information per 5 points over the DC."""
    text = lines('SKILLS.txt')
    line = next(i for i, row in enumerate(text, 1)
                if 'the DC of such a check equals 10 + the monster' in row)
    return dict(dcBase=10, dcPerHitDie=1, oneMorePiecePer=5, text=text[line - 1],
                source=source('SKILLS.txt', line=line))


def overland_movement_catalog():
    """MOVEMENT & TRAVEL.txt's four tables: tactical/overland distances, the
    terrain multipliers, the hampered-movement costs, and mounts & vehicles
    with the downstream-current prose."""
    text = lines('MOVEMENT & TRAVEL.txt')
    speed_header = text.index('Table: MOVEMENT AND DISTANCE')
    speeds = {}
    mode = None
    for offset in range(speed_header + 1, text.index('Table: TERRAIN AND OVERLAND MOVEMENT')):
        row = text[offset]
        if row.endswith('(Tactical)') or row.endswith('(Local)') or row.endswith('(Overland)'):
            mode = row.casefold()
            continue
        cells = [cell.strip() for cell in row.split('\t')]
        if mode and len(cells) == 5 and cells[0] in ('Walk', 'Hustle', 'Run (x3)', 'Run (x4)', 'Run'):
            speeds.setdefault(mode, {})[cells[0].split(' (')[0].casefold()] = dict(
                bySpeedFt={str(ft): float(_movement_fraction(cell))
                           for ft, cell in zip(_SPEED_COLUMNS_ORDER, cells[1:])},
                source=source('MOVEMENT & TRAVEL.txt', line=offset + 1))
    terrain_header = text.index('Table: TERRAIN AND OVERLAND MOVEMENT')
    terrain = []
    for offset in range(terrain_header + 1, text.index('Table: HAMPERED MOVEMENT')):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if len(cells) == 4 and cells[1].startswith('x'):
            terrain.append(dict(terrain=cells[0],
                                multiplier={'highway': _movement_fraction(cells[1]),
                                            'road-or-trail': _movement_fraction(cells[2]),
                                            'trackless': _movement_fraction(cells[3])},
                                source=source('MOVEMENT & TRAVEL.txt', line=offset + 1)))
    hampered_header = text.index('Table: HAMPERED MOVEMENT')
    hampered = []
    for offset in range(hampered_header + 1, text.index('Table: MOUNTS AND VEHICLES')):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if len(cells) == 3 and (cells[1] == '\u2014' or cells[1].startswith('x')):
            hampered.append(dict(condition=cells[0],
                                 additionalCost=None if cells[1] == '\u2014' else _movement_fraction(cells[1]),
                                 special=None if cells[2] == '\u2014' else cells[2],
                                 source=source('MOVEMENT & TRAVEL.txt', line=offset + 1)))
    vehicles_header = text.index('Table: MOUNTS AND VEHICLES')
    mounts, section = [], None
    for offset in range(vehicles_header + 1, len(text)):
        row = text[offset]
        if row.startswith('Mount (carrying load)') or row == 'Vehicle' or row == 'Ship':
            section = row
            continue
        if row.startswith('Table: '):
            break
        if not row or '\t' not in row or not section:
            continue
        cells = [cell.strip() for cell in row.split('\t')]
        if cells and not cells[0]:
            cells = cells[1:]  # the section's rows all lead with a tab
        if len(cells) not in (3, 4) or not cells[0]:
            continue
        special = None if len(cells) == 3 or cells[3] == '\u2014' else cells[3]
        mounts.append(dict(kind=section.split(' (')[0].casefold(), name=cells[0],
                           perHourMiles=_movement_fraction(cells[1]),
                           perDayMiles=_movement_fraction(cells[2]), special=special,
                           source=source('MOVEMENT & TRAVEL.txt', line=offset + 1)))
    for row in terrain:
        row['multiplier'] = {key: float(value) for key, value in row['multiplier'].items()}
    for row in hampered:
        row['additionalCost'] = None if row['additionalCost'] is None else float(row['additionalCost'])
    for row in mounts:
        row['perHourMiles'], row['perDayMiles'] = float(row['perHourMiles']), float(row['perDayMiles'])
    return dict(speeds=speeds, terrainById={row['terrain'].casefold(): row for row in terrain},
                hamperedById={row['condition'].casefold(): row for row in hampered},
                mountsAndVehicles=mounts,
                source=source('MOVEMENT & TRAVEL.txt', line=speed_header + 1))


def _movement_fraction(cell):
    """'x1', 'x3/4', 'x1/2', '1/2 mile', '1-1/2 miles', '6 miles' -> Fraction."""
    text = cell.replace('x', '').replace('miles', '').replace('mile', '').replace('ft.', '').replace(',', '').strip()
    for whole in ('1-1/2', '2-1/2', '3-1/2'):
        if text == whole:
            whole_value, _, fraction = whole.partition('-')
            numerator, _, denominator = fraction.partition('/')
            return int(whole_value) + Fraction(int(numerator), int(denominator))
    if text == '\u2014':
        return Fraction(0)
    numerator, _, denominator = text.partition('/')
    return Fraction(int(numerator.strip()), int(denominator.strip()) if denominator else 1)


def illumination_catalog():
    """MOVEMENT & TRAVEL.txt's light-source table: objects and spells with
    bright/shadowy radii, durations, and the special notes (the bullseye
    cone)."""
    text = lines('MOVEMENT & TRAVEL.txt')
    header = text.index('Table: LIGHT SOURCES AND ILLUMINATION')
    sources, kind = {}, None
    for offset in range(header + 1, min(header + 16, len(text))):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if cells[0] == 'Object' or cells[0] == 'Spell':
            kind = cells[0].casefold()
            continue
        if kind is None or len(cells) < 5:
            continue
        cone = 'cone' in cells[1].casefold()
        bright = None if cells[1].startswith('n/a') else _radius_ft(cells[1])
        special = None if cells[4] == '\u2014' else cells[4]
        # The footnote digit rides the printed name ('Lantern, bullseye2');
        # the id carries the bare name and the footnote moves into it.
        name = re.sub(r'\d+$', '', cells[0]).strip()
        footnote = cells[0][len(name):] or None
        sources[slug(name)] = dict(kind=kind, name=name, footnote=footnote, brightRadiusFt=bright,
                                       shadowyRadiusFt=_radius_ft(cells[2]),
                                       durationText=cells[3], cone=cone,
                                       special=special,
                                       source=source('MOVEMENT & TRAVEL.txt', line=offset + 1))
    return dict(sourcesById=sources, source=source('MOVEMENT & TRAVEL.txt', line=header + 1))


def _radius_ft(cell):
    match = re.match(r'^([\d.]+)\s*ft', cell.replace('-ft. cone', ' ft.'))
    if match is None:
        raise ValueError(f'Unrecognised light radius: {cell!r}')
    return float(match.group(1))


def vital_statistics_catalog(race_names, class_ids):
    """VITAL STATISTICS.txt: random starting ages (the columns parsed from
    the table's own header), the aging steps, and random heights and weights
    per race and gender. Races outside the tables stay absent — the caller
    is never guessed for."""
    text = lines('VITAL STATISTICS.txt')
    ages_header = text.index('Table: Random Starting Ages')
    header_line = next(i for i in range(ages_header, ages_header + 4)
                       if text[i].startswith('Race\t'))
    header_cells = [cell.strip() for cell in text[header_line].split('\t')]
    if header_cells[0] != 'Race':
        raise ValueError(f'Unexpected starting-ages header: {text[header_line]!r}')
    class_columns = tuple(tuple(part.strip().casefold() for part in cell.split(', '))
                          for cell in header_cells[2:] if cell)
    unknown = {class_id for column in class_columns for class_id in column} - set(class_ids)
    if unknown:
        raise ValueError(f'Starting-age column classes missing from the corpus: {sorted(unknown)}')
    if any(len(column) < 1 for column in class_columns):
        raise ValueError(f'An age column carries no classes: {class_columns}')
    ages = {}
    for offset in range(ages_header + 1, min(ages_header + 12, len(text))):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if not cells or not cells[0]:
            continue
        name = cells[0].casefold()
        if name not in race_names:
            continue
        if len(cells) != 5:
            raise ValueError(f'Malformed starting-age row for {name}: {text[offset]!r}')
        adulthood = int(re.match(r'^(\d+) years$', cells[1]).group(1))
        ages[name] = dict(adulthoodYears=adulthood,
                                     columnDiceByColumn=list(cell for cell in cells[2:]),
                                     source=source('VITAL STATISTICS.txt', line=offset + 1))
    aging_header = text.index('Table: Aging Effects')
    aging = {}
    for offset in range(aging_header + 1, aging_header + 12):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if not cells or not cells[0] or cells[0].casefold() not in ages:
            continue
        if len(cells) != 5:
            raise ValueError(f'Malformed aging row for {cells[0]}: {text[offset]!r}')
        def _years(cell):
            return int(re.match(r'^(\d+) years$', cell).group(1))
        aging[cells[0].casefold()] = dict(
            middleAgeYears=_years(cells[1]), oldYears=_years(cells[2]),
            venerableYears=_years(cells[3]), maximumAgeDice=cells[4],
            source=source('VITAL STATISTICS.txt', line=offset + 1))
    step_lines = [i for i, row in enumerate(text, 1) if re.match(r'^At \w+ age,', row)]
    if len(step_lines) != 3:
        raise ValueError(f'Expected three aging-step lines, found {step_lines}')
    steps = []
    for line_no in step_lines:
        match = re.match(r'^At (\w+ age), \u2013(\d) to Str, Dex, and Con; \+(\d) to Int, Wis, and Cha\.$',
                         text[line_no - 1])
        steps.append(dict(stage=match.group(1).casefold(), physicalPenalty=int(match.group(2)),
                          mentalBonus=int(match.group(3)),
                          source=source('VITAL STATISTICS.txt', line=line_no)))
    height_header = text.index('Table: Random Height and Weight')
    heights = {}
    for offset in range(height_header + 1, min(height_header + 20, len(text))):
        cells = [cell.strip() for cell in text[offset].split('\t')]
        if len(cells) != 5 or ',' not in cells[0]:
            continue
        race, _, gender = cells[0].partition(', ')
        key = race.casefold() + ':' + gender.casefold()
        base_match = re.match(r"^(\d+)'\s*(\d+)", cells[1])
        if base_match is None:
            raise ValueError(f'Unrecognised base height: {cells[1]!r}')
        heights[key] = dict(baseHeightInches=int(base_match.group(1)) * 12 + int(base_match.group(2)),
                            heightDice=cells[2].lstrip('+'),
                            baseWeightLb=float(re.match(r'^([\d.]+) lb\.$', cells[3]).group(1)),
                            weightMultiplier=_weight_multiplier(cells[4]),
                            source=source('VITAL STATISTICS.txt', line=offset + 1))
    return dict(startingAgesByRaceId=ages, agingByRaceId=aging, agingSteps=steps,
                heightAndWeightById=heights,
                classColumns=[list(column) for column in class_columns],
                source=source('VITAL STATISTICS.txt', line=ages_header + 1))


def _weight_multiplier(cell):
    match = re.match(r'^x\s*(?:\(([1-3]d\d)\)\s*lb\.|1 lb\.)$', cell)
    if match is None:
        raise ValueError(f'Unrecognised weight multiplier: {cell!r}')
    return match.group(1) or '0'


def character_traits():
    for name, line, body in _variant_sections('TRAITS.txt', 'TRAIT DESCRIPTIONS'):
        yield _variant_record('trait', 'TRAITS.txt', name, line, body)


def character_flaws():
    for name, line, body in _variant_sections('FLAWS.txt', 'FLAW DESCRIPTIONS'):
        yield _variant_record('flaw', 'FLAWS.txt', name, line, body)


def reputation_feat_records():
    """REPUTATION.txt's Low Profile and Renown as standard feat records.

    The canon lives outside FEATS.txt, so the bake injects them into the main
    feat pipe: the standard record shape, categoryIds empty (the canon's
    '(General)' carries no semantic tag in categoriesById), and a variantId
    binding each to the reputation variant. Every field anchors on its canon
    line, and each Benefit's amount parses from the canon text — signs are
    never hardcoded.
    """
    text = lines('REPUTATION.txt')
    block_start = text.index('REPUTATION-BASED FEATS')
    blocks, current = {}, None
    for offset in range(block_start + 1, len(text)):
        row = text[offset]
        named = re.match(r'^(Low Profile|Renown) \(General\)$', row)
        if named:
            current = named.group(1)
            blocks[current] = dict(nameLine=offset + 1)
            continue
        if current is None or not row:
            continue
        block = blocks[current]
        if row.startswith('Benefit: '):
            block['benefitLine'] = offset + 1
            block['benefit'] = row[len('Benefit: '):]
        elif row.startswith('Special: '):
            block['specialLine'] = offset + 1
            block['special'] = row[len('Special: '):]
        elif 'description' not in block:
            block['description'] = row
    for name, block in blocks.items():
        missing = {'nameLine', 'benefitLine', 'benefit', 'specialLine', 'special', 'description'} - set(block)
        if missing:
            raise ValueError(f'The {name} block in REPUTATION.txt is missing {sorted(missing)}')
    records = []
    for name, block in blocks.items():
        if block['benefit'].startswith('Increase your reputation bonus by'):
            amount = 3
        elif block['benefit'].startswith('Reduce your reputation bonus by'):
            amount = -3
        else:
            raise ValueError(f'Unrecognised reputation-feat Benefit: {block["benefit"]!r}')
        records.append(dict(
            id=slug(name), name=name.upper(), category='GENERAL', categoryIds=[], epic=False,
            variantId='reputation', benefitAmount=amount, benefitText=block['benefit'],
            text='\n\n'.join((block['description'], f"Benefit: {block['benefit']}",
                              f"Special: {block['special']}")),
            prerequisites={'text': '', 'allOf': []},
            selection=dict(repeatable=False, maxTakes=1, stacksWithSelf=False,
                           distinctChoice=False, choiceKey=None, evidence=None,
                           choiceNeedsReview=False),
            source=source('REPUTATION.txt', line=block['nameLine'])))
    return records


def variant_registry():
    """The opt-in campaign variants the machines gate on, verbatim-named.

    A variant token reaching a machine (traits_flaws' campaign_variants, the
    sheet's campaign_variants input) must be registered here; an unknown token
    fails closed instead of silently disabling a gate.
    """
    traits_text = lines('TRAITS.txt')
    complex_line = next((i for i, row in enumerate(traits_text, 1)
                         if row == 'This trait is available only if your campaign includes '
                         'the complex skill checks variant.'), None)
    reputation_text = lines('REPUTATION.txt')
    reputation_line = next((i for i, row in enumerate(reputation_text, 1)
                            if row.startswith('In this system, every character gains a reputation')), None)
    if complex_line is None or reputation_line is None:
        raise ValueError('A variant-declaring canon line is missing: complex skill checks '
                         f'({complex_line}), reputation ({reputation_line})')
    return {
        'reputation': dict(id='reputation', name='Reputation', text=reputation_text[reputation_line - 1],
                           source=source('REPUTATION.txt', line=reputation_line)),
        'complex-skill-checks': dict(id='complex-skill-checks', name='Complex Skill Checks',
                                     text=traits_text[complex_line - 1],
                                     source=source('TRAITS.txt', line=complex_line)),
    }


def reputation_catalog(class_ids, skill_ids):
    """REPUTATION.txt: the per-class score table, the check composition, the
    recognition effects, and the two reputation feats, each with its source."""
    text = lines('REPUTATION.txt')
    heading = text.index('Table: Reputation Scores')
    footnotes = {}
    for offset in range(heading + 1, heading + 12):
        match = re.match(r'^(\d)\. Use column ([A-D]) for (.+) levels\.$', text[offset])
        if match:
            for name in re.split(r', and | and |, ', match.group(3)):
                footnotes[name.casefold()] = match.group(2)
    columns_by_class_id = {name.replace(' ', '-'): column for name, column in footnotes.items()}
    unknown = set(columns_by_class_id) - set(class_ids)
    if unknown:
        raise ValueError(f'Reputation footnote classes missing from the corpus: {sorted(unknown)}')
    scores_by_column_id = {column: [] for column in 'ABCD'}
    table_line = None
    for offset, row in enumerate(text[heading + 1:], heading + 2):
        if re.match(r'^\d+(?:st|nd|rd|th)\t', row):
            table_line = table_line or offset + 1
            cells = row.split('\t')
            if len(cells) != 5:
                raise ValueError(f'Malformed reputation table row: {row!r}')
            for column, cell in zip('ABCD', cells[1:]):
                scores_by_column_id[column].append(int(cell))
    if any(len(scores) != 20 for scores in scores_by_column_id.values()):
        raise ValueError('Table: Reputation Scores does not carry twenty levels')
    famous_line = next(i for i, row in enumerate(text, 1) if row.startswith('Character is famous,'))
    circle_line = next(i for i, row in enumerate(text, 1) if row.startswith("NPC or monster is part of character's"))
    small_line = next(i for i, row in enumerate(text, 1) if row.startswith('Character has some small amount of fame'))
    dc_line = next(i for i, row in enumerate(text, 1) if row.startswith('The standard DC of a reputation check is 25.'))
    positive_line = next(i for i, row in enumerate(text, 1) if 'has a positive opinion' in row)
    negative_line = next(i for i, row in enumerate(text, 1) if 'has a negative opinion' in row)
    composition_line = next(i for i, row in enumerate(text, 1) if row.startswith("1d20 + the character's reputation bonus"))
    knowledge_line = next(i for i, row in enumerate(text, 1) if 'substitute a Knowledge skill bonus' in row)
    identity_line = next(i for i, row in enumerate(text, 1) if 'tracks reputation separately for his true identity' in row)
    masked_line = next(i for i, row in enumerate(text, 1) if "doesn't affect his reputation score" in row)
    footnote_line = next(i for i, row in enumerate(text, 1) if row.startswith('1. Use column A for commoner levels.'))
    positive_skill_ids = ['bluff', 'diplomacy', 'gather-information', 'perform']
    negative_skill_ids = ['bluff', 'intimidate']
    missing = (set(positive_skill_ids) | set(negative_skill_ids)) - set(skill_ids)
    if missing:
        raise ValueError(f'Reputation opinion skills missing from the corpus: {sorted(missing)}')

    situational_by_id = {
        'famous': dict(amount=10, text=text[famous_line - 1], source=source('REPUTATION.txt', line=famous_line)),
        'profession-or-social-circle': dict(amount=5, text=text[circle_line - 1], source=source('REPUTATION.txt', line=circle_line)),
        'small-fame': dict(amount=2, text=text[small_line - 1], source=source('REPUTATION.txt', line=small_line)),
    }
    # The canon's own worked example anchors the parse: an 8th-level
    # barbarian/6th-level cleric has +3, rising to +4 only with a 7th cleric
    # level (REPUTATION.txt's multiclass paragraph).
    if (scores_by_column_id['B'][7] + scores_by_column_id['C'][5] != 3
            or scores_by_column_id['B'][7] + scores_by_column_id['C'][6] != 4):
        raise ValueError("Table: Reputation Scores does not reproduce the canon's multiclass example")
    return dict(
        scoresByColumnId=scores_by_column_id,
        scoresTableSource=source('REPUTATION.txt', line=table_line),
        columnsByClassId=columns_by_class_id,
        footnoteSource=source('REPUTATION.txt', line=footnote_line),
        check=dict(die='1d20', standardDc=25,
                   compositionText=text[composition_line - 1],
                   knowledgeSubstitutesForInt=True,
                   knowledgeSubstitutionText=text[knowledge_line - 1],
                   situationalModifiersById=situational_by_id,
                   source=source('REPUTATION.txt', line=dc_line)),
        recognition=dict(recognizerMinimumInt=5,
                         positiveOpinionSkillIds=positive_skill_ids,
                         negativeOpinionSkillIds=negative_skill_ids,
                         positiveOpinionText=text[positive_line - 1],
                         negativeOpinionText=text[negative_line - 1],
                         recognizerOnly=True,
                         source=source('REPUTATION.txt', line=positive_line)),
        identities=dict(trackedSeparatelyPerIdentity=True,
                        maskedAccomplishmentsMoveNoScore=True,
                        identityText=text[identity_line - 1],
                        maskedText=text[masked_line - 1],
                        source=source('REPUTATION.txt', line=identity_line)))


def equipment():
    file = 'MUNDANE ITEMS.txt'
    gear = {}
    for line, row in table(file, 'MUNDANE ITEMS'):
        name, category, price, weight = row
        key = 'gear:' + slug(name)
        if key in gear:
            original = gear[key]
            if original['raw'][1:] != row[1:]:
                raise ValueError(f'Conflicting gear rows: {key}')
            original.setdefault('aliases', []).append({'name': name, 'source': source(file, line=line)})
        else:
            gear[key] = dict(id=key, name=name, kind='gear', category=category, priceCp=copper(price + ' gp'),
                             weightLb=number(weight), source=source(file, line=line), raw=row)
    # Mount and vehicle slot stamping (campaign ruling, 2026-12-06): the tack
    # and transport the corpus carries occupies the mount-slot relation —
    # saddles and saddlebags on the mount's saddle, the bridle on 'bridle',
    # the yoke on 'yoke', and the pulled vehicles on 'vehicle'. The hooves
    # and barding slots exist for the magic footwear (the horseshoes) and
    # for future barding composition.
    mount_gear_slots = {
        'gear:saddle-military': 'saddle', 'gear:saddle-pack': 'saddle',
        'gear:saddle-riding': 'saddle', 'gear:saddle-exotic-military': 'saddle',
        'gear:saddle-exotic-pack': 'saddle', 'gear:saddle-exotic-riding': 'saddle',
        'gear:saddlebags': 'saddle', 'gear:bit-bridle': 'bridle',
        'gear:yoke-and-accessories': 'yoke',
        'gear:cage-wagon-common': 'vehicle', 'gear:cage-wagon-grand': 'vehicle',
        'gear:caravan-wagon-common': 'vehicle', 'gear:caravan-wagon-fancy': 'vehicle',
        'gear:carriage': 'vehicle', 'gear:cart': 'vehicle', 'gear:covered-cart': 'vehicle',
        'gear:performer-s-cart-common': 'vehicle', 'gear:performer-s-cart-fancy': 'vehicle',
        'gear:sideshow-cart': 'vehicle', 'gear:sled': 'vehicle',
        'gear:sled-covered': 'vehicle', 'gear:tent-wagon': 'vehicle', 'gear:wagon': 'vehicle',
    }
    missing = sorted(key for key in mount_gear_slots if key not in gear)
    if missing:
        raise ValueError(f'Mount-slot stamping lost its corpus rows: {missing}')
    for key, slot in mount_gear_slots.items():
        gear[key]['allowedSlotIds'] = [slot]
    yield from gear.values()
    file = 'ARMOR.txt'
    for line, row in table(file, 'Table: Armor and Shields'):
        name, cost, ac, dex, check, failure, speed30, speed20, weight, category = row
        yield dict(id='armor:' + slug(name), name=name, kind={'Shield': 'shield', 'Extra': 'armor-extra'}.get(category, 'armor'),
                   category=category, priceCp=copper(cost), weightLb=number(weight, ' lb.'),
                   armorClassBonus=number(ac), maxDexBonus=number(dex), armorCheckPenalty=number(check),
                   arcaneSpellFailurePercent=number(failure, '%'), speedByBaseFt={'30': number(speed30, ' ft.'), '20': number(speed20, ' ft.')},
                   raw=row, source=source(file, line=line),
                   **({'additionForKind': 'armor' if name == 'Armor spikes' else 'shield'}
                      if name in ('Armor spikes', 'Shield spikes') else {}))
    file = 'WEAPONS.txt'
    profiles = {
        'unarmed-strike': {'kind': 'intrinsic', 'fallbackWhenNoWeaponEquipped': True},
        'shield-light': {'kind': 'equipment-attack', 'hostItemIds': ['armor:shield-light-wooden', 'armor:shield-light-steel']},
        'shield-heavy': {'kind': 'equipment-attack', 'hostItemIds': ['armor:shield-heavy-wooden', 'armor:shield-heavy-steel']},
        'spiked-armor': {'kind': 'equipment-attack', 'hostKind': 'armor', 'requiredAdditionId': 'armor:armor-spikes'},
    }
    for size in ('light', 'heavy'):
        profiles['spiked-shield-' + size] = dict(profiles['shield-' + size], requiredAdditionId='armor:shield-spikes')
    for proficiency in ('Simple', 'Martial', 'Exotic'):
        for line, row in table(file, f'Table: {proficiency} Weapons'):
            name, cost, small, medium, critical, range_, weight, damage, category, special = row
            profile = profiles.get(slug(name))
            yield dict(id='weapon:' + slug(name), name=name, kind='ammunition' if category == 'Ammunition' else 'weapon',
                       proficiency=proficiency.lower(), category=category, priceCp=copper(cost), weightLb=number(weight, ' lb.'),
                       damageDice={'small': small, 'medium': medium}, critical=critical, rangeIncrementFt=number(range_, ' ft.'),
                       damageType=damage, physicalDamage=physical_profile(damage), special=special, raw=row, source=source(file, line=line),
                       **({'attackProfile': dict(profile, carriedSeparately=False)} if profile else {}))


def advancement(file, keys):
    for i, line in enumerate(lines(file), 1):
        cells = [cell.strip() for cell in line.split('\t')]
        if match := re.fullmatch(r'(\d+)(?:st|nd|rd|th)-(\d+)(?:st|nd|rd|th)', cells[0]):
            assert len(cells) == len(keys) + 2, (file, line)
            yield dict(minEffectiveLevel=int(match[1]), maxEffectiveLevel=int(match[2]),
                       **dict(zip(keys, map(number, cells[1:-1]))), special=cells[-1], source=source(file, line=i))


def creatures():
    for file in ('FAMILIARS.txt', 'ANIMAL COMPANIONS.txt', 'ALTERNATIVE ANIMAL COMPANIONS.txt'):
        text = lines(file)
        minimum, adjustment = 1, 0
        blocks = []
        for i, line in enumerate(text):
            if tier := re.fullmatch(r'(\d+)th Level or Higher \(Level ([\u2013-]\d+)\)', line):
                minimum, adjustment = (signed_int(group) for group in tier.groups())
            if line != 'Hit Dice' or i < 4:
                continue
            name_index = i - 2
            classification = None
            if text[name_index].startswith('Monster Manual'):
                name_index -= 2
            size_pattern = r'(Fine|Diminutive|Tiny|Small|Medium|Large|Huge|Gargantuan|Colossal)\s'
            if re.match(size_pattern, text[name_index]):
                classification = text[name_index]
                name_index -= 2
            name = text[name_index].strip()
            if not name or text[name_index + 1].strip():
                raise ValueError((file, i + 1, 'Unrecognized stat block'))
            scores = {}
            for j in range(i + 1, len(text) - 1):
                if text[j] == 'Hit Dice':
                    break
                if text[j] in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA'):
                    scores[text[j].lower()] = number(text[j + 1].strip())
                    if len(scores) == 6:
                        break
            blocks.append((name_index, dict(id=slug(name), name=name,
                       role='familiar' if file == 'FAMILIARS.txt' else 'animal-companion',
                       classification=classification, size=classification.split()[0].lower() if classification else None, hitDiceText=text[i + 1].strip(), abilityScores=scores,
                       minimumMasterLevel=minimum, effectiveLevelAdjustment=adjustment,
                       source=source(file, line=name_index + 1), automation='partial')))
        for i, (start, record) in enumerate(blocks):
            end = blocks[i + 1][0] if i + 1 < len(blocks) else len(text)
            record['statBlockText'] = '\n'.join(
                line for line in text[start:end] if not re.fullmatch(r'\d+th Level or Higher \(Level [\u2013-]\d+\)', line)).strip()
            if file == 'ALTERNATIVE ANIMAL COMPANIONS.txt':
                requirements = re.search(r'^Minimum Effective Druid Level\n\s+(\d+)\nCompanion Level Adjustment\n\s+([\u2013-]\d+)',
                                         record['statBlockText'], re.M)
                if not requirements or tuple(map(signed_int, requirements.groups())) != (
                        record['minimumMasterLevel'], record['effectiveLevelAdjustment']):
                    raise ValueError(f"Alternative companion requirement conflicts with tier: {record['id']}")
                record['minimumEffectiveDruidLevel'] = record.pop('minimumMasterLevel')
            if record['id'] in ('horse-light', 'horse-heavy', 'pony'):
                capacity_line = next(i for i in range(start, end) if text[i].startswith('Carrying Capacity:'))
                record['carryingCapacity'] = dict(capacity_from_prose(text[capacity_line]),
                                                  source=source(file, line=capacity_line + 1))
            if speed := re.search(r'^Speed\n[ \t]+([^\n]+)', record['statBlockText'], re.M):
                for mode in ('climb', 'swim'):
                    if movement := re.search(rf'\b{mode} (\d+) ft', speed[1], re.I):
                        record[f'{mode}SpeedFt'] = int(movement[1])
            yield record


# Explicit bounds for multi-paragraph features; unlisted end means one source line.
CLASS_TEXT_BOUNDS = {
    'druid': {'wild-shape': ('Wild Shape (Su):', 'A Thousand Faces (Su):')},
    'epic-druid': {'animal-companion': ('Animal Companion:', 'Wild Shape:')},
    'epic-ranger': {'animal-companion': ('Animal Companion:', 'Favored Enemy (Ex):')},
    'bard': {'suggestion': ('Suggestion (Sp):', 'Inspire Greatness (Su):')},
    'epic-sorcerer': {'familiar': ('Familiar:', None)},
    'epic-wizard': {'familiar': ('Familiar:', None)},
    'monk': {'diamond-soul': ('Diamond Soul (Ex):', None),
             'quivering-palm': ('Quivering Palm (Su):', None)},
    'archmage': {'arcane-fire': ('Arcane Fire (Su):', None)},
    'dragon-disciple': {'claws-and-bite': ('Claws and Bite (Ex):', 'Ability Boost (Ex):')},
    'hierophant': {'blast-infidel': ('Blast Infidel (Su):', 'Divine Reach (Su):'),
                   'faith-healing': ('Faith Healing (Su):', None)},
    **{key: {'weapon-and-armor-proficiency': ('Weapon and Armor Proficiency:', None)}
       for key in ('aristocrat', 'warrior', 'arcane-archer', 'blackguard', 'dwarven-defender')},
}


# Abilities whose transcribed gainedLevel lagged the level where the class table
# first lists them. Each correction is anchored to the source line that fixes the
# level; audit_core.classAbilityGainedLevelDrift keeps the pair honest from now on.
GAINED_LEVEL_CORRECTIONS = {
    ('paladin', 'smite-evil'): (1, ('PALADIN.txt', 'smite evil 1/day')),
    ('bard', 'inspire-courage'): (1, ('BARD.txt', 'inspire courage +1')),
    ('bard', 'inspire-greatness'): (9, ('BARD.txt', 'Inspire Greatness (Su): A bard of 9th level')),
    ('monk', 'flurry-of-blows'): (1, ('MONK.txt', 'Bonus feat, flurry of blows')),
    ('monk', 'ac-bonus'): (1, ('MONK.txt', 'AC Bonus (Ex): When unarmored')),
    ('arcane-trickster', 'ranged-legerdemain'): (1, ('Prestige Class ARCANE TRICKSTER.txt', 'Ranged legerdemain 1/day')),
    ('blackguard', 'smite-good'): (2, ('Prestige Class BLACKGUARD.txt', 'Dark blessing, smite good 1/day')),
    ('magewright', 'spell-mastery'): (1, ('NPC MAGEWRIGHT.txt', 'Spell mastery')),
    ('dwarven-defender', 'ac-bonus'): (1, ('Prestige Class DWARVEN DEFENDER.txt',
                                           'AC Bonus (Ex): The dwarven defender receives a dodge bonus')),
}


OBJECT_HP_TYPE_IDS = {
    'Light blade': 'light-blade', 'One-handed blade': 'one-handed-blade',
    'Two-handed blade': 'two-handed-blade', 'Light metal-hafted weapon': 'light-metal-hafted',
    'One-handed metal-hafted weapon': 'one-handed-metal-hafted',
    'Light hafted weapon': 'light-hafted', 'One-handed hafted weapon': 'one-handed-hafted',
    'Two-handed hafted weapon': 'two-handed-hafted', 'Projectile weapon': 'projectile',
    'Armor': 'armor', 'Buckler': 'buckler', 'Light wooden shield': 'light-wooden-shield',
    'Heavy wooden shield': 'heavy-wooden-shield', 'Light steel shield': 'light-steel-shield',
    'Heavy steel shield': 'heavy-steel-shield', 'Tower shield': 'tower-shield',
}


def object_hit_points_catalog():
    """Table: Common Armor, Weapon, and Shield Hardness and Hit Points (SPECIAL ATTACKS.txt)."""
    rows = lines('SPECIAL ATTACKS.txt')
    heading = next(i for i, line in enumerate(rows)
                   if line.strip() == 'Table: Common Armor, Weapon, and Shield '
                                      'Hardness and Hit Points')
    found, note = {}, None
    for i in range(heading + 1, len(rows)):
        cells = [cell.strip() for cell in rows[i].split('\t')]
        if not rows[i].strip():
            continue
        if rows[i].startswith('The hp value given is for Medium'):
            note = (rows[i].strip(), i + 1)
            break
        if cells[0] == 'Weapon or Shield':
            continue
        if cells[0] not in OBJECT_HP_TYPE_IDS:
            raise ValueError(f'Unmapped object type row: {cells[0]!r}')
        if cells[0] in found:
            raise ValueError(f'Duplicate object type row: {cells[0]!r}')
        hardness = int(cells[1]) if re.fullmatch(r'\d+', cells[1]) else cells[1]
        hp = int(cells[2]) if re.fullmatch(r'\d+', cells[2]) else cells[2]
        found[cells[0]] = (hardness, hp, i + 1)
    if set(found) != set(OBJECT_HP_TYPE_IDS) or note is None:
        raise ValueError('The object hit-points table is incomplete')
    by_type = {}
    for label, (hardness, hp, line_no) in found.items():
        entry = {'source': source('SPECIAL ATTACKS.txt', line=line_no)}
        if isinstance(hardness, int):
            entry.update(hardness=hardness, hitPoints=hp)
        else:
            entry.update(hardnessText=hardness, hitPointsText=hp)
        by_type[OBJECT_HP_TYPE_IDS[label]] = entry
    return {'byTypeId': by_type,
            'sizeNote': {'text': note[0], 'source': source('SPECIAL ATTACKS.txt', line=note[1])}}


SCROLL_MISHAP_IDS = (
    'uncontrolled-magical-energy', 'spell-strikes-user-or-ally', 'random-location-within-range',
    'contrary-effect-on-target', 'minor-bizarre-effect', 'innocuous-items-appear',
    'spell-has-delayed-effect',
)


def scroll_activation_catalog():
    """Scroll inscription activation and the mishap table (SCROLLS STAVES AND WANDS.txt, SKILLS.txt)."""
    ssw = lines('SCROLLS STAVES AND WANDS.txt')
    check_line = next(i for i, line in enumerate(ssw) if 'DC = scroll\'s caster level + 1' in line)
    for phrase in ('A natural roll of 1 always fails', 'DC 5 Wisdom check',
                   'she can automatically activate the spell without a check'):
        if phrase not in ssw[check_line]:
            raise ValueError(f'Missing scroll activation phrase: {phrase!r}')
    heading = next(i for i, line in enumerate(ssw) if line.startswith('Scroll Mishaps:'))
    paragraphs = []
    for i in range(heading + 1, len(ssw)):
        if not ssw[i].strip():
            continue
        if not ssw[i].startswith('    '):
            break
        paragraphs.append((ssw[i].strip(), i + 1))
    if len(paragraphs) != len(SCROLL_MISHAP_IDS):
        raise ValueError(f'Expected {len(SCROLL_MISHAP_IDS)} scroll mishaps, found {len(paragraphs)}')
    skills = lines('SKILLS.txt')
    umd_row = next(i for i, line in enumerate(skills) if line.startswith('Use a scroll\t'))
    if '20 + caster level' not in skills[umd_row]:
        raise ValueError('Missing the Use a scroll DC row')
    emulate = next(i for i, line in enumerate(skills) if 'check result minus 15' in line)
    lockout = next(i for i, line in enumerate(skills) if "for 24 hours." in line
                   and 'natural 1' in line)
    return {
        'source': source('SCROLLS STAVES AND WANDS.txt', line=check_line + 1),
        'defensiveActivationDcBase': 15,
        'casterLevelCheckDcText': "scroll's caster level + 1",
        'naturalOneAlwaysFails': True,
        'mishapAvoidance': {'dc': 5, 'ability': 'Wisdom',
                            'source': source('SCROLLS STAVES AND WANDS.txt', line=check_line + 1)},
        'mishapsById': {
            mishap_id: {'mishapId': mishap_id, 'text': text,
                        'source': source('SCROLLS STAVES AND WANDS.txt', line=line_no)}
            for mishap_id, (text, line_no) in zip(SCROLL_MISHAP_IDS, paragraphs)},
        'useMagicDevice': {
            'useScrollBaseDc': 20, 'abilityEmulationOffset': 15,
            'naturalOneLockout': {'amount': 24, 'unit': 'hour'},
            'sources': [source('SKILLS.txt', line=umd_row + 1),
                        source('SKILLS.txt', line=emulate + 1),
                        source('SKILLS.txt', line=lockout + 1)]},
    }


EXPERIENCE_ROW_LEVELS = (
    ('1st\u20133rd', 1, 3), ('4th', 4, 4), ('5th', 5, 5), ('6th', 6, 6), ('7th', 7, 7),
    ('8th', 8, 8), ('9th', 9, 9), ('10th', 10, 10), ('11th', 11, 11), ('12th', 12, 12),
    ('13th', 13, 13), ('14th', 14, 14), ('15th', 15, 15), ('16th', 16, 16),
    ('17th', 17, 17), ('18th', 18, 18), ('19th', 19, 19), ('20th', 20, 20),
)


def experience_awards_catalog():
    """Experience awards: Table 2-6 grid, procedure, and the DMG's award rules.

    EXPERIENCE AWARDS.txt (DMG pp. 36-41) is task-authorized agent intake
    (2026-12-14), transcribed from two printings of the 3.5 DMG and flagged
    for DM verification. Every row and cell is typed as printed; the printed
    exception rows (1st-3rd, 4th, 5th) are never smoothed into the general
    pattern, and unsupported cells stay unsupported.
    """
    rows = lines('EXPERIENCE AWARDS.txt')
    file = 'EXPERIENCE AWARDS.txt'

    def find_line(phrase, start=0):
        return next(i for i, line in enumerate(rows[start:], start) if phrase in line)

    def paragraph(phrase, start=0):
        i = find_line(phrase, start)
        return {'text': rows[i].strip(), 'source': source(file, line=i + 1)}

    # -- the procedure (six steps, transcribed as numbered paragraphs) ------
    proc_at = find_line('To determine the XP award for an encounter, follow these steps.')
    procedure = []
    for step in range(1, 7):
        i = find_line('%d. ' % step, proc_at)
        if not rows[i].startswith('%d. ' % step):
            raise ValueError('Experience step %d is not a numbered paragraph' % step)
        procedure.append({'step': step, 'text': rows[i].strip(),
                          'source': source(file, line=i + 1)})
    if [entry['step'] for entry in procedure] != list(range(1, 7)):
        raise ValueError('The experience procedure must number its six steps')

    # -- Table 2-6: Experience Point Awards (Single Monster) ---------------
    heading = find_line('Table: Experience Point Awards (Single Monster)')
    header = rows[heading + 1].split('\t')
    if header[:1] != ['Character Level'] or header[1:] != ['CR %d' % cr for cr in range(1, 21)]:
        raise ValueError('Unexpected Table 2-6 header: %r' % (header,))
    table_rows = []
    for label, min_level, max_level in EXPERIENCE_ROW_LEVELS:
        i = find_line(label + '\t', heading + 2)
        cells = rows[i].split('\t')
        if cells[0] != label or len(cells) != 21:
            raise ValueError('Malformed Table 2-6 row %r' % label)
        awards, unsupported = {}, []
        for cr, cell in enumerate(cells[1:], 1):
            cell = cell.strip()
            if cell in ('*', '**'):
                unsupported.append(str(cr))
            elif re.fullmatch(r'\d{1,3}(,\d{3})*', cell):
                awards[str(cr)] = int(cell.replace(',', ''))
            else:
                raise ValueError('Unmapped Table 2-6 cell %r at row %r CR %d' % (cell, label, cr))
        if not awards:
            raise ValueError('Table 2-6 row %r has no supported cells' % label)
        table_rows.append({'characterLevel': label, 'minLevel': min_level,
                           'maxLevel': max_level, 'awardsByCr': awards,
                           'unsupportedCrs': unsupported,
                           'source': source(file, line=i + 1)})
    # Printed anchors: the exception rows and the CR1 clamp are as printed.
    anchors = {(1, 1): 300, (1, 4): 1350, (3, 1): 300, (4, 3): 800, (5, 2): 500,
               (7, 1): 263, (13, 20): 46800, (20, 13): 500, (20, 20): 6000}
    for (level, cr), expected in anchors.items():
        row = next(r for r in table_rows if r['minLevel'] <= level <= r['maxLevel'])
        if row['awardsByCr'].get(str(cr)) != expected:
            raise ValueError('Table 2-6 anchor mismatch at level %d CR %d' % (level, cr))
    if [len(r['unsupportedCrs']) for r in table_rows][:2] != [10, 9]:
        raise ValueError('Table 2-6 unsupported cells moved')

    notes = [paragraph('Bold numbers indicate'),
             paragraph("* The table doesn't support XP for monsters"),
             paragraph("** The table doesn't support awards for encounters")]
    return {
        'source': source(file, line=proc_at + 1),
        'procedure': procedure,
        'participantsRule': paragraph('Only characters who take part in an encounter'),
        'summonsRule': paragraph('Do not award XP for creatures that enemies summon'),
        'fractionRule': paragraph('Some monsters are fractions of a Challenge Rating'),
        'fractionRuleExtension': paragraph('Campaign ruling: The printed rule extends'),
        'workedExample': dict(
            paragraph('Example: A party of five PCs'),
            partyLevels=[3, 4, 4, 4, 5],
            monsters=[{'count': 2, 'cr': '2'}, {'count': 1, 'cr': '3'}],
            xpPerCharacterByLevel={'3': 420, '4': 400, '5': 350}),
        'table': {
            'name': 'Experience Point Awards (Single Monster)',
            'rows': table_rows,
            'crAbove20Rule': paragraph('For monsters with CRs higher than 20'),
            'notes': notes,
        },
        'minMaxGuideline': paragraph('As a guideline, the minimum and maximum awards'),
        'trapChallengeRatings': dict(
            paragraphs=[paragraph('Traps vary considerably'),
                        paragraph('Overcoming the challenge of a trap')],
            damagePerCrStep='2d6', magicTrapBaseCr=1, maxCr=10,
            neverEncounteredXp=0,
            source=source(file, line=find_line('Challenge Ratings for Traps') + 1)),
        'modifyingAwards': {
            'source': source(file, line=find_line('Table: Modifying XP Awards') + 1),
            'rows': modifying_award_rows(rows, file),
            'elTwoOrLowerProportional': paragraph('Encounters of EL 2 or lower are the exception'),
            'caveats': [paragraph('Experience points drive the game'),
                        paragraph('Most encounters do not need modifying'),
                        paragraph('Bad rolls or poor choices'),
                        paragraph('Just because the PCs are worn down'),
                        paragraph('You can, of course, increase or decrease XP')],
        },
        'adHoc': {'paragraphs': [paragraph('Sometimes the XP table doesn\'t quite cover'),
                                 paragraph('An encounter so easy that it uses up none'),
                                 paragraph('You might decide that an EL 2 encounter')]},
        'storyAwards': {
            'intro': paragraph('Sometimes you may want to estimate experience point awards'),
            'noncombat': {'paragraphs': [paragraph('You could award experience points for solving a puzzle'),
                                         paragraph('Challenge Ratings for noncombat encounters'),
                                         paragraph('You might see such situations'),
                                         paragraph('In the end, this kind of story award')],
                          'maxCrRelativeToPartyLevel': 0},
            'missionGoals': {
                'paragraphs': [paragraph('Often an adventure has a mission or a goal'),
                               paragraph('Such rewards should be fairly large'),
                               paragraph('It\'s possible that in a single adventure'),
                               paragraph('Some players will want to set up personal goals'),
                               paragraph('Remember: A goal that\'s easy to accomplish')],
                'bounds': paragraph('Such rewards should be fairly large')},
            'roleplaying': {'paragraphs': [paragraph('A player who enjoys playing a role well'),
                                           paragraph('XP awards for roleplaying are purely ad hoc')],
                            'capPerCharacterLevelPerAdventure': 50},
            'handling': [paragraph('You can handle story awards in one of two ways'),
                         paragraph('The second way is to use standard awards'),
                         paragraph('Don\'t simply add story awards to standard awards')],
        },
        'deathAndExperience': paragraph('If a character takes part in an encounter, even if she dies'),
        'experiencePenalties': paragraph('Characters can lose experience points by casting certain spells'),
        'designNote': dict(paragraph('The experience point award for encounters is based on the concept'),
                           encountersPerLevel=13.33),
        'variants': [
            dict(id='free-form-experience', name='Free-Form Experience',
                 paragraphs=[paragraph('Instead of calculating experience points'),
                             paragraph('Alternatively, you could give out 300 XP times')]),
            dict(id='faster-or-slower-experience', name='Faster or Slower Experience',
                 paragraphs=[paragraph('You control the pace of character progress'),
                             paragraph('When modifying awards in this way')]),
        ],
    }


def modifying_award_rows(rows, file):
    heading = next(i for i, line in enumerate(rows)
                   if line == 'Table: Modifying XP Awards and Encounter Levels')
    expected = [
        ('Half as difficult', 'XP x 1/2', 'EL \u20132', -2),
        ('Significantly less difficult', 'XP x 2/3', 'EL \u20131', -1),
        ('Significantly more difficult', 'XP x 1-1/2', 'EL +1', 1),
        ('Twice as difficult', 'XP x 2', 'EL +2', 2),
    ]
    out = []
    for offset, (circumstance, xp_text, el_text, el_value) in enumerate(expected):
        cells = rows[heading + 2 + offset].split('\t')
        if cells != [circumstance, xp_text, el_text]:
            raise ValueError('Unmapped modifying-award row: %r' % (cells,))
        out.append({'circumstance': circumstance, 'xpAwardAdjustment': xp_text,
                    'elAdjustment': el_text, 'elAdjustmentValue': el_value,
                    'source': source(file, line=heading + 3 + offset)})
    return out


ENCOUNTER_COUNT_COLUMNS = ('1', '2', '3', '4', '5\u20136', '7\u20139', '10\u201312', 'mixedPair')

DIFFICULTY_DESCRIPTION_IDS = (
    ('Easy', 'easy'),
    ('Easy if Handled Properly', 'easy-if-handled-properly'),
    ('Challenging', 'challenging'),
    ('Very Difficult', 'very-difficult'),
    ('Overpowering', 'overpowering'),
)


def encounter_levels_catalog():
    """Encounter levels: Table 3-1 combination rules, Table 3-2 difficulty.

    ENCOUNTER LEVELS.txt (DMG pp. 48-50) is task-authorized agent intake,
    transcribed from two printings of the 3.5 DMG and verified against the
    DM's own hand transcription (2026-12-14). Cells are typed verbatim: CR
    options per count column, the Mixed Pair column, and the '19+' cell at
    EL 20. The printed ogre walkthrough carries its printed CR 2 (it predates
    the Monster Manual erratum that raised the ogre to CR 3); pending-rules.md
    records the flag.
    """
    rows = lines('ENCOUNTER LEVELS.txt')
    file = 'ENCOUNTER LEVELS.txt'

    def find_line(phrase, start=0):
        return next(i for i, line in enumerate(rows[start:], start) if phrase in line)

    def paragraph(phrase, start=0):
        i = find_line(phrase, start)
        return {'text': rows[i].strip(), 'source': source(file, line=i + 1)}

    heading = find_line('Table: Encounter Numbers')
    header = rows[heading + 1].split('\t')
    if (header[0] != 'Encounter Level' or header[1] != 'Number of Creatures: 1'
            or header[2:8] != list(ENCOUNTER_COUNT_COLUMNS[1:7]) or header[8] != 'Mixed Pair'):
        raise ValueError('Unexpected Table 3-1 header: %r' % (header,))
    table_rows = []
    for el in range(1, 21):
        cells = rows[heading + 1 + el].split('\t')
        if cells[0] != str(el) or len(cells) != 9:
            raise ValueError('Malformed Table 3-1 row %d' % el)
        for cell in cells[1:]:
            for option in cell.replace('+', ', ').split(', '):
                if option and not re.fullmatch(r'\d{1,2}(\+)?|1/\d', option):
                    raise ValueError('Unmapped Table 3-1 CR option %r' % option)
        table_rows.append({
            'encounterLevel': el,
            'creaturesByCount': dict(zip(ENCOUNTER_COUNT_COLUMNS,
                                        (cell.strip() for cell in cells[1:]))),
            'source': source(file, line=heading + 2 + el)})
    anchors = {(1, '2'): '1/2', (1, '7\u20139'): '1/8', (3, '4'): '1/2, 1',
               (4, '1'): '3, 4, 5', (5, '5\u20136'): '1', (7, '1'): '6, 7, 8',
               (12, '2'): '10', (20, '1'): '19+', (20, 'mixedPair'): '19+17'}
    for (el, column), expected in anchors.items():
        if table_rows[el - 1]['creaturesByCount'][column] != expected:
            raise ValueError('Table 3-1 anchor mismatch at EL %d column %r' % (el, column))

    difficulty_heading = find_line('Table: Encounter Difficulty')
    difficulty_header = rows[difficulty_heading + 1].split('\t')
    if difficulty_header != ['% of Total', 'Encounter', 'Description']:
        raise ValueError('Unexpected Table 3-2 header: %r' % (difficulty_header,))
    table_labels = ('Easy', 'Easy if handled properly', 'Challenging',
                    'Very difficult', 'Overpowering')
    difficulty_ids = [difficulty_id for _, difficulty_id in DIFFICULTY_DESCRIPTION_IDS]
    difficulty_rows = []
    for offset, (label, difficulty_id) in enumerate(zip(table_labels, difficulty_ids)):
        cells = rows[difficulty_heading + 2 + offset].split('\t')
        if (cells[1] != label or not re.fullmatch(r'\d+%', cells[0])
                or (cells[2] != 'Special (see below)' and not cells[2].startswith('EL'))):
            raise ValueError('Unmapped difficulty row: %r' % (cells,))
        difficulty_rows.append({'difficultyId': difficulty_id,
                                'percentOfTotal': int(cells[0].rstrip('%')),
                                'encounterDifficulty': cells[1],
                                'elRelativeToPartyLevel': cells[2],
                                'source': source(file, line=difficulty_heading + 3 + offset)})
    # The four derivable EL bands; 'Special' (easy if handled properly) has
    # no fixed EL and is a DM judgment call, so it gets no band.
    bands = {'easy': [None, -1], 'challenging': [0, 0],
             'very-difficult': [1, 4], 'overpowering': [5, None]}
    descriptions = []
    for label, difficulty_id in DIFFICULTY_DESCRIPTION_IDS:
        descriptions.append(dict(id=difficulty_id, name=label,
                                 **paragraph(label + ':')))
    return {
        'source': source(file, line=heading + 1),
        'intro': [paragraph("A monster's Challenge Rating (CR) tells you")],
        'multipleMonsters': {
            'balanceProcedure': paragraph('To balance an encounter with a party'),
            'example': paragraph('For example, suppose you want to send ogres'),
            'ogreErratumNote': paragraph('Campaign ruling: The ogre example above'),
            'reverseProcedure': paragraph('To determine the Encounter Level of a group')},
        'combinationRules': {
            'doublingProgression': dict(
                paragraph("In general, if a creature's Challenge Rating is two lower"),
                crDropPerDoubling=2, notForCrOneOrLower=True),
            'mixedPair': dict(paragraph('Mixed Pair: When dealing with a creature'),
                              crOffsetsFromEl=[1, 3]),
            'groupAsSingle': paragraph('In general, you can treat a group of creatures'),
            'fractional': paragraph("Some monsters' CRs are fractions"),
            'dozenLimit': dict(paragraph('Encounters with more than a dozen creatures'),
                               maxCount=12),
        },
        'table': {'name': 'Encounter Numbers', 'rows': table_rows},
        'whatsChallenging': {'paragraphs': [
            paragraph('So, what counts as a "challenge"?'),
            paragraph('An encounter with an Encounter Level (EL) equal'),
            paragraph('The party should be able to take on many more encounters')],
            'resourceShare': 0.2, 'encountersPerRestAtPartyLevel': 4},
        'difficulty': {
            'rows': difficulty_rows,
            'elBandsRelativeToPartyLevel': bands,
            'descriptions': descriptions,
            'source': source(file, line=difficulty_heading + 1),
        },
    }


EPIC_EXPERIENCE_ROW_LEVELS = [
    ('21st', 21), ('22nd', 22), ('23rd', 23), ('24th', 24), ('25th', 25),
    ('26th', 26), ('27th', 27), ('28th', 28), ('29th', 29), ('30th', 30),
    ('31st', 31), ('32nd', 32), ('33rd', 33), ('34th', 34), ('35th', 35),
    ('36th', 36), ('37th', 37), ('38th', 38), ('39th', 39), ('40th', 40),
]

EPIC_ENCOUNTER_COLUMNS = ['1', '2', '3', '4', '5\u20136', '7\u20139', '10\u201312',
                          'pair', 'mixedPair']
EPIC_ENCOUNTER_HEADER = ['One', 'Two', 'Three', 'Four', 'Five or Six',
                         'Seven to Nine', 'Ten to Twelve', 'Pair', 'Mixed Pair']


def epic_experience_awards_catalog():
    """Epic experience awards: ELH Table 3-9 grid, notes, and printed formulas.

    EPIC EXPERIENCE AWARDS.txt (Epic Level Handbook ch. 3, 'Running an Epic
    Game', pp. 120-121) is task-authorized agent intake (2026-12-14),
    transcribed from three scans of the Epic Level Handbook and verified
    cell-by-cell against the DM's hand transcription (2026-12-14). The printed
    grid covers party levels
    21st-40th at CR 14-40 with the same '*'/'**' policy as the DMG table;
    every cell is typed as printed. The printed formulas (300/400/200 x the
    party level at CR = level/+1/-1, doubling per 2 CR up and halving per 2
    CR down) cover party levels and CRs above the grid and are typed as
    data, never re-derived.
    """
    rows = lines('EPIC EXPERIENCE AWARDS.txt')
    file = 'EPIC EXPERIENCE AWARDS.txt'

    def find_line(phrase, start=0):
        return next(i for i, line in enumerate(rows[start:], start) if phrase in line)

    def paragraph(phrase, start=0):
        i = find_line(phrase, start)
        return {'text': rows[i].strip(), 'source': source(file, line=i + 1)}

    heading = find_line('Table: Epic Experience Point Awards (Single Monster)')
    header = rows[heading + 1].split('\t')
    if header[:1] != ['Character Level'] or header[1:] != ['CR %d' % cr for cr in range(14, 41)]:
        raise ValueError('Unexpected epic award header: %r' % (header,))
    table_rows = []
    for label, level in EPIC_EXPERIENCE_ROW_LEVELS:
        i = find_line(label + '\t', heading + 2)
        cells = rows[i].split('\t')
        if cells[0] != label or len(cells) != 28:
            raise ValueError('Malformed epic award row %r' % label)
        awards, unsupported = {}, []
        for cr, cell in enumerate(cells[1:], 14):
            cell = cell.strip()
            if cell in ('*', '**'):
                unsupported.append(str(cr))
            elif re.fullmatch(r'\d{1,3}(,\d{3})*', cell):
                awards[str(cr)] = int(cell.replace(',', ''))
            else:
                raise ValueError('Unmapped epic award cell %r at row %r CR %d'
                                 % (cell, label, cr))
        if not awards:
            raise ValueError('Epic award row %r has no supported cells' % label)
        table_rows.append({'characterLevel': label, 'minLevel': level,
                           'maxLevel': level, 'awardsByCr': awards,
                           'unsupportedCrs': unsupported,
                           'source': source(file, line=i + 1)})
    # Printed anchors: the chain-B odd-delta cells and the half-up rounds.
    anchors = {(21, 14): 525, (21, 21): 6300, (21, 28): 67200, (23, 16): 575,
               (23, 17): 863, (25, 22): 2500, (27, 20): 675, (27, 21): 1013,
               (30, 30): 9000, (33, 28): 1650, (37, 31): 1388, (37, 35): 5550, (40, 40): 12000}
    for (level, cr), expected in anchors.items():
        row = next(r for r in table_rows if r['minLevel'] == level)
        if row['awardsByCr'].get(str(cr)) != expected:
            raise ValueError('Epic award anchor mismatch at level %d CR %d' % (level, cr))
    if len(table_rows[0]['unsupportedCrs']) != 12 or len(table_rows[-1]['unsupportedCrs']) != 19:
        raise ValueError('Epic award unsupported cells moved')
    return {
        'source': source(file, line=heading + 1),
        'scope': paragraph('shows the appropriate experience point awards'),
        'table': {
            'name': 'Epic Experience Point Awards (Single Monster)',
            'rows': table_rows,
            'notes': [paragraph("* The table doesn't support XP for monsters"),
                      paragraph("** The table doesn't support awards for encounters")],
        },
        'formula': {
            'awardIfCrEqualsLevel': 300,
            'awardIfCrEqualsLevelPlusOne': 400,
            'awardIfCrEqualsLevelMinusOne': 200,
            'perTwoCrIncreaseMultiplier': 2,
            'perTwoCrDecreaseMultiplier': 0.5,
            'paragraphs': [paragraph('If the Challenge Rating is equal to the party level'),
                           paragraph('For every 2 points the Challenge Rating increases'),
                           paragraph('For example, a CR 42 monster')],
            'source': source(file, line=find_line('If the Challenge Rating is equal') + 1),
        },
    }


def epic_encounter_numbers_catalog():
    """Epic encounters: ELH Table 3-8 grid and the printed 'Any' rule row.

    EPIC ENCOUNTERS.txt (Epic Level Handbook ch. 3, pp. 119-120) is the same
    task-authorized intake as the epic award table, cross-verified against
    three scans. The printed rows are 21st-30th and 40th plus an 'Any' row
    whose EL-relative cells generate every other party level; rows 31st-39th
    are therefore not reprinted and are instantiated from that printed row at
    runtime (printed rule, not derivation). The 'Pair' column duplicates
    'Two' exactly as printed.
    """
    rows = lines('EPIC ENCOUNTERS.txt')
    file = 'EPIC ENCOUNTERS.txt'

    def find_line(phrase, start=0):
        return next(i for i, line in enumerate(rows[start:], start) if phrase in line)

    def paragraph(phrase, start=0):
        i = find_line(phrase, start)
        return {'text': rows[i].strip(), 'source': source(file, line=i + 1)}

    heading = find_line('Table: Epic Encounter Numbers')
    header = rows[heading + 1].split('\t')
    if header != ['Party Level'] + EPIC_ENCOUNTER_HEADER:
        raise ValueError('Unexpected Table 3-8 header: %r' % (header,))
    labels = ['21st', '22nd', '23rd', '24th', '25th', '26th', '27th', '28th',
              '29th', '30th', '40th', 'Any']
    cr_token = re.compile(r'\d{1,2}(, \d{1,2})*( \+ \d{1,2})?')
    el_token = re.compile(r'EL([\u2013+-]\d+)?(, EL([\u2013+-]\d+)?)*( \+ EL([\u2013+-]\d+)?)?')
    table_rows = []
    for offset, label in enumerate(labels):
        i = find_line(label + '\t', heading + 2)
        cells = rows[i].split('\t')
        if cells[0] != label or len(cells) != 10:
            raise ValueError('Malformed Table 3-8 row %r' % label)
        is_any = label == 'Any'
        for cell in cells[1:]:
            if not (el_token.fullmatch(cell) if is_any else cr_token.fullmatch(cell)):
                raise ValueError('Unmapped Table 3-8 cell %r at row %r' % (cell, label))
        row = {'partyLevel': 'Any' if is_any else int(label.rstrip('stndrdth')),
               'creaturesByCount': dict(zip(EPIC_ENCOUNTER_COLUMNS,
                                            (c.strip() for c in cells[1:]))),
               'source': source(file, line=i + 1)}
        if not is_any:
            row['encounterLevel'] = row['partyLevel']
        table_rows.append(row)
    anchors = {(0, '1'): '20, 21, 22', (0, 'mixedPair'): '20 + 18',
               (4, 'pair'): '23', (9, '10\u201312'): '23', (10, 'mixedPair'): '39 + 37'}
    for (index, column), expected in anchors.items():
        if table_rows[index]['creaturesByCount'][column] != expected:
            raise ValueError('Table 3-8 anchor mismatch at row %d column %r' % (index, column))
    any_row = table_rows[-1]
    if any_row['creaturesByCount']['1'] != 'EL\u20131, EL, EL+1' or any_row['creaturesByCount']['5\u20136'] != 'EL\u20135':
        raise ValueError('The printed Any row moved')
    return {
        'source': source(file, line=heading + 1),
        'prose': [paragraph('The nature of an encounter need not change'),
                  paragraph('Just as in lower-level play'),
                  paragraph('Just as the Challenge Rating system isn\'t always perfect'),
                  paragraph('As a last resort, you can also adjust')],
        'table': {'name': 'Epic Encounter Numbers', 'rows': table_rows},
        'dontPullYourPunches': {
            'paragraphs': [paragraph('The best advice for any DM creating an epic adventure'),
                           paragraph('The typical epic adventuring group'),
                           paragraph('And never discount the ability of characters')]},
    }


def correct_listen_dcs(catalog):
    """Re-derive each Listen DC row's modifier from the canon's own raw text.

    The listen table (SPECIAL ABILITIES.txt, "Table: Listen Check DCs to
    Detect Invisible Creatures") is carried bake data; an early generation
    lost the Move Silently modifiers — "Move Silently check result –4" and
    "–20" baked as 0. The raw column is the canon verbatim, so the modifier
    is re-derived from it: a trailing "–N" (the corpus's en dash) means the
    DC is the Move Silently result minus N, and a bare result means 0.
    """
    pattern = re.compile(r'^Move Silently check result(?:\s*[\u2013-]\s*(\d+))?$')
    rows = []
    for row in catalog['rows']:
        dc = row['dc']
        if dc['type'] == 'moveSilentlyResult':
            match = pattern.match(row['raw'])
            if match is None:
                raise ValueError(f"{row['id']}: unrecognised Listen DC raw text: {row['raw']!r}")
            modifier = -int(match.group(1)) if match.group(1) else 0
            if dc.get('modifier') != modifier:
                dc = dict(dc, modifier=modifier)
            row = dict(row, dc=dc)
        rows.append(row)
    return dict(catalog, rows=rows)


def correct_gained_levels(record):
    """Fix transcribed gainedLevel values against the class table's first mention."""
    corrections = {aid: fix for (cid, aid), fix in GAINED_LEVEL_CORRECTIONS.items()
                   if cid == record['id'] and fix}
    if not corrections:
        return record
    text_cache = {}
    updated = []
    for ability in record['abilities']:
        if ability['id'] in corrections:
            level, (file, prefix) = corrections[ability['id']]
            if file not in text_cache:
                text_cache[file] = lines(file)
            if not any(row.startswith(prefix) or prefix in row for row in text_cache[file]):
                raise ValueError(f'gained-level anchor missing for {record["id"]}.{ability["id"]}: {prefix}')
            ability = dict(ability, gainedLevel=level)
        updated.append(ability)
    return dict(record, abilities=updated)


# Legacy effect rows that carry the wrong level. Keyed by (class id, ability
# id), then by the (stat, display) pair identifying the row (display None
# matches any row of that stat); each fix is anchored to the source prose that
# states the row's real onset. audit_core's classAbilityEffectLevelBeyondGained
# keeps unconditioned effect levels from rising above their ability's onset.
EFFECT_LEVEL_CORRECTIONS = {
    ('monk', 'ki-strike'): {
        ('Ki Strike', 'counts as lawful'): (10, ('MONK.txt', 'At 10th level, her unarmed attacks are also treated as lawful')),
        ('Ki Strike', 'counts as adamantine'): (16, ('MONK.txt', 'At 16th level, her unarmed attacks are treated as adamantine')),
    },
    ('bard', 'inspire-courage'): {
        ('Saving Throws', '+1'): (1, ('BARD.txt', 'An affected ally receives a +1 morale bonus on saving throws against charm and fear effects')),
        ('Inspire Courage Bonus', None): (1, ('BARD.txt', 'An affected ally receives a +1 morale bonus on saving throws against charm and fear effects')),
        ('Attack Rolls', '+1'): (1, ('BARD.txt', 'An affected ally receives a +1 morale bonus on saving throws against charm and fear effects')),
        ('Damage Rolls', '+1'): (1, ('BARD.txt', 'An affected ally receives a +1 morale bonus on saving throws against charm and fear effects')),
    },
    ('bard', 'inspire-greatness'): {
        ('Attack Rolls', '+2'): (9, ('BARD.txt', 'A creature inspired with greatness gains 2 bonus Hit Dice')),
        ('Fortitude Save', '+1'): (9, ('BARD.txt', 'A creature inspired with greatness gains 2 bonus Hit Dice')),
    },
    ('monk', 'ac-bonus'): {
        ('Armor Class', 'add Wisdom mod'): (1, ('MONK.txt', 'AC Bonus (Ex): When unarmored')),
    },
    ('monk', 'bonus-feat'): {
        ('Feats', 'Combat Reflexes'): (2, ('MONK.txt', 'At 2nd level, she may select either Combat Reflexes')),
        ('Feats', 'Deflect Arrows'): (2, ('MONK.txt', 'At 2nd level, she may select either Combat Reflexes')),
        ('Feats', 'Improved Disarm'): (6, ('MONK.txt', 'At 6th level, she may select either Improved Disarm')),
        ('Feats', 'Improved Trip'): (6, ('MONK.txt', 'At 6th level, she may select either Improved Disarm')),
    },
    ('paladin', 'smite-evil'): {
        ('Attack Rolls', 'add Charisma mod'): (1, ('PALADIN.txt', 'Smite Evil (Su): Once per day, a paladin may attempt to smite evil')),
        ('Attack Rolls', 'add Charisma bonus'): (1, ('PALADIN.txt', 'Smite Evil (Su): Once per day, a paladin may attempt to smite evil')),
        ('Damage Rolls', '+1 per level'): (1, ('PALADIN.txt', 'Smite Evil (Su): Once per day, a paladin may attempt to smite evil')),
    },
    ('blackguard', 'smite-good'): {
        ('Attack Rolls', 'add Charisma mod'): (2, ('Prestige Class BLACKGUARD.txt', 'Smite Good (Su): Once a day, a blackguard of 2nd level')),
        ('Damage Rolls', '+1 per level'): (2, ('Prestige Class BLACKGUARD.txt', 'Smite Good (Su): Once a day, a blackguard of 2nd level')),
    },
}

# Legacy effect rows carrying the wrong bonus type. Keyed like
# EFFECT_LEVEL_CORRECTIONS, then by the row display; each fix carries the type
# the excerpt actually states. audit_core's classAbilityBonusTypeExcerptDrift
# keeps the types honest from now on.
EFFECT_BONUS_TYPE_CORRECTIONS = {
    ('bard', 'inspire-heroics'): {
        ('Armor Class', '+4'): ('dodge', ('BARD.txt', 'A creature so inspired gains a +4 morale bonus on saving throws and a +4 dodge bonus to AC')),
        ('Saving Throws', '+4'): ('morale', ('BARD.txt', 'A creature so inspired gains a +4 morale bonus on saving throws and a +4 dodge bonus to AC')),
    },
    ('dwarven-defender', 'ac-bonus'): {
        (stat, display): ('dodge', ('Prestige Class DWARVEN DEFENDER.txt',
                                    'AC Bonus (Ex): The dwarven defender receives a dodge bonus'))
        for stat, display in (('Armor Class', '+1'), ('Armor Class', '+2'),
                              ('Armor Class', '+3'), ('Armor Class', '+4'))
    },
    ('epic-monk', 'fast-movement'): {
        (stat, display): ('enhancement', ('EPIC MONK.txt',
                                          'speed when wearing no armor increases by 10 feet at 21st level'))
        for stat, display in (('Speed', '+10 ft'), ('Speed', '+5 ft'))
    },
}

# Legacy effect rows that mistarget their own bonus. Keyed like
# EFFECT_LEVEL_CORRECTIONS, then by the (stat, target skill id) pair; each
# removal is anchored to the prose that scopes the bonus to "this check".
# audit_core's classAbilityCheckTargetedBonusDrift keeps the check scope honest.
REMOVE_EFFECT_ROWS = {
    ('bard', 'bardic-knowledge'): [
        (('Skill Checks', 'knowledge'), ('BARD.txt', 'Bardic Knowledge: A bard may make a special bardic knowledge check')),
    ],
}

# Legacy effect rows needing wholesale replacement or removal. Keyed by
# (class id, ability id), then by the (stat, display, direction) match key;
# each value is (patch dict applied onto the matched row, or None to remove,
# plus the source anchor proving the change). audit_core's
# classAbilityBonusFeatLevelDrift and the pinned tests keep these honest.
EFFECT_ROW_REPLACEMENTS = {
    ('cleric', 'turn-or-rebuke-undead'): {
        ('Turn Undead', '+2', 'bonus'): (dict(
            stat='Turn Undead', detail='turning checks', amount=2, dice=None, display='+2',
            unit=None, direction='bonus', bonusType=None, condition='against undead', state=None,
            excerpt='A cleric with 5 or more ranks in Knowledge (religion) gets a +2 bonus on '
                    'turning checks against undead.',
            level=1, target={'type': 'check', 'check': 'turning'}, derivedBy='generator',
            gates=[dict(kind='skill-use', polarity='requires', value='5+ ranks in Knowledge (religion)',
                        raw='A cleric with 5 or more ranks in Knowledge (religion)', minRanks=5,
                        skillId='knowledge', specialty='religion')]),
            ('CLERIC.txt', 'A cleric with 5 or more ranks in Knowledge (religion) gets a +2 bonus on turning checks')),
        ('Turn Undead', '+2', 'formula'): (None,
            ('CLERIC.txt', 'A cleric with 5 or more ranks in Knowledge (religion) gets a +2 bonus on turning checks')),
        ('Special Checks', '+2', 'bonus'): (None,
            ('CLERIC.txt', 'A cleric with 5 or more ranks in Knowledge (religion) gets a +2 bonus on turning checks')),
    },
    ('paladin', 'turn-undead'): {
        ('Turn Undead', 'uses class level', 'grant'): (dict(
            display='turns as a cleric of three levels lower',
            excerpt='She turns undead as a cleric of three levels lower would.'),
            ('PALADIN.txt', 'She turns undead as a cleric of three levels lower')),
    },
    ('barbarian', 'damage-reduction'): {
        ('Damage Reduction', 'subtract 1 per hit', 'set'): (None,
            ('BARBARIAN.txt', 'At 7th level, a barbarian gains Damage Reduction')),
        ('Damage Reduction', '+1 per 3 levels', 'formula'): (None,
            ('BARBARIAN.txt', 'At 10th level, and every three barbarian levels thereafter (13th, 16th, and 19th level)')),
    },
    ('fighter', 'bonus-feats'): {
        ('Feats', "a bonus feat of the player's choice", 'grant'): (None,
            ('FIGHTER.txt', 'At 1st level, a fighter gets a bonus combat-oriented feat')),
    },
    ('monk', 'bonus-feat'): {
        ('Feats', 'Combat Reflexes', 'grant'): (dict(condition='class level 2'),
            ('MONK.txt', 'At 2nd level, she may select either Combat Reflexes')),
        ('Feats', 'Deflect Arrows', 'grant'): (dict(condition='class level 2'),
            ('MONK.txt', 'At 2nd level, she may select either Combat Reflexes')),
        ('Feats', 'Improved Disarm', 'grant'): (dict(condition='class level 6'),
            ('MONK.txt', 'At 6th level, she may select either Improved Disarm')),
        ('Feats', 'Improved Trip', 'grant'): (dict(condition='class level 6'),
            ('MONK.txt', 'At 6th level, she may select either Improved Disarm')),
    },
    ('monk', 'fast-movement'): {
        # The display-only pointer row is replaced by the typed ladder in
        # class_ability_additions; the class table's Speed column is its source.
        ('Speed', 'by level; see the Speed column of the class table', 'formula'): (None,
            ('MONK.txt', 'Fast Movement (Ex): At 3rd level, a monk gains an enhancement bonus to her speed')),
    },
    ('sorcerer', 'familiar'): {
        # The DC 15 Fortitude save applies only to a familiar's death or
        # dismissal; the unconditioned duplicate row mistargets it.
        ('Save DC', 'DC 15 Fortitude', 'set'): (None,
            ('SORCERER.txt', 'If the familiar dies or is dismissed by the sorcerer')),
    },
    ('wizard', 'familiar'): {
        ('Save DC', 'DC 15 Fortitude', 'set'): (None,
            ('WIZARD.txt', 'If the familiar dies or is dismissed by the wizard')),
    },
    ('druid', 'wild-empathy'): {
        # The -4 penalty applies only against magical beasts of animal-like Int.
        ('Wild Empathy', '-4', 'penalty'): (dict(condition='magical beast with an Intelligence score of 1 or 2'),
            ('DRUID.txt', 'but she takes a –4 penalty on the check')),
    },
    ('ranger', 'wild-empathy'): {
        ('Wild Empathy', '-4', 'penalty'): (dict(condition='magical beast with an Intelligence score of 1 or 2'),
            ('RANGER.txt', 'but he takes a –4 penalty on the check')),
    },
    ('paladin', 'smite-evil'): {
        # The prose grants a Charisma bonus to the attack roll; the
        # 'add Charisma mod' row duplicates it with a mangled display.
        ('Attack Rolls', 'add Charisma mod', 'formula'): (None,
            ('PALADIN.txt', 'She adds her Charisma bonus (if any) to her attack roll')),
    },
    ('paladin', 'special-mount'): {
        # Both penalty rows carry the thirty-day mourning condition.
        ('Attack Rolls', '-1', 'penalty'): (dict(
                condition='During this thirty-day period, the paladin takes a –1 penalty '
                          'on attack and weapon damage rolls'),
            ('PALADIN.txt', 'During this thirty-day period, the paladin takes a –1 penalty')),
    },
    ('paladin', 'spells'): {
        # Paladins cannot spontaneously cast; the prose states it outright.
        ('Spells per Day', 'spontaneous conversion', 'grant'): (None,
            ('PALADIN.txt', 'though she cannot lose a prepared spell to spontaneously cast a cure spell in its place')),
    },
    ('rogue', 'sneak-attack'): {
        # The immunity targets critical hits; its mangled prose display said
        # "critical hits is not vulnerable to sneak attacks".
        ('Immunity', 'immune: critical hits is not vulnerable to sneak attacks', 'grant'):
            (dict(display='immune: critical hits, is not vulnerable to sneak attacks',
                  target={'type': 'immunity', 'to': 'critical hits'}),
             ('ROGUE.txt', 'Any creature that is immune to critical hits is not vulnerable to sneak attacks')),
    },
    ('dwarven-defender', 'defensive-stance'): {
        # The stance rows are conditioned like the rage rows: the bonuses exist
        # only while the stance is held (DWARVEN DEFENDER.txt, Defensive Stance).
        ('Saving Throws', '+2', 'bonus'): (dict(condition='defensive stance'),
            ('Prestige Class DWARVEN DEFENDER.txt',
             'He gains +2 to Strength, +4 to Constitution, a +2 resistance bonus on all saves')),
        ('Armor Class', '+4', 'bonus'): (dict(condition='defensive stance'),
            ('Prestige Class DWARVEN DEFENDER.txt', 'and a +4 dodge bonus to AC')),
        ('Strength', '+2', 'bonus'): (dict(condition='defensive stance'),
            ('Prestige Class DWARVEN DEFENDER.txt', 'He gains +2 to Strength, +4 to Constitution')),
        ('Constitution', '+4', 'bonus'): (dict(condition='defensive stance'),
            ('Prestige Class DWARVEN DEFENDER.txt', 'He gains +2 to Strength, +4 to Constitution')),
        # The stance HP pool is stance-conditioned; the -2 Strength is the
        # post-stance winded penalty, not part of the stance itself.
        ('Hit Points', '+2 hp per level', 'formula'): (dict(condition='defensive stance'),
            ('Prestige Class DWARVEN DEFENDER.txt', 'The increase in Constitution increases')),
        ('Strength', '-2', 'penalty'): (dict(condition='after the defensive stance ends'),
            ('Prestige Class DWARVEN DEFENDER.txt', 'the defender is winded and takes a')),
    },
    ('assassin', 'save-bonus-against-poison'): {
        # The prose scopes the bonus to the Fortitude save against poison.
        ('Saves vs. Poison', '+1', 'formula'): (dict(target={'type': 'save', 'save': 'fort'},
                                                     condition='against poison'),
            ('Prestige Class ASSASSIN.txt', 'This is a bonus to the Fortitude saving throw to resist poison')),
        ('Saves vs. Poison', '+2', 'formula'): (dict(target={'type': 'save', 'save': 'fort'},
                                                     condition='against poison'),
            ('Prestige Class ASSASSIN.txt', 'This is a bonus to the Fortitude saving throw to resist poison')),
        ('Saves vs. Poison', '+3', 'formula'): (dict(target={'type': 'save', 'save': 'fort'},
                                                     condition='against poison'),
            ('Prestige Class ASSASSIN.txt', 'This is a bonus to the Fortitude saving throw to resist poison')),
        ('Saves vs. Poison', '+4', 'formula'): (dict(target={'type': 'save', 'save': 'fort'},
                                                     condition='against poison'),
            ('Prestige Class ASSASSIN.txt', 'This is a bonus to the Fortitude saving throw to resist poison')),
        ('Saves vs. Poison', '+5', 'formula'): (dict(target={'type': 'save', 'save': 'fort'},
                                                     condition='against poison'),
            ('Prestige Class ASSASSIN.txt', 'This is a bonus to the Fortitude saving throw to resist poison')),
    },
    ('assassin', 'death-attack'): {
        # The first Save DC row carries the full formula; the duplicate
        # 'DC scales with class level' row adds nothing, and the surviving
        # display was truncated at 'Int mo'.
        ('Save DC', 'DC scales with class level', 'formula'): (None,
            ('Prestige Class ASSASSIN.txt', 'studies his victim for 3 rounds')),
        ('Save DC', 'DC 10 + the assassin\'s class level + the assassin\'s Int mo', 'formula'):
            (dict(display='DC 10 + the assassin\'s class level + the assassin\'s Int modifier'),
             ('Prestige Class ASSASSIN.txt', 'DC 10 + the assassin\'s class level')),
    },
    ('blackguard', 'aura-of-despair'): {
        # The aura targets enemies within 10 feet.
        ('Saving Throws', '-2', 'penalty'): (dict(condition='enemies within 10 feet of him'),
            ('Prestige Class BLACKGUARD.txt', 'causes enemies within 10 feet of him to take a')),
    },
    ('duelist', 'precise-strike'): {
        # The immunity targets critical hits; its mangled display said
        # "critical hits is not vulnerable to a precise strik".
        ('Immunity', 'immune: critical hits is not vulnerable to a precise strik', 'grant'):
            (dict(display='immune: critical hits, is not vulnerable to a precise strike',
                  target={'type': 'immunity', 'to': 'critical hits'}),
             ('Prestige Class DUELIST.txt',
              'Any creature that is immune to critical hits is not vulnerable to a precise strike')),
    },
    ('hierophant', 'mastery-of-energy'): {
        # The prose grants +4 to turning checks and to turning damage rolls;
        # the two turning rows duplicated the checks bonus.
        ('Special Checks', '+4', 'bonus'): (None,
            ('Prestige Class HIEROPHANT.txt', 'turning checks and turning damage rolls')),
        ('Turn Undead', '+4', 'formula'): (dict(direction='bonus', detail='turning checks',
                                                target={'type': 'check', 'check': 'turning'}),
            ('Prestige Class HIEROPHANT.txt', 'turning checks and turning damage rolls')),
    },
    ('archmage', 'spell-like-ability'): {
        # The prose states twice per day; 4/day and 6/day were wrong.
        ('Uses per Day', '4/day', 'grant'): (dict(display='2/day', amount=2),
            ('Prestige Class ARCHMAGE.txt', 'that can be used twice per day')),
        ('Uses per Day', '6/day', 'grant'): (None,
            ('Prestige Class ARCHMAGE.txt', 'that can be used twice per day')),
    },
    ('hierophant', 'spell-like-ability'): {
        ('Uses per Day', '4/day', 'grant'): (dict(display='2/day', amount=2),
            ('Prestige Class HIEROPHANT.txt', 'that can be used twice per day')),
        ('Uses per Day', '6/day', 'grant'): (None,
            ('Prestige Class HIEROPHANT.txt', 'that can be used twice per day')),
    },
    ('wizard', 'bonus-feats'): {
        ('Feats', 'gains a bonus feat', 'grant'): (None,
            ('WIZARD.txt', 'At 5th, 10th, 15th, and 20th level, a wizard gains a bonus feat')),
    },
}

# Legacy effect rows tagged with the wrong state. Keyed like
# EFFECT_LEVEL_CORRECTIONS, then by the excerpt prefix that identifies the row;
# each fix carries the state the excerpt actually describes. audit_core's
# classAbilityPostRageStateDrift keeps the retag honest.
EFFECT_STATE_CORRECTIONS = {
    ('barbarian', 'rage'): {
        'At the end of the rage': ('Post-rage fatigue', ('BARBARIAN.txt', 'At the end of the rage, the barbarian loses the rage modifiers')),
    },
}


def _correct_effect_anchor(text_cache, file, prefix, record_id, ability_id, kind):
    if file not in text_cache:
        text_cache[file] = lines(file)
    if not any(prefix in row for row in text_cache[file]):
        raise ValueError(f'{kind} anchor missing for {record_id}.{ability_id}: {prefix}')


def correct_effect_levels(record):
    """Fix transcribed effect levels, bonus types and row targets from the prose."""
    updated = []
    for ability in record['abilities']:
        level_corrections = EFFECT_LEVEL_CORRECTIONS.get((record['id'], ability['id'])) or {}
        type_corrections = EFFECT_BONUS_TYPE_CORRECTIONS.get((record['id'], ability['id'])) or {}
        state_corrections = EFFECT_STATE_CORRECTIONS.get((record['id'], ability['id'])) or {}
        removals = REMOVE_EFFECT_ROWS.get((record['id'], ability['id'])) or []
        replacements = EFFECT_ROW_REPLACEMENTS.get((record['id'], ability['id'])) or {}
        if level_corrections or type_corrections or state_corrections or removals or replacements:
            text_cache = {}
            effects = []
            for effect in ability.get('effects') or ():
                match = (effect.get('stat'), effect.get('display'))
                correction = level_corrections.get(match) or (
                    level_corrections.get((effect.get('stat'), None)) if match[1] is not None else None)
                if correction is not None:
                    level, (file, prefix) = correction
                    _correct_effect_anchor(text_cache, file, prefix, record['id'], ability['id'], 'effect-level')
                    effect = dict(effect, level=level)
                type_correction = type_corrections.get(match)
                if type_correction is not None:
                    bonus_type, (file, prefix) = type_correction
                    _correct_effect_anchor(text_cache, file, prefix, record['id'], ability['id'], 'bonus-type')
                    effect = dict(effect, bonusType=bonus_type)
                for prefix, (state, (file, excerpt)) in state_corrections.items():
                    if (effect.get('excerpt') or '').startswith(prefix):
                        _correct_effect_anchor(text_cache, file, excerpt, record['id'], ability['id'], 'effect-state')
                        effect = dict(effect, condition=state, state=state)
                replacement = replacements.get((effect.get('stat'), effect.get('display'),
                                                effect.get('direction')))
                if replacement is not None:
                    patch, (file, prefix) = replacement
                    _correct_effect_anchor(text_cache, file, prefix, record['id'], ability['id'], 'row-replacement')
                    if patch is not None:
                        effect = dict(effect, **patch)
                        effects.append(effect)
                    continue
                removed = False
                for (stat, skill_id), (file, prefix) in removals:
                    target = effect.get('target') or {}
                    if effect.get('stat') == stat and target.get('type') == 'skill' and target.get('skillId') == skill_id:
                        _correct_effect_anchor(text_cache, file, prefix, record['id'], ability['id'], 'row-removal')
                        removed = True
                if not removed:
                    effects.append(effect)
            ability = dict(ability, effects=effects)
        updated.append(ability)
    return dict(record, abilities=updated)


# Rage restrictions and entry timing, transcribed from the RAGE (Ex) prose
# sentences they anchor. The skill key vocabulary must match the skill corpus's
# keyAbility values; the feat vocabulary matches feats.categoriesById.
RAGE_RESTRICTION_KEYS = ('cha', 'dex', 'int')


def rage_mechanics():
    """Typed rage restrictions, feat limits and entry timing with prose anchors."""
    file = 'BARBARIAN.txt'
    text = lines(file)

    def line_with(prefix):
        return next(i for i, row in enumerate(text, 1) if prefix in row)

    return dict(
        restrictions=dict(
            blockedSkillAbilityKeys=list(RAGE_RESTRICTION_KEYS),
            allowedSkillIds=['balance', 'escape-artist', 'intimidate', 'ride'],
            blockedSkillIds=['concentration'],
            cannotCastSpells=True,
            blockedActivationMethodIds=['command-word', 'spell-trigger', 'spell-completion'],
            source=source(file, line=line_with('While raging, a barbarian cannot use any Charisma-, Dexterity-, or Intelligence-based skills'))),
        featRestrictions=dict(
            blockedFeatCategoryIds=['item-creation', 'metamagic'],
            blockedFeatIds=['combat-expertise'],
            source=source(file, line=line_with('He can use any feat he has except Combat Expertise'))),
        entry=dict(actionCost='none', onlyDuringOwnAction=True, oncePerEncounter=True,
                   source=source(file, line=line_with('Entering a rage takes no time itself'))),
    )


def attach_rage_mechanics(record):
    """Give the barbarian rage ability its typed restrictions and entry rules."""
    if record['id'] != 'barbarian':
        return record
    mechanics = rage_mechanics()
    return dict(record, abilities=[dict(ability, **mechanics) if ability['id'] == 'rage' else ability
                                   for ability in record['abilities']])


# Bardic music facts the prose states but the transcription left untyped: save
# mechanics, target-count scaling, ranged-legerdemain's uses ladder, and
# per-ability durations. Each row/field anchors to its BARD.txt (or arcane
# trickster) sentence; audit guards keep the corrections and additions honest.
def _song_effect(stat, *, display, direction, excerpt, level, target, condition=None,
                 detail=None, amount=None, bonus_type=None):
    return dict(stat=stat, detail=detail, amount=amount, dice=None, display=display, unit=None,
                direction=direction, bonusType=bonus_type, condition=condition, state=None,
                excerpt=excerpt, level=level, target=target, derivedBy='generator')


def bardic_music_additions():
    """Typed bardic-music rows and durations with prose anchors, per ability."""
    bard, trickster = 'BARD.txt', 'Prestige Class ARCANE TRICKSTER.txt'

    def anchor(file, sentence):
        text = lines(file)
        return source(file, line=next(i for i, row in enumerate(text, 1) if sentence in row))

    def targets(of, levels, sentence, file=bard):
        return [
            _song_effect('Targets', display=f'{count} target{"s" if count > 1 else ""}',
                         direction='formula', excerpt=sentence, level=levels[0], amount=count,
                         condition=f'class level {level}', target={'type': 'targets', 'of': of})
                for level, count in zip(levels, range(1, len(levels) + 1))]

    def uses_ladder(display_amounts, excerpt, file, label):
        return [_song_effect(label, display=display, direction='formula', excerpt=excerpt,
                             level=1, condition=f'class level {level}',
                             target={'type': 'uses', 'of': 'ranged legerdemain'}, amount=amount)
                for level, (display, amount) in zip((1, 5, 9), display_amounts)]

    return {
        ('bard', 'countersong'): dict(duration=dict(
            rounds=10,
            source=anchor(bard, 'The bard may keep up the countersong for 10 rounds')),
            effects=[
                _song_effect('Save Substitution', display='Perform check result', direction='grant',
                             excerpt="Any creature within 30 feet of the bard (including the bard himself) that is "
                                     "affected by a sonic or language-dependent magical attack may use the bard's "
                                     "Perform check result in place of its saving throw",
                             level=1, condition='sonic or language-dependent magical attacks',
                             target={'type': 'save-substitution', 'check': 'perform'}),
                _song_effect('Saving Throws', display='new save each round', direction='grant',
                             excerpt='it gains another saving throw against the effect each round it hears the '
                                     'countersong, but it must use the bard\'s Perform check result for the save',
                             level=1, condition='already under a noninstantaneous sonic or language-dependent '
                                                'magical attack',
                             target={'type': 'save', 'save': 'all'}),
            ]),
        ('bard', 'fascinate'): dict(duration=dict(
            roundsPerLevel=1,
            source=anchor(bard, 'for as long as the bard continues to play and concentrate '
                                '(up to a maximum of 1 round per bard level)')),
            effects=[
                _song_effect('Save DC', display='DC = Perform check result', direction='formula',
                             excerpt="To use the ability, a bard makes a Perform check. His check result is the DC "
                                     "for each affected creature's Will save against the effect.",
                             level=1, target={'type': 'save-dc', 'save': 'will'}),
                *targets('fascinate', (1, 4, 7, 10, 13, 16, 19),
                         'For every three levels a bard attains beyond 1st, he can target one additional '
                         'creature with a single use of this ability.'),
            ]),
        ('bard', 'inspire-courage'): dict(duration=dict(
            whileHeard=True, lingerRounds=5,
            source=anchor(bard, 'The effect lasts for as long as the ally hears the bard sing and for 5 rounds '
                                'thereafter. An affected ally receives a +1 morale bonus')),
            effects=[]),
        ('bard', 'inspire-competence'): dict(duration=dict(
            whileConcentrating=True, maximumMinutes=2,
            source=anchor(bard, 'The effect lasts as long as the bard concentrates, up to a maximum of 2 minutes')),
            effects=[]),
        ('bard', 'suggestion'): dict(effects=[]),
        ('bard', 'inspire-greatness'): dict(duration=dict(
            whileHeard=True, lingerRounds=5,
            source=anchor(bard, 'To inspire greatness, a bard must sing and an ally must hear him sing. '
                                'The effect lasts for as long as the ally hears the bard sing')),
            effects=targets('inspire greatness', (9, 12, 15, 18),
                            'For every three levels a bard attains beyond 9th, he can target one additional ally '
                            'with a single use of this ability (two at 12th level, three at 15th, four at 18th).')),
        ('bard', 'song-of-freedom'): dict(duration=dict(
            activationMinutes=1,
            source=anchor(bard, 'Using this ability requires 1 minute of uninterrupted concentration and music')),
            effects=[]),
        ('bard', 'inspire-heroics'): dict(duration=dict(
            whileHeard=True, lingerRounds=5,
            source=anchor(bard, 'The effect lasts for as long as the ally hears the bard sing and for up to 5 rounds '
                                'thereafter')),
            effects=targets('inspire heroics', (15, 18),
                            'For every three bard levels the character attains beyond 15th, he can inspire heroics '
                            'in one additional creature.')),
        ('bard', 'mass-suggestion'): dict(effects=[
            _song_effect('Save DC', display='DC 10 +1/2 bard\'s level + bard\'s Cha modifier',
                         direction='formula',
                         excerpt='This ability functions like suggestion, above, except that a bard of 18th level '
                                 'or higher with 21 or more ranks in a Perform skill can make the suggestion '
                                 'simultaneously to any number of creatures that he has already fascinated',
                         level=18, target={'type': 'save-dc', 'save': 'will'}),
        ]),
        ('arcane-trickster', 'ranged-legerdemain'): dict(effects=uses_ladder(
            (('1/day', 1), ('2/day', 2), ('3/day', 3)),
            'An arcane trickster can use ranged legerdemain once per day initially, twice per day upon attaining '
            '5th level, and three times per day at 9th level or higher.', trickster, 'Ranged Legerdemain Uses')),
    }


def _attach_ability_additions(record, additions):
    """Merge typed addition rows into their abilities, additions authoritative."""
    updated = []
    for ability in record['abilities']:
        addition = additions.get((record['id'], ability['id']))
        if addition is None:
            updated.append(ability)
            continue
        effects = list(ability.get('effects') or ())
        addition_keys = {(effect['stat'], effect['condition'], effect['display'])
                         for effect in addition.get('effects') or ()}
        # Addition rows are authoritative for their own (stat, condition, display)
        # keys, so a stale earlier transcription cannot shadow the typed values.
        effects = [effect for effect in effects
                   if (effect.get('stat'), effect.get('condition'), effect.get('display')) not in addition_keys]
        effects.extend(addition.get('effects') or ())
        ability = dict(ability, effects=effects)
        if addition.get('duration'):
            ability = dict(ability, duration=addition['duration'])
        if addition.get('entries'):
            ability = dict(ability, entries=addition['entries'])
        updated.append(ability)
    return dict(record, abilities=updated)


def correct_bardic_music(record):
    """Attach the typed bardic-music rows and duration facts to their abilities."""
    return _attach_ability_additions(record, bardic_music_additions())


def class_ability_additions():
    """Typed rows for base-class facts the transcription left untyped, anchored."""
    def anchor(file, sentence):
        text = lines(file)
        if not any(sentence in row for row in text):
            raise ValueError(f'class-ability anchor missing: {sentence[:60]}')
        return sentence

    def row(**fields):
        effect = dict(stat=None, detail=None, amount=None, dice=None, display=None, unit=None,
                      direction='grant', bonusType=None, condition=None, state=None, excerpt=None,
                      level=None, target={'type': 'feature'}, derivedBy='generator')
        effect.update(fields)
        return effect

    additions = {}
    fighter_first = 'At 1st level, a fighter gets a bonus combat-oriented feat in addition to the feat that any 1st-level character gets and the bonus feat granted to a human character.'
    fighter_ladder = ('The fighter gains an additional bonus feat at 2nd level and every two fighter '
                      'levels thereafter (4th, 6th, 8th, 10th, 12th, 14th, 16th, 18th, and 20th).')
    additions[('fighter', 'bonus-feats')] = dict(effects=[
        row(stat='Feats', display='bonus fighter feat', excerpt=anchor('FIGHTER.txt', fighter_first),
            condition='class level 1', level=1) if level == 1 else
        row(stat='Feats', display='bonus fighter feat', excerpt=anchor('FIGHTER.txt', fighter_ladder),
            condition=f'class level {level}', level=1)
        for level in (1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20)])
    wizard_prose = ('At 5th, 10th, 15th, and 20th level, a wizard gains a bonus feat. At each such '
                    'opportunity, she can choose a metamagic feat, an item creation feat, or Spell Mastery.')
    additions[('wizard', 'bonus-feats')] = dict(effects=[
        row(stat='Feats', display='bonus feat', excerpt=anchor('WIZARD.txt', wizard_prose),
            condition=f'class level {level}', level=5)
        for level in (5, 10, 15, 20)] + [
        row(stat='Feats', display='choose a metamagic feat, an item creation feat, or Spell Mastery',
            excerpt=anchor('WIZARD.txt', wizard_prose), level=5)])
    additions[('monk', 'wholeness-of-body')] = dict(effects=[
        row(stat='Hit Points', amount=2, display='2 x monk level per day', direction='formula',
            level=7, target={'type': 'hit-points'}, excerpt=anchor(
                'MONK.txt', 'She can heal a number of hit points of damage equal to twice her current monk level each day'))])
    additions[('cleric', 'spontaneous-casting')] = dict(effects=[
        row(stat='Spontaneous Casting', level=1,
            display='lose a prepared non-domain spell to cast any cure spell of the same level or lower',
            condition='good cleric or neutral cleric of a good deity', excerpt=anchor(
                'CLERIC.txt', 'The cleric can "lose" any prepared spell that is not a domain spell in order '
                'to cast any cure spell of the same spell level or lower'))])
    ranger_increment = ('In addition, at each such interval, the bonus against any one favored enemy '
                        '(including the one just selected, if so desired) increases by 2.')
    additions[('ranger', 'favored-enemy')] = dict(effects=[
        row(stat='Favored Enemy Bonus', amount=2, display='+2 to one favored enemy', direction='formula',
            condition=f'class level {level}', level=1, excerpt=anchor('RANGER.txt', ranger_increment))
        for level in (5, 10, 15, 20)])
    monk_fast = 'Fast Movement (Ex): At 3rd level, a monk gains an enhancement bonus to her speed, as shown on Table: The Monk.'
    additions[('monk', 'fast-movement')] = dict(effects=[
        row(stat='Speed', amount=10 * (level // 3), display=f'+{10 * (level // 3)} ft', unit='ft',
            direction='bonus', bonusType='enhancement', condition=f'class level {level}', level=3,
            target={'type': 'speed'}, excerpt=anchor('MONK.txt', monk_fast))
        for level in (3, 6, 9, 12, 15, 18)])
    additions[('rogue', 'opportunist')] = dict(effects=[
        row(stat='Uses per Round', display='1 per round', amount=1, direction='set',
            target={'type': 'uses', 'of': 'opportunist'}, excerpt=anchor(
                'ROGUE.txt', 'Opportunist (Ex): Once per round, the rogue can make an attack of '
                'opportunity against an opponent who has just been struck for damage in melee by another character.'))])
    additions[('rogue', 'improved-uncanny-dodge')] = dict(effects=[
        row(stat='Armor Class', display='cannot be flanked', direction='set', level=8,
            target={'type': 'armor-class'}, excerpt=anchor(
                'ROGUE.txt', 'A rogue of 8th level or higher can no longer be flanked.')),
        row(stat='Sneak Attack', display='cannot be sneak attacked by flanking', direction='forbid', level=8,
            target={'type': 'damage'}, condition='except by a rogue with at least four more rogue levels',
            excerpt=anchor(
                'ROGUE.txt', 'unless the attacker has at least four more rogue levels than the target does'))])
    additions[('barbarian', 'improved-uncanny-dodge')] = dict(effects=[
        row(stat='Armor Class', display='cannot be flanked', direction='set', level=5,
            target={'type': 'armor-class'}, excerpt=anchor(
                'BARBARIAN.txt', 'Improved Uncanny Dodge (Ex): At 5th level and higher, a barbarian can no longer be flanked.')),
        row(stat='Sneak Attack', display='cannot be sneak attacked by flanking', direction='forbid', level=5,
            target={'type': 'damage'}, condition='except by a rogue with at least four more rogue levels',
            excerpt=anchor(
                'BARBARIAN.txt', 'unless the attacker has at least four more rogue levels than the target has barbarian levels'))])
    dr_ladder = 'At 10th level, and every three barbarian levels thereafter (13th, 16th, and 19th level), this damage reduction rises by 1 point.'
    additions[('barbarian', 'damage-reduction')] = dict(effects=[
        row(stat='Damage Reduction', amount=1, display='1/—', direction='formula',
            condition='class level 7', level=7, excerpt=anchor(
                'BARBARIAN.txt', 'At 7th level, a barbarian gains Damage Reduction')) if level == 7 else
        row(stat='Damage Reduction', amount=1 + (level - 7) // 3, display=f'{1 + (level - 7) // 3}/—',
            direction='formula', condition=f'class level {level}', level=7,
            excerpt=anchor('BARBARIAN.txt', dr_ladder))
        for level in (7, 10, 13, 16, 19)])
    # Prestige and epic sweeps (2026-12-03): typed rows for facts the
    # transcription left untyped, each anchored to its local source sentence.
    additions[('assassin', 'improved-uncanny-dodge')] = dict(effects=[
        row(stat='Armor Class', display='cannot be flanked', direction='set', level=5,
            target={'type': 'armor-class'}, excerpt=anchor(
                'Prestige Class ASSASSIN.txt', 'At 5th level, an assassin can no longer be flanked')),
        row(stat='Sneak Attack', display='cannot be sneak attacked by flanking', direction='forbid',
            level=5, target={'type': 'damage'},
            condition='except by a rogue with at least four more rogue levels', excerpt=anchor(
                'Prestige Class ASSASSIN.txt',
                'a rogue at least four levels higher than the assassin can flank him'))])
    additions[('shadowdancer', 'improved-uncanny-dodge')] = dict(effects=[
        row(stat='Armor Class', display='cannot be flanked', direction='set', level=5,
            target={'type': 'armor-class'}, excerpt=anchor(
                'Prestige Class SHADOWDANCER.txt', 'At 5th level, a shadowdancer can no longer be flanked')),
        row(stat='Sneak Attack', display='cannot be sneak attacked by flanking', direction='forbid',
            level=5, target={'type': 'damage'},
            condition='except by a rogue with at least four more rogue levels', excerpt=anchor(
                'Prestige Class SHADOWDANCER.txt',
                'a rogue at least four levels higher than the shadowdancer can flank her'))])
    additions[('dwarven-defender', 'improved-uncanny-dodge')] = dict(effects=[
        row(stat='Armor Class', display='cannot be flanked', direction='set', level=6,
            target={'type': 'armor-class'}, excerpt=anchor(
                'Prestige Class DWARVEN DEFENDER.txt',
                'At 6th level, a dwarven defender can no longer be flanked')),
        row(stat='Sneak Attack', display='cannot be sneak attacked by flanking', direction='forbid',
            level=6, target={'type': 'damage'},
            condition='except by a rogue with at least four more rogue levels', excerpt=anchor(
                'Prestige Class DWARVEN DEFENDER.txt',
                'a rogue at least four levels higher than the dwarven defender can flank him'))])
    poison_use = 'never risk accidentally poisoning themselves when applying poison to a blade'
    additions[('assassin', 'poison-use')] = dict(effects=[
        row(stat='Poison Use', display='never risks accidentally poisoning herself when applying poison',
            level=1, excerpt=anchor('Prestige Class ASSASSIN.txt', poison_use))])
    additions[('blackguard', 'poison-use')] = dict(effects=[
        row(stat='Poison Use', display='never risks accidentally poisoning himself when applying poison',
            level=1, excerpt=anchor('Prestige Class BLACKGUARD.txt', poison_use))])
    additions[('blackguard', 'aura-of-evil')] = dict(effects=[
        row(stat='Aura of Evil', display='power of the aura equals class level + cleric level',
            direction='formula', level=1, target={'type': 'feature', 'name': 'aura of evil'},
            excerpt=anchor('Prestige Class BLACKGUARD.txt',
                           'The power of a blackguard\'s aura of evil (see the detect evil spell)'))])
    additions[('blackguard', 'smite-good')] = dict(effects=[
        row(stat='Attack Rolls', display='add Charisma bonus', direction='formula', level=2,
            target={'type': 'attack'}, excerpt=anchor(
                'Prestige Class BLACKGUARD.txt',
                'He adds his Charisma modifier (if positive) to his attack roll'))])
    additions[('blackguard', 'command-undead')] = dict(effects=[
        row(stat='Turn Undead', display='commands undead as a cleric of two levels lower',
            direction='grant', level=3, target={'type': 'turning'}, excerpt=anchor(
                'Prestige Class BLACKGUARD.txt',
                'He commands undead as would a cleric of two levels lower'))])
    enhance_ladder = ('For every two levels the character advances past 1st level in the prestige '
                      'class, the magic arrows she creates gain +1 greater potency (+1 at 1st level, '
                      '+2 at 3rd level, +3 at 5th level, +4 at 7th level, and +5 at 9th level).')
    additions[('arcane-archer', 'enhance-arrow')] = dict(effects=[
        row(stat='Enhance Arrow', amount=1 + (level - 1) // 2, display=f'+{1 + (level - 1) // 2} enhancement on nonmagical arrows',
            direction='bonus', bonusType='enhancement', condition=f'class level {level}', level=1,
            target={'type': 'feature', 'name': 'enhance arrow'},
            excerpt=anchor('Prestige Class ARCANE ARCHER.txt', enhance_ladder))
        for level in (1, 3, 5, 7, 9)])
    additions[('arcane-archer', 'imbue-arrow')] = dict(effects=[
        row(stat='Imbue Arrow', display='place an area spell upon an arrow', level=2,
            excerpt=anchor('Prestige Class ARCANE ARCHER.txt',
                           'At 2nd level, an arcane archer gains the ability to place an area spell upon an arrow'))])
    additions[('duelist', 'canny-defense')] = dict(effects=[
        row(stat='Armor Class', display='Intelligence bonus x duelist level', direction='formula',
            level=1, target={'type': 'armor-class'}, excerpt=anchor(
                'Prestige Class DUELIST.txt',
                'When not wearing armor or using a shield, a duelist adds 1 point of Intelligence bonus'))])
    additions[('duelist', 'precise-strike')] = dict(effects=[
        row(stat='Damage Rolls', display='+2d6', dice={'count': 2, 'sides': 6}, direction='bonus',
            condition='class level 10', level=5, target={'type': 'damage'}, excerpt=anchor(
                'Prestige Class DUELIST.txt',
                'At 10th level, the extra damage on a precise strike increases to +2d6'))])
    additions[('dragon-disciple', 'breath-weapon')] = dict(effects=[
        row(stat='Breath Weapon', display='+6d8', direction='formula', condition='class level 10',
            level=3, target={'type': 'feature', 'name': 'breath weapon'}, excerpt=anchor(
                'Prestige Class DRAGON DISCIPLE.txt',
                'when a disciple attains dragon apotheosis at 10th level it reaches its full power at 6d8'))])
    additions[('dragon-disciple', 'wings')] = dict(effects=[
        row(stat='Speed', display='fly at normal land speed, average maneuverability', direction='grant',
            level=9, target={'type': 'speed'}, excerpt=anchor(
                'Prestige Class DRAGON DISCIPLE.txt',
                'He may now fly at a speed equal to his normal land speed, with average maneuverability'))])
    defender_file = 'Prestige Class DWARVEN DEFENDER.txt'
    additions[('dwarven-defender', 'defensive-stance')] = dict(entries=dict(
        condition='defensive stance',
        durationRounds='3 + the newly improved Constitution modifier',
        perDayByClassLevel={'1': 1, '3': 2, '5': 3, '7': 4, '9': 5},
        after="winded: –2 Strength for the remainder of the encounter",
        voluntaryEnd=True, noMovement=True, noPositionShiftingSkills=True,
        source=source(defender_file, line=next(
            i for i, r in enumerate(lines(defender_file), 1)
            if 'A defensive stance lasts for a number of rounds equal to 3' in r))))
    return additions


def correct_class_ability_additions(record):
    """Attach the typed class-ability rows the transcription lacked."""
    return _attach_ability_additions(record, class_ability_additions())


def refresh_class_text(record):
    bounds = CLASS_TEXT_BOUNDS.get(record['id'])
    if not bounds:
        return record

    bounds = CLASS_TEXT_BOUNDS.get(record['id'])
    if not bounds:
        return record
    text = lines(record['file'])
    updated = []
    for ability in record['abilities']:
        if ability['id'] in bounds:
            heading, stop = bounds[ability['id']]
            start, = (i for i, row in enumerate(text) if row.startswith(heading))
            end = next(i for i in range(start + 1, len(text)) if text[i].startswith(stop)) if stop else start + 1
            description = '\n'.join(text[start:end]).removeprefix(heading).strip()
            ability = dict(ability, description=description, source=source(record['file'], line=start + 1))
            if ability['id'] == 'weapon-and-armor-proficiency':
                record = dict(record, proficiencies=dict(record['proficiencies'], raw=description))
        updated.append(ability)
    return dict(record, abilities=updated)


def type_stat_block_numbers(entry, source):
    """Type the fixed stat-block numbers of a standalone Improved Familiar definition.

    Mount projection and the special-mount package read typed fields, so creatures
    whose only record is a stat block (worg, hippogriff, howler, winter-wolf) get
    their canon numbers extracted here, with the block itself kept as the source.
    """
    text = entry['statBlockText']
    lines_block = text.splitlines()

    def value(label):
        if label not in lines_block:
            return None
        return lines_block[lines_block.index(label) + 1].strip()

    hit_dice = value('Hit Dice')
    if hit_dice:
        entry['hitDiceText'] = hit_dice
        if (hp := re.search(r'\((\d+)\s*hp\)', hit_dice)):
            entry['hitPoints'] = int(hp[1])
    scores = {key: (int(v) if (v := value(key.upper())) and v not in ('—', '-') else None)
              for key in ('str', 'dex', 'con', 'int', 'wis', 'cha')}
    if any(score is not None for score in scores.values()):
        entry['abilityScores'] = scores
    if (saves := value('Fort / Ref / Will')):
        parts = [signed_int(part) for part in saves.split('/')]
        if len(parts) == 3:
            entry['saves'] = dict(zip(('fort', 'ref', 'will'), parts))
    if (bab := value('Base Attack / Grapple')):
        attack, grapple = (signed_int(part) for part in bab.split('/'))
        entry['baseAttackBonus'], entry['grappleBonus'] = attack, grapple
    if (initiative := value('Initiative')):
        try:
            entry['initiative'] = signed_int(initiative)
        except ValueError:
            pass
    if (speed := value('Speed')):
        if (land := re.search(r'(?:Land\s+)?(\d+)\s*ft', speed, re.I)):
            entry['landSpeedFt'] = int(land[1])
        if (climb := re.search(r'climb (\d+) ft', speed, re.I)):
            entry['climbSpeedFt'] = int(climb[1])
        if (fly := re.search(r'fly (\d+) ft\.? \(([^)]+)\)', speed, re.I)):
            entry['flight'] = dict(speedFt=int(fly[1]), maneuverability=fly[2].lower())
    for offset, line in enumerate(lines_block):
        if line.startswith('Carrying Capacity:'):
            try:
                entry['carryingCapacity'] = dict(
                    capacity_from_prose('\n'.join(lines_block[offset:offset + 4])),
                    source=source(entry['source']['file'],
                                  line=entry['source']['line'] + offset + 1))
            except ValueError:
                pass
            break


def unusual_mount_catalog(source, companions, improved_familiars):
    """Canon purchase prices for unusual mounts from their stat-block sources.

    The equipment chapters price ordinary stock; unusual mounts list egg, young,
    and professional-trainer prices inside their own stat blocks instead
    (UNUSUAL MOUNTS.txt, plus IMPROVED FAMILIARS.txt for the hippogriff). Each
    entry names its creature definition; the rearing DC and weeks come from that
    definition's training text, so the purchase record stays price-only.
    """
    by_tokens = {}
    for definition in [*companions.values(),
                       *(entry for entry in improved_familiars.values() if 'statBlockText' in entry)]:
        by_tokens[frozenset(definition['name'].casefold().replace(',', ' ').split())] = definition
    result = {}
    stage_names = {'egg': 'egg', 'young': 'young', 'chicks': 'chick'}
    for file in ('UNUSUAL MOUNTS.txt', 'IMPROVED FAMILIARS.txt'):
      text = lines(file)
      for line_no, raw in enumerate(text, 1):
        subject = re.match(r'^([A-Z][\w ]*?) eggs are worth', raw)
        if not subject:
            continue
        definition = by_tokens.get(frozenset(subject[1].casefold().split()))
        if definition is None:
            raise ValueError(f'Unusual mount price names no catalog creature: line {line_no}')
        prices = [(stage.rstrip('s') if stage.startswith('egg') else stage,
                   int(value.replace(',', ''))) for stage, value in
                  re.findall(r'\b(eggs?|young|chicks) are worth ([\d,]+) gp', raw)]
        fee = re.search(r'trainers charge ([\d,]+) gp to rear or train', raw)
        if not prices or not fee:
            raise ValueError(f'Incomplete unusual mount purchase record: line {line_no}')
        training = definition.get('combatRidingTraining')
        if not training:
            raise ValueError(f'Unusual mount purchase without typed training: {definition["id"]}')
        restriction = re.search(r'serves an? (good|neutral|evil|lawful|chaotic)(?: or (good|neutral|evil|lawful|chaotic))? master', raw)
        allowed_moral = [axis for axis in (restriction[1], restriction[2]) if axis] if restriction else None
        if re.search(r'is a good creature|serves a good', raw) and not allowed_moral:
            allowed_moral = ['good']
        for stage, price_gp in prices:
            stage_id = 'egg' if stage.startswith('egg') else 'young'
            key = f'{definition["id"]}-{stage_id}'
            if key in result:
                raise ValueError(f'Duplicate unusual mount purchase: {key}')
            result[key] = dict(id=key, creatureId=definition['id'], stage=stage_id,
                               name=f'{definition["name"]} {stage_names[stage]}',
                               priceCp=100 * price_gp, trainerFeeCp=100 * int(fee[1].replace(',', '')),
                               trainingDc=training['dc'], trainingWeeks=training['weeks'],
                               requiresFriendly=training.get('requiresFriendly', False),
                               **({'masterMoralAxes': allowed_moral} if allowed_moral else {}),
                               source=source(file, line=line_no))
    if not result:
        raise ValueError('No unusual mount purchase prices parsed')
    return result


def paladin_mount_service():
    file = 'PALADIN.txt'
    text = lines(file)
    def extract(pattern):
        (line, match), = ((i, match) for i, row in enumerate(text, 1)
                         if (match := re.search(pattern, row)))
        return line, match
    feature_line, gate = extract(r'^Special Mount \(Sp\): Upon reaching (\d+)th level')
    call_line, call = extract(r'^Once per day, as a (full-round) action,.*? (\d+) hours per paladin level;.*?as a (free) action')
    death_line, death = extract(r'^Should the paladin.s mount die.*?for (thirty) days.*?takes a ([\u2013-]\d+) penalty')
    recovery_line, _ = extract(r'^Special Mount Recovery \(Campaign Rule\): Dismissal or expiry clears')
    roles = lines('CREATURE ROLES.txt')
    ruling_line, = (i for i, row in enumerate(roles, 1) if row.startswith('Campaign ruling: Any creature flagged as a mount'))
    return dict(alternateCandidates=dict(anyMountFlagged=True, requiresDmApproval=True,
                    advancementAndBalance='deferred-unless-profile-confirmed',
                    source=source('CREATURE ROLES.txt', line=ruling_line)),
                minimumPaladinLevel=int(gate[1]), callsPerDay=1, callAction=call[1],
                hoursPerPaladinLevel=int(call[2]), dismissAction=call[3],
                deathLockoutDays={'thirty': 30}[death[1]], deathAttackDamagePenalty=signed_int(death[2]),
                source=source(file, line=call_line), featureSource=source(file, line=feature_line),
                deathSource=source(file, line=death_line), recoverySource=source(file, line=recovery_line))


def purchase_catalog(items):
    file = 'STARTING EQUIPMENT.txt'
    heading = 'Table: First-Level Equipment'
    groups = {}
    seen = set()
    for line, (item_id, group) in table(file, heading):
        if item_id in seen or items.get(item_id, {}).get('priceCp') is None:
            raise ValueError(f'Expected a unique, priced starting item: {file}:{line}: {item_id}')
        seen.add(item_id)
        groups.setdefault(group, []).append(item_id)
    return dict(priceField='priceCp', firstLevelGeneration=dict(characterLevel=1,
                itemIdsByGroup=groups, source=source(file, heading=heading)))


def custody_catalog(items):
    file = 'STARTING EQUIPMENT.txt'
    heading = 'Table: Inventory Containers'
    ids, capacities, mount_light, wear_slots, line_by_id = [], {}, [], {}, {}
    for row_line, row in table(file, heading):
        item_id = row[0]
        limit, slot = (list(row[1:]) + ['', ''])[:2]
        if item_id in ids or item_id not in items:
            raise ValueError(f'Invalid inventory container catalogue: {item_id}')
        ids.append(item_id)
        line_by_id[item_id] = row_line
        if slot:
            if slot not in ('back', 'belt', 'saddle'):
                raise ValueError(f'Unknown container wear slot: {slot}')
            wear_slots[item_id] = [slot]
            items[item_id]['allowedSlotIds'] = [slot]
        if limit == 'mount-light-load':
            mount_light.append(item_id)
        elif limit:
            capacities[item_id] = dict(limitLb=int(limit), source=source(file, line=row_line))
    vehicle_file = 'PULLED VEHICLES.txt'
    vehicles = [items['gear:' + slug(name)]['id'] for _, (name, _) in table(vehicle_file, 'Table: Pulled Vehicles')]
    if len(set(ids + vehicles)) != len(ids + vehicles) or not set(vehicles) <= items.keys():
        raise ValueError('Invalid vehicle container catalogue')
    vehicle_line, = (i for i, text in enumerate(lines(file), 1)
                     if text.startswith('Vehicles as Containers (Campaign Rule'))
    storage_line, = (i for i, text in enumerate(lines(file), 1) if text.startswith('World Storage (Campaign Rule):'))
    armor_line, = (i for i, text in enumerate(lines('ARMOR.txt'), 1)
                   if 'Normal saddlebags can hold up to' in text)
    return dict(locationKinds=['carrier', 'container', 'world'], containerItemIds=ids + vehicles,
                containerCapacityLb=capacities,
                mountLightLoadContainerIds=[dict(itemId=key, source=source('ARMOR.txt', line=armor_line),
                                                 campaignSource=source(file, line=line_by_id[key]))
                                            for key in mount_light],
                vehicleContainerIds=[dict(itemId=key, source=source(file, line=vehicle_line))
                                     for key in vehicles],
                worldStorage=dict(source=source(file, line=storage_line)),
                source=source(file, heading=heading))


# The Monster Manual erratum classifies damage reduction as extraordinary or
# supernatural "if it is not specified". These are the printed guidelines
# verbatim; damage types the guidelines do not name (good, evil, epic) stay
# unclassified rather than inferred (ERRATA-AUDIT.md).
def stamp_damage_reduction_kinds(node):
    """Walk the built core and classify every typed damage reduction."""
    if isinstance(node, dict):
        reduction = node.get('damageReduction')
        if isinstance(reduction, dict) and reduction.get('damageType'):
            kind = damage_reduction_kind(reduction['damageType'])
            if kind:
                reduction['kind'] = kind
            else:
                reduction.pop('kind', None)
        for value in node.values():
            stamp_damage_reduction_kinds(value)
    elif isinstance(node, list):
        for value in node:
            stamp_damage_reduction_kinds(value)


def trade_catalog():
    file = 'COIN AND TRADE.txt'
    coin_heading = 'Table: Coin Denominations'
    sale_heading = 'Table: Standard Gear Sale'
    coins = {coin: int(value) for _, (coin, value) in table(file, coin_heading)}
    (line, (numerator, denominator, rounding, excluded)), = table(file, sale_heading)
    if sorted(coins.values()) != [1, 10, 100, 1000] or not (0 < int(numerator) <= int(denominator)) or rounding != 'down-per-item':
        raise ValueError('Invalid coin or sale policy')
    return dict(purse=dict(denominationsCp=coins, source=source(file, heading=coin_heading)),
                sale=dict(priceNumerator=int(numerator), priceDenominator=int(denominator),
                          rounding=rounding, excludedCategories=[excluded], source=source(file, line=line)))


# The summon-list and companion catalogs name a few bestiary creatures in a
# form the monster ids do not slug to (a Monster Manual Greek-named devil,
# the hellcat's bezekira, the sample celestial charger); the generic '(any)'
# rows stand for every element's or every mephit's block.
MONSTER_ROLE_ALIASES = {
    'devil-barbed': ['barbed-devil-hamatula'], 'devil-bearded': ['bearded-devil-barbazu'],
    'devil-bone': ['bone-devil-osyluth'], 'devil-chain': ['chain-devil-kyton'],
    'hellcat': ['hellcat-bezekira'],
    'unicorn-celestial-charger': ['celestial-charger-7th-level-cleric'],
    'celestial-charger': ['celestial-charger-7th-level-cleric'],
    'vargouille-without-kiss': ['vargouille'],
}
ROMAN_LEVELS = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9}


def summon_row_monster_ids(name, monster_ids):
    """The bestiary ids one summon-list row names: the template prefix,
    footnote digits, asterisks, '(animal)'-style qualifiers and '[NG; ...]'
    tags dropped; 'Archon, hound' read as 'hound archon'; '(any)' and the
    bare elder-elemental row expanded to every element (or every mephit)."""
    base = re.sub(r'^(Celestial|Fiendish) ', '', name)
    base = re.sub(r'\[[^\]]*\]', '', base)
    any_kind = '(any)' in base
    base = re.sub(r'\([^)]*\)', '', base).replace('*', '')
    base = re.sub(r'(?<=[A-Za-z])\d+\b', '', base).strip(' ,')
    if base.lower() == 'mephit' and any_kind:
        return sorted(monster_id for monster_id in monster_ids if monster_id.endswith('-mephit'))
    parts = [part.strip() for part in base.split(',')]
    if parts[0].lower() == 'elemental' and len(parts) == 2:
        size = slug(parts[1])
        return [f'{element}-elemental-{size}' for element in ('air', 'earth', 'fire', 'water')
                if f'{element}-elemental-{size}' in monster_ids]
    candidates = [slug(base)]
    if len(parts) == 2:
        candidates.append(slug(f'{parts[1]} {parts[0]}'))
    for candidate in candidates:
        if candidate in MONSTER_ROLE_ALIASES:
            return MONSTER_ROLE_ALIASES[candidate]
        if candidate in monster_ids:
            return [candidate]
    return []


def apply_monster_roles(monsters, companions, improved_familiars, unusual_mounts,
                        spell_effects, races):
    """Each bestiary record's companion, mount, cohort, summon and race
    roles, read only from the corpus's own lists (CREATURE ROLES.txt rows,
    the improved-familiar table, UNUSUAL MOUNTS.txt, the Level Adjustment
    '(cohort)' marker, the summon monster / summon nature's ally lists, the
    race catalog). A role the lists do not name is null — 'not listed',
    not 'cannot'. Fails closed on a role id that names no bestiary record
    only where the id was mapped explicitly."""
    monster_ids = set(monsters)

    def monster_targets(creature_id):
        if creature_id in MONSTER_ROLE_ALIASES:
            return MONSTER_ROLE_ALIASES[creature_id]
        if creature_id in monster_ids:
            return [creature_id]
        mephit = re.match(r'^mephit-(\w+)$', creature_id)
        if mephit and f'{mephit.group(1)}-mephit' in monster_ids:
            return [f'{mephit.group(1)}-mephit']
        return []

    for alias_targets in MONSTER_ROLE_ALIASES.values():
        for target in alias_targets:
            if target not in monster_ids:
                raise ValueError(f'Monster role alias names no bestiary record: {target}')
    roles = {monster_id: dict(
        familiar=None, improvedFamiliar=None, animalCompanion=None, mount=None,
        beastOfBurden=None, paladinMount=None, unusualMount=None, cohort=None,
        summonMonster=None, summonNaturesAlly=None, playableRace=None)
        for monster_id in monsters}
    for creature_id, creature in companions.items():
        flags = set(creature.get('roleFlags') or ())
        ref = dict(registry='creaturesById', creatureId=creature_id)
        for target in monster_targets(creature_id):
            entry = roles[target]
            if 'familiar' in flags:
                entry['familiar'] = dict(ref)
            if 'animal-companion' in flags:
                entry['animalCompanion'] = dict(
                    ref, minimumEffectiveDruidLevel=creature.get('minimumEffectiveDruidLevel'))
            if 'mount' in flags:
                entry['mount'] = dict(ref, role=creature.get('role'))
            if 'beast-of-burden' in flags:
                entry['beastOfBurden'] = dict(ref)
            if 'paladin-mount' in flags:
                entry['paladinMount'] = dict(
                    ref, requiresDmApproval=bool(creature.get('paladinMountRequiresApproval')))
    for option_id, option in improved_familiars.items():
        flags = set(option.get('roleFlags') or ())
        ref = dict(registry='improvedFamiliarOptionsById', optionId=option_id)
        for target in monster_targets(option.get('creatureId') or option_id):
            entry = roles[target]
            entry['improvedFamiliar'] = dict(
                ref, alignmentId=option.get('alignmentId'),
                minimumEffectiveArcaneCasterLevel=option.get('minimumEffectiveArcaneCasterLevel'))
            # The CREATURE ROLES.txt row's other flags (the worg, winter
            # wolf, howler and hippogriff are also mounts).
            if 'mount' in flags and entry['mount'] is None:
                entry['mount'] = dict(ref, role=None)
            if 'paladin-mount' in flags and entry['paladinMount'] is None:
                entry['paladinMount'] = dict(
                    ref, requiresDmApproval=bool(option.get('paladinMountRequiresApproval')))
    for purchase_id, purchase in unusual_mounts.items():
        for target in monster_targets(purchase['creatureId']):
            entry = roles[target]
            entry['unusualMount'] = entry['unusualMount'] or dict(
                registry='unusualMountPurchasesById', purchaseIds=[])
            entry['unusualMount']['purchaseIds'].append(purchase_id)
    for monster_id, record in monsters.items():
        if '(cohort)' in (record.get('levelAdjustmentText') or ''):
            roles[monster_id]['cohort'] = dict(levelAdjustment=record['levelAdjustment'],
                                               levelAdjustmentText=record['levelAdjustmentText'])
    for spell_id, rows in spell_effects.items():
        family = re.match(r'^(summon-monster|summon-natures-ally)-([ivx]+)$', spell_id)
        if family is None:
            continue
        key = 'summonMonster' if family.group(1) == 'summon-monster' else 'summonNaturesAlly'
        for row in rows:
            if row.get('operation') != 'summon-list':
                continue
            for list_level, entries in row['levels'].items():
                for listed in entries:
                    for target in summon_row_monster_ids(listed['name'], monster_ids):
                        entry = roles[target]
                        entry[key] = entry[key] or []
                        level = int(list_level)
                        if not any(found['listLevel'] == level and found['name'] == listed['name']
                                   for found in entry[key]):
                            entry[key].append(dict(spellId=spell_id, listLevel=level,
                                                   name=listed['name'],
                                                   templateId=listed.get('templateId')))
    for race in races:
        for target in (race['id'], f"{race['id']}-1st-level-warrior"):
            if target in monster_ids:
                roles[target]['playableRace'] = dict(raceId=race['id'],
                                                     source=race.get('source'))
    for monster_id, record in monsters.items():
        for key in ('summonMonster', 'summonNaturesAlly'):
            if roles[monster_id][key]:
                roles[monster_id][key].sort(key=lambda found: (found['listLevel'], found['name']))
        record['roles'] = roles[monster_id]



CROSS_CATALOG_REGISTRIES = ('creaturesById', 'improvedFamiliarOptionsById', 'summonCreaturesById',
                            'undeadCreaturesById', 'outsidersById', 'animalsById', 'feyById',
                            'verminById')


def link_monster_copies(monsters, registries):
    """The older companion catalogs carry their own copies of 131 bestiary
    creatures (OUTSIDERS.txt, ELEMENTALS.txt, IMPROVED FAMILIARS.txt, ...).
    Both copies stay; each pair is cross-linked — the monster record lists
    its copies under crossReferences, each copy names its monsterId. A pair
    matches by id, by the name's slug, by the improved-familiar creatureId,
    by the 'mephit-air' → 'air-mephit' order, by MONSTER_ROLE_ALIASES, or by
    the bestiary name less its parenthetical ('Barbed Devil (Hamatula)' →
    OUTSIDERS 'barbed-devil') when that base name is unique."""
    bases = {}
    for monster_id, monster in monsters.items():
        name = monster.get('name') or ''
        if '(' in name:
            bases.setdefault(slug(re.sub(r'\s*\(.*?\)\s*$', '', name)), []).append(monster_id)
    unique_bases = {base: ids[0] for base, ids in bases.items()
                    if len(ids) == 1 and base not in monsters}

    def target(record_id, record):
        candidates = [record.get('creatureId'), record_id, slug(record.get('name') or '')]
        for candidate in filter(None, candidates):
            if candidate in MONSTER_ROLE_ALIASES:
                return MONSTER_ROLE_ALIASES[candidate][0]
            if candidate in monsters:
                return candidate
            if candidate in unique_bases:
                return unique_bases[candidate]
            mephit = re.match(r'^mephit-(\w+)$', candidate)
            if mephit and f'{mephit.group(1)}-mephit' in monsters:
                return f'{mephit.group(1)}-mephit'
        return None

    for monster in monsters.values():
        monster.pop('crossReferences', None)
    for registry_name in CROSS_CATALOG_REGISTRIES:
        for record_id, record in registries[registry_name].items():
            monster_id = target(record_id, record)
            if monster_id is None:
                continue
            record['monsterId'] = monster_id
            monsters[monster_id].setdefault('crossReferences', []).append(
                dict(registry=registry_name, recordId=record_id))


def validate_summon_creature_rows(spell_effects, **registries):
    """Every summon-creature row's creatureChoices entry resolves in its
    named registry, and every awaitingTranscription name stays absent from
    all creature registries: a newly transcribed block must be promoted into
    the choice list, not left silently awaiting (fail closed)."""
    for spell_id, rows in spell_effects.items():
        for row in rows:
            for choice in row.get('creatureChoices', ()):
                registry = registries.get(choice.get('registry'))
                if registry is None or choice.get('creatureId') not in registry:
                    raise ValueError(f'summon-creature row for {spell_id} has an '
                                     f'unresolvable creature choice: {choice!r}')
            for awaiting in row.get('awaitingTranscription', ()):
                for registry in registries.values():
                    if any(record.get('name', '').casefold() == awaiting.casefold()
                           for record in registry.values()):
                        raise ValueError(
                            f'{spell_id}: {awaiting!r} has a transcribed block \u2014 promote '
                            'it into the summon-creature choice list')


def apply_derived_carrying_capacity(all_definitions, capacity_table, size_categories):
    """Type a derived carryingCapacity for every mount-flagged creature whose
    source prints no capacity prose (tools/carrying_capacity.py; engine extra,
    re-derived by the mount audit). Fails closed on table drift: a flagged
    creature without prose or a limb-class row, or a limb-class row whose
    creature is unflagged or prose-typed, is a bake error.
    """
    try:
        from .carrying_capacity import HEAVY_LOAD_LB as capacity_heavy, QUADRUPED_SIZE_MULTIPLIERS, BIPED_SIZE_MULTIPLIERS
    except ImportError:
        from carrying_capacity import HEAVY_LOAD_LB as capacity_heavy, QUADRUPED_SIZE_MULTIPLIERS, BIPED_SIZE_MULTIPLIERS
    sourced_heavy = {row['strength']: row['heavyLb'] for row in capacity_table}
    if sourced_heavy != capacity_heavy:
        raise ValueError('carrying_capacity.HEAVY_LOAD_LB drifted from the sourced RULES.txt table')
    for size_id, multipliers in (('quadruped', QUADRUPED_SIZE_MULTIPLIERS), ('biped', BIPED_SIZE_MULTIPLIERS)):
        for kind, multiplier in multipliers.items():
            sourced = size_categories[kind]['carryMultipliers'][size_id]
            if float(sourced) != multiplier:
                raise ValueError(f'carrying_capacity {size_id} {kind} multiplier {multiplier} '
                                 f'drifted from the sourced size category ({sourced})')
    flagged = {key: value for key, value in all_definitions.items()
               if {'mount', 'beast-of-burden'}.intersection(value.get('roleFlags', ()))}
    for definition_id, definition in sorted(flagged.items()):
        if 'carryingCapacity' in definition:
            continue
        if definition_id not in CAPACITY_LIMB_CLASS:
            raise ValueError(f'Mount-flagged creature without capacity prose or limb class: {definition_id}')
        limb_class, limb_reason = CAPACITY_LIMB_CLASS[definition_id]
        definition['carryingCapacity'] = derived_carrying_capacity(
            definition_id, definition['abilityScores'], definition['sizeId'], limb_class, limb_reason)
    stale = sorted(key for key, (limb_class, _reason) in CAPACITY_LIMB_CLASS.items()
                   if key not in flagged or 'derived' not in flagged[key].get('carryingCapacity', {}))
    if stale:
        raise ValueError(f'Stale carrying-capacity limb-class rows: {stale}')


def build(old):
    template_catalogue = ((old.get('companions') or {}).get('templateCatalogue')
                          or json.loads(PATH.read_text(encoding='utf-8'))
                          ['companions']['templateCatalogue'])
    template_catalogue = normalize_templates.normalize(template_catalogue)
    meta = old['meta'].copy()
    if old.get('schemaVersion') == 2:
        # A group the engine grows (characterOptions) may be absent from an
        # older core; the fresh build below fills it from the sources.
        groups = {group: {key: old.get(group, {}).get(key) for key in keys}
                  for group, keys in GROUPS.items()}
        lookups = old['mechanics']['lookups']
    else:
        groups = {group: {key: old[key] for key in keys} for group, keys in GROUPS.items()}
        assert set(old) == {'meta', *(key for keys in GROUPS.values() for key in keys)}
        lookups = meta.pop('rules')
        meta['title'] = 'Fluffy Robot — D&D 3.5 Rules Core'
    for key in ('generatedAt', 'revisedAt', 'revision', 'placeholders', 'countDefinitions',
                'schema', 'validation', 'counts', 'legacySchema', 'legacyValidation', 'legacyCounts'):
        meta.pop(key, None)
    meta['schemaNote'] = 'Schema version 2; see integration-guide.md for consumer paths and README.md for automation boundaries. Campaign state is separate.'
    groups['mechanics']['lookups'] = {key: value for key, value in lookups.items() if key != 'bonusSpellsTable'}
    groups['mechanics']['listenCheckDCs'] = correct_listen_dcs(groups['mechanics']['listenCheckDCs'])
    object_hp = object_hit_points_catalog()
    groups['mechanics']['objectHitPointsByTypeId'] = object_hp['byTypeId']
    groups['mechanics']['objectHitPointsSizeNote'] = object_hp['sizeNote']
    groups['mechanics']['scrollActivationRules'] = scroll_activation_catalog()
    groups['mechanics']['experienceAwards'] = experience_awards_catalog()
    groups['mechanics']['encounterLevels'] = encounter_levels_catalog()
    groups['mechanics']['epicExperienceAwards'] = epic_experience_awards_catalog()
    groups['mechanics']['epicEncounterNumbers'] = epic_encounter_numbers_catalog()
    # Bonus spells for spell levels above 9th (epic slots granted by Improved
    # Spell Capacity) continue the same progression; the epic prose states the
    # extension explicitly, so the corpus rule carries it for its consumers.
    epic_prose = ('If the character has a high enough ability modifier to gain one or more bonus '
                  'spells for this spell level, she also gains those bonus spells for this spell level.')
    epic_lines = lines('EPIC FEATS.txt')
    for rule in groups['mechanics']['rules']:
        if rule['id'] == 'ability-modifiers-and-bonus-spells':
            rule['source'] = {key: value for key, value in rule['source'].items() if key != 'note'}
            rule['mechanic']['epicExtension'] = dict(
                condition='spell level above 9 (Improved Spell Capacity epic slots)',
                formula='1 + floor((modifier - level) / 4)',
                appliesWhen='modifier >= level',
                prose=epic_prose,
                source=source('EPIC FEATS.txt', line=next(
                    i for i, row in enumerate(epic_lines, 1) if epic_prose in row)))
    # Keep the special-mount feature prose aligned with its class sources.
    refreshed = []
    for record in groups['progression']['classes']:
        if record['id'] in ('paladin', 'epic-paladin'):
            text = lines(record['file'])
            heading = 'Special Mount (Sp):' if record['id'] == 'paladin' else 'Special Mount:'
            start = next(i for i, line in enumerate(text) if line.startswith(heading))
            end = (next(i for i in range(start + 1, len(text)) if text[i].startswith('Remove Disease (Sp):'))
                   if record['id'] == 'paladin' else start + 1)
            description = '\n'.join(text[start:end]).removeprefix(heading).strip()
            record = dict(record, abilities=[dict(ability, description=description)
                if ability['id'] == 'special-mount' else ability for ability in record['abilities']])
        refreshed.append(attach_rage_mechanics(refresh_class_text(correct_bardic_music(
            correct_class_ability_additions(correct_effect_levels(correct_gained_levels(record)))))))
    groups['progression']['classes'] = refreshed
    generated_rules = progression_rules(lines, copper)
    generated_ids = {rule['id'] for rule in generated_rules}
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules']
                                    if rule['id'] not in generated_ids] + generated_rules
    groups['progression']['ruleIds'] = [rule['id'] for rule in generated_rules]
    # Stamp each domain's alignment requirement from the canon prerequisite lines;
    # domains without one carry the neutral-on-both-axes default (open to all).
    parsed_domains = domain_prerequisites(lines('DOMAINS.txt'))
    domain_skills = domain_skill_catalog(lines('DOMAINS.txt'))
    stamped_domains = []
    for record in groups['magic']['domains']:
        requirement = parsed_domains.get(record['name'].casefold())
        if requirement is None:
            raise ValueError(f'Domain missing from DOMAINS.txt: {record["id"]}')
        line = requirement['line']
        axes = {axis: requirement[axis] for axis in ('orderAxis', 'moralAxis')}
        stamped_domains.append(dict(record, source=source('DOMAINS.txt', line=requirement['headingLine']),
                                    alignmentRequirement=dict(
            axes, source=source('DOMAINS.txt', line=line) if line else None),
            skillRules=domain_skills.get(record['id'], {})))
    groups['magic']['domains'] = stamped_domains
    # Reject catalog-only synergies absent from the checked-in rules source.
    groups['skills']['synergies'] = [row for row in groups['skills']['synergies']
                                   if row['id'] not in UNVERIFIED_SYNERGIES]
    # Control Shape (monster/nonepic intake): typed from its SKILLS.txt block
    # like every generated record, sorted in among the carried skill catalog.
    control = control_shape_skill(lines, source)
    carried_skills = [skill for skill in groups['skills']['skills'] if skill['id'] != control['id']]
    if [skill['id'] for skill in carried_skills] != sorted(skill['id'] for skill in carried_skills):
        raise ValueError('Carried skills list is not id-sorted')
    groups['skills']['skills'] = sorted([*carried_skills, control], key=lambda skill: skill['id'])
    # The legacy skill reference embeds these same unsupported sentences too.
    for skill in groups['skills']['skills']:
        for part in skill['parts']:
            if part['label'] == 'Synergy':
                part['blocks'] = [block for block in part['blocks']
                                  if block.get('text') not in UNVERIFIED_SYNERGY_TEXTS]
        skill['parts'] = [part for part in skill['parts'] if part['blocks']]
    canon_skills = '\n'.join(lines('SKILLS.txt')).replace('\'', "'").replace('–', '-')
    for row in groups['skills']['synergies']:
        if row['text'].replace('\'', "'").replace('–', '-') not in canon_skills:
            raise ValueError(f"Synergy source drift: {row['id']}")
    stamp_skill_flags(groups, source)
    swaps = list(spell_swap_rules(lines, groups['progression']['classes']))
    swap_by_class = {rule['appliesTo']['classIds'][0]: rule['id'] for rule in swaps}
    retired_ids = {'spell-replacement', *swap_by_class.values()}
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules']
                                    if rule['id'] not in retired_ids] + swaps
    classes = []
    for record in groups['progression']['classes']:
        record = record.copy()
        if record['id'] == 'wizard':
            rows = lines('WIZARD.txt')
            start = next(i for i, line in enumerate(rows) if line.startswith('Spellbooks:'))
            end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith('SCHOOL SPECIALIZATION'))
            description = '\n'.join(rows[start:end]).strip().removeprefix('Spellbooks: ')
            record['abilities'] = [dict(ability, description=description, source=source('WIZARD.txt', line=start + 1))
                                   if ability['id'] == 'spellbooks' else ability for ability in record['abilities']]
        if record['id'] == 'druid':
            rows = lines('DRUID.txt')
            start = next(i for i, line in enumerate(rows) if line.startswith('A druid also knows Druidic'))
            record['languages'] = dict(automatic=['Druidic'], source=source('DRUID.txt', line=start + 1))
        if record['id'] == 'magewright':
            rows = lines('NPC MAGEWRIGHT.txt')
            start = next(i for i, line in enumerate(rows) if line.startswith('Spell Mastery:'))
            record['spellcasting']['knownSpellLedger'] = dict(kind='mastery', source=source('NPC MAGEWRIGHT.txt', line=start + 1))
        stamp_prestige_admission(record, source, lines)
        if record['id'] in swap_by_class:
            rule_ids = [rule_id for rule_id in record.get('ruleIds', []) if rule_id not in retired_ids]
            record['ruleIds'] = rule_ids + [swap_by_class[record['id']]]
        classes.append(record)
    continuity = list(continuity_rules(lines))
    continuity_by_class = {rule['appliesTo']['classIds'][0]: rule['id'] for rule in continuity}
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules']
                                    if rule['id'] not in {'monk-continuous-levels', *continuity_by_class.values()}] + continuity
    for record in classes:
        if 'monk-continuous-levels' in record.get('ruleIds', []):
            record['ruleIds'] = [key for key in record['ruleIds'] if key != 'monk-continuous-levels']
            if not record['ruleIds']:
                del record['ruleIds']
        rule_id = continuity_by_class.get(record['id'])
        if rule_id and rule_id not in record.get('ruleIds', []):
            record['ruleIds'] = [*record.get('ruleIds', []), rule_id]
    groups['progression']['classes'] = classes
    spells = []
    source_spells = spell_sources(lines)
    for spell in groups['magic']['spells']:
        spell = spell.copy()
        for alias, canonical in (('description', 'longDescription'), ('summary', 'shortDescription')):
            if alias in spell:
                if spell[alias] != spell.get(canonical):
                    raise ValueError(f"Non-duplicate spell field: {spell['id']}.{alias}")
                del spell[alias]
        if spell['file'] == 'SPELLBOOK.txt':
            spell['shortDescription'], spell['longDescription'] = source_spells[normalized(spell['name'])]
        # Transcription fix (2026-12-04): the pre-generator spell records for
        # dispel chaos, dispel good, and dispel law carried the dispel-evil
        # target verbatim ("a touched evil creature", "an evil spell"). The
        # prose and each spell's descriptor name its own opposed alignment, so
        # the carried target is corrected per spell here.
        dispel_opposed = {'dispel-chaos': 'chaotic', 'dispel-good': 'good', 'dispel-law': 'lawful'}
        if spell['id'] in dispel_opposed:
            word = dispel_opposed[spell['id']]
            spell['target'] = dict(spell['target'], raw=(
                f'You and a touched {word} creature from another plane; or you and an '
                f'enchantment or {word} spell on a touched creature or object'))
        if attack := spell_attack_profile(spell):
            spell['attackProfile'] = attack
        else:
            spell.pop('attackProfile', None)
        spell['componentProfile'] = component_profile(spell)
        spells.append(spell)
    groups['magic']['schoolsById'] = {slug(name): dict(name=name, focusEligible=name != 'Universal')
                                      for name in sorted({spell['school'] for spell in spells})}
    for spell in spells:
        spell['schoolId'] = slug(spell['school'])
        spell['timing'] = dict(casting=casting_timing(spell['castingTime']['raw']),
                               duration=duration_timing(spell['duration']['raw']))
    groups['magic']['spells'] = spells
    feat_rule_id = 'feat-selection-uniqueness'
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules'] if rule['id'] != feat_rule_id]
    groups['mechanics']['rules'].append(dict(id=feat_rule_id, name='Feat Selection Uniqueness',
        category='feat-selection', status='structured', source=source('RULES.txt', heading='FEAT SELECTION UNIQUENESS'),
        mechanic={'kind': 'feat-selection', 'defaultMaxTakes': 1, 'evaluateAt': 'selection-level',
                  'countGrantedFeats': True, 'unknownPrerequisitePolicy': 'needs-review'}))
    dr_rule_id = 'damage-reduction-type-classification'
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules'] if rule['id'] != dr_rule_id]
    groups['mechanics']['rules'].append(dict(id=dr_rule_id, name='Damage Reduction Type Classification',
        category='combat', status='structured', source=source('SPECIAL ABILITIES.txt', heading='DAMAGE REDUCTION'),
        mechanic={'kind': 'damage-reduction-classification',
                  'extraordinaryTypes': ['slashing', 'piercing', 'bludgeoning', 'adamantine', 'none'],
                  'supernaturalTypes': ['silver', 'cold iron', 'magic', 'chaotic', 'lawful', 'holy', 'unholy'],
                  'unaddressedTypesStayUnclassified': True,
                  'appliedWhen': 'not specified'}))
    feat_records = encode_feats(index(feats()),
                                table('EPIC FEATS.txt', 'Table: Normal Maximum Spellcasting Prerequisites'))
    epic_file = 'EPIC FEATS.txt'
    epic_line, epic_minimum = next((i, int(match[1])) for i, text in enumerate(lines(epic_file), 1)
                                  if (match := re.match(r'All epic feats require a minimum character level of (\d+)', text)))
    epic_requirement = dict(kind='level', key='character', minimum=epic_minimum,
                            source=source(epic_file, line=epic_line))
    # REPUTATION.txt's feats join the main pipe: injected before catalogs()
    # emits their rows, so they land in feats.byId with automation flipped by
    # the usual effect pass.
    for record in reputation_feat_records():
        if record['id'] in feat_records:
            raise ValueError(f'Reputation feat collides with FEATS.txt: {record["id"]}')
        feat_records[record['id']] = record
    # Table 1-37 (FEATS.txt) typed; the lone fighter footnote (`*`) grants the
    # printed fighter-bonus permission before categorization stamps browse tags.
    nonepic_table = nonepic_feat_table(lines, source, feat_records)
    for row in nonepic_table['rows']:
        if row['footnoteMarked']:
            feat_records[row['featId']]['fighterBonusEligibility'] = dict(
                eligible=True, source=row['source'],
                excerpt="This feat may be taken as one of a fighter's bonus (nonepic) feats.")
    feat_categories = categorize_feats(feat_records)
    for feat in feat_records.values():
        if feat['epic']:
            feat['prerequisites']['allOf'].append(epic_requirement.copy())
    groups['magic']['componentRules'] = component_rules(lines, source)
    known_tables = {}
    for class_id, file, levels in (('bard', 'BARD.txt', 20), ('sorcerer', 'SORCERER.txt', 20),
                                   ('assassin', 'Prestige Class ASSASSIN.txt', 10)):
        rows = lines(file)
        start = next(i for i, line in enumerate(rows) if 'Spells Known' in line and line.startswith('Table:'))
        data = [line.split() for line in rows[start + 1:] if re.match(r'^\d+(?:st|nd|rd|th)\s', line)]
        known_tables[class_id] = dict(source=source(file, line=start + 1), byLevel={
            str(i): [int(n) if n.isdecimal() else 0 for n in row[1:]]
            for i, row in enumerate(data[:levels], 1)})
    groups['magic']['ordinarySpellsKnown'] = known_tables
    groups['magic']['wizardSpellbook'] = spellbook_catalog(lines, source)
    groups['magic']['epicSpellFeatRules'] = {
        'improved-spell-capacity': dict(slotsPerPick=1, aboveCurrentMaximum=1, grantsKnownSpells=False),
        'spell-knowledge': dict(spellsPerPick=2, anyArcaneList=True, grantsSlots=False,
                                automaticInscriptionForWizardTrack=True, preferReceivingListLevel=True),
        'epic-spellcasting': dict(
            grantsSpellDevelopment=True,
            slotsPerDay=dict(divisor=10, tracks=[
                dict(tradition='arcane', knowledgeSkillId='knowledge:arcana'),
                dict(tradition='divine', knowledgeSkillIds=['knowledge:religion', 'knowledge:nature'])]),
            cumulativeAcrossQualifyingTracks=True),
    }
    epic_spells, epic_spell_rules = epic_spell_catalog(lines, source)
    groups['magic']['epicSpells'] = epic_spells
    epic_rule_ids = {rule['id'] for rule in epic_spell_rules}
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules']
                                    if rule['id'] not in epic_rule_ids] + epic_spell_rules
    epic_seeds, epic_seed_rules = epic_seed_catalog(lines, source)
    groups['magic']['epicSeeds'] = epic_seeds
    seed_rule_ids = {rule['id'] for rule in epic_seed_rules}
    groups['mechanics']['rules'] = [rule for rule in groups['mechanics']['rules']
                                    if rule['id'] not in seed_rule_ids] + epic_seed_rules
    groups['magic']['metamagicByFeatId'] = metamagic_catalog(feat_records, lines, source)
    groups['mechanics']['timing'] = timing_catalog(source, lines)
    groups['mechanics']['timing'].update(timing_audit_catalog(lines, source, slug, classes, spells))
    groups['magic']['spellRecoveryByClassId'] = {
        class_id: dict(restHours=int(rest), preparationMinutes=int(preparation), scheduledDailyTime=scheduled == 'yes',
                       recentUseHours=8, source=source('TIMING.txt', line=line))
        for line, (class_id, rest, preparation, scheduled) in table('TIMING.txt', 'Table: Spell Recovery Profiles')}
    extend_recovery(groups['magic']['spellRecoveryByClassId'], lines, source)
    groups['magic'].pop('castingProfilesByClassId', None)
    groups['magic']['castingPoliciesByClassId'] = casting_catalog(classes, spells, lines, source)
    groups['magic']['castingInjury'] = dict(baseDc=10, continuousDamageDivisor=2,
        ignoreEndedContinuousSource=True, source=source('TIMING.txt', line=lines('TIMING.txt').index('CASTING INTERRUPTIONS') + 1))
    groups['magic']['dailySlotRules'] = {
        'pools': ['regular', 'domain', 'specialist'], 'progressionBasis': 'effective-spellcasting-class-level',
        'epicBaseSlotCapsByClassId': {class_id: {'level': 20, 'source': source(file, line=line)}
            for class_id in ('bard', 'cleric', 'druid', 'paladin', 'ranger', 'sorcerer', 'wizard')
            for file in ('EPIC ' + class_id.upper() + '.txt',)
            for line, text in enumerate(lines(file), 1)
            if 'number of spells per day does not increase after 20th level' in text},
    }
    trait_records = index(character_traits())
    flaw_records = index(character_flaws())
    reputation = reputation_catalog([record['id'] for record in classes],
                                    {skill['id'] for skill in groups['skills']['skills']})
    groups['characterOptions'] = {'traitsById': trait_records, 'flawsById': flaw_records,
                                  'reputation': reputation, 'variantsById': variant_registry()}
    spell_effects, feat_effects, trait_effects, flaw_effects = catalogs(
        spells, feat_records, groups['skills']['skills'],
        trait_records.values(), flaw_records.values())
    groups['effects']['spellEffectsBySpellId'] = spell_effects
    groups['effects']['negativeLevelOperationsBySpellId'] = spell_drain_catalog(spells)
    condition_text = lines('CONDITIONS.txt')
    policies = condition_catalog(condition_text)
    conditions = groups['effects']['conditions']
    if set(policies) != {condition['id'] for condition in conditions}:
        raise ValueError('Typed condition catalogue does not match named conditions')
    for position, condition in enumerate(conditions):
        key = condition['id']
        condition['mechanics'] = policies[key]
        start = policies[key]['source']['line'] - 1
        end = policies[conditions[position + 1]['id']]['source']['line'] - 1 if position + 1 < len(conditions) else len(condition_text)
        condition['desc'] = '\n'.join(condition_text[start:end]).split(':', 1)[1].split(
            'Tracking progressive fatigue:', 1)[0].strip()
        if key == 'energy-drained':
            condition['references'].update(inflictedBySpells=['energy-drain', 'enervation'], mentionedInSpells=[])
    groups['effects'].pop('sheetConditionRulesById', None)
    cures = cure_catalog()
    if not set(cures) <= {spell['id'] for spell in spells} or any(
            not set(rule['conditionIds']) <= policies.keys() for rule in cures.values()):
        raise ValueError('Unknown spell or condition in cure catalogue')
    groups['effects']['conditionCuresBySpellId'] = cures
    def rule(event, states, to, **extra):
        return dict(event=event, **{'from': states}, to=to, **extra)

    condition_source = lambda title: source('CONDITIONS.txt', line=next(
        i for i, text in enumerate(condition_text, 1) if text.startswith(title)))
    fatigue = ['clear', 'fatigued', 'exhausted']
    fear = ['clear', 'shaken', 'frightened', 'panicked']
    groups['effects']['stateChangesById'] = {
        'fatigue': dict(initial='clear', source=condition_source('Fatigued:'), transitions=[
            rule(event, ['clear'], 'fatigued', origin=origin)
            for event, origin in [('fatigue-applied', 'ordinary'), ('post-rage-fatigue', 'encounter')]
        ] + [rule(event, ['fatigued'], 'exhausted') for event in ('fatigue-applied', 'post-rage-fatigue')] + [
            rule('encounter-ended', ['fatigued'], 'clear', onlyOrigin='encounter'),
            rule('one-hour-complete-rest', ['exhausted'], 'fatigued', origin='ordinary'),
            rule('eight-hours-complete-rest', ['fatigued'], 'clear'),
        ]),
        'fear': dict(initial='clear', source=source('SPECIAL ABILITIES.txt', line=next(
            i for i, text in enumerate(lines('SPECIAL ABILITIES.txt'), 1) if text.startswith('Becoming Even More Fearful:'))),
            transitions=[rule(applied + '-applied', [state], fear[min(3, i + j)])
                         for i, state in enumerate(fear) for j, applied in enumerate(fear) if j]),
        'rage': dict(initial='inactive', source=source('BARBARIAN.txt', line=next(
            i for i, text in enumerate(lines('BARBARIAN.txt'), 1) if text.startswith('Rage (Ex):'))), transitions=[
            rule('rage-started', ['inactive'], 'raging'),
            # Rage ends into a per-encounter 'spent' state: only once per
            # encounter, back to 'inactive' when the encounter ends.
            rule('rage-ended', ['raging'], 'spent', requires={'tirelessRage': True}),
            rule('rage-ended', ['raging'], 'spent', requires={'tirelessRage': False}, emit=['post-rage-fatigue']),
            rule('encounter-ended', ['spent'], 'inactive'),
        ]),
        'vampire-sunlight': dict(initial='clear', referenceOnly=True,
            source=dict(file='dnd-core.json', templateId='vampire',
                        corePath='/companions/templateCatalogue/templatesById/vampire/other_effects',
                        effectIndex=21),
            transitions=[rule('sunlight-entered', ['clear'], 'exposed'),
                         rule('sunlight-left', ['exposed'], 'clear'),
                         rule('next-round-still-exposed', ['exposed'], 'destroyed')],
            statesById={'exposed': {'allowedActionChoice': ['move', 'attack'], 'actionsMaximum': 1}}),
    }
    for record in feat_records.values():
        if record.get('variantId') == 'reputation':
            row_amounts = {row['amount'] for row in feat_effects[record['id']]}
            if row_amounts != {record['benefitAmount']}:
                raise ValueError(f'The {record["id"]} effect rows disagree with the canon Benefit')
    groups['effects']['featEffectsByFeatId'] = feat_effects
    for key in feat_effects:
        feat_records[key]['automation'] = 'partial'
    link_feat_machines(feat_records)
    groups['effects']['traitEffectsByTraitId'] = trait_effects
    groups['effects']['flawEffectsByFlawId'] = flaw_effects
    for key in trait_effects:
        trait_records[key]['automation'] = 'partial'
    for key in flaw_effects:
        flaw_records[key]['automation'] = 'partial'
    for entries in (*spell_effects.values(), *feat_effects.values(),
                    *trait_effects.values(), *flaw_effects.values(),
                    *(rule['modifiers'] for rule in policies.values())):
        annotate(entries)
    groups['effects']['applicationPolicy'] = {
        **POLICY,
        'classEffectsPath': '/progression/classes/*/abilities/*/effects',
        'conditionDefinitionsPath': '/effects/conditions',
        'spellAutomation': 'recipient-sheet-numbers-only',
        'referencesAreNotGrants': True,
        'persistActiveInstancesOnTarget': True,
    }
    size_categories, equipment_size_rules = size_catalogs(lines, table)
    groups['mechanics']['sizeCategoriesById'] = size_categories
    alignments, alignment_consequences, alignment_axes = alignment_catalog(lines)
    groups['mechanics']['physicalDamageTypesById'] = {
        key: dict(id=key, name=key.title(), source=source('WEAPONS.txt', line=next(
            i for i, text in enumerate(lines('WEAPONS.txt'), 1) if text.startswith('Type: Weapons'))))
        for key in PHYSICAL}
    groups['mechanics']['classDamageReductionById'] = damage_reduction_catalog(lines, source)
    groups['mechanics']['injury'] = injury_catalog(lines)
    groups['mechanics']['levelLoss'] = level_loss_catalog(lines, source)
    drain_prefix = ('Negative levels remain for 24 hours', 'Energy-drain negative levels remain for 24 hours')
    drain_prose = next(line for line in lines('SPECIAL ABILITIES.txt') if line.startswith(drain_prefix))
    level_loss_prose = groups['mechanics']['levelLoss']['description'].splitlines()[0]
    special_abilities = []
    for ability in groups['effects']['specialAbilities']:
        if ability['id'] == 'energy-drain-and-negative-levels':
            ability = dict(ability, paragraphs=[
                dict(paragraph, text=drain_prose) if paragraph['text'].startswith(drain_prefix) else paragraph
                for paragraph in ability['paragraphs']])
        elif ability['id'] == 'level-loss':
            first, *rest = ability['paragraphs']
            ability = dict(ability, summary=level_loss_prose, paragraphs=[dict(first, text=level_loss_prose), *rest])
        special_abilities.append(ability)
    groups['effects']['specialAbilities'] = special_abilities
    groups['mechanics']['negativeLevels'] = negative_level_rules(lines)
    groups['mechanics']['alignmentsById'] = alignments
    groups['mechanics']['alignmentAxesById'] = alignment_axes
    groups['mechanics']['bonusTypesById'] = {key: dict(value, id=key, name=key.replace('-', ' ').capitalize())
                                             for key, value in bonus_types.items()}
    alignment_weapon_tags = {'Good': 'good', 'Evil': 'evil', 'Lawful': 'law', 'Chaotic': 'chaos'}
    weapon_alignment_properties = {
        slug(name): {'name': name, 'alignmentTag': alignment_weapon_tags[tag],
                     'negativeLevel': {'count': 1, 'target': 'opposed-wielder', 'duration': 'while-wielded',
                                       'permanentDrain': False}, 'source': source('WEAPONS.txt', line=line)}
        for line, (name, tag) in table('WEAPONS.txt', 'Table: Weapon Property Alignments')
    }
    groups['mechanics']['alignmentConsequencesByClassId'] = alignment_consequences
    groups['magic']['alignmentTargetRulesBySpellId'] = {
        'holy-smite': {'unaffectedAxis': 'good', 'opposedAxis': 'evil',
                       'condition': {'conditionId': 'blinded', 'rounds': 1},
                       'source': source('SPELLBOOK.txt', heading='Holy Smite')},
        'unholy-blight': {'unaffectedAxis': 'evil', 'opposedAxis': 'good',
                         'condition': {'conditionId': 'sickened', 'roundDice': '1d4'},
                         'source': source('SPELLBOOK.txt', heading='Unholy Blight')},
    }
    nonability_line = lines('RULES.txt').index('Ability Score Nonabilities') + 2
    groups['mechanics']['abilityScoreNonability'] = dict(
        score=None, modifier=0, appliesScoreAdjustments=False,
        source=source('RULES.txt', line=nonability_line))
    groups['mechanics']['sizeModifierPolicy'] = 'derive-from-current-size-do-not-double-count-racial-size-modifiers'

    groups['mechanics']['naturalWeapons'] = natural_weapon_catalog()
    races = []
    race_text = lines('RACES.txt')
    hobgoblin_start = race_text.index('HOBGOBLIN RACIAL TRAITS')
    hobgoblin_end = race_text.index('HUMAN', hobgoblin_start)
    size_line, size_text = next((i + 1, race_text[i].strip()) for i in range(hobgoblin_start, hobgoblin_end)
                                if race_text[i].strip().startswith('Medium size:'))
    for record in groups['progression']['races']:
        race = record.copy()
        if race['id'] == 'elf':
            # RACES.txt grants the composite variants with the bows ("longbow
            # (including composite longbow), and shortbow (including composite
            # shortbow)"); the typed proficiency list carried only the bare names.
            def _with_composite(names):
                names = list(names)
                for base in ('longbow', 'shortbow'):
                    if base in names and base + ' composite' not in names:
                        names.insert(names.index(base) + 1, base + ' composite')
                return names
            traits = []
            for trait in race['traits']:
                trait = dict(trait)
                trait['mechanics'] = [dict(m, weapons=_with_composite(m['weapons']))
                                      if m.get('type') == 'weaponProficiency' else m
                                      for m in trait['mechanics']]
                traits.append(trait)
            race['traits'] = traits
            for block in ('own', 'effective'):
                race[block] = dict(race[block], weaponProficiency=_with_composite(race[block].get('weaponProficiency') or ()))
        # The spell-like casting rule rides the race's own SLA trait (drow
        # darkness, gnome's SLA cluster with its save-DC formula); the drow and
        # gnome aggregates never carried it.
        rule = next((dict(m) for t in race['traits'] if not t.get('inheritedFrom')
                     for m in t['mechanics'] if m.get('type') == 'spellLikeCasting'), None)
        if rule and 'spellLikeCasting' not in race['own']:
            for block in ('own', 'effective'):
                race[block] = dict(race[block], spellLikeCasting=rule)
        if race['id'] == 'goblin':
            # The Small-size attack bonus is a size modifier like its AC and
            # Hide siblings; the stored row dropped the flag.
            for block in ('own', 'effective'):
                rows = [dict(r, sizeModifier=True) if r.get('bonusType') == 'size' and 'sizeModifier' not in r
                        else r for r in race[block].get('attackBonuses') or ()]
                race[block] = dict(race[block], attackBonuses=rows)
        if race['id'] == 'hobgoblin':
            traits = [trait for trait in race['traits'] if trait['id'] != 'hobgoblin-trait-size']
            traits.append(dict(id='hobgoblin-trait-size', index=len(traits) + 1, label='Medium size', text=size_text,
                               mechanics=[{'type': 'size', 'size': 'Medium'}], conditions=[],
                               source=source('RACES.txt', line=size_line)))
            race.update(traits=traits, own=dict(race['own'], size='Medium'),
                        effective=dict(race['effective'], size='Medium'))
        if race['id'] == 'minotaur':
            traits = []
            for trait in race['traits']:
                trait = dict(trait)
                if trait['id'] == 'minotaur-trait-02':
                    def size_mechanic(m):
                        return (m.get('type') == 'bonus' and
                                ((m.get('kind'), m.get('amount'), m.get('target')) in
                                 {('ac', -1, 'Armor Class'), ('attack', -1, 'attack rolls'),
                                  ('skill', -4, 'Hide checks'), ('skill', 4, 'grapple checks')}))
                    trait['mechanics'] = [dict(m, bonusType='size', sizeModifier=True)
                                          if size_mechanic(m) else m for m in trait['mechanics']]
                traits.append(trait)
            race['traits'] = traits
            for block in ('own', 'effective'):
                values = dict(race[block])
                def size_entry(field, row):
                    if field in ('acBonuses', 'attackBonuses'):
                        return (row.get('amount') == -1 and row.get('against') is None and
                                row.get('target') == ('Armor Class' if field == 'acBonuses' else 'attack rolls'))
                    return (row.get('skills'), row.get('amount')) in ((['Hide'], -4), (['grapple'], 4))
                for field in ('acBonuses', 'attackBonuses', 'skillBonuses'):
                    values[field] = [dict(row, bonusType='size', sizeModifier=True)
                                     if size_entry(field, row) else row for row in values.get(field, ())]
                race[block] = values
        for block in ('own', 'effective'):
            entries = race[block].get('naturalWeapons')
            if entries:
                # The bestiary race options (the lizardfolk's claws and bite)
                # arrive already typed, with no raw 'damage'/'damageType'.
                race[block] = dict(race[block], naturalWeapons=[dict(n, **natural_weapon(
                    n['name'], n['damage'], damage_types=[n['damageType'].lower()]))
                    if 'damage' in n else n for n in entries])
        own_size = race['own'].get('size')
        if own_size:
            race['sizeId'] = own_size.lower()
        elif not race['inherits'] and 'sizeId' not in race:
            race['sizeId'] = race['effective']['size'].lower()
        elif race['inherits'] and 'size' in race['own']:
            race.pop('sizeId', None)
        for block in ('own', 'effective'):
            race[block] = {key: value for key, value in race[block].items() if key != 'size'}
        races.append(race)
    groups['progression']['races'] = races
    race_names = {record['name'].casefold() for record in races}
    groups['skills']['influencingAttitudes'] = influencing_attitudes_catalog()
    groups['skills']['knowledgeMonsterIdentification'] = knowledge_identification_catalog()
    groups['mechanics']['overlandMovement'] = overland_movement_catalog()
    groups['mechanics']['illumination'] = illumination_catalog()
    groups['progression']['vitalStatisticsByRaceId'] = vital_statistics_catalog(
        race_names, {record['id'] for record in classes})
    groups["mechanics"]["timing"]["usageIndex"] = usage_index(classes, races)
    companions = index(dict({key: value for key, value in creature.items() if key not in ('size', 'combatTrained')},
                            sizeId=creature['size'], naturalWeapons=creature_roster(creature.get('statBlockText', '')),
                            pounceNaturalWeapons=pounce_roster(creature.get('statBlockText', ''))) for creature in [*creatures(), *beasts(lines), *beasts(lines, war_mounts=True), *beasts(lines, unusual_mounts=True)])
    groups['skills']['animalTraining'] = training_rules(lines)
    items = index(equipment())
    annotate_divine_focus_items(items, groups['magic']['componentRules'])
    equipment_slots = equipment_rules(items, lines, source)
    wondrous_tables = wondrous_catalog(lines, source, slug, magic_price_coins)
    reconcile_wondrous_prices(wondrous_tables)
    link_wondrous(wondrous_tables, items, lines, source, slug)
    link_wondrous_powers(items, lines, source)
    link_summon_items(items, lines, source)
    link_wondrous_containers(items, lines, source)
    link_wondrous_consumables(items, lines, source)
    link_wondrous_instruments(items, lines, source)
    link_wondrous_scrying(items, lines, source)
    link_wondrous_oddballs(items, lines, source)
    link_wondrous_uniques(items, lines, source)
    link_vocab_items(items, lines, source)
    link_strand_profiles(items, lines, source)
    cursed_items = specific_cursed_item_catalog(lines, source, slug, magic_price_coins)
    for key, curse in cursed_items.items():
        item_id = curse['itemId'] = 'magic:cursed:' + key
        items[item_id] = dict(id=item_id, name=curse['name'], kind='magic-accessory', family='specific-cursed',
                              specificCursedItemId=key, source=curse['source'], resolution='reference-only')
        if 'weightLb' in curse:
            items[item_id]['weightLb'] = curse['weightLb']
    link_cursed_items(items, lines, source)
    intelligent_rules = intelligent_item_catalog(lines, source)
    intelligent_rules = {**intelligent_rules, 'epic': intelligent_items_epic(lines, source)}
    artifact_records = artifact_catalog(lines, source)
    artifact_records = {**artifacts_epic(lines, source), **artifact_records}
    for key, artifact_record in artifact_records.items():
        item_id = artifact_record['itemId']
        if item_id not in items:
            items[item_id] = dict(id=item_id, name=artifact_record['name'], kind='magic-accessory',
                                  family='artifact', artifactId=key, tier=artifact_record['tier'],
                                  source=artifact_record['source'], resolution='reference-only')
    link_artifacts(items, artifact_records, source)

    accessory_tables = magic_accessory_tables(lines, source, slug, magic_price_coins)
    stock = accessory_tables['tablesById']
    meld = treasure_market_row('Rings', 'Meld into Stone')
    stock['rings']['rowsById'][slug(meld['name'])] = meld
    # Wand descriptions defer to the spell; use the normal spell-stock linker.
    daze = treasure_market_row('Wands', 'Daze Monster')
    stock['wands']['rowsById'].setdefault(slug(daze['name']), daze)
    prices, anchor = prose_prices('SCROLLS STAVES AND WANDS.txt', 'Fire')
    fire = stock['staffs']['rowsById']['fire']
    if prices[''] != fire['priceText']:
        raise ValueError('Staff of fire price mismatch')
    fire['priceSource'] = anchor
    accessory_tables["activationTimingByMethodId"] = activation_timing_catalog(lines, source)
    accessory_tables["spellTriggerSkillRule"] = trigger_skill_rule(lines, source)
    accessory_tables["creationChargesByFamilyId"] = creation_charges(lines, source)
    link_definitions(accessory_tables, groups['magic']['spells'], items, lines, source, slug,
                     [slot for slot in equipment_slots['bodySlotIds'] if slot.startswith('ring-')])
    link_named_items(accessory_tables, groups["magic"]["spells"], items, lines, source, slug,
                     [slot for slot in equipment_slots["bodySlotIds"] if slot.startswith("ring-")],
                     groups["effects"]["spellEffectsBySpellId"])
    link_spell_stock(accessory_tables, items)
    link_metamagic_rods(accessory_tables, items, lines, source, slug, groups["magic"]["metamagicByFeatId"])
    link_reference_accessories(accessory_tables, items, lines, source, slug)
    link_ring_powers(items, lines, source,
                      [slot for slot in equipment_slots['bodySlotIds'] if slot.startswith('ring-')],
                      effects=groups["effects"]["spellEffectsBySpellId"])
    link_rod_powers(items, lines, source)
    creation_rules = link_item_creation_feats(feat_records, lines, source, accessory_tables,
                                              wondrous_tables, items)
    gauntlet = items[LOCKED_GAUNTLET_ID]
    gauntlet['listedArcaneSpellFailurePercent'] = gauntlet['arcaneSpellFailurePercent']
    gauntlet['arcaneSpellFailurePercent'] = None  # Hand restriction, not a blanket caster penalty.
    gauntlet['lockedGauntlet'] = locked_gauntlet_rule(lines, source)
    for addition, heading in (('armor:armor-spikes', 'Armor Spikes:'), ('armor:shield-spikes', 'Shield Spikes:')):
        line, text = next((i, text) for i, text in enumerate(lines('ARMOR.txt'), 1) if text.startswith(heading))
        if 'piercing' not in text.lower():
            raise ValueError(f'Missing spike damage type: {heading}')
        items[addition]['physicalDamage'] = physical_profile('Piercing')
        items[addition]['physicalDamageSource'] = source('ARMOR.txt', line=line)

    groups['mechanics']['tacticalGroundMovement'] = ground_movement()
    groups['mechanics']['aerialMovement'] = aerial_movement()
    groups['mechanics']['creatureImprovement'] = creature_improvement()
    groups['mechanics']['mountedCombat'] = mounted_catalog(items, lines, source, table, slug)
    for name in ('horse-heavy', 'horse-light', 'pony', 'warhorse-heavy', 'warhorse-light', 'warpony'):
        items['gear:' + name]['trainingPurposeId'] = 'combat-riding' if name.startswith('war') else 'riding'
    for name in ('warhorse-heavy', 'warhorse-light', 'warpony'):
        items['gear:' + name]['creatureId'] = name
    for definition in companions.values():
        definition['mountProfile'] = mount_profile(definition)
        if definition['id'] == 'dog-riding':
            definition['trainingPurposeId'] = 'combat-riding'
    pack = {name: dict(id=name, purchaseItemId='gear:' + name, creatureId=name,
                       automation='partial') for name in ('horse-heavy', 'horse-light', 'pony', 'donkey', 'mule', 'ox')}
    for profile in pack.values():
        items[profile['purchaseItemId']]['creatureId'] = profile['creatureId']
    vehicle_file = 'PULLED VEHICLES.txt'
    for line, (name, running_gear) in table(vehicle_file, 'Table: Pulled Vehicles'):
        item = items['gear:' + slug(name)]
        if item['category'] != 'Transport':
            raise ValueError(f'Pulled vehicle is not transport: {name}')
        item['pulledVehicle'] = dict(inventoryCarrier='vehicle', runningGear=running_gear,
                                     maxPayloadLb=None, source=source(vehicle_file, line=line))
    multiplier, = (int(match[1]) for row in lines(vehicle_file)
                   if (match := re.search(r'heavy-load capacity multiplied by (\d+)\.', row)))
    vehicle_rules = dict(heavyLoadMultiplier=multiplier, teamAggregation='sum',
                         **draft_policies(vehicle_file, groups['skills']['animalTraining']),
                         grossWeightComponents=['empty-vehicle', 'passengers', 'cargo'],
                         defaultTerrainMultiplier=1, terrainMultiplierRange=[0, 1],
                         wheeledGroundAssumption='reasonably-passable',
                         terrainReduction='dm-adjudication', source=source(vehicle_file, heading='PULLED VEHICLES'))
    encumbrance = {}
    for line, text in enumerate(lines('RULES.txt'), 1):
        if match := re.fullmatch(r'- (Medium|Heavy) load: Max Dex \+(\d+), Check Penalty [–-](\d+), Speed (\d+) ft\. \(from 30\) / (\d+) ft\. \(from 20\), Run x(\d+)\.', text):
            band, dex, penalty, speed30, speed20, run = match.groups()
            encumbrance[band.lower()] = dict(maxDexBonus=int(dex), checkPenalty=-int(penalty),
                speedByBaseFt={'30': int(speed30), '20': int(speed20)}, runMultiplier=int(run),
                source=source('RULES.txt', line=line))
    if set(encumbrance) != {'medium', 'heavy'}:
        raise ValueError('Incomplete encumbrance policies')
    capacity = []
    for i, line in enumerate(lines('RULES.txt'), 1):
        if re.fullmatch(r'\d+(?:\t\d+ lb\.){3}', line):
            strength, *loads = line.split('\t')
            capacity.append(dict(strength=int(strength), **dict(zip(('lightLb', 'mediumLb', 'heavyLb'),
                                 [number(value, ' lb.') for value in loads])), source=source('RULES.txt', line=i)))
    assert [row['strength'] for row in capacity] == list(range(1, 30))
    shared_rules = combat_rules(lines, source)
    shared_ids = {rule['id'] for rule in shared_rules}
    groups['mechanics']['rules'] = [r for r in groups['mechanics']['rules'] if r['id'] not in shared_ids] + shared_rules
    improved_familiars = improved_familiar_catalog(lines, source, slug)
    shared_options = {}
    for file in ('FAMILIARS.txt', 'ALTERNATIVE ANIMAL COMPANIONS.txt'):
        for line, (key, creature, role, minimum, adjustment) in table(file, 'Table: Shared Creature Options'):
            if creature not in companions or key in companions or key in shared_options:
                raise ValueError(f'Invalid shared creature option: {key}')
            shared_options[key] = dict(id=key, creatureId=creature, role=role,
                minimumEffectiveDruidLevel=int(minimum) if role == 'animal-companion' else None,
                effectiveLevelAdjustment=signed_int(adjustment), source=source(file, line=line))
    for entry in improved_familiars.values():
        if 'creatureId' in entry:
            if entry['creatureId'] not in companions:
                raise ValueError(f'Unknown shared Improved Familiar creature: {entry}')
            continue
        classification = entry['statBlockText'].splitlines()[2]
        entry['sizeId'] = classification.split()[0].lower()
        if entry['sizeId'] not in groups['mechanics']['sizeCategoriesById']:
            raise ValueError(f'Unknown Improved Familiar size: {classification}')
        type_stat_block_numbers(entry, source)
        entry['mountProfile'] = mount_profile(entry)
        entry['naturalWeapons'] = creature_roster(entry.get('statBlockText', ''))
        entry['pounceNaturalWeapons'] = pounce_roster(entry.get('statBlockText', ''))
    unusual_mount_purchases = unusual_mount_catalog(source, companions, improved_familiars)
    id_spaces = [set(companions), set(improved_familiars), set(shared_options)]
    if sum(map(len, id_spaces)) != len(set.union(*id_spaces)):
        raise ValueError('Creature and acquisition option IDs must be distinct')
    role_file = 'CREATURE ROLES.txt'
    all_definitions = {**companions, **{key: value for key, value in improved_familiars.items() if 'creatureId' not in value}}
    default_tricks = {}
    known_roles = {'mount', 'beast-of-burden', 'familiar', 'animal-companion', 'paladin-mount'}
    for line, (role, trick_id) in table(role_file, 'Table: Default Role Tricks'):
        if role not in known_roles or trick_id not in groups['skills']['animalTraining']['tricksById']:
            raise ValueError(f'Invalid default role trick: {role_file}:{line}')
        default_tricks.setdefault(role, {})[trick_id] = source(role_file, line=line)
    assigned = set()
    for line, (display_name, definition_id, mount, work, familiar, companion, paladin) in table(role_file, 'Table: Creature Role Flags'):
        if (definition_id not in all_definitions or definition_id in assigned
                or display_name != all_definitions[definition_id]['name']
                or not {mount, work, familiar, companion} <= {'yes', 'no'}
                or paladin not in {'yes', 'no', 'approval'}
                or paladin != 'no' and mount == 'no'):
            raise ValueError(f'Invalid creature role row: {role_file}:{line}')
        flags = [flag for flag, value in (('mount', mount), ('beast-of-burden', work),
            ('familiar', familiar), ('animal-companion', companion), ('paladin-mount', paladin)) if value != 'no']
        definition = all_definitions[definition_id]
        trick_sources = {trick: origin for flag in flags for trick, origin in default_tricks.get(flag, {}).items()}
        definition.update(roleFlags=flags, roleFlagsSource=source(role_file, line=line),
                          defaultTrickIds=list(trick_sources))
        if trick_sources:
            definition['defaultTrickSourcesById'] = trick_sources
        if paladin != 'no':
            definition['paladinMountRequiresApproval'] = paladin == 'approval'
        elif mount == 'yes':
            definition['roleFlags'].append('paladin-mount')
            definition['paladinMountRequiresApproval'] = True
            definition['paladinMountAdvancementNeedsReview'] = True
        assigned.add(definition_id)
    for item in items.values():
        key = item.get('creatureId')
        if key is not None and not {'mount', 'beast-of-burden'}.intersection(all_definitions[key]['roleFlags']):
            raise ValueError(f"Purchase item requires a mount or beast of burden: {item['id']}")
    if assigned != all_definitions.keys():
        raise ValueError(f'Missing creature role rows: {sorted(all_definitions.keys() - assigned)}')
    for definition_id, definition in improved_familiars.items():
        # Companion-catalog creatures project through their stat blocks at runtime;
        # standalone Improved Familiar records must carry the typed numbers instead.
        if ('mount' in definition.get('roleFlags', ()) and 'statBlockText' in definition
                and 'creatureId' not in definition):
            missing = [field for field in ('abilityScores', 'saves', 'hitDiceText', 'hitPoints',
                                           'baseAttackBonus', 'grappleBonus')
                       if field not in definition]
            if missing:
                raise ValueError(f'Mount-capable Improved Familiar {definition_id} lacks typed {missing}')
    apply_derived_carrying_capacity(all_definitions, capacity, groups['mechanics']['sizeCategoriesById'])
    feat_records['improved-familiar']['acquisition'] = dict(
        optionsPath='/companions/improvedFamiliarOptionsById', source=source('IMPROVED FAMILIARS.txt'),
        alignmentStepsPerAxis=1, unlistedOptions='dm-adjudication', preserveNonAnimalType=True,
        grantsSpeakWithOwnKind=False)
    summon_shared, summon_sections, summon_creatures = elementals.catalog(lines)
    undead_creatures = undead.robe_figures(lines)
    robe_definitions = [items['magic:wondrous:robe-of-bones']]
    for definition in robe_definitions:
        missing = [figure_id for figure_id in
                   definition.get('figureProfile', {}).get('figuresById', {})
                   if figure_id not in undead_creatures]
        if missing:
            raise ValueError(f'Robe figures missing from undeadCreaturesById: {missing}')
    outsider_shared, outsider_sections, outsider_creatures = outsiders.catalog(lines)
    animal_shared, animal_sections, animal_creatures = animals.catalog(lines)
    fey_shared, fey_sections, fey_creatures = fey.catalog(lines)
    vermin_shared, vermin_sections, vermin_creatures = vermin.catalog(lines)
    monster_families, monster_creatures = {}, {}
    monster_race_options = []
    for bestiary_file in sorted(path.name for path in ROOT.glob('MONSTER MANUAL*.txt')):
        volume_families, volume_creatures, volume_race_options = monster_manual.catalog(
            lines, bestiary_file)
        for record_id, record in volume_creatures.items():
            if record_id in monster_creatures:
                raise ValueError(f'Duplicate bestiary record: {record_id}')
            monster_creatures[record_id] = record
        for record_id, record in volume_families.items():
            if record_id in monster_families:
                raise ValueError(f'Duplicate bestiary family: {record_id}')
            monster_families[record_id] = record
        monster_race_options.extend(volume_race_options)
    dm_templates = monster_manual.dm_template_catalog(
        monster_families, list(template_catalogue['templatesById'].values()))
    # The spell-like abilities and known-spells lists cross-reference the
    # baked spell catalog: each entry gains the spell's id where the name
    # resolves, and keeps its name verbatim where it does not (a creature's
    # unique ability is not a core spell).
    spell_ids = {slug(spell['name']): spell['id'] for spell in groups['magic']['spells']}
    # The monster lists print named spells in the plain form ('black
    # tentacles'); the catalog carries the inventor form ("Evard's Black
    # Tentacles"). A secondary key drops a leading possessive.
    plain_ids = {}
    for spell in groups['magic']['spells']:
        possessive = re.match(r"^\S+['']s (.+)$", spell['name'])
        if possessive:
            plain_ids.setdefault(slug(possessive.group(1)), spell['id'])

    def spell_ref(name):
        base_name = re.sub(r'\s*\([^)]*\)$', '', name).strip()
        candidates = [slug(base_name)]
        # The catalog names subspells in the inverted form ('Dispel Magic,
        # Greater'); the SLA lists print the leading form.
        inverted = re.match(r'^(greater|lesser|mass|quickened) (.+)$', base_name, re.IGNORECASE)
        if inverted:
            candidates.append(slug(f'{inverted.group(2)}, {inverted.group(1)}'))
        # A dual-form row names both spells ('transmute rock to mud or mud to
        # rock' — the copper dragon's earth-shaping pool); either form's
        # catalog entry resolves it.
        for part in re.split(r'\bor\b', base_name):
            candidate = slug(part)
            if candidate and candidate not in candidates:
                candidates.append(candidate)
        for candidate in candidates:
            if candidate in spell_ids:
                return spell_ids[candidate]
        return plain_ids.get(slug(base_name))

    for record in monster_creatures.values():
        for ability in [*record.get('specialAbilities', ()),
                        *record.get('sectionSpecialAbilities', ()),
                        *record.get('familySpecialAbilities', ())]:
            for collection in (ability.get('spellLikeAbilities', {}).get('atWill', ()),
                               ability.get('spellLikeAbilities', {}).get('perDay', ()),
                               ability.get('spellLikeAbilities', {}).get('perWeek', ()),
                               ability.get('spellLikeAbilities', {}).get('perHour', ()),
                               *(ability.get('spellsKnown', {}).get('levels', {}) or {}).values()):
                for entry in collection:
                    entry['spellId'] = spell_ref(entry['name'])
    # The '[monster]S AS CHARACTERS' sections join the player-facing race
    # catalog. Bestiary-derived options are rebuilt fresh each bake (stale
    # ones from an earlier bake are dropped first); a race the canon already
    # carries (the bugbear) stays as-is.
    catalog_races = groups['progression']['races']
    for stale in [race for race in catalog_races
                  if str(race.get('source', '')).startswith('MONSTER MANUAL ')]:
        catalog_races.remove(stale)
    race_ids = {race['id'] for race in catalog_races}
    for option in monster_race_options:
        if option['id'] in race_ids:
            continue
        # The githyanki/githzerai Psionics bullets type as spell-like
        # abilities; they resolve against the spell catalog like the drow's.
        for block in ('own', 'effective'):
            for entry in option[block].get('spellLikeAbilities') or ():
                entry['spellId'] = spell_ref(entry['name'])
        catalog_races.append(option)
    apply_monster_roles(monster_creatures, companions, improved_familiars,
                        unusual_mount_purchases, spell_effects, catalog_races)
    link_monster_copies(monster_creatures, dict(
        creaturesById=companions, improvedFamiliarOptionsById=improved_familiars,
        summonCreaturesById=summon_creatures, undeadCreaturesById=undead_creatures,
        outsidersById=outsider_creatures, animalsById=animal_creatures,
        feyById=fey_creatures, verminById=vermin_creatures))
    validate_summon_creature_rows(spell_effects,
                                  creaturesById=companions,
                                  verminById=vermin_creatures,
                                  animalsById=animal_creatures,
                                  feyById=fey_creatures,
                                  summonCreaturesById=summon_creatures,
                                  improvedFamiliarOptionsById=improved_familiars,
                                  outsidersById=outsider_creatures)
    update = epic_handbook_update_catalog(lines, source)
    groups['progression']['epicPrestigeProgressionsById'] = update['prestigeProgressionsById']
    groups['skills']['epicUpdate'] = update['epicSkills']
    groups['skills']['conversion30to35'] = update['conversion30to35']['skills']
    result = dict(schemaVersion=2, meta=meta, **groups,
                books={book: dict(tier=tier, precedence=BOOK_PRECEDENCE.get(book, 1))
                       for book, tier in sorted(BOOK_TIERS.items())},
                rulesDigest=rules_digest_catalog(source),
                treasure=treasure_table_catalog(lines('TREASURE TABLES.txt'), source,
                                                items=items, wondrous_rows=wondrous_tables['rowsById'],
                                                accessory_tables=accessory_tables['tablesById'],
                                                goods=treasure_goods_catalog()),
                feats={'byId': feat_records, 'categoriesById': feat_categories,
                         'epicFeatTable': epic_feat_table(lines, source),
                         'nonepicFeatTable': nonepic_table,
                         'spellLikeAbilityCasterLevels': spell_like_ability_caster_levels(lines, source),
                         'prerequisitePolicy': dict(abilityScoreBasis='baseline', temporaryEnhancementsQualify=False,
                             explicitBaselineField='baselineAbilityScores', legacyBaselineField='abilityScores',
                             source=source('RULES.txt', heading='CAMPAIGN RULINGS: COMBAT AND ADVANCEMENT'))},
                inventory={'itemsById': items, 'purchaseRules': purchase_catalog(items), 'skillTools': skill_tool_catalog(items, lines, source), 'weaponSheetRules': item_weapon_catalog(lines, source), 'tradeRules': trade_catalog(), 'custodyRules': custody_catalog(items), 'magicAccessoryTables': accessory_tables, 'wondrousItemTables': wondrous_tables, 'specificCursedItemsById': cursed_items, 'intelligentItemRules': intelligent_rules, 'artifactsById': artifact_records, 'magicItemCreation': {**magic_item_creation_catalog(lines, source, slug, items), **creation_rules},
                'epicMagicItems': epic_magic_items_catalog(lines, source), 'equipmentSlots': equipment_slots, 'fallbackWeaponId': 'weapon:unarmed-strike', 'packAnimalsById': pack, 'carryingCapacity': capacity, 'pulledVehicleRules': vehicle_rules, 'equipmentSizeRules': equipment_size_rules, 'encumbranceByBand': encumbrance, 'weaponAlignmentPropertiesById': weapon_alignment_properties},
                companions={'creaturesById': companions, 'sharedCreatureOptionsById': shared_options, 'improvedFamiliarOptionsById': improved_familiars,
                            'summonTemplatesById': summon_templates.catalog(),
                            'dmTemplatesById': dm_templates,
                            'templateCatalogue': template_catalogue,
                            'summonSharedTraits': summon_shared, 'summonElementSectionsById': summon_sections,
                            'summonCreaturesById': summon_creatures,
                            'undeadCreaturesById': undead_creatures,
                            'outsiderSharedTraits': outsider_shared, 'outsiderSectionsById': outsider_sections,
                            'outsidersById': outsider_creatures,
                            'animalSharedTraits': animal_shared, 'animalSectionsById': animal_sections,
                            'animalsById': animal_creatures,
                            'feySharedTraits': fey_shared, 'feySectionsById': fey_sections,
                            'feyById': fey_creatures,
                            'verminSharedTraits': vermin_shared, 'verminSectionsById': vermin_sections,
                            'verminById': vermin_creatures,
                            'monsterFamiliesById': monster_families,
                            'monstersById': monster_creatures,
                            'familiarLossByClassId': familiar_loss_catalog(lines, source),
                            'familiarMasterBonusesById': familiar_master_catalog(lines('FAMILIARS.txt')),
                            'familiarMasterRange': dict(distanceMiles=1,
                                source=source('WIZARD.txt', line=next(i for i, row in enumerate(lines('WIZARD.txt'), 1)
                                    if 'These special abilities apply only when the master and familiar are within 1 mile' in row))),
                            'familiarAlertness': dict(featId='alertness', requiresWithinArmsReach=True,
                                source=source('FAMILIARS.txt', line=next(i for i, row in enumerate(lines('FAMILIARS.txt'), 1)
                                                                       if row.startswith('Alertness (Ex):')))),
                            'familiarAdvancement': list(advancement('FAMILIARS.txt', ('naturalArmorAdjustment', 'intelligence'))),
                            'animalCompanionAcquisition': dict(featureFlag='animal-companion',
                                minimumCompanionLevel=1, classesById={
                                'druid': dict(minClassLevel=1, levelDivisor=1, source=source('DRUID.txt', heading='Animal Companion (Ex)')),
                                'ranger': dict(minClassLevel=4, levelDivisor=2, source=source('RANGER.txt', heading='Animal Companion (Ex)'))},
                                aquaticCampaignOnlyCreatureIds=['crocodile', 'porpoise', 'shark-medium', 'squid'],
                                replacementPrayerHours=24, maxActive=1),
                            'animalCompanionFeatures': dict(
                                link=dict(handleAction='free', pushAction='move', circumstanceBonus=4,
                                    appliesToSkillIds=['handle-animal', 'wild-empathy'], source=source('DRUID.txt', heading='Link (Ex)')),
                                shareSpells=dict(shareRangeFt=5, selfTargetTouchInstead=True, typeRestrictionException=True,
                                    resumesOnReturn=False, source=source('DRUID.txt', heading='Share Spells (Ex)')),
                                devotion=dict(save='will', effectSchoolId='enchantment', bonusType='morale', amount=4,
                                    source=source('DRUID.txt', heading='Devotion (Ex)')),
                                evasion=dict(successNoDamage=True, failureHalfDamage=False,
                                    source=source('DRUID.txt', heading='Evasion (Ex)')),
                                improvedEvasion=dict(successNoDamage=True, failureHalfDamage=True,
                                    source=source('DRUID.txt', heading='Improved Evasion (Ex)')),
                                multiattack=dict(featId='multiattack', fallbackAttackPenalty=-5, source=source('DRUID.txt', heading='Multiattack')),
                                bonusHitDice=dict(kind='racial', dieSides=8, babAsClassId='druid', skillProgressionTypeId='animal',
                                    source=source('DRUID.txt', heading='Bonus HD'))),
                            'animalCompanionEpic': dict(afterEffectiveLevel=18, interval=3, bonusHitDice=2,
                                naturalArmorAdjustment=2, strengthDexterityAdjustment=1, bonusTricks=1,
                                source=source('EPIC DRUID.txt', heading='Animal Companion')),
                            'animalCompanionAdvancement': list(advancement('DRUID.txt', ('bonusHitDice', 'naturalArmorAdjustment', 'strengthDexterityAdjustment', 'bonusTricks'))),
                            'paladinMountService': paladin_mount_service(),
                            'paladinMountAdvancement': list(advancement('PALADIN.txt', ('bonusHitDice', 'naturalArmorAdjustment', 'strengthAdjustment', 'intelligence'))),
                            'paladinMountInitialTrainingPurposeId': 'combat-riding',
                            'unusualMountPurchasesById': unusual_mount_purchases,
                            'paladinMountEpic': dict(interval=5, afterLevel=20, bonusHitDice=2, naturalArmorAdjustment=2,
                                strengthAdjustment=1, intelligence=1, source=source('EPIC PALADIN.txt', line=next(
                                    i for i, line in enumerate(lines('EPIC PALADIN.txt'), 1) if line.startswith('Special Mount:'))))},
                positioning={'automation': 'reference', 'sources': [source(f) for f in ('COMBAT STATISTICS.txt', 'COMBAT MODIFIERS.txt', 'ATTACKS OF OPPORTUNITY.txt', 'SPECIAL INITIATIVE ACTIONS.txt', 'INITIATIVE.txt')]},
                rulesets={'defaultId': 'baseline', 'byId': {'baseline': {'id': 'baseline', 'optionIds': []}},
                          'optionsById': {'multiclass-xp-penalty': {'id': 'multiclass-xp-penalty', 'defaultEnabled': True,
                          'automation': 'structured', 'ruleId': 'multiclass-xp-penalty',
                          'source': source('MULTICLASS CHARACTERS.txt', heading='XP FOR MULTICLASS CHARACTERS')}}},
                sources=_source_registry())

    result['ruleTooltips'] = build_tooltips(result)
    stamp_damage_reduction_kinds(result)
    result['feats']['epicUpdate'] = update['epicFeats']
    result['feats']['conversion30to35'] = update['conversion30to35']['feats']
    result['companions']['epicMonsterUpdate'] = update['epicMonsters']
    result['inventory']['epicMagicItems']['updateApplied'] = update['magicItems']
    # Templates as a creature-generation layer: the typed derivation rules for
    # every 'creating a ...' template ship in the core so the character and
    # encounter engines derive fiendish/celestial/zombie/... versions at will
    # (tools/creature_templates.py derive_creature / derive_creature_from_race,
    # or the CLI); nothing is pre-generated. Each rule record carries its MM
    # template-chapter ruleSource and, where the MM has one, the 'X Characters'
    # player-race block.
    try:
        from .creature_templates import templateDerivationCatalog
    except ImportError:
        from creature_templates import templateDerivationCatalog
    result['companions']['templateDerivationById'] = templateDerivationCatalog()
    try:
        from tools.ss_character_rules import SS_RULES as _savage_species_rules
    except ImportError:
        from ss_character_rules import SS_RULES as _savage_species_rules
    result['companions']['savageSpeciesCharacterRules'] = _savage_species_rules
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if generated data differs')
    args = parser.parse_args()
    current = PATH.read_bytes()
    result = (json.dumps(build(json.loads(current)), ensure_ascii=False, indent=2) + '\n').replace('\n', '\r\n').encode('utf-8')
    if args.check:
        if current != result:
            parser.exit(1, 'dnd-core.json is out of date\n')
    else:
        PATH.write_bytes(result)


if __name__ == '__main__':
    main()
