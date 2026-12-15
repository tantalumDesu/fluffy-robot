# Item lifecycle — campaign rules

These are campaign bookkeeping rules implemented by the item ledger in `tools/item_custody.py`, not
D&D 3.5 RAW. There is no automatic deletion.

- **Identity:** `itemId` identifies the current catalogue definition. An item that changes form or
  is modified can swap `itemId` without changing `instanceId`. Prefer an alphanumeric original-owner
  prefix on the instance ID when the first owner is known at creation; keep original ownership
  separately and never rename an existing instance to update ownership.
- **Transfer:** A permanent transfer sets `currentOwnerId` to the new owner and clears the former
  holder's equipment assignment. It preserves `instanceId`, original ownership, and item state.
  Dropping changes location, not ownership; lending changes custody, not ownership.
- **Concealed loot:** An apparent name and reveal state travel with the item instance. Reveals are
  tracked per observer — a reveal can name the observers who know (cumulative) or be public — and
  player-facing inventory uses an allowlisted view; raw sheet and inventory projections stay
  private.
- **Dropped items:** Keep the item instance visible on the character sheet as **Dropped**. It is no
  longer equipped or part of the character's carried load. It remains tracked until picked up or
  left behind through the DM-confirmed request below; there is no automatic expiry or proximity
  timer.
- **Stored items:** Deliberate storage stays tracked at a world location, outside carried load.
  Reachable stored and dropped containers can receive or release gear, within their stated content
  limits (STARTING EQUIPMENT.txt). Purse coinage is not stored in containers.
- **Leave behind:** The player proposes with **Leave behind** on the character sheet (owner ruling
  2026-12-14: the player proposes, the DM confirms). The proposal marks the instance as a pending
  request and removes nothing; it takes effect when the DM confirms it in the campaign ledger,
  removing the instance from tracked play, not its shared catalogue definition. Picking the item up
  or moving it withdraws the request. If the container's contents change after the proposal, the
  DM's confirmation refuses and the player re-proposes over the new contents.

## Closest RAW analogues

The 3.5 combat action rules distinguish dropping an item (free action) from picking one up (a move
action that normally provokes an attack of opportunity). The rules for attacking objects use
hardness and hit points to resolve actual damage or destruction. Neither mechanism makes ordinary
dropped items expire on a clock or grants a proximity-based recovery window. Leaving an item behind
to remove it from tracking is a campaign bookkeeping choice, not RAW destruction.

See [Rules pending an implementation decision](pending-rules.md) for open questions.
