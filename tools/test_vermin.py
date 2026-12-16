"""VERMIN.txt: the transcribed vermin stat blocks, typed for the summon lists.

Every pin here is verified against the file's own prose and the official SRD
(fail closed): the census proves each block's average Hit Points, its Base
Attack Bonus (vermin advance at 3/4 per Hit Die), and its grapple bonus —
with the swarms' no-grapple em dashes typed as None and the devastation
centipede's grapple (the SRD's own off-by-one line, like the hoary steed's
Base Attack) recorded exactly as transcribed. The devastation beetle's
grapple is +128: the official d20srd.org page and the formula agree, and the
sheet was fixed to follow them over the mirror's rendering. The records land
in `companions.verminById` and resolve the summon lists' vermin entries
(`summon_creatures`).
"""
import math
import unittest

try:
    from . import vermin
except ImportError:  # bare-import fallback
    import vermin

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
COMPANIONS = CORE['companions']
VERMIN = COMPANIONS['verminById']
SECTIONS = COMPANIONS['verminSectionsById']
SHARED = COMPANIONS['verminSharedTraits']

GRAPPLE_SIZE = {'fine': -16, 'diminutive': -12, 'tiny': -8, 'small': -4, 'medium': 0,
                'large': +4, 'huge': +8, 'gargantuan': +12, 'colossal': +16}

SWARMS = {'centipede-swarm', 'locust-swarm', 'ruin-swarm', 'spider-swarm'}


class CatalogShapeTest(unittest.TestCase):
    """The thirty-seven blocks, the giant-ant group section, and the labeled
    Vermin Traits heading."""

    def test_the_thirty_seven_blocks(self):
        self.assertEqual(len(VERMIN), 37)
        for creature_id in ('giant-ant-worker', 'giant-ant-soldier', 'giant-ant-queen',
                            'giant-bee', 'giant-bombardier-beetle', 'giant-fire-beetle',
                            'giant-stag-beetle', 'devastation-beetle',
                            'giant-praying-mantis', 'centipede-swarm', 'locust-swarm',
                            'ruin-swarm', 'spider-swarm',
                            'tiny-monstrous-centipede', 'medium-monstrous-centipede',
                            'colossal-monstrous-centipede', 'devastation-centipede',
                            'tiny-monstrous-scorpion', 'colossal-monstrous-scorpion',
                            'devastation-scorpion', 'tiny-monstrous-spider',
                            'medium-monstrous-spider', 'colossal-monstrous-spider',
                            'devastation-spider'):
            self.assertIn(creature_id, VERMIN, creature_id)

    def test_the_giant_ant_group_section(self):
        self.assertEqual(sorted(SECTIONS), ['giant-ant'])
        self.assertEqual(SECTIONS['giant-ant']['line'], 21)
        self.assertTrue(SECTIONS['giant-ant']['text'].startswith(
            'Giant ants are among the hardiest and most adaptable vermin.'))
        self.assertIn('Acid Sting (Ex)', SECTIONS['giant-ant']['text'])

    def test_the_header_is_the_shared_traits(self):
        self.assertEqual(SHARED['file'], 'VERMIN.txt')
        self.assertIn('8-sided Hit Dice', SHARED['featuresText'])
        self.assertIn('Good Fortitude saves', SHARED['featuresText'])
        # VERMIN's traits heading is the labeled prose form, not the bare
        # 'Traits' line the other files use.
        self.assertTrue(SHARED['traitsText'].startswith(
            'Vermin Traits: Vermin possess the following traits'))
        self.assertIn('Mindless', SHARED['traitsText'])
        self.assertEqual(SHARED['duplicates'], [])


