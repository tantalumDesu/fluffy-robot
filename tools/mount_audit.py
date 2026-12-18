"""Mount-system audit: the beast/mount sheets, role flags, acquisition paths,
and the paladin mount service, checked against each other.

Where tools/srd_audit.py structurally gates the mount sheets'
transcription through the shared fail-closed readers, this tool checks the mount system's internal
coherence on the organized core: role flags against acquisition modes,
purchase records against the sheets' price prose, the campaign ruling's
deferral against the roles table, training purposes against the working-stock
rule, carrying capacity and barding coverage (the custody/load gaps, reported
as the work list, never silently), and a progression census over the sheets'
own numbers (fail closed — a wrong census is a finding, not an auto-error).

Protocol (binding, same house rules as the SRD audit): a finding is a
question, not an error. Fix only genuine contradictions in the source files;
record every intended fail-closed gap in the EXPECTED_* constants with its
reason; never bulk-edit a file from the report. Findings carry a kind —
`contradiction` (the data disagrees with itself or with a recorded rule) or
`gap` (a recorded, intended fail-closed absence, reported so it can never
rot silently). `python -m tools.mount_audit --check` exits 1 on any
contradiction, 2 without an organized core.

The companion files (ANIMAL COMPANIONS.txt, ALTERNATIVE ANIMAL COMPANIONS.txt,
FAMILIARS.txt) are typed by the same sheet pipeline but not yet SRD-gated;
gating them is the audit's standing next step.
"""
import json
import math
import re

try:
    from .ability_scores import ability_modifier
except ImportError:  # bare-import fallback
    from ability_scores import ability_modifier
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from . import pack_animals
    from . import srd_audit
    from .core_cache import load_core
    from .mounted import mount_candidates
except ImportError:  # bare-import fallback
    import pack_animals
    import srd_audit
    from core_cache import load_core
    from mounted import mount_candidates

SHEET_FILES = ('BEASTS OF BURDEN.txt', 'WAR MOUNTS.txt', 'UNUSUAL MOUNTS.txt')

try:
    from . import carrying_capacity
except ImportError:  # bare-import fallback
    import carrying_capacity

# The 3.5 grapple size modifiers, for the sheets' grapple census.
GRAPPLE_SIZE = {'fine': -16, 'diminutive': -12, 'tiny': -8, 'small': -4,
                'medium': 0, 'large': +4, 'huge': +8, 'gargantuan': +12,
                'colossal': +16}

# Intended fail-closed gaps, each with its reason. A gap outside these
# sets is a contradiction the DM must adjudicate.
EXPECTED_DM_ONLY_ACQUISITION = {
    'celestial-charger': 'no purchase prices or training prose exist for the '
                         'charger sheet; acquisition is a DM ruling',
    'monstrous-spider-large': 'no purchase prices or training prose exist for '
                              'the spider sheet; acquisition is a DM ruling',
    'unicorn': 'no purchase prices or training prose exist for the unicorn '
               'sheet; acquisition is a DM ruling',
}

# Official printed capacity lines that do not follow the derivation from the
# entry's own stat block (see carrying_capacity.PROSE_QUIRK_EXCEPTIONS): the
# transcribed prose stands, the audit records the quirk instead of flagging it.
PROSE_QUIRKS = carrying_capacity.PROSE_QUIRK_EXCEPTIONS

EXPECTED_BARDING_SIZE_GAPS = {
    'small': 'the equipment-sheet barding table prices Medium and Large '
             'armor only; Small mounts (badger, riding dog, dire rat, '
             'viper) have no barding entries',
    'huge': 'the equipment-sheet barding table prices Medium and Large '
            'armor only; Huge mounts (elephant, triceratops, tyrannosaurus, '
            'giant crocodile, ...) have no barding entries',
    'tiny': 'the equipment-sheet barding table prices Medium and Large '
            'armor only; Tiny mounts (hawk, owl) have no barding entries',
}

