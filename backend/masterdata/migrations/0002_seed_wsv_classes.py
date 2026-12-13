"""Stammdaten nach WSV-Jahrgangsstufen 2027 (docs/projekt/01a-wettkampfklassen-2027.md).

Altersgrenzen nach DSB-SpO 0.7.1 (Alter = Sportjahr − Geburtsjahr). Klassen mit zwei Nummern haben
getrennte Wertung (m/w), Klassen mit einer Nummer gemeinsame Wertung (gender leer); Herren/Damen,
Master und Senioren haben immer eigene Nummern je Geschlecht.
"""
from django.db import migrations

DISCIPLINES = [('RB', 'Recurve', 1), ('CB', 'Compound', 2), ('BB', 'Blankbogen', 3),
               ('LB', 'Langbogen', 4), ('TB', 'Traditioneller Bogen', 5)]

# code, name, name_m, name_w, min, max, strength, promotable, is_youth
AGE_CLASSES = [
    ('SCHUELER_C', 'Schüler C', 'Schüler C m', 'Schüler C w', 0, 10, 0, False, True),
    ('SCHUELER_B', 'Schüler B', 'Schüler B m', 'Schüler B w', 11, 12, 0, False, True),
    ('SCHUELER_A', 'Schüler A', 'Schüler A m', 'Schüler A w', 13, 14, 0, False, True),
    ('JUGEND', 'Jugend', 'Jugend m', 'Jugend w', 15, 17, 0, False, True),
    ('JUNIOREN', 'Junioren', 'Junioren m', 'Junioren w', 18, 20, 1, True, True),
    ('HERREN_DAMEN', 'Herren/Damen', 'Herren', 'Damen', 21, 49, 3, False, False),
    ('MASTER', 'Master', 'Master m', 'Master w', 50, 65, 2, True, False),
    ('SENIOREN', 'Senioren', 'Senioren', 'Seniorinnen', 66, None, 1, True, False),
]

_ADULT = [('HERREN_DAMEN', (10, 11)), ('MASTER', (12, 13)), ('SENIOREN', (14, 15))]


def _adult(base):
    return [(code, (base + m, base + w)) for code, (m, w) in _ADULT]


# Disziplin → [(Altersklasse, Nummer gemeinsam | (Nummer m, Nummer w))], valid_from
CLASSES = {
    'RB': ([('SCHUELER_C', (24, 25)), ('SCHUELER_B', (22, 23)), ('SCHUELER_A', (20, 21)),
            ('JUGEND', (30, 31)), ('JUNIOREN', (40, 41))] + _adult(0), None),
    'CB': ([('SCHUELER_B', 122), ('SCHUELER_A', 120), ('JUGEND', 130), ('JUNIOREN', 140)]
           + _adult(100), None),
    'BB': ([('SCHUELER_B', (222, 223)), ('SCHUELER_A', (220, 221)), ('JUGEND', 230),
            ('JUNIOREN', 240)] + _adult(200), None),
    'LB': ([('SCHUELER_A', 320), ('JUGEND', 330), ('JUNIOREN', 340)] + _adult(300), None),
    'TB': ([('SCHUELER_A', 420), ('JUGEND', 430), ('JUNIOREN', 440)] + _adult(400), 2027),
}


def seed(apps, schema_editor):
    Discipline = apps.get_model('masterdata', 'Discipline')
    AgeClass = apps.get_model('masterdata', 'AgeClass')
    CompetitionClass = apps.get_model('masterdata', 'CompetitionClass')

    disc = {}
    for code, name, order in DISCIPLINES:
        disc[code], _ = Discipline.objects.update_or_create(
            code=code, defaults={'name': name, 'sort_order': order})
    ages = {}
    for i, (code, name, nm, nw, lo, hi, strength, promotable, youth) in enumerate(AGE_CLASSES):
        ages[code], _ = AgeClass.objects.update_or_create(code=code, defaults={
            'name': name, 'name_m': nm, 'name_w': nw, 'min_age': lo, 'max_age': hi,
            'strength': strength, 'promotable': promotable, 'is_youth': youth, 'sort_order': i})

    for dcode, (entries, valid_from) in CLASSES.items():
        d = disc[dcode]
        for acode, numbers in entries:
            a = ages[acode]
            if isinstance(numbers, tuple):
                variants = [(numbers[0], 'M', a.name_m), (numbers[1], 'W', a.name_w)]
            else:
                variants = [(numbers, '', a.name)]
            for number, gender, label in variants:
                CompetitionClass.objects.update_or_create(number=number, defaults={
                    'name': f'{d.name} {label}', 'discipline': d, 'age_class': a,
                    'gender': gender, 'valid_from': valid_from})


class Migration(migrations.Migration):
    dependencies = [('masterdata', '0001_initial')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
