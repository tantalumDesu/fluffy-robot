# Integration pass — plan (HIGH PRIORITY, not yet executed)

Status: **PLANNED — hold until the owner says go** (owner ruling 2026-12-06: "Put as high priority
an integration pass encompassing all the machines, not just those from this session, and expect to
plan it first. Hold off on executing it though"). This document is the plan of record; the next
implementation slice after the current one executes it stage by stage. Nothing here invents
mechanics — every interaction exercises transactions that already exist, and any seam the machines
cannot compose gets recorded as a stay, not papered over.

## Goal

Pin that the engine's machines compose as one system: shared ledger state, one campaign clock, one
encounter machinery, one sheet resolver — not 30 islands that each pass alone. The unit suites prove
each machine; this pass proves the seams between them, end to end.

## Machine inventory (the subjects)

| Domain                | Module(s)                                             | Transaction surface                                                                                     | Pinned today by                                         |
| --------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Custody & slots       | `item_custody`, `equipment_slots`                     | add/buy/sell/transfer/drop/store/leave-behind, equip/unequip, mount slots, checkout loans               | `test_item_custody*`, `test_item_checkout`, mount tests |
| Containers            | `item_containers`                                     | place/retrieve, turn inside out, bag/hole rupture pair                                                  | container tests                                         |
| Command words         | `item_command_word`                                   | plan/speak, toggles, daily + rolling-week windows, charge pools, uses-ever                              | `test_item_command_word`, family tests                  |
| Timed powers          | `magic_item_use`                                      | `use_wondrous_timed_power`, `active_wondrous_effects`                                                   | `test_wondrous_powers*`                                 |
| Spell trigger / UMD   | `magic_item_use`                                      | `use_trigger`, `preview_trigger` (UMD DC 20, nat-1 lock)                                                | `test_staff_umd`, trigger tests                         |
| Consumables & doses   | `magic_item_use`                                      | doses, salves, beads (hurl/detonate), chime, patch, pearl, candle, incense, glue, silversheen, pigments | consumable tests                                        |
| Delayed activation    | `item_delayed`                                        | begin/complete/interrupt reserve-at-begin/debit-at-completion                                           | `test_item_delayed`                                     |
| Scrolls               | `scroll_inscriptions`                                 | register, entry plan, use (mishaps)                                                                     | `test_scroll_inscriptions`                              |
| Summons               | `item_summons`                                        | animate/revert, bag draws, month windows                                                                | `test_item_summons*`                                    |
| Cursed                | `cursed_items`, `cursed_traps`, `sphere_annihilation` | don traps, use traps, hypnosis, sphere control/gate/annihilation                                        | cursed/sphere tests                                     |
| Intelligent           | `intelligent_items`                                   | generation, ego, misalignment, dominance + consequences                                                 | intelligent tests                                       |
| Artifacts             | `artifact_machines`                                   | deck, staff (powers/absorb/retributive), hammer, book, talismans, orbs                                  | artifact machine tests                                  |
| Crafting              | `crafting_jobs`, `magic_item_creation`                | start/work/abandon/complete on granted days                                                             | `test_crafting_jobs`                                    |
| Composed & identified | `composed_items`, `magic_item_grants`                 | register composed definitions, magic loot, identification                                               | composed tests                                          |
| Beads (strands)       | `prayer_beads`                                        | `use_bead` (reveal gate, spell-trigger beads, karma, summons)                                           | `test_prayer_beads`                                     |
| Spell storing         | `spell_storing`                                       | `store_spell`, `cast_stored_spell`                                                                      | `test_spell_storing`                                    |
| Blade relations       | `blade_relations`                                     | place/draw blade, 3/day keen edge                                                                       | `test_blade_relations`                                  |
| Scrying               | `crystal_ball`                                        | `scry`, `use_ball_power`                                                                                | `test_crystal_ball`                                     |
| Elemental command     | `elemental_command`                                   | activate, charm trade-off, per-element powers                                                           | elemental tests                                         |
| Mount relation        | `equipment_slots`, `item_custody`                     | mount slots, horseshoes, tack                                                                           | mount-footwear tests                                    |
| Sheet consumption     | `derived_stats`, `sheet_effects`, `effect_state`      | `active_effects` pairs → sheet lines, `apply_spell`                                                     | sheet tests per family                                  |
| Clock                 | `game_time`                                           | encounter clock, day/week/month windows, `spend_action`                                                 | `test_session_scenario`                                 |

## Shared substrate (the seams the pass must exercise)

1. **One ledger**: every machine mutates `itemsByInstanceId` state via deepcopy-and-return; a
   scenario must carry one inventory through many machines without state forks.
2. **One clock**: encounter rounds (`encounter_clock`, `spend_action`), campaign days (`day_id`),
   rolling week windows (`now_seconds`), month windows (`monthIndex`). Cross-machine tests must
   cross boundaries (a daily budget at the day boundary; a week window at day 7; a month window at
   the 30-day boundary).
3. **One effects pipeline**: `apply_spell` instances → `active_effects` pairs → `derive_sheet`
   consumption (threat ranges, DR, energy resistance, aerial modes, appearance glamers, spell
   resistance).
4. **One receipt ledger**: `resolvedItemUses` attempt IDs are globally unique across machines; a
   scenario reusing an ID across two machines must refuse.
5. **One equipment truth**: slots (body/hands/rings), mount slots, container nesting, and the
   sheet's worn/possessed/wielded grant scopes agree through every machine.

## Stages (execute in order; each lands green with all `--check`s 0)

1. **Acquisition-to-sheet spine.** Purchase/loot → identification → registration → equip → grant
   consumption on the sheet → command-word activation → expiry. Extends `test_session_scenario.py`
   (it already pins identification, delayed augury, economy, crafting, one timed power) with: a
   second machine on the same actor, a week-window power, and a day-boundary reset. Acceptance: one
   state object flows through all of it.
2. **Storage & custody cluster.** Container nesting + checkout loan + leave-behind + month-window
   summon while stored; cursed don-trap firing on an equip from a container; sphere contact while
   inside a bag of holding's extradimensional space (the prose ban gets recorded if the machines
   cannot compose — do not invent).
