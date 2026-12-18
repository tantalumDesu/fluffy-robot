# Project audit snapshot — 2026-12-07

> Historical point-in-time audit. This report is not refreshed for the current branch; consult
> [README.md](../README.md) for current capabilities and ranked work,
> [pending-rules.md](../docs/pending-rules.md) for decisions still open, and
> [CANON-AUDIT.md](CANON-AUDIT.md) for current source-backed boundaries. The original audit findings
> below are retained as a dated record.

A full-project audit on the owner's request, performed before any further features ("I want to make
sure everything so far is secure before incrementing more features"). Every verification gate ran
against the merged tip; every inventory was counted from the committed state, not from memory; the
findings it surfaced were fixed in the same pass. This document is the snapshot; the living records
it cross-references stay authoritative.

## 1. Verification posture — all gates green

Run against `main` at the audit tip (PR 40 merged):

| Gate                                         | Result                                     |
| -------------------------------------------- | ------------------------------------------ |
| Test battery (`python -m unittest discover`) | **2,390 tests, OK**                        |
| `organize_core --check`                      | 0 (the bake reproduces byte-identically)   |
| `source_audit --checks '{}'`                 | findings empty                             |
| `audit_core`                                 | zeros (feats/selection metadata counts)    |
| `audit_docs`                                 | zero findings (see finding 1 below)        |
| `normalize_templates --check`                | pass (embedded template catalogue current) |
| `untyped_entries --check`                    | current (regenerated — finding 2)          |
| `format_canon --check`                       | pass (all 107 canon files)                 |
| `check:docs` (prettier)                      | pass                                       |

The corpus audit (`srd_audit.py`) covers the monster stat-block corpus; the combat and statistics
sources are prose files verified by the canon formatter and the bake instead. All verification is
local by policy — no CI.

## 2. Canon corpus

107 transcribed source files, 50,956 lines, every one registered in the bake's `sources` manifest
and the canon reference index. The recent intakes (all owner-supplied, all verified against the
existing corpus for overlap before landing):

- **Combat:** COMBAT BASICS, COMBAT INITIATIVE & SURPRISE, ACTIONS IN COMBAT (552 lines; the actions
  table anchors the provocation and flat-footed rulings).
- **Movement:** TACTICAL MOVEMENT (the full movement chapter) and MOVEMENT & TRAVEL (seven tables
  from illumination through carrying capacity — no table existed anywhere before intake).
- **Characters:** VITAL STATISTICS (starting ages, aging effects, height and weight; RACES.txt's
  prose stays as description, not generation table).
- **Economy:** HIRELINGS (the daily-wage table, verbatim).
- **Duplicate ruled:** the owner's re-pasted INJURY AND DEATH text differed from the repository's
  transcription in the stabilization trigger and lacked the massive-damage table rule; the owner
  ruled the repository version canon.

## 3. Typed core

- **Spells:** 611 of 611 typed (timing, effects, prices).
- **Feats:** 127 of 127 typed — the feat-typing tail is closed. The eight item-creation feats run on
  the creation machines; Leadership's tables run on the leadership machine; the per-take stacks
  bound to the epic rate.
- **Artifacts:** 15 — 2 supported-workflow end to end, 13 carrying deliberate reference-only
  profiles (machines delivered per item; artifacts enter campaigns only by deliberate choice, the
  source omitting a generation table).
- **Combat actions:** 74 rows in `mechanics/timing` — 60 table-confirmed from Table: Actions in
  Combat, 8 legacy-typed (TIMING/SPECIAL ATTACKS prose), 6 honest reference-only pointers whose
  mechanics prose lives only in SPECIAL ATTACKS.txt.
- **Untyped definitions:** 16 total (3 wondrous stays + the 13 artifact profiles), now all listed in
  UNTYPED-ENTRIES.md (finding 2).

## 4. Engine and tests

149 engine modules and 187 test modules in `tools/`, 2,390 tests in the battery. The combat system
landed in five slices plus a hardening pass
([composition design](../docs/combat-composition-design.md)): the round ledger (swift,
five-foot-step, immediate, once-per-round claims), machine routing (Manyshot/Rapid
Shot/Whirlwind/Cleave/deflect), the attack-of-opportunity spend ledger, encounter membership (the
immutable initiative roster gating custody fail-closed across the generic and artifact activation
machines), and the hardening pass that closed the ledger's three non-member holes. Campaign state
composes end to end in recorded scenarios (`test_session_scenario.py`, `test_campaign_scenario.py`):
advancement, XP ledgers, crafting, sales, combat on the clock, drain and restoration.

## 5. Economy state

The purse, purchase, sale, and crafting-job ledgers are typed and enforced (XP spends debit real
ledgers; the sale asymmetry is load-bearing against craft-sell arbitrage — F6). The **hireling and
follower economy is deferred on the owner's decision**: the corpus carries the cohort XP rules
(Leadership) and the wages table, the machine rulings are locked (floor rounding, leadership roster,
dedicated cohort resolver), and the remaining design decisions — danger pay, the
follower-versus-hireling line, qualifying NPC classes — **wait on the owner's ruleset, which is not
available at present**. Nothing further builds until the ruleset arrives; the pinned state is
recorded in [pending rules](../docs/pending-rules.md).

## 6. Open threads

- **pending-rules.md:** 13 resolved rulings recorded, 1 deferred (the hireling economy, above), 1
  partially resolved (composition — slices landed, membership follow-ups complete). The decision
  table holds 4 deferred creature/mount rules and 1 sheet-choice policy; none block current work.
