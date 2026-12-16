"""The creature template machinery — layered overrides, lycanthropy, undead.

The recorded design (template-design.md): base creature → persistent template
overrides → active form overrides → temporary effects, derived at read time
and never written onto a build, so removal returns everything and a rebuild
never re-charges. The embedded catalogue is read from dnd-core.json, and the engine fails closed
on every gate it states. Canon: dnd-core.json (`companions.templateCatalogue`), template-design.md.
"""
import unittest

from tools.core_cache import load_core
from tools.creature_templates import (acquire_template, base_facts_from_race, catalogue,
                                      clear_active_form, derive_creature,
                                      derive_creature_from_race, remove_template,
                                      set_active_form, template_contributions,
                                      templateDerivationCatalog)

CORE = load_core()
HUMANOID = dict(creatureType='humanoid', sizeId='medium', corporeal=True,
                hasSkeletalSystem=True)
WOLF = dict(name='Wolf', sizeId='medium', str=13, dex=15, con=15)


class SkeletonTest(unittest.TestCase):
    """The undead template: explicit removals and sets, the type change."""

    def setUp(self):
        self.state = {}
        acquire_template(CORE, self.state, 'hero', 'skeleton', base_facts=HUMANOID,
                         acquisition_mode='Acquired')
        self.contributions = template_contributions(CORE, self.state, 'hero')

    def test_ability_adjustments_and_explicit_overrides(self):
        self.assertEqual(self.contributions['abilityAdjustments'],
                         [dict(ability='dex', abbr='Dex', amount=2)])
        self.assertEqual(self.contributions['abilityOverrides'], [
            dict(operation='remove', ability='con', entryId='skeleton'),
            dict(operation='remove', ability='int', entryId='skeleton'),
            dict(operation='set', ability='wis', entryId='skeleton', value=10),
            dict(operation='set', ability='cha', entryId='skeleton', value=1)])

    def test_type_change_and_alignment(self):
        self.assertEqual(self.contributions['creatureTypeOverride'],
                         dict(typeId='undead', entryId='skeleton'))
        self.assertEqual(self.contributions['alwaysAlignment']['alignmentId'],
                         'neutral-evil')

    def test_recheck_rules_carry_verbatim(self):
        rules = next(r for r in self.contributions['recheckRules']
                     if r['entryId'] == 'skeleton')['rules']
        self.assertIn('Base Attack Bonus = HD / 2.', rules)
        self.assertIn('Gain Damage Reduction 5 / bludgeoning.', rules)
        self.assertIn('Immune to Cold.', rules)
        self.assertIn('Loses all skills & feats.', rules)

    def test_layers_are_recorded(self):
        self.assertEqual([l['templateId'] for l in self.contributions['layers']],
                         ['skeleton'])

    def test_eligibility_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'other than an undead'):
            acquire_template(CORE, self.state, 'lich', 'skeleton',
                             base_facts=dict(creatureType='undead', sizeId='medium',
                                             corporeal=True, hasSkeletalSystem=True),
                             acquisition_mode='Acquired')
        with self.assertRaisesRegex(ValueError, 'corporeal'):
            acquire_template(CORE, self.state, 'ghost', 'skeleton',
                             base_facts=dict(creatureType='humanoid', sizeId='medium',
                                             corporeal=False, hasSkeletalSystem=True),
                             acquisition_mode='Acquired')
        with self.assertRaisesRegex(ValueError, 'skeletal system'):
            acquire_template(CORE, self.state, 'ooze', 'zombie',
                             base_facts=dict(creatureType='ooze', sizeId='medium',
                                             corporeal=True, hasSkeletalSystem=False),
                             acquisition_mode='Acquired')
        with self.assertRaisesRegex(ValueError, 'base creature\'s facts'):
            acquire_template(CORE, self.state, 'bare', 'zombie',
                             acquisition_mode='Acquired')
        with self.assertRaisesRegex(ValueError, 'not a persistent template'):
            acquire_template(CORE, self.state, 'shape', 'lycanthrope-humanoid-form',
                             base_facts=HUMANOID)


