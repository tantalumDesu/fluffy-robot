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
DOC_DIRS = ('docs', 'audits')


def _default_docs(root):
    """Relative paths of the living markdown: root, docs/, and audits/."""
    found = [p for p in root.glob('*.md') if p.name != HISTORY_DOC]
    for folder in DOC_DIRS:
        found.extend((root / folder).glob('*.md'))
    return tuple(sorted(p.relative_to(root).as_posix() for p in found))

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
_DIRS = r'(?:tools/|docs/|audits/)?'
_FILE_RE = re.compile(rf'`(?P<py>{_DIRS}[A-Za-z0-9_-]+\.py)`|'
                      rf'`(?P<md>{_DIRS}[A-Za-z0-9_.-]+\.md)`|'
                      rf'\]\((?P<link>(?:\.\./)*{_DIRS}[A-Za-z0-9_.-]+\.(?:md|py))(?:#[^)]*)?\)')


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
            # A bare module name in backticks means the helper under tools/; a
            # bare document name in backticks may live in any doc folder (the
            # prose names documents, not their folder). A markdown link must
            # resolve for a reader: relative to the document that makes it.
            if match.group('link'):
                if (root / doc).parent.joinpath(reference).exists():
                    continue
            else:
                if any((root / folder / reference).exists()
                       for folder in ('', 'tools', *DOC_DIRS)):
                    continue
                if any(p.name == reference for folder in ('', *DOC_DIRS)
                       for p in (root / folder).glob('*.md')):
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
