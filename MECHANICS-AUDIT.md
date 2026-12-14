# Mechanics wiring audit — 2026-12-13

Question audited: _is every mechanic wired through shared canonical data and shared machines, so
nothing re-derives a fact or value that already has a home?_ Method: enumerate every mechanic area
from the README capability map, trace each area's data sources (typed `dnd-core.json` records,
shared helper modules, canon TXT parsers, inline constants), and verify with code evidence. The
inventory and item-custody cluster is covered deepest, as requested.

Terminology follows the project's own: a **typed record** is a fact in `dnd-core.json` produced by a
build-time catalogue builder; a **runtime helper** consumes typed records; **re-derivation** is a
second computation of a fact or formula that already has a home elsewhere.

## Verdict

The architecture is consistently wired: build-time builders type canon facts into `dnd-core.json`
once, runtime helpers take `core` as injected data and read typed records, money flows as integer
copper from typed price fields, display is pointer-based (`corePath`) into core records, and the
shared machines (one ledger, one clock, one effects pipeline, one receipt space) compose rather than
fork. The remaining re-derivations are concentrated at a few parser/formula seams, listed in
Findings. No mechanic area computes its own prices, XP, weights, or slot rules outside the typed
records.

## Scorecard

| Mechanic area                  | Data home                                                                  | Runtime wiring                                                                                                                   | Status                  |
| ------------------------------ | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| Canon pipeline & fidelity      | `organize_core.py` + per-domain builders                                   | `audit_core.py`, `source_audit.py`, `test_magic_item_fidelity.py` re-derive typed prices/caster levels from cited lines each run | Wired; see F2           |
| Inventory & custody            | `inventory.itemsById`, `custodyRules`, `equipmentSlots`                    | `item_custody.py` + 12 satellites, one `itemsByInstanceId` ledger                                                                | Wired (deep dive below) |
| Economy & trade                | `purchaseRules.priceField`, `tradeRules.sale`                              | `item_purchase.py`, `quote_sale` fraction rule typed                                                                             | Wired                   |
| Magic item creation & pricing  | `magicItemCreation.pricing`, `creationPricingById`, `crafting`             | `magic_item_prices.quote_composition`, `item_creation_jobs.py`                                                                   | Wired; see F3           |
| Magic item runtime machines    | typed per-item rules                                                       | `magic_item_use.py`, `item_command_word.py`, `item_delayed.py`, `scroll_inscriptions.py`, `item_summons.py`                      | Wired                   |
| Hostile items                  | `specificCursedItemsById`, `intelligentItemRules`, `artifactsById`         | `cursed_items.py`, `intelligent_items.py`, `artifact_machines.py`                                                                | Wired                   |
| Advancement & XP               | `character_advancement.minimum_xp` (track multiplier typed)                | `drain_history.py` imports it, including the drain midpoint                                                                      | Wired                   |
| Feats & selection              | `featsById` + prerequisite revalidation                                    | `feat_selection.py` reads typed records                                                                                          | Wired                   |
| Sheet totals                   | class/size/mechanics records                                               | `derived_stats.py` (41 core reads), `sheet_effects.py` typed effects                                                             | Wired; see F5           |
| Combat                         | `attack_resolution.py` pure machines                                       | maneuvers consume `combat_catalog.py` (build-time typed)                                                                         | Wired                   |
| Spellcasting                   | `magic.componentRules`, `componentProfile`, `scrollCasterLevels`           | `spellcasting.py`, `spellbooks.py` read typed records                                                                            | Wired                   |
| Encounters, conditions, injury | `condition_rules.py`, `damage_types.py` typed                              | `game_time.py` one clock; `injury.py` typed DR/energy                                                                            | Wired                   |
| Creatures & mounts             | `companions.creaturesById`, `carryingCapacity`, mount sheet builders       | `companion_sheet.py`, `vehicle_load.py`, `mount_audit.py`                                                                        | Wired                   |
| Treasure                       | `TREASURE TABLES.txt` (runtime tables) + typed `magicItemCreation.pricing` | `treasure.py` cites source lines; prices via typed-ID matching (`_stock_lookup`)                                                 | Wired; see F2, F4       |
| Tooltips & docs                | `ruleTooltips` + `corePath` pointers                                       | `tooltip_catalog.py` resolves pointers into core, no duplicated text                                                             | Wired                   |

## Part 1 — Inventory and item custody (deep dive)

**One ledger.** All custody machines mutate `state['itemsByInstanceId']` via deepcopy-and-return
(`add_item`, `move_item`, `transfer_item`, `drop_item`, `store_item`, `leave_behind`,
`replace_item_definition` in `tools/item_custody.py`); no module keeps a private inventory view.
`tools/campaign_ledger.py` is a composing facade over `item_custody`, `item_purchase`,
`item_delayed`, `loot_visibility`, `intelligent_items` and `game_time` — the machines stay
independently callable and the ledger never forks their state.

