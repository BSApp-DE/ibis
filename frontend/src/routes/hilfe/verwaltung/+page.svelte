<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/stores/auth.svelte';
	import { helpFor } from '$lib/help';
	import HelpPage from '$lib/components/HelpPage.svelte';
	import { Alert } from '@sveltestrap/sveltestrap';

	// Hilfe für angemeldete Benutzer: Turniere, Excel-Exporte, Ergebnisse, Verwaltung (01, 3.9)
	$effect(() => {
		if (auth.initialized && !auth.isAuthenticated) goto('/login');
	});
</script>

{#if auth.isAuthenticated}
	<HelpPage content={helpFor($locale).management}>
		<Alert color="light" class="border">
			{$_('hilfe.to_public')}
			<a href="/hilfe">{$_('hilfe.public_link')}</a>
		</Alert>
	</HelpPage>
{/if}
