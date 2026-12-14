"""Language knowledge: race, Intelligence-bonus, class grants, purchases, literacy.

Canon (SKILLS.txt, Speak Language): a character starts at 1st level knowing the
race's automatic languages plus a number of bonus languages equal to the
starting Intelligence bonus, chosen from the race's bonus-language list (or any
non-secret language for the races that say "Any"). Speak Language ranks
purchase further languages, one per rank, purchased one at a time. A literate
character — anyone but a barbarian who has not spent skill points to become
literate — can read and write any language she speaks.

Barbarian illiteracy (BARBARIAN.txt): a barbarian may spend 2 skill points to
read and write all languages he speaks; a barbarian who gains a level in any
other class automatically gains literacy (retroactively), and later barbarian
levels never remove literacy once held. Class language grants come from typed
class records (`languages.automatic`, currently the druid's secret Druidic).

Character state: `bonusLanguages` (the recorded starting choices),
`literacyPurchased` (the 2-point spend), and `skillRanks` `speak-language:`
keys. Everything else is derived from typed records, never cached.
"""

if __package__:
    from .ability_scores import ability_modifier
    from .skill_rules import slug
else:
    from ability_scores import ability_modifier
    from skill_rules import slug


def language_catalog(core):
    """Languages from the Speak Language table: name -> speakers/alphabet/secret."""
    skill = next(row for row in core['skills']['skills'] if row['id'] == 'speak-language')
    catalog = {}
    for name, speakers, alphabet in skill['tables'][0]['rows']:
        catalog[name] = dict(speakers=speakers, alphabet=alphabet,
                             secret='(only)' in speakers)
    return catalog


def race_languages(core, race_id):
    """Automatic and bonus languages for one race (the race record owns the facts)."""
    race = next(record for record in core['progression']['races'] if record['id'] == race_id)
    languages = race['effective']['languages']
    return dict(automatic=list(languages.get('automatic', ())),
                bonus=list(languages.get('bonus', ())),
                anyBonus=bool(languages.get('anyBonus')),
                exclusions=list(languages.get('exclusions', ())))


def class_languages(core, class_levels):
    """Languages granted by class records with at least one level (epic via extends)."""
    classes = {record['id']: record for record in core['progression']['classes']}
    granted = {}
    for class_id in sorted(class_levels):
        if class_levels[class_id] < 1:
            continue
        record = classes.get(class_id)
        if record is None:
            raise ValueError(f'Unknown class: {class_id!r}')
        record = classes.get(record.get('extends'), record)
        grant = record.get('languages') or {}
        for name in grant.get('automatic', ()):
            granted[name] = grant.get('source')
    return granted


def starting_bonus_languages(score):
    """Bonus language slots from the starting Intelligence bonus."""
    return max(0, ability_modifier(score))


def check_bonus_language_selection(core, race_id, score, names):
    """Validate the 1st-level bonus-language choice; returns canonical names.

    Exactly the starting Intelligence bonus must be chosen (an empty choice is
    allowed only when the bonus is zero). List-restricted races pick from their
    bonus list; "Any" races pick any catalog language except secret ones.
    """
    race = race_languages(core, race_id)
    catalog = language_catalog(core)
    by_casefold = {name.casefold(): name for name in catalog}
    want = starting_bonus_languages(score)
    names = list(names or ())
    if len(names) != want:
        raise ValueError(f'Record exactly {want} bonus languages for starting Intelligence {score}')
    allowed = {name.casefold(): name for name in race['bonus']}
    result = []
    for name in names:
        canonical = allowed.get(str(name).casefold())
        if canonical is None and race['anyBonus']:
            canonical = by_casefold.get(str(name).casefold())
        if canonical is None:
            if race['anyBonus']:
                raise ValueError(f'Unknown bonus language: {name}')
            raise ValueError(f'{name} is not on the {race_id} bonus language list')
        if race['anyBonus'] and catalog[canonical]['secret']:
            raise ValueError(f'Secret languages cannot be chosen as bonus languages: {canonical}')
        result.append(canonical)
    if len(set(result)) != len(result):
        raise ValueError('Choose distinct bonus languages')
    return result


def purchasable_language_name(core, language_slug):
    """Canonical name for a speak-language slug; raises for secret languages.

    Languages on the Common Languages table marked "(only)" (Druidic) are
    secret and cannot be purchased. Slugs outside the table (Drow Sign
    Language and other catalog entries) return None — purchasable.
    """
    catalog = language_catalog(core)
    match = {slug(name): (name, data['secret']) for name, data in catalog.items()}.get(language_slug)
    if match is None:
        return None
    name, secret = match
    if secret:
        raise ValueError(f'{name} is a secret language and cannot be purchased')
    return name


def known_languages(core, race_id, class_levels, skill_ranks, bonus_languages=(),
                    literacy_purchased=False, illiterate=False):
    """Categorize all known languages; spoken is the de-duplicated union.

    Purchased keys are Speak Language slugs; display names resolve through the
    catalog when the language is on the Common Languages table. Literacy is
    derived: literate unless the character has barbarian levels, no levels in
    any other class, and has not spent the 2 skill points. The Illiterate
    trait (TRAITS.txt) overrides every other cause: only the trait's own
    2-skill-point buyout restores literacy.
    """
    catalog = language_catalog(core)
    by_slug = {slug(name): name for name in catalog}
    race = race_languages(core, race_id)
    bonus_languages = list(bonus_languages or ())
    purchased = []
    for key, ranks in (skill_ranks or {}).items():
        if key.startswith('speak-language:') and ranks >= 1:
            purchased.append(by_slug.get(key.partition(':')[2],
                                         key.partition(':')[2].replace('-', ' ').title()))
    class_granted = class_languages(core, class_levels)

    def unique(names):
        seen, result = set(), []
        for name in names:
            if name.casefold() not in seen:
                seen.add(name.casefold())
                result.append(name)
        return result

    spoken = unique([*race['automatic'], *bonus_languages, *class_granted, *purchased])
    barbarian_levels = class_levels.get('barbarian', 0)
    other_levels = any(levels >= 1 for class_id, levels in class_levels.items()
                       if class_id != 'barbarian')
    literate = (bool(literacy_purchased) if illiterate
                else bool(literacy_purchased) or other_levels or barbarian_levels == 0)
    return dict(race=race['automatic'], intBonus=bonus_languages,
                purchased=purchased, spoken=spoken,
                literacy='literate' if literate else 'illiterate',
                **{'class': sorted(class_granted)})


def character_languages(core, character, race_id):
    """known_languages for a character record (classChoices -> class levels)."""
    class_levels = {}
    for class_id in character.get('classChoices', ()):
        class_levels[class_id] = class_levels.get(class_id, 0) + 1
    return known_languages(core, race_id, class_levels, character.get('skillRanks', {}),
                           character.get('bonusLanguages', ()),
                           character.get('literacyPurchased', False))


def literacy_status(core, class_levels, literacy_purchased=False, illiterate=False):
    """'literate' or 'illiterate' for recorded class levels (see known_languages)."""
    if illiterate:
        return 'literate' if literacy_purchased else 'illiterate'
    barbarian_levels = class_levels.get('barbarian', 0)
    other_levels = any(levels >= 1 for class_id, levels in class_levels.items()
                       if class_id != 'barbarian')
    if literacy_purchased or other_levels or barbarian_levels == 0:
        return 'literate'
    return 'illiterate'
