"""Normalize the parser-sensitive plain-text canon without reflowing its lines.

House style (owner ruling 2026-12-12: "choose one style and stick with it,
whatever is less likely to cause confusion"):

- The characters a reader types and searches for are ASCII: straight
  apostrophes and quotation marks (' and "), the letter x for multiplication
  and crit multipliers ("x3", "2d6x10"), "/" for division, "..." for an
  ellipsis, and a plain space for a narrow no-break space.
- A minus sign is the en dash, as in ranges: "\u20134 penalty", "+0/\u20135",
  "1d4\u20133", "19\u201320". The canon already printed it so in its stat blocks; the
  U+2212 minus sign and the hyphen-minus join it. A hyphen stays a hyphen in
  compounds, mixed numbers ("2-1/2 feet") and dates ("2026-12-04").
- The em dash keeps its uses: a dash-printed value and an aside.
"""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# Canon book folders (see organize_core.BOOK_TIERS).
BOOKS = ('DMG', 'ELH', 'HOUSE', 'MM', 'PHB', 'RC', 'SS', 'UA')

# Typographic character -> house-style text.
STYLE_MAP = str.maketrans({'\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"',
                           '\u00d7': 'x', '\u00b4': "'", '\u00f7': '/', '\u202f': ' ',
                           '\u2026': '...', '\u2212': '\u2013'})

_LEADING_MINUS = re.compile(r'(?<![\w\-\u2013\u2014.])-(?=\d)')
_BETWEEN_DIGITS = re.compile(r'(?<=\d)-(?=\d)')


def minus_style(line):
    """Set the hyphen-minus used as a minus sign or range dash as an en dash."""
    line = _LEADING_MINUS.sub('\u2013', line)

    def between(match):
        before, after = line[:match.start()], line[match.end():]
        if re.match(r'\d+/\d', after):                       # 2-1/2 (a mixed number)
            return '-'
        if re.search(r'(?<!\d)\d{4}$', before) and re.match(r'\d{2}-\d{2}(?!\d)', after):
            return '-'                                        # 2026-12-04 (a date)
        if re.search(r'(?<!\d)\d{4}-\d{2}$', before) and re.match(r'\d{2}(?!\d)', after):
            return '-'
        return '\u2013'
    return _BETWEEN_DIGITS.sub(between, line)


def format_text(text):
    """Use LF, unpadded tab-delimited cells and the house-style characters,
    retaining lines and empty cells."""
    lines = text.translate(STYLE_MAP).splitlines()
    result = []
    for line in lines:
        if not line.strip(' \t'):
            result.append('')
        else:
            # A trailing tab is an empty final column, not trailing whitespace.
            line = re.sub(r' *\t *', '\t', line).rstrip(' ')
            result.append(minus_style(line))
    return '\n'.join(result) + ('\n' if result else '')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report files that need formatting')
    args = parser.parse_args()
    changed = []
    for path in sorted(p for book in BOOKS for p in (ROOT / book).glob('*.txt')):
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
