"""Intelligent item tables, ego, misalignment, dominance, generation, and the
in-play binding."""
import unittest
from copy import deepcopy

from tools.core_cache import load_core
from tools.intelligent_items import (alignment_corresponds, bind_intelligence, bound_intelligence,
                                     dominance_check, ego_score, misaligned_wielder_levels,
                                     release_personality_conflict, resolve_generation,
                                     resolve_personality_conflict, wielder_penalty)
from tools.item_custody import add_item, new_inventory

CORE = load_core()
RULES = CORE['inventory']['intelligentItemRules']


class TableTranscriptionTest(unittest.TestCase):
    """The d% tables and the prose rules land from the user-supplied source."""

    def test_alignment_rows(self):
        rows = RULES['alignment']['rows']
        self.assertEqual([(row['rollFrom'], row['rollThrough'], row['code'])
                          for row in rows],
                         [(1, 5, 'CG'), (6, 15, 'CN'), (16, 20, 'CE'), (21, 25, 'NE'),
                          (26, 30, 'LE'), (31, 55, 'LG'), (56, 60, 'LN'), (61, 80, 'NG'),
                          (81, 100, 'N')])
        self.assertEqual([row['code'] for row in rows if row['starred']],
                         ['CN', 'NE', 'LN', 'NG'])
        self.assertTrue(RULES['alignment']['asteriskNote'].startswith(
            'The item can also be used by any character whose alignment'))

    def test_capability_rows(self):
        rows = RULES['capabilitiesRoll']['rows']
        self.assertEqual(len(rows), 8)
        self.assertEqual((rows[0]['scores'], rows[0]['communication'],
                          rows[0]['lesserPowers'], rows[0]['priceModifierCp'],
                          rows[0]['senses']),
                         ([12, 12, 10], ['Empathy'], 1, 100000, '30 ft. vision and hearing'))
        self.assertEqual((rows[-1]['scores'], rows[-1]['communication'],
                          rows[-1]['lesserPowers'], rows[-1]['greaterPowers'],
                          rows[-1]['priceModifierCp']),
                         ([19, 19, 10], ['Speech', 'telepathy'], 4, 3, 1500000))
        self.assertEqual(rows[5]['communicationFootnotes'], [3, 4])  # the d98 row
        self.assertTrue(RULES['capabilitiesRoll']['footnotes']['2'].startswith(
            'Like a character, an intelligent item speaks Common'))

    def test_power_purpose_and_dedicated_tables(self):
        self.assertEqual(len(RULES['lesserPowers']['rows']), 22)
        self.assertEqual(RULES['lesserPowers']['rows'][0]['power'], 'Item can bless its allies 3/day')
        self.assertEqual(RULES['lesserPowers']['rows'][0]['priceModifierCp'], 100000)
        self.assertEqual(len(RULES['greaterPowers']['rows']), 22)
        self.assertEqual(RULES['greaterPowers']['rows'][-1]['power'],
                         'Item can use detect thoughts at will')
        self.assertEqual(RULES['greaterPowers']['rows'][-1]['priceModifierCp'], 4400000)
        purposes = RULES['purposeRoll']['rows']
        self.assertEqual(len(purposes), 11)
        self.assertTrue(purposes[0]['starred'])  # defeat/slay diametrically opposed alignment
        self.assertTrue(purposes[-1]['chooseOne'])
        self.assertEqual(RULES['dedicatedPowers']['rows'][0]['power'], 'Item can use ice storm')
        self.assertEqual(len(RULES['dedicatedPowers']['rows']), 17)

    def test_ego_table(self):
        points = {row['id']: row['points'] for row in RULES['egoPoints']['rows']}
        self.assertEqual((points['greater-power'], points['special-purpose-and-dedicated-power'],
                          points['enhancement-bonus']), (2, 4, 1))


class EgoTest(unittest.TestCase):
    """Ego scores from the parsed point table."""

    def test_a_fully_equipped_item(self):
        ego = ego_score(CORE, enhancement_bonus=5, special_ability_bonus=2, lesser_powers=3,
                        greater_powers=2, special_purpose=True, telepathy=True, read_magic=True,
                        intelligence_bonus=2, charisma_bonus=1)
        self.assertEqual(ego['total'], 23)
        self.assertIn(dict(id='greater-power', count=2, pointsEach=2, points=4), ego['breakdown'])

    def test_rejects_nonsense(self):
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            ego_score(CORE, enhancement_bonus=-1)
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            ego_score(CORE, lesser_powers='three')


