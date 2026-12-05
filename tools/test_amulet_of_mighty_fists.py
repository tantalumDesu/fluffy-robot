import json
import unittest

from tools.derived_stats import derive_sheet
from tools.item_custody import add_item, equip_item, new_inventory, unequip_item
from tools.level_history import replay_level_history
from tools.core_cache import load_core
from tools.organize_core import PATH

CORE = load_core()


class AmuletOfMightyFistsTest(unittest.TestCase):
    """Enhancement on natural weapons and unarmed strikes (audit gap 5)."""

    @classmethod
    def setUpClass(cls):
        cls.core = CORE
        cls.history = replay_level_history(CORE, ['druid'] * 6)
        cls.scores = dict(str=16, dex=14, con=14, int=10, wis=16, cha=8)

    CLAWS = (dict(kind='natural-weapon', naturalAttackId='claw', name='Claw', count=2,
                  damageDice='1d6', damageType='Slashing'),
             dict(kind='natural-weapon', naturalAttackId='bite', name='Bite', count=1,
                  damageDice='1d8', damageType='Bludgeoning/Piercing/Slashing'))
    SINGLE = (dict(kind='natural-weapon', naturalAttackId='claw', name='Claw', count=2,
                   damageDice='1d6', damageType='Slashing'),)

    def sheet(self, state, *, natural_attacks=(), actor_state=None):
        return derive_sheet(self.core, self.history, 'human', self.scores, inventory_state=state,
                            actor_id='hero', natural_attacks=natural_attacks,
                            active_effects=actor_state['_pairs'] if actor_state else ())

    def worn_amulet(self, bonus=1):
        state, key = add_item(self.core, new_inventory(), f'magic:wondrous:amulet-of-mighty-fists-{bonus}',
                              dict(kind='carrier', actorId='hero'), owner_id='hero')
        return equip_item(self.core, state, 'hero', key, slotId='throat'), key

    def test_natural_attacks_gain_the_enhancement(self):
        claws = self.CLAWS
        bare = self.sheet(new_inventory(), natural_attacks=claws)
        worn, key = self.worn_amulet()
        sheet = self.sheet(worn, natural_attacks=claws)
        self.assertEqual([a.get('enhancement', 0) for a in bare['naturalWeapons']], [0, 0])
        self.assertEqual([a['enhancement'] for a in sheet['naturalWeapons']], [1, 1])
        for a in sheet['naturalWeapons']:
            self.assertEqual(a['enhancement'], 1)
            self.assertEqual(a['damageBonus'], 1)
        self.assertEqual(self.sheet(unequip_item(worn, 'hero', key),
                                    natural_attacks=claws)['naturalWeapons'][0].get('enhancement'), None)

    def test_tier_five_is_the_ceiling_and_tiers_never_stack(self):
        claws = self.SINGLE
        worn_five, _ = self.worn_amulet(5)
        sheet = self.sheet(worn_five, natural_attacks=claws)
        self.assertEqual(sheet['naturalWeapons'][0]['enhancement'], 5)
        # Two amulets: only one fits the throat slot, so the highest-worn rule
        # is the slot rule.
        state, one = self.worn_amulet(2)
        state, five = add_item(self.core, state, 'magic:wondrous:amulet-of-mighty-fists-5',
                               dict(kind='carrier', actorId='hero'), owner_id='hero')
        one_worn = equip_item(self.core, state, 'hero', one, slotId='throat')
        with self.assertRaisesRegex(ValueError, 'already occupied'):
            equip_item(self.core, one_worn, 'hero', five, slotId='throat')

    def test_unarmed_strikes_gain_the_enhancement_and_magic_tag(self):
        worn, _ = self.worn_amulet(2)
        sheet = self.sheet(worn)
        bare = self.sheet(new_inventory())
        unarmed_bare = next(l for l in bare['attacks'] if l['itemId'] == 'weapon:unarmed-strike')
        unarmed = next(l for l in sheet['attacks'] if l['itemId'] == 'weapon:unarmed-strike')
        self.assertEqual(unarmed['attackBonus'] - unarmed_bare['attackBonus'], 2)
        self.assertEqual(unarmed['weaponDamageModifier'] - unarmed_bare['weaponDamageModifier'], 2)
        self.assertIn('magic', unarmed['damageBypassTags'])
        self.assertNotIn('magic', unarmed_bare['damageBypassTags'])
        # With a manufactured weapon in hand the unarmed line is not projected;
        # the amulet's natural-weapon grant is what remains.
        from tools.item_custody import buy_items
        state2 = new_inventory(balances_cp={'hero': 100000})
        state2, _ = buy_items(self.core, state2, 'hero', {'weapon:longsword': 1})
        armed = self.sheet(equip_item(self.core, state2, 'hero', next(iter(state2['itemsByInstanceId'])),
                                      hand='primary', held=True))
        self.assertFalse(any(l['itemId'] == 'weapon:unarmed-strike' for l in armed['attacks']))

    def test_natural_weapons_and_fang_do_not_stack(self):
        from tools.actor_state import apply_cast, new_state
        from tools.effect_state import apply_spell
        from tools.organize_core import PATH as _P
        catalog = json.loads(_P.read_bytes())['effects']['spellEffectsBySpellId']
        claws = (dict(kind='natural-weapon', naturalAttackId='bite', name='Bite', count=1,
                      damageDice='1d8', damageType='Bludgeoning/Piercing/Slashing'),)
        worn, _ = self.worn_amulet(3)
        instances = apply_spell([], catalog, 'magic-fang', 4, dict(gameSeconds=0, initiative=1),
                                lambda sides: 3, choices={'naturalAttackId': 'bite'})
        clock = dict(gameSeconds=0, initiative=1)
        pairs = [(effect, {'casterLevel': i['casterLevel'], 'itemInstanceId': None, **i['choices']})
                 for i in instances for effect in catalog[i['spellId']]]
        actor_state = dict(spellInstances=instances, conditionIds=[], _pairs=pairs, _clock=clock)
        sheet = self.sheet(worn, natural_attacks=claws, actor_state=actor_state)
        self.assertEqual(sheet['naturalWeapons'][0]['enhancement'], 3)
        # The amulet's +3 and the fang's +1 resolve to the single highest, never a sum.
        self.assertEqual(sheet['naturalWeapons'][0]['enhancement'], 3)


if __name__ == '__main__':
    unittest.main()
