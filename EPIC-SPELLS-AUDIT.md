# Epic spells audit — 2026-12-15

Canon intake batch: the DM uploaded `EPIC SPELL DESCRIPTIONS.txt` to `main` (`f618e7f`) — the
printed epic spell entries, each in the Player's Handbook spell format plus **Spellcraft DC** and
**To Develop**. Scope: normalize the intake to the corpus convention, type all 46 entries into
`dnd-core.json` (`magic.epicSpells`, new `tools/epic_spells.py`), and verify the printed development
arithmetic and the printed gates. Nothing beyond the printed text is invented: the seeds-and-factors
breakdown is typed marker by marker so its arithmetic can be audited against the printed Spellcraft
DC.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                                                                                                                                                             | Class        | Resolution                                       |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------ |
| 1   | Intake normalized to the corpus convention (LF, ASCII quotes, `x` for multiplication, en-dash minus via `format_canon.py`) and reflowed to one field per line for anchors: 16 print-artifact joins, 2 glued entry headers recovered (Soul Dominion, Soul Scry), 11 run-in label blocks split, 14 descriptions cut from To Develop lines. The word stream is verbatim except one print hyphenation ("For-" + "titude" → "Fortitude") | verified     | Typed with per-entry line anchors                |
| 2   | The seeds-and-factors breakdown composes to the printed Spellcraft DC for **42 of 46** entries under the semantics the printed examples establish: additive markers in printed order, `xN DC` multiplying the running total at that point (verified on Eternal Freedom, Enslave, Create Living Vault, Epic Spell Reflection)                                                                                                        | verified     | Pins added; 4-entry anomaly ledger below         |
| 3   | Four printed breakdowns do not sum to their printed DC; in three of them the printed burn marker breaks both the composition and the 1 DC per 100 XP rate, and the compensating reading restores both (print provenance, never silent — same stance as the 37th × CR 35 award)                                                                                                                                                      | adjudicate   | Printed values held verbatim; ledger in findings |
| 4   | Development resources follow the relationships the printed examples establish: gold = 9,000 × Spellcraft DC, days = ceil(gold / 50,000), XP = gold / 25. Days holds for all 46; gold holds for 42 (four print 18,000 above — two DC steps); XP holds for 44 (Dreamscape 10,400 vs 10,440; Eclipse prints "15,1200 XP")                                                                                                              | verified+4/2 | Pins added with anomaly ledger                   |
| 5   | Mitigation marker rates hold across the corpus: casting-time mitigations at −2 DC per minute and −2 DC per day, backlash at −1 DC per die, single-caster XP burns at −1 DC per 100 XP (except the ledgered three). Slot mitigations fit −(2 × slot level − 1) per contributing slot (1st −1, 2nd −3, 8th −15, 9th −17, epic −19)                                                                                                    | verified     | Pins added; slot pattern recorded as observed    |
| 6   | The printed casting rules are implemented as stated: the Spellcraft check is the printed DC, +5 when the base seed is from the caster's arcane school specialty or primary psionic discipline, −15 when from the prohibited school. The seed-to-school mapping is Chapter 2 material not present in this canon and is not invented                                                                                                  | verified     | `effective_dc` + rule record                     |
| 7   | The printed development gates are enforced: development requires the printed resources plus access to all the seeds; spells containing the life or heal seed (Contingent Resurrection, Living Lightning, Origin of Species: Achaierai) require 24+ ranks in Knowledge (religion) or Knowledge (nature)                                                                                                                              | verified     | `development_gate` + rule record                 |
| 8   | Rituals (9) and XP costs (19) typed as printed (including "XP Cost: 2,000 XP (per caster)." forms). The descriptions' ritual-caster requirements (extra casters, spell slots) are recorded as printed factor text, left reference-only                                                                                                                                                                                              | typed        | Reference-only boundary noted                    |

## Anomaly ledger (printed values held verbatim)

Composition (composed under the printed-example semantics vs the printed Spellcraft DC):

