# Work history — the dated record

This is the repository's historical class of file: an append-only record of what landed, when, and
in which commits, carrying the slice-by-slice narrative verbatim. The living documents — the
[README](README.md) (current state and direction), [CANON-AUDIT.md](audits/CANON-AUDIT.md) (canon
ownership), [ITEM-SYSTEM-AUDIT.md](audits/ITEM-SYSTEM-AUDIT.md) (item-system verdict and gap
dispositions), and the [integration guide](docs/integration-guide.md) (callable APIs) — are kept
declarative about the present; when they point to "the dated slice record", it lives here. New work
appends a dated section with its commit anchors; existing entries are not rewritten.

## 2026-12-19 — The RC is copy-edited: grammar errors repaired

- Owner ruling: the printed-quirks-stay-verbatim rule dates from editing SRD and core-rulebook
  content and governs those transcriptions; the **Rules Compendium is authoritative and free of
  grammar errors**. Six fixes applied across the digest: "indicates an that" to "indicates that"
  (actions in combat, footnote 1), "a number of magical effects provides" to "provide" (armor
  class), "uses use wild shape" to "uses wild shape" and "for purpose of adjudicating" to "for the
  purpose of adjudicating" (changing forms), and "is lapsed into" to "has lapsed into" twice
  (ability score loss). Wording choices that are not grammar errors stand: "comalike stupor",
  "regardless of success", the no-space em-dashes. The grappler-row "+0 8" spacing rule stands (it
  is parsing disambiguation, not editing). The convention register and the RC digest audit record
  the reversal; the pin tests now assert the cleaned forms and reject the old ones.

## 2026-12-19 — Rules Compendium: Changing Forms completed

- The owner's re-send completes the Changing Forms chapter (`changing-forms-2.txt` supersedes the
  first paste, as with Actions in Combat): the shared part is byte-identical to what was ingested,
  and the chapter now also carries REVISED SPELLS (animal shapes, baleful polymorph, shapechange —
  the significantly reworked spell descriptions, including the polymorph-subschool pointer) and
  DRUIDS (a thousand faces and the reworked wild shape: 1 hit point per Hit Die on use, the
  elemental forms, and the size/creature-type progression). Interventions for adjudication: 36 curly
  apostrophes straightened, four extraction line-wraps rejoined, the "fi re" ligature break restored
  to "fire", and the asymmetric "creature— such as" spacing normalized to the book's own no-space
  em-dash style. Kept verbatim and flagged: "Each time a druid uses use wild shape" (a doubled word
  — every public rendering of the sentence reads "uses wild shape", but the RC prints real typos, so
  it stays until the owner rules) and "for purpose of adjudicating effects" (verified as printed in
  the source spell).

## 2026-12-19 — Rules Compendium: Bull Rush and Changing Forms

- Two more topic files enter the digest: `RC BULL RUSH.txt` (the standard-action or charge
  initiation with its 25% astray chance on nearby attacks of opportunity, opposed Strength checks
  with the size and stability modifiers, and the push results including the fail-back-and-fall
  case), and `RC CHANGING FORMS.txt` (alternate form and change shape as full bullet-by-bullet
  change sets, with their printed differences intact — "extraordinary special attacks" vs
  "extraordinary abilities and attacks", and the true seeing, template, and gear rules). The
  separated-body-parts detail is printed and kept. Interventions for adjudication: 14 curly
  apostrophes straightened (6 + 8) and one extraction line-wrap rejoined (the spellcasting bullet's
  "spells that have / somatic components"); nothing else changed.

## 2026-12-19 — Rules Compendium: Attacks of Opportunity, Bonuses, Breath Weapon

- Three topic files enter the digest: `RC ATTACKS OF OPPORTUNITY.txt` (threatened squares and reach,
  the provocation rules, the interrupt resolution, and one-per-round with the multiple-opportunity
  rules), `RC BONUSES.txt` (the stacking rules — types stack, identical types don't except dodge and
  some circumstance, untyped stacks unless same-effect, penalties take the worst — and all sixteen
  bonus types), and `RC BREATH WEAPON.txt` (standard action, no attack roll, the breath save DC 10 +
  1/2 racial HD + Con, and immunity to your own breath). Interventions for adjudication: 32 curly
  apostrophes straightened to the corpus style (17 + 9 + 6) and nothing else — no wraps, no glue, no
  ligature breaks. Kept as supplied and flagged: the Attacks of Opportunity file's two tab-indented
  lines under "Two methods of movement" — the printed page sets "Moving out of more than one
  square..." as its own paragraph after "See Movement, page 90", and the supplied indentation was
  kept exactly.

## 2026-12-18 — The extraneous CSV: diagnostics are not deliverables

- `MAGIC-CREATION-COSTS.csv` is removed from the repository and gitignored. Owner ruling: it seems
  extraneous — correct the original file. The original is `tools/audit_magic_prices.py`, which now
  writes the comparison as a disposable local diagnostic with no tracked-freshness (`--check`)
  contract; the audit ledgers name the regeneration command instead of linking the file. The data is
  unchanged and fully reproducible (`python3 -m tools.audit_magic_prices`); its own columns confirm
  the catalogue matches the prose on all 80 rows, so no original data file needed correcting.
- The audit link matcher is extended to markdown links to code (`*.py`): the reorg's link rewrite
  had only fixed `*.md` targets, leaving 21 silently broken code links in five documents. All 203
  document links now resolve, and the synthetic-repo regression test pins both link kinds and both
  directions.

## 2026-12-18 — RC digest audit

- Pre-merge audit of the digest stream ([RC-DIGEST-AUDIT.md](audits/RC-DIGEST-AUDIT.md)): both new
  transcriptions reproduce their uploads exactly at the declared interventions (no undeclared
  changes), the Armor Class footnotes are complete (1–10 defined and used, shared markers 1 and 9
  deliberate), every digest entry equals its canon file minus the generator's trailing newline, and
  the RC-vs-PHB divergences the new entries outrank are recorded without reconciliation (Appraise
  failure phrasing, the fuller AC formula, the denied-Dexterity clause). No blocking findings.

## 2026-12-18 — Rules Compendium: Armor Class

- `RC ARMOR CLASS.txt` enters the digest: the AC formula (10 + size + Dex + armor + shield +
  deflection + insight + natural armor + dodge + other), each bonus type's treatment (enhancement
  stacks into the bonus it improves; any situation denying Dex also denies dodge), the Armor Class
  Modifiers table with its ten footnotes, and the touch and flat-footed formulas. Interventions for
  adjudication: 18 curly apostrophes straightened to the corpus style and two extraction line-wraps
  rejoined; everything else is the uploaded baseline. Kept verbatim and flagged: the grappler row's
  ranged cell extracts as "+0 8" (footnote marker space-separated where other markers glue tight),
  "Pinned9, 10" vs "Balance)1,2" marker spacing, and "a number of magical effects provides such
  bonuses" — the last confirmed as the printed wording against the book's own text. A homebrew wiki
  expands the touch and flat-footed formulas into additive form and drops size from touch; the
  printed subtraction form stands. Correction to the Appraise record below: the uploads are clean LF
  — its "CRLF line endings normalised" note was a preview display artifact; the other listed
  interventions stand.

## 2026-12-18 — Documentation refresh; RC Appraise

- Documentation refreshed after the folder reorganisation merged: the README's canon section names
  the book-folder layout and the folder-as-attribution rule, the pending register's RC intake list
  is current, and its sourcebook-candidate draft now carries the full coverage plan (Dungeonscape,
  Frostburn/Sandstorm/Stormwrack, DMG II, UA surfaced as `rulesVariantIds`, Deities & Demigods
  mechanics-only, Planar Handbook, MM III–V; settings and magazines stay out). A
  `player_interactions.aid_skill_check` reference typo is fixed.
- `RC APPRAISE.txt` enters the digest: the one-minute appraisal (hasty in 1 round at DC +5), the
  failure misjudgment of 2d6+3 x 10% of actual value, the no-retry rules, the "tell which race made
  an item" DC 10 task, and the item-quality ladder (common 12 through unique 30). Interventions for
  adjudication: CRLF line endings normalised, curly apostrophes straightened to the corpus style,
  one paste-glued comma ("foodstuffs,raw") re-spaced, two extraction line-wraps rejoined, and
  `format_canon`'s ASCII pass turned the printed "×" into "x"; the printed no-retry wording
  ("regardless of success") stays verbatim.

## 2026-12-18 — Repo folders; Aid Another settles the skill-aid bonus

- The repository is organised into folders: canon transcriptions live in their book folders (`PHB/`,
  `DMG/`, `MM/`, `ELH/`, `SS/`, `UA/`, `RC/`, `HOUSE/` — the folder is the book attribution), the
  living design docs in `docs/`, and the audit ledgers in `audits/`. The typed data is unchanged
  (files are still named by basename in every `source`); the generator fails closed on a canon file
  outside a book folder. Markdown links must resolve from their document (`tools/audit_docs.py` now
  checks that).
- `RC AID ANOTHER.txt` enters the digest and settles the open skill-aid question: +2 on a check of
  10 or higher, Expert Assistance (5+ ranks) scaling to check // 10 + 1, helpers' bonuses stack.
  `player_interactions.aid_skill_check` now derives the bonus from recorded inputs with the DM's
  override kept. One "fi"-ligature paste artifact ("fi t") corrected per the convention.

## 2026-12-18 — Rules Compendium: Actions in Combat and Action Types

- The action economy chapters enter the digest: `RC ACTIONS IN COMBAT.txt` (the full act/AoO/page
  table with its 31 footnotes) and `RC ACTION TYPES.txt` (standard, move, full-round, free, swift,
  immediate, not-an-action, restricted activity). The owner's corrected re-send replaced the first
  paste (broken "fi" ligatures fixed); one paste-glued table cell was restored to its columns, and
  the printed footnote 1 typo ("indicates an that") stays verbatim. The typed entries live in
  `core['rulesDigest']` with precedence 2 — the winning text of any rule contention.

## 2026-12-18 — Rules Compendium: "Core+" with precedence

- The owner has the Rules Compendium enter the corpus as "Core+" like the ELH: book `RC`, tier
  `extension`, topic files `RC *.txt`. It adds no play content — its weight is ruling authority:
  **RC always takes precedence**, the most authoritative statement of any rule where rule texts are
  ambiguous or contend. `core['books']` carries each book's precedence rank (RC = 2; all others 1),
  and the RC's typed topic prose lives in `core['rulesDigest']['entriesById']`. The DM's
  adjudication and house material outrank every book at the table.
- First topic intake: `RC ABILITY SCORE LOSS.txt` — transcription checked against the printed page
  (the "long-term" reading confirmed; "comalike stupor" is the book's own wording). Full suite
  green.

## 2026-12-17 — House material and the psionics quarantine

- Owner attribution: the eleven files that typed no book are all the owner's own material —
  extensions of explicit rules or house tweaks for core rules. They now type as book `HOUSE`, tier
  `core`: a core-tier table runs them, an exact book list excludes them. Every canon file carries a
  book.
- Owner ruling: **psionics is quarantined entirely** — an optional, tacked-on system this project
  does not run. The one psionic feat (`improved-manifestation`) is no longer typed (no feat record,
  no sheet effect, no curated category). Printed feat tables keep every printed row; the quarantine
  is exactly the rows without typed feats (pinned in `test_epic_feats.py`).

## 2026-12-16 — Source taxonomy: what constitutes core

- The owner's scope decision, typed and enforced: **PHB, DMG, and MM are the core rules** (tier
  `core`); the **Epic Level Handbook is a level extension of core** that changes no core rules, and
  Savage Species is the matching character-type extension (tier `extension`); **Unearthed
  Arcana-derived material** (TRAITS, FLAWS, REPUTATION) is `variant` — opt-in rule changes; and
  **psionics is out of scope entirely**.
- Every canon file carries `book` and `tier` in `sources`; the generator fails closed on drift (a
  new canon file without an attribution refuses to compile). Eleven files type no book yet — the
  transcription does not settle their origin — and a book- or tier-limited table refuses them until
  the owner attributes them (list in pending-rules).
- Campaign setup gains `allowedBooks`/`allowedTiers` allowlists that compose with the file list;
  `check_allowed` and `check_content_allowed` enforce all three.
- One ELH epic-psionics feat (`improved-manifestation`) is tagged `rulesScope: 'psionic'`; its
  disposition awaits the owner's word. 9 new tests; full suite green.

## 2026-12-16 — Content provenance: the campaign content log

