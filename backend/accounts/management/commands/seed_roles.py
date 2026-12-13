"""
Management-Command: python manage.py seed_roles

Legt die Standard-Rollen (Django Groups) mit ihren Rechten an oder aktualisiert sie.
Idempotent; läuft im Docker-Entrypoint bei jedem Start. Kommen neue Modelle/Permissions
dazu, die Listen unten erweitern (nach Bennu `seed_roles`).
"""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

# Format: 'app_label.codename'. '__all__' = alle Permissions (Admin braucht zusätzlich is_staff=True).
ROLES: dict[str, list[str] | str] = {
    # Verwaltet seinen Verein: Vereinsdaten, Logo, weitere Sportleiter einladen.
    # Kein Anlegen/Löschen von Vereinen — das bleibt beim Admin.
    'Sportleiter': [
        'vereinsverwaltung.manage_own_verein',
        'vereinsverwaltung.view_verein',
        'vereinsverwaltung.change_verein',
        'vereinsverwaltung.view_region',
        # Turniere der eigenen Vereine (Scoping im API-Code)
        'tournaments.view_tournament',
        'tournaments.add_tournament',
        'tournaments.change_tournament',
        'tournaments.delete_tournament',
        # Stammdaten nur lesen
        'masterdata.view_competitionclass',
    ],
    'Admin': '__all__',
}


class Command(BaseCommand):
    help = 'Legt die Standard-Rollen (Gruppen) mit ihren Rechten an bzw. aktualisiert sie.'

    def handle(self, *args, **options):
        for name, perms in ROLES.items():
            group, created = Group.objects.get_or_create(name=name)
            if perms == '__all__':
                group.permissions.set(Permission.objects.all())
            else:
                objs = []
                for perm in perms:
                    app_label, codename = perm.split('.', 1)
                    try:
                        objs.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
                    except Permission.DoesNotExist:
                        self.stderr.write(self.style.WARNING(f'Permission {perm} fehlt — übersprungen'))
                group.permissions.set(objs)
            action = 'angelegt' if created else 'aktualisiert'
            self.stdout.write(self.style.SUCCESS(f'Rolle „{name}“ {action} ({group.permissions.count()} Rechte)'))
