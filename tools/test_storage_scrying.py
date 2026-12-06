"""The storage and scrying slice — glove, blessed book, spoon, medallion,
helm, mirror.

The glove of storing joins the container family (one palm compartment, one
one-hand item, 20 pounds, negligible stored weight, free retrieval). The
blessed book opens a spellbook record with its own zero materials rate
against the standard books' 100 gp per page. The sustaining spoon, the
medallion of thoughts, the helm of telepathy, and the mirror of mental
prowess stamp onto the command-word machine's pools: at-will thoughts and
messages, the helm's once-per-day suggestion, the mirror's once-per-week
legend-lore question on the rolling seven-day window. The thoughts, views,
portals, and gruel stay caller-side. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_containers import place_in_container, retrieve_from_container
from tools.item_custody import add_item, new_inventory
from tools.spellbooks import inscribe_understood_spell, new_spellbook, open_blessed_book

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
RULE = CORE['magic']['wizardSpellbook']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def hold(slug, actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


def carry_gear(inventory, slug, actor_id='hero'):
    return add_item(CORE, inventory, slug, dict(kind='carrier', actorId=actor_id),
                    owner_id=actor_id)


def learning(spell_id='magic-missile', understood_day=5):
    return dict(understoodAtDayBySpellId={spell_id: understood_day}, knownSpellIds=[],
                failedRanksBySpellId={})


class BlessedBookTest(unittest.TestCase):
    """The blessed book's 1,000 pages fill without the 100-gp-per-page cost."""

    def test_the_profile(self):
        item = ITEMS['magic:wondrous:blessed-book']
        self.assertEqual(item['resolution'], 'supported-workflow')
        profile = item['blessedBookProfile']
        self.assertEqual((profile['pages'], profile['waivesMaterialsGpPerPage']),
                         (1000, 100))
        self.assertTrue(profile['neverFoundInscribed'])

    def test_the_blessed_record_waives_the_materials_rate(self):
        books = open_blessed_book(CORE, {}, 'bb-1')
        record = books['bb-1']
        self.assertEqual((record['itemId'], record['capacityPages'],
                          record['materialsGpPerPage']),
                         ('magic:wondrous:blessed-book', 1000, 0))
        result = inscribe_understood_spell(CORE, learning(), record, 'magic-missile',
                                           start_day=5, day=6, materials_gp=0)
        self.assertEqual(result['materialsGpSpent'], 0)
        self.assertEqual(result['book']['spellsById'], {'magic-missile': 1})

    def test_the_standard_book_still_charges_the_transcribed_rate(self):
        book = new_spellbook(CORE, 'std-1')
        self.assertEqual(book['capacityPages'], RULE['standardPages'])
        self.assertIsNone(book.get('materialsGpPerPage'))
        result = inscribe_understood_spell(CORE, learning(), book, 'magic-missile',
                                           start_day=5, day=6, materials_gp=100)
        self.assertEqual(result['materialsGpSpent'], 100)

    def test_the_blessed_book_needs_the_full_day_still(self):
        books = open_blessed_book(CORE, {}, 'bb-2')
        with self.assertRaisesRegex(ValueError, 'Inscription requires a full day'):
            inscribe_understood_spell(CORE, learning(), books['bb-2'], 'magic-missile',
                                      start_day=5, day=5, materials_gp=0)


class GloveOfStoringTest(unittest.TestCase):
    """The glove stores one one-hand item of at most 20 pounds, freely."""

    def test_the_profile(self):
        profile = ITEMS['magic:wondrous:glove-of-storing']['containerProfile']
        palm, = profile['compartments']
        self.assertEqual((palm['contentsCountLimit'], palm['contentsWeightLimitLb']),
                         (1, 20))
        self.assertTrue(palm['requiresHeldInWearingHand'])
        self.assertFalse(profile['contentsCountTowardCarriedWeight'])
        self.assertEqual(profile['retrieval']['action'], 'free')
        self.assertFalse(profile['retrieval']['provokesAttackOfOpportunity'])
        self.assertTrue(profile['stasis']['spellDurationsContinue'])
        self.assertIn('appears instantly', profile['stasis']['suppressedOrDispelled'])

    def test_the_store_and_retrieve_transactions(self):
        inventory, glove = hold('glove-of-storing')
        inventory, dagger = carry_gear(inventory, 'gear:bedroll')
        inventory, receipt = place_in_container(CORE, inventory, dagger, glove,
                                                compartment_id='palm')
        self.assertEqual(receipt['placedInstanceId'], dagger)
        self.assertEqual(inventory['itemsByInstanceId'][dagger]['location'],
                         dict(kind='container', containerInstanceId=glove))
        inventory, encounter, receipt = retrieve_from_container(
            CORE, inventory, dagger, encounter=clock(9006), retriever_id='hero')
        self.assertEqual(receipt['action'], 'free')
        self.assertFalse(receipt['provokesAttackOfOpportunity'])
        self.assertEqual(inventory['itemsByInstanceId'][dagger]['location'],
                         dict(kind='carrier', actorId='hero'))

    def test_the_one_item_gate(self):
        inventory, glove = hold('glove-of-storing')
        inventory, first = carry_gear(inventory, 'gear:bedroll')
        inventory, receipt = place_in_container(CORE, inventory, first, glove,
                                                compartment_id='palm')
        inventory, second = carry_gear(inventory, 'gear:blanket-winter')
        with self.assertRaisesRegex(ValueError, 'already holds its stated 1 items'):
            place_in_container(CORE, inventory, second, glove,
                               compartment_id='palm')

    def test_the_weight_limit(self):
        inventory, glove = hold('glove-of-storing')
        heavy = next((key for key, item in ITEMS.items()
                      if (item.get('weightLb') or 0) > 20 and item.get('kind') == 'gear'),
                     None)
        if heavy is None:
            self.skipTest('no typed gear heavier than 20 pounds')
        inventory, heavy_key = add_item(CORE, inventory, heavy,
                                        dict(kind='carrier', actorId='hero'),
                                        owner_id='hero')
        with self.assertRaisesRegex(ValueError, 'content limit exceeded'):
            place_in_container(CORE, inventory, heavy_key, glove,
                               compartment_id='palm')


