# Epic magic items intake — `CREATING EPIC MAGIC ITEMS.txt` (ELH)

The uploaded chapter (1,547 lines) is intaken as canon and typed slice by slice. This ledger records
the intake normalization, the slice plan and per-slice state, and the transcription anomalies held
under the standing rule (verbatim corpus text; garbles never silently fixed).

## Intake normalization (slice 1, 2026-12-15)

Applied modulo normalization; everything else is verbatim:

- CRLF → LF (the upload was CRLF; repo canon is LF)
- `tools/format_canon.py` house style (owner ruling 2026-12-12): `’` → `'` (226 occurrences), `×` →
  `x`, `÷` → `/`, trailing whitespace stripped (11 lines)

Held as-is: en-dashes (`4–1`, `02–61`, minus-style ranges), `—`, table tab separators, footnote
markers carried into table cells (e.g. `+1 shield 1`, `Market Price 1`).

## Slice plan and state

| Slice | Content (line ranges into the canon file)                                                                                               | Typed home                                 | State               |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | ------------------- |
| 1     | Creation process: CASTER LEVEL (:4), PREREQUISITES (:7), MARKET PRICE (:10), EXPERIENCE POINT COST (:13), MAGIC ITEM DESCRIPTIONS (:16) | `inventory.magicItemCreation.epicCrafting` | **done 2026-12-15** |
| 2     | RANDOM EPIC MAGIC ITEMS (:19): procedure, special-quality d% tables, Table 4–1                                                          | typed tables                               | pending             |
| 3     | ARMOR (:54): Tables 4–2…4–8, epic armor/shield abilities                                                                                | item tables/abilities                      | pending             |
| 4     | WEAPONS (:284): Tables 4–9…4–17, weapon properties                                                                                      | item tables/abilities                      | pending             |
| 5     | RINGS (:607), RODS (:680), SCROLLS (:788), STAFFS (:1022), WONDROUS ITEMS (:1129): Tables 4–18…4–25 + named items                       | creation pricing/items                     | pending             |
| 6     | INTELLIGENT ITEMS (:1223): price modifier, alignment, communication, abilities tables, special purposes, ego                            | `inventory.intelligentItemRules`           | pending             |
| 7     | ARTIFACTS (:1459): MINOR (:1462), MAJOR (:1504)                                                                                         | `inventory.artifactsById`                  | pending             |

## Slice 1 — typed facts (`inventory.magicItemCreation.epicCrafting`)

- Minimum caster level for spells of 10th level or higher: **11 + spell level** (worked anchors: a
  10th-level spell → CL 21st; a 17th-level spell → CL 28th).
- Prerequisites: **two item creation feats — the epic and nonepic version** (example: Craft Staff
  - Craft Epic Staff → `craft-staff`, `craft-epic-staff`, both in `feats.byId`).
- Market price: DMG guidelines **+ ×10 on the portion derived from the beyond-limit characteristic
  only** (worked anchors: belt +6 = 36,000 gp; epic belt +8 Str = 640,000 gp; +8 Str and +6 Con =
  712,000 gp, the Constitution portion doubled from 36,000 to 72,000 as a second dissimilar power).
- XP cost: **market price ÷ 100 + 10,000 XP** for items; **÷ 25 + 1,000 XP** for epic scrolls
  (worked anchors: ring of epic protection +10, 2,000,000 gp → 30,000 XP; quickened antimagic field
  scroll, 5,250 gp → 1,210 XP).

## Transcription anomalies (held, never silently fixed)

| Line    | Anomaly                                             | Note                                                         |
| ------- | --------------------------------------------------- | ------------------------------------------------------------ |
| `:11`   | `for a total of 712,000 gp, Only multiply`          | comma where a sentence break belongs                         |
| `:11`   | `Constitution, would cost`                          | extra comma                                                  |
| `:242`  | `appear demonic, The helmet`                        | comma where a sentence break belongs                         |
| `:49`   | `Rods (Table 4–1 9)` (space inside the number 4–19) | table-number typo                                            |
| `:789`  | `An epic scroll contains ids spells.`               | garbled spell count; unresolvable from the corpus — held     |
| `:1179` | `Craft Wondrous Item. Craft Epic Wondrous Item`     | period where the list comma belongs (other rows use a comma) |
| `:1207` | `gp (+12);` + two spaces + `Weight: —.`             | double space                                                 |
| `:1531` | `(DC 23).` + two spaces + `The Iron Gauntlet`       | double space                                                 |

The slice-1 typed facts read the held-verbatim text; the `712,000 gp, Only multiply` anchor asserts
the anomaly is still present (a silent fix would fail the build's expectations loudly only through
this ledger — the anchor intentionally quotes the held text).
