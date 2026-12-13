<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { registrantApi } from '$lib/api/registrations';
	import { registrant } from '$lib/stores/registrant.svelte';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import AuthCard from '$lib/components/AuthCard.svelte';
	import FormField from '$lib/components/FormField.svelte';
	import { Alert, Button, Form, Icon, Spinner } from '@sveltestrap/sveltestrap';

	// Melder-Login (02, Abschnitt 2a): Link per E-Mail anfordern. Der Link führt hierher zurück, wird sofort
	// eingelöst und leitet auf die Zielseite (`next`, z. B. das Anmeldeformular des Turniers) weiter.
	// Erlaubte Ziele prüft das Backend schon beim Versand; hier zusätzlich nur interne Pfade.
	const linkToken = $derived(page.url.searchParams.get('token'));
	const next = $derived.by(() => {
		const n = page.url.searchParams.get('next') ?? '';
		return /^\/(turniere\/\d+\/anmelden|melder)$/.test(n) ? n : '/melder';
	});
	let failed = $state(false);

	let redeemed = false;
	$effect(() => {
		if (linkToken && !redeemed) {
			redeemed = true;
			redeem(linkToken);
		}
	});

	let email = $state('');
	let busy = $state(false);
	let sentMessage = $state<string | null>(null);

	async function requestLink(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		try {
			const res = await registrantApi.requestLink(email, next);
			sentMessage = res.detail;
		} catch (err) {
			toastFromError(err);
		} finally {
			busy = false;
		}
	}

	async function redeem(token: string) {
		busy = true;
		try {
			await registrant.verify(token);
			goto(next, { replaceState: true });
		} catch (err) {
			// Schon angemeldet (z. B. Link in einem zweiten Tab erneut geöffnet) → einfach weiter
			if (registrant.isLoggedIn) {
				goto(next, { replaceState: true });
				return;
			}
			failed = true;
			toastFromError(err);
			// Token aus der Adresse entfernen, Ziel behalten → neuen Link anfordern
			goto(`/melder/login?next=${encodeURIComponent(next)}`, { replaceState: true });
		} finally {
			busy = false;
		}
	}
</script>

<AuthCard title={$_('melder.login_title')}>
	{#if linkToken}
		<div class="d-flex align-items-center gap-2 text-muted">
			<Spinner size="sm" />{$_('melder.redeeming')}
		</div>
	{:else if sentMessage}
		<Alert color="success"><Icon name="envelope-check" class="me-1" />{sentMessage}</Alert>
		<p class="small text-muted mb-0">{$_('melder.link_validity')}</p>
	{:else}
		{#if failed}
			<Alert color="warning" class="small">{$_('melder.link_invalid')}</Alert>
		{/if}
		<p class="small text-muted">{$_('melder.login_intro')}</p>
		<Form onsubmit={requestLink}>
			<FormField
				id="melder-email"
				label={$_('melder.email')}
				type="email"
				bind:value={email}
				required
				autocomplete="email"
				icon="envelope"
			/>
			<Button type="submit" color="primary" class="w-100" disabled={busy}>
				{#if busy}<Spinner size="sm" class="me-1" />{/if}{$_('melder.request_link')}
			</Button>
		</Form>
	{/if}
</AuthCard>
