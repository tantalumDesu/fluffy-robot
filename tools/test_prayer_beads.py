import json
import unittest

from tools.core_cache import load_core
from tools.derived_stats import derive_sheet, sheet_inputs
from tools.game_time import new_encounter, start_next_turn
from tools.item_custody import add_item, new_inventory
from tools.level_history import replay_level_history
from tools.prayer_beads import link_strand_profiles, use_bead
from tools.organize_core import canon_path

CORE = load_core()
ITEMS = CORE['inventory']['itemsById']
STRANDS = ('magic:wondrous:strand-of-prayer-beads-lesser',
           'magic:wondrous:strand-of-prayer-beads',
           'magic:wondrous:strand-of-prayer-beads-greater')


def clock(seconds):
    encounter, _ = start_next_turn(new_encounter(['hero']))
    encounter['startSeconds'] = seconds
    encounter['round'] = 1
    return encounter


def unlinked_definitions():
    import copy
    definitions = {}
    for item_id in STRANDS:
        definition = copy.deepcopy(ITEMS[item_id])
        definition.pop('beadProfile', None)
        definition['resolution'] = 'reference-only'
        definitions[item_id] = definition
    return definitions


def relink(definitions, text_override=None):
    if text_override is not None:
        text = text_override
    else:
        with open(canon_path('WONDROUS ITEMS.txt'), encoding='utf-8') as handle:
            text = handle.read().splitlines()
    link_strand_profiles(definitions, lambda file: text,
                         lambda file, **anchor: {'file': file, **anchor})


class StrandLinkingTest(unittest.TestCase):
    """The three strands type with their bead inventories, guarded verbatim."""

    def test_the_three_strands_type_with_their_bead_sets(self):
        expectations = {
            'magic:wondrous:strand-of-prayer-beads-lesser': ('blessing', 'healing'),
            'magic:wondrous:strand-of-prayer-beads': ('healing', 'karma', 'smiting'),
            'magic:wondrous:strand-of-prayer-beads-greater': ('healing', 'karma', 'summons',
                                                              'wind-walking'),
        }
        for item_id, beads in expectations.items():
            item = ITEMS[item_id]
            self.assertEqual(item['resolution'], 'supported-workflow', item_id)
            self.assertEqual(sorted(item['beadProfile']['beadsById']), sorted(beads), item_id)

    def test_the_bead_kinds_follow_the_activation_sentence(self):
        for item_id in STRANDS:
            for bead_id, bead in ITEMS[item_id]['beadProfile']['beadsById'].items():
                want = 'spell-trigger' if bead_id in ('blessing', 'healing', 'smiting',
                                                      'wind-walking') else 'divine-activated'
                self.assertEqual(bead['kind'], want, f'{item_id}: {bead_id}')
        smiting = ITEMS['magic:wondrous:strand-of-prayer-beads']['beadProfile']['beadsById']['smiting']
        self.assertEqual(smiting['spells'],
                         ['chaos-hammer', 'holy-smite', 'orders-wrath', 'unholy-blight'])
        self.assertEqual(smiting['willSave'], dict(dc=17, mode='partial'))
        healing = ITEMS['magic:wondrous:strand-of-prayer-beads-lesser']['beadProfile']['beadsById']['healing']
        self.assertEqual(healing['spells'],
                         ['cure-serious-wounds', 'remove-blindness-deafness', 'remove-disease'])

    def test_every_bead_spell_is_typed_in_the_catalog(self):
        for item_id in STRANDS:
            for bead in ITEMS[item_id]['beadProfile']['beadsById'].values():
                for spell_id in bead.get('spells', ()):
                    self.assertIn(spell_id, CORE['effects']['spellEffectsBySpellId'], spell_id)

    def test_the_price_deductions_match_the_prose(self):
        greater = ITEMS['magic:wondrous:strand-of-prayer-beads-greater']['beadProfile']
        self.assertEqual(greater['priceDeductionsGpById'],
                         {'healing': 9000, 'karma': 20000, 'summons': 20000,
                          'wind-walking': 46800})

    def test_the_source_guards_fire_on_changed_prose(self):
        cases = ('A lesser strand of prayer beads has a bead of blessing and a bead of '
                 'healing.',
                 'Each special bead can be used once per day',
                 'The beads of blessing, smiting, and wind walking function as spell trigger '
                 'items',
                 'Wearer casts his spells at +4 caster level. Effect lasts 10 minutes.',
                 'bead of wind walking \u201346,800 gp.')
        for needle in cases:
            with self.assertRaises(ValueError, msg=needle[:44]):
                with open(canon_path('WONDROUS ITEMS.txt'), encoding='utf-8') as handle:
                    text = handle.read().splitlines()
                text = [row.replace(needle, 'the wording changed entirely') for row in text]
                relink(unlinked_definitions(), text)

    def test_the_relink_is_idempotent_on_pristine_copies(self):
        definitions = unlinked_definitions()
        relink(definitions)
        for item_id in STRANDS:
            self.assertEqual(definitions[item_id]['resolution'], 'supported-workflow', item_id)
            self.assertNotIn('stayReason', definitions[item_id], item_id)


