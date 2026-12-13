"""Build and read the declarative tooltip catalogue embedded in dnd-core."""


def pointer(document, path):
    value = document
    for part in path[1:].split('/') if path else ():
        key = part.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _label(key):
    import re
    return re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', key).replace('-', ' ').capitalize()


def _escape(key):
    return str(key).replace('~', '~0').replace('/', '~1')


def _index_records(entries, value, path, namespace):
    """Index rule records and named policy branches, not individual table cells."""
    if isinstance(value, list):
        for index, record in enumerate(value):
            if isinstance(record, dict) and record.get('id'):
                _index_records(entries, record, f'{path}/{index}', f'{namespace}/{_escape(record["id"])}')
        return
    if not isinstance(value, dict):
        return
    if namespace in entries:
        raise ValueError(f'Duplicate tooltip record ID: {namespace}')
    title = next((value[key] for key in ('name', 'title', 'sectionTitle')
                  if isinstance(value.get(key), str)), _label(namespace.rsplit('/', 1)[-1]))
    entry = entries[namespace] = dict(title=title, kind='reference', corePath=path)
    for key in ('summary', 'shortDescription', 'description', 'desc', 'benefitText', 'text'):
        if isinstance(value.get(key), str) and value[key].strip():
            entry['textPath'] = f'{path}/{key}'
            break
    for key in ('source', 'file', 'roleFlagsSource'):
        if value.get(key):
            entry['sourcePath'] = f'{path}/{key}'
            break
    for key, child in value.items():
        if key not in {'source', 'sources', 'table', 'tables', 'text', 'raw', 'references',
                       'sourceById', 'attackProfiles'} and (
                isinstance(child, dict) or isinstance(child, list) and any(
                    isinstance(row, dict) and row.get('id') for row in child)):
            escaped = _escape(key)
            _index_records(entries, child, f'{path}/{escaped}', f'{namespace}/{escaped}')


