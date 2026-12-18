# Item custody audit — 2026-12-15

A focused audit of the whole inventory/item custody system: `tools/item_custody.py` (the custody
engine), `tools/campaign_ledger.py` (the DM layer's inventory surface), the adjacent engines
`tools/item_purchase.py`, `tools/equipment_slots.py`, `tools/vehicle_load.py`, the player-view
boundary in `tools/loot_visibility.py`, their tests, and the design/lifecycle/integration docs.

Method: a line-by-line read of the engine and DM layer; every documented invariant probed at runtime
against the built `dnd-core.json`; test pins cross-checked against doc claims. Findings below are
classified **bug** (code contradicts its own documented invariants), **boundary** (the player/DM
line), **consistency** (API behavior diverges from the codebase convention), **drift** (docs vs
code), and **policy** (needs an owner ruling). Bugs and drift are fixed in this batch with pins; the
policy question was resolved the same day on owner approval (the snapshot guard, finding 8).

## Verdicts

| #   | Finding                                                                                                                                                        | Class       | Resolution                                                        |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- | ----------------------------------------------------------------- |
| 1   | `remove_party_member` unpacked nested contents into individual world roots                                                                                     | bug         | Fixed: only directly carried gear moves; containers keep contents |
| 2   | DM-layer `purchase_for` refused every pulled vehicle while custody `buy_items` supports all 14                                                                 | bug         | Fixed: shared `purchase_location_for`; both layers match          |
| 3   | Unknown instance IDs raised `KeyError` instead of the codebase's `ValueError` convention                                                                       | consistency | Fixed: `Unknown item instance` across the entry points            |
| 4   | Player view accepted where the ledger belongs: `add_party_member` succeeded; 13 further ops crashed instead of refusing                                        | boundary    | Fixed: `_require_ledger` on every DM op + full sweep pin          |
| 5   | Location attribution shapes were lax (stray `droppedByActorId` without `dropped`, non-string actors)                                                           | consistency | Fixed: validated against the matching flag and a nonempty ID      |
| 6   | `drop_item` on an already-world item lost the actor hint (`store_item` preserved it)                                                                           | bug         | Fixed: `drop_item` mirrors `store_item`'s derivation              |
| 7   | `item-custody-design.md` still said the leave-behind choice was sheet-only "with room to restrict it to the DM later"                                          | drift       | Fixed: propose/confirm ruling documented                          |
| 8   | A container's contents can grow between the leave-behind request and the DM's confirmation; the recorded contents flag covers items the player never previewed | policy      | Fixed on owner approval: the proposal snapshots its instance set  |
| 9   | Hygiene: duplicated state lookup in `leave_behind`; dead `revealed = False` in `identify_item`'s save branch                                                   | drift       | Fixed                                                             |

## Findings in detail

1. **Party removal unpacked containers.** `remove_party_member` moved every instance whose root was
   the leaving actor, including items nested inside their containers — each nested record was
   rewritten to its own world root. That contradicted the documented move invariant ("Moving the
   container moves its contents without rewriting individual records", `item-custody-design.md`) and
   the mount-death precedent ("container relationships stay intact"). Now only directly carried and
   worn gear moves; a relocated container keeps its nested contents. Pinned in
   `test_leaving_a_party_member_keeps_containers_intact`.

2. **DM-layer vehicle purchases refused.** `purchase_for` minted every unit at `kind='carrier'`, so
   a pulled vehicle hit `add_item`'s world-only rule and the whole purchase refused — while
   `buy_items` (the same purchase flow one layer down) minted the vehicle as a world-held record.
   The design doc promises all 14 vehicles "can be purchased and sold". The landing rule is now one
   shared helper, `purchase_location_for`, used by both layers. Pinned in
   `test_purchase_for_holds_purchased_vehicles_in_world_custody`.

3. **Unknown instances raised `KeyError`.** `move_item`, `leave_behind`, `request_leave_behind`,
   `preview_leave_behind`, `replace_item_definition`, `equip_item`, and `quote_sale` surfaced a bare
   `KeyError('ghost')`. The codebase convention is a `ValueError` with a pinned message; every entry
   point now raises `Unknown item instance`. Pinned in
   `test_unknown_instances_and_attribution_shapes_fail_closed`.

4. **The player/DM boundary was enforced in only some places.** `_require_ledger` guarded six
   operations; the rest of the DM surface either crashed accidentally (`KeyError`, `TypeError`,
   `AttributeError`) or, for `add_party_member`, **silently succeeded on a player view** — a view
   passed where the ledger belongs came back with the intruder on its roster. Every DM operation now
   refuses a player view fail-closed with the documented `clock is DM-side` error, and the existing
   sweep test covers all twenty of them.

5. **Attribution shapes.** `_location` accepted a `droppedByActorId`/`storedByActorId` hint with no
   matching flag (or with a non-string actor), producing locations nothing could interpret. The hint
   now requires its flag and a nonempty actor ID.

6. **Re-dropping lost the actor hint.** `store_item` carried `storedByActorId`/`droppedByActorId`
   forward, but `drop_item` on an already-world item rebuilt the destination from scratch — the
   stored item's attribution disappeared on the way to `dropped`. Both now derive the hint the same
   way.

7. **Doc drift.** The design doc's leave-behind paragraph predated the 2026-12-14 ruling; it now
   describes the player-proposes/DM-confirms flow (alongside `item-lifecycle.md` and
   `integration-guide.md`).

## Finding 8 — resolved: the snapshot guard

A leave-behind request records only whether the player confirmed "the container and its contents".
If contents are **added after** the request, the DM's confirmation sweeps them out under the stale
flag — the player never previewed them (the recorded `removedInstanceIds` keeps it auditable, and
the flag-less cousin correctly fails closed when contents appear). Resolved on owner approval
(2026-12-15) with the snapshot guard: the proposal now records the exact instance set it covers
(`leaveBehindProposedInstanceIds` on the location, wiped with the request flags by any move), and
the confirmation refuses when the current subtree contains anything outside it
(`Contents changed since the request; have the player re-propose`). A set that merely shrank
confirms fine — nothing extra is lost, and the record names what actually left. A request that
predates the guard fails closed to the same re-propose path.

## Verified invariants (probed, held)

One physical location per instance; container cycles refused (the post-move root walk); stated
content limits (fixed pound limits, saddlebags = mount light load, vehicles unlimited with pull
evaluation); unknown weights refused; equipment cleared whenever a location changes; transfers
preserve identity and the original/current owner split; sales refuse non-owned, unreachable, and
non-empty containers and unpriced gear; vehicles stay world-held through purchase and sale (both
layers now); leave-behind is fail-closed both ways — no removal without the player's request, no
request effect without the DM's confirmation, and any move withdraws the request; purses are strict
nonnegative whole copper; the player view is allowlisted and `leftBehind` stays DM-side; mount
dismissal blocks access and death keeps container relationships intact. The adjacent engines
(`item_purchase`, `equipment_slots`, `vehicle_load`) showed no defects in this pass.

## Notes (no action)

- A `buy_items`/`sell_items` zero-line state alias is unreachable: `item_purchase` refuses empty
  maps and non-positive quantities, so every receipt has lines and every returned state is a copy.
- `remove_party_member` drops nothing for an unavailable carrier (the availability gate); in
  practice no party member is ever an unavailable carrier (dismissed mounts are not party members),
  and the unreachability-by-design of dismissed-mount gear is the documented behavior.
- `item_purchase`'s zero vs negative quantity messages differ slightly ("positive" vs "nonnegative
  integer"); the behavior is correct.