class MisalignmentTest(unittest.TestCase):
    """The pickup negative level: exact or starred-portion correspondence."""

    def test_corresponding_alignments(self):
        self.assertTrue(alignment_corresponds(CORE, item_alignment='LG',
                                              character_alignment='LG'))
        # An asterisked row admits the nonneutral portion's axis.
        self.assertTrue(alignment_corresponds(CORE, item_alignment='CN',
                                              character_alignment='CE'))
        self.assertTrue(alignment_corresponds(CORE, item_alignment='NG',
                                              character_alignment='CG'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='CN',
                                               character_alignment='LG'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='LG',
                                               character_alignment='CG'))
        # The unstarred Neutral row matches only true neutrality.
        self.assertTrue(alignment_corresponds(CORE, item_alignment='N', character_alignment='N'))
        self.assertFalse(alignment_corresponds(CORE, item_alignment='N', character_alignment='CN'))

    def test_levels_by_ego_band(self):
        bands = [(10, 1), (19, 1), (20, 2), (29, 2), (30, 3), (40, 3)]
        for ego, levels in bands:
            receipt = misaligned_wielder_levels(CORE, item_alignment='LG',
                                                character_alignment='CG', ego=ego)
            self.assertEqual(receipt['negativeLevels'], levels, ego)
            self.assertFalse(receipt['neverActualLevelLoss'] is False)
        self.assertEqual(misaligned_wielder_levels(CORE, item_alignment='CN',
                                                   character_alignment='CN', ego=35)
                         ['negativeLevels'], 0)

    def test_unknown_alignments_raise(self):
        with self.assertRaisesRegex(ValueError, 'Unknown alignment'):
            misaligned_wielder_levels(CORE, item_alignment='QG', character_alignment='LG', ego=5)


class DominanceTest(unittest.TestCase):
    """Will DC = ego; the item wins on the possessor's failure."""

    def test_the_contest(self):
        self.assertEqual(dominance_check(CORE, item_ego=25, will_save_total=25)['dominant'],
                         'possessor')
        receipt = dominance_check(CORE, item_ego=25, will_save_total=24)
        self.assertEqual(receipt['dominant'], 'item')
        self.assertEqual(receipt['willSaveDc'], 25)
        self.assertEqual(receipt['lasts'], 'one day or until a critical situation')
        self.assertFalse(dominance_check(CORE, item_ego=15, will_save_total=14)
                         ['ego20OrHigherAlwaysConsidersItselfSuperior'])
        self.assertTrue(dominance_check(CORE, item_ego=30, will_save_total=30)
                        ['ego20OrHigherAlwaysConsidersItselfSuperior'])


class GenerationTest(unittest.TestCase):
    """d100 rolls resolve against the tables; counts and duplicates check."""

    def test_a_d98_generation(self):
        receipt = resolve_generation(CORE, alignment_roll=40, capabilities_roll=98,
                                     lesser_rolls=[7, 14, 21], greater_rolls=[5],
                                     purpose_roll=62, dedicated_roll=70)
        self.assertEqual(receipt['alignment']['code'], 'LG')
        self.assertEqual(receipt['capabilities']['scores'], [17, 17, 10])
        self.assertEqual(receipt['capabilities']['priceModifierCp'], 900000)
        self.assertEqual([p['power'] for p in receipt['lesserPowers']],
                         ['Item can use faerie fire 3/day',
                          'Item has deathwatch continually active',
                          'Item can use detect magic at will'])
        self.assertEqual(receipt['greaterPowers'][0]['power'],
                         'Item can detect opposing alignment at will')
        self.assertEqual(receipt['purpose']['purpose'],
                         'Defend a particular race or kind of creature')
        self.assertEqual(receipt['dedicatedPower']['power'],
                         'Item can use mass inflict light wounds')
        self.assertTrue(receipt['dedicatedPower']['operatesOnlyInPursuitOfSpecialPurpose'])

    def test_counts_and_duplicates_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'calls for 2 lesser and 0 greater'):
            resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 14, 21])
        with self.assertRaisesRegex(ValueError, 'roll again'):
            resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 7])
        with self.assertRaisesRegex(ValueError, 'roll again'):
            resolve_generation(CORE, capabilities_roll=99, lesser_rolls=[7, 14, 21],
                               greater_rolls=[5, 5])
        with self.assertRaisesRegex(ValueError, 'roll a d100'):
            resolve_generation(CORE, capabilities_roll=101, lesser_rolls=[])

    def test_the_overlap_and_choose_one_rows(self):
        # 91 appears in both 86–91 and 91–97; the first range resolves it.
        receipt = resolve_generation(CORE, capabilities_roll=99, lesser_rolls=[7, 14, 21],
                                     greater_rolls=[91, 95])
        self.assertEqual([entry['power'] for entry in receipt['greaterPowers']],
                         ['Item can locate creature 3/day', 'Item can use fear against foes 3/day'])
        receipt = resolve_generation(CORE, capabilities_roll=45, lesser_rolls=[7, 14],
                                     purpose_roll=97)
        self.assertTrue(receipt['purpose']['chooseOne'])
        self.assertEqual(receipt['purpose']['purpose'], 'Choose one')


