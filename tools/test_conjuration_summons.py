"""The Conjuration summoning trio that closes the school — 3 spells
against SPELLBOOK.txt prose.

Drawmij's instant summons' marked-object beacon, Leomund's secret
chest's ethereal storage economy, and trap the soul's two-version gem
prison. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class DrawmijsInstantSummonsTest(unittest.TestCase):
    """The marked-object beacon."""

    def test_drawmijs_instant_summons(self):
        row = EFFECTS['drawmijs-instant-summons'][0]
        self.assertEqual(row['operation'], 'prepared-summons')
        self.assertTrue(row['calls']['someNonlivingItem']['from']
                        ['virtuallyAnyLocation']['directly']
                        ['toYourHand'])
        self.assertTrue(row['setup']['mustFirst']['place']
                        ['yourArcaneMark']['on']['theItem'])
        sapphire = (row['setup']['casting']['magically']['invisibly']
                    ['inscribes']['theItemsName']['on']['aSapphire'])
        self.assertEqual(sapphire['worthAtLeast'], '1,000 gp')
        summon = row['summoning']
        self.assertTrue(summon['speak']['aSpecialWord']['setBy']
                        ['you']['whenTheSpellIsCast'])
        self.assertTrue(summon['andCrush']['theGem'])
        self.assertTrue(summon['theItem']['appearsInstantly']
                        ['inYourHand'])
        self.assertTrue(summon['onlyYou']['canUse']['theGem']
                        ['thisWay'])
        possessed = row['possessedByAnother']
        self.assertTrue(possessed['theSpell']['doesNotWork'])
        self.assertTrue(possessed['youStillKnow']['whoThePossessor']
                        ['is'])
        inscript = row['inscription']
        self.assertTrue(inscript['invisible'])
        self.assertTrue(inscript['unreadable']['exceptBy']
                        ['readMagic'])
        self.assertTrue(row['crossPlanar']['canBeSummoned']
                        ['fromAnotherPlane']['onlyIf']
                        ['noOtherCreature']['hasClaimed']['ownership'])
        self.assertIn('sapphire worth at least 1,000 gp',
                      row['material'])
        self.assertIn('10 lb. or less', row['targetRange'])
        self.assertFalse(row['spellResistance'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class LeomundsSecretChestTest(unittest.TestCase):
    """The ethereal storage economy."""

    def test_leomunds_secret_chest(self):
        row = EFFECTS['leomunds-secret-chest'][0]
        self.assertEqual(row['operation'], 'ethereal-chest')
        hidden = row['hides']['aChest']['onTheEtherealPlane']
        self.assertEqual(hidden['forUpTo'], 'sixty days')
        self.assertTrue(hidden['retrieval']['atWill'])
        self.assertEqual(row['capacity']
                         ['cubicFeetOfMaterialPerCasterLevel'], 1)
        self.assertEqual(row['livingCreaturesInside']['chance'], 75)
        self.assertTrue(row['retrieval']['by']['concentrating']
                        ['aStandardAction'])
        chest = row['theChest']
        self.assertEqual(chest['costNeverLessThan'], '5,000 gp')
        self.assertTrue(chest['nonmagical'])
        self.assertTrue(chest['onlyOnePair']['atAnyGivenTime'])
        self.assertTrue(chest['onlyOnePair']['evenAWishSpell']
                        ['doesNotAllow']['more'])
        replica = row['replica']
        self.assertEqual(replica['cost'], '50 gp')
        self.assertTrue(replica['required']['toRecall']['theChest'])
        self.assertTrue(row['casting']['while']['touching']['both']
                        ['theChest']['andTheReplica'])
        self.assertEqual(row['afterSixtyDays']['cumulativeChance']
                         ['percentagePerDay'], 5)
        lost = row['replicaLostOrDestroyed']
        self.assertTrue(lost['noWay']['toSummon']['theLargeChest']
                        ['back'])
        self.assertTrue(lost['notEvenWith']['aWishSpell'])
        self.assertTrue(lost['although']['anExtraplanarExpedition']
                        ['mightBeMounted']['toFind']['it'])
        self.assertTrue(row['inhabitants']['livingThings']
                        ['eatSleepAge']['normally'])
        self.assertIn('the chest and its replica', row['focus'])
        self.assertIsNone(row['duration'])


class TrapTheSoulTest(unittest.TestCase):
    """The two-version gem prison."""

    def test_trap_the_soul(self):
        row = EFFECTS['trap-the-soul'][0]
        self.assertEqual(row['operation'], 'soul-trap')
        self.assertTrue(row['forces']['aCreatures']['lifeForce']
                        ['andMaterialBody']['into']['aGem'])
        holds = row['theGem']['holds']['theTrappedEntity']
        self.assertTrue(holds['indefinitely'])
        self.assertTrue(holds['orUntil']['theGemIsBroken']
                        ['releasing']['theLifeForce']['whichAllows']
                        ['theMaterialBody']['toReform'])
        freed = row['freed']
        self.assertTrue(freed['powerfulExtraplanarCreature']
                        ['canBeRequired']['toPerform']['aService']
                        ['immediately']['uponBeingFreed'])
        self.assertTrue(freed['otherwise']['theCreature']['goesFree']
                        ['once']['theGemImprisoningIt']['isBroken'])

    def test_the_spell_completion_version(self):
        row = EFFECTS['trap-the-soul'][0]
        sc = row['versions']['spellCompletion']
        self.assertTrue(sc['aStandardAction']['speaking']
                        ['itsFinalWord']['asIf']['castingARegularSpell']
                        ['atTheSubject'])
        self.assertTrue(sc['grants']['spellResistance']['ifAny'])
        self.assertTrue(sc['grants']['aWillSave']['toAvoid']
                        ['theEffect'])
        name = sc['nameSpoken']['too']
        self.assertTrue(name['spellResistance']['ignored'])
        self.assertEqual(name['saveDc']['increasesBy'], 2)
        self.assertTrue(sc['saveOrSrSuccessful']['theGem']['shatters'])

    def test_the_trigger_object_version(self):
        row = EFFECTS['trap-the-soul'][0]
        to = row['versions']['triggerObject']
        self.assertTrue(to['farMoreInsidious'])
        inscribed = to['inscribedWith']
        self.assertTrue(inscribed['theFinalSpellWord'])
        self.assertTrue(inscribed['theCreaturesName'])
        self.assertTrue(inscribed['theTriggerWord'])
        self.assertTrue(to['aSympathySpell']['canAlsoBe']['placed']
                        ['onTheTriggerObject'])
        acceptance = to['acceptance']
        self.assertTrue(acceptance['asSoonAs']['theSubject']
                        ['picksUpOrAccepts']['theTriggerObject']
                        ['itsLifeForce']['automaticallyTransferred']
                        ['toTheGem'])
        self.assertTrue(acceptance['without']['spellResistance'])
        self.assertTrue(acceptance['without']['aSave'])

    def test_the_gem_cost_and_save_notes(self):
        row = EFFECTS['trap-the-soul'][0]
        self.assertIn('1,000 gp for every Hit Die', row['material'])
        self.assertIn('shatters when the entrapment is attempted',
                      row['material'])
        self.assertIn('trigger object method only', row['focus'])
        self.assertEqual(row['saveType'], 'will')
        self.assertIn('spell-completion method only',
                      row['savingThrowSeeTextNote'])
        self.assertTrue(row['spellResistance'])
        self.assertIn('trigger-object method',
                      row['spellResistanceSeeTextNote'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class ConjurationClosureTest(unittest.TestCase):
    """The school seals: the trio was the last; nothing may reopen."""

    def test_the_summoning_trio_is_typed(self):
        for sid in ('drawmijs-instant-summons', 'leomunds-secret-chest',
                    'trap-the-soul'):
            self.assertIn(sid, EFFECTS, sid)

    def test_conjuration_school_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = [sid for sid, s in sorted(spells.items())
                   if s.get('schoolId', '').startswith('conjuration')
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [])

    def test_all_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination', 'abjuration',
                       'evocation', 'necromancy'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