- Because the DM can disinclude content (the campaign setup's source allowlists), content now logs
  where it came from as it enters play. `tools/content_provenance.py` resolves any item, feat,
  spell, monster, race, or class to its printed provenance (file and line where the record carries
  one; the bare `file` on spells/classes; the string `source` on races) — campaign-authored
  definitions resolve with origin `campaign`.
- The DM-side `ledger['contentLog']` records one entry per event, and the ordinary entry points log
  themselves: `grant_item` (grants), `apply_players_to_ledger` (imported races/classes, deduped),
  `record_encounter_prep` (each monster — the prep roster carries provenance resolved at prep time),
  `define_custom_spell` (definitions). `record_content` logs anything else; `logged_subjects` is the
  audit read.
- `campaign_setup.check_content_allowed` cross-checks content against the source allowlist:
  campaign-authored content passes; canon content from a disallowed source — or with no resolvable
  provenance — is a violation.
- Campaign save schema 3 with the registered 2→3 migration (the content log). 12 new tests; full
  suite green.

## 2026-12-16 — Game saves and player-to-player interaction

- **DM campaign file** (`campaign_save.py`): `save_campaign_file`/`load_campaign_file` at the file
  boundary, indented key-stable JSON for hand editing, schema bumped to 2 with the registered 1→2
  migration (the DM-prep records) in `CAMPAIGN_MIGRATIONS`; caller migration steps compose over the
  registered ones. The composed ledger — prep, custom definitions, campaign setup, named NPCs,
  rulings, clock, custody — is the DM game save.
- **Player files** (`tools/player_save.py`): the portable player half per the integration guide's
  save-format note — build (race, ability scores, ordered level choices, rule variants, languages),
  actors (character + animal companion, familiar, mount, beast of burden with master links and
  mutable state), and the inventory custody slice (containers, equipment, purses, mount links;
  vehicles are items with `vehicleAssignments`). Fail-closed validation against the core;
  `save_players_json`/`load_players_json` round-trip the editable envelope;
  `apply_players_to_ledger` imports authored players without overwriting play.
- **Player-to-player interaction** (`tools/player_interactions.py`): `aid_another` types the printed
  combat rule (SPECIAL ATTACKS.txt — attack vs AC 10, +2 attack or +2 AC vs that opponent, window to
  the helper's next turn, similar bonuses stack); `aid_skill_check` records skill assists with the
  DM-set bonus (the corpus states none — source question logged); `cast_on_ally` resolves buffs on
  the recipient's sheet; `swap_items` exchanges ownership in one custody transition. The DM-screen
  policy governs all of it: player-rolled actions resolve directly, receipts stay DM-vetoable.
- 18 new tests (campaign save migration/file, player save, player interactions); full suite green.

## 2026-12-16 — DM prep foundations: setup, named NPCs, custom definitions, encounter prep

- Two owner rulings recorded (pending-rules, README): the project is **TotM-only** — no grid or map
  geometry will be modeled — and every roll or effect the player did not explicitly roll is **pushed
  to the DM before any result reaches a player**, so the DM can fudge behind the digital DM screen.
  The combat-engine boundary task is now bounded by these.
- **Campaign setup** (`tools/campaign_setup.py`): the session-zero profile — allowed canon sources,
  playable races/classes, rules variants, the pantheon (campaign deities and alignments), and the
  starting location/environment — with fail-closed allowlists (`check_allowed`/`assert_allowed`).
  Stored DM-side via `set_campaign_setup`.
- **Named NPC ledger** (`campaign_ledger.add_named_npc`/`update_named_npc`): the DM's roster of
  campaign characters with canon race/class/alignment references validated, CR as the DM states it
  (number or printed label), role/attitude/location/status/notes. DM-side only.
- **Custom definitions** (`tools/custom_definitions.py`): DM-authored items (text properties,
  resolving through `effective_item_core` like catalogue items), spells (definition records for
  table adjudication), and effects (DM-confirmed numeric adjustments per actor plus adjudicated
  text). `custom:` keys cannot shadow canon; nothing enters the shared catalogue.
- **Encounter prep** (`tools/encounter_prep.py`): printed-table encounter plans from a monster
  roster — Table 3-1 encounter levels, Table 3-2 difficulty, the six-step XP preview — with explicit
  `adHoc` flags for every roster the printed tables do not support. `record_encounter_prep` stores
  plans DM-side; prep makes no rolls.
- Ledgers refreshed: pending-rules.md stale entries corrected (EL/XP tables and epic magic items are
  delivered), hirelings explicitly parked per the owner, SS derivations deferred with the automation
  note, and candidate supplementary intakes listed under the standing scope rule. 27 new tests; full
  suite green.

## 2026-12-16 — Epic rules: full ingestion audit and the cohort table typed

- Audited every EPIC `*.txt` ingestion end to end: all 18 canon files map to typed homes (154 epic
  feats + the 154-row epic feat table; 46 epic spells; 24 epic seeds; 11 core-class epic
  progressions; 11 epic prestige progressions with joined bonus feat lists; epic skills, monsters,
  encounters, experience awards, save/attack bonuses, and the full epic magic item catalog).
- Typed the one remaining raw table: `feats.epicUpdate.exampleSpecialEpicCohorts` (Example Special
  Epic Cohorts, 16 rows) now sits beside Epic Leadership as a structured table; the feat description
  keeps its prose only. Pinned in `test_epic_handbook_update`.
- Corrected the stale EPIC-MAGIC-ITEMS-AUDIT slice-plan state column (slices 2–7 all typed; the plan
  still said `pending`) and recorded the cohort-table typing in EPIC-HANDBOOK-UPDATE-AUDIT. Gates:
  3,048 tests, canon format, docs format all green.

## 2026-12-16 — Savage Species baseline derives the nine canon-gap race stat blocks

Asked to turn the transcribed Savage Species chapter 2 rules (MONSTER CHARACTERS.txt) into a script,
run it on the monsters with "... as characters" prose, and implement the baseline wherever canon
holds no stats - exceptions left for adjudication. `tools/ss_character_rules.py` types the framework
(subtract-10-or-11 ability rule with the below-6 floor, Table 2-1 skill points, 1 + floor(HD/3)
feats, Table 2-4 keep/lose/change) and derives character stat blocks from the bestiary stat blocks.
`_race_option`'s prose-only path now fills the nine canon-gap races (kuo-toa, locathah, sahuagin,
xill, cloud/fire/frost/storm giant, merfolk) from that derivation - racial Hit Dice, skill points,
feats, natural armor, ability modifiers, ECL - each flagged `racialTraitsDerivedFromSavageSpecies`;
explicit printed examples are never overwritten. The rules ship in the core as
`companions.savageSpeciesCharacterRules` with the canon file normalized to house style. Validation
against the printed sibling blocks reproduces them exactly (hill giant, troll, troglodyte, bugbear,
...); divergent printed examples (kobold, goblin, orc, ...) stay printed, per the exceptions ruling.
3,046 tests green (PR #105).

## 2026-12-16 — template derivation engine-first; character sections typed as races

Asked for the templates revision: derive the fiendish/celestial/zombie versions at will for the
character and encounter engines instead of hardcoding them, type all eleven "Creating a ..."
templates, and type the "X characters" sections as player races. `tools/creature_templates.py` grew
the missing rules — ghost (MONSTER MANUAL G.txt:221), lich (JKL.txt:296), vampire (TUVWXYZ.txt:597),
lycanthrope (JKL.txt:809) with the natural/afflicted level adjustment split, hybrid attacks by size,
and animal-form ability modifiers — for eleven mechanical appliers total (half-dragon and
lycanthrope stay fail-closed on `dragonVariety` and `base_animal` + `variant`). The baked
`companions.templatedCreaturesById` set is gone: `templateDerivationCatalog()` now ships
`companions.templateDerivationById` with typed rule fields, `ruleSource` citations, the five
template-based "as characters" sets as `asCharacters` blocks, and JSON-safe fractions. Stacked
derivations reproduce the CR-ranked list exactly (ghost + fighter 5 = 7, lich + wizard 11 = 13,
vampire + fighter 5 = 7 and Mnk 9/Shd 4 = 15, warrior 1/2 + wolf = 5/2).

The nine prose-only bestiary character sections — kuo-toa, locathah, sahuagin, xill,
cloud/fire/frost/storm giant, and merfolk (MONSTER MANUAL MN.txt) — join `progression.races` (45
total) with `racialTraitsAbsentFromTranscription` and stat-block fallbacks for level adjustment,
size, and speed; the dash-printed level adjustments (cloud giant, storm giant, xill) type as 0
behind `statBlockLevelAdjustmentIsDash`. A bulleted sibling keeps its prose-only twin out (GNOLL
CHARACTERS vs GNOLLS AS CHARACTERS); SLAADI and YUAN-TI CHARACTERS remain family prose. Held for
adjudication: the missing racial-trait bullets (also absent from `RACES.txt`) and the dash
level-adjustment reading (CANON-AUDIT.md's held-anomaly ledger). 3,046 tests green (PR #105).

## 2026-12-16 — templates implemented as a creature-generation layer

Asked whether the fiendish, celestial, and zombie templates were already in the corpus (they were —
`companions.dmTemplatesById` holds all eleven with rule text in `monsterFamiliesById.creating-a-*`,
and fiendish/celestial carry typed mechanics in `summonTemplatesById`), the applier was built on
top: `derive_creature` / `derive_creature_from_race` in `tools/creature_templates.py` generate
derived creature entries from monster/animal/vermin records or PC/NPC race records (the actor engine
gains `base_facts_from_race`). Seven templates fully mechanical (zombie, skeleton, fiendish,
celestial, half-dragon, half-celestial, half-fiend), stackable outputs, fail-closed gates, on-demand
CLI. `companions.templatedCreaturesById` closes four CR-ranked-list rows: fiendish dire rat (1/2),
celestial lion (4), zombie umber hulk (5), half-dragon celestial lammasu (11 — gold variety per the
golden protector's parentage). Also corrected the fiendish `resistanceBands` transcription
(5/10/15/20 → canon 5/5/10/10). 3,033 tests.

## 2026-12-16 — update-document follow-up rulings applied

The four chapter anomalies surfaced during the ELH update ingest are ruled and applied: the
Axiomatic Power `but they cannot be` garble and the Unholy Power `+3d6` spacing fixed; the Rapid
Healing ring's lost heading restored before its orphan trailer (entry reattached, its printed
description still lost to the transcription - absence pinned); and the Universal Elemental
Resistance, Minor rename/price rule kept **active-pending** per the owner, to be applied when the
entry arrives with the upcoming epic level monsters content.

## 2026-12-16 — Epic Level Handbook update document ingested

The uploaded ELH update document checked for errors first (12 findings ruled on inline), then
implemented end to end. `EPIC LEVEL HANDBOOK UPDATE.txt` normalized per the rulings (two monster
spellings corrected, two typos, a stray paren, a missing tab, unwraps, table normalization); ledger
in EPIC-HANDBOOK-UPDATE-AUDIT.md. The Epic Magic Items section applied to the chapter per the errata
precedent: Great Invulnerability's DR tiers rebuilt (10/magic, 15/magic, 5/epic, 10/epic), Chaotic
Power and Lawful Power renamed (anarchic/axiomatic power) with the four alignment lines, Unerring
Accuracy and Ironskin rewritten, the universal energy resistance and immunity renames with prices,
the rod and artifact DR changes, and the staffs and intelligent items rules notes. The Minor
resistance ring update is not-held (no such entry in the chapter).

Typed: 11 epic prestige-class progressions, the epic skills reassignments and Scry conversions, the
18-row feats revision table with 19 blocks (Improved Ki Strike cross-links the adjudicated
epic-weapon definition), the epic monster updates (cold/fire subtypes, Overcoming Damage Reduction,
Ruin Swarm), and the generic 3.0-to-3.5 skill and feat conversion tables. Four chapter anomalies
found en route are held and ledgered. 13 new pins (3,021 tests total).

## 2026-12-16 — epic magic items adjudication: held anomalies resolved, epic weapon defined

Owner rulings cleared the anomaly backlog in one pass: all eighteen held transcription garbles in
CREATING EPIC MAGIC ITEMS.txt fixed and pinned (punctuation and spacing typos; the four table ladder
repairs - 71-80 in the Celestial Battalion color table, 79-84 for Finaldeath, 14-18 in Table 4-18,
09-16 in Table 4-19; the step-4 parenthesis; the re-tabbed 98-100 row; the Epic Protection trailer's
20th; / (+8) / 1,620,000; and the ruled texts 'An epic scroll contains 1d8 spells' and 'or suffer
the effects of a nightmare spell'). The corpus gap closed too: epic weapons are any weapon with >+10
effective enhancement bonus, typed as `magicItemCreation.epicCrafting.epicWeapon` with its
adjudication provenance. The ledger marks every row resolved 2026-12-16. All 3,008 tests green.
Next: the Epic Level Handbook update document.

## 2026-12-15 — epic magic items intake, slice 7 of 7: artifacts typed

`inventory.artifactsById` extended with the chapter's fifteen artifacts (7 minor, 8 major), merged
into the existing DMG artifact home in its reference-only shape (tier, itemId, resolution);
apostrophe slugs follow the DMG style. Artifact trailers use the unpriced `Caster Level: ; Weight:`
form, and the Iron Gauntlet of Hextor carries no stat line at all - both as transcribed. Four pins
in tools/test_epic_magic_items.py (27 total across the intake). The seven-slice plan is complete:
CREATING EPIC MAGIC ITEMS.txt is typed end to end. Awaiting merge instructions for PR #103.

## 2026-12-15 — epic magic items intake, slice 6 of 7: intelligent items typed

`inventory.intelligentItemRules.epic` typed from the INTELLIGENT ITEMS section, extending the
existing intelligent-item home: Tables 4-26 through 4-35 (the 1d4 mental-ability assignment roll;
the capabilities roll with typed primary/extraordinary/awesome counts and the held
`Roll again, but add 1d6` instruction row; alignment; communication; 24 primary, 27 extraordinary,
and 21 awesome power rows; purpose and special-purpose powers; and the attribute-to-points Item Ego
table). The section's prose rules are anchored as sources. Four pins in
tools/test_epic_magic_items.py (23 total). Slice 7 (artifacts) pending.

## 2026-12-15 — epic magic items intake, slice 5 of 7: slot items typed

`inventory.epicMagicItems.slotItems` typed from the RINGS/RODS/SCROLLS/STAFFS/WONDROUS sections:
Tables 4-18 through 4-25, with 4-22 and 4-23 as ten-section series (10th- through 19th-level spell
sections; Metamagic (1) through (10)); and the named items with creation trailers (12 epic rings, 15
epic rods, 13 epic staffs, 15 epic wondrous items). Held transcription state pinned rather than
fixed: Table 4-18's d% gap 16-18, Table 4-19's overlapping `01-08`/`05-16` rows, and the Epic
Protection trailer's three garbles (`20th:` colon, `(+3)` where `(+8)` reads, `1,620.000` period) —
plus the Nightmares `or At the effects` garble ledgered. Four pins in tools/test_epic_magic_items.py
(19 total). Slices 6-7 pending.

## 2026-12-15 — epic magic items intake, slice 4 of 7: weapons typed

`inventory.epicMagicItems.weapon` typed from the WEAPONS section: Tables 4-9 through 4-17 with typed
value columns, the Table 4-14 nested ammunition sub-rows (Arrows, Bolts, Bullets under the
Ammunition parent), 15 epic weapon special abilities with trailers, and the 12 specific weapons with
their creation trailers. Held transcription state is preserved in the typed data itself: the Table
4-15 `98-100 Roll twice again 2` row lost its tab (flagged `heldTranscription`), and Table 4-17's
Finaldeath row prints the reversed range `79-64` (the ladder implies 79-84) — pinned as-is, not
fixed. Two more garbles ledgered (`Axe, ore double` at :357; `rol1 again` at :440). Six pins in
tools/test_epic_magic_items.py (15 total). Slices 5-7 pending.

## 2026-12-15 — epic magic items intake, slice 3 of 7: armor and shields typed

`inventory.epicMagicItems.armor` typed from the ARMOR section: Tables 4-2 through 4-8 each
range-complete over d% 1-100 with typed value columns (gp prices, +N modifiers) and the footnote
lines held; 11 epic armor/shield special abilities with name, verbatim description, and trailer
fields (tiered caster levels kept as printed); and the 6 specific armors and shields with their
creation trailers (Antimagic Armor through Warlord's Breastplate, Cost to Create included where
printed). Two more transcription anomalies held and ledgered (the `21st(20/+4)` missing space at
:207; the Celestial Battalion color table's `11-80` Red range garble at :256 — the Dragonskin
table's 71-80 row shows the intended range). Five pins in tools/test_epic_magic_items.py (9 total).
Slices 4-7 pending.

## 2026-12-15 — epic magic items intake, slice 2 of 7: random generation typed

The RANDOM EPIC MAGIC ITEMS procedure and tables are typed into
`inventory.epicMagicItems.randomGeneration`: Table 4-1 range-complete over d% 1-100 (armor and
shields through wondrous items, each row carrying its follow-up table reference), the no-epic-
potions/no-epic-wands rule (potions cap at 3rd-level spells, wands at 4th), and the three
special-quality d% tables (armor/shields/rings/rods/staffs/wondrous; ranged; melee), each
range-complete over 1-100. Two more transcription anomalies held in the ledger (step 4's unclosed
parenthesis; the `Armor, Shields. Rings` period). The Rods row's garbled `Table 4-1 9` reference is
**fixed to `Table 4-19`** per the user ruling ("it's Table 4-19 as is probably obvious"), with the
adjudication recorded in `EPIC-MAGIC-ITEMS-AUDIT.md`. Four pins in `test_epic_magic_items.py`.
Slices 3-7 pending.

## 2026-12-15 — epic magic items intake, slice 1 of 7: creation process typed

The uploaded ELH chapter `CREATING EPIC MAGIC ITEMS.txt` (1,547 lines) is intaken as canon verbatim
modulo normalization (CRLF → LF, `’` → `'` ×226, trailing whitespace ×11 — ledgered in
`EPIC-MAGIC-ITEMS-AUDIT.md`, which also carries the 7-slice plan and the held transcription
anomalies: "ids spells" at :789, "Table 4–1 9" at :45, the `712,000 gp, Only multiply` comma splice,
and two double spaces). Slice 1 types the creation process into
`inventory.magicItemCreation.epicCrafting`, every value anchored to the canon: minimum caster level
for 10th+-level spells = 11 + spell level (CL 21st at 10th, CL 28th at 17th); the prerequisite pair
rule (Craft Staff + Craft Epic Staff → `craft-staff` + `craft-epic-staff`, both in `feats.byId`);
the ×10 market-price multiplier on the beyond-limit characteristic's portion only (belt +6 = 36,000
gp; +8 Str = 640,000 gp; +8 Str & +6 Con = 712,000 gp with the Con portion doubled, not ×10); and
the XP formulas (÷100 + 10,000 XP for items, ÷25 + 1,000 XP for epic scrolls — ring of epic
protection +10 → 30,000 XP, quickened antimagic field scroll 5,250 gp → 1,210 XP). Four pins in
`test_magic_item_creation.py`. Slices 2–7 (random tables, armor, weapons, slot items, intelligent
items, artifacts) pending.

## 2026-12-15 — errata application: the 14 divergent items reach the errata'd state

Per the batch ruling ("apply all errata — everything ledgered in ERRATA-AUDIT.md"), the 5
not-applied + 9 partial items were applied to canon: the DR guideline paragraph and type bullets
land in `SPECIAL ABILITIES.txt` with the classification typed as `damageReduction.kind`
(`extraordinary`/`supernatural`; types the guideline does not address stay unclassified) and
recorded as `mechanics.rules.damage-reduction-type-classification`; `EPIC DRUID.txt` and
`EPIC RANGER.txt` carry the errata'd companion paragraphs and `progression.animalCompanionEpic` is
the typed ladder 18/3 (+2 HD, +2 natural armor, +1 Str/Dex, +1 trick); phasm and yuan-ti lose the
second Change Shape sentence; `MAGICAL WEAPONS.txt` loses the hardness first sentence and
`MAGICAL WEAPON TABLES.txt` gains the vorpal reroll clause; wild shape gains "(see the Monster
Manual)" and "regain **lost** hit points"; Animal Shapes gains "in the Monster Manual"; the planetar
gains Change Shape (Su) and loses polymorph; the girallon paragraph reads 2d4+9 (only
`MONSTER MANUAL G.txt:741` was wrong — `ANIMALS.txt:415` was already right); the beholder's bite is
+7 (2d4) and the gauth's +3 (1d6–1) per the "+5 to its bite attacks" rule (the beholder line was
`+2 (2d4)`, not `–2`); Changing Form's sentences 3–5 are deleted; and the mind flayer gains the
"Telepathy (Su): …within 100 ft. that has a language." paragraph. `ERRATA-AUDIT.md` §7 records the
per-item dispositions plus the two corrections to the audit's own claims (girallon, beholder). The
13 not-held items stay out of scope; the four transcription anomalies stay held. Verification:
generator builds clean, source/audit/tally green, the full suite (2,976 tests) passes with `kind`
pins updated across the monster tests and the wild-shape guards moved to the errata'd sentence, and
the docs gates are green.

## 2026-12-15 — errata audit: core sourcebook errata vs canon and dnd-core

The full v.3.5 core-book errata (PHB/DMG/MM) arrived in chat (`Errata.txt`, 69 entries) and was
audited item-by-item against the canon and the typed core. The audit is a ledger, not a change
batch: no canon text moved. Verdicts (`ERRATA-AUDIT.md`): 42 applied, 9 partial, 5 not-applied, 13
not-held. Highlights: the corpus already reflects most Monster Manual creature fixes (the Change
Shape family, the dinosaurs' replacement blocks, the gelatinous cube, zombie DR 5/slashing, the
Weapon Finesse bonus-feat table for its eight held creatures) and the magic-item corrections
(necklace prices, golem manuals, staff of life, arrow deflection, Table 8–1, the polymorph effect);
the divergence set is the planetar (still lists polymorph (self only), no Change Shape), the epic
ranger/druid companion text, the DR Ex/Su classification (absent from both layers), phasm and
yuan-ti Alternate Form second sentences, the beholder/gauth bite +5, the lycanthrope Changing Form
sentences, the mind flayer's Telepathy paragraph, and small deltas in Hardness, Vorpal, Wild Shape,
Animal Shapes, and the girallon's rend value. Dispositions (apply vs keep-canon) await the batch
ruling. `Errata.txt` transcription anomalies (planetar mislabeled, truncated zombie entry) are
ledgered in the audit, never silently fixed.

## 2026-12-15 — Monster/nonepic feats and Control Shape intake

The sixth intake batch: the Monster Skills and Feats chapter and the nonepic-feats section arrived
in chat — Control Shape (WIS) + nine monster feats + Table 1–37 (the nonepic feats table) + four
nonepic prose additions, overlapping eleven feats already in `FEATS.txt`. Per the batch rulings the
overlaps were adjudicated field-by-field: ten keep their canon text byte-for-byte and Improved
Counterspell adopts the pasted print (the one canon text change), with "partial action" adapted to
"standard action" ×2 in Improved Flyby Attack (`MONSTER-FEATS-AUDIT.md`).

- `FEATS.txt` grows 270→283 blocks: 9 monster-chapter feats join the `[MONSTER]` section at the end
  (Awesome Blow keeps its printed `[FIGHTER]` tag as `[MONSTER] [FIGHTER]`; Craft Construct keeps
  `[ITEM CREATION]`), 4 nonepic additions join the alphabetical `[GENERAL]` list,
  `Table: Nonepic Feats` (11 rows, `(M)` and `*` markers typed, 3-line legend) sits in the prologue,
  and Improved Counterspell adopts the pasted wording.
- `SKILLS.txt` gains the Control Shape (WIS) block (37 skills) with its Involuntary/Voluntary Change
  DC tables and the full-moon footnote; the record types into `skills.skills` generated from the
  block each build.
- Typing: `feats.nonepicFeatTable` (the lone `*` fighter footnote stamps
  greater-multiweapon-fighting's printed fighter-bonus permission) and
  `feats.spellLikeAbilityCasterLevels` (the shared Empower/Quicken caps, `—` typed as never) join
  `feats`; the prerequisite grammar gains fly speed, natural-attack counts, spell-like-ability
  caster-level minimums, and size floors; Multiweapon Fighting and Greater Multiweapon Fighting
  references resolve to typed feat clauses (Multidexterity/Speak Language/Sunder stay review). One
  effect row per new feat; all 283 feats carry automation.
- Pins: `tools/test_monster_feats.py` (intake counts, adjudication, placement, both tables, Control
  Shape, prerequisite typing, selection); `test_epic_feats` count 270→283 and the unresolved-name
  list drops to three; `test_feat_categories` accepts the three fighter-permission evidence surfaces
  (prose, table legend, printed heading tag).

## 2026-12-15 — Epic feats intake (ELH chapter 1)

The fifth epic intake batch: the epic feats chapter arrived in chat — Table 1–36 (feat name +
prerequisites) plus the prose description of every epic feat. Per the batch rulings the 13 feats
already in `EPIC FEATS.txt` keep their canon text byte-identical (ELH print recorded as provenance
with a full divergence ledger) and the 141 new feats adapt printed 3e vocabulary to the corpus's 3.5
vocabulary with every substitution ledgered (`EPIC-FEATS-AUDIT.md`).

- `EPIC FEATS.txt` rebuilt: 154 feat blocks (13 keeps byte-identical + 141 new), `Table: Epic Feats`
  (154 rows, printed type markers preserved), strict alphabetical order; per-block word-stream diff
  verbatim-modulo-ledger.
- `feats.byId` 129 → 270; `feats.epicFeatTable` types Table 1–36 (`typeTag` census 11/3/3/6);
  `magic.epicSpellFeatRules['epic-spellcasting']` = knowledge ranks ÷ 10 epic slots per day per
  track, cumulative across qualifying tracks.
- Prerequisite parsing replaced with a consuming grammar (`tools/feat_selection.py`): ~40 clause
  kinds, uppercase `OR` alternatives (`anyOf`), zero `manual` clauses; printed feat references
  without typed records (Speak Language, the multiweapon chain, Sunder) surface as `featReference`
  needs-review clauses; `evaluate_requirements` runs per alternative group.
- The 141 new feats carry typed effect rows (`tools/sheet_effects.py` epic section): flat bonuses as
  sheet modifiers, shaped prose as adjudicate claims restating the printed Benefit; the automation
  tail stays empty. Curated browse placement added for all 141 (`tools/feat_categories.py`).
- Gaps closed: 31 of 33 Epic Fighter bonus feat list entries and the missing Epic Spellcasting feat
  now type; epic class bonus feat lists (33/26/23) join 1:1.
- Verification: `tools/test_epic_feats.py` (14 pins: counts, keep-canon byte pins, table↔prose
  divergence pin (16), class list joins, track structure, reference policy, adaptation pins,
  Legendary Tracker mini-table); 2,956 tests green at close.

## 2026-12-13 — pulled-vehicle commerce and custody

- Enabled ordinary purchases and merchant sales for all 14 pulled vehicle catalogue entries.
- Vehicle purchases use generic world-held custody without requiring campaign-specific location IDs;
  sale transfers ownership without moving the vehicle into an impossible carrier inventory. Existing
  vehicle cargo remains attached.
- Added regression coverage for each vehicle's purchase, offer, completed sale, and required
  purchase location.

## 2026-12-03 — class sweeps, spell families, the item-system audit, gaps 1–4 and 6

Commits, oldest first: `77c0837`, `8efddc6`, `458a65c`, `9bff7a1`, `9849ba0`, `6234808`, `5678e32`,
`2d61751`, `4f9b9cc`, `8a42c91`, `2645714`, `99fc334`, `43a696c`, `cd7612b`, `3f810fe`, `12340f1`,
`9f470c0`, `fb849ca`, `f8c11fc`, `33a07b1`, `ce3409d`, `63a07aa`, `27fc7c4`.

- **Prestige and epic class ability sweeps against local prose** (`8efddc6`), then the spell-effect
  families that the sweeps surfaced: the expenditure-driven one-shot family — true strike and
  guidance — with the defensive-stance consumer (`458a65c`); hit points on the sheet and the
  Stunning Fist declared-per-day family (`9bff7a1`); natural-weapon sheet numbers and the magic fang
  family (`6234808`); dice-based ability damage and the curse family — ray of enfeeblement, touch of
  idiocy, bestow curse, poison, contagion (`5678e32`); condition-spell save wiring for cause fear,
  doom, blindness/deafness, and fear (`2d61751`); the spell-immunity selection family and the
  globe's level exclusion (`8a42c91`); the defensive-concealment family — blur, displacement,
  entropic shield, obscuring mist (`2645714`); shillelagh's effective-size damage remap (`99fc334`);
  align weapon and bless weapon as attacker-side alignment grants (`43a696c`); the polymorph and
  form stack — alter self, righteous might, iron body, Tenser's transformation (`cd7612b`).
- **The item-system audit pinned** (`4f9b9cc`, verdict `3f810fe` with the create-magical-item flow
  verified live): the whole-system verdict and the ordered gap list that drove the rest of this
  record.
- **Gap 1, the crafting-job engine**, and **gap 2, composed-loot sale** (`12340f1`): the single
  allowed job per creator, supplies debited at start, XP paid at start by the caller and recorded
  for audit, one work day per 1,000 gp with the daily prerequisite-slot confirmation, abandonment
  wasting materials and XP, and completion enchanting the base instance in place (itemId swap
  preserving instanceId, ownership, custody and state — no duplicate item). The design doc's
  end-to-end regression is pinned: craft, reject incompatible, equip, transfer, sell on the recorded
  market value. Fractional quotes refuse rather than round; the glow decision is captured at start,
  binding and weapon-only; upgrades remain out (no local source text for pricing the difference);
  double-weapon and ammunition selections stay blocked by the existing preview rules. `quote_sale`
  honors a recorded `marketPriceCp` as the sale basis for composed definitions (still refusing when
  neither a listed price nor a market value exists).
- **Gap 3, command-word / use-activated activation as generic methods** (`9f470c0`): generic
  command-word activation with per-family transcribed timing (rings standard/no-provoke; armor,
  shield, weapon standard/provoke; wondrous caller-confirmed from item prose — details vary),
  position checks per family, rage blocking per BARBARIAN.txt's typed `blockedActivationMethodIds`,
  idempotent attempt receipts, encounter action spend, and toggle/daily-use instance counters
  (mirroring rod usage). Use-activated items keep no activation transaction (the power rides
  equipment projection) with `use_activated_guard` refusing pack storage.
  `activationTimingByMethodId` gained anchored `command-word` and `use-activated` rows. Per-power
  world effects stay with typed consumers or the DM.
- **Gap 4, named arms/armor abilities and specific items** (`fb849ca`, `f8c11fc`): all 16 named
  arms/armor special abilities transcribed to typed `combatProfile` payloads with prose guards and
  construction-line prerequisite spells (armor: animated, arrow catching, arrow deflection, bashing,
  blinding, etherealness, glamered, reflecting, undead controlling, wild; weapons: brilliant energy,
  dancing, defending, ki focus, returning, spell storing). The two generic prose rows
  (fortification, spell resistance) stay reference-only tier selectors pointing at their already
  typed tiers via `tierVariantsById`. Creator requirements from prose are enforced
  (`requiredCreatorClassId` for ki focus's monk, `requiredCreatorCasterLevel` 12 for spell storing).
  Wired consumers: the defending weapon's turn-start enhancement transfer (instance state
  `defendingAcAllocation` moves attack/damage enhancement to an untyped AC bonus), and arrow
  catching's `deflectionVsRangedAc` in item defenses (silenced by the command-word toggle). The
  activation-based powers (blinding flashes, etherealness, glamered, reflecting, undead controlling,
  dancing, animated) run through the gap-3 command-word engine with their transcribed per-day limits
  as caller-confirmed facts; the remaining world effects (brilliant-energy AC interaction,
  autonomous dancing weapon, ki channeling, spell storing ledger, wild-shape armor preservation)
  stay visible payload shapes for typed consumers to pick up, per the vorpal precedent. All 54
  `specificItemsById` market rows carry prose-anchored `composition` records — base item, material,
  typed effects — with the row's listed market price kept as the canon value; where the composed
  quote disagrees the divergence is recorded (`named-item-price-divergence`), never reconciled.
  `register_specific_item` / `register_magic_item(specific_id=...)` validates the composition
  through the ordinary loot preview and registers a composed definition carrying `specificItemId`,
  the row price, and the unwired ability text. The nonmagical material pieces (adamantine, cold
  iron, silver, darkwood, mithral, dragonhide) compose with caller-attested base facts, and composed
  definitions honor an attested masterwork fact. Four single-ammunition rows (sleep arrow, slaying
  arrows, screaming bolt) stay unregistrable until a single-instance ammunition base is wired; the
  javelin of lightning registers manual-only with nothing auto-applied.
- **Gap 6, scrolls, staffs, delayed activation, checkout** (`33a07b1`):
  `tools/scroll_inscriptions.py` registers one physical scroll with independently spendable
  inscriptions (any scroll definition serves as the shell; each entry carries its scroll definition
  and scribe's caster level, and only the activated inscription's writing disappears). The
  activation checks are automated with supplied dice: a caster level check (DC = scroll CL + 1) only
  when the user's CL is lower, a natural 1 always failing it, a DC 5 Wisdom check on failure, and
  the seven transcribed mishap outcomes (caller-confirmed, the delayed-effect entry taking rolled
  hours); failure consumption stays a confirmed ruling. Use Magic Device activation uses the
  SKILLS.txt numbers — list emulation DC 20 + scroll caster level, effective ability score = result
  – 15 — and a natural 1 with failure locks that actor out of that item for 24 hours. Staffs work
  without a confirmed casting track: the UMD path (DC 20) uses the staff's own caster level floor,
  welcomes the wielder's own CL as a fact, and records an uncomputed save DC rather than conjuring
  inputs; a claimed-but-invalid list still fails closed. Long-activation uses
  (`tools/item_delayed.py`) reserve at begin and debit at completion on the campaign-clock deadline
  queue for downtime chunks (in-encounter long activation stays with the encounter's own
  adjudication). Item checkout (`tools/item_checkout.py`) is a separate transfer-plus-loan-record
  transaction with optional due deadlines, early-return deadline resolution, and an informational
  overdue listing that never enforces itself.
- **Gap 5 opens** (`ce3409d`, `63a07aa`, `27fc7c4`): the first wondrous slices (below) and the
  continuation survey notes.

## 2026-12-04 — wondrous items (gap 5), spell typing, the DM campaign ledger

Commits, oldest first: `02cd778` (and `fe2836c` docs), `bc6a761`, `5b0d085`, `cc3e422`, `d61d04f`,
`e26eb04`, `6698447`, `f426e29`, `0041e57`, `acffce5`, `e955c15`, `26e74a2`, `4228858`, `ec20bed`,
`9ed5a94`, `7b085f4`, `f876f7d`.

### Gap 5: wondrous items, slices one through seven

- **First slice** (`ce3409d`, pinned by `tools/test_wondrous_worn.py`): six items whose powers fit
  the existing typed vocabulary are `supported-workflow` with prose guards — stone of good luck (+1
  luck on saves, all skill checks, and ability checks, possessed not worn), cloak of the bat (Hide
  +5), robe of blending (Hide +10), goggles of minute seeing (Search +5, paired lenses), vest of
  escape (Open Lock +4, Escape Artist +6), and the helm of comprehend languages and read magic
  (Decipher Script +5). Each typed item carries `unwiredAbilityText` for its remaining powers
  (bat-hanging, disguise self at will, ceiling comprehension), which never auto-apply.
- **Second slice** (`63a07aa`, pinned by `tools/test_pearl_of_power.py` and
  `tools/test_amulet_of_mighty_fists.py`): all ten pearls of power — `recall_with_pearl` restores an
  expended slot whose preparation signature is intact exactly as the prose demands (an aid to
  spellcasters who prepare spells, the spell prepared again as if not cast), with per-pearl daily
  counters, the two-spell pearl's different-levels-6th-or-lower rule, and fail-closed slot checks
  (unexpended, outside-budget, negative-level-loss, and spontaneous slots all refuse). The five
  amulets of mighty fists ride the existing natural-weapon enhancement path: an all-attacks grant
  feeds `attach_sheet_numbers` (highest wins, never stacks with magic fang), and the unarmed-strike
  part of the prose rides fallback-weapon-scoped attack/damage modifiers with the magic bypass tag.
- **Third slice** (`cef2638`, pinned by `tools/test_wondrous_families.py`): gauntlets of ogre power
  (+2 Strength enhancement, one pair in the hands slot with paired-wear presentation — the +2 lives
  in the description, not a row-name tier), circlet of persuasion (+3 competence on every
  Charisma-based skill through one family grant with a `keyAbility` requires — the sheet resolver
  supplies each skill's key ability to the modifier matcher), lens of detection (+5 Search,
  possessed; the tracking-conditional Survival bonus is unwired text because no tracking context is
  typed), robe of eyes (+10 competence on Search and Spot from the follow-on paragraph; darkvision,
  see-invisible, flat-footed-Dex, no-flanking, gaze-averting and light-blinded powers are unwired
  text), mantle of faith (damage reduction 5/evil as a worn damage-reduction grant riding the same
  row projection as spell-granted DR), and the pale green ioun stone (+1 competence on attack rolls,
  saves, skill checks, and ability checks — four family grants gated on the confirmed orbit; the
  attack-roll grant rides manufactured attack lines, and natural-weapon attack totals consuming
  attack-roll modifiers remains a documented engine boundary). The handy haversack records its three
  compartment capacities and its contents-don't-count rule in a `containerProfile` but stays
  reference-only like the bags of holding (container weight aggregation is separate work).
- **Fourth slice** (`858476e`): goggles of night introduce a senses grant — darkvision 60 ft as a
  worn face-slot grant the sheet resolver folds into the highest darkvision rating (a dwarf's
  natural 60 ft is never lowered, and removing the goggles removes the sense), with the paired-lens
  presentation — and restorative ointment is typed as a multi-application salve (`use_salve` in
  `tools/magic_item_use.py`): five stated applications, the three prose modes (neutralize poison
  placed-or-swallowed, remove disease applied, cure 1d8+5 as cure light wounds), apply-or-swallow
  delivery, per-application receipts carrying the spell equivalent and cure amount for caller-side
  resolution exactly like potion healing.
- **Fifth slice** (`df5595f`, pinned by `tools/test_necklace_of_fireballs.py`): all seven necklaces
  of fireballs are `supported-workflow` — bead strengths and counts parsed from the
  traditional-combinations table into a `beadProfile` (each bead detonates as a fireball at Reflex
  DC 14, half on a successful save, up to 70 feet, damage caller-side like every untyped damage
  spell), with `hurl_bead` spending one bead per confirmed throw and `detonate_remaining_beads`
  recording the failed-save hazard (the necklace saves at +7; on failure every remaining sphere
  detonates simultaneously — the caller rolls both saves and confirms the failure).
- **Sixth slice** (`be3ccb7`, pinned by `tools/test_wondrous_uses.py`): the chime of opening is
  `supported-workflow` — ten stated uses per brand-new chime, `strike_chime` spending one sounding
  per confirmed use with the transcribed per-sounding facts in the receipt (one locking form per
  sounding, effect lands in 1 round, target must be visible, silence negates, dispels hold portal
  and arcane-lock-below-15th, opening caller-adjudicated). The robe of useful items carries a
  `patchProfile`: the twelve standard patches (two each of dagger, bullseye lantern, pole, hempen
  rope, and sack — exact catalog items — plus the robe's special 2-by-4-foot steel mirror, which has
  no catalog match and stays caller-adjudicated); `detach_patch` removes one patch per use and
  spawns the real item into the wearer's inventory, refusing caller-adjudicated patches and
  out-of-range indexes. The efficient quiver records its three count-limited compartments (sixty
  arrow-shaped, eighteen javelin-shaped, six bow-shaped objects) and its contents-don't-count rule
  in a `containerProfile` while staying reference-only with the other containers.
- **The pearl of the sirines correction** (`bc6a761`): typed per its prose reading — the pearl
  enables its possessor to breathe in water as if she were in clean, fresh air (a continuous
  spell-like power comparable to water breathing, recorded as `spellLikeComparableTo`), gives an
  explicit swim speed of 60 feet (an `adaptation` grant the sheet folds into the speed block like a
  natural swim speed, earning the same +8 racial Swim bonus and staying exempt from land-only armor
  reductions), and grants an exception to all checks related to swimming or being submerged for any
  spell or other action (the "without hindrance" clause, surfaced as `underwaterChecksExempt`
  alongside `waterBreathing` on the senses record). The clasp-in-hand or held-to-breast employment
  condition is recorded on the item; the grant applies while the pearl is carried on the person.
- **Seventh slice** (`5b0d085`, pinned by `tools/test_wondrous_timed_powers.py`): the remaining
  spell-equivalence entries follow the pearl's reading — an item whose prose compares itself to a
  spell is typed from the compared spell's catalog effects, with the prose additions and exceptions
  transcribed as facts. Boots of speed ("affected as if a haste spell had been cast on it, for up to
  10 rounds per day, not necessarily consecutive") and boots, winged ("as if affected by a fly
  spell... three times per day for up to 5 minutes per flight", concentration-free) are
  `supported-workflow` through a generic timed-power transaction (`use_wondrous_timed_power`, pinned
  applying the full typed haste and fly effect sets): it validates wear, the transcribed or
  caller-confirmed activation action, rage blocking, and the daily budget — a pooled round budget
  for boots of speed, per-use-capped daily flights for winged boots — and `active_wondrous_effects`
  feeds the compared spell's typed effects into the sheet until expiry. Cloak of the manta ray ("as
  the polymorph spell, except that it allows only manta ray form") gains the polymorph-exception
  grant plus +3 natural armor and the water adaptation facts (tail-spine attack recorded as
  `unwiredAbilityText`; salt-water immersion activates). Mantle of spell resistance (SR 21) and
  scarab of protection (SR 20 plus a twelve-absorption `scarabProfile`, interception
  caller-adjudicated) ride the spell-resistance grant vocabulary. Circlets of blasting minor/major
  record their searing-light `blastProfile` (3d8, and 5d8 maximized to 40) with caller-adjudicated
  damage. Boots of the winterlands type its snow/ice/warmth adaptations (ice crossing
  horizontal-only) and the necklace of adaptation its fresh-air shell (vapor/gas immunity, water and
  vacuum breathing). Reference-only wondrous items: 181 at the audit → 171.

### The untyped-entries adjudication list and the compared-spell backlog

- **`UNTYPED-ENTRIES.md`** (`02cd778`, pinned by `tools/test_untyped_entries.py`): a generated
  caller adjudication list of all 254 reference-only definitions across wondrous items, rings, rods,
  and specific cursed items, each with its canon text for adjudication, family-grouped with recorded
  stay notes; `tools/untyped_entries.py --check` pins it current.
- **Eleven more spells typed** (`cc3e422`, `d61d04f`; untyped spell count 505 → 494, pinned by
  `tools/test_spell_effect_families.py`): spider climb (`climb-movement`, climb speed 20 earning the
  +8 racial Climb bonus), levitate (`levitation`, vertical-only with the instability penalty), true
  seeing (`senses`, trueSeeingFt 120) and see invisibility (`seeInvisible`), water breathing and
  endure elements (the pearl's `adaptation` fold), and five caller-adjudicated outcome-fact records
  — nondetection (`divination-defense`, DC 11 + ward caster level, or 15 + own for self/possessed
  items), dimensional anchor (`blocks-extradimensional-travel`, ranged touch, no save, the
  transcribed barred list), scrying (`scrying-sensor` with the knowledge/connection save-modifier
  tables and counter-tasks), grease (`slippery-surface`, surface and item modes), and teleport
  (`teleport-travel` carrying the transcribed d% arrival table with the false-destination 1d20+80
  roll and mishap rules) — all `applicationMode: adjudicate`, never sheet numbers. `effect_policy`
  gained `senses`, `adaptation`, `climb-movement`, and `levitation` as recipient-sheet operations;
  everything unlisted still fails closed.

### The DM campaign ledger

Commits `f426e29` through `9ed5a94` (pinned by `tools/test_campaign_ledger.py`):

- **The ledger itself** (`f426e29`): party roster, item custody, DM grants with concealed identities
  (cursed items conceal by default per the SPECIFIC CURSED ITEMS.txt introduction), identification
  per the corpus convention (identify reveals non-cursed items outright — no failure chance stated,
  so a DM confirmation, not an invented roll — and rolls the 1%-per-caster-level chance on cursed
  items with the attempt recorded failed or not; analyze dweomer reveals with the confirmed save
  outcome), record-only XP awards, a campaign day that never moves backwards, and an append-only
  rulings log with one monotonic entry counter. `player_campaign_view` is the player boundary.
- **Per-observer reveals** (`0041e57`): `lootPresentation` carries `revealedTo`; `reveal_loot` takes
  cumulative observers (a public reveal supersedes); `identify_item` takes `observer_id` — the
  corpus reveals a spell's properties to its caster — and `share_identification` widens the observer
  set or makes it public, logged DM-side.
- **The economy** (`acffce5`): `purchase_for` funds from the shared purse and grants each catalogue
  unit to the buyer's carried custody; `sell_to` credits the standard merchant offer and transfers
  to the merchant; `adjust_purses` records treasure awards and expenses with a required reason.
  Refusals match the standalone flows (no listed sale basis, insufficient funds).
- **The campaign clock** (`e955c15`, `26e74a2`, `4228858`): the ledger owns the clock as the single
  time authority. The passage of time is a recorded DM grant (`grant_time` with a required reason)
  that never overrules a rule-owned duration: explicit activities quote their own length, a grant
  covering less leaves the activity unfinished (interrupted activities resolve through their own
  rules — abandonment, the activation interrupt), and queued item-activation deadlines stop the
  grant. `set_campaign_day` moves by fiat with a reason. Combat resolves on the same clock:
  `open_encounter` / `advance_encounter_turn` / `close_encounter` (each round boundary is six
  seconds of it), and the fiat wrappers refuse while an encounter is active. An earlier mechanical
  wrapper (`advance_campaign_days`) was replaced outright by the grant model after direction.
- **The clock is outside any player** (`9ed5a94`): `player_campaign_view` is pinned to an exact
  allowlist (derived day, party, own inventory rows, own XP), and every clock-moving operation runs
  on the ledger, refusing a player view fail-closed — the seam a future multi-user deployment needs.
- **Documentation refreshes** (`fe2836c`, `ec20bed`, `7b085f4`, `f876f7d`): the integration guide's
  timed-power and ledger sections, the README's current-state-and-direction rewrite (stale claims
  removed: the DM layer exists; crafting jobs do spend supplies and XP), the stay-reason corrections
  after the compared spells landed, and the two new pending-rules decisions (encounter-membership
  mechanics; the summoning week-window convention).

## 2026-12-03, earlier — the canon-audit refresh that opened the branch

Commit `77c0837` (PR #19's original scope): the decisions queue with sharpened candidates, the
ownership review (correction-table/drift-guard pattern, corpus-read bonus spells via
`bonus_spell_ladder`, prestige admission, languages, the rage/bardic profiles), the dated base-class
sweep subsection preserving the recorded-not-fixed evidence (monk slow fall, empty body, timeless
body, tongue of the sun and moon; the cleric inflict-side follow-up), and the ordered next-audit
candidates.

## 2026-12-04, later — consolidation: the session scenario and the docs-drift guard

Commit `fb1473f`. With the branch's feature work merged (PR #19), the direction turned to proving
everything already built composes, before any new canon: no new rules, no new content — only
verification of the present.

- **The session scenario** (`tools/test_session_scenario.py`): one recorded session through every
  subsystem on the ledger's own clock — the morning watch granted, the cursed net granted under an
  honest name and identified (identify at 1% per caster level; the broom needing no roll), the
  knowledge shared with the ally, the multi-inscription scroll's delayed augury completing only when
  the full quoted minute had been granted, the ambush resolved on the campaign clock with the bless
  inscription riding the round-1 standard action and the round boundary at six seconds, the economy
  (treasure adjustment, purchase, sale at the standard merchant offer), eight granted forge days
  carrying the crafting job to completion in place (the purchased longsword enchanted, instance
  identity preserved), the boots of speed's timed power on the next fight, and the allowlist
  boundary holding at the end — with one monotonic entry counter across every record kind. It
  invents nothing: every fixture is one already pinned by its own slice test. What it pins is the
  composition contract: caller-held item, crafting, and encounter states are written back into the
  authoritative ledger, and the crafting clock, the activation deadlines, and the encounter rounds
  are the same clock the grants move.
- **Boundary hardening found by the scenario**: `record_ruling` crashed with a `KeyError` on a
  player view instead of the designed fail-closed refusal. The rulings log lives DM-side with the
  clock, so it now runs through the same guard — pinned as the fifth refusing operation in
  `test_the_clock_is_outside_any_player`, with the guard's docstring broadened to DM-side records.
- **The docs-drift guard** (`tools/audit_docs.py`, pinned by `tools/test_audit_docs.py`): every
  backticked helper call in the living docs (README, integration guide, and the design docs) must be
  a defined function or method, every referenced module and test file must exist, and every relative
  document link must resolve — 32 call references, 77 file references, 35 links, zero findings. The
  test also proves drift is actually detected on a synthetic repository, so the clean bill is never
  vacuous; the README's verify list includes the audit.
- **Documentation refresh, same slice**: the stale verdicts went declarative — the item-system
  verdict (up front and in §6) and the canon-audit's item-system summary now state that the
  crafting-job engine landed honoring its parameters (the "deliberately unbuilt" framing is gone
  everywhere), the prerequisite-asymmetry note reads in the present tense, the ledger coverage
  bullet and the README's current state carry the session-scenario composition pin, and both
  verification lists include `audit_docs.py`.

## Canon intake reverted (2026-12-04)

- The same-day canon intake of the five supplied source pages (the DM screen, traps, treasure, and
  wilderness/environment files, with their adjudication log and pointers) was rolled back at the
  DM's direction; only the section above remains of that day's work. The removed transcription stays
  recoverable from the merge history of pull request #20.

## Stated container limits, mount-only saddlebags, and vehicles as containers (2026-12-04)

- **The rulings, decided by the DM and recorded in canon** (STARTING EQUIPMENT.txt, campaign-rule
  paragraphs with the date): fixed content limits for the six unstated containers (backpack 60 lb,
  belt pouch 10 lb, sack 30 lb, basket 50 lb, barrel 400 lb, chest 100 lb, contents by weight,
  nested containers counting with their own weight); saddlebags hold up to the mount's light load
  (ARMOR.txt) and only on a mount recorded in the ledger; container wear slots separate from body
  slots (backpack "back", belt pouch "belt", saddlebags "saddle"; barrel, basket, chest hand grip
  only); and pulled vehicles are custody containers at world locations whose contents are the cargo
  the pull evaluation counts, with no payload limit of their own.
- **Enforcement:** `item_custody.py` refuses placements exceeding a stated limit, refuses unknown
  weights, resolves the saddlebags' capacity from the recorded mount creature, rejects vehicle
  placements off world locations, and exposes `vehicle_cargo_weight_lb` for the pull evaluation.
  `equipment_slots.py` gains the container wear slots; `organize_core.py` parses the extended
  container table (capacity and wear-slot columns, plus the fourteen vehicle definitions) into
  `custodyRules`.
- **Tests:** the custody suite gains stated-limit, saddlebags, wear-slot, and vehicle-container
  coverage (including the chest-on-a-wagon / wagon-never-in-a-chest pairing and a pull evaluation
  over ledger cargo). The older nested-load fixture, which loaded a backpack into humanoid-carried
  saddlebags, now carries it in a chest — the saddlebags ruling changed what that fixture may do.

## Class weapon proficiencies read the prose qualifiers (2026-12-04)

- The first-level generation test surfaced the contract edge: the sheet's `weapon_proficiencies`
  input took catalogue item IDs while callers naturally passed class categories, and the
  pre-existing `class_weapon_proficiencies` helper discarded the generated `specific` weapon names
  entirely (they are prose names like 'heavy crossbow', never catalogue keys), so monk, wizard,
  assassin, and shadowdancer weapon proficiency was silently unapplied.
- `class_weapon_proficiencies` now resolves the recorded classes faithfully: categories expand to
  every weapon of the category, and the record's own `raw` text re-supplies the parenthetical
  qualifiers the generation dropped — 'crossbow (light or heavy)' grants both simple crossbows but
  no exotic variant, 'dagger (any type)' widens to the punching dagger, 'shortbow (normal and
  composite)' adds the composite shortbow, and a bare family name matching no single catalogue item
  ('mace') adopts the SRD variant reading (both maces). `derive_sheet` auto-derives the grant (plus
  racial familiarity) like armor proficiency; caller IDs merge for special cases.
- Logged for the DM in pending-rules.md: the two readings the prose leaves implicit (bare 'mace' =
  both maces; bare 'dagger' = not the punching dagger), confirmed by the DM the same day.

## Spell and feat families audit (2026-12-04)

- All 101 typed spell effects and 36 typed feat effects were verified against their own prose in the
  local sources (see the dated subsection in CANON-AUDIT.md). Corrections: crushing despair's
  penalty is now untyped (the prose names no bonus type; good hope alone states morale); the eight
  protection and magic-circle spells gained a typed adjudicate row for the barrier's second and
  third effects (possession/mental-control block, opposed-alignment summoned-creature contact
  block); light states its radius and darkness-countering facts; the magic fang family records the
  unarmed-strike nonlethal note; Stunning Fist records its once-per-round cap, surfaced through
  `stunning_fist_profile`.
- A drift-guard test pins the corrected rows, the resist-energy ladder resolution (10 at 1st, 20 at
  7th, 30 at 11th — a suspected defect proved to be an audit-pass arithmetic slip, caught by the
  pin), and the Combat Reflexes flat-footed reading is logged in pending-rules.md for DM
  confirmation. 945 tests OK.

## Racial trait sweep (2026-12-04)

- All 163 traits across the 15 race records were verified against their RACES.txt prose: trait
  mechanics versus their own text, plus a full re-derivation of the `own`/`effective` aggregates
  with the drow/elf inheritance split checked separately (see the dated subsection in
  CANON-AUDIT.md). Corrections: the elf's composite-bow variants entered the typed proficiency list;
  the drow and gnome spell-like casting rules materialized into the aggregates; the goblin
  Small-size attack bonus regained its size-modifier flag.
- Racial weapon proficiency is now wired: `class_weapon_proficiencies` resolves the race records'
  typed lists (elf bonus feats with composite variants, minotaur's greataxe and all simple weapons,
  drow's replacement of the elf list) beside weapon familiarity; drift-guard tests pin the grants
  and the reference-only families (immunities, racial energy resistance and spell resistance,
  ability floors) are recorded as such. 946 tests OK.

## Item timing and discovery audit (2026-12-04)

- Every magic-item activation-timing policy was verified against its prose (wands/staffs
  spell-trigger, potions/oils consumable, rings and wondrous command-word, use-activated) beside the
  identification chain (identify's cursed-only 1%/level reveal, analyze dweomer, non-cursed Identify
  reveal) and `mechanics.timing` against TIMING.txt — the unit table, clocks, campaign advance,
  casting-injury Concentration DC, and the spell-recovery profiles all match. See the dated
  subsection in CANON-AUDIT.md.
- Fail-closed corrections: command-word armor/shield/weapon provocation is now an unconfirmed ruling
  (`None` + `provokesRequiresRuling`) because the prose states only "(a standard action)";
  spell-completion items take the activated spell's typed casting time
  (`actionFrom: 'spell-casting-time'`) instead of a hardcoded standard action, with both surfacing
  `confirm-provocation-from-the-item-prose` until the caller confirms via the new `caller_provokes`
  parameter threaded through `single_use_plan`, `scroll_entry_plan`, `use_scroll_inscription`,
  `begin_delayed_use`, and `campaign_ledger.begin_delayed_activation`. Wands/staffs keep their
  grounded no-provoke spell-trigger policy unchanged.
- TIMING.txt:5's "a standard action can be exchanged for a move action" entered `regularTurn` as
  `standardExchangesForMove` with prose anchors on the turn records. The missing Table: Actions in
  Combat (spell-casting provocation) is logged as an open question in pending-rules.md. Drift guards
  pin the fail-closed plans, the confirmed variants, and the turn contract. 949 tests OK.

## Whole-core structural audit (2026-12-04)

- A full artifact-level audit of dnd-core.json: all 13,771 typed id references swept (one dangling
  family found), all 19,799 rule-tooltip pointers resolve, all 93 canon TXT files cited (no orphans,
  no dangling names), every top-level section consumed, and a provenance census of every ≥5-record
  registry (5,008 of 5,570 records self-anchored, the rest parent/table-covered). See the dated
  subsection in CANON-AUDIT.md.
- Fixed: the paladin/blackguard detect-evil/detect-good SLA targets (and their referenceIndexes
  mirrors) pointed at a composite spell id that exists in no record — a carried-over leftover from
  the pre-generator JSON; corrected to the prose-named spells with a `danglingAbilitySpellTargets`
  audit_core guard so class-ability spell targets can never dangle silently again.
- Closed the last provenance gap: every domain now stamps its DOMAINS.txt heading line and
  source_audit re-derives each granted power from its own block (39 compared). 950 tests OK.

## Source re-derivation sweep (2026-12-04)

- The five record families with no per-run re-derivation were swept with independent TXT re-parsers,
  all faithful with zero corrections: class progression ladders (42 classes, 575 rows:
  BAB/attacks/saves/special, epic bonuses, hit dice, skill points), diseases and poisons (44
  records: DCs, incubation, damage, delivery, prices, notes, descriptions), spell list membership
  (611 spells: Class Spell Level tags, listId/level pairs, domain levels), skill headings (36
  skills: key ability, trained-only, armor-check flags), and shared rules (51 anchors plus the
  23-row bonus-spell table). See the dated subsection in CANON-AUDIT.md.
- The re-derivation checks now live on as drift guards in `tools/test_source_rederivation.py` —
  parser regressions, canon edits, and carried-over data drift surface on every run. 956 tests OK.

## Untyped spell and feat typing batch (2026-12-04)

- Twenty save-or-condition spells typed through the condition-delivery pattern (101 → 121 typed
  spells), every row fail-closed to adjudication with prose-exact gates: creature types, senses,
  Intelligence bands, Hit-Die ceilings and pools, already-affected refusals, and canon-unit
  durations including greater shout's multi-row stun + halved deafness. Resolver extensions:
  multi-row application, the fail-closed target gates, per-row duration rolls, flat-minute and
  no-expiry outcome durations. See the dated subsection in CANON-AUDIT.md.
- Six context-gated feats typed (36 → 42): combat-casting, endurance, run, augment-summoning,
  blind-fight, and diehard — the last wired into `resolve_damage(diehard=True)` for automatic
  stabilization between –1 and –9 (massive-damage death still wins; the act-as-disabled choice stays
  the caller's flag). The remaining 85 untyped feats are triaged and recorded: 30 already wired
  through other records, ~50 combat-option feats reference-only by design, eschew-materials and
  spell-mastery noted as the next wiring candidates.
- 977 tests OK.

## Second typing batch: holds, bands, and the great auras (2026-12-04)

- Fourteen more spells typed (121 → 135): the hold family with the prose's per-round escape save
  (`attempt_condition_escape` answers it from the instance's stored DC), color-spray's Hit-Dice
  bands as ordered stages over cumulative windows (living-only unconscious), the power words banding
  on current hit points (kill as a death-effect row), the four great auras (blanket bonuses,
  qualified SR 25, mental-control block, alignment strike retaliation), shield-other's half-damage
  split, and heroes' feast (morale, temp HP with a new `casterLevelSteps` pool qualifier,
  immunities, cures entry). See the dated subsection in CANON-AUDIT.md.
- Resolver extensions: Hit-Dice and hit-point band selection, staged cumulative windows, minutes
  dice, living-only stage conditions, and the escape-save resolver. 996 tests OK.

## Third typing batch: sanctified ground and the prismatic family (2026-12-04)

- Eight more spells typed (135 → 143): consecrate/desecrate's full area arithmetic (turning, undead
  modifiers with named-vs-unnamed bonus types, creation blocks, animate-dead doubling, fixture
  doubling, the curse secondary function), hallow/unhallow's site wards and one-year fixable spell
  effects, implosion's death effect, and the prismatic family (spray beam table, the shared
  seven-color wall/sphere table, sight-gated blindness with a x10 minutes multiplier around the
  sphere). Resolver: skip-not-refuse Hit-Die bands, automatic no-save rows, minutes dice
  multipliers. See the dated subsection in CANON-AUDIT.md. 1007 tests OK.

## Fourth typing batch: the word spells and the sight-and-mind family (2026-12-04)

- Seven more spells typed (143 → 150): the four word spells (caster-level-relative bands with
  cumulative concurrent effect sets, alignment and hearing gates, home-plane banishment riders),
  eyebite (banded concurrent effects with the after-panic shaken window), ray-of-exhaustion (the
  already-fatigued upgrade), and scintillating-pattern (Hit-Dice pool + nonliving substitution).
- Resolver: relative Hit-Dice bands, concurrent effect lists with per-effect roll indexing and
  starts-after windows, nonliving substitutes, already-carried upgrades, alignment gates, outcome
  extras on instances, and negating saves honored on band paths. 1026 tests OK.

## Fifth typing batch: aligned smites, ghoul touch, and the command spells (2026-12-04)

- Seven more spells typed (150 → 157): unholy-blight / holy-smite / orders-wrath (partial-save
  riders with alignment gates and the prose cure rules), ghoul-touch (paralysis with the rolled +2
  flat add, stench left caller-side), otto's irresistible dance (exact numeric penalties, no
  invented condition), status (monitoring row, honest instance duration), and lesser geas (the full
  command-rule set on one row). Resolver: durationRoundsFlatAdd. 1037 tests OK.

## Sixth typing batch: prescience, the alignment dispels, and animal growth (2026-12-04)

- Seven more spells typed (157 → 164): foresight (never-flat-footed row + loss-conditioned insight
  bonuses + the other-subject rules), moment of prescience (CL-scaled one-shot grant, +25 cap, ends
  on use), the four alignment dispels (deflection rows faithfully gating on evil attackers per the
  source's repeated long description, plus the banishment and auto-dispel touch rows), and animal
  growth (size-change row with the exact adjustments, natural-armor enhancement, DR 10/magic,
  resistance). The prose-verified scoping list is now exhausted. 1043 tests OK.

## Dispel transcription correction and the summoning wiring (2026-12-04)

- Canon fix: the three sibling dispels' repeated dispel-evil wording corrected per alignment in
  SPELLBOOK.txt (descriptions, targets, short descriptions, the self-referential exception), the
  override scaffolding removed, and the carried spell records' targets corrected in the generator.
  The typed rows gate each spell on its own opposed alignment; drift guards pin the fix.
- Summoning wired: celestial-creature and fiendish-creature template records typed from
  dnd35_templates.json (MM p31/p107) with a fail-closed overlay resolver (`apply_summon_template`),
  and all 18 summon spells typed (164 → 182) with verbatim level lists (208 entries), template
  references, alignment tags, aquatic flags, pixie footnotes, and the shared prose rules. 1057 tests
  OK.

## ELEMENTALS.txt: the transcribed summoned elemental blocks (2026-12-04)

- The 24-elemental transcription wired into the canon: per-block records
  (`companions.summonCreaturesById`), per-element COMBAT prose with parsed size tables
  (`companions.summonElementSectionsById`), and the shared Features/Traits prose
  (`companions.summonSharedTraits`).
- New summon-list resolver: entry names resolve to blocks across the summon creatures, companions,
  and improved familiars, applying the celestial/fiendish templates; fractional ¼d8 Hit Dice count
  as one die. 123 of 208 entries resolve; the rest fail closed until the transcription lands.
- Transcription fix: "+2 slams" → "2 slams" on the Large Air Elemental's Full Attack. Recorded, not
  changed: 12 doubled-comma armor-class lines, the all-caps ELDER block title, Greater/Elder statted
  as Huge (sizeRank separates the ranks), and the small elementals kept in both improved-familiar
  and summon registries without deduping. 1079 tests OK.

## ELEMENTALS.txt appendix: the named elemental creatures (2026-12-04)

- The DM's follow-up upload appended five named elementals — belker, crysmal, invisible stalker,
  magmin, thoqqua — parsing into `companions.summonCreaturesById` beside the 24 classic blocks with
  generalized subtype parsing, verbatim `or`/`and` attack routines flagged instead of parsed, and
  the em-dash empty Special Attacks list. Summon-list coverage 123 → 126 of 208 entries (invisible
  stalker, thoqqua, magmin now resolve).
- Re-applied the Large Air Elemental "+2 slams" → "2 slams" transcription fix and re-normalized the
  file after the upload's merge resolution restored the pre-fix raw text. 1086 tests OK.

## OUTSIDERS.txt wired; the summoned creatures proven to run (2026-12-04)

- The 56-block OUTSIDERS.txt transcription wired into the canon (`outsidersById`, the seven group
  intros as `outsiderSectionsById`, the shared traits header) on the shared `statblock_fields` field
  parsers; summon-list aliases added for the inverted group titles. Coverage 126 → **167 of 208
  entries**; the 41 remaining fail closed until the vermin/animals/fey transcription lands.
- The summoned creatures proven to run: new arithmetic tests verify all 85 transcribed records
  against their own prose (Hit Dice, BAB by creature type, grapple, initiative, saves, attack
  bonuses), each rule SRD-verified. Zero transcription errors; two recorded book-value exceptions
  (bebilith grapple, night hag heartstone saves).
- New typed abilities: spell resistance, damage reduction, energy resistance, immunities, and
  vulnerabilities parsed fail-closed into every elemental and outsider record from the Special
  Qualities lines, pinned by a re-derivation meta-test.
- Transcription fix: the night hag's wrapped two-armor-class line joined; the alternate AC now
  parses (`alternateArmorClass`). Recorded, not changed: the SRD celestial/fiendish "better value"
  clause (no templated base carries SR/DR/resistances today), the SRD-faithful djinni SR gap, the
  mindless `—` ability scores. 1098 tests OK.

## ANIMALS.txt and FEY.txt wired; the whole suite runs in one process (2026-12-04)

- The 33-block ANIMALS.txt and 9-creature FEY.txt transcriptions wired into the canon (`animalsById`
  / `feyById`, the dinosaur/whale/shark and sprite group intros with their verbatim prose, the
  shared traits headers) on a new shared parser, `tools/statblock_file.py`, which `outsiders.py` now
  delegates to; sections carry their verbatim text (`outsiderSectionsById` upgraded from line
  numbers to text records). Doubled title lines absorb into their blocks, the three group-intro
  signatures are pinned, and FEY's restated sprite-family blocks collapse as stat-identical
  duplicates. Summon coverage 167 → **184 of 208 entries** (monkey, roc, octopus, baleen/cachalot
  whales, grig, nixie, pixie, satyr); the 24 remaining fail closed.
- The census extends to the 42 new records: Hit Points exact, animal BAB 3/4 per Hit Die (stated by
  the file's own Features header), fey BAB 1/2, grapple formula with the SRD's folded Improved Grab
  +4 (octopus, squid, giant squid) and the hoary steed's transcribed `+12/+22` recorded as-is.
  `defenses()` now reads the MM abbreviation forms (`SR 36`, `DR 10/epic and cold iron`,
  `Cold immunity`, `immune to poison and disease`).
- Transcription fixes: FEY's `(102 hp hp)` doubled unit, ANIMALS' three shark Armor Class double
  commas. Recorded, not changed: the SRD-faithful nymph SR absence, the steed's progression-less
  grapple line.
- The suite parses the core once per process (`tools/core_cache.load_core`): 95 test modules and the
  audit scripts rewired, core-poisoning tests isolated with copies —
  `python -m unittest discover -s tools` now runs all 1149 tests in a single process in ~9 s,
  replacing the two-batch workaround. 1149 tests OK.

## ANIMALS.txt and FEY.txt transcription audit against the SRD (2026-12-05)

- All 41 animal/fey/epic blocks diffed field-by-field against a cloned SRD 3.5 markdown mirror and
  adjudicated against the official MM v.3.5 errata (6/15/04) and the Fandom/dandwiki SRD mirrors.
- Transcription fixes (fix rule): the megaraptor's `Hide ++9` → `Hide +9`; the Hoary Steed's
  copy-pasted `Size/Type: Medium Fey (Cold)` → `Large Magical Beast (Cold)` (SRD steed column;
  explains its d10 Hit Dice, –1-size AC 23, and grapple +12+6+4 = +22 — the steed rejoins the
  grapple census).
- Recorded, not changed: lizard/monkey/grig/nixie/pixie's doubled skill values (`Hide +10 +12`,
  `Listen +6 +8`, ...) and additional feats (Stealthy/Agile/Alertness) are the official SRD's own
  rendering of the errata's Weapon Finesse bonus-feat table, `^B` markers included — d20srd.org
  silently cleans them and the mirror dropped the feats; Deinonychus and Megaraptor are the
  post-errata stat blocks (the cloned mirror retains superseded 3.0-era values for both — TXT is
  authoritative); Treasure/Alignment rows, Epic-Feats merges, the steed's em-dash Attack line, and
  the satyr's casing are faithful.
- `statblock_fields.size_type` accepts two-word creature types (`Magical Beast`). Steed test pins
  updated; grapple census covers all nine fey; the steed's Base Attack line (+12 vs the
  magical-beast +9) remains the one recorded BAB exception. 1149 tests OK.

## Summon-directed spells and the summoned-mount edge (2026-12-05)

- Swept all 80 summon/planar-relevant spells against the typed-effect registry (39 already typed);
  newly typed: dismissal (own save DC formula, 20% wrong-plane chance), banishment (2 HD/level
  budget, +1 CL check / +2 DC per opposed object), dimensional lock (and the shared
  summoned-creatures-still-fade carve-out on dimensional anchor), antimagic field (summons wink out,
  SR check, time counts against the conjuration, reappear in place), and the mount spell (a light
  horse or pony arriving tacked).
- `mounted.summoned_mount_projection`: riding a summon now runs the mount projection with
  summoned-mount review notes (summoner-direction adjudication, estimated capacity, bareback);
  templated summons fail closed; `project_mount` gained the `acquisitionMode='summoned'` mode and
  tolerates definitions without roleFlags.
- Recorded, not changed: summons carry no equipment (nothing to strip when they fade; custody stays
  purchase-side); 41 summon-relevant spells remain untyped (planar binding/ally family, gate, maze,
  invisibility/polymorph/charm families, cures, shadow-conjuration mimics); the efreeti's wish SLA
  stays verbatim prose pending SLA typing.
- 1161 tests OK (12 new in test_summon_edges.py); UNTYPED-ENTRIES.md regenerated.

## Second summon-edge pass: wound family, summon control, Augment Summoning (2026-12-05)

- Wound family typed (18 spells): cure/inflict mirror rows, minor pair flat 1 point, dice + 1/level
  capped 5/10/15/20 (mass 25/30/35/40); heal/harm 10-per-level cap 150, each inverting on undead,
  heal's 15-condition end list verbatim, harm's floor of 1 hp.
- Summon control typed: charm monster, dominate monster, baleful polymorph, flesh to stone
  (`petrified` condition), slow (with –1 attack/AC/Reflex modifiers).
- Duration parser: "One day/level" normalizes to elapsed 1 day/level (19 spells); scroll
  inscriptions tolerate instantaneous typed spells.
- `resolve_summon_entry` / `resolve_summon_list` accept `augment_summoning=True` — the +4 Str/Con
  enhancement overlay derived fail-closed from the feat's typed rows, HP/Fort following the
  Constitution math, carried on every option including elementals and mephits, composing with the
  celestial/fiendish templates.
- Summon-relevant untyped frontier 41 → 36. 1177 tests OK.

## SRD cross-audit tool: every monster file vs the SRD mirror (2026-12-05)

- `tools/srd_audit.py` committed: every transcribed monster block (ELEMENTALS/OUTSIDERS/ANIMALS/ FEY
  — new Monster Manual files join FILES on landing) diffs field-by-field against the cloned Obsidian
  SRD 3.5 markdown mirror; `--check` exits 1 on any unadjudicated diff or unmatchable block, 2
  without a mirror. The standing intake gate for the rest of the Monster Manual.
- Parser hardening over the session-local prototype: RST last column open-ended (no clipping),
  compendium pipe name row carries Size/Type, escaped pipes inside wiki links survive the cell
  split, wiki links reduce to display text, `---`→em dash / `--`→en dash placeholders, footnote
  asterisk unescape (`\*`→`*`), Skills/Feats token sets ignore mirror semicolons.
- Adjudication protocol in the module docstring: a pending diff is a question, never an error; fix
  only genuine transcription errors, record mirror artifacts in EXPECTED_DIFFS with reasons; the two
  committed adjudications (post-errata dinosaurs) are honored and pinned by tests.
- Coverage at commit: 68 of 127 blocks matched (all FEY); the elemental/devil/angel/salamander/
  xorn/tojanida/arrowhawk family sub-cells and the comma-inverted animals await matcher probes;
  pending diffs on matched blocks are the adjudication work list. 1199 tests OK (22 new).
- Matcher rebuilt same day and the batch driven to closure: compendium family tables parse one entry
  per creature column (name row + per-column Size/Type row, bold labels), wrapped values join their
  row, mirror trees ranked best-first with a completeness tiebreak (stubs and `Feats:` placeholder
  cells lose to whole renderings), and cosmetic drift (dash classes, case, hyphenation, emphasis
  asterisks, `<sup>`/`^B^` markers, empty-display wiki links, the `\uf0d7` glyph, missing `touch`
  comma, subtype-list subsets, reordered attack tags, epic-feats merge into the Feats line)
  normalizes — drops, duplicates, and value changes still flag.
- TXT fixes verified against the official SRD text before editing: chaos beast (_Ever-Changing Chaos
  of Limbo_), lillend (_A chaos-aligned plane_), elder arrowhawk Full Attack (+20; Attack is +21),
  elder air elemental (15 ft./15 ft.), hoary steed Attack (_Hoof +17 melee (3d6+6)_), djinni CR (_5
  (noble 8)_), the three broken tojanida Special Qualities lines, and the twelve `,, touch`
  armor-class artifacts; the parser pin that recorded them is rewritten.
- EXPECTED_DIFFS now carries the full adjudicated residue with reasons: the dinosaurs' MM v.3.5
  errata rebuilds (all fields), the errata's Weapon Finesse bonus-feat companions (grig/lizard
  Stealthy, nixie/pixie Alertness, monkey Agile), the doubled skill bonuses the mirror strips,
  lemure's mirrored `mindless` duplicate, and the epic feys' computed touch/flat-footed ACs.
- Closed state: `--check` exits 0 — 127/127 blocks accounted for (126 matched, crysmal recorded
  absent), zero unmatched, zero pending. 1218 tests OK (35 audit tests).
- Sea cat intake (DM transcription, same day): the SRD's Large Magical Beast filed in ANIMALS.txt at
  MM print order (between roc and squid); matched the mirror field-for-field on first pass (audit
  stays at `--check` exit 0, 127 → 128 blocks accounted for, 127 matched). Typed into
  `companions.animalsById`; its summon entries `Sea cat1`/`Celestial sea cat1` (aquatic-environment
  footnote digit) already resolve through the existing footnote-suffix alias — frontier pins move
  184 → 186 of 208 (22 entries left, vermin + girallon + unicorn). Pins: classification, HP, the
  magical-beast 1:1 BAB census exception (filed beside the animal 3/4 census), claw/bite attacks,
  Rend, saves, swim speed; suite 1222 OK (40 audit + 2 sea-cat tests added).
- Unicorn + celestial charger intake (same day, DM transcription): both sheets joined the
  mount-sheet file UNUSUAL MOUNTS.txt at the DM's routing and are processed as able to be mounted.
  The audit gate now covers the mount-sheet format too (a dedicated sheet reader; FILES grew to
  five; `--check` stays exit 0 at 135 blocks — 127 statblock + 8 sheets). Two genuine transcription
  errors fixed after web verification: griffon fly 50 → **80 ft.** and giant wasp sting 1d8+4 →
  **1d3+6** (both match d20srd); the sheets' systematic elisions (AC bonus breakdowns, climate
  prefixes, (cohort) notes, (N squares) paces, name-list Special Qualities, folded Special Attacks,
  omitted Advancement/Space-Reach/Skills rows) are adjudicated in EXPECTED_DIFFS as classes. The
  matcher gained a comma-variant prefix pass for leveled-sample sub-names
  (`Celestial Charger, 7th-Level Cleric`). Typed: unicorn and celestial charger land in
  `creaturesById` with mount + paladin-mount role flags (DM approval per the campaign ruling),
  standard saddle family, needs-review suitability, no purchase prices and no training prose
  (fail-closed — acquisition/training are DM rulings). `Unicorn [CG]` and
  `Unicorn, celestial charger` resolve (bracket strip + new alias) — frontier 186 → 188 of 208 (20
  left: vermin + girallon). Suite 1231 OK (10 mount tests added).

## Mount-system audit: role flags, acquisition, paladin service, and the beast sheets (2026-12-05)

With every mount-family sheet transcribed and wired, the mount system itself got the same treatment
the summon system received: a dedicated coherence audit, `tools/mount_audit.py`, run over the
organized core in the same fail-closed style as `srd_audit` — findings are questions, contradictions
block (`--check` exits 1), and intended absences are recorded gaps with reasons that never rot
silently. Nine checks cover the mount wiring end to end: role-flag coherence (paladin-mount implies
mount; flagged creatures fully typed), acquisition coverage against the recorded DM-only set,
purchase records vs the sheets' price prose, ruling deferral for sheet creatures without mount
eligibility, the training policy (war stock trains combat-riding, riding stock riding, working stock
— donkey, mule, ox — untrained; purchase never grants combat training), carrying-capacity typing vs
the custody saddlebags rule, barding and saddle-family coverage, the paladin mount service, and a
fail-closed sheet-number census re-deriving BAB, grapple, hp, and armor from each sheet's own
progressions.

The gate side grew first: `srd_audit` now also transcribes-audits `BEASTS OF BURDEN.txt` and
`WAR MOUNTS.txt` (seven files total), behind the shared `pack_animals` name tuples. The warpony
resolves through a mirror alias (`Pony, War`), the ox is recorded `SRD_ABSENT` (no mirror section;
the sheet stands as transcribed, unverified), and the sheet-row CR decimals (0.17 vs 1/6, 0.5 vs
1/2) joined the elision classes. The gate census reached 142 blocks with zero unmatched blocks, zero
pending diffs, and zero value errors.

The audit's first run raised eight contradictions; every one was adjudicated as an audit-expectation
bug rather than a canon bug, and each adjudication is now pinned. The hippogriff egg and young
purchase records sit on an improved-familiar option, not a catalog creature — the flagged-creature
map now includes the standalone improved-familiar definitions, whose sheet prints carrying-capacity
prose. The barding size-gap set gained `tiny` (hawk and owl are the only tiny mount-flagged
creatures, and the barding table prices Medium and Large armor only — surfaced as recorded gap
findings alongside small and huge). The paladin service's `hoursPerPaladinLevel` is 2, verified
verbatim against the SRD mirror ("remains for 2 hours per paladin level"). The celestial charger's
155 hp is the official document's own d10-average-up arithmetic (8x6 + 7x4.5 + 75) and sits in the
census as a recorded document-verbatim exception. And the paladin-service check now reads the
CREATURE ROLES.txt rows for their three semantics instead of demanding one flag shape: a `yes`
paladin column is a default choice with no DM gate (the heavy warhorse and warpony, the SRD's
"usually" mounts), `approval` demands DM approval (the light warhorse, and the ruling's unusual
mounts), and a plain mount row gains the paladin path with both the approval flag and the
advancement-review flag.

Final state: `--check` exit 0, zero contradictions, 63 recorded gaps — 60 creatures whose sources
print no carrying-capacity prose (the custody saddlebags rule keeps their bags empty, fail closed,
until the DM states a load) plus the three barding size gaps. `tools/test_mount_audit.py` pins all
of it in 17 tests: the committed batch's coherence, the census's fail-closed behavior under
corrupted records, the roles-row approval semantics, the training policy, the ox's recorded absence,
and the warpony's mirror alias. Suite 1248 OK.

## Carrying-capacity derivation: the custody gaps closed from Strength (2026-12-05)

The mount audit's 60 fail-closed capacity gaps (mount-flagged creatures whose sources print no
carrying-capacity prose, so saddlebags stayed empty) asked one question: can capacity be
extrapolated from Strength? The SRD answer is fully specified — Table: Carrying Capacity, the
biped/quadruped size multipliers ("any creature with four or more motive limbs can carry a load as a
quadruped"), and Tremendous Strength above 29 — and it validates: every official printed capacity
line that follows the rules derives exactly from the entry's own Strength and size (donkey 50/150 at
Str 10 Medium x1-1/2; griffon, hippogriff, pegasus, giant eagle, giant owl, and nightmare 300/900 at
Str 18 Large x3, proving wings are motive limbs; ox 400/1200; howler 460/1380 at Str 21 via the
tremendous-strength row family), and drag is exactly five times heavy everywhere it prints. The
official exceptions are recorded rather than copied: the heavy and light horse stat blocks are Str
16 and 14 but print the Str-15 and Str-13 rows, the spider eater and cauchemar use biped
multipliers, and the chimera/dragonne thirds sit one pound low.

