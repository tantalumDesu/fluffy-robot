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
| 2     | RANDOM EPIC MAGIC ITEMS (:19): procedure, special-quality d% tables, Table 4–1                                                          | typed tables                               | done                |
| 3     | ARMOR (:54): Tables 4–2…4–8, epic armor/shield abilities                                                                                | item tables/abilities                      | done                |
| 4     | WEAPONS (:284): Tables 4–9…4–17, weapon properties                                                                                      | item tables/abilities                      | done                |
| 5     | RINGS (:607), RODS (:680), SCROLLS (:788), STAFFS (:1022), WONDROUS ITEMS (:1129): Tables 4–18…4–25 + named items                       | creation pricing/items                     | done                |
| 6     | INTELLIGENT ITEMS (:1223): price modifier, alignment, communication, abilities tables, special purposes, ego                            | `inventory.intelligentItemRules`           | done                |
| 7     | ARTIFACTS (:1459): MINOR (:1462), MAJOR (:1504)                                                                                         | `inventory.artifactsById`                  | done                |

State column updated 2026-12-16 in the epic audit: every slice is typed (each slice section below
records its typed facts); the stale `pending` markers were corrected here, not in the core.

## Slice 7 — typed facts (`inventory.artifactsById`)

- Fifteen ELH artifacts merged into the existing artifact home (7 minor: the Everfull Purse, three
  Librams, two Manuals, Olidammara's Dice; 8 major: Axe of the Dwarvish Lords, Codex of the Infinite
  Planes, Cup and Talisman of Al'Akbar, Eye of Gruumsh, Golem Armor, Invulnerable Coat of Arnd, Iron
  Gauntlet of Hextor, Ring of Gaxx), each with `tier`, `itemId`, and `resolution: reference-only`,
  matching the DMG entries' shape. DMG entries stay authoritative on id collisions. Artifact
  trailers use the unpriced `Caster Level: …; Weight: …` form (the Iron Gauntlet of Hextor carries
  no stat line at all — canon as transcribed). Apostrophe slugs follow the DMG style
  (`olidammaras-dice`, `cup-and-talisman-of-alakbar`).

## Slice 6 — typed facts (`inventory.intelligentItemRules.epic`)

- Tables 4–26…4–35 typed under the existing intelligent-item home: the 1d4 mental-ability assignment
  roll (high/medium/low per roll), the capabilities roll with typed primary/extraordinary/awesome
  counts and the `Roll again, but add 1d6` instruction row held verbatim, alignment, communication,
  the three ability-power tables (24 primary, 27 extraordinary, 21 awesome rows), purpose (11 rows),
  special-purpose powers (8 rows), and the attribute→points Item Ego table (13 rows).
- The section's prose rules (market price modifier, alignment, communication, special-purpose and
  purpose handling, ego) are anchored as sources.

## Slice 5 — typed facts (`inventory.epicMagicItems.slotItems`)

- Tables 4–18…4–25 typed; 4–22 (actual spell level) and 4–23 (metamagic level adjustment) are
  section series (10th- through 19th-level spell sections; Metamagic (1) through (10)). The flat
  tables are range-complete except 4–18 (gap 16–18) and 4–19 (overlapping `01–08`/`05–16`), both
  pinned held.
- Named items typed with creation trailers: 12 epic rings, 15 epic rods, 13 epic staffs, 15 epic
  wondrous items. The Epic Protection trailer's three transcription garbles (`20th:`, `(+3)`,
  `1,620.000`) are held in the typed text and pinned in the tests.

## Slice 4 — typed facts (`inventory.epicMagicItems.weapon`)

- Tables 4–9…4–17 typed with value columns and nested ammunition sub-rows (Table 4–14: Arrows,
  Bolts, Bullets under the Ammunition parent row). Range-complete over d% 1–100 except Table 4–17,
  whose `79–64` Finaldeath row is a held reversed range (pinned as-is).
- 15 epic weapon special abilities typed with trailer fields; 12 specific weapons typed with their
  creation trailers (Backstabber through Everwhirling Chain).
- Held rows are flagged `heldTranscription` in the typed data rather than silently normalized (the
  Table 4–15 `98–100 Roll twice again 2` (row is at `:442`) row lost its tab).

## Slice 3 — typed facts (`inventory.epicMagicItems.armor`)

- Tables 4–2…4–8 typed range-complete over d% 1–100 each (base prices, epic bonus prices, random
  armor/shield types, armor/shield special abilities, specific items) with typed `value` columns (gp
  amounts and +N bonus modifiers) and the tables' footnote lines held verbatim.
- 11 epic armor/shield special abilities typed from the descriptions block: name, verbatim
  description, and the trailer's caster level / prerequisites / market price (tiered trailers kept
  as printed, including the `21st(20/+4)` missing-space anomaly at :207).
- 6 specific armors and shields typed with their creation trailers (Antimagic Armor through
  Warlord's Breastplate), including Cost to Create where printed. The inline dragon color tables
  stay in the description text; the Celestial Battalion table's `11–80` Red row is held (anomaly
  table above).

## Slice 2 — typed facts (`inventory.epicMagicItems.randomGeneration`)

