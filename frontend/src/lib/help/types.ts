/** Inhalt der Hilfeseiten. Fließtext je Sprache in `de.ts`/`en.ts`; `**fett**` hebt Beschriftungen der Oberfläche hervor. */
export interface HelpSection {
	/** Sprungmarke, in allen Sprachen gleich */
	id: string;
	icon: string;
	title: string;
	intro?: string;
	/** nummerierte Schritte */
	steps?: string[];
	/** Aufzählung */
	points?: string[];
	/** hervorgehobener Hinweis */
	note?: string;
	links?: { label: string; href: string }[];
	/** Fragen und Antworten zum Aufklappen */
	faq?: { q: string; a: string }[];
	/** nur zeigen, wenn zutreffend: Registrierung möglich bzw. Benutzerverwaltung erlaubt */
	only?: 'registration' | 'admin';
}

export interface HelpContent {
	title: string;
	intro: string;
	sections: HelpSection[];
}

export interface HelpTexts {
	public: HelpContent;
	management: HelpContent;
}
