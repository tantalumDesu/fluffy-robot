# Rules pending an implementation decision

This is a decision log, not canon or an implementation backlog. Do not wire an entry into
`dnd-core.json` or the helpers just because it is listed here. Link to the proposal rather than
duplicating rule text. When the table decides, record whether the rule was approved, kept manual, or
dropped.

| Rule                                     | Status               | Decision still open                                                                                                                                                  |
| ---------------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Giant wasp mount eligibility             | Deferred             | Intelligence and training details are absent; it is not a mount candidate.                                                                                           |
| Large monstrous spider                   | Deferred             | Suitability, carrying limits and training/control details.                                                                                                           |
| Unusual harnesses and body plans         | Deferred             | Fit beyond the confirmed bespoke unusual barding rule.                                                                                                               |
| Alternate Paladin mount balance          | Deferred             | Confirm advancement profiles and balance for newly allowed alternatives.                                                                                             |
| Permission to leave dropped items behind | Sheet choice for now | Whether and when to restrict this choice to the DM.                                                                                                                  |
| Encounter membership mechanics           | Deferred             | What encounter membership means for custody availability, shared party state, and per-actor availability windows; initiative already resolves on the campaign clock. |

**Resolved (2026-12-05): figurine and summoning week windows run on a rolling seven-day
window.** "Twice per week"-style limits track each use's campaign-clock position; a use is
available again once seven consecutive days (604,800 game seconds) have passed since that
use. No canonical week boundary is asserted — the source never defines one. Implemented in
`tools/item_command_word.py` (`weekly_limit` on `command_word_plan`/`speak_command_word`), which
unblocked the rod of splendor's palatial tent and the rod of thunder and lightning's combined
power. Items whose blockers were only partly the window (figurines, stone horse, bag of
tricks, djinni calling, elemental command rings, shooting stars) still wait on their remaining
family machinery — the summon state machine and activation conditions.

**Resolved (2026-12-06): a campaign month is a fixed 30-day span.** The month containing a
game-second is `gameSeconds // 2,592,000` (equivalently `day // 30`); monthly item budgets
("four times per month" on the marble elephant figurine, "once per month" on the goat of
travail) count the uses recorded within the current month, and every use ages out entirely at
the next month boundary. Deterministic — no DM input, no trailing windows. Implemented in
`tools/item_summons.py` (`_live_month_uses`); the marble elephant and the goat of travail
animate on it.

**Resolved:** Flight modes stay separate; Haste applies to each under its cap; a still-usable
alternative can prevent descent/falling. See
[the flight audit](CANON-AUDIT.md#flight-source-detail-and-resolved-interactions).

**Resolved:** Automatic dropped-item expiry and proximity grace were dropped from the design. Items
remain marked **Dropped** until picked up or explicitly left behind. See
[item lifecycle](item-lifecycle.md). Current-owner changes on permanent transfer are also a stated
design decision, not an open question.

## Later source additions: intelligent, cursed, artifact, and epic magic items

- [ ] Transcribe and add the intelligent item rules and tables.
- [ ] Transcribe and add the general cursed item rules and tables. The specific cursed item table
      and descriptions, plus the Sphere of Annihilation, are already included.
- [ ] Transcribe and add the artifact rules and descriptions.
- [ ] Transcribe and add the epic magic item rules and tables.

Until those sources are included, keep unsupported mechanics reference-only rather than inferring
them from ordinary magic-item rules.

**Resolved (2026-12-04): container capacity, saddlebags, wear slots, and vehicle cargo.** The DM
ruled stated content limits (STARTING EQUIPMENT.txt campaign-rule paragraphs), saddlebags as
mount-only with the mount's light load, container wear slots distinct from body slots, and pulled
vehicles as world-location custody containers whose contents feed the pull evaluation. Implemented
in `item_custody.py` and `equipment_slots.py`; see [the custody design](item-custody-design.md).
Still open from the same conversation: none — reach stays caller-confirmed by design.

**Open question, 2026-12-04 (do spell-completion items and command-word armor provoke?):** the
corpus never transcribes Table: Actions in Combat (ATTACKS OF OPPORTUNITY.txt defers to it), the
scroll prose states no activation action or provocation at all, and the command-word armor, shield,
and weapon prose states only "(a standard action)". The item plans keep the provocation `None` and
surface `confirm-provocation-from-the-item-prose` until the caller confirms. Confirm from the table:
does activating a scroll (casting its spell) provoke? Does uttering a command word while wearing or
wielding armor, a shield, or a weapon?

**Open question, 2026-12-04 (Combat Reflexes while flat-footed):** the corpus's Combat Reflexes rule
(ATTACKS OF OPPORTUNITY.txt) never mentions flat-footedness, and CONDITIONS.txt's flat-footed
condition carries a no-opportunity-attacks flag. The typed feat row asserts
`allowedWhileFlatFooted: true` — the standard play reading — but no source line anchors it. Confirm:
may a flat-footed character with Combat Reflexes make attacks of opportunity?

**Resolved (2026-12-04): class weapon list readings.** The class prose parentheticals now drive
weapon proficiency ('crossbow (hand, light, or heavy)' includes the hand crossbow; 'dagger (any
type)' includes the punching dagger). The DM confirmed the two readings the prose leaves implicit:
bare 'mace' (shadowdancer) means both maces, and bare 'dagger' (monk, wizard, rogue, bard, druid)
means the dagger only, not the punching dagger. See `class_weapon_proficiencies`.
