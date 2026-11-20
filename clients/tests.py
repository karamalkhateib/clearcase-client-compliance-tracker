import uuid
from django.contrib.auth import get_user_model
from django.test import TestCase, Client as TestClient
from django.urls import reverse
from .models import Client


class SprintOneTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user('staff', password='Test-only-pass-482!', is_staff=True)
        cls.member = get_user_model().objects.create_user('member', password='Test-only-pass-482!')

    def setUp(self):
        self.data = {'name': 'Alex Demo', 'email': 'alex@example.test', 'country': 'Pakistan'}

    def sign_in(self):
        self.client.force_login(self.staff)

    def record(self):
        return Client.objects.create(**self.data)

    def test_tc01_login_logout_and_expired_access(self):
        response = self.client.post(reverse('login'), {'username': 'staff', 'password': 'Test-only-pass-482!'}, follow=True)
        self.assertContains(response, 'Client records')
        self.assertIn('_auth_user_id', self.client.session)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertRedirects(self.client.get('/'), '/accounts/login/?next=/')

    def test_tc02_invalid_credentials_are_generic(self):
        for username in ['staff', 'unknown']:
            with self.subTest(username=username):
                response = self.client.post(reverse('login'), {'username': username, 'password': 'wrong'})
                self.assertContains(response, 'Sign-in failed.')
                self.assertNotIn('_auth_user_id', self.client.session)

    def test_tc03_all_pages_and_writes_require_login(self):
        record = self.record()
        for url in ['/', reverse('client_create'), reverse('client_detail', args=[record.pk]), reverse('client_edit', args=[record.pk])]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)
                self.assertEqual(self.client.post(url, self.data).status_code, 302)
        self.assertEqual(Client.objects.count(), 1)
        self.assertEqual(self.client.get('/accounts/register/').status_code, 404)

    def test_nonstaff_and_inactive_accounts_cannot_enter(self):
        response = self.client.post(reverse('login'), {'username': 'member', 'password': 'Test-only-pass-482!'})
        self.assertContains(response, 'Sign-in failed.')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get('/').status_code, 403)
        self.assertEqual(self.client.post(reverse('client_create'), self.data).status_code, 403)
        self.assertEqual(Client.objects.count(), 0)
        self.staff.is_active = False
        self.staff.save()
        self.client.logout()
        self.client.post(reverse('login'), {'username': 'staff', 'password': 'Test-only-pass-482!'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_tc04_create_persists_generated_fields(self):
        self.sign_in()
        response = self.client.post(reverse('client_create'), self.data)
        record = Client.objects.get()
        self.assertRedirects(response, reverse('client_detail', args=[record.pk]))
        self.assertIsInstance(record.pk, uuid.UUID)
        self.assertIsNotNone(record.created_at)
        self.assertEqual(record.status, 'Pending')
        self.assertContains(self.client.get(response.url), 'alex@example.test')
        self.client.post(reverse('client_create'), {**self.data, 'email': 'other@example.test'})
        self.assertEqual(Client.objects.values('id').distinct().count(), 2)

    def test_tc05_invalid_inputs_create_nothing(self):
        self.sign_in()
        for changes, field in [({'name': ''}, 'name'), ({'name': '   '}, 'name'), ({'email': ''}, 'email'), ({'email': 'invalid'}, 'email'), ({'country': ''}, 'country'), ({'name': 'x'*121}, 'name')]:
            with self.subTest(changes=changes):
                response = self.client.post(reverse('client_create'), {**self.data, **changes})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
                self.assertEqual(Client.objects.count(), 0)

    def test_tc06_list_and_profile_match(self):
        self.sign_in()
        record = self.record()
        for url in ['/', reverse('client_detail', args=[record.pk])]:
            response = self.client.get(url)
            for value in ['Alex Demo', 'Pakistan', 'Pending', str(record.pk)]:
                self.assertContains(response, value)

    def test_tc07_empty_and_unknown(self):
        self.sign_in()
        self.assertContains(self.client.get('/'), 'No clients yet')
        self.assertContains(self.client.get(reverse('client_detail', args=[uuid.uuid4()])), 'Record not found', status_code=404)

    def test_tc08_edit_keeps_identity_and_creation_date(self):
        self.sign_in()
        record = self.record()
        original_id, original_date = record.pk, record.created_at
        self.client.post(reverse('client_edit', args=[record.pk]), {**self.data, 'name': 'Alex Revised', 'email': 'revised@example.test'})
        record.refresh_from_db()
        self.assertEqual(record.name, 'Alex Revised')
        self.assertEqual(record.email, 'revised@example.test')
        self.assertEqual((record.pk, record.created_at), (original_id, original_date))
        self.assertContains(self.client.get(reverse('client_detail', args=[record.pk])), 'Alex Revised')

    def test_tc09_invalid_edit_and_status_tampering(self):
        self.sign_in()
        record = self.record()
        url = reverse('client_edit', args=[record.pk])
        for changes in [{'email': 'bad'}, {'name': ''}, {'country': ''}]:
            response = self.client.post(url, {**self.data, **changes})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['form'].errors)
        self.client.post(url, {**self.data, 'status': 'Approved', 'id': str(uuid.uuid4()), 'created_at': '2000-01-01'})
        record.refresh_from_db()
        self.assertEqual(record.email, self.data['email'])
        self.assertEqual(record.status, 'Pending')
        self.assertNotEqual(record.created_at.year, 2000)
        self.assertEqual(Client.objects.count(), 1)

    def test_csrf_required_for_create_edit_and_logout(self):
        record = self.record()
        browser = TestClient(enforce_csrf_checks=True)
        browser.force_login(self.staff)
        for url in [reverse('client_create'), reverse('client_edit', args=[record.pk]), reverse('logout')]:
            self.assertEqual(browser.post(url, self.data).status_code, 403)
        self.assertEqual(Client.objects.count(), 1)
        self.assertEqual(browser.get(reverse('logout')).status_code, 405)

    def test_markup_is_escaped(self):
        self.sign_in()
        record = Client.objects.create(**{**self.data, 'name': '<script>alert(1)</script>'})
        response = self.client.get(reverse('client_detail', args=[record.pk]))
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertContains(response, '&lt;script&gt;')

    def test_pagination_keeps_all_records_reachable(self):
        self.sign_in()
        Client.objects.bulk_create([Client(name=f'Demo {i}', email=f'demo{i}@example.test', country='Pakistan') for i in range(21)])
        first, second = self.client.get('/'), self.client.get('/?page=2')
        self.assertEqual(len(first.context['page_obj']), 20)
        self.assertEqual(len(second.context['page_obj']), 1)

    def test_login_next_cannot_redirect_to_external_site(self):
        response = self.client.post(reverse('login'), {'username': 'staff', 'password': 'Test-only-pass-482!', 'next': 'https://example.com/'})
        self.assertRedirects(response, '/')

    def test_nonstaff_cannot_read_or_edit_an_existing_client(self):
        row = self.record()
        self.client.force_login(self.member)
        for url in [reverse('client_detail', args=[row.pk]), reverse('client_edit', args=[row.pk])]:
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(reverse('client_edit', args=[row.pk]), {**self.data, 'name': 'Not allowed'}).status_code, 403)
        row.refresh_from_db()
        self.assertEqual(row.name, 'Alex Demo')
