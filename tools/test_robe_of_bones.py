"""The robe of bones and its registered undead figures.

The six embroidered figures are registered creatures
(companions.undeadCreaturesById, parsed from UNDEAD.txt): the wolf skeleton
and the human commoner zombie are the file's verbatim sample blocks; the
goblin skeleton, human commoner skeleton, goblin zombie, and wolf zombie
derive from the templates' own tables applied to their base creatures, with
the derivation recorded and no fabricated stat-block text. The detachment
transaction types: only the wearer, one figure each round, the figure
becomes a real uncontrolled undead, two of each kind per robe. Canon:
WONDROUS ITEMS.txt and UNDEAD.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, move_item, new_inventory
from tools.robe_of_bones import detach_figure

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
FIGURES = CORE['companions']['undeadCreaturesById']


def clock(seconds=9000):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def wear(slug='robe-of-bones', actor_id='hero'):
    inventory, key = add_item(CORE, new_inventory(), 'magic:wondrous:' + slug,
                              dict(kind='carrier', actorId=actor_id), owner_id=actor_id)
    return inventory, key


class UndeadRegistryTest(unittest.TestCase):
    """The six figures register with the templates' own derivations."""

    def test_the_six_registered_kinds(self):
        self.assertEqual(sorted(FIGURES),
                         ['goblin-skeleton-small', 'goblin-zombie-small',
                          'human-commoner-skeleton-medium',
                          'human-commoner-zombie-medium', 'wolf-skeleton-medium',
                          'wolf-zombie-medium'])
        for figure_id, record in FIGURES.items():
            self.assertEqual(record['typeAfterTemplate'], 'undead', figure_id)
            self.assertEqual(record['alignmentText'], 'Always neutral evil', figure_id)
            self.assertEqual(record['template'], 'skeleton' if 'skeleton' in figure_id
                             else 'zombie', figure_id)
            self.assertEqual(record['figureOf'], 'robe-of-bones', figure_id)

    def test_the_two_verbatim_blocks(self):
        wolf = FIGURES['wolf-skeleton-medium']
        self.assertEqual(wolf['statBlockText'].splitlines()[0], 'WOLF SKELETON')
        self.assertEqual(wolf['hitDiceText'], '2d12 (13 hp)')
        self.assertEqual((wolf['armorClass'], wolf['initiative'],
                          wolf['challengeRating']), (15, 7, '1'))
        self.assertEqual(wolf['meleeAttack']['name'], 'bite')
        self.assertNotIn('derivation', wolf)
        zombie = FIGURES['human-commoner-zombie-medium']
        self.assertEqual(zombie['name'], 'Human Commoner Zombie')
        self.assertEqual(zombie['hitDiceText'], '2d12+3 (16 hp)')
        self.assertEqual((zombie['armorClass'], zombie['initiative'],
                          zombie['challengeRating']), (11, -1, '1/2'))
        self.assertEqual(zombie['abilityScores']['str'], 12)
        self.assertNotIn('derivation', zombie)

    def test_the_four_derived_blocks(self):
        goblin = FIGURES['goblin-skeleton-small']
        self.assertIsNone(goblin['statBlockText'])
        self.assertEqual(goblin['hitDiceText'], '1d12 (6 hp)')
        self.assertEqual((goblin['armorClass'], goblin['initiative'],
                          goblin['challengeRating']), (15, 7, '1/3'))
        self.assertEqual((goblin['fort'], goblin['ref'], goblin['will']), (0, 3, 2))
        self.assertEqual(goblin['attackText'], '2 claws +0 melee (1d3)')
        self.assertEqual(goblin['abilityScores'], dict(str=11, dex=17, con=None,
                                                       int=None, wis=10, cha=1))
        self.assertEqual(goblin['damageReduction'], dict(amount=5,
                                                         damageType='bludgeoning',
                                                         kind='extraordinary'))
        self.assertIn('immunity to cold', goblin['specialQualityNames'])
        self.assertIn('the SRD goblin', goblin['derivation']['base'])
        commoner = FIGURES['human-commoner-skeleton-medium']
        self.assertEqual((commoner['armorClass'], commoner['initiative'],
                          commoner['challengeRating']), (13, 5, '1/3'))
        self.assertEqual(commoner['attackText'], '2 claws +0 melee (1d4)')
        gzombie = FIGURES['goblin-zombie-small']
        self.assertEqual(gzombie['hitDiceText'], '2d12+3 (16 hp)')
        self.assertEqual((gzombie['armorClass'], gzombie['challengeRating']),
                         (13, '1/2'))
        self.assertEqual(gzombie['attackText'], 'Slam +2 melee (1d4+1)')
        self.assertEqual(gzombie['damageReduction'], dict(amount=5,
                                                          damageType='slashing',
                                                          kind='extraordinary'))
        self.assertIn('Single actions only', gzombie['specialQualityNames'])
        wzombie = FIGURES['wolf-zombie-medium']
        self.assertEqual(wzombie['hitDiceText'], '4d12+3 (29 hp)')
        self.assertEqual((wzombie['armorClass'], wzombie['initiative'],
                          wzombie['challengeRating']), (13, 1, '1'))
        self.assertEqual(wzombie['attackText'],
                         'Bite +4 melee (1d6+2) or slam +4 melee (1d6+2)')
        self.assertEqual((wzombie['fort'], wzombie['ref'], wzombie['will']),
                         (1, 2, 4))
        self.assertIn('companions.creaturesById wolf', wzombie['derivation']['base'])
        for figure_id in ('goblin-skeleton-small', 'human-commoner-skeleton-medium',
                          'goblin-zombie-small', 'wolf-zombie-medium'):
            self.assertIn('Derived by the UNDEAD.txt template tables',
                          FIGURES[figure_id]['derivation']['note'])


