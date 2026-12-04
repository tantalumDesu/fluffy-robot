# Rules pending an implementation decision

This is a decision log, not canon or an implementation backlog. Do not wire an entry into
`dnd-core.json` or the helpers just because it is listed here. Link to the proposal rather than
duplicating rule text. When the table decides, record whether the rule was approved, kept manual, or
dropped.

| Rule                                     | Status               | Decision still open                                                                                                                                                  |
| ---------------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Giant wasp mount eligibility             | Deferred             | Intelligence and training details are absent; it is not a mount candidate.                                                                                           |
| Large monstrous spider                   | Deferred             | Suitability, carrying limits and training/control details.                                                                                                           |
| Unusual harnesses and body plans         | Deferred             | Fit beyond the confirmed bespoke unusual barding rule.                                                                                                               |
| Alternate Paladin mount balance          | Deferred             | Confirm advancement profiles and balance for newly allowed alternatives.                                                                                             |
| Permission to leave dropped items behind | Sheet choice for now | Whether and when to restrict this choice to the DM.                                                                                                                  |
| Encounter membership mechanics           | Deferred             | What encounter membership means for custody availability, shared party state, and per-actor availability windows; initiative already resolves on the campaign clock. |
| Figurine and summoning week windows      | Deferred             | "Twice per week" needs a week-window convention (rolling vs calendar) the source never defines; no convention is invented.                                           |

**Resolved:** Flight modes stay separate; Haste applies to each under its cap; a still-usable
alternative can prevent descent/falling. See
[the flight audit](CANON-AUDIT.md#flight-source-detail-and-resolved-interactions).

**Resolved:** Automatic dropped-item expiry and proximity grace were dropped from the design. Items
remain marked **Dropped** until picked up or explicitly left behind. See
[item lifecycle](item-lifecycle.md). Current-owner changes on permanent transfer are also a stated
design decision, not an open question.

## Later source additions: intelligent, cursed, artifact, and epic magic items

- [ ] Transcribe and add the intelligent item rules and tables.
- [ ] Transcribe and add the general cursed item rules and tables. The specific cursed item table
      and descriptions, plus the Sphere of Annihilation, are already included.
- [ ] Transcribe and add the artifact rules and descriptions.
- [ ] Transcribe and add the epic magic item rules and tables.

Until those sources are included, keep unsupported mechanics reference-only rather than inferring
them from ordinary magic-item rules.

## Intake 2026-12-04: transcription irregularities worth human adjudication

Source pages: toolsScreen.html, treasure.html, traps.html, wildernessAndEnvironment.html
(npcClasses.html was already covered by canon and skipped). Each item below is either a divergence
between sources or a layout artifact whose reconstruction a human should confirm. Files are canon;
log entries are not.

| #   | Item                                                    | Where                          | What to adjudicate                                                                                                                                                                                                                                               |
| --- | ------------------------------------------------------- | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Walls table footnote 2 has no anchor row                | DM SCREEN.txt (walls)          | The footnote ("apply to any other wall type") appears on the source page with no visibly anchored row; its intended scope is unknown.                                                                                                                            |
| 2   | Good Wooden door thickness rendered "1-1½ in."          | DM SCREEN.txt (doors)          | Transcribed "1-1-1/2 in."; the intended reading is almost certainly 1-1/2 in. (one and a half inches). Confirm and normalize.                                                                                                                                    |
| 3   | Candle bright illumination is "n/a"                     | DM SCREEN.txt (illum.)         | Candles illuminate to shadowy brightness only; "n/a" bright column matters if illumination is ever modeled. Confirm modeling intent.                                                                                                                             |
| 4   | Brown Mold CR: screen heading CR 6 vs chapter CR 2      | WILDERNESS AND ENVIRONMENT.txt | Chapter heading and prose both say CR 2 (DM SCREEN.txt transcribed CR 2); the source screen page's own heading printed CR 6. Chapter reading adopted; confirm.                                                                                                   |
| 5   | Treasure mundane-items nesting reconstructed            | TREASURE.txt                   | The source layout-table is flat; the d% range nesting was rebuilt with indentation and flagged in-file. Confirm the hierarchical reading.                                                                                                                        |
| 6   | Traps sound-trigger spell rendered bare "clairaudience" | TRAPS.txt                      | Standard SRD reading is "clairaudience/clairvoyance"; that restoration was transcribed. Confirm.                                                                                                                                                                 |
| 7   | Traps poison CR data in two-pair column layout          | TRAPS.txt                      | Restructured into a standalone alphabetical "Table: Poison CR Modifiers". Confirm the pairing/column reading.                                                                                                                                                    |
| 8   | Avalanche CR: screen CR 6 vs chapter CR 7               | WILDERNESS AND ENVIRONMENT.txt | Chapter heading says CR 7; DM SCREEN.txt carries "Avalanche (CR 6)" from the screen page. Divergence recorded, never force-matched. Confirm which source the screen page actually printed and whether it is a typo.                                              |
| 9   | Random Weather table footnotes 3 and 4                  | WILDERNESS AND ENVIRONMENT.txt | The source table shows footnote markers 3 and 4 but their text did not survive extraction; the transcribed footnotes ("in winter a thunderstorm becomes a snowstorm" / "a windstorm becomes a blizzard") are the standard SRD readings. Verify against the page. |
| 10  | Wilderness chapter source typos corrected               | WILDERNESS AND ENVIRONMENT.txt | Editorial only: duplicated phrase "more difficult more difficult" (desert light rubble), "Culumative" (catapult modifiers), street-width bracket "(1d4+1)×5 feet)]"; "as a guide when for extrapolating" kept verbatim.                                          |
