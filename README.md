# D&D 3.5 rules core

A source-backed D&D 3.5 rules core for this campaign. It provides a generated JSON catalogue, Python helpers for character sheets and encounter state, and local regression tests. It is not a released app, a character sheet UI, or a complete combat engine.

## Capabilities and implementation

- **Canon:** The TXT files preserve the rules and explicit campaign rulings.
- **Shared data:** [`dnd-core.json`](dnd-core.json) contains definitions, typed mechanics, source references, and dynamic tooltip descriptors. A reference entry does not imply automatic resolution.
- **Campaign state:** Character choices, encounter state, inventory instances, and custom magic-item definitions live outside the shared catalogue. The [integration guide](integration-guide.md) shows how to pass them to the helpers.

| Capability | What it supports | Where to look |
| --- | --- | --- |
| Rules data and source checks | Shared rules, source descriptions, typed records, and audits for broken references and text differences. The TXT files are the rules baseline, including table rulings. | [`dnd-core.json`](dnd-core.json), [`organize_core.py`](tools/organize_core.py), [`audit_core.py`](tools/audit_core.py), [`source_audit.py`](tools/source_audit.py) |
| Character advancement | XP thresholds, ordered class levels, multiclass and epic progression, feat selection, alignment eligibility checks, and exact per-level HP, ability, skill, and feat records for loss and restoration. | [`character_advancement.py`](tools/character_advancement.py), [`level_history.py`](tools/level_history.py), [`level_choices.py`](tools/level_choices.py), [`feat_selection.py`](tools/feat_selection.py), [`alignment.py`](tools/alignment.py) |
| Domains and alignment state | One-step alignment prerequisites for all 39 domains, first-level cleric domain selection with level-loss handling, the DM-fiat cleric deity prompt, and mid-game alignment changes whose class repercussions apply automatically. | [`domain_selection.py`](tools/domain_selection.py), [`alignment_change.py`](tools/alignment_change.py), [Cleric domains](integration-guide.md#cleric-domains), [Changing alignment](integration-guide.md#changing-alignment-mid-game) |
| Character-sheet totals | Ability modifiers, AC, attacks, saves, skills, equipment fit, load, and type-based modifier stacking. | [`derived_stats.py`](tools/derived_stats.py), [`creature_size.py`](tools/creature_size.py), [`sheet_effects.py`](tools/sheet_effects.py) |
| Items and inventory | Persistent item instances, nested containers, equipment, transfers, tracked storage, and dropped gear that stays visible until recovered or explicitly left behind. Mundane buying and selling use a shared purse; level-one generation has a separate shortlist. | [`item_custody.py`](tools/item_custody.py), [`item_purchase.py`](tools/item_purchase.py), [item lifecycle](item-lifecycle.md) |
| Magic arms and armor | Compose supported weapons, armor, and shields from a base, material, and typed properties. Register them as loot without crafting prerequisites, or preview eligible crafting choices and sourced prices. Supported effects feed the sheet and selected encounter helpers. | [`magic_item_creation.py`](tools/magic_item_creation.py), [`composed_items.py`](tools/composed_items.py), [`item_combat.py`](tools/item_combat.py) |
| Magic accessories and wondrous items | Source-linked catalogue; supported passive gear, immediate wand/staff powers, single-use scrolls and doses, metamagic rods, wondrous elixirs and tome study. Unresolved items remain reference-only or require confirmed outcomes. | [Activation design](magic-item-activation-design.md), [wondrous workflows](integration-guide.md#wondrous-item-definitions-and-effects) |
| Specific cursed loot | Grant through normal custody with a DM-chosen apparent name. A player inventory view hides true definition details until a confirmed reveal; automated identification and curse triggers are not general features yet. | [Concealed loot](integration-guide.md#dm-loot-and-concealed-item-identities), [`loot_visibility.py`](tools/loot_visibility.py) |
| Equipment and transport | Primary/offhand equipment slots, two-weapon routines, physical damage types, shield bashes and spikes, masterwork and material effects, contextual skill tools, pack loads, and vehicle payloads. | [`equipment_slots.py`](tools/equipment_slots.py), [`damage_types.py`](tools/damage_types.py), [`locked_gauntlet.py`](tools/locked_gauntlet.py), [`pack_animals.py`](tools/pack_animals.py), [`vehicle_load.py`](tools/vehicle_load.py), [`animal_training.py`](tools/animal_training.py) |
| Familiars and animal companions | Shared creature definitions, separate acquisition and advancement, Improved Familiar eligibility, and companion bond, release, and replacement. | [`companion_sheet.py`](tools/companion_sheet.py), [`improved_familiars.py`](tools/improved_familiars.py), [`animal_companions.py`](tools/animal_companions.py) |
| Mounted play | Riding and driven draft assignments, tack and load checks, mounted actions, and Paladin mount calling, dismissal, and gear access. | [`mounted.py`](tools/mounted.py), [`mounted_encounter.py`](tools/mounted_encounter.py), [`paladin_mount.py`](tools/paladin_mount.py) |
| Spellcasting | Per-class slots, preparation and recovery, metamagic, casting plans, and arcane spell failure from worn armor and shields. | [`spellcasting.py`](tools/spellcasting.py), [`effect_state.py`](tools/effect_state.py) |
| Encounters and conditions | Turn budgets and cast timing, campaign time chunks that stop at deadlines, encounter-to-downtime handoff, and supported condition transitions and cures. | [`game_time.py`](tools/game_time.py), [`encounter_conditions.py`](tools/encounter_conditions.py), [`condition_rules.py`](tools/condition_rules.py), [`condition_cures.py`](tools/condition_cures.py) |
| Damage, healing, and drain | HP and temporary HP, typed DR and bypass, energy defenses, nonlethal damage, stabilization, and negative-level or restoration bookkeeping. | [`injury.py`](tools/injury.py), [`damage_reduction.py`](tools/damage_reduction.py), [`negative_levels.py`](tools/negative_levels.py), [`drain_history.py`](tools/drain_history.py) |

## Development direction

Build toward a campaign application with dynamic sheet explanations and a DM
layer for granting loot, choosing apparent names, and adjudicating discovery.
Keep definitions and references in the core; keep private item identities and
live encounter state in campaign ledgers. The current masking helper is not an
authenticated DM service or a complete player-safe sheet.

- Extend timing integration for delayed item activation, initiative reactions,
  summoning, recurring healing and other source-specific deadlines.
- Expand named item coverage, curse triggers and identification. Track missing
  intelligent, general cursed, artifact and epic magic-item sources in
  [pending rules](pending-rules.md).
- Keep magic-item checkout and crafting jobs separate from found loot and
  read-only quotes. Crafting does not yet spend supplies or XP.

**The DM has the final say.** Automatically apply only confirmed numeric effects on the recipient’s sheet. Effects beyond the recipient or without a sheet-number change keep their source text for player and DM adjudication. Explicit helpers can calculate outcomes from facts the table supplies; typed data alone doesn’t authorize an effect. Record one-off rulings in character or encounter state, not in shared canon.

`dnd35_templates.json` stays a standalone catalogue for case-by-case review. The core does not apply the catalogue to characters. Lycanthropy and undead are priorities for later integration once their persistent changes and toggleable forms are understood.

## Refresh and verify

From the repository root, with Python 3.9 or later (local verification only; no GitHub Actions):

```sh
python tools/organize_core.py                    # Refresh generated data
python tools/organize_core.py --check            # Check that it is up to date
python tools/audit_core.py                       # Check structure and references
python tools/source_audit.py                     # Compare retained text against TXT sources
python tools/normalize_templates.py --check     # Verify standalone template data
python -m unittest discover -s tools             # Run the tests
```

The generator refreshes source-backed catalogs, descriptions, and source anchors. Some class, spell, and skill fields still come from the existing JSON; the generator does not rebuild every record from scratch.

## When changing generated core data

Before adding a field to `dnd-core.json`, check whether another record already owns the same mechanical fact. Prefer a stable ID reference or a lookup derived by the consumer over a serialized copy. Keep source prose, distinct variants, and intentional overrides; do not treat their resemblance as duplication. Update the generator and affected consumers together, add a regression check when consolidating a shared fact, and note other duplicates you discover in `CANON-AUDIT.md`.

**Maintain rule tooltips alongside the rules.** When adding or changing a wired rule, check whether `dnd-core.json`’s `ruleTooltips` needs a reference or an update to its context-aware fields. If a helper’s output changes, update any affected bindings in `tools/tooltip_catalog.py` and test them against the helper’s output. Keep rule values in their owning records, regenerate the core, and run the checks above. See [Rule dialogues and dynamic tooltips](rule-dialogues.md) for the catalogue format and the distinction between reference, display, and resolution.

## More detail

- [Integration guide](integration-guide.md) — data layout, sheet effects, progression, equipment, spellcasting, and encounter state.
- [Creature template design](template-design.md) — standalone catalogue, form and persistence model, and open template rulings.
- [Canon audit](CANON-AUDIT.md) — source coverage and extraction notes.
- [Item lifecycle rules](item-lifecycle.md) — identity, ownership transfer, and recovery of dropped items.
- [Rules pending an implementation decision](pending-rules.md) — provisional rules and decisions still open.
- [Item custody design](item-custody-design.md) — inventory locations, ownership, equipment, containers, and absent mounts.
- [Magic item creation design](magic-item-creation-design.md) — recipe composition, eligibility, pricing, and crafting lifecycle.
- [Magic accessory and activation plan](magic-item-activation-design.md) — rings, potions, scrolls, wands, staffs, and rods.