`tools/carrying_capacity.py` now types a derived `carryingCapacity` for every mount-flagged creature
without prose — 60 records across `creaturesById` and the standalone improved-familiar options, each
carrying its rule Strength, size, limb class, and judgment-call reason (45 quadrupeds including
spiders, cephalopods, winged fliers, and the horse-form unicorn and celestial charger; 15 bipeds:
theropods, snakes, finned swimmers). The bake asserts the module's heavy table and multipliers equal
the sourced RULES.txt table and size categories before typing, fails closed on limb-class drift in
either direction, and the mount audit re-derives every typed record (contradiction on mismatch, the
two horse prose quirks recorded as gaps). Custody resolves everywhere: the "carrying capacity
estimated from size and Strength" summoned-mount review note is retired because the capacity is
typed, and the four-creature body-plan note now names the typed limb class. Audit state: zero
contradictions, five recorded gaps (two horse prose quirks, three barding size gaps). New
`tools/test_carrying_capacity.py` (10 tests) pins the table, the tremendous-strength rule, the
official corpus, the half-up thirds convention, the judgment calls, and re-derivation of all 60
baked records; the audit's capacity-custody suite gained the fail- closed corruption tests. Suite
1269 OK.

## VERMIN.txt intake: the summon frontier reaches 206 of 208 (2026-12-05)

The DM uploaded VERMIN.txt to the main repo — the vermin type's Features and Vermin Traits header,
the giant ant group (worker, soldier, queen with the group prose and Combat sections), the giant bee
and beetle family (bombardier, fire, stag, devastation), the four swarms (centipede, locust, ruin,
spider), the giant praying mantis, and the monstrous centipede/scorpion/spider size ladders (tiny
through colossal, each ladder closed by its devastation variant): 37 stat blocks through the shared
`statblock_file` parser. Four parser extensions carried the file's transcription conventions, each
recorded rather than silently rewritten: the traits heading is the labeled 'Vermin Traits:' prose
form; high-HD entries carry thousands separators ('128d8+2,304') and en-dash minus signs ('6d8–6');
the swarms write 'no grapple' as an em dash (typed None) and annotate squares inside the Space
figure ('10 ft (4 squares)./5 ft.'); and the epic devastation quartet prints its Armor Class without
the touch/flat-footed suffix (the parser now returns None for the unprinted figures). The 'immune to
weapon damage' clause joined the typed immunity tags.

The gate adjudication verified every deviation against the official d20srd.org text. Three genuine
sheet errors were fixed: the devastation beetle's Fortitude (+82 → the official +84), its Jump skill
(+41 → +31), and its grapple (+126 → +128, where the official page and the formula agree — BAB +96,
Str 42 +16, Colossal +16; the sheet's +126 had come from a third-party SRD copy that also carries
wrong derived touch/flat-footed figures, which were dropped since the official epic section prints
none). The third-party copy also prefixed 'Vermin Traits,' onto the devastation SQ rows; the
official rows carry no prefix, so the prefix came off. The mirror's own artifacts were recorded as
classes: the MM bonus-feat footnote letters ('TrackB', 'Weapon Finesse (B)') on twelve blocks, the
epic quartet's Attacks:/Damage: row split against the sheet's standard Attack:/Full Attack: format
(d20srd.org's own Full Attack rows carry the same bonuses and dice), the dropped spider-swarm
weapon-damage immunity (the sheet matches the official swarm listing), and the beetle grapple where
the mirror's md disagrees with the page it copies. The ant blocks resolve through new display-name
aliases ('Giant Ant Worker' → 'Giant Ant, Worker' under the mirror's inverted heading). The census
stands at 177 matched blocks with zero unmatched and zero pending.

The records land in `companions.verminById` (with `verminSharedTraits` and the giant-ant group in
`verminSectionsById`), and `summon_creatures` grew the vermin registry plus the inverted size-ladder
aliases. The summon frontier moves 188 → 206 of 208: every vermin entry resolves (the fiendish
colossal centipede's template application exercises the mindless Int floor to 3 and pins the smite
damage at the typed +20 maximum — a latent cap-omission in the template applier that no pre-vermin
creature could surface, now fixed). The girallon pair alone remains awaiting transcription.
`tools/test_vermin.py` (21 tests) pins the shape, the web-verified beetle pins, the swarm traits,
the scorpion improved-grab grapple rule (better of Str/Dex, so the ladder is exempt from the
Str-formula census), and the template applications. Suite 1290 OK.

## Girallon intake: the summon frontier closes at 208 of 208 (2026-12-05)

The DM supplied the girallon stat block and directed it into ANIMALS.txt, and the summon lists' last
untranscribed entries resolved. The block joins the file's general animals between the giant
crocodile and the lion — the file's second magical beast beside the sea cat, and the census treats
it the same way: the 1:1 magical-beast BAB (+7 on 7 HD) sits in the animals' BAB-exception set with
its own pin, while hit points, grapple (+7, Str +6, Large +4), and defense emptiness all follow the
standard census. The sheet's prose and Combat sections (the conceal-and-carry behavior, Rend, the
Climb racial note) are transcribed verbatim into the block text, and the gate matched it against the
mirror with zero diffs — the sheet is a faithful transcription of the official entry.

No CREATURE ROLES.txt row accompanies it: the roles table governs the creaturesById custody and
mount catalog, and ANIMALS.txt creatures resolve summons through animalsById (the giant wasp's row
targets its UNUSUAL MOUNTS.txt sheet record, not its VERMIN.txt record — the same split). The
girallon and fiendish girallon entries therefore resolve through animalsById with no role flags, and
the fiendish template application exercises the Int floor (2 → 3), SR (7 HD + 5 = 12), and the smite
damage at the HD total (7, under the typed +20 cap). The frontier tests moved to their closed form —
208 of 208, `missing` empty — and the resolver's never-invent fail-closed behavior now pins on a
name no registry carries. Suite 1292 OK.

## Summoning-school typing: six spells, fail-closed creature references (2026-12-05)

The closed creature frontier (208 of 208) paid its first dividend: the remaining creature-summoning
spells typed against the complete registries. `summon-swarm`, `insect-plague`, and `creeping-doom`
resolve their swarms through registry-qualified `creatureChoices` (the spider, locust, and centipede
swarms in `companions.verminById`), with the prose's count schedules (per-three-levels maximum six,
per-two-levels maximum ten), placement rules (contiguous vs non-adjacent), and behavior flags
(stationary, share-area, the no-control swarm, the standard-action command range) on the rows.
`elemental-swarm` carries its three waves (2d4 Large, 1d4 Huge after ten minutes, one greater after
twenty) against the twelve large/huge/greater elemental blocks in `summonCreaturesById`, the druid's
plane choice and the cleric's domain portal, maximum hit points per Hit Die, and the
explicit-obedience rules. `summon-instrument` types the school's one object summon;
`storm-of-vengeance` types its five-stage concentrated round schedule as an adjudicate-only row (the
schedule carries the timing).

The bake grew `validate_summon_creature_rows`: every `creatureChoices` entry must resolve in its
named registry, and every `awaitingTranscription` name must stay absent from all creature registries
— so the bat and rat swarms summon swarm awaits cannot silently appear (a transcribed block fails
the bake until it is promoted into the choice list). The pass itself caught an id bug in the first
elemental-wave draft (`air-large` vs `air-elemental-large`) before any test could. Three
Summoning-school spells stay deliberately untyped with recorded reasons (Drawmij's instant summons
and Leomund's secret chest await the item-custody transfer machinery; trap the soul awaits
soul-imprisonment semantics), pinned by a school-accounting test: every Conjuration (Summoning)
spell is either typed or carries its stay reason. The Conjuration (Calling) family and the Creation
neighbors (phantom steed, shambler, unseen servant) remain the summon-system's next slices.
`tools/test_summon_spells.py` (16 tests). Suite 1308 OK.

## Calling family closed; Creation neighbors landed; shambling mound transcribed (2026-12-05)

The DM supplied the Shambling Mound stat block, transcribed verbatim into ANIMALS.txt (the file's
first typed-defense creature: electricity immunity + fire resistance 10; the census test carves it
out). `animalsById['shambling-mound']`: Large Plant, 8d8+24 (60 hp), BAB +6 / grapple +15
formula-exact, AC 20 (touch 9, flat-footed 20), CR 6, LA +6.

