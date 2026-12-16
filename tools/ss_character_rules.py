"""Savage Species Chapter 2: MONSTER CHARACTERS - typed rules + stat-block deriver.

Canon source: MONSTER CHARACTERS.txt (user transcription of Savage Species,
chapter 2). The chapter gives a generic framework for turning a base
creature's Monster Manual stat block into a character's racial stat block:

- ability score modifiers come from the stat block scores (subtract 10 or 11,
  whichever leaves an even number; scores below 6 are kept with no modifier),
- starting skill points and feats come from Hit Dice and type,
- Table 2-4 says what a monster character keeps, loses, or changes.

Scope ruling (2026-12-16): these rules do not apply to all creatures; more
complex creatures are adjudicated differently. Assume the monsters offered as
potential character races ("... as characters" prose) are simple enough for
these rules to be appropriate **where an explicit example is not given** - a
printed racial-trait bullet block always wins over the derived one.

This module is a deriver only: it never writes canon text. Derived blocks are
computed artifacts for review and typed-data integration.
"""

import json
import re
import sys
from pathlib import Path

CORE_PATH = Path(__file__).resolve().parent.parent / 'dnd-core.json'

SS_RULES = {
    'source': {'file': 'MONSTER CHARACTERS.txt', 'note': 'Savage Species ch. 2 transcription'},
    'abilityScoreModifiers': {
        'rule': "Subtract either 10 or 11 (whichever leaves an even number) from each "
                "ability score in its Monster Manual entry to determine the number you "
                "add to your ability score roll.",
        'workedExample': {
            'base': 'behir: Str 26, Dex 13, Con 21, Int 7, Wis 14, Cha 12',
            'derived': '+16 Strength, +2 Dexterity, +10 Constitution, -4 Intelligence, '
                       '+4 Wisdom, +2 Charisma',
        },
        'lowScoreRule': "Do not roll for any ability score the base creature has that is "
                        "less than 6; just use the base creature's score without applying "
                        "any further racial modifiers to it.",
        'pcFloor': 'A creature with an Intelligence score below 3 cannot be a PC; ability '
                   'scores below 1 are usually unplayable.',
    },
    'startingSkillPoints': {
        'rule': '(2 + Int mod) x (HD + 3)',
        'dragonOrFey': '(6 + Int mod) x (HD + 3)',
        'note': 'Table 2-1: Monster Character Starting Skill Points.',
    },
    'startingFeats': {
        'rule': 'one feat, plus one additional feat if it has at least 3 Hit Dice, plus an '
                "additional feat for each additional 3 HD it has (1 + floor(HD / 3))",
        'note': 'Table 2-5 grants a feat at HD or level 1, 3, 6, 9, 12, 15, and 18.',
    },
    'table24RetainedAndLost': {
        'keep': ['Hit Dice', 'Natural armor', 'Base attack bonus', 'Size', 'Type',
                 'Natural weapons', 'Face/Reach', 'Special attacks', 'Special qualities'],
        'lose': ['Feats', 'Skills', 'Treasure', 'Organization', 'Challenge Rating'],
        'change': ['Initiative', 'Speed', 'Base save bonuses', 'Alignment'],
        'notes': [
            "Monster characters retain any racial bonus feats, such as a marilith's "
            "Multidexterity feat.",
            'Monster characters retain any racial bonuses to skills and treat the base '
            "creature's skills as class skills.",
            'The transcription repeats a trailing "Size" row in the Keep column; carried '
            'as the single Size entry (held anomaly, unadjudicated).',
        ],
    },
}

# Table 2-1 in the transcription lists these types at (2 + Int mod) x (HD + 3).
_SIMPLE_TYPES = {
    'aberration', 'animal', 'construct', 'elemental', 'giant', 'humanoid',
    'magical-beast', 'monstrous-humanoid', 'outsider', 'plant', 'undead',
}
_DRAGON_FEY_TYPES = {'dragon', 'fey'}

_TYPE_WORDS = {
    'aberration': 'aberration', 'animal': 'animal', 'construct': 'construct',
    'dragon': 'dragon', 'elemental': 'elemental', 'fey': 'fey', 'giant': 'giant',
    'humanoid': 'humanoid', 'magical-beast': 'magical beast',
    'monstrous-humanoid': 'monstrous humanoid', 'outsider': 'outsider',
    'plant': 'plant', 'undead': 'undead', 'vermin': 'vermin',
}

