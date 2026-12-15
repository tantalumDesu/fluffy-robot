# Encumbrance audit — 2026-12-15

A focused check of the encumbrance pipeline: whether carried and equipped inventory (containers
included) incurs the correct load penalties, and whether carrying capacity tracks Strength including
changes from abilities, spells, and items. Scope: `tools/derived_stats.py` (sheet load band,
penalties, speed), `tools/creature_size.py` (`carrying_limits`), `tools/carrying_capacity.py` (the
SRD capacity derivation), `tools/tactical_speed.py` (speed reductions), the typed
`encumbranceByBand` / `carryingCapacity` data, and the skill/condition flags they feed — probed
end-to-end against `dnd-core.json` and the canon (`RULES.txt`, `ARMOR.txt`, `TACTICAL MOVEMENT.txt`,
`SKILLS.txt`).

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                        | Class    | Resolution                                                              |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------- |
| 1   | Effective Strength flows into capacity correctly — spells (Bull's Strength), items (belts), morale (rage), penalties (Ray of Enfeeblement, fatigue), ability damage, and active size changes (Enlarge Person: +2 Str and the Large ×2) all move the limits with correct same-type non-stacking | verified | No change                                                               |
| 2   | Armor and load check penalties combined with `min()` (worse-of) instead of stacking                                                                                                                                                                                                            | bug      | Fixed: they sum (RULES.txt's stacking rule; ARMOR.txt "may also apply") |
| 3   | Effective Strength 30+ raised `Strength outside the sourced carrying table` — a buffed or raging strong character crashed the whole sheet                                                                                                                                                      | bug      | Fixed: Tremendous Strength continuation above the sourced table         |
| 4   | The load rows' Run ×4/×3 pace was derived nowhere for characters                                                                                                                                                                                                                               | gap      | Fixed: `runSpeedFt` on the sheet                                        |
| 5   | Load-band Max Dex cap, speed reduction (applied once, per RULES.txt), Jump's speed chain, doubled Swim ACP, the nine-skill ACP flag list, overloaded review flag, and the barb/monk load gates                                                                                                 | verified | No change                                                               |

## Findings in detail

1. **Effective Strength.** `abilities['str']` (race + size adjustments + typed effect bonuses with
   `bonus_total` stacking + condition floors) feeds `carrying_limits`. Probed: Str 14 = 58/116/175;
   +4 enhancement (Bull's Strength) = 100/300; +6 item (belt) = 133/400; both enhancements together
   stay 133/400 (highest same type); +2 morale = 76/230; −6 penalty = 26/80; Enlarge Person =
   152/306/460 (the Str-16 row ×2). Capacity changes with Strength exactly as the sources say.

2. **Check penalties did not stack.** `min(armor_check, load.checkPenalty)` applied only the worse
   of the two. Both are untyped penalties from different sources, so `RULES.txt`'s stacking rule
   ("modifiers... stack if they come from different sources and have different types (or no type at
   all)") combines them, and `ARMOR.txt` says encumbrance "may **also** apply an armor check
   penalty". Now summed: chainmail (−5) + medium load (−3) = −8, + heavy load (−6) = −11; the load
   penalty alone with check-penalty-free armor is unchanged (−6). No existing pin changed (the two
   pins that touch the combination were leather + heavy load and masterwork gear with a light load —
   both identical under either rule).

3. **Strength 30+ crashed the sheet.** The sourced capacity table prints rows 1–29 only and
   `carrying_limits` raised `ValueError` outside it — so Bull's Strength on a Strength-26 warrior, a
   raging high-level barbarian, or any Strength-30 creature PC failed the entire derivation. The SRD
   Tremendous Strength rule now continues the rows above 29 (heavy per
   `carrying_capacity.heavy_load_lb`, light/medium as the printed rows' own thirds convention:
   Strength 30 → 533/1,066/1,600; Strength 35 → 1,066/2,133/3,200). The typed rows keep prose
   precedence for 1–29.

4. **Run pace.** `RULES.txt`'s load rows print Run ×4 (medium) and ×3 (heavy), and
   `TACTICAL MOVEMENT.txt` prints quadruple speed as the default; the sheet derived neither. It now
   emits `runSpeedFt` = final land speed × (3 at heavy load, else 4), zero under `no-run` conditions
   (fatigued, entangled, exhausted) and while overloaded. Judgment call, documented: the dwarven
   speed exception exempts the load's speed _reduction_ (its typed text is about moving at full
   speed), so a dwarf at heavy load runs at the row's ×3 like everyone else — the row's other
   effects (Max Dex +1, ACP −6) bind dwarves today under the same reading.

5. **Verified correct (pinned or observed).** Worn armor, shields, weapons, and container contents
   all count toward `carriedWeightLb` (each instance once at its root — the custody audit's
   invariant, re-verified through the ledger-backed sheet: chest 25 lb + nested chainmail 40 lb
   lands in the medium band). The load's Max Dex cap joins armor caps (`min` of all caps — correct:
   these are caps, not bonuses). Speed reductions apply once, not stacked for armor and load
   (RULES.txt's campaign rule), with the printed tables first and the 2/3-rounded-to-5 fallback for
   unprinted rates. Jump takes the −6-per-10-ft speed penalty on top of the ACP chain. The ACP skill
   list is exactly the RAW nine (Balance, Climb, Escape Artist, Hide, Jump, Move Silently, Sleight
   of Hand, Tumble, Swim) with Swim doubled; nonproficiency extends to other Str/Dex skills and
   ability checks without double-counting. Overloaded movement raises a review flag; the barbarian
   fast-movement and monk speed/AC gates respect the load band.

## Notes (no action)

- `carrying_capacity.derive` rounds thirds half-up while the printed rows use floor (Str 15 →
  66/133/200 vs 67/133); the divergence is invisible in its validated domain (every printed animal
  capacity is divisible by three) and the sheet fallback follows the printed floor convention. Left
  as is, recorded here.
- The intermediate `speed = min(speed_candidates)` value in `derive_sheet` is immediately recomputed
  from the reduction tables; it is dead but harmless.
- `encumbranceByBand` has no `light` row (light has no printed penalties) — correct as typed.