class ProseVerifiedPinsTest(unittest.TestCase):
    """Spot pins read straight off the transcribed blocks."""

    def test_the_giant_ant_worker(self):
        worker = VERMIN['giant-ant-worker']
        self.assertEqual(worker['classification'], 'Medium Vermin')
        self.assertEqual(worker['hitDiceText'], '2d8 (9 hp)')
        self.assertEqual((worker['baseAttackBonus'], worker['grappleBonus']), (1, 1))
        self.assertEqual((worker['armorClass'], worker['challengeRating']), (17, 1))
        self.assertEqual((worker['fort'], worker['ref'], worker['will']), (3, 0, 0))
        self.assertIsNone(worker['abilityScores']['int'])  # mindless
        self.assertEqual(worker['featsText'], 'Track B')  # mindless: a bonus feat
        self.assertEqual(worker['skillsText'], 'Climb +8')

    def test_the_giant_ant_queen(self):
        queen = VERMIN['giant-ant-queen']
        self.assertEqual((queen['challengeRating'], queen['hitDiceText']), (2, '4d8+4 (22 hp)'))
        # BAB +3, Str 16 +3, Large +4.
        self.assertEqual(queen['grappleBonus'], 10)

    def test_the_giant_fire_beetle_fractional_cr(self):
        beetle = VERMIN['giant-fire-beetle']
        self.assertEqual((beetle['hitDiceText'], beetle['challengeRating']),
                         ('1d8 (4 hp)', 1 / 3))
        self.assertEqual(beetle['grappleBonus'], -4)  # BAB 0, Str 0, Small -4

    def test_the_tiny_monstrous_spider_half_die(self):
        spider = VERMIN['tiny-monstrous-spider']
        self.assertEqual(spider['hitDiceText'], '1/2 d8 (2 hp)')
        self.assertEqual((spider['hitDice'], spider['hitDiceFraction']), (1, 0.5))
        self.assertEqual((spider['spaceFt'], spider['reachFt']), (2.5, 0))
        self.assertEqual(spider['grappleBonus'], -12)  # BAB 0, Str -4, Tiny -8
        self.assertEqual(spider['challengeRating'], 1 / 4)

    def test_the_locust_swarm_en_dash_hit_dice(self):
        swarm = VERMIN['locust-swarm']
        # The file writes the negative bonus with an en dash; the verbatim
        # text keeps it and the average parses through it.
        self.assertEqual(swarm['hitDiceText'], '6d8–6 (21 hp)')
        self.assertEqual(swarm['averageHitPoints'], 21)
        # The sheet's '10 ft (4 squares)./5 ft.' Space/Reach annotation is a
        # squares note, not a trailing note: space 10, reach 0, no note.
        self.assertEqual((swarm['spaceFt'], swarm['reachFt']), (10, 0))

    def test_the_swarms_carry_no_grapple(self):
        for creature_id in SWARMS:
            self.assertIsNone(VERMIN[creature_id]['grappleBonus'], creature_id)
            self.assertIn('swarm', VERMIN[creature_id]['classification'].lower(), creature_id)

    def test_the_scorpion_grapples_use_the_improved_grab_rule(self):
        """Improved grab lets a monstrous scorpion use the better of its Str
        or Dex modifier for grapples; the SRD's printed grapples take Dex
        where it beats Str (the tiny scorpion's '+0/-8' = BAB 0, Dex +0,
        Tiny -8, not the Str formula's -12). The ladder is exempt from the
        Str-formula census for that recorded rule."""
        tiny = VERMIN['tiny-monstrous-scorpion']
        self.assertEqual((tiny['baseAttackBonus'], tiny['grappleBonus']), (0, -8))
        self.assertIn('+0/–8', tiny['statBlockText'])

    def test_the_swarm_weapon_damage_immunity(self):
        # The Fine-swarm trait: the centipede, locust, and spider swarms
        # print 'immune to weapon damage' (typed as an immunity tag); the
        # mirror omits it from the spider swarm's row — the sheet matches the
        # official swarm listing. The ruin swarm's official row omits it.
        for creature_id in ('centipede-swarm', 'locust-swarm', 'spider-swarm'):
            self.assertIn('immune to weapon damage',
                          VERMIN[creature_id]['specialQualityNames'], creature_id)
            self.assertEqual(VERMIN[creature_id]['immunities'], ['weapon damage'],
                             creature_id)
        self.assertNotIn('immune to weapon damage', VERMIN['ruin-swarm']['specialQualityNames'])
        self.assertEqual(VERMIN['ruin-swarm']['immunities'], [])

    def test_the_devastation_beetle_web_verified_pins(self):
        """The sheet's value errors were fixed against d20srd.org's epic
        section: Fort +84 (not the third-party copy's +82), Jump +31, the
        grapple +96/+128 (not the mirror's +126), and the AC without the
        third-party touch/flat-footed suffix (the official epic section
        prints none, and the copies' derived figures are wrong)."""
        beetle = VERMIN['devastation-beetle']
        self.assertEqual(beetle['hitDiceText'], '128d8+2,304 (2,880 hp)')
        self.assertEqual(beetle['averageHitPoints'], 2880)
        self.assertEqual(beetle['armorClass'], 72)
        self.assertIsNone(beetle['touchAc'])
        self.assertIsNone(beetle['flatFootedAc'])
        self.assertEqual((beetle['fort'], beetle['ref'], beetle['will']), (84, 52, 42))
        self.assertEqual(beetle['skillsText'], 'Jump +31, Listen +0, Spot +0')
        self.assertEqual(beetle['baseAttackBonus'], 96)
        self.assertEqual(beetle['grappleBonus'], 128)  # official page and formula
        self.assertEqual(beetle['spellResistance'], 60)
        self.assertEqual(beetle['damageReduction'], dict(amount=20, damageType='–', kind='extraordinary'))
        self.assertEqual(beetle['challengeRating'], 50)

    def test_the_devastation_centipede_keeps_the_srd_off_by_one_grapple(self):
        """The SRD's own line is '+96/+128' where the progression gives +125
        (BAB +96, Str 33 +13, Colossal +16) — recorded verbatim, like the
        hoary steed's Base Attack."""
        centipede = VERMIN['devastation-centipede']
        self.assertEqual((centipede['baseAttackBonus'], centipede['grappleBonus']), (96, 128))
        self.assertIn('+96/+128', centipede['statBlockText'])
        self.assertEqual(centipede['abilityScores']['str'], 33)

    def test_the_devastation_spider_grapple_follows_the_formula(self):
        spider = VERMIN['devastation-spider']
        self.assertEqual((spider['baseAttackBonus'], spider['grappleBonus']), (96, 125))
        self.assertEqual(spider['challengeRating'], 41)
        self.assertEqual(spider['averageHitPoints'], 1856)
        self.assertIn('Jump +25 (+39)', spider['skillsText'])

    def test_the_epic_acs_print_no_touch_or_flat_footed(self):
        for creature_id in ('devastation-beetle', 'devastation-centipede',
                            'devastation-scorpion', 'devastation-spider'):
            record = VERMIN[creature_id]
            self.assertIsNone(record['touchAc'], creature_id)
            self.assertIsNone(record['flatFootedAc'], creature_id)