3. **Casting-side cluster.** Spell-storing ring stores a bead-castable spell, casts out through the
   trigger rule; scroll-inscribed spell into the ring (the minor ring's scroll path); metamagic rod
   cast on a stored spell's re-cast; delayed activation of a staff power; UMD lockout interacting
   with rage. Acceptance: typed spell effects land on the sheet from three different delivery
   machines.
4. **Hostile-item cluster.** Intelligent item ego/dominance during a command-word activation; curse
   trap firing mid-scenario and its removal path; artifact machines (staff charge economy +
   retributive explosion; deck draw consequences; orb attunement) sharing the same clock and
   receipts.
5. **The 2026-12-06 machines, composed.** Crystal ball scry → suggestion power; scabbard keen edge
   on a wielded blade + improved-critical interplay on the sheet; spell-storing major holding a
   scrying-tier spell; elemental command activated by the confirmed condition →
   stoneskin/resist-energy/air-walk consumed by the sheet; horseshoes mount + saddlebags + vehicle
   on the same recorded mount.

## Cross-machine interactions explicitly to pin

- Attempt-ID uniqueness **across** machines (one `resolvedItemUses` ledger).
- Day/week/month boundaries: every cadence kind in one scenario.
- The rage blocker, the nat-1 UMD lock, and the save lockouts (scrying 24 h) as cross-cutting gates
  in one actor's day.
- Charge pools vs uses-ever vs daily limits on one item class (ram, staff, wishes).
- Sheet consumption of typed effects delivered by **three** different machines.
- The elemental-command masquerade (appears as a lesser ring until activated) against the
  identification chain's recorded result.

## Non-goals

- No new mechanics; no re-typing; stays stay recorded.
- No performance/benchmark work.
- The pass does not replace per-machine unit suites; it adds seam coverage.

## Definition of done

Every machine module above appears in at least one cross-machine test; the five substrate seams each
have an assertion; `python -m unittest discover -s tools` green; `untyped_entries --check`,
`organize_core --check`, `audit_docs` all 0; UNTYPED-ENTRIES.md unchanged by the pass itself;
CANON-AUDIT/HISTORY dated entries per stage.
