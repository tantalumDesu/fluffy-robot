"""ANIMALS.txt: the transcribed animal stat blocks, typed for the summon
lists.

Every pin here is verified against the file's own prose (fail closed): the
census proves each block's average Hit Points, its Base Attack Bonus
(animals advance at 3/4 per Hit Die), and its grapple bonus (Base Attack
Bonus + Strength + the grapple size modifier) — with the three cephalopod
exceptions the SRD prints with the Improved Grab +4 already folded in. The
records land in `companions.animalsById` and resolve the summon lists'
animal entries (`summon_creatures`).
"""
import math
import unittest
from tools.organize_core import canon_path

try:
    from . import animals
    from . import statblock_fields
except ImportError:  # bare-import fallback
    import animals
    import statblock_fields

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
SHARED, SECTIONS, CREATURES = animals.catalog(lambda file: (CORE['meta'] and
                                                            canon_path(file)
                                                            .read_text(encoding='utf-8').splitlines()))
COMPANIONS = CORE['companions']
ANIMALS = COMPANIONS['animalsById']

IDS = ['ape', 'baboon', 'baleen-whale', 'bear-black', 'bear-brown', 'bear-polar',
       'bison', 'boar', 'cachalot-whale', 'cheetah', 'constrictor-snake', 'crocodile',
       'crocodile-giant', 'deinonychus', 'elasmosaurus', 'girallon', 'huge-shark',
       'large-shark', 'lion', 'lizard', 'manta-ray', 'medium-shark', 'megaraptor',
       'monkey', 'octopus', 'octopus-giant', 'porpoise', 'rhinoceros', 'roc',
       'sea-cat', 'shambling-mound', 'squid', 'squid-giant', 'triceratops',
       'tyrannosaurus', 'whale-orca']

# The grapple lines the SRD prints with the Improved Grab +4 already folded
# in (the bears, crocodiles, constrictor, and lion do not fold it in).
GRAPPLE_EXCEPTIONS = {'octopus', 'squid', 'squid-giant'}
# The sea cat and girallon are the SRD's magical beasts living in the
# ANIMALS container file: they advance at the full 1:1 magical-beast
# progression, not the animal 3/4 — their BAB lines are their own pins, not
# census errors.
BAB_EXCEPTIONS = {'sea-cat', 'girallon'}
GRAPPLE_SIZE = {'fine': -16, 'diminutive': -12, 'tiny': -8, 'small': -4, 'medium': 0,
                'large': +4, 'huge': +8, 'gargantuan': +12, 'colossal': +16}


class CatalogShapeTest(unittest.TestCase):
    """The 36 blocks and the three family intros, with their source lines."""

    def test_thirty_six_creatures_and_three_sections(self):
        self.assertEqual(sorted(ANIMALS), IDS)
        self.assertEqual(sorted(SECTIONS), ['dinosaur', 'shark', 'whale'])
        self.assertEqual([SECTIONS[key]['line'] for key in ('dinosaur', 'whale', 'shark')],
                         [832, 1009, 1119])
        self.assertEqual(COMPANIONS['animalSharedTraits']['file'], 'ANIMALS.txt')
        self.assertEqual(COMPANIONS['animalSharedTraits']['duplicates'], [])

    def test_the_group_intros_carry_their_verbatim_text(self):
        self.assertTrue(SECTIONS['dinosaur']['text'].startswith('Dinosaurs come in many sizes'))
        self.assertIn('COMBAT', SECTIONS['dinosaur']['text'])
        self.assertTrue(SECTIONS['whale']['text'].startswith('Some varieties of these seagoing mammals'))
        self.assertIn('Hold Breath (Ex)', SECTIONS['whale']['text'])
        self.assertTrue(SECTIONS['shark']['text'].startswith('These carnivorous fish are aggressive'))
        self.assertIn('Keen Scent (Ex)', SECTIONS['shark']['text'])

    def test_the_general_animal_header_is_the_shared_traits(self):
        shared = COMPANIONS['animalSharedTraits']
        self.assertIn('Features', shared['featuresText'])
        self.assertIn('Traits', shared['traitsText'])
        self.assertIn('d8 Hit Dice', shared['featuresText'])
        # The file's own Features header states the 3/4 Base Attack Bonus
        # rule the census proves block by block.
        self.assertIn('Base attack bonus equal to 3/4 total Hit Dice (as cleric)',
                      shared['featuresText'])

    def test_the_aquatic_companion_ids_exist_here_too(self):
        """The aquatic restriction's ids spell out of creaturesById; the
        ANIMALS.txt blocks use the caps-twin titles ('MEDIUM SHARK' →
        'medium-shark'), so the pairing is by creature, not by id."""
        acquisition = COMPANIONS['animalCompanionAcquisition']
        counterparts = {'crocodile': 'crocodile', 'porpoise': 'porpoise',
                        'shark-medium': 'medium-shark', 'squid': 'squid'}
        for creature_id in acquisition['aquaticCampaignOnlyCreatureIds']:
            self.assertIn(creature_id, COMPANIONS['creaturesById'], creature_id)
            self.assertIn(counterparts[creature_id], ANIMALS, creature_id)

    def test_the_grouped_whale_and_shark_members_keep_their_caps_twin_titles(self):
        self.assertEqual(ANIMALS['whale-orca']['name'], 'Whale, Orca')
        self.assertEqual(ANIMALS['medium-shark']['name'], 'Medium Shark')
        self.assertEqual(ANIMALS['medium-shark']['statBlockText'].startswith('MEDIUM SHARK'), True)
        self.assertEqual(ANIMALS['baleen-whale']['name'], 'Baleen Whale')
        self.assertEqual(ANIMALS['baleen-whale']['statBlockText'].startswith('BALEEN WHALE'), True)


