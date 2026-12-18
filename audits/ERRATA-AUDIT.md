# Errata audit — core sourcebook errata vs canon and dnd-core

The uploaded `Errata.txt` (the full v.3.5 errata for the Player's Handbook, Dungeon Master's Guide,
and Monster Manual) was transcribed item by item and checked against the corpus canon (`*.txt`) and
the typed core (`dnd-core.json`). This audit records the state of every item as found on 2026-12-15
before the application batch; the divergent items (9 partial + 5 not-applied) were then applied to
canon under the batch ruling, with per-item dispositions in §7. The not-held items remain out of
scope and the transcription anomalies remain held.

Verdict classes: **applied** (corpus reflects the errata), **partial** (some fields applied, exact
deltas listed), **not-applied** (corpus holds the pre-errata text), **not-held** (the corpus does
not carry the content the errata corrects). Evidence paths are `file:line` into the canon or JSON
paths into `dnd-core.json`.

## Summary

| Verdict                                          | Count |
| ------------------------------------------------ | ----- |
| applied                                          | 42    |
| partial                                          | 9     |
| not-applied                                      | 5     |
| not-held                                         | 13    |
| (transcription anomalies in `Errata.txt` itself) | 4     |

Of the 42 applied, several are already annotated in-corpus (the ogre CR campaign ruling). The 9
partial items and 5 not-applied items are the actionable divergence set (below, with exact deltas).

## Divergence set (the items needing a disposition)

### Not applied (5) — all five applied to canon 2026-12-15 (see §7)

| Item                            | Corpus state                                                                                                 | Errata asks                                                                                                            | Evidence                                                                 |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Angel, Planetar (MM p11)        | `polymorph (self only)` still in the 3/day spell-like list; no Change Shape                                  | remove polymorph (self only); add `Change Shape (Su): A planetar can assume the form of any Small or Medium humanoid.` | `MONSTER MANUAL A.txt:143`                                               |
| Epic Ranger (DMG p208)          | holds a different companion paragraph: "The ranger's effective druid level is half his or her ranger level." | insert "…continues to increase in power as normal. For rangers above 41st level, consult the epic druid…"              | `EPIC RANGER.txt:11`                                                     |
| Damage Reduction Ex/Su (global) | DR typed only as `{amount, damageType}`; no Ex/Su classification anywhere                                    | add the Ex/Su guidelines (silver/cold iron/magic/alignment = Su; physical materials and `--` = Ex)                     | `SPECIAL ABILITIES.txt:137`; `companions.monstersById.*.damageReduction` |
| Phasm (MM p208)                 | second sentence remains: "This ability functions as a polymorph spell cast on itself (caster level 15th)…"   | delete the second sentence of Alternate Form                                                                           | `MONSTER MANUAL OPQR.txt:488`                                            |
| Yuan-ti (MM p263)               | second sentence remains: "This ability is similar to a polymorph spell (caster level 19th)…"                 | delete the second sentence of Alternate Form                                                                           | `MONSTER MANUAL TUVWXYZ.txt:1045`                                        |

### Partial (9) — all nine errata'd to the full text 2026-12-15 (see §7)

