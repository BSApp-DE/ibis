"""Ergebniserfassung, Freigabe, Exporte und öffentliche Ergebnislisten (01, 3.5–3.7).

Rechte: Sportleiter des Ausrichters (bzw. Admin). Lesen/Export `tournaments.view_tournament`, Erfassen und
Freigeben `tournaments.change_tournament`. Öffentlich sind nur freigegebene Ergebnisse mit reduzierten Feldern.
Bei Ligen gibt es keine Ergebniserfassung. Nach der Freigabe sind Ergebnisse gesperrt, bis sie zurückgenommen wird.
"""
from django.db import transaction
from django.http import HttpResponse
from ninja.errors import HttpError
from ninja_extra import api_controller, route
from ninja_jwt.authentication import JWTAuth

from registrations import workflow
from registrations.documents import content_type_of
from registrations.exports import XLSX_CONTENT_TYPE
from registrations.models import Registration
from tournaments.api import _get_tournament
from tournaments.models import Tournament

from .exports import forwarding_xlsx, results_xlsx
from .models import Result
from .ranking import RankedEntry, ranked_entries, ranking_groups
from .schemas import PublicResultListSchema, PublicResultsSchema, ResultsSchema, SaveResultsSchema

Status = Tournament.Status


def _class_label(r: Registration) -> str:
    label = f'{r.competition_class.number} {r.competition_class.name}'
    return f'{r.custom_class.name} ({label})' if r.custom_class else label


def _public_row(x: RankedEntry) -> dict:
    r = x.registration
    return {
        'rank': x.rank, 'last_name': r.snapshot_last_name, 'first_name': r.snapshot_first_name,
        'club_name': r.snapshot_club_name, 'class_label': _class_label(r),
        'status': x.result.status, 'value_1': x.result.value_1, 'value_2': x.result.value_2,
    }


def _public_dict(t: Tournament, ranked: list[RankedEntry]) -> dict:
    return {
        'id': t.id, 'title': t.title, 'verein_name': t.verein.name, 'competition_type': t.competition_type,
        'date_from': t.date_from, 'date_to': t.date_to, 'location': t.location,
        'value1_label': t.value1_label, 'value1_type': t.value1_type, 'value2_enabled': t.value2_enabled,
        'value2_label': t.value2_label, 'value2_type': t.value2_type,
        'groups': [{'title': g.title, 'rows': [_public_row(x) for x in g.entries]} for g in ranking_groups(ranked)],
    }


def _row(x: RankedEntry) -> dict:
    r = x.registration
    return {
        'registration_id': r.id, 'reference': r.reference, 'last_name': r.snapshot_last_name,
        'first_name': r.snapshot_first_name, 'club_name': r.snapshot_club_name, 'class_label': _class_label(r),
        'group_title': x.group.title, 'forwarding_requested': r.forwarding_requested,
        'has_document': bool(r.document), 'document_content_type': content_type_of(r.document.name) if r.document else '',
        'status': x.result.status if x.result else '',
        'value_1': x.result.value_1 if x.result else None, 'value_2': x.result.value_2 if x.result else None,
        'rank': x.rank,
    }


def _results_dict(t: Tournament) -> dict:
    ranked = ranked_entries(t)
    return {
        **_public_dict(t, ranked), 'tournament_status': t.status, 'editable': t.status == Status.VEROEFFENTLICHT,
        'deadline_passed': t.deadline_passed(), 'registration_deadline': t.registration_deadline,
        'forwarding_enabled': t.forwarding_enabled,
        'forwarding_count': sum(
            1 for x in ranked
            if x.registration.forwarding_requested and x.result and x.result.status == Result.Status.OK
        ),
        'open_count': sum(1 for x in ranked if not x.result),
        'rows': [_row(x) for x in ranked],
    }


def _tournament(user, tournament_id: int, perm: str) -> Tournament:
    t = _get_tournament(user, tournament_id, perm)
    if t.kind == Tournament.Kind.LIGA:
        raise HttpError(400, 'Bei Ligen werden keine Ergebnisse erfasst.')
    workflow.process_deadline(t)  # nicht erfüllte Voraussetzungen zum Meldeschluss: keine Ergebniszeile
    return t


def _lock(t: Tournament, status: str, message: str) -> Tournament:
    """Sperrt das Turnier, damit Erfassen und Freigeben nicht gleichzeitig laufen."""
    locked = Tournament.objects.select_for_update().select_related('verein').get(pk=t.pk)
    if locked.status != status:
        raise HttpError(400, message)
    return locked


def _download(content: bytes, name: str) -> HttpResponse:
    response = HttpResponse(content, content_type=XLSX_CONTENT_TYPE)
    response['Content-Disposition'] = f'attachment; filename="{name}.xlsx"'
    response['Cache-Control'] = 'no-store'
    return response