ABILITY_ORDER = ('str', 'dex', 'con', 'int', 'wis', 'cha')
ABILITY_NAMES = {'str': 'Strength', 'dex': 'Dexterity', 'con': 'Constitution',
                 'int': 'Intelligence', 'wis': 'Wisdom', 'cha': 'Charisma'}


def load_core(path=None):
    with open(path or CORE_PATH, encoding='utf-8') as handle:
        return json.load(handle)


def ability_modifiers(scores):
    """SS ability-score rule. Returns (mods, kept_as_is).

    mods: {ability: amount} for scores of 6+ (zero mods included).
    kept_as_is: abilities below 6 - base score used, no racial modifier.
    """
    mods, kept = {}, {}
    for ability in ABILITY_ORDER:
        score = scores.get(ability)
        if score is None:
            continue
        if score < 6:
            kept[ability] = score
        else:
            mods[ability] = score - (10 if score % 2 == 0 else 11)
    return mods, kept


def _normalize_type(type_id):
    return (type_id or '').strip().lower().replace(' ', '-')


def starting_skill_points(type_id, hit_dice, int_score):
    """Table 2-1. Returns (points_formula, notes)."""
    type_id = _normalize_type(type_id)
    int_mod = (int_score - 10) // 2 if int_score is not None else 0
    if type_id in _DRAGON_FEY_TYPES:
        base = 6
    elif type_id in _SIMPLE_TYPES:
        base = 2
    else:
        # Vermin (and any type missing from the transcription) is a held gap.
        return None, [f"type '{type_id}' is not listed in the transcribed Table 2-1"]
    multiplier = hit_dice + 3
    return {'base': base, 'intMod': int_mod, 'multiplier': multiplier,
            'formula': f'{base + int_mod} x {multiplier}'}, []


def starting_feats(hit_dice):
    """1 + floor(HD / 3), matching the prose and Table 2-5."""
    return 1 + hit_dice // 3


def _hit_dice_count(monster):
    text = monster.get('hitDiceText') or ''
    match = re.match(r'\s*(\d+)d(\d+)', text)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None


def _natural_armor_bonus(monster):
    components = (monster.get('armorClass') or {}).get('components') or ''
    match = re.search(r'\+(\d+) natural', components)
    return int(match.group(1)) if match else 0


def _base_saves(monster):
    """Base save bonuses = printed saves minus ability modifiers (SS keeps them;
    they change only with ability scores or related feats)."""
    raw = monster.get('saves') or {}
    saves = {}
    for key, names in (('fortitude', ('fortitude', 'fort')), ('reflex', ('reflex', 'ref')),
                       ('will', ('will',))):
        for name in names:
            if raw.get(name) is not None:
                saves[key] = raw[name]
                break
    scores = monster.get('abilityScores') or {}
    out = {}
    for key, ability in (('fortitude', 'con'), ('reflex', 'dex'), ('will', 'wis')):
        total = saves.get(key)
        if total is None:
            continue
        mod = (scores.get(ability, 10) - 10) // 2 if scores.get(ability) is not None else 0
        out[key] = total - mod
    return out


def _vision(monster):
    names = ' | '.join(monster.get('specialQualityNames') or [])
    found = []
    for pattern, label in ((r'[Dd]arkvision', 'darkvision'),
                           (r'[Ll]ow-light vision', 'low-light vision'),
                           (r'[Bb]lindsense', 'blindsense'),
                           (r'[Bb]lindsight', 'blindsight')):
        if re.search(pattern, names):
            found.append(label)
    return found