| Item                               | Applied                                                                                                                            | Missing (exact delta)                                                                                                                                                                                                                                            | Evidence                                                                 |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Hardness and Hit Points (DMG p222) | second sentence = "Each +1 of enhancement bonus adds 2 to a weapon's or shield's hardness and +10 to its hit points."              | the first sentence ("An attacker cannot damage a magic weapon…") should be deleted                                                                                                                                                                               | `MAGICAL WEAPONS.txt:23`                                                 |
| Vorpal (DMG p223)                  | table row reads "Slashing weapons only."                                                                                           | the note's second clause "Reroll if randomly generated for a piercing or blugeoning weapon." is absent (and with it the note renumbering)                                                                                                                        | `MAGICAL WEAPON TABLES.txt:128`                                          |
| Epic Druid (DMG p208)              | single-companion text present (the removed multi-companion text is gone)                                                           | ladder anchor "every three levels higher than 20th" vs errata "18th (21st, 24th, 27th…)"; the companion's natural-armor +2 increase is absent; "hit dice/strength/dexterity" wording                                                                             | `EPIC DRUID.txt:9`                                                       |
| Wild Shape (PHB p37)               | gear-melds paragraph exact; healing sentence present                                                                               | "functions like the alternate form special ability" lacks "(see the Monster Manual)"; reads "you regain hit points" not "you regain **lost** hit points"                                                                                                         | `DRUID.txt:113`                                                          |
| Animal Shapes (PHB p198)           | the alternate-form sentence is present after sentence 1                                                                            | lacks "in the Monster Manual" ("Use the alternate form special ability to determine…")                                                                                                                                                                           | `SPELLBOOK.txt:296`                                                      |
| Rend (global)                      | girallon (the one mismatch) aside, all renders agree                                                                               | `MONSTER MANUAL G.txt:741`'s paragraph read `2d4+12` while the line value and `ANIMALS.txt:415` both read `2d4+9`; the errata rule makes the line value correct (the earlier audit claim that both homes mismatched was wrong — `ANIMALS.txt` was already right) | `MONSTER MANUAL G.txt:741` (line value at block head), `ANIMALS.txt:415` |
| Beholder and Gauth (MM p26)        | "Eye Rays (Su): …once per round as a free action" present                                                                          | the beholder's bite read `+2 melee (2d4)` (should gain +5, to `+7`) at `MONSTER MANUAL B.txt:190`; the gauth's bite read `bite –2 melee (1d6–1)` (to `+3`) at `:168` (the earlier audit's "both bite lines –2 (1d6–1)" claim was wrong)                          | `MONSTER MANUAL B.txt:190`, `:168`                                       |
| Lycanthrope (MM p176/178)          | Alternate Form first sentence = the errata's "A lycanthrope can assume the form of a specific animal (as indicated in its entry)." | Changing Form still holds sentences 3–5 ("Changing to animal or hybrid form ruins the character's armor…" through "…a DC 15 Fortitude save.")                                                                                                                    | `MONSTER MANUAL JKL.txt:846`, `:903`                                     |
| Mind Flayer (MM p186–188)          | stat line's Special Qualities carry "telepathy 100 ft."                                                                            | the defining paragraph "Telepathy (Su): A mind flayer can communicate telepathically with any other creature within 100 ft. that has a language." is absent                                                                                                      | `MONSTER MANUAL MN.txt:338`                                              |

### Not held (13)

The corpus does not carry the content these items correct: DMG Table 3–9 Climb DCs (p60), ram damage
Table 3–26 (p100), the sample NPC gear tables 4–16/4–21 and the sample monk's ki strike (p117–125),
the magic-item Caster Level paragraph (p215), Table 7–33 "Multiple different abilities" (p285,
absent from both canon and `inventory.magicItemCreation`), Slow Suffocation (p304), the general
Alternate Form (p305) and Change Shape (p306–307) glossary entries (only per-creature instances are
held), the sample very old red dragon's sorcerer spell list (MM p77), and nine of the Weapon-Finesse
table's small animals (badger, cat, eagle, hawk, owl, rat, raven, snake, weasel — only lizard and
monkey are held). The DMG ogre-encounter table (p38) is likewise not held; its CR fact is applied in
the core instead (see below).

## Applied (42) — with notes

### Dungeon Master's Guide

- **Ogre CR (p38)** — `companions.monstersById.ogre.challengeRating = 3`; the printed CR 2 example
  in `ENCOUNTER LEVELS.txt:11` is annotated by the in-corpus campaign ruling (`:13`) citing this
  exact erratum. The DMG lookup table's ogre lines themselves are not held.
- **Arrow Deflection (p218)** — first sentence replaced exactly (`MAGICAL ARMOR.txt:48`).
- **Staff of Life (p244)** — the staff (named "Life" in-corpus) carries the errata'd construction:
  `resurrection` and `CL 13th` (`SCROLLS STAVES AND WANDS.txt:205`).
- **Necklace of Fireballs V (p247)** — 5,850 gp in every home (`WONDROUS ITEMS.txt:916`,
  `WONDROUS ITEM TABLES.txt:91`, `TREASURE TABLES.txt:1949`).
- **Necklace of Fireballs VII (p249)** — 8,700 gp in every home (`WONDROUS ITEM TABLES.txt:122`,
  `TREASURE TABLES.txt:1981`).
- **Clay Golem Manual (p258)** — no prayer references (`WONDROUS ITEMS.txt:612`).
- **Stone Golem Manual (p258)** — `slow` present in both manuals (`WONDROUS ITEMS.txt:624`, `:628`)
  and in the MM construction line (`MONSTER MANUAL G.txt:1278`).
