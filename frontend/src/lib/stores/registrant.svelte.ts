import { browser } from '$app/environment';
import { registrantApi } from '$lib/api/registrations';

const KEY = 'registrant_token';

/** Melder-Sitzung (Login per E-Mail-Link, 02 Abschnitt 2a). Getrennt vom Verwaltungs-Login. */
class RegistrantStore {
	token = $state<string | null>(null);
	email = $state<string | null>(null);
	expiresAt = $state<number>(0);

	constructor() {
		if (browser) {
			try {
				const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null');
				if (saved && saved.expiresAt * 1000 > Date.now()) {
					this.token = saved.token;
					this.email = saved.email;
					this.expiresAt = saved.expiresAt;
				} else {
					localStorage.removeItem(KEY);
				}
			} catch {
				localStorage.removeItem(KEY);
			}
		}
	}

	get isLoggedIn() {
		return this.token !== null && this.expiresAt * 1000 > Date.now();
	}

	async verify(linkToken: string) {
		const res = await registrantApi.verify(linkToken);
		this.token = res.access;
		this.email = res.email;
		this.expiresAt = res.expires_at;
		localStorage.setItem(
			KEY,
			JSON.stringify({ token: res.access, email: res.email, expiresAt: res.expires_at })
		);
	}

	logout() {
		this.token = null;
		this.email = null;
		this.expiresAt = 0;
		if (browser) localStorage.removeItem(KEY);
	}
}

export const registrant = new RegistrantStore();