def derive_character_block(monster):
    """Derive the character-side racial stat block per the SS framework."""
    hd_count, hd_die = _hit_dice_count(monster)
    type_id = _normalize_type(monster.get('typeId'))
    scores = monster.get('abilityScores') or {}
    mods, kept_as_is = ability_modifiers(scores)
    skill_points, notes = starting_skill_points(type_id, hd_count or 0, scores.get('int'))
    la = monster.get('levelAdjustment')
    block = {
        'monsterId': monster['id'],
        'abilityModifiers': mods,
        'abilityScoresKeptAsIs': kept_as_is,
        'sizeId': monster.get('sizeId'),
        'spaceReach': monster.get('spaceReach'),
        'speeds': monster.get('speeds'),
        'vision': _vision(monster),
        'racialHitDice': {'levels': hd_count, 'die': f'd{hd_die}', 'type': type_id,
                          'hitDiceText': monster.get('hitDiceText')},
        'baseAttackBonus': monster.get('baseAttackBonus'),
        'baseSaves': _base_saves(monster),
        'naturalArmorBonus': _natural_armor_bonus(monster),
        'specialAttackNames': monster.get('specialAttackNames') or [],
        'specialQualityNames': monster.get('specialQualityNames') or [],
        'racialSkillPoints': skill_points,
        'racialFeats': starting_feats(hd_count or 0),
        'levelAdjustment': la,
        'effectiveCharacterLevel': (hd_count + la) if (hd_count is not None and la is not None) else None,
        'derivation': 'savage-species-table-2-framework',
        'notes': notes,
    }
    return block


_ABBR = {'str': 'Str', 'dex': 'Dex', 'con': 'Con', 'int': 'Int', 'wis': 'Wis', 'cha': 'Cha'}


def race_facts_from_block(block):
    """The derived block as race-record `own` facts, matching the shapes the
    bulleted character sections type into."""
    hd = block['racialHitDice']
    adjustments = [dict(type='abilityAdjustment', ability=ABILITY_NAMES[ability],
                        abbr=_ABBR[ability], amount=block['abilityModifiers'][ability])
                   for ability in ABILITY_ORDER
                   if block['abilityModifiers'].get(ability)]
    skill = block['racialSkillPoints']
    multiplier = skill['multiplier'] if skill else None
    base = skill['base'] if skill else None
    return dict(
        abilityAdjustments=adjustments,
        creatureType=hd['type'],
        racialHitDice=dict(levels=hd['levels'], creatureType=hd['type'],
                           hitDice=f"{hd['levels']}{hd['die']}",
                           babBonus=block['baseAttackBonus'], saves=block['baseSaves']),
        racialSkillPoints=(dict(formula=f'{multiplier} x ({base} + Int modifier)',
                                multiplier=multiplier, ability='Int', minimum=None)
                           if multiplier else None),
        racialFeats=dict(count=block['racialFeats']),
        naturalArmor=(dict(bonus=block['naturalArmorBonus'])
                      if block['naturalArmorBonus'] else None))


def format_ability_modifiers(mods, kept_as_is=None):
    parts = [f"{amount:+d} {ABILITY_NAMES[ability]}" if amount else f"no {ABILITY_NAMES[ability]} modifier"
             for ability, amount in mods.items() if ability in ABILITY_ORDER]
    parts = [p for p in parts if not p.startswith('no ')]
    for ability, score in (kept_as_is or {}).items():
        parts.append(f"{ABILITY_NAMES[ability]} kept at {score} (base score below 6)")
    return ', '.join(parts) + '.' if parts else '(none).'


def format_block(block):
    words = _TYPE_WORDS.get(block['racialHitDice']['type'], block['racialHitDice']['type'])
    hd = block['racialHitDice']
    lines = [
        format_ability_modifiers(block['abilityModifiers'], block['abilityScoresKeptAsIs']),
        f"Size: {block['sizeId']}. Space/Reach: "
        f"{(block['spaceReach'] or {}).get('spaceFt')} feet/"
        f"{(block['spaceReach'] or {}).get('reachFt')} feet.",
        f"Speeds: {block['speeds']}.",
        f"Vision: {', '.join(block['vision']) or '(none parsed)'}.",
        f"Racial Hit Dice: {hd['levels']} levels of {words} ({hd['hitDiceText']}); "
        f"base attack bonus +{block['baseAttackBonus']}; base saves {block['baseSaves']}.",
        f"Racial Skills: {block['racialSkillPoints']}.",
        f"Racial Feats: {block['racialFeats']} feats.",
        f"Natural armor: +{block['naturalArmorBonus']} bonus.",
        f"Special Attacks (see above): {', '.join(block['specialAttackNames']) or '(none)'}.",
        f"Special Qualities (see above): {', '.join(block['specialQualityNames']) or '(none)'}.",
        f"Level adjustment: {block['levelAdjustment']}. "
        f"Effective character level: {block['effectiveCharacterLevel']}.",
    ]
    return '\n'.join(f'    {line}' for line in lines)