class ProseVerifiedPinsTest(unittest.TestCase):
    """Spot pins read straight off the transcribed blocks."""

    def test_the_black_bear(self):
        bear = ANIMALS['bear-black']
        self.assertEqual(bear['classification'], 'Medium Animal')
        self.assertEqual(bear['hitDiceText'], '3d8+6 (19 hp)')
        self.assertEqual((bear['armorClass'], bear['challengeRating']), (13, 2))
        self.assertEqual(bear['meleeAttack'],
                         dict(count=1, name='claw', attackBonus=6, damageText='1d4+4'))

    def test_the_roc(self):
        roc = ANIMALS['roc']
        self.assertEqual(roc['hitDiceText'], '18d8+126 (207 hp)')
        self.assertEqual((roc['armorClass'], roc['challengeRating']), (17, 9))
        self.assertEqual((roc['baseAttackBonus'], roc['grappleBonus']), (13, 37))
        self.assertEqual(roc['flySpeedFt'], 80)

    def test_the_sea_cat(self):
        # Filed in ANIMALS.txt at the DM's transcription (MM print order,
        # between the roc and the squid) but typed as the SRD's Large
        # Magical Beast. The bite is a SRD-listed secondary-style +4 —
        # verbatim, not an arithmetic error.
        sea_cat = ANIMALS['sea-cat']
        self.assertEqual(sea_cat['classification'], 'Large Magical Beast')
        self.assertEqual(sea_cat['hitDiceText'], '6d10+18 (51 hp)')
        self.assertEqual((sea_cat['armorClass'], sea_cat['challengeRating']), (18, 4))
        self.assertEqual(sea_cat['meleeAttack'],
                         dict(count=1, name='claw', attackBonus=9, damageText='1d6+4'))
        self.assertEqual(sea_cat['fullAttackText'],
                         '2 claws +9 melee (1d6+4) and bite +4 melee (1d8+2)')
        self.assertEqual(sea_cat['specialAttackNames'], ['Rend 2d6+6'])
        self.assertEqual(sea_cat['swimSpeedFt'], 40)
        self.assertEqual((sea_cat['fort'], sea_cat['ref'], sea_cat['will']), (8, 6, 5))

    def test_the_triceratops_en_dash_initiative(self):
        triceratops = ANIMALS['triceratops']
        self.assertEqual(triceratops['initiativeText'], '–1')
        self.assertEqual(triceratops['initiative'], -1)
        self.assertEqual(triceratops['averageHitPoints'], 196)

    def test_the_tiny_lizard_carries_the_half_die(self):
        lizard = ANIMALS['lizard']
        self.assertEqual(lizard['hitDiceText'], '1/2 d8 (2 hp)')
        self.assertEqual((lizard['hitDice'], lizard['hitDieSize']), (1, 8))
        self.assertEqual(lizard['hitDiceFraction'], 0.5)
        self.assertEqual(lizard['challengeRatingText'], '1/6')
        self.assertEqual(lizard['challengeRating'], 1 / 6)

    def test_the_baleen_whale_and_the_sharks(self):
        self.assertEqual(ANIMALS['baleen-whale']['hitDiceText'], '12d8+78 (132 hp)')
        self.assertEqual((ANIMALS['baleen-whale']['spaceFt'], ANIMALS['baleen-whale']['reachFt']), (20, 15))
        self.assertEqual(ANIMALS['huge-shark']['hitDiceText'], '10d8+20 (65 hp)')
        self.assertEqual(ANIMALS['huge-shark']['challengeRating'], 4)
        self.assertEqual(ANIMALS['medium-shark']['challengeRating'], 1)

    def test_the_squid_footnote_grapple(self):
        squid = ANIMALS['squid']
        self.assertEqual(squid['grappleBonus'], 8)
        self.assertIn('+2/+8*', squid['statBlockText'])
        self.assertIn('Improved grab', squid['specialAttackNames'])


