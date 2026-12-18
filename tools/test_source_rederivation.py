"""Source re-derivation drift guards for the records the fidelity suite does not yet cover.

Each test re-parses the canon TXT independently of `organize_core` (the same pattern
`test_magic_item_fidelity.py` uses for magic-item prices) and diffs the result against the
stored records, so parser regressions, canon edits, and carried-over data drift surface on
every run. 2026-12-04 source-rederivation audit: all four sweeps verified the stored records
faithful; these tests pin that result.
"""
import json
import re
import unittest

from tools.core_cache import load_core
from tools.organize_core import PATH
from tools.organize_core import canon_path

CORE = load_core()


def source_lines(name):
    return canon_path(name).read_text(encoding='utf-8').splitlines()


def norm(text):
    return ' '.join(text.replace('\'', "'").replace('–', '-').replace('—', '-').split())


LEVEL_CELL = re.compile(r'^(\d+)(?:st|nd|rd|th)\t')
SLOT_CELL = re.compile(r'^(—|-|(\d+))(?:\+(\d+))?$')


class ClassProgressionLadderRederivationTest(unittest.TestCase):
    """Every class's ladder re-parsed from its own TXT table, epic bonuses included."""

    @staticmethod
    def parse_table(rows, start):
        headers = [h.strip() for h in rows[start + 1].split('\t')]
        data, subheader, started = [], None, False
        for line in rows[start + 2:]:
            if not LEVEL_CELL.match(line):
                if started:
                    break
                subheader = line  # sub-header rows (spell-level columns) precede the data
                continue
            started = True
            data.append(line.split('\t'))
        return headers, data, subheader

    @staticmethod
    def spell_columns(headers, subheader):
        """Column indexes and spell levels of a 'Spells per Day' column group."""
        if subheader is None or not any(h.startswith('Spells per Day') for h in headers):
            return []
        start = next(i for i, h in enumerate(headers) if h.startswith('Spells per Day'))
        columns = []
        for index, label in enumerate(subheader.split('\t')[start:], start):
            match = re.fullmatch(r'(\d+)(?:st|nd|rd|th)?', label.strip())
            if match:
                columns.append((index, int(match.group(1))))
        return columns

    @staticmethod
    def find_table(rows, candidates):
        low = [r.casefold() for r in rows]
        for candidate in candidates:
            needle = f'table: {candidate}'.casefold()
            if needle in low:
                return low.index(needle)
        return None

    def rederive_epic_bonuses(self):
        rows = source_lines('EPIC SAVE AND ATTACK BONUSES.txt')
        start = next(i for i, r in enumerate(rows) if r.startswith('Table: Epic Save'))
        headers, data, _ = self.parse_table(rows, start - 1)
        result = {}
        for cells in data:
            level = int(re.match(r'(\d+)', cells[0]).group(1))
            result[level] = (int(cells[1].lstrip('+')), int(cells[2].lstrip('+')))
        return result

    def test_every_class_ladder_matches_its_txt_table(self):
        epic_bonuses = self.rederive_epic_bonuses()
        checked_rows = 0
        checked_grids = 0
        for record in CORE['progression']['classes']:
            rows = source_lines(record['file'])
            name = record['name']
            if record.get('type') == 'epic':
                stem = name.replace('Epic ', '', 1)
                candidates = [f'the epic {stem}', f'epic {stem}']
            else:
                candidates = [f'the {name}', f'{name}']
            start = self.find_table(rows, candidates)
            self.assertIsNotNone(start, f"{record['id']}: no class table in {record['file']}")
            headers, data, subheader = self.parse_table(rows, start)
            col = {h: i for i, h in enumerate(headers)}
            level_col = 0  # every class table opens with a level column
            self.assertEqual(len(data), len(record['progression']),
                             f"{record['id']}: {len(record['progression'])} stored rows, {len(data)} in TXT")
            spell_cols = self.spell_columns(headers, subheader)
            typed_grids = any('spellsPerDay' in row for row in record['progression'])
            self.assertEqual(bool(spell_cols), typed_grids, f"{record['id']}: spell grid presence")
            if spell_cols:
                low = record['spellcasting']['minSpellLevel']
                self.assertEqual([level for _, level in spell_cols],
                                 list(range(low, low + len(spell_cols))), record['id'])
                checked_grids += 1
            for cells, stored in zip(data, record['progression']):
                level = int(re.match(r'(\d+)', cells[level_col]).group(1))
                label = f"{record['id']} level {level}"
                self.assertEqual(level, stored['level'], label)
                checked_rows += 1
                if record.get('type') == 'epic':
                    save, attack = epic_bonuses[level]
                    self.assertEqual((stored.get('epicSaveBonus'), stored.get('epicAttackBonus')),
                                     (save, attack), label)
                else:
                    bab = [int(x) for x in cells[col['Base Attack Bonus']].strip().lstrip('+').split('/')]
                    self.assertEqual(stored['bab'], bab[0], label)
                    self.assertEqual(stored.get('attacks'), bab, label)
                    for txt_col, key in (('Fort Save', 'fort'), ('Ref Save', 'ref'), ('Will Save', 'will')):
                        self.assertEqual(stored[key], int(cells[col[txt_col]].strip().lstrip('+')), label)
                got = norm(', '.join(s['text'] for s in stored.get('special') or ()))
                want = norm(cells[col['Special']].strip()) if 'Special' in col else ''
                self.assertEqual(got, '' if want in ('-',) else want, label)
                if spell_cols:
                    want_slots, want_domain = [], []
                    for index, level in spell_cols:
                        cell = cells[index].strip() if index < len(cells) else ''
                        match = SLOT_CELL.fullmatch(cell)
                        self.assertIsNotNone(match, f'{label}: slot cell {cell!r} at level {level}')
                        # '—' is an unavailable slot level; 'N+M' adds M domain
                        # slots alongside N regular slots (the cleric column).
                        want_slots.append(None if match.group(1) in ('—', '-') else int(match.group(1)))
                        want_domain.append(int(match.group(3) or 0))
                    self.assertEqual(stored['spellsPerDay'], want_slots, f'{label} spells per day')
                    if any(want_domain):
                        self.assertIn('domainSpellsPerDay', stored, label)
                    if 'domainSpellsPerDay' in stored:
                        self.assertEqual(stored['domainSpellsPerDay'], want_domain, f'{label} domain slots')
                else:
                    self.assertNotIn('spellsPerDay', stored, label)
            hit_line = next(line for line in rows if line.lower().startswith('hit die:'))
            self.assertEqual(record['hitDie'], int(re.search(r'd(\d+)', hit_line).group(1)), record['id'])
            skill_line = next(line for line in rows if line.lower().startswith('skill points at each'))
            want_points = int(re.match(r'Skill Points at Each (?:Additional )?Level: (\d+)', skill_line).group(1))
            self.assertEqual(record['skillPoints']['base'], want_points, record['id'])
            # MULTICLASS CHARACTERS.txt grounds the fourfold first-level grant on
            # "characters who begin their careers in that class": base classes and
            # the NPC classes NPCs begin in qualify; prestige and epic classes
            # never start a career, so they carry no multiplier.
            want_multiplier = 4 if record.get('type') in ('base', 'npc') else None
            self.assertEqual(record['skillPoints'].get('firstLevelMultiplier'), want_multiplier, record['id'])
        self.assertGreaterEqual(checked_rows, 575)  # 31 non-epic ladders + 11 epic ladders
        self.assertEqual(checked_grids, 11)  # every spells-per-day grid frozen (DRIFT-AUDIT D5)


