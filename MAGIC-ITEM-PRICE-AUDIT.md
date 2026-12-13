# Magic item price audit

13 December 2026 · Baseline `3f81a2b8` · Working copy before this audit

**Seven of 80 explicit price/cost pairs fail the arithmetic check.** This is not the same as 39
engine quotes disagreeing with the prose. Of those 39, **37 balance exactly** in the source, one
balances if its physical item is supplied separately, and one (Maul of the Titans) fails the check.
Correcting all 39 market prices would introduce new errors.

[Full 80-row comparison](MAGIC-CREATION-COSTS.csv) ·
[Reproducible audit](tools/audit_magic_prices.py)

## Flagged source arithmetic

The DM-supplied excerpts confirm all seven listed prices and crafting costs, including the silver
amounts. These are calculation flags, not apparent transcription errors. Keep the explicit values
rather than substituting the model estimates.

All amounts are gp except XP. The difference is **listed market minus model**, not an instruction to
reprice the item. The calculation assumes that the listed gold cost includes any physical item cost
once and that no additional XP is embedded in these seven items. A missing cost component, a special
rule, or an incorrect gold or XP figure can also cause a mismatch.

| Item                   | Listed market | Craft gp | Craft XP | Model gp | Difference | Source line  |
| ---------------------- | ------------: | -------: | -------: | -------: | ---------: | ------------ |
| Maul of the Titans     |        25,305 |   12,305 |      480 |   18,305 |     +7,000 | Wondrous 872 |
| Breastplate of Command |        25,400 |   10,975 |      850 |   21,600 |     +3,800 | Armor 199    |
| Celestial Armor        |        22,400 |   12,550 |    1,004 |   25,100 |     −2,700 | Armor 203    |
| Javelin of Lightning   |         1,500 |      750 |       30 |    1,125 |       +375 | Weapons 239  |
| Frost Brand            |        54,475 | 27,375.5 |    2,179 |   54,613 |       −138 | Weapons 229  |
| Spined Shield          |         5,580 |    2,740 |      223 |  5,527.5 |      +52.5 | Armor 275    |
| Screaming Bolt         |           267 |    128.5 |       10 |    253.5 |      +13.5 | Weapons 279  |

**Check the Maul first.** At 480 XP, the ordinary magical base would be 12,000 gp. Half of that is
6,000 gp, leaving 6,305 gp of the listed cost for other value. That produces 18,305 gp, not 25,305
gp. Even doubling the entire 12,305 gp cost gives only 24,610 gp. The figures cannot all be
explained by ordinary supplies and a nonnegative physical component alone.

### How the flags work

`MAGIC ITEM CREATION.txt:12–16` separates magical base B, separately valued gold components C and
extra component XP E. Where the same C is included in both amounts:

- Craft gold G = B / 2 + C. Craft XP X = B / 25 + E. Market M = B + C + 5E.
- For ordinary entries with E = 0, the model market is **G + 12.5X**. The alternative check B = 2(M
  − G) must leave a nonnegative physical value. A residual below one XP is flagged separately, not
  rounded into an exact match.
- For the ring of three wishes and 30 ability books, assume no separate gold component and infer E =
  X − 2G / 25. The ring implies 15,000 extra XP, so 22,950 + 75,000 = **97,950 gp**. The five golem
  manuals instead state the XP supplied by each book (`WONDROUS ITEMS.txt:608–630`). All five
  amounts reconcile. This checks consistency, not the independent validity of every input.

| Source arithmetic | Rows | Interpretation                                                                                                                         |
| ----------------- | ---: | -------------------------------------------------------------------------------------------------------------------------------------- |
| Balanced          |   59 | Exact fit under the stated model.                                                                                                      |
| Mismatch          |    7 | Investigate the three figures together.                                                                                                |
| Sub-XP            |   10 | Less than one XP from balance. No rounding convention imposed.                                                                         |
| Review            |    3 | Luck Blade variants with 1–3 wishes lack a separate component breakdown.                                                               |
| Conditional       |    1 | Rod of rulership: 55,000 gp base plus a separately supplied 5,000 gp object explains 60,000 gp (`POTIONS RINGS AND RODS.txt:420–422`). |

The CSV flags three questions independently: whether the prose balances, whether the catalogue
agrees with the prose market price, and whether the engine quotes the explicit crafting cost. Of the
80 pairs, **only Assassin's Dagger** has a catalogue/prose market conflict. Its prose balances. The
41 specific equipment rows have no direct whole-item quote in this check; blank quote fields mean
**not compared**, never free. Items without explicit price/cost pairs, including the staff of fire,
cannot be settled with this calculation.

Run `python -m tools.audit_magic_prices` to regenerate the CSV, or add `--check` to verify that it
is current. A passing freshness check does not clear the findings. The scope is the four prose files
named in the CSV, not creature construction or formula-only items.

The original audit compared `git show 3f81a2b8:<file>` with the working files, generated catalogue
and live helpers. Prior suggestions and generated records are not independent evidence. This
follow-up adds reporting only; it changes no canonical prices, crafting rules or campaign state.

## Market prices that need a decision

