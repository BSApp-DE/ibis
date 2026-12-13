import type { ValueType } from '$lib/api/tournaments';

const pad = (n: number) => String(n).padStart(2, '0');

/** Punkte als Zahl, Sekunden als mm:ss bzw. h:mm:ss */
export function formatValue(value: number | null, type: ValueType | ''): string {
	if (value === null) return '';
	if (type !== 'TIME') return String(value);
	const h = Math.floor(value / 3600);
	const m = Math.floor((value % 3600) / 60);
	return h ? `${h}:${pad(m)}:${pad(value % 60)}` : `${pad(m)}:${pad(value % 60)}`;
}

/** Eingabe → Zahl bzw. Sekunden; null = leer, undefined = ungültig */
export function parseValue(input: string, type: ValueType | ''): number | null | undefined {
	const text = input.trim();
	if (!text) return null;
	if (type !== 'TIME') return /^\d{1,6}$/.test(text) ? Number(text) : undefined;
	const match = /^(?:(\d{1,2}):)?(\d{1,2}):(\d{2})$/.exec(text);
	if (!match) return undefined;
	const [h, m, s] = [Number(match[1] ?? 0), Number(match[2]), Number(match[3])];
	return s > 59 || (match[1] !== undefined && m > 59) ? undefined : h * 3600 + m * 60 + s;
}
