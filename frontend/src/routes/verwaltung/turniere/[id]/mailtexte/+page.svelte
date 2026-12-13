<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { tournamentsApi, type Tournament } from '$lib/api/tournaments';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import MailTextsEditor from '$lib/components/MailTextsEditor.svelte';
	import { Card, CardBody, Container, Spinner } from '@sveltestrap/sveltestrap';

	// Mailtexte eines Turniers: überschreiben die Texte des Vereins (bzw. den Standard).
	const tournamentId = $derived(Number(page.params.id));
	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);
	const canEdit = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.change_tournament'))
	);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let tournament = $state<Tournament | null>(null);
	$effect(() => {
		if (!auth.initialized || !canView || !tournamentId) return;
		tournamentsApi
			.get(auth.accessToken!, tournamentId)
			.then((t) => (tournament = t))
			.catch(toastFromError);
	});
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: tournament?.title ?? '…', href: `/verwaltung/turniere/${tournamentId}` },
			{ label: $_('mailtexte.title') }
		]}
	/>
	<PageHeader title={$_('mailtexte.title')} />
	{#if !tournament}
		<div class="text-center py-5"><Spinner /></div>
	{:else}
		<Card>
			<CardBody>
				<MailTextsEditor scope="tournaments" ownerId={tournament.id} {canEdit} />
			</CardBody>
		</Card>
	{/if}
</Container>