class DiseaseAndPoisonTableRederivationTest(unittest.TestCase):
    """The SPECIAL ABILITIES.txt disease and poison tables re-derived."""

    @staticmethod
    def table_after(header):
        rows = source_lines('SPECIAL ABILITIES.txt')
        start = next(i for i, r in enumerate(rows) if r.startswith(header))
        data = []
        for line in rows[start + 2:]:  # skip the column-header row
            if not line.strip():
                break
            data.append(line.split('\t'))
        return data

    def test_diseases_match_the_table_and_the_types_prose(self):
        rows = source_lines('SPECIAL ABILITIES.txt')
        table_start = next(i for i, r in enumerate(rows) if r.startswith('Table: Diseases'))
        footnotes = {}
        for line in rows[table_start:]:
            m = re.match(r'^(\d)\. (.*)', line)
            if m:
                footnotes[int(m.group(1))] = norm(m.group(2))
            elif footnotes and not line.strip():
                break
        prose = {}
        for line in rows[:table_start]:
            m = re.match(r'^([A-Z][A-Za-z ]+): (.*)', line)
            if m and m.group(1) not in ('Disease', 'Types of Diseases'):
                prose[norm(m.group(1)).casefold()] = norm(m.group(2))
        by_name = {norm(d['name']).casefold(): d for d in CORE['effects']['diseases']}
        checked = 0
        for cells in self.table_after('Table: Diseases'):
            name, nature, infection, dc, incubation, damage, note = (cells + [''] * 7)[:7]
            disease = by_name.get(norm(name).casefold())
            self.assertIsNotNone(disease, name)
            checked += 1
            self.assertEqual(disease['nature'], nature, name)
            self.assertEqual(disease['infection'], infection, name)
            self.assertEqual(disease['dc'], int(dc), name)
            self.assertEqual(norm(disease['incubation']['raw']), norm(incubation), name)
            self.assertEqual(norm(disease['damage']['raw']), norm(damage), name)
            want_note = int(note) if note.strip() not in ('', '-', '—') else None
            self.assertEqual(disease.get('noteNumber'), want_note, name)
            if want_note is not None:
                self.assertEqual(norm(disease.get('note') or ''), footnotes[want_note], name)
            description = norm(disease.get('description') or '')
            if description:
                self.assertIn(description, prose.get(norm(name).casefold(), '\x00'), name)
        self.assertEqual(checked, 10)

    def test_poisons_match_the_table(self):
        by_name = {norm(p['name']).casefold(): p for p in CORE['effects']['poisons']}
        checked = 0
        for cells in self.table_after('Table: Poisons'):
            name, delivery, dc, initial, secondary, price, create = (cells + [''] * 7)[:7]
            if name.startswith('*'):
                continue  # the ability-drain footnote line
            poison = by_name.get(norm(name).casefold())
            self.assertIsNotNone(poison, name)
            checked += 1
            self.assertEqual(set(poison['delivery']), {norm(x) for x in delivery.split('/')}, name)
            self.assertEqual(poison['dcToResist'], int(dc), name)
            self.assertEqual(norm(poison['initialDamage']['raw']), norm(initial), name)
            self.assertEqual(norm(poison['secondaryDamage']['raw']), norm(secondary), name)
            self.assertEqual(poison['priceGp'], int(price.replace(',', '').replace(' gp', '')), name)
            self.assertEqual(poison['dcToCreate'], int(create), name)
        self.assertEqual(checked, 34)