All figures are gp. Line numbers below refer to the original sources. The **current** column is what
the working catalogue or specific-item reference lists, not an endorsement. The dedicated market
tables have the same names as the prose files with ` TABLES` before `.txt`; treasure lines are in
`TREASURE TABLES.txt`.

| Item                             | Original prose | Original market | Original treasure | Current | Assessment                                                                                                                                         |
| -------------------------------- | -------------: | --------------: | ----------------: | ------: | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Staff of fire                    |   17,750 (161) |    17,750 (822) |     28,500 (1755) |  28,500 | Unresolved. Both 17,750 entries were edited in this session. No independent formula for this staff in the supplied pricing rules.                  |
| Helm of underwater action        |   57,000 (695) |    24,000 (188) |     24,000 (2047) |  24,000 | Largest named-item gap: 33,000. Confirm the intended edition or source before changing either side.                                                |
| Periapt of health                |    7,500 (940) |     7,400 (104) |      7,400 (1963) |   7,400 | A 100 gp mismatch. No independent basis to choose.                                                                                                 |
| Druid's vestment                 |  10,000 (1212) |      3,750 (61) |     10,000 (1995) |  10,000 | The dedicated table also assigns minor instead of medium. The build supersedes the minor row; the TXT conflict remains.                            |
| Strand of prayer beads, standard |  25,800 (1174) |    25,800 (195) |     45,800 (2054) |  25,800 | The labelled standard variant supports 25,800. The treasure row was edited this session. The lesser and greater entries agree at 9,600 and 95,800. |
| Assassin's dagger                |   18,302 (211) |    10,302 (166) |      10,302 (675) |  10,302 | The same prose gives 9,302 gp and 720 XP in costs. Those numbers support 18,302, not 10,302.                                                       |

Sources by family: `SCROLLS STAVES AND WANDS.txt`, `WONDROUS ITEMS.txt`, `MAGICAL WEAPONS.txt` and
their respective tables. For the last row, `MAGIC ITEM CREATION.txt:12–16` separates the underlying
item from the magical base. The stated 720 XP implies an 18,000 gp base; 9,302 minus half that base
leaves 302 gp. This is a consistency check on fictional item value, not a new rule.

### Scrolls and wands

Three of 734 scroll rows originally disagreed after matching tradition, level and name. The DM
confirmed Forcecage at 3,775 gp, Reincarnate at 1,700 gp and the standard scroll of Daylight at 375
gp. **All 734 scroll prices now agree with treasure.** The following estimates use
`FEATS.txt:717–719`, the standard caster levels in `SCROLLS STAVES AND WANDS TABLES.txt:11–20`, and
component costs under `MAGIC ITEM CREATION.txt:16`. They apply to the standard versions, not every
possible caster level.

| Scroll                   | Original dedicated table (line) | Treasure (line) | Independent check                                                                                             |
| ------------------------ | ------------------------------: | --------------: | ------------------------------------------------------------------------------------------------------------- |
| Arcane Forcecage         |                    23,775 (368) |    3,775 (1303) | 7 × 13 × 25 + 1,500 ruby dust = **3,775** (`SPELLBOOK.txt:6437`). Corrected.                                  |
| Divine Reincarnate       |                       700 (651) |    1,700 (1586) | 4 × 7 × 25 + at least 1,000 in oils = **1,700 minimum** (`SPELLBOOK.txt:12897`). Corrected; 700 is base only. |
| Daylight (arcane scroll) |                       525 (162) |      375 (1101) | 3 × 5 × 25 = **375** at CL 5. Corrected. Both traditions use 375 gp at CL 5.                                  |

`tools/treasure.py` links a scroll to its catalogue ID but does not return a per-spell price or
validate prices. `followUpRequired: false` is not a price check.

**Possible wand name substitution:** Between Darkness and Delay Poison, the original wand catalogue
lists Daylight for 4,500 gp (line 864), while treasure lists Daze Monster for 4,500 gp (line 1797).
Daylight is third level on every listed class track (`SPELLBOOK.txt:3507`). At CL 5 the formula in
`FEATS.txt:130` gives 11,250 gp. Daze Monster at level 2, CL 3 gives 4,500 gp. The build now
includes both. Verify the original row before repricing or deleting Daylight; it has no random slot.

### Other table differences

- Three 50-unit masterwork lots in `MAGICAL WEAPON TABLES.txt:39–41` each list 350 gp. The matching
  treasure rows 506, 507 and 509 list 302 gp 5 sp, 305 gp and 300 gp 5 sp respectively. The latter
  figures agree with the unit prices and premium in `WEAPONS.txt:115,119,159,359`. These are base
  lot costs, not complete enchanted totals. I did not treat differently named or sized lots as
  equal.
- Twelve armor modifiers absent from the combined market table are priced in the armor prose. Their
  amounts match treasure. A missing dedicated row is not evidence of a zero price.
- The standalone Ring of Meld into Stone has one market source, treasure line 852. Adapting the
  spell establishes its effect, not an independent valuation. Likewise the Shrouds of Disintegration
  have a prose price and a treasure price, but no original dedicated market row.

## What the engine actually charges

