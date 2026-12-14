# Drift-proofing audit — 2026-12-13

Question audited: _is every typed home frozen?_ The mechanics audit established that each fact has
one home; this audit asks whether each home is pinned so a wrong number cannot land silently —
either by re-derivation from canon, by a cross-check between two source-backed paths, or by exact
value pins. Method: enumerate every typed record family in `dnd-core.json`, find the verification
that guards it, classify the guard's kind, and probe any family with no guard against its canon rows
to record today's correctness.

## Freeze taxonomy

| Kind             | Mechanism                                                         | Catches                      |
| ---------------- | ----------------------------------------------------------------- | ---------------------------- |
| Re-derivation    | a test re-parses the canon table and compares to the typed record | builder bugs and canon drift |
| Cross-check      | two independent source-backed paths compared                      | divergence between paths     |
| Prose comparison | retained text compared to the TXT baseline (`source_audit`)       | prose drift                  |
| Value pin        | exact expected numbers asserted in tests                          | builder drift only           |
| Anchor check     | the cited source line still contains the claimed text             | canon drift only             |
| Structural       | references resolve, IDs unique (`audit_core`)                     | broken wiring                |
| Behavior only    | machines exercised without asserting record values                | almost nothing factual       |
| Unfrozen         | no guard found                                                    | everything                   |

## Verdict

The engine is unusually well pinned at the top: class ladders, diseases, poisons, spell-list
membership, skill headings, creation economics and pricing tables, gear weights, and all retained
prose are re-derived from canon on every run, and the treasure/pricing paths are cross-checked
exhaustively. The drift risk sat in three unfrozen value surfaces — mundane prices, weapon/armor
base prices and weights, and typed condition/effect payloads — plus a short tail of sparsely pinned
policy tables. None of them was wrong when audited (every surface was re-checked row by row against
canon with zero mismatches); the finding was that nothing would notice if they went wrong. All
findings D1–D6 have since landed as re-derivation guards and pins, in the same change set that
updates this document.

## Freeze map (record families)

| Family                                                                          | Size          | Freeze kind                       | Evidence                                                                                                                                            |
| ------------------------------------------------------------------------------- | ------------- | --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `progression.classes` ladders                                                   | 42            | Re-derivation                     | `test_source_rederivation` re-parses every class table (BAB, saves, attacks, specials, hit die, skill points, epic bonuses)                         |
| `progression.classes` spell grids                                               | 42            | Re-derivation                     | the ladder test re-parses the 'Spells per Day' columns ('N+M' domain splits included)                                                               |
| `progression.races` / `vitalStatisticsByRaceId`                                 | 36 / 6        | Re-derivation (vitals) + behavior | vital-statistics rows re-parsed from `VITAL STATISTICS.txt`; race helpers exercised; mirrors structurally banned                                    |
| `skills.skills` headings                                                        | 36            | Re-derivation                     | every skill's heading flags re-parsed                                                                                                               |
| `skills.synergies` / `animalTraining`                                           | 29 / 13       | Re-derivation                     | synergy ranks/bonuses parsed from each record's audited `text`; trick and purpose costs re-parsed from SKILLS.txt blocks                            |
| `magic.spells` membership                                                       | 611           | Re-derivation                     | all spells matched to class and domain lines                                                                                                        |
| `magic.spells` prose                                                            | 611           | Prose comparison                  | `source_audit` vs `SPELLBOOK.txt`                                                                                                                   |
| `magic.domains`                                                                 | 39            | Prose + behavior                  | prerequisites re-checked by domain tests against canon                                                                                              |
| `magic.metamagicByFeatId`, `spellRecoveryByClassId`, `castingPoliciesByClassId` | 10 / 11 / 5   | Re-derivation + pins              | slot costs parsed from feat prose; recovery profiles from the `TIMING.txt` table with prose-profile cross-checks; casting policies behaviour-tested |
| `magic.dailySlotRules`                                                          | 3             | Re-derivation + policy            | epic base-slot caps parsed from each epic class's Spells line; pools/basis are policy strings consumed by `slot_budget`                             |
| `effects.diseases` / `poisons`                                                  | 10 / 34       | Re-derivation                     | tables and type prose re-parsed                                                                                                                     |
| `effects.conditions` payloads                                                   | 38            | Pins + prose bridges              | every numeric payload leaf pinned (82 values, `test_condition_payloads`); dice and outcome ranges bridged to the audited `desc`                     |
| `effects.spellEffectsBySpellId`                                                 | 611           | Behavior-heavy (remaining gap)    | 71 suites exercise effects; payload numbers not re-derived from spell text (see D3)                                                                 |
| `characterOptions.traitsById` / `flawsById`                                     | 35 / 13       | Prose + pins                      | Special-line gates asserted against canon prose verbatim                                                                                            |
| `mechanics.timing`                                                              | 18            | Value pins                        | turn contract pinned to `TIMING.txt` numbers                                                                                                        |
| `mechanics.sizeCategoriesById`                                                  | 9             | Re-derivation                     | every size row re-parsed from its anchored `RULES.txt` line (space, reach, modifiers, carry multipliers)                                            |
| `mechanics.negativeLevels` / `levelLoss` / `injury`                             | 12 / 6 / 8    | Pins + behavior                   | drain/injury tests assert canon numbers; `test_injury` reads canon                                                                                  |
| `mechanics.rules` anchors                                                       | 51            | Anchor checks                     | `SharedRulesAnchorTest` resolves every anchor and re-derives the bonus-spell table                                                                  |
| `feats.byId`                                                                    | 129           | Prose + behavior                  | benefit text compared; prerequisites exercised by selection tests                                                                                   |
| `inventory.itemsById` gear weights                                              | ~500          | Re-derivation                     | `test_mundane_weights_match_source` re-parses `MUNDANE ITEMS.txt` weights                                                                           |
| `inventory.itemsById` gear prices                                               | ~500          | Re-derivation                     | `test_mundane_prices_match_source` re-parses the price column through `price_to_cp` (D1)                                                            |
| `inventory.itemsById` weapon/armor prices + weights                             | 98 anchored   | Re-derivation                     | `test_weapon_armor_costs_and_weights_match_source` re-parses cost and weight columns (D2)                                                           |
| `inventory.magicItemCreation.pricing`                                           | 5 tables      | Re-derivation + cross-check       | `test_magic_item_fidelity` + `audit_magic_prices`; treasure cross-checks                                                                            |
| `inventory.magicAccessoryTables` / `wondrousItemTables` prices                  | ~700 rows     | Re-derivation                     | typed prices checked against cited source lines; scroll tests pin price composition                                                                 |
| `inventory.custodyRules` / `tradeRules` / `purchaseRules` / `equipmentSlots`    | 7 / 2 / 2 / 7 | Value pins                        | custody/checkout tests pin sale fraction (half price), container limits (100 lb chest), mount light loads (300 lb), slot behaviour                  |
| `inventory.carryingCapacity` / `packAnimalsById`                                | 29 / 6        | Value pins                        | capacity bands and per-animal limits pinned explicitly                                                                                              |
| `companions.creaturesById`                                                      | 80            | Anchor + pins                     | every creature's cited line re-checked; `srd_audit`/`mount_audit` re-derive sheet stats                                                             |
| `companions.summon*` / `outsiders` / `animals`                                  | ~130          | Anchor + audit                    | `srd_audit` covers the stat files; summon lists audited                                                                                             |
| `ruleTooltips`                                                                  | 37,452        | Structural                        | every `corePath` pointer resolves; bindings tested against helper output                                                                            |
| `sources` registry                                                              | 123 files     | Structural                        | stale-source, duplicate-ID and key-mismatch flags in `audit_core`                                                                                   |

