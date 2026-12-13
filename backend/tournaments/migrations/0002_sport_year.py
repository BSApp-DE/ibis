from django.db import migrations, models


def fill_sport_year(apps, schema_editor):
    from masterdata.models import sport_year_for

    Tournament = apps.get_model('tournaments', 'Tournament')
    for t in Tournament.objects.all():
        t.sport_year = sport_year_for(t.date_from)
        t.save(update_fields=['sport_year'])


class Migration(migrations.Migration):
    dependencies = [
        ('tournaments', '0001_initial'),
        ('masterdata', '0002_seed_wsv_classes'),
    ]

    operations = [
        migrations.AddField(
            model_name='tournament',
            name='sport_year',
            field=models.PositiveSmallIntegerField(default=0, editable=False),
            preserve_default=False,
        ),
        migrations.RunPython(fill_sport_year, migrations.RunPython.noop),
    ]
