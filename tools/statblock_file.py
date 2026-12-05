"""Generic parser for the DM's transcribed creature-statblock files.

OUTSIDERS.txt, ANIMALS.txt, and FEY.txt share one shape — a file-title intro,
the creature type's Features and Traits bullet lists, all-caps group intros
with prose and a COMBAT header, and stat blocks in the `Label:\tvalue`
format. A block starts on the line directly before its `Size/Type:` line:
all-caps title lines (sometimes with the true name in parentheses —
`BARBED DEVIL (HAMATULA)`) and tab-prefixed mixed-case titles for the variant
blocks of a group (`\tBaleen Whale`) — the transcriber's grouped-entry
convention.

`catalog(file_name, lines)` returns (shared, sections, creatures): the shared
header prose, the group intros keyed by slug with their verbatim text, and
the creature records. Duplicate blocks (the fey file lists grig, nixie, and
pixie twice — standalone and under the SPRITE group) are collapsed when
their stat lines are identical and recorded in `shared['duplicates']`;
statistically differing duplicates fail closed. Every anomaly in the
transcription is recorded on the records, never silently rewritten.
"""
import re

try:
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import statblock_fields

_CAPS_TITLE = re.compile(r"^[A-Z][A-Z '()0-9,-]*$")
_HEADER_EXCLUDED = re.compile(r'^(COMBAT|FEATURES|TRAITS)$')
_LABELED_TRAITS = re.compile(r'^[A-Z][a-z]+ Traits:')


def _labeled_traits(line):
    return _LABELED_TRAITS.match(line) is not None


def catalog(file_name, lines):
    """Parse one transcribed creature file into (shared, sections, creatures)."""
    text = [line.rstrip(' \r') for line in lines(file_name)]
    block_starts = [i for i, line in enumerate(text, 1)
                    if i < len(text) and text[i].startswith('Size/Type:')]
    if not block_starts:
        raise ValueError(f'No stat blocks found in {file_name}')
    block_starts = _absorb_title_lines(text, block_starts)
    first_block = block_starts[0]
    features_line = next(i for i, line in enumerate(text, 1) if line == 'Features')
    # The traits list is headed either by a bare 'Traits' line (ANIMALS, FEY,
    # OUTSIDERS, ELEMENTALS) or by the type's labeled prose heading ('Vermin
    # Traits: Vermin possess the following traits ...' in VERMIN).
    traits_line = next((i for i, line in enumerate(text, 1)
                        if line == 'Traits' or _labeled_traits(line)), None)
    if traits_line is None:
        raise ValueError(f'No traits heading found in {file_name}')
    shared = dict(
        file=file_name,
        introText='\n'.join(text[0:features_line - 1]).strip(),
        featuresText='\n'.join(text[features_line - 1:traits_line - 2]).strip(),
        traitsText='\n'.join(text[traits_line - 1:first_block - 1]).strip(),
        duplicates=[],
        source={'file': file_name, 'line': features_line},
    )
    sections = _group_intros(file_name, text, block_starts)
    boundaries = sorted(block_starts + [section['line'] for section in sections.values()])
    creatures = {}
    fingerprints = {}
    for block_start in block_starts:
        later = [bound for bound in boundaries if bound > block_start]
        block_end = later[0] - 1 if later else len(text)
        record, fingerprint = _block(file_name, text[block_start - 1:block_end], block_start)
        # Restatement titles may pluralize ('PIXIES' restating the Pixie
        # block); collapse on the singular stem so a differing title alone
        # cannot split one creature into two records.
        stem = re.sub(r's$', '', record['id'])
        existing_id = next((existing for existing in creatures
                            if existing == record['id'] or
                            re.sub(r's$', '', existing) == stem), None)
        if existing_id is not None:
            if fingerprints[existing_id] != fingerprint:
                raise ValueError(f'Duplicate block {record["name"]!r} in {file_name} at line '
                                 f'{block_start} differs from its earlier stats')
            shared['duplicates'].append(dict(
                title=record['name'], line=block_start, duplicateOfId=existing_id,
                source={'file': file_name, 'line': block_start}))
            continue
        creatures[record['id']] = record
        fingerprints[record['id']] = fingerprint
    return shared, sections, creatures


def _norm_words(line):
    return re.findall(r'[a-z0-9]+', line.lower())


def _absorb_title_lines(text, block_starts):
    """Pull a block's doubled title line into the block.

    Grouped members are often written twice — an all-caps display line
    ('BALEEN WHALE') and the block title ('\\tBaleen Whale') directly under
    it, or a mixed-case twin ('Hoary Steed'). The line directly above a
    block start is part of that block when it is all-caps or repeats the
    block title; otherwise it would trail the previous block's text.
    """
    starts = set(block_starts)
    extended = []
    for start in block_starts:
        above = start - 1
        if above not in starts and above >= 1:
            prev = text[above - 1]
            title = text[start - 1].lstrip()
            caps = _CAPS_TITLE.fullmatch(prev) and not _HEADER_EXCLUDED.fullmatch(prev) \
                and prev.strip() != text[0].strip()
            twin = bool(prev.strip()) and _norm_words(prev) == _norm_words(title)
            if caps or twin:
                extended.append(above)
                continue
        extended.append(start)
    return extended


