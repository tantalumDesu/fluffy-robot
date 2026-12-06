import json
import unittest

from tools.crafting_jobs import (abandon_crafting_job, complete_crafting_job,
                                 start_crafting_job, work_on_job)
from tools.composed_items import register_magic_loot
from tools.item_custody import (buy_items, equip_item, inventory_for, new_inventory,
                                quote_sale, transfer_item)
from tools.derived_stats import derive_sheet
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.level_history import replay_level_history

CORE = load_core()


def clock(seconds):
    return dict(gameSeconds=seconds)


CREATOR = dict(casterLevel=10, featIds=['craft-magic-arms-and-armor'],
               availableSpellIds=['keen-edge', 'magic-weapon'])
SELECTION = dict(base_item_id='weapon:longsword', recipe_id='magic-weapon',
                 effect_ids=('weapon-enhancement-1', 'weapon-keen'),
                 base_facts={'masterwork': True, 'steelWeapon': True})
JOB_NOW = clock(1000)


def ledger_with_base(purse_cp=100000000):
    state = new_inventory(balances_cp={'smith': purse_cp, 'ally': 0})
    state, receipt = buy_items(CORE, state, 'smith', {'weapon:longsword': 1})
    return state, receipt['instanceIds'][0], receipt['totalCp']


def bought(purse_cp=100000000, item_id='weapon:longsword'):
    state = new_inventory(balances_cp={'smith': purse_cp, 'ally': 0})
    state, receipt = buy_items(CORE, state, 'smith', {item_id: 1})
    return state, receipt['instanceIds'][0]


class StartJobTest(unittest.TestCase):
    def test_canon_quote_and_start_costs(self):
        state, base, spent_on_base = ledger_with_base()
        out = start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                 creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        job = out['craftingJob']
        # Effective bonus 2 (+1 enhancement + keen's +1 equivalent): magic base
        # 8,000 gp, market 8,315 gp; supplies half, XP 1/25, one day per 1,000 gp.
        self.assertEqual((job['quote']['marketPriceCp'], job['quote']['suppliesCp'],
                          job['quote']['xp'], job['quote']['workDaysRequired']),
                         (831500, 400000, 320, 8))
        # The mundane base was bought from the same purse, then the supplies.
        self.assertEqual(out['balancesCp']['smith'], 100000000 - spent_on_base - 400000)
        self.assertEqual((job['status'], job['daysWorked'], job['baseInstanceId']),
                         ('in-progress', 0, base))
        self.assertTrue(job['proposal']['glow'])

    def test_one_item_at_a_time_and_abandon_wastes(self):
        state, base, spent_on_base = ledger_with_base()
        out = start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                 creator=CREATOR, glow=False, creator_xp=1000000, creator_character_level=20, **SELECTION)
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, out, 'smith', now=JOB_NOW, base_instance_id=base,
                               creator=CREATOR, glow=False, creator_xp=1000000, creator_character_level=20, **SELECTION)
        out, wasted = abandon_crafting_job(out)
        self.assertEqual((wasted['suppliesCp'], wasted['xp']), (400000, 320))
        # The waste is real: the purse is not refunded and a new job can start.
        self.assertEqual(out['balancesCp']['smith'], 100000000 - spent_on_base - 400000)
        self.assertNotIn('craftingJob', out)
        out = start_crafting_job(CORE, out, 'smith', now=JOB_NOW, base_instance_id=base,
                                 creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        self.assertEqual(out['craftingJob']['status'], 'in-progress')

    def test_fail_closed_before_any_spend(self):
        state, base, spent_on_base = ledger_with_base()
        no_creator = dict(casterLevel=10, featIds=[], availableSpellIds=['keen-edge'])
        low_level = dict(casterLevel=3, featIds=['craft-magic-arms-and-armor'],
                         availableSpellIds=['keen-edge'])
        no_spells = dict(casterLevel=10, featIds=['craft-magic-arms-and-armor'])
        cases = [
            dict(glow=None, creator_xp=1000000, creator_character_level=20),                    # undecided binding glow
            dict(glow=True),                                 # unpaid XP
            dict(glow=True, creator_xp=1000000, creator_character_level=20, effect_ids=('weapon-enhancement-1', 'weapon-enhancement-2')),
            dict(glow=True, creator_xp=1000000, creator_character_level=20, effect_ids=('weapon-dancing',)),
            dict(glow=True, creator_xp=1000000, creator_character_level=20, recipe_id='magic-armor-shield'),
            dict(glow=False, creator_xp=1000000, creator_character_level=20, creator=low_level),
            dict(glow=True, creator_xp=1000000, creator_character_level=20, creator=no_creator),
            dict(glow=True, creator_xp=1000000, creator_character_level=20, creator=no_spells),
            dict(glow=True, creator_xp=1000000, creator_character_level=20, base_facts={'masterwork': False}),
        ]
        for case in cases:
            kwargs = dict(SELECTION)
            kwargs.update(case)
            creator = kwargs.pop('creator', CREATOR)
            with self.assertRaises(ValueError):
                start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                   creator=creator, **kwargs)
        # The only purse movement across every refused start is the base
        # purchase the fixture made.
        self.assertEqual(state['balancesCp']['smith'], 100000000 - spent_on_base)
        self.assertNotIn('craftingJob', state)

    def test_glow_is_weapon_only(self):
        state, armor_base = bought(item_id='armor:chainmail')
        armor_selection = dict(base_item_id='armor:chainmail', recipe_id='magic-armor-shield',
                               effect_ids=('armor-enhancement-1',), base_facts={'masterwork': True})
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=armor_base,
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **armor_selection)
        started = start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=armor_base,
                                     creator=CREATOR, glow=None, creator_xp=1000000, creator_character_level=20, **armor_selection)
        self.assertIsNone(started['craftingJob']['proposal']['glow'])

    def test_the_base_instance_must_be_held_by_the_creator(self):
        state, base, _ = ledger_with_base()
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id='no-such-instance',
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        state, other = register_magic_loot(CORE, state, dict(kind='carrier', actorId='ally'),
                                           owner_id='ally', base_item_id='weapon:mace-heavy',
                                           effect_ids=['weapon-enhancement-1'])
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=other,
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20,
                               base_item_id='weapon:mace-heavy', recipe_id='magic-weapon',
                               effect_ids=('weapon-enhancement-1',), base_facts={'masterwork': True})

    def test_a_purse_that_cannot_cover_supplies_never_opens_a_job(self):
        state, base, spent_on_base = ledger_with_base(purse_cp=1600)
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        self.assertNotIn('craftingJob', state)

    def test_fractional_quotes_refuse_rather_than_round(self):
        state, base, _ = ledger_with_base()
        # A flat-price property that leaves a fractional supplies or XP amount
        # cannot be started: the engine never invents rounding.
        preview_effect = 'weapon-thundering'  # +1 equivalent, flat 0? use a flat-priced one
        effects = CORE['inventory']['magicItemCreation']['effectsById']
        flat_effect = next((key for key, effect in effects.items()
                            if effect.get('flatPriceCp') and effect['flatPriceCp'] % 5000
                            and effect.get('status') == 'typed'
                            and 'weapon' in effect.get('baseKinds', ())
                            and effect.get('minimumCasterLevel', 0) <= 10
                            and not set(effect.get('requiredSpellIds', ())) - {'keen-edge', 'magic-weapon'}
                            and not effect.get('requiredAnySpellIds')
                            and not effect.get('requiredCreatorAlignmentTag')
                            and not effect.get('incompatibleEffectIds')), None)
        if flat_effect:
            selection = dict(SELECTION, effect_ids=('weapon-enhancement-1', flat_effect))
            with self.assertRaises(ValueError):
                start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                   creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **selection)