class AcquisitionTest(unittest.TestCase):
    """Acquisition records once; removal keeps the consequences."""

    def test_cost_event_charges_once(self):
        state = {}
        cost = dict(xp=500, note='Necropolitan ritual')
        acquire_template(CORE, state, 'hero', 'skeleton', base_facts=HUMANOID,
                         acquisition_mode='Acquired', cost_event=cost)
        record = state['templatesByActorId']['hero']['acquiredById']['skeleton']
        self.assertEqual(record['costEvent']['xp'], 500)
        with self.assertRaisesRegex(ValueError, 'records once'):
            acquire_template(CORE, state, 'hero', 'skeleton', base_facts=HUMANOID,
                             acquisition_mode='Acquired', cost_event=cost)

    def test_removal_records_consequence_and_allows_reacquire(self):
        state = {}
        acquire_template(CORE, state, 'hero', 'skeleton', base_facts=HUMANOID,
                         acquisition_mode='Acquired')
        cleared = remove_template(CORE, state, 'hero', 'skeleton',
                                  consequence='remove curse restores the original build')
        self.assertEqual(cleared['removedEvents'][-1]['consequence'],
                         'remove curse restores the original build')
        self.assertNotIn('skeleton', cleared['acquiredById'])
        with self.assertRaisesRegex(ValueError, 'no acquired templates'):
            template_contributions(CORE, state, 'hero')
        acquire_template(CORE, state, 'hero', 'skeleton', base_facts=HUMANOID,
                         acquisition_mode='Acquired')
        self.assertEqual(len(state['templatesByActorId']['hero']['removedEvents']), 1)

    def test_unknown_template_refuses(self):
        with self.assertRaisesRegex(ValueError, 'Unknown template'):
            acquire_template(CORE, {}, 'hero', 'not-a-template', base_facts=HUMANOID)


class LycanthropyTest(unittest.TestCase):
    """One form group; the animal and hybrid forms read the base animal."""

    def acquire(self, state, actor='hero', creature_size='medium', animal=None,
                mode='acquired'):
        acquire_template(CORE, state, actor, 'lycanthrope-common',
                         base_facts=dict(creatureType='humanoid', sizeId=creature_size),
                         base_animal_facts=animal or dict(WOLF),
                         acquisition_mode=mode)

    def test_acquisition_modes_and_size_gate(self):
        state = {}
        with self.assertRaisesRegex(ValueError, 'acquisition modes'):
            self.acquire(state, mode=None)
        with self.assertRaisesRegex(ValueError, 'Humanoid or Giant'):
            acquire_template(CORE, state, 'hero', 'lycanthrope-common',
                             base_facts=dict(creatureType='dragon', sizeId='medium'),
                             base_animal_facts=dict(WOLF), acquisition_mode='acquired')
        with self.assertRaisesRegex(ValueError, 'base animal'):
            acquire_template(CORE, state, 'hero', 'lycanthrope-common',
                             base_facts=HUMANOID, acquisition_mode='acquired')
        with self.assertRaisesRegex(ValueError, 'within one size category'):
            self.acquire(state, creature_size='small',
                         animal=dict(name='Bear, Brown', sizeId='large',
                                     str=27, dex=13, con=19))
        state2 = {}
        self.acquire(state2)
        self.assertIn('lycanthrope-common',
                      state2['templatesByActorId']['hero']['acquiredById'])

    def test_one_active_form_per_group(self):
        state = {}
        self.acquire(state)
        set_active_form(CORE, state, 'hero', 'lycanthrope-animal-form')
        set_active_form(CORE, state, 'hero', 'lycanthrope-hybrid-form')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertEqual(contributions['activeFormId'], 'lycanthrope-hybrid-form')
        self.assertEqual(contributions['layers'][-1],
                         dict(layer='activeForm', templateId='lycanthrope-hybrid-form'))
        clear_active_form(CORE, state, 'hero', 'lycanthrope-common')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertIsNone(contributions['activeFormId'])

    def test_animal_and_hybrid_forms_read_the_base_animal(self):
        state = {}
        self.acquire(state)
        set_active_form(CORE, state, 'hero', 'lycanthrope-animal-form')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertEqual(contributions['formPhysicalScores'],
                         dict(scoresFrom='base-animal', baseAnimalName='Wolf',
                              str=13, dex=15, con=15))
        self.assertEqual(contributions['naturalArmorBonus'], 2)
        self.assertEqual(contributions['abilityAdjustments'], [])
        set_active_form(CORE, state, 'hero', 'lycanthrope-humanoid-form')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertNotIn('formPhysicalScores', contributions)
        self.assertEqual(contributions['naturalArmorBonus'], 2)

    def test_lycanthropy_block_carries_the_shared_facts(self):
        state = {}
        self.acquire(state)
        contributions = template_contributions(CORE, state, 'hero')
        self.assertTrue(contributions['lycanthropy']['formsShareOneFormGroup'])
        self.assertEqual(contributions['lycanthropy']['baseAnimalFacts']['name'], 'Wolf')
        rules = contributions['recheckRules'][0]['rules']
        self.assertIn('Gain Low-Light Vision & Scent abilities.', rules)
        self.assertIn('Gain Feat: Iron Will.', rules)

    def test_form_without_the_template_refuses(self):
        with self.assertRaisesRegex(ValueError, 'No acquired template provides'):
            set_active_form(CORE, {}, 'hero', 'lycanthrope-animal-form')


