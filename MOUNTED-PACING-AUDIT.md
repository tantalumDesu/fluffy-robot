# Mounted combat and pacing audit — 2026-12-15

A focused check of mounted combat and pacing: mount projections, rider load, barding, encounter pace
against the sheet's numbers, and Ride checks. Scope: `tools/mounted.py` (`project_mount`,
`mount_candidates`, `summoned_mount_projection`), `tools/mounted_encounter.py` (`mount_or_dismount`,
`control_mount`, `move_mounted`, `mounted_attack_context`, `resolve_mount_fall`),
`tools/paladin_mount.py`, `tools/vehicle_load.py`, the typed `mechanics.mountedCombat` rules and
`inventory.encumbranceByBand` speed tables — probed end-to-end against the canon (`SKILLS.txt`'s
Ride table, `MOVEMENT & TRAVEL.txt`, `ARMOR.txt` barding and the campaign ruling,
`SPECIAL ATTACKS.txt` Mounted Combat).

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                            | Class    | Resolution                |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------- |
| 1   | Mount projections account for rider weight, inventory, tack, saddlebags, and cargo against the quadruped capacity, with fail-closed review flags for unsuitable mounts, unrecorded training, and estimated capacities                                                                              | verified | No change                 |
| 2   | Encounter pace budgets are the projected sheet numbers: run multiplier 4/3 by load and barding, speed reduced through the typed load and barding tables, charge limited to land with a 10 ft. minimum                                                                                              | verified | No change (pin added)     |
| 3   | Barding gates (size match, bespoke-for-unusual campaign ruling, medium/heavy speed caps, flight blocked by medium/heavy category, AC projection with the max-Dex delta, barded mounts refuse outside cargo)                                                                                        | verified | No change (pin added)     |
| 4   | Ride check DCs match the canon table exactly (control in battle 20 — none for combat-trained, fight alongside 10 — war-trained only, fast mount/dismount 20, soft fall 15, mounted climbing 5), with bareback −5, ill-suited −5, military saddle +2 to stay in the saddle and 75% unconscious-stay | verified | No change (pin added)     |
| 5   | Mounted attack contexts resolve the typed rules: charge +2 attack and −2 AC, lance double damage on the charge, mounted archery −4 at a double move and −8 at a run (halved by the feat), Spirited Charge's multiplier, and the once-per-round Mounted Combat negation                             | verified | No change (existing pins) |

## Findings in detail

1. **Mount projections.** A warhorse with rider 140 lb. + 100 lb. gear projects a light load at 50
   ft. and ×4; 900 lb. reaches the heavy band at 35 ft. and ×3 (the typed `speedByBaseFt` row, the
   same 50→35 reduction the barding cap uses). Packed saddlebags must fit the light-load allowance,
   barded mounts refuse outside cargo, pack saddles refuse riders, and exotic mounts refuse without
   a fitted saddle — all as blocked reasons or review flags, never silent.

2. **Encounter pace vs sheet numbers.** `move_mounted` bounds every sequence by the projected speed
   × the pace multiplier (`move` 1, `double-move`/`charge` 2, `run` the projection's
   `runMultiplier`): a heavy-loaded warhorse at 35 ft. accepts exactly 70 ft. double-move and 105
   ft. run and refuses 71/106. Surprise rounds allow a single move, condition flags
   (no-run/no-charge/immobile and the single-move set) gate the pace, and a failed climb Ride check
   (DC 5 from the campaign rule) removes the rider without inventing damage. Pin added.

3. **Barding.** `bardingById` holds the 24 priced, sized entries from `ARMOR.txt:179+`; a size
   mismatch raises, unusual mounts require bespoke confirmation (the typed campaign ruling),
   medium/heavy categories cap speed through `bardingSpeedByCategory` and block flight
   (`flightStatus: blocked-by-barding`), and the AC projection adds the armor bonus with the max-Dex
   delta. Pin added for the flight gate and the capped speed.

4. **Ride checks.** The typed `mountedCombat` constants equal the `SKILLS.txt` Ride table rows the
   machines use: control in battle 20 (and `None` for combat-trained mounts), fight alongside the
   warhorse 10 (only for combat-trained), fast mount or dismount 20 with the armor check penalty
   applying, soft fall 15 (a 14 fails and takes the 1d6), stay-mounted climbing 5. The military
   saddle's +2 circumstance and 75% unconscious-stay projection are pinned here. Guide with knees
   (5), Cover (15), Leap (15), and Spur mount (15) stay caller/DM confirmations like the rest of the
   per-check facts; the projection surfaces `stayMountedRideCircumstance` and the `ridePenalties`
   for them.

5. **Mounted attack contexts.** Existing pins cover the charge numbers (+2 attack, −2 AC), the
   lance's double damage on the charge, the ranged pace penalties and Mounted Archery's halving,
   Spirited Charge, ride-by-attack legs, trample/overrun, the five mounted feats, and the mounted
   combat reaction negating once per round. Re-read unchanged.

## Notes

`project_mount` derives base speed from `landSpeedFt`, then `statBlockText`, and refuses to guess:
without a base speed it asks for confirmation before applying barding or load reduction. Paladin
special mounts project through the same machine with their own sheet (speed 60, the
`controlInBattleDc` exception for the bonded mount stays as typed) and `vehicle_load` shares the
creature capacity limits, pinned earlier. The remaining Ride table rows without machines (guide with
knees, cover, leap, spur) are the same caller/DM-input boundary the canon audit records; nothing
silently resolves them.
