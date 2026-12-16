"""The summon machinery: typed level lists and the celestial/fiendish
template records resolved over base creature blocks."""
import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.summon_templates import apply_summon_template

CORE = load_core()


def creature(classification, hit_dice_text, int_score=3):
    return dict(id='test', name='Test creature', classification=classification,
                hitDiceText=hit_dice_text, abilityScores=dict(str=10, dex=10, con=10,
                                                              int=int_score, wis=10, cha=10))


class SummonListTest(unittest.TestCase):
    """The 18 summon spells carry their level lists verbatim."""

    @classmethod
    def setUpClass(cls):
        cls.spells = CORE['effects']['spellEffectsBySpellId']
        cls.spell_records = {s['id']: s for s in CORE['magic']['spells']}

    def rows(self, spell_id):
        return [r for r in self.spells[spell_id] if r['operation'] == 'summon-list'][0]

    def test_every_summon_spell_is_typed_with_its_own_level_list(self):
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                row = self.rows(f'{family}-{roman}')
                level, = row['levels']
                self.assertGreater(len(row['levels'][level]), 0)
                self.assertTrue(row['cannotSummonOrConjureAnotherCreature'])
                self.assertTrue(row['cannotUseTeleportationOrPlanarTravel'])
                self.assertTrue(row['requiresEnvironmentThatCanSupportThem'])
                self.assertTrue(row['spellTakesSummonedCreatureAlignmentType'])
                self.assertEqual(row['applicationMode'], 'adjudicate')
                record = self.spell_records[f'{family}-{roman}']
                self.assertEqual(record['timing']['duration']['unit'], 'round')
                self.assertEqual(record['timing']['duration']['perCasterLevel'], 1)

    def test_counts_and_templates_match_the_lists(self):
        self.assertEqual(len(self.rows('summon-monster-i')['levels']['1']), 14)
        self.assertEqual(len(self.rows('summon-monster-ix')['levels']['9']), 11)
        self.assertEqual(len(self.rows('summon-natures-ally-i')['levels']['1']), 8)
        first = self.rows('summon-monster-i')['levels']['1'][0]
        self.assertEqual(first, dict(name='Celestial dog', templateId='celestial-creature',
                                     alignmentTag='LG', aquaticOnly=False))
        fiendish = self.rows('summon-monster-i')['levels']['1'][6]
        self.assertEqual((fiendish['templateId'], fiendish['alignmentTag']),
                         ('fiendish-creature', 'LE'))
        elemental = self.rows('summon-monster-iii')['levels']['3'][4]
        self.assertEqual((elemental['name'], elemental['templateId'], elemental['alignmentTag']),
                         ('Elemental, Small (any)', None, 'N'))

    def test_natures_ally_defaults_to_neutral_and_parses_brackets(self):
        eagle = self.rows('summon-natures-ally-i')['levels']['1'][1]
        self.assertEqual((eagle['alignmentTag'], eagle['templateId']), ('N', None))
        satyr = self.rows('summon-natures-ally-iii')['levels']['3'][6]
        self.assertEqual((satyr['name'], satyr['alignmentTag']),
                         ('Satyr [CN; without pipes]', 'CN'))
        unicorn = self.rows('summon-natures-ally-iv')['levels']['4'][14]
        self.assertEqual(unicorn['alignmentTag'], 'CG')
        self.assertTrue(self.rows('summon-natures-ally-i')['allCreaturesNeutralUnlessOtherwiseNoted'])
        self.assertNotIn('allCreaturesNeutralUnlessOtherwiseNoted', self.rows('summon-monster-i'))

    def test_aquatic_flags_and_pixie_footnotes(self):
        porpoise = self.rows('summon-monster-i')['levels']['1'][3]
        self.assertEqual((porpoise['name'], porpoise['aquaticOnly']),
                         ('Celestial porpoise1', True))
        self.assertFalse(self.rows('summon-monster-i')['levels']['1'][0]['aquaticOnly'])
        self.assertEqual(self.rows('summon-natures-ally-ix')['footnotes'],
                         ['* Can cast Otto\'s Irresistible Dance'])
        self.assertEqual(len(self.rows('summon-natures-ally-vi')['footnotes']), 1)
        self.assertEqual(self.rows('summon-natures-ally-viii')['footnotes'], [])
        pixie = self.rows('summon-natures-ally-ix')['levels']['9'][2]
        self.assertIn('with sleep and memory loss arrows', pixie['name'])

    def test_lists_are_verbatim_against_the_corpus(self):
        import re
        for spell_id, data in ((k, v) for k, v in self.spells.items()
                               if any(r['operation'] == 'summon-list' for r in v)):
            row = [r for r in data if r['operation'] == 'summon-list'][0]
            level, = row['levels']
            desc = self.spell_records[spell_id]['longDescription']
            match = re.search(rf'{level}(?:st|nd|rd|th) Level\n(.+?)(?:\n\d+ May be summoned|\Z)',
                              desc, re.S)
            corpus = [line.strip().split('\t')[0] for line in match.group(1).splitlines()
                      if line.strip() and not line.strip().startswith('*')]
            self.assertEqual([e['name'] for e in row['levels'][level]], corpus, spell_id)


