"""Shared readers for tab-separated canon tables.

The catalogue build (`organize_core.heading_rows`) and the treasure engine
(`canon_tables.block_tables`) both read tabular canon sections; this module owns
the parsing so one file cannot be read by two divergent private parsers.

Two scopes, cross-tested on their shared surface (see `tools/test_treasure.py`,
`test_canon_table_readers_agree_on_shared_tables`):

- `heading_rows` locates one named heading anywhere in a file and yields the
  tab-separated rows beneath it until a blank line — the generic catalogue-build
  reader.
- `block_tables` extracts every ``Table:`` block of a file with headers, cell
  padding, and blank-line continuation — the treasure engine's richer reader.
"""


def split_cells(line):
    return [cell.strip() for cell in line.split('\t')]


def heading_rows(lines, heading):
    """Yield (line_number, cells) rows beneath an exact heading line, to the next blank."""
    text = list(lines)
    start = text.index(heading) + 2
    for i in range(start, len(text)):
        if not text[i].strip():
            break
        yield i + 1, split_cells(text[i])


def block_tables(lines):
    """Extract tabular 'Table: ' sections while preserving source row numbers."""
    lines = list(lines)
    found = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith('Table: '):
            i += 1
            continue
        heading = lines[i][7:]
        inline = heading.split('\t')
        name = inline[0].strip()
        headers = [cell.strip() for cell in inline[1:]]
        if len(inline) > 1:
            for suffix in (' d%', ' Type', ' Medium'):
                if name.endswith(suffix):
                    name = name[:-len(suffix)].strip()
                    headers.insert(0, suffix.strip())
                    break
        start = i + 1
        if not any(headers):
            while start < len(lines) and not lines[start].strip():
                start += 1
            headers = [cell.strip() for cell in lines[start].split('\t')] if start < len(lines) else []
            start += 1
        rows = []
        j = start
        while j < len(lines):
            if lines[j].startswith('Table: '):
                break
            if lines[j].strip() and '\t' in lines[j]:
                cells = [cell.strip() for cell in lines[j].split('\t')]
                cells += [''] * max(0, len(headers) - len(cells))
                rows.append({'cells': cells, 'line': j + 1})
                j += 1
                continue
            if not lines[j].strip():
                lookahead = j + 1
                while lookahead < len(lines) and not lines[lookahead].strip():
                    lookahead += 1
                if lookahead < len(lines) and '\t' in lines[lookahead] \
                        and not lines[lookahead].startswith('Table: '):
                    j = lookahead
                    continue
            break
        found.append({'name': name, 'headers': headers, 'rows': rows, 'line': i + 1})
        i = max(j, i + 1)
    return found
