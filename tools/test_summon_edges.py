"""Summon-directed spells and the summoned-mount edge: the rules a player
reaches for the moment a balor appears.

Spells aimed AT summons: dismissal and banishment send extraplanar
creatures home (dismissal's own save formula, banishment's 2 Hit Dice per
level budget and the opposed-object boosts), dimensional lock and
antimagic field bar or suppress summoned creatures with their carve-outs
spelled out, and the mount spell is the one summon that arrives tacked.
The summon lists' own prose rules (no nested summoning, no teleport or
planar travel, environment support) stay pinned on every spell's effect
row. Riding a summon: `summoned_mount_projection` feeds any resolved
summon entry through `project_mount` with the summoned-mount review
notes, and templated summons fail closed until the overlay math on mount
projections is reviewed. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:  # bare-import fallback
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
CREATURES = CORE['companions']['creaturesById']


class SendHomeTest(unittest.TestCase):
    """Dismissal and banishment: the two spells whose job is ending an
    enemy summoning mid-fight."""

    def test_dismissal_uses_its_own_save_formula(self):
        row, = EFFECTS['dismissal']
        self.assertEqual(row['operation'], 'extraplanar-return')
        self.assertEqual(row['savingThrow'], 'will-special')
        self.assertEqual(row['specialSaveDcFormula'],
                         'spellSaveDc - targetHitDice + casterLevel')
        self.assertTrue(row['affectsExtraplanarCreaturesOnly'])
        self.assertTrue(row['instantReturn'])
        self.assertEqual(row['wrongPlaneChance'], 0.2)
        self.assertTrue(row['spellResistance'])

    def test_banishment_budgets_two_hit_dice_per_level(self):
        row, = EFFECTS['banishment']
        self.assertEqual(row['operation'], 'extraplanar-return')
        self.assertEqual(row['savingThrow'], 'will-negates')
        self.assertEqual(row['hitDiceBudgetPerCasterLevel'], 2)
        self.assertTrue(row['removesFromCastersHomePlane'])
        self.assertEqual(row['objectBonusCasterLevelCheck'], 1)
        self.assertEqual(row['objectBonusSaveDc'], 2)
        self.assertTrue(row['rareItemDoublesObjectBonuses'])
        self.assertTrue(row['arcaneFocusOptional'])


class PlanarTravelBarsTest(unittest.TestCase):
    """The two area/barrier spells, with their summoned-creature carve-outs
    spelled out rather than left to folklore."""

    def test_dimensional_anchor_does_not_end_the_summoning(self):
        row, = EFFECTS['dimensional-anchor']
        self.assertTrue(row['doesNotPreventSummonedCreaturesDisappearingAtSpellEnd'])
        self.assertIn('teleport', row['barredForms'])

    def test_dimensional_lock_bars_travel_but_not_the_summons_exit(self):
        row, = EFFECTS['dimensional-lock']
        self.assertEqual(row['operation'], 'blocks-extradimensional-travel')
        self.assertTrue(row['area'])
        self.assertTrue(row['spellResistance'])
        self.assertIn('maze', row['barredForms'])
        self.assertTrue(row['doesNotBlockCreaturesAlreadyEtherealOrAstral'])
        self.assertTrue(row['doesNotBlockExtradimensionalPerceptionOrAttackForms'])
        self.assertTrue(row['doesNotPreventSummonedCreaturesDisappearingAtSpellEnd'])

    def test_antimagic_field_winks_summons_out_with_their_rules(self):
        row, = EFFECTS['antimagic-field']
        self.assertEqual(row['operation'], 'antimagic-area')
        self.assertEqual(row['radiusFt'], 10)
        self.assertTrue(row['suppressesRatherThanDispels'])
        self.assertTrue(row['summonedCreaturesWinkOut'])
        self.assertTrue(row['incorporealUndeadWinkOut'])
        self.assertTrue(row['winkOutReappearsInSameSpotWhenFieldEnds'])
        self.assertTrue(row['winkedOutTimeCountsAgainstConjurationDuration'])
        self.assertTrue(row['winkOutSummonedWithSpellResistanceRequiresCasterLevelCheck'])
        self.assertTrue(row['constructsElementalsOutsidersCorporealUndeadFunctionUnlessSummoned'])
        self.assertTrue(row['instantaneousConjurationResultsUnaffected'])
        self.assertEqual(row['notDispelledBy'], ['dispel-magic'])
        self.assertTrue(row['extraordinaryAbilitiesUnaffected'])


class MountSpellTest(unittest.TestCase):
    """The mount spell: the one summon a player is expected to sit on, and
    it arrives tacked."""

    def test_a_light_horse_or_a_pony_arrives_tacked(self):
        row, = EFFECTS['mount']
        self.assertEqual(row['operation'], 'summon-creature')
        self.assertEqual(row['creatureChoiceIds'], ['horse-light', 'pony'])
        self.assertTrue(row['servesAsMount'])
        self.assertEqual(row['arrivesWithTack'], ['bit-and-bridle', 'riding-saddle'])
        self.assertTrue(row['servesOnlyTheSummoner'])

    def test_the_choice_resolves_against_mount_flagged_records(self):
        for creature_id in EFFECTS['mount'][0]['creatureChoiceIds']:
            record = CREATURES[creature_id]
            self.assertIn('mount', record.get('roleFlags', ()), creature_id)
            self.assertIsNotNone(record.get('carryingCapacity'), creature_id)

    def test_the_mount_spell_horse_projects_as_a_mount(self):
        from tools.mounted import project_mount
        projection = project_mount(CORE, CREATURES['horse-light'],
                                   rider_size_id='medium', rider_weight_lb=140)
        self.assertEqual(projection['blockedReasons'], [])
        self.assertEqual(projection['capacityLb']['lightLb'], 150.0)
        self.assertGreater(projection['capacityLb']['lightLb'], 140)


class SummonListRulesTest(unittest.TestCase):
    """The prose rules every summon spell carries: the vrock cannot call
    friends, cannot teleport home, and needs a survivable arrival square."""

    def test_every_summon_spell_carries_the_shared_prose_rules(self):
        romans = 'i ii iii iv v vi vii viii ix'.split()
        for family in ('summon-monster', 'summon-natures-ally'):
            for roman in romans:
                rows = EFFECTS[f'{family}-{roman}']
                row, = [r for r in rows if r['operation'] == 'summon-list']
                self.assertTrue(row['appearsWhereDesignatedActsOnCastersTurn'],
                                f'{family}-{roman}')
                self.assertTrue(row['cannotSummonOrConjureAnotherCreature'],
                                f'{family}-{roman}')
                self.assertTrue(row['cannotUseTeleportationOrPlanarTravel'],
                                f'{family}-{roman}')
                self.assertTrue(row['requiresEnvironmentThatCanSupportThem'],
                                f'{family}-{roman}')


class SummonedMountTest(unittest.TestCase):
    """Riding a summon: the size gate and tack math run, the trained-mount
    status does not, and templated entries fail closed."""

    def test_a_medium_rider_can_review_a_summoned_dire_ape(self):
        from tools.mounted import summoned_mount_projection
        projection = summoned_mount_projection(CORE, 'Dire ape',
                                               rider_size_id='medium', rider_weight_lb=200)
        self.assertEqual(projection['blockedReasons'], [])
        self.assertEqual(projection['status'], 'needs-review')
        self.assertEqual((projection['registry'], projection['creatureId']),
                         ('creaturesById', 'ape-dire'))
        self.assertIsNone(projection['templateId'])
        review = ' | '.join(projection['needsReview'])
        self.assertIn('Summoned mount', review)
        self.assertIn('direct it while ridden', review)
        # The SRD derivation is typed for every flagged creature now, so the
        # old 'carrying capacity estimated' review note is gone and the
        # capacity comes from the typed record.
        self.assertNotIn('Carrying capacity estimated', review)
        self.assertGreater(projection['capacityLb']['lightLb'], 200)
        self.assertEqual(projection['ridePenalty'], -5)  # bareback: no tack guarantee

    def test_the_size_gate_still_applies(self):
        from tools.mounted import summoned_mount_projection
        projection = summoned_mount_projection(CORE, 'Bear, brown (animal)',
                                               rider_size_id='large', rider_weight_lb=220)
        self.assertIn('Mount must be larger than its rider', projection['blockedReasons'])

    def test_templated_summons_fail_closed(self):
        from tools.mounted import summoned_mount_projection
        with self.assertRaises(ValueError):
            summoned_mount_projection(CORE, 'Celestial griffon',
                                      rider_size_id='medium', rider_weight_lb=200)


class AugmentSummoningTest(unittest.TestCase):
    """The feat every summoner takes: +4 Str and +4 Con as enhancements,
    with the hit points and Fortitude following the Constitution math."""

    def test_the_overlay_derives_from_the_typed_feat_rows(self):
        from tools.summon_creatures import resolve_summon_entry
        resolution = resolve_summon_entry(CORE, 'Vrock (demon)', augment_summoning=True)
        option, = resolution['options']
        overlay = option['augmentSummoning']
        self.assertEqual(overlay['abilityAdjustments'], {'str': 4, 'con': 4})
        self.assertEqual(overlay['bonusType'], 'enhancement')
        self.assertEqual(overlay['stacking'], 'highest-same-type')
        self.assertEqual(overlay['hitPointsPerHitDice'], 2)
        self.assertEqual(overlay['fortitudeSave'], 2)

    def test_the_math_applies_to_the_vrock(self):
        """10 HD vrock (Str 23, Fort +14): +20 hit points and Fort +16 after
        the overlay's +4 Constitution; Strength 23 → 27."""
        from tools.summon_creatures import resolve_summon_entry
        option, = resolve_summon_entry(CORE, 'Vrock (demon)',
                                       augment_summoning=True)['options']
        record = option['record']
        overlay = option['augmentSummoning']
        self.assertEqual(record['hitDice'], 10)
        self.assertEqual(record['hitDice'] * overlay['hitPointsPerHitDice'], 20)
        self.assertEqual(record['fort'] + overlay['fortitudeSave'], 16)
        self.assertEqual(record['abilityScores']['str'] + 4, 27)

    def test_elementals_carry_the_overlay_on_every_size_option(self):
        from tools.summon_creatures import resolve_summon_entry
        options = resolve_summon_entry(CORE, 'Elemental, Large (any)',
                                       augment_summoning=True)['options']
        self.assertEqual(len(options), 4)
        for option in options:
            self.assertEqual(option['augmentSummoning']['abilityAdjustments'],
                             {'str': 4, 'con': 4}, option['creatureId'])

    def test_without_the_feat_the_key_is_absent(self):
        from tools.summon_creatures import resolve_summon_entry
        option, = resolve_summon_entry(CORE, 'Vrock (demon)')['options']
        self.assertNotIn('augmentSummoning', option)

    def test_a_changed_feat_row_fails_closed(self):
        import copy
        from tools.summon_creatures import resolve_summon_entry, _augment_summoning_overlay
        core = copy.deepcopy(CORE)
        core['effects']['featEffectsByFeatId']['augment-summoning'][0]['target'] = 'caster'
        with self.assertRaisesRegex(ValueError, 'Unexpected Augment Summoning'):
            _augment_summoning_overlay(core)
        with self.assertRaisesRegex(ValueError, 'Unexpected Augment Summoning'):
            resolve_summon_entry(core, 'Vrock (demon)', augment_summoning=True)

    def test_the_feat_changes_nothing_about_the_template_math(self):
        from tools.summon_creatures import resolve_summon_entry
        base, = resolve_summon_entry(CORE, 'Celestial dog')['options']
        overlaid, = resolve_summon_entry(CORE, 'Celestial dog',
                                         augment_summoning=True)['options']
        self.assertEqual(base['applied']['applied']['spellResistance'],
                         overlaid['applied']['applied']['spellResistance'])
        self.assertIsNotNone(overlaid['augmentSummoning'])


if __name__ == '__main__':
    unittest.main()
