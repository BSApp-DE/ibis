import { apiClient } from './client';
import type { CompetitionType, TournamentKind } from './tournaments';

export type Gender = 'M' | 'W';
export type PromotionTarget = '' | 'HERREN_DAMEN' | 'MASTER';
export type RegistrationStatus = 'AKTIV' | 'STORNIERT';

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
	forwarding_enabled: boolean;
	forwarding_target: string;
	allow_multiple_starts: boolean;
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
}

export interface MyRegistration {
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
	is_promoted: boolean;
	forwarding_requested: boolean;
	status: RegistrationStatus;
	created_at: string;
	cancelled_at: string | null;
	can_cancel: boolean;
}

export interface Participant {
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
}

/** Öffentlich (ohne Login). */
export const publicTournamentsApi = {
	list: () => apiClient.get<PublicTournament[]>('/public/tournaments'),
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
		apiClient.post<MyRegistration>(`/registrant/registrations/${id}/cancel`, {}, token)
};

/** Teilnehmerliste für den Sportleiter (Verwaltungs-Token). */
export const participantsApi = {
	list: (tournamentId: number, token: string) =>
		apiClient.get<Participant[]>(`/tournaments/${tournamentId}/registrations`, token)
};
