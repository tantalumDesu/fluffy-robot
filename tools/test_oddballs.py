"""The oddballs slice — the items that ride existing machinery honestly.

The talisman of the sphere flips on its typed sphereControlProfile; the
chaos diamond's four powers run on the caller-rolled 1d4 daily pools with
the nonchaotic negative level recorded; the gauntlet, gloves, hand of the
mage, helm, orb, iron bands, rope, and scarab stamp onto the command-word
machine (the orb's storm of vengeance proves the generalized rolling
window — once per month, thirty days); the shackles, phylacteries,
periapt, and titans carry profile and passive records; the bracelet and
the deck run their own small machines. Canon: WONDROUS ITEMS.txt.
"""
import unittest

from tools.bracelet_of_friends import call_charm, key_charm
from tools.core_cache import load_core
from tools.deck_of_illusions import blank_card, draw_card
from tools.game_time import new_encounter, start_next_turn
from tools.item_command_word import speak_command_word
from tools.item_custody import add_item, new_inventory

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def hold(slug, actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


def sound(slug, power_id, attempt_id='try-1', seconds=9000, **overrides):
    inventory, key = hold(slug)
    encounter = clock(seconds)
    facts = dict(caller_action='standard', caller_provokes=False)
    facts.update(overrides)
    return speak_command_word(CORE, inventory, encounter, 'hero', key,
                              attempt_id=attempt_id, power_id=power_id, **facts), key


class TalismanFlipTest(unittest.TestCase):
    """The typed sphereControlProfile flips the talisman's flag."""

    def test_the_talisman_is_supported(self):
        item = ITEMS['magic:wondrous:talisman-of-the-sphere']
        self.assertEqual(item['resolution'], 'supported-workflow')
        profile = item['sphereControlProfile']
        self.assertEqual(profile['controlCheckMultiplierByTerm'],
                         {'intelligenceBonus': 2, 'characterLevel': 2})
        self.assertTrue(profile['requiresArcaneSpellcasting'])
        self.assertTrue(profile['requiresConcentration'])
        self.assertEqual(profile['nonArcanePickupDamage'], dict(dice='5d6'))


class CommandWordOddballsTest(unittest.TestCase):
    """The activatable oddballs ride the pooled command-word machine."""

    def test_the_chaos_diamond_pools_are_rolled_daily(self):
        item = ITEMS['magic:wondrous:chaos-diamond']
        self.assertEqual([row['id'] for row in item['commandWordPowers']],
                         ['confusion-lesser', 'magic-circle-against-law',
                          'word-of-chaos', 'cloak-of-chaos'])
        for row in item['commandWordPowers']:
            self.assertEqual(row['payload']['dailyPool']['dice'], '1d4')
        self.assertFalse(item['negativeLevel']['actualLevelLoss'])
        self.assertIn('restoration spells', item['negativeLevel']['removal'])
        (inventory, spent, receipt), key = sound('chaos-diamond', 'word-of-chaos',
                                                 daily_limit=3, day_id=0)
        self.assertEqual(receipt['usage']['usesRemaining'], 2)
        for attempt in range(2):
            inventory, spent, receipt = speak_command_word(
                CORE, inventory, clock(9006 + attempt * 6), 'hero', key,
                attempt_id=f'd-{attempt}', power_id='word-of-chaos',
                caller_action='standard', caller_provokes=False,
                daily_limit=3, day_id=0)
        self.assertEqual(receipt['usage']['usesRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'no-daily-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9018), 'hero', key,
                               attempt_id='d-2', power_id='word-of-chaos',
                               caller_action='standard', caller_provokes=False,
                               daily_limit=3, day_id=0)

    def test_the_gauntlet_gloves_hand_and_helm_rows(self):
        gauntlet = ITEMS['magic:wondrous:gauntlet-of-rust']['commandWordPowers'][0]
        self.assertEqual((gauntlet['dailyLimit'], gauntlet['payload']['asSpell']),
                         (1, 'rusting-grasp'))
        self.assertTrue(gauntlet['payload']['passive']['continual'])
        gloves = ITEMS['magic:wondrous:gloves-of-arrow-snaring']['commandWordPowers'][0]
        self.assertEqual(gloves['dailyLimit'], 2)
        self.assertTrue(gloves['payload']['prerequisitesWaived'])
        hand = ITEMS['magic:wondrous:hand-of-the-mage']['commandWordPowers'][0]
        self.assertEqual((hand['payload']['asSpell'], hand['payload']['atWill']),
                         ('mage-hand', True))
        helm = ITEMS['magic:wondrous:helm-of-underwater-action']['commandWordPowers']
        self.assertEqual([row['id'] for row in helm],
                         ['position-lenses', 'air-globe'])
        self.assertTrue(helm[1]['togglePower'])
        self.assertTrue(helm[1]['payload']['breatheFreely'])

    def test_the_helm_globe_toggles(self):
        (inventory, spent, receipt), key = sound('helm-of-underwater-action',
                                                 'air-globe', toggle=True)
        self.assertTrue(receipt['active'])
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9006), 'hero', key,
            attempt_id='try-2', power_id='air-globe',
            caller_action='standard', caller_provokes=False, toggle=False)
        self.assertFalse(receipt['active'])

    def test_the_orb_storm_runs_a_thirty_day_window(self):
        (inventory, spent, receipt), key = sound('orb-of-storms', 'storm-of-vengeance',
                                                 weekly_limit=1, window_days=30)
        self.assertEqual(receipt['weekWindowSeconds'], 30 * 86400)
        self.assertEqual(receipt['weekUsesRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'no-weekly-uses-remaining'):
            speak_command_word(CORE, inventory, clock(9000 + 29 * 86400), 'hero', key,
                               attempt_id='storm-2', power_id='storm-of-vengeance',
                               caller_action='standard', caller_provokes=False,
                               weekly_limit=1, window_days=30)
        inventory, spent, receipt = speak_command_word(
            CORE, inventory, clock(9000 + 30 * 86400), 'hero', key,
            attempt_id='storm-3', power_id='storm-of-vengeance',
            caller_action='standard', caller_provokes=False,
            weekly_limit=1, window_days=30)
        self.assertEqual(receipt['weekUsesRemaining'], 0)
        row = next(r for r in ITEMS['magic:wondrous:orb-of-storms']['commandWordPowers']
                   if r['id'] == 'control-weather')
        self.assertEqual(row['dailyLimit'], 1)
        self.assertEqual(row['payload']['asSpell'], 'control-weather')
        passive, = ITEMS['magic:wondrous:orb-of-storms']['passiveEffects']
        self.assertEqual(passive['asSpell'], 'endure-elements')
        self.assertTrue(passive['continual'])

    def test_the_iron_bands_and_rope_payloads(self):
        bands = ITEMS['magic:wondrous:iron-bands-of-binding']['commandWordPowers'][0]
        self.assertEqual((bands['dailyLimit'], bands['payload']['capture']['maxSize']),
                         (1, 'Large'))
        self.assertTrue(bands['payload']['capture']['rangedTouch'])
        self.assertEqual(bands['payload']['breakFree']['dc'], 30)
        rope = ITEMS['magic:wondrous:rope-of-entanglement']['commandWordPowers'][0]
        self.assertEqual((rope['payload']['lash']['forwardFt'],
                          rope['payload']['lash']['upwardFt']), (20, 10))
        self.assertEqual(rope['payload']['breakFree'],
                         dict(strengthDC=20, escapeArtistDC=20))
        self.assertEqual(rope['payload']['ropeBody']['armorClass'], 22)
        self.assertEqual(rope['payload']['ropeBody']['damageReduction'], '5/slashing')

    def test_the_scarab_detects_and_bypasses(self):
        row = ITEMS['magic:wondrous:scarab-golembane']['commandWordPowers'][0]
        self.assertEqual((row['action'], row['payload']['radiusFt']),
                         ('standard', 60))
        passive, = ITEMS['magic:wondrous:scarab-golembane']['passiveEffects']
        self.assertTrue(passive['bypassesGolemDamageReduction'])
        self.assertIn('natural weapons', passive['withAttacks'])

    def test_the_wondrous_family_still_confirms_the_item_prose_action(self):
        inventory, key = hold('iron-bands-of-binding')
        with self.assertRaisesRegex(ValueError, 'confirm-action-from-the-item-prose'):
            speak_command_word(CORE, inventory, clock(), 'hero', key,
                               attempt_id='try-1', power_id='bind')


class ProfileAndPassiveTest(unittest.TestCase):
    """The non-activatable oddballs carry profile and passive records."""

    def test_the_shackles_ride_their_profile(self):
        profile = ITEMS['magic:wondrous:dimensional-shackles']['shackleProfile']
        self.assertEqual((profile['asSpell'], profile['noSave'], profile['breakOrSlipDC']),
                         ('dimensional-anchor', True, 30))
        self.assertEqual(profile['fitsSizeIds'], ['small', 'medium', 'large'])

    def test_the_phylacteries_and_periapt_record_their_passives(self):
        faith, = ITEMS['magic:wondrous:phylactery-of-faithfulness']['passiveEffects']
        self.assertIn('adversely affect his alignment', faith['awareness'])
        turning, = ITEMS['magic:wondrous:phylactery-of-undead-turning']['passiveEffects']
        self.assertEqual(turning['turningLevelBonus'], 4)
        self.assertIn('no typed turning engine', turning['appliedBy'])
        periapt, = ITEMS['magic:wondrous:periapt-of-wound-closure']['passiveEffects']
        self.assertEqual(periapt['autoStabilize']['hpRange'], [-9, -1])
        self.assertTrue(periapt['healing']['doublesNormalRate'])
        self.assertTrue(periapt['bleeding']['constitutionLossStillApplies'])

    def test_the_titan_tools_record_weapon_and_digging_facts(self):
        mattock = ITEMS['magic:wondrous:mattock-of-the-titans']['titanToolProfile']
        self.assertEqual((mattock['weaponEquivalent']['weapon'],
                          mattock['weaponEquivalent']['baseDamage']),
                         ('warhammer', '4d6'))
        self.assertEqual(mattock['digging']['wielderMinimumSizeId'], 'huge')
        maul = ITEMS['magic:wondrous:maul-of-the-titans']['titanToolProfile']
        self.assertEqual(maul['weaponEquivalent']['weapon'], 'greatclub')
        self.assertTrue(maul['tripleDamageAgainstInanimateObjects'])
        self.assertEqual(maul['wielder']['minimumStrength'], 18)
        self.assertEqual(maul['wielder']['otherwiseAttackRollPenalty'], -4)


class BraceletOfFriendsTest(unittest.TestCase):
    """The charm machine: keying, calling, consumption."""

    def key(self, attempt_id='k-1', charm_index=0):
        inventory, key = hold('bracelet-of-friends')
        return key_charm(CORE, inventory, clock(), 'hero', key,
                         attempt_id=attempt_id, charm_index=charm_index,
                         keyed_person_id='ally-bard', keyed_name='Mira'), key

    def test_the_profile(self):
        profile = ITEMS['magic:wondrous:bracelet-of-friends']['charmProfile']
        self.assertEqual(profile['charmsCount'], 4)
        self.assertEqual(profile['keying']['action'], 'standard')
        self.assertTrue(profile['calling']['willingOnly'])
        self.assertTrue(profile['calling']['arrivesWithGear'])

    def test_keying_then_calling_consumes_the_charm(self):
        (inventory, spent, receipt), key = self.key()
        self.assertEqual(receipt['status'], 'keyed')
        state = inventory['itemsByInstanceId'][key]['state']
        self.assertEqual(state['charms'][0]['keyedPersonId'], 'ally-bard')
        inventory, spent, receipt = call_charm(CORE, inventory, clock(9006), 'hero',
                                               key, attempt_id='c-1', charm_index=0,
                                               willing_confirmed=True,
                                               same_plane_confirmed=True)
        self.assertEqual(receipt['status'], 'called')
        self.assertTrue(receipt['charmConsumed'])
        self.assertEqual(receipt['charmsRemaining'], 3)
        self.assertNotIn(0, [c['charmId'] for c in
                             inventory['itemsByInstanceId'][key]['state']['charms']])

    def test_calling_needs_a_keyed_charm_and_the_confirmations(self):
        inventory, key = hold('bracelet-of-friends')
        with self.assertRaisesRegex(ValueError, 'Key the charm'):
            call_charm(CORE, inventory, clock(), 'hero', key, attempt_id='c-0',
                       charm_index=1, willing_confirmed=True,
                       same_plane_confirmed=True)
        (inventory, spent, receipt), key = self.key()
        with self.assertRaisesRegex(ValueError, 'willing'):
            call_charm(CORE, inventory, clock(9006), 'hero', key, attempt_id='c-1',
                       charm_index=0, willing_confirmed=False,
                       same_plane_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'same plane'):
            call_charm(CORE, inventory, clock(9006), 'hero', key, attempt_id='c-2',
                       charm_index=0, willing_confirmed=True,
                       same_plane_confirmed=False)

    def test_rekeying_replaces_and_an_absent_charm_cannot_be_keyed(self):
        (inventory, spent, receipt), key = self.key()
        inventory, spent, receipt = key_charm(CORE, inventory, clock(9006), 'hero',
                                              key, attempt_id='k-2', charm_index=0,
                                              keyed_person_id='ally-cleric',
                                              keyed_name='Odo')
        self.assertEqual(receipt['keyedPersonId'], 'ally-cleric')
        inventory, spent, receipt = key_charm(CORE, inventory, clock(9012), 'hero',
                                              key, attempt_id='k-3', charm_index=2,
                                              keyed_person_id='ally-ranger',
                                              keyed_name='Seth')
        inventory, spent, receipt = call_charm(CORE, inventory, clock(9018), 'hero',
                                               key, attempt_id='c-3', charm_index=2,
                                               willing_confirmed=True,
                                               same_plane_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'Key the charm'):
            call_charm(CORE, inventory, clock(9024), 'hero', key, attempt_id='c-4',
                       charm_index=2, willing_confirmed=True,
                       same_plane_confirmed=True)


class DeckOfIllusionsTest(unittest.TestCase):
    """The draw machine over the verbatim 34-card table."""

    def draw(self, card_id='hearts-ace', attempt_id='draw-1', **overrides):
        inventory, key = hold('deck-of-illusions')
        encounter = clock()
        facts = dict(confirmed_action='standard')
        facts.update(overrides)
        return draw_card(CORE, inventory, encounter, 'hero', key,
                         attempt_id=attempt_id, card_id=card_id, **facts), key

    def test_the_table(self):
        profile = ITEMS['magic:wondrous:deck-of-illusions']['deckProfile']
        self.assertEqual(profile['cardsCount'], 34)
        self.assertEqual(len(profile['cardsById']), 34)
        self.assertEqual(profile['cardsById']['hearts-ace']['creature'], 'Red dragon')
        self.assertEqual(profile['cardsById']['spades-ace']['creature'], 'Lich')
        self.assertEqual(profile['cardsById']['joker-owner']['playingCard'], 'Joker')
        self.assertEqual(profile['cardsById']['clubs-ace']['creature'], 'Iron golem')

    def test_the_draw_transaction(self):
        (inventory, spent, receipt), key = self.draw()
        self.assertEqual(receipt['asSpell'], 'major-image')
        self.assertEqual(receipt['creature'], 'Red dragon')
        self.assertEqual(receipt['leash']['radiusFt'], 30)
        state = inventory['itemsByInstanceId'][key]['state']['cardStates']
        self.assertEqual(state['hearts-ace'], 'in-play')
        self.assertIn('draw-1', inventory['resolvedItemUses'])

    def test_the_card_blanks_and_cannot_be_redrawn(self):
        (inventory, spent, receipt), key = self.draw()
        inventory, report = blank_card(CORE, inventory, key, card_id='hearts-ace',
                                       cause='dispelled')
        self.assertEqual(report['status'], 'blank')
        with self.assertRaisesRegex(ValueError, 'blank and cannot be used again'):
            draw_card(CORE, inventory, clock(), 'hero', key, attempt_id='draw-2',
                      card_id='hearts-ace', confirmed_action='standard')

    def test_pickup_blanks_an_in_play_card_only(self):
        (inventory, spent, receipt), key = self.draw()
        with self.assertRaisesRegex(ValueError, 'illusion is in play'):
            blank_card(CORE, inventory, key, card_id='hearts-king', cause='picked up')
        inventory, report = blank_card(CORE, inventory, key, card_id='hearts-ace',
                                       cause='picked up')
        self.assertEqual(report['cause'], 'picked up')

    def test_an_in_play_card_cannot_be_drawn_again(self):
        (inventory, spent, receipt), key = self.draw()
        with self.assertRaisesRegex(ValueError, 'already in play'):
            draw_card(CORE, inventory, clock(9006), 'hero', key,
                      attempt_id='draw-2', card_id='hearts-ace',
                      confirmed_action='standard')

    def test_unknown_cards_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'known cards are'):
            self.draw(card_id='hearts-seven')


if __name__ == '__main__':
    unittest.main()
