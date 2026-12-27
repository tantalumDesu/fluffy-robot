# Pending decisions and source questions

This register contains only decisions or source inputs that are still open. It is not canon or an
implementation backlog: do not change `dnd-core.json` or a helper from an entry here without the
required ruling or source. Resolved decisions and the history of delivered changes are in
[HISTORY.md](../HISTORY.md); current implementation priorities are in the [README](../README.md);
the source-backed audit and manual boundaries are in [CANON-AUDIT.md](../audits/CANON-AUDIT.md).

## Decisions requiring the DM or project owner

### Rules Compendium — "Core+", with precedence — RESOLVED 2026-12-18

The Rules Compendium enters the corpus as **"Core+" like the ELH** (book `RC`, tier `extension`): a
core-preserving layer, not new play content. Its ruling weight is the point — **RC always takes
precedence**: the Compendium is the most authoritative statement of any rule and wins every rule
ambiguity or contention by default (`core['books']` carries the precedence rank, RC = 2 against
every other book's 1; the RC's typed topic prose lives in `core['rulesDigest']`). The DM's
adjudication and house material still outrank every book at the table. Topic files enter as
`RC *.txt` (intakes 2026-12-18/19: RC ABILITY SCORE LOSS.txt — the "long-term" reading confirmed by
the owner — RC ACTIONS IN COMBAT.txt, RC ACTION TYPES.txt, RC AID ANOTHER.txt, RC APPRAISE.txt, RC
ARMOR CLASS.txt, RC ATTACKS OF OPPORTUNITY.txt, RC BONUSES.txt, RC BREATH WEAPON.txt, RC BULL
RUSH.txt, and RC CHANGING FORMS.txt, each transcription checked against the printed page).
Transcription convention: PDF extraction artifacts (broken "fi" ligatures, paste-glued table cells)
are corrected to the printed reading. The printed-quirks-stay-verbatim rule governs the **SRD and
core-rulebook transcriptions** (owner ruling 2026-12-19: it dates from editing that content for the
owner's own purposes). The **Rules Compendium is authoritative and copy-edited free of grammar
errors** (owner ruling 2026-12-19): its typos and agreement slips are repaired in the transcription
— so far "indicates an that" to "indicates that", "a number of magical effects provides" to
"provide", "uses use wild shape" to "uses wild shape", "for purpose of adjudicating" to "for the
purpose of adjudicating", and "is lapsed into" to "has lapsed into" — while wording choices that are
not grammar errors stand ("comalike stupor", "regardless of success", the book's no-space
em-dashes). A footnote marker following a numeric table value keeps the owner's deliberate
separating space (the Armor Class table's grappler row reads "+0 8" so the marker can never parse as
part of the value), while markers on row labels stay glued as printed.

### What constitutes "core" rules — RESOLVED 2026-12-16

The owner's scope decision, now typed into `sources` (each canon file carries `book` and `tier`) and
enforced by the campaign setup's `allowedBooks`/`allowedTiers` allowlists:

- **Core rules** (tier `core`): the PHB, DMG, and MM — the rules of ordinary play.
- **Core-preserving extensions** (tier `extension`): the Epic Level Handbook is a level extension of
  core that introduces nothing affecting the core rules (its psionic material is out of scope), and
  Savage Species is the corresponding character-type extension.
- **Variant material** (tier `variant`): Unearthed Arcana-derived options (TRAITS, FLAWS,
  REPUTATION) — opt-in rule changes that do affect core rules when enabled.
- **Psionics is quarantined entirely** (owner ruling 2026-12-17: it is an optional, tacked-on system
  that this project does not run). The one ELH epic-psionics feat, `improved-manifestation`
  (Improved Manifestation, EPIC FEATS.txt:809), is **not typed at all** — no feat record, no sheet
  effect, no curated category. The printed feat tables keep every printed row (printed canon), and
  the quarantine is exactly the rows without typed feats.

Attribution resolved (owner 2026-12-17): the eleven files that typed no book are all **the owner's
own material** — extensions of explicit rules or house tweaks for core rules. They type as book
`HOUSE`, tier `core`: ALTERNATIVE ANIMAL COMPANIONS, ANIMALS, BEASTS OF BURDEN, CREATURE
ADVANCEMENT, CREATURE ROLES, ITEM SHEET RULES, NPC MAGEWRIGHT, PULLED VEHICLES, RULES (the
cross-book index), UNUSUAL MOUNTS, WAR MOUNTS. A core-tier table runs them; an exact book list (like
`['PHB']`) excludes them.

### Two-weapon fighting penalty table (COMBAT MODIFIERS.txt:32–46) — RESOLVED 2026-12-15

The attack-and-damage pipeline audit (2026-12-15, `ATTACK-DAMAGE-AUDIT.md`) verified that the engine
mirrors the typed penalties table exactly, and that the typed prose and table are internally
consistent (base −6/−10; light off-hand reduces each by 2; the Two-Weapon Fighting feat reduces the
main hand by 2 and the off hand by 6). Mainstream D&D 3.5 printings instead give base −4/−8 (light
off-hand −2/−6; feat −2/−2; feat + light −0/−0). **Resolved (2026-12-15): the DM's live
transcription of Table 8–10 confirms the typed table cell-for-cell** — `Normal penalties –6/–10`,
`Off-hand weapon is light –4/–8`, `Two-Weapon Fighting feat –4/–4`,
`Off-hand weapon is light and Two-Weapon Fighting feat –2/–2`. Canon was fixed to the DM's copy
where it drifted: the table designation is `Table 8–10` and the column headers read `Primary Hand` /
`Off Hand` (they were transcribed as `Main hand` / `Off-hand`). The typed table stands as printed;
the engine and the pinned rows in `test_derived_stats.test_two_weapon_heavy_off_hand_rows` remain
correct as written.

### Epic encounter and experience award questions (ELH Tables 3–8, 3–9)

The Epic Level Handbook's Table 3–8 (Epic Encounter Numbers), Table 3–9 (Epic Experience Point
Awards), and the surrounding prose ("Running an Epic Game", ch. 3) are task-authorized agent intake
(2026-12-14), transcribed from three scans and **verified cell-by-cell against the DM's hand
transcription (2026-12-14)**: Table 3–8 matches in all 108 cells; Table 3–9 matches in 539 of 540,
the single variance being the adjudicated cell below. All items are resolved and recorded here for
provenance:

