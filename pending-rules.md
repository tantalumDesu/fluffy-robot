# Pending decisions and source questions

This register contains only decisions or source inputs that are still open. It is not canon or an
implementation backlog: do not change `dnd-core.json` or a helper from an entry here without the
required ruling or source. Resolved decisions and the history of delivered changes are in
[HISTORY.md](HISTORY.md); current implementation priorities are in the [README](README.md); the
source-backed audit and manual boundaries are in [CANON-AUDIT.md](CANON-AUDIT.md).

## Decisions requiring the DM or project owner

### Epic encounter and experience award questions (ELH Tables 3–8, 3–9)

The Epic Level Handbook's Table 3–8 (Epic Encounter Numbers), Table 3–9 (Epic Experience Point
Awards), and the surrounding prose ("Running an Epic Game", ch. 3) are task-authorized agent intake
(2026-12-14), transcribed from three scans and **verified cell-by-cell against the DM's hand
transcription (2026-12-14)**: Table 3–8 matches in all 108 cells; Table 3–9 matches in 539 of 540,
the single variance being the adjudicated cell below. Remaining questions:

- **One deviant award cell (RESOLVED 2026-12-14):** the 37th-level row at CR 35 prints **5,500**
  where the printed formula (37 × 150) gives 5,550; both scans agree on the print. DM ruling: go
  with the formula — source-book editing is not trusted over its own printed math. The typed cell is
  **5,550** and the whole typed grid is formula-consistent; the printed 5,500 is kept here for
  provenance and is confirmed by the DM's copy (the print does read 5,500).
- **Rows 31st–39th (and above 40th) have no printed table row:** the printed "Any" rule row (EL–1,
  EL, EL+1 | EL–2 | … | EL–1 + EL–3) generates them, and the runtime instantiates it as printed
  rule. Confirm that mechanical application is wanted for levels outside the printed rows.
