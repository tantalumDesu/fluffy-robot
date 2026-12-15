# Monster/nonepic feats and Control Shape intake — 2026-12-15

Canon intake from the DM's paste in chat: the Monster Skills and Feats chapter (Control Shape + nine
monster feats + the nonepic feats table), the nonepic-feats prose section (four additions), and the
eleven nonepic feat descriptions that overlap the existing corpus. Per the batch rulings the
overlaps were adjudicated field-by-field: ten keep their earlier canon text byte-for-byte (the
pasted print recorded as provenance with the divergence ledger below) and Improved Counterspell
adopts the pasted print — the one canon text change. "Partial action" becomes "standard action" in
two places in Improved Flyby Attack (3.5-tense adaptation, ledgered below).

Typed: 13 new feats (`FEATS.txt`), the Control Shape skill (`SKILLS.txt`), `Table: Nonepic Feats`
(Table 1–37), and the Empower/Quicken spell-like-ability caster-level table. Pins:
`tools/test_monster_feats.py` (plus the updated `test_epic_feats` counts and the
`test_feat_categories` fighter-evidence check).

## The eleven overlapping feats — verdicts and field divergences

Print wording is the pasted stream; "canon" is the corpus text that stands. All ten keeps leave the
canon blocks untouched; every printed divergence below is provenance only.