**Rules are typed, not hard-coded.** Every custody rule is read from `core['inventory']`:

- container legality and content limits: `custodyRules.containerItemIds`,
  `custodyRules.containerCapacityLb` (`_container_capacity_lb`);
- mount- and vehicle-container behaviour: `custodyRules.mountLightLoadContainerIds` resolves the
  capacity from `companions.creaturesById[*].carryingCapacity.lightLb`, and
  `custodyRules.vehicleContainerIds` marks unlimited vehicle cargo;
- equipment slots: `allocate_slots` in `tools/equipment_slots.py` reads `inventory.equipmentSlots`
  (hand/body/mount slot IDs); the slot lists in that module are the build-time generator of the
  typed record, not a second runtime home;
- purchase pricing: `purchase_rules.priceField` selects the authoritative price field and
  `item_purchase.py` quotes from `itemsById` (`quote_purchase`, `purchase_items`);
- sale pricing: `quote_sale` applies the typed `tradeRules.sale` fraction
  (`priceNumerator`/`priceDenominator`, `excludedCategories`) — the half-price rule exists once, in
  the catalogue.

**Weight: canon vs adjudication separated.** Content limits use `itemsById[*].weightLb`; an
adjudicated instance weight is an explicit `weightLbOverride` recorded on the instance and checked
(`_weight_lb`). Unknown weights raise rather than defaulting to zero. Goods weights from
`tools/treasure_weights.py` are labelled model estimates (`weightBasis`), never catalogue facts.

