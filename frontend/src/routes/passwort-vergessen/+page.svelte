<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { authApi } from '$lib/api/auth';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import AuthCard from '$lib/components/AuthCard.svelte';
	import FormField from '$lib/components/FormField.svelte';
	import { Alert, Button, Form, Icon, Spinner } from '@sveltestrap/sveltestrap';

	// „Passwort vergessen“: Link anfordern. Die Antwort verrät nicht, ob es das Konto gibt.
	let identifier = $state('');
	let busy = $state(false);
	let sent = $state(false);

	async function submit(e: Event) {
		e.preventDefault();
		busy = true;
		try {
			await authApi.requestPasswordReset(identifier.trim());
			sent = true;
		} catch (err) {
			toastFromError(err);
		} finally {
			busy = false;
		}
	}
</script>

<AuthCard title={$_('passwort.forgot_title')}>
	{#if sent}
		<Alert color="success">
			<Icon name="envelope-check" class="me-1" />{$_('passwort.sent')}
		</Alert>
		<p class="small text-muted">{$_('passwort.sent_hint')}</p>
		<Button color="outline-secondary" class="w-100" onclick={() => (sent = false)}>
			{$_('passwort.again')}
		</Button>
	{:else}
		<p class="small text-muted">{$_('passwort.forgot_intro')}</p>
		<Form onsubmit={submit}>
			<FormField
				id="identifier"
				label={$_('passwort.identifier')}
				bind:value={identifier}
				required
				autocomplete="username"
				icon="person"
			/>
			<Button type="submit" color="primary" class="w-100" disabled={busy || !identifier.trim()}>
				{#if busy}<Spinner size="sm" class="me-2" />{/if}{$_('passwort.request')}
			</Button>
		</Form>
	{/if}
	<p class="text-center small mt-3 mb-0">
		<a href="/login" class="text-decoration-none">{$_('passwort.to_login')}</a>
	</p>
</AuthCard>
