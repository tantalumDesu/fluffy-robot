"""Rod powers — the audit gap 5 rods slice — vs POTIONS RINGS AND RODS.txt.

Rods activate under the transcribed 'rod' family policy ("details ... vary
from item to item"), so actions and provocation are caller-confirmed prose
facts through the command-word transaction. Seven rods type (two grants,
five command-word power sets); eleven stay reference-only. Canon:
POTIONS RINGS AND RODS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import item_family, speak_command_word
from tools.item_custody import add_item, new_inventory
from tools.level_history import replay_level_history

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
TYPED = ('splendor', 'alertness', 'enemy-detection',
         'metal-and-mineral-detection', 'immovable', 'wonder',
         'thunder-and-lightning')
STAYS = ('absorption', 'cancellation', 'flailing', 'flame-extinguishing',
         'lordly-might', 'negation', 'python', 'rulership', 'security',
         'viper', 'withering')


class RodTypingTest(unittest.TestCase):
    """Seven rods type; eleven stay reference-only with family needs."""

    def test_the_typed_set(self):
        for slug in TYPED:
            item = ITEMS['magic:rods:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertEqual(item['family'], 'rod', slug)
            self.assertTrue(item.get('itemGrants') or item.get('commandWordPowers'),
                            slug)

    def test_the_reference_only_set(self):
        for slug in STAYS:
            item = ITEMS['magic:rods:' + slug]
            self.assertEqual(item['resolution'], 'reference-only', slug)
            self.assertEqual(item['family'], 'rod', slug)

    def test_counts(self):
        rods = [iid for iid in ITEMS if iid.startswith('magic:rods:')]
        self.assertEqual(len(rods), 18)
        self.assertEqual(sum(1 for iid in rods
                             if ITEMS[iid]['resolution'] == 'supported-workflow'), 7)

    def test_the_rod_policy_is_transcribed_and_per_item(self):
        policy = (CORE['inventory']['magicAccessoryTables']
                  ['activationTimingByMethodId']['command-word']['familyPoliciesById']['rod'])
        self.assertEqual(policy['defaultAction'], None)
        self.assertEqual(policy['requiresItemProse'], True)
        self.assertEqual(policy['source']['file'], 'POTIONS RINGS AND RODS.txt')
        self.assertEqual(item_family(CORE, ITEMS['magic:rods:immovable']), 'rod')


class RodGrantTest(unittest.TestCase):
    """Possessed grants: splendor's Charisma, alertness's initiative."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])
        cls.scores = dict.fromkeys(('str', 'dex', 'con', 'int', 'wis', 'cha'), 10)

    def sheet(self, state):
        return derive_sheet(CORE, self.history, 'human', self.scores,
                            inventory_state=state, actor_id='hero')

    def carried(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:rods:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def test_splendor_charisma_while_carried(self):
        plain = self.sheet(new_inventory())
        state, key = self.carried('splendor')
        sheet = self.sheet(state)
        self.assertEqual(sheet['abilityScores']['cha']
                         - plain['abilityScores']['cha'], 4)
        grant = ITEMS['magic:rods:splendor']['itemGrants'][0]
        self.assertEqual((grant['scope'], grant['modifier']['bonusType']),
                         ('possessed', 'enhancement'))

    def test_alertness_initiative_while_carried(self):
        plain = self.sheet(new_inventory())
        state, key = self.carried('alertness')
        sheet = self.sheet(state)
        self.assertEqual(sheet['initiativeModifier']
                         - plain['initiativeModifier'], 1)
        grant = ITEMS['magic:rods:alertness']['itemGrants'][0]
        self.assertEqual((grant['scope'], grant['modifier']['bonusType']),
                         ('possessed', 'insight'))


class RodCommandWordTest(unittest.TestCase):
    """Powers activate under the rod policy: caller-confirmed facts."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['fighter'])

    def carried(self, slug):
        state, key = add_item(CORE, new_inventory(), 'magic:rods:' + slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def turn(self, actor='hero'):
        encounter, _ = start_next_turn(new_encounter([actor]))
        return encounter

    def activate(self, slug, power_id, *, attempt, daily, action='standard',
                 provokes=False, carried=None):
        state, key = carried if carried is not None else self.carried(slug)
        inventory, spent, receipt = speak_command_word(
            CORE, state, self.turn(), 'hero', key, attempt_id=attempt,
            power_id=power_id, caller_action=action, caller_provokes=provokes,
            daily_limit=daily, day_id=1)
        # The chain handle carries the UPDATED inventory: the next
        # activation in the same test must see the counters.
        return inventory, spent, receipt, (inventory, key)

    def test_rods_refuse_default_timing(self):
        state, key = self.carried('enemy-detection')
        with self.assertRaisesRegex(ValueError, 'confirm-action-and-provocation'):
            speak_command_word(CORE, state, self.turn(), 'hero', key,
                               attempt_id='bare', power_id='enemy-sweep')

    def test_enemy_detection_counts_three_daily_uses(self):
        inventory, spent, receipt, carried = self.activate(
            'enemy-detection', 'enemy-sweep', attempt='s1', daily=3)
        self.assertEqual((receipt['action'], receipt['provokes']),
                         ('standard', False))
        self.assertEqual(receipt['usage']['usesRemaining'], 2)
        inventory, _, receipt, carried = self.activate(
            'enemy-detection', 'enemy-sweep', attempt='s2', daily=3, carried=carried)
        self.assertEqual(receipt['usage']['usesRemaining'], 1)
        inventory, _, receipt, carried = self.activate(
            'enemy-detection', 'enemy-sweep', attempt='s3', daily=3, carried=carried)
        self.assertEqual(receipt['usage']['usesRemaining'], 0)
        from tools.item_command_word import command_word_plan
        state, key = carried
        plan = command_word_plan(CORE, inventory, 'hero', key,
                                 power_id='enemy-sweep', caller_action='standard',
                                 caller_provokes=False, daily_limit=3, day_id=1)
        self.assertIn('no-daily-uses-remaining', plan['blockerIds'])

    def test_immovable_rod_toggles(self):
        state, key = self.carried('immovable')  # instance key drives state
        enc = self.turn()
        on, spent, receipt = speak_command_word(
            CORE, state, enc, 'hero', key, attempt_id='i1', power_id='anchor-toggle',
            caller_action='move', caller_provokes=False, toggle=True)
        self.assertTrue(on['itemsByInstanceId'][key]['state']
                        ['commandWordPowersById']['anchor-toggle']['active'])
        off, _, receipt = speak_command_word(
            CORE, on, enc, 'hero', key, attempt_id='i2', power_id='anchor-toggle',
            caller_action='move', caller_provokes=False, toggle=False)
        self.assertFalse(off['itemsByInstanceId'][key]['state']
                         ['commandWordPowersById']['anchor-toggle']['active'])

    def test_thunder_and_lightning_daily_powers(self):
        inventory, _, receipt, (state, key) = self.activate(
            'thunder-and-lightning', 'thunderclap', attempt='tc1', daily=1)
        thunderclap = next(p for p in
                           ITEMS['magic:rods:thunder-and-lightning']['commandWordPowers']
                           if p['id'] == 'thunderclap')
        self.assertEqual(thunderclap['payload']['comparableTo'], 'shout')
        from tools.item_command_word import command_word_plan
        plan = command_word_plan(CORE, inventory, 'hero', key,
                                 power_id='thunderclap', caller_action='standard',
                                 caller_provokes=False, daily_limit=1, day_id=1)
        self.assertIn('no-daily-uses-remaining', plan['blockerIds'])
        # The other daily powers keep separate counters.
        inventory, _, receipt, _ = self.activate(
            'thunder-and-lightning', 'lightning-stroke', attempt='ls1', daily=1,
            carried=(state, key))
        stroke = next(p for p in
                      ITEMS['magic:rods:thunder-and-lightning']['commandWordPowers']
                      if p['id'] == 'lightning-stroke')
        self.assertEqual(stroke['payload']['damage']['dice'], '9d6')

    def test_the_week_window_powers_stay_unwired(self):
        tnl = ITEMS['magic:rods:thunder-and-lightning']
        self.assertIn('week-window decision', tnl['unwiredAbilityText'])
        self.assertEqual({p['id'] for p in tnl['commandWordPowers']},
                         {'thunder-strike', 'lightning-spark', 'thunderclap',
                          'lightning-stroke'})
        splendor = ITEMS['magic:rods:splendor']
        self.assertIn('week-window decision', splendor['unwiredAbilityText'])

    def test_wonder_transcribes_the_full_table(self):
        power = ITEMS['magic:rods:wonder']['commandWordPowers'][0]
        table = power['payload']['effectTable']
        self.assertEqual(len(table), 22)
        self.assertEqual(table[0],
                         'Slow creature pointed at for 10 rounds (Will DC 15 negates).')
        self.assertEqual(table[-1],
                         'Flesh to stone (or stone to flesh if target is stone already) '
                         'if target is within 60 ft. (Fortitude DC 18 negates).')
        self.assertEqual(power['payload']['effectResolution'],
                         'caller-adjudicated-random')

    def test_declared_powers_match_the_prose_sets(self):
        self.assertEqual([p['id'] for p in ITEMS['magic:rods:alertness']['commandWordPowers']],
                         ['held-detection', 'planted-alertness', 'planted-animate'])
        held = ITEMS['magic:rods:alertness']['commandWordPowers'][0]['payload']
        self.assertEqual(held['choices'],
                         ['detect-evil', 'detect-good', 'detect-chaos', 'detect-law',
                          'detect-magic', 'discern-lies', 'light', 'see-invisibility'])
        self.assertEqual([p['id'] for p in
                          ITEMS['magic:rods:metal-and-mineral-detection']['commandWordPowers']],
                         ['metal-sweep'])
        metal = ITEMS['magic:rods:metal-and-mineral-detection']['commandWordPowers'][0]
        self.assertEqual((metal['action'], metal['dailyLimit']), ('full-round', None))


if __name__ == '__main__':
    unittest.main()