# The sheet creatures' BAB progressions, with the charger's hybrid the one
# exception (8 magical-beast HD at 1:1 plus 7 cleric levels at 3/4).
ANIMAL_SHEET_BAB = {'donkey', 'mule', 'ox', 'warpony', 'warhorse-light',
                    'warhorse-heavy'}
MAGICAL_SHEET_BAB = {'griffon', 'pegasus', 'eagle-giant', 'owl-giant',
                     'unicorn'}
VERMIN_SHEET_BAB = {'giant-wasp', 'monstrous-spider-large'}

# The official charger entry's own hit-point arithmetic rounds the d10
# averages up (8x6 + 7x4.5 + 75 = 155, the printed value); the standard
# floor-per-die census yields 150, so the charger's hp is a recorded
# document-verbatim exception.
EXPECTED_HP_EXCEPTIONS = {'celestial-charger'}

WORKING_STOCK = ('donkey', 'mule', 'ox', 'horse-light', 'horse-heavy', 'pony')


def _hit_dice_total(hit_dice_text):
    return sum(int(d) for d in re.findall(r'(\d+)d\d+', hit_dice_text))


def _sheet_records():
    records = {}
    for file_name in SHEET_FILES:
        lines = srd_audit.canon_lines(file_name)
        for record in pack_animals.beasts(
                lambda _file: lines,
                unusual_mounts=file_name == 'UNUSUAL MOUNTS.txt',
                war_mounts=file_name == 'WAR MOUNTS.txt'):
            records[record['id']] = dict(record, sheetFile=file_name)
    return records


def _flagged_mounts(core):
    """Every mount-flagged definition across both registries: the creature
    catalog (creaturesById) and the standalone improved-familiar definitions
    (improvedFamiliarsById entries without a creatureId — the hippogriff)."""
    flagged = {creature_id: record for creature_id, record
               in core['companions']['creaturesById'].items()
               if 'mount' in record.get('roleFlags', ())}
    for creature_id, record in (core['companions'].get('improvedFamiliarOptionsById', {})
                                .items()):
        if 'creatureId' not in record and 'mount' in record.get('roleFlags', ()):
            flagged[creature_id] = record
    return flagged


def check_role_flags(core):
    """Paladin-mount implies mount; flagged creatures carry their typed
    profile, size, and sources."""
    findings = []
    for creature_id, record in _flagged_mounts(core).items():
        flags = record.get('roleFlags', [])
        if 'paladin-mount' in flags and 'mount' not in flags:
            findings.append(('contradiction',
                             f'{creature_id}: paladin-mount without the mount flag'))
        for field in ('mountProfile', 'sizeId', 'source', 'roleFlagsSource'):
            if field not in record:
                findings.append(('contradiction',
                                 f'{creature_id}: flagged creature lacks typed {field}'))
    return findings


def check_acquisition_modes(core):
    """Every mount-flagged creature has known acquisition modes; paladin-only
    acquisition is exactly the recorded DM-ruling set."""
    findings = []
    candidates = mount_candidates(core, {'classLevels': {'paladin': 0}},
                                  rider_size_id='medium')
    for creature_id, record in _flagged_mounts(core).items():
        candidate = candidates.get(creature_id)
        if candidate is None:
            findings.append(('contradiction',
                             f'{creature_id}: mount-flagged but absent from '
                             'mount_candidates'))
            continue
        modes = set(candidate['acquisitionModes'])
        unknown = modes - {'purchase', 'paladin-mount', 'animal-companion',
                           'improved-familiar'}
        if unknown:
            findings.append(('contradiction',
                             f'{creature_id}: unknown acquisition modes {sorted(unknown)}'))
        if not modes:
            findings.append(('contradiction',
                             f'{creature_id}: mount-flagged with no acquisition mode'))
        elif modes == {'paladin-mount'}:
            if creature_id not in EXPECTED_DM_ONLY_ACQUISITION:
                findings.append(('contradiction',
                                 f'{creature_id}: acquisition is paladin-mount only, '
                                 'which is not a recorded DM-ruling gap'))
        elif creature_id in EXPECTED_DM_ONLY_ACQUISITION:
            findings.append(('contradiction',
                             f'{creature_id}: recorded as a DM-ruling gap but has '
                             f'modes {sorted(modes)}'))
    return findings


