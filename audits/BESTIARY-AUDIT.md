# Bestiary audit — monster entries, player races, and creature templates

Audit date 2026-12-14. Scope: the three creature-facing surfaces of the core —
`companions.monstersById` and its sibling collections (479 monster entries plus undead, vermin, fey,
outsider, summon, and animal records), `progression.races` (36 player-race records, including the
bestiary "as characters" intake), and `companions.templateCatalogue.templatesById` (183 creature
templates, with the DM and summon template lists). Method: re-derive every typed stat line from the
derived combat arithmetic, bridge every typed number to the record's own canon text, and compare
every overlapping record across collections. The bestiary's intake rule stands: published figures
are preserved verbatim, and a figure is corrected only where the corpus itself proves a
transcription slip.

## Findings fixed (canon-corrected transcription slips)

**Zombie Hit Dice typos** (`MONSTER MANUAL TUVWXYZ.txt`). The zombie tables' two largest entries
read `12d8+3 (81 hp)` (Minotaur Zombie) and `20d8+3 (133 hp)` (Gray Render Zombie). Three in-corpus
proofs converge on `d12`: the zombie template rule ("double the number of Hit Dice left, and raise
them to d12s", `MONSTER MANUAL TUVWXYZ.txt`), the hp figures themselves (12d12+3 = 81 and 20d12+3 =
133 exactly), and the sibling columns (6d12+3, 8d12+3, 14d12+3). Both cells corrected to `12d12+3`
and `20d12+3`; the rebuilt records now close the grapple arithmetic exactly (+15 = 6+5+4, +21 =
10+7+4).

**Polar bear copy slip** (`ALTERNATIVE ANIMAL COMPANIONS.txt`). The "Bear, Polar" companion entry
carried the "Bear, Brown" block verbatim (6d8+24 (51 hp), +4/+16, claw +11, saves +9/+6/+3). The
corpus disproves that block three ways: the same creature's canonical block in `ANIMALS.txt` (8d8+32
(68 hp), +6/+18, claw +13, bite +8, saves +10/+7/+3, swim 30 ft., cold plains), the doc's own
companion tiering (polar bear 10th-level vs brown bear 7th — a strictly stronger bear), and the
shared brown-bear-shaped fields (abilities identical, attacks scaled by HD). The polar entry now
carries the canonical block in the doc's own format.

## Stat-line arithmetic (479 monster entries)

Every stat block is re-derived: initiative = Dexterity modifier (+4 with Improved Initiative);
grapple = base attack + Strength modifier + size modifier; the armor class total = 10 + its
component list (leading or trailing values); the touch line = total minus armor, shield, and natural
armor (the corpus's own rule, `COMBAT STATISTICS.txt`); the flat-footed line = total minus the
Dexterity bonus and dodge; hit points = the printed parenthetical (typed fidelity) and the hit-dice
average (multi-part sums, fractional dice, Con-modifier bonuses such as the swarm `9d8–9` lines).
Results: **component sums 479/479 exact**; **hp fidelity 479/479 exact**; and the remaining lines
exact except the pinned published figures below. Each pin is the figure the source prints; the typed
record is faithful to it.

| Line           | Deviating published figures                                                                                                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Initiative     | mohrg +9 (Dex 19 + Improved Initiative implies +8)                                                                                                                                                |
| Grapple        | choker +5, barbed devil (hamatula) +22, black pudding +18, iron golem +28, nightcrawler +45, nightwalker +34, nightwing +28, werewolf lord (hybrid) +27                                           |
| Touch AC       | ghast 12, bat swarm 14, vargouille 11                                                                                                                                                             |
| Flat-footed AC | bat swarm 12, elite vampire 32, girallon 15, grig 16, mimic 15, mohrg 14, spectre 13, titan 38, truly horrid umber hulk 24                                                                        |
| Hit points     | gorgon 85, rat swarm 13, sample half-celestial 90, sample half-dragon 43, sample half-fiend 49, celestial charger 155, frost giant jarl 231, harpy archer 103, troll hunter 130, elite vampire 90 |

Notes on the patterns the corpus itself documents:

- The choker's +4 grapple is a documented convention, not an anomaly: "Chokers receive a +4 racial
  bonus on grapple checks, which is already included in the statistics block"
  (`MONSTER MANUAL B.txt`). The hamatula (+4) and black pudding (+4) deltas match that pattern; the
  nightshade trio (+2), iron golem (+1), and werewolf lord (−2) have no in-corpus explanation.
- The swarm entries self-document their hit-dice convention: `9d8–9 (31 hp)` and `6d8–6 (21 hp)` are
  Con 8 (−1 per die) arithmetic; the rat swarm's `4d8 (13 hp)` stands alone against its Con 10.
- The gorgon's `8d10+40 (85 hp)` disagrees with the corpus's own animated-object table, which prints
  84 for the same dice; both figures are transcribed as printed.
- Multi-part lines (`14d8+84 plus 8d10+48`, `1d8+1 plus 6d8+30`) sum their parts correctly except
  the pinned entries above.

## Player races (36 records)

Every typed trait number is bridged to the trait's own quoted text (dash, thousands, and word-number
folded): 540 of 540 numbers land, the eight residue pins being `perClassLevel` coefficients of the
phrase "class levels" ("spell resistance equal to 13 + class levels" = +1 per level; the ogre mage's
constant "spell resistance 19" = 0). `own` equals `effective` for every race without inheritance,
and the drow — the one inheriting race — composes correctly (elf adjustments + own, elf speed where
own omits one). The builder's provenance markers (`reviewFlags` such as
`levelAdjustmentFromStatBlock`) are preserved as recorded boundaries, not gaps.

## Creature templates (183 records)

Every `stats.parsed` number appears in the template's own `stats.raw` lines (586 of 586). Lines the
normalizer deliberately does not type stay in `stats.unparsed` and surface verbatim;
`normalize_templates --check` gates that split already.

## Cross-collection consistency

103 creature names overlap two or more of the eight collections. After shape normalization (dict AC
totals vs scalar copies, integer vs elaborated LA strings such as
`"+4 (+6 with irresistible dance)"`, `1/2` vs `½` renderings), one content conflict existed — the
polar bear hit dice — and it is fixed above. The collection-specific record shapes are deliberate:
the bestiary collections carry full stat blocks, the summon/vermin/fey/outsider families carry their
own sectional summaries.

## Open source questions

The pinned stat-line anomalies are listed in
[pending-rules.md](../docs/pending-rules.md#stat-line-arithmetic-anomalies) for source confirmation.
None is edited: the corpus preserves what the source prints.

## Limits

Specialized payload fields (`specialAttackMechanics`, shared-trait records, family section prose)
were inventoried but not adjudicated; semantic model choices (roles, advancement text, `reviewFlags`
boundaries) are outside this pass. The touch and flat-footed derivations apply the corpus's stated
rules to the component strings; a component format the tokenizer does not know fails closed rather
than guessing.

## Verification

`tools/test_monster_arithmetic.py` (7 tests) pins the deviation sets exactly — a changed typed
figure, a corrected source figure, or a new transcription moves the deviation set and fails;
`tools/test_bestiary_bridges.py` (4 tests) bridges race trait mechanics, race inheritance
composition, and template parsed stats to their canon text. `python3 tools/verify.py` passes: 2,822
tests.
