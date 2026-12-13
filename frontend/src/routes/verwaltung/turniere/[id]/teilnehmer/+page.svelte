<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { tournamentsApi, type Tournament } from '$lib/api/tournaments';
	import { participantsApi, type Participant } from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate, fmtDateTime, fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import {
		Container,
		Spinner,
		Icon,
		Badge,
		Alert,
		FormGroup,
		Input,
		Table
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

	let search = $state('');
	const filtered = $derived.by(() => {
		const q = search.trim().toLowerCase();
		if (!q) return rows;
		return rows.filter((p) =>
			[nameOf(p), p.club_name, p.member_no, p.registrant_email ?? '', String(p.id)]
				.join(' ')
				.toLowerCase()
				.includes(q)
		);
	});

	// Gruppen in der vom Backend gelieferten Reihenfolge: Entfernung (kurz zuerst) → Auflage bzw. Pflock;
	// innerhalb einer Gruppe nach Altersklasse, Klasse und Name sortiert.
	interface Group {
		key: string;
		distance: string;
		face: string;
		peg: string;
		rows: Participant[];
	}
	const groups = $derived.by(() => {
		const out: Group[] = [];
		for (const p of filtered) {
			const last = out[out.length - 1];
			if (last && last.key === p.group) last.rows.push(p);
			else
				out.push({ key: p.group, distance: p.distance_label, face: p.face, peg: p.peg, rows: [p] });
		}
		return out;
	});
	const COLS = 8;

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
			{$_('turniere.registration_deadline')}: {fmtDate(tournament.registration_deadline, $locale)}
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
			<Input
				type="search"
				bsSize="sm"
				class="mb-2"
				style="max-width: 320px"
				placeholder={$_('teilnehmer.search')}
				bind:value={search}
			/>
			<Table responsive hover size="sm" class="align-middle">
				<thead>
					<tr>
						<th>{$_('teilnehmer.col_name')}</th>
						<th>{$_('melder.birth_year')}</th>
						<th>{$_('anmeldung.class')}</th>
						<th>{$_('melder.club')}</th>
						<th>{$_('melder.member_no')}</th>
						<th>{$_('teilnehmer.col_registrant')}</th>
						<th>{$_('teilnehmer.col_created')}</th>
						<th>{$_('melder.registration_no')}</th>
					</tr>
				</thead>
				<tbody>
					{#each groups as g, gi (`${g.key}-${gi}`)}
						<tr class="table-light">
							<th colspan={COLS} class="pt-3">
								<Icon name="bullseye" class="me-1" />
								{#if g.distance}
									{g.distance}
									{#if g.face}· {$_('teilnehmer.face')} {g.face}{/if}
									{#if g.peg}· {$_('teilnehmer.peg')} {g.peg}{/if}
								{:else}
									{$_('teilnehmer.no_setup')}
								{/if}
								<span class="text-muted fw-normal ms-2">
									{$_('teilnehmer.group_count', { values: { count: g.rows.length } })}
								</span>
							</th>
						</tr>
						{#each g.rows as row (row.id)}
							<tr class:text-muted={row.status !== 'AKTIV'}>
								<td>
									<span class:text-decoration-line-through={row.status !== 'AKTIV'}>
										{nameOf(row)}
									</span>
									{#if row.data_mismatch}
										<Icon
											name="exclamation-triangle-fill"
											class="text-warning ms-1"
											title={$_('teilnehmer.mismatch')}
										/>
									{/if}
									{#if row.possible_duplicate}
										<Badge
											color="warning"
											class="text-dark ms-1"
											title={$_('teilnehmer.duplicate_hint')}
										>
											{$_('teilnehmer.duplicate')}
										</Badge>
									{/if}
									<span class="text-muted small ms-1">{row.gender}</span>
								</td>
								<td>{row.birth_year}</td>
								<td>
									{row.competition_class_number}
									{row.competition_class_name}
									{#if row.merged_into}
										<span class="text-muted small">
											({$_('teilnehmer.merged_into', { values: { number: row.merged_into } })})
										</span>
									{/if}
									{#if row.is_promoted}
										<Badge color="info" class="ms-1">{$_('anmeldung.promoted')}</Badge>
									{/if}
									{#if row.forwarding_requested}
										<Badge color="secondary" class="ms-1">{$_('anmeldung.forwarding')}</Badge>
									{/if}
								</td>
								<td>{row.club_name}</td>
								<td class="text-nowrap">{row.federation_code} {row.member_no}</td>
								<td>{row.registrant_email ?? ''}</td>
								<td class="text-nowrap">{fmtDateTime(row.created_at, $locale)}</td>
								<td>#{row.id}</td>
							</tr>
						{/each}
					{/each}
				</tbody>
			</Table>
		{/if}
	{/if}
</Container>