def check_purchase_coherence(core):
    """Purchase records match the sheets' price prose: priced sheets have egg
    and young records, unpriced sheets are the recorded DM-ruling set."""
    findings = []
    catalog = core['companions']
    flagged = set(_flagged_mounts(core))
    priced = {}
    for record in catalog['unusualMountPurchasesById'].values():
        if record['creatureId'] not in flagged:
            findings.append(('contradiction',
                             f"{record['id']}: purchase record for an unflagged creature"))
        priced.setdefault(record['creatureId'], []).append(record['id'])
    sheets = _sheet_records()
    with_prices = {creature_id for creature_id, sheet in sheets.items()
                   if 'are worth' in sheet.get('raw', '')}
    if priced and set(priced) - (with_prices | {'hippogriff'}):
        findings.append(('contradiction',
                         f'purchase records without sheet price prose: '
                         f'{sorted(set(priced) - (with_prices | {"hippogriff"}))}'))
    for creature_id in sorted(with_prices - set(priced)):
        findings.append(('contradiction',
                         f'{creature_id}: sheet carries egg/young prices but no '
                         'purchase records'))
    for creature_id in sorted(with_prices & set(priced)):
        stages = priced[creature_id]
        if {record.rsplit('-', 1)[-1] for record in stages} != {'egg', 'young'}:
            findings.append(('contradiction',
                             f'{creature_id}: expected egg and young purchase '
                             f'records, found {sorted(stages)}'))
    return findings


def check_ruling_deferral(core):
    """Sheet creatures without mount eligibility are exactly the ruling-
    deferred giant wasp, named in the campaign ruling and marked no/no."""
    findings = []
    roles = ROOT.joinpath('HOUSE', 'CREATURE ROLES.txt').read_text(encoding='utf-8')
    ruling = next((line for line in roles.splitlines()
                   if line.startswith('Campaign ruling: Any creature flagged as a mount')),
                  None)
    if ruling is None:
        return [('contradiction', 'the campaign ruling line is missing from '
                                  'CREATURE ROLES.txt')]
    wasp_row = next((line.split('\t') for line in roles.splitlines()
                     if line.startswith('Giant Wasp\t')), None)
    for creature_id, sheet in sorted(_sheet_records().items()):
        flags = core['companions']['creaturesById'][creature_id].get('roleFlags', [])
        if 'mount' in flags:
            continue
        if creature_id != 'giant-wasp':
            findings.append(('contradiction',
                             f'{creature_id}: mount-sheet creature without mount '
                             'eligibility is not the ruling-deferred wasp'))
            continue
        if 'giant wasp' not in ruling.lower():
            findings.append(('contradiction',
                             'the campaign ruling does not name the deferred giant wasp'))
        if not wasp_row or wasp_row[2] != 'no' or wasp_row[-1] != 'no':
            findings.append(('contradiction',
                             'the giant wasp roles row is not the deferral '
                             '(mount and paladin columns must be no)'))
    return findings


def check_training_policy(core):
    """War stock trains combat-riding, riding stock riding, working stock
    untrained; pack profiles cover exactly the working stock."""
    findings = []
    expected = {'warhorse-light': 'combat-riding', 'warhorse-heavy': 'combat-riding',
                'warpony': 'combat-riding', 'horse-light': 'riding',
                'horse-heavy': 'riding', 'pony': 'riding',
                'donkey': None, 'mule': None, 'ox': None}
    pack = core['inventory'].get('packAnimalsById', {})
    items = core['inventory']['itemsById']
    for creature_id, purpose in expected.items():
        item = next((entry for entry in items.values()
                     if entry.get('creatureId') == creature_id), None)
        if item is None:
            findings.append(('contradiction', f'{creature_id}: no purchase item'))
            continue
        if item.get('trainingPurposeId') != purpose:
            findings.append(('contradiction',
                             f"{creature_id}: purchase item trains "
                             f"{item.get('trainingPurposeId')!r}, expected {purpose!r}"))
        is_pack = creature_id in WORKING_STOCK
        if is_pack and creature_id not in pack:
            findings.append(('contradiction',
                             f'{creature_id}: working stock without a pack profile'))
        if not is_pack and creature_id in pack:
            findings.append(('contradiction',
                             f'{creature_id}: unexpected pack profile'))
        flags = core['companions']['creaturesById'][creature_id].get('roleFlags', [])
        if is_pack and 'beast-of-burden' not in flags:
            findings.append(('contradiction',
                             f'{creature_id}: working stock without the '
                             'beast-of-burden flag'))
    for creature_id, profile in pack.items():
        if creature_id not in expected:
            findings.append(('contradiction',
                             f'{creature_id}: pack profile for an unknown creature'))
            continue
        item = items.get(profile.get('purchaseItemId'))
        if item is None or item.get('creatureId') != creature_id:
            findings.append(('contradiction',
                             f"{profile.get('purchaseItemId')}: pack profile does "
                             "not point at the creature's purchase item"))
    return findings


