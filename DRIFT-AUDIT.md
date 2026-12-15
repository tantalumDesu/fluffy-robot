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

| Family                                                                          | Size          | Freeze kind                       | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------------------------------- | ------------- | --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `progression.classes` ladders                                                   | 42            | Re-derivation                     | `test_source_rederivation` re-parses every class table (BAB, saves, attacks, specials, hit die, skill points, epic bonuses)                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `progression.classes` spell grids                                               | 42            | Re-derivation                     | the ladder test re-parses the 'Spells per Day' columns ('N+M' domain splits included)                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `progression.races` / `vitalStatisticsByRaceId`                                 | 36 / 6        | Re-derivation (vitals) + behavior | vital-statistics rows re-parsed from `VITAL STATISTICS.txt`; race helpers exercised; mirrors structurally banned                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `skills.skills` headings                                                        | 37            | Re-derivation                     | every skill's heading flags re-parsed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `skills.synergies` / `animalTraining`                                           | 29 / 13       | Re-derivation                     | synergy ranks/bonuses parsed from each record's audited `text`; trick and purpose costs re-parsed from SKILLS.txt blocks                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `magic.spells` membership                                                       | 611           | Re-derivation                     | all spells matched to class and domain lines                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `magic.spells` prose                                                            | 611           | Prose comparison                  | `source_audit` vs `SPELLBOOK.txt`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `magic.domains`                                                                 | 39            | Prose + behavior                  | prerequisites re-checked by domain tests against canon                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `magic.metamagicByFeatId`, `spellRecoveryByClassId`, `castingPoliciesByClassId` | 10 / 11 / 5   | Re-derivation + pins              | slot costs parsed from feat prose; recovery profiles from the `TIMING.txt` table with prose-profile cross-checks; casting policies behaviour-tested                                                                                                                                                                                                                                                                                                                                                                                                       |
| `magic.dailySlotRules`                                                          | 3             | Re-derivation + policy            | epic base-slot caps parsed from each epic class's Spells line; pools/basis are policy strings consumed by `slot_budget`                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `effects.diseases` / `poisons`                                                  | 10 / 34       | Re-derivation                     | tables and type prose re-parsed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `effects.conditions` payloads                                                   | 38            | Pins + prose bridges              | every numeric payload leaf pinned (82 values, `test_condition_payloads`); dice and outcome ranges bridged to the audited `desc`; label strings pinned (367)                                                                                                                                                                                                                                                                                                                                                                                               |
| `effects.spellEffectsBySpellId`                                                 | 611           | Pins + prose bridges              | every numeric payload leaf pinned (1,740 values, `test_spell_effect_payloads`); dice bridged to each spell's canon block via `spell_blocks`; prose strings canon-bridged or pinned; label strings pinned (8,584)                                                                                                                                                                                                                                                                                                                                          |
| `companions.monstersById` stat lines                                            | 479           | Arithmetic re-derivation + pins   | initiative, grapple, armor-class total/touch/flat-footed, and hit points re-derived (`test_monster_arithmetic`); 31 deviating published figures pinned with citations (BESTIARY-AUDIT.md)                                                                                                                                                                                                                                                                                                                                                                 |
| `progression.races` traits                                                      | 36            | Text bridges                      | every trait-mechanics number bridged to the trait's own text (`test_bestiary_bridges`); inheritance composes                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `companions.templateCatalogue` stats                                            | 183           | Raw bridge                        | every `stats.parsed` number bridged to the template's `stats.raw` (`test_bestiary_bridges`)                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `progression.classes` tables and abilities                                      | 42            | Arithmetic re-derivation + pins   | BAB/saves re-derived from the rate vocabulary, attack-list convention, and ability references (`test_class_progression`); 66 unrolled progression scalars pinned (ABILITIES-AUDIT.md)                                                                                                                                                                                                                                                                                                                                                                     |
| `companions.monstersById` special abilities                                     | 1,405         | Derivations + text bridges        | breath-weapon DCs and spell-DC formula bases re-derived; kinds, spell-like details, and spells-known bridged to each entry's text (`test_creature_abilities`); 2 printed DC figures pinned                                                                                                                                                                                                                                                                                                                                                                |
| `inventory.magicItemCreation` policy and prices                                 | 85 + 20 + 54  | Arithmetic re-derivation + pins   | crafting ratios pinned to the canon policy, weapon/armor ladders re-derived, property prices bridged to their cited table cells (`test_magic_item_arithmetic`); 8 printed price conflicts pinned (MAGIC-ITEM-AUDIT.md)                                                                                                                                                                                                                                                                                                                                    |
| `characterOptions.traitsById` / `flawsById`                                     | 35 / 13       | Prose + pins                      | Special-line gates asserted against canon prose verbatim                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `mechanics.timing`                                                              | 18            | Value pins                        | turn contract pinned to `TIMING.txt` numbers                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `mechanics.sizeCategoriesById`                                                  | 9             | Re-derivation                     | every size row re-parsed from its anchored `RULES.txt` line (space, reach, modifiers, carry multipliers)                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `mechanics.negativeLevels` / `levelLoss` / `injury`                             | 12 / 6 / 8    | Pins + behavior                   | drain/injury tests assert canon numbers; `test_injury` reads canon                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `mechanics.rules` anchors                                                       | 51            | Anchor checks                     | `SharedRulesAnchorTest` resolves every anchor and re-derives the bonus-spell table                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `feats.byId`                                                                    | 283           | Prose + behavior                  | 2026-12-15 epic feats intake (+141; 13 earlier epic keeps byte-pinned); 2026-12-15 monster/nonepic intake (+13; 11 overlaps adjudicated - 10 kept, Improved Counterspell adopted); benefit text compared; prerequisites exercised by selection tests and the prerequisite grammar                                                                                                                                                                                                                                                                         |
| `inventory.itemsById` gear weights                                              | ~500          | Re-derivation                     | `test_mundane_weights_match_source` re-parses `MUNDANE ITEMS.txt` weights                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `inventory.itemsById` gear prices                                               | ~500          | Re-derivation                     | `test_mundane_prices_match_source` re-parses the price column through `price_to_cp` (D1)                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `treasure` roll tables and spell subtables                                      | 35 + 20 + 10  | Re-derivation + pins              | typed at build by `treasure_tables.py`; `test_typed_treasure_section_matches_the_canon_corpus` re-parses `TREASURE TABLES.txt`; the cell-to-price bridge pins each rolled row (D1); baked catalogue matches, scroll-stock joins, and per-design goods calibrations re-pinned against the reference matcher in `treasure_resolution.py` (D2); `test_typed_goods_catalogue_matches_the_intake_sidecar` bridges `treasure.goodsCatalogue` to the `tools/treasure_goods.json` intake; `test_core_first_boundary` keeps runtime off the corpus and the sidecar |
| `mechanics.scrollActivationRules`                                               | 7 + 5         | Re-derivation + pins              | typed at build from `SCROLLS STAVES AND WANDS.txt` and `SKILLS.txt`; `test_mishap_table_is_the_transcribed_seven` bridges the mishap texts to the canon paragraphs and pins the DCs (D1)                                                                                                                                                                                                                                                                                                                                                                  |
| `mechanics.objectHitPointsByTypeId`                                             | 16 + 1        | Re-derivation + pins              | typed at build from the hardness/hit-points table in `SPECIAL ATTACKS.txt`; the sunder tests pin hardness and size-scaled hit points to the printed figures (D1)                                                                                                                                                                                                                                                                                                                                                                                          |
| `inventory.itemsById` weapon/armor prices + weights                             | 98 anchored   | Re-derivation                     | `test_weapon_armor_costs_and_weights_match_source` re-parses cost and weight columns (D2)                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `inventory.magicItemCreation.pricing`                                           | 5 tables      | Re-derivation + cross-check       | `test_magic_item_fidelity` + `audit_magic_prices`; treasure cross-checks                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `inventory.magicAccessoryTables` / `wondrousItemTables` prices                  | ~700 rows     | Re-derivation                     | typed prices checked against cited source lines; scroll tests pin price composition                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `inventory.custodyRules` / `tradeRules` / `purchaseRules` / `equipmentSlots`    | 7 / 2 / 2 / 7 | Value pins                        | custody/checkout tests pin sale fraction (half price), container limits (100 lb chest), mount light loads (300 lb), slot behaviour                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `inventory.carryingCapacity` / `packAnimalsById`                                | 29 / 6        | Value pins                        | capacity bands and per-animal limits pinned explicitly                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `companions.creaturesById`                                                      | 80            | Anchor + pins                     | every creature's cited line re-checked; `srd_audit`/`mount_audit` re-derive sheet stats                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `companions.summon*` / `outsiders` / `animals`                                  | ~130          | Anchor + audit                    | `srd_audit` covers the stat files; summon lists audited                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `ruleTooltips`                                                                  | 37,452        | Structural                        | every `corePath` pointer resolves; bindings tested against helper output                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `sources` registry                                                              | 123 files     | Structural                        | stale-source, duplicate-ID and key-mismatch flags in `audit_core`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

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

