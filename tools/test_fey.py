"""FEY.txt: the transcribed fey stat blocks, typed for the summon lists.

Every pin here is verified against the file's own prose (fail closed): the
census proves each block's average Hit Points, its Base Attack Bonus (fey
advance at 1/2 per Hit Die), and its grapple bonus — with the hoary steed's
Base Attack line recorded exactly as transcribed (its grapple still follows
the formula from that verbatim BAB). The SPRITE group's
restated grig/nixie/pixie blocks are stat-identical duplicates and are
collapsed, not typed twice. The records land in `companions.feyById` and
resolve the summon lists' fey entries (`summon_creatures`).
"""
import math
import unittest

try:
    from . import fey
except ImportError:  # bare-import fallback
    import fey

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
COMPANIONS = CORE['companions']
FEY = COMPANIONS['feyById']
SECTIONS = COMPANIONS['feySectionsById']
SHARED = COMPANIONS['feySharedTraits']

GRAPPLE_SIZE = {'fine': -16, 'diminutive': -12, 'tiny': -8, 'small': -4, 'medium': 0,
                'large': +4, 'huge': +8, 'gargantuan': +12, 'colossal': +16}


class CatalogShapeTest(unittest.TestCase):
    """The nine creatures, the sprite section, and the three collapsed
    restatement blocks."""

    def test_nine_creatures_and_the_sprite_section(self):
        self.assertEqual(sorted(FEY),
                         ['dryad', 'grig', 'hoary-hunter', 'hoary-steed', 'leshay',
                          'nixie', 'nymph', 'pixie', 'satyr'])
        self.assertEqual(sorted(SECTIONS), ['sprite'])
        self.assertEqual(SECTIONS['sprite']['line'], 420)
        self.assertTrue(SECTIONS['sprite']['text'].startswith('Sprites are reclusive fey.'))
        self.assertTrue(SECTIONS['sprite']['text'].endswith('+2 racial bonus on Search, Spot, and Listen checks.'))

    def test_the_restatements_collapse_into_their_first_blocks(self):
        self.assertEqual([(d['title'], d['line'], d['duplicateOfId'])
                          for d in SHARED['duplicates']],
                         [('Grig', 429, 'grig'), ('Nixie', 467, 'nixie'), ('Pixies', 511, 'pixie')])
        self.assertEqual(FEY['grig']['source']['line'], 62)
        self.assertEqual(FEY['nixie']['source']['line'], 207)
        self.assertEqual(FEY['pixie']['source']['line'], 299)

    def test_the_fey_header_is_the_shared_traits(self):
        self.assertEqual(SHARED['file'], 'FEY.txt')
        self.assertIn('6-sided Hit Dice', SHARED['featuresText'])
        self.assertIn('Good Reflex and Will saves', SHARED['featuresText'])
        self.assertIn('Base attack bonus equal to 1/2 total Hit Dice (as wizard)',
                      SHARED['featuresText'])

    def test_the_satyr_keeps_its_racial_traits_prose(self):
        self.assertIn('SATYRS AS CHARACTERS', FEY['satyr']['statBlockText'])
        self.assertIn('Racial Hit Dice: A satyr begins with five levels of fey',
                      FEY['satyr']['statBlockText'])


