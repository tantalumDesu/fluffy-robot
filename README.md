# D&D 3.5 rules core

A source-backed D&D 3.5 rules core for this campaign. It provides a generated JSON catalogue, Python
helpers for character sheets and encounter state, a DM-side campaign ledger with an enforced player
boundary, and local regression tests. It is not a released app, a character sheet UI, or a complete
combat engine.

## Capabilities and implementation

- **Canon:** The TXT files preserve the rules and explicit campaign rulings.
- **Shared data:** [`dnd-core.json`](dnd-core.json) contains definitions, typed mechanics, source
  references, and dynamic tooltip descriptors. A reference entry does not imply automatic
  resolution.
- **Campaign state:** Character choices, encounter state, inventory instances, and custom magic-item
  definitions live outside the shared catalogue. The [integration guide](integration-guide.md) shows
  how to pass them to the helpers.

| Capability                           | What it supports                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Where to look                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Rules data and source checks         | Shared rules, source descriptions, typed records, and audits for broken references and text differences. The TXT files are the rules baseline, including table rulings. A fidelity suite re-derives the typed magic-item prices, caster levels, and payloads from the cited source lines on every run.                                                                                                                                                                                                                                                                                                                                                                | [`dnd-core.json`](dnd-core.json), [`organize_core.py`](tools/organize_core.py), [`audit_core.py`](tools/audit_core.py), [`source_audit.py`](tools/source_audit.py), [`test_magic_item_fidelity.py`](tools/test_magic_item_fidelity.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Character advancement                | XP thresholds, multiclass XP penalties, ordered class levels, multiclass and epic progression, feat selection with current-state prerequisite revalidation, alignment eligibility checks, and exact per-level HP, ability, skill, and feat records for loss and restoration.                                                                                                                                                                                                                                                                                                                                                                                          | [`character_advancement.py`](tools/character_advancement.py), [`level_history.py`](tools/level_history.py), [`level_choices.py`](tools/level_choices.py), [`feat_selection.py`](tools/feat_selection.py), [`feat_categories.py`](tools/feat_categories.py), [`alignment.py`](tools/alignment.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Domains and alignment state          | One-step alignment prerequisites for all 39 domains, first-level cleric domain selection with level-loss handling, the DM-fiat cleric deity prompt, and mid-game alignment changes whose class repercussions apply automatically.                                                                                                                                                                                                                                                                                                                                                                                                                                     | [`domain_selection.py`](tools/domain_selection.py), [`alignment_change.py`](tools/alignment_change.py), [Cleric domains](integration-guide.md#cleric-domains), [Changing alignment](integration-guide.md#changing-alignment-mid-game)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Character-sheet totals               | Ability modifiers, AC, attacks, saves, skills, class-ability and racial trait numbers, weapon and armor proficiency from the recorded classes, senses, equipment fit, load, type-based modifier stacking, and confirmed actor-state projection for active spells and conditions.                                                                                                                                                                                                                                                                                                                                                                                      | [`derived_stats.py`](tools/derived_stats.py), [`actor_state.py`](tools/actor_state.py), [`class_abilities.py`](tools/class_abilities.py), [`creature_size.py`](tools/creature_size.py), [`sheet_effects.py`](tools/sheet_effects.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Skills                               | Specialty-aware purchases, domain class skills and bonus feats, trained checks, source-verified synergies, and conditional familiar master benefits. Familiar skill totals require separately confirmed allocations and modifiers.                                                                                                                                                                                                                                                                                                                                                                                                                                    | [`skill_rules.py`](tools/skill_rules.py), [`test_skill_rules.py`](tools/test_skill_rules.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Items and inventory                  | Persistent item instances, nested containers, equipment, transfers, tracked storage, and dropped gear that stays visible until recovered or explicitly left behind. Mundane buying and selling use a shared purse; level-one generation has a separate shortlist. Checkout loans record a keeper-to-borrower handoff with an optional campaign-clock due time and return.                                                                                                                                                                                                                                                                                             | [`item_custody.py`](tools/item_custody.py), [`item_purchase.py`](tools/item_purchase.py), [`item_checkout.py`](tools/item_checkout.py), [item lifecycle](item-lifecycle.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Magic arms and armor                 | Compose supported weapons, armor, and shields from a base, material, and typed properties. Register them as loot without crafting prerequisites, or preview eligible crafting choices, sourced prices, and typed creation-policy rules (prerequisite-spell costs by family, spend timing, one-item limit, bonus caps, and the weapon glow decision). Supported effects feed the sheet and selected encounter helpers.                                                                                                                                                                                                                                                 | [`magic_item_creation.py`](tools/magic_item_creation.py), [`composed_items.py`](tools/composed_items.py), [`item_combat.py`](tools/item_combat.py), [creation design](magic-item-creation-design.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Magic accessories and wondrous items | Source-linked catalogue; supported passive gear, immediate wand/staff powers (with typed creation charges separate from found-item counts), single-use scrolls and doses, metamagic rods, wondrous elixirs, timed spell-equivalent powers, and tome study. The item machines ride the same inventory state: command words, summon items (figurines, stone horses, bags of tricks), typed containers, spell-storing rings and the prism, crystal-ball scrying, elemental-command rings, the scabbard's blade relation, the elemental commanding vessels, and the powders-and-salves consumables. Unresolved items remain reference-only or require confirmed outcomes. | [`magic_item_use.py`](tools/magic_item_use.py), [`wondrous_items.py`](tools/wondrous_items.py), [`item_command_word.py`](tools/item_command_word.py), [`item_summons.py`](tools/item_summons.py), [`item_containers.py`](tools/item_containers.py), [`spell_storing.py`](tools/spell_storing.py), [`crystal_ball.py`](tools/crystal_ball.py), [`elemental_command.py`](tools/elemental_command.py), [`elemental_vessels.py`](tools/elemental_vessels.py), [`consumable_powders.py`](tools/consumable_powders.py), [`robe_of_bones.py`](tools/robe_of_bones.py), [`instruments.py`](tools/instruments.py), [Activation design](magic-item-activation-design.md), [wondrous workflows](integration-guide.md#wondrous-item-definitions-and-effects) |
| Specific cursed loot                 | Grant through normal custody with a DM-chosen apparent name. A player inventory view hides true definition details until a confirmed reveal, tracked per observer; the campaign ledger adjudicates identification per the corpus convention (identify's 1%/caster-level roll, analyze dweomer's confirmed save). The typed don and use triggers, consumable traps, and the hypnosis-ball reader fire through the cursed-trap transactions.                                                                                                                                                                                                                            | [`cursed_items.py`](tools/cursed_items.py), [`cursed_traps.py`](tools/cursed_traps.py), [Concealed loot](integration-guide.md#dm-loot-and-concealed-item-identities), [`loot_visibility.py`](tools/loot_visibility.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Campaign ledger and DM layer         | The authoritative campaign ledger: party roster, item custody, DM grants with concealed identities, the corpus identification conventions (identify 1%/caster level on cursed items, analyze dweomer with a confirmed save, tracked per observer), recorded purchases, sales, and treasure awards, XP awards, the campaign clock — DM-side only, moved solely by the DM in safe circumstances (never overruling rule-owned durations; combat resolves on the same clock; fiat refuses while an encounter is active) — and the adjudication rulings log. The player layer receives allowlisted views and never the ledger or the clock.                                | [`campaign_ledger.py`](tools/campaign_ledger.py), [`loot_visibility.py`](tools/loot_visibility.py) [DM layer](integration-guide.md#campaign-ledger-and-the-dm-layer)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Equipment and transport              | Primary/offhand equipment slots, two-weapon routines, physical damage types, shield bashes and spikes, masterwork and material effects, contextual skill tools, pack loads, vehicle payloads, stated container content limits, container wear slots, and mount-only saddlebags.                                                                                                                                                                                                                                                                                                                                                                                       | [`equipment_slots.py`](tools/equipment_slots.py), [`damage_types.py`](tools/damage_types.py), [`locked_gauntlet.py`](tools/locked_gauntlet.py), [`pack_animals.py`](tools/pack_animals.py), [`vehicle_load.py`](tools/vehicle_load.py), [`animal_training.py`](tools/animal_training.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Familiars and animal companions      | Shared creature definitions, acquisition and advancement, source-confirmed skill deltas and safe effect overlays; unconfirmed embedded bonuses and attack abilities stay pending.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | [`companion_sheet.py`](tools/companion_sheet.py), [`improved_familiars.py`](tools/improved_familiars.py), [`animal_companions.py`](tools/animal_companions.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Mounted play                         | Riding and driven draft assignments, tack and load checks, mounted actions, multi-role mount candidates and unusual-mount purchase records, and Paladin mount calling (including alternative mounts by size and level), dismissal, and gear access. The mount-slot relation binds hooves, barding, saddle, bridle, harness, yoke, and vehicle wear to actors recorded as mounts in the ledger.                                                                                                                                                                                                                                                                        | [`mounted.py`](tools/mounted.py), [`mounted_encounter.py`](tools/mounted_encounter.py), [`paladin_mount.py`](tools/paladin_mount.py), [`creature_roles.py`](tools/creature_roles.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Spellcasting                         | Per-class slots, preparation and recovery, spellbooks, component checks, metamagic, casting plans, concentration timing, supported buff and defense projections, separate airborne spell modes, and arcane spell failure from worn armor and shields.                                                                                                                                                                                                                                                                                                                                                                                                                 | [`spellcasting.py`](tools/spellcasting.py), [`effect_state.py`](tools/effect_state.py), [`aerial_modes.py`](tools/aerial_modes.py), [`spell_components.py`](tools/spell_components.py), [`spellbooks.py`](tools/spellbooks.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Encounters and conditions            | Turn budgets and cast timing, shared attack-roll and critical resolution, campaign time chunks that stop at deadlines, encounter-to-downtime handoff, and supported condition transitions and cures.                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | [`game_time.py`](tools/game_time.py), [`attack_resolution.py`](tools/attack_resolution.py), [`encounter_conditions.py`](tools/encounter_conditions.py), [`condition_rules.py`](tools/condition_rules.py), [`condition_cures.py`](tools/condition_cures.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Damage, healing, and drain           | HP and temporary HP, typed DR and bypass, energy defenses, nonlethal damage, stabilization, and negative-level or restoration bookkeeping.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | [`injury.py`](tools/injury.py), [`damage_reduction.py`](tools/damage_reduction.py), [`negative_levels.py`](tools/negative_levels.py), [`drain_history.py`](tools/drain_history.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |

## Current state and development direction

Keep definitions and references in the core; keep private item identities, the campaign clock, and
adjudication records in campaign ledgers. The DM layer exists as a library
([`campaign_ledger.py`](tools/campaign_ledger.py)): an authoritative ledger the player layer never
holds — party, custody, concealed grants, identification with per-observer reveals, recorded
economy, a DM-granted campaign clock on which combat resolves, and the rulings log. The player
boundary is an exact allowlist and fail-closed guards, not authentication. One recorded session
composes all of it end to end (`tools/test_session_scenario.py`, whose integration clusters run the
machine inventory across one ledger, clock, effects pipeline, and receipt space per
[the integration pass plan](INTEGRATION-PASS.md)), and `audit_docs.py` keeps the documentation
naming only what the repository has.

Potential direction, roughly in impact order:

- **Encounter adjudication in the ledger.** Initiative already resolves on the campaign clock; the
  open question is what encounter membership means mechanically for custody availability and shared
  party state — recorded in [pending rules](pending-rules.md) until the table decides.
- **The reference-only item tail.** Every family's recorded design need is typed through the item
  machines, and the five-stage all-machines integration pass composes them on one ledger; the
  remaining reference-only definitions stay reference-only on deliberate recorded reasons (the
  flagged 6-ft-by-9-ft carpet — a known mistake for this edition, per the owner's ruling — the
  caller-gated bracers, the flask and unguent consumption questions, the petrification gaze, and the
  artifacts' deliberate profiles); the reduction's first two slices (the elemental commanding
  vessels, then the consumables) bring it to 79 (66 wondrous, 13 artifacts). The full adjudication
  list with per-family notes lives in [`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md), generated from
  those definitions.
- **The feat-typing tail.** The spell catalog is fully typed (611 of 611); 85 of 127 feats carry no
  typed effects, and each family typed unlocks more sheet consumption (the `audit_core.py` count
  tracks it).
- **The later-source rule chapters.** Curse activation (the typed don and use triggers, consumable
  traps, and readers), the intelligent-item generation and ego machinery, the specific cursed items,
  all fifteen artifacts, and the artifact machines are delivered; the sources' remaining rule
  chapters (general cursed-item and artifact creation rules, epic magic items) are tracked in
  [pending rules](pending-rules.md).
- **A multi-user service boundary.** The ledger is server-shaped already (authoritative state,
  fail-closed guards, allowlisted views); a real deployment adds a process holding the ledger and
  authorizing DM operations — the current helpers remain the engine it would wrap.
- **Dynamic sheet explanations.** Rule tooltips exist; binding more helper outputs to context-aware
  explanations continues the pattern in [rule dialogues](rule-dialogues.md).

**The DM has the final say.** Automatically apply only confirmed numeric effects on the recipient’s
sheet. Effects beyond the recipient or without a sheet-number change keep their source text for
player and DM adjudication. Explicit helpers can calculate outcomes from facts the table supplies;
typed data alone doesn’t authorize an effect. Record one-off rulings in character or encounter
state, not in shared canon.

`dnd35_templates.json` stays a standalone catalogue for case-by-case review. The core does not apply
the catalogue to characters. Lycanthropy and undead are priorities for later integration once their
persistent changes and toggleable forms are understood.

## Refresh and verify

From the repository root, with Python 3.9 or later (local verification only; no GitHub Actions):

```sh
python tools/organize_core.py                    # Refresh generated data
python tools/organize_core.py --check            # Check that it is up to date
python tools/audit_core.py                       # Check structure and references
python tools/source_audit.py                     # Compare retained text against TXT sources
python tools/audit_docs.py                       # Check the docs name only what exists
python tools/normalize_templates.py --check     # Verify standalone template data
python -m unittest discover -s tools             # Run the tests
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
scratch.

## When changing generated core data

Before adding a field to `dnd-core.json`, check whether another record already owns the same
mechanical fact. Prefer a stable ID reference or a lookup derived by the consumer over a serialized
copy. Keep source prose, distinct variants, and intentional overrides; do not treat their
resemblance as duplication. Update the generator and affected consumers together, add a regression
check when consolidating a shared fact, and note other duplicates you discover in `CANON-AUDIT.md`.

**Maintain rule tooltips alongside the rules.** When adding or changing a wired rule, check whether
`dnd-core.json`’s `ruleTooltips` needs a reference or an update to its context-aware fields. If a
helper’s output changes, update any affected bindings in
[`tools/tooltip_catalog.py`](tools/tooltip_catalog.py) (evaluated via
[`tools/rule_dialogues.py`](tools/rule_dialogues.py)) and test them against the helper’s output.
Keep rule values in their owning records, regenerate the core, and run the checks above. See
[Rule dialogues and dynamic tooltips](rule-dialogues.md) for the catalogue format and the
distinction between reference, display, and resolution.

## More detail

- [Integration guide](integration-guide.md) — data layout, sheet effects, progression, equipment,
  spellcasting, and encounter state.
- [Rule dialogues and dynamic tooltips](rule-dialogues.md) — tooltip catalogue format, context-aware
  bindings, and display versus resolution boundaries.
- [Creature template design](template-design.md) — standalone catalogue, form and persistence model,
  and open template rulings.
- [Canon audit](CANON-AUDIT.md) — source coverage, extraction notes, magic-item fidelity audit, and
  the registry of deliberately unimplemented rules.
- [Item-system audit](ITEM-SYSTEM-AUDIT.md) — the whole-system verdict and the current gap
  dispositions.
- [Work history](HISTORY.md) — the historical class of file: the append-only, dated, commit-anchored
  slice record that keeps the audits declarative.
- [Integration pass plan](INTEGRATION-PASS.md) — the executed five-stage, all-machines composition
  plan with its cross-machine pins and definition of done.
- [Untyped entries](UNTYPED-ENTRIES.md) — the generated caller adjudication list of every
  reference-only definition with its canon text.
- [Item lifecycle rules](item-lifecycle.md) — identity, ownership transfer, and recovery of dropped
  items.
- [Rules pending an implementation decision](pending-rules.md) — provisional rules and decisions
  still open.
- [Item custody design](item-custody-design.md) — inventory locations, ownership, equipment,
  containers, and absent mounts.
- [Magic item creation design](magic-item-creation-design.md) — recipe composition, eligibility,
  pricing, and crafting lifecycle.
- [Magic accessory and activation plan](magic-item-activation-design.md) — rings, potions, scrolls,
  wands, staffs, and rods.
