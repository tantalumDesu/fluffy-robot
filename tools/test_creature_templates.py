"""The creature template machinery — layered overrides, lycanthropy, undead.

The recorded design (template-design.md): base creature → persistent template
overrides → active form overrides → temporary effects, derived at read time
and never written onto a build, so removal returns everything and a rebuild
never re-charges. The embedded catalogue is read from dnd-core.json, and the engine fails closed
on every gate it states. Canon: dnd-core.json (`companions.templateCatalogue`), template-design.md.
"""
import unittest

from tools.core_cache import load_core
from tools.creature_templates import (acquire_template, catalogue, clear_active_form,
                                      remove_template, set_active_form,
                                      template_contributions)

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


if __name__ == '__main__':
    unittest.main()
