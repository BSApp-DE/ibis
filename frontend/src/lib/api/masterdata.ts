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
}

/** Stammdaten sind öffentlich (keine personenbezogenen Daten). */
export const masterdataApi = {
	/** Sportjahr zu einem Datum (Standard: heute). Die Regel liegt nur im Backend. */
	sportYear: (date?: string) =>
		apiClient.get<SportYear>(`/masterdata/sport-year${date ? `?date=${date}` : ''}`),

	/** Wettkampfklassen mit den Jahrgängen des Sportjahrs. */
	classes: (sportYear?: number) =>
		apiClient.get<CompetitionClass[]>(
			`/masterdata/classes${sportYear ? `?sport_year=${sportYear}` : ''}`
		)
};
