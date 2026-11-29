# Rules and tooltip maintenance

When changing canon, generating `dnd-core.json`, or changing a rule helper,
include tooltip coverage in the same change. This applies across all rule
areas, not just creature and vehicle rules.

- Keep canonical facts in their owning source or rule record. Prefer parsing
  explicit source structures over duplicating constants in helpers or tooltips.
- Check that new rule records are discoverable in `ruleTooltips`. Where a helper
  already calculates a contextual result, add or update a projection binding in
  `tools/tooltip_catalog.py` and test it against actual helper output. Use a
  reference entry for prose or adjudication that has no reliable resolver.
- Keep display separate from resolution: rendering must not mutate state, roll,
  spend actions, or turn unknown information into a negative answer.
- Regenerate with `python tools/organize_core.py`, then run its `--check`, both
  core/source audits, and `python -m unittest discover -s tools`.

See [Rule dialogues and dynamic tooltips](rule-dialogues.md) for the format.
