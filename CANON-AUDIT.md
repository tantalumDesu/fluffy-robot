# D&D 3.5 core canon audit

The repository's TXT files, including explicit table rulings, are the baseline. This audit
distinguishes source retention, structured data, and executable behavior. None implies the others.

## Decisions needed — prioritized

This queue is ordered by expected value to routine play and implementation. **Open** identifies a
choice that can be made now; **optional** has a working fallback; **deferred** was explicitly pinned
for later and is not a request to revisit it now. The queue separates policy choices from
per-character or per-encounter facts, and does not treat unimplemented automation as a rules
conflict. Previously settled rulings are recorded below rather than re-asked. Refreshed 2026-12-05
after the item-system campaign (ITEM-SYSTEM-AUDIT): the form/template milestone, spell and feat
families, and item activation/discovery are delivered; the open prioritization now names the
reference-only item remainder's grouped needs, and the four pinned deferrals are unchanged.
Refreshed again 2026-12-06 after the vocabulary batch and the machines that closed the item tail:
the generic grant vocabularies, the prayer-bead, flight/glamer, and mount-slot slices, the
spell-storing machine, the scabbard's cross-item blade relation, the crystal-ball scrying machine,
and all four elemental-command rings landed, dropping the tail to 92 entries (wondrous 79, artifacts
13). The five-stage all-machines integration pass ([INTEGRATION-PASS.md](INTEGRATION-PASS.md)) then
executed and landed, composing every delivered machine on one ledger, clock, effects pipeline,
receipt space, and equipment truth. The reference-only reduction resumed with the elemental
commanding vessels (bowl, brazier, censer, stone — the vessel machine on the summon machinery's
registry) and its consumable slice (the five dusts, the salve of slipperiness, and the stone salve
on the owner's item-as-unit ruling; the robe of bones on the registered undead registry; the chime
of interruption's strike machine), then its instrument slice (sixteen sounded and played items on
the command-word machine's pools), then its storage-and-scrying slice (the glove of storing on the
container machinery, the blessed book on the spellbook machinery, and the spoon, medallion, helm,
and mirror on the pooled activations), then its oddball slice (the talisman of the sphere's flag
flip; the chaos diamond, gauntlet, gloves, hand, helm, orb, iron bands, rope, and scarab on the
pooled activations with the rolling window generalized to any day count; the shackles, phylacteries,
periapt, and titans on profile and passive records; the bracelet and deck machines), then its
wearable slice (the monk's belt and druid's vestment passives, the archery bracers, the darkskull
emanation, the hand of glory and ring-gate profiles, the three eyes' gazes, the etherealness toggle,
the lyre's songs, and the mask's strike), then its big-machine slice (the iron flask's capture and
freeing transactions, the cube of force's renewed charge pool and face screens, the mirror of life
trapping's fifteen cells, and the stamps — robe of stars, helm of brilliance, mirror of opposition,
cubic gate, frost cube, the well of many worlds, the apparatus of the crab), dropping the tail to 16
entries (three wondrous recorded stays and the thirteen artifacts). The artifacts phase then began
under the owner's ruling — type where machinery exists, build new machines where needed, another
integration pass afterwards if needs be — with its first slice typing six artifacts — discovering
that tools/artifact_machines.py (the 2026-12-05 artifact append) already owns the deck's
announced-draw economy, the staff of the magi's charge economy and retributive strike, the hammer's
full effect and thunderclap, the book's one-way paging, the talismans' flaming crack and touch
outcomes, and the orbs' keyed powers, so the three duplicate machines built in the slice were
removed and the item layer carries machine pointers instead (the saint's mace, the Shadowstaff, and
the shield of the sun have no engine machine and ride the item-layer pooled powers and passive
records). The integration pass then closed the gap the first slice left: the artifact family has no
command-word activation policy (the family's own workflow is tools/artifact_machines.py), so the
mace's and the Shadowstaff's item-layer powers were unreachable — project_searing_light and
use_shadowstaff_power were added to the artifact machines (the four powers on honest daily ledgers,
the nightshade monthly on the campaign's 30-day months) and the item layer carries machine pointers.
The second slice typed the remaining seven: the staff, the hammer, and the three talismans ride the
existing artifact machines, and the philosopher's stone (break open, the 24-hour potency window, the
two transmutations, the oil of life) and the Moaning Diamond (three-per-day stone shape, the single
elder-earth-elemental summon slot with its 24-hour refractory) got new machines — leaving the
reference-only tail at exactly three wondrous recorded stays.

1. **Next implementation milestone — open prioritization, not a rule dispute.** Choose the next area
   to develop. Delivered since the last refresh: the form/template machinery and its remainder
   (polymorph cluster, monk perfect self, druid elemental wild shape, magic fang's sheet numbers);
   the item-activation and discovery chain (command-word and use-activated timing, the
   identification chain, the campaign clock); the item-system campaign — rings, rods, wondrous
   powers, summon machines (figurines, stone horses, bags of tricks), containers, consumables,
   uniques, the specific cursed items, the intelligent-item rules, all fifteen artifacts, and the
   artifact machines; the 2026-12-06 machines — the prayer beads, the flight and glamer powers, the
   mount-slot relation, the spell-storing store/expend machine, the scabbard's cross-item blade
   relation, the crystal-ball scrying machine, and the four elemental-command rings closing the
   rings family; the five-stage all-machines integration pass (stages 1–5 landed 2026-12-06); and
   the reduction's first four slices — the elemental commanding vessels, the consumable slice (the
   powders and salves on the item-as-unit ruling, the robe of bones on the registered undead
   registry, the chime of interruption), the instrument slice (the horns, pipes, drums, harp, gems,
   eversmoking bottle, and robe of scintillating colors on the command-word machine's pools), and
   the storage-and-scrying slice (glove of storing, blessed book, sustaining spoon, medallion of
   thoughts, helm of telepathy, mirror of mental prowess), and the oddball slice (the talisman of
   the sphere flip, the chaos diamond, gauntlet of rust, gloves of arrow snaring, hand of the mage,
   helm of underwater action, orb of storms, iron bands, rope of entanglement, scarab golembane,
   phylacteries, periapt, titans, shackles, bracelet of friends, deck of illusions), and the
   wearable slice (the monk's belt, the archery bracers, the darkskull, the druid's vestment, the
   hand of glory, the ring gates, the eyes of charming/doom/petrification, the cloak of
   etherealness, the lyre of building, the mask of the skull), and the big-machine slice (the iron
   flask, the cube of force, the mirror of life trapping, the robe of stars, the helm of brilliance,
   the mirror of opposition, the cubic gate, the cube of frost resistance, the well of many worlds,
   the apparatus of the crab), and the artifacts' first slice (the book of infinite spells, the deck
   of many things, the orbs of dragonkind, the saint's mace, the Shadowstaff, the shield of the
   sun), and the second slice (the staff of the magi, the hammer of thunderbolts, the three
   talismans, the philosopher's stone, the Moaning Diamond). The remaining reference-only item tail
   is exactly the three wondrous recorded stays (the flagged 6-ft-by-9-ft carpet row, universal
   solvent, the unguent of timelessness) — every item family's recorded design need is now typed
   through the 2026-12-06. The feat tail began the same day under the owner's rulings (creation
   feats first, new machines where needed, machine-consumed flips carry pointers): the eight
   item-creation feats type on the crafting-job machinery and the new item-creation jobs
   (tools/item_creation_jobs.py), whose potion/scroll/wand quotes follow the feats' verbatim
   formulas and whose rod/staff/ ring/wondrous quotes join the accessory and wondrous tables' own
   rows (484 priced items); the audit's feat count now tracks automation=='reference'. The second
   feat slice flipped the twenty-four machine-consumed feats (metamagic x10, weapon/armor/shield
   proficiencies x8, improved-critical, rapid-reload, spell-mastery, familiar-spell,
   improved-spell-capacity, spell-knowledge) to machine pointers via tools/feat_machines.py —
   simple-weapon-proficiency now carries the grant stamp its prose states — leaving the sheet-facing
   families for their slices. The third feat slice landed the opposed maneuver machines
   (tools/combat_maneuvers.py): bull rush, disarm, feint, grapple, overrun, sunder, and trip resolve
   from caller-rolled d20s over confirmed facts, consuming the eight Improved feats' maneuverGrant
   and unarmedStrikeGrant stamps). The ranged, mounted, and attack-trade slices landed the ranged
   plan machines (tools/ranged_attacks.py), the mounted encounter machines, and the declared-trade
   machines (tools/attack_trades.py) alongside the existing two-weapon and shield-bash machinery.
   The final slice rode feat_oddballs' table machines (track and leadership parse their tables from
   the feats' own prose) plus in-place extensions and three pointers onto machinery that already
   consumed them — the transcription is complete and the tail reads 0 of 127. The feat bugcheck
   sweep now follows: re-probe every typed feat machine end to end (selection gates, grants, stamps,
   sheet consumption, stacking and redundancy), rather than trusting each slice's own tests.
   machines, the rings family included), tracked with canon text in
   [`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md); no open design need remains in the tail — what stays
   reference-only does so on deliberate recorded reasons (the flagged 6-ft-by-9-ft carpet — a known
   mistake for this edition, per the owner's ruling — the caller-gated bracers, the flask and
   unguent consumption questions, the petrification gaze, and the artifacts' deliberate profiles).
   Every spell is typed (611 of 611); feat all 127 feats are typed (candidate (b) is exhausted for
   feats); the bugcheck sweep found no engine defects — pick a frequently used family, not by raw
   missing counts. These are candidates, not a request to implement all at once. Existing
   source-backed mechanics and deliberate manual boundaries remain in place.
   [Work options](#what-to-tackle-next) ·
   [Item boundaries](#assurance-what-is-deliberately-not-implemented) ·
   [Later sources](pending-rules.md#later-source-additions-intelligent-cursed-artifact-and-epic-magic-items).

2. **Alternate Paladin mount progression and balance — deferred.** Any mount-flagged creature is a
   candidate with DM permission (standard choices retain their existing status). Newly added
   alternatives without a confirmed advancement profile retain base statistics with a review flag.
   Later, supply or approve specific progression/balance rules; do not infer a profile now.
   Additional class contributions to companion advancement are a separate future question, not an
   assumed rule.
   [Details](#animal-followers-companions-paladin-mounts-familiars-as-mounts-purchased-beasts).

3. **Giant wasp mount eligibility — deferred.** Its supplied speed is land 20 ft., fly 60 ft.
   (good). Intelligence and training details are absent; it remains in the creature catalog but is
   **not** a mount candidate. Reconsider eligibility only when those details or a source are
   supplied. [Details](#creature-links-training-and-mounts).

4. **Large monstrous spider — deferred.** The known climb speed and silk rules do not establish
   rider suitability, carrying limits, or training/control. The user found no further details; do
   not invent them. Revisit when a source or specific ruling is available.
   [Details](#spellcasting-integration-audit).

5. **Unusual harness and body-plan fit — deferred.** Unusual barding is already required to be
   bespoke for the individual creature; same size alone does not establish fit. Broader harness,
   draft-barding and body-plan classification is pinned for later, not an invitation to assume
   interchangeability. [Details](#open-creature-and-mounted-action-work).

6. ~~**Mount footwear equipment relation**~~ — **resolved 2026-12-06: a general mount-slot
   relation.** The ruling went past footwear: the slot catalog gains mount/vehicle slots (`hooves`,
   `barding`, `saddle`, `bridle`, `harness`, `yoke`, `vehicle`), each claimable only by an actor
   recorded as a mount in the ledger (the saddlebags precedent generalized). The corpus tack stamps
   onto it (saddles and saddlebags on `saddle`, the bit & bridle on `bridle`, the yoke on `yoke`,
   the pulled vehicles on `vehicle`); the `hooves` and `barding` slots exist for the magic footwear
   and future barding composition. The horseshoes of speed (+30 ft enhancement to the mount's base
   land speed) and horseshoes of a zephyr (no-touch travel ~4 inches above a roughly horizontal
   surface, no tracks) type on `hooves` with caller-applied world statistics (mounts are world
   state). The 2026-12-06 flight/glamer typings (wings of flying, hat of disguise) rode the
   established at-will precedent and needed no such relation. The same day, the audit question of a
   +8 bonus on ability checks closed: no such row exists in the source corpus, so the sheet's
   generic `ability-check` op stays generic with no source row to pin.

### Flight source detail and resolved interactions

`SPELLBOOK.txt` states:

| Spell               | Movement                                                                                                                                                                                                                                      | End, dispel, antimagic                                                                                                             |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **Fly**             | Fly 60 ft. (40 ft. in medium/heavy armor or with medium/heavy load), good maneuverability; ascend half speed, descend double, charge but not run. Maximum load plus armor aloft. Duration 1 min./level.                                       | On expiration or dispel, descend 60 ft./round for 1d6 rounds, then fall if still aloft; no slow descent when negated by antimagic. |
| **Overland Flight** | Fly 40 ft. (30 ft. in medium/heavy armor or with medium/heavy load), average maneuverability. Inherits Fly except as stated; permits long-distance hustling without nonlethal damage, not forced-march checks. Duration 1 hour/level.         | Inherits Fly's expiration, dispel and antimagic behavior.                                                                          |
| **Air Walk**        | Walk on air at normal speed; ascend/descend at 45° maximum and half normal speed. Wind at 21+ mph moves the walker 5 ft. per 5 mph at the end of each turn. A mount needs the specific one-week DC 25 training trick. Duration 10 min./level. | Same 60 ft./round, 1d6-round slow descent on expiration/dispel; not under antimagic.                                               |

The campaign ruling keeps natural flight, Fly, Overland Flight and Air Walk as separate selectable
modes, never adding their speeds. Haste applies to each mode with its ordinary doubling cap. When an
effect ends, another still-usable mode may prevent descent or falling; antimagic suppresses magical
alternatives. `aerialModesById` records each mode independently, and `resolve_aerial_end` exposes
alternate-mode selection or the source's descent/fall procedure. The caller confirms usable natural
flight, load, airborne circumstances and the slow-descent die; no reaction is chosen automatically.
A speed enhancement is applied before armor/load reduction. The spell's specific unenhanced rate
takes precedence; enhanced rates use the approved campaign reduction. Creature source speed overlays
still need baseline confirmation; trajectory, wind, training and damage rolls remain table-resolved.

### Resolved rulings from the previous queue

Dodge stacks; circumstance stacks by distinct source. Pinned has effective Dex 0, –4 melee AC
against non-pinners and +4 circumstance to resist the pinner's disarm, but is not helpless.
Critical-immune creatures cannot receive a coup de grace. Speed enhancements precede reductions; for
rates not covered by a specific source, the approved campaign table/formula uses two-thirds rounded
up to 5 ft., never increasing speed. It covers armor, load, barding and Fly-family spell modes. Feat
prerequisites use baseline scores. Fortification is confirmed as 25/75/100% solely to negate
critical/sneak-attack extra damage. A spontaneous Quicken rod retains increased casting time but
does not provoke; it remains subject to the existing once-per-round Quicken limit. Unusual barding
is bespoke. The eagle's training, prices and loads and the wasp/hippogriff flight speeds have been
entered; the wasp's mount eligibility is deferred. The spells-per-day 0-versus-dash distinction and
the bonus-spell table are now verified against the class tables and the SRD, and slot consumption
reads the corpus table (`bonus_spell_ladder`) rather than an inline formula.

### Current state: core ownership review

The current working tree contains generated `dnd-core.json` plus its generators, helpers, tests and
documentation; these are not a claim that every source rule is automated. The source/structural
audits report no findings and the current suite passes the verification checks below. The detailed
sections below preserve historical evidence; this section describes the present ownership of the
recent decisions.

- Bonus stacking is owned by `mechanics.bonusTypesById`; character and creature resolvers read its
  stacking metadata. Pinned and coup de grace are in the condition mechanics; the coup itself still
  has no automatic resolver.
- `feats.prerequisitePolicy` states the baseline-only contract. Core-aware selection and level-loss
  paths consume it; legacy callers using only `byId` still have the documented baseline-only
  fallback.
- `mechanics.tacticalGroundMovement.speedAdjustment` records the ordering and campaign fallback in
  `fallbackReduction`, including the 5–100 ft. table, formula and source reference. Specific armor,
  load, barding and spell tables take precedence. After enhancement, unlisted rates use two-thirds
  rounded up to 5 ft. (never an increase); simultaneous armor/load reductions do not stack.
- Quicken's prepared/spontaneous and rod policy is in `magic.metamagicByFeatId.quicken-spell`;
  fortification profiles identify both the confirmed percentage and the limited
  critical/sneak-attack outcome.
- `mechanics.aerialMovement.spellModeInteraction` owns the campaign interaction policy; each flight
  spell owns its own speed and ending fields. The end helper reads the ended effect's core policy.
  Events, choices, altitude and rolls stay in encounter/caller state. Creature source speed
  baselines remain review items.
- `mechanics.mountedCombat.bardingFitPolicy`, each creature's `mountProfile`, and
  `companions.paladinMountService.alternateCandidates` expose the current barding and Paladin
  rulings. Existing ordinary/unusual classification is a provisional per-creature profile, not a
  completed body-plan fit system; additional advancement and balance remain deferred.
- Projection tooltips now link the aerial interaction, flight-end, baseline-feat and barding-fit
  policies; spell-casting tooltips expose the Quicken rod note.
- Class-ability data corrections live in `organize_core`'s anchor-keyed tables (levels, states,
  bonus types, row replacements) plus typed additions, guarded by the `audit_core` drift checks
  (`classAbilityEffectLevelDrift`, `classAbilityEffectLevelBeyondGained`,
  `classAbilityBonusTypeExcerptDrift`, `classAbilityCheckTargetedBonusDrift`,
  `classAbilityPostRageStateDrift`, `bonusSpellTableFormulaDrift`) and pinned by
  `tools/test_class_ability_corrections.py`; the 2026-12-03 base-class sweep verified all 11 base
  classes. Notable ownership: cleric turning's Knowledge (religion) synergy is a typed check row
  matching the `knowledge-religion-to-turning-checks` rule; monk fast movement, wholeness of body
  and still mind (+2 Will vs enchantment) are typed, and still mind feeds `class_sheet_modifiers`;
  fighter/wizard bonus-feat and barbarian damage-reduction ladders replace generic grant rows.
- Bonus spells read the corpus: `slot_budget` consumes the `ability-modifiers-and-bonus-spells`
  rule's table through `bonus_spell_ladder` — a 0 cell casts only bonus spells, a dash grants no
  slots of that level at all, domain slots never take bonus spells — with the epic extension above
  9th level anchored to EPIC FEATS.txt.
- Prestige entry is enforced at the recorded class choice (`prestigeAdmissionResult`); languages are
  tracked by source with the barbarian literacy purchase; rage and bardic music expose
  `rage_profile`/`bardic_music_profile` through `derive_sheet`. The 2026-12-03 prestige and epic
  sweeps verified all 14 prestige and 11 epic classes against their local prose and typed the
  missing rows (dwarven-defender stance entries and dodge ladder, poison saves, canny defense,
  enhance-arrow ladder, hierophant/archmage 2/day spell-like abilities, epic-monk enhancement
  speed), pinned by `tools/test_prestige_epic_abilities.py`. The defensive-stance consumer now
  exists: `defensive_stance_profile`/`defensive_stance_sheet_effects` mirror the rage machinery
  (untyped Strength/Constitution while stanced, resistance saves, dodge AC, winded penalty after)
  and thread through `class_sheet_modifiers(defensive_stance=...)` and `derive_sheet`. The
  expenditure-driven one-shot family is wired: `true strike` (+20 insight on the next attack roll,
  before the end of the next round, ignoring concealment miss chance) and `guidance` (+1 competence
  on one caller-chosen attack roll, save or skill check; "1 minute or until discharged") carry
  `one-shot` adjudicate-mode rows consumed via `consume_one_shot`, never standing sheet modifiers,
  pinned by `tools/test_one_shot_effects.py`. The derived sheet now exposes `hitPoints` — the
  threaded rolled maximum (HP rolls stay caller facts, from the character record), the temporary
  maximum from active rage/stance Constitution gains (`temporary-max-hit-points`, reported
  separately because the defensive-stance prose says these extra points are not lost first the way
  temporary hit points are), the remaining spell temp-HP pools (threaded via
  `effect_state.current_temporary_hp`), and their sum as `effective`. Stunning Fist joined the
  declared-per-day family: a typed `stunning-attack` row (DC 10 + 1/2 character level + Wis,
  cannot-stun creature list, declaration before the attack roll) and `stunning_fist_profile` — monk
  uses per day equal monk level plus one per four other-class levels, any other character one per
  four character levels — with consumption caller-tracked like rage uses, pinned by
  `tools/test_stunning_fist.py`. Natural-attack roster lines carry computed sheet numbers beside
  their source-printed values (`attackBonusTotal`, `damageBonus`), and magic fang / greater magic
  fang raise them through `natural-weapon-enhancement` rows (single-attack or all-attacks, choices
  persisted and validated at application, never stacking), pinned by `tools/test_magic_fang.py`.
  Dice-based ability damage and curses are wired: ray of enfeeblement and touch of idiocy persist
  their application-time die on the cast instance (`rolled`, shared per `rollGroup`) and floor the
  scores at 1 via `floorScore` penalty rows; bestow curse is permanent until removed with its three
  forms choice-gated on the persisted curse (`cannotBeDispelled`, remove curse dispels the instance,
  break enchantment adjudicates its caster level check); poison and contagion deliver true ability
  damage through `tools/ability_damage.py` into the same ledgers the cures clear, with disease
  saves, recovery counts, the slimy-doom drain rider and the blinding-sickness blindness rider
  transcribed from SPECIAL ABILITIES.txt, pinned by `tools/test_ability_damage.py` (the filth fever
  damage line in the corpus is now typed as two ability components like its sibling diseases). The
  condition spells joined them: cause fear, doom, blindness/deafness and fear carry
  `condition-delivery` rows and `tools/condition_spells.py` attaches the save outcome's typed
  condition instance with its canon duration (1d4 rounds, minute per caster level, round per caster
  level, or the chosen permanent blindness/deafness), pinned by `tools/test_condition_spells.py` —
  completing the four spell/feat-family clusters named for this pass. The spell-immunity selection
  family joined them: spell immunity and greater spell immunity persist per-spell selections on the
  cast instance (`spell_defenses.spell_immunity_profile` validates count, uniqueness and the
  4th/8th-level ceiling by each spell's lowest listed level), only one immunity spell can be active
  at a time (`exclusiveGroup`), and `blocks_effect` now answers unbeatable spell resistance for
  warded spells plus the globe's level-based exclusion, pinned by `tools/test_spell_defenses.py`.
  The defensive-concealment family joined them: blur, displacement, entropic shield and obscuring
  mist carry `defensive-concealment` adjudicate rows and `defensive_concealment` resolves one
  identified attack to the highest applicable miss-chance percent (never stacking), with blur's
  true-seeing-only suppression, displacement's targetable-normally note, entropic shield's
  ranged-only deflection and the mist's distance bands and dispersal data on the rows, pinned by
  `tools/test_concealment.py`. Shillelagh's damage part joined them: a `weapon-size-remap` row
  beside its +1 enhancement and `weapon_size_remap` walking the targeted instance's dice through the
  corpus size-damage ladder (Small 1d8, Medium 2d6, Large 3d6 per the prose; quarterstaff ends remap
  independently), pinned by `tools/test_shillelagh.py`. Align weapon and bless weapon joined them as
  attacker-side grants: `weapon_alignment_grants` resolves one instance's effective alignment tags
  plus bless weapon's conditional +1-for-bypass and evil-foes critical auto-confirmation, pinned by
  `tools/test_weapon_alignment.py`. The polymorph/form stack family completed the list: righteous
  might's size change shares the enlarge/reduce `magical-size-change` exclusion group (magical size
  effects no longer stack), iron body's resistances and penalties, Tenser's combat stack with its
  BAB override and spellcasting block, and alter self through `polymorph_forms.alter_self_profile`,
  pinned by `tools/test_polymorph_forms.py`.

### Optional policy changes — no answer required to keep current behavior

- **Familiar/companion defaults:** keep source-specific presence, distance and contact requirements;
  leave unsourced benefits off until confirmed. Decide only if you want an override, not a new
  global proximity radius.
- **Replacement and concurrent work:** keep unrecorded statistics unknown,
  preserve/suppress/reactivate recorded choices with progression, and do not transfer an individual
  creature's gear, damage, training or choices to its replacement. Count rider/tack/cargo once and
  subtract carried weight from pulling capacity; ordinary riding may coexist with pulling, combat
  riding may not. Decide only on exceptions. [Details](#current-defaults-and-exceptions).
- **Domain balance:** keep the chosen alignment restrictions and 22 ungated domains, or request a
  flatter distribution by changing specific requirements. Existing alignment and deity rulings are
  already recorded, not awaiting approval.
  [Details](#domains-alignment-prerequisites-and-cleric-selection-2026-12-01).
- **Leaving dropped items behind:** keep the current sheet choice or restrict it to the DM;
  automatic expiry was already rejected. [Decision log](pending-rules.md).
- **Wizard books:** the existing explicit table rule requires an accessible book containing the
  spell, including _read magic_ and mastered spells. No new decision is needed unless you want to
  revisit that rule.

### Confirm as cases arise, rather than setting a global rule now

- Creature source baselines and play facts: source-applied feat targets and secondary
  attacks/penalties, typed bonus breakdowns, attack abilities, skill ranks and totals, bonus-HD
  choices and prerequisites, HP rolls, training, physical capabilities, and unusual attacks; missing
  facts stay pending.
- Particular mount/rider pairings, alternate or Improved Familiar candidates, fitting exceptions,
  saddles, training and control; Paladin special-mount bonus-HD choices; and any location, range or
  contact required for familiar benefits.
- Spell component alternatives, variable prices, accessible books and named foci, eligible Spell
  Knowledge source lists where levels differ, and the Cleric's conversion authorization.
- Encounter facts and one-off judgments: same-source overlap, map positions, terrain, reach,
  cover/concealment, opportunity triggers, targeting, saves, spell resistance, injury interruptions,
  mounted actions and unusual damage or movement. Unsupported automation is not itself a request for
  a new house rule.

## What to tackle next

The following are implementation suggestions, not additional decisions.

| Priority                              | Finding                                                                                                                                                                                                         | Next step                                                                                                                                                                    |
| ------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Medium — transformations**          | Regular claw routines and the two extra claws on a confirmed pounce now share a weapon type. The embedded template catalogue does not automate full template or form application.                               | Extend lycanthropy and undead separately; see [template design](template-design.md).                                                                                         |
| **Medium — targeted effect coverage** | Many spells and feats lack entries in the checked effect catalogs. That does not mean every one needs automation: targeting, forced behavior, and other non-sheet effects may deliberately stay with the table. | Pick a frequently used spell or feat family and compare the source to its sheet and encounter behavior before adding effects. Do not prioritize by raw missing counts alone. |

**Prior focus: the reference-only item tail, by grouped need.** Timing, activation and discovery are
connected: command-word and use-activated items are timed, the identification chain runs, the
campaign clock owns durations, and the summon/container/cursed/artifact machines run their
transactions. The remaining work is the 155-entry tail in [`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md)
— each entry carries its canon text and a per-family stay note; group them by the machinery they
need (the list in decision 1) rather than treating a catalogue entry as an automatic grant. See
[ITEM-SYSTEM-AUDIT](ITEM-SYSTEM-AUDIT.md) and
[DM loot integration](integration-guide.md#dm-loot-and-concealed-item-identities).

**~~Pinned by the user (2026-12-03): audit the item system before extending the magical items list
fully~~** — done 2026-12-03, scope widened by the user to the whole item system with the
magical-item creation→inventory flow receiving extra attention. See
[ITEM-SYSTEM-AUDIT.md](ITEM-SYSTEM-AUDIT.md). Verdict: thorough and extensible; the
compose→register→equip→project loop was verified live end to end (including the silver –1 damage
cancelling the +1 enhancement damage, keen's threat doubling, and the magic/silver bypass tags), and
the named follow-ups landed: the crafting-job engine honors every typed and source-anchored
parameter, and composed-loot sale pricing rides the recorded market value
([HISTORY.md](HISTORY.md)). The gate on extending the magical items list is satisfied — proceed by
the typed-family recipe; the reference-only remainder is tracked in
[`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md).

Focused-audit candidates, ordered by how much the recent work has already paid their setup cost —
each would reuse the sweep pattern of correction tables, drift guards and pinned tests:

| Candidate                        | Why now                                                                                                                                                                                                       |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ~~Prestige-class ability sweep~~ | **Done 2026-12-03** — all 14 prestige classes verified against their prose; see the [dated subsection](#prestige-and-epic-class-ability-sweep-2026-12-03).                                                    |
| ~~Epic class ability sweep~~     | **Done 2026-12-03** — all 11 epic classes verified; epic ladders reach level 30 and caps are recorded.                                                                                                        |
| ~~Racial trait sweep~~           | **Done 2026-12-04** — all 163 traits across 15 races verified against their prose; see the [dated subsection](#racial-trait-sweep-2026-12-04).                                                                |
| ~~Spell and feat families~~      | **Done 2026-12-04** — all 101 typed spell effects and 36 typed feat effects verified against their prose; see the [dated subsection](#spell-and-feat-families-audit-2026-12-04).                              |
| ~~Item timing and discovery~~    | **Done 2026-12-04** — every activation-timing policy, the identification chain, and `mechanics.timing` verified against their prose; see the [dated subsection](#item-timing-and-discovery-audit-2026-12-04). |

## Core data consolidation before expanding creature sheets

The consolidation is implemented. Keep source prose and explicit overrides even when mechanical
consumers share a single typed field.

| Area                             | Canonical data and consumer lookup                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Creature and race size**       | Regular and Improved Familiar creature records use `sizeId` against `mechanics.sizeCategoriesById`. Races store explicit size once; `race_size_id` follows inheritance when absent (Drow inherits Medium from Elf). Classification and stat blocks remain source/display text.                                                                                                                                                                                                                                                                                                    |
| **Purchase, training, capacity** | Pack links reference creature and purchase IDs. Explicit capacity lives on the creature and is shared by mounted and vehicle load helpers. A purchase or acquisition stores only `trainingPurposeId`; `acquisition_training` instantiates the purpose's tricks for the individual. Light horse, heavy horse, and pony share their ordinary definitions across purchase, draft, and class packages. Hawk, owl, badger, Medium viper, and crocodile use shared base definitions with separate acquisition options where required. Distinct base variants keep separate definitions. |
| **Saddle fit**                   | Required saddle size defaults to the current creature size. A confirmed fitting exception can override it; actual saddle size and standard/exotic family still have to match.                                                                                                                                                                                                                                                                                                                                                                                                     |
| **Conditions**                   | Each condition carries its mechanics once. `condition_policies` builds the ID lookup used by sheet, encounter and component consumers.                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Spellcasting**                 | Classes own track tradition, mode and spell list. `magic.castingPoliciesByClassId` contains additional behavior; `casting_profile` assembles it with the class track and derives domain support from progression.                                                                                                                                                                                                                                                                                                                                                                 |

## Creature links, training, and mounts

These roles overlap, but they do not grant the same things. A creature's base statistics and current
HP, gear, load, and conditions belong to its instance. Companion, familiar, and special-mount
advancement depends on the qualifying class relationship. Pulling a vehicle or carrying a rider is a
separate assignment; neither grants advancement. Do not infer training, suitability as a mount, or
permission to stack advancement just because a creature appears in more than one source list.

### Implemented coverage

- The rider sheet now references a linked creature instance rather than building a second mount. The
  same entry carries its original Druid/Ranger companion, Wizard/Sorcerer familiar, or purchased
  working-beast package. Ranger 4 grants access on its own; half Ranger level contributes at any
  Ranger level once the feature is available through Druid or Ranger. Purchased working beasts have
  a base sheet; riding does not activate class advancement. The three war-mount purchase items link
  to the typed base sheets in `WAR MOUNTS.txt` and seed combat-riding training. A linked
  special-mount acquisition separately applies the Paladin package.
- The mounted projection checks relative size, confirmed suitability, carried weight and fitted
  saddles. It exposes Ride modifiers, the combat-control DC, and confirmed charge/lance damage
  metadata without executing a mounted action. Confirm unusual saddle fit. The training-choice
  preview uses the same prerequisites as the training planner and reports known, available, blocked,
  and needs-review choices. Completing Handle Animal training updates the creature's own training
  state; combat readiness is not inferred from owning a saddle.
- The generated core exposes 24 source-priced barding profiles, keyed by armor and mount size. The
  mounted projection applies weight, listed speed reductions, flight and running restrictions, and
  barding AC where a base AC is available. Normal saddlebags hold at most the mount's light load;
  their contents, the gear itself, barding, and rider all still count toward total carried load.

The unusual mount definitions retain their supplied stat blocks, natural weapons, and any listed
flying movement. Griffon, pegasus, and giant owl carry source-backed exotic saddle requirements and
a friendly-attitude, DC 25, six-week combat-riding workflow. Griffon rake projects as two extra
claws on a confirmed pounce. The giant eagle has confirmed friendly-attitude training (six weeks, DC
25), exotic saddle, prices and load limits. The giant wasp has fly 60 ft. (good), but is not a mount
candidate until its absent Intelligence and training are addressed.

Encounter helpers now distinguish a projected pairing from an active mount. They spend
mount/dismount actions, track the current rider and mount, apply combat control, spend the mount's
movement budget on the rider's initiative, and prepare mounted attacks or fall outcomes from
confirmed inputs. The active mount does not also take an independent initiative turn.

### Open creature and mounted-action work

| Area                                 | What remains                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Mount definitions and fit**        | Paladin calling, dismissal, death and recovery state are implemented; individual special abilities and bonus-HD choices remain incomplete. Listed standard and earlier approval-tier choices with typed profiles can project advancement; newly allowed alternatives require DM approval and retain base statistics pending an advancement/balance profile. Flying and non-quadrupedal mounts use exotic saddles under the campaign rule. Unusual barding is bespoke to the creature; broader body-plan and harness fit is deferred.                                                                                        |
| **Load and movement**                | Mounted flight is constrained to light load; medium and heavy barding also block flight. Tactical aerial paths, stalls, dives, and flight-feat action sequencing are not resolved automatically. Unlisted barding and encumbrance rates use the approved campaign fallback; missing base speeds still need confirmation. Draft links reuse sourced pack-animal instances and project vehicle loads and Work commands. Ordinary riding or a pack saddle can coexist with draft work; combat riding cannot. Carrying reduces pulling capacity pound for pound. Draft barding and unusual harness fit still need adjudication. |
| **Mounted encounter actions**        | Mounted spell timing, mounted feat exceptions, and unconscious-rider seat checks are not resolved. Map geometry, reach, ranged attack timing during movement, and terrain still need table input. Verify damage multiplier interactions when adding Spirited Charge.                                                                                                                                                                                                                                                                                                                                                        |
| **Advancement and familiar effects** | Animal companions project recorded bonus-HD skill and feat allocations and permanent bonus trick choices. Creature-specific class skill lists, baseline ranks, feat prerequisites, and unusual attack routines still need confirmation. Familiar master benefits and confirmed rank comparison are supported with explicit context; Paladin special-mount bonus-HD choices remain open. Druid and half Ranger levels combine automatically once either class grants access for the one animal companion. Additional class sources would need an explicit contribution rule.                                                 |

### Confirmed creature and mounted combat rulings

Use one creature instance, one sheet calculation, and separate links for ownership, advancement,
training, riding, and draft work. An animal does not get a second HP pool, inventory, or set of
bonuses when it takes on a second job.

| Area                   | Confirmed ruling                                                                                                                                                                                                                                                                                                                                                       |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Advancement**        | The creature uses the advancement package inherited from how it was gained. Ordinary riding and draft work do not change or add a package. Combine class levels only where the source for that package allows it.                                                                                                                                                      |
| **Riding suitability** | A mount must be at least one size category larger than its rider and have enough carrying capacity for the rider and all worn and carried inventory. Include the mount's tack and other carried cargo in its total load. Size and capacity are necessary, not proof of suitable anatomy. For an otherwise possible but ill-suited pairing, apply –5 on Ride checks.    |
| **Starting training**  | Creatures generally sold as riding animals start riding-trained. War ponies and warhorses start combat-riding-trained, as do riding dogs under the existing source rule. Paladin special mounts start combat-trained under the campaign rule. Seed these from the acquisition definition; do not infer training for a wild or work-only animal from its species alone. |
| **Mounted combat**     | The mounted lance charge multiplier applies to a charge on any mount, not only a horse. Ordinary riding training does not waive the check to control a non-combat-trained mount in battle.                                                                                                                                                                             |

### Saddle fit and Ride effects

Each potential mount definition needs a source-backed or DM-confirmed **saddle size** and **fit
family**: standard `Saddle` or `Saddle, Exotic` (see `MUNDANE ITEMS.txt`). Fit belongs to the
mount's current body, not the rider or the advancement package. Define fit separately from saddle
purpose, and use the same three purposes for both families. The campaign assigns exotic saddles to
flying and non-quadrupedal mounts; ordinary ground quadrupeds use standard tack unless the creature
entry requires exotic tack. Leave unclassified fit for confirmation. The rider sheet should only
apply saddle benefits for a fitted saddle that supports a rider.

| Saddle purpose | Sheet and encounter effects                                                                                                                                                                                      |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Military**   | Supports a rider. Grants +2 circumstance on Ride checks to stay in the saddle, not on all Ride checks. If the rider is knocked unconscious, they have a 75% chance to stay mounted; the table supplies the roll. |
| **Pack**       | Carries gear, not a rider. It does not increase the mount's carrying capacity or count as a riding saddle. Include the saddle itself in carried load.                                                            |
| **Riding**     | Supports a rider and uses the normal 50% chance to stay in the saddle when knocked unconscious. No military-saddle bonus.                                                                                        |

**Bareback:** Apply –5 on Ride checks without a fitted rider-supporting saddle (`SKILLS.txt`). Keep
that penalty separate from the ill-suited-mount penalty. A creature wearing a pack saddle cannot be
ridden, including bareback. Retain the mounted fall rules in `SPECIAL ATTACKS.txt` for encounter
adjudication.

### Current defaults and exceptions

These are the existing defaults, not pending approvals. Confirm facts as needed in play; only an
exception or policy change requires a new decision.

| Area                                           | Current default                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Master-side benefits and presence**          | Confirm presence, distance, contact, or availability separately as each familiar or companion rule requires; a saved link alone is not proof. For unsourced cases, leave benefits off until confirmed. Confirm only any house-rule overrides to those source requirements, not a new global proximity radius.                                                                                                                                                                                               |
| **Missing statistics and replacement choices** | Keep unavailable base ranks, saves, HD rolls, or training facts explicitly unknown; don't reverse-engineer ranks from a listed total or invent choices. Record companion bonus-HD choices once and suppress/reactivate them as master progression changes. If a companion, familiar, or special mount is replaced, its individual gear, training, choices, and damage do not transfer to the new creature. Only source-defined master benefits or restrictions carry over. Confirm any exceptions you want. |
| **Load and concurrent assignments**            | Count a rider, tack, packs, and carried cargo once against the creature's carrying limit and subtract that weight from pulling capacity. Ordinary riding may coexist with pulling; actual combat riding may not, regardless of training.                                                                                                                                                                                                                                                                    |

## Current coverage

- The structural audit finds no missing IDs from the `RULES.txt` index and no errors in its checked
  references or adjudication text fields.
- The source audit compares spell summaries and descriptions, condition descriptions, and feat
  bodies against source blocks. It checks race traits, class abilities, and special-ability
  paragraphs against their source files. It does not verify every numeric rule or parser against
  every source.
- **Typed spell effects are complete; feat effects are partial.** The structural audit counts 0 of
  611 spells without typed effects (the registry is fully covered; the shadow-family "See text" rows
  and the two wish rows stay adjudicate-only by design) and 85 of 127 feats without typed effects
  (42 feats carry typed effects). Recently wired common buffs: divine power (+6 enhancement Str and
  uncapped 1 temp HP/CL; its "BAB equals character level" and turn-undead-as-cleric-2x remain
  reference-only), expeditious retreat and longstrider (land-speed enhancement), jump
  (caster-level-stepped Jump bonus), prayer (luck bonuses to allies, –1 to foes, split by a
  caller-supplied `allegiance` context), and rage (a concentration-duration buff: `+2` morale
  Str/Con, `+1` morale Will, `–2` AC). `duration_timing` now reads "Concentration + X/level" as a
  real duration with a `maintenance: concentration` flag rather than a concentration-only kind,
  which unblocks rage and other concentration buffs (lullaby, wall of fire, veil, mirage arcana,
  calm emotions, the detect-X family, implosion). Equipment-targeting spells raise the targeted item
  instance's intrinsic enhancement through a dedicated `equipment-enhancement` effect (resolved by
  `equipment_enhancement_total`, highest-same-type against the item's own bonus and masterwork,
  never a global sheet modifier): magic weapon (+1 weapon), greater magic weapon (+1/four caster
  levels, max +5), magic vestment (+1/four caster levels on armor or shield, max +5), and shillelagh
  (+1 club or quarterstaff; its "deals damage as if two size categories larger" shift stays
  reference-only). SPELLBOOK.txt has no "Magic Vestment, Greater" entry, so that spell stays
  reference-only. Defensive-rating spells now reach the sheet through typed ops folded into the same
  ratings gear traits use: resist energy (`energy-resistance`, one caller-confirmed `energyType` per
  casting, 10/20 at 7th/30 at 11th), spell resistance (`spell-resistance`, SR 12 + caster level),
  stoneskin and protection from arrows (`damage-reduction`, DR 10/adamantine and DR 10/magic vs
  ranged respectively; each row carries its `bypassAnyOf` clauses and the arrows ward carries
  `attackKinds`); the 10-points-per-caster-level discharge pools are caller-tracked, like protection
  from energy's absorb pool. Keen edge (`equipment-threat-range`) doubles one weapon instance's
  threat range, piercing or slashing only, never stacking with other doublings. Movement, senses,
  and environmental spells are typed with the same folds the item vocabulary uses: spider climb
  (`climb-movement`, climb speed 20 with the hands-free rule and the no-Climb-checks/no-run facts)
  and levitate (`levitation`, 20 ft. per round vertical-only with the growing attack-instability
  penalty) join the sheet's speed block like natural modes — a granted climb speed earns the
  existing +8 racial Climb bonus — while true seeing (`senses`, trueSeeingFt 120 with the
  through-darkness/illusions/ethereal facts) and see invisibility (seeInvisible) join the senses
  record, and water breathing and endure elements ride the `adaptation` fold the pearl of the
  sirines established (comfort band –50 to 140 °F, equipment protected, no Fortitude saves). The
  caller-adjudicated spell records land beside them with `applicationMode: adjudicate` — never sheet
  numbers: nondetection (`divination-defense`, caster-level DC 11 + ward level, or 15 + own for
  self/possessed items), dimensional anchor (`blocks-extradimensional-travel`, ranged touch, no
  save, the transcribed barred list, gate/teleportation-circle prevention), scrying
  (`scrying-sensor` with the knowledge/connection save-modifier tables, +5 other plane, sensor
  facts, the 24-hour lockout, and the learn/return/break counter-tasks), grease (`slippery-surface`,
  both surface and item modes), and teleport (`teleport-travel` carrying the transcribed d% arrival
  table with the false-destination 1d20+80 roll and mishap rules). Morale swings: good hope (+2
  morale attack/damage/saves/checks) and crushing despair (–2) counter and dispel each other. The
  magic circle family mirrors its protection spell's deflection/resistance numbers gated on
  `sourceAlignmentTag`; protection from spells is a +8 resistance save bonus gated on `saveAgainst`
  of spell or spell-like ability. Selections a caller must confirm (energy type, targeted item
  instance) are persisted on the spell instance (`choices`, `itemInstanceId`) and fail closed to
  zero. All 127 feats have selection metadata. Those counts do not measure every implementation:
  some mechanics live in casting plans, item profiles, or actor-state helpers.
- **Campaign ledger (DM layer):** `tools/campaign_ledger.py` (pinned by
  `tools/test_campaign_ledger.py`) owns the authoritative campaign state, separate from the player
  layer: roster, custody, grants with concealed identities, identification per SPECIFIC CURSED
  ITEMS.txt's convention (identify 1%/caster level on cursed items with the roll recorded failed or
  not; analyze dweomer with the confirmed save outcome; no failure chance invented for non-cursed
  identifies), record-only XP awards (advancement application stays caller-side), a day counter that
  never moves backwards, and an append-only rulings log with one monotonic entry counter, DM-side
  with the clock. Reveals are tracked per observer: the corpus reveals a spell's properties to its
  caster, so `identify_item` takes `observer_id` and `share_identification` widens the observer set
  cumulatively (a public reveal supersedes); the sharing decision is the DM's and the `reveals` log
  stays DM-side. The economy composes the ordinary flows and records every transaction:
  `purchase_for` funds from the shared purse and grants each unit to the buyer's custody, `sell_to`
  credits the standard merchant offer and transfers to the merchant, and `adjust_purses` records
  confirmed awards and expenses with a required reason — refusals match the standalone flows (no
  listed sale basis, insufficient funds). The ledger owns the campaign clock as the single time
  authority and the passage of time is a recorded DM grant, never automatic — and DM fiat decides
  only how much time has passed, never how long anything takes: rule-owned durations are inviolable,
  a grant covering less than an activity needs leaves it unfinished (interrupted activities resolve
  by their own rules), queued activation deadlines stop the grant, and combat resolves on the same
  clock (`open_encounter`/`advance_encounter_turn`/`close_encounter` wrappers; the fiat wrappers
  refuse while an encounter is active). `set_campaign_day` moves by fiat with a required reason,
  refusing while activations are queued or an encounter is open. `player_campaign_view` is the
  boundary; the tests pin that rulings, identification attempts, other members' awards, and
  concealed true identities never appear in it — and that the clock itself is outside any player:
  the view is an exact allowlist whose only time fact is the derived day, and every clock-moving
  operation runs on the ledger, refusing a player view fail-closed for a future multi-user
  deployment. The whole composition — grants, identification and sharing, the delayed augury, an
  encounter on the clock, the economy, crafting on granted days, a timed power, and the boundary —
  is pinned end to end by `tools/test_session_scenario.py`.
- **Item system:** The typed-family recipe has consumed the named-item sources: rings (28 of 35),
  rods (18 of 18 — the families closed with the 2026-12-06 remainder batch), wondrous powers, the
  summon family (figurines, stone horses, bags of tricks — the marble elephant alone stays reference
  for its monthly window), the container family (bags of holding, haversack, portable hole,
  efficient quiver with the bag/hole rupture pair), consumables, uniques, the specific cursed items
  (30 curseProfiles, trap transactions, the sphere's control machine, masquerade-aware loot), the
  intelligent-item rules (generation tables, ego, misalignment, dominance, consequences), all
  fifteen artifacts, and the artifact machines (deck, staff, hammer, book, talismans, orbs). The
  2026-12-06 flight/glamer typings brought The resolved mount-slot relation (2026-12-06:
  `hooves`/`barding`/`saddle`/`bridle`/ `harness`/`yoke`/`vehicle` slots, recorded-mount wearers
  only) brought the horseshoes pair in (footwear on `hooves`, caller-applied world statistics); the
  flight/glamer typings brought wings of flying (at-will fly at the CL 10th duration cap, 10
  minutes) and the hat of disguise (at-will disguise self at the CL 1st cap) — the flight-item slice
  resolved to those, and the 6-ft-by-9-ft carpet is flagged broken (2026-12-06: a known mistake for
  this edition). The 2026-12-06 prayer-beads slice typed the three strands (bead inventories, the
  activation machine, the reveal gate, per-bead daily windows, the once-ever summons bead) riding
  typed spells end to end; the resolved month convention (2026-12-06: 30 fixed days, `day//30`)
  brought the marble elephant in — fourteen summon machines now type. The 2026-12-06 vocabulary
  batch added the generic grant vocabulary (sustenance, regeneration, feat grants, caster-level
  bonuses, spell absorption with the burn-out clock, immunity with the web-movement exception,
  language grants, trait grants, wearer-race/tradition gates) and typed seven more ioun stones, the
  cloak of arachnida, the belt of dwarvenkind, the robe of the archmagi, and the five golem manuals.
  The 2026-12-06 ring/rod remainder batch closed both families: sixteen more rings on the family
  baseline (payload grants for the counterspell store, evasion, auto-feather-fall, force shield,
  pair shield-other, regeneration, sustenance, and wizardry slot doubling; command rows for djinni
  calling, the ram's charged blow and door mode, the six shooting-stars powers, three wishes on the
  uses-ever limiter, and x-ray vision), and the last eleven rods with prose-stated actions riding
  verbatim while physical manipulations (touches, button pushes, the pointed ray) default to a move
  action per the ruling; charged pools (the flame rod's daily-renewed 10, cancellation's one brittle
  use) and consumables (three wishes' rubies, rulership's 500-minute pool) deplete item state. The
  spell-storing family types on the new shared store/expend machine (`tools/spell_storing.py` — the
  three rings at 3/5/10 spell levels and the vibrant purple prism: storing records a spell at the
  minimum level needed to cast it within capacity (metamagic at its modified level), the storing
  cast or scroll is spent caller-side, and casting out applies the typed effects at that level with
  no components, no XP, and no arcane spell failure, expends the stored spell, and rides the stored
  spell's casting time with a minimum of 1 standard action; longer casting times confirm
  caller-side). The four elemental-command compositions stay reference on their recorded needs. The
  scabbard of keen edges' cross-item blade relation landed the same day
  (`tools/blade_relations.py`): the scabbard holds one bladed weapon (gated on the weapon's typed
  piercing/slashing damage ids, exotic "similar" shapes caller-confirmed) and its 3/day command cast
  applies the typed keen-edge spell at the scabbard's CL 5th with the blade's item instance pinned
  as the effect's itemInstanceId — the sheet doubles that weapon's threat range while the instance
  is live, never past doubled, only piercing or slashing; the entry carries no after-draw clause, so
  the spell's own duration governs. The five crystal balls type on the scrying sensor machine
  (`tools/crystal_ball.py`): the device rule rides the typed scrying spell's sensor payload at the
  ball's CL 10th — the 1-hour casting is a caller-timed ritual, the target's Will save (DC 16)
  carries the typed knowledge/connection/other-plane modifiers with the caller resolving it (targets
  are world state), a successful save locks the scryer out for 24 hours, a failed save puts a
  one-per-target sensor on the target for 10 minutes, and the variant powers (see invisibility;
  detect thoughts DC 13; telepathy with its once-per-day suggestion DC 14; true seeing) work through
  the ball on the target viewed while a sensor is live, resolving caller-side as recorded payloads.
  The four elemental-command rings type on the activation machine (`tools/elemental_command.py`):
  the masquerade ("appears to be a ring of feather falling / meld into stone / major ring of energy
  resistance (fire) / water walking") gates everything until the confirmed special condition, the
  air ring's per-wearer reactivation rule applies to all four, the common properties (the 5-ft
  elemental exclusion with the charm trade-off, the planar attacker –1/+2/+4 and DR bypass, the
  conversation attitudes, the –2 opposite-element save penalty) are profile payload, the 22
  per-element powers cast their typed spells at CL 15th on unlimited/daily/rolling-week cadences
  (wearer-targeted powers land on the sheet — stoneskin, feather fall, resist energy pinned to
  electricity, air walk, meld into stone), the fire ring's resist energy rides the item equivalence
  as an activation-gated grant, and the charm trade-off costs the absolute protection permanently on
  a failed save. 92 entries stay reference-only with recorded reasons;
  `inventory.intelligentItemRules` and `inventory.artifactsById` are new top-level inventory keys.
  INTELLIGENT & ARTIFACTS.txt is owner-supplied and untracked by instruction.
- **Feat and equipment projection:** Epic feats carry a source-linked character level 21 gate. The
  sheet projects confirmed selections for weapon and school feats, repeatable grants, equipment
  slots, and two-weapon routines. It does not execute attacks, spend uses, or resolve reactions.
- **Drain and actual level loss:** Failed saves cause immediate actual loss. Restoration uses one
  day per restoring caster level; Greater Restoration uses one week per restoring caster level. Both
  measure from each failed save. No fixed expiry is attached to an energy-drain loss. Recovery
  options show elapsed time and the rounded-up timing minimum. Ordinary Cleric casting floors are CL
  7 for the 4th-level spell and CL 13 for the 7th-level spell. A confirmed Greater Restoration cast
  charges the caster 500 XP. Raise Dead losses cannot be restored. Each re-earned level replaces one
  outstanding loss with fresh choices; only unreplaced losses remain candidates. Restoration
  reactivates levels in order and never substitutes a missing progression choice.
- **Level-up casting choices:** Bard, Sorcerer and Assassin gains and scheduled swaps, Magewright
  mastery, and prestige casting targets are recorded atomically. The active level prefix determines
  effective progression and known spells. New spontaneous casts require the current known set; a
  cached plan cannot preserve a suppressed feat grant. Slot-budget reconciliation retains spent-slot
  state, and a cast already started remains in the encounter ledger for resolution.
- **Wizard spellbooks:** Each volume has an instance ID, independent capacity, and its own
  inscriptions. Preparation searches accessible, intact entries; the table decides which books or
  entries are lost or damaged. The existing study, inscription, and specialization checks still
  apply to ordinary Wizard learning.
- **Natural weapons:** Racial natural weapons and recognized companion full-attack entries share
  weapon-type IDs. Improved Natural Attack projects at most one damage step per attack type,
  excluding source-applied or unresolved source feats. Custom or template forms supply an explicit
  typed roster. Special attacks outside recognized weapon routines and unsupported damage steps
  still require adjudication; source attack text remains available.
- **Epic casting feats:** Improved Spell Capacity checks the chosen track, records one daily slot
  per pick, and applies ability bonus slots only once for a newly unlocked level. Spell Knowledge
  requires at least one level in the chosen arcane class and the ability to cast at least one spell
  in that class. Each chosen spell is capped at the highest level the character can currently cast
  on that track, not the class's normal maximum. It records two new arcane spells and grants no
  slots. The receiving list supplies the spell level when available; otherwise the arcane source
  list supplies it (confirm a list when levels differ). The chosen arcane casting track is
  independent of the class gained at level-up. Only a Wizard-track pick requires room in accessible
  books and automatically inscribes both spells; prohibited schools still apply. Level loss and
  restoration project both feats from the saved picks; restoration does not repair lost or damaged
  books.

## Open findings

This is detailed audit history; the prioritized decision queue above is the current summary of
questions for the owner.

| Area                | What remains                                                                                                                                                                                                                                                                                                                                                                |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Class ability prose | All retained class ability descriptions pass the source comparison. This checks prose, not the correctness or completeness of every typed mechanic.                                                                                                                                                                                                                         |
| Feat eligibility    | Improved Familiar uses the dedicated acquisition catalog; unlisted candidates remain a DM ruling. Familiar Spell validates known spell levels and XP components; unpriced materials are negligible; stated costs may need confirmation.                                                                                                                                     |
| Spell preparation   | Spell Mastery validates selections and marks mastered spells, but does not bypass the current Wizard book requirement. The caller confirms book access and study/writing time; item-use school checks are separate from cast scheduling.                                                                                                                                    |
| Combat context      | The caller supplies cover, concealment, flanking, and opportunity triggers. There is no map geometry or automatic reaction engine. Exposed-item damage on a natural 1 remains manual. For casting injury, the caller confirms the interruption and supplies the Concentration roll; the cast helper checks the DC.                                                          |
| Effect stacking     | Dodge stacks; circumstance stacks from different sources but not the same source. Other named types use the highest bonus and worst penalty. The caller confirms source identity.                                                                                                                                                                                           |
| Damage and drain    | The sheet projects class DR and confirmed external grants; aligned weapon properties supply bypass tags, not automatic extra damage. Actor helpers reconcile existing spell ledgers after actual loss, recovery, and replacement advancement. The caller still supplies confirmed events and keeps current HP, timed conditions, and inventory in their respective ledgers. |

### Buff spells judged ambiguous for typed sheet application

Examples from SPELLBOOK.txt with manual, reference-only or partial behavior. Some require new state
machinery rather than a ruling; Fly, Overland Flight and Air Walk are included to record their
resolved, partially implemented status:

- **~~Magic fang / Magic Fang, Greater~~** — wired 2026-12-03: natural-attack roster lines now carry
  computed sheet numbers beside their source-printed values (`attackBonusTotal`, `damageBonus`,
  `enhancement` via `attach_sheet_numbers`), and both fang spells carry `natural-weapon-enhancement`
  rows — magic fang +1 on one named attack, greater +1 per four caster levels (max +5) on one named
  attack or a flat +1 on all of them, mode and attack choice persisted on the cast instance and
  validated at application. Enhancement grants never stack (highest per attack). The character sheet
  consumes them end to end (`tools/test_magic_fang.py`); creature/companion sheets adopt the same
  helper when a caller threads the targeting spell through the overlay, per the existing import-risk
  policy.
- **~~Align Weapon / Bless Weapon~~** — wired 2026-12-03 as attacker-side grants rather than
  item-state mutation: both carry `weapon-alignment` adjudicate rows on one targeted weapon instance
  and `sheet_effects.weapon_alignment_grants` resolves the instance's effective alignment tags,
  bless weapon's conditional +1-for-bypass enhancement (against evil, for damage-reduction bypass
  and evil-incorporeal strikes, never an actual attack/damage bonus), and its evil-foes critical
  auto-confirmation with the weapon-critical-effect exclusion carried through. Align weapon's chosen
  tag persists on the cast instance but contributes nothing on a weapon that already has an
  alignment; bless weapon's grant overrides and suppresses the item's own alignment tags while
  active, which is how the prose's "overrides and suppresses" models without mutating the item
  record. The caller intersects the returned tags with the defender's DR bypass clauses and applies
  the auto-confirm at confirmation rolls. Canon: SPELLBOOK.txt, pinned by
  `tools/test_weapon_alignment.py`.
- **~~True Strike / Guidance~~** — wired 2026-12-03: the expenditure-driven effect model exists
  (`consume_one_shot`); the grants are armed `one-shot` rows consumed by the roll they apply to,
  with true strike's next-round window and guidance's until-discharged scope choice both pinned by
  tests. New one-shot spells fit the same model.
- **~~Bestow Curse / Touch of Idiocy / Ray of Enfeeblement / Contagion / Poison family~~** — wired
  2026-12-03. Ray of Enfeeblement and Touch of Idiocy are temporary penalties whose die roll is made
  at application and persisted on the cast instance (`rolled`, shared per `rollGroup`), with the
  scores floored at 1 by `floorScore` rows. Bestow curse is permanent until removed: its three forms
  ride `choiceGate` on the persisted `curseEffect` choice (`cannotBeDispelled` marks the row),
  remove curse dispels the instance outright and break enchantment adjudicates the caster level
  check (DC 11 + effect CL, cap +15, cursed item DC 25, nondispellable spells 5th or lower). Poison
  and contagion deal true ability damage caller-side through `tools/ability_damage.py` against the
  same ledgers the cures clear: poison's two Fortitude-negated 1d10 Con instances (DC 10 + 1/2 CL +
  Wis, the second 1 minute later, cancellable by heal), contagion's chosen disease striking
  immediately and then per daily save with two consecutive saves to recover (devil chills three,
  mummy rot never on saves alone, slimy doom's drain rider, blinding sickness's permanent-blindness
  rider). Heal and the new remove-disease cure clear `actor['diseases']`; heal also cancels pending
  poison ticks. Pinned by `tools/test_ability_damage.py`.
- **Fly / Overland Flight / Air Walk** — typed separate movement modes and an explicit spell-end
  helper are now available. Armor/load facts, usable alternate modes, wind, trajectories, mount
  training and descent rolls remain caller-confirmed or table-resolved.
- **~~Spell Immunity / Greater Spell Immunity / Globe of Invulnerability~~** — wired 2026-12-03: the
  selection-set family exists. `spell-immunity` and `spell-immunity-greater` carry `spell-immunity`
  adjudicate rows (maxSpellLevel 4/8, `exclusiveGroup` so only one immunity spell is active at a
  time, enforced by apply_spell) whose per-spell selections persist on the cast instance;
  `spell_defenses.spell_immunity_profile` validates them against the corpus lists (one specified
  spell per four caster levels, each at or below the ceiling by its lowest listed level, unique and
  within the allowance). `blocks_effect` consumes them — a selected spell is warded by unbeatable
  spell resistance (never a spell for which SR does not apply), whatever list it comes in from — and
  the personal-facing globe exclusion is there too: `globe-of-invulnerability` (4th-or-lower net
  from the prose's 3rd-or-lower base plus the 4th-level extension line) blocks incoming effects by
  level regardless of SR, using the level appropriate to the incoming spell's caster. Crossing-area
  suppression and geometry stay caller-adjudicated. Pinned by `tools/test_spell_defenses.py`.
- **~~Righteous Might / Iron Body / Transformation / Alter Self~~** — wired 2026-12-03 as typed
  stacks with a form module, not single modifiers. Righteous might: a `size-change` row (+1 step,
  size bonuses Str +4/Con +2, weight x8, gear resizes) that shares the enlarge/reduce
  `magical-size-change` exclusion group (apply_spell refuses a second magical size effect — the
  prose's "multiple magical effects that increase size do not stack", now enforced across
  enlarge/reduce/mass and righteous might), +2 enhancement natural armor, and DR 3 choice-gated on
  the persisted `channel` choice (positive → bypassed by evil, negative → by good). Iron body: +6
  enhancement Str against a –6 Dex penalty floored at score 1, DR 15/adamantine, nine immunity tags
  (blindness, deafness, ability damage, disease, drowning, electricity, poison, stunning, critical
  hits), half acid and fire damage, half land speed, full-plate-like armor check –8 and ASF 50%,
  club-damage unarmed attacks (1d4 Small/1d6 Medium) counting as armed, and the weight/physiology
  facts (sinks, ocean-pressure survival, metal-vulnerability, cannot drink or play wind instruments,
  no physiology or respiration) on a `form-properties` row. Tenser's transformation: Str/Dex/Con +4
  enhancement (Con with the HD-based HP policy), +4 untyped natural armor, +5 competence on
  Fortitude, simple/martial proficiency, a `bab-override` (equals-character-level) row, and a
  `blocks-spellcasting` row covering spell completion and activation items. Alter self: a
  `form-assumption` row with the spell's rules and `polymorph_forms.alter_self_profile` — the form
  machinery — validating the caller-confirmed form (same type, within one size step, HD at most 5
  and at most caster level, movement caps 120/60, non-templated) and composing the pieces the sheet
  consumes: the equivalent `size-change` row, the natural-weapon roster, mundane movement, natural
  armor, racial skills and feats, plus the retained/lost ability notes and the +10 Disguise bonus.
  There is no local one-polymorph-at-a-time rule in SPELLBOOK.txt, so no form exclusion group is
  invented. Pinned by `tools/test_polymorph_forms.py`.
- **~~Blur / Displacement / Entropic Shield / Obscuring Mist~~** — wired 2026-12-03, still true to
  the boundary: concealment is not a sheet number. Each spell carries a `defensive-concealment`
  adjudicate row and `sheet_effects.defensive_concealment` answers one identified attack with the
  single highest applicable miss-chance percent (miss chances never stack, matching the combat
  catalog's `stacks=False`): blur 20% suppressed by true seeing only (see invisibility does not
  counteract it) and ignored by attackers that cannot see the subject; displacement 50%
  total-concealment-like but targetable normally, true seeing reveals; entropic shield 20% against
  ranged attacks for which the attacker rolls; obscuring mist banded by distance (20% within 5 ft.,
  50% beyond), obscuring all sight including darkvision beyond 5 feet, with its wind-dispersal
  rounds, fiery burn-away spell list and underwater non-function on the row for the caller. Missing
  attack kind or distance fails closed. Pinned by `tools/test_concealment.py`.
- **Stoneskin / Protection from Arrows (pool part)** — the DR number and bypasses are typed and
  sheet-applied; the 10-point-per-caster-level discharge pool stays caller-tracked (same stance as
  protection from energy's absorb pool), with `effect_state.current_temporary_hp` now summing
  remaining pools for the sheet's `hitPoints.temporaryHp`.
- **~~Shillelagh (damage part)~~** — wired 2026-12-03: the casting carries a `weapon-size-remap`
  adjudicate row beside its equipment-enhancement +1, and `sheet_effects.weapon_size_remap` walks
  the targeted instance's medium-base dice through the corpus size-damage ladder
  (`weaponDamageByMediumDice`, whose large cell is one step above medium) — reproducing the prose
  examples exactly (Small club 1d8, Medium 2d6, Large 3d6) and remapping a quarterstaff's two ends
  independently (1d6/1d6 to 2d6/2d6). Only nonmagical wielded club-or-quarterstaff instances
  qualify; untranscribed ladder cells (e.g. a huge club's fourth step) fail closed for table
  resolution. Canon: SPELLBOOK.txt, pinned by `tools/test_shillelagh.py`.
- **~~Fear / Blindness/Deafness / Doom / Cause Fear (condition spells)~~** — wired 2026-12-03: each
  carries a `condition-delivery` adjudicate row (save type and mode, outcome table, fear-family
  `effectFamily`) and `tools/condition_spells.py` attaches the outcome's condition instance — fright
  duration from the rolled 1d4, doom's shaken minute per caster level, fear's panicked round per
  caster level with the partial-save shaken fallback, blindness/deafness's chosen permanent
  dismissible condition. Cause fear refuses targets above its 5-Hit-Die ceiling; negating spells
  leave successful saves untouched. The instances carry `sourceSpellId` and `effectFamily`, so
  remove fear suppresses them for its ten-minute window and dispels cause fear outright, and remove
  blindness/deafness cures by choice. Pinned by `tools/test_condition_spells.py`.

## Verification

Run the following checks for the current report. They verify structure, source comparisons, and
targeted behavior, not exhaustive rules or gameplay coverage.

```sh
python tools/organize_core.py --check
python tools/audit_core.py
python tools/source_audit.py
python tools/timing_audit.py
python tools/audit_docs.py
python tools/normalize_templates.py --check
python -m unittest discover -s tools
```

## Spellcasting integration audit

`casting_profile` assembles the independent casting tracks from class `spellcasting` and
`magic.castingPoliciesByClassId`. Domain eligibility comes from progression; policies add Wizard
book requirements and Cleric or Druid conversion. Druid conversion no longer requires separate
authorization for each eligible spell; Cleric cure/inflict authorization is still supplied from the
character's alignment, deity, and permanent choice. Prepared domain slots cannot be converted.

Caster level and effective slot progression are separate. `base_caster_level` and the optional
cast-plan `class_level` input implement the class baseline, including half level for Paladin and
Ranger from class level 4. Apply temporary adjustments separately. Daily recovery is available for
Wizard, Bard, Sorcerer, Cleric, Druid, Paladin, Ranger, Adept, Magewright, Blackguard, and Assassin.
Assassin follows Bard recovery. Adept's daily prayer is explicit in its source; Magewright and
Blackguard follow their stated Wizard and Cleric procedures respectively.

A cast plan can be checked against confirmed components and conditions. Blocked plans cannot be
scheduled or spent. `resolve_cast_completion` refuses unchecked components and combines supplied
component, Concentration, and armor rolls before releasing a spell for targeting and effect
resolution. Scheduling still reports timing completion, not success. The caller confirms inventory,
timing, area membership, and any changes during a multi-round cast; roll results and mutable
equipment do not belong in shared rules data.

### Current table rulings

- Divine casters choose their preparation time each day. Wizard full and partial preparation use the
  same verified eight hours of uninterrupted rest and one hour of uninterrupted study.
- Materials with a stated cost require the actual accessible item. All unpriced materials, including
  named ones, are supplied by an equipped pouch or waived by Eschew Materials. Unpriced materials
  remain negligible for Familiar Spell.
- DM-confirmed deafness adaptation halves the initiative penalty and verbal failure chance; Listen
  still automatically fails.
- Casting injury uses Concentration DC 10 + damage taken + spell level. Halve the last damage from
  an ongoing continuous source, round down, and ignore a source that already ended. Separate
  repeated hits are checked individually.

### Source clarification still useful

- Unusual component alternatives and variable costs still need case-by-case confirmation.
- The rule for a Focus component still uses an accessible pouch. Named foci are distinct from named
  **materials**; their individual requirements remain in spell prose.

### Remaining integration work that does not need a new ruling

- Unusual off-list Sorcerer learning through study and ordinary Wizard acquisition remain separate
  from the per-level known-spell transaction. Prestige admission and unmodeled class choices still
  require table confirmation.
- Feed recorded domain selections, Cleric conversion choice, temporary caster-level bonuses, and
  live component access from actor state into each cast. Apply spell effects only after the table
  confirms targeting, saves, and spell resistance.
- Batch recovery already reapplies active negative levels. Persist its returned ledgers alongside
  actor state. Greater Restoration has a confirmed-cast XP transaction; general component
  consumption and other spell XP charges still need live actor integration.

The Large monstrous spider is catalogued separately from the Small familiar. Its hunter speed
adjustment, web-spinning restrictions, and silk support rule are preserved as source prose. The
supplemental SRD stat block establishes a 20 ft. climb speed. The +8 racial bonus in the Climb rule
and the spider entry describes the same bonus, not two bonuses. The campaign permits mounted
climbing with a climb speed and a DC 5 Ride check to stay seated. The spider requires an exotic
saddle; its suitability, carrying limits, and training or control remain unconfirmed; silk support
alone does not establish any of those.

Training purpose suitability and attitudes without source rules still require table confirmation.
Generic trick training outside the source's Intelligence 1–2 capacity table is not automated;
species-specific training follows its own rule.

Share Spells checks confirmed eligibility and continued range; the caller still owns applying spell
effects and recording a permanent loss of sharing after separation. Companion Link, Devotion, and
Reflex-for-half outcomes use companion-specific helpers and do not alter unrelated actor checks.

The creature improvement table is typed from `CREATURE ADVANCEMENT.txt`. The companion BAB override
uses the Druid formula indexed by total companion HD, not the master's effective Druid level. Flyby
Attack, Multiattack, and Wingover are selectable with typed prerequisites. Bonus-HD records validate
those prerequisites and Improved Natural Attack where creature facts establish them; missing facts
are reported. Other feat choices still require a prerequisite review.

Combat movement canon: `COMBAT STATISTICS.txt` owns basic speed, double moves, running, and tactical
aerial movement. Related rules for charges, mounted combat, skills, and opportunity attacks remain
in their respective sources. The Tactical Ground Movement section covers diagonal costs,
pass-through and stopping restrictions, terrain and obstacles, squeezing, and minimum movement. Core
exposes those rules as typed data and retained adjudication text; map path validation and
opportunity triggers are not automated.

## Repository-wide audit pass

| Area                        | Result / remaining work                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Stale references            | Replaced the obsolete creature-sheet recommendation. The structural audit now checks referenced TXT files, repeated IDs in core lists, and map keys that disagree with record IDs. The existing tooltip tests verify generated pointers.                                                                                                                                                                                                                                                                                                                  |
| Canon drift                 | Restored the tower-shield exception to five class descriptions and their proficiency display text; the typed proficiency flags already excluded tower shields. Refreshed nine other class ability passages from canon, including the Dragon Disciple attack damage table and Hierophant opposed-alignment table. All 301 class ability descriptions are now checked in the local suite.                                                                                                                                                                   |
| Duplicated rules            | The vehicle heavy-load multiplier is now parsed from its source rather than restated in the generator. Separate creature definitions, item variants, class exceptions, and explanatory prose are not duplicates merely because their effects overlap.                                                                                                                                                                                                                                                                                                     |
| Ambiguity and precedence    | Mixed terrain and carried draft weight require a defined order: the helper applies the terrain multiplier before subtracting each puller's carried weight. That order is now explicit in the vehicle canon. Dropped items now have a manual Leave behind design rather than timed expiry; see [item lifecycle](item-lifecycle.md).                                                                                                                                                                                                                        |
| Theme versus eligibility    | Paladin candidate status is not the same as actual alignment or a complete advancement profile. Unusual candidates can be flagged eligible for review even when the helper cannot project their special-mount advancement. Do not infer a Celestial template or rewrite an ordinary creature's stat block to bridge that gap.                                                                                                                                                                                                                             |
| Missing state and mechanics | Paladin mount service now checks the caller's fallen-class state and separates absence, death, and recovery. The caller still supplies world placement and resolves consequences of the mount disappearing mid-action. Other gaps include map/reaction resolution, complete spell targeting and effects, and magical item activation. Mundane custody is implemented; exact container capacities, access, and vehicle payload resolution remain partly caller-adjudicated. No new mechanics were inferred from missing fields or prose-only descriptions. |

The structural and retained-text checks are regression guards. Passing them does not establish that
all typed effects match canon or that all TXT passages are mutually consistent; those need
rule-by-rule review. In particular, the counts of spells and feats without typed effects are
coverage indicators, not bug counts.

### Item sheet pass before accessory and charged-item families

- **Mundane tools:** cross-checked the Tools & Skill Kits and Musical Instrument entries against
  `SKILLS.txt`, including tools listed elsewhere (silk rope). The catalogue now links 18 definitions
  to check-specific rules. Occupational tools and decorative goods do not get an invented universal
  bonus. The generic masterwork tool requires task suitability and actual use under the explicit
  ruling in `ITEM SHEET RULES.txt`.
- **Weapons, armor, and shields:** wired the missing masterwork, Strength damage, composite-bow
  rating, tower-shield attack penalty, and fitted material adjustments. Technically fitted custom
  armor can now supply its actual ASF to the casting planner rather than being looked up as mundane
  armor.
- **Boundary:** this is not a complete combat-item resolver. Returning and Dancing depend on timed
  encounter position/custody, Defending on a turn-local allocation, and Spell Storing on a stored
  cast. Shield reactions and bashing, Wild form interactions, named-item exceptions,
  ammunition/weapon batch and breakage rules, object damage, material prices, and miscellaneous
  special equipment uses still need dedicated wiring or table adjudication. Existing price or
  description references do not confer active effects. Dragonhide's nonmetal property is projected;
  Druid conduct and feature suppression for actually wearing forbidden armor remain outside this
  equipment pass.

### Timing audit and remaining boundaries

`/mechanics/timing` indexes known class-use periods and racial spell-like frequencies by ID, without
copying their counts or prerequisites. The `cadenceCandidatesByFile` index flags prose that still
needs review; it is not an executable daily reset rule. In particular, a daily counter, a rolling
24-hour lockout, an encounter limit, and spell recovery are different events. Weekly reset anchors
must not be inferred from a day index.

The combat action catalogue covers movement and initiative rules and indexes every entry in the
Special Attacks table. A reference row does not implement pathfinding, opportunity attacks, readied
trigger insertion, or Delay's turn reordering. These still need encounter integration and
source-specific tests. The summoning record identifies spells whose prose explicitly gives an
immediate first action on the caster's turn. Placement, actor insertion, control, and removal are
not automated. Referencing variants without this exact prose need inheritance or manual review, not
a guessed new duration.

The timing index exposes unparsed casting and duration spell IDs. A typed elapsed duration remains
distinct from concentration, discharge, dismissal, and multiple alternative effects. Injury now
exposes natural rest and nonlethal cadence; `natural_recovery` applies HP recovery for one confirmed
rest and reports the ability-damage allowance. It does not verify sleep, automatically apply ability
damage recovery, advance fast healing or regeneration, or recover spells. Those must use separate
rules and state.

### Wondrous and specific cursed catalogue coverage

All 300 wondrous market rows link to descriptions. Supported grants include passive gear, timed
skill elixirs and confirmed tome study. The Sphere of Annihilation is a specific cursed item, not an
artifact; its control helper resolves uncontested check arithmetic, not geometry or contact. The 29
priced or explicitly unpriced table entries and the Sphere all support inventory granting; curse
mechanics are not automatically applied. Concealed loot uses a separate allowlisted display view;
raw sheet and ledger output are not safe for players without further filtering.

### Effect machinery plumbing (efficiency and enablement refactor)

Four approved consolidations, all behavior-preserving for existing callers:

- **One shared effect gate.** `typed_effects` in `sheet_effects` is the single
  adjudicate-mode/operation/amount gate behind `modifier_total` and the five typed helpers,
  replacing eight copies of the filter dance. `blocks_effect` stays manual: blocking is a capability
  check, not a sheet number, so adjudicate-mode immunities (death ward) legitimately apply there.
- **One expiry format.** Round-based spell instances now persist the tagged
  `{'expiry': {'kind': 'rounds', 'round': N}}` shape like clock-based instances, so every persisted
  instance carries one expiry format.
- **Validated sheet inputs.** `sheet_inputs` whitelists `derive_sheet`'s input keys and fails closed
  on unknown names; `derive_sheet` accepts a record, keyword options (validated on entry), or both.
  New sheet features extend `SHEET_INPUT_KEYS` instead of the call signature.
- **Actor-state facade.** `actor_state` owns one confirmed actor record (spell instances plus
  condition ids) with `apply_cast`, `set_conditions`, `sweep_expired` and `project_sheet`.
  Conditions and effects come from the state; passing them per call fails closed, as do missing
  clocks, mixed time modes and unknown conditions.

Creature, familiar and mount sheets now consume effects too: `project_creature` accepts confirmed
`active_effects` and `condition_ids`, and `apply_active_conditions` folds them into the displayed
numbers with the same cascades a character sheet uses (ability changes ride saves, Dexterity rides
AC, Strength rides melee attacks and grapple) and records review notes for anything the stat-block
projection cannot represent (temporary HP, HP-ledger updates). The paladin mount's existing
per-creature `conditionIds` fold the same way. `condition_state` moved to `condition_rules` so
companion and character code share one definition.

### dnd-core as the source of record (helpers pushed into the core)

Approved consolidation of rule data that lived in runtime helpers:

- **Bonus-type catalog.** `mechanics.bonusTypesById` (constructed catalog, like `applicationPolicy`)
  records each named bonus type's stacking default, touch-AC applicability and dodge-style
  suppression. The published catalog drives `modifier_total`'s stacking, touch-AC exclusion and
  dodge suppression; callers may thread their own catalog. The audit fails on any bonus-type string
  absent from the catalog and on drift between the writer definition and the published core.
- **Alignment axes.** `mechanics.alignmentAxesById` (derived from ALIGNMENT.txt anchors) records
  each axis's opposition. Spell-descriptor conflicts and unaligned-weapon negative levels read the
  core table; the module constant is now generator-only, and the audit checks both coverage and
  symmetry.
- **Metamagic.** `plan_cast` validates against `magic.metamagicByFeatId` instead of a runtime dict;
  the generator parses each feat's slot increase ("uses up a spell slot N levels higher") and
  Improved Metamagic's reduction and minimum straight out of the FEATS.txt/EPIC FEATS.txt benefit
  text and fails on drift. Rod feasibility is not a helper set either: a metamagic feat can ride a
  rod exactly when an inventory item carries `metamagicRod` for it, so Heighten, Still and Widen are
  excluded by the POTIONS RINGS AND RODS.txt catalog itself.
- **Time units and physical damage types.** `mechanics.timing.secondsByUnit` (TIMING.txt) and
  `mechanics.physicalDamageTypesById` (WEAPONS.txt) existed in the core but were unread; damage
  resolution now consumes the core damage-type list, and the audit cross-checks the two remaining
  module tables (`game_time.SECONDS`, the physical-type vocabulary used while parsing weapon text)
  against the core.
- **New sheet consumers.** `abilityChecks` totals the `ability-check` modifiers conditions and
  spells already granted; `speedsById` exposes per-mode speeds (armor and load reductions stay
  land-only, non-land bases come from the caller's confirmed `natural_speeds` input, fly carries its
  maneuverability), with mode buffs expressed as `speed:<mode>` modifiers (expeditious retreat and
  longstrider migrated from `land-speed`); creature sheets expose the same `speedsById` including
  their flight catalog entries. The spell-resistance check and critical-confirmation resolvers
  (`resolve_spell_resistance`, `confirm_critical`) resolve the rolls the caller confirms.

Fly, Overland Flight and Air Walk now have separate typed modes and an explicit spell-end helper,
following the resolved interaction ruling above. Creature speed baselines, timing and airborne
events remain caller-confirmed or manual; see
[flight detail](#flight-source-detail-and-resolved-interactions).

### Feat prerequisite audit

All 127 feats (13 epic) carry typed prerequisites with zero manual clauses: the 173 parsed clauses
split into feat (61, with choice-key consistency for same-weapon chains like Weapon Focus → Weapon
Specialization), ability (38), level (26, including fighter-level and the epic character-level 21
gates), base attack bonus (15), skill ranks (8), feature (7), weapon proficiency (6), plus the
special kinds (fly speed, natural attacks, familiar acquisition, arcane casting class, maximum
normal spellcasting, favored-enemy and metamagic counts, sneak-attack dice, rage uses). No canon
`Prerequisites:` line failed to parse and none fell through to manual review. Selection is enforced,
not advisory: `record_level_choices` raises on an ineligible pick and requires recorded
`dmConfirmation` for a needs-review result; the same engine gates animal-companion bonus feats, epic
spell feats and the focused selectors. Repeatable/stacking/distinct-choice metadata matched canon on
spot-checks (toughness, extra turning and improved metamagic stack; distinct per-choice repeats like
weapon focus do not).

The gap this closes: prerequisites were only evaluated when a feat was taken. `audit_owned_feats`
now revalidates every owned pick against a current snapshot using each pick's own stored choices,
implementing the canon rule that a feat whose prerequisite is lost is unusable until regained —
surfaced as ineligible/needs-review records, never as automatic grant deletion. The shared clause
evaluator (`evaluate_requirements`) means selection-time and audit-time cannot diverge; extracting
it also fixed a latent crash when a feat clause ran with no choice record. The level-loss projection
(`derive_level_loss_sheet`) publishes `featPrerequisiteAudit` so stranded feats surface right where
state shrinks (e.g. Dodge taken while Dexterity counted 13 flags `dex ≥ 13` after losing the level
that granted the increase). The resolved campaign rule uses baseline ability scores for
prerequisites, not temporary enhancements. Core-aware paths use `feats.prerequisitePolicy`; legacy
snapshot callers must also honor its baseline-only contract.

### Classes, prestige classes, epic classes, and multiclassing audit

Class corpus verified against the source .txt files: 11 base classes, 6 NPC classes, 14 prestige
classes and 11 epic classes, every one with hit die, skill points, class-skill list, and per-level
progression rows. Epic classes are continuations, not gated entries: their .txt files define no
entry requirements (the tables begin at 21st level of the base class), and the data reflects that —
entry is enforced instead by the epic feat gates requiring character level 21 and by
`replay_level_history`'s continuous-class constraint, which forbids returning to a base class after
advancing another. Prestige-class entry requirements are typed and complete as data (alignment axes,
BAB, skill ranks, spellcasting with the exact cantrip/level-1-cast wording,
familiar-or-fiendish-companion for the blackguard's once-per-companion rule). Five rows are
deliberately unparsed adjudication clauses, not parse misses: arcane-trickster's "Sneak attack +2d6"
(a feature ladder, already typed as a class feature), assassin's evil-act entry interview,
blackguard's peaceful contact with a summoned evil outsider, dragon- disciple's dragon-variety
declaration, and eldritch-knight's "proficient with all martial weapons" (a statement of the class's
own granted proficiency). Prestige entry is now enforced, not advisory: `check_prestige_admission`
in `tools/prestige_admission.py` evaluates the typed rows against the character as it stood before
the level, and `record_level_choices` runs it for every recorded prestige class choice —
contradictory facts raise, absent facts need recorded `dmConfirmation` (the same contract as feat
selection), and narrative rows always land in review. Entry is judged on prior state by design:
skill ranks, feats, BAB, casting tracks, and known spells granted by the prestige level itself do
not backdate admission, and wizard spellbook (plus `wizardLearning`) contents merge into the wizard
track exactly as the epic-spell picks read them. Full-list prepared casters (cleric, druid and their
kin — tracks outside the known-spell tables that are neither the wizard book nor the magewright
mastery ledger) satisfy known-spell and school requirements from list spells up to their highest
castable level, slot-gated by casting ability; the eldritch-knight proficiency row is skipped as a
restatement of the class's own grant, the arcane-trickster sneak-attack row reads the snapshot's
dice, and the archmage's five-schools knowledge detail is counted from 5th-level+ spells across
schools. `replay_level_history` stays structural and never enforces admission, so epic
continuations, level-loss projection, and drain restore paths are untouched; the verdict is recorded
on the level grant as `prestigeAdmissionResult` and surfaces in the `prestige-admission` tooltip
binding. The adjudication policy itself lives in the corpus, not in helper special cases: build-time
stamping parses the prestige sources and attaches typed `admission` blocks to the narrative rows
(`sneak-attack-dice` with `minimumDice` for the arcane trickster, `restates-class-grant` with the
audit rationale for the eldritch knight, declarations left unmarked for the assassin, blackguard and
dragon disciple), types the archmage's five-schools detail as `schoolKnowledge` on the parsed
spellcasting row, retypes the dragon disciple's race wording as `anyNonDragon` plus
`excludedRaceIds`, and stamps the magewright's known-spell ledger as
`spellcasting.knownSpellLedger`. The evaluator reads these blocks and treats any kind it does not
know as review.

The multiclass XP penalty moved from declared-but-unimplemented to enforced. `multiclass_xp_penalty`
resolves the rule exactly as transcribed in MULTICLASS CHARACTERS.txt: a class two or more levels
below the highest costs 20% of every future award, favored classes are removed before comparing
("calculate the experience... as if the character did not have those classes"), prestige classes are
excluded, and a human's or half-elf's highest-level class is always favored — with exactly one class
tied at the highest exempt (the survivor sets the same comparison bar), per campaign-owner
direction. The resolution report names the penalized and exempted classes so the -20% is auditable
after the fact, and `advance_level_history(..., multiclass_xp={'race_id', 'sex'?, 'enabled'?})`
applies it inside the award path, returning the adjusted award in `xpPenalty.awardAdjusted`; callers
that pre-adjust awards keep the legacy path.

Reading note: the removal semantics the source text uses are what the rulebook says as well. The 3.5
PHB/SRD human entry reads "Favored Class: Any. When determining whether a multiclass human takes an
experience point penalty, his or her highest-level class does not count," and the general
favored-class rule says to calculate the penalty "as if she did not have that class" — remove the
favored class first, then compare the remainder, exactly as the examples require (Bergwin; the dwarf
whose cleric counts as the highest class). An earlier version of this note claimed a rulebook
reading (highest class always sets the comparison bar) would give a human wizard 5/rogue 3 a -20%
penalty; that reading is a common misreading and implementation shortcut, not the rulebook, and the
claim was wrong. The one point the books genuinely leave open is ties: neither the book nor the
transcription says which of two classes tied at a human's highest level "does not count."
Campaign-owner direction resolved this as: exactly one class tied at the top is exempted — a human
fighter 6/wizard 6/cleric 1 takes -20% (the cleric splash is taxed), while fighter 6/wizard 6 alone
stays even. The rationale: the penalty exists to dissuade minmaxing in favor of roleplay and to
represent the deficit in mastery that being a jack-of-all-classes brings, so the classic
two-pumped-mains-plus-dip pattern must not ride free; the book's wording is singular ("highest-level
class"), matching every other race's one exempt class; and the outcome is deterministic even though
which tied class is labeled favored is not — the survivor sets the same comparison bar either way.
The exemption composes with prestige: the human slot applies to the highest class that would
otherwise count, never absorbed by a favored or prestige class already exempt. The data and the book
otherwise agree, including `highestClassFavoredRaceIds: [human, half-elf]` (the human and half-elf
"Any" entry) and the drow's condition-gated favored class (Monster Manual drow: wizard for male
characters, cleric for female), which requires the caller to pass the character's sex when the race
has conditional favored classes. The campaign default is now ON (`defaultEnabled: true` on the
`multiclass-xp-penalty` ruleset option) per explicit direction, with the per-group
`disabledOptionIds` opt-out remaining the turn-off mechanism; `enabled=False` also overrides per
call for one-shot campaigns that pre-adjust awards themselves.

### Class-ability wiring audit (with racial and feat coherence)

The class-ability corpus (301 abilities, 170 distinct ids, 46 shared with epic continuations) is
well-typed against a 28-kind effect-target taxonomy, but the repo's own `effects.applicationPolicy`
— class-ability effects auto-apply as recipient sheet numbers only, everything else is player/DM
adjudication — was only partially honored. This pass wires the deterministic half and surfaces the
situational half.

Now applied by the sheet: monk AC bonus (Wisdom + table ladder, gated on
unarmored/unshielded/unencumbered, applies to touch AC per canon) and monk fast movement from the
same gate (MONK.txt line 70); barbarian fast movement (persist through medium armor, lost in heavy
armor or a heavy load, BARBARIAN.txt "Fast Movement (Ex)"); dwarven-defender AC bonus as a dodge
bonus (prestige txt "AC Bonus (Ex): ... a dodge bonus"); paladin divine grace and blackguard dark
blessing (positive Charisma to all saves); monk diamond soul (10 + monk level SR); duelist improved
reaction initiative; dragon-disciple Strength/ Constitution/Intelligence boosts (cumulative typed
ladders), natural armor, and apotheosis (with blindsense and low-light into a new `senses` sheet
field); racial senses (darkvision/low-light); halfling +1 all saves as unconditional racial bonuses;
dwarf +2 vs poison/spells/spell-like effects as context-gated modifiers on the established
`saveAgainst` vocabulary; dwarf +4 dodge vs giants gated on `attackerCreatureType`; conditional
racial traits (stability, gnome illusion DCs, orc/goblinoid attack bonuses) and every conditional
class-ability effect as `situationalBonuses` adjudication rows. The bonus-type catalog gains
`racial` and `size` (declared by 30 racial traits but previously absent from the 14-type stacking
catalog). Weapon familiarity is honored: dwarf fighters are proficient with dwarven
waraxes/urgroshes and gnome fighters with hooked hammers, matched plural-tolerantly against item
names; a dwarf commoner is not.

Feat coherence: a canonical `feature_snapshot` now derives the feat-prerequisite snapshot from class
data (gained features with the semantic aliases feat clauses use — turning keys, `smite` from smite
evil/good, `elemental-wild-shape` at druid 16 — sneak-attack dice summed across classes per the
multiclass stacking note, rage uses from the usage table, favored-enemy count, arcane casting,
maximum normal spellcasting, metamagic count), and `derive_level_loss_sheet`'s prerequisite audit
consumes it, so post-loss revalidation no longer depends on callers hand-assembling class features.
The multiclass turning rule (cleric + paladin, paladin counts at level – 3, from the declared
`multiclass-feature-stacking` rule) finally has its consumer. Blackguard command-undead deliberately
does not satisfy the turning feature keys: the transcribed stacking rule names cleric and paladin
only.

Data corrections, each anchored to its source line and now guarded by
`audit_core.classAbilityGainedLevelDrift`: paladin smite evil, bard inspire courage, monk flurry of
blows, monk AC bonus, arcane-trickster ranged legerdemain, and magewright spell mastery are
1st-level features whose transcribed `gainedLevel` lagged the class table's first mention; bard
inspire greatness is 9th (12 → 9); blackguard smite good is 2nd (5 → 2). The audit also gains
`classAbilityBonusTypeCatalogDrift` (explicit 'untyped' markers excepted).

A sibling legacy defect surfaced in the base-class audit: effect rows stamped with their ability's
`gainedLevel` instead of the tier onset their own excerpt states. Monk ki-strike carried all three
tiers ("counts as magic/lawful/adamantine") at level 4; the lawful and adamantine rows are now
corrected to 10 and 16 via `organize_core.EFFECT_LEVEL_CORRECTIONS`, each anchored to its MONK.txt
prose sentence, and `audit_core.classAbilityEffectLevelDrift` flags any effect whose excerpt states
"At Nth level" while `level` undershoots it. Ladder/option phrasing ("every four levels thereafter",
"may select") is out of scope, and unconditioned grant rows are exempt when the ability's
conditioned ladder carries the same display — the barbarian rage 1/day + 6/day and druid wild-shape
3/day rows are recorded superseded duplicates of conditioned ladder data that consumers already
ignore.

Barbarian rage is now wired end to end from the corpus. The rage ability carries typed
`restrictions` (blocked Cha/Dex/Int skill keys, the Balance/Escape Artist/Intimidate/Ride
exceptions, Concentration, no spellcasting, blocked command-word/spell-trigger/spell-completion item
activation), `featRestrictions` (Combat Expertise, item creation, metamagic), and `entry` (no action
cost, own action only, once per encounter), each anchored to its RAGE (Ex) prose sentence. The rage
state machine now ends into a per-encounter `spent` state (reset by `encounter-ended`) instead of
straight back to `inactive`, enforcing "only once per encounter" at the transition level. The two
prose fatigue rows on the rage ability ("At the end of the rage...") were mistagged with state
`Raging`; they are retagged to `Post-rage fatigue` via `EFFECT_STATE_CORRECTIONS`, and
`audit_core.classAbilityPostRageStateDrift` flags any future regression. Consumers:
`class_abilities.rage_profile` (tier ladder from rage/greater-rage/ mighty-rage rows, indomitable
will at 14th, improved-Con duration 3 + improved modifier, hit points per level, uses per day
through the lawful-alignment gate, tireless-rage fatigue boundary), `rage_sheet_effects` wired
through `class_sheet_modifiers(raging=...)` and the `derive_sheet` `raging` input (untyped Str/Con
before score computation, morale Will, untyped AC penalty, enchantment save via `saveAgainst`),
`rage_blocked_skill_ids` (the sheet omits blocked skill totals and reports them under
`skillsBlockedWhileRaging`), and `rage_blocked_feat_ids`.

Bardic music had the same gap: the abilities existed but nothing consumed them. Corpus corrections,
each anchored to its BARD.txt sentence: inspire-heroics' Armor Class row carried bonus type `morale`
where the prose states a dodge bonus (retyped, with the Saving Throws row pinned to morale); the
inspire-courage and inspire-greatness effect rows carried legacy level stamps (8 and 12) instead of
their first-level/ninth-level onsets — every courage row is now stamped 1 and every greatness row 9,
matching the corrected gainedLevels; the bardic-knowledge +2-with-Knowledge (history) synergy had a
duplicate row mistargeted at the Knowledge (history) skill itself when the prose scopes it to "this
check" (the bardic knowledge check) — removed. `audit_core.classAbilityEffectLevelBeyondGained`
(unconditioned rows may not outlevel their ability), `classAbilityBonusTypeExcerptDrift` (rows carry
the bonus type their excerpt states) and `classAbilityCheckTargetedBonusDrift` (a row scoped to
"this check" may not target a skill) keep all of that honest. New typed data: fascinate's
Perform-check-result save DC and duration (up to 1 round per bard level), countersong's save
substitution and re-save rows plus its 10-round limit, mass suggestion's save-DC formula,
target-count ladders for fascinate/greatness/heroics ("every three levels beyond..."), duration
facts on every song, and arcane-trickster ranged legerdemain's 1/5/9 uses ladder (the flagged static
row was its true 9th-level onset, now also covered by the ladder display).

Consumers: `class_abilities.bardic_music_profile` (uses per day = bard level from the typed
per-level usage, per-song level/Perform gates from the typed `gates`, target counts from the
ladders, courage bonus magnitude, save-DC displays, duration facts, bardic-knowledge summary), and
`bardic_song_effects` wired through `class_sheet_modifiers(bardic_song=...)` and the `derive_sheet`
`bardic_song` input for the three songs that can include the bard himself — inspire courage applies
the ladder-scaled morale attack/weapon-damage bonuses and morale saves against charm
(enchantment-school tag) and fear; inspire greatness applies the competence attack/Fortitude rows;
inspire heroics applies the dodge-AC and morale-save rows. Fascinate, countersong, competence,
suggestion, mass suggestion, and song of freedom target others and stay in the profile for the
caller to run.

Two transcription quirks are recorded rather than fixed: the monk ability effects carry per-level
ladder rows whose 'class level N' conditions drift from the table's AC column (the table column is
authoritative and is what the sheet consumes), and the monk table's speed column is an absolute
bonus ladder, so epic continuation rows extend it directly. Epilogue for completeness: epic classes
contribute their own progression columns (epic-monk AC/speed) through the same table path, and
prestige entry requirements are enforced by `record_level_choices` per the prior audit note.

#### Base-class ability sweep (2026-12-03)

All 11 base classes' abilities were re-checked against their prose, following the same
correction-table pattern. The spells-per-day sweep verified all 140 rows cell by cell against the
class tables (bard, cleric, druid, sorcerer, wizard, paladin, ranger): a 0 cell casts only bonus
spells from a high ability modifier, a dash grants no spells of that level including bonus spells,
and the cleric 'N+M' cells split into N regular plus M domain slots — no transcription mismatches,
so the corpus needed no slot corrections.

Row corrections, each anchored to its source sentence: the cleric's Knowledge (religion) turning
synergy became a typed check row (target `check:turning`, scoped to undead, gated on 5+ ranks)
replacing a bonus-typed formula row, matching the `knowledge-religion-to-turning-checks` rule; the
paladin's turn-undead row now states it turns as a cleric of three levels lower instead of "uses
class level", its smite keeps the prose's single Charisma-bonus attack row, both special-mount
penalty rows carry the thirty-day mourning condition, and an impossible "spontaneous conversion" row
was removed (PALADIN.txt states she cannot spontaneously cast); the monk's fast-movement pointer
became a typed enhancement ladder (+10 ft per three monk levels, 3rd through 18th), with wholeness
of body typed (2 x monk level per day) and still mind wired into `class_sheet_modifiers` (+2 Will
against enchantment-school effects); the fighter and wizard generic bonus-feat grants became real
ladders (fighter at 1, 2, 4 ... 20; wizard at 5, 10, 15 and 20 with the
metamagic/item-creation/Spell Mastery choice); the barbarian's damage-reduction rows are a typed 1/—
through 5/— ladder at 7/10/13/16/19 replacing two stale rows; the druid and ranger wild-empathy –4
penalty rows are scoped to magical beasts of Intelligence 1–2; the ranger gained the favored-enemy
+2-to-one-enemy increments at 5/10/15/20; the rogue's sneak-attack immunity row targets critical
hits (its display was mangled prose), opportunist is typed at once per round, and
improved-uncanny-dodge carries "cannot be flanked" plus the four-more-rogue-levels sneak-attack
denial for the rogue (8th) and barbarian (5th); the sorcerer and wizard familiar death save kept its
single conditioned row (DC 15 Fortitude, familiar dies or is dismissed) with the unconditioned
duplicate removed; monk bonus-feat rows carry their choice levels (Combat Reflexes and Deflect
Arrows at 2nd, Improved Disarm and Improved Trip at 6th).

`slot_budget` no longer computes bonus spells inline: `bonus_spell_ladder` reads the
`ability-modifiers-and-bonus-spells` rule's table, `bonusSpellTableFormulaDrift` checks every row
against 1 + (modifier – level) / 4 with level 0 excluded and score below 10 unable to cast, and the
rule's `epicExtension` (EPIC FEATS.txt, Improved Spell Capacity prose) continues the progression for
spell levels above 9th and modifiers above the table's +17 last row. The sweep is pinned by
`tools/test_class_ability_corrections.py` and the slot semantics by `test_spellcasting.py` (0 casts
only bonus spells — bard 2 with Cha 14; a dash grants nothing — bard 1 with Cha 14; domain slots
never take bonus spells).

Recorded, not fixed: some base-class abilities still carry no typed rows (monk slow fall — the
amounts live in the class table's special column — empty body's ethereal jaunt, timeless body,
tongue of the sun and moon, and the always-on druid and ranger movement abilities). They are
prose-anchored descriptions, not known errors, and typing them is follow-up data work. The cleric's
inflict-side spontaneous casting for evil clerics is the same kind of follow-up.

#### Prestige and epic class ability sweep (2026-12-03)

All 14 prestige classes and 11 epic classes were re-checked against their local prose, reusing the
base sweep's correction-table pattern; the local TXT files are the canon baseline, so wording the
SRD renders differently (the epic paladin's "cleric of two levels lower", a 3.0 Epic Level Handbook
survival) is retained as transcribed.

Prestige corrections, each anchored to its source sentence: the dwarven defender's AC bonus is now a
dodge-typed ladder from 1st level (its `gainedLevel` wrongly said 10; the prose starts the bonus at
+1 and the class table's AC Bonus column agrees) and its defensive stance is fully conditioned — the
resistance save, dodge AC, Strength, Constitution and stance HP pool rows carry condition "defensive
stance", the –2 Strength row is retagged to "after the defensive stance ends" (the prose winded
penalty), and the ability carries a typed `entries` block (duration 3 + the newly improved
Constitution modifier, one to five uses per day by level, no movement, no position-shifting skills,
voluntary end) shaped like the rage entry data; the assassin's poison-save ladder targets the
Fortitude save against poison (it targeted all saves) and its death-attack save DC lost a duplicate
"DC scales with class level" row with the surviving display un-truncated from "Int mo" to "Int
modifier"; the shadowdancer, assassin (5th) and dwarven defender (6th) gained typed
improved-uncanny-dodge rows (cannot be flanked, sneak-attack denial except a rogue four levels
higher), matching the base-class pattern; the blackguard's smite-good kept a single Charisma-bonus
attack row (an earlier duplicate with a mangled display existed), its aura of despair is scoped to
"enemies within 10 feet of him", and aura-of-evil, command-undead ("commands undead as a cleric of
two levels lower") and poison-use became typed rows; the duelist's canny defense is typed (Int bonus
x duelist level, unarmored/unshielded while wielding a melee weapon) and its precise strike gained
the +2d6 tier at 10th level with the critical-immunity display unmangled and retargeted to critical
hits; the hierophant's mastery of energy now encodes exactly the prose's two grants — a +4 to
turning checks (typed check row) and a +4 to turning damage rolls (the Damage Rolls row, whose
detail carries the prose scope) — instead of three overlapping rows; the archmage's and hierophant's
spell-like-ability high arcana rows said 4/day and 6/day where both prose sources state twice per
day, so both now carry one 2/day row; the arcane archer gained the enhance-arrow enhancement ladder
(+1 at 1st through +5 at 9th, every two levels) and a typed imbue-arrow grant; the dragon disciple's
breath weapon gained its 6d8 apotheosis tier at 10th level and its 9th-level wings are typed (fly at
normal land speed, average maneuverability).

Epic corrections: the epic monk's fast-movement rows (+10 ft standard, +5 ft for Small and dwarven
monks) now carry the enhancement bonus type their prose states; the epic monk's AC-bonus "+1 every
five levels" row and the epic bonus-feat grant rows remain cadence-pointer rows whose cadence lives
in the description (verified: barbarian 24th/every four, fighter 22nd/every two, monk 25th/every
five, and the three-level classes at 23rd), and the epic level ladders (rage uses to 8/day at 28th,
trap sense to +10 at 30th, wild shape to 9/day at 30th, epic sneak attack to +15d6 at 29th, epic
inspire courage +5 at 26th) are verified as typed ladders reaching level 30; epic spell progressions
record their level-20 caps.

Recorded, not fixed: selection-driven prestige abilities (archmage high arcana options beyond
spell-like-ability, hierophant blast infidel/faith healing/gift of the divine/power of nature,
loremaster secrets) stay prose-anchored with their feat grants typed; the blackguard's fiendish
servant and the epic druid/ranger/paladin companion and mount progressions remain in the follower
stack's typed packages; the dragon disciple's claws-and-bite routine and the arcane archer's
seeker/phase/hail-of-arrows once-per-day rows are correctly leveled to their prose onsets (the
prose, not the table column, states each onset).

#### Spell and feat families audit (2026-12-04)

Every typed spell effect (101 records) and typed feat effect (36 records) was re-checked against its
own prose in the local sources — the typed catalogue's numbers, bonus types, ladders, save formulas,
counters/dispels pairs, and per-family conditions. The resolvers the families feed
(`ability_damage.py`, `condition_spells.py`, `spell_defenses.py`,
`sheet_effects.defensive_concealment`, `weapon_size_remap`, `weapon_alignment_grants`,
`polymorph_forms.alter_self_profile`, `stunning_fist_profile`, the one-shot rows, and
`natural-weapon-enhancement`) consume the verified rows. Roughly 120 of the 137 records were already
faithful, including every caster-level ladder (barkskin, shield of faith, divine favor, jump,
greater magic weapon, magic vestment, greater magic fang, and resist energy — the last pinned
explicitly after an audit-pass misread was caught by the new drift guard, not by the data), the
dice-penalty floors, the Stunning Fist save formula and its monk/non-monk uses split, and the
teleport and scrying tables.

Corrections, each anchored to its source sentence:

- **Crushing despair** is now an untyped –2 penalty. Its prose states "takes a –2 penalty" with no
  bonus type, while good hope's prose explicitly names a "morale bonus"; the penalty rows previously
  asserted morale without an anchor (bane, prayer's foe penalties, and the rage AC penalty were
  already untyped).
- **Protection from alignment** and **magic circle against alignment** (eight spells) carried only
  the two modifiers from the barrier's first effect; the prose's second and third effects are now
  typed as one adjudicate row each: the barrier blocks possession and mental control (suppressing an
  existing effect for the protection's duration, regardless of alignment, and — for magic circles —
  regardless of spell resistance), and summoned creatures of the opposed alignment cannot touch the
  warded creature (magic circle: none of the opposed kind can enter the area; keeping one at bay
  requires overcoming its SR; the contact block ends if the warded creature attacks or forces the
  barrier against the blocked creature).
- **Light** now states its bright radius (20 ft) and dim fringe (20 ft beyond), that it counters and
  dispels darkness of equal or lower level, and that it is inert inside magical darkness. The
  light-versus-darkness countering itself remains a descriptor-level convention in SPELLBOOK.txt,
  not per-spell wiring.
- **Magic fang** and **greater magic fang** record the prose parenthetical that the spell does not
  change an unarmed strike's nonlethal damage to lethal.
- **Stunning Fist** records "no more than once per round"; `stunning_fist_profile` surfaces the cap.

Recorded, not changed: the typed `allowedWhileFlatFooted` on Combat Reflexes is a play reading, not
a corpus fact — the corpus's Combat Reflexes rule and flat-footed condition never mention the feat
opening attacks of opportunity (open question in [pending rules](pending-rules.md)); haste's
"multiple haste effects don't stack" is enforced by `apply_spell` refusing a second active casting
of the same spell ID; divine power's BAB-equals-character-level and turning-as-twice-level stay
reference-only beside its typed Strength and temporary-HP rows; the condition spells' outcome
durations follow their stat lines ("1d4 rounds or 1 round; see text", "1 round/level or 1 round");
and two-weapon defense's +2 fighting-defensively/total-defense tier is verified as sourced. The
twenty-one skill and save feats resolve from their own Benefit lines by construction.

#### Racial trait sweep (2026-12-04)

All 163 traits across the 15 race records were re-checked against their RACES.txt prose: every
trait's typed mechanics were compared with its own text, and every `own`/`effective` aggregate was
re-derived from the trait mechanics and diffed against the stored values (bonus families compared
semantically — type, size flag, skills, amount, and condition presence — with the drow/elf
inheritance split verified separately: `own` holds the race's own traits, `effective` the merged
record, and the drow's weapon-proficiency trait replaces the elf's exactly as its prose states).
Roughly 155 of the 163 traits were already faithful, including every ability-adjustment block (the
minotaur's "(minimum 3)" Intelligence floor and the half-orc's prose-stated floor both typed), the
save bonuses with their against-contexts, the small-size bonus bundles, speed exceptions, natural
armor and hit-dice blocks, and the languages and favored-class records.

Corrections, each anchored to its source sentence:

- **Elf weapon proficiency** listed only the bare weapon names; the prose grants "longbow (including
  composite longbow), and shortbow (including composite shortbow)", so the composite variants are
  now in the typed list (trait mechanic plus `own`/`effective`).
- **Spell-like casting rules were never materialized**: the drow's darkness trait ("caster level
  equal to class levels") and the gnome's SLA cluster ("caster level 1st", save DC "10 + gnome's Cha
  modifier + spell level") carried `spellLikeCasting` mechanics that the aggregates lacked. Both now
  materialize into `own`/`effective`.
- **Goblin's Small-size attack bonus** lost its `sizeModifier` flag in the stored aggregate (its AC
  and Hide siblings kept theirs); restored.

Wired in the same pass: the race records' typed weapon-proficiency lists had **no consumer at all**
— the elf's bonus feats and the minotaur's "greataxe and all simple weapons" never reached a sheet.
`class_weapon_proficiencies` now resolves them through `race_id` beside weapon familiarity: names
match catalogue items exactly or as one-qualifier variants ('longbow' to the longbow and its
composite), and 'simple weapons' expands to the simple category. The drow's replacement rule
inherits correctly through `effective`. An elf wizard's sheet now gains the six elf weapons beside
the wizard's club, crossbows, dagger, and quarterstaff; drift-guard tests pin the elf, minotaur, and
drow grants.

Recorded, not changed — the reference-only racial families (typed in the records, consumed by no
resolver; callers and the DM read them from the core): immunities (elf/drow magic sleep, minotaur
maze spells), racial energy resistance (tiefling and aasimar resistance 5), racial spell resistance
(drow 11 + class levels), the ability-score floors, and the racial SLA casting rule just
materialized; the once-per-day SLA frequencies are audited against spell timing (`timing_audit.py`).
Conditional racial skill bonuses (dwarf stonecunning, gnome Craft (alchemy)) fail closed to
`conditional-racial-skill-bonus` review flags — the corpus has no 'Craft (alchemy)' skill, so the
gnome bonus never silently applies — and conditional racial attack bonuses (dwarf vs orcs and
goblinoids, gnome vs kobolds and goblinoids, halfling with thrown weapons and slings) surface as
adjudication rows with their conditions, never silent modifiers. The elf prose's "all elves are
familiar with these weapons" has no mechanical consequence (all four are already martial), matching
the corpus's dwarf/gnome-only `weaponFamiliarity` records.

#### Item timing and discovery audit (2026-12-04)

Every magic-item activation-timing record was re-checked against its prose anchors (SCROLLS STAVES
AND WANDS.txt, POTIONS RINGS AND RODS.txt, MAGICAL ARMOR.txt, MAGICAL WEAPONS.txt, WONDROUS
ITEMS.txt), and the consumers were walked end to end: `item_command_word`, `magic_item_use`,
`scroll_inscriptions`, `item_delayed`, `item_checkout`, `loot_visibility`, and the ledger's
activation and identification wrappers. The identification chain was verified with no finding:
SPECIFIC CURSED ITEMS.txt grounds identify's 1%-per-caster-level reveal (cursed items only) beside
analyze dweomer, non-cursed items reveal to the Identify spell's "determines all magic properties"
without a roll, and `campaign_ledger.identify_item` implements both correctly. Already faithful: the
spell-trigger policy (wand/staff prose states the standard action "doesn't provoke" and defers
longer casting times to the spell), the consumable policy (standard action, provokes, unconscious
recipient full-round), ring command-word (no provoke), wondrous caller-prose facts, the UMD numbers
with the 24-hour retry lock, the scroll activation check (DC = CL + 1, a natural 1 always fails, DC
5 Wisdom on failure) and its seven mishaps including the delayed 1d12-hour one, the staff's wielder
CL/ability-score save DCs with the minimum caster level of 8th, and the rage activation blockers
consuming `blockedActivationMethodIds`.

Two policies had asserted facts the corpus never states, each now fail-closed:

- **Command-word armor, shield, and weapon provocation** was typed `provokes: true`, but the prose
  (MAGICAL ARMOR.txt:21, MAGICAL WEAPONS.txt:25) states only "(a standard action)" and never
  mentions attacks of opportunity — the corpus's AoO rules defer to a Table: Actions in Combat it
  never transcribed. The flag is now `None` with `provokesRequiresRuling: true`; the plan surfaces
  `confirm-provocation-from-the-item-prose` and the caller confirms with `caller_provokes`. The
  standard action itself stays grounded. Rings keep their prose-grounded no-provoke.
- **Spell-completion items (scrolls, oils) defaulted to a standard action**, but the scroll prose
  contains no activation-action statement at all; it grounds only that activation "is subject to
  disruption just as casting a normally prepared spell would be" and that the effect "works exactly
  like a spell prepared and cast the normal way" (SCROLLS STAVES AND WANDS.txt:19, :31). The action
  now follows the activated spell's own typed casting time (`actionFrom: 'spell-casting-time'`),
  with the spell-completion `provokes` also left for a ruling; a scroll spell with an untyped
  casting action additionally raises `activation-action-unknown-confirm-from-the-item-prose`.

The confirmation surfaces through the whole stack, not just the plans: `single_use_plan`,
`scroll_entry_plan`, `use_scroll_inscription`, `begin_delayed_use`, and
`campaign_ledger.begin_delayed_activation` all accept the `caller_provokes` ruling, and
`command_word_plan`/`speak_command_word` take action and provocation as independent confirmations (a
caller may confirm the standard action while the provocation still needs a ruling). Drift-guard
tests pin the fail-closed plans, the confirmed variants, and the spell-typed scroll action.

`mechanics.timing` was verified against TIMING.txt in the same pass: the unit table, both clocks,
campaign advance and encounter handoff, the casting-completion clock mapping, `castingInjury`'s
Concentration DC (base 10, continuous damage halved, an ended continuous source ignored), and
`spellRecoveryByClassId` all match the prose exactly, including the assassin→bard inheritance and
the NPC-class profiles from their own sources. One correction: TIMING.txt:5's "a standard action can
be exchanged for a move action" was missing from `regularTurn` — typed as `standardExchangesForMove`
with prose anchors added to the turn records.

Recorded, not changed: the corpus has no Table: Actions in Combat, so spell-casting provocation
itself is untyped (open question in [pending rules](pending-rules.md)); combatActionsById stays
sourced to the transcribed combat files; the cadence candidates and manual casting/duration spell
indices remain extraction tooling, not canon claims.

### Whole-core structural audit (2026-12-04)

A full audit of `dnd-core.json` as an artifact — referential integrity, provenance, corpus coverage,
tooltip resolution, and consumer health — complementing the per-family prose sweeps that cover the
records' _content_. Swept: every typed id reference in the file (13,771 across 5,230 distinct ids in
404 record registries), every `ruleTooltips` pointer (all 19,799 `corePath` / `sourcePath` entries
resolve), corpus coverage (all 93 canon TXT files are cited somewhere in the core; no citation names
a missing file), and a provenance census of every record registry with five or more records (5,570
records: 5,008 carry their own source anchor, the rest are covered by a parent- or table-level
anchor — synergy rows deliberately carry none because the build itself refuses any drift from
SKILLS.txt's Synergy sentences).

One dangling family found and fixed: the paladin's "use detect evil, as the spell" and the
blackguard's "use detect good as a spell-like ability" SLA effects (plus their two
`referenceIndexes` mirror rows) targeted the composite spell id `detect-chaos-evil-good-law`, which
exists in no spell record — a leftover from the pre-generator hand-built JSON that survived every
regeneration because the field is carried over and no audit checked that reference class. The
targets now name the spells the prose names (`detect-evil`, `detect-good`), and `audit_core` gained
a `danglingAbilitySpellTargets` check asserting that every class-ability and reference-index spell
target resolves, so this reference class can never dangle silently again.

Provenance gap closed: domain records were the last large registry without record-level anchoring
(16 of 39 carried no anchor at all — exactly those without typed powers or a prerequisite line).
Each domain now stamps its DOMAINS.txt heading line, and `source_audit` re-derives every domain's
granted power from its own block (39 compared, contained), the same per-run enforcement the spells,
conditions, feats, class abilities, race traits, and special abilities already had.

Recorded, not changed: the wildcard pointer conventions in `mechanics.rules`
(`/progression/classes/*/alignments`) are resolver expansions, not broken paths; the `$skillId` and
`*` placeholders (skill focus choices, masterwork tool coverage) are typed caller-choice
conventions; `ownerId` fields on class-derived index rows hold class ids by established naming.

### Source re-derivation sweep (2026-12-04)

The five record families whose numbers no per-run check re-derived were swept with independent
re-parsers (the `test_magic_item_fidelity` pattern: parse the canon tables fresh, diff against the
stored records, and leave the checks in as drift guards in
[`tools/test_source_rederivation.py`](tools/test_source_rederivation.py)). Every family came back
faithful, with zero corrections:

- **Class progression ladders (42 classes, 575 rows).** Every stored row — BAB and iterated attacks,
  Fort/Ref/Will, the Special column, and the epic attack/save bonuses against EPIC SAVE AND ATTACK
  BONUSES.txt's shared table — matches its class TXT table, as do all hit dice and skill-point
  bases. The x4 first-level skill multiplier is pinned to MULTICLASS CHARACTERS.txt's "characters
  who begin their careers in that class" wording: base classes and NPC classes qualify; prestige and
  epic classes carry no multiplier.
- **Diseases and poisons (44 records).** Every DC, incubation, damage line, delivery vector, price,
  creation DC, note number and footnote text, and each disease's description (contained in its
  Types-of-Diseases paragraph) matches SPECIAL ABILITIES.txt's tables.
- **Spell list membership (611 spells).** Every `Class Spell Level` tag, the derived listId/level
  pairs, and every `Domain:` level (including comma-separated and empty forms) re-derives exactly
  from the SPELLBOOK.txt blocks.
- **Skill headings (36 skills).** Key ability, trained-only, and armor-check-penalty flags all match
  the SKILLS.txt heading annotations.
- **Shared rules (51 records).** Every anchor resolves in its cited file (line in range, heading
  present, cited table heading exists), and the typed bonus-spell table's 23 rows — score ranges,
  modifiers, per-level bonus spells, and the canCast flag — re-derive from RULES.txt's table.

Recorded, not changed: `mechanics.rules` `name` fields are engine labels ("Character Advancement",
"Favourable and Unfavourable Conditions" beside FAVORABLE AND UNFAVORABLE CONDITIONS in prose), not
prose quotes — only the anchors and typed tables are checked; creature raw stat blocks stay
confirm-gated by design and are not re-derived.

### Untyped spell and feat typing batch (2026-12-04)

The implementation backlog began systematically with the family whose delivery engine already
exists: save-or-condition spells whose outcomes are the fully typed conditions. Twenty spells joined
`spellEffectsBySpellId` (101 → 121) through the `condition-delivery` pattern
(`condition_spells.condition_spell_actor`), every row fail-closed to adjudication — the save and its
outcomes are typed, the caller rolls and answers the gates:

**daze, daze-monster, sleep, stinking-cloud, confusion, confusion-lesser, touch-of-fatigue,
waves-of-fatigue, waves-of-exhaustion, flare, sound-burst, shout, shout-greater, glitterdust, scare,
hypnotism, hypnotic-pattern, animal-trance, rainbow-pattern, tashas-hideous-laughter.**

Each row carries exactly the restrictions its prose states as fail-closed gates the caller answers
for the target (the row refuses rather than guess): creature-type allow/exclude lists (daze's
humanoids, the living-creature waves, sleep's construct/undead exclusion), required senses
(sightless targets for flare and the patterns, hearing for sound burst), Intelligence bands
(animal-trance's 1–2 cap, tasha's 3+ floor), Hit-Die ceilings (daze 4, daze-monster 6, scare 5),
already-affected refusals (the fatigue and exhaustion spells, flare, sleep vs unconscious), and
Hit-Dice pools with their selection order for the area spells (sleep 4, the fascinate family's
2d4/2d6/24 pools — allocations stay caller-side). Durations keep their canon units: flat minutes
(flare's 1 minute), dice rolls (stinking cloud's 1d4+1 after leaving the area, the deafness rolls),
per-caster-level rounds, and no-expiry instances for conditions that recover per their own rules
(the waves). Greater shout demonstrates multi-row spells: its stun and deafness are two rows
applying the same save, the saved deafness carrying the prose's halved duration as
`durationMultiplier: 0.5` on the rolled 4d6. Tasha's hideous laughter delivers the bespoke "prone,
can take no actions, not helpless" outcome as prone plus dazed, both ending with the spell. The
sleep row records its awakening rules (slapping or wounding, the standard-action awakening).

Resolver-side: `condition_spell_actor` now applies every condition-delivery row of a spell (same
save result per row, per-row duration rolls when several rows roll), and takes the gates
(`target_creature_types`, `target_senses`, `target_intelligence`) with fail-closed refusals when the
row declares a restriction the caller hasn't answered.

The feat side typed six (36 → 42), all new `conditional-bonus`-family rows that never auto-apply and
record the exact numbers with their exact triggers: **combat-casting** (+4 Concentration on the
defensive/grappling/pinned), **endurance** (+4 on the prose's exact check and save list, plus the
light/medium armor-sleep flag), **run** (the x5/x4 running multipliers by load with retained
Dexterity to AC, and +4 Jump after a running start), **augment-summoning** (+4 enhancement Str and
Con targeted at the summoned creature, so it can never land on the caster's sheet), **blind-fight**
(the concealment reroll, the melee-invisible-attacker neutralization, three-quarters speed in poor
visibility, no use against blink), and **diehard** — the one feat wired into a resolver:
`resolve_damage(diehard=True)` automatically stabilizes between –1 and –9 hit points, refuses to
rescue a massive-damage death, and leaves the act-as-disabled choice as the caller's
`consciousBelowZero` flag exactly as the prose requires (decided immediately at negative hit
points).

Recorded feat triage for the remaining untyped records: thirty of the 91 are already wired through
other records (the nine metamagic feats and Improved Metamagic in `magic.metamagicByFeatId`,
Improved Spell Capacity and Spell Knowledge in `magic.epicSpellFeatRules`, the eight item-creation
feats in the creation policies, the eight proficiency feats in the proficiency resolvers, Improved
Familiar in the companion options, Multiattack in the creature overlays); roughly fifty
combat-option feats (Power Attack, Combat Expertise, Weapon Finesse, the Improved maneuver feats,
the two-weapon-fighting family, mounted feats, the shot-and-run mobility set) stay reference-only
because their tradeoffs live in attack and movement declarations the caller makes — typed rows would
either duplicate caller decisions or assert sheet numbers the prose scopes to declared actions; and
eschew-materials (a corpus table rule about unpriced components) and spell-mastery (preparation
without a spellbook) await the component and preparation resolvers, noted here as the next wiring
candidates.

### Second typing batch: holds, bands, and the great auras (2026-12-04)

Fourteen more spells joined the typed catalogue (121 → 135), extending the delivery engines rather
than only feeding them:

- **The hold family (4 spells).** `hold-person`, `hold-person-mass`, `hold-monster`, and
  `hold-monster-mass` deliver paralysis for 1 round/level through `condition-delivery` with the
  prose's retry clause typed as an escape save: the subject attempts a new saving throw each round
  on its turn (a full-round action that does not provoke) and a success ends the effect.
  `condition_spells.attempt_condition_escape` answers it against the DC the instance already
  carries, ending every instance the spell attached. Target scopes stay fail-closed gates (humanoids
  for the person pair; the monster pair refuses undead and constructs where stated; the mass forms'
  target-point pools are caller allocations).
- **Banded delivery.** `color-spray` types its Hit-Dice bands as ordered condition stages over
  cumulative windows (2 HD or less: blinded/stunned/unconscious 2d4 rounds — unconscious only for
  living creatures — then blinded/stunned 1d4 rounds, then stunned 1 round; 3–4 HD and 5+ HD bands
  collapse accordingly; sightless creatures are refused). `power-word-blind` and `power-word-stun`
  band on the target's current hit points with no save, exactly the prose's durations per band and
  no effect above the stated ceilings; `power-word-kill` types as a `death-effect` row with the
  100-hit-point boundary — the caller marks death through the injury state, so no condition instance
  pretends to carry it.
- **The four great auras (holy/unholy aura, shield of law, cloak of chaos).** Five rows each: the
  blanket +4 deflection and +4 resistance bonuses (recipient-sheet — the prose states they apply
  against all attacks), SR 25 typed as `qualified-spell-resistance` so it never reads as blanket
  spell resistance (it applies only to spells of one alignment and casters of that alignment), the
  protection-family mental-control block, and a `strike-retaliation` row against a successful melee
  attack by that alignment — blinded as blindness/deafness (holy), 1d6 Strength damage (unholy),
  slowed as the slow spell (shield of law), confused 1 round (cloak), each with its stated save.
- **shield-other** types its +1 deflection/+1 resistance beside the half-damage split: an adjudicate
  row limited to hit-point damage, excluding charm, temporary ability damage, level draining, death
  effects, and lowered-Constitution reductions exactly as the prose lists, ending when warder and
  warded move out of range.
- **heroes' feast** types the +1 morale attack and Will bonuses, 1d8+1-per-two-caster-levels
  (maximum +10) temporary hit points — the pool resolver gained a `casterLevelSteps` qualifier
  (aid's +1-per-level rows unchanged) — poison and fear immunity, a `conditionCuresBySpellId` entry
  for the nausea cure and disease clearing, and the 12-hour benefit window with the one-hour
  consumption and interruption-ruins rules recorded on the row.

Recorded, not changed: heroes' feast's "sickness" clause has no typed condition behind it (the
nauseated state and the disease ledger are typed; the row notes the prose's full wording), and the
mass holds' 30-foot target-point pools remain caller allocations the rows describe but never
compute.

### Third typing batch: sanctified ground and the prismatic family (2026-12-04)

Eight more spells joined the typed catalogue (135 → 143) — area enchantments and death delivery this
time:

- **consecrate and desecrate** type their full area arithmetic: the turning-check bonus/penalty (+3
  sacred / –3 profane), the undead-in-area modifiers on attack, damage, and saves (desecrate names
  the profane type; consecrate's penalty carries none because the prose names none), the creation
  and summoning blocks (consecrate) or the +1 hit point per Hit Die for created and summoned undead
  plus the doubled animate-dead capacity (desecrate: 4 HD per caster level against the base 2).
  Every modifier row carries the fixture-doubling flag; the curse-the-area secondary function is its
  own row on each spell, and the counters-and-dispels pair is recorded spell-against-spell.
- **hallow and unhallow** type the site ward as a magic-circle row, the turning/command/rebuke
  modifiers with their sacred or profane types and the prose's two riders (spell resistance does not
  apply to these effects; the druid version is excluded), hallow's interment protection, and the
  one-year fixed site effect chosen from the prose's 26-spell list — the two lists differ exactly
  where the prose differs (detect evil versus detect good). Both counters record that they counter
  but do not dispel the opposite site spell.
- **implosion** types as a death-effect row: fortitude negates per concentrated round (up to 4), one
  corporeal creature per round, once per target per casting, with no effect on gaseous or
  incorporeal creatures and the instantaneous-kill-cannot-be-dispelled note.
- **prismatic spray** types its automatic blindness (8 HD or less, no save — a new skip-not-refuse
  band, `appliesUpToHitDice`) and the 1d8 beam table with every color's damage, save, and the
  green/blue/indigo/violet rider effects.
- **prismatic wall and prismatic sphere** share the ordered seven-color table (stopping effects,
  damage and saves, negated-by spells, the violet field) and the under-8-HD sight-gated blindness —
  2d4 rounds at the wall, 2d4x10 minutes around the sphere — plus the sphere's projection block and
  both spells' color-by-color destruction, per-color SR checks, and antimagic/dispel riders.

Resolver extensions: skip-not-refuse Hit-Die bands (`appliesUpToHitDice` / `appliesBelowHitDice`),
automatic no-save rows, and a duration multiplier on minutes dice for the sphere's ten-minute steps.

Recorded, not changed: the prismatic tables are caller-rolled adjudication data (the beam roll and
color walk stay in the caller's hands), and consecrate's "curses the area" function records the
deity-connection cut without modeling what the severed connection then allows.

### Fourth typing batch: the word spells and the sight-and-mind family (2026-12-04)

Seven more spells joined the typed catalogue (143 → 150) — the strongest banding extension yet:

- **The four word spells (blasphemy, dictum, holy word, word of chaos)** type as
  caster-level-relative Hit-Dice bands: the band keys on target Hit Dice against the caster's level
  ("equal to caster level", "up to caster level –1", "–5", "–10"), effects are cumulative and
  concurrent so each band lists its full effect set, and no save governs the effects. Each word
  carries its own effect vocabulary from its prose (blasphemy's daze and the 2d6-Strength decrease
  for 2d4 rounds; dictum's slow and deafened; holy word's blinded and deafened; word of chaos's
  confused 1d10 minutes tagged mind-affecting, stunned, deafened) plus the killed effect as
  caller-side data (living creatures die, undead are destroyed — the caller marks death through the
  injury state). Slowed stays caller-side as an applies-spell rider, exactly as in the aura
  retaliation rows. Each spell also types its home-plane banishment rider: extraplanar creatures of
  the excluded alignment banished regardless of hearing, Will save at a –4 penalty, 24-hour no
  return. The alignment gate (`excludesAlignmentTags`) and holy word's and word of chaos's hearing
  requirement are fail-closed gates the caller answers; creatures above the caster's level are
  unaffected (band-skip, not refusal).
- **eyebite** types its per-round strikes as Hit-Dice bands with concurrent effects: sickened 10
  minutes per caster level at every band (with the prose's cure rules — remove disease and heal do
  not work, remove curse does), panicked 1d4 rounds plus the after-panic shaken window that starts
  when the panic ends and during which the subject re-panics on sight, and the ≤4-HD comatose state
  typed as flagged unconscious (cannot be awakened short of dispelling, not a sleep effect, elves
  not immune). Fortitude negates per strike; the target must be living.
- **ray-of-exhaustion** types the fort-partial pair (saved fatigued, failed exhausted) with the
  prose's interactions: an already-fatigued target is exhausted regardless of the save
  (`ifAlreadyConditionId`), an already-exhausted target is refused, and the effect ends exactly with
  the spell's one-minute-per-level duration.
- **scintillating-pattern** types the Hit-Dice pool (one per caster level, maximum 20) with the
  fewest-first, closest-first, wasted-remainder allocation and the color-spray-shaped bands — the
  ≤6-HD unconscious stage carries the nonliving substitution (treat unconscious as stunned) — and
  the sight gate.

Resolver extensions: `relativeHitDiceBands` (caster-level-relative selection, strongest band wins),
concurrent band effect lists with per-effect roll indexing and `startsAfterConditionId` windows,
`nonlivingSubstituteConditionId`, `ifAlreadyConditionId` upgrades, alignment-tag gates, and outcome
extras (fear tags, cure exclusions, awakening flags) flowing onto the instances. The band paths also
now honor negating saves, which color spray's saved save always should have skipped.

Recorded, not changed: blasphemy's Strength decrease is recorded as a bounded rider (the prose's
"score decreases by 2d6 points for 2d4 rounds" is neither ability damage nor drain in the strict
recovery tables), and the word spells' killed effect never becomes a condition instance.

### Fifth typing batch: aligned smites, ghoul touch, and the command spells (2026-12-04)

Seven more spells joined the typed catalogue (150 → 157) — the small condition-delivery stragglers:

- **The aligned smites (unholy blight, holy smite, order's wrath)** type their condition riders with
  the partial-save semantics exactly as the prose splits them: the rider (sickened 1d4 rounds /
  blinded 1 round / dazed 1 round) appears only on a failed save, the damage is caller-side with the
  neutral half-damage and saved quarter-damage recorded in the note, each spell gates on its
  excluded alignment (fail-closed like the word spells), and unholy blight carries the prose cure
  rules (remove disease and heal don't work; remove curse does).
- **ghoul touch** types the melee-touch paralysis (Fortitude negates, living humanoids only, 1d6+2
  rounds through a new flat-add on the rolled duration) with the carrion stench left to the caller —
  it sickens bystanders in a 10-foot radius, not the subject — and the neutralize-poison and
  poison-immunity rules recorded on the row.
- **otto's irresistible dance** (no save in the corpus) types the exact numeric penalties — –4 AC,
  –10 Reflex, the held shield's AC bonus negated, provoking attacks of opportunity each round — as
  an adjudicate row bounded by the rolled 1d4+1 rounds, with the caper-in-place compulsion as
  adjudication data rather than an invented condition.
- **status** types the monitoring row: the prose's typed condition list (disabled, staggered,
  unconscious, dying, nauseated, panicked, stunned, confused), the poisoned/diseased state ledgers,
  and the plane, distance, and death rules — while the spell instance keeps its honest one-hour-per-
  level duration.
- **lesser geas** types the command row: Will negates, the 7-Hit-Die ceiling, the must-understand
  requirement, the cannot-compel-certain-death limit, the one-day-per-level cap for open-ended
  tasks, the –2-per-day disobedience penalty progression (–8 cap, floor 1, cleared 24 hours after
  resuming), dispel-magic's failure, and the exact ending-spell list. The instance rides the
  dismissible day-per-level duration.

Resolver extension: `durationRoundsFlatAdd` for the prose's "XdY+Z rounds" durations (ghoul touch,
Otto's dance).

Recorded, not changed: the smites' damage arithmetic (1d8 per two levels, the outsider variant, the
neutral split) stays caller-side as it is everywhere damage is dealt by an area spell, and Otto's
dance compulsion never claims the staggered condition the prose doesn't name.

### Sixth typing batch: prescience, the alignment dispels, and animal growth (2026-12-04)

Seven more spells joined the typed catalogue (157 → 164), exhausting the prose-verified scoping
list:

- **foresight** types the sixth sense as a `never-flat-footed` row (never surprised, never
  flat-footed) beside the +2 insight bonuses to AC and Reflex saves, each carried with the prose's
  loss condition (lost whenever a Dexterity bonus to AC would be lost) and the caster-subject scope
  (cast on another creature the subject receives warnings only — the communication requirement and
  the no-bonus rule are recorded on the row).
- **moment of prescience** types as a one-shot grant whose bonus is the caster level, maximum +25
  (`caster-level-steps` amount resolved at the roll), on any single attack roll, opposed ability or
  skill check, saving throw, or AC against one attack even flat-footed — scope choices recorded, no
  action to activate, chosen before the roll, and using it ends the spell through the established
  `endsSpellWhenUsed` discharge.
- **The alignment dispels (dispel chaos/evil/good/law)** type three rows each. Recorded source
  quirk, typed faithfully: the long description repeats the dispel-evil first effect verbatim in all
  four siblings ("a +4 deflection bonus to AC against attacks by evil creatures"), so all four
  deflection rows gate on evil attackers while each row notes that its short description names the
  opposed alignment. The banishment touch (Will negates, SR applies, discharges) and the one-touch
  auto-dispel of an evil enchantment or evil spell (no save, no SR, the dispel-magic immunity
  exception, discharges) complete the trio.
- **animal growth** types as a one-step `size-change` row (animal targets, +8 Str / –2 Dex / +4 Con
  with the two extra hit points per Hit Die riding the normal Constitution math, eight-times weight,
  gear resized, speed unchanged, the size-change exclusive group with no stacking) beside the
  natural-armor enhancement, DR 10/magic, and the +4 resistance bonus; the Gargantuan cap, the
  burst-or-constrained rule, and the no-command rule are row notes.

Recorded, not changed: the dispels' banishment and auto-dispel rows carry the touch delivery but no
touch-attack arithmetic (the caller rolls melee touch attacks as it does for every touch spell), and
foresight's warning communication is never modeled — only recorded.

### Dispel transcription correction and the summoning wiring (2026-12-04)

**Transcription correction.** The transcription error that repeated the dispel-evil wording in the
long descriptions, targets, and (for dispel good and dispel law) short descriptions of the three
sibling dispels is fixed in the canon: each spell's text now names its own opposed alignment
(chaotic, good, lawful), the self-referential dispel-magic exception names the spell itself, the
override paragraphs and the target/override field notes are gone, and the carried spell records'
target fields are corrected per spell in the generator (the metadata fields are carried-forward base
data, so the correction lives beside the spell loop with a dated comment). The typed rows now gate
each spell on its own opposed alignment, and drift guards pin every fixed field against the source
text.

**Summoning wiring.** The summon machinery is in place for the transcribed stat blocks to plug into:

- `companions.summonTemplatesById` types the **celestial-creature** and **fiendish-creature**
  templates from the normalized `companions.templateCatalogue` records in dnd-core.json (MM p31 /
  p107): the forced alignment axis and the good/evil eligibility mirror, animals and vermin becoming
  magical beasts while other types keep theirs, the extraplanar-on-the-Material-Plane trait,
  darkvision 60, the Intelligence minimum of 3, the +2 level adjustment, the CR bands (+1 at 4–7 Hit
  Dice, +2 at 8+), the once-per-day smite (+Hit Dice damage, maximum +20), spell resistance HD + 5
  (maximum 25), the Hit-Dice-banded energy resistance and damage reduction tables (celestial
  5/5/10/10 against acid, cold, and electricity; fiendish 5/10/15/20 against cold and fire; DR
  5/magic from 4 Hit Dice and 10/magic from 12), and the natural-weapons-count-as-magic rider.
- `tools.summon_templates.apply_summon_template` layers a template over a base creature block: it
  reads the creature type and Hit Dice from the block, refuses non-eligible types and unreadable
  blocks outright, selects the band, and returns an overlay that keeps the base creature untouched —
  type change, forced alignment (the law/chaos half supplied by the caller, defaulting to neutral),
  darkvision, the Intelligence floor (a mindless base reaches 3), band resistance and damage
  reduction, spell resistance, the smite record with its per-Hit-Dice damage, and the level
  adjustment and CR band as recorded data.
- All **18 summon spells** are now typed (164 → 182) with `summon-list` rows carrying their level
  lists verbatim from the corpus — every entry with its name string, template reference, alignment
  tag (the tab column on the summon monster lists; the bracketed tags elsewhere, defaulting to
  neutral per the nature's-ally prose), and aquatic-only flag — plus the three pixie dance footnotes
  as row-level footnotes and the shared prose rules (appears where designated and acts on the
  caster's turn, attacks to the best of its ability, cannot summon or conjure, no teleportation or
  planar travel, needs a supporting environment, the spell takes the summoned creature's alignment
  type).

Recorded, not changed: the lists reference creatures by their corpus names — name-to-block
resolution lands as the remaining stat blocks are transcribed, and the list rows carry no count or
level-swap arithmetic the corpus text does not state.

### ELEMENTALS.txt: the transcribed summoned elemental blocks (2026-12-04)

The DM's ELEMENTALS.txt transcription is wired into the canon: all 24 stat blocks (Small, Medium,
Large, Huge, Greater, and Elder across air, earth, fire, and water) parse into
`companions.summonCreaturesById` — every field the sheet needs (Hit Dice with average hit points,
initiative, speeds, armor class with its component breakdown, BAB/grapple, attacks, space/reach,
special attacks and qualities, saves, ability scores, skills, feats, environment, organization, CR,
treasure, alignment, advancement, the `—` level adjustment) with each block's `statBlockText` kept
verbatim. Each element also carries its COMBAT prose verbatim with the size tables parsed
(`companions.summonElementSectionsById`: the air whirlwind and water vortex save DC/damage/height
columns, the fire burn save DCs, the earth heights and weights), and the shared Features/Traits
bullets ride along as `companions.summonSharedTraits` (8-sided Hit Dice, BAB equal to 3/4 Hit Dice
as a cleric, good Fort saves for earth and water or Reflex saves for air and fire, the 2 + Int skill
progression, darkvision 60, immunity to poison/sleep/paralysis/stunning, crit and flanking immunity,
the no-dual-nature language that fails raise dead/reincarnate/resurrection but allows limited
wish/wish/miracle/true resurrection, natural-weapon-only proficiency, armor proficiency as worn plus
lighter, and no eating, sleeping, or breathing).

- `tools.summon_creatures.resolve_summon_entry` resolves a verbatim summon-list entry name to its
  creature block across three registries in order — the transcribed summon creatures, the companion
  blocks, and the improved-familiar blocks — with an explicit alias table for the corpus's inverted
  dire-animal and dinosaur names, the aquatic `1` suffix, and the `(any)` scope markers. A
  Celestial/Fiendish prefix applies `apply_summon_template` to the resolved block. The fractional
  ¼d8 Hit Dice of the raven and toad count as one die for template math and are recorded
  (`fractionalHitDice`). `resolve_summon_list` resolves a whole spell's list and reports the entries
  whose blocks are not transcribed yet.
- Coverage: 123 of the 208 summon-list entries resolve on the current corpus. The remaining 83 — the
  outsider and fey entries (demons, devils, archons, guardinals, eladrins, the djinni, the night
  hag, the xill), the giant vermin and insects beyond the small familiar blocks, the
  whales/dolphins/sea cats and other aquatic animals outside the companion registry, the
  salamanders, thoqqua, tojanidas, xorns, arrowhawks, unicorns, and the rest — fail closed with an
  "awaiting transcription" error and land in the resolver's missing list; they resolve as the DM's
  transcription lands.
- **Transcription correction.** The Large Air Elemental's Full Attack read "+2 slams +12 melee
  (2d6+2)" — a one-character slip of "2 slams" (the block's own Attack line reads "Slam +12 melee
  (2d6+2)", and every other Large-and-up elemental carries a two-slam Full Attack). Fixed in
  ELEMENTALS.txt per the transcription-fix rule; the parse and the drift test pin it.
- Recorded, not changed: the earth and water armor-class lines carry a doubled comma before "touch"
  (12 lines) — parsed through, `armorClassText` kept verbatim; the elder water block's title line is
  "ELDER" (all caps, unlike the other 23 blocks); Greater and Elder elementals stat as Huge on their
  Size/Type line, so records carry both `sizeId` (from the Size/Type line) and `sizeRank` (from the
  name) and the summon-list sizes resolve on `sizeRank` — "Elemental, Huge (any)" covers four
  blocks, not six; the small elementals remain in both `improvedFamiliarOptionsById` (as familiar
  options with their own blocks) and `summonCreaturesById` (as transcribed summon blocks) without
  deduping, the summon records linking their improved-familiar option by id.
- `tools/test_elementals.py` (22 tests) pins prose-verified blocks (small air CR 1 with 2d8 (9 hp)
  and fly 100; greater air CR 9 with 21d8+84 (178 hp); elder water CR 11 with 24d8+120 (228 hp)),
  the shared prose, all four size tables (air whirlwind 11/13/16/22/25/28; fire burn
  11/14/17/22/24/26; earth weights to 60,000 lb.; water vortex 13/15/19/25/28/31), the recorded
  anomalies, the correction, and the resolver's aliasing, templating, coverage, and fail-closed
  behavior. 1079 tests OK.

### ELEMENTALS.txt appendix: the named elemental creatures (2026-12-04)

The DM's follow-up upload appended five named elemental creatures after the six size-rank sections,
and they parse into `companions.summonCreaturesById` beside the 24 classic blocks (29 records):
**belker** (Large Air, CR 6, usually neutral evil), **crysmal** (Small Earth with the Psionic
subtype, CR 3, any lawful, Underground, double goods in gems), **invisible stalker** (Large Air, CR
7, em-dash Special Attacks), **magmin** (Small Fire, CR 3, always chaotic neutral), and **thoqqua**
(Medium Elemental (Earth, Extraplanar, Fire), CR 2, burrow 20). The parser generalized: the
Size/Type line takes any subtype list (the element comes from the first elemental subtype), an
em-dash Special Attacks value parses as an empty list, and attack routines the sheet cannot reduce
to one weapon — the magmin's touch-or-slam `or` alternatives and the belker's three-weapon
`and`-joined Full Attack — stay verbatim in the text fields, flagged with `attackAlternatives` and
`fullAttackMultiweapon` rather than parsed into weapon records. Each record carries its Size/Type
line verbatim as `classification`, and the small crysmal gets no `improvedFamiliarOptionId` — it is
not one of the corpus's improved-familiar small elementals.

- Summon-list coverage rises **123 → 126 of 208 entries**: the invisible stalker (summon monster
  VI), thoqqua (summon monster II), and magmin (summon monster IV) now resolve; 81 entries remain,
  failing closed with "awaiting transcription" (OUTSIDERS.txt is in progress).
- **Merge reversion recorded:** the follow-up upload was made from a copy that predated the Large
  Air Elemental Full-Attack fix, so the merge that landed it restored the raw "+2 slams +12 melee
  (2d6+2)" line and the unnormalized `Label: \t` spacing. The transcription fix was re-applied and
  the file re-normalized through the canon formatter; the drift test pins it again.
- Recorded, not changed: the appendix blocks keep their all-caps title lines (with no tab-indented
  alt name), the crysmal's Psionic subtype, the thoqqua's dual earth/fire subtyping with the fire
  plane environment, and the belker/stalker/magmin/thoqqua prose with its embedded COMBAT headers.
- `tools/test_elementals.py` grows to 29 tests with an appendix class pinning each creature's
  verified values, the no-bleed bounding of the elder water block, and the resolver's new coverage.
  1086 tests OK.

### OUTSIDERS.txt wired and the summoned creatures proven to run (2026-12-04)

The DM's OUTSIDERS.txt transcription — 56 outsider stat blocks from the generic outsiders through
the demons, devils, angels, archons, genies, salamanders, tojanidas, and xorns — is wired into the
canon with the same machinery as ELEMENTALS.txt: `companions.outsidersById` (every stat-line field
plus `statBlockText` verbatim), `companions.outsiderSectionsById` (the seven group intros —
arrowhawk, angel, archon, genie, salamander, tojanida, xorn — with their shared prose and COMBAT
text), and `companions.outsiderSharedTraits` (the outsider Features/Traits header). The shared
stat-line field parsers moved into `tools.statblock_fields`, used by both creature files; a block
starts on the line directly before its `Size/Type:` line, all-caps titles keep their parenthetical
true names as `alternateName` (`BARBED DEVIL (HAMATULA)`), and tab-prefixed variant titles follow
the established grouped-entry convention. The type word comes from the block itself (the retriever
is Huge Construct), subtype lists parse verbatim (Devil/Extraplanar/Evil/Lawful, the couatl's and
janni's plain `(Native)` among them), Space/Reach notes ride along as `spaceReachNote` (the barbed
devil's whip reach, the chain devil's chains), and fractional spaces (the `2-1/2 ft.` Tiny
creatures) parse.

- The summon-list resolver gained the inverted group-title aliases (`Archon, hound` → Hound Archon,
  `Devil, barbed` → Barbed Devil, the salamander/tojanida/xorn/arrowhawk variants) and reads the
  outsiders registry third. Coverage: **167 of the 208 summon-list entries resolve**; the remaining
  41 are exactly the vermin, animals, and fey families the DM is transcribing next (monstrous
  centipedes/scorpions/spiders beyond the small familiar blocks, the giant bees and beetles, whales
  and sea cats, the sprites, the unicorn, the roc, the girallon), all failing closed with "awaiting
  transcription".
- **Every resolved summoned creature now runs, proven arithmetically.** New
  `tools/test_summon_creatures.py` (12 tests) checks each of the 85 transcribed records against the
  arithmetic its own prose implies: average hit points from the dice text; base attack bonus by the
  block's own creature type (outsiders a full Hit Die, elementals and constructs 3/4 — the retriever
  is the construct rule's proof); grapple (BAB + Strength + size, +4 Improved Grapple); initiative
  (Dexterity, +4 Improved Initiative); saves (good/poor progression by type and element, +2 Great
  Fortitude/Iron Will/Lightning Reflexes); and exact attack bonuses for single-weapon lines (max of
  Strength and Dexterity under Weapon Finesse, +1 Weapon Focus, the named weapons' enhancement
  bonuses). **Zero transcription errors** — every discrepancy traced to the checking formula, not
  the blocks, and each verified against the SRD text of the same monster (the invisible stalker's
  `+6/+14` and the fire elders' Weapon Focus were formula gaps, not errors). Two recorded
  exceptions, both book values: the bebilith's grapple +29 and the night hag's saves, which include
  the +2 heartstone resistance bonus her prose states.
- **New typed abilities.** `statblock_fields.defenses` reads the combat defenses out of each Special
  Qualities line with closed vocabularies, fail-closed: `spellResistance`, `damageReduction`
  (amount + verbatim damage type, from `10/–` through `15/cold iron and good` and
  `15/epic and evil`), `energyResistance` (the tojanidas' bare `electricity 10 and fire 10` pairs
  included), `immunities` (the night hag's charm/sleep/fear among them — the clause stops at the
  first non-immunity word, so the magmin's melt weapons stays out), and `vulnerabilities`. Wired
  into every elemental and outsider record; a meta-test re-derives the defenses from the verbatim
  lines and pins the records.
- **Transcription correction.** The night hag's two-armor-class line (with and without her
  heartstone) was wrapped across a blank line, leaving the tail `, or` on the Armor Class line and
  the alternate AC orphaned; the wrap is joined in OUTSIDERS.txt per the transcription-fix rule,
  `armor_class` parses the `or` alternate into `alternateArmorClass`, and a drift test pins it.
- **Recorded, not changed:** the SRD's celestial/fiendish "use the better value" clause for base
  creatures that already carry SR/DR/resistances is noted but not implemented — no current templated
  base carries any (checked in test), so the overlay formula is exact today; the djinni's absence of
  spell resistance is SRD-faithful, not a gap; the lemure's and retriever's `—`
  Intelligence/Constitution scores parse as None with the construct's 0-Constitution Fort save
  handled.
- 1098 tests OK (1086 → 1098), all audits and prettier clean. The full suite runs in two discover
  batches in this sandbox (the whole-core JSON loads graze the memory cap when run as a single
  process; every test still runs, 456 + 642). Superseded the same day by the shared parsed core —
  see the ANIMALS/FEY section below.

### ANIMALS.txt and FEY.txt wired; one shared parser and one shared parsed core (2026-12-04)

The DM's ANIMALS.txt (33 blocks: the general animals, the aquatic pairs, and the DINOSAUR, WHALE,
and SHARK families) and FEY.txt (9 creatures: dryad, grig, hoary hunter with its Hoary Steed mount
sub-block, leshay, nixie, nymph, pixie, satyr) are wired into the canon: `companions.animalsById` /
`companions.feyById` (every stat-line field plus `statBlockText` verbatim),
`companions.animalSectionsById` / `companions.feySectionsById` (the dinosaur, whale, shark, and
sprite group intros with their verbatim prose), and the `animalSharedTraits` / `feySharedTraits`
Features/Traits headers.

- **One shared parser.** The transcribed-statblock machinery generalized out of the outsiders module
  into `tools.statblock_file`, which `tools.outsiders`, `tools.animals`, and `tools.fey` all
  delegate to. Group-intro sections now carry their verbatim text — `outsiderSectionsById` upgraded
  from bare line numbers to `{id, name, line, text, source}` records in the same change.
- **New structural rules, pinned on synthetic corpora** (`tools/test_statblock_file.py`): a block's
  doubled title line absorbs into it (`BALEEN WHALE` over `\tBaleen Whale`, the mixed-case
  `Hoary Steed` twin); the three group-intro signatures are a standalone `COMBAT` header, the fey
  pasted-header artifact (`...to protect their homelands. Combat` riding the first prose line), and
  the family-named intro (`WHALE` whose member titles carry the same word — no COMBAT header at
  all); prose subsections inside a block (the satyr's SATYRS AS CHARACTERS) stay in the block. The
  SPRITE group's restated grig, nixie, and pixie blocks are stat-identical duplicates and collapse
  into the first block (recorded in `shared.duplicates`, including the pluralized `PIXIES` → pixie
  restatement); a restatement whose stats differ fails closed.
- **Numeric tolerances the transcription actually uses**, each parsing without rewriting the text:
  fractional Hit Dice (`1/2 d6+1`, `1/2 d8` — `hitDiceFraction` flags the die), fractional Challenge
  Ratings (`1/2`, `1/6`), footnote asterisks (`+2/+8*`), en-dash negatives (`–1` initiative),
  parenthesized Initiative breakdowns (`+19 (+11 Dex, +8 Superior Initiative)` — the leshay's Dex 45
  makes the breakdown internally exact), variant CR and Level Adjustment texts
  (`4 (5 with irresistible dance)`, `2 (without pipes) or 4 (with pipes)`,
  `+4 (+6 with irresistible dance)`), an empty Special Attacks label (the Hoary Steed), and an
  em-dash Attack (the steed's melee attacks live on its Full Attack line).
- **`statblock_fields.defenses` reads the MM abbreviation forms** the fey file uses — `SR 36`,
  `DR 10/epic and cold iron`, the noun-first `Cold immunity, fire vulnerability`, and
  `immune to poison and disease` — as additive patterns over the spelled-out forms; the
  elementals/outsiders defense meta-test is unchanged.
- **Summon coverage 167 → 184 of the 208 entries.** The resolver gained `animalsById` and `feyById`
  registries and the `Whale, baleen`/`Whale, cachalot` inverted aliases, and the normalizer now
  strips the lists' `Pixie*` footnote asterisk. The 24 remaining frontier entries are exactly the
  untranscribed blocks: the giant bee and beetles, the giant praying mantis, the thirteen monstrous
  centipede/scorpion/spider entries, the girallon and sea cat pairs, and the unicorn and celestial
  charger.
- **The census extends to all 42 new records, and they run.** Average Hit Points match the dice
  everywhere; every animal's Base Attack Bonus is floor(3/4 x Hit Dice) — the file's own Features
  header states the rule (`Base attack bonus equal to 3/4 total Hit Dice (as cleric)`) — and every
  fey's is floor(1/2 x Hit Dice); grapple equals BAB + Strength + the grapple size modifier, with
  the recorded exceptions below. The templated animal entries flow through the same overlay rules
  (the celestial roc's SR 23 = 18 Hit Dice + 5, DR 10/magic above 12 Hit Dice, animal →
  magical-beast).
- **Recorded exceptions:** the octopus, squid, and giant squid grapple lines carry the Improved Grab
  +4 already folded in, exactly as the SRD prints them (the bears, crocodiles, constrictor, and lion
  do not); the hoary steed's `+12/+22` Base Attack/Grapple matches no progression from its own stats
  (fey 1/2 gives +6/+12; its Str 22 gives grapple 12 or 18) and is recorded verbatim, not
  recomputed. Recorded, not changed: the 3.5 SRD nymph block itself carries no spell resistance
  (verified against d20srd.org; the typed value stays None).
- **Transcription corrections** per the fix rule: FEY.txt's `12d10+36 (102 hp hp)` doubled unit →
  `(102 hp)` (12d10+36 is exactly 102); the three shark Armor Class lines' doubled comma
  (`...+4 natural),, touch` → `), touch`).
- **One shared parsed core.** `tools/core_cache.load_core()` parses `organize_core.PATH` once per
  process and shares the dict; the 95 test modules and the three audit scripts read through it, and
  the tests that deliberately poison a core (dup-rule appends, feature overlays) isolate with
  `deepcopy`/dict-overlay so the shared dict stays clean. `python -m unittest discover -s tools` now
  runs the **whole suite in one process** (~9 s, 1149 tests), replacing the two-batch workaround;
  the record-load invariant (callers never mutate `load_core()` results) is documented in the module
  docstring.
- 1149 tests OK (1098 → 1149: 15 parser tests, 17 animal tests, 19 fey tests), all audits,
  `untyped_entries --check`, `format_canon --check`, and prettier clean.

### ANIMALS.txt and FEY.txt transcription audit against the SRD (2026-12-05)

Every animal and fey block (plus the epic Hoary Hunter/Steed and Leshay tables) was diffed field by
field against a cloned SRD 3.5 markdown mirror (Obsidian-TTRPG-Community/DnD-3.5-SRD-Markdown: the
RST `Monsters - Animals.md`, the compendium pipe tables, and the epic RST tables) with a
purpose-built diff harness; every residual difference was then adjudicated against the official
_Monster Manual v.3.5_ errata (6/15/04) and the SRD 3.5 document as mirrored by the Fandom/dandwiki
SRD pages. The verdict, in full:

- **Two transcription corrections applied** (fix rule): ANIMALS.txt's megaraptor `Skills: Hide ++9`
  → `Hide +9` (the errata's rebuilt megaraptor carries Hide +9; the doubled `+` is a typo), and
  FEY.txt's Hoary Steed `Size/Type: Medium Fey (Cold)` → `Large Magical Beast (Cold)` — a copy-paste
  of the hunter's line; the SRD steed column reads Large Magical Beast (Cold), which explains its
  d10 Hit Dice, its AC 23 (–1 size, +4 Dex, +10 natural), and its grapple: +12 BAB + Str 22 (+6) +
  Large (+4) = +22, exactly the printed line. The steed therefore joins the grapple census; its Base
  Attack Bonus stays the one recorded exception (see below).
- **The "doubled" skill values and "extra" feats in lizard, monkey, grig, nixie, and pixie are
  verbatim the official SRD 3.5 document**, not transcription errors. The MM v.3.5 errata's Weapon
  Finesse Bonus Feat Changes table makes Weapon Finesse a bonus feat and adds one feat per creature
  — Lizard and Grig → Stealthy, Monkey → Agile, Nixie and Pixie → Alertness — and the SRD document
  renders the adjusted skills as base-plus-feat pairs (`Hide +10 +12`, `Balance +10 +12`,
  `Listen +6 +8`, `Listen +8 +10`, `Move Silently +8 +10*`, `Hide +16 +18`) with the `^B` markers.
  The transcription matches the SRD text exactly (verified against the errata PDF and the
  Fandom/dandwiki SRD mirrors); d20srd.org silently cleans these to single values, and the cloned
  mirror dropped the additional feats. Recorded, not changed.
- **Deinonychus and Megaraptor are the post-errata stat blocks, and the TXT is authoritative.** The
  MM v.3.5 errata rebuilt both dinosaurs ("four creatures underwent significant change"); the
  transcription matches the errata line for line (Deinonychus Medium animal, 4d8+16, AC 17 (+2 Dex,
  +5 natural), talons +7 (1d8+4), advancement 5–8 HD (Medium); Megaraptor Large animal, 8d8+43, AC
  17 (–1 size, +2 Dex, +6 natural), +6/+15, talons +10 (2d6+5), Hide +9, advancement 9–16 HD
  (Large); 17–24 HD (Huge)), while the cloned mirror retains the superseded 3.0-era values for both
  (AC 16, talons 2d6+4, +3/+11; AC 16 (–2 size), +6/+19, Hide +5, Huge/Gargantuan advancement). No
  size edits; never single-source a dinosaur fix from the mirror.
- **Everything else the diff surfaced is faithful.** The `Treasure: None` /
  `Alignment: Always neutral` rows are the 3.5-era table layout (the mirror's Animals file omits
  them); the leshay and hoary hunter merge the epic tables' separate `Epic Feats` row into the Feats
  line alphabetically (Leshay: Blinding Speed, Polyglot, Spell Stowaway (heal); hunter: Dire Charge,
  Epic Weapon Focus, Overwhelming Critical, Superior Initiative); the steed's em-dash Attack line
  stands (the SRD's Attack column repeats its primary hoof, which the Full Attack carries verbatim);
  the hunter's Feats/AC/Environment/Level-Adjustment "missing" rows were label synonyms (AC/Armor
  Class, Climate/Terrain/Environment) and a wrapped `Base Attack/\Grapple:` label, not differences;
  the satyr's `Shortbow`/`acting`/`aboveground` casing is the transcription's normalization of the
  mirror's own inconsistent casing.
- **Parser hardening:** `statblock_fields.size_type` now accepts two-word creature types
  (`Large Magical Beast (Cold)`) alongside the single-word ones, normalizing whitespace; the
  elementals/outsiders parses are unchanged.
- **Test updates:** the steed pins moved to the corrected classification/size/type
  (`Large Magical Beast (Cold)`, large, magical beast, cold subtypes); the grapple census covers all
  nine fey again (the steed now follows the formula from its verbatim BAB), and the Base Attack
  exception is documented as the SRD's own line — a 12-HD magical beast computes +9, the SRD records
  +12 — superseding the earlier "no progression fits" note (fey 1/2 no longer applies once the type
  is corrected). The `test_statblock_file` STEED fixture carries the corrected line.
- 1149 tests OK, all audits and prettier clean; the /tmp diff harness is session-local and not
  committed.

### Summon-directed spells and the summoned-mount edge (2026-12-05)

The audit a player actually runs: a balor just appeared, what can I do to it, can I sit on my
summon, and can it carry my loot. The corpus answered more than expected; the gaps found are typed
below, and everything not implemented is listed with its reason.

**Summon-directed spell coverage was swept, not assumed.** Every spell whose text mentions
summoning, extraplanar travel, or native planes was enumerated (80 of the 611 records) and checked
against the typed-effect registry: 39 were already typed — the summon lists themselves with their
shared prose rules, the eight alignment wards with the summoned-contact clause, magic fang, hold
monster, dimensional anchor, the alignment dispels, the stat buffs, animal growth. Newly typed:

- **Dismissal** (`extraplanar-return`): its own save formula — DC = the spell's save DC – the
  creature's Hit Dice + the caster's level — plus the 20% wrong-plane chance. Banishment budgets 2
  Hit Dice of creatures per caster level and gains +1 on the caster level check and +2 on the save
  DC per presented object the target hates, fears, or opposes, rare items doubling both.
- **Dimensional lock** (and the same carve-out added to dimensional anchor): barred travel forms
  match, but the spells do **not** prevent summoned creatures from disappearing at the end of the
  summoning — the carve-out is now a field, not folklore.
- **Antimagic field** (`antimagic-area`): suppression not dispelling; summoned creatures of any type
  (and incorporeal undead) wink out, reappear in the same spot when the field ends, and winked-out
  time counts against the maintaining conjuration's duration; a field cast on a summoned creature's
  space needs a caster level check against its spell resistance; constructs, elementals, outsiders,
  and corporeal undead function unless themselves summoned; instantaneous conjuration results are
  unaffected.
- **Mount** (`summon-creature`): a light horse or a pony, arriving tacked (bit, bridle, riding
  saddle), serving only the summoner for 2 hours/level — the one summon a player is expected to sit
  on. Both choices resolve against mount-flagged, capacity-typed records, so the existing mount
  projection works on them unchanged.

Summon-relevant spells remaining untyped (41 → recorded frontier, listed in UNTYPED-ENTRIES.md): the
planar binding/ally family (calling, with its payment and ethos rules), gate, forbiddance, maze, the
invisibility family, the polymorph family (baleful polymorph, polymorph), charm/domin­ate monster,
the cure/heal family, flesh to stone, slow, and the shadow-conjuration mimics of the summoning
spells.

**Riding a summon works, fail-open into review.** The summon lists are full of mount-shaped
creatures (the dire ape, the celestial griffon, the fiendish giant wasp, the dire bear, even the
vrock) and nothing forbids sitting on one. `mounted.summoned_mount_projection` resolves any summon
entry, builds the mount definition, and runs the standard projection with the summoned-mount review
notes: confirm the summoner can direct the creature while ridden (shared language or telepathy),
carrying capacity estimated from size and Strength (no block prose), no tack guarantee (bareback –5
applies), the mount-size gate and Ride DCs unchanged. A Small rider on a Large summon projects at
light load; a too-small mount still blocks. **Templated summons (the celestial griffon) fail
closed** — the celestial/fiendish overlay math on a mount projection is recorded, not implemented,
until `template_overlay` support lands. The mount spell's horse needs none of this: it projects as a
normal trained mount, capacity 150 lb light.

**Can summons take inventory?** No summonable record carries equipment — the SRD's summoned
creatures arrive with what their kind carries and none of the 145 typed blocks list anything — so
there is nothing to strip when the summon fades. The corpus's custody machinery (`item_custody`,
pack animals, saddlebags) remains character- and purchase-side; handing a summoned creature an item
is caller adjudication, and the projection will keep flagging the estimated capacity. Recorded, not
changed.

**Other edges checked and already answered by the corpus:** a summoned monster cannot summon/conjure
another creature, cannot use teleportation or planar travel, and needs an environment that can
support it — pinned on all 18 summon-list effect rows (the vrock cannot call friends); summoned
creatures wink out of antimagic but their time still runs; dimensional anchor and dimensional lock
trap them in place without ending the summoning; protection and magic circle wards block the
summoned creature's touch and end on the warded creature attacking; the efreeti's 3/day wish SLA is
verbatim in its stat block text but SLA typing is a recorded frontier; a called creature dies when
killed while a summoned one does not (the planar binding prose records the distinction).

- 1161 tests OK (1149 → 1161: 12 new in `tools/test_summon_edges.py`), all audits and prettier
  clean; UNTYPED-ENTRIES.md regenerated (39 → 44 typed of the summon-relevant set).

### Second summon-edge pass: the wound family, summon control, and Augment Summoning (2026-12-05)

The follow-up passes over the same frontier: what heals a summon, what takes it over, and the feat
every summoner takes.

- **The wound family is typed (18 spells), and it mirrors exactly.** Cure and inflict share one
  `healing` row shape: positive energy heals the living and wounds the undead, negative energy
  reverses it (the undead-cure path matters for called undead services); the minor pair moves a flat
  point; the rest roll dice + 1 point per caster level, capped 5/10/15/20 single-target and
  25/30/35/40 mass (one creature per caster level). Heal and harm carry the 10-points-per-level /
  150-cap math and each inverts on the other creature kind; heal ends the SRD's fifteen-condition
  list verbatim while keeping negative levels and permanent drains; harm's save cannot reduce the
  target below 1 hp. All verified against the TXT's "as cure light wounds, except..." override
  pattern — including cure minor's 1-point override, which the base description alone would
  misstate. The corpus was faithful; the typing made the overrides explicit.
- **The summon-control spells are typed:** charm monster (friendly, not obedient — orders need an
  opposed Charisma check, the +5 save when threatened, the break-on-threat clause), dominate monster
  (the telepathic link, full commands in a shared language, the four basic commands otherwise,
  standard-action re-commands, Sense Motive 15), baleful polymorph (the retention list — hit points,
  alignment, normal Hit Dice for HD-based effects, language comprehension — the +4 fatal-form save
  bonus, the 24-hour Will save, incorporeal/gaseous immunity, the shapechanger revert), flesh to
  stone (the corpus's `petrified` condition, carried gear turns with the subject, damage persists
  through restoration), and slow (the action-economy squeeze plus –1 attack/AC/Reflex as
  once-per-effect modifiers and the haste counter).
- **A duration-parser gap closed at the source:** 19 spells said "One day/level" and parsed as
  manual — `game_time.duration_timing` now normalizes the leading spelled-out numeral, so those 19
  carry real `elapsed` timing (charm monster and dominate monster among them). "Once per..."
  untouched. One downstream accommodation: `scroll_inscriptions` no longer marks an effect instance
  that instantaneously-delivered typed spells (the wound family) correctly don't create.
- **Augment Summoning rides the summon resolver.** `resolve_summon_entry` and `resolve_summon_list`
  accept `augment_summoning=True`; the overlay is derived from the feat's typed rows (fail closed on
  shape change): +4 Str / +4 Con enhancements with +2 hit points per Hit Die and +2 Fortitude
  following the Constitution math (melee attack, damage, and grapple follow the Strength adjustment
  through the normal math). Every option carries it — including the four elemental sizes and the ten
  mephits — and it composes with the celestial/fiendish template math unchanged (the vrock's
  SRD-exact Str 23 / 10d8+70 / Fort +14 → 27, +20 hp, Fort +16 under the feat).
- Summon-relevant untyped frontier: 41 → **36** (the planar binding/ally family, gate, forbiddance,
  maze, invisibility family, binding, elemental swarm/shambler/summon swarm/creeping doom/insect
  plague, dispel magic pair, and the shadow-conjuration mimics remain).
- 1177 tests OK (1161 → 1177: 15 wound-family pins, 5 summon-control pins, 6 Augment Summoning
  tests), all audits and prettier clean.

### Animal followers: companions, paladin mounts, familiars as mounts, purchased beasts

The follower stack was audited end to end: animal companions with their alternative options, the
paladin special-mount package with non-core candidates, familiars and improved-familiar
prerequisites (including followers that can serve as mounts), and purchased animals as mounts or
beasts of burden.

Gaps closed. Standalone Improved Familiar records whose only record was a stat block (worg,
hippogriff, howler, winter-wolf) now carry typed numbers (abilityScores, saves, hit dice and HP,
BAB/grapple, land speed, carrying capacity when the block states one), so mount projection works for
familiars that can serve as mounts; a build-time check raises if a mount-flagged Improved Familiar
lacks any of them. An earlier Paladin alternative-mount gate used a capability check instead of a
hardcoded list. The later campaign ruling makes all mount-flagged candidates eligible with DM
permission. Newly allowed alternatives without a confirmed advancement profile retain base
statistics and flag advancement/balance review; existing typed-package choices still require their
profile fields. Confirmation for approval-tier mounts remains mandatory.

Purchases. UNUSUAL MOUNTS.txt prices (griffon egg 3,500 gp / young 7,000 with a 1,500 gp trainer;
pegasus 2,000 / 3,000 with 1,000; giant owl 2,500 / 4,000 with 1,000; giant eagle 2,500 / 4,000 with
1,000) and the IMPROVED FAMILIARS.txt hippogriff block (2,000 / 3,000 with 1,000) are now a typed
`unusualMountPurchasesById` catalog carrying stage, prices, the creature's rearing DC (25), weeks
(6), and the friendly-attitude requirement where the source states it (griffon, pegasus, giant owl,
giant eagle; the hippogriff text does not). The pegasus entries record the canon rider restriction
(serves a good or neutral master). Ordinary stock (horses, ponies, warhorses, donkeys, mules, oxen)
keeps its existing purchase-item path.

New `mount_candidates` summarizes every mount-flagged creature for one rider: size gate, saddle
family, suitability, and per-mode prerequisites — purchase records, paladin tier (level gate +
approval requirement), animal-companion class gate with effective druid level, and improved-familiar
eligibility (feat, caster level, BAB, two-axis alignment) computed from a caller snapshot. Unlisted
facts surface as needs-review, never as silent exclusion.

Recorded, not changed: the worg is Medium — campaign-owner double-checked against the Monster
Manual, matching the transcription — and the engine's larger-than-rider rule correctly admits a
Small rider (gnome, goblin) at one size step, pinned by test; a Medium rider is rightly blocked. The
hippogriff now lists fly 100 ft. (average), as supplied by the campaign owner. Familiar advancement
(natural armor, Intelligence per master level, half master HP, master BAB and saves, SR at effective
11, cumulative specials, improved-familiar speak-with-kind exclusion) was verified as already
implemented and is now pinned by the follower tests. `check_improved_familiar` remains the
standalone acquisition gate (play-by-post acquisition is caller-driven), now reachable through
`mount_candidates` for the mount-capable subset.

## Domains: alignment prerequisites and cleric selection (2026-12-01)

The canon `DOMAINS.txt` carried no prerequisites; each domain now states one line where a
requirement was chosen, and ungated blocks stay silent — the silence itself is the ruling that those
domains carry no alignment requirement. Every domain record still receives a typed requirement
(neutral on both axes when the text is silent) so a single evaluator covers all 39.

One-step rule: an axis passes when the values match or either side is neutral — the same per-axis
semantics `check_improved_familiar` uses — and a neutral-on-both-axes requirement therefore passes
all nine standard alignments. Consequence worth naming: a requirement on one axis with a neutral
other axis (Death: lawful/neutral) is satisfied by the neutral-order alignments as well (NG, NE pass
Death; CG/CN are barred). The stricter deity-style reading ("one step on at most one axis", which
would bar NG from Death but also bar CG/CE from neutral requirements) was rejected because it would
contradict the neutral-requirement pin.

Decision table (one step of the listed alignment on the stated axes):

| Domain      | Requirement        | Basis                                             |
| ----------- | ------------------ | ------------------------------------------------- |
| Chaos       | chaotic (order)    | Canon: CLERIC.txt "matches that domain", one step |
| Evil        | evil (moral)       | Canon, one step                                   |
| Good        | good (moral)       | Canon, one step                                   |
| Law         | lawful (order)     | Canon, one step                                   |
| Death       | lawful and neutral | Ruling                                            |
| Undeath     | evil               | Ruling                                            |
| Tyranny     | lawful and evil    | Ruling                                            |
| Hatred      | chaotic and evil   | Ruling                                            |
| Inquisition | lawful             | Ruling                                            |
| Trickery    | chaotic            | Ruling                                            |
| Sun         | good               | Ruling                                            |
| Healing     | good               | Ruling                                            |
| Community   | good               | Spell-list character                              |
| Destruction | evil               | Spell-list character                              |
| Nobility    | lawful             | Spell-list character                              |
| Liberation  | good               | Spell-list character                              |
| Protection  | good               | Spell-list character                              |

The remaining 22 domains (air, animal, charm, earth, fate, fire, knowledge, luck, magic, oracle,
planning, plant, rune, skalykind, storm, strength, summoner, travel, war, water, wealth, weather)
carry silent canon text and a neutral requirement in data. The engine never stores or checks deity
names (campaign-agnostic), but a cleric always has a deity in this campaign: the deity's alignment
and domains are derived backwards from the cleric's choices (alignment within one step, recorded
domains as the deity's), so enforcing the cleric's alignment and domains enforces the deity
relationship. The `deityKnown` alignment fact confirms that derived context exists — it is not the
CLERIC.txt "not devoted to a particular deity" option; a cleric level cannot be recorded without it.

Wiring: `tools/organize_core.py` stamps the requirements at build time (source line anchored);
`tools/domain_selection.py` parses the canon lines, evaluates selections, and exposes
`recorded_domains`/`domain_spell_levels` for consumers; `tools/level_choices.py` requires exactly
two distinct validated domains with the first cleric level and refuses `domains` on any other level;
`tools/drain_history.py` prunes/restores `domainsByLevel` with the level machinery and revalidates
surviving picks (loud, never substituted) in `projected_level_grants`. The casting pool
(`pool='domain'`) still validates `spell['domains']` membership per cast. Regression tests:
`tools/test_domain_selection.py`.

## Mid-game alignment changes (2026-12-01)

Alignment was already evaluated at level selection (`alignmentByLevel` facts per level, checked at
selection only) and for spell descriptors at cast time, but nothing applied a change between levels.
A character now carries a live alignment state: `alignment`, `alignmentFacts` (deity context),
`fallenClassIds` (persistent locks awaiting atonement), and an append-only `alignmentChangeHistory`.
Selection-time facts are never rewritten — each level keeps the facts it was selected under,
matching the established "history checks alignment at selection only" behavior.

`tools/alignment_change.py` provides the operations. `change_character_alignment` re-evaluates every
recorded class against the typed consequences catalog (anchored to
PALADIN.txt/CLERIC.txt/DRUID.txt/BARBARIAN.txt/BARD.txt/MONK.txt and the prestige ethos lines):
paladin and druid fall into atonement locks, cleric locks on conduct events, monk/bard keep features
but cannot advance, barbarian loses rage only, prestige ethos classes are suppressed while
incompatible and restore automatically on a compatible alignment. `commit_atonement` clears one lock
only when the live alignment can support the class; `alignment_status_report` summarizes;
`live_alignment_facts` feeds casting/sheet consumers.

Repercussions wired (all automatic, no caller bookkeeping): advancement — `record_level_choices`
defaults to the live alignment when the caller passes no explicit facts, so a lawful barbarian
cannot gain barbarian levels; casting — `plan_cast` refuses a fallen-locked class outright and
refuses suppressed prestige classes when the passed alignment is ineligible; sheet —
`class_sheet_modifiers` drops a fallen class's contributions entirely (divine grace etc.) and skips
suppressed prestige classes; turning — fallen cleric/paladin levels stop contributing to the turning
pool; rage — a lawful barbarian has zero rage uses, restored automatically on becoming non-lawful;
animal companions — fallen or barred classes contribute neither access nor effective druid level;
paladin mount service already consumed the fallen flag and now also receives it from the same state.

Rulings recorded (no canon line exists):

1. A cleric whose live alignment no longer satisfies his recorded domain prerequisites is locked
   behind atonement with the cleric conduct policy (`retain-armor-shield-simple-weapons`) — the
   domain commitment is treated as the standing spiritual obligation the CLERIC.txt violation rule
   covers.
2. Atonement for that cleric additionally requires the recorded domains to be valid under the live
   alignment (rededication); the engine never re-picks or rewrites domains silently.
3. The sheet's `alignment_id` is normalized to the catalog keys (case-insensitive, unknown ids fail
   closed). This fixes a latent mount-gate bug that compared a lowercase `'lg'` literal against
   mixed-case callers.

Level-loss interactions compose: locks live outside the level ledger, so drain and permanent loss
flows are untouched; the domain revalidation added with domain prerequisites still keys on per-level
selection facts, so a live alignment change conflicts through the lock rather than the ledger.

Canonified (2026-12-01): the alignment house rulings above are now recorded in RULES.txt as
"Campaign House Rules: Alignment" (one-step-alignment-rule, cleric-deities,
dm-driven-alignment-changes, cleric-domain-conduct) — prose entries without typed JSON records, per
that file's convention; the implementation remains the code paths and typed domain requirements
described in the earlier sections.

Ruling corrected same day by the campaign owner: the original rule 2 ("no-deity-enforcement")
wrongly implied the CLERIC.txt "not devoted to a particular deity" option. The campaign ruling is
that a cleric always has a deity; the campaign supplies the name, and the engine derives the deity's
mechanical substance backwards from the cleric — alignment within one step (a neutral cleric
requires a neutral deity) and the two recorded domains standing as the deity's domains. RULES.txt
now records this as `cleric-deities`, and the engine's existing requirement that a cleric level be
recorded with an established deity context (`deityKnown`, or an explicit `deityAlignmentId`) is the
mechanical form of "a cleric has to have a deity" — pinned by
test_cleric_requires_an_established_deity_context.

Refined by the campaign owner: the deity's _name and domain list are DM fiat_ — the pantheon belongs
to the campaign and is never stored or validated by the engine. The cleric's choices derive the
constraints only. `cleric_deity_prompt(core, character)` (in `tools/domain_selection.py`) returns
the DM-facing feedback: the cleric's alignment and recorded domains, the deity alignment candidates
permitted by the CLERIC.txt one-step deity rule (LG/NG/CG/N for a Neutral Good cleric; exactly N for
a neutral cleric), the required domains, and a display prompt asking the DM to pick or invent the
deity. It is a pure dialogue in the rule-dialogues sense — it never mutates state; the DM's decision
is confirmed through the existing deity-known fact or an explicit deity alignment. Candidate
enumeration reuses `class_alignment_status`, so the prompt and level-up validation can never
disagree. Pinned by ClericDeityPromptTest.

Balance note (2026-12-01, analysis recorded not changed): across the 39-domain catalog the one-step
rule gives every alignment at least the 22 ungated domains; the gated 17 spread from 6 (CE) to 17
(N). Full counts: N 39, LN 36, NG/CN 34, NE 33, LG 32, CG/LE 30, CE 28. The gradient is
axis-block-driven, not per-domain fiat: evil alignments lose the six good-moral domains (community,
healing, liberation, protection, sun, good — the largest single block), chaotic alignments lose the
four law-axis domains (death, inquisition, law, nobility), and CE compounds both plus tyranny,
keeping only chaos, trickery, destruction, evil, undeath, hatred. LN is the richest non-neutral
because its neutral moral axis passes the good-moral block. Count vs power is not equated: CE keeps
destruction, undeath, hatred, and evil, which carry the heavy offensive domain spells, and a cleric
picks only two domains, so the functional loss is narrower than the raw count.
`domain_choice_counts(core)` derives the matrix from the shipped evaluator so it cannot drift from
the canon requirements (pinned by DomainBalanceTest). If the campaign wants a flatter spread, the
lever is fiat-gating further ungated domains; no change was made without direction.

Feed-through to alignment-based sheet effects: everything keyed on the character's own alignment
consumes the live state through `alignment_id` and `fallen_class_ids` sheet inputs — wielded
holy/unholy/axiomatic/anarchic weapons impose a negative level only on an opposed wielder (so
converting changes it immediately), stunned opposed weapons drop by the same tags, class sheet
numbers/turning/rage/companions/mount service follow the lock state, and `plan_cast` descriptor
checks follow the live alignment. Effects keyed on the other side (protection-from-evil's
deflection/resistance require an evil source, aligned burst damage keys on the target, holy weapons'
bonus damage keys on the target) are combat-context properties and are intentionally unaffected by
the character's own change. Pinned by test_alignment_change.

## Magic-item fidelity audit (2026-12-02)

A full re-derivation of the typed magic-item data from the transcribed tables, now machine-checked
row by row by `tools/test_magic_item_fidelity.py` (22 checks) on every test run. Nothing is sampled;
each source row must appear exactly once in the typed data with its cited anchor line:

- Crafting economy: supplies = 1/2 base price, XP = 1/25, 1,000 gp/day with a 1-day floor, 8-hour
  days, per-head double-weapon accounting — each anchored to its MAGIC ITEM CREATION.txt line.
  Enhancement CL = 3x bonus for both families, per the creation prose.
- Prices: weapon bonus table 10/10, armor/shield bonus table 10/10, masterwork surcharge rows 90/90
  (multi-denomination rows included; the double-weapon rows price both heads per the source note),
  melee ability table 27/27, ranged 18/18, armor/shield abilities 31/31 (bonus-equivalent and
  flat-price forms), 54 specific/named items, 269 potion/ring/rod/wand/ staff rows, and 734 scroll
  rows — every row equals its source line, and the scroll CL ladder (0→1st ... 9→17th) matches.
- Activation timing: spell-trigger (standard, no provocation, spell's casting time for longer
  spells), spell-completion (standard, provokes, arcane ASF), consumable (standard, provokes,
  full-round to an unconscious recipient) — each verified against the prose.
- All 85 effects: typed minimum CL equals the prose "CL Nth", and typed prerequisite spells equal
  the prose prerequisite list. 31 combat-claim checks verify the typed payloads (flaming/frost/shock
  1d6 on command; burst 1d10-per-multiplier on confirmed criticals; thundering 1d8 sonic with DC 14
  deafness; vicious 2d6 target + 1d6 wielder; merciful nonlethal toggle; holy/unholy 2d6 vs opposed;
  bane +2/2d6 over a 31-foe catalog; speed's single nonstacking extra attack; wounding 1 Con;
  disruption undead will DC 14; keen doubles threat on piercing/slashing; SR 13/15/17/19; energy
  resistance 10/20/30; ghost touch on both sides).
- Wondrous: all 300 rows link to prose (0 unlinked, 0 price conflicts); the 81 typed grants (31
  families, +1..+5 tiers) match their prose claims — resistance saves, natural-armor enhancement,
  bracers' incorporeal-touch armor bonus, competence skill tools, ability enhancement tiers; the
  other 219 stay reference-only with no grants.

Recorded, not changed: MAGICAL ARMOR.txt transcribes fortification as light 25% / moderate 75% /
heavy 100%; the typed records match this transcription exactly, but the commonly printed DMG table
is 25/50/75. The transcription governs per campaign policy, so the engine follows 25/75/100 — the
campaign owner has confirmed these values. They are a chance to negate critical hits and sneak
attacks, not general damage reduction or immunity.

### Pushed into core from this audit (2026-12-02)

The audit surfaced source-anchored creation-policy facts that were still prose-only; they are now
typed in `inventory.magicItemCreation` and `magicAccessoryTables`, each anchored, and
machine-checked by CreationPolicyFidelityTest:

- `crafting.xpComponentMarketGpPerXp: 5` — items with XP components add 5 gp of market price per XP
  of component cost (MAGIC ITEM CREATION.txt).
- `crafting.potionBrewingDays: 1` and `spendTiming: 'at-start'` — the potion one-day exception and
  the spend-at-the-beginning rule.
- `crafting.oneItemAtATime` / `switchWastesMaterials` — starting a new item wastes the
  under-construction item's materials.
- Per-recipe `prerequisiteSpellPolicy`: armor requires providing components and paying
  prerequisite-spell XP; weapons subsume both; both expend the prerequisite spell slots daily during
  creation. The crafting-job engine honors this asymmetry.
- `recipes['magic-weapon'].creationDecisions` — the binding glow decision, weapon-only, no price or
  time effect.
- `limits.actualBonusCapByKind: 5` alongside the existing `effectiveBonusCapByKind: 10` — a weapon
  can't actually exceed +5, while the pricing tables run to +10 for equivalent bonuses; distinct
  fields so pricing math and eligibility math each use the right cap.
- `magicAccessoryTables.creationChargesByFamilyId` — a newly created wand or staff holds 50 charges
  (definition fact; found instances keep their explicit caller-supplied charges per the activation
  design).

### Assurance: what is deliberately not implemented

Verified at the code level (the helpers refuse, not just the docs claiming):

1. ~~Crafting jobs~~ — **landed 2026-12-03** via `tools.crafting_jobs`: one job per creator,
   supplies and (caller-confirmed, recorded) XP at start, one work day per 1,000 gp with the daily
   prerequisite-slot confirmation, abandonment wasting everything spent, and completion enchanting
   the base instance in place (`itemId` swap preserving identity, custody and state). The end-to-end
   regression (craft, reject incompatible, equip, transfer, sell on recorded market value) is pinned
   by `tools/test_crafting_jobs.py`. `preview_creation`/`priceQuote` remain read-only previews, and
   `canCraft` stays false there — the job engine is the committing path. Still deliberately not
   implemented: upgrade pricing (no local source text for pricing the difference — not invented),
   double-weapon per-head crafting transactions (preview blocks selection), and ammunition batches.
   Composed-loot sale now honors a recorded `marketPriceCp`.
2. Upgrade pricing of the difference and per-head double-weapon crafting transactions.
3. ~~Named arms/armor effects: all 54 `specificItemsById` entries are `reference` status — ownable,
   priced, never executable.~~ **Landed 2026-12-03:** every row now carries a prose-anchored
   `composition` (base item, material, typed effects) with the row's listed market price kept as the
   canon value and composed-quote divergences recorded, never reconciled; `register_specific_item`
   registers them cost-free through the loot preview as composed definitions carrying
   `specificItemId` and the unwired ability text. The pricing rows keep `reference` status — they
   are market rows, not catalog definitions; executability flows through the compositions. Four
   single-ammunition rows (sleep arrow, slaying arrows, screaming bolt) refuse until a
   single-instance ammunition base is wired; the javelin of lightning registers manual-only with
   nothing auto-applied.
4. ~~18 arms/armor abilities are reference-only (animated, arrow catching/ deflection, bashing,
   blinding, etherealness, the fortification and SR family records, glamered, reflecting, undead
   controlling, wild, brilliant energy, dancing, defending, ki focus, returning, spell storing).~~
   **Landed 2026-12-03:** the 16 special abilities are typed `combatProfile` payloads with prose
   guards and construction-line prerequisite spells; the two generic prose rows (fortification,
   spell resistance) stay reference-only tier selectors via `tierVariantsById` over their typed
   tiers. Ki focus requires a monk creator and spell storing a 12th-level creator (new composition
   checks). Separately, `item_combat.py` provides fortification profiles and a percentage check for
   critical-hit and sneak-attack extra damage.
5. ~~219 wondrous items beyond the 81 typed families.~~ **Landed across seven slices and a
   correction, 2026-12-03/04 — the dated slice record is [HISTORY.md](HISTORY.md):** the worn/
   possessed grants, all ten pearls of power, all five amulets of mighty fists, the named single
   items (gauntlets of ogre power, circlet of persuasion, lens of detection, robe of eyes, mantle of
   faith, pale green ioun stone), goggles of night, restorative ointment, all seven necklaces of
   fireballs, the chime of opening, the robe of useful items, the pearl of the sirines (typed per
   its prose reading rather than left reference-only), and the spell-equivalence family through the
   generic timed-power transaction. The efficient quiver records its `containerProfile` but stays
   reference-only with the other containers. 171 reference-only wondrous items remain, each with a
   recorded reason or a per-family design need; the full adjudication list with canon text is
   generated to [`UNTYPED-ENTRIES.md`](UNTYPED-ENTRIES.md).
6. ~~Scrolls: single inscription per entry only; decipher/CL checks and mishaps are
   caller-confirmed, not automated; multi-spell scrolls are modeled in the count table but not as
   spendable entries.~~ **Landed 2026-12-03:** `tools/scroll_inscriptions.py` registers
   multi-inscription scrolls with independently spendable entries (only the activated inscription's
   writing disappears), automates the caster level check (DC = scroll CL + 1, natural 1 always
   failing) and the DC 5 Wisdom mishap check from caller-supplied rolls, and transcribes the seven
   mishap outcomes as caller-confirmed ids (the delayed-effect entry takes rolled hours). UMD list
   emulation uses SKILLS.txt's "Use a scroll — 20 + caster level" with the effective ability score
   at result – 15, and a natural 1 with failure locks the actor out of that item for 24 hours.
   Failure consumption stays a confirmed ruling; deciphering itself remains a caller fact.
7. Command-word and use-activated activation as generic methods: `use_single`/`single_use_plan`
   accept only spell-completion and consumable; `use_trigger` only spell-trigger. Ring command-word
   items that are not among the typed passive rings are not usable automatically.
8. ~~Staff UMD without a confirmed casting track; delayed activation (the campaign-clock deadline
   queue is not connected to item use); magic-item checkout.~~ **Landed 2026-12-03:** staffs work
   under Use Magic Device without a confirmed casting track (DC 20; the staff's own caster level
   floor; the wielder's own CL welcome as a fact; the save DC recorded as uncomputed, never
   conjured; a claimed-but-invalid list fails closed). Long-activation uses reserve at begin and
   debit at completion through the campaign-clock deadline queue (`tools/item_delayed.py`, downtime
   chunks only — in-encounter long activation stays with the encounter's adjudication). Item
   checkout is a separate transfer-plus-loan-record transaction (`tools/item_checkout.py`) with
   optional due deadlines and an informational, never-enforcing overdue listing.
9. Combat events without resolvers: on-hit saves, target positioning, object damage, complex
   stateful properties (`manualPropertyIds` path).
10. From pending-rules.md: intelligent items, general cursed-item rules and tables, artifacts, epic
    magic items.
11. The binding weapon-glow choice is typed in the creation recipe, but no crafting-job workflow
    captures or enforces a per-item choice yet.

### Skills implementation status

Skill specialization is stamped onto the skill records at build time (`specialized` with its
SKILLS.txt source line, parsed from the "actually a number of separate skills" prose plus Speak
Language's special paragraph) and the same pass stamps `requiresLiteracy` on any skill whose
Restriction text says it cannot be learned without reading and writing (Forgery). The runtime
helpers read the flags instead of carrying their own lists, and the illiteracy gate and
secret-language purchase ban are generic: level_choices consults the flag and the Common Languages
table's "(only)" marker rather than naming Forgery or Druidic.

Skill purchases distinguish specialties, inherit epic class skills, and include source-anchored
cleric domain class skills. Sheet projections apply trained-only gating, the untrained Knowledge DC
limit, skill feats, Nature Sense, size modifiers once, source-backed synergies, speed modifiers, and
armor/shield nonproficiency. The generator records the domain skill and bonus-feat rules, and
first-level cleric choices persist the Wealth, Planning and Undeath feats for prerequisites and
loss/restoration. Fallen or suppressed domains do not contribute their grants. Older records receive
derived grants but are not migrated automatically. Feat prerequisite audits flag stranded feats
rather than suppressing their effects.

Familiar master grants use the 10 source table entries and the wizard's one-mile condition;
proximity and light are explicit inputs, not assumed. Within arm's reach grants Alertness without
duplicating an already-owned feat. Toad HP is included before determining familiar HP and active
negative levels are accounted for. Complete confirmed master/familiar rank mappings and confirmed
non-rank modifiers support a rank comparison and selected totals; printed stat-block totals cannot
establish those allocations or eliminate bonus overlap, and physical skill capability remains a
table judgment. Regression coverage is in `tools/test_skill_rules.py` and
`tools/test_domain_familiar_skills.py`.

**Synergy source discrepancy resolved:** Six legacy synergy records and their embedded reference
sentences are absent from checked-in `.txt` canon and were removed: `perform-to-appraise`,
`perform-to-concentration`, `diplomacy-to-rally-checks`, `intimidate-to-rally-checks`,
`decipher-script-to-spellcraft`, and `knowledge-local-to-survival`. The remaining 29 catalog
excerpts occur in `SKILLS.txt` (normalizing punctuation). Other legacy skill reference prose and
tables have not been comprehensively reconciled with `SKILLS.txt`; for example, the Appraise
reference contains additional uses not in the checked-in source. Consult the source rather than
treating that legacy prose as independently audited.

Language knowledge is tracked as a character fact, not inferred at read time. The starting package
comes from the race records (automatic languages plus a number of bonus languages equal to the
starting Intelligence bonus, chosen from the race's own bonus list, or any non-secret language for
the "Any" races) and is recorded with the first character level as `bonusLanguages`, validated to
exactly the Intelligence modifier, distinct, and within the race's list — list-restricted races may
pick languages beyond the Common Languages table (Drow Sign Language), while secret languages,
marked "(only)" in the table (currently only Druidic), are excluded from "Any". Speak Language ranks
still buy one language per rank, one at a time, and Druidic cannot be purchased. Class language
grants are typed on the class records (`languages.automatic` with its source line; the druid's
secret Druidic, which is free and outside the normal allotment per DRUID.txt). `tools/languages.py`
categorizes the spoken set as race, intBonus, class and purchased, and derives literacy: everyone is
literate except a character with barbarian levels, no levels in any other class, and no recorded
2-point spend (`literacyPurchased`). A barbarian who gains a level in any other class is
automatically literate (retroactively), later barbarian levels never remove literacy
(`laterBarbarianLevelGrantsIlliteracy` stays false), and an illiterate barbarian cannot learn
Forgery (SKILLS.txt restriction, enforced on acquisition). The sheet projects the categories through
`languages` and the `language-sheet` tooltip binding. Characters recorded before this feature keep
partial language facts: prestige admission can confirm a required language from explicit lists or
purchased ranks, but can only review, never fail, until `bonusLanguages` exists.

### Creature modifier duplication and future imports

The character sheet substitutes the grapple size modifier for the usual attack size modifier and
includes armor nonproficiency once. Tests cover all nine size categories and actual size changes.
The current source-comparison regressions cover 69 ordinary mount/beast definitions (67 parseable AC
and 66 grapple totals), 66 companion/familiar definitions (AC and grapple), and 29 standalone
improved-familiar definitions. These are regression checks against printed totals, not independent
verification that every total is canonically correct.

Improved Natural Attack on an already-affected source attack is not applied again. Unknown source
feat targets block the increase until explicitly confirmed; duplicate bonus-HD picks are suppressed
and flagged without erasing history. See `integration-guide.md#natural-weapons-and-forms` for the
source confirmation interfaces and `tools/test_creature_duplication.py` for tests.

Import risk remains: stat-block AC, attacks, saves, ability scores and skill bonuses often include
baked-in feats, size, racial and equipment effects. The creature overlay now requires confirmed
pre-overlay source bonus and penalty by stat and non-stacking type; unknown or unresolved effects
remain pending instead of being added on top of the printed total. Natural-armor enhancement is
handled separately from base natural armor and never affects touch AC. Dodge and circumstance
effects from distinct sources stack. An overlay cannot be applied twice to an already-overlaid
projection. Bonus-HD skill projections accept independently confirmed source ranks and totals,
without inferring either from stat blocks; unconfirmed checks remain pending and new
feat/synergy/context bonuses need review. Familiar source attack ability ambiguity is flagged until
confirmed; condition effective scores, speed modes, initiative and confirmed attack deltas are
projected. Damage changes, loss of Dexterity to AC and HP changes remain explicit review items. See
`integration-guide.md#importing-additional-monsters-avoid-double-application` and
`tools/test_creature_overlays.py` before importing additional monsters.

### Spell and feat mechanics follow-up

Feat browsing now has nonexclusive curated category IDs and source-classified filters; printed feat
categories remain unchanged. Fighter bonus filtering uses only explicit feat-text selection
permissions, not automatic class grants or combat classification. This metadata does not replace
eligibility validation.

Improved Metamagic now reduces the combined owned-feat slot surcharge per take instead of separately
reducing every feat; a positive surcharge has a one-level floor. Heighten's explicit effective-level
casting requirement is retained, and rods add no surcharge. Improved Metamagic itself cannot be
applied as a metamagic transformation. A spontaneous Quicken rod cast uses increased casting time
(normally full-round) and does not provoke; a prepared rod cast uses a free action and does not
provoke. The once-per-round Quicken restriction remains.

New creature Multiattack selections and the companion feature require confirmed secondary attack IDs
and their ordinary –5 source penalty before projecting the +3 change. Already printed Multiattack is
never applied again. Ordinary/special mount Multiattack, unusual penalties and other unsupported
feat effects remain manual or flagged. Recognized pounce rake rosters (including griffon and tiger)
are projected on confirmed pounce; executing attacks remains caller-driven. Existing printed totals
remain the baseline.

Character and creature resolvers both stack dodge bonuses and circumstance bonuses from distinct
sources; same-source circumstance bonuses do not stack. Wizard preparation retains WIZARD.txt's
explicit book requirement including read magic. Many spell/feat effects remain reference-only; this
audit is not a claim that every spell or feat has automated mechanics.

### Combat, conditions and movement follow-up

Critical confirmation now requires a separately supplied d20; an unconfirmed threat stays pending,
expanded-range attacks must hit, and both attack and confirmation use the natural-one/natural-twenty
rules. The resolver does not automate concealment, critical immunity or special auto-confirmation
effects.

Sickened's weapon-damage penalty now feeds character weapon lines; pinned characters cannot use the
normal weapon attack line, and prone plus helpless does not double their equivalent melee AC
penalty. Natural-weapon damage and grapple-specific choices remain manual. The resolved pinned
defense uses Dex 0, –4 melee AC against non-pinners and +4 circumstance to resist the pinner's
disarm; the attacker identity and attack kind require context. Coup de grace cannot target a
critical-immune creature; there is no automatic coup resolver.

Haste now reaches known character movement modes, competing with other enhancement bonuses and
observing its per-mode cap. Half-speed conditions use consistent, serializable values for the speed
fields. Combined speed boosts and armor/load reductions use the specific source rate or the approved
campaign fallback. Creature spell-flight modes apply Haste, while natural-flight and Air Walk
creature baselines require caller confirmation when a movement effect is active; broader creature
speed overlays remain pending. Mounted movement consumes confirmed mount condition flags and the
per-turn mount-control failure lock survives condition refresh. Grid paths, tactical terrain, aerial
maneuvering, rider restrictions and many encounter condition operations remain manual.

### SRD cross-audit tool: the standing Monster Manual intake gate (2026-12-05)

The ANIMALS/FEY audit harness (previously session-local) is now a committed tool,
`tools/srd_audit.py`, pointed at every transcribed monster file: each block is diffed field by field
against the cloned Obsidian SRD 3.5 markdown mirror, and `python -m tools.srd_audit --check` fails
on any unadjudicated difference or block the SRD side cannot be found for (exit 2 without a mirror —
clone it, never vendor it). The protocol is in the module docstring and it is binding: a pending
diff is a question, not an error — fix only genuine transcription errors in the TXT, record every
mirror artifact in EXPECTED_DIFFS with its reason, and never bulk-edit a monster file from the
report. A new Monster Manual file joins FILES the moment it lands, and its `--check` failures become
the intake work list.

At commit: 68 of 127 blocks matched (FEY complete, 22 parser/diff tests green in
`tools/test_srd_audit.py`); the family matcher probes for the nested SRD sections (elementals,
devils, angels, salamander, tojanida, xorn, arrowhawk), the comma-inverted animals, and Hellcat's
parenthetical alias are the next step, after which the pending diffs on the elementals and outsiders
are the adjudication queue. The two dinosaur adjudications are committed in EXPECTED_DIFFS and
pinned by test.

#### Matcher upgrade and the closed 2026-12-05 batch (same day)

The matcher was rebuilt and the whole corpus driven to a closed batch —
`python -m tools.srd_audit --check` exits 0 with **127 of 127 corpus blocks accounted for** (126
matched, crysmal recorded in SRD_ABSENT with its reason), **zero unmatched blocks, and zero pending
diffs**: every remaining difference is either fixed in the TXT or adjudicated in EXPECTED_DIFFS. 35
tests in `tools/test_srd_audit.py`; full suite 1218 OK.

What the matcher now does (each piece pinned by test):

- **Compendium family tables parse per column.** The mirror's elemental/celestial tables carry one
  creature per column — a name row (`| |Earth Elemental, Huge ...| |Earth Elemental, Greater ...|`)
  with values in the same cell positions, a follow-up empty-label row carrying the per-column
  Size/Type, and bold labels. `_pipe_fields` yields one `(name_cells, fields)` entry per creature.
- **Wrapped values join their row.** A continuation row (its predecessor ends mid-value: dangling
  comma or unbalanced parenthesis) appends instead of opening a new table — the Ghaele Size/Type
  wrap is the working case, and a family name row after a table is never mistaken for a tail.
- **Mirror trees are ranked, stubs lose.** The same monster renders in several trees (per-letter
  compendium, the merged compendium file, the d20srd tree, epic); `srd_index` keeps the best-ranked
  source per key and `_find_block` picks the rendering with the most real statblock labels, so a
  truncated stub (Ghaele/Hound Archon) or a block whose Feats cell degenerated to a literal `Feats:`
  placeholder (elder arrowhawk) never beats a whole one. Placeholder cells are dropped at index
  time; broken label-bleed keys from the d20srd tree lose to the clean compendium columns.
- **Cosmetic drift never flags.** Wiki links with empty display (`[[3.5 Skill List#\|]]`),
  `<sup>B</sup>` and `^B^` bonus-feat markers, emphasis asterisks (`*+1 vorpal longsword*`), the
  `\uf0d7` x/x glyph, `<a>` anchors, dash classes (ASCII `-`, en `–`, em `—` compared as one), the
  dropped comma before `touch`, letter case, hyphenation (`lowlight`/`low-light`), stray spacing
  (`10 ft./ 10 ft.`), subtype lists as order-free subsets (the compendium drops the Tanar'ri/Baatezu
  family subtype), and reordered attack tags (`Hoof +17 melee (3d6+6)` vs `Hoof +17 (3d6+6) melee`)
  all normalize — while drops, duplicates (lemure's doubled `mindless`), and value changes still
  flag. Feats/Skills compare as spelling-insensitive token sets, and the corpus's epic-feats merge
  into its Feats line matches the epic tables' split rows.

TXT fixes the audit surfaced (each verified against the official SRD text before editing): chaos
beast Environment → _Ever-Changing Chaos of Limbo_; lillend Environment → _A chaos-aligned plane_;
elder arrowhawk Full Attack bite +21 → +20 (the official Attack line is +21, Full Attack +20); elder
air elemental Space/Reach → 15 ft./15 ft.; hoary steed Attack `—` → _Hoof +17 melee (3d6+6)_; djinni
Challenge Rating → _5 (noble 8)_; the three tojanida Special Qualities lines (one truncated, one
missing _resistance to_, one duplicated). The twelve `,, touch` armor-class artifacts in the
earth/water elementals and three outsiders are fixed to the official single comma, and the parser
pin that recorded them is rewritten.

Adjudicated into EXPECTED*DIFFS with reasons (never edited): the dinosaurs' full errata rebuilds
(mirror keeps the superseded first-print rows; the MM v.3.5 errata of 6/15/04 rebuilt deinonychus
and megaraptor; TXT matches the errata block by block), the errata's Weapon Finesse bonus-feat
companions (grig/lizard Stealthy, nixie/pixie Alertness, monkey Agile — added \_alongside* the now
bonus Weapon Finesse), the doubled skill bonuses the official SRD prints verbatim and the
d20srd-family mirror strips, lemure's mirrored `mindless` duplicate, and the epic feys' computed
touch/flat-footed ACs the official line does not print (kept as engine-useful extras — note the
hoary steed's `flat-footed 17` looks arithmetically off vs 19; transcription, not arithmetic, is
what the audit judges).

#### The mount sheets join the gate (2026-12-05, unicorn + celestial charger intake)

The DM's mount-sheet file `UNUSUAL MOUNTS.txt` now sits in the audit's FILES behind a dedicated
sheet reader (label + indented-value format; the sheet name list lives in
`pack_animals.UNUSUAL_MOUNT_NAMES`, shared with the block slicer). Coverage: 135 blocks accounted
for — 127 statblock blocks plus the eight mount sheets — with `--check` at exit 0. Two transcription
errors were fixed after web verification against the official SRD text: the griffon's fly speed is
80 ft. (the sheet said 50) and the giant wasp's sting is 1d3+6 (the sheet said 1d8+4). The sheets'
systematic elisions are adjudicated in EXPECTED_DIFFS as classes with shared reasons: AC bonus
breakdowns dropped, climate prefixes trimmed, (cohort) notes and (N squares) pace annotations
elided, Special Qualities recorded as ability-name lists, Special Attacks folded into those lists,
and Advancement/Space-Reach/Skills rows omitted where the detail lives in the sheet prose. The
matcher gained a comma-variant prefix pass so leveled-sample sub-names
(`Celestial Charger, 7th-Level Cleric`) match their sheet name. The newly transcribed unicorn and
celestial charger sheets matched the mirror's own lines except for those elision classes.

#### The mount-system audit (2026-12-05)

The mount system's internal coherence is now audited by `tools/mount_audit.py` (nine checks, fail
closed) alongside the gate's cross-audit of all three mount-sheet files. Canon decisions the audit
pins: the CREATURE ROLES.txt paladin column carries three meanings — `yes` is a default choice with
no DM gate (warpony, heavy warhorse: the SRD's "usually" mounts), `approval` demands DM approval
(light warhorse; the ruling's unusual mounts), and a plain mount row gains the paladin path with
both `paladinMountRequiresApproval` and `paladinMountAdvancementNeedsReview`. The paladin service
constants are verified against the SRD mirror: called once per day as a full-round action, remaining
2 hours per paladin level, death lockout 30 days. The celestial charger's 155 hp is the official
document's own arithmetic (d10 averages rounded up), recorded as a document-verbatim census
exception. The hippogriff (egg, young, adult) participates through the improved-familiar registry —
its sheet prints carrying-capacity prose, so it is the one improved-familiar mount outside the
custody gap list. Working stock (donkey, mule, ox) is typed without training purposes; purchase
never grants combat training. The ox sheet stands as transcribed but unverified (no mirror section —
recorded `SRD_ABSENT`). Recorded gaps, 63 at audit time: 60 mount-flagged creatures whose sources
print no carrying-capacity prose (custody keeps their saddlebags empty until the DM states a load)
and the three barding size gaps (small, tiny, huge — the equipment table prices Medium and Large
armor only).

#### The carrying-capacity derivation closes the custody gaps (2026-12-05)

The SRD fully specifies carrying capacity from a creature's own numbers: Table: Carrying Capacity
(Strength 1-29, heavy column authoritative), size multipliers with a separate quadruped set (Medium
x1-1/2, Large x3, Huge x6 — "any creature with four or more motive limbs can carry a load as a
quadruped"), and the Tremendous Strength rule above 29 (same ones-digit row x4 per ten points).
Validated against every capacity line the SRD mirror prints: the equids, camel, riding dog, ox, and
the Large Str-18 fliers (griffon, hippogriff, pegasus, giant eagle, giant owl, nightmare — wings are
motive limbs) derive exactly under max-based thirds (light = heavy/3, medium = 2/3, rounded
half-up), and drag is exactly five times heavy on every entry that prints it. The official data
deviates from its own rules in recorded places: the heavy and light horse entries are Str 16 and 14
but print the Str-15 and Str-13 rows (the transcribed prose stands, recorded as prose-vs-rules
quirks by the audit), the spider eater and cauchemar use biped multipliers, and the chimera/dragonne
light-medium figures sit one pound below the thirds.

`tools/carrying_capacity.py` implements the derivation plus the limb-class judgment table: the 60
mount-flagged creatures whose sources print no capacity prose are typed 45 quadruped (canids,
felids, bears, pachyderms, spiders and cephalopods under the four-or-more rule, birds and the dire
bat whose wings count, horse-form unicorn and celestial charger, elasmosaurus by four flippers) and
15 biped (theropod dinosaurs, limbless snakes, and the finned swimmers). The bake types a derived
`carryingCapacity` for each — lightLb/mediumLb/heavyLb, dragLb = 5x heavy, and a `derived` block
carrying the rule Strength, size, limb class, reason, and convention. These are engine extras, not
transcriptions: prose keeps precedence (the 15 prose-typed records are cross-checked through
`PROSE_LIMB_CLASS`), the module's heavy table and multipliers are asserted equal to the sourced
RULES.txt table and size categories at bake time (fail closed on drift), and the mount audit
re-derives every derived record and every prose record, contradiction on any mismatch except the
recorded quirks. The custody saddlebags rule now resolves for every mount-flagged creature (wolf 75
lb, unicorn 400 lb, elephant 3,200 lb) where it previously kept bags empty fail closed; the audit's
capacity check reports zero contradictions, and its recorded gaps reduce to the two horse prose
quirks plus the three barding size gaps. The summoned-mount "carrying capacity estimated" review
note is gone — summoned mounts carry typed capacity, and the body-plan review note now names the
typed limb class.

#### VERMIN.txt joins the gate; the summon frontier closes (2026-12-05)

VERMIN.txt (37 blocks: giant ant group, bees and beetles, four swarms, the mantis, and the three
monstrous size ladders with their devastation variants) sits in the gate behind the shared statblock
parser; `companions.verminById` resolves the summon lists. Canon decisions the intake pins: the
file's transcription conventions (labeled 'Vermin Traits:' heading, thousands separators and en-dash
minuses, swarm no-grapple em dashes typed None, squares annotations inside the Space figure, epic AC
rows without touch/flat-footed typed None, 'immune to weapon damage' as a typed immunity) parse
without rewriting; the sheet's value errors follow the official d20srd.org text (devastation beetle
Fort +84, Jump +31, grapple +96/+128; no touch/flat-footed on the epic AC rows; no 'Vermin Traits,'
prefix on the devastation SQ rows), while the mirror's own artifacts are recorded classes
(bonus-feat footnote letters, the epic Attacks:/Damage: row split, the dropped spider-swarm
immunity, the beetle grapple where the mirror disagrees with its page). The devastation centipede's
'+96/+128' is the SRD's own off-by-one grapple line, kept verbatim. The monstrous-scorpion ladder's
grapples follow the improved-grab better-of-Str/Dex rule (the tiny scorpion's +0/–8 uses Dex +0 over
Str –4), exempting it from the Str-formula census. The fiendish/celestial template applier now
applies its typed smite maximum (+20; the 24-HD colossus was the first creature that could reach
it). Summon frontier: closed at 208 of 208 — the DM's girallon transcription (filed in ANIMALS.txt
beside the sea cat as the file's second magical beast, with its own BAB exception pin) completed it
the same day.

#### The Summoning school completes its typing (2026-12-05)

With the creature registries complete, the remaining creature-summoning spells typed: `summon-swarm`
(one bat/rat/spider swarm — the spider swarm resolves through `companions.verminById`, the bat and
rat swarms recorded `awaitingTranscription`), `insect-plague` (one locust swarm per three caster
levels, maximum six at 18th, contiguous placement, stationary), `creeping-doom` (one centipede swarm
per two caster levels, maximum ten at 20th, non-adjacent placement, stationary unless commanded as a
standard action within 100 feet), `elemental-swarm` (three waves — 2d4 Large at completion, 1d4 Huge
ten minutes later, one greater ten minutes after that, at maximum hit points per Hit Die, with the
druid's plane choice and the cleric's domain-matched portal, explicit obedience, and dismissal
singly or in groups; all twelve elementals resolve through `summonCreaturesById`),
`summon-instrument` (the one object summon: a handheld instrument of the caster's choice that plays
only for the summoner), and `storm-of-vengeance` (the staged concentrated-rounds schedule: deafening
thunder, acid, six caster-directed lightning bolts, hail, and the rounds-5-10 visibility, speed,
ranged-attack, and spell-disruption rules). Creature references are registry-qualified
(`creatureChoices`), and the bake validates them fail closed in both directions: an unresolvable
choice is a bake error, and a transcribed block left in `awaitingTranscription` is a bake error
demanding promotion into the choice list. Three Summoning-school spells stay deliberately untyped
for lack of their machinery — Drawmij's instant summons and Leomund's secret chest (both need the
item-custody transfer machinery: mark-paired anchors, ethereal relocation, retrieval conditions) and
trap the soul (soul-imprisonment semantics: the HD-priced gem vessel and the trigger-object
auto-capture) — with this paragraph as their recorded stay reason. The Conjuration (Calling) family
(gate, the planar binding and planar ally trios) and the Creation neighbors (phantom steed,
shambler, unseen servant) remain the summon-system's next slices.

#### The Conjuration (Calling) family closes; the Creation neighbors land (2026-12-05)

The DM supplied the Shambling Mound stat block (Large Plant, 8d8+24, BAB +6 grapple +15
formula-exact, AC 20 touch 9 flat-footed 20, electricity immunity, fire resistance 10, CR 6, LA +6),
transcribed into ANIMALS.txt — the plant the shambler spell summons at 11 Hit Dice (the block
advances 9–12 HD with Constitution +3 per HD, so the spell row records the 11-HD override and its
11d8+33 derivation). The first animal-file creature with a typed defense line: the no-typed-defenses
census now carves out the mound explicitly. The Conjuration (Calling) family is fully typed and
closed — gate (the two-mode portal: planar travel and the 1,000-XP calling with the HD control
rules), the planar binding trio (one trap-and-service machinery pinned identical across tiers, Hit
Dice maxima 6/12/18; Will save, SR does not prevent the call, three escape methods once per day
each, the opposed-Charisma bargain with its natural-1 break-free), and the planar ally trio (the
deity's vassals: Hit Dice maxima 6/12/18, up to one/two/three same-kind creatures, the 100/500/1,000
gp-per-HD payment schedule, XP 100/250/500) — all adjudicate-only rows. The Creation neighbors:
phantom steed (quasi-real mount, AC 18, 7 hp +1/level, speed 20 ft/level to 240, the CL 8/10/12/14
power ladder), shambler (the summon-creature row against `animalsById['shambling-mound']`, 1d4+2
mounds at 11 HD, seven days or seven months guard duty), and unseen servant (Str 2 force, the
20/100-pound limits, DC-10 untrained-skill ceiling, no attack rolls ever, dissipates on 6 points of
area damage). The Creation school's remainder (the fog walls, the object-creation pair,
Mordenkainen's faithful hound and mansion, phase door, and friends) is the next slice.

#### The Conjuration (Creation) school closes (2026-12-05)

The largest spell slice yet: all 24 untyped Creation spells typed, closing the school. The fog
family shares the `fog-area` operation — a 20-foot-radius, 20-foot-high bank obscuring sight beyond
5 feet (20% / total concealment), with wind dispersal per the prose (fog cloud: moderate 4 rounds /
strong 1; solid fog and acid fog: severe only) — that solid fog thickens into a movement barrier
(5-foot speed, –2 melee attack and damage, no ranged weapons but magic rays, no 5-foot step, falling
damage reduced 1d6 per 10 feet) and acid fog adds 2d6 acid on the caster's turn to every creature
and object within. Cloudkill stages its poison by Hit Dice (≤3 auto-kill no save; 4–6 slain unless
Fortitude — success means 1d4 Con damage each round; 6+ takes 1d4 Con damage each round, Fort
halves; the source's 6-HD overlap transcribed as printed) and rolls forward 10 feet per round;
incendiary cloud burns 4d6 fire (Reflex half each round) and moves up to 60 feet per round under
concentration. Sleet storm (40-foot cylinder, DC 10 Balance at half speed, extinguishes torches),
web (anchoring, the DC 20 Strength / DC 25 Escape Artist escape ladder, 5-feet-cover /
20-feet-total-cover, 2d4 fire to creatures within burning webs), and Evard's black tentacles
(grapple modifier caster level +8 as a Large Str-19 attacker, 1d6+4 crushing, immune to all damage)
type the area hazards. Acid splash and Melf's acid arrow are the engine's first `damage-delivery`
rows (ranged touch). The object creations ride `create-object`: create water (2 gallons/level, the
8-lb-gallon weights), create food and water (three humans or one horse per level for 24 hours; decay
and purify-freshness rules), minor creation (1 cu ft/level of vegetable matter; using a created
object as a material component fails the spell), and major creation with its per-material duration
table (vegetable 2 hr/level → stone 1 hr/level → precious 20 min/level → gems 10 min/level → rare
metals 1 round/level, no cold iron). The wall trio rides `wall` with per-square hit points,
hardness, and break DCs (iron 30 hp/inch hardness 10 DC 25+2; stone 15 hp/inch hardness 8 DC 20+2;
iron's topple crush 10d6 Large-or-smaller), and wall of thorns deals 25-minus-AC per round of
movement (Dexterity and dodge excluded). The refuges and guards are their own operations: Leomund's
secure shelter (arcane-locked, alarmed, unseen-servant staffed), Mordenkainen's faithful hound
(30-foot bark, +10 bite 2d6+3, the 1-hour → 1-round duration flip, 100-foot leash), the magnificent
mansion (two servants per level as visible unseen servants), phase door (usage-counted,
observable-actions-only trigger conditions), sepia snake sigil (suspended animation without spell
recovery), and fire seeds (the 20d6 acorn pool and the eight-berry command-detonated bombs). The
Conjuration frontier is now exactly accounted: Healing (13) and Teleportation (10) remain their own
coherent slices, plus the three deliberate Summoning stays with recorded reasons.

#### The Conjuration (Healing) family closes (2026-12-05)

The poison pair stages its immunity differently, transcribed verbatim: delay poison postpones any
poison in the system or encountered during the duration until after it (and cures nothing), while
neutralize poison ends temporary effects, grants save-free immunity for its 10 minutes/level, and
carries the alternative detoxify-a-poisonous-creature-or-object use. The removal quartet rides the
healing operation with explicit removal lists: remove blindness/deafness (cures one of the pair,
normal or magical, repairs but does not replace lost organs, counters and dispels both spells),
remove disease (all diseases, parasites including green slime, the special-disease caveat, no
reinfection prevention), remove paralysis (the reroll ladder — negated at one creature, +4
resistance at two, +2 at three or four), and heal mount (heal's machinery narrowed to the paladin's
special mount). The restoration trio ladders: lesser (dispel one ability penalty or cure 1d4 damage
to one score; exhausted improves to fatigued), restoration (plus one level restored within one day
per caster level of the casting, all temporary damage, one ability's permanent drain, 100 gp diamond
dust), greater (all negative levels within one week per caster level, all abilities,
insanity/confusion removal, 500 XP). Regenerate types limb regrowth (1 round if members present,
2d10 otherwise), 4d8 +1/level (max +35), and all nonlethal damage. The raise-dead trio shares its
ordeal machinery (soul free and willing, level/HD loss unrepaired, the 50% prepared-spell and
spontaneous-slot losses, hit points equal to current Hit Dice, the whole-body requirement, the
creature-type and old-age exclusions) and ladders its mercy: raise dead (one day per caster level,
body whole, 5,000 gp), resurrection (10 years per caster level, any small portion of the body, full
hit points with no spell loss but still one level, 10,000 gp), true resurrection (no remains needed
given unambiguous identification, no level loss at all, elementals and outsiders may return, 25,000
gp — the trio's material costs pinned at 5,000/10,000/25,000 with the true-resurrection price
verified against d20srd.org). The Conjuration frontier is now exactly the Teleportation family (10)
plus the three deliberate Summoning stays.

#### The Conjuration (Teleportation) family closes — the school is complete (2026-12-05)

The teleport row's d% familiarity table and the carried-objects/willing-creature party rules moved
into shared helpers (`_teleport_familiarity_table`, `_teleport_party_rules`) that the whole family
now reuses. Greater teleport overrides the base machinery: no range limit, no off-target chance, an
unseen destination requires a reliable description, and insufficient or misleading information
deposits the caster back where they started. Teleport object moves an object (never creatures or
magical forces) on the same d% table with the Ethereal-Plane option — the origin point stays faintly
magical until the item is retrieved, and a targeted dispel magic brings it back. Dimension door
trades the table for an exact arrival with the three-step shunt ladder (1d6 and 100 feet, +2d6 and
1,000 feet, +4d6 and the spell fails). The fixtures and banishments are their own operations:
teleportation circle (a nearly-invisible 5-foot circle teleporting as greater teleport to a fixed
destination, the rogue-only Search/Disable Device DC 34 trap rules, permanency with the 10-minute
re-arm), plane shift (up to eight willing hand-linkers, the 5d%-mile arrival scatter,
instantaneous-then-ends), refuge (the willingly-given escape token broken with its command word, or
the altered casting that pulls the caster to within 10 feet of the possessor with no choice to
refuse), transport via plants and tree stride (the druids' plant network — same-kind living plants,
the five-band transport-range table, one entry per caster level, the slain-if-the-tree-falls rule),
word of recall (the sanctuary designated at preparation, arriving in its 10-by-10 area, the
possession-blocking Will save), and maze (the DC 20 Intelligence escape each round, the 10-minute
expiry, teleport and dimension door useless but plane shift an exit, minotaurs immune). Tree
stride's unstated saving throw and spell resistance are recorded as a source note (review), not
invented. **The Conjuration school is complete**: every spell typed except Drawmij's instant
summons, Leomund's secret chest, and trap the soul, whose recorded stay reasons are unchanged. The
spell-typing frontier moves to the school of the user's choosing.

#### The Evocation energy-blast family closes (2026-12-05)

The largest spell family slice: 33 Evocation spells typed — the damage-delivery core through the
shared `_energy_blast` helper (energy, the dice schedule, the save, the area, spell resistance) plus
the fixture-shaped strays. The blasts: fireball and delayed blast fireball (the bead rules — ranged
touch through narrow passages, the 5-round delay, the 25% handle-detonation chance), lightning bolt
and chain lightning (the arc targeting: secondaries = caster level max 20, half damage, 30 feet of
the primary, no repeats), burning hands, cone of cold, ice storm (the one no-save blast, 3d6
bludgeoning + 2d6 cold, –4 Listen, half-speed ground), meteor swarm (four spheres; targeted = ranged
touch with 2d6 bludgeoning no save and no save vs fire; separate saves per sphere), scorching ray
(rays 1 + 1 per four levels beyond 3rd, max 3), searing light (the four-row per-target damage table
with the light-vulnerable-undead tier), polar ray, ray of frost, shocking grasp (+3 vs metal), magic
missile (unerring force; two at 3rd through five at 9th), produce flame and flame blade (dual
touch/thrown delivery, per-attack duration costs), flame strike (half fire, half divine power immune
to fire resistance), fire storm (the plant-creature exclusion), call lightning and call lightning
storm (3d6/5d6 bolts, 3d10/5d10 stormy outdoors, max 10/15 bolts), shatter (area, targeted, and
crystalline-creature forms), sunbeam and sunburst (blindness with the undead 1d6/level tiers and the
destruction clause, fungi/mold/oozes/slimes treated as undead, sunburst's darkness-dispelling),
flaming sphere (the directed rolling ball), chaos hammer (the lawful/neutral/chaotic damage split
with the slow rider), blade barrier (force damage with the cover bonus), fire shield (warm/chill
retaliation split, the source's unstated save/SR recorded as a review note), gust of wind (the size
ladder, Fortitude negates as printed), wind wall (the ranged-deflection rules), wall of fire (the
radiant bands, pass-through damage, cold extinguishing), whirlwind (the two-save pickup ladder),
holy sword (+5 holy, magic circle emission), and sympathetic vibration (structure-only, hardness
ignored). The Evocation remainder is the force-object family (the five Bigby's hands, Mordenkainen's
sword, spiritual weapon, Tenser's floating disk, Otiluke's spheres, forcecage, wall of force, wall
of ice), the light family (dancing lights, continual flame, darkness, deeper darkness, daylight,
faerie fire, invisibility purge), and the odd fixtures (contingency, miracle, sending, imbue with
spell ability, helping hand, earthquake).

#### The Evocation force-object family closes (2026-12-05)

Fourteen spells typed. The five Bigby's hands share `_bigby_hand` — the interposing-hand base
machinery (a Large hand with the caster's undamaged hit points, AC 20 (–1 size, +11 natural), saves
as the caster, no attacks of opportunity, blocked by antimagic fields but not by prismatic walls,
destroyed by disintegrate or dispel magic, the 2,000-pound push-past slowdown, move-action
retargeting) — and differ only in offense: interposing (cover +4, never pursues), forceful (the +14
bull rush with its always-on charging bonus and no speed limit), grasping (contact +10 / grapple
with +4-for-Large, holds without harming, +16 bull rush), clenched fist (moves 60 feet, 1d8+11,
Fortitude or stunned 1 round, +15 bull rush), and crushing (grapple +12 for Strength 35, 2d6+12
lethal per check, +18 bull rush). The floating weapons strike on their own: spiritual weapon (1d8 +1
per three levels max +5, BAB + Wisdom, strikes as a spell so damage reduction doesn't help, force so
incorporeal miss chances don't apply, the first-strike spell-resistance check that dispels on
resistance, move-action redirection, touch AC 12) and Mordenkainen's sword (CLA +3 enhancement,
4d6+3 force, 19–20/x2, standard-action redirection, AC 13). Tenser's floating disk carries the
100-lb-per-level load and the wink-out conditions. The Otiluke's spheres trap: resilient sphere's
damage-immune globe with its four destroyers (rods of cancellation and negation, disintegrate,
targeted dispel magic — all without harm to the subject), the telekinetic variant's one-sixteenth
weightlessness with the 5,000-pound lift and the harmless 60-foot fall, and the freezing sphere's
water-freezing rules with the DC 25 Strength/Escape Artist escape and the held-charge burst on the
caster. The force walls: forcecage (barred 20-foot cube vs windowless 10-foot cell,
ethereal-blocking walls, resists dispel magic), wall of force (immune to all damage, the four
destroyers, gaze attacks operate through it), and wall of ice (3 hp/inch, break DC 15 + caster
level, the no-save frigid air after a breach, the hemisphere without it, the disruption save that
fails the spell). Evocation's remainder is now exactly the light family (7) and the odd fixtures
(contingency, earthquake, helping hand, imbue with spell ability, miracle, sending) plus Leomund's
tiny hut.

#### The Evocation school closes (2026-12-05)

The final 14 spells: the light family shares the `light-and-darkness` operation — darkness (20-ft
radius), deeper darkness (60-ft, counters including daylight and light), and daylight (60 bright +
60 dim, and explicitly _not_ true daylight for light-vulnerable creatures), each carrying the
20%-concealment-even-for-darkvision rule, the lightproof-covering block, the mutual temporary
negation when brought together, and the counters/dispels ladder. Dancing lights (the three versions,
the 10-foot mutual radius, permanency), continual flame (heatless, coverable not smotherable),
faerie fire (the concealment-negation list including the 2nd-level-or-higher darkness carve-out),
and invisibility purge (its unstated save/SR recorded as a review note) type the rest of the family.
The fixtures are their own operations: contingency (the one-third-caster- level max-6th companion,
the 10-minute minimum combined casting, the one-at-a-time dispel, the 1,500-gp statuette),
earthquake (the full terrain table — cave collapse, cliffs, open ground with the 25% fissure roll
and the grinding-shut kill, structures at 100 unhalved damage, the quicksand marsh, the
pinned-rubble minute clock), helping hand (the seven-row locate table, the outstretched-palm
failure, the closest-match-only rule), imbue with spell ability (the HD table, the caster-level
variable characteristics, the 4th-level slot lock), Leomund's tiny hut (the 70° interior with its
1-degree-for-1 rule, the hurricane threshold, the total-concealment occupants), miracle (the four
XP-free standard requests, the 5,000-XP powerful requests, the 9th-level save DCs, the >100-gp
component pass-through, the refusal clause), and sending (the 25-word limit, the 5% cross-plane
failure). **The Evocation school is fully typed** — 61 spells typed across three slices (the
energy-blast core, the force-object family, and the lights and fixtures). The spell-typing frontier
now stands at 264 untyped spells, led by Transmutation (82), Divination (39+3), and Abjuration (37).

#### Transmutation opens: the polymorph family and the personal buffs (2026-12-05)

Nineteen spells typed. The polymorph family rides the `form-assumption` operation alter self
established: polymorph (same type, one size step, HD cap 5, the physical-qualities gains list, the
120/60 movement caps) keeps its own supernatural and spell-like abilities except those needing a
body part the new form lacks — its defining difference from alter self; shapechange (any nonunique
creature, Fine to Colossal, HD cap 25, incorporeal and gaseous forms allowed) grants all
extraordinary and supernatural abilities of the form and takes its type — with the source's
self-contradiction between its alter-self-derived body text (Ex attacks only) and its override
paragraph (all Ex and Su) transcribed as printed with an anomaly note and the override marked
operative; animal shapes is the mass tier (one willing creature per caster level within 30 feet, all
the same animal kind, HD cap 20, the alternate-form special ability, individual full-round opt-out);
polymorph any object is its own operation with the duration-factor increase list and the seven-row
duration table (pebble-to-human 20 minutes through manticore-to-shrew permanent), the granted
Intelligence, the barred valuable materials and cold-iron reproduction, and the seven-spell
duplicate list; reduce animal rides the size-change operation with the natural-attack damage
reduction. The personal buffs: blink's two-plane defense and offense ladder (50/20/0 miss chances by
attacker capability, the +2 invisible strike, the 1d6-per-5-feet shunt), darkvision (permanency),
feather fall (the free-action-even-off-turn casting, the size equivalences), gaseous form (DR
10/magic, the armor-worthless list, perfect 10-foot flight), glibness (+30 Bluff with the
caster-level-check lie shield), pass without trace, water walk (even lava — heat still applies),
wind walk (10-ft perfect or 600-ft poor flight, the 5-round form changes, the 600-ft warning
descent), the ethereal pair (one shared base state, etherealness adding the hand-linked companions),
time stop (1d4+1 apparent rounds, the invulnerability rule, the antimagic-field bar), meld into
stone (the spell-interaction table: stone shape 3d6 without expulsion, passwall without damage),
statue (hardness 8, the free-action flicker), and tree shape (+10 natural armor, Dex and speed 0,
critical immunity). Transmutation's remainder: the plant family, the object-transformation
utilities, the telekinesis family, and the rest of the buffs.

#### Transmutation continues: the plant/wood family (2026-12-05)

Seventeen spells. The ground effects: entangle (40-ft.-radius spread, the full-round DC 20
Strength/Escape Artist break-free, the Reflex-partial not-entangled-but-half-speed outcome, the
each-round re-entangle attempts, and the plants'-nature note) and the spike pair typed as magic
traps — spike growth (1d4 piercing per 5 feet on foot, appearance unchanged, the outdoor-setting
exclusion list, the Reflex-partial foot/leg injuries that halve land speed for 24 hours or until a
cure spell with the 10-minute Heal-check dressing alternative, rogue-only Search DC 28 or 27 for a
ranger) and spike stones (half speed through the area as the base impediment, 1d8 piercing per 5
feet, the same injury machinery, Search DC 29). The plant-creature control pair: command plants
sways (attitude friendly, opposed-Charisma check for anything the plant wouldn't ordinarily do,
retries not allowed, no suicidal orders) while control plants commands outright by voice in any
language, ignores suicidal commands — and drops spell resistance to No where command plants carries
Yes; transcribed as printed. Animate plants rides the animated-object statistics (one Large or
smaller plant per three caster levels with the Huge/Gargantuan/Colossal equivalences, move-action
retargeting, no plant creatures or nonliving vegetable matter) with its alternative usage
duplicating entangle at spell-resistance-bypassing strength for 1 hour/level. The growth pair carry
their two versions (overgrowth 5-ft speed — 10 for Large+ against enrich-one-third-above; prune to
one-third size against stunt one-third-below) and counter each other by name. The treant-makers:
liveoak (healthy Huge oak, placement limits, one-word-per-level trigger phrase, dispel vs release
rooting) and changestaff (the 28-day ash/oak/yew preparation, crumbles-to-powder staff destruction,
always-at-full-strength respawning). The utilities: spellstaff (permanent until discharged, one
spell, stored components), ironwood (steel equivalence, metal-spells-blanket with the wood-spells
carve-out and the does-not-burn clause, the half-amount +1 enhancement path), warp wood (the size
equivalences, the unwarp mode, make-whole's uselessness against it), wood shape (the 30%
moving-parts failure), goodberry (2d4 berries, the 8-hp/24-hour cap), quench (nonmagical fire
extinguishing, the +15-capped dispel check, 15d6-capped fire-elemental damage, the artifact- immune
magic-item targeting), and giant vermin (the CL-to-size ladder Medium through Colossal, simple
commands only). Transmutation's remainder: the object-transmutation utilities, the telekinesis
family, and the rest of the buffs.

#### Transmutation continues: the object/cantrip utilities (2026-12-05)

Fifteen spells. The pocket toolkit: mage hand (5-lb. unattended telekinesis, move-action 15-foot
propulsion, range-exceeded ending, the school's first concentration-kind duration riding as {'kind':
'concentration'}) and open/close (the 30-pound cap, the anything-resists failure, the brass key).
The repair pair: mending's full text (small breaks, the one-break weld list, rejoined
ceramic/wood/leather, magic items repaired but not restored, no rods/staffs/wands, no creatures
including constructs) and make whole — whose printed block repeats the mending prose before an
override paragraph that removes the small-breaks and one-break limits entirely (any substance,
multiple breaks, as strong as new); the override transcribed as operative with the borrowed-intro
structure noted in the row. The writing utilities: erase (the removable list vs illusory script and
symbol spells, the 90% unheld nonmagical chance, the DC 15 caster-level check with the
natural-1-or-2 always-fail clause and the activate-instead failure on explosive runes/glyph/sepia
snake sigil — the registry's "See text" saving throw carries a prose-defines-no-save note) and
secret page (the special-word reveal with at-will re-hiding and double-repetition removal, detect
magic's dim-magic-only, true seeing's presence-not-contents unless combined with comprehend
languages, the erase vulnerability). The rope pair: animate rope (the 50-ft.+5/level length with the
thickness/diameter adjustments, the six-command vocabulary at one move-action command per round, the
1-foot enwrap radius via ranged touch, the 2-HP/AC-10/DC-23-burst hempen statistics, the
bound-spellcaster DC 15 Concentration check, the +2 Use Rope bonus) and rope trick (the
extradimensional space outside the multiverse of extradimensional spaces, the eight-creature cap
with the rope-counts-as-one rule, 16,000-pound support, the invisible see-only-out window, the
interface blocks spells and area effects, the everything-drops-out ending, the nesting hazard note).
The movers and makers: animate objects (one Small/CL with the five-step equivalence ladder,
permanency), fabricate (same-material conversion, minerals at one-tenth volume, the Craft-check
clause, casting time 1 round per 10 cu. ft.), and shrink item (1/16 per dimension ≈ 1/4,000
volume/mass, four size categories, the clothlike option, the toss-or-command restore that ends the
spell, shrinking even burning fire, the permanency caster-only clause; the registry's manual "One
day/level; see text" rode as an explicit day/level dict). The messaging pair: message (the four-item
barrier list, the non-straight open-path circumvention, sound-not-meaning, the lip-reading note,
copper-wire focus) and whispering wind (delivery-whether-or-not-anyone-listens, the
25-word/1-round-sounds/faint-stirring payload options, the 1-mph to 1-mile-per-10-minutes speed
band, the swirl-and-wait delivery, the no-verbal-components rule shared with magic mouth; the
registry's manual "No more than 1 hour/level or until discharged" rode as an explicit hour/level
dict with noMoreThan and untilDischarged flags). Transmutation's remainder: the stone/earth/metal
family and the misc tail.

#### Transmutation continues: the stone/earth/metal family (2026-12-05)

Fourteen spells. The terrain reshapers: soften earth and stone (the mud/sand/clay triad, the
1-to-4-foot depth by ground toughness, the Reflex-caught 1d2-rounds mud trap vs the half-speed
success, the loose-dirt floor rules, cavern ceilings and cliff faces with their moderate collapses,
and the settle-damage clause for manufactured structures) and move earth (dirt only — the
no-rock-formations bar, the 10-minutes-per-150-foot-square casting scale peaking at 4 hours 10
minutes for the 750-foot maximum, the glacierlike fluidity, the no-tunneling and no-burying bars).
The transmute trio: transmute mud to rock (the escape-before-hardening Reflex, countering rock to
mud) and transmute rock to mud (magical stone untouched, the 10-foot mud depth, the hip/chest-deep
sink with 5-foot speed and the –2 attack/AC, the brush bridge, the ceiling casting's 8d6 cave-in
halved on Reflex, the worked-stone immunity gradient from castles to small buildings, the
dispel/mud-to-rock restore and the days-long evaporation) — plus transmute metal to wood (the area
burst, the 20+CL magic-object SR, artifact immunity, the –2 weapons and the
splinter-on-natural-1-or-2 rule, the armor's strike-driven decay on natural 19–20, and wish-class
restoration only). The metal-bane pair share a temperature-metal operation: chill metal and heat
metal (the no-save unattended nonmagical metal vs magical saves, the one-fifth- weight full-damage
rule with the 1–2-point minimum, the seven-round warm/hot/searing ladder, the point-for-point
cold/fire negation, and the underwater asymmetry — chill freezes and floats, heat half-damages and
boils). Stone shape transcribes as wood shape's stone twin (the 30% moving-parts failure, soft-clay
material). The targeted destroyers: rusting grasp (touch destruction of iron, the 3-foot-radius
oversized rule, metal magic-item immunity, the 1d6-AC combat corrosion, the AoO-provoking weapon
strikes, 3d6+CL against ferrous creatures, the manual see-text duration riding as 1 round/level
touch attacks), repel wood (the set-path wave, the 3-inch fixed/loose split, the 40-feet-per-round
repulsion, the shield loosed as a move action, magic items repelled but antimagic blocks), passwall
(10 + 5-per-three-levels depth to the 25-foot cap, the niche rule for thick walls, the
nearest-vs-far-exit ejection split between natural expiry and dispel), reverse gravity (the upward
fall, the top-of-area oscillation, the Reflex secure-itself needing a hold), stone to flesh (the
petrification cure with the DC 15 Fortitude survival save, the inert-flesh rule with the
stone-golem-to-flesh-golem example, the 1-to-3-foot cylinder), and awaken (the 24-hour casting with
the caster's Will save at 10 + HD to succeed, the animated-object tree with 3d6 ability scores and
the plant type, the animal's 3d6 Int/+1d3 Cha/+2 HD becoming magical beast (augmented animal) barred
from companion roles, the language grant, and the 250 XP cost). Transmutation's remainder: the misc
tail.

#### Transmutation school closes: the misc tail (2026-12-05)

Seventeen spells close the school. The creation/consumption pair: bless water (the 25-gp
powdered-silver component, Will-negates-object) and purify food and drink (the spoils-unholy-water
clause, the no-subsequent-decay bar, the 8-pounds-per-gallon note). The elemental-control quartet:
control water (lower's whirlpool-on-the-deep-ocean rule and its slow-on-water-creatures effect,
raise's spill-over-onto-land, the reshape-a-dimension rule), control weather (the season table
Spring through Late winter, the 10-minute manifestation cadence, the standard-action redesignation,
the druid's doubled duration and 3-mile radius, 4d12 hours), and control winds (the four wind
patterns, the eye of calm, the per-three-levels strength step, the Fortitude-each-round exposure,
and the five-step wind ladder from strong-sailing to tornado-destroys-nonfortified). The weapon
rites: corrupt weapon (bless weapon's evil counterpart — the not-actual-enhancement bypass rule, the
alignment-override, the projectiles-don't-confer clause, every threat against good a critical,
keen/vorpal exempt), disrupting weapon (the HD-capped destruction on a Will save with SR not
applying to it), flame arrow (fifty touching projectiles, +1d6 fire, ignites objects not creatures),
and magic stone (hurled-20/slung-50 range increments, 1d6+1 or 2d6+2 against undead, the
30-minute-or-discharged life). The death machinery: disintegrate (the 2d6/CL ray capped at 40d6, the
fine-dust disintegration with equipment unaffected, the force-object interaction vs globes and
antimagic, the 5d6 partial-save path, one target per casting), temporal stasis (the untouchable
suspended animation until dispel or freedom, the 5,000-gp dust), and reincarnate (the willing-soul
gate, the 1-hour new young adult body, the unchanged class/BAB/saves/HP, the level-or-Con loss that
cannot be repaired, the fifteen-row humanoid d% table — whose TXT print dropped the + prefixes on
positive Con entries, restored from d20srd.org with the anomaly recorded in the row, and the
other-race, unreturnable-type, and no-old-age bars). The slot utilities: mordenkainen's lucubration
(recall one ≤5th-level spell cast within 24 hours, components must be re-provided) and rary's
mnemonic enhancer (prepare three levels with cantrips as halves, or retain a just-cast ≤3rd, both
fading after 24 hours uncast). The snare (Search DC 23 with trapfinding, the tree-snap 1d6 lift vs
the entangling fallback, DC 23 Escape Artist or Strength as a full-round action, AC 7 / 5 hp,
until-triggered-or-broken riding as adjudicate-only). Pyrotechnics (fireworks' 120-foot Will-negated
blindness vs smoke's darkvision-defeating cloud with the –4 Str/Dex and the after-leaving
persistence, SR split between the versions, the magical-fire source damage). Telekinesis's three
modes: sustained force (25 lb/CL at 20 ft/round, the one-hand manipulation with Intelligence-check
delicate work, ends on dropped concentration or range-forcing), the combat maneuver (bull
rush/disarm/grapple/trip without AoOs, CL for BAB, Int or Cha for Str/Dex, no reactive attempts, no
save but SR applies), and the violent thrust (one object or creature per CL hurled by attack rolls,
weapons as standard damage with arrows as daggers, creatures negating by Will, the fall-as-10-feet
impact). Transmutation is closed: all 82 spells typed, the largest school in the book, following
Evocation and Conjuration.

#### Divination opens: the detect and scry/locate families (2026-12-05)

Twenty-one spells. The alignment quartet rides a shared `_alignment_detect` helper: the three-round
study ladder (presence, count-and-strongest, power-and-location with direction-only outside line of
sight), the overwhelming-aura stun rule (opposite-aligned caster, source HD or level at least twice
character level, stunned 1 round and the spell ends), the five-row aura power table (evil creature /
undead / evil outsider / evil-deity cleric / evil item or spell HD and level bands), the four-row
lingering-aura table (dim auras from 1d6 rounds to 1d6 days), and the standard barrier list. The TXT
prints detect good and detect law with detect evil's body verbatim plus override paragraphs (and
detect chaos likewise) — the borrowed-body structure noted in each row with the override machinery
transcribed per alignment; detect good's extra note that healing potions, antidotes, and similar
beneficial items are not good is captured. Detect magic carries the Spellcraft-check third round
(one check per aura, DC 15 + spell level or 15 + half caster level for a nonspell effect), the
two-row spell/item power table, the distortion note, and permanency. Detect animals or plants brings
the four condition categories (normal 90%+ through weak/terminal) with the weaker-category rule;
detect snares and pits transcribes its hazard detections (quicksand the snare, sinkhole the pit,
unsafe natural rock the deadfall) against its complex/magic/safe-trap exclusions; detect thoughts
adds the Int-26-overwhelming stun, the location limit, and the Will-negated third round with
animal-intelligence instinctual thoughts; detect undead gets its own four-row HD strength table and
the good-aligned stun. Detect scrying types the opposed-caster-level-check scrier vision; the sensor
family spans arcane eye (the 30/10-foot speeds, the 1-inch gap, the inert-without-concentration
rule), clairaudience/ clairvoyance (the known-locale gate, the enhanced-senses block, the lighting
asymmetry), and greater scrying — with the full knowledge/connection save-modifier tables, the
5%-per-level through-sensor spell list, the 24-hour retry bar, and the learn/return/break
anti-scrier task list (DCs 30/50/opposed, the 21st-level floor). Locate object and locate creature
split the shared direction-sensing operation (the latter's printed block carries locate object's
body verbatim with the override noted); discern location's nothing-short-of list, find the path's
maze-exit-in-a-single-round clause and the recipient-only keying, find traps' half-caster-level
insight bonus capped at +10 with the no-disable note, and know direction's get-lost-again clause.
Divination's remainder: the augury/commune divination chain, the legend-lore family, the language
and telepathy utilities, and the sight enhancements.

#### Divination school closes: the divination chain and the utilities (2026-12-05)

Twenty-one spells close the school. The divination chain: augury (the 70% + 1%-per-level chance
capped at 90%, the secretly-made roll, the four-result ladder Weal/Woe/Weal-and-woe/Nothing, the
half-an-hour foresight horizon, and the shared-dice rule for repeated castings on the same topic),
divination (the same chance machinery at one-week horizon with the false-information exception),
commune (one yes-or-no question per caster level with "Unclear" legitimate and the five-word phrase
escape hatch, the entity-purpose caveat, the 100 XP cost), commune with nature (three facts from the
nine-subject list, the mile-per-level outdoor vs 100-feet-per-level underground radii, the
no-dungeons-or-towns bar), contact other plane (the full seven-row plane table with the
parenthesized appropriate-Elemental column, the Int/Cha-to-8 decrease machinery, one question per
two caster levels, the four answer results), legend lore (the three knowledge tiers
1d4x10-minutes/1d10-days/2d6-weeks with the recursive better-next-time clauses, the 11th-level rule
of thumb), and vision — printed with legend lore's body verbatim (plus the lesser-spells preamble)
and the override paragraph operative: the CL-check-with-maximum-+25 machinery and the 100 XP cost.
The item-analysis pair: analyze dweomer (free-action-per-round examination, the attended object's
Will save with the 24-hour immunity, artifacts excluded) and identify (the 100-gp pearl infusion,
artifact exclusion). The sight pair: arcane sight (the no-concentration detect-magic analogue at 120
feet, the standard-action creature probe registering spell-like as arcane, permanency) with its
greater override (automatic spell/effect identification, no item identification, no permanency — the
borrowed body noted). The language utilities: comprehend languages (touch-gated,
literal-meaning-only, the 250-word page rate, secret-page/illusory-script foiling, permanency), read
magic (the thereafter-reads-free clause, the glyph/symbol Spellcraft DCs 13/16/10+level,
permanency), and tongues (one language at a time with several understood, the voice-range limit,
permanency). The eyes: prying eyes (1d4+CL Fine-construct scouts with the full stat block — 1 hp, AC
18, fly 30 perfect, +16 Hide, CL-capped +15 Spot — the 25-word command, the 1-round-per-hour replay
rate, the 1-mile range cutoff with the can't-tell-why-it-died clause, the per-eye dispel rolls) with
its greater override (true seeing at 120 feet, full-speed darkened navigation, +25 Spot cap). The
beast-speech trio shares one operation: speak with animals, speak with plants (the regular plant's
limited surroundings), and stone tell (who-touched-them and what-is-hidden revelations with the
perspective caveat). Rary's telepathic bond (Int 3+ willing creatures, leave-yourself-out option,
any-distance-not-cross-plane, the two-creatures- per-permanency limit). Divination is closed: all 42
spells typed.

#### Abjuration opens: the wards-and-barriers slice (2026-12-05)

Fourteen spells. The alarm ward (Tiny-or-larger trigger with the password exemption, the mental
variant's one-mile single-ping that wakes from sleep without breaking concentration vs the audible
hand-bell with its 10-feet-per-door and 20-feet-per-wall reductions, the 180-foot faint hearing,
ethereal and astral creatures exempt, permanency). The portal-lock pair on one operation: hold
portal (wood/metal/stone, negated by knock or dispel, +5 break DC) and arcane lock (+10 break DC,
the owner-passes-freely rule, knock suppresses for 10 minutes without removing, gold-dust material,
permanent). The energy-protection family on a shared helper — protection from
acid/fire/frost/lightning/thunder (the 12-points-per-caster-level pool capped at 120 at 10th, the
resist-energy overlap-and-no-stack note) with the frost/cold and thunder/sonic name-vs-damage-type
splits noted in the rows. The perception-hiding pair: hide from animals (all sensory capabilities
excluded, ends on touch or attack) and hide from undead (the nonintelligent-auto-affected vs
intelligent-single-Will split, the turn-or-command trigger). Sanctuary's attack-refusing Will gate
with the lost-action consequence and the subject-breaks-by- attacking rule. Remove fear (the +4
morale bonus, the suppression of an active fear effect, countering cause fear — its manual "10
minutes; see text" riding as an explicit 10-minute dict). The divination-concealment pair:
undetectable alignment (24 hours, all forms of divination) and obscure object (8 hours, the
targeted-vs-nearby failure split). Abjuration's remainder: the dispel family, the
shell/globe/repulsion family, the glyph/trap family, and the great banishments.

#### Abjuration slice 2: the dispel-and-repulsion family (2026-12-05)

Eight spells. The dispel family on a shared helper (the TXT gives greater dispel magic the full
dispel magic prose and overrides only the check): three modes — the targeted dispel (1d20 + CL,
maximum +10 vs +20, DC 11 + spell level, the conjured-object check that ends the conjuring spell,
magic items suppressed 1d4 rounds with interdimensional interfaces closed, artifacts and deities
untouched, automatic success on your own spells), the area dispel (20-ft. radius, highest-level
spell first with progressive fallback, overlapping areas end only in the overlap, conjured creatures
returned whence they came), and the counterspell (a dispel check rather than a true counter).
Greater adds the remove-curse clause. Instantaneous-duration effects cannot be dispelled; spell-like
effects can be dispelled but not countered. The hedge-barrier pair: antilife shell (the eleven
hedged creature types and the construct/elemental/outsider/undead exemption, defensive-only use,
forcing collapses the barrier) and antiplant shell (attacks by plant creatures and animated plants,
forcing strains and collapses). Repel metal or stone mirrors repel wood's wave line with the
500-pound loose-object threshold and the armor-drags-bearer rule. Repel vermin: the
one-third-hit-dice gate, the Will-save crossing with 2d6 damage, the pressing pain. Repulsion: the
size-at-casting field, the failed save's no- movement rule, the otherwise-unrestricted actions, the
move-closer nothing-happens clause. Mordenkainen's disjunction: the carry-or-touch exemption,
permanent items' Will save (own or possessor's bonus, whichever is higher), the 1%/CL
antimagic-field destruction with the survivor-shields rule, the artifact 1%/CL with the DC 25
Will-or-lose-all-spellcasting rider (unrecoverable even by miracle or wish) and the 95% attention
note.

#### Abjuration slice 3: the trap-and-glyph family (2026-12-05)

Five spells. Explosive runes: the reading-triggered 6d6 force detonation, the adjacent reader taking
full damage without a save, the 10-foot Reflex-half ring, the written object's full damage, the
instructed-reader exemption, and removal that triggers the explosion on a failed dispel or erase
(rogue Search/Disable Device at DC 28). Fire trap: the open-object trigger on any openable object,
the 5-foot blast centered on the chosen point (1d4 +1/level, max +20, the protected item unharmed),
no second warding spell on the item, knock does not bypass, an unsuccessful dispel does not
detonate, the underwater half-damage steam cloud, and the password attunement (DC 25 + spell level,
27 druidic, 29 arcane; gold dust 25 gp). The glyph-of-warding pair on a shared helper: the four
trigger families (password, physical characteristics, creature type/subtype/kind, alignment or
religion) with the class/Hit-Dice/level prohibition, invisible creatures triggering normally but the
ethereal not, separate cabinet drawers, the probe-proof but dispellable sigil, fooling via
mislead/polymorph/nondetection but not mundane disguise, the DC 13 Spellcraft identification, and
the two versions — blast (1d8 per two levels, caster's energy choice at casting, Reflex half) and
spell glyph (stored spell ≤3rd, level-dependent features from the glyph's casting, intruder-centered
targeting, DC from the stored spell's level). Greater overrides only the blast maximum (10d8), the
storage cap (6th), and the diamond (400 gp). Guards and wards: 200 sq. ft./level across stories, the
five fixed effects (fog with its darkvision-obscuring 5-foot line, arcane-locked doors, regrowing
webs, the direction confusion, lost doors as silent-image walls) plus the pick-one-of-five menu
(dancing lights program, magic mouths, returning stinking cloud, gust of wind, suggestion), the
abjuration radiance, and the split removal rule — dispel takes one effect, Mage's disjunction takes
the whole ward (the TXT's rendering of Mordenkainen's disjunction, kept verbatim).

#### Abjuration slice 4: liberty and prison, the globe and the turning (2026-12-05)

Five spells. Freedom: the thirteen-item restriction list (binding through web) with the
imprisonment/maze carve-out — you must know the subject's name and background and cast at the
entombment spot. Freedom of movement: the standing move-and-attack-normally ward (paralysis, solid
fog, slow, web named), automatic success on grapple checks to resist and to escape, and the
underwater clause (slashing and bludgeoning weapons wielded in hand, not hurled; no water breathing;
the leather-thong material). Lesser globe of invulnerability: the 3rd-level-or-lower exclusion that
swallows area and effect spells but lets anything be cast through or out, the 4th-and-higher and
already-in-effect exemptions, the targeted-not-area dispel rule, the suppressed-not-disrupted note,
and the class-varying spell level rule (glass-bead material). Imprisonment: suspended animation in a
sphere far beneath the earth, freedom-only release at the original locale, the divination carve-outs
(crystal ball and locate object fail, discern location works, wish/miracle reveal but do not free),
and the -4 save penalty for knowing the target's name and life facts. Spell turning: the 1d4+6
secretly rolled pool, the partially-turned fraction math for higher-level incoming spells (damage
split, nondamaging proportional chance), the both-warded resonating field with its four-band d100
table (01-70 drain, 71-80 both affected, 81-97 both nonfunctional 1d4 minutes, 98-100 rift into
another plane, silver-mirror material) — with the row recording that the source states no saving
throw or spell resistance.

#### Abjuration closes: the seals-and-sanctuary slice (2026-12-05)

The last five spells close the school (78 total, all typed). Atonement: the burden-remover with the
repentance requirement, the unwitting/compelled no-cost path, the 500 XP divine intercession for
deliberate misdeeds (the quest-or-penance precedent noted), and the four purposes — reverse magical
alignment change (no XP), restore a paladin's class, restore cleric or druid spell powers
(intentional transgression costs the casting cleric 500 XP, unintentional costs nothing), and
redemption or temptation (the subject's free choice, no duress or magical influence, outsiders and
alignment-locked creatures excluded; prayer beads worth 500 gp in addition to the holy symbol).
Forbiddance: the planar seal that auto-fails all teleportation, plane shifting, astral and ethereal
travel, and summoning; the two-axis alignment damage (6d6 one axis, 12d6 both, Will halves, SR
applies), the exit-and-reenter rule for creatures inside at casting, the optional entry password
selected at casting, the dispeller-must-match-level rule, and the no-overlap boundary rule (holy
water and rare incenses, 1,500 gp plus 1,500 gp per 60-foot cube; 1,000 gp more for a password).
Mind blank: protection from everything that detects, influences, or reads emotions or thoughts, the
limited wish/miracle/wish foil, and the scrying split — area scrying works but doesn't detect the
subject, targeted scrying fails outright (24 hours). Mordenkainen's private sanctum (the TXT's own
heading): the one-way privacy ward — outsiders see a dark foggy mass darkvision cannot penetrate, no
sound escapes, insiders see out normally, scrying perceives nothing within, detect thoughts is
foiled, speech is blocked by the sound barrier but sending/message/telepathy are not, movement
passes freely, permanency applies (lead sheet, opaque glass, cotton, powdered chrysolite).
Sequester: divination-proof and invisible to any form of sight, tactile and device discovery
excepted, the comatose suspended animation, and the save split — an attended or magical object
Will-negates being sequestered, but there is no save to see or detect it (the basilisk-eyelash
material). With this slice Abjuration joins Evocation, Conjuration, and Transmutation as a closed
school; the test pins all 78 typed with the closed-school regression check.

#### Necromancy opens: the undead-command slice (2026-12-05)

Eight spells. Animate dead: the skeleton/zombie creator with its HD economy — twice caster level in
undead HD created per casting (desecrate doubles the limit), only 4 HD per caster level controlled
indefinitely with the excess-release rule (you choose which creatures are freed), the cleric
command/rebuke exemption, the skeleton's must-have-bones corpse rule (the flesh falls off), the
zombie's true-anatomy rule, and the black-onyx gems (25 gp per HD, burned out by the magic). Chill
touch: the two-sided touch — 1d6 negative energy plus 1 Strength damage (Fort partial) against the
living up to one touch per level, but an undead touched takes no damage and instead Will-saves or
flees panicked (1d4 rounds +1 round/CL). The command/control pair: command undead grants favorable
perception (friendly attitude), opposed Charisma checks for orders (no retries, no suicidal orders
for intelligent subjects, basic commands only for nonintelligent, which get no save), threatening
acts break it, commands are audible not telepathic; control undead is voice-based (understood in any
language, works even without vocal communication, reverts at spell's end, intelligent undead
remember). Disrupt undead: the 1d6 positive-energy ray. Halt undead: up to three undead immobilized
like hold person, broken if they are attacked or take damage, nonintelligent subjects get no save.
Spectral hand: the life-force stake (1d4 hp lent, returned when the spell ends even if dispelled,
lost if the hand is destroyed), 4th-level-or-lower touch delivery at +2, strikes from your direction
and cannot flank, incorporeal with improved evasion, your save bonuses, AC 22+ with Int-as-Dex, 1-4
hp. Vampiric touch: 1d6 per two caster levels (max 10d6), temporary hit points equal to damage
dealt, capped at the subject's current hp +10, gone after 1 hour.

#### Necromancy slice 2: the death-dealers (2026-12-05)

Ten spells. Blight: the single-plant wither with the creature/non-creature split (1d6/level max 15d6
with Fort half against plant creatures; a non-creature plant gets no save and dies, and the soil is
untouched). Circle of death: the HD-budget instant kill — 1d4 HD per caster level (max 20d4),
fewest-HD first then closest, the 9-HD ceiling, and wasted Hit Dice (crushed black pearl, 500 gp).
Death knell: the dying creature's life force harvested for 1d8 temporary hit points, +2 Strength,
and +1 effective caster level (no additional spell access) for 10 minutes per HD of the subject.
Destruction: the slay-and-consume (equipment spared) whose failed save can only be reversed by true
resurrection, a carefully worded wish followed by resurrection, or miracle; the successful save's
10d6 fallback. The negative-level ray pair on one helper: enervation's 1d4 short-lived levels (no
save, they never last long enough to drain permanently) versus energy drain's 2d4 (they last longer
— no save to gain, but 24 hours later a Fort save per level whose failure permanently drains a
character level; both rays pay undead-struck temporary hit points, 1d4x5 and 2d4x5 for 1 hour).
Finger of death and slay living: the death-touch pair whose successful saves deal 3d6 +1/level
(finger caps the bonus at +25). Horrid wilting: 1d6/level (max 20d6), upgraded to 1d8/level (max
20d8) against water elementals and plant creatures. Wail of the banshee: the scream that kills one
living creature per level in a 40-foot spread, closest first, yourself excepted.

#### Necromancy slice 3: undead creation and the symbol family (2026-12-05)

Eight spells. The create-undead pair on one helper — create undead's caster-level tier table
(11th-or-lower ghouls, 12th–14th ghasts, 15th–17th mummies, 18th-or-higher mohrgs) and create
greater undead's override table (15th-or-lower shadows, 16th–17th wraiths, 18th–19th spectres,
20th-or-higher devourers), with the shared machinery: more potent than animate dead, you may create
less powerful undead than your level allows, the creations are not automatically controlled (command
as they form if you can command undead), night-only casting, and the clay pots of grave dirt and
brackish water with 50-gp-per-HD black onyx gems burned to worthless shells. Curse water: the 1-pint
flask inverted to unholy water that damages good outsiders the way holy water damages undead and
evil outsiders (5 pounds of powdered silver, 25 gp). Gentle repose: the decay suspension that
extends the raise-dead clock (days under the spell don't count), works on severed parts, a copper
piece for each eye. The four symbol runes on a shared helper — the scribed potent rune visible and
legible at 60 feet, the 150-hit-point combined budget (death and fear; pain and weakness drop the
budget and simply remain active 10 minutes per caster level), closest-first skipping, the
once-per-save-while-inside rule with the leave-and-return re-save, plain-sight placement with the
cover/hiding nullification, the five default triggers with the beyond-60-feet bar and the
unchangeable post-casting conditions, offensive-use prohibitions, name/identity/alignment special
triggers with the intangibles exclusion, the password immunity, the attunement scale (1–2
negligible, up to ten an hour, up to twenty-five a day, larger proportionately; the caster
auto-attuned), the DC 19 Spellcraft identification that triggers a read-set symbol, dispel-only
removal (erase is useless, surface destruction destroys and triggers), the permanency reactivation
cycle, and the rogue trap DCs (33 death, 31 fear, 30 pain, 32 weakness). Per-symbol overrides: death
slays within its budget; fear panics for 1 round per caster level (Will negates); pain imposes a -4
penalty on attack rolls, skill checks, and ability checks lasting an hour after leaving the radius;
weakness deals 3d6 Strength damage. Symbol rows are kind=manual (See text) → duration=False with the
active window carried in the row data.

#### Necromancy slice 4: soul utilities — SCHOOL CLOSED (2026-12-05)

Eight spells, closing Necromancy at 34/34. Astral projection: the spirit freed onto the Astral Plane
with linked-circle fellow travelers (stranded wherever left if something happens to you), the
physical body in suspended animation, and the silvery cord — broken, you are killed astrally and
physically; astral form or second body slain, the cord returns and revives you; the spell ends on
desire or outside means (dispel on either body or form, cord break, body destruction — which kills
you); jacinth 1,000 gp plus 5 gp silver bars. Clone: the inert duplicate receiving the slain
original's free and willing soul (remains go permanently inert, natural-death cloning fails), the
1-cubic-inch flesh sample (not hair, nails, or scales), 2d4 months of laboratory growth,
raised-from-dead treatment including one level or two Constitution points (a 0-Constitution clone
fails), the died-lower one-level-below rule, body-and-mind-not-equipment, and the soulless rotting
flesh grown while the original lives (1,000 gp supplies, 500 gp equipment). Deathwatch: the five-way
census (dead / fragile 3-or- fewer HP / fighting off death 4-or-more / undead / neither alive nor
dead) that sees through feigned death, cone-shaped emanation. Magic jar: soul into the gem, the
full-round possession attempt blocked by protection from evil, failed-attempt automatic target
saves, 10 ft/level life-force sensing with the 4-HD difference and positive/negative discernment,
the you-keep/body-retains split, host-slain geography (beyond range, both die), dispellable at jar
or host, 100 gp gem — kind=manual → duration=False. Mark of justice: the indelible
behavior-triggered bestow-curse twin, willing-or-restrained only, not dispellable but removable by
break enchantment / limited wish / miracle / remove curse / wish (remove curse only at equal or
higher caster level), restrictions regardless of activation. Soul bind: the newly dead soul (1
round/CL window) in the black sapphire, unreturnable through clone, raise dead, reincarnation,
resurrection, true resurrection, miracle, and wish, freed only by gem destruction or dispelling
(then still dead), 1,000 gp per HD. Speak with dead: one question per two caster levels from the
imprinted knowledge (not the departed soul), brief cryptic repetitive answers, Will save when
alignments differ, week-recency failure, mostly-intact-with- a-mouth, cannot learn or remember being
questioned, undead corpses unaffected. Undeath to death: circle of death's slaying machinery pointed
at the undead (1d4 HD per level, max 20d4, fewest-first closest-first, 9+ HD immune, wasted dice,
crushed diamond 500 gp).

#### NECROMANCY SCHOOL CLOSED — 34/34 typed (2026-12-05)

Slices: 8 command/animation (0d9d163), 10 death-dealers (cf5a5bd), 8 creation-and-symbols (1f831c1),
8 soul utilities (this commit). Registry anomalies held: astral projection and magic jar are
kind=manual (See text) → duration=False with end conditions riding the row; undeath-to-death shares
circle of death's prose and operation. Conjuration deliberately keeps its known summoning trio
(drawmijs instant summons, Leomund's secret chest, trap the soul) — pinned as the exact remainder in
the closure test.

#### The Conjuration summoning trio lands — the school fully closes (2026-12-05)

The three deliberate stays from the Summoning slice are lifted: drawmijs-instant-summons,
leomunds-secret-chest, and trap-the-soul typed as adjudicate rows, with the machinery demands
(item-custody transfer, ethereal relocation, soul-imprisonment semantics) staying recorded — the
prose now rides the rows rather than waiting on engine machinery. Drawmij's instant summons: the
arcane-marked item beaconed to your hand by speaking the word set at casting and crushing the
inscribed sapphire (1,000 gp; invisible and unreadable except by read magic to anyone but you);
possessed-by-another fails but names the possessor and rough location; cross-planar only if no other
creature claimed ownership; permanent until discharged. Leomund's secret chest: ethereal storage for
up to sixty days (kind=manual → duration=False), 1 cubic foot per level, the 75% living-creatures
failure, the 5,000 gp master-crafted chest and 50 gp perfect replica (one pair only, even wish won't
allow more), retrieval at will by concentrating, the cumulative 5%-per-day loss after sixty days,
replica-lost = no recall (not even wish; an extraplanar expedition might find it), inhabitants
eat/sleep/age normally. Trap the soul: life force and material body into the gem, held indefinitely
until broken (the body reforms; freed extraplanar powers can owe a service); spell-completion
version (standard action, SR + Will, name-spoken ignores SR and adds +2 DC, successful save or SR
shatters the gem) and the insidious trigger-object version (name + trigger word inscribed at
enspelling, sympathy optional, acceptance auto-transfers with no save and no SR); 1,000 gp per Hit
Die gem, under-valued gems shatter. **The Conjuration school is fully closed** — and with it all six
spell schools: Abjuration, Conjuration, Divination, Evocation, Necromancy, Transmutation.

#### Enchantment slice 1: the Charm family opens the school (2026-12-05)

Five spells. The charm trio on charm-monster's row shape — charm person (one humanoid, 1 hour/
level), charm animal (the animal-type override, 1 hour/level), and charm monster, mass (not
restricted by type or size; combined HD not exceeding twice your level or at least one creature
regardless of HD; more potential targets than you can affect → choose one at a time until you choose
a creature with too many HD; verbal-only; one day/level) — all carrying the shared outcomes:
attitude friendly, the +5 threatened-or-attacked save bonus, orders via opposed Charisma check with
no retries, suicidal or obviously harmful orders never obeyed, threat by the caster or allies breaks
the spell, commands require a shared language. Enthrall: the captivation performance (op
captivation, kind=manual → duration=False) — 1 full round of uninterrupted speaking or singing,
undivided attention ignoring surroundings at friendly, +4 save for unfriendly race or religion, 4+
HD or Wisdom 16+ stay aware and indifferent with a new save on witnessing opposed actions, lasts
while you speak or sing to a 1-hour maximum, the 1d3-round daze after, late entrants save too, the
speech ends (delay still applies) on lost concentration or non-speaking action, the collective
heckling Charisma check (highest-Cha bonus, assisted) that ends the spell once per use, and the
overtly-hostile-act ending that turns previously enthralled members immediately unfriendly (4+ HD or
Wis 16+ hostile). Symbol of persuasion: built by deep-copying the baked symbol-of-weakness shared
prose and overriding — the charm override (all creatures within the radius become charmed as charm
monster for 1 hour per caster level), no hit-point limit (simply remains active 10 minutes per
caster level), rogue DC 31, Will negates, the 5,000-gp material.

#### Enchantment slice 2: the Compulsion opener (2026-12-05)

Ten spells. Animal messenger: the compelled Tiny courier (not one tamed or trained by someone else —
familiars and animal companions included), food-lured, mentally impressed with a place well known to
you or an obvious landmark (directions must be simple — the animal depends on your knowledge and
can't find a destination on its own), carries a small item or note, waits at the spot until the
duration expires, lets others remove what it carries, and the recipient gains no special ability to
communicate with it. The calming pair: calm animals (2d4 + caster level HD pool of ordinary animals
— Int 1 or 2 — all of the same kind within 30 feet; dire or attack/guard-trained animals save,
others don't; they stay put without attacking or fleeing, not helpless, defending normally; any
threat breaks the spell on the threatened) and calm emotions (no control, no violence or destruction
though defense is allowed; any aggressive act or damage against a calmed creature breaks it on all
of them; automatically suppresses — not dispels — the bless/good hope/rage morale bonuses, negates
bardic inspire courage and barbarian rage, suppresses fear, removes confused; suppressed effects
resume when the spell ends if their own duration hasn't expired). The verbal-command pair: command's
five words (approach, drop, fall, flee, halt — each with its round-long behavior; automatic failure
if the subject can't comply on its next turn) and command, greater (one creature per level,
activities beyond one round, a fresh Will save at the start of each commanded creature's action
after the first, all must receive the same command). Deep slumber on sleep's row shape with the
10-HD pool (fewest- first, closest-first, wasted remainder, constructs/undead excluded, unconscious
refused, wake on damage or by standard action). Dominate animal: the mental link, silent commands
while in range, no sensory input but you know what it experiences, your intelligence lets it act
beyond its comprehension, exclusive concentration only for what it normally couldn't do, and
instruction changes costing a move action as spell redirection; suicidal or self-destructive orders
(including attacking a creature two or more size categories larger) simply ignored. Hold animal on
hold-person's shape (each-round full-round escape save, winged falls, swimmers drown, iron piece
focus). Lullaby: –5 Listen/Spot, –2 Will vs sleep, concentration plus up to 1 round/level. Zone of
truth: no deliberate lies in the 20-foot emanation, save on cast or first entry, awareness permits
evasion within the boundaries of the truth, leaving frees the tongue.

#### Enchantment slice 3: the mind-majors (2026-12-05)

Eight spells. The suggestion pair on one shared shape (op suggestion-compulsion, kind=manual →
duration=False): a course of activity limited to a sentence or two, worded to sound reasonable (an
obviously harmful act auto-negates), running the whole 1 hour/level or ending early when the subject
finishes, conditional triggers unperformed if unmet before expiry, very reasonable wording saving at
–1 or –2, snake's tongue and honeycomb or sweet oil; mass adds one creature/ level, the same
suggestion to all. Dominate person (op mental-domination, the dominate-animal shape fully expanded):
telepathic control of any humanoid, common language vs basic-commands- only, Sense Motive DC 15
(not 25) betrays the enchantment, command changes as spell redirection (move action),
full-concentration standard action for interpreted sensory input (never see through the subject's
eyes), forced-against-nature re-saves at +2, self-destructive orders not carried out, unlimited
range same-plane, no seeing required, the daily 1-round-concentration upkeep or a new save throws it
off, and protection from evil blocking exercise of control without preventing establishment or
dispelling. Demand (op sending-suggestion, kind=manual → duration=False, Will partial): a
familiar-creature sending of twenty-five words or less including the suggestion (understood at Int
1, reply immediate), the 5% cross-planar arrival failure, the successful Will save negating the
suggestion but not the contact, impossible-or-meaningless messages understood but the suggestion
ineffective, copper wire plus a piece of the subject. Geas/quest (op quest-geas, kind=manual →
duration=False dismissible): any HD, no save, 3d6 damage each day the geas is not attempted plus a
daily Fort or sickened (both ending 24 hours after resumption attempts), remove curse only at CL +2,
break enchantment useless, limited wish/miracle/wind end it; bards call it geas, clerics quest.
Feeblemind (op feeblemind): Int and Cha to 1, no Int/Cha skills or spells or language or coherent
communication, but it knows its friends; heal/limited wish/miracle/wish cancel; –4 save for arcane
casters; instantaneous. Insanity: continuous confusion riding the typed confusion condition
(behaviorRidesCondition), remove curse useless, greater restoration/heal/ limited wish/miracle/wish
restore. Mind fog (op mind-fog, kind=manual → duration=False): –10 competence on Wis checks and Will
saves while in the thin stationary 30-minute fog (moderate wind disperses in 4 rounds, strong in 1),
successful savers immune to further saves, the penalty lingering 2d6 rounds after leaving.

#### Enchantment slice 4: the Compulsion closer — SCHOOL CLOSED (2026-12-05)

Eight spells, closing Enchantment at 31/31. Antipathy and sympathy on mirrored projection ops — the
repel/attract pair demanding a specifically named creature kind (subtypes insufficient) or a named
alignment; antipathy's compulsion abandons, shuns, and never willingly returns, with the successful
save staying put at a distracting –4 Dexterity discomfort; sympathy's overpowering stay-or-touch
urge, the successful save releasing with a re-save 1d6x10 minutes later (failure compels the
return); each counters and dispels the other; alum-in-vinegar vs crushed pearls and honey. Binding:
the six-version imprisonment array — chaining (antipathy-generating restraints, one year/CL),
slumber (comatose, no eat/drink/age, DC –1), bound slumber (chaining+slumber, one month/CL, DC –2),
hedged prison (unwanderable confinement, permanent, DC –3), metamorphosis (gaseous-form-in-a-jar,
permanent, DC –4), minimus containment (1-inch gem prisoner, permanent, DC –4) — with the initial
save only at HD ≥ half caster level, as many as six assistants (suggestion +1 CL each; dominate trio
+⅓ assistant level; assistant saves/SR irrelevant), release triggers with the intangibles exclusion
and the +2 DC cost, the prolongation re-save that breaks all bindings on success, dispel immunity
(antimagic field and Mage's disjunction affect it normally; bound extraplanar creatures can't be
sent home), 500 gp props plus 500 gp/ HD opals plus the vellum or statuette, kind=manual →
duration=False (D). Modify memory: the five-minute rewrite in four modes (eliminate — never against
charm/geas/quest/suggestion, perfect recall, change details, implant), the 5-minute visualization
lost on disturbed concentration or range exit, illogical memories dismissed as bad dreams or
wine-muddied recollections; permanent. Song of discord: the 50%-per-round nearest-target attack
engine (roll at the start of each creature's turn, non-attackers act freely, forced attackers use
everything including their deadliest spells, unconscious spared). Symbol trio on the deep-copied
shared prose: insanity (permanently insane as the insanity spell, no HP limit, DC 33), sleep (10 HD
or less into 3d6x10-minute catatonic slumber unawakenable by nonmagical means, no HP limit, DC 30),
and stunning (stunned 1d6 rounds — the one rune that keeps the 150-hit-point budget, DC 32; the TXT
carries no no-limit sentence for it, and that absence is recorded here rather than corrected).

#### ENCHANTMENT SCHOOL CLOSED — 31/31 typed (2026-12-05)

Slices: 5 Charm-family (c9762ab), 10 Compulsion opener (cec28c3), 8 mind-majors (ede8547), 8
Compulsion closer (this commit). Six of the seven spell schools are now sealed; the spellbook
frontier is Illusion (42 across Glamer/Figment/Shadow/Phantasm) plus Universal (5).

#### Illusion slice 1: the Figment family (2026-12-05)

Eleven spells. The image family on one shared figment base (op figment — the visual illusion of an
object, creature, or force as visualized by you; no sound, smell, texture, or temperature; movement
within the effect's size; bit-of-fleece focus; Will disbelief if interacted with; SR no) with
per-spell sensory deltas: silent image (registry kind=concentration → explicit duration), minor
image (+minor sounds, no understandable speech; concentration + 2 rounds), major image (+sound,
smell, thermal; disappears when struck unless you make it react; concentration + 3 rounds),
programmed image (activates on a set condition — audible, tactile, olfactory, or visual triggers
only, never sense-invisible qualities like alignment, see magic mouth; intelligible speech; jade
dust 25 gp; permanent until triggered, then 1 round/level), persistent image (follows your script
without concentration; intelligible speech optional; fleece + grains of sand), permanent image (all
four elements, permanent, static while you're not concentrating; powdered jade 100 gp). Ghost sound
(op sound-figment): volume rising, receding, approaching, or fixed; type fixed at casting; four
humans' worth of noise per caster level (max twenty) with the rat/lion/dire-tiger volume examples;
enhances silent image; permanency. Ventriloquism (op voice-throw): your voice (or any vocal sound)
from someplace else in any language you know; successful savers recognize the illusion but still
hear it. Illusory wall (op false-surface): the absolutely-real-looking wall/floor/ceiling anything
can pass through; non-sight detection works normally on hidden pits, traps, and doors; touch or
probing search reveals without dispelling; permanent. Mirror image (op decoy-duplicates): 1d4 +1 per
three caster levels (max eight) in a 5-foot cluster, mimicking your actions; random target
selection, any successful hit destroys an image (image AC 10 + size + Dex), area spells faked
convincingly, merge/split confounds, and the invisible-you-or-shut-eyes no-effect rule; the TXT
omits save and SR (recorded as the standing review note). Mislead (op invisibility-plus-double,
kind=manual → duration=False): improved invisibility (glamer) plus a major-image double that talks
and gestures, can't attack or cast (can pretend), continues its activity after concentration ends
plus 3 rounds, while the invisibility runs 1 round/level regardless; somatic-only.

#### Illusion slice 2: the Glamer opener — the invisibility family (2026-12-05)

Eight spells. The invisibility family on invisibility's shared base (op invisibility-glamer —
vanishing from sight even from darkvision, gear too; dropped items visible, picked-up items
invisible when tucked away; light never invisible though its source can be; anything extending more
than 10 feet visible; detectable by puddles and the like; the attack-ends rule with its full
definition — any spell targeting or area-including a foe as the invisible character perceives them,
unattended-object actions and indirect harm excluded, the bless exception, the
open-doors-and-release-the-dogs examples; permanency on objects only; the eyelash-in-gum-arabic
component) with three deltas: invisibility sphere (all creatures within 10 feet, mobile center,
mutual visibility, out-is-visible in-is-not, others' attacks negate only for themselves, recipient's
attack ends the sphere), greater invisibility (doesn't end on attack, 1 round/ level), and mass
invisibility (one creature per level within 180 feet). Disguise self: ±1 foot of height, no
body-type change, no borrowed abilities or mannerisms, tactile and audible properties unaltered, +10
Disguise, Will save on interaction; the TXT omits save and SR (review note). Misdirection (op
aura-redirect): the aura-detection swap (detect evil, detect magic, discern lies) with no save for
either subject, the detection caster's Will save for the truth, and the augury/detect-thoughts
exclusion. Nystul's magic aura (op aura-falsification): the three registrations (nonmagical,
specified kind, subject of a specified spell), the identify examination's Will save, artifact auras
defeating it, the masterwork note, silk focus. Silence (op silence-zone): complete silence — no
conversation, no verbal components, no sound in or out; point-in-space stationary or
creature/object-mobile; unwilling creatures save and use SR; possessed and sound-emitting items get
saves and SR while unattended objects and points don't; defense against sonic and language-based
attacks.

#### Illusion slice 3: the Glamer closer — Glamer family complete (2026-12-05)

Nine spells, closing Glamer at 17/17. False vision (op scry-falsifier): scrying into the area
receives a major-image false image defined at casting, concentration-flexible, static otherwise,
ground jade 250 gp. The terrain-glamer pair: hallucinatory terrain (natural terrain
looks/sounds/smells like other natural terrain; structures, equipment, and creatures not hidden;
stone-twig-plant; 2 hours/level (D)) and mirage arcana deep-copied on that base with the delta — any
area appears as something else with all four sensory elements, structures altered or added,
creatures never disguised/concealed/added, concentration + 1 hour/level (D). Leomund's trap (op
false-trap): the lock/hinge/hasp/cork/cap/ratchet illusion that reads 100% real to any trap
detection, springs into nothing, frightens thieves, fails within 50 feet of another active Leomund's
trap, iron pyrite + 50 gp dust; permanent (D). Magic mouth (op triggered-mouth): the 25-word message
on a specified event, delivered over 10 minutes, unable to utter verbal components or command words
or activate magic but moving with the words; the full trigger grammar — visual and audible only,
reacting to appearances (disguises and illusions fool them; normal darkness doesn't defeat a visual
trigger but magical darkness or invisibility does; silent movement or magical silence defeats
audible), 15-ft-per-level trigger range, and the no-alignment/level/HD/class rule except by garb;
Will negates (object), SR (object); honeycomb and 10 gp jade dust. Screen (op scry-screen): the
dictated general-terms illusion over scrying (auto-detect of the stated image, no save) and direct
observation (save only on cause to disbelieve; entering doesn't cancel), 24 hours. Seeming and veil
on the group-appearance-glamer shape: seeming deep-copies the disguise-self base (other people
changed, one per two levels, 12 hours (D), unwilling targets negate via Will or SR), veil builds its
own (anything you wish; look, feel, and smell like the creature; Disguise check to duplicate a
specific individual at +10; interactors' Will disbelief where SR doesn't help; concentration + 1
hour/level (D)). Zone of silence (op sound-manipulation-zone): the private 5-foot-radius
conversation that keeps voices, language-dependent effects, and sonic effects from crossing outward,
moving with you, entrants subject, lip-reading still works; save/SR omitted in the TXT (review
note). **Glamer is closed; Illusion stands at 28/42 with Shadow (8) and Phantasm (5) remaining.**

#### Illusion slice 4: Shadow + Phantasm — Illusion school complete (2026-12-05)

Thirteen spells. The shadow family (op shadow-illusion, five rows on two deep-copied bases with
per-spell deltas): shadow conjuration mimics sorcerer/wizard conjuration (summoning) or (creation)
of 3rd or lower at one-fifth strength — believers affected at full strength, disbelievers 20%
damage, simulated saves still allowed but DC set at this spell's level, SR applies even when the
simulated spell doesn't, objects auto-succeed, shadow creatures one-fifth HP/AC-bonuses with
recognizer-limited abilities; greater (6th, 60% to nonbelievers) and shades (8th, 80%) deepen the
fraction; shadow evocation mirrors the shape for evocation ≤4th with nondamaging effects null
against disbelievers, greater ≤7th at 60% recognized. All five carry kind=manual "See text"
durations → duration=False adjudicate-only rows. Shadow walk (op shadow-travel): 50 mph through the
Plane of Shadow, arrival shunted 1d10x100 ft (x10 into solid, then nearest empty space + fatigue no
save), 1d4-hour transit to other bordering planes, unwilling companions Will negates,
scouting/spying useless. Project image (op projected-image): the intangible double you see/hear
through (body blinded+deafened while doing so), redirects touch-or-greater spells, line-of-effect
broken by dimension door/teleport/plane shift ends it, doll focus 5 gp. Simulacrum (op
partial-duplicate): ice-and-snow copy at half levels/HD, capped at 2xCL, Spot-vs-Disguise or DC 20
Sense Motive detection, absolute command, melts to nothing at 0 HP, 24h+100 gp/HP repair, 100 XP/HD
(min 1,000). Phantasmal killer (op phantasmal-killer): Will disbelief then Fortitude partial — death
on failure, 3d6 on success — with the helm-of-telepathy turn-upon-you clause; weird extends it to
any number of creatures ≤30 ft apart, adding stun 1 round + 1d4 Str damage on a successful Fort
save. Dream (op dream-message): one-way, trance-defenseless messenger, non-dreamers (elves, not
half-elves) immune; manual duration → duration=False. Nightmare (op nightmare-vision): 1d10 damage,
fatigue, no arcane spells 24h, the full save-modifier tables (knowledge +10/+5/0/–5, connection
–2/–4/–10), dispel-evil backblast (stun 10 min/CL). Illusory script (op illusory-writing):
designated-readers-only script whose unauthorized readers save or take a 30-minute suggestion;
dispel removes script and message; true seeing plus read magic/comprehend languages reads the hidden
text; lead-based ink ≥50 gp. **Illusion is closed: 42/42 across Figment (11), Glamer (17), Shadow
(8), Phantasm (5), plus mislead's cross-listing — only Universal remained.**

#### Illusion slice 5 / finale: Universal — SPELLBOOK COMPLETE (2026-12-05)

Five spells close the book. Arcane mark (op personal-rune): ≤6 characters, visible or invisible,
etched without harm; detect magic glows an invisible mark (visible but not necessarily
understandable), see invisibility/true seeing/gem of seeing/robe of eyes reveal it, read magic
reveals words, cannot be dispelled (caster or erase removes), fades in ~a month on living beings,
and is the prerequisite inscribed before Drawmij's instant summons; permanent. Limited wish (op
reality-wish): the duplication ladder (S/W ≤6th and other ≤5th non-prohibited, S/W ≤5th and other
≤4th even prohibited), undo of geas/quest and insanity, in-line power effects (auto-hit, –7 next
save), duplicated saves at 7th-level DC, XP max(300, dup cost), material components >1,000 gp must
be provided; kind=manual → duration=False. Permanency (op permanency): the three tables transcribed
in full — 7 personal spells (arcane sight 11th/1,500 XP ... tongues 11th/1,500 XP, not castable on
others, dispellable only by a higher-level caster), 6 creature/object spells (enlarge person through
Rary's telepathic bond 13th/2,500 XP with the two-creatures-only footnote), and 26 object/area-only
spells (alarm 9th/500 XP through web 10th/1,000 XP); non-personal applications dispel as normal.
Prestidigitation (op minor-tricks): 1 hour, lifts 1 lb slowly, colors/cleans/soils a 1-ft cube per
round, chills/warms/flavors 1 lb nonliving, never damage or concentration breaks, crude fragile
creations unusable as tools/weapons/components, no spell duplication, real changes persist 1 hour.
Wish (op reality-wish): the full effect list — S/W ≤8th and other ≤6th non-prohibited, S/W ≤7th and
other ≤5th even prohibited, undo harmful effects, 25,000 gp nonmagical item, magic item
creation/improvement, +1 inherent ability bonus (two-to-five successive wishes for +2...+5,
instantaneous/undispellable, max +5, non-stacking), affliction removal (one creature/CL, same
affliction, never restores XP/level/Con loss), resurrection (two wishes for a destroyed body, level
loss stands), planar transport (one creature/CL, unwilling Will negates + SR), and
misfortune-undoing (reroll any roll from the last round, may be as bad or worse, unwilling Will
negates + SR); over-reaching is dangerous (perverted or partial fulfillment); duplicated saves at
9th-level DC; XP minimum 5,000, max(5,000, dup cost), double crafting cost +5,000 on items;
components >10,000 gp provided. **SPELLBOOK COMPLETE: 611 spell effects typed, every registry spell
covered, all nine schools shut.**

Standing audit notes: shadow-family "See text" rows and the two wish rows are adjudicate-only
(duration=False) by registry kind=manual; permanency tables are pinned spell-by-spell in
tools/test_universal_spellbook_complete.py.

#### Item slice: ring powers — 12 rings typed (2026-12-05)

POTIONS RINGS AND RODS.txt's ring activation paragraph is the family baseline: "a command word (a
standard action that does not provoke attacks of opportunity) or it works continually." That splits
the typing recipe. Twelve of the 35 reference-only rings are now typed (`magic:rings:*`, resolution
supported-workflow, ring slots, prose guards verbatim):

- **At-will command rings** (on command, no daily cap) ride the timed-power transaction via a new
  `atWill` profile mode — the per-activation cap is the compared spell's duration cap at the ring's
  own CL, per-day usage still recorded for audit: animal friendship (charm animal, 3 h @ CL 3),
  blinking (7 rounds @ CL 7), invisibility (3 min @ CL 3), telekinesis (9 rounds @ CL 9), and
  chameleon power's disguise self (30 min @ CL 3).
- **Chameleon power** also carries the +10 Hide competence grant (free-action gain recorded in
  `timedPowerNote`; the sheet applies it while worn with the toggle caller-adjudicated).
- **Continual spell equivalence**: water walking rides an adaptation payload grant
  (`waterSurfaceTravel`, comparable to water walk); freedom of movement rides a `movement-freedom`
  payload grant matching the typed spell's operation.
- **Energy resistance (minor/major/greater)**: payload grants at 10/20/30 points,
  `energyTypeChosenByCreator` recorded (randomly determined when found); the sheet has no
  energy-resistance grant consumer, so the shapes feed the damage adjudicator.
- **Mind shielding**: three `immunity` grants with effect tags `thought-detection`, `lie-detection`,
  `alignment-detection` — mirroring the typed divination operations where they exist; the
  effect_state spell-blocking path activates once divination effects carry the tags.
- **Spell turning**: 3/day on command, `spellLevelOverride=9` (the ring's fixed nine levels where
  the compared spell rolls 1d4+6), duration cap 130 minutes (10 min/level @ CL 13); the override
  rides the effect and receipt so the adjudicator applies the item's number.

Engine notes: `use_wondrous_timed_power` grew the `atWill` branch (skips budget and per-day checks,
keeps the per-activation cap) and the conditional `spellLevelOverride` passthrough; both are pinned
in `tools/test_ring_powers.py` (11 tests, first run clean). The 23 remaining reference-only rings
and their family needs (recorded in ITEM-SYSTEM-AUDIT §5): reactive triggers (feather falling),
toggle state machines (force shield), charge-attack profiles (ram, shooting stars), stored-spell
instances (spell storing x3, counterspells, three wishes), summon state machines plus the pending
week-window decision (djinni calling, elemental command x4), spell-slot doubling (wizardry I–IV),
linked pairs (friend shield), and the missing-vocabulary stays (evasion — companion-side only,
regeneration rate, sustenance, x-ray sense + exhaustion cost). UNTYPED-ENTRIES.md regenerated: 242
reference-only entries, rings section 23.

#### Item slice: rod powers — 7 rods typed (2026-12-05)

Rods activate under a new transcribed family policy in
`activationTimingByMethodId.command-word.familyPoliciesById['rod']` — "Activation: Details relating
to rod use vary from item to item. See the individual descriptions for specifics" (POTIONS RINGS AND
RODS.txt line 290) — so like wondrous items, each rod activation's action and provocation are
caller-confirmed prose facts, never defaults; the command-word engine's combined confirm blocker and
proximity rules now cover rods. Seven of the 18 reference-only rods type
(`resolution supported-workflow`, `family='rod'`):

- **Possessed grants**: splendor (+4 Charisma enhancement for as long as the rod is held or carried)
  and alertness (+1 insight initiative bonus).
- **commandWordPowers payloads** (activation transaction + caller-side world resolution, the
  blastProfile/hurl_bead precedent): alertness's eight held detection powers (standard each), its
  planted prayer-alertness (1/day, 120-ft hostile-intent sensing, 20-ft prayer, 10 minutes) and
  planted animate objects (1/day, ≤11 Small objects, 11 rounds); enemy detection's 3/day sweep (60
  ft, direction-only, invisible/ethereal/hidden/disguised, full-round pinpoint, 10-minute window);
  metal and mineral detection's unlimited full-round sweeps (largest mass first, quantity known);
  the immovable rod's move-action anchor toggle (defies gravity, 8,000 lb, DC 30 Strength to shove
  10 feet); and thunder-and-lightning's four daily powers — thunder strike (free, +3 mace, Fort DC
  16 stun, 1-round window), lightning spark (free, +2d6 electricity with the touch-attack rule),
  thunderclap (standard, as shout, Fort DC 16 partial, 2d6 sonic, deafened 2d6 rounds), lightning
  stroke (standard, 9d6 electricity, Reflex DC 16 half, 200 ft, 5-ft line).
- **Wonder**: the activation is a standard action and the full 22-row effect table transcribes
  verbatim into the payload (caller rolls and adjudicates — the sheet has no random-effect
  vocabulary).
- **Week-window stays recorded in place**: splendor's once-per-week palatial tent and the
  thunder-and-lightning once-per-week combo remain unwired pending the week-window decision
  (pending-rules.md), alongside splendor's daily garb (creation transaction) and the weapon-form
  relations.

The other eleven rods stay reference-only with recorded family needs: spell-level bank (absorption),
item drain (cancellation), weapon-form machines (flailing, lordly might, viper, withering —
transform/toggle + on-hit riders), charge pool (flame extinguishing — charges ≠ daily uses),
item-dispel ray (negation), summon state machine (python), mass-charm consumable budget (rulership),
and the demiplane (security). UNTYPED-ENTRIES.md regenerated: 235 reference-only entries, rods
section 11.

#### Item slice: wondrous powers II — 11 items typed, 4 stays recorded (2026-12-05)

Second slice over the wondrous adjudication tail. Eleven items type (resolution supported-workflow):

- **timedPower transaction**: boots of levitation (on command, at-will levitate with the spell's
  duration cap at CL 3rd — 3 minutes per activation) and slippers of spider climbing (a pooled
  10-minute daily budget, split as the wearer chooses; the spider-climb climb-movement effect —
  20-ft climb speed, hands free — rides the sheet input through active_wondrous_effects; severely
  slippery surfaces defeat recorded).
- **command-word payloads** (activation transaction + caller-side resolution): cape of the
  mountebank (dimension door 1/day, smoke cloud), boots of teleportation and helm of teleportation
  (teleport 3/day each), amulet of the planes (plane shift, no use cap, DC 15 Intelligence
  activation check with the 01–60/61–100 random-location/random-plane failure table verbatim),
  lantern of revealing (a lit toggle that reveals invisibility as invisibility purge within 25
  feet), stone of alarm (affixes to an object; the screech trigger — one hour, quarter-mile — rides
  the typed alarm operation), wind fan (gust of wind 1/day with no risk; the transcribed
  20%-per-extra-use cumulative tear risk is a recorded riskProfile for caller adjudication).
- **immunity grants** (throat slot, worn): periapt of health (disease, including supernatural) and
  periapt of proof against poison (poison, with the transcribed note that poisons active when donned
  still run their course). The effect tags mirror the typed condition families, so the block
  activates through effect_state once divination/condition paths carry the tags.
- **Recorded stays** (stayReason + source line): hat of disguise (no transcribed activation cadence
  or duration cap), wings of flying (speed and maneuverability stated, no duration cap or use
  limit), horseshoes of speed and horseshoes of a zephyr (mount footwear with no hooves slot; the
  +30-ft enhancement and no-touch flight need a mount-equipment relation).

UNTYPED-ENTRIES.md regenerated: 224 reference-only entries, wondrous section 160.

#### Campaign ruling: rolling week windows — resolved (2026-12-05)

The table resolved the deferred week-window question: "twice per week"-style limits run on a
**rolling seven-day window** — each use records its campaign-clock position, and a use is available
again once seven consecutive days (604,800 game seconds) have passed since it. No canonical week
boundary is asserted; the source never defines one. Recorded as a Resolved decision in
pending-rules.md (the row leaves the deferred table).

Implementation: `speak_command_word`/`command_word_plan` gained a `weekly_limit` — the activation
records `weekUses` timestamps on the instance, the plan prunes fully elapsed records, a still-live
budget produces the `no-weekly-uses-remaining` blocker, and a recorded timestamp ahead of the clock
refuses (the campaign clock cannot move backwards through a week-window use). The receipt carries
the post-use `weekUsesRemaining`.

Unblocked immediately: the rod of splendor's once-per-week **palatial tent** (silk pavilion 60 feet
across, furnishings and food for up to one hundred persons, lasts one day, vanishes with everything
taken out) and the rod of thunder and lightning's once-per-week **combined power** (thunderclap
within 10 feet of the bolt + 9d6 lightning stroke counting 1s and 2s as 3s, 2d6 sonic, a single DC
16 Reflex save for both) — both wired as weekly command-word payloads with verbatim prose guards.
The `unwiredAbilityText` stays on both rods now name only the weapon-form relation and the garb
creation transaction. Items whose blockers were only partly the window (figurines, stone horse, bag
of tricks, djinni calling, elemental command rings, shooting stars) still wait on their remaining
family machinery — the summon state machine and activation conditions.

## Summon machines typed: figurines, stone horses, bags of tricks (2026-12-05)

Thirteen summon items moved to `supported-workflow` with the transform machine
(`tools/item_summons.py`) behind them: nine figurines of wondrous power (bronze griffon, ebony fly,
golden lions, ivory goats, obsidian steed, onyx dog, serpentine owl, silver raven), the two stone
horses (courser, destrier), and the three bags of tricks. Profiles carry the verbatim mechanics —
rolling weekly windows on the resolved ruling, per-use duration caps, pooled budgets (silver raven
24 h/wk, traveling goat 24 h/wk with its one-day statuette cooldown), the lions' full-week death
lock, the owl's three-giant-form destruction, the bag's ten-draw weekly budget with its d% tables
validated against `companions.creaturesById`. Creatures resolve as world state from the registry at
animate time; receipts name the creature id and the caller builds it (the ebony fly carries a
`statsFrom` pointer to hippogriff statistics and the goat of travail to nightmare statistics —
neither creature is in the registry). Caller-side duties stay open where prose names them: the
obsidian steed's 10%-per-use lower-planes transport for good riders, the goat of terror's fear aura,
the stone horses' stone-to-flesh repair and gem feeding, the bag drawer rolling d% on its table.

**Stays kept (2).** Both since resolved: the marble elephant and the goat of travail's monthly
window typed on 2026-12-06 when the month convention resolved (fixed 30-day months, see the dated
entry below) — the summon family's stays are now zero. (At the 2026-12-05 slice both had stayed: the
elephant reference-only on its "four times per month" window, the travail typed but refused at
animate time, pending a pending-rules month ruling.)

## Container family typed: bags of holding, haversack, portable hole, quiver (2026-12-05)

Seven containers moved to `supported-workflow` behind the container machine
(`tools/item_containers.py`): the four bags of holding (stated weight/volume limits per type, fixed
carried weight), the handy haversack (three compartments with per-compartment limits), the portable
hole (6-ft-diameter, 10-ft-deep space; cloth stamps weight 0 — its own weight is unstated and "the
cloth does not accumulate weight even if its hole is filled"), and the efficient quiver
(per-compartment count limits by shape). The machine types placement (weight limits enforced against
descendant content weight, scoped per compartment; count limits for the quiver's compartments) and
retrieval — the bag of holding's retrieval goes full-round once contents exceed "an ordinary
backpack," resolved against the ordinary backpack's stated 60 lb content limit in custodyRules
rather than an invented number; the haversack is a move action that never provokes (its sought item
is "always on top"); the quiver and hole record only comparables (no action stated in prose —
receipts carry None for the caller). The bag's inside-out spill moves all contents out unharmed and
gates reuse until the bag is put right.

**The bag/hole rupture pair types as canon outcomes.** Hole placed within a bag of holding opens a
gate to the Astral Plane: both containers and their contents are destroyed permanently and creatures
within a 10-foot radius are drawn there (flagged on the receipt for caller adjudication). Bag placed
within the hole tears a rift: both are sucked into the void and forever lost, with no radius effect.
Overload rupture cannot happen through the engine — placements over the stated limit refuse before
they land — so piercing/overload stays caller-adjudicated, alongside the volume limits (no ledger
item carries volume data) and living-creature air (creatures are not ledger items): the bag's
10-minute suffocation clock and the hole's 10 minutes of air for one Medium or two Small creatures
ride the profiles as facts.

## Consumables typed: elixirs, tokens, gem, bead, candles, incense, glue, coatings (2026-12-05)

Seventeen consumables moved to `supported-workflow`. The dose machine gained rolled durations (the
elixir of love's 1d3 hours — the caller rolls and confirms the amount) and its receipt now surfaces
the dose's compulsion facts (fire breath's three 4d6 blasts at 25 feet with DC 13 Reflex half;
love's charm-person equivalence with the Medium-or- smaller-humanoid drinker limit and Will DC 14;
truth's 10-minute compulsion with per- question DC 13 secondary saves and one question per round).
`use_consumable` fires the six feather tokens ("each token is usable once"), the elemental gem (its
stated standard action is spent directly; the attunement — air/earth/fire/water by coloration — is
confirmed at the crush, with the summon-nature's-ally-V equivalence and breaker control recorded),
and the bead of force (60-foot throw, 5d6 force, resilient-sphere payload). The candle machine
tracks the invocation candle's 4-hour burn pool across sessions (blowing it out pauses the burn; the
gate consumes the taper immediately and requires a still-burning candle) with its alignment aura and
clerical-boost facts, and the truth candle's snuff-early rule (effect canceled, candle ruined). The
incense machine owns the 8-hour meditation window and the 24-hour maximize-at-normal-level effect.
Sovereign glue pours by the ounce recorded at the find (1d8–1); silversheen's stated standard action
coats one weapon or 20 ammunition units; the pigments pot consumes on one 10-minute, DC 15 Craft
(painting) creation.

**Stays (7) on the salve-of-slipperiness ruling.** The five dusts (appearance, disappearance,
dryness, illusion, tracelessness), universal solvent, and stone salve all state their
per-application mechanics but no per-item dose count — a flask or packet's handfuls/ounces are
unstated in prose, so the count is not invented and the items stay `reference-only` with recorded
reasons.

## Wondrous uniques typed; the remaining tail carries grouped needs (2026-12-05)

Fifteen uniques moved to `supported-workflow` on existing machines, no engine changes: three carpets
of flying and the broom of flying (command-word activations — the carpet's voice-range "whether the
speaker is on the rug or not" and the broom's 300-yard recall; capacity/speed tables verbatim; the
broom's pooled 9-hour flight day is caller-tracked; the transcribed capacity table lists three
sizes, so the 6-ft-by-9-ft carpet stays with a recorded reason), the decanter of endless water
(stream/fountain/geyser command words with the geyser's DC 12 Strength back-pressure and 1d4
single-target damage), the rope of climbing (animate at 10 feet per round, knot/unknot toggle with
its Climb-DC trade, hold-one-end requirement), the instant fortress, the folding boat (three forms),
the scabbard of keen edges (three per day on command, riding the typed keen edge), both cloaks of
displacement (the minor's continual 20% miss chance as a defensive-concealment grant; the major's
15-rounds-per-day displacement as a pooled timed power), the amulet of proof against detection and
location (a fixed-DC-19 divination-defense grant, the nondetection equivalence), the brooch of
shielding (a new absorption machine — the pool drains by absorbed magic-missile damage and the
brooch melts at 101 points), the efreeti bottle (a once-per-day opening against the recorded d%
outcomes), and the bottle of air (stated standard-action breaths).

**The remaining wondrous tail (≈85 singletons) stays by grouped audit need**, each recorded here and
visible in UNTYPED-ENTRIES.md with its canon text:

- **Creature-world machines** — the four elemental-command vessels (bowl, brazier, censer, stone:
  summoning words, fill preconditions, one-at-a-time commandment) and the horn of Valhalla need the
  summon machine extended to caller-rolled durations and non-registry creatures; the robe of bones
  (skeleton/zombie pockets) likewise.
- **World-effect payload machines** — the three mirrors (life trapping, opposition, mental prowess),
  iron flask, iron bands of binding, well of many worlds, ring gates, cubic gate, apparatus of the
  crab (ten-lever vehicle), chaos diamond, dimensional shackles, rope of entanglement, gloves of
  arrow snaring, gauntlet of rust: transport, capture, and polymorph effects the ledger cannot hold.
- **Performance and gaze saves** — the harp of charming, drums of panic, four pipes, four horns, and
  the three eyes families state performance actions, save DCs, and frequency limits whose effects
  (suggestion, fear, blindness) resolve caller-side; they await a performance-activation transaction
  (the command-word machine covers frequency but not the play-and-maintain action chain).
- **Charge-inventory combat items** — helm of brilliance, gem of brightness, gem of seeing, deck of
  illusions, robe of stars: per-gem or per-card charges whose effects are combat payloads; they
  await the charge-machine vocabulary the necklace of fireballs beads use.
- **Conditional wearables** — belt monk's (monk-level conditional), belt of dwarvenkind (race
  conditional), bracers of archery lesser/greater (proficiency-gated competence), robe of the
  archmagi (alignment coloration and arcane-caster condition), cloak of arachnida (web-immunity
  vocabulary), vestment druid's (wild-shape budget extension), phylacteries, hand of glory
  (ring-slot machine), hand of the mage (level-scaled duration cap), periapt of wound closure
  (stabilize trigger), scarab golembane (DR bypass vs creature types), helm of telepathy/underwater
  action, medallion of thoughts, darkskull, blessed book, sustaining spoon, unguent of timelessness,
  eversmoking bottle, cube of force, cube of frost resistance (hazard-collapse field), mask of the
  skull, mattock/maul of the titans (battle forms), helm of brilliance, orb of storms, chime of
  interruption, cloak of etherealness, bracelet of friends, winged/horseshoe stays recorded earlier.

The four previously-noted families (crystal balls, golem manuals, ioun stones, prayer beads) now
carry their audit reasons as item stay reasons as well.

## Form/template machinery: the layered override model implemented (2026-12-05)

The milestone candidate (a) from the queue's sharpened list is delivered for its recorded
priorities. `tools/creature_templates.py` implements the proposed override model from
template-design.md as an active runtime: base creature → persistent template overrides → active form
overrides → temporary effects, **derived at read time and never written onto a build** — so a
removal or cure returns everything by construction and rebuilding the sheet can never re-charge a
cost (the acquisition event stores the caller-confirmed cost once; re-acquiring refuses until
removal, and removal records its own consequence, which the catalogue notes is not always a simple
undo). The normalized catalogue lives at `companions.templateCatalogue` in dnd-core.json; the engine
reads its embedded records and fails closed on every gate it states.

**Lycanthropy** (the recorded priority): `lycanthrope-common` acquires on a Humanoid or Giant base
creature with an Animal base animal within one size category (the gate reads the shared size table's
ranks); the three form records share one form group and the engine stores one active form per group
in character state — switching forms recomposes the contributions and touches nothing else (no HP,
equipment, or use counters live in template state, per the recorded requirement). The animal and
hybrid forms carry the recorded base-animal rule: the contributions surface `formPhysicalScores`
reading the base animal's physical scores recorded at acquisition, and the humanoid form does not.
The lycanthropy block carries the shared facts (low-light vision and scent, Iron Will, the +4 racial
animal-influence bonus, the standard-action change that leaves equipment alone and does not heal)
verbatim as recheck rules.

**Undead** (the recorded priority): skeleton and zombie compose their
`coreV2Reference.effectiveContributions` (skeleton Dex +2; zombie Str +2, Dex –2) with the fixed and
absent ability scores kept **explicit** as remove/set operations (Con and Int removed; Wis set 10,
Cha set 1) — never disguised as adjustments or zeros, per the recorded rule. The Undead type change
and the always-neutral-evil alignment surface as facts; eligibility refuses an undead base, an
incorporeal base, and a base without a skeletal system. The recheck rules (BAB = HD/2, the base-save
formulas, DR 5/bludgeoning, cold immunity, Improved Initiative, the size-based claw table, loses all
skills and feats) surface verbatim — the engine does not recompute a build it cannot see.

**Composition rules** (recorded): ability adjustments sum across layers; darkvision and energy
resistance take the greater per damage type; level adjustment sums and is never treated as Hit Dice
(no racialHitDice is emitted); the layers and their order ride the contributions so the caller and
sheet know what applied. Listing-only catalogue entries refuse acquisition; forms refuse selection
without their owning template.

**Still open on the form/template front**: monk perfect self's type shift and druid elemental wild
shape are class-level features this engine does not touch; magic fang's natural-weapon sheet numbers
wait one step behind as recorded; the wider catalogue families (half-\*, draconic, vampire and their
contextual modes) now have a machine to land on and stay unacquired until wanted.

## Form/template remainder closed: perfect self, elemental wild shape (2026-12-05)

**Monk perfect self** joins the class sheet-effect stream: at monk level 20 the stream carries a
`creature-type-override` row (typeId outsider, scoped verbatim to "spells and magical effects", with
the revival caveat that she "can still be brought back from the dead as if she were a member of her
previous creature type") and the DR 10/magic row in the sheet's damage-reduction shape. Guards pin
the class record's prose ("forevermore treated as an outsider", "damage reduction 10/magic"); no
subtype is stated in the prose and none is invented.

**Druid elemental wild shape** (`tools/wild_shape.py`) — the recorded audit scope: the plan reads
the ladder off the guarded class record (16th: Small/Medium/Large elemental 1/day; 18th: 2/day;
20th: 3/day and Huge), the transaction spends a standard action that doesn't provoke, expires at 1
hour per druid level, tracks the elemental budget per campaign day (in addition to — and separately
from — her normal wild shape usage), refuses backwards days, and resolves the form's block from
`companions.summonCreaturesById` (the transcribed elemental stat blocks). The receipt carries the
prose facts: she gains the elemental's extraordinary, supernatural, and spell-like abilities and its
feats while maintaining the form, retains her own creature type, gear melds nonfunctional, and each
use regains hit points as if rested for a night. Reverting is a standard action that doesn't provoke
and does not refund the daily use. Sheet composition over the form's numbers stays caller-side, like
the typed polymorph forms.

**Magic fang's natural-weapon sheet numbers** — found already wired in the merged tree (the typed
`natural-weapon-enhancement` rows feed `natural_weapons.attach_sheet_numbers` through
`derived_stats`, with single-attack and all-attacks modes pinned by `tools/test_magic_fang.py`); the
recorded "one step behind" note is satisfied and closed.

With this, the audit's form/template milestone candidate (a) is fully delivered: the layered
template machinery, the polymorph cluster (already typed 2026-12-03), monk perfect self, druid
elemental wild shape, and magic fang's sheet numbers.

## Specific cursed items typed (2026-12-05)

All thirty entries of SPECIFIC CURSED ITEMS.txt type via `tools/cursed_items.py`: each
`magic:cursed:*` item gains a `curseProfile` carrying the prose mechanics verbatim-guarded (guard
phrases pinned against the source), the masquerade the prose names (`masqueradeAs` — amulet of
inescapable location presents as an amulet of proof against detection and location, armor of arrow
attraction as full plate +3, armor of rage as armor of command, bag of devouring as a bag of
holding, bracers of defenselessness as bracers of armor +5, broom of animated attack as a broom of
flying, the crystal hypnosis ball as a crystal ball, dust of sneezing and choking as dust of
appearance, the gauntlets of fumbling as either gloves of Dexterity or gauntlets of ogre power,
incense of obsession as incense of meditation, the medallion of thought projection as a medallion of
thoughts, the berserking sword as a +2 greatsword), and `resolution` moves to `supported-workflow`.
Masquerades the prose leaves ambiguous (boots of dancing, the cloak of poisonousness, the flask of
curses, the helm of opposite alignment, the mace of blood, the necklace of strangulation, the net of
snaring, the periapt of foul rotting, the potion of poison, the robe of powerlessness, the robe of
vermin, the scarab of death, the loadstone, the vacuous grimoire, the backbiting spear, the sphere
of annihilation, the –2 sword) present as the plain Unidentified item instead of an invented mask.

Sheet-consumed penalties ride `itemGrants` where the prose states a number: the amulet's –10 on
saves against divination (`saveAgainst: school:divination`), the arrow-attraction armor's –15 AC
against ranged attacks (`attackKind: ranged`), the rage armor's –4 Charisma, the robe of
powerlessness's –10 Strength and Intelligence; the ring of clumsiness's stacking 20% arcane spell
failure stays in its profile. The bag of devouring and the broom of animated attack resolve as
caller-adjudicated creatures, the same shape as the transcribed summon blocks.

The trap transactions live in `tools/cursed_traps.py`: donning (the necklace's no-save grip with its
limited wish/wish/miracle removal list and its persistence after death, the cloak's Fort 28 death
save, the helm's once-per-wearer Will 15 flip that kills the item, the robe of powerlessness's
no-save bite), consumption (the potion's Fort 16 ladder of 1d10 Constitution damage, the dust's
20-foot choke with its two failed saves and 5d4 rounds of choking even on success, the flask's Will
17 30-foot –2 cloud), reading (the crystal ball's 1d6-minute fascination escalating per use with the
DC 19 suggestion, the vacuous grimoire's two Will 15 drains of permanent Intelligence and Wisdom,
the periapt's affliction starting after 24 hours of possession and draining Dex/Con/Cha permanently
once a week). `tools/sphere_annihilation.py` carries the sphere's control machine: the DC 30 check
to establish control (40-foot free-action move, extended by caster level, speed 10 plus 5 per full 5
points over DC), per-round maintenance, opposed contests that slide the sphere toward the lowest
roller when neither side succeeds, the gate gamble (1–50 destroys it, 51–85 does nothing, 86–100
opens a 180-foot-rimmed gap that eats whatever is within 10 feet), the rod of cancellation's mutual
negation with its 2d6x10 damage within 60 feet, and the annihilation transaction whose only
restoration is divine.

Loot presentation rides the masquerade: `grant_cursed_loot` presents the prose masquerade when one
is named, else Unidentified item (DM override still wins). UNTYPED-ENTRIES.md drops the
specific-cursed section — 172 reference-only entries become 142 (wondrous 108, rings 23, rods 11).
tools/test_cursed_items.py 22 tests.

## Intelligent items and artifacts typed (2026-12-05)

The user re-supplied INTELLIGENT & ARTIFACTS.txt (kept out of the repository by owner instruction;
`.gitignore` records it). The intelligent-item generation rules land as
`inventory.intelligentItemRules` (`tools/intelligent_items.py`): the d% tables — nine alignment rows
with the four starred nonneutral-portion rows, eight capability rows from "Two at 12, one at 10 /
Empathy / one lesser power" through the d100 row of three greater powers — parse verbatim from the
source at bake time, with the six communication footnotes; the lesser (22), greater (22, including
the source's own 91 overlap recorded and resolved to the first range), purpose (11, ending in Choose
one), and dedicated (17) power tables; and the eleven-attribute ego point table, from which the
machine scores ego. The prose rules are guarded verbatim: only permanent items can be intelligent,
constructs, owner's-turn activation, the pickup negative level that never results in actual level
loss and cannot be overcome (including restoration), Common plus one language per Intelligence
bonus, powers activating as the item's standard action, the special-purpose footnote, the Will save
DC = ego dominance contest lasting one day or until a critical situation, the 60-foot rivalry, and
the never-totally-silenced clause.

The machine: `ego_score` sums weights read from the parsed table; `resolve_generation` resolves the
caller's d100 rolls (refusing wrong power counts against the capabilities row and duplicate powers —
"roll again"); `misaligned_wielder_levels` grants one level, two for ego 20–29, three for ego 30+,
only when exact correspondence fails or the item's row is unstarred (a starred row admits any
character sharing the item's nonneutral portion); `dominance_check` sets the possessor or the item
dominant.

`inventory.artifactsById` holds all fifteen artifacts (`tools/artifacts.py`): ten minor (book of
infinite spells with its four page-turn chances, the 22-card deck of many things with per-card
effects verbatim and the fool/jester discard rule, hammer of thunderbolts with the belt/gauntlet
full effect and the 90-foot stun, philosopher's stone with its 24-hour quicksilver and oil of life,
staff of the magi with its 6/10/3 charge lists, SR 23, absorption, and the 8/6/4 retributive strike
bands, the pure-good/ultimate-evil talisman pair with 6 charges and the DC 19 crack save, the
reluctant-wishes talisman with its DC 15 Charisma touch and the loadstone masquerade) and five major
(moaning diamond, orbs of dragonkind with the ten keyed powers and the gold orb's once-per-day
borrowing, saint's mace, shadowstaff with its four powers, shield of the sun with the four negative
levels for evil-or-chaotic wielders). Thirteen mint as `artifact:*` reference-only items; the sphere
of annihilation and the talisman of the sphere point at their existing machines
(supported-workflow). UNTYPED-ENTRIES.md grows an Artifacts section — 142 reference-only entries
become 155. tools/test_intelligent_items.py + tools/test_artifacts.py 30 tests.

## Artifact machines (2026-12-05)

`tools/artifact_machines.py` turns the artifact profiles into transactions, pinned by
`tools/test_artifact_machines.py` (16 tests). The deck of many things announces before it draws,
keeps draws within 1 hour of each other, replaces every drawn card except the discarded fool and
jester, elects two more draws on the jester, marks the fool's redraw mandatory, and flips the
announced-but-undrawn cards out on their own when the draw is refused; every draw's receipt carries
the card's verbatim effect text plus structured facts (each guarded against that text — the fool's
10,000 XP, the moon's 1d4 wishes bounded by minutes equal to the number received, the skull's
no-revival clause). The staff of the magi activates its 6/10/3 listed powers at their 0/1/2-charge
costs (insufficient charges refuse), absorbs spell levels into charges without ever telling the
wielder the count, and explodes as a retributive strike past the 50-charge limit; the purposeful
retributive strike releases all charges in the 30-foot spread (8/6/4 times the charges by distance
band, DC 17 Reflex half) and sends the breaker to another plane on 01–50 or destroys her on 51–100.
The hammer of thunderbolts gates its full effect (+5 total, stacking belt and gauntlet bonuses, the
Fort 20 giant-death strike whose damage applies regardless) on the equipped belt of giant Strength,
gauntlets of ogre power, and known identity; the hurled thunderclap stuns within 90 feet at
Fortitude 15. The book of infinite spells takes the caller's rolled page natures, caps casts at one
per day (four on the class spell list), turns pages by the condition-keyed chances (10/20/25/30),
and vanishes when the last page turns. The talismans of pure good and ultimate evil open their
flaming crack only at the opposed divine spellcaster standing on solid ground — the DC 19 Reflex
save appears only when the wielder is impure — and drain the six charges; the touch damage maps
alignment kinds to 6d6/8d6 and leaves all others unaffected. The talisman of reluctant wishes binds
on the DC 15 Charisma touch: a failed check makes it act as the loadstone with the 5d6 harmful
discard, success keeps it 5d6 hours or until a wish, a natural 20 binds it for as many months as the
wielder has Charisma points with one wish per six points and the 20-foot trap warning; expiry or the
success-band wish leaves the 10,000 gp diamond. The orbs of dragonkind attune to one of the ten
keyed varieties, dominate only those dragons within 500 feet (Will 25, SR useless, dragonkind's
eternal enmity), spend the 3/day breath weapon, invoke the once-per-round 10th-level individual
powers verbatim, and the gold Orb borrows another Orb's power once per day and dominates other
possessors within 1 mile at Will 23. The dominance consequences machine
(`intelligent_items.dominance_consequences`) parses the demanded concessions and harsher measures
from the prose bullet lists — a dominant item names them; even a dominant owner faces the dedicated
power's refusal; the rivalry facts ride every receipt. Shadowstaff and moaning-diamond summons stay
caller-adjudicated creatures; the shield's paladin spellcasting stays a reference profile.

## Vocabulary batch: generic grant vocabularies + 16 items (2026-12-06)

`tools/vocab_items.py` and the `wearerGate`/fact consumption in `tools/derived_stats.py` add the
grant vocabulary the remaining wondrous prose needed, pinned by `tools/test_vocab_items.py` (21
tests). The vocabulary: `sustenance` (no food/water, no air), `regeneration` (per-hour rate,
only-damage-taken-while-used), `feat-grant` (rides the existing `featEffectsByFeatId` rows a chosen
feat would), `caster-level-bonus`, `spell-absorption` (max spell level, burn-out clock,
readied-action requirement, no empowering), `immunity` (tags with the web-movement speed exception),
`language-grant`, `trait-grant` (the belt's stonecunning as a caller-adjudicated fact — stonecunning
is not a named racial trait row), and `wearerGate` (`notRaceId`, `casterTradition` from the
progression classes' spellcasting kinds). Conditional save bonuses (the belt's poison/spell
resistance rows, the cloak's spider-poison luck bonus) follow the existing `requires: saveAgainst`
convention and never move flat totals. The ioun stones type through their existing table-row anchors
(`variantText`) with the shared intro/footnote paragraphs guarded; the cloak's continuous spider
climb rides the same `climb-movement` row the typed spell emits (climb speed 20), its 1/day web is a
command-word payload like the cape of the mountebank's. The robe's arcane-tradition gate turns its
+5 AC, SR 18, +4 saves, and caster-level-check rows on only for arcane wearers; its misalignment
profile records the six negative-level cases as caller-adjudicated data. The five golem manuals
carry `craftingContext` profiles (the +5 competence craft bonus, the effective Craft Construct
grant, the caster-level increase, the contained XP, spell-trigger-only activation assisting
construction only, consumption to ashes animating the golem). The vibrant purple ioun prism typed
later the same day on the shared store/expend machine (see the store/expend entry).
UNTYPED-ENTRIES.md regenerated: 155 → 140 (wondrous 108 → 93). Suite 2003 OK.

## Month convention resolved; marble elephant and goat of travail animate (2026-12-06)

The pending-rules month row resolved: a campaign month is a fixed 30-day span — the month containing
a game-second is `gameSeconds // 2,592,000` (`day // 30`), deterministic, no DM input. Monthly item
budgets count the uses recorded within the current month, and every use ages out entirely at the
next month boundary — "four times per month" never carries uses across months.
`tools/item_summons.py` implements it (`_live_month_uses`, the same record validation as the rolling
week window); monthly receipts carry `windowUnit` and `monthIndex`. The marble elephant typed (four
uses per fixed month, up to 24 hours each, `creatureId` 'elephant' resolving in the registry) and
the goat of travail's function unblocked (once per month, up to 12 hours, nightmare statistics stay
caller-supplied). Pinned by the summon machine tests (17): the four-use month cap, the boundary
freeing the budget, a use at a month's end not carrying across, and the backwards-clock refusal.
UNTYPED-ENTRIES.md regenerated: 140 → 139 (wondrous 93 → 92). Suite 2003 OK.

## Prayer beads typed: the strand inventory and the bead machine (2026-12-06)

`tools/prayer_beads.py` types the three strands of prayer beads with their bead inventories and the
activation machine, pinned by `tools/test_prayer_beads.py` (14 tests). The queued "type
karma/summons/wind walk first" resolved on recon: every bead-castable spell is already typed in the
catalog (bless, cure serious wounds, remove blindness/deafness, remove disease, chaos hammer, holy
smite, order's wrath, unholy blight, wind walk) — karma and summons are item effects, not spells,
and the stale family note predating the transmutation slices fell away. The machine: the reveal gate
(the strand's powers are known once the owner casts a divine spell while owning it — strand-wide,
recorded once); spell-trigger beads (blessing, healing, smiting, wind walking) need the trigger
capability confirmed and a caller-confirmed caster level (the prose states none), then apply the
typed spell through the shared `apply_spell` machinery — bless's minute-per-level expiry rides the
catalog, instantaneous cures/smites deliver caller-side like scrolls, and dice-bearing spells need a
roll function; karma and summons are divine-caster-activated. Karma returns a `caster-level-bonus`
+4 pair with a 10-minute expiry the sheet consumes into `itemGrantFacts` — the vocabulary batch's op
working end to end from an activation. Summons works once ever: the bead flips nonmagical while the
strand keeps working, and the receipt carries the day-long emissary window, the caller-side
resolution, and the deity's punishment note verbatim. Per-bead once-per-day windows track the
campaign day; the profiles carry the removed-bead-loses-power rule and the price deductions
(blessing 600 gp ... wind walking 46,800 gp). UNTYPED-ENTRIES.md regenerated: 139 → 136 (wondrous 92
→ 89). Suite 2020 OK.

## Flight/glamer items typed: wings of flying, hat of disguise (2026-12-06)

The flight-item slice resolved to two typings: wings of flying (at-will fly — the per-activation cap
is the fly spell's duration at the item's own CL 10th, 10 minutes, per the boots-of-levitation
precedent; no daily cap is stated and none is invented) and the hat of disguise (at-will disguise
self at the item's CL 1st cap, 10 minutes). The slippers of spider climbing and the three
transcribed carpet sizes were already typed; the horseshoes pair needs the mount-footwear relation
(new decision 6: add a mount slot relation or keep the affixed record caller-side — decide before
typing) and the 6-ft-by-9-ft carpet keeps its stay awaiting a source that carries the capacity row.
Pinned by the timed-power tests: the cap refusals, the catalog expiry, and the sheet consumption
(the fly spell's aerial mode; the appearance-glamer effect). UNTYPED-ENTRIES.md regenerated: 136 →
134 (wondrous 89 → 87). Suite 2022 OK.

## Mount-slot relation resolved; horseshoes type; +8 question closed (2026-12-06)

Decision 6 resolved as a general mount-slot relation, per the ruling ("add a hooves slot, but don't
stop there — why not barding, bridle, yoke, saddle, harness, vehicle?"):
`equipmentSlots.mountSlotIds` = hooves, barding, saddle, bridle, harness, yoke, vehicle; each is
claimable only by an actor recorded as a mount in the ledger (`mountCreatureIdByInstanceId` — the
saddlebags precedent generalized, same error shape). The corpus tack stamps onto the relation:
saddles and saddlebags on `saddle` (saddlebags keeps its dedicated check), the bit & bridle on
`bridle`, the yoke on `yoke`, the fourteen pulled vehicles on `vehicle`. The horseshoes of speed and
horseshoes of a zephyr type on `hooves` with `mountWearerProfile` facts (the +30 ft enhancement; the
4-inch no-touch travel) applied by the caller to the mount's world statistics — mounts are world
state and no mount sheet consumes numbers. The audit's "+8 bonus on ability checks" question closed:
no such row exists in the source corpus, so the sheet's generic `ability-check` op stays generic
(recorded on decision 6). Pinned by the mount-footwear tests (15 in the powers suite): the hooves
wear gate both ways, the tack/vehicle stamps, and the profile facts. UNTYPED-ENTRIES.md regenerated:
134 → 132 (wondrous 87 → 85). Suite 2022 OK.

## Ring/rod remainder: both families close (2026-12-06)

The largest-batch-first ruling types the last sixteen command rings and the last eleven rods in one
slice; rings ride the family baseline (a standard-action command word that does not provoke, stated
in POTIONS RINGS AND RODS.txt's activation paragraph), and rods keep the per-item prose policy with
the day's ruling: activations whose prose states an action ride it verbatim, and physical
manipulations — touch deliveries, button pushes, the pointed gray ray — default to a move action.
Rings: payload grants (counterspell store 1st-6th with the no-action auto-counter, continual
evasion, the auto-firing feather fall, the free-toggle +2 shield AC wall of force, the pair
shield-other with no range limit, regeneration 1/level/hour plus limb regrowth, nourishment with the
2-hour sleep and week attunement, wizardry I-IV's per-level slot doubling with bonus spells
excluded); command rows (djinni calling's standard rub with next-round arrival and the 1 hour/day
service cap, the ram's charged blow 1d6/2d6/3d6 with the Strength 25 Large bull rush and the
Strength 25/27/29 door mode on the 50-charge pool that depletes to nonmagical, the six
shooting-stars powers across the two modes with the per-day limiter on light/faerie fire/spark
shower and the recorded hour/night/week cadences, three wishes' three rubies on the uses-ever
limiter that empties the ring, x-ray vision's 20-ft penetration table with the lead block and the
Con-damage exhaustion tax). Rods: absorption's passive 50-level pool, cancellation's move-action
touch with its single brittle use, flailing's verbatim move transform and 1/day free defense burst,
flame extinguishing's verbatim standard touch plus the daily-renewed 10-charge pool, lordly might's
three daily spell-likes (fear verbatim standard, hold person and the vampiric touch on move) and its
five button forms on move, negation's move-action ray with the items-only greater dispel at CL 15th
three per day, the python's verbatim standard throw and full-round revert onto the typed giant
constrictor, rulership's verbatim standard activation with its 300-HD cap and 500-total-minute pool,
security's verbatim standard activation with the 200-days/creatures budget on the once-per-week
window, viper's caller-confirmed 1/day serpent head (no action stated — the family's
caller-confirmation stands), and withering's move-action ability-damage touch. Pinned by
`tools/test_ring_rod_remainder.py` (19 tests) plus the family count pins. The elemental-command
compositions and the spell-storing rings stay reference on their machine needs. UNTYPED-ENTRIES.md
regenerated: 132 → 105 (wondrous 87 → 85, rings 23 → 7, rods 11 → 0). Suite 2044 OK.

## The 6-ft-by-9-ft carpet flagged broken (2026-12-06)

The owner's research closed the carpet's pursuit: the 6-ft-by-9-ft carpet of flying is a known
mistake for this edition — the canon capacity table lists exactly the three transcribed sizes, so
the market table's fourth row has no capacity/speed row to transcribe and none is awaited. The item
stays reference-only with a recorded `knownEditionMistake` flag and the ruling on its stay reason;
the hunt-for-a-source need is retired from the audit's next-design lists. UNTYPED-ENTRIES.md
regenerated (105 entries unchanged; the carpet's note now records the flag). Suite 2044 OK.

## The store/expend machine: the spell-storing family closes (2026-12-06)

The largest remaining batch types the three spell-storing rings and the vibrant purple ioun prism on
a shared store/expend machine (`tools/spell_storing.py`, 13 tests). Storing (`store_spell`): a
spellcaster casts the spell into the item — or uses a scroll — and the machine records the stored
spell at the minimum caster level needed to cast it (its lowest class-list level), within the
capacity (minor 3 / normal 5 / major 10 spell levels; the prism 3 "as a ring of spell storing");
metamagic versions store at their modified level with the feat IDs for provenance; the storing
cast's slot or the storing scroll is expended caller-side, like the bead machines' caller-side
gates. The receipt carries the stored spell's name — the item magically imparts the names of
everything stored. Casting out (`cast_stored_spell`): the wearer casts (the prism "can be used by
anyone" while it orbits its owner, confirmed per activation); the activation is the stored spell's
casting time with a minimum of 1 standard action (a standard-or-shorter casting time resolves to
standard, a full-round confirmation covers it, and a longer casting time — rounds/minutes/hours —
confirms caller-side like the scroll/staff long-activation boundary); provocation stays
caller-confirmed; the cast needs no material components, focus, or XP, and no arcane spell failure
from armor; delivery applies the typed spell effects at the stored caster level via the same
apply_spell path the bead and trigger machines ride; the stored spell is expended on use. Storing
does not require typed effects (any catalog spell stores); casting out does (all 611 spells are
typed, so the guard is future-proofing). Pinned by the profile tests and the machine tests (capacity
refusals, the wearer and orbit gates, the standard minimum, the long-cast confirmation, the
componentless receipt, the expenditure). The rings and prism leave the stays: UNTYPED-ENTRIES.md
regenerated 105 → 101 (wondrous 85 → 84, rings 7 → 4). Suite 2057 OK.

## The scabbard of keen edges' cross-item blade relation (2026-12-06)

The last of the recorded cross-item needs lands as a runtime machine (`tools/blade_relations.py`, 11
tests) on the already-typed scabbard: the definition gains a `bladeProfile` (the typed keen-edge
spell at the scabbard's CL 5th, three casts per day on the commandWordPowers row's usage slot, the
fits text, the piercing/slashing blade gate, exotic "similar" shapes caller-confirmed per
placement). `place_blade` records the blade relation (one blade at a time; the receipt names any
replaced blade); `draw_blade` clears it — the corpus entry carries no after-draw clause, so a live
keen edge persists to its own expiry; `command_keen_edge` casts on the placed blade, applying the
typed spell with the blade's instance pinned as the effect's itemInstanceId (50 minutes at CL 5th; a
second active keen-edge refuses with the spell system's choose-which-to-keep rule and spends no
budget; the day gate resets at the day boundary). The sheet resolver already owned the consumption:
the held weapon's threat range doubles while the instance is live (longsword 19–20 → 17–20), never
past doubled, only piercing or slashing. Pinned end to end: the profile stamp, the placement gates,
the draw bookkeeping, the confirmation gates, the daily budget, the double-active refusal, and the
sheet consumption with its expiry revert. The scabbard stays typed (it never carried a stay);
UNTYPED-ENTRIES.md is unchanged at 101 entries. Suite 2068 OK.

## The crystal ball's scrying sensor (2026-12-06)

The last open design need on the item tail resolves as the scrying sensor machine
(`tools/crystal_ball.py`, 12 tests) — the five crystal balls type. The scrying spell's typed
`scrying-sensor` payload already carried everything the world side needs (the
knowledge/connection/other-plane save modifiers, the 10-foot sensor surroundings, the 150-foot
follow speed, full visual acuity, the through-sensor spell list at 5% per caster level, the 24-hour
successful-save lockout, and the counter tasks); the machine rides it at the ball's CL 10th and the
prose's DC 16. `scry` requires the 1-hour ritual confirmed (caller-timed — it sits outside the round
machinery), computes the target's typed save modifier (familiar + body part + other plane = –10;
none requires a connection), and takes the caller-resolved outcome: a successful save locks that
target out for 24 hours; a failed save puts a sensor on the target for 10 minutes, one per target,
with the typed sensor facts and counter tasks on the receipt for the target's caller-side
adjudication. `use_ball_power` works a variant power through the ball on the target viewed — see
invisibility, detect thoughts (Will DC 13 negates), telepathy (the silent mental-messages channel),
the telepathy ball's once-per-day suggestion (Will DC 14 negates), and true seeing — recorded
payloads resolving caller-side (targets are world state, no sheet consumes numbers). Pinned by the
profile stamps, the modifier table, the ritual and lockout gates, the one-sensor-per-target rule,
the expiry pruning, the sensor-first power gate, and the suggestion's daily budget. The
reference-only tail drops to 96 entries (wondrous 79, rings 4, artifacts 13); its only recorded
design need left is the four elemental-command rings' composition. UNTYPED-ENTRIES.md regenerated:
101 → 96 (wondrous 84 → 79). Suite 2080 OK.

## The four elemental-command rings type; the ring family closes (2026-12-06)

The tail's last recorded design need resolves as the activation machine
(`tools/elemental_command.py`, 18 tests) — all four elemental-command rings type, and the rings
family is fully typed (35 of 35). The rings ride `elementalCommandProfile`s stamped with verbatim
prose guards: the masquerade rows (the ring "appears to be a ring of feather falling / meld into
stone / major ring of energy resistance (fire) / water walking" until "fully activated (by meeting a
special condition...)"), the common properties (elementals of the attuned plane "can't attack the
wearer, or even approach within 5 feet"; the charm trade-off "as charm monster, Will DC 17 negates"
with absolute protection lost permanently on a failed save; the planar attackers' –1 attacks, the
wearer's +2 resistance saves and +4 morale attacks, weapons bypassing their damage reduction; the
conversation attitudes; the –2 opposite-element save-penalty table), and the six-per-ring power
rows. `activate_ring` binds the activation to the confirmed condition and the wearer (the air ring's
verbatim per-wearer reactivation rule applies to all four); `attempt_charm` foregoes the protection
for one attempt, losing it permanently on a failure; `cast_power` casts the per-element powers as
typed spell equivalences at the rings' CL 15th ("Strong conjuration; CL 15th") through the shared
`apply_spell` path — unlimited, daily, and rolling-seven-day-week cadences per the prose rows, the
air ring's resist energy pinned to electricity, and wearer-targeted powers (stoneskin, feather fall,
air walk, meld into stone) landing on the sheet as consumable active effects (pinned: the air-walk
effect feeds the sheet's aerial modes). The fire ring's resist energy rides the prose's item
equivalence ("as a major ring of energy resistance (fire)") as an activation-gated energy-resistance
grant. The caller applies the common-property payload — elementals are world state and no sheet row
consumes the conditional bonuses. Pinned by the profile stamps (all 24 element spells verified
typed), the masquerade and reactivation gates, the cadence budgets and their day/week boundaries,
the fixed energy type, the charm trade-off both ways, and the sheet consumption. The reference-only
tail drops to 92 entries (wondrous 79, artifacts 13) with no open design need left. UNTYPED-
ENTRIES.md regenerated: 96 → 92 (rings 4 → 0). Suite 2098 OK.

## Integration pass planned (2026-12-06, high priority — not executed)

Per the owner's ruling, the all-machines integration pass is planned as
[`INTEGRATION-PASS.md`](INTEGRATION-PASS.md) and held for execution: the machine inventory (custody,
containers, command words, timed powers, spell trigger/UMD, consumables, delayed activation,
scrolls, summons, cursed/intelligent/artifact machines, crafting, beads, spell storing, blade
relations, scrying, elemental command, the mount relation), the five shared substrate seams (one
ledger, one clock, one effects pipeline, one receipt ledger, one equipment truth), five execution
stages with acceptance criteria, and the cross-machine interactions explicitly to pin. Nothing
executes until the owner says go; the plan itself lands as this slice's companion document.

## Integration stages 1–2 executed: the acquisition-to-sheet spine and the storage & custody cluster (2026-12-06)

The owner lifted the hold ("let's go!"), and the pass executes stage by stage per
[`INTEGRATION-PASS.md`](INTEGRATION-PASS.md). Stage 1 extends `tools/test_session_scenario.py` with
the acquisition-to-sheet spine: one ledger, one clock, and one inventory state flowing through
grant/identify, equip, the command-word ram pool, the spell-storing store machine, and the
elemental-command air ring's day and rolling-week cadences, with a typed air-walk effect landing on
the derived sheet and expiring on the same clock; the gapless entry counter and the allowlisted
player view survive every machine write, and `resolvedItemUses` attempt IDs stay globally unique
across the three machines. A recorded finding: magic items carry no `priceCp` on `itemsById` (their
prices live in the market tables, while `purchase_items` prices via `purchaseRules.priceField`), so
the spine acquires magic items through the DM grant flow; mundane purchases stay covered by the
scenario's existing economy act.

Stage 2 composes the storage & custody cluster on the same ledger: container nesting and accumulated
content weight, the typed-container placement of mundane gear versus the custody machinery's
container destinations, retrieval naming the retriever, the checkout loan with its campaign-clock
deadline (the clock stops at the due time, `overdue_loans` sees it, check-in cancels the deadline
and restores custody with nested contents riding along), the leave-behind preview with its contents
confirmation, the bag/hole rupture pair (the gate outcome destroys both containers and everything
nested in them), the marble-elephant month window (possession, four uses per fixed 30-day month, the
boundary aging every recorded use out), the necklace of strangulation's don-trap, and sphere contact
— `annihilate_item` now destroys the whole subtree (the container family's rupture precedent; the
loaded bag's contents go with it, never a dangling custody reference), while the transcribed sphere
prose names no container interaction, so no planar-rift consequence is composed and none is
invented.

Two seams recorded rather than invented (both conservative capacity gates, not defects): figurines
of wondrous power and all four typed don-trap items carry no stated weight in the source, so no
typed container accepts them (even the limit-free hole — the incoming weight itself cannot be
computed) and the summon machine refuses an item stored at a world location as out of possession;
the month window is pinned on the carried figurine and the don-trap composes from a custody handoff.
Suite 2101 OK (the sphere machine test pins the subtree destruction at machine level). All
--checks 0.

## Integration stage 3 executed: the casting-side cluster (2026-12-06)

The third stage composes the casting-side machines on the same ledger and clock: the minor ring's
scroll path (the storing scroll expended caller-side, the spell recorded at its minimum caster level
— resist energy stores at 1st, the ranger's entry, not the sorcerer's 2nd), the normal ring's
store/cast-out through the trigger rule (only the wearer casts; the stored spell is expended on use,
componentless, no XP cost, no arcane spell failure), a staff power's delayed trigger (the immediate
workflow refuses the long casting time, the reservation rides the campaign clock and the grant stops
at its deadline, the completion debits one charge and applies the typed effect at the staff's own
caster level), a wand under Use Magic Device for a character with no caster track (the rolled DC 20
check, the typed effect at the registered caster level), the metamagic rod on the stored spell's
re-cast (Extend without a slot surcharge, the daily rod use and the caster's real slot both spent on
the shared inventory), and the UMD natural-1 lockout composing with the raging barbarian's barred
skill list (two machines gating the same attempt; the lock expires after its recorded 24 hours).
Acceptance pinned: typed spell effects land on the derived sheet from three different delivery
machines — the ring's cast-out, the staff's delayed trigger use, and the wand's spell-trigger use
(Bull's Strength's +4 enhancement and Enlarge Person's +2 size adjustment compose to 18 Strength and
a large size on one sheet; Bear's Endurance's +4 lands on the UMD user's sheet). Suite 2102 OK. All
--checks 0.

## Integration stage 4 executed: the hostile-item cluster (2026-12-06)

The fourth stage composes the hostile machines on the same ledger, clock, and receipt space: an
intelligent item's ego and dominance contest resolved at the moment of a command-word activation
(the ego scored from the parsed point table, the contest both ways — the dominant item's demanded
concessions and harsher measures, the dedicated power's refusal even under a dominant owner, the
rivalry — and the misaligned wielder's negative levels by ego band), the helm of opposite
alignment's don-trap firing mid-scenario (failed Will, the curse obliterating itself after
functioning, the realignment running through the alignment machinery, the wish-tier restoration with
its atonement note recorded, the once-only trap refusing a re-don), and the artifact machines: the
staff of the magi's charge economy (a zero-level power costing no charge, a 1st-level power draining
one, spell levels absorbed into the pool, the deliberate retributive strike releasing every charge
with the d% plane-travel band and the distance-scaled damage), the deck of many things' announced
draws (the Fool's mandatory redraw recorded on the deck state, the verbatim effect text riding the
receipt), and the orb of dragonkind's attunement (the keyed variety, the breath weapon's daily
budget, the individual power at 10th caster level). Attempt-ID uniqueness across the intelligent,
cursed, and artifact machines, the gapless entry counter, and the player-view allowlist all hold.
Suite 2103 OK. All --checks 0.

## Integration stage 5 executed: the 2026-12-06 machines, composed (2026-12-06)

The fifth and final stage composes the newest machines on the same ledger, clock, and receipt space:
the crystal ball's 1-hour ritual puts a sensor on the target (the typed save modifier secondhand +5
with the possession-garment connection's –4), the telepathy channel opens, and the once-per-day
suggestion rides the sensor at its Will DC 14 (the second attempt refused, and a power through a
target with no live sensor refused); the scabbard places the longsword, casts keen edge on it from
the shared 3/day row, the blade is drawn and wielded, and the derived sheet composes the threat
range with Improved Critical without stacking (19 → 17 both ways, never below 17 together); the
spell-storing major holds scrying at its minimum caster level (the bard's 3rd) and casts it out
through the confirmed longer activation — the 1-hour ritual stays caller-timed like the ball's own,
and the stored spell is expended; the elemental-command rings activated by their confirmed
conditions feed two sheets — the air ring's air walk (aerial mode) and unlimited resist energy, the
earth ring's stoneskin (DR 10 bypassed by adamantine); and the recorded mount carries the horseshoes
on its hooves slot and the saddlebags on its saddle (with cargo inside), pulls the cart at its world
location through the vehicle-load resolution, while the unrecorded actor's saddlebags wear is
refused. Attempt-ID uniqueness across all five machines, the gapless entry counter, and the
player-view allowlist hold. Suite 2104 OK. All --checks 0.

## The proficiency redundancy gate: the drow's rapier refuses the redundant feat (2026-12-06)

The double-proficiency question closed with two engine changes. First, the verification: the numeric
layer was already deduplicated — derived_stats unions the per-weapon proficiency feat grants with
the class and race proficiencies into one set, and each weapon line's nonproficiency penalty is
binary, so a drow fighter with martial-weapon-proficiency (the rapier) on top of the racial grant
scores exactly one proficiency credit, never two. Second, the enforcement gap: feat selection never
asked whether the grant was already held, so a DM-confirmed redundant take could spend a feat for
nothing. The selection checker now refuses martial and exotic weapon-proficiency when the chosen
weapon is already proficient (the drow's racial rapier makes the feat ineligible, raised at level-up
with or without DM confirmation), and refuses simple-weapon-proficiency only when the entire simple
category is already held — the fighter's class grant qualifies, the drow's three racial weapons do
not. The snapshot builder supplies the catalogue-per-category map the whole-category test reads. The
same probe caught a crash: a character owning simple-weapon-proficiency could not derive a sheet at
all (the grant resolver demanded a weaponId choice the choiceless category grant never has); it now
expands the grant's whole category. Suite 2271 OK. All --checks 0.

## The opposed maneuver machines: the eight Improved feats type on the attempt engine (2026-12-06)

Slice three of the feat tail: the opposed melee maneuvers land as an attempt engine
(tools/combat_maneuvers.py) over the SPECIAL ATTACKS.txt skeleton. Each resolver computes every
side's modifier stack from confirmed facts and resolves the outcome from caller-rolled d20s — dice,
table-facing choices, and movement limits stay caller-side, an illegal attempt raises, and an
attempt whose outcome depends on an undetermined table fact returns a needs-review receipt that
keeps the computed stack. Bull rush and overrun share the ±4 per-size-category Strength check with
the +4 stability bonus (more than two legs); trip uses the same check against the defender's better
of Dexterity or Strength, with the touch attack, the armed-only provocation (Improved Trip or
Improved Unarmed Strike removes it; a weapon trip never provokes and may drop the weapon to dodge
the counter-trip), the mounted Ride substitution, and Improved Trip's immediate follow-up attack;
disarm and sunder are opposed attack rolls with the two-handed +4 and light –4 grip modifiers and
the +4-per-size-difference bonus (spiked gauntlets cannot be disarmed, a locked gauntlet adds +10,
the defender's attack of opportunity interrupts a disarm that wounds, and sunder applies the
hardness and hit-point table with per-size scaling); feint is Bluff against Sense Motive plus base
attack with the –4 nonhumanoid and –8 animal-Intelligence penalties and Impossible against
nonintelligent creatures; the grapple start uses the special size column (Fine –16 ... Colossal +16)
after the touch attack, auto-grabbing an already-grappling target. The eight Improved feats carry
their verbatim benefits as maneuverGrant and unarmedStrikeGrant stamps and flip to pointers naming
the consuming resolvers; the tail reads 45 of 127. Suite 2300 OK. All --checks 0.

## The ranged and mounted machines: nine ranged feats and five mounted feats type (2026-12-06)

The ranged plan machines (tools/ranged_attacks.py) classify every catalogue weapon's delivery from
WEAPONS.txt's Thrown Weapons and Projectile Weapons prose lists, then plan the ranged attack
patterns: Far Shot multiplies a projectile's range increment by 1-1/2 and a thrown weapon's by 2 (an
improvised throw of a weapon not designed to be thrown stays at the 10-foot increment with its –4,
unscaled); Precise Shot removes the –4 for shooting into melee and Improved Precise Shot ignores the
AC bonus and miss chance of anything less than total cover or concealment and strikes the chosen
grappled opponent; Rapid Shot adds the full-attack extra roll at –2 across the round; Manyshot fires
two to four arrows on one roll within 30 feet (–4, then –2 per arrow after the second, –6 and –8;
resistances apply per arrow, precision damage once); Shot on the Run splits the attack action's
movement within speed; Deflect Arrows is the once-per-round no-action reaction gated on a free hand,
awareness, and not being flat-footed, refusing unusually massive weapons and spell-generated
attacks; Snatch Arrows catches instead, with the thrown-back- at-once or keep choice; Quick Draw
makes the draw a free action (hidden draws stay move actions) and grants full-rate throwing. The
mounted feats ride the encounter machinery: Mounted Combat's Ride reaction negates a mount hit whose
result exceeds the attack roll, once per round; Mounted Archery halves the double-move/run ranged
penalty in mounted_attack_context; Ride-By Attack splits the charge into two straight-line legs
within double mounted speed with no attack of opportunity from the attacked opponent; Spirited
Charge doubles the melee charge damage and triples it with a lance; Trample bridges into the overrun
engine — a mounted overrun may not be avoided and the mount may hoof-attack a knocked-down target at
the prone +4. The tail reads 31 of 127. Suite 2321 OK. All --checks 0.

## The attack trades: the declared trade machines and the existing two-weapon machinery (2026-12-06)

The trades slice splits twelve feats. The declared trades land as machines (tools/attack_trades.py):
Power Attack subtracts up to the base attack bonus from melee attack rolls and adds it to melee
damage — doubled for a two-handed weapon or a one-handed weapon wielded in two hands, nothing on a
light weapon (unarmed strikes and natural weapons excepted, the penalty applying either way),
lasting until the attacker's next turn; Combat Expertise trades up to –5 (never beyond BAB) for the
same dodge bonus to AC until the attacker's next action; Cleave's extra same-weapon, same-bonus
attack after dropping a creature runs once per round with no 5-foot step before it, Great Cleave
without limit, and the mighty-cleaving weapon trait keys on owning cleave itself; Whirlwind Attack
spends the full-round action on one full-BAB attack against each opponent in reach, forfeiting every
bonus or extra attack; Spring Attack moves at least 5 feet before and after the melee attack within
speed, immune to the attacked defender's attack of opportunity and blocked in heavy armor; Mobility
supplies its stacking +4 dodge bonus against movement-caused attacks of opportunity, lost when
Dexterity is denied. Weapon Finesse integrates into the derived sheet: a light weapon, rapier, whip,
or spiked chain made for the wielder's size uses Dexterity for its attack ability, and a carried
shield's armor check penalty still applies to the attack roll (natural weapons are always considered
light). The remaining four feats already ride existing machines and flip with pointers:
two_weapon_routine's baked penalty table (–4/–4 with the feat) and its off-hand attack steps carry
Two-Weapon Fighting, Improved (a second off-hand attack at –5), and Greater (a third at –10), and
derived_stats' shield-bash suppression is what Improved Shield Bash exists to skip. The tail reads
19 of 127. Suite 2335 OK. All --checks 0.

## The class-support and oddball machines: the feat transcription closes at 127 of 127 (2026-12-06)

The final transcription slice rides the feats' own prose as its tables and closes the tail. Track's
machine parses the surface DCs (very soft 5 through hard 20), the pace modifiers (half at 0, normal
–5, double –20), the size ladder (Fine +8 ... Colossal –8, largest creature only), and the condition
modifiers (rain and days since made, fresh snow +10, visibility, the hidden trail's +5) from the
feat's own text, gating the above-DC-10 restriction on the feat or the ranger; Leadership parses the
score/cohort/followers tables — the base score is level plus the Charisma modifier, the reputation
and attraction modifiers apply from the feat's own lists, the cohort may not exceed the score's
cohort level and must be two or more levels below the leader, and the follower counts ride the table
through score 25+. Terrifying Rage states the aura's opposed shape (Will against Intimidate,
panicked below the character level, shaken to twice, unaffected above, 4d6 rounds); Great Smiting
ladders the smite damage multiplier per take (two doublings equal a tripling); Improved Turning
raises the effective turning level by one over the machinery's own turning level, failing closed
without the ability; Planar Turning turns or rebukes outsiders as undead with turn resistance at
half spell resistance; the stacking feats (Improved Favored Enemy +1 per take across Bluff, Listen,
Sense Motive, Spot, Survival, and damage; Improved Sneak Attack +1d6 per take; Improved Stunning
Fist's +2 DC per take inside the existing profile) and the counterspell plan (same school, one or
more levels higher), Lasting Inspiration's x10 post-song durations, Natural Spell's wild-shape
casting gate, Multiattack's –2 secondary penalty, and Flyby Attack and Wingover's aerial patterns
complete the new machines; Improved Elemental Wild Shape expands the wild-shape plan in place, and
Eschew Materials, Improved Familiar, and Improved Natural Attack point at the machinery that already
consumed them. The audit's feat count reads 0: all 127 feats are typed. The feat bugcheck sweep
follows. Suite 2354 OK. All --checks 0.

## The feat bugcheck sweep closes the transcription (2026-12-06)

The pinned sweep re-probed every typed feat machine family end to end through the real entry points,
not the unit fixtures: creation quotes, jobs, and custody (potion 15000/7500/6 XP over one day; mend
halving the ring's costs; scroll and wand prices), the proficiency gates and whole-category grants,
Weapon Finesse's sheet swap with the shield penalty riding the finesse bucket, the two-weapon
routine across the light and one-handed penalty table (–2/–2 and –4/–4 with the feat; –4/–8 and
–6/–10 without), Greater Two-Weapon Fighting's third off-hand at BAB 11, Improved Shield Bash's
retained shield AC while bashing, the metamagic catalog's slot increases through plan_cast (silent
and still +1, widen +3, empower +2, maximize +3, quicken +4 with the free action the source's own
prose states, heighten's raised effective level, improved-metamagic's one-level shave, extend's
finite-duration gate), the declared trades (Power Attack's two-handed doubling and natural-weapon
1:1, Combat Expertise's min(5, BAB) cap), Cleave's once-per-round chain, Great Cleave's unlimited
chain, Whirlwind's full-BAB strike at every opponent in reach, Spring Attack's both-sides movement
and the attacked foe's lost AoO, Dodge and Mobility with the denied-Dex loss both feats share, the
ranged family (Point-Blank's 30-foot gate, Far Shot's multipliers, Precise and Improved Precise
Shot, Rapid Shot, Manyshot's arrow ladder and 30-feet-per-arrow cap, Shot on the Run, Deflect and
Snatch Arrows' gates), the opposed maneuvers (Improved Bull Rush, Disarm, Grapple, Trip with its
immediate free attack, Feint, Overrun's no-avoid, Sunder's slashing-or- bludgeoning gate, Improved
Unarmed Strike's armed-lethal-no-AoO profile), the sheet feats (Weapon Focus and Specialization,
Improved Critical's doubled 19–20, Toughness's stacking HP, Iron Will, Improved Initiative,
Alertness, Dodge's declared-opponent binding, Combat Reflexes' typed row, Spell Focus's sheet
grants), the spell-adjacent gates (Spell Mastery's exact-Int-modifier known-wizard count, Eschew
Materials' pouch waiver and priced-material refusal), the mounted family (Mounted Combat's Ride-19
negation, Ride-By Attack's gated two-leg charge, Spirited Charge's lance tripling, Mounted Archery's
halved –4, Rapid Reload's typed reload), and the registry itself: 77 machine pointers, 85 baked
machine stamps, and the effect-row feats together cover all 127 feats with zero reference
automation. The sweep corrected seven of its own probe expectations against the engine (the light
off-hand table, the fighter's native armor proficiency, the dodge opponent parameter, the heighten
stacking, the charge-pace precondition, the double-move pace name, and the plain-ranged comparison)
and found no engine defect. Suite 2354 OK. All --checks 0.

## The corpus audit stands alone; the source file joins the repository (2026-12-07)

The standing operational defects closed. `INTELLIGENT & ARTIFACTS.txt` — the owner-supplied source
whose absence from the repository made every fresh checkout's bake fail — now rides the repository
tracked, per the owner's explicit direction superseding the earlier keep-out note; the normalized
transcription (the footnote marker on the 80–91 capabilities row restored, whitespace canonical) is
what the committed bake reproduces exactly, and the `.gitignore` entry is gone. The SRD mirror
dependency is retired entirely at the owner's direction: `tools/srd_audit.py` is re-tooled as the
corpus's structural intake gate — every file in FILES parses through the shared fail-closed readers
(181 blocks across the eight monster files), any unreadable line is the `--check` finding and the
intake work list, and no tool or test references an external clone. The mirror-side parsers, the
EXPECTED_DIFFS adjudication ledger, and thirty-one mirror tests retired with it; ten self-contained
tests replaced them, and the mount gate tests re-pointed at the structural audit (the ox parses like
the rest; the warpony's alias holds). The sandbox quarantine from the wedged-restore incident is
cleared after its reconstruction proved byte-identical to the branch. Suite 2323 OK. Bake --check 0.
Corpus audit --check 0.

## The XP ledger closes the crafting hole; the epic rate bounds the epic stacks (2026-12-07)

The exploit hunt's three actionable findings landed at the owner's ruling. Every XP spender now
enforces the character's own ledger: enforce_xp_payment applies the DMG no-delevel rule (a payment
may not drop the payer below the current level's minimum XP — the check the restoration payment
already made), and the two crafting machines take the creator's effective XP and character level
where the bare confirmation boolean stood, refusing a payment that would cost a level and recording
the debit and post-debit XP for the caller to commit to the character record. Levels already gated
on XP through the advancement machinery, and energy drain already dropped XP to the new level's
floor — the crafting boolean was the one unwired consumer; a lying caller can no longer craft free
of XP. The epic feat rate bounds every per-take stack: epic_take_cap grants one take at 21st level
and one more every three levels, and the three stacking machines (improved-stunning-fist's DC takes,
improved-favored-enemy's +1s, improved-sneak-attack's +1d6s) refuse takes beyond it — the
save-DC-118 composition is unbuildable at any reachable level. The level-21 epic prerequisite proved
already baked and hard-gating (the hunt's probe had under-specified its snapshot, and a missing fact
reads as review); behavioral locking tests now hold the floor. The remaining findings stand as
recorded: the ladder/pole transcription, the leadership tables, and the magic-sale asymmetry keep,
and the hireling economy and combat-composition enforcement queue as deferred rules in
pending-rules.md. Suite 2330 OK. All --checks 0.

## The campaign scenario binds the ledgers end to end (2026-12-07)

The long-horizon integration pass plays one wizard from first level to a restored drain and asserts
the exact numbers at every seam. First level takes Scribe Scroll and Power Attack through the
selection gate (Brew Potion refused at caster level 1); advancement gates every level on XP, refuses
a crossing without exactly one class choice and a choice without a crossing, and the single-award
retention cap discards 2001 of a 5000 award; crafting under the no-delevel rule refuses a potion at
the exact floor, succeeds from a 2999-XP surplus with the debit recorded on the job (6 XP to 5993,
then the scroll's 3 to 5990) and committed to the character record by the caller; the sale pays
exactly half for a mundane sword and refuses the crafted potion (no sale basis); combat spends a
standard action on the campaign clock, declares Power Attack 1:1 at BAB 1, and feints an orc through
the opposed engine; the wraith's two drain saves come due 24 hours on (the corpus's drain duration),
fail, and set XP to the midpoint of the previous level (500) while the real ledger stays intact; the
drained creator's honest caster level 1st refuses the potion on the feat's own prerequisite; and two
Restoration castings — no XP cost, exactly as the corpus states and the bake types — restore one
drained level each, riding the corpus's XP rule to the exact minimum for the restored level. The
pass validated the transcription twice against my own wrong assumptions: Restoration's missing XP
cost is the corpus's own text, and the 24-hour save window and the one-level-per-casting limit are
the corpus's own rules. Suite 2332 OK. All --checks 0.

## The combat corpus: basics, initiative, and the actions table (2026-12-07)

The owner transcribed the three combat sources — COMBAT BASICS.txt (the combat cycle and combat
statistics), COMBAT INITIATIVE & SURPRISE.txt (initiative, flat-footed, surprise, and the
attacks-of-opportunity summary with the Combat Reflexes rule), and ACTIONS IN COMBAT.txt (the action
types, Table: Actions in Combat with its attack-of-opportunity column, and the full action prose) —
and the files join the sources manifest as 552 lines of canon. The table answers the two rulings the
transcription previously left open: Read a scroll provokes (a spell-completion item is the
equivalent of casting a spell, with the defensive-activation option at Concentration DC 15 + spell
level), while spell-trigger, command-word, and use-activated items do not; and the flat-footed
paragraph states that a flat-footed character can't make attacks of opportunity, with Combat
Reflexes adding only count. Both rulings await the owner's implementation call (pending-rules.md).

## The provocation and flat-footed rulings land from the actions table (2026-12-07)

Table: Actions in Combat answers both rulings the item plans and the Combat Reflexes row had to
leave fail-closed. Reading a scroll provokes ("Read a scroll — Yes"; the Spell Completion Items
prose: the activation "is the equivalent of casting a spell... provokes attacks of opportunity"),
and the same prose's on-the-defensive option is typed on the scroll plans as `defensiveActivationDc`
(Concentration DC 15 + spell level). Command-word, spell-trigger, and use-activated activation never
provokes ("Spell Trigger, Command Word, or Use-Activated Items: ... does not provoke attacks of
opportunity", with the table row "Activate a magic item other than a potion or oil — No"): the
armor, shield, weapon, wondrous, and rod command-word policies type `provokes: false` with the table
anchor, the per-item prose still confirms each action, and `caller_provokes` keeps confirming prose
exceptions only. The flat-footed question resolves the other way from the typed row's guess: COMBAT
INITIATIVE & SURPRISE.txt states that a flat-footed character can't make attacks of opportunity and
its Combat Reflexes paragraph adds only count, so the feat row's unanchored
`allowedWhileFlatFooted: true` is gone and `opportunity_attack_limit` returns 0 while flat-footed.
Suite 2332 OK. All --checks 0.

## The encounter clock enforces the transcribed action economy (2026-12-07)

F7's first slice turns the declared-composition boundary into engine state. Each encounter carries a
per-actor, per-round ledger beside the turn budget: the swift action once per turn (a quickened cast
spends it, so the quickened flag and the swift budget agree), one five-foot step per round gated on
caller-declared movement (a move action that moves no distance keeps the step; a withdraw's declared
movement closes it), immediate actions that spend the actor's swift on the turn or the coming turn's
swift off it with the flat-footed refusal, and once-per-round claims (`claim_round_use`) holding the
state Deflect Arrows used to trust. The bake merges Table: Actions in Combat into
`mechanics/timing/combatActionsById` — 60 of 74 rows now table-confirmed with the action type and
the attack-of-opportunity column; the six rows whose full mechanics prose still lives only in
SPECIAL ATTACKS.txt (mounted combat, sunder, the splash-weapon throw, trip, turn or rebuke,
two-weapon fighting) keep their honest reference-only pointers. `five-foot-step` and `withdraw`
leave the untyped pin with their prose rules typed. Movement distance, speed gates, and
reaction-moment awareness stay caller facts; [the composition design](combat-composition-design.md)
records the ledger, the anchors, and the slice order. Suite 2346 OK. All --checks 0.

## The plan machines route through the composition layer (2026-12-07)

F7's second slice binds the plan machines to the encounter without changing their pure,
declared-trade fallback: `tools/combat_composition.py` spends each plan's declared action on the
acting actor's turn (`compose_action_plan` refuses unscheduled labels rather than guessing), routing
Manyshot's standard-action volley and the full-round Rapid Shot and Whirlwind Attack through the
enforced budget. The once-per-round state F7 recorded as caller-trust moves onto the round ledger —
plain Cleave's single use is the `cleave` claim with Great Cleave unlimited, the
no-five-foot-step-before rule reads the ledger's step flag, Whirlwind-into-Cleave chains compose by
construction, and Deflect Arrows and Snatch Arrows share the `deflect-arrows` claim with the
machines' gates firing before any claim is consumed. The AoO spend ledger stays open until attack
declarations exist to spend opportunities. Suite 2360 OK. All --checks 0.

## Attacks of opportunity spend on the round ledger (2026-12-07)

The composition design's open point lands: `record_opportunity_spend` and `opportunity_spends` in
tools/game_time.py count attacks of opportunity on the per-actor round ledger against the
caller-computed allowance — `opportunity_attack_limit` with the actor's real effects, so the
one-per-round baseline, Combat Reflexes' Dexterity extension, and the flat-footed zero meet the
ledger the way the rest of composition does. A flat-footed spend refuses before anything is
consumed; moving out of more than one square threatened by the same opponent counts as one
opportunity for that opponent (the second movement provocation from the same opponent refuses
without consuming), while two distracting acts from the same opponent each cost one. The typed
`attack-of-opportunity` row carries the anchors (the one-per-round allowance from ATTACKS OF
OPPORTUNITY.txt's Making an Attack of Opportunity, the flat-footed block and the movement
deduplication from COMBAT INITIATIVE & SURPRISE.txt). Who threatens whom stays caller-declared — the
engine holds no grid. Suite 2368 OK. All --checks 0.

## Tactical movement joins the canon (2026-12-07)

TACTICAL MOVEMENT.txt arrives as the full movement chapter — measuring distance and diagonals,
moving through occupied squares, terrain, obstacles, squeezing, the minimum-movement full round, the
big-and-little creature rules, and Table: Creature Size and Scale — and joins the sources manifest
and the canon reference index through the generic intake. COMBAT STATISTICS.txt's short
ground-movement section stays: the two files overlap the way the combat trio does, summary and
chapter. The intake pass also settled a duplicate: INJURY AND DEATH.txt and SPECIAL INITIATIVE
ACTIONS.txt were already transcribed, the owner's pasted injury text differs only in the
stabilization trigger's wording and lacks the massive-damage table rule, and the owner ruled the
repository version stays canon (pending-rules.md). Suite 2360 OK. All --checks 0.

## Movement and travel joins the canon (2026-12-07)

MOVEMENT & TRAVEL.txt arrives under the owner's chosen file name (the title line stays verbatim
"MOVEMENT AND TRAVEL") with seven tables and the getting-lost Survival rules: light sources and
illumination, movement and distance across the tactical, local, and overland scales, terrain and
overland movement multipliers, hampered movement, mounts and vehicles with their per-hour and
per-day distances, the carrying-capacity ladder, carrying loads, and the lost-character Survival
checks. The intake deduplication check found none of the tables anywhere in the corpus — the
carrying-capacity helper stays a formula helper with no table anchor to rewire, and no machinery
consumes the new file yet, so the slice is generic sources-manifest intake only. Suite 2368 OK. All
--checks 0.

## Encounter membership gates custody (2026-12-07)

The last deferred combat thread lands on the owner's rulings: the initiative roster is the
membership and it is immutable per encounter ("I would not allow adding followers/hirelings during a
combat encounter anyway"), and custody availability fails closed — an item whose root carrier sits
outside the roster refuses with `carrier-not-in-the-encounter` unless the caller confirms remote
custody, while an outside actor's own absence is never confirmable. tools/encounter_membership.py
holds the helpers; the generic activation machines gain the blockers at plan and commit (command
word, scroll, potion, wand and staff), and the machines' own position gates compose unchanged: a
potion at camp cannot be drunk until custody moves it into a hand, and the wondrous voice-range
exception composes with the membership exception for the items whose prose permits distance
activation. World-dropped items have no carrier and block nothing; downtime has no gate. The
use-activated projection, the delayed activations, and the artifact machines route through their own
plumbing and gain the check in a follow-up. Twelve membership tests join
tools/test_encounter_membership.py. Suite 2380 OK. All --checks 0.

## Vital statistics joins the canon (2026-12-07)

VITAL STATISTICS.txt arrives with the three character-generation tables — random starting ages by
race and class column, the aging-effects ladder with its cumulative steps and secretly rolled
maximum ages, and random height and weight by race and sex — plus the prose that binds them. The
deduplication check found none of the tables in the corpus: RACES.txt's prose descriptions stay as
flavor text, description rather than generation table, and no machinery consumes the new file yet,
so the slice is generic sources-manifest intake only. Suite 2380 OK. All --checks 0.

## The hardening pass closes the ledger's non-member holes (2026-12-07)

Before any further features, the landed composition and membership machinery was probed
player-style. Three holes closed: an actor outside the initiative roster could bank an off-turn
immediate-action flag, claim a once-per-round use, or spend an attack of opportunity — all three
ledger entry points now refuse outside actors (`actor-not-in-the-encounter`, the roster is the
membership), with the members' ledger rights pinned intact. Five probes held: free actions spend no
budget, the step refuses declared movement, the off-turn immediate flag consumes on the turn and
re-banks only after it, a blocked budget refuses the on-turn immediate, and the ledger stays bounded
per round. The README's direction list refreshed (the composition and membership delivery recorded,
the hireling economy queued on its pinned decisions). Suite 2390 OK. All --checks 0.

## The hireling wages join the canon (2026-12-07)

HIRELINGS.txt lands as the daily-wage table — sixteen roles from the Labourer's 1 sp through the
Sage's 2+ gp, with mercenaries by level, craftsperson and teamster rates, the entertainer, and the
learned professions — transcribed verbatim (spellings, row order, and the "2+ gp" range are the
owner's). The three design decisions the owner wants settled before the economy is built stay pinned
in pending-rules.md: danger pay, the follower-versus-hireling distinction, and which NPC classes
qualify for hireling roles. No machinery consumes the file yet. Suite 2386 OK. All --checks 0.

## The membership sweep reaches the artifact machines (2026-12-07)

The membership follow-up lands on the owner's rulings: the thirteen encounter-taking artifact
machines (staff of the magi, retributive strike, the hammer of thunderbolts strikes and hurl, the
book of infinite spells, the flaming crack, the talisman-crack, the orb of dragonkind's powers, the
searing-light projection, and the shadowstaff) carry the custody check through their shared turn
guard — `require_encounter_custody` with `remote_custody_confirmed` threaded, the outside actor
still unconfirmable behind the turn gate. The delayed-activation machines stay ungated by design:
they are downtime transactions on the campaign clock with no roster to gate against, and the module
docstring now says so. The use-activated guard needs no separate gate: its use-position requirement
already binds the item to the acting actor's body, so the carrier is the actor by construction, and
the docstring records it. Six tests join the membership suite. Suite 2386 OK. All --checks 0.

## TRAITS joins the canon (2026-12-07)

The owner transcribes the character-traits variant as an optional feature ("optional feature to 1st
level feat selection"): the intro rules (up to two traits at character creation; the game master may
allow later traits no more than once every five levels; traits always carry a corresponding
drawback) and thirty-five trait descriptions, each with its benefit, drawback, any special selection
limitation, and roleplaying ideas. Deduplication against the corpus found none. Paste quirks
preserved verbatim (Uncivilized's drawback reading "Gather information" in lowercase); the owner
revised the intro's stray "pict" out of TRAITS.txt the same day — their quirk, their call. Two
traits are variant-gated by their own Special lines (Distinctive: the Reputation variant;
Inattentive: the complex skill checks variant), and the intro's "Table: Character Traits" is not
included — the roll-for-traits option stays a pointer. The source carries no "Flaws" section; the
owner's "Traits & Flaws" phrasing awaits the flaws transcription, and the machine implementation is
the follow-up slice, optional at character creation per the owner's framing. Suite 2422 OK. All
--checks 0.

## FLAWS joins the canon (2026-12-07)

The flaws half arrives as the owner's transcription, completing the pair: up to two flaws at
character creation, **each flaw entitling the character to one bonus feat beyond normal
entitlements** (two flaws buy two bonus feats); flaws are entirely negative; after 1st level a
character takes no additional flaws unless the game master allows it (cross-referencing Character
Traits, which TRAITS.txt now satisfies). Thirteen flaw descriptions follow, each with a numeric
effect and Special selection gates on Frail (Constitution 4+), Pathetic (refuses when the total of
ability modifiers is 8 or higher), and Slow (base land speed 20+ feet). Deduplication against the
corpus found none — RACES.txt's "Noncombatant hobgoblins are children" is prose, not the flaw. Paste
quirks preserved verbatim (the fenced "BEHIND THE CURTAIN: CREATING FLAWS" sidebar, the owner's to
revise). Two implementation-critical notes: the printed sources give **both** a Slow and an
Inattentive trait and flaw with different effects, so the machines must namespace trait-from-flaw
identities; and Murky-Eyed's doubled concealment miss chance is a combat-resolution rule that rides
wherever the attack machinery carries miss chance, else stays caller-adjudicated. The machine
implementation covers the pair together — selection gates, sheet-effect typing, and the flaw-granted
bonus-feat accounting. Suite 2422 OK. All --checks 0.

## REPUTATION joins the canon (2026-12-07)

The owner transcribes the Unearthed Arcana reputation variant as their next optional feature,
following the traits-and-flaws pattern (intake first, machines as the follow-up slice). The source
carries: the intro rules; FAME OR INFAMY with the nom-de-plume/secret-identity tracking rule
(separate reputation per identity; masked accomplishments move no score); reputation checks (1d20 +
reputation bonus + the recognizer's Int modifier, a Knowledge bonus substitutable for Int, DC 25,
Table: Reputation Check Modifiers at +10/+5/+2); the recognition effects (positive opinion: +rep on
Bluff, Diplomacy, Gather Information, Perform; negative: -rep on Bluff and Intimidate; recognizer
Intelligence 5+; only the recognizer affected); NPC REPUTATIONS (the GM rolls recognition checks
privately - reputation is not radar - and modifies NPCs' own interaction checks by their reputation
when recognized); CALCULATING REPUTATION (Table: Reputation Scores, 20 levels across four class
columns, footnoted: A commoner, B barbarian/druid/monk/ranger/rogue/warrior, C
cleric/fighter/sorcerer/wizard/adept/expert, D bard/paladin/aristocrat; multiclass sums per class -
the prose's 8th barbarian/6th cleric = +3 example cross-checks the transcription); and
REPUTATION-BASED FEATS (Low Profile and Renown, General, -3/+3 on the reputation bonus, mutually
exclusive). Deduplication found none: neither feat is in FEATS.txt, and the corpus's other
"reputation" mentions are distinct mechanics (FEATS.txt Leadership's Leader's Reputation modifiers
table, the Epic Reputation bonus-feat name in the epic lists, prose in
BARD/CLERIC/BLACKGUARD/SKILLS). The intake resolves TRAITS.txt's forward reference - Distinctive's
"+1 bonus on Reputation checks (see Reputation)" - and lands the canon behind the selection
machine's 'reputation' campaign-variant token. Paste sanitisation: the stray "pict" artifact after
the title removed per the owner's TRAITS.txt ruling (flagged for reversal); ASCII punctuation
normalization and "Special: You" spacing per the corpus conventions. Suite 2445 OK. All --checks 0.

## The wizard joins VITAL STATISTICS' age table (2026-12-07)

The owner's revision (their right, their call): the transcribed Table: Random Starting Ages carries
the Wizard in its third column - "Cleric, Druid, Monk, Wizard" - closing the gap the DM-gaps pass
flagged (the machine had refused wizard characters rather than guess a column). The earlier intake's
missing wizard was a transcription slip now corrected at the source; the paste's superscript
footnote markers on the aging columns (Middle Age1, Old2, Venerable3) render layout, not content,
and the file keeps its plain step lines. The bake now parses the class columns from the table's own
header row, validates them against the corpus's class ids, and the wizard rolls 2d6 over adulthood.
Suite 2510 OK. All --checks 0.
