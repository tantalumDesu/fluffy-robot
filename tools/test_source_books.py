"""Source book attribution: the core/extension/variant taxonomy and its pins."""
import unittest

from tools.core_cache import load_core

CORE = load_core()

SOURCES = CORE['sources']


class SourceBookTest(unittest.TestCase):
    def test_every_canon_file_carries_its_book_and_tier(self):
        self.assertEqual(len(SOURCES), 143)
        for name, record in SOURCES.items():
            self.assertEqual(record['file'], name)
            self.assertIsNotNone(record['book'], name)
            self.assertIn(record['tier'], ('core', 'extension', 'variant'), name)

    def test_the_scope_decision_pins(self):
        self.assertEqual(SOURCES['FEATS.txt'], dict(file='FEATS.txt', book='PHB', tier='core'))
        self.assertEqual(SOURCES['TREASURE TABLES.txt']['book'], 'DMG')
        self.assertEqual(SOURCES['MONSTER MANUAL A.txt']['tier'], 'core')
        self.assertEqual(SOURCES['EPIC FEATS.txt'], dict(file='EPIC FEATS.txt', book='ELH',
                                                         tier='extension'))
        self.assertEqual(SOURCES['MONSTER CHARACTERS.txt']['tier'], 'extension')
        self.assertEqual(SOURCES['TRAITS.txt'], dict(file='TRAITS.txt', book='UA',
                                                     tier='variant'))

    def test_house_material_is_the_owners_own_core(self):
        # Owner attribution 2026-12-17: these are extensions of explicit rules
        # or house tweaks for core rules — book HOUSE, tier core.
        self.assertEqual(sorted(name for name, record in SOURCES.items()
                                if record['book'] == 'HOUSE'),
                         ['ALTERNATIVE ANIMAL COMPANIONS.txt', 'ANIMALS.txt',
                          'BEASTS OF BURDEN.txt', 'CREATURE ADVANCEMENT.txt',
                          'CREATURE ROLES.txt', 'ITEM SHEET RULES.txt',
                          'NPC MAGEWRIGHT.txt', 'PULLED VEHICLES.txt', 'RULES.txt',
                          'UNUSUAL MOUNTS.txt', 'WAR MOUNTS.txt'])
        self.assertTrue(all(SOURCES[name]['tier'] == 'core' for name
                            in SOURCES if SOURCES[name]['book'] == 'HOUSE'))

    def test_the_prestige_classes_are_the_dmgs(self):
        prestige = [name for name in SOURCES if name.startswith('Prestige Class ')]
        self.assertEqual(len(prestige), 14)
        self.assertTrue(all(SOURCES[name]['book'] == 'DMG' for name in prestige))

    def test_the_rules_compendium_is_core_plus_with_precedence(self):
        # Owner rulings 2026-12-18: the RC is "Core+" like the ELH, and it is
        # the most authoritative statement of any rule ("RC always takes
        # precedence"); the DM's adjudication outranks every book.
        self.assertEqual(SOURCES['RC ABILITY SCORE LOSS.txt'],
                         dict(file='RC ABILITY SCORE LOSS.txt', book='RC',
                              tier='extension'))
        books = CORE['books']
        self.assertEqual(books['RC'], dict(tier='extension', precedence=2))
        self.assertEqual(books['PHB'], dict(tier='core', precedence=1))
        self.assertEqual(books['HOUSE'], dict(tier='core', precedence=1))
        self.assertTrue(all(record['precedence'] == 2 for record in books.values()
                            if record['precedence'] > 1))  # only the RC outranks


