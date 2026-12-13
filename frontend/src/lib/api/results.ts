import { apiClient } from './client';
import type { CompetitionType, TournamentKind, TournamentStatus, ValueType } from './tournaments';

export type ResultStatus = 'OK' | 'NICHT_ANGETRETEN' | 'DISQUALIFIZIERT';

/** Öffentliche Zeile: keine Mitgliedsnummer, kein Jahrgang, keine E-Mail */
export interface RankingRow {
	rank: number | null;
	last_name: string;
	first_name: string;
	club_name: string;
	class_label: string;
	status: ResultStatus;
	/** Punkte oder Sekunden */
	value_1: number | null;
	value_2: number | null;
}

export interface RankingGroup {
	title: string;
	rows: RankingRow[];
}

export interface PublicResults {
	id: number;
	title: string;
	verein_name: string;
	competition_type: CompetitionType;
	date_from: string;
	date_to: string;
	location: string;
	value1_label: string;
	value1_type: ValueType;
	value2_enabled: boolean;
	value2_label: string;
	value2_type: ValueType | '';
	groups: RankingGroup[];
}

export interface ResultRow extends Omit<RankingRow, 'status'> {
	registration_id: number;
	reference: string;
	/** Wertung (Zielklasse bzw. eigene Klasse) */
	group_title: string;
	forwarding_requested: boolean;
	has_document: boolean;
	document_content_type: string;
	/** leer = noch offen */
	status: ResultStatus | '';
}

export interface Results extends PublicResults {
	tournament_status: TournamentStatus;
	editable: boolean;
	deadline_passed: boolean;
	registration_deadline: string;
	forwarding_enabled: boolean;
	forwarding_count: number;
	open_count: number;
	rows: ResultRow[];
}

export interface ResultInput {
	registration_id: number;
	/** leer = Ergebnis entfernen */
	status: ResultStatus | '';
	value_1: number | null;
	value_2: number | null;
}

export interface ResultListItem {
	id: number;
	title: string;
	verein_name: string;
	kind: TournamentKind;
	competition_type: CompetitionType;
	date_from: string;
	date_to: string;
	location: string;
}

/** Erfassung durch den Sportleiter */
export const resultsApi = {
	get: (token: string, id: number) => apiClient.get<Results>(`/tournaments/${id}/results`, token),
	/** Speichert nur die übergebenen Zeilen */
	save: (token: string, id: number, results: ResultInput[]) =>
		apiClient.put<Results>(`/tournaments/${id}/results`, { results }, token),
	release: (token: string, id: number) =>
		apiClient.post<Results>(`/tournaments/${id}/results/release`, {}, token),
	withdraw: (token: string, id: number) =>
		apiClient.post<Results>(`/tournaments/${id}/results/withdraw`, {}, token),
	export: (token: string, id: number, kind: 'results' | 'forwarding') =>
		apiClient.getBlob(`/tournaments/${id}/export/${kind}`, token)
};

/** Öffentlich (ohne Login), nur freigegebene Ergebnisse */
export const publicResultsApi = {
	list: () => apiClient.get<ResultListItem[]>('/public/results'),
	get: (id: number) => apiClient.get<PublicResults>(`/public/results/${id}`)
};
