# Treasure engine audit

## Inventory weight projection

Generated item entries expose `weightLb` where a canonical base-item record provides one, with
`weightSourceItemId` identifying that record. Enchanted weapons and armor use their base equipment
weight; their enhancements do not silently change encumbrance.

Gem and art treasure entries now expose an estimated `weightLb` and a `weightBasis` record. This is
an engine-side estimate, not a new canon fact. Unknown sizes, materials or forms stay `null` with an
explicit reason; zero is never used as a substitute. The solid-gold idol remains exactly 10 lb from
`TREASURE TABLES.txt:176`. The other weights use these transparent conventions:

- Gems use the generator's Small/Medium/Large size roll as a round-brilliant equivalent diameter of
  0.25/0.5/1 inch. Weight is sphere volume times a rounded typical mineral density. Named materials
  resolve through the explicit family table in `tools/treasure_weights.py`; an unrecognized stone
  stays unknown. Quality affects appraisal only, not physical mass.
- Art designs resolve to a solid-equivalent volume profile for their physical form. The profile and
  an effective material density are listed in `weightBasis`. The selected primary material
  determines the modeled body density; separately rolled decorative materials do not replace it. For
  example, ceremonial daggers select a construction-appropriate primary material and roll hilt
  treatment separately. Profiles are approximations, not measured dimensions, and should be replaced
  by an adjudicated value when precision matters. Designs whose purpose is explicitly unknown have
  no form profile and remain `null`.
- Every generated estimate carries model ID `treasure-goods-physical-estimate-v1`, method, material,
  size/profile and provenance. `weightSourceItemId` remains `null` for goods because no catalogue
  item definition is being claimed.

The DM `treasure-good` tooltip displays weight and available basis fields. A DM can still provide an
adjudicated instance weight through `add_item(..., weight_lb=...)`; the override affects carried
load and container capacity without modifying the shared catalogue. Unknown weights remain
fail-closed for container capacity checks.

## Goods appraisal

`TREASURE TABLES.txt:163–183` supplies the original percentile brackets, base dice and means.
[The generator catalogue](tools/treasure_goods.json) expands the examples for play; it is not a
second price list. Each find independently selects one of 20 gem entries or 20 art designs in its
own bracket, uniformly with replacement. Each gem rolls quality and size independently. Multiply the
base value by both factors. For a 100 gp base, a small flawless gem is worth 120 gp (100 × 0.60 ×
2), while a large rough one is worth 70 gp (100 × 1.40 × 0.50). All 15 combinations are possible for
every gem.

| Size d100 | Chance | Size   | Price multiplier |
| --------- | ------ | ------ | ---------------- |
| 01–25     | 25%    | Small  | 0.60             |
| 26–75     | 50%    | Medium | 1.00             |
| 76–100    | 25%    | Large  | 1.40             |

| Quality d100 | Chance | Quality         | Price multiplier |
| ------------ | ------ | --------------- | ---------------- |
| 01–10        | 10%    | Rough           | 0.50             |
| 11–30        | 20%    | Included        | 0.75             |
| 31–75        | 45%    | Clean           | 1.00             |
| 76–95        | 20%    | Nearly flawless | 1.25             |
| 96–100       | 5%     | Flawless        | 2.00             |

### Describing a find

`baseName` is the object before appraisal details. `name` includes the rolled traits in words.
`description` is prose for reading aloud. It describes visible signs such as frayed hems, worn
metalwork or a flaw in a stone. The `treasure-good` DM tooltip shows the name, description and final
gp value. The underlying factors remain available in the structured result only. Rendering uses no
extra rolls.

### Art appraisal

The 12 art brackets retain their original ranges, dice and means. Each has 20 designs (240 total),
including cultural and ancient finds. The half-orcish belt appears in both of the first two
brackets; the second version has a braided keeper. These are generator examples, not new canonical
inventory items. An unknown script, maker or function remains unknown.