class SpellListMembershipRederivationTest(unittest.TestCase):
    """List membership, class spell levels, and domain levels re-derived from SPELLBOOK.txt."""

    @classmethod
    def setUpClass(cls):
        text = '\n'.join(source_lines('SPELLBOOK.txt'))
        pattern = re.compile(r'^([^\n]+)\n\s*Short Description:[ \t]*(.*?)\nLong Description:[ \t]*\n?(.*?)(?=\nClass:)',
                             re.M | re.S)
        starts = [(m.start(1), m.end(), norm(m.group(1)).casefold()) for m in pattern.finditer(text)]
        cls.blocks = {}
        for i, (name_start, class_start, key) in enumerate(starts):
            block_end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
            cls.blocks[key] = [line for line in text[class_start:block_end].splitlines()
                               if line.startswith(('Class Spell Level: ', 'Domain: '))]
        cls.list_ids = {l['id'] for l in CORE['magic']['spellLists']}
        cls.domain_by_name = {norm(d['name']): d for d in CORE['magic']['domains']}

    def list_id_for(self, name):
        candidates = {'Sorcerer/Wizard': 'sorcerer-wizard'}
        list_id = candidates.get(name, name.casefold().replace(' ', '-'))
        self.assertIn(list_id, self.list_ids, f'unknown list name {name!r}')
        return list_id

    def test_all_spells_match_their_class_and_domain_lines(self):
        self.assertEqual(len(self.blocks), len(CORE['magic']['spells']))
        for spell in CORE['magic']['spells']:
            tags = self.blocks[norm(spell['name']).casefold()]
            want_levels = [entry.strip() for tag in tags if tag.startswith('Class Spell Level: ')
                           and tag != 'Class Spell Level: —'
                           for entry in tag[len('Class Spell Level: '):].split(',')]
            self.assertEqual(spell['classSpellLevels'], want_levels, spell['id'])
            want_lists = []
            for tag in want_levels:
                m = re.match(r'^(.*) (\d+)$', tag)
                want_lists.append({'listId': self.list_id_for(m.group(1)), 'level': int(m.group(2))})
            self.assertEqual(spell['lists'], want_lists, spell['id'])
            want_domains = []
            for tag in tags:
                if not tag.startswith('Domain: ') or tag == 'Domain: —':
                    continue
                for part in tag[len('Domain: '):].split(', '):
                    m = re.match(r'^(.*) (\d+)$', part.strip())
                    domain = self.domain_by_name.get(m.group(1))
                    self.assertIsNotNone(domain, f"{spell['id']}: unknown domain {m.group(1)!r}")
                    want_domains.append({'domainId': domain['id'], 'domain': domain['name'],
                                         'level': int(m.group(2))})
            self.assertEqual(spell.get('domains') or [], want_domains, spell['id'])


