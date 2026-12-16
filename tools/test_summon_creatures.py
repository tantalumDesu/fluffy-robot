"""The transcribed summoned creatures run: every block the DM has given stat
blocks for (ELEMENTALS.txt and OUTSIDERS.txt) is verified end-to-end —
resolving every summon-list entry that has a block, checking the arithmetic
of each record against its own prose (Hit Dice, BAB by creature type,
grapple, initiative, saves, attack bonuses), the typed combat defenses read
out of the Special Qualities lines, and the celestial/fiendish overlays.

The arithmetic rules were verified against the SRD text of the same monsters:
outsiders have a full Hit-Die BAB, elementals and constructs 3/4 (the
retriever proves the construct rule), Improved Grapple is +4 (the barbed
devil), Weapon Focus +1 (the fire elders and the invisible stalker), the
trumpet archon's +4 greatsword carries its enhancement bonus, the night hag's
saves include the +2 heartstone resistance bonus her prose states, and the
bebilith's grapple is the book's own +29. Two recorded exceptions, no
transcription errors.
"""
import json
import math
import re
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.summon_creatures import resolve_summon_entry, resolve_summon_list
from tools.summon_templates import catalog

CORE = load_core()
COMPANIONS = CORE['companions']

MELEE_SIZE_MOD = dict(fine=8, diminutive=4, tiny=2, small=1, medium=0, large=-1,
                      huge=-2, gargantuan=-4, colossal=-8)
GRAPPLE_SIZE_MOD = dict(fine=-16, diminutive=-12, tiny=-8, small=-4, medium=0,
                        large=4, huge=8, gargantuan=12, colossal=16)
# Recorded exceptions: book-stated values that the strict formula does not
# reproduce, each verified against the source text of the same monster.
GRAPPLE_EXCEPTIONS = {
    # The book states +29 (BAB +12, Str 28, Huge); with Improved Grapple's +4
    # the strict formula yields 32 — the book value stands, SRD-verified.
    'bebilith': 29,
}
SAVE_EXCEPTIONS = {
    # The heartstone periapt gives a +2 resistance bonus on all saves; the
    # block's prose states it and the book includes it in the statistics.
    'night-hag': 2,
}
FRACTIONAL_HD = {'raven', 'toad'}  # ¼d8 corpus companions, one die for math


def feat_text(text):
    """Lowercased feats with the bonus-feat B suffixes stripped."""
    return text.lower().replace('b,', ',').replace('b ', ' ').replace(')b', ')')


def modifier(score):
    return None if score is None else (score - 10) // 2


def every_summon_option():
    """Every resolved option across the 18 summon lists, keyed by registry
    and creature id, with the entry name that reached it."""
    options = {}
    for roman in 'i ii iii iv v vi vii viii ix'.split():
        for family in ('summon-monster', 'summon-natures-ally'):
            out = resolve_summon_list(CORE, f'{family}-{roman}')
            for name, resolution in out['resolved'].items():
                for option in resolution['options']:
                    key = (option['registry'], option['creatureId'])
                    options.setdefault(key, name)
    return options


class SeaCatFootnoteEntryTest(unittest.TestCase):
    """The summon lists carry the sea cat with the aquatic-environment
    footnote digit (`Sea cat1`, `Celestial sea cat1`); the footnote
    marker must never leak into the creature lookup."""

    def test_the_footnoted_entries_resolve_to_the_sea_cat(self):
        plain = resolve_summon_entry(CORE, 'Sea cat1')
        self.assertEqual([(o['registry'], o['creatureId'], o['templateId'])
                          for o in plain['options']],
                         [('animalsById', 'sea-cat', None)])
        celestial = resolve_summon_entry(CORE, 'Celestial sea cat1')
        self.assertEqual(celestial['options'][0]['templateId'], 'celestial-creature')
        self.assertEqual(celestial['options'][0]['creatureId'], 'sea-cat')


