"""The Transmutation stone/earth/metal family — 14 spells against
SPELLBOOK.txt prose.

The terrain reshapers (soften earth and stone's mud/sand/clay triad, move
earth's glacierlike fluidity), the transmute trio with its mutual counters
and the ceiling-cave-in damage on rock to mud, the metal-bane pair sharing
the temperature-metal operation with their seven-round ladders and
point-for-point negations, the stone twin of wood shape, and the targeted
destroyers (rusting grasp's touch, repel wood's set-path wave, passwall's
ejection rules, reverse gravity's upward fall, stone to flesh's petrification
cure with the DC 15 Fortitude survival save, and awaken's 24-hour
humanlike-sentience ritual). Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class TerrainTest(unittest.TestCase):
    """Soften earth and stone, move earth."""

    def test_soften_earth_and_stone(self):
        row = EFFECTS['soften-earth-and-stone'][0]
        self.assertTrue(row['wetEarthBecomesThickMud'])
        self.assertTrue(row['dryEarthBecomesLooseSandOrDirt'])
        self.assertTrue(row['stoneBecomesSoftClay']['easilyMoldedOrChopped'])
        self.assertIn('1 to 4', row['depthFt'])
        self.assertTrue(row['cannot']['affectMagicalEnchantedDressedOrWorkedStone'])
        self.assertTrue(row['cannot']['affectEarthOrStoneCreatures'])
        mud = row['creatureInMud']
        self.assertEqual((mud['onFail']['caughtFor'],
                          mud['onFail']['unableTo']['move']), ('1d2 rounds', True))
        self.assertTrue(mud['onSuccess']['moveThroughAtHalfSpeed'])
        self.assertTrue(mud['onSuccess']['cantRunOrCharge'])
        self.assertTrue(row['looseDirt']['allCreaturesMoveAtOnlyHalfSpeed'])
        self.assertTrue(row['stoneIntoClay']['doesNotHinderMovement'])
        self.assertTrue(row['cavernCeilingsAndVerticalSurfaces']['CanBeAffected'])
        self.assertTrue(row['manufacturedStructures']
                        ['mostWellBuiltStructuresOnlyDamagedNotDestroyed'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_move_earth(self):
        row = EFFECTS['move-earth'][0]
        self.assertEqual(row['moves'], 'dirt (clay, loam, sand)')
        self.assertFalse(row['rockFormationsCanBeCollapsedOrMoved'])
        self.assertEqual((row['castingTime']['minutes'],
                          row['castingTime']['maximum']['takes']),
                         (10, '4 hours and 10 minutes'))
        self.assertTrue(row['doesNotViolentlyBreakTheSurface']
                        ['earthReactsWithGlacierlikeFluidity'])
        self.assertTrue(row['cannotBeUsedForTunneling'])
        self.assertTrue(row['generallyTooSlowToTrapOrBuryCreatures'])
        self.assertIn('moats', row['primaryUse'])
        self.assertTrue(row['noEffectOnEarthCreatures'])
        self.assertIn('iron blade', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class TransmuteTrioTest(unittest.TestCase):
    """Mud to rock, rock to mud, metal to wood."""

    def test_transmute_mud_to_rock(self):
        row = EFFECTS['transmute-mud-to-rock'][0]
        self.assertIn('quicksand of any depth', row['transforms'])
        self.assertTrue(row['creaturesInMud']['reflex']['save']['type']
                        == 'reflex' if isinstance(row['creaturesInMud']['reflex']
                                                  ['save'], dict) else False)
        self.assertTrue(row['creaturesInMud']['reflex']
                        ['toEscapeBeforeTheAreaIsHardened'])
        self.assertEqual(row['countersAndDispels'], ['transmute-rock-to-mud'])
        self.assertEqual(row['area'], 'up to two 10-ft. cubes/level (S)')
        self.assertEqual(row['material'], 'sand, lime, and water')
        self.assertEqual(row['duration'], dict(kind='permanent'))

    def test_transmute_rock_to_mud(self):
        row = EFFECTS['transmute-rock-to-mud'][0]
        self.assertIn('uncut or unworked rock', row['turns'])
        self.assertTrue(row['magicalStoneNotAffected'])
        self.assertEqual(row['mudDepthLimitFt'], 10)
        sink = row['creatureSinking']['unableToLevitateFlyOrFreeItself']
        self.assertEqual((sink['speedReducedToFt'],
                          sink['attackRollAndAcPenalty']), (5, -2))
        self.assertTrue(row['brushThrownAtop']
                        ['supportsCreaturesAbleToClimOnTop'])
        ceiling = row['castOnACavernOrTunnelCeiling']
        self.assertEqual(ceiling['mudFallsToTheFloorInAPool']['depthFt'], 5)
        cavein = ceiling['fallingMudAndCaveIn']
        self.assertEqual(cavein['damage'], '8d6 bludgeoning')
        self.assertTrue(cavein['halfOnReflex']['save']['mode'] == 'half')
        self.assertTrue(row['workedStone']['generallyImmune']
                        ['cantAffectWorkedStone'])
        self.assertIn('transmuteMudToRock', str(row['mudRemainsUntil']))
        self.assertTrue(row['evaporationTurnsTheMudToNormalDirtOverDays'])
        self.assertEqual(row['material'], 'clay and water')
        self.assertEqual(row['duration'], dict(kind='permanent'))

    def test_transmute_metal_to_wood(self):
        row = EFFECTS['transmute-metal-to-wood'][0]
        self.assertTrue(row['changesAllMetalObjectsWithinItsAreaToWood'])
        self.assertTrue(row['carriedObjectsAffected']['weapons'])
        self.assertEqual(row['magicObjects']['spellResistance'],
                         '20 + its caster level')
        self.assertTrue(row['artifactsCannotBeTransmuted'])
        self.assertEqual((row['convertedWeapons']['attackAndDamagePenalty'],
                          row['convertedWeapons']['splinterAndBreakOnNaturalRoll']),
                         (-2, [1, 2]))
        self.assertEqual((row['convertedArmor']['armorBonusReducedBy'],
                          row['convertedArmor']['losesAnotherPointWhenStruckWithNaturalRoll']),
                         (2, [19, 20]))
        self.assertIn('wish', row['restoration'])
        self.assertEqual(row['area'],
                         'all metal objects within a 40-ft.-radius burst')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class MetalPairTest(unittest.TestCase):
    """Chill metal and heat metal — the shared temperature-metal op."""

    def _shared_ladder(self, row, damage_type, negating_type):
        self.assertEqual(row['operation'], 'temperature-metal')
        self.assertEqual(row['damageType'], damage_type)
        self.assertTrue(row['saves']['magicalMetal']['allowedASave'])
        self.assertTrue(row['saves']['itemInACreaturesPossession']
                        ['usesTheCreaturesSaveBonusUnlessItsOwnIsHigher'])
        self.assertTrue(row['creatureDamage']['full']['ifItsArmorIsAffected'])
        self.assertEqual(row['creatureDamage']['minimum'], '1 or 2 points')
        temps = {'cold': ('cold', 'icy', 'freezing', 'icy', 'cold'),
                 'fire': ('warm', 'hot', 'searing', 'hot', 'warm')}[damage_type]
        ladder = row['roundLadder']
        self.assertEqual([(step['round'], step['temperature'],
                           step['damage']) for step in ladder],
                         [(1, temps[0], None),
                          (2, temps[1], '1d4'),
                          ('3–5', temps[2], '2d4'),
                          (6, temps[3], '1d4'),
                          (7, temps[4], None)])
        self.assertTrue(row[f'{negating_type}NegatesOnAPointForPointBasis']
                        ['viceVersa'])
        self.assertEqual(row['countersAndDispels'],
                         ['heat-metal' if damage_type == 'cold'
                          else 'chill-metal'])
        self.assertTrue(row['saveAppliesToObjects'])
        self.assertEqual(row['duration'], dict(unit='round', amount=7))

    def test_chill_metal(self):
        row = EFFECTS['chill-metal'][0]
        self._shared_ladder(row, 'cold', 'heat')
        underwater = row['underwater']
        self.assertTrue(underwater['dealsNoDamage'])
        self.assertTrue(underwater['iceImmediatelyForms']['moreBuoyant'])

    def test_heat_metal(self):
        row = EFFECTS['heat-metal'][0]
        self._shared_ladder(row, 'fire', 'cold')
        self.assertTrue(row['underwater']['dealsHalfDamage'])
        self.assertTrue(row['underwater']['boilsTheSurroundingWater'])


class ShapersTest(unittest.TestCase):
    """Stone shape, passwall, repel wood, reverse gravity."""

    def test_stone_shape(self):
        row = EFFECTS['stone-shape'][0]
        self.assertTrue(row['formOneExistingPieceOfStoneIntoAnyShape'])
        self.assertTrue(row['crudeCoffersDoorsAndSoForthPossible']
                        ['fineDetailIsntPossible'])
        self.assertEqual(row['chanceAnyShapeIncludingMovingPartsSimplyDoesntWork'],
                         '30%')
        self.assertIn('up to 10 cu. ft. + 1 cu. ft./level', row['targetRange'])
        self.assertIn('soft clay', row['material'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_passwall(self):
        row = EFFECTS['passwall'][0]
        self.assertEqual(row['passageThrough'], ['wooden', 'plaster',
                                                 'stone walls'])
        self.assertEqual(row['notThrough'], ['metal or other harder materials'])
        self.assertEqual((row['depth']['baseFt'],
                          row['depth']['plusPerThreeLevelsAbove9thFt'],
                          row['depth']['maximumFt']), (10, 5, 25))
        self.assertTrue(row['thickerThanThePassage']['aNicheOrShortTunnelOnly'])
        ejection = row['whenItEnds']['creaturesEjected']
        self.assertEqual(ejection['naturalExpiry'], 'out the nearest exit')
        self.assertIn('far exit', ejection['dispelledOrDismissed'])
        self.assertIn('sesame seeds', row['material'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1,
                                               dismissible=True))

    def test_repel_wood(self):
        row = EFFECTS['repel-wood'][0]
        self.assertTrue(row['wavesPushAllWoodenObjectsInThePathAwayFromYou'])
        fixed = row['fixed']
        self.assertTrue(fixed['largerThan3InchesDiameterNotAffected'])
        self.assertTrue(fixed['threeInchesOrSmaller']['splinterAndBreak'])
        self.assertTrue(row['looseObjectsAreAffected'])
        self.assertEqual(row['repelledRate'], '40 feet per round')
        dragged = row['dragged']
        self.assertEqual((dragged['shieldCanBeLoosed']['action'],
                          dragged['shieldCanBeLoosed']['drop']),
                         ('move action', 'free action'))
        self.assertTrue(row['plantedSpearSplinters'])
        self.assertTrue(row['evenMagicItemsWithWoodenSectionsAreRepelled']
                        ['antimagicFieldBlocksTheEffects'])
        self.assertTrue(row['pathSetAtCasting']
                        ['youMayThenDoOtherThingsOrGoElsewhere'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1,
                                               dismissible=True))

    def test_reverse_gravity(self):
        row = EFFECTS['reverse-gravity'][0]
        self.assertTrue(row['reversesGravityInAnArea'])
        self.assertTrue(row['allUnattachedObjectsAndCreatures']['fallUpward'])
        self.assertEqual(row['allUnattachedObjectsAndCreatures']['reachTheTopIn'],
                         '1 round')
        self.assertTrue(row['reachingTheTopWithoutStriking']
                        ['remainsThereOscillatingSlightlyUntilTheSpellEnds'])
        self.assertTrue(row['atTheEndOfTheDuration']['fallDownward'])
        self.assertEqual(row['reflex']['save']['type'], 'reflex')
        self.assertTrue(row['reflex']['requiresSomethingToHoldOnto'])
        self.assertTrue(row['creaturesWhoCanFlyOrLevitate']
                        ['keepThemselvesFromFalling'])
        self.assertIn('lodestone', row['material'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))


class TargetedDestroyersTest(unittest.TestCase):
    """Rusting grasp, stone to flesh, awaken."""

    def test_rusting_grasp(self):
        row = EFFECTS['rusting-grasp'][0]
        self.assertTrue(row['touchDestroys']['anyIronOrIronAlloyItem'])
        self.assertTrue(row['touchDestroys']['becomesRustedPittedAndWorthless'])
        self.assertTrue(row['oversizedItems']
                        ['aThreeFtRadiusVolumeOfTheMetalIsRusted'])
        self.assertTrue(row['magicItemsMadeOfMetalAreImmune'])
        combat = row['inCombat']
        self.assertTrue(combat['viaASuccessfulMeleeTouchAttack'])
        self.assertIn('1d6 points of Armor Class', combat['destroys'])
        weapons = row['opponentsWeapons']
        self.assertTrue(weapons['provokesAnAttackOfOpportunity'])
        self.assertTrue(weapons['youMustTouchTheWeaponNotTheOtherWayAround'])
        self.assertEqual(row['ferrousCreature']['damage'],
                         '3d6 +1 per caster level (maximum +15)')
        self.assertIn('1 round per level', row['durationSeeTextNote'])
        self.assertIn('ferrous creature', row['targetRange'])
        self.assertIsNone(row['duration'])

    def test_stone_to_flesh(self):
        row = EFFECTS['stone-to-flesh'][0]
        self.assertTrue(row['restores']['aPetrifiedCreatureToItsNormalState'])
        self.assertTrue(row['restores']['anyPetrifiedCreatureRegardlessOfSize'])
        self.assertEqual(row['survival']['save']['dc'], 15)
        self.assertEqual(row['survival']['save']['type'], 'fortitude')
        convert = row['alsoConverts']
        self.assertTrue(convert['fleshIsInertAndLackingLife']
                        ['unlessALifeForceOrMagicalEnergyIsAvailable'])
        self.assertIn('flesh golem', convert['example'])
        self.assertIn('up to 10 feet long', convert['affectedVolume']
                      ['cylinder'] if 'affectedVolume' in convert
                      else row['affectedVolume']['cylinder'])
        self.assertEqual(row['material'], 'a pinch of earth and a drop of blood')
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_awaken(self):
        row = EFFECTS['awaken'][0]
        self.assertEqual(row['cast']['castingTime'], '24 hours')
        save = row['cast']['willSaveToSucceed']
        self.assertEqual(save['dcFormula'], '10 + HD')
        self.assertTrue(save['animalUsesCurrentHd'])
        self.assertTrue(save['treeUsesAwakenedHd'])
        self.assertTrue(row['awakenedIsFriendlyTowardYou'])
        tree = row['awakenedTree']
        self.assertTrue(tree['characteristicsAsIfAnAnimatedObject'])
        self.assertTrue(tree['gainsThePlantType'])
        self.assertEqual(tree['intWisCha'], 'each 3d6')
        animal = row['awakenedAnimal']
        self.assertEqual((animal['int'], animal['cha'], animal['hd']),
                         ('3d6', '+1d3', '+2'))
        self.assertEqual(animal['typeBecomes'],
                         'magical beast (augmented animal)')
        self.assertTrue(animal['cantServeAs']['animalCompanion'])
        self.assertTrue(animal['cantServeAs']['familiar'])
        self.assertTrue(row['languages']
                        ['plusOneAdditionalLanguagePerPointOfIntelligenceBonus'])
        self.assertEqual(row['xpCost'], 250)
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class TransmutationSliceAccountingTest(unittest.TestCase):
    """14 more Transmutation spells typed; earlier slices untouched."""

    def test_the_stone_family_is_typed(self):
        for sid in ('awaken', 'chill-metal', 'heat-metal', 'move-earth',
                    'passwall', 'repel-wood', 'reverse-gravity', 'rusting-grasp',
                    'soften-earth-and-stone', 'stone-shape', 'stone-to-flesh',
                    'transmute-metal-to-wood', 'transmute-mud-to-rock',
                    'transmute-rock-to-mud'):
            self.assertIn(sid, EFFECTS, sid)

    def test_no_earlier_slice_rows_broke(self):
        for sid in ('polymorph', 'shapechange', 'animal-shapes',
                    'polymorph-any-object', 'reduce-animal', 'blink',
                    'darkvision', 'feather-fall', 'gaseous-form', 'glibness',
                    'pass-without-trace', 'water-walk', 'wind-walk',
                    'ethereal-jaunt', 'etherealness', 'time-stop',
                    'meld-into-stone', 'statue', 'tree-shape', 'entangle',
                    'goodberry', 'spike-growth', 'spike-stones',
                    'command-plants', 'control-plants', 'animate-plants',
                    'diminish-plants', 'liveoak', 'changestaff', 'spellstaff',
                    'ironwood', 'plant-growth', 'quench', 'giant-vermin',
                    'warp-wood', 'wood-shape', 'animate-objects', 'animate-rope',
                    'erase', 'fabricate', 'knock', 'mage-hand', 'make-whole',
                    'mending', 'message', 'open-close', 'rope-trick',
                    'sculpt-sound', 'secret-page', 'shrink-item',
                    'whispering-wind'):
            self.assertIn(sid, EFFECTS, sid)


if __name__ == '__main__':
    unittest.main()
