<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { page } from '$app/state';
	import { APIError } from '$lib/api/client';
	import { publicResultsApi, type PublicResults } from '$lib/api/results';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import ResultRanking from '$lib/components/ResultRanking.svelte';
	import { Alert, Button, Container, Icon, Spinner } from '@sveltestrap/sveltestrap';

	// Öffentliche Ergebnisliste eines Turniers (01, 3.6), nur nach der Freigabe.
	let results = $state.raw<PublicResults | null>(null);
	let loading = $state(true);

	$effect(() => {
		const id = Number(page.params.id);
		loading = true;
		results = null;
		publicResultsApi
			.get(id)
			.then((r) => (results = r))
			.catch((e) => {
				if (!(e instanceof APIError && e.status === 404)) toastFromError(e);
			})
			.finally(() => (loading = false));
	});
</script>

<svelte:head>
	{#if results}<title>{$_('ergebnisse.title')} – {results.title}</title>{/if}
</svelte:head>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('anmeldung.home'), href: '/' },
			{ label: $_('ergebnisse.title'), href: '/ergebnisse' },
			{ label: results?.title ?? '…' }
		]}
	/>
	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if !results}
		<Alert color="secondary">{$_('ergebnisse.not_released')}</Alert>
	{:else}
		<PageHeader title={results.title}>
			{#snippet actions()}
				<Button
					size="sm"
					color="outline-secondary"
					class="d-print-none"
					onclick={() => window.print()}
				>
					<Icon name="printer" class="me-1" />{$_('ergebnisse.print')}
				</Button>
			{/snippet}
		</PageHeader>
		<p class="text-muted">
			{fmtRange(results.date_from, results.date_to, $locale)} ·
			{$_(`turniere.competition_types.${results.competition_type}`)} ·
			{results.location} · {results.verein_name}
		</p>
		<ResultRanking {results} />
	{/if}
</Container>