def build_tooltips(core):
    """Index all rule domains; do not turn raw canon or mixed collections into automation."""
    sections = ('progression', 'skills', 'magic', 'effects', 'mechanics', 'feats',
                'inventory', 'companions', 'positioning', 'rulesets', 'referenceIndexes')
    entries = {}
    for section in sections:
        for key in core[section]:
            path = f'/{section}/{key}'
            entries[f'{section}.{key}'] = dict(title=_label(key), kind='reference', corePath=path)
            value = core[section][key]
            records = {}
            _index_records(records, value, path, f'{section}.{key}')
            entries.update(records)
    for file in core['sources']:
        key = _escape(file)
        entries[f'canon/{key}'] = dict(title=file, kind='reference', corePath=f'/sources/{key}',
                                      sourcePath=f'/sources/{key}/file')
    # Bind to existing projections, not copies of the computations or DC tables.
    contexts = {
        'treasure-preview': ('Treasure preview (DM)', '/sources/TREASURE TABLES.txt',
                             ('level', 'treasureValue.baseLevel', 'treasureValue.additionalMajorItems',
                              'goods.totalValueGp', 'followUpRequired')),
        'treasure-good': ('Treasure appraisal (DM)', '/sources/TREASURE TABLES.txt',
                          ('name', 'description', 'valueGp', 'weightLb', 'weightBasis.status',
                           'weightBasis.modelId', 'weightBasis.method', 'weightBasis.reason',
                           'weightBasis.size', 'weightBasis.equivalentDiameterIn',
                           'weightBasis.sizeProfile', 'weightBasis.volumeIn3', 'weightBasis.material',
                           'weightBasis.materialCategoryId', 'weightBasis.materialCategory',
                           'weightBasis.materialValueMultiplier', 'weightBasis.decorativeMaterial',
                           'weightBasis.materialBasis', 'weightBasis.materialNote',
                           'weightBasis.materialFamily',
                           'weightBasis.densityGPerCm3',
                           'weightBasis.densityLbPerIn3', 'weightBasis.source')),
        'driven-work': ('Command a puller to Work', '/inventory/pulledVehicleRules/driverAssignment',
                        ('status', 'blockerIds', 'actorId', 'targetId', 'action', 'check.skillId', 'check.dc')),
        'cleric-deity': ('Name this cleric\'s deity (DM fiat)', '/mechanics/alignmentsById',
                         ('status', 'clericAlignmentName', 'domainNames', 'deity.alignmentCandidates',
                          'deity.requiredDomainIds', 'deity.neutralClericRequiresNeutralDeity', 'prompt')),
        'creature-modifier-review': ('Creature modifiers and source overlap', '/companions/creaturesById',
                                    ('sizeId', 'creatureEffectOverlayApplied', 'pendingCreatureEffects', 'naturalWeapons',
                                     'skillAdvancement', 'bonusHdAdvancement.featPrerequisitesNeedingReview', 'needsReview')),
        'creature-roles': ('Creature roles and default tricks', '/companions/creaturesById',
                           ('roleFlags', 'defaultTrickIds', 'paladinMountRequiresApproval')),
        'bestiary-attacks': ('Creature attack options', '/companions/monstersById',
                             ('attackProfiles.attack', 'attackProfiles.fullAttack', 'dragonAttacks')),
        'item-custody': ('Inventory and dropped gear', '/inventory/custodyRules',
                         ('carrierAvailable', 'carriedInstanceIds', 'droppedInstanceIds', 'storedInstanceIds',
                          'carriedWeightLb', 'unknownWeightInstanceIds', 'magicItemsByInstanceId')),
        'item-leave-behind': ('Leave gear behind', '/inventory/custodyRules/worldStorage',
                              ('locationId', 'items', 'requiresContentsConfirmation')),
        'purse': ('Purse', '/inventory/tradeRules/purse', ('balanceCp', 'denominations')),
        'item-sale': ('Sell equipment', '/inventory/tradeRules/sale',
                      ('lines', 'totalCp', 'balanceCp', 'resultingBalanceCp')),
        'magic-weapon-attack': ('Magic weapon attack', '/inventory/magicItemCreation/effectsById',
                                ('attackBonus', 'strengthDamageModifier', 'strengthRatingAttackPenalty', 'totalWeaponDamageModifier',
                                 'weaponDamageModifier', 'damageBypassTags', 'extraDamageDice',
                                 'onHitPropertyEffects', 'criticalPropertySaves', 'propertyReviewIds', 'nonlethal')),
        'worn-equipment-profile': ('Fitted equipment', '/inventory/equipmentSizeRules',
                                   ('armorCheckPenalty', 'maxDexBonus', 'arcaneSpellFailurePercent',
                                    'effectiveArmorBand', 'nonmetalArmor')),
        'campaign-time-advance': ('Advance campaign time', '/mechanics/timing/campaignAdvance',
                                 ('gameSeconds', 'dayId', 'elapsedSeconds', 'remainingSeconds',
                                  'requestedGameSeconds', 'dueDeadlines')),
        'wondrous-item-use': ('Wondrous item', '/inventory/wondrousItemTables',
                              ('itemId', 'itemInstanceId', 'recipientId', 'spellId', 'expiry', 'modifier', 'resolution', 'source')),
        'magic-item-use': ('Use a magic item', '/inventory/magicAccessoryTables',
                           ('spellId', 'powerId', 'casterLevel', 'saveDc', 'action', 'provokes',
                            'chargeCost', 'remainingCharges', 'activationCheck', 'blockerIds',
                            'casterLevelCheckDc', 'arcaneSpellFailureApplies', 'qualifierText', 'source')),
        'magic-item-defenses': ('Magic item defenses', '/inventory/magicItemCreation/effectsById',
                                ('energyResistance', 'fortificationPercent', 'spellResistance', 'sources')),
        'magic-full-attack': ('Extra full-attack options', '/inventory/magicItemCreation/effectsById/weapon-speed',
                              ('speedWeaponChoices', 'maxNonStackingExtraAttacks', 'hasteSuppliesExtraAttack')),
        'magic-item-creation': ('Compose a magic item', '/inventory/magicItemCreation',
                                ('status', 'blockerIds', 'missingFactIds', 'proposal', 'enhancementBonus', 'effectiveBonus', 'priceQuote', 'manualPropertyIds', 'canCraft', 'canRegisterLoot')),
        'skill-sheet': ('Skills and check restrictions', '/skills/skills',
                        ('skillTotals', 'skillCheckLimitsBySkillId', 'purchasedLanguages',
                         'skillsBlockedWhileRaging',
                         'armorCheckPenalty', 'landSpeedFt', 'situationalBonuses')),
        'language-sheet': ('Languages known', '/skills/skills',
                           ('race', 'intBonus', 'class', 'purchased', 'spoken', 'literacy')),
        'skill-tool-check': ('Tool modifiers for this check', '/inventory/skillTools',
                             ('amount', 'applied', 'penalty', 'missingFactIds')),
        'item-purchase': ('Purchase equipment', '/inventory/purchaseRules',
                          ('lines', 'totalCp', 'fundsCp', 'canAfford', 'shortfallCp', 'remainingCp')),
        'vehicle-load': ('Vehicle load', '/inventory/pulledVehicleRules',
                         ('canPull', 'pullingCapacityLb', 'totalWeightLb', 'remainingCargoLb', 'pullerCarriedWeightLb', 'overloadedPullerIds')),
        'paladin-mount-service': ('Paladin special mount', '/companions/paladinMountService',
                                 ('active', 'gearAccessible', 'remainingSeconds', 'callBlockerIds',
                                  'callAction', 'dismissAction', 'durationHours', 'deathPenalty')),
        'mounted': ('Riding this creature', '/mechanics/mountedCombat',
                    ('status', 'blockedReasons', 'mountedLoadLb', 'rideModifier', 'controlInBattleDc', 'combatRidingBlocked')),
        'animal-companion': ('Animal companion feature', '/companions/animalCompanionAcquisition',
                             ('enabled', 'effectiveDruidLevel', 'qualifyingClassIds', 'classContributions')),
        'companion-choice': ('Acquire an animal companion', '/companions/animalCompanionAcquisition',
                             ('status', 'reasonIds', 'minimumEffectiveDruidLevel', 'effectiveCompanionLevel')),
        'improved-familiar': ('Improved Familiar eligibility', '/companions/improvedFamiliarOptionsById',
                              ('status', 'failed', 'needsReview')),
        'animal-training': ('Train an animal', '/skills/animalTraining', ('dc', 'checkAtHours', 'totalHours')),
        'spell-casting': ('Cast this spell', '/magic/castingPoliciesByClassId',
                          ('mode', 'requiredSlotLevel', 'saveDc', 'castingTime', 'componentCheck',
                           'transforms.provokes', 'transforms.quickenRodSpontaneousNote')),
        'aerial-movement': ('Airborne movement modes', '/mechanics/aerialMovement/spellModeInteraction',
                            ('aerialModesById', 'speedsById', 'needsReview')),
        'aerial-end': ('A flight mode ends', '/mechanics/aerialMovement/spellModeInteraction',
                       ('outcome', 'availableModeIds', 'uncertainModeIds', 'modeId',
                        'dice', 'feetPerRound', 'fallDistanceFt', 'damageRule')),
        'feat-ability-prerequisite': ('Ability score for feat prerequisites', '/feats/prerequisitePolicy',
                                      ('status', 'failed', 'needsReview')),
        'prestige-admission': ('Prestige class admission', '/progression/classes',
                               ('classId', 'status', 'failed', 'needsReview')),
        'barding-fit': ('Barding fit', '/mechanics/mountedCombat/bardingFitPolicy',
                        ('status', 'blockedReasons', 'barding', 'needsReview')),
        'feat-selection': ('Feat prerequisites', '/feats/byId', ('status', 'failed', 'needsReview')),
        'spell-components': ('Spell components and concentration', '/magic/componentRules',
                             ('status', 'blockedReasons', 'concentrationDc', 'failureChancePercent')),
        'encounter-clock': ('Encounter clock', '/mechanics/timing',
                            ('round', 'initiativeIndex', 'phase', 'gameSeconds')),
        'damage-resolution': ('Damage taken', '/mechanics/injury',
                              ('applied', 'weaponPrevented', 'energyPrevented', 'wardPrevented',
                               'temporaryHpAbsorbed', 'conditionIds')),
        'negative-levels': ('Negative level effects', '/mechanics/negativeLevels',
                            ('count', 'effectiveLevel', 'modifiers', 'hitPointPenalty', 'slain')),
        'two-weapon-attack': ('Two-weapon attack', '/inventory/equipmentSlots',
                             ('action', 'doubleWeapon', 'mainHandPenalty', 'offHandPenalty')),
    }
    for key, (title, path, fields) in contexts.items():
        entries[key] = dict(title=title, kind='projection', corePath=path,
                            fields=[dict(path='/' + field.replace('.', '/'), label=_label(field.split('.')[-1]))
                                    for field in fields])
    eyes_path = '/inventory/itemsById/magic:wondrous:eyes-of-the-eagle'
    if 'magic:wondrous:eyes-of-the-eagle' in core['inventory']['itemsById']:
        entries['eyes-of-the-eagle-pair'] = dict(title='Eyes of the Eagle: matched lenses', kind='projection',
            corePath=eyes_path + '/pairedWear', textPath=eyes_path + '/pairedWear/summary',
            sourcePath=eyes_path + '/source', fields=[
                dict(path='/pairWorn', label='Pair worn'), dict(path='/pieceCount', label='Lenses in set'),
                dict(path='/modifiers/0/amount', label='Active Spot competence bonus')])
    return dict(version=1, byId=entries)


def tooltip(core, tooltip_id, projection=None):
    """Resolve display rows only; missing projection facts are not false or zero."""
    entry = core['ruleTooltips']['byId'][tooltip_id]
    rows = []
    for field in entry.get('fields', ()):
        try:
            value = pointer(projection or {}, field['path'])
        except (KeyError, IndexError, TypeError):
            continue
        rows.append(dict(label=field['label'], value=value))
    result = dict(id=tooltip_id, title=entry['title'], kind=entry['kind'],
                  corePath=entry['corePath'], rows=rows)
    for field in ('text', 'source'):
        if field + 'Path' in entry:
            result[field] = pointer(core, entry[field + 'Path'])
    return result
