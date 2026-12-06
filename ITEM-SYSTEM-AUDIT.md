# Item-system audit — 2026-12-03

User pin: audit the whole item system for thoroughness and extensibility before extending the
magical items list fully, with the create-a-magical-item → add-to-inventory process receiving extra
attention. Everything below was verified by executing the live code paths, not by reading the design
docs alone. Verdict up front: **the item system is thorough for what it claims, fails closed
everywhere it should, and extends through clean per-class recipes; the one leg this audit found
unfinished — the crafting-job engine — has since landed honoring every source-anchored parameter,
completing the creation→inventory process end to end (the dated record is
[HISTORY.md](HISTORY.md)).**

## 1. System map (what exists)

| Layer            | Module(s)                                         | Corpus                                                                                                                            |
| ---------------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Definitions      | `organize_core` item tables                       | `inventory.itemsById` — 1,959 items: 502 gear, 77 weapons, 21 armor/shields, 1,359 magic                                          |
| Accessory tables | `magicAccessoryTables`                            | potions/oils 85, rings 46, rods 36, staffs 21, wands 81, arcane scrolls 406, divine scrolls 328 — all tables linked, zero missing |
| Wondrous         | `wondrousItemTables` + `wondrous_items`           | 300 rows, 0 unlinked, 0 price conflicts, reference-only resolution; 300 definition entries of which 47 carry typed grants         |
| Cursed           | `specificCursedItemsById`                         | 30 entries, cross-references resolve, never auto-apply                                                                            |
| Creation         | `magicItemCreation` + `tools.magic_item_creation` | 2 typed recipes, 6 materials, 85 effects (67 typed / 18 reference), pricing tables, limits, crafting economy                      |
| Custody          | `tools.item_custody` + `equipment_slots`          | instances, owners, carriers/containers/world, slots, purchases, sales, purse, mount integration                                   |
| Composition      | `tools.composed_items`                            | campaign definitions overlay canon by typed ID, never display name                                                                |
| Sheet            | `derived_stats` inventory-backed path             | worn grants, wielded-weapon grants, combat profiles, item DR, negative levels, alignment                                          |
| Use              | `item_combat`, `test_magic_item_use`              | wand/staff/rod/scroll/potion/elixir workflows with charges, pools, UMD locking                                                    |

`audit_core` keeps the corpus lossless against the TXT files (raw lines, source anchors, unknown
prices preserved as `None` rather than guessed). 71 tests across eight item test files pin the
behaviors cited below; the full suite is 760 green at the audit commit.

## 2. The extra-attention path: create a magical item → add it to inventory

Verified live, stage by stage, for a composed loot longsword (alchemical silver, +1, keen):

1. **Compose and validate** — `preview_creation(acquisition='loot')` returned `canRegisterLoot` only
   after the confirmed base fact (`steelWeapon`) was supplied; with a wrong effect ID it failed
   closed with blocker `unknown-effect`. Legal selections come from the transcribed tables only;
   there is no name parsing anywhere in the path.
2. **Record and mint** — `register_magic_loot` wrote one campaign definition under a stable
   `custom:` ID (refusing to shadow canon) and minted exactly one custody instance owned by the
   receiving actor. No purse was touched.
3. **Equip** — `equip_item` slotted the weapon (`hand='primary'`); `allocate_slots` accepted the
   grip and would have refused an occupied slot or an ineligible slot ID.
4. **Project** — the ledger-backed `derive_sheet` applied the enhancement: attack +1 (BAB 6 + Str
   3 + enhancement 1 = 10), keen moved the threat minimum 19→17, the attack line carried
   `damageBypassTags: ['magic', 'silver']`, and — a subtle correctness check —
   `weaponDamageModifier` came out 0, not 1, because alchemical silver's typed −1 damage modifier
   (stacking `sum`) cancels the +1 enhancement damage exactly as the material rules require.
5. **Move it around** — `transfer_item` changed the owner without touching identity or composition;
   `drop_item` put it at a tracked world location; re-transfer returned it to a carrier. Equipment
   assignments clear when an equipped item moves.