Every art design in `tools/treasure_goods.json` has a `primaryMaterialsByCategory` mapping (240
mappings total); 47 designs also have independent `decorativeMaterials` pools. These are
construction-appropriate primary-material possibilities, not a re-labelling of every named variant
in the original prose. The generator first chooses uniformly among the categories assigned to that
design, then rolls one of that category's concrete materials by per-material weights. Weights
express plausibility for that design: the documented `default_weight` policy in
`tools/treasure_materials.py` makes common materials outroll premium ones, and the rules-derived
exotic materials — mithral, adamantine, darkwood, dragonbone, dragon ivory, dragonhide, dragon scale
and phase spider silk — are rare options on suitable designs. The catalogue is campaign agnostic: it
borrows rules vocabulary (the DMG special materials, dragon craft, core monsters), not anything with
a firm campaign identity. The rolled concrete primary material carries the modeled appraisal
multiplier and effective density used by weight estimates. Category assignments, weights and
concrete-material value factors are engine assumptions, not canon statements; they are explicitly
inspectable in `tools/treasure_goods.json`, and every concrete material is registered with an
explicit category and appraisal percent in `tools/treasure_materials.py` (so variant labels such as
"diamond-set platinum" appraise above plain platinum instead of falling back to a keyword guess).
Registry percents run from 0.80 (sun-dried clay) to 2.25 (mithral).

Designs with a `decorativeMaterials` pool roll that detail independently of the primary material;
for example, a dagger's blade/body and hilt treatment are distinct. This decorative roll describes
the object and is not treated as its structural material. The decoration profile separately
constrains embellishments: a tapestry gets an edging or border, not metal chasing. Material,
decoration and embellishment are distinct appraisal axes; the specific decorative material does not
overwrite the primary-material value or weight basis.

| d100 roll | Meaning                                                                    | Result fields                                                 |
| --------- | -------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1–N       | Choose category from this design's assigned categories                     | `materialCategoryId`, `materialCategoryRoll`                  |
| 1–M       | Choose concrete primary material in that category by weight                | `material`, `materialRoll`, `materialRollTotal`, `detailRoll` |
| 1–K       | If present, choose separate decorative material                            | `decorativeMaterial`, `decorativeMaterialRoll`                |
| 1–100     | Roll compatible embellishment, craftsmanship and condition where not fixed | corresponding trait and `Roll` fields                         |

| Craftsmanship d100 | Grade       | Factor | Condition d100 | State    | Factor |
| ------------------ | ----------- | ------ | -------------- | -------- | ------ |
| 01–05              | Crude       | 0.50   | 01–05          | Damaged  | 0.50   |
| 06–25              | Ordinary    | 0.75   | 06–20          | Worn     | 0.75   |
| 26–75              | Fine        | 1.00   | 21–75          | Intact   | 1.00   |
| 76–95              | Exceptional | 1.25   | 76–100         | Pristine | 1.25   |
| 96–100             | Masterpiece | 1.50   | —              | —        | —      |

On category-based designs the detail order is category, concrete primary material, optional
decorative material, embellishment, craftsmanship, then condition. Designs with fixed craftsmanship
or condition use a factor of 1 and consume no roll for that axis. Legacy catalogue-compatible art
entries without category mappings retain their original material percentile table. Appraisal factors
are multiplied as exact percentages — the material factor as a calibrated fraction — and the final
price is rounded once to the nearest copper, half up. This is not a weight-based salvage
calculation; no melt-value floor or resale discount is applied.

