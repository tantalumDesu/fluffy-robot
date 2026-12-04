"""Summon monster and summon nature's ally level lists, verbatim from
SPELLBOOK.txt.

Each entry keeps the corpus's name string verbatim (including the aquatic
footnote digit, parenthetical creature kinds, and the bracketed alignment and
loadout variants); the parsed fields (`templateId`, `alignmentTag`,
`aquaticOnly`) are data read from those strings. Summon nature's ally entries
without a bracketed alignment are neutral — its prose states all the table's
creatures are neutral unless otherwise noted. The three pixie footnotes are
row-level `footnotes`, never creature entries.
"""


def _parse(name, *, tag, family):
    aquatic_only = name.rstrip().endswith('1')
    template_id = None
    stripped = name
    if stripped.startswith('Celestial '):
        template_id = 'celestial-creature'
    elif stripped.startswith('Fiendish '):
        template_id = 'fiendish-creature'
    if tag is None:
        import re
        match = re.search(r'\[([A-Z]{2})', stripped)
        tag = match.group(1) if match else 'N'
    return dict(name=stripped, templateId=template_id, alignmentTag=tag,
                aquaticOnly=aquatic_only)


SUMMON_MONSTER = {
    1: [('Celestial dog', 'LG'), ('Celestial owl', 'LG'), ('Celestial giant fire beetle', 'NG'),
        ('Celestial porpoise1', 'NG'), ('Celestial badger', 'CG'), ('Celestial monkey', 'CG'),
        ('Fiendish dire rat', 'LE'), ('Fiendish raven', 'LE'),
        ('Fiendish monstrous centipede, Medium', 'NE'),
        ('Fiendish monstrous scorpion, Small', 'NE'), ('Fiendish hawk', 'CE'),
        ('Fiendish monstrous spider, Small', 'CE'), ('Fiendish octopus1', 'CE'),
        ('Fiendish snake, Small viper', 'CE')],
    2: [('Celestial giant bee', 'LG'), ('Celestial giant bombardier beetle', 'NG'),
        ('Celestial riding dog', 'NG'), ('Celestial eagle', 'CG'), ('Lemure (devil)', 'LE'),
        ('Fiendish squid1', 'LE'), ('Fiendish wolf', 'LE'),
        ('Fiendish monstrous centipede, Large', 'NE'),
        ('Fiendish monstrous scorpion, Medium', 'NE'), ('Fiendish shark, Medium1', 'NE'),
        ('Fiendish monstrous spider, Medium', 'CE'), ('Fiendish snake, Medium viper', 'CE')],
    3: [('Celestial black bear', 'LG'), ('Celestial bison', 'NG'),
        ('Celestial dire badger', 'CG'), ('Celestial Hippogriff', 'CG'),
        ('Elemental, Small (any)', 'N'), ('Fiendish ape', 'LE'),
        ('Fiendish dire weasel', 'LE'), ('Hell hound', 'LE'),
        ('Fiendish snake, constrictor', 'LE'), ('Fiendish boar', 'NE'),
        ('Fiendish dire bat', 'NE'), ('Fiendish monstrous centipede, Huge', 'NE'),
        ('Fiendish crocodile', 'CE'), ('Dretch (demon)', 'CE'),
        ('Fiendish snake, Large viper', 'CE'), ('Fiendish wolverine', 'CE')],
    4: [('Archon, lantern', 'LG'), ('Celestial giant owl', 'LG'), ('Celestial giant eagle', 'CG'),
        ('Celestial lion', 'CG'), ('Mephit (any)', 'N'), ('Fiendish dire wolf', 'LE'),
        ('Fiendish giant wasp', 'LE'), ('Fiendish giant praying mantis', 'NE'),
        ('Fiendish shark, Large1', 'NE'), ('Yeth hound', 'NE'),
        ('Fiendish monstrous spider, Large', 'CE'), ('Fiendish snake, Huge viper', 'CE'),
        ('Howler', 'CE')],
    5: [('Archon, hound', 'LG'), ('Celestial brown bear', 'LG'),
        ('Celestial giant stag beetle', 'NG'), ('Celestial sea cat1', 'NG'),
        ('Celestial griffon', 'CG'), ('Elemental, Medium (any)', 'N'), ('Achaierai', 'LE'),
        ('Devil, bearded', 'LE'), ('Fiendish deinonychus', 'LE'), ('Fiendish dire ape', 'LE'),
        ('Fiendish dire boar', 'NE'), ('Fiendish shark, Huge', 'NE'),
        ('Fiendish monstrous scorpion, Large', 'NE'), ('Shadow mastiff', 'NE'),
        ('Fiendish dire wolverine', 'CE'), ('Fiendish giant crocodile', 'CE'),
        ('Fiendish Tiger', 'CE')],
    6: [('Celestial polar bear', 'LG'), ('Celestial orca whale1', 'NG'), ('Bralani (eladrin)', 'CG'),
        ('Celestial dire lion', 'CG'), ('Elemental, Large (any)', 'N'), ('Janni (genie)', 'N'),
        ('Chaos beast', 'CN'), ('Devil, chain', 'LE'), ('Xill', 'LE'),
        ('Fiendish monstrous centipede, Gargantuan', 'NE'), ('Fiendish rhinoceros', 'NE'),
        ('Fiendish elasmosaurus1', 'CE'), ('Fiendish monstrous spider, Huge', 'CE'),
        ('Fiendish snake, giant constrictor', 'CE')],
    7: [('Celestial elephant', 'LG'), ('Avoral (guardinal)', 'NG'),
        ('Celestial baleen whale1', 'NG'), ('Djinni (genie)', 'CG'),
        ('Elemental, Huge (any)', 'N'), ('Invisible stalker', 'N'), ('Devil, bone', 'LE'),
        ('Fiendish megaraptor', 'LE'), ('Fiendish monstrous scorpion, Huge', 'NE'),
        ('Babau (demon)', 'CE'), ('Fiendish giant octopus1', 'CE'), ('Fiendish girallon', 'CE')],
    8: [('Celestial dire bear', 'LG'), ('Celestial cachalot whale1', 'NG'),
        ('Celestial triceratops', 'NG'), ('Lillend', 'CG'), ('Elemental, greater (any)', 'N'),
        ('Fiendish giant squid1', 'LE'), ('Hellcat', 'LE'),
        ('Fiendish monstrous centipede, Colossal', 'NE'), ('Fiendish dire tiger', 'CE'),
        ('Fiendish monstrous spider, Gargantuan', 'CE'), ('Fiendish tyrannosaurus', 'CE'),
        ('Vrock (demon)', 'CE')],
    9: [('Couatl', 'LG'), ('Leonal (guardinal)', 'NG'), ('Celestial roc', 'CG'),
        ('Elemental, elder (any)', 'N'), ('Devil, barbed', 'LE'),
        ('Fiendish dire shark1', 'NE'), ('Fiendish monstrous scorpion, Gargantuan', 'NE'),
        ('Night hag', 'NE'), ('Bebilith (demon)', 'CE'),
        ('Fiendish monstrous spider, Colossal', 'CE'), ('Hezrou (demon)', 'CE')],
}

