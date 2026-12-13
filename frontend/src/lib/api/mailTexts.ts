import { apiClient } from './client';

/** Anpassbare Melder-Mails: Betreff, Einleitung, Schlusstext (Rest fügt das System ein). */
export type MailKind =
	| 'EINGANG_BESTAETIGT'
	| 'EINGANG_VORLAEUFIG'
	| 'BESTAETIGT'
	| 'DOKUMENT_ABGELEHNT'
	| 'ABGELEHNT'
	| 'STORNIERT';

/** Woher der gültige Text kommt: eigener Turniertext, Vereinstext oder Standard */
export type MailTextSource = 'TURNIER' | 'VEREIN' | 'STANDARD';

export interface MailTextValues {
	subject: string;
	intro: string;
	outro: string;
}

export interface MailText extends MailTextValues {
	kind: MailKind;
	label: string;
	source: MailTextSource;
	/** gilt ohne eigenen Text (am Turnier: Vereinstext bzw. Standard; am Verein: Standard) */
	inherited: MailTextValues;
}

export interface MailTexts {
	placeholders: { key: string; description: string }[];
	texts: MailText[];
}

export type MailTextScope = 'vereine' | 'tournaments';

const base = (scope: MailTextScope, id: number) => `/${scope}/${id}/mail-texts`;

export const mailTextsApi = {
	list: (token: string, scope: MailTextScope, id: number) =>
		apiClient.get<MailTexts>(base(scope, id), token),
	save: (token: string, scope: MailTextScope, id: number, kind: MailKind, data: MailTextValues) =>
		apiClient.put<MailText>(`${base(scope, id)}/${kind}`, data, token),
	/** Eigenen Text löschen: Verein → Standard, Turnier → Vereinstext */
	reset: (token: string, scope: MailTextScope, id: number, kind: MailKind) =>
		apiClient.delete<MailText>(`${base(scope, id)}/${kind}`, token),
	preview: (
		token: string,
		scope: MailTextScope,
		id: number,
		kind: MailKind,
		data: MailTextValues
	) =>
		apiClient.post<{ subject: string; html: string }>(
			`${base(scope, id)}/${kind}/preview`,
			data,
			token
		)
};