## Findings

### D1. Mundane gear prices have no freeze — Medium-High (LANDED)

`test_mundane_weights_match_source` re-derives every gear `weightLb` from `MUNDANE ITEMS.txt` column
4 — and skips column 3 (Price). The typed `priceCp` for roughly 500 gear rows rests on the builder
and two hand pins (a dagger's sale price, a mule's 800 cp). This audit re-derived all 507 anchored
gear prices from the price column: **0 mismatches**. **LANDED** — `test_mundane_prices_match_source`
compares `priceCp` to the same row's price cell parsed through `price_to_cp` (the column is
denominated in gold pieces, so the cell parses with its unit appended).

### D2. Weapon and armor base prices and weights have no freeze — Medium-High (LANDED)

The F4 cross-checks froze the masterwork _totals_ and specific-item prices. The base `priceCp` and
`weightLb` on the 98 weapon/armor/shield entries anchored to `WEAPONS.txt` and `ARMOR.txt` have only
hand pins (`weapon:dart`, `armor:full-plate`). This audit re-derived all 98 rows (cost and weight
columns): **0 mismatches**. **LANDED** — `test_weapon_armor_costs_and_weights_match_source`
re-derives every anchored row, asserts the canon 'special'/'—' cases priceless, and pins the 98-row
count so a silent gap fails.

### D3. Typed condition and spell-effect payloads are not tied to their prose — Medium (CONDITIONS LANDED)

