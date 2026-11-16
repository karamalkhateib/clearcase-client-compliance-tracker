"""Create local fictional examples without replacing existing records or passwords."""
import secrets
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from clients.models import Client


class Command(BaseCommand):
    help = 'Seed fictional clients and a non-admin demo staff account for local coursework.'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Demo seeding is restricted to local DEBUG mode.')
        account, created = get_user_model().objects.get_or_create(username='demo_staff', defaults={'is_staff': True})
        if created:
            password = secrets.token_urlsafe(18)
            account.set_password(password)
            account.save()
            (settings.BASE_DIR / '.demo-credentials.txt').write_text(
                'Local coursework account (fictional data only)\nUsername: demo_staff\nPassword: ' + password + '\n', encoding='utf-8')
            self.stdout.write('Demo staff created; credentials saved in .demo-credentials.txt (excluded from Git).')
        for name, email, country in [('Alex Demo', 'alex@example.test', 'Pakistan'), ('Sam Example', 'sam@example.test', 'United Kingdom'), ('Taylor Sample', 'taylor@example.test', 'Turkey')]:
            Client.objects.get_or_create(email=email, defaults={'name': name, 'country': country})
        self.stdout.write(self.style.SUCCESS('Fictional demo records are available. Existing data was preserved.'))
