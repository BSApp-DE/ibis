import { apiClient } from './client';

export interface Region {
	id: number;
	region_name: string;
	region_abbreviation: string;
	region_full_abbreviation: string;
	region_type: string;
	region_parent_id: number | null;
}

/** Öffentliche Regionsliste (ohne Login) — für die Selbstregistrierung. */
export interface PublicRegion {
	id: number;
	name: string;
	abbreviation: string;
	full_abbreviation: string;
	type: string;
	parent_id: number | null;
}

export interface Verein {
	id: number;
	name: string;
	identifier: string;
	region_id: number;
	region_name: string;
	region_full_abbreviation: string;
	website: string;
	description: string;
	email: string;
	founded: number | null;
	logo_url: string | null;
}

export interface CreateVereinData {
	name: string;
	identifier: string;
	region_id: number;
	website?: string;
	description?: string;
	email?: string;
	founded?: number | null;
}

export type UpdateVereinData = Partial<CreateVereinData>;

export interface EinladungResult {
	status: 'zugeordnet' | 'eingeladen';
	message: string;
}

export interface EinladungInfo {
	email: string;
	club_name: string;
	role: string;
}

export interface VereinBenutzer {
	id: number;
	username: string;
	email: string;
	groups: string[];
}

export interface VereinsEinladung {
	id: number;
	email: string;
	role: string;
	created_at: string;
}

export const publicApi = {
	listRegionen: () => apiClient.get<PublicRegion[]>('/public/regionen'),

	/** Nur Regionen ohne Unterregionen — Vereine hängen immer an der untersten Region. */
	getUntersteRegionen: () => apiClient.get<PublicRegion[]>('/public/regionen?leaf_only=true')
};

export const vereineApi = {
	listRegionen: (token: string, params: { leaf_only?: boolean } = {}) =>
		apiClient.get<Region[]>(`/regionen${params.leaf_only ? '?leaf_only=true' : ''}`, token),

	listVereine: (token: string) => apiClient.get<Verein[]>('/vereine', token),

	getVerein: (token: string, id: number) => apiClient.get<Verein>(`/vereine/${id}`, token),

	createVerein: (token: string, data: CreateVereinData) =>
		apiClient.post<Verein>('/vereine', data, token),

	updateVerein: (token: string, id: number, data: UpdateVereinData) =>
		apiClient.patch<Verein>(`/vereine/${id}`, data, token),

	deleteVerein: (token: string, id: number) => apiClient.delete<void>(`/vereine/${id}`, token),

	uploadLogo: (token: string, vereinId: number, file: File) => {
		const fd = new FormData();
		fd.append('logo', file);
		return apiClient.uploadFile<Verein>(`/vereine/${vereinId}/logo`, fd, token);
	},

	deleteLogo: (token: string, vereinId: number) =>
		apiClient.delete<void>(`/vereine/${vereinId}/logo`, token),

	listVereinBenutzer: (token: string, vereinId: number) =>
		apiClient.get<VereinBenutzer[]>(`/vereine/${vereinId}/benutzer`, token),

	removeVereinBenutzer: (token: string, vereinId: number, userId: number) =>
		apiClient.delete<void>(`/vereine/${vereinId}/benutzer/${userId}`, token),

	einladen: (token: string, vereinId: number, email: string, role = 'Sportleiter') =>
		apiClient.post<EinladungResult>(`/vereine/${vereinId}/einladen`, { email, role }, token),

	listVereinEinladungen: (token: string, vereinId: number) =>
		apiClient.get<VereinsEinladung[]>(`/vereine/${vereinId}/einladungen`, token),

	widerrufeEinladung: (token: string, vereinId: number, einladungId: number) =>
		apiClient.delete<void>(`/vereine/${vereinId}/einladungen/${einladungId}`, token),

	getEinladung: (token: string) => apiClient.get<EinladungInfo>(`/auth/einladung/${token}`),

	registerViaEinladung: (
		token: string,
		data: { username: string; password: string; password_confirm: string }
	) =>
		apiClient.post<{ id: number; username: string; email: string }>(
			`/auth/einladung/${token}/registrieren`,
			data
		)
};
