# D&D 3.5 rules core

A source-backed D&D 3.5 rules core for campaign play. It provides a generated JSON catalogue, Python
helpers for character sheets and encounter state, a DM-side campaign ledger with an enforced player
boundary, and local regression tests. It is not a released app, a character sheet UI, or a complete
combat engine.

## Capabilities and implementation

- **Canon:** The TXT files preserve the rules and explicit campaign rulings. Each canon file lives
  in its book's folder — `PHB/`, `DMG/`, `MM/`, `ELH/`, `HOUSE/`, `RC/`, `UA/`, `SS/` — and the
  folder is the attribution: `sources[file].book` derives from it. Living documents are in `docs/`
  and the audit ledgers in `audits/`; the Rules Compendium's topic files sit in `RC/` and populate
  the precedence-ranked `rulesDigest`.
- **Campaign-agnostic scope:** Rules content, treasure and prose may borrow ideas from campaign
  settings, but nothing with a firm campaign identity. Named settings, nations, deities,
  organisations and setting-proprietary nouns (such as dragonshards) stay out; core-rulebook
  concepts (the DMG special materials, core monsters) are the vocabulary.
- **Shared data:** [`dnd-core.json`](dnd-core.json) contains definitions, typed mechanics, source
  references, and dynamic tooltip descriptors. A reference entry does not imply automatic
  resolution.
- **Campaign state:** Character choices, encounter state, inventory instances, and custom magic-item
  definitions live outside the shared catalogue. The [integration guide](docs/integration-guide.md)
  shows how to pass them to the helpers.

