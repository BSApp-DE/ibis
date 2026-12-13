import { apiClient } from './client';
import type { ClassGroup, CompetitionType, TournamentKind } from './tournaments';

export type Gender = 'M' | 'W';
export type PromotionTarget = '' | 'HERREN_DAMEN' | 'MASTER';
export type RegistrationStatus = 'AKTIV' | 'STORNIERT' | 'ABGELEHNT';
export type DocumentStatus = '' | 'OFFEN' | 'AKZEPTIERT' | 'ABGELEHNT';
export type OpenItem = 'DOKUMENT_FEHLT' | 'DOKUMENT_OFFEN' | 'DOKUMENT_ABGELEHNT' | 'ZAHLUNG_OFFEN';

/** Stand der Eingangsvoraussetzungen (01, 3.3.2), gleich für Melder und Sportleiter. */
export interface RequirementFields {
	/** Anmeldenummer, z. B. A-0042 */
	reference: string;
	/** finale Bestätigung; null = vorläufig */
	confirmed_at: string | null;
	rejection_reason: string;
	open_items: OpenItem[];
	requires_document: boolean;
	requires_fee: boolean;
	/** Überweisung ist für diese Anmeldung Voraussetzung (Gebühr > 0) */
	requires_payment: boolean;
	fee_on_site: boolean;
	/** Dezimalzahl als String */
	fee_amount: string | null;
	affiliation_name: string;
	/** Verwendungszweck für die Überweisung */
	payment_purpose: string;
	payment_confirmed_at: string | null;
	has_document: boolean;
	document_filename: string;
	document_content_type: string;
	document_status: DocumentStatus;
	document_reject_reason: string;
}

export interface PublicTournament {
	id: number;
	verein_name: string;
	title: string;
	kind: TournamentKind;
	competition_type: CompetitionType;
	date_from: string;
	date_to: string;
	sport_year: number;
	registration_deadline: string;
	location: string;
	has_announcement: boolean;
	registration_open: boolean;
	/** Ergebnisse freigegeben */
	has_results: boolean;
	forwarding_enabled: boolean;
	forwarding_target: string;
	allow_multiple_starts: boolean;
	requires_document: boolean;
	document_hint: string;
	fee_enabled: boolean;
	fee_on_site: boolean;
	affiliations: { id: number; name: string }[];
	fees: { class_group: ClassGroup; affiliation_id: number | null; amount: string }[];
}

export interface RegistrantToken {
	access: string;
	expires_at: number;
	email: string;
}

/** Eintrag in „Meine Schützen“ (`id` = Eintrag, `archer_id` = Schütze). */
export interface MyArcher {
	id: number;
	archer_id: number;
	federation_id: number;
	federation_code: string;
	member_no: string;
	last_name: string;
	first_name: string;
	birth_year: number;
	gender: Gender;
	club_name: string;
	promotion_target: PromotionTarget;
}

export type ArcherInput = Omit<MyArcher, 'id' | 'archer_id' | 'federation_code'>;

export interface ClassPreview {
	discipline_id: number;
	age_class: string | null;
	competition_class_id: number | null;
	competition_class_number: number | null;
	competition_class_name: string | null;
	is_promoted: boolean;
	promotion_obsolete: boolean;
	already_registered: boolean;
	class_group: ClassGroup | null;
	/** Wählbare Klassen; leer bei vorhandener Klasse = im Turnier nicht ausgeschrieben */
	options: ClassOption[];
}

export interface ClassOption {
	/** null = ermittelte WSV-Klasse */
	custom_class_id: number | null;
	label: string;
	setup_label: string;
	forwarding_allowed: boolean;
}

export interface MyRegistration extends RequirementFields {
	id: number;
	tournament_id: number;
	tournament_title: string;
	tournament_date_from: string;
	tournament_location: string;
	registration_deadline: string;
	last_name: string;
	first_name: string;
	birth_year: number;
	gender: Gender;
	club_name: string;
	discipline_name: string;
	competition_class_number: number;
	competition_class_name: string;
	custom_class_name: string | null;
	is_promoted: boolean;
	forwarding_requested: boolean;
	status: RegistrationStatus;
	created_at: string;
	cancelled_at: string | null;
	can_cancel: boolean;
	/** Ergebnisse freigegeben */
	has_results: boolean;
	can_upload: boolean;
}

export interface Participant extends RequirementFields {
	id: number;
	last_name: string;
	first_name: string;
	birth_year: number;
	gender: Gender;
	club_name: string;
	federation_code: string;
	member_no: string;
	discipline_name: string;
	competition_class_number: number;
	competition_class_name: string;
	custom_class_name: string | null;
	is_promoted: boolean;
	forwarding_requested: boolean;
	status: RegistrationStatus;
	registrant_email: string | null;
	created_at: string;
	/** Angaben des Melders weichen von den Stammdaten des Schützen ab */
	data_mismatch: boolean;
	/** gleicher Name + Jahrgang mit anderer Mitgliedsnummer */
	possible_duplicate: boolean;
	age_class_name: string;
	/** Entfernung/Auflage (Halle, Freien) bzw. Pflock (Feld, 3D) laut WSV-Tabelle; leer = keine Angabe */
	distance_label: string;
	face: string;
	peg: string;
	/** Klasse wird bei dieser Klasse gewertet („bXXX“) und schießt wie diese */
	merged_into: number | null;
	/** gleiche Entfernung + Auflage/Pflock */
	group: string;
	/** ungeprüftes Dokument oder offene Zahlung */
	needs_review: boolean;
	can_reject_document: boolean;
}

