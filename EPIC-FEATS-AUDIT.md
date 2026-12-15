# Epic feats audit — 2026-12-15

Canon intake batch: the DM pasted the epic feats chapter (ELH chapter 1, pp. ~50–69) in chat — Table
1–36 (feat name + prerequisites) plus the prose description of every epic feat. Scope per the batch
rulings: **keep-canon** for the 13 feats already in `EPIC FEATS.txt` (existing text stays
byte-identical; the ELH print is recorded as provenance with a full divergence ledger) and
**adapt-35** for the 141 new feats (printed 3e vocabulary resolves against this corpus's 3.5
`FEATS.txt`/`SKILLS.txt`; every substitution is ledgered below as an adaptation of the ELH print,
never silent). The paste arrives as authoritative canon text (transcribe into canon myself), with
transcription errors audited out, never silently "fixed" past the ledger. The intake also closes the
known epic gaps: 31 of the 33 Epic Fighter bonus feat list entries had no typed record, and there
was no "Epic Spellcasting" feat at all.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                                                                                                                                                                | Class        | Resolution                                                        |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------- |
| 1   | Paste normalized: 2,347 raw lines → **154 prose entries = 154 table rows, 1:1**. Fields split at `Label:` starts (the paste has no blank lines), paragraphs flattened to one-line fields (word stream preserved), line-end hyphenation joined per the keep/drop ledger, page furniture (17 blocks) excluded. Per-block word-stream diff raw↔final: **verbatim-modulo-ledger**                                                         | verified     | `EPIC FEATS.txt` rebuilt;13 keep blocks byte-identical (asserted) |
| 2   | Keep-canon 13 (Familiar Spell, Great Smiting, Improved Elemental Wild Shape, Improved Favored Enemy, Improved Metamagic, Improved Sneak Attack, Improved Spell Capacity, Improved Stunning Fist, Lasting Inspiration, Overwhelming Critical, Planar Turning, Spell Knowledge, Terrifying Rage): canon wording unchanged, including `Table ruling:` under SPELL KNOWLEDGE and the Improved Metamagic benefit the metamagic parser reads | verified     | Pinned in `tools/test_epic_feats.py` (`KEEP_CANON_PREREQUISITES`) |
| 3   | Adapt-35 on the 141 new feats: 30 ledgered vocabulary substitutions (Wilderness Lore→Survival, Expertise→Combat Expertise, Medium-size→Medium, Alchemy→Craft (alchemy), Ambidexterity dropped from feat chains)                                                                                                                                                                                                                        | adapted      | Ledger below; pin asserts no deprecated vocabulary in new texts   |
| 4   | Prerequisites typed by a consuming grammar (not comma-split): 40 clause kinds + `featReference`; uppercase `OR` becomes `prerequisites.anyOf` alternatives; **zero `manual` clauses** across all 270 feats (fail-closed parser)                                                                                                                                                                                                        | verified     | `tools/feat_selection.py` `parse_prerequisites`; pins             |
| 5   | Table 1–36 typed as `feats.epicFeatTable` (154 rows in print order; name-cell type markers `(W)` `(M)` `(D)` `(I)` split to `typeTag`, census 11/3/3/6). Table↔prose prerequisite differences: the paste prints 20 wording/substantive divergences; 16 survive in the shipped file (both homes kept)                                                                                                                                  | verified     | Divergence pins + ledgers below                                   |
| 6   | Epic Spellcasting typed as three alternative prerequisite tracks (Spellcraft 24 + Knowledge (arcana)/(religion)/(nature) 24 + 9th-level casting); `magic.epicSpellFeatRules['epic-spellcasting']` = epic slots per day = knowledge ranks ÷ 10 per track, cumulative across qualifying tracks                                                                                                                                           | verified     | `anyOf` structure + rules entry pinned                            |
| 7   | Printed feat references with no typed record in this corpus surface as `featReference` needs-review clauses: Speak Language (with `minimum: 5` for "five languages"), Multiweapon Fighting, Multidexterity, Greater Multiweapon Fighting, and Sunder (printed feat-like here; `SPECIAL ATTACKS.txt` has Sunder as a combat maneuver)                                                                                                   | needs-review | Named in clauses and pinned; never silently resolved              |
| 8   | Automation: the 141 new feats carry typed effect rows in `tools/sheet_effects.py` (flat bonuses as `recipient-sheet` modifiers; shaped prose as `adjudicate` claims restating the printed Benefit); the 13 keeps keep their existing machine pointers; **zero `reference` tail**                                                                                                                                                       | verified     | `tools/test_feat_machines.py` tail test stays green               |
| 9   | Epic class bonus feat lists join 1:1 to typed feats: Epic Fighter 33/33 (was 2/33 before intake), Epic Ranger 26/26, Epic Sorcerer 23/23, including the previously missing Epic Spellcasting                                                                                                                                                                                                                                           | verified     | `EpicClassListJoinTest` pins counts + joins                       |
| 10  | Legendary Tracker's surface mini-table (Water 60, Underwater 80, Air 120) parses from the feat's own baked text (line-per-cell) and matches its typed `track-surfaces` claim                                                                                                                                                                                                                                                           | verified     | `LegendaryTrackerTest` pin                                        |

