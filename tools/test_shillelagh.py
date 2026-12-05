import json
import unittest

from tools.actor_state import apply_cast, new_state
from tools.effect_state import apply_spell
from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.sheet_effects import weapon_size_remap

CORE = load_core()
CATALOG = CORE['effects']['spellEffectsBySpellId']
ITEMS = CORE['inventory']['itemsById']


def die(sides):
    return sides


CLOCK = dict(gameSeconds=0)


def cast_shillelagh(caster_level=4, item_instance_id='club-1'):
    return apply_spell([], CATALOG, 'shillelagh', caster_level, CLOCK, die,
                       item_instance_id=item_instance_id)[0]


def remap_effects(instance):
    return [(effect, {'casterLevel': instance['casterLevel'],
                      'itemInstanceId': instance.get('itemInstanceId')})
            for effect in CATALOG[instance['spellId']]]


class CorpusRowTest(unittest.TestCase):
    def test_shillelagh_enhancement_row_matches_its_prose(self):
        rows = CATALOG['shillelagh']
        enhancement = next(row for row in rows if row['operation'] == 'equipment-enhancement')
        self.assertEqual((enhancement['equipmentKinds'], enhancement['amount']),
                         (['weapon'], 1))
        self.assertEqual((enhancement['duration'], enhancement['source']['heading']),
                         ({'unit': 'minute', 'perCasterLevel': 1}, 'Shillelagh'))

    def test_remap_row_matches_its_prose(self):
        row = next(row for row in CATALOG['shillelagh'] if row['operation'] == 'weapon-size-remap')
        self.assertEqual((row['sizeSteps'], row['requiresNonmagical'], row['wieldedOnly']),
                         (2, True, True))
        self.assertEqual(row['allowedBaseIds'], ['club', 'quarterstaff'])
        self.assertEqual(row['applicationMode'], 'adjudicate')

    def test_the_ladder_examples_sit_in_the_corpus(self):
        ladder = CORE['inventory']['equipmentSizeRules']['weaponDamageByMediumDice']
        # Small club: one step above medium-base 1d6. Medium club: two steps
        # (1d6 -> 1d8 -> 2d6). Large club: three (1d8 -> 2d6 -> 3d6).
        self.assertEqual(ladder['1d6']['large'], '1d8')
        self.assertEqual(ladder['1d8']['large'], '2d6')
        self.assertEqual(ladder['2d6']['large'], '3d6')


class RemapTest(unittest.TestCase):
    def test_prose_examples_remap_exactly(self):
        instance = cast_shillelagh()
        effects = remap_effects(instance)
        club = dict(ITEMS['weapon:club'], enhancementBonus=0)
        self.assertEqual(weapon_size_remap(CORE, effects, 'club-1', club, 'medium')['damageDice'], '2d6')
        self.assertEqual(weapon_size_remap(CORE, effects, 'club-1', club, 'small')['damageDice'], '1d8')
        self.assertEqual(weapon_size_remap(CORE, effects, 'club-1', club, 'large')['damageDice'], '3d6')

    def test_quarterstaff_remaps_both_ends(self):
        instance = cast_shillelagh(item_instance_id='staff-1')
        staff = dict(ITEMS['weapon:quarterstaff'], enhancementBonus=0)
        result = weapon_size_remap(CORE, remap_effects(instance), 'staff-1', staff, 'medium')
        self.assertEqual((result['damageDice'], result['baseDamageDice']), ('2d6/2d6', '1d6/1d6'))

    def test_the_result_reports_its_effective_size(self):
        instance = cast_shillelagh()
        club = dict(ITEMS['weapon:club'], enhancementBonus=0)
        result = weapon_size_remap(CORE, remap_effects(instance), 'club-1', club, 'medium')
        self.assertEqual((result['effectiveSizeId'], result['sizeSteps']), ('huge', 2))
        small = weapon_size_remap(CORE, remap_effects(instance), 'club-1', club, 'small')
        self.assertEqual(small['effectiveSizeId'], 'large')

    def test_other_weapons_and_magic_weapons_fail_closed(self):
        instance = cast_shillelagh()
        effects = remap_effects(instance)
        greatclub = dict(ITEMS['weapon:greatclub'], enhancementBonus=0)
        with self.assertRaises(ValueError):
            weapon_size_remap(CORE, effects, 'club-1', greatclub, 'medium')
        magic_club = dict(ITEMS['weapon:club'], enhancementBonus=1)
        with self.assertRaises(ValueError):
            weapon_size_remap(CORE, effects, 'club-1', magic_club, 'medium')
        self.assertIsNone(weapon_size_remap(CORE, effects, 'other-club',
                                            dict(ITEMS['weapon:club'], enhancementBonus=0), 'medium'))

    def test_untranscribed_ladder_cells_fail_closed(self):
        instance = cast_shillelagh()
        effects = remap_effects(instance)
        club = dict(ITEMS['weapon:club'], enhancementBonus=0)
        # Huge club: four steps above medium-base 1d6 needs a 4d6-equivalent
        # cell the corpus table does not transcribe.
        with self.assertRaises(ValueError):
            weapon_size_remap(CORE, effects, 'club-1', club, 'huge')

    def test_the_cast_targets_one_equipment_instance(self):
        with self.assertRaises(ValueError):
            apply_spell([], CATALOG, 'shillelagh', 4, CLOCK, die)
        instance = cast_shillelagh(item_instance_id='oak-staff-9')
        self.assertEqual(instance['itemInstanceId'], 'oak-staff-9')


class ActorStateIntegrationTest(unittest.TestCase):
    def test_the_remap_reads_through_the_confirmed_state(self):
        state = new_state()
        state = apply_cast(state, CORE, 'shillelagh', 4, CLOCK, die,
                           item_instance_id='club-1')
        from tools.actor_state import project_sheet
        history = dict(characterLevel=4, classLevels={'druid': 4},
                       classBaseCombat=dict(bab=3, fort=4, ref=1, will=4))
        scores = dict(str=14, dex=12, con=12, int=10, wis=16, cha=8)
        sheet, swept, expired = project_sheet(CORE, history, 'human', scores, state, now=CLOCK)
        self.assertEqual((expired, len(swept['spellInstances'])), ([], 1))
        effects = [(effect, {'casterLevel': 4, 'itemInstanceId': swept['spellInstances'][0]['itemInstanceId']})
                   for effect in CATALOG['shillelagh']]
        result = weapon_size_remap(CORE, effects, 'club-1',
                                   dict(ITEMS['weapon:club'], enhancementBonus=0), 'medium')
        self.assertEqual(result['damageDice'], '2d6')
        # The spell-granted +1 enhancement also resolves for this instance.
        from tools.sheet_effects import equipment_enhancement_total
        self.assertEqual(equipment_enhancement_total(effects, 'club-1', ('weapon',)), 1)


if __name__ == '__main__':
    unittest.main()