class CensusTest(unittest.TestCase):
    """Every block runs: average Hit Points and the vermin's 3/4 Base Attack
    Bonus — with the swarms' None grapples and the devastation centipede's
    SRD-verbatim +128 as the recorded exceptions."""

    def test_every_average_hit_point_matches_the_dice(self):
        for creature_id, record in VERMIN.items():
            hit_dice, sides, bonus, hp, fraction = (record['hitDice'], record['hitDieSize'],
                                                    record['hitDiceBonus'], record['averageHitPoints'],
                                                    record['hitDiceFraction'])
            scale = fraction if fraction else 1
            expected = math.floor(hit_dice * (sides + 1) / 2 * scale
                                  + (int(bonus) if bonus else 0))
            self.assertEqual(hp, expected, creature_id)

    def test_every_base_attack_bonus_follows_the_vermin_progression(self):
        for creature_id, record in VERMIN.items():
            self.assertEqual(record['baseAttackBonus'],
                             math.floor(record['hitDice'] * 3 / 4), creature_id)

    def test_every_grapple_bonus_follows_the_formula(self):
        # Scorpions are exempt through the improved-grab better-of-Str/Dex
        # rule (their SRD grapples take Dex where it beats Str); the
        # devastation centipede keeps the SRD's own off-by-one line verbatim.
        for creature_id, record in VERMIN.items():
            if (creature_id in SWARMS or creature_id == 'devastation-centipede'
                    or creature_id.endswith('-monstrous-scorpion')):
                continue
            expected = (record['baseAttackBonus']
                        + (record['abilityScores']['str'] - 10) // 2
                        + GRAPPLE_SIZE[record['sizeId']])
            self.assertEqual(record['grappleBonus'], expected, creature_id)