- **One deviant award cell (RESOLVED 2026-12-14):** the 37th-level row at CR 35 prints **5,500**
  where the printed formula (37 × 150) gives 5,550; both scans agree on the print. DM ruling: go
  with the formula — source-book editing is not trusted over its own printed math. The typed cell is
  **5,550** and the whole typed grid is formula-consistent; the printed 5,500 is kept here for
  provenance and is confirmed by the DM's copy (the print does read 5,500).
- **Rows 31st–39th (and above 40th) have no printed table row (RESOLVED 2026-12-14):** the printed
  "Any" rule row generates them and the runtime instantiates it mechanically, as printed rule and
  nothing invented. The DM confirmed this application.
- **The "Pair" column duplicates "Two" in every printed row** (confirmed against the DM's copy):
  20/21/22-style pairs all resolve to the same EL as two creatures. Typed as printed; both keys are
  available.
- **The row key prints "Party Level"** (confirmed against the DM's copy) where the DMG table's is
  "EL"; the runtime treats party level and EL as the same measure here, following the printed prose.
- **One OCR wording variance (RESOLVED 2026-12-14):** the scans disagreed on "The nature of an
  encounter" vs "the encounter" in the Epic Encounters prose; the DM's copy confirms **"an"**,
  matching the typed text.

### Encounter and experience award questions

The DMG experience-award and encounter-level tables (Tables 2–6, 3–1, 3–2) are transcribed and
verified; all items below are resolved by DM rulings (2026-12-14) and recorded here for provenance:

- **Ogre Challenge Rating in the printed walkthrough (RESOLVED 2026-12-14):** the Encounter Numbers
  example ("four CR 2 monsters make a good 6th-level encounter") predates the Monster Manual erratum
  that raised the ogre's CR to 3. DM ruling: the example stays verbatim and a campaign-ruling note
  in the canon (typed as `multipleMonsters.ogreErratumNote`) records that with the errata'd ogre the
  same EL 6 lookup yields three CR 3 creatures.
- **NPC Challenge Ratings table, 2003 vs. premium printing (RESOLVED 2026-12-14):** DM ruling:
  premium printing only. The typed data keeps the premium (errata-consistent) values; the 2003 rows
  and wording stay recorded here as the known variant.
- **Fractional Challenge Ratings beyond 1/2 (RESOLVED 2026-12-14):** DM ruling: the generalization
  is blessed as printed-consistent arithmetic (any m/n CR computes as CR m then divided by n, half
  up). Recorded as a campaign ruling in the canon (typed as `fractionRuleExtension`); the printed
  text names only CR 1/2.
- **Encounter Difficulty table header (RESOLVED 2026-12-14):** the third column's header was not
  legible in the available scans. The DM's transcription confirms the printed header as "% of Total
  | Encounter | Description", now typed as printed (the typed column key stays
  `elRelativeToPartyLevel`); the rows and descriptions matched the DM's copy exactly.
- **Ad hoc encounter example overlaps (RESOLVED 2026-12-14):** DM ruling: the lookup returns every
  printed match and the DM chooses; nothing is smoothed or invented.

### Mounts and unusual body plans

- **Giant wasp:** its supplied land and fly speeds are known, but Intelligence and training details
  are absent. It is not a mount candidate until eligibility is supported.
- **Large monstrous spider:** suitability, carrying limits, training and control remain undecided.
- **Unusual harnesses and body plans:** decide fit beyond the confirmed bespoke unusual-barding
  rule.
- **Alternate Paladin mounts:** confirm advancement profiles and balance for newly allowed
  alternatives. A candidate flag is not a complete advancement profile.

### Dropped items

Items remain marked **Dropped** until recovered or explicitly left; automatic expiry and proximity
grace were dropped from the design. The leave-behind policy is resolved (owner ruling 2026-12-14):
the player proposes leaving an item behind as a request and the DM confirms it in the campaign
ledger, at which point it takes effect. See [item lifecycle](item-lifecycle.md).

### Hireling and follower economy

The cohort XP rules and the HIRELINGS daily-wage table are transcribed. The owner has deliberately
left the economy open until a design settles (owner note 2026-12-16: no system in mind yet — the
topic is parked until the owner returns to it). Still undecided: danger pay; the distinction between
followers and hirelings; and which NPC classes qualify for hireling roles. Do not extend the wage
table or build the economy until these decisions land. Existing cohort rounding, roster, custody,
purchase, and award rulings are recorded in [HISTORY.md](../HISTORY.md).

### Savage Species derivation adjudication — deferred 2026-12-16

The owner will return to the nine derived racial baselines and the held stat-block questions later:
the decision-making process could probably be automated to an extent, but not with the current
implementation. The derived values stay in place flagged as derived; nothing new derives until the
owner picks this up.

### Encounter and combat scope

- **Encounter difficulty, selection, and XP awards (DELIVERED):** the DMG Experience Point Awards
  (2–6), Encounter Numbers (3–1), and Encounter Difficulty (3–2) tables, plus the epic ELH Tables
  3–8/3–9, are transcribed and typed (`mechanics.experienceAwards`, `mechanics.encounterLevels`,
  `mechanics.epicExperienceAwards`, `mechanics.epicEncounterNumbers`); `tools/experience.py` runs
  them and `tools/encounter_prep.py` builds prep plans from them. Random encounter tables by
  terrain, hazard resolution, and journey pacing still have no supporting source tables.
- **Unified turn-driven combat engine:** initiative, action budgets, attack resolution, maneuvers,
  encounter membership, and condition machinery exist, but there is no single turn-by-turn resolver.
  Two owner rulings now bound the choice (2026-12-16): the project is **TotM-only — no grid or map
  geometry will ever be modeled** (the owner DMs purely theater-of-the-mind), and **any roll or
  effect the player did not explicitly roll is pushed to the DM before any result reaches a player,
  so the DM can fudge behind the digital DM screen**. What remains open is which reactions and world
  facts a future resolver computes versus what stays DM-mediated.
- **Overland encounter and travel pacing:** random encounter tables, hazard resolution, and journey
  pacing have no supporting source tables or settled design. Current movement helpers move the
  party; they do not generate or run wilderness encounters. The owner has supplementary source
  material in hand (2026-12-16); intake candidates are listed under Later source intake.

### Player-to-player aid for skill checks and spells (SPECIAL ATTACKS.txt:23) — RESOLVED 2026-12-18

The corpus's Aid Another prose lets the standard action "help a friend in other ways, such as when
he is affected by a spell, or to assist another character's skill check" but states **no bonus** for
those uses (the combat use prints +2 attack or +2 AC). The Rules Compendium's Aid Another entry —
now the winning text ("RC always takes precedence") — settles it: the helper rolls (no taking 10 or
20), a check of **10 or higher grants +2**, with 5 or more ranks **Expert Assistance** scales the
bonus to check // 10 + 1, and multiple helpers' bonuses stack.
`tools/player_interactions.aid_skill_check` derives the bonus from its recorded inputs
(`checkResult`, `helperRanks`) with `bonus` kept as the DM's explicit override; a recorded roll
below 10 fails the aid.

### Later source intake

Epic magic-item rules and tables are delivered (CREATING EPIC MAGIC ITEMS.txt is typed and audited;
see EPIC-MAGIC-ITEMS-AUDIT.md). Cursed-item and artifact creation are ruled out of scope; their
existing descriptions and workflows remain in the core. See [HISTORY.md](../HISTORY.md) for that
scope ruling.

Candidate supplementary intake (owner has material in hand, 2026-12-16). The standing scope rule
governs every candidate: no firm campaign identity — named settings, nations, deities,
organisations, and setting-proprietary nouns stay out, and core-rulebook concepts remain the
vocabulary. Strongest candidates for the DM-side gaps (traps, obstacles, overland encounters,
weather, campaign setup): Dungeonscape (dungeon traps and hazards), Frostburn/Sandstorm/Stormwrack
(environment, weather, terrain hazards), the Dungeon Master's Guide II (traps, NPC and adventure
tools), Unearthed Arcana (rules variants for the campaign-setup allowlists, surfaced as
`rulesVariantIds`), Deities & Demigods (deity-building mechanics only; named pantheons are campaign
state, never canon), the Planar Handbook (planar domains and prestige mechanics), and Monster
Manuals III–V (bestiary additions). The Rules Compendium is already in the corpus as "Core+" with
precedence; its topic files continue to enter `RC/` and the `rulesDigest` as they are ingested.
Settings and magazines stay out entirely. Every intake is task-authorized and DM-verified like the
earlier ones.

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
faithfully carry them; the full table with derivations is in
[BESTIARY-AUDIT.md](../audits/BESTIARY-AUDIT.md). Source confirmation welcome; do not reconstruct.
The groups: breath-weapon save DCs above the Constitution formula (the sample half-dragon's `DC 14`,
which fits a 1/2-racial-HD scope on a template creature, and the nessian warhound's `DC 13`, which
contradicts its own Con 20 and 12 Hit Dice); grapple lines above formula (choker's +4 racial is
documented and "already included in the statistics block"; hamatula and black pudding match that +4
pattern; the nightshades +2, iron golem +1, and werewolf lord −2 do not); touch lines below the
components (ghast 12, bat swarm 14, vargouille 11); flat-footed lines that keep the Dexterity bonus
(nine entries, listed in the audit); hit-point parentheticals above or below the dice average (ten
entries, including the gorgon's 85 hp against the corpus's own 84 for the same dice and the rat
swarm's `4d8 (13 hp)`); and the mohrg's +9 initiative.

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
verbatim and marks each conflict. All groups resolved (full derivations in MAGIC-ITEM-AUDIT.md):

- **Price/cost pairs whose own arithmetic does not balance (RESOLVED 2026-12-14):** owner ruling:
  hold both verbatim — where the print is internally inconsistent and no repair is provable, the
  printed market price governs market value, the printed cost pair stands as printed, and the
  mismatch stays flagged. Pinned group: Breastplate of Command 25,400 vs 21,600
  (`MAGICAL ARMOR.txt:199`), Celestial Armor 22,400 vs 25,100 (`:203`), Frost Brand 54,475 vs 54,613
  (`MAGICAL WEAPONS.txt:229`), Maul of the Titans 25,305 vs 18,305 (`WONDROUS ITEMS.txt:872`),
  Screaming Bolt 267 vs 253.5 (`MAGICAL WEAPONS.txt:279`), and Spined Shield 5,580 vs 5,527.5
  (`MAGICAL ARMOR.txt:275`).

Resolved 2026-12-14 and removed from the open list: the assassin's dagger (owner ruled the prose's
18,302 gp governs; the table cell is corrected) and the javelin of lightning's cost XP (30 was a
transcription error for 60; corrected at source).