class ProseVerifiedPinsTest(unittest.TestCase):
    """Spot pins read straight off the transcribed blocks."""

    def test_the_grig_half_die_and_defenses(self):
        grig = FEY['grig']
        self.assertEqual(grig['classification'], 'Tiny Fey')
        self.assertEqual(grig['hitDiceText'], '1/2 d6+1 (2 hp)')
        self.assertEqual((grig['hitDice'], grig['hitDieSize'], grig['hitDiceFraction']), (1, 6, 0.5))
        self.assertEqual((grig['armorClass'], grig['challengeRating']), (18, 1))
        self.assertEqual(grig['spellResistance'], 17)
        self.assertEqual(grig['damageReduction'], dict(amount=5, damageType='cold iron', kind='supernatural'))
        self.assertEqual(grig['levelAdjustment'], '+3')
        self.assertEqual(grig['flySpeedFt'], 40)

    def test_the_nixie(self):
        nixie = FEY['nixie']
        self.assertEqual(nixie['classification'], 'Small Fey (Aquatic)')
        self.assertEqual((nixie['armorClass'], nixie['challengeRating']), (14, 1))
        self.assertEqual(nixie['spellResistance'], 16)
        self.assertEqual(nixie['swimSpeedFt'], 30)
        self.assertEqual(nixie['levelAdjustment'], '+3')

    def test_the_pixie_variant_challenge_rating_texts(self):
        pixie = FEY['pixie']
        self.assertEqual(pixie['challengeRatingText'], '4 (5 with irresistible dance)')
        self.assertEqual(pixie['levelAdjustment'], '+4 (+6 with irresistible dance)')
        self.assertEqual(pixie['spellResistance'], 15)
        self.assertEqual(pixie['damageReduction'], dict(amount=10, damageType='cold iron', kind='supernatural'))

    def test_the_nymph_has_no_spell_resistance_as_transcribed(self):
        """The 3.5 SRD nymph block itself carries no SR line (the SQ line is
        'Damage reduction 10/cold iron, low-light vision, unearthly grace,
        wild empathy'); the typed value stays None."""
        nymph = FEY['nymph']
        self.assertIsNone(nymph['spellResistance'])
        self.assertEqual(nymph['damageReduction'], dict(amount=10, damageType='cold iron', kind='supernatural'))
        self.assertEqual((nymph['fort'], nymph['ref'], nymph['will']), (7, 12, 12))
        self.assertIn('unearthly grace', nymph['specialQualityNames'])

    def test_the_satyr_variant_challenge_rating(self):
        satyr = FEY['satyr']
        self.assertEqual(satyr['challengeRatingText'], '2 (without pipes) or 4 (with pipes)')
        self.assertEqual(satyr['challengeRating'], 2)
        self.assertEqual(satyr['levelAdjustment'], '+2')
        self.assertEqual(satyr['damageReduction'], dict(amount=5, damageType='cold iron', kind='supernatural'))

    def test_the_dryad_attack_alternatives(self):
        dryad = FEY['dryad']
        self.assertEqual(dryad['challengeRating'], 3)
        self.assertTrue(dryad['attackAlternatives'])
        self.assertIsNone(dryad['meleeAttack'])
        self.assertIn(' or ', dryad['attackText'])

    def test_the_leshay_epic_fey(self):
        leshay = FEY['leshay']
        self.assertEqual((leshay['challengeRating'], leshay['armorClass']), (28, 52))
        self.assertEqual(leshay['initiativeText'], '+21 (+17 Dex, +4 Improved Initiative)')
        self.assertEqual(leshay['initiative'], 21)
        self.assertEqual(leshay['spellResistance'], 42)
        self.assertEqual(leshay['damageReduction'],
                         dict(amount=15, damageType='epic and cold iron', kind='supernatural'))
        self.assertEqual(leshay['immunities'], ['poison', 'disease'])
        self.assertEqual(leshay['averageHitPoints'], 825)

    def test_the_hoary_hunter_abbreviated_defenses(self):
        hunter = FEY['hoary-hunter']
        self.assertEqual((hunter['challengeRating'], hunter['armorClass']), (25, 46))
        self.assertEqual(hunter['initiativeText'], '+19 (+11 Dex, +8 Superior Initiative)')
        self.assertEqual(hunter['spellResistance'], 36)
        self.assertEqual(hunter['damageReduction'],
                         dict(amount=10, damageType='epic and cold iron', kind='supernatural'))
        self.assertEqual(hunter['immunities'], ['cold'])
        self.assertEqual(hunter['vulnerabilities'], ['fire'])
        self.assertEqual(hunter['averageHitPoints'], 759)

    def test_the_hoary_steed_mount_sub_block(self):
        steed = FEY['hoary-steed']
        self.assertEqual(steed['classification'], 'Large Magical Beast (Cold)')
        self.assertEqual(steed['sizeId'], 'large')
        self.assertEqual(steed['typeAfterTemplate'], 'magical beast')
        self.assertEqual(steed['subtypes'], ['cold'])
        self.assertEqual(steed['attackText'], 'Hoof +17 melee (3d6+6)')
        self.assertEqual(steed['meleeAttack'],
                         dict(count=1, name='hoof', attackBonus=17, damageText='3d6+6'))
        self.assertEqual(steed['fullAttackText'], '2 hooves +17 (3d6+6) melee, bite +15 (5d8+3) melee')
        self.assertEqual(steed['spellResistance'], 20)
        self.assertEqual(steed['damageReduction'], dict(amount=5, damageType='magic and cold iron', kind='supernatural'))
        self.assertEqual(steed['immunities'], ['cold'])
        self.assertEqual(steed['vulnerabilities'], ['fire'])
        self.assertEqual(steed['hitDiceText'], '12d10+36 (102 hp)')

    def test_the_steed_bab_and_grapple_are_recorded_as_transcribed(self):
        """The steed's '+12/+22' is the SRD's own line: the magical-beast
        progression gives +9, but the SRD (and the transcription) records
        +12 — kept verbatim. The grapple then follows the formula exactly
        (BAB +12, Str 22, Large +4)."""
        steed = FEY['hoary-steed']
        self.assertEqual((steed['baseAttackBonus'], steed['grappleBonus']), (12, 22))
        self.assertIn('+12/+22', steed['statBlockText'])
        self.assertEqual(steed['grappleBonus'],
                         steed['baseAttackBonus'] + 6 + GRAPPLE_SIZE['large'])