Verdict per leg:

- **Compose/validate: solid.** Fail-closed on unknown IDs, unknown slots, incompatible slot
  intersections, unsupported grant shapes, and missing base facts; blockers and missing facts are
  reported as distinct IDs so the caller can tell disqualification from missing information.
- **Add-to-inventory (loot): solid.** The full loop compose→custody→equip→sheet works with no
  duplication of item or benefit, and removal/transfer stops passive effects because grants flow
  only through equipped assignments.
- **Crafting jobs: not built — deliberately.** `canCraft` is hardcoded false even for a fully
  eligible proposal (pinned by tests); there is no job ledger, XP spend, interruption, or completion
  transaction. This is the one leg standing between "solid" and "complete" for _creating_ (as
  opposed to finding) a magical item into an inventory. The canon parameters the job engine must
  honor are already typed and source-anchored (`crafting`: spend-at-start, one item at a time with
  wasted materials, 1 day per 1,000 gp, 8-hour days, potion exception; per-recipe prerequisite-spell
  asymmetry where armor pays components and XP but weapons subsume both, both expending slots daily;
  the binding weapon-only glow decision; the +5 actual vs +10 pricing caps; 50 creation charges for
  wands/staffs). `magic-item-creation-design.md` already specifies the commit-once design and the
  end-to-end regression (craft, reject incompatible, equip, transfer) to write when it lands.
- **Purchase/sale boundaries: fail closed, one gap.** Named magic items carry no `priceCp`, so a
  store purchase refuses them ("no listed purchase price") — correct: market values live in the
  creation tables, not the store. `priceQuote` is fully wired for standard compositions (verified:
  +1 longsword = 2,315 gp market, 1,000 gp supplies, 80 XP, 2 work days, sources anchored) and
  `register_magic_loot` records `marketPriceCp` when quoted. **Gap:** `quote_sale` reads only
  `priceCp`, so composed loot cannot be sold through the standard merchant flow even when a market
  value was recorded — safe (it refuses, never guesses), but the sell side of the loot loop needs
  `marketPriceCp` wiring or an explicit campaign ruling.

## 3. Thoroughness findings

- Coverage counts above are complete against the TXT tables with zero unlinked rows, zero missing
  tables, and zero price conflicts; `audit_core`'s losslessness checks are green.
- Where behavior is not automated, the boundary is declared in data (`status: 'reference'`,
  `resolution: 'reference-only'`, `manualPropertyIds`) rather than silently dropped — 18 arms/armor
  effects and 219 wondrous items are explicitly reference-only.
- Subtle rules verified live: silver damage −1, keen threat-range doubling, magic+silver bypass
  tags, masterwork instanced (not catalogue-wide), armor/shield dedicated slots, weight and purse
  denominations threaded through the ledger path.
- The previously documented "deliberately not implemented" list (CANON-AUDIT, crafting jobs through
  staff UMD tracks) matches the code exactly as of this audit — every claim re-verified.

## 4. Extensibility findings

Extension recipes, per class of addition, each touching only the layer it belongs to:

1. **New mundane item** — one source-backed row in the item tables; it lands in `itemsById` and is
   purchasable if priced. No code.
2. **New magic weapon/armor effect** — one trait row in `magicItemCreation.effectsById` with a
   `combatProfile` payload (56 typed effects use 18 payload shapes, each consumed by dedicated code)
   plus its consumer; anything uncovered keeps `manualPropertyIds` so the description shows without
   implying automation.
3. **New material** — a `materialsById` entry; composition, slot intersection, weight, and armor
   adjustments flow from the trait payload through `effective_item_core` unchanged.
4. **New wondrous family** — `wondrous_items` link (data) + typed grant families; untyped rows stay
   reference-only by default, so extension cannot accidentally activate something.
5. **New recipe** — `recipesById` entry; combination rules stay recipe-owned.

