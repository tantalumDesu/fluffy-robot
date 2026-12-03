"""Normalize the parser-sensitive plain-text canon without reflowing its lines."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def format_text(text):
    """Use LF and unpadded tab-delimited cells while retaining lines and empty cells."""
    lines = text.splitlines()
    result = []
    for line in lines:
        if not line.strip(' \t'):
            result.append('')
        else:
            # A trailing tab is an empty final column, not trailing whitespace.
            line = re.sub(r' *\t *', '\t', line).rstrip(' ')
            result.append(line)
    return '\n'.join(result) + ('\n' if result else '')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report files that need formatting')
    args = parser.parse_args()
    changed = []
    for path in sorted(ROOT.glob('*.txt')):
        raw = path.read_bytes()
        formatted = format_text(raw.decode('utf-8')).encode('utf-8')
        if raw != formatted:
            changed.append(path.name)
            if not args.check:
                path.write_bytes(formatted)
    if args.check and changed:
        print('Canon files needing formatting:')
        for name in changed:
            print('  ' + name)
        return 1
    if args.check:
        print('Canon formatting check passed.')
    else:
        print(f'Canon formatting updated {len(changed)} files.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
