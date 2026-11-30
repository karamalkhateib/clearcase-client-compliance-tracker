from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, Client as Browser
from django.urls import reverse
from .models import Client, Requirement, History
from .workflow import act


class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user('reviewer', password='TestOnly-123!', is_staff=True)
        cls.other = get_user_model().objects.create_user('visitor', password='TestOnly-123!')

    def setUp(self):
        self.row = Client.objects.create(name='Example Review', email='review@example.test', country='Pakistan')
        self.client.force_login(self.staff)

    def action(self, action, **data):
        return act(self.row.pk, self.staff, action, data, data.get('requirement'))

    def start(self):
        self.action('start')
        return list(self.row.requirements.all())

    def submit(self, item, **extra):
        return self.action('submit', requirement=item.pk, document_type='Passport' if item.kind == 'Identity' else item.kind, reference='DEMO-01', **extra)

    def ready(self):
        for item in self.start():
            self.submit(item)
            self.action('review', requirement=item.pk)
            self.action('approve_document', requirement=item.pk)
        self.action('risk', risk='Low', reason='Academic example with complete checks')

    def test_new_client_and_idempotent_start(self):
        self.assertEqual(self.row.status, 'Pending')
        self.start()
        self.assertEqual(self.row.requirements.count(), 4)
        self.assertEqual(self.row.requirements.filter(kind='Identity').count(), 1)
        with self.assertRaises(ValidationError): self.action('start')
        self.assertEqual(self.row.requirements.count(), 4)
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Documents Required')

    def test_unique_requirement_constraint(self):
        self.start()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Requirement.objects.create(client=self.row, kind='Identity')

    def test_submission_rejects_missing_or_invalid_metadata(self):
        item = self.start()[0]
        for values in [dict(document_type='Passport', reference=' '), dict(document_type='Other', reference='X'), dict(document_type='Passport', reference='X'*121)]:
            with self.assertRaises(ValidationError): self.action('submit', requirement=item.pk, **values)
        item.refresh_from_db()
        self.assertEqual(item.status, 'Missing')

    def test_missing_and_submitted_cannot_skip_review(self):
        item = self.start()[0]
        with self.assertRaises(ValidationError): self.action('approve_document', requirement=item.pk)
        self.submit(item)
        with self.assertRaises(ValidationError): self.action('approve_document', requirement=item.pk)

    def test_document_rejection_reason_and_resubmission(self):
        item = self.start()[0]
        self.submit(item)
        self.action('review', requirement=item.pk)
        with self.assertRaises(ValidationError): self.action('reject_document', requirement=item.pk, reason=' ')
        self.action('reject_document', requirement=item.pk, reason='Reference incomplete')
        item.refresh_from_db()
        self.assertEqual(item.reviewed_by, self.staff)
        self.assertIsNotNone(item.reviewed_at)
        with self.assertRaises(ValidationError): self.submit(item)
        self.submit(item, reason='Corrected reference')
        item.refresh_from_db()
        self.assertEqual(item.status, 'Submitted')
        self.assertIsNone(item.reviewed_at)

    def test_all_submitted_sets_under_review(self):
        for item in self.start(): self.submit(item)
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Under Review')

    def test_risk_validation_and_attribution(self):
        for values in [dict(risk='Low', reason=' '), dict(risk='Unknown', reason='Example')]:
            with self.assertRaises(ValidationError): self.action('risk', **values)
        self.action('risk', risk='Medium', reason='Manual example')
        self.row.refresh_from_db()
        self.assertEqual(self.row.risk_by, self.staff)
        self.assertIsNotNone(self.row.risk_at)

    def test_incomplete_approval_rejected_by_server(self):
        self.start()
        response = self.client.post(reverse('compliance', args=[self.row.pk]), {'action':'approve'})
        self.assertEqual(response.status_code, 400)
        self.row.refresh_from_db()
        self.assertNotEqual(self.row.status, 'Approved')

    def test_approval_requires_risk_even_with_approved_documents(self):
        for item in self.start():
            self.submit(item)
            self.action('review', requirement=item.pk)
            self.action('approve_document', requirement=item.pk)
        with self.assertRaises(ValidationError): self.action('approve')

    def test_complete_approval_and_recorded_history(self):
        self.ready()
        self.action('approve')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Approved')
        entry=self.row.history.first()
        self.assertEqual(entry.actor, self.staff)
        self.assertEqual(entry.old_status, 'Under Review')
        self.assertEqual(entry.new_status, 'Approved')

    def test_replacing_approved_evidence_reopens_client(self):
        self.ready()
        self.action('approve')
        item=self.row.requirements.get(kind='Identity')
        self.submit(item, reason='Replacement identity reference')
        self.row.refresh_from_db(); item.refresh_from_db()
        self.assertEqual(item.status, 'Submitted')
        self.assertEqual(self.row.status, 'Under Review')
        self.assertTrue(self.row.history.filter(new_status='Approved', action='Client decision: approve').exists())
        with self.assertRaises(ValidationError): self.action('approve')

    def test_client_rejection_and_explicit_reopen(self):
        self.start()
        with self.assertRaises(ValidationError): self.action('reject', reason=' ')
        self.action('reject', reason='Insufficient information')
        with self.assertRaises(ValidationError): self.submit(self.row.requirements.first())
        with self.assertRaises(ValidationError): self.action('reopen', reason=' ')
        self.action('reopen', reason='New evidence available')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Documents Required')

    def test_information_request_blocks_approval_until_resolved(self):
        self.ready()
        self.action('request_information', reason='Confirm account purpose')
        with self.assertRaises(ValidationError): self.action('approve')
        self.action('risk', risk='Low', reason='Updated explanation')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Documents Required')
        self.action('resume', reason='Information received and checked')
        self.action('approve')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Approved')

    def test_cross_client_requirement_is_rejected(self):
        self.start()
        other=Client.objects.create(name='Other', email='other@example.test', country='UK')
        item=Requirement.objects.create(client=other, kind='Identity')
        with self.assertRaises(ValidationError): self.submit(item)
        item.refresh_from_db();self.assertEqual(item.status,'Missing')

    def test_history_failure_rolls_back_document_and_stage(self):
        item=self.start()[0]
        count=History.objects.count()
        with patch('clients.workflow.record', side_effect=RuntimeError('Simulated write failure')):
            with self.assertRaises(RuntimeError): self.submit(item)
        item.refresh_from_db()
        self.assertEqual(item.status,'Missing')
        self.assertEqual(History.objects.count(),count)

    def test_workflow_permissions_and_csrf(self):
        url=reverse('compliance',args=[self.row.pk])
        self.client.logout()
        self.assertEqual(self.client.post(url,{'action':'start'}).status_code,302)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.client.post(url,{'action':'start'}).status_code,403)
        browser=Browser(enforce_csrf_checks=True);browser.force_login(self.staff)
        self.assertEqual(browser.post(url,{'action':'start'}).status_code,403)
        self.assertEqual(self.row.requirements.count(),0)

    def test_search_id_name_email_and_combined_filters(self):
        self.row.risk='Low';self.row.save()
        Client.objects.create(name='Unrelated',email='unrelated@example.test',country='UK')
        for q in ['EXAMPLE REVIEW','review@example.test',str(self.row.id)]:
            response=self.client.get('/',{'q':q,'risk':'Low','status':'Pending'})
            self.assertEqual(list(response.context['page_obj']),[self.row])
        self.assertContains(self.client.get('/',{'q':'no match'}),'No matching clients')
        self.assertEqual(self.client.get('/').context['page_obj'].paginator.count,2)

    def test_dashboard_totals_and_empty_state(self):
        for status in ['Documents Required','Under Review','Approved','Rejected']:
            Client.objects.create(name=status,email='x@example.test',country='UK',status=status)
        response=self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total'],5)
        self.assertEqual(sum(n for s,n in response.context['counts']),5)
        Client.objects.all().delete()
        self.assertEqual(self.client.get(reverse('dashboard')).context['total'],0)

    def test_workflow_pages_render_and_escape_history(self):
        self.start()
        self.action('risk',risk='High',reason='<script>alert(1)</script>')
        response=self.client.get(reverse('compliance',args=[self.row.pk]))
        self.assertContains(response,'&lt;script&gt;')
        self.assertNotContains(response,'<script>alert(1)</script>')
        self.assertContains(response,'Document reference')
        self.assertContains(response,'Decision history')

    def test_risk_update_reopens_approval_and_is_visible_on_profile(self):
        self.ready()
        self.action('approve')
        self.action('risk', risk='High', reason='New information needs another review')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, 'Under Review')
        response = self.client.get(reverse('client_detail', args=[self.row.pk]))
        self.assertContains(response, 'New information needs another review')
        self.assertContains(response, self.staff.username)

    def test_pagination_preserves_search_and_filters(self):
        for i in range(24):
            Client.objects.create(name='Match ' + str(i), email=str(i)+'@example.test', country='UK', risk='Low')
        response = self.client.get('/', {'q':'Match', 'risk':'Low', 'status':'Pending'})
        self.assertEqual(response.context['page_obj'].paginator.count, 24)
        self.assertContains(response, 'q=Match&amp;risk=Low&amp;status=Pending&amp;page=2')
        response = self.client.get('/', {'q':'Match', 'risk':'Low', 'status':'Pending', 'page':2})
        self.assertEqual(len(response.context['page_obj']), 4)
