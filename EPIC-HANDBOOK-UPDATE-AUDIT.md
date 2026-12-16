# Epic Level Handbook Update — intake audit

The uploaded `Epic Level Handbook Update.txt` (the official ELH update document, including its
generic 3.0-to-3.5 skill and feat conversion tables) was checked for formatting and transcription
errors before implementation; every finding was ruled on by the owner on 2026-12-16 and the rulings
are recorded here. The normalized document lives at `EPIC LEVEL HANDBOOK UPDATE.txt`.

## Transcription fixes (owner rulings 2026-12-16)

| Line (source) | As uploaded                                           | Fixed to                                               |
| ------------- | ----------------------------------------------------- | ------------------------------------------------------ |
| `:234`        | `Eladrin, ghaeleChaotic good` (missing tab)           | `Eladrin, ghaele` + tab + `Chaotic good`               |
| `:198`        | `for the any feat, including the folloing epic feats` | `for any feat, including the following epic feats`     |
| `:271`        | `is a move action).` (stray closing paren)            | `is a move action.`                                    |
| `:363`        | `made with this weapon negates the AC bonus`          | `made with this weapon negate the AC bonus`            |
| `:363`        | `(including concealment, but you must still aim`      | `(including total concealment, but you must still aim` |
| `:416`        | `mus pore`                                            | `mu spore` (the ELH epic monster)                      |
| `:416`        | `hagnumemnon`                                         | `hagunemnon` (the ELH epic monster)                    |

## Normalizations (owner rulings 2026-12-16)

- The duplicated opening paragraph (lines 2 and 5 of the upload) reduced to one copy under the
  `Epic-Level Class Progressions` heading; line 2 cleared to a blank line, line 3 deleted.
- Seven mid-sentence hard wraps unwrapped (Dragon Disciple x2, Mystic Theurge, Keen Strike,
  Universal Elemental Resistance Minor, Ruin Swarm Distraction and Swarm Traits); the `flat-`
  `footed` print wrap joined to `flat-footed`.
- Trailing spaces stripped (4 lines); CRLF normalized to LF.
- Tables normalized: uniform `TABLE: NAME` headers (the two conversion tables received headers);
  level columns uniformly ordinal (`11th` style); empty `Special` cells hold `—`.
- The conversion table's `Wilderness Lore` row carries its trailing empty Notes cell (4 cells).
- The `evil and lawful` / `lawful and evil` word-order variance in the Overcoming Damage Reduction
  table is kept as printed (owner ruling: keep as-is).

## Epic Magic Items section — application dispositions

Per the errata precedent (`ERRATA-AUDIT.md`), the section's updates were applied to
`CREATING EPIC MAGIC ITEMS.txt` and flow into the typed layer:

| Item                                                                                                              | Disposition                                                                          |
| ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Great Invulnerability (DR tiers `10/magic`, `15/magic`, `5/epic`, `10/epic`)                                      | applied (prose, trailer, 8 table rows)                                               |
| Chaotic Power → anarchic power + alignment line                                                                   | applied (heading, description, 2 table rows)                                         |
| Holy Power + alignment line                                                                                       | applied                                                                              |
| Lawful Power → axiomatic power + alignment line                                                                   | applied (heading, description, 2 table rows)                                         |
| Unholy Power + alignment line                                                                                     | applied                                                                              |
| Unerring Accuracy (new description)                                                                               | applied                                                                              |
| Ironskin (new description, DR 15/adamantine)                                                                      | applied                                                                              |
| Universal Elemental Resistance, Major → universal energy resistance, greater (308,000 gp; 154,000 gp + 13,080 XP) | applied (heading, row, trailer)                                                      |
| Universal Elemental Resistance, Minor → universal energy resistance, minor (84,000 gp)                            | **not-held** — the chapter carries no such entry or table row; held for adjudication |
| Universal Elemental Immunity → universal energy immunity                                                          | applied (heading, row)                                                               |
| Rods: Invulnerability (natural armor enhancement; DR 15/adamantine)                                               | applied                                                                              |
| Staffs: DMG save-DC / caster-level rule                                                                           | applied (section intro)                                                              |
| Intelligent Items: hybrid-systems note                                                                            | applied (section note)                                                               |
| Golem Armor (DR 15/adamantine); Invulnerable Coat of Arnd (DR 10/epic)                                            | applied                                                                              |

## Held anomalies found during application (chapter file; ruled 2026-12-16)

| Location                            | Printed                                                     | Note                                                                                                                                                                                         |
| ----------------------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `CREATING EPIC MAGIC ITEMS.txt:546` | `hut they cannot he overcome` (Axiomatic Power description) | **resolved 2026-12-16** — user ruling: `but they cannot be overcome`; canon fixed                                                                                                            |
| `CREATING EPIC MAGIC ITEMS.txt:564` | `deals + 3d6 points` (Unholy Power description)             | **resolved 2026-12-16** — stray space dropped; canon fixed                                                                                                                                   |
| `CREATING EPIC MAGIC ITEMS.txt:663` | orphan trailer `Caster Level: … regenerate; …`              | **resolved 2026-12-16** — the `Rapid Healing:` heading restored before the trailer (entry reattached); the printed description itself is lost to the transcription and its absence is pinned |
| (absent)                            | Universal Elemental Resistance, Minor                       | see the **active-pending** disposition above                                                                                                                                                 |

## Typed facts

- `progression.epicPrestigeProgressionsById` — 11 epic prestige-class progressions with their prose
  rules, bonus feat lists, and level tables (where printed).
- `skills.epicUpdate` — the skill reassignments (Alchemy, Intuit Direction, Read Lips) and the Scry
  tasks converted to caster level checks (DC 30 / DC 50 / opposed, minimum 21st).
- `feats.epicUpdate` — the 18-row New or Revised Epic Feats table, the two renames (Beast Companion
  → Magical Beast Companion; Trap Sense → Epic Trapfinding), the eliminated Beast Wild Shape, and 19
  revised feat blocks (including Improved Flyby Attack and the Magical Beast Companion lists).
  Improved Ki Strike cross-references `inventory.magicItemCreation.epicCrafting.epicWeapon` (the
  adjudicated epic-weapon definition).
- `feats.epicUpdate.exampleSpecialEpicCohorts` — the printed Example Special Epic Cohorts table (16
  rows: creature, alignment, level equivalent) typed beside Epic Leadership; the feat description
  keeps its prose only (epic audit 2026-12-16).
- `companions.epicMonsterUpdate` — the cold/fire subtype updates, the Overcoming Damage Reduction
  table (13 rows) with the natural-weapon epic/magic treatment lists, and the Ruin Swarm.
- `skills.conversion30to35` / `feats.conversion30to35` — the generic 3.0-to-3.5 conversion tables
  (10 skill rows, 5 feat rows).
- `inventory.epicMagicItems.updateApplied` — the dispositions table above, machine-readable.
