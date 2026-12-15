# Core-first design

**Date:** 2026-12-14 **Scope:** `dnd-core.json` is the single runtime information source. The
`*.txt` corpus is the intake source and archival record: build-time builders read it, nothing
consults it at runtime.

## Direction

One home per canonical fact (AGENTS.md). Generated code must consult `dnd-core.json` rather than
parsing canon at runtime. The `*.txt` files stay as:

1. **Intake source** — transcription of the reference texts, fixed only for transcription typos (the
   corpus intake convention).
2. **Archival record** — tests and audit tools bridge the typed core back to the corpus lines so any
   drift is caught and citable.

Anything on the golden path must be typed at build time (GUID-VALUE-ADDED); purely supporting prose
may stay reference-only (`untyped-entries --check`, UNTYPED-ENTRIES.md).

## What reads what

| Layer   | Reads                | Examples                                                                                                                               |
| ------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Build   | `*.txt` corpus       | `organize_core.py` and its builders (`treasure_tables.py`, `magic_accessory_tables.py`, `monster_manual.py`, `wondrous_items.py`, ...) |
| Runtime | `dnd-core.json` only | `treasure.py` and its helpers, [`tools/loot_visibility.py`](tools/loot_visibility.py), the NPC factory                                 |
| Audit   | both                 | `source_audit.py`, `srd_audit.py`, `audit_docs.py`, `untyped_entries.py`, and the bridge tests                                         |

## The treasure migration (2026-12-14)

`tools/treasure.py` was the last gameplay code still parsing canon at runtime: every session re-read
`TREASURE TABLES.txt` (35 roll-table blocks, 20 spell d100 subtables, the above-20th-level
major-item counts) and re-matched rolled items to core IDs by name. The typed `treasure` section now
carries that data:

```json
"treasure": {
  "source": {"file": "TREASURE TABLES.txt", "line": 1},
  "tables": [ {"name": "...", "headers": [...], "line": 7,
               "rows": [{"cells": [...], "line": 9}, ...]}, ... ],
  "spellTablesByKey": {"arcane-0": {...}, ..., "divine-9": {...}},
  "aboveTwentiethLevelByLevel": {"21st": 1, ..., "30th": 42}
}
```

`tools/treasure_tables.py` types the corpus at build time (duplicate headings preserved: _Melee
Weapon Special Abilities_ appears twice). The generator keeps the same block shape and row lines, so
every generated result still cites its source cell; the cell-to-price bridge tests keep the typed
tables in step with the canon (`tools/test_treasure.py`).

## Baked derivations (2026-12-14, second pass)

Deterministic runtime derivations are now computed once at build and typed into the core; the
generator reads results, never re-derives:

- `treasure.coreItemMatchesByQueryId` / `treasure.stockMatchesByQueryId` — the catalogue match for
  every roll-table row name, resolved at build by the reference matcher
  (`tools/treasure_resolution.py`) and re-pinned by the bridge tests. A rolled name without a baked
  entry raises instead of re-matching prose at roll time.
- `treasure.spellTablesByKey` rows carry their `itemId`/`itemChoices`/`priceCp` joins to the scroll
  stock; the runtime name-matching is gone.
- `treasure.averageResultsByLabelId` — the 'Average Treasure Results' constants
  (`majorItemAverageGp` no longer re-parses a table per call).
- `treasure.goodsCatalogue` — the generator's gem names, art designs, and embellishment profiles,
  typed from the intake sidecar `tools/treasure_goods.json` (which remains the authoring record,
  like the corpus); each art design carries its build-time material calibration. The runtime reads
  the core, not the sidecar.
- `treasure.goodsMaterialCalibrationByTemplateId` — the mean-preserving material divisor per art
  design (caller-supplied designs still compute their own; the bridge pins every catalogue design).

Two canon restatements moved out of code into typed mechanics entries:
`mechanics.scrollActivationRules` (the scroll check rules and the seven mishap outcomes, from
`SCROLLS STAVES AND WANDS.txt` and `SKILLS.txt`, consumed by `tools/scroll_inscriptions.py`) and
`mechanics.objectHitPointsByTypeId` (Table: Common Armor, Weapon, and Shield Hardness and Hit Points
from `SPECIAL ATTACKS.txt`, consumed by `tools/combat_maneuvers.py`). The experience-award and
encounter-level tables joined them the same way: `mechanics.experienceAwards` (Table: Experience
Point Awards, the six-step award procedure, NPC/trap/ad hoc/story awards, and the typed variants)
and `mechanics.encounterLevels` (Table: Encounter Numbers, the combination rules, What's
Challenging, and the Encounter Difficulty mix), both consumed by `tools/experience.py` with the pure
policy math in `tools/experience_rules.py`. The epic ELH tables (DM-verified against the DM's hand
transcription) joined them the same way: `mechanics.epicExperienceAwards` (Table 3–9 rows 21st–40th
plus the printed formulas and notes) and `mechanics.epicEncounterNumbers` (Table 3–8 printed rows
plus the printed "Any" rule row that generates every unprinted level).

Benefits this locks in:

- **One dataset** — roll tables, item rows, and price ladders share one build, so agreement is
  checked at build/test time (the dagger's three conflicting copies are the split-brain failure
  mode).
- **Typed lookups** — rolled results resolve by ID/name against the same core the rest of the engine
  reads; no per-session name matching against prose.
- **Runtime independence** — nothing breaks if a corpus file is reformatted or absent outside the
  build; tests shrink to fixture + core assertions.
- **Drift coverage** — `DRIFT-AUDIT.md` gets a `treasure` row like every other generated section.

## Boundary tests

`tools/test_core_first_boundary.py` pins the boundary:

- `treasure.py` opens only `dnd-core.json` at runtime;
- runtime code does not import the build-time canon readers (`treasure_tables`, `canon_tables`,
  `organize_core`);
- the treasure helpers (`treasure_weights`, `treasure_materials`, `treasure_resolution`) open no
  files at all.

Reference-only entries (UNTYPED-ENTRIES.md) remain the documented boundary: nothing consults them at
runtime, and they type in when a feature needs them.