class CompositionTest(unittest.TestCase):
    """Layer composition: LA sums, darkvision takes the greater, never as HD."""

    def test_persistent_layers_compose(self):
        state = {}
        acquire_template(CORE, state, 'hero', 'celestial-creature',
                         base_facts=dict(creatureType='humanoid', sizeId='medium',
                                         corporeal=True, alignment='neutral-good'),
                         acquisition_mode='Inherited')
        acquire_template(CORE, state, 'hero', 'skeleton', base_facts=HUMANOID,
                         acquisition_mode='Acquired')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertEqual(contributions['levelAdjustment'], 2)
        self.assertEqual(contributions['darkvisionFeet'], 60)
        self.assertEqual([l['templateId'] for l in contributions['layers']],
                         ['celestial-creature', 'skeleton'])
        self.assertEqual(contributions['creatureTypeOverride']['typeId'], 'undead')

    def test_level_adjustment_is_never_hit_dice(self):
        state = {}
        acquire_template(CORE, state, 'hero', 'celestial-creature',
                         base_facts=dict(creatureType='humanoid', sizeId='medium',
                                         corporeal=True, alignment='neutral-good'),
                         acquisition_mode='Inherited')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertNotIn('racialHitDice', contributions)

    def test_energy_resistance_merges_by_greater(self):
        state = {}
        acquire_template(CORE, state, 'hero', 'celestial-creature',
                         base_facts=dict(creatureType='humanoid', sizeId='medium',
                                         corporeal=True, alignment='neutral-good'),
                         acquisition_mode='Inherited')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertEqual(contributions['energyResistance'], [])