| Spell                                 | Composed | Printed | The printed item at fault, and the compensating reading                                                                                                                           |
| ------------------------------------- | -------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dragon Strike (Ritual)                | 10       | 50      | Burn marker "(–280 DC)"; "(–240 DC)" restores both the DC (480 − 430 = 50) and the burn rate (12 casters = 11 additional + primary × 2,000 XP / 100)                              |
| Eidolon                               | 54       | 79      | Burn marker "(–50 DC)"; "(–25 DC)" restores both the DC and the rate (2,500 XP / 100). The printed seed list also lacks the comma between "transform (DC 21)" and "transport (…)" |
| Origin of Species: Achaierai (Ritual) | 33       | 38      | Burn marker "(–105 DC)"; "(–100 DC)" restores both the DC and the rate (10,000 XP / 100)                                                                                          |
| Momento Mori                          | 85       | 86      | Off by one with no marker-level culprit; gold 774,000 = 9,000 × 86 agrees with the printed DC                                                                                     |

Development tuples (printed vs the formula reading):

| Spell                                 | Printed      | Formula                 | Note                                                        |
| ------------------------------------- | ------------ | ----------------------- | ----------------------------------------------------------- |
| Create Living Vault (Ritual)          | 540,000 gp   | 522,000 (= 9,000 × 58)  | 18,000 above; days 11 and XP 21,600 follow the printed gold |
| Epic Spell Reflection (Ritual)        | 630,000 gp   | 612,000 (= 9,000 × 68)  | same shape                                                  |
| Origin of Species: Achaierai (Ritual) | 360,000 gp   | 342,000 (= 9,000 × 38)  | same shape                                                  |
| Raise Island (Ritual)                 | 360,000 gp   | 342,000 (= 9,000 × 38)  | same shape                                                  |
| Dreamscape                            | 10,400 XP    | 10,440 (= 261,000 / 25) | 40 below                                                    |
| Eclipse                               | "15,1200 XP" | 15,120 (= 378,000 / 25) | malformed print; parsed as 151,200 and held as printed      |

All four gold anomalies carry the same shape (a long-casting-time ritual with a `permanent (x5 DC)`
multiplier) and print +18,000 = two DC steps; their days and XP follow their own printed gold. The
exact readings are the DM's to adjudicate — nothing has been silently corrected.

## Findings in detail

1. **Intake provenance.** The upload is authoritative canon. Words are verbatim: the
   whitespace-stripped, style-mapped word stream of the file is identical to the upload except one
   print hyphenation ("Mummy Rot (Su): Supernatural disease—slam, For-" + "titude save"), rejoined
   as "Fortitude" under the corpus's hyphen policy. The reflow only moves line breaks (and joins the
   upload's mid-sentence artifacts such as "[Mind-" + "Affecting]") so every entry and field carries
   a stable line anchor.

2. **Composition semantics.** The printed examples pin the ordering: the Ward seed + the eleven
   listed "specific protections" total 84 for Eternal Freedom, "permanent (x5 DC)" runs it to 420,
   and the mitigations land exactly on the printed 150. Multipliers therefore apply to the running
   total at their printed position, not to the seed alone. Summon Behemoth's inverted marker "(DC
   +38)" and Living Lightning's "(ad hoc x2 DC)" are typed as printed and compose exactly.

3. **Gates.** `effective_dc` applies only the printed ±5/−15 school rules; which seed is "the base
   seed" and its school is caller-supplied (Chapter 2 knowledge, not in this canon).
   `development_gate` enforces the life/heal Knowledge rule as printed ("Spells containing the life
   or heal seed only available to those with 24 or more ranks in Knowledge (religion) or Knowledge
   (nature)" — held verbatim, grammatical quirk included) and returns the printed resources. The
   engine prints what the print says, including "Your take a –15 penalty" and "speciality".

4. **Reference-only boundary.** The descriptions' spell effects (damage lines, durations of effects,
   monster statistics) are typed as verbatim prose and not simulated — the same boundary as the
   0–9th-level spell corpus. Ritual caster lists inside descriptions ("two other spellcasters, each
   of whom must expend an unused epic spell slot") are printed prose recorded in the descriptions;
   only the marker-level mitigations are structured.