def _group_intros(file_name, text, block_starts):
    """The all-caps group intros: not block starts, with a COMBAT line before
    the next block start (the prose subsections inside a block carry no
    COMBAT before the next block and stay part of that block's text)."""
    sections = {}
    for i, line in enumerate(text, 1):
        if not _CAPS_TITLE.fullmatch(line) or _HEADER_EXCLUDED.fullmatch(line):
            continue
        if line.strip() == text[0].strip():
            continue
        if i in block_starts:
            continue
        next_block = next((start for start in block_starts if start > i), None)
        if next_block is None:
            continue
        span = text[i:next_block - 1]
        combat_header = any(candidate == 'COMBAT' for candidate in span)
        pasted_header = False
        if not combat_header:
            # The fey transcriber sometimes pastes the COMBAT header onto the
            # end of the intro paragraph ('... protect their homelands. Combat');
            # a section then still opens, its header riding the first prose line.
            first_prose = next((candidate for candidate in span if candidate.strip()), None)
            pasted_header = bool(first_prose and first_prose.rstrip().endswith('Combat'))
        # WHALE-style intro: no COMBAT header at all — the all-caps intro
        # names the family and the next member block's title carries the same
        # word ('WHALE' over '\\tBaleen Whale').
        family = (set(_norm_words(line.strip())) <= set(_norm_words(text[next_block - 1]))
                  and any(candidate.strip() for candidate in span))
        if not combat_header and not pasted_header and not family:
            continue
        key = re.sub(r'[^a-z0-9]+', '-', line.strip().lower()).strip('-')
        if key in sections:
            raise ValueError(f'Duplicate group intro {key!r} in {file_name}')
        next_boundary = next((other['line'] for other in sections.values()
                              if other['line'] > i), next_block)
        sections[key] = dict(
            id=key, name=line.strip(), line=i,
            text='\n'.join(text[i:next_boundary - 1]).strip(),
            source={'file': file_name, 'line': i},
        )
    return sections


def _block(file_name, block_lines, offset):
    lines = list(block_lines)
    title_line = lines[0].strip()
    alternate = None
    parenthetical = re.match(r'^(.*?) \(([^()]+)\)$', title_line)
    if parenthetical:
        title_line, alternate = parenthetical.group(1).strip(), parenthetical.group(2).strip()
    # 'BARBED DEVIL' and 'ANGEL, ASTRAL DEVA' both title-case word by word;
    # the comma of the inverted angel titles survives.
    name = ' '.join(word.capitalize() for word in title_line.split())
    fields = statblock_fields.fields(lines, name)
    record = dict(
        id=re.sub(r'[^a-z0-9]+', '-', title_line.lower()).strip('-'),
        name=name,
        alternateName=alternate,
        sizeId=None, sizeRank=None,
        classification=fields['Size/Type'],
        statBlockText='\n'.join(lines).rstrip(),
        source={'file': file_name, 'line': offset},
    )
    size_id, type_word, subtypes = statblock_fields.size_type(fields['Size/Type'])
    record['sizeId'] = size_id
    record['typeAfterTemplate'] = type_word
    record['subtypes'] = subtypes
    count, sides, bonus, hp, hit_dice_fraction = statblock_fields.hit_dice(fields['Hit Dice'])
    total, components, touch, flat, alternate_ac = statblock_fields.armor_class(fields['Armor Class'])
    space, reach, space_reach_note = statblock_fields.space_reach(fields['Space/Reach'])
    initiative_match = re.match(r'^([+-]?\d+)',
                                fields['Initiative'].replace('–', '-').replace('—', '-'))
    cr_match = re.match(r'^(\d+)(?:/(\d+))?', fields['Challenge Rating'])
    if not cr_match:
        raise ValueError(f'Unreadable Challenge Rating: {fields["Challenge Rating"]!r}')
    challenge_rating = (int(cr_match.group(1)) if cr_match.group(2) is None
                        else int(cr_match.group(1)) / int(cr_match.group(2)))
    if not initiative_match:
        raise ValueError(f'Unreadable Initiative: {fields["Initiative"]!r}')
    bab_text, grapple_text = (value.rstrip('*') for value in
                              fields['Base Attack/Grapple'].replace('–', '-').split('/'))
    # The swarms write 'no grapple' as an em dash; the record keeps None.
    bab, grapple = int(bab_text), None if grapple_text == '—' else int(grapple_text)
    attack_text, full_attack_text = fields['Attack'], fields['Full Attack']
    record.update(
        hitDiceText=fields['Hit Dice'], hitDice=count, hitDieSize=sides,
        hitDiceBonus=bonus if bonus else None, averageHitPoints=hp,
        hitDiceFraction=hit_dice_fraction,
        initiative=int(initiative_match.group(1)),
        initiativeText=fields['Initiative'],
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
        specialAttackNames=statblock_fields.names_list(fields['Special Attacks'] or '—'),
        specialQualityNames=statblock_fields.names_list(fields['Special Qualities']),
        **statblock_fields.saves(fields['Saves']),
        abilityScores=statblock_fields.abilities(fields['Abilities']),
        skillsText=fields['Skills'], featsText=fields['Feats'],
        environment=fields['Environment'], organization=fields['Organization'],
        challengeRating=challenge_rating,
        challengeRatingText=fields['Challenge Rating'],
        treasure=fields['Treasure'], alignmentText=fields['Alignment'],
        advancementText=fields['Advancement'],
        levelAdjustment=None if fields['Level Adjustment'].strip() == '—'
        else fields['Level Adjustment'].strip(),
        **statblock_fields.defenses(fields['Special Qualities']),
    )
    fingerprint = tuple(sorted(fields.items()))
    return record, fingerprint