class SkillHeadingRederivationTest(unittest.TestCase):
    """Key ability, trained-only, and armor-check flags re-derived from the headings."""

    def test_every_skill_matches_its_heading_flags(self):
        headings = {}
        for line in source_lines('SKILLS.txt'):
            m = re.match(r'^([A-Z][A-Z /]+) \(([^)]+)\)\s*$', line)
            if not m:
                continue
            parts = [p.strip() for p in m.group(2).split(';')]
            headings[m.group(1).strip().title().casefold()] = dict(
                keyAbility=None if parts[0].casefold() == 'none' else parts[0].title(),
                trainedOnly='TRAINED ONLY' in parts,
                armorCheckPenalty='ARMOR CHECK PENALTY' in parts,
                heading=m.group(0).rstrip())
        self.assertEqual(len(headings), len(CORE['skills']['skills']))
        for skill in CORE['skills']['skills']:
            want = headings[skill['name'].casefold()]
            self.assertEqual(skill['keyAbility'], want['keyAbility'], skill['id'])
            self.assertEqual(bool(skill['trainedOnly']), want['trainedOnly'], skill['id'])
            self.assertEqual(bool(skill['armorCheckPenalty']), want['armorCheckPenalty'], skill['id'])
            if skill.get('heading'):
                self.assertEqual(skill['heading'].rstrip(), want['heading'], skill['id'])


class SharedRulesAnchorTest(unittest.TestCase):
    """51 shared-rule anchors resolve, and the typed bonus-spell table matches RULES.txt."""

    def test_anchors_resolve_and_bonus_spell_table_matches(self):
        problems = []
        for rule in CORE['mechanics']['rules']:
            src = rule.get('source') or {}
            if src.get('files'):
                body = '\n'.join(source_lines(src['files'][0]))
                if f'Table: {src["table"].removeprefix("Table: ")}' not in body:
                    problems.append(f"{rule['id']}: cited table heading absent")
                continue
            if not src.get('file'):
                problems.append(f"{rule['id']}: no source anchor")
                continue
            body = source_lines(src['file'])
            if src.get('line') is not None and not 1 <= src['line'] <= len(body):
                problems.append(f"{rule['id']}: {src['file']}:{src['line']} out of range")
            heading = src.get('heading') or src.get('headingOrLead')
            if heading and not any(heading.casefold() in line.casefold() for line in body):
                problems.append(f"{rule['id']}: heading {heading!r} absent from {src['file']}")
        self.assertEqual(problems, [])
        rule = next(r for r in CORE['mechanics']['rules'] if r['id'] == 'ability-modifiers-and-bonus-spells')
        rows = source_lines('RULES.txt')
        start = next(i for i, l in enumerate(rows) if l.startswith('Table: Ability Modifiers'))
        want, started = [], False
        for line in rows[start + 1:]:
            if not re.match(r'^\d', line):
                if started:
                    break
                continue  # skip the sub-header and column-header rows
            started = True
            cells = [c.strip().replace('\'', "'") for c in line.split('\t')]
            bonus = [int(c) if c.isdigit() else None for c in cells[2:12]]
            bonus += [None] * (10 - len(bonus))
            want.append(dict(score=cells[0], modifier=int(cells[1].replace('\u2013', '-')), bonus=bonus,
                             canCast=not any("can't cast" in c.casefold() for c in cells[2:])))
        self.assertEqual(len(rule['table']['rows']), len(want))
        for row, expected in zip(rule['table']['rows'], want):
            self.assertEqual((row['score'], row['modifier'], row['bonusSpells'], row.get('canCast')),
                             (expected['score'], expected['modifier'], expected['bonus'], expected['canCast']))


