"""The shared transcribed-statblock parser (`statblock_file`), tested on
synthetic corpora.

The parser is the one machinery behind OUTSIDERS.txt, ANIMALS.txt, and
FEY.txt; these tests pin each structural rule on small fixture text so a
regression cannot quietly swallow one file's shape: the doubled title lines
absorb into their blocks, the three group-intro signatures (a COMBAT
header, the fey pasted-header artifact, the family-named intro), restatement
dedupe (exact and pluralized titles), the fail-closed mismatch, and the
numeric tolerances the transcription actually uses.
"""
import unittest

try:
    from . import statblock_file
except ImportError:
    import statblock_file


HEADER = ('FIXTURE\n\nSome shared intro prose.\nFeatures\n\nThe features prose.\n\n'
          'Traits\n\nThe traits prose.\n\n')

BLOCK = """TEST CREATURE
Size/Type:\tMedium Animal
Hit Dice:\t2d8+4 (13 hp)
Initiative:\t+1
Speed:\t30 ft. (6 squares)
Armor Class:\t13 (+1 Dex, +2 natural), touch 11, flat-footed 12
Base Attack/Grapple:\t+1/+3
Attack:\tBite +3 melee (1d6+2)
Full Attack:\tBite +3 melee (1d6+2)
Space/Reach:\t5 ft./5 ft.
Special Attacks:\t—
Special Qualities:\tLow-light vision, scent
Saves:\tFort +5, Ref +3, Will +1
Abilities:\tStr 14, Dex 13, Con 14, Int 2, Wis 13, Cha 6
Skills:\tListen +5, Spot +5
Feats:\tAlertness
Environment:\tAny land
Organization:\tSolitary
Challenge Rating:\t1
Treasure:\tNone
Alignment:\tAlways neutral
Advancement:\t3-4 HD (Medium)
Level Adjustment:\t—
"""

BALEEN = """BALEEN WHALE
\tBaleen Whale
Size/Type:\tGargantuan Animal
Hit Dice:\t12d8+78 (132 hp)
Initiative:\t+1
Speed:\tSwim 40 ft.
Armor Class:\t16 (–4 size, +6 natural), touch 8, flat-footed 12
Base Attack/Grapple:\t+9/+33
Attack:\tTail slap +16 melee (2d6+9)
Full Attack:\tTail slap +16 melee (2d6+9)
Space/Reach:\t20 ft./10 ft.
Special Attacks:\t—
Special Qualities:\tBlindsight, low-light vision
Saves:\tFort +15, Ref +5, Will +5
Abilities:\tStr 29, Dex 12, Con 25, Int 2, Wis 13, Cha 6
Skills:\tListen +12, Spot +7, Swim +17
Feats:\tAlertness, Endurance, Iron Will, Toughness (2)
Environment:\tAny aquatic
Organization:\tSolitary or pair
Challenge Rating:\t6
Treasure:\tNone
Alignment:\tAlways neutral
Advancement:\t13-24 HD (Gargantuan)
Level Adjustment:\t—
"""

STEED = """Hoary Steed
\tHoary Steed
Size/Type:\tLarge Magical Beast (Cold)
Hit Dice:\t12d10+36 (102 hp)
Initiative:\t+8 (+4 Dex, +4 Improved Initiative)
Speed:\t40 ft., fly 90 ft. (good)
Armor Class:\t23 (–1 size, +4 Dex, +10 natural), touch 13, flat-footed 17
Base Attack/Grapple:\t+12/+22
Attack:\t—
Full Attack:\t2 hooves +17 (3d6+6) melee, bite +15 (5d8+3) melee
Space/Reach:\t10 ft./5 ft.
Special Attacks:\t
Special Qualities:\tCold immunity, fire vulnerability, air walk, misty breath, SR 20, DR 5/magic and cold iron
Saves:\tFort +11, Ref +12, Will +5
Abilities:\tStr 22, Dex 18, Con 17, Int 6, Wis 13, Cha 14
Skills:\tJump +10, Listen +8, Spot +13
Feats:\tAlertness, Endurance
Environment:\tAny cold
Organization:\tSolitary (with rider)
Challenge Rating:\t9
Treasure:\tNone
Alignment:\tAlways neutral evil
Advancement:\t13-24 HD (Large)
Level Adjustment:\t—
"""