class SummonTemplateTest(unittest.TestCase):
    """The celestial and fiendish template records resolve over base blocks."""

    @classmethod
    def setUpClass(cls):
        cls.templates = CORE['companions']['summonTemplatesById']
        cls.creatures = CORE['companions']['creaturesById']

    def test_catalog_sources_the_standalone_file(self):
        for template_id, record in self.templates.items():
            self.assertEqual(record['source']['file'], 'dnd-core.json', template_id)
            self.assertEqual(record['source']['corePath'],
                             f'/companions/templateCatalogue/templatesById/{template_id}')
            self.assertEqual((record['alwaysAlignment'], record['darkvisionFeet'],
                              record['intelligenceMinimum'], record['levelAdjustment']),
                             ('good' if template_id == 'celestial-creature' else 'evil',
                              60, 3, 2), template_id)
            self.assertEqual(record['spellResistance'], dict(perHitDice=5, maximum=25))

    def test_wolf_celestial_lands_in_the_lowest_band(self):
        result = apply_summon_template(CORE, self.creatures['wolf'], 'celestial-creature',
                                       base_alignment_axis='neutral')
        applied = result['applied']
        self.assertEqual((applied['typeAfterTemplate'], applied['alignment']),
                         ('magical-beast', 'neutral good'))
        self.assertEqual((applied['energyResistance'], applied['spellResistance'],
                          applied['intelligenceFloor'], applied['challengeRatingAdjustment']),
                         ({'acid': 5, 'cold': 5, 'electricity': 5}, 7, 3, 0))
        self.assertNotIn('damageReduction', applied)  # no DR below 4 HD
        self.assertEqual(applied['smite']['damage'], 2)
        self.assertEqual(result['baseCreature']['id'], 'wolf')  # base untouched

    def test_elephant_fiendish_lands_in_the_8_11_band(self):
        result = apply_summon_template(CORE, self.creatures['elephant'], 'fiendish-creature',
                                       base_alignment_axis='neutral')
        applied = result['applied']
        # MM p107 mirrors the celestial table: 8-11 HD resists 10 (an earlier
        # pass typed 15 here; the canon template text wins).
        self.assertEqual(applied['energyResistance'], {'cold': 10, 'fire': 10})
        self.assertEqual(applied['damageReduction'], dict(amount=5, bypassAnyOf=[['magic']]))
        self.assertTrue(applied['naturalWeaponsCountAsMagic'])
        self.assertEqual((applied['spellResistance'], applied['challengeRatingAdjustment']),
                         (16, 2))
        self.assertEqual(applied['smite']['damage'], 11)

    def test_the_12_hd_band_doubles_both(self):
        big = creature('Huge Animal — CR 9', '18d8+72 (153 hp)')
        result = apply_summon_template(CORE, big, 'celestial-creature')
        self.assertEqual(result['applied']['energyResistance'],
                         {'acid': 10, 'cold': 10, 'electricity': 10})
        self.assertEqual(result['applied']['damageReduction'],
                         dict(amount=10, bypassAnyOf=[['magic']]))
        self.assertEqual(result['applied']['spellResistance'], 23)
        self.assertEqual(result['applied']['challengeRatingAdjustment'], 2)

    def test_gates_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'does not apply'):
            apply_summon_template(CORE, creature('Medium Undead — CR 3', '3d12 (19 hp)'),
                                  'celestial-creature')
        with self.assertRaisesRegex(ValueError, 'classification'):
            apply_summon_template(CORE, dict(id='x', classification='a horse, probably',
                                             hitDiceText='2d8+4', abilityScores={'int': 2}),
                                  'fiendish-creature')
        with self.assertRaisesRegex(ValueError, 'Hit Dice'):
            apply_summon_template(CORE, dict(id='x', classification='Medium Animal — CR 1',
                                             hitDiceText='many', abilityScores={'int': 2}),
                                  'fiendish-creature')

    def test_mindless_vermin_reach_the_intelligence_floor(self):
        spider = self.creatures['monstrous-spider-large']
        result = apply_summon_template(CORE, spider, 'fiendish-creature')
        self.assertEqual(result['applied']['intelligenceFloor'], 3)
        self.assertEqual(result['applied']['alignment'], 'neutral evil')


if __name__ == '__main__':
    unittest.main()
