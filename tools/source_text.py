"""Read source descriptions without inheriting or rewriting their clauses."""
import re
import unicodedata

def normalized(text):
    text = unicodedata.normalize('NFKC', text).casefold().translate(str.maketrans('\'\'""–—', "''\"\"--"))
    return ' '.join(text.split())


def spell_sources(lines):
    text = '\n'.join(lines('SPELLBOOK.txt'))
    pattern = re.compile(r'^([^\n]+)\n\s*Short Description:[ \t]*(.*?)\nLong Description:[ \t]*\n?(.*?)(?=\nClass:)', re.M | re.S)
    return {normalized(name.strip()): (short.strip(), long.strip()) for name, short, long in pattern.findall(text)}


def spell_blocks(lines):
    """Return each spell's full SPELLBOOK.txt block (stat lines included) by normalized name.

    `spell_sources` extracts the two description fields for prose comparison; this
    reader keeps the whole block so payload bridges can see the stat lines too.
    """
    text = '\n'.join(lines('SPELLBOOK.txt'))
    marks = [(m.group(1), m.start()) for m in
             re.finditer(r'^([^\n]+)\n\s*Short Description:', text, re.M)]
    blocks = {}
    for index, (name, start) in enumerate(marks):
        end = marks[index + 1][1] if index + 1 < len(marks) else len(text)
        blocks[normalized(name.strip())] = text[start:end]
    return blocks