class RobeDetachmentTest(unittest.TestCase):
    """The detachment transaction: wearer-only, one per round, uncontrolled."""

    def test_the_profile_and_the_initial_figures(self):
        profile = ITEMS['magic:wondrous:robe-of-bones']['figureProfile']
        self.assertEqual(profile['eachCount'], 2)
        self.assertTrue(profile['onePerRound'])
        self.assertEqual(profile['detachAction'], 'free')
        self.assertEqual(len(profile['figuresById']), 6)
        self.assertIn('not under the control of the wearer', profile['controlText'])

    def test_a_figure_detaches_as_an_uncontrolled_registered_creature(self):
        inventory, key = wear()
        inventory, spent, receipt = detach_figure(CORE, inventory, clock(), 'hero', key,
                                                  attempt_id='try-1',
                                                  figure_id='goblin-skeleton-small')
        self.assertEqual(receipt['status'], 'detached')
        self.assertEqual(receipt['creatureId'], 'goblin-skeleton-small')
        self.assertIsNone(receipt['control'])
        self.assertIn('companions.undeadCreaturesById', receipt['spawnResolution'])
        self.assertEqual(receipt['figuresRemaining'], 11)
        state = inventory['itemsByInstanceId'][key]['state']
        self.assertEqual(state['figures'].count('goblin-skeleton-small'), 1)
        self.assertEqual(len(state['figures']), 11)
        self.assertIn('try-1', inventory['resolvedItemUses'])

    def test_two_of_each_kind_and_then_no_more(self):
        inventory, key = wear()
        inventory, spent, receipt = detach_figure(CORE, inventory, clock(), 'hero', key,
                                                  attempt_id='a-1',
                                                  figure_id='goblin-skeleton-small')
        inventory, spent, receipt = detach_figure(CORE, inventory, clock(), 'hero', key,
                                                  attempt_id='a-2',
                                                  figure_id='goblin-skeleton-small')
        with self.assertRaisesRegex(ValueError, 'known figures are'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='a-3',
                          figure_id='goblin-skeleton-small')
        for figure_id in ('human-commoner-skeleton-medium', 'wolf-skeleton-medium',
                          'goblin-zombie-small', 'human-commoner-zombie-medium',
                          'wolf-zombie-medium'):
            inventory, spent, receipt = detach_figure(
                CORE, inventory, clock(), 'hero', key,
                attempt_id='b-' + figure_id, figure_id=figure_id)
            inventory, spent, receipt = detach_figure(
                CORE, inventory, clock(), 'hero', key,
                attempt_id='c-' + figure_id, figure_id=figure_id)
        self.assertEqual(receipt['figuresRemaining'], 0)
        with self.assertRaisesRegex(ValueError, 'known figures are'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='z-1',
                          figure_id='wolf-zombie-medium')

    def test_only_the_wearer_detaches(self):
        inventory, key = wear()
        inventory = move_item(CORE, inventory, key, dict(kind='world', locationId='camp'),
                              access_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'Only the wearer carrying the robe'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
                          figure_id='wolf-skeleton-medium')

    def test_the_other_gates(self):
        inventory, key = wear()
        with self.assertRaisesRegex(ValueError, 'known figures are'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
                          figure_id='mind-flayer-skeleton')
        with self.assertRaisesRegex(ValueError, 'Confirm the action spent'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
                          figure_id='wolf-skeleton-medium', confirmed_action='swim')
        inventory, spent, receipt = detach_figure(CORE, inventory, clock(), 'hero', key,
                                                  attempt_id='try-1',
                                                  figure_id='wolf-skeleton-medium')
        with self.assertRaisesRegex(ValueError, 'A new attempt ID is required'):
            detach_figure(CORE, inventory, clock(), 'hero', key, attempt_id='try-1',
                          figure_id='wolf-skeleton-medium')
        not_my_turn, _ = start_next_turn(new_encounter(['ally', 'hero']))
        with self.assertRaisesRegex(ValueError, 'Not the wearer'):
            detach_figure(CORE, inventory, not_my_turn, 'hero', key,
                          attempt_id='try-2', figure_id='wolf-skeleton-medium')


if __name__ == '__main__':
    unittest.main()
