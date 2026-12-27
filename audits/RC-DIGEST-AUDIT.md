# RC digest audit

Scope: the two Rules Compendium intakes on the current PR (`RC APPRAISE.txt`, `RC ARMOR CLASS.txt`),
the documentation refresh and adjudication pins that travel with them, and a stream-level check of
the whole `rulesDigest` (all six entries). Method: byte-level reconstruction of each transcription
from the supplied upload plus only the declared interventions; structural checks (footnote
bookkeeping, table coherence); digest-to-canon identity; cross-text comparison against the PHB
passages the RC now outranks; and a claim-by-claim read of the documentation changes. Run date
2026-12-18.

## Transcription fidelity

Reconstructing each file from the upload with exactly its declared interventions reproduces the
committed file.

- `RC ARMOR CLASS.txt`: byte-identical to the reconstruction (18 curly apostrophes straightened to
  the corpus style, two extraction line-wraps rejoined). No undeclared changes.
- `RC APPRAISE.txt`: identical to the reconstruction apart from the reconstruction script's own
  double application of the apostrophe rule; the committed file carries exactly the declared changes
  (apostrophes straightened, the "this can't / be done quickly" and "jewelry. / Items and works"
  wraps rejoined, the paste-glued "foodstuffs,raw" re-spaced, and `format_canon`'s ASCII pass
  turning the printed multiplication glyph into `x`).

Both uploads are clean LF files; the earlier "CRLF normalised" note in the Appraise HISTORY entry
was a preview display artifact and is corrected there by the Armor Class entry.

## Structure

- Armor Class Modifiers footnotes: markers 1–10 all defined and all used; markers 1 and 9 are
  deliberately shared across rows (the denied-Dexterity footnote and the treat-Dex-as-0 footnote).
  The grappler row's ranged cell reads "+0 8" — the space is the owner's deliberate disambiguation
  (2026-12-18) so the marker can never parse as part of the value; label markers stay glued as
  printed ("Blinded1", "Balance)1,2", "Pinned9, 10"). Pinned in `test_source_books`.
- Appraise: the task table, the condition modifier row, and the five quality tiers with their
  creator-modifier bands are internally coherent and pinned.
- Digest identity: every `rulesDigest` entry equals its canon file's text minus exactly one trailing
  newline — the generator's uniform convention across all six entries, no drift.

## Cross-text divergences (the RC wins; recorded, not reconciled)

The corpus keeps every printed text as transcribed; where the RC and an older book differ, the RC is
the winning statement (`core['books']`, RC precedence 2). These divergences are recorded so a future
question lands on the right text; none of them has been "fixed" in either direction.

- **Appraise failure math** (`PHB/SKILLS.txt:7`, `:25` vs `RC APPRAISE.txt`): the PHB says a failure
  "means that you estimate the value at 50% to 150% (2d6+3 times 10%) of its actual value"; the RC
  says "a misjudgment of 2d6+3 x 10% of actual value". The dice expression is the same; the RC's
  compressed phrase is the winning text and is read in the PHB's clearer sense (the estimate lands
  at that percentage of actual value). Flagged for the owner's eye only if it ever matters at the
  table.
- **AC formula** (`PHB/COMBAT BASICS.txt:73` vs `RC ARMOR CLASS.txt`): the PHB lists only "10 +
  armor bonus + shield bonus + Dexterity modifier + size modifier"; the RC's formula adds
  deflection, insight, natural armor, dodge, and other modifiers. The RC is the fuller statement.
- **Denied Dexterity**: the RC adds "any Dexterity penalty still applies" and drops the PHB's
  parenthetical "(If you don't have a Dexterity bonus, nothing happens.)".
- **Intro wording**: the PHB's "a solid, damaging blow" vs the RC's "a damaging blow".
- **Touch and flat-footed**: the PHB prose and the RC's subtraction formulas agree; a homebrew wiki
  rewrites the formulas additively and drops size from touch — not adopted, the printed subtraction
  form stands.
- The dodge-bonus sentence ("Wearing armor doesn't limit these bonuses the way it limits a Dexterity
  bonus to AC.") is one printed unit in both books, confirming the wrap rejoin.

## Owner-evidenced transcription rules (2026-12-18; revised 2026-12-19)

Recorded in [pending-rules.md](../docs/pending-rules.md) and pinned in `test_source_books`: a
footnote marker after a numeric value keeps the owner's separating space. The 2026-12-18 rule that
the RC's loose editing is never polished is **superseded** (owner ruling 2026-12-19): the verbatim
rule dates from editing SRD and core-rulebook content and governs those transcriptions, while the RC
is authoritative **and copy-edited free of grammar errors**. Its typos and slips are repaired —
"indicates an that", "effects provides", "uses use wild shape", "for purpose of adjudicating", and
"is lapsed into" are all fixed — and wording choices that are not grammar errors ("comalike stupor",
"regardless of success") stand.

## Documentation claims

Verified true: the README's folder-as-attribution claim (every `sources[file].book` equals the
file's folder, fail-closed on strays); the pending register's intake list (six `RC *.txt` files,
matching the six digest entries); the sourcebook-candidate draft; and the HISTORY correction chain
for the Appraise CRLF note.

## Audit tooling gap found and closed

The audit's own sweep caught a regression in `audit_docs`: its link matcher only recognized
root-style targets (`](docs/...)`), so every parent-relative link the folder reorganisation wrote
(`](../docs/...)`, `](../HISTORY.md)`) was silently unchecked — 36 links, including all cross-folder
links in `audits/`. The matcher now accepts parent-relative targets, all 102 document links resolve,
and `test_audit_docs.test_parent_relative_links_are_checked_too` pins both directions (a valid `../`
link passes, a broken one is a finding).

## Dispositions

No blocking findings. One reading note stands flagged (Appraise failure math above); every other
item is either verified or owner-adjudicated. The full verification gate passes with the audit in
place.
