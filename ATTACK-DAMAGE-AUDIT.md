# Attack and damage pipeline audit — 2026-12-15

A focused check of the attack and damage pipeline: whether grip, handedness, two-weapon fighting,
shields, Weapon Finesse, weapon size/fit, and nonproficiency reach `attackBonus`, `damageDice`, and
`grappleBonus` with the right numbers. Scope: `tools/derived_stats.py` (the attack assembly and the
grapple line), `tools/equipment_slots.py` (`allocate_slots`, `grip_adjustment`,
`two_weapon_routine`), `tools/creature_size.py` (`weapon_fit`), `tools/item_weapon_rules.py`
(`weapon_ability_damage`), `tools/attack_trades.py` (`finesse_applies`), `tools/combat_maneuvers.py`
(the grapple maneuver), and the typed `mechanics.rules` two-weapon table /
`inventory.equipmentSizeRules` — probed end-to-end against the canon (`COMBAT MODIFIERS.txt`,
`COMBAT STATISTICS.txt`, `ACTIONS IN COMBAT.txt`, `ARMOR.txt`, `RULES.txt`).

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                | Class    | Resolution                                                          |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------------- |
| 1   | Attack bonus composition is exactly BAB + Strength (or Dex under Finesse/ranged) + size + weapon-fit penalty + nonproficiency + resolved effects, with grip and buckler parts itemized                                                                                 | verified | No change                                                           |
| 2   | The two-weapon routine mirrors the typed penalties table exactly in all four rows, with light/double off-hand detection, iterative steps, and ITWF/GTWF off-hand counts; the DM's live transcription of Table 8–10 (2026-12-15) confirms the typed table cell-for-cell | resolved | Typed table stands as printed; canon headers fixed to the DM's copy |
| 3   | Strength damage multipliers follow the canon: ×1/2 off-hand, ×1-1/2 two-handed, neither for light weapons two-handed nor the rapier, with whole-number rounding and a Strength _penalty_ applied in full                                                               | verified | No change (pin added; rounding/penalty reading noted below)         |
| 4   | Weapon fit shifts handedness per size step with the typed −2-per-step penalty, moves the damage dice along the typed progression, and refuses weapons two steps off                                                                                                    | verified | No change (existing pins)                                           |
| 5   | Weapon Finesse swaps Dex in only for light weapons, rapier, whip, and spiked chain of the wielder's size; damage stays Strength-based; a carried shield's check penalty still applies                                                                                  | verified | No change                                                           |
| 6   | Grapple uses BAB + Strength + the special grapple size column in place of the normal size modifier, with attack effects resolved once                                                                                                                                  | verified | No change (pin added)                                               |
| 7   | Buckler, tower shield, and shield-bash interactions: the buckler's −1 applies only when attacking with that arm (AC is kept), the tower shield's typed −2 attack penalty is itemized, and shield nonproficiency feeds the check penalty                                | verified | No change                                                           |

## Findings in detail

1. **Attack composition.** Probes: proficient Medium longsword at BAB 3 / Str 16 = +6 with breakdown
   `baseAttack 3, ability 3, sizeFit 0, proficiency 0, effects 0, grip 0`; nonproficient = +2
   (`proficiency −4`); a Small wielder's own +1 rides the `creature-size:attack` effect while an
   oversized or undersized weapon adds its misfit penalty in `sizeFit`. Each source contributes
   exactly once (the grapple line drops `creature-size:attack` before resolving its own effects,
   pinned by the weapon-focus grapple tests).

2. **Two-weapon fighting.** The routine reads the typed `mechanics.rules` penalties rows
   (transcribed from `COMBAT MODIFIERS.txt:42–46`) rather than hard-coding numbers. Probes match the
   table cell-for-cell: heavy/heavy no feat −6/−10 (main +0 at BAB 3 / Str 16, off −4); light
   off-hand −4/−8; feat heavy/heavy −4/−4; feat light off-hand −2/−2 (both +4). Double weapons (dire
   flail) treat the off end as light (−4/−8 without the feat, −2/−2 with it) and require the
   caller's `double_weapon_instance_id`. Iterative main-hand steps run at −5 to BAB (BAB 6 → +7/+2;
   BAB 11 → +12/+7/+2) and ITWF/GTWF add the second/third off-hand step at the same −5 pace.
   **Resolved (2026-12-15):** the DM's live transcription of Table 8–10 confirms the typed table
   cell-for-cell (–6/–10, –4/–8, –4/–4, –2/–2), and canon was fixed to the DM's copy where it
   drifted (table designation "Table 8–10"; column headers "Primary Hand" / "Off Hand", previously
   transcribed "Main hand" / "Off-hand"). The typed table stands as printed; the divergence from
   mainstream 3.5 printings is the source books' own.

3. **Strength damage.** `weapon_ability_damage` gives ×1/2 off-hand (Str 16 → +1), ×1-1/2 two-handed
   (+3 → +4, rounding down from 4.5), and full Strength for light weapons two-handed and the rapier
   (no ×1-1/2, per `noTwoHandedStrengthBonusIds`). Ranged sides follow their canon (composite bows
   cap at the Strength rating and penalize low Strength; ordinary bows apply only a penalty; thrown
   and sling weapons add full Strength). **Reading noted:** the multipliers guard `strength > 0`, so
   a Strength penalty applies in full at every grip (Str 9 two-handed stays −1, not −2) — the canon
   text speaks of "1/2" and "1-1/2 times your Strength **bonus**" (`COMBAT STATISTICS.txt:45,47`).

4. **Weapon fit.** `weapon_fit` shifts one-handed weapons two steps to cannot-wield, translates
   damage along `weaponDamageByMediumDice` (1d8 → 1d6 Small / 2d6 Large), and applies
   `weaponPenaltyPerSizeStep` (−2) per step; in-scope values are pinned in
   `test_creature_size.test_wrong_size_weapons` and spot-checked here (Small longsword in Medium
   hands: Light Melee Weapon, 1d6, −2).

5. **Finesse.** Dagger, rapier, whip, and spiked chain swap Dex on the attack roll only
   (`strengthDamageModifier` unchanged); a greatsword does not; a mismatched-size weapon does not; a
   heavy shield's −2 check penalty lands in `finesseShield` (pinned shapes in `test_attack_trades`).

6. **Grapple.** Medium human at BAB 3 / Str 14 = +5; halfling = +1 (Small's −4 special column);
   Bull's Strength (+4) = +7. The special column replaces the normal size modifier rather than
   stacking with it (pin added).

7. **Shields.** Buckler in the off hand with a primary-hand weapon: no penalty and the +1 AC;
   attacking with the buckler arm (weapon in that hand, or a two-handed grip): `grip −1`, AC kept —
   matching the buckler's typed text. Tower shield: `towerShield −2` itemized on the attack
   (proficient total +4 at BAB 3 / Str 16), and a nonproficient shield wearer takes the shield's
   check penalty on attacks (tower: −6 total), as `ARMOR.txt` prescribes.

## Notes

Strength multipliers round down after multiplication (+3 × 1-1/2 → +4), consistent with the general
round-down convention. `inventory.equipmentSizeRules` carries the misfit penalty and dice
progression without per-rule source pointers (`weaponSource: null`); the values match the standard
weapon-size progression, but the provenance pointer is worth adding when the source passage is next
transcribed. The `strengthRating` (composite bow) and defending-weapon allocation parts of the
breakdown were verified in earlier batches and re-read here unchanged. Natural weapons, rays, and
the maneuver machines (bull rush, disarm, feint, grapple procedures in `combat_maneuvers.py`) sit
outside this audit's named scope and keep their existing pins.
