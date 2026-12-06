"""Universal — the SPELLBOOK's final five — vs SPELLBOOK.txt.

Arcane mark's personal rune, limited wish's duplication ladder,
permanency's three tables, prestidigitation's minor tricks, and
wish's full effect list. With these the book closes: every spell in
SPELLBOOK.txt is typed. Canon: SPELLBOOK.txt.
"""
import unittest

try:
    from .core_cache import load_core
except ImportError:
    from core_cache import load_core

CORE = load_core()
EFFECTS = CORE['effects']['spellEffectsBySpellId']


class ArcaneMarkTest(unittest.TestCase):
    """The personal rune."""

    def test_arcane_mark(self):
        row = EFFECTS['arcane-mark'][0]
        self.assertEqual(row['operation'], 'personal-rune')
        self.assertTrue(row['inscribes']['yourPersonalRuneOrMark']
                        ['noMoreThanSixCharacters'])
        self.assertEqual(row['inscribes']['yourPersonalRuneOrMark']
                         ['writingCanBe'], ['visible', 'invisible'])
        self.assertTrue(row['etchesTheRuneUpon']['anySubstance']
                        ['withoutHarmTo']['theMaterial'])
        self.assertTrue(row['invisibleMark']['detectMagic']
                        ['causesItToGlowAndBeVisible'])
        self.assertEqual(row['invisibleMark']['alsoRevealedBy'],
                         ['see invisibility', 'true seeing',
                          'a gem of seeing', 'a robe of eyes'])
        self.assertTrue(row['theMark']['cannotBeDispelled'])
        self.assertEqual(row['theMark']['canBeRemovedBy'],
                         ['the caster', 'an erase spell'])
        self.assertTrue(row['onALivingBeing']
                        ['normalWearGraduallyCausesTheEffectToFadeIn']
                        ['aboutAMonth'])
        self.assertTrue(row['prerequisiteFor']['drawmijsInstantSummons']
                        ['mustBeCastOnTheObject']['priorToCasting'])
        self.assertEqual(row['duration'], {'kind': 'permanent'})


class LimitedWishTest(unittest.TestCase):
    """The smaller genie."""

    def test_limited_wish(self):
        row = EFFECTS['limited-wish'][0]
        self.assertEqual(row['operation'], 'reality-wish')
        dupes = row['canDoAnyOfTheFollowing']
        self.assertEqual(dupes[0]['sorcererWizardSpell']
                         ['ofLevelOrLower'], 6)
        self.assertEqual(dupes[1]['anyOtherSpell']['ofLevelOrLower'], 5)
        self.assertEqual(dupes[2]['sorcererWizardSpell']
                         ['ofLevelOrLower'], 5)
        self.assertTrue(dupes[2]['sorcererWizardSpell']
                        ['evenIfOfAProhibitedSchool'])
        self.assertEqual(dupes[3]['anyOtherSpell']['ofLevelOrLower'], 4)
        self.assertEqual(row['undoTheHarmfulEffectsOfManySpells']
                         ['suchAs'], ['geas/quest', 'insanity'])
        self.assertEqual(row['duplicatedSpell']['butTheSaveDcIsFor']
                         ['spellLevel'], 7)
        self.assertEqual(row['xpCostWhenDuplicating']['payThatCostOr'],
                         300)
        self.assertEqual(row['materialRule']
                         ['ifTheDuplicatedSpellHasAMaterialComponentCosting']
                         ['moreThanGp'], 1000)
        self.assertEqual(row['duration'], None)


class PermanencyTest(unittest.TestCase):
    """The three permanency tables."""

    def test_personal_table(self):
        row = EFFECTS['permanency'][0]
        personal = row['personalSpells']['youCanMakePermanentInRegardToYourself']
        self.assertEqual(personal['arcane-sight'],
                         {'minimumCasterLevel': '11th', 'xpCost': 1500})
        self.assertEqual(personal['darkvision']['xpCost'], 1000)
        self.assertEqual(personal['tongues']['minimumCasterLevel'], '11th')
        self.assertTrue(row['personalSpells']['cannotCastTheseOn']
                        ['otherCreatures'])
        self.assertTrue(row['personalSpells']['dispellableOnlyBy']
                        ['aCasterOfHigherLevelThanYouWereWhenYouCast'])

    def test_creature_and_object_tables(self):
        row = EFFECTS['permanency'][0]
        creature = (row['creatureAndObjectSpells']
                    ['permanentOnYourselfAnotherCreatureOrAnObjectAsAppropriate'])
        self.assertEqual(creature['enlarge-person']['xpCost'], 500)
        self.assertEqual(creature['magic-fang-greater']
                         ['minimumCasterLevel'], '11th')
        self.assertEqual(creature['rarys-telepathic-bond']['xpCost'], 2500)
        self.assertIn('two creatures', creature['rarys-telepathic-bond']
                      ['footnote'])
        area = (row['objectAndAreaOnlySpells']
                ['castUponObjectsOrAreasOnlyAndRenderedPermanent'])
        self.assertEqual(len(area), 26)
        self.assertEqual(area['teleportation-circle'],
                         {'minimumCasterLevel': '17th', 'xpCost': 4500})
        self.assertEqual(area['wall-of-force']['minimumCasterLevel'],
                         '13th')
        self.assertEqual(area['web']['xpCost'], 1000)
        self.assertTrue(row['spellsCastOnOtherCreaturesObjectsOrLocations']
                        ['vulnerableToDispelMagicAsNormal'])


