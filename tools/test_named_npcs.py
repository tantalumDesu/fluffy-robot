"""Named NPC ledger records: the DM's roster of campaign characters."""
import unittest

from tools.campaign_ledger import (add_named_npc, add_party_member,
                                   new_campaign_ledger, player_campaign_view,
                                   update_named_npc)
from tools.core_cache import load_core

CORE = load_core()


class NamedNpcTest(unittest.TestCase):
    def test_an_npc_records_with_canon_references(self):
        ledger = new_campaign_ledger(day_id=7)
        ledger = add_named_npc(
            CORE, ledger, 'grumnir', name='Grumnir Ironbeard', raceId='dwarf',
            classLevels=[dict(classId='warrior', levels=3)], cr=2, alignment='LG',
            role='smith', location='Frostford', notes='Lost his hammer in the thaw.')
        record = ledger['npcsById']['grumnir']
        self.assertEqual(record['name'], 'Grumnir Ironbeard')
        self.assertEqual(record['classLevels'], [dict(classId='warrior', levels=3)])
        self.assertEqual(record['cr'], 2)
        self.assertEqual(record['recordedDayId'], 7)
        self.assertEqual(record['status'], 'active')

    def test_printed_cr_labels_stay_verbatim(self):
        ledger = add_named_npc(CORE, new_campaign_ledger(), 'peasant',
                               name='Old Hesper', cr='1/2')
        self.assertEqual(ledger['npcsById']['peasant']['cr'], '1/2')

    def test_unknown_canon_references_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'Unknown race id'):
            add_named_npc(CORE, new_campaign_ledger(), 'x', name='X', raceId='sun-elf')
        with self.assertRaisesRegex(ValueError, 'Unknown class id'):
            add_named_npc(CORE, new_campaign_ledger(), 'x', name='X',
                          classLevels=[dict(classId='warlord', levels=1)])
        with self.assertRaisesRegex(ValueError, 'Unknown alignment'):
            add_named_npc(CORE, new_campaign_ledger(), 'x', name='X', alignment='N-G')
        with self.assertRaisesRegex(ValueError, 'name'):
            add_named_npc(CORE, new_campaign_ledger(), 'x', name=' ')
        with self.assertRaisesRegex(ValueError, 'already recorded'):
            ledger = add_named_npc(CORE, new_campaign_ledger(), 'x', name='X')
            add_named_npc(CORE, ledger, 'x', name='X again')

    def test_updates_keep_the_record_valid(self):
        ledger = add_named_npc(CORE, new_campaign_ledger(), 'grumnir', name='Grumnir')
        ledger = update_named_npc(CORE, ledger, 'grumnir',
                                  attitude='friendly', status='ally', cr=3)
        record = ledger['npcsById']['grumnir']
        self.assertEqual(record['attitude'], 'friendly')
        self.assertEqual(record['status'], 'ally')
        self.assertEqual(record['cr'], 3)
        with self.assertRaisesRegex(ValueError, 'Not editable'):
            update_named_npc(CORE, ledger, 'grumnir', npcId='other')
        with self.assertRaisesRegex(ValueError, 'No recorded NPC'):
            update_named_npc(CORE, ledger, 'nobody', status='missing')

    def test_npcs_never_cross_the_player_view(self):
        ledger = add_named_npc(CORE, new_campaign_ledger(), 'grumnir', name='Grumnir')
        ledger = add_party_member(ledger, 'hero')
        view = player_campaign_view(CORE, ledger, 'hero')
        self.assertEqual(set(view), {'dayId', 'party', 'inventory', 'xp'})
        self.assertNotIn('npcsById', view)


if __name__ == '__main__':
    unittest.main()