if __name__ == '__main__':
    unittest.main()


class DispelAlignmentTranscriptionFixTest(unittest.TestCase):
    """2026-12-04 transcription fix: the three sibling dispels repeated the
    dispel-evil wording in their long descriptions and targets; the canon now
    names each spell's own opposed alignment, and the override scaffolding is
    gone."""

    def setUp(self):
        self.spells = {s['name']: s for s in load_core()['magic']['spells']}

    def test_long_descriptions_name_their_own_opposed_alignment(self):
        article = {'chaotic': 'a', 'evil': 'an', 'good': 'a', 'lawful': 'a'}
        opposed = {'Dispel Chaos': 'chaotic', 'Dispel Evil': 'evil',
                   'Dispel Good': 'good', 'Dispel Law': 'lawful'}
        for name, tag in opposed.items():
            desc = self.spells[name]['longDescription'].replace('\'', "'")
            self.assertIn(f'attacks by {tag} creatures', desc, name)
            self.assertIn(f'attack against {article[tag]} {tag} creature from another plane',
                          desc, name)
            self.assertIn(f'cast by {article[tag]} {tag} creature or any one {tag} spell',
                          desc, name)
            self.assertIn(f"can't be dispelled by dispel {name.split()[-1].lower()}", desc, name)
            if name != 'Dispel Evil':
                self.assertNotIn('evil creatures', desc, name)
            self.assertNotIn('Except that you are surrounded by', desc, name)

    def test_targets_and_short_descriptions_carry_the_alignment(self):
        opposed = {'Dispel Chaos': 'chaotic', 'Dispel Evil': 'evil',
                   'Dispel Good': 'good', 'Dispel Law': 'lawful'}
        for name, tag in opposed.items():
            record = self.spells[name]
            self.assertIn(f'a touched {tag} creature', record['target']['raw'], name)
            self.assertIn(f'or {tag} spell on a touched creature', record['target']['raw'], name)
            self.assertIn(f'attacks by {tag} creatures', record['shortDescription'], name)


METAMAGIC_OPERATIONS = {
    'empower-spell': 'empower',
    'enlarge-spell': 'double-range',
    'extend-spell': 'double-duration',
    'heighten-spell': 'raise-effective-level',
    'improved-metamagic': 'reduce-fixed-slot-increase',
    'maximize-spell': 'maximize',
    'quicken-spell': 'quicken',
    'silent-spell': 'remove-verbal',
    'still-spell': 'remove-somatic',
    'widen-spell': 'double-area',
}


class MetamagicSlotIncreaseRederivationTest(unittest.TestCase):
    """Metamagic slot costs re-parsed from each feat's benefit prose (DRIFT-AUDIT D6).

    The anchors land on the feat title lines; the cost sentence follows within the
    feat's block, which ends at the next all-caps title.
    """

    WORD_LEVELS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5}
    PHRASE = re.compile(r'uses up a spell slot (\w+) levels? higher')
    LOWER_PHRASE = re.compile(r'spell slot you must use to cast a metamagic spell is one level lower')
    TITLE = re.compile(r"^[A-Z][A-Z' ,\-\[\]]*$")

    @classmethod
    def benefit_text(cls, source):
        lines = source_lines(source['file'])
        start = source['line'] - 1
        end = start + 1
        while end < len(lines) and end - start <= 10:
            if cls.TITLE.match(lines[end]):
                break
            end += 1
        return ' '.join(lines[start:end])

    def test_slot_increases_match_feat_prose(self):
        records = CORE['magic']['metamagicByFeatId']
        self.assertEqual(set(records), set(METAMAGIC_OPERATIONS))
        for feat, record in records.items():
            text = self.benefit_text(record['source'])
            match = self.PHRASE.search(text)
            if 'slotIncrease' not in record:
                # Improved Metamagic lowers other feats' increases instead.
                self.assertIsNone(match, feat)
                self.assertTrue(self.LOWER_PHRASE.search(text), feat)
            elif record['slotIncrease'] is None:
                # Heighten Spell prices by the level it raises the spell to.
                self.assertIsNone(match, feat)
            else:
                self.assertIsNotNone(match, feat)
                self.assertEqual(record['slotIncrease'], self.WORD_LEVELS[match.group(1)], feat)
            self.assertEqual(record['operation'], METAMAGIC_OPERATIONS[feat], feat)


