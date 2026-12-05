import json
import unittest

from tools.derived_stats import derive_sheet
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()
SPELLS = CORE['effects']['spellEffectsBySpellId']


class CallerAdjudicatedSpellRecordTest(unittest.TestCase):
    """Nondetection, dimensional anchor, scrying, grease, and teleport carry
    outcome facts for the caller; they are never sheet numbers."""

    @classmethod
    def setUpClass(cls):
        cls.spells = SPELLS

    def row(self, key):
        row = self.spells[key][0]
        self.assertEqual(row['applicationMode'], 'adjudicate')
        return row

    def test_nondetection_defends_against_divination(self):
        row = self.row('nondetection')
        self.assertEqual(row['casterLevelCheckDcFormula'], '11 + ward caster level')
        self.assertEqual(row['selfOrPossessedItemDcFormula'], '15 + own caster level')
        self.assertIn('crystal-balls', row['blocksDetectionBy'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'perCasterLevel': 1})

    def test_dimensional_anchor_bars_extradimensional_travel(self):
        row = self.row('dimensional-anchor')
        self.assertEqual(row['appliedBy'], 'ranged-touch')
        self.assertEqual(row['savingThrow'], 'none')
        self.assertTrue(row['spellResistance'])
        for form in ('astral-projection', 'blink', 'dimension-door', 'ethereal-jaunt', 'gate',
                     'maze', 'plane-shift', 'shadow-walk', 'teleport'):
            self.assertIn(form, row['barredForms'])
        self.assertEqual(row['preventsUseOf'], ['gate', 'teleportation-circle'])

    def test_scrying_carries_the_save_tables_and_counter_tasks(self):
        row = self.row('scrying')
        self.assertEqual(row['knowledgeSaveModifiers'],
                         dict(none=10, secondhand=5, firsthand=0, familiar=-5))
        self.assertEqual(row['connectionSaveModifiers'],
                         dict(likenessOrPicture=-2, possessionOrGarment=-4, bodyPartEtc=-10))
        self.assertEqual(row['otherPlaneSaveBonus'], 5)
        self.assertEqual((row['sensorSurroundingsFt'], row['sensorFollowSpeedFt']), (10, 150))
        self.assertEqual(row['successfulSaveLockoutHours'], 24)
        self.assertEqual(row['counterTasks'], dict(learnScryerDc=30, returnScryingDc=50,
                                                   breakScrying='opposed-caster-level',
                                                   breakScryingMinimumLevel=21))

    def test_grease_records_surface_and_item_modes(self):
        row = self.row('grease')
        self.assertEqual(row['surface']['halfSpeedBalanceDc'], 10)
        self.assertTrue(row['surface']['saveRepeatedEachRoundInArea'])
        self.assertTrue(row['surface']['balanceFailByFiveOrMoreFalls'])
        self.assertTrue(row['item']['unattendedAlwaysAffected'])
        self.assertEqual(row['item']['wearingGreasedArmorEscapeArtistBonus'], 10)

    def test_teleport_carries_its_arrival_table(self):
        row = self.row('teleport')
        self.assertEqual(row['distanceMilesPerCasterLevel'], 100)
        self.assertFalse(row['interplanarTravel'])
        self.assertEqual(row['willingCreaturesPerThreeCasterLevels'], 1)
        table = row['familiarityTable']
        self.assertEqual(table['veryFamiliar'], dict(onTarget='01-97', offTarget='98-99',
                                                     similarArea='100', mishap='—'))
        self.assertEqual(table['viewedOnce']['mishap'], '97-100')
        self.assertEqual(table['falseDestination'], dict(onTarget='—', offTarget='—',
                                                         similarArea='81-92', mishap='93-100'))
        self.assertEqual((row['falseDestinationRoll'], row['mishapDamageDice'],
                          row['mishapReroll']), ('1d20+80', '1d10', '1d20+80'))

    def test_adjudicated_rows_are_never_sheet_numbers(self):
        from tools.sheet_effects import typed_effects
        for key in ('nondetection', 'dimensional-anchor', 'scrying', 'grease', 'teleport'):
            pairs = [(effect, {}) for effect in self.spells[key]]
            self.assertEqual(list(typed_effects(pairs, self.spells[key][0]['operation'])), [],
                             key)


