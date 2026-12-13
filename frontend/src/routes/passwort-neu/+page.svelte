<script lang="ts">
	import { onMount } from 'svelte';
	import { _ } from 'svelte-i18n';
	import { replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { authApi } from '$lib/api/auth';
	import { APIError } from '$lib/api/client';
	import { auth } from '$lib/stores/auth.svelte';
	import AuthCard from '$lib/components/AuthCard.svelte';
	import FormField from '$lib/components/FormField.svelte';
	import { Alert, Button, Form, Icon, Spinner } from '@sveltestrap/sveltestrap';

	// Neues Passwort über den Link aus der E-Mail festlegen. Danach folgt der normale Login mit Code.
	const uid = page.url.searchParams.get('uid') ?? '';
	const token = page.url.searchParams.get('token') ?? '';

	let password = $state('');
	let confirmation = $state('');
	let busy = $state(false);
	let errorKey = $state<string | null>(null);
	let view = $state<'form' | 'done' | 'invalid'>(uid && token ? 'form' : 'invalid');

	// Token nicht in Adresszeile und Verlauf stehen lassen
	onMount(() => {
		if (token) setTimeout(() => replaceState('/passwort-neu', {}));
	});

	async function submit(e: Event) {
		e.preventDefault();
		errorKey = null;
		if (password !== confirmation) {
			errorKey = 'register.error_mismatch';
			return;
		}
		busy = true;
		try {
			await authApi.confirmPasswordReset({
				uid,
				token,
				password,
				password_confirm: confirmation
			});
			auth.logout(); // Sitzungen sind beendet, auch die in diesem Browser
			view = 'done';
		} catch (err) {
			const status = err instanceof APIError ? err.status : 0;
			if (status === 410) view = 'invalid';
			else
				errorKey =
					status === 400
						? 'passwort.too_weak'
						: status === 429
							? 'passwort.too_many'
							: 'login.error_unexpected';
		} finally {
			busy = false;
		}
	}
</script>

<AuthCard title={$_('passwort.new_title')}>
	{#if view === 'done'}
		<Alert color="success"><Icon name="check-circle" class="me-1" />{$_('passwort.done')}</Alert>
		<p class="small text-muted">{$_('passwort.done_hint')}</p>
		<Button color="primary" class="w-100" href="/login">{$_('nav.login')}</Button>
	{:else if view === 'invalid'}
		<Alert color="warning">{$_('passwort.invalid')}</Alert>
		<Button color="primary" class="w-100" href="/passwort-vergessen">
			{$_('passwort.request')}
		</Button>
	{:else}
		<Form onsubmit={submit}>
			<FormField
				id="new-password"
				label={$_('profile.new_password')}
				type="password"
				bind:value={password}
				required
				autocomplete="new-password"
				icon="lock"
			/>
			<p class="form-text mt-n2">{$_('passwort.rules')}</p>
			<FormField
				id="new-password-confirm"
				label={$_('profile.confirm_password')}
				type="password"
				bind:value={confirmation}
				required
				autocomplete="new-password"
				icon="lock"
			/>
			{#if errorKey}<Alert color="danger" class="py-2">{$_(errorKey)}</Alert>{/if}
			<Button
				type="submit"
				color="primary"
				class="w-100"
				disabled={busy || !password || !confirmation}
			>
				{#if busy}<Spinner size="sm" class="me-2" />{/if}{$_('passwort.save')}
			</Button>
		</Form>
	{/if}
</AuthCard>