class DerivationTest(unittest.TestCase):
    """Creature-entry derivation: templates as a creature-generation layer.

    Cross-checks: the CR-ranked monster-list rows these derivations close —
    'Celestial lion 4', 'Zombie, umber hulk 5', 'Fiendish dire rat 1/2' (CR
    band +0 at 1 HD), and 'Half-dragon celestial lammasu 11' (8 +1 celestial
    +2 half-dragon). Rule source: the Monster Manual template chapters carried
    verbatim in companions.monsterFamiliesById.
    """

    @classmethod
    def setUpClass(cls):
        companions = CORE['companions']
        cls.umber_hulk = companions['monstersById']['umber-hulk']
        cls.rat_dire = companions['creaturesById']['rat-dire']
        cls.lion = companions['creaturesById']['lion']
        cls.lammasu = companions['monstersById']['lammasu']

    def test_zombie_umber_hulk(self):
        record = derive_creature(self.umber_hulk, 'zombie')
        self.assertEqual(record['name'], 'Zombie, Umber Hulk')
        self.assertEqual(record['id'], 'zombie-umber-hulk')
        self.assertTrue(record['derived'])
        # 8 racial HD doubled to 16, raised to d12; class HD (none) dropped.
        self.assertEqual(record['hitDiceText'], '16d12')
        self.assertEqual(record['hitDice']['count'], 16)
        self.assertEqual(record['hitDice']['sides'], 12)
        self.assertEqual(record['typeAfterTemplate'], 'undead')
        scores = record['abilityScoresAfter']
        self.assertEqual(scores['str'], 25)   # 23 + 2
        self.assertEqual(scores['dex'], 11)   # 13 - 2
        self.assertEqual(scores['wis'], 10)
        self.assertEqual(scores['cha'], 1)
        self.assertNotIn('con', scores)
        self.assertNotIn('int', scores)
        self.assertEqual(record['addedAttacks'],
                         [dict(name='Slam', damageDice='1d8')])   # Large slam
        self.assertEqual(record['naturalArmorBonusChange'], 3)    # Large +3
        self.assertEqual(record['naturalArmorAfter'], 11)         # 8 + 3
        self.assertIn('Damage Reduction 5/Slashing.', record['addedSpecialQualities'])
        self.assertEqual(record['challengeRating'], '5')  # 16 HD → 15-16 band
        self.assertEqual(record['alignmentAfter'], 'Always neutral evil.')
        self.assertIsNone(record['levelAdjustment'])
        self.assertIn('Toughness', record['feats'])
        self.assertIn('Base attack bonus = 1/2 Hit Dice.', record['recheckRules'])
        self.assertEqual(record['ruleSource'],
                         dict(file='MONSTER MANUAL TUVWXYZ.txt', line=1165))

    def test_skeleton_umber_hulk_keeps_hd_count(self):
        record = derive_creature(self.umber_hulk, 'skeleton')
        self.assertEqual(record['hitDiceText'], '8d12')  # no doubling
        self.assertEqual(record['addedAttacks'],
                         [dict(name='Claw', count=1, damageDice='1d6',
                               note='One claw per hand; full attack uses each.')])
        self.assertEqual(record['naturalArmorAfter'], 2)  # set to Large +2
        self.assertEqual(record['abilityScoresAfter']['dex'], 15)
        self.assertIn('Immunity to Cold (Ex).', record['addedSpecialQualities'])
        self.assertIn('Damage Reduction 5/Bludgeoning.', record['addedSpecialQualities'])
        self.assertEqual(record['challengeRating'], '4')  # 8-9 HD band

    def test_fiendish_dire_rat(self):
        record = derive_creature(self.rat_dire, 'fiendish-creature',
                                 name='Fiendish Dire Rat')
        self.assertEqual(record['id'], 'fiendish-dire-rat')
        self.assertEqual(record['typeAfterTemplate'], 'magical-beast')
        self.assertEqual(record['hitDiceText'], '1d8+1')  # not recalculated
        self.assertEqual(record['abilityScoresAfter']['int'], 3)  # Int floor
        self.assertEqual(record['challengeRating'], '0.33')  # +0 at 1 HD
        self.assertEqual(record['levelAdjustment'], 2)
        self.assertIn('Smite Good (Su)', record['addedSpecialAttacks'][0])
        self.assertIn('Resistance to cold and fire (5 at 1-7 HD',
                      ' '.join(record['addedSpecialQualities']))
        self.assertIn('Spell resistance equal to HD + 5 (maximum 25).',
                      record['addedSpecialQualities'])
        self.assertEqual(record['templateType'], 'inherited')

    def test_celestial_lion_matches_list_cr(self):
        record = derive_creature(self.lion, 'celestial-creature')
        self.assertEqual(record['name'], 'Celestial Lion')
        self.assertEqual(record['challengeRating'], '4')  # CR 3 +1 at 5 HD
        self.assertEqual(record['typeAfterTemplate'], 'magical-beast')
        self.assertIn('Smite Evil (Su)', record['addedSpecialAttacks'][0])
        self.assertIn('Resistance to acid, cold, and electricity (5 at 1-7 HD',
                      ' '.join(record['addedSpecialQualities']))

    def test_half_dragon_celestial_lammasu_stacks(self):
        celestial = derive_creature(self.lammasu, 'celestial-creature')
        record = derive_creature(celestial, 'half-dragon', dragonVariety='silver')
        self.assertEqual(record['name'], 'Half-Dragon Celestial Lammasu')
        self.assertEqual(record['challengeRating'], '11')  # 8 +1 +2
        self.assertEqual(record['hitDiceText'], '7d12+21')  # d10 → d12
        self.assertEqual(record['typeAfterTemplate'], 'dragon')
        scores = record['abilityScoresAfter']
        self.assertEqual((scores['str'], scores['con'], scores['int'], scores['cha']),
                         (31, 19, 18, 16))
        self.assertEqual(record['dragonVariety'], 'silver')
        breath = ' '.join(record['addedSpecialAttacks'])
        self.assertIn('30-foot cone of cold', breath)
        self.assertIn('6d8', breath)
        self.assertEqual(record['levelAdjustment'], 3)
        self.assertEqual(record['baseCreature']['name'], 'Celestial Lammasu')

    def test_base_record_is_never_mutated(self):
        import copy
        pristine = copy.deepcopy(self.umber_hulk)
        derive_creature(self.umber_hulk, 'zombie')
        self.assertEqual(self.umber_hulk, pristine)

    def test_race_derivation_half_dragon(self):
        record = derive_creature_from_race('human', 'half-dragon',
                                           dragonVariety='red')
        self.assertEqual(record['baseKind'], 'race')
        self.assertEqual(record['baseRace']['id'], 'human')
        self.assertEqual(record['typeAfterTemplate'], 'dragon')
        self.assertEqual(record['levelAdjustment'], 3)  # race 0 + template 3
        self.assertEqual(record['abilityAdjustments'],
                         [dict(ability='cha', amount=2), dict(ability='con', amount=2),
                          dict(ability='int', amount=2), dict(ability='str', amount=8)])
        self.assertIn('30-foot cone of fire',
                      ' '.join(record['addedSpecialAttacks']))

    def test_race_derivation_zombie_mindless(self):
        record = derive_creature_from_race('human', 'zombie')
        self.assertEqual(record['typeAfterTemplate'], 'undead')
        self.assertEqual(record['levelAdjustment'], '—')
        operations = {(o['operation'], o['ability']) for o in record['abilityOverrides']}
        self.assertEqual(operations, {('remove', 'con'), ('remove', 'int'),
                                      ('set', 'wis'), ('set', 'cha')})

    def test_race_base_facts_feed_the_actor_engine(self):
        facts = base_facts_from_race('human')
        self.assertEqual(facts['creatureType'], 'humanoid')
        state = {}
        acquire_template(CORE, state, 'hero', 'zombie',
                         base_facts=facts, acquisition_mode='Acquired')
        contributions = template_contributions(CORE, state, 'hero')
        self.assertEqual(contributions['creatureTypeOverride']['typeId'], 'undead')

    def test_derivation_fails_closed(self):
        zombie = derive_creature(self.umber_hulk, 'zombie')
        with self.assertRaisesRegex(ValueError, 'does not apply to undead'):
            derive_creature(zombie, 'zombie')
        with self.assertRaisesRegex(ValueError, 'dragonVariety'):
            derive_creature(self.lammasu, 'half-dragon')
        with self.assertRaisesRegex(ValueError, 'does not apply to good'):
            derive_creature(self.rat_dire, 'fiendish-creature',
                            baseAlignmentAxis='good')
        weak = dict(self.rat_dire, name='Weak beast',
                    abilityScores=dict(str=10, dex=10, con=10, int=2, wis=10, cha=10))
        with self.assertRaisesRegex(ValueError, 'Intelligence 4 or higher'):
            derive_creature(weak, 'half-celestial')
        with self.assertRaisesRegex(ValueError, 'No derivation rules'):
            derive_creature(self.rat_dire, 'not-a-template')


