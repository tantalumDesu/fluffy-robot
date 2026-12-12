# Rules pending an implementation decision

This is a decision log, not canon or an implementation backlog. Do not wire an entry into
`dnd-core.json` or the helpers just because it is listed here. Link to the proposal rather than
duplicating rule text. When the table decides, record whether the rule was approved, kept manual, or
dropped.

| Rule                                     | Status               | Decision still open                                                        |
| ---------------------------------------- | -------------------- | -------------------------------------------------------------------------- |
| Giant wasp mount eligibility             | Deferred             | Intelligence and training details are absent; it is not a mount candidate. |
| Large monstrous spider                   | Deferred             | Suitability, carrying limits and training/control details.                 |
| Unusual harnesses and body plans         | Deferred             | Fit beyond the confirmed bespoke unusual barding rule.                     |
| Alternate Paladin mount balance          | Deferred             | Confirm advancement profiles and balance for newly allowed alternatives.   |
| Permission to leave dropped items behind | Sheet choice for now | Whether and when to restrict this choice to the DM.                        |

**Resolved (2026-12-05): figurine and summoning week windows run on a rolling seven-day window.**
"Twice per week"-style limits track each use's campaign-clock position; a use is available again
once seven consecutive days (604,800 game seconds) have passed since that use. No canonical week
boundary is asserted — the source never defines one. Implemented in `tools/item_command_word.py`
(`weekly_limit` on `command_word_plan`/`speak_command_word`), which unblocked the rod of splendor's
palatial tent and the rod of thunder and lightning's combined power. Items whose blockers were only
partly the window (figurines, stone horse, bag of tricks, djinni calling, elemental command rings,
shooting stars) still wait on their remaining family machinery — the summon state machine and
activation conditions.