### D3. Typed condition and spell-effect payloads are not tied to their prose — Medium (LANDED)

Condition records carry both the canon `desc` prose (held honest by `source_audit`) and a typed
`mechanics` payload — `blown-away` describes "1d4 x 10 feet" and types `distanceDice: 1d4`,
`feetPerUnit: 10`. Nothing asserts the payload against the prose or the source line: a mapping bug
in the builders, or an edit of a payload value, survives every gate. The same shape applies to
`spellEffectsBySpellId` payloads, which are exercised by 71 behaviour suites but never re-derived
from spell text. **LANDED for both families** — `tools/test_condition_payloads.py` pins every
numeric payload leaf (82 values, coverage-enforced: an unpinned number fails), bridges each dice
string to the audited `desc` ('1d100' is canon's 'd%'), and bridges behaviour outcome ranges to the
ranges the description spells out; `tools/test_spell_effect_payloads.py` pins all 1,740 numeric
spell-effect leaves and bridges every dice string to the spell's own canon block (stat lines
included) via the `spell_blocks` reader. Landing the second half surfaced two genuine payload
errors, both fixed against the canon block: sympathetic vibration dealt typed `2d6` where
`SPELLBOOK.txt` says "2d10 points of damage per round", and glitterdust's blinding carried a stray
`1d4`-round duration where the canon block says "for the duration of the spell" with Duration: 1
round/level. A post-pin correctness pass then re-checked every pinned number against its canon text
(see Verification): all 1,740 spell-effect and 82 condition values are canon-consistent.
Prose-valued payload strings are frozen too: each must either appear in the canon root (342 quotes)
or sit in the pinned builder-text exception table (335 values), so quote drift and builder-note
edits both fail closed. The remaining label, slug, and raw-stat strings are coverage-pinned (8,584
spell-effect and 367 condition values), closing the last value surface.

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
3. D3 payload pins plus prose bridges for condition mechanics — extended to the spell-effect
   payloads, closing the audit's one remaining surface.
