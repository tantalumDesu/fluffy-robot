"""The Necromancy creation-and-symbols slice — 8 spells against
SPELLBOOK.txt prose.

The create-undead pair's caster-level tier tables (ghouls through
mohrgs; shadows through devourers) with the night-casting and onyx-gem
rules, curse water's unholy inversion, gentle repose's raising-clock
suspension, and the four symbol runes on the shared _symbol_common
machinery — the 150-hit-point trigger budget, the five default
triggers, the password and attunement systems, the DC 19 Spellcraft
identification, and the per-symbol overrides (death slays, fear
panics, pain penalizes with no hit-point limit, weakness deals 3d6
Strength damage). Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class CreateUndeadTest(unittest.TestCase):
    """The tier-table creators."""

    def test_create_undead(self):
        row = EFFECTS['create-undead'][0]
        self.assertEqual(row['operation'], 'undead-creation')
        tiers = row['tierTable']['tiers']
        self.assertEqual([t['undead'] for t in tiers],
                         ['ghoul', 'ghast', 'mummy', 'mohrg'])
        self.assertEqual([t['casterLevel'] for t in tiers],
                         ['11th or lower', '12th-14th', '15th-17th',
                          '18th or higher'])
        self.assertTrue(row['createdUndead']['notAutomatically']
                        ['underTheControl']['ofTheirAnimator'])
        self.assertTrue(row['mustBeCast']['atNight'])
        self.assertIn('grave dirt', row['material'])
        self.assertIn('50 gp', row['material'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))

    def test_create_greater_undead(self):
        row = EFFECTS['create-greater-undead'][0]
        self.assertEqual(row['operation'], 'undead-creation')
        tiers = row['tierTable']['tiers']
        self.assertEqual([t['undead'] for t in tiers],
                         ['shadow', 'wraith', 'spectre', 'devourer'])
        self.assertEqual([t['casterLevel'] for t in tiers],
                         ['15th or lower', '16th-17th', '18th-19th',
                          '20th or higher'])
        self.assertIn('intelligent', row['creates'])


class CurseWaterTest(unittest.TestCase):
    """The unholy inversion."""

    def test_curse_water(self):
        row = EFFECTS['curse-water'][0]
        self.assertEqual(row['operation'], 'unholy-water')
        flask = row['imbues']['aFlask']
        self.assertEqual(flask['pint'], 1)
        self.assertTrue(flask['of']['water']['infusedWith']
                        ['negativeEnergy']['turningItInto']
                        ['unholyWater'])
        self.assertTrue(row['damages']['goodOutsiders']['theWay']
                        ['holyWater']['damages']['undeadAndEvilOutsiders'])
        self.assertIn('powdered silver', row['material'])
        self.assertIn('25 gp', row['material'])
        self.assertTrue(row['saveAppliesToObjects'])
        self.assertEqual(row['duration'], dict(kind='instantaneous'))


class GentleReposeTest(unittest.TestCase):
    """The raising-clock suspender."""

    def test_gentle_repose(self):
        row = EFFECTS['gentle-repose'][0]
        self.assertEqual(row['operation'], 'corpse-preservation')
        self.assertTrue(row['preserves']['theRemains']['of']
                        ['aDeadCreature']['soThat']['theyDoNot']
                        ['decay'])
        self.assertTrue(row['effectively']['extends']['theTimeLimit']
                        ['on']['raising']['thatCreature']
                        ['fromTheDead']['see']['theRaiseDeadSpell'])
        self.assertTrue(row['daysSpent']['underTheInfluence']
                        ['doNotCount']['againstTheTimeLimit'])
        self.assertTrue(row['alsoWorksOn']['severedBodyParts'])
        self.assertIn('copper piece', row['arcaneMaterial'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1))


class SymbolSharedTest(unittest.TestCase):
    """The four runes on one helper."""

    def test_the_shared_machinery(self):
        for sid, save in (('symbol-of-death', 'fortitude'),
                          ('symbol-of-fear', 'will'),
                          ('symbol-of-pain', 'fortitude'),
                          ('symbol-of-weakness', 'fortitude')):
            row = EFFECTS[sid][0]
            self.assertEqual(row['operation'], 'symbol-rune')
            self.assertTrue(row['scribes']['aPotentRune']['ofPower']
                            ['upon']['aSurface'])
            self.assertEqual(row['trigger']['withinFt'], 60)
            self.assertTrue(row['trigger']['treatAs']['aBurst'])
            self.assertTrue(row['onceTriggered']['becomes']['active']
                            ['andGlows'])
            self.assertEqual(row['defaultTriggers']['youSelectOneOrMoreOf'],
                             ['looks at the rune', 'reads the rune',
                              'touches the rune', 'passes over the rune',
                              'passes through a portal bearing the rune'])
            self.assertTrue(row['defaultTriggers']['beyond60Ft']
                            ['cantTrigger']['it'])
            self.assertEqual(row['specialTriggering']
                             ['intangiblesDontQualify'],
                             ['level', 'class', 'hit dice', 'hit points'])
            self.assertTrue(row['attunement']['asManyAsTen']
                            ['castingTime'] == '1 hour')
            self.assertEqual(row['attunement']['asManyAsTwentyFive']
                             ['castingTime'], '24 hours')
            self.assertTrue(row['identification']['readMagic']
                            ['dc19SpellcraftCheck'])
            self.assertTrue(row['removal']['dispelMagic']['successful']
                            ['targeted']['solelyOn']['theRune'])
            self.assertTrue(row['removal']['eraseSpell']['noEffect'])
            self.assertTrue(row['removal']['surfaceDestruction']
                            ['destroys']['theSymbol'])
            self.assertTrue(row['removal']['surfaceDestruction']
                            ['alsoTriggers']['it'])
            self.assertEqual(row['saveType'], save)
            self.assertIsNone(row['duration'])

    def test_the_rogue_trap_dcs(self):
        self.assertEqual(EFFECTS['symbol-of-death'][0]['magicTrapNote']
                         ['dc'], '33 (25 + spell level)')
        self.assertEqual(EFFECTS['symbol-of-fear'][0]['magicTrapNote']
                         ['dc'], '31 (25 + spell level)')
        self.assertEqual(EFFECTS['symbol-of-pain'][0]['magicTrapNote']
                         ['dc'], '30 (25 + spell level)')
        self.assertEqual(EFFECTS['symbol-of-weakness'][0]['magicTrapNote']
                         ['dc'], '32 (25 + spell level)')

    def test_death_and_fear_keep_the_150_hp_budget(self):
        for sid in ('symbol-of-death', 'symbol-of-fear'):
            row = EFFECTS[sid][0]
            self.assertEqual(row['trigger']['combinedTotal']
                             ['currentHitPoints']['doNotExceed'], 150)
            self.assertIn('150 hit points', row['onceTriggered']
                          ['lastsFor'])
            self.assertNotIn('noHitPointLimit', row)

    def test_pain_and_weakness_drop_the_budget(self):
        for sid in ('symbol-of-pain', 'symbol-of-weakness'):
            row = EFFECTS[sid][0]
            self.assertIn('noHitPointLimit', row)
            self.assertEqual(row['noHitPointLimit']['onceTriggered']
                             ['simplyRemainsActive'],
                             '10 minutes per caster level')

    def test_the_per_symbol_effects(self):
        death = EFFECTS['symbol-of-death'][0]['effect']
        self.assertTrue(death['slays']['oneOrMoreCreatures']
                        ['withinFtOf'] == 60)
        fear = EFFECTS['symbol-of-fear'][0]['effect']
        self.assertTrue(fear['allCreatures']['theSymbolOfFear']
                        ['instead']['become']['panicked'])
        self.assertEqual(fear['allCreatures']['theSymbolOfFear']
                         ['instead']['become']['panicked']['duration'],
                         '1 round per caster level')
        pain = EFFECTS['symbol-of-pain'][0]['effect']
        self.assertEqual(pain['eachCreatureWithin']['theRadius']
                         ['suffers']['wrackingPains']['impose']
                         ['aPenalty'], -4)
        self.assertEqual(pain['eachCreatureWithin']['theRadius']
                         ['suffers']['wrackingPains']['impose']['on'],
                         ['attack rolls', 'skill checks',
                          'ability checks'])
        weakness = EFFECTS['symbol-of-weakness'][0]['effect']
        self.assertEqual(weakness['everyCreatureWithin']
                         ['theSymbolOfWeakness']['instead']['suffers']
                         ['cripplingWeakness']['deals']['strengthDamage']
                         ['dice'], '3d6')

    def test_the_material_costs_escalate(self):
        self.assertIn('5,000 gp each',
                      EFFECTS['symbol-of-death'][0]['material'])
        self.assertIn('at least 1,000 gp',
                      EFFECTS['symbol-of-fear'][0]['material'])
        self.assertIn('at least 1,000 gp',
                      EFFECTS['symbol-of-pain'][0]['material'])
        self.assertIn('at least 5,000 gp',
                      EFFECTS['symbol-of-weakness'][0]['material'])


class NecromancySliceAccountingTest(unittest.TestCase):
    """8 more Necromancy spells typed; closed schools stay closed."""

    def test_the_creation_and_symbol_spells_are_typed(self):
        for sid in ('create-undead', 'create-greater-undead',
                    'curse-water', 'gentle-repose', 'symbol-of-death',
                    'symbol-of-fear', 'symbol-of-pain',
                    'symbol-of-weakness'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination', 'abjuration'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
