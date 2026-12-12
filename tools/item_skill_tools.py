"""Catalogue and project skill equipment only for a declared check and use."""
import re


def catalog(items, lines, source):
    file = 'SKILLS.txt'
    def rule(fragment, pattern=r'\+(\d+) circumstance bonus'):
        (line, text), = ((i, text) for i, text in enumerate(lines(file), 1) if fragment in text)
        return dict(amount=int(re.search(pattern, text)[1]), source=source(file, line=line))

    rows = {}
    def add(item_id, skill_id, value, **requirements):
        if item_id not in items:
            raise ValueError(f'Unknown skill tool: {item_id}')
        rows.setdefault(item_id, []).append(dict(value, skillId=skill_id, **requirements))

    for item_id, skill_id, fragment in (
        ('gear:climber-s-kit', 'climb', 'kit gives you a +2 circumstance bonus on Climb'),
        ('gear:healer-s-kit', 'heal', 'kit gives you a +2 circumstance bonus on Heal'),
        ('gear:disguise-kit', 'disguise', 'use of a disguise kit provides'),
        ('gear:artisan-s-tools-masterwork', 'craft', 'masterwork artisan\'s tools provide'),
        ('gear:alchemist-s-lab', 'craft', 'maintaining an alchemist\'s lab grants'),
        ('gear:rope-silk-50-ft', 'use-rope', 'A silk rope gives you'),
    ):
        requirements = {'requiredSpecialtyId': 'alchemy'} if item_id == 'gear:alchemist-s-lab' else {}
        if item_id == 'gear:artisan-s-tools-masterwork':
            requirements['requiredFactId'] = 'appropriateTools'
        add(item_id, skill_id, rule(fragment), **requirements)
    for item_id, fact, pattern in (
        ('gear:magnifying-glass', 'smallOrDetailedItem', r'magnifying glass gives you a \+(\d+)'),
        ('gear:scale-merchant-s', 'valuedByWeight', r"merchant's scale gives you a \+(\d+)"),
    ):
        add(item_id, 'appraise', rule('magnifying glass gives you', pattern),
            requiredFactId=fact, stackingGroup=item_id)
    for skill, fragment in (('disable-device', 'The use of masterwork thieves\' tools enables'),
                            ('open-lock', 'If you use masterwork thieves\' tools')):
        add('gear:thieves-tools-masterwork', skill, rule(fragment))
    instruments = [key for key, item in items.items() if key.endswith('-masterwork') and
                   (item['category'] == 'Musical Instrument' or key == 'gear:musical-instrument-masterwork')]
    for item_id in instruments:
        add(item_id, 'perform', rule('A masterwork musical instrument'), requiredFactId='performanceUsesInstrument')
    inference = {'amount': 2, 'basis': 'campaign-inference', 'source': source('ITEM SHEET RULES.txt', line=3)}
    add('gear:tool-masterwork', '*', inference, requiredFactId='appropriateMasterworkTool')
    penalties = {skill: rule(fragment, r'[–-](\d+) circumstance penalty') for skill, fragment in (
        ('craft', 'If improvised tools are used'), ('disable-device', 'Attempting a Disable Device check without'),
        ('open-lock', 'Attempting an Open Lock check without'))}
    return dict(byItemId=rows, penaltiesBySkillId=penalties)


def project_tool_check(core, items_by_instance, skill_id, use):
    """Select carried instances in actual use; do not give bonuses from ownership alone."""
    rules = core['inventory']['skillTools']
    tool_ids = tuple(use.get('instanceIds', ()))
    if len(tool_ids) != len(set(tool_ids)):
        raise ValueError('List each tool instance only once for the check')
    groups, review, chosen = {}, [], []
    facts = use.get('facts', {})
    for instance_id in tool_ids:
        if instance_id not in items_by_instance:
            raise ValueError('A selected skill tool is not accessible on this sheet')
        item_id = items_by_instance[instance_id]
        for row in rules['byItemId'].get(item_id, ()):
            if row['skillId'] not in ('*', skill_id):
                continue
            if row.get('requiredSpecialtyId') and row['requiredSpecialtyId'] != use.get('specialtyId'):
                continue
            if (fact := row.get('requiredFactId')) and facts.get(fact) is not True:
                if fact not in facts:
                    review.append(fact)
                continue
            group = row.get('stackingGroup', 'ordinary-tool')
            if row['amount'] > groups.get(group, {}).get('amount', 0):
                groups[group] = dict(row, instanceId=instance_id)
        chosen.append(item_id)
    penalty = None
    if use.get('improvisedTools') and skill_id in rules['penaltiesBySkillId']:
        if skill_id == 'craft' or not {'gear:thieves-tools', 'gear:thieves-tools-masterwork'} & set(chosen):
            penalty = rules['penaltiesBySkillId'][skill_id]
    if penalty and groups:
        raise ValueError('Choose either an appropriate tool or an improvised-tool check')
    return dict(amount=sum(row['amount'] for row in groups.values()) - (penalty or {}).get('amount', 0),
                applied=list(groups.values()), penalty=penalty, missingFactIds=list(dict.fromkeys(review)))
