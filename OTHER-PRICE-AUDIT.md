# Equipment, treasure and trade price audit

13 December 2026 · Updated after price reconciliation

This extends the [magic item price audit](MAGIC-ITEM-PRICE-AUDIT.md). The following corrections
apply to market prices, not sale rates or crafting rules.

## Reconciled prices

| Entry                     | Original treasure value | Current market price | Basis                                                                                              |
| ------------------------- | ----------------------- | -------------------- | -------------------------------------------------------------------------------------------------- |
| Masterwork thieves' tools | 50 gp                   | 100 gp               | `MUNDANE ITEMS.txt:479`, `TREASURE TABLES.txt:236`. The ordinary merchant offer remains 50 gp.     |
| Everburning torch         | Missing                 | 110 gp               | `MUNDANE ITEMS.txt:393`, `TREASURE TABLES.txt:193`. The preview now reports unit and total values. |
| Masterwork shortspear     | 302 gp                  | 301 gp               | `WEAPONS.txt:109` plus 300 gp (`SKILLS.txt:232`).                                                  |
| Masterwork spear          | 301 gp                  | 302 gp               | `WEAPONS.txt:112` plus the same premium.                                                           |

`MAGICAL WEAPON TABLES.txt:31,78` now uses the same names and prices as
`TREASURE TABLES.txt:452,479`. The former Halfspear row corresponds to the uncommon Spear result
between Halberd and Hammer, gnome hooked. There is no separate Halfspear in the weapon catalogue.
Roll ranges are unchanged.

## Remaining interpretation

The darkwood buckler is 205 gp in both `MAGICAL ARMOR.txt:257–259` and `TREASURE TABLES.txt:204`.
Using the ordinary buckler (`ARMOR.txt:57,127`, `SPECIAL MATERIALS.txt:21`) gives 15 + 150 + 5 × 10
= 215 gp, but the named item is described as a light wooden shield. The explicit price stands.

All 28 alchemical and tools/gear treasure leaves agree with the mundane list on unit price, allowing
for quantity and punctuation. Two lock labels are price-compatible rather than exact matches:
simple/very simple at 20 gp and superior/amazing at 150 gp. The generic hourglass matches the 25 gp
tool (`MUNDANE ITEMS.txt:443`); the 1 gp and 5 gp timed luxury models at lines 278–279 are distinct
listings. The ordinary darkwood shield checks out at 257 gp using the heavy wooden base. All 78
masterwork rows with an explicit base ID agree with the standard premium. Thirteen rows without base
IDs were excluded from that comparison.

### Verify the corrected previews

Run from the repository root. These previews use a temporary inventory, not a campaign ledger.

```python
from tools.core_cache import load_core
from tools.item_custody import add_item, new_inventory, quote_sale
from tools.item_purchase import quote_purchase
from tools.test_treasure import SequenceRng
from tools.treasure import _mundane_item, _tables

core = load_core()
key = 'gear:thieves-tools-masterwork'
state, instance = add_item(core, new_inventory(), key,
                           dict(kind='carrier', actorId='hero'), owner_id='hero')
print(quote_purchase(core, {key: 1}, funds_cp=10000)['totalCp'])  # 10000 cp
print(quote_sale(core, state, 'hero', [instance])['totalCp'])    # 5000 cp
print(_mundane_item(SequenceRng([84, 96]), _tables()))           # 100 gp market
print(_mundane_item(SequenceRng([1, 63]), _tables()))            # 110 gp market
```

## Transaction gap: a quoted vehicle cannot be bought or sold normally

A cart is 15 gp (`MUNDANE ITEMS.txt:493`). With exactly 1,500 cp, `quote_purchase` says the buyer
can afford it. But `buy_items` always tries to place purchases on a carrier. `add_item` requires a
world location for pulled vehicles. The same conflict exists in `campaign_ledger.purchase_for`. An
empty, seller-owned cart registered at a world location also fails `quote_sale` because that helper
requires carried custody. Moving it onto a carrier is forbidden.

This reproduced on **all 14 pulled vehicles**. The failed calls did not debit the input purse. A fix
would need a confirmed world location and access rules for vehicle transfers, not different prices
or relaxed carrying restrictions. See `tools/item_custody.py:139–157,174–175,400–419` and
`tools/campaign_ledger.py:278–294`.

## Checks without a confirmed conflict

- **Source conversion:** 605 source rows (507 mundane, 77 weapon/ammunition and 21 armor/shield) map
  to 600 definitions after five identical clothing aliases. All numeric values agree in whole
  copper. Six nonnumeric entries have no ordinary quote; five explicit zero prices stay zero.
- **Purchases:** All 594 numeric entries quoted correctly for two catalogue units. With exact funds,
  580 single-unit purchases completed and 14 vehicle purchases failed as above. All 30 starting
  shortlist entries quoted at their regular prices.
- **Sales:** 521 ordinary offers matched half the purchase price rounded down per instance. The
  other carried entries were 39 excluded commodities and 20 with no positive offer (five free,
  fifteen costing 1 cp). These refusals agree with `COIN AND TRADE.txt:12–16`.
- **Mounts:** All 24 barding prices matched twice or four times the base price for medium or large
  mounts. All ten priced egg/young records and their trainer fees agreed with the source passages
  and corresponding Monster Manual entries. Fees are separate from purchase prices.
- **Treasure and wealth:** All 18 gem/art dice rows have correct individual means. Weighted means
  are 275 gp per gem and 1,101.25 gp per art object. The 1,100 gp summary at
  `TREASURE TABLES.txt:34` is a reasonable rounded estimate, not an individual price. All 11 class
  starting-wealth averages agree with their dice.
- **Intelligent items:** All 69 capability and power price modifiers agree with their source cells.
  This verifies conversion, not the final price of a particular combination.
- **Hirelings:** `HIRELINGS.txt:7,19` gives the groom 1.5 sp (15 cp) per day and the sage **at
  least** 2 gp per day. These are wages, not sale values. There is no second executable wage
  schedule to compare; the campaign's hireling economy remains undecided.

Checks are internal comparisons against this repository, not a comparison with another edition or an
external price list. Agreement with a single input verifies transcription, not the correctness of
that input.
