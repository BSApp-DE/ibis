"""Meldeschluss ist immer ein ganzer Tag (DateTime → Date, Tag in Ortszeit)."""
from django.db import migrations, models
from django.utils import timezone


def to_local_date(apps, schema_editor):
    Tournament = apps.get_model('tournaments', 'Tournament')
    for t in Tournament.objects.all():
        t.registration_deadline_day = timezone.localtime(t.registration_deadline).date()
        t.save(update_fields=['registration_deadline_day'])


class Migration(migrations.Migration):

    dependencies = [
        ('tournaments', '0003_sport_year_editable'),
    ]

    operations = [
        migrations.AddField(
            model_name='tournament', name='registration_deadline_day', field=models.DateField(null=True),
        ),
        migrations.RunPython(to_local_date, migrations.RunPython.noop),
        migrations.RemoveField(model_name='tournament', name='registration_deadline'),
        migrations.RenameField(
            model_name='tournament', old_name='registration_deadline_day', new_name='registration_deadline',
        ),
        migrations.AlterField(model_name='tournament', name='registration_deadline', field=models.DateField()),
    ]
