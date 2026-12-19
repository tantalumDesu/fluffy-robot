# Rules core integration guide

Implementation notes for the Python prototypes and future application. See the
[project overview](../README.md) and [canon audit](../audits/CANON-AUDIT.md).

## DM authority and source rules

The TXT files are the rules authority. Generated JSON is reference and typed rules data; the Python
helpers are opt-in consumers, not a complete tabletop engine. A typed rule is not necessarily
enforced by the sheet or encounter.

Automation never takes precedence over a DM ruling, even for a fully typed rule. The DM may supply
missing facts, override a result, skip or replace a transition, or adjudicate manually. Record
one-off decisions in character or encounter state rather than shared canon. This is a design
requirement for integrations, not a claim that every helper has an override API.

## Data layout

| Section            | What it contains                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `progression`      | Races and classes, including prestige, NPC and epic classes. Use class progression rows for standard class-level contributions; don't add derived rates on top. Store an ordered level history so the sheet can distinguish character level, class level, effective spellcasting level and eligibility at the time of each choice.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `skills`, `feats`  | Existing skills and synergies; indexed general and epic feat entries. Feat prose is reference text; supported prerequisites and benefits are separate typed records. Record skill purchases by level and feat choices with any selections they require.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `magic`            | Spell definitions, list membership and domains. Store learned/prepared spells and expended slots per casting class, including the chosen destination of prestige casting advancement.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `effects`          | Conditions and special abilities, plus explicit spell- and feat-effect catalogs keyed by entity ID. A prose mention is not a grant. Benefits absent from the catalogs remain manual.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `inventory`        | Item definitions include mundane purchase data, magical market references and loot-only definitions. Prices use integer copper pieces and known weights use pounds. The section also includes armor/weapon table fields, pack animal purchase links and Strength 1–29 load thresholds. Raw table cells are retained. `null` is not zero; consult the raw field for dashes, special cases or missing values. Mundane gear prices and weights come from `MUNDANE ITEMS.txt`. `fallbackWeaponId` is unarmed strike; attack profiles with `carriedSeparately: false` do not create inventory stacks. Shield bashes and spiked attacks reference their equipped host, and spike additions contribute zero weight. Equipment fit, load penalties, and equipped attack profiles are projected by the sheet helpers. |
| `companions`       | Source-backed base creature records and separate familiar and animal companion advancement tables. Use the companion's adjusted effective master level to select its advancement row. A purchased beast does not gain companion advancement just because it uses the same base creature definition. Purchased donkey, mule, ox, pony, and both horses use `BEASTS OF BURDEN.txt`; their companion records, where present, remain separate. Purchased working beasts are not combat trained and have no attacks. Donkey and mule are separate purchases at 8 gp each. The donkey weighs 500 lb; the mule uses 800 lb as a table estimate, not an SRD weight. Animal body weight is not carried cargo. Pack profiles expose source-listed light, medium, heavy, and drag limits; drag is not a carried load.   |
| `positioning`      | Source pointers for combat positioning, reach, modifiers and initiative; not a grid or movement evaluator.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `mechanics`        | `rules` and `lookups`, including Listen. A rule described in `RULES.txt` is not necessarily present as a typed record.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `rulesets`         | Baseline and an option registry. The multiclass XP penalty has structured parameters and is on by default, opt-out via the group's disabled options; the sheet must still evaluate it.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `referenceIndexes` | Indexes for `stats` and `stateChanges`. Use for browsing, not as extra modifier inputs.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |

## Applying sheet effects

`spellEffectsBySpellId` and `featEffectsByFeatId` contain source-backed benefits, not full casting
or feat-eligibility rules. When the player confirms an application, the sheet should store the
effect ID, recipient, selection parameters, caster level if applicable, and expiry on the target
actor. Feats with selections use canonical `skillId` or `weaponId` values; Dodge uses the chosen
`opponentId`. Alertness granted by familiar proximity requires the caller to establish eligibility
before activating it.

`tools.sheet_effects.modifier_total` is a reference resolver for a single stat. Supply active
`(effect, parameters)` pairs and include comparable equipment modifiers in the same calculation so
their bonus types can compete. Use `save:will` (or `save:fort`/`save:ref`), `skill:<id>`, and
`ability:<id>` for specific checks. Context can include `weaponId`, `attackerId`,
`sourceAlignmentTags` (e.g. `["law", "evil"]`), `saveAgainst: fear`, `attackMode: touch` or
`incorporeal-touch`, and the `denied-dex-to-ac` flag. Apply natural armor enhancement in the natural
armor subtotal, not as a second direct AC modifier. Evaluate downstream effects of ability changes
once, rather than also adding manual modifiers to the resulting checks.

`tools.effect_state` provides per-actor application and expiry on round or game-seconds clocks,
explicit opposing-spell removal, temporary HP creation and consumption, Constitution-driven HP
deltas, and helpers for Haste movement/full attacks, Combat Reflexes and explicit
immunities/defenses. Callers still confirm targeting, resolve saves and spell resistance, establish
whether opposing spells actually dispel one another, choose the order of distinct temporary HP
pools, and enforce feat prerequisites. Reapplying an already active spell requires explicitly
choosing which casting to keep. Protection-from-alignment entries still automate only AC and saves,
not mental control or summoned-creature contact.

