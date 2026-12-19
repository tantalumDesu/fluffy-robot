# Magic item audit — hoard generation and item creation

Audit date 2026-12-14. Scope: the two magic-item surfaces the earlier treasure work left for their
own pass — the random magic-item generation inside treasure hoards (`tools/treasure.py`, reading
`TREASURE TABLES.txt` at runtime against the typed item catalogues), and magic item creation as a
separate mechanic (`inventory.magicItemCreation`: the policy, price ladders, property records, and
specific-item prices quoted by `item_creation_jobs`). Method: re-derive the arithmetic the corpus
proves (price ladders, creation ratios, price/cost balance), bridge every typed property price to
the canon table cell its own citation names, and pin the printed figures that conflict. Two
conflicts were adjudicated on 2026-12-14 (below): the owner ruled the assassin's dagger table cell
wrong and it is corrected at source, and the javelin of lightning's printed XP was an obvious
transcription error (30 for 60) and is corrected; the remaining six printed pairs are held verbatim
pending the owner's decision.

## Hoard generation — the magic item path

The generator is a read-only, source-backed procedure: the hoard table, category tables, and every
magic-item table come from `TREASURE TABLES.txt`; canonical item ids and spell references resolve
into `dnd-core.json`. The value table and the above-twentieth-level additions re-check against the
source rows (seeded generation reproducibility, percentile coverage, and the goods appraisal
derivations are guarded in `tools/test_treasure.py`; see TREASURE-AUDIT.md for the goods-side pass).
Two properties of the magic-item path are deliberate and verified here:

- Special-ability rolls fail closed. `_abilities` collects rolled ability names but claims **no
  price and no compatibility** for an unvalidated combination, returning `special-ability-review`
  (or `ability-roll-limit`) so a generated weapon or armor never invents a price the source tables
  do not state.
- Named-item enrichment honors the printed table price and keeps its `pricingReviewIds` markers when
  the corpus disagrees with itself (below).

## Item creation — the separate mechanic

The typed policy re-derives line by line against `MAGIC ITEM CREATION.txt`: magic supplies are half
the base price in gp and 1/25 of it in XP; one day per 1,000 gp of base price with a one-day
minimum, potions always one day; XP components add 5 gp per XP to the market price; gold and XP are
spent at the start; the caster works 8-hour days; one item at a time, and switching wastes the
previous materials; double weapons cost as two weapons; prerequisite spells cost no components or XP
but expel their slots. All pinned in `tools/test_magic_item_arithmetic.py`. The price ladders
re-derive exactly: weapon effective bonuses n² x 2,000 gp and armor/shield bonuses n² x 1,000 gp
across all ten rungs each, and the caps hold at +10 effective and +5 actual enhancement (a
special-ability item requires at least +1). The two recipes declare their feats
(`Craft Magic Arms and Armor`) and the prerequisite-spell policy the source states.

Every property record's price bridges to its cited canon table cell: 29 step-priced properties
(`bonusEquivalent`) and 27 flat-priced properties (`flatPriceCp`) appear verbatim at the
`pricingSourcesByTable` file/line citations (0 residues across the melee, ranged, and armor-shield
tables). The model split — step-priced versus flat-priced abilities — is the source's own
distinction, not a project convention.

## Adjudications and recorded conflicts

**Assassin's dagger price — resolved (owner ruling 2026-12-14).** `MAGICAL WEAPON TABLES.txt:166`
printed 10,302 gp; `MAGICAL WEAPONS.txt:211` printed "Price 18,302 gp; Cost 9,302 gp + 720 XP", and
that cost pair balances exactly at 18,302 gp under the corpus's own creation formula (base 18,000 =
market − 302 gp dagger; supplies 9,000 + 302; XP 18,000/25 = 720). The owner ruled the table wrong:
its cell now reads 18,302 gp and the catalogue follows it. The composed quote (8,302 gp of wired
parts) still excludes the unwired death-attack-DC ability, so the `named-item-price-divergence`
marker remains honest.

**Javelin of lightning cost — corrected (obvious transcription error).** The prose cost read "750 gp

- 30 XP" against a twice-printed market of 1,500 gp (table and prose agree); the corpus's own
  formula requires 60 XP (2 x (1,500 − 750) / 25, exact), and only that figure is wrong — every
  single-digit substitution, transposition, insertion, and deletion was checked, and only the XP 30
  → 60 repair balances. `MAGICAL WEAPONS.txt:239` now reads "Cost 750 gp + 60 XP".

**Six printed price/cost pairs — resolved (owner ruling 2026-12-14): hold both verbatim.** No
obvious typo repairs them (the full digit-edit scan finds no balance; where a numeric repair exists
— the maul's 12,305 → 19,305 — the implied base price contradicts the item's own +3 construction).
The owner ruled: where the print is internally inconsistent and no repair is provable, every printed
figure stands verbatim — the printed market price governs market value, the printed cost pair stands
as printed, and the mismatch class stays flagged. The pinned figures: Breastplate of Command (25,400
market vs 21,600 implied; `MAGICAL ARMOR.txt:199`), Celestial Armor (22,400 vs 25,100; `:203`),
Frost Brand (54,475 vs 54,613; `MAGICAL WEAPONS.txt:229`), Maul of the Titans (25,305 vs 18,305;
`WONDROUS ITEMS.txt:872`), Screaming Bolt (267 vs 253.5; `MAGICAL WEAPONS.txt:279`), and Spined
Shield (5,580 vs 5,527.5; `MAGICAL ARMOR.txt:275`).

## Limits

The golem-manual, tome, and stored-wish rows carry their own special XP semantics ("XP supplied by
book", "XP above ordinary supplies"); the diagnostic models those classes and the model labels are
guarded, but the underlying book figures remain source values. Random magic-item generation never
prices unvalidated ability combinations (above), so no formula claim is made there.
`MAGIC-CREATION-COSTS.csv` is generated locally by `python3 -m tools.audit_magic_prices` and kept
out of git — a disposable diagnostic, not a deliverable.

## Verification

`tools/test_magic_item_arithmetic.py` (6 tests) pins the policy, ladders, property bridges, and both
conflict classes with exact-coverage semantics; `tools/test_treasure.py` and
`tools/test_audit_magic_prices.py` carry the generator and diagnostic coverage.
`python3 tools/verify.py` passes: 2,842 tests.
