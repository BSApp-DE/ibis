import { SvelteSet } from 'svelte/reactivity';
import type {
	CompetitionType,
	CustomClass,
	Extraction,
	Fee,
	Tournament,
	TournamentData,
	TournamentKind,
	ValueType
} from '$lib/api/tournaments';

/** Reiter der Turniermaske = Wert von `?bereich=` */
export const TABS = ['uebersicht', 'grunddaten', 'klassen', 'anmeldung'] as const;
export type Tab = (typeof TABS)[number];

export interface FeeRow {
	name: string;
	youth: number | null;
	adult: number | null;
}

/** Fehlende oder widersprüchliche Angabe; `field` = id des Eingabefelds, `message` = Schlüssel unter `turniere.` */
export interface FormIssue {
	tab: Tab;
	field: string;
	message: string;
}

const isBlank = (v: unknown) => v === null || v === undefined || String(v).trim() === '';

/**
 * Zustand der Turniermaske über alle Reiter hinweg (01, 3.2). Gespeichert wird immer das ganze Formular;
 * `dirty` vergleicht mit dem zuletzt geladenen Stand.
 */
export class TournamentForm {
	/** Geladener Stand; null = neues Turnier */
	saved = $state.raw<Tournament | null>(null);

	// Grunddaten
	vereinId = $state<number | null>(null);
	title = $state('');
	kind = $state<TournamentKind>('TURNIER');
	competitionType = $state<CompetitionType | ''>('');
	dateFrom = $state('');
	dateTo = $state('');
	deadline = $state(''); // YYYY-MM-DD, Meldeschluss-Tag zählt ganz mit
	location = $state('');
	/** Sportjahr = Referenz für die Klassen. Vorbelegt aus dem Termin (Regel im Backend), um ±1 Jahr änderbar. */
	sportYear = $state<number | null>(null);
	sportYearAuto = $state<number | null>(null);
	sportYearManual = $state(false);

	// Klassen & Wertung
	excludedClassIds = $state<number[]>([]);
	customClasses = $state<CustomClass[]>([]);
	forwardingEnabled = $state(false);
	forwardingTarget = $state('');
	value1Label = $state('Ringe');
	value1Type = $state<ValueType>('POINTS');
	value2Enabled = $state(false);
	value2Label = $state('');
	value2Type = $state<ValueType>('TIME');

	// Anmeldung (Eingangsvoraussetzungen: 01, 3.3.2)
	isPublic = $state(true);
	allowMultipleStarts = $state(false);
	requiresDocument = $state(false);
	documentHint = $state('');
	feeEnabled = $state(false);
	feeOnSite = $state(false);
	useAffiliations = $state(false);
	feeRows = $state<FeeRow[]>([{ name: '', youth: null, adult: null }]);

	// Ausschreibung: Vorschläge und die daraus vorbelegten Felder
	extraction = $state<Extraction | null>(null);
	readonly prefilled = new SvelteSet<string>();

	/** Fehler erst nach einem Speicherversuch anzeigen, nicht schon beim leeren Formular */
	showErrors = $state(false);

	private baseline = $state('');

	constructor(source: Tournament | { vereinId: number | null }) {
		if ('vereinId' in source) this.vereinId = source.vereinId;
		else this.load(source);
		this.baseline = this.snapshot();
	}

	get isNew() {
		return this.saved === null;
	}

	get dirty() {
		return this.snapshot() !== this.baseline;
	}

	load(t: Tournament) {
		this.saved = t;
		this.vereinId = t.verein_id;
		this.title = t.title;
		this.kind = t.kind;
		this.competitionType = t.competition_type;
		this.dateFrom = t.date_from;
		this.dateTo = t.date_to !== t.date_from ? t.date_to : '';
		this.deadline = t.registration_deadline;
		this.location = t.location;
		// gespeicherten Wert behalten, bis der berechnete Wert feststeht
		this.sportYear = t.sport_year;
		this.sportYearManual = this.sportYearAuto !== t.sport_year;
		this.excludedClassIds = t.excluded_class_ids;
		this.customClasses = t.custom_classes;
		this.forwardingEnabled = t.forwarding_enabled;
		this.forwardingTarget = t.forwarding_target;
		this.value1Label = t.value1_label;
		this.value1Type = t.value1_type;
		this.value2Enabled = t.value2_enabled;
		this.value2Label = t.value2_label;
		this.value2Type = t.value2_type || 'TIME';
		this.isPublic = t.is_public;
		this.allowMultipleStarts = t.allow_multiple_starts;
		this.requiresDocument = t.requires_document;
		this.documentHint = t.document_hint;
		this.feeEnabled = t.fee_enabled;
		this.feeOnSite = t.fee_on_site;
		this.loadFees(t);
		this.extraction = t.extraction;
		this.prefilled.clear();
		this.showErrors = false;
		this.baseline = this.snapshot();
	}

