"""The fifteen artifacts: guarded profiles, cross-referenced machines."""
import json
import unittest

from tools.core_cache import load_core
from tools.artifacts import catalog as build_artifacts
from tools.organize_core import canon_path

CORE = load_core()
ARTIFACTS = CORE['inventory']['artifactsById']
DMG = {key: record for key, record in ARTIFACTS.items()
       if record['source']['file'] == 'INTELLIGENT & ARTIFACTS.txt'}
ITEMS = CORE['inventory']['itemsById']
SOURCE_FILE = 'INTELLIGENT & ARTIFACTS.txt'


def source_lines():
    with open(canon_path(SOURCE_FILE), encoding='utf-8') as handle:
        return handle.read().splitlines()


class ArtifactCatalogTest(unittest.TestCase):
    """Fifteen records; thirteen minted; sphere and talisman cross-referenced."""

    def test_all_fifteen_records(self):
        self.assertEqual(len(DMG), 15)
        self.assertEqual(len(ARTIFACTS), 30)  # 15 DMG + 15 ELH, merged
        minors = [key for key, record in DMG.items() if record['tier'] == 'minor']
        majors = [key for key, record in DMG.items() if record['tier'] == 'major']
        self.assertEqual(len(minors), 10)
        self.assertEqual(sorted(majors), ['moaning-diamond', 'orbs-of-dragonkind',
                                          'saints-mace', 'shadowstaff', 'shield-of-the-sun'])
        for key, record in DMG.items():
            self.assertTrue(record['source']['file'] == SOURCE_FILE, key)
            self.assertIn(record['resolution'],
                          ('reference-only', 'supported-workflow'), key)

    def test_the_thirteen_minted_items(self):
        minted = {key for key, record in DMG.items()
                  if record['itemId'].startswith('artifact:')}
        self.assertEqual(len(minted), 13)
        # All thirteen are typed: six on the item-layer powers and passive
        # records (the book, the deck, the orbs, the mace, the Shadowstaff,
        # the shield) and the rest machine-backed — the staff, the hammer,
        # the three talismans, the philosopher's stone, the Moaning Diamond.
        typed = {'book-of-infinite-spells', 'deck-of-many-things',
                 'orbs-of-dragonkind', 'saints-mace', 'shadowstaff',
                 'shield-of-the-sun', 'staff-of-the-magi',
                 'hammer-of-thunderbolts', 'talisman-of-pure-good',
                 'talisman-of-ultimate-evil', 'talisman-of-reluctant-wishes',
                 'philosophers-stone', 'moaning-diamond'}
        for key in minted:
            item = ITEMS[ARTIFACTS[key]['itemId']]
            self.assertEqual((item['family'], item['artifactId'], item['resolution']),
                             ('artifact', key,
                              'supported-workflow' if key in typed
                              else 'reference-only'), key)

    def test_the_two_cross_referenced_machines(self):
        sphere = ARTIFACTS['sphere-of-annihilation']
        self.assertEqual((sphere['itemId'], sphere['resolution'], sphere['profile']['machine']),
                         ('magic:cursed:sphere-of-annihilation', 'supported-workflow',
                          'tools/sphere_annihilation.py'))
        self.assertIn('deity', sphere['profile']['geometry']['restoration'])
        talisman = ARTIFACTS['talisman-of-the-sphere']
        self.assertEqual(talisman['itemId'], 'magic:wondrous:talisman-of-the-sphere')
        self.assertEqual(talisman['resolution'], 'supported-workflow')
        self.assertIn('sphereControlProfile',
                      ITEMS['magic:wondrous:talisman-of-the-sphere'])
        self.assertEqual(talisman['profile']['sphereControl']['canBeSuppressedOrCancelled'], True)


