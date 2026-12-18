"""ELEMENTALS.txt wired into the canon: the 24 transcribed stat blocks, the
shared Features/Traits prose, the per-element combat prose with its size
tables, and the summon-list resolver that ties entries to blocks."""
import json
import unittest

from tools.elementals import catalog, FILE
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.summon_creatures import resolve_summon_entry, resolve_summon_list
from tools.organize_core import canon_path

CORE = load_core()


def corpus_lines(_file=FILE):
    return canon_path(FILE).read_text(encoding='utf-8').splitlines()


def load_catalog():
    return catalog(corpus_lines)


class ElementalCatalogTest(unittest.TestCase):
    """All 24 blocks parse with their fields, prose, and recorded anomalies."""

    @classmethod
    def setUpClass(cls):
        cls.shared, cls.sections, cls.creatures = load_catalog()

    def test_all_twenty_four_classic_blocks_parse_under_the_established_ids(self):
        classic = {key: record for key, record in self.creatures.items() if record['sizeRank']}
        self.assertEqual(len(classic), 24)
        self.assertEqual(len(self.creatures), 29)
        for element in ('air', 'earth', 'fire', 'water'):
            for size in ('small', 'medium', 'large', 'huge', 'greater', 'elder'):
                self.assertIn(f'{element}-elemental-{size}', classic)
        # The id convention matches the corpus's existing improved-familiar
        # option for the small elementals.
        self.assertIn('air-elemental-small',
                      CORE['companions']['improvedFamiliarOptionsById'])

    def test_the_appended_named_creatures_parse_with_their_ids(self):
        self.assertEqual(sorted(key for key, record in self.creatures.items()
                                if not record['sizeRank']),
                         ['belker', 'crysmal', 'invisible-stalker', 'magmin', 'thoqqua'])

    def test_prose_verified_small_air_elemental(self):
        rec = self.creatures['air-elemental-small']
        self.assertEqual(rec['name'], 'Air Elemental, Small')
        self.assertEqual((rec['sizeId'], rec['sizeRank']), ('small', 'small'))
        self.assertEqual(rec['hitDiceText'], '2d8 (9 hp)')
        self.assertEqual((rec['hitDice'], rec['averageHitPoints']), (2, 9))
        self.assertEqual(rec['initiative'], 7)
        self.assertEqual((rec['flySpeedFt'], rec['landSpeedFt']), (100, 0))
        self.assertEqual((rec['armorClass'], rec['touchAc'], rec['flatFootedAc']),
                         (17, 14, 14))
        self.assertEqual((rec['baseAttackBonus'], rec['grappleBonus']), (1, -3))
        self.assertEqual((rec['spaceFt'], rec['reachFt']), (5, 5))
        self.assertEqual((rec['fort'], rec['ref'], rec['will']), (0, 6, 0))
        self.assertEqual(rec['abilityScores'],
                         dict(str=10, dex=17, con=10, int=4, wis=11, cha=11))
        self.assertEqual(rec['challengeRating'], 1)
        self.assertEqual(rec['specialAttackNames'], ['Air mastery', 'whirlwind'])
        self.assertEqual(rec['meleeAttack'],
                         dict(count=1, name='slam', attackBonus=5, damageText='1d4'))
        self.assertEqual(rec['advancementText'], '3 HD (Small)')
        self.assertEqual(rec['improvedFamiliarOptionId'], 'air-elemental-small')

    def test_prose_verified_greater_air_and_elder_water(self):
        greater_air = self.creatures['air-elemental-greater']
        self.assertEqual(greater_air['challengeRating'], 9)
        self.assertEqual(greater_air['hitDiceText'], '21d8+84 (178 hp)')
        elder_water = self.creatures['water-elemental-elder']
        self.assertEqual(elder_water['challengeRating'], 11)
        self.assertEqual(elder_water['hitDiceText'], '24d8+120 (228 hp)')

    def test_every_classic_block_is_an_extraplanar_elemental_with_neutral_alignment(self):
        for cid, rec in self.creatures.items():
            if not rec['sizeRank']:
                continue
            self.assertEqual(rec['typeAfterTemplate'], 'elemental', cid)
            self.assertEqual(rec['subtypes'], [rec['element'], 'extraplanar'], cid)
            self.assertEqual(rec['alignmentText'], 'Usually neutral', cid)
            self.assertEqual(rec['environment'], f'Elemental Plane of {rec["element"].title()}',
                             cid)
            self.assertIsNone(rec['levelAdjustment'], cid)
            self.assertIn('elemental traits', rec['specialQualityNames'], cid)
            self.assertTrue(any(name.lower().startswith('darkvision')
                                for name in rec['specialQualityNames']), cid)

    def test_size_rank_versus_size_type_line(self):
        # Greater and Elder elementals stat out as Huge on their Size/Type
        # line; the rank comes from the name.
        for element in ('air', 'earth', 'fire', 'water'):
            for rank in ('greater', 'elder'):
                rec = self.creatures[f'{element}-elemental-{rank}']
                self.assertEqual(rec['sizeId'], 'huge', rec['id'])
                self.assertEqual(rec['sizeRank'], rank, rec['id'])
            rec = self.creatures[f'{element}-elemental-huge']
            self.assertEqual((rec['sizeId'], rec['sizeRank']), ('huge', 'huge'))

    def test_doubled_comma_ac_lines_were_fixed_to_the_single_comma(self):
        # The earth and water transcriptions carried ",, touch" in every
        # armor class line — a transcription artifact the SRD audit fixed
        # to the single comma of the official SRD text. The parser reads
        # the numbers either way and keeps the verbatim text.
        for cid, rec in self.creatures.items():
            self.assertNotIn(',, ', rec['armorClassText'], cid)
        elder_water = self.creatures['water-elemental-elder']
        self.assertIn('23 (–2 size, +6 Dex, +9 natural), touch 14, flat-footed 17',
                      elder_water['armorClassText'])
        self.assertEqual((elder_water['armorClass'], elder_water['touchAc'],
                          elder_water['flatFootedAc']), (23, 14, 17))
        # The appendix blocks the DM added afterwards must not bleed into the
        # last classic block.
        self.assertNotIn('BELKER', elder_water['statBlockText'])
        self.assertIn('Level Adjustment:\t—', elder_water['statBlockText'])

    def test_the_elder_water_block_title_is_verbatim_all_caps(self):
        rec = self.creatures['water-elemental-elder']
        self.assertEqual(rec['statBlockText'].splitlines()[0], 'ELDER')

    def test_the_large_air_full_attack_transcription_correction(self):
        # "+2 slams +12 melee" was a one-character transcription slip (the
        # block's own Attack line reads "Slam +12 melee"; large elementals
        # have two slams). Fixed in the corpus per the transcription-fix
        # rule and recorded in CANON-AUDIT.md.
        text = canon_path(FILE).read_text(encoding='utf-8')
        self.assertNotIn('+2 slams', text)
        self.assertIn('Full Attack:\t2 slams +12 melee (2d6+2)', text)
        rec = self.creatures['air-elemental-large']
        self.assertEqual(rec['fullAttack'],
                         dict(count=2, name='slams', attackBonus=12, damageText='2d6+2'))

    def test_shared_features_and_traits_prose(self):
        text = self.shared['traitsText']
        for phrase in ('Not subject to critical hits or flanking',
                       'Spells that restore souls to their bodies',
                       'Proficient with natural weapons only',
                       'do not eat, sleep, or breathe',
                       'Darkvision out to 60 feet',
                       'limited wish, wish, miracle, or true resurrection'):
            self.assertIn(phrase, text, phrase)
        self.assertIn('8-sided Hit Dice', self.shared['featuresText'])
        self.assertIn('Base attack bonus equal to 3/4 total Hit Dice (as cleric)',
                      self.shared['featuresText'])
        self.assertEqual(self.shared['source']['file'], FILE)

    def test_air_whirlwind_table(self):
        table = self.sections['air']['sizeTableBySize']
        self.assertEqual([table[s]['saveDc'] for s in
                          ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')],
                         [11, 13, 16, 22, 25, 28])
        self.assertEqual([table[s]['damage'] for s in
                          ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')],
                         ['1d4', '1d6', '2d6', '2d8', '2d8', '2d8'])
        self.assertEqual([table[s]['heightText'] for s in
                          ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')],
                         ['4 ft.', '8 ft.', '16 ft.', '32 ft.', '36 ft.', '40 ft.'])
        self.assertEqual(table['Small']['formHeightText'], '10–20 ft.')
        self.assertEqual(table['Elder']['formHeightText'], '10–60 ft.')

    def test_fire_burn_table(self):
        table = self.sections['fire']['sizeTableBySize']
        self.assertEqual([table[s]['saveDc'] for s in
                          ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')],
                         [11, 14, 17, 22, 24, 26])
        self.assertEqual([table[s]['weightText'] for s in
                          ('Small', 'Medium', 'Large')], ['1 lb.', '2 lb.', '4 lb.'])

    def test_earth_table_has_height_and_weight(self):
        table = self.sections['earth']['sizeTableBySize']
        self.assertEqual(table['Elder'],
                         dict(heightText='40 ft.', weightText='60,000 lb.'))
        self.assertEqual(table['Large']['weightText'], '6,000 lb.')

    def test_water_vortex_table(self):
        table = self.sections['water']['sizeTableBySize']
        self.assertEqual([table[s]['saveDc'] for s in
                          ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder')],
                         [13, 15, 19, 25, 28, 31])
        self.assertEqual(table['Huge']['weightText'], '18,000 lb.')

    def test_element_sections_carry_combat_prose(self):
        for element in ('air', 'earth', 'fire', 'water'):
            section = self.sections[element]
            self.assertTrue(section['combatText'], element)
            self.assertEqual(section['source']['file'], FILE)


class AppendixElementalsTest(unittest.TestCase):
    """The named elemental creatures the DM appended after the six
    size-rank sections: belker, crysmal, invisible stalker, magmin,
    thoqqua."""

    @classmethod
    def setUpClass(cls):
        _, _, cls.creatures = load_catalog()

    def test_belker(self):
        rec = self.creatures['belker']
        self.assertEqual((rec['name'], rec['element']), ('Belker', 'air'))
        self.assertEqual(rec['subtypes'], ['air', 'extraplanar'])
        self.assertEqual(rec['hitDiceText'], '7d8+7 (38 hp)')
        self.assertEqual(rec['challengeRating'], 6)
        self.assertEqual(rec['alignmentText'], 'Usually neutral evil')
        self.assertEqual(rec['meleeAttack'],
                         dict(count=1, name='wing', attackBonus=9, damageText='1d6+2'))
        # The three-weapon Full Attack routine stays verbatim, flagged, not
        # parsed into a weapon record.
        self.assertIsNone(rec['fullAttack'])
        self.assertTrue(rec['fullAttackMultiweapon'])
        self.assertIn('2 wings +9 melee (1d6+2) and bite +4 melee (1d4+1) '
                      'and 2 claws +4 melee (1d3+1)', rec['fullAttackText'])

    def test_crysmal(self):
        rec = self.creatures['crysmal']
        self.assertEqual(rec['subtypes'], ['earth', 'psionic'])
        self.assertIsNone(rec['sizeRank'])
        self.assertEqual(rec['environment'], 'Underground')
        self.assertEqual(rec['alignmentText'], 'Any lawful')
        self.assertEqual(rec['treasure'], 'Double goods (gems only)')
        self.assertEqual(rec['challengeRating'], 3)
        self.assertEqual(rec['meleeAttack'],
                         dict(count=1, name='sting', attackBonus=7, damageText='1d3+3'))
        self.assertEqual(rec['burrowSpeedFt'], 20)
        # Not one of the corpus's improved-familiar small elementals.
        self.assertNotIn('improvedFamiliarOptionId', rec)

    def test_invisible_stalker(self):
        rec = self.creatures['invisible-stalker']
        self.assertEqual(rec['name'], 'Invisible Stalker')
        self.assertEqual(rec['challengeRating'], 7)
        # The em-dash Special Attacks line parses as an empty list.
        self.assertEqual(rec['specialAttackNames'], [])
        self.assertEqual(rec['fullAttack'],
                         dict(count=2, name='slams', attackBonus=10, damageText='2d6+4'))

    def test_magmin(self):
        rec = self.creatures['magmin']
        self.assertEqual(rec['element'], 'fire')
        self.assertEqual(rec['alignmentText'], 'Always chaotic neutral')
        # The touch-or-slam alternative line stays verbatim, flagged.
        self.assertIsNone(rec['meleeAttack'])
        self.assertTrue(rec['attackAlternatives'])
        self.assertIn('Burning touch +4 melee touch (1d8 fire plus combustion) '
                      'or slam +4 melee (1d3+3 plus combustion)', rec['attackText'])

    def test_thoqqua(self):
        rec = self.creatures['thoqqua']
        # Three subtypes on the Size/Type line, parsed verbatim.
        self.assertEqual(rec['subtypes'], ['earth', 'extraplanar', 'fire'])
        self.assertEqual(rec['challengeRating'], 2)
        self.assertEqual(rec['meleeAttack'],
                         dict(count=1, name='slam', attackBonus=4,
                              damageText='1d6+3 plus 2d6 fire'))
        self.assertEqual(rec['burrowSpeedFt'], 20)

    def test_appendix_blocks_carry_their_prose_and_sources(self):
        for cid in ('belker', 'crysmal', 'invisible-stalker', 'magmin', 'thoqqua'):
            rec = self.creatures[cid]
            self.assertIn('COMBAT', rec['statBlockText'], cid)
            self.assertTrue(rec['statBlockText'].splitlines()[1].endswith(
                rec['classification']), cid)
            self.assertEqual(rec['source']['file'], FILE, cid)
            self.assertIsNone(rec['levelAdjustment'], cid)


class SummonEntryResolutionTest(unittest.TestCase):
    """Summon-list entries resolve to the transcribed elemental blocks, the
    companion blocks, or the improved-familiar blocks, applying the
    celestial/fiendish template where the name calls for one."""

    @classmethod
    def setUpClass(cls):
        cls.companions = CORE['companions']

    def test_elemental_any_entries_resolve_to_the_four_kinds(self):
        for size in ('Small', 'Medium', 'Large', 'Huge', 'Greater', 'Elder'):
            resolved = resolve_summon_entry(CORE, f'Elemental, {size} (any)')
            ids = [option['creatureId'] for option in resolved['options']]
            self.assertEqual(ids, [f'{element}-elemental-{size.lower()}'
                                   for element in ('air', 'earth', 'fire', 'water')],
                             size)
            self.assertTrue(all(option['templateId'] is None
                                for option in resolved['options']), size)

    def test_the_huge_entry_does_not_pull_greater_or_elder(self):
        # Greater and Elder stat as Huge; the lists' "Huge (any)" entry must
        # not silently cover six blocks.
        resolved = resolve_summon_entry(CORE, 'Elemental, Huge (any)')
        self.assertEqual(len(resolved['options']), 4)

    def test_companion_blocks_apply_the_template(self):
        resolved = resolve_summon_entry(CORE, 'Celestial dog')
        option, = resolved['options']
        self.assertEqual((option['registry'], option['creatureId']),
                         ('creaturesById', 'dog'))
        self.assertEqual(option['applied']['applied']['smite']['damage'], 1)
        resolved = resolve_summon_entry(CORE, 'Fiendish raven')
        option, = resolved['options']
        applied = option['applied']['applied']
        # ¼d8 counts as one Hit Die for template math, and the fraction is
        # recorded.
        self.assertTrue(applied['fractionalHitDice'])
        self.assertEqual(applied['spellResistance'], 6)
        self.assertEqual(applied['smite']['damage'], 1)

    def test_mindless_improved_familiar_blocks_apply_the_template(self):
        resolved = resolve_summon_entry(CORE, 'Fiendish monstrous scorpion, Small')
        option, = resolved['options']
        self.assertEqual(option['registry'], 'improvedFamiliarOptionsById')
        applied = option['applied']['applied']
        self.assertEqual(applied['intelligenceFloor'], 3)
        self.assertEqual(applied['alignment'], 'neutral evil')
        self.assertEqual(applied['spellResistance'], 6)

    def test_aliased_and_suffixed_entry_names_resolve(self):
        for entry, creature_id in (('Celestial black bear', 'bear-black'),
                                   ('Celestial giant eagle', 'eagle-giant'),
                                   ('Fiendish giant crocodile', 'crocodile-giant'),
                                   ('Elasmosaurus1 (dinosaur)', 'dinosaur-elasmosaurus'),
                                   ('Shark, Large1 (animal)', 'shark-large'),
                                   ('Whale, orca1 (animal)', 'whale-orca')):
            resolved = resolve_summon_entry(CORE, entry)
            option, = resolved['options']
            self.assertEqual(option['creatureId'], creature_id, entry)

    def test_the_mephit_entry_resolves_to_the_ten_corpus_blocks(self):
        resolved = resolve_summon_entry(CORE, 'Mephit (any)')
        self.assertEqual(len(resolved['options']), 10)
        self.assertTrue(all(option['registry'] == 'improvedFamiliarOptionsById'
                            for option in resolved['options']))

    def test_ungated_failures_fail_closed(self):
        # The frontier is closed (208 of 208), so this pins the resolver's
        # never-invent behavior on a name no registry carries.
        with self.assertRaisesRegex(ValueError, 'awaiting transcription'):
            resolve_summon_entry(CORE, 'Celestial kryll')
        with self.assertRaisesRegex(ValueError, 'no celestial or fiendish template'):
            resolve_summon_entry(CORE, 'Celestial Elemental, Small (any)')

    def test_the_lists_resolve_against_the_current_coverage_frontier(self):
        # The resolver never invents a block: entries whose blocks the DM has
        # not transcribed yet land in `missing`, and everything else
        # resolves. All 208 entries resolve on the current corpus — the DM's
        # OUTSIDERS.txt transcription lifted the outsiders, devils, demons,
        # angels, archons, genies, salamanders, tojanidas, and xorns,
        # ANIMALS.txt/FEY.txt the animals and fey, VERMIN.txt the vermin, and
        # the girallon transcription closed the frontier.
        resolved_count, missing = 0, set()
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                out = resolve_summon_list(CORE, f'{family}-{roman}')
                resolved_count += len(out['resolved'])
                missing |= set(out['missing'])
        self.assertEqual(resolved_count, 208)
        self.assertEqual(missing, set())
        self.assertNotIn('Unicorn [CG]', missing)
        self.assertNotIn('Vrock (demon)', missing)
        self.assertNotIn('Fiendish raven', missing)
        self.assertNotIn('Invisible stalker', missing)
        self.assertNotIn('Thoqqua', missing)
        self.assertNotIn('Magmin', missing)
