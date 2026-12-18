# Encounter machinery audit — 2026-12-15

A probe-first check of the encounter turn machinery against `COMBAT INITIATIVE & SURPRISE.txt`,
`INITIATIVE.txt`, `SPECIAL INITIATIVE ACTIONS.txt`, and the action economy in
`ACTIONS IN COMBAT.txt`. Scope: `tools/game_time.py` (encounter clock, turn budgets, immediate
actions, opportunity spends, five-foot step, restricted activity), `tools/effect_state.py`
(`opportunity_attack_limit`), `tools/sheet_effects.py` (the Combat Reflexes effect), and
`tools/condition_rules.py` (the flat-footed policy). Probes ran the full turn flow directly.

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                                                                             | Class    | Resolution                                                     |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------------------------------------------------------------- |
| 1   | Surprise round matches the canon: only aware actors act (unaware actors are skipped until round 1), their budget is one standard action (a move action trades down from it), and a full-round action refuses                                                                                                                        | verified | No change (pins exist)                                         |
| 2   | No-surprise edges hold: if no one or everyone is surprised there is no surprise round (the encounter opens directly in round 1)                                                                                                                                                                                                     | verified | No change                                                      |
| 3   | Flat-footed policy holds at the immediate-action and AoO gates; the immediate-action cadence matches (on-turn use spends that turn's swift, off-turn use spends the coming turn's swift and refuses a second until after the actor's next turn)                                                                                     | verified | No change (pins exist)                                         |
| 4   | Combat Reflexes denied the printed flat-footed exception: the typed effect lacked `allowedWhileFlatFooted` and the encounter guard refused every flat-footed AoO, contradicting the feat text                                                                                                                                       | bug      | Fixed per the DM's live-copy ruling (2026-12-15); pins updated |
| 5   | Opportunity spending matches the printed per-opportunity accounting: base allowance 1 + Dexterity bonus with the feat (the printed Dex 15 example totals three), one movement provocation per opponent per round regardless of squares crossed, separate distracting acts each cost one, and the round ledger resets with the round | verified | No change (pins exist)                                         |
| 6   | Action economy matches `ACTIONS IN COMBAT.txt`: standard + move or a full-round (both actions), a move action trading down from the standard, one swift per turn, and the five-foot step gated to one per round and only in a round with no other movement                                                                          | verified | No change (pins exist)                                         |
| 7   | Restricted-activity flags fail closed exactly as the prose describes: `no-actions` blocks everything, `single-move-only` permits only the move, `single-move-or-standard` permits one of the two and refuses the full-round action                                                                                                  | verified | No change                                                      |
| 8   | The clock: each round is 6 seconds; a surprise round occupies the first 6-second round at the encounter's start time; turns within a round share the round's seconds; initiative order persists (inaction keeps the score)                                                                                                          | verified | No change                                                      |

## Findings in detail

4. **Combat Reflexes is the printed flat-footed exception.** The DM's live copy of the feat reads:
   "When foes leave themselves open, you may make a number of additional attacks of opportunity
   equal to your Dexterity bonus… You can still make only one attack of opportunity per opportunity.
   **With this feat, you may also make attacks of opportunity while flat-footed.** Normal: A
   character without this feat can make only one attack of opportunity per round and can't make
   attacks of opportunity while flat-footed." A 2026-12-07 code note had read the feat row as
   carrying no flat-footed exception (citing only `COMBAT INITIATIVE & SURPRISE.txt`) and logged the
   question for the DM; the DM ruled 2026-12-15 by transcribing their copy. The typed effect now
   carries `allowedWhileFlatFooted: True`, `opportunity_attack_limit` keeps its composed allowance
   (0 flat-footed without the feat), and `record_opportunity_spend` takes the caller's confirmed
   `allowed_while_flat_footed` (default false — fail closed). The canon entry in `FEATS.txt` was
   updated to the DM's copy where the typed block had drifted (the opening flavor, the "When foes
   leave themselves open" clause, the worked example, and the one-per-opportunity sentence were
   missing).

## Notes

**Update (2026-12-15, same day — DM upload):** Delay and Ready are now wired into the encounter
machinery per the DM's uploaded `SPECIAL INITIATIVE ACTIONS.txt` — `delay_action` /
`resume_delayed_action` fix the new initiative count at the resume point and refuse to interrupt;
`ready_action` spends the standard and `trigger_ready` reorders the actor immediately ahead of the
trigger source, interrupts mid-turn and hands the turn back at `end_turn`, and limits the fired
action to the prepared type (plus free actions and the five-foot step, which follows the printed
door example and refuses after the readying actor's own movement in the round). Pending delay and
ready promises expire at the actor's next action ("you can delay again" / "you can ready the same
action again"). `spend_action` still refuses 'delay'/'ready' by name — they are a turn decision and
a standard action, not spendable action types. Pins: `test_game_time.DelayAndReadyTest`. The
initiative order itself remains caller-supplied (`new_encounter(actor_order)`), with the printed
tie-breaks (result, then modifier, then re-roll) held in the typed `initiative-order` record rather
than derived.

The `flat-footed` condition policy (`condition_rules.py`) carries `no-opportunity-attacks`; the
Combat Reflexes override is read from the feat's effect rows at the allowance composer, so the
condition itself stays universal and the exception lives with the feat — one home per fact.
