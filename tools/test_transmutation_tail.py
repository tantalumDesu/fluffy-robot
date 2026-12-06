"""The Transmutation misc tail — the last 17 spells of the school, against
SPELLBOOK.txt prose.

The creation/consumption pair, the elemental-control quartet, the weapon
rites, the death-and-undeath machinery (disintegrate's dust, temporal
stasis, reincarnate's d% table — whose TXT print dropped the + prefixes on
positive Con entries, restored from d20srd.org with the anomaly recorded),
the wizard's spell-slot utilities, the snare trap, and telekinesis's three
usage modes. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class CreationPairTest(unittest.TestCase):
    """Bless water and purify food and drink."""

    def test_bless_water(self):
        row = EFFECTS['bless-water'][0]
        self.assertIn('1 pint', row['imbues'])
        self.assertTrue(row['turnsItIntoHolyWater'])
        self.assertIn('powdered silver', row['material'])
        self.assertIn('25 gp', row['material'])
        self.assertEqual((row['saveType'], row['saveMode'],
                          row['saveAppliesToObjects'], row['spellResistance']),
                         ('will', 'negates', True, True))
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_purify_food_and_drink(self):
        row = EFFECTS['purify-food-and-drink'][0]
        self.assertTrue(row['makesPure']['poisonous'])
        self.assertTrue(row['suitableForEatingAndDrinking'])
        self.assertTrue(row['doesNot']['preventSubsequentNaturalDecayOrSpoilage'])
        self.assertTrue(row['doesNot']['affectCreaturesOfAnyType'])
        self.assertTrue(row['doesNot']['affectMagicPotions'])
        self.assertTrue(row['unholyWaterAndSimilarFoodAndDrinkOfSignificance']
                        ['isSpoiledByThisSpell'])
        self.assertIn('8 pounds per gallon', row['note']['waterWeighs'])
        self.assertEqual(row['note']['oneCubicFootOfWater']['gallons'], 8)
        self.assertIn('1 cu. ft./level', row['targetRange'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class ElementalControlTest(unittest.TestCase):
    """Water, weather, and winds."""

    def test_control_water(self):
        row = EFFECTS['control-water'][0]
        lower = row['versions']['lowerWater']
        self.assertIn('2 feet per caster level', lower['reducesDepthBy'])
        self.assertIn('minimum depth of 1 inch', lower['reducesDepthBy'])
        whirl = lower['extremelyLargeDeepBodiesOfWater']['createsAWhirlpool']
        self.assertTrue(whirl['sweepsShipsAndSimilarCraftDownward'])
        self.assertTrue(lower['onWaterElementalsAndOtherWaterBasedCreatures']
                        ['actsAs'] == 'slow')
        self.assertTrue(lower['noEffectOnOtherCreatures'])
        raise_ = row['versions']['raiseWater']
        self.assertTrue(raise_['boatsRaised']['slideDownTheSidesOfTheHump'])
        self.assertTrue(raise_['ifTheAreaIncludesRiverbanksBeachOrOtherLand']
                        ['waterCanSpillOverOntoDryLand'])
        self.assertTrue(row['eitherVersion']['reduceOneHorizontalDimensionByHalf']
                        ['doubleTheOtherHorizontalDimension'])
        self.assertEqual(row['material']['lowerWater'], 'a pinch of dust')
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_control_weather(self):
        row = EFFECTS['control-weather'][0]
        self.assertTrue(row['casting']['tenMinutesToCast'])
        self.assertTrue(row['casting']['additionalTenMinutesForEffectsToManifest'])
        self.assertTrue(row['weatherAppropriateToTheClimateAndSeason'])
        seasons = {entry['season']: entry['possible']
                   for entry in row['seasonTable']}
        self.assertEqual(seasons['Spring'],
                         ['tornado', 'thunderstorm', 'sleet storm',
                          'hot weather'])
        self.assertEqual(seasons['Summer'],
                         ['torrential rain', 'heat wave', 'hailstorm'])
        self.assertIn('frigid cold', seasons['Winter'])
        self.assertIn('hurricane-force winds', seasons['Late winter'])
        self.assertTrue(row['youControl']['generalTendencies'])
        self.assertTrue(row['cannotControl']['specificApplications']
                        ['example'])
        self.assertEqual(row['selectedCondition']['assumesIt']['minutesLater'],
                         10)
        self.assertTrue(row['contradictoryConditionsNotPossibleSimultaneously'])
        druid = row['druidCasting']
        self.assertTrue(druid['doublesTheDuration'])
        self.assertIn('3-mile radius', druid['affectsACircleWith'])
        self.assertEqual(row['duration'], dict(unit='hour', amount='4d12'))

    def test_control_winds(self):
        row = EFFECTS['control-winds'][0]
        self.assertTrue(row['alterWindForce']['increaseStrength'])
        self.assertTrue(row['newWindPersists']['alteringYourHandiwork']
                        ['requiresConcentration'])
        self.assertIn('80 feet in diameter', row['eye']['calmsUpTo'])
        patterns = row['windPatterns']
        self.assertIn('center outward', patterns['downdraft'])
        self.assertIn('veering upward', patterns['updraft'])
        self.assertIn('clockwise or counterclockwise', patterns['rotation'])
        self.assertEqual((row['windStrength']['increaseOrDecrease']['per'],
                          row['windStrength']['increaseOrDecrease']['levels']),
                         ('every three caster levels', 1))
        winds = {entry['wind']: entry['mph'] for entry in row['windEffects']}
        self.assertEqual(winds,
                         {'strong': '21+', 'severe': '31+', 'windstorm': '51+',
                          'hurricane force': '75+', 'tornado': '175+'})
        tornado = next(e for e in row['windEffects']
                       if e['wind'] == 'tornado')
        self.assertIn('nonfortified buildings', tornado['effect'])
        winds_save = row['eachRoundOnYourTurn']['creaturesInTheWind'][
            'fortitude']['save']
        self.assertEqual((winds_save['type'], winds_save['mode']),
                         ('fortitude', 'negates'))
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))


class WeaponRitesTest(unittest.TestCase):
    """Corrupt weapon, disrupting weapon, flame arrow, magic stone."""

    def test_corrupt_weapon(self):
        row = EFFECTS['corrupt-weapon'][0]
        self.assertIn('bless weapon', row['counterpartOf'])
        bonus = row['treatedAs']['aPlus1EnhancementBonus']
        self.assertTrue(bonus['forThePurposeOf']
                        ['bypassingGoodCreaturesDamageReduction'])
        self.assertTrue(bonus['doesntGrantAnActualEnhancementBonus'])
        self.assertTrue(row['weaponAlsoBecomesEvil']
                        ['overridesAndSuppressesAnyOtherAlignmentTheWeaponMightHave'])
        self.assertTrue(row['projectiles']['individualArrowsOrBoltsCanBeTransmuted'])
        crits = row['criticalHits']
        self.assertTrue(crits['allCriticalHitRollsAgainstGoodFoes']
                        ['automaticallySuccessful'])
        self.assertTrue(crits['doesNotApplyTo']
                        ['weaponsWithAMagicalEffectRelatedToCriticalHits']
                        ['suchAs'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=1))

    def test_disrupting_weapon(self):
        row = EFFECTS['disrupting-weapon'][0]
        self.assertTrue(row['makesAMeleeWeaponDeadlyToUndead'])
        undead = row['undeadWithHd']
        self.assertEqual(undead['equalOrLessThan'], 'your caster level')
        self.assertTrue(undead['struckInCombatWithThisWeapon']
                        ['orBeDestroyedUtterly'])
        self.assertTrue(row['spellResistanceDoesNotApplyAgainstTheDestructionEffect'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_flame_arrow(self):
        row = EFFECTS['flame-arrow'][0]
        ammo = row['turnsAmmunitionIntoFieryProjectiles']
        self.assertEqual(ammo['suchAs'],
                         ['arrows', 'bolts', 'shuriken', 'stones'])
        self.assertEqual(row['eachPiece']['extraDamage'], '1d6 fire')
        self.assertTrue(row['canEasilyIgnite']['aFlammableObjectOrStructure'])
        self.assertTrue(row['wontIgniteACreatureItStrikes'])
        self.assertIn('fifty projectiles', row['targetRange'])
        self.assertIn('drop of oil', row['material'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))

    def test_magic_stone(self):
        row = EFFECTS['magic-stone'][0]
        self.assertIn('no larger than sling bullets', row['transmutes'])
        self.assertEqual((row['range']['hurled']['incrementFt'],
                          row['range']['slung'].count('50 feet')), (20, 1))
        self.assertEqual((row['enhancementBonus']['attack'],
                          row['enhancementBonus']['damage']), (1, 1))
        self.assertTrue(row['userMakesANormalRangedAttack'])
        self.assertEqual(row['eachStoneThatHits']['damage'], '1d6+1')
        self.assertEqual(row['eachStoneThatHits']['againstUndead'], '2d6+2')
        self.assertEqual(row['duration'], dict(unit='minute', amount=30))


class SlotUtilitiesTest(unittest.TestCase):
    """Mordenkainen's lucubration and Rary's mnemonic enhancer."""

    def test_mordenkainens_lucubration(self):
        row = EFFECTS['mordenkainens-lucubration'][0]
        self.assertEqual(row['instantlyRecalls']['anyOneSpellOfLevelOrLower'], 5)
        self.assertIn('past 24 hours', row['instantlyRecalls']['usedDuring'])
        self.assertTrue(row['instantlyRecalls']
                        ['mustHaveBeenActuallyCastDuringThatPeriod'])
        self.assertTrue(row['recalledSpell']['storedInYourMind']
                        ['asIfPreparedInTheNormalFashion'])
        self.assertTrue(row['materialComponents']['mustBeProvided']
                        ['recoveredSpellNotUsableUntilAvailable'])
        self.assertIn('unstated in the source', row['sourceNote'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_rarys_mnemonic_enhancer(self):
        row = EFFECTS['rarys-mnemonic-enhancer'][0]
        prep = row['versions']['prepare']
        self.assertTrue(prep['upToThreeAdditionalLevelsOfSpells'])
        self.assertEqual(prep['aCantripCountsAs'], '1/2 level')
        retain = row['versions']['retain']
        self.assertEqual(retain['anySpellOfLevelOrLower'], 3)
        self.assertIn('1 round before', retain['castUpTo'])
        self.assertTrue(retain['restoresThePreviouslyCastSpellToYourMind'])
        self.assertEqual((row['inEitherEvent']['spellsFadeAfterHours'],
                          row['inEitherEvent']['ifNotCast']), (24, True))
        self.assertIn('squid secretion', row['material'])
        self.assertIn('ivory plaque', row['focus'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class DeathAndUndeathTest(unittest.TestCase):
    """Disintegrate, reincarnate, temporal stasis."""

    def test_disintegrate(self):
        row = EFFECTS['disintegrate'][0]
        self.assertIn('green ray', row['ray'])
        self.assertTrue(row['requiresASuccessfulRangedTouchAttack'])
        struck = row['creatureStruck']
        self.assertEqual((struck['damagePerCasterLevel'], struck['maximum']),
                         ('2d6', '40d6'))
        dust = struck['reducedToZeroOrFewerHitPoints']
        self.assertTrue(dust['entirelyDisintegrated'])
        self.assertIn('fine dust', dust['leavingBehind'])
        self.assertTrue(dust['equipmentUnaffected'])
        obj = row['againstAnObject']
        self.assertIn('one 10-ft. cube', obj['disintegrates'])
        self.assertIn('a wall of force',
                      obj['affectsEvenObjectsConstructedEntirelyOfForce']['suchAs'])
        self.assertIn('an antimagic field',
                      obj['doesNotAffectMagicalEffects']['suchAs'])
        partial = row['successfulFortitudeSave']['partial']
        self.assertEqual(partial['damage'], '5d6')
        self.assertTrue(partial['ifThatReducesToZeroOrFewer']
                        ['entirelyDisintegrated'])
        self.assertTrue(row['onlyTheFirstCreatureOrObjectStruck']
                        ['oneTargetPerCasting'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_reincarnate(self):
        row = EFFECTS['reincarnate'][0]
        back = row['bringsBack']
        self.assertIn('one week', back['deathNoMoreThan'])
        self.assertTrue(back['soulMustBe']['willingToReturn'])
        self.assertTrue(back['willingSubject']['receivesNoSavingThrow'])
        new = row['newBody']
        self.assertTrue(new['allPhysicalIllsAndAfflictionsRepaired'])
        self.assertTrue(new['conditionOfTheRemainsNotAFactor']
                        ['mustHaveBeenPartOfTheBodyAtDeath'])
        self.assertEqual(new['processTakes'], '1 hour')
        self.assertTrue(row['retains']['classAbilities'])
        self.assertTrue(row['unchanged']['characterClass'])
        self.assertTrue(row['unchanged']['hitPoints'])
        level = row['levelLoss']
        self.assertEqual(level['levelOrHdReducedBy'], 1)
        self.assertEqual(level['if1stLevel']['newConstitutionReducedBy'], 2)
        self.assertTrue(level['cannotBeRepairedByAnyMeans'])
        table = {entry['incarnation']: (entry['str'], entry['dex'],
                                        entry['con'])
                 for entry in row['humanoidTable']}
        self.assertEqual(table['Bugbear'], ('+4', '+2', '+2'))
        self.assertEqual(table['Elf'], ('+0', '+2', '–2'))
        self.assertEqual(table['Halfling'], ('–2', '+2', '+0'))
        self.assertEqual(table['Kobold'], ('–4', '+2', '–2'))
        self.assertEqual(table['Troglodyte'], ('+0', '–2', '+4'))
        self.assertEqual(table['Other'], ('?', '?', '?'))
        self.assertIn('bare digits', row['anomalyNote'])
        self.assertIn('d20srd.org', row['anomalyNote'])
        gains = row['gains']['allAbilitiesAssociatedWithTheNewForm']
        self.assertIn('natural armor', gains['including'])
        self.assertTrue(row['gains']['doesntAutomaticallySpeak']
                        ['theLanguageOfTheNewForm'])
        self.assertIn('wish or a miracle', row['restoration'])
        barred = row['cannot']['reincarnated']
        self.assertTrue(all(barred[k] for k in ('constructs', 'elementals',
                                                'outsiders', 'undeadCreatures',
                                                'diedOfOldAge')))
        self.assertIn('1,000 gp', row['material'])

    def test_temporal_stasis(self):
        row = EFFECTS['temporal-stasis'][0]
        self.assertTrue(row['requiresASuccessfulMeleeTouchAttack'])
        stasis = row['suspendedAnimation']
        self.assertTrue(stasis['timeCeasesToFlow']['conditionBecomesFixed'])
        self.assertTrue(stasis['doesNotGrowOlder'])
        self.assertTrue(stasis['noForceOrEffectCanHarmIt'])
        self.assertIn('dispel magic', str(row['persistsUntil']))
        self.assertIn('freedom', str(row['persistsUntil']))
        self.assertIn('5,000 gp', row['material'])
        self.assertEqual((row['saveType'], row['saveMode']),
                         ('fortitude', 'negates'))
        self.assertEqual(row['duration'], dict(kind='permanent'))


class TrapAndForceTest(unittest.TestCase):
    """Snare, pyrotechnics, and telekinesis."""

    def test_snare(self):
        row = EFFECTS['snare'][0]
        self.assertTrue(row['functionsAsAMagicTrap'])
        blend = row['blendsWithItsSurroundings']
        self.assertEqual(blend['searchDc'], 23)
        self.assertTrue(blend['requiresTheTrapfindingAbility'])
        tree = row['ifAStrongSuppleTreeIsNearby']['treeBendsAndStraightensWhenTriggered']
        self.assertEqual(tree['damage'], '1d6')
        no_tree = row['ifNoTree']['tightensAroundTheCreature']
        self.assertTrue(no_tree['entangled'])
        escape = row['escape']
        self.assertEqual((escape['escapeArtistCheckDc'],
                          escape['strengthCheckDc'], escape['action']),
                         (23, 23, 'full-round'))
        self.assertTrue(escape['aSuccessfulEscape']['breaksTheLoop'])
        self.assertEqual((row['snare']['armorClass'], row['snare']['hitPoints']),
                         (7, 5))
        self.assertEqual(row['lasts'], 'until triggered or broken')
        self.assertIsNone(row['duration'])

    def test_pyrotechnics(self):
        row = EFFECTS['pyrotechnics'][0]
        fire = row['turnsOneFireSource']
        self.assertIn('20-ft. cube', fire['upTo'])
        self.assertTrue(fire['immediatelyExtinguished'])
        magical = row['magicalFires']['notExtinguished']
        self.assertIn('1 point of damage per caster level',
                      magical['fireBasedCreatureSourceTakes'])
        fw = row['fireworks']
        self.assertEqual((fw['creaturesWithinFt'], fw['becomeBlindedFor']),
                         (120, '1d4+1 rounds'))
        self.assertEqual((fw['save']['type'], fw['save']['mode']),
                         ('will', 'negates'))
        self.assertTrue(fw['mustHaveLineOfSightToTheFire'])
        smoke = row['smokeCloud']
        self.assertEqual(smoke['spreads'], '20 feet in all directions')
        self.assertEqual(smoke['lasts'], dict(unit='round', perCasterLevel=1))
        self.assertTrue(smoke['allSightEvenDarkvision']
                        ['ineffectiveInOrThroughTheCloud'])
        self.assertEqual((smoke['allWithin']['penalties']['strength'],
                          smoke['allWithin']['penalties']['dexterity']),
                         (-4, -4))
        self.assertEqual((smoke['allWithin']['save']['type'],
                          smoke['allWithin']['save']['mode']),
                         ('fortitude', 'negates'))
        self.assertIn('1d4+1 rounds after', smoke['effectsLast'])
        self.assertTrue(smoke['spellResistanceDoesNotApply'])
        self.assertIsNone(row['duration'])

    def test_telekinesis(self):
        row = EFFECTS['telekinesis'][0]
        sustained = row['sustainedForce']
        self.assertIn('25 pounds per caster level', sustained['weightLimit'])
        self.assertEqual(sustained['upToFtPerRound'], 20)
        self.assertTrue(sustained['creatureCanNegate']['via']['willSave'])
        self.assertTrue(sustained['endsIf']['youCeaseConcentration'])
        self.assertTrue(sustained['manipulateAsIfWithOneHand']
                        ['untyingSimpleKnots']['delicateActivities']
                        ['requireIntelligenceChecks'])
        combat = row['combatManeuver']
        self.assertEqual(combat['oncePerRound']['maneuvers'],
                         ['bull rush', 'disarm', 'grapple (including pin)',
                          'trip'])
        resolve = combat['resolveAsNormalExcept']
        self.assertTrue(resolve['dontProvokeAttacksOfOpportunity'])
        self.assertEqual(resolve['casterLevelInPlaceOf']['baseAttackBonus']
                         ['forManeuvers'], ['disarm', 'grapple'])
        self.assertEqual(resolve['abilityModifier']['inPlaceOf'],
                         'Strength or Dexterity')
        self.assertTrue(resolve['aFailedAttempt']['doesntAllowAReactiveAttempt'])
        self.assertTrue(combat['noSaveAllowed'])
        thrust = row['violentThrust']
        self.assertEqual(thrust['hurl']['oneObjectOrCreaturePerCasterLevel']
                         ['maximum'], 15)
        self.assertIn('375 pounds', thrust['totalWeight'])
        self.assertTrue(thrust['attackRolls']['onePerCreatureOrObjectThrown'])
        self.assertIn('no Strength bonus', thrust['damage']['weapons'])
        hurled = thrust['creaturesHurled']['withinTheWeightCapacity']
        self.assertEqual((hurled['save']['type'], hurled['save']['mode']),
                         ('will', 'negates'))
        surface = thrust['creaturesHurled']['hurledAgainstASolidSurface']
        self.assertIn('10 feet', surface['damageAsIfFell'])
        self.assertEqual(row['duration'], dict(kind='concentration'))


class TransmutationSchoolAccountingTest(unittest.TestCase):
    """The school closes: all 82 Transmutation spells typed."""

    def test_the_tail_is_typed(self):
        for sid in ('bless-water', 'control-water', 'control-weather',
                    'control-winds', 'corrupt-weapon', 'disintegrate',
                    'disrupting-weapon', 'flame-arrow', 'magic-stone',
                    'mordenkainens-lucubration', 'purify-food-and-drink',
                    'pyrotechnics', 'rarys-mnemonic-enhancer', 'reincarnate',
                    'snare', 'telekinesis', 'temporal-stasis'):
            self.assertIn(sid, EFFECTS, sid)

    def test_every_earlier_slice_row_still_present(self):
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
                    'whispering-wind', 'awaken', 'chill-metal', 'heat-metal',
                    'move-earth', 'passwall', 'repel-wood', 'reverse-gravity',
                    'rusting-grasp', 'soften-earth-and-stone', 'stone-shape',
                    'stone-to-flesh', 'transmute-metal-to-wood',
                    'transmute-mud-to-rock', 'transmute-rock-to-mud'):
            self.assertIn(sid, EFFECTS, sid)

    def test_no_untyped_transmutation_spells_remain(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in spells.items()
                   if s.get('schoolId') == 'transmutation'
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [],
                         f'untyped Transmutation remains: {untyped}')


if __name__ == '__main__':
    unittest.main()
