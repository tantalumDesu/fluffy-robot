"""Compare retained adjudication prose with the TXT baseline."""
import difflib
import json
import re
from collections import defaultdict
try:
    from tools.core_cache import load_core
except ImportError:  # direct run: python tools/<script>.py
    from core_cache import load_core
from functools import lru_cache

if __package__:
    from .source_text import normalized, spell_sources
    from .domain_selection import HEADING
    from .organize_core import PATH, lines
else:
    from source_text import normalized, spell_sources
    from domain_selection import HEADING
    from organize_core import PATH, lines




def audit_source(core):
    findings = defaultdict(list)
    counts = defaultdict(int)
    # Scope caches to this audit so subsequent runs still observe edited canon.
    read_lines = lru_cache(maxsize=None)(lines)
    normalize = lru_cache(maxsize=None)(normalized)

    def compare(category, key, actual, expected, *, contained=False):
        counts[category] += 1
        a, e = normalize(actual), normalize(expected)
        if (a in e and bool(a)) if contained else a == e:
            return
        if contained:
            findings[category].append({'id': key, 'excerpt': actual[:240]})
            return
        delta = list(difflib.ndiff(e.split(), a.split()))
        findings[category].append({'id': key, 'missing': ' '.join(w[2:] for w in delta if w.startswith('- '))[:300],
                                  'added': ' '.join(w[2:] for w in delta if w.startswith('+ '))[:300]})

    sources = spell_sources(read_lines)
    for record in core['magic']['spells']:
        key = normalized(record['name'])
        if key not in sources:
            findings['unmatchedSpell'].append(record['id'])
            continue
        short, long = sources[key]
        compare('spellSummary', record['id'], record['shortDescription'], short)
        compare('spellDescription', record['id'], record['longDescription'], long)
    txt = read_lines('CONDITIONS.txt')
    conditions = core['effects']['conditions']
    for i, record in enumerate(conditions):
        start = record['mechanics']['source']['line'] - 1
        end = conditions[i+1]['mechanics']['source']['line'] - 1 if i+1 < len(conditions) else len(txt)
        expected = '\n'.join(txt[start:end]).split(':', 1)[1].split('Tracking progressive fatigue:', 1)[0]
        compare('conditionDescription', record['id'], record['desc'], expected)
    for record in core['feats']['byId'].values():
        src = record['source']
        block = []
        for line in read_lines(src['file'])[src['line']:]:
            if re.search(r'(\[(?:GENERAL|MONSTER|EPIC|ITEM CREATION|METAMAGIC|SPECIAL|DIVINE|WILD|PSIONIC|FIGHTER)[^]]*\]\s*)+$', line, re.I) \
                    or re.search(r'\(General\)\s*$', line):
                break
            block.append(line)
        compare('featDescription', record['id'], record['text'], '\n'.join(block))
    for record in core['progression']['classes']:
        source = '\n'.join(read_lines(record['file']))
        for ability in record.get('abilities', []):
            compare('classAbilityDescription', f"{record['id']}:{ability['id']}", ability['description'], source,
                    contained=True)
    for record in core['progression']['races']:
        source = record.get('source', 'RACES.txt')
        if isinstance(source, dict):
            source = source['file']
        race_source = '\n'.join(read_lines(source))
        for trait in record.get('traits', []):
            compare('raceTraitDescription', trait['id'], trait['text'], race_source, contained=True)
    special_source = '\n'.join(read_lines('SPECIAL ABILITIES.txt'))
    for record in core['effects']['specialAbilities']:
        for i, paragraph in enumerate(record.get('paragraphs', [])):
            compare('specialAbilityParagraph', f"{record['id']}:{i + 1}", paragraph['text'], special_source,
                    contained=True)
    domain_lines = read_lines('DOMAINS.txt')
    domain_headings = [i + 1 for i, line in enumerate(domain_lines) if HEADING.match(line)]
    for record in core['magic']['domains']:
        start = record['source']['line']
        end = next((heading for heading in domain_headings if heading > start), len(domain_lines) + 1)
        compare('domainGrantedPower', record['id'], record.get('grantedPower') or '',
                '\n'.join(domain_lines[start - 1:end - 1]), contained=True)
    return {'compared': dict(counts), 'findings': dict(findings)}


def findings_exit_code(report):
    return 1 if any(report.get('findings', {}).values()) else 0


def main():
    report = audit_source(load_core())
    print(json.dumps(report, indent=2))
    return findings_exit_code(report)


if __name__ == '__main__':
    raise SystemExit(main())
