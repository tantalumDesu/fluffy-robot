"""The Necromancy death-dealer slice — 10 spells against SPELLBOOK.txt
prose.

The instantaneous death magic: blight's plant-splitting damage, circle
of death's HD-budgeted kill, death knell's life-force harvest (+1d8 hp,
+2 Str, +1 effective CL per 10 minutes/HD), destruction's
remains-consumption with the three-way restoration list, the shared
negative-level ray (enervation's 1d4 short-lived levels vs energy
drain's 2d4 with the 24-hour Fort-per-level permanent-drain risk and
the undead temporary-HP bonuses), finger of death and slay living's
3d6+1/CL fallback damage, horrid wilting's moisture evaporation with
the water/plant 1d8 upgrade, and the banshee's scream. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class BlightTest(unittest.TestCase):
    """The plant killer."""

    def test_blight(self):
        row = EFFECTS['blight'][0]
        self.assertEqual(row['operation'], 'blight')
        self.assertTrue(row['withers']['aSinglePlant']['ofAnySize'])
        creature = row['affectedPlantCreature']
        self.assertEqual((creature['damage']['dicePerCasterLevel'],
                          creature['damage']['maximumDice']),
                         ('1d6', '15d6'))
        self.assertTrue(creature['may']['attempt']['aFortitude']
                        ['savingThrow']['forHalfDamage'])
        non_creature = row['plantThatIsntACreature']
        self.assertTrue(non_creature['receives']['noSave'])
        self.assertTrue(non_creature['immediately']['withersAndDies'])
        self.assertTrue(row['noEffectOn']['theSoil'])
        self.assertTrue(row['noEffectOn']['surroundingPlantLife'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class CircleOfDeathTest(unittest.TestCase):
    """The HD-budgeted kill."""

    def test_circle_of_death(self):
        row = EFFECTS['circle-of-death'][0]
        self.assertEqual(row['operation'], 'circle-of-death')
        self.assertTrue(row['snuffsOut']['theLifeForce']
                        ['ofLivingCreatures']['killingThemInstantly'])
        self.assertEqual((row['slays']['hdWorth'],
                          row['slays']['maximumDice']),
                         ('1d4 per caster level', '20d4'))
        self.assertTrue(row['affectedFirst']['fewestHD'])
        self.assertTrue(row['affectedFirst']['amongEqual']['closestTo']
                        ['theBursts']['pointOfOrigin'])
        self.assertEqual((row['noCreatureOf']['hdOrMore'],
                          row['noCreatureOf']['canBeAffected']),
                         (9, True))
        self.assertTrue(row['insufficientHD']['areWasted'])
        self.assertIn('black pearl', row['material'])
        self.assertIn('500 gp', row['material'])


class DeathKnellTest(unittest.TestCase):
    """The life-force harvest."""

    def test_death_knell(self):
        row = EFFECTS['death-knell'][0]
        self.assertEqual(row['operation'], 'death-knell')
        self.assertTrue(row['touch']['aLivingCreature']['thatHas']
                        ['fewerHpThan'] == -1 or
                        row['touch']['aLivingCreature']['thatHas']
                        ['fewerHpThan'] < 0)
        gain = row['onFailedSave']['youGain']
        self.assertEqual(gain['temporaryHitPoints']['dice'], '1d8')
        self.assertEqual(gain['strengthBonus'], 2)
        self.assertEqual(gain['effectiveCasterLevel']['increase'], 1)
        self.assertTrue(gain['effectiveCasterLevel']['improves']
                        ['spellEffects']['dependentOn']['casterLevel'])
        self.assertTrue(gain['doesNot']['grantAccess']['toMoreSpells'])
        self.assertEqual(row['onFailedSave']['lastFor'],
                         '10 minutes per HD of the subject creature')
        self.assertTrue(row['onFailedSave']['theSubject']['dies'])


class DestructionTest(unittest.TestCase):
    """The remains-consumer."""

    def test_destruction(self):
        row = EFFECTS['destruction'][0]
        self.assertEqual(row['operation'], 'destruction')
        self.assertTrue(row['instantlySlays']['theSubject'])
        self.assertTrue(row['consumes']['itsRemains']['utterly'])
        self.assertTrue(row['consumes']['butNot']
                        ['itsEquipmentAndPossessions'])
        self.assertEqual(row['onSuccessfulSave']['insteadTakes']
                         ['damage']['dice'], '10d6')
        self.assertEqual(row['lifeRestorableOnlyBy'],
                         ['true resurrection',
                          'a carefully worded wish spell followed by '
                          'resurrection',
                          'miracle'])
        self.assertIn('500 gp', row['focus'])


class NegativeLevelRayTest(unittest.TestCase):
    """Enervation and energy drain on one helper."""

    def test_enervation(self):
        row = EFFECTS['enervation'][0]
        self.assertEqual(row['operation'], 'negative-level-ray')
        self.assertTrue(row['requires']['aSuccessful']['ranged']
                        ['touchAttack'])
        self.assertEqual(row['subjectGains']['negativeLevels'], '1d4')
        self.assertTrue(row['dies']['when']['theSubject']
                        ['hasAtLeastAsManyNegativeLevels']['versus']
                        ['itsHD'])
        self.assertEqual(row['eachNegativeLevel']['penalty'], -1)
        self.assertIn('effective level', row['eachNegativeLevel']['on'])
        self.assertTrue(row['eachNegativeLevel']['stack'])
        self.assertEqual(row['subjectSurvives']['regainsLostLevels']
                         ['after']['hoursEqual']['yourCasterLevel']
                         ['maximum'], 15)
        self.assertEqual(row['undeadStruck']['gains']
                         ['temporaryHitPoints'], '1d4x5')
        self.assertTrue(row['negativeLevelsDontLastLongEnough']
                        ['toPermanentlyDrain']['theVictimsLevels'])
        self.assertTrue(row['noSavingThrow'])

    def test_energy_drain(self):
        row = EFFECTS['energy-drain'][0]
        self.assertEqual(row['operation'], 'negative-level-ray')
        self.assertEqual(row['subjectGains']['negativeLevels'], '2d4')
        self.assertTrue(row['negativeLevels']['lastLonger'])
        self.assertEqual(row['undeadStruck']['gains']
                         ['temporaryHitPoints'], '2d4x5')
        save = row['savingThrow']
        self.assertTrue(save['noneToAvoidGaining']['theNegativeLevels'])
        self.assertEqual(save['each']['after'], '24 hours')
        self.assertTrue(save['each']['success']['thatNegativeLevel']
                        ['isRemoved'])
        self.assertTrue(save['each']['fail']['oneOfTheSubjects']
                        ['characterLevels']['permanentlyDrained'])
        self.assertEqual((row['saveType'], row['saveMode']),
                         ('fortitude', 'partial'))


class DeathTouchTest(unittest.TestCase):
    """Finger of death and slay living."""

    def test_finger_of_death(self):
        row = EFFECTS['finger-of-death'][0]
        self.assertEqual(row['operation'], 'finger-of-death')
        self.assertTrue(row['slays']['anyOneLivingCreature']
                        ['withinRange'])
        self.assertTrue(row['theTarget']['entitledTo']['aFortitude']
                        ['savingThrow']['toSurvive']['theAttack'])
        damage = row['onSuccessfulSave']['insteadTakes']['damage']
        self.assertEqual((damage['dice'], damage['plusPerCasterLevel'],
                          damage['maximumPlus']), ('3d6', 1, 25))
        self.assertTrue(row['subjectMight']['dieFromDamage']['evenIf']
                        ['itSucceeds']['onItsSavingThrow'])

    def test_slay_living(self):
        row = EFFECTS['slay-living'][0]
        self.assertEqual(row['operation'], 'slay-living')
        self.assertTrue(row['requires']['aSuccessful']['melee']
                        ['touchAttack']['toTouch']['theSubject'])
        self.assertTrue(row['avoidsDeath']['via']['aSuccessful']
                        ['fortitude']['save'])
        damage = row['onSuccessfulSave']['insteadTakes']['damage']
        self.assertEqual((damage['dice'], damage['plusPerCasterLevel']),
                         ('3d6', 1))


class WiltingAndWailTest(unittest.TestCase):
    """Horrid wilting and wail of the banshee."""

    def test_horrid_wilting(self):
        row = EFFECTS['horrid-wilting'][0]
        self.assertEqual(row['operation'], 'horrid-wilting')
        self.assertTrue(row['evaporates']['moisture']['outOf']
                        ['theBodyOf']['eachSubjectLivingCreature'])
        self.assertEqual((row['damage']['dicePerCasterLevel'],
                          row['damage']['maximumDice']),
                         ('1d6', '20d6'))
        dev = row['especiallyDevastatingTo']
        self.assertEqual((dev['take']['dicePerCasterLevel'],
                          dev['take']['maximumDice']), ('1d8', '20d8'))
        self.assertEqual(dev['creatures'],
                         ['water elementals', 'plant creatures'])
        self.assertEqual(row['arcaneMaterial'], 'a bit of sponge')
        self.assertIn('60 ft. apart', row['targetRange'])

    def test_wail_of_the_banshee(self):
        row = EFFECTS['wail-of-the-banshee'][0]
        self.assertEqual(row['operation'], 'wail-of-the-banshee')
        scream = row['emit']['aTerribleScream']['kills']
        self.assertTrue(scream['creaturesThatHear']['it']['excluding']
                        ['forYourself'])
        self.assertTrue(row['affectedFirst']['closestTo']
                        ['thePointOfOrigin'])
        self.assertIn('one living creature/level', row['targetRange'])
        self.assertIn('40-ft.-radius', row['targetRange'])


class NecromancySliceAccountingTest(unittest.TestCase):
    """10 more Necromancy spells typed; closed schools stay closed."""

    def test_the_death_dealers_are_typed(self):
        for sid in ('blight', 'circle-of-death', 'death-knell',
                    'destruction', 'energy-drain', 'enervation',
                    'finger-of-death', 'horrid-wilting', 'slay-living',
                    'wail-of-the-banshee'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination', 'abjuration'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