4. D4 and D6 table-level freezes — the tables all proved parseable, so the recommended pin loops
   landed as the stronger re-derivation wherever prose supports it.

Nothing remains unfrozen: every numeric payload family is pinned or re-derived, and the payload
sweeps' own probes found and fixed two genuine spell-effect errors (see D3).

## Limits

Verification _presence_ was audited; the fidelity suites' internal completeness (e.g. every column
of every class table the ladder test maps) was read for the ladder and price suites only. The
payload freezes pin values and bridge dice to canon text — they freeze what is typed, not whether
each typed operation is the right model of its prose; semantic parity remains the behaviour suites'
job. Within the payloads, the freeze now covers every value surface: numeric leaves, dice strings,
prose-valued strings (a canon-quotes bridge plus pinned builder exceptions, because those strings
mix canon quotes, paraphrases, and caller-side guidance in one bag), and the remaining label, slug,
and raw-stat strings (coverage-pinned tables for both families).

## Verification

Each re-derivation was probe-validated before it landed: all 507 anchored gear prices and all 98
anchored weapon/armor price+weight rows matched their canon rows (6 weapon/armor cost cells are
non-numeric by canon — '—' and 'special' — and are asserted priceless), 200 spell-grid rows matched
the 'N+M' grammar across the 11 caster classes, and the metamagic, cap, recovery, synergy, training
and vital-statistics sweeps matched every record. The first landing added 15 tests:
`test_mundane_prices_match_source`, `test_weapon_armor_costs_and_weights_match_source`, the three
`test_condition_payloads` tests, the ladder test's grid comparisons and coverage pin,
`MetamagicSlotIncreaseRederivationTest`, `EpicSlotCapRederivationTest`,
`SpellRecoveryProfileRederivationTest`, `SizeCategoryRederivationTest`,
`VitalStatisticsRederivationTest`, `SynergyBonusRederivationTest`, and
`HandleAnimalTrainingRederivationTest`. The D3 extension added `tools/test_spell_effect_payloads.py`
— 1,740 coverage-enforced pins and a dice-to-canon-block bridge over all 247 typed dice (the
pre-landing sweep found the sympathetic-vibration and glitterdust errors recorded above; the
corrected payload is what the pins freeze).

The pinned values were then verified, not just frozen: every one of the 1,740 spell-effect and 82
condition numeric leaves was checked against its canon text (token/word presence against the canon
block, with dash and thousands-separator folding). The 28 spell-effect and 7 condition residues were
reviewed one by one and all are canon-consistent — inverted phrasings ("less than 6 HD" pins
`hitDiceMaximum: 5`), structural zeros in `caster-level-steps` scaling records, semantic constants
("descend at double speed" pins `descentSpeedMultiplier: 2`; "halve the initiative penalty" pins
`numericDivisor: 2`; "1 min./level" pins `durationRoundsPerCasterLevel: 10`; "5th through 10th
Rounds" pins the storm schedule's `[5..10]`), cross-block inheritance (acid fog's sight/speed values
live in solid fog's text, which the spell says it adds to), and derived constants (wall of thorns'
two 5-ft half-segments per 10-ft cube/level; pinned's defence numbers live in the `CONDITIONS.txt`
campaign ruling and the `COMBAT MODIFIERS.txt` rows). Zero discrepancies remain. The prose-string
sweep covered the 752 prose-valued payload strings: 342 are canon text verbatim and bridge to the
corpus, and the 335 unique builder-authored values (410 occurrences) are pinned as deliberate
exceptions with coverage enforcement. The label-string freeze pins the remaining 8,584 spell-effect
and 367 condition string values with exact coverage.

`python3 tools/verify.py` passes: 2,811 tests.