def check_capacity_and_custody(core):
    """Every mount-flagged creature carries typed capacity the custody rule
    can act on. Derived records (carrying_capacity.py) are re-derived exactly;
    prose records are cross-checked against the derivation with the recorded
    official prose quirks excepted; absence is a contradiction now that the
    derivation covers every flagged creature."""
    findings = []
    for creature_id, record in sorted(_flagged_mounts(core).items()):
        capacity = record.get('carryingCapacity', {})
        if not capacity.get('lightLb'):
            findings.append(('contradiction',
                             f'{creature_id}: mount-flagged without typed carrying '
                             'capacity (the SRD derivation covers every flagged creature)'))
            continue
        if 'derived' in capacity:
            expected = carrying_capacity.derive(record['abilityScores']['str'],
                                                record['sizeId'],
                                                capacity['derived']['limbClass'])
        elif creature_id not in carrying_capacity.PROSE_LIMB_CLASS:
            findings.append(('contradiction',
                             f'{creature_id}: prose-typed capacity without a limb '
                             'class to cross-check against'))
            continue
        else:
            expected = carrying_capacity.derive(record['abilityScores']['str'],
                                                record['sizeId'],
                                                carrying_capacity.PROSE_LIMB_CLASS[creature_id])
        if (capacity['lightLb'], capacity['mediumLb'], capacity['heavyLb']) != expected:
            if 'derived' in capacity:
                findings.append(('contradiction',
                                 f'{creature_id}: derived capacity '
                                 f'{capacity["lightLb"]}/{capacity["mediumLb"]}/'
                                 f'{capacity["heavyLb"]} does not re-derive from '
                                 f'Str {record["abilityScores"]["str"]} '
                                 f'{record["sizeId"]} (expected {expected[0]}/'
                                 f'{expected[1]}/{expected[2]})'))
            elif creature_id in PROSE_QUIRKS:
                findings.append(('gap', f'{creature_id}: {PROSE_QUIRKS[creature_id]}'))
            else:
                findings.append(('contradiction',
                                 f'{creature_id}: prose capacity '
                                 f'{capacity["lightLb"]}/{capacity["mediumLb"]}/'
                                 f'{capacity["heavyLb"]} deviates from the SRD '
                                 f'derivation (expected {expected[0]}/{expected[1]}/'
                                 f'{expected[2]}) with no recorded exception'))
        if capacity.get('dragLb') not in (None, 5 * capacity['heavyLb']):
            findings.append(('contradiction',
                             f'{creature_id}: drag {capacity["dragLb"]} is not five '
                             f'times heavy ({capacity["heavyLb"]})'))
    for creature_id in sorted(carrying_capacity.LIMB_CLASS):
        if creature_id not in _flagged_mounts(core):
            findings.append(('contradiction',
                             f'limb-class row {creature_id} is not a mount-flagged creature'))
    return findings