Material factors are model choices, and the calibration keeps the neutral-mean guarantee per design:
the effective material multiplier is the raw registry percent divided by the design's expected raw
percent (`expected_material_percent` in `tools/treasure_materials.py`), so every design's expected
multiplier is exactly 1 and expected appraisals stay paced to the bracket's base dice. Individual
appraisals can still move well outside the base-dice range. Embellishment, craftsmanship and
condition keep their separate factors. `roll` identifies the source bracket; `entryRoll` selects the
entry; `materialCategoryRoll` and `materialRoll` record the two primary-material draws
(`materialRoll` runs over the category's total weight); `materialPercent`,
`materialCalibrationPercent` and `materialMultiplier` expose the raw registry percent, the design's
expected raw percent and the effective mean-preserving factor; `detailRoll` aliases the concrete
material roll on category-based art (and remains the legacy material percentile roll otherwise).
`sizeRoll` applies only to gems. All detail draws occur after all base and equipment rolls,
including extra major items. Starting a preview with the same seed preserves its base rolls and
equipment; reusing one RNG across successive previews consumes additional draws.

## Remediation status

The original audit below describes commit `3f81a2b8`, **before** the fixes. Its line numbers,
outputs and test failures are historical. The preview still makes no ledger changes.

| Finding               | Current behavior                                                                                                                                                                                                                                                                                                            |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Catalogue identity | Lookup is restricted to the rolled catalogue and wondrous tier. All 300 wand rolls return wand IDs and matching prices, including Daze Monster.                                                                                                                                                                             |
| 2. Levels 21–30       | Padded cells parse correctly. All ten counts and actual additions are tested, including empty base loot and mixed tiers.                                                                                                                                                                                                    |
| 3. Abilities          | The final type selects the ability table. Nested directives are bounded, duplicate weapon abilities and damage-type violations reroll, and weapon bonuses cannot exceed +10. Special abilities still require DM review for compatibility, variants and final price. Double weapons and unresolved enhancements are flagged. |
| 4. Prices             | Simple enhancements include the masterwork price, including silver. Specific equipment uses the selected leaf price. Unresolved equipment totals are null.                                                                                                                                                                  |
| 5. Scrolls            | Grouped spells expose each canonical alternative. Major rolls 86–95 select 8th level and 96–100 select 9th.                                                                                                                                                                                                                 |
| 6. Shields            | Both parent modifier and leaf citation are preserved.                                                                                                                                                                                                                                                                       |

### Price and identity checks

- The staff of fire is 28,500 gp (`SCROLLS STAVES AND WANDS.txt:161`). The lesser, standard and
  greater strands are 9,600, 25,800 and 95,800 gp (`WONDROUS ITEMS.txt:1174`). The generator checks
  the catalogue against each labelled prose price.
- The druid's vestment is 10,000 gp in both `WONDROUS ITEMS.txt:1212` and the medium treasure row.
  The superseded minor 3,750 gp listing is retained as evidence, not a second price.
- The manual's heading is “Quickness in Action” (`WONDROUS ITEMS.txt:850`). The lookup preserves
  each +1 to +5 bonus and the build checks each corresponding price. The shrouds have their own
  description and price at lines 1111–1113. Daze Monster uses the wand row at
  `TREASURE TABLES.txt:1797` and the normal wand spell linker, not the scroll catalogue.

The 300 wondrous percentile slots match 300 distinct definitions. The market catalogue also contains
the talisman of the sphere, which has no treasure roll. It remains outside the random pool.

The standalone Ring of Meld into Stone (27,000 gp) resolves on medium ring rolls 96–98 and major
rolls 33–36. It uses the adapted spell description and never grants elemental command powers.

### What still needs review

Check `followUpRequired` on the whole preview, then `followUpReason` on each flagged item. The
treasure table's wording and listed price remain visible even if a catalogue link is withheld. In
particular:

- Grouped potion/oil and alignment choices require selection from `itemChoices`.
- Shrouds of disintegration resolve to the 6,600 gp item. Their use remains reference-only.
- Review special-ability compatibility and any remaining choices before granting gear. The order of
  dice used for special abilities has changed; a previous seed can yield a different preview.

Run `python -m unittest tools.test_treasure` to reproduce the regression checks.

## Original audit at `3f81a2b8`

The baseline review compared `tools/treasure.py` with `TREASURE TABLES.txt`, `dnd-core.json` and the
README preview contract. The source file on disk matched the committed bytes, including cell
padding. The following findings and replay instructions refer to that baseline only.

### High priority

1. **Wands resolve to other item categories** (`_core_item`, lines 32–47; `_magic_item`, lines
   630–637). The first normalized name wins across accessory tables. Minor `[82, 1]` rolls a 375 gp
   Detect magic wand (source line 1778) but returns `magic:arcane-scrolls:0:detect-magic`,
   `priceCp: 1250` and `priceText: 12 gp 5 sp`. Limit lookup to the rolled catalogue and variant;
   flag missing or ambiguous matches instead of borrowing another category's ID or price.

   | Wand tier | Category roll | Wand IDs | Scroll IDs | Ring IDs | Missing IDs |
   | --------- | ------------: | -------: | ---------: | -------: | ----------: |
   | Minor     |            82 |        6 |         91 |        3 |           0 |
   | Medium    |            69 |       23 |         74 |        3 |           0 |
   | Major     |            76 |       38 |         59 |        0 |           3 |

   Each row counts the 100 possible item rolls **given a wand**, not distinct entries or overall
   encounter odds. Check the ID and price against the owning catalogue for each roll.

2. **Levels 21–30 fail before adding major items** (`treasure_value`, lines 671–679). The regex
   requires a tab immediately after the ordinal. Lines 150–159 have a space before the tab, so all
   ten lookups raise `ValueError`. Split on tabs and trim cells as the main table reader does. Test
   both the count and end-to-end generation for every level, including an empty base item result and
   a medium base result with major additions.

3. **Special abilities can be invalid or unfinished** (`_resolve_armor_magic`, lines 426–455;
   `_resolve_weapon_magic`, lines 516–544). Minor `[1, 92, 1, 1, 1, 1]` selects the armor ability
   Glamered, then changes the base to a shield, producing a Glamered buckler. Minor
   `[5, 91, 1, 1, 1, 100, 1, 1]` gives duplicate Bane; changing the last two rolls to `[100, 1]`
   yields the literal instruction `Roll again twice5` as an ability. All three report completion.
   Both bonus loops also discard further special-ability directives. Determine the final base before
   selecting the ability table, including ranged entries in the uncommon group (lines 466–467).
   Resolve pending rolls with a bound, enforce eligibility, duplicate, compatibility and +10 rules
   (lines 559–563, 659), and return explicit follow-up for unresolved cases.

### Medium priority

4. **Market price can be a component or a placeholder** (`_resolve_armor_magic`, lines 462–469;
   `_magic_item`, lines 607–614). Minor `[5, 1, 1, 1]` reports 2,000 gp for a +1 dagger, excluding
   the 302 gp base (lines 416, 441). Minor `[5, 86, 1]` reports `—` despite a 132 gp sleep arrow in
   `details.marketPrice` (line 663). Propagate specific prices and distinguish base costs and
   modifiers from totals. Return an unknown total where calculation is incomplete.

5. **Grouped scroll choices appear resolved** (`_spell_table`, lines 352–362; `_scroll_item`, lines
   390–399). Six spell rows lack IDs across the 20 spell tables. Minor `[47, 1, 1, 10, 67]` gives
   `protection from chaos/evil/good/law` (line 1021), `itemId: null`, and no follow-up. Preserve the
   alternatives and request a decision rather than implying a single spell.

6. **Nested shield selection loses identity and provenance** (`_mundane_item`, lines 280–305).
   Mundane `[18, 1, 91, 1]` returns `Buckler` citing parent line 206. The parent supplies
   `Masterwork shield` and the leaf supplies Buckler and 165 gp (line 207). Preserve the modifier
   and cite the selected leaf alongside the parent.

### Verification and coverage gaps

- `python -m unittest discover -s tools -p test_treasure.py`: 7 passed, 2 errors. One reproduces the
  level 21 failure. The other is test-only: `tools/test_treasure.py:39–42` splits only on an en dash
  and calls `int('01-14')`. Accept both delimiters and retain the exact coverage assertion.
- Independently checked all 6,000 level × category × percentile positions for levels 1–20: each had
  exactly one source range. All 20 arcane/divine spell subtables covered 1–100. The major scroll
  level overlap at 94–95 (lines 961–962) is correctly flagged; do not guess a winner.
- The category test varies only the first die and checks for nonempty labels, not matching IDs,
  prices, or legal combinations. Add the deterministic cases above. These checks do not establish
  expected encounter value or exhaust every nested combination.

To replay a magic sequence from the repository root, substitute the indicated tier and dice:

```python
from tools.test_treasure import SequenceRng
from tools.treasure import _magic_item, _mundane_item, _tables

print(_magic_item('minor', SequenceRng([82, 1]), _tables()))
print(_mundane_item(SequenceRng([18, 1, 91, 1]), _tables()))
```

---

# Treasure-hoard audit: non-material findings and fixes

Scope: the material-appraisal findings (art objects appraised from object material) are out of scope
here and ship as designed. Everything else in the treasure pipeline is supposed to be DMG-compliant
against `TREASURE TABLES.txt`; this document records the five non-material findings and how
`tools/treasure.py` now addresses each. Unit tests in `tools/test_treasure.py` pin every fix
(`python3 -m unittest discover -s tools -t .`, 2,788 tests, plus `python3 tools/verify.py`).

## 1. Duplicate source tables silently shadowed each other

**Finding.** `_table(name)` returned the first table with a matching name and ignored any later
duplicates. `TREASURE TABLES.txt` defines _Melee Weapon Special Abilities_ twice (lines ~529 and
~601) as exact duplicates, and a conflicting redefinition would have been silently ignored in the
same way.

**Fix.** `_table` now finds all same-name definitions: identical duplicates (same headers and cells,
ignoring line numbers) collapse to the first; differing duplicates raise `ValueError`. A same-name
exact match always wins over a prefix match (e.g. 'Weapons' vs 'Melee Weapon Special Abilities'),
and an ambiguous prefix match raises instead of guessing. Pinned by
`test_table_duplicate_definitions_reject_conflicting_content` and the frozen row-coverage test that
exercises the merged 46-row ability table.

## 2. Mundane items were not linked to the catalogue

**Finding.** `_mundane_item` and `_mundane_leaf` returned source display names only ('Lock, simple',
'Shortspear, masterwork'). No `coreItemId`/`baseItemId`, so weights and tooltips could not attach,
and source footnote digits leaked into names ('Quarterstaff2, masterwork' from 'Quarterstaff2'
cells).

**Fix.** A staged matcher, `_stock_lookup(name, kinds, price_gp)`, resolves every mundane name
against `inventory.itemsById` in restricted kind pools (weapons/ammunition, armor/ shields, gear),
failing closed:

- footnote digits are stripped from names before display and matching;
- alias stages try the full name, paren-stripped name, and masterwork/darkwood-qualified variants,
  then unique token-subset and prefix fallbacks;
- a known source price cross-checks the candidate whenever no qualifier and compatible bundle counts
  make the prices comparable — a mismatch rejects the candidate;
- a direct match sets `coreItemId`; a qualified or different-bundle variant sets `baseItemId`
  (masterwork weapons point at the plain weapon's id, 50-bolt bundles at the stock pack, and so on);
  a small ambiguous set sets `itemChoices` plus a `choose-stock-variant` follow-up, matching the
  potion convention;
- anything that cannot be resolved is flagged `unresolved-catalogue-item` rather than guessed.

Footnote forms ('Axe, orc double2', 'Specific Shield3') are stripped for both weapon rows and
specific-item tables. Pinned by `test_every_mundane_source_name_resolves_or_is_flagged`,
`test_every_weapon_source_name_resolves_or_is_flagged`, and the seeded-3rd-level test that now
asserts `armor:studded-leather`, `gear:lock-very-simple`, and `weapon:shortspear` resolve with
weights attached.

## 3. Price schema was incomplete and internal-only

**Finding.** Weapons kept the raw source cell as `marketPrice` ('+302 gp 5 sp'); gear leaves carried
gp prices only; scroll spell rows hid the catalogue `priceCp` behind their `itemId` lookup; specific
armour/shields had no parseable price at all; and magic-item wrappers buried prices inside
`details`, so `treasure_value` scraped display strings.

**Fix.** Consistent fields across item kinds:

- every priced entry carries `priceCp` (total copper) and a `marketPrice` display ('302 gp 5 sp');
  weapons also keep the untouched cell as `sourcePriceText`;
- mundane leaves gain `priceCp` (unit x quantity) and IDs; weapons and armour gain IDs per finding
  2; specific armour/shields gain a parsed `priceCp` while keeping their raw `Market Price` (they
  are deliberately unpriced custom items and receive no follow-up flag — see gaps below);
- `_magic_item` wrappers hoist `priceCp` and `baseItemId`/`coreItemId`/`itemChoices` to the top
  level alongside `item` (the wand precedent), so consumers never dereference `details` for money;
- scrolls price from the canonical `magicAccessoryTables` rows (base + applicable components only,
  e.g. _reincarnate_ at 170 gp = 70 gp base + 1,000 gp material): each spell row carries `priceCp`,
  the scroll carries the sum as top-level `priceCp` and `marketPrice`, and single-spell scrolls
  expose `coreItemId`. A scroll whose spells cannot be priced is flagged `unresolved-scroll-price`.

Pinned by the spears test (both tables),
`test_scrolls_expose_catalogue_prices_and_single_spell_core_item`,
`test_mundane_treasure_uses_catalogue_market_prices`, and the existing scroll-spell id tests.

## 4. Treasure expectation dropped the above-20 major items

**Finding.** `treasure_value` returned the 20th-level table value (80,000 gp) unchanged for epic
levels and reported the extra major-item count without valuing it, so expected hoard value sat far
below the DMG curves (measured 0.68x at EL 1 and ~0.95x at EL 10-20).

**Fix.** `treasure_value` now reports `baseValueGp` (the EL 1-20 row), the additional major-item
count read from the canon cells (21st +1 ... 30th +42), and their expected value using the canon
_Average Treasure Results_ row _Major magic item_ (40,000 gp):
`valueGp = baseValueGp + additionalMajorItemsValueGp`, with `majorItemAverageGp` exposed. L21 =
120,000 gp, L30 = 1,760,000 gp. Measured generated-hoard means now match expectation (300-sample
ratios L1 1.02, L5 1.06, L10 0.99, L15 0.99, L20 1.00, L21 1.04, L30 1.06). Pinned by
`test_treasure_value_reports_base_and_expected_major_item_value`.

## 5. Epic merges mislabelled mixed hoards and hid follow-ups

**Finding.** `generate_treasure` relabelled the item block `kind='magic'` and `tier='major'`
whenever extra majors were merged — including blocks that held mundane items or minor/medium magic
items — and the top-level `followUpRequired` looked only at items, never at appraised goods.

**Fix.** The merge labels `kind='magic', tier='major'` only for a block that was empty (`none`) or
already all-major; a mundane base becomes `mixed` and minor/medium bases lose the block-level `tier`
(each item still carries its own); `extraMajorItems` reports the count. Top-level `followUpRequired`
now aggregates over items _and_ goods (material appraisal can raise `unresolved-identity` and
friends on art entries). Pinned by `test_epic_results_label_the_item_block_and_report_extra_count`
and the extended epic tests.

## Honest gaps (flagged, never invented)

Three names previously listed as gaps are now resolved by canon-bridged aliases in `_stock_lookup`
(`_STOCK_NAME_ALIASES`), and both source sweeps assert zero unresolved names: **Lock, superior (150
gp)** resolves to the catalogue's `Lock (Amazing)`, the 150 gp tier of the very
simple/average/good/amazing lock ladder (MUNDANE ITEMS); **Darkwood Shield (257 gp)** resolves to
the heavy wooden shield as a darkwood variant — the canon Darkwood Shield (MAGICAL ARMOR), and 257
gp = 7 gp + 150 gp masterwork + 10 lb x 10 gp darkwood (TREASURE TABLES); **Bolts, repeating
crossbow (50)** resolve as a bundle-size variant of the stock crossbow bolts — the same bolts in
5-bolt cases (WEAPONS: "Bolts come in a wooden case that holds 10 bolts (or 5, for a repeating
crossbow)").

- **Crossbow, repeating, masterwork** — the source category does not say heavy or light; reported as
  `itemChoices` [repeating heavy, repeating light] with a `choose-stock-variant` follow-up (potion
  convention).
- **Specific armour/shields/weapons** — deliberately unpriced custom items in the canon tables; they
  report the raw `Market Price` and a parsed `priceCp` when the cell is a plain number, but receive
  no `unresolved-*` follow-up (they are complete game items; only the stock-catalogue link is
  inherently absent).
- **Bundle sizes** — source ammunition bundles (50) point at the stock packs (20/10/5) via
  `baseItemId` while the name keeps the rolled count; quantities are not scaled onto catalogue
  weights (each rolled entry carries the stock item's unit weight; multi-item quantities are
  addressed by the item-weights integration work, not here).

## Verification

- `python3 -m unittest discover -s tools -t .` — 2,788 tests, OK.
- `python3 tools/verify.py` — all verification checks passed.
- Seeded hoard means vs `treasureValue.valueGp` at EL 1/5/10/15/20/21/30 — ratios 0.99-1.06 (was
  0.68-0.97 before these fixes).
