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

	// Melder-Login (02, Abschnitt 2a): Link per E-Mail anfordern. Der Link führt hierher zurück; das Token
	// wird erst nach Klick auf den Button eingelöst, damit Mail-Scanner, die Links vorab öffnen, ihn
	// nicht verbrauchen.
	const REDIRECT_KEY = 'registrant_redirect';
	const linkToken = $derived(page.url.searchParams.get('token'));

	let email = $state('');
	let busy = $state(false);
	let sentMessage = $state<string | null>(null);

	async function requestLink(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		try {
			const res = await registrantApi.requestLink(email);
			sentMessage = res.detail;
		} catch (err) {
			toastFromError(err);
		} finally {
			busy = false;
		}
	}

	async function redeem() {
		if (!linkToken) return;
		busy = true;
		try {
			await registrant.verify(linkToken);
			const target = sessionStorage.getItem(REDIRECT_KEY) || '/melder';
			sessionStorage.removeItem(REDIRECT_KEY);
			goto(target.startsWith('/') ? target : '/melder', { replaceState: true });
		} catch (err) {
			toastFromError(err);
			goto('/melder/login', { replaceState: true });
		} finally {
			busy = false;
		}
	}
</script>

<AuthCard title={$_('melder.login_title')}>
	{#if linkToken}
		<p>{$_('melder.redeem_text')}</p>
		<Button color="primary" class="w-100" disabled={busy} onclick={redeem}>
			{#if busy}<Spinner size="sm" class="me-1" />{/if}
			<Icon name="box-arrow-in-right" class="me-1" />{$_('melder.redeem_button')}
		</Button>
	{:else if sentMessage}
		<Alert color="success"><Icon name="envelope-check" class="me-1" />{sentMessage}</Alert>
		<p class="small text-muted mb-0">{$_('melder.link_validity')}</p>
	{:else}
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