class WorkTest(unittest.TestCase):
    def setUp(self):
        state, base, _ = ledger_with_base()
        self.base = base
        self.job = start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                      creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)

    def test_days_accumulate_and_require_the_daily_slots(self):
        with self.assertRaises(ValueError):
            work_on_job(CORE, self.job, now=clock(2000), days=1)
        out = work_on_job(CORE, self.job, now=clock(2000), days=3, prerequisite_slots_expended=True)
        self.assertEqual((out['craftingJob']['daysWorked'], out['craftingJob']['status']), (3, 'in-progress'))
        out = work_on_job(CORE, out, now=clock(3000), days=5, prerequisite_slots_expended=True)
        self.assertEqual((out['craftingJob']['daysWorked'], out['craftingJob']['status']),
                         (8, 'work-complete'))

    def test_the_clock_and_day_bounds_fail_closed(self):
        out = work_on_job(CORE, self.job, now=clock(2000), days=2, prerequisite_slots_expended=True)
        with self.assertRaises(ValueError):
            work_on_job(CORE, out, now=clock(1500), days=1, prerequisite_slots_expended=True)
        with self.assertRaises(ValueError):
            work_on_job(CORE, self.job, now=clock(2000), days=9, prerequisite_slots_expended=True)
        with self.assertRaises(ValueError):
            work_on_job(CORE, self.job, now=clock(2000), days=0)
        with self.assertRaises(ValueError):
            work_on_job(CORE, self.job, now=clock(2000), days=1.5)
        with self.assertRaises(ValueError):
            work_on_job(CORE, self.job, now=1000, days=1, prerequisite_slots_expended=True)
        bare = new_inventory(balances_cp={'smith': 1})
        with self.assertRaises(ValueError):
            work_on_job(CORE, bare, now=JOB_NOW, days=1, prerequisite_slots_expended=True)


