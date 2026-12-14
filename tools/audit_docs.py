"""Guard the living documentation against drift.

The audits and the integration guide are declarative about the present: they
name callable helpers, pinned test files, and linked documents. This audit
checks that every name the docs claim actually exists in the repository — an
API the code no longer defines, a test file that was renamed, a document link
that rots — so the docs cannot silently diverge from the code they describe.
"""
import json
import re
from pathlib import Path

if __package__:
    from .organize_core import PATH
else:
    from organize_core import PATH

# Living docs only: HISTORY.md is the append-only commit log, not a living
# reference whose function/file mentions must resolve to current code.
HISTORY_DOC = 'HISTORY.md'


def _default_docs(root):
    return tuple(sorted(p.name for p in root.glob('*.md') if p.name != HISTORY_DOC))

# Backticked call-looking spans that are prose, not helpers: Python builtins
# used in signature illustrations, and anchored conceptual names.
BUILTINS = frozenset(('dict', 'int', 'str', 'float', 'list', 'tuple', 'set', 'bool', 'lambda',
                      'len', 'range', 'sorted', 'isinstance', 'type', 'print', 'open', 'max',
                      'min', 'true', 'false', 'none'))
ALLOWED_CALLS = frozenset((
    # Conceptual prose, not a helper the code defines.
    'activate_blindly',
    'start_next_turn',
))

_CALL_RE = re.compile(r'`([a-z][A-Za-z0-9_]*)\(([^`)`]*)\)?')
_FILE_RE = re.compile(r'`(?P<py>(?:tools/)?[A-Za-z0-9_-]+\.py)`|'
                      r'`(?P<md>(?:tools/)?[A-Za-z0-9_.-]+\.md)`|'
                      r'\]\((?P<link>(?:tools/)?[A-Za-z0-9_.-]+\.md)(?:#[^)]*)?\)')


def _defined_names(root):
    names = set()
    for source in sorted((root / 'tools').glob('*.py')):
        for line in source.read_text(encoding='utf-8').splitlines():
            match = re.match(r'def ([a-zA-Z_][A-Za-z0-9_]*)\(', line)
            if match:
                names.add(match.group(1))
                continue
            match = re.match(r'class ([A-Za-z_][A-Za-z0-9_]*)', line)
            if match:
                names.add(match.group(1))
    return names


def audit_docs(root=None, docs=None):
    root = Path(root) if root is not None else PATH.parent
    defined = _defined_names(root)
    checked = {'callReferences': 0, 'fileReferences': 0, 'documentLinks': 0}
    findings = {'missingFunction': [], 'missingFile': []}
    for doc in (_default_docs(root) if docs is None else docs):
        path = root / doc
        if not path.exists():
            findings['missingFile'].append({'doc': doc, 'reference': doc})
            continue
        text = path.read_text(encoding='utf-8')
        for match in _CALL_RE.finditer(text):
            name = match.group(1)
            checked['callReferences'] += 1
            if name in BUILTINS or name in ALLOWED_CALLS or name in defined:
                continue
            findings['missingFunction'].append({'doc': doc, 'name': name,
                                                'excerpt': match.group(0)[:120]})
        for match in _FILE_RE.finditer(text):
            reference = match.group('py') or match.group('md') or match.group('link')
            if not reference:
                continue
            checked['fileReferences' if not match.group('link') else 'documentLinks'] += 1
            # A bare module name in backticks means the helper under tools/.
            if (root / reference).exists() or (root / 'tools' / reference).exists():
                continue
            findings['missingFile'].append({'doc': doc, 'reference': reference})
    return {'checked': checked, 'findings': findings}


def findings_exit_code(report):
    return 1 if any(report.get('findings', {}).values()) else 0


def main():
    report = audit_docs()
    print(json.dumps(report, indent=2))
    return findings_exit_code(report)


if __name__ == '__main__':
    raise SystemExit(main())
