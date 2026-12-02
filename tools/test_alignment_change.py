"""Mid-game alignment changes, atonement, and automatic class repercussions."""
import json
import unittest

from tools.alignment_change import (alignment_status_report, change_character_alignment,
                                    commit_atonement, live_alignment_facts)
from tools.class_abilities import class_sheet_modifiers, rage_uses_per_day, turning_levels
from tools.derived_stats import derive_sheet
from tools.level_choices import record_level_choices
from tools.organize_core import PATH
from tools.spellcasting import plan_cast

SCORES = dict(str=14, dex=10, con=12, int=10, wis=13, cha=14)
FEATS = [{'featId': 'toughness'}]


def grant_ledger(levels):
    return {str(level): dict(hpGain=6, abilityIncreases={}, skillRanks={}, featChoices=[])
            for level in range(1, levels + 1)}


class AlignmentChangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def paladin_fighter(self):
        return dict(classChoices=['paladin'] * 6 + ['fighter'] * 4, xp=19000, maxHp=60,
                    abilityScores=dict(SCORES), featChoices=FEATS, levelGrantsByLevel=grant_ledger(10))

    def test_change_commits_live_state_and_falls_the_paladin(self):
        out = change_character_alignment(self.core, self.paladin_fighter(), 'CG', at_seconds=10)
        fallen = out['character']
        self.assertEqual(fallen['alignment'], 'CG')
        self.assertEqual(fallen['fallenClassIds'], ['paladin'])
        self.assertEqual(out['change']['classes']['paladin'],
                         dict(advancement='atonement-required', features='retain-proficiencies-only'))
        self.assertEqual(out['change']['classes']['fighter'], dict(advancement='eligible',
                                                                  features='retain-features'))
        self.assertEqual(fallen['alignmentChangeHistory'][-1]['alignmentId'], 'CG')
        self.assertEqual(fallen['alignmentChangeHistory'][-1]['atSeconds'], 10)
        self.assertEqual(live_alignment_facts(fallen),
                         dict(deityKnown=False, alignmentId='CG', fallenClassIds=('paladin',)))

    def test_unknown_alignment_and_classless_character_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown alignment'):
            change_character_alignment(self.core, self.paladin_fighter(), 'ZZ')
        with self.assertRaisesRegex(ValueError, 'class levels'):
            change_character_alignment(self.core, dict(classChoices=[], xp=0), 'NG')

    def test_fallen_paladin_cannot_cast_until_atonement(self):
        fallen = change_character_alignment(self.core, self.paladin_fighter(), 'CG')['character']
        with self.assertRaisesRegex(ValueError, 'atonement'):
            plan_cast(self.core, 'paladin', 'bless', 14, fallen_class_ids=fallen['fallenClassIds'])
        back = change_character_alignment(self.core, fallen, 'LG', at_seconds=20)['character']
        self.assertEqual(back['fallenClassIds'], ['paladin'],
                         'returning to LG does not clear the lock by itself')
        restored = commit_atonement(self.core, back, 'paladin', at_seconds=30)
        self.assertEqual(restored['restored'], dict(classId='paladin', advancement='eligible'))
        self.assertEqual(restored['character']['fallenClassIds'], [])
        plan_cast(self.core, 'paladin', 'bless', 14, fallen_class_ids=restored['character']['fallenClassIds'])

    def test_atonement_cannot_restore_an_ineligible_alignment(self):
        fallen = change_character_alignment(self.core, self.paladin_fighter(), 'CE')['character']
        with self.assertRaisesRegex(ValueError, 'cannot restore'):
            commit_atonement(self.core, fallen, 'paladin')
        with self.assertRaisesRegex(ValueError, 'no atonement'):
            commit_atonement(self.core, self.paladin_fighter(), 'paladin')

    def test_fallen_paladin_loses_class_sheet_numbers(self):
        kept = class_sheet_modifiers(self.core, {'paladin': 6}, alignment_id='LG',
                                     ability_mod=dict(cha=3))
        stripped = class_sheet_modifiers(self.core, {'paladin': 6}, alignment_id='CG',
                                         ability_mod=dict(cha=3), fallen_class_ids=('paladin',))
        self.assertEqual({effect['statId'] for effect in kept[0]},
                         {'save:fort', 'save:ref', 'save:will'}, 'divine grace applies to saves')
        self.assertEqual(stripped[0], [], 'a fallen paladin loses divine grace')

    def test_fallen_cleric_loses_turning_contribution(self):
        self.assertEqual(turning_levels(self.core, {'cleric': 5, 'paladin': 4}), 6)
        self.assertEqual(turning_levels(self.core, {'cleric': 5, 'paladin': 4},
                                        fallen_class_ids=('cleric',)), 1)
        self.assertEqual(turning_levels(self.core, {'cleric': 5, 'paladin': 4},
                                        fallen_class_ids=('cleric', 'paladin')), 0)

    def test_lawful_barbarian_loses_rage_and_advancement(self):
        barbarian = dict(classChoices=['barbarian'] * 2, xp=2000, maxHp=20, abilityScores=dict(SCORES),
                         featChoices=FEATS, levelGrantsByLevel=grant_ledger(2))
        self.assertEqual(rage_uses_per_day(self.core, {'barbarian': 2}, alignment_id='CN'), 1)
        lawful = change_character_alignment(self.core, barbarian, 'LG', at_seconds=40)['character']
        self.assertEqual(lawful['fallenClassIds'], [], 'barbarian policy never locks')
        self.assertEqual(lawful['alignmentChangeHistory'][-1]['classes']['barbarian']['features'],
                         'lose-rage-only')
        self.assertEqual(rage_uses_per_day(self.core, {'barbarian': 2}, alignment_id='LG'), 0)
        self.assertEqual(rage_uses_per_day(self.core, {'barbarian': 2},
                                          alignment_id=lawful['alignment']), 0)
        with self.assertRaisesRegex(ValueError, 'ineligible'):
            record_level_choices(self.core, lawful, 'human', class_id='barbarian', xp_award=1000,
                                 choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                                              featChoices=[]))
        again = change_character_alignment(self.core, lawful, 'CN', at_seconds=50)['character']
        self.assertEqual(rage_uses_per_day(self.core, {'barbarian': 2},
                                          alignment_id=again['alignment']), 1,
                         'rage returns automatically once non-lawful')

    def test_suppressed_prestige_class_strips_and_restores_sheet_numbers(self):
        kept = class_sheet_modifiers(self.core, {'dwarven-defender': 5}, alignment_id='LN')
        suppressed = class_sheet_modifiers(self.core, {'dwarven-defender': 5}, alignment_id='CG')
        self.assertGreater(len(kept[0]), len(suppressed[0]))
        self.assertEqual(class_sheet_modifiers(self.core, {'dwarven-defender': 5},
                                              alignment_id='LN')[0], kept[0])

    def test_live_alignment_drives_alignment_based_sheet_effects(self):
        history = dict(characterLevel=1, classLevels={'cleric': 1},
                       classBaseCombat=dict(bab=0, fort=2, ref=0, will=2))
        scores = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
        unholy = dict(instanceId='blade', itemId='weapon:longsword', proficient=True, held=True,
                      alignmentPropertyIds=['unholy'])

        def sheet(character):
            facts = live_alignment_facts(character)
            return derive_sheet(self.core, history, 'human', scores, equipment=[unholy],
                                alignment_id=facts['alignmentId'],
                                fallen_class_ids=facts['fallenClassIds'])

        character = dict(classChoices=['cleric'], xp=0, abilityScores=dict(scores), maxHp=8,
                         levelGrantsByLevel={'1': grant_ledger(1)['1']}, featChoices=FEATS,
                         alignment='NG')
        opposed = sheet(character)
        self.assertEqual(opposed['negativeLevels']['count'], 1,
                         'an unholy weapon opposes a good wielder')
        self.assertEqual(opposed['saves']['will'], 3,
                         'base 2 + Wis +2, minus one negative-level save penalty')
        converted = change_character_alignment(self.core, character, 'CE', at_seconds=5)['character']
        clean = sheet(converted)
        self.assertEqual(clean['negativeLevels']['count'], 0,
                         'the same wielder is unopposed after converting')
        self.assertEqual(clean['saves']['will'], 4)

    def test_sheet_drops_a_fallen_paladins_divine_grace(self):
        history = dict(characterLevel=6, classLevels={'paladin': 6},
                       classBaseCombat=dict(bab=6, fort=5, ref=2, will=5))
        scores = dict(str=10, dex=10, con=12, int=10, wis=10, cha=16)
        kept = derive_sheet(self.core, history, 'human', scores, alignment_id='LG')
        fallen = change_character_alignment(self.core, self.paladin_fighter(), 'CG')['character']
        stripped = derive_sheet(self.core, history, 'human', scores, alignment_id='CG',
                                fallen_class_ids=fallen['fallenClassIds'])
        self.assertGreater(kept['saves']['fort'], stripped['saves']['fort'],
                           'divine grace disappears from the sheet while fallen')

    def test_status_report_and_live_facts_defaults(self):
        self.assertIsNone(live_alignment_facts(self.paladin_fighter()))
        changed = change_character_alignment(self.core, self.paladin_fighter(), 'CG')['character']
        report = alignment_status_report(self.core, changed)
        self.assertEqual(report['alignmentId'], 'CG')
        self.assertEqual(report['classes']['paladin']['features'], 'retain-proficiencies-only')
        self.assertFalse(report['domainConflict'])


class ClericDomainConsequenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def cleric(self, domains=('good', 'healing'), alignment_id='NG'):
        scores = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
        feats = [{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}]
        return record_level_choices(self.core, dict(classChoices=[], xp=0,
                                                    abilityScores=dict(scores), maxHp=0),
                                    'human', class_id='cleric', xp_award=0,
                                    choices=dict(hitDieRoll=8, abilityIncreases={},
                                                 skillRanks={'concentration': 4}, featChoices=feats,
                                                 domains=list(domains)),
                                    current_alignment=dict(alignmentId=alignment_id, deityKnown=True))

    def test_conflicting_domains_lock_the_cleric_until_atonement(self):
        changed = change_character_alignment(self.core, self.cleric(), 'CE', at_seconds=100,
                                             deity_known=True)
        self.assertEqual(changed['character']['fallenClassIds'], ['cleric'])
        self.assertTrue(changed['change']['domainConflict'])
        self.assertEqual(changed['change']['classes']['cleric']['features'],
                         'retain-armor-shield-simple-weapons')
        with self.assertRaisesRegex(ValueError, 'atonement'):
            plan_cast(self.core, 'cleric', 'cure-light-wounds', 14,
                      fallen_class_ids=changed['character']['fallenClassIds'])

    def test_atonement_requires_domain_rededication(self):
        changed = change_character_alignment(self.core, self.cleric(), 'CE', deity_known=True)['character']
        with self.assertRaisesRegex(ValueError, 'recorded domains still conflict'):
            commit_atonement(self.core, changed, 'cleric')
        back = change_character_alignment(self.core, changed, 'NG', deity_known=True)['character']
        atoned = commit_atonement(self.core, back, 'cleric', at_seconds=400)
        self.assertEqual(atoned['character']['fallenClassIds'], [])
        self.assertEqual(atoned['restored'], dict(classId='cleric', advancement='eligible'))

    def test_compatible_change_never_locks_the_cleric(self):
        changed = change_character_alignment(self.core, self.cleric(), 'CG', deity_known=True)
        self.assertEqual(changed['character']['fallenClassIds'], [])
        self.assertFalse(changed['change']['domainConflict'])


class LiveStateAdvancementTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(PATH.read_bytes())

    def test_live_alignment_validates_future_levels_without_explicit_facts(self):
        scores = dict(str=10, dex=10, con=12, int=10, wis=14, cha=10)
        feats = [{'featId': 'toughness'}, {'featId': 'iron-will', 'source': 'racial'}]
        cleric = record_level_choices(self.core, dict(classChoices=[], xp=0,
                                                      abilityScores=dict(scores), maxHp=0),
                                      'human', class_id='cleric', xp_award=0,
                                      choices=dict(hitDieRoll=8, abilityIncreases={},
                                                   skillRanks={'concentration': 4}, featChoices=feats,
                                                   domains=['good', 'healing']),
                                      current_alignment=dict(alignmentId='NG', deityKnown=True))
        self.assertEqual(cleric['alignment'], 'NG')
        self.assertEqual(cleric['alignmentFacts'], dict(deityKnown=True))
        fighter = record_level_choices(self.core, cleric, 'human', class_id='fighter', xp_award=1000,
                                       choices=dict(hitDieRoll=10, abilityIncreases={}, skillRanks={},
                                                    featChoices=[]))
        self.assertEqual(fighter['alignment'], 'NG',
                         'leveling without explicit facts keeps the live alignment')
        lawful = change_character_alignment(self.core, fighter, 'LN', at_seconds=60)['character']
        with self.assertRaisesRegex(ValueError, 'ineligible'):
            record_level_choices(self.core, lawful, 'human', class_id='bard', xp_award=2000,
                                 choices=dict(hitDieRoll=6, abilityIncreases={}, skillRanks={},
                                              featChoices=[]))
        grown = record_level_choices(self.core, lawful, 'human', class_id='cleric', xp_award=2000,
                                     choices=dict(hitDieRoll=6, abilityIncreases={}, skillRanks={},
                                                  featChoices=[dict(featId='great-fortitude')]))
        self.assertEqual(grown['alignment'], 'LN')
        self.assertEqual(grown['alignmentByLevel']['2']['alignmentId'], 'NG',
                         'selection-time facts stay untouched')
        self.assertEqual(grown['alignmentByLevel']['3']['alignmentId'], 'LN')


if __name__ == '__main__':
    unittest.main()