| Feat                        | Verdict         | Print vs canon (fields)                                                                                                                                                                                                                                       |
| --------------------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Eschew Materials            | keep-canon      | print `[Metamagic]` + `Prerequisite: Any other metamagic feat` + "You can cast any spell…" vs canon `[GENERAL]`, no prerequisite, `Benefit: Table rule:` sentence (component-pouch rules in `RULES.txt`/`spell_components.py`)                                |
| Greater Spell Focus         | keep-canon      | print `+4` **overlapping** + `Prerequisite: Spell Focus in the school selected` vs canon `+1` **stacking** + `Spell Focus`                                                                                                                                    |
| Greater Spell Penetration   | keep-canon      | print `+4` **overlapping** vs canon `+2` **stacking**                                                                                                                                                                                                         |
| Greater Two-Weapon Fighting | keep-canon      | print `BAB +15` + BAB-gated ranger + Table 8–2 note vs canon `Dex 19, ITWF, TWF, BAB +11` + 11th-level ranger                                                                                                                                                 |
| Manyshot                    | keep-canon      | print `Dex 15, BAB +6, Point Blank Shot, Rapid Shot` + "your choice" target line + "you previous benefit" garble vs canon `Dex 17`, per-arrow DR, "first arrow", fighter bonus + 6th-level ranger                                                             |
| Rapid Reload                | keep-canon      | print `BAB +2, proficiency with the crossbow used` + "once per round" + "move-equivalent action" vs canon `Weapon Proficiency (crossbow type chosen)`, full-attack-rate reloads, multi-take                                                                   |
| Wingover                    | keep-canon      | print adds `as a free action` and `consumes 10 feet of flying movement` (canon has neither)                                                                                                                                                                   |
| Improved Natural Attack     | keep-canon      | canon is a superset (its `Special:` and `Table ruling:` lines have no print counterpart)                                                                                                                                                                      |
| Flyby Attack                | keep-canon      | subject nouns ("A creature that has this feat…" vs canon's imperative voice) — non-substantive                                                                                                                                                                |
| Multiattack                 | keep-canon      | subject nouns — non-substantive                                                                                                                                                                                                                               |
| Improved Counterspell       | **adopt paste** | benefit reworded ("instead of using the exact spell you are trying to counter… one or more levels higher"), the flavor line "You understand the nuances of magic…" joins the block, the `Normal:` field is dropped. The only canon text change in this batch. |

## Adaptations (substantive, per ruling)

- **Improved Flyby Attack: "partial action" → "standard action", ×2.** The pasted Normal field and
  Benefit field each say "partial action" (3e tense). The adaptation keeps the mechanics identical
  ("another standard action at any point during the move"; "takes a standard action either before or
  after its move"). Pinned:
  `test_monster_feats.AdjudicationTest.test_improved_flyby_adapts_partial_to_standard`.

## Provenance-only quirks (held verbatim, no canon effect)

- `spell-like abilites` (typo) in Empower Spell-Like Ability's Special field — held as printed.
- `you previous benefit` and `Howewer` in the Manyshot print — same garbles already ledgered in
  `EPIC-FEATS-AUDIT.md`; the canon Manyshot text is untouched.
- `See Two-Weapon Fighting, page 160 of the Player's Handbook.` cross-ref kept verbatim in
  Multiweapon Fighting's Normal field.
- Empower Spell-Like Ability's example parenthetical
  `(roll 1d4+1 and multiply the result by 1-1/2 for each missile)` held verbatim.
- The SLA table's `—` cells type as `None` (never available at that spell level); the em-dash is the
  printed empty marker.

## Table and placement rulings

- **Table: Nonepic Feats (Table 1–37)** sits in the `FEATS.txt` prologue (as `Table: Epic Feats`
  does in `EPIC FEATS.txt`), 11 rows in print order. Printed markers typed, never dropped: `(M)` on
  Eschew Materials (Metamagic), `*` on Greater Multiweapon Fighting (the legend's fighter-bonus
  footnote), the 3-line legend typed alongside. Table prerequisites are the ELH print and diverge
  from the kept canon prose rows by design (see the divergence table above). The `(W) – Wild feat.`
  legend line is printed with no matching row — held as printed.
- **Four nonepic additions** join the alphabetical `[GENERAL]` list: Greater Multiweapon Fighting
  (before GREATER SPELL FOCUS), Improved Flyby Attack (after IMPROVED FEINT), Improved Multiattack
  and Improved Multiweapon Fighting (before IMPROVED NATURAL ATTACK).
- **Nine monster-chapter feats** join the `[MONSTER]` section at the end of `FEATS.txt` (after
  WINGOVER, alphabetical), per the convention already used for Flyby Attack/Multiattack/Wingover:
  the printed `[GENERAL]` type becomes `[MONSTER]`; Awesome Blow keeps its printed fighter tag as
  `AWESOME BLOW [MONSTER] [FIGHTER]`; Craft Construct keeps its printed `[ITEM CREATION]` type.
- **Control Shape (WIS)** joins `SKILLS.txt` alphabetically after CONCENTRATION. The paste carried
  no Format/Sample lines (noted, held); its two DC tables and the full-moon footnote type with the
  record.

## Typing summary

- `feats.nonepicFeatTable` — 11 rows (`featId`, `prerequisite`, `typeTag`, `footnoteMarked`) +
  legend. The lone `*` stamps `fighterBonusEligibility` on greater-multiweapon-fighting before
  browse categorization (the only nonepic fighter-bonus feat per the legend).
- `feats.spellLikeAbilityCasterLevels` — the shared Empower/Quicken caps, one home: 0–9th rows,
  empower at CL 4→20 even levels, quicken at CL 8→20 with `—` from 7th level, `—` for empower 9th.
- `skills.skills` gains `control-shape` (37 skills): parts Description / Check (Involuntary Change)
  / Check (Voluntary Change) / Retry (Involuntary Change) / Retry (Voluntary Change) / Special, with
  the Involuntary (1 row) and Voluntary (5 rows + full-moon footnote) DC tables.
- Prerequisite grammar extended (`tools/feat_selection.py`): `fly speed` (flySpeed),
  `three or more natural attacks|weapons` (naturalAttackCount 3),
  `spell-like ability at caster level Nth or higher` (spellLikeAbilityCasterLevel),
  `size X or larger` (sizeAtLeast); features `natural armor` and `special attack`.
- featReferences resolve: Multiweapon Fighting and Greater Multiweapon Fighting references (on
  multiweapon-rend and perfect-multiweapon-fighting) become typed `feat` clauses; Multidexterity,
  Speak Language, and Sunder stay `featReference` (review, never pass).
- Selection: ability-focus (specialAttackId), empower/quicken-spell-like-ability
  (spellLikeAbilityId) repeatable with distinct choices; improved-natural-armor repeatable stacking;
  snatch single-take.
- One effect row per new feat (13 rows); all 283 feats carry automation; zero reference tail.

## Intake anomalies (held + ledgered)

- The pasted nonepic prereqs are forward cross-refs into the Epic Handbook's own ladders (Greater
  Multiweapon Fighting `base attack bonus +15`, Improved Multiweapon Fighting
  `base attack bonus +9`) — adopted as printed in the table and the four new prose blocks; the kept
  canon overlaps keep their earlier canon prereqs (above).
- The pasted SKILLS.txt stream was empty; Control Shape is typed from the Monster Manual prose
  section of the paste.
- The paste's two-line SLA table legend
  `Empower Spell-Like Ability only (M) – Metamagic. (W) – Wild.` is a print artifact of the ELH
  header legends; the shared table's real column headers are "Caster Level to Empower" / "Caster
  Level to Quicken" and type as such.
- PDF line-break normalization and `×` → `x` (`1d6x10 feet` in Snatch) per `format_canon`.