class MinorArtifactTest(unittest.TestCase):
    """The ten minor artifacts' profiles carry the prose mechanics."""

    def test_the_book_of_infinite_spells(self):
        profile = ARTIFACTS['book-of-infinite-spells']['profile']
        self.assertEqual(profile['pages']['dice'], '1d8+22')
        self.assertEqual((profile['pages']['pageNature']['rollArcaneThrough'],
                          profile['pages']['pageNature']['otherwise']), (50, 'divine'))
        self.assertEqual((profile['use']['castsPerDay'],
                          profile['use']['castsPerDayIfOnClassSpellList']), (1, 4))
        self.assertTrue(profile['use']['cannotBeCopiedIntoASpellbook'])
        self.assertEqual([row['percent'] for row in profile['pageTurnChanceByCondition']],
                         [10, 20, 25, 30])

    def test_the_deck_of_many_things(self):
        profile = ARTIFACTS['deck-of-many-things']['profile']
        cards = profile['cardsById']
        self.assertEqual(len(cards), 22)
        self.assertTrue(cards['Fool']['discardedWhenDrawn'] and
                        cards['Jester']['discardedWhenDrawn'])
        self.assertFalse(cards['Balance']['discardedWhenDrawn'])
        self.assertEqual(cards['Moon']['summary'], 'You are granted 1d4 wishes.')
        self.assertIn('dread wraith', profile['effectsByCardId']['Skull']['text'])
        self.assertIn('A wish or a miracle does not bring the character back',
                      profile['effectsByCardId']['The Void']['text'])
        self.assertTrue(profile['draw']['announceCountBeforeDrawing'])
        self.assertEqual(profile['deckSize'], 22)

    def test_the_hammer_of_thunderbolts(self):
        profile = ARTIFACTS['hammer-of-thunderbolts']['profile']
        self.assertEqual((profile['weapon']['base'], profile['weapon']['damageOnAnyHit'],
                          profile['weapon']['rangeIncrementFt']),
                         ('+3 Large returning warhammer', '4d6', 30))
        full = profile['fullEffect']
        self.assertEqual(full['totalEnhancementBonus'], 5)
        self.assertEqual((full['giantHit']['save'], full['giantHit']['dc']), ('Fortitude', 20))
        self.assertEqual((profile['hurled']['thunderclapStuns']['radiusFt'],
                          profile['hurled']['thunderclapStuns']['dc']), (90, 15))

    def test_the_philosophers_stone(self):
        profile = ARTIFACTS['philosophers-stone']['profile']
        self.assertEqual((profile['open']['breakDc'], profile['open']['ironToSilverPounds'],
                          profile['open']['leadToGoldPounds'], profile['open']['potencyWindowHours']),
                         (20, 5000, 1000, 24))
        self.assertIn('true resurrection', profile['oilOfLife']['actsAs'])

    def test_the_staff_of_the_magi(self):
        profile = ARTIFACTS['staff-of-the-magi']['profile']
        self.assertEqual(profile['spellResistance'], 23)
        costs = profile['powersByChargeCost']
        self.assertEqual([len(costs['0']), len(costs['1']), len(costs['2'])], [6, 10, 3])
        self.assertIn('Enlarge person (Fortitude DC 15 negates)',
                      [entry['power'] for entry in costs['0']])
        self.assertIn('Pyrotechnics (Will or Fortitude DC 16 negates)',
                      [entry['power'] for entry in costs['1']])
        self.assertIn('Telekinesis (400 lb. maximum weight; Will DC 19 negates)',
                      [entry['power'] for entry in costs['2']])
        self.assertEqual((profile['absorption']['chargeLimit'],
                          profile['absorption']['wielderNotToldSpellLevelsAbsorbed']), (50, True))
        strike = profile['retributiveStrike']
        self.assertEqual([band['multiplier'] for band in strike['damageByDistance']],
                         [8, 6, 4])
        self.assertEqual(strike['save'], dict(kind='Reflex', dc=17, reduces='half'))
        self.assertEqual(strike['breaker']['percentOtherPlane'], 50)

    def test_the_good_and_evil_talismans_mirror(self):
        good = ARTIFACTS['talisman-of-pure-good']['profile']
        evil = ARTIFACTS['talisman-of-ultimate-evil']['profile']
        for profile, victim in ((good, 'an evil (LE, NE, CE) divine spellcaster up to 100 feet away'),
                                (evil, 'a good (LG, NG, CG) divine spellcaster up to 100 feet away')):
            self.assertEqual((profile['attack']['target'], profile['attack']['charges'],
                              profile['attack']['victimsSave']['dc']), (victim, 6, 19))
        self.assertEqual(good['touchByOtherDivineSpellcasters']['evil'], '8d6 points of damage')
        self.assertEqual(evil['touchByOtherDivineSpellcasters']['good'], '8d6 points of damage')

    def test_the_talisman_of_reluctant_wishes(self):
        profile = ARTIFACTS['talisman-of-reluctant-wishes']['profile']
        self.assertEqual((profile['touch']['check']['kind'], profile['touch']['check']['dc']),
                         ('Charisma', 15))
        self.assertEqual(profile['failedCheck']['actsAs'], 'a stone of weight (the loadstone)')
        self.assertIn('magic:cursed:stone-of-weight-loadstone', profile['relatedItems'])
        self.assertIn('magic:wondrous:stone-of-controlling-earth-elementals',
                      profile['masqueradesAs']['itemId'])
        self.assertEqual((profile['natural20']['trapWarning']['withinFt'],
                          profile['expiration']['leavesBehind']), (20, 'a 10,000 gp diamond'))