| Capability                             | What it supports                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Where to look                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rules data and source checks           | Shared rules, source descriptions, typed records, and audits for broken references and text differences. The TXT files are the rules baseline, including table rulings. A fidelity suite re-derives the typed magic-item prices, caster levels, and payloads from the cited source lines on every run.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | [`dnd-core.json`](dnd-core.json), [`organize_core.py`](tools/organize_core.py), [`audit_core.py`](tools/audit_core.py), [`source_audit.py`](tools/source_audit.py), [`test_magic_item_fidelity.py`](tools/test_magic_item_fidelity.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Character advancement                  | XP thresholds, multiclass XP penalties, ordered class levels, multiclass and epic progression, feat selection with current-state prerequisite revalidation, alignment eligibility checks, and exact per-level HP, ability, skill, and feat records for loss and restoration.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | [`character_advancement.py`](tools/character_advancement.py), [`level_history.py`](tools/level_history.py), [`level_choices.py`](tools/level_choices.py), [`feat_selection.py`](tools/feat_selection.py), [`feat_categories.py`](tools/feat_categories.py), [`alignment.py`](tools/alignment.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Domains and alignment state            | One-step alignment prerequisites for all 39 domains, first-level cleric domain selection with level-loss handling, the DM-fiat cleric deity prompt, and mid-game alignment changes whose class repercussions apply automatically.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | [`domain_selection.py`](tools/domain_selection.py), [`alignment_change.py`](tools/alignment_change.py), [Cleric domains](docs/integration-guide.md#cleric-domains), [Changing alignment](docs/integration-guide.md#changing-alignment-mid-game)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Character-sheet totals                 | Ability modifiers, AC, attacks, saves, skills, class-ability and racial trait numbers, weapon and armor proficiency from the recorded classes, senses, equipment fit, load, type-based modifier stacking, and confirmed actor-state projection for active spells and conditions.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | [`derived_stats.py`](tools/derived_stats.py), [`actor_state.py`](tools/actor_state.py), [`class_abilities.py`](tools/class_abilities.py), [`creature_size.py`](tools/creature_size.py), [`sheet_effects.py`](tools/sheet_effects.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Skills                                 | Specialty-aware purchases, domain class skills and bonus feats, trained checks, source-verified synergies, and conditional familiar master benefits. Familiar skill totals require separately confirmed allocations and modifiers.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | [`skill_rules.py`](tools/skill_rules.py), [`test_skill_rules.py`](tools/test_skill_rules.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Items and inventory                    | Persistent item instances, nested containers, equipment, transfers, tracked storage, and dropped gear that stays visible until recovered or explicitly left behind. Mundane buying and selling use a shared purse; level-one generation has a separate shortlist. Checkout loans record a keeper-to-borrower handoff with an optional campaign-clock due time and return.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | [`item_custody.py`](tools/item_custody.py), [`item_purchase.py`](tools/item_purchase.py), [`item_checkout.py`](tools/item_checkout.py), [item lifecycle](docs/item-lifecycle.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Magic arms and armor                   | Compose supported weapons, armor, and shields from a base, material, and typed properties. Register them as loot without crafting prerequisites, or preview eligible crafting choices, sourced prices, and typed creation-policy rules (prerequisite-spell costs by family, spend timing, one-item limit, bonus caps, and the weapon glow decision). Supported effects feed the sheet and selected encounter helpers.                                                                                                                                                                                                                                                                                                                                                                                                                                              | [`magic_item_creation.py`](tools/magic_item_creation.py), [`composed_items.py`](tools/composed_items.py), [`item_combat.py`](tools/item_combat.py), [creation design](docs/magic-item-creation-design.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Magic accessories and wondrous items   | Source-linked catalogue; supported passive gear, immediate wand/staff powers (with typed creation charges separate from found-item counts), single-use scrolls and doses, metamagic rods, wondrous elixirs, timed spell-equivalent powers, and tome study. The item machines ride the same inventory state: command words, summon items (figurines, stone horses, bags of tricks), typed containers, spell-storing rings and the prism, crystal-ball scrying, elemental-command rings, the scabbard's blade relation, the elemental commanding vessels, the powders-and-salves consumables, the sounded instruments, the storage-and-scrying pieces, the oddballs, the wearables, the big machines (flask, cubes, mirrors, gate, well), and the thirteen artifacts on the artifact machines. Unresolved items remain reference-only or require confirmed outcomes. | [`magic_item_use.py`](tools/magic_item_use.py), [`wondrous_items.py`](tools/wondrous_items.py), [`item_command_word.py`](tools/item_command_word.py), [`item_summons.py`](tools/item_summons.py), [`item_containers.py`](tools/item_containers.py), [`spell_storing.py`](tools/spell_storing.py), [`crystal_ball.py`](tools/crystal_ball.py), [`elemental_command.py`](tools/elemental_command.py), [`elemental_vessels.py`](tools/elemental_vessels.py), [`consumable_powders.py`](tools/consumable_powders.py), [`robe_of_bones.py`](tools/robe_of_bones.py), [`instruments.py`](tools/instruments.py), [Activation design](docs/magic-item-activation-design.md), [wondrous workflows](docs/integration-guide.md#wondrous-item-definitions-and-effects) |
| Specific cursed loot                   | Grant through normal custody with a DM-chosen apparent name. A player inventory view hides true definition details until a confirmed reveal, tracked per observer; the campaign ledger adjudicates identification per the corpus convention (identify's 1%/caster-level roll, analyze dweomer's confirmed save). The typed don and use triggers, consumable traps, and the hypnosis-ball reader fire through the cursed-trap transactions.                                                                                                                                                                                                                                                                                                                                                                                                                         | [`cursed_items.py`](tools/cursed_items.py), [`cursed_traps.py`](tools/cursed_traps.py), [Concealed loot](docs/integration-guide.md#dm-loot-and-concealed-item-identities), [`loot_visibility.py`](tools/loot_visibility.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Campaign ledger and DM layer           | The authoritative campaign ledger: party roster, item custody, DM grants with concealed identities, the corpus identification conventions (identify 1%/caster level on cursed items, analyze dweomer with a confirmed save, tracked per observer), recorded purchases, sales, and treasure awards, XP awards, the campaign clock — DM-side only, moved solely by the DM in safe circumstances (never overruling rule-owned durations; combat resolves on the same clock; fiat refuses while an encounter is active) — and the adjudication rulings log. The player layer receives allowlisted views and never the ledger or the clock.                                                                                                                                                                                                                             | [`campaign_ledger.py`](tools/campaign_ledger.py), [`loot_visibility.py`](tools/loot_visibility.py) [DM layer](docs/integration-guide.md#campaign-ledger-and-the-dm-layer)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Equipment and transport                | Primary/offhand equipment slots, two-weapon routines, physical damage types, shield bashes and spikes, masterwork and material effects, contextual skill tools, pack loads, vehicle payloads, stated container content limits, container wear slots, and mount-only saddlebags.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | [`equipment_slots.py`](tools/equipment_slots.py), [`damage_types.py`](tools/damage_types.py), [`locked_gauntlet.py`](tools/locked_gauntlet.py), [`pack_animals.py`](tools/pack_animals.py), [`vehicle_load.py`](tools/vehicle_load.py), [`animal_training.py`](tools/animal_training.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Familiars and animal companions        | Shared creature definitions, acquisition and advancement, source-confirmed skill deltas and safe effect overlays; unconfirmed embedded bonuses and attack abilities stay pending.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | [`companion_sheet.py`](tools/companion_sheet.py), [`improved_familiars.py`](tools/improved_familiars.py), [`animal_companions.py`](tools/animal_companions.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Mounted play                           | Riding and driven draft assignments, tack and load checks, mounted actions, multi-role mount candidates and unusual-mount purchase records, and Paladin mount calling (including alternative mounts by size and level), dismissal, and gear access. The mount-slot relation binds hooves, barding, saddle, bridle, harness, yoke, and vehicle wear to actors recorded as mounts in the ledger.                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | [`mounted.py`](tools/mounted.py), [`mounted_encounter.py`](tools/mounted_encounter.py), [`paladin_mount.py`](tools/paladin_mount.py), [`creature_roles.py`](tools/creature_roles.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Spellcasting                           | Per-class slots, preparation and recovery, spellbooks, component checks, metamagic, casting plans, concentration timing, supported buff and defense projections, separate airborne spell modes, and arcane spell failure from worn armor and shields.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | [`spellcasting.py`](tools/spellcasting.py), [`effect_state.py`](tools/effect_state.py), [`aerial_modes.py`](tools/aerial_modes.py), [`spell_components.py`](tools/spell_components.py), [`spellbooks.py`](tools/spellbooks.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Experience awards and encounter levels | The printed award and encounter tables run end to end: DMG XP awards (2\u20136) with fractional CRs and the CR-above-20 note, the six-step party division with one exact split and half-up rounding, Encounter Numbers (3\u20131) in both directions with mixed pairs and doubling, and Encounter Difficulty (3\u20132) \u2014 extended to epic levels by the ELH\u2019s own tables and printed formulas (party levels 21st\u201340th and above, including encounter mixes from the printed "Any" rule row). Unsupported cells raise and are ad hoc by DM decision.                                                                                                                                                                                                                                                                                                | [`experience.py`](tools/experience.py), [`experience_rules.py`](tools/experience_rules.py), [Experience awards and encounter levels](docs/integration-guide.md#experience-awards-and-encounter-levels)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Encounters and conditions              | Turn budgets and cast timing with composition enforcement (swift, five-foot-step, immediate, once-per-round claims, and opportunity-attack spends on the encounter's round ledger), roster-bound custody availability, shared attack-roll and critical resolution, campaign time chunks that stop at deadlines, encounter-to-downtime handoff, and supported condition transitions and cures.                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | [`game_time.py`](tools/game_time.py), [`attack_resolution.py`](tools/attack_resolution.py), [`encounter_conditions.py`](tools/encounter_conditions.py), [`condition_rules.py`](tools/condition_rules.py), [`condition_cures.py`](tools/condition_cures.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Damage, healing, and drain             | HP and temporary HP, typed DR and bypass, energy defenses, nonlethal damage, stabilization, and negative-level or restoration bookkeeping.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | [`injury.py`](tools/injury.py), [`damage_reduction.py`](tools/damage_reduction.py), [`negative_levels.py`](tools/negative_levels.py), [`drain_history.py`](tools/drain_history.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

## Current state and development direction

Keep definitions and references in the core; keep private item identities, the campaign clock, and
adjudication records in campaign ledgers. The DM layer exists as a library
([`campaign_ledger.py`](tools/campaign_ledger.py)): an authoritative ledger the player layer never
holds — party, custody, concealed grants, identification with per-observer reveals, recorded
economy, a DM-granted campaign clock on which combat resolves, and the rulings log. The player
boundary is an exact allowlist and fail-closed guards, not authentication. One recorded session
composes all of it end to end (`tools/test_session_scenario.py`, whose integration clusters run the
machine inventory across one ledger, clock, effects pipeline, and receipt space per
[the integration pass plan](audits/INTEGRATION-PASS.md)), and `audit_docs.py` keeps the
documentation naming only what the repository has. DM-prep layers build on the ledger: the
session-zero campaign setup with its content allowlists (`campaign_setup.py`), the named NPC roster,
DM-authored custom item, spell, and effect definitions (`custom_definitions.py`), and printed-table
encounter prep (`encounter_prep.py`). Both halves of the game persist as editable JSON with
fail-closed schema-versioned envelopes: the DM campaign file (`campaign_save.py`) and the portable
player files (`player_save.py`) — builds, entourage actors, and inventory — and player sheets
interact directly through typed receipts (`player_interactions.py`): aid another, allies' buffs, and
item swaps. Content provenance is logged as it enters play (`content_provenance.py`): the DM-side
content log records where every item, race, class, and monster came from, and
`campaign_setup.check_content_allowed` cross-checks it against the setup's source allowlists.

## Treasure generation

`tools/treasure.py` generates the source table's three independent coin, goods, and item results for
treasure levels 1–20; levels 21–30 use the 20th-level row plus the listed additional major-item
rolls. It resolves nested tables, matches IDs within the rolled catalogue and cites source lines.
The roll tables are typed into `dnd-core.json` at build time
([core-first design](docs/core-first-design.md)); the generator reads the core only. Each gem or art
object has a descriptive name, prose describing its visible qualities and a separate appraised
price. The generator selects from 120 gem entries and 240 art designs. Gems roll size and quality
independently. Art appraisals first choose a design-assigned primary-material category, then a
concrete material within that category; selected material can affect both estimated weight and
appraisal value. Decorative materials and embellishments are separate traits. Craftsmanship and
condition respect traits built into the design. See
[goods appraisal](audits/TREASURE-AUDIT.md#goods-appraisal) for probabilities and multipliers. Check
`followUpRequired` on the preview and `followUpReason` on flagged items before awarding loot. The
Ring of Meld into Stone resolves separately from the earth elemental command ring. Grouped spells
and potion/oil forms expose `itemChoices` for the DM. Major scroll rolls 86–95 select 8th level and
96–100 select 9th level. This is a read-only DM preview; it does not add treasure to a ledger or
assign ownership. Resolved catalogue-backed items expose `weightLb` from their canonical base item.
Gem and art weights use an explicit estimate model (`weightBasis` records the profile and material);
the model is not canon, and unresolved inputs stay `null` rather than weightless. The model
preserves the source-listed 10 lb solid-gold idol. See the
[treasure audit](audits/TREASURE-AUDIT.md) for assumptions and limitations.

```sh
python -m tools.treasure 5 --seed 123  # Reproducible JSON preview; omit --seed for random rolls
```

## Experience awards and encounter levels

[`tools/experience.py`](tools/experience.py) runs the printed award and encounter tables end to end
and reads only the core; the pure policy math lives in
[`tools/experience_rules.py`](tools/experience_rules.py) with no I/O. `award_for` gives one
character's base award: the DMG table at levels 1\u201320 (including fractional CRs and the
CR-above-20 doubling note), the ELH table at levels 21st\u201340th, and the ELH's printed formulas
above the printed ranges. `experience_awards` runs the printed six-step party division with one
exact split and a half-up rounding of each share. On the encounter side, `creature_count_options`,
`encounter_levels_for_group`, `mixed_pair_for_el`, `encounter_level_by_doubling`, and
`encounter_difficulty` cover selection and difficulty from Encounter Numbers (3\u20131) up through
the epic Table 3\u20138 \u2014 its printed "Any" rule row generates every party level the printed
rows omit (31st\u201339th and above 40th), so nothing is invented. Printed cells rule; anything the
tables mark unsupported (eight or more CRs apart, groups of thirteen or more) raises and is ad hoc
by DM decision. The ELH tables are task-authorized agent intake, DM-verified cell-by-cell against
the DM's hand transcription (2026-12-14). See
[Experience awards and encounter levels](docs/integration-guide.md#experience-awards-and-encounter-levels)
for the API and
[pending decisions](docs/pending-rules.md#epic-encounter-and-experience-award-questions-elh-tables-38-39)
for the open source questions.

## Ranked next tasks

These are project proposals rather than approved rules changes. Impact reflects breadth of play and
user value; each task should retain the project's source-backed, fail-closed boundaries.

| Rank | Impact | Task                                                             | Why it matters / first step                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ---- | ------ | ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Done   | **Define and deliver encounter difficulty and XP awards.**       | Delivered: the DMG Experience Point Awards (2–6), Encounter Numbers (3–1), and Encounter Difficulty (3–2) tables are transcribed (DM-verified against a hand transcription) and typed as `mechanics.experienceAwards` and `mechanics.encounterLevels`; `tools/experience.py` reads only the core for award division, encounter selection, and difficulty mix. Epic extension (ELH Tables 3–8/3–9, DM-verified cell-by-cell against the DM's hand transcription): levels 21st–40th and above run through `mechanics.epicExperienceAwards` and `mechanics.epicEncounterNumbers`, the printed epic formulas, and the printed "Any" rule row. Source questions (all resolved 2026-12-14): [pending decisions](docs/pending-rules.md#encounter-and-experience-award-questions) and the [epic record](docs/pending-rules.md#epic-encounter-and-experience-award-questions-elh-tables-38-39). |
| 2    | High   | **Choose the combat-engine boundary and unify turn resolution.** | Existing initiative, budgets, attacks, maneuvers, conditions, and membership are separate workflows; a single resolver could make common encounters safer and easier to use. Two owner rulings bound the choice (2026-12-16): the project is TotM-only (no grid or map geometry will be modeled), and every roll or effect the player did not explicitly roll goes to the DM first so the DM can fudge behind the digital DM screen. Decide which reactions and world facts a resolver computes versus what stays DM-mediated. See [combat composition](docs/combat-composition-design.md) and [pending decisions](docs/pending-rules.md#encounter-and-combat-scope).                                                                                                                                                                                                                  |
| 3    | Parked | **Settle the hireling/follower economy, then implement it.**     | Wages and cohort rules are transcribed, but danger pay, the follower/hireling distinction, and eligible NPC classes are unresolved — the owner has no system in mind yet (2026-12-16) and the topic is parked. See [pending decisions](docs/pending-rules.md#hireling-and-follower-economy).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 4    | Medium | **Build an overland encounter and travel loop.**                 | Movement and travel rules are represented, but encounter tables, hazards, and pacing are not. The owner has supplementary source material in hand; identify and transcribe the required source tables (candidates in [pending decisions](docs/pending-rules.md#later-source-intake)) before designing random encounter or hazard resolution. See [pending decisions](docs/pending-rules.md#encounter-and-combat-scope).                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 5    | Medium | **Prototype a multi-user service boundary.**                     | The campaign ledger, persistence, and operations facade provide a foundation, but the player view is not authentication or authorization. Define identity, DM permissions, persistence/recovery, and deployment threat model before exposing a service. See [`campaign_save.py`](tools/campaign_save.py), [`operations.py`](tools/operations.py), and the [integration guide](docs/integration-guide.md).                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |

The former item and feat coverage milestones are delivered; remaining reference-only item records
have deliberate boundaries, documented in [`UNTYPED-ENTRIES.md`](audits/UNTYPED-ENTRIES.md). Dynamic
sheet explanations remain a smaller quality-of-life opportunity, not a top-five project milestone.
The drift audit's freeze map is complete — condition and spell-effect payloads included
([drift audit](audits/DRIFT-AUDIT.md)); every numeric and string payload family is now pinned or
re-derived against canon.

**The DM has the final say.** Automatically apply only confirmed numeric effects on the recipient's
sheet. Effects beyond the recipient or without a sheet-number change keep their source text for
player and DM adjudication. Explicit helpers can calculate outcomes from facts the table supplies;
typed data alone doesn't authorize an effect. Record one-off rulings in character or encounter
state, not in shared canon. Two standing owner rulings (2026-12-16) sharpen this boundary: the
project is **TotM-only** — no grid or map geometry is modeled, only scene composition receipts — and
every roll or effect the player did not explicitly roll is **pushed to the DM before any result
reaches a player**, so the DM can fudge behind the digital DM screen.

Creature template records are embedded in `dnd-core.json` under
`companions.templateCatalogue.templatesById`. Source-linked examples and template listings remain
references unless an application path explicitly says otherwise; keeping records in the core does
not mean every template is automatically applied to a character.

## Refresh and verify

From the repository root, with Python 3.9 or later (CI runs the same suite via
[`.github/workflows/verify.yml`](.github/workflows/verify.yml) on every pull request):

```sh
python tools/organize_core.py                    # Refresh generated data
python tools/organize_core.py --check            # Check that it is up to date
python tools/format_canon.py --check             # Check canonical TXT formatting
python tools/audit_core.py                       # Check structure and references
python tools/source_audit.py                     # Compare retained text against TXT sources
python tools/audit_docs.py                       # Check the docs name only what exists
python tools/normalize_templates.py --check     # Verify embedded template records in dnd-core.json
python tools/untyped_entries.py --check          # Check the generated untyped-entries list
python -m unittest discover -s tools -t .       # Run the tests
```

Or run the non-mutating check/test pass as one command:

```sh
python tools/verify.py
```

### Documentation formatting

Markdown uses the pinned Prettier configuration: 100-column prose and consistent headings, lists,
and tables. Embedded code examples are not reformatted. With Node.js and npm installed, run:

```sh
npm ci                  # Install the pinned documentation formatter
npm run format:docs     # Format Markdown files
npm run check:docs      # Check formatting without changing files
```

This is optional tooling for documentation; the Python checks above do not require npm. Canonical
TXT sources and generated JSON are not formatted by these commands.

### Canon TXT formatting

Canonical TXT uses UTF-8, LF line endings, a final newline, and tab-separated table cells without
padding. Empty final cells retain their trailing tabs. The line-oriented format preserves rule text,
section boundaries, and source line references: do not reflow paragraphs or convert tables to
Markdown. To format or check all root-level TXT sources, use:

```sh
python tools/format_canon.py          # Format canonical TXT sources
python tools/format_canon.py --check  # Check formatting without changing files
```

Regenerate and verify the core after editing the canon, as described above.

The generator refreshes source-backed catalogs, descriptions, and source anchors. Some class, spell,
and skill fields still come from the existing JSON; the generator does not rebuild every record from
scratch. `--check` therefore proves generator stability against the current JSON, not that every
field is freshly derived from canon text.

## When changing generated core data

Before adding a field to `dnd-core.json`, check whether another record already owns the same
mechanical fact. Prefer a stable ID reference or a lookup derived by the consumer over a serialized
copy. Keep source prose, distinct variants, and intentional overrides; do not treat their
resemblance as duplication. Update the generator and affected consumers together, add a regression
check when consolidating a shared fact, and note other duplicates you discover in `CANON-AUDIT.md`.

**Maintain rule tooltips alongside the rules.** When adding or changing a wired rule, check whether
`dnd-core.json`'s `ruleTooltips` needs a reference or an update to its context-aware fields. If a
helper's output changes, update any affected bindings in
[`tools/tooltip_catalog.py`](tools/tooltip_catalog.py) (evaluated via
[`tools/rule_dialogues.py`](tools/rule_dialogues.py)) and test them against the helper's output.
Keep rule values in their owning records, regenerate the core, and run the checks above. See
[Rule dialogues and dynamic tooltips](docs/rule-dialogues.md) for the catalogue format and the
distinction between reference, display, and resolution.

## More detail

- [Integration guide](docs/integration-guide.md) — data layout, sheet effects, progression,
  equipment, spellcasting, and encounter state.
- [Rule dialogues and dynamic tooltips](docs/rule-dialogues.md) — tooltip catalogue format,
  context-aware bindings, and display versus resolution boundaries.
- [Creature template design](docs/template-design.md) — embedded catalogue, form and persistence
  model, and open template rulings.
- [Canon audit](audits/CANON-AUDIT.md) — source coverage, extraction notes, magic-item fidelity
  audit, and the registry of deliberately unimplemented rules.
- [Item-system audit](audits/ITEM-SYSTEM-AUDIT.md) — the whole-system verdict and the current gap
  dispositions.
- [Treasure audit](audits/TREASURE-AUDIT.md) — treasure generation assumptions, goods and art
  appraisals, and the hoard audit findings with their landed fixes.
- [Mechanics wiring audit](audits/MECHANICS-AUDIT.md) — how typed records wire canonical facts
  through machinery; findings F1–F6, all landed.
- [Drift-proofing audit](audits/DRIFT-AUDIT.md) — the freeze map: what re-derives from canon, what
  is pinned, and the D1–D6 guards that keep every typed home honest.
- [Bestiary audit](audits/BESTIARY-AUDIT.md) — monster stat-line arithmetic, player-race trait
  bridges, and creature-template parsing: two transcription slips corrected, the deviating published
  figures pinned.
- [Abilities audit](audits/ABILITIES-AUDIT.md) — class tables from their rate vocabulary,
  breath-weapon and spell-DC derivations, and every creature special ability bridged to its own
  text.
- [Magic item audit](audits/MAGIC-ITEM-AUDIT.md) — hoard magic-item generation and the item-creation
  mechanic: price ladders and policy re-derived, property prices bridged, printed conflicts pinned.
- [Work history](HISTORY.md) — the historical class of file: the append-only, dated, commit-anchored
  slice record that keeps the audits declarative.
- [Integration pass plan](audits/INTEGRATION-PASS.md) — the executed five-stage, all-machines
  composition plan with its cross-machine pins and definition of done.
- [Untyped entries](audits/UNTYPED-ENTRIES.md) — the generated caller adjudication list of every
  reference-only definition with its canon text.
- [Item lifecycle rules](docs/item-lifecycle.md) — identity, ownership transfer, and recovery of
  dropped items.
- [Pending decisions and source questions](docs/pending-rules.md) — open choices and unresolved
  canon questions only still open.
- [Item custody design](docs/item-custody-design.md) — inventory locations, ownership, equipment,
  containers, and absent mounts.
- [Magic item creation design](docs/magic-item-creation-design.md) — recipe composition,
  eligibility, pricing, and crafting lifecycle.
- [Core-first design](docs/core-first-design.md) — `dnd-core.json` as the single runtime source: the
  corpus stays intake and archival record; the typed `treasure` roll tables close the last runtime
  canon read, baked catalogue matches replace roll-time name matching, the goods catalogue reads the
  core (its sidecar stays the intake), and the scroll-activation and object-hit-point rules move out
  of code into typed mechanics entries.
- [Magic accessory and activation plan](docs/magic-item-activation-design.md) — rings, potions,
  scrolls, wands, staffs, and rods.