def check_barding_and_saddles(core):
    """Barding coverage against every flagged mount's size, and saddle items
    for both saddle families."""
    findings = []
    barding = core['mechanics']['mountedCombat']['bardingById']
    sizes = {key.split(':')[1] for key in barding}
    uncovered = sorted({record['sizeId'] for record in _flagged_mounts(core).values()}
                       - sizes)
    for size_id in uncovered:
        reason = EXPECTED_BARDING_SIZE_GAPS.get(size_id)
        if reason is None:
            findings.append(('contradiction',
                             f'mounts of size {size_id} have no barding coverage '
                             'and no recorded gap reason'))
        else:
            findings.append(('gap', f'{size_id} mounts: {reason}'))
    items = core['inventory']['itemsById']
    for family in ('standard', 'exotic'):
        if not any(key.startswith('gear:saddle') and ('exotic-' in key) == (family == 'exotic')
                   for key in items):
            findings.append(('contradiction',
                             f'no saddle items for the {family} family'))
    return findings


def check_paladin_service(core):
    """The paladin mount service constants and the per-creature approval
    flags against the roles table's paladin column."""
    findings = []
    service = core['companions']['paladinMountService']
    for key, value in (('minimumPaladinLevel', 5), ('callsPerDay', 1),
                       ('hoursPerPaladinLevel', 2), ('deathLockoutDays', 30)):
        if service.get(key) != value:
            findings.append(('contradiction',
                             f'paladin mount service {key} is {service.get(key)!r}, '
                             f'expected {value!r}'))
    roles = ROOT.joinpath('HOUSE', 'CREATURE ROLES.txt').read_text(encoding='utf-8').splitlines()
    for creature_id, record in sorted(core['companions']['creaturesById'].items()):
        if 'paladin-mount' not in record.get('roleFlags', ()):
            continue
        line = record.get('roleFlagsSource', {}).get('line')
        if not line or line > len(roles):
            findings.append(('contradiction',
                             f'{creature_id}: roleFlagsSource does not point at the '
                             'roles table'))
            continue
        row = roles[line - 1].split('\t')
        # CREATURE ROLES.txt semantics: 'yes' is a default choice with no DM
        # gate (the ruling's 'listed standard mounts retain their existing
        # approval status'), 'approval' demands DM approval, and a plain
        # mount row gains the paladin path with approval AND advancement
        # review.
        if row[-1] == 'yes':
            if record.get('paladinMountRequiresApproval'):
                findings.append(('contradiction',
                                 f'{creature_id}: default-choice paladin mount '
                                 'flagged as approval-gated'))
            if record.get('paladinMountAdvancementNeedsReview'):
                findings.append(('contradiction',
                                 f'{creature_id}: default-choice paladin mount '
                                 'carries an advancement-review flag'))
        elif row[-1] == 'approval':
            if not record.get('paladinMountRequiresApproval'):
                findings.append(('contradiction',
                                 f'{creature_id}: approval-row creature without the '
                                 'DM-approval flag'))
            if record.get('paladinMountAdvancementNeedsReview'):
                findings.append(('contradiction',
                                 f'{creature_id}: approval-row creature carries an '
                                 'advancement-review flag the ruling does not grant'))
        elif row[2] == 'yes':
            if not record.get('paladinMountRequiresApproval'):
                findings.append(('contradiction',
                                 f'{creature_id}: plain mount row without the '
                                 'DM-approval flag'))
            if not record.get('paladinMountAdvancementNeedsReview'):
                findings.append(('contradiction',
                                 f'{creature_id}: plain mount row without the '
                                 'advancement-review flag'))
    return findings


