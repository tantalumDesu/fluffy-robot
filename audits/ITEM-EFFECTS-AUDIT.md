# Item-effects bridge audit — 2026-12-15

A focused check of the `magicItemCreation.effectsById` → sheet plumbing: whether the 85 typed
creation properties (combat profiles, `itemGrants`, enhancement bonuses, command-word toggles,
paired wear, charges/consumption, stacking) reach the derived sheet with the right numbers in both
input modes. Scope: `tools/composed_items.py` (`effective_item_core`, `register_magic_loot`),
`tools/derived_stats.py` (the `itemGrants` loop, wearer gates, combat-profile traits,
`equipment_enhancement_total`, command-word defenses, `itemGrantFacts`), `tools/item_combat.py`
(`weapon_properties`, `command_weapon_property`), `tools/equipment_slots.py` (slot claims), and
`dnd-core.json`'s `effectsById` / `itemsById` typing — probed end-to-end against the canon item
prose (`WONDROUS ITEMS.txt`, `MAGICAL WEAPONS.txt`, `MAGICAL ARMOR.txt`, `RINGS.txt`).

## Verdicts

| #   | Finding                                                                                                                                                                                                                       | Class    | Resolution                                                   |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------ |
| 1   | Worn/possessed scopes, `requiresAssignment` gates, `wearerGate` race gates, paired wear, and the same-type stacking rules all resolve correctly on ledger-backed sheets                                                       | verified | No change                                                    |
| 2   | Direct `equipment=` sheets silently dropped `itemGrants`: a worn Belt of Giant Strength +4 left Strength 14 with no review flag                                                                                               | bug      | Fixed: both input modes resolve catalogue grants (pin added) |
| 3   | Command-word property toggles work as typed: the seven "upon command" weapon properties start inactive (`initiallyActive: false`), flip through `command_weapon_property` at an action cost, and Arrow-Catching starts active | verified | No change                                                    |
| 4   | A consumed instance (`state.consumed`, the delayed-item completion state) kept granting its bonuses                                                                                                                           | bug      | Fixed: consumed instances grant nothing (pin added)          |
| 5   | Composition and stacking: spell-granted equipment enhancements, masterwork/magic weapon grants, deflection highest-same-type, material edges, and the fortification/SR/DR/skill traits                                        | verified | No change                                                    |

## Findings in detail

1. **Ledger gates and stacking.** Probes: Belt of Giant Strength +4 worn at `waist` → Str 18 and
   heavy limit 300; carried-not-worn amulet grants nothing (worn scope, `allowedSlotIds` gate);
   Cloak of Charisma +2 applies while merely carried — its prose says "When in a character's
   possession" (`WONDROUS ITEMS.txt:262`), so the typed `possessed` scope is canon-true, not a bug;
   Ioun Stone (pale blue rhomboid) grants +2 Str only with `iounOrbitConfirmed` on the equipment
   entry; Belt of Dwarvenkind grants +2 Con to a human wearer and nothing to a dwarf
   (`notRaceId: dwarf` gate); two rings of protection (+2 and +1, `ring-left`/`ring-right`) resolve
   to one +2 deflection bonus (highest same type). Gauntlets of Ogre Power and Eyes of the Eagle
   carry `pairedWear` with `partialWearResolution: table-confirmed` — one equipped instance is the
   pair, and the typed canon deliberately leaves partial wear to the table.

2. **Direct-equipment sheets dropped grants.** The `itemGrants` loop ran only under
   `inventory_state`, so the documented `equipment=` input mode resolved magic accessories as inert
   catalog entries — wrong numbers with no flag. The loop now runs in both modes (ledger: every
   carried instance; direct: the equipped entries, the only carried set outside the ledger), with
   the same scope, assignment, and wearer gates. Pinned in
   `test_item_grants_apply_on_direct_equipment_sheets`.

3. **Command-word properties.** `weapon-flaming` etc. carry `initiallyActive: false` ("Upon
   command..."; `MAGICAL WEAPONS.txt:103`) and their 1d6 energy dice carry `requiresCommandActive`,
   so an uncommanded weapon correctly shows `activeWeaponPropertyIds: []`; flipping the recorded
   state adds the property and its 1d6 fire and flipping it back removes both.
   `command_weapon_property` toggles only on the wielder's action phase and spends the profile's
   `commandAction`. Arrow-Catching (`initiallyActive: true`) toggles through the
   `commandWordPowersById` state on `physical_item_state`, with the vs-ranged deflection bonus
   vanishing while toggled off (pinned in `test_item_sheet_rules`).

4. **Consumed instances.** `item_delayed.py` marks fired delayed items `consumed`, but the grants
   loop ignored the state — a spent instance still pumped its bonuses. The loop now skips consumed
   instances. Pinned in `test_consumed_item_grants_nothing`.

5. **Composition.** Magic Vestment (`equipment-enhancement` typed effect keyed to the instance)
   composes with the armor's own bonus through `equipment_enhancement_total`'s highest grant — chain
   shirt +2 vestment reaches the same `modifiers: 6` path as the item's own enhancement (pinned in
   `test_magic_vestment_enhances_armor_and_shield_instances`); masterwork and magic weapon grants
   flow as `wielded-weapon` enhancements into the attack breakdown (`effects: 1`,
   `weaponDamageModifier: 1` on a +1 longsword) and compose highest-same-type with spell bonuses;
   material edges (adamantine/mithral/dragonhide) ride `materialBypassTags`, ACP improvement,
   `maxDexBonus`, and movement bands from `effective_item_core` (pinned in `test_material_edge_pins`
   and `test_item_sheet_rules`); fortification, spell resistance, energy resistance, damage
   reduction, skill bonuses, and deflection from `combatProfiles` reach `itemDefenses`/skills/AC
   (fortification grades pinned in `test_core_ruling_integration`).

## Notes

Wielded-weapon grants resolve in the attack assembly in both modes already, so finding 2 covered
only the worn/possessed loop. Tier variants (`armor-fortification`, `armor-spell-resistance`) are
creation-time grade choices whose resolved combat profiles flow through the same traits loop; the
85-property pricing side (`bonusEquivalent`, `flatPriceCp`, `pricingSourcesByTable`) stays covered
by the magic-item arithmetic pins. Charge fields (`remainingCharges`, `metamagicRodUsage`) are
surfaced by `inventory_for` and consumed by the item-use workflows, which `test_magic_item_use`
pins. No canon typing was changed: every gate checked here (possessed Cloak of Charisma, `notRaceId`
Belt of Dwarvenkind, orbit-confirmed ioun stones, table-confirmed partial wear) matches the
transcribed prose.