class RulesDigestTest(unittest.TestCase):
    """The RC's typed topic prose carries the winning text of any contention."""

    def test_ability_score_loss_is_typed_with_the_fixed_reading(self):
        entry = CORE['rulesDigest']['entriesById']['ability-score-loss']
        self.assertEqual(entry['name'], 'Ability Score Loss')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC ABILITY SCORE LOSS.txt'})
        self.assertIn('long-term care to yourself', entry['text'])
        self.assertNotIn('longterm', entry['text'])
        self.assertIn('comalike stupor', entry['text'])
        self.assertIn('ABILITY DRAIN', entry['text'])
        # The dubious passive is copy-edited under the 2026-12-19 ruling.
        self.assertNotIn('is lapsed into', entry['text'])
        self.assertIn('has lapsed into a deep sleep', entry['text'])

    def test_the_action_chapters_are_typed(self):
        digest = CORE['rulesDigest']['entriesById']
        self.assertEqual(sorted(digest), ['ability-score-loss', 'action-types',
                                          'actions-in-combat', 'aid-another',
                                          'appraise', 'armor-class',
                                          'attacks-of-opportunity', 'bonuses',
                                          'breath-weapon', 'bull-rush',
                                          'changing-forms'])
        table = digest['actions-in-combat']['text']
        # The one paste-glued table cell was restored to its columns; the
        # printed footnote 1 typo ("indicates an that") is copy-edited away
        # under the 2026-12-19 ruling (the RC is authoritative and clean).
        self.assertIn('Administer potion to unconscious creature\tYes\t84', table)
        self.assertNotIn('indicates an that', table)
        self.assertIn('indicates that', table)
        self.assertIn('Long speeches aren\'t free actions.', table)
        self.assertNotIn('defi nes', table)
        types = digest['action-types']['text']
        self.assertEqual(digest['action-types']['source'],
                         {'file': 'RC ACTION TYPES.txt'})
        for heading in ('STANDARD ACTION', 'MOVE ACTION', 'FULL-ROUND ACTION',
                        'FREE ACTION', 'SWIFT ACTION', 'IMMEDIATE ACTION',
                        'NOT AN ACTION', 'RESTRICTED ACTIVITY'):
            self.assertIn(heading, types)

    def test_aid_another_settles_the_skill_bonus(self):
        # The RC's winning text for the skill-aid question the DMG left open.
        entry = CORE['rulesDigest']['entriesById']['aid-another']
        self.assertEqual(entry['source'], {'file': 'RC AID ANOTHER.txt'})
        text = entry['text']
        self.assertIn('receives a +2 bonus on the skill check', text)
        self.assertIn('Expert Assistance', text)
        self.assertIn('the bonuses they provide stack', text)

    def test_appraise_is_typed_with_the_item_quality_ladder(self):
        entry = CORE['rulesDigest']['entriesById']['appraise']
        self.assertEqual(entry['name'], 'Appraise')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC APPRAISE.txt'})
        text = entry['text']
        # The quality ladder and its condition modifier, as printed.
        for row in ('Tell which race made an item\t10',
                    'Appraise common item or work\t12',
                    'Appraise good item or work\t15',
                    'Appraise rare item or work\t20',
                    'Appraise exotic item or work\t25',
                    'Appraise unique item or work\t30',
                    'Appraise in 1 round\t+5'):
            self.assertIn(row, text)
        self.assertIn('2d6+3 x 10% of actual value', text)
        # Wording choice, not a grammar error — it stands.
        self.assertIn('regardless of success', text)

    def test_armor_class_is_typed_with_the_modifiers_table(self):
        entry = CORE['rulesDigest']['entriesById']['armor-class']
        self.assertEqual(entry['name'], 'Armor Class')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC ARMOR CLASS.txt'})
        text = entry['text']
        # The three AC formulas, as printed.
        self.assertIn('AC = 10 + size modifier + Dex modifier + armor bonus', text)
        self.assertIn('Touch AC = AC – armor bonus – shield bonus – natural armor'
                      ' bonus', text)
        self.assertIn('Flat-footed AC = AC – Dex bonus – dodge bonuses', text)
        # Selected modifiers table rows and footnotes.
        self.assertIn('Helpless9\t–4\t+0', text)
        self.assertIn('Using total defense\t+4\t+4', text)
        # The space between the grappler row's ranged value and its footnote
        # marker is the owner's deliberate disambiguation, not extraction
        # noise (a glued "+08" would parse as a different value). Keep it.
        self.assertIn('Grappling (but attacker isn\'t)1', text)
        self.assertIn('+0 8', text)
        self.assertIn('Roll randomly to see which grappler you strike.', text)
        # The RC's own subject-verb slip, copy-edited under the 2026-12-19 ruling.
        self.assertNotIn('magical effects provides', text)
        self.assertIn('a number of magical effects provide such bonuses', text)

    def test_attacks_of_opportunity_are_typed_with_the_provocation_rules(self):
        entry = CORE['rulesDigest']['entriesById']['attacks-of-opportunity']
        self.assertEqual(entry['name'], 'Attacks of Opportunity')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC ATTACKS OF OPPORTUNITY.txt'})
        text = entry['text']
        self.assertIn('Making an attack of opportunity isn\'t considered an action', text)
        self.assertIn('you use your highest normal attack bonus', text)
        self.assertIn('Moving out of more than one square threatened by the same'
                      ' opponent in the same round doesn\'t count as more than one'
                      ' opportunity', text)
        # The two indented lines under the movement rule, kept as supplied.
        self.assertIn('\t5-foot step and withdraw. See Movement, page 90.', text)
        self.assertIn('\tMoving out of more than one square threatened', text)

    def test_bonuses_are_typed_with_the_stacking_rules(self):
        entry = CORE['rulesDigest']['entriesById']['bonuses']
        self.assertEqual(entry['name'], 'Bonuses')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC BONUSES.txt'})
        text = entry['text']
        self.assertIn('Bonuses of different types always stack', text)
        self.assertIn('Untyped bonuses stack unless the bonuses come from the'
                      ' same effect', text)
        self.assertIn('identical types of penalties don\'t stack', text)
        self.assertIn('the worst penalty applies', text)
        self.assertIn('A creature is limited to a total inherent bonus of +5', text)
        self.assertIn('unless they arise from essentially the same circumstance', text)
        for heading in ('Alchemical', 'Inherent', 'Morale', 'Profane', 'Sacred',
                        'Size'):
            self.assertIn(heading, text)

    def test_breath_weapons_are_typed_with_their_save(self):
        entry = CORE['rulesDigest']['entriesById']['breath-weapon']
        self.assertEqual(entry['name'], 'Breath Weapon')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC BREATH WEAPON.txt'})
        text = entry['text']
        self.assertIn('a creature needn\'t be able to breathe to use one', text)
        self.assertIn('Using a breath weapon is typically a standard action', text)
        self.assertIn('DC 10 + 1/2 breathing creature\'s racial HD + its Con'
                      ' modifier', text)
        self.assertIn('Creatures are immune to their own breath weapons', text)

    def test_bull_rush_is_typed_with_the_opposed_check(self):
        entry = CORE['rulesDigest']['entriesById']['bull-rush']
        self.assertEqual(entry['name'], 'Bull Rush')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC BULL RUSH.txt'})
        text = entry['text']
        self.assertIn('up to one size category larger than you, but not one'
                      ' larger than that', text)
        self.assertIn('+4 bonus per size category it is larger than Medium or a'
                      ' –4 penalty per size category it is smaller', text)
        self.assertIn('25% chance of accidentally targeting the defender', text)
        self.assertIn('more than two legs or is otherwise exceptionally stable', text)
        self.assertIn('you push the defender back 5 feet', text)
        self.assertIn('you fall prone in that space', text)

    def test_changing_forms_are_typed_with_their_two_qualities(self):
        entry = CORE['rulesDigest']['entriesById']['changing-forms']
        self.assertEqual(entry['name'], 'Changing Forms')
        self.assertEqual(entry['precedence'], 2)
        self.assertEqual(entry['source'], {'file': 'RC CHANGING FORMS.txt'})
        text = entry['text']
        self.assertIn('a true seeing spell or ability reveals its natural form', text)
        # Printed details, kept verbatim.
        self.assertIn('but separated body parts retain their shape', text)
        self.assertIn('take the form of a creature with a template', text)
        self.assertIn('except for breath weapons and gaze attacks', text)
        self.assertIn('+10 bonus on Disguise checks', text)
        self.assertIn('humanlike hands to cast spells that have somatic'
                      ' components', text)
        self.assertIn('Gear returns to normal size if dropped.', text)
        # The two qualities keep their printed differences.
        self.assertIn('extraordinary special attacks of its assumed form', text)
        self.assertIn('extraordinary abilities and attacks of its assumed form', text)
        # The rest of the chapter: revised spells and the druid features.
        for heading in ('REVISED SPELLS', 'ANIMAL SHAPES', 'BALEFUL POLYMORPH',
                        'SHAPECHANGE', 'DRUIDS', 'A THOUSAND FACES', 'WILD SHAPE'):
            self.assertIn(heading, text)
        self.assertIn('Use the alternate form special ability to determine each'
                      ' subject', text)
        self.assertIn('A jade circlet worth at least 1,500 gp', text)
        self.assertIn('prove fatal to the creature', text)
        self.assertIn('air, earth, fire, or water', text)
        self.assertNotIn('fi re', text)
        # Grammar slips are copy-edited under the 2026-12-19 ruling; the
        # no-space em-dash style is the book's own and stands.
        self.assertNotIn('uses use', text)
        self.assertIn('Each time a druid uses wild shape', text)
        self.assertNotIn('for purpose of', text)
        self.assertIn('for the purpose of adjudicating effects based on HD', text)
        self.assertIn('creature\u2014such as if you polymorphed', text)


class PsionicQuarantineTest(unittest.TestCase):
    """Psionics is an optional tacked-on system, quarantined entirely."""

    def test_the_psionic_feat_is_not_typed(self):
        self.assertNotIn('improved-manifestation', CORE['feats']['byId'])
        self.assertNotIn('improved-manifestation',
                         CORE['effects']['featEffectsByFeatId'])

    def test_printed_tables_keep_their_printed_rows(self):
        row = CORE['feats']['epicFeatTable']['rowsById']['improved-manifestation']
        self.assertEqual(row['name'], 'Improved Manifestation')

    def test_no_curated_category_carries_the_quarantine(self):
        from tools.feat_categories import CURATED

        members = {key for values in CURATED.values() for key in values}
        self.assertNotIn('improved-manifestation', members)


if __name__ == '__main__':
    unittest.main()