@api_controller('/tournaments', tags=['Ergebnisse'], auth=JWTAuth())
class ResultController:

    @route.get('/{tournament_id}/results', response=ResultsSchema)
    def get_results(self, request, tournament_id: int):
        return _results_dict(_tournament(request.user, tournament_id, 'view'))

    @route.put('/{tournament_id}/results', response=ResultsSchema)
    def save_results(self, request, tournament_id: int, data: SaveResultsSchema):
        """Speichert die übergebenen Zeilen (alle oder keine); nicht genannte Starts bleiben unverändert."""
        t = _tournament(request.user, tournament_id, 'change')
        with transaction.atomic():
            t = _lock(t, Status.VEROEFFENTLICHT, 'Ergebnisse lassen sich nur bei veröffentlichten Turnieren erfassen. '
                                                'Nach der Freigabe bitte zuerst die Freigabe zurücknehmen.')
            starts = {r.id: r for r in t.registrations.filter(status=Registration.Status.AKTIV)}
            if len({row.registration_id for row in data.results}) != len(data.results):
                raise HttpError(400, 'Ein Start kommt mehrfach vor.')
            for row in data.results:
                r = starts.get(row.registration_id)
                if r is None:
                    raise HttpError(400, 'Eine Anmeldung ist nicht mehr aktiv. Bitte die Seite neu laden.')
                if not row.status:
                    Result.objects.filter(registration=r).delete()
                    continue
                if row.status not in Result.Status.values:
                    raise HttpError(400, 'Unbekannter Ergebnisstatus.')
                ok = row.status == Result.Status.OK
                if ok and row.value_1 is None:
                    raise HttpError(
                        400, f'{r.snapshot_last_name}, {r.snapshot_first_name}: „{t.value1_label}“ fehlt.')
                Result.objects.update_or_create(registration=r, defaults={
                    'status': row.status, 'value_1': row.value_1 if ok else None,
                    'value_2': row.value_2 if ok and t.value2_enabled else None, 'entered_by': request.user,
                })
        return _results_dict(t)

    @route.post('/{tournament_id}/results/release', response=ResultsSchema)
    def release(self, request, tournament_id: int):
        """Gibt die Ergebnisse frei: öffentlich sichtbar, gesperrt, Weitermeldungen gelten."""
        t = _tournament(request.user, tournament_id, 'change')
        if not t.deadline_passed():
            raise HttpError(400, 'Die Ergebnisse können erst nach dem Meldeschluss freigegeben werden.')
        with transaction.atomic():
            t = _lock(t, Status.VEROEFFENTLICHT, 'Nur Ergebnisse eines veröffentlichten Turniers können freigegeben werden.')
            active = t.registrations.filter(status=Registration.Status.AKTIV)
            if not active.exists():
                raise HttpError(400, 'Es gibt keine Anmeldungen.')
            missing = active.filter(result__isnull=True).count()
            if missing:
                raise HttpError(400, f'Es fehlen noch {missing} Ergebnis(se).')
            t.status = Status.ERGEBNISSE_FREIGEGEBEN
            t.save(update_fields=['status', 'updated_at'])
        return _results_dict(t)

    @route.post('/{tournament_id}/results/withdraw', response=ResultsSchema)
    def withdraw(self, request, tournament_id: int):
        """Nimmt die Freigabe zurück, um Ergebnisse zu korrigieren; sie sind dann nicht mehr öffentlich."""
        t = _tournament(request.user, tournament_id, 'change')
        with transaction.atomic():
            t = _lock(t, Status.ERGEBNISSE_FREIGEGEBEN, 'Die Ergebnisse sind nicht freigegeben.')
            t.status = Status.VEROEFFENTLICHT
            t.save(update_fields=['status', 'updated_at'])
        return _results_dict(t)

    @route.get('/{tournament_id}/export/results')
    def export_results(self, request, tournament_id: int):
        t = _tournament(request.user, tournament_id, 'view')
        return _download(results_xlsx(t), f'ergebnisse-{t.id}')

    @route.get('/{tournament_id}/export/forwarding')
    def export_forwarding(self, request, tournament_id: int):
        """Weitermeldeliste, erst nach der Freigabe (02a, 4.4a)."""
        t = _tournament(request.user, tournament_id, 'view')
        if not t.forwarding_enabled:
            raise HttpError(400, 'Dieses Turnier sieht keine Weitermeldung vor.')
        if t.status != Status.ERGEBNISSE_FREIGEGEBEN:
            raise HttpError(400, 'Die Weitermeldeliste gibt es erst nach der Freigabe der Ergebnisse.')
        return _download(forwarding_xlsx(t), f'weitermeldung-{t.id}')


# Bewusst öffentlich (01, 3.6): nur freigegebene Ergebnisse, reduzierte Felder
@api_controller('/public/results', tags=['Ergebnisse'], auth=None)
class PublicResultController:

    @route.get('', response=list[PublicResultListSchema])
    def list_results(self, request):
        """Die letzten 100 öffentlichen Turniere mit Ergebnissen; nicht öffentliche nur über den Link."""
        qs = Tournament.objects.select_related('verein').filter(
            status=Status.ERGEBNISSE_FREIGEGEBEN, is_public=True,
        ).order_by('-date_to', 'title')[:100]
        return [
            {'id': t.id, 'title': t.title, 'verein_name': t.verein.name, 'kind': t.kind,
             'competition_type': t.competition_type, 'date_from': t.date_from, 'date_to': t.date_to,
             'location': t.location}
            for t in qs
        ]

    @route.get('/{tournament_id}', response=PublicResultsSchema)
    def get_results(self, request, tournament_id: int):
        t = Tournament.objects.select_related('verein').filter(
            pk=tournament_id, status=Status.ERGEBNISSE_FREIGEGEBEN,
        ).first()
        if t is None:
            raise HttpError(404, 'Keine Ergebnisse veröffentlicht')
        return _public_dict(t, ranked_entries(t))
