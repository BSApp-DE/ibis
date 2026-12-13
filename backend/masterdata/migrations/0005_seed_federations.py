from django.db import migrations

# code, name, pattern, hint, default
FEDERATIONS = [
    ('WSV', 'Württembergischer Schützenverband', r'^\d{12,16}$',
     'Nur Ziffern, 12–16 Stellen. Sie steht auf dem Schützenausweis.', True),
    ('BSV', 'Badischer Sportschützenverband', r'^[0-9A-Za-z]{4,20}$', '', False),
    ('SBSV', 'Südbadischer Sportschützenverband', r'^[0-9A-Za-z]{4,20}$', '', False),
    ('BSSB', 'Bayerischer Sportschützenbund', r'^[0-9A-Za-z]{4,20}$', '', False),
    ('HSV', 'Hessischer Schützenverband', r'^[0-9A-Za-z]{4,20}$', '', False),
]


def seed(apps, schema_editor):
    Federation = apps.get_model('masterdata', 'Federation')
    for i, (code, name, pattern, hint, default) in enumerate(FEDERATIONS):
        Federation.objects.update_or_create(code=code, defaults={
            'name': name, 'member_no_pattern': pattern, 'member_no_hint': hint,
            'is_default': default, 'sort_order': i})


class Migration(migrations.Migration):
    dependencies = [('masterdata', '0004_federation')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
