"""The item-creation feats: quotes, job gates, completions, and mends.

The potion, scroll, and wand base prices are formula-quoted from their
feats' verbatim prose (spell level x caster level x 50/25/750 gp); the
rod, staff, ring, and wondrous prices are table-quoted from
creationPricingById (assembled from the accessory and wondrous tables'
already-joined rows). Start spends supplies from the purse, requires the
XP paid at the beginning, enforces the feat prerequisites, the spell
level caps (potions 3rd, wands 4th), the chosen caster level's ceiling,
the potion creature-targeting confirmation, the wondrous market-vs-base
assumption, and the partial final day. Work and abandonment are the
crafting-job module's own transactions; completion materializes the
catalog item (wands and staffs with their 50 creation charges); mends
quote half costs and apply caller-side. Canon: FEATS.txt, MAGIC ITEM
CREATION.txt.
"""
import unittest

from tools.core_cache import load_core
from tools.game_time import start_next_turn, new_encounter
from tools.item_creation_jobs import complete_creation_job, mend_creation_quote, \
    quote_creation, start_creation_job, work_on_job
from tools.item_custody import adjust_purse, new_inventory

CORE = load_core()
MIC = CORE['inventory']['magicItemCreation']
NOW = dict(gameSeconds=0)


def clock(seconds):
    return dict(gameSeconds=seconds)


def creator(*feats, caster_level=7, spells=()):
    return dict(featIds=list(feats), casterLevel=caster_level,
                availableSpellIds=list(spells))


def funded(state, cp):
    return adjust_purse(CORE, state, 'creator', cp)


class CreationRulesTest(unittest.TestCase):
    """The catalog: pinned feat rules, the joined price rows, the scroll CLs."""

    def test_the_eight_feats_flip_typed_with_machines(self):
        by_id = CORE['feats']['byId']
        expected = {
            'brew-potion': 'tools/item_creation_jobs.py',
            'scribe-scroll': 'tools/item_creation_jobs.py',
            'craft-wand': 'tools/item_creation_jobs.py',
            'craft-rod': 'tools/item_creation_jobs.py',
            'craft-staff': 'tools/item_creation_jobs.py',
            'forge-ring': 'tools/item_creation_jobs.py',
            'craft-wondrous-item': 'tools/item_creation_jobs.py',
            'craft-magic-arms-and-armor': 'tools/crafting_jobs.py',
        }
        for key, machine in expected.items():
            self.assertEqual(by_id[key]['automation'], 'partial', key)
            self.assertIn(machine, by_id[key]['machine'], key)

    def test_the_formula_rules(self):
        feats = MIC['featsById']
        self.assertEqual(feats['brew-potion']['basePriceFormula'],
                         'spellLevel x casterLevel x 50 gp')
        self.assertEqual(feats['scribe-scroll']['basePriceFormula'],
                         'spellLevel x casterLevel x 25 gp')
        self.assertEqual(feats['craft-wand']['basePriceFormula'],
                         'casterLevel x spellLevel x 750 gp')
        for key, gp in (('brew-potion', 50), ('scribe-scroll', 25), ('craft-wand', 750)):
            with self.subTest(key=key):
                self.assertEqual(feats[key]['basePriceGpPerSpellLevelCasterLevel'], gp)
                self.assertIn(f'{gp} gp', feats[key]['basePriceFormula'])
        self.assertEqual([feats[key]['prerequisiteCasterLevel'] for key in
                          ('scribe-scroll', 'brew-potion', 'craft-wand', 'craft-rod',
                           'craft-magic-arms-and-armor', 'craft-staff', 'forge-ring')],
                         [1, 3, 5, 9, 5, 12, 12])

    def test_the_pricing_rows_join_the_catalog(self):
        pricing = MIC['creationPricingById']
        self.assertEqual(pricing['magic:rings:feather-falling']['marketPriceCp'], 220000)
        self.assertEqual(pricing['magic:wands:burning-hands']['marketPriceCp'], 75000)
        self.assertEqual(pricing['magic:staff-fire']['marketPriceCp'], 2850000)
        self.assertEqual(pricing['magic:wondrous:universal-solvent']['marketPriceCp'], 5000)
        for item_id, row in pricing.items():
            self.assertIn(item_id, CORE['inventory']['itemsById'], item_id)
            self.assertGreater(row['marketPriceCp'], 0)
        self.assertEqual(pricing['magic:wondrous:universal-solvent']['assumptionIds'],
                         ['market-price-used-as-base-price'])

    def test_the_scroll_caster_level_table(self):
        levels = MIC['scrollCasterLevels']['defaultCasterLevelBySpellLevel']
        self.assertEqual({level: row['casterLevel'] for level, row in levels.items()},
                         {'0': 1, '1': 1, '2': 3, '3': 5, '4': 7, '5': 9, '6': 11,
                          '7': 13, '8': 15, '9': 17})