class SummonListResolutionTest(unittest.TestCase):
    """All 18 lists resolve as far as the transcription goes; nothing is
    invented for the entries still awaiting blocks."""

    def test_every_list_resolves_and_the_frontier_is_closed(self):
        resolved, missing = 0, set()
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                out = resolve_summon_list(CORE, f'{family}-{roman}')
                resolved += len(out['resolved'])
                missing |= set(out['missing'])
        self.assertEqual(resolved, 208)
        self.assertEqual(missing, set())
        # The girallon transcription (ANIMALS.txt, 2026-12-05) closed the
        # frontier: the vermin resolve through VERMIN.txt, the animals
        # through ANIMALS.txt, and the unicorn entries through UNUSUAL
        # MOUNTS.txt.
        for name in ('Fiendish girallon', 'Girallon',
                     'Fiendish monstrous centipede, Large', 'Celestial giant bee',
                     'Celestial giant bombardier beetle', 'Fiendish giant praying mantis',
                     'Fiendish monstrous spider, Colossal'):
            self.assertNotIn(name, missing)
        for name in ('Vrock (demon)', 'Elemental, Small (any)', 'Mephit (any)',
                     'Invisible stalker', 'Thoqqua', 'Celestial dog',
                     'Roc', 'Monkey (animal)', 'Whale, baleen1', 'Whale, cachalot1 (animal)',
                     'Octopus1 (animal)', 'Grig [NG; with fiddle] (sprite)',
                     'Nixie (sprite)', 'Pixie* (sprite) [NG; with sleep arrows]',
                     'Satyr [CN; with pipes]'):
            self.assertNotIn(name, missing)

    def test_outsider_entries_reach_the_transcribed_blocks(self):
        outsider_entries = {name: creature_id
                            for (registry, creature_id), name in every_summon_option().items()
                            if registry == 'outsidersById'}
        self.assertGreaterEqual(len(outsider_entries), 30)
        self.assertEqual(outsider_entries.get('Vrock (demon)'), 'vrock')
        self.assertEqual(outsider_entries.get('Archon, hound'), 'hound-archon')
        self.assertEqual(outsider_entries.get('Devil, barbed'), 'barbed-devil')
        self.assertEqual(outsider_entries.get('Salamander, noble [NE]'), 'noble-salamander')
        self.assertEqual(outsider_entries.get('Xorn, elder'), 'elder-xorn')

    def test_no_templated_base_yet_carries_sr_dr_or_resistances(self):
        # The SRD's celestial/fiendish text adds "if the base creature already
        # has one or more of these special qualities, use the better value" —
        # recorded, not implemented: no current templated base carries SR, DR,
        # or energy resistance, so the overlay formula is exact today.
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                out = resolve_summon_list(CORE, f'{family}-{roman}')
                for name, resolution in out['resolved'].items():
                    for option in resolution['options']:
                        if option['templateId']:
                            base = option['applied']['baseCreature']
                            carries = (base.get('spellResistance')
                                       or base.get('damageReduction')
                                       or base.get('energyResistance'))
                            self.assertFalse(carries, name)