- **Later source chapters:** general cursed-item and artifact creation rules, epic magic items —
  tracked until transcribed.
- **No open code threads.** The membership follow-up sweep (artifact machines, delayed activations,
  use-activated surface) landed in PR 38; the hardening pass landed in PR 40.

## 7. Documentation

16 living documents, all present and cross-linked: the integration guide, six design notes (item
activation, item creation, custody, lifecycle, rule dialogues, combat composition), the audit
records (this document, EXPLOIT-FINDINGS, ITEM-SYSTEM-AUDIT, INTEGRATION-PASS, UNTYPED-ENTRIES,
CANON-AUDIT, HISTORY, pending-rules), AGENTS.md, and the README. The docs guard (`audit_docs.py`)
checks that every helper name, test file, and document link the docs name exists; its scan list grew
this audit (finding 1).

## 8. Session delivery record

PRs 25 through 40, all merged; 243 commits since the session base. Suite 2,354 → 2,390 across the
combat work. The arc: corpus reunification (25–27) → the exploit hunt and XP-ledger enforcement (28)
→ the campaign scenario (29) → the combat corpus and its rulings (30–31) → composition enforcement
on the encounter clock (32–34) → corpus intakes (33, 35, 37, 39) → encounter membership and its
sweep (36, 38) → hardening and refresh (40).

## 9. Findings fixed by this audit

1. **The docs guard's scan list was missing the combat design note** — its helper references had no
   drift protection. `combat-composition-design.md` (and this document) joined `DOCS`.
2. **UNTYPED-ENTRIES.md violated its own header claim** — it lists "every definition with
   `resolution: reference-only`" but the generator scanned only `itemsById`, never the artifact
   catalogue, so 13 artifact profiles were invisible on the adjudication list. The pool now merges
   the catalogue; the doc lists all 16.
3. **Stale README counts** — the direction list still claimed "77 of 127 feats carry
   `automation='reference'`" (all 127 are typed) and counted the untyped tail at 10 (it is 16). Both
   bullets rewritten from today's counts.

## 10. Deliberate boundaries (not gaps)

No grid — movement distance, who threatens whom, and reaction-moment awareness stay caller facts.
Free actions stay dm-limited. Magic items cannot be sold (the asymmetry is deliberate). The six
reference-only combat-action rows point at prose the engine does not automate. The cohort resolver
does not exist yet because the owner's ruleset does not. Each boundary is recorded where the
machinery declares it.

## 11. What unblocks the next increment

Exactly one owner-side item: the hireling ruleset (danger pay, follower-versus-hireling, qualifying
NPC classes — and ideally the DMG hireling-services tables the wage table came from). Everything
else — canon, engine, verification, documentation — is audited, green, and current.

## 12. Second pass (2026-12-07, from scratch — every thread reopened)

The owner ordered a second audit treating every thread as open again: no boundary trusted from the
first pass, every gate re-run, and the abuse probes pointed at machinery the first pass never
touched. **Seventeen fresh probes, zero holes** — the first pass found holes; the second found the
engine holding everywhere it was attacked.

**Fresh probes (new surfaces):**

- **Encounter clock edges** — a second off-turn immediate refuses ("No immediate or swift action
  until after the actor's next turn"); a second swift refuses; an AoO beyond the allowance refuses;
  two five-foot steps in a round refuse; duplicate roster IDs refuse; an empty roster refuses;
  ending a turn with no active turn refuses.
- **Economy** — a negative purchase quantity refuses (no purse inflation); a non-party buyer
  refuses.
- **Custody** — reusing an instance ID refuses; transferring without access facts refuses; selling
  another actor's item refuses; selling a magic item refuses ("no listed sale basis" — F6's
  asymmetry, empirically confirmed).
- **Machine idempotency** — replaying the same attempt ID refuses (the `resolvedItemUses` token
  holds); a new attempt on a consumed dose refuses (already-consumed); attempt-ID reuse across two
  different items refuses; an interrupted use refuses to guess consumption — it demands the
  `consume_on_failure` table fact, and with `False` supplied the dose is kept and the retry consumes
  it (no unstated failure-consumption rule, exactly as the corpus states).
- **Earlier guarantees re-proven from source, not memory** — `apply_xp_award` rejects negative and
  non-integer awards and demands level agreement; `award_xp` rejects non-party members and
  non-positive amounts; the once-per-round five-foot guard stands in the spend path.

**The reopened thread inventory** — every currently open thread, by what blocks it:

- _Owner-blocked (ruleset not available):_ the hireling economy (danger pay;
  follower-versus-hireling; qualifying NPC classes); the cohort resolver (rulings locked, build
  rides the economy); four deferred creature/mount rulings (giant wasp mount, large monstrous
  spider, unusual harnesses and body plans, alternate paladin mount balance); the dropped-items
  sheet-choice policy.
- _Owner-blocked (transcription not supplied):_ the later source chapters — general cursed-item and
  artifact creation rules, epic magic items.
- _Corpus-grounded, re-verified:_ the six reference-only combat-action rows point at prose the
  engine deliberately does not automate; free actions stay dm-limited; there is no grid — distance,
  threatening, and reaction-moment awareness stay caller facts; magic items cannot be sold; the 16
  untyped definitions sit on recorded stays (3 wondrous design questions, 13 artifact profiles).
- _Code-side: nothing open._ Every probe held, the battery is green, the docs are current, and the
  guards the first pass added still stand.

Second-pass verdict: the project is secure as far as its own scope reaches; what remains open is
open because the owner or the corpus has not supplied it — not because the engine left a door
unlocked.
