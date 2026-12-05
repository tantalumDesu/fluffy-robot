"""The Abjuration closing slice — the last 5 spells against SPELLBOOK.txt
prose, completing the school.

Atonement's four purposes with the 500 XP intercession, forbiddance's
planar seal with the two-axis alignment damage and the password option,
mind blank's device-and-wish foil with the area-vs-targeted scrying
split, Mordenkainen's private sanctum (the TXT's own heading) with its
one-way privacy, and sequester's comatose invisibility. Canon:
SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']
SPELLS = {s['id']: s for s in CORE['magic']['spells']}


class AtonementTest(unittest.TestCase):
    """The burden-remover and its four purposes."""

    def test_atonement(self):
        row = EFFECTS['atonement'][0]
        self.assertEqual(row['operation'], 'atonement')
        self.assertTrue(row['requires']['theCreature']['trulyRepentant'])
        deliberate = row['deliberateMisdeeds']['youMust']
        self.assertTrue(deliberate['intercedeWith']['yourDeity'])
        self.assertEqual(deliberate['expend']['xp'], 500)
        versions = row['versions']
        reverse = versions['reverseMagicalAlignmentChange']
        self.assertTrue(reverse['returns']['itsAlignment']
                        ['toOriginalStatus'])
        self.assertTrue(reverse['atNoCostInExperiencePoints'])
        self.assertTrue(versions['restoreClass']['mayHave']
                        ['herPaladinhood']['restored'])
        powers = versions['restoreClericOrDruidSpellPowers']
        self.assertEqual(powers['intentionalTransgression']
                         ['theCastingCleric']['loses']['xp'], 500)
        self.assertTrue(powers['unintentionalTransgression']['noXpLoss'])
        redemption = versions['redemptionOrTemptation']
        self.assertTrue(redemption['uponCompletion']['theSubject']
                        ['freelyChooses']['retainOriginalAlignment'])
        self.assertEqual(redemption['doesNotWorkOn']['outsiders'], True)
        self.assertTrue(row['spellResistance'])
        self.assertEqual(row['duration'], None)

    def test_the_xp_cost_and_focus(self):
        row = EFFECTS['atonement'][0]
        self.assertEqual(row['xpCost']['perCasting'], 500)
        self.assertIn('prayer beads', row['focus'])
        self.assertIn('500 gp', row['focus'])
        self.assertIn('burning incense', row['material'])


class ForbiddanceTest(unittest.TestCase):
    """The planar seal."""

    def test_forbiddance(self):
        row = EFFECTS['forbiddance'][0]
        self.assertEqual(row['operation'], 'planar-seal')
        seals = row['sealsAnAreaAgainst']['allPlanarTravel']
        self.assertTrue(seals['into']['it'])
        self.assertTrue(seals['within']['it'])
        includes = row['includes']
        self.assertEqual(includes['allTeleportationSpells'],
                         ['dimension door', 'teleport'])
        self.assertTrue(includes['planeShifting'])
        self.assertTrue(includes['allSummoningSpells'])
        self.assertTrue(includes['suchEffects']['failAutomatically'])
        damage = row['damagesEnteringCreatures']
        self.assertEqual(damage['differentOnOneAxis']['damage'], '6d6')
        self.assertEqual(damage['differentOnBothAxes']['damage'], '12d6')
        self.assertTrue(damage['differentOnOneAxis']['will']['save']
                        ['halves']['theDamage'])
        self.assertTrue(row['insideAtCasting']['takesNoDamage']['unless']
                        ['itExitsAndAttempts']['toReenter'])
        self.assertTrue(row['optionalPassword']
                        ['differentAlignmentCreatures']['avoidTheDamage']
                        ['by']['speaking']['thePassword']['asTheyEnter'])
        self.assertTrue(row['dispelMagic']['doesNotDispel']['unless']
                        ['theDispellersLevel']['atLeast']
                        ['yourCasterLevel'])
        self.assertTrue(row['multipleOverlapping']['notAllowed']
                        ['theMoreRecentEffect']['stopsAt']
                        ['theBoundaryOf']['theOlderEffect'])
        self.assertIn('1,500 gp', row['material'])
        self.assertIn('1,000 gp', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class MindBlankTest(unittest.TestCase):
    """The mind shield."""

    def test_mind_blank(self):
        row = EFFECTS['mind-blank'][0]
        self.assertEqual(row['operation'], 'mind-blank')
        protected = row['protectedFrom']
        self.assertEqual(protected['allDevicesAndSpells']['that'],
                         ['detect', 'influence',
                          'read emotions or thoughts'])
        self.assertTrue(protected['allMindAffecting']['spellsAndEffects'])
        foils = row['foils']
        self.assertEqual([foils['limitedWish'], foils['miracle'],
                          foils['wish']], [True, True, True])
        self.assertTrue(row['areaScrying']['theSpell']['works'])
        self.assertTrue(row['areaScrying']['theCreature']['simplyIsnt']
                        ['detected'])
        self.assertTrue(row['targetedScrying']['attempts']['doNotWork']
                        ['atAll'])
        self.assertEqual(row['duration'], dict(unit='hour', amount=24))
        self.assertTrue(row['harmless'])


class PrivateSanctumTest(unittest.TestCase):
    """The privacy ward."""

    def test_mordenkainens_private_sanctum(self):
        row = EFFECTS['mordenkainens-private-sanctum'][0]
        self.assertEqual(row['operation'], 'privacy-ward')
        self.assertTrue(row['ensures']['privacity'])
        self.assertTrue(row['outsideViewers']['see']['only']
                        ['aDarkFoggyMass'])
        self.assertTrue(row['darkvision']['cannotPenetrate'])
        self.assertTrue(row['sounds']['nobodyCan']['eavesdropFromOutside'])
        self.assertTrue(row['thoseInside']['canSeeOut']['normally'])
        self.assertTrue(row['divinationScrying']['cannotPerceive']
                        ['anythingWithin'])
        self.assertTrue(row['withinAre']['immuneTo']['detectThoughts'])
        self.assertTrue(row['speech']['prevented']['because']
                        ['itBlocksSound'])
        self.assertEqual(row['otherCommunication']['notPrevented']
                         ['suchAs'],
                         ['a sending spell', 'a message spell'])
        self.assertTrue(row['movement']['notPrevented']['creaturesAndObjects']
                        ['intoAndOutOf']['theArea'])
        self.assertTrue(row['permanency']['canBeMadePermanent']['via']
                        ['thePermanencySpell'])
        self.assertIn('sheet of lead', row['material'])
        self.assertIn('chrysolite', row['material'])
        self.assertEqual(row['duration'], dict(unit='hour', amount=24,
                                               dismissible=True))


class SequesterTest(unittest.TestCase):
    """The comatose invisibility."""

    def test_sequester(self):
        row = EFFECTS['sequester'][0]
        self.assertEqual(row['operation'], 'sequester')
        self.assertTrue(row['prevents']['divinationSpells']['fromWorking']
                        ['to']['detectOrLocate']
                        ['theAffectedCreatureOrObject'])
        self.assertTrue(row['renders']['theAffectedCreatureOrObject']
                        ['invisibleTo']['anyFormOf']['sightOrSeeing'])
        self.assertEqual(row['doesNotPrevent']['discovery']['by'],
                         ['tactile means', 'the use of devices'])
        comatose = row['affectedCreatures']['becomeComatose']
        self.assertTrue(comatose['effectively']['inAStateOf']
                        ['suspendedAnimation'])
        self.assertTrue(row['willSave']['prevents']
                        ['anAttendedOrMagicalObject']['fromBeing']
                        ['sequestered'])
        self.assertTrue(row['noSave']['toSee']
                        ['theSequesteredCreatureOrObject'])
        self.assertIn('basilisk eyelash', row['material'])
        self.assertEqual(row['duration'], dict(unit='day',
                                               perCasterLevel=1,
                                               dismissible=True))
        self.assertTrue(row['saveAppliesToObjects'])


class AbjurationSchoolClosureTest(unittest.TestCase):
    """The school closes: every Abjuration spell is typed."""

    def test_every_abjuration_spell_is_typed(self):
        untyped = [sid for sid, s in sorted(SPELLS.items())
                   if s.get('schoolId', '') == 'abjuration'
                   and sid not in EFFECTS]
        self.assertEqual(untyped, [], f'Abjuration not closed: {untyped}')

    def test_closed_schools_still_closed(self):
        for school in ('transmutation', 'divination'):
            untyped = [sid for sid, s in SPELLS.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')

    def test_all_four_current_schools_have_no_gaps(self):
        typed_abj = [sid for sid, s in SPELLS.items()
                     if s.get('schoolId', '').startswith('abjuration')
                     and sid in EFFECTS]
        self.assertEqual(len(typed_abj), 78)


if __name__ == '__main__':
    unittest.main()
