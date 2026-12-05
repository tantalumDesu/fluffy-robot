"""The SRD carrying-capacity derivation (tools/carrying_capacity.py): Strength
table, size multipliers, the Tremendous Strength rule, and the limb-class
judgment table that types derived capacity for every mount-flagged creature
whose source prints no capacity prose.

The module's constants are asserted equal to the sourced RULES.txt table and
the size-category multipliers at bake time; these tests pin the derivation
against the official printed corpus it was validated on.
"""
import unittest

try:
    from . import carrying_capacity
    from .core_cache import load_core
except ImportError:  # bare-import fallback
    import carrying_capacity
    from core_cache import load_core


class TableTest(unittest.TestCase):
    """Table: Carrying Capacity heavy column, plus Tremendous Strength."""

    def test_sourced_rows(self):
        self.assertEqual((carrying_capacity.HEAVY_LOAD_LB[10],
                          carrying_capacity.HEAVY_LOAD_LB[13],
                          carrying_capacity.HEAVY_LOAD_LB[18],
                          carrying_capacity.HEAVY_LOAD_LB[29]), (100, 150, 300, 1400))

    def test_the_module_table_equals_the_sourced_rules_table(self):
        core = load_core()
        sourced = {row['strength']: row['heavyLb']
                   for row in core['inventory']['carryingCapacity']}
        self.assertEqual(sourced, carrying_capacity.HEAVY_LOAD_LB)

    def test_tremendous_strength(self):
        # Str 30: same ones digit as 20, one x4 step. Elephant: 1600 x Huge
        # quadruped 6 = 9600 heavy.
        self.assertEqual(carrying_capacity.heavy_load_lb(30), 1600)
        self.assertEqual(carrying_capacity.heavy_load_lb(33), 2400)
        self.assertEqual(carrying_capacity.heavy_load_lb(40), 6400)
        self.assertEqual(carrying_capacity.derive(30, 'huge', 'quadruped'),
                         (3200, 6400, 9600))


class OfficialCorpusTest(unittest.TestCase):
    """Every official printed capacity line that follows the derivation
    reproduces exactly (the corpus the convention was validated on)."""

    OFFICIAL = (  # (Str, size, printed light/heavy)
        (10, 'medium', 50, 150),    # donkey
        (13, 'medium', 75, 225),    # pony
        (15, 'medium', 100, 300),   # warpony, riding dog
        (16, 'large', 230, 690),    # mule, light warhorse
        (18, 'large', 300, 900),    # heavy warhorse, camel, griffon,
                                    # hippogriff, pegasus, giant eagle,
                                    # giant owl, nightmare
        (15, 'large', 200, 600),    # heavy horse (prints the Str-15 row)
        (13, 'large', 150, 450),    # light horse (prints the Str-13 row)
        (21, 'large', 460, 1380),   # howler
    )

    def test_the_corpus_derives_exactly(self):
        for strength, size, light, heavy in self.OFFICIAL:
            derived = carrying_capacity.derive(strength, size, 'quadruped')
            self.assertEqual((derived[0], derived[2]), (light, heavy),
                             f'Str {strength} {size}')

    def test_the_ox_derives_from_its_own_row(self):
        # Ox: Str 20 Large quadruped = 400/800/1200, exactly the sheet prose.
        self.assertEqual(carrying_capacity.derive(20, 'large', 'quadruped'),
                         (400, 800, 1200))

    def test_drag_is_five_times_heavy_where_official_prints_it(self):
        for drag, heavy in ((750, 150), (1500, 300), (2250, 450), (3000, 600),
                            (4500, 900), (6900, 1380)):
            self.assertEqual(drag, 5 * heavy)

    def test_the_recorded_prose_quirks(self):
        # The heavy/light horses print the row one Strength below their own
        # stat block; the transcribed prose stands and the audit records the
        # quirk instead of flagging it.
        self.assertEqual(sorted(carrying_capacity.PROSE_QUIRK_EXCEPTIONS),
                         ['horse-heavy', 'horse-light'])
        self.assertEqual(carrying_capacity.derive(16, 'large', 'quadruped'),
                         (230, 460, 690))  # not the printed 200/400/600
        self.assertEqual(carrying_capacity.derive(14, 'large', 'quadruped'),
                         (175, 350, 525))  # not the printed 150/300/450