- Table 4–1 (random epic magic item generation) typed range-complete over d% 1–100: armor and
  shields 01–15 (Table 4–2), weapons 16–30 (4–9), rings 31–50 (4–18), rods 51–60 (4–19), scrolls
  61–75 (4–20), staffs 76–87 (4–24), wondrous items 88–100 (4–25). The Rods row's garbled
  `Table 4–1 9` reference is fixed to `Table 4–19` per user ruling 2026-12-15; the anomaly table
  above records the adjudication. (4–24), wondrous items 88–100 (4–25).
- No epic potions or epic wands (potions cap at 3rd-level spells; wands at 4th).
- Special-quality d% tables typed for the three classes (armor/shields/rings/rods/staffs/wondrous;
  ranged weapons; melee weapons), each range-complete over 1–100.
- Step 4 cross-references the DMG "Charges, Doses, and Multiple Charges and Uses" rules (the
  sentence's unclosed parenthesis is held, see the anomaly table).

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

| Line        | Anomaly                                                                             | Note                                                                                                                                                   |
| ----------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `:11`       | `for a total of 712,000 gp, Only multiply`                                          | comma replaced with a period (**resolved 2026-12-16**, user ruling)                                                                                    |
| `:11`       | `Constitution, would cost`                                                          | extra comma dropped (**resolved 2026-12-16**, user ruling)                                                                                             |
| `:242`      | `appear demonic, The helmet`                                                        | comma replaced with a period (**resolved 2026-12-16**, user ruling)                                                                                    |
| `:49`       | `Rods (Table 4–1 9)` (space inside the number 4–19)                                 | **resolved 2026-12-15** — user ruling: it is Table 4–19; canon fixed                                                                                   |
| `:789`      | `An epic scroll contains ids spells.`                                               | **resolved 2026-12-16** — user ruling: `An epic scroll contains 1d8 spells.`; canon fixed                                                              |
| `:1179`     | `Craft Wondrous Item. Craft Epic Wondrous Item`                                     | period replaced with a comma (**resolved 2026-12-16**, user ruling)                                                                                    |
| `:1207`     | `gp (+12);` + two spaces + `Weight: —.`                                             | double space collapsed (**resolved 2026-12-16**, user ruling)                                                                                          |
| `:1531`     | `(DC 23).` + two spaces + `The Iron Gauntlet`                                       | double space collapsed (**resolved 2026-12-16**, user ruling)                                                                                          |
| `:25`       | `Armor, Shields. Rings, Rods, Staffs, Wondrous Items:`                              | period replaced with a comma (**resolved 2026-12-16**, user ruling)                                                                                    |
| `:42`       | `…in Chapter 8 of the DUNGEON MASTER's Guide.`                                      | **resolved 2026-12-16** — paren closed (`Guide).`); canon fixed                                                                                        |
| `:207`      | `21st(20/+4)` in the Great Invulnerability trailer                                  | missing space added (**resolved 2026-12-16**, user ruling)                                                                                             |
| `:256`      | `11–80\tRed\tCone of fire` in the Celestial Battalion color table                   | **resolved 2026-12-16** — user ruling: the row is `71–80`; canon fixed                                                                                 |
| `:357`      | `Axe, ore double 3` in Table 4–13                                                   | **resolved 2026-12-16** — `ore` is `orc`; canon fixed                                                                                                  |
| `:440`      | `then rol1 again on this table` in Table 4–15                                       | **resolved 2026-12-16** — `rol1` is `roll`; canon fixed                                                                                                |
| `:443`      | `98–100 Roll twice again 2` (row is at `:442`) in Table 4–15                        | **resolved 2026-12-16** — row re-tabbed; canon fixed                                                                                                   |
| `:476`      | `79–64\tFinaldeath` in Table 4–17                                                   | **resolved 2026-12-16** — user ruling: the range is `79–84`; canon fixed                                                                               |
| `:614–:615` | Table 4–18 jumps `14–15` → `19–23`                                                  | **resolved 2026-12-16** — user ruling: `14–15` is `14–18`; canon fixed                                                                                 |
| `:685–:686` | Table 4–19 rows `01–08` then `05–16`                                                | **resolved 2026-12-16** — user ruling: `05–16` is `09–16`; canon fixed                                                                                 |
| `:651`      | Epic Protection trailer: `Caster Level: 20th:`, `1,280,000 gp (+3)`, `1,620.000 gp` | **resolved 2026-12-16** — `20th:`, `(+3)`, `1,620.000` corrected to `20th;`, `(+8)`, `1,620,000`; canon fixed                                          |
| `:769`      | `or At the effects of a nightmare spell` in Nightmares                              | **resolved 2026-12-16** — user ruling: `or suffer the effects of a nightmare spell`; canon fixed                                                       |
| ruling      | Epic weapon definition (corpus gap)                                                 | **adjudicated 2026-12-16** — "Epic weapons are any weapon with >+10 effective enhancement bonus." typed as `magicItemCreation.epicCrafting.epicWeapon` |

The slice-1 typed facts read the held-verbatim text; the `712,000 gp, Only multiply` anchor asserts
the anomaly is still present (a silent fix would fail the build's expectations loudly only through
this ledger — the anchor intentionally quotes the held text).