## Adaptation ledger (adapt-35; printed 3e vocabulary → corpus 3.5 vocabulary)

| Where (prose + table rows)                                                                                               | Printed (ELH)                           | Canon (corpus)                                                            |
| ------------------------------------------------------------------------------------------------------------------------ | --------------------------------------- | ------------------------------------------------------------------------- |
| Bane of Enemies, Death of Enemies, Improved Favored Enemy, Legendary Tracker (+ tables, + epic class list prerequisites) | Wilderness Lore N ranks                 | Survival N ranks                                                          |
| Augmented Alchemy (+ table)                                                                                              | Alchemy skill / Alchemy N ranks         | Craft (alchemy) / Craft (alchemy) N ranks                                 |
| Improved Whirlwind Attack (+ table)                                                                                      | Expertise                               | Combat Expertise                                                          |
| Positive Energy Aura (prose + table); Improved Elemental Wild Shape (paste prose)                                        | Medium-size                             | Medium                                                                    |
| Perfect Two-Weapon Fighting (prose + table), Two-Weapon Rend (prose)                                                     | Ambidexterity in the prerequisite chain | **dropped** (feat deleted in 3.5; chain continues at Two-Weapon Fighting) |
| Craft Epic Magic Arms and Armor, Craft Epic Rod, Craft Epic Staff, Craft Epic Wondrous Item (table name cells)           | type tag `(1)` (OCR of `(I)`)           | `(I)` per the table legend                                                |

Page furniture excluded from the feat corpus: 17 blocks (the `*New nonepic feat` descriptions and
the nonepic-feats closing section are out of scope per the intake statement; table headers and page
markers likewise).

## Divergence ledger I — the paste's own table vs prose (20)

Both homes are canon; nothing was unified. Substantive:

| Feat              | Table row                                                                                      | Prose field                                                                                                                                           | Note                                                                                       |
| ----------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Death of Enemies  | `Bane of Enemies, Survival 30 ranks`                                                           | `Bane of Enemies, Survival 30 ranks, five or more favored enemies (as ranger class feature).`                                                         | table omits the favored-enemies gate; typed clauses follow the prose field, table row kept |
| Rapid Inspiration | `Perform 30 ranks, bardic music class feature`                                                 | `Perform 25 ranks, bardic music class feature.`                                                                                                       | 30 v 25 ranks; both held                                                                   |
| Epic Spellcasting | `Knowledge (nature), and ability…` (third track drops the "24 ranks" after Knowledge (nature)) | `Knowledge (nature) 24 ranks, ability…`                                                                                                               | table omits the ranks; prose drives the typed track                                        |
| Tenacious Magic   | `Spellcraft 15 ranks, ability to cast the spell to be made tenacious`                          | `Prerequisites: Spellcraft 15 ranks.`                                                                                                                 | the spell-availability gate lives in the prose Benefit                                     |
| Familiar Spell    | `Int 25 (…Intelligence) OR Cha 25 (…Charisma)`                                                 | `Int 25, familiar.` (canon keep)                                                                                                                      | see divergence II                                                                          |
| Spell Knowledge   | `Ability to cast the maximum spell level of an arcane spell-casting class`                     | `At least one level in the chosen arcane spellcasting class and the ability to cast at least one spell in that class.` (canon keep + `Table ruling:`) | see divergence II                                                                          |

