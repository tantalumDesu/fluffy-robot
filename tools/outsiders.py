"""OUTSIDERS.txt: the transcribed outsider stat blocks, typed for the summon
lists.

The DM transcribed fifty-six outsider blocks in the same stat-line format as
ELEMENTALS.txt: all-caps title lines (sometimes with the true name in
parentheses — `BARBED DEVIL (HAMATULA)`) and tab-prefixed mixed-case titles
for the variant blocks of a group (`\tAdult Arrowhawk`, `\tAverage
Salamander`) — the same grouped-entry convention as the elementals appendix.
A block starts on the line directly before a `Size/Type:` line; the type word
itself varies (`Outsider`, the retriever's `Construct`) and the subtype list
is whatever the block says. Seven all-caps group intros (arrowhawk, angel,
archon, genie, salamander, tojanida, xorn) carry the shared prose and COMBAT
text of their group and parse into `outsiderSectionsById`; the general
outsider Features/Traits header rides along as `outsiderSharedTraits`. The
records land in `companions.outsidersById` with the same shape as the
elemental records; the parenthetical true names are kept as `alternateName`
and stripped from the display name so resolver lookups hit.
"""
import re

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

FILE = 'OUTSIDERS.txt'

_TITLE = re.compile(r"^[A-Z][A-Z '()0-9,-]*$")
_HEADER_EXCLUDED = re.compile(r'^(OUTSIDERS|COMBAT|FEATURES|TRAITS)$')


def catalog(lines):
    """Parse OUTSIDERS.txt into (shared, sections, creatures)."""
    text = [line.rstrip() for line in lines(FILE)]
    block_starts = [i for i, line in enumerate(text, 1)
                    if i < len(text) and text[i].startswith('Size/Type:')]
    if not block_starts:
        raise ValueError('No stat blocks found in OUTSIDERS.txt')
    first_block = block_starts[0]
    features_line = next(i for i, line in enumerate(text, 1) if line == 'Features')
    traits_line = next(i for i, line in enumerate(text, 1) if line == 'Traits')
    shared = dict(
        introText='\n'.join(text[0:features_line - 1]).strip(),
        featuresText='\n'.join(text[features_line - 1:traits_line - 2]).strip(),
        traitsText='\n'.join(text[traits_line - 1:first_block - 1]).strip(),
        source={'file': FILE, 'line': features_line},
    )
    sections = _group_intros(text, block_starts)
    boundaries = sorted(block_starts + list(sections.values()))
    creatures = {}
    for index, block_start in enumerate(block_starts):
        later = [bound for bound in boundaries if bound > block_start]
        block_end = later[0] - 1 if later else len(text)
        record = _block(text[block_start - 1:block_end], block_start)
        creatures[record['id']] = record
    return shared, sections, creatures


def _group_intros(text, block_starts):
    """The seven group intros: all-caps lines that are not block starts and
    have a COMBAT line between them and the next block start (the prose
    subsections inside a block — the night hag's HEARTSTONE, the hound
    archons-as-characters note — carry no COMBAT before the next block)."""
    sections = {}
    for i, line in enumerate(text, 1):
        if not _TITLE.fullmatch(line) or _HEADER_EXCLUDED.fullmatch(line):
            continue
        if i in block_starts:
            continue
        next_block = next((start for start in block_starts if start > i), None)
        if next_block is None:
            continue
        if not any(candidate == 'COMBAT' for candidate in text[i:next_block - 1]):
            continue
        key = re.sub(r'[^a-z0-9]+', '-', line.strip().lower()).strip('-')
        if key in sections:
            raise ValueError(f'Duplicate group intro {key!r}')
        sections[key] = i
    return sections


def _block(block_lines, offset):
    lines = list(block_lines)
    fields = statblock_fields.fields(lines, lines[0])
    title_line = lines[0].strip()
    alternate = None
    parenthetical = re.match(r'^(.*?) \(([^()]+)\)$', title_line)
    if parenthetical:
        title_line, alternate = parenthetical.group(1).strip(), parenthetical.group(2).strip()
    # 'BARBED DEVIL' and 'ANGEL, ASTRAL DEVA' both title-case word by word;
    # the comma of the inverted angel titles survives.
    name = ' '.join(word.capitalize() for word in title_line.split())
    size_id, type_word, subtypes = statblock_fields.size_type(fields['Size/Type'])
    count, sides, bonus, hp = statblock_fields.hit_dice(fields['Hit Dice'])
    total, components, touch, flat, alternate_ac = statblock_fields.armor_class(fields['Armor Class'])
    space, reach, space_reach_note = statblock_fields.space_reach(fields['Space/Reach'])
    bab, grapple = (int(value) for value in
                    fields['Base Attack/Grapple'].replace('–', '-').split('/'))
    attack_text, full_attack_text = fields['Attack'], fields['Full Attack']
    record = dict(
        id=re.sub(r'[^a-z0-9]+', '-', title_line.lower()).strip('-'),
        name=name,
        alternateName=alternate,
        sizeId=size_id, sizeRank=None,
        classification=fields['Size/Type'],
        typeAfterTemplate=type_word, subtypes=subtypes,
        hitDiceText=fields['Hit Dice'], hitDice=count, hitDieSize=sides,
        hitDiceBonus=bonus if bonus else None, averageHitPoints=hp,
        initiative=int(fields['Initiative'].replace('\u2013', '-')),
        **statblock_fields.speeds(fields['Speed']),
        armorClass=total, armorClassComponents=components, touchAc=touch, flatFootedAc=flat,
        armorClassText=fields['Armor Class'], alternateArmorClass=alternate_ac,
        baseAttackBonus=bab, grappleBonus=grapple,
        attackText=attack_text, fullAttackText=full_attack_text,
        meleeAttack=statblock_fields.attacks(attack_text),
        fullAttack=statblock_fields.attacks(full_attack_text),
        attackAlternatives=' or ' in attack_text,
        fullAttackMultiweapon=' and ' in full_attack_text,
        spaceFt=space, reachFt=reach,
        spaceReachNote=space_reach_note,
        specialAttackNames=statblock_fields.names_list(fields['Special Attacks']),
        specialQualityNames=statblock_fields.names_list(fields['Special Qualities']),
        **statblock_fields.defenses(fields['Special Qualities']),
        **statblock_fields.saves(fields['Saves']),
        abilityScores=statblock_fields.abilities(fields['Abilities']),
        skillsText=fields['Skills'], featsText=fields['Feats'],
        environment=fields['Environment'], organization=fields['Organization'],
        challengeRating=int(fields['Challenge Rating']),
        treasure=fields['Treasure'], alignmentText=fields['Alignment'],
        advancementText=fields['Advancement'],
        levelAdjustment=None if fields['Level Adjustment'].strip() == '—'
        else fields['Level Adjustment'].strip(),
        statBlockText='\n'.join(lines).rstrip(),
        source={'file': FILE, 'line': offset},
    )
    return record
