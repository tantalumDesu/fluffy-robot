"""The Abjuration liberty-and-prison slice — 5 spells against
SPELLBOOK.txt prose.

The liberation pair (freedom's thirteen-item restriction list with the
name-and-background rule, freedom of movement's grapple automation and
underwater weapon clause), the lesser globe's level-gated spell
exclusion with the targeted-vs-area dispel rule, imprisonment's
entombment with the divination and wish/miracle carve-outs, and spell
turning's secretly rolled 1d4+6 pool with the resonating-field d100
table. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class FreedomTest(unittest.TestCase):
    """The instantaneous liberator."""

    def test_freedom(self):
        row = EFFECTS['freedom'][0]
        self.assertEqual(row['operation'], 'movement-liberation')
        freed = row['freedFrom']['spellsAndEffectsThatRestrict']
        self.assertTrue(freed['movement'])
        self.assertEqual(freed['including'],
                         ['binding', 'entangle', 'grappling', 'imprisonment',
                          'maze', 'paralysis', 'petrification', 'pinning',
                          'sleep', 'slow', 'stunning', 'temporal stasis',
                          'web'])
        rule = row['freeingFromImprisonmentOrMaze']
        self.assertTrue(rule['youMustKnow']['itsNameAndBackground'])
        self.assertTrue(rule['youMustCast']['atTheSpotWhere']
                        ['itWasEntombedOrBanished']['intoTheMaze'])
        self.assertEqual(row['duration'], None)
        self.assertTrue(row['harmless'])


class FreedomOfMovementTest(unittest.TestCase):
    """The standing movement ward."""

    def test_freedom_of_movement(self):
        row = EFFECTS['freedom-of-movement'][0]
        self.assertEqual(row['operation'], 'movement-freedom')
        enables = row['enables']['youOrACreatureYouTouch']
        self.assertTrue(enables['toMoveAndAttackNormally'])
        self.assertEqual(enables['evenUnder']['magicThatImpedesMovement']
                         ['suchAs'],
                         ['paralysis', 'solid fog', 'slow', 'web'])
        auto = row['automaticallySucceeds']
        self.assertTrue(auto['grappleChecks']['toResist']
                        ['aGrappleAttempt'])
        self.assertEqual(auto['escaping']['via'],
                         ['grapple checks', 'escape artist checks'])
        underwater = row['underwater']
        self.assertTrue(underwater['moveAndAttackNormally'])
        self.assertEqual(underwater['evenWith']['slashingWeapons'],
                         ['axes', 'swords'])
        self.assertTrue(underwater['evenWith']['provided']['theWeapon']
                        ['wieldedInTheHand'])
        self.assertTrue(row['doesNot']['allowWaterBreathing'])
        self.assertIn('leather thong', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))


class LesserGlobeTest(unittest.TestCase):
    """The level-gated spell exclusion sphere."""

    def test_globe_of_invulnerability_lesser(self):
        row = EFFECTS['globe-of-invulnerability-lesser'][0]
        self.assertEqual(row['operation'], 'spell-globe')
        self.assertEqual(row['immobileFaintlyShimmeringSphere']['excludes']
                         ['allSpellEffects']['ofLevelOrLower'], 3)
        self.assertTrue(row['excludedSpells']['areaOrEffect']
                        ['doesNotInclude']['theGlobesArea'])
        self.assertEqual(row['excludedKinds'],
                         ['spell-like abilities',
                          'spells or spell-like effects from items'])
        self.assertTrue(row['castable']['through']['theGlobe'])
        self.assertTrue(row['castable']['outOf']['theGlobe'])
        self.assertEqual(row['notAffected']['spellsOf']['levelOrHigher'], 4)
        self.assertTrue(row['notAffected']['spellsAlreadyInEffect']
                        ['whenTheGlobeIsCast'])
        self.assertTrue(row['broughtDownBy']['aTargetedDispelMagic']['yes'])
        self.assertTrue(row['broughtDownBy']['anAreaDispelMagic']['no'])
        self.assertTrue(row['leaveAndReturn']['withoutPenalty'])
        self.assertTrue(row['effectsEntering']['suppressed'])
        self.assertTrue(row['effectsEntering']['notDispelled'])
        self.assertIn('crystal bead', row['material'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1,
                                               dismissible=True))


class ImprisonmentTest(unittest.TestCase):
    """The entombment."""

    def test_imprisonment(self):
        row = EFFECTS['imprisonment'][0]
        self.assertEqual(row['operation'], 'imprisonment')
        entombs = row['entombs']['theTouchedCreature']
        self.assertTrue(entombs['inAStateOf']['suspendedAnimation']
                        ['see']['theTemporalStasisSpell'])
        self.assertTrue(entombs['inside']['aSmallSphere']['farBeneath']
                        ['theSurfaceOfTheEarth'])
        unless = row['remainsThereUnless']['aFreedomSpell']['castAt']
        self.assertTrue(unless['theLocaleWhere']
                        ['theImprisonmentTookPlace'])
        search = row['magicalSearchBy']
        self.assertTrue(search['doesNotReveal']['theImprisonedCreature'])
        self.assertEqual(search['suchAs'],
                         ['a crystal ball', 'a locate object spell'])
        self.assertTrue(search['butDiscernLocationDoes'])
        wish = row['wishOrMiracle']
        self.assertTrue(wish['willNotFree'])
        self.assertTrue(wish['willReveal']['whereItIsEntombed'])
        self.assertEqual(row['then']['theTarget']['takes']['savePenalty'],
                         -4)
        self.assertIn('-4 penalty', row['savingThrowSeeTextNote'])
        self.assertEqual(row['duration'], None)


class SpellTurningTest(unittest.TestCase):
    """The reflection ward with the resonating-field table."""

    def test_spell_turning(self):
        row = EFFECTS['spell-turning'][0]
        self.assertEqual(row['operation'], 'spell-turning')
        self.assertTrue(row['spellsAndSpellLikeEffectsTargetedOnYou']
                        ['turnedBack']['upon']['theOriginalCaster'])
        self.assertTrue(row['turnsOnly']['spellsThatHave']['you']
                        ['asATarget'])
        self.assertEqual(row['notAffected'],
                         ['effect and area spells', 'touch-range spells'])
        levels = row['spellLevelsAffected']
        self.assertEqual((levels['formula'], levels['minimum'],
                          levels['maximum'], levels['rolledSecretly']),
                         ('1d4+6', 7, 10, True))
        partial = row['higherLevelIncomingPartiallyTurned']
        self.assertTrue(partial['subtractTheTurningLeftFrom']
                        ['theIncomingSpellLevel'])
        self.assertTrue(partial['damagingSpells']['youAndTheCasterEachTake']
                        ['aFractionOf']['theDamage'])
        self.assertTrue(partial['nondamagingSpells']['eachOfYou']
                        ['hasAProportionalChance']['toBeAffected'])
        self.assertTrue(row['resonatingField']['whenYouAndASpellcastingAttacker']
                        ['bothWarded']['bySpellTurningEffects']
                        ['inOperation'])
        ranges = [r['range'] for r in
                  row['resonatingField']['rollRandomly']['d100']]
        self.assertEqual(ranges, ['01-70', '71-80', '81-97', '98-100'])
        self.assertEqual(row['resonatingField']['rollRandomly']['d100'][3]
                         ['effect'],
                         'both of you go through a rift into another plane')
        self.assertEqual(row['arcaneMaterial'], 'a small silver mirror')
        self.assertTrue(row['saveNotStatedInSource'])
        self.assertTrue(row['spellResistanceNotStatedInSource'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))


class AbjurationSliceAccountingTest(unittest.TestCase):
    """5 more Abjuration spells typed; closed schools stay closed."""

    def test_the_liberty_spells_are_typed(self):
        for sid in ('freedom', 'freedom-of-movement',
                    'globe-of-invulnerability-lesser', 'imprisonment',
                    'spell-turning'):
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