Wording/stray marks (held or normalized as noted): Craft Epic Wondrous Item (`Knowl edge` table
join), Epic Spell Focus ("…school" vs "…school to be chosen"), Epic Spell Penetration
(`Greater Spell Penetration-,` stray hyphen-comma in table vs `*` footnote in prose), Improved
Alignment-Based Casting (semicolon/stray `I` in table domain list vs comma list in prose), Improved
Aura of Courage/Despair and Widen Aura of Courage/Despair ("class feature" v "class ability"),
Colossal Wild Shape (article "The" in prose), Multiweapon Rend / Two-Weapon Rend (table drops the
comma after `+9`), Improved Metamagic (`30 tanks` in paste prose vs `30 ranks` in table; canon keep
carries `ranks`), Ranged Inspiration (clause order), Shattering Strike (`25 rank` v `25 ranks` — the
prose garble is held verbatim, see below), Improved Heighten Spell (type `(M)` printed only in the
table row; carried onto the heading).

## Divergence ledger II — keep-canon 13 (canon vs paste, full field diffs)

Pinned by `overlap13` extraction; highlights (canon stays):

| Feat                                                                                                      | Field(s)      | Canon (kept)                                                                                                                                  | Paste (ELH print)                                                                                                         |
| --------------------------------------------------------------------------------------------------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Familiar Spell                                                                                            | Prerequisite  | `Int 25, familiar.`                                                                                                                           | `Int 25 (if your spellcasting is controlled by Intelligence) or Cha 25 (if your spellcasting is controlled by Charisma)…` |
| Familiar Spell                                                                                            | Benefit       | "one spell you know of 8th level or lower"                                                                                                    | "one **arcane** spell…"                                                                                                   |
| Improved Metamagic                                                                                        | Prerequisites | `Four metamagic feats, Spellcraft 30 ranks.`                                                                                                  | `…Spellcraft 30 tanks.` (OCR)                                                                                             |
| Improved Metamagic                                                                                        | Benefit       | "The spell slot you must use … is one level lower than normal…" (the metamagic parser reads this)                                             | "The spell slot modifier of all your metamagic feats is reduced by one level…"                                            |
| Improved Spell Capacity                                                                                   | Benefit       | "if a 21st-level wizard selected this feat"                                                                                                   | "if a list-level wizard…" (OCR)                                                                                           |
| Spell Knowledge                                                                                           | Prerequisite  | `At least one level in the chosen arcane spellcasting class and the ability to cast at least one spell in that class.` + `Table ruling:` line | `Ability to cast spells of the maximum normal spell level of an arcane spellcasting class`                                |
| Overwhelming Critical                                                                                     | Prerequisites | `…Improved Critical (chosen weapon)…Weapon Focus (chosen weapon).`                                                                            | `…(weapon to be chosen)…`                                                                                                 |
| Overwhelming Critical                                                                                     | Special       | "You can gain this feat multiple times. Its effects do not stack…"                                                                            | paste prepends the critical-immunity sentence (it prints in the new feats' Devastating Critical instead)                  |
| Great Smiting                                                                                             | Special       | "(Remember that two doublings equals a tripling, and so forth.)"                                                                              | same sentence without parentheses                                                                                         |
| Improved Stunning Fist                                                                                    | Benefit       | "your Stunning Attack"                                                                                                                        | "your stunning attack"                                                                                                    |
| Lasting Inspiration                                                                                       | Prerequisites | `Perform (any one) 25 ranks, bardic music class feature.`                                                                                     | `Perform 25 ranks, bardic music class feature.`                                                                           |
| Terrifying Rage, Planar Turning, Improved Elemental Wild Shape (Normal/Benefit), Familiar Spell (Special) | various       | canon wording                                                                                                                                 | minor wording drift, per `overlap13`                                                                                      |

## Anomaly ledger (print garbles held verbatim in the 141 new entries)

| Text                                                  | Where                            | Note                                                               |
| ----------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------ |
| "you gain 19 power point when first taking this feat" | Improved Manifestation Benefit   | singular; also carried into the typed row (`powerPointsGained=19`) |
| "equal to you previous benefit + 2"                   | Improved Manifestation Special   | "your"                                                             |
| "whose area is an mention from you"                   | Permanent Emanation Benefit      | "emanation"                                                        |
| "Effects that would normally dispel you spell"        | Permanent Emanation Benefit      | "your"                                                             |
| "does not Stack with"                                 | Epic Spell Penetration Benefit   | stray capital                                                      |
| "Concentration 25 rank"                               | Shattering Strike Prerequisites  | singular (table row prints "25 ranks"; both held)                  |
| `Greater Spell Penetration-,`                         | Epic Spell Penetration table row | stray hyphen-comma held; prose footnote `*` held in its own field  |
| "base attack bonus +9 three or more hands"            | Multiweapon Rend table row       | missing comma held (prose has the comma)                           |

Normalized strays (fixed at transcription, ledgered in `/tmp/ef/ledger.json`): `>` mark in Epic
Spell Focus prose, stray `I` inside the Improved Alignment-Based Casting domain list, stray `)`
after Tumble in Self-Concealment, `(1)`→`(I)` table tags, `Knowl edge` join, blankless paragraph
field splits, adjacent-single-newline joins.

## Unresolved feat references (never invented)

`featReference` clauses (needs-review) appear on exactly four feats: Perfect Two-Weapon Fighting and
Multiweapon Rend (Multidexterity, Multiweapon Fighting, Greater Multiweapon Fighting), Polyglot
(Speak Language ×5), Ruinous Rage (Sunder). None of these five printed names has a typed feat record
in this corpus (Speak Language and the multiweapon chain come from sources outside the typed files;
Sunder is a combat maneuver in `SPECIAL ATTACKS.txt`, printed feat-like in Ruinous Rage's
prerequisite). Typed as explicit references; runtime evaluation surfaces them for review and never
silently passes them (`tools/feat_selection.py`, pinned).

## Typed pipeline artifacts

- `feats.byId` 129 → **270** (154 epic); `feats.epicFeatTable` = Table 1–36 with `typeTag` census W
  11 / M 3 / D 3 / I 6; `magic.epicSpellFeatRules` gains `epic-spellcasting`.
- `tools/feat_selection.py`: `parse_prerequisites` consuming grammar (~40 clause kinds: ability,
  baseAttackBonus, level, skillRanks (bare + `knowledge:*`/`craft:alchemy` specials),
  sneakAttackDice, rageUsesPerDay, featureUsesPerDay, leadershipScore, castSpellLevel,
  castSpellLevelInSchool, skillChoiceRanks, itemCreationFeatChoice, weaponProficiency, hasFamiliar,
  feat, featReference, feature keys), `anyOf` alternatives, choice suffixes
  (`(weapon to be chosen)`, `(unarmed strike)`, school choices), footnote-star flags.
  `evaluate_requirements` runs per alternative group.
- `tools/organize_core.py`: `feats()` accepts multi-tag headings (`NAME [TAG] [EPIC]`, category =
  printed type), `epic_feat_table()`; `tools/feat_categories.py`: curated browse placement for all
  141 (browse labels are editorial); `tools/sheet_effects.py`: epic effect rows (141 feats).
- `CHOICES` additions: epic-weapon-focus, epic-weapon-specialization, devastating-critical,
  improved-combat-reflexes, improved-weapon-focus (weaponId), epic-skill-focus (skillId).

## Verification

`tools/test_epic_feats.py` (14 tests): counts (270/154/141, table rows 154, typeTag census),
keep-canon prerequisite byte pins + the metamagic parser's load-bearing sentence + the SPELL
KNOWLEDGE `Table ruling:` line, table↔prose divergence pin (the exact 16), class list counts and
name joins (33/26/23), Epic Spellcasting track structure + slot formula, `featReference` policy and
zero-manual pins, adaptation pins (no Wilderness Lore/Ambidexterity in new texts; substitutions
present), Legendary Tracker mini-table parse, and the automation tail. Existing gates:
`tools/verify.py` (organize/check/audits/templates/untyped/unittest), `npm run format:docs`,
`npm run check:docs`. Result at close: **2,942 + 14 = 2,956 tests green**.
