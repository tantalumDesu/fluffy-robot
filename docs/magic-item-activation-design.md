# Magic accessories and spell items — wiring plan

**Status: catalogue linked and core workflows implemented.** All market rows link to item
definitions; grouped rows keep one price and can link to several variants. Immediate spell-trigger
use, single-use spell completion and doses, continuous Protection and skill rings, metamagic rods,
and wondrous timed spell-equivalent powers (the timed-power transaction in
`tools/magic_item_use.py`) are wired. Some named items remain reference-only — the generated
adjudication list is [`UNTYPED-ENTRIES.md`](../audits/UNTYPED-ENTRIES.md). Delayed use, multiple
inscriptions per scroll (automated with the transcribed natural-1 and DC 5 Wisdom mishap rules),
staff UMD without a confirmed casting track, delayed activation on the campaign clock, and item
checkout have landed; identification and the campaign clock live in the DM layer
([`campaign_ledger.py`](../tools/campaign_ledger.py)), with reveals tracked per observer.
Blind-activation mishaps (Activate Blindly, DC 25) remain design targets. See the
[integration guide](integration-guide.md#magic-accessory-workflows) for callable APIs and current
boundaries.

## 1. Import the tables without turning names into rules

- Parse the transcribed rows into source-anchored records under `inventory` in `dnd-core.json`. Join
  rows to prose by an explicit item or spell ID; displaying a row does not make it executable.
  Require a line citation for each price, spell/power row, charge cost, and descriptive exception.
  Report ambiguous or unmatched joins rather than choosing a closest name. Keep random-generation
  ranges and probability columns separate from deterministic purchase pricing.
- Separate the **definition** (family, physical profile, legal slots, powers, cost, and construction
  prerequisites) from the **instance** (owner, location, charges and counters, stored spell entries,
  chosen modes). Use catalogue definitions for fixed items, and the existing campaign definition
  overlay for explicitly composed variants. Keep found charges explicit: 50 when a wand or staff is
  _created_ is not evidence that a particular found instance has 50.
- A spell power references the existing `spellId`, plus the item's own spell level, caster level,
  tradition when relevant, and any fixed choices, save DC override, activation time, or use cost. Do
  not infer these from the name or use the first class lookup. Preserve distinct arcane/divine
  scroll entries and spell-list variants with different levels. A staff power has its own charge
  cost against the staff's one shared pool. A scroll has stable entry IDs, so two copies of a spell
  on one scroll can be spent independently.
- Keep **market price**, **creation price/XP/time**, and **actual instance charges** distinct. Flag
  prose/table disagreement, partial-charge valuation, and absent prices for review instead of
  silently recalculating them through the mundane shop. Creating or buying a definition remains a
  separate workflow from activating an owned instance.

### Cross-check against the uploaded tables

- **Rings:** Protection +1 through +5 agree with the prose at 2,000 / 8,000 / 18,000 / 32,000 /
  50,000 gp. The price tier identifies the bonus, not the caster level. Friend Shield's 50,000 gp is
  for a **pair**; two persistent instances must share a pair identifier. Do not price each ring at
  50,000 gp or allow an unrelated copy to stand in for the mate.
- **Potions and oils:** Preserve the supplied form, alignment/energy choices, and listed bonus as
  independent attributes. For example, Greater Magic Weapon +5 is a 3,000 gp **oil**; +5 is not a
  fifth-level spell. Distinct rows sharing a spell are not duplicates. Do not reconstruct their
  prices from the spell's name or use a universal potion price.
- **Scrolls:** The updated upload has separate **arcane and divine** price tables, each covering
  levels 0–9. Join each row using tradition, spell ID, and listed spell level; the same spell can
  appear on both lists, possibly at different levels and prices. Cure Light Wounds is explicitly
  listed in both tables; don't silently deduplicate it or infer tradition from the spell name. Treat
  the 1d3/1d4/1d6 table as loot generation, not the number of uses on any particular scroll. The
  separate 0–9 caster-level table gives defaults, not compulsory caster levels for all scribes or
  scroll variants. Retain conditional component/XP notes (e.g. Limited Wish and Simulacrum).
- **Wands:** Fireball (5th/6th/8th/10th) are distinct **caster-level** variants of a third-level
  spell, priced at 11,250 / 13,500 / 18,000 / 22,500 gp. They do not violate the fourth-level spell
  cap. Restoration and Stoneskin carry separate market prices and creation component costs; use the
  listed market price without adding those costs a second time. For the first executable wand, use
  Light (375 gp), with one charge per activation, and test both a fully charged creation and an
  explicitly partially charged find.
- **Staffs and rods:** The staff table prices whole named staffs, not individual powers. Join Fire
  (28,500 gp), for example, to its prose for CL and costs; do not derive its power costs from its
  table price. The rod table lists lesser, unqualified, and greater metamagic versions separately.
  The prose gives their eligible spell-level ceilings (3/6/9) and three uses per day; the market
  rows do not imply charges or rest-based recovery.

## 2. Keep using an item distinct from casting from a slot

Introduce an item-use preview and resolver, reusing `tools/game_time.py` for turn budgets and timing
and `tools/effect_state.py` for supported effects. Do not route spell-trigger or completion items
through `spend_slot` or through the whole `plan_cast` path, which is designed around a character's
casting track. Extract a shared spell-effect plan where useful so item spells can still use
canonical targeting, duration, resistance and effect records. A metamagic rod is the inverse case:
it modifies the character's own cast, which still uses a slot, but the rod contribution does not
raise that slot's level.

**Preview** checks the identified actor, item instance, custody/access, eligible slot or grip,
spell/power, resource availability, requested target facts and applicable activation route. Report
definite blockers separately from missing facts, checks, and GM adjudication. Report effective
caster level/DC, action, provocation, and the proposed cost separately from the actual spend.
Preview must not roll, spend, mark an item identified, or create an effect.

**Begin and resolve** revalidate against the current inventory and encounter. Return coherent next
states for inventory, encounter, and any affected spell or recipient ledger. Use an attempt ID and
one pending attempt per actor; reserve the selected resource if required for delayed activation.
Make completion idempotent and reject stale or duplicate commits. Store which phase reached the
expenditure point rather than assuming every failed activation consumes (or preserves) a resource.
Route unsupported interruption, mishap, or target outcomes to a confirmed ruling; do not grant the
intended effect by default. Do not allow an unavailable Paladin mount's inventory, or an item that
has been dropped outside confirmed access, to satisfy an activation.

**Application** distinguishes item, activating actor, effective spell caster, and recipient. Attach
the source instance and activation ID to the result. Worn effects stop when the slot is vacated; a
spell already released can keep running under its own duration even if the item is dropped or
transferred. Disruption, target legality, and damage consume only supported typed behavior; retain
source text for everything else.

## 3. Family-specific policies and acceptance cases

| Family               | Wire from prose and tables                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Critical acceptance cases                                                                                                                                                                                                                                             |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rings**            | Two effective ring slots; a third carried or worn ring grants nothing. Start with continuous protection deflection, then Climbing competence. Command-ring defaults are standard action/no provocation unless the description overrides them. Keep counterspells, spell storage, charges, and exceptional activation as explicit policies, not variants of a passive bonus.                                                                                                 | Carry/remove/transfer; two protection rings use only the highest deflection bonus; verify touch AC and slot collisions. The Protection description's listed CL 5 is distinct from its creator-level requirement and must not be silently overwritten by it.           |
| **Wands**            | One spell up to fourth level; trigger access from a class list or UMD; in-hand and target direction; standard action unless the spell takes longer. No default provocation. Found uses track remaining charges; exhausted wand remains an inert item. Do not block grappling or swallowed-whole use merely because ordinary spellcasting is restricted.                                                                                                                     | Spell eligible by list but not prepared; UMD success and failure; no character slot spent; charge reaches zero once; transfer preserves charges; longer activation does not complete immediately.                                                                     |
| **Potions and oils** | Single use, spell up to third level and casting time under one minute. No spellcasting eligibility check; validate swallowing/application and corporeality. Potion recipient supplies the effective caster/target relationship from canon; oil uses the applier as caster and the object as target. Preserve creator-set choices. Standard action normally, full-round for administering to an unconscious creature; provokes and can be interrupted or the vial destroyed. | Self-drink, apply to gear, administer to unconscious recipient, incompatible anatomy, failed Concentration, and destroyed vial as distinct outcomes. Do not auto-consume an interrupted dose without a source-backed or confirmed outcome.                            |
| **Scrolls**          | Separate deciphering from activation. Record readable/deciphered entries per actor where applicable. Validate tradition, class-list access, requisite ability, sight and reading; then caster-level check when required. Keep the natural-1 rule, DC 5 Wisdom mishap check, disruption, and arcane spell failure distinct from UMD. No material components or focus at activation.                                                                                          | Multiple entries, repeated spells, arcane vs divine, natural 1 with a high bonus, an interrupted reading, and successful consumption of just one inscription. Mishap effects and failure-consumption behavior stay explicit when the source does not settle the case. |
| **Staffs**           | Named powers with different charge costs, one shared charge pool, spell-trigger grip and timing. Staff CL floor 8 for ordinary definition validation; for use compare staff CL to the eligible wielder's CL. Use the wielder's ability and relevant feats for the save DC; do not reuse wand DC assumptions.                                                                                                                                                                | Low and high caster-level users; different power costs; insufficient shared charges; ability/feat DC differences; long activation and one-use-only debit. UMD does not conjure missing DC inputs.                                                                     |
| **Rods**             | Use individual descriptions rather than a universal command or charge policy. Start with a metamagic rod: tier limits from source, daily usage, max one rod per spell, and separate effects of personally owned metamagic. Keep Absorption and reactive rods on dedicated workflows.                                                                                                                                                                                        | Ordinary slot cost plus only the caster's own applicable slot adjustments, per-day reset, one rod per cast, and an explicit interruption test at the correct expenditure phase.                                                                                       |

## 4. UMD, exceptions, and review gates

Parse `SKILLS.txt`'s Use Magic Device table and prose once. Trigger items use DC 20 for class-list
emulation; scroll class-list emulation uses DC 20 + item caster level, and inadequate ability has a
**separate** emulation check (result – 15). Deciphering, blind activation, race, class feature, and
alignment emulation are different tasks. Keep natural 1 **plus failure** as a 24-hour lock for the
same actor and item, not a broken item or a party-wide lock. Use a supplied natural die and total
where the rule needs both. Do not grant class features, spell slots, actual alignment changes, or
skill bonuses merely from emulation. Do not conflate scroll caster-level mishaps with blind UMD
mishaps.

Confirm before implementing ambiguous failure/consumption cases, exact timing for longer completion
uses not covered by the transcribed prose, charges on found stock, and named-item exceptions.
Intelligent or cursed behavior should be reported, not generated, without its own rules. For each
executable row, check which numbers scale with the item, which scale with the user, and which
require target facts before offering an automatic result.

## 5. Next work and regression requirements

1. Extend confirmed immediate uses to delayed activation with the shared clock. Reserve or debit at
   the source-defined phase; test interrupt, resume and duplicate resolution in initiative and
   across downtime chunks.
2. Add multiple scroll inscriptions, source-backed identification and curse discovery, and named
   reactive powers without copying their spell effects. Keep reference-only mechanics visible as
   such to the DM, not as player leaks.
3. Extend checkout and creation as separate transactions. Test purchase and sale when supported,
   transfer and reload, inaccessible custody, and no accidental spell-slot debit for item-triggered
   spells.
4. Reuse existing fixtures and test distinct outcomes: invalid start, success, failed check,
   interruption, duplicate resolve, and unchanged unrelated state. Run the generated-core check,
   both audits and tests locally.
