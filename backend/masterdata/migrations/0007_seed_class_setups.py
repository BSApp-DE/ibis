"""Entfernungen und Auflagen bzw. Pflöcke je Klasse und Wettkampf aus der WSV-Tabelle 2027
(docs/WSV-Jahrgangsstufen_2027_v1.pdf, Spalten 6.1x Freien, 6.2x Halle, 6.3x/6.4x Feld, 6.6x 3D).

Kurzschreibweise: (Entfernung, Auflage) für Halle/Freien, ('peg', Pflock, von, bis) für Feld/3D,
'b10/11' = gewertet bei Klasse 10 (m) bzw. 11 (w) und geschossen wie diese.
"""
from django.db import migrations

F, H, FE, D3 = 'WA_FREIEN', 'HALLE', 'FELD', '3D'


def peg(color, lo, hi):
    return ('peg', color, lo, hi)


RB_ADULT = {F: (70, '122 cm'), H: (18, 'Spots'), FE: peg('rot', 10, 60), D3: peg('rot', 5, 45)}
CB_ADULT = {F: (50, '80er Spot'), H: (18, 'Spots'), FE: peg('rot', 10, 60), D3: peg('rot', 5, 45)}
BB_ADULT = {F: (50, '122 cm'), H: (18, '40 cm'), FE: peg('blau', 5, 50), D3: peg('blau', 5, 30)}
LB_ADULT = {F: (25, '80 cm'), H: (18, '60 cm'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)}

SETUPS = {
    # Recurve
    24: {F: (15, '80 cm'), H: (15, '80 cm')},
    25: {F: (15, '80 cm'), H: (15, '80 cm')},
    22: {F: (25, '80 cm'), H: (18, '80 cm')},
    23: {F: (25, '80 cm'), H: (18, '80 cm')},
    20: {F: (40, '122 cm'), H: (18, '60 cm'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)},
    21: {F: (40, '122 cm'), H: (18, '60 cm'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)},
    30: {F: (60, '122 cm'), H: (18, '40 cm'), FE: peg('blau', 5, 50), D3: 'b10/11'},
    31: {F: (60, '122 cm'), H: (18, '40 cm'), FE: peg('blau', 5, 50), D3: 'b10/11'},
    40: {F: (70, '122 cm'), H: (18, 'Spots'), FE: 'b10/11', D3: 'b10/11'},
    41: {F: (70, '122 cm'), H: (18, 'Spots'), FE: 'b10/11', D3: 'b10/11'},
    10: RB_ADULT,
    11: RB_ADULT,
    12: {F: (60, '122 cm'), H: (18, 'Spots'), FE: peg('rot', 10, 60), D3: 'b10'},
    13: {F: (60, '122 cm'), H: (18, 'Spots'), FE: 'b11', D3: 'b11'},
    14: {F: (50, '122 cm'), H: (18, '40 cm'), FE: 'b12', D3: 'b10'},
    15: {F: (50, '122 cm'), H: (18, '40 cm'), FE: 'b11', D3: 'b11'},
    # Compound
    122: {F: (25, '80 cm'), H: (18, '80er Spot')},
    120: {F: (40, '80er Spot'), H: (18, '60er Spot'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)},
    130: {F: (50, '80er Spot'), H: (18, 'Spots'), FE: 'b110/111', D3: 'b110/111'},
    140: {F: 'b110/111', H: 'b110/111', FE: 'b110/111', D3: 'b110/111'},
    110: CB_ADULT,
    111: CB_ADULT,
    112: CB_ADULT,
    113: {F: (50, '80er Spot'), H: (18, 'Spots'), FE: 'b111', D3: 'b111'},
    114: {F: (50, '80er Spot'), H: (18, 'Spots'), FE: 'b112', D3: 'b112'},
    115: {F: 'b113', H: 'b113', FE: 'b111', D3: 'b111'},
    # Blankbogen
    222: {F: (20, '80 cm'), H: (18, '80 cm')},
    223: {F: (20, '80 cm'), H: (18, '80 cm')},
    220: {F: (30, '122 cm'), H: (18, '60 cm'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)},
    221: {F: (30, '122 cm'), H: (18, '60 cm'), FE: peg('gelb', 5, 40), D3: peg('blau', 5, 30)},
    230: {F: (50, '122 cm'), H: (18, '40 cm'), FE: peg('gelb', 5, 40), D3: 'b210/211'},
    240: {F: 'b210/211', H: 'b210/211', FE: 'b210/211', D3: 'b210/211'},
    210: BB_ADULT,
    211: BB_ADULT,
    212: BB_ADULT,
    213: {F: (50, '122 cm'), H: (18, '40 cm'), FE: 'b211', D3: peg('blau', 5, 30)},
    214: {F: (50, '122 cm'), H: (18, '40 cm'), FE: 'b212', D3: 'b212'},
    215: {F: 'b213', H: 'b213', FE: 'b211', D3: 'b213'},
    # Langbogen
    320: {D3: peg('blau', 5, 30)},
    330: {F: 'b310/311', H: 'b310/311', FE: 'b310/311', D3: 'b310/311'},
    340: {F: 'b310/311', H: 'b310/311', FE: 'b310/311', D3: 'b310/311'},
    310: LB_ADULT,
    311: LB_ADULT,
    312: {F: 'b310', H: 'b310', FE: 'b310', D3: peg('blau', 5, 30)},
    313: {F: 'b311', H: 'b311', FE: 'b311', D3: 'b311'},
    314: {F: 'b310', H: 'b310', FE: 'b310', D3: peg('blau', 5, 30)},
    315: {F: 'b311', H: 'b311', FE: 'b311', D3: 'b311'},
    # Traditioneller Bogen (nur Feld und 3D)
    420: {D3: peg('blau', 5, 30)},
    430: {D3: peg('blau', 5, 30)},
    440: {FE: 'b410/411', D3: 'b410/411'},
    410: {FE: peg('blau', 5, 40), D3: peg('blau', 5, 30)},
    411: {FE: peg('blau', 5, 40), D3: peg('blau', 5, 30)},
    412: {FE: peg('blau', 5, 30), D3: peg('blau', 5, 30)},
    413: {FE: peg('blau', 5, 30), D3: peg('blau', 5, 30)},
    414: {FE: 'b412', D3: peg('blau', 5, 30)},
    415: {FE: 'b413', D3: 'b413'},
}


def seed(apps, schema_editor):
    CompetitionClass = apps.get_model('masterdata', 'CompetitionClass')
    ClassSetup = apps.get_model('masterdata', 'ClassSetup')
    classes = {c.number: c for c in CompetitionClass.objects.all()}
    for number, per_type in SETUPS.items():
        cc = classes.get(number)
        if cc is None:
            continue
        for ctype, value in per_type.items():
            kw = {}
            if isinstance(value, str):
                kw['merged_into'] = value[1:]
            elif value[0] == 'peg':
                _, color, lo, hi = value
                kw.update(peg=color, distance_m=hi, distance_label=f'{lo}–{hi} m')
            else:
                dist, face = value
                kw.update(distance_m=dist, distance_label=f'{dist} m', face=face)
            ClassSetup.objects.update_or_create(competition_class=cc, competition_type=ctype, defaults=kw)


def unseed(apps, schema_editor):
    apps.get_model('masterdata', 'ClassSetup').objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('masterdata', '0006_class_setup'),
    ]

    operations = [migrations.RunPython(seed, unseed)]