**Identity is typed-ID-only.** Composed campaign definitions resolve through `effective_item_core`
(`tools/composed_items.py`) by typed IDs with typed pricing at registration (`marketPriceCp` is the
recorded sale basis in `quote_sale`'s fallback comment path — never guessed).
`replace_item_definition` preserves instance identity across form/quality changes.

**Seams compose.** Checkout loans (`item_checkout.py`) run `transfer_item` on the same ledger with
clock deadlines from `game_time`; concealed grants and identification (`magic_item_grants.py`,
`loot_visibility.py`) sit on the same instances; container machines (`item_containers.py`) reuse the
custody subtree logic; summon/vehicle/mount relations reuse the same instance locations. The player
boundary is an allowlist presentation (`player_inventory`) over the same state.

Nothing in the custody cluster re-derives a price, weight, slot, or capacity. The one adjacent
re-derivation is outside the cluster: treasure-generated items reach this ledger through
`_stock_lookup` IDs (finding F4 covers their price cross-checks).

## Part 2 — Other areas, briefly

- **Canon pipeline.** Per-domain builders (`wondrous_items.py`, `magic_accessory_tables.py`,
  `item_weapon_rules.py`, `vocab_items.py`, `monster_manual.py`, `spell_components.py` and friends)
  type facts once; `organize_core.py` assembles the catalogue. The fidelity suite re-derives typed
  magic-item prices, caster levels and payloads from cited source lines on every run — intentional
  verification re-derivation (a feature, not drift).
- **Advancement.** `minimum_xp(level, track)` is the single XP-threshold computation (track
  multiplier typed); `drain_history.py` reuses it for the drain midpoint and restoration floors.
- **Sheet totals.** `derived_stats.py` reads typed class/size/mechanics records and consumes
  `active_effects` pairs from the one effects pipeline (`sheet_effects.py`, `effect_state.py`);
  encumbrance bands come from `inventory.encumbranceByBand`.
- **Spellcasting.** Component costs are extracted from prose exactly once at build time
  (`component_profile` is called only by `organize_core`); every runtime consumer
  (`spellcasting.py`, `item_creation_jobs.py`, `familiar_spell.py`) reads the typed
  `componentProfile`. Scroll caster defaults read `scrollCasterLevels`.
- **Combat.** `attack_resolution.py` is a pure shared roll machine; maneuvers read the typed combat
  catalog; `combat_maneuvers.py` composes both.
- **Conditions/injury.** `condition_rules.py` and `damage_types.py` own the typed policies;
  `encounter_conditions.py` and `injury.py` consume them; no numeric policy is inline.
- **Creatures/mounts.** Sheet builders type `carryingCapacity`; `vehicle_load.py` reads typed
  heavy-load multipliers and `pulledVehicle` payload rules.
- **Treasure.** Hoard tables are parsed from `TREASURE TABLES.txt` at runtime with source-line
  citations (their single runtime home); mundane items wire into the typed catalogue by ID
  (`_stock_lookup`); magic-item prices come from the source cells and now carry `priceCp` into the
  custody ledger (prior change set).
- **Tooltips.** `ruleTooltips` records carry `corePath` pointers resolved by `tooltip_catalog.py`
  against real helper output — no parallel display data.

## Findings (re-derivation seams)

### F1. Price-text to copper parsing existed in five places — Medium — LANDED

`magic_item_prices.price_to_cp` is now the single price-string parser (strict and lenient modes,
multi-unit, decimals), with `split_price_footnote` for footnote-marked table cells and
`PRICE_AMOUNT_PATTERN` as the shared amount/unit vocabulary. The call sites delegate:
`organize_core.copper`, `treasure._price_text_cp`, `magic_accessory_tables`' cell split, and
`spell_components`' prose amounts. One parser, one bug class.

### F2. Canon table reading was implemented twice — Medium — LANDED

`tools/canon_tables.py` now owns both readers: `heading_rows` (the generic catalogue-build reader
behind `organize_core.table`) and `block_tables` (the treasure engine's block reader, behind
`treasure._tables`). `test_canon_table_readers_agree_on_shared_tables` freezes their equivalence on
the surface they share: the wondrous-market tables of `TREASURE TABLES.txt`.

### F3. Creation price formula coefficients were typed as text and hardcoded — Medium-Low — LANDED

`item_creation_feats.FORMULA_GP_PER_SPELL_LEVEL_CASTER_LEVEL` is the one home of the 50/25/750
coefficients; `featsById[*].basePriceGpPerSpellLevelCasterLevel` types the number (and renders the
`basePriceFormula` prose from it) while `item_creation_jobs` multiplies from the typed field. The
formula-rules test pins number and prose together.

### F4. Treasure market prices and typed pricing tables were two homes — Medium-Low — LANDED

Two cross-check tests now bind the paths: every Weapon Cost1 cell against `masterworkByNameId` (74
rows) and every specific-item market cell against `specificItemsById` (54 rows). The specific tables
agree everywhere. Four ammunition rows are recorded stays, pinned by value with both citations: the
`TREASURE TABLES.txt` Weapon Cost1 bundles price masterwork at +300 plus the 50-piece base cost
(arrows 302 gp 5 sp, crossbow bolts 305 gp, sling bullets 300 gp 5 sp, shuriken 310 gp) while
`MAGICAL WEAPON TABLES.txt` lists flat totals (350 gp; shuriken 301 gp); repeating-crossbow bolts
have no typed row. Both sides are source-backed, so the discrepancy is recorded, not silently
reconciled.

### F5. The ability modifier formula was inline across the engine — Low — LANDED

`tools/ability_scores.py` owns `ability_modifier(score)`, and every previous inline
`(score - 10) // 2` site now imports it: 18 modules spanning derived stats, companions, sheets,
feats, skills, spellcasting, monsters, mounts, and item machines. None-handling and nonability
substitutions stay at the call sites, which keep their own policies.

### F6. Name normalization has three semantic variants — Low — LANDED

AGENTS.md now names the three owned shapes and their purposes and routes market-price text through
`magic_item_prices.price_to_cp`, so a fourth implementation has one place to look before it appears.

### Positive controls (no action)

- `component_profile` prose extraction is build-time-only typing; runtime reads the typed record.
- `equipment_slots` slot constants generate the typed `equipmentSlots` record; runtime reads core.
- `quote_sale` and `quote_purchase` consume typed trade/purchase rules end to end.
- The fidelity suite's source re-derivation is verification, deliberately re-reading canon each run.
- `minimum_xp`, `attack_resolution`, `game_time`, and the effects pipeline are single-home machines
  consumed by everyone.

## Relation to INTEGRATION-PASS.md

The integration pass plan pins _transaction_ seams (one ledger, one clock, one effects pipeline, one
receipt ledger, one equipment truth across machines). This audit covers the _derivation_ seams: each
fact and formula having one home. The findings above are compatible with that plan and mostly land
as small consolidations plus cross-check tests; none of them changes a mechanic.

## Limits

Module internals sampled rather than exhaustively read: `sheet_effects.py` (10.9k lines),
`wondrous_items.py` and the monster builders (build-time typing verified by pattern and by the
fidelity suites, not line by line). A second pass over those internals would extend F1/F5-style
lists but is unlikely to change the verdict.

## Verification

All findings F1–F6 landed in the same change set that updates this document:
`python3 -m unittest discover -s tools -t .` green (2,806 tests with the follow-on drift-audit
guards), `python3 tools/verify.py` passes, `python3 tools/organize_core.py --check` reports the
regenerated catalogue current, and `python3 tools/audit_docs.py` validates every name this document
cites.

## Follow-on

The companion question — _is every typed home frozen against future drift?_ — is audited in
`DRIFT-AUDIT.md`, which maps each record family to its freeze mechanism and ranks the unfrozen
surfaces.