class EpicSlotCapRederivationTest(unittest.TestCase):
    """Base-slot caps re-parsed from each epic class's Spells line (DRIFT-AUDIT D6)."""

    CAP_PHRASE = re.compile(r'does not increase after (\d+)(?:st|nd|rd|th) level')

    def test_epic_base_slot_caps_match_their_source_lines(self):
        caps = CORE['magic']['dailySlotRules']['epicBaseSlotCapsByClassId']
        self.assertEqual(len(caps), 7)
        for class_id, record in caps.items():
            line = source_lines(record['source']['file'])[record['source']['line'] - 1]
            match = self.CAP_PHRASE.search(line)
            self.assertIsNotNone(match, class_id)
            self.assertEqual(record['level'], int(match.group(1)), class_id)


class SpellRecoveryProfileRederivationTest(unittest.TestCase):
    """Spell recovery profiles re-parsed from the TIMING.txt table (DRIFT-AUDIT D6)."""

    PROFILE_ROW_CLASSES = ('wizard', 'bard', 'sorcerer', 'cleric', 'druid', 'paladin', 'ranger')
    # The prose profiles: assassins take the bard's row (TIMING.txt line 25);
    # magewrights prepare as wizards (NPC MAGEWRIGHT.txt); adepts and blackguards
    # are divine casters on the cleric row (TIMING.txt line 25 pins divine
    # preparation to no fixed time; the class files anchor the records).
    PROFILE_ALIASES = {'assassin': 'bard', 'magewright': 'wizard', 'adept': 'cleric', 'blackguard': 'cleric'}

    def test_profiles_match_the_timing_table(self):
        records = CORE['magic']['spellRecoveryByClassId']
        rows = source_lines('TIMING.txt')
        header = next(i for i, line in enumerate(rows) if line.startswith('Class\tRequired Rest Hours'))
        table = {}
        for line in rows[header + 1:]:
            cells = line.split('\t')
            if len(cells) != 4 or not cells[0]:
                break
            table[cells[0]] = (int(cells[1]), int(cells[2]), cells[3] == 'yes')
        self.assertEqual(set(table), set(self.PROFILE_ROW_CLASSES))
        for class_id, expected in table.items():
            record = records[class_id]
            self.assertEqual((record['restHours'], record['preparationMinutes'], record['scheduledDailyTime']),
                             expected, class_id)
        self.assertEqual(len(records), len(self.PROFILE_ROW_CLASSES) + len(self.PROFILE_ALIASES))
        for alias, home in self.PROFILE_ALIASES.items():
            record, profile = records[alias], records[home]
            self.assertEqual((record['restHours'], record['preparationMinutes'], record['scheduledDailyTime']),
                             (profile['restHours'], profile['preparationMinutes'], profile['scheduledDailyTime']),
                             alias)
        # The recent-use window is one shared constant, spelled out on TIMING.txt.
        window_line = next(line for line in rows if 'preceding' in line and 'hours' in line)
        window = int(re.search(r'preceding (\d+) hours', window_line).group(1))
        for class_id, record in records.items():
            self.assertEqual(record['recentUseHours'], window, class_id)


class SizeCategoryRederivationTest(unittest.TestCase):
    """Every size category re-parsed from its anchored RULES.txt row (DRIFT-AUDIT D4)."""

    @staticmethod
    def signed(cell):
        text = cell.strip()
        for dash in ('\u2212', '\u2013', '\u2014'):
            text = text.replace(dash, '-')
        return int(text.lstrip('+'))

    def test_size_categories_match_the_rules_table(self):
        rows = source_lines('RULES.txt')
        sizes = CORE['mechanics']['sizeCategoriesById']
        self.assertEqual(len(sizes), 9)
        for order, (size_id, record) in enumerate(sorted(sizes.items(), key=lambda pair: pair[1]['order'])):
            cells = rows[record['source']['line'] - 1].split('\t')
            label = f"{size_id} (RULES.txt line {record['source']['line']})"
            self.assertEqual(cells[0].strip().casefold(), size_id, label)
            self.assertEqual(record['order'], order, label)
            self.assertEqual(record['acAndAttack'], self.signed(cells[1]), label)
            self.assertEqual(record['grapple'], self.signed(cells[2]), label)
            self.assertEqual(record['hide'], self.signed(cells[3]), label)
            self.assertEqual(record['spaceFt'], float(cells[4].strip().removesuffix(' ft.')), label)
            self.assertEqual(record['reachFt'], float(cells[5].strip().removesuffix(' ft.')), label)
            self.assertEqual(record['carryMultipliers']['biped'], cells[6].strip().lstrip('x'), label)
            self.assertEqual(record['carryMultipliers']['quadruped'], cells[7].strip().lstrip('x'), label)


