"""SRD carrying-capacity derivation from Strength, size, and limb class.

The custody saddlebags rule needs a creature's carrying capacity. Most
mount-flagged creatures' sources print no capacity prose, but the SRD fully
specifies the derivation (Basic Rules: Carrying, Movement, and Exploration —
Table: Carrying Capacity, Bigger and Smaller Creatures, Tremendous Strength;
Monsters Intro: Strength):

- Table: Carrying Capacity maps Strength 1-29 to light/medium/heavy loads for
  a Medium biped. The heavy column is authoritative; light and medium are its
  thirds (the official rows are exactly floor-aware thirds of heavy).
- Bigger and Smaller Creatures: bipedal size multipliers (Large x2, Huge x4,
  ...; Small x3/4, Tiny x1/2, ...) and separate quadruped multipliers
  (Medium x1-1/2, Large x3, Huge x6, ...). Monsters Intro: "Any creature with
  four or more motive limbs can carry a load as a quadruped, even if it does
  not necessarily use all the limbs at once."
- Tremendous Strength: above 29, take the 20-29 row with the same ones digit
  and multiply by 4 per ten points above it.

Validation against every capacity line the SRD mirror prints: the equids,
camel, riding dog, and the Large Str-18 fliers (griffon, hippogriff, pegasus,
giant eagle, giant owl, nightmare — wings are motive limbs) all derive
exactly; drag is exactly five times heavy on every entry that prints it. The
official data deviates from its own rules in four recorded places (see
PROSE_QUIRK_EXCEPTIONS and PROSE_DEVIA), and this module's derived values are
engine extras, not transcriptions: prose keeps precedence and the mount audit
re-derives every derived record, fail closed.
"""
import math

HEAVY_LOAD_LB = {1: 10, 2: 20, 3: 30, 4: 40, 5: 50, 6: 60, 7: 70, 8: 80, 9: 90,
                 10: 100, 11: 115, 12: 130, 13: 150, 14: 175, 15: 200, 16: 230,
                 17: 260, 18: 300, 19: 350, 20: 400, 21: 460, 22: 520, 23: 600,
                 24: 700, 25: 800, 26: 920, 27: 1040, 28: 1200, 29: 1400}

BIPED_SIZE_MULTIPLIERS = {'fine': 1 / 8, 'diminutive': 1 / 4, 'tiny': 1 / 2,
                          'small': 3 / 4, 'medium': 1, 'large': 2, 'huge': 4,
                          'gargantuan': 8, 'colossal': 16}
QUADRUPED_SIZE_MULTIPLIERS = {'fine': 1 / 4, 'diminutive': 1 / 2, 'tiny': 3 / 4,
                              'small': 1, 'medium': 1.5, 'large': 3, 'huge': 6,
                              'gargantuan': 12, 'colossal': 24}

CONVENTION = ('heavy = Table heavy x quadruped-or-biped size multiplier; '
              'light = heavy/3 and medium = 2*heavy/3, rounded half-up '
              '(official rows are the table thirds, e.g. Str 15 -> 200 gives '
              '66-67/133-134; max-based thirds reproduce every official row); '
              'drag = 5 x heavy')