SUMMON_NATURES_ALLY = {
    1: ['Dire Rat', 'Eagle (animal)', 'Monkey (animal)', 'Octopus1 (animal)', 'Owl (animal)',
        'Porpoise1 (animal)', 'Snake, Small viper (animal)', 'Wolf (animal)'],
    2: ['Bear, black (animal)', 'Crocodile (animal)', 'Dire badger', 'Dire bat',
        'Elemental, Small (any)', 'Hippogriff', 'Shark, Medium1 (animal)',
        'Snake, Medium viper (animal)', 'Squid1 (animal)', 'Wolverine (animal)'],
    3: ['Ape (animal)', 'Dire weasel', 'Dire wolf', 'Eagle, giant [NG]', 'Lion',
        'Owl, giant [NG]', 'Satyr [CN; without pipes]', 'Shark, Large1 (animal)',
        'Snake, constrictor (animal)', 'Snake, Large viper (animal)', 'Thoqqua'],
    4: ['Arrowhawk, juvenile', 'Bear, brown (animal)', 'Crocodile, giant (animal)',
        'Deinonychus (dinosaur)', 'Dire ape', 'Dire boar', 'Dire wolverine',
        'Elemental, Medium (any)', 'Salamander, flamebrother [NE]', 'Sea cat1',
        'Shark, Huge1 (animal)', 'Snake, Huge viper (animal)', 'Tiger (animal)',
        'Tojanida, juvenile1', 'Unicorn [CG]', 'Xorn, minor'],
    5: ['Arrowhawk, adult', 'Bear, polar (animal)', 'Dire lion', 'Elasmosaurus1 (dinosaur)',
        'Elemental, Large (any)', 'Griffon', 'Janni (genie)', 'Rhinoceros (animal)',
        'Satyr [CN; with pipes]', 'Snake, giant constrictor (animal)', 'Nixie (sprite)',
        'Tojanida, adult1', 'Whale, orca1 (animal)'],
    6: ['Dire bear', 'Elemental, Huge (any)', 'Elephant (animal)', 'Girallon',
        'Megaraptor (dinosaur)', 'Octopus, giant1 (animal)',
        'Pixie* (sprite) [NG; no special arrows]', 'Salamander, average [NE]', 'Whale, baleen1',
        'Xorn, average'],
    7: ['Arrowhawk, elder', 'Dire tiger', 'Elemental, greater (any)', 'Djinni (genie) [NG]',
        'Invisible stalker', 'Pixie* (sprite) [NG; with sleep arrows]', 'Squid, giant1 (animal)',
        'Triceratops (dinosaur)', 'Tyrannosaurus (dinosaur)', 'Whale, cachalot1 (animal)',
        'Xorn, elder'],
    8: ['Dire shark1', 'Roc', 'Salamander, noble [NE]', 'Tojanida, elder'],
    9: ['Elemental, elder', 'Grig [NG; with fiddle] (sprite)',
        'Pixie* (sprite) [NG; with sleep and memory loss arrows]', 'Unicorn, celestial charger'],
}