Ability damage is lost score points: pass `ability_damage` (per-ability points) to `derive_sheet` or
keep the poison/disease ledger on the actor state and `project_sheet` applies it. The reduced score
flows through Armor Class, saves, skills, checks, and carrying capacity like any other score.
Effective scores never fall below 0 (the corpus's lowest states live there), while per-effect floors
such as Ray of Enfeeblement's minimum 1 still clamp above that bound. Negative levels ride
`negative_levels` and resolve through `summarize_negative_levels`.

## Character creation and leveling

`progression.ruleIds` links to the generated progression entries in `mechanics.rules`. They use the
two dedicated experience and multiclass source files, with creation defaults and the XP threshold
formula from `RULES.txt`. `status: structured` describes data coverage, not an implemented
calculator. Use the ordered advancement steps: in particular, a permanent Intelligence increase at
the level-up affects that level's skill budget, and class-skill purchase costs use the class just
advanced while rank caps use all classes taken. Do not reapply starting wealth, maximum first Hit
Die, or the first-level skill multiplier when entering a second class. Apply racial bonuses from the
race records separately.

Character advancement uses `minimum XP = 500 x level x (level – 1)`, a general feat at level 1 and
every third character level, and a +1 ability score choice every fourth character level.
`tools.character_advancement` evaluates these formulas, including exact XP boundaries and the
one-level-per-award cap. It returns newly earned choices without choosing a feat, editing an ability
score, or advancing a class. Apply any XP award adjustments before calling it. The formulas continue
beyond level 20; epic class progression and eligibility, racial Hit Dice and level adjustment,
class-specific choices, and derived combat totals still require separate handling.

The traits-and-flaws variant (optional, the owner's 1st-level feature) selects through
[`tools/traits_flaws.py`](../tools/traits_flaws.py): `traits_and_flaws_plan` returns the up-to-two
traits and up-to-two flaws with the Special-line gates as plan blockers (never raising);
`selected_traits_and_flaws` is the commit and raises on any standing blocker (including an
unregistered `campaign_variants` token — the registry is `characterOptions.variantsById`); each flaw
grants one bonus feat beyond normal entitlements (`flaw_bonus_feats`). The sheet consumes the
selection as `trait_picks` (choices carry Illiterate's one skill and Specialized's
Craft/Knowledge/Profession choice) and `flaw_ids`; the flat numbers ride the baked trait/flaw effect
rows like the feats do, and the context-gated numbers (Brawler's grapple components, Cautious's
defensive-fighting dodge) surface as conditional-bonus rows the caller confirms at the moment the
context holds. The per-level hit-point adjustment, the speed changes, the Pathetic ability
reduction, Murky-Eyed's doubled concealment miss roll, and Spellgifted's caster-level shift are the
module's helpers — the corpus states each number, no sheet stat carries it.

The reputation variant (optional) runs through [`tools/reputation.py`](../tools/reputation.py):
`reputation_plan` derives the bonus from Table: Reputation Scores read per class level in each class
(`class_levels` maps class id to that class's level; multiclass sums per class — the canon's
8th-barbarian/6th-cleric = +3 example is a test), blocks classes off the table until the caller
assigns a "of a similar sort" column, applies the owned reputation feats (Low Profile –3, Renown +3,
mutually exclusive), and layers the caller's deeds ledger and per-identity adjustments over the same
class-derived score; `selected_reputation` commits and raises. `reputation_check` composes the
caller's roll — 1d20 + the bonus + the recognizer's Int modifier or a substituted Knowledge bonus
(exactly one), the baked situational modifiers (+10 famous, +5 profession-or-social-circle, +2
small-fame), and caller-totalled adjustments (the Distinctive trait's +1 rides the sheet's
`reputation-check` stat: `modifier_total('reputation-check', effects)`) against the standard DC 25.
`recognition_skill_adjustments` returns the signed skill map — a positive opinion grants the bonus
on Bluff, Diplomacy, Gather Information, and Perform; a negative one imposes it on Bluff and
Intimidate; recognizer Intelligence 5+, recognizer only. The NPC side stays caller-side: the GM
rolls recognition checks privately and modifies NPC interaction checks by the NPC's own reputation.

Two deliberately separate stats ride here: `reputation-bonus` is the value Low Profile and Renown
modify (the recognition adjustments scale from it through the machine), while `reputation-check` is
the 1d20 roll the Distinctive trait's row modifies — merging them would inflate recognition
adjustments by the feat's own shift. The reputation feats are standard feat records (variantId
`reputation`) injected into the main feat pipe by the bake, browsed under the social category. The
sheet validates owned feats fail-closed: an unknown feat id refuses, and a variant-gated feat
requires its variant among the sheet's `campaign_variants` tokens — which themselves must be
registered in `characterOptions.variantsById`. With the reputation variant on, `derive_sheet`
reports a `reputation` block (`bonus`, `byIdentity`) derived from the history's class levels, the
owned reputation feats, and the caller's `reputation_deeds` ledger; `reputation_columns` carries the
assigned table columns for classes off the canon table, and an unassigned off-table class refuses
rather than guess.

## Ordered level history

Persist `classChoices` in order, for example `["fighter", "barbarian", "fighter"]`. With no racial
Hit Dice this is character level 3, Fighter 2 / Barbarian 1.
`tools.level_history.replay_level_history` derives the counts and returns exactly one progression
row per choice, along with character-level feat and ability grants. Do not sum cumulative class rows
across history. When a base class continues into an available epic table, keep recording the base
class ID; the replay selects the epic progression row automatically.

`advance_level_history` commits an adjusted XP award and exactly one class choice together when the
award earns a level. With racial Hit Dice or level adjustment, XP is checked against effective
character level, while general feat and ability grants use actual character level. The API validates
row existence and Paladin continuity: Paladin can be entered after another class but cannot be
resumed after advancing a different class. Monk can resume if otherwise eligible. Alignment and
prestige admission are enforced, not caller-checked: `record_level_choices` evaluates the typed
prestige rows against the character as it stood before the level, raises on a contradiction, and
requires `choices['prestigeAdmission']['dmConfirmation']` when narrative or missing facts leave the
verdict at needs-review; the verdict is stored on the grant as `prestigeAdmissionResult`. The
adjudication policy for narrative rows is corpus data (`requirements[].admission`) stamped from each
prestige source at build time; add a row's policy there rather than in the evaluator.
`classBaseCombat` sums the latest class rows through character level 20 only (not racial HD).
`epicCharacterBonuses` is a separate character-level lookup for the sourced levels 21–30; do not add
the epic numbers embedded in class rows again. Equipment, skill purchases, and other build decisions
are not inferred from the progression row.

## Keep character and encounter state separate

A future save format should record inputs, not cached totals. Suggested boundaries:

- **Build:** race ID, base abilities, ordered level choices (class ID, HP choice, skill purchases,
  feats and spellcasting advancement choices), and enabled rule option IDs. Language state belongs
  here too: `bonusLanguages` (the starting Intelligence bonus languages, recorded and validated with
  the first character level through `choices['bonusLanguages']`) and `literacyPurchased` (the
  barbarian's 2-point literacy spend, via `choices['literacyPurchased']`). Speak Language ranks stay
  ordinary skill purchases; race and class languages are never stored, they derive from the typed
  race/class records through `tools.languages.known_languages`.
- **Actors:** character, familiar, companion and purchased animal each get an instance ID. Links
  identify the master and role. Save damage and other mutable state per actor; derive advancement
  from the associated build.
- **Inventory:** store each stack once with definition ID, quantity, carrier actor ID and optional
  container instance ID. Equipment slots reference owned item instances. Transfer changes the
  carrier/container instead of duplicating the stack. For packaged ammunition, respect the listed
  purchase quantity before calculating individual unit weight or price. Unknown weights should make
  the load total incomplete, not silently lighter.
- **Encounter:** save positions (including elevation), map scale, turn/round or game time, and
  active effect instances with source, target, duration and choices. Apply typed effects to derived
  totals with stacking rules; prompt for unsupported effects rather than guessing. Keep positions
  and effect timers out of the shared catalog.

## Pulled vehicle inventory

`PULLED VEHICLES.txt` defines the pulling rules and the transport entries tagged `pulledVehicle`.
Create a vehicle **instance** with its own inventory carrier ID; store cargo under that ID and link
the team by animal actor ID (not species or purchase item ID). `validate_vehicle_assignments`
rejects animals assigned to more than one vehicle. `evaluate_vehicle_load` takes the core, the
vehicle item ID, the team mapping from actor ID to pack profile ID, and the total passenger and
cargo weights. Use its `maxCargoLb` and `canPull` to display the limit and overload state.

Each animal contributes five times its heavy-load limit. Add the team capacities, apply any
DM-selected terrain multiplier, and subtract the empty vehicle and passenger weights to find the
cargo allowance. A separately sourced vehicle payload rating can cap it further; current catalog
entries have no such rating. Do not count the pulling animals or their personal loads as vehicle
cargo. Subtract each pound carried directly by a puller from its pulling allowance. Wheeled vehicles
assume reasonably passable ground; there is no invented default penalty for hills, rough ground, or
sleds. Supply a multiplier when appropriate.

## Handle Animal training

`skills.animalTraining` contains the tricks and general-purpose packages from `SKILLS.txt`. Use
`acquisition_training` to instantiate the purchase or acquisition's `trainingPurposeId` as the
animal's own saved training state. `plan_training` checks trained-only use, trick slots, and the
scent prerequisite; the caller confirms physical suitability for general-purpose training. Save the
training plan, time worked (3 hours per day), and the adjusted Handle Animal check made halfway
through. Apply `training_status`'s resulting state only after the remaining work succeeds.

Teach **Work** on its own or take **Heavy Labor** (Come and Work). Before that, commanding a
physically capable animal to pull a medium or heavy load is a DC 25 push; afterward, commanding Work
is DC 10. These commands are independent of the vehicle capacity check. Training never edits the
shared stat block or creates attacks for draft animals: combat tricks require a separate
attack-capable profile and are not a conversion into a war-trained creature.

For current source discrepancies and the coverage check, see
[the canon audit](../audits/CANON-AUDIT.md).

## Feat selection

Every `feats.byId` record keeps the original text, a `benefitText` fallback, structured prerequisite
clauses, and repeatability metadata. Typed numerical benefits remain in
`effects.featEffectsByFeatId` only where implemented.

Call `tools.feat_selection.check_feat_selection` **before** recording each choice, with the facts
available at that level and the feats already owned (including source-granted feats). Use
`validChoiceIdsByKey` for ordinary catalog choices and `eligibleChoiceIdsByFeat` for choices that
have already been validated against feat-specific rules. The result is `eligible`, `ineligible`, or
`needs-review`; only the first is an automatic approval. Pass a Monk bonus slot only for the
corresponding class choice, not for a general feat. The caller manages slot availability, builds the
level-time snapshot, and resolves prerequisites still marked manual. This checker does not
automatically commit choices or revalidate benefit use after selection.

For Improved Spell Capacity and Spell Knowledge, pass `spellcastingLevels` as an exhaustive map from
each base casting class to its effective **spell progression** level, including applicable prestige
advancement. A caster-level bonus alone never qualifies. Each threshold pairs one class with its own
ability score for Improved Spell Capacity. Spell Knowledge instead requires at least one level and a
castable spell on the chosen arcane track; its spell picks are capped at that track's current
castable level. Both feats take `castingClassId`. When committing a level, `record_level_choices`
resolves their grants atomically:

- **Improved Spell Capacity:** Supply `slotLevel`. Use `feat_slot_budget` with active feat picks to
  build the daily budget. It counts repeated picks on the selected track and applies eligible
  ability bonus slots once per level.
- **Spell Knowledge:** Supply two entries in `spells`, each with `spellId` and, if a cross-list
  spell has different arcane levels, `sourceListId`. Use the receiving class's level when it has the
  spell. Pass active picks to `plan_cast` for the learned spells; there are no extra slots. Supply
  baseline known spells in `knownSpellIdsByClassId` to check for duplicates.
- **Wizard books:** Register each physical volume under `spellbooksById` using `add_spellbook`;
  commit ordinary inscription or table-adjudicated damage/loss with `update_spellbook`. A
  Wizard-track Spell Knowledge pick requires `accessibleSpellbookIds` and enough room for both
  spells. The helper places them automatically, splitting across volumes if needed. Only the chosen
  track matters; choosing another arcane track does not require books, even on a Wizard level-up.
  Use `active_spellbooks` for preparation to account for feat suppression and unavailable books or
  entries. Damage does not free pages. Losing a book does not unlearn its spells or retroactively
  clear prepared slots.

After permanent loss, use `projected_level_grants()['featChoices']` for the active picks.
Restoration reactivates grants but does not change the physical books.

## Browsing feats

Each `feats.byId` record retains its printed `category` and additionally has nonexclusive
`categoryIds`. `feats.categoriesById` describes Combat, Skill, Item Creation, Creature, Metamagic,
Fighter Bonus, Spellcasting, Defense, Class Feature, Social and Epic filters. Use
`feat_ids_in_category(core, id)` from `tools.feat_categories` to filter. Curated categories are
navigation aids, not prerequisites or permissions. Fighter Bonus is based only on explicit source
permission to select the feat; automatic class grants do not establish selectability, and an absent
permission is not a general eligibility ruling. Continue to check prerequisites and applicable slot
rules separately.

## Spellcasting slots and metamagic

For an advancing prestige row, supply `castingTargets` in the row's listed order. For Bard,
Sorcerer, Assassin or Magewright advancement, use `spellChoicesByClassId` with `learn` (spell IDs)
and, where allowed, `swap` (`remove` and `learn` IDs). The transaction checks the normal list,
source table counts, castable levels, and swap schedule. Unusual off-list Sorcerer study and
ordinary Wizard inscription are separate workflows. `projected_level_grants` returns active
`spellcastingLevels` and `knownSpellIdsByClassId` after loss or restoration. Pass the current known
IDs to `spend_slot` for new spontaneous casts and Magewright casts; planning does not authorize
later spending on its own. Use `reconcile_slot_budget` with the projected budget to suppress or
restore slots without refunding spent slots. A cast already started stays in the encounter ledger.

Use `tools.spellcasting.spellcasting_levels` to replay class progress and explicit prestige targets.
Build a separate daily budget for each actual casting class with `slot_budget`; use the score
eligible for bonus slots, not a temporary buff. A blank progression cell is locked, while a printed
`0` can grant bonus slots. Domain slots are separate, and sourced epic spell-per-day caps do not
stop spellcasting progression itself. Pass verified extra-slot grants separately.

`new_slots` creates the per-class daily ledger. Use `plan_cast` before preparing or casting, then
`prepare_spell` and `spend_slot` to update that ledger without mutating the previous snapshot.
Preparation records the exact spell and metamagic choices. The caller supplies known or accessible
spell IDs, selected domain spells, and authorized conversion spells (including cure/inflict choice).
Rest timing, learning spells, class prerequisites, and allocation of extra slots from class features
or feats are not inferred by the ledger.

The nine standard feats and Improved Metamagic have typed cast operations in
`magic.metamagicByFeatId`. The plan distinguishes slot level from effective spell level and returns
timing, components, and effect transforms. Pass it to `apply_spell` to double the duration of
supported timed effects; range and area transforms are for the caller to apply, and
`numeric_spell_result` handles an eligible random numeric result. Spell metadata cannot establish
every random roll's eligibility: pass `random_numeric` explicitly when needed. Encounter scheduling
tracks the once-per-round Quicken limit. The caller resolves rolls, targeting, and saves.

Improved Metamagic reduces the combined slot surcharge from owned applied feats once per take, to a
minimum surcharge of one when that surcharge is nonzero. Heighten determines the effective level
separately; its source requires casting at that effective level, so its increase is not reduced
here. A rod contributes no slot surcharge. The Quicken feat and rod action/provocation rules are in
`magic.metamagicByFeatId.quicken-spell`. Improved Metamagic is a passive modifier, not an applicable
metamagic transformation. Ordinary spontaneous Quicken remains disallowed. A spontaneous Quicken rod
keeps the increased casting time (normally full-round) but does not provoke; its plan and item
description flag this exception. Prepared Quicken rods cast as a free action without provoking. The
once-per-round limit continues to apply.

## Time, turns, and recovery

`TIMING.txt` defines the shared clocks and spell recovery profiles. Each spell has `timing.casting`
and `timing.duration` in the JSON. The cast plan's `timing` separates **action cost** from **when
the spell completes**; `castingTime` is retained as display text. Conditional or ambiguous source
timings are marked `manual` and are not scheduled automatically. Concentration, discharge,
dismissal, readied actions, and other special triggers still require their own handling.

`tools.game_time` provides an initiative-ordered encounter with start/end turn transitions, regular
and surprise action budgets, pending casts, and round or elapsed-time expiry. The encounter also
polices the transcribed action economy (2026-12-07 slice,
[the composition design](combat-composition-design.md)): the swift action once per turn (a quickened
cast spends it), one five-foot step per round gated on caller-declared movement
(`spend_action(..., movement_ft=N)`), immediate actions on and off the turn, and
`claim_round_use`/`round_use_claimed` for once-per-round abilities such as Deflect Arrows, and
`record_opportunity_spend` counting attacks of opportunity against the caller-computed allowance
(with the flat-footed refusal and the per-opponent movement deduplication). Encounter membership is
the immutable initiative roster (2026-12-07 ruling): the generic activation machines refuse an item
whose carrier sits outside the roster (`tools.encounter_membership.custody_blockers`) unless the
caller confirms remote custody. `tools.combat_composition` routes the plan machines through that
economy: `compose_manyshot`, `compose_rapid_shot`, `compose_whirlwind`, `compose_cleave`, and the
deflect/snatch composers spend the declared action and hold the once-per-round uses on the ledger;
the pure machines remain the declared-trade fallback. `begin_encounter_cast` spends the action and
spell slot together; apply the spell only when it is returned as completed. An interrupted cast does
not refund the slot. For armor spell failure, pass confirmed gear to `plan_cast` via
`worn_armor_and_shields`, then use `resolve_armor_spell_failure` with the table's percentile roll
before applying effects. Callers still adjudicate interruption, targets, and exceptional actions.
Outside combat, `schedule_downtime_cast` calculates completion on the elapsed game-seconds clock;
the caller records the slot spend and confirms continuous casting. Timed spell effects accept
`encounter_clock` or `{'gameSeconds': ...}`; an entire effect list can also use integer rounds.
Handle Animal plans expose typed work hours, separately from continuous elapsed time.

Use timestamped slot spends and `recover_slots` to refresh an existing daily ledger. It checks
preparation or focus time, verified rest where required, and the eight-hour recent-casting window.
Divine casters choose their preparation time each day. It keeps uncast preparations and leaves
recent expenditures unavailable. `recover_spell_tracks` handles same-time recovery and reapplies
active drain to the refreshed slots. Use `prepare_wizard_session` for any number of Wizard
preparations after eight uninterrupted hours of rest and one uninterrupted hour of study. The caller
verifies uninterrupted time. `new_slots` is for initialisation, not a recovery operation.

## Creature and equipment size

`mechanics.sizeCategoriesById` is the shared size table. Races and companion stat blocks reference
it with `sizeId`. Races with no explicit size inherit it through `race_size_id`. Derive size
modifiers once from the current size; do not also add size bonuses repeated in racial trait records.
Grapple uses its special size modifier _instead of_ the normal attack-size modifier, while other
applicable attack modifiers, such as armor nonproficiency, apply only once. `size_profile` returns
modifiers suitable for the modifier resolver, and `carrying_limits` applies the biped/quadruped
multiplier to Strength limits or uses explicitly supplied stat-block limits. Above the sourced
Strength table (30+) it continues the printed rows with the Tremendous Strength rule (Strength 30
derives 533/1,066/1,600). Existing pack animal and pulled vehicle limits remain unchanged.

On the sheet, load follows the effective Strength (ability bonuses from spells, items, morale, and
penalties all move the limits, and active size changes apply their multiplier and size Strength
adjustment). Armor and load check penalties stack as untyped penalties from different sources
(`RULES.txt`'s stacking rule; `ARMOR.txt`: encumbrance "may also apply an armor check penalty"), the
load's Max Dex cap joins the armor caps, and run pace is `runSpeedFt` — quadruple land speed, or
triple at a heavy load (`RULES.txt`'s load rows), zero under `no-run` conditions and overload.

Use `weapon_fit` with the intended wielder size recorded on the item instance. It checks melee
handedness and applies the per-step attack penalty separately from nonproficiency. Damage uses the
weapon's size, not the wielder's. The source provides Small/Medium dice and a Tiny/Large conversion
table, so unsupported dice and mismatched non-melee cases may need review. `armor_fit` prices and
weighs manufactured sizes using `ARMOR.txt`; mismatched size or body shape withholds the armor bonus
rather than inventing an attack or AC penalty. Full plate needs individual fit confirmation; its
refit cost is recorded separately.

Enlarge/Reduce Person and their mass variants change current size and adjust Strength/Dexterity
through the size profile. Call `equipment_size` only for gear still affected by the spell;
unaffected gear keeps its manufactured size. For armor, pass the calculated size separately as
`effective_armor_size` so fitting does not change the catalog price. The source does not give a
separate magical armor weight table; resized armor reports its manufactured weight separately and
leaves current weight unspecified. The caller adjudicates constrained growth and what equipment
remains affected, including thrown weapons and projectiles.

## Template creature derivation

The character and encounter engines derive templated creatures at will; nothing is pre-generated and
no templated stat blocks ship in the core. `tools/creature_templates.py` exposes
`derive_creature(base, template_id, ...)` for any corpus creature record and
`derive_creature_from_race(base, template_id, ...)` for a `progression.races` build. All eleven
"Creating a ..." templates apply mechanically: `zombie`, `skeleton`, `fiendish-creature`,
`celestial-creature`, `half-dragon` (requires `dragonVariety`, such as `gold`), `half-celestial`,
`half-fiend`, `ghost`, `lich`, `vampire`, and `lycanthrope-common` (requires `base_animal`, a
creature record, plus `variant='natural'` or `'afflicted'`). Missing required parameters and
positively-known eligibility misfits fail closed with an explanatory error; unverifiable facts ride
along as notes. The base record is never mutated, and each derived record is itself a valid base, so
derivations stack (celestial then gold half-dragon lammasu reproduces the CR-ranked-list row
exactly).

`companions.templateDerivationById` (built by `templateDerivationCatalog()`) carries the typed rule
fields for every template — `baseCreatureRequirements`, `typeSubtypeAfter`, `hitDice`,
`challengeRatingRule`, `levelAdjustment`, ability score changes, damage reduction, energy
resistances, spell resistance, special attacks and qualities, and the lycanthrope size tables —
along with `ruleSource` (canon file and line) and the five template-based character sets as
`asCharacters` blocks (half-celestial, half-fiend, lich, vampire, lycanthropes-as-characters). Call
the derivers rather than copying those fields into state. On demand:
`python tools/creature_templates.py derive <template> <base-id> [--variety gold] [--race] [--base-animal wolf] [--variant natural]`.

## Monster characters without printed racial traits

`companions.savageSpeciesCharacterRules` (from `MONSTER CHARACTERS.txt`, Savage Species ch. 2) is
the framework behind the nine bestiary races whose character sections print no racial-trait bullets.
Their `progression.races` records carry a derived baseline: racial Hit Dice, skill points
`(2 + Int mod) x (HD + 3)`, feats `1 + floor(HD / 3)`, natural armor, ability modifiers (score − 10
or 11), and effective character level HD + LA - each flagged `racialTraitsDerivedFromSavageSpecies`
(and `racialTraitsAbsentFromTranscription`). Consume the race record like any other; the flags say
the values are derived, not printed, so presenters may mark them provisional. Racial-trait bullet
blocks that do exist in canon always take precedence.
`python tools/ss_character_rules.py [derive <monster-id>]` reprints the derivation.

## Alignment

`mechanics.alignmentsById` stores both axes. `source_alignment_context` supplies alignment tags to
protection-spell checks; `aligned_burst_plan` handles the alignment branches of Holy Smite and
Unholy Blight. The caller supplies the target creature type and save result, rolls damage/condition
duration, and handles special rules (such as alignment subtypes) not represented by personal
alignment. Cleric and Druid cast planning checks opposed descriptors against personal and deity
alignment. Specify `deity_known=True` if the character has no deity.

Supply `alignment_by_level` with the facts at each recorded level and `current_alignment` when
advancing. Existing saves without alignment facts can still replay, but those levels are not
alignment-validated. `evaluate_alignment_change` reports class feature retention separately from
advancement and persists fallen class IDs until confirmed atonement. The caller applies feature
suppression and confirms conduct events; the engine does not infer alignment from behavior.

Under the campaign alignment rules in their class source files, Assassin, Blackguard, and Dwarven
Defender temporarily lose access to class abilities while ineligible. Returning to an eligible
alignment restores abilities and advancement without atonement. Paladin's permanent multiclass
advancement lock is separate from the alignment, conduct, and atonement gates on its abilities.
`inventory.weaponAlignmentPropertiesById` classifies Holy, Unholy, Axiomatic, and Anarchic weapons
independently of their wielder; this does not guess their individual damage, wielding, or
damage-reduction mechanics.

## Negative levels

`mechanics.negativeLevels` captures the general drain rule. Save timed drain levels on the affected
actor; each has its own Fortitude DC and 24-hour due time. `resolve_drain_level` handles a save or
restoration and reports a drained level on failure. Use `tools.drain_history` to commit drain,
irreversible loss, and restoration while preserving the original build. `summarize_negative_levels`
returns sheet modifiers, HP and effective-level changes, and the death threshold. Bestower temporary
HP and possible next-night creature revival are separate outcomes; the caller applies them to the
appropriate actor or encounter.

For aligned weapons, derive live levels with `weapon_negative_levels` from currently wielded item
instances. These levels end when the weapon is no longer wielded by an opposed character; they do
not call for saves or permanent loss. When levels are gained, call `allocate_spell_losses` with the
new levels and the character's ledgers. After eligible recovery, call it again with `recovery=True`
and the levels still active, using only the casting tracks being renewed. Ties require the player's
choice. The spell ledger blocks access to affected slots; the caller coordinates these steps as one
character-state update.

`effects.negativeLevelOperationsBySpellId` adds Enervation, Energy Drain, Restoration, and Greater
Restoration to that same state model. Resolve the ray hit and spell resistance before calling
`apply_drain_spell` with the completed cast plan. Enervation expires when timed effects are
evaluated; Energy Drain waits for separate saves at the spell DC. Death Ward blocks new negative
energy but does not remove old levels. Restore recoverable drained levels only within the chosen
casting's recovery window; Restoration cannot remove a level that is still imposed by a wielded
weapon. `energy-drained` is derived from active levels, not a second modifier. Use the returned
typed `hp` and `effective-level` modifiers **or** their summary fields, not both.

See [Permanent level loss](#permanent-level-loss) for exact grant projection and restoration.

Intelligent items carry their own misalignment rule (canon: INTELLIGENT & ARTIFACTS.txt). A bound
intelligence reports its own pickup penalty through `wielder_penalty` — one negative level for a
misaligned wielder, two for ego 20–29, three at 30+, never actual level loss, unrestorable, and
cumulative with any aligned-weapon penalties. Compose those levels into the same `negative_levels`
sheet input while the item stays in hand.

## Class abilities, racial traits, and senses

`derive_sheet` now applies deterministic class-ability numbers from the recorded class levels
itself: monk AC bonus (Wisdom plus the table ladder, lost in any armor, shield, or a medium/heavy
load, and applied to touch AC) and monk fast movement under the same gate; barbarian fast movement
(kept in light or medium armor, lost in heavy armor or a heavy load); dwarven-defender dodge bonus;
paladin divine grace and blackguard dark blessing (positive Charisma to all saves); monk
diamond-soul spell resistance; duelist improved-reaction initiative; dragon-disciple ability boosts,
natural armor, blindsense, and apotheosis. Racial numbers apply too: darkvision/low-light into the
returned `senses`, halfling +1 on all saves, dwarf +2 saves vs poison/spells/spell-like effects
(applied when save resolution passes the matching `saveAgainst` context), and the dwarf's +4 dodge
vs giants (applied when the attack context names an attacker of the giant type). Conditional grants
— dwarf stability, gnome illusion DC bonuses, racial attack bonuses, and every conditional
class-ability effect — surface as `situationalBonuses` rows carrying their own condition text for
adjudication rather than hidden math. Racial weapon familiarity is honored when the recorded classes
grant the familiar category (dwarf waraxes/urgroshes as martial, gnome hooked hammers). The bonus
catalog gains `racial` and `size` types, published in `mechanics.bonusTypesById`.

`derive_level_loss_sheet`'s feat-prerequisite audit reads class features from a canonical snapshot
(turning with the cleric+paladin stacking rule, wild shape, bardic music, sneak-attack dice summed
across classes, rage uses, favored-enemy count), so revalidation no longer depends on callers
hand-assembling features.

## Barbarian rage

Rage is wired end to end from the corpus.
`rage_profile(core, class_levels, *, ability_mod=None, alignment_id=None, fallen_class_ids=())`
returns the typed summary or None without barbarian levels: tier bonuses from the rage ability's
Raging rows overridden by the greater-rage (11th) and mighty-rage (20th) set-rows, the
indomitable-will enchantment bonus at 14th, hit points per level and the improved Constitution
modifier plus `durationRounds` (3 + improved Con modifier) when the caller supplies base ability
modifiers, uses per day through the alignment gate (a lawful barbarian has lost rage: zero uses, and
sheet effects are suppressed), `fatiguesAfterRage` below tireless rage's 17th level, and the corpus
`entry`/`restrictions`/`featRestrictions` blocks.

Sheet application: pass `raging=True` to `derive_sheet` (a validated sheet input, default False).
The untyped Strength/Constitution bonuses land before ability-score computation so attack, melee
damage, Fortitude and Constitution-derived math all use the improved scores; the Will bonus rides
`save:will` as morale and the –2 Armor Class penalty rides `ac`; indomitable will rides the
`saveAgainst: school:enchantment` context. While raging the sheet omits blocked skill totals from
`skillTotals` and reports them under `skillsBlockedWhileRaging` — every Charisma-, Dexterity-, or
Intelligence-based skill except Balance, Escape Artist, Intimidate, and Ride, plus Concentration —
so callers cannot roll a check the barbarian cannot make. `rage_blocked_skill_ids(core)` returns
that list; `rage_blocked_feat_ids(core, feat_ids)` returns which owned feats are unusable (Combat
Expertise, item creation, and metamagic feats); casting spells and activating command-word,
spell-trigger, or spell-completion items are blocked per `restrictions`.

State: `effects.stateChangesById.rage` ends into a per-encounter `spent` state, so
`end_rage`/`transition(core, 'rage', ..., 'rage-started')` cannot re-enter until the caller applies
`encounter-ended` back to `inactive` ("only once per encounter"). Entry takes no action and is only
allowed during the barbarian's own action (`entry`). Post-rage fatigue still flows through the
fatigue machine and the `fatigued` condition carries its own –2 Strength/–2 Dexterity penalties and
no-charge/no-run flags; the rage ability's two prose fatigue rows are retagged to state
`Post-rage fatigue` so no consumer applies them during the rage itself.

## Bardic music

Bardic music is wired end to end from the corpus.
`bardic_music_profile(core, class_levels, *, perform_ranks=None)` returns the typed summary or None
without bard levels: uses per day (one per bard level, from the bardic-music usage record), and one
entry per song with its minimum bard level, its minimum Perform ranks (from the typed `gates`),
`available`/`levelLocked`/ `performRanksLocked` flags, the target count from the typed Targets
ladder (fascinate 1 + one per three levels beyond 1st; greatness beyond 9th; heroics beyond 15th;
mass suggestion hits any number of fascinated creatures), the save-DC display where the song sets
one (fascinate's DC is the Perform check result; suggestion/mass suggestion are DC 10 + 1/2 bard
level + Cha), the courage bonus magnitude at the recorded level, and the attached duration facts
(countersong 10 rounds, fascinate 1 round per bard level while playing and concentrating, competence
2 minutes while concentrating, the three combat songs while heard plus 5 rounds thereafter, song of
freedom 1 minute of concentration). `bardicKnowledge` carries the check formula, the level bonus and
the +2 Knowledge (history) synergy.

Sheet application: pass `bardic_song='inspire-courage'|'inspire-greatness'|'inspire-heroics'` to
`derive_sheet` for the songs that can include the bard himself. Inspire courage applies the
ladder-scaled morale bonus to attack rolls and weapon damage and to saves against charm
(enchantment-school `saveAgainst` tag) and fear (fear tag); inspire greatness applies the +2
competence attack and +1 competence Fortitude rows (its 2 bonus Hit Dice stay in the corpus for the
caller); inspire heroics applies the +4 dodge AC and +4 morale saves rows. `bardic_song_effects`
fails loudly when the bard level or supplied Perform ranks do not qualify, and the other six songs
target others — they live in `bardic_music_profile` for the caller to run (fascinated targets take
the typed –4 reaction-skill-check penalty through the `fascinated` condition).

## Damage reduction and HP

`derive_sheet` exposes separate `damageReduction` ratings, including Barbarian and Dwarven Defender
class DR. Pass other confirmed active sources (armor, spells, feats, or special abilities) as
`damage_reduction_grants`; the caller resolves prerequisites, duration, and finite spell pools. Each
grant has `amount` and `bypassAnyOf` (OR of AND clauses); an empty list means no ordinary bypass.
For example, `[['good', 'slashing'], ['adamantine']]` is bypassed by either a good slashing hit or
an adamantine hit. Each attack profile carries physical damage and confirmed bypass tags, including
tags from aligned weapon properties. Pass material/magic tags explicitly; wielder alignment does not
align the weapon.

After the table confirms a hit and its rolled damage, call `resolve_sheet_damage` with the defender
sheet, injury state, attack profile, and a unique round ID. Choose the damage type for an either/or
weapon. The resolver takes the highest applicable DR, subtracts the allowance already used that
round, then applies the remaining damage through the normal injury workflow. Pass equipped
spike/host damage profiles explicitly when resolving those attacks. This does not automatically
grant aligned bonus damage or run a combat action.

## Baseline feat prerequisites

`feats.prerequisitePolicy` records the baseline-only rule and field names. Core-aware selection and
audit callers pass it as `policy`; direct legacy `check_feat_selection` and `evaluate_requirements`
calls without a policy retain the same baseline-only interpretation of snapshot `abilityScores`.
When also supplying effective/temporary scores, provide `baselineAbilityScores`; it takes precedence
for prerequisites. Include permanent racial and level increases in the baseline. The level-history
path constructs the baseline snapshot itself; callers are responsible for honoring the legacy
baseline-only contract when no explicit baseline is supplied.

## Contextual combat modifiers

Use `resolve_attack_roll` for a confirmed d20 roll, bonus and target AC; natural 1 always misses and
natural 20 always hits. `confirm_critical` takes the initial roll and a separate keyword
`confirmation_roll`, plus an optional separately confirmed `confirmation_bonus`. An initial
threat-range roll must hit; if no confirmation is supplied, a threat returns `confirmed: null` and
no confirmation total. This replaces the old behavior that reused the initial die. Immunity,
concealment, damage and special automatic-confirmation abilities are separate.

Pass the confirmed incoming attack kind when projecting AC. Prone gives –4 AC against melee and +4
against ranged, and applies –4 to the prone attacker's melee attacks. Crossbows, darts, and shuriken
can be used prone without an extra penalty; other ranged attacks are flagged as unavailable.
Standing is a move action that provokes; resolve reactions at the table. The equivalent prone and
helpless melee AC penalties do not apply twice. Pinned sets effective Dexterity to 0 (modifier –5),
without making the creature helpless. Pass `attack_context` with `incomingAttackKind` and
`attackerIsPinner` to `derive_sheet`; the melee AC penalty applies only against a non-pinner, and
`disarmDefenseModifier` is +4 circumstance against the pinner. Missing attacker context is flagged.
Creature overlays accept `attack_context` (or `attackContext` on the creature link). Pinned ordinary
weapon attacks are blocked; grapple escape and other pinned actions remain table-resolved. Coup de
grace cannot target critical-immune creatures; the rules are recorded but no coup resolver exists.
Sickened weapon damage applies to character weapon attack lines; natural-weapon damage remains
manual. Dodge bonuses stack; circumstance bonuses stack from different sources, not the same source.
Pass stable `sourceId` on effects or their parameters when confirming circumstance sources; absent
IDs fall back to the effect ID. Other named types use the best bonus and worst penalty.

## Movement and condition projections

Character speeds apply Haste to each known movement mode, capped at twice that mode's normal speed
and competing with other enhancement bonuses; half-speed conditions apply afterward. Half speeds
preserve fractional feet and are JSON-compatible in the speed fields. Apply enhancements before
reductions. For each active fitted armor and load table, use the specific source rate when
available; otherwise use the campaign fallback in
`mechanics.tacticalGroundMovement.speedAdjustment.fallbackReduction`: two-thirds of enhanced base
speed, rounded up to 5 ft. without increasing speed. Use the most restrictive result once, not a
reduction on top of a reduction. The source table in `RULES.txt` lists 5–100 ft.; the formula
extends beyond it. Mount barding and load use their own specific tables first and the same fallback
for unlisted rates. Racial exceptions, flight restrictions, and unknown base speeds still require
their normal handling. Creature Haste and other unsupported movement overlays remain for
adjudication. These projections do not validate grid paths, terrain, flying maneuverability, or
whether a conditional run or charge is legal.

## Airborne spell modes and ending flight

`Fly`, `Overland Flight`, and `Air Walk` have typed effects. Apply confirmed casts through
`apply_spell` / `active_effects` and pass them to `derive_sheet`. `aerialModesById` lists
`natural-fly`, `fly`, `overland-flight`, and `air-walk` independently when present. `speedsById.fly`
remains the original natural mode; spell speeds never add to it. The caller selects a mode, not the
maximum of unlike modes. Haste applies separately and Air Walk uses the already-adjusted land speed,
so its Haste bonus is not added twice. Maneuverability, slope, wind, mount training and slow-descent
policy are included as typed information; paths, wind movement and attack/damage rolls remain
caller-controlled.

Pass a known `carried_weight_lb` (or an inventory ledger with known weight) and fitted armor for
Fly/Overland Flight. Unknown load leaves usability/rate pending; armor or load reductions use the
spell's listed reduced rate when unenhanced. For an enhanced rate, the campaign fallback calculates
the reduction after the enhancement; `enhancedBeforeReductionFt` shows the boosted base. Overload
may still be legal under Fly's maximum-load-plus-armor clause; confirm `flyOverloadAllowed` in
`aerial_context` rather than assuming it. The caller confirms the current natural mode can actually
be used with `aerial_context={'naturalFlightUsable': True}`; wing use, load, environment and other
restrictions are not guessed.

Creature overlays accept `aerial_context` (or `aerialContext` on a creature link) with `armorBand`,
`loadBand`, and the same usability confirmations. Haste is applied to newly created spell flight
modes. Because a printed creature speed may already contain an enhancement, supply confirmed _final_
`airWalkLandSpeedFt` and `naturalFlightSpeedFt` in that context when Haste is active; absent those,
the relevant mode speed stays unknown instead of assuming a baseline. Existing creature `speedsById`
Haste overlays remain a separate review item.

At expiration, dispel, or antimagic, first reproject remaining active modes and call
`tools.aerial_modes.resolve_aerial_end` with the ended mode ID, reason, remaining modes,
`core=core`, and altitude. It reads the ended spell's typed slow-descent policy rather than a
separate helper constant. It offers confirmed usable alternatives; pass `use_mode_id` to choose one,
or `decline_alternates=True` to fall/descend instead. An unknown surviving mode produces review, not
a presumed rescue or fall. Antimagic excludes magical alternatives. Without a chosen mode,
expiration or dispel requests a supplied d6 for the 60 ft./round slow descent; antimagic falls
without it. The caller tracks airborne position and rounds, applies any fall damage, and explicitly
calls this helper on the end event; expiry does not schedule descent automatically.

## Improved Familiar

`IMPROVED FAMILIARS.txt` supplies the listed acquisition options, including each option's minimum
**effective arcane caster level**, any minimum BAB, and alignment.
`companions.improvedFamiliarOptionsById` retains distinct stat blocks or references a shared base
definition; it does not automatically create an actor. The Vargouille option specifically excludes
Kiss.

Use `hasFamiliarAcquisitionAbility` when checking whether a character qualifies to learn the feat.
At acquisition, call `tools.improved_familiars.check_improved_familiar` separately with confirmed
feat ownership, `canAcquireFamiliar`, `effectiveArcaneCasterLevel`, `alignmentId`, and
`baseAttackBonus` when required. Alignment can differ by up to one step on each axis. Older examples
not in the dedicated table and other unlisted candidates need a DM ruling. Familiar advancement and
the feat's exceptions remain governed by `FAMILIARS.txt` and `FEATS.txt`.

Standalone Improved Familiar records (worg, hippogriff, howler, winter-wolf) carry typed ability
scores, saves, hit dice, HP, BAB/grapple, and land speed extracted from their stat blocks at build
time, so they project as mounts without prose parsing. A mount-flagged Improved Familiar without
those numbers fails the build. The hippogriff has fly 100 ft. (average), as supplied by the campaign
owner.

## Mount candidates and unusual mounts

`tools.mounted.mount_candidates` lists every mount-flagged creature for one rider with
`sizeEligible` (a mount must be larger than its rider), saddle family, suitability, and per-mode
acquisition prerequisites: `purchase` (ordinary gear items, or the
`companions.unusualMountPurchasesById` records for griffon, pegasus, giant eagle, giant owl, and
hippogriff eggs/young with canon prices, trainer fees, rearing DC 25 over six weeks, the
friendly-attitude requirement where the source states it, and the pegasus's good-or-neutral-master
restriction), `paladin-mount` (level gate plus whether the table must approve the nonstandard
choice), `animal-companion` (class gate and effective druid level), and `improved-familiar` (feat,
effective arcane caster level, minimum BAB, and two-axis alignment, resolved from a caller snapshot
when supplied).

Any mount-flagged creature is a Paladin candidate, subject to level, rider fit and DM permission
unless it is a listed standard choice. Use `dmConfirmedSpecialMount=True` on approval-tier links.
New alternatives without a confirmed advancement profile expose `paladinMountAdvancementNeedsReview`
and retain their unadvanced base statistics instead of guessing a package; balance is deferred.
Existing typed-package candidates still require the necessary hit dice, HP, BAB, grapple and saves.

## Companion stat blocks on the sheet

Pass confirmed companion links to `derive_sheet` as
`companion_links=[{'instanceId': ..., 'definitionId': ...}]`. The returned `companions` entries
contain the entire source stat block and base fields alongside the projected numbers and cumulative
feature names. Keep current damage, chosen tricks, feats, skill ranks, and other mutable state on
the linked actor. Purchased animals do not use these advancement tables.

Familiar progression uses the qualifying familiar advancement track, separate from Improved Familiar
acquisition. Animal companion progression combines Druid levels with half Ranger levels and uses the
alternative creature's listed threshold and adjustment. Familiar HP uses half of `master_max_hp`,
adjusted for active negative levels and any confirmed toad bonus (exclude temporary HP), and its
attack and save calculations use the master's class combat progression where the familiar rules call
for it. Supply confirmed `baseSaveBonuses` for improved familiars as needed. Animal companions gain
bonus Hit Dice, ability adjustments, natural armor, and bonus trick slots. Record each bonus d8 in
`bonusHitDieRolls`; missing rolls leave projected maximum HP unset rather than inventing a number.

The projection does not acquire a companion, allocate feats or skills, choose tricks, or execute
special abilities. Attack routines project attack bonuses where the source notation supports it and
preserve source damage text for review. For finesse or missing source feats,
`sourceAttackAbilitiesById` can confirm the original natural-attack ability (`str` or `dex`);
otherwise an ambiguous ability adjustment stays unapplied and is flagged. A familiar uses the better
of its own Strength or Dexterity for natural melee attacks. The source stat block is reference data,
not a second set of bonuses to apply.

Dismissing a familiar (including to adopt an improved familiar), or losing it to death, requires a
DC 15 Fortitude save: lose 200 XP per level in the relevant Wizard or Sorcerer class on failure, or
100 XP per class level on success, with a floor of zero XP. A replacement must wait a year and a
day. `companions.familiarLossByClassId` preserves the source rule, and `resolve_familiar_loss`
calculates XP from the table's save total. The caller records the loss, updates XP, and enforces the
replacement wait using the campaign calendar before setting `canAcquireFamiliar`.

## Magic item grants on the sheet

Catalogue `itemGrants` resolve in both sheet input modes: ledger-backed sheets (with
`inventory_state` and `actor_id`) walk every carried instance, and direct `equipment=` sheets
resolve the grants of the equipped entries. A `worn` grant needs the item in one of its
`allowedSlotIds`; `possessed` grants work while carried (Cloak of Charisma's prose keys on
possession). `requiresAssignment` facts on the equipment entry (like `iounOrbitConfirmed`) and
`wearerGate` race or tradition gates filter the same way in both modes. A consumed instance
(`state.consumed`, e.g. a delayed item that has fired) grants nothing. Wielded-weapon grants ride
the attack lines; command-word properties start per `initiallyActive` and toggle through
`command_weapon_property`, which spends the property's `commandAction`. Spell-granted equipment
enhancements (Magic Vestment) compose with the item's own enhancement through highest-same-type
resolution.

## Equipment slots and two-weapon fighting

`derive_sheet` accepts role-based `hand` assignments (`primary` or `offhand`), independent of
physical handedness. Give a two-handed weapon `gripHands=['primary', 'offhand']`; one-handed weapons
can use `hand` alone. Shields reserve their assigned grip except for bucklers, and locked gauntlets
occupy a separate gauntlet slot on each hand. Optional `slotId` reserves a body slot (including
`ring-left` and `ring-right`); these are caller-confirmed placements, not inferred magic-item
eligibility. Conflicting declared slots are rejected. Unassigned weapons still get their standalone
attack profiles but do not form a two-weapon routine.

Pass verified `feat_ids` and optional `ranger_combat_style='two-weapon'`. A separate
`twoWeaponRoutine` shows the full-attack penalties and the extra off-hand attacks from Improved and
Greater Two-Weapon Fighting. Ranger style applies in light or no armor. Set
`double_weapon_instance_id` to use both ends of an equipped double weapon. Two-Weapon Defense
contributes a nonstacking shield bonus (+2 with confirmed `fightingDefensively` or `totalDefense`
context). The routine does not spend actions or decide which attacks the player makes.

For a shield bash, provide `bashWeaponId` on a shield assigned to a hand, plus `additionIds` for
installed spikes. For a confirmed bash, pass the shield instance in `shieldBashUsedInstanceIds` to
suppress its AC bonus unless the actor has Improved Shield Bash. For confirmed weapon use with the
buckler arm, supply `bucklerArmUsedInstanceIds` to suppress its defense. Record these facts in
encounter state; merely equipping gear does not execute an attack or reload a crossbow.

### Familiar Spell choices and display

Supply `known_spell_levels` (spell ID → level at which the character knows it) to `derive_sheet`.
`familiarSpellChoices` separates eligible spells from those needing material-cost confirmation. Only
known spells of levels 0–8 qualify; XP components and material components above 1 gp disqualify a
spell. Pass confirmed costs through `verified_material_cost_gp`. Use
`check_familiar_spell_selection` to validate the pick together with the feat prerequisites.

Store each selection as a separate `feat_choices` entry with `featId='familiar-spell'` and
`choices={'spellId': ...}`. `familiarSpellGrants` groups those choices by spell ID and labels them,
for example `Familiar Spell, Magic Missile 2/day`. This is the daily grant, not the number of uses
remaining.

### Weapon Focus choices and display

`derive_sheet` derives class weapon proficiencies from the recorded class levels, armor-style:
categories expand to items and prose qualifiers resolve through the class's own source text, so the
monk's 'crossbow (light or heavy)' grants the simple crossbows without the exotic variants.
Confirmed `weapon_proficiencies` item IDs merge in for special cases, such as an exotic-proficiency
feat, so choices list even when the weapon is not equipped. The sheet also recognizes equipped
weapons explicitly marked proficient. Grapple and Unarmed Strike are always listed; Ray is listed
with at least one level in a spellcasting class. `check_weapon_focus_selection` validates the
choice, BAB +1, and the restriction against taking the same choice twice.

Record each selection in `feat_choices` with `featId='weapon-focus'` and
`choices={'weaponId': ...}`. `weaponFocusGrants` displays labels such as `Weapon Focus, Ray`; the
sheet applies the +1 to matching weapon attacks, unarmed strikes, or grapple checks. Core generation
marks spells whose **Effect** text contains `ray` or `rays` with `attackProfile.kind: ray` and links
them to the typed Ray choice. With Ray selected, each matching known spell shows
`weaponFocusAttackBonus: 1`. Pass the updated `known_spell_levels` when a spell is learned; there is
no per-spell feat entry to maintain.

Greater Weapon Focus and both Weapon Specialization feats use the same exact weapon choice as their
prerequisites. The sheet combines confirmed selections as attack and weapon damage modifiers,
including ray spell entries. Overwhelming Critical checks the selected melee weapon against the
matching Weapon Focus and Improved Critical picks; its extra critical dice are reference data for a
confirmed critical, not an automatic roll.

### Spell Focus choices and saving throws

The core defines school IDs in `magic.schoolsById` and links every spell to its school.
`spellFocusChoices` lists available schools for Spell Focus and Greater Spell Focus, excluding
Universal. Greater Spell Focus requires Spell Focus for the same school. Each contributes +1 to
saving-throw DCs for that school; the two distinct feats stack, but duplicate selections of the same
feat and school do not. Confirmed `feat_choices` supply the bonus in known-spell entries and in
`plan_cast`. This modifies the defender's **saving throw DC**, not caster-level checks to overcome
spell resistance.

### Other feat grants

Every epic feat carries a source-linked character level 21 requirement in `prerequisites.allOf`.
Confirmed `feat_choices` feed Skill Focus into skill totals, add martial and exotic proficiency
grants, and project Improved Critical and Rapid Reload on matching equipment. Keen and Improved
Critical do not multiply one another. Reload timing is descriptive; the encounter still adjudicates
hand use and opportunity attacks.

Toughness contributes `featMaxHpBonus`; add it once when assembling the actor's maximum HP. Pass
confirmed `turning_pool_ids` to project Extra Turning's daily capacity bonuses independently of uses
remaining. Spell Penetration and Greater Spell Penetration contribute `spellResistanceCheckBonus` to
cast plans, independently of Spell Focus. Spell Mastery is repeatable: record each pick's
`spellIds`, using the Wizard's known spells and Intelligence modifier at selection. The spell list
flags mastered spells; it does not bypass the Wizard spellbook requirement.

The generated `inventory.equipmentSlots` lists slot IDs and Ranger two-weapon style grants; weapon
`gripProfile` entries and shield `reservesGrip` flags hold the item-specific defaults. Runtime
helpers validate the declared equipment and apply those defaults. Familiar Spell limits and
per-selection daily uses are in `feats.byId.familiar-spell.spellGrant`; known spells, verified
component costs, and remaining uses stay outside the core.

### Wizard spellbooks

`magic.wizardSpellbook` defines the standard 100-page book and the page rule: one page per Wizard
spell level, minimum one page. Track separate book instances with inventory. `new_spellbook` creates
a blank record and `learn_wizard_spells` records confirmed acquisitions, using Wizard list levels
and rejecting a batch that exceeds capacity. Starting spells, level-up choices, and copies use the
same page accounting; eligibility to acquire a spell is confirmed before recording it.

Pass accessible books to `prepare_spell` as `accessible_spellbooks`. The Wizard spell must be
recorded at its base level on the Wizard track (for a cross-list Spell Knowledge pick, use the
recorded grant level); metamagic changes slot cost, not pages. The table's spellbook requirement
applies even to _read magic_. Spell Mastery remains visible on the sheet but does not bypass this
preparation check. Losing a book does not erase an already-prepared spell. Other class tracks
continue to use their own spell access rules, even when the character is also a Wizard or knows the
same spell through both classes.

### Wizard study and school specialization

Keep `new_wizard_learning()` state per Wizard casting track. `begin_wizard_study` records the
accessible scroll or other wizard's book and the study deadline; `finish_wizard_study` takes a
table-confirmed Spellcraft total **before** the separate specialty bonus. Failure records actual
ranks for the retry gate. Success returns a scroll instance ID to remove (if applicable), but does
not add a known spell. `inscribe_understood_spell` checks a separate full day, book capacity, and
materials (100 gp per page) and returns the updated book and known-spell state. Persist each
returned state together with its inventory/material changes. `learn_wizard_spells` remains the
low-level writer for confirmed starting or level-up grants; external study uses the staged workflow.

Use `choose_wizard_specialization` at first **Wizard class level** to record the permanent choice of
a specialty or generalist. Keep the returned record even for a generalist and supply it as
`existing_choice` on any attempted update; pass the saved choice to learning, slot budgeting, and
cast planning. The specialization validator enforces two distinct prohibited schools (one for a
diviner), and does not allow prohibiting Divination or choosing Universal. The Wizard-only
`specialist` pool holds one additional slot for each available spell level, and cast plans for this
pool require a matching school. Use `wizard_spell_item_school_allowed` for the prohibited-school
check when the character is using a scroll or wand as a Wizard. The caller confirms access,
uninterrupted study/writing, and item use; other casting tracks are unaffected.

### Spell components and casting conditions

Spells have a generated `componentProfile`, including tradition alternatives such as `M/DF`, and
source text and stated amounts for recognized priced materials. Unpriced materials, including named
ones, are supplied by an equipped pouch or waived by Eschew Materials. Materials with a stated cost
require actual inventory access; confirm it through `accessibleMaterialSpellIds`. Focus uses an
accessible pouch; divine focus uses the class-specific item types in `magic.componentRules` or a
confirmed equipped deity weapon for holy-symbol classes. Use `choose_cleric_holy_weapon` at first
Cleric class level and persist its result.

Pass `component_context` to `plan_cast` for an actual casting decision: `equippedItemIds`,
`accessibleItemIds`, `accessiblePricedMaterialSpellIds`, condition IDs/flags, and any confirmed
`holyWeaponId`, `silenced` or `hasFreeSomaticHand` facts. An omitted context produces `not-checked`,
not a readiness confirmation. A blocked plan cannot be scheduled. Silent Spell removes the verbal
requirement before Silence and deafness checks; Still Spell removes the somatic requirement before
free-hand and armor checks. Conditions preventing action/concentration can block casting; Entangled
adds a Concentration check. Use `resolve_component_cast` with the table's rolls before applying
effects. Check armor failure separately. The caller confirms area membership, access, and any
component consumption or XP cost; Focus prose, unusual conditional costs, remain available for table
review. Set `deafnessAdapted` in cast context and `deafness_adapted` on the sheet only after a DM
ruling. Calculate confirmed casting injury DCs with `casting_injury_concentration_dc` and pass the
checks to `resolve_cast_completion`.

Holy symbols, holly, and mistletoe carry `divineFocus` profiles on their item definitions. A
confirmed deity weapon inherits a holy-symbol focus profile for that actor only. Pass the saved
selection as `holy_weapon_id` for sheet display and `holyWeaponId` in casting context; the cast
check requires the selected weapon to be equipped.

### Permanent level loss

A failed save removes an actual level immediately and records the save time.
`minimum_restoration_caster_level` returns the timing minimum for a recorded energy-drain loss:
round elapsed time up to whole days for Restoration or whole weeks for Greater Restoration (minimum
1). Actual spell access is checked separately. Restoration returns one eligible level; Greater
Restoration returns all eligible levels in active-prefix order. Neither restores a Raise Dead cost,
nor does an out-of-window casting automatically make the loss irrevocable. Apply a confirmed Raise
Dead level cost with `apply_permanent_level_loss(..., cause='raise-dead')`; first-level Constitution
costs and the rest of the spell are table-owned.

`record_level_choices` awards XP normally while losses are outstanding. Each earned level replaces
the lowest unresolved level with fresh choices and removes that loss from the Restoration
candidates. Higher losses keep their original timestamps and choices. For example, earning 9th level
after losing 9th and 10th leaves only 10th recoverable. If a new choice makes a later saved
progression invalid (such as a missing prestige casting target), resolve that conflict at the table
rather than silently substituting a choice.

`lost_level_recovery_options` reports each outstanding loss, elapsed time, the timing minimum, and
the ordinary Cleric casting floor: Restoration is a Cleric 4 spell (normally caster level 7), and
Greater Restoration is a Cleric 7 spell (normally caster level 13). The displayed minimum for an
ordinary Cleric is the greater of timing and that floor. `commit_restoration_cast` takes a confirmed
casting, applies the cure, and charges the caster 500 XP for Greater Restoration without reducing
their level. Existing spell ledgers are reconciled after actual loss, restoration, or replacement
advancement without refunding spent slots. Call `derive_level_loss_sheet` with `now` to include
timed negative levels; `maxHp` reflects the active build, while `effectiveMaxHp` includes
negative-level penalties. Current HP and inventory remain separate.

Use `derive_level_loss_sheet` to show the surviving character numbers and reproject linked
companions. Falling below all qualifying levels suspends a companion's advancement and flags the
relationship for table review. Coordinate current HP, actual spell ledgers, and other mutable state
with the projection; this helper does not replay recovery or inventory events.

## Natural weapons and forms

Use `mechanics.naturalWeapons` for the shared weapon types and damage-die steps. Racial attacks and
recognized creature attack routines expose `naturalWeapons` with a `naturalAttackId`, attack count,
damage dice, and physical damage types. Use `tools.natural_weapons.weapon` to build typed attacks
for custom sources. Record `naturalAttacks` for permanent additions, `availableNaturalFormIds` for
confirmed accessible forms, and `activeNaturalFormId` for the current form. Catalog creature IDs
supply built-in rosters; `naturalFormsById` supplies explicit rosters for custom or template forms.
The active form roster replaces the base roster for this projection; this does not itself activate a
transformation or change size, reach, or ability scores.

Improved Natural Attack requires BAB +4 and an eligible `naturalAttackId`. The choice applies once
to matching attacks, including across forms, **unless** the creature's printed damage already
incorporates the same feat. The projector does not apply that increase again. If a source lists the
feat without a target, or has no feat list, the increase is withheld and the attack is marked
`needsReview` rather than guessing. For a creature link, `sourceImprovedNaturalAttackIds` can record
the complete confirmed list of source feat targets. For a catalog form, pass
`natural_form_source_attack_feats={formId: [naturalAttackId, ...]}`; character records may store the
mapping as `naturalFormSourceAttackFeats` for level-loss projection. Explicit source feat targets
must agree with the printed feat list and attacks. For a custom form roster, each relevant entry
must set `sourceIncludesImprovedNaturalAttack` to `true` or `false`; missing facts leave that attack
unmodified for review. Confirmed duplicate bonus-HD choices are suppressed and reported under
`bonusHdAdvancement.featPrerequisitesNeedingReview`, not removed from the stored history. Use
`naturalWeapons` for projected dice; the source attack text remains unchanged. Alternatives and
special riders remain subject to source-based adjudication.

For creatures whose source grants rake on a pounce, `pounceNaturalWeapons` contains two extra claws
with the listed rake dice and attack bonus. Pass `confirmed_pounce=True` on the charge to include
them in the active routine; this does not resolve the charge or its attacks. A claw feat pick
applies to those claws as well as to the normal claw routine, subject to the same already-included
and unresolved-source checks.

## Mount and barding projection

`mechanics.mountedCombat.bardingFitPolicy` records the rule and each creature's
`mountProfile.requiresBespokeBarding` is the current provisional classification. For an unusual
mount, barding must be bespoke for the particular creature; matching the catalog size alone is
insufficient. Pass `barding_bespoke_confirmed=True` for that individual pairing after confirming its
fit, or the mounted projection is blocked. Other harness/body-fit rules are deferred.

Link each creature instance once in `companion_links`; purchase definitions can use the base
creature records referenced by `inventory.packAnimalsById`. Use `acquiredByClassId` for a Ranger or
Sorcerer acquisition and save the animal's completed Handle Animal state as `training`. Supply
`mount_link` on the rider sheet with that same `instanceId`, `rider_weight_lb`, and
`rider_inventory_lb`. Optional inputs include saddle `itemId` and `sizeId`, `barding_id`,
`saddlebags_payload_lb`, and confirmed `suitability` or `saddle_fit`. A confirmed mounted charge
with `weapon_id` exposes lance damage metadata without resolving the attack. Use `mounted` for the
contextual Ride modifiers and mounted load/movement; required saddle size tracks the mount's current
size unless confirmed fit overrides it; the base creature sheet remains independent of the rider's
current assignment. The armor's listed price and weight already include size multipliers. Normal
saddlebags hold up to a light load, but their payload is not an extra allowance above total carrying
capacity.

The three war-mount definitions come from `WAR MOUNTS.txt`. A purchase uses the ordinary base sheet
and its combat-riding acquisition training. Set `acquiredByClassId='paladin'` only for a creature
actually acquired via that class, and supply recorded `bonusHitDieRolls`. The helper projects the
Paladin package for the heavy warhorse and warpony; other sourced war mounts require
`dmConfirmedSpecialMount`. The riding dog and Large shark also reuse their existing base definitions
with `dmConfirmedSpecialMount=True`. For calling, dismissal, expiry, and death, see
[Paladin special mount service](#paladin-special-mount-service). When directing a combat-trained
mount to attack, the rider's own attacks use the separate DC 10 Ride check, not the DC 20 check to
control an untrained mount in battle.

The unusual mount sheets come from `UNUSUAL MOUNTS.txt`. Standard mounted projection uses their
listed land and flying movement separately. `flightStatus` blocks flight above light load; medium or
heavy barding also prevents flight. `mechanics.aerialMovement` describes maneuverability, stalls and
dives; aerial paths and airborne feat actions are still table-resolved. For griffon, pegasus, giant
eagle, and giant owl, supply a fitted exotic rider saddle. Use `plan_training` with
`friendly_confirmed=True` only after the table confirms attitude; their source-specific
combat-riding plan uses DC 25 and six weeks. Giant eagle eggs cost 2,500 gp, chicks 4,000 gp, and
training/rearing 1,000 gp; its load limits are 300/600/900 lb. The giant wasp has fly 60 ft. (good)
but is not a mount candidate pending its missing Intelligence and training details. A successful
plan records combat readiness without inventing other learned tricks.

Use `acquisition='ordinary'` on a creature link to reuse an existing companion or Improved Familiar
base block without granting a class package. A separate `mount_link` uses that same `instanceId`.
Hippogriff and howler use their listed training and exotic saddle rules. Worg suitability is sourced
and it takes a standard saddle; willingness still requires confirmation. Flying and non-quadrupedal
mounts require a fitted exotic rider saddle under the campaign rule. Mounted climbing exposes the
campaign's DC 5 Ride check when a climb speed is listed.

`derive_sheet(..., draft_links=...)` accepts vehicle links with `instanceId`, `vehicleItemId`, and
`pullerInstanceIds`, plus optional `passenger_weight_lb`, `cargo_weight_lb`, and
`terrain_multiplier`. `draftByInstanceId` holds vehicle load and Work command projections. Only
sourced pack-animal profiles are supported; one puller cannot be assigned to two vehicles. Ordinary
riding can coexist with pulling, but combat riding cannot. For unmounted pullers use
`carried_weight_lb_by_instance` for cargo and tack, excluding any pack saddle listed separately in
`pack_saddle_by_instance`. A pack saddle blocks all riding. For ridden pullers the mounted load
supplies rider, tack, and cargo weight; do not enter that load again on the draft link.

Ordinary riding is class-independent. `riding` and `combat-riding` are separate Handle Animal
general purposes. Only a creature explicitly acquired through Paladin's level-5 special mount
feature receives the special mount package and starts combat-riding trained under the campaign rule.
The initial training is retained alongside further recorded tricks.

To display training choices alongside a creature sheet, pass `trainingContext` on its link (or call
`training_choices` directly). Supply `handler_ranks` and optionally `purpose_suitability` keyed by
purpose ID, `has_scent`, and `friendly_confirmed`. `True` confirms a prerequisite; `False` rules it
out; omission leaves an unsourced prerequisite for review. Choices return `known`, `available`,
`blocked`, or `needs-review`. Available choices show the DC, training time, and tricks gained or
lost. This is a preview, not an assignment: use `plan_training` and only save `trainingState` after
`training_status` reports completion.

### Mounted encounter actions

Pass the rider sheet's `mounted` projection to `tools.mounted_encounter`. A sheet link alone does
not put anyone in the saddle: `mount_or_dismount` updates `mountedByRiderId` after validating the
pairing and spending the rider's action. Pass resolved Ride totals (including applicable modifiers
and fast-mount armor check penalties). Confirm reach or dismount space at the table. `control_mount`
handles non-combat-trained mounts in battle.

`move_mounted` uses the mount's movement budget on the rider's turn. Declare and confirm the
movement sequence before asking for its attack modifiers; ranged double-move/run attack timing is
reported, not simulated. Use `spend_mounted_attack` to spend the rider's attack action and obtain
its modifiers, then resolve hits and damage separately. `resolve_mount_fall` removes the link and
reports fall damage dice; a failed mounted-climb check instead flags fall position and damage for a
ruling. Map movement, charge paths, unusual movement and load, and the mount's ability to act still
need confirmation. When `project_mount` receives a current creature sheet, it carries
`conditionFlags` forward: known no-action/immobile, no-run/no-charge and limited action flags
constrain `move_mounted`. Refresh the projection after condition changes; an omitted creature sheet
does not establish that the mount is healthy. Mounted feat exceptions, rider-specific movement
restrictions, mounted spell timing, and automatic unconscious-rider checks are not resolved by these
helpers.

### Animal companion selection and replacement

`animal_companion_choices(core, history, aquatic_campaign=...)` lists the eligible options and
reasons for blocked choices. The effective Druid level is Druid levels plus half Ranger levels
(rounded down) once either class grants the feature. Ranger 4 is required to qualify through Ranger
alone, not to contribute Ranger levels to a character who qualifies through Druid. Check the
unadjusted total against each alternative list's minimum; then apply the chosen creature's
adjustment to read the progression table. Both classes advance the same companion, regardless of
which granted the original link.

Persist the result of `acquire_animal_companion` as the character's `animal_companion_state` and
pass it to `derive_sheet`. `release_animal_companion` ends the active link and records dismissal or
death. A replacement uses a new instance ID and requires confirmation of 24 uninterrupted hours of
prayer. Keep former creature records separate; they do not transfer choices or gear to the
replacement. Ordinary mounts and familiars do not consume this slot.

`featureFlags['animal-companion']` reports class access, independently of whether the slot is
occupied. `animalCompanionFeature` reports the current class contributions and effective Druid
level. Dismissal or death does not reduce it; a replacement's own list adjustment is the only
creature-specific level adjustment. Class thresholds and divisors, alternative list thresholds,
replacement requirements, and the progression tables live in `dnd-core.json`.

Animal companion choices expose `mountCandidate` and the same `mountProfile` used by the mount
projection; selection never confirms a pairing. Use `assign_bonus_trick` for immutable
progression-granted picks and store `companionBonusTrickIds` in the individual's training state.
These picks have no Handle Animal check or time cost, do not consume normal slots, and are
suppressed if the active progression no longer grants enough bonus slots. Store confirmed bonus-HD
picks in `bonusHdChoices` keyed by `bonusHdIndex`; records contain `skills` (`skillId`, `points`,
`ranks`) and an optional `featChoice`. The sheet exposes active added ranks and feat choices without
inferring baseline ranks from skill totals or certifying feat prerequisites.

`companionFeatures` contains Link, Share Spells, conditional Devotion, the current evasion rule, and
Multiattack when active. Helpers in `tools.animal_companions` use confirmed command, spell, and save
facts. Track the ongoing spell and any broken sharing link externally. The natural-attack projection
handles the companion extra primary attack at –5 for parseable routines. A newly selected, bonus-HD,
or companion-granted Multiattack changes the projected routine only when the printed Feats field is
present and does not already list Multiattack, and the link supplies
`sourceSecondaryNaturalAttackIds` (unique IDs in the full routine) and
`sourceSecondaryNaturalAttackPenalty: -5` to confirm the source's ordinary penalty. This
confirmation must apply to every occurrence of each named ID. Without it the source attacks stay
unchanged and `needsReview` records the pending decision. Pounce and ordinary/special-mount
Multiattack projections remain manual; text routines are retained as printed.

`CREATURE ROLES.txt` is the canon role index for the stat-block files. Every creature definition,
including Improved Familiar options, carries its `roleFlags` and a source anchor in core. The table
gives independent yes/no eligibility for mounts, beasts of burden, familiars, and animal companions;
Paladin alternatives separately require DM approval. Use `creature_options_by_role` for catalogue
filters. Familiar and companion options still apply their acquisition prerequisites. A purchase must
match a catalogue item for the same eligible mount or beast of burden. A mount flag does not waive
checks for the rider, tack, load, or training.

Light horse, heavy horse, and pony share their ordinary base definitions across purchase, draft
work, and animal companionship. A link with a matching `purchaseItemId` and no class package uses
the ordinary racial-HD stats and purchase training. An approved Paladin option uses its separate
advancement package, without changing the creature definition or mount compatibility.

Hawk, owl, badger, and Medium viper share one base definition each across their familiar and
companion options. The two crocodile acquisition options share one base too: the aquatic starter
option and the level-gated alternative retain different eligibility and progression. Shared choices
carry `creatureId`; use `acquisitionOptionId` on the link alongside the canonical `definitionId` to
select the appropriate package. The character sheet reports both IDs.

Creature definition IDs name the base creature or variant, such as `horse-light`, `warhorse-light`,
and `pegasus`. Source files are recorded separately. A named acquisition option such as
`hawk-familiar` points to a base definition; it is not another creature.

An explicit `beast-of-burden` role grants `defaultTrickIds: ["work"]` on the base definition.
Creature projection adds Work to existing training without changing its training purpose or
consuming a companion bonus-trick choice. Being driven is a vehicle assignment under a driver, not
an automatic result of knowing Work. A trained Work command is normally a move action at DC 10.

Set `driverInstanceId` on a `draft_links` entry to distinguish a driven team from an unstaffed draft
assignment. The vehicle projection reports `driverInstanceId`, `drivenPullerInstanceIds`, and each
puller's Work command. This records the assignment, not a successful check or vehicle movement. One
driver cannot drive two vehicles at once or also be assigned as a puller.

Draft projections also expose `workDialoguesByInstanceId`. See [Rule dialogues](rule-dialogues.md)
for the encounter resolver and other places where the existing wiring can support structured
prompts.

### Paladin special mount service

Pass `paladin_mount_state` (initially `{}`), `game_seconds`, a caller-defined campaign `day_id`, and
any `fallen_class_ids` to `derive_sheet`. The sheet reports `paladinMountService` and excludes an
absent mount from active creature, ride, and draft projections. Legacy callers that do not opt in
still get the stat-block projection. Use `tools.paladin_mount.transition_mount` for `call`,
`dismiss`, `sync`, and `death`. In encounters supply the encounter and Paladin actor ID; the caller
confirms adjacent space and uses a consistent encounter clock. Synchronize on expiry or loss of
service. The transition detaches encounter riders and reports any required draft cleanup or dropped
gear; placement and fall consequences remain caller decisions. Gaining a Paladin level ends the
replacement lockout early; the attack and weapon-damage penalty lasts the stated thirty days. Use
`update_mount_gear` while present; it records gear, not a general ownership transfer.

For ledger-backed sheets, use `transition_mount_inventory` rather than the legacy per-mount gear
list. See [Item custody design](item-custody-design.md).

### Mundane purchases and character generation

`inventory.purchaseRules` points to existing prices in copper; no separate price list is maintained.
Use `tools.item_purchase.quote_purchase` to preview cost and affordability (`item-purchase`
tooltip), and `purchase_items` to validate a paid receipt and resulting balance. Quantities count
catalogue units, so one unit of `weapon:arrows-20` buys a bundle of twenty. For a persistent ledger,
use `tools.item_custody.buy_items` to debit the purse and mint item instances in the same
transaction. The lower-level receipt helper alone does not mutate custody. Items without a listed
price cannot be bought through this helper.

Pass `initial_generation=True, character_level=1` to use the curated starting shortlist. It does not
restrict ordinary shopping, replace class-granted gear, or check proficiency. Starting money is
supplied by the caller.

### Persistent item ledger

`tools.item_custody.new_inventory` creates campaign state, separate from the catalogue. `buy_items`
applies funds and mints instances in the same returned state; `add_item` registers grants or
discoveries. Persist the returned state atomically. Use `add_item(..., weight_lb=...)` when a
catalogue-backed instance has a known generated or adjudicated weight different from its base
catalogue weight; this per-instance override feeds carried load and container capacity without
changing the shared definition. Unknown weights still fail closed. Use `move_item` for custody
changes (including pickup), `transfer_item` for ownership changes, and `equip_item` / `unequip_item`
for slot assignments. Confirm access externally before moves. `drop_item` leaves a visible Dropped
entry and clears obsolete assignments; `leave_behind` removes it permanently and requires
confirmation for a container with contents. `replace_item_definition` preserves instance ID,
ownership, and state but clears equipment assignment so the new form can be equipped and validated.

Call `derive_sheet(..., inventory_state=ledger, actor_id=...)` instead of passing equipment and
weight independently. Linked creatures get their own inventory views. Use
`transition_mount_inventory` for ledger-backed Paladin mounts: sync expiry and conduct state before
inventory actions. It toggles carrier access and moves gear left on death to generic tracked world
custody; a descriptive location ID is optional. Pulled vehicles also use world custody without a
required location ID. Vehicle cargo, detailed container capacity, reach, and mounted tack resolution
still use caller-confirmed inputs; the ledger does not guess them.

### Purse and mundane sales

Sheet inventory exposes `purse` with a copper balance and pp/gp/sp/cp display. The denominations are
display only: the purse has no physical weight or exact change rules. Purchases, sales, and
confirmed `adjust_purse` awards or expenses all use the same balance. `quote_sale` previews the
standard half-price offer (rounded down per item). `sell_items` requires confirmation, transfers the
existing instances to a merchant, clears obsolete equipment assignments, and credits the seller in
one returned state. Empty containers first and retrieve dropped gear before selling. Barter, trade
goods, and merchant funds are not modeled by this helper.

### Tracked world storage

Use `store_item` for a tracked cache rather than `leave_behind`. Stored and Dropped entries are
distinct on the sheet and neither counts toward load. Move gear between an accessible carried
container and either kind of tracked world container with `move_item(..., access_confirmed=True)`.
Use `preview_leave_behind` before confirming permanent removal; it lists every nested instance that
will be removed. An abandoned container is no longer a valid destination. These operations do not
move or change purse coinage.

### Composed magic items in combat

`attacks` exposes typed bypass tags, conditional attack/damage totals, extra hit or critical dice,
and special-event descriptors. Pass `attack_context.targetAlignmentTags` and `targetBaneFoeIds` to
qualify bonuses; missing facts produce review IDs, not speculative damage. Extra dice are not part
of multiplied base damage. The caller confirms hits/critical results and supplies rolled damage. Use
`command_weapon_property` to toggle a supported weapon command with the encounter's action budget.
`fullAttackOptions` shows one noncumulative speed/haste extra-attack option and the applicable
single-weapon and two-weapon bonuses; it does not roll or spend a full attack.

Fitted armor and shields contribute to `itemDefenses`; the damage helper uses item energy resistance
per attack and applies damage reduction normally. A confirmed critical or sneak attack can be
checked using `fortification_check` before rolling damage. The confirmed light/moderate/heavy
chances are 25/75/100%; this is only a chance to negate the critical or sneak-attack extra damage,
not general immunity or damage reduction. Spell resistance is reported for the spell resolver or
caller; it is not automatically checked on every spell in this pass.

A referee may register reference-only properties on loot using `manual_properties_confirmed=True`.
They appear as `manualPropertyIds` in `inventory.magicItemsByInstanceId`, with their full
descriptions available in core. They grant no automated numeric or encounter effects. Specific named
item descriptions and the remaining special material rules are still separate.

For a contextual skill result pass `skill_tool_uses` keyed by skill ID. Each entry names the
carried/equipped `instanceIds` being used and any check facts (e.g. `valuedByWeight` for a scale),
or confirms `improvisedTools`. The sheet returns `toolCheckModifiersBySkillId` for the tooltip. A
generic masterwork tool only contributes on `appropriateMasterworkTool=True`; carrying it is not
enough. An alchemist's lab applies to the `alchemy` Craft specialty.

Weapon attack lines separate `strengthDamageModifier` from `weaponDamageModifier` (other typed
modifiers), and report their sum as `totalWeaponDamageModifier`. Composite bow rating and mundane
masterwork can be recorded on instance `state`. For spell failure with composed armor pass the IDs
from `wornEquipment` and `inventory_state` to `plan_cast`; prices and custody are unchanged by the
casting preview.

### Magic accessory workflows

`inventory.magicAccessoryTables.tablesById` owns market prices. Each market row links to `itemId`,
or `itemIds` for grouped spell/form alternatives. Definitions reference the shared `spellId`; there
is no second spell catalogue or automatic access to the mundane shop. `resolution: reference-only`
means the item can be kept in inventory but must not be awarded automatic abilities.

- **Passive rings:** Add with `add_item`, then equip in `ring-left` or `ring-right`. Protection,
  Climbing, Jumping, and Swimming (including improved versions) use the existing typed modifier
  resolver.
- **Wands and staffs:** Register with `register_trigger_loot`, explicitly supplying remaining
  charges. If a wand row does not give spell level or caster level, pass the confirmed item values;
  the resolver does not infer them from price. For staffs select `power_id` and provide the
  wielder's confirmed `staff_track` (spell list, ability, caster level) and feat choices. Use
  `preview_trigger` before `use_trigger`. Unsupported effect resolution requires `manual_outcome`;
  timing beyond the immediate workflow is blocked. Staffs also work under Use Magic Device without a
  confirmed casting track: `use_trigger(..., umd_roll=(die, total))` resolves the DC 20 check, the
  staff's own caster level floor applies, the wielder's own caster level may be supplied as a fact
  via `staff_track=dict(casterLevel=...)`, and the save DC is recorded as uncomputed rather than
  conjured; a natural 1 with failure locks that actor out of that staff for 24 hours.
- **Potion, oil, or scroll:** `register_single_use_loot` creates one dose or one inscription.
  `single_use_plan` reports target/access blockers, action, provocation, potential ASF, and any
  caster-level check DC. `use_single` requires the confirmed outcome and explicit failure
  consumption. For the automated check layer and multi-inscription scrolls use
  `tools/scroll_inscriptions.py`: `register_scroll` puts several inscriptions on one physical scroll
  (any scroll definition may be the shell), `scroll_entry_plan` plans one entry, and
  `use_scroll_inscription` resolves the automated checks from caller-supplied (die, total) pairs —
  the caster level check (DC = scroll CL + 1, natural 1 always fails) only when the user's CL is
  lower, the DC 5 Wisdom mishap check on failure, the seven transcribed mishap outcomes
  (caller-confirmed; the delayed-effect entry takes rolled hours), Use Magic Device list emulation
  at DC 20 + scroll CL with the effective ability score at result – 15, and the 24-hour
  actor-plus-item lock after a natural 1 with failure. Whether a failed or mishap activation
  consumes the writing stays a confirmed ruling (`consume_on_failure`).
- **Metamagic rods:** Resolve a held rod with `metamagic_rod_for`, pass its result to
  `plan_cast(..., metamagic_rod=...)`, then use `begin_rod_cast` to commit the slot, action, and
  daily rod use together. The rod feat modifies the cast but is not part of the preparation
  signature or slot surcharge.
- **Delayed activation (downtime):** For a use whose spell casting time is longer than a current
  turn, `begin_delayed_use` / `begin_delayed_trigger_use` (in `tools/item_delayed.py`) validate the
  ordinary plan, reserve the resource untouched, and queue an `item-activation` deadline on the
  campaign clock. Advance the clock (it stops at the deadline), then `complete_delayed_use` debits
  the inscription or charges and applies the effect — the source-defined consumption phase — while
  `interrupt_delayed_use` breaks the reservation with a confirmed consumption ruling. These are
  downtime transactions; in-encounter long activation stays with the encounter's own adjudication.
- **Item checkout:** `tools/item_checkout.py` lends an item from a keeper to a borrower as its own
  transaction: `check_out_item` transfers custody and records a loan (optionally queueing an
  `item-checkout-due` clock deadline), `check_in_item` returns the item and resolves the deadline,
  and `overdue_loans` only lists what is past due — the clock never enforces a loan. Returned loans
  remain in the record as history.
- **Command-word powers (generic):** `command_word_plan` describes the activation — family timing
  from the transcribed rules (rings: standard action, no provocation; armor, shields and weapons:
  standard action, provoking; wondrous items: the caller confirms action and provocation from the
  item's prose, since details vary item to item). `speak_command_word` commits it: position and rage
  restrictions (BARBARIAN.txt) validate first, the encounter action is spent, and the instance
  records an on/off toggle or a per-day use counter (`daily_limit` plus campaign `day_id`, mirroring
  rod usage) with an idempotent attempt receipt. The engine manages the transaction only; each
  power's world effect stays with typed consumers or the DM.
- **Use-activated items:** No activation transaction exists in canon — the power works while the
  item is used in its intended manner (rings work continually), so passives ride equipment
  projection. `use_activated_guard` refuses a pack-stored item so callers cannot grant a passive
  from storage.
- **Named arms and armor abilities:** All special abilities (animated through spell storing) are
  typed `combatProfile` payloads on the creation effects, priced as bonus equivalents, and
  composable through the ordinary craft/loot flows. Defending's turn-start transfer reads
  `defendingAcAllocation` from the instance state (bounded by the weapon's enhancement bonus, moving
  attack/damage enhancement to AC); arrow catching exposes `deflectionVsRangedAc` in `itemDefenses`
  and silences through its command-word toggle; activation powers (blinding, etherealness, glamered,
  reflecting, undead controlling, dancing, animated) activate through the generic command-word
  engine with their prose per-day limits as caller-confirmed `daily_limit` facts. Ki focus requires
  a monk creator; spell storing requires a 12th-level creator. The remaining world effects are
  visible payload shapes (`dance`, `storedSpell`, `kiFocus`, `returns`, brilliant energy's AC
  interaction) for typed consumers to pick up — not yet automated.

  - **Named specific arms and armor:** Every market row in
    `magicItemCreation.pricing.specificItemsById` carries a prose-anchored `composition`. Grant one
    with `register_magic_item(..., specific_id='flame-tongue')` or `register_specific_item(...)`:
    the composition validates through the loot preview, and the definition carries the row's listed
    market price (the canon sale basis — composed quotes that disagree are recorded as
    `named-item-price-divergence`, never reconciled), the `specificItemId`, and the
    `unwiredAbilityText` naming the powers no engine automates. Material pieces compose from the
    typed materials with caller-attested base facts; composed definitions honor an attested
    `masterwork` base fact. Four single-ammunition rows refuse until a single-instance base is
    wired; the javelin of lightning registers manual-only.

- **Cost-free grants:** `tools.magic_item_grants.register_magic_item` is the one no-purchase entry
  point for adding magical loot or owned items: composed selections route to validated loot
  registration, wands and staffs require explicit `charges`, doses and inscriptions require
  `caster_level`, everything else (rings, rods, wondrous items) grants with optional `item_state` at
  any location. Cursed loot keeps `grant_cursed_loot`; nothing touches a purse.

Persist all returned states together. Immediate item uses record attempt IDs and reject duplicate
completion. A successfully released spell uses the same effect catalogue as a cast from a spell
slot. The resolver returns no invented status effect for a table-confirmed result. `magic-item-use`
tooltips can show costs, checks, source and blockers from the corresponding preview.

### Advancing campaign time in chunks

Use `new_campaign_clock` and `advance_time(state, unit, amount)` outside initiative. Choose the
scale that fits play: rounds for short intervals, minutes for exploration, hours for tasks, and days
or weeks for travel or downtime. All use the same game-seconds timestamp that spells and item uses
already understand. `campaign_clock_view` derives the day number from this clock; a new day is not
proof of rest or recovery.

Queue an elapsed deadline with `queue_deadline` (for example, the completion from
`schedule_downtime_cast`). The clock stops at the first due timestamp and returns every deadline
tied there. The owning workflow resolves each task, then acknowledges it with `remove_deadline`, or
cancels it if interrupted. Resume with `advance_to` and the report's original `requestedGameSeconds`
so you don't accidentally advance the full chunk again. Deadline IDs are links, not a second ledger
for spells, charges, or actor state. Encounter initiative remains separate; an initiative expiry
cannot be put on the elapsed queue. Delayed magic-item activation is not connected to this queue
yet.

For data-only consumers, `/mechanics/timing` publishes the unit lengths, clock IDs, spell
completion-to-clock mapping, and chunk advancement policy. Use the `campaign-time-advance` tooltip
with the returned report. Accessory `itemUse.method` joins to
`/inventory/magicAccessoryTables/activationTimingByMethodId`; `itemUse.spellId` (or the selected
staff power's `spellId`) joins to the shared spell record, which owns its casting time and duration.
Read the method policy for action defaults, provocation, and exceptions; do not infer them from item
names or create an item-specific copy of spell timing. Live timestamps, actual checks, and deadline
acknowledgement remain campaign state.

#### Handing off between downtime and initiative

Use `open_campaign_encounter` to bind a fight to the campaign timestamp and `campaign_next_turn` to
advance both states. Turns in the same round share an elapsed timestamp. If the next turn would
reach or cross a queued deadline, `turnStarted=False` means initiative hasn't advanced and no casts
have completed. Resolve and acknowledge the reported deadlines, then retry the same transition. An
`endedRound` report identifies the round that was crossed by encounter ID and round number; the
caller still applies any round-end injury or other rule events. This report is not a substitute for
resolving effects at their proper initiative point.

`close_campaign_encounter` requires a confirmed end timestamp. A partial round isn't silently
rounded up or down, and pending casts must be completed or interrupted explicitly. A due deadline
can pause closure just as it pauses a turn transition. Persist the campaign and encounter
replacements together. The handoff contract is published at `/mechanics/timing/encounterHandoff`.

### Wondrous item definitions and effects

`inventory.wondrousItemTables` owns market rows and tier membership. Each row references an
inventory definition; `descriptionFamilyId` joins variants to a shared prose anchor without
embedding that description on every variant. The Talisman of the Sphere links to its supplied
description. Its pickup damage, check multipliers, and maintenance cadence are structured under
`sphereControlProfile`, but no damage or control effects apply automatically until the sphere
encounter workflow is available.

Supported passive items use the same equipment and stacking rules as other gear. The uploaded Cloak
of Charisma and Periapt of Wisdom prose expressly uses possession, so their benefits require
accessible carried custody, not a worn slot. Elvenkind cloaks require an equipped
`itemHoodRaised=True`; a numeric ioun stone needs an equipped `iounOrbitConfirmed=True` confirming
its active orbit within 3 feet. This flag does not simulate positioning.

Use `use_wondrous_dose` for the supported skill elixirs, with the appropriate action confirmed by
the table. Feed `active_wondrous_effects` into the usual sheet `active_effects` input. A manual or
tome records confirmed reading via `study_wondrous_book`; persist its completed inherent modifier on
the reader, not as a worn or carried effect. The returned inventory and permanent benefit must be
persisted together. This does not by itself recalculate historical skill points or apply campaign
rules for character advancement.

Bag of Holding capacity and weight are a structured reference profile, not executable yet: don't put
items into a bag of holding via ordinary container custody. Boots of Speed and winged boots are
timed spell-equivalent powers: `use_wondrous_timed_power` (in `tools/magic_item_use.py`) validates
that the boots are worn, spends the transcribed activation action (Boots of Speed: free; winged
boots: caller-confirmed, the prose states none), tracks the daily budget on the instance — a pooled
10 rounds per day, not necessarily consecutive, for Boots of Speed; three flights of up to 5 minutes
each for winged boots — and returns the active effect. Feed it to `active_wondrous_effects` so the
compared spell's full typed effect set (haste, fly without concentration) reaches the sheet until
expiry. Don't tick Boots of Speed as though it were an ordinary Haste cast. Striding and Springing
projects its speed bonus before any applicable armor or load speed reduction, using the specific
table or campaign fallback. The other spell-equivalent gear types as worn grants and recorded
profiles (manta ray cloak's polymorph exception with water adaptation, mantle/scarab spell
resistance, winterlands and necklace adaptations); circlet blasts and the scarab's absorption stay
caller-adjudicated via `blastProfile` and `scarabProfile`.

The standalone Ring of Meld into Stone (`magic:rings:meld-into-stone`) uses
`use_wondrous_timed_power` while worn in either ring slot. Its command word takes a standard action
and can be used at will. The adaptation uses CL 5, giving 50 minutes per activation. The DM checks
stone size and the 100 lb nonliving gear limit, and adjudicates exit, expulsion, damage and saves
using the shared `meld-into-stone` effect. Timer expiry alone does not apply damage.

### DM loot and concealed item identities

`tools.loot_visibility.grant_cursed_loot` adds a specific cursed catalogue item through ordinary
custody without charging funds. Pass an optional apparent name, such as `Wool cloak`; otherwise it
appears as `Unidentified item`. `set_loot_appearance` also works for noncursed loot. The true
definition and presentation state travel with the same inventory instance on transfer.

Use `player_inventory` for display rows, not `inventory_for`, the raw ledger, or the raw sheet
projection. The allowlisted rows omit the true catalogue ID, source, price, and mechanics for
concealed loot. This is a presentation boundary, not authentication: a future DM service must keep
authoritative state server-side and authorize grants, reads, and reveals. Revelation is currently
shared for an item instance, not separately tracked per observer.

`reveal_loot(..., confirmed=True)` records a DM-confirmed discovery. Equipping alone does not
universally reveal a curse: some descriptions require a later trigger. The supplied general
introduction gives Identify a 1% chance per caster level and Analyze Dweomer reveals the true
nature. This helper does not roll discovery or execute the curse; use the source until item-specific
triggers and identification are wired.

## Campaign ledger and the DM layer

`tools/campaign_ledger.py` owns the authoritative campaign state, separate from the player layer:
player helpers receive explicit views and never the ledger. The ledger composes the ordinary helpers
— item custody, concealment, the game clock — rather than duplicating them.

Where rule texts are ambiguous or contend, the **Rules Compendium is the most authoritative source**
(owner ruling 2026-12-18: "RC always takes precedence") — `core['books']` carries each book's
precedence rank (RC = 2, every other book = 1), and the RC's typed topic prose lives in
`core['rulesDigest']['entriesById']`. The DM's adjudication and house material outrank every book at
the table.

Calling code that would rather not import every family module dispatches through the operations
facade ([`tools/operations.py`](../tools/operations.py)): one registry naming each operation
family's plan and commit handlers. `plan_item_use` / `commit_item_use` thread the custody inventory
and the encounter (the commit demands an attempt id; the engine's idempotency ledger still refuses
replays); `perform_ledger_operation` runs the campaign operations (`purchase`, `sale`, `xp-award`,
`purse-adjustment`, `grant-item`, `identify-item`); `describe_operations()` derives every
operation's argument names from the handler signatures themselves. The facade adds no rules —
confirmations and caller facts pass through untouched, the engine's guards stay the single
authority, and its receipts pass through verbatim with the operation and attempt id added.

- `new_campaign_ledger(day_id=0)` starts a campaign: party roster, the item-custody ledger,
  identification records, XP awards, the rulings log, and one monotonic entry counter shared by
  every record kind.
- `save_campaign(ledger, open_encounters=())`
  ([`tools/campaign_save.py`](../tools/campaign_save.py)) snapshots the whole composed campaign into
  a schema-versioned envelope; a fight saved mid-round rides in the envelope's `openEncounters` slot
  (the live encounter dicts are caller-held between turns). `load_campaign` returns
  `(ledger, open_encounters)` and fails closed: a newer schema refuses outright, a missing or extra
  ledger key refuses against the keys `new_campaign_ledger` mints today, malformed records refuse,
  and older saves load only through a registered migration step per schema version.
  `save_campaign_json` / `load_campaign_json` are the file-format boundary. Saves are DM-side like
  the ledger itself — a player view refuses to save.
- `add_party_member` / `remove_party_member` manage the roster. Leaving drops everything directly
  carried or worn into generic tracked world custody (a moved container keeps its nested contents);
  `drop_location` is an optional descriptive location. Owned items in tracked storage stay owned —
  transfer them deliberately.
- `grant_item` grants any catalogue item through ordinary custody. Specific cursed items conceal by
  default (`Unidentified item` unless an `apparent_name` is supplied); non-cursed items conceal only
  when the DM names them. Canon: SPECIFIC CURSED ITEMS.txt's introduction — detect magic yields a
  misleading aura.
- `confirm_leave_behind` is the DM's confirmation of a player's leave-behind proposal (the player
  proposes through `item_custody.request_leave_behind`, which removes nothing; moving the item
  withdraws the request). The confirmed set leaves tracked play and the confirmation is recorded in
  the ledger's `leftBehind` entries. Contents that changed since the proposal refuse the
  confirmation (`Contents changed since the request`); the player re-proposes over the new contents,
  and a set that merely shrank confirms fine.
- `identify_item` adjudicates discovery per the corpus convention. Identify reveals a non-cursed
  item outright (no failure chance is stated for non-cursed items, so it is a DM confirmation, not a
  roll); a cursed item needs a rolled d% at or under the caster level — the 1%-per-caster-level
  chance, recorded failed or not. Analyze dweomer reveals unless the attended object saves: confirm
  with `save_failed=True` (failed, or unattended — unattended objects never save) or
  `save_failed=False` (the save succeeded, nothing learned).- The player layer runs through
  [`tools/player_layer.py`](../tools/player_layer.py): a party member **proposes**
  (`propose_player_action` — item activations through the facade's plan surface, or a purchase
  previewed against their own purse; no mutation, no ruling) and the DM **adjudicates**
  (`adjudicate_player_action` — approval commits through the existing machinery, refusal changes
  nothing; either way the reason lands in the ruling log). Proposable actions are the item-use
  families and purchases (`describe_player_actions` lists them); a proposal is always the player's
  own action — the actor is the proposer. The returned encounter threads back caller-held, as
  everywhere else. Character facts never cross the seam: the player view stays day, party, their own
- The DM's hand ([`tools/dm_hand.py`](../tools/dm_hand.py)) changes characters with the canon's own
  guards: `grant_trait` enforces the post-creation rules TRAITS.txt states (the cap of two, no
  repeats, the once-every-five-levels cadence measured from the last grant's character level, and
  the Special-line gates against the character's current facts); `grant_flaw` is the game master's
  specific allowance FLAWS.txt demands, with the gates re-run and **the bonus-feat entitlement
  accruing per flaw** (`character_bonus_feats` totals it for the feat budget). `set_alignment`
  routes through the alignment machinery (falls, atonement locks, cleric domain conflicts) and
  `atone` confirms the restoration once the live alignment supports the class. Every function
  returns (updated_character, ruling) with a mandatory reason, ready for `record_ruling`.
- Actors exit through [`tools/encounter_exits.py`](../tools/encounter_exits.py):
  `remove_encounter_actor(core, encounter, inventory, actor_id, *, outcome, reason, location_id)`
  ends one combatant's part in the fight — `flees`, `submits`, `dies`, `unconscious` — with the
  reason recorded on the encounter's exit log. The initiative order shrinks (the clock skips the
  slot, pending-cast bookkeeping clears) and the membership gate re-evaluates by itself: the exited
  actor is `actor-not-in-the-encounter`, gear on the ground has no carrier, and gear still on an
  unconscious body carries `carrier-not-in-the-encounter` until the looter transfers it. The owner's
  gear ruling is enforced exactly: submitting, fleeing, and dying actors' carried gear **drops at
  their location** — looting afterwards is ordinary custody. The receipt's `ruling` block feeds
  `record_ruling`. A shrunken encounter still reaches its end-state and closes.

- The TotM scene kit ([`tools/scene_kit.py`](../tools/scene_kit.py)) composes \*\*one receipt for
  the
- The interaction sweep (the owner's 2026-12-08 "sweep away") propagates the mediation envelope to
  the areas its audit found: first, in-encounter Handle Animal —
  [`tools/animal_training.py`](../tools/animal_training.py)
  `command_animal(rules, state, *, trick_id, handler_ranks, check_total=None, wounded=False, animal_companion_of=None, capable=None)`
  composes the canon's handle-or-push tasks (known trick = handle, DC 10, a move action; unknown but
  capable = push, DC 25, a full-round action — the kind follows from what the animal knows), the
  wounded +2 is the caller's confirmation, a push awaits the DM's capability confirmation
  (`needs-review` until `capable=True`), a druid's or ranger's companion handles free and pushes as
  a move action, and on a success the receipt names `performsOnNextAction` for the caller to thread
  to the animal's own initiative slot. The receipt's `ruling` block feeds `record_ruling`.

- The conversation envelope (sweep area 2 — [`tools/conversations.py`](../tools/conversations.py)):
  `propose_conversation` composes one exchange's scene — the attitude-shift matrix cell when the
  speaker names a desired attitude, the reputation modifiers when recognition is named; the sections
  are independent, nothing rolls, nothing commits. `adjudicate_conversation` is the DM's door: the
  caller's rolled check through `improve_attitude` (the matrix DC, one step up on success, failure
  leaves the attitude as it is — the canon states no worsening rule and the machine invents none; a
  rushed check carries the baked –10 with the caller supplying the penalized result), the DM's
  mandatory reason recorded in the ruling log with the before/after attitudes, and the caller's
  `npc_attitudes` mapping updated in place on success. The receipt carries the behavior text of the
  resulting attitude.

- The downtime envelope (sweep area 3 — [`tools/downtime.py`](../tools/downtime.py)):
  `propose_downtime` surfaces the existing plan surfaces without committing — `craft-item`'s
  composition verdict and price quote (the same surface an approval consumes), `train-animal`'s
  program DC and hours or the training machine's blocked/needs-review verdict, `learn-language`'s
  slug validation against the Common Languages table (Druidic is secret and refuses) with the
  canon's purchase rule stated. `adjudicate_downtime` is the DM's door: approval runs what commits
  (a crafting job opens — supplies and XP spend at the start, the canon's one-job rule enforced —
  and the workdays are the caller's through `work_on_job`), authorizes a training program (the work
  stays the training machine's), records a language allowance (the caller spends the skill point —
  builds live caller-side); refusal changes nothing; **the reason records either way**
  (`downtime-request-approved` / `downtime-request-refused`).

  scene the DM describes\*_ — nothing rolls, nothing decides; every section reads the baked canon
  tables and names its source: `compose_scene(core, _, viewers, listeners,
  pairs)` returns illumination x darkvision per viewer (each viewer's own point, sources' distances measured from it), the composed Listen DC per sound (`listen_dc` — activity row + the table's +1 per 10 feet + at most one obstacle; Move Silently rows consume the creature's result with the re-derived modifiers), shared languages, and per pair the attitude-shift matrix cell (`attitude_shift`) and the reputation interaction (`reputation_interaction`
  — recognition is the gate at the baked standard DC 25; positive opinions bonus
  Bluff/Diplomacy/Gather Information/Perform, negative ones penalize Bluff/Intimidate, by the
  character's reputation bonus, only when the recognizer has placed them and meets the Int 5+
  minimum). Languages and reputation bonuses are caller facts — the languages and reputation modules
  derive them from the build.

  allowlisted inventory, and their own XP, because builds live caller-side.

- Intelligent items bind DM-side: roll the generation tables
  (`tools.intelligent_items.resolve_generation`), then
  `bind_intelligence(core, ledger, instance_id, receipt=..., scores_by_ability=..., enhancement_bonus=...)`
  assigns the rolled mental-ability scores onto Int/Wis/Cha (a permutation of the capabilities row,
  never a guess), computes the ego from the bound data plus the item's enhancement and
  special-ability bonuses, and records the ruling. Potions, scrolls, wands, oils, dosed items, and
  charged items refuse — only permanent items can be intelligent. In play, `wielder_penalty` reports
  the misaligned pickup levels, `resolve_personality_conflict` runs the Will save (DC = ego) and
  records who is dominant with the demanded concessions and harsher measures, and
  `release_personality_conflict` ends it (the day elapsed, or a critical situation).
  `bound_intelligence` returns the profile — scores, communication, senses, languages (Common plus
  one per point of Int bonus), powers, purpose, and the ego breakdown. Rivalry (items aware of each
  other within 60 feet) and the ego-20-or-higher superiority rule surface in the conflict receipt
  for caller adjudication.

- `purchase_for(core, ledger, actor_id, quantities_by_item_id)` buys catalogue units through the
  ordinary purchase flow, funded from the buyer's purse in the shared custody ledger; each unit
  lands in the buyer's carried custody as its own instance (quantities count catalogue units; a
  purchased pulled vehicle is held in world custody, like the standalone flow), and the transaction
  is recorded with the granted instance IDs. Insufficient funds refuse exactly like the standalone
  flow. `initial_generation` with `character_level` restricts to the starting-equipment shortlist.
- `sell_to(core, ledger, seller_id, merchant_id, instance_ids)` runs the standard merchant offer:
  the sale credits the seller's purse and moves the instances to the merchant in one state, recorded
  with each line's offer. Items with no sale basis (cursed loot included) refuse in the quote, per
  the custody rules.
- `tools.treasure.generate_treasure(level, rng=...)` returns a DM-only preview. Render the
  `treasure-preview` tooltip against that result, not a fresh roll. For each `goods.items` record,
  use `description` for the individual find and render `treasure-good` with that record for the DM.
  `baseValueGp` is the dice result; `averageGp` is the original bracket mean, not a quote. The final
  `valueGp` already includes the `multiplier`: for gems this combines `sizeMultiplier` and
  `qualityMultiplier`; for art it combines the concrete primary-material, embellishment,
  craftsmanship and condition factors. Category-based art records `materialCategoryId` and
  `materialCategory`, plus `materialCategoryRoll` and `materialRoll` (with `detailRoll` as an alias
  for the latter). A separately modeled decoration may record `decorativeMaterial` and its roll; do
  not use that field as the object's structural material. Art traits fixed by the design use a
  factor of 1 and consume no roll. `baseName` is the plain object, `name` includes its
  distinguishing traits and `description` narrates the visible evidence for the appraisal. Goods
  include `weightLb` and `weightBasis`: gem size uses an explicit equivalent diameter and
  mineral-density model; art uses an object-form volume profile and effective material density.
  These estimates are not canon facts; inspect the provenance and use an adjudicated value when
  precision matters. Unknown inputs remain `null` with a reason. The DM tooltip displays the name,
  prose, final price and estimated weight/basis, not the underlying appraisal rolls or multipliers.
  Use `valueCp` and `goods.totalValueCp` for exact amounts. These are appraisals, not merchant
  offers or confirmed awards. If `followUpRequired` is true, inspect `items.items` for flagged
  results and their reasons. For a grouped item or scroll spell, `itemChoices` lists the possible
  stock IDs, forms and spell IDs. No choice is a confirmed grant. An absent or null price is
  unknown, not zero. Read the tier from each item for mixed results above level 20. Confirm awards
  separately; do not pass raw rolls, catalogue IDs, or the DM tooltip to players.
- `adjust_purses(core, ledger, adjustments_cp, reason=...)` records confirmed treasure awards or
  expenses outside a purchase or sale: a mapping of party member to a nonzero whole-copper delta
  with the reason. The split is the DM's decision, recorded as made; negative deltas refuse when the
  purse cannot cover them.
- The ledger owns the campaign clock (game_time's elapsed-seconds state) as the single time
  authority, and the passage of time is the DM's grant, never automatic: `campaign_day(ledger)`
  derives the day from it, and every record stamps the day it happened.
- `grant_time(ledger, unit, amount, reason=...)` grants a window of downtime in rounds, minutes,
  hours, days, or weeks. DM fiat decides how much time has passed — never how long anything takes:
  rule-owned durations (a crafting job's quoted work days, an activation's completion time) are
  inviolable, and a grant covering less than an activity needs leaves it unfinished, not
  accelerated; an activity interrupted by events resolves through its own rules (abandonment, the
  activation interrupt), never through a shorter grant. A queued item activation stops the grant
  where the clock reaches it (`elapsedSeconds` can be less than granted): resolve the due
  activation, then grant the remainder. Every grant is recorded with its reason, granted versus
  actually elapsed, and which deadlines stopped it. Day boundaries are not rests or recoveries.
- `begin_delayed_activation` reserves a long scroll/oil/wand/staff activation on the ledger's clock
  (party member, ordinary plan checks); `complete_delayed_activation` resolves a due one — debiting
  the resource at the canon phase, applying typed spell effects or recording the confirmed table
  outcome — and `interrupt_delayed_activation` breaks it with the caller-confirmed consumption. Each
  step is recorded in the DM-side `activations` log.
- The clock is outside any player, ready for a multi-user deployment: `player_campaign_view` is an
  exact allowlist (day, party, own inventory rows, own XP) — the clock's state, the time-passage and
  encounter and activation logs, and every other DM-side record never cross, and the only time fact
  a player sees is the derived day (fictional calendar knowledge, not the mechanism). Every DM-side
  operation runs on the ledger and refuses a player view fail-closed
  (`The campaign clock is DM-side`) — the clock _and_ the rulings log. Progression happens only in
  the guarded safe circumstances: an encounter on the clock blocks grants and day moves (combat
  resolves in sync with the players), queued activation deadlines stop a grant rather than being
  skipped, and every grant carries its recorded reason.
- `set_campaign_day(ledger, day_id, reason=...)` moves the campaign to a given day by fiat, keeping
  the time of day; the day never moves backwards, it refuses while activations are queued so nothing
  silently lapses, and it refuses while an encounter is active. Recorded like any other grant of
  time.
- Combat resolves on the same timeline the players experience: `open_encounter` opens initiative on
  the campaign clock (settling due events first), `advance_encounter_turn` moves it turn by turn —
  each round boundary is six seconds of the same clock — and `close_encounter` returns to downtime
  at a DM-confirmed end time. The time-granting wrappers refuse while an encounter is open, so a
  fight can never be skipped, fast-forwarded, or taken out of sync. The encounter object is
  caller-held between turns (the engine's own convention); opened/closed encounters are logged
  DM-side.
- `award_xp` records per-member awards (positive whole numbers, party members only) and
  `campaign_xp_totals` sums them; applying advancement stays with the character-advancement flow —
  the ledger records, it does not advance levels.
- `record_ruling` appends to the adjudication log with the campaign day: the campaign's memory of DM
  rulings. The log lives DM-side with the clock: like every ledger operation it refuses a player
  view fail-closed.
- `player_campaign_view(core, ledger, actor_id)` is the whole player-side boundary: campaign day,
  the party list, the actor's own allowlisted inventory rows (via `player_inventory`, concealed
  identities hidden until revealed), and the actor's own XP total. Rulings, identification attempts,
  other members' awards, and concealed true identities never cross it. This is a presentation
  boundary, not authentication: a real deployment must keep the ledger server-side and authorize
  reads.
- The composition of all of the above is pinned end to end by `tools/test_session_scenario.py`: one
  recorded session — the morning grant, concealed loot identified and shared, the delayed augury,
  the ambush resolved on the clock with a bless inscription, the economy, granted forge days
  carrying a crafting job, the boots of speed's timed power, and the boundary holding at the end —
  using nothing but fixtures each slice test already pins.

## DM prep: campaign setup, named NPCs, custom definitions, and encounter prep

These layers are campaign state the DM authors — never canon — and every record stays DM-side of the
player boundary.

- **Campaign setup** (`campaign_setup.py`) is the session-zero profile: `new_campaign_setup` records
  the campaign name, the allowed canon sources, source books (`PHB`/`DMG`/`MM`/`HOUSE`/`ELH`/`SS`/
  `RC`/`UA`) and book tiers (`core`/`extension`/`variant` — the scope decision: PHB/DMG/MM are the
  core rules, ELH and Savage Species are core-preserving extensions, the Rules Compendium is "Core+"
  (the core rules' authoritative restatement), UA-derived material is variant), playable races and
  classes, rules variants (ids from `rulesets.optionsById` or `characterOptions.variantsById`), the
  pantheon (campaign deities and their alignments), and the starting location and environment. The
  allowlists compose — a source must pass every limit that is set — and `check_allowed` /
  `assert_allowed` validate character or table choices against them, fail-closed: an unknown race,
  class, variant, source, or alignment is a violation, never a silent pass. House material (book
  `HOUSE`, tier `core` — the owner's own extensions and tweaks of core rules) runs at any core-tier
  table and is excluded only by exact book lists. An allowlist of `None` allows the full core; an
  empty allowlist allows nothing. `campaign_ledger.set_campaign_setup(core, ledger, setup)`
  validates and stores it.
- **Named NPCs** (`campaign_ledger.add_named_npc` / `update_named_npc`) are the DM's roster of
  campaign characters: name, optional canon race/class levels, CR as the DM states it (a number or a
  printed label such as `'1/2'`), alignment, role, attitude, location, status, and notes. Race,
  class, and alignment references validate against the core; invented names are the DM's own.
- **Custom definitions** (`custom_definitions.py`) hold DM-authored content outside the shared
  catalogue. `define_custom_item` records an item's name, description, and text properties (its
  numeric effects reach a sheet only as DM-confirmed adjustments — the standing policy) and resolves
  through `composed_items.effective_item_core` like any catalogue item, so custody, equip, and grant
  flows accept it. `define_custom_spell` records a spell definition (school, level, and the ordinary
  text fields) for table adjudication. `record_custom_effect` records a DM-confirmed effect: the
  adjudicated text, its targets and duration, and the confirmed numeric adjustments per actor
  ({`statId`, `amount`, `stacking`}); recording them is the DM confirming the numbers, so the caller
  may apply them through the ordinary effect machinery. Keys are `custom:` ids that cannot shadow
  canon.
- **Encounter prep** (`encounter_prep.py`) composes printed-table plans before play.
  `prep_encounter(core, partyLevel=..., roster=[{monsterId, count}])` resolves the roster against
  `companions.monstersById`, computes the printed encounter levels (uniform groups through Table 3-1
  cells, a lone mixed pair through the printed Mixed Pair rule), the Table 3-2 difficulty per EL,
  and the printed six-step XP preview — and flags `adHoc` with a reason for every roster the printed
  tables do not support (groups of thirteen or more, pairs more than two CRs apart, groups beyond
  the pair rule). `record_encounter_prep(ledger, plan, reason=...)` stores the plan DM-side. Prep is
  not a result: no roll happens until the DM runs the encounter.

## Game saves: the DM campaign file and the player files

Both halves of the game save to editable JSON — save, edit, load, play — with fail-closed
schema-versioned envelopes.

- **The DM campaign file** (`campaign_save.py`) snapshots the composed ledger — party roster,
  custody, clock, XP and purchase records, encounters, rulings, and all the DM-prep records (setup,
  named NPCs, custom definitions, encounter preps). `save_campaign_file(ledger, path)` /
  `load_campaign_file(path)` are the file boundary; `save_campaign_json` writes indented, key-stable
  JSON so hand edits load back. The schema is versioned and migrations are registered steps
  (`CAMPAIGN_MIGRATIONS`); caller steps compose over them and any unregistered version refuses.
  Mid-fight saves ride along in the envelope's `openEncounters` slot.
- **The player files** (`player_save.py`) are the portable player half, recording inputs not cached
  totals (the save-format note above): a build (race, ability scores, ordered level choices, enabled
  rule variants, languages), the actors (the character plus linked animal companion, familiar,
  mount, and beast of burden, each with role, master link, and mutable state), and the inventory
  custody slice (items, carriers, containers, equipment assignments, purses, mount links; vehicles
  are items whose pullers ride in `vehicleAssignments`). `player_record` validates fail-closed
  against the core (unknown races, variants, or roles refuse; entourage actors must name their
  master; exactly one character lead per player); `save_players_json` / `load_players_json`
  round-trip the editable envelope; `apply_players_to_ledger(core, ledger, players)` imports
  authored players into a campaign (party roster and custody merge; nothing existing is
  overwritten).

## Content provenance and the content log

Because the DM can disinclude content (the campaign setup's source allowlists say which canon is in
play), the campaign logs where content has come from as it enters play (`content_provenance.py`).
Typed catalogue records carry their provenance (`source` with a file and line, `sources`, or a bare
`file`); `content_provenance(core, kind, id)` resolves any item, feat, spell, monster, race, or
class to `{kind, id, name, origin, sources}` — campaign-authored definitions resolve with
`origin: 'campaign'`, the DM's own.

The DM-side `ledger['contentLog']` records one entry per event. The ordinary entry points log
themselves: `grant_item` (how `'grant'`), `apply_players_to_ledger` (how `'player-import'`, the
imported races and classes), `record_encounter_prep` (how `'encounter-prep'`, each monster with its
source line — the prep roster carries provenance resolved at prep time), and `define_custom_spell`
(how `'definition'`, origin campaign). `record_content` logs anything else the caller brings.
`campaign_setup.check_content_allowed(core, setup, content=...)` cross-checks subjects against the
source allowlist: campaign-authored content always passes, canon content from a disallowed source —
or with no resolvable provenance at all — is a violation. `logged_subjects(ledger)` is the audit
read: what is in this campaign, and where did it come from.

## Player-to-player interaction

Sheets interact directly through typed receipts (`player_interactions.py`); the DM-screen policy
holds — these rolls are the players' own, so they may resolve directly, but a receipt is a confirmed
record the DM can veto or fudge before anything is applied.

- **Aid another** (`aid_another`, SPECIAL ATTACKS.txt): the helper's attack roll against AC 10; on
  success the ally gains a +2 bonus on the ally's next attack roll against that opponent or a +2
  bonus to AC against that opponent's next attack (the helper's choice), until the beginning of the
  helper's next turn; similar bonuses stack (`stacked_aid_bonus`). Skill assists (`aid_skill_check`)
  record the printed action with the DM-set bonus — the corpus states no number for that use.
- **Spell buffs on allies** (`cast_on_ally`): the casting resolves on the _recipient's_ actor state,
  the ordinary `apply_cast` path — the typed effect lands on the ally's sheet.
- **Item swaps** (`swap_items`): two `transfer_item` moves in one custody transition — carrier and
  owner change, the stack is never duplicated, and a refused swap changes nothing.

## Cleric domains

`DOMAINS.txt` states an alignment prerequisite line for the seventeen gated domains; every other
domain block is silent, and silence means no requirement. At build time `tools.organize_core` parses
those lines and stamps an `alignmentRequirement` on all 39 domain records — axes only (`orderAxis`
law/neutral/chaos, `moralAxis` good/neutral/evil) plus the anchoring `source` line — so one
evaluator covers every domain and a neutral-on-both-axes record is open to all nine standard
alignments. `tools.audit_core` compares the typed records against the canon lines on every run
(`domainAlignmentRequirementDrift`); any edit to a `Prerequisite:` line that is not re-stamped fails
the audit.

The evaluator (`tools.domain_selection.check_domain_selection`) applies the repo's improved-familiar
rule per axis: an axis passes when the values match or either side is neutral. A cleric picks two
distinct domains with their first cleric level:

```python
actor = record_level_choices(core, actor, 'human', class_id='cleric', xp_award=0,
                             choices=dict(hitDieRoll=8, abilityIncreases={},
                                          skillRanks={'concentration': 4}, featChoices=[...],
                                          domains=['good', 'healing']),
                             current_alignment=dict(alignmentId='NG', deityKnown=True))
```

The pick is validated against the level's alignment fact, recorded in the level grants (`domains`),
on the character (`domains`, `domainsByLevel`), and rejected when it names unknown or duplicate
domains, skips the alignment fact, or violates any prerequisite (the error names each failing
domain). Domains are only recorded with the first cleric level — any other class level with a
`domains` key is refused.

Level loss keeps the same ledger. A suppressed cleric level carries its picks in the loss record;
the active projection and `recorded_domains(character)` exclude them, and
`materialize_active_levels` revalidates every surviving pick against the alignment facts replayed
for its own level, raising rather than silently substituting a rebuild. A permanent loss discards
the picks with the level. `domain_spell_levels(core, domain_ids)` maps the recorded picks to their
domain spell levels for the `pool='domain'` casting path, which still checks `spell['domains']`
membership at cast time.

A cleric always has a deity, but the deity's name and domain list are DM fiat — the pantheon belongs
to the campaign and the engine never stores or checks either. The cleric's own choices derive what a
fitting deity must satisfy: alignment within one step of the cleric's, domain list including the two
recorded domains. `cleric_deity_prompt` turns those choices into the DM's feedback prompt:

```python
from tools.domain_selection import cleric_deity_prompt
cleric_deity_prompt(core, cleric)
# dict(ruleId='cleric-deity', status='dm-fiat', ..., deity=dict(
#     alignmentCandidates=[{'id': 'LG', ...}, {'id': 'NG', ...},
#                          {'id': 'CG', ...}, {'id': 'N', ...}],
#     requiredDomainIds=['good', 'healing'], ...),
#     prompt='Name this cleric's deity (DM fiat): ...')
```

It is pure dialogue — nothing mutates until the DM decides, and the decision is confirmed by the
`deityKnown` fact, or by `deityAlignmentId` when checking against a specific named deity (see
`CANON-AUDIT.md`).

### Changing alignment mid-game

`tools.alignment_change.change_character_alignment` commits a new live alignment and applies every
repercussion automatically:

```python
out = change_character_alignment(core, character, 'CE', at_seconds=now,
                                 deity_known=True)
character = out['character']          # alignment, fallenClassIds, history updated
out['change']['classes']             # per-class advancement/feature policies
```

A fallen class (paladin, druid, or a cleric who violated conduct or whose domains now conflict)
lands in `character['fallenClassIds']` and loses spellcasting, turning, sheet numbers, mount
service, and companion progression until atonement. `commit_atonement(core, character, class_id)`
clears one lock when the live alignment can support the class — a cleric must also rededicate: his
recorded domains must satisfy their prerequisites again. Suppressed prestige ethos classes
(assassin, blackguard, dwarven defender) restore automatically once the alignment fits, and a lawful
barbarian's rage returns the same way.

Future level-ups validate against the live alignment even when the caller passes no explicit facts,
and `live_alignment_facts(character)` supplies `alignment_id`/`fallen_class_ids` for `plan_cast`,
`derive_sheet` inputs, and the rage/companion helpers. `alignment_status_report` returns the
per-class policy summary for display.

Alignment-based sheet effects follow automatically: a wielded holy/unholy/axiomatic/anarchic weapon
imposes its negative level only while the wielder's alignment is opposed, so a convert to the
weapon's alignment sheds it on the next sheet derivation (and a stunned opposed weapon still drops).
Effects that depend on the _other_ side's alignment — protection-from-evil's deflection and
resistance bonuses (require an evil source), aligned burst damage, holy weapons' bonus damage — are
combat-context properties and are not changed by the character's own conversion. The house rules
behind all of this are recorded in RULES.txt under "Campaign House Rules: Alignment".

### Skill identifiers and projections

Record distinct specialties as `knowledge:nature`, `perform:dance`, `craft:weaponsmithing`,
`profession:sailor`, or `speak-language:elven`. Knowledge and Perform use the printed specialty
lists; Craft, Profession and languages accept lower-case hyphenated slugs. Purchased languages cost
a full language at a time and appear in `purchasedLanguages`, not `skillTotals`. Druidic is not
purchasable. For an Expert, record up to ten distinct `expertClassSkillIds` with the first Expert
level.

Pass recorded cleric `domains` to `derive_sheet`; `derive_level_loss_sheet` supplies the surviving
selections and fallen-class state automatically. Source-anchored `skillRules` on each relevant
domain describe class skills, Community's competence bonus, and the Wealth, Planning and Undeath
bonus feats. `record_level_choices` adds those granted feats to the owned ledger before checking
same-level choices, without spending a feat slot, and records them with the first cleric level for
loss/restoration. Domain grants are inactive while the cleric is fallen or the granting level is
suppressed. Older characters with domain selections but no bonus-feat ledger entries receive
equivalent derived grants; persist those entries separately if another consumer reads `featChoices`
directly. Prerequisite audit flags stranded ordinary feats; it does not automatically disable their
effects. A domain bonus feat is not subject to its normal selection prerequisites.

When `skill_ranks` is supplied, `skillTotals` includes ordinary untrained skills, and available
trained skills. Half-ranks count as zero for checks and do not qualify as trained. Untrained
Knowledge is limited to DC 10, exposed through `skillCheckLimitsBySkillId`; clients must enforce
that limit. Conditional synergies appear in `situationalBonuses`, not in unconditional totals.
Movement-derived Jump and natural climb/swim speed bonuses and nonproficiency penalties are
included; skills and conditions needing check-specific context remain caller adjudications.

Familiar links grant master benefits only after acquisition is validated. Set
`masterContext={'withinOneMile': True}` on the link to confirm the source's one-mile range; a
missing distance leaves the benefit conditional in `situationalBonuses`/`familiarMasterBenefits`,
not included in totals. Set `withinArmReach: True` to grant Alertness (it also implies one-mile
range); false means it is not granted, and an unknown proximity remains conditional. For a hawk or
owl set `illumination` to `bright`, `shadows`, or `other`; otherwise its Spot benefit stays
conditional. Existing Alertness does not stack with the familiar grant. One active familiar is
allowed; inactive links after level loss grant nothing. Use the explicit
`hawk-familiar`/`owl-familiar` acquisition option for those species, not their animal-companion
option. The toad's +3 HP is reported in `familiarMaxHpBonus`; `derive_level_loss_sheet` adds it to
max HP. For direct `derive_sheet` calls, the caller must add it to the master's own HP display.
Familiar HP is projected from the resulting effective master maximum, including negative levels, and
excluding temporary HP. Unknown distance means the displayed HP excludes the possible toad grant.

For familiar skills, supply complete confirmed `familiarSkillRanks` on the link and the master's
complete `skill_ranks`; omitted skills in either supplied mapping mean zero ranks.
`skillRankProjection` compares the two allocations and uses the familiar's own ability. To obtain a
`skillTotals` entry, additionally provide a confirmed integer in `familiarSkillMiscBonuses` for that
skill, encompassing all non-rank/non-ability modifiers (racial, size, feats, etc.) that apply to the
check. Missing modifiers yield unknown totals, not assumed zero. Creature stat blocks print totals,
not complete allocations: **never infer ranks or source bonus overlap from those totals**. Some
skills may be beyond a familiar's abilities; review the capability and conditional modifiers per
check. Spell/condition overlays on creature skill totals are not automated.

Six legacy conditional synergies absent from the checked-in source were removed from the typed
synergy list and the matching skill-reference sentences; the remaining 29 typed excerpts are
source-checked. See `CANON-AUDIT.md` for the six IDs. Other legacy skill-reference prose and tables
have not been completely reconciled with `SKILLS.txt`; consult the source before relying on those
details.

### Importing additional monsters: avoid double application

Treat printed stat blocks as **final totals**, not unmodified inputs: size is already reflected in
AC, attack, grapple and Hide; the listed attack damage and skill checks can already include feats,
racial bonuses, speed bonuses and other special traits. Preserve source text and typed breakdowns
where available; never infer skill ranks or bonus types from a total. Record whether natural attack
damage already includes Improved Natural Attack and the feat's chosen attack. A feat list without a
choice (or a missing feat list) is unknown, not proof that the feat is absent. Follow the
confirmation interfaces above rather than applying a second die increase. For imported race traits,
tag only source-verified size adjustments, not every bonus in a trait or record.

`project_creature` starts with printed totals and applies explicit advancement deltas.
**Non-stacking typed active effects are not added to opaque totals** until their existing bonus and
penalty of that type are confirmed for each affected statistic. Set `sourceBonusesByStat` on the
link, for example:

```python
link = {
    'instanceId': 'wolf', 'definitionId': 'wolf',
    'sourceBonusesByStat': {
        'ability:str': {'enhancement': {'bonus': 0, 'penalty': 0}},
        'ac': {'deflection': {'bonus': 2, 'penalty': 0}},
        'natural-armor': {'enhancement': {'bonus': 0, 'penalty': 0}},
    },
}
```

These are the _already-included_ highest positive bonus and worst penalty for that type in the
current pre-overlay projection, not additional bonuses to add. Both integers are required;
explicitly confirming zero differs from omitting an unknown value. For a generic save effect, supply
separate `save:fort`, `save:ref`, and `save:will` entries; attack effects require independently
confirmed `attack` and `grapple` baselines when both are affected. The resolver computes the change
between the confirmed source and the combined source/effects, so +2 deflection already printed and a
+3 effect add only +1. Dodge bonuses stack, and circumstance effects from separate sources stack but
effects with the same `sourceId` do not; untyped effects use their own stacking rule.
Caller-confirmed source identities must also account for effects already included in a printed
baseline. Missing or unresolvable information appears in `pendingCreatureEffects` and is excluded
from numeric totals. `natural-armor` enhancement (such as Barkskin) applies only to normal and
flat-footed AC and stacks with the base natural armor, after its existing enhancement is confirmed.
Other unsupported operations remain flagged for adjudication. Rebuild from the original creature
projection when effects change: `apply_active_conditions` rejects a second nonempty overlay. Its
marker is `creatureEffectOverlayApplied`.

Ability changes update initiative, saves, grapple and confirmed attack ability adjustments;
uncertain attack choices and damage changes are flagged. Condition flags alter printed movement
modes, including half-speed and immobility, and effective ability scores where modeled. Loss of
Dexterity to AC, conditional effects requiring combat context, HP changes, and many special
abilities still need table adjudication. Creature skill totals do not automatically incorporate
active overlays.

For animal companions or ordinary creatures, optional `sourceSkillChecksById` records **confirmed**
source totals and separately confirmed source ranks, e.g. `{'listen': {'total': 3, 'ranks': 0.5}}`.
The `skillAdvancement.bySkillId` projection adds the recorded bonus-HD rank delta and the
source-to-advanced key-ability delta; fractional ranks are floored only when calculating check
modifiers. Bonus-HD purchases whose original check/ranks were not confirmed appear in
`pendingSkillIds`, not as invented totals. New feats, synergies, equipment, active overlays and
conditional bonuses still require separate review. Familiar skills use the separate familiar rank
interface described above. Never reverse-engineer a complete allocation or bonus type from a printed
total. When importing, check the full range of sizes, any size change, printed AC, grapple, Hide,
attack and damage; also verify natural armor, speed-dependent racial skills, ability adjustments,
feat choices, and carrying capacity. Extend `tools/test_creature_duplication.py` with source-backed
examples, including conditional bonuses and missing data. Existing tests compare all currently
parseable ordinary, companion and familiar stat blocks; they cannot establish that every printed
total or future import is correct.

## The bestiary

- The owner-supplied bestiary sources (`MONSTER MANUAL A.txt`, `MONSTER MANUAL B.txt`,
  `MONSTER MANUAL CD.txt`, `MONSTER MANUAL DRAGONS.txt`, `MONSTER MANUAL DEF.txt`,
  `MONSTER MANUAL G.txt`, `MONSTER MANUAL HI.txt`, `MONSTER MANUAL JKL.txt`,
  `MONSTER MANUAL MN.txt`, `MONSTER MANUAL OPQR.txt`, `MONSTER MANUAL S.txt`,
  `MONSTER MANUAL TUVWXYZ.txt`) are parsed by the bake into `companions.monstersById` (one
  structured record per creature — 479 across the twelve volumes) and
  `companions.monsterFamiliesById` (the prose-only sections that have no creature record: the trait
  families Angel, Archon, Demon, Devil, Eladrin, and Elemental, and the society/template sections
  such as Beholder Society, Creating a Fiendish Creature, and DRAGON, TRUE). By owner direction the
  bestiary is **not held to canon-verbatim**: typos and poor formatting in the transcription are
  corrected at intake (run-together words, word-break artifacts, missing commas and periods,
  flattened superscript-B bonus-feat markers), and future volumes are corrected the same way.
  Mechanical content — figures, lists, wording — is never rewritten beyond such corrections.
- The transcriber's convention is the **inline prose block** (the size/type descriptor runs into
  `Hit Dice:`; the twenty stat fields follow as sentences) and **multi-column variant tables** (the
  Animated Object sizes, the Arrowhawk ages, the Barghest and Basilisk pairs — one record per
  column). Field parsing reuses `statblock_fields`; the record carries the field texts alongside the
  typed figures (challengeRating as a number — the Tiny animated object's 0.5; ability scores with
  `None` for the dash scores; saves with their poison notes; the negative touch and grapple figures
  the tables print with en dashes). Fields the corrected transcription still defeats for typing (the
  doubled Space/Reach notes) stay text-only, flagged in the record's `anomalies`. The round-by-round
  tactics sections record as `tacticsText` on their creatures. The dragon volume's **age-category
  rows** invert the variant table: each variety section carries a one-line shared header (the
  `Dragon (Water) Environment: ...` fields) above the two by-age tables, and every table ROW becomes
  a record (`black-dragon-wyrmling` ... `black-dragon-great-wyrm`, twelve per variety) with the
  figures typed — HP, saves, attack/grapple, the AC breakdown, the breath weapon's damage and DC,
  frightful presence DC, the age's caster level and SR, defenses read out of the Special Abilities
  cell, and the per-age Challenge Rating and Level Adjustment maps cut from the header. The
  spell-like lists print age-gated entries (`darkness (juvenile or older; radius ...)`) and type
  with the gate kept verbatim as `ageGate`; the cleric-spell footnote types as `clericSpellDomains`.
  The fifth volume's classed-warrior tables (Dwarf/Duergar, Elf/Drow) and the six-element tables
  type one record per column like the earlier variant tables; a section whose heading names its
  creature attaches to it (FORMIAN WORKER, SHRIEKER), so the formian castes' spell-like abilities,
  the queen's sorcerer list, and the fungi's combat prose type on the creatures themselves. The
  eladrin's two AC forms type as `armorClass` plus `armorClassAlternate` (the ghaele's globe form);
  a `Ref —` save types `None`; a `1 (see text)` Challenge Rating types 1 with the parenthetical
  verbatim on `challengeRatingText`. The sixth volume's variant ratings type the number with the
  parenthetical on `challengeRatingNote` / `levelAdjustmentNote` (the djinni's `5 (noble 8)`, the
  stone giant's `+4 (elder +6)`; fractional ratings such as the goblin's 1/3 type as numbers); a
  classed creature's `plus` hit dice keep their per-class `pools` (the frost giant jarl's d8 and d10
  pools, `sides` `None`); an AC printed without touch/flat-footed derives them, flagged
  `touchFlatFootedDerived`; and the golems' Construction lines type as `construction` (caster level,
  requirements, price, and gp/XP cost). The GIANTS' BAGS d% table types on its family as
  `percentileTable`. The seventh volume's summed pools (the harpy archer's `7d8 + 7d10 + 28`) keep
  `pools` with `bonus` `None` and the shared bonus on the total; the hydras' per-kind ratings
  (`4 (normal); 6 (pyro- or cryo-)`) type the first as `challengeRating`, the variant on
  `challengeRatingNote`, and both on `challengeRatingVariants`; a `1/week` cadence types on the
  spell-like body's `perWeek` list (present only when printed); and the homunculus's construction
  line without caster level or price types those `None` with `neverSold` true. The eighth volume's
  shield pairs (the kuo-toa's
  `16 (+6 natural) or 18 (+6 natural, +2 heavy wooden shield), touch 10, flat-footed 16 or 18`) type
  the unshielded form as `armorClass` and the shielded one as `armorClassAlternate`; the lycanthrope
  tables' `(same as human form)` cells carry the first column's value with the labels listed on
  `sameAsFirstColumn`; the werewolf lord's classed column titles become `statBlockTitle` under the
  heading's name (`Werewolf Lord, Hybrid Form`); a title row directly under the heading (the golden
  protector's `Celestial Half-Gold Dragon Lammasu`) is a `statBlockTitle` too; and an ability
  paragraph without a kind marker opens its own ability when the stat block names it (the kuo-toa's
  `Pincer Staff:`, the lizardfolk's `Hold Breath:`, and the earlier volumes' `Immunities:`), with
  `Ex or Su` kept as a two-marker kind. The ninth volume's mephits print their spell-like abilities
  as prose cadences
  (`Once per hour ... blur spell (caster level 3rd). Once per day it can use gust of wind (DC 14, caster level 6th).`):
  a `1/hour` cadence types on `perHour` (present only when printed), entries keep a per-entry
  `casterLevel` and casting `note`, and a run naming no spell (the salt mephit's moisture draw)
  stays on `untypedUses` with its cadence, DC, and caster level; the minotaur's
  `flat-footed — (see text)` types `flatFootedAc` as `None` with the printed cell on
  `flatFootedText`; and the nightmare table's `Nightmare, Cauchemar` column takes the CAUCHEMAR
  section by the name after its comma. The tenth volume's ogre table attaches OGRE BARBARIAN to its
  `Ogre, 4th-Level Barbarian` column by base name and class; the pegasus's
  `detect good and detect evil within a 60-foot radius` types as two at-will entries sharing the
  area as their `note`; and the race bullets read the ogre mage's bracketed
  `8 x (2 + Int modifier [minimum 1])` and flat `spell resistance 19` (`spellResistance` `'19'`) as
  well as the capitalized and full-stop `spell resistance equal to N + class levels` forms (the
  rakshasa, the mind flayer). The eleventh volume's CREATING A SKELETON carries its sample tables
  under the template heading itself: the rules ahead of the first table become the
  `creating-a-skeleton` family and each sample record links it on `templateFamilyId`; the satyr's
  `2 (without pipes) or 4 (with pipes)` types on `challengeRatingVariants`; the stirge's
  `+1/–11 (+1 when attached)` keeps the note on `grappleNote`; the shield guardian's AMULET section
  rides the record as `amuletText`; and the race bullets read the satyr's two-word `Head butt (1d6)`
  (natural-weapon type `head-butt`) and the pixie's bonus-only `Skills:` and `Racial Feats:`
  bullets. A mindless entry (Int —) that prints no Skills/Feats lines records the omission as
  `None`; where the intake supplies the volumes' `Skills: — Feats: —` (the shield guardian, the
  spider swarm, the skeleton tables) the lists are empty. The twelfth volume adds the ranger to the
  spells-known classes; reads a cleric's `aid* (2)` as the domain-starred `aid (2)*`; gates the
  titan's
  `A titan of good or neutral alignment can use the following additional spell-like abilities` rows
  with `alignmentCondition`; types the unicorn's counted prose
  (`three times per day and ... once per day (caster level 5th)`) as per-day rows; attaches a
  `Sample X` section to the classed column named `X, ...` and the CREATING A ZOMBIE samples to their
  template; types the abilities of a section heading that names its own creature (the dread wraith,
  and the earlier abyssal greater basilisk and Nessian warhound); and reads the yuan-ti pureblood's
  `receives Alertness and Blind-Fight as bonus feats` race bullet on `bonusFeats`. Tolerances for
  transcription damage (a label run into the previous word, an AC missing the comma before `touch`,
  a type row missing its tab) remain as safety nets for future volumes; everything still fails
  closed.
- **Spells blocks type from any of the transcribed forms**: the couatl's inline list, the drider's
  `Typical Sorcerer Spells Known (..., base save DC ...): 0—...`, and the ghaele's/queen's per-level
  paragraphs (`0 - cure minor wounds, ...`), including the blackguard's and the half-celestial
  paladin's `Typical ... Spells Prepared` lists and the sample lich's `Wizard Spells Prepared`. A
  trailing star types as `domainSpell` (the footnote stays in combatText) — except where the
  footnote says otherwise: the sample lich's star marks its Spell Focus (evocation) DC, so its
  entries type `starred` with the note on `starNoteText`; named spells resolve from the plain form
  the monster lists print (`black tentacles` → the catalog's Evard's Black Tentacles); a spell the
  catalog does not carry (the planetar's domain spell `circle of doom`) keeps its name verbatim with
  no `spellId`.
- **Combat prose rides the records**: every entry's COMBAT section is carried as prose
  (`combatText`, with `descriptionText` and paragraph structure preserved), and a prose section
  whose slug matches a creature record attaches to it directly (`sectionDescriptionText` /
  `sectionCombatText`) — the beholder's shared entry, the greater barghest's and abyssal greater
  basilisk's own prose.
- **The '[monster]S AS CHARACTERS' sections join the player-facing race catalog**:
  `progression.races` grows azer (LA +4) and centaur (LA +2) in the corpus's race-record shape —
  traits with typed mechanics (ability adjustments, racial Hit Dice, racial skill points and class
  skills, natural armor, languages, favored class, level adjustment), full `own`/`effective` blocks,
  and descriptions from the creature entries' lore paragraphs. A race the canon already carries (the
  bugbear, the goblin) stays as-is; bestiary-derived options are rebuilt fresh each bake. The sixth
  volume adds gargoyle, janni, hill giant, stone giant, githyanki, githzerai, gnoll, and grimlock,
  and the bullets also type fly speeds, low-light vision, bonus feats, weapon and armor
  proficiencies, energy resistance, class-level spell resistance (`N + class levels`), and the gith
  Psionics as `spellLikeAbilities` resolved by `spellId`. A race with no racial Hit Dice takes its
  creature type from the stat block; a missing LA bullet falls back to the stat block, flagged
  `levelAdjustmentFromStatBlock`. Subrace deltas (the svirfneblin in GNOME SUBRACES, HALFLING
  SUBRACES) stay prose; the seventh volume's halfling and hobgoblin defer to their RACES.txt
  records. The eighth volume adds kobold (LA +0) and lizardfolk (LA +1) from their bare
  `X CHARACTERS` headings (accepted only for a creature with racial-trait bullets that RACES.txt
  does not define), with natural weapons typed from the `Natural Weapons` bullet and the
  `has a +N racial bonus on X checks` sentences typed into `skillBonuses` with any trailing
  condition as `qualifier` (this also types the gargoyle's and stone giant's sentences, which
  earlier bakes dropped); LYCANTHROPES AS CHARACTERS, a template's section with no creature record,
  stays a family. The ninth volume adds the mind flayer (LA +7), whose bullets print no size line —
  the stat block's size stands in, flagged `sizeFromStatBlock`; its MINOTAURS AS CHARACTERS section
  defers to the RACES.txt minotaur.
- **The combat wiring — the entries are functional miniature character sheets.** The records carry
  the companion-record contract's typed structures: attack rows (`meleeAttack`/`fullAttack` with
  count/name/bonus/damage, `attackAlternatives` and `fullAttackMultiweapon` explaining why a
  single-weapon row is absent), typed skills (name, subname, modifier, note, footnote star) and
  feats (with the bonus-feat flag), the ability-name lists, and the defenses typed out of the
  Special Qualities line (spell resistance, damage reduction, energy resistance, immunities,
  vulnerabilities). The combat prose's ability paragraphs type out as `specialAbilities`
  (`{name, kind, text}` — a paragraph without the header folds into the previous ability), the
  spell-like abilities parse into `{atWill, perDay, casterLevel}` entries with their save DCs, and
  every spell entry cross-references the baked spell catalog by `spellId` (the inverted-form names
  like 'greater dispel magic' resolve too; a name that is not a core spell keeps `None`).
- **The bestiary audit (2026-12-10)** — no duplicate records; each record carries only its own
  figures; missing values filled from the source; role columns added:
  - Every table column's `statBlockText` is its own column (header cells plus its `Label:\tvalue`
    rows), and every dragon age's is the variety header plus that age's two table rows.
  - The true dragons add `ageCategory`/`ageCategoryIndex` and `specialAbilitiesCumulativeText`,
    because each age gains "the abilities indicated for its age plus all previous ones". Defenses
    are typed from the cumulative text, so the highest DR wins.
  - The DRAGON, TRUE size table fills `spaceReach` (flagged `derived: 'dragon-size-table'`) and
    `dragonAttacks`. These rows list name, count, dice and Strength-derived damage bonus, with an
    attack bonus for the bite (primary) and the secondary attacks (–5). Crush and tail sweep carry
    the breath-weapon DC instead. No printed Full Attack line is invented.
  - A race section rides its creature verbatim as `characterSectionText`; this matters for the
    goblin, orc, bugbear and minotaur, whose RACES.txt records win. Bestiary race options also gain
    their section prose as `characterText`.
  - The DWARF/ELF tables' COMBAT section, which prints after their SOCIETY section, rides the
    warrior columns as `sectionCombatText`.
  - Every record carries `roles`: `familiar`, `improvedFamiliar`, `animalCompanion`, `mount`,
    `beastOfBurden`, `paladinMount`, `unusualMount`, `cohort`, `summonMonster`, `summonNaturesAlly`
    and `playableRace`.
    - They are read only from the corpus lists: CREATURE ROLES.txt rows, the improved-familiar
      table, UNUSUAL MOUNTS.txt, the Level Adjustment `(cohort)` marker, the summon monster / summon
      nature's ally lists (`summon_row_monster_ids` normalises the printed names), and the race
      catalog.
    - `null` means _not listed_, never _cannot_.
  - The older catalogs' 131 copies of bestiary creatures stay. Each pair is cross-linked: the
    monster lists them on `crossReferences` (`{registry, recordId}`), and each copy names its
    `monsterId`.
  - The fiends' stat blocks use the mechanical wording (Demon/Devil subtypes, "summon demon/devil",
    the aligned-plane environments); flavour prose keeps tanar'ri, baatezu and the plane names. The
    demon and devil subtypes sit on exactly the owner's lists; the retriever is a Demon construct.
  - A `Breath Weapon` ability in the standard form also carries `breathWeapon`: `shape`, `sizeFt`,
    `substanceText`, `damageText`, `energyType`, `saveType`, `dc`, `saveEffect`, `frequencyText` and
    `failedSaveRider` (`{acPenalty, attackPenalty, durationRounds, text}` or `None`). A cadence
    taken from the family section is flagged `frequencyFromSection`. A `Fast Healing` ability
    carries `fastHealing` (`{amount, conditionText}`). The dragon turtle's steam cloud types with
    `shape: 'cloud'`, `widthFt` and `heightFt`. The chimera's breath carries `options`, one per head
    colour (`{rollText, headColor, shape, sizeFt, substanceText, energyType}`).
  - Each true dragon age carries `breathWeapons`, one entry per type its variety names, and
    `breathWeapon` (the damaging one). Each entry types:
    - `shape`, `sizeFt`, `widthFt` and `heightFt`, from the size table (a line is 5 by 5 feet; a
      cone is as wide and high as it is long);
    - `substanceText`, `energyType`, and the age row's `damageText` and `dc`;
    - `saveType` and `saveEffect` (Reflex half for damage; the variety's Will or Fortitude negates
      for a gas), plus `effectText`, `descriptorText`, and the age-scaled `durationText` ("1d6+6
      rounds") or `abilityDamage` (`{ability, amount}`);
    - `underwaterSubstanceText` (the gold dragon's steam), `frequencyText`, `actionText`,
      `saveDcBasisText`, and `sharesCooldown` when a dragon has two types.
  - A family's shared rules ride each of its named varieties (142 records in 22 families: angel,
    archon, demon, devil, eladrin, elemental, genie, giant, golem, guardinal, hag, inevitable,
    lycanthrope, mephit, naga, nightshade, ooze, slaad, sphinx, sprite, swarm, yuan-ti):
    - `familyId`, `familyHeading` and `familyCombatText` (the COMBAT prose, or the description from
      its "X Traits:" block on);
    - `familyTraits` (`{headingText, items: [{name, kind, text}]}`) when the family lists traits;
    - `familySpecialAbilities`, typed like `specialAbilities`, which the sheet merges into
      `abilities`.
  - Text follows the canon house style: straight quotes, the letter x, and the en dash as the minus
    sign. A caller parsing a signed figure out of any text field must accept "–" (U+2013) as well as
    "-"; the typed numeric fields are plain integers.
  - The sheet passes all of these fields through.
- [`tools/monster_manual.py`](../tools/monster_manual.py) reads them back:
  `monster_record(core, monster_id)` (validated copy), `monster_records(core)` (name-ordered), and
  `monster_sheet(core, monster_id)` — the miniature character sheet: ability mods beside the scores,
  the attack rows, skills, feats, defenses, the merged ability list (own combat prose plus the
  section prose riding the record), all read-only over the bake. Selection by CR, the encounter
  manager, and the difficulty tables queue behind the owner's remaining canon.

## Experience awards and encounter levels

`mechanics.experienceAwards` types the DMG experience-point rules (Table: Experience Point Awards
for character levels 1–20, the six-step award procedure, party division, NPC and trap Challenge
Ratings, ad hoc and story awards, and the free-form/faster-slower variants).
`mechanics.encounterLevels` types the encounter side (Table: Encounter Numbers with its per-count CR
options and Mixed Pair column, the doubling/group-as-single/fractional combination rules, What's
Challenging, and the Encounter Difficulty mix from Table 3–2).

`tools/experience.py` reads only the core: `award_for` (single-character base award, including
fractional CRs and the CR-above-20 doubling note), `character_awards` (the printed procedure with
one exact division and a half-up rounding of each share), `creature_count_options` /
`encounter_levels_for_group` (Table 3–1 in both directions; overlapping printed cells return every
match), `encounter_level_by_doubling`, `mixed_pair_for_el` / `el_for_mixed_pair`,
`encounter_difficulty` (EL relative to party level), and `difficulty_mix` (the DM-facing
percentages). Pure policy math lives in `tools/experience_rules.py`, which takes rows as arguments
and performs no I/O. Unsupported table cells raise and are ad hoc by DM decision (p. 39); see
[pending decisions](pending-rules.md#encounter-and-experience-award-questions) for the
source-question record (all resolved by DM rulings, 2026-12-14).

**Epic levels (ELH ch. 3, DM-verified against the DM's hand transcription 2026-12-14).**
`mechanics.epicExperienceAwards` types Table 3–9 (party levels 21st–40th × CR 14–40, same `*`/`**`
policy, the half-up rounds printed) and the printed formulas above the printed ranges (300/400/200 ×
the party level at CR = level/+1/−1, doubling per 2 CR up and halving per 2 CR down).
`mechanics.epicEncounterNumbers` types Table 3–8 (printed rows 21st–30th and 40th plus the printed
"Any" rule row of EL-relative cells; the "Pair" column duplicates "Two" as printed). The same entry
points span both books: `award_for` reads the printed cell at levels 1–40 and the printed formulas
above (eight or more CRs apart raises as ad hoc, per both tables' notes), and
`creature_count_options` / `encounter_levels_for_group` / `mixed_pair_for_el` follow Table 3–1 at EL
20 and below and Table 3–8 above — levels without a printed row (31st–39th, above 40th) instantiate
the printed "Any" row (`experience_rules.instantiate_epic_row`). The printed table itself breaks its
formula at one cell (37th × CR 35 prints 5,500 against 37 × 150 = 5,550); the DM adjudicated the
formula value (2026-12-14), so the typed grid is formula-consistent and the print is recorded in
[pending decisions](pending-rules.md#epic-encounter-and-experience-award-questions-elh-tables-38-39).

## DM scene rules

The scene-facing tables run through dedicated machines, every number source-true from the bake; the
caller rolls, the machines compose.

**Influencing NPC attitudes** ([`tools/attitudes.py`](../tools/attitudes.py)): SKILLS.txt's
Influencing NPC Attitudes table bakes as the full DC matrix (`skills.influencingAttitudes`) with the
behavior rows and the rushed-check –10. `improve_attitude(core, current=..., check_result=...)`
attempts one step up the ladder — the DC comes from the canon row, success moves the NPC, failure
leaves the attitude as it is (the canon states no worsening rule, and the machine invents none);
`improve_attitude` refuses to lower an attitude the matrix marks unreachable. `attitude_actions`
returns what an attitude means and what the NPC might do at it. Wild empathy rides the same table
per the canon's own sentence.

**Knowledge identifies monsters** ([`tools/knowledge.py`](../tools/knowledge.py)):
`identify_monster(core, hit_dice=..., check_result=...)` — DC 10 + Hit Dice, one bit of useful
information on a success plus one more per 5 full points over the DC. Where a future combat engine
grows, it composes with this.

**Overland travel** ([`tools/overland.py`](../tools/overland.py)):
`travel_day(core, terrain=..., path=..., speed_ft=...|mount=..., hampered=...)` — the
movement-and-distance table's day and hour rates, terrain multipliers, and hampered costs (a
multiplied cost covers _less_ ground: x2 difficult terrain is half the miles; impassable ends the
journey), mounts and vehicles at their own listed rates, and the downstream-current prose only for
the rowed boats it names (+42 miles, the canon's own arithmetic). Off-table speeds refuse rather
than interpolate. Overland encounters and travel pacing are **deferred** — the corpus carries no
encounter tables; see the pending-rules note.

**Illumination** ([`tools/illumination.py`](../tools/illumination.py)):
`illumination_at(core, sources=..., distance_ft=...)` is context-aware by design — the caller
describes the scene (which sources are lit, each one's distance from the point being queried,
whether the point stands within a cone source's spread) and the machine answers the band there:
bright over shadowy over darkness, the candle shadowy-only per its own special text, the bullseye
lantern a cone. `visibility` composes the viewer's darkvision reach as scene facts; what concealment
a shadowy or darkened target grants is the combat machines' ruling.

**Vital statistics** ([`tools/vital_statistics.py`](../tools/vital_statistics.py)):
`starting_age_plan` reads Table: Random Starting Ages with the columns parsed from the table's own
header (the owner plugged the Wizard into the third column, 2026-12-07); a class on no column — the
NPC classes — refuses rather than guess; `aging_effect` applies the cumulative step deltas (old age
totals –3 physical/+2 mental, venerable –6/+3) with the canon's never-below-1 note; `maximum_age`
takes the DM's secret roll; `height_and_weight` follows the canon's multiplication rule (extra
weight = height roll x multiplier roll) and **the player overrides win**: pass
`overrides=dict(heightInches=..., weightLb=...)` for the canon's choose-first posture, and with
neither rolls nor overrides the call refuses — the engine never invents a body.