class SummonedCreatureArithmeticTest(unittest.TestCase):
    """Every transcribed block agrees with the arithmetic its own prose
    implies: Hit Dice and hit points, BAB by creature type, grapple,
    initiative, saves, and single-weapon attack bonuses."""

    @classmethod
    def setUpClass(cls):
        cls.records = []
        for (registry, creature_id), name in every_summon_option().items():
            if registry in ('summonCreaturesById', 'outsidersById'):
                record = COMPANIONS[registry][creature_id]
                if record not in cls.records:
                    cls.records.append(record)
        # Also the classic elementals beyond the list-frontier sizes resolve
        # through the (any) entries; every one of the 29 is exercised.
        for registry in ('summonCreaturesById', 'outsidersById'):
            for record in COMPANIONS[registry].values():
                if record not in cls.records:
                    cls.records.append(record)

    def derived(self, record):
        scores = record['abilityScores']
        feats = feat_text(record['featsText'])
        hd = record['hitDice']
        bab = hd if record['typeAfterTemplate'] == 'outsider' \
            else math.floor(3 * hd / 4)
        good = 2 + hd // 2
        poor = hd // 3
        if record['typeAfterTemplate'] == 'outsider':
            good_saves = {'fort', 'ref', 'will'}
        elif record['typeAfterTemplate'] == 'construct':
            good_saves = set()
        elif record.get('element') in ('earth', 'water'):
            good_saves = {'fort'}
        elif record.get('element') in ('air', 'fire'):
            good_saves = {'ref'}
        else:
            good_saves = set()
        con_mod = 0 if scores['con'] is None else modifier(scores['con'])
        save_bonus = dict(
            fort=(2 if 'great fortitude' in feats else 0)
            + SAVE_EXCEPTIONS.get(record['id'], 0),
            ref=(2 if 'lightning reflexes' in feats else 0)
            + SAVE_EXCEPTIONS.get(record['id'], 0),
            will=(2 if 'iron will' in feats else 0)
            + SAVE_EXCEPTIONS.get(record['id'], 0),
        )
        mods = dict(fort=con_mod, ref=modifier(scores['dex']),
                    will=modifier(scores['wis']))
        return dict(bab=bab, good=good, poor=poor, good_saves=good_saves,
                    save_bonus=save_bonus, mods=mods, feats=feats,
                    str_mod=modifier(scores['str']), dex_mod=modifier(scores['dex']))

    def expected_grapple(self, record, derived):
        if record['id'] in GRAPPLE_EXCEPTIONS:
            return GRAPPLE_EXCEPTIONS[record['id']]
        return derived['bab'] + derived['str_mod'] + GRAPPLE_SIZE_MOD[record['sizeId']] \
            + (4 if 'improved grapple' in derived['feats'] else 0)

    def expected_attack_bonus(self, record, attack, derived):
        finesse = 'weapon finesse' in derived['feats']
        best = max(derived['str_mod'],
                   derived['dex_mod'] if finesse else derived['str_mod'])
        name = attack['name'].rstrip('s')
        enhancement = 0
        match = re.match(r'\+(\d+) ', attack['name'])
        if match:
            enhancement = int(match.group(1))
        focus = f'weapon focus ({name})' in derived['feats']
        return derived['bab'] + best + MELEE_SIZE_MOD[record['sizeId']] \
            + enhancement + (1 if focus else 0)

    def test_every_record_agrees_with_its_own_arithmetic(self):
        checked = 0
        for record in self.records:
            derived = self.derived(record)
            where = f'{record["id"]} ({record["classification"]})'
            # Hit points from the dice text.
            sides = record['hitDieSize']
            bonus = int(record['hitDiceBonus'] or 0)
            expected_hp = math.floor(record['hitDice'] * (sides + 1) / 2) + bonus
            self.assertEqual(record['averageHitPoints'], expected_hp, where)
            # BAB follows the block's own creature type.
            self.assertEqual(record['baseAttackBonus'], derived['bab'], where)
            # Grapple: BAB + Strength + size, +4 Improved Grapple.
            self.assertEqual(record['grappleBonus'], self.expected_grapple(record, derived),
                             where)
            # Initiative: Dexterity, +4 Improved Initiative.
            expected_init = derived['dex_mod'] \
                + (4 if 'improved initiative' in derived['feats'] else 0)
            self.assertEqual(record['initiative'], expected_init, where)
            # Saves: good or poor progression + ability + feat bonuses.
            for key in ('fort', 'ref', 'will'):
                base = derived['good'] if key in derived['good_saves'] else derived['poor']
                expected = base + derived['mods'][key] + derived['save_bonus'][key]
                self.assertEqual(record[key], expected, f'{where} {key}')
            # Single-weapon melee bonuses (or/and routines stay verbatim).
            if ' and ' not in record['fullAttackText'] and ' or ' not in record['attackText'] \
                    and record['meleeAttack']:
                expected = self.expected_attack_bonus(record, record['meleeAttack'], derived)
                self.assertEqual(record['meleeAttack']['attackBonus'], expected,
                                 f'{where} {record["meleeAttack"]["name"]}')
            if ' and ' not in record['fullAttackText'] \
                    and ' or ' not in record['fullAttackText'] and record['fullAttack']:
                expected = self.expected_attack_bonus(record, record['fullAttack'], derived)
                self.assertEqual(record['fullAttack']['attackBonus'], expected,
                                 f'{where} {record["fullAttack"]["name"]}')
            checked += 1
        self.assertEqual(checked, 85)

    def test_the_recorded_exceptions_are_the_book_values(self):
        # Bebilith grapple is the book's +29, verified against the SRD text.
        record = COMPANIONS['outsidersById']['bebilith']
        self.assertEqual(record['grappleBonus'], 29)
        # The night hag's saves carry the heartstone's +2 resistance bonus.
        record = COMPANIONS['outsidersById']['night-hag']
        derived = self.derived(record)
        self.assertEqual(derived['save_bonus']['fort'], 2)
        self.assertEqual(record['fort'], derived['good'] + derived['mods']['fort'] + 2)
        self.assertEqual(record['ref'], derived['good'] + derived['mods']['ref'] + 2)
        self.assertEqual(record['will'], derived['good'] + derived['mods']['will'] + 2)

    def test_unparsed_attack_lines_are_all_flagged_routines(self):
        # Every attack line that is not a single-weapon melee attack is an
        # `or` alternative or `and`-joined routine, kept verbatim and flagged.
        for record in self.records:
            for text in (record['attackText'], record['fullAttackText']):
                if record['meleeAttack'] is record['fullAttack'] is None:
                    self.assertTrue(
                        ' or ' in record['attackText'] or ' and ' in record['attackText']
                        or 'melee touch' in record['attackText']
                        or 'ranged touch' in record['attackText'],
                        f'{record["id"]}: {text!r}')

    def test_the_construct_follows_the_three_quarters_bab_rule(self):
        # The retriever is the corpus's only construct: the SRD construct type
        # gives 3/4 Hit Dice BAB (+7 at 10 HD), which the block states.
        record = COMPANIONS['outsidersById']['retriever']
        self.assertEqual(record['hitDiceText'], '10d10+80 (135 hp)')
        self.assertEqual(record['baseAttackBonus'], 7)
        self.assertEqual(record['grappleBonus'], 25)


