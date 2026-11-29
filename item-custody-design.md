# Item custody design

Keep catalogue rules in `dnd-core.json`, but campaign state in a separate
ledger. An item's immutable `instanceId` is its key; its current `itemId`
selects the catalogue definition and may change on a defined transition. Store
original owner, current owner, and custody separately. A permanent transfer
updates current ownership; a loan or drop only changes physical custody.

## One physical location per instance

| Location | Example | Consequence |
| --- | --- | --- |
| `carrier` with `actorId` | Character, familiar, companion, ordinary mount, Paladin mount, or beast of burden | Counts toward that actor's load, subject to availability. All use the same location type: roles do not create inventories. |
| `container` with `containerInstanceId` | Backpack on a character, saddlebags on a horse, crate in a wagon | Follow the parent to its physical location. Moving the container moves its contents without rewriting individual records. |
| `world` with `locationId` | Dropped sword, abandoned wagon, stored cache | Record how it got there separately (`dropped` versus deliberately stored); never assume the previous owner has access. |

Use equipment assignments as a separate index of instance IDs, not another
place to store a copy of the item. Worn equipment still counts once in the
carrier's load. A wagon can be a carrier in the same location model or an item
container, but must not be both for the same inventory. Assign rider and draft
jobs separately from custody.

## Moves and access

Validate moves atomically: the old location must match, the destination must
exist, containers cannot contain themselves or ancestors, and any now-invalid
equipment assignments must be cleared. Capacity and reach depend on the
proposed destination; report unknown access rather than assuming it. Count a
container's own weight and all descendants exactly once at its root. Derive
vehicle payload from the vehicle's descendants, not the loads on the animals
pulling it. Preserve nested contents on a transfer, but require an explicit
ownership decision for those contents rather than assuming that selling a bag
also sells what somebody else put in it.

For a dismissed Paladin mount, leave the custody links intact and mark its
carrier root unavailable: no descendant can be accessed, equipped by someone
else, or retrieved remotely. On mount death, relocate the top-level gear to the
confirmed world location; leave container relationships intact. Neither case
requires minting replacement IDs. The ledger-backed mount transition is implemented. Do not populate the legacy
mount gear list alongside ledger custody.

Show a dropped instance on the sheet as **Dropped**, without counting it as
carried or equipped. This is a view of the same instance at a world location,
not a second inventory record. Pickup reassigns custody of that instance. An
explicit **Leave behind** choice removes the instance from tracking; there is
no expiry timer. Keep that choice on the sheet for now, with room to restrict
it to the DM later. If a dropped container has contents, expose them before
confirming removal so nothing is silently lost.

## Suggested first test

Move loaded saddlebags from a character to a beast of burden and then to a
Paladin mount. Check ownership, nested weight, and removal of stale equipment
assignments. Dismiss and recall the Paladin mount; verify access switches off
and on with no changes to item IDs or charges. Then verify that confirmed death
places the bags and their intact contents at the drop location. Leave reach,
terrain, and pickup adjudication to confirmed table inputs for this first slice.

## Implementation status

The persistent ledger, catalogue purchases, equipment assignments, nested
custody, dropped sheet views, manual leave-behind, and Paladin-mount custody
bridge are implemented in `tools/item_custody.py`. The general magic item
catalogue, activation and charge rules, and detailed container, world-access,
and cargo constraints are follow-on work. Instance state can hold persistent
data but is not an activation engine.

## Next priority: magic item effects

1. **+1 longsword:** add a distinct catalogue definition that references the
   ordinary longsword and owns its enhancement, not a copy of the physical
   profile. Confirm attack and weapon damage while wielded, including after a
   definition swap and transfer. Do not bake the modifier into the instance.
2. **Ring of protection:** make its allowed slot explicit; project its deflection
   bonus only when worn there, using the existing stacking rules. Test taking
   it off, dropping it, and equipping two sources of the same bonus type.
3. Give both a tooltip that explains the source instance, applicable bonus,
   and why a carried but unequipped item grants nothing. Then use a wand to
   test charge spending and effect duration independently of spell slots.

Defer mass catalogue import, crafting, and physical coin custody until these
slices establish the contracts. Do not change the item ledger's identity or
ownership semantics to implement a magical bonus.
