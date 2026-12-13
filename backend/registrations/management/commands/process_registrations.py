"""Täglich ausführen (z. B. Cron 6:00): Ablehnung zum Meldeschluss und Erinnerung an die Sportleiter."""
from django.core.management.base import BaseCommand
from django.utils import timezone

from registrations.workflow import process_deadline, send_reminders
from tournaments.models import Tournament


class Command(BaseCommand):
    help = 'Meldeschluss verarbeiten (Ablehnungen) und Erinnerungen vor dem Meldeschluss verschicken.'

    def handle(self, *args, **options):
        rejected = 0
        for t in Tournament.objects.filter(
            deadline_processed_at__isnull=True, registration_deadline__lt=timezone.localdate(),
        ):
            rejected += process_deadline(t)
        reminders = send_reminders()
        self.stdout.write(f'Abgelehnt: {rejected}, Erinnerungen: {reminders}')
