"""The Abjuration wards-and-barriers slice — 14 spells against
SPELLBOOK.txt prose.

The alarm ward with its mental/audible split, the portal-lock pair
(hold portal's +5 vs arcane lock's +10 break DCs and the knock
suppression), the five-row energy-protection family on the shared
_energy_protection helper (the frost/thunder name-vs-damage-type notes),
the perception-hiding pair, the attack-refusing sanctuary, the fear
suppressor, and the divination-concealment pair. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class AlarmTest(unittest.TestCase):
    """The alarm ward."""

    def test_alarm(self):
        row = EFFECTS['alarm'][0]
        self.assertEqual(row['triggers']['anyCreatureOf']['sizeOrLarger'],
                         'Tiny')
        self.assertTrue(row['password']['speaker']['doesNotSetOffTheAlarm'])
        mental = row['mental']['alerts']['you']['andOnlyYou']
        self.assertIn('1 mile', str(mental['soLongAs']['youRemain']))
        ping = row['mental']['singleMentalPing']
        self.assertTrue(ping['awakensYouFrom']['normalSleep'])
        self.assertTrue(row['mental']['aSilenceSpellHas']['noEffect'])
        audible = row['audible']
        self.assertEqual(audible['heardClearly']['withinFt'], 60)
        self.assertEqual((audible['reduce']['perClosedDoor'],
                          audible['reduce']['perSubstantialInterposingWall']),
                         ('10 feet', '20 feet'))
        self.assertEqual(audible['quietConditions']['heardFaintly']
                         ['asFarAsFt'], 180)
        self.assertTrue(audible['creaturesInSilence']['cannotHearTheRinging'])
        self.assertTrue(row['etherealOrAstralCreatures']
                        ['doNotTriggerTheAlarm'])
        self.assertTrue(row['permanency'])
        self.assertEqual(row['duration'], dict(unit='hour', perCasterLevel=2,
                                               dismissible=True))


class PortalLockTest(unittest.TestCase):
    """Hold portal and arcane lock share the portal-lock op."""

    def test_hold_portal(self):
        row = EFFECTS['hold-portal'][0]
        self.assertEqual(row['operation'], 'portal-lock')
        self.assertEqual(row['magicallyHoldsShut']['aDoorGateWindowOrShutter']
                         ['of'], ['wood', 'metal', 'stone'])
        self.assertTrue(row['affectsThePortal']['justAsIf']['securelyClosed']
                        ['andNormallyLocked'])
        self.assertEqual(row['negatedBy'],
                         ['a knock spell', 'a successful dispel magic spell'])
        self.assertEqual(row['breakDc']['add'], 5)
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=1,
                                               dismissible=True))

    def test_arcane_lock(self):
        row = EFFECTS['arcane-lock'][0]
        self.assertEqual(row['operation'], 'portal-lock')
        self.assertTrue(row['youCan']['freelyPass']['yourOwnArcaneLock']
                        ['withoutAffectingIt'])
        self.assertEqual(sorted(row['otherwise']['openedOnlyBy']),
                         ['aKnockSpell', 'aSuccessfulDispelMagic',
                          'breakingIn'])
        self.assertEqual(row['breakDc']['add'], 10)
        self.assertTrue(row['knock']['doesNotRemoveTheLock'])
        self.assertEqual(row['knock']['onlySuppresses']['forMinutes'], 10)
        self.assertIn('gold dust', row['material'])
        self.assertEqual(row['duration'], dict(kind='permanent'))


class EnergyProtectionTest(unittest.TestCase):
    """The shared _energy_protection family."""

    def _shared(self, row, energy):
        self.assertEqual(row['operation'], 'energy-protection')
        self.assertEqual(row['grants']['temporaryImmunityTo'], energy)
        self.assertEqual(row['pool']['absorbs'], '12 points per caster level')
        self.assertEqual(row['pool']['maximum'], '120 points at 10th level')
        self.assertEqual(row['pool']['of'], f'{energy} damage')
        self.assertTrue(row['pool']['whenDischarged']['theSpellIs']
                        ['discharged'])
        self.assertIn('does not stack with', row['note'])
        self.assertEqual((row['saveType'], row['saveMode'], row['harmless']),
                         ('fortitude', 'negates', True))
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10))

    def test_the_five_protections(self):
        cases = [('protection-from-acid', 'acid', None),
                 ('protection-from-fire', 'fire', None),
                 ('protection-from-frost', 'cold', 'frost'),
                 ('protection-from-lightning', 'electricity', None),
                 ('protection-from-thunder', 'sonic', 'thunder')]
        for sid, energy, alt_name in cases:
            row = EFFECTS[sid][0]
            self._shared(row, energy)
            if alt_name:
                self.assertIn(alt_name, row['extraNote'])
                self.assertIn(energy, row['extraNote'])

    def test_family_has_five_rows(self):
        for sid in ('protection-from-acid', 'protection-from-fire',
                    'protection-from-frost', 'protection-from-lightning',
                    'protection-from-thunder'):
            self.assertIn(sid, EFFECTS, sid)


class PerceptionHidingTest(unittest.TestCase):
    """Hide from animals and hide from undead."""

    def test_hide_from_animals(self):
        row = EFFECTS['hide-from-animals'][0]
        self.assertEqual(row['operation'], 'perception-hiding')
        self.assertEqual(row['wardedCreatures']['by'], 'animals')
        senses = row['even']['extraordinaryOrSupernaturalSensory']
        self.assertEqual(senses['suchAs'],
                         ['blindsense', 'blindsight', 'scent', 'tremorsense'])
        self.assertTrue(row['animalsSimplyAct']['asThough']
                        ['theWardedCreatures']['areNotThere'])
        ends = row['spellEndsForAllRecipients']['when']['aWardedCharacter']
        self.assertTrue(ends['touchesAnAnimal']['orAttacksAnyCreature']
                        ['evenWithASpell'])
        self.assertIn('one creature touched/level', row['targetRange'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))

    def test_hide_from_undead(self):
        row = EFFECTS['hide-from-undead'][0]
        self.assertEqual(row['operation'], 'perception-hiding')
        self.assertEqual(row['wardedCreatures']['by'], 'undead')
        self.assertTrue(row['nonintelligentUndead']['automaticallyAffected']
                        ['actAsThough']['theWardedCreatures']['areNotThere'])
        self.assertEqual(row['intelligentUndead']['single']['will']['save']
                         ['type'], 'will')
        self.assertTrue(row['onFailedSave']['theSubject']['cantSee']
                        ['anyOfTheWardedCreatures'])
        believe = row['ifItHasReasonToBelieve']['unseenOpponents']
        self.assertTrue(believe['arePresent']['canAttempt']['toFind']
                        ['orStrike']['them'])
        ends = row['spellEndsForAllRecipients']['when']['aWardedCreature']
        self.assertTrue(ends['attemptsTo']['turn']['orCommand']['undead'])
        self.assertIn('intelligent-undead single save',
                      row['savingThrowSeeTextNote'])
        self.assertEqual(row['duration'], dict(unit='minute',
                                               perCasterLevel=10,
                                               dismissible=True))


class MiscWardsTest(unittest.TestCase):
    """Sanctuary, remove fear, and the concealment pair."""

    def test_sanctuary(self):
        row = EFFECTS['sanctuary'][0]
        opp = row['opponent']
        self.assertTrue(opp['attempting']['toStrike']['orOtherwise']
                        ['directlyAttack']['theWardedCreature'])
        self.assertEqual(opp['must']['attempt']['aWill']['save']['type'],
                         'will')
        self.assertTrue(row['onSave']['succeeded']['theOpponent']
                        ['canAttackNormally'])
        on_fail = row['onFail']['theOpponent']
        self.assertTrue(on_fail['thatPartOfItsAction']['isLost'])
        self.assertTrue(on_fail['cantDirectlyAttack']['theWardedCreature']
                        ['forTheDuration'])
        self.assertTrue(row['nonAttackers']['remainUnaffected'])
        self.assertTrue(row['areaSpells']['thisSpellDoesNot']['prevent']
                        ['theWardedCreature']['fromBeing']
                        ['attackedOrAffected']['by']['area']['orEffect']
                        ['spells'])
        self.assertTrue(row['subject']['cannotAttack']['withoutBreaking']
                        ['theSpell'])
        self.assertTrue(row['subject']['may']['useNonattackSpells']
                        ['orOtherwiseAct'])
        self.assertEqual(row['duration'], dict(unit='round',
                                               perCasterLevel=1))

    def test_remove_fear(self):
        row = EFFECTS['remove-fear'][0]
        self.assertEqual(row['instillsCourage']['grants']
                         ['aPlus4MoraleBonus']['againstFearEffects'], True)
        self.assertEqual(row['instillsCourage']['forMinutes'], 10)
        self.assertTrue(row['suppressed']['aFearEffect']['theSubjectIsUnder']
                        ['whenReceivingTheSpell'])
        self.assertEqual(row['countersAndDispels'], ['cause-fear'])
        self.assertIn('per four levels', row['targetRange'])
        self.assertEqual(row['duration'], dict(unit='minute', amount=10))

    def test_the_concealment_pair(self):
        ua = EFFECTS['undetectable-alignment'][0]
        oo = EFFECTS['obscure-object'][0]
        for row in (ua, oo):
            self.assertEqual(row['operation'], 'divination-concealment')
        self.assertTrue(ua['conceals']['theAlignmentOf']
                        ['anObjectOrACreature']['fromAllFormsOf']
                        ['divination'])
        self.assertEqual(ua['duration'], dict(unit='hour', amount=24))
        hides = oo['hides']['anObject']['fromLocationBy']
        self.assertIn('divinationScryingEffects', str(hides))
        self.assertEqual(hides['divinationScryingEffects']['suchAs'],
                         ['the scrying spell', 'a crystal ball'])
        self.assertTrue(oo['attempt']['automaticallyFails']
                        ['ifTheDivinationIsTargetedOnTheObject'])
        self.assertEqual(oo['duration'], dict(unit='hour', amount=8,
                                              dismissible=True))


class AbjurationSliceAccountingTest(unittest.TestCase):
    """14 more Abjuration spells typed; other schools' rows untouched."""

    def test_the_wards_are_typed(self):
        for sid in ('alarm', 'arcane-lock', 'hold-portal',
                    'protection-from-acid', 'protection-from-fire',
                    'protection-from-frost', 'protection-from-lightning',
                    'protection-from-thunder', 'hide-from-animals',
                    'hide-from-undead', 'sanctuary', 'remove-fear',
                    'undetectable-alignment', 'obscure-object'):
            self.assertIn(sid, EFFECTS, sid)

    def test_closed_schools_still_closed(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('transmutation', 'divination'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')


if __name__ == '__main__':
    unittest.main()
