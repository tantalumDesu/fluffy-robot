# Item-system audit — 2026-12-03

User pin: audit the whole item system for thoroughness and extensibility before extending the
magical items list fully, with the create-a-magical-item → add-to-inventory process receiving extra
attention. Everything below was verified by executing the live code paths, not by reading the design
docs alone. Verdict up front: **the item system is thorough for what it claims, fails closed
everywhere it should, and extends through clean per-class recipes; the one unfinished leg of the
creation→inventory process is the crafting-job engine, which is deliberately unbuilt,
source-anchored, and the named next step.**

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

## 5. Ordered gap list (post-audit, updated 2026-12-03 as work lands)

1. ~~**Crafting-job engine**~~ — **landed 2026-12-03** (`tools/crafting_jobs.py`, pinned by
   `tools/test_crafting_jobs.py`): the single allowed job per creator, supplies debited at start, XP
   paid at start by the caller and recorded for audit, one work day per 1,000 gp with the daily
   prerequisite-slot confirmation, abandonment wasting materials and XP, and completion enchanting
   the base instance in place (itemId swap preserving instanceId, ownership, custody and state — no
   duplicate item). The design doc's end-to-end regression is pinned: craft, reject incompatible,
   equip, transfer, sell on the recorded market value. Fractional quotes refuse rather than round;
   the glow decision is captured at start, binding and weapon-only; upgrades remain out (no local
   source text for pricing the difference); double-weapon and ammunition selections stay blocked by
   the existing preview rules.
2. ~~**Composed-loot sale**~~ — **landed 2026-12-03**: `quote_sale` now honors a recorded
   `marketPriceCp` as the sale basis for composed definitions (still refusing when neither a listed
   price nor a market value exists).
3. ~~**Command-word / use-activated activation as generic methods**~~ — **landed 2026-12-03**
   (`tools/item_command_word.py`, pinned by `tools/test_item_command_word.py`): generic command-word
   activation with per-family transcribed timing (rings standard/no-provoke; armor, shield, weapon
   standard/provoke; wondrous caller-confirmed from item prose — details vary), position checks per
   family, rage blocking per BARBARIAN.txt's typed `blockedActivationMethodIds`, idempotent attempt
   receipts, encounter action spend, and toggle/daily-use instance counters (mirroring rod usage).
   Use-activated items keep no activation transaction (the power rides equipment projection) with
   `use_activated_guard` refusing pack storage. `activationTimingByMethodId` gained anchored
   `command-word` and `use-activated` rows. Per-power world effects stay with typed consumers or the
   DM.
4. **Named arms/armor effects and the 18 reference-only abilities** — **abilities landed
   2026-12-03** (pinned by `tools/test_named_effect_powers.py`): all 16 named arms/armor special
   abilities transcribed to typed `combatProfile` payloads with prose guards and construction-line
   prerequisite spells (armor: animated, arrow catching, arrow deflection, bashing, blinding,
   etherealness, glamered, reflecting, undead controlling, wild; weapons: brilliant energy, dancing,
   defending, ki focus, returning, spell storing). The two generic prose rows (fortification, spell
   resistance) stay reference-only tier selectors pointing at their already typed tiers via
   `tierVariantsById`. Creator requirements from prose are enforced (`requiredCreatorClassId` for ki
   focus's monk, `requiredCreatorCasterLevel` 12 for spell storing). Wired consumers: the defending
   weapon's turn-start enhancement transfer (instance state `defendingAcAllocation` moves
   attack/damage enhancement to an untyped AC bonus), and arrow catching's `deflectionVsRangedAc` in
   item defenses (silenced by the command-word toggle). The activation-based powers (blinding
   flashes, etherealness, glamered, reflecting, undead controlling, dancing, animated) run through
   the gap-3 command-word engine with their transcribed per-day limits as caller-confirmed facts;
   the remaining world effects (brilliant-energy AC interaction, autonomous dancing weapon, ki
   channeling, spell storing ledger, wild-shape armor preservation) stay visible payload shapes for
   typed consumers to pick up, per the vorpal precedent. **Named specific items also landed
   2026-12-03** (pinned by `tools/test_specific_items.py`): all 54 `specificItemsById` market rows
   now carry prose-anchored `composition` records — base item, material, typed effects — with the
   row's listed market price kept as the canon value; where the composed quote disagrees the
   divergence is recorded (`named-item-price-divergence`), never reconciled.
   `register_specific_item` / `register_magic_item(specific_id=...)` validates the composition
   through the ordinary loot preview and registers a composed definition carrying `specificItemId`,
   the row price, and the unwired ability text. The nonmagical material pieces (adamantine, cold
   iron, silver, darkwood, mithral, dragonhide) compose with caller-attested base facts, and
   composed definitions now honor an attested masterwork fact. Four single-ammunition rows (sleep
   arrow, slaying arrows, screaming bolt) stay unregistrable until a single-instance ammunition base
   is wired; the javelin of lightning registers manual-only with nothing auto-applied. Gap 4 is
   complete.
