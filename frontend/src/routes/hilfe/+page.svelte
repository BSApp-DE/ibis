<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { auth } from '$lib/stores/auth.svelte';
	import { helpFor } from '$lib/help';
	import HelpPage from '$lib/components/HelpPage.svelte';
	import { Alert } from '@sveltestrap/sveltestrap';

	// Öffentliche Hilfe: Anmeldung von Schützen und Registrierung eines Vereins (01, 3.9)
</script>

<HelpPage content={helpFor($locale).public}>
	{#if auth.isAuthenticated}
		<Alert color="light" class="border">
			{$_('hilfe.to_management')}
			<a href="/hilfe/verwaltung">{$_('hilfe.management_link')}</a>
		</Alert>
	{/if}
</HelpPage>