class CensusTest(unittest.TestCase):
    """Every block runs: average Hit Points, the animals' 3/4 Base Attack
    Bonus, and the grapple bonus minus its recorded exceptions."""

    def test_every_average_hit_point_matches_the_dice(self):
        for creature_id, record in ANIMALS.items():
            hit_dice, sides, bonus, hp, fraction = (record['hitDice'], record['hitDieSize'],
                                                    record['hitDiceBonus'], record['averageHitPoints'],
                                                    record['hitDiceFraction'])
            scale = fraction if fraction else 1
            expected = math.floor(hit_dice * (sides + 1) / 2 * scale
                                  + (int(bonus) if bonus else 0))
            self.assertEqual(hp, expected, creature_id)

    def test_every_base_attack_bonus_follows_the_animal_progression(self):
        for creature_id, record in ANIMALS.items():
            if creature_id in BAB_EXCEPTIONS:
                continue
            self.assertEqual(record['baseAttackBonus'], math.floor(record['hitDice'] * 3 / 4),
                             creature_id)

    def test_the_magical_beast_exception_advances_one_to_one(self):
        # The SRD's sea cat is a magical beast (full 1:1 BAB) filed in the
        # ANIMALS container: BAB +6 on 6 HD, and the grapple still follows
        # the formula from that BAB (+6, Str +4, Large +4 = +14).
        sea_cat = ANIMALS['sea-cat']
        self.assertEqual(sea_cat['baseAttackBonus'], sea_cat['hitDice'])
        self.assertEqual(sea_cat['grappleBonus'], 14)

    def test_the_girallon_block(self):
        """The DM's 2026-12-05 girallon transcription (the last summon-list
        block): magical-beast 1:1 BAB (+7 on 7 HD), grapple follows the
        formula (+7, Str +6, Large +4), and the sheet carries the Rend line
        and the prose/Combat sections verbatim."""
        girallon = ANIMALS['girallon']
        self.assertEqual(girallon['classification'], 'Large Magical Beast')
        self.assertEqual(girallon['hitDiceText'], '7d10+20 (58 hp)')
        self.assertEqual(girallon['averageHitPoints'], 58)
        self.assertEqual((girallon['baseAttackBonus'], girallon['grappleBonus']), (7, 17))
        self.assertEqual((girallon['armorClass'], girallon['challengeRating']), (16, 6))
        self.assertEqual(girallon['specialAttackNames'], ['Rend 2d4+9'])
        self.assertEqual(girallon['featsText'], 'Iron Will, Toughness (2)')
        self.assertTrue(girallon['meleeAttack']['name'].startswith('claw'))
        self.assertIn('and bite +7 melee (1d8+3)', girallon['fullAttackText'])
        self.assertIn('Girallons are savage, magical cousins of the gorilla',
                      girallon['statBlockText'])
        self.assertIn('Rend (Ex): A girallon that hits with two or more claw attacks',
                      girallon['statBlockText'])
        self.assertIn('COMBAT', girallon['statBlockText'])

    def test_the_shambling_mound_block(self):
        """The DM's 2026-12-05 shambling mound transcription (the plant the
        shambler spell summons at 11 HD)."""
        mound = ANIMALS['shambling-mound']
        self.assertEqual(mound['classification'], 'Large Plant')
        self.assertEqual(mound['hitDiceText'], '8d8+24 (60 hp)')
        self.assertEqual(mound['averageHitPoints'], 60)
        self.assertEqual((mound['baseAttackBonus'], mound['grappleBonus']), (6, 15))
        self.assertEqual((mound['armorClass'], mound['touchAc'], mound['flatFootedAc']),
                         (20, 9, 20))
        self.assertEqual(mound['challengeRating'], 6)
        self.assertEqual(mound['immunities'], ['electricity'])
        self.assertEqual(mound['typeAfterTemplate'], 'plant')
        self.assertEqual(mound['levelAdjustment'], '+6')
        self.assertEqual(mound['specialAttackNames'], ['Improved grab', 'constrict 2d6+7'])
        self.assertEqual(mound['energyResistance'], {'fire': 10})
        self.assertIn('Immunity to Electricity (Ex): Shamblers take no damage',
                      mound['statBlockText'])
        self.assertIn('+12 racial bonus on Hide checks when in a swampy or forested area',
                      mound['statBlockText'])

    def test_every_grapple_bonus_follows_the_formula_but_the_srd_folds(self):
        for creature_id, record in ANIMALS.items():
            if creature_id in GRAPPLE_EXCEPTIONS:
                continue
            expected = (record['baseAttackBonus']
                        + (record['abilityScores']['str'] - 10) // 2
                        + GRAPPLE_SIZE[record['sizeId']])
            self.assertEqual(record['grappleBonus'], expected, creature_id)
        # The SRD prints the three cephalopods with the Improved Grab +4
        # already folded into the grapple line.
        for creature_id in GRAPPLE_EXCEPTIONS:
            record = ANIMALS[creature_id]
            formula = (record['baseAttackBonus']
                       + (record['abilityScores']['str'] - 10) // 2
                       + GRAPPLE_SIZE[record['sizeId']])
            self.assertEqual(record['grappleBonus'], formula + 4, creature_id)

    def test_the_animals_carry_no_typed_defenses_except_the_mound(self):
        """Only the shambling mound's SQ line states a defense (electricity
        immunity, fire resistance 10); every other transcribed animal's typed
        fields stay empty rather than inventing one."""
        for creature_id, record in ANIMALS.items():
            if creature_id == 'shambling-mound':
                self.assertEqual(record['immunities'], ['electricity'])
                self.assertEqual(record['energyResistance'], {'fire': 10})
                continue
            self.assertIsNone(record['spellResistance'], creature_id)
            self.assertIsNone(record['damageReduction'], creature_id)
            self.assertEqual(record['immunities'], [], creature_id)
            self.assertEqual(record['vulnerabilities'], [], creature_id)
            self.assertEqual(record['energyResistance'], {}, creature_id)