Risks that the design already contains rather than hides: campaign definitions overlay canon by
typed ID with a hard conflict check; grant shapes are whitelisted (an unsupported grant raises
rather than half-applies); slot intersections must intersect to a real body slot; prices are never
inferred from bases or names. Adding item _kinds_ (a fourth kind beyond weapon/armor-shield/
magic-accessory) is the one extension that does require touching `allocate_slots`, `inventory_for`,
and `effective_item_core` together — acceptable, but worth knowing before designing any new kind.

## 5. Gap dispositions (current state; the dated slice record lives in [HISTORY.md](HISTORY.md))

1. ~~**Crafting-job engine**~~ — **implemented** (`tools/crafting_jobs.py`, pinned by
   `tools/test_crafting_jobs.py`): one job per creator, supplies debited at start, XP paid at start
   by the caller and recorded for audit, one work day per 1,000 gp with the daily prerequisite-slot
   confirmation, abandonment wasting materials and XP, and completion enchanting the base instance
   in place. Fractional quotes refuse rather than round; the glow decision is captured at start,
   binding and weapon-only; upgrades stay out (no local source text for pricing the difference).
2. ~~**Composed-loot sale**~~ — **implemented**: `quote_sale` honors a recorded `marketPriceCp` as
   the sale basis for composed definitions and still refuses when neither a listed price nor a
   market value exists.
3. ~~**Command-word / use-activated activation as generic methods**~~ — **implemented**
   (`tools/item_command_word.py`, pinned by `tools/test_item_command_word.py`): per-family
   transcribed timing (rings standard/no-provoke; armor, shield, weapon standard/provoke; wondrous
   caller-confirmed from item prose), position checks, rage blocking from BARBARIAN.txt's typed
   `blockedActivationMethodIds`, idempotent attempt receipts, encounter action spend, and
   toggle/daily-use instance counters. Use-activated items keep no activation transaction with
   `use_activated_guard` refusing pack storage. Anchored `activationTimingByMethodId` rows exist for
   both methods; per-power world effects stay with typed consumers or the DM.
4. ~~**Named arms/armor effects and specific items**~~ — **complete** (pinned by
   `tools/test_named_effect_powers.py` and `tools/test_specific_items.py`): the 16 named abilities
   are typed `combatProfile` payloads with prose guards and creator requirements (defending and
   arrow catching wired; the activation powers run through the gap-3 engine; the remaining world
   effects are visible payload shapes for typed consumers, per the vorpal precedent), and all 54
   `specificItemsById` rows compose with recorded price divergences, never reconciled. Four
   single-ammunition rows stay unregistrable until a single-instance ammunition base is wired; the
   javelin of lightning registers manual-only.