class CensusTest(unittest.TestCase):
    """Every block runs: average Hit Points and the fey's 1/2 Base Attack
    Bonus — with the steed's Base Attack line (a magical beast on the SRD's
    own +12) as the one recorded exception. Its grapple follows the
    formula once the verbatim BAB is kept, so it joins the census."""

    def test_every_average_hit_point_matches_the_dice(self):
        for creature_id, record in FEY.items():
            hit_dice, sides, bonus, hp, fraction = (record['hitDice'], record['hitDieSize'],
                                                    record['hitDiceBonus'], record['averageHitPoints'],
                                                    record['hitDiceFraction'])
            scale = fraction if fraction else 1
            expected = math.floor(hit_dice * (sides + 1) / 2 * scale
                                  + (int(bonus) if bonus else 0))
            self.assertEqual(hp, expected, creature_id)

    def test_every_base_attack_bonus_follows_the_fey_progression(self):
        for creature_id, record in FEY.items():
            if creature_id == 'hoary-steed':
                continue
            self.assertEqual(record['baseAttackBonus'], math.floor(record['hitDice'] / 2),
                             creature_id)

    def test_every_grapple_bonus_follows_the_formula(self):
        for creature_id, record in FEY.items():
            expected = (record['baseAttackBonus']
                        + (record['abilityScores']['str'] - 10) // 2
                        + GRAPPLE_SIZE[record['sizeId']])
            self.assertEqual(record['grappleBonus'], expected, creature_id)


class SummonResolutionTest(unittest.TestCase):
    """The summon lists' fey entries resolve against feyById."""

    def test_the_fey_entries_resolve(self):
        from tools.summon_creatures import resolve_summon_entry
        for name, creature_id in (('Grig [NG; with fiddle] (sprite)', 'grig'),
                                  ('Nixie (sprite)', 'nixie'),
                                  ('Pixie* (sprite) [NG; with sleep arrows]', 'pixie'),
                                  ('Pixie* (sprite) [NG; no special arrows]', 'pixie'),
                                  ('Satyr [CN; with pipes]', 'satyr'),
                                  ('Satyr [CN; without pipes]', 'satyr')):
            resolution = resolve_summon_entry(CORE, name)
            self.assertEqual(resolution['options'][0]['registry'], 'feyById', name)
            self.assertEqual(resolution['options'][0]['creatureId'], creature_id, name)

    def test_the_fey_entries_carry_no_template(self):
        from tools.summon_creatures import resolve_summon_entry
        for name in ('Grig [NG; with fiddle] (sprite)', 'Nixie (sprite)',
                     'Satyr [CN; with pipes]'):
            resolution = resolve_summon_entry(CORE, name)
            self.assertIsNone(resolution['options'][0]['templateId'], name)


if __name__ == '__main__':
    unittest.main()
