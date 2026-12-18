# Rules and tooltip maintenance

When changing canon, generating `dnd-core.json`, or changing a rule helper, include tooltip coverage
in the same change. This applies across all rule areas, not just creature and vehicle rules.

- Keep canonical facts in their owning source or rule record. Prefer parsing explicit source
  structures over duplicating constants in helpers or tooltips.
- Name matching has three owned shapes: `source_text.normalized` (prose comparison),
  `treasure._normalize_name` (alphanumeric catalogue keys), and `summon_creatures._normalize`
  (footnote and scope markers). Reuse the one that fits instead of adding a fourth. Market-price
  text parses through `magic_item_prices.price_to_cp` only.
- Check that new rule records are discoverable in `ruleTooltips`. Where a helper already calculates
  a contextual result, add or update a projection binding in `tools/tooltip_catalog.py` and test it
  against actual helper output. Use a reference entry for prose or adjudication that has no reliable
  resolver.
- Keep display separate from resolution: rendering must not mutate state, roll, spend actions, or
  turn unknown information into a negative answer.
- Regenerate with `python tools/organize_core.py`, then run its `--check`. Run the full local
  verification set before handing off (canonical list in README "Refresh and verify"):
  `python tools/format_canon.py --check`, `python tools/audit_core.py`,
  `python tools/source_audit.py`, `python tools/audit_docs.py`,
  `python tools/normalize_templates.py --check`, `python tools/untyped_entries.py --check`, and
  `python -m unittest discover -s tools`.

See [Rule dialogues and dynamic tooltips](docs/rule-dialogues.md) for the format.

## Project boundaries and verification

- Keep the project campaign agnostic. Rules content, treasure, items and prose may borrow ideas from
  campaign settings, but nothing with a firm campaign identity: no named settings, nations, deities,
  organisations or setting-proprietary nouns (for example dragonshards). Prefer core-rulebook
  concepts and neutral naming (for example the DMG special materials and core monsters).
- Treat the TXT sources and explicit campaign rulings as canon. Reuse stable IDs for shared spell
  timing, effects, prices, equipment and creature facts. Keep creature templates in `dnd-core.json`
  under `companions.templateCatalogue`; an explicit reference to a template rule is not automatic
  template application.
- Runtime code reads `dnd-core.json` only. The `*.txt` corpus is build-time intake and archival
  record: builders such as `tools/treasure_tables.py` type it at build, tests bridge the core back
  to corpus lines, and nothing consults the corpus at runtime (core-first-design.md,
  `tools/test_core_first_boundary.py`).
- Distinguish a source reference, a typed rule, an executable helper, and a confirmed campaign
  outcome. Keep preview read-only. Store timers, charges, usage, ownership and item identity in the
  owning campaign ledger.
- Keep initiative and elapsed time distinct but synchronized through the encounter handoff. A day
  boundary does not prove rest or spell recovery.
- Treat raw ledgers, equipment and sheet projections as authoritative DM data. Player-visible loot
  must use an allowlisted presentation; do not leak masked identities through raw IDs or tooltips.
  The helper is not an authorization layer.
- Update README, integration notes and the relevant design/audit when status changes. Keep pending
  transcription and undecided rulings in `pending-rules.md`.
- Canon intake is the DM's work: when a source page is supplied, remind the DM that they transcribe
  canon documents themselves rather than generating canon TXT files for them. Assist with
  verification, deduplication checks against existing files, and adjudication logging on request.
- Verification runs both locally and in CI: `tools/verify.py` is the single gate list, and
  `.github/workflows/verify.yml` runs it plus `npm run check:docs` on every pull request (added by
  owner request 2026-12-14). Keep `verify.py` as the one command list rather than duplicating gates
  in workflow YAML. Also run `python tools/normalize_templates.py --check` for embedded template
  records. Share parsed test fixtures only when tests treat them as read-only; keep regressions that
  assert distinct behaviors even if they share setup.

## Documentation style

Format all Markdown with the pinned Prettier configuration: 100-column prose, two-space list
indentation, consistent headings and tables, and unchanged embedded code examples. From the
repository root, run `npm ci` once, then `npm run format:docs` after editing and
`npm run check:docs` to verify. This formatter covers Markdown only; do not use it on canonical TXT
sources, generated JSON, or Python.

Format root-level canon TXT with `python tools/format_canon.py`, and verify with
`python tools/format_canon.py --check`. Use UTF-8, LF endings, a final newline, and tab-separated
cells without padding; retain trailing tabs for empty columns. Preserve line boundaries, section
headings, indentation, and all rule content: source parsers and citations rely on them. Do not
reflow prose or turn canon tables into Markdown. Regenerate and verify the core after editing canon.