5. **Remaining wondrous items** — **mostly typed; 92 stay reference-only across the remaining
   families (wondrous 79, artifacts 13 — every family's recorded design need is typed,
   the rings family fully closed).** The typed set: the
   worn/possessed grants, all ten pearls of power, all five amulets of mighty fists, the named
   single items (gauntlets of ogre power, circlet of persuasion, lens of detection, robe of eyes,
   mantle of faith, pale green ioun stone), goggles of night (the senses grant), restorative
   ointment, all seven necklaces of fireballs (`beadProfile` with `hurl_bead` and
   `detonate_remaining_beads`), the chime of opening, the robe of useful items (`patchProfile`), the
   pearl of the sirines (typed per its prose reading), and the spell-equivalence family — boots of
   speed, winged boots (through the generic timed-power transaction `use_wondrous_timed_power`),
   cloak of the manta ray, boots of the winterlands, necklace of adaptation, mantle of spell
   resistance, scarab of protection, and the circlets of blasting. The compared spells that unlock
   the rest (spider climb, levitate, overland flight, air walk, fly) are typed in the spell catalog.
   The complete adjudication list with canon text and per-family notes is generated to
   `UNTYPED-ENTRIES.md`. The rings family typed in the 2026-12-05 ring-powers slice (12 of
   the 35 reference-only rings, through the at-will timed-power mode and payload grants) and
   the rods family in the 2026-12-05 rod-powers slice (7 of 18, under a new transcribed 'rod'
   command-word policy with caller-confirmed actions and payload powers); the 2026-12-06
   remainder batch closed both (rings 28 of 35 on the family baseline; rods 18 of 18, with
   prose-stated actions riding verbatim and physical manipulations defaulting to a move
   action per the ruling); the same day's store/expend machine typed the three
   spell-storing rings and the vibrant purple prism (`tools/spell_storing.py`), the
   scabbard's cross-item blade relation landed (`tools/blade_relations.py` — the 3/day
   keen-edge cast pins the blade's item instance for the sheet resolver), the five
   crystal balls typed on the scrying sensor machine (`tools/crystal_ball.py`), and the
   four elemental-command rings closed the rings family on the activation machine
   (`tools/elemental_command.py`); the summon machines
   (figurines, stone horses, bags of tricks — `tools/item_summons.py`; the marble elephant
   joined them when the month convention resolved), the container family (`tools/item_containers.py`, the
   bag/hole rupture pair included), the consumables, and the uniques landed the same day; the
   specific cursed items, the intelligent-item rules, the fifteen artifacts, and the artifact
   machines (`tools/cursed_items.py`, `tools/cursed_traps.py`, `tools/sphere_annihilation.py`,
   `tools/intelligent_items.py`, `tools/artifacts.py`, `tools/artifact_machines.py`) closed the
   item sources. The 2026-12-06 prayer-beads slice (`tools/prayer_beads.py`) typed the three
   strands with their bead inventories and the activation machine — every bead-castable spell
   is typed (the queued "type karma/summons/wind walk first" resolved on recon: karma and
   summons are item effects, not spells; wind walk typed with the transmutation slices).
   The 2026-12-06 vocabulary batch (`tools/vocab_items.py` + the
   `wearerGate`/fact consumption in `tools/derived_stats.py`) typed seven more ioun stones
   (clear spindle, iridescent spindle, pearly white spindle, dark blue rhomboid, orange prism,
   and the two absorbing ellipsoids), the cloak of arachnida, the belt of dwarvenkind, the robe
   of the archmagi, and the five golem manuals, adding the generic grant vocabulary:
   sustenance, regeneration, feat grants, caster-level bonuses, spell absorption with the
   burn-out clock, immunity (with the web-movement exception), language grants, trait grants,
   and the wearer-race / wearer-tradition gates. See the CANON-AUDIT entries. Deliberately kept reference, with reasons: bracers of archery (competence
   gated on pre-existing bow proficiency the bracers themselves grant), salve of slipperiness
   (per-flask consumption unstated — not invented), unguent of timelessness (object-targeted),
   the spell-storing family and the five crystal balls (typed 2026-12-06 on the
   shared store/expend machine `tools/spell_storing.py` and the scrying sensor machine
   `tools/crystal_ball.py`), and eyes of petrification (untyped petrification
   gaze). The containers are typed; volume limits, living-creature air, and
   overload piercing stay caller-adjudicated by design (recorded in the container slice). The
   rings family closed with the four elemental-command rings on the activation machine
   (`tools/elemental_command.py`, 2026-12-06 — the scrying sensor, store/expend, and blade
   relation machines landed the same day). No open design need remains in the tail. The
   6-ft-by-9-ft carpet is
   flagged broken
   (2026-12-06: a known mistake
   for this edition — the market row carries no capacity/speed row and none is awaited;
   the mount-slot relation resolved the same day and the horseshoes pair typed on it). The
   flight-item slice resolved 2026-12-06 to the
   two no-cadence typings (wings of flying, hat of disguise — at-will on each item's own CL
   duration cap); the slippers and the transcribed carpets were already typed. The
   campaign clock's month convention resolved 2026-12-06 as 30 fixed days (`day//30`): the
   marble elephant and the goat of travail animate on it (`tools/item_summons.py`).