	/** Änderungen verwerfen */
	reset() {
		if (this.saved) this.load(this.saved);
	}

	/** Sofort gespeicherte Teile übernehmen (Status, Ausschreibung), ohne offene Änderungen zu verlieren */
	patchSaved(values: Partial<Tournament>) {
		if (this.saved) this.saved = { ...this.saved, ...values };
	}

	setSportYearAuto(year: number | null) {
		this.sportYearAuto = year;
		if (year === null) return;
		// Außerhalb ±1 Jahr lehnt das Backend ab (z. B. Termin um Jahre verschoben)
		const tooFar = this.sportYear !== null && Math.abs(this.sportYear - year) > 1;
		if (!this.sportYearManual || tooFar) this.sportYear = year;
		this.sportYearManual = this.sportYear !== year;
	}

	// ── Gebühren ─────────────────────────────────────────────────────────────

	private loadFees(t: Tournament) {
		this.useAffiliations = t.affiliations.length > 0;
		const amount = (group: string, name: string) => {
			const f = t.fees.find((x) => x.class_group === group && (x.affiliation ?? '') === name);
			return f ? Number(f.amount) : null;
		};
		this.feeRows = (this.useAffiliations ? t.affiliations : ['']).map((name) => ({
			name,
			youth: amount('JUGEND', name),
			adult: amount('ERWACHSENE', name)
		}));
	}

	toggleAffiliations(on: boolean, member: string, external: string) {
		this.useAffiliations = on;
		const first = this.feeRows[0] ?? { name: '', youth: null, adult: null };
		if (!on) this.feeRows = [{ ...first, name: '' }];
		else if (this.feeRows.length === 1 && !first.name)
			this.feeRows = [
				{ ...first, name: member },
				{ name: external, youth: null, adult: null }
			];
	}

	private feePayload(): { affiliations: string[]; fees: Fee[] } {
		// Ohne Gebühr unvollständige Zeilen weglassen: Sie sind ausgeblendet und dürfen das Speichern nicht verhindern
		const rows = this.feeRows.filter(
			(r) => this.feeEnabled || !this.useAffiliations || r.name.trim()
		);
		const fees: Fee[] = [];
		for (const row of rows) {
			const affiliation = this.useAffiliations ? row.name.trim() : null;
			for (const [group, value] of [
				['JUGEND', row.youth],
				['ERWACHSENE', row.adult]
			] as const) {
				if (!isBlank(value))
					fees.push({ class_group: group, affiliation, amount: Number(value).toFixed(2) });
			}
		}
		return { affiliations: this.useAffiliations ? rows.map((r) => r.name.trim()) : [], fees };
	}

	/** Zum Veröffentlichen muss jeder Betrag ausgefüllt sein (Prüfung auch im Backend) */
	get feesComplete() {
		return !this.feeEnabled || this.feeRows.every((r) => !isBlank(r.youth) && !isBlank(r.adult));
	}

	// ── Vorbelegung ──────────────────────────────────────────────────────────

	/** Übernimmt erkannte Werte (nur Felder mit Vorschlag). Bei bestehenden Turnieren nur Grunddaten, damit sich
	 * auf anderen Reitern nichts unbemerkt ändert. */
	applySuggestions(ex: Extraction) {
		const filled: string[] = [];
		if (ex.title) {
			this.title = ex.title.slice(0, 200);
			filled.push('title');
		}
		this.kind = ex.kind;
		if (ex.sources.kind) filled.push('kind');
		if (ex.competition_type) {
			this.competitionType = ex.competition_type;
			filled.push('competition_type');
		}
		if (ex.date_from) {
			this.dateFrom = ex.date_from;
			this.dateTo = ex.date_to && ex.date_to !== ex.date_from ? ex.date_to : '';
			filled.push('date');
		}
		if (ex.registration_deadline) {
			this.deadline = ex.registration_deadline;
			filled.push('registration_deadline');
		}
		if (ex.location) {
			this.location = ex.location;
			filled.push('location');
		}
		if (this.isNew) this.applyKindDefaults();
		this.prefilled.clear();
		filled.forEach((f) => this.prefilled.add(f));
	}

	/** Vereinsmeisterschaft: Weitermeldung an; neue sind meist intern, daher nicht öffentlich vorbelegt */
	applyKindDefaults() {
		if (this.kind !== 'VEREINSMEISTERSCHAFT') return;
		this.forwardingEnabled = true;
		if (this.isNew) this.isPublic = false;
	}

