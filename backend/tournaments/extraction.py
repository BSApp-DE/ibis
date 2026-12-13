"""Regelbasierte Vorbelegung der Turnierdaten aus einer Ausschreibungs-PDF (ohne KI).

Konzept und Regeln: docs/projekt/02-technische-anforderungen.md, Abschnitt 3.
Das Ergebnis ist immer nur ein Vorschlag; der Sportleiter prüft und bestätigt ihn.
Lässt sich ein Feld nicht sicher erkennen, bleibt es leer (nicht raten).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, time
from pathlib import Path
from typing import BinaryIO

# --------------------------------------------------------------------------- Konfiguration
# Schlüsselbegriffe je Feld (regulärer Ausdruck, ganzes Wort am Zeilenanfang).

TERMIN_KEYWORDS = r'termine?|datum|wettkampftage?|turniertage?|veranstaltungstage?|zeitraum'
DEADLINE_KEYWORDS = (
	r'(?:an)?melde(?:schlu(?:ss|ß)|frist)|nennschlu(?:ss|ß)|deadline|(?:an)?meldung(?:en)?\s+bis'
)
LOCATION_KEYWORDS = (
	r'ort|austragungsort|veranstaltungsort|wettkampfort|wettkampfst(?:ä|ae)tte|'
	r'sportst(?:ä|ae)tte|austragungsst(?:ä|ae)tte|veranstaltungsst(?:ä|ae)tte|adresse|anschrift'
)
TITLE_KEYWORDS = r'\w*meisterschaft(?:en)?|\w*turnier|\w*cup|\w*pokal|\w*liga'

# Wettkampf (Tournament.competition_type); Reihenfolge = Priorität bei gleicher Zeile
COMPETITION_PATTERNS = [
	('FELD', r'\bfeldbogen\w*|\bfeld\b'),
	('3D', r'\b3[- ]?d\b'),
	('WA_FREIEN', r'\bfreien\b|\boutdoor\b'),
	('HALLE', r'\bhalle\b|\bhallen(?:runde|turnier|bedingungen|saison|meisterschaft)\w*'),
]

# Turnierart (Tournament.kind); Standard TURNIER
KIND_PATTERNS = [
	('VEREINSMEISTERSCHAFT', r'\bvereinsmeisterschaft(?:en)?\b'),
	('LIGA', r'\w*liga\b|\w*ligen\b'),
]

HEAD_LINES = 15  # Kopfbereich für Titel und Termin-Fallback
COMPETITION_HEAD_LINES = 25
MAX_RANGE_DAYS = 3  # Mehrere Termine mit größerem Abstand sind getrennte Wettkampftage

# --------------------------------------------------------------------------- Datumserkennung

MONTHS = {
	'januar': 1, 'jan': 1, 'februar': 2, 'feb': 2, 'märz': 3, 'maerz': 3, 'mär': 3, 'april': 4,
	'apr': 4, 'mai': 5, 'juni': 6, 'jun': 6, 'juli': 7, 'jul': 7, 'august': 8, 'aug': 8,
	'september': 9, 'sept': 9, 'sep': 9, 'oktober': 10, 'okt': 10, 'november': 11, 'nov': 11,
	'dezember': 12, 'dez': 12,
}  # fmt: skip
_MONTH = '|'.join(sorted(MONTHS, key=len, reverse=True))
_SEP = r'\s*(?:[-–]|und|bis)\s*'
_WEEKDAY = (
	r'(?:montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|mo|di|mi|do|fr|sa|so)\.?'
)

DATE_RE = re.compile(
	# 23.-24. Januar 2027 / 15. und 16. November 2026
	rf'(?<![\d.])(?P<rt_d1>\d{{1,2}})\.{_SEP}(?P<rt_d2>\d{{1,2}})\.\s*(?P<rt_m>{_MONTH})\b\.?\s*(?P<rt_y>\d{{4}})'
	# 23.-24.01.2027 / 15.11.–16.11.2026
	rf'|(?<![\d.])(?P<rn_d1>\d{{1,2}})\.(?:(?P<rn_m1>\d{{1,2}})\.)?{_SEP}(?P<rn_d2>\d{{1,2}})\.(?P<rn_m2>\d{{1,2}})\.(?P<rn_y>\d{{4}}|\d{{2}})(?!\d)'
	# 13. Dezember 2026 / 06.Dezember 2026
	rf'|(?<![\d.])(?P<st_d>\d{{1,2}})\.\s*(?P<st_m>{_MONTH})\b\.?\s*(?P<st_y>\d{{4}})?'
	# 13.12.2026 / 04.10.26
	r'|(?<![\d.])(?P<sn_d>\d{1,2})\.(?P<sn_m>\d{1,2})\.(?P<sn_y>\d{4}|\d{2})(?![\d.]\d)',
	re.IGNORECASE,
)
TIME_RE = re.compile(r'\b(\d{1,2})[:.](\d{2})\s*uhr|\bum\s+(\d{1,2})\s*uhr', re.IGNORECASE)
PLZ_RE = re.compile(r'\b\d{5}\s+[A-ZÄÖÜ]')
STREET_RE = re.compile(
	r'(?:str\.|straße|strasse|weg|platz|allee|gasse|ring|damm)\s*\d+\s*[a-z]?\b', re.IGNORECASE
)
# „Wort:“ am Zeilenanfang = neuer Abschnitt
SECTION_RE = re.compile(r'^(?:\d{1,2}\.\s*)?[A-ZÄÖÜa-zäöüß][\wäöüß\- ]{1,30}:')


@dataclass
class DateHit:
	start: int
	end: int
	date_from: date
	date_to: date


def _year(raw: str | None, context_year: int | None) -> int | None:
	if not raw:
		return context_year
	y = int(raw)
	return 2000 + y if y < 100 else y


def _month(raw: str) -> int:
	return int(raw) if raw.isdigit() else MONTHS[raw.lower()]


def find_dates(text: str, context_year: int | None = None) -> list[DateHit]:
	"""Findet deutsche Datumsangaben und Datumsbereiche in einer Zeile."""
	hits = []
	for m in DATE_RE.finditer(text):
		g = m.groupdict()
		try:
			if g['rt_d1']:
				y, mo = _year(g['rt_y'], None), _month(g['rt_m'])
				d1, d2 = date(y, mo, int(g['rt_d1'])), date(y, mo, int(g['rt_d2']))
			elif g['rn_d1']:
				y, mo2 = _year(g['rn_y'], None), int(g['rn_m2'])
				mo1 = int(g['rn_m1']) if g['rn_m1'] else mo2
				d1, d2 = date(y, mo1, int(g['rn_d1'])), date(y, mo2, int(g['rn_d2']))
			elif g['st_d']:
				y = _year(g['st_y'], context_year)
				if y is None:
					continue
				d1 = d2 = date(y, _month(g['st_m']), int(g['st_d']))
			else:
				d1 = d2 = date(_year(g['sn_y'], None), int(g['sn_m']), int(g['sn_d']))
		except ValueError:
			continue  # z. B. SpO-Nummern wie 6.20.30
		if d2 < d1:
			continue
		hits.append(DateHit(m.start(), m.end(), d1, d2))
	return hits


def find_time(text: str) -> time | None:
	m = TIME_RE.search(text)
	if not m:
		return None
	h, mi = (int(m[1]), int(m[2])) if m[1] else (int(m[3]), 0)
	return time(h, mi) if h < 24 and mi < 60 else None


# --------------------------------------------------------------------------- Hilfsfunktionen


def _strip_parens(text: str) -> str:
	return re.sub(r'\([^)]*\)', ' ', text)


def _keyword_re(keywords: str, colon_required: bool, allow_prefix: bool = False) -> re.Pattern:
	prefix = r'(?:[A-Za-zÄÖÜäöüß]+-)?' if allow_prefix else ''
	colon = r'\s*:' if colon_required else r'\s*:?'
	return re.compile(
		rf'^(?:\d{{1,2}}\.\s*)?{prefix}(?P<kw>{keywords})\b{colon}\s*(?P<rest>.*)$', re.IGNORECASE
	)


TERMIN_RE = _keyword_re(TERMIN_KEYWORDS, colon_required=False)
DEADLINE_RE = _keyword_re(DEADLINE_KEYWORDS, colon_required=False, allow_prefix=True)
LOCATION_RE = _keyword_re(LOCATION_KEYWORDS, colon_required=True)
WEEKDAY_END_RE = re.compile(rf'\b{_WEEKDAY}\s*,?\s*(?:den\s*)?$', re.IGNORECASE)
TERMIN_STOP_RE = re.compile(r'meld|frist|schlu(?:ss|ß)|stichtag', re.IGNORECASE)
HEAD_SKIP_RE = re.compile(
	r'melde|schlu(?:ss|ß)|stichtag|\bvom\b|\bstand\b|vorschie|deadline|frist', re.IGNORECASE
)
DEADLINE_SENTENCE_RE = re.compile(
	rf'\bbis\b(?:\s+(?:spätestens|zum|zur|am))*\s*(?:{_WEEKDAY}\s*,?\s*)?(?:den\s+)?$', re.IGNORECASE
)
MELD_RE = re.compile(r'\b(?:an)?meld', re.IGNORECASE)


def _join(parts: list[str]) -> str:
	"""Fügt umbrochene Zeilen zusammen (Trennstrich am Zeilenende bleibt erhalten)."""
	out = parts[0].strip()
	for p in parts[1:]:
		p = p.strip()
		if out.endswith('-'):
			out += p
		elif out.endswith(','):
			out += ' ' + p
		else:
			out += ', ' + p
	return out


def _clean_location(text: str) -> str:
	text = re.sub(r'^(?:auf\s+de[mr]|in\s+de[rmn]|im|in)\s+', '', text.strip(), flags=re.IGNORECASE)
	return re.sub(r'\s+', ' ', text).strip(' ,;.') or ''


def issue_date(line: str) -> date | None:
	"""Ausstellungsdatum im Muster „Ort, [den] Datum“ am Zeilenende (Kopf-/Fußzeile, Unterschrift)."""
	hits = find_dates(line)
	if len(hits) != 1 or line[hits[0].end :].strip():
		return None
	before = line[: hits[0].start].rstrip()
	if not re.search(r'[A-Za-zÄÖÜäöüß)],\s*(?:den)?$', before) or WEEKDAY_END_RE.search(before):
		return None
	return hits[0].date_from


# --------------------------------------------------------------------------- Ergebnis


@dataclass
class ExtractionResult:
	title: str | None = None
	kind: str = 'TURNIER'
	competition_type: str | None = None
	date_from: date | None = None
	date_to: date | None = None
	registration_deadline: date | None = None
	registration_deadline_time: time | None = None
	location: str | None = None
	additional_dates: list[date] = field(default_factory=list)
	sources: dict[str, str] = field(default_factory=dict)
	warnings: list[str] = field(default_factory=list)
	has_text: bool = True

	def to_json(self) -> dict:
		"""Für `Tournament.extraction` (Werte + Fundstellen)."""

		def conv(v):
			if isinstance(v, (date, time)):
				return v.isoformat()
			if isinstance(v, list):
				return [conv(x) for x in v]
			return v

		return {k: conv(v) for k, v in self.__dict__.items()}


# --------------------------------------------------------------------------- Extraktion


class _Extractor:
	def __init__(self, text: str, filename: str | None):
		self.lines = [re.sub(r'\s+', ' ', ln).strip() for ln in text.replace('\xa0', ' ').splitlines()]
		self.lines = [ln for ln in self.lines if ln]
		self.filename = filename
		self.r = ExtractionResult()
		self.issue = next((d for ln in self.lines if (d := issue_date(ln))), None)
		years = Counter(h.date_from.year for ln in self.lines[:60] for h in find_dates(ln))
		self.context_year = years.most_common(1)[0][0] if years else None
		self.termin_line: int | None = None

	def dates(self, text: str) -> list[DateHit]:
		return find_dates(text, self.context_year)

	def run(self) -> ExtractionResult:
		if sum(len(ln) for ln in self.lines) < 50:
			self.r.has_text = False
			self.r.warnings.append('Kein Text gefunden (Bild-PDF?). Bitte Daten manuell eingeben.')
			return self.r
		self.title()
		self.competition()
		self.kind()
		self.termin()
		self.deadline()
		self.location()
		self.plausibility()
		return self.r

	# ----------------------------------------------------------------- Titel
	def title(self):
		kw = re.compile(rf'\b(?:{TITLE_KEYWORDS})\b', re.IGNORECASE)
		bad_start = re.compile(
			r'^(?:\d{1,2}\.|[a-z]\.\s|an\b|hallo\b|liebe|diese|es\b|die\b|der\b|das\b|mit\b|bei\b|für\b)',
			re.IGNORECASE,
		)
		head = self.lines[:HEAD_LINES]
		for i, ln in enumerate(head):
			if not kw.search(ln) or bad_start.match(ln) or re.search(r'@|http|tel\.?:', ln, re.I):
				continue
			if len(ln.split()) > 10 or SECTION_RE.match(ln):
				continue
			title = re.sub(r'^ausschreibung\s*(?:zur|zum|der|für)?\s*', '', ln, flags=re.I)
			if not re.search(r'\b\d{4}\b', title) and i + 1 < len(head):
				nxt = head[i + 1]
				if (
					len(nxt) < 60
					and not SECTION_RE.match(nxt)
					and re.search(r'\b\d{4}\b|bogen|halle|freien|sportjahr', nxt, re.I)
					and not re.search(r'@|http', nxt)
				):
					title = f'{title} {nxt}'
			title = title.strip(' -–')
			if title.isupper():
				title = ' '.join(w.capitalize() if w.isalpha() else w for w in title.split())
			self.r.title, self.r.sources['title'] = title, ln
			return
		if self.filename:
			stem = Path(self.filename).stem
			if not re.fullmatch(r'[a-z0-9]{16,}', stem):
				t = re.sub(r'[_]+', ' ', stem)
				t = re.sub(r'\bausschreibung\b|\bv\d+\b', ' ', t, flags=re.I)
				t = re.sub(r'\s+', ' ', t).strip(' -–')
				if t:
					self.r.title, self.r.sources['title'] = t, f'Dateiname: {self.filename}'

	# ----------------------------------------------------------------- Wettkampf
	def competition(self):
		candidates = ([self.r.title] if self.r.title else []) + self.lines[:COMPETITION_HEAD_LINES]
		for ln in candidates:
			for ctype, pattern in COMPETITION_PATTERNS:
				if re.search(pattern, ln, re.IGNORECASE):
					self.r.competition_type, self.r.sources['competition_type'] = ctype, ln
					return

	# ----------------------------------------------------------------- Turnierart
	def kind(self):
		candidates = ([self.r.title] if self.r.title else []) + self.lines[:HEAD_LINES]
		for ln in candidates:
			for kind, pattern in KIND_PATTERNS:
				if re.search(pattern, ln, re.IGNORECASE):
					self.r.kind, self.r.sources['kind'] = kind, ln
					return

	# ----------------------------------------------------------------- Termin
	def termin(self):
		hits = []  # (keyword, dates, text, source-lines, line index)
		for i, ln in enumerate(self.lines):
			m = TERMIN_RE.match(ln)
			if not m:
				continue
			rest = _strip_parens(m['rest'])
			text, src, last = rest, [ln], i
			ds = self.dates(text)
			# „Freitag, 05.03.2027, 21:00 Uhr bis Samstag,“ ↵ „06.03.2027“
			if ds and i + 1 < len(self.lines) and re.search(r'\bbis\b\D*$', text[ds[-1].end :]):
				text += ' ' + self.lines[i + 1]
				src.append(self.lines[i + 1])
				ds, last = self.dates(text), i + 1
			# „Termine:“ mit Liste in den Folgezeilen
			if not ds and not rest.strip(' :'):
				for j in range(i + 1, min(i + 6, len(self.lines))):
					nxt = self.lines[j]
					if TERMIN_STOP_RE.search(nxt) or SECTION_RE.match(nxt):
						break
					d = self.dates(_strip_parens(nxt))
					if not d:
						break
					ds += d
					src.append(nxt)
					last = j
			if ds:
				hits.append((m['kw'].lower(), ds, text, src, last))

		if hits:
			kw0 = hits[0][0]
			if kw0.startswith('wettkampftag'):
				chosen = [h for h in hits if h[0].startswith('wettkampftag')]
			else:
				chosen = hits[:1]
			ds = [d for h in chosen for d in h[1]]
			text = hits[0][2]
			src = [s for h in chosen for s in h[3]]
			self.termin_line = hits[0][4]
		else:
			for i, ln in enumerate(self.lines[:HEAD_LINES]):
				if HEAD_SKIP_RE.search(ln) or issue_date(ln):
					continue
				ds = self.dates(_strip_parens(ln))
				if ds:
					ds, text, src, self.termin_line = ds[:1], ln, [ln], i
					break
			else:
				return

		if re.search(r'\bab\s+sofort\b', text, re.IGNORECASE):
			# „ab sofort bis zum 20.11.2026“: Zeitraum ab Ausstellungsdatum
			self.r.date_from = self.issue
			self.r.date_to = max(d.date_to for d in ds)
			self.r.warnings.append('Zeitraum „ab sofort“: Beginn = Ausstellungsdatum, bitte prüfen.')
		else:
			lo, hi = min(d.date_from for d in ds), max(d.date_to for d in ds)
			if len(ds) > 1 and (hi - lo).days > MAX_RANGE_DAYS:
				self.r.additional_dates = sorted({d.date_from for d in ds[1:]})
				if self.r.kind == 'LIGA':
					# Liga-Saison = ein Turnier: erster bis letzter Wettkampftag
					self.r.date_from, self.r.date_to = lo, hi
				else:
					self.r.date_from, self.r.date_to = ds[0].date_from, ds[0].date_to
					self.r.warnings.append(
						'Mehrere getrennte Wettkampftage gefunden. Vorbelegt ist der erste, bitte prüfen.'
					)
			else:
				self.r.date_from, self.r.date_to = lo, hi
		self.r.sources['date'] = ' | '.join(src)

	# ----------------------------------------------------------------- Meldeschluss
	def deadline(self):
		for ln in self.lines:
			m = DEADLINE_RE.match(ln)
			if not m:
				continue
			rest = _strip_parens(m['rest'])
			ds = self.dates(rest)
			if ds:
				self._set_deadline(ds[0], rest, ln)
				return
		# Fallback: „… melden … bis spätestens [Dienstag, den] 01.06.2026“
		for i, ln in enumerate(self.lines):
			ctx = (self.lines[i - 1] + ' ' if i else '') + ln
			if not MELD_RE.search(ctx):
				continue
			for d in self.dates(ln):
				if DEADLINE_SENTENCE_RE.search(ln[: d.start]):
					self._set_deadline(d, ln, ln)
					return

	def _set_deadline(self, d: DateHit, text: str, source: str):
		self.r.registration_deadline = d.date_from
		self.r.registration_deadline_time = find_time(text[d.end :])
		self.r.sources['registration_deadline'] = source

	# ----------------------------------------------------------------- Ort
	def location(self):
		# 1. Schlüsselwort „Ort:“ usw., ggf. über mehrere Zeilen bis zur PLZ
		for i, ln in enumerate(self.lines):
			m = LOCATION_RE.match(ln)
			if not m or not m['rest'].strip():
				continue
			parts, j = [m['rest']], i + 1
			while j < len(self.lines) and len(parts) < 4 and not PLZ_RE.search(' '.join(parts)):
				nxt = self.lines[j]
				if SECTION_RE.match(nxt) or TERMIN_RE.match(nxt) or DEADLINE_RE.match(nxt):
					break
				if parts[-1].rstrip().endswith((',', '-')) or STREET_RE.search(nxt) or PLZ_RE.search(nxt):
					parts.append(nxt)
					j += 1
				else:
					break
			self._set_location(_join(parts), ' | '.join(self.lines[i:j]))
			return

		# 2. „Die Wettkämpfe finden auf dem … 75328 Schömberg-Langenbrand, statt.“
		for i, ln in enumerate(self.lines):
			window = _join([ln, self.lines[i + 1]]) if i + 1 < len(self.lines) else ln
			if ln.endswith('-'):
				window = ln + (self.lines[i + 1] if i + 1 < len(self.lines) else '')
			m = re.search(r'\bfinde[nt]\b(?P<x>.*?)\bstatt\b', window, re.IGNORECASE)
			if m and PLZ_RE.search(m['x']):
				self._set_location(m['x'], window)
				return

		# 3. In der Terminzeile („… im WeilerSportZentrum …“) oder PLZ-Zeile direkt darunter
		if self.termin_line is None:
			return
		ln = self.lines[self.termin_line]
		ds = self.dates(ln)
		after = ln[ds[-1].end :] if ds else ''
		m = re.search(r'\b(?:im|in\s+der|in\s+den|in)\s+(?P<x>.+)$', after, re.IGNORECASE)
		if m and PLZ_RE.search(m['x']):
			self._set_location(m['x'], ln)
			return
		for j in range(self.termin_line + 1, min(self.termin_line + 3, len(self.lines))):
			nxt = self.lines[j]
			if TERMIN_RE.match(nxt) or DEADLINE_RE.match(nxt) or MELD_RE.search(nxt):
				break
			if PLZ_RE.search(nxt):
				self._set_location(nxt, nxt)
				return
		if m:
			self._set_location(m['x'], ln)

	def _set_location(self, text: str, source: str):
		loc = _clean_location(text)
		if loc:
			self.r.location, self.r.sources['location'] = loc, source

	# ----------------------------------------------------------------- Plausibilität
	def plausibility(self):
		r = self.r
		if r.registration_deadline and r.date_to and r.registration_deadline > r.date_to:
			r.warnings.append('Meldeschluss liegt nach dem Termin und wurde verworfen.')
			r.registration_deadline = r.registration_deadline_time = None
			r.sources.pop('registration_deadline', None)
		if r.date_from and self.issue and r.date_from < self.issue:
			r.warnings.append('Termin liegt vor dem Ausstellungsdatum, bitte prüfen.')


def extract_from_text(text: str, filename: str | None = None) -> ExtractionResult:
	return _Extractor(text, filename).run()


def pdf_to_text(source: str | Path | BinaryIO) -> str:
	import pdfplumber

	with pdfplumber.open(source) as pdf:
		return '\n'.join(page.extract_text() or '' for page in pdf.pages)


def extract_from_pdf(source: str | Path | BinaryIO, filename: str | None = None) -> ExtractionResult:
	if filename is None and isinstance(source, (str, Path)):
		filename = Path(source).name
	return extract_from_text(pdf_to_text(source), filename)
