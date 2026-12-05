"""The Abjuration dispel-and-repulsion slice — 8 spells against
SPELLBOOK.txt prose.

The dispel family on the shared _dispel_common helper (three modes, the
+10 vs +20 dispel check, the remove-curse clause on greater), the two
hedge-barrier shells with the collapse-on-forcing rule, repel metal or
stone's wave line (mirroring repel wood), the vermin barrier's
hit-dice gate and 2d6 crossing damage, repulsion's approach-prevention
field, and Mordenkainen's disjunction with the antimagic-field and
artifact riders. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class DispelFamilyTest(unittest.TestCase):
    """Dispel magic and greater dispel magic share one helper."""

    def test_the_shared_machinery(self):
        for sid, maximum in (('dispel-magic', '+10'),
                             ('dispel-magic-greater', '+20')):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'dispel')
            self.assertEqual(row['threeModes'],
                             ['targeted dispel', 'area dispel',
                              'counterspell'])
            check = row['targetedDispel']['dispelCheck']
            self.assertEqual((check['formula'], check['maximum']),
                             ('1d20 + your caster level', maximum))
            self.assertEqual(check['againstDc'],
                             "11 + the spell's caster level")
            self.assertEqual(row['targetedDispel']['magicItem']
                             ['suppressed']['forRounds'], '1d4')
            self.assertTrue(row['targetedDispel']['artifactsAndDeities']
                            ['unaffectedByMortalMagic'])
            self.assertTrue(row['targetedDispel']['spellsYouCastYourself']
                            ['dispelCheckSucceedsAutomatically'])
            self.assertEqual(row['areaDispel']['radiusFt'], 20)
            self.assertTrue(row['areaDispel']['againstCreatures']
                            ['magicItemsNotAffected'])
            self.assertTrue(row['counterspell']['targets']['aSpellcaster'])
            self.assertTrue(row['instantaneousDurations']
                            ['cantBeDispelMagicTargets']
                            ['theEffectIsAlreadyOver'])
            self.assertIsNone(row['duration'])

    def test_greater_adds_the_remove_curse_clause(self):
        plain = EFFECTS['dispel-magic'][0]
        greater = EFFECTS['dispel-magic-greater'][0]
        self.assertNotIn('greater', plain)
        self.assertTrue(greater['greater']['canAlsoDispel']
                        ['anyEffectThatRemoveCurseCanRemove'])


class HedgeBarrierTest(unittest.TestCase):
    """Antilife shell and antiplant shell."""

    def test_antilife_shell(self):
        row = EFFECTS['antilife-shell'][0]
        self.assertEqual(row['operation'], 'hedge-barrier')
        self.assertTrue(row['mobileHemisphericalField']
                        ['preventsTheEntranceOf']['mostTypesOf']
                        ['livingCreatures'])
        self.assertEqual(row['hedgesOut'],
                         ['animals', 'aberrations', 'dragons', 'fey',
                          'giants', 'humanoids', 'magical beasts',
                          'monstrous humanoids', 'oozes', 'plants',
                          'vermin'])
        for not_out in ('constructs', 'elementals', 'outsiders', 'undead'):
            self.assertTrue(row['doesNotHedgeOut'][not_out])
        self.assertTrue(row['usableOnlyDefensively']['notAggressively'])
        self.assertTrue(row['forcingTheBarrierAgainstCreaturesItKeepsAtBay']
                        ['collapses']['theBarrier'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_antiplant_shell(self):
        row = EFFECTS['antiplant-shell'][0]
        self.assertEqual(row['operation'], 'hedge-barrier')
        keeps = row['invisibleMobileBarrier']['keepsAllCreaturesWithin']
        self.assertEqual(keeps['theShell']['protectedFrom']['attacksBy']
                         ['of'],
                         ['plant creatures', 'animated plants'])
        self.assertTrue(row['forcingTheBarrierAgainstCreaturesItKeepsAtBay']
                        ['strainsAndCollapses']['theField'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))


class RepelFamilyTest(unittest.TestCase):
    """Repel metal or stone, repel vermin, and repulsion."""

    def test_repel_metal_or_stone(self):
        row = EFFECTS['repel-metal-or-stone'][0]
        self.assertEqual(row['operation'], 'repel-metal-or-stone')
        self.assertTrue(row['wavesOfInvisibleIntangibleEnergy']
                        ['rollForthFromYou'])
        self.assertEqual(row['fixed']['largerThan3InchesDiameterNotAffected'],
                         True)
        self.assertTrue(row['fixed']['threeInchesOrSmaller']['bendOrBreak'])
        self.assertTrue(row['looseObjects']['weighingMoreThan500Pounds']
                        ['notAffected'])
        self.assertEqual(row['everythingElseMovesBack']['including'],
                         ['animated objects', 'small boulders',
                          'creatures in metal armor'])
        self.assertEqual(row['repelledRate'], '40 feet per round')
        self.assertTrue(row['objectsSuchAsMetalArmorAndSwords']['pushedBack']
                        ['draggingTheirBearersWithThem'])
        self.assertTrue(row['evenMagicItemsWithMetalComponents']
                        ['areRepelled'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_repel_vermin(self):
        row = EFFECTS['repel-vermin'][0]
        self.assertEqual(row['operation'], 'vermin-barrier')
        self.assertTrue(row['invisibleBarrier']['holdsBack']['vermin'])
        self.assertTrue(row['verminWithHitDiceLessThan']['oneThirdOf']
                        ['yourLevel']['cannotPenetrate']['theBarrier'])
        self.assertTrue(row['verminWithHitDiceOfOneThirdYourLevelOrMore']
                        ['mayPenetrate']['on']['aWill']['save']['success'])
        self.assertEqual(row['crossingTheBarrierDeals']['damage'],
                         '2d6 points')
        self.assertTrue(row['pressingAgainstTheBarrier']['causesPain']
                        ['deters']['mostVermin'])
        self.assertIn('none or will negates', row['savingThrowSeeTextNote'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_repulsion(self):
        row = EFFECTS['repulsion'][0]
        self.assertEqual(row['operation'], 'approach-prevention')
        size = row['invisibleMobileField']['size']
        self.assertTrue(size['youDecide']['atTheTimeOfCasting'])
        self.assertEqual(size['upTo'],
                         '10-ft. radius per level, centered on you')
        self.assertTrue(row['onFail']['becomes']['unableToMoveTowardYou']
                        ['forTheDuration'])
        actions = row['repelledCreatures']['actionsNotOtherwiseRestricted']
        self.assertTrue(actions['canFight']['otherCreatures'])
        self.assertTrue(actions['canCast']['spells'])
        self.assertTrue(actions['canAttackYouWith']['rangedWeapons'])
        self.assertTrue(row['ifYouMoveCloser']['nothingHappens']
                        ['theCreatureIsNotForcedBack'])
        self.assertTrue(row['movingAwayThenTurningBack']
                        ['cannotMoveAnyCloser']['ifStillWithin']
                        ['theSpellsArea'])
        self.assertIn('canine statuettes', row['arcaneFocus'])
        self.assertIn('50 gp', row['arcaneFocus'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1,
                                               dismissible=True))


class DisjunctionTest(unittest.TestCase):
    """Mordenkainen's disjunction."""

    def test_disjunction(self):
        row = EFFECTS['mordenkainens-disjunction'][0]
        self.assertEqual(row['operation'], 'disjunction')
        disjoined = row['disjoined']
        self.assertTrue(disjoined['allMagicalEffectsAndMagicItemsWithin']
                        ['theRadius'])
        self.assertTrue(disjoined['exceptFor']['thoseYou']['carryOrTouch'])
        spells = row['spellsAndSpellLikeEffects']
        self.assertTrue(spells['separatedInto']['individualComponents'])
        self.assertTrue(spells['ending']['asADispelMagicSpellDoes'])
        items = row['eachPermanentMagicItem']
        self.assertTrue(items['must']['make']['aWill']['save'])
        self.assertTrue(items['onFail']['turnedInto']['aNormalItem'])
        self.assertTrue(items['inACreaturesPossessionUses']
                        ['itsOwnWillSaveBonusOrItsPossessors']
                        ['whicheverIsHigher'])
        amf = row['antimagicField']
        self.assertEqual(amf['youHave']['aChancePerCasterLevel'],
                         '1% of destroying')
        self.assertTrue(amf['ifItSurvives']['noItemsWithin']['areDisjoined'])
        artifacts = row['artifacts']
        self.assertTrue(artifacts['subjectToDisjunction'])
        self.assertEqual(artifacts['chancePerCasterLevel'],
                         '1% of actually affecting such powerful items')
        self.assertTrue(artifacts['ifDestroyedYouMustMake']['aDc25WillSave'])
        self.assertTrue(artifacts['onFail']['permanentlyLose']
                        ['allSpellcastingAbilities'])
        self.assertEqual(artifacts['onFail']['cannotBeRecoveredBy']
                         ['notEven'], ['miracle', 'wish'])
        self.assertEqual(row['destroyingArtifactsNote']['likelihood'],
                         '95%')
        self.assertEqual(row['duration'], None)
        self.assertTrue(row['saveAppliesToObjects'])
        self.assertFalse(row['spellResistance'])


class AbjurationSliceAccountingTest(unittest.TestCase):
    """8 more Abjuration spells typed; closed schools stay closed."""

    def test_the_dispel_and_repulsion_spells_are_typed(self):
        for sid in ('antilife-shell', 'antiplant-shell', 'dispel-magic',
                    'dispel-magic-greater', 'repel-metal-or-stone',
                    'repel-vermin', 'repulsion',
                    'mordenkainens-disjunction'):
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