- **Table 8–1 (p290)** — Dispel row, Supernatural column = No (`SPECIAL ABILITIES.txt:13`).
- **Polymorph effect (p297)** — replacement paragraphs present verbatim; the deleted "Creatures that
  polymorph themselves…" paragraph is absent (`SPECIAL ABILITIES.txt:530–538`).

### Player's Handbook

- **A Thousand Faces (p37)** — added sentences present verbatim (`DRUID.txt:131`).
- **Baleful Polymorph (p203)** — the full supplement present (game-statistics replacement, dropped
  items, +4 save vs fatal form, 24-hour Will save, incorporeal/shapechanger clauses)
  (`SPELLBOOK.txt:874+`).

### General changes

- **Improved Natural Attack** — "You can take this feat multiple times, but each time it applies to
  a different natural attack." exact (`FEATS.txt`, Improved Natural Attack block).
- **Weapon Finesse bonus feats** — all eight held creatures carry the added feat and
  `Weapon Finesse B` (bonus): pseudodragon `Alertness, Weapon Finesse B`
  (`MONSTER MANUAL OPQR.txt:590`), grig `Dodge B, Stealthy, Weapon Finesse B`
  (`MONSTER MANUAL S.txt:797`), nixie `Alertness, Dodge B, Weapon Finesse B` (`:820`), pixie
  `Alertness, Dodge B, Weapon Finesse B` (`:847`), rat swarm `Alertness, Stealthy, Weapon Finesse B`
  (`:1020`), vargouille `Stealthy, Weapon Finesse B` (`MONSTER MANUAL TUVWXYZ.txt:728`), lizard
  `Stealthy, Weapon Finesse B` (`ANIMALS.txt:470`), monkey `Agile, Weapon Finesse B`
  (`ANIMALS.txt:534`).

### Monster Manual creatures (25)

- **Angel, Astral Deva** — polymorph removed, `Change Shape (Su)` present
  (`MONSTER MANUAL A.txt:113`).
- **Angel, Solar** — polymorph removed, Change Shape present (`:187`); power word stun only 1/day
  (`:197`), the duplicated at-will listing gone.
- **Couatl** — Change Shape present (`MONSTER MANUAL B.txt:647`), no polymorph in the psionic list.
- **Demon, Marilith** — polymorph removed from the spell-like list.
- **Demon, Quasit** — Alternate Form replaced text exact (`MONSTER MANUAL CD.txt:351`).
- **Demon, Succubus** — polymorph removed, Change Shape present (`:393`). Residual note: the
  Disguise footnote at `:406` still reads "While using her polymorph ability" (the errata does not
  mention it; held as printed).
- **Devil, Imp** — Alternate Form replaced text exact (`MONSTER MANUAL CD.txt:751`).
- **Dinosaur, Deinonychus** — replacement stat block matches field for field (`ANIMALS.txt:839`; the
  corpus keeps dinosaurs under ANIMALS.txt).
- **Dinosaur, Megaraptor** — replacement stat block matches field for field (`ANIMALS.txt:905`).
- **Dragon, Bronze / Juvenile Bronze / Gold / Adult Gold / Silver / Young Adult Silver** — the
  polymorph-function sentence is deleted from Alternate Form (`MONSTER MANUAL DRAGONS.txt:519`,
  `:633`, `:696`; the sample blocks do not repeat the entry).
- **Genie, Efreeti** — Change Shape present (`MONSTER MANUAL G.txt:136`), polymorph removed.
- **Gibbering Mouther** — Improved Grab/Swallow Whole/Blood Drain replacement structure present
  (`MONSTER MANUAL G.txt:713–718`).
- **Golem, Iron** — `polymorph any object` absent from construction (`MONSTER MANUAL G.txt:1231`).
- **Golem, Stone** — `slow` added to construction (`MONSTER MANUAL G.txt:1278`).
- **Guardinal, Leonal** — polymorph removed from spell-like abilities.
- **Hag Covey** — polymorph removed from the covey's spell-like abilities.
- **Lammasu** — the breath-weapon paragraph is gone (the surviving "Breath Weapon (Su)" at
  `MONSTER MANUAL JKL.txt:234` belongs to the golden protector, a distinct monster).
