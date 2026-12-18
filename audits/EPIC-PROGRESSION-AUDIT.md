# Epic progression audit — 2026-12-15

The last shortlist batch: the epic character progression beyond 20th level against
`EPIC SAVE AND ATTACK BONUSES.txt`, the `EPIC *.txt` class tables, and `EXPERIENCE AND LEVELS.txt`.
Scope: `tools/level_history.py` (the class-row selection and the epic character-level track),
`tools/derived_stats.py:703` (sheet composition), `tools/character_advancement.py`
(`character_level_grants` cadence), and the typed epic class records.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                                                        | Class    | Resolution                             |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | -------------------------------------- |
| 1   | The epic save/attack table is typed exactly as printed (21st–30th: +0/+1 through +5/+5) and composes as the print states — "on top of their final 20th-level base bonuses": the class-table rows freeze at character level 20 and the epic track adds per character level                                                      | verified | No change (pin added)                  |
| 2   | No epic bonus below 21st (a 20th-level character carries `epicCharacterBonuses: null`)                                                                                                                                                                                                                                         | verified | No change (pin added)                  |
| 3   | Beyond 30th level fails closed: the printed epic class tables end at 30th, and recording a 31st level refuses with a named error ("Expected one progression row") rather than inventing a continuation                                                                                                                         | verified | No change (pin added)                  |
| 4   | The grants cadence continues at the printed pattern: general feats every third level (21st, 24th, 27th, 30th continuing 3rd/6th/…/18th) and ability increases every fourth level (24th, 28th continuing 4th/8th/…/20th), sourced to the `EXPERIENCE AND LEVELS.txt` advancement steps                                          | verified | No change (pin added)                  |
| 5   | Epic class features match their own tables: per-class bonus-feat cadences (fighter every two levels after 20th, barbarian every four, monk every five), the epic ladders (rage, trap sense, wild shape, sneak attack, inspire courage), spell-progression caps, and the epic records' hit dice and skill points (d10; 2 + Int) | verified | No change (pins exist)                 |
| 6   | Multiclass base rows freeze at the 20th **character** level: a fighter 20 / wizard 5 at character level 25 keeps the fighter-20 row plus the level-25 epic track — the literal reading of "their final 20th-level base bonuses"                                                                                                | stance   | Pin added to make the reading explicit |

## Findings in detail

1. **Composition.** A 25th-level fighter's attack bonus is 23 = the fighter's 20th-level base attack
   bonus (+20) + the level-25 epic attack bonus (+3); at 30th, 25 = +20 + +5. Saves add the epic
   save bonus the same way. The multiclass sum takes each class's row as it stood at character level
   20 ("Select rows, not bonuses… epic BAB and save bonuses use a separate character-level track",
   `level_history.py`).

2. **The multiclass reading.** The printed line is the local authority ("on top of their final
   20th-level base bonuses"); the engine follows it literally — class-table BAB/save rows contribute
   only through character level 20, and everything after runs on the epic track. If the table reads
   the line as letting class rows taken after 20th (a wizard's low levels acquired by an epic
   character) add their table values too, that is a DM ruling to record; the pin keeps the current
   reading visible and stable either way.

## Notes

Epic XP beyond the printed award grid (levels 31st–39th and the formulas) was resolved earlier
(2026-12-14, `pending-rules.md`); this batch covers progression, not awards. The epic feat and
ability cadences extend the printed 1st–20th patterns ("every third level", "every fourth level")
into the epic range — pattern continuation with provenance, consistent with the corpus's formula
stances; the typed rule (`ability-increases-and-feats`) anchors both cadences to
`EXPERIENCE AND LEVELS.txt` step 4/step 7. Class-feature ladders that the epic tables print only
through 30th stop there alongside the save/attack table (finding 3).