class QuoteTest(unittest.TestCase):
    """The formula and table quotes."""

    def test_the_potion_formula(self):
        quote = quote_creation(CORE, feat_id='brew-potion', spell_id='cure-light-wounds',
                               caster_level=1, targets_creatures=True)
        self.assertEqual((quote['status'], quote['itemId']), ('quoted',
                          'magic:potions-oils:cure-light-wounds-potion'))
        self.assertEqual((quote['basePriceCp'], quote['suppliesCp'], quote['xp']),
                         (5000, 2500, 2))
        self.assertEqual((quote['workDays'], quote['workDaysExact']), (1, 0.05))
        quote = quote_creation(CORE, feat_id='brew-potion', spell_id='cure-light-wounds',
                               caster_level=3, targets_creatures=True)
        self.assertEqual((quote['basePriceCp'], quote['xp']), (15000, 6))
        # Potions always take just one day to brew (MAGIC ITEM CREATION.txt's
        # exception to one day per 1,000 gp), whatever the base price schedules.
        big = quote_creation(CORE, feat_id='brew-potion', spell_id='haste',
                             caster_level=20, targets_creatures=True)
        self.assertEqual((big['basePriceCp'], big['workDays'], big['status']),
                         (300000, 1, 'quoted'))

    def test_the_scroll_formula_and_obligations(self):
        quote = quote_creation(CORE, feat_id='scribe-scroll', spell_id='fireball',
                               caster_level=5)
        self.assertEqual((quote['status'], quote['itemId']), ('quoted',
                          'magic:arcane-scrolls:3:fireball'))
        self.assertEqual((quote['basePriceCp'], quote['workDays']), (37500, 1))
        xp_scroll = quote_creation(CORE, feat_id='scribe-scroll', spell_id='limited-wish',
                                   caster_level=13)
        self.assertEqual(xp_scroll['itemId'], 'magic:arcane-scrolls:7:limited-wish')
        self.assertTrue(any('XP' in obligation or 'material component' in obligation
                            for obligation in xp_scroll['obligations']))

    def test_the_wand_formula_and_fifty_copies(self):
        quote = quote_creation(CORE, feat_id='craft-wand', spell_id='burning-hands',
                               caster_level=5)
        self.assertEqual(quote['itemId'], 'magic:wands:burning-hands')
        self.assertEqual((quote['basePriceCp'], quote['xp']), (375000, 150))
        self.assertEqual(quote['workDays'], 4)
        self.assertTrue(any('50 charges' in row for row in quote['obligations']))

    def test_the_level_caps(self):
        with self.assertRaisesRegex(ValueError, '3rd-level or lower'):
            quote_creation(CORE, feat_id='brew-potion', spell_id='polymorph',
                           caster_level=7, targets_creatures=True)
        # polymorph is a 4th-level spell — a legal wand; cone of cold is 5th.
        legal = quote_creation(CORE, feat_id='craft-wand', spell_id='polymorph',
                               caster_level=7)
        self.assertTrue(legal['itemId'])
        with self.assertRaisesRegex(ValueError, '4th-level or lower'):
            quote_creation(CORE, feat_id='craft-wand', spell_id='cone-of-cold',
                           caster_level=11)

    def test_the_potion_creature_gate(self):
        with self.assertRaisesRegex(ValueError, 'targets one or more creatures'):
            quote_creation(CORE, feat_id='brew-potion', spell_id='cure-light-wounds',
                           caster_level=1)

    def test_the_table_quotes_and_the_partial_day(self):
        quote = quote_creation(CORE, feat_id='craft-staff', item_id='magic:staff-fire')
        self.assertEqual((quote['basePriceCp'], quote['xp']), (2850000, 1140))
        self.assertEqual((quote['workDays'], quote['finalDayHours']), (29, 4.0))
        self.assertEqual(quote['reasonIds'], ['partial-final-day'])
        quote = quote_creation(CORE, feat_id='forge-ring',
                               item_id='magic:rings:feather-falling')
        self.assertEqual((quote['basePriceCp'], quote['workDays']), (220000, 3))
        self.assertEqual(quote['finalDayHours'], 1.6)
        exact = quote_creation(CORE, feat_id='forge-ring',
                               item_id='magic:ring-protection-1')
        self.assertEqual(exact['status'], 'quoted')
        self.assertIsNone(exact['finalDayHours'])

    def test_the_wondrous_assumption(self):
        quote = quote_creation(CORE, feat_id='craft-wondrous-item',
                               item_id='magic:wondrous:universal-solvent')
        self.assertEqual(quote['assumptionIds'], ['market-price-used-as-base-price'])
        self.assertTrue(any('market price equals the base price' in row
                            for row in quote['obligations']))