class SummonResolutionTest(unittest.TestCase):
    """The summon lists' vermin entries resolve against verminById."""

    def test_the_vermin_entries_resolve(self):
        from tools.summon_creatures import resolve_summon_entry
        for name, creature_id in (
                ('Celestial giant bee', 'giant-bee'),
                ('Celestial giant bombardier beetle', 'giant-bombardier-beetle'),
                ('Celestial giant fire beetle', 'giant-fire-beetle'),
                ('Celestial giant stag beetle', 'giant-stag-beetle'),
                ('Fiendish giant praying mantis', 'giant-praying-mantis'),
                ('Fiendish monstrous centipede, Medium', 'medium-monstrous-centipede'),
                ('Fiendish monstrous centipede, Colossal', 'colossal-monstrous-centipede'),
                ('Fiendish monstrous scorpion, Medium', 'medium-monstrous-scorpion'),
                ('Fiendish monstrous scorpion, Gargantuan', 'gargantuan-monstrous-scorpion'),
                ('Fiendish monstrous spider, Medium', 'medium-monstrous-spider'),
                ('Fiendish monstrous spider, Huge', 'huge-monstrous-spider'),
                ('Fiendish monstrous spider, Colossal', 'colossal-monstrous-spider')):
            resolution = resolve_summon_entry(CORE, name)
            option = resolution['options'][0]
            self.assertEqual(option['registry'], 'verminById', name)
            self.assertEqual(option['creatureId'], creature_id, name)
            expected_template = 'fiendish-creature' if name.startswith('Fiendish') \
                else 'celestial-creature'
            self.assertEqual(option['templateId'], expected_template, name)

    def test_the_templated_mindless_vermin_follow_the_template_rules(self):
        from tools.summon_creatures import resolve_summon_entry
        # The fiendish template raises the mindless Int (None) to its
        # minimum of 3, caps the smite damage at the typed maximum of +20
        # (the colossus has 24 HD), and the SR band tops at 25.
        colossus = resolve_summon_entry(CORE, 'Fiendish monstrous centipede, Colossal')
        applied = colossus['options'][0]['applied']['applied']
        self.assertEqual(applied['intelligenceFloor'], 3)
        self.assertEqual(applied['smite']['damage'], 20)
        self.assertEqual(applied['spellResistance'], 25)
        self.assertEqual(applied['typeAfterTemplate'], 'magical-beast')
        bee = resolve_summon_entry(CORE, 'Celestial giant bee')
        applied = bee['options'][0]['applied']['applied']
        self.assertEqual(applied['smite']['damage'], 3)  # 3 HD, below the cap
        self.assertEqual(applied['spellResistance'], 8)

    def test_the_girallon_pair_resolved_closed_the_frontier(self):
        """The DM's girallon transcription (ANIMALS.txt, 2026-12-05) closed
        the summon frontier: both entries resolve through animalsById."""
        from tools.summon_creatures import resolve_summon_entry
        for name in ('Girallon', 'Fiendish girallon'):
            resolution = resolve_summon_entry(CORE, name)
            self.assertEqual(resolution['options'][0]['registry'], 'animalsById', name)
            self.assertEqual(resolution['options'][0]['creatureId'], 'girallon', name)


if __name__ == '__main__':
    unittest.main()
