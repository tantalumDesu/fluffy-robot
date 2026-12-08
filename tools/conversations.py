"""The conversation envelope: an NPC conversation as one mediated scene.

The sweep's area 2. A conversation is the player layer's mediation
envelope around the interaction machines the corpus already owns: the
speaker proposes (`propose_conversation` — the scene kit composes the
pair's modifiers, nothing rolls or commits), the DM adjudicates
(`adjudicate_conversation` — the caller's rolled check through
`improve_attitude`, the one-step shift the canon's matrix defines, the
ruling recorded with the DM's reason). The composition sections are
independent: the DM asks for the attitude cell, the reputation modifiers,
or both. No conversation history is implied — attitudes live wherever the
caller keeps them; the receipt is the transcript moment.
"""
from .attitudes import attitude_actions, improve_attitude
from .campaign_ledger import record_ruling
from .scene_kit import attitude_shift, reputation_interaction


def propose_conversation(core, *, current_attitude, desired_attitude=None,
                         recognized=None, opinion=None, reputation_bonus=0,
                         recognizer_int=None):
    """Compose the scene for one exchange: nothing rolls, nothing commits.

    The attitude cell (when `desired_attitude` names one) is the matrix's
    own DC and text — "Less than N" diagonals and "—" dead ends come back
    unreachable, not as fake DCs. The reputation modifiers (when
    `recognized` names recognition) are the canon's skill lists multiplied
    by the character's reputation bonus, gated on the recognizer's Int 5+
    minimum. The proposal is the player's own statement of intent — the
    check and the NPC's reaction are the DM's to call.
    """
    proposal = dict(status='proposed')
    if desired_attitude is not None:
        proposal['attitudeShift'] = attitude_shift(core, current_attitude, desired_attitude)
    if recognized is not None:
        proposal['reputation'] = reputation_interaction(
            core, recognized=recognized, opinion=opinion,
            reputation_bonus=reputation_bonus, recognizer_int=recognizer_int)
    return proposal


def adjudicate_conversation(core, ledger, npc_id, *, current_attitude, check_result,
                            reason, rushed=False, conversation_id=None,
                            npc_attitudes=None):
    """The DM's door: the rolled check, the one-step shift, the ruling.

    `improve_attitude` applies the canon's own rules — the matrix DC for
    the current attitude, success moves the NPC one step, failure leaves
    the attitude as it is, a rushed check carries the baked −10 (the caller
    supplies the already-penalized result). Either way the DM's reason is
    recorded in the ruling log with the before/after attitudes; the
    returned `npc_attitudes` mapping (when given) is updated in place on
    success — the caller's storage, one mutation, the same shape out.
    """
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('Record why the conversation lands as it does')
    receipt = improve_attitude(core, current=current_attitude, check_result=check_result,
                               rushed=rushed)
    text = (f"Conversation with {npc_id}: {current_attitude} → {receipt['toAttitude']} "
            f"(DC {receipt['dc']}, check {check_result}"
            + (f", rushed {receipt['rushedPenalty']:+d}" if rushed else "")
            + f"): {'shifted' if receipt['success'] else 'unchanged'} — {reason.strip()}")
    context = dict(kind='conversation-adjudicated', npcId=npc_id,
                   fromAttitude=current_attitude, toAttitude=receipt['toAttitude'],
                   checkResult=check_result, success=receipt['success'])
    if conversation_id is not None:
        context['conversationId'] = conversation_id
    updated = record_ruling(ledger, text, context=context)
    if receipt['success'] and npc_attitudes is not None:
        npc_attitudes[npc_id] = receipt['toAttitude']
    return updated, dict(receipt, ruling=dict(text=text, context=context))
