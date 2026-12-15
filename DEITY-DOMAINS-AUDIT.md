# Deity and domains audit — 2026-12-15

A probe-first check of the cleric deity/domain machinery against `DOMAINS.txt`, `CLERIC.txt`, and
`MULTICLASS CHARACTERS.txt`. Scope: `tools/domain_selection.py` (prerequisites, first-level
selection, the DM-fiat deity prompt, domain spell levels, level-loss handling), `tools/alignment.py`
(`class_alignment_status`, `check_spell_alignment`, alignment-change evaluation),
`tools/casting_rules.py` (the spontaneous-conversion policy), and `tools/class_abilities.py`
(`turning_levels`).

## Verdicts

| #   | Finding                                                                                                                                                                                                                                                                              | Class    | Resolution                                   |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | -------------------------------------------- |
| 1   | Domain alignment prerequisites match the canon: 17 gated domains carry typed requirements anchored to the 17 printed `Prerequisite:` lines, with the one-step-per-axis semantics (neutral fills an open axis)                                                                        | verified | No change (pins exist)                       |
| 2   | First-level selection matches `CLERIC.txt`: exactly two distinct known domains, alignment domains gate on the caster's own alignment, and every failing domain is named                                                                                                              | verified | No change (pins exist)                       |
| 3   | The deity's domain list is DM fiat by design: `cleric_deity_prompt` derives constraints from the cleric's recorded picks ("the deity's domain list must include…") and never stores or validates a pantheon                                                                          | verified | No change (documented boundary)              |
| 4   | Cleric-vs-deity alignment matches `CLERIC.txt`: within one step on one axis only (a one-step-on-each pair is two steps and refuses), and a true neutral cleric requires a true neutral deity                                                                                         | verified | No change (pins exist)                       |
| 5   | Spontaneous conversion matches the canon: the conversion pool is `regular`, so prepared **domain** slots cannot be converted; the cure/inflict family is name-derived and `requiresFamilyAuthorization` holds the irreversible true-neutral channel choice for the caller to confirm | verified | No change                                    |
| 6   | Turning stacking matches the corpus print exactly: "her cleric level plus her paladin level minus 3" at paladin 4th or higher (`MULTICLASS CHARACTERS.txt:26`), with fallen classes excluded                                                                                         | verified | No change (pins exist)                       |
| 7   | The opposed-alignment spell ban silently passed every Law/Chaos spell: the printed descriptor keywords are `Lawful`/`Chaotic` while the alignment axes are keyed `law`/`chaos`, so the descriptor intersection dropped them (`Good`/`Evil` matched by coincidence)                   | bug      | Fixed with a keyword→axis bridge; pins added |

## Findings in detail

7. **Opposed-alignment descriptors.** `CLERIC.txt`: "A cleric can't cast spells of an alignment
   opposed to his own or his deity's (if he has one). Spells associated with particular alignments
   are indicated by the chaos, evil, good, and law descriptors in their spell descriptions."
   `check_spell_alignment` intersected casefolded spell descriptors with the axis ids directly —
   `'Chaotic' → 'chaotic'` never equals `'chaos'`, so an LG cleric casting a [Chaotic] spell passed
   the check. The fix maps both keyword forms (`Lawful`/`law`, `Chaotic`/`chaos`, `Good`/`good`,
   `Evil`/`evil`) onto the axis ids. Pins cover the ban for the caster's own tags, the deity's tags
   (an LN cleric of a LG deity still cannot cast [Chaotic]), the reversed cases ([Lawful] open to
   LG), unknown-alignment review, non-divine casters, and non-alignment descriptors.

## Notes

War domain's granted power (Weapon Focus and Martial Weapon Proficiency in the deity's favored
weapon) stays typed text: the deity's favored weapon is campaign data (DM fiat), the same boundary
as the pantheon itself. Domain granted powers are typed verbatim (`grantedPower`, `effects`,
`skillRules` where the prose supports structure — e.g. Animal's Knowledge (nature) class skill); per
the project rule, typed facts are not automatic effect grants. Level-loss domain handling (stored
picks minus suppressed grants, restoration without re-picking) remains as pinned in
`test_domain_selection.py`.