def check_sheet_census(core):
    """The sheets' own numbers follow their progressions: hit points from the
    dice, BAB per creature class (animal 3/4, magical beast 1:1, vermin 3/4,
    the charger's hybrid), grapple from the formula."""
    findings = []
    for creature_id, sheet in sorted(_sheet_records().items()):
        record = core['companions']['creaturesById'][creature_id]
        hit_dice = _hit_dice_total(record['hitDiceText'])
        dice = re.findall(r'(\d+)d(\d+)', record['hitDiceText'])
        bonus = sum(int(b) for b in
                    re.findall(r'\+(\d+)', record['hitDiceText'].split('(')[0]))
        expected_hp = sum(int(c) * (int(s) + 1) // 2 for c, s in dice) + bonus
        if record['hitPoints'] != expected_hp and creature_id not in EXPECTED_HP_EXCEPTIONS:
            findings.append(('contradiction',
                             f'{creature_id}: {record["hitPoints"]} hp does not match '
                             f'{record["hitDiceText"]} (expected {expected_hp})'))
        size_word = sheet['classification'].split()[0].lower()
        if record['sizeId'] != size_word:
            findings.append(('contradiction',
                             f'{creature_id}: sizeId {record["sizeId"]!r} does not '
                             f'match the sheet classification {size_word!r}'))
        bab = record.get('baseAttackBonus')
        if bab is None:
            continue  # the working-stock sheets declare no combat rows
        if creature_id in ANIMAL_SHEET_BAB or creature_id in VERMIN_SHEET_BAB:
            expected_bab = math.floor(hit_dice * 3 / 4)
        elif creature_id in MAGICAL_SHEET_BAB:
            expected_bab = hit_dice
        elif creature_id == 'celestial-charger':
            expected_bab = 8 + math.floor(7 * 3 / 4)
        else:
            findings.append(('contradiction',
                             f'{creature_id}: sheet creature outside the census classes'))
            continue
        if bab != expected_bab:
            findings.append(('contradiction',
                             f'{creature_id}: BAB {bab} breaks its progression '
                             f'(expected {expected_bab} on {hit_dice} HD)'))
        str_score = record['abilityScores']['str']
        grapple = record.get('grappleBonus')
        if grapple is not None and str_score is not None:
            expected_grapple = (bab + ability_modifier(str_score)
                                + GRAPPLE_SIZE[record['sizeId']])
            if grapple != expected_grapple:
                findings.append(('contradiction',
                                 f'{creature_id}: grapple {grapple} breaks the '
                                 f'formula (expected {expected_grapple})'))
    return findings


CHECKS = (
    ('role-flag-coherence', 'Paladin-mount implies mount; flagged creatures fully typed',
     check_role_flags),
    ('acquisition-coverage', 'Every mount-flagged creature has acquisition modes; '
     'DM-only acquisition is the recorded set', check_acquisition_modes),
    ('purchase-coherence', "Purchase records match the sheets' price prose",
     check_purchase_coherence),
    ('ruling-deferral', 'Sheet creatures without mount eligibility are '
     'ruling-deferred', check_ruling_deferral),
    ('training-policy', 'War stock trains combat-riding, riding stock riding, '
     'working stock untrained', check_training_policy),
    ('capacity-custody', 'Every flagged mount carries capacity the custody rule '
     'can act on: derived records re-derive, prose records cross-check', check_capacity_and_custody),
    ('barding-and-saddles', 'Barding coverage and saddle families',
     check_barding_and_saddles),
    ('paladin-service', 'Paladin mount service and approval flags',
     check_paladin_service),
    ('sheet-census', 'Sheet numbers follow their progressions (fail closed)',
     check_sheet_census),
)


def run_audit():
    """{'checks': [{id, title, status, findings: [(kind, detail)]}], 'totals'}
    per the protocol in the module docstring."""
    core = load_core()
    checks = []
    for check_id, title, function in CHECKS:
        findings = sorted(function(core))
        checks.append(dict(id=check_id, title=title,
                           status='ok' if not findings else 'findings',
                           findings=[dict(kind=kind, detail=detail)
                                     for kind, detail in findings]))
    contradictions = sum(1 for check in checks
                         for finding in check['findings']
                         if finding['kind'] == 'contradiction')
    gaps = sum(1 for check in checks
               for finding in check['findings']
               if finding['kind'] == 'gap')
    return dict(checks=checks,
                totals=dict(contradictions=contradictions, gaps=gaps))


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    try:
        report = run_audit()
    except FileNotFoundError as error:
        print(f'Organized core missing ({error}); run python -m tools.organize_core (exit 2)')
        return 2
    print(json.dumps(report, indent=1))
    if '--check' in argv:
        return 1 if report['totals']['contradictions'] else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