Ten more spells typed. The Conjuration (Calling) family is closed: gate (two modes — planar travel,
and the 1,000-XP calling whose HD control rules pin the caster-level thresholds), the planar binding
trio (shared trap/escape/service machinery pinned identical across tiers except the Hit Dice maxima
6/12/18; SR does not prevent the call; three escape methods once per day; the opposed-Charisma
bargain; natural 1 breaks the binding; open-ended tasks cap at 1 day/level), and the planar ally
trio (deity-sent vassals, 100/500/1,000 gp per HD by task length, XP 100/250/500, up to
one/two/three same-kind creatures). The planar binding/ally helpers
(`_planar_binding_rules`/`_planar_ally_rules`) keep the shared machinery in one place. The Creation
neighbors: phantom steed (the CL 8/10/12/14 power ladder), shambler (the first summon-creature row
against an ANIMALS.txt plant — the spell's 11-HD override recorded with its 11d8+33 advancement
derivation, fail-closed through the bake's registry validator), and unseen servant. Adjudicate-only
rows carry `duration=False`; phantom steed and unseen servant derive their 1 hour/level.
`tools/test_calling_creation_spells.py` (20 tests). Suite 1329 OK.

## Creation school closes: 24 spells in one slice (2026-12-05)

The largest spell slice: fog-cloud, solid-fog, acid-fog (the shared `fog-area` operation with the
per-spell divergence), cloudkill (Hit-Dice-staged poison bands; the source's 6-HD band overlap
transcribed as printed), incendiary-cloud, sleet-storm, web, evards-black-tentacles, acid-splash +
melfs-acid-arrow (the engine's first `damage-delivery` rows — ranged touch), create-water,
create-food-and-water, minor-creation, major-creation (the per-material duration table),
wall-of-iron, wall-of-stone, wall-of-thorns (the `wall` operation with hp/hardness/break DCs),
leomunds-secure-shelter, mordenkainens-faithful-hound, mordenkainens-magnificent-mansion,
phase-door, sepia-snake-sigil, and fire-seeds. Adjudicate-only rows (`duration=False`) where the
registry's timing is manual or the duration lives in row data; the rest derive. The
school-accounting test pins the exact remaining Conjuration frontier: Healing 13, Teleportation 10,
the three deliberate Summoning stays. A sandbox recycle mid-slice required a hard reset to the
remote tip (all prior work already pushed; tree clean after). Suite 1357 OK.

## Healing family closes: 13 spells (2026-12-05)

Delay poison and neutralize poison typed as distinct immunity stagings (postponed vs save-free); the
removal quartet rides the healing operation with explicit removal lists (remove blindness/deafness,
remove disease, remove paralysis's reroll ladder, heal mount); the restoration trio shares one
machinery across its three tiers (the one-day and one-week level- restoration windows, the 100 gp /
500 XP costs); regenerate types regrowth timing and the 4d8 +1/level cure; the raise-dead trio
shares `_raise_dead_machinery` — the coming-back ordeal with its unrepaired level loss, 50%
spell/slot losses, and creature-type exclusions — and ladders raise dead (one day/CL, body whole) →
resurrection (10 years/CL, any body portion, one level still lost) → true resurrection (no remains,
no loss, elementals/outsiders return). The trio's material costs pin at 5,000/10,000/25,000 gp; the
true-resurrection price verified against d20srd.org (a false alarm mid-slice: the TXT's 25,000 was
correct — the probe had matched resurrection's 10,000 line instead). The Creation-slice accounting
test updated to the new frontier: Teleportation (10) + the three Summoning stays.
`tools/test_healing_spells.py` (17 tests). Suite 1374 OK. Gate 0 diffs.

## Teleportation family closes: the Conjuration school is complete (2026-12-05)

The teleport row's d% table and party rules extracted into shared helpers; greater teleport,
teleport object, and dimension door typed as `teleport-travel` tiers overriding them (no range/no
off-target with the reliable-description rule; object-only with the Ethereal retrieval point; the
exact-arrival shunt ladder 1d6/100 ft → +2d6/1,000 ft → +4d6 and fail). Teleportation circle, plane
shift, refuge, transport via plants, tree stride, word of recall, and maze typed as their own
operations — the circle's trap DC 34 and permanency re-arm, the 5d%-mile plane-shift scatter, the
broken-item refuge token and its altered casting, the plant network's range table and
slain-if-the-tree-falls rule, the sanctuary's 10-by-10 arrival area, and maze's DC 20 Intelligence
escape with the 10-minute expiry. Tree stride's unstated save/SR recorded as a source note. The
Creation-slice accounting test retired in favor of the final school accounting: Conjuration's only
untyped spells are the three deliberate Summoning stays. The spell-typing frontier now moves beyond
Conjuration. `tools/test_teleportation_spells.py` (18 tests). Suite 1387 OK. Gate 0 diffs.

## Evocation energy-blast family: 33 spells (2026-12-05)

The `_energy_blast` helper carries the shared shape (energy, dice schedule, save, area, SR) and 33
spells type through it or as fixture-shaped strays: fireball, delayed-blast-fireball,
lightning-bolt, chain-lightning, burning-hands, cone-of-cold, ice-storm, meteor-swarm,
scorching-ray, searing-light, polar-ray, ray-of-frost, shocking-grasp, magic-missile, produce-flame,
flame-blade, flame-strike, fire-storm, call-lightning, call-lightning-storm, shatter, sunbeam,
sunburst, flaming-sphere, chaos-hammer, holy-sword, sympathetic-vibration, whirlwind, blade-barrier,
fire-shield, gust-of-wind, wind-wall, wall-of-fire. Two rosters slips (magic-missile, wall-of-fire)
caught by the remainder-accounting test before landing. The Evocation remainder is pinned: the
force-object family, the light family, and the odd fixtures (contingency, miracle, sending, imbue
with spell ability, helping hand, earthquake). `tools/test_evocation_blasts.py` (29 tests). Suite
1415 OK. Gate 0 diffs.

## Evocation force-object family: 14 spells (2026-12-05)

The five Bigby's hands share `_bigby_hand` (interposing-hand base machinery; tiers differ only in
offense: interpose cover, the +14/+16/+15/+18 bull-rush ladder, the grasping grapple, the clenched
fist's stun, the crushing hand's lethal constrict). Spiritual weapon and Mordenkainen's sword typed
as self-striking force weapons with the first-strike SR check (resistance dispels the spell) and the
return-and-hover rules; Tenser's floating disk carries its 100-lb/level load. The Otiluke's spheres
typed as one damage-immune trap machinery (resilient + telekinetic variants) with the freezing
sphere riding `_energy_blast` (water-freezing escape DCs, held-charge rules). Forcecage, wall of
force, and wall of ice typed with their immunity, destroyers, and bypass lists. Wall of force's
manual timing needed the explicit 1-round/level dismissible duration. The Evocation remainder
updated to the light family + odd fixtures. `tools/test_force_objects.py` (20 tests). Suite 1434 OK.
Gate 0 diffs.

## Evocation school closes: the light family and the odd fixtures (2026-12-05)

The light/darkness auras share one operation (darkness 20 ft, deeper darkness 60 ft, daylight 60

- 60 dim; the concealment-even-for-darkvision rule, the counters/dispels ladder, the mutual
  negation). Dancing lights, continual flame, faerie fire, and invisibility purge (unstated save/SR
  as a source note) type the rest of the family. The fixtures: contingency, earthquake (the full
  terrain table with the grinding fissures and the pinned-rubble clock), helping hand (the seven-row
  locate table), imbue with spell ability (the HD table + the slot lock), Leomund's tiny hut,
  miracle (the XP tiers and the save-DC rule), and sending. The Evocation school is fully typed: 61
  spells across three slices. `tools/test_evocation_lights_fixtures.py` (15 tests). Suite 1449 OK.
  Gate 0 diffs.

## Transmutation opens: polymorph family + personal buffs (2026-12-05)

Nineteen spells: the polymorph family on the form-assumption operation (polymorph, shapechange with
its recorded source self-contradiction, animal-shapes, reduce-animal) plus polymorph any object as
its own operation (duration-factor tables), then the personal buffs (blink, darkvision,
feather-fall, gaseous-form, glibness, pass-without-trace, water-walk, wind-walk, the ethereal pair,
time-stop, meld-into-stone, statue, tree-shape). Lesson: the spell() wrapper overwrites a row's
`target` key with 'recipient' — custom target text must use another field name (the PAO row uses
`targetLimit`). `tools/test_transmutation_forms.py` (21 tests). Suite 1468 OK. Gate 0 diffs.

## Transmutation continues: plant/wood family (2026-12-05)

Seventeen spells: the entangle/spike ground effects (the spike pair typed as magic traps with
rogue-only Search DCs), the command/control plant pair (control plants drops SR to No as printed),
animate plants with its entangle-duplicating alternative usage, the growth pair with their mutual
counters, liveoak + changestaff, spellstaff (the first kind=permanent row — the wrapper bakes
{'kind': 'permanent'} from the registry when the row passes no duration kwarg), ironwood, warp wood,
wood shape, goodberry, quench, and giant vermin. Registry timing kinds drove the duration kwarg
decisions: elapsed rows take the registry's derived duration (with the registry's own dismissible
flag where the raw carries (D)), only animate-plants' manual "1 round/level or 1 hour/level; see
text" needed an explicit dict (animated usage rides the row duration; the entangle usage carries its
own hour/level). `tools/test_transmutation_plant_family.py` (18 tests). Suite 1486 OK. Gate 0 diffs.

## Transmutation continues: object/cantrip utilities (2026-12-05)

Fifteen spells: mage-hand (first concentration-kind row — duration rides as {'kind':
'concentration'} from the explicit kwarg), open-close, mending + make-whole (the make-whole block
repeats the mending prose before its override paragraph; override transcribed as operative), erase +
secret-page, animate-rope + rope-trick, animate-objects + fabricate + shrink-item, and message +
whispering-wind (the two manual-kind registry durations rode as explicit dicts — shrink-item
day/level, whispering-wind hour/level with noMoreThan + untilDischarged flags). The spell() 'target'
overwrite bit again (mage-hand) — custom target text stays on 'targetRange'.
`tools/test_transmutation_utilities.py` (16 tests). Suite 1502 OK. Gate 0 diffs.

## Transmutation continues: stone/earth/metal family (2026-12-05)

Fourteen spells: soften-earth-and-stone + move-earth, the transmute trio (mud-to-rock and
rock-to-mud countering each other; metal-to-wood with its decay rules), the chill-metal / heat-metal
pair sharing one temperature-metal operation (the seven-round ladders, the point-for-point negation,
the underwater asymmetry), stone-shape, rusting-grasp (manual see-text duration → duration=False
with the 1-round/level attack cadence captured in the row), repel-wood, passwall
(nearest-vs-far-exit ejection split), reverse-gravity, stone-to-flesh (DC 15 Fortitude survival
save), and awaken (caster-side Will save to succeed, 24-hour casting, 250 XP). Lesson re-hit: a row
with a trailing duration kwarg closes `)])` — repel-wood's heredoc insert needed the same closer
repair as feather-fall in slice 1. `tools/test_transmutation_stone_family.py` (16 tests). Suite 1518
OK. Gate 0 diffs.

## Transmutation school closes: misc tail (2026-12-05)

Seventeen spells close the school — all 82 Transmutation spells typed, the third closed school
(after Evocation and Conjuration). The tail: bless-water + purify-food-and-drink, control-water +
control-weather + control-winds, corrupt-weapon + disrupting-weapon + flame-arrow + magic-stone,
disintegrate + temporal-stasis + reincarnate (the d% table's TXT-print lost + prefixes on positive
Con entries — restored from d20srd.org, anomalyNote on the row), the slot utilities, snare +
pyrotechnics (both duration=False — until-triggered and two-version effects live in the rows),
telekinesis (three usage dicts on one concentration-kind row), and temporal-stasis (permanent-kind
bake). Two new contract lessons: **Python reserved words can't be keyword-argument names** —
`class=True` and `for=[...]` in the reincarnate/telekinesis rows had to become
`characterClass=`/`forManeuvers=`; and deep dict-nesting closers in one row (telekinesis's
three-usage block) warranted a rebuild — the tokenize-based per-row depth scan locates imbalances
fast. `tools/test_transmutation_tail.py` (20 tests, including the school-closure accounting test
asserting zero untyped Transmutation spells). Suite 1538 OK. Gate 0 diffs.

## Divination opens: detect + scry/locate families (2026-12-05)

Twenty-one spells with a new module-level helper `_alignment_detect` powering the detect alignment
quartet (detect good/law/chaos carry detect evil's body verbatim plus overrides in the TXT — the
borrowed-body structure noted per row). Heavier-than-usual fix cycle: three closer imbalances
(detect-thoughts, clairaudience's early row close, find-the-path's cascade plus one false repair
reverted after the scan showed the original was right) and **four more reserved-word kwargs** —
`except=`, `as=`, `not=`, `for=` renamed to `exceptFor=`/`asIf=`/ `notObjects=`/`lasting=`; the
reserved-word scan is now run over the whole new section before baking. One finder lesson: Greater
Scrying's TXT heading is "Scrying, Greater" (comma form). `tools/test_divination_detection.py` (22
tests). Suite 1562 OK. Gate 0 diffs.

## Divination school closes: divination chain + utilities (2026-12-05)

Twenty-one spells close the school — all 42 Divination spells typed, the fourth closed school (after
Evocation, Conjuration, and Transmutation). The tail: the divination chain (augury/
divination/commune/commune-with-nature/contact-other-plane with its full 7-row plane table, plus
legend-lore and its vision override — the borrowed-body pattern again), analyze-dweomer + identify,
arcane-sight + its greater override, comprehend-languages + read-magic + tongues
(language-comprehension op), prying-eyes + greater (shared op, override pattern), the beast-speech
trio (speak-with-animals/plants/stone-tell), and rarys-telepathic-bond. Manual kinds: legend-lore
("See text" — the casting-time tiers live in the row) and vision likewise → duration=False;
prying-eyes pair rode explicit hour/level + orUntil dicts. Fix cycle heaviest yet: six closer
imbalances (legend-lore's deep rule-of-thumb chain, stone-tell's perspective chain — rebuilt flat —
and discern-lies' youKnow chain — rebuilt flat), **six more reserved-word kwargs** (as, for, in, or,
not, yield → action/forHours/inItsAura/orAs/butNot/yielding; the scan kept catching them one bake at
a time until clean), and a duplicate-key error (comprehend-languages carried two doesNot dicts →
alsoDoesNot). Lesson locked in: the reserved-word scan runs over the whole new section BEFORE the
first bake, not after each failure. `tools/test_divination_chain.py` (21 tests, incl. the
no-untyped-Divination closure test). Suite 1583 OK. Gate 0 diffs.

## Abjuration opens: wards-and-barriers slice (2026-12-05)

Fourteen spells: alarm, the portal-lock pair (hold-portal + arcane-lock on one op), the
energy-protection family via a new `_energy_protection` helper (five rows; frost/thunder carry
name-vs-damage-type notes), the perception-hiding pair, sanctuary, remove-fear (manual registry kind
→ explicit 10-minute dict), and the divination-concealment pair. Process notes: the reserved-word
scan is now pre-bake (caught `for=` and `if=` in the heredoc before insertion) — but `if=` still
slipped into the printed heredoc once and was caught by the scan immediately after; two deep closer
cascades (sanctuary, hide-from-animals) were rebuilt flat per the standing lesson rather than
repaired paren-by-paren; hold-portal was dropped from the first heredoc batch and inserted
separately. `tools/test_abjuration_wards.py` (14 tests). Suite 1597 OK. Gate 0 diffs.

## Abjuration slice 2: dispel-and-repulsion family (2026-12-05)