class MovementSensesAdaptationSpellTest(unittest.TestCase):
    """Spider climb, levitate, true seeing, see invisibility, water breathing,
    and endure elements are typed from SPELLBOOK.txt and reach the sheet."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict(str=14, dex=12, con=12, int=10, wis=10, cha=10)
        cls.skill_ranks = {'climb': 2, 'jump': 2}

    def sheet(self, key):
        rows = [(effect, {}) for effect in SPELLS[key]]
        bare = derive_sheet(self.core, self.history, 'human', self.scores,
                            skill_ranks=self.skill_ranks)
        return bare, derive_sheet(self.core, self.history, 'human', self.scores,
                                  skill_ranks=self.skill_ranks, active_effects=rows)

    def test_spider_climb_grants_climb_speed_and_racial_bonus(self):
        bare, sheet = self.sheet('spider-climb')
        # The climb speed joins the speed block like a natural mode and earns
        # the same +8 racial Climb bonus a natural climb speed grants.
        self.assertEqual(sheet['speedsById'].get('climb'), 20)
        self.assertEqual(sheet['skillTotals']['climb'], bare['skillTotals']['climb'] + 8)
        row = SPELLS['spider-climb'][0]
        self.assertTrue(row['noClimbChecksOnTraversedSurfaces'])
        self.assertTrue(row['upsideDownOk'])
        self.assertTrue(row['handsFreeRequired'])
        self.assertTrue(row['retainsDexBonusToAcWhileClimbing'])
        self.assertTrue(row['noOpponentAttackBonusWhileClimbing'])
        self.assertTrue(row['cannotRunWhileClimbing'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10})

    def test_levitate_records_vertical_rate_and_instability(self):
        _, sheet = self.sheet('levitate')
        self.assertEqual(sheet['speedsById'].get('levitate'), 20)
        row = SPELLS['levitate'][0]
        self.assertTrue(row['verticalOnly'])
        self.assertTrue(row['moveActionPerChange'])
        self.assertTrue(row['horizontalPushAtHalfBaseLandSpeed'])
        self.assertTrue(row['willingTargetOnly'])
        self.assertEqual(row['objectWeightPerCasterLevel'], 100)
        self.assertEqual((row['attackPenaltyFirstAttack'], row['attackPenaltyPerAdditionalAttack'],
                          row['attackPenaltyMax'], row['fullRoundStabilizingResets']),
                         (1, 1, 5, True))
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 1, 'dismissible': True})

    def test_true_seeing_reaches_the_senses_record(self):
        _, sheet = self.sheet('true-seeing')
        self.assertEqual(sheet['senses'].get('trueSeeingFt'), 120)
        row = SPELLS['true-seeing'][0]
        self.assertTrue(row['seesThroughNormalAndMagicalDarkness'])
        self.assertTrue(row['seesInvisibleCreaturesOrObjects'])
        self.assertTrue(row['seesThroughIllusions'])
        self.assertTrue(row['seesIntoEtherealPlane'])
        self.assertFalse(row['seesIntoExtradimensionalSpaces'])

    def test_see_invisibility_reaches_the_senses_record(self):
        _, sheet = self.sheet('see-invisibility')
        self.assertTrue(sheet['senses'].get('seeInvisible'))
        row = SPELLS['see-invisibility'][0]
        self.assertTrue(row['etherealAsTranslucent'])
        self.assertEqual(row['duration'], {'unit': 'minute', 'perCasterLevel': 10, 'dismissible': True})

    def test_water_breathing_flows_through_the_adaptation_fold(self):
        _, sheet = self.sheet('water-breathing')
        self.assertTrue(sheet['senses'].get('waterBreathing'))
        row = SPELLS['water-breathing'][0]
        self.assertTrue(row['durationSharedAmongTouched'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'perCasterLevel': 2})

    def test_endure_elements_records_the_comfort_band(self):
        _, sheet = self.sheet('endure-elements')
        row = SPELLS['endure-elements'][0]
        self.assertEqual((row['coldComfortDegreesF'], row['hotComfortDegreesF']), (-50, 140))
        self.assertTrue(row['equipmentProtectedToo'])
        self.assertTrue(row['noFortitudeSavesForEnvironment'])
        self.assertEqual(row['duration'], {'unit': 'hour', 'amount': 24})


if __name__ == '__main__':
    unittest.main()


class UntypedFeatBatchTest(unittest.TestCase):
    """The 2026-12-04 context-gated feat batch: exact values, exact triggers,
    and every row fails closed to adjudication — never a standing sheet number."""

    @classmethod
    def setUpClass(cls):
        cls.feats = CORE['effects']['featEffectsByFeatId']

    def test_combat_casting_gates_concentration_to_its_contexts(self):
        rows = self.feats['combat-casting']
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['operation'], rows[0]['statId'], rows[0]['amount'],
                          rows[0]['contexts']),
                         ('conditional-bonus', 'skill:concentration', 4,
                          ['on-the-defensive', 'grappling', 'pinned']))
        self.assertIsNone(rows[0]['bonusType'])  # the prose states no bonus type
        self.assertEqual(rows[0]['applicationMode'], 'adjudicate')

    def test_endurance_records_its_exact_check_list_and_armor_sleep(self):
        rows = self.feats['endurance']
        self.assertEqual([(r['statId'], r['amount']) for r in rows[:3]],
                         [('skill:swim', 4), ('ability-check', 4), ('save:fort', 4)])
        self.assertEqual(rows[1]['contexts'],
                         ['continue-running', 'avoid-nonlethal-from-forced-march',
                          'hold-breath', 'avoid-nonlethal-from-starvation-or-thirst'])
        self.assertEqual(rows[2]['contexts'],
                         ['avoid-nonlethal-from-hot-or-cold-environments',
                          'resist-damage-from-suffocation'])
        self.assertEqual(rows[3], dict(operation='armor-sleep', armorClasses=['light', 'medium'],
                                       fatigueGrant=False, applicationMode='adjudicate',
                                       id='endurance:4',
                                       source=self.feats['endurance'][3]['source']))

    def test_run_records_the_multiplier_rule_and_running_start_jump(self):
        rows = self.feats['run']
        self.assertEqual(rows[0]['operation'], 'conditional-bonus')
        self.assertEqual((rows[0]['statId'], rows[0]['amount'], rows[0]['afterRunningStart']),
                         ('skill:jump', 4, True))
        self.assertEqual(rows[1], dict(
            operation='run-speed',
            multipliersByLoad=dict(lightOrNo=5, heavyOrHeavyLoad=4),
            retainDexterityToAcWhileRunning=True, applicationMode='adjudicate',
            id='run:2', source=rows[1]['source']))

    def test_diehard_pins_the_stabilization_window_and_prerequisite(self):
        rows = self.feats['diehard']
        self.assertEqual((rows[0]['operation'], rows[0]['hitPointRange'],
                          rows[0]['automaticStable'], rows[0]['actAsDisabledChoice']),
                         ('auto-stabilize', [-9, -1], True, True))
        self.assertEqual(rows[1]['operation'], 'prerequisite')
        self.assertEqual(rows[1]['featId'], 'endurance')

    def test_augment_summoning_targets_the_summoned_creature(self):
        rows = self.feats['augment-summoning']
        self.assertEqual([(r['statId'], r['amount'], r['bonusType'], r['target']) for r in rows],
                         [('ability:str', 4, 'enhancement', 'summoned-creature'),
                          ('ability:con', 4, 'enhancement', 'summoned-creature')])
        self.assertEqual({r['applicationMode'] for r in rows}, {'adjudicate'})

    def test_blind_fight_records_reroll_melee_neutralization_and_speed(self):
        row = self.feats['blind-fight'][0]
        self.assertEqual((row['operation'], row['rerolls'], row['poorVisibilitySpeedFactor'],
                          row['noUseAgainstBlink']),
                         ('melee-concealment-reroll', 1, 0.75, True))
        self.assertIn('Dexterity bonus to AC', row['meleeInvisibleAttackerNote'])

    def test_diehard_stabilizes_automatically_through_resolve_damage(self):
        from tools.injury import resolve_damage
        state = dict(hp=6, maxHp=20)
        hit = resolve_damage(CORE, state, weapon=10, round_id=1, diehard=True)
        self.assertEqual(hit['conditionIds'], ['stable'])


class AuraFamilyTest(unittest.TestCase):
    """The four great auras: blanket bonuses, qualified SR 25, the
    mental-control block, and a strike retaliation against one alignment."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']

    def rows(self, spell_id):
        return self.spells[spell_id]

    def test_blanket_bonuses_apply_against_all_attacks(self):
        for spell_id in ('holy-aura', 'unholy-aura', 'shield-of-law', 'cloak-of-chaos'):
            ac, save = self.rows(spell_id)[0], self.rows(spell_id)[1]
            self.assertEqual((ac['statId'], ac['amount'], ac['bonusType'],
                              ac.get('requires')), ('ac', 4, 'deflection', None), spell_id)
            self.assertEqual((save['statId'], save['amount'], save['bonusType'],
                              save.get('requires')), ('save', 4, 'resistance', None), spell_id)

    def test_spell_resistance_is_qualified_to_one_alignment(self):
        for spell_id, tag in (('holy-aura', 'evil'), ('unholy-aura', 'good'),
                              ('shield-of-law', 'chaos'), ('cloak-of-chaos', 'law')):
            row = self.rows(spell_id)[2]
            self.assertEqual((row['operation'], row['amount'], row['applicationMode'],
                              row['appliesToSpellsCastByTag'], row['appliesToSpellsWithTag']),
                             ('qualified-spell-resistance', 25, 'adjudicate', tag, tag), spell_id)

    def test_mental_control_block_matches_the_protection_family(self):
        for spell_id in ('holy-aura', 'unholy-aura', 'shield-of-law', 'cloak-of-chaos'):
            row = self.rows(spell_id)[3]
            self.assertEqual((row['operation'], row['blocksPossession'], row['blocksMentalControl'],
                              row['suppressesControlForDuration'], row['controlBlockIgnoresAlignment']),
                             ('blocks-mental-control', True, True, True, True), spell_id)
            self.assertNotIn('summonedContactBlocked', row, spell_id)

    def test_strike_retaliations_match_their_prose(self):
        expectations = {
            'holy-aura': ('evil', 'fortitude', dict(conditionId='blinded', permanent=True)),
            'unholy-aura': ('good', 'fortitude', dict(abilityDamage='str', dice='1d6')),
            'shield-of-law': ('chaos', 'will', dict(appliesSpellId='slow')),
            'cloak-of-chaos': ('law', 'will', dict(conditionId='confused', durationRounds=1)),
        }
        for spell_id, (tag, save_type, outcome) in expectations.items():
            row = self.rows(spell_id)[4]
            self.assertEqual((row['operation'], row['onSuccessfulMeleeAttackByTag'],
                              row['saveType'], row['saveMode'], row['outcome']),
                             ('strike-retaliation', tag, save_type, 'negates', outcome), spell_id)


