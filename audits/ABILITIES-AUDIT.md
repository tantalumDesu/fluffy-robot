# Abilities audit — class features, racial traits, and creature special abilities

Audit date 2026-12-14. Scope: the ability layer the earlier passes left unadjudicated —
`progression.classes` (42 class records with their ability lists and level tables),
`progression.races` traits (36 records, mechanics extended here), and the creature special-ability
machinery (1,405 typed abilities across 442 monsters, plus the 34 rules-section records and the
Ex/Sp/Su property matrix in `effects`). Method: re-derive every arithmetic fact the corpus proves
(class tables from their rate vocabulary, breath-weapon DCs from Hit Dice and Constitution, spell DC
formula bases from the named caster ability), bridge every typed payload to the ability's own text,
and pin the published figures that deviate. Result: the typed layer is faithful throughout — **no
transcription slips found this round**; the deviations below are printed figures and source
wordings, recorded and pinned, not edited.

## Class abilities (42 classes)

Every printed BAB and save column re-derives from the class's own rate vocabulary — `full` = level,
`three-quarter` = 3/4 level, `half` = 1/2 level; `good` = 2 + level/2, `poor` = level/3 — across all
31 non-epic classes and every level, zero deviations (the 11 epic progressions print no BAB/save
columns and the records carry none). The attack lists follow the source's own printed convention
exactly: base and NPC class tables print their iteratives (`+6/+1` in `BARBARIAN.txt`, typed
`[6, 1]`), while prestige and epic tables print a single bonus (`Base Attack Bonus: +6.` in
`Prestige Class ARCANE ARCHER.txt`, typed `[6]`); the split matches class type 17/25 with no strays.
Every `special` row's `abilityId` resolves to a declared ability, and every `gainedLevel` matches
the level rows that grant it. Ability effect numbers appear in the ability's own description (dash
and word-number folded) except 66 unrolled per-tier scalars — the description states a formula
("every three levels thereafter") that the typed effects unroll — pinned in
`tools/test_class_progression.py`.

## Racial traits (36 races)

The prior round's numeric bridge stands (540 of 540 trait numbers in the trait text or the eight
`perClassLevel` pins); this round extends it to payload statIds: every `skill:`, ability, and
named-stat id appears in its trait's text (0 residues), and inheritance composition (drow = elf +
own) re-verifies.

## Creature special abilities (1,405 entries)

Every entry's `kind` (Ex/Sp/Su) matches its own text marker. The typed payloads bridge cleanly to
their text: spell-like names, DCs, per-item and per-entry caster levels (the mephit format
`gust of wind (DC 14, caster level 6th)` parses as one parenthetical), cadences, and the
spells-known lists and slot strings — 0 residues. `mechanicsCoverage` lists exactly the typed fields
present (0 mismatches). The Ex/Sp/Su property matrix matches the corpus's Special Abilities table
(12 booleans pinned).

Two derivations close the arithmetic:

- **Breath-weapon save DC** = 10 + 1/2 Hit Dice + Con modifier, plus any racial term the ability's
  own basis sentence documents (the mephit family's "+1 racial bonus"). All 21 breath weapons close
  except two printed figures, pinned and registered for source confirmation: the sample
  half-dragon's `DC 14` (which would fit a 1/2-racial-HD scope on a template creature) and the
  nessian warhound's `DC 13` (which contradicts its own Con 20 and 12 Hit Dice — the same figure its
  hell hound base prints).
- **Spell DC formula base** (`"N + spell level"` strings) = 10 + the modifier of the caster ability
  the entry names — paladin/cleric/druid/ranger spells are Wisdom-based, sorcerer/bard
  Charisma-based, wizard/psion Intelligence-based. All 30 resolvable formulas close exactly,
  including the sample half-celestial's `13 + spell level` (paladin spells, Wis 16) and the sample
  half-fiend's `14 + spell level` (cleric spells, Wis 18); the check skips where no basis resolves
  in-record (the earth mephit's family string) rather than guessing.

The fast-healing payloads either follow the text's own formula (hydras: "10 + the number of its
original heads") or carry their amount in the record (the mephit family text "Mephits heal 2 points
of damage each round" and the stat line "fast healing 2").

## Recorded source questions

Registered in [pending-rules.md](../docs/pending-rules.md): the two breath-DC figures above; the
fire mephit's "includes a +1 racial **adjustment**" where its nine siblings say "bonus"
(`IMPROVED FAMILIARS.txt`, canon wording, typed faithfully); and the earth mephit's spell-like entry
omitting the Charisma basis sentence its family formula needs. None is edited.

## Limits

Per-spell spell-like DCs (209 typed) are bridged but not re-derived — the corpus carries no typed
spell-level table to evaluate `10 + level + modifier` against. Class effect excerpts,
`auxTables`/`sections` prose, and the `effects.specialAbilities` glossary paragraphs are inventoried
but not adjudicated. The class-effect bridge's word-fold can false-pass an incidental number ("3rd
level" satisfies a stray 3); the pins cover only the residues.

## Verification

`tools/test_class_progression.py` (5 tests) and `tools/test_creature_abilities.py` (8 tests) freeze
the derivations, bridges, and pin tables with exact-coverage semantics;
`tools/test_bestiary_bridges.py` gains the racial statId bridge. `python3 tools/verify.py` passes:
2,836 tests.
