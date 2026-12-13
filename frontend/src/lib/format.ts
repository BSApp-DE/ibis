/** Datumsformatierung für Listen (ISO-Datum oder ISO-Zeitpunkt). */
export function fmtDate(iso: string, locale: string | null | undefined): string {
	return new Date(iso.length === 10 ? `${iso}T00:00` : iso).toLocaleDateString(locale ?? 'de', {
		day: '2-digit',
		month: '2-digit',
		year: 'numeric'
	});
}

export function fmtDateTime(iso: string, locale: string | null | undefined): string {
	return new Date(iso).toLocaleString(locale ?? 'de', {
		day: '2-digit',
		month: '2-digit',
		year: 'numeric',
		hour: '2-digit',
		minute: '2-digit'
	});
}

export function fmtRange(from: string, to: string, locale: string | null | undefined): string {
	return to && to !== from
		? `${fmtDate(from, locale)} – ${fmtDate(to, locale)}`
		: fmtDate(from, locale);
}