- **The "Pair" column duplicates "Two" in every printed row** (confirmed against the DM's copy):
  20/21/22-style pairs all resolve to the same EL as two creatures. Typed as printed; both keys are
  available.
- **The row key prints "Party Level"** (confirmed against the DM's copy) where the DMG table's is
  "EL"; the runtime treats party level and EL as the same measure here, following the printed prose.
- **One OCR wording variance** between scans ("The nature of an encounter need not change" vs "The
  nature of the encounter…"); typed "of an encounter" (2 of 3 scans).

### Encounter and experience award questions

The DMG experience-award and encounter-level tables (Tables 2–6, 3–1, 3–2) are transcribed and
verified, but a few printed conflicts and gaps need the DM's call:

- **Ogre Challenge Rating in the printed walkthrough:** the Encounter Numbers example ("four CR 2
  monsters make a good 6th-level encounter") predates the Monster Manual erratum that raised the
  ogre's CR to 3 (the corpus core uses the errata'd CR 3). The example is transcribed verbatim as
  printed; if the errata'd CR is used instead, the same lookup gives three CR 3 creatures at EL 6.
- **NPC Challenge Ratings table, 2003 vs. premium printing:** the 2003 printing lists the ogre NPC
  rows as CR 3/3/11 (warrior 1) and CR 3/4/12 (fighter 1) and says the class-less ogre "has a CR of
  2"; the premium printing lists CR 4/4/12 and CR 4/5/13 and says "CR of 3" (consistent with the
  errata'd ogre). The corpus uses the premium values. The two printings also word the
  associated/nonassociated class rule differently (2003: "add the creature's base CR to its total
  class levels"). Decide whether the 2003 variant is worth a documented alternative.
- **Fractional Challenge Ratings beyond 1/2:** the printed text only says to calculate XP as if a CR
  1/2 creature were CR 1, then divide by 2 (or pair them as CR 1). The engine generalizes the
  division to any 1/n CR and to numerators above 1 (2/3, 3/4) as printed-consistent arithmetic; that
  generalization is not printed in as many words.
- **Encounter Difficulty table header (RESOLVED 2026-12-14):** the third column's header was not
  legible in the available scans. The DM's transcription confirms the printed header as "% of Total
  | Encounter | Description", now typed as printed (the typed column key stays
  `elRelativeToPartyLevel`); the rows and descriptions matched the DM's copy exactly.
- **Ad hoc encounter example overlaps:** the printed Table 3–1 lists some groups at two ELs (four CR
  1/2 creatures fit EL 2 and EL 3 cells); the ad hoc text ("four orcs EL 3, eight orcs EL 5") picks
  the higher match without explaining why. The lookup returns every printed match and does not
  smooth the overlap away.

### Mounts and unusual body plans

- **Giant wasp:** its supplied land and fly speeds are known, but Intelligence and training details
  are absent. It is not a mount candidate until eligibility is supported.
- **Large monstrous spider:** suitability, carrying limits, training and control remain undecided.
- **Unusual harnesses and body plans:** decide fit beyond the confirmed bespoke unusual-barding
  rule.
- **Alternate Paladin mounts:** confirm advancement profiles and balance for newly allowed
  alternatives. A candidate flag is not a complete advancement profile.

### Dropped items

The current sheet lets the player choose to leave a dropped item behind; items otherwise remain
marked **Dropped** until recovered or explicitly left. Automatic expiry and proximity grace were
dropped from the design. The remaining policy question is whether the explicit leave-behind choice
should be DM-only. See [item lifecycle](item-lifecycle.md).

### Hireling and follower economy

The cohort XP rules and the HIRELINGS daily-wage table are transcribed. The owner has deliberately
left the economy open until a design settles. Still undecided: danger pay; the distinction between
followers and hirelings; and which NPC classes qualify for hireling roles. Do not extend the wage
table or build the economy until these decisions land. Existing cohort rounding, roster, custody,
purchase, and award rulings are recorded in [HISTORY.md](HISTORY.md).

### Encounter and combat scope

- **Encounter difficulty, selection, and XP awards:** the Monster Manual corpus has 479 creature
  records with typed challenge ratings, and `TREASURE TABLES.txt` now supplies encounter treasure
  values and loot tables. The separate DMG Encounter Levels and Experience Point Awards tables are
  still not transcribed, so the encounter generator/manager must wait for those sources; do not
  invent the scaling or award formula.
- **Unified turn-driven combat engine:** initiative, action budgets, attack resolution, maneuvers,
  encounter membership, and condition machinery exist, but there is no single turn-by-turn resolver.
  Whether to build that wider engine, and what decisions stay DM-mediated, remains a design choice.
- **Overland encounter and travel pacing:** random encounter tables, hazard resolution, and journey
  pacing have no supporting source tables or settled design. Current movement helpers move the
  party; they do not generate or run wilderness encounters.

### Later source intake

Epic magic-item rules and tables remain untranscribed. Until the owner supplies the canon text, keep
unsupported mechanics reference-only rather than inferring them from ordinary magic-item rules.
Cursed-item and artifact creation are ruled out of scope; their existing descriptions and workflows
remain in the core. See [HISTORY.md](HISTORY.md) for that scope ruling.

## Bestiary decisions awaiting adjudication or source confirmation

The transcriptions remain as printed. Do not normalize a disputed value from a related creature or
from a rule-of-thumb when the source leaves a conflict.

### MONSTER MANUAL S

- Satyr race: “which provide 5d8 Hit Dice” conflicts with its stat block's 5d6; Fey Hit Dice are d6.
- Shadow: “Fly 30 ft. (good) (8 squares)” conflicts with 30 ft. being 6 squares (the greater shadow
  prints 40 ft. for 8 squares).
- Criosphinx: Spot +1 appears beside Listen +11 with Alertness.
- Androsphinx: its spell line names Good, Healing, and Protection domains; the footnote names Good
  and Healing.
- Blue slaad: its Treasure cell was empty after the table's swapped cells were restored; “Standard”
  is not source-confirmed.
- Death slaad: its description repeats the gray slaad's wording, despite saying they look exactly
  alike; whether the duplicate is deliberate is unresolved.

### MONSTER MANUAL TUVWXYZ

- Troll race darkvision 60 ft. versus the stat block's 90 ft.
- Truly horrid umber hulk: Full Attack repeats the base umber hulk's values; flat-footed AC 24 is
  above AC 22; initiative is printed as 0. The umber hulk's Hit Dice are printed “8d8+35”.
- Minotaur zombie 12d8+3 and gray render zombie 20d8+3 conflict with zombie Hit Dice being d12.
- Wyvern zombie has “–2 size” despite being Large; kobold zombie Attack +1/+2 conflicts with its
  Full Attack +0/+1.
- Troll hunter flat-footed AC 20; elite vampire AC “+1 Monk”; titan AC “+11 +4 half-plate armor”.
- Yuan-ti halfblood Level Adjustment “By character class”; pureblood skill points have no printed
  minimum; yuan-ti refers to snake stats on page 280; xorn has “+3/+1”.
- Celestial charger neutralize poison DC 20 conflicts with the unicorn's DC 21.

### Mephit source-copy questions

Some mephit pairs have identical stat lines in both Monster Manual and Improved Familiars copies:
ooze/water and magma/steam match throughout; air/dust differ in fly speed (60 ft. versus 50 ft.).
Ooze and water also share the printed acid arrow 1/hour and stinking cloud 1/day spell-like
abilities (DC 15), while their breath weapons and fast-healing conditions differ. If the owner's
printing differs, the exact source passage is needed; do not reconstruct missing text. Two further
wordings are typed exactly as the copy reads: the fire mephit's breath basis says "includes a +1
racial **adjustment**" where the other nine mephits say "bonus", and the earth mephit's spell-like
entry omits the "save DC is Charisma-based" sentence its family formula ("save DC 12 + spell level")
implies.

### Stat-line arithmetic anomalies

Several stat lines print figures that disagree with the derived arithmetic while their typed records
faithfully carry them; the full table with derivations is in [BESTIARY-AUDIT.md](BESTIARY-AUDIT.md).
Source confirmation welcome; do not reconstruct. The groups: breath-weapon save DCs above the
Constitution formula (the sample half-dragon's `DC 14`, which fits a 1/2-racial-HD scope on a
template creature, and the nessian warhound's `DC 13`, which contradicts its own Con 20 and 12 Hit
Dice); grapple lines above formula (choker's +4 racial is documented and "already included in the
statistics block"; hamatula and black pudding match that +4 pattern; the nightshades +2, iron golem
+1, and werewolf lord −2 do not); touch lines below the components (ghast 12, bat swarm 14,
vargouille 11); flat-footed lines that keep the Dexterity bonus (nine entries, listed in the audit);
hit-point parentheticals above or below the dice average (ten entries, including the gorgon's 85 hp
against the corpus's own 84 for the same dice and the rat swarm's `4d8 (13 hp)`); and the mohrg's +9
initiative.

### Source omissions — not invitations to infer

- Dragon skills and feats have purchase guidance only.
- Per-sample prose is absent for skeleton/zombie samples and for the sample ghost's combat.
- Dash-printed Level Adjustment (296), grapple (12), Constitution (57), and Intelligence (43) values
  remain unprovided.
- The mindless assassin vine and lemure have no Skills/Feats lines.

These omissions stay as source gaps unless new canon or an explicit ruling is supplied. They are not
silently filled from related creatures.

## Magic item price questions

Source confirmation welcome; do not reconstruct. The typed catalogue holds the printed figures
verbatim and marks each conflict. The six open groups (full derivations in MAGIC-ITEM-AUDIT.md):

- **Price/cost pairs whose own arithmetic does not balance** (market figure vs the figure the
  printed cost implies, no obvious typo repair): Breastplate of Command 25,400 vs 21,600
  (`MAGICAL ARMOR.txt:199`), Celestial Armor 22,400 vs 25,100 (`:203`), Frost Brand 54,475 vs 54,613
  (`MAGICAL WEAPONS.txt:229`), Maul of the Titans 25,305 vs 18,305 (`WONDROUS ITEMS.txt:872`),
  Screaming Bolt 267 vs 253.5 (`MAGICAL WEAPONS.txt:279`), and Spined Shield 5,580 vs 5,527.5
  (`MAGICAL ARMOR.txt:275`).

Resolved 2026-12-14 and removed from the open list: the assassin's dagger (owner ruled the prose's
18,302 gp governs; the table cell is corrected) and the javelin of lightning's cost XP (30 was a
transcription error for 60; corrected at source).
