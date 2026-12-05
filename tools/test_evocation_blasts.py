"""The Evocation energy-blast family: 31 spells on the damage-delivery
operation (or their own fixture operations), typed against SPELLBOOK.txt
prose through the shared `_energy_blast` helper.

The helper carries the shared shape — energy, the dice schedule (fixed or
per-caster-level with its maximum), the save, the area, and spell
resistance — and each row adds its special rules: fireball's bead and
combustibles, chain lightning's arc targeting, meteor swarm's four spheres
with per-sphere saves, searing light's per-target damage table, the
sunbeam/sunburst undead-and-fungi treatment, chaos hammer's alignment
damage split, and the whirlwind's two-save pickup ladder. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
IDS = ['fireball', 'delayed-blast-fireball', 'lightning-bolt', 'chain-lightning',
       'burning-hands', 'cone-of-cold', 'ice-storm', 'meteor-swarm', 'scorching-ray',
       'searing-light', 'polar-ray', 'ray-of-frost', 'shocking-grasp', 'produce-flame',
       'flame-blade', 'flame-strike', 'fire-storm', 'call-lightning',
       'call-lightning-storm', 'shatter', 'sunbeam', 'sunburst', 'flaming-sphere',
       'chaos-hammer', 'holy-sword', 'sympathetic-vibration', 'whirlwind',
       'blade-barrier', 'fire-shield', 'gust-of-wind', 'wind-wall',
       'magic-missile', 'wall-of-fire']


class BlastFamilyShapeTest(unittest.TestCase):
    """The helper's shared shape holds across the family."""

    def test_every_blast_is_a_damage_delivery_row_with_energy(self):
        no_energy = {'holy-sword', 'sympathetic-vibration', 'whirlwind',
                     'fire-shield', 'gust-of-wind', 'wind-wall', 'wall-of-fire'}
        for sid in IDS:
            row = EFFECTS[sid][0]
            self.assertIn(row['operation'],
                          ('damage-delivery', 'weapon-enhancement', 'whirlwind',
                           'fire-shield', 'gust-of-wind', 'wind-wall',
                           'wall-of-fire'), sid)
            if sid not in no_energy:
                self.assertIn('damage', row, sid)
                self.assertIn('energy', row['damage'], sid)

    def test_the_per_level_schedules_carry_their_maximums(self):
        self.assertEqual(EFFECTS['fireball'][0]['damage'],
                         dict(energy='fire', dicePerCasterLevel='1d6',
                              maximumDice='10d6'))
        self.assertEqual(EFFECTS['cone-of-cold'][0]['damage']['maximumDice'], '15d6')
        self.assertEqual(EFFECTS['polar-ray'][0]['damage']['maximumDice'], '25d6')
        self.assertEqual(EFFECTS['chain-lightning'][0]['damage']['maximumDice'], '20d6')
        self.assertEqual(EFFECTS['delayed-blast-fireball'][0]['damage']['maximumDice'],
                         '20d6')
        self.assertEqual(EFFECTS['burning-hands'][0]['damage'],
                         dict(energy='fire', dicePerCasterLevel='1d4',
                              maximumDice='5d4'))

    def test_the_reflex_half_default(self):
        for sid in ('fireball', 'lightning-bolt', 'chain-lightning', 'burning-hands',
                    'cone-of-cold', 'flame-strike', 'fire-storm', 'call-lightning',
                    'call-lightning-storm'):
            self.assertEqual(EFFECTS[sid][0]['save'],
                             dict(type='reflex', mode='half'), sid)


