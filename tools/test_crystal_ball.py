"""The crystal ball's scrying sensor machine — all five variants — vs
WONDROUS ITEMS.txt.

The device rule ("as with the spell scrying (Will DC 16 negates)") rides
the typed scrying spell's sensor payload at the ball's CL 10th: the
1-hour casting is a caller-timed ritual, the target's Will save carries
the typed knowledge/connection/other-plane modifiers (caller-resolved —
targets are world state, no sheet consumes numbers), a successful save
locks the scryer out of that target for 24 hours, and a failed save puts
a sensor on the target for 10 minutes (one sensor per target). The
variant powers work "through the crystal ball on the target viewed" while
a sensor is live: see invisibility, detect thoughts (Will DC 13 negates),
telepathy with its once-per-day suggestion (Will DC 14 negates), and true
seeing — recorded payloads the caller adjudicates remotely. Canon:
WONDROUS ITEMS.txt (the crystal ball entry and its variant table).
"""
import unittest

from tools.core_cache import load_core
from tools.crystal_ball import save_modifier, scry, use_ball_power
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
SENSOR_EFFECT = CORE['effects']['spellEffectsBySpellId']['scrying'][0]


def encounter(start=0):
    enc, _ = start_next_turn(new_encounter(['hero'], start_seconds=start))
    return enc


def ball(item_id='magic:wondrous:crystal-ball-with-telepathy'):
    ledger = new_inventory()
    ledger, key = add_item(CORE, ledger, item_id,
                           dict(kind='carrier', actorId='hero'), owner_id='hero')
    return ledger, key


def profile_of(item_id):
    return ITEMS[item_id]['scryingProfile']


class ScryingProfileTest(unittest.TestCase):
    """The five balls type on the shared profile with their variant powers."""

    def test_the_shared_profile_stamps(self):
        for item_id in ('magic:wondrous:crystal-ball',
                        'magic:wondrous:crystal-ball-with-see-invisibility',
                        'magic:wondrous:crystal-ball-with-detect-thoughts',
                        'magic:wondrous:crystal-ball-with-telepathy',
                        'magic:wondrous:crystal-ball-with-true-seeing'):
            item = ITEMS[item_id]
            self.assertEqual(item['resolution'], 'supported-workflow', item_id)
            profile = profile_of(item_id)
            self.assertEqual((profile['casterLevel'], profile['willDc'],
                              profile['durationMinutesPerLevel'],
                              profile['successfulSaveLockoutHours']),
                             (10, 16, 1, 24), item_id)
            self.assertEqual(profile['sensorEffectId'], 'scrying', item_id)
            self.assertEqual(item['weightLb'], 7, item_id)

    def test_the_variant_powers_match_the_table(self):
        self.assertEqual(profile_of('magic:wondrous:crystal-ball')['variantPowersById'], {})
        self.assertEqual(sorted(profile_of(
            'magic:wondrous:crystal-ball-with-see-invisibility')['variantPowersById']),
            ['see_invisibility'])
        detect = profile_of(
            'magic:wondrous:crystal-ball-with-detect-thoughts')['variantPowersById']
        self.assertEqual(detect['detect_thoughts'],
                         dict(spellId='detect-thoughts', will=dict(dc=13, mode='negates')))
        telepathy = profile_of(
            'magic:wondrous:crystal-ball-with-telepathy')['variantPowersById']
        self.assertEqual(telepathy['suggestion'],
                         dict(spellId='suggestion', will=dict(dc=14, mode='negates'),
                              oncePerDay=True))
        self.assertIn('silent mental messages', telepathy['telepathy']['channel'])
        self.assertEqual(sorted(profile_of(
            'magic:wondrous:crystal-ball-with-true-seeing')['variantPowersById']),
            ['true_seeing'])


class SaveModifierTest(unittest.TestCase):
    """The typed knowledge/connection/other-plane modifiers."""

    def test_the_modifier_table(self):
        self.assertEqual(save_modifier('none', 'likeness-or-picture'), 8)
        self.assertEqual(save_modifier('secondhand', 'possession-or-garment'), 1)
        self.assertEqual(save_modifier('firsthand'), 0)
        self.assertEqual(save_modifier('familiar', 'body-part-etc', True), -10)
        self.assertEqual(save_modifier('familiar', other_plane=True), 0)

    def test_no_knowledge_needs_a_connection(self):
        with self.assertRaisesRegex(ValueError, 'unless a'):
            save_modifier('none')


