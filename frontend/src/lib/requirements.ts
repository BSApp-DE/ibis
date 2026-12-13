import type { RequirementFields } from '$lib/api/registrations';

/** Anzeigestatus einer Anmeldung (Badge): bestätigt, vorläufig, abgelehnt, storniert. */
export function registrationState(r: RequirementFields & { status: string }): {
	key: string;
	color: string;
} {
	if (r.status === 'STORNIERT') return { key: 'cancelled', color: 'secondary' };
	if (r.status === 'ABGELEHNT') return { key: 'rejected', color: 'danger' };
	if (r.confirmed_at) return { key: 'confirmed', color: 'success' };
	return { key: 'provisional', color: 'warning' };
}

/** Betrag in Euro (Locale-Format). */
export function fmtEuro(amount: string | number | null, locale: string | null | undefined): string {
	if (amount === null || amount === '') return '';
	return Number(amount).toLocaleString(locale ?? 'de', { style: 'currency', currency: 'EUR' });
}
