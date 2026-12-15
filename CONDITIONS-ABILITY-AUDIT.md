# Conditions and ability damage audit — 2026-12-15

A focused check of conditions and ability damage: whether effective scores, penalties, and floors
compose correctly, whether the fatigue chains follow their canon text, whether ability damage
reaches Armor Class, saves, and skills, and whether negative levels stack. Scope:
`tools/derived_stats.py` (score composition, `floorScore` clamps, condition `effectiveScores`),
`tools/actor_state.py` (`project_sheet`, `set_conditions`), `tools/ability_damage.py` (the
poison/disease ledger), `tools/condition_rules.py` (condition policies, `supersedes` chains),
`tools/condition_cures.py` (cure ledger operations), `tools/negative_levels.py`
(`summarize_negative_levels`), `tools/game_time.py` (natural-healing recovery) — probed end-to-end
against the canon (`CONDITIONS.txt`, `COMBAT BASICS.txt`, `COMBAT STATISTICS.txt`,
`INJURY AND DEATH.txt`).

## Verdicts

| #   | Finding                                                                                                                                                                                                     | Class    | Resolution                                                           |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------------------------------------------------------------------- |
| 1   | Score effects and roll penalties stay distinct: ability penalties/damage reduce `abilityScores` while penalty forms (Bestow Curse's, Touch of Idiocy's floors) hit rolls or clamp scores as their text says | verified | No change (existing pins)                                            |
| 2   | A big enough penalty drove effective scores below 0 and crashed the whole sheet in `carrying_limits`                                                                                                        | bug      | Fixed: effective scores floor at 0; Strength 0 derives zero limits   |
| 3   | The poison/disease `abilityDamage` ledger never reached the sheet: a poisoned actor projected unchanged scores, saves, and skills                                                                           | bug      | Fixed: `ability_damage` sheet input + actor-state bridge (pin added) |
| 4   | The fatigue and fear chains follow `supersedes` (exhausted wins over fatigued; frightened over shaken), with the canon speeds, ability penalties, and no-run/no-charge flags                                | verified | No change (pin added; escalation event remains a caller/DM input)    |
| 5   | Negative levels stack by count: −1 per level on attack rolls, saves, skill checks, and ability checks, −5 hp per level, effective level drops, and death at count ≥ level                                   | verified | No change (pin added)                                                |

## Findings in detail

1. **Scores vs penalties vs floors.** Ability penalties reduce the effective score (Bestow Curse's
   ability form: Str 15 → 9; a −5 penalty moves carrying limits to the Str 9 row); penalty forms
   leave scores alone and hit `attack`/`save`/`ability-check`/`skill` totals (−4); Touch of Idiocy
   clamps mental scores at 1 through its typed `floorScore`. All previously pinned.

2. **No floor at 0.** A −20 Strength effect produced an effective Strength of −6 and raised
   `Strength outside the sourced carrying table` from `carrying_limits`, taking the entire sheet
   down. The corpus frames its lowest states at score 0 (Strength 0: helpless; Dexterity 0:
   paralyzed; Constitution 0: dead; Intelligence, Wisdom, or Charisma 0: unconscious —
   `CONDITIONS.txt:5`), and the sheet already derived zero carrying limits for Strength 0. Effective
   scores now floor at 0 after the per-effect `floorScore` clamps and before condition
   `effectiveScores` overrides (a condition can still force a score, e.g. paralyzed → Dexterity 0
   with its −5 modifier). Pin added.

3. **The damage ledger did not reach the sheet.** `poison_actor`, `contagion_actor`, and
   `disease_actor` accumulate `actor['abilityDamage']` (with secondary ticks and pending records),
   `cure_actor` clears it (`clearsLedger`), and natural healing restores it at 1 point per night of
   rest (2 under complete bed rest) — all pinned — but nothing projected it: the poisoned actor's
   sheet read as healthy. `derive_sheet` now takes `ability_damage` (per-ability nonnegative points,
   fail-closed on shapes and names) and subtracts it from the score itself — ability damage is "lost
   ... ability score points" (`CONDITIONS.txt:5`) — before bonuses and penalties. The actor-state
   facade owns the ledger (it lives in the state alongside conditions, same no-silent-disagreement
   rule) and `project_sheet` passes it through while refusing per-call `ability_damage`. Probe:
   poison (7 Con damage, failed save) projects Con 5 and Fort 0 from Con 12 / Fort 3. Pin added.

4. **Fatigue chains.** `fatigued` (−2 Strength and Dexterity, no run or charge) and `exhausted` (−6
   and −6, half speed, no run or charge) are typed with `stateChangeId`/`supersedes`, and
   `expand_conditions` drops the superseded rows: `['fatigued', 'exhausted']` projects Str 8 / Dex
   10 from 14/16, land speed 15, `runSpeedFt` 0. `set_conditions` remains a confirmed replace
   ("Doing anything that would normally cause fatigue" escalating fatigued → exhausted is the
   caller's confirmation event, per the standing caller/DM-input boundary).

5. **Negative levels.** `summarize_negative_levels` resolves by unique id count: two levels give −2
   to attack, saves, skill checks, and ability checks, −10 hp, effective level 1 from 3, and `slain`
   at count ≥ level. The sheet carries the penalties (saves 4/4/1 → 2/2/−1, checks and skills −2).
   Pin added.

## Notes

`CONDITIONS.txt` twice says "Also see Ability Score Loss", but no such entry exists anywhere in the
corpus — a dangling cross-reference worth transcribing when the source passage is at hand. The
0-score states themselves are condition policies with typed triggers (dead's `constitutionEquals`
and `hpAtMost` remain the injury machine's adjudication, as before). The fear chain
(shaken/frightened/panicked) shares the `supersedes` machinery and projects exactly one fear
instance's modifiers. Condition-driven forced scores win over every floor afterwards, as the
existing code comment prescribes.
