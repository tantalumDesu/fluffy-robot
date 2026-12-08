"""The downtime envelope: a request between adventures, mediated.

The sweep's area 3. Between adventures the party's characters want things
the engine already prices and commits — a magic item built through the
crafting jobs, an animal trained through the Handle Animal program, a new
language purchased through the Speak Language rule. The envelope keeps the
player layer's shape: the character **proposes**
(`propose_downtime` — the existing plan surfaces, nothing rolls, nothing
commits), the DM **adjudicates** (`adjudicate_downtime` — approval runs the
machines that commit, the reason records either way). The campaign clock is
the time authority: a crafting job opens at the clock's seconds and its
workdays are the caller's to work.

A training program's approval authorizes the program — the weeks of work
and the midpoint check stay the training machine's (`training_status`, fed
by the caller); a language allowance records the canon's rule ("you can
purchase Speak Language just like any other skill, but instead of buying a
rank in it, you choose a new language") and the caller spends the skill
point on the character — builds live caller-side.
"""
from .animal_training import TrainingIneligible, plan_training
from .campaign_ledger import record_ruling
from .crafting_jobs import start_crafting_job
from .languages import purchasable_language_name
from .magic_item_creation import preview_creation

_REQUESTS = ('craft-item', 'train-animal', 'learn-language')
_LANGUAGES_TEXT = ('You can purchase Speak Language just like any other skill, but instead '
                   'of buying a rank in it, you choose a new language that you can speak.')

_CRAFT_KEYS = ('base_instance_id', 'base_item_id', 'recipe_id', 'material_id', 'effect_ids',
               'base_facts', 'property_choices', 'glow', 'creator', 'creator_xp',
               'creator_character_level')
_TRAIN_KEYS = ('kind', 'choice_id', 'handler_ranks', 'has_scent', 'purpose_eligible',
               'friendly_confirmed')


def describe_downtime_requests():
    """The downtime requests the envelope mediates, sorted."""
    return sorted(_REQUESTS)


def _party_member(ledger, actor_id):
    if actor_id not in ledger['party']:
        raise ValueError(f'{actor_id} is not in the party')
    return actor_id


def _arguments(arguments):
    arguments = dict(arguments or {})
    if not isinstance(arguments, dict):
        raise ValueError('Request arguments are a mapping')
    return arguments


def _training_plan(core, arguments):
    rules = core['skills']['animalTraining']
    creature = arguments.get('creature')
    state = arguments.get('training_state')
    if not isinstance(creature, dict) or not isinstance(state, dict):
        raise ValueError('A training request names the creature and its training state')
    kwargs = {key: arguments[key] for key in _TRAIN_KEYS if key in arguments and
              key not in ('kind', 'choice_id', 'handler_ranks')}
    try:
        return plan_training(rules, creature, state, kind=arguments['kind'],
                             choice_id=arguments['choice_id'],
                             handler_ranks=arguments['handler_ranks'], **kwargs)
    except TrainingIneligible as exc:
        return dict(status=exc.status, reasonId=exc.code, note=str(exc))


def _craft_plan(core, ledger, arguments):
    base_instance_id = arguments.get('base_instance_id')
    if not base_instance_id:
        raise ValueError('A crafting request names the base item instance')
    if base_instance_id not in ledger['inventory']['itemsByInstanceId']:
        raise ValueError(f'No such item instance: {base_instance_id}')
    if not isinstance(arguments.get('creator'), dict):
        raise ValueError('A crafting request carries the creator facts')
    preview = preview_creation(
        core, base_item_id=arguments['base_item_id'], recipe_id=arguments.get('recipe_id'),
        material_id=arguments.get('material_id'), effect_ids=arguments.get('effect_ids', ()),
        creator=arguments['creator'], acquisition='craft',
        base_facts=arguments.get('base_facts'),
        property_choices=arguments.get('property_choices'))
    return dict(status=preview['status'], blockerIds=preview['blockerIds'],
                missingFactIds=preview['missingFactIds'], priceQuote=preview['priceQuote'],
                baseInstanceId=base_instance_id)


