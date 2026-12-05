"""Prestige admission checks: typed gates, narrative review, and enforcement."""
import json
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.prestige_admission import check_prestige_admission, evaluate_prestige_requirements
from tools.level_choices import record_level_choices


def spells_from_schools(core, list_id, min_level, count):
    """Distinct spell ids of `count` distinct schools at `min_level` or higher."""
    chosen, schools = [], set()
    for spell in core['magic']['spells']:
        levels = {row['level'] for row in spell['lists'] if row['listId'] == list_id}
        if not levels or min(levels) < min_level or spell['school'] in schools:
            continue
        chosen.append(spell['id'])
        schools.add(spell['school'])
        if len(schools) >= count:
            break
    return chosen


class PrestigeAdmissionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def test_dwarven_defender_eligible(self):
        facts = dict(raceId='dwarf', alignmentId='LN', baseAttackBonus=7,
                     feats=[dict(featId='dodge'), dict(featId='endurance'), dict(featId='toughness')])
        checked = check_prestige_admission(self.core, 'dwarven-defender', facts)
        self.assertEqual(checked['status'], 'eligible')
        self.assertEqual(checked['failed'], [])
        self.assertEqual(checked['needsReview'], [])

    def test_race_and_alignment_contradictions_fail(self):
        facts = dict(raceId='elf', alignmentId='LN', baseAttackBonus=7,
                     feats=[dict(featId='dodge'), dict(featId='endurance'), dict(featId='toughness')])
        checked = check_prestige_admission(self.core, 'dwarven-defender', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Dwarf.', checked['failed'])
        facts = dict(raceId='dwarf', alignmentId='NG', baseAttackBonus=7,
                     feats=[dict(featId='dodge'), dict(featId='endurance'), dict(featId='toughness')])
        checked = check_prestige_admission(self.core, 'dwarven-defender', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Any lawful.', checked['failed'])

    def test_absent_facts_are_review_not_failure(self):
        checked = check_prestige_admission(self.core, 'arcane-archer', {})
        self.assertEqual(checked['status'], 'needs-review')
        self.assertEqual(checked['failed'], [])
        labels = checked['needsReview']
        self.assertIn('Elf or half-elf.', labels)
        self.assertIn('Point Blank Shot', labels)
        self.assertIn('Ability to cast 1st-level arcane spells.', labels)

    def test_narrative_clauses_stay_with_the_dm(self):
        for class_id, text in (('assassin', 'kill someone'),
                               ('blackguard', 'peaceful contact'),
                               ('dragon-disciple', 'dragon variety')):
            record = next(c for c in self.core['progression']['classes'] if c['id'] == class_id)
            narrative = [req['text'] for req in record['requirements'] if not req.get('parsed')]
            self.assertTrue(narrative, class_id)
            checked = check_prestige_admission(self.core, class_id, {})
            for row in narrative:
                self.assertIn(row, checked['needsReview'])
            self.assertTrue(any(text in row for row in narrative), class_id)

    def test_eldritch_knight_proficiency_row_is_not_a_gate(self):
        facts = dict(spellcastingLevels={'wizard': 5}, abilityScores={'int': 15})
        checked = check_prestige_admission(self.core, 'eldritch-knight', facts)
        self.assertEqual(checked['status'], 'eligible')

    def test_eldritch_knight_casting_gate_uses_slots(self):
        facts = dict(spellcastingLevels={'wizard': 4}, abilityScores={'int': 15})
        checked = check_prestige_admission(self.core, 'eldritch-knight', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Able to cast 3rd-level arcane spells.', checked['failed'])
        # A drained casting ability can leave the slots out of reach.
        facts = dict(spellcastingLevels={'wizard': 5}, abilityScores={'int': 11})
        checked = check_prestige_admission(self.core, 'eldritch-knight', facts)
        self.assertEqual(checked['status'], 'ineligible')

    def test_arcane_trickster_sneak_attack_and_skills(self):
        base = dict(alignmentId='CN',
                    skillRanks={'decipher-script': 7, 'disable-device': 7,
                                'escape-artist': 7, 'knowledge:arcana': 4},
                    spellcastingLevels={'wizard': 5}, abilityScores={'int': 15},
                    knownSpellIdsByClassId={'wizard': ['mage-hand']},
                    sneakAttackDice=2)
        checked = check_prestige_admission(self.core, 'arcane-trickster', base)
        self.assertEqual(checked['status'], 'eligible')
        checked = check_prestige_admission(self.core, 'arcane-trickster', dict(base, sneakAttackDice=1))
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Sneak attack +2d6.', checked['failed'])
        checked = check_prestige_admission(
            self.core, 'arcane-trickster', {key: value for key, value in base.items()
                                            if key != 'sneakAttackDice'})
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('Sneak attack +2d6.', checked['needsReview'])

    def test_known_spell_requirements_use_ledgers_and_full_lists(self):
        # Mage hand must be known for the arcane trickster.
        facts = dict(alignmentId='CN', sneakAttackDice=2,
                     skillRanks={'decipher-script': 7, 'disable-device': 7,
                                 'escape-artist': 7, 'knowledge:arcana': 4},
                     spellcastingLevels={'wizard': 5}, abilityScores={'int': 15},
                     knownSpellIdsByClassId={'wizard': ['shield']})
        checked = check_prestige_admission(self.core, 'arcane-trickster', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Knows mage-hand', checked['failed'])
        # A prepared divine caster can cast any list spell within the slots.
        facts = dict(feats=[dict(featId='spell-focus', choices={'schoolId': 'conjuration'})],
                     spellcastingLevels={'cleric': 9}, abilityScores={'wis': 14},
                     knownSpellIdsByClassId={})
        checked = check_prestige_admission(self.core, 'thaumaturgist', facts)
        self.assertEqual(checked['status'], 'eligible')
        facts['spellcastingLevels'] = {'cleric': 5}
        checked = check_prestige_admission(self.core, 'thaumaturgist', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Knows planar-ally-lesser', checked['failed'])
        # Without the ability score the slot-gated answer is unknown.
        facts = dict(feats=[dict(featId='spell-focus', choices={'schoolId': 'conjuration'})],
                     spellcastingLevels={'cleric': 9}, knownSpellIdsByClassId={})
        checked = check_prestige_admission(self.core, 'thaumaturgist', facts)
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('Knows planar-ally-lesser', checked['needsReview'])

    def test_mystic_theurge_needs_both_tracks(self):
        base = dict(skillRanks={'knowledge:arcana': 6, 'knowledge:religion': 6})
        facts = dict(base, spellcastingLevels={'wizard': 3}, abilityScores={'int': 15})
        checked = check_prestige_admission(self.core, 'mystic-theurge', facts)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Able to cast 2nd-level divine spells and 2nd-level arcane spells.', checked['failed'])
        facts = dict(base, spellcastingLevels={'cleric': 3, 'wizard': 3},
                     abilityScores={'int': 15, 'wis': 14})
        checked = check_prestige_admission(self.core, 'mystic-theurge', facts)
        self.assertEqual(checked['status'], 'eligible')

    def test_loremaster_school_counts_and_levels(self):
        base = dict(skillRanks={'knowledge:arcana': 10, 'knowledge:local': 10},
                    feats=[dict(featId='empower-spell'), dict(featId='extend-spell'),
                           dict(featId='enlarge-spell'),
                           dict(featId='skill-focus', choices={'skillId': 'knowledge:arcana'})],
                    spellcastingLevels={'bard': 9}, abilityScores={'cha': 16},
                    knownSpellIdsByClassId={'bard': ['detect-magic', 'read-magic', 'identify',
                                                     'detect-thoughts', 'locate-object', 'tongues',
                                                     'scrying', 'charm-person', 'silent-image']})
        checked = check_prestige_admission(self.core, 'loremaster', base)
        self.assertEqual(checked['status'], 'eligible')
        short = dict(base, knownSpellIdsByClassId={'bard': ['detect-magic', 'read-magic', 'identify',
                                                            'detect-thoughts', 'locate-object',
                                                            'tongues']})
        checked = check_prestige_admission(self.core, 'loremaster', short)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Able to cast seven different divination spells, one of which must be 3rd '
                      'level or higher.', checked['failed'])
        low = dict(base, knownSpellIdsByClassId={'bard': ['detect-magic', 'read-magic', 'identify',
                                                          'detect-thoughts', 'locate-object',
                                                          'tongues', 'comprehend-languages',
                                                          'detect-secret-doors', 'charm-person',
                                                          'silent-image']})
        checked = check_prestige_admission(self.core, 'loremaster', low)
        self.assertEqual(checked['status'], 'ineligible')

    def test_loremaster_knowledge_any_two(self):
        ranks = dict(skillRanks={'knowledge:arcana': 10, 'knowledge:local': 4})
        checked = check_prestige_admission(self.core, 'loremaster', ranks)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Knowledge (any two) 10 ranks in each.', checked['failed'])
        ranks = dict(skillRanks={'knowledge:arcana': 10, 'knowledge:local': 10})
        checked = check_prestige_admission(self.core, 'loremaster', ranks)
        self.assertNotIn('Knowledge (any two) 10 ranks in each.', checked['failed'])

    def test_archmage_five_schools_detail(self):
        wizard_spells = spells_from_schools(self.core, 'sorcerer-wizard', 5, 5)
        base = dict(skillRanks={'knowledge:arcana': 15, 'spellcraft': 15},
                    feats=[dict(featId='skill-focus', choices={'skillId': 'spellcraft'}),
                           dict(featId='spell-focus', choices={'schoolId': 'evocation'}),
                           dict(featId='spell-focus', choices={'schoolId': 'conjuration'})],
                    spellcastingLevels={'wizard': 13}, abilityScores={'int': 19},
                    knownSpellIdsByClassId={'wizard': wizard_spells})
        self.assertEqual(len(wizard_spells), 5)
        checked = check_prestige_admission(self.core, 'archmage', base)
        self.assertEqual(checked['status'], 'eligible')
        few = dict(base, knownSpellIdsByClassId={'wizard': wizard_spells[:4]})
        checked = check_prestige_admission(self.core, 'archmage', few)
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('Ability to cast 7th-level arcane spells, knowledge of 5th-level or higher '
                      'spells from at least five schools.', checked['failed'])
        checked = check_prestige_admission(
            self.core, 'archmage', {key: value for key, value in base.items()
                                    if key != 'knownSpellIdsByClassId'})
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('Ability to cast 7th-level arcane spells, knowledge of 5th-level or higher '
                      'spells from at least five schools.', checked['needsReview'])

    def test_feat_clause_variants(self):
        # Weapon Focus limited to longbow or shortbow.
        facts = dict(feats=[dict(featId='weapon-focus', choices={'weaponId': 'weapon:longsword'})])
        failed, review = evaluate_prestige_requirements(self.core, 'arcane-archer', facts)
        self.assertIn('Weapon Focus (longbow or shortbow)', failed)
        facts = dict(feats=[dict(featId='weapon-focus', choices={'weaponId': 'weapon:shortbow'})],
                     raceId='elf', baseAttackBonus=6,
                     skillRanks={}, abilityScores={},
                     spellcastingLevels={},
                     knownSpellIdsByClassId={})
        checked = check_prestige_admission(self.core, 'arcane-archer', facts)
        self.assertNotIn('Weapon Focus (longbow or shortbow).', checked['failed'])
        # Skill Focus on any individual Knowledge skill.
        facts = dict(skillRanks={'knowledge:arcana': 10, 'knowledge:local': 10},
                     feats=[dict(featId='skill-focus', choices={'skillId': 'knowledge:local'}),
                            dict(featId='empower-spell'), dict(featId='extend-spell'),
                            dict(featId='enlarge-spell')],
                     spellcastingLevels={}, abilityScores={}, knownSpellIdsByClassId={})
        checked = check_prestige_admission(self.core, 'loremaster', facts)
        self.assertNotIn('plus Skill Focus (Knowledge [any individual Knowledge skill])', checked['failed'])
        # Spell Focus in two distinct schools for the archmage.
        facts = dict(skillRanks={'knowledge:arcana': 15, 'spellcraft': 15},
                     feats=[dict(featId='skill-focus', choices={'skillId': 'spellcraft'}),
                            dict(featId='spell-focus', choices={'schoolId': 'evocation'}),
                            dict(featId='spell-focus', choices={'schoolId': 'evocation'})],
                     spellcastingLevels={}, abilityScores={}, knownSpellIdsByClassId={})
        checked = check_prestige_admission(self.core, 'archmage', facts)
        self.assertIn('Spell Focus in two schools of magic', checked['failed'])

    def test_dragon_disciple_language_is_review_when_untracked(self):
        facts = dict(raceId='human', skillRanks={'knowledge:arcana': 8},
                     spellcastingLevels={'sorcerer': 7}, abilityScores={})
        checked = check_prestige_admission(self.core, 'dragon-disciple', facts)
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('Draconic.', checked['needsReview'])
        facts = dict(facts, skillRanks={'knowledge:arcana': 8, 'speak-language:draconic': 1})
        checked = check_prestige_admission(self.core, 'dragon-disciple', facts)
        self.assertNotIn('Draconic.', checked['needsReview'])
        facts = dict(facts, languages=['Draconic', 'Common'])
        checked = check_prestige_admission(self.core, 'dragon-disciple', facts)
        self.assertNotIn('Draconic.', checked['needsReview'])

    def test_bab_uses_prior_value(self):
        checked = check_prestige_admission(self.core, 'arcane-archer', dict(baseAttackBonus=5))
        self.assertEqual(checked['status'], 'ineligible')
        self.assertIn('+6.', checked['failed'])

    def test_admission_tooltip_binding(self):
        from tools.tooltip_catalog import tooltip
        checked = check_prestige_admission(self.core, 'dwarven-defender',
                                           dict(raceId='elf', alignmentId='LN', baseAttackBonus=7))
        rendered = tooltip(self.core, 'prestige-admission', checked)
        self.assertEqual(rendered['corePath'], '/progression/classes')
        values = {row['label']: row['value'] for row in rendered['rows']}
        self.assertEqual(values['Class id'], 'dwarven-defender')
        self.assertEqual(values['Status'], 'ineligible')
        self.assertEqual(values['Failed'], ['Dwarf.'])

    def test_corpus_carries_the_admission_policy(self):
        """The adjudication policy lives in the corpus, not in helper special cases."""
        classes = {c['id']: c for c in self.core['progression']['classes']}
        trickster = classes['arcane-trickster']['requirements'][-1]
        self.assertIsNone(trickster.get('parsed'))
        self.assertEqual(trickster['admission']['kind'], 'sneak-attack-dice')
        self.assertEqual(trickster['admission']['minimumDice'], 2)
        self.assertEqual(trickster['admission']['source']['file'], 'Prestige Class ARCANE TRICKSTER.txt')
        knight = classes['eldritch-knight']['requirements'][0]
        self.assertEqual(knight['admission']['kind'], 'restates-class-grant')
        self.assertEqual(knight['admission']['source']['line'], 16)
        archmage = classes['archmage']['requirements'][2]['parsed']['schoolKnowledge']
        self.assertEqual((archmage['minimumSpellLevel'], archmage['schools']), (5, 5))
        self.assertEqual(archmage['source']['file'], 'Prestige Class ARCHMAGE.txt')
        dragon = classes['dragon-disciple']['requirements'][0]['parsed']
        self.assertEqual((dragon['anyNonDragon'], dragon['excludedRaceIds']), (True, ['half-dragon']))
        magewright = classes['magewright']['spellcasting']['knownSpellLedger']
        self.assertEqual(magewright['kind'], 'mastery')
        self.assertEqual(magewright['source']['file'], 'NPC MAGEWRIGHT.txt')

    def test_unknown_admission_policy_stays_review(self):
        core = json.loads(json.dumps(self.core))
        blackguard = next(c for c in core['progression']['classes'] if c['id'] == 'blackguard')
        row = next(r for r in blackguard['requirements'] if r.get('parsed') is None)
        row['admission'] = {'kind': 'table-adjudication'}
        checked = check_prestige_admission(core, 'blackguard', dict(alignmentId='LE', baseAttackBonus=6))
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn(row['text'], checked['needsReview'])

    def test_rod_feasibility_and_ledgers_come_from_the_corpus(self):
        """Rod feasibility derives from the rod items; ledgers from typed records."""
        from tools.spellcasting import rod_metamagic_feats
        rod_feats = rod_metamagic_feats(self.core)
        self.assertFalse({'heighten-spell', 'still-spell', 'widen-spell'} & rod_feats)
        catalog = self.core['magic']['metamagicByFeatId']
        for feat_id in rod_feats:
            self.assertTrue(catalog[feat_id]['slotIncrease'] >= 1, feat_id)
        # The wizard book is a typed ledger; the magewright mastery is stamped.
        self.assertEqual(self.core['magic']['wizardSpellbook']['classId'], 'wizard')
        wizard = next(c for c in self.core['progression']['classes'] if c['id'] == 'wizard')
        self.assertNotIn('knownSpellLedger', wizard['spellcasting'])


class PrestigeAdmissionEnforcementTest(unittest.TestCase):
    """record_level_choices gates the recorded prestige class on admission."""

    @classmethod
    def setUpClass(cls):
        cls.core = load_core()

    def dwarven_defender_actor(self, race='dwarf'):
        return dict(classChoices=['fighter'] * 7, xp=21000, maxHp=70,
                    abilityScores=dict(str=16, con=14, dex=12, int=10),
                    featChoices=[dict(featId='dodge'), dict(featId='endurance'),
                                 dict(featId='toughness')])

    def test_eligible_entry_is_recorded(self):
        core = self.core
        actor = self.dwarven_defender_actor()
        result = record_level_choices(core, actor, 'dwarf', class_id='dwarven-defender',
                                      xp_award=7000, current_alignment={'alignmentId': 'LN'},
                                      choices=dict(hitDieRoll=10, abilityIncreases={'str': 1},
                                                   skillRanks={}, featChoices=[]))
        self.assertEqual(result['classChoices'][-1], 'dwarven-defender')
        checked = result['levelGrantsByLevel']['8']['prestigeAdmissionResult']
        self.assertEqual(checked['status'], 'eligible')

    def test_ineligible_entry_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Prestige class admission not met'):
            record_level_choices(self.core, self.dwarven_defender_actor(race='elf'), 'elf',
                                 class_id='dwarven-defender', xp_award=7000,
                                 current_alignment={'alignmentId': 'LN'},
                                 choices=dict(hitDieRoll=10, abilityIncreases={'str': 1},
                                              skillRanks={}, featChoices=[]))

    def test_narrative_entry_requires_dm_confirmation(self):
        core = self.core
        actor = dict(classChoices=['sorcerer'] * 7, xp=21000, maxHp=40,
                     abilityScores=dict(cha=16, int=14, con=12),
                     skillRanks={'knowledge:arcana': 8, 'speak-language:draconic': 1})
        choices = dict(hitDieRoll=12, abilityIncreases={'cha': 1}, skillRanks={}, featChoices=[])
        with self.assertRaisesRegex(ValueError, 'Prestige class admission needs DM confirmation'):
            record_level_choices(core, actor, 'human', class_id='dragon-disciple',
                                 xp_award=7000, choices=choices)
        result = record_level_choices(core, actor, 'human', class_id='dragon-disciple',
                                      xp_award=7000,
                                      choices=dict(choices, prestigeAdmission={'dmConfirmation': True}))
        self.assertEqual(result['classChoices'][-1], 'dragon-disciple')
        checked = result['levelGrantsByLevel']['8']['prestigeAdmissionResult']
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('The player chooses a dragon variety when taking the first level in this '
                      'prestige class.', checked['needsReview'])

    def test_admission_uses_state_before_the_level(self):
        # The fighter 5 would reach BAB +6 with the blackguard level itself;
        # entry is judged on the +5 the character brings to the table.
        actor = dict(classChoices=['fighter'] * 5, xp=10000, maxHp=55,
                     abilityScores=dict(str=16, con=14, int=10),
                     featChoices=[dict(featId='cleave'), dict(featId='power-attack'),
                                  dict(featId='improved-sunder')],
                     skillRanks={'hide': 5, 'knowledge:religion': 2})
        choices = dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                       featChoices=[dict(featId='toughness')],
                       prestigeAdmission={'dmConfirmation': True})
        with self.assertRaisesRegex(ValueError, 'Prestige class admission not met'):
            record_level_choices(self.core, actor, 'human', class_id='blackguard', xp_award=6000,
                                 current_alignment={'alignmentId': 'LE'}, choices=choices)
        actor = dict(actor, classChoices=['fighter'] * 7, xp=21000, maxHp=70)
        choices = dict(choices, abilityIncreases={'str': 1}, featChoices=[])
        result = record_level_choices(self.core, actor, 'human', class_id='blackguard',
                                      xp_award=7000, current_alignment={'alignmentId': 'LE'},
                                      choices=choices)
        checked = result['levelGrantsByLevel']['8']['prestigeAdmissionResult']
        self.assertEqual(checked['status'], 'needs-review')
        self.assertIn('The character must have made peaceful contact with an evil outsider who '
                      'was summoned by him or someone else.', checked['needsReview'])
        self.assertEqual(result['classChoices'][-1], 'blackguard')


if __name__ == '__main__':
    unittest.main()
