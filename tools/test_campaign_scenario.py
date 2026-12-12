"""The long-horizon campaign scenario: one character binds every ledger in order.

First level through feats and the XP ledger, advancement with the award cap,
crafting under the no-delevel rule (the crafting machines' creator-XP
enforcement), the sale economy, combat on the campaign clock, and energy
drain into a paid restoration — all through the real entry points, asserting
the exact numbers the rules produce. The canon anchors: the advancement track
(minimum XP 500 * level * (level - 1)), the single-award retention cap, the
corpus's drain rule ('XP total immediately set to the midpoint of the
previous level'), the restoration payment's floor check, and the crafting
machines' creator-XP debit.
"""
import unittest

try:
    from .core_cache import load_core
    from .character_advancement import minimum_xp
    from .level_history import advance_level_history, replay_level_history
    from .feat_selection import check_feat_selection
    from .item_custody import add_item, buy_items, equip_item, new_inventory, sell_items
    from .item_creation_jobs import complete_creation_job, quote_creation, start_creation_job, work_on_job
    from .attack_trades import power_attack_trade
    from .combat_maneuvers import resolve_feint
    from .derived_stats import derive_sheet
    from .game_time import new_encounter, spend_action, start_next_turn
    from .drain_history import commit_negative_levels, commit_restoration_cast, projected_history, resolve_character_drain_save, effective_xp
    from .negative_levels import create_drain_levels
except ImportError:  # bare-import fallback
    from core_cache import load_core
    from character_advancement import minimum_xp
    from level_history import advance_level_history, replay_level_history
    from feat_selection import check_feat_selection
    from item_custody import add_item, buy_items, equip_item, new_inventory, sell_items
    from item_creation_jobs import complete_creation_job, quote_creation, start_creation_job, work_on_job
    from attack_trades import power_attack_trade
    from combat_maneuvers import resolve_feint
    from derived_stats import derive_sheet
    from game_time import new_encounter, spend_action, start_next_turn
    from drain_history import commit_negative_levels, commit_restoration_cast, projected_history, resolve_character_drain_save, effective_xp
    from negative_levels import create_drain_levels

CORE = load_core()
NOW = 86400
SCORES = dict(str=13, dex=14, con=14, int=18, wis=12, cha=8)
TRACK = next(rule['mechanic'] for rule in CORE['mechanics']['rules']
             if rule['id'] == 'character-advancement')
GRANT_SHAPE = dict(hpGain=4, abilityIncreases={}, skillRanks={}, featChoices=[])


def record_grants(character, level):
    character.setdefault('levelGrantsByLevel', {})[str(level)] = dict(GRANT_SHAPE)