class JobLifecycleTest(unittest.TestCase):
    """Start, work, complete; the gates along the way."""

    def potion_job(self, *, purse=100000, **overrides):
        state = funded(new_inventory(), purse)
        facts = dict(now=NOW, feat_id='brew-potion',
                     creator=creator('brew-potion', spells=['cure-light-wounds']),
                     spell_id='cure-light-wounds', caster_level=1,
                     targets_creatures=True, creator_xp=1000000, creator_character_level=20)
        facts.update(overrides)
        return start_creation_job(CORE, state, 'creator', **facts)

    def test_the_potion_lifecycle(self):
        state = self.potion_job()
        job = state['craftingJob']
        self.assertEqual(job['quote']['suppliesCp'], 2500)
        self.assertEqual(state['balancesCp']['creator'], 97500)
        state = work_on_job(CORE, state, now=clock(86400), days=1)
        self.assertEqual(state['craftingJob']['status'], 'work-complete')
        state, key = complete_creation_job(CORE, state, 'creator',
                                           now=clock(90000))
        instance = state['itemsByInstanceId'][key]
        self.assertEqual(instance['itemId'], 'magic:potions-oils:cure-light-wounds-potion')
        self.assertEqual(instance['location'], dict(kind='carrier', actorId='creator'))
        self.assertIsNone(state.get('craftingJob'))
        receipt = state['resolvedItemUses']['creation:' + key]
        self.assertEqual((receipt['basePriceCp'], receipt['xp']), (5000, 2))

    def test_the_start_gates(self):
        with self.assertRaisesRegex(ValueError, 'does not own brew-potion'):
            self.potion_job(creator=creator('scribe-scroll',
                                            spells=['cure-light-wounds']))
        with self.assertRaisesRegex(ValueError, 'requires caster level 3'):
            self.potion_job(creator=creator('brew-potion', caster_level=2,
                                            spells=['cure-light-wounds']))
        with self.assertRaisesRegex(ValueError, 'cannot exceed your own'):
            self.potion_job(creator=creator('brew-potion', caster_level=3,
                                            spells=['cure-light-wounds']),
                            caster_level=4)
        with self.assertRaisesRegex(ValueError, 'Spend the 2 XP'):
            self.potion_job(creator_xp=None, creator_character_level=None)
        with self.assertRaisesRegex(ValueError, 'purse cannot cover'):
            self.potion_job(purse=1000)
        with self.assertRaisesRegex(ValueError, 'one item at a time'):
            state = self.potion_job()
            self.potion_job_from(state)

    def potion_job_from(self, state, **overrides):
        facts = dict(now=clock(3600), feat_id='brew-potion',
                     creator=creator('brew-potion', spells=['cure-light-wounds']),
                     spell_id='cure-light-wounds', caster_level=1,
                     targets_creatures=True, creator_xp=1000000, creator_character_level=20)
        facts.update(overrides)
        return start_creation_job(CORE, state, 'creator', **facts)

    def test_the_partial_final_day_gate(self):
        state = funded(new_inventory(), 500000)
        with self.assertRaisesRegex(ValueError, 'final partial day of 6.0 hours'):
            start_creation_job(CORE, state, 'creator', now=NOW, feat_id='craft-wand',
                               creator=creator('craft-wand', spells=['burning-hands']),
                               spell_id='burning-hands', caster_level=5, creator_xp=1000000, creator_character_level=20)
        state = start_creation_job(CORE, state, 'creator', now=NOW, feat_id='craft-wand',
                                   creator=creator('craft-wand', spells=['burning-hands']),
                                   spell_id='burning-hands', caster_level=5, creator_xp=1000000, creator_character_level=20,
                                   partial_final_day_confirmed=True)
        state = work_on_job(CORE, state, now=clock(86400), days=4)
        state, key = complete_creation_job(CORE, state, 'creator', now=clock(90000))
        instance = state['itemsByInstanceId'][key]
        self.assertEqual(instance['itemId'], 'magic:wands:burning-hands')
        self.assertEqual(instance['state']['remainingCharges'], 50)

    def test_the_wondrous_assumption_gate(self):
        state = funded(new_inventory(), 100000)
        with self.assertRaisesRegex(ValueError, 'market price equals the base price'):
            start_creation_job(CORE, state, 'creator', now=NOW,
                               feat_id='craft-wondrous-item',
                               creator=creator('craft-wondrous-item'),
                               item_id='magic:wondrous:universal-solvent', creator_xp=1000000, creator_character_level=20)
        state = start_creation_job(CORE, state, 'creator', now=NOW,
                                   feat_id='craft-wondrous-item',
                                   creator=creator('craft-wondrous-item'),
                                   item_id='magic:wondrous:universal-solvent',
                                   assumptions_confirmed=True, creator_xp=1000000, creator_character_level=20)
        state = work_on_job(CORE, state, now=clock(86400), days=1)
        state, key = complete_creation_job(CORE, state, 'creator', now=clock(90000))
        self.assertEqual(state['itemsByInstanceId'][key]['itemId'],
                         'magic:wondrous:universal-solvent')

    def test_the_staff_charges_materialize(self):
        state = funded(new_inventory(), 2000000)
        state = start_creation_job(CORE, state, 'creator', now=NOW,
                                   feat_id='craft-staff',
                                   creator=creator('craft-staff', caster_level=12),
                                   item_id='magic:staff-fire', creator_xp=1000000, creator_character_level=20,
                                   partial_final_day_confirmed=True)
        self.assertEqual(state['balancesCp']['creator'], 2000000 - 1425000)
        state = work_on_job(CORE, state, now=clock(86400), days=29)
        state, key = complete_creation_job(CORE, state, 'creator', now=clock(90000))
        instance = state['itemsByInstanceId'][key]
        self.assertEqual(instance['itemId'], 'magic:staff-fire')
        self.assertEqual(instance['state']['remainingCharges'], 50)

    def test_abandonment_wastes_the_job(self):
        from tools.item_creation_jobs import abandon_crafting_job
        state = self.potion_job()
        state, wasted = abandon_crafting_job(state)
        self.assertEqual((wasted['suppliesCp'], wasted['xp']), (2500, 2))
        self.assertIsNone(state.get('craftingJob'))

    def test_the_xp_debit_is_enforced_against_the_ledger(self):
        # Level 7 floor is 500 * 7 * 6 = 21000 XP; paying 2 from 21001 would
        # drop below it, so the machine refuses (the DMG no-delevel rule).
        with self.assertRaisesRegex(ValueError, 'cannot pay the 2 XP without losing a level'):
            self.potion_job(creator_xp=21001, creator_character_level=7)
        with self.assertRaisesRegex(ValueError, 'cannot pay the 2 XP'):
            self.potion_job(creator_xp=500, creator_character_level=3)
        state = self.potion_job(creator_xp=21003, creator_character_level=7)
        job = state['craftingJob']
        self.assertEqual((job['xpDebit'], job['creatorXpAfterDebit']), (2, 21001))

    def test_the_xp_ledger_arguments_are_required_when_the_quote_costs_xp(self):
        with self.assertRaisesRegex(ValueError, "supply the creator's effective XP"):
            self.potion_job(creator_xp=None, creator_character_level=None)

    def test_the_arms_and_armor_feat_routes_to_the_other_machine(self):
        state = funded(new_inventory(), 100000)
        with self.assertRaisesRegex(ValueError, 'enchants a mundane base'):
            start_creation_job(CORE, state, 'creator', now=NOW,
                               feat_id='craft-magic-arms-and-armor',
                               creator=creator('craft-magic-arms-and-armor'),
                               item_id='magic:wondrous:universal-solvent', creator_xp=1000000, creator_character_level=20)


class MendQuoteTest(unittest.TestCase):
    """The mend path quotes halves and applies caller-side."""

    def test_the_ring_mend(self):
        quote = mend_creation_quote(CORE, feat_id='forge-ring',
                                    item_id='magic:rings:feather-falling')
        self.assertEqual((quote['xp'], quote['suppliesCp'], quote['workDays']),
                         (44.0, 55000.0, 1.5))
        self.assertIn('no broken-item state', quote['application'])

    def test_the_scope(self):
        with self.assertRaisesRegex(ValueError, 'ring and the wondrous'):
            mend_creation_quote(CORE, feat_id='brew-potion',
                                item_id='magic:potions-oils:cure-light-wounds-potion')


if __name__ == '__main__':
    unittest.main()