- **Mephit, Magma** — lava-pool first paragraph moved to `Change Shape (Su)`
  (`MONSTER MANUAL MN.txt:195`), the spell-like entry starts at pyrotechnics (`:197`).
- **Night Hag** — Change Shape present (`MONSTER MANUAL MN.txt:721`), polymorph removed.
- **Ogre, Ogre Mage** — Change Shape present (`MONSTER MANUAL OPQR.txt:106`), polymorph removed.
- **Gelatinous Cube** — replacement stat block matches field for field
  (`MONSTER MANUAL OPQR.txt:201 block`, 4d10+32/54 hp, AC 4, Fort +9/Ref –4/Will –4, CR 3,
  transparent).
- **Sprite, Pixie** — polymorph removed from the spell-like list.
- **Swarms** — bat and spider swarms carry "immune to weapon damage" in Special Qualities
  (`MONSTER MANUAL S.txt:949`, `:1042`); hellwasp fly speed is (good) (`:983`).
- **Titan** — Change Shape present with the oversized-weapon clause
  (`MONSTER MANUAL TUVWXYZ.txt:112`).
- **Vampire** — the polymorph-function sentence is deleted from Alternate Form (`:643`).
- **Zombie** — `damage reduction 5/slashing` in the template's Special Qualities (`:1252`, `:1277`,
  `:1302`, and the zombie examples in `UNDEAD.txt`).

## dnd-core layer

- `companions.monstersById` (479 records) mirrors the canon monster files, so the creature verdicts
  above hold in the core.
- `inventory.itemsById` holds the errata'd items at the canon anchors: `magic:staff-life`
  (construction from `SCROLLS STAVES AND WANDS.txt:200`), `magic:wondrous:golem-manual-stone` /
  `-greater-stone` (the manuals with slow), `magic:wondrous:necklace-of-fireballs-type-*` (priced
  from the corrected tables).
- `damageReduction` records carry `{amount, damageType}` plus a `kind` field (`extraordinary` /
  `supernatural`) stamped from the DR guidelines' classification rule (applied 2026-12-15); types
  the guidelines do not address (good, evil, epic, and combinations) stay unclassified.
- `progression.animalCompanionEpic` is the typed epic ladder `afterEffectiveLevel: 18`,
  `interval: 3`, `bonusHitDice: 2`, `naturalArmorAdjustment: 2`, `strengthDexterityAdjustment: 1`,
  `bonusTricks: 1` (fixed 2026-12-15; the companion sheet's epic math reads it).
- `inventory.magicItemCreation` does not price "multiple different abilities" (Table 7–33 not held).
- The ogre's `challengeRating: 3` is the errata'd value (`companions.monstersById.ogre`).

## Transcription anomalies in `Errata.txt` (held, never silently fixed)

1. The second "Angel, Astral Deva" heading (MM p11) is the **planetar** entry — its Solution text
   names the planetar.
2. "Dungeon Master's G uide, page 117" carries a word-break space.
3. The **Zombie** entry is truncated mid-solution: it ends at "The template should have the
   following text under Special Qualities:" with no following text. The substantive change (damage
   reduction 5/slashing under Special Qualities) is unambiguous and is applied in the corpus.