	// ── Prüfung ──────────────────────────────────────────────────────────────

	issues = $derived.by((): FormIssue[] => {
		const out: FormIssue[] = [];
		const add = (tab: Tab, field: string, message = 'error_required') =>
			out.push({ tab, field, message });

		if (isBlank(this.title)) add('grunddaten', 'title');
		if (!this.competitionType) add('grunddaten', 'competition_type');
		if (!this.dateFrom) add('grunddaten', 'date_from');
		if (this.dateFrom && this.dateTo && this.dateTo < this.dateFrom)
			add('grunddaten', 'date_to', 'error_date_order');
		const end = this.dateTo || this.dateFrom;
		if (!this.deadline) add('grunddaten', 'deadline');
		else if (end && this.deadline > end) add('grunddaten', 'deadline', 'error_deadline');
		if (isBlank(this.location)) add('grunddaten', 'location');

		if (this.kind !== 'LIGA') {
			if (isBlank(this.value1Label)) add('klassen', 'value1_label');
			if (this.value2Enabled && isBlank(this.value2Label)) add('klassen', 'value2_label');
		}

		if (this.feeEnabled) {
			const names = this.feeRows.map((r) => r.name.trim().toLowerCase());
			this.feeRows.forEach((r, i) => {
				if (this.useAffiliations && !names[i]) add('anmeldung', `fee_name_${i}`);
				else if (this.useAffiliations && names.indexOf(names[i]) !== i)
					add('anmeldung', `fee_name_${i}`, 'error_duplicate');
				for (const [field, v] of [
					[`fee_youth_${i}`, r.youth],
					[`fee_adult_${i}`, r.adult]
				] as const)
					if (!isBlank(v) && !(Number(v) >= 0 && Number(v) <= 9999))
						add('anmeldung', field, 'error_amount');
				// Ein veröffentlichtes Turnier lässt sich nur mit vollständiger Tabelle speichern
				if (this.saved?.status === 'VEROEFFENTLICHT') {
					if (isBlank(r.youth)) add('anmeldung', `fee_youth_${i}`, 'error_fee');
					if (isBlank(r.adult)) add('anmeldung', `fee_adult_${i}`, 'error_fee');
				}
			});
		}
		return out;
	});

	/** Meldung zu einem Feld (Schlüssel unter `turniere.`), solange Fehler angezeigt werden */
	error(field: string): string | undefined {
		return this.showErrors ? this.issues.find((i) => i.field === field)?.message : undefined;
	}

	// ── Speichern ────────────────────────────────────────────────────────────

	payload(): TournamentData {
		const liga = this.kind === 'LIGA'; // Ergebniswerte sind bei Ligen ausgeblendet
		const value2 = this.value2Enabled && !(liga && isBlank(this.value2Label));
		return {
			title: this.title.trim(),
			kind: this.kind,
			competition_type: this.competitionType as CompetitionType,
			date_from: this.dateFrom,
			date_to: this.dateTo || null,
			// null = Backend berechnet; so zählt auch bei schnellem Speichern der neue Termin
			sport_year: this.sportYearManual ? this.sportYear : null,
			registration_deadline: this.deadline,
			location: this.location.trim(),
			forwarding_enabled: this.forwardingEnabled,
			forwarding_target: this.forwardingEnabled ? this.forwardingTarget.trim() : '',
			allow_multiple_starts: this.allowMultipleStarts,
			is_public: this.isPublic,
			requires_document: this.requiresDocument,
			document_hint: this.requiresDocument ? this.documentHint.trim() : '',
			fee_enabled: this.feeEnabled,
			fee_on_site: this.feeEnabled && this.feeOnSite,
			...this.feePayload(),
			excluded_class_ids: [...this.excludedClassIds].sort((a, b) => a - b),
			custom_classes: this.customClasses.map((c) => ({
				id: c.id,
				name: c.name,
				base_class_ids: [...c.base_class_ids].sort((a, b) => a - b),
				distance_label: c.distance_label,
				face: c.face,
				peg: c.peg,
				forwarding_allowed: c.forwarding_allowed
			})),
			value1_label: this.value1Label.trim() || (liga ? 'Ringe' : ''),
			value1_type: this.value1Type,
			value2_enabled: value2,
			value2_label: value2 ? this.value2Label.trim() : '',
			value2_type: value2 ? this.value2Type : null
		};
	}

	private snapshot(): string {
		return JSON.stringify({
			...this.payload(),
			sport_year: this.sportYear,
			verein_id: this.vereinId
		});
	}
}
