from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Client, Requirement, History


def record(client, actor, action, old, new, reason=''):
    History.objects.create(client=client, actor=actor, action=action, old_status=old, new_status=new, reason=reason)


def stage(client, actor, reason='Checklist updated', reopen=False):
    old = client.status
    if old == 'Rejected' or (old == 'Approved' and not reopen):
        return
    if not client.onboarding_started:
        client.status = 'Pending'
    elif client.information_requested or client.requirements.filter(status__in=['Missing', 'Rejected']).exists():
        client.status = 'Documents Required'
    else:
        client.status = 'Under Review'
    client.save()
    if old != client.status:
        record(client, actor, 'Client stage', old, client.status, reason)


@transaction.atomic
def act(client_id, actor, action, data, requirement_id=None):
    if not actor.is_authenticated or not actor.is_active or not actor.is_staff:
        raise ValidationError('Only active staff can change the workflow.')
    client = Client.objects.select_for_update().get(pk=client_id)
    reason = data.get('reason', '').strip()
    if action == 'start':
        if client.onboarding_started:
            raise ValidationError('Onboarding has already started.')
        for kind, label in Requirement.KINDS:
            Requirement.objects.get_or_create(client=client, kind=kind)
        client.onboarding_started = True
        stage(client, actor, 'Onboarding started')
    elif action in ['submit', 'review', 'approve_document', 'reject_document']:
        if not client.onboarding_started:
            raise ValidationError('Start onboarding first.')
        if client.status == 'Rejected':
            raise ValidationError('Reopen the rejected client before changing documents.')
        try:
            item = client.requirements.select_for_update().get(pk=requirement_id)
        except (Requirement.DoesNotExist, ValueError, TypeError):
            raise ValidationError('Choose a document from this client.')
        old = item.status
        if action == 'submit':
            doc_type = data.get('document_type', '').strip()
            reference = data.get('reference', '').strip()
            if not doc_type or not reference or len(doc_type) > 80 or len(reference) > 120:
                raise ValidationError('Enter a document type and reference within the displayed limits.')
            if item.kind == 'Identity' and doc_type not in ['Passport', 'National ID', 'Driving licence']:
                raise ValidationError('Choose Passport, National ID or Driving licence for identity.')
            if old != 'Missing' and not reason:
                raise ValidationError('Give a reason for replacing or resubmitting evidence.')
            item.document_type, item.reference = doc_type, reference
            item.status = 'Submitted'
            item.reviewed_by = None
            item.reviewed_at = None
        else:
            expected = 'Submitted' if action == 'review' else 'Under Review'
            if old != expected:
                raise ValidationError('This action requires document status ' + expected + '.')
            if action == 'reject_document' and not reason:
                raise ValidationError('Give a reason for rejecting the document.')
            item.status = {'review': 'Under Review', 'approve_document': 'Approved', 'reject_document': 'Rejected'}[action]
            item.reviewed_by = actor
            item.reviewed_at = timezone.now()
        item.reason = reason
        item.save()
        label = {'submit': 'Evidence submitted', 'review': 'Review started', 'approve_document': 'Document approved', 'reject_document': 'Document rejected'}[action]
        record(client, actor, item.get_kind_display() + ': ' + label, old, item.status, reason)
        stage(client, actor, 'Required evidence changed: ' + (reason or item.get_kind_display()), reopen=True)
    elif action == 'risk':
        risk = data.get('risk', '')
        if risk not in ['Low', 'Medium', 'High'] or not reason:
            raise ValidationError('Choose Low, Medium or High and explain the rating.')
        if client.status == 'Rejected':
            raise ValidationError('Reopen the rejected client before changing its risk rating.')
        old = client.risk
        client.risk, client.risk_reason = risk, reason
        client.risk_by, client.risk_at = actor, timezone.now()
        client.save()
        record(client, actor, 'Manual risk rating', old, risk, reason)
        stage(client, actor, 'Risk rating changed; review the client again', reopen=True)
    elif action in ['approve', 'reject', 'request_information', 'reopen', 'resume']:
        if not client.onboarding_started:
            raise ValidationError('Start onboarding before making a decision.')
        old = client.status
        if action == 'approve':
            kinds = set(client.requirements.values_list('kind', flat=True))
            if old != 'Under Review' or kinds != {k for k, _ in Requirement.KINDS} or client.requirements.exclude(status='Approved').exists() or not client.risk or not client.risk_reason.strip() or client.information_requested:
                raise ValidationError('Approve all four required documents, record a risk rating with a reason and resolve information requests first.')
            client.status = 'Approved'
        else:
            if not reason:
                raise ValidationError('Explain this decision.')
            if action == 'reopen':
                if old != 'Rejected':
                    raise ValidationError('Only a rejected client needs this reopen action.')
                client.status = 'Under Review'
                client.information_requested = False
            elif action == 'resume':
                if not client.information_requested or old == 'Rejected':
                    raise ValidationError('There is no information request to resolve.')
                client.information_requested = False
            elif old == 'Rejected':
                raise ValidationError('Reopen the rejected client first.')
            elif action == 'reject':
                client.status = 'Rejected'
            else:
                client.information_requested = True
                client.status = 'Documents Required'
        client.save()
        record(client, actor, 'Client decision: ' + action, old, client.status, reason)
        if action in ['reopen', 'resume']:
            stage(client, actor, reason)
    else:
        raise ValidationError('Choose a supported workflow action.')
    return client