5. **Remaining wondrous items** — **in progress, first slice landed 2026-12-03** (pinned by
   `tools/test_wondrous_worn.py`): six items whose powers fit the existing typed vocabulary are now
   `supported-workflow` with prose guards — stone of good luck (+1 luck on saves, all skill checks,
   and ability checks, possessed not worn), cloak of the bat (Hide +5), robe of blending (Hide +10),
   goggles of minute seeing (Search +5, paired lenses), vest of escape (Open Lock +4, Escape Artist
   +6), and the helm of comprehend languages and read magic (Decipher Script +5). Each typed item
   carries `unwiredAbilityText` for its remaining powers (bat-hanging, disguise self at will,
   ceiling comprehension), which never auto-apply. **Second slice, same day** (pinned by
   `tools/test_pearl_of_power.py` and `tools/test_amulet_of_mighty_fists.py`): all ten pearls of
   power are `supported-workflow` — `recall_with_pearl` restores an expended slot whose preparation
   signature is intact exactly as the prose demands (an aid to spellcasters who prepare spells, the
   spell prepared again as if not cast), with per-pearl daily counters, the two-spell pearl's
   different-levels-6th-or-lower rule, and fail-closed slot checks (unexpended, outside-budget,
   negative-level-loss, and spontaneous slots all refuse). The five amulets of mighty fists ride the
   existing natural-weapon enhancement path: an all-attacks grant feeds `attach_sheet_numbers`
   (highest wins, never stacks with magic fang), and the unarmed-strike part of the prose rides
   fallback-weapon-scoped attack/damage modifiers with the magic bypass tag. **Third slice, same
   day** (pinned by `tools/test_wondrous_families.py`): gauntlets of ogre power (+2 Strength
   enhancement, one pair in the hands slot with paired-wear presentation — the +2 lives in the
   description, not a row-name tier), circlet of persuasion (+3 competence on every Charisma-based
   skill through one family grant with a `keyAbility` requires — the sheet resolver now supplies
   each skill's key ability to the modifier matcher), lens of detection (+5 Search, possessed; the
   tracking-conditional Survival bonus is unwired text because no tracking context is typed), robe
   of eyes (+10 competence on Search and Spot from the follow-on paragraph; darkvision,
   see-invisible, flat-footed-Dex, no-flanking, gaze-averting and light-blinded powers are unwired
   text), mantle of faith (damage reduction 5/evil as a worn damage-reduction grant riding the same
   row projection as spell-granted DR), and the pale green ioun stone (+1 competence on attack
   rolls, saves, skill checks, and ability checks — four family grants gated on the confirmed orbit;
   the attack-roll grant rides manufactured attack lines, and natural-weapon attack totals consuming
   attack-roll modifiers remains a documented engine boundary). The handy haversack records its
   three compartment capacities and its contents-don't-count rule in a `containerProfile` but stays
   reference-only like the bags of holding (container weight aggregation is separate work). **Fourth
   slice, same day**: goggles of night introduce a senses grant — darkvision 60 ft as a worn
   face-slot grant the sheet resolver folds into the highest darkvision rating (a dwarf's natural 60
   ft is never lowered, and removing the goggles removes the sense), with the paired-lens
   presentation — and restorative ointment is typed as a multi-application salve (`use_salve` in
   `tools/magic_item_use.py`): five stated applications, the three prose modes (neutralize poison
   placed-or-swallowed, remove disease applied, cure 1d8+5 as cure light wounds), apply-or-swallow
   delivery, per-application receipts carrying the spell equivalent and cure amount for caller-side
   resolution exactly like potion healing. **Fifth slice, same day** (pinned by
   `tools/test_necklace_of_fireballs.py`): all seven necklaces of fireballs are `supported-workflow`
   — bead strengths and counts parsed from the traditional-combinations table into a `beadProfile`
   (each bead detonates as a fireball at Reflex DC 14, half on a successful save, up to 70 feet,
   damage caller-side like every untyped damage spell), with `hurl_bead` spending one bead per
   confirmed throw and `detonate_remaining_beads` recording the failed-save hazard (the necklace
   saves at +7; on failure every remaining sphere detonates simultaneously — the caller rolls both
   saves and confirms the failure). **Sixth slice, same day** (pinned by
   `tools/test_wondrous_uses.py`): the chime of opening is `supported-workflow` — ten stated uses
   per brand-new chime, `strike_chime` spending one sounding per confirmed use with the transcribed
   per-sounding facts in the receipt (one locking form per sounding, effect lands in 1 round, target
   must be visible, silence negates, dispels hold portal and arcane-lock-below-15th, opening
   caller-adjudicated). The robe of useful items carries a `patchProfile`: the twelve standard
   patches (two each of dagger, bullseye lantern, pole, hempen rope, and sack — exact catalog items
   — plus the robe's special 2-by-4-foot steel mirror, which has no catalog match and stays
   caller-adjudicated); `detach_patch` removes one patch per use and spawns the real item into the
   wearer's inventory, refusing caller-adjudicated patches and out-of-range indexes. The efficient
   quiver records its three count-limited compartments (sixty arrow-shaped, eighteen javelin-shaped,
   six bow-shaped objects) and its contents-don't-count rule in a `containerProfile` while staying
   reference-only with the other containers. **A correction applied the same day**: the pearl of the
   sirines is now `supported-workflow` — the pearl enables its possessor to breathe in water as if
   she were in clean, fresh air (a continuous spell-like power comparable to water breathing,
   recorded as `spellLikeComparableTo`), gives an explicit swim speed of 60 feet (a new `adaptation`
   grant the sheet folds into the speed block like a natural swim speed, earning the same +8 racial
   Swim bonus and staying exempt from land-only armor reductions), and grants an exception to all
   checks related to swimming or being submerged for any spell or other action (the "without
   hindrance" clause, surfaced as `underwaterChecksExempt` alongside `waterBreathing` on the senses
   record). The clasp-in-hand or held-to-breast employment condition is recorded on the item; the
   grant applies while the pearl is carried on the person. The necklace of adaptation has since
   landed as well (seventh slice below). **Seventh slice, same day** (pinned by
   `tools/test_wondrous_timed_powers.py`): the remaining spell-equivalence entries follow the
   pearl's reading — an item whose prose compares itself to a spell is typed from the compared
   spell's catalog effects, with the prose additions and exceptions transcribed as facts. Boots of
   speed ("affected as if a haste spell had been cast on it, for up to 10 rounds per day, not
   necessarily consecutive") and boots, winged ("as if affected by a fly spell... three times per
   day for up to 5 minutes per flight", concentration-free) are `supported-workflow` through a
   generic timed-power transaction (`use_wondrous_timed_power`, pinned applying the full typed haste
   and fly effect sets): it validates wear, the transcribed or caller-confirmed activation action,
   rage blocking, and the daily budget — a pooled round budget for boots of speed, per-use-capped
   daily flights for winged boots — and `active_wondrous_effects` feeds the compared spell's typed
   effects into the sheet until expiry. Cloak of the manta ray ("as the polymorph spell, except that
   it allows only manta ray form") gains the polymorph-exception grant plus +3 natural armor and the
   water adaptation facts (tail-spine attack recorded as `unwiredAbilityText`; salt-water immersion
   activates). Mantle of spell resistance (SR 21) and scarab of protection (SR 20 plus a
   twelve-absorption `scarabProfile`, interception caller-adjudicated) ride the spell-resistance
   grant vocabulary. Circlets of blasting minor/major record their searing-light `blastProfile`
   (3d8, and 5d8 maximized to 40) with caller-adjudicated damage. Boots of the winterlands type its
   snow/ice/warmth adaptations (ice crossing horizontal-only) and the necklace of adaptation its
   fresh-air shell (vapor/gas immunity, water and vacuum breathing). 171 reference-only wondrous
   items remain. The complete untyped list — all 254 reference-only definitions across wondrous
   items, rings, rods, and specific cursed items, each with its canon text for caller adjudication —
   is generated to `UNTYPED-ENTRIES.md` by `tools/untyped_entries.py` (pinned by
   `tools/test_untyped_entries.py`; re-run the generator after typing slices). The compared-spell
   backlog that unlocks the remaining reference-only items has started landing in the spell catalog
   itself: spider climb, levitate, true seeing, see invisibility, water breathing, and endure
   elements are typed with real sheet folds (speed, senses, adaptation), so the boots of levitation,
   slippers of spider climbing, and the winterlands/pearl comparisons can ride typed vocabulary
   instead of recorded-only text. The caller-adjudicated spell records follow in the same slice
   family: nondetection, dimensional anchor, scrying, grease, and teleport carry their outcome facts
   (DCs, save tables, barred lists, and teleport's d% arrival table) as `adjudicate`-mode records —
   never sheet numbers — which the amulet of proof against detection and location, dimensional
   shackles, salve of slipperiness, and the boots/helm of teleportation can compare against.
   Deliberately kept reference for now, with the reason: bracers of archery (bow-conditional attack
   bonuses need weapon-context requires in the modifier matcher), cloak of arachnida (web immunity
   has no typed vocabulary; the at-will spider climb can now ride the typed spell), belt of
   dwarvenkind (wearer-race-conditional bonuses), golem manual (crafting-context bonus), salve of
   slipperiness (per-flask consumption is unstated — not invented), unguent of timelessness
   (object-targeted, not a personal grant). The rest are unique-mechanic items (figurines, crystal
   balls, carpets, bags, feather tokens, necklaces of fireballs and so on) needing their own
   per-family designs. Also kept reference here: bracers of archery lesser/greater (the competence
   bonus is gated on _pre-existing_ bow proficiency and the bracers themselves grant proficiency —
   neither conditional nor proficiency-granting has typed vocabulary), robe of the archmagi
   (wearer-class gate and alignment-mismatch negative levels), orange ioun prism (+1 caster level
   has no grant vocabulary), dark blue rhomboid (Alertness is a feat grant), the sustaining and
   absorbing ioun stones, and the pearly white spindle (no sustenance, absorption, or regeneration
   vocabulary). Survey notes for the next continuation: the figurines (and the stone horses, bag of
   tricks, and bead of summons) need a summoned-creature state machine — creaturesById has griffon,
   lion, elephant, dog, and owl but not nightmare, the goats, or the fly — and "twice per week for
   up to 6 hours per use" needs a week-window convention that the source does not define, so nothing
   is invented; the strands of prayer beads are a bead inventory like the fireball necklaces (bless
   and remove blindness/deafness are typed; karma's +4 caster level, summons, and wind walk are
   not), scabbard of keen edges needs a cross-item blade relation, and flight items (boots of
   levitation, wings of flying, broom, horseshoes) need fly/levitation grant vocabulary.
6. ~~Scrolls (mishaps, multi-spell entries), staff UMD tracks, delayed activation, item checkout —
   as previously documented.~~ **Landed 2026-12-03** (pinned by `tools/test_scroll_inscriptions.py`,
   `tools/test_item_delayed.py`, `tools/test_staff_umd.py`, `tools/test_item_checkout.py`):
   `tools/scroll_inscriptions.py` registers one physical scroll with independently spendable
   inscriptions (any scroll definition serves as the shell; each entry carries its scroll definition
   and scribe's caster level, and only the activated inscription's writing disappears). The
   activation checks are automated with supplied dice: a caster level check (DC = scroll CL + 1)
   only when the user's CL is lower, a natural 1 always failing it, a DC 5 Wisdom check on failure,
   and the seven transcribed mishap outcomes (caller-confirmed, the delayed-effect entry taking
   rolled hours); failure consumption stays a confirmed ruling. Use Magic Device activation uses the
   SKILLS.txt numbers — list emulation DC 20 + scroll caster level, effective ability score = result
   − 15 — and a natural 1 with failure locks that actor out of that item for 24 hours. Staffs now
   work without a confirmed casting track: the UMD path (DC 20) uses the staff's own caster level
   floor, welcomes the wielder's own CL as a fact, and records an uncomputed save DC rather than
   conjuring inputs; a claimed-but-invalid list still fails closed. Long-activation uses
   (`tools/item_delayed.py`) reserve at begin and debit at completion on the campaign-clock deadline
   queue for downtime chunks (in-encounter long activation stays with the encounter's own
   adjudication). Item checkout (`tools/item_checkout.py`) is a separate transfer-plus-loan-record
   transaction with optional due deadlines, early-return deadline resolution, and an informational
   overdue listing that never enforces itself.

## 6. Verdict

The system is thorough for everything it claims to own, honest about everything it does not, and
extends through per-class data-and-consumer recipes without cross-layer edits (except new item
kinds). The create-magical-item → add-to-inventory process is solid end to end for found/composed
items and stops exactly where the design says it stops — the crafting-job engine — with every
parameter that engine must honor already typed and anchored. The gate this audit was pinned against
is satisfied: extending the magical items list can proceed on the typed-family recipe, with the
crafting-job engine as the follow-up that completes the creation side.