Condition records carry both the canon `desc` prose (held honest by `source_audit`) and a typed
`mechanics` payload — `blown-away` describes "1d4 x 10 feet" and types `distanceDice: 1d4`,
`feetPerUnit: 10`. Nothing asserts the payload against the prose or the source line: a mapping bug
in the builders, or an edit of a payload value, survives every gate. The same shape applies to
`spellEffectsBySpellId` payloads, which are exercised by 71 behaviour suites but never re-derived
from spell text. **LANDED for conditions** — `tools/test_condition_payloads.py` pins every numeric
payload leaf (82 values, coverage-enforced: an unpinned number fails), bridges each dice string to
the audited `desc` ('1d100' is canon's 'd%'), and bridges behaviour outcome ranges to the ranges the
description spells out. The `spellEffectsBySpellId` half of the finding remains behaviour-frozen
only; extending the freeze there is future work.

### D4. Size category values are sparsely pinned — Medium-Low (LANDED)

`mechanics.sizeCategoriesById` (space, reach, AC/attack modifiers, skill modifiers for nine sizes)
had two or three asserted values; the rest was builder-only. **LANDED** —
`SizeCategoryRederivationTest` re-parses every size row from its anchored `RULES.txt` line (the
U+2013/2212 dash forms included).

### D5. Spell-per-day grids are skipped by the ladder re-derivation — Medium-Low (LANDED)

`ClassProgressionLadderRederivationTest.parse_table` explicitly skips the spell-level sub-header
rows, so the per-class slot grids behind `auxTables` were builder-only; a handful of `slot_budget`
outcome pins were the only guards. **LANDED** — the ladder test now maps the 'Spells per Day' column
group from the sub-header and re-derives every grid (200 rows across 11 caster classes), including
the cleric's 'N+M' regular/domain splits; a coverage pin counts the 11 grids.

### D6. Policy constants with sparse pins — Low (LANDED)

`magic.dailySlotRules` epic caps, `metamagicByFeatId` cost levels, `spellRecoveryByClassId`,
`skills.synergies`, `skills.animalTraining`, `vitalStatisticsByRaceId` each had one to three
asserting tests. **LANDED** — every family got a re-derivation loop in
`tools/test_source_rederivation.py`: metamagic slot increases parsed from the feat benefit prose
("uses up a spell slot N levels higher"), epic caps from their source lines ("does not increase
after 20th level"), recovery profiles from the `TIMING.txt` table (assassin→bard and
magewright→wizard prose profiles cross-checked, adept/blackguard pinned to the cleric profile, the
recent-use window parsed once for all 11), synergy ranks/bonuses parsed from each record's audited
`text`, trick/purpose DCs and weeks from their `SKILLS.txt` blocks (the synthetic `attack-all` trick
pinned), and vital statistics from their `VITAL STATISTICS.txt` rows (ages, aging effects,
height/weight, class columns).

## Positive controls (the freeze machinery to copy)

- `test_source_rederivation.py` — the re-derivation pattern: re-parse the canon table, compare row
  by row (classes, diseases, poisons, spell lists, skills).
- `test_magic_item_fidelity.py` — creation economics and pricing tables re-derived from cited lines;
  `audit_magic_prices` re-checks explicit price/cost pairs independently of the quote machinery.
- `test_organize_core.py` — anchored re-derivation (`test_mundane_weights_match_source`),
  capacity-limit pins, and the anti-mirroring structural checks.
- The F4 cross-checks in `tools/test_treasure.py` — two source-backed paths pinned to agreement,
  with genuine canon conflicts recorded as stays rather than reconciled.
- `source_audit` prose comparison and `audit_core` structural/reference integrity, both in the
  `verify.py` gate.

## Recommendations, in order — all landed

1. D1 and D2 re-derivations (the audit's row probes became the tests).
2. D5 slot-grid columns into the ladder re-derivation.
3. D3 payload pins plus prose bridges for condition mechanics.
4. D4 and D6 table-level freezes — the tables all proved parseable, so the recommended pin loops
   landed as the stronger re-derivation wherever prose supports it.

Remaining after this landing: the `spellEffectsBySpellId` payload freeze (D3's second half) — the
one large family whose numeric values are still held by behaviour tests alone.

## Limits

Verification _presence_ was audited; the fidelity suites' internal completeness (e.g. every column
of every class table the ladder test maps) was read for the ladder and price suites only.
`spellEffectsBySpellId` payload semantics were sampled, not exhaustively compared to spell prose —
the landed freeze pins conditions, not a full semantic parity proof.

## Verification

Each re-derivation was probe-validated before it landed: all 507 anchored gear prices and all 98
anchored weapon/armor price+weight rows matched their canon rows (6 weapon/armor cost cells are
non-numeric by canon — '—' and 'special' — and are asserted priceless), 200 spell-grid rows matched
the 'N+M' grammar across the 11 caster classes, and the metamagic, cap, recovery, synergy, training
and vital-statistics sweeps matched every record. The guards land as 15 tests:
`test_mundane_prices_match_source`, `test_weapon_armor_costs_and_weights_match_source`, the three
`test_condition_payloads` tests, the ladder test's grid comparisons and coverage pin,
`MetamagicSlotIncreaseRederivationTest`, `EpicSlotCapRederivationTest`,
`SpellRecoveryProfileRederivationTest`, `SizeCategoryRederivationTest`,
`VitalStatisticsRederivationTest`, `SynergyBonusRederivationTest`, and
`HandleAnimalTrainingRederivationTest`. `python3 tools/verify.py` passes: 2,806 tests.