class UndeadAndLycanthropeDerivationTest(unittest.TestCase):
    """The remaining 'creating a ...' templates fully typed. Cross-checks: the
    CR-ranked list rows 'Ghost, 5th-level human fighter 7', 'Vampire, 5th-level
    human fighter 7', 'Lich, 11th-level human wizard 13', 'Vampire, half-elf
    Mnk 9/Shd 4 15', 'Wererat (lycanthrope) 2'."""

    @classmethod
    def setUpClass(cls):
        cls.fighter5 = dict(id='human-fighter-5', name='5th-level human fighter',
                            sizeId='medium', classification='Medium Humanoid',
                            hitDiceText='5d10+5 (32 hp)', challengeRating=5,
                            abilityScores=dict(str=15, dex=13, con=12, int=10,
                                               wis=12, cha=14))
        cls.monk9shd4 = dict(id='half-elf-mnk9-shd4',
                             name='half-elf Mnk 9/Shd 4', sizeId='medium',
                             classification='Medium Humanoid',
                             hitDiceText='13d8+13 (71 hp)', challengeRating=13,
                             abilityScores=dict(str=12, dex=16, con=12, int=10,
                                                wis=14, cha=10))
        cls.wizard11 = dict(id='human-wizard-11', name='11th-level human wizard',
                            sizeId='medium', classification='Medium Humanoid',
                            hitDiceText='11d4+11 (38 hp)', challengeRating=11,
                            abilityScores=dict(str=10, dex=12, con=12, int=16,
                                               wis=12, cha=10))

    def test_ghost_matches_list_cr(self):
        record = derive_creature(self.fighter5, 'ghost')
        self.assertEqual(record['challengeRating'], '7')  # 5 +2
        self.assertEqual(record['hitDiceText'], '5d12+5')  # d12s, class levels kept
        self.assertEqual(record['abilityScoresAfter']['cha'], 18)  # +4
        self.assertNotIn('con', record['abilityScoresAfter'])
        self.assertEqual(record['typeSubtypeAfter'], 'incorporeal')
        self.assertEqual(record['levelAdjustment'], 5)
        self.assertIn('Rejuvenation (Su)', ' '.join(record['addedSpecialQualities']))

    def test_lich_matches_list_cr(self):
        record = derive_creature(self.wizard11, 'lich')
        self.assertEqual(record['challengeRating'], '13')  # 11 +2
        self.assertEqual(record['levelAdjustment'], 4)
        self.assertEqual(record['naturalArmorAfter'], 5)  # +5 or base, better
        self.assertIn('Paralyzing Touch (Su)',
                      ' '.join(record['addedSpecialAttacks']))
        self.assertIn('15/bludgeoning and magic',
                      ' '.join(record['addedSpecialQualities']))

    def test_vampire_matches_list_crs(self):
        record = derive_creature(self.fighter5, 'vampire')
        self.assertEqual(record['challengeRating'], '7')  # 5 +2
        self.assertEqual(record['levelAdjustment'], 8)
        self.assertEqual(record['abilityScoresAfter']['str'], 21)  # 15 +6
        self.assertEqual(record['addedAttacks'],
                         [dict(name='Slam', damageDice='1d6')])  # Medium
        elite = derive_creature(self.monk9shd4, 'vampire')
        self.assertEqual(elite['challengeRating'], '15')  # 13 +2 (Mnk9/Shd4 row)
        self.assertIn('Energy Drain (Su)', ' '.join(elite['addedSpecialAttacks']))

    def test_lycanthrope_variants_and_animal_hd(self):
        core = load_core()
        wolf = core['companions']['creaturesById']['wolf']
        base = dict(id='human-warrior-1', name='Human warrior', sizeId='medium',
                    classification='Medium Humanoid', hitDiceText='1d8+2 (6 hp)',
                    challengeRating='1/2',
                    abilityScores=dict(str=13, dex=12, con=12, int=10, wis=10, cha=8))
        natural = derive_creature(base, 'lycanthrope-common', base_animal=wolf,
                                  variant='natural')
        self.assertEqual(natural['hitDiceText'], '3d8+2')  # 1 +2 animal HD
        self.assertEqual(natural['challengeRating'], '5/2')  # 1/2 +2 (1 HD animal)
        self.assertEqual(natural['levelAdjustment'], 3)
        self.assertEqual(natural['addedAttacks'][0]['damageDice'], '1d4')  # Medium claw
        self.assertEqual(natural['addedAttacks'][1]['damageDice'], '1d6')  # Medium bite
        self.assertEqual(natural['animalFormAbilityModifiers'],
                         dict(str=1, dex=2, con=2))
        afflicted = derive_creature(base, 'lycanthrope-common', base_animal=wolf,
                                    variant='afflicted')
        self.assertEqual(afflicted['levelAdjustment'], 2)

    def test_lycanthrope_gates_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'base animal'):
            derive_creature(self.fighter5, 'lycanthrope-common')
        core = load_core()
        wolf = core['companions']['creaturesById']['wolf']
        with self.assertRaisesRegex(ValueError, 'variant'):
            derive_creature(self.fighter5, 'lycanthrope-common', base_animal=wolf)

    def test_the_vampire_keeps_the_list_row_names_addressable(self):
        # The derivation naming is the pattern output; list-form aliases are
        # the caller's choice (name=), never baked into the engine.
        record = derive_creature(self.fighter5, 'vampire',
                                 name='Vampire, 5th-level human fighter')
        self.assertEqual(record['id'], 'vampire-5th-level-human-fighter')