class VitalStatisticsRederivationTest(unittest.TestCase):
    """Race vital statistics re-parsed from their VITAL STATISTICS.txt rows (DRIFT-AUDIT D6)."""

    STEP = re.compile(r'At (\w+ age), [\u2212\u2013-]?(\d+) to Str.*\+(\d+) to Int')
    HEIGHT = re.compile(r"^([\w-]+), (male|female)\t(\d+)' (\d+)\"\t\+(\d+d\d+)\t([\d,]+) lb\.\tx \(?([\w.]+)\)? lb\.")

    @staticmethod
    def vital_statistics():
        for group in CORE.values():
            if isinstance(group, dict) and 'vitalStatisticsByRaceId' in group:
                return group['vitalStatisticsByRaceId']
        raise AssertionError('no vitalStatisticsByRaceId in core')

    @staticmethod
    def row(record):
        return source_lines(record['source']['file'])[record['source']['line'] - 1].split('\t')

    @staticmethod
    def race_id(label):
        return label.strip().lower().replace(', ', ':').replace(' ', '-')

    def test_starting_ages_match_their_rows(self):
        tables = self.vital_statistics()
        self.assertEqual(len(tables['startingAgesByRaceId']), 7)
        for race_id, record in tables['startingAgesByRaceId'].items():
            cells = self.row(record)
            self.assertEqual(self.race_id(cells[0]), race_id)
            self.assertEqual(record['adulthoodYears'], int(cells[1].strip().removesuffix(' years')), race_id)
            self.assertEqual(record['columnDiceByColumn'], [cell.strip() for cell in cells[2:5]], race_id)
        # The column groups name the classes each age column serves.
        header = source_lines('VITAL STATISTICS.txt')[10].split('\t')
        self.assertEqual(tables['classColumns'],
                         [[name.strip().lower() for name in header[3 + i].split(', ')] for i in range(3)])

    def test_aging_tables_and_steps_match_their_rows(self):
        tables = self.vital_statistics()
        self.assertEqual(len(tables['agingByRaceId']), 7)
        for race_id, record in tables['agingByRaceId'].items():
            cells = self.row(record)
            self.assertEqual(record['middleAgeYears'], int(cells[1].strip().removesuffix(' years')), race_id)
            self.assertEqual(record['oldYears'], int(cells[2].strip().removesuffix(' years')), race_id)
            self.assertEqual(record['venerableYears'], int(cells[3].strip().removesuffix(' years')), race_id)
            self.assertEqual(record['maximumAgeDice'], cells[4].strip(), race_id)
        for record in tables['agingSteps']:
            line = source_lines(record['source']['file'])[record['source']['line'] - 1]
            match = self.STEP.search(line)
            self.assertIsNotNone(match, record['stage'])
            self.assertEqual(match.group(1), record['stage'], record['stage'])
            self.assertEqual((int(match.group(2)), int(match.group(3))),
                             (record['physicalPenalty'], record['mentalBonus']), record['stage'])

    def test_height_and_weight_rows_match(self):
        tables = self.vital_statistics()
        self.assertEqual(len(tables['heightAndWeightById']), 14)
        for key, record in tables['heightAndWeightById'].items():
            line = source_lines(record['source']['file'])[record['source']['line'] - 1]
            match = self.HEIGHT.match(line)
            self.assertIsNotNone(match, key)
            self.assertEqual(f'{match.group(1).lower()}:{match.group(2)}', key)
            self.assertEqual(record['baseHeightInches'], int(match.group(3)) * 12 + int(match.group(4)), key)
            self.assertEqual(record['heightDice'], match.group(5), key)
            self.assertEqual(record['baseWeightLb'], float(match.group(6).replace(',', '')), key)
            # Small races scale weight by a flat 1 lb. (typed as the '0' marker).
            scaled = match.group(7) if '(' in line.split('\t')[4] else '0'
            self.assertEqual(record['weightMultiplier'], scaled, key)


