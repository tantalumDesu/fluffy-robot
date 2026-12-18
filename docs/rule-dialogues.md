# Rule dialogues for applications

A rule dialogue is a structured interaction, not a second copy of the rule. The application renders
what the current rules projection needs, collects input, and sends it to the same resolver used
outside the UI. Keep prompts separate from execution so inspecting a choice never spends an action
or mutates a sheet.

## Implemented: driven Work

A draft projection exposes `workDialoguesByInstanceId`. Each record supplies a stable rule ID,
driver and puller IDs, action cost, and a Handle Animal DC derived from the puller's training. A
missing driver or excessive load produces a blocker instead of an actionable check.
`resolve_driven_work` accepts a supplied check total, spends the driver's encounter action on
success or failure, and records the result. This is one puller's command, not a team order or
automatic vehicle movement.

## Where the existing wiring can support more dialogues

| Area                                | What a dialogue could expose                                                                                          | What stays outside the dialogue                                            |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Creature acquisition and training   | Familiar, companion, Paladin mount, purchase and training choices; eligibility, prerequisites, timing and replacement | Approval for unusual choices and facts such as scent when not known        |
| Riding, draft and tactical movement | Tack and load blockers, Ride checks, action cost and confirmed movement inputs                                        | Map paths, terrain suitability, actual vehicle travel and unresolved falls |
| Character advancement               | Available class, feat, spell and level-up choices; what a choice grants or why it is blocked                          | Prerequisites that the current data cannot establish                       |
| Spells and spellbooks               | Casting eligibility, components, timing, preparation, spellbook and advancement choices                               | Unmodeled targeting or spell effects; don't assume prose is executable     |
| Conditions, damage and recovery     | Supported typed modifiers, mitigation, cures, negative levels and recovery timing                                     | Effects needing table interpretation or additional facts                   |
| Equipment and derived stats         | Slot conflicts and the consequences of changing equipment or load                                                     | Passive rules do not need a yes/no prompt; expose them as explanations     |

These are extension points, not implemented dialogues. Companion acquisition and mounted actions are
candidates because both already have eligibility or projection helpers and separate state
transitions. Item and timing projections already have tooltip bindings; next connect them to delayed
activation and DM-confirmed disclosure without sending raw inventory state to the player. Reuse
their results, give blockers stable IDs, and distinguish missing input, a required check, and a GM
ruling. Keep canonical source references in core rather than duplicating source text in each prompt.

## Generated tooltip catalogue

`dnd-core.json` exposes `ruleTooltips.version` and `ruleTooltips.byId`. Reference entries use JSON
Pointer `corePath` links to existing data, without duplicating rules or implying automation.
Projection entries also specify labeled `fields` whose paths are relative to the helper output (one
vehicle, spell plan, damage result, companion choice, and so on). `tools.tooltip_catalog.tooltip` is
a reference renderer: missing fields are omitted, while false and zero remain visible. Applications
can use the same descriptors without Python. The driven Work resolver remains the only encounter
dialogue implemented here; other projection entries explain existing results, not execute new
actions.

For draft rules, `PULLED VEHICLES.txt` owns the combined-load and driver policies;
`CREATURE ROLES.txt` owns default role tricks. The generator parses those tables and retains row
citations. The helpers consume the generated fields, so changes to those policies belong in canon,
not in tooltip labels or a second set of constants.

### Record-level coverage

Core also generates stable tooltip IDs for mechanism records and nested catalogue entries (for
example, `mechanics.rules/ability-modifiers-and-bonus-spells`, `magic.spells/acid-fog`, and
`progression.classes/barbarian/abilities/fast-movement`). Use the stable ID, not the array position
embedded in a `corePath`. `textPath` and `sourcePath`, when available, point to the existing
explanation and citation. `canon/<filename>` entries provide a route to source-only material; they
do not assert that the source document has been parsed into individual executable rules. Table cells
remain part of their parent reference. A record being indexed does not mean that its conditions,
numbers, or effects are executable.

## Implemented: cleric deity prompt

Recording a cleric's alignment and two domains derives the constraints the deity must satisfy.
`tools.domain_selection.cleric_deity_prompt` returns the structured record
(`ruleId: 'cleric-deity'`, cleric alignment, recorded domains, candidate deity alignments under the
CLERIC.txt one-step deity rule, required domains) plus a display prompt. The deity's name and full
domain list are DM fiat and stay outside the engine; the dialogue never mutates state, and the DM's
decision is confirmed through the existing deity-known fact or an explicit deity alignment.
Candidate enumeration reuses `class_alignment_status`, so the prompt and level-up validation cannot
disagree. A future application can aggregate these prompts across clerics to draft a pantheon; the
engine itself stays pantheon-free.