class TypedDefensesTest(unittest.TestCase):
    """The combat defenses typed out of the Special Qualities lines: spell
    resistance, damage reduction, energy resistance, immunities, and
    vulnerabilities — prose-verified per creature."""

    @classmethod
    def setUpClass(cls):
        cls.elementals = COMPANIONS['summonCreaturesById']
        cls.outsiders = COMPANIONS['outsidersById']

    def defenses_of(self, registry, creature_id):
        record = getattr(self, registry)[creature_id]
        return {key: value for key, value in record.items()
                if key in ('spellResistance', 'damageReduction', 'energyResistance',
                           'immunities', 'vulnerabilities')
                and value not in (None, {}, [])}

    def test_prose_verified_defenses(self):
        self.assertEqual(self.defenses_of('outsiders', 'achaierai'),
                         dict(spellResistance=19))
        self.assertEqual(self.defenses_of('outsiders', 'balor'),
                         dict(spellResistance=28,
                              damageReduction=dict(amount=15, damageType='cold iron and good', kind='supernatural'),
                              energyResistance=dict(acid=10, cold=10),
                              immunities=['electricity', 'fire', 'poison']))
        self.assertEqual(self.defenses_of('outsiders', 'vrock'),
                         dict(spellResistance=17,
                              damageReduction=dict(amount=10, damageType='good'),
                              energyResistance=dict(acid=10, cold=10, fire=10),
                              immunities=['electricity', 'poison']))
        self.assertEqual(self.defenses_of('outsiders', 'night-hag'),
                         dict(spellResistance=25,
                              damageReduction=dict(amount=10, damageType='cold iron and magic', kind='supernatural'),
                              immunities=['fire', 'cold', 'charm', 'sleep', 'fear']))
        self.assertEqual(self.defenses_of('outsiders', 'djinni'),
                         dict(immunities=['acid']))  # the SRD djinni has no SR
        self.assertEqual(self.defenses_of('outsiders', 'bebilith'),
                         dict(damageReduction=dict(amount=10, damageType='good')))
        self.assertEqual(self.defenses_of('outsiders', 'solar' if 'solar' in self.outsiders
                                          else 'angel-solar'),
                         dict(spellResistance=32,
                              damageReduction=dict(amount=15, damageType='epic and evil'),
                              energyResistance=dict(electricity=10, fire=10),
                              immunities=['acid', 'cold', 'petrification']))
        self.assertEqual(self.defenses_of('outsiders', 'retriever'), {})

    def test_elemental_defenses(self):
        self.assertEqual(self.defenses_of('elementals', 'fire-elemental-elder'),
                         dict(damageReduction=dict(amount=10, damageType='–', kind='extraordinary'),
                              immunities=['fire'], vulnerabilities=['cold']))
        self.assertEqual(self.defenses_of('elementals', 'earth-elemental-small'), {})
        self.assertEqual(self.defenses_of('elementals', 'crysmal'),
                         dict(damageReduction=dict(amount=5, damageType='bludgeoning', kind='extraordinary'),
                              energyResistance=dict(electricity=15),
                              immunities=['fire', 'cold']))
        self.assertEqual(self.defenses_of('elementals', 'thoqqua'),
                         dict(immunities=['fire'], vulnerabilities=['cold']))

    def test_every_defense_the_lines_state_is_typed(self):
        # Meta-check: re-deriving the defenses from each block's verbatim
        # Special Qualities line reproduces the record's typed values.
        from tools.statblock_fields import defenses
        for registry in ('summonCreaturesById', 'outsidersById'):
            for record in COMPANIONS[registry].values():
                line = next(candidate.split('\t', 1)[1] for candidate
                            in record['statBlockText'].splitlines()
                            if candidate.startswith('Special Qualities:'))
                self.assertEqual({key: value for key, value in record.items()
                                  if key in ('spellResistance', 'damageReduction',
                                             'energyResistance', 'immunities',
                                             'vulnerabilities')},
                                 defenses(line), record['id'])


