"""Campaign setup: the session-zero profile and its fail-closed allowlists."""
import unittest

from tools.campaign_ledger import new_campaign_ledger, set_campaign_setup
from tools.campaign_setup import (check_allowed, new_campaign_setup,
                                  validate_campaign_setup)
from tools.core_cache import load_core

CORE = load_core()

FULL_SETUP = dict(
    name='The Northmarch',
    allowedSourceFiles=['RACES.txt', 'FEATS.txt'],
    allowedRaceIds=['human', 'dwarf'],
    allowedClassIds=['fighter', 'cleric'],
    rulesVariantIds=['reputation'],
    pantheon=[dict(name='Auril', alignment='NE', portfolio='winter'),
              dict(name='Tempus', alignment='CN')],
    startingLocation=dict(name='Frostford', terrain='tundra', climate='cold',
                          environment='A frozen port town under the aurora.'))


class CampaignSetupTest(unittest.TestCase):
    def test_the_setup_round_trips(self):
        setup = new_campaign_setup(**FULL_SETUP)
        self.assertEqual(setup['name'], 'The Northmarch')
        self.assertEqual(setup['pantheon'][0], dict(name='Auril', alignment='NE',
                                                    portfolio='winter', notes=None))
        self.assertEqual(setup['pantheon'][1]['alignment'], 'CN')
        self.assertEqual(setup['startingLocation']['terrain'], 'tundra')
        validate_campaign_setup(CORE, setup)

    def test_unknown_ids_fail_closed(self):
        bad = dict(FULL_SETUP, allowedRaceIds=['human', 'sun-elf'])
        with self.assertRaisesRegex(ValueError, 'Unknown race id'):
            validate_campaign_setup(CORE, new_campaign_setup(**bad))
        bad = dict(FULL_SETUP, allowedClassIds=['warlord'])
        with self.assertRaisesRegex(ValueError, 'Unknown class id'):
            validate_campaign_setup(CORE, new_campaign_setup(**bad))
        bad = dict(FULL_SETUP, rulesVariantIds=['spell-points'])
        with self.assertRaisesRegex(ValueError, 'Unknown rules variant'):
            validate_campaign_setup(CORE, new_campaign_setup(**bad))
        bad = dict(FULL_SETUP, allowedSourceFiles=['RACES.txt', 'THE SETTING BOOK.txt'])
        with self.assertRaisesRegex(ValueError, 'Unknown canon source file'):
            validate_campaign_setup(CORE, new_campaign_setup(**bad))
        bad = dict(FULL_SETUP, pantheon=[dict(name='Auril', alignment='NE-neutral')])
        with self.assertRaisesRegex(ValueError, 'alignment'):
            new_campaign_setup(**bad)

    def test_allowlist_violations(self):
        setup = new_campaign_setup(**FULL_SETUP)
        self.assertEqual(check_allowed(
            CORE, setup, raceId='dwarf', classIds=['fighter'],
            variantIds=['reputation'], sourceFiles=['RACES.txt']), [])
        violations = check_allowed(
            CORE, setup, raceId='elf', classIds=['wizard', 'cleric'],
            variantIds=['complex-skill-checks'], sourceFiles=['SKILLS.txt'])
        self.assertEqual(violations, [
            "Race not allowed at this table: 'elf'",
            "Class not allowed at this table: 'wizard'",
            "Rules variant not allowed at this table: 'complex-skill-checks'",
            "Source not allowed at this table: 'SKILLS.txt'"])
        unknown = check_allowed(CORE, setup, raceId='thri-kreen-royal')
        self.assertEqual(unknown, ["Unknown race id: 'thri-kreen-royal'"])

    def test_none_allows_everything_and_empty_allows_nothing(self):
        open_setup = new_campaign_setup(name='Open table')
        self.assertIsNone(open_setup['allowedRaceIds'])
        self.assertEqual(check_allowed(CORE, open_setup, raceId='elf', classIds=['wizard']), [])
        shut = new_campaign_setup(name='Shut table', allowedRaceIds=[], allowedClassIds=[])
        self.assertTrue(check_allowed(CORE, shut, raceId='elf'))
        self.assertTrue(check_allowed(CORE, shut, classIds=['fighter']))

    def test_the_ledger_stores_only_valid_setups(self):
        ledger = new_campaign_ledger(day_id=1)
        updated = set_campaign_setup(CORE, ledger, new_campaign_setup(**FULL_SETUP))
        self.assertEqual(updated['setup']['name'], 'The Northmarch')
        self.assertIsNone(ledger['setup'])
        with self.assertRaisesRegex(ValueError, 'Unknown race id'):
            set_campaign_setup(CORE, ledger,
                               new_campaign_setup(name='Bad', allowedRaceIds=['nope']))


if __name__ == '__main__':
    unittest.main()


class BookAndTierAllowlistsTest(unittest.TestCase):
    """The scope decision's knobs: books and tiers compose with the file list."""

    def test_the_setup_validates_books_and_tiers(self):
        setup = new_campaign_setup(name='Core only', allowedBooks=['PHB', 'DMG', 'MM'],
                                   allowedTiers=['core'])
        validate_campaign_setup(CORE, setup)
        with self.assertRaisesRegex(ValueError, 'Unknown source book'):
            validate_campaign_setup(
                CORE, new_campaign_setup(name='Bad', allowedBooks=['Forgotten Realms']))
        with self.assertRaisesRegex(ValueError, 'Unknown book tier'):
            validate_campaign_setup(
                CORE, new_campaign_setup(name='Bad', allowedTiers=['homebrew']))

    def test_tier_limited_tables_refuse_extension_and_variant_content(self):
        setup = new_campaign_setup(name='Core only', allowedTiers=['core'])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['FEATS.txt']), [])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['EPIC FEATS.txt']),
                         ["Tier not allowed at this table: extension (EPIC FEATS.txt)"])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['TRAITS.txt']),
                         ["Tier not allowed at this table: variant (TRAITS.txt)"])

    def test_book_limits_refuse_other_books_but_house_is_core(self):
        setup = new_campaign_setup(name='Core books', allowedBooks=['PHB', 'DMG', 'MM'])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['MONSTER MANUAL A.txt']), [])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['MONSTER CHARACTERS.txt']),
                         ["Book not allowed at this table: SS (MONSTER CHARACTERS.txt)"])
        self.assertEqual(check_allowed(CORE, setup, sourceFiles=['RULES.txt']),
                         ["Book not allowed at this table: HOUSE (RULES.txt)"])
        # House material is core scope: a core-tier table runs it.
        core_only = new_campaign_setup(name='Core only', allowedTiers=['core'])
        self.assertEqual(check_allowed(CORE, core_only, sourceFiles=['RULES.txt']), [])

    def test_content_checks_compose_the_limits(self):
        from tools.campaign_setup import check_content_allowed

        setup = new_campaign_setup(name='Core only', allowedTiers=['core'])
        self.assertEqual(
            check_content_allowed(CORE, setup, content=[('feat', 'power-attack')]), [])
        self.assertEqual(
            check_content_allowed(CORE, setup, content=[('monster', 'orc')]), [])
        violations = check_content_allowed(
            CORE, setup, content=[('feat', 'improved-combat-casting')])
        # The feat's source is the ELH extension — refused by the core-only tier.
        self.assertEqual(violations, [
            "Content not allowed at this table: feat 'improved-combat-casting' — "
            "Tier not allowed at this table: extension (EPIC FEATS.txt)"])
