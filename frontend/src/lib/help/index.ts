import { de } from './de';
import { en } from './en';
import type { HelpTexts } from './types';

export type { HelpContent, HelpSection } from './types';

/** Hilfetexte zur Sprache (Deutsch, sonst Englisch) */
export function helpFor(locale: string | null | undefined): HelpTexts {
	return locale?.startsWith('de') ? de : en;
}