class TemplateDerivationCatalogTest(unittest.TestCase):
    """companions.templateDerivationById ships the typed rules for every
    'creating a ...' template so character and encounter engines derive at
    will - nothing is pre-generated (engine-first)."""

    @classmethod
    def setUpClass(cls):
        cls.catalog = CORE['companions']['templateDerivationById']

    def test_all_eleven_templates_are_typed(self):
        self.assertEqual(sorted(self.catalog), [
            'celestial-creature', 'fiendish-creature', 'ghost', 'half-celestial',
            'half-dragon', 'half-fiend', 'lich', 'lycanthrope-common', 'skeleton',
            'vampire', 'zombie'])
        for record in self.catalog.values():
            self.assertIn('ruleSource', record, record['id'])
            self.assertIn('crRule', record, record['id'])

    def test_nothing_is_pre_generated(self):
        self.assertNotIn('templatedCreaturesById', CORE['companions'])

    def test_character_side_blocks_are_typed(self):
        expected = {'half-celestial', 'half-fiend', 'lich', 'vampire',
                    'lycanthrope-common'}
        carried = {key for key, record in self.catalog.items()
                   if 'asCharacters' in record}
        self.assertEqual(carried, expected)
        self.assertIn('+2 (afflicted) or +3',
                      self.catalog['lycanthrope-common']['asCharacters']
                      ['levelAdjustmentRule'])

    def test_derivation_rules_are_json_safe(self):
        import json
        json.dumps(self.catalog)  # no tuples or Fractions leak into the core


if __name__ == '__main__':
    unittest.main()
