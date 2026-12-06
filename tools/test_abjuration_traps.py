"""The Abjuration trap-and-glyph slice — 5 spells against SPELLBOOK.txt
prose.

The placed-and-triggered wards: explosive runes (the 6d6 force detonation
with the no-save adjacent reader and the failed-removal trigger), fire
trap (the open-object trigger with the attunement password and knock
non-bypass), the glyph-of-warding pair on the shared _glyph_common helper
(password, physical, type, and alignment triggers; the class/HD/level
prohibition; blast vs spell glyph versions with the greater overrides),
and guards-and-wards (the five fixed effects, the pick-one-of-five menu,
the per-effect dispel rule vs the disjunction wipe). Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class ExplosiveRunesTest(unittest.TestCase):
    """The reading-triggered rune trap."""

    def test_explosive_runes(self):
        row = EFFECTS['explosive-runes'][0]
        self.assertEqual(row['operation'], 'rune-trap')
        self.assertTrue(row['tracedUpon']['aBookMapScrollOrSimilarObject']
                        ['bearingWrittenInformation'])
        self.assertEqual(row['damage'], dict(dice='6d6', type='force'))
        self.assertTrue(row['readerNextToTheRunes']['takes']
                        ['noSavingThrow'])
        self.assertTrue(row['otherCreaturesWithin10Ft']['entitledTo']
                        ['aReflex']['save']['forHalfDamage'])
        self.assertTrue(row['writtenObjectTakes']['fullDamage'])
        self.assertTrue(row['exemptReaders']['you'])
        removal = row['removal']
        self.assertTrue(removal['youCan']['removeWheneverDesired'])
        self.assertEqual(removal['anotherCreature']['via'],
                         ['a successful dispel magic spell', 'an erase spell'])
        self.assertTrue(removal['anotherCreature']['failedAttemptTriggers']
                        ['theExplosion'])
        self.assertEqual(row['magicTrapNote']['dc'], '28 (25 + spell level)')
        self.assertIn('no more than 10 lb.', row['targetRange'])
        self.assertEqual(row['duration'], dict(kind='permanent',
                                               dismissible=True))


class FireTrapTest(unittest.TestCase):
    """The open-object fire ward."""

    def test_fire_trap(self):
        row = EFFECTS['fire-trap'][0]
        self.assertEqual(row['operation'], 'object-trap')
        self.assertTrue(row['wards']['anyObject']['thatCanBe']
                        ['openedAndClosed'])
        self.assertTrue(row['fieryExplosion']['when']
                        ['someoneOtherThanYou']['opens']['theObject'])
        self.assertEqual(row['damage']['dice'],
                         '1d4 + 1 point per caster level')
        self.assertEqual((row['damage']['maximum'], row['damage']['type']),
                         ('+20', 'fire'))
        self.assertTrue(row['protectedItem']['notHarmedBy']['theExplosion'])
        self.assertTrue(row['noSecondClosureOrWardingSpell']['onTheItem'])
        self.assertTrue(row['knockDoesNotBypass'])
        self.assertTrue(row['unsuccessfulDispelMagic']['doesNotDetonate'])
        self.assertTrue(row['underwater']['dealsHalfDamage'])
        self.assertEqual(row['magicTrapNote']['dc'],
                         '25 + spell level (DC 27 druid, DC 29 arcane)')
        self.assertIn('gold dust', row['material'])
        self.assertIn('25 gp', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent',
                                               dismissible=True))


class GlyphWardingTest(unittest.TestCase):
    """The glyph pair on one helper."""

    def test_the_shared_machinery(self):
        for row in (EFFECTS['glyph-of-warding'][0],
                    EFFECTS['glyph-of-warding-greater'][0]):
            self.assertEqual(row['operation'], 'glyph-ward')
            self.assertTrue(row['inscription']['harms']['thoseWho']
                            ['enterPassOrOpen']['theWardedAreaOrObject'])
            triggers = row['triggerConditions']
            self.assertTrue(triggers['password']['youSet']
                            ['whenCastingTheSpell'])
            self.assertEqual(triggers['alternativelyOrInAddition']
                             ['physicalCharacteristics'],
                             ['height', 'weight'])
            self.assertTrue(triggers['alternativelyOrInAddition']
                            ['creatureTypeSubtypeOrKind'])
            self.assertEqual(triggers['alternativelyOrInAddition']
                             ['alignment'],
                             ['good', 'evil', 'law', 'chaos'])
            self.assertTrue(row['cannotBeSetAccordingTo']
                            ['byClassHitDiceOrLevel'])
            self.assertTrue(row['respondToInvisibleCreatures']['normally'])
            self.assertTrue(row['notTriggeredBy']['thoseWhoTravelPast']
                            ['ethereally'])
            self.assertTrue(row['multipleGlyphs']['cannotBeCastOn']
                            ['theSameArea'])
            self.assertTrue(row['glyphInteraction']['dispellable'])
            self.assertFalse(row['glyphInteraction']['canBeFooledBy']
                             ['nonmagicalDisguises'])
            self.assertTrue(row['identification']['readMagic']
                            ['dc13SpellcraftCheck'])
            self.assertEqual(row['magicTrapNote']['dc'],
                             '28 (25 + spell level)')
            blast = row['blastGlyph']['damage']
            self.assertEqual(blast['dice'], '1d8 per two caster levels')
            self.assertEqual(blast['type'],
                             ['acid', 'cold', 'fire', 'electricity',
                              'sonic'])
            self.assertTrue(row['blastGlyph']['spellResistanceApplies'])
            stores = row['spellGlyph']['stores']['anyHarmfulSpell']
            self.assertEqual(stores['youKnow']['ofLevelOrLower'],
                             3 if row is EFFECTS['glyph-of-warding'][0] else 6)
            self.assertIn('powdered diamond', row['material'])

    def test_the_greater_overrides(self):
        plain = EFFECTS['glyph-of-warding'][0]
        greater = EFFECTS['glyph-of-warding-greater'][0]
        self.assertEqual(plain['blastGlyph']['damage']['maximum'], '5d8')
        self.assertEqual(greater['blastGlyph']['damage']['maximum'], '10d8')
        self.assertIn('200 gp', plain['material'])
        self.assertIn('400 gp', greater['material'])

    def test_spell_glyph_targeting(self):
        targeting = EFFECTS['glyph-of-warding'][0]['spellGlyph']['targeting']
        self.assertTrue(targeting['aTargetSpell']['targets']['theIntruder'])
        self.assertTrue(targeting['anAreaOrAmorphousEffect']['centeredOn']
                        ['theIntruder'])
        self.assertTrue(targeting['summonedCreatures']
                        ['appearAsCloseAsPossible']['andAttack'])


class GuardsAndWardsTest(unittest.TestCase):
    """The stronghold ward."""

    def test_the_ward_frame(self):
        row = EFFECTS['guards-and-wards'][0]
        self.assertEqual(row['operation'], 'guards-and-wards')
        ward = row['ward']
        self.assertEqual(ward['protects'],
                         '200 square feet per caster level')
        self.assertEqual(ward['height'], 'up to 20 feet')
        self.assertTrue(ward['shaped']['asYouDesire'])
        self.assertTrue(row['severalStories']['byDividing']
                        ['theAreaAmongThem'])
        self.assertTrue(row['youMustBe']['somewhereWithin']
                        ['theAreaToBeWarded'])
        self.assertEqual(row['duration'], dict(unit='hour',
                                               perCasterLevel=2,
                                               dismissible=True))

    def test_the_five_fixed_effects(self):
        row = EFFECTS['guards-and-wards'][0]
        fog = row['fog']
        self.assertTrue(fog['fills']['allCorridors'])
        self.assertTrue(fog['obscures']['includingDarkvision'])
        self.assertEqual(fog['obscures']['beyondFt'], 5)
        self.assertEqual((fog['within5Ft']['concealment'],
                          fog['farther']['totalConcealment']),
                         ('20% miss chance', '50% miss chance'))
        self.assertTrue(row['arcaneLocks']['allDoors']
                        ['inTheWardedArea']['areArcaneLocked'])
        webs = row['webs']
        self.assertEqual(webs['regrowIn'], '10 minutes')
        self.assertTrue(webs['identicalWith']['theWebSpell'])
        self.assertTrue(row['confusion']['fiftyPercentProbable']
                        ['intrudersBelieve']['theyAreGoing']
                        ['oppositeDirection'])
        self.assertTrue(row['confusion']['enchantmentMindAffecting'])
        self.assertTrue(row['lostDoors']['oneDoorPerCasterLevel']
                        ['coveredBy']['aSilentImage']['appearAsIf']
                        ['aPlainWall'])
        self.assertEqual(row['lostDoors']['save'],
                         'will disbelief (if interacted with)')

    def test_the_pick_one_of_five_menu(self):
        menu = EFFECTS['guards-and-wards'][0]['youPlaceYourChoiceOf'][
            'oneOfTheFollowingFive']
        self.assertEqual(len(menu), 5)
        effects = [m['effect'] for m in menu]
        self.assertIn('dancing lights in four corridors', effects)
        self.assertIn('a magic mouth in two places', effects)
        self.assertIn('a stinking cloud in two places', effects)
        self.assertIn('a gust of wind in one corridor or room', effects)
        self.assertIn('a suggestion in one place', effects)
        stinking = menu[2]
        self.assertEqual(stinking['vaporsReturnWithin'],
                         '10 minutes if dispersed by wind')

    def test_the_dispel_and_disjunction_rules(self):
        row = EFFECTS['guards-and-wards'][0]
        self.assertTrue(row['dispelMagic']['onASpecificEffect']
                        ['ifSuccessful']['removes']['onlyThatEffect'])
        self.assertTrue(row['magesDisjunction']['aSuccessful']['destroys']
                        ['theEntireGuardsAndWardsEffect'])
        self.assertIn('silver rod', row['focus'])
        self.assertIn('brimstone', row['material'])


class AbjurationSliceAccountingTest(unittest.TestCase):
    """5 more Abjuration spells typed; closed schools stay closed."""

    def test_the_trap_family_is_typed(self):
        for sid in ('explosive-runes', 'fire-trap', 'glyph-of-warding',
                    'glyph-of-warding-greater', 'guards-and-wards'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