class PooledScryingTest(unittest.TestCase):
    """The spoon, medallion, helm, and mirror ride the command-word pools."""

    def sound(self, slug, power_id, attempt_id='try-1', seconds=9000, **overrides):
        inventory, key = hold(slug)
        encounter = clock(seconds)
        facts = dict(caller_action='standard', caller_provokes=False)
        facts.update(overrides)
        return speak_command_word(CORE, inventory, encounter, 'hero', key,
                                  attempt_id=attempt_id, power_id=power_id, **facts), key

    def test_the_typed_set(self):
        expected = {'sustaining-spoon': 1, 'medallion-of-thoughts': 1,
                    'helm-of-telepathy': 3, 'mirror-of-mental-prowess': 4}
        for slug, count in expected.items():
            item = ITEMS['magic:wondrous:' + slug]
            self.assertEqual(item['resolution'], 'supported-workflow', slug)
            self.assertEqual(len(item['commandWordPowers']), count, slug)
        self.assertEqual([row['id'] for row in
                          ITEMS['magic:wondrous:helm-of-telepathy']['commandWordPowers']],
                         ['detect-thoughts', 'telepathic-message', 'implant-suggestion'])
        self.assertEqual([row['id'] for row in
                          ITEMS['magic:wondrous:mirror-of-mental-prowess']['commandWordPowers']],
                         ['read-reflected-thoughts', 'clairvoyant-viewing',
                          'step-through', 'legend-lore-question'])

    def test_the_at_will_powers_do_not_gate(self):
        row = ITEMS['magic:wondrous:medallion-of-thoughts']['commandWordPowers'][0]
        self.assertTrue(row['payload']['atWill'])
        for attempt in range(3):
            (inventory, spent, receipt), key = self.sound('medallion-of-thoughts',
                                                          'read-thoughts',
                                                          attempt_id=f'at-{attempt}')
            self.assertEqual(receipt['status'], 'activated')

    def test_the_helm_suggestion_is_once_per_day(self):
        (inventory, spent, receipt), key = self.sound('helm-of-telepathy',
                                                      'implant-suggestion',
                                                      daily_limit=1, day_id=0)
        self.assertEqual(receipt['usage']['uses'], 1)
        row = ITEMS['magic:wondrous:helm-of-telepathy']['commandWordPowers'][2]
        self.assertEqual(row['payload']['save'], dict(kind='Will', dc=14,
                                                      mode='negates'))

    def test_the_spoon_fills_one_vessel_per_day(self):
        row = ITEMS['magic:wondrous:sustaining-spoon']['commandWordPowers'][0]
        self.assertEqual(row['dailyLimit'], 1)
        self.assertEqual(row['payload']['feeds'], 'up to four humans per day')
        (inventory, spent, receipt), key = self.sound('sustaining-spoon', 'fill-gruel',
                                                      daily_limit=1, day_id=0)
        self.assertEqual(receipt['usage']['uses'], 1)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9006), 'hero', key,
                               attempt_id='spoon-2', power_id='fill-gruel',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=1, day_id=0)

    def test_the_mirror_question_runs_the_rolling_seven_days(self):
        (inventory, spent, receipt), key = self.sound('mirror-of-mental-prowess',
                                                      'legend-lore-question',
                                                      weekly_limit=1)
        self.assertEqual(receipt['weekUsesRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'no-weekly-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9000 + 6 * 86400), 'hero', key,
                               attempt_id='mirror-2', power_id='legend-lore-question',
                               caller_action='standard', caller_provokes=False,
                               weekly_limit=1)
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9000 + 7 * 86400), 'hero', key,
            attempt_id='mirror-3', power_id='legend-lore-question',
            caller_action='standard', caller_provokes=False, weekly_limit=1)
        self.assertEqual(receipt['weekUsesRemaining'], 0)

    def test_the_mirror_portal_payload(self):
        row = ITEMS['magic:wondrous:mirror-of-mental-prowess']['commandWordPowers'][2]
        portal = row['payload']['portal']
        self.assertTrue(portal['invisible'])
        self.assertTrue(portal['closesOnReturn'])
        self.assertEqual(portal['selfClosesAfter'], dict(unit='hour', amount=24))
        self.assertEqual(portal['notice']['intelligenceLimit'], 12)
        self.assertIn('caller-side', row['payload']['worldResolution'])


if __name__ == '__main__':
    unittest.main()
