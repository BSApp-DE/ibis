<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { tournamentsApi, type Tournament } from '$lib/api/tournaments';
	import { participantsApi, type Participant } from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDateTime, fmtRange } from '$lib/format';
	import DataTable, { type Column } from '$lib/components/DataTable.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import {
		Container,
		Spinner,
		Icon,
		Badge,
		Alert,
		FormGroup,
		Input
	} from '@sveltestrap/sveltestrap';

	// Teilnehmerliste eines Turniers für den Sportleiter (bis Meldeschluss vorläufig).
	const tournamentId = $derived(Number(page.params.id));
	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let tournament = $state<Tournament | null>(null);
	let participants = $state<Participant[]>([]);
	let loading = $state(true);
	let showCancelled = $state(false);

	const rows = $derived(
		showCancelled ? participants : participants.filter((p) => p.status === 'AKTIV')
	);
	const activeCount = $derived(participants.filter((p) => p.status === 'AKTIV').length);
	const mismatchCount = $derived(
		participants.filter((p) => p.status === 'AKTIV' && p.data_mismatch).length
	);

	const columns: Column[] = $derived([
		{ key: 'name', label: $_('teilnehmer.col_name'), render: (_v, r) => nameOf(r as Participant) },
		{ key: 'birth_year', label: $_('melder.birth_year') },
		{ key: 'club_name', label: $_('melder.club') },
		{ key: 'member_no', label: $_('melder.member_no') },
		{
			key: 'competition_class_number',
			label: $_('anmeldung.class'),
			render: (_v, r) =>
				`${(r as Participant).competition_class_number} ${(r as Participant).competition_class_name}`
		},
		{ key: 'registrant_email', label: $_('teilnehmer.col_registrant') },
		{ key: 'created_at', label: $_('teilnehmer.col_created') },
		{ key: 'id', label: $_('melder.registration_no') }
	]);

	function nameOf(p: Participant) {
		return `${p.last_name}, ${p.first_name}`;
	}

	let loadedFor = 0;
	$effect(() => {
		if (auth.initialized && canView && tournamentId && loadedFor !== tournamentId) {
			loadedFor = tournamentId;
			load();
		}
	});

	async function load() {
		loading = true;
		try {
			[tournament, participants] = await Promise.all([
				tournamentsApi.get(auth.accessToken!, tournamentId),
				participantsApi.list(tournamentId, auth.accessToken!)
			]);
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: tournament?.title ?? '…', href: `/verwaltung/turniere/${tournamentId}` },
			{ label: $_('teilnehmer.title') }
		]}
	/>
	<PageHeader title={$_('teilnehmer.title')} />

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if tournament}
		<div class="text-muted mb-3">
			{tournament.title} · {fmtRange(tournament.date_from, tournament.date_to, $locale)} ·
			{$_('turniere.registration_deadline')}: {fmtDateTime(
				tournament.registration_deadline,
				$locale
			)}
			· <strong>{$_('teilnehmer.count', { values: { count: activeCount } })}</strong>
		</div>
		{#if mismatchCount > 0}
			<Alert color="warning" class="small">
				<Icon name="exclamation-triangle" class="me-1" />{$_('teilnehmer.mismatch_hint', {
					values: { count: mismatchCount }
				})}
			</Alert>
		{/if}
		<FormGroup check class="mb-2">
			<Input
				id="show-cancelled"
				type="checkbox"
				bind:checked={showCancelled}
				label={$_('teilnehmer.show_cancelled')}
			/>
		</FormGroup>
		{#if rows.length === 0}
			<Alert color="secondary">{$_('teilnehmer.empty')}</Alert>
		{:else}
			<DataTable data={rows} {columns} persistKey="teilnehmer">
				{#snippet cell(row, key)}
					{#if key === 'name'}
						<span class:text-decoration-line-through={row.status !== 'AKTIV'}>{nameOf(row)}</span>
						{#if row.data_mismatch}
							<Icon
								name="exclamation-triangle-fill"
								class="text-warning ms-1"
								title={$_('teilnehmer.mismatch')}
							/>
						{/if}
						{#if row.possible_duplicate}
							<Badge color="warning" class="text-dark ms-1" title={$_('teilnehmer.duplicate_hint')}>
								{$_('teilnehmer.duplicate')}
							</Badge>
						{/if}
						<span class="text-muted small ms-1">{row.gender}</span>
					{:else if key === 'member_no'}
						<span class="text-nowrap">{row.federation_code} {row.member_no}</span>
					{:else if key === 'competition_class_number'}
						{row.competition_class_number}
						{row.competition_class_name}
						{#if row.is_promoted}<Badge color="info" class="ms-1">{$_('anmeldung.promoted')}</Badge
							>{/if}
						{#if row.forwarding_requested}
							<Badge color="secondary" class="ms-1">{$_('anmeldung.forwarding')}</Badge>
						{/if}
					{:else if key === 'created_at'}
						<span class="text-nowrap">{fmtDateTime(row.created_at, $locale)}</span>
					{:else if key === 'id'}
						#{row.id}
					{:else}
						{(row as unknown as Record<string, unknown>)[key] ?? ''}
					{/if}
				{/snippet}
			</DataTable>
		{/if}
	{/if}
</Container>