NA_DANCE_FOOTNOTE = {'cannot': '* Can\u2019t cast Otto\u2019s Irresistible Dance',
                     'can': '* Can cast Otto\u2019s Irresistible Dance'}


def catalog():
    """The per-spell summon lists plus the prose rules both families share."""
    shared_rules = dict(
        appearsWhereDesignatedActsOnCastersTurn=True,
        attacksOpponentsToTheBestOfItsAbility=True,
        cannotSummonOrConjureAnotherCreature=True,
        cannotUseTeleportationOrPlanarTravel=True,
        requiresEnvironmentThatCanSupportThem=True,
        spellTakesSummonedCreatureAlignmentType=True,
    )
    out = {}
    for roman, level in zip('i ii iii iv v vi vii viii ix'.split(), range(1, 10)):
        spell_id = f'summon-monster-{roman}'
        out[spell_id] = dict(
            levels={str(level): [_parse(name, tag=tag, family='summon-monster')
                                 for name, tag in SUMMON_MONSTER[level]]},
            footnotes=[], rules=dict(shared_rules),
            source={'file': 'SPELLBOOK.txt', 'heading': f'Summon Monster {roman.upper()}'})
    for roman, level in zip('i ii iii iv v vi vii viii ix'.split(), range(1, 10)):
        spell_id = f'summon-natures-ally-{roman}'
        footnotes = []
        if level in (6, 7):
            footnotes.append(NA_DANCE_FOOTNOTE['cannot'])
        if level == 9:
            footnotes.append(NA_DANCE_FOOTNOTE['can'])
        out[spell_id] = dict(
            levels={str(level): [_parse(name, tag=None, family='summon-natures-ally')
                                 for name in SUMMON_NATURES_ALLY[level]]},
            footnotes=footnotes,
            allCreaturesNeutralUnlessOtherwiseNoted=True,
            rules=dict(shared_rules),
            source={'file': 'SPELLBOOK.txt', 'heading': f'Summon Nature\u2019s Ally {roman.upper()}'})
    return out