class BlastHighlightsTest(unittest.TestCase):
    """The per-spell special rules."""

    def test_fireballs_bead_and_combustibles(self):
        row = EFFECTS['fireball'][0]
        self.assertTrue(row['setsFireToCombustibles'])
        self.assertTrue(row['unattendedObjectsAlsoTakeTheDamage'])
        self.assertTrue(row['beadThroughNarrowPassage']['requiresARangedTouchHit'])

    def test_delayed_blast_fireballs_detonation_rules(self):
        row = EFFECTS['delayed-blast-fireball'][0]
        self.assertEqual(row['detonation']['immediatelyOrDelayedUpToRounds'], 5)
        self.assertTrue(row['detonation']['delayChosenOnCompletionAndCannotChange'])
        self.assertIn('range increment 10 feet', row['bead']
                      ['canBePickedUpAndHurled'])
        self.assertIn('25% chance', row['bead']['handledWithinOneRoundOfDetonation'])
        self.assertIsNone(row['duration'])

    def test_chain_lightning_arcs(self):
        arc = EFFECTS['chain-lightning'][0]['strikesOnePrimaryTargetThenArcs']
        self.assertIn('maximum 20', arc['secondaryTargets'])
        self.assertIn('half the primary damage', arc['eachSecondaryDeals'])
        self.assertEqual(arc['secondaryTargetsMustBeWithinFtOfThePrimary'], 30)
        self.assertTrue(arc['noTargetStruckMoreThanOnce'])

    def test_meteor_swarm(self):
        row = EFFECTS['meteor-swarm'][0]
        self.assertEqual((row['spheres']['count'], row['spheres']['diameterFt']),
                         (4, 2))
        self.assertEqual(row['targetedSphere']['attack'], 'ranged touch')
        self.assertEqual(row['targetedSphere']['struckTakes']['bludgeoning'],
                         '2d6 (no save)')
        self.assertIn('no saving throw', row['targetedSphere']['struckTakes']['fire'])
        self.assertIn('save separately against each sphere',
                      row['inMultipleAreas'])

    def test_searing_lights_target_table(self):
        by = EFFECTS['searing-light'][0]['byTarget']
        self.assertEqual(by['livingCreature'],
                         dict(dicePerTwoCasterLevels='1d8', maximumDice='5d8'))
        self.assertEqual(by['undead'], dict(dicePerCasterLevel='1d6',
                                            maximumDice='10d6'))
        self.assertEqual(by['undeadVulnerableToBrightLight'],
                         dict(dicePerCasterLevel='1d8', maximumDice='10d8'))
        self.assertEqual(by['constructOrInanimateObject'],
                         dict(dicePerTwoCasterLevels='1d6', maximumDice='5d6'))

    def test_shocking_grasp_metal_bonus(self):
        row = EFFECTS['shocking-grasp'][0]
        self.assertEqual(row['attackBonusVsMetal']['bonus'], 3)
        self.assertEqual(row['attack'], 'melee touch')

    def test_produce_flame_and_flame_blade_dual_delivery(self):
        produce = EFFECTS['produce-flame'][0]
        self.assertIn('no range penalty', produce['delivery']['hurled'])
        self.assertEqual(produce['eachAttackReducesTheRemainingDurationByMinutes'], 1)
        blade = EFFECTS['flame-blade'][0]
        self.assertTrue(blade['bladelikeBeam']
                        ['strengthModifierDoesNotApplyToDamage'])
        self.assertEqual(blade['pointsPerTwoCasterLevels'], 1)
        self.assertEqual(blade['maximumPoints'], 10)

    def test_flame_strikes_half_divine_split(self):
        split = EFFECTS['flame-strike'][0]['halfTheDamage']
        self.assertTrue(split['fire'])
        self.assertIn('not subject to resistance to fire-based attacks', split['divine'])

    def test_call_lightning_bolts_and_the_storm_upgrade(self):
        base = EFFECTS['call-lightning'][0]
        self.assertEqual((base['damage']['dice'], base['bolts']['maximum']),
                         ('3d6', 10))
        self.assertIn('3d10 instead of 3d6', base['stormyOutdoors'])
        storm = EFFECTS['call-lightning-storm'][0]
        self.assertEqual((storm['damage']['dice'], storm['bolts']['maximum']),
                         ('5d6', 15))
        self.assertIn('5d10 instead of 5d6', storm['stormyOutdoors'])

    def test_shatters_three_forms(self):
        row = EFFECTS['shatter'][0]
        self.assertIn('1 pound per your level', row['areaForm']['weightLimit'])
        self.assertEqual(row['targetedForm']['weightLimitPoundsPerCasterLevel'], 10)
        self.assertTrue(row['save']['crystallineCreatures'])
        self.assertIsNone(row['duration'])

    def test_the_light_family_blinds_and_doubles(self):
        for sid, (dice, undead_max) in (('sunbeam', ('4d6', '20d6')),
                                        ('sunburst', ('6d6', '25d6'))):
            row = EFFECTS[sid][0]
            self.assertEqual(row['damage']['dice'], dice, sid)
            self.assertTrue(row['eachCreatureInTheBeam' if sid == 'sunbeam'
                                else 'eachCreatureInTheGlobe']['blinded'], sid)
            self.assertTrue(row['sunlightHarmfulCreaturesTakeDoubleDamage'], sid)
            self.assertEqual(row['undead']['maximumDice'], undead_max, sid)
            self.assertIn('ultraviolet', row['fungiMoldOozesAndSlimes'], sid)
        self.assertEqual(EFFECTS['sunbeam'][0]['beams']['maximum'], 6)
        self.assertEqual(EFFECTS['sunburst'][0]['dispelsDarknessSpellsOfLowerThanLevel'],
                         9)

    def test_flaming_sphere(self):
        row = EFFECTS['flaming-sphere'][0]
        sphere = row['sphere']
        self.assertEqual((sphere['diameterFt'], sphere['rollsOverBarriersShorterThanFt']),
                         (5, 4))
        self.assertTrue(sphere['stopsAndDamagesWhenItEntersACreaturesSpace'])
        self.assertTrue(sphere['directedWithAMoveAction'])
        self.assertTrue(sphere['otherwiseItMerelyStaysAtRestAndBurns'])
        self.assertEqual(row['save'], dict(type='reflex', negates=True))

    def test_chaos_hammers_alignment_split(self):
        row = EFFECTS['chaos-hammer'][0]
        lawful = row['lawfulCreatures']
        self.assertEqual(lawful['damage']['maximumDice'], '5d8')
        self.assertEqual(lawful['lawfulOutsiders']['maximumDice'], '10d6')
        self.assertEqual(lawful['slowedFor'], '1d6 rounds')
        self.assertTrue(row['neutralCreatures']['halfDamage'])
        self.assertTrue(row['chaoticCreaturesAreUnaffected'])
        self.assertEqual(row['save']['mode'], 'partial')

    def test_holy_sword(self):
        row = EFFECTS['holy-sword'][0]
        self.assertEqual(row['operation'], 'weapon-enhancement')
        self.assertEqual(row['weapon']['enhancementBonus'], 5)
        self.assertIn('2d6 against evil', row['weapon']['extraDamage'])
        self.assertTrue(row['emitsAMagicCircleAgainstEvil']
                        ['recreatedAsAFreeActionOnYourTurnIfItEnds'])
        self.assertTrue(row['doesNotWorkOnArtifacts'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1))

    def test_magic_missile(self):
        row = EFFECTS['magic-missile'][0]
        self.assertEqual(row['damage'], dict(energy='force', dice='1d4'))
        self.assertEqual(row['fixedDamageBonus'], 1)
        missiles = row['missiles']
        self.assertTrue(missiles['onePlusOnePerTwoLevelsBeyond1st'])
        self.assertEqual(missiles['maximum'], 5)
        self.assertIn('five at 9th', missiles['schedule'])
        self.assertIn('less than total cover', row['strikesUnerringly'])
        self.assertTrue(row['inanimateObjectsAreNotDamaged'])
        self.assertIn('before checking spell resistance',
                      row['targetDesignation'])

    def test_whirlwind_two_save_ladder(self):
        row = EFFECTS['whirlwind'][0]
        self.assertEqual(row['cyclone']['speedFtPerRound'], 60)
        contact = row['contact']
        self.assertEqual(contact['largeOrSmaller']['damage'], '3d6')
        self.assertEqual(contact['mediumOrSmallerFailedFirstSave']['damage'],
                         '1d8 each round on your turn, no save')
        self.assertTrue(contact['mayEjectCarriedCreaturesWheneverYouWish'])
        self.assertIn('1d3 rounds and dissipates',
                      row['cyclone']['beyondRange'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_blade_barriers_cover(self):
        row = EFFECTS['blade-barrier'][0]
        self.assertEqual(row['damage'], dict(energy='force',
                                             dicePerCasterLevel='1d6',
                                             maximumDice='15d6'))
        self.assertEqual((row['providesCover']['acBonus'],
                          row['providesCover']['reflexBonus']), (4, 2))
        self.assertIn('Reflex negates', row['save']['onAppear'])

    def test_fire_shields_two_shields(self):
        row = EFFECTS['fire-shield'][0]
        attacker = row['attackerTakes']
        self.assertEqual((attacker['dice'], attacker['pointsPerCasterLevel'],
                          attacker['maximumPoints']), ('1d6', 1, 15))
        self.assertIn('cold if the shield protects against fire-based',
                      attacker['energy'])
        choice = row['shieldChoice']
        self.assertEqual(choice['warm']['halfDamageFrom'], 'cold-based attacks')
        self.assertEqual(choice['chill']['halfDamageFrom'], 'fire-based attacks')
        self.assertIn('unstated in the source', row['sourceNote'])
        self.assertEqual(row['duration'], dict(unit='round', perCasterLevel=1,
                                               dismissible=True))

    def test_gust_of_winds_size_ladder(self):
        row = EFFECTS['gust-of-wind'][0]
        by = row['bySize']
        self.assertIn('1d4x10 feet', by['tinyOrSmallerOnGround']['rolled'])
        self.assertIn('2d6x10 feet', by['tinyOrSmallerFlying']['blownBack'])
        self.assertTrue(by['small']['knockedProne'])
        self.assertTrue(by['medium']['cannotMoveForward'])
        self.assertTrue(by['largeOrLarger']['moveNormally'])
        self.assertEqual(row['rangedAttackAndListenPenalty'], -4)
        self.assertEqual(row['save'], dict(type='fortitude', mode='negates'))

    def test_wall_of_fire_radiant_bands_and_pass_through(self):
        row = EFFECTS['wall-of-fire'][0]
        radiant = row['radiantDamage']
        self.assertEqual((radiant['within10Ft'], radiant['past10Within20Ft']),
                         ('2d4 fire', '1d4 fire'))
        self.assertEqual((row['passingThrough']['dice'],
                          row['passingThrough']['maximumPoints']), ('2d6', 20))
        self.assertTrue(row['doubleDamageToUndeadCreatures'])
        self.assertTrue(row['oneSideSendsForthWavesOfHeat'])
        self.assertEqual(row['coldExtinguishes']
                         ['lengthGoesOutAfterColdDamageInOneRound'], 20)
        self.assertEqual(row['permanency']
                         ['extinguishedByColdInactiveForMinutes'], 10)

    def test_wind_walls_ranged_deflection(self):
        row = EFFECTS['wind-wall'][0]
        self.assertTrue(row['arrowsAndBoltsAreDeflectedUpwardAndMiss'])
        self.assertEqual(row['otherNormalRangedWeapons']['missChance'], '30%')
        self.assertTrue(row['tinyAndSmallFlyingCreaturesCannotPass'])
        self.assertTrue(row['gasesGaseousBreathWeaponsAndGaseousCreaturesCannotPass'])
        self.assertTrue(row['noBarrierToIncorporealCreatures'])
        self.assertIn('2 feet thick', row['wall'])

    def test_sympathetic_vibration(self):
        row = EFFECTS['sympathetic-vibration'][0]
        self.assertTrue(row['hardnessHasNoEffect'])
        self.assertTrue(row['creaturesIncludingConstructsUnaffected'])
        self.assertTrue(row['unattendedObjectGetsNoSave'])
        self.assertIn('dissipates the effect', row['notFreestanding'])
        self.assertIsNone(row['duration'])


class IceStormAndIcyGroundTest(unittest.TestCase):
    """The one no-save blast and its round-long weather effects."""

    def test_ice_storm(self):
        row = EFFECTS['ice-storm'][0]
        self.assertEqual(row['everyCreatureInTheAreaTakes'],
                         dict(bludgeoning='3d6', cold='2d6'))
        self.assertIsNone(row['save'])
        self.assertEqual(row['listenCheckPenalty'], -4)
        self.assertTrue(row['landMovementWithinTheAreaAtHalfSpeed'])
        self.assertEqual(row['area'], 'cylinder (20-ft. radius, 40 ft. high)')
        self.assertEqual(row['duration'], dict(unit='round', amount=1))


class EvocationBlastAccountingTest(unittest.TestCase):
    """The energy-blast family is closed; the Evocation remainder is the
    force-object and light families plus the odd fixtures."""

    def test_all_31_blast_spells_are_typed(self):
        for sid in IDS:
            self.assertIn(sid, EFFECTS, sid)

    def test_the_evocation_remainder(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Evocation' in s['schoolFull'])
        self.assertEqual(untyped, [
            'bigbys-clenched-fist', 'bigbys-crushing-hand', 'bigbys-forceful-hand',
            'bigbys-grasping-hand', 'bigbys-interposing-hand', 'contingency',
            'continual-flame', 'dancing-lights', 'darkness', 'daylight',
            'deeper-darkness', 'earthquake', 'faerie-fire', 'forcecage',
            'helping-hand', 'imbue-with-spell-ability', 'invisibility-purge',
            'leomunds-tiny-hut', 'miracle', 'mordenkainens-sword',
            'otilukes-freezing-sphere', 'otilukes-resilient-sphere',
            'otilukes-telekinetic-sphere', 'sending', 'spiritual-weapon',
            'tensers-floating-disk', 'wall-of-force', 'wall-of-ice'])


if __name__ == '__main__':
    unittest.main()
