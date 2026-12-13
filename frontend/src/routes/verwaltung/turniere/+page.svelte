<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/stores/auth.svelte';
	import { tournamentsApi, type TournamentListItem } from '$lib/api/tournaments';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import DataTable, { type Column } from '$lib/components/DataTable.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import { Container, Button, Spinner, Icon, Alert, Badge } from '@sveltestrap/sveltestrap';

	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);
	const canAdd = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.add_tournament'))
	);
	const canDelete = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.delete_tournament'))
	);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let tournaments = $state<TournamentListItem[]>([]);
	let loading = $state(true);
	let deleteTarget = $state<TournamentListItem | null>(null);
	let deleting = $state(false);

	// Ausrichter-Spalte nur, wenn Turniere mehrerer Vereine sichtbar sind
	const multipleVereine = $derived(new Set(tournaments.map((t) => t.verein_id)).size > 1);

	const columns: Column[] = $derived([
		{ key: 'title', label: $_('turniere.col_title') },
		...(multipleVereine ? [{ key: 'verein_name', label: $_('turniere.col_verein') }] : []),
		{ key: 'kind', label: $_('turniere.col_kind') },
		{ key: 'date_from', label: $_('turniere.col_date') },
		{ key: 'registration_deadline', label: $_('turniere.col_deadline') },
		{ key: 'status', label: $_('turniere.col_status') }
	]);

	const statusColor: Record<string, string> = {
		ENTWURF: 'secondary',
		VEROEFFENTLICHT: 'success',
		ERGEBNISSE_FREIGEGEBEN: 'primary',
		ABGESAGT: 'danger'
	};

	function fmtDate(iso: string): string {
		return new Date(iso.length === 10 ? `${iso}T00:00` : iso).toLocaleDateString($locale ?? 'de', {
			day: '2-digit',
			month: '2-digit',
			year: 'numeric'
		});
	}

	function fmtRange(t: TournamentListItem): string {
		return t.date_to && t.date_to !== t.date_from
			? `${fmtDate(t.date_from)} – ${fmtDate(t.date_to)}`
			: fmtDate(t.date_from);
	}

	let loaded = false;
	$effect(() => {
		if (auth.initialized && canView && !loaded) {
			loaded = true;
			load();
		}
	});

	async function load() {
		loading = true;
		try {
			tournaments = await tournamentsApi.list(auth.accessToken!);
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}

	async function confirmDelete() {
		if (!deleteTarget) return;
		deleting = true;
		try {
			await tournamentsApi.delete(auth.accessToken!, deleteTarget.id);
			tournaments = tournaments.filter((x) => x.id !== deleteTarget!.id);
			toasts.success($_('turniere.deleted'));
		} catch (e) {
			toastFromError(e);
		} finally {
			deleteTarget = null;
			deleting = false;
		}
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title') }
		]}
	/>
	<PageHeader
		title={$_('turniere.title')}
		createHref={canAdd ? '/verwaltung/turniere/neu' : undefined}
		createLabel={canAdd ? $_('turniere.new') : undefined}
	/>

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if tournaments.length === 0}
		<Alert color="info" class="d-flex align-items-center justify-content-between flex-wrap gap-2">
			<span><Icon name="info-circle" class="me-2" />{$_('turniere.empty_hint')}</span>
			{#if canAdd}
				<Button color="success" size="sm" href="/verwaltung/turniere/neu">
					<Icon name="plus-lg" />
					{$_('turniere.new')}
				</Button>
			{/if}
		</Alert>
	{:else}
		<DataTable data={tournaments} {columns} persistKey="turniere">
			{#snippet cell(row, key)}
				{#if key === 'title'}
					<a href="/verwaltung/turniere/{row.id}" class="text-decoration-none">{row.title}</a>
					{#if row.has_announcement}
						<Icon name="file-earmark-pdf" class="text-danger ms-1" title="PDF" />
					{/if}
				{:else if key === 'kind'}
					{$_(`turniere.kinds.${row.kind}`)}
				{:else if key === 'date_from'}
					<span class="text-nowrap">{fmtRange(row)}</span>
				{:else if key === 'registration_deadline'}
					<span class="text-nowrap">{fmtDate(row.registration_deadline)}</span>
				{:else if key === 'status'}
					<Badge color={statusColor[row.status] ?? 'secondary'}>
						{$_(`turniere.statuses.${row.status}`)}
					</Badge>
					{#if !row.is_public}
						<Icon name="eye-slash" class="text-muted ms-1" title={$_('turniere.not_public')} />
					{/if}
				{:else}
					{(row as unknown as Record<string, unknown>)[key] ?? ''}
				{/if}
			{/snippet}
			{#snippet actions(row)}
				<Button
					color="outline-secondary"
					size="sm"
					href="/verwaltung/turniere/{row.id}/teilnehmer"
					class="me-1"
					title={$_('teilnehmer.title')}
				>
					<Icon name="people" />
				</Button>
				{#if row.kind !== 'LIGA'}
					<Button
						color="outline-secondary"
						size="sm"
						href="/verwaltung/turniere/{row.id}/ergebnisse"
						class="me-1"
						title={$_('ergebnisse.title')}
					>
						<Icon name="trophy" />
					</Button>
				{/if}
				<Button
					color="outline-primary"
					size="sm"
					href="/verwaltung/turniere/{row.id}"
					class="me-1"
					title={$_('turniere.edit_title')}
				>
					<Icon name="pencil" />
				</Button>
				{#if canDelete}
					<Button
						color="outline-danger"
						size="sm"
						onclick={() => (deleteTarget = row)}
						title={$_('turniere.confirm_delete_title')}
					>
						<Icon name="trash" />
					</Button>
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</Container>

<ConfirmModal
	open={deleteTarget !== null}
	title={$_('turniere.confirm_delete_title')}
	message={$_('turniere.confirm_delete', { values: { name: deleteTarget?.title ?? '' } })}
	acknowledge={$_('common.acknowledge_delete')}
	loading={deleting}
	onConfirm={confirmDelete}
	onCancel={() => (deleteTarget = null)}
/>
