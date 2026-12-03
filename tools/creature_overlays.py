"""Resolve effects over opaque printed creature totals without inventing a breakdown."""
from .sheet_effects import modifier_total, resolve_amount


# Effects in these groups stack with existing distinct sources, not by taking
# the highest. Other listed types need a confirmed baseline for each statistic.
STACKING_TYPES = frozenset(('dodge', 'circumstance'))


def validate_source_bonuses(core, breakdown):
    if breakdown is None:
        return {}
    if not isinstance(breakdown, dict):
        raise ValueError('sourceBonusesByStat must be a mapping')
    valid_stats = {'ac', 'attack', 'grapple', 'initiative', 'speed:land', 'natural-armor',
                   *(f'ability:{key}' for key in ('str', 'dex', 'con', 'int', 'wis', 'cha')),
                   *(f'save:{key}' for key in ('fort', 'ref', 'will'))}
    types = core['mechanics']['bonusTypesById']
    for stat, entries in breakdown.items():
        if stat not in valid_stats or not isinstance(entries, dict):
            raise ValueError(f'Invalid source bonus statistic: {stat}')
        for bonus_type, value in entries.items():
            if bonus_type not in types or bonus_type in STACKING_TYPES:
                raise ValueError(f'Invalid nonstacking source bonus type: {bonus_type}')
            if not isinstance(value, dict) or set(value) != {'bonus', 'penalty'}:
                raise ValueError('Each source bonus must explicitly specify bonus and penalty')
            if (type(value['bonus']) is not int or value['bonus'] < 0 or
                    type(value['penalty']) is not int or value['penalty'] > 0):
                raise ValueError('Source bonus must be nonnegative and penalty nonpositive integers')
    return breakdown


class CreatureOverlayResolver:
    """Compute a delta over a confirmed baseline; otherwise leave effects pending."""

    def __init__(self, core, effects, breakdown=None):
        self.types = core['mechanics']['bonusTypesById']
        self.breakdown = validate_source_bonuses(core, breakdown)
        self.effects = effects
        self.pending = {}
        self.seen = set()

    def total(self, stat, context=None):
        context = context or {}
        family = stat.partition(':')[0]
        source_stat = context.get('sourceStatId', stat)
        baseline = self.breakdown.get(source_stat, {})
        active, used_types = [], set()
        for effect, params in self.effects:
            if (effect.get('operation') != 'modifier' or effect.get('applicationMode') == 'adjudicate'
                    or effect.get('statId') not in (stat, family)):
                continue
            self.seen.add(id(effect))
            bonus_type = effect.get('bonusType')
            if bonus_type and bonus_type not in self.types:
                self._pending(effect, source_stat, 'unknown-bonus-type')
                continue
            amount = resolve_amount(effect.get('amount'), params)
            if amount is None:
                self._pending(effect, source_stat, 'unresolved-amount')
                continue
            if not modifier_total(stat, [(effect, params)], context, bonus_types=self.types):
                continue
            if bonus_type in STACKING_TYPES:
                # Preserve the original type's touch and denied-Dex semantics
                # while letting distinct dodge/circumstance effects stack.
                policy = self.types[bonus_type]
                if (stat == 'ac' and context.get('attackMode') == 'touch' and not policy.get('countsOnTouch', True)
                        or policy.get('suppressedWhenDeniedDex') and 'denied-dex-to-ac' in context.get('flags', ())):
                    continue
                effect = dict(effect, bonusType=None,
                              stacking='once-per-effect' if bonus_type == 'dodge' else 'sum')
            elif bonus_type:
                if bonus_type not in baseline:
                    self._pending(effect, source_stat, 'source-bonus-unknown')
                    continue
                used_types.add(bonus_type)
            active.append((effect, params))
        source = []
        for bonus_type in used_types:
            for kind in ('bonus', 'penalty'):
                amount = baseline[bonus_type][kind]
                if amount:
                    source.append((dict(id=f'source:{stat}:{bonus_type}:{kind}', operation='modifier',
                                        statId=stat, amount=amount, bonusType=bonus_type,
                                        stacking='highest-same-type'), {}))
        return (modifier_total(stat, [*source, *active], context, bonus_types=self.types)
                - modifier_total(stat, source, context, bonus_types=self.types))

    def finish(self, supported):
        for effect, _ in self.effects:
            if (effect.get('operation') == 'modifier' and effect.get('applicationMode') != 'adjudicate'
                    and effect.get('statId') in supported and id(effect) not in self.seen):
                self._pending(effect, effect['statId'], 'stat-not-projected')
        return list(self.pending.values())

    def _pending(self, effect, stat, reason):
        key = (effect.get('id'), stat, reason)
        self.pending[key] = dict(effectId=effect.get('id'), statId=stat,
                                 bonusType=effect.get('bonusType'), reason=reason)