def propose_downtime(core, ledger, actor_id, request, *, arguments=None):
    """Surface a downtime request's plan without mutating anything.

    `craft-item` previews the composition and its price quote (the same
    surface an approval consumes); `train-animal` surfaces the program's DC
    and hours, or the training machine's blocked/needs-review verdict;
    `learn-language` validates the slug against the Common Languages table
    (Druidic is secret and refuses) and states the canon's purchase rule.
    Proposals rule nothing.
    """
    if request not in _REQUESTS:
        raise ValueError(f'Unknown downtime request: {request!r} — requests are '
                         f'{sorted(_REQUESTS)}')
    _party_member(ledger, actor_id)
    arguments = _arguments(arguments)
    if request == 'craft-item':
        plan = _craft_plan(core, ledger, arguments)
    elif request == 'train-animal':
        plan = _training_plan(core, arguments)
    else:
        slug = arguments.get('language_slug')
        if not isinstance(slug, str) or not slug:
            raise ValueError('A language request names the language slug')
        plan = dict(languageSlug=slug, languageName=purchasable_language_name(core, slug),
                    requirement=_LANGUAGES_TEXT)
    return dict(actorId=actor_id, request=request, status='proposed', plan=plan)


def adjudicate_downtime(core, ledger, actor_id, request, *, approved, reason,
                        arguments=None, now=None):
    """The DM's door on a downtime request; the reason records either way.

    Approval runs what commits: a crafting request opens the job (the
    magic supplies and XP spend at the start, the canon's one-job rule
    enforced), a training program is authorized (the work stays the
    training machine's), a language allowance records the canon's rule.
    Refusal changes nothing. The ruling log remembers the request and why
    it went the way it did.
    """
    if request not in _REQUESTS:
        raise ValueError(f'Unknown downtime request: {request!r} — requests are '
                         f'{sorted(_REQUESTS)}')
    _party_member(ledger, actor_id)
    arguments = _arguments(arguments)
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the downtime request is approved or refused')
    text = (f"Downtime {request} for {actor_id}: {'approved' if approved else 'refused'}"
            f" — {reason.strip()}")
    if not approved:
        context = dict(kind='downtime-request-refused', actorId=actor_id, request=request)
        if arguments.get('base_instance_id') is not None:
            context['instanceId'] = arguments['base_instance_id']
        updated = record_ruling(ledger, text, context=context)
        return updated, dict(status='refused', request=request, actorId=actor_id,
                             reason=reason.strip())

    if request == 'craft-item':
        craft = {key: arguments[key] for key in _CRAFT_KEYS if key in arguments}
        out = start_crafting_job(core, ledger['inventory'], actor_id, now=now, **craft)
        job = out['craftingJob']
        updated = record_ruling(dict(ledger, inventory=out), text, context=dict(
            kind='downtime-request-approved', actorId=actor_id, request=request,
            instanceId=arguments['base_instance_id'],
            suppliesCp=job['quote']['suppliesCp'], xpCost=job['quote']['xp'],
            workDaysRequired=job['quote']['workDaysRequired']))
        return updated, dict(status='applied', request=request, actorId=actor_id,
                             job=dict(status=job['status'], quote=job['quote'],
                                      daysWorked=job['daysWorked'],
                                      baseInstanceId=job['baseInstanceId']))
    if request == 'train-animal':
        plan = _training_plan(core, arguments)
        if 'resultingState' not in plan:
            raise ValueError(f"The training program is not authorizeable: "
                             f"{plan.get('status')} — {plan.get('note', '')}".strip())
        updated = record_ruling(ledger, text, context=dict(
            kind='downtime-request-approved', actorId=actor_id, request=request,
            trickOrPurpose=arguments['choice_id'], dc=plan['dc'],
            totalHours=plan['totalHours']))
        return updated, dict(status='applied', request=request, actorId=actor_id,
                             authorizedPlan=plan)
    slug = arguments.get('language_slug')
    if not isinstance(slug, str) or not slug:
        raise ValueError('A language request names the language slug')
    updated = record_ruling(ledger, text, context=dict(
        kind='downtime-request-approved', actorId=actor_id, request=request,
        languageSlug=slug))
    return updated, dict(status='applied', request=request, actorId=actor_id,
                         languageSlug=slug, requirement=_LANGUAGES_TEXT)
