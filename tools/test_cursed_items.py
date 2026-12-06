"""The cursed items — masquerades, donning traps, consumable traps, sphere.

The curseProfiles carry the verbatim mechanics; the ledger presents the
prose masquerade by default; the don/use transactions consume or lock what
the prose consumes and lock; the sphere of annihilation runs its control
checks. The dice are the caller's — every receipt names the saves, the DCs,
and the consequences. Canon: SPECIFIC CURSED ITEMS.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.cursed_items import link_cursed_items  # noqa: F401  (wired through organize)
from tools.cursed_traps import (attempt_crystal_hypnosis_ball, contract_foul_rotting,
                                don_cursed_item, read_vacuous_grimoire,
                                use_cursed_consumable)
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.loot_visibility import grant_cursed_loot
from tools.sphere_annihilation import (annihilate_item, attempt_control,
                                       cast_gate_at_sphere, contest_control,
                                       maintain_control, touch_with_rod_of_cancellation)

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
CURSED = [k for k, v in ITEMS.items() if k.startswith('magic:cursed:')]


def battle(seconds=1000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def held(item_id, actor_id='hero'):
    ledger, key = add_item(CORE, new_inventory(), item_id,
                           dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return ledger, key


class CursedTypingTest(unittest.TestCase):
    """Thirty cursed items type; the masquerades and grants are recorded."""

    def test_all_thirty_type(self):
        self.assertEqual(len(CURSED), 30)
        for key in CURSED:
            self.assertEqual(ITEMS[key]['resolution'], 'supported-workflow', key)
            self.assertIn('curseProfile', ITEMS[key], key)

    def test_the_named_masquerades(self):
        self.assertEqual(ITEMS['magic:cursed:dust-of-sneezing-and-choking']
                         ['curseProfile']['masqueradeAs'], 'Dust of appearance')
        self.assertEqual(ITEMS['magic:cursed:bag-of-devouring']
                         ['curseProfile']['masqueradeAs'], 'Bag of holding')
        self.assertEqual(ITEMS['magic:cursed:helm-of-opposite-alignment']
                         ['curseProfile']['masqueradeAs'], None)
        self.assertEqual(ITEMS['magic:cursed:gauntlets-of-fumbling']
                         ['curseProfile']['masqueradeAs'],
                         ['Gloves of Dexterity', 'Gauntlets of ogre power'])

    def test_sheet_consumed_penalties(self):
        amulet = ITEMS['magic:cursed:amulet-of-inescapable-location']['itemGrants'][0]['modifier']
        self.assertEqual((amulet['statId'], amulet['amount'],
                          amulet['requires']), ('save', -10,
                                                {'saveAgainst': 'school:divination'}))
        arrow = ITEMS['magic:cursed:armor-of-arrow-attraction']['itemGrants'][0]['modifier']
        self.assertEqual((arrow['statId'], arrow['amount'], arrow['requires']),
                         ('ac', -15, {'attackKind': 'ranged'}))
        rage = ITEMS['magic:cursed:armor-of-rage']['itemGrants'][0]['modifier']
        self.assertEqual((rage['statId'], rage['amount']), ('ability:cha', -4))
        robe = ITEMS['magic:cursed:robe-of-powerlessness']['itemGrants']
        self.assertEqual(sorted(g['modifier']['statId'] for g in robe),
                         ['ability:int', 'ability:str'])
        ring = ITEMS['magic:cursed:ring-of-clumsiness']['curseProfile']['arcaneSpellFailure']
        self.assertEqual((ring['percent'], ring['stacks']), (20, True))


class MasqueradeWiringTest(unittest.TestCase):
    """The ledger presents the prose masquerade by default."""

    def test_the_named_masquerade_presents(self):
        ledger, key = grant_cursed_loot(CORE, new_inventory(),
                                        'dust-of-sneezing-and-choking',
                                        dict(kind='carrier', actorId='hero'))
        row = ledger['itemsByInstanceId'][key]
        self.assertEqual(row['itemId'], 'magic:cursed:dust-of-sneezing-and-choking')
        self.assertEqual(row['lootPresentation']['apparentName'], 'Dust of appearance')
        self.assertFalse(row['lootPresentation']['revealed'])

    def test_unspecified_masquerades_stay_unidentified(self):
        ledger, key = grant_cursed_loot(CORE, new_inventory(),
                                        'necklace-of-strangulation',
                                        dict(kind='carrier', actorId='hero'))
        self.assertEqual(ledger['itemsByInstanceId'][key]['lootPresentation']
                         ['apparentName'], 'Unidentified item')
        ledger, key = grant_cursed_loot(CORE, new_inventory(),
                                        'gauntlets-of-fumbling',
                                        dict(kind='carrier', actorId='hero'))
        self.assertEqual(ledger['itemsByInstanceId'][key]['lootPresentation']
                         ['apparentName'], 'Unidentified item')

    def test_explicit_choice_wins(self):
        ledger, key = grant_cursed_loot(CORE, new_inventory(),
                                        'gauntlets-of-fumbling',
                                        dict(kind='carrier', actorId='hero'),
                                        apparent_name='Gauntlets of ogre power')
        self.assertEqual(ledger['itemsByInstanceId'][key]['lootPresentation']
                         ['apparentName'], 'Gauntlets of ogre power')


class DonningTrapsTest(unittest.TestCase):
    """The don triggers: death, alignment, the grip, the penalty."""

    def test_the_necklace_grips_without_a_save(self):
        ledger, key = held('magic:cursed:necklace-of-strangulation')
        ledger, spent, receipt = don_cursed_item(CORE, ledger, battle(), 'hero', key,
                                                 attempt_id='n1')
        self.assertEqual(receipt['status'], 'curse-took-hold')
        state = ledger['itemsByInstanceId'][key]['state']['curseState']
        self.assertEqual(state['effects']['damagePerRound'], 6)
        self.assertEqual(state['removal'], ['limited wish', 'wish', 'miracle'])
        self.assertTrue(state['effects']['persistsAfterDeath'])
        with self.assertRaisesRegex(ValueError, 'already taken hold'):
            don_cursed_item(CORE, ledger, battle(), 'hero', key, attempt_id='n2')

    def test_the_cloak_kills_on_a_failed_save(self):
        ledger, key = held('magic:cursed:cloak-of-poisonousness')
        with self.assertRaisesRegex(ValueError, 'Roll the trigger save'):
            don_cursed_item(CORE, ledger, battle(), 'hero', key, attempt_id='c1')
        ledger, spent, receipt = don_cursed_item(CORE, ledger, battle(), 'hero', key,
                                                 attempt_id='c2', save_succeeded=False)
        self.assertTrue(receipt['curseState']['victim']['dead'])
        ledger2, key2 = held('magic:cursed:cloak-of-poisonousness')
        ledger2, spent, receipt = don_cursed_item(CORE, ledger2, battle(), 'hero', key2,
                                                  attempt_id='c3', save_succeeded=True)
        self.assertEqual(receipt['status'], 'save-succeeded')

    def test_the_helm_works_once_and_dies(self):
        ledger, key = held('magic:cursed:helm-of-opposite-alignment')
        ledger, spent, receipt = don_cursed_item(CORE, ledger, battle(), 'hero', key,
                                                 attempt_id='h1', save_succeeded=False)
        self.assertTrue(receipt['curseState']['functioned'])
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['nonmagical'])
        with self.assertRaisesRegex(ValueError, 'works once'):
            don_cursed_item(CORE, ledger, battle(), 'hero', key, attempt_id='h2',
                            save_succeeded=False)
        ledger2, key2 = held('magic:cursed:helm-of-opposite-alignment')
        ledger2, spent, receipt = don_cursed_item(CORE, ledger2, battle(), 'hero', key2,
                                                  attempt_id='h3', save_succeeded=True)
        self.assertEqual(receipt['status'], 'save-succeeded')
        self.assertIn('re-donning', receipt['note'])

    def test_the_robe_bites_with_no_save(self):
        ledger, key = held('magic:cursed:robe-of-powerlessness')
        ledger, spent, receipt = don_cursed_item(CORE, ledger, battle(), 'hero', key,
                                                 attempt_id='r1')
        self.assertEqual(receipt['status'], 'curse-took-hold')
        grants = ITEMS['magic:cursed:robe-of-powerlessness']['itemGrants']
        self.assertEqual(len(grants), 2)


class ConsumableTrapsTest(unittest.TestCase):
    """The potion, the dust, and the flask consume themselves on use."""

    def test_the_potion_emits_its_ladder_and_consumes(self):
        ledger, key = held('magic:cursed:potion-of-poison')
        ledger, spent, receipt = use_cursed_consumable(CORE, ledger, battle(), 'hero',
                                                       key, attempt_id='p1')
        ladder = receipt['effect']['saves']
        self.assertEqual([s['failure'] for s in ladder],
                         ['1d10 Constitution damage', '1d10 Constitution damage'])
        self.assertEqual([s['dc'] for s in ladder], [16, 16])
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])

    def test_the_dust_and_flask_cover_their_areas(self):
        ledger, key = held('magic:cursed:dust-of-sneezing-and-choking')
        ledger, spent, receipt = use_cursed_consumable(CORE, ledger, battle(), 'hero',
                                                       key, attempt_id='d1',
                                                       confirmed_action='standard')
        self.assertEqual(receipt['effect']['radiusFt'], 20)
        self.assertTrue(ledger['itemsByInstanceId'][key]['state']['consumed'])
        ledger, key = held('magic:cursed:flask-of-curses')
        ledger, spent, receipt = use_cursed_consumable(CORE, ledger, battle(), 'hero',
                                                       key, attempt_id='f1')
        self.assertEqual(receipt['effect']['radiusFt'], 30)
        self.assertEqual(receipt['effect']['penalty']['amount'], -2)

    def test_other_curses_have_their_own_machines(self):
        ledger, key = held('magic:cursed:necklace-of-strangulation')
        with self.assertRaisesRegex(ValueError, 'own machines'):
            use_cursed_consumable(CORE, ledger, battle(), 'hero', key,
                                  attempt_id='x1')


class ReadingTrapsTest(unittest.TestCase):
    """The crystal ball escalates; the grimoire drains; the periapt times."""

    def test_the_crystal_ball_counts_its_uses(self):
        ledger, key = held('magic:cursed:crystal-hypnosis-ball')
        with self.assertRaisesRegex(ValueError, 'Roll 1d6'):
            attempt_crystal_hypnosis_ball(CORE, ledger, battle(), 'hero', key,
                                          attempt_id='b1')
        ledger, spent, receipt = attempt_crystal_hypnosis_ball(
            CORE, ledger, battle(), 'hero', key, attempt_id='b2',
            fascinated_minutes=4, suggestion_save_succeeded=False)
        self.assertEqual((receipt['uses'], receipt['fascinated']['minutes']), (1, 4))
        ledger, spent, receipt = attempt_crystal_hypnosis_ball(
            CORE, ledger, battle(), 'hero', key, attempt_id='b3',
            fascinated_minutes=2, suggestion_save_succeeded=True)
        self.assertTrue(receipt['deeperUnderTheInfluence'])
        self.assertTrue(receipt['userRemainsUnaware'])

    def test_the_grimoire_drains_permanently(self):
        ledger, key = held('magic:cursed:vacuous-grimoire')
        with self.assertRaisesRegex(ValueError, 'Confirm the drain'):
            read_vacuous_grimoire(CORE, ledger, battle(), 'hero', key, attempt_id='g1',
                                  int_drain_taken=3, wis_drain_taken=0)
        ledger, spent, receipt = read_vacuous_grimoire(
            CORE, ledger, battle(), 'hero', key, attempt_id='g2',
            int_drain_taken=1, wis_drain_taken=2)
        self.assertTrue(receipt['permanent'])
        self.assertIn('remove curse', receipt['destruction']['ritual'])
        # The book reads again.
        ledger, spent, receipt = read_vacuous_grimoire(
            CORE, ledger, battle(), 'hero', key, attempt_id='g3',
            int_drain_taken=0, wis_drain_taken=0)

    def test_the_periapt_contract_after_24_hours(self):
        ledger, key = held('magic:cursed:periapt-of-foul-rotting')
        with self.assertRaisesRegex(ValueError, 'possession start'):
            contract_foul_rotting(CORE, ledger, 'hero', key, attempt_id='t1',
                                  now_seconds=200000)
        ledger['itemsByInstanceId'][key]['state']['possessedAtSeconds'] = 100000
        with self.assertRaisesRegex(ValueError, 'not yet spent'):
            contract_foul_rotting(CORE, ledger, 'hero', key, attempt_id='t2',
                                  now_seconds=100000 + 23 * 3600)
        ledger, receipt = contract_foul_rotting(CORE, ledger, 'hero', key,
                                                attempt_id='t3',
                                                now_seconds=100000 + 25 * 3600)
        self.assertEqual(receipt['affliction']['permanentlyDrains']['perWeek'], 1)
        self.assertEqual(receipt['affliction']['permanentlyDrains']['abilities'],
                         ['Dexterity', 'Constitution', 'Charisma'])


class SphereOfAnnihilationTest(unittest.TestCase):
    """Control checks, contests, the gate gamble, and mutual destruction."""

    def test_control_establishes_and_extends(self):
        state = {}
        battle_enc = battle()
        state, spent, receipt = attempt_control(
            CORE, state, battle_enc, 'hero', 'orb-1', attempt_id='s1',
            check_total=34, character_level=10, round_number=1)
        self.assertEqual(receipt['status'], 'controlled')
        self.assertEqual(receipt['freeActionMove']['rangeFt'], 140)
        # Four points over DC: no 5-point step, so the base 10-foot speed.
        self.assertEqual(receipt['freeActionMove']['speedFt'], 10)
        state, spent, receipt = attempt_control(
            CORE, state, battle_enc, 'hero', 'orb-1', attempt_id='s1b',
            check_total=37, character_level=10, round_number=2)
        # Seven points over: one full 5-point step past the base speed.
        self.assertEqual(receipt['freeActionMove']['speedFt'], 15)
        self.assertEqual(state['spheresById']['orb-1']['controllerId'], 'hero')

    def test_a_failed_check_slides_and_releases(self):
        state = {}
        state, spent, receipt = attempt_control(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s2',
            check_total=18, character_level=5, round_number=1)
        self.assertEqual(receipt['status'], 'control-failed')
        self.assertEqual(receipt['slid']['feet'], 10)
        self.assertIsNone(state['spheresById']['orb-1']['controllerId'])

    def test_maintenance_and_its_loss(self):
        state = {}
        state, spent, receipt = attempt_control(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s3',
            check_total=30, character_level=3, round_number=1)
        state, spent, receipt = maintain_control(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s4',
            check_total=35, round_number=2)
        self.assertEqual(receipt['maintainedRounds'], 2)
        state, spent, receipt = maintain_control(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s5',
            check_total=12, round_number=3)
        self.assertEqual(receipt['status'], 'control-failed')
        self.assertIsNone(state['spheresById']['orb-1']['controllerId'])

    def test_the_contest_is_opposed(self):
        state = {}
        battle_enc = battle()
        state, spent, receipt = contest_control(
            CORE, state, battle_enc, ['hero', 'lich'], 'orb-1', attempt_id='s6',
            roll_totals_by_actor={'hero': 40, 'lich': 31})
        self.assertEqual(receipt['controllerId'], 'hero')
        state, spent, receipt = contest_control(
            CORE, state, battle_enc, ['hero', 'lich'], 'orb-1', attempt_id='s7',
            roll_totals_by_actor={'hero': 12, 'lich': 8})
        self.assertEqual(receipt['slipped']['toward'], 'lich')

    def test_the_gate_gamble(self):
        state = {}
        state, spent, receipt = cast_gate_at_sphere(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s8', roll_percent=10)
        self.assertNotIn('orb-1', state['spheresById'])
        state = {}
        state, spent, receipt = cast_gate_at_sphere(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s9', roll_percent=60)
        self.assertEqual(receipt['outcome'], 'nothing happens')
        state, spent, receipt = cast_gate_at_sphere(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s10', roll_percent=90)
        self.assertEqual(receipt['outcome']['gap']['radiusFt'], 180)

    def test_the_cancellation_explosion_and_annihilation(self):
        state = {}
        ledger, key = held('weapon:greatsword')
        state, spent, receipt = touch_with_rod_of_cancellation(
            CORE, state, battle(), 'hero', 'orb-1', attempt_id='s11')
        self.assertTrue(receipt['bothNegated'])
        self.assertEqual(receipt['explosion']['damage'], '2d6x10')
        self.assertNotIn('orb-1', state['spheresById'])
        state, updated, receipt = annihilate_item(
            CORE, state, ledger, 'orb-2', key, attempt_id='s12')
        self.assertNotIn(key, updated['itemsByInstanceId'])
        self.assertIn('deity', receipt['restoration'])

    def test_annihilation_takes_the_container_contents_with_it(self):
        # The sphere destroys matter; a container's interior goes with the
        # container (the container family's rupture precedent — the whole
        # subtree is destroyed, never a dangling custody reference). The
        # transcribed sphere prose names no container interaction, so no
        # planar-rift consequence is composed here; the caller adjudicates.
        from tools.item_containers import place_in_container
        from tools.item_custody import add_item, new_inventory

        state = {}
        inventory = new_inventory()
        inventory, bag = add_item(CORE, inventory, 'magic:wondrous:bag-of-holding-type-ii',
                                  dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, rope = add_item(CORE, inventory, 'gear:rope-hemp-50-ft',
                                   dict(kind='carrier', actorId='hero'), owner_id='hero')
        inventory, _ = place_in_container(CORE, inventory, rope, bag)
        state, updated, receipt = annihilate_item(
            CORE, state, inventory, 'orb-3', bag, attempt_id='s13')
        self.assertEqual(receipt['destroyedInstanceIds'], sorted([bag, rope]))
        self.assertEqual(updated['itemsByInstanceId'], {})
        self.assertNotIn(bag, state['resolvedSphereUses'])


if __name__ == '__main__':
    unittest.main()
