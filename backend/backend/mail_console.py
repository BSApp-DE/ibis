"""Lesbare Mail-Ausgabe in der Konsole (nur Entwicklung).

Djangos Konsolen-Backend gibt die rohe MIME-Nachricht aus (quoted-printable: „=“ wird zu „=3D“, lange Zeilen
werden mit „=“ umbrochen). Aus der Konsole kopierte Links sind dann kaputt. Dieses Backend gibt Betreff,
Empfänger und den Text-Teil im Klartext aus; Links stehen unverändert in einer eigenen Zeile.
"""
import re

from django.core.mail.backends.console import EmailBackend as ConsoleBackend

_URL_RE = re.compile(r'https?://\S+')


class ReadableConsoleBackend(ConsoleBackend):
    def write_message(self, message):
        links = _URL_RE.findall(message.body)
        lines = [
            '-' * 79,
            f'Betreff: {message.subject}',
            f'An: {", ".join(message.to)}',
            '',
            message.body.strip(),
        ]
        if links:
            lines += ['', 'Links:'] + [f'  {link}' for link in dict.fromkeys(links)]
        lines.append('-' * 79)
        self.stream.write('\n'.join(lines) + '\n')