class CelestialFiendishOverlayTest(unittest.TestCase):
    """Every templated entry applies the overlay with the same rules: spell
    resistance HD + 5 (maximum 25), smite damage equal to Hit Dice, the
    forced alignment axis, and the banded resistances."""

    def test_every_templated_entry_follows_the_template_rules(self):
        checked = 0
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                out = resolve_summon_list(CORE, f'{family}-{roman}')
                for name, resolution in out['resolved'].items():
                    for option in resolution['options']:
                        if not option['templateId']:
                            continue
                        applied = option['applied']['applied']
                        record = option['record']
                        hit_dice = re.match(r'([¼½¾]?)(\d*)d(\d+)', record['hitDiceText'])
                        hd = max(int(hit_dice.group(2) or 0), 1)
                        self.assertEqual(applied['spellResistance'],
                                         min(hd + 5, 25), name)
                        self.assertEqual(applied['smite']['damage'],
                                         min(hd, 20), name)
                        self.assertIn(applied['alignment'].split()[-1],
                                      ('good', 'evil'), name)
                        self.assertIn('neutral', applied['alignment'], name)
                        classification = (record.get('classification')
                                          or option['applied']['baseCreature'].get('classification')
                                          or '')
                        if re.search(r'\b(animal|vermin)\b', classification.lower()):
                            self.assertEqual(applied['typeAfterTemplate'],
                                             'magical-beast', name)
                        if hd >= 12:
                            self.assertEqual(applied['damageReduction'],
                                             dict(amount=10, bypassAnyOf=[['magic']]), name)
                        elif hd >= 4:
                            self.assertEqual(applied['damageReduction'],
                                             dict(amount=5, bypassAnyOf=[['magic']]), name)
                        else:
                            self.assertNotIn('damageReduction', applied, name)
                        self.assertEqual(applied['intelligenceFloor'],
                                         max(3, record['abilityScores']['int'] or 0), name)
                        checked += 1
        self.assertGreaterEqual(checked, 60)

    def test_the_fractional_hit_dice_companions_are_flagged(self):
        resolution = None
        for roman in 'i ii iii iv v vi vii viii ix'.split():
            for family in ('summon-monster', 'summon-natures-ally'):
                out = resolve_summon_list(CORE, f'{family}-{roman}')
                if 'Fiendish raven' in out['resolved']:
                    resolution = out['resolved']['Fiendish raven']
        self.assertIsNotNone(resolution)
        applied = resolution['options'][0]['applied']['applied']
        self.assertTrue(applied['fractionalHitDice'])
        self.assertEqual(applied['spellResistance'], 6)


class ResistanceBandCanonTest(unittest.TestCase):
    """The fiendish bands mirror the MM celestial table (5/5/10/10). An
    earlier pass typed 5/10/15/20; the canon text in monsterFamiliesById
    (creating-a-fiendish-creature, MONSTER MANUAL DEF.txt:941) wins."""

    def test_fiendish_resistance_bands_match_the_template_text(self):
        record = catalog()['fiendish-creature']
        self.assertEqual([band['resistance'] for band in record['resistanceBands']],
                         [5, 5, 10, 10])
        self.assertEqual([band['resistance'] for band in catalog()['celestial-creature']
                          ['resistanceBands']], [5, 5, 10, 10])
        drs = [band['damageReduction'] for band in record['resistanceBands']]
        self.assertIsNone(drs[0])
        self.assertEqual([d['amount'] for d in drs[1:]], [5, 5, 10])