def bare_block(title_line=BLOCK.splitlines()[0], **overrides):
    """One stat block, no file header; overrides rewrite labeled lines by
    their `Label:` prefix."""
    lines = BLOCK.splitlines()
    lines[0] = title_line
    for index, line in enumerate(lines):
        for prefix, replacement in overrides.items():
            if line.startswith(prefix):
                lines[index] = replacement
    return '\n'.join(lines) + '\n'


def parse(text):
    """Parse a synthetic transcribed file; `lines` is injected, no disk."""
    return statblock_file.catalog('FIXTURE.txt', lambda file_name: text.splitlines())


class TitleAbsorptionTest(unittest.TestCase):
    """A doubled title line belongs to its block, not to the previous one."""

    def test_the_caps_twin_absorbs_into_the_block(self):
        text = HEADER + bare_block() + '\n' + BALEEN
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(creatures), ['baleen-whale', 'test-creature'])
        self.assertEqual(creatures['baleen-whale']['name'], 'Baleen Whale')
        self.assertTrue(creatures['baleen-whale']['statBlockText'].startswith('BALEEN WHALE'))
        self.assertFalse(creatures['test-creature']['statBlockText'].endswith('BALEEN WHALE'))
        self.assertEqual(shared['duplicates'], [])

    def test_the_mixed_case_twin_absorbs_into_the_block(self):
        text = HEADER + bare_block() + '\n' + STEED
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(creatures), ['hoary-steed', 'test-creature'])
        self.assertEqual(creatures['hoary-steed']['name'], 'Hoary Steed')
        self.assertEqual(creatures['hoary-steed']['immunities'], ['cold'])
        self.assertEqual(creatures['hoary-steed']['vulnerabilities'], ['fire'])
        self.assertEqual(creatures['hoary-steed']['spellResistance'], 20)
        self.assertEqual(creatures['hoary-steed']['damageReduction'],
                         dict(amount=5, damageType='magic and cold iron',
                              kind='supernatural'))


class GroupIntroTest(unittest.TestCase):
    """The three signatures that open a group-intro section."""

    def test_a_combat_header_opens_a_section(self):
        text = HEADER + 'DINOSAUR\n\nDinosaurs come in many sizes.\nCOMBAT\n\nThey overrun.\n\n' \
            + bare_block(title_line='DEINONYCHUS', **{'Advancement:': 'Advancement:\t5-8 HD (Medium)'})
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(sections), ['dinosaur'])
        self.assertEqual(sections['dinosaur']['name'], 'DINOSAUR')
        self.assertEqual(sections['dinosaur']['text'],
                         'Dinosaurs come in many sizes.\nCOMBAT\n\nThey overrun.')
        self.assertEqual(sorted(creatures), ['deinonychus'])

    def test_the_pasted_combat_header_opens_a_section(self):
        text = HEADER + 'SPRITE\n\nSprites are reclusive fey. They protect their homelands. Combat\n\n' \
            'Sprites fight with spell-like abilities.\n\n' \
            + bare_block(title_line='GRIG', **{'Challenge Rating:': 'Challenge Rating:\t2'})
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(sections), ['sprite'])
        self.assertEqual(sections['sprite']['name'], 'SPRITE')
        self.assertTrue(sections['sprite']['text'].endswith('fight with spell-like abilities.'))

    def test_a_family_intro_without_combat_opens_a_section(self):
        text = HEADER + 'WHALE\n\nSome varieties of these seagoing mammals are huge.\n\n' \
            'Hold Breath (Ex): A whale can hold its breath.\n\n' \
            'BALEEN WHALE\n' + BALEEN
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(sections), ['whale'])
        self.assertIn('Hold Breath (Ex)', sections['whale']['text'])
        self.assertEqual(sorted(creatures), ['baleen-whale'])

    def test_a_prose_subsection_inside_a_block_stays_in_the_block(self):
        text = HEADER + bare_block(**{'Level Adjustment:': 'Level Adjustment:\t—\n\n'
                                                            'AS CHARACTERS\n\nRacial traits prose.\n\n'
                                                            '    +2 Dexterity.\n'})
        shared, sections, creatures = parse(text)
        self.assertEqual(sections, {})
        self.assertIn('AS CHARACTERS', creatures['test-creature']['statBlockText'])