if __name__ == '__main__':
    unittest.main()


class BindingTest(unittest.TestCase):
    """Generation receipts bind to instances and run the conflict in play."""

    def setUp(self):
        from tools.campaign_ledger import grant_item, new_campaign_ledger
        from tools.item_custody import add_item
        self.inventory = new_inventory()
        state, key = add_item(CORE, self.inventory, 'weapon:longsword', dict(kind='carrier', actorId='hero'),
                              owner_id='hero')
        self.inventory = state
        self.instance_id = key
        self.receipt = resolve_generation(CORE, alignment_roll=40, capabilities_roll=98,
                                          lesser_rolls=[7, 14, 21], greater_rolls=[5],
                                          purpose_roll=62, dedicated_roll=70)
        # The capabilities row rolled [17, 17, 10]; the caller assigns them.
        self.scores = {'int': 17, 'wis': 17, 'cha': 10}

    def test_bind_computes_ego_from_bound_data(self):
        profile = bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                                    scores_by_ability=self.scores, enhancement_bonus=2,
                                    special_ability_bonus=3)
        # +2 enhancement, +3 special abilities, 3 lesser (3), 1 greater (2),
        # special purpose (4), telepathy (1), read languages (1, footnote 3),
        # Int 17 (+3), Wis 17 (+3).
        points = sum(entry['points'] for entry in profile['ego']['breakdown'])
        self.assertEqual(points, 2 + 3 + 3 + 2 + 4 + 1 + 1 + 3 + 3)
        self.assertEqual(profile['ego']['total'], 22)
        self.assertTrue(profile['telepathy'])
        self.assertTrue(profile['readLanguages'])  # the d98 row carries footnote 3

    def test_the_languages_rule_computes_from_the_intelligence_bonus(self):
        profile = bind_intelligence(CORE, self.inventory, self.instance_id,
                                    receipt=self.receipt, scores_by_ability=self.scores)
        self.assertEqual(profile['languagesCount'], 4)  # Common + three points of Int 17

    def test_the_score_assignment_must_be_the_rolled_values(self):
        with self.assertRaises(ValueError):
            bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                              scores_by_ability={'int': 18, 'wis': 17, 'cha': 10})
        swapped = bind_intelligence(CORE, self.inventory, self.instance_id,
                                    receipt=self.receipt,
                                    scores_by_ability={'wis': 17, 'int': 17, 'cha': 10})
        self.assertEqual(swapped['scoresByAbility'], self.scores)

    def test_double_binding_and_unknown_powers_refuse(self):
        bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                          scores_by_ability=self.scores)
        with self.assertRaises(ValueError):
            bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                              scores_by_ability=self.scores)
        forged = dict(self.receipt, lesserPowers=[dict(self.receipt['lesserPowers'][0], power='Grants wishes')])
        other = 'this-instance-does-not-exist'
        state, key = add_item(CORE, self.inventory, 'weapon:dagger', dict(kind='carrier', actorId='hero'),
                              owner_id='hero', instance_id=other)
        self.inventory = state
        with self.assertRaises(ValueError):
            bind_intelligence(CORE, self.inventory, other, receipt=forged,
                              scores_by_ability=self.scores)

    def test_charged_and_consumable_items_refuse(self):
        from tools.campaign_ledger import new_campaign_ledger
        from tools.item_custody import add_item
        for item_id in ('magic:wand-light', 'magic:wondrous:elixir-of-love'):
            state, key = add_item(CORE, self.inventory, item_id, dict(kind='carrier', actorId='hero'),
                                  owner_id='hero')
            with self.assertRaises(ValueError):
                bind_intelligence(CORE, state, key, receipt=self.receipt,
                                  scores_by_ability=self.scores)

    def test_the_misaligned_wielder_penalty_uses_the_bound_ego(self):
        bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                          scores_by_ability=self.scores, enhancement_bonus=2,
                          special_ability_bonus=3)
        penalty = wielder_penalty(CORE, self.inventory, self.instance_id,
                                  character_alignment='Chaotic evil')
        self.assertEqual(penalty['negativeLevels'], 2)  # ego 22 in the 20-29 band, LG item, CE wielder
        self.assertEqual(wielder_penalty(CORE, self.inventory, self.instance_id,
                                         character_alignment='Lawful good')['negativeLevels'], 0)

    def test_the_personality_conflict_runs_and_stands_until_released(self):
        bind_intelligence(CORE, self.inventory, self.instance_id, receipt=self.receipt,
                          scores_by_ability=self.scores, enhancement_bonus=2,
                          special_ability_bonus=3)
        failed = resolve_personality_conflict(CORE, self.inventory, self.instance_id,
                                              holder_id='hero', will_save_total=5, day_id=3)
        self.assertTrue(failed['itemDominant'])
        self.assertIn('demandsIfItemDominant', failed['receipt'])
        with self.assertRaises(ValueError):
            resolve_personality_conflict(CORE, self.inventory, self.instance_id,
                                         holder_id='hero', will_save_total=25)
        with self.assertRaises(ValueError):
            # a standing conflict blocks re-resolution for anyone, until the
            # DM releases it (the day elapsed, or a critical situation came)
            resolve_personality_conflict(CORE, self.inventory, self.instance_id,
                                         holder_id='ally', will_save_total=30)
        release_personality_conflict(CORE, self.inventory, self.instance_id,
                                     reason='the day elapsed')
        won = resolve_personality_conflict(CORE, self.inventory, self.instance_id,
                                           holder_id='ally', will_save_total=30)
        self.assertFalse(won['itemDominant'])
        released = release_personality_conflict(CORE, self.inventory, self.instance_id,
                                                reason='a critical situation came')
        self.assertFalse(released['standing'])
        with self.assertRaises(ValueError):
            release_personality_conflict(CORE, self.inventory, self.instance_id,
                                         reason='twice')

    def test_the_ledger_operation_binds_and_records_the_ruling(self):
        from tools.campaign_ledger import grant_item, new_campaign_ledger
        from tools.campaign_save import load_campaign, save_campaign
        from tools.operations import perform_ledger_operation
        ledger = new_campaign_ledger(day_id=3)
        ledger['party'].append('hero')
        granted, key = grant_item(CORE, ledger, 'weapon:longsword', dict(kind='carrier', actorId='hero'),
                                  owner_id='hero')
        (updated, handler_receipt), facade_receipt = perform_ledger_operation(
            CORE, granted, 'bind-intelligence', arguments=dict(
                instance_id=key, receipt=self.receipt, scores_by_ability=self.scores,
                enhancement_bonus=1))
        self.assertEqual(facade_receipt['status'], 'applied')
        self.assertEqual(handler_receipt['egoTotal'], 18)  # +1 enhancement, 3 lesser, 1 greater (2),
        # special purpose 4, telepathy 1, read languages 1, Int +3, Wis +3 — no ability-bonus gear
        ruling = updated['rulings'][-1]
        self.assertEqual(ruling['kind'], 'bind-intelligence')
        self.assertEqual(ruling['dayId'], 3)
        # The bound state persists through a save/load round trip.
        restored, _encounters = load_campaign(save_campaign(updated))
        self.assertEqual(restored['inventory']['itemsByInstanceId'][key]['state']['intelligence']['ego']['total'],
                         18)

    def test_an_unbound_instance_refuses_the_in_play_machines(self):
        with self.assertRaises(ValueError):
            wielder_penalty(CORE, self.inventory, self.instance_id, character_alignment='Lawful good')
        with self.assertRaises(ValueError):
            resolve_personality_conflict(CORE, self.inventory, self.instance_id,
                                         holder_id='hero', will_save_total=10)
        self.assertIsNone(bound_intelligence(CORE, self.inventory, self.instance_id))


if __name__ == '__main__':
    unittest.main()