def heavy_load_lb(strength):
    """Table heavy load, including the Tremendous Strength rule above 29."""
    if strength in HEAVY_LOAD_LB:
        return HEAVY_LOAD_LB[strength]
    if strength < 1:
        raise ValueError(f'Strength below 1 has no carrying-capacity row: {strength}')
    base = 20 + strength % 10
    return HEAVY_LOAD_LB[base] * 4 ** ((strength - base) // 10)


def derive(strength, size_id, limb_class):
    """(light, medium, heavy) in pounds under the max-based thirds convention."""
    multipliers = {'quadruped': QUADRUPED_SIZE_MULTIPLIERS,
                   'biped': BIPED_SIZE_MULTIPLIERS}[limb_class]
    if size_id not in multipliers:
        raise ValueError(f'Unknown size for carrying capacity: {size_id}')
    heavy = math.floor(heavy_load_lb(strength) * multipliers[size_id] + 0.5)
    light = math.floor(heavy / 3 + 0.5)
    medium = math.floor(2 * heavy / 3 + 0.5)
    return light, medium, heavy


def derived_capacity(definition_id, ability_scores, size_id, limb_class, limb_reason):
    """A typed carryingCapacity record marked as an engine-side derivation."""
    strength = ability_scores['str']
    light, medium, heavy = derive(strength, size_id, limb_class)
    return dict(lightLb=light, mediumLb=medium, heavyLb=heavy, dragLb=5 * heavy,
                derived=dict(ruleStrength=strength, sizeId=size_id, limbClass=limb_class,
                             limbReason=limb_reason, convention=CONVENTION,
                             reference='SRD Table: Carrying Capacity; Bigger and '
                                       'Smaller Creatures; Tremendous Strength'))


# Creatures whose sources print no capacity prose, with their limb class under
# the "four or more motive limbs" rule. Judgment calls carry their reasons;
# the bake fails closed if this table drifts from the flagged set, and the
# mount audit re-derives every record built from it.
QUADRUPED_NOTES = {
    'camel': 'official prose prints exactly the quadruped derivation (300/900 at Str 18 Large)',
    'dog-riding': 'official prose prints exactly the quadruped derivation (300 heavy at Str 15 Medium)',
    'ape': 'four motive limbs (arms + legs) satisfy the four-or-more rule',
    'ape-dire': 'four motive limbs (arms + legs) satisfy the four-or-more rule',
    'badger': 'four legs', 'badger-dire': 'four legs',
    'bat-dire': 'wings + hind limbs = four motive limbs',
    'bear-black': 'four legs', 'bear-brown': 'four legs',
    'bear-dire': 'four legs', 'bear-polar': 'four legs',
    'bison': 'four legs',
    'boar': 'four legs', 'boar-dire': 'four legs',
    'celestial-charger': 'horse-form celestial mount (heavy warhorse shape) — four legs',
    'cheetah': 'four legs',
    'crocodile': 'four legs', 'crocodile-giant': 'four legs',
    'dog': 'four legs',
    'dinosaur-elasmosaurus': 'four flippers are four motive limbs (judgment call)',
    'dinosaur-triceratops': 'four legs',
    'eagle': 'wings + hind limbs = four motive limbs (the giant eagle prints exactly the quadruped numbers)',
    'elephant': 'four legs; Str 30 exercises the Tremendous Strength rule',
    'hawk': 'wings + hind limbs = four motive limbs',
    'leopard': 'four legs', 'lion': 'four legs', 'lion-dire': 'four legs',
    'lizard-monitor': 'four legs',
    'monstrous-spider-large': 'eight legs',
    'octopus-giant': 'eight motive arms satisfy the four-or-more rule (judgment call)',
    'owl': 'wings + hind limbs = four motive limbs (the giant owl prints exactly the quadruped numbers)',
    'rat-dire': 'four legs',
    'rhinoceros': 'four legs',
    'squid': 'eight motive arms + two tentacles satisfy the four-or-more rule (judgment call)',
    'squid-giant': 'eight motive arms + two tentacles satisfy the four-or-more rule (judgment call)',
    'tiger': 'four legs', 'tiger-dire': 'four legs',
    'unicorn': 'horse-form — four legs',
    'weasel-dire': 'four legs',
    'winter-wolf': 'wolf-form quadruped',
    'wolf': 'four legs', 'wolf-dire': 'four legs',
    'wolverine': 'four legs', 'wolverine-dire': 'four legs',
    'worg': 'wolf-form quadruped',
}
BIPED_NOTES = {
    'dinosaur-deinonychus': 'theropod biped — two motive limbs (judgment call)',
    'dinosaur-megaraptor': 'theropod biped — two motive limbs (judgment call)',
    'dinosaur-tyrannosaurus': 'theropod biped — two motive limbs (judgment call)',
    'porpoise': 'fins and flukes are not motive limbs for load purposes (judgment call)',
    'shark-dire': 'fins are not motive limbs for load purposes (judgment call)',
    'shark-huge': 'fins are not motive limbs for load purposes (judgment call)',
    'shark-large': 'fins are not motive limbs for load purposes (judgment call)',
    'shark-medium': 'fins are not motive limbs for load purposes (judgment call)',
    'snake-constrictor': 'no limbs — the biped table applies',
    'snake-giant-constrictor': 'no limbs — the biped table applies',
    'snake-viper-huge': 'no limbs — the biped table applies',
    'snake-viper-large': 'no limbs — the biped table applies',
    'snake-viper-medium': 'no limbs — the biped table applies',
    'snake-viper-small': 'no limbs — the biped table applies',
    'whale-orca': 'fins and flukes are not motive limbs for load purposes (judgment call)',
}
LIMB_CLASS = {creature_id: ('quadruped', reason) for creature_id, reason in QUADRUPED_NOTES.items()}
LIMB_CLASS.update({creature_id: ('biped', reason) for creature_id, reason in BIPED_NOTES.items()})

# Limb classes for the prose-typed creatures (all quadrupeds: equids, ox,
# camel-shaped riding stock, and the winged Large fliers whose official prose
# derives exactly). The mount audit cross-checks prose against the derivation
# through these.
PROSE_LIMB_CLASS = {creature_id: 'quadruped' for creature_id in (
    'donkey', 'mule', 'ox', 'horse-light', 'horse-heavy', 'pony', 'warpony',
    'warhorse-light', 'warhorse-heavy', 'eagle-giant', 'owl-giant', 'griffon',
    'pegasus', 'howler', 'hippogriff')}

# Official printed capacity lines that do not follow the derivation from the
# entry's own stat block. The mount audit records these as prose-vs-rules
# quirks instead of contradictions; the transcribed prose stands.
PROSE_QUIRK_EXCEPTIONS = {
    'horse-heavy': "the official heavy-horse entry is Str 16 but prints the Str-15 row (200/400/600); the sheet prose stands",
    'horse-light': "the official light-horse entry is Str 14 but prints the Str-13 row (150/300/450); the sheet prose stands",
}
# Official deviations outside our corpus, recorded for the DM's reference.
PROSE_DEVIA = {
    'spider-eater': 'official prose uses the biped Large x2 multiplier (306/920 at Str 21) despite six wings',
    'cauchemar': 'official prose uses the biped Huge x4 multiplier (612/1840 at Str 21) despite horse form',
    'chimera': 'official prose light/medium are 348/699 — one below the max-based thirds (350/700)',
    'dragonne': 'official prose light/medium are 348/699 — one below the max-based thirds (350/700)',
}
