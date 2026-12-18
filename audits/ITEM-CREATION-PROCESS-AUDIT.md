# Item-creation process audit — 2026-12-15

A focused check of the magic item creation **process** (the pricing arithmetic was audited in
`MAGIC-ITEM-AUDIT.md`, the effects bridge in `ITEM-EFFECTS-AUDIT.md`): crafting cost, time, and XP
handling; the one-job rule and waste semantics; creator eligibility; and the completion swap. Scope:
`tools/item_creation_jobs.py` (`quote_creation`, `start_creation_job`, `work_on_job`),
`tools/crafting_jobs.py` (the composed-item job lifecycle), `tools/magic_item_creation.py`
(`preview_creation`), `tools/item_creation_feats.py`, `tools/character_advancement.py`
(`enforce_xp_payment`) — probed end-to-end against `MAGIC ITEM CREATION.txt`, the item-creation feat
prose in `FEATS.txt`, and the XP rule in `ACTIONS IN COMBAT.txt:192`.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                      | Class    | Resolution                                           |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | ---------------------------------------------------- |
| 1   | Cost arithmetic follows the canon: magic supplies are half the base price, XP is 1/25 of the base price, the masterwork/item cost adds only to the market price, and fractional crafting quantities are refused, never rounded                               | verified | No change (existing pins)                            |
| 2   | Potions quoted by the one-day-per-1,000-gp formula: a 3,000 gp potion (3rd-level spell at CL 20) scheduled 3 days, but the canon says potions always take just one day to brew                                                                               | bug      | Fixed: `brew-potion` quotes one work day (pin added) |
| 3   | Time otherwise matches: one day per 1,000 gp of base price with a minimum of one day, 8-hour days that need not be consecutive, and a refused partial-final-day quote rather than an invented rounding                                                       | verified | No change                                            |
| 4   | The beginning-of-construction charges and the DMG no-delevel rule: supplies and XP are spent at start, `enforce_xp_payment` refuses a payment that would drop the creator a level, and the purse must cover the supplies                                     | verified | No change                                            |
| 5   | One job at a time with explicit waste: a second start raises (finish or abandon first), and abandoning reports the wasted supplies and XP exactly as the canon's waste rule describes                                                                        | verified | No change                                            |
| 6   | Creator gates fail closed with named blockers: `creator-feat-required`, `creator-caster-level-too-low` (the three-times-enhancement rule), `enhancement-required` (special abilities need at least +1), and spell access including the recipe's alternatives | verified | No change                                            |
| 7   | Completion enchants the mundane base instance in place — instanceId, ownership, custody, and state survive; the glow decision is weapon-only and binding; work days confirm the prerequisite spell slots expended per day                                    | verified | No change (existing pins)                            |

## Findings in detail

1. **Cost arithmetic.** A +1 longsword composition quotes base 2,000 gp (the n²×2,000 ladder),
   supplies 1,000 gp (half the base — the masterwork 315 gp rides only the 2,315 gp market price),
   and 2 days; a +1/keen longsword (effective +2) quotes base 8,000 gp, supplies 4,000 gp, XP 320, 8
   days. A 750 gp potion quotes supplies 375 gp and XP 30. Divisions that would leave fractional
   supplies or whole-gp XP produce `needs-review` and refuse at start.

2. **The potion exception.** `MAGIC ITEM CREATION.txt` sets one day per 1,000 gp of base price with
   a one-day minimum, "Potions are an exception to this rule; they always take just one day to
   brew." `quote_creation` scheduled the formula instead: a 3,000 gp potion quoted 3 days. The quote
   now schedules one work day for `brew-potion` (with no partial-final-day flag) while keeping the
   exact formula figure for transparency. Pin added.

3. **Time.** `_days` rounds up to whole days and refuses quotes with a partial final day
   (`partial-final-day` → `needs-review`), the conservative reading of "one day per 1,000 gp" and
   "The caster works for 8 hours each day. He cannot rush the process by working longer each day."
   Days need not be consecutive; the clock may not move backwards.

4. **Charges and XP.** `start_crafting_job` spends the supplies from the purse and records the XP
   debit at start ("The character must spend the gold and XP at the beginning of the construction
   process"); `enforce_xp_payment` refuses a payment that would drop the creator below the current
   level's minimum ("You cannot spend so much XP that you lose a level"). The XP ledger stays on the
   character record; the job carries the debit and post-debit totals for the caller.

5. **One job and waste.** The canon's waste rule ("all materials used and XP spent on the
   under-construction item are wasted") is implemented fail-closed: a second job cannot start until
   the first finishes or is abandoned, and `abandon_crafting_job` returns the wasted
   `suppliesCp`/`xp` for the caller to record. Never a silent overwrite.

6. **Creator gates.** Probes: a +2 weapon at caster level 5 refuses (`creator-caster-level-too-low`
   — the three-times-enhancement rule); flaming without an enhancement bonus refuses
   (`enhancement-required` plus the spell alternative check); a creator without Craft Magic Arms and
   Armor refuses (`creator-feat-required`). Each recipe's spell-prerequisite access checks
   `availableSpellIds` (with the recipe's alternatives), and `work_on_job` requires the caller to
   confirm the daily prerequisite slot expenditure.

7. **Completion.** The finished item replaces the base instance's `itemId` in place — instanceId,
   ownership, custody and instance state survive; nothing is charged again at completion; a
   requested new instance id is refused (it would duplicate the item). The glow decision is required
   for the weapon recipe, refused elsewhere, and binding.

## Notes

Documented boundaries (all fail-closed, none silent): double weapons refuse with
`double-weapon-head-selection-not-wired` (the canon's "two weapons for cost, time, XP" rule with
per-head ability selection is not yet wired); upgrades are not offered (no local source text); a
quote with a partial final day refuses pending DM confirmation. The armor/weapon recipe asymmetry
(prerequisite spell components and XP are paid for armor and subsumed for weapons) lives on the
recipes and is the caller's to honor, as the module docstring records; creating at a caster level
below one's own is a caller-supplied creator fact, floored by each effect's `minimumCasterLevel`.