class RestatementDedupeTest(unittest.TestCase):
    """Duplicated blocks collapse when their stats agree and fail closed
    when they do not; a pluralized restatement title still collapses."""

    def test_identical_restated_blocks_collapse(self):
        restatement = bare_block()
        text = (HEADER + bare_block() + '\nSPRITE\n\nSprites are reclusive fey. '
                'They protect their homelands. Combat\n\nSprites fight with spell-like '
                'abilities.\n\n' + restatement)
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(creatures), ['test-creature'])
        self.assertEqual([(d['title'], d['duplicateOfId']) for d in shared['duplicates']],
                         [('Test Creature', 'test-creature')])
        self.assertEqual(sorted(sections), ['sprite'])

    def test_a_pluralized_restatement_title_collapses(self):
        text = HEADER + bare_block() + '\n' + bare_block(title_line='TEST CREATURES')
        shared, sections, creatures = parse(text)
        self.assertEqual(sorted(creatures), ['test-creature'])
        self.assertEqual([(d['title'], d['duplicateOfId']) for d in shared['duplicates']],
                         [('Test Creatures', 'test-creature')])

    def test_a_differing_restatement_fails_closed(self):
        text = HEADER + bare_block() + '\n' + bare_block(
            **{'Armor Class:': 'Armor Class:\t17 (+1 Dex, +6 natural), touch 11, flat-footed 12'})
        with self.assertRaisesRegex(ValueError, 'differs from its earlier stats'):
            parse(text)


class NumericToleranceTest(unittest.TestCase):
    """The transcription's numeric forms parse without rewriting the text."""

    def test_footnote_asterisks_strip_off_the_grapple(self):
        shared, sections, creatures = parse(
            HEADER + bare_block(**{'Base Attack/Grapple:': 'Base Attack/Grapple:\t+2/+8*'}))
        self.assertEqual(creatures['test-creature']['grappleBonus'], 8)
        self.assertIn('+2/+8*', creatures['test-creature']['statBlockText'])

    def test_fractional_challenge_ratings_parse(self):
        shared, sections, creatures = parse(
            HEADER + bare_block(**{'Challenge Rating:': 'Challenge Rating:\t1/2'}))
        self.assertEqual(creatures['test-creature']['challengeRating'], 0.5)
        self.assertEqual(creatures['test-creature']['challengeRatingText'], '1/2')

    def test_en_dash_negatives_parse(self):
        shared, sections, creatures = parse(
            HEADER + bare_block(**{'Initiative:': 'Initiative:\t–1'}))
        self.assertEqual(creatures['test-creature']['initiative'], -1)
        self.assertEqual(creatures['test-creature']['initiativeText'], '–1')

    def test_parenthetical_true_names_become_alternate_names(self):
        shared, sections, creatures = parse(
            HEADER + bare_block(title_line='TEST DEVIL (HAMATULA)'))
        self.assertEqual(creatures['test-devil']['name'], 'Test Devil')
        # The parenthetical true name stays verbatim, exactly as the
        # committed outsider records carry it ('HAMATULA', not 'Hamatula').
        self.assertEqual(creatures['test-devil']['alternateName'], 'HAMATULA')

    def test_subtype_lists_stay_optional(self):
        shared, sections, creatures = parse(HEADER + bare_block())
        self.assertEqual(creatures['test-creature']['subtypes'], [])

    def test_hit_point_averages_round_down_the_fractional_die(self):
        shared, sections, creatures = parse(
            HEADER + bare_block(**{'Hit Dice:': 'Hit Dice:\t1/2 d6+1 (2 hp)'}))
        self.assertEqual(creatures['test-creature']['hitDice'], 1)
        self.assertEqual(creatures['test-creature']['hitDiceFraction'], 0.5)
        self.assertEqual(creatures['test-creature']['averageHitPoints'], 2)


if __name__ == '__main__':
    unittest.main()