class ShieldOtherAndFeastTest(unittest.TestCase):
    def test_shield_other_halves_hit_point_damage_to_the_warder(self):
        rows = CORE['effects']['spellEffectsBySpellId']['shield-other']
        self.assertEqual([(r['statId'], r['amount'], r['bonusType']) for r in rows[:2]],
                         [('ac', 1, 'deflection'), ('save', 1, 'resistance')])
        split = rows[2]
        self.assertEqual((split['operation'], split['splitFraction'], split['splitTo'],
                          split['hitPointDamageOnly'], split['endsWhenOutOfRange']),
                         ('damage-split', 0.5, 'warder', True, True))
        self.assertIn('death-effects', split['notSplit'])
        self.assertIn('lowered-constitution-hit-points', split['notSplit'])

    def test_heroes_feast_rows_and_duration(self):
        rows = CORE['effects']['spellEffectsBySpellId']['heroes-feast']
        self.assertEqual([(r['statId'], r['amount'], r['bonusType']) for r in rows[:2]],
                         [('attack', 1, 'morale'), ('save:will', 1, 'morale')])
        temp = rows[2]
        self.assertEqual((temp['operation'], temp['dice'], temp['casterLevelSteps'],
                          temp['casterLevelBonusMax']),
                         ('temporary-hp', '1d8', 2, 10))
        self.assertEqual([(r['operation'], r['effectTag']) for r in rows[3:]],
                         [('immunity', 'poison'), ('immunity', 'fear')])
        for row in rows:
            self.assertEqual(row['duration'], {'unit': 'hour', 'amount': 12})
        self.assertIn('interrupted', rows[0]['targetNote'])

    def test_heroes_feast_pool_uses_one_step_per_two_caster_levels(self):
        from tools.effect_state import apply_spell
        spells = CORE['effects']['spellEffectsBySpellId']
        rolls = iter([3])  # the 1d8 roll
        instance, = apply_spell([], spells, 'heroes-feast', 9, 0, lambda sides: next(rolls))
        pool_id = next(key for key in instance['temporaryHp'] if key.startswith('heroes-feast:3'))
        self.assertEqual(instance['temporaryHp'][pool_id], 3 + 9 // 2)  # dice + 4 from 9th level
        rolls = iter([3])
        instance, = apply_spell([], spells, 'heroes-feast', 40, 0, lambda sides: next(rolls))
        pool_id = next(key for key in instance['temporaryHp'] if key.startswith('heroes-feast:3'))
        self.assertEqual(instance['temporaryHp'][pool_id], 3 + 10)  # the +10 cap

    def test_heroes_feast_cures_nausea_and_diseases(self):
        rule = CORE['effects']['conditionCuresBySpellId']['heroes-feast']
        self.assertEqual((rule['operation'], rule['conditionIds'], rule['clearsDiseases']),
                         ('remove', ['nauseated'], True))


class AreaSanctificationTest(unittest.TestCase):
    """consecrate/desecrate: turning modifiers, undead disruption, creation
    blocks, and the fixture doubling — desecrate names its profane type, the
    consecrate penalty does not."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']

    def test_consecrate_rows(self):
        rows = self.spells['consecrate']
        self.assertEqual((rows[0]['statId'], rows[0]['amount'], rows[0]['bonusType'],
                          rows[0]['doublesWithAlignedFixture']),
                         ('turning-check', 3, 'sacred', True))
        self.assertEqual([(r['statId'], r['amount'], r['bonusType'], r['requires'])
                          for r in rows[1:4]],
                         [('attack', -1, None, {'creatureType': 'undead'}),
                          ('weapon-damage', -1, None, {'creatureType': 'undead'}),
                          ('save', -1, None, {'creatureType': 'undead'})])
        self.assertEqual(rows[4]['operation'], 'blocks-undead-creation')
        self.assertEqual((rows[4]['blocksCreationInArea'], rows[4]['blocksSummoningIntoArea']),
                         (True, True))
        self.assertEqual((rows[5]['operation'], rows[5]['cutsOffDeityConnection'],
                          rows[5]['grantsNoUndeadModifiers']), ('curse-area', True, True))
        self.assertEqual([r['countersAndDispels'] for r in rows], [['desecrate']] * len(rows))

    def test_desecrate_rows(self):
        rows = self.spells['desecrate']
        self.assertEqual((rows[0]['statId'], rows[0]['amount'], rows[0]['bonusType']),
                         ('turning-check', -3, 'profane'))
        self.assertEqual([(r['statId'], r['amount'], r['bonusType']) for r in rows[1:4]],
                         [('attack', 1, 'profane'), ('weapon-damage', 1, 'profane'),
                          ('save', 1, 'profane')])
        self.assertEqual(rows[4], dict(rows[4], operation='undead-hit-point-bonus',
                                       hitPointsPerHitDice=1, doublesWithAlignedFixture=True))
        self.assertEqual(rows[4]['appliesTo'], ['created', 'summoned'])
        self.assertEqual((rows[5]['operation'], rows[5]['hitDicePerCasterLevel'],
                          rows[5]['baseHitDicePerCasterLevel']),
                         ('animate-dead-capacity', 4, 2))
        self.assertEqual([r['countersAndDispels'] for r in rows], [['consecrate']] * len(rows))


class SiteHallowingTest(unittest.TestCase):
    """hallow/unhallow: magic-circle ward, SR-proof turning modifiers (druid
    castings excluded), and the one-year fixable spell effect."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']

    def test_hallow_rows(self):
        rows = self.spells['hallow']
        self.assertEqual((rows[0]['operation'], rows[0]['alignmentTag']),
                         ('magic-circle-ward', 'evil'))
        self.assertEqual((rows[1]['statId'], rows[1]['amount'], rows[1]['bonusType']),
                         ('turning-check', 4, 'sacred'))
        self.assertEqual((rows[2]['statId'], rows[2]['amount'], rows[2]['bonusType']),
                         ('command-undead-check', -4, None))
        for row in rows[1:3]:
            self.assertEqual((row['spellResistanceDoesNotApply'], row['notForDruidVersion']),
                             (True, True))
        self.assertEqual(rows[3]['operation'], 'interment-protection')
        fixed = rows[4]
        self.assertEqual((fixed['operation'], fixed['durationYears'], fixed['onePerArea'],
                          fixed['savingThrowsAndSpellResistanceMayApply']),
                         ('fixed-site-effect', 1, True, True))
        self.assertIn('detect-evil', fixed['choiceFromSpellIds'])
        self.assertNotIn('detect-good', fixed['choiceFromSpellIds'])
        self.assertEqual(len(fixed['choiceFromSpellIds']), 26)
        self.assertEqual({r['countersSpellId'] for r in rows}, {'unhallow'})
        self.assertEqual({r['doesNotDispel'] for r in rows}, {True})

    def test_unhallow_rows(self):
        rows = self.spells['unhallow']
        self.assertEqual((rows[0]['alignmentTag'], rows[1]['amount'], rows[2]['bonusType']),
                         ('good', -4, 'profane'))
        self.assertEqual((rows[1]['statId'], rows[2]['statId']),
                         ('turning-check', 'rebuke-undead-check'))
        self.assertNotIn('interment-protection', [r['operation'] for r in rows])
        fixed = rows[3]
        self.assertIn('detect-good', fixed['choiceFromSpellIds'])
        self.assertNotIn('detect-evil', fixed['choiceFromSpellIds'])
        self.assertEqual({r['countersSpellId'] for r in rows}, {'hallow'})

    def test_site_spells_keep_their_instantaneous_cast(self):
        for spell_id in ('hallow', 'unhallow'):
            for row in self.spells[spell_id]:
                self.assertEqual(row['duration'], {'kind': 'instantaneous'}, spell_id)


class ImplosionTest(unittest.TestCase):
    def test_death_effect_row(self):
        row = CORE['effects']['spellEffectsBySpellId']['implosion'][0]
        self.assertEqual((row['operation'], row['saveType'], row['saveMode'],
                          row['concentrationMaximumRounds'], row['oncePerTargetPerCasting']),
                         ('death-effect', 'fortitude', 'negates', 4, True))
        self.assertEqual(row['noEffectOn'], ['gaseous-form', 'incorporeal'])
        self.assertEqual(row['duration'], {'unit': 'round', 'amount': 4})
        self.assertIn('cannot be dispelled', row['targetNote'])


class PrismaticTableTest(unittest.TestCase):
    """The shared seven-color table and the spray's beam table."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']

    def test_beam_table_matches_the_prose(self):
        entries = self.spells['prismatic-spray'][1]['entries']
        self.assertEqual(self.spells['prismatic-spray'][1]['rollDie'], '1d8')
        self.assertEqual([(e['color'], e.get('energy'), e.get('damage')) for e in entries[:3]],
                         [('red', 'fire', 20), ('orange', 'acid', 40),
                          ('yellow', 'electricity', 80)])
        self.assertEqual((entries[3]['saveType'], entries[3]['saveMode'],
                          entries[3]['partialEffect']),
                         ('fortitude', 'partial', dict(abilityDamage='con', dice='1d6')))
        self.assertEqual([(e['color'], e['saveType'], e['saveMode']) for e in entries[4:7]],
                         [('blue', 'fortitude', 'negates'), ('indigo', 'will', 'negates'),
                          ('violet', 'will', 'negates')])
        self.assertEqual((entries[7]['color'], entries[7]['rerollTwiceIgnoringResult']),
                         ('two-beams', 8))

    def test_color_table_is_shared_and_ordered(self):
        wall, sphere = self.spells['prismatic-wall'][1], self.spells['prismatic-sphere'][1]
        self.assertEqual(wall['entries'], sphere['entries'])
        self.assertEqual([e['order'] for e in wall['entries']], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual([(e['color'], e['negatedBy']) for e in wall['entries']],
                         [('red', ['cone-of-cold']), ('orange', ['gust-of-wind']),
                          ('yellow', ['disintegrate']), ('green', ['passwall']),
                          ('blue', ['magic-missile']), ('indigo', ['daylight']),
                          ('violet', ['dispel-magic'])])
        self.assertTrue(wall['rodOfCancellationOrMagesDisjunctionDestroys'])
        self.assertTrue(wall['antimagicFieldFailsToPenetrate'])
        self.assertTrue(wall['srCasterLevelCheckPerColorPresent'])
        projection = self.spells['prismatic-sphere'][2]
        self.assertEqual((projection['operation'], projection['blocksProjectionThroughBarrier'],
                          projection['whenSubjectInside']), ('blocks-projection', True, True))


class ForesightTest(unittest.TestCase):
    def test_rows(self):
        rows = CORE['effects']['spellEffectsBySpellId']['foresight']
        self.assertEqual((rows[0]['operation'], rows[0]['neverSurprised'],
                          rows[0]['neverFlatFooted'], rows[0]['applicationMode']),
                         ('never-flat-footed', True, True, 'adjudicate'))
        self.assertEqual([(r['statId'], r['amount'], r['bonusType'],
                           r['lostWhenDexterityBonusToAcLost'], r['appliesWhenSubjectIsCaster'])
                          for r in rows[1:]],
                         [('ac', 2, 'insight', True, True),
                          ('save:ref', 2, 'insight', True, True)])
        self.assertEqual(rows[0]['duration'], {'unit': 'minute', 'perCasterLevel': 10})
        self.assertIn('gains no insight bonuses', rows[0]['targetNote'])


class MomentOfPrescienceTest(unittest.TestCase):
    def test_one_shot_grant(self):
        from tools.effect_state import apply_spell, consume_one_shot, one_shot_available
        spells = CORE['effects']['spellEffectsBySpellId']
        instance, = apply_spell([], spells, 'moment-of-prescience', 12, 0, lambda sides: 1)
        grants = one_shot_available([instance], 0)
        grant, = grants
        self.assertEqual((grant['spellId'], grant['scope'], grant['bonusType']),
                         ('moment-of-prescience', 'any-single-roll-or-ac', 'insight'))
        self.assertEqual(grant['bonus'], {'kind': 'caster-level-steps', 'base': 1,
                                          'start': 1, 'every': 1, 'max': 25})
        self.assertEqual(grant['scopeChoices'], ['attack-roll', 'opposed-ability-check',
                                                 'opposed-skill-check', 'save',
                                                 'ac-vs-one-attack'])
        instances, consumed = consume_one_shot([instance], 0, 'moment-of-prescience',
                                               choice='save')
        self.assertEqual((consumed['choice'], consumed['bonusType']),
                         ('save', 'insight'))
        self.assertEqual(instances, [])  # using it ends the spell
        with self.assertRaisesRegex(ValueError, 'does not apply'):
            instance, = apply_spell([], spells, 'moment-of-prescience', 12, 0, lambda sides: 1)
            consume_one_shot([instance], 0, 'moment-of-prescience', choice='initiative')

    def test_bonus_resolves_to_caster_level_capped_at_25(self):
        from tools.sheet_effects import resolve_amount
        bonus = {'kind': 'caster-level-steps', 'base': 1, 'start': 1, 'every': 1, 'max': 25}
        self.assertEqual(resolve_amount(bonus, {'casterLevel': 1}), 1)
        self.assertEqual(resolve_amount(bonus, {'casterLevel': 12}), 12)
        self.assertEqual(resolve_amount(bonus, {'casterLevel': 25}), 25)
        self.assertEqual(resolve_amount(bonus, {'casterLevel': 30}), 25)

    def test_row_flags(self):
        row = CORE['effects']['spellEffectsBySpellId']['moment-of-prescience'][0]
        self.assertEqual((row['evenIfFlatFooted'], row['noActionToActivate'],
                          row['chosenBeforeTheRoll'], row['onlyOneActiveAtATime']),
                         (True, True, True, True))


class DispelAlignmentTest(unittest.TestCase):
    """Each alignment dispel gates on its own opposed alignment; the canon
    transcription that repeated the dispel-evil wording in the three sibling
    texts was corrected on 2026-12-04."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']

    def test_each_spell_gates_on_its_own_opposed_alignment(self):
        opposed = {'dispel-chaos': 'chaotic', 'dispel-evil': 'evil',
                   'dispel-good': 'good', 'dispel-law': 'lawful'}
        for spell_id, tag in opposed.items():
            rows = self.spells[spell_id]
            ac = rows[0]
            self.assertEqual((ac['statId'], ac['amount'], ac['bonusType'],
                              ac['requires'], ac['duration']),
                             ('ac', 4, 'deflection', {'sourceAlignmentTag': tag},
                              {'unit': 'round', 'perCasterLevel': 1}), spell_id)
            self.assertNotIn('sourceNote', ac, spell_id)
            banish, dispel = rows[1], rows[2]
            self.assertEqual((banish['operation'], banish['saveType'], banish['saveMode'],
                              banish['spellResistanceApplies'], banish['dischargesSpellWhenUsed'],
                              banish['requiresSuccessfulMeleeTouchAttack'],
                              banish['excludesAlignmentTags']),
                             ('banish-extraplanar', 'will', 'negates', True, True, True,
                              [tag]), spell_id)
            self.assertIn(tag, banish['targetNote'], spell_id)
            self.assertEqual((dispel['operation'], dispel['dispelsOneEnchantmentCastByTag'],
                              dispel['dispelsOneSpellWithTag'],
                              dispel['savingThrowsAndSpellResistanceDoNotApply'],
                              dispel['spellsImmuneToDispelMagicAlsoImmune'],
                              dispel['dischargesSpellWhenUsed']),
                             ('dispel-by-alignment', tag, tag, True, True, True), spell_id)
            self.assertIn(tag, dispel['targetNote'], spell_id)

    def test_spell_records_name_their_own_alignment(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        opposed = {'dispel-chaos': 'chaotic', 'dispel-evil': 'evil',
                   'dispel-good': 'good', 'dispel-law': 'lawful'}
        for spell_id, tag in opposed.items():
            record = spells[spell_id]
            self.assertIn(f'attacks by {tag} creatures', record['longDescription'], spell_id)
            self.assertIn(f'a touched {tag} creature', record['target']['raw'], spell_id)
            self.assertIn(tag, record['shortDescription'], spell_id)


class AnimalGrowthTest(unittest.TestCase):
    def test_size_change_row(self):
        rows = CORE['effects']['spellEffectsBySpellId']['animal-growth']
        change = rows[0]
        self.assertEqual((change['operation'], change['steps'], change['requiresCreatureType'],
                          change['sizeAbilityAdjustments'], change['conHitPointsPerHitDice'],
                          change['bodyWeightMultiplier'], change['resizesWornAndCarriedGear'],
                          change['speedChanges'], change['exclusiveGroup'],
                          change['multipleSizeEffectsStack']),
                         ('size-change', 1, 'animal', {'str': 8, 'dex': -2, 'con': 4}, 2, '8',
                          True, False, 'magical-size-change', False))
        self.assertEqual(change['applicationMode'], 'recipient-sheet')
        self.assertIn('burst', change['targetNote'])
        self.assertEqual([(r['statId'], r['amount'], r['bonusType']) for r in rows[1:2]],
                         [('natural-armor', 2, 'enhancement')])
        self.assertEqual((rows[2]['operation'], rows[2]['amount'], rows[2]['bypassAnyOf']),
                         ('damage-reduction', 10, [['magic']]))
        self.assertEqual((rows[3]['statId'], rows[3]['amount'], rows[3]['bonusType']),
                         ('save', 4, 'resistance'))
        self.assertEqual(rows[0]['duration'], {'unit': 'minute', 'perCasterLevel': 1})


class WoundFamilyTest(unittest.TestCase):
    """The cure/inflict mirror: positive energy heals the living and wounds
    the undead, negative energy reverses it; the minor pair moves a flat
    point; dice plus 1 point per caster level cap at 5/10/15/20 single and
    25/30/35/40 mass."""

    @classmethod
    def setUpClass(cls):
        cls.spells = SPELLS

    def row(self, key):
        row, = self.spells[key]
        self.assertEqual(row['operation'], 'healing')
        return row

    def test_the_single_target_progression(self):
        for key, dice, cap in (('cure-minor-wounds', None, None),
                               ('cure-light-wounds', '1d8', 5),
                               ('cure-moderate-wounds', '2d8', 10),
                               ('cure-serious-wounds', '3d8', 15),
                               ('cure-critical-wounds', '4d8', 20),
                               ('inflict-light-wounds', '1d8', 5),
                               ('inflict-moderate-wounds', '2d8', 10),
                               ('inflict-serious-wounds', '3d8', 15),
                               ('inflict-critical-wounds', '4d8', 20)):
            row = self.row(key)
            self.assertEqual(row['dice'], dice, key)
            self.assertEqual(row['maxCasterLevelBonus'], cap, key)
            self.assertEqual(row['hitPointsPerCasterLevel'], 1 if dice else None, key)
            self.assertEqual(row['fixedPoints'], None if dice else 1, key)

    def test_the_mass_progression_hits_one_creature_per_level(self):
        for key, dice, cap in (('cure-light-wounds-mass', '1d8', 25),
                               ('cure-moderate-wounds-mass', '2d8', 30),
                               ('cure-serious-wounds-mass', '3d8', 35),
                               ('cure-critical-wounds-mass', '4d8', 40),
                               ('inflict-light-wounds-mass', '1d8', 25),
                               ('inflict-critical-wounds-mass', '4d8', 40)):
            row = self.row(key)
            self.assertEqual(row['dice'], dice, key)
            self.assertEqual(row['maxCasterLevelBonus'], cap, key)
            self.assertIsNone(row['touchDelivery'], key)
            self.assertEqual(row['targetsPerCasterLevel'], 1, key)

    def test_positive_energy_heals_the_living_and_wounds_the_dead(self):
        cure = self.row('cure-light-wounds')
        self.assertTrue(cure['healsLiving'] and cure['damagesUndead'])
        self.assertFalse(cure['healsUndead'] or cure['damagesLiving'])
        inflict = self.row('inflict-light-wounds')
        self.assertTrue(inflict['healsUndead'] and inflict['damagesLiving'])
        self.assertFalse(inflict['healsLiving'] or inflict['damagesUndead'])

    def test_save_modes_match_the_spells(self):
        self.assertEqual(self.row('cure-light-wounds')['saveMode'], 'half-harmless')
        self.assertEqual(self.row('inflict-minor-wounds')['saveMode'], 'negates')
        self.assertEqual(self.row('inflict-light-wounds')['saveMode'], 'half')

    def test_heal_and_harm_invert_and_keep_the_limits(self):
        heal = self.row('heal')
        self.assertEqual((heal['pointsPerCasterLevel'], heal['maxPoints']), (10, 150))
        self.assertEqual(heal['onUndeadActsLike'], 'harm')
        self.assertTrue(heal['doesNotRemoveNegativeLevels'])
        self.assertTrue(heal['doesNotRestorePermanentLevelOrAbilityDrains'])
        self.assertEqual(heal['endsConditions'][:3],
                         ['ability-damaged', 'blinded', 'confused'])
        self.assertEqual(len(heal['endsConditions']), 15)
        harm = self.row('harm')
        self.assertEqual((harm['pointsPerCasterLevel'], harm['maxPoints']), (10, 150))
        self.assertEqual(harm['onUndeadActsLike'], 'heal')
        self.assertTrue(harm['saveLimitsDamage'])
        self.assertEqual(harm['cannotReduceTargetBelowHp'], 1)
        mass = self.row('heal-mass')
        self.assertEqual(mass['targetsPerCasterLevel'], 1)


class SummonControlFamilyTest(unittest.TestCase):
    """The mind-affecting and form-changing spells players point at the
    enemy summoner's monster."""

    @classmethod
    def setUpClass(cls):
        cls.spells = SPELLS

    def row(self, key):
        row, = self.spells[key]
        return row

    def test_charm_monster_makes_it_friendly_not_obedient(self):
        row = self.row('charm-monster')
        self.assertEqual(row['operation'], 'condition-delivery')
        self.assertEqual((row['saveType'], row['saveMode']), ('will', 'negates'))
        self.assertEqual(row['threatenedOrAttackedSaveBonus'], 5)
        outcome = row['outcomes']['failed']
        self.assertTrue(outcome['charmed'])
        self.assertEqual(outcome['attitude'], 'friendly')
        self.assertTrue(outcome['ordersRequireOpposedCharismaCheck'])
        self.assertTrue(outcome['suicidalOrObviouslyHarmfulOrdersNeverObeyed'])
        self.assertTrue(outcome['threatByCasterOrAlliesBreaksSpell'])

    def test_dominate_monster_controls_over_the_link(self):
        row = self.row('dominate-monster')
        self.assertEqual(row['operation'], 'mind-control')
        self.assertTrue(row['telepathicLink'])
        self.assertTrue(row['sharedLanguageFullCommands'])
        self.assertEqual(row['basicCommandsWithoutSharedLanguage'],
                         ['come here', 'go there', 'fight', 'stand still'])
        self.assertEqual(row['newCommandAction'], 'standard')
        self.assertEqual(row['senseMotiveDetectsDc'], 15)

    def test_baleful_polymorph_keeps_its_retention_list(self):
        row = self.row('baleful-polymorph')
        self.assertEqual(row['operation'], 'polymorph-target')
        self.assertEqual(row['newForm'], 'small-or-smaller-animal-of-1-hd-or-less')
        for field in ('retainsAlignment', 'retainsHitPoints',
                      'retainsNormalHitDiceForHdBasedEffects',
                      'understandsButCannotSpeakOldLanguages', 'itemsFallToGround'):
            self.assertTrue(row[field], field)
        self.assertEqual(row['fatalFormSaveBonus'], 4)
        self.assertTrue(row['after24HoursWillSaveOrBecomesAverageAnimal'])
        self.assertTrue(row['incorporealAndGaseousImmune'])

    def test_flesh_to_stone_delivers_the_petrified_condition(self):
        row = self.row('flesh-to-stone')
        outcome = row['outcomes']['failed']
        self.assertEqual(outcome['conditionId'], 'petrified')
        self.assertTrue(outcome['permanentUntilRestored'])
        self.assertTrue(row['carriedGearTurnsWithSubject'])
        self.assertTrue(row['statueDamagePersistsThroughRestoration'])

    def test_slow_carries_the_penalties_and_the_haste_counter(self):
        rows = self.spells['slow']
        condition = next(r for r in rows if r['operation'] == 'condition-delivery')
        self.assertTrue(condition['singleMoveOrStandardEachTurn'])
        self.assertTrue(condition['halfSpeedRoundsDownToNext5Ft'])
        self.assertTrue(condition['multipleSlowEffectsDoNotStack'])
        penalties = {r['statId']: r['amount'] for r in rows if r['operation'] == 'modifier'}
        self.assertEqual(penalties, {'attack': -1, 'ac': -1, 'save': -1})
        reflex, = [r for r in rows if r.get('requires')]
        self.assertEqual(reflex['requires'], {'saveType': 'reflex'})
