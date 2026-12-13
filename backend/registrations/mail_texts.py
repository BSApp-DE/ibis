"""Anpassbare Mailtexte für Melder (Betreff, Einleitung, Schlusstext) mit Platzhaltern.

Reihenfolge: Text am Turnier → Text des Vereins → Standardtext (unten). Anmeldedaten, offene Punkte, Zahlungshinweis
mit Verwendungszweck, Begründungen und Links fügt das System immer selbst ein (Templates unter `templates/emails/`),
damit keine Pflichtangabe verloren geht.

Format der Freitexte: einfacher Text. Leerzeile = neuer Absatz, `**fett**`. Platzhalter in geschweiften Klammern,
z. B. `{vorname}`. Werte werden HTML-maskiert; es wird kein Template-Code der Benutzer ausgeführt.
"""
import re
from dataclasses import dataclass

from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

KINDS: dict[str, dict[str, str]] = {
    'EINGANG_BESTAETIGT': {
        'label': 'Eingang, sofort bestätigt',
        'subject': 'Anmeldung bestätigt: {turnier}',
        'intro': 'Hallo,\n\ndie Anmeldung ist eingegangen und **bestätigt**:',
        'outro': '',
    },
    'EINGANG_VORLAEUFIG': {
        'label': 'Eingang, vorläufig (Voraussetzungen offen)',
        'subject': 'Anmeldung eingegangen (vorläufig): {turnier}',
        'intro': 'Hallo,\n\ndie Anmeldung ist eingegangen. Sie ist **vorläufig**, bis die Eingangsvoraussetzungen erfüllt sind:',
        'outro': '',
    },
    'BESTAETIGT': {
        'label': 'Finale Bestätigung',
        'subject': 'Finale Bestätigung der Anmeldung: {turnier}',
        'intro': '**Finale Bestätigung der Anmeldung:** Alle Eingangsvoraussetzungen sind erfüllt.',
        'outro': 'Wir freuen uns auf den Start!',
    },
    'DOKUMENT_ABGELEHNT': {
        'label': 'Schießzettel abgelehnt',
        'subject': 'Schießzettel abgelehnt: {turnier}',
        'intro': 'Der Schießzettel zu dieser Anmeldung wurde **abgelehnt**:',
        'outro': '',
    },
    'ABGELEHNT': {
        'label': 'Anmeldung abgelehnt (Meldeschluss)',
        'subject': 'Anmeldung abgelehnt: {turnier}',
        'intro': 'Die Anmeldung wurde **abgelehnt**, weil die Eingangsvoraussetzungen zum Meldeschluss nicht erfüllt waren.',
        'outro': 'Bei Fragen wende dich bitte an den Ausrichter (Kontakt siehe Ausschreibung).',
    },
    'STORNIERT': {
        'label': 'Storno durch den Ausrichter',
        'subject': 'Anmeldung storniert: {turnier}',
        'intro': 'Die Anmeldung wurde vom Ausrichter **storniert**:',
        'outro': 'Bei Fragen wende dich bitte an den Ausrichter (Kontakt siehe Ausschreibung).',
    },
}

PLACEHOLDERS: dict[str, str] = {
    'vorname': 'Vorname des Schützen',
    'nachname': 'Nachname des Schützen',
    'turnier': 'Bezeichnung des Turniers',
    'termin': 'Termin des Turniers',
    'ort': 'Ort des Turniers',
    'meldeschluss': 'Meldeschluss',
    'anmeldenummer': 'Anmeldenummer, z. B. A-0042',
    'klasse': 'Wettkampfklasse',
    'gebuehr': 'Gebühr der Anmeldung',
    'ausrichter': 'ausrichtender Verein',
}

MAX_SUBJECT = 200
MAX_TEXT = 3000
_PLACEHOLDER_RE = re.compile(r'\{([a-zA-ZäöüÄÖÜ_]+)\}')
_P_STYLE = 'margin:0 0 16px 0;'


def unknown_placeholders(*texts: str) -> list[str]:
    found = {m for text in texts for m in _PLACEHOLDER_RE.findall(text or '')}
    return sorted(found - PLACEHOLDERS.keys())


def _fmt_date(d) -> str:
    return d.strftime('%d.%m.%Y') if d else ''


def values_for(r) -> dict[str, str]:
    """Platzhalterwerte einer Anmeldung (auch für die Vorschau mit Beispieldaten)."""
    t = r.tournament
    termin = _fmt_date(t.date_from)
    if t.date_to and t.date_to != t.date_from:
        termin += f' – {_fmt_date(t.date_to)}'
    klasse = r.custom_class.name if r.custom_class else f'{r.competition_class.number} {r.competition_class.name}'
    fee = r.fee_amount
    return {
        'vorname': r.snapshot_first_name, 'nachname': r.snapshot_last_name, 'turnier': t.title,
        'termin': termin, 'ort': t.location, 'meldeschluss': _fmt_date(t.registration_deadline),
        'anmeldenummer': r.reference, 'klasse': klasse,
        'gebuehr': '' if fee is None else f'{fee:.2f} €'.replace('.', ','),
        'ausrichter': t.verein.name,
    }


def substitute(text: str, values: dict[str, str]) -> str:
    return _PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), text or '')


def to_html(text: str, values: dict[str, str]) -> SafeString:
    """Freitext → HTML-Absätze. Text und Werte werden maskiert, nur `**fett**` und Zeilenumbrüche werden umgesetzt."""
    escaped_values = {k: str(escape(v)) for k, v in values.items()}
    out = []
    for block in re.split(r'\n\s*\n', (text or '').strip()):
        if not block.strip():
            continue
        html = substitute(str(escape(block.strip())), escaped_values)
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        out.append(f'<p style="{_P_STYLE}">{html.replace(chr(10), "<br>")}</p>')
    return mark_safe(''.join(out))


@dataclass
class Text:
    subject: str
    intro: str
    outro: str
    source: str  # TURNIER, VEREIN, STANDARD


def default_text(kind: str) -> Text:
    d = KINDS[kind]
    return Text(d['subject'], d['intro'], d['outro'], 'STANDARD')


def verein_text(verein, kind: str) -> Text:
    from .models import MailText

    m = MailText.objects.filter(verein=verein, kind=kind).first()
    return Text(m.subject, m.intro, m.outro, 'VEREIN') if m else default_text(kind)


def effective_text(tournament, kind: str) -> Text:
    """Gilt für ein Turnier: eigener Text, sonst Vereinstext, sonst Standard."""
    from .models import MailText

    m = MailText.objects.filter(tournament=tournament, kind=kind).first()
    return Text(m.subject, m.intro, m.outro, 'TURNIER') if m else verein_text(tournament.verein, kind)