class MajorArtifactTest(unittest.TestCase):
    """The five major artifacts."""

    def test_the_moaning_diamond(self):
        profile = ARTIFACTS['moaning-diamond']['profile']
        self.assertEqual((profile['stoneShape']['timesPerDay'],
                          profile['stoneShape']['affects']), (3, '5,000 cubic feet of earth and stone'))
        self.assertTrue(profile['summon']['maximumHitPoints'])
        self.assertEqual(profile['summon']['refractoryHoursAfterSlain'], 24)
        self.assertTrue(profile['summon']['callerAdjudicatedCreature'])

    def test_the_orbs_of_dragonkind(self):
        profile = ARTIFACTS['orbs-of-dragonkind']['profile']
        powers = profile['individualPowers']['byOrb']
        self.assertEqual(len(powers), 10)
        self.assertEqual((profile['dominate']['withinFt'], profile['dominate']['save']['dc']),
                         (500, 25))
        self.assertIn('REPLACE', profile['bestowal']['acAndSaveBonuses'])
        self.assertEqual(powers['black']['text'], 'Fly (Will DC 17 negates).')
        self.assertEqual(powers['silver']['text'], 'Cure critical wounds (Will DC 18 half ).')
        gold = profile['individualPowers']['goldOrb']
        self.assertTrue(gold['individualPowerOncePerDay'])
        self.assertEqual(gold['dominateOtherPossessors']['save']['dc'], 23)

    def test_the_saints_mace(self):
        profile = ARTIFACTS['saints-mace']['profile']
        self.assertEqual((profile['weapon']['enhancementBonus'],
                          profile['weapon']['specialAbilities']),
                         (5, ['holy', 'axiomatic', 'disruption']))
        self.assertEqual((profile['searingLight']['atWill'],
                          profile['searingLight']['casterLevel']), (True, 20))

    def test_the_shadowstaff(self):
        profile = ARTIFACTS['shadowstaff']['profile']
        wielder = profile['wielder']['shadowyAndIncorporeal']
        self.assertEqual((wielder['acBonus'], wielder['reflexSaveBonus']), (4, 4))
        self.assertEqual(profile['wielder']['penalty']['amount'], -2)
        powers = profile['powers']
        self.assertIn('2d4 shadows', powers['Summon Shadows']['text'])
        self.assertIn('nightcrawler nightshade', powers['Summon Nightshade']['text'])
        self.assertIn('10d6 points of cold damage', powers['Shadow Bolt']['text'])

    def test_the_shield_of_the_sun(self):
        profile = ARTIFACTS['shield-of-the-sun']['profile']
        self.assertEqual((profile['shield']['base'],
                          profile['resistances']['spellResistance']), ('+5 large shield', 15))
        self.assertEqual(profile['resistances']['energyAbsorption']['firstPoints'], 10)
        self.assertTrue(profile['yearlyQuest']['noSavingThrow'])
        misaligned = profile['misalignedWielder']
        self.assertEqual((misaligned['gainsFourNegativeLevels'],
                          sorted(misaligned['alignments'])), (True,
                                                              ['CE', 'CG', 'CN', 'LE', 'NE']))


class GuardsTest(unittest.TestCase):
    """The guards are verbatim; the aura lines parse from the source."""

    def test_the_profiles_rebuild_from_the_source(self):
        records = build_artifacts(lambda file: source_lines(),
                                  lambda file, **anchor: {'file': file, **anchor})
        self.assertEqual(json.loads(json.dumps(records)), DMG)

    def test_the_aura_lines(self):
        self.assertEqual(ARTIFACTS['hammer-of-thunderbolts']['aura'],
                         dict(strength='strong', schools=['evocation', 'necromancy',
                                                           'transmutation'],
                              casterLevel=20, weightLb=15,
                              source=ARTIFACTS['hammer-of-thunderbolts']['aura']['source']))
        self.assertEqual(ARTIFACTS['talisman-of-pure-good']['aura']['schools'],
                         ['evocation [good]'])
        for major in ('moaning-diamond', 'orbs-of-dragonkind', 'saints-mace',
                      'shadowstaff', 'shield-of-the-sun'):
            self.assertIsNone(ARTIFACTS[major]['aura'], major)


if __name__ == '__main__':
    unittest.main()