class ConventionTest(unittest.TestCase):
    """Max-based thirds, rounded half-up."""

    def test_half_up_rounding(self):
        # Str 14 Medium quadruped: heavy 175 x 1.5 = 262.5 -> 263.
        self.assertEqual(carrying_capacity.derive(14, 'medium', 'quadruped'),
                         (88, 175, 263))
        # Str 11 Medium quadruped: heavy 115 x 1.5 = 172.5 -> 173.
        self.assertEqual(carrying_capacity.derive(11, 'medium', 'quadruped')[2], 173)

    def test_thirds_of_the_derived_heavy(self):
        for strength, size in ((14, 'medium'), (11, 'medium'), (27, 'huge')):
            light, medium, heavy = carrying_capacity.derive(strength, size, 'biped')
            self.assertEqual((round(heavy / 3), round(2 * heavy / 3)), (light, medium))


class LimbClassTest(unittest.TestCase):
    """The judgment table: every id is unique, classes valid, judgment calls
    pinned with reasons."""

    def test_ids_are_unique_and_classes_valid(self):
        self.assertEqual(len(carrying_capacity.LIMB_CLASS), 60)
        for creature_id, (limb_class, reason) in carrying_capacity.LIMB_CLASS.items():
            self.assertIn(limb_class, ('quadruped', 'biped'), creature_id)
            self.assertTrue(reason, creature_id)

    def test_the_judgment_calls(self):
        table = carrying_capacity.LIMB_CLASS
        self.assertEqual(table['monstrous-spider-large'][0], 'quadruped')   # eight legs
        self.assertEqual(table['octopus-giant'][0], 'quadruped')            # eight arms
        self.assertEqual(table['dinosaur-tyrannosaurus'][0], 'biped')       # theropod
        self.assertEqual(table['dinosaur-elasmosaurus'][0], 'quadruped')    # four flippers
        self.assertEqual(table['snake-viper-huge'][0], 'biped')             # no limbs
        self.assertEqual(table['whale-orca'][0], 'biped')                   # fins
        self.assertEqual(table['eagle'][0], 'quadruped')                    # wings count
        self.assertEqual(table['unicorn'][0], 'quadruped')
        self.assertEqual(table['celestial-charger'][0], 'quadruped')

    def test_prose_limb_classes_are_all_quadrupeds(self):
        self.assertEqual(set(carrying_capacity.PROSE_LIMB_CLASS.values()), {'quadruped'})
        self.assertEqual(len(carrying_capacity.PROSE_LIMB_CLASS), 15)


class DerivedRecordTest(unittest.TestCase):
    """The typed record shape the custody rule consumes."""

    def test_the_record_carries_its_basis(self):
        record = carrying_capacity.derived_capacity(
            'wolf', {'str': 13}, 'medium', 'quadruped', 'four legs')
        self.assertEqual((record['lightLb'], record['mediumLb'],
                          record['heavyLb'], record['dragLb']), (75, 150, 225, 1125))
        self.assertEqual(record['derived']['ruleStrength'], 13)
        self.assertEqual(record['derived']['sizeId'], 'medium')
        self.assertEqual(record['derived']['limbClass'], 'quadruped')
        self.assertEqual(record['derived']['limbReason'], 'four legs')
        self.assertIn('Tremendous Strength', record['derived']['reference'])

    def test_re_derivation_matches_the_baked_records(self):
        core = load_core()
        registries = (core['companions']['creaturesById'],
                      core['companions']['improvedFamiliarOptionsById'])
        checked = 0
        for registry in registries:
            for creature_id, record in registry.items():
                capacity = record.get('carryingCapacity', {})
                if 'derived' not in capacity:
                    continue
                basis = capacity['derived']
                self.assertEqual(
                    (capacity['lightLb'], capacity['mediumLb'], capacity['heavyLb']),
                    carrying_capacity.derive(basis['ruleStrength'], basis['sizeId'],
                                             basis['limbClass']), creature_id)
                self.assertEqual(capacity['dragLb'], 5 * capacity['heavyLb'], creature_id)
                checked += 1
        self.assertEqual(checked, 60)


if __name__ == '__main__':
    unittest.main()