class SummonResolutionTest(unittest.TestCase):
    """The summon lists' animal entries resolve against animalsById."""

    def test_the_animal_entries_resolve(self):
        from tools.summon_creatures import resolve_summon_entry
        for name, creature_id in (('Celestial roc', 'roc'), ('Celestial monkey', 'monkey'),
                                  ('Monkey (animal)', 'monkey'), ('Roc', 'roc'),
                                  ('Octopus1 (animal)', 'octopus'),
                                  ('Whale, baleen1', 'baleen-whale'),
                                  ('Whale, cachalot1 (animal)', 'cachalot-whale'),
                                  ('Celestial baleen whale1', 'baleen-whale'),
                                  ('Celestial cachalot whale1', 'cachalot-whale'),
                                  ('Girallon', 'girallon'),
                                  ('Fiendish girallon', 'girallon')):
            resolution = resolve_summon_entry(CORE, name)
            self.assertEqual(resolution['options'][0]['registry'], 'animalsById', name)
            self.assertEqual(resolution['options'][0]['creatureId'], creature_id, name)

    def test_the_fiendish_girallon_applies_the_template_rules(self):
        from tools.summon_creatures import resolve_summon_entry
        applied = resolve_summon_entry(CORE, 'Fiendish girallon')['options'][0]['applied']['applied']
        # Int 2 raises to the template's minimum of 3; SR 7 HD + 5; the
        # smite damage is the HD total (7, under the +20 cap).
        self.assertEqual(applied['intelligenceFloor'], 3)
        self.assertEqual(applied['spellResistance'], 12)
        self.assertEqual(applied['smite']['damage'], 7)
        self.assertEqual(applied['challengeRatingAdjustment'], 1)

    def test_the_celestial_roc_applies_the_template_rules(self):
        from tools.summon_creatures import resolve_summon_entry
        applied = resolve_summon_entry(CORE, 'Celestial roc')['options'][0]['applied']['applied']
        self.assertEqual(applied['spellResistance'], 23)  # 18 Hit Dice + 5, under the 25 cap
        self.assertEqual(applied['damageReduction'], dict(amount=10, bypassAnyOf=[['magic']]))
        self.assertEqual(applied['typeAfterTemplate'], 'magical-beast')
        self.assertEqual(applied['smite']['damage'], 18)


if __name__ == '__main__':
    unittest.main()
