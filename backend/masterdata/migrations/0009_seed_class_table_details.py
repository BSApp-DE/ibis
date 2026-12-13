"""Weitere Angaben der WSV-Tabelle 2027 (docs/WSV-Jahrgangsstufen_2027_v1.pdf): „bis Meisterschaft“, Pfeile, Mannschaft,
„wahlweise Vegas-Spot“ und die Regelwerksverweise je Disziplin und Wettkampf (Spaltenköpfe).

Ausgelesen über die Spaltenpositionen; je Klasse und Wettkampf (Meisterschaft, Pfeile, Mannschaft).
Zusammengelegte Klassen („bXXX“) stehen schon in `merged_into` (0007) und haben hier nur ggf. die Mannschaft.
"""
from django.db import migrations

F, H, FE, D3 = 'WA_FREIEN', 'HALLE', 'FELD', '3D'

DETAILS = {
    10: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    11: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'b10'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    12: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('DM', '', '')},
    13: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'b12')},
    14: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M')},
    15: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'b14')},
    20: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', ''), D3: ('LM m/w', '', '')},
    21: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', ''), D3: ('LM m/w', '', '')},
    22: {F: ('LM/DM', '2x/1x 36', 'gem. M*'), H: ('LM', '2x 30', 'gem. M*')},
    23: {F: ('LM/DM', '2x/1x 36', 'gem. M*'), H: ('LM', '2x 30', 'gem. M*')},
    24: {F: ('LM', '1x 36', 'gem. M*'), H: ('LM', '1x 30', 'gem. M*')},
    25: {F: ('LM', '1x 36', 'gem. M*'), H: ('LM', '1x 30', 'gem. M*')},
    30: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', '')},
    31: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', '')},
    40: {F: ('DM', '2x 36', 'b10+11'), H: ('DM', '2x 30', 'b10')},
    41: {F: ('DM', '2x 36', 'b10+11'), H: ('DM', '2x 30', 'b10')},
    110: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    111: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'b110'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    112: {F: ('DM', '2x 36', 'b110'), H: ('DM', '2x 30', 'b110'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    113: {F: ('DM', '2x 36', 'b111'), H: ('DM', '2x 30', 'b110')},
    114: {F: ('DM', '2x 36', 'b110'), H: ('DM', '2x 30', 'b110*')},
    115: {F: ('', '', 'b111')},
    120: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('LM', '', ''), D3: ('LM', '', '')},
    122: {F: ('LM/DM', '2x/1x 36', 'M'), H: ('LM', '2x 30', 'M*')},
    130: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M')},
    140: {F: ('', '', 'b110+111'), H: ('', '', 'b110+111')},
    210: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    211: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'b210'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    212: {F: ('DM', '2x 36', 'b210'), H: ('DM', '2x 30', 'b210'), FE: ('DM', '', ''), D3: ('DM', '', '')},
    213: {F: ('DM', '2x 36', 'b211'), H: ('DM', '2x 30', 'b210'), D3: ('DM', '', '')},
    214: {F: ('DM', '2x 36', 'b210'), H: ('DM', '2x 30', 'b210')},
    215: {F: ('', '', 'b211')},
    220: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', ''), D3: ('DM m/w', '', '')},
    221: {F: ('DM', '2x 36', 'gem. M'), H: ('DM', '2x 30', 'gem. M'), FE: ('DM m/w', '', ''), D3: ('DM m/w', '', '')},
    222: {F: ('LM/DM', '2x/1x 36', 'gem. M'), H: ('LM m/w', '2x 30', 'gem. M*')},
    223: {F: ('LM/DM', '2x/1x 36', 'gem. M'), H: ('LM m/w', '2x 30', 'gem. M*')},
    230: {F: ('DM', '2x 36', 'M'), H: ('DM', '2x 30', 'M'), FE: ('DM', '', '')},
    240: {F: ('', '', 'b210+211')},
    310: {F: ('LM', '2x 36', ''), H: ('LM', '2x 30', ''), FE: ('LM', '', ''), D3: ('DM', '', '')},
    311: {F: ('LM', '2x 36', ''), H: ('LM', '2x 30', ''), FE: ('LM', '', ''), D3: ('DM', '', '')},
    312: {D3: ('DM', '', '')},
    314: {D3: ('DM', '', '')},
    320: {D3: ('LM', '', '')},
    410: {FE: ('LM', '', ''), D3: ('DM', '', '')},
    411: {FE: ('LM', '', ''), D3: ('DM', '', '')},
    412: {FE: ('LM', '', ''), D3: ('DM', '', '')},
    413: {FE: ('LM', '', ''), D3: ('DM', '', '')},
    414: {D3: ('DM', '', '')},
    420: {D3: ('DM', '', '')},
    430: {D3: ('DM', '', '')},
}

# „40 cm *“ = wahlweise Vegas-Spot (Halle)
VEGAS = [30, 31, 14, 15]

RULES = {
    'RB': {F: '6.10.', H: '6.20.', FE: '6.30.', D3: '6.60.'},
    'CB': {F: '6.15.', H: '6.25.', FE: '6.50.', D3: '6.65.'},
    'BB': {F: '6.16.', H: '6.26.', FE: '6.40.', D3: '6.66.'},
    'LB': {F: 'RP (6.17.)', H: 'RP (6.27.)', FE: 'RP (6.37.)', D3: '6.67.'},
    'TB': {F: 'RP (6.18.)', H: 'RP (6.28.)', FE: 'RP (6.38.)', D3: '6.68.'},
}


def seed(apps, schema_editor):
    ClassSetup = apps.get_model('masterdata', 'ClassSetup')
    CompetitionClass = apps.get_model('masterdata', 'CompetitionClass')
    Discipline = apps.get_model('masterdata', 'Discipline')
    CompetitionRule = apps.get_model('masterdata', 'CompetitionRule')
    for number, per_type in DETAILS.items():
        cc = CompetitionClass.objects.filter(number=number).first()
        if cc is None:
            continue
        for ct, (championship, arrows, team) in per_type.items():
            ClassSetup.objects.update_or_create(
                competition_class=cc, competition_type=ct,
                defaults={'championship': championship, 'arrows': arrows, 'team': team},
            )
    ClassSetup.objects.filter(competition_class__number__in=VEGAS, competition_type=H).update(
        face_option='wahlweise Vegas-Spot',
    )
    for code, per_type in RULES.items():
        d = Discipline.objects.filter(code=code).first()
        if d is None:
            continue
        for ct, ref in per_type.items():
            CompetitionRule.objects.update_or_create(discipline=d, competition_type=ct, defaults={'spo_ref': ref})


def unseed(apps, schema_editor):
    apps.get_model('masterdata', 'CompetitionRule').objects.all().delete()
    apps.get_model('masterdata', 'ClassSetup').objects.update(championship='', arrows='', team='', face_option='')


class Migration(migrations.Migration):
    dependencies = [('masterdata', '0008_class_table_details')]
    operations = [migrations.RunPython(seed, unseed)]