class CampaignScenarioTest(unittest.TestCase):
    """One wizard from first level to a paid restoration, in order."""

    def _feat_check(self, feat_id, character_level, caster_level, feats):
        return check_feat_selection(CORE['feats']['byId'], feat_id,
                                    dict(characterLevel=character_level,
                                         classLevels={'wizard': character_level},
                                         casterLevel=caster_level,
                                         abilityScores=SCORES,
                                         feats=[dict(featId=f) for f in feats]))

    def test_the_campaign_ledgers_bind_end_to_end(self):
        # ---- First level: feats gate, purse, gear -------------------------
        choices, xp = ['wizard'], 0
        history = replay_level_history(CORE, choices, xp=xp)
        self.assertEqual(history['characterLevel'], 1)
        self.assertEqual(self._feat_check('scribe-scroll', 1, 1, [])['status'], 'eligible')
        self.assertEqual(self._feat_check('power-attack', 1, 1, [])['status'], 'eligible')
        self.assertEqual(self._feat_check('brew-potion', 1, 1, [])['status'], 'ineligible')
        feats = ['scribe-scroll', 'power-attack']
        state = buy_items(CORE, new_inventory(balances_cp={'adalrik': 100000}),
                          'adalrik', {'weapon:longsword': 1})[0]
        self.assertEqual(state['balancesCp']['adalrik'], 100000 - 1500)
        staff_state, staff_key = add_item(CORE, state, 'weapon:quarterstaff',
                                          dict(kind='carrier', actorId='adalrik'), owner_id='adalrik')
        staff_state = equip_item(CORE, staff_state, 'adalrik', staff_key, hand='primary', held=True)

        # ---- Advancement: levels gate on XP; grants are recorded ----------
        out = advance_level_history(CORE, choices, xp, 1000, class_id='wizard')
        choices, xp = out['classChoices'], out['xp']
        self.assertEqual((out['characterLevel'], xp), (2, 1000))
        record_grants({}, 0) if False else None
        grants_ledger = {str(level): dict(GRANT_SHAPE) for level in (2, 3)}
        out = advance_level_history(CORE, choices, xp, 2000, class_id='wizard')
        choices, xp = out['classChoices'], out['xp']
        self.assertEqual((out['characterLevel'], xp), (3, 3000))
        # An award crossing into level 4 requires exactly one class choice.
        with self.assertRaisesRegex(ValueError, 'Choose exactly one class'):
            advance_level_history(CORE, choices, xp, 3000)
        # ...and a class choice without a crossing is refused.
        with self.assertRaisesRegex(ValueError, 'Choose exactly one class'):
            advance_level_history(CORE, choices, xp, 100, class_id='wizard')
        # Brew Potion becomes selectable at caster level 3.
        self.assertEqual(self._feat_check('brew-potion', 3, 3, feats)['status'], 'eligible')
        feats.append('brew-potion')

        # ---- Crafting under the ledger: the no-delevel rule ---------------
        wizard = dict(classChoices=choices, xp=xp, featChoices=[dict(featId=f) for f in feats],
                      levelGrantsByLevel=grants_ledger)
        # At exactly the floor, any XP cost would cost a level: refused.
        with self.assertRaisesRegex(ValueError, 'cannot pay the 6 XP without losing a level'):
            start_creation_job(CORE, staff_state, 'adalrik', now=dict(gameSeconds=NOW), feat_id='brew-potion',
                               creator=dict(featIds=['brew-potion'], casterLevel=3,
                                            availableSpellIds=['cure-light-wounds']),
                               spell_id='cure-light-wounds', caster_level=3,
                               targets_creatures=True,
                               creator_xp=wizard['xp'], creator_character_level=3)
        # Overshoot the floor within the single-award retention cap: 2999 XP
        # of surplus above level 3's floor (level 4 begins at 6000).
        out = advance_level_history(CORE, choices, wizard['xp'], 2999)
        self.assertEqual(out['characterLevel'], 3, 'the overshoot stays inside level 3')
        wizard['xp'] = out['xp']
        self.assertEqual(wizard['xp'], 5999)
        self.assertIsNone(out.get('discardedXp') or None)
        potion_state = start_creation_job(CORE, staff_state, 'adalrik', now=dict(gameSeconds=NOW),
                                          feat_id='brew-potion',
                                          creator=dict(featIds=['brew-potion'], casterLevel=3,
                                                       availableSpellIds=['cure-light-wounds']),
                                          spell_id='cure-light-wounds', caster_level=3,
                                          targets_creatures=True,
                                          creator_xp=wizard['xp'], creator_character_level=3)
        job = potion_state['craftingJob']
        self.assertEqual((job['xpDebit'], job['creatorXpAfterDebit']), (6, 5993))
        self.assertEqual(potion_state['balancesCp']['adalrik'], 100000 - 1500 - 7500)
        potion_state = work_on_job(CORE, potion_state, now=dict(gameSeconds=NOW + 86400), days=1)
        potion_state, potion_key = complete_creation_job(CORE, potion_state, 'adalrik',
                                                         now=dict(gameSeconds=NOW + 172800))
        self.assertIn(potion_key, potion_state['itemsByInstanceId'])
        # The machine records the debit; the caller commits it to the record.
        wizard['xp'] = job['creatorXpAfterDebit']
        # A scroll the same way (shield, caster level 3: 1 * 3 * 25 gp).
        scroll_state = start_creation_job(CORE, potion_state, 'adalrik', now=dict(gameSeconds=NOW),
                                          feat_id='scribe-scroll',
                                          creator=dict(featIds=['scribe-scroll'], casterLevel=3,
                                                       availableSpellIds=['shield']),
                                          spell_id='shield', caster_level=3,
                                          creator_xp=5993, creator_character_level=3)
        self.assertEqual(scroll_state['craftingJob']['xpDebit'], 3)
        self.assertEqual(scroll_state['balancesCp']['adalrik'], 91000 - 3750)
        scroll_job = scroll_state['craftingJob']
        scroll_state = work_on_job(CORE, scroll_state, now=dict(gameSeconds=NOW + 86400), days=1)
        scroll_state, scroll_key = complete_creation_job(CORE, scroll_state, 'adalrik',
                                                         now=dict(gameSeconds=NOW + 172800))
        self.assertIn(scroll_key, scroll_state['itemsByInstanceId'])
        wizard['xp'] = scroll_job['creatorXpAfterDebit']
        self.assertEqual(wizard['xp'], 5990)

        # ---- The sale economy: mundane gear at half, magic never ----------
        sale_state, receipt = sell_items(CORE, scroll_state, 'adalrik', 'merchant-x',
                                         [key for key in scroll_state['itemsByInstanceId']
                                          if scroll_state['itemsByInstanceId'][key]['itemId'] == 'weapon:longsword'],
                                         sale_confirmed=True)
        self.assertEqual(receipt['totalCp'], 750)
        self.assertEqual(sale_state['balancesCp']['adalrik'], 87250 + 750)
        potion_instance_keys = [key for key, inst in sale_state['itemsByInstanceId'].items()
                                if inst['itemId'] == 'magic:potions-oils:cure-light-wounds-potion']
        with self.assertRaisesRegex(ValueError, 'no listed sale basis'):
            sell_items(CORE, sale_state, 'adalrik', 'merchant-x', potion_instance_keys,
                       sale_confirmed=True)

        # ---- Combat on the clock: declare, feint, strike ------------------
        encounter, _ = start_next_turn(new_encounter(['adalrik', 'orc']))
        encounter = spend_action(encounter, 'standard')
        trade = power_attack_trade(CORE, bab=1, amount=1)
        self.assertEqual((trade['attackPenalty'], trade['meleeDamageBonus']), (-1, 1))
        sheet = derive_sheet(CORE, replay_level_history(CORE, ['wizard'] * 3), 'human', SCORES,
                             feat_ids=['power-attack'], inventory_state=staff_state,
                             actor_id='adalrik')
        line = [w for w in sheet['attacks'] if w.get('itemId') == 'weapon:quarterstaff'][0]
        self.assertEqual((line['breakdown']['ability'], line['breakdown']['proficiency']), (1, 0))
        feint = resolve_feint(CORE,
                              attacker=dict(sizeId='medium', bab=1, featIds=(), armed=True,
                                            bluffModifier=4, weaponDamageTypes=('bludgeoning',)),
                              defender=dict(sizeId='medium', bab=1, featIds=(), armed=True,
                                            senseMotiveModifier=5, weaponDamageTypes=('slashing',)),
                              attacker_roll=14)
        self.assertEqual(feint['outcome'], 'deceived')

        # ---- Energy drain: midpoint XP, gated crafting, restoration -------
        levels = create_drain_levels(CORE['mechanics']['negativeLevels'], 'wraith-hit', 2,
                                     NOW + 4000, kind='creature', save_dc=15)['levels']
        drained = commit_negative_levels(CORE, wizard, levels, NOW + 4000)
        due = levels[0]['saveDueAtSeconds']
        self.assertEqual(due, NOW + 4000 + 86400, 'the drain save is due 24 hours on')
        for record in levels:
            drained = resolve_character_drain_save(CORE, drained, record['id'], due, 14)
        self.assertEqual(projected_history(CORE, drained)['characterLevel'], 1)
        # The corpus rule: XP set to the midpoint of the previous level —
        # here (minimum_xp(1) + minimum_xp(2)) // 2 = 500.
        self.assertEqual(effective_xp(drained), (minimum_xp(1, TRACK) + minimum_xp(2, TRACK)) // 2)
        self.assertEqual(drained['xp'], 5990, 'the real ledger is intact; the override governs')
        # The drained creator's caster level is honestly 1st: the feat's own
        # prerequisite gate refuses the potion before any XP moves.
        with self.assertRaisesRegex(ValueError, 'requires caster level 3'):
            start_creation_job(CORE, sale_state, 'adalrik', now=dict(gameSeconds=due + 4000),
                               feat_id='brew-potion',
                               creator=dict(featIds=['brew-potion'], casterLevel=1,
                                            availableSpellIds=['cure-light-wounds']),
                               spell_id='cure-light-wounds', caster_level=1,
                               targets_creatures=True,
                               creator_xp=effective_xp(drained), creator_character_level=1)
        # Restoration carries no XP cost in this corpus ('This spell has no
        # XP cost', SPELLBOOK.txt) — the bake types xpCost 0 faithfully — and
        # restores at most one drained level per casting ('restores at most
        # one actual level lost to energy drain per casting'), so the party
        # cleric casts twice. The corpus's own XP rule rides each restore:
        # 'exactly the minimum number of experience points necessary'.
        cleric = dict(classChoices=['cleric'] * 7, xp=21500)
        first = commit_restoration_cast(CORE, cleric, drained, 'restoration', due + 4000, 7)
        self.assertEqual(first['caster']['xp'], 21500)
        half = first['recipient']
        self.assertEqual(projected_history(CORE, half)['characterLevel'], 2)
        self.assertEqual(len(half['drainedLevels']), 1)
        self.assertEqual(effective_xp(half), minimum_xp(2, TRACK))
        second = commit_restoration_cast(CORE, cleric, half, 'restoration', due + 5000, 7)
        restored = second['recipient']
        self.assertEqual(projected_history(CORE, restored)['characterLevel'], 3)
        self.assertEqual(effective_xp(restored), minimum_xp(3, TRACK))
        self.assertEqual(restored['drainedLevels'], [])

    def test_awards_discard_beyond_the_single_award_cap(self):
        out = advance_level_history(CORE, ['wizard'], 0, 5000, class_id='wizard')
        self.assertEqual((out['characterLevel'], out['xp']), (2, 2999))
        self.assertEqual(out['discardedXp'], 2001)
        self.assertEqual(minimum_xp(3, TRACK), 3000)