class BeadMachineTest(unittest.TestCase):
    """Activation: reveal gate, trigger/divine gates, daily windows, once-ever."""

    @classmethod
    def setUpClass(cls):
        cls.history = replay_level_history(CORE, ['cleric'])
        cls.scores = dict(str=10, dex=10, con=10, int=10, wis=10, cha=10)

    def strand(self, slug='magic:wondrous:strand-of-prayer-beads-greater'):
        state, key = add_item(CORE, new_inventory(), slug,
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return state, key

    def use(self, inventory, key, attempt_id, bead_id, *, day_id=1, enc_seconds=1000,
            **kwargs):
        facts = dict(confirmed_action='standard', caller_provokes=False, day_id=day_id,
                     divine_spell_cast=True)
        facts.update(kwargs)
        return use_bead(CORE, inventory, clock(enc_seconds), 'hero', key,
                        attempt_id=attempt_id, bead_id=bead_id, **facts)

    def test_the_reveal_gate_is_strand_wide_and_recorded_once(self):
        state, key = self.strand()
        with self.assertRaisesRegex(ValueError, 'reveals its powers'):
            self.use(state, key, 'r0', 'karma', divine_spell_cast=False, divine_caster=True)
        inventory, _, _, receipt = self.use(state, key, 'r1', 'karma', divine_caster=True)
        self.assertTrue(inventory['itemsByInstanceId'][key]['state']['powersRevealed'])
        # One revealed strand reveals every bead: the summons bead needs no
        # second reveal.
        inventory, _, _, receipt = self.use(inventory, key, 'r2', 'summons', divine_caster=True)
        self.assertEqual(receipt['status'], 'summoned')

    def test_spell_trigger_beads_need_the_trigger_confirmed(self):
        state, key = self.strand('magic:wondrous:strand-of-prayer-beads-lesser')
        with self.assertRaisesRegex(ValueError, 'trigger capability'):
            self.use(state, key, 't0', 'blessing', spell_id='bless', caster_level=5)
        inventory, spent, effects, receipt = self.use(
            state, key, 't1', 'blessing', trigger_confirmed=True, spell_id='bless',
            caster_level=5)
        self.assertEqual(receipt['status'], 'applied')
        self.assertEqual(receipt['casterLevel'], 5)
        self.assertEqual([e['spellId'] for e in effects], ['bless'])
        # Bless holds 1 minute per caster level: 5 minutes at CL 5.
        self.assertEqual(effects[0]['expiry']['gameSeconds'] - 1000, 300)
        self.assertEqual(effects[0]['itemInstanceId'], key)

    def test_a_bead_casts_only_its_own_spells_at_a_confirmed_level(self):
        state, key = self.strand('magic:wondrous:strand-of-prayer-beads')
        with self.assertRaisesRegex(ValueError, 'casts one of'):
            self.use(state, key, 's0', 'smiting', trigger_confirmed=True,
                     spell_id='bless', caster_level=5)
        with self.assertRaisesRegex(ValueError, 'caster level'):
            self.use(state, key, 's1', 'smiting', trigger_confirmed=True,
                     spell_id='holy-smite')

    def test_daily_beads_work_once_per_day_each(self):
        state, key = self.strand('magic:wondrous:strand-of-prayer-beads-lesser')
        inventory, _, _, receipt = self.use(state, key, 'd1', 'blessing',
                                            trigger_confirmed=True, spell_id='bless',
                                            caster_level=5)
        self.assertEqual(receipt['dayId'], 1)
        # The blessing bead's window is spent; the healing bead's is not.
        with self.assertRaisesRegex(ValueError, 'no daily uses remaining'):
            self.use(inventory, key, 'd2', 'blessing', trigger_confirmed=True,
                     spell_id='bless', caster_level=5)
        inventory, _, _, receipt = self.use(inventory, key, 'd3', 'healing',
                                            trigger_confirmed=True,
                                            spell_id='remove-blindness-deafness',
                                            caster_level=5)
        self.assertEqual(receipt['dayId'], 1)
        # Both windows refresh the next day.
        inventory, _, _, receipt = self.use(inventory, key, 'd4', 'blessing', day_id=2,
                                            trigger_confirmed=True, spell_id='bless',
                                            caster_level=5)
        self.assertEqual(receipt['dayId'], 2)

    def test_healing_spells_with_dice_need_a_roll_function(self):
        state, key = self.strand('magic:wondrous:strand-of-prayer-beads-lesser')
        with self.assertRaisesRegex(ValueError, 'roll function'):
            self.use(state, key, 'h0', 'healing', trigger_confirmed=True,
                     spell_id='cure-serious-wounds', caster_level=5)
        inventory, _, effects, receipt = self.use(
            state, key, 'h1', 'healing', trigger_confirmed=True,
            spell_id='cure-serious-wounds', caster_level=5, roll_die=lambda sides: 4)
        # Instantaneous heals leave no lingering instance; delivery is
        # caller-side under the same convention as scrolls.
        self.assertEqual(receipt['status'], 'instantaneous-caller-side')
        self.assertEqual(effects, [])

    def test_karma_returns_the_caster_level_effect_for_the_sheet(self):
        state, key = self.strand()
        with self.assertRaisesRegex(ValueError, 'capable of casting divine spells'):
            self.use(state, key, 'k0', 'karma')
        inventory, spent, pairs, receipt = self.use(state, key, 'k1', 'karma',
                                                    divine_caster=True)
        self.assertEqual(receipt['expiry']['gameSeconds'] - 1000, 600)
        self.assertEqual(receipt['effect'], 'caster level +4 for 10 minutes')
        effect, params = pairs[0]
        self.assertEqual((effect['operation'], effect['amount']), ('caster-level-bonus', 4))
        sheet = derive_sheet(CORE, self.history, 'human', self.scores, inventory_state=inventory,
                             actor_id='hero', inputs=sheet_inputs(active_effects=pairs))
        self.assertEqual(sheet['itemGrantFacts']['casterLevelBonus'], 4)

    def test_the_summons_bead_works_once_and_flips_nonmagical(self):
        state, key = self.strand()
        with self.assertRaisesRegex(ValueError, 'capable of casting divine spells'):
            self.use(state, key, 'y0', 'summons', trigger_confirmed=False)
        inventory, spent, effects, receipt = self.use(state, key, 'y1', 'summons',
                                                      divine_caster=True)
        self.assertEqual((receipt['status'], effects), ('summoned', []))
        self.assertEqual(receipt['expiry']['gameSeconds'] - 1000, 86400)
        self.assertIn('geas', receipt['emissary']['frivolousPunishment'])
        self.assertIn('Outer Planes', receipt['emissary']['resolution'])
        bead_state = inventory['itemsByInstanceId'][key]['state']['beadsById']['summons']
        self.assertTrue(bead_state['usedEver'] and bead_state['nonmagical'])
        # Even a later day refuses: the bead worked its once.
        with self.assertRaisesRegex(ValueError, 'nonmagical'):
            self.use(inventory, key, 'y2', 'summons', day_id=2, divine_caster=True)
        # The strand keeps working around its dead bead.
        inventory, _, _, receipt = self.use(inventory, key, 'y3', 'karma', divine_caster=True)
        self.assertEqual(receipt['status'], 'applied')

    def test_the_smiting_bead_carries_its_will_dc_row(self):
        state, key = self.strand('magic:wondrous:strand-of-prayer-beads')
        inventory, _, effects, receipt = self.use(state, key, 'm1', 'smiting',
                                                  trigger_confirmed=True,
                                                  spell_id='holy-smite', caster_level=9)
        # Smites are instantaneous damage: delivery is caller-side, like scrolls.
        self.assertEqual(receipt['status'], 'instantaneous-caller-side')
        profile = ITEMS['magic:wondrous:strand-of-prayer-beads']['beadProfile']['beadsById']['smiting']
        self.assertEqual(profile['willSave']['dc'], 17)


if __name__ == '__main__':
    unittest.main()
