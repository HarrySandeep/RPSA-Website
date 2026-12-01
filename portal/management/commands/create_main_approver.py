from getpass import getpass
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Create the single Main Approver (superuser). Refuses if one already exists.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='rpsa_approver')
        parser.add_argument('--if-missing', action='store_true', help='do nothing (no error) if one exists')

    def handle(self, *a, **o):
        U = get_user_model()
        if U.objects.filter(is_superuser=True).exists():
            if o['if_missing']:
                self.stdout.write('Main Approver already exists - skipping.'); return
            raise CommandError('A Main Approver already exists. Only one is allowed.')
        pw = getpass('Password: ')
        if pw != getpass('Confirm password: '):
            raise CommandError('Passwords do not match.')
        U.objects.create_superuser(o['username'], password=pw)
        self.stdout.write(self.style.SUCCESS(f"Main Approver '{o['username']}' created."))
