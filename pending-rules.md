# Rules pending an implementation decision

This is a decision log, not canon or an implementation backlog. Do not wire an
entry into `dnd-core.json` or the helpers just because it is listed here. Link
to the proposal rather than duplicating rule text. When the table decides,
record whether the rule was approved, kept manual, or dropped.

| Rule | Status | Decision still open |
| --- | --- | --- |
| Permission to leave dropped items behind | Sheet choice for now | Whether and when to restrict this choice to the DM. |

**Resolved:** Automatic dropped-item expiry and proximity grace were dropped
from the design. Items remain marked **Dropped** until picked up or explicitly
left behind. See [item lifecycle](item-lifecycle.md). Current-owner changes on
permanent transfer are also a stated design decision, not an open question.