class ScryTest(unittest.TestCase):
    """The ball's scrying: ritual, save, lockout, or a live sensor."""

    def setUp(self):
        self.ledger, self.ball = ball()

    def scry(self, attempt_id, target='ogre-1', *, start=0, **kwargs):
        params = dict(ritual_completed=True, target_save_succeeded=False,
                      knowledge_level='firsthand')
        params.update(kwargs)
        return scry(CORE, self.ledger, encounter(start), 'hero', self.ball,
                    attempt_id=attempt_id, target_creature_id=target, **params)

    def test_the_ritual_must_complete(self):
        with self.assertRaisesRegex(ValueError, '1-hour ritual'):
            scry(CORE, self.ledger, encounter(), 'hero', self.ball,
                 attempt_id='s0', target_creature_id='ogre-1',
                 knowledge_level='firsthand', target_save_succeeded=False,
                 ritual_completed=False)

    def test_a_successful_save_locks_the_target_out_for_24_hours(self):
        self.ledger, receipt = self.scry('s1', target_save_succeeded=True,
                                         knowledge_level='secondhand',
                                         connection='likeness-or-picture')
        self.assertEqual(receipt['status'], 'saved')
        self.assertEqual(receipt['save'],
                         dict(dc=16, modifier=3, mode='negates'))
        self.assertEqual(receipt['lockout']['gameSeconds'], 86400)
        with self.assertRaisesRegex(ValueError, '24 hours'):
            self.scry('s2')
        self.ledger, receipt = self.scry('s3', start=86500)
        self.assertEqual(receipt['status'], 'sensor-live')

    def test_a_failed_save_puts_one_sensor_on_the_target(self):
        self.ledger, receipt = self.scry('s1', start=100,
                                         knowledge_level='familiar',
                                         connection='body-part-etc', other_plane=True)
        self.assertEqual(receipt['status'], 'sensor-live')
        self.assertEqual(receipt['saveModifier'], -10)
        self.assertEqual(receipt['sensor']['expiry']['gameSeconds'], 700)
        effect = receipt['sensor']['effect']
        self.assertEqual(effect['sensorSurroundingsFt'], 10)
        self.assertEqual(effect['sensorFollowSpeedFt'], 150)
        self.assertTrue(effect['sensorHasFullVisualAcuity'])
        self.assertIn('message', effect['spellsThroughSensor'])
        self.assertEqual(effect['counterTasks'],
                         dict(learnScryerDc=30, returnScryingDc=50,
                              breakScrying='opposed-caster-level',
                              breakScryingMinimumLevel=21))
        with self.assertRaisesRegex(ValueError, 'One sensor per target'):
            self.scry('s2', start=110)
        # A different target scries freely.
        self.ledger, receipt = self.scry('s3', target='goblin-1', start=110)

    def test_the_sensor_expires_and_the_target_can_be_scried_again(self):
        self.ledger, receipt = self.scry('s1', start=0)
        self.assertEqual(receipt['sensor']['expiry']['gameSeconds'], 600)
        self.ledger, receipt = self.scry('s2', start=700)
        self.assertEqual(receipt['status'], 'sensor-live')


class BallPowerTest(unittest.TestCase):
    """Variant powers ride a live sensor and resolve caller-side."""

    def setUp(self):
        self.ledger, self.ball = ball()
        self.ledger, _ = scry(CORE, self.ledger, encounter(), 'hero', self.ball,
                              attempt_id='s1', target_creature_id='goblin-1',
                              knowledge_level='firsthand', target_save_succeeded=False,
                              ritual_completed=True)

    def use(self, power_id, *, target='goblin-1', day_id=None, tag='', **kwargs):
        return use_ball_power(CORE, self.ledger, encounter(), 'hero', self.ball,
                              attempt_id=f'u-{tag}-{power_id}-{target}',
                              power_id=power_id, target_creature_id=target,
                              day_id=day_id, **kwargs)

    def test_a_power_needs_a_live_sensor_on_a_named_target(self):
        with self.assertRaisesRegex(ValueError, 'Name the target viewed'):
            use_ball_power(CORE, self.ledger, encounter(), 'hero', self.ball,
                           attempt_id='u0', power_id='telepathy')
        with self.assertRaisesRegex(ValueError, 'No live sensor on ogre-1'):
            self.use('telepathy', target='ogre-1')

    def test_the_powers_record_their_typed_reference_and_save(self):
        self.ledger, receipt = self.use('telepathy')
        self.assertEqual((receipt['status'], receipt['spellId'], receipt['save']),
                         ('caller-adjudicated', None, None))
        self.assertIn('silent mental messages', receipt['channel'])
        self.ledger, receipt = self.use('suggestion', day_id=1)
        self.assertEqual((receipt['spellId'], receipt['save'], receipt['casterLevel']),
                         ('suggestion', dict(dc=14, mode='negates'), 10))
        self.assertEqual(receipt['sensorExpiry']['gameSeconds'], 600)
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            self.use('suggestion', day_id=1, tag='2')
        self.ledger, receipt = self.use('suggestion', day_id=2, tag='3')
        self.assertEqual(receipt['spellId'], 'suggestion')

    def test_only_this_balls_powers_are_usable(self):
        with self.assertRaisesRegex(ValueError, 'This ball'):
            self.use('true_seeing')
        ledger, base = ball('magic:wondrous:crystal-ball')
        with self.assertRaisesRegex(ValueError, 'This ball'):
            use_ball_power(CORE, ledger, encounter(), 'hero', base, attempt_id='u9',
                           power_id='telepathy', target_creature_id='goblin-1')

    def test_a_power_refuses_after_the_sensor_expires(self):
        self.ledger, _ = scry(CORE, self.ledger, encounter(700), 'hero', self.ball,
                              attempt_id='s9', target_creature_id='ogre-1',
                              knowledge_level='firsthand', target_save_succeeded=False,
                              ritual_completed=True)
        # (the expired goblin-1 sensor pruned; the fresh ogre-1 one is live)
        with self.assertRaisesRegex(ValueError, 'No live sensor on goblin-1'):
            self.use('telepathy')


if __name__ == '__main__':
    unittest.main()