### 1. Explicit costs are ignored for at least 39 variants

Filter [the CSV](MAGIC-CREATION-COSTS.csv) to `Engine vs cost = differs` for the 39 comparisons. The
CSV compares total prose cost with the **automatic** supplies and XP quote. It does not treat the
market price itself as a crafting cost. For items with a separately supplied physical base or a
special prerequisite, the difference is not necessarily the net amount owed; the engine must account
for that separately.

| Example                          | Prose cost (gp / XP) | Engine quote (gp / XP) | Prose source                     |
| -------------------------------- | -------------------: | ---------------------: | -------------------------------- |
| Ring of three wishes             |      11,475 / 15,918 |         48,975 / 3,918 | `POTIONS RINGS AND RODS.txt:268` |
| Rod of rulership                 |       27,500 / 2,200 |         30,000 / 2,400 | Same file, 422                   |
| Manual of quickness in action +1 |        1,250 / 5,100 |         13,750 / 1,100 | `WONDROUS ITEMS.txt:852`         |
| Clay golem manual                |        2,150 / 1,712 |            6,000 / 480 | Same file, 614                   |

The set comprises 30 ability manual/tome variants, five golem manuals, two titan items, one ring and
one rod. `tools/creation_pricing.py` joins the correct market rows, but
`tools/item_creation_jobs.py:149–180` uses market as base. The wondrous-item confirmation asks
whether that assumption holds; it does not supply the explicit alternative. The ring and rod do not
even get that confirmation. For the ring, the quote overstates gold by 37,500 and understates XP by
12,000. Requiring more gold is not a substitute for the missing XP gate.

### 2. Invalid or incomplete prices can reach job start

I called `start_creation_job` on fresh in-memory inventories using a CL 15 creator with the named
feat, the relevant spell where applicable, and sufficient XP for nonzero quotes. No persistent
ledger was used. These are accepted starts, not just permissive previews.

| Test                                              | Observed                               | Why it matters                                                                                                                                                                                         |
| ------------------------------------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Detect Magic wand, CL 1; Acid Splash scroll, CL 1 | Both start with 0 cp, 0 XP and one day | The formulas multiply by literal level zero. Listed market values are 375 gp and 12 gp 5 sp. The tables imply half-level pricing; confirm fractional XP handling rather than assuming a rounding rule. |
| Stoneskin wand, CL 1                              | 1,500 gp and 120 XP                    | CL 1 is accepted for a fourth-level spell. At CL 7 the quote is 10,500 gp and 840 XP before materials. `MAGIC ITEM CREATION.txt:10` prohibits going below the spell minimum.                           |
| Staff of fire with only Forge Ring                | Accepted at 14,250 gp and 1,140 XP     | The table lookup checks the ID, not the feat's item family. The creation path can bypass a family's pricing mode and prerequisites.                                                                    |

`tools/item_creation_jobs.py:104–165,233–285` checks the creator's upper limit, not the spell's
minimum. Component costs are also advisory: the CL 7 Stoneskin quote mentions fifty copies of the
250 gp component, but the job does not debit or require confirmation of the additional 12,500 gp.
The source explicitly separates those amounts (`TREASURE TABLES.txt:1860`). Do not charge the
component twice if the campaign supplies it in kind.

### 3. Market value is not a merchant offer

All 1,332 linked stock definitions lack the ordinary `priceCp` and `marketPriceCp` fields. A funded
purchase preview and an owned-item sale preview both refused the staff of fire. The purchase and
sale helpers read definition fields, not the separate price indexes (`tools/item_purchase.py:36`,
`tools/item_custody.py:422–431`). This is a coverage boundary, **not a zero valuation**. The
half-price sale rule at `COIN AND TRADE.txt:12` names mundane gear. Don't apply it automatically to
charged, depleted, concealed or cursed items.

## Verification and limits

- Checked 1,306 priced catalogue rows: 85 potions/oils, 47 rings, 36 rods, 21 staffs, 82 wands, 406
  arcane scrolls, 328 divine scrolls and 301 wondrous items. All price strings converted to the
  stored copper value and all linked IDs existed. All 487 creation-market entries matched their
  owning price rows. Consistent copying does not validate the underlying amount.
- The 570 current non-scroll accessory and wondrous treasure rows matched catalogue prices after
  resolving variants. All 54 specific equipment rows and both +1 through +10 enhancement scales
  matched across tables. The 27 numeric cursed-item market rows screened against prose agreed;
  unpriced entries were not treated as free.
- Screened named prose sections for market amounts, checked flagged rows in context and inspected
  nested variant tables. This is not an exhaustive proof of every variant label or custom item.
  Artifacts without prices, intelligent-item premiums, bespoke material combinations and partial
  charge resale were not valued. No outside edition or external price list was used.
- The original staff and standard strand conflicts are historical evidence, not additional current
  mismatches. No recommendation here silently changes a campaign ruling.

**Repair order:** Block invalid and zero-cost starts first. Respect explicit costs and track paid or
supplied components. Then obtain decisions on the unresolved named items. Keep market, crafting and
merchant amounts separate in tests and in the DM view.
