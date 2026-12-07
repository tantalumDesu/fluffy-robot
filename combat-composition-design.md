# Combat composition on the encounter clock

The exploit hunt (F7 in `EXPLOIT-FINDINGS.md`) recorded that the combat machines gate their own
facts but not their composition: Manyshot's standard-action rule, Deflect Arrows' once-per-round,
and Whirlwind-plus-Cleave chains were caller-trust by design. This note fixes the boundary the
declared-trade engine already uses — the caller declares facts, the encounter polices composition —
and lands the first enforcement slice on the campaign clock.

## The round ledger

Each encounter carries a per-actor, per-round ledger (`roundLedgerByActorId`) next to the existing
turn budget:

```json
{"hero": {"1": {"movementFt": 30, "fiveFootStep": false, "roundUses": {"deflect-arrows": true}}}}
```

Round keys are strings for JSON safety; entries die with the encounter. The turn budget (`standard`,
`move`, `swift`, and the condition flags) still governs the actor's own turn; the ledger holds what
outlives a turn: movement distance, the five-foot step, and once-per-round claims. A once-per-round
claim resets when the encounter round rolls over — the corpus defines no canonical round boundary,
so the convention is the encounter's own round counter, the same way the week-window ruling avoided
inventing a canonical week.

## What the engine enforces

- **Swift once per turn** (ACTIONS IN COMBAT.txt, Swift Action: "you can perform only a single swift
  action per turn"). `spend_action(encounter, 'swift')` spends it; it never touches the standard or
  move budget.
- **A quickened cast is the swift** (Cast a Quickened Spell). `schedule_cast` records the swift
  payment when `quicken-spell` is in the metamagic, so the quickened flag and the swift budget agree
  and both survive `apply_turn_conditions` re-derivation.
- **One five-foot step per round, no other movement** (Take 5-Foot Step). The step is No Action: it
  costs no budget, survives restricted-activity allowed-lists, and is gated purely by the round
  ledger — refused after a step, refused after declared movement, allowed again on the next round.
- **Movement is declared, not inferred.** `spend_action(..., movement_ft=N)` records distance the
  caller says the actor moved this round. A move action that moves no distance (`movement_ft=0`) —
  "you have swapped your move for one or more equivalent actions" — keeps the step available. A
  withdraw round's declared movement closes it, matching "You can't take a 5-foot step during the
  same round in which you withdraw".
- **Immediate actions** (Immediate Action). On the actor's turn, `use_immediate_action` spends that
  turn's swift. Off-turn it marks `pendingSwiftLossByActorId`, and `start_next_turn` spends the
  coming turn's swift — "using an immediate action before your turn is equivalent to using your
  swift action for the coming turn". A second off-turn use before the actor's next turn refuses, and
  a flat-footed actor cannot use one at all.
- **Once-per-round claims** (Combat Reflexes and Additional Attacks of Opportunity territory —
  Deflect Arrows and its kin). `claim_round_use(encounter, actor, use_id)` holds the state the
  machines used to trust: a second claim by the same actor in the same round refuses, the verdict
  feeds the machine's own `used_this_round` gate, and different actors claim independently.
- **The attacks-of-opportunity allowance** (Making an Attack of Opportunity: one per round;
  Flat-Footed: none; Combat Reflexes: count only). `record_opportunity_spend` counts spends on the
  round ledger against the caller-computed allowance (`opportunity_attack_limit` with the actor's
  real effects), refuses a flat-footed spend before anything is consumed, deduplicates movement
  provocations per opponent per round ("moving out of more than one square threatened by the same
  opponent counts as one opportunity for that opponent"), and lets two distracting acts from the
  same opponent each cost one. The typed `attack-of-opportunity` row carries the anchors.

## What stays caller-declared

The engine never invents facts it cannot see: movement distance and speed gates (a creature of
5-foot speed or hampered movement or darkness cannot step — ACTIONS IN COMBAT.txt), awareness and
flat-footedness at the moment of a reaction, and the identity of the named full-round action
(charge, run, withdraw) stay caller facts. The typed rows in `mechanics/timing/combatActionsById`
carry the corpus rules — Table: Actions in Combat's action types and attack-of-opportunity column
for the whole economy, the step's and withdraw's prose rules — so callers and tooltips read the same
anchors the engine enforces.

## Slice order

1. **Landed (this note's PR):** the round ledger, swift/immediate/five-foot-step enforcement,
   once-per-round claims, and the typed actions table.
2. **Landed: machine routing** (`tools/combat_composition.py`). The plan machines stay pure; the
   composition layer spends each plan's declared action on the acting actor's turn
   (`compose_action_plan`, refusing unscheduled labels like Shot on the Run's `attack`), routes
   Manyshot (standard) and Rapid Shot and Whirlwind Attack (full-round), and moves the
   once-per-round state onto the ledger: plain Cleave's one use per round and the
   no-five-foot-step-before rule read the ledger, Great Cleave repeats freely, Whirlwind-into-Cleave
   chains compose by construction, and Deflect Arrows/Snatch Arrows share the `deflect-arrows` claim
   with the machines' gates firing before any claim is consumed.
3. **Landed: the AoO spend ledger.** `record_opportunity_spend`/`opportunity_spends` in
   `tools/game_time.py` — the allowance facts stay caller-computed (sheet effects, flat-footedness
   at the reaction moment), the ledger polices the count and the deduplication.
4. **Landed: encounter membership** (`tools/encounter_membership.py`). The owner's rulings: the
   initiative roster is the membership, immutable per encounter (no mid-encounter additions —
   followers and hirelings included), and custody availability fails closed: an item whose root
   carrier sits outside the roster refuses with `carrier-not-in-the-encounter` unless the caller
   confirms remote custody, and an outside actor's `actor-not-in-the-encounter` is never
   confirmable. The generic activation machines (command-word, scroll, potion, wand/staff) gain the
   blockers; their own position gates compose unchanged, and the wondrous voice-range exception
   composes with the membership exception. World-dropped items have no carrier and block nothing;
   downtime has no gate. The follow-up sweep landed: the thirteen encounter-taking artifact machines
   carry the check through their shared turn guard (`require_encounter_custody`), the delayed
   activations stay ungated (downtime only, no roster), and the use-activated guard needs no gate
   (use position binds the item to the actor's own body).

## Open points

- **Swift under restricted activity:** the corpus limits restricted activity to "a single standard
  action or a single move action (plus free actions as normal)" and never mentions swift actions.
  The engine follows the condition's own allowed-list, so a `single-move-only` condition refuses the
  swift; a surprise round (whose budget predates this slice) still permits one. Both readings are
  corpus-silent; the DM rules per instance.
- **Free-action limits** stay dm-limited (TIMING.txt) — "reasonable limits" is not a typed rule.
- **Who threatens whom** stays caller-declared: the engine holds no grid, so a provocation reaches
  the ledger only through a spend or a claim; the typed rows carry the rules the caller reads.