# ---------------------------------------------------------------------------
# Validation: derived block vs printed racial-trait bullets where they exist.
# ---------------------------------------------------------------------------

def printed_ability_mods(race):
    out = {}
    for trait in race.get('traits', []):
        for mechanic in trait.get('mechanics', []):
            if mechanic.get('type') == 'abilityAdjustment':
                out[mechanic['abbr'].lower()] = mechanic['amount']
    return out


def compare_with_printed(block, race):
    """Return a verdict dict. Printed bullets win; deltas are reported only."""
    printed = printed_ability_mods(race)
    derived = {ability: amount for ability, amount in block['abilityModifiers'].items() if amount}
    deltas = []
    for ability in ABILITY_ORDER:
        if printed.get(ability, 0) != derived.get(ability, 0):
            deltas.append(f"{ability}: printed {printed.get(ability, 0):+d} vs derived {derived.get(ability, 0):+d}")
    own = race.get('own') or {}
    checks = []
    printed_nat = (own.get('naturalArmor') or {}).get('bonus')
    if printed_nat is not None and printed_nat != block['naturalArmorBonus']:
        checks.append(f"natural armor: printed +{printed_nat} vs stat block +{block['naturalArmorBonus']}")
    printed_hd = own.get('racialHitDice') or {}
    if printed_hd.get('levels') is not None and printed_hd['levels'] != block['racialHitDice']['levels']:
        checks.append(f"racial HD levels: printed {printed_hd['levels']} vs stat block {block['racialHitDice']['levels']}")
    printed_feats = (own.get('racialFeats') or {}).get('count')
    if printed_feats is not None and printed_feats != block['racialFeats']:
        checks.append(f"feats: printed {printed_feats} vs derived {block['racialFeats']}")
    printed_mult = (own.get('racialSkillPoints') or {}).get('multiplier')
    derived_mult = (block['racialSkillPoints'] or {}).get('multiplier')
    if printed_mult is not None and derived_mult is not None and printed_mult != derived_mult:
        checks.append(f"skill multiplier: printed {printed_mult} vs derived {derived_mult}")
    if not printed and not any((own.get('naturalArmor'), own.get('racialHitDice'), own.get('racialFeats'), own.get('racialSkillPoints'))):
        verdict = 'no printed example (derive-only)'
    elif not deltas and not checks:
        verdict = 'MATCH'
    else:
        verdict = 'DIFFER'
    return {'verdict': verdict, 'abilityDeltas': deltas, 'fieldDeltas': checks}


NINE_PROSE_ONLY = ['kuo-toa', 'locathah', 'sahuagin', 'xill', 'cloud-giant', 'fire-giant',
                   'frost-giant', 'storm-giant', 'merfolk']


def run_check(core=None):
    core = core or load_core()
    monsters = core['companions']['monstersById']
    races = {race['id']: race for race in core['progression']['races']}
    rows = []
    for race_id, race in sorted(races.items()):
        monster = monsters.get(race_id)
        if not monster:
            continue
        block = derive_character_block(monster)
        comparison = compare_with_printed(block, race)
        rows.append((race_id, block, comparison))
    return rows


def main(argv):
    if len(argv) >= 2 and argv[1] == 'derive' and len(argv) >= 3:
        core = load_core()
        monster = core['companions']['monstersById'][argv[2]]
        block = derive_character_block(monster)
        print(f"{monster['name']} -> derived character block")
        print(format_block(block))
        return 0
    # default: check everything
    rows = run_check()
    print('== Savage Species derivation vs printed racial-trait blocks ==')
    for race_id, block, comparison in rows:
        label = ' [prose-only]' if race_id in NINE_PROSE_ONLY else ''
        print(f"{race_id}{label}: {comparison['verdict']}")
        if comparison['verdict'] == 'DIFFER':
            for delta in comparison['abilityDeltas'] + comparison['fieldDeltas']:
                print(f"    {delta}")
    print()
    print('== Derived blocks for the nine prose-only character sections ==')
    for race_id in NINE_PROSE_ONLY:
        block = next((b for rid, b, _ in rows if rid == race_id), None)
        if not block:
            print(f"{race_id}: NO MATCHING MONSTER")
            continue
        print(f"--- {race_id} ---")
        print(format_block(block))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