class PrestidigitationTest(unittest.TestCase):
    """The practice cantrip."""

    def test_prestidigitation(self):
        row = EFFECTS['prestidigitation'][0]
        self.assertEqual(row['operation'], 'minor-tricks')
        self.assertEqual(row['canSlowlyLift']['poundsOfMaterial'], 1)
        self.assertTrue(row['canColorCleanOrSoil']['itemsInA1FootCube']
                        ['eachRound'])
        self.assertEqual(row['canChillWarmOrFlavor']
                         ['poundsOfNonlivingMaterial'], 1)
        self.assertEqual(row['cannot'],
                         ['deal damage', 'affect the concentration of '
                          'spellcasters'])
        self.assertEqual(row['createdObjects']['cannotBeUsedAs'],
                         ['tools', 'weapons', 'spell components'])
        self.assertEqual(row['anyActualChangeToAnObject']['persistsOnly'],
                         '1 hour')
        self.assertEqual(row['duration'], {'unit': 'hour', 'amount': 1})


class WishTest(unittest.TestCase):
    """The mightiest spell."""

    def test_the_effect_list(self):
        row = EFFECTS['wish'][0]
        self.assertEqual(row['operation'], 'reality-wish')
        effects = row['canProduceAnyOneOfTheFollowingEffects']
        dupes = effects[0]['duplicateAnyOfTheFollowing']
        self.assertEqual(dupes[0]['wizardOrSorcererSpell']
                         ['ofLevelOrLower'], 8)
        self.assertEqual(dupes[1]['anyOtherSpell']['ofLevelOrLower'], 6)
        self.assertEqual(dupes[2]['wizardOrSorcererSpell']
                         ['ofLevelOrLower'], 7)
        self.assertTrue(dupes[2]['wizardOrSorcererSpell']
                        ['evenIfOfAProhibitedSchool'])
        self.assertEqual(effects[2]['createNonmagicalItem']['valueGpMax'],
                         25000)
        inherent = effects[4]['grantInherentBonus']
        self.assertEqual(inherent['abilityScoreBonus'], 1)
        self.assertTrue(inherent['instantaneousSoCannotBeDispelled'])
        self.assertEqual(inherent['maxPerAbilityScore'], 5)
        self.assertTrue(inherent['bonusesDoNotStackOnlyTheBestApplies'])
        heal = effects[5]['removeInjuriesAndAfflictions']
        self.assertTrue(heal['aidsOneCreaturePerCasterLevel'])
        self.assertEqual(heal['canNeverRestore'][0],
                         'the experience point loss from casting a '
                         'spell')
        revive = effects[6]['reviveTheDead']
        self.assertEqual(revive['byDuplicating'], 'a resurrection spell')
        self.assertTrue(revive['destroyedBody']['takesTwoWishes'])
        self.assertTrue(revive['cannotPrevent']
                        ['losingAnExperienceLevel'])
        misfortune = effects[8]['undoMisfortune']
        self.assertEqual(misfortune['forcesARerollOf']
                         ['anyRollMadeWithin'],
                         'the last round (including your last turn)')
        self.assertEqual(misfortune['theRerollMayBe'],
                         'as bad as or worse than the original roll')

    def test_the_costs(self):
        row = EFFECTS['wish'][0]
        self.assertTrue(row['greaterEffectsThanThese']['dangerous'])
        self.assertEqual(row['duplicatedSpells']['butSaveDcsAreFor']
                         ['spellLevel'], 9)
        self.assertEqual(row['materialRule']
                         ['ifTheDuplicatedSpellHasAMaterialComponentCosting']
                         ['moreThanGp'], 10000)
        self.assertEqual(row['xpCost']['minimumForCasting'], 5000)
        self.assertEqual(row['xpCost']
                         ['whenCreatingOrImprovingAMagicItem']
                         ['plusAnAdditional'], 5000)
        self.assertEqual(row['duration'], None)


class SpellbookCompleteTest(unittest.TestCase):
    """Every spell in the book is typed. All nine schools shut."""

    def test_the_book_is_complete(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        untyped = sorted(sid for sid in spells if sid not in EFFECTS)
        self.assertEqual(untyped, [], f'untyped: {untyped}')

    def test_every_school_shut(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        for school in ('abjuration', 'conjuration', 'divination',
                       'enchantment', 'evocation', 'illusion',
                       'necromancy', 'transmutation', 'universal'):
            untyped = [sid for sid, s in spells.items()
                       if s.get('schoolId', '').startswith(school)
                       and sid not in EFFECTS]
            self.assertEqual(untyped, [], f'{school} reopened: {untyped}')

    def test_the_count(self):
        spells = {s['id']: s for s in CORE['magic']['spells']}
        self.assertEqual(len(spells), len(EFFECTS),
                         'effect registry and spell registry disagree')


if __name__ == '__main__':
    unittest.main()