6. ~~**Scrolls, staff UMD, delayed activation, checkout**~~ — **implemented** (pinned by
   `tools/test_scroll_inscriptions.py`, `tools/test_item_delayed.py`, `tools/test_staff_umd.py`, and
   `tools/test_item_checkout.py`): multi-inscription scrolls with the transcribed mishap rules, the
   DC 20 staff UMD track without a confirmed casting state, reserve-at-begin/debit-at-completion
   long activations on the campaign-clock deadline queue, and the transfer-plus-loan-record checkout
   transaction.

## 6. Verdict

The system is thorough for everything it claims to own, honest about everything it does not, and
extends through per-class data-and-consumer recipes without cross-layer edits (except new item
kinds). The create-magical-item → add-to-inventory process is solid end to end: found and composed
items, and — with the crafting-job engine landed, honoring every parameter this audit typed and
anchored — crafted items too. The gate this audit was pinned against is satisfied: extending the
magical items list proceeds on the typed-family recipe, with the reference-only remainder tracked in
[`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md). The whole composition — ledger custody and the clock,
crafting on granted days, activation transactions, the player boundary — is pinned end to end by
`tools/test_session_scenario.py`.
7. **Intelligent items and artifacts** — **rules, catalogue, and machines landed 2026-12-05.**
   `inventory.intelligentItemRules` transcribes the user-supplied INTELLIGENT & ARTIFACTS
   source (deliberately not committed; the owner supplies it — `.gitignore` records this): the
   alignment/capabilities/lesser/greater/purpose/dedicated d% tables parse from the file at
   bake time, the prose rules are verbatim-guarded, and the machine
   (`tools/intelligent_items.py`) scores ego from the parsed point table, resolves generation
   rolls with count and duplicate-power checks, carries the misalignment pickup levels
   (1/2/3 by ego band, exact or starred-portion correspondence), the dominance check
   (Will DC = ego), and `dominance_consequences` (the dominant item's demanded concessions
   and harsher measures parse from the prose bullet lists; the dedicated power's refusal
   survives owner dominance; the 60-foot rivalry and never-silenced clauses ride the receipt).
   `inventory.artifactsById` holds the fifteen artifacts; thirteen mint as `artifact:*` items,
   while the sphere of annihilation and the talisman of the sphere cross-reference their
   existing machines. `tools/artifact_machines.py` runs the per-artifact machines, all
   pinned by `tools/test_artifact_machines.py`: the deck of many things (announce-before-draw,
   the 1-hour draw window, replacement with fool/jester discard, the jester's elected two
   extra draws, the fool's mandatory redraw, forced flip-outs, per-card structured facts
   guarded against the verbatim effect text), the staff of the magi (0/1/2-charge power
   activation with insufficient-charge refusal, spell-level absorption that never tells the
   wielder the count and explodes past the 50-charge limit, the purposeful retributive strike
   with its 8/6/4 damage bands, DC 17 Reflex half, and the d% plane-travel-or-destroyed
   breaker), the hammer of thunderbolts (full effect gated on the equipped belt of giant
   Strength + gauntlets of ogre power + known identity, the Fort 20 giant-death strike whose
   damage applies regardless, the hurled thunderclap at Fort 15 within 90 feet), the book of
   infinite spells (caller-inscribed page natures, the 1-or-4 casts-per-day caps by class-list
   membership, the condition-keyed page-turn chances, the vanish when the last page turns),
   the talismans of pure good / ultimate evil (the solid-ground gate, the purity rule that
   grants the DC 19 Reflex save only when the wielder is impure, the 6-charge drain, the
   6d6/8d6 touch damage by alignment kind), the talisman of reluctant wishes (the DC 15
   Charisma touch with the natural-20 binding, the failed check's 5d6 discard, wishes drawing
   down the owed count, expiry leaving the 10,000 gp diamond), and the orbs of dragonkind
   (variety attunement, the keyed 500-foot dominate at Will 25 with SR useless, the 3/day
   breath weapon, the once-per-round 10th-level individual powers, the gold Orb's once-per-day
   borrowed powers and the Will 23 possessor domination). Shadowstaff and moaning-diamond
   summons stay caller-adjudicated creatures; the shield's paladin spellcasting stays a
   reference profile (no typed slot-grant vocabulary).
