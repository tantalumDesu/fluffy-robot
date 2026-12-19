# Item custody design

Keep catalogue rules in `dnd-core.json`, but campaign state in a separate ledger. An item's
immutable `instanceId` is its key; its current `itemId` selects the catalogue definition and may
change on a defined transition. Store original owner, current owner, and custody separately. A
permanent transfer updates current ownership; a loan or drop only changes physical custody.

## One physical location per instance

| Location                               | Example                                                                           | Consequence                                                                                                                |
| -------------------------------------- | --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `carrier` with `actorId`               | Character, familiar, companion, ordinary mount, Paladin mount, or beast of burden | Counts toward that actor's load, subject to availability. All use the same location type: roles do not create inventories. |
| `container` with `containerInstanceId` | Backpack on a character, saddlebags on a horse, crate in a wagon                  | Follow the parent to its physical location. Moving the container moves its contents without rewriting individual records.  |
| `world` with `locationId`              | Dropped sword, abandoned wagon, stored cache                                      | Record how it got there separately (`dropped` versus deliberately stored); never assume the previous owner has access.     |

Use equipment assignments as a separate index of instance IDs, not another place to store a copy of
the item. Worn equipment still counts once in the carrier's load. A wagon is an item container held
at a world location — it is never carried by a character or nested inside another item, and its
contents are the cargo the pull evaluation counts. Assign rider and draft jobs separately from
custody.

## Moves and access

Validate moves atomically: the old location must match, the destination must exist, containers
cannot contain themselves or ancestors, and any now-invalid equipment assignments must be cleared.
Reach is caller-confirmed rather than modeled. Content limits are stated (STARTING EQUIPMENT.txt):
fixed pound limits per container, the mount's light load for saddlebags carried by a recorded mount,
and no vehicle payload of its own — a vehicle's pull evaluation governs. A placement is refused when
the stated limit would be exceeded and when a weight is unknown. Count a container's own weight and
all descendants exactly once at its root. Derive vehicle payload from the vehicle's descendants, not
the loads on the animals pulling it. Preserve nested contents on a transfer, but require an explicit
ownership decision for those contents rather than assuming that selling a bag also sells what
somebody else put in it.

For a dismissed Paladin mount, leave the custody links intact and mark its carrier root unavailable:
no descendant can be accessed, equipped by someone else, or retrieved remotely. On mount death,
relocate top-level gear to tracked world custody; a descriptive location ID is optional, and
container relationships stay intact. Neither case requires minting replacement IDs. The
ledger-backed mount transition is implemented. Do not populate the legacy mount gear list alongside
ledger custody.

Show a dropped instance on the sheet as **Dropped**, without counting it as carried or equipped.
This is a view of the same instance at a world location, not a second inventory record. Pickup
reassigns custody of that instance. An explicit **Leave behind** request is a player proposal the DM
confirms in the campaign ledger (owner ruling 2026-12-14); the confirmation removes the instance
from tracking, and there is no expiry timer. The request removes nothing on its own and any move
withdraws it. If a dropped container has contents, expose them before requesting and confirming so
nothing is silently lost. A confirmation whose contents changed since the proposal refuses; the
player re-proposes over the new contents.

## Verified lifecycle and current limits

[Custody tests](../tools/test_item_custody.py) move nested gear from a character to an ordinary
puller and then a Paladin mount. They check that dismissal hides the mount's gear, recall restores
access, and death leaves the container and its contents at a confirmed world location. The ledger
also handles mundane purchases and sales, a copper-valued purse, tracked storage, and explicit
leave-behind requests the DM confirms. All 14 pulled vehicle catalogue entries can be purchased and
sold: purchase requires a generic world-held custody record with no campaign-specific location ID,
and that record remains unchanged through sale while ownership changes. World location IDs remain
optional for campaign-agnostic play. Dropping, storage, party-member removal, vehicle purchase, and
mount-death custody transitions all work without a campaign map or location identifier. Vehicles
cannot be assigned to a character inventory or nested in another container. Standard merchant offers
continue to use the configured sale fraction of listed market price; linked magical items without a
supported listed price remain unavailable for ordinary purchase or sale until their pricing basis is
defined. Stated container content limits, the saddlebags' mount-only light load, container wear
slots, and vehicle cargo are enforced; reach stays caller-confirmed.

Magic arms and armor use the ledger for composed loot. Immediate magic item uses share inventory,
encounter actions and effect state, and timed wondrous items and tomes keep their own item or
recipient state. Read-only crafting previews do not spend resources or finish an item.

## Next: DM-facing custody and delayed transactions

Specific cursed loot uses ordinary item instances and can have a DM-selected apparent name, just
like other loot. The allowlisted player inventory is the only current masked view; raw equipment,
sheet and ledger data remain private. A future DM service should authorize state changes and decide
whether reveals are shared or per observer. Equipping alone is not a universal reveal trigger.

Delayed activation and crafting jobs should use the shared campaign clock and coherent state
commits; never create a second inventory or change identity to spend uses. Physical coin custody is
out of scope.