class CompleteTest(unittest.TestCase):
    def setUp(self):
        self.state, self.base, self.spent_on_base = ledger_with_base()
        started = start_crafting_job(CORE, self.state, 'smith', now=JOB_NOW, base_instance_id=self.base,
                                     creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        self.worked = work_on_job(CORE, started, now=clock(9000), days=8,
                                  prerequisite_slots_expended=True)

    def test_completion_enchants_the_base_instance_in_place(self):
        out, key = complete_crafting_job(CORE, self.worked, name='Keen Longsword +1')
        self.assertNotIn('craftingJob', out)
        instance = out['itemsByInstanceId'][self.base]
        self.assertEqual((instance['itemId'], instance['instanceId'], instance['currentOwnerId']),
                         (key, self.base, 'smith'))
        definition = out['composedItemsById'][key]
        self.assertEqual((definition['baseItemId'], definition['effectIds'], definition['glow'],
                          definition['marketPriceCp']),
                         ('weapon:longsword', ['weapon-enhancement-1', 'weapon-keen'], True, 831500))
        # Nothing further is charged: supplies and XP were spent at the start.
        self.assertEqual(out['balancesCp']['smith'],
                         100000000 - self.spent_on_base - 400000)
        self.assertEqual(len(out['itemsByInstanceId']), 1)

    def test_completion_requires_finished_work(self):
        incomplete = start_crafting_job(CORE, self.state, 'smith', now=JOB_NOW,
                                        base_instance_id=self.base, creator=CREATOR, glow=True,
                                        creator_xp=1000000, creator_character_level=20, base_item_id='weapon:longsword',
                                        recipe_id='magic-weapon',
                                        effect_ids=('weapon-enhancement-1',),
                                        base_facts={'masterwork': True})
        one_day = work_on_job(CORE, incomplete, now=clock(2000), days=1,
                              prerequisite_slots_expended=True)
        with self.assertRaises(ValueError):
            complete_crafting_job(CORE, one_day)
        bare = new_inventory(balances_cp={'smith': 1})
        with self.assertRaises(ValueError):
            complete_crafting_job(CORE, bare)


class EndToEndRegressionTest(unittest.TestCase):
    """The design doc's regression: craft, reject incompatible, equip, transfer."""

    def test_craft_reject_equip_transfer_without_duplication(self):
        state, base, _ = ledger_with_base()
        history = replay_level_history(CORE, ['fighter'] * 6)
        self.base = base
        started = start_crafting_job(CORE, state, 'smith', now=JOB_NOW, base_instance_id=base,
                                     creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20, **SELECTION)
        # Incompatible selections are rejected before any work, spending nothing.
        with self.assertRaises(ValueError):
            start_crafting_job(CORE, started, 'smith', now=JOB_NOW, base_instance_id=base,
                               creator=CREATOR, glow=True, creator_xp=1000000, creator_character_level=20,
                               base_item_id='weapon:longsword', recipe_id='magic-weapon',
                               effect_ids=('weapon-enhancement-1', 'weapon-enhancement-3'),
                               base_facts={'masterwork': True})
        worked = work_on_job(CORE, started, now=clock(5000), days=4, prerequisite_slots_expended=True)
        worked = work_on_job(CORE, worked, now=clock(9000), days=4, prerequisite_slots_expended=True)
        out, key = complete_crafting_job(CORE, worked, name='Keen Longsword +1')
        # The same instance is now the magic weapon; equip and project it.
        out = equip_item(CORE, out, 'smith', self.base, hand='primary', held=True)
        sheet = derive_sheet(CORE, history, 'human', dict(str=16, dex=14, con=14, int=10, wis=10, cha=10),
                             inventory_state=out, actor_id='smith', weapon_proficiencies=['weapon:longsword'])
        attack = sheet['attacks'][0]
        self.assertEqual((attack['attackBonus'], attack['criticalProfile']['threatMinimum'],
                          attack['damageBypassTags']), (10, 17, ['magic']))
        # Transfer the enchanted instance; nothing duplicates.
        out = transfer_item(CORE, out, self.base, 'ally', dict(kind='carrier', actorId='ally'),
                            access_confirmed=True)
        self.assertEqual(len(out['itemsByInstanceId']), 1)
        self.assertEqual(out['itemsByInstanceId'][self.base]['currentOwnerId'], 'ally')
        view = inventory_for(CORE, out, 'ally')
        self.assertEqual(list(view['magicItemsByInstanceId']), [self.base])
        # The composed item sells on its recorded market value (half offer).
        quote = quote_sale(CORE, out, 'ally', [self.base])
        self.assertEqual(quote['lines'][0]['listedPriceCp'], 831500)
        self.assertEqual(quote['lines'][0]['offerCp'], 831500 // 2)


if __name__ == '__main__':
    unittest.main()