/** Nachmeldung durch den Sportleiter; `email` leer = keine Mails */
export interface EntryInput {
	archer: ArcherInput;
	email: string;
	discipline_id: number;
	custom_class_id: number | null;
	affiliation_id: number | null;
	forwarding_requested: boolean;
	publication_consent: boolean;
}

/** Öffentlich (ohne Login). */
export const publicTournamentsApi = {
	/** Öffentliche Turniere; ohne Zeitraum die anstehenden, mit Zeitraum (Kalender) alle, die ihn berühren. */
	list: (range?: { from: string; to: string }) =>
		apiClient.get<PublicTournament[]>(
			`/public/tournaments${range ? `?date_from=${range.from}&date_to=${range.to}` : ''}`
		),
	get: (id: number) => apiClient.get<PublicTournament>(`/public/tournaments/${id}`),
	announcement: (id: number) => apiClient.getBlob(`/public/tournaments/${id}/announcement`)
};

/** Melder (Token aus `registrant`-Store; gilt nicht für die Verwaltung). */
export const registrantApi = {
	/** `next` = Zielseite nach dem Einlösen des Links (z. B. `/turniere/12/anmelden`). */
	requestLink: (email: string, next?: string) =>
		apiClient.post<{ detail: string }>('/registrant/login', { email, next }),
	verify: (token: string) => apiClient.post<RegistrantToken>('/registrant/verify', { token }),
	me: (token: string) => apiClient.get<{ id: number; email: string }>('/registrant/me', token),

	archers: (token: string) => apiClient.get<MyArcher[]>('/registrant/archers', token),
	addArcher: (data: ArcherInput, token: string) =>
		apiClient.post<MyArcher>('/registrant/archers', data, token),
	updateArcher: (id: number, data: Partial<ArcherInput>, token: string) =>
		apiClient.patch<MyArcher>(`/registrant/archers/${id}`, data, token),
	removeArcher: (id: number, token: string) =>
		apiClient.delete<void>(`/registrant/archers/${id}`, token),

	classPreview: (tournamentId: number, archerId: number, token: string) =>
		apiClient.get<ClassPreview[]>(
			`/registrant/tournaments/${tournamentId}/class-preview?archer_id=${archerId}`,
			token
		),
	register: (
		tournamentId: number,
		data: {
			archer_id: number;
			discipline_id: number;
			forwarding_requested: boolean;
			publication_consent: boolean;
			affiliation_id: number | null;
			custom_class_id: number | null;
		},
		token: string
	) =>
		apiClient.post<MyRegistration>(
			`/registrant/tournaments/${tournamentId}/registrations`,
			data,
			token
		),
	registrations: (token: string) =>
		apiClient.get<MyRegistration[]>('/registrant/registrations', token),
	cancel: (id: number, token: string) =>
		apiClient.post<MyRegistration>(`/registrant/registrations/${id}/cancel`, {}, token),
	/** Schießzettel hochladen/austauschen (Foto oder PDF, bis 10 MB) */
	uploadDocument: (id: number, file: File, token: string) => {
		const fd = new FormData();
		fd.append('file', file);
		return apiClient.uploadFile<MyRegistration>(
			`/registrant/registrations/${id}/document`,
			fd,
			token,
			'POST'
		);
	},
	document: (id: number, token: string) =>
		apiClient.getBlob(`/registrant/registrations/${id}/document`, token)
};

/** Teilnehmerliste für den Sportleiter (Verwaltungs-Token). */
export const participantsApi = {
	list: (tournamentId: number, token: string) =>
		apiClient.get<Participant[]>(`/tournaments/${tournamentId}/registrations`, token),
	/** Teilnehmerliste als Excel-Datei (aktive Starts, Reihenfolge wie die Liste) */
	exportXlsx: (tournamentId: number, token: string) =>
		apiClient.getBlob(`/tournaments/${tournamentId}/export/participants`, token),
	/** Nachmeldung: Klasse je Disziplin, speichert nichts */
	entryPreview: (tournamentId: number, archer: ArcherInput, token: string) =>
		apiClient.post<ClassPreview[]>(
			`/tournaments/${tournamentId}/registrations/class-preview`,
			archer,
			token
		),
	enter: (tournamentId: number, data: EntryInput, token: string) =>
		apiClient.post<Participant>(`/tournaments/${tournamentId}/registrations`, data, token),
	cancel: (tournamentId: number, id: number, token: string) =>
		apiClient.post<Participant>(
			`/tournaments/${tournamentId}/registrations/${id}/cancel`,
			{},
			token
		),
	document: (tournamentId: number, id: number, token: string) =>
		apiClient.getBlob(`/tournaments/${tournamentId}/registrations/${id}/document`, token),
	acceptDocument: (tournamentId: number, id: number, token: string) =>
		apiClient.post<Participant>(
			`/tournaments/${tournamentId}/registrations/${id}/document/accept`,
			{},
			token
		),
	rejectDocument: (tournamentId: number, id: number, reason: string, token: string) =>
		apiClient.post<Participant>(
			`/tournaments/${tournamentId}/registrations/${id}/document/reject`,
			{ reason },
			token
		),
	confirmPayment: (tournamentId: number, id: number, token: string) =>
		apiClient.post<Participant>(
			`/tournaments/${tournamentId}/registrations/${id}/payment/confirm`,
			{},
			token
		),
	revokePayment: (tournamentId: number, id: number, token: string) =>
		apiClient.post<Participant>(
			`/tournaments/${tournamentId}/registrations/${id}/payment/revoke`,
			{},
			token
		)
};
