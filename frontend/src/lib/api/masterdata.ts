import { apiClient } from './client';

export interface SportYear {
	sport_year: number;
	starts_on: string;
	ends_on: string;
}

export interface CompetitionClass {
	id: number;
	number: number;
	name: string;
	discipline_code: string;
	discipline_name: string;
	age_class_code: string;
	age_class_name: string;
	/** 'M', 'W' oder '' = gemeinsame Wertung m/w */
	gender: 'M' | 'W' | '';
	birth_year_from: number | null;
	birth_year_to: number | null;
	birth_years_label: string;
	/** Nur mit Wettkampf abgefragt: „18 m · 40 cm“, „wie 12“ bei zusammengelegten Klassen */
	setup_label: string;
}

export interface Federation {
	id: number;
	code: string;
	name: string;
	member_no_pattern: string;
	member_no_hint: string;
	is_default: boolean;
}

export interface Discipline {
	id: number;
	code: string;
	name: string;
}

/** Zelle der Klassentabelle (Klasse × Wettkampf) wie im PDF „WSV-Jahrgangsstufen“. */
export interface ClassTableCell {
	championship: string;
	arrows: string;
	distance_label: string;
	face: string;
	face_option: string;
	peg: string;
	team: string;
	/** „10/11“ = gewertet bei Klasse 10 (m) bzw. 11 (w); leer = eigene Angaben */
	merged_into: string;
}

export interface ClassTable {
	sport_year: number;
	starts_on: string;
	disciplines: {
		code: string;
		name: string;
		/** Regelwerksverweis je Wettkampf, z. B. „6.10.“ */
		rules: Record<string, string>;
		rows: {
			numbers: number[];
			label: string;
			birth_years_label: string;
			cells: Record<string, ClassTableCell>;
		}[];
	}[];
}

/** Stammdaten sind öffentlich (keine personenbezogenen Daten). */
export const masterdataApi = {
	/** Sportjahr zu einem Datum (Standard: heute). Die Regel liegt nur im Backend. */
	sportYear: (date?: string) =>
		apiClient.get<SportYear>(`/masterdata/sport-year${date ? `?date=${date}` : ''}`),

	federations: () => apiClient.get<Federation[]>('/masterdata/federations'),

	disciplines: () => apiClient.get<Discipline[]>('/masterdata/disciplines'),

	/** Klassentabelle (ersetzt das PDF „WSV-Jahrgangsstufen“) mit den Jahrgängen des Sportjahrs. */
	classTable: (sportYear: number) =>
		apiClient.get<ClassTable>(`/masterdata/class-table?sport_year=${sportYear}`),

	/** Wettkampfklassen mit den Jahrgängen des Sportjahrs. */
	classes: (sportYear?: number, competitionType?: string) => {
		const q = new URLSearchParams();
		if (sportYear) q.set('sport_year', String(sportYear));
		if (competitionType) q.set('competition_type', competitionType);
		const qs = q.toString();
		return apiClient.get<CompetitionClass[]>(`/masterdata/classes${qs ? `?${qs}` : ''}`);
	}
};