4. Word-break artifacts in the quasit/imp and change-shape passages ("Small or Medium onstrous
   centipede", "humanoid-shaped reatures", "vice- versa") — pure print/OCR breaks; the corpus text
   reads correctly and matches the intended wording.

## Method notes

- Every verdict is backed by a direct read of the corpus text at the cited anchor; the monster files
  hold the full Monster Manual (`MONSTER MANUAL A/B/CD/DEF/DRAGONS/G/HI/JKL/MN/OPQR/S/TUVWXYZ`),
  spells live in `SPELLBOOK.txt`, the special-ability glossary in `SPECIAL ABILITIES.txt`, items in
  `MAGICAL*`/`WONDROUS*`/`POTIONS*`/`SCROLLS*`/`TREASURE TABLES.txt`, class features in the class
  files, and epic progression in `EPIC *.txt`.
- The audits' "applied" verdicts mean the corpus text matches the errata's requested state; they do
  not re-verify the errata's own rulings against the3.5 rules as a whole.

## Errata application (2026-12-15)

Under the batch ruling ("apply all errata — everything ledgered in ERRATA-AUDIT.md"), the fourteen
divergent items were applied to canon so the corpus reaches the errata'd state. Per item:

| #   | Item                               | Disposition 2026-12-15                                                                                                                                                                                                                                                                                                                      |
| --- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Damage Reduction (DMG p294)        | Guideline paragraph + six type bullets inserted into `SPECIAL ABILITIES.txt` (after the "If a dash follows the slash…" paragraph); the classification is typed as `damageReduction.kind` and recorded as `mechanics.rules.damage-reduction-type-classification`. Types the guideline does not address (good, evil, epic) stay unclassified. |
| 2   | Epic Druid (DMG p208)              | `EPIC DRUID.txt:9` rewritten to the errata text ("every three levels higher than 18th (21st, 24th, 27th, and so on)… natural armor increases by 2…"); `progression.animalCompanionEpic` fixed to the same ladder (18/3/2/2/1/1).                                                                                                            |
| 3   | Epic Ranger (DMG p208)             | Custom companion paragraph deleted from `EPIC RANGER.txt`; the errata's "For rangers above 41st level, consult the epic druid" paragraph inserted.                                                                                                                                                                                          |
| 4   | Phasm (MM p203)                    | Second sentence of Change Shape deleted (`MONSTER MANUAL OPQR.txt:488`).                                                                                                                                                                                                                                                                    |
| 5   | Yuan-Ti (MM p264)                  | Second sentence of Change Shape deleted (`MONSTER MANUAL TUVWXYZ.txt:1045`).                                                                                                                                                                                                                                                                |
| 6   | Hardness and Hit Points (DMG p222) | First sentence deleted (`MAGICAL WEAPONS.txt:23`).                                                                                                                                                                                                                                                                                          |
| 7   | Vorpal (DMG p223)                  | Reroll clause appended to the table note (`MAGICAL WEAPON TABLES.txt:128`).                                                                                                                                                                                                                                                                 |
| 8   | Wild Shape (PHB p37)               | "(see the Monster Manual)" inserted; "regain lost hit points" (`DRUID.txt:113`).                                                                                                                                                                                                                                                            |
| 9   | Animal Shapes (PHB p198)           | "in the Monster Manual" inserted (`SPELLBOOK.txt:300`).                                                                                                                                                                                                                                                                                     |
| 10  | Planetar (MM p16)                  | Change Shape (Su) paragraph added to `MONSTER MANUAL A.txt`; "polymorph (self only)," removed from the 3/day list. (The errata's heading says "Angel, Astral Deva" — a transcription anomaly; the body describes the planetar and the corpus's planetar carries the polymorph the text says to remove.)                                     |
| 11  | Rend (global)                      | `MONSTER MANUAL G.txt:741` paragraph `2d4+12` → `2d4+9` (the line value and `ANIMALS.txt:415` were already correct).                                                                                                                                                                                                                        |
| 12  | Beholder and Gauth (MM p26)        | Beholder bite `+2 (2d4)` → `+7 (2d4)` (`MONSTER MANUAL B.txt:190`); gauth bite `–2 (1d6–1)` → `+3 (1d6–1)` (`:168`) — the errata's "+5 to its bite attacks".                                                                                                                                                                                |
| 13  | Lycanthrope (MM p176/178)          | Changing Form sentences 3–5 deleted ("Changing to animal or hybrid form ruins the character's armor…" through "…a DC 15 Fortitude save.") (`MONSTER MANUAL JKL.txt`).                                                                                                                                                                       |
| 14  | Mind Flayer (MM p186–188)          | "Telepathy (Su): A mind flayer can communicate telepathically with any other creature within 100 ft. that has a language." inserted after "…prefer to communicate telepathically." (`MONSTER MANUAL MN.txt:352`).                                                                                                                           |

Corrections to the audit as written (§4.2): the girallon mismatch was **one** home (only
`MONSTER MANUAL G.txt:741`; `ANIMALS.txt:415` already read "an extra 2d4+9"), and the beholder's
bite was `+2 (2d4)` (not `–2 (1d6–1)`), corrected to `+7` per the "+5" rule.

The 13 not-held items remain not-held (no corpus content to correct), and the four transcription
anomalies remain held exactly as ledgered above. Verification after the application: the generator
builds clean, source/audit/tally and the full suite (2,976 tests) pass, and the docs gates are
green.
