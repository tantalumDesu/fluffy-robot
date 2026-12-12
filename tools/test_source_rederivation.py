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

CORE = load_core()


def source_lines(name):
    return (PATH.with_name(name)).read_text(encoding='utf-8').splitlines()


def norm(text):
    return ' '.join(text.replace('\'', "'").replace('–', '-').replace('—', '-').split())


LEVEL_CELL = re.compile(r'^(\d+)(?:st|nd|rd|th)\t')


class ClassProgressionLadderRederivationTest(unittest.TestCase):
    """Every class's ladder re-parsed from its own TXT table, epic bonuses included."""

    @staticmethod
    def parse_table(rows, start):
        headers = [h.strip() for h in rows[start + 1].split('\t')]
        data, started = [], False
        for line in rows[start + 2:]:
            if not LEVEL_CELL.match(line):
                if started:
                    break
                continue  # sub-header rows (spell-level columns) precede the data
            started = True
            data.append(line.split('\t'))
        return headers, data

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
        headers, data = self.parse_table(rows, start - 1)
        result = {}
        for cells in data:
            level = int(re.match(r'(\d+)', cells[0]).group(1))
            result[level] = (int(cells[1].lstrip('+')), int(cells[2].lstrip('+')))
        return result

    def test_every_class_ladder_matches_its_txt_table(self):
        epic_bonuses = self.rederive_epic_bonuses()
        checked_rows = 0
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
            headers, data = self.parse_table(rows, start)
            col = {h: i for i, h in enumerate(headers)}
            level_col = 0  # every class table opens with a level column
            self.assertEqual(len(data), len(record['progression']),
                             f"{record['id']}: {len(record['progression'])} stored rows, {len(data)} in TXT")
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
