import { apiClient } from './client';

export type TournamentKind = 'TURNIER' | 'LIGA' | 'VEREINSMEISTERSCHAFT';
export type CompetitionType = 'HALLE' | 'WA_FREIEN' | 'FELD' | '3D';
export type ValueType = 'POINTS' | 'TIME';
export type TournamentStatus =
	| 'ENTWURF'
	| 'VEROEFFENTLICHT'
	| 'ERGEBNISSE_FREIGEGEBEN'
	| 'ABGESAGT';

export const KINDS: TournamentKind[] = ['TURNIER', 'LIGA', 'VEREINSMEISTERSCHAFT'];
export const COMPETITION_TYPES: CompetitionType[] = ['HALLE', 'WA_FREIEN', 'FELD', '3D'];
export const VALUE_TYPES: ValueType[] = ['POINTS', 'TIME'];
/** Über die Maske wählbar; ERGEBNISSE_FREIGEGEBEN setzt später die Ergebniserfassung. */
export const EDITABLE_STATUS: TournamentStatus[] = ['ENTWURF', 'VEROEFFENTLICHT', 'ABGESAGT'];

export interface TournamentListItem {
	id: number;
	verein_id: number;
	verein_name: string;
	title: string;
	kind: TournamentKind;
	competition_type: CompetitionType;
	date_from: string;
	date_to: string;
	/** aus date_from berechnet; Referenz für die Klassenzuordnung */
	sport_year: number;
	/** ISO mit Zeitzone, Ortszeit */
	registration_deadline: string;
	location: string;
	has_announcement: boolean;
	/** öffentlich = Turnierliste und Kalender auf der Startseite; sonst nur über den Anmeldelink */
	is_public: boolean;
	status: TournamentStatus;
}

export interface Tournament extends TournamentListItem {
	announcement_filename: string;
	extraction: Extraction | null;
	forwarding_enabled: boolean;
	forwarding_target: string;
	allow_multiple_starts: boolean;
	is_public: boolean;
	requires_document: boolean;
	document_hint: string;
	fee_enabled: boolean;
	fee_on_site: boolean;
	affiliations: string[];
	fees: Fee[];
	excluded_class_ids: number[];
	custom_classes: CustomClass[];
	value1_label: string;
	value1_type: ValueType;
	value2_enabled: boolean;
	value2_label: string;
	value2_type: ValueType | '';
	created_at: string;
	updated_at: string;
}

export interface TournamentData {
	title: string;
	kind: TournamentKind;
	competition_type: CompetitionType;
	date_from: string;
	date_to: string | null;
	/** null = aus date_from berechnen */
	sport_year: number | null;
	/** `YYYY-MM-DD`, Meldeschluss-Tag zählt ganz mit */
	registration_deadline: string;
	location: string;
	forwarding_enabled: boolean;
	forwarding_target: string;
	allow_multiple_starts: boolean;
	is_public: boolean;
	requires_document: boolean;
	document_hint: string;
	fee_enabled: boolean;
	fee_on_site: boolean;
	/** Zugehörigkeiten für die Gebühr (z. B. Vereinsmitglied, Extern); leer = keine Unterscheidung */
	affiliations: string[];
	fees: Fee[];
	excluded_class_ids: number[];
	custom_classes: CustomClass[];
	value1_label: string;
	value1_type: ValueType;
	value2_enabled: boolean;
	value2_label: string;
	value2_type: ValueType | null;
}

export type ClassGroup = 'JUGEND' | 'ERWACHSENE';

/** Gebührentabelle: Klassengruppe × Zugehörigkeit → Betrag (01, 3.3.2). */
export interface Fee {
	class_group: ClassGroup;
	/** Name der Zugehörigkeit; null = ohne */
	affiliation: string | null;
	/** Dezimalzahl als String, z. B. "12.50" */
	amount: string;
}

export interface CreateTournamentData extends TournamentData {
	verein_id: number;
}

export type UpdateTournamentData = Partial<TournamentData> & { status?: TournamentStatus };

/** Eigene Klasse (Wahlklasse auf Basis von WSV-Klassen); `id` nur bei vorhandenen Klassen des Turniers. */
export interface CustomClass {
	id?: number;
	name: string;
	base_class_ids: number[];
	distance_label: string;
	face: string;
	peg: string;
	forwarding_allowed: boolean;
	/** nur in der Antwort */
	registration_count?: number;
}

/** Vorlage einer eigenen Klasse, je Verein gemerkt. */
export interface ClassTemplate extends Omit<CustomClass, 'id' | 'registration_count'> {
	id: number;
	updated_at: string;
}

/** Vorschlag aus der Ausschreibungs-PDF (02-technische-anforderungen, Abschnitt 3). */
export interface Extraction {
	title: string | null;
	kind: TournamentKind;
	competition_type: CompetitionType | null;
	date_from: string | null;
	date_to: string | null;
	registration_deadline: string | null;
	location: string | null;
	additional_dates: string[];
	/** Fundstelle (Textzeile) je Feld */
	sources: Record<string, string>;
	warnings: string[];
	has_text: boolean;
}

function pdfForm(file: File): FormData {
	const fd = new FormData();
	fd.append('pdf', file);
	return fd;
}

export const tournamentsApi = {
	list: (token: string) => apiClient.get<TournamentListItem[]>('/tournaments', token),

	get: (token: string, id: number) => apiClient.get<Tournament>(`/tournaments/${id}`, token),

	create: (token: string, data: CreateTournamentData) =>
		apiClient.post<Tournament>('/tournaments', data, token),

	update: (token: string, id: number, data: UpdateTournamentData) =>
		apiClient.patch<Tournament>(`/tournaments/${id}`, data, token),

	delete: (token: string, id: number) => apiClient.delete<void>(`/tournaments/${id}`, token),

	/** Liest die Ausschreibung aus, speichert nichts. */
	extract: (token: string, file: File) =>
		apiClient.uploadFile<Extraction>('/tournaments/extract', pdfForm(file), token, 'POST'),

	uploadAnnouncement: (token: string, id: number, file: File) =>
		apiClient.uploadFile<Tournament>(`/tournaments/${id}/announcement`, pdfForm(file), token),

	deleteAnnouncement: (token: string, id: number) =>
		apiClient.delete<void>(`/tournaments/${id}/announcement`, token),

	getAnnouncement: (token: string, id: number) =>
		apiClient.getBlob(`/tournaments/${id}/announcement`, token),

	classTemplates: (token: string, vereinId: number) =>
		apiClient.get<ClassTemplate[]>(`/tournaments/class-templates?verein_id=${vereinId}`, token),

	deleteClassTemplate: (token: string, id: number) =>
		apiClient.delete<void>(`/tournaments/class-templates/${id}`, token)
};
