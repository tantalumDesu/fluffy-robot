# Magic item creation — composition and job design

The target is a recipe-driven creator: select a base definition, choose a compatible material, then
add or upgrade magical effects as permitted by the recipe. This is broader than a catalogue of
finished named items. Legal choices come from the transcribed canon, not test fixtures.

## Available now

`dnd-core.json` populates `inventory.magicItemCreation` from the magic creation, arms, armor, and
material rules and their price tables. It includes weapon and armor/shield recipes, enhancement
tiers, crafting economy parameters, and special-ability and material references. Entries marked
`reference` are not selectable until their behavior is wired. The creation-policy parameters the
crafting-job engine (implemented; see [HISTORY.md](../HISTORY.md)) honors are typed and
source-anchored: component/XP pricing of prerequisite spells (armor pays, weapons subsume), the
potion one-day exception, spend-at-start, one item at a time with wasted materials, the binding
weapon glow decision, the +5 actual bonus cap distinct from the +10 pricing cap, and creation
charges for wands and staffs (50) separate from found-instance counts.
`tools.magic_item_creation.preview_creation` accepts a base, selections, and known creator facts. It
returns per-option blocker and missing-fact IDs, plus a proposed composition. Its `canCraft` remains
false even when a proposal is eligible. The `magic-item-creation` tooltip displays the proposal
without spending anything.

## Composition contract and remaining crafting work

1. **Parse choices and prerequisites.** Keep material compatibility and physical profile overrides
   in one record per material. Keep magical effects and prerequisites in effect records. Recipes own
   the combination rules: which bases qualify, what counts as a prerequisite, and which additions
   can coexist. Model masterwork, enhancement tiers, caps and any exceptions only as supported by
   the source. Distinguish missing information from disqualification.
2. **Quote creation and upgrades.** Keep market value, resources paid, XP, and elapsed time
   separate. A completed proposal needs an auditable breakdown of each; an upgrade also needs its
   current composition and the rule for pricing the difference. Do not reuse the mundane purchase
   calculator as a crafting formula. Unsupported or discretionary pricing requires review.
3. **Start and finish crafting.** Check eligibility, access to the base, and available resources
   before reserving or spending anything. Record a crafting job and its timing; commit the result
   once, under the source rules for interruption and completion. A finished upgrade swaps the
   instance's `itemId`, preserving `instanceId`, ownership, and custody. Define any permitted state
   migration explicitly. Shared core stays read-only; completed custom definitions can live in a
   campaign overlay, referred to by stable ID. **Landed 2026-12-03:** `tools.crafting_jobs` owns the
   single allowed job per creator — `start_crafting_job` validates composition and creator facts,
   requires the quotable (non-fractional) price quote, captures the binding weapon-only glow
   decision, verifies the creator holds the base instance, and debits supplies at start with the XP
   cost confirmed paid by the caller (the XP ledger lives on character records); `work_on_job`
   records confirmed work days with the daily prerequisite-slot confirmation and a forward-only
   clock; `abandon_crafting_job` wastes materials and XP per the one-item rule;
   `complete_crafting_job` registers the composed definition from the validated proposal and
   enchants the base instance in place through `replace_item_definition` — instanceId, ownership,
   custody and state survive. Upgrade pricing has no local source text, so upgrades are not offered;
   double-weapon and ammunition selections stay blocked by the preview rules.
4. **Project the finished item.** Resolve the base plus material and magical effects. Use the
   existing slot, attack, stacking, and effect helpers rather than copying weapon or armor stats.
   Keep a source instance on active grants so removal and transfer stop passive effects. Activation
   and charged effects need their own resolver, separate from crafting.

The end-to-end regression is pinned by `tools/test_crafting_jobs.py`: craft a weapon, reject
incompatible options before any spend, work to completion, equip and transfer the same instance
without duplication, then sell it on the recorded market value.

## Found loot uses the same composition model

`preview_creation(..., acquisition='loot')` checks physical and combination rules, but not the
player's crafting feats, spells, or caster level. `tools.composed_items.register_magic_loot` records
a campaign definition and adds its instance to ordinary custody without charging the purse. Recipes
are optional for loot unless the selected option requires one. The display name has no mechanical
meaning. Persist `composedItemsById` with the inventory; shared `dnd-core.json` is unchanged by
discovery.

Production loot supports +1–+5 weapon, armor, and shield enhancement; Keen; and material effects for
alchemical silver, cold iron, darkwood, mithral, adamantine, and dragonhide. For material
eligibility, supply the relevant confirmed base fact (`steelWeapon`, `hasMetalParts`, `mostlyWood`,
or `primarilyMetal`). This does not infer construction from a name. Darkwood shield and mithral
armor/shield effects now project; adamantine weapons expose their object-hardness threshold and
adamantine armor projects DR. Dragonhide exposes masterwork and nonmetal armor traits; validate hide
origin and size at the table. Supported weapon properties already project extra dice and selected
activation. Ammunition, double-weapon heads, named arms and armor, and crafting jobs remain separate
work. Accessory activations have their own workflow, not a crafting side effect. Cost ratios are
used by the read-only price quote, not by a crafting transaction.

## Transcribed arms and armor price tables

The new armor and weapon tables populate `inventory.magicItemCreation.pricing`. They retain
effective-bonus prices, masterwork equipment rows, ability prices and restrictions, and named-item
market values with source anchors. A row without an unambiguous mundane counterpart (for example, a
50-arrow batch or a composite bow strength variant) is a reference, not an invented item ID.

For supported standard compositions, `priceQuote` separates the masterwork item's listed value from
the magic base price, then reports total market value, magic supplies, XP, and work days. These are
previews; they do not spend funds or create work orders. Found loot may record its quoted market
value without becoming purchasable through the mundane store. Special material pricing, per-head
double-weapon accounting, magic ammunition batches, and unusual fit costs remain separate. The armor
ability table's closing note refers to the weapon table; the armor/shield base-price table is used
for armor and shields, consistent with the surrounding creation and pricing rules.

### Sheet and encounter coverage

The sheet now consumes typed property payloads for alignment and live wielded negative levels,
target-dependent Bane, energy and alignment dice, command modes, range and miss chances, critical
triggers, and speed full-attack options. Armor projections cover competency skill bonuses, energy
resistance, spell resistance, fortification, ghost touch AC, and damage reduction. Not every event
has a resolver: on-hit saves, target movement and positioning, physical object damage, and complex
stateful properties still need a caller or dedicated encounter logic. `manualPropertyIds` preserves
uncovered loot properties without confusing them with applied effects.
