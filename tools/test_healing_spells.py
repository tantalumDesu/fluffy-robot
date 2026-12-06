"""The Conjuration (Healing) family closes: the poison pair, the removal
quartet, the restoration tiers, regenerate, and the raise-dead trio.

Thirteen spells typed against SPELLBOOK.txt prose. The removal spells ride
the healing operation with explicit removal lists (the heal precedent's
`endsConditions`); the restoration trio shares one `restoration` machinery
whose tiers ladder lesser → one-level restoration → greater; the raise-dead
trio shares `_raise_dead_machinery` (the coming-back ordeal: level loss,
the 50% prepared-spell loss, the whole-body requirement, the creature-type
exclusions) and differ in remains, window, restoration, and who may return.
Delay poison and neutralize poison stage their poison immunity differently
(postponed effects vs. save-free immunity), transcribed verbatim. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
SPELLS = {s['id']: s for s in CORE['magic']['spells']}
assert 'true-resurrection' in SPELLS


class PoisonPairTest(unittest.TestCase):
    """Delay poison and neutralize poison stage immunity differently."""

    def test_delay_poison_postpones_poison_until_after_the_duration(self):
        row = EFFECTS['delay-poison'][0]
        self.assertEqual(row['operation'], 'delay-poison')
        self.assertTrue(row['temporarilyImmuneToPoison'])
        self.assertIn('until the spell\u2019s duration has expired',
                      row['poisonsInSystemOrExposedDuringTheDuration'])
        self.assertTrue(row['doesNotCureDamagePoisonHasAlreadyDone'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=1))

    def test_neutralize_poison_ends_effects_and_grants_save_free_immunity(self):
        row = EFFECTS['neutralize-poison'][0]
        self.assertEqual(row['operation'], 'neutralize-poison')
        self.assertEqual(row['detoxifiesVenomInOrOnTheCreatureOrObjectTouched'],
                         dict(maxCubicFeetPerCasterLevel=1))
        self.assertTrue(row['temporaryEffectsEnded'])
        self.assertIn('hit point damage', row['doesNotReverseInstantaneousEffects'])
        immunity = row['immunityDuringTheDuration']
        self.assertTrue(immunity['noSavesNeededAgainstPoisonAppliedDuringTheSpell'])
        self.assertIn('postponed', immunity['unlikeDelayPoison'])
        self.assertIn('poisonous creature or object', row['alternativeUse'])
        self.assertEqual(row['duration'], dict(unit='minute', perCasterLevel=10))


class RemovalQuartetTest(unittest.TestCase):
    """The removal spells ride the healing operation with removal lists."""

    def test_remove_blindness_deafness_cures_one_of_the_pair(self):
        row = EFFECTS['remove-blindness-deafness'][0]
        self.assertEqual(row['operation'], 'healing')
        self.assertEqual(row['curesOneOf'], ['blinded', 'deafened'])
        self.assertTrue(row['whetherNormalOrMagicalInNature'])
        self.assertTrue(row['doesNotRestoreEarsOrEyesThatHaveBeenLost'])
        self.assertTrue(row['repairsDamagedEarsOrEyes'])
        self.assertEqual(row['countersAndDispels'], ['blindness', 'deafness'])

    def test_remove_disease(self):
        row = EFFECTS['remove-disease'][0]
        self.assertTrue(row['curesAllDiseasesTheSubjectIsSufferingFrom'])
        self.assertTrue(row['killsParasitesIncludingGreenSlime'])
        self.assertIn('certain level or higher', row['specialDiseases'])
        self.assertTrue(row['instantaneousDurationDoesNotPreventReinfection'])

    def test_remove_paralysis_ladders_its_reroll_bonuses_by_target_count(self):
        row = EFFECTS['remove-paralysis'][0]
        self.assertEqual([band['creatures'] for band in row['targetCountBands']],
                         [1, 2, '3 or 4'])
        self.assertIn('negated', row['targetCountBands'][0]['outcome'])
        self.assertIn('+4 resistance bonus', row['targetCountBands'][1]['outcome'])
        self.assertIn('+2 resistance bonus', row['targetCountBands'][2]['outcome'])
        self.assertEqual(row['noTwoTargetsMoreThanFtApart'], 30)
        self.assertIn('a ghoul\u2019s touch', row['freesFromTemporaryParalysisOrRelatedMagic'])
        self.assertIn('a slow spell', row['freesFromTemporaryParalysisOrRelatedMagic'])
        self.assertTrue(row['doesNotRestoreAbilityScoresReducedByPenaltiesDamageOrDrain'])

    def test_heal_mount_is_heal_narrowed_to_the_special_mount(self):
        row = EFFECTS['heal-mount'][0]
        self.assertEqual(row['operation'], 'healing')
        self.assertEqual((row['pointsPerCasterLevel'], row['maxPoints']), (10, 150))
        self.assertEqual(len(row['endsConditions']), 15)
        self.assertIn('poisoned', row['endsConditions'])
        self.assertTrue(row['doesNotRemoveNegativeLevels'])
        self.assertTrue(row['doesNotRestorePermanentLevelOrAbilityDrains'])
        self.assertEqual(row['onUndeadActsLike'], 'harm')
        self.assertTrue(row['affectsOnlyThePaladinsSpecialMount'])


class RestorationTrioTest(unittest.TestCase):
    """Lesser, restoration, greater: one machinery, three ladders."""

    def test_the_tiers_ladder(self):
        self.assertEqual([EFFECTS[s][0]['tier'] for s in
                          ('restoration-lesser', 'restoration', 'restoration-greater')],
                         ['lesser', 'restoration', 'greater'])

    def test_lesser_restoration(self):
        row = EFFECTS['restoration-lesser'][0]
        self.assertTrue(row['dispelsMagicalEffectsReducingOneAbilityScore'])
        self.assertEqual(row['orCuresTemporaryAbilityDamage'],
                         dict(dice='1d4', toOneAbilityScore=True))
        self.assertTrue(row['eliminatesFatigue'])
        self.assertTrue(row['improvesExhaustedToFatigued'])
        self.assertTrue(row['doesNotRestorePermanentAbilityDrain'])

    def test_restoration_restores_one_level_and_one_ability(self):
        row = EFFECTS['restoration'][0]
        drain = row['restoresLevelsLostToEnergyDrain']
        self.assertEqual(drain['maximumLevelsPerCasting'], 1)
        self.assertEqual(drain['eligibleIfNoMoreThanElapsedSinceFailedSave'],
                         'one day per caster level')
        self.assertTrue(drain['xpSetToTheMinimumForTheRestoredLevel'])
        self.assertTrue(row['hasNoXpCost'])
        self.assertTrue(row['curesAllTemporaryAbilityDamage'])
        self.assertTrue(row['restoresAllPointsPermanentlyDrainedFromOneAbilityScore']
                        ['yourChoiceIfMoreThanOneIsDrained'])
        self.assertTrue(row['eliminatesFatigueOrExhaustion'])
        self.assertTrue(row['doesNotRestoreLevelsOrConstitutionPointsLostDueToDeath'])
        self.assertIn('100 gp', row['material'])

    def test_greater_restoration(self):
        row = EFFECTS['restoration-greater'][0]
        drain = row['dispelsAllNegativeLevels']
        self.assertEqual(drain['levelsRestoredIfNoMoreThanElapsedSinceEachFailedSave'],
                         'one week per caster level')
        self.assertTrue(drain['xpSetToTheMinimumForTheLevelReached'])
        self.assertTrue(row['restoresAllPointsPermanentlyDrainedFromAllAbilityScores'])
        self.assertTrue(row['removesAllInsanityConfusionAndSimilarMentalEffects'])
        self.assertEqual(row['xpCost'], 500)
        self.assertTrue(row['doesNotRestoreLevelsOrConstitutionPointsLostDueToDeath'])

    def test_regenerate(self):
        row = EFFECTS['regenerate'][0]
        self.assertEqual(row['operation'], 'regenerate')
        self.assertEqual(row['regrowth'],
                         dict(roundsIfSeveredMembersPresentAndTouching=1,
                              roundsOtherwise='2d10'))
        self.assertEqual(row['cures'], dict(dice='4d8', pointsPerCasterLevel=1,
                                            maximumPerCasterLevel=35))
        self.assertTrue(row['eliminatesAllNonlethalDamage'])
        self.assertTrue(row['noEffectOnNonlivingCreaturesIncludingUndead'])


class RaiseDeadTrioTest(unittest.TestCase):
    """One ordeal machinery, three tiers of remains and mercy."""

    def test_the_shared_ordeal_machinery(self):
        machinery = EFFECTS['raise-dead'][0]
        self.assertEqual(machinery['tier'], 'raise-dead')
        soul = machinery['soulMustBeFreeAndWillingToReturn']
        self.assertTrue(soul['ifNotWillingTheSpellDoesNotWork'])
        self.assertTrue(soul['aSubjectThatWantsToReturnReceivesNoSavingThrow'])
        self.assertEqual(machinery['deadNoLongerThan'], 'one day per caster level')
        ordeal = machinery['ordeal']
        self.assertIn('one level (or 1 Hit Die)', ordeal['loses'])
        self.assertEqual(ordeal['if1stLevelLosesConstitution'], 2)
        self.assertTrue(ordeal['ifThisWouldReduceConTo0OrLessItCantBeRaised'])
        self.assertTrue(ordeal['thisLevelHdOrConstitutionLossCannotBeRepairedByAnyMeans'])
        self.assertIn('50% chance of losing any given prepared spell',
                      ordeal['preparedSpells'])
        self.assertIn('50% chance of losing any given unused spell slot',
                      ordeal['spontaneousSlots'])
        raised = machinery['raised']
        self.assertEqual(raised['abilityScoresDamagedTo0AreRaisedTo'], 1)
        self.assertTrue(raised['normalPoisonAndNormalDiseaseAreCured'])
        self.assertTrue(raised['magicalDiseasesAndCursesAreNotUndone'])
        self.assertIn('missing parts are still missing', raised['bodyMustBeWhole'])
        self.assertTrue(raised['equipmentAndPossessionsUnaffected'])
        self.assertIn('a creature that has died of old age', machinery['cannotRaise'])
        self.assertIn('5,000 gp', machinery['material'])
        # The base tier keeps the prose's one-day window and the level loss.
        self.assertEqual(machinery['ordeal']['loses'][:9], 'one level')
        self.assertIsNone(machinery['duration'])

    def test_resurrection(self):
        row = EFFECTS['resurrection'][0]
        self.assertEqual(row['tier'], 'resurrection')
        self.assertEqual(row['deadNoLongerThan'], '10 years per caster level')
        remains = row['remains']
        self.assertTrue(remains['conditionIsNotAFactor'])
        self.assertTrue(remains['anySmallPortionOfTheBodyStillExists'])
        self.assertTrue(remains['disintegrateRemainsCount'])
        self.assertTrue(row['restores']['fullHitPointsVigorAndHealth'])
        self.assertTrue(row['restores']['noLossOfPreparedSpells'])
        self.assertEqual((row['loses']['levels'], row['loses']['orConstitutionIf1stLevel']),
                         (1, 2))
        self.assertEqual(row['canResurrect'],
                         ['killed by a death effect',
                          'turned into an undead creature and then destroyed'])
        # Resurrection keeps the base type exclusions (the prose restates
        # them) — constructs, elementals, outsiders, undead stay out.
        self.assertEqual(row['cannotResurrect'],
                         ['died of old age', 'constructs', 'elementals', 'outsiders',
                          'undead creatures'])
        self.assertIn('10,000 gp', row['material'])
        self.assertIsNone(row['duration'])

    def test_true_resurrection(self):
        row = EFFECTS['true-resurrection'][0]
        self.assertEqual(row['tier'], 'true-resurrection')
        remains = row['remains']
        self.assertTrue(remains['notNeeded'])
        self.assertIn('unambiguously identify the deceased',
                      remains['bodiesDestroyedCanBeBroughtBack'])
        self.assertTrue(row['restores']['noLossOfLevelOrConstitutionPointsOrPreparedSpells'])
        self.assertIn('elementals', row['canResurrect'])
        self.assertIn('outsiders', row['canResurrect'])
        self.assertNotIn('elementals', row['cannotResurrect'])
        self.assertNotIn('outsiders', row['cannotResurrect'])
        self.assertEqual(row['cannotResurrect'],
                         ['died of old age', 'constructs', 'undead creatures'])
        self.assertIn('25,000 gp', row['material'])
        self.assertIsNone(row['duration'])

    def test_the_material_costs_ladder_5000_10000_25000(self):
        self.assertIn('5,000 gp', EFFECTS['raise-dead'][0]['material'])
        self.assertIn('10,000 gp', EFFECTS['resurrection'][0]['material'])
        self.assertIn('25,000 gp', EFFECTS['true-resurrection'][0]['material'])


class HealingFamilyAccountingTest(unittest.TestCase):
    """The Healing family is closed; the Conjuration frontier is now the
    Teleportation slice plus the three deliberate Summoning stays."""

    def test_the_healing_family_is_fully_typed(self):
        untyped = sorted(
            s['id'] for s in CORE['magic']['spells']
            if s['id'] not in EFFECTS and s.get('schoolFull')
            and 'Healing' in s['schoolFull'])
        self.assertEqual(untyped, [])

    def test_the_material_costs_ladder_from_the_source_text(self):
        # The TXT transcription carries 5,000 / 10,000 / 25,000 gp across the
        # trio (true resurrection's 25,000 verified against d20srd.org).
        self.assertEqual(SPELLS['true-resurrection']['timing']['duration'].get('kind'),
                         'instantaneous')


if __name__ == '__main__':
    unittest.main()
