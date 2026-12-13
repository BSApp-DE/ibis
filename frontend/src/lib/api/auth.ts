import { apiClient } from './client';

export interface TokenPair {
	access: string;
	refresh: string;
}

export interface MFARequired {
	mfa_token: string;
	method: 'email' | 'totp';
}

export interface TOTPSetup {
	secret: string;
	uri: string;
}

export interface User {
	id: number;
	username: string;
	email: string;
	is_staff: boolean;
	groups: string[];
	permissions: string[];
	mfa_method: 'email' | 'totp';
}

// Captcha ohne Dienstleister (Proof-of-Work, aus Bennu)
export interface CaptchaChallenge {
	enabled: boolean;
	salt?: string;
	difficulty?: number;
	issued_at?: number;
	expires_at?: number;
	signature?: string;
}

export interface RegisterCaptcha {
	salt: string;
	difficulty: number;
	issued_at: number;
	expires_at: number;
	signature: string;
	nonce: string;
}

export interface RegisterData {
	username: string;
	email: string;
	password: string;
	password_confirm: string;
	club_name: string;
	club_number: string;
	region_id: number;
	captcha?: RegisterCaptcha | null;
	website?: string;
}

export const authApi = {
	login: (username: string, password: string) =>
		apiClient.post<MFARequired>('/auth/login', { username, password }),

	verifyMfa: (mfa_token: string, pin: string) =>
		apiClient.post<TokenPair>('/auth/mfa/verify', { mfa_token, pin }),

	/** neuen Code per E-Mail zur laufenden Anmeldung */
	resendMfa: (mfa_token: string) =>
		apiClient.post<{ detail: string }>('/auth/mfa/resend', { mfa_token }),

	refresh: (refreshToken: string) =>
		apiClient.post<TokenPair>('/token/refresh', { refresh: refreshToken }),

	/** „Passwort vergessen“: gleiche Antwort, egal ob es das Konto gibt */
	requestPasswordReset: (identifier: string) =>
		apiClient.post<{ detail: string }>('/auth/password-reset/request', { identifier }),
	confirmPasswordReset: (data: {
		uid: string;
		token: string;
		password: string;
		password_confirm: string;
	}) => apiClient.post<{ detail: string }>('/auth/password-reset/confirm', data),

	/** Selbstregistrierung als Sportleiter inkl. Anlage des eigenen Vereins. */
	register: (data: RegisterData) => apiClient.post<User>('/auth/register', data),

	getCaptcha: () => apiClient.get<CaptchaChallenge>('/auth/captcha'),

	me: (token: string) => apiClient.get<User>('/auth/me', token),

	totpSetup: (token: string) => apiClient.post<TOTPSetup>('/auth/totp/setup', {}, token),

	totpConfirm: (pin: string, token: string) =>
		apiClient.post<{ detail: string; mfa_method: string }>('/auth/totp/confirm', { pin }, token),

	totpDisable: (token: string) =>
		apiClient.delete<{ detail: string; mfa_method: string }>('/auth/totp', token)
};
