<script lang="ts">
	import { onMount } from 'svelte';
	import { _, locale } from 'svelte-i18n';
	import { publicResultsApi, type ResultListItem } from '$lib/api/results';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import {
		Alert,
		Badge,
		Container,
		ListGroup,
		ListGroupItem,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Öffentliche Übersicht der Turniere mit freigegebenen Ergebnissen, neueste zuerst.
	let items = $state<ResultListItem[]>([]);
	let loading = $state(true);

	onMount(async () => {
		try {
			items = await publicResultsApi.list();
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	});
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[{ label: $_('anmeldung.home'), href: '/' }, { label: $_('ergebnisse.title') }]}
	/>
	<PageHeader title={$_('ergebnisse.title')} />
	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if items.length === 0}
		<Alert color="secondary">{$_('ergebnisse.none_public')}</Alert>
	{:else}
		<ListGroup>
			{#each items as t (t.id)}
				<ListGroupItem>
					<div class="d-flex justify-content-between align-items-start gap-2">
						<a href={`/turniere/${t.id}/ergebnisse`} class="fw-semibold text-decoration-none">
							{t.title}
						</a>
						<Badge color="light" class="text-body border">
							{$_(`turniere.competition_types.${t.competition_type}`)}
						</Badge>
					</div>
					<div class="small text-muted">
						{fmtRange(t.date_from, t.date_to, $locale)} · {t.location} · {t.verein_name}
					</div>
				</ListGroupItem>
			{/each}
		</ListGroup>
	{/if}
</Container>