Eight spells: dispel-magic + dispel-magic-greater on a new `_dispel_common` helper (the TXT repeats
the full prose; greater overrides maximum +10 → +20 and adds the remove-curse clause), the
hedge-barrier pair (antilife-shell, antiplant-shell), repel-metal-or-stone (mirroring the repel-wood
row's shape), repel-vermin, repulsion, and mordenkainens-disjunction. Process notes: the pre-bake
reserved-word scan caught `for=` in the helper (`forRounds='1d4'`) and the draft block was clean;
two closer miscounts surfaced post-insert (antiplant-shell 6-for-5, repel chain 5-for-4) and were
fixed by counting openers vs closers per chain — both single-paren fixes verified by full-file AST
parse. Mordenkainen's disjunction uses `exceptFor=` (the scan caught the bare `except=`).
`tools/test_abjuration_dispel.py` (10 tests). Suite 1605 OK. Gate 0.

## Abjuration slice 3: trap-and-glyph family (2026-12-05)

Five spells: explosive-runes (rune-trap op), fire-trap (object-trap op), the glyph-of-warding pair
on a new `_glyph_common(blast_max, stored_max, diamond_gp)` helper (greater glyph repeats the full
prose with three overrides — the dispel-family pattern again), and guards-and-wards (one op row
carrying the five fixed effects and the pick-one-of-five menu as nested dicts with per-effect
save/SR strings). Process notes: "Permanent until discharged (D)" auto-derives to {'kind':
'permanent', dismissible: True} with no explicit duration arg — same as plain Permanent; one closer
miscount (youMustBe chain, 3-for-2) caught by AST parse and fixed with a single removal; the
pre-bake scan stayed clean this slice. guards-and-wards keeps the TXT's "Mage's disjunction"
rendering verbatim (anomaly recorded, not rewritten). `tools/test_abjuration_traps.py` (11 tests).
Suite 1616 OK. Gate 0.

## Abjuration slice 4: liberty-and-prison slice (2026-12-05)

Five spells: freedom (movement-liberation), freedom-of-movement (movement-freedom), globe-of-
invulnerability-lesser (spell-globe), imprisonment (imprisonment), and spell-turning with the d100
resonating-field table and the source's unstated save/SR carried as explicit not-stated flags.
Process notes: the spell-turning heredoc row defeated three single-paren fixes — the depth-scan
(tokenize strings, track openers/closers) pinpointed the divide chain closing `partiallyTurned` out
of order, and the row was rebuilt flat per the standing lesson (the rebuild landed first try); the
KWPRE scan caught `in=` (→ `inside=`) and `from=` (→ `from_=`→ `minimum`/`maximum` in the flat
rebuild) pre-bake. Registry note: spell-turning's "Until expended or 10 min./level" is kind=manual →
explicit {'unit':'minute','perCasterLevel':10} with the until-expended semantics riding the row.
`tools/test_abjuration_liberty.py` (12 tests). Suite 1623 OK. Gate 0.

## Abjuration closes: seals-and-sanctuary slice (2026-12-05)

Final five: atonement, forbiddance, mind-blank, mordenkainens-private-sanctum, sequester — **school
closed at 78 typed** (AbjurationSchoolClosureTest pins the full-school count and the closed-school
regression). Process notes: the forbiddance heredoc row failed three hand-closer fixes — the
depth-scan showed the row dict closing itself early on the first chain line — and the row was
rebuilt programmatically (dict built in Python, pformatted into the file; balance guaranteed by
construction, first try). The KWPRE scan caught `with=` (→ `via=`), `as=` (→ `like=`), and an
earlier `in=` (→ `inside=`) pre-bake. Registry: mind-blank's flat "24 hours" derives to
{'unit':'hour','amount':24} with no dismissible flag; the sanctum's "24 hours (D)" adds one.
Atonement's XP machinery carries as explicit `xp`/`xpCost` fields (500 XP). Test first-run fixes per
the standing rule (read baked JSON): restoreClass's `mayHave` is a sibling of `aPaladin`; the school
total is 78, not the 37-spell slice-start untyped count. `tools/test_abjuration_seals.py` (9 tests).
Suite 1632 OK. Gate 0. spellEffectsBySpellId 497.

## Abjuration closed (2026-12-05)

Five slices: wards-and-barriers (14), dispel-and-repulsion (8), trap-and-glyph (5),
liberty-and-prison (5), seals-and-sanctuary (5). Schools closed to date: Evocation, Conjuration
(incl. Creation/Healing/Calling/Teleportation), Transmutation, Divination, Abjuration. Remaining
untyped schools: Necromancy (34), Enchantment (Compulsion 26, Charm 5), Illusion (Glamer 17, Figment
10+1, Shadow 8, Phantasm 5), Universal (5).

## Necromancy opens: undead-command slice (2026-12-05)

Eight spells: animate-dead (undead-animation), chill-touch + disrupt-undead on the Evocation
`_energy_blast` helper (damage-delivery; negative/positive energy with touch/ray attacks), the
command/control pair (undead-command / undead-control), halt-undead (undead-hold), spectral- hand,
and vampiric-touch. Process notes: the heredoc block needed four balance repairs — the chill-touch
tail had a stray `duration=False` inside the `_energy_blast` call (removed; the registry
auto-derives instantaneous), command-undead and the halt/spectral pair were rebuilt flat or
programmatically (pformat body already closes `}]`, so the spell-call tail is a bare `)`), and the
KWPRE scan caught `if=`x2/`not=` (→ `when=`, `butNot=`). The pformat rebuild is now the standard for
wide rows: build the dict in Python, format, append `)`. `tools/test_necromancy_command.py` (10
tests, one first-run fix — `corpseOrSkeleton` typo read from baked JSON). Suite 1642 OK. Gate 0.

## Necromancy slice 2: death-dealers (2026-12-05)

Ten spells, built entirely by generator (dicts in Python → pformat into sheet_effects.py) —
enervation/energy-drain share a `negative_level_ray(levels_dice, undead_temp_multiplier)` helper.
Process notes: the generator itself needed the full discipline loop (KWPRE scan caught `if=`, `as=`,
`from=`, `for=`, `with=`, `except=` in the generator source; the depth-scan-over-each-append
diagnostic caught three chain imbalances at once), and the first-run test caught finger-of-death's
`target=` field being overwritten by spell() → renamed `theTarget=` (the standing caveat, now with a
pformatted-source wrinkle: the replacement string is `'target': {...}` not `target=dict(...)`). All
10 rows instantaneous → registry auto-derivation. `tools/test_necromancy_death.py` (12 tests). Suite
1654 OK. Gate 0.

## Necromancy slice 3: creation-and-symbols slice (2026-12-05)

Eight spells: create-undead + create-greater-undead on a tier-table helper (undead-creation op),
curse-water (unholy-water), gentle-repose (corpse-preservation), and the four symbol runes on a
`_symbol_common(effect, hp_budget, rogue_dc, material, save_type, active_window)` helper — the
biggest shared-prose family in the TXT so far. Process notes: after two failed surgical patch
attempts on the first generator, sheet_effects.py was reverted to HEAD and the generator was
rewritten cleanly from scratch (KWPRE pre-scan on the generator source caught `and=`, `if=`x2,
`or=`, `for=`x2, `with=`; the depth-scan-over-each-append diagnostic caught the remaining chain
imbalances). Lesson reinforced: never patch a failed generator piecemeal — revert to HEAD and
regenerate with the scan baked in. Symbol rows are kind=manual → duration=False emitted by the
generator itself (no post-hoc tail surgery). `tools/test_necromancy_creation.py` (11 tests, first
run clean). Suite 1666 OK. Gate 0.

## Necromancy slice 4: soul utilities — school closure (2026-12-05)

Eight spells; Necromancy seals at 34/34. Process notes: after two splice-and-mangle cycles on
dict-var generators (each re-verified clean and reverted before any row landed), the final generator
was assembled from JSON-serialized rows — strictly parsed, KWPRE-scanned, pformatted
one-row-per-spell — and spliced by line number after the symbol-of-weakness tail. Lesson:
JSON-serialize complex rows and splice by exact line, never by heredoc-anchor matching. Astral
projection and magic jar are kind=manual → duration=False emitted in the splice.
`tools/test_necromancy_soul.py` (12 tests, 2 first-run fixes: a multi-line subscript chain in the
test itself silently split into a no-op statement, and magic jar's "leaving your body lifeless"
nests under youPlace). The closure test pins Conjuration's known summoning trio as the exact
remaining untyped set. Suite 1677 OK. Gate 0.

## The Conjuration summoning trio — full school closure (2026-12-05)

Three spells; the recorded Summoning stays lifted as adjudicate rows and Conjuration seals, closing
all six schools. Process notes: the slice-4 JSON-splice pattern worked first try (rows serialized →
KWPRE-scanned → pformatted → spliced by line number after the undeath-to-death tail; drawmijs and
trap-the-soul auto-derived kind=permanent, secret chest's kind=manual → duration=False). Four older
closure pins that expected the trio to stay untyped (test_summon_spells StayUntypedTest,
test_creation_spells, test_teleportation_spells ConjurationSchoolClosedTest) were updated to assert
full closure; the stay reasons remain recorded in CANON-AUDIT.md with the lift noted.
`tools/test_conjuration_summons.py` (8 tests, first run clean — the two-version trap-the-soul split
into its own methods). Suite 1686 OK. Gate 0.

## Enchantment slice 1: the Charm family (2026-12-05)

Five spells; Enchantment opens (5/31 — the Charm subtotal closes). Process notes: charm rows modeled
on charm-monster's baked condition-delivery shape; symbol-of-persuasion was built by deep-copying
the baked symbol-of-weakness row from core_cache and overriding (effect, DC, material, save type,
source) — the strongest shared-prose fidelity guarantee so far, and the pattern for the three
remaining Compulsion symbols in the closing slice. The JSON-splice ran first try.
`tools/test_enchantment_charm.py` (11 tests, 1 first-run fix: an assertion on a nested dict literal
instead of its boolean leaf). Suite 1697 OK. Gate 0.

## Enchantment slice 2: the Compulsion opener (2026-12-05)

Ten spells (Enchantment 15/31). Row shapes reused from baked precedents: deep slumber on sleep's
condition-delivery shape (hitDicePool 10), hold animal on hold-person's shape (escapeSave
machinery), the command pair sharing the five-command choices list. New ops: animal-errand, calming
(x2), verbal-command (x2), mental-domination, drowsiness, truth-zone. Calm emotions and lullaby
carry registry concentration durations (dismissible auto-added). JSON-splice first try.
`tools/test_enchantment_compulsion_opener.py` (11 tests, 1 first-run fix: the recurring multi-line
subscript-chain split). Suite 1710 OK. Gate 0.

## Enchantment slice 3: the mind-majors (2026-12-05)

Eight spells (Enchantment 23/31). suggestion/suggestion-mass share one JSON shape with a
mass-override; dominate-person expands the dominate-animal mental-domination shape; insanity rides
the already-typed confusion condition (behaviorRidesCondition, continuous). Four kind=manual rows →
duration=False (suggestion, suggestion-mass, demand, geas-quest, mind-fog). JSON-splice first try;
test first run clean. `tools/test_enchantment_mind_majors.py` (9 tests). Suite 1720 OK. Gate 0.

## Enchantment slice 4: the Compulsion closer — school closure (2026-12-05)

Eight spells; Enchantment seals at 31/31. Antipathy/sympathy share the named-kind-or-alignment shape
on mirrored ops (countersAndDispels cross-referencing each other); binding carries the six-version
array with per-version save-DC adjustments; the three symbol rows were deep-copied from the baked
shared prose — insanity and sleep from symbol-of-weakness (both carrying the no-limit variant),
stunning from symbol-of-fear because the TXT records no no-limit sentence for it, so the 150-HP
budget stands. JSON-splice first try; test first run clean.
`tools/test_enchantment_compulsion_closer.py` (12 tests). Suite 1735 OK. Gate 0.

## Illusion slice 1: the Figment family (2026-12-05)

Eleven spells; Illusion opens (11/42). The six-spell image family was built on one deep-copied JSON
base with per-spell sensory deltas — the symbol-family pattern applied to Figments. First splice
attempt tripped the bake gate: silent image's registry duration is kind=concentration, which spell()
cannot derive (standing lesson now extended: concentration rows pass duration={'kind':
'concentration'} explicitly). Reverted to HEAD and re-spliced clean. One closer fix during row
authoring (the attackResolution chain caught by the JSON parse itself — the strict parser is itself
a depth-scan). `tools/test_illusion_figment.py` (13 tests, 1 first-run fix: a nesting level in
mislead's double). Suite 1749 OK. Gate 0.

## Illusion slice 2: the Glamer opener (2026-12-05)

Eight spells (Illusion 19/42). The four-spell invisibility family deep-copied invisibility's base
with per-spell deltas — the first Glamer shared-prose family. JSON-splice first try; test first run
clean. `tools/test_illusion_glamer_1.py` (12 tests). Suite 1760 OK. Gate 0.

## Illusion slice 3: the Glamer closer (2026-12-05)

Nine spells; Glamer seals at 17/17 (Illusion 28/42). mirage-arcana deep-copies
hallucinatory-terrain's row with a delta dict; seeming deep-copies the disguise-self base.
Row-authoring this slice hit the closer wall three times in the heredoc phase (magic-mouth's
seven-closer over-close collapsing the row dict, seeming's update parens, a `{True}` set literal in
screen) — all diagnosed mechanically on a file-based draft and rebuilt with sub-var chains; the
file-based draft then ran clean. Also caught: `class=True` inside a dict() call is a syntax error —
reserved-word keys must use dict literals. JSON-splice first try. `tools/test_illusion_glamer_2.py`
(11 tests, first run clean). Suite 1773 OK. Gate 0.

## Illusion slices 4–5: Shadow + Phantasm, Universal — SPELLBOOK COMPLETE (2026-12-05)

Thirteen + five spells; **the SPELLBOOK is fully transcribed and typed** — 611 spell effects, all
nine schools closed. The shadow family rode two deep-copied bases (conjuration 3/6/8-level ladder at
20/60/80%, evocation 4/7 at 20/60%); five registry kind=manual rows took duration=False with
durationNotes. Permanency's three tables went in as pinned dictionaries (7 + 6 + 26 entries). Wish's
twelve-effect list is structured end to end, including the reroll-may-be-worse clause and the full
XP rules. Row authoring needed the depth-scan loop three times (arcane-mark, nightmare x2) — the
file-based draft plus the string-masked brace scanner caught every over/under-close mechanically.
One stale pin ("only Universal remains") flipped to completion semantics per the standing pattern.
tools/test_illusion_shadow_phantasm.py (14) + tools/test_universal_spellbook_complete.py (11). Suite
1797 OK. Gate 0.

## Item slice: ring powers (2026-12-05)

Twelve of the 35 reference-only rings typed on the family baseline split (command word vs
continual). Engine grew two small, pinned pieces: the `atWill` timed-power mode for on-command rings
with no transcribed cap, and `spellLevelOverride` passthrough for spell turning's fixed nine levels.
Payload grants (energy resistance, movement freedom, mind-shielding immunity tags) carry structured
shapes for typed consumers per the vorpal precedent. Prose guards are window-based (the TXT entries
span the heading line plus the construction line). Stale counts in `test_untyped_entries.py` updated
(254→242, Rings 35→23) — the standing flip-stale-pin pattern. tools/test_ring_powers.py (11 tests,
first run clean). Suite 1808 OK. Gate 0. UNTYPED-ENTRIES.md regenerated and pinned.

## Item slice: rod powers (2026-12-05)

Seven of the 18 reference-only rods typed on a new transcribed 'rod' family policy (the command-word
engine's caller-confirmed mode, extended from wondrous). Two possessed grants (splendor's Charisma,
alertness's initiative) and five commandWordPowers payload sets with verbatim prose guards; wonder's
22-row random table transcribes verbatim for caller adjudication; the immovable rod uses the
existing toggle counters. Week-window powers stay unwired in place with review text (the pending
pending-rules decision now blocks three more powers). Row-anchoring lesson: the wonder table's
1-based line numbers needed an explicit 0-based slice (the +1 slice silently shifted the window and
leaked the construction line; the verbatim first/last row assertions caught it). Stale counts
flipped (242→235, Rods 18→11). tools/test_rod_powers.py (13 tests). Suite 1821 OK. Gate 0.
UNTYPED-ENTRIES.md regenerated and pinned.

## Item slice: wondrous powers II (2026-12-05)

Eleven items typed across the three existing engines (at-will and pooled-budget timed powers,
command-word payloads, immunity grants) with verbatim prose guards; the amulet of the planes' mishap
table and the wind fan's tear risk ride payloads for caller adjudication. Four stays recorded with
reasons — the discipline held on hat of disguise and wings of flying, whose prose states no cadence
or cap (a second entry-name case slip — 'against' lowercase in 'Periapt of Proof against Poison' —
was caught by the not-enough-values unpack, the standing guard). Stale counts flipped (171→160
wondrous, 235→224 total). tools/test_wondrous_powers_2.py (10 tests, first run clean). Suite 1831
OK. Gate 0. UNTYPED-ENTRIES.md regenerated and pinned.

## Campaign ruling: rolling week windows (2026-12-05)

The table resolved the week-window question: rolling seven-day windows, per-use timestamps, no
canonical boundary. Engine: `weekly_limit` on the command-word transaction (plan prunes elapsed
records and surfaces the blocker; speak records the timestamp and refuses backwards clocks). Two rod
powers unblocked and wired (splendor's palatial tent, thunder-and-lightning's combo) with their stay
text corrected. Stale "week-window stays unwired" pin flipped. tools/test_rod_powers.py 13→17 tests.
Suite 1835 OK. Gate 0.

## Summon machines: figurines, stone horses, bags of tricks (2026-12-05)

The transform machine landed (`tools/item_summons.py`): animate/revert for figurine summons with
rolling windows, per-use caps, pooled budgets, cooldowns, death locks, and a destruction counter
that flips the item nonmagical; bag draws with one-animal-at-a-time custody and a ten-draw weekly
budget. `prune_window_uses` generalized in `tools/item_command_word.py`. Thirteen items typed in
`tools/wondrous_items.py` (`link_summon_items`, verbatim prose guards); marble elephant stays on the
monthly ruling. tools/test_item_summons.py 14 tests. UNTYPED 224→211 (wondrous 160→147). Suite 1849
OK. Gate 0. Bake --check 0.

## Container family: bags, haversack, hole, quiver (2026-12-05)

The container machine landed (`tools/item_containers.py`): placement with stated weight limits
(compartment-scoped) and count limits, retrieval plans (bag's backpack-comparable full-round gate,
haversack's never-provoking move, quiver/hole comparables), the inside-out spill with its put-right
reuse gate, and the bag/hole rupture pair (rift into the void; gate that also draws creatures within
10 feet). Seven items typed — four bags of holding, handy haversack, portable hole, efficient quiver
— upgrading the existing reference-only profiles in `tools/wondrous_items.py` and stamping the hole
in the new `link_wondrous_containers`. tools/test_item_containers.py 13 tests. UNTYPED 211→204
(wondrous 147→140). Suite 1862 OK. Gate 0. Bake --check 0.

## Consumables: doses, tokens, candles, incense, glue, coatings (2026-12-05)

The dose machine gained rolled durations and fact-bearing receipts; use_consumable fires
tokens/gems/beads; the candle machine tracks invocation burn pools across sessions with gate
consumption and truth-candle snuff-ruin; incense owns its 8-hour meditation and 24-hour effect; glue
pours by the recorded ounce; silversheen and pigments consume on one use. Seventeen items typed in
`link_wondrous_consumables`; seven stays on the unstated-dose-count ruling (five dusts, universal
solvent, stone salve). tools/test_item_consumables.py 15 tests. UNTYPED 204→187 (wondrous 140→123).
Suite 1877 OK. Gate 0. Bake --check 0.

## Wondrous uniques: command-word tools and continual defenses (2026-12-05)

Fifteen uniques typed in `link_wondrous_uniques` on existing machines: carpets x3, broom, decanter,
rope of climbing, instant fortress, folding boat, scabbard of keen edges (command-word activations
with confirmed timing), displacement cloaks (grant + pooled timed power), amulet of proof (fixed-DC
divination defense), brooch of shielding (new absorption machine in magic_item_use), efreeti bottle,
bottle of air. The 6x9 carpet stays (no transcribed row). The remaining ~85-item tail stays by
grouped audit need (recorded in CANON-AUDIT). tools/test_wondrous_uniques.py 12 tests. UNTYPED
187→172 (wondrous 123→108). Suite 1889 OK. Gate 0. Bake --check 0.

## Form/template machinery: layered override model (2026-12-05)

`tools/creature_templates.py` implements template-design.md's proposed override model as an active
runtime: read-time composition over the standalone catalogue (never written onto a build; costs
charge once at the recorded acquisition event; one active form per form group in character state).
Lycanthropy (base-animal one-size gate, the three-form group, animal/hybrid physical scores from the
base animal) and undead (skeleton/zombie explicit remove/set ability overrides, Undead type,
always-NE) are the first families. Composition: summed adjustments, greater-of
darkvision/resistance, LA summed never as HD, verbatim recheck rules.
tools/test_creature_templates.py 16 tests. Suite 1905 OK. Gate 0. Templates --check 0. Bake
--check 0.

## Form/template remainder: perfect self + elemental wild shape (2026-12-05)

Monk perfect self emits the creature-type-override and DR 10/magic rows into the class sheet stream
(guards on the record prose; no subtype invented). Druid elemental wild shape landed as
`tools/wild_shape.py`: the guarded 16/18/20 ladder, size gates, the campaign-day elemental budget,
expiry at 1 hour/level, blocks resolved from summonCreaturesById, revert without refund. Magic
fang's sheet numbers found already wired in the merge — noted closed. tools/test_form_machinery.py 9
tests. Suite 1914 OK. Gate 0. Templates --check 0. Bake --check 0.

## Specific cursed items typed (2026-12-05)

All 30 SPECIFIC CURSED ITEMS.txt entries gain curseProfiles (tools/cursed_items.py): verbatim prose
guards, prose masquerades recorded, resolution -> supported-workflow, sheet-consumed penalties as
itemGrants (amulet -10 vs divination saves, arrow-attraction -15 AC vs ranged, rage -4 Cha, robe of
powerlessness -10 Str/Int). tools/cursed_traps.py runs the don/ consumable/read transactions
(necklace grip, cloak Fort 28 death, helm once-per-wearer, potion/dust/flask ladders, crystal ball
escalation, vacuous grimoire drains, periapt 24-hour clock). tools/sphere_annihilation.py runs the
sphere's DC 30 control machine, contests, the gate gamble, and the rod of cancellation's mutual
negation. Loot presents the named masquerade, else Unidentified item (tools/loot_visibility.py +
campaign_ledger). tools/test_cursed_items.py 22 tests. Suite 1936 OK. UNTYPED 172 -> 142 (cursed
section gone). Untyped --check 0. Bake --check 0.

## Intelligent items and artifacts (2026-12-05)

User re-supplied INTELLIGENT & ARTIFACTS.txt (untracked by owner instruction, .gitignore entry
added). tools/intelligent_items.py: the d% tables parse verbatim at bake time into
inventory.intelligentItemRules; the machine scores ego from the parsed table, resolves generation
rolls (count + duplicate checks), carries misalignment pickup levels (1/2/3 by ego band,
starred-portion correspondence) and the Will-DC-equals-ego dominance contest. tools/artifacts.py:
artifactsById with all 15 artifacts — 13 minted artifact:\* items (reference-only profiles),
sphere + talisman-of-the-sphere cross-referenced to their machines. tools/test_intelligent_items.py
13 tests, tools/test_artifacts.py 17 tests. Suite 1966 OK. UNTYPED 142 -> 155 (new Artifacts (13)
section). Untyped --check 0. Bake --check 0.

## Artifact machines (2026-12-05)

tools/artifact_machines.py: deck draw economy (announce/window/replacement/forced flips, per-card
guarded facts), staff charge economy (activation, absorption that explodes past 50, retributive
strike bands + d% breaker), hammer full-effect gates + giant death + thunderclap, book of infinite
spells paging (daily caps, condition chances, vanish), talisman crack pair
(solid-ground/purity/charge gates + touch damage), reluctant-wishes touch outcomes
(fail/success/natural 20, discard/wish/expire), orbs (attunement, keyed dominate, 3/day breath,
once-per-round powers, gold borrow + possessor dominate). intelligent_items.dominance_consequences
parses the demands/harsher-measures bullet lists. tools/test_artifact_machines.py 16 tests. Suite
1982 OK. All --checks 0. Per-artifact machine work from the audit's §7 list: complete.

## Vocabulary batch: generic grant vocabularies + ioun stones, cloak, belt, robe, golem manuals (2026-12-06)

tools/vocab_items.py links the vocabulary-batch items; derived_stats gains the `wearerGate`
(notRaceId, casterTradition) grant gate, the feat-grant ride through featEffectsByFeatId, and the
itemGrantFacts block (sustenance, regeneration with sources, casterLevelBonus, spellAbsorption rows,
immunities + webMovement, grantedLanguages, grantedTraits). Typed: the clear/iridescent spindles
(sustenance), pearly white spindle (regeneration, only damage taken while used), dark blue rhomboid
(Alertness via the feat catalog), orange prism (+1 caster level), the pale lavender and
lavender-and-green ellipsoids (spell absorption with the 20/50 burn-out clocks, readied action, no
empowering), the cloak of arachnida (continuous climb-movement row + web-entrapment immunity +
half-speed web movement + 1/day web command word + conditional spider-poison luck bonus), the belt
of dwarvenkind (Dwarven language for any wearer; darkvision/stonecunning/Con/resistance saves behind
the notRaceId gate; the Charisma table as a fact), the robe of the archmagi (arcane-tradition-gated
AC/SR/saves/ cl-check rows + the six-case misalignment profile), and the five golem manuals
(craftingContext profiles). The vibrant purple prism stays reference (spell storing awaits the
shared store/expend machine). UNTYPED 155 → 140 (wondrous 108 → 93). tools/test_vocab_items.py 21
tests. Suite 2003 OK. All --checks 0.

## Month convention resolved: marble elephant + goat of travail animate (2026-12-06)

pending-rules.md's month row resolved: a campaign month is a fixed 30-day span
(`gameSeconds // 2,592,000` = `day//30`; deterministic, no DM input). Monthly item budgets count
uses recorded in the current month; each use ages out entirely at the boundary.
`tools/item_summons.py` implements it (`_live_month_uses`; receipts carry windowUnit + monthIndex).
The marble elephant typed in `tools/wondrous_items.py` (4/month, 24 h cap, elephant resolves in
companions.creaturesById) and the goat of travail unblocked (1/month, 12 h cap, nightmare stats stay
caller-supplied). tools/test_item_summons.py 17 tests (month cap, boundary frees, month-end use
doesn't carry, backwards-clock refusal). UNTYPED 140 → 139 (wondrous 93 → 92). Suite 2003 OK. All
--checks 0.

## Prayer beads typed: strand inventory + bead machine (2026-12-06)

tools/prayer_beads.py types the three strands with their bead inventories and the activation
machine. Recon resolved the queued "type karma/summons/wind walk first": every bead-castable spell
is already typed (bless, cure serious wounds, remove blindness/deafness, remove disease, chaos
hammer, holy smite, order's wrath, unholy blight, wind walk) — karma and summons are item effects,
not spells; the stale family note dropped. The machine: the strand-wide reveal gate (owner casts a
divine spell while owning), spell-trigger beads ride the shared apply_spell machinery at a
caller-confirmed caster level (bless expiry from the catalog; instantaneous cures/smites deliver
caller-side like scrolls; dice spells need a roll function), karma returns a caster-level-bonus +4
pair with a 10-minute expiry the sheet consumes into itemGrantFacts, and the summons bead works once
ever (bead flips nonmagical, strand keeps working; the receipt carries the day-long emissary window
and the deity's punishment note). Per-bead once-per-day windows track the campaign day. Profiles
carry the removed-bead-loses-power rule and the price deductions. tools/test_prayer_beads.py 14
tests. UNTYPED 139 → 136 (wondrous 92 → 89). Suite 2020 OK. All --checks 0.

## Flight/glamer items typed: wings of flying + hat of disguise (2026-12-06)

The flight-item slice resolved to two typings: wings of flying (at-will fly; per-activation cap =
the fly spell duration at the item's CL 10th = 10 minutes, per the boots-of-levitation precedent; no
daily cap stated, none invented) and the hat of disguise (at-will disguise self at the CL 1st cap =
10 minutes). Slippers and the three transcribed carpet sizes were already typed. The horseshoes pair
awaits the mount-footwear relation (new CANON-AUDIT decision 6) and the 6-ft-by-9-ft carpet keeps
its stay until a source carries the capacity row. Pinned: cap refusals, catalog expiry, sheet
consumption (fly's aerial mode; appearance-glamer). UNTYPED 136 → 134 (wondrous 89 → 87). Suite 2020
OK. All --checks 0.

## Mount-slot relation resolved: horseshoes type + tack slots (2026-12-06)

Decision 6 resolved per the ruling: equipmentSlots gains mountSlotIds (hooves, barding, saddle,
bridle, harness, yoke, vehicle), each claimable only by an actor recorded as a mount in the ledger
(saddlebags precedent generalized). Corpus tack stamps on: saddles + saddlebags → saddle, bit &
bridle → bridle, yoke → yoke, 14 pulled vehicles → vehicle. The horseshoes of speed (+30 ft
enhancement, jumping distances proportionally) and horseshoes of a zephyr (4-inch no-touch travel,
no tracks) type on hooves with mountWearerProfile caller-applied facts (mounts are world state). The
"+8 ability-check bonus" audit question closed: no such row exists; the ability-check op stays
generic. tools/test_wondrous_powers_2.py 15 tests (hooves gate both ways, stamps, profile facts).
UNTYPED 134 → 132 (wondrous 87 → 85). Suite 2022 OK. All --checks 0.

## Ring/rod remainder: both families close (2026-12-06)

Largest-batch-first ruling: the last sixteen command rings type on the family baseline
(standard-action command word that does not provoke) and the last eleven rods type with the day's
ruling — prose-stated actions ride verbatim, physical manipulations (touches, button pushes, the
pointed ray) default to a move action. Rings: payload grants (counterspell store, evasion, auto
feather-fall, force shield, pair shield-other, regeneration, sustenance, wizardry I-IV slot
doubling) and command rows (djinni calling, the ram's charged blow + door mode on the 50-charge
pool, the six shooting-stars powers, three wishes on the uses-ever limiter, x-ray vision). Rods:
absorption's passive 50-level pool, cancellation's one brittle move-action use, flailing's move
transform + 1/day free burst, flame extinguishing's standard touch + daily-renewed 10-charge pool,
lordly might (fear standard verbatim; hold person and vampiric touch on move; five button forms on
move), negation's move-action ray 3/day, python's standard throw + full-round revert, rulership's
standard activation + 500-minute consumable pool, security's standard activation on the
once-per-week window, viper's caller-confirmed serpent head, withering's move-action touch. Engine:
commandWordPowers rows resolve action/chargePool/chargeCost/usesEver with a payload fallback; item
state tracks remainingCharges and usesEverUsed (depletion flips nonmagical). Stays: four
elemental-command compositions, three spell-storing rings (store/expend machine shared with the
vibrant purple ioun prism). tools/test_ring_rod_remainder.py 19 tests. UNTYPED 132 → 105 (wondrous
85, rings 7, rods 0, artifacts 13). Suite 2044 OK. All --checks 0.

## The 6-ft-by-9-ft carpet flagged broken (2026-12-06)

The owner's research closed the carpet's pursuit: the 6-ft-by-9-ft carpet of flying is a known
mistake for this edition — the canon capacity table lists exactly the three transcribed sizes, so
the market table's fourth row has no capacity/speed row and none is awaited. The item stays
reference-only with a recorded knownEditionMistake flag; the hunt-for-a-source need is retired from
the audits' next-design lists. UNTYPED 105 unchanged (carpet note now records the flag). Suite 2044
OK. All --checks 0.

## The store/expend machine: the spell-storing family closes (2026-12-06)

The three spell-storing rings (minor 3 / normal 5 / major 10 spell levels) and the vibrant purple
ioun prism type on the shared store/expend machine (tools/spell_storing.py). store_spell records a
stored spell at the minimum caster level needed to cast it (lowest class-list level; metamagic at
the modified level with feat provenance) within capacity; the storing cast or scroll is expended
caller-side. cast_stored_spell gates on the wearer (anyone for the orbiting prism, confirmed per
activation), resolves the activation as the stored spell's casting time with a minimum of 1 standard
action (longer casting times confirm caller-side), applies the typed effects at the stored level
componentless (no components/XP, no ASF), and expends the stored spell on use. The rings and prism
leave the stays: UNTYPED 105 → 101 (wondrous 84, rings 4, artifacts 13). tools/test_spell_storing.py
13 tests. Suite 2057 OK. All --checks 0.

## The scabbard of keen edges' cross-item blade relation (2026-12-06)

The last recorded cross-item need lands as a runtime machine (tools/blade_relations.py, 11 tests) on
the already-typed scabbard. The definition gains a bladeProfile (typed keen-edge spell at CL 5th,
3/day on the commandWordPowers row's usage slot, fits text, piercing/slashing gate via the weapon's
typed physicalDamage ids, exotic "similar" shapes caller-confirmed). place_blade records the
one-blade relation (receipt names any replaced blade); draw_blade clears it (no after-draw clause in
the corpus entry — a live effect persists to its own expiry); command_keen_edge casts on the placed
blade with the blade's instance pinned as the effect's itemInstanceId (50 minutes; double-active
refuses with the spell system's choose-which-to-keep rule and spends no budget; the day gate resets
at the day boundary). Sheet consumption was already owned: the held weapon's threat range doubles
while the instance is live (longsword 19-20 → 17-20), never past doubled, piercing/slashing only,
reverting at expiry. UNTYPED unchanged at 101 (the scabbard never carried a stay). Suite 2068 OK.
All --checks 0.

## The crystal ball's scrying sensor (2026-12-06)

The last open design need on the item tail resolves: the five crystal balls type on the scrying
sensor machine (tools/crystal_ball.py, 12 tests). The machine rides the typed scrying spell's sensor
payload at the ball's CL 10th and the prose's DC 16: scry requires the 1-hour ritual confirmed
(caller-timed), computes the typed save modifier (knowledge/connection/other plane; none requires a
connection), and takes the caller-resolved outcome — a successful save locks the target out for 24
hours; a failed save puts a one-per-target sensor live for 10 minutes with the sensor facts and
counter tasks on the receipt. use_ball_power works the variant powers through the ball on the target
viewed while a sensor is live (see invisibility; detect thoughts DC 13; telepathy; the telepathy
ball's once-per-day suggestion DC 14; true seeing) — recorded payloads the caller adjudicates
(targets are world state). UNTYPED 101 → 96 (wondrous 79, rings 4, artifacts 13); the tail's only
recorded design need left is the four elemental-command rings' composition. Suite 2080 OK. All
--checks 0.

## The four elemental-command rings type; the ring family closes (2026-12-06)

The tail's last recorded design need resolves: all four elemental-command rings type on the
activation machine (tools/elemental_command.py, 18 tests), closing the rings family at 35 of 35. The
rings ride elementalCommandProfiles with verbatim prose guards (masquerade rows, the common 5-ft
exclusion + charm trade-off + planar-attacker bonuses + DR bypass + conversation attitudes + the -2
opposite-element save-penalty table). activate_ring binds activation to the confirmed condition and
the wearer (per-wearer reactivation); attempt_charm loses the absolute protection permanently on a
failed charm; cast_power casts the 22 per-element powers as typed spell equivalences at CL 15th on
unlimited/daily/rolling-week cadences (air resist energy pinned to electricity; wearer-targeted
powers land on the sheet as consumable active effects). The fire ring's resist energy rides the
prose's item equivalence as an activation-gated grant. The companion piece: INTEGRATION-PASS.md, the
high-priority all-machines integration pass PLANNED and held for execution per the owner's ruling.
UNTYPED 96 → 92 (rings 0). Suite 2098 OK. All --checks 0.

## Integration stages 1–2 land (2026-12-06)

Execution begins on the all-machines integration pass per the owner's go: stage 1 lands the
acquisition-to-sheet spine in `tools/test_session_scenario.py` (one ledger, one clock, one inventory
state through grant/identify, equip, the command-word ram, the spell-storing store, and the
elemental-command air ring's day and rolling-week cadences, with a typed air-walk effect consumed by
the derived sheet and expiring on the same clock; attempt-ID uniqueness, the gapless entry counter,
and the player-view allowlist pinned across all of it), and stage 2 composes the storage & custody
cluster (container nesting, the checkout loan's clock deadline and check-in, the leave-behind, the
bag/hole gate rupture, the marble-elephant month window across the fixed month boundary, the
necklace of strangulation's don-trap, and sphere contact — `annihilate_item` fixed to destroy a
container's contents with it per the rupture precedent, while the prose's larger planar rift is
recorded as caller-adjudicated and composed by no machine). Recorded seams: no stated weight on
figurines or the typed don-trap items keeps them out of every typed container, and a camp-stored
summon refuses as out of possession — conservative gates kept, not relaxed. UNTYPED-ENTRIES.md
unchanged by the pass. Suite 2101 OK. All --checks 0.

## Integration stage 3 lands (2026-12-06)

The casting-side cluster composes on one ledger: the minor ring's scroll path, the normal ring's
trigger-rule cast-out (wearer-gated, stored spell expended, componentless), a staff power's delayed
activation on the campaign clock (the immediate path's long-activation refusal, the grant stopping
at the reserved deadline, the completion debiting the charge and applying the effect at the staff's
caster level), a wand's UMD use for a track-less wielder, the Extend rod riding a real slot on the
stored spell's re-cast (rod use and slot both spent on the shared inventory, daily reset pinned),
and the UMD natural-1 24-hour lockout against the raging barbarian's barred Use Magic Device skill.
The acceptance holds: typed spell effects land on the derived sheet from three different delivery
machines — the ring's cast-out, the staff's delayed trigger use, and the wand's spell-trigger use.
Suite 2102 OK. All --checks 0.

## Integration stage 4 lands (2026-12-06)

The hostile-item cluster composes on one ledger: the intelligent item's ego and dominance contest
resolved during a command-word activation (both dominance outcomes, the demanded concessions, the
rivalry, the misalignment bands), the helm of opposite alignment's don trap with its recorded
wish/atonement removal path and the realignment through the alignment machinery, and the artifact
machines — the staff of the magi's charge economy ending in a retributive strike, the deck of many
things' announced draws with the Fool's mandatory redraw, and the orb of dragonkind attuned,
breathing, and invoking — all sharing the same clock and the same receipt space. Suite 2103 OK. All
--checks 0.

## Integration stage 5 lands; the pass completes (2026-12-06)

The final stage composes the 2026-12-06 machines on one ledger: the telepathy crystal ball's ritual
scry into the once-per-day suggestion through the live sensor, the scabbard's keen edge on the
drawn-and-wielded blade composing with Improved Critical without stacking on the sheet, the
spell-storing major holding scrying at its minimum caster level and casting out through the
confirmed longer activation, the elemental-command rings feeding air walk and stoneskin to two
sheets from their confirmed-condition activations, and the recorded mount wearing horseshoes and
saddlebags while pulling the cart through the vehicle-load resolution. All five integration stages
have now landed (\`INTEGRATION-PASS.md\`): the five substrate seams each carry their assertions,
every machine module named by the plan appears in at least one cross-machine test, and the per-stage
dated entries are recorded above. UNTYPED-ENTRIES.md unchanged by the pass. Suite 2104 OK. All
--checks 0.

## README and CANON-AUDIT refreshed (2026-12-06)

The standing documents catch up to the delivered state. CANON-AUDIT's prioritization queue records
the 2026-12-06 machine deliveries and the executed five-stage integration pass, fixes the garbled
carpet sentence in the milestone item, and corrects the coverage bullet: the spell catalog is fully
typed (611 of 611, the shadow-family and wish rows adjudicate-only by design) and 85 of 127 feats
carry no typed effects (42 do) — the stale 532/611 and 92/127 counts are gone. README's capability
rows now name the checkout-loan machine, the item machines (command words, summon items, containers,
spell storing, crystal balls, elemental command, the scabbard's blade relation), the wired curse
triggers and their transactions, and the mount-slot relation; the development-direction bullets
replace the stale item-family, spell-typing (494), and curse-trigger backlog claims with the current
tail (92 reference-only on recorded reasons), the feat-typing tail (85 of 127), and the delivered
later-source machines with the remaining rule chapters; the more-detail list links
INTEGRATION-PASS.md. README re-padded by the pinned Prettier configuration; CANON-AUDIT keeps its
established hand-wrapped layout. No code changes; the checks and the suite are unaffected.

## The reference-only reduction resumes: the elemental commanding vessels type (2026-12-06)

The owner picks the next plan: reduce the reference-only tail, starting with the elemental
commanding vessels (the slice order runs vessels → consumables → command-word instruments → storage
and scrying, with the thirteen artifacts' disposition parked until the tail reaches them). The four
vessels — bowl of commanding water elementals, brazier of commanding fire elementals, censer of
controlling air elementals, stone of controlling earth elementals — type on the new vessel machine
(tools/elemental_vessels.py, 16 tests): the consumed medium confirmed caller-side (fresh water,
fire, incense, earth — with the salt-water, brimstone, and incense-of-meditation upgrades changing
the equivalence), the summoning words' full-round action, the fixed elemental resolved from the
summon machinery's registry (companions.summonCreaturesById), the summon-monster equivalence landing
on the shared effects pipeline at the vessel's caster level (bowl and brazier 13th, censer 17th,
stone 13th), the one-at-a-time gate with its new-medium rule (the first elemental must be recorded
gone — dispelled, dismissed, slain, or its duration ending), and the stone's 1d4-round appearance
delay. UNTYPED 92 → 88 (wondrous 75, artifacts 13). Suite 2114 OK. All --checks 0.

## The consumable slice types: powders, salves, the robe of bones, the chime of interruption (2026-12-06)

The reduction's second slice lands nine items, with two owner rulings steering it. The first: the
five dusts, the salve of slipperiness, and the stone salve carried recorded stays from the earlier
phase (per-item dose counts unstated — the salve-of-slipperiness ruling), but the reduction plan
buckets them as machinery-ready; the owner resolves the conflict with the item-as-unit ruling — one
purchased item is one dose, spent whole per use exactly like the bead of force and the feather
tokens, superseding the stays. Each use confirms its mode from the item's prose through the powder
machine (tools/consumable_powders.py, 11 tests): the dust of appearance's flung 10-foot radius (as
faerie fire, blur and displacement negated, Hide –30, 5 minutes), the dust of disappearance's
touched greater invisibility (2d6 rounds confirmed, magic-undetectable, revealed by the dust of
appearance), the dust of dryness's two uses (100 gallons to a marble-sized pellet, or the
water-subtype elemental's DC 18 Fortitude destroy with 5d6 even on a success), the dust of
illusion's disguise-self glamer (2 hours, unwilling DC 11 Reflex), the dust of tracelessness's
chamber and trail (instantaneous, tracking DC +20), the salve of slipperiness's anointment (+20
competence Escape Artist, 8 hours) and floor smear (long-lasting grease), and the stone salve's two
targets (stone to flesh on the petrified, stoneskin on the living). The second ruling: asked how the
robe of bones' six undead figures could spawn without registered creatures, the owner added
UNDEAD.txt to the source corpus — the skeleton and zombie templates with their sample blocks.
tools/undead.py parses it into companions.undeadCreaturesById: the wolf skeleton and the human
commoner zombie are verbatim sample blocks; the goblin skeleton, human commoner skeleton, goblin
zombie, and wolf zombie derive from the templates' own tables applied to their base creatures, each
derivation recorded with no fabricated stat-block text. The robe machine (tools/robe_of_bones.py, 8
tests) types the detachment: only the wearer, one figure each round, two of each kind per robe, the
figure becoming a real undead that is not under the wearer's control, the spawn itself caller-side.
The chime of interruption (tools/instruments.py, 5 tests) types the strike transaction: the
once-per-10-minutes cooldown gates against the game clock, the 3-minute resonance window and its
30-foot verbal-component field (Concentration DC 15 + the spell's level) record on the receipt, the
silencing caller-side. UNTYPED 88 → 79 (wondrous 66, artifacts 13). Suite 2145 OK. All --checks 0.

## The instrument slice types: sixteen sounded and played items (2026-12-06)

The reduction's third slice lands the command-word instruments — six horns (both blasts with their
cumulative 20% explosion, fog, goodness/evil, the tritons' three functions, Valhalla's four
varieties), four pipes (haunting, pain, sewers, sounding), the drums of panic, the harp of charming,
both gems (brightness's three command words on the 50-charge pool — the free lantern light, the
1-charge ray, the 5-charge flare — and seeing's 30-rounds-per-day gaze), the eversmoking bottle
(unstopper and reseal), and the robe of scintillating colors (10 rounds per day) — all on the
existing command-word machine (tools/instruments.py, 11 tests): daily pools gate on the campaign
day, Valhalla's once-every-seven-days runs the campaign ruling's rolling seven-day window, the gem's
charges deplete to nonmagical, and each power's payload records the prose facts the caller
adjudicates from (the perform checks, the save DCs, the d% tables, Valhalla's prerequisite
consequence, the summoned barbarians' construct nature and hour limit, the fog and smoke and
rat-swarm world resolutions). No new machine: the instruments are stamps + activation tests through
speak_command_word. UNTYPED 79 → 63 (wondrous 50, artifacts 13). Suite 2156 OK. All --checks 0.

## The storage-and-scrying slice types: glove, blessed book, spoon, medallion, helm, mirror (2026-12-06)

The reduction's fourth slice lands six items across three existing machineries. The glove of storing
joins the container family — one palm compartment holding one one-hand item of at most 20 pounds,
negligible stored weight, the free-action retrieval, and the stasis facts (durations continue to
expire; the suppressed or dispelled item appears instantly) recorded on the profile, with the
held-in-the-wearing-hand gate flagged for the caller. The blessed book opens through the spellbook
machinery: spellbooks.open_blessed_book creates the book record (1,000 pages) with its own zero
materials rate, and inscribe_understood_spell now honors a per-book rate against the standard books'
transcribed 100 gp per page — the inscription day requirement unchanged. The sustaining spoon (one
gruel-filled vessel per day, feeding up to four humans), the medallion of thoughts (detect thoughts
at will), the helm of telepathy (detect thoughts and the telepathic message at will, the
once-per-day suggestion at Will DC 14), and the mirror of mental prowess (reflected thoughts at 25
feet, clairvoyant viewing onto other planes, the step-through portal — invisible, closes on return,
self-closes after 24 hours, Int-12 notice — and the once-per-week legend-lore question on the
rolling seven-day window) all stamp onto the command-word machine's pools (tools/
test_storage_scrying.py, 14 tests). The thoughts, views, portals, and gruel stay caller-side.
UNTYPED 63 → 57 (wondrous 44, artifacts 13). Suite 2165 OK. All --checks 0.

## The oddball slice types: eighteen items, the tail reaches the artifacts' doorstep (2026-12-06)

The reduction's fifth slice lands the oddballs. The talisman of the sphere flips on its typed
sphereControlProfile — the sphere machinery (specific_cursed_items.py, artifacts.py) already
consumed it; the flag was the only reference-only vestige. The command-word machine's rolling window
generalizes to any day count (window_days): the orb of storms' storm of vengeance runs once per
month on a rolling thirty days, while control weather keeps its daily pool. Stamps: the chaos
diamond (four powers, each on a 1d4-times-per-day pool the DM rolls secretly per power, the
nonchaotic negative level recorded as never-actual-loss and unrestorable), the gauntlet of rust
(daily rusting grasp + continual rust protection), the gloves of arrow snaring (snatch arrows twice
a day without prerequisites), the hand of the mage (mage hand at will), the helm of underwater
action (the lens visual and the toggled air globe), the iron bands of binding (the hurled
ranged-touch capture, DC 30 break-ruins and escape), the rope of entanglement (the 20-ft/10-ft lash,
DC 20 break free, the rope's own AC/HP/hardness body), and the scarab golembane (the standard-action
golem detection, the DR bypass). Profile and passive records: the dimensional shackles (dimensional
anchor while bound, no save, break DC 30), the phylactery of faithfulness (the pre-action alignment
awareness), the phylactery of undead turning (turning at +4 levels — the corpus carries no typed
turning engine, recorded), the periapt of wound closure (auto-stabilize at –1..–9, doubled healing,
bleeding HP negated with Con loss still applying), and the mattock/maul of the titans (weapon
equivalences, digging rates, the Str-18 gate). Two small machines: the bracelet of friends
(tools/bracelet_of_friends.py — key_charm, call_charm; the prose-pinned standard actions, the
willing/same-plane confirmations, the keyed caller knowledge, the consumed charm) and the deck of
illusions (tools/deck_of_illusions.py — draw_card, blank_card over the verbatim 34-card table with
its leashed, obedient figments). UNTYPED 57 → 39 (wondrous 26, artifacts 13). Suite 2186 OK. All
--checks 0.

## The wearable slice types: thirteen items, the wondrous tail reaches 13 (2026-12-06)

The reduction's sixth slice lands the wearables and small instruments, leaving the wondrous tail at
13 — one artifact per remaining wondrous item. The passives: the monk's belt (AC and unarmed damage
as a monk five levels higher, non-monks get 5th level, Stunning Fist +1/day), the greater and lesser
archery bracers (any-bow proficiency; the already-proficient wearer gains +2/+1 and +1/0 competence,
both bracers worn), the darkskull (the unhallow area emanation with no fixed spell effect), and the
druid's vestment (+1 wild shape use per day). The profiles: the hand of glory (one ring finger
benefiting as if worn, outside the two-ring limit, necklace space) and the ring gates (the pair's
same-plane/100-mile gate, 100 lb per day, the escape-artist passage, the entry/exit sides). The
pooled activations: the cloak of etherealness (the dismissible ethereal-jaunt toggle on a
10-minutes-per-day pool), the eyes of charming (charm person gaze, DC 16 or 10 with one lens), the
eyes of doom (the doom gaze with its standard-action exception, the both-lenses continual
deathwatch, and the fear gaze on a payload-recorded once-per-week window), the eyes of petrification
(the Fortitude-DC 19 gaze on a 10-rounds-per-day pool — the earlier recorded stay superseded), the
lyre of building (the once-per-day protection song and the once-per-week construction strum with its
DC 18 Perform gate), and the mask of the skull (the once-per-day fly-out after an hour worn, the
finger-of-death save, the 3d6+13 saved effect, the mask's own body). UNTYPED 39 → 26 (wondrous 13,
artifacts 13). Suite 2200 OK. All --checks 0.

## The big-machine slice types: ten items, the wondrous tail is three recorded stays (2026-12-06)

The reduction's seventh slice lands the big-machine wondrous items on three new machines and a stamp
batch. The iron flask machine (tools/iron_flask.py, 6 tests): capture_creature confirms the DC 19
Will failure, gates the once-per-day command word on the campaign day, holds one captive, records
the second attempt's +2 save bonus and hostility (and refuses a second attempt without the prior
captive), and free_creature frees with or without the command word (the forced 1-hour service or the
natural inclinations recorded); the verbatim 25-row d% contents table rides the profile. The cube of
force machine (tools/cube_of_force.py, 5 tests): the 36-charge pool renews each campaign day,
pressing a face drains its per-minute cost and records the speed cap, face 6 or the active face
deactivates free, drain_charges records damage and spell drains against the pool, and a still-active
screen honestly persists across a day boundary. The mirror of life trapping machine
(tools/mirror_life_trapping.py, 4 tests): trap_creature records the confirmed save into a cell
(constructs, undead, and nonliving matter refused; the unaware-100%/aware-50% reflection chances
recorded; equipment left behind), call_prisoner brings the powerless reflection to the surface,
free_prisoner empties the cell. Stamps: the robe of stars (astral travel, six +5 shuriken on a
uses-ever pool with granted proficiency, the +1 luck saves passive), the helm of brilliance (four
gem pools of 10/20/30/40 with their spells, the undead light, the flaming weapon, fire resistance
30, the magical-fire overload detonation recorded), the mirror of opposition (the 4-per-day toggle
whose duplicate resolves caller-side), the cubic gate (open/close/twice-press transport with the
10%-per-minute outsider chance and the DC 23 saves), the cube of frost resistance (the toggle with
its 50-point collapse lockout and 100-point destruction), the well of many worlds (the two-way
random-destination profile), and the apparatus of the crab (the vehicle frame: hp 200, hardness 15,
AC 20, the pincers, ten unlabeled levers resolved caller-side). UNTYPED 26 → 16: three wondrous
recorded stays (the flagged 6-ft-by-9-ft carpet row, universal solvent, the unguent of timelessness)
and the thirteen artifacts, whose typing the owner now directs — type where machinery exists, build
new machines where needed, another integration pass afterwards if needs be. Suite 2221 OK. All
--checks 0.

## The first artifact slice types six: book, deck, orbs, mace, Shadowstaff, shield (2026-12-06)

The artifacts phase began under the owner's ruling — type where machinery exists, build new machines
where needed, another integration pass afterwards if needs be. Three new artifact machines. The book
of infinite spells (tools/book_of_infinite_spells.py, 5 tests): materialize_book records the rolled
1d8+22 count and the page the book opens to; cast_open_page casts the opened spell on the daily
budget — one cast, four when the spell is on the owner's class list — with the scroll-equivalence
action and provocation confirmed and the condition's page-turn chance (10/20/25/30) in the receipt;
turn_page advances the one-way ledger only after a cast, and the last page vanishes the book. The
deck of many things (tools/deck_of_many_things.py, 4 tests): announce_draw fixes the allotment
before any card leaves the pack; draw_card enforces the one-hour window, replaces every card except
the discarded jester and fool, adds the fool's forced draw beyond the announcement, and elects the
jester's two additional cards; each receipt carries the verbatim plaque row and effect for
caller-side adjudication. The orbs of dragonkind (tools/orbs_of_dragonkind.py, 4 tests): key_orb
binds the instance to one of the ten varieties; use_breath_weapon spends the keyed dragon's three
daily breaths; dominate_dragon records the DC 25 Will failure (spell resistance useless, 500 feet,
dominate monster); invoke_orb_power gates the individual power to once per round on the 6-second
clock. Stamps: the saint's mace (the +5 heavy-mace weapon record with holy, axiomatic, and
disruption; searing light at will, CL 20), the Shadowstaff (four pooled powers — summon shadows
3/day of 2d4 immune to turning, the monthly nightcrawler, shadow form 3/day, shadow bolt 3/day of
10d6 cold at 100 feet — and the +4 AC/Reflex shadowy wielder with the -2
bright-light-or-absolute-darkness penalty), and the shield of the sun (the 20th-level Wisdom-20
paladin casting cumulative with the wielder's own, SR 15, the first 10 points of any energy attack
absorbed, the no-save yearly quest, and the four negative levels that stay while the shield is in
hand and vanish when it is stowed). UNTYPED 16 → 10: three wondrous recorded stays and seven
artifacts (hammer of thunderbolts, philosopher's stone, staff of the magi, the three talismans,
moaning diamond) await the new-machine slices. Suite 2238 OK. All --checks 0.

## The second artifact slice types seven: the machine-backed tail closes (2026-12-06)

A correction first: the first artifact slice had rebuilt three machines the repo already owned —
tools/artifact_machines.py (the 2026-12-05 artifact append) already implements the deck of many
things' announced-draw economy with verbatim-guarded card facts, the staff of the magi's charge
economy (activate_staff_power, absorb_spell_levels, retributive_strike), the hammer of thunderbolts'
full-effect gates and thunderclap, the book of infinite spells' one-way paging, the talismans'
flaming crack and touch damage, and the orbs of dragonkind's keyed powers including the gold orbs'
borrowing. Those duplicates (book_of_infinite_spells, deck_of_many_things, orbs_of_dragonkind) were
removed; the item layer now carries machine pointers instead, and the saint's mace, the Shadowstaff,
and the shield of the sun — which have no engine machine — keep the item-layer pooled powers and
passive records.

The second slice types the remaining seven. The staff of the magi, the hammer of thunderbolts, and
the three talismans ride the existing artifact machines (machine pointers on the item and the
record). Two machines were built where none existed. The philosopher's stone
(tools/philosophers_stone.py, 3 tests): break_open records the break DC 20 success, opens the
cavity, and starts the 24-hour potency window; transmute converts iron to silver (up to 5,000
pounds) or lead to gold (up to 1,000 pounds) for an arcane spellcaster within the window;
harvest_oil_of_life mixes the quicksilver with a cure potion into the true resurrection oil. The
Moaning Diamond (tools/moaning_diamond.py, 4 tests): reshape_stone spends the three-per-day
stone-shape pool (5,000 cubic feet, caller-side); summon_elemental fills the single
elder-earth-elemental slot (maximum hit points, serves until slain); record_elemental_slain opens
the 24-hour refractory window. UNTYPED 10 → 3: the reference-only tail is now exactly the three
wondrous recorded stays — the flagged 6-ft-by-9-ft carpet row, universal solvent, the unguent of
timelessness — and every named item in the corpus is typed. Suite 2234 OK. All --checks 0.

## The artifact integration pass: the mace and the Shadowstaff get machines (2026-12-06)

The owner's artifacts ruling called for another integration pass afterwards if needs be, and it was
needed: the artifact family has no command-word activation policy in the activation table (by design
— the family's own workflow is tools/artifact_machines.py), so the saint's mace and the Shadowstaff
item-layer commandWordPowers from the first artifact slice were unreachable dead data. Two machines
were added to tools/artifact_machines.py: project_searing_light (the mace's at-will searing light,
caster level 20th, receipt caller-side) and use_shadowstaff_power (the four powers on their honest
ledgers — summon shadows, shadow form, and shadow bolt each three per day, the nightcrawler
nightshade once per month on the campaign's 30-day months keyed from the campaign seconds; the
caller rolls the 2d4 shadows and the bolt's ray). The item layer dropped the dead powers and carries
machine pointers instead (the shield of the sun keeps its passive records — its effects are
wielder-side conditionals, no machine). Tests: test_artifacts_1 pins the pointers and the verbatim
power texts; test_artifacts_2 exercises the six new machine transactions (the daily pools, the
monthly window, the at-will receipt). UNTYPED stays 3 (the wondrous recorded stays). Suite 2238 OK.
All --checks 0.

## The feat tail begins: the eight item-creation feats type on creation machines (2026-12-06)

The feat-typing tail (85 feats with no typed effects) began under the owner's rulings: the
item-creation feats first, new machines where needed, and machine-consumed feats flip to typed with
a pointer naming the consuming function. The eight creation feats (Brew Potion, Scribe Scroll, Craft
Wand, Craft Rod, Craft Staff, Forge Ring, Craft Wondrous Item, Craft Magic Arms and Armor) flip to
automation='partial' with machine pointers. Craft Magic Arms and Armor rides the existing
crafting-job machinery (recipes magic-weapon / magic-armor-shield) unchanged. The other seven ride a
new sibling machine, tools/item_creation_jobs.py: quote_creation prices the potion, scroll, and wand
from their feats' verbatim formulas (spell level x caster level x 50/25/750 gp) and the rod, staff,
ring, and wondrous from creationPricingById — assembled from the accessory and wondrous tables'
already-joined rows (484 priced items), the wondrous rows carrying the market-vs-base assumption the
start transaction confirms. start_creation_job enforces the single-job discipline shared with the
crafting machinery, the feat prerequisite caster levels, spell knowledge, the level caps (potions
3rd, wands 4th), the potion creature-targeting confirmation, the chosen caster level's ceiling,
supplies paid from the purse, and the XP paid at the beginning; work and abandonment are the
crafting-job module's own; completion materializes the catalog item into the creator's possession,
wands and staffs with their 50 creation charges. A fractional days figure quotes the whole-day
ceiling plus the final day's remaining hours and fails closed until the caller confirms the partial
day. The mend path (ring, wondrous, arms and armor: half XP, half materials, half time) is
quote-only — the engine carries no broken-item state. The audit's featsWithoutTypedEffects metric
now counts automation=='reference' (the machine-pointer ruling), so the tail reads 77 after this
slice. UNTYPED-ENTRIES.md stays at the three wondrous recorded stays. Suite 2258 OK. All --checks 0.

Sandbox note: the recycle dropped the sandbox-local tools/**init**.py that made
`unittest discover -s tools` import the tests in package mode; the suite runs with
`python -m unittest discover -s tools -t .` (top level = the repository root), and the untracked
tools/**init**.py stays out of Git per the standing rule.

## The machine-consumed feats flip: twenty-four pointers, the feat tail reads 53 (2026-12-06)

Slice two of the feat tail: the feats the typed machinery already consumes flip to
automation='partial' with a pointer naming the consuming function (tools/feat_machines.py owns the
flip table, fail-closed on already-typed or missing records). The ten metamagic feats (empower,
enlarge, extend, heighten, improved metamagic, maximize, quicken, silent, still, widen) point at
spellcasting.metamagic_catalog — the slot increases are regex-verified against each feat's own
prose, quicken's free-action/once-per-round economy is consumed by game_time.schedule_cast, and
improved metamagic's reduction by plan_cast. The three weapon proficiencies point at
feat_grants.weapon_proficiency_grants over the records' weaponProficiencyGrant stamps — and
simple-weapon-proficiency now carries the grant stamp its prose states ("You make attack rolls with
simple weapons normally"; druids, monks, rogues, and wizards are the characters who need the feat),
joining martial and exotic. The five armor/shield proficiencies point at derived_stats' proficiency
waivers; improved-critical's doubled threat range and rapid-reload's per-crossbow actions point at
their record stamps; spell-mastery's intelligence-scaled choice and familiar-spell's daily familiar
casting point at their selection grants; improved-spell-capacity's extra slot and spell-knowledge's
two learned spells point at the epic casting-feat machines (epic_slot_grants / epic_known_levels).
The audit's feat count reads 53 (was 77): the remaining feats are the sheet-facing families —
maneuvers, ranged, mounted, class-support — awaiting their slices. Suite 2269 OK. All --checks 0.

## The proficiency redundancy gate: no double-dipping, and the simple-grant crash fix (2026-12-06)

The double-proficiency question probed the numeric layer first and found it already sound:
derived_stats unions the per-weapon feat grants with the class/race proficiencies into one set (a
drow fighter's rapier line credits exactly one proficiency breakdown entry with the redundant
martial-weapon-proficiency pick present or absent), and weapon_fit's nonproficiency penalty is
binary per weapon line, so no double credit or doubled –4 can arise. The real gap was at selection
time: nothing refused a proficiency feat whose grant the character already holds, and a DM-confirmed
redundant take would spend the feat for nothing. check_feat_selection now carries the redundancy
gate: martial and exotic weapon-proficiency fail with "You are already proficient with <weapon>"
when the chosen weapon is already held (the drow's racial rapier refuses martial-weapon-proficiency
with the rapier), and simple-weapon-proficiency — whose prose grants the whole category — fails only
when every catalogue simple weapon is already held (the fighter's class grant covers it; the drow's
three racial weapons do not). Owned picks contribute their own grants, so a take is redundant
against prior takes as well as class/race grants; unknown proficiency facts stay review, never
silent passes, and record_level_choices raises on the ineligible pick with or without DM
confirmation. feature_snapshot builds the weaponCatalogByCategory map the whole-category test reads.
The probe also caught a live crash: owning simple-weapon-proficiency raised ValueError in
feat_grants.weapon_proficiency_grants, which demanded a weaponId choice the choiceless category
grant never has — it now expands the grant's whole category (per-weapon picks still fail closed on
malformed or cross-category choices). Suite 2271 OK. All --checks 0.

## The opposed maneuver machines: the eight Improved feats type on the attempt engine (2026-12-06)

Slice three of the feat tail: the opposed melee maneuvers land as an attempt engine
(tools/combat_maneuvers.py) over the SPECIAL ATTACKS.txt skeleton. Each resolver computes every
side's modifier stack from confirmed facts and resolves the outcome from caller-rolled d20s — dice,
table-facing choices, and movement limits stay caller-side, an illegal attempt raises (a bull rush
against a target two sizes larger, feinting at a nonintelligent creature, sundering with the wrong
weapon, disarming spiked gauntlets), and an attempt whose outcome depends on an undetermined table
fact returns a needs-review receipt that keeps the computed stack. Bull rush and overrun share the
±4 per-size-category Strength check with the +4 stability bonus (more than two legs); trip uses the
same check against the defender's better of Dexterity or Strength, with the touch attack, the
armed-only provocation (Improved Trip or Improved Unarmed Strike removes it; a weapon trip never
provokes and may drop the weapon to dodge the counter-trip), the mounted Ride substitution, and
Improved Trip's immediate follow-up attack; disarm and sunder are opposed attack rolls with the
two-handed +4 and light –4 grip modifiers and the +4-per-size-difference bonus (spiked gauntlets
cannot be disarmed, a locked gauntlet adds +10, the defender's attack of opportunity interrupts a
disarm that wounds, the disarm's counter and the overrun's counter-knockdown resolve with size-only
modifiers, and sunder applies the hardness and hit-point table with per-size scaling); feint is
Bluff against Sense Motive plus base attack with the –4 nonhumanoid and –8 animal-Intelligence
penalties and Impossible against nonintelligent creatures; the grapple start uses the special size
column (Fine –16 ... Colossal +16) after the touch attack, auto-grabbing an already-grappling
target. The eight Improved feats carry their verbatim benefits as maneuverGrant and
unarmedStrikeGrant stamps (feat_selection.MANEUVER_GRANTS) and flip to pointers naming the consuming
resolvers; the tail reads 45 of 127. The owner pinned the feat bugcheck sweep: once the
transcription closes, every typed feat machine is re-probed end to end rather than trusting each
slice's own tests. Suite 2300 OK. All --checks 0.

## The ranged and mounted machines: nine ranged feats and five mounted feats type (2026-12-06)

Slice four of the feat tail: the ranged and mounted families land. The ranged plan machines
(tools/ranged_attacks.py) classify each catalogue weapon's delivery from WEAPONS.txt's Thrown
Weapons and Projectile Weapons prose lists (the comma-name variants reorder to the prose's word
order; a melee weapon without a range increment can still be hurled as an improvised throw at 10
feet and –4), then plan the attacks: Far Shot's 1-1/2 projectile and doubled thrown increment
multipliers, Precise Shot's into-melee –4 removal, Improved Precise Shot's cover/concealment
ignoring below total plus the chosen-grappled-opponent strike, Rapid Shot's full-attack extra roll
at –2 across the round, Manyshot's 30-foot two-to-four-arrow single-roll volley (–4, –2 per arrow
after the second; resistances per arrow, precision once), Shot on the Run's move-before-and-after
attack action within speed, Deflect Arrows' once-per-round no-action reaction (free hand, aware, not
flat-footed; massive weapons and spell effects refused), Snatch Arrows' catch with the
throw-back-or-keep choice, and Quick Draw's free draw with full-rate throwing. The mounted feats
ride the encounter machinery: Mounted Combat's Ride reaction negates a mount hit once per round when
the result exceeds the attack roll (the result becomes the mount's effective AC),
mounted_attack_context consumes Mounted Archery's halved double-move/run ranged penalty and Spirited
Charge's doubled melee (tripled lance) charge damage, ride_by_charge splits the charge into two
straight-line legs within double mounted speed with no attack of opportunity from the attacked
opponent, and Trample bridges into the overrun engine — a mounted overrun may not be avoided, and
the mount may hoof-attack a knocked-down target at the prone +4. The tail reads 31 of 127. Suite
2321 OK. All --checks 0.

## The attack trades: the declared trade machines and the existing two-weapon machinery (2026-12-06)

Slice five of the feat tail, split per the owner's ruling: the declared attack trades get their own
slice before the class-support oddballs. The new machines (tools/attack_trades.py) resolve the
trades the prose caps: Power Attack's BAB-capped subtraction doubled on two-handed grips, nothing on
light weapons (unarmed strikes and natural weapons excepted, the penalty applying either way) and
lasting until the attacker's next turn; Combat Expertise's –5/BAB-capped attack penalty into the
same dodge bonus to AC until the next action; the Cleave pair's extra same-weapon, same-bonus attack
on a drop (once per round with no 5-foot step before it, unlimited for Great Cleave; the
mighty-cleaving weapon trait keys on owning cleave); Whirlwind Attack's full-round
one-attack-per-opponent sweep that forfeits every bonus or extra attack; Spring Attack's
5-feet-each-side move-attack-move within speed, immune to the attacked defender's attack of
opportunity and blocked in heavy armor; and Mobility's stacking +4 dodge bonus against
movement-caused attacks of opportunity, lost when Dexterity is denied. Weapon Finesse integrates
into the derived sheet (finesse_applies consumed at the melee attack lines): a light weapon, rapier,
whip, or spiked chain made for the wielder's size swaps Strength for Dexterity, and a carried
shield's armor check penalty still applies to the attack roll — natural weapons are always
considered light. Four feats already ride existing machines and flip with pointers:
two_weapon_routine's baked penalty table (–4/–4 with the feat) carries Two-Weapon Fighting with
Improved's second off-hand attack at –5 and Greater's third at –10, and derived_stats' shield-bash
suppression is exactly what Improved Shield Bash exists to skip. The tail reads 19 of 127. Suite
2335 OK. All --checks 0.

## The class-support and oddball machines: the feat transcription closes at 127 of 127 (2026-12-06)

The final transcription slice closes the tail at zero. Track and Leadership parse their tables from
the feats' own baked prose with guards (the surface DCs and the pace, size, and condition modifiers;
the leadership score, cohort level capped by the two-levels-below rule, and the follower counts
through score 25+), terrifying_rage_context states the aura's opposed Will-vs-Intimidate shape with
the HD bands and the 4d6 duration, great_smiting_damage ladders the smite multiplier per take (two
doublings equal a tripling), improved_turning raises the machinery's own effective turning level by
one (failing closed without the ability), planar_turning_facts carries the outsider-as-undead
channel with turn resistance at half spell resistance, the stacking +1 feats (favored enemy, sneak
attack, and stunning fist's +2 DC per take inside the existing profile) and the counterspell plan,
lasting inspiration's x10 post-song durations, natural spell's wild-shape casting gate,
multiattack's –2 secondary penalty, and the flyby/wingover aerial patterns complete the new machines
in tools/feat_oddballs.py; improved-elemental-wild-shape expands the wild-shape plan and form
transaction in place; eschew-materials, improved-familiar, and improved-natural-attack point at the
machinery that already consumed them. The audit's feat count reads 0 of 127. The feat bugcheck sweep
— pinned by the owner at the transcription's start — now runs across every typed feat machine. Suite
2354 OK. All --checks 0.

## The feat bugcheck sweep closes the transcription (2026-12-06)

The sweep pinned at the transcription's start has run across every typed feat machine family,
composed end to end through the real entry points: creation jobs into custody, the proficiency gates
and grants, finesse and the two-weapon routine's penalty table, the metamagic catalog through
plan_cast (including improved-metamagic's shave and extend's finite-duration gate), the declared
trades, the cleave and whirlwind chains, dodge and mobility's denied-Dex loss, the ranged family's
gates and ladders, the opposed maneuver stamps with Improved Trip's free attack and the unarmed
profile, the sheet feats (focus, specialization, improved critical's doubled 19–20, toughness,
saves, initiative, alertness), Spell Mastery and Eschew Materials' gates, the mounted family
(negation, ride-by, spirited charge's lance tripling, mounted archery's halved penalty, rapid
reload), and the registry union: 77 machines, 85 machine stamps, and the effect rows cover all 127
feats with zero reference automation. The sweep corrected seven of its own probe expectations
against the engine and found no engine defect. Suite 2354 OK. All --checks 0.

## The corpus audit stands alone; the source file joins the repository (2026-12-07)

PR 26 landed the branch's missing twelve commits on main; the two main-side commits resolved (the
UNDEAD upload was the un-normalized twin of the branch's own file; the artifact-text deletion was
already the branch's). The operational cleanup followed: the owner-supplied INTELLIGENT &
ARTIFACTS.txt became a tracked file (owner direction), ending the fresh-checkout bake breakage; the
SRD mirror dependency was removed entirely — srd_audit re-tooled as the corpus's structural intake
gate over its own 181 blocks, the mount tests re-pointed, thirty-one mirror tests replaced by ten
self-contained ones; the wedge-incident quarantine (stash, patch, quarantine directory) cleared once
the reconstruction proved byte-identical to the branch. Suite 2323 OK. Bake --check 0. Corpus audit
--check 0.

## The XP ledger closes the crafting hole; the epic rate bounds the epic stacks (2026-12-07)

The owner ruled on the exploit hunt: the XP ledger became real enforcement (the crafting machines
take the creator's XP and level and refuse de-leveling payments; the boolean is gone), the epic take
rate caps the three stacking machines, and the level-21 epic floor was verified pre-existing and
locked with behavioral tests. The hunt's report (EXPLOIT-FINDINGS.md, now tracked) carries the full
decisions; the hireling economy and the combat-composition enforcement queue as deferred rules. A
mid-turn sandbox recycle re-restored the stale base state; recovery preserved the session's edits
and the worktree was verified clean before the commit. Suite 2330 OK. All --checks 0.

## The campaign scenario binds the ledgers end to end (2026-12-07)

tools/test_campaign_scenario.py plays the long-horizon campaign the owner asked for before new
implementations: feats, advancement and the award cap, ledger-enforced crafting with
caller-committed debits, the sale economy, combat on the clock, energy drain into two Restoration
castings. The engine held at every seam; the pass's two surprises were the scenario's own
assumptions, each verified against the corpus (Restoration's no-XP-cost text; the 24-hour drain-save
window and the one-level-per-casting limit). Suite 2332 OK. All --checks 0.

## The combat corpus rejoins the repository (2026-12-07)

The uploaded combat trio had blocked the sandbox's clone-restore (stale workspace copies at paths
the updated main tracks); the owner deleted the files from main and the workspace, the branch
fast-forwarded to the deletion tip, and the trio were recovered from the upload commit and
canon-formatted (trailing spaces before tabs cleaned, LF endings). The bake re-types the sources
manifest with the three new reference entries; no rule data changes. Suite 2332 OK. All --checks 0.

## The actions table answers the provocation and flat-footed rulings (2026-12-07)

The 2026-12-04 fail-closed markers retire against the owner's transcribed canon: scroll plans
surface provokes true with the defensive-activation DC; command-word policies across armor, shield,
weapon, wondrous, and rod type provokes false with the table anchor (the wondrous/rod blocker
narrows to the action, whose per-item prose requirement stays); the Combat Reflexes row loses its
unanchored flat-footed exception and the AoO gate returns 0 while flat-footed. Rod rows already
typed their actions, so the rods' refusal test becomes an assertion that a row plus the table plan
without caller confirmation. Suite 2332 OK. All --checks 0.

## The encounter clock enforces the transcribed action economy (2026-12-07)

The F7 slice adds the per-actor round ledger to the encounter: swift/immediate/five-foot-step
enforcement with quickened casts spending the swift, declared movement gating the step, and
once-per-round claims replacing caller-trust state; the bake types Table: Actions in Combat into the
combat action index and lifts five-foot-step and withdraw from the untyped pin. Fourteen composition
tests join test_game_time.py; the suite counts 2346. Suite 2346 OK. All --checks 0.

## The plan machines route through the composition layer (2026-12-07)

tools/combat_composition.py binds Manyshot, Rapid Shot, Whirlwind Attack, Cleave, Deflect Arrows,
and Snatch Arrows to the encounter clock: declared actions spend on the turn, once-per-round uses
live on the round ledger, and the pure machines keep their declared-trade fallback. Fourteen routing
tests join tools/test_combat_composition.py; the suite counts 2360. Suite 2360 OK. All --checks 0.

## Attacks of opportunity spend on the round ledger (2026-12-07)

record_opportunity_spend joins the encounter: the allowance stays caller-computed, the ledger
polices the count, the flat-footed refusal, and the per-opponent movement deduplication; the typed
attack-of-opportunity row carries the allowance anchors. Eight ledger tests join test_game_time.py;
the suite counts 2368. Suite 2368 OK. All --checks 0.

## Tactical movement joins the canon (2026-12-07)

TACTICAL MOVEMENT.txt lands through the generic intake (sources manifest and canon reference index,
no rule data changes); the pasted injury text is ruled a duplicate from another printing and the
repository's INJURY AND DEATH.txt stays canon with the owner's explicit call. Suite 2360 OK. All
--checks 0.

## Movement and travel joins the canon (2026-12-07)

MOVEMENT & TRAVEL.txt lands through the generic intake under the owner's chosen file name (title
line verbatim "MOVEMENT AND TRAVEL"); the deduplication check found none of its seven tables in the
corpus, no machinery consumes it yet, and the carrying-capacity formula helper keeps its
computed-numbers anchor. Suite 2368 OK. All --checks 0.

## Encounter membership gates custody (2026-12-07)

The owner rules the initiative roster the membership, immutable per encounter, and custody
availability fail-closed: tools/encounter_membership.py derives the blockers and the generic
activation machines (command word, scroll, potion, wand and staff) refuse at plan and commit, with
the caller's remote-custody confirmation the only exception and the machines' own position gates
composing unchanged. Twelve tests join tools/test_encounter_membership.py; the suite counts 2380.
Suite 2380 OK. All --checks 0.

## Vital statistics joins the canon (2026-12-07)

VITAL STATISTICS.txt lands through the generic intake (starting ages, aging effects, height and
weight); the deduplication check found none of its tables in the corpus and RACES.txt's prose stays
as description. Suite 2380 OK. All --checks 0.

## The membership sweep reaches the artifact machines (2026-12-07)

require_encounter_custody joins encounter_membership.py and the thirteen encounter-taking artifact
machines thread it through their shared turn guard with the remote-custody confirmation; the delayed
activations and the use-activated guard record why no gate applies. Six tests join the membership
suite; the suite counts 2386. Suite 2386 OK. All --checks 0.

## The hireling wages join the canon (2026-12-07)

HIRELINGS.txt lands through the generic intake (the daily-wage table, verbatim); the danger-pay,
follower-versus-hireling, and NPC-class decisions stay pinned for later per the owner. Suite 2386
OK. All --checks 0.

## The hardening pass closes the ledger's non-member holes (2026-12-07)

The three round-ledger entry points refuse actors outside the roster (the roster is the membership);
four tests pin the refusals and the members' rights; the README's direction list refreshes with the
composition and membership delivery and the hireling queue. Suite 2390 OK. All --checks 0.

## The project audit (2026-12-07)

The full audit on the owner's request: every gate green at 2390 tests, the corpus at 107 files and
the core fully typed (611 of 611 spells, all 127 feats), the combat work recorded as five slices
plus the hardening pass. Its findings, fixed in the same pass: the docs guard's scan list missed the
combat design note; UNTYPED-ENTRIES.md's generator never scanned the artifact catalogue so thirteen
reference-only artifact profiles were invisible on the adjudication list; and the README's direction
list carried stale counts (77 reference feats — all 127 are typed; the untyped tail at 10 — it is
16). The hireling economy records the owner's confirmation that the ruleset is not available at
present. PROJECT-AUDIT.md is the snapshot. Suite 2390 OK. All --checks 0.

## The second audit pass, from scratch (2026-12-07)

Every thread reopened on the owner's order: seventeen fresh probes on surfaces the first pass never
touched — clock edges, repeat spends, quantity and party boundaries, custody collisions, machine
attempt-ID idempotency — and all held. Zero holes; the magic-sale refusal and the once-per-round
step guard confirmed empirically. The reopened thread inventory (owner-blocked, corpus-blocked,
corpus-grounded) is PROJECT-AUDIT.md section 12. Suite 2390 OK. All --checks 0.

## Campaign persistence lands (2026-12-07)

The audit's foundation recommendation, first slice: `tools/campaign_save.py` snapshots the whole
composed campaign into a schema-versioned envelope and loads it back fail-closed. The live encounter
dicts are caller-held, so a fight saved mid-round rides in the envelope's `openEncounters` slot; a
newer schema refuses outright, a missing or extra ledger key refuses against the keys
`new_campaign_ledger` mints today, and older saves load only through registered migration steps.
Eighteen tests pin the lossless JSON round trip, the loaded campaign operating (the encounter owns
the clock, the fight continues), and every refusal. Suite 2408 OK. All --checks 0.

## The operations facade lands (2026-12-07)

The audit's foundation recommendation, second slice: `tools/operations.py` — one registry over the
operation families, the plug-in seam for future machines. `plan_item_use` / `commit_item_use` thread
the custody inventory and encounter for the five item-activation families (single-use, scroll
inscription, spell trigger, command word, wondrous dose); `perform_ledger_operation` runs the six
campaign operations (purchase, sale, XP award, purse adjustment, grant, identify);
`describe_operations()` derives every operation's argument names from the handler signatures
themselves. The facade adds no rules — confirmations pass through untouched, the engine's guards
stay the single authority, receipts pass through verbatim with the operation and attempt id added.
Fourteen tests pin the registry's truthfulness, the seam refusals, and the no-loosening guarantee.
Suite 2422 OK. All --checks 0.

## TRAITS joins the canon (2026-12-07)

The character-traits variant arrives as the owner's transcription: the intro rules and thirty-five
trait descriptions, verbatim, with the paste quirks preserved. Deduplication found none. The machine
implementation is the follow-up slice, optional at character creation per the owner; the source
carries no flaws section, so the "Traits & Flaws" pair awaits the flaws half. Suite 2422 OK. All
--checks 0.

## Rulings recorded: the cursed/artifact scope and the hireling open question (2026-12-07)

The owner rules **cursed and artifact items are explicitly not created**: cursed items randomly
substitute a normal magical item when rolled for treasure (the grant machinery's concealed
identities already support dealing the substitute; the roll stays DM-side), and artifacts are quest
or campaign rewards — so the general cursed-item and artifact creation chapters leave the tracked
scope, and the reference-only artifact profiles are confirmed rather than pending. Intelligent-item
and epic-magic-item chapters stay tracked. The owner also records the hireling economy as
**deliberately open** — no balance-retaining design has settled — with the corpus rules, wages
table, and machine rulings standing ready until the design lands. pending-rules carries both; the
README's direction list refreshes to match. No engine changes. Suite 2422 OK. All --checks 0.

## The owner revises the stray "pict" out of TRAITS.txt (2026-12-07)

The intro's stray "pict" — a paste artifact preserved verbatim at intake — leaves the canon at the
owner's explicit revision; Uncivilized's lowercase "Gather information" stays verbatim. No engine
changes. Suite 2422 OK. All --checks 0.

## FLAWS joins the canon (2026-12-07)

The flaws half completes the Traits & Flaws pair: up to two flaws at character creation, each flaw
entitling one bonus feat beyond normal entitlements, thirteen flaw descriptions with their effects
and Special gates, verbatim. Deduplication found none; the trait/flaw name collisions (Slow,
Inattentive) are recorded for the machines to namespace. Suite 2422 OK. All --checks 0.

## The traits-and-flaws implementation lands (2026-12-07)

The optional variant, typed end to end: the bake gains characterOptions (35 traits, 13 flaws,
verbatim text, source pointers) and the trait/flaw effect rows ride the same sheet pipe the feats
use — flat numbers as modifier rows, context-gated numbers as never-auto-apply conditional-bonus
rows. derive_sheet takes trait_picks and flaw_ids; Illiterate overrides the literacy causes with
only its 2-point buyout restoring literacy. tools/traits_flaws.py gates selection (up to two and
two, the Special-line gates as plan blockers, Inattentive alone repeatable), accounts the
flaw-granted bonus feats, and carries the helpers (per-level hit points, speeds, the Pathetic
reduction, Murky-Eyed's doubled miss roll, Cautious's defensive bonus, Spellgifted's caster-level
shift). Two variant-gated traits stay reference-only. Suite 2445 OK. All --checks 0.

## REPUTATION joins the canon (2026-12-07)

The owner transcribes the Unearthed Arcana reputation variant as their next optional feature: the
intro (a reputation bonus every career accrues, enhancing noncombat interaction and cutting both
ways), nom de plumes and secret identities (reputation tracked separately per identity, and
Disguise- or illusion-masked accomplishments never move the score), reputation checks (1d20 + the
character's reputation bonus + the recognizer's Int modifier, Knowledge-substitutable, DC 25, with
the +10/+5/+2 situational modifiers), the recognition effects (a positive opinion: +rep on Bluff,
Diplomacy, Gather Information, and Perform; a negative one: -rep on Bluff and Intimidate; recognizer
Int 5+, only the recognizer affected), the NPC-side rules (GM-private checks - no radar - and NPCs'
own interaction checks modified by their reputation when recognized), Table: Reputation Scores (20
levels, four class columns with the footnote assignments), and the two reputation feats (Low Profile
and Renown, -3/+3, mutually exclusive). Deduplication found none - neither feat lives in FEATS.txt,
and the corpus's other "reputation" hits (Leadership's Leader's Reputation modifiers, the Epic
Reputation bonus-feat name, prose) are distinct mechanics. The intake resolves TRAITS.txt's forward
reference: Distinctive's "+1 bonus on Reputation checks (see Reputation)" now points at real canon,
and the selection machine's 'reputation' campaign-variant token has its source. Paste sanitisation:
the owner's copy carried the stray "pict" artifact after the title - removed per their TRAITS.txt
ruling (their call, flagged for reversal); curly punctuation normalized to the corpus's ASCII
convention and "Special:You" spaced per the FLAWS.txt line convention. The machine implementation is
the follow-up slice. Suite 2445 OK. All --checks 0.

## The reputation implementation lands (2026-12-07)

The variant runs end to end: characterOptions.reputation carries the score table, the sixteen
footnote class assignments, the check rules (DC 25, Knowledge substitution, the +10/+5/+2
situational modifiers), the recognition effects (Int 5+, the two opinion skill lists), the
per-identity tracking rules, and the Low Profile/Renown rows (statId reputation-bonus, ∓3).
tools/reputation.py sums per class level (multiclass per class — the canon's 8th barbarian/6th
cleric = +3 example is a test), blocks off-table classes until the caller assigns a similar-sort
column, applies the reputation feats with mutual exclusivity, carries the deeds ledger and
per-identity adjustments, composes the caller-rolled check (bonus + recognizer Int modifier or a
substituted Knowledge bonus — exactly one — plus situational ids and caller-totalled adjustments),
and returns the signed interaction-skill maps for a positive or negative opinion, refusing a
recognizer below Intelligence 5. Distinctive's trait row now rides statId reputation-check. Suite
2468 OK. All --checks 0.

## The variant-consolidation pass (2026-12-07)

An owner-approved audit pass over the whole functional surface, all seven findings landed in one
slice. The reputation feats join the main feat pipe (standard records, variantId reputation,
social-browsed, canon-parsed amounts cross-checked against the emitted rows); the sheet fails closed
on unknown feat ids; campaign-variant tokens are registry-validated against the new
characterOptions.variantsById (machine blockers, sheet refusals); the reputation feat parse anchors
every field on its canon line with the multiclass example asserted at bake time;
tools/variant_kit.py carries the shared refuse/whole-number glue both machines use; the sheet gains
the reputation block (bonus, byIdentity) with reputation_deeds and reputation_columns inputs; and
the two-stat ruling (reputation-bonus vs reputation-check) is written down at the emitters and in
the integration guide. Suite 2479 OK. All --checks 0.

## Intelligent items bind in play (2026-12-07)

The last-mile slice the owner called for: a resolved generation receipt now attaches to an inventory
instance. tools/intelligent_items.py gains bind_intelligence (permanence gate — potions, scrolls,
wands, oils, dosed items, and charged items refuse, per the canon's own sentence; the score
assignment must be a permutation of the capabilities row's rolled values; powers validate against
the baked tables; ego computes from the bound data plus the instance's enhancement and
special-ability bonuses; languages derive from the Intelligence bonus; telepathy and the
read-languages/read-magic abilities derive from the capabilities row's footnotes), the
bound_intelligence view, wielder_penalty (the misaligned pickup levels by ego band),
resolve_personality_conflict (the Will save against the ego records who is dominant, with the
demanded concessions and harsher measures and the rivalry facts; a standing conflict refuses until
released), and release_personality_conflict (the day elapsed, or a critical situation). The campaign
ledger gains the bind-intelligence operation (ruling-logged, day-stamped), registered in the
operations facade. The sheet composes the penalty through the existing negative_levels input. Suite
2488 OK. All --checks 0.

## The DM-gaps pass: scene rules (2026-12-07)

Five owner-approved gaps plugged in one slice, all canon already in the corpus. The bake gains the
Influencing NPC Attitudes matrix and behavior rows, the Knowledge monster-identification rule, the
four overland tables (movement and distance, terrain, hampered, mounts and vehicles with the
downstream-current prose), the light-source table (objects and spells, the bullseye's footnote split
from its name), and VITAL STATISTICS' starting ages, aging steps, and fourteen height-and-weight
rows - each catalog with source pointers and bake-time validation. The machines: tools/attitudes.py
(the one-step ladder, no invented worsening rule), tools/knowledge.py (DC 10 + HD, a piece per 5
over), tools/overland.py (day and hour rates; multiplied costs cover less ground; impassable ends
the journey; off-table speeds refuse; the +42 downstream miles only for the rowed boats),
tools/illumination.py (context-aware bands from the caller's scene, cone-aware,
darkvision-composed), and tools/vital_statistics.py (cumulative aging totals, the DM's secret
maximum age, and heights and weights where the player overrides win and the engine never invents a
body). The owner's two development notes - overland encounters and a combat engine - land as
deferred entries in pending-rules. Suite 2510 OK. All --checks 0.

## The wizard joins the starting-age table (2026-12-07)

The owner plugged the gap themselves: the transcribed Table: Random Starting Ages now carries the
Wizard in its third column (Cleric, Druid, Monk, Wizard), and the bake parses the class columns from
the table's own header rather than a hardcoded triple - future canon edits flow through. The wizard
rolls 2d6 over adulthood (human minimum 17, elf 120); a class on no column (the NPC classes) still
refuses rather than guess. Suite 2510 OK. All --checks 0.

## The player layer opens (2026-12-07)

Slice A of the owner-approved interaction pass: the mediation envelope. A party member proposes an
action the engine can execute (the five item-use families through the facade's plan surface, or a
purchase previewed against their own purse); proposals mutate nothing and rule nothing. The DM
adjudicates — approval commits through the existing machinery (the encounter threads back
caller-held), refusal changes nothing, and either way the reason lands in the ruling log. The
player's own view stays deliberately thin (day, party, allowlisted inventory, XP) because builds
live caller-side. The owner's standing direction - look for more areas where this level of
interaction is appropriate to simulate - lands as a Deferred entry in pending-rules, with the
candidates named and nothing building unprompted. Suite 2522 OK. All --checks 0.

## The DM's hand lands (2026-12-07)

Slice B of the interaction pass: the DM changes characters through the canon's own guards.
tools/dm_hand.py grants post-creation traits (cap of two, no repeats, the once-every-five-levels
cadence from the last grant's character level, the Special-line gates re-run against current facts)
and allows post-creation flaws (the specific allowance FLAWS.txt demands, gates re-run, the
bonus-feat entitlement accruing per flaw and totalled for the feat budget). set_alignment routes
through the alignment machinery - falls, atonement locks, cleric domain conflicts - and atone
confirms the restoration only when the live alignment supports the class. Every function returns
(updated_character, ruling) with a mandatory reason, ready for record_ruling: a hand that changes a
character without saying why is not a hand, it's a glitch. Suite 2534 OK. All --checks 0.

## Actors leave the encounter (2026-12-08)

Slice C of the interaction pass: remove_encounter_actor ends one combatant's part in the fight -
flees, submits, dies, unconscious - with the reason on the encounter's exit record, and the
encounter continues for everyone else: the order shrinks, the clock skips the slot, pending-cast
bookkeeping clears, and the membership gate re-evaluates by itself (the exited actor is
actor-not-in-the-encounter; gear on the ground has no carrier; gear on an unconscious body carries
carrier-not-in-the-encounter until the looter transfers it - looting is ordinary custody). The
owner's gear ruling is enforced exactly: submitting, fleeing, and dying actors' carried gear drops
at their location; an unconscious actor keeps theirs. A shrunken encounter still reaches its
end-state: the integration flow opens, fights, loses one actor to a submission, and closes. The
roster-immutability ruling stands - exits are the recorded exception, not additions. Suite 2547 OK.
All --checks 0.

## The TotM scene kit composes (2026-12-08)

Slice D closes the interaction pass: tools/scene_kit.py composes one receipt for the scene the DM
describes - illumination x darkvision per viewer at their own point, the composed Listen DC per
sound (activity row, the table's +1 per 10 feet, at most one obstacle), shared languages per pair,
and per pair the attitude-shift matrix cell plus the reputation interaction (recognition is the gate
at the baked standard DC 25; positive opinions bonus Bluff, Diplomacy, Gather Information, and
Perform; negative ones penalize Bluff and Intimidate; the recognizer's Int 5+ minimum is the baked
canon). Nothing rolls and nothing decides - the receipt quotes the tables, the DM calls for the
checks. The bake correction of the slice: the listen table is carried bake data and an early
generation lost the Move Silently modifiers - "Move Silently check result -4" and "-20" were baked
as 0; correct_listen_dcs re-derives each row's modifier from the canon's own raw text and the bake
re-ran idempotent. Suite 2561 OK. All --checks 0.

## The sweep begins: animals take commands mid-fight (2026-12-08)

The owner called the standing sweep ("sweep away"): find more areas where the mediation envelope's
level of interaction is appropriate to simulate, and land each as its own slice. The audit probed
the named candidates and found commit machinery already behind all of them; area 1 lands here - the
in-encounter Handle Animal envelope. command_animal composes the canon's own handle-or-push
structure: a known trick is a handle (DC 10, a move action), an unknown but DM-confirmed-capable
trick is a push (DC 25, a full-round action), wounded raises either DC by 2 on the caller's
confirmation, a druid's or ranger's animal companion handles free and pushes as a move action, and
success means the animal performs the task or trick on its next action - the receipt names it and
the caller threads it, as everywhere else. The receipt's ruling block feeds record_ruling. The
push's capability confirmation is the DM's mediation, needs-review until confirmed. Conversations
and downtime requests queue as their own slices. Suite 2574 OK. All --checks 0.

## Downtime becomes mediated requests (2026-12-08)

Sweep area 3 completes the sweep: tools/downtime.py keeps the player layer's shape between
adventures. propose_downtime surfaces the existing plan surfaces without committing - craft-item's
composition verdict and price quote, train-animal's program DC and hours or the training machine's
blocked/needs-review verdict, learn-language's slug validation with the canon's purchase rule
stated. adjudicate_downtime is the DM's door: approval runs what commits (a crafting job opens,
supplies and XP spend at the start, the canon's one-job rule enforced, the workdays the caller's
through work_on_job), authorizes a training program (the work stays the training machine's), records
a language allowance (the caller spends the skill point - builds live caller-side); refusal changes
nothing; the reason records either way. The sweep is complete: command envelope, conversation
envelope, downtime envelope, all riding machinery that already existed. Suite 2584 OK. All
--checks 0.

## The bestiary canon arrives (2026-12-08)

The owner dropped in the first bestiary source: MONSTER MANUAL A.txt, transcribed in the corpus's
own shape but with its own conventions - inline prose stat blocks (the descriptor runs into Hit
Dice, the twenty fields as sentences) and multi-column variant tables (the Animated Object sizes,
the Arrowhawk ages), plus trait-prose family entries (Angel, Archon). The bake parses it into
companions.monstersById - 24 structured creature records - and monsterFamiliesById - 2 families -
reusing statblock_fields for the field shapes that match and extending the corpus parsers to the
bestiary's negative touch and grapple figures (en-dash minus). CR types as a number (the Tiny
animated object's 1/2 becomes 0.5); dash ability scores type as None; the poison-note saves parse
through the shared parser; fields the transcription defeats for typing (the doubled Space/Reach
notes) stay verbatim-only under the record's anomalies list; a mindless entry's absent Skills and
Feats lines record None; every transcription quirk (lawfulaligned, Iron WillB, the Solar's
remove-fear run-on, the aboleth's missing comma) stays verbatim, never rewritten. The reader API
(monster_record, monster_records) serves the records; selection by CR, the encounter manager, and
the difficulty tables wait for the owner's remaining canon. Suite 2599 OK. All --checks 0.

## The second bestiary volume (2026-12-08)

MONSTER MANUAL B arrives (Barghest through Couatl): 21 more creature records and 8 more prose-only
entries - the catalog now holds 45 creatures and 10 families across the two volumes, parsed per file
with a fail-closed duplicate guard across volumes. The volume exercises the parser's new tolerances,
each typed where it yields and never rewritten: the choker's StealthyEnvironment run-together label
(adopted when it occurs exactly once, refused as ambiguous otherwise); the barghest's type row
arriving without its leading tab; the basilisk's Armor Class missing the comma before touch and the
beholder's touch11; Level Adjustment printing as a plain hyphen (the gauth) and as a cohort note
(the blink dog and chimera type from the leading figure); the cockatrice's negative grapple. A
prose-only entry's body may carry a folded AS CHARACTERS sidebar (BUGBEAR SOCIETY ends on the
sidebar's last bullet) - its 'Racial Hit Dice: A bugbear begins' line must not read as a stat block,
so the block probe now requires a dice count after the label. The society and template sections
(BEHOLDER SOCIETY, CREATING A CELESTIAL CREATURE, with its resistance/damage-reduction table kept
verbatim prose) record as family-kind entries. The greater barghest and abyssal greater basilisk get
their stats from their table columns and their companion prose from the family records. Suite 2608
OK. All --checks 0.

## The bestiary leaves verbatim behind (2026-12-08)

Owner direction reshapes the bestiary's handling, reversing canon-verbatim for this part: typos and
poor formatting in the transcription are corrected at intake - both volumes cleaned (run-on words
like 'lawfulaligned' and 'it it establishes', word-break artifacts 'gen erally'/'Constitu-
tion-based', missing commas and periods, the flattened superscript-B feat markers 'Iron WillB' to
'Iron Will B', the SLA list dash conventions), and future volumes get the same treatment. Mechanical
content is never rewritten beyond such corrections. The '[monster]S AS CHARACTERS' sections now
parse into player race options: azer (LA +4) and centaur (LA +2) join progression.races in the
corpus's race-record shape - traits with typed mechanics (the RACES.txt bugbear record's contract:
abilityAdjustment, racialHitDice, racialSkillPoints, racialClassSkills, racialFeats, naturalArmor,
immunity, spellResistance, languages, favoredClass, levelAdjustment), own/effective blocks with
effectiveCharacterLevel, and descriptions from the creature entries' lore paragraphs with the flavor
quotes excluded; the bugbear stays as the canon record, and bestiary-derived options rebuild fresh
each bake so debug-baked staleness cannot persist. Prose sections whose slug matches a creature
record attach to it directly (sectionDescriptionText/sectionCombatText) - the beholder's shared
entry and the greater barghest's/abyssal basilisk's own prose now ride their creature records;
COMBAT/FEATURES/TRAITS headers split sections; blank-line paragraph structure survives into
descriptionText. The source audit's race-trait containment check now reads each race's own source
file instead of hardcoding RACES.txt. Suite 2614 OK. All --checks 0.

## The monster entries become functional character sheets (2026-12-08)

The owner asked whether the COMBAT sections' attacks, abilities, and spells were wired in and asked
for the monster entries to work as miniature character sheets. The records now carry the
companion-record contract's typed structures (the elementals/undead shape): attack rows
(meleeAttack/fullAttack with count/name/bonus/damageText, with attackAlternatives and
fullAttackMultiweapon recording why a single-weapon row is absent - 29 of 45 type rows directly),
typed skills (name, subname, modifier, note, footnote star) and feats (bonus-feat flag from the
spaced B marker), the specialAttack/specialQuality name lists, and the defenses typed out of the
Special Qualities line via statblock_fields.defenses (spell resistance, damage reduction, energy
resistance, immunities, vulnerabilities - the bodak's cold iron DR, the azer's SR 13 with fire
immunity and cold vulnerability). The combat prose's ability paragraphs type out as specialAbilities
({name, kind, text} - a paragraph without the header folds into the previous ability), spell-like
abilities parse into {atWill, perDay, casterLevel} entries with save DCs (the barghest's at-will
blink/levitate/misdirection DC 14/rage DC 15; the solar's 17 at-will and 13 per-day), and every
spell entry cross-references the baked spell catalog by spellId at bake time - 127 entries, all
resolving (the inverted-form catalog names like 'Dispel Magic, Greater' resolve from the SLA lists'
leading form; a name that is not a core spell keeps None). monster_sheet(core, monster_id) composes
the miniature character sheet read-only: ability mods beside the scores, the attack rows, skills,
feats, defenses, and the merged ability list (own combat prose plus the section prose riding the
record - the beholder's sheet reads both its own combat paragraphs and the shared entry's eye-ray
rules). Suite 2622 OK. All --checks 0.

## The third bestiary volume: the fiends arrive (2026-12-08)

MONSTER MANUAL CD (Darkmantle through Devourer): 28 more creature records and the Demon and Devil
trait families - the catalog now holds 73 creatures and 9 families across the three volumes. The
volume exercises the parser's next conventions: TACTICS ROUND-BY-ROUND sections record as
tacticsText on their creatures (the balor's and pit fiend's round-by-round scripts) instead of
becoming stray entries; the devourer's spell-like pool prints as 'Once per round ... following
abilities:' and types as an at-will-shaped list with a cadenceText note; the horned devil's at-will
list ends without its semicolon and the paragraph-scanned cadence lists type it fully; alias
headings ('BARBED DEVIL (HAMATULA)') keep their parenthetical capitalized in the record name; the
lemure's absent Skills/Feats record None while the retriever's dash lines type as empty lists; the
derro's asterisked ability scores (Wis 5*, Cha 16*) type through the corpus parser with the stars
verbatim on the line, and its '— (+2 if sane)' Level Adjustment types None with the note verbatim.
Corrections applied at intake per the standing direction: the babau's 'going into plans' to
'action', the dretch's 'then' to 'than', the devil family's 'possesses' to 'possess' and 'batezu' to
'baatezu', the devourer's 'The he save DC', the marilith's 'Search 23' to '+23', the barbed devil's
missing 'HD' in Advancement, the missing AC commas, the doubled period, the erinyes 'litterered' and
flattened 'DodgeB', the horned devil's '+ 22' spacing and the semicolon-before-persistent-image, the
quasit's Oxford 'and' in the SLA list, and the SLA dash conventions. Canon inconsistencies stay
verbatim (the balor's longsword attack versus greatsword treasure; the hezrou and nalfeshnee lacking
the Tanar'ri subtype). Suite 2630 OK. All --checks 0.

## The true dragons arrive as age-category rows (2026-12-09)

MONSTER MANUAL DRAGONS (DRAGON, TRUE through Dragonne): 122 more creature records - the ten true
dragon varieties each type as TWELVE age-category rows (two by-age tables whose rows are the
creatures, a first for the catalog: 240 table rows checked against the canon formulas - HP, saves,
BAB, attack, grapple, AC - with zero discrepancies), plus the dragon turtle and dragonne as standard
inline entries. The catalog now holds 195 creatures and 13 families across the four volumes. The
dragon machinery: the one-line variety header cuts at its stat labels
(Environment/Organization/Challenge Rating(s)/Treasure/Alignment/Advancement/Level Adjustment - both
CR label forms tolerated), the per-age Challenge Rating and Level Adjustment maps type per record
(the 'others -' fallback lands None), the age tables fail closed on wrapped or short rows, the
Special Abilities cell types through statblock_fields.defenses (the brass very-old row's DR repaired
back into its cell at intake), the age's caster level ('1st'/'-') and SR column type, and the
spell-like lists carry their age gates verbatim as ageGate ('darkness (juvenile or older; radius 10
feet per age category)' - the segment scanner now carries balanced paren groups so the gate's
internal semicolon no longer truncates the list; the black dragon's insect plague entry was briefly
lost to that truncation and is back). 'Other Spell-Like Abilities' joins the typed spell-like
headers; Skills/Feats/Carrying Capacity paragraphs and footnote lines no longer fold into the last
ability's text. organize_core's spell_ref splits dual-form rows ('transmute rock to mud or mud to
rock' resolves to the transmute-rock-to-mud entry); all dragon SLA entries spellId-resolve, and the
cleric-spell footnote types as clericSpellDomains (Air/Evil/Law on the blue, Chaos/Evil/Fire on the
red, and so on - the black, green, and white varieties carry no footnote and record none).
monster_records sorts by name (the documented contract) since the age names no longer sort like
their ids. Corrections at intake per the standing direction: 'Black dragons are', 'They are
sometimes forced', 'built-up', 'one-on-one', the green combat paragraph joined mid-sentence, the
missing periods on the green swim speeds, '2nd-level', and the dash-spacing in the green and silver
SLA lists. Suite 2638 OK. All --checks 0.

## The fifth bestiary volume: classed warriors, elementals, and the formian hive (2026-12-09)

MONSTER MANUAL DEF (Drider through Fungus): 45 more creature records - the classed-warrior tables
(Dwarf/Duergar and Elf/Drow first-level warriors), the four elements at six sizes each (24
elementals), the formian hive (five castes), the eladrins (bralani and ghaele), and the standard
entries (drider, dryad, giant eagle, ethereal filcher/marauder, ettercap, ettin, frost worm, the
fungi). The catalog now holds 240 creatures and 24 families across the five volumes. Machinery:
saves accept an em-dash save (the formian queen's 'Ref -', the shrieker's) and type None; the AC
parser splits the ghaele's two forms into armorClass + armorClassAlternate (and the components group
went non-greedy - the greedy form had silently mis-bound the globe form's touch/flat figures);
Challenge Rating tolerates '1 (see text)' (the drow warrior's) with the parenthetical verbatim on
the text field; combat-prose paragraphs containing tabs (the elemental size tables) stay verbatim
combatText instead of folding into the ability they follow; the SLA cadence scan tolerates spaces
and a plain hyphen around the dash (the eladrins' 'At will - aid', the drider's inline lists); and
the Spells blocks type from every transcribed form - the couatl's inline list, the drider's 'Typical
Sorcerer Spells Known (... base save DC ...)' inline, and the ghaele's/queen's 'Typical Cleric
Spells Prepared' per-level paragraphs - with a trailing star typing domainSpell. spell_ref resolves
named spells from the plain form the monster lists print ('black tentacles' -> the catalog's Evard's
Black Tentacles; the possessive map handles the catalog's curly apostrophes). The widened Spells
matcher also newly typed the vol A planetar/solar/aranea lists, surfacing a latent gap: the
planetar's domain spell 'circle of doom' is not in the corpus spell catalog and keeps its name
verbatim with no spellId (the designed treatment, now documented in the cross-reference test). The
formian caste sections and the fungi name their creatures at intake (FORMIAN WORKER, SHRIEKER) so
the prose attaches and the castes' SLAs and the queen's sorcerer list type on the records.
Corrections at intake per the standing direction: the spaced-apostrophe possessives, 'fear- less',
'paleskinned', 'waterbreathing', 'welltraveled', 'hivecities', 'humanoidshaped', 'though' for
'through', 'Its has', 'A frost worn', 'a violet fungi's', 'come in of shades', the doubled 'is
about', the missing periods, the 'aberration ,' space, '(Su) :', 'Constitution- based', the backtick
apostrophe, the drow AC's missing comma, the ELF organization row joined, the degenerate
elemental-size-table headers normalized (Whirlwind/Vortex/Burn spanning rows folded into single
header rows), the taskmaster skills note attached, and the duplicate SUBRACES headings disambiguated
(DWARF SUBRACES, ELF SUBRACES). Suite 2645 OK. All --checks 0.

## The sixth bestiary volume: genies, giants, golems, and guardinals (2026-12-10)

MONSTER MANUAL G (Gargoyle through Guardinal): 34 more creature records and 33 prose families - the
genies (djinni, efreeti, janni), the sample ghost with the CREATING A GHOST template, ghoul/ghast,
the six giants plus the frost giant jarl, the golems (clay, flesh, iron, stone, greater stone), the
avoral and leonal, and the standard entries (gargoyle, gibbering mouther, girallon, githyanki,
githzerai, gnoll, the gnome/svirfneblin warriors, goblin, gorgon, gray render, grick, griffon,
grimlock). The catalog now holds 274 creatures and 57 families across six volumes, and eight more
race options join the catalog (gargoyle, janni, hill giant, stone giant, githyanki, githzerai,
gnoll, grimlock; 25 races). Machinery: Challenge Rating and Level Adjustment variants type the
number with the parenthetical as challengeRatingNote/levelAdjustmentNote ('5 (noble 8)', '+4 (elder
+6)'; a '(cohort)' note stays on the text field only), and the fractional ratings 1/2-1/8 map to
numbers (the goblin's 1/3); a classed creature's 'plus' hit dice type as count/hitPoints with the
per-class pools (the jarl's 14d8+84 plus 8d10+48; sides None when mixed); an AC printed without
touch/flat-footed (the leonal's) derives them from the components, flagged touchFlatFootedDerived;
the golems' Construction lines type casterLevel, requirements, price, and gp/XP cost (a table
variant's own summary outranks the shared prose, so the greater stone golem carries its 196,000 gp);
a restated caster level partway through an SLA list (the storm giant's) sets per-entry casterLevel;
the blackguard's 'Typical ... Spells Prepared' list opens its own Spells ability when no Spells
paragraph precedes it (and folds into one when it does, as before); 'Possessions:' types as a list;
semicolon-joined full attacks (the gray render's, the grick's) flag multiweapon like the 'and' form;
'immunity to magic' joins the immunity vocabulary; an ASCII-hyphen ability score types None; and the
GIANTS' BAGS d% table types as a family percentileTable validated to tile 01-100. The race bullets
gained the name-first ability form, Small size, low-light vision, fly speeds, racial bonus feats,
Psionics (typed as spell-like abilities and resolved against the spell catalog at bake), class-level
spell resistance (canonical 'N + class levels', with perClassLevel/bonus on the mechanic), inertial
armor, weapon and armor proficiencies ('light and medium armor' splits into both categories), and
energy resistance; a race with no racial hit dice takes its creature type from the stat block, and a
missing LA bullet falls back to the stat block flagged levelAdjustmentFromStatBlock. Sheet wiring:
an unconditional typed racial AC bonus (the githzerai's +4 armor) now applies as a sheet modifier,
so it stands against worn armor by the stacking rule; and monster_sheet tolerates the long/tall
animated objects' text-only space/reach (a latent vol A crash). The goblin's AS CHARACTERS section
defers to the RACES.txt record; the svirfneblin stays prose in GNOME SUBRACES per the DEF subrace
precedent; the djinni's 'create wine' and the efreeti's wish-granting stay unresolved (genie powers,
not catalog spells). Corrections at intake per the standing direction: the run-together bonus-feat
markers ('Improved InitiativeB', 'TrackB'), 'paralyis', 'arkvision', 'hair..', 'A could giant's',
the doubled 'golem golem', 'body a resembles', 'must try move', 'where is it not', the efreeti's '10
ft./ 10 ft.', the githyanki's unterminated Space/Reach and duplicate Favored Class bullet, trailing
spaces, ASCII hyphens in table numerics as en dashes, lone '-' cells as em dashes, and the curly
apostrophe in GIANTS' BAGS. Suite 2656 OK. All --checks 0.

## The seventh bestiary volume: hags, half-breeds, hydras, and inevitables (2026-12-10)

MONSTER MANUAL HI (Hag through Invisible Stalker): 27 more creature records and 19 prose families -
the annis, green hag, and sea hag with the HAG COVEY section; the half-celestial, half-dragon, and
half-fiend samples with their CREATING A HALF-X templates (template sections become families, as
with the ghost); the halfling and hobgoblin warriors; the harpy and harpy archer; the hell hound and
Nessian warhound; the hippogriff, homunculus, and howler; the eight hydras (five- through
twelve-headed) with the PYROHYDRA and CRYOHYDRA sections; the kolyarut, marut, and zelekhut; and the
invisible stalker. The catalog now holds 301 creatures and 76 families across seven volumes. No race
option joins: the halfling and hobgoblin are RACES.txt races already (the goblin precedent), so
their CHARACTERS sections stay families, and HALFLING SUBRACES stays prose per the subrace precedent
(25 races). Machinery: the harpy archer's summed pools ('7d8 + 7d10 + 28 (103 hp)') type
count/hitPoints with the shared bonus on the total and pools carrying `bonus` None; the hydras'
per-kind ratings ('4 (normal); 6 (pyro- or cryo-)') type the first as challengeRating, the variant's
as challengeRatingNote, and both on challengeRatingVariants; a '1/week' cadence (the inevitables'
geas/quest, earthquake, plane shift, lesser geas) types on a perWeek list, resolved by spellId at
bake like the at-will/per-day lists; 'Typical Paladin Spells Prepared' joins the spells-block forms;
the homunculus's capital CONSTRUCTION header reads as its constructionText, and its line without a
caster level or price ('Price — (never sold)') types casterLevel/priceGp None with neverSold true
(neverSold false on the golems); and 'Possessions:' now types from a section's Combat prose or the
record's own (the harpy archer, the three half-X samples) as well as a section description. Every HI
spell-like and prepared entry resolves (summon monster IV, mark of justice, geas/quest); the
half-fiend's domain stars match the Evil/War domain lists. Corrections at intake per the standing
direction: '60-foot line', 'cryo-', 'hydra's heads writhe', 'coal-black', 'Constitution-based',
'Two-Weapon Fighting', the run-together bonus-feat markers ('Combat Reflexes B'), the missing commas
(green hag skills, kolyarut AC), the unclosed '+4 (cohort)', the deep halfling's '2-1/2 feet tall',
en dashes in table numerics, and the half-fiend's damaged cleric list ('summon monster IV', the
domain stars, and the Erythnul/Evil/War footnote). Suite 2664 OK. All --checks 0.

## Family rules on their varieties, and dragon breath typed in full (2026-12-12)

At the owner's direction ("copy them over, and make sure Dragon breath weapons are typed fully"):

- **Family rules.** The shared rules of 22 families ride each of their named varieties, 142 records
  in all. Membership is an explicit table read off the canon headings; the demon and devil families
  follow the owner's subtype lists.
  - The fields are `familyId`, `familyCombatText`, `familySpecialAbilities` and `familyTraits` (the
    "X Traits:" items, typed). The sheet merges family abilities with the creature's own.
  - The mephits' shared prose moved from `sectionCombatText` to the family fields. The elder black
    pudding keeps its own section beside its family's.
- **Dragon breath.** Each of the 120 true-dragon age records carries `breathWeapons`. Areas come
  from the DRAGON, TRUE size table; damage and DC come from the age row; the metallic dragons' gases
  get their Will/Fortitude saves, effects, and age-scaled durations or Strength damage. The record
  also carries the shared standard-action, once-every-1d4-rounds cadence, and the gold dragon's
  underwater steam. `breathWeapon` is now the full damaging entry (its `damageText`/`dc` unchanged).
  The dragon turtle's steam cloud and the chimera's five head colours type as well.

## Fiend subtypes per the MM, and the mephits typed apart (2026-12-12)

The owner's follow-up rulings on PR 78:

- **Fiend subtypes.** "The MM is correct": the quasit and bebilith regain Demon, and the chain
  devil, hellcat, imp and lemure regain Devil, in MM CD, OUTSIDERS and the IMPROVED FAMILIARS
  quasit. The owner's Demon list adds the retriever ("Huge Construct (Demon, Extraplanar)"). Both
  lists are pinned by test as exact.
- **Plane names kept**, and the mindless-bonus-feat reading confirmed.
- **Mephits.** Each variety types its own breath weapon (`breathWeapon`: shape, size, substance,
  damage, energy, save, cadence, and the failed-save AC/attack rider). It also types its spell-like
  abilities and its fast-healing condition (`fastHealing`). The MEPHIT family's shared COMBAT prose
  rides every variety as its section, which carries Summon Mephit and the once-every-1d4-rounds
  cadence. The breath-weapon typer also covers the behir, frost worm, golden protector, gorgon, hell
  hound, Nessian warhound, iron golem, sample half-dragon and winter wolf. The identical stat lines
  that some pairs print in both corpus copies await the owner's source text.

## The owner's audit rulings: fiend wording, older catalogs, one house style (2026-12-12)

Commits: `db2b6f0` (rulings 1–2) and the ruling-3 commit on top of it. These apply the owner's three
rulings on the bestiary audit's open decisions.

- **Flavour against mechanics.** Canon flavour prose keeps tanar'ri, baatezu and the named planes.
  The stat blocks and everything that spells read use the mechanical OUTSIDERS text:
  - Demon/Devil subtypes, "summon demon/devil", and the Demon/Devil Traits headings.
  - The aligned-plane Environment wording.
  - The six parenthetically named MM devils now cross-link their OUTSIDERS copies (125 → 131 links).
- **Older catalogs normalised to the bestiary:**
  - Spaced bonus-feat markers.
  - Mindless creatures' feats marked bonus (CREATURE ADVANCEMENT: Int — gains no feats).
  - "Blind-Fight", the weapon capitals, "Str bonus" and VERMIN's Int em dashes.
- **One house style, enforced by `format_canon.py --check`** and documented in its docstring:
  - Straight quotes, the letter x, "/" and "...".
  - The en dash as the minus sign and range dash.
  - Hyphens in compounds, mixed numbers and dates.
  - Parsers read –, − and - alike (`signed_int`). Persisted bake text took the same style, character
    for character: 540,926 JSON nodes before and after, and no field lost (each diff classified as a
    style swap).
  - Tests pin the style on the canon and the bake.

## The bestiary audit (2026-12-10)

Commit: `5a24927`. An audit of all 479 monster records, run before the owner's pending rulings.

- **No duplicate records.** The ooze/water and magma/steam mephits print identical stat lines, but
  their breath weapons and prose differ.
- **The older catalogs' 125 copies stay, cross-linked** (`crossReferences` / `monsterId`). Stat
  conflicts were fixed on the wrong copy, with corpus evidence:
  - The improved-familiar mephit grapples, checked against BAB + size + Str.
  - The improved-familiar quasit, whose AC, grapple, Attack and Cha had been copied from the imp.
  - OUTSIDERS, FEY, ANIMALS and UNDEAD typos.
  - The MM elder arrowhawk's Use Rope note (from OUTSIDERS) and the carrion crawler's truncated
    Attack line (from its own Full Attack).
- **Formatting:**
  - Em dashes throughout eleven volumes, plus four missing periods.
  - The glabrezu's advancement and the leonal's AC, taken from OUTSIDERS.
  - Every column record's `statBlockText` trimmed to its own column, and every dragon age's to its
    own rows.
- **Source-only fills:**
  - The true dragons' cumulative by-age abilities and defenses, plus space/reach and `dragonAttacks`
    from the size table.
  - Race sections carried verbatim on their creatures (`characterSectionText`) and race options
    (`characterText`).
  - The DWARF/ELF SOCIETY combat prose on the warrior columns.
  - The vampire's languages sentence.
  - Every bestiary source line is now carried, pinned by test. The gaps the source cannot fill are
    listed in [pending-rules.md](docs/pending-rules.md).
- **Role columns** on every record (`roles`), derived from the corpus lists only. `null` means not
  listed.

## The twelfth bestiary volume: tarrasque through zombie (2026-12-10)

MONSTER MANUAL TUVWXYZ (Tarrasque through Zombie), the closing volume: 44 more creature records and
13 prose families - the tarrasque, tendriculos, thoqqua, titan (its TACTICS ROUND-BY-ROUND on
`tacticsText`), the juvenile, adult, and elder tojanida (one record per column), the treant, triton,
troglodyte with TROGLODYTE SOCIETY, the troll with SCRAG and the troll hunter (a two-column table;
TROLL HUNTER attaches to its column), the umber hulk and truly horrid umber hulk, the unicorn and
celestial charger, CREATING A VAMPIRE with VAMPIRE WEAKNESSES, VAMPIRE CHARACTERS, and the sample
vampire and elite vampire, the vampire spawn with VAMPIRE SPAWN WEAKNESSES, the vargouille, wight,
will-o'-wisp, winter wolf, worg, the wraith and dread wraith, the wyvern, the xill with XILL
CHARACTERS, the minor, average, and elder xorn, the yeth hound, yrthak, YUAN-TI with YUAN-TI
CHARACTERS, YUAN-TI SOCIETY, HALFBLOOD VARIANTS (its d% table on `percentileTable`), and the
pureblood, halfblood, and abomination, and ZOMBIE with CREATING A ZOMBIE and its eight samples
(kobold through gray render, three tables, each linking `templateFamilyId`). The catalog now holds
479 creatures and 130 families across twelve volumes. The troglodyte (LA +2), troll (LA +5), and
yuan-ti pureblood (LA +2) join the races (36 races). Machinery: the ranger joins the spells-known
classes (the troll hunter's 'Typical Ranger Spells'); a cleric list's 'aid* (2)' reads as the
domain-starred 'aid (2)*'; the titan's 'A titan of good or neutral alignment can use the following
additional spell-like abilities' gates the rows that follow, which carry `alignmentCondition` ('good
or neutral' / 'evil'); the unicorn's counted prose ('can use cure light wounds three times per day
and cure moderate wounds once per day (caster level 5th)', 'Once per day it can use neutralize
poison (DC 21, caster level 8th)') types as per-day rows instead of falling back to untyped text; a
'Sample X' section attaches to the classed column named 'X, ...'; a section heading that names its
own creature (the second WRAITH heading, DREAD WRAITH) now types its abilities - which also types
three earlier-volume sections that had stayed text: the abyssal greater basilisk's Smite Good, the
Nessian warhound's Breath Weapon and Fiery Bite, and the greater stone golem's section (no
abilities; an empty list, as the greater barghest's); and a race's 'receives Alertness and
Blind-Fight as bonus feats' bullet types on `bonusFeats`. Every TUVWXYZ spell entry resolves.
Corrections at intake per the standing direction: the tables' doubled tabs and trailing spaces,
en-dash ranges and the d% row '81-100' (printed '81-00'), the CR table's wrapped 'Challenge Rating'
header, the bugbear zombie's broken Saves row, '5 ft./5 ft.' periods, spaced or unspaced Hit Dice
made uniform (the troll hunter's two pools spaced so they read), the titan's 'slam +34 melee' and
the troll hunter's 'bite +12 melee', 'Spear +1'/'Slam +2', '+8 natural), touch', 'Con —', the cleric
and ranger levels' em dashes ('0—detect magic'), prose ' - ' as em dashes, the bonus-feat markers,
'remain within 60 feet', 'Its burrowing', 'self-assured' and the titan's description set off as two
paragraphs, 'Constitution-based', 'Knowledge (the planes)', 'arms and legs. The legs',
'out-thinking', 'horrid', 'looking into his or her eyes', 'hit points', '5th-level caster', 'winter
wolves try to pin', 'Improved Initiative', 'a single hornlike protrusion', 'A yrthak', 'masterwork',
'themselves', 'yuan-ti', 'different', 'dangerous', 'on Climb checks', the pureblood's '7 x (2 + Int
modifier)' (printed with a multiplication sign the race reader does not take) and doubled full stop,
and the mixed-case 'Vampire Weaknesses' and 'Vampire Characters' headings capitalized like every
other prose section. Suite 2697 OK. All --checks 0.

## The eleventh bestiary volume: sahuagin through swarm (2026-12-10)

MONSTER MANUAL S (Sahuagin through Swarm): 43 more creature records and 11 prose families - the
sahuagin with SAHUAGIN MUTANTS, SAHUAGIN SOCIETY, and SAHUAGIN CHARACTERS, the flamebrother,
average, and noble salamanders (one record per column of the three-column table), the satyr, sea
cat, the shadow and greater shadow (a two-column table; GREATER SHADOW attaches to its column), the
shadow mastiff, shambling mound, shield guardian (its AMULET section rides the record as
`amuletText` beside `constructionText`), the shocker lizard, SKELETON with CREATING A SKELETON and
the nine sample skeletons (three three-column tables), the skum, SLAAD with SLAADI CHARACTERS and
the red, blue, green, gray, and death slaadi, the spectre, SPHINX with the andro-, crio-, gyno-, and
hieracosphinx, the spider eater with TRAINING A SPIDER EATER, SPRITE with the grig, nixie, and
pixie, the stirge, and SWARM with the bat, centipede, hellwasp, locust, rat, and spider swarms. The
catalog now holds 435 creatures and 117 families across eleven volumes. The satyr (LA +2) and the
pixie (LA +4) join the races (33 races). Machinery: CREATING A SKELETON prints its sample tables
straight under the template heading (the earlier volumes give them a SAMPLE heading), so the rules
ahead of the first table become the `creating-a-skeleton` family and each sample carries
`templateFamilyId`; the satyr's 'Challenge Rating: 2 (without pipes) or 4 (with pipes)' types like
the hydras' per-kind ratings (`challengeRatingVariants`); the stirge's 'Base Attack/Grapple: +1/–11
(+1 when attached)' keeps the parenthetical on `grappleNote`; a race's natural weapon may be two
words (the satyr's 'Head butt (1d6)' - `head-butt`, bludgeoning, joins the natural-weapon types);
and the pixie's race bullets, which trade its 1 HD for the first class level, read a bare 'Skills:'
racial-bonus bullet and a 'Racial Feats:' bullet that names only a bonus feat. Every S spell entry
resolves. Corrections at intake per the standing direction: the tables' doubled tabs and trailing
spaces, en-dash ranges ('gang (2–5)'), the skeleton table's misaligned Special Attacks row, its
wrapped 'Challenge Rating' header, and its missing Skills rows ('A skeleton has no skills') as '—';
the shield guardian's and spider swarm's missing mindless 'Skills: — Feats: —' / 'Feats: —'; '1
round', 'sprout from', 'strength damage', 'mastiff's', 'terrier. It', 'low-power', 'half)', '+2
Dex,', 'bite +7', '10 ft./10 ft.', the ettin skeleton's doubled darkvision and 'superior two-weapon
fighting', 'telepathically.', 'implant', 'individually', the blue slaad's '30 ft. (6 squares)' and
its swapped Organization/Treasure cells (Treasure 'Standard', as every other slaad but the gray and
death), 'Dex 15, Con 19', 'At will—chaos', '3/day—dispel', 'A green slaad can', '5th-level spell.',
'5 ft./5 ft.', the death slaad's 'Claw +20 melee', 'natural', 'challenges— riddles', 'flat-footed
13', 'pint-sized', the pixie's '(1d6–2/x3)' and closing period, 'Track B' and the other bonus-feat
markers, '10 ft. (2 squares)', '10 feet—gigantic', '(good)', 'Filth fever—swarm attack', 'in the
Animals section', the androsphinx's Spells paragraph set off, and the mixed-case 'Pixies as
Characters' capitalized like every other race heading (the pixie, unlike the aasimar and tiefling,
is no RACES.txt race). Suite 2690 OK. All --checks 0.

## The tenth bestiary volume: ogre through rust monster (2026-12-10)

MONSTER MANUAL OPQR (Ogre through Rust Monster): 27 more creature records and 8 prose families - the
ogre and its 4th-level barbarian (one record per column of the two-column table; the OGRE BARBARIAN
section attaches to the 'Ogre, 4th-Level Barbarian' column) with MERROW, the ogre mage, OOZE with
the black pudding and elder black pudding (a second two-column table; ELDER BLACK PUDDING attaches
to its column), gelatinous cube, gray ooze, and ochre jelly, the orc warrior with ORC SOCIETY and
HALF-ORCS, the otyugh, the giant owl with TRAINING A GIANT OWL, the owlbear, the pegasus with
TRAINING A PEGASUS, the phantom fungus, phase spider, and phasm, PLANETOUCHED with the aasimar and
tiefling warriors, the pseudodragon with PSEUDODRAGON COMPANIONS, the purple worm, rakshasa, rast,
ravid, remorhaz, roc, roper, and rust monster. The catalog now holds 392 creatures and 106 families
across ten volumes. The ogre (LA +2), ogre mage (LA +7), and rakshasa (LA +7) join the races (31
races). ORCS AS CHARACTERS parses but RACES.txt's orc stays, as with the bugbear and minotaur; the
aasimar's and tiefling's mixed-case 'Aasimar as Characters' / 'Tieflings as Characters' sections
stay record prose, as with the hound archon (both are RACES.txt races too). Machinery: the ogre
mage's bracketed '8 x (2 + Int modifier [minimum 1])' reads like the comma form; its flat 'spell
resistance 19' types as `spellResistance` '19' (perClassLevel 0); the race-bullet spell-resistance
formula now reads the capitalized and full-stop forms, so the rakshasa's '27 + class levels' and -
newly - the MN mind flayer's '25 + class levels' type (the only change to an earlier volume's
output); the rakshasa's 'Detect Thoughts (Su)' and 'Spells' bullets and the orc's 'Light
Sensitivity' are trait text; a section named for a classed column's base name and class ('OGRE
BARBARIAN' → 'Ogre, 4th-Level Barbarian') attaches to that column; and the pegasus's 'detect good
and detect evil within a 60-foot radius' types as two at-will entries sharing the area as their
`note`. Every OPQR spell entry resolves. Corrections at intake per the standing direction: the two
tables' doubled tabs and trailing spaces, their ASCII hyphens as the volumes' en-dash minus signs
and ranges and em-dash blanks, 'lasts', '0 hit points', 'otyugh spends', 'stalk', 'better chance.',
the phase spider's broken 'Special Qualitiy:' line rejoined, 'weighs', 'Weapon Finesse B', '15 ft.',
'Halfling, Sylvan', the ravid's Flight 'A ravid' and 'even though', 'at least one size',
'flat-footed 15', '33–54 HD (Colossal)', 'humped body', the stray blank line in ORCS AS CHARACTERS,
and the rakshasa's Spells paragraph set off. By owner ruling (the same day, after review): the ogre
mage's race bullet reads 'up to 90 feet' (its greater darkvision, matching the stat block's 90 ft.,
not the transcription's 60), the rust monster's rangeless 'Darkvision' reads 'Darkvision 60 ft.',
and the elder black pudding's constrict reads '3d6+12 plus 3d6 acid' (its slam's acid, not the
transcription's 2d6). Suite 2684 OK. All --checks 0.

## The ninth bestiary volume: magmin through nymph (2026-12-10)

MONSTER MANUAL MN (Magmin through Nymph): 32 more creature records and 7 prose families - the
magmin, manticore, medusa, the twelve mephits with MEPHIT, the merfolk warrior with MERFOLK SOCIETY
and MERFOLK CHARACTERS, the mimic, the mind flayer and its 9th-level sorcerer with MIND FLAYER
SOCIETY, the minotaur, mohrg, mummy and mummy lord, the dark, guardian, spirit and water nagas with
NAGA, the night hag with HEARTSTONE, the nightmare and cauchemar (one record per column of the
two-column table; the CAUCHEMAR section attaches to the 'Nightmare, Cauchemar' column), the
nightcrawler, nightwalker and nightwing with NIGHTSHADE, and the nymph. The catalog now holds 365
creatures and 98 families across nine volumes. The mind flayer (LA +7) joins the races (28 races);
its bullets print no size line, so the stat block's size stands in, flagged `sizeFromStatBlock`.
MINOTAURS AS CHARACTERS parses but RACES.txt's minotaur stays, as with the bugbear. Machinery: the
mephits' prose cadences ('Once per hour ... duplicating the effect of a blur spell (caster level
3rd). Once per day it can use gust of wind (DC 14, caster level 6th).') type into the spell-like
body, with a `1/hour` cadence on `perHour` (present only when printed) and the runs that name no
spell (the salt mephit's moisture draw, the steam mephit's boiling rainstorm) kept on `untypedUses`
with their cadence, DC and caster level; a spell-like entry keeps a per-entry caster level and
casting note ('scorching ray (DC 14) as the spell cast by a 3rd-level sorcerer'); the nightwalker's
closing 'and unholy blight' drops its conjunction; the minotaur's 'flat-footed — (see text)' types
`flatFootedAc` None with the printed cell on `flatFootedText`; a capitalized natural-weapon bullet
('Gore (1d8)') and plural names type through natural_weapons' aliases; and the bake resolves
`perHour` entries against the spell catalog. Every MN spell entry resolves. Corrections at intake
per the standing direction: the mind flayer's interleaved skills and feats separated from its
sorcerer's, the mummy lord's stray 'Spot +8', 'Constitution-based', 'Spell-Like Abilities: Once'
spacing, 'marine-dwelling', "mohrg's", 'chaotic evil', missing and doubled periods (the mind
flayer's Extract, the night hag's '8th. .', 'yellow teeth'), the water mephit's and nightwalker's
speed punctuation, 'green-gold', the fire mephit's '1d3 and 1d4 fire' as '1d3 plus 1d4 fire' (its
magma and steam siblings' form), the nymph's 'calm animal' as 'calm animals', the flattened
bonus-feat markers (Track, Eschew Materials), and the classed samples' title lines moved under their
headings. Suite 2678 OK. All --checks 0.

## The eighth bestiary volume: kobolds through lycanthropes (2026-12-10)

MONSTER MANUAL JKL (Kobold through Lycanthrope): 32 more creature records and 15 prose families -
the kobold warrior, kraken, krenshar, kuo-toa, lamia, lammasu and golden protector, the sample lich
with LICH, CREATING A LICH, LICH CHARACTERS, and THE LICH'S PHYLACTERY, the lillend, lizardfolk, and
locathah, and the lycanthropes: the werebear, wereboar, wererat, weretiger, werewolf, werewolf lord,
and hill giant dire wereboar, one record per form column (21 records), with CREATING A LYCANTHROPE,
LYCANTHROPY AS AN AFFLICTION, LYCANTHROPES AS CHARACTERS, and CONTROL SHAPE (WIS) as families. The
catalog now holds 333 creatures and 91 families across eight volumes. Kobold (LA +0) and lizardfolk
(LA +1) join the races from their bare 'X CHARACTERS' headings (27 races); the reading is gated on a
creature record, the racial-traits bullets, and absence from RACES.txt, so the hobgoblin's bare
section stays prose. Machinery: the Natural Weapons race bullet types through natural_weapons; the
'has a +N racial bonus on X checks' sentences type into skillBonuses with a trailing condition as
qualifier (the gargoyle's and stone giant's sentences, dropped by earlier bakes, now type too, with
'in rocky terrain' and 'when it is concealed against a background of stone'); the shield-pair AC
('16 (+6 natural) or 18 (+6 natural, +2 heavy wooden shield), touch 10, flat-footed 16 or 18') types
on armorClass/armorClassAlternate; '(same as human form)' cells carry the first column's value with
sameAsFirstColumn; the werewolf lord's classed column titles move to statBlockTitle; a title row
under the heading (the golden protector) is a statBlockTitle; 'Wizard Spells Prepared' joins the
spells-block forms, and the lich's Spell Focus star types as starred with its note, not as a domain
spell; 'polymorph' joins the immunity vocabulary; an unmarked ability paragraph opens its own
ability when the stat block names it (Pincer Staff, Hold Breath - and the destrachan's and
grimlock's Immunities paragraphs, previously folded into the ability before them); 'Ex or Su' is
kept as a kind; apostrophes drop out of slugs (the-lichs-phylactery); and the bake's race
natural-weapon normalization passes the already-typed bestiary entries through. Every JKL spell
entry resolves. Corrections at intake per the standing direction: 'Spell-Like Abilities:Caster',
'Kuotoas', word-break hyphens, 'clertic', 'Int_13', 'Wearboar', missing commas, 'Listen 10', the
kuo-toa society paragraph's period, 'taken more than once', the dire wereboar's dangling 'and
stiff', the second Control Shape table header ('Voluntary Change'), the werewolf lord's stray
longbow damage and its hybrid sword's missing damage, en dashes in table numerics, and lone '-'
cells as em dashes; the wererat's alignment stays as printed. Suite 2672 OK. All --checks 0.

## Conversations become mediated scenes (2026-12-08)

Sweep area 2: tools/conversations.py wraps the interaction machines in the player layer's envelope.
propose_conversation composes one exchange's scene - the attitude-shift matrix cell when the speaker
names a desired attitude, the reputation modifiers when recognition is named; the sections are
independent and nothing rolls or commits. adjudicate_conversation is the DM's door: the rolled check
through improve_attitude (the matrix DC, one step up on success, failure leaves the attitude as it
is - the canon states no worsening rule and the machine invents none; a rushed check carries the
baked -10 with the caller supplying the penalized result), the DM's mandatory reason recorded in the
ruling log with the before/after attitudes, and the caller's npc_attitudes mapping updated in place
on success. The receipt carries the resulting attitude's behavior text. Suite 2574 OK. All
--checks 0.

## 2026-12-13 — Treasure table reconciliation

The owner delegated the major scroll boundary. The 6th–9th level bands now cover 20, 15, 10 and 5
percent respectively, with 9th starting at 96. The owner confirmed 28,500 gp for the staff of fire
and 9,600/25,800/95,800 gp for lesser/standard/greater prayer beads. The vestment's prose and medium
treasure row agree on 10,000 gp. See the [treasure audit](audits/TREASURE-AUDIT.md) for the
catalogue links and remaining DM decisions.

## 2026-12-13 — Ring of Meld into Stone

The owner directed that the standalone 27,000 gp ring use the spell's prose adapted to its wearer.
The adaptation uses an at-will command word and CL 5 (50 minutes per use). The ring shares the
spell's adjudication profile, not the Earth elemental command ring's powers or activation gate.

## 2026-12-13 — Scroll market prices

The DM confirmed the standard Scroll of Reincarnate at 1,700 gp (700 base plus 1,000 for oils) and
Scroll of Forcecage at 3,775 gp (2,275 base plus 1,500 for ruby dust). The dedicated market rows now
match the treasure table. The seven [price audit](audits/MAGIC-ITEM-PRICE-AUDIT.md) excerpts confirm
the recorded values without changing the underlying arithmetic checks.

The DM confirmed 375 gp for the standard scroll of Daylight (spell level 3, caster level 5). The
arcane row now agrees with the divine row and both treasure tables.

## 2026-12-13 — Reconcile mundane treasure market prices

Set masterwork thieves' tools to 100 gp and the everburning torch to 110 gp in random treasure.
Aligned the common shortspear (301 gp) and uncommon spear (302 gp) with their base costs plus
masterwork in both weapon tables, replacing the unmatched Halfspear label. The
[price audit](audits/OTHER-PRICE-AUDIT.md) records the original values and the unchanged resale
policy.

## 2026-12-13 — Individual treasure goods and appraisals

Expanded all six gem and twelve art brackets for the generator. Each find has its own name, quality
or compatible material, and exact copper appraisal. The additional draws preserve the original base
dice and expected values. Added the DM appraisal tooltip and tests for every entry, percentile, and
mixed-quality hoards. See [goods appraisal](audits/TREASURE-AUDIT.md#goods-appraisal).

## 2026-12-13 — Independent gem size and quality

Split gem appraisal into two independent percentile rolls. The DM tooltip shows both factors and the
combined price multiplier. All 15 size and quality combinations are possible per gem; art still uses
a single material roll specific to the selected design.

## 2026-12-13 — Expand art finds and appraisals

Expanded the generator from 96 to 240 designs across the same 12 brackets. Added design-specific
embellishments, craftsmanship and condition to material valuation, with single rounding to copper.
The DM preview reports each factor, and intrinsic traits such as a named masterpiece are not rolled
or charged twice. See [art appraisal](audits/TREASURE-AUDIT.md#art-appraisal).

## 2026-12-13 — Describe appraised goods in prose

Gem and art names now include the traits behind their prices. The narration and DM tooltip show no
appraisal arithmetic. Preserved the plain `baseName`, numeric appraisal data and roll sequence.

## 2026-12-13 — Local verification hardening

`tools/verify.py` became the single non-mutating check/test aggregator. `source_audit` and
`audit_docs` now exit nonzero on findings, each with an exit-contract test, and `audit_docs` covers
all living root Markdown (`HISTORY.md` excluded). Closed leaked file handles in the wondrous deck
guard and several tests, and brought `domainGrantedPower` under prose preservation. Commit
`aed9639`.

## 2026-12-13 — Per-design art material weighting

Art appraisals weight materials per design: each design declares its primary-material category and
the concrete material within it can move both the estimated weight and the appraisal value, with
mean-preserving pricing across the design catalogue. This is the owner's chosen mechanical approach
for object material. Commit `f22b334` (pull request #87).

## 2026-12-13 — Treasure-hoard audit fixes

Landed the non-material findings of the [treasure audit](audits/TREASURE-AUDIT.md): duplicate and
ambiguous table resolution now fails closed, the staged stock lookup resolves mundane names to
canonical catalogue entries with honest follow-up flags, every price carries `priceCp` with a market
display, and hoard values separate `baseValueGp` from additional major items at the canon 40,000 gp
major-item average so EL 1–30 hoard means match DMG expectations. Exhaustive mundane and weapon
name-resolution tests pin the surface. Commit `f9dd07b`.

## 2026-12-13 — Mechanics wiring audit and F1–F6 consolidations

The [mechanics audit](audits/MECHANICS-AUDIT.md) surveyed how typed records wire canonical facts
through machinery. Six consolidations landed: one canonical price parser (`price_to_cp`) with
delegating call sites; shared canon-table readers in `tools/canon_tables.py`; typed brew-potion,
scribe-scroll and craft-wand price coefficients; exhaustive treasure-versus-pricing cross-checks
with four recorded ammunition stays; one shared `ability_modifier`; and the AGENTS
name-normalization and price-routing notes. Commit `5a8752f`.

## 2026-12-13 — Drift-proofing audit and freeze guards

The [drift audit](audits/DRIFT-AUDIT.md) mapped every typed record family to its verification and
found three unfrozen value surfaces plus a sparsely pinned policy tail, all verified correct at
audit time. Fifteen guards landed: gear prices, weapon/armor costs and weights, and every class
spell-per-day grid are re-derived from canon; condition payloads are pinned with coverage
enforcement and bridged to their audited prose; size categories, metamagic slot costs, epic slot
caps, spell-recovery profiles, synergies, animal training and vital statistics each gained a
re-derivation loop. The one residual gap — `spellEffectsBySpellId` payload numbers — is recorded in
the audit. This entry and the docs refresh land in the same change set as the guards.

## 2026-12-13 — Spell-effect payload freeze

Closed the drift audit's last surface: every numeric `spellEffectsBySpellId` payload leaf (1,740
values) is now pinned with coverage enforcement in `tools/test_spell_effect_payloads.py`, and every
typed dice string is bridged to its spell's own `SPELLBOOK.txt` block through the new `spell_blocks`
reader. The pre-landing sweep found and fixed two genuine payload errors against canon: sympathetic
vibration dealt `2d6` per round where the text says 2d10, and glitterdust's blinding carried a stray
1d4-round duration where the block says the spell's duration (1 round/level). See the
[drift audit](audits/DRIFT-AUDIT.md).

## 2026-12-13 — Stock-lookup closure and label-string freeze

Closed the last `_stock_lookup` gaps with canon-bridged aliases: `Lock, superior` resolves to the
150 gp `Lock (Amazing)` tier, the Darkwood section's `Shield (257 gp)` resolves to the canon
Darkwood Shield (darkwood heavy wooden shield, price math confirmed), and
`Bolts, repeating crossbow (50)` resolve as a bundle-size variant of the stock crossbow bolts
(5-bolt cases). Both source sweeps now assert zero unresolved names. Extended the D3 payload freeze
to the remaining string surface: 8,584 spell-effect and 367 condition label, slug, and raw-stat
values are coverage-pinned, so every typed payload value is now frozen, bridged to canon, or both.

## 2026-12-14 — Bestiary audit: monsters, races, and creature templates (f507f79)

Re-derived every monster stat line from the combat arithmetic (initiative, grapple, armor-class
components/touch/flat-footed, hit points), bridged all 540 race-trait numbers and 586 template
parsed numbers to their canon text, and compared the 103 cross-collection overlaps. Fixed two
transcription slips with in-corpus proof: the zombie tables' `12d8+3`/`20d8+3` cells (the zombie
template rule, the hp figures, and the sibling d12 columns all require d12), and the
alternative-companion polar bear entry that carried the brown bear's block verbatim (its canonical
block, the doc's own companion tiering, and the HD math prove the stronger one). Published figures
that deviate from the arithmetic (10 hp, 9 flat-footed, 8 grapple, 3 touch, 1 initiative) are pinned
verbatim and registered in pending-rules for source confirmation. New guards:
`tools/test_monster_arithmetic.py`, `tools/test_bestiary_bridges.py`; see BESTIARY-AUDIT.md.

## 2026-12-14 — Abilities audit: class features, racial traits, creature special abilities (50949a8)

Re-derived the ability layer: all 31 non-epic class tables from their rate vocabulary (BAB full/¾/½,
saves good/poor), the attack-list split (base/NPC print iteratives, prestige/epic print singletons,
matching the canon tables verbatim), the 21 breath-weapon DCs (10 + ½ HD + Con + documented racial
terms), and the 30 spell-DC formula bases ("N + spell level" = 10 + the named caster ability's
modifier). Bridged all 1,405 creature abilities to their own text (kinds, spell-like names, DCs,
caster levels, spells-known lists) and every race trait statId and class effect number to its
description. No transcription slips: the deviations are printed figures (sample half-dragon DC 14,
nessian warhound DC 13) and source wordings (fire mephit "racial adjustment"), recorded in
pending-rules. New guards: tools/test_class_progression.py, tools/test_creature_abilities.py, plus
the racial statId bridge; see ABILITIES-AUDIT.md.

## 2026-12-14 — Magic item audit: hoard generation and item creation (177fd5c)

Verified the hoard generator's magic-item path (source-backed tables, fail-closed ability pricing,
named-item table prices) and the item-creation mechanic end to end: the crafting policy re-derives
line by line against MAGIC ITEM CREATION.txt, the price ladders close exactly (weapons n²x2,000,
armor n²x1,000 over all ten rungs), and all 85 property prices appear in their cited canon table
cells. Price conflicts adjudicated with the owner: the assassin's dagger table cell was wrong
(10,302 vs the prose's balanced 18,302) and is corrected at source; the javelin of lightning's cost
XP 30 was an obvious transcription error for 60 (unique digit repair against its twice-printed
market) and is corrected; six printed price/cost pairs without an obvious typo repair are pinned for
owner review. New guard: tools/test_magic_item_arithmetic.py; see MAGIC-ITEM-AUDIT.md.

## 2026-12-14 — Core-first treasure tables and the runtime corpus boundary (24b76f5)

- [core-first-design.md](docs/core-first-design.md) records the direction: `dnd-core.json` is the
  single runtime information source and the `*.txt` corpus is build-time intake and archival record
  only. The survey found `tools/treasure.py` as the last gameplay code parsing canon at runtime,
  re-reading `TREASURE TABLES.txt` every session.
- The new `tools/treasure_tables.py` builder types the corpus into a `treasure` core section: 35
  roll-table blocks (duplicate headings preserved), 20 spell d100 subtables keyed by type and level,
  and the above-20th-level major-item counts, each row keeping its canon line anchor.
  `tools/treasure.py` now reads that section and opens only `dnd-core.json`; its guarantees move to
  `test_typed_treasure_section_matches_the_canon_corpus` (bridge), the existing cell-to-price pins,
  and `tools/test_core_first_boundary.py` (runtime reads only the core, no build-time imports,
  helpers stay pure). The 53 reference-only entries stay the documented supporting boundary
  (UNTYPED-ENTRIES.md).

## 2026-12-14 — Baked derivations and typed mechanics tables (e2a75e9)

- Deterministic runtime derivations move into fixed core entries. The build resolves every
  roll-table row name once through the reference matcher (new tools/treasure_resolution.py) into
  `treasure.coreItemMatchesByQueryId` and `treasure.stockMatchesByQueryId`; the generator reads the
  baked outcome and raises on a missing entry instead of re-matching prose at roll time. Spell
  subtable rows carry their scroll-stock `itemId`/`itemChoices`/`priceCp` joins, the 'Average
  Treasure Results' constants are typed (`treasure.averageResultsByLabelId`), and each art design's
  mean-preserving material divisor is baked (`treasure.goodsMaterialCalibrationByTemplateId`).
  Bridge tests pin every baked entry to the reference matcher and the canon rows.
- Two canon restatements leave the code: the scroll check rules and seven mishap outcomes become
  `mechanics.scrollActivationRules` (SCROLLS STAVES AND WANDS.txt, SKILLS.txt; consumed by
  tools/scroll_inscriptions.py) and the hardness/hit-points table becomes
  `mechanics.objectHitPointsByTypeId` (SPECIAL ATTACKS.txt; consumed by tools/combat_maneuvers.py).
  See core-first-design.md and DRIFT-AUDIT.md.

## 2026-12-14 — Goods catalogue into the core (4628a14)

- The generator's goods data (gem names, 240 art designs, embellishment profiles) becomes the typed
  `treasure.goodsCatalogue` entry; `tools/treasure_goods.json` remains the intake and authoring
  record, typed at build by `tools/treasure_tables.py`, and every art design carries its
  mean-preserving material calibration inline. `tools/treasure.py` reads the core instead of the
  sidecar; `test_typed_goods_catalogue_matches_the_intake_sidecar` bridges core, intake, and the
  re-derived calibrations (DRIFT-AUDIT.md, core-first-design.md).

## 2026-12-14 — Experience awards and encounter levels (this feature)

- The DMG experience-award and encounter tables (Experience Point Awards 2–6, Encounter Numbers 3–1,
  Encounter Difficulty 3–2) are transcribed from two printings of the 3.5 DMG into
  `EXPERIENCE AWARDS.txt` and `ENCOUNTER LEVELS.txt`, and the DM's own hand transcription was
  compared cell by cell (2026-12-14): 288 of 290 cells identical, with the two disputed numeric
  cells adjudicated to the printed values (525 and 25,200) and the Encounter Numbers caption
  confirmed as Table 3–1. The prose was re-verified verbatim against the scans; any wording not in
  the printings was replaced.
- The tables and their procedures are typed into the core as `mechanics.experienceAwards` (six-step
  procedure, 18 typed rows with awards by CR and unsupported markers, CR above 20 rule, modifying
  awards, ad hoc, story/mission/roleplaying awards, trap and NPC CR rules, free-form variant) and
  `mechanics.encounterLevels` (20 typed Encounter Numbers rows, doubling/mixed-pair/
  group-as-single/fractional rules, What's Challenging, Encounter Difficulty mix with EL bands and
  five descriptions). `tools/experience.py` reads only `dnd-core.json` (pure policy math in
  `tools/experience_rules.py`) and exposes award division, encounter selection in both table
  directions, mixed pairs, and difficulty mix; overlapping printed cells return every printed match.
  `tools/test_experience.py` pins both grids and the printed worked examples; the core-first
  boundary gained three pins. Open source questions (ogre CR 2 in the printed walkthrough, the
  2003/premium NPC-CR table conflict, fractional-CR generalization) are flagged in pending-rules.md.

## 2026-12-14 — Epic XP and encounter tables (this extension)

- The Epic Level Handbook's epic award and encounter tables (Epic Experience Point Awards 3–9, Epic
  Encounter Numbers 3–8, Running an Epic Game ch. 3) are transcribed from three scans
  (task-authorized intake 2026-12-14; flagged for DM verification against the DM's copy) into
  `EPIC EXPERIENCE AWARDS.txt` and `EPIC ENCOUNTERS.txt` with the surrounding prose verbatim,
  including the `*`/`**` ad hoc notes and the printed formulas (300/400/200 × the party level at CR
  = level/+1/−1, doubling per 2 CR up and halving per 2 CR down) and the "Don't Pull Your Punches"
  sidebar.
- The tables join the core as `mechanics.epicExperienceAwards` (20 typed rows 21st–40th × CR 14–40
  with the half-up rounds (863/1,013/1,163/1,463) and the typed formula data) and
  `mechanics.epicEncounterNumbers` (the 11 printed rows 21st–30th and 40th plus the printed "Any"
  rule row of EL-relative cells, whose instantiation covers 31st–39th and above 40th as printed
  rule, not derivation).
- `tools/experience.py` spans both books through the same entry points: `award_for` reads the
  printed cell at levels 1–40 and the printed formulas above the printed ranges (eight or more CRs
  apart raises as ad hoc per the notes); `creature_count_options` / `encounter_levels_for_group` /
  `mixed_pair_for_el` follow Table 3–1 at EL 20 and below and Table 3–8 above. One printed cell
  deviates from its own formula (37th × CR 35 reads 5,500 where the formula gives 5,550; both scans
  agree on the print) and is typed as printed, pinned in tests, and flagged in pending decisions for
  the DM.

## 2026-12-14 — epic award cell adjudicated to the formula

- DM ruling on the one cell where the printed epic Table 3–9 breaks its own formula (37th × CR 35:
  print 5,500, formula 37 × 150 = 5,550): go with the formula — source-book editing is not trusted
  over its own printed math. The typed grid (EPIC EXPERIENCE AWARDS.txt, the test pins, and
  `mechanics.epicExperienceAwards`) now carries 5,550, making the whole grid formula-consistent; the
  printed 5,500 is recorded in pending-rules.md for provenance. Supersedes the deviation note in the
  previous entry.

## 2026-12-14 — epic tables verified against the DM's copy

- The DM transcribed both epic tables from their Epic Level Handbook and the agent transcription was
  compared cell by cell: Table 3–8 (Epic Encounter Numbers) matches in all 108 cells, including the
  "Any" rule row and the printed "Pair"/"Two" duplication and "Party Level" row key; Table 3–9 (Epic
  Experience Point Awards) matches in 539 of 540 cells. The single variance is the adjudicated 37th
  × CR 35 cell — the DM's copy confirms the print reads 5,500 (provenance as recorded) while the
  typed value remains 5,550 per the formula ruling. The epic transcription verification is complete;
  the remaining epic items are policy calls recorded in pending-rules.md.

## 2026-12-14 — encounter and experience source questions resolved

- Four DM rulings close the last open source questions on the experience/encounter feature: (1) the
  pre-erratum ogre walkthrough example stays verbatim and gains a campaign-ruling note in the canon
  (typed as `multipleMonsters.ogreErratumNote`) recording the errata'd CR 3 lookup (three CR 3
  creatures at EL 6); (2) the NPC Challenge Ratings table keeps the premium printing only, the 2003
  variant staying recorded in pending-rules.md; (3) the fractional-CR extension is blessed as
  printed-consistent arithmetic (any m/n as CR m divided by n, half up) and recorded as a campaign
  ruling in the canon (typed as `fractionRuleExtension`); (4) overlapping Table 3-1 cells keep
  returning every printed match with the DM choosing - nothing smoothed. All items in
  pending-rules.md's encounter/experience sections are now resolved.

## 2026-12-14 — item price adjudications (six pairs held verbatim)

- Owner ruling on the six printed price/cost pairs whose own arithmetic does not balance and no typo
  repair provable (Breastplate of Command, Celestial Armor, Frost Brand, Maul of the Titans,
  Screaming Bolt, Spined Shield): hold both verbatim. The printed market price governs market value,
  the printed cost pair stands as printed, and the mismatch class stays flagged and pinned; nothing
  is normalized or rewritten. This closes the item adjudication backlog opened alongside the
  magic-item audit (the assassin's dagger and javelin of lightning repairs were resolved earlier on
  2026-12-14).

## 2026-12-14 — leave-behind becomes player proposal with DM confirmation

- Owner ruling on the dropped-item leave-behind policy: the player proposes leaving an item behind
  as a request (`item_custody.request_leave_behind`, which removes nothing and is withdrawn by any
  move) and the DM confirms it in the campaign ledger (`campaign_ledger.confirm_leave_behind`,
  recorded in the ledger's `leftBehind` entries). The effective `leave_behind` fails closed without
  a pending request. The sheet view exposes pending requests; the ledger record stays DM-side.

## 2026-12-15 — item custody audit: party-removal nesting, DM vehicle purchases, fail-closed DM surface

- Focused audit of the inventory/item custody system (`ITEM-CUSTODY-AUDIT.md`): fixed party removal
  unpacking nested contents (containers now keep them, the mount-death precedent), DM-layer
  `purchase_for` refusing pulled vehicles (both layers share `purchase_location_for`), unknown
  instances raising `KeyError` (now `Unknown item instance`), the player view being accepted by some
  DM operations (`_require_ledger` on every one, full sweep pin), lax drop/storage attribution
  shapes, `drop_item` losing the actor hint on re-drop, and design-doc drift on leave-behind. The
  stale contents-confirmation question stays open with a recommended snapshot guard.

## 2026-12-15 — leave-behind snapshot guard (owner approval)

- Finding 8 of the item custody audit, resolved on owner approval: a leave-behind proposal now
  snapshots the exact instance set it covers (`leaveBehindProposedInstanceIds`), and the DM's
  confirmation refuses when the contents changed since the proposal
  (`Contents changed since the request; have the player re-propose`). A set that merely shrank
  confirms fine; a request that predates the guard fails closed to the re-propose path.

## 2026-12-15 — encumbrance audit: stacked check penalties, Strength 30+ capacity, run pace

- Focused check of the load pipeline (`ENCUMBRANCE-AUDIT.md`): effective Strength from spells,
  items, morale, penalties, and size changes already moved capacity correctly. Fixed: armor and load
  check penalties now stack instead of taking the worse (`RULES.txt`'s stacking rule), Strength 30+
  continues the printed capacity rows under Tremendous Strength instead of crashing the sheet, and
  the sheet derives `runSpeedFt` (x4, heavy load x3, zero under no-run/overload).

## 2026-12-15 — item-effects bridge audit: direct-equipment grants, consumed instances

- Focused check of the `effectsById` -> sheet plumbing (`ITEM-EFFECTS-AUDIT.md`): worn/possessed
  scopes, assignment and wearer gates, paired wear, command-word toggles, spell/item enhancement
  composition, and same-type stacking all resolved correctly. Fixed: direct `equipment=` sheets now
  resolve catalogue `itemGrants` (a worn Belt of Giant Strength +4 used to leave Strength 14 with no
  flag), and a consumed instance (`state.consumed`) grants nothing.

## 2026-12-15 — attack and damage pipeline audit: heavy TWF rows and grip pins

- Focused check of the attack pipeline (`ATTACK-DAMAGE-AUDIT.md`): attack composition, the
  two-weapon routine, Strength grip multipliers, weapon fit, Finesse, grapple, and the
  buckler/tower/shield-bash interactions all match the typed canon; no engine bugs found. Added pins
  for the heavy two-weapon rows and the double-weapon light off-hand, the melee Strength grip
  multipliers (light/rapier exceptions, rounding, penalty reading), and the grapple size column.
  Recorded the typed penalties table's divergence from mainstream 3.5 printings as an open DM source
  question in `pending-rules.md` (typed table stands as printed until adjudicated).

## 2026-12-15 — conditions and ability damage audit: score floor, damage ledger bridge

- Focused check of conditions and ability damage (`CONDITIONS-ABILITY-AUDIT.md`): score-vs-penalty
  semantics, the fatigue and fear chains, and negative-level stacking all match the typed canon.
  Fixed: effective ability scores now floor at 0 (a large penalty used to crash the sheet in
  `carrying_limits`), and the poison/disease `abilityDamage` ledger now reaches the sheet
  (`ability_damage` sheet input, actor-state bridge; a poisoned actor used to project unchanged
  scores and saves). Pins added for the floor, the ledger bridge, negative-level penalties, and
  condition forcing/supersession.

## 2026-12-15 — mounted combat and pacing audit: encounter pace pins

- Focused check of mounted combat and pacing (`MOUNTED-PACING-AUDIT.md`): mount projections, rider
  load accounting, barding gates, Ride DCs, and the mounted attack contexts all match the typed
  canon; no engine bugs found. Pins added: encounter pace budgets track the projected (load- and
  barding-reduced) speed exactly, the military saddle's +2/75% facts, and the heavy-barding flight
  and speed gates.

## 2026-12-15 — Two-Weapon Fighting Table 8–10 confirmed by the DM's live transcription

- The DM transcribed Table 8–10 from their copy: `Normal penalties –6/–10`,
  `Off-hand weapon is light –4/–8`, `Two-Weapon Fighting feat –4/–4`,
  `Off-hand weapon is light and Two-Weapon Fighting feat –2/–2` — cell-for-cell identical to the
  typed penalties table and the engine's rows. Canon fixed to the DM's copy where it drifted: the
  table designation `Table 8–10` and the column headers `Primary Hand` / `Off Hand` (previously
  transcribed `Main hand` / `Off-hand`); `dnd-core.json` regenerated. The pending source question is
  resolved (`pending-rules.md`); the table stands as printed.

## 2026-12-15 — item-creation process audit: potion brewing takes one day

- Focused check of the creation process (`ITEM-CREATION-PROCESS-AUDIT.md`): cost/XP arithmetic, the
  beginning-of-construction charges, the no-delevel rule, the one-job and waste rules, creator
  gates, and the in-place completion swap all match `MAGIC ITEM CREATION.txt`. Fixed: `brew-potion`
  quotes one work day (the canon's potion exception to one day per 1,000 gp — a 3,000 gp potion used
  to schedule 3 days). Boundaries recorded: double-weapon head selection, upgrades, and
  partial-final-day quotes all refuse with named reasons.

## 2026-12-15 — encounter machinery audit: Combat Reflexes is the flat-footed exception

- Probe-first check of the encounter turn machinery (`ENCOUNTER-AUDIT.md`): surprise round shape,
  no-surprise edges, flat-footed and immediate-action gates, opportunity accounting, the action
  economy, restricted activity, and the 6-second round clock all match the canon. Fixed per the DM's
  live-copy ruling (their Combat Reflexes feat transcription, 2026-12-15): "With this feat, you may
  also make attacks of opportunity while flat-footed" — the typed effect now carries
  `allowedWhileFlatFooted`, `record_opportunity_spend` accepts the confirmed exception (default
  stays fail-closed), and the 2026-12-07 no-exception note is superseded. `FEATS.txt`'s Combat
  Reflexes entry is updated to the DM's copy where it drifted (flavor line, the "When foes leave
  themselves open" clause, the Dex 15 worked example, and the one-per-opportunity sentence).
  Boundary recorded: Delay and Ready refuse by name — no initiative reordering is wired.

## 2026-12-15 — deity and domains audit: opposed-alignment descriptors fixed

- Probe-first check of the cleric deity/domain machinery (`DEITY-DOMAINS-AUDIT.md`): the 17 domain
  alignment prerequisites (one step per axis, anchored to the printed lines), two-domain selection,
  the DM-fiat deity prompt, cleric-vs-deity one-step and true-neutral rules, the regular-pool
  spontaneous conversion (domain slots excluded), and the print-exact turning stacking (cleric +
  paladin - 3 at paladin 4th) all match the canon. Fixed: the opposed-alignment spell ban silently
  passed every Law/Chaos spell - the printed keywords `Lawful`/`Chaotic` never matched the
  `law`/`chaos` axis ids - so an LG cleric could cast [Chaotic] spells. The keyword to axis bridge
  now reaches all four descriptors (pins added).

## 2026-12-15 - Delay and Ready implemented from the DM's uploaded canon

- The DM uploaded a fresh SPECIAL INITIATIVE ACTIONS.txt transcription to main (authoritative
  intake): it restores three sentences the earlier transcription dropped (the Delay trade-off
  "Delaying is useful... The price you pay is lost initiative", the readied-action doorway example,
  and the door example for the five-foot step) and adds "spell-caster", "(page 223)" and "(see Table
  7-5: Weapons)". Canon fixed to their copy; layout and punctuation normalized to the corpus
  convention (paragraph lines, ASCII apostrophes, LF).
- Delay and Ready are now implemented in the encounter machinery (tools/game_time.py):
  delay_action/resume_delayed_action (take no action now, fix the new initiative count at the resume
  point, never interrupt, expire at the actor's next action), ready_action/trigger_ready (readying
  is a standard action that does not provoke; the prepared standard/move/free action fires just
  before the triggering action, reorders the actor immediately ahead of the trigger source for the
  rest of the encounter, interrupts mid-turn and hands the turn back at end_turn), and the five-foot
  step follows the printed door example on the readying actor's own movement. Nine pins in
  test_game_time.DelayAndReadyTest; the ENCOUNTER-AUDIT.md boundary note is updated.

## 2026-12-15 - epic progression audit: the 21-30 ladders verified

- Last shortlist batch (`EPIC-PROGRESSION-AUDIT.md`): the epic save/attack table (21st-30th)
  composes exactly as printed - "on top of their final 20th-level base bonuses" (a 25th-level
  fighter attacks at +23 = the fighter-20 base + the level-25 epic bonus); no epic track below 21st;
  level 31st+ fails closed at the printed class tables (named refusal, nothing invented); the grants
  cadence continues the printed patterns (feats every third level at 21/24/27/30, abilities every
  fourth at 24/28); the epic class ladders and bonus-feat cadences match their tables. Four pins in
  test_level_history.EpicProgressionTest make the composition, the 30th-level boundary, the cadence,
  and the multiclass "final 20th-level base" reading explicit.

## 2026-12-15 - epic spells: EPIC SPELL DESCRIPTIONS.txt typed, development arithmetic audited

- Canon intake from the DM's `main` upload (`f618e7f`), normalized to the corpus convention (LF,
  ASCII quotes, x for multiplication) and reflowed to one field per line for anchors: 16
  print-artifact joins, 2 glued entry headers recovered (Soul Dominion, Soul Scry), 11 run-in label
  blocks split, 14 descriptions cut from To Develop lines. The word stream is verbatim except one
  print hyphenation ("For-" + "titude" -> "Fortitude").
- All 46 epic spells typed into `magic.epicSpells` (new `tools/epic_spells.py`) with the printed
  seeds-and-factors breakdown marker by marker, plus two anchored rules: the casting check (+5
  arcane specialty / -15 prohibited school) and the development gate (resources + seed access;
  life/heal seeds require 24+ ranks in Knowledge (religion) or (nature)).
- Development arithmetic audited against the printed examples (gold = 9,000 x DC, days =
  ceil(gold/50,000), XP = gold/25; composition: adds in printed order, xN multiplies the running
  total). 42 of 46 breakdowns compose exactly; the 4-entry anomaly ledger (`EPIC-SPELLS-AUDIT.md`)
  holds printed values verbatim - three printed burn markers ((-280 DC), (-50 DC), (-105 DC)) each
  break both the composition and the 1 DC per 100 XP rate and the compensating reading restores
  both. Nine pins in test_epic_spells.EpicSpellCatalogTest.

## 2026-12-15 - epic seeds: SEED DESCRIPTIONS.txt typed, seed markers cross-checked

- Canon intake from the DM's `main` upload (`41456a5`), normalized to the corpus convention and
  reflowed for anchors (8 print-artifact joins, 9 run-in label splits, 9 description cuts). Word
  stream verbatim except one print hyphenation with a page number ("cre-1 ated" -> "created"). The
  DM's warning held: the upload carried the same artifact classes as EPIC SPELL DESCRIPTIONS.txt
  plus print quirks now ledgered ("Morhg", "Instantaneousous", "natural armora bonus", a missing
  sentence period).
- All 24 seeds typed into `magic.epicSeeds` with their printed base DCs (including FORTIFY "17 (see
  text)" and REVEAL "19 (see text)"), and every seed marker in the 46 epic spells resolves to a
  typed seed. Markers match their cited base DCs exactly except five (`EPIC-SEEDS-AUDIT.md`): two
  consistent +10 fortify citations, Hellball's multi-type energy base, Mummy Dust's "animate (DC
  23)" (matches animate dead - suspected print slip), and Pestilence's +5 afflict. The animate-dead
  undead table agrees with the three printed undead markers (Skeleton -12, Wight -4, Ghoul -10).
  Eight pins in test_epic_seeds.EpicSeedCatalogTest.