**Resolved (2026-12-06): a campaign month is a fixed 30-day span.** The month containing a
game-second is `gameSeconds // 2,592,000` (equivalently `day // 30`); monthly item budgets ("four
times per month" on the marble elephant figurine, "once per month" on the goat of travail) count the
uses recorded within the current month, and every use ages out entirely at the next month boundary.
Deterministic — no DM input, no trailing windows. Implemented in `tools/item_summons.py`
(`_live_month_uses`); the marble elephant and the goat of travail animate on it.

**Resolved:** Flight modes stay separate; Haste applies to each under its cap; a still-usable
alternative can prevent descent/falling. See
[the flight audit](CANON-AUDIT.md#flight-source-detail-and-resolved-interactions).

**Resolved:** Automatic dropped-item expiry and proximity grace were dropped from the design. Items
remain marked **Dropped** until picked up or explicitly left behind. See
[item lifecycle](item-lifecycle.md). Current-owner changes on permanent transfer are also a stated
design decision, not an open question.

**Resolved (2026-12-07): the traits-and-flaws implementation.** The pair is typed end to end,
optional by construction (a character with no selections is unchanged). The bake gains
`characterOptions.traitsById` (35) and `flawsById` (13), parsed from the canon files with verbatim
text and source pointers; `effects.traitEffectsByTraitId` / `flawEffectsByFlawId` carry the typed
rows (flat numbers as modifier rows through the same pipe the feats use — saves, skills, initiative,
AC, melee/ranged attack; context-gated numbers as conditional-bonus rows that never auto-apply, the
caller confirms them at the moment the context holds — Brawler's grapple components, Cautious's
defensive-fighting dodge; Murky-Eyed is a helper instead, since it doubles the concealment miss
_roll_, not the percent). `derive_sheet` takes `trait_picks` (with choices for Illiterate's one
skill and Specialized's Craft/Knowledge/Profession choice) and `flaw_ids`; the Illiterate trait
overrides every other literacy cause in `known_languages`, with only the trait's 2-skill-point
buyout restoring literacy. Selection runs through `tools/traits_flaws.py`: up to two traits and two
flaws, the Special-line gates as plan blockers (Quick/Frail Constitution 4+, both Slows' 20-foot
land speed, Nightsighted's darkvision, Brawler vs Improved Unarmed Strike, Cautious vs fear
immunity, Illiterate vs existing illiteracy, Pathetic's modifier-total-under-8, Distinctive and the
Inattentive trait on their campaign variants, Inattentive alone repeatable), the flaw-granted
bonus-feat accounting, and the per-level helpers (hit points, speeds, the Pathetic reduction,
Spellgifted's caster-level shift). Two traits stay reference-only on their variant gates
(Distinctive, Inattentive); the intro's "Table: Character Traits" remains a pointer.

**Resolved (2026-12-07): the reputation implementation.** The bake carries
`characterOptions.reputation`: the score table (`scoresByColumnId`, four columns x twenty levels),
the footnote class assignments (`columnsByClassId` — sixteen classes across A–D, validated against
the corpus's class ids at bake time), the check rules (die 1d20, standard DC 25, the Knowledge
substitution, the three situational modifiers with verbatim texts and sources), the recognition
effects (recognizer Int 5+, the positive/negative opinion skill lists, recognizer-only), the
per-identity tracking rules, and the two reputation feats as typed rows (statId `reputation-bonus`,
∓3). `tools/reputation.py` is the machine: `reputation_plan` sums per class level (multiclass per
class, the canon's 8th-barbarian/6th-cleric = +3 example is a test), blocks off-table classes until
the caller assigns a "of a similar sort" column (never guesses), rejects levels outside 1–20,
filters owned feats to the reputation pair (mutual exclusivity as a blocker), carries the deeds
ledger (`additional_reputation`, sign the caller's — infamy is canon) and per-identity adjustments
over the same class-derived score; `selected_reputation` commits and raises. `reputation_check`
composes the caller's roll — bonus + recognizer Int modifier or a substituted Knowledge bonus
(exactly one), the situational ids, and caller-totalled check adjustments (Distinctive's +1 now
rides the sheet: its trait row is statId `reputation-check`, totalled with
`modifier_total('reputation-check', effects)`). `recognition_skill_adjustments` returns the signed
skill map for a positive opinion (Bluff, Diplomacy, Gather Information, Perform) or a negative one
(Bluff, Intimidate), refusing a recognizer below Intelligence 5 and any opinion that is not one of
the two. The NPC side stays caller-side: GM-private checks, and NPC interaction checks modified by
their own reputation, are the caller's adjudication with the baked rules in hand.

**Resolved (2026-12-07): the variant-consolidation pass (the owner approved all seven findings).**
One feat pipe: Low Profile and Renown are standard feat records (variantId `reputation`, curated
into the social browse category) injected into `feats.byId` and `featEffectsByFeatId` by the bake —
their Benefit amounts parse from the canon text at bake time and cross-check the emitted rows; the
bespoke `reputation.featsById` shape is gone, and `reputation_plan` totals owned feats through the
baked rows like every other effect. The sheet fails closed: unknown feat ids refuse; variant-gated
feats require their variant among the new `campaign_variants` sheet input; the tokens themselves
must be registered in the new `characterOptions.variantsById` (reputation, complex-skill-checks —
verbatim canon lines with sources), and an unknown token is a blocker in the traits plan and a
refusal on the sheet, never a silently disabled gate. The reputation feat parse anchors every field
on its canon line, and the bake asserts Table: Reputation Scores reproduces the canon's multiclass
example. `tools/variant_kit.py` carries the shared plan/commit glue (`refuse`) and the whole-number
guard (`whole_number`); both variant machines refold onto it. The sheet reports a `reputation` block
(`bonus`, `byIdentity`) when the variant is on — class levels, owned reputation feats, and the
caller's `reputation_deeds` ledger, with `reputation_columns` for off-table classes and a refusal
(never a guess) when one is unassigned. The two-stat ruling is written down where the rows are
emitted: `reputation-bonus` (what the feats modify, what recognition scales from) and
`reputation-check` (the roll Distinctive modifies) stay separate on purpose.

**Deferred (2026-12-07, the owner's notes on the DM-gaps pass): two development directions.**
Overland encounters and travel pacing — random encounter tables, hazard resolution, the pacing of
wilderness journeys — are future work: the corpus carries no encounter tables, so
`tools/overland.py` moves the party but nothing ever attacks it; caller-side until transcribed or
ruled. And a **combat engine** — the corpus's combat chapters are typed and the tactical surfaces
(initiative, surprise, maneuvers, concealment) have machines, but there is no single turn-driven
combat resolution; building one is a design decision the owner has noted for consideration, not a
transcription. Both stay fail-closed: nothing is inferred from adjacent rules.

**Deferred (2026-12-07, the owner's standing direction): the interaction-simulation sweep.** The
player layer's mediation envelope (propose → DM adjudicates → the existing machinery commits, every
decision ruling-logged) is the pattern the owner wants propagated: wherever an actor can
mechanically act and a DM can mediate, look for more areas where this level of interaction is
appropriate to simulate. Candidates to evaluate as their canon or design settles: in-encounter
Handle Animal (the move-action and push checks, the six-second limit), NPC conversations with
attitude and reputation modifiers composed into the check, downtime requests (training, crafting,
research), and the scene-kit composition. Nothing builds unprompted; each area lands as its own
slice when the owner calls it.

**The owner called the sweep (2026-12-08): "sweep away."** The audit found commit machinery already
behind every candidate: in-encounter Handle Animal (the bake carries the DCs and action costs — only
the work trick was wrapped), NPC conversations (`improve_attitude` commits the one step; the scene
kit composes the pair's modifiers), and downtime requests (language purchase, crafting, and training
machines exist with no request envelope over them). Area 1 (the in-encounter command envelope) lands
first; conversations and downtime queue as their own slices. The scene-kit composition was already
covered by its slice.

**Sweep complete (2026-12-08):** area 1, the in-encounter command envelope, landed; area 2, the
conversation envelope, landed; area 3, the downtime envelope, landed. The standing direction stays:
wherever an actor can mechanically act and a DM can mediate, the envelope is the pattern — future
candidates wait for the owner's call.

**Deferred (2026-12-08, the owner's decision): the encounter generator/manager waits for canon the
owner will supply.** The audit found the machinery mostly present — ~250 in-corpus creature records
(companions, summons, undead, outsiders, animals, fey, vermin) with structured ability scores, hit
dice, and natural weapons; CREATURE ADVANCEMENT baked (BAB by type, saves, skills, feat cadence);
companion_sheet's stat-block projection; and the encounter layer actor-agnostic. What is missing is
canon, not engineering: no Monster Manual stat blocks in the 110 sources, no Encounter Levels /
Experience Point Awards tables (DMG material), and CR is unstructured even on in-corpus creatures.
The owner chose to drop in a bestiary source (and ideally the encounter/XP tables). When the files
arrive: intake first (drop .txt in the repo root — the bake globs it automatically — then bake
parsers and audits), then the generator (pick by CR) and manager (sheet projection, advancement,
encounter wiring). The parked encounter-difficulty/XP item unblocks with those tables.

**Intake has begun (2026-12-08):** the owner delivered MONSTER MANUAL A.txt (Aboleth through Azer,
including the Angel and Archon trait families and the multi-column Animated Object and Arrowhawk
tables). The bake parses it into companions.monstersById (24 structured creature records) and
monsterFamiliesById (2 families), CR typed as a number, quirks verbatim. **MONSTER MANUAL B followed
the same day** (Barghest through Couatl, 21 more records and 8 more prose entries; 45 creatures and
10 families total) — its transcription quirks type where they yield, never rewritten: run-together
labels adopted when unambiguous, the untabbed barghest type row, the plain-hyphen and cohort-note
Level Adjustments, the beholder's `touch11`. Still awaited: the encounter/XP tables (Encounter
Levels, Experience Point Awards) for the difficulty surface, and further bestiary files.

**Bestiary handling direction (2026-12-08):** the owner lifted canon-verbatim FOR THE BESTIARY -
typos and poor formatting in the transcription are corrected at intake, now and for every future
volume (mechanical content is never rewritten beyond such corrections). The '[monster]S AS
CHARACTERS' sections process as player race options (progression.races records in the corpus's
race-record shape; a race the canon already carries stays as-is), and the combat sections process as
prose on the records (section prose attaches to its creature's record).

**MONSTER MANUAL CD intaked (2026-12-08):** 28 more creatures and the Demon/Devil trait families (73
creatures, 9 families total); TACTICS ROUND-BY-ROUND sections record as tacticsText, the devourer's
once-per-round SLA pool types, and the standing corrections direction applied throughout.

**MONSTER MANUAL DRAGONS intaked (2026-12-09):** the ten true dragon varieties as twelve
age-category records each (122 new records; 195 creatures, 13 families), the dragon turtle and
dragonne as standard entries, age-gated SLA lists typed with verbatim ageGate notes, and
clericSpellDomains from the table footnotes.

**MONSTER MANUAL DEF intaked (2026-12-09):** 45 creatures and 11 families (240 creatures, 24
families); classed-warrior and elemental variant tables, alternate AC forms, dash saves,
spells-prepared typing with domainSpell flags, plain-form spell resolution (Evard's), and the
planetar's 'circle of doom' documented as the catalog's only unresolved monster-list spell.

**MONSTER MANUAL G intaked (2026-12-10):** 34 creatures and 33 families (274 creatures, 57 families)
and 8 race options (25 races); variant ratings and adjustments ('5 (noble 8)', '+4 (elder +6)', the
goblin's 1/3), the frost giant jarl's pooled hit dice and blackguard spells, the golems' typed
construction lines, the Giants' Bags d% table, and the githyanki/githzerai psionics as resolved
racial spell-like abilities. The djinni's 'create wine' and the efreeti's wish-granting stay
unresolved (genie powers, not catalog spells). The svirfneblin stays prose in GNOME SUBRACES
(subrace deltas do not become races, per the DEF dwarf/elf precedent); the goblin's AS CHARACTERS
section defers to the RACES.txt record.

**MONSTER MANUAL HI intaked (2026-12-10):** 27 creatures and 19 families (301 creatures, 76
families) and no race options (the halfling and hobgoblin defer to RACES.txt; 25 races); the
half-celestial/half-dragon/half-fiend templates as families with typed samples, the harpy archer's
summed hit-die pools, the hydras' per-kind ratings on challengeRatingVariants, the inevitables'
weekly spell-like abilities on perWeek, the paladin's prepared list, and the never-sold homunculus
construction line. Every spell entry in the volume resolves.

**MONSTER MANUAL JKL intaked (2026-12-10):** 32 creatures and 15 families (333 creatures, 91
families) and two race options, kobold and lizardfolk (27 races); the lich and lycanthrope templates
as families with the sample lich and the seven three-form lycanthropes (one record per form), the
kuo-toa/lizardfolk shield-pair armor classes, the werewolf lord's and dire wereboar's pooled hit
dice, the lammasu's and golden protector's cleric lists, and the sample lich's prepared wizard
spells. Every spell entry in the volume resolves.

**MONSTER MANUAL MN intaked (2026-12-10):** 32 creatures and 7 families (365 creatures, 98 families)
and one race option, the mind flayer (28 races); the mephit, naga, and nightshade families, the
mephits' prose and hourly spell-like cadences (perHour, untypedUses), the merfolk, mind flayer
sorcerer, and mummy lord samples, the never-flat-footed minotaur, and the two-column nightmare table
with its CAUCHEMAR section. Every spell entry in the volume resolves.

**MONSTER MANUAL OPQR intaked (2026-12-10):** 27 creatures and 8 families (392 creatures, 106
families) and three race options, the ogre, ogre mage, and rakshasa (31 races); the ooze and
planetouched families, the two-column ogre and black pudding tables with their OGRE BARBARIAN and
ELDER BLACK PUDDING sections, the orc, aasimar, and tiefling warrior samples (their character
sections give way to the RACES.txt races), the rakshasa's sorcerer list, and the pegasus's paired
detect spells. Every spell entry in the volume resolves. Resolved by owner ruling: the ogre mage's
race darkvision is 90 feet (its greater darkvision, as the stat block prints), the rust monster's
darkvision is 60 ft., and the elder black pudding constricts for 3d6+12 plus 3d6 acid. The race
records carry no typed field for regeneration, damage reduction, or the rakshasa's racial sorcerer
casting; those stay trait text.

**MONSTER MANUAL S intaked (2026-12-10):** 43 creatures and 11 families (435 creatures, 117
families) and two race options, the satyr and pixie (33 races); the slaad, sphinx, sprite, and swarm
families, the CREATING A SKELETON template with its nine samples (`templateFamilyId`), the
three-column salamander and two-column shadow tables, the shield guardian's construction and amulet,
and the androsphinx's cleric list. Every spell entry in the volume resolves. **Awaiting owner
rulings** (transcribed as printed): the satyr race's 'which provide 5d8 Hit Dice' against its stat
block's 5d6 (fey Hit Dice are d6); the shadow's 'Fly 30 ft. (good) (8 squares)' (30 ft. is 6
squares; the greater shadow prints 40 ft. for 8); the criosphinx's 'Spot +1' beside 'Listen +11'
with Alertness; the androsphinx's spell line naming the Good, Healing, and Protection domains while
its footnote says 'Domains: Good and Healing'; the blue slaad's Treasure, supplied as 'Standard'
when its swapped cells were restored (the cell was empty); and the death slaad's description, which
repeats the gray slaad's word for word (the text says they look exactly alike, so it may be
deliberate).

**MONSTER MANUAL TUVWXYZ intaked (2026-12-10), the closing volume:** 44 creatures and 13 families
(479 creatures, 130 families) and three race options, the troglodyte, troll, and yuan-ti pureblood
(36 races); CREATING A VAMPIRE and CREATING A ZOMBIE (eight samples on `templateFamilyId`), the
yuan-ti family with its HALFBLOOD VARIANTS d% table, the titan's alignment-gated spell-like
abilities (`alignmentCondition`), and the three-column tojanida and xorn tables. Every spell entry
in the volume resolves. **Awaiting owner rulings** (transcribed as printed): the troll race's
darkvision 60 ft. against its stat block's 90 ft.; the truly horrid umber hulk's Full Attack
repeating the base umber hulk's numbers, its flat-footed 24 above its AC 22, and its initiative '0';
the umber hulk's '8d8+35'; the minotaur zombie's 12d8+3 and gray render zombie's 20d8+3 (zombie Hit
Dice are d12); the wyvern zombie's '–2 size' on a Large creature; the kobold zombie's Attack +1/+2
against its Full Attack +0/+1; the troll hunter's flat-footed 20; the elite vampire's AC '+1 Monk'
and the titan's '+11 +4 half-plate armor' AC components; the yuan-ti halfblood's Level Adjustment
'By character class' (recorded as an anomaly); the celestial charger's neutralize poison DC 20
against the unicorn's DC 21; the pureblood race's skill points with no printed minimum; the
yuan-ti's 'page 280' snake cross-reference; and the xorn's '+3/+1'.

**Bestiary audit (2026-12-10).** All 479 records were checked: no duplicate records. The ooze/water
and magma/steam mephit pairs print identical stat lines, but their breath weapons and prose differ,
so they stay separate.

**Bestiary mechanics coverage audit (2026-12-12).** The Attack and Full Attack lines now produce
source-faithful `attackProfiles` on all 359 non-dragon records with actual attack routines; all
1,011 attack/full-attack profile branches parse completely, including alternatives, ranged/touch
attacks, and multi-weapon routines. The 120 true-dragon age records keep their separately typed
`dragonAttacks`. Seven earlier examples (ghost, half-celestial, half-dragon, half-fiend, lich, and
the two vampires) now carry explicit `templateFamilyId` links to their printed template rules; these
are references, not automatic template application. Spell references across the bestiary resolve to
catalog spells except the three already documented unresolved entries: the planetar's "circle of
doom", the djinni's "create wine", and the efreeti's wish-granting power. The source prose coverage
regression remains in place for special-ability paragraphs and shared family/section text; no
rulings were inferred from these checks.

**Special attacks/qualities and DM template access (2026-12-12).** The 1,558 parsed special-ability
paragraphs now say whether their mechanics have a supported typed projection or remain source-prose
only. 289 currently have partial typed projections (spell-like abilities, spells known, breath
weapons, or fast healing); 1,269 remain prose-only. Special-attack coverage classifies 661 printed
names: 156 have a typed numeric suffix or matching typed ability paragraph, and 505 remain
prose-only; 51 exact damage/use values have structured records while their combat rules stay in
source text. Special-quality coverage classifies 1,578 names: 464 have typed-defense/ability fields
and 1,114 remain prose-only. Typed projections retain source text and disclaim completeness; the
supported quality fields include damage reduction, spell resistance, energy resistance, immunities,
and vulnerabilities. No new unverified ability mechanics were inferred. `companions.dmTemplatesById`
now makes the eleven sourced Monster Manual template rules available to DM-facing consumers:
Celestial Creature, Fiendish Creature, Ghost, Half-Celestial, Half-Dragon, Half-Fiend, Lich,
Lycanthrope, Skeleton, Vampire, and Zombie. Each links to the canonical family text, records printed
acquisition modes where supplied, and keeps eligibility checks with the source rules. The first two
identify their existing summon-template support; the other nine are manual DM application only. This
is not a generic template applier, and no sample link implies application.

**Corrections applied, for the DM's canon review:**

- MONSTER MANUAL A: periods restored on four lines; the elder arrowhawk's Use Rope note reads "(+7
  involving bindings)", as in OUTSIDERS.
- MONSTER MANUAL B: the carrion crawler's Attack reads "Tentacle +3 melee (paralysis)", from its own
  Full Attack.
- MONSTER MANUAL CD: the glabrezu's advancement reads "19–36 HD (Gargantuan)", as in OUTSIDERS.
- MONSTER MANUAL G: the leonal's AC gains its printed touch and flat-footed values from OUTSIDERS.
- Eleven volumes: spaced hyphens set as em dashes.
- IMPROVED FAMILIARS: the earth/fire/ice/ooze/steam mephit grapples now match BAB + size + Str. The
  quasit's AC, grapple, Attack and Cha had been copied from the imp; they now match the MM and
  OUTSIDERS quasit.
- OUTSIDERS: missing signs and spaces ("Search 23", "+15/26", "Survival+10", "Use Rope+1"); the
  ghaele's missing comma.
- FEY: the doubled skill values ("Hide +16 +18") and the pixie's misplaced crit bracket.
- ANIMALS: the roc's missing "HD".
- UNDEAD: the commoner zombie's "Slam+2 melee,".

**Resolved (2026-12-12): the owner's rulings on the audit decisions.**

1. _Planes and summon wording_ — "use the specific phrasing in the canon docs' flavour text, but use
   the mechanical text in the stat block and for the purposes of spells etc.":
   - The MM fiends' type lines take their OUTSIDERS copies' text (Demon/Devil subtypes).
   - Special Attacks, the ability headings and the pit fiend's tactics read "summon demon/devil",
     and the subtype trait blocks are headed Demon/Devil Traits.
   - Environment lines use the OUTSIDERS wording for the nine named aligned planes.
   - The flavour prose keeps tanar'ri, baatezu and the plane names.
   - The six parenthetically named MM devils now cross-link their OUTSIDERS copies (131 links). The
     barbed devil's advancement HD and the horned devil's "bite +22" were corrected from those
     copies.
2. _Normalise the older catalogs:_ spaced " B" bonus-feat markers. Mindless (Int —) vermin and
   skeleton/zombie feats are marked bonus, per CREATURE ADVANCEMENT ("gains no skill points or
   feats"). Also normalised: "Blind-Fight", the weapon-name capitals, "Str bonus", the fire mephit's
   "plus 1d4 fire" and VERMIN's Int em dashes.
3. _One style, the least confusing_ — the house style lives in the `tools/format_canon.py` docstring
   and is enforced on every canon file by `format_canon.py --check`:
   - Straight ' and " (also the inch mark), the letter x for multiplication and crit multipliers,
     "/" for ÷, "..." for the ellipsis, and a plain space for the narrow no-break space. These are
     the characters a reader types and searches for.
   - The minus sign is the en dash, as most of the bestiary already printed it ("–4", "+0/–5",
     "1d4–3"). The U+2212 minus and a hyphen-minus before a number become –, and so do number ranges
     ("17–20").
   - A hyphen stays in compounds, in mixed numbers ("2-1/2 ft.") and in dates. The em dash keeps its
     uses, and ¼ ½ ° • § are kept.
   - Parsers accept –, − and - alike (`signed_int` in organize_core, the creature-size and
     companion-sheet readers). Fields rebuilt from parsed numbers restore the en dash
     (`_canon_minus`).
   - The bake applies the same style to its persisted text: the JSON keeps its 540,926 nodes, and
     each change is a character swap. Computed signed numbers (an effect's `display` "-2") stay as
     Python formats them. The Markdown docs took the ASCII map and U+2212 → – only.

**Resolved (2026-12-12): the owner's follow-up rulings.**

- _Fiend subtypes — "the MM is correct"._ The quasit and bebilith carry Demon, and the chain devil,
  hellcat, imp and lemure carry Devil, in every copy (MM CD, OUTSIDERS, and the IMPROVED FAMILIARS
  quasit). The owner's lists are exact:
  - Demon: babau, balor, bebilith, dretch, glabrezu, hezrou, marilith, nalfeshnee, quasit,
    retriever, succubus, vrock. The retriever's type line reads "Huge Construct (Demon,
    Extraplanar)".
  - Devil: barbed, bearded, bone and chain devils, erinyes, hellcat, horned and ice devils, imp,
    lemure, pit fiend.
  - The achaierai is on neither list and keeps its printed (Evil, Extraplanar, Lawful).
- _Plane names:_ Gehenna, Carceri, Pandemonium, Mechanus, the Astral and the Positive Energy Plane
  keep their printed names.
- _Mindless bonus feats:_ confirmed (Int — creatures' feats are bonus feats).
- _Mephits — "should have different breath weapons, spell-like abilities and more":_

  - Each variety's own breath weapon, spell-like abilities and fast-healing condition now type on
    its record (`breathWeapon`, `spellLikeAbilities`, `fastHealing`).
  - The MEPHIT family's shared COMBAT prose rides every variety (`familyCombatText`): the
    once-every-1d4-rounds cadence, Summon Mephit, fast healing 2, and the spell-like DC formula.
  - All ten typed signatures are distinct, pinned by test.
  - The IMPROVED FAMILIARS magma mephit's "onstitution-based" typo is fixed.

- _"Copy them over, and make sure Dragon breath weapons are typed fully too":_
  - All 22 families with shared rules now ride their named varieties (142 records). The owner's
    eight are joined by angel, demon, devil, eladrin, elemental, genie, guardinal, inevitable,
    lycanthrope, nightshade, sphinx, sprite and yuan-ti. Trait blocks type as `familyTraits`.
  - The hag covey's rules stay on the HAG COVEY family. The night hag is its own entry, not a member
    of the hag family.
  - Every true dragon age types its breath weapons in full (`breathWeapons`): areas from the size
    table, damage and DC from its age row, the gases' saves and age-scaled effects, and the shared
    cadence. The dragon turtle's steam cloud and the chimera's head-colour table type too.

**Awaiting owner rulings:**

- Mephit pairs that print identical stat lines in both corpus copies (MM MN and IMPROVED FAMILIARS):
  - ooze/water and magma/steam (every field the same);
  - air/dust (only the fly speed differs, 60 against 50).
- The ooze and water mephits also print the same spell-like abilities in both copies: acid arrow
  1/hour and stinking cloud 1/day (DC 15). Their breath weapons and fast-healing conditions differ.
- If the owner's printing differs on any of these, a paste of the source text is needed; values are
  not reconstructed.

**Gaps the source cannot fill (left as printed):**

- Dragon skills and feats: the source gives only purchase guidance.
- Per-sample prose for the skeleton/zombie samples (they link their template family) and for the
  sample ghost's combat.
- Dash-printed Level Adjustment (296), grapple (12), Con (57) and Int (43) values.
- The mindless assassin vine's and lemure's unprinted Skills/Feats lines.

## Later source additions: intelligent, cursed, artifact, and epic magic items

- [x] ~~Transcribe and add the intelligent item rules and tables.~~ **Already delivered (2026-12-07,
      board-note correction):** the transcription arrived with the original corpus —
      `INTELLIGENT & ARTIFACTS.txt` is a registered source — and both chapters are implemented: the
      d% tables (alignment, languages, capabilities, lesser/greater powers, purpose, dedicated
      powers, ego points) bake verbatim with source pointers, and `tools/intelligent_items.py` owns
      the machines (`resolve_generation` against the tables, `ego_score`, `dominance_check`,
      `dominance_consequences`, `misaligned_wielder_levels`, `alignment_corresponds`), while
      `tools/artifact_machines.py` owns the fifteen artifact profiles' machines (the deck's
      announced-draw economy, Staff of the Magi, Hammer of Thunderbolts, Book of Infinite Spells,
      the talismans, the Orbs, the shadowstaff). **Resolved (2026-12-07, the owner's call to fully
      implement):** the last mile lands — `bind_intelligence` attaches a resolved generation receipt
      to an inventory instance (permanence-gated, score-assignment-validated, ego computed from the
      bound data), the campaign ledger gains the bind-intelligence operation, and the in-play
      conflict runs against a real possessor (`resolve_personality_conflict` /
      `release_personality_conflict`) with the misaligned wielder's penalty composable into the
      sheet's negative_levels input.
- [x] ~~Transcribe and add the general cursed item rules and tables.~~ **Ruled out of scope
      (2026-12-07, the owner): cursed and artifact items are explicitly not created.** Cursed items
      never enter a campaign through creation — they **randomly substitute a normal magical item
      when rolled for treasure**; the grant machinery's concealed identities (`grant_item`'s
      `apparent_name`, the per-observer reveals) already support dealing the substituted item, and
      the substitution roll itself stays DM-side (the corpus carries no random-treasure tables to
      build against). The specific cursed item table, descriptions, and the Sphere of Annihilation
      remain included and typed as they are.
- [x] ~~Transcribe and add the artifact rules and descriptions.~~ **Ruled out of scope (same
      ruling): artifacts are meant as quest or campaign rewards**, never created — the fifteen
      artifact profiles stay reference-only by design, which the ruling confirms rather than
      changes.
- [ ] Transcribe and add the epic magic item rules and tables. (Still open — not addressed by the
      ruling.)

Until those sources are included, keep unsupported mechanics reference-only rather than inferring
them from ordinary magic-item rules.

**Resolved (2026-12-04): container capacity, saddlebags, wear slots, and vehicle cargo.** The DM
ruled stated content limits (STARTING EQUIPMENT.txt campaign-rule paragraphs), saddlebags as
mount-only with the mount's light load, container wear slots distinct from body slots, and pulled
vehicles as world-location custody containers whose contents feed the pull evaluation. Implemented
in `item_custody.py` and `equipment_slots.py`; see [the custody design](item-custody-design.md).
Still open from the same conversation: none — reach stays caller-confirmed by design.

**Resolved (2026-12-07): the transcribed Table: Actions in Combat answers the 2026-12-04 provocation
questions.** Reading a scroll provokes — the table's "Read a scroll" row and the Spell Completion
Items prose ("the equivalent of casting a spell... provokes attacks of opportunity"), with the
prose's on-the-defensive option now surfaced on the scroll plans as `defensiveActivationDc`
(Concentration DC 15 + spell level). Command-word activation never provokes — "Spell Trigger,
Command Word, or Use-Activated Items: ... does not provoke attacks of opportunity", backed by the
table row "Activate a magic item other than a potion or oil — No" — so the armor, shield, weapon,
wondrous, and rod command-word policies type `provokes: false`; each item's prose still confirms its
action, and `caller_provokes` keeps confirming prose exceptions only. Implemented in
`tools/magic_accessory_tables.py` (the policy anchors), `tools/scroll_inscriptions.py`,
`tools/magic_item_use.py`, and `tools/item_command_word.py`.

**Resolved (2026-12-07): a flat-footed character can't make attacks of opportunity, Combat Reflexes
included.** COMBAT INITIATIVE & SURPRISE.txt's Flat-Footed paragraph states the rule outright, and
its Combat Reflexes paragraph adds only count ("add your Dexterity modifier to the number"), with
uncanny dodge preserving only the Dexterity bonus to AC. The typed feat row's unanchored
`allowedWhileFlatFooted: true` is removed and `opportunity_attack_limit` returns 0 while flat-footed
(tools/effect_state.py, tools/sheet_effects.py).

**Resolved (2026-12-04): class weapon list readings.** The class prose parentheticals now drive
weapon proficiency ('crossbow (hand, light, or heavy)' includes the hand crossbow; 'dagger (any
type)' includes the punching dagger). The DM confirmed the two readings the prose leaves implicit:
bare 'mace' (shadowdancer) means both maces, and bare 'dagger' (monk, wizard, rogue, bard, druid)
means the dagger only, not the punching dagger. See `class_weapon_proficiencies`.

**Deferred (2026-12-07, the exploit hunt): a hireling and follower economy — wages table landed,
decisions pinned.** The corpus anchors the cohort's XP economy (FEATS.txt's Leadership: the share is
the cohort's level divided by the associated PC's level times the PC's award, the cohort never
counts as a party member for the party's own award, and a share that would reach one level below the
PC clamps to 1 less than the amount needed for that level) and now carries the hireling wages too:
HIRELINGS.txt's two-column daily-wage table, from the Labourer's 1 sp through the Sage's 2+ gp (the
owner's spellings, order, and "2+ gp" range preserved verbatim; no machinery consumes the file yet).
Still pinned for later, per the owner: **danger pay; the difference between followers and hirelings;
and what NPC classes qualify** for hireling roles. The owner's latest word (2026-12-07) is that the
economy stays **deliberately open**: no balance-retaining design has settled, and the owner is not
requesting one — the corpus rules, the wages table, and the machine rulings recorded here stand
ready, and the build starts only when the owner lands the design. Earlier owner rulings stand: the
cohort share rounds down (floor); the cohort lives in a separate leadership roster attached to the
leader's record, outside the ledger party, with custody and purchases leader-mediated; and the
cohort's award resolves through a dedicated cohort resolver implementing Leadership's own clamp only
— the generic single-award cap does not apply to cohorts. When the pinned decisions land, build the
economy against the wages table and the F5 patterns in EXPLOIT-FINDINGS.md (F5).

**Resolved (2026-12-07): the vital-statistics intake.** VITAL STATISTICS.txt joins the canon: Table:
Random Starting Ages (adulthood plus the class-column dice), the cumulative aging prose and Table:
Aging Effects (middle/old/venerable steps, secretly rolled maximum ages), and Table: Random Height
and Weight (base and modifier columns per sex). The deduplication check found none of the three
tables in the corpus — RACES.txt's prose descriptions (adulthood ages, height and weight ranges in
narrative) stay as the flavor text, description rather than generation table. No machinery consumes
the new file yet; generic sources-manifest intake only. Transcription quirks are preserved verbatim
(the height column's `4' 10?` inch-mark mangling, the percentile `2d%` notation, the spanning-header
empty cell in the ages table) — canon text is the owner's to revise.

**Resolved (2026-12-07): encounter membership mechanics.** The owner's rulings: membership is the
encounter's initiative roster, immutable for the encounter's life — "I would not allow adding
followers/hirelings during a combat encounter anyway" (no mid-encounter additions, and no removal
machinery; conditions already model incapacity); and custody availability during an encounter fails
closed — an actor cannot use an item whose root carrier sits outside the roster, with the caller's
explicit `remote_custody_confirmed` as the only exception. Implemented in
`tools/encounter_membership.py` (`membership_roster`, `custody_blockers`); the generic activation
machines gain the blockers (`actor-not-in-the-encounter`, never confirmable, and
`carrier-not-in-the-encounter`): command-word plans and commits, scroll plans and commits, potion
single-use plans and commits, and wand/staff trigger previews and commits. The machines' own
position gates compose unchanged — a potion at camp cannot be drunk until custody moves it into a
hand, and the wondrous voice-range exception (`proximity_exception_confirmed`) composes with the
membership exception for the items whose prose permits distance activation. Items lying in the world
at the scene have no carrier and block nothing. Downtime (no encounter) has no membership gate.
**Follow-up landed (2026-12-07):** the thirteen encounter-taking artifact machines carry the check
through their shared turn guard (`require_encounter_custody`, with `remote_custody_confirmed`
threaded); the delayed-activation machines stay ungated by design (downtime only, no roster — the
in-encounter long activations route to the encounter's own machines); and the use-activated guard
needs no separate gate (its use-position requirement already binds the item to the acting actor's
body).

**Resolved (2026-12-07): the movement-and-travel intake.** MOVEMENT & TRAVEL.txt joins the canon
under the owner's chosen file name (its title line stays verbatim "MOVEMENT AND TRAVEL"): Table:
Light Sources and Illumination, Table: Movement and Distance, Table: Terrain and Overland Movement,
Table: Hampered Movement, Table: Mounts and Vehicles, Table: Carrying Capacity, Table: Carrying
Loads, and the getting-lost Survival rules. The intake deduplication check found none of the seven
tables anywhere in the corpus — the carrying-capacity helper stays a formula helper with no table
anchor to rewire, and no machinery consumes the new file yet (generic sources-manifest intake only).

**Resolved (2026-12-07): the tactical-movement intake and the injury duplicate.** TACTICAL
MOVEMENT.txt joins the canon (the full movement chapter: diagonals, passing through squares, terrain
and obstacles, squeezing, minimum movement, the big-and-little creature rules, and Table: Creature
Size and Scale — COMBAT STATISTICS.txt's short ground-movement section remains in place as the
statistics summary). INJURY AND DEATH.txt and SPECIAL INITIATIVE ACTIONS.txt were already
transcribed; the owner's pasted injury text is a duplicate from another printing, and the owner
ruled the repository version stays canon — the end-of-round stabilization trigger (tools/injury.py's
anchor) and the massive-damage table rule (count after damage reduction and energy resistance,
before temporary hit points) stand.

**Partially resolved (2026-12-07): combat-composition enforcement, slices 1–3.** The encounter
polices the transcribed action economy — swift once per turn (a quickened cast spends it), one
five-foot step per round gated on caller-declared movement, immediate actions on and off the turn,
and once-per-round claims (`claim_round_use` in tools/game_time.py) holding the state Deflect Arrows
and its kin used to trust. The machines now route through `tools/combat_composition.py`: plans spend
their declared actions on the acting actor's turn (Manyshot's standard, Rapid Shot and Whirlwind's
full-round), plain Cleave's once-per-round and its no-five-foot-step-before rule read the round
ledger with Great Cleave unlimited, and deflect/snatch share one ledger claim. The AoO spend ledger
has joined: `record_opportunity_spend` counts spends against the caller-computed allowance
(`opportunity_attack_limit` with the actor's real effects), refuses flat-footed spends before
anything is consumed, and deduplicates movement provocations per opponent per round.
[The composition design](combat-composition-design.md) records the ledger, the anchors, and what
remains open (who threatens whom stays caller-declared; encounter membership mechanics stay deferred
below).

**Resolved (2026-12-07): the exploit-hunt decisions.** F1 — every XP spender now enforces the
character's own ledger (`enforce_xp_payment` in tools/character_advancement.py, the DMG no-delevel
rule shared with the restoration payment); the crafting machines take the creator's effective XP and
character level and record the debit for the caller to commit. Levels already gate on XP through the
advancement machinery. F2 — the epic feat rate bounds every per-take stack (`epic_take_cap`: one
take at 21st and one more every three levels; the DC-118 composition cannot be built). F3 — the
level-21 epic prerequisite was already baked and hard-gating; locking tests added. F4, F5, F6 kept
as recorded; F7 deferred to the combat-clock note above.
