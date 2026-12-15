# Epic seeds audit — 2026-12-15

Canon intake batch two: the DM uploaded `SEED DESCRIPTIONS.txt` to `main` (`41456a5`) — the printed
seed descriptions (Chapter 2 of the epic magic rules), each with its base **Spellcraft DC**. Scope:
normalize the intake to the corpus convention, type all 24 seeds into `dnd-core.json`
(`magic.epicSeeds`), and cross-check every seed marker in `EPIC SPELL DESCRIPTIONS.txt` against the
cited seed's printed base DC. The DM warned to expect the same transcription errors as the epic
spell intake; the same stances apply — print artifacts normalized, print anomalies held verbatim
with a ledger, nothing silently corrected.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                                                                                                     | Class      | Resolution                                 |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------ |
| 1   | Intake normalized to the corpus convention and reflowed for anchors: 8 print-artifact joins (mid-field breaks such as "Saving Throw: Will" + "negates (harmless)"), 9 run-in label blocks split, 9 descriptions cut from field lines, title split from the intro paragraph. Word stream verbatim except one print hyphenation with a page number ("cre-1 ated" → "created") | verified   | Typed with per-entry line anchors          |
| 2   | All 24 seeds typed with their printed base DCs, including the two qualified lines (FORTIFY "17 (see text)", REVEAL "19 (see text)") and compound field values ("None or Will negates (harmless, object)", "No or Yes (see text)", "Yes (harmless; see text)")                                                                                                               | verified   | Pins added                                 |
| 3   | Every seed marker in the 46 epic spells cites a typed seed (22 of the 24 are referenced; BANISH and HEAL are unreferenced; GUARD and WEIRD are not printed in this corpus). The markers match their cited base DCs exactly **except five** — ledger below                                                                                                                   | verified+5 | Pins added with anomaly ledger             |
| 4   | The animate-dead undead-type table agrees with the three printed undead markers in the epic spell breakdowns (Skeleton −12, Wight −4, Ghoul −10)                                                                                                                                                                                                                            | verified   | Pin added                                  |
| 5   | The seed descriptions' in-text factor rules ("increase the Spellcraft DC by +N") are typed as verbatim prose, not structured — the structured markers live in each spell's To Develop breakdown, which already composes against the printed DC                                                                                                                              | boundary   | Reference-only, same as spell effect prose |

## Anomaly ledger (printed values held verbatim)

Seed markers whose printed DC deviates from the cited seed's printed base DC:

| Spell                    | Marker                                                               | Base | Reading                                                                                                                                 |
| ------------------------ | -------------------------------------------------------------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Create Living Vault      | `fortify (DC 27)`                                                    | 17   | Consistent +10 across both citations (with Greater Spell Resistance); FORTIFY's base carries a "(see text)" qualifier                   |
| Greater Spell Resistance | `fortify (DC 27)`                                                    | 17   | same                                                                                                                                    |
| Hellball                 | `energy (deals 10d6 each of acid, fire, electricity, sonic) (DC 76)` | 19   | the marker bakes the stated multi-type effect into the cited base; the entry's own composition is exact (90 = 76 + 2 + 6 + 20 − 10 − 4) |
| Mummy Dust               | `animate (DC 23)`                                                    | 25   | the DC matches **animate dead** (23) and the spell animates undead — a suspected print slip for "animate dead (DC 23)"                  |
| Pestilence               | `afflict (DC 19)`                                                    | 14   | +5 unexplained by the entry; the entry's own composition stays exact (104)                                                              |

Print quirks held verbatim (transcription slips the DM asked us to surface):

| Text                         | Where              | Note                                                                                                        |
| ---------------------------- | ------------------ | ----------------------------------------------------------------------------------------------------------- |
| "Morhg"                      | animate-dead table | the printed undead is "Mohrg" — suspected letter transposition                                              |
| "Instantaneousous"           | energy duration    | doubled suffix                                                                                              |
| "natural armora bonus"       | armor description  | stray "a" inside the sentence                                                                               |
| "for 20 hours The emanated…" | energy description | missing sentence period                                                                                     |
| "cre-1 ated" → "created"     | animate-dead prose | print hyphenation carrying a page number; normalized as a line-break artifact (the only word-stream change) |

## Findings in detail

1. **Base DCs.** `magic.epicSeeds` carries each seed's printed base DC (afflict 14, animate 25,
   animate dead 23, armor 14, banish 27, compel 19, conceal 17, conjure 21, contact 23, delude 14,
   destroy 29, dispel 19, energy 19, foresee 17, fortify 17, heal 25, life 27, reflect 27, reveal
   19, slay 25, summon 14, transform 21, transport 27, ward 14). The epic-seed-base-dc rule record
   anchors the intro's definition of the line ("the base DC of the Spellcraft check required to cast
   an epic spell with this seed").

2. **Cross-canon consistency.** The development gate ("access to all the seeds") now keys to typed
   seed records: every `Seed: name (DC n)` marker in the epic spell breakdowns resolves to one. The
   22-of-24 reference coverage and the five-marker ledger are pinned in `tools/test_epic_seeds.py`;
   the four composition anomalies from the epic spell audit are unchanged by this intake (their
   markers remain printed as uploaded).

3. **Boundary.** The seeds' prose includes development guidance ("For each additional 1d6 points of
   damage dealt, increase the Spellcraft DC by +2") and, for animate dead, an undead-type table. The
   table's values are the source of the three checked undead markers; the rest of the guidance stays
   prose, adjudicable from the canon text via `UNTYPED-ENTRIES.md` conventions.