class SynergyBonusRederivationTest(unittest.TestCase):
    """Synergy ranks and bonuses parsed from each record's own canon text (DRIFT-AUDIT D6).

    The `text` field is the retained SKILLS.txt sentence `source_audit` compares to
    the canon root, so parsing it re-derives from canon by proxy.
    """

    RANKS = re.compile(r'(?:If you have|With) (\d+)(?: or more)? ranks?')
    BONUS = re.compile(r'\+(\d+) bonus')

    def test_synergy_numbers_match_their_text(self):
        synergies = CORE['skills']['synergies']
        self.assertEqual(len(synergies), 29)
        for record in synergies:
            ranks = self.RANKS.search(record['text'])
            bonus = self.BONUS.search(record['text'])
            self.assertIsNotNone(ranks, record['id'])
            self.assertIsNotNone(bonus, record['id'])
            self.assertEqual(record['minRanks'], int(ranks.group(1)), record['id'])
            self.assertEqual(record['bonus'], int(bonus.group(1)), record['id'])


class HandleAnimalTrainingRederivationTest(unittest.TestCase):
    """Trick and purpose costs re-parsed from their SKILLS.txt blocks (DRIFT-AUDIT D6)."""

    TRICK_LINE = re.compile(r'^([\w ]+?) \(DC (\d+)\)')
    TAKES_WEEKS = re.compile(r'takes (\w+) weeks')
    KNOWS_TRICKS = re.compile(r'knows the tricks ([^.]+)\.')
    WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}
    # 'attack-all' is a typed generalization of the Attack trick, not its own prose.
    SYNTHETIC_TRICKS = {'attack-all': {'dc': 20, 'weeks': 1, 'slots': 2, 'replaces': 'attack'}}

    def test_trick_costs_match_their_prose(self):
        training = CORE['skills']['animalTraining']
        self.assertEqual(training['skillId'], 'handle-animal')
        tricks = training['tricksById']
        self.assertEqual(len(tricks), 13)
        for trick_id, record in tricks.items():
            if trick_id in self.SYNTHETIC_TRICKS:
                self.assertEqual({key: record[key] for key in self.SYNTHETIC_TRICKS[trick_id]},
                                 self.SYNTHETIC_TRICKS[trick_id], trick_id)
                self.assertEqual(record['source'], tricks[record['replaces']]['source'], trick_id)
                continue
            line = source_lines(record['source']['file'])[record['source']['line'] - 1]
            match = self.TRICK_LINE.match(line)
            self.assertIsNotNone(match, trick_id)
            self.assertEqual(match.group(1).lower().replace(' ', '-'), trick_id, trick_id)
            self.assertEqual(int(match.group(2)), record['dc'], trick_id)
            # One week of work per trick ("Teach an Animal a Trick", SKILLS.txt).
            self.assertEqual((record['weeks'], record['slots']), (1, 1), trick_id)

    def test_purpose_costs_match_their_prose(self):
        purposes = CORE['skills']['animalTraining']['purposesById']
        self.assertEqual(len(purposes), 7)
        for purpose_id, record in purposes.items():
            line = source_lines(record['source']['file'])[record['source']['line'] - 1]
            match = self.TRICK_LINE.match(line)
            self.assertIsNotNone(match, purpose_id)
            self.assertEqual(int(match.group(2)), record['dc'], purpose_id)
            takes = self.TAKES_WEEKS.search(line)
            self.assertIsNotNone(takes, purpose_id)
            self.assertEqual(self.WORDS[takes.group(1)], record['weeks'], purpose_id)
            knows = self.KNOWS_TRICKS.search(line)
            self.assertIsNotNone(knows, purpose_id)
            listed = [part.strip().replace(' ', '-')
                      for part in re.split(r', and |, | and ', knows.group(1))]
            self.assertEqual(listed, record['tricks'], purpose_id)
        # The one upgrade path is Combat Riding's riding credit (SKILLS.txt).
        combat = purposes['combat-riding']
        self.assertEqual(combat['upgradeFromRiding'],
                         {'weeks': 3, 'replacesLearnedTricks': True})
